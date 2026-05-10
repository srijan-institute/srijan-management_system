"""
sync_worker.py
--------------
Background Sync Worker for Offline-First Hybrid Architecture.
Handles:
  - Connectivity checking (Supabase ping with 5-second kill-switch)
  - Push: Local MySQL (is_synced=False) -> Supabase PostgreSQL
  - Pull: Supabase PostgreSQL -> Local MySQL (on startup / manual trigger ONLY)
  - Real-time status events for the Sync Monitor UI
  - Dedicated MySQL connection (does NOT share the main app pool)
"""

import threading
import time
import uuid
from datetime import datetime, date

import mysql.connector
import psycopg2
from psycopg2.extras import RealDictCursor

# Supabase DSN with 5-second connect_timeout (kill-switch)
SUPABASE_DSN = "postgresql://postgres.smhtlscdhbzplzvqdsog:Kryto%40Naveen@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?connect_timeout=5"

# Local MySQL config (same as database_manager.py)
LOCAL_DB_CONFIG = { "host": "localhost", "user": "root", "password": "1123", "database": "srijan_v2" }

# Tables to sync (local_table_name, supabase_table_name, pk_column)
SYNC_TABLES = [
    ("users",                  "users",                  "id"),
    ("academic_years",         "academic_years",          "id"),
    ("students",               "students",               "id"),
    ("installment_schedules",  "installment_schedules",  "id"),
    ("payments",               "payments",               "p_id"),
    ("inquiries",              "inquiries",              "id"),
    ("invoices",               "invoices",               "id"),
    ("student_marks",          "student_marks",          "id"),
    ("staff_members",          "staff_members",          "id"),
    ("staff_payroll",          "staff_payroll",          "id"),
    ("deleted_students",       "deleted_students",       "id"),
]

# Sync interval: 24 hours (86400 seconds)
SYNC_INTERVAL = 86400


