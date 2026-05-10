"""
scratch/fix_columns.py
One-time fix: adds missing sync columns to 'users' and 'academic_years' tables.
"""
import mysql.connector

conn = mysql.connector.connect(
    host='localhost', user='root', password='1123', database='srijan_db'
)
cur = conn.cursor()

fixes = {
    "users": [
        ("is_synced",           "BOOLEAN DEFAULT TRUE"),
        ("last_sync_attempt",   "DATETIME"),
        ("sync_error_log",      "TEXT"),
        ("local_uuid",          "VARCHAR(36)"),
    ],
    "academic_years": [
        ("is_synced",           "BOOLEAN DEFAULT TRUE"),
        ("last_sync_attempt",   "DATETIME"),
        ("sync_error_log",      "TEXT"),
        ("local_uuid",          "VARCHAR(36)"),
    ],
}

for table, columns in fixes.items():
    # Get existing columns
    cur.execute(f"SHOW COLUMNS FROM `{table}`")
    existing = {row[0] for row in cur.fetchall()}

    for col_name, col_def in columns:
        if col_name in existing:
            print(f"  SKIP  {table}.{col_name} (already exists)")
        else:
            sql = f"ALTER TABLE `{table}` ADD COLUMN `{col_name}` {col_def}"
            cur.execute(sql)
            print(f"  ADDED {table}.{col_name}")

conn.commit()
cur.close()
conn.close()
print("\nDone! Now click 'Force Sync Now' in the app.")
