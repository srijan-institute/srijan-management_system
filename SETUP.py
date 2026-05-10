"""
Srijan Management System - First-Time Setup Script
==================================================
Run this ONCE on a new device before launching app.py

What this does:
  1. Renames any files with ' (1)' suffix (Windows duplicate artifact)
  2. Installs all required Python packages
  3. Verifies MySQL is reachable
  4. Creates the srijan_db database and all tables
  5. Adds the default admin user
"""

import os
import sys
import subprocess

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION — change these if MySQL is installed with a different password
# ─────────────────────────────────────────────────────────────────────────────
MYSQL_HOST     = "localhost"
MYSQL_USER     = "root"
MYSQL_PASSWORD = "1123"          # ← set your MySQL root password here
MYSQL_DATABASE = "srijan_db"

# ─────────────────────────────────────────────────────────────────────────────
# STEP 1 — Rename ' (1)' files (Windows sometimes adds this when copying)
# ─────────────────────────────────────────────────────────────────────────────
def step_rename():
    print("\n[1/4] Fixing file names...")
    for root, dirs, files in os.walk(".", topdown=False):
        for f in files:
            if " (1)" in f:
                old = os.path.join(root, f)
                new = os.path.join(root, f.replace(" (1)", ""))
                if not os.path.exists(new):
                    try: os.rename(old, new); print(f"    Renamed: {f}")
                    except Exception as e: print(f"    Skip (error): {f} — {e}")
                else:
                    try: os.remove(old)
                    except Exception: pass
        for d in dirs:
            if " (1)" in d:
                old = os.path.join(root, d)
                new = os.path.join(root, d.replace(" (1)", ""))
                if not os.path.exists(new):
                    try: os.rename(old, new); print(f"    Renamed dir: {d}")
                    except Exception as e: print(f"    Skip dir (error): {d} — {e}")
    print("    Done.")

# ─────────────────────────────────────────────────────────────────────────────
# STEP 2 — Install Python packages
# ─────────────────────────────────────────────────────────────────────────────
def step_install_packages():
    print("\n[2/4] Installing Python dependencies...")
    packages = ["customtkinter", "pillow", "reportlab", "tkcalendar", "mysql-connector-python"]
    for pkg in packages:
        print(f"    Installing {pkg}...", end=" ", flush=True)
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", pkg, "--quiet"],
            capture_output=True
        )
        if result.returncode == 0:
            print("OK")
        else:
            print(f"FAILED\n      {result.stderr.decode().strip()}")
    print("    Done.")