class SyncWorker:
    """
    Daemon thread that monitors connectivity and synchronizes
    Local MySQL <-> Supabase PostgreSQL in the background.
    Uses its OWN dedicated MySQL connection — never touches the main app pool.
    """

    def __init__(self, db_manager, toast_callback=None, on_sync_complete=None):
        """
        Args:
            db_manager:       DatabaseManager instance (used for config only)
            toast_callback:   callable(msg, is_error) to show UI toasts
            on_sync_complete: callable() called after any successful push/pull sweep
        """
        self.db_manager = db_manager
        self.toast_callback = toast_callback
        self.on_sync_complete = on_sync_complete

        self._is_online = False
        self._stop_event = threading.Event()
        self._force_sync = threading.Event()
        self._force_pull = threading.Event()
        self._lock = threading.Lock()
        self._is_syncing = False  # True while a sync cycle is actively running

        # Sync activity log (list of dicts for the UI)
        self.sync_log = []          # [{table, action, status, timestamp, error}]
        self.last_check_time = None
        self.pending_count = 0

        # Start the daemon
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    # ─── Dedicated Local MySQL Connection ────────────────────────── #

    def _get_local_conn(self):
        """Create a fresh, dedicated MySQL connection for sync operations."""
        return mysql.connector.connect(**LOCAL_DB_CONFIG)

    # ─── Public API ──────────────────────────────────────────────── #

    @property
    def is_online(self):
        return self._is_online

    @property
    def is_syncing(self):
        return self._is_syncing

    def force_sync_now(self):
        """Trigger an immediate PUSH cycle (called by the UI button)."""
        self.sync_log.clear()
        self._force_sync.set()

    def force_pull_now(self):
        """Trigger an immediate PULL cycle (called by the UI button)."""
        self._force_pull.set()

    def stop(self):
        self._stop_event.set()

    def get_pending_count(self):
        """Count all is_synced=False rows across all tables."""
        total = 0
        conn = None
        try:
            conn = self._get_local_conn()
            cursor = conn.cursor()
            for local_tbl, _, _ in SYNC_TABLES:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {local_tbl} WHERE is_synced = FALSE")
                    total += cursor.fetchone()[0]
                except Exception:
                    pass
            cursor.close()
        except Exception:
            pass
        finally:
            if conn:
                try: conn.close()
                except: pass
        self.pending_count = total
        return total

    def get_local_count(self):
        """Count all rows across all tables locally."""
        total = 0
        conn = None
        try:
            conn = self._get_local_conn()
            cursor = conn.cursor()
            for local_tbl, _, _ in SYNC_TABLES:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {local_tbl}")
                    total += cursor.fetchone()[0]
                except Exception:
                    pass
            cursor.close()
        except Exception:
            pass
        finally:
            if conn:
                try: conn.close()
                except: pass
        return total

    def get_cloud_count(self):
        """Count all rows across all tables on Supabase."""
        total = 0
        conn = None
        try:
            conn = psycopg2.connect(SUPABASE_DSN)
            cursor = conn.cursor()
            for _, cloud_tbl, _ in SYNC_TABLES:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {cloud_tbl}")
                    total += cursor.fetchone()[0]
                except Exception:
                    pass
            cursor.close()
        except Exception:
            pass
        finally:
            if conn:
                try: conn.close()
                except: pass
        return total

    # ─── Internal Loop ───────────────────────────────────────────── #

    def _run_loop(self):
        """Main daemon loop: check connectivity, wait for manual triggers."""
        time.sleep(3)  # Let the app fully load
        self._check_connectivity()
        
        # On startup: if online, ensure cloud schema is up to date, then push RBAC
        if self._is_online:
            self._auto_migrate_cloud()
            self._sync_rbac_to_cloud()

        while not self._stop_event.is_set():
            was_online = self._is_online
            self._check_connectivity()
            self.last_check_time = datetime.now()

            # State change toasts (only showing reconnect/disconnect status if needed)
            if self._is_online and not was_online:
                pass # Silent reconnect
            elif not self._is_online and was_online:
                pass # Silent disconnect

            # Wait for 24 hours or until a force event is triggered
            # We use a 10 second timeout on wait just to keep the loop checking connectivity periodically
            triggered = self._force_sync.wait(timeout=10) or self._force_pull.wait(timeout=0.1)
            
            if self._force_sync.is_set():
                self._force_sync.clear()
                self._check_connectivity()
                if self._is_online:
                    self._push_pending()
                else:
                    if self.toast_callback:
                        try: self.toast_callback("Saved Locally. Please use Sync Monitor to backup to cloud when internet is available.", True)
                        except: pass
                    
            if self._force_pull.is_set():
                self._force_pull.clear()
                self._check_connectivity()
                if self._is_online:
                    self._pull_from_cloud()
                else:
                    if self.toast_callback:
                        try: self.toast_callback("Pull Failed. No Internet Connection.", True)
                        except: pass

    def _check_connectivity(self):
        """Ping Supabase with a lightweight query (5-second timeout)."""
        try:
            conn = psycopg2.connect(SUPABASE_DSN)
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            conn.close()
            self._is_online = True
        except Exception:
            self._is_online = False

    # ─── PUSH: Local -> Cloud ────────────────────────────────────── #

    def _push_pending(self, full_sync=True):
        """Push records from Local MySQL to Supabase. If full_sync is True, pushes EVERYTHING to ensure constraints."""
        with self._lock:
            self._is_syncing = True
            try:
                for local_tbl, cloud_tbl, pk in SYNC_TABLES:
                    try:
                        self._push_table(local_tbl, cloud_tbl, pk, full_sync=full_sync)
                    except Exception as e:
                        import traceback
                        with open("sync_errors.txt", "a") as f:
                            f.write(f"TABLE: {local_tbl} PUSH FAILED:\n{traceback.format_exc()}\n")
                        self._log_activity(local_tbl, "PUSH", "FAILED", str(e))
            finally:
                self._is_syncing = False
                # Fire dashboard refresh callback
                if self.on_sync_complete:
                    try:
                        self.on_sync_complete()
                    except Exception:
                        pass

    def _push_table(self, local_tbl, cloud_tbl, pk, full_sync=True):
        """Push rows for a specific table."""
        local_conn = None
        cloud_conn = None
        try:
            local_conn = self._get_local_conn()
            local_cur = local_conn.cursor(dictionary=True)

            if full_sync:
                local_cur.execute(f"SELECT * FROM {local_tbl}")
            else:
                local_cur.execute(f"SELECT * FROM {local_tbl} WHERE is_synced = FALSE")
                
            rows = local_cur.fetchall()

            if not rows:
                local_cur.close()
                return

            cloud_conn = psycopg2.connect(SUPABASE_DSN)
            cloud_cur = cloud_conn.cursor()

            # Columns that Supabase stores as boolean but MySQL stores as TINYINT (0/1)
            BOOL_COLS = {'is_advance_booking', 'paid', 'is_active', 'active'}

            synced_count = 0
            for row in rows:
                # GRAB LOCAL ID BEFORE ANY MODIFICATIONS OR POPPING
                local_id = row.get(pk)
                
                # Remove sync-tracking columns only — KEEP the PK so FK references stay consistent
                clean_row = {k: v for k, v in row.items()
                             if k not in ('is_synced', 'last_sync_attempt', 'sync_error_log')}
                             
                cloud_pk = pk

                # Check if it's a soft deletion
                is_deleted = clean_row.pop("is_deleted", False)

                # Cast MySQL TINYINT booleans -> Python bool for Supabase
                for col in list(clean_row.keys()):
                    if col in BOOL_COLS and clean_row[col] is not None:
                        clean_row[col] = bool(clean_row[col])
                        
                # PostgreSQL Data Sanitizer
                # Replace '0000-00-00' and empty strings with None for strict typing
                for col in list(clean_row.keys()):
                    val = clean_row[col]
                    if isinstance(val, str):
                        val_strip = val.strip()
                        if "0000-00-00" in val_strip:
                            clean_row[col] = None
                        elif val_strip == "" and (col in ("dob", "admission_date", "enrolled_on", "payment_date", "due_date", "split_due_date", "exam_date", "join_date", "total_course_fee", "discount", "amount_paid", "amount_due")):
                            clean_row[col] = None

                if not clean_row:
                    continue

                try:
                    import json
                    import decimal
                    # Print full JSON payload of the record safely
                    safe_row = {}
                    for k, v in clean_row.items():
                        if isinstance(v, (datetime, date)):
                            safe_row[k] = v.isoformat()
                        elif isinstance(v, decimal.Decimal):
                            safe_row[k] = float(v)
                        else:
                            safe_row[k] = v
                    print(f"\n--- ATTEMPTING UPSERT ---")
                    print(f"TABLE: {local_tbl}")
                    print(f"PAYLOAD: {json.dumps(safe_row, indent=2)}")
                    
                    if is_deleted:
                        # ── DELETE Flow ──
                        # 1. Delete from Supabase
                        cloud_cur.execute(f"DELETE FROM {cloud_tbl} WHERE {cloud_pk} = %s", (local_id,))
                        cloud_conn.commit()
                        
                        # 2. Hard delete locally
                        local_cur.execute(f"DELETE FROM {local_tbl} WHERE {pk} = %s", (local_id,))
                        local_conn.commit()
                        
                        synced_count += 1
                        print(f"[Sync] OK Deleted {local_tbl} {pk}={local_id}")
                    else:
                        # ── UPSERT Flow ──
                        columns      = ", ".join(clean_row.keys())
                        placeholders = ", ".join(["%s"] * len(clean_row))
                        values       = list(clean_row.values())

                        # Build UPDATE clause for ON CONFLICT upsert (update all non-PK cols)
                        update_cols = [c for c in clean_row.keys() if c != cloud_pk]
                        update_pairs = ", ".join(f"{col} = EXCLUDED.{col}" for col in update_cols)

                        if update_pairs:
                            sql = f"""
                                INSERT INTO {cloud_tbl} ({columns})
                                VALUES ({placeholders})
                                ON CONFLICT ({cloud_pk}) DO UPDATE SET {update_pairs}
                            """
                        else:
                            sql = f"""
                                INSERT INTO {cloud_tbl} ({columns})
                                VALUES ({placeholders})
                                ON CONFLICT ({cloud_pk}) DO NOTHING
                            """
                        cloud_cur.execute(sql, values)
                        cloud_conn.commit()

                        # Mark as synced locally
                        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        local_cur.execute(
                            f"UPDATE {local_tbl} SET is_synced = TRUE, last_sync_attempt = %s, sync_error_log = NULL WHERE {pk} = %s",
                            (now, local_id)
                        )
                        local_conn.commit()
                        synced_count += 1
                        print(f"[Sync] OK Upserted {local_tbl} {pk}={local_id}")

                except Exception as e:
                    cloud_conn.rollback()
                    print(f"\n--- SYNC FAILED ---")
                    print(f"TABLE: {local_tbl} | PK: {local_id}")
                    if hasattr(e, 'pgcode') and e.pgcode:
                        pg_err = getattr(e, 'pgerror', str(e))
                        print(f"PG_CODE: {e.pgcode}")
                        print(f"PG_ERROR: {pg_err}")
                        self._log_activity(local_tbl, "PUSH", "FAILED", f"PK: {local_id} | {pg_err}".strip()[:100])
                    else:
                        print(f"ERROR: {e}")
                        self._log_activity(local_tbl, "PUSH", "FAILED", f"PK: {local_id} | {e}".strip()[:100])
                    print(f"-------------------\n")
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    try:
                        local_cur.execute(
                            f"UPDATE {local_tbl} SET last_sync_attempt = %s, sync_error_log = %s WHERE {pk} = %s",
                            (now, str(e)[:500], local_id)
                        )
                        local_conn.commit()
                    except Exception:
                        pass

            cloud_cur.close()
            local_cur.close()

            if synced_count > 0:
                self._log_activity(local_tbl, "PUSH", "SUCCESS", f"{synced_count} rows synced")
                if self.toast_callback:
                    try:
                        self.toast_callback(f"Synced {synced_count} {local_tbl} records to Cloud", False)
                    except Exception:
                        pass

        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"[Sync] PUSH FATAL ERROR in {local_tbl}: {e}")
            self._log_activity(local_tbl, "PUSH", "FAILED", f"Connection error: {e}")
        finally:
            if cloud_conn:
                try: cloud_conn.close()
                except: pass
            if local_conn:
                try: local_conn.close()
                except: pass

    # ─── Cloud-First RBAC Sync ───────────────────────────────────── #

    def _sync_rbac_to_cloud(self):
        """Upsert the admin and srijan123 accounts to Supabase on startup.
        This is cloud-first: cloud is updated FIRST so all devices get the latest credentials."""
        import hashlib, psycopg2
        RBAC_ACCOUNTS = [
            ("00000000-0000-0000-0000-000000000001", "admin",    "Navin@2612",  "admin"),
            ("00000000-0000-0000-0000-000000000002", "srijan123", "Srijan@2003", "staff"),
        ]
        cloud_conn = None
        local_conn = None
        try:
            cloud_conn = psycopg2.connect(SUPABASE_DSN)
            cloud_cur = cloud_conn.cursor()
            local_conn = self._get_local_conn()
            local_cur  = local_conn.cursor()

            for uid, username, password, role in RBAC_ACCOUNTS:
                pw_hash = hashlib.sha256(password.encode()).hexdigest()

                # Fix for "duplicate key value violates unique constraint"
                # If the username exists with a DIFFERENT id, we must delete it first
                # to allow the new FIXED id to be inserted.
                cloud_cur.execute(
                    "DELETE FROM users WHERE username = %s AND id != %s",
                    (username, uid)
                )

                # 1. Cloud UPSERT first (conflict on id)
                cloud_cur.execute(
                    """
                    INSERT INTO users (id, username, password_hash, role)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id) DO UPDATE SET
                        username      = EXCLUDED.username,
                        password_hash = EXCLUDED.password_hash,
                        role          = EXCLUDED.role
                    """,
                    (uid, username, pw_hash, role)
                )
            cloud_conn.commit()
            cloud_cur.close()
            print("[Sync] RBAC accounts pushed to Supabase successfully.")

            # 2. Mark local as synced (only after cloud success)
            for uid, username, password, role in RBAC_ACCOUNTS:
                local_cur.execute(
                    "UPDATE users SET is_synced = TRUE WHERE id = %s",
                    (uid,)
                )
            local_conn.commit()
            local_cur.close()
            self._log_activity("users", "PUSH", "SUCCESS", "RBAC accounts synced to cloud")

        except Exception as e:
            print(f"[Sync] RBAC cloud sync failed (will retry next cycle): {e}")
            self._log_activity("users", "PUSH", "FAILED", f"RBAC sync: {str(e)[:100]}")
        finally:
            if cloud_conn:
                try: cloud_conn.close()
                except: pass
            if local_conn:
                try: local_conn.close()
                except: pass

    def _auto_migrate_cloud(self):
        """Automatically add missing columns to Supabase so push operations do not fail."""
        print("[Sync] Auto-migrating Supabase schema...")
        feature_migrations = [
            ("students", "medium", "VARCHAR(20) DEFAULT 'Hindi'"),
            ("students", "status", "VARCHAR(20) DEFAULT 'ACTIVE'"),
            ("installment_schedules", "payment_mode", "VARCHAR(50) DEFAULT 'Online'"),
            ("installment_schedules", "reminder_date", "TIMESTAMP WITH TIME ZONE NULL"),
            ("installment_schedules", "remark", "TEXT DEFAULT ''"),
            ("installment_schedules", "last_reminded_at", "TIMESTAMP WITH TIME ZONE NULL"),
            ("payments", "payment_mode", "VARCHAR(50) DEFAULT 'Online'"),
        ]
        conn = None
        try:
            conn = psycopg2.connect(SUPABASE_DSN)
            conn.autocommit = True
            cur = conn.cursor()

            # Fix payments PK name if created as 'id' instead of 'p_id'
            try:
                cur.execute("ALTER TABLE payments RENAME COLUMN id TO p_id")
            except Exception:
                pass  # Already correct

            # Create deleted_students table on cloud if missing
            try:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS deleted_students (
                        id                    VARCHAR(36) PRIMARY KEY,
                        student_id            VARCHAR(36) NOT NULL,
                        student_name          VARCHAR(100) NOT NULL,
                        student_data          TEXT NOT NULL,
                        payments_snapshot     TEXT DEFAULT '[]',
                        installments_snapshot TEXT DEFAULT '[]',
                        deleted_at            TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                        deleted_by            VARCHAR(50) DEFAULT 'admin',
                        is_synced             BOOLEAN DEFAULT FALSE,
                        last_sync_attempt     TIMESTAMP WITH TIME ZONE,
                        sync_error_log        TEXT,
                        updated_at            TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
                    )
                """)
            except Exception:
                pass

            for tbl, col, ctype in feature_migrations:
                try:
                    cur.execute(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {ctype}")
                except Exception:
                    pass
            cur.close()
            print("[Sync] Cloud auto-migration completed.")
        except Exception as e:
            print(f"[Sync] Cloud auto-migration failed: {e}")
        finally:
            if conn:
                try: conn.close()
                except: pass


    # ─── PULL: Cloud -> Local ────────────────────────────────────── #

    def _pull_from_cloud(self):
        """Pull records from Supabase that don't exist locally (startup sync)."""
        with self._lock:
            self._is_syncing = True
            try:
                for local_tbl, cloud_tbl, pk in SYNC_TABLES:
                    try:
                        self._pull_table(local_tbl, cloud_tbl, pk)
                    except Exception as e:
                        self._log_activity(local_tbl, "PULL", "FAILED", str(e))
            finally:
                self._is_syncing = False
                # Fire dashboard refresh callback
                if self.on_sync_complete:
                    try:
                        self.on_sync_complete()
                    except Exception:
                        pass

    def _pull_table(self, local_tbl, cloud_tbl, pk):
        """Pull missing records for a specific table."""
        cloud_conn = None
        local_conn = None
        try:
            cloud_conn = psycopg2.connect(SUPABASE_DSN)
            cloud_cur = cloud_conn.cursor(cursor_factory=RealDictCursor)
            cloud_cur.execute(f"SELECT * FROM {cloud_tbl} ORDER BY {pk}")
            cloud_rows = cloud_cur.fetchall()
            cloud_cur.close()
        except Exception as e:
            self._log_activity(local_tbl, "PULL", "FAILED", f"Cloud read failed: {e}")
            return
        finally:
            if cloud_conn:
                try: cloud_conn.close()
                except: pass

        if not cloud_rows:
            return

        try:
            local_conn = self._get_local_conn()
            local_cur = local_conn.cursor()

            # Get local table column names dynamically
            local_cur.execute(f"DESCRIBE {local_tbl}")
            local_columns = {r[0] for r in local_cur.fetchall()}

            # Columns to skip (sync-tracking columns)
            skip_cols = {'is_synced', 'last_sync_attempt', 'sync_error_log'}

            # Get existing local IDs AND their sync status + updated_at
            try:
                local_cur.execute(f"SELECT {pk}, is_synced, updated_at FROM {local_tbl}")
                local_rows_info = {}
                for r in local_cur.fetchall():
                    local_rows_info[r[0]] = {"is_synced": r[1], "updated_at": r[2]}
                existing_ids = set(local_rows_info.keys())
            except Exception:
                existing_ids = set()
                local_rows_info = {}

            pulled_count = 0
            updated_count = 0
            fail_count = 0
            last_error = ""
            for row in cloud_rows:
                row_id = row.get(pk)

                # Only use columns that exist in BOTH cloud row and local table
                clean_row = {}
                for k, v in row.items():
                    if k in local_columns and k not in skip_cols:
                        clean_row[k] = v

                if not clean_row:
                    continue

                columns = list(clean_row.keys())
                placeholders = ", ".join(["%s"] * len(columns))
                col_names = ", ".join(columns)
                values = [clean_row[c] for c in columns]

                if row_id not in existing_ids:
                    # ── INSERT: record doesn't exist locally ──
                    try:
                        local_cur.execute(
                            f"INSERT IGNORE INTO {local_tbl} ({col_names}, is_synced) VALUES ({placeholders}, TRUE)",
                            values
                        )
                        local_conn.commit()
                        if local_cur.rowcount > 0:
                            pulled_count += 1
                    except Exception as e:
                        local_conn.rollback()
                        fail_count += 1
                        last_error = str(e)[:200]
                else:
                    # ── UPDATE: record exists locally ──
                    local_info = local_rows_info.get(row_id, {})
                    local_is_synced = local_info.get("is_synced", True)

                    if not local_is_synced:
                        # Local has pending changes — skip cloud overwrite, let push handle it
                        print(f"[Sync] SKIP pull overwrite {local_tbl} {pk}={row_id} (local has unsynced changes)")
                        continue

                    # Compare updated_at timestamps for conflict resolution
                    cloud_updated = row.get("updated_at")
                    local_updated = local_info.get("updated_at")
                    if cloud_updated and local_updated and cloud_updated <= local_updated:
                        continue  # Local is newer or same, skip

                    non_pk_cols = [c for c in columns if c != pk]
                    if not non_pk_cols:
                        continue
                    set_clause = ", ".join(f"{c} = %s" for c in non_pk_cols)
                    update_values = [clean_row[c] for c in non_pk_cols] + [row_id]
                    try:
                        local_cur.execute(
                            f"UPDATE {local_tbl} SET {set_clause}, is_synced = TRUE WHERE {pk} = %s",
                            update_values
                        )
                        local_conn.commit()
                        if local_cur.rowcount > 0:
                            updated_count += 1
                    except Exception as e:
                        local_conn.rollback()
                        fail_count += 1
                        last_error = str(e)[:200]

            local_cur.close()

            if pulled_count > 0 or updated_count > 0:
                msg = []
                if pulled_count: msg.append(f"{pulled_count} new")
                if updated_count: msg.append(f"{updated_count} updated")
                self._log_activity(local_tbl, "PULL", "SUCCESS", ", ".join(msg) + " rows from cloud")
            if fail_count > 0:
                self._log_activity(local_tbl, "PULL", "FAILED", f"{fail_count} rows failed: {last_error}")

        except Exception as e:
            self._log_activity(local_tbl, "PULL", "FAILED", f"Local connection error: {e}")
        finally:
            if local_conn:
                try: local_conn.close()
                except: pass

    # ─── Logging ─────────────────────────────────────────────────── #

    def _log_activity(self, table, action, status, detail=""):
        entry = {
            "table": table,
            "action": action,
            "status": status,
            "detail": detail,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.sync_log.insert(0, entry)
        # Keep only last 50 entries
        self.sync_log = self.sync_log[:50]
