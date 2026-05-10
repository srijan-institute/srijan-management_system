import psycopg2
import sys

SUPABASE_DSN = "postgresql://postgres.smhtlscdhbzplzvqdsog:Kryto%40Naveen@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?connect_timeout=10"

TABLES = [
    "users",
    "academic_years",
    "students",
    "installment_schedules",
    "payments",
    "inquiries",
    "invoices",
    "student_marks",
    "staff_members",
    "staff_payroll"
]

def migrate():
    print("Connecting to Supabase...")
    try:
        conn = psycopg2.connect(SUPABASE_DSN)
        cur = conn.cursor()
        print("Connected.")
        
        for table in TABLES:
            print(f"Adding is_deleted to {table}...")
            try:
                # Add is_deleted column
                cur.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS is_deleted BOOLEAN DEFAULT FALSE;")
                conn.commit()
                print(f"  [OK] Added is_deleted to {table}")
            except Exception as e:
                conn.rollback()
                print(f"  [ERROR] {table}: {e}")
                
            try:
                # Add updated_at if missing (just in case)
                cur.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;")
                conn.commit()
            except Exception:
                conn.rollback()
                
        cur.close()
        conn.close()
        print("\nMigration Complete!")
    except Exception as e:
        print(f"Failed to connect to Supabase: {e}")
        sys.exit(1)

if __name__ == "__main__":
    migrate()