# ─────────────────────────────────────────────────────────────────────────────
# STEP 3 & 4 — Connect to MySQL, create DB + tables + admin user
# ─────────────────────────────────────────────────────────────────────────────
def step_init_database():
    print("\n[3/4] Connecting to MySQL...")
    try:
        import mysql.connector
        from mysql.connector import Error
    except ImportError:
        print("    ERROR: mysql-connector-python not installed. Run step 2 again.")
        return False

    try:
        conn = mysql.connector.connect(
            host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD
        )
        cursor = conn.cursor()

        print(f"    Connected! Creating database '{MYSQL_DATABASE}'...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute(f"USE `{MYSQL_DATABASE}`")

        print("\n[4/4] Creating tables...")

        tables = {
            "users": """
                CREATE TABLE IF NOT EXISTS users (
                    id                  INT AUTO_INCREMENT PRIMARY KEY,
                    username            VARCHAR(50) UNIQUE NOT NULL,
                    password_hash       VARCHAR(255) NOT NULL,
                    role                VARCHAR(20) DEFAULT 'staff',
                    is_synced           BOOLEAN DEFAULT TRUE,
                    last_sync_attempt   DATETIME,
                    sync_error_log      TEXT,
                    local_uuid          VARCHAR(36)
                )""",
            "academic_years": """
                CREATE TABLE IF NOT EXISTS academic_years (
                    id                  INT AUTO_INCREMENT PRIMARY KEY,
                    year_label          VARCHAR(20) UNIQUE NOT NULL,
                    is_synced           BOOLEAN DEFAULT TRUE,
                    last_sync_attempt   DATETIME,
                    sync_error_log      TEXT,
                    local_uuid          VARCHAR(36)
                )""",
            "students": """
                CREATE TABLE IF NOT EXISTS students (
                    id                   INT AUTO_INCREMENT PRIMARY KEY,
                    name                 VARCHAR(100) NOT NULL,
                    father_name          VARCHAR(100) NOT NULL,
                    dob                  DATE NOT NULL,
                    phone                VARCHAR(60) DEFAULT '',
                    address              TEXT,
                    course               VARCHAR(100) NOT NULL,
                    total_course_fee     DECIMAL(10,2) NOT NULL,
                    discount             DECIMAL(10,2) DEFAULT 0,
                    enrolled_on          DATETIME DEFAULT CURRENT_TIMESTAMP,
                    course_duration_months INT DEFAULT 12,
                    fee_frequency        VARCHAR(20) DEFAULT 'Monthly',
                    admission_date       DATE,
                    subjects             VARCHAR(500) DEFAULT '',
                    gender               VARCHAR(20) DEFAULT 'Not Specified',
                    category             VARCHAR(20) DEFAULT 'General',
                    member_id            VARCHAR(50) DEFAULT '',
                    course_type          VARCHAR(50) DEFAULT 'Annual',
                    academic_year        VARCHAR(20) DEFAULT '',
                    is_advance_booking   BOOLEAN DEFAULT FALSE,
                    is_synced            BOOLEAN DEFAULT FALSE,
                    last_sync_attempt    DATETIME,
                    sync_error_log       TEXT,
                    local_uuid           VARCHAR(36)
                )""",
            "installment_schedules": """
                CREATE TABLE IF NOT EXISTS installment_schedules (
                    id                INT AUTO_INCREMENT PRIMARY KEY,
                    student_id        INT NOT NULL,
                    inst_no           INT NOT NULL,
                    due_date          DATE NOT NULL,
                    amount_due        DECIMAL(10,2) NOT NULL,
                    amount_paid       DECIMAL(10,2) DEFAULT 0,
                    split_due_date    DATE DEFAULT NULL,
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    local_uuid        VARCHAR(36),
                    FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                )""",
            "payments": """
                CREATE TABLE IF NOT EXISTS payments (
                    p_id              INT AUTO_INCREMENT PRIMARY KEY,
                    student_id        INT NOT NULL,
                    amount_paid       DECIMAL(10,2) NOT NULL,
                    payment_date      DATE NOT NULL,
                    month_name        VARCHAR(20) DEFAULT '',
                    payment_info      VARCHAR(100) DEFAULT '',
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    local_uuid        VARCHAR(36),
                    FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE ON UPDATE CASCADE
                )""",
            "inquiries": """
                CREATE TABLE IF NOT EXISTS inquiries (
                    id                INT AUTO_INCREMENT PRIMARY KEY,
                    name              VARCHAR(100) NOT NULL,
                    phone             VARCHAR(60) NOT NULL,
                    address           TEXT,
                    course            VARCHAR(100) NOT NULL,
                    status            VARCHAR(50) DEFAULT 'Pending',
                    notes             TEXT,
                    academic_year     VARCHAR(20) DEFAULT '',
                    created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_synced         BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log    TEXT,
                    local_uuid        VARCHAR(36)
                )""",
            "invoices": """
                CREATE TABLE IF NOT EXISTS invoices (
                    id            INT AUTO_INCREMENT PRIMARY KEY,
                    invoice_no    VARCHAR(50) NOT NULL UNIQUE,
                    student_id    INT NOT NULL,
                    student_name  VARCHAR(100) NOT NULL,
                    invoice_date  DATE NOT NULL,
                    due_date      DATE NOT NULL,
                    base_amount   DECIMAL(10,2) NOT NULL,
                    discount      DECIMAL(10,2) DEFAULT 0,
                    gst_pct       DECIMAL(5,2) DEFAULT 0,
                    amount_paid   DECIMAL(10,2) DEFAULT 0,
                    amount_due    DECIMAL(10,2) DEFAULT 0,
                    payment_mode  VARCHAR(50) DEFAULT 'Pending',
                    file_path     TEXT,
                    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_synced     BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log TEXT,
                    local_uuid    VARCHAR(36)
                )""",
            "student_marks": """
                CREATE TABLE IF NOT EXISTS student_marks (
                    id              INT AUTO_INCREMENT PRIMARY KEY,
                    student_id      INT NOT NULL,
                    exam_type       VARCHAR(100) NOT NULL,
                    exam_date       DATE NOT NULL,
                    subject         VARCHAR(100) NOT NULL,
                    marks_obtained  DECIMAL(5,2) NOT NULL,
                    total_marks     DECIMAL(5,2) NOT NULL,
                    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_synced       BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log  TEXT,
                    local_uuid      VARCHAR(36),
                    FOREIGN KEY (student_id) REFERENCES students(id)
                        ON DELETE CASCADE
                )""",
            "staff_members": """
                CREATE TABLE IF NOT EXISTS staff_members (
                    id           INT AUTO_INCREMENT PRIMARY KEY,
                    staff_id     VARCHAR(20) UNIQUE,
                    name         VARCHAR(100) NOT NULL,
                    phone        VARCHAR(60),
                    address      TEXT,
                    work_type    VARCHAR(100),
                    base_salary  DECIMAL(10,2) DEFAULT 0,
                    join_date    DATE,
                    status       VARCHAR(50) DEFAULT 'Active',
                    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_synced    BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log TEXT,
                    local_uuid   VARCHAR(36)
                )""",
            "staff_payroll": """
                CREATE TABLE IF NOT EXISTS staff_payroll (
                    id              INT AUTO_INCREMENT PRIMARY KEY,
                    staff_id        INT NOT NULL,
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
                    is_synced       BOOLEAN DEFAULT FALSE,
                    last_sync_attempt DATETIME,
                    sync_error_log  TEXT,
                    local_uuid      VARCHAR(36),
                    FOREIGN KEY (staff_id) REFERENCES staff_members(id)
                        ON DELETE CASCADE
                )""",
        }

        for tbl_name, ddl in tables.items():
            cursor.execute(ddl)
            print(f"    ✓ {tbl_name}")

        # Default admin user
        import hashlib
        _admin_user = "srijan123"
        _admin_pw   = hashlib.sha256("Srijan@2003".encode()).hexdigest()
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'admin')",
                (_admin_user, _admin_pw)
            )
            print(f"\n    ✓ Admin user created (username: {_admin_user})")
        else:
            print(f"\n    ✓ Users table already has entries — skipped default admin creation.")

        conn.commit()
        cursor.close()
        conn.close()
        return True

    except Error as e:
        print(f"\n    ERROR: {e}")
        if e.errno == 1045:
            print("""
    ─────────────────────────────────────────────────────────────────
    Access Denied!  Your MySQL root password is different from '1123'.
    
    Fix option A: Edit this script — change MYSQL_PASSWORD at the top.
    Fix option B: Edit database_manager.py and local_db_manager.py
                  and change "password": "1123" to your actual password.
    ─────────────────────────────────────────────────────────────────""")
        elif e.errno == 2003:
            print("""
    ─────────────────────────────────────────────────────────────────
    Cannot connect to MySQL Server!
    
    MySQL must be installed and running before launching the app.
    Download: https://dev.mysql.com/downloads/installer/
    After install, start the MySQL80 service (it starts automatically).
    ─────────────────────────────────────────────────────────────────""")
        return False

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Srijan Management System — First-Time Setup")
    print("=" * 60)

    step_rename()
    step_install_packages()
    ok = step_init_database()

    print("\n" + "=" * 60)
    if ok:
        print("  ✅  Setup complete!  Run:  python app.py")
        print()
        print("  Default Login:")
        print("    Username : srijan123")
        print("    Password : Srijan@2003")
    else:
        print("  ❌  Setup encountered errors. See messages above.")
    print("=" * 60)
