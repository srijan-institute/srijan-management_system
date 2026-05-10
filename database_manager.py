"""
database_manager.py
-------------------
Handles all MySQL interactions for the Student Fee Management System.
Completely decoupled from the UI layer.
"""

import mysql.connector
from mysql.connector import pooling, Error
from datetime import date, timedelta
import threading
import time
import uuid

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_CONFIG = { "host": "localhost", "user": "root", "password": "1123", "database": "srijan_v2" }
POOL_SIZE = 10



class DatabaseManager:
    """Manages all database operations using a persistent connection pool. Singleton pattern."""
    
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(DatabaseManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.pool = None
        self.connect()

    def _heartbeat(self):
        """Removed: No longer needed as we use fresh connections for every query."""
        pass

    def connect(self):
        """Establish a connection pool, create DB/tables if missing, and run column migrations."""
        try:
            # Connect without DB to ensure it exists
            temp_conn = mysql.connector.connect(host=DB_CONFIG["host"], user=DB_CONFIG["user"], password=DB_CONFIG["password"])
            temp_cur = temp_conn.cursor()
            temp_cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            temp_cur.close()
            temp_conn.close()

            class SyncConnectionProvider:
                def get_connection(self):
                    import time
                    retries = 3
                    delay = 1
                    for i in range(retries):
                        try:
                            return mysql.connector.connect(**DB_CONFIG)
                        except mysql.connector.Error as e:
                            if i == retries - 1:
                                raise e
                            time.sleep(delay)
                            delay *= 2
                    
            self.pool = SyncConnectionProvider()
            
            conn = self.pool.get_connection()
            conn.autocommit = True
            cursor = conn.cursor()
            
            # ── Core Tables (always created on startup) ──────────────────────────
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id                VARCHAR(36) PRIMARY KEY,
                    username          VARCHAR(50) UNIQUE NOT NULL,
                    password_hash     VARCHAR(255) NOT NULL,
                    role              VARCHAR(20) DEFAULT 'staff',
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT TRUE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS academic_years (
                    id                VARCHAR(36) PRIMARY KEY,
                    year_label        VARCHAR(20) UNIQUE NOT NULL,
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT TRUE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id                      VARCHAR(36) PRIMARY KEY,
                    name                    VARCHAR(100) NOT NULL,
                    father_name             VARCHAR(100) NOT NULL,
                    dob                     DATE NOT NULL,
                    phone                   VARCHAR(60) DEFAULT '',
                    address                 TEXT,
                    course                  VARCHAR(100) NOT NULL,
                    total_course_fee        DECIMAL(10,2) NOT NULL,
                    discount                DECIMAL(10,2) DEFAULT 0,
                    enrolled_on             DATETIME DEFAULT CURRENT_TIMESTAMP,
                    course_duration_months  INT DEFAULT 12,
                    fee_frequency           VARCHAR(20) DEFAULT 'Monthly',
                    admission_date          DATE,
                    subjects                VARCHAR(500) DEFAULT '',
                    gender                  VARCHAR(20) DEFAULT 'Not Specified',
                    category                VARCHAR(20) DEFAULT 'General',
                    member_id               VARCHAR(50) DEFAULT '',
                    course_type             VARCHAR(50) DEFAULT 'Annual',
                    academic_year           VARCHAR(20) DEFAULT '',
                    is_advance_booking      BOOLEAN DEFAULT FALSE,
                    is_deleted              BOOLEAN DEFAULT FALSE,
                    is_synced               BOOLEAN DEFAULT FALSE,
                    last_sync_attempt       DATETIME,
                    sync_error_log          TEXT,
                    updated_at              DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS installment_schedules (
                    id                VARCHAR(36) PRIMARY KEY,
                    student_id        VARCHAR(36) NOT NULL,
                    inst_no           INT NOT NULL,
                    due_date          DATE NOT NULL,
                    amount_due        DECIMAL(10,2) NOT NULL,
                    amount_paid       DECIMAL(10,2) DEFAULT 0,
                    split_due_date    DATE DEFAULT NULL,
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    p_id              VARCHAR(36) PRIMARY KEY,
                    student_id        VARCHAR(36) NOT NULL,
                    amount_paid       DECIMAL(10,2) NOT NULL,
                    payment_date      DATE NOT NULL,
                    month_name        VARCHAR(20) DEFAULT '',
                    payment_info      VARCHAR(100) DEFAULT '',
                    payment_mode      VARCHAR(50) DEFAULT 'Online',
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS deleted_students (
                    id                  VARCHAR(36) PRIMARY KEY,
                    student_id          VARCHAR(36) NOT NULL,
                    student_name        VARCHAR(100) NOT NULL,
                    student_data        LONGTEXT NOT NULL,
                    payments_snapshot   LONGTEXT,
                    installments_snapshot LONGTEXT,
                    deleted_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
                    deleted_by          VARCHAR(50) DEFAULT 'admin',
                    is_synced           BOOLEAN DEFAULT FALSE,
                    last_sync_attempt   DATETIME,
                    sync_error_log      TEXT,
                    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)



            cursor.execute("""
                CREATE TABLE IF NOT EXISTS inquiries (
                    id                VARCHAR(36) PRIMARY KEY,
                    name              VARCHAR(100) NOT NULL,
                    phone             VARCHAR(60) NOT NULL,
                    address           TEXT,
                    course            VARCHAR(100) NOT NULL,
                    status            VARCHAR(50) DEFAULT 'Pending',
                    notes             TEXT,
                    academic_year     VARCHAR(20) DEFAULT '',
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS invoices (
                    id                VARCHAR(36) PRIMARY KEY,
                    invoice_no        VARCHAR(50) NOT NULL UNIQUE,
                    student_id        VARCHAR(36) NOT NULL,
                    student_name      VARCHAR(100) NOT NULL,
                    invoice_date      DATE NOT NULL,
                    due_date          DATE NOT NULL,
                    base_amount       DECIMAL(10,2) NOT NULL,
                    discount          DECIMAL(10,2) DEFAULT 0,
                    gst_pct           DECIMAL(5,2) DEFAULT 0,
                    amount_paid       DECIMAL(10,2) DEFAULT 0,
                    amount_due        DECIMAL(10,2) DEFAULT 0,
                    payment_mode      VARCHAR(50) DEFAULT 'Pending',
                    file_path         TEXT,
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS student_marks (
                    id                VARCHAR(36) PRIMARY KEY,
                    student_id        VARCHAR(36) NOT NULL,
                    exam_type         VARCHAR(100) NOT NULL,
                    exam_date         DATE NOT NULL,
                    subject           VARCHAR(100) NOT NULL,
                    marks_obtained    DECIMAL(5,2) NOT NULL,
                    total_marks       DECIMAL(5,2) NOT NULL,
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS staff_members (
                    id                VARCHAR(36) PRIMARY KEY,
                    staff_id          VARCHAR(20) UNIQUE,
                    name              VARCHAR(100) NOT NULL,
                    phone             VARCHAR(60),
                    address           TEXT,
                    work_type         VARCHAR(100),
                    base_salary       DECIMAL(10,2) DEFAULT 0,
                    join_date         DATE,
                    status            VARCHAR(50) DEFAULT 'Active',
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_deleted        BOOLEAN DEFAULT FALSE,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS staff_payroll (
                    id              VARCHAR(36) PRIMARY KEY,
                    staff_id        VARCHAR(36) NOT NULL,
                    academic_year   VARCHAR(20) NOT NULL,
                    payment_period  VARCHAR(50),
                    days_worked     INT DEFAULT 0,
                    base_amount     DECIMAL(10,2) DEFAULT 0,
                    incentive       DECIMAL(10,2) DEFAULT 0,
                    bonus           DECIMAL(10,2) DEFAULT 0,
                    total_paid      DECIMAL(10,2) DEFAULT 0,
                    payment_date    DATE,
                    remarks         TEXT,
                    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_deleted      BOOLEAN DEFAULT FALSE,
                    is_synced       BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log  TEXT,
                    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (staff_id) REFERENCES staff_members(id)
                        ON DELETE CASCADE
                )
            """)

            # ── Sync columns migration (add if missing on older installs) ──────
            # Since we started fresh, no migration for `updated_at` needed, but kept for safety
            migrations = [
                ("users", "updated_at", "ALTER TABLE users ADD COLUMN updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
                # New fields
                ("students", "medium", "ALTER TABLE students ADD COLUMN medium VARCHAR(20) DEFAULT 'Hindi'"),
                ("installment_schedules", "remark", "ALTER TABLE installment_schedules ADD COLUMN remark TEXT NULL"),
                ("installment_schedules", "last_reminded_at", "ALTER TABLE installment_schedules ADD COLUMN last_reminded_at DATETIME NULL"),
                ("students", "status", "ALTER TABLE students ADD COLUMN status VARCHAR(20) DEFAULT 'ACTIVE'"),
            ]
            
            # Add is_deleted migration to all tables
            all_tables = ["users", "academic_years", "students", "installment_schedules", "payments", 
                          "inquiries", "invoices", "student_marks", "staff_members", "staff_payroll"]
            for tbl in all_tables:
                migrations.append((tbl, "is_deleted", f"ALTER TABLE {tbl} ADD COLUMN is_deleted BOOLEAN DEFAULT FALSE"))
                
            # ── Safe column existence check using INFORMATION_SCHEMA ──────────
            def _col_exists(cur, table, col):
                cur.execute("""
                    SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND COLUMN_NAME = %s
                """, (DB_CONFIG["database"], table, col))
                return cur.fetchone()[0] > 0

            for tbl, col, alter_sql in migrations:
                try:
                    if not _col_exists(cursor, tbl, col):
                        cursor.execute(alter_sql)
                except Exception:
                    pass

            try:
                if not _col_exists(cursor, "payments", "payment_mode"):
                    cursor.execute("ALTER TABLE payments ADD COLUMN payment_mode VARCHAR(50) DEFAULT 'Online'")
            except Exception:
                pass

            extra_migrations = [
                ("installment_schedules", "reminder_date",
                 "ALTER TABLE installment_schedules ADD COLUMN reminder_date DATETIME NULL"),
                ("installment_schedules", "payment_mode",
                 "ALTER TABLE installment_schedules ADD COLUMN payment_mode VARCHAR(50) DEFAULT 'Online'"),
            ]
            for tbl, col, alter_sql in extra_migrations:
                try:
                    if not _col_exists(cursor, tbl, col):
                        cursor.execute(alter_sql)
                except Exception:
                    pass


            # ── Deterministic RBAC Upsert ─────────────────────────────────────
            # Fixed UUIDs ensure the same record is upserted every startup.
            # No DELETE — Supabase sync IDs stay stable across all devices.
            import hashlib as _hl
            RBAC_ACCOUNTS = [
                (
                    "00000000-0000-0000-0000-000000000001",  # Fixed UUID for admin
                    "admin",
                    _hl.sha256("Navin@2612".encode()).hexdigest(),
                    "admin"
                ),
                (
                    "00000000-0000-0000-0000-000000000002",  # Fixed UUID for srijan123
                    "srijan123",
                    _hl.sha256("Srijan@2003".encode()).hexdigest(),
                    "staff"
                ),
            ]

            # 1. Cleanup old local legacy accounts (random UUIDs) that might cause push conflicts
            fixed_ids = [acc[0] for acc in RBAC_ACCOUNTS]
            format_strings = ','.join(['%s'] * len(fixed_ids))
            cursor.execute(f"DELETE FROM users WHERE id NOT IN ({format_strings})", tuple(fixed_ids))

            # 2. Upsert the official accounts
            # NOTE: ON DUPLICATE KEY UPDATE intentionally does NOT update password_hash.
            # This preserves any password changes made via the Forgot Password feature
            # across app restarts. Only username and role are refreshed on conflict.
            for uid, username, pw_hash, role in RBAC_ACCOUNTS:
                cursor.execute(
                    """
                    INSERT INTO users (id, username, password_hash, role, is_synced)
                    VALUES (%s, %s, %s, %s, FALSE)
                    ON DUPLICATE KEY UPDATE
                        username  = VALUES(username),
                        role      = VALUES(role),
                        is_synced = FALSE
                    """,
                    (uid, username, pw_hash, role)
                )
                print(f"[DB] RBAC Upsert OK: {username} ({role})")

            cursor.close()
            conn.close()
            print(f"[DB] Connected to Local MySQL ({DB_CONFIG['database']}).")

        except Error as e:
            raise ConnectionError(f"Database Connection/Setup Error: {e}")


    def close(self):
        """No pooling used, so nothing to close globally."""
        pass

    # ------------------------------------------------------------------ #
    #  Authentication                                                      #
    # ------------------------------------------------------------------ #

    def authenticate(self, username: str, password: str) -> dict | None:
        """Verify username and password, return user dict if valid."""
        import hashlib
        pw_hash = hashlib.sha256(password.encode()).hexdigest()
        if not self.pool: return None
        conn = self.pool.get_connection()
        sql = "SELECT id, username, role FROM users WHERE username = %s AND password_hash = %s"
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (username, pw_hash))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    def change_password(self, username: str, new_password: str) -> bool:
        """Update the password hash for a given username. Returns True if updated."""
        import hashlib
        pw_hash = hashlib.sha256(new_password.encode()).hexdigest()
        if not self.pool: return False
        conn = self.pool.get_connection()
        sql = "UPDATE users SET password_hash = %s WHERE username = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (pw_hash, username))
            conn.commit()
            return cursor.rowcount > 0
        except Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to change password: {e}")
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Student Operations                                                  #
    # ------------------------------------------------------------------ #

    def add_student(self, name: str, father_name: str, dob: str,
                    address: str, course: str, total_course_fee: float,
                    course_duration_months: int = 12,
                    fee_frequency: str = "Monthly",
                    admission_date: str = None,
                    phone: str = "",
                    subjects: str = "",
                    gender: str = "Not Specified",
                    category: str = "General",
                    course_type: str = "Annual",
                    academic_year: str = "",
                    is_advance_booking: bool = False,
                    discount: float = 0.0,
                    medium: str = "Hindi") -> str:
        """Insert a new student record and generate Member ID. Returns the new student UUID."""
        if not self.pool: return ""
        conn = self.pool.get_connection()
        from datetime import date as _date
        if not admission_date:
            admission_date = str(_date.today())
            
        new_id = str(uuid.uuid4())
        sql = """
            INSERT INTO students
              (id, name, father_name, dob, address, course, total_course_fee, discount,
               course_duration_months, fee_frequency, admission_date, phone, subjects, gender, category, course_type, academic_year, is_advance_booking, medium)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (new_id, name, father_name, dob, address, course,
                                 total_course_fee, discount, course_duration_months,
                                 fee_frequency, admission_date, phone, subjects, gender, category, course_type, academic_year, is_advance_booking, medium))
            
            # Generate Member ID: SRJN{YY}{XX}{NNN}
            # Extract Year (YY) from academic_year or current year
            if academic_year and "-" in academic_year:
                year_str = academic_year.split("-")[0][-2:]
            else:
                year_str = str(_date.today().year)[-2:]
                
            # Extract Class (XX)
            class_code = "13" # Droppers / Passout / Default
            if "DROPPER" in course.upper() or "PASSOUT" in course.upper(): class_code = "13"
            elif "12" in course: class_code = "12"
            elif "11" in course: class_code = "11"
            elif "10" in course: class_code = "10"
            elif "9" in course: class_code = "09"
            elif "8" in course: class_code = "08"
            elif "7" in course: class_code = "07"
            elif "6" in course: class_code = "06"
            elif "JEE" in course.upper() or "NEET" in course.upper(): class_code = "13"
            
            prefix = f"SRJN{year_str}{class_code}"
            
            # Find the highest serial number for this prefix
            cursor.execute(
                "SELECT member_id FROM students WHERE member_id LIKE %s ORDER BY member_id DESC LIMIT 1", 
                (f"{prefix}%",)
            )
            last_member = cursor.fetchone()
            if last_member and last_member[0] and last_member[0].startswith(prefix):
                try:
                    # Extract the serial part and increment
                    last_serial = int(last_member[0][len(prefix):])
                    next_serial = last_serial + 1
                except ValueError:
                    next_serial = 1
            else:
                next_serial = 1
                
            member_id = f"{prefix}{next_serial:03d}"
            cursor.execute("UPDATE students SET member_id = %s WHERE id = %s", (member_id, new_id))
            conn.commit()
            
            return new_id
        except Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to add student: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_all_students(self, academic_year_filter: str = "") -> list[dict]:
        """Return all students as a list of dicts. Filter by academic year if provided."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        where_clause = ""
        params = ()
        if academic_year_filter:
            where_clause = "WHERE (s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '') AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE"
            params = (academic_year_filter,)
        else:
            where_clause = "WHERE s.is_advance_booking = FALSE AND s.is_deleted = FALSE"
            
        sql = f"""
            SELECT s.id, s.name, s.father_name, s.dob, s.address, s.phone,
                   s.course, s.subjects, s.gender, s.category, s.member_id, s.course_type, s.total_course_fee,
                   s.medium,
                   COALESCE(s.discount, 0) AS discount,
                   s.academic_year, s.is_advance_booking,
                   COALESCE((SELECT SUM(p2.amount_paid) FROM payments p2 WHERE p2.student_id = s.id AND p2.month_name = 'Advance Booking'), 0) AS advance_payment,
                   COALESCE(SUM(p.amount_paid), 0) AS total_paid,
                   s.total_course_fee - COALESCE(s.discount, 0) - COALESCE(SUM(p.amount_paid), 0) AS balance
            FROM students s
            LEFT JOIN payments p ON s.id = p.student_id
            {where_clause}
            GROUP BY s.id
            ORDER BY s.enrolled_on DESC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Error as e:
            raise RuntimeError(f"Failed to fetch students: {e}")
        finally:
            cursor.close()
            conn.close()

    def search_students(self, query: str = "", course: str = "All", academic_year_filter: str = "", medium: str = "All", status_filter: str = "ACTIVE") -> list[dict]:
        """Search / filter students by name/ID, course, and optionally academic year."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        params = []
        conditions = ["s.is_advance_booking = FALSE", "s.is_deleted = FALSE"]
        
        if status_filter == "LEFT":
            conditions.append("s.status = 'LEFT'")
        elif status_filter == "ACTIVE":
            conditions.append("s.status != 'LEFT'")

        if query.strip():
            conditions.append("(s.name LIKE %s OR CAST(s.id AS CHAR) LIKE %s OR s.member_id LIKE %s)")
            like = f"%{query.strip()}%"
            params.extend([like, like, like])

        if course and course != "All":
            conditions.append("s.course = %s")
            params.append(course)
            
        if medium and medium != "All":
            conditions.append("s.medium = %s")
            params.append(medium)
            
        if academic_year_filter:
            # Show students whose academic year matches or is empty
            conditions.append("(s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '')")
            params.append(academic_year_filter)

        where_clause = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        sql = f"""
            SELECT s.id, s.name, s.father_name, s.dob, s.address, s.phone,
                   s.course, s.subjects, s.gender, s.category, s.member_id, s.course_type, s.total_course_fee,
                   s.medium, s.status,
                   COALESCE(s.discount, 0) AS discount,
                   s.academic_year, s.is_advance_booking,
                   COALESCE(s.course_duration_months, 12)  AS course_duration_months,
                   COALESCE(s.fee_frequency, 'Monthly')    AS fee_frequency,
                   s.admission_date,
                   COALESCE((SELECT SUM(p2.amount_paid) FROM payments p2 WHERE p2.student_id = s.id AND p2.month_name = 'Advance Booking'), 0) AS advance_payment,
                   COALESCE(SUM(p.amount_paid), 0) AS total_paid,
                   s.total_course_fee - COALESCE(s.discount, 0) - COALESCE(SUM(p.amount_paid), 0) AS balance
            FROM students s
            LEFT JOIN payments p ON s.id = p.student_id
            {where_clause}
            GROUP BY s.id
            ORDER BY s.member_id ASC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Error as e:
            raise RuntimeError(f"Failed to fetch students: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_advance_bookings(self, query: str = "", course: str = "All") -> list[dict]:
        """Fetch students marked as advance booking."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        params = []
        conditions = ["s.is_advance_booking = TRUE", "s.is_deleted = FALSE"]

        if query.strip():
            conditions.append("(s.name LIKE %s OR CAST(s.id AS CHAR) LIKE %s OR s.member_id LIKE %s)")
            like = f"%{query.strip()}%"
            params.extend([like, like, like])

        if course and course != "All":
            conditions.append("s.course = %s")
            params.append(course)

        where_clause = "WHERE " + " AND ".join(conditions)

        sql = f"""
            SELECT s.id, s.name, s.father_name, s.dob, s.address, s.phone,
                   s.course, s.subjects, s.gender, s.category, s.member_id, s.course_type, s.total_course_fee,
                   s.medium,
                   COALESCE(s.discount, 0) AS discount,
                   s.academic_year, s.is_advance_booking,
                   s.admission_date,
                   COALESCE(SUM(CASE WHEN p.month_name = 'Advance Booking' THEN p.amount_paid ELSE 0 END), 0) AS advance_payment,
                   COALESCE(SUM(p.amount_paid), 0)         AS total_paid,
                   s.total_course_fee - COALESCE(s.discount, 0) - COALESCE(SUM(p.amount_paid), 0) AS balance
            FROM students s
            LEFT JOIN payments p ON s.id = p.student_id
            {where_clause}
            GROUP BY s.id
            ORDER BY s.academic_year ASC, s.name ASC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_student_by_id(self, student_id: str) -> dict | None:
        """Return a single student's full record by ID."""
        if not self.pool: return None
        conn = self.pool.get_connection()
        sql = """
            SELECT s.id, s.name, s.father_name, s.dob, s.address, s.phone,
                   s.course, s.subjects, s.gender, s.category, s.member_id, s.course_type, s.total_course_fee,
                   s.medium,
                   COALESCE(s.discount, 0) AS discount,
                   s.academic_year, s.is_advance_booking,
                   COALESCE(s.course_duration_months, 12)  AS course_duration_months,
                   COALESCE(s.fee_frequency, 'Monthly')    AS fee_frequency,
                   s.admission_date,
                   COALESCE((SELECT SUM(p2.amount_paid) FROM payments p2 WHERE p2.student_id = s.id AND p2.month_name = 'Advance Booking'), 0) AS advance_payment,
                   COALESCE(SUM(p.amount_paid), 0) AS total_paid,
                   s.total_course_fee - COALESCE(s.discount, 0) - COALESCE(SUM(p.amount_paid), 0) AS balance
            FROM students s
            LEFT JOIN payments p ON s.id = p.student_id
            WHERE s.id = %s AND s.is_deleted = FALSE
            GROUP BY s.id
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (student_id,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    def update_student_personal_info(self, student_id: str, data: dict):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql1 = """
            UPDATE students
            SET name = %s, father_name = %s, phone = %s, dob = %s, gender = %s,
                category = %s, admission_date = %s, course_type = %s, address = %s, medium = %s
            WHERE id = %s
        """
        sql2 = "UPDATE invoices SET student_name = %s WHERE student_id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql1, (
                data.get("name"), data.get("father_name"), data.get("phone"), data.get("dob"),
                data.get("gender"), data.get("category"), data.get("admission_date"),
                data.get("course_type"), data.get("address"), data.get("medium"), student_id
            ))
            if data.get("name"):
                cursor.execute(sql2, (data.get("name"), student_id))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to update personal info: {e}")
        finally:
            cursor.close()
            conn.close()

    def admit_advance_student(self, student_id: str, total_fee: float, freq: int, admission_date: str, due_dates: list, custom_amts: list, discount: float = 0.0):
        """Convert an advance booking student to an active student, generating their installment schedule."""
        if not self.pool: return
        conn = self.pool.get_connection()
        try:
            write_cur = conn.cursor()
            write_cur.execute("""
                UPDATE students 
                SET is_advance_booking = FALSE,
                    total_course_fee = %s,
                    fee_frequency = %s,
                    admission_date = %s,
                    discount = %s
                WHERE id = %s
            """, (total_fee, str(freq), admission_date, discount, student_id))
            conn.commit()
            write_cur.close()
            conn.close()
            
            # Use the existing method to generate the installment schedule
            # Note: This method will put its own connection
            self.create_installment_schedule_custom(student_id, due_dates, custom_amts)
            
        except Exception as e:
            if 'write_cur' in locals(): write_cur.close()
            if conn: conn.close()
            raise RuntimeError(f"Failed to admit advance student: {e}")

    def get_all_courses(self) -> list[str]:
        """Return a distinct list of all courses."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT DISTINCT course FROM students ORDER BY course")
            return [row[0] for row in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Payment Operations                                                  #
    # ------------------------------------------------------------------ #

    def add_payment(self, student_id: str, amount_paid: float,
                    payment_date: str, month_name: str) -> str:
        """Insert a new payment record. Returns the new payment UUID."""
        if not self.pool: return ""
        conn = self.pool.get_connection()
        new_id = str(uuid.uuid4())
        sql = """
            INSERT INTO payments (p_id, student_id, amount_paid, payment_date, month_name, is_synced)
            VALUES (%s, %s, %s, %s, %s, FALSE)
        """
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (new_id, student_id, amount_paid, payment_date, month_name))
            conn.commit()
            return new_id
        except Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to add payment: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_academic_years(self) -> list:
        if not self.pool: return []
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT year_label FROM academic_years ORDER BY year_label DESC")
            return [row[0] for row in cursor.fetchall()]
        except Exception:
            return []
        finally:
            cursor.close()
            conn.close()

    def add_academic_year(self, year_label: str):
        if not year_label or not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            # Check if already exists
            cursor.execute("SELECT id FROM academic_years WHERE year_label = %s", (year_label,))
            if cursor.fetchone() is None:
                new_id = str(uuid.uuid4())
                cursor.execute("INSERT INTO academic_years (id, year_label) VALUES (%s, %s)", (new_id, year_label))
            conn.commit()
        except Exception:
            conn.rollback()
        finally:
            cursor.close()
            conn.close()
            
    def get_payments_for_student(self, student_id: str) -> list[dict]:
        """Return all payment records for a given student."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT *
            FROM payments
            WHERE student_id = %s
            ORDER BY payment_date DESC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (student_id,))
            rows = cursor.fetchall()
            # Ensure month_name key always exists (backward compat)
            for r in rows:
                if 'month_name' not in r or r['month_name'] is None:
                    r['month_name'] = ""
            return rows
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Dashboard & Defaulters                                              #
    # ------------------------------------------------------------------ #

    def get_dashboard_stats(self, inst_filter: int = None, academic_year_filter: str = "") -> dict:
        if not self.pool: return {}
        conn = self.pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            stats = {
                "total_students": 0,
                "total_collected": 0,
                "total_pending": 0,
                "total_overdue": 0,
                "total_current_due": 0,
                "overdue_details": []
            }
            
            where_ay = ""
            params_ay = ()
            if academic_year_filter:
                where_ay = " AND (academic_year = %s OR academic_year IS NULL OR academic_year = '')"
                params_ay = (academic_year_filter,)
                
            cursor.execute(f"SELECT COUNT(*) as count FROM students WHERE is_advance_booking = FALSE AND is_deleted = FALSE AND status != 'LEFT'{where_ay}", params_ay)
            stats["total_students"] = cursor.fetchone()["count"]

            if inst_filter is not None:
                inst_where = " AND (s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '')" if academic_year_filter else ""
                inst_params = (inst_filter, academic_year_filter) if academic_year_filter else (inst_filter,)

                cursor.execute(f"""
                    SELECT COALESCE(SUM(i.amount_paid), 0) as collected
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE i.inst_no = %s AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE {inst_where}
                """, inst_params)
                stats["total_collected"] = cursor.fetchone()["collected"]

                cursor.execute(f"""
                    SELECT COALESCE(SUM(i.amount_due - i.amount_paid), 0) as pending
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE i.inst_no = %s AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE AND i.amount_due > i.amount_paid {inst_where}
                """, inst_params)
                stats["total_pending"] = cursor.fetchone()["pending"]
                
                from datetime import date
                today_str = str(date.today())
                cursor.execute(f"""
                    SELECT COALESCE(SUM(i.amount_due - i.amount_paid), 0) as overdue
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE i.inst_no = %s AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE AND i.amount_due > i.amount_paid AND i.due_date < %s
                """, (inst_filter, today_str))
                stats["total_overdue"] = cursor.fetchone()["overdue"]
            else:
                if academic_year_filter:
                    cursor.execute("""
                        SELECT COALESCE(SUM(p.amount_paid), 0) as collected
                        FROM payments p
                        JOIN students s ON p.student_id = s.id
                        WHERE s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND p.is_deleted = FALSE AND (s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '')
                    """, (academic_year_filter,))
                else:
                    cursor.execute("""
                        SELECT COALESCE(SUM(p.amount_paid), 0) as collected
                        FROM payments p
                        JOIN students s ON p.student_id = s.id
                        WHERE s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND p.is_deleted = FALSE
                    """)
                stats["total_collected"] = cursor.fetchone()["collected"]

                cursor.execute(f"""
                    SELECT COALESCE(SUM(i.amount_due - i.amount_paid), 0) as pending
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE i.amount_due > i.amount_paid AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE{where_ay}
                """, params_ay)
                stats["total_pending"] = cursor.fetchone()["pending"]

                from datetime import date
                today_str = str(date.today())
                cursor.execute("""
                    SELECT COALESCE(SUM(i.amount_due - i.amount_paid), 0) as overdue
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE i.amount_due > i.amount_paid AND i.due_date < %s AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE
                """, (today_str,))
                stats["total_overdue"] = cursor.fetchone()["overdue"]

            # Current installment due: sum of each student's earliest unpaid installment
            cursor.execute(f"""
                SELECT COALESCE(SUM(i.amount_due - i.amount_paid), 0) AS cur_due
                FROM installment_schedules i
                JOIN students s ON i.student_id = s.id
                WHERE s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE
                  AND i.amount_due > i.amount_paid
                  AND i.id = (
                      SELECT i2.id FROM installment_schedules i2
                      WHERE i2.student_id = i.student_id AND i2.is_deleted = FALSE
                        AND i2.amount_due > i2.amount_paid
                      ORDER BY i2.due_date ASC, i2.inst_no ASC
                      LIMIT 1
                  ){where_ay}
            """, params_ay)
            stats["total_current_due"] = cursor.fetchone()["cur_due"]

            from datetime import date
            today_str = str(date.today())
            overdue_sql = """
                SELECT s.id, s.name, COUNT(i.id) as months, SUM(i.amount_due - i.amount_paid) as amount, s.member_id
                FROM students s
                JOIN installment_schedules i ON s.id = i.student_id
                WHERE i.amount_due > i.amount_paid AND i.due_date < %s AND s.is_advance_booking = FALSE AND s.is_deleted = FALSE AND i.is_deleted = FALSE
            """
            od_params = [today_str]
            if inst_filter is not None:
                overdue_sql += " AND i.inst_no = %s"
                od_params.append(inst_filter)
                
            overdue_sql += " AND (s.status IS NULL OR s.status != 'LEFT') GROUP BY s.id, s.name, s.member_id ORDER BY amount DESC LIMIT 10"

            cursor.execute(overdue_sql, tuple(od_params))
            stats["overdue_details"] = cursor.fetchall()
            
            # Total amount collected from LEFT students
            cursor.execute("""
                SELECT COALESCE(SUM(p.amount_paid), 0) as left_amount, COUNT(DISTINCT s.id) as left_count
                FROM students s
                LEFT JOIN payments p ON s.id = p.student_id AND p.is_deleted = FALSE
                WHERE s.status = 'LEFT' AND s.is_deleted = FALSE
            """)
            left_row = cursor.fetchone()
            stats["total_left_amount"] = left_row["left_amount"] or 0
            stats["total_left_students"] = left_row["left_count"] or 0
            return stats

        finally:
            cursor.close()
            conn.close()

    def get_course_distribution(self, academic_year_filter: str = "") -> dict:
        if not self.pool: return {}
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            if academic_year_filter:
                cursor.execute("SELECT course, COUNT(*) FROM students WHERE is_advance_booking = FALSE AND is_deleted = FALSE AND (academic_year = %s OR academic_year IS NULL OR academic_year = '') GROUP BY course", (academic_year_filter,))
            else:
                cursor.execute("SELECT course, COUNT(*) FROM students WHERE is_advance_booking = FALSE AND is_deleted = FALSE GROUP BY course")
            return {row[0]: row[1] for row in cursor.fetchall()}
        finally:
            cursor.close()
            conn.close()

    def get_defaulters(self) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT s.id, s.name, s.course, s.phone,
                   SUM(i.amount_due - i.amount_paid) AS total_overdue,
                   COUNT(i.id) AS overdue_installments,
                   MIN(i.due_date) AS oldest_due_date
            FROM students s
            JOIN installment_schedules i ON s.id = i.student_id
            WHERE i.amount_due > i.amount_paid AND i.due_date < %s AND s.is_deleted = FALSE AND i.is_deleted = FALSE
            GROUP BY s.id, s.name, s.course, s.phone
            ORDER BY total_overdue DESC
        """
        from datetime import date
        today_str = str(date.today())
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (today_str,))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_upcoming_reminders(self, days: int = 7) -> list[dict]:
        if not self.pool: return []
        from datetime import date, timedelta
        conn = self.pool.get_connection()
        # MySQL does not support parameterized INTERVAL — compute cutoff in Python
        cutoff = str(date.today() + timedelta(days=days))
        today  = str(date.today())
        sql = """
            SELECT s.id, s.name, s.course, s.phone,
                   i.inst_no, i.due_date, (i.amount_due - i.amount_paid) AS amount_due
            FROM students s
            JOIN installment_schedules i ON s.id = i.student_id
            WHERE i.amount_due > i.amount_paid AND s.is_deleted = FALSE AND i.is_deleted = FALSE
              AND i.due_date BETWEEN %s AND %s
            ORDER BY i.due_date ASC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (today, cutoff))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Installments                                                        #
    # ------------------------------------------------------------------ #

    def get_installments(self, student_id: str) -> list[dict]:
        from datetime import date, timedelta
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT * FROM installment_schedules
            WHERE student_id = %s
            ORDER BY inst_no ASC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (student_id,))
            rows = cursor.fetchall()
            today = date.today()
            has_past_due = False
            for r in rows:
                paid    = float(r['amount_paid'])
                due_amt = float(r['amount_due'])
                dd      = r['due_date']
                
                if isinstance(dd, str):
                    dd = date.fromisoformat(dd[:10])

                if paid >= due_amt - 0.01:
                    r['status'] = 'PAID'
                else:
                    if has_past_due:
                        r['status'] = 'OVERDUE'
                    elif paid > 0:
                        if dd < today:
                            r['status'] = 'OVERDUE'
                            has_past_due = True
                        else:
                            r['status'] = 'PARTIAL'
                    elif dd < today:
                        r['status'] = 'OVERDUE'
                        has_past_due = True
                    elif dd <= today + timedelta(days=3):
                        r['status'] = 'DUE SOON'
                    else:
                        r['status'] = 'UPCOMING'
            return rows
        finally:
            cursor.close()
            conn.close()

    def save_installment_remark(self, inst_id: str, remark: str) -> None:
        """Save/update the remark text for a specific installment row."""
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE installment_schedules SET remark = %s WHERE id = %s",
                (remark.strip(), inst_id)
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to save remark: {e}")
        finally:
            cursor.close()
            conn.close()

    def set_installment_reminded(self, inst_id: str) -> None:
        """Set the last_reminded_at timestamp to now."""
        from datetime import datetime
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                "UPDATE installment_schedules SET last_reminded_at = %s WHERE id = %s",
                (now, inst_id)
            )
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to set reminder timestamp: {e}")
        finally:
            cursor.close()
            conn.close()

    def create_installment_schedule(self, student_id: str, n: int, total_fee: float, admission_date: str, duration_months: int) -> None:
        from utils.fee_calculator import compute_due_dates
        if not self.pool: return
        conn = self.pool.get_connection()
        amt = round(total_fee / n, 2)
        due_dates = compute_due_dates(n, admission_date, duration_months)
        cursor = conn.cursor()
        try:
            for i, dd in enumerate(due_dates):
                inst_id = str(uuid.uuid4())
                cursor.execute("""
                    INSERT INTO installment_schedules (id, student_id, inst_no, due_date, amount_due, is_synced)
                    VALUES (%s, %s, %s, %s, %s, FALSE)
                """, (inst_id, student_id, i + 1, str(dd), amt))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to create schedule: {e}")
        finally:
            cursor.close()
            conn.close()

    def create_installment_schedule_custom(self, student_id: str, due_dates: list, amounts: list) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            for i, (dd, amt) in enumerate(zip(due_dates, amounts)):
                inst_id = str(uuid.uuid4())
                cursor.execute("""
                    INSERT INTO installment_schedules (id, student_id, inst_no, due_date, amount_due, is_synced)
                    VALUES (%s, %s, %s, %s, %s, FALSE)
                """, (inst_id, student_id, i + 1, str(dd), round(float(amt), 2)))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to create custom schedule: {e}")
        finally:
            cursor.close()
            conn.close()

    def mark_installment_paid(self, schedule_id: str, paid_amount: float):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = """
            UPDATE installment_schedules
            SET amount_paid = %s, is_synced = FALSE
            WHERE id = %s
        """
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (paid_amount, schedule_id))
            conn.commit()
        except Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to mark installment paid: {e}")
        finally:
            cursor.close()
            conn.close()


    # record_installment_payment is defined below at line ~1328 (the correct version using inst_id)

    def get_all_installments(self) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT s.name as student_name, s.course, s.phone, s.member_id,
                   i.*
            FROM installment_schedules i
            JOIN students s ON i.student_id = s.id
            ORDER BY i.due_date ASC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Invoices                                                            #
    # ------------------------------------------------------------------ #

    def save_invoice(self, invoice_no: str, student_id: str, student_name: str,
                     invoice_date: str, due_date: str, base_amount: float,
                     discount: float, gst_pct: float, amount_paid: float,
                     amount_due: float, payment_mode: str, file_path: str):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = """
            INSERT INTO invoices
              (id, invoice_no, student_id, student_name, invoice_date, due_date,
               base_amount, discount, gst_pct, amount_paid, amount_due,
               payment_mode, file_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            inv_id = str(uuid.uuid4())
            cursor.execute(sql, (inv_id, invoice_no, student_id, student_name, invoice_date,
                                 due_date, base_amount, discount, gst_pct,
                                 amount_paid, amount_due, payment_mode, file_path))
            conn.commit()
        except Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to save invoice: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_all_invoices(self) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = "SELECT * FROM invoices WHERE is_deleted = FALSE ORDER BY created_at DESC"
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def delete_invoice(self, invoice_id: str):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = "UPDATE invoices SET is_deleted = TRUE, is_synced = FALSE WHERE id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (invoice_id,))
            conn.commit()
        except Error as e:
            conn.rollback()
            raise RuntimeError(f"Failed to delete invoice: {e}")
        finally:
            cursor.close()
            conn.close()

    def delete_student(self, student_id: str, deleted_by: str = "admin"):
        """Archive student to deleted_students table, then soft-delete from active tables."""
        import json, decimal
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            # 1. Fetch full student record
            cursor.execute("SELECT * FROM students WHERE id = %s", (student_id,))
            student = cursor.fetchone()
            if not student:
                raise ValueError("Student not found.")

            # 2. Fetch all payments
            cursor.execute("SELECT * FROM payments WHERE student_id = %s AND is_deleted = FALSE", (student_id,))
            payments = cursor.fetchall()

            # 3. Fetch all installments
            cursor.execute("SELECT * FROM installment_schedules WHERE student_id = %s", (student_id,))
            installments = cursor.fetchall()

            # JSON-serialize (handle date, Decimal, etc.)
            def _serialize(obj):
                if isinstance(obj, (datetime,)):
                    return obj.isoformat()
                from datetime import date as _date
                if isinstance(obj, _date):
                    return obj.isoformat()
                if isinstance(obj, decimal.Decimal):
                    return float(obj)
                if isinstance(obj, bytes):
                    return obj.decode("utf-8", errors="replace")
                return str(obj)

            student_json       = json.dumps(dict(student),        default=_serialize)
            payments_json      = json.dumps([dict(p) for p in payments],      default=_serialize)
            installments_json  = json.dumps([dict(i) for i in installments],  default=_serialize)

            # 4. Insert into deleted_students archive
            archive_id = str(uuid.uuid4())
            write_cur = conn.cursor()
            write_cur.execute("""
                INSERT INTO deleted_students
                    (id, student_id, student_name, student_data, payments_snapshot, installments_snapshot, deleted_by, is_synced)
                VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE)
            """, (archive_id, student_id, student["name"], student_json, payments_json, installments_json, deleted_by))

            # 5. Soft-delete from active tables
            write_cur.execute("UPDATE students SET is_deleted = TRUE, is_synced = FALSE WHERE id = %s", (student_id,))
            write_cur.execute("UPDATE installment_schedules SET is_deleted = TRUE, is_synced = FALSE WHERE student_id = %s", (student_id,))
            write_cur.execute("UPDATE payments SET is_deleted = TRUE, is_synced = FALSE WHERE student_id = %s", (student_id,))
            write_cur.execute("UPDATE invoices SET is_deleted = TRUE, is_synced = FALSE WHERE student_id = %s", (student_id,))
            write_cur.execute("UPDATE student_marks SET is_deleted = TRUE, is_synced = FALSE WHERE student_id = %s", (student_id,))

            conn.commit()
            write_cur.close()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to archive student: {e}")
        finally:
            cursor.close()
            conn.close()

    def restore_student(self, archive_id: str):
        """Restore a student from deleted_students archive back to active tables."""
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM deleted_students WHERE id = %s", (archive_id,))
            record = cursor.fetchone()
            if not record:
                raise ValueError("Archive record not found.")

            student_id = record["student_id"]
            write_cur = conn.cursor()

            # Un-soft-delete
            write_cur.execute(
                "UPDATE students SET is_deleted = FALSE, is_synced = FALSE, updated_at = NOW() WHERE id = %s",
                (student_id,)
            )
            write_cur.execute(
                "UPDATE installment_schedules SET is_deleted = FALSE, is_synced = FALSE, updated_at = NOW() WHERE student_id = %s",
                (student_id,)
            )
            write_cur.execute(
                "UPDATE payments SET is_deleted = FALSE, is_synced = FALSE, updated_at = NOW() WHERE student_id = %s",
                (student_id,)
            )
            write_cur.execute(
                "UPDATE invoices SET is_deleted = FALSE, is_synced = FALSE, updated_at = NOW() WHERE student_id = %s",
                (student_id,)
            )
            write_cur.execute(
                "UPDATE student_marks SET is_deleted = FALSE, is_synced = FALSE, updated_at = NOW() WHERE student_id = %s",
                (student_id,)
            )

            # Remove archive record
            write_cur.execute("DELETE FROM deleted_students WHERE id = %s", (archive_id,))
            conn.commit()
            write_cur.close()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to restore student: {e}")
        finally:
            cursor.close()
            conn.close()

    def clear_deleted_student(self, archive_id: str, student_id: str, local_only: bool = True):
        """
        Permanently wipe a deleted student record.
        local_only=True  → only removes from local MySQL (use on secondary/laptop device)
        local_only=False → removes from local + Supabase cloud (full permanent wipe)
        """
        if not self.pool: return

        if not local_only:
            # Cloud-first permanent delete
            try:
                from sync_worker import SUPABASE_DSN
                import psycopg2
                cloud_conn = psycopg2.connect(SUPABASE_DSN)
                cloud_cur = cloud_conn.cursor()
                cloud_cur.execute("DELETE FROM deleted_students WHERE id = %s", (archive_id,))
                cloud_cur.execute("DELETE FROM installment_schedules WHERE student_id = %s", (student_id,))
                cloud_cur.execute("DELETE FROM payments WHERE student_id = %s", (student_id,))
                cloud_cur.execute("DELETE FROM students WHERE id = %s", (student_id,))
                cloud_conn.commit()
                cloud_cur.close()
                cloud_conn.close()
            except Exception as e:
                raise RuntimeError(f"Cloud delete failed: {e}")

        # Local permanent delete
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM deleted_students WHERE id = %s", (archive_id,))
            cursor.execute("DELETE FROM student_marks WHERE student_id = %s", (student_id,))
            cursor.execute("DELETE FROM installment_schedules WHERE student_id = %s", (student_id,))
            cursor.execute("DELETE FROM payments WHERE student_id = %s", (student_id,))
            cursor.execute("DELETE FROM invoices WHERE student_id = %s", (student_id,))
            cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Local permanent delete failed: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_deleted_students(self) -> list[dict]:
        """Fetch all archived/deleted students for the Delete History page."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM deleted_students ORDER BY deleted_at DESC")
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()


    def mark_student_left(self, student_id: str):
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            # First, attempt to update Supabase directly
            try:
                from sync_worker import SUPABASE_DSN
                import psycopg2
                cloud_conn = psycopg2.connect(SUPABASE_DSN)
                cloud_cur = cloud_conn.cursor()
                
                # We do a hard delete on Supabase for the unpaid installments to keep cloud clean
                cloud_cur.execute("DELETE FROM installment_schedules WHERE student_id = %s AND amount_due > amount_paid + 0.01", (student_id,))
                
                # Update status
                cloud_cur.execute("UPDATE students SET status = 'LEFT' WHERE id = %s", (student_id,))
                
                cloud_conn.commit()
                cloud_cur.close()
                cloud_conn.close()
            except Exception as e:
                # If cloud fails, abort the entire operation
                raise RuntimeError(f"Cloud sync failed. Status NOT updated locally. Error: {e}")
                
            # Cloud succeeded, perform local soft-delete and status update
            # We set is_synced = TRUE since we already updated the cloud
            cursor.execute("UPDATE installment_schedules SET is_deleted = TRUE, is_synced = TRUE WHERE student_id = %s AND amount_due > amount_paid + 0.01", (student_id,))
            cursor.execute("UPDATE students SET status = 'LEFT', is_synced = TRUE WHERE id = %s", (student_id,))
            
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to mark student as LEFT: {e}")
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Missing UI Methods                                                  #
    # ------------------------------------------------------------------ #

    def save_invoice_record(self, data: dict):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = """
            INSERT INTO invoices
              (id, invoice_no, student_id, student_name, invoice_date, due_date,
               base_amount, discount, gst_pct, amount_paid, amount_due,
               payment_mode, file_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            inv_id = str(uuid.uuid4())
            cursor.execute(sql, (
                inv_id, data.get("invoice_no", ""), data.get("student_id", ""), data.get("student_name", ""),
                data.get("invoice_date", ""), data.get("due_date", ""), data.get("base_amount", 0),
                data.get("discount", 0), data.get("gst_pct", 0), data.get("amount_paid", 0),
                data.get("amount_due", 0), data.get("payment_mode", "Pending"), data.get("file_path", "")
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to save invoice record: {e}")
        finally:
            cursor.close()
            conn.close()

    def search_invoices(self, query: str) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT * FROM invoices 
            WHERE (invoice_no LIKE %s OR student_name LIKE %s) AND is_deleted = FALSE
            ORDER BY created_at DESC
        """
        like = f"%{query.strip()}%"
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (like, like))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def mark_installment_split(self, inst_id: str, split_date: str):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = "UPDATE installment_schedules SET split_due_date = %s, is_synced = FALSE WHERE id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (split_date, inst_id))
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    def update_installment(self, inst_id: str, new_date: str, new_due: float):
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = "UPDATE installment_schedules SET due_date = %s, amount_due = %s, is_synced = FALSE WHERE id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (new_date, new_due, inst_id))
            conn.commit()
        finally:
            cursor.close()
            conn.close()

    def add_single_installment(self, student_id: str, inst_no: int, due_date: str, amount_due: float) -> str:
        """Insert a single new installment row with a new UUID. Returns the new ID."""
        if not self.pool:
            raise RuntimeError("Database not connected.")
        import uuid
        new_id = str(uuid.uuid4())
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO installment_schedules (id, student_id, inst_no, due_date, amount_due, is_synced) "
                "VALUES (%s, %s, %s, %s, %s, FALSE)",
                (new_id, student_id, inst_no, due_date, amount_due)
            )
            conn.commit()
            return new_id
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to add installment: {e}")
        finally:
            cursor.close()
            conn.close()

    def delete_installment(self, inst_id: str):
        """Hard delete a single installment from Cloud and Local (Cloud-First)."""
        if not self.pool:
            raise RuntimeError("Database not connected.")

        # 0. Internet Gatekeeper
        self._require_cloud_connection()

        # 1. Cloud delete FIRST
        import psycopg2
        try:
            cloud_conn = psycopg2.connect(self.SUPABASE_DSN)
            cloud_cur = cloud_conn.cursor()
            cloud_cur.execute("DELETE FROM installment_schedules WHERE id = %s", (inst_id,))
            cloud_conn.commit()
            cloud_cur.close()
            cloud_conn.close()
        except Exception as e:
            raise RuntimeError(
                f"Sync Error: Could not delete installment from Cloud. "
                f"Deletion aborted.\n\nError: {e}"
            )

        # 2. Local delete ONLY after Cloud success
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM installment_schedules WHERE id = %s", (inst_id,))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Cloud deleted, but local delete failed: {e}")
        finally:
            cursor.close()
            conn.close()


    def get_payment_by_id(self, p_id: str) -> dict | None:
        if not self.pool: return None
        conn = self.pool.get_connection()
        sql = "SELECT * FROM payments WHERE p_id = %s"
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (p_id,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conn.close()

    # clear_all_student_data and clear_student_data_by_year are defined below in the Danger Zone section (the correct versions)

    def get_monthly_status(self, student_id: str, year: str) -> dict:
        if not self.pool: return {}
        conn = self.pool.get_connection()
        sql = "SELECT month_name, amount_paid FROM payments WHERE student_id = %s"
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (student_id,))
            rows = cursor.fetchall()
            status = {}
            for r in rows:
                if r['month_name']:
                    status[r['month_name']] = float(r['amount_paid'])
            return status
        finally:
            cursor.close()
            conn.close()

    def record_installment_payment(self, inst_id: str, amount: float, payment_date: str, split_due_date: str = None, payment_info: str = None, payment_mode: str = 'Online') -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        try:
            read_cur = conn.cursor(dictionary=True)
            read_cur.execute("SELECT * FROM installment_schedules WHERE id = %s", (inst_id,))
            inst = read_cur.fetchone()
            read_cur.close()
            
            if not inst:
                raise ValueError("Installment not found.")

            write_cur = conn.cursor()
            new_paid = float(inst['amount_paid']) + amount
            due_amt = float(inst['amount_due'])
            if new_paid >= due_amt - 0.01:
                split_due_date = None
                
            write_cur.execute("""
                UPDATE installment_schedules
                SET amount_paid = %s, split_due_date = %s, is_synced = FALSE
                WHERE id = %s
            """, (new_paid, split_due_date, inst_id))
            
            info_str = payment_info or f"Inst #{inst['inst_no']}"
            pay_id = str(uuid.uuid4())
            write_cur.execute("""
                INSERT INTO payments (p_id, student_id, amount_paid, payment_date, payment_info, payment_mode)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (pay_id, inst['student_id'], amount, payment_date, info_str, payment_mode))
            
            conn.commit()
            write_cur.close()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Payment failed: {e}")
        finally:
            conn.close()


    # ------------------------------------------------------------------ #
    #  Inquiries
    # ------------------------------------------------------------------ #

    def add_inquiry(self, name: str, phone: str, address: str, course: str, academic_year: str = "") -> str:
        if not self.pool: return ""
        conn = self.pool.get_connection()
        new_id = str(uuid.uuid4())
        sql = """
            INSERT INTO inquiries (id, name, phone, address, course, academic_year)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (new_id, name, phone, address, course, academic_year))
            conn.commit()
            return new_id
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to add inquiry: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_all_inquiries(self, academic_year_filter: str = "") -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        if academic_year_filter:
            # Strict match only — don't show empty-year records for every year
            sql = "SELECT * FROM inquiries WHERE academic_year = %s AND is_deleted = FALSE ORDER BY created_at DESC"
            params = (academic_year_filter,)
        else:
            sql = "SELECT * FROM inquiries WHERE is_deleted = FALSE ORDER BY created_at DESC"
            params = ()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Exception as e:
            raise RuntimeError(f"Failed to fetch inquiries: {e}")
        finally:
            cursor.close()
            conn.close()

    def search_inquiries(self, search_query: str, academic_year_filter: str = "") -> list[dict]:
        if not self.pool or not search_query.strip(): return []
        conn = self.pool.get_connection()
        q = f"%{search_query.lower()}%"
        
        if academic_year_filter:
            sql = """
                SELECT * FROM inquiries 
                WHERE (LOWER(name) LIKE %s OR phone LIKE %s)
                AND status != 'Joined' AND is_deleted = FALSE
                AND academic_year = %s
                ORDER BY created_at DESC LIMIT 10
            """
            params = (q, q, academic_year_filter)
        else:
            sql = """
                SELECT * FROM inquiries 
                WHERE (LOWER(name) LIKE %s OR phone LIKE %s)
                AND status != 'Joined' AND is_deleted = FALSE
                ORDER BY created_at DESC LIMIT 10
            """
            params = (q, q)
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except Exception as e:
            raise RuntimeError(f"Failed to search inquiries: {e}")
        finally:
            cursor.close()
            conn.close()


    def update_inquiry(self, inquiry_id: str, status: str, notes: str) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = "UPDATE inquiries SET status = %s, notes = %s WHERE id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (status, notes, inquiry_id))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to update inquiry: {e}")
        finally:
            cursor.close()
            conn.close()

    def delete_inquiry(self, inquiry_id: str) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE inquiries SET is_deleted = TRUE, is_synced = FALSE WHERE id = %s", (inquiry_id,))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to delete inquiry: {e}")
        finally:
            cursor.close()
            conn.close()

    def clear_all_inquiries(self, academic_year: str = "") -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            if academic_year:
                cursor.execute("DELETE FROM inquiries WHERE academic_year = %s", (academic_year,))
            else:
                cursor.execute("DELETE FROM inquiries")
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to clear inquiries: {e}")
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Academic Records / Marks                                            #
    # ------------------------------------------------------------------ #

    def save_student_marks(self, student_id: int, exam_type: str, exam_date: str, marks_list: list) -> None:
        """
        marks_list should be a list of dicts:
        [{"subject": "Physics", "marks_obtained": 45, "total_marks": 50}, ...]
        """
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = """
            INSERT INTO student_marks (id, student_id, exam_type, exam_date, subject, marks_obtained, total_marks)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            for mark in marks_list:
                mark_id = str(uuid.uuid4())
                cursor.execute(sql, (
                    mark_id, student_id, exam_type, exam_date,
                    mark["subject"], mark["marks_obtained"], mark["total_marks"]
                ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to save student marks: {e}")
        finally:
            cursor.close()
            conn.close()

    def save_bulk_student_marks(self, exam_type: str, exam_date: str, subject: str, marks_data: list) -> None:
        """
        Efficiently inserts bulk marks for an entire batch.
        marks_data should be a list of dicts:
        [{"student_id": 1, "marks_obtained": 45, "total_marks": 50}, ...]
        """
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = """
            INSERT INTO student_marks (id, student_id, exam_type, exam_date, subject, marks_obtained, total_marks)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            for mark in marks_data:
                mark_id = str(uuid.uuid4())
                cursor.execute(sql, (
                    mark_id, mark["student_id"], exam_type, exam_date, subject,
                    mark["marks_obtained"], mark["total_marks"]
                ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to save bulk marks: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_student_marks(self, student_id: str) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT * FROM student_marks
            WHERE student_id = %s
            ORDER BY exam_date DESC, created_at DESC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, (student_id,))
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def get_all_payments_detailed(self) -> list[dict]:
        """Fetch all payments with student names and installment info for the global table."""
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT 
                p.p_id, p.payment_date, p.amount_paid, p.payment_info, p.payment_mode,
                s.name as student_name, s.course as student_course
            FROM payments p
            LEFT JOIN students s ON p.student_id = s.id
            ORDER BY p.payment_date DESC, p.updated_at DESC
        """
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Staff Management & Payroll                                          #
    # ------------------------------------------------------------------ #

    def add_staff(self, name: str, phone: str, address: str, work_type: str, base_salary: float, join_date: str) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            # Ensure staff_id column exists (MySQL-compatible check)
            cursor.execute("""
                SELECT COUNT(*) FROM information_schema.columns
                WHERE table_schema = DATABASE()
                  AND table_name = 'staff_members'
                  AND column_name = 'staff_id'
            """)
            if cursor.fetchone()[0] == 0:
                cursor.execute("ALTER TABLE staff_members ADD COLUMN staff_id VARCHAR(20) UNIQUE")
            conn.commit()

            # Insert the new member first with UUID
            new_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO staff_members (id, name, phone, address, work_type, base_salary, join_date, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'Active')
            """, (new_id, name, phone, address, work_type, base_salary, join_date))

            # Generate formatted staff_id using a count
            cursor.execute("SELECT COUNT(*) FROM staff_members")
            count = cursor.fetchone()[0]
            generated_sid = f"SRJN-STF-{count:03d}"
            cursor.execute("UPDATE staff_members SET staff_id = %s WHERE id = %s", (generated_sid, new_id))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to add staff: {e}")
        finally:
            cursor.close()
            conn.close()


    def get_all_staff(self, status_filter: str = None) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = "SELECT * FROM staff_members WHERE is_deleted = FALSE"
        params = []
        if status_filter:
            sql += " WHERE status = %s"
            params.append(status_filter)
        sql += " ORDER BY name ASC"
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    def update_staff_status(self, staff_id: str, status: str) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = "UPDATE staff_members SET status = %s WHERE id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (status, staff_id))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to update staff status: {e}")
        finally:
            cursor.close()
            conn.close()

    def update_staff_salary(self, staff_id: str, new_salary: float) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = "UPDATE staff_members SET base_salary = %s WHERE id = %s"
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (new_salary, staff_id))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to update staff salary: {e}")
        finally:
            cursor.close()
            conn.close()

    def save_staff_payroll(self, data: dict) -> None:
        if not self.pool: return
        conn = self.pool.get_connection()
        sql = """
            INSERT INTO staff_payroll 
            (id, staff_id, academic_year, payment_period, days_worked, base_amount, incentive, bonus, total_paid, payment_date, remarks)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor = conn.cursor()
        try:
            payroll_id = str(uuid.uuid4())
            cursor.execute(sql, (
                payroll_id, data['staff_id'], data['academic_year'], data['payment_period'],
                data.get('days_worked', 0), data.get('base_amount', 0),
                data.get('incentive', 0), data.get('bonus', 0),
                data.get('total_paid', 0), data['payment_date'], data.get('remarks', '')
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Failed to save payroll: {e}")
        finally:
            cursor.close()
            conn.close()

    def get_staff_payrolls(self, academic_year: str = None, staff_id: str = None) -> list[dict]:
        if not self.pool: return []
        conn = self.pool.get_connection()
        sql = """
            SELECT p.*, s.name as staff_name, s.work_type 
            FROM staff_payroll p
            JOIN staff_members s ON p.staff_id = s.id
            WHERE p.is_deleted = FALSE AND s.is_deleted = FALSE
        """
        params = []
        if academic_year:
            sql += " AND p.academic_year = %s"
            params.append(academic_year)
        if staff_id:
            sql += " AND p.staff_id = %s"
            params.append(staff_id)
            
        sql += " ORDER BY p.payment_date DESC, p.created_at DESC"
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

    # ------------------------------------------------------------------ #
    #  Danger Zone — Clear All Data                                        #
    # ------------------------------------------------------------------ #

    SUPABASE_DSN = "postgresql://postgres.smhtlscdhbzplzvqdsog:Kryto%40Naveen@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?connect_timeout=5"

    def _require_cloud_connection(self):
        """Internet Gatekeeper: Verify Supabase is reachable before any destructive operation.
        Raises RuntimeError if the cloud database cannot be contacted."""
        import psycopg2
        try:
            conn = psycopg2.connect(self.SUPABASE_DSN)
            cur = conn.cursor()
            cur.execute("SELECT 1")       # lightweight heartbeat
            cur.close()
            conn.close()
        except Exception:
            raise RuntimeError(
                "⚠ Connection Required\n\n"
                "Deletion requires an active internet connection to keep "
                "Cloud and Local databases in sync.\n\n"
                "Please connect to the internet and try again."
            )

    # ── Single Record Hard Delete ─────────────────────────────────────── #

    def delete_student(self, student_id: str):
        """Hard purge a single student from both Cloud and Local MySQL.
        Cloud-First Paradigm: Internet is mandatory. No soft-delete flags."""
        if not self.pool:
            raise RuntimeError("Database not connected.")

        # 0. Internet Gatekeeper
        self._require_cloud_connection()

        # 1. Cloud Wipe (Supabase) — FIRST
        import psycopg2
        try:
            cloud_conn = psycopg2.connect(self.SUPABASE_DSN)
            cloud_cur = cloud_conn.cursor()

            for tbl in ["student_marks", "payments", "installment_schedules", "invoices"]:
                cloud_cur.execute(f"DELETE FROM {tbl} WHERE student_id = %s", (student_id,))
            cloud_cur.execute("DELETE FROM students WHERE id = %s", (student_id,))

            cloud_conn.commit()
            cloud_cur.close()
            cloud_conn.close()
        except Exception as e:
            raise RuntimeError(
                f"Sync Error: Could not delete from Cloud. "
                f"Deletion aborted to prevent desync.\n\nError: {e}"
            )

        # 2. Local Wipe (MySQL) — ONLY after Cloud success
        conn = self.pool.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

            for tbl in ["student_marks", "payments", "installment_schedules", "invoices"]:
                cursor.execute(f"DELETE FROM {tbl} WHERE student_id = %s", (student_id,))
            cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))

            cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Cloud deleted successfully, but Local delete failed: {e}")
        finally:
            cursor.close()
            conn.close()

    # ── Master Purge (All Data) ───────────────────────────────────────── #

    def clear_all_student_data(self) -> int:
        """Hard purge ALL student-related data from Cloud and Local.
        Users & academic_years are preserved. Internet is mandatory."""
        if not self.pool:
            raise RuntimeError("Database not connected.")

        # 0. Internet Gatekeeper
        self._require_cloud_connection()

        # 1. Cloud Wipe — FIRST
        import psycopg2
        try:
            cloud = psycopg2.connect(self.SUPABASE_DSN)
            cc = cloud.cursor()
            for table in ["student_marks", "staff_payroll", "payments",
                          "installment_schedules", "invoices", "inquiries",
                          "staff_members", "students"]:
                cc.execute(f"DELETE FROM {table}")
            cloud.commit()
            cc.close()
            cloud.close()
        except Exception as e:
            raise RuntimeError(
                f"Cloud wipe failed. Aborting local wipe to prevent desync.\n\nError: {e}"
            )

        # 2. Local Wipe — ONLY after Cloud success
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM students")
            count = cursor.fetchone()[0]

            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            for table in ["student_marks", "staff_payroll", "payments",
                          "installment_schedules", "invoices", "inquiries",
                          "staff_members", "students"]:
                cursor.execute(f"DELETE FROM {table}")
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Cloud wiped successfully, but local failed: {e}")
        finally:
            cursor.close()
            conn.close()

        return count

    # ── Year-Specific Purge ───────────────────────────────────────────── #

    def clear_student_data_by_year(self, year: str) -> int:
        """Hard purge student data for a specific academic year. Internet is mandatory."""
        if not self.pool:
            raise RuntimeError("Database not connected.")

        # 0. Internet Gatekeeper
        self._require_cloud_connection()

        # Fetch student IDs for this year
        conn = self.pool.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT id FROM students WHERE academic_year = %s", (year,))
            student_ids = [r[0] for r in cursor.fetchall()]
            count = len(student_ids)
        except Exception as e:
            cursor.close()
            conn.close()
            raise RuntimeError(f"Failed to fetch students for year {year}: {e}")

        if not student_ids:
            cursor.close()
            conn.close()
            return 0

        # 1. Cloud Wipe — FIRST
        import psycopg2
        try:
            cloud = psycopg2.connect(self.SUPABASE_DSN)
            cc = cloud.cursor()
            ids_ph = ",".join(["%s"] * len(student_ids))
            for table in ["student_marks", "payments",
                          "installment_schedules", "invoices"]:
                cc.execute(f"DELETE FROM {table} WHERE student_id IN ({ids_ph})", student_ids)
            cc.execute(f"DELETE FROM students WHERE id IN ({ids_ph})", student_ids)
            cloud.commit()
            cc.close()
            cloud.close()
        except Exception as e:
            cursor.close()
            conn.close()
            raise RuntimeError(f"Cloud wipe failed. Aborting local wipe.\n\nError: {e}")

        # 2. Local Wipe — ONLY after Cloud success
        try:
            ids_placeholder = ",".join(["%s"] * len(student_ids))
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            for table in ["student_marks", "payments",
                          "installment_schedules", "invoices"]:
                cursor.execute(f"DELETE FROM {table} WHERE student_id IN ({ids_placeholder})", student_ids)
            cursor.execute(f"DELETE FROM students WHERE id IN ({ids_placeholder})", student_ids)
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise RuntimeError(f"Cloud wiped, but local failed for year {year}: {e}")
        finally:
            cursor.close()
            conn.close()

        return count
