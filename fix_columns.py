"""
fix_columns.py
One-time script to add missing columns to installment_schedules table.
Run: python fix_columns.py
"""
import mysql.connector

DB_CONFIG = {"host": "localhost", "user": "root", "password": "1123", "database": "srijan_v2"}

conn = mysql.connector.connect(**DB_CONFIG)
cur = conn.cursor()

cols = [
    ("remark",           "ALTER TABLE installment_schedules ADD COLUMN remark TEXT NULL"),
    ("last_reminded_at", "ALTER TABLE installment_schedules ADD COLUMN last_reminded_at DATETIME NULL"),
    ("reminder_date",    "ALTER TABLE installment_schedules ADD COLUMN reminder_date DATETIME NULL"),
    ("payment_mode",     "ALTER TABLE installment_schedules ADD COLUMN payment_mode VARCHAR(50) DEFAULT 'Online'"),
]

for col, sql in cols:
    cur.execute(
        "SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS "
        "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s",
        (DB_CONFIG["database"], "installment_schedules", col)
    )
    exists = cur.fetchone()[0]
    if not exists:
        cur.execute(sql)
        print(f"  ADDED    : {col}")
    else:
        print(f"  EXISTS   : {col}")

conn.commit()

cur.execute(
    "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS "
    "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s ORDER BY ORDINAL_POSITION",
    (DB_CONFIG["database"], "installment_schedules")
)
print("\nFinal columns in installment_schedules:")
for row in cur.fetchall():
    print(f"  - {row[0]}")

cur.close()
conn.close()
print("\nDONE. You can now restart the app.")
