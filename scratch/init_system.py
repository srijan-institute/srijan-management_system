import mysql.connector
from mysql.connector import Error
import os

DB_CONFIG = { "host": "localhost", "user": "root", "password": "1123", "database": "srijan_db" }

def init_sql():
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"]
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        cursor.execute(f"USE {DB_CONFIG['database']}")
        
        # Tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(20) DEFAULT 'staff'
            )
        """)
        # ... other tables are already created or will be created by the app, 
        # but let's ensure the core ones are there if the app depends on them immediately.
        
        conn.commit()
        cursor.close()
        conn.close()
        print("SQL Database verified.")
    except Error as e:
        print(f"SQL Error: {e}")

def recursive_rename(root_dir):
    for root, dirs, files in os.walk(root_dir, topdown=False):
        for f in files:
            if " (1)" in f:
                old_path = os.path.join(root, f)
                new_name = f.replace(" (1)", "")
                new_path = os.path.join(root, new_name)
                if not os.path.exists(new_path):
                    try:
                        os.rename(old_path, new_path)
                    except Exception: pass
                else:
                    try: os.remove(old_path)
                    except Exception: pass
        for d in dirs:
            if " (1)" in d:
                old_path = os.path.join(root, d)
                new_name = d.replace(" (1)", "")
                new_path = os.path.join(root, new_name)
                if not os.path.exists(new_path):
                    try:
                        os.rename(old_path, new_path)
                    except Exception: pass

if __name__ == "__main__":
    print("Performing recursive rename...")
    recursive_rename(".")
    print("Initializing SQL...")
    init_sql()
    print("Done!")
