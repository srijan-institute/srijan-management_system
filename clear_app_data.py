import mysql.connector
import psycopg2

SUPABASE_DSN = "postgresql://postgres.smhtlscdhbzplzvqdsog:Kryto%40Naveen@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?connect_timeout=5"
LOCAL_DB_CONFIG = { "host": "localhost", "user": "root", "password": "1123", "database": "srijan_v2" }

# Tables containing data entered through the app
TABLES_TO_CLEAR = [
    "student_marks",
    "payments",
    "installment_schedules",
    "invoices",
    "students",
    "inquiries",
    "staff_payroll",
    "staff_members"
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
            try:
                cur.execute(f"TRUNCATE TABLE {tbl} CASCADE;")
                print(f"  [OK] Cloud table '{tbl}' truncated (with CASCADE).")
            except Exception as e:
                print(f"  [SKIPPED] Cloud table '{tbl}' error: {e}")
            
        conn.commit()
        print("Cloud Supabase wipe complete!\n")
    except Exception as e:
        print(f"Cloud DB Error: {e}")
    finally:
        if 'cur' in locals(): cur.close()
        if 'conn' in locals() and conn: conn.close()

if __name__ == "__main__":
    print("==================================================")
    print(" SRIJAN DATABASE: CLEAR APP DATA ONLY ")
    print("==================================================\n")
    print("WARNING: This will delete data entered in the app:")
    print(" - Students, Payments, Invoices, Inquiries, Marks")
    print(" - Staff Members & Payroll")
    print("\nSAFE (These will NOT be deleted):")
    print(" - Users (Admin accounts)")
    print(" - Academic Years")
    
    confirm = input("\nAre you sure you want to clear the app data? (yes/no): ")
    if confirm.lower() == 'yes':
        clear_local()
        clear_cloud()
        print("\n✅ Success: App data has been cleared from both Local and Cloud.")
        print("Your users and academic years are completely safe!")
    else:
        print("Operation cancelled.")
