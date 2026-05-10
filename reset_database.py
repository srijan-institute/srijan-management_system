import mysql.connector
import psycopg2

SUPABASE_DSN = "postgresql://postgres.smhtlscdhbzplzvqdsog:Kryto%40Naveen@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?connect_timeout=5"
LOCAL_DB_CONFIG = { "host": "localhost", "user": "root", "password": "1123", "database": "srijan_v2" }

TABLES_TO_CLEAR = [
    "payments",
    "installment_schedules",
    "student_marks",
    "invoices",
    "students",
    "inquiries",
    "staff_payroll"
]

def clear_local():
    print("Clearing Local MySQL Database...")
    try:
        conn = mysql.connector.connect(**LOCAL_DB_CONFIG)
        cur = conn.cursor()
        
        # Disable foreign key checks for local truncate
        cur.execute("SET FOREIGN_KEY_CHECKS = 0;")
        
        for tbl in TABLES_TO_CLEAR:
            cur.execute(f"TRUNCATE TABLE {tbl};")
            print(f"  [OK] Local table '{tbl}' truncated.")
            
        cur.execute("SET FOREIGN_KEY_CHECKS = 1;")
        conn.commit()
        print("Local MySQL wipe complete!\n")
    except Exception as e:
        print(f"Local DB Error: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals() and conn.is_connected(): conn.close()

def clear_cloud():
    print("Clearing Cloud Supabase PostgreSQL...")
    try:
        conn = psycopg2.connect(SUPABASE_DSN)
        cur = conn.cursor()
        
        for tbl in TABLES_TO_CLEAR:
            # PostgreSQL TRUNCATE CASCADE will automatically handle FKs
            cur.execute(f"TRUNCATE TABLE {tbl} CASCADE;")
            print(f"  [OK] Cloud table '{tbl}' truncated (with CASCADE).")
            
        conn.commit()
        print("Cloud Supabase wipe complete!\n")
    except Exception as e:
        print(f"Cloud DB Error: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals() and conn: conn.close()

if __name__ == "__main__":
    print("========================================")
    print(" SRIJAN DATABASE FULL RESET (TEST DATA) ")
    print("========================================\n")
    print("WARNING: This will delete ALL students, payments, invoices, and inquiries.")
    print("Users, Academic Years, and Staff Members will be kept safe.\n")
    
    confirm = input("Are you sure you want to completely wipe the test data? (yes/no): ")
    if confirm.lower() == 'yes':
        clear_local()
        clear_cloud()
        print("✅ Success: The application is now completely clean and ready for Production Data!")
    else:
        print("Operation cancelled.")
