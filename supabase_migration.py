import psycopg2
from psycopg2.extras import RealDictCursor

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
    "staff_payroll",
]

def migrate_schema():
    print("Connecting to Supabase PostgreSQL...")
    conn = psycopg2.connect(SUPABASE_DSN)
    conn.autocommit = True
    cursor = conn.cursor()

    try:
        # 1. Drop existing Foreign Key constraints that might block Primary Key alterations
        print("Dropping foreign key constraints...")
        fk_drops = [
            "ALTER TABLE installment_schedules DROP CONSTRAINT IF EXISTS installment_schedules_student_id_fkey",
            "ALTER TABLE payments DROP CONSTRAINT IF EXISTS payments_student_id_fkey",
            "ALTER TABLE student_marks DROP CONSTRAINT IF EXISTS student_marks_student_id_fkey",
            "ALTER TABLE staff_payroll DROP CONSTRAINT IF EXISTS staff_payroll_staff_id_fkey",
            # Drop the ones we create just in case this runs multiple times
            "ALTER TABLE installment_schedules DROP CONSTRAINT IF EXISTS fk_inst_student",
            "ALTER TABLE payments DROP CONSTRAINT IF EXISTS fk_pay_student",
            "ALTER TABLE student_marks DROP CONSTRAINT IF EXISTS fk_marks_student",
            "ALTER TABLE staff_payroll DROP CONSTRAINT IF EXISTS fk_payroll_staff"
        ]
        for sql in fk_drops:
            try:
                cursor.execute(sql)
            except Exception as e:
                print(f"Warning on FK drop: {e}")

        # 2. Alter ID columns to VARCHAR(36)
        print("Altering ID columns to VARCHAR(36) / TEXT...")
        alter_cols = {
            "users": ["id"],
            "academic_years": ["id"],
            "students": ["id"],
            "installment_schedules": ["id", "student_id"],
            "payments": ["p_id", "student_id"],
            "inquiries": ["id"],
            "invoices": ["id", "student_id"],
            "student_marks": ["id", "student_id"],
            "staff_members": ["id"],
            "staff_payroll": ["id", "staff_id"],
        }
        
        for table, cols in alter_cols.items():
            for col in cols:
                # We use ALTER COLUMN ... TYPE VARCHAR(36) USING ... to safely cast existing integers
                try:
                    cursor.execute(f"ALTER TABLE {table} ALTER COLUMN {col} DROP DEFAULT")
                except Exception:
                    pass
                
                try:
                    cursor.execute(f"ALTER TABLE {table} ALTER COLUMN {col} TYPE VARCHAR(36) USING {col}::VARCHAR")
                    print(f"✅ Converted {table}.{col} to VARCHAR(36)")
                except Exception as e:
                    print(f"⚠️ Could not alter {table}.{col}: {e}")

        # 3. Add Sync Columns & Missing Feature Columns
        print("Adding sync & feature columns...")
        for table in TABLES:
            try:
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS is_deleted BOOLEAN DEFAULT FALSE")
                cursor.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP")
                print(f"✅ Added sync columns to {table}")
            except Exception as e:
                print(f"⚠️ Could not add sync columns to {table}: {e}")

        feature_migrations = [
            ("students", "medium", "VARCHAR(20) DEFAULT 'Hindi'"),
            ("students", "status", "VARCHAR(20) DEFAULT 'ACTIVE'"),
            ("installment_schedules", "payment_mode", "VARCHAR(50) DEFAULT 'Online'"),
            ("installment_schedules", "reminder_date", "TIMESTAMP WITH TIME ZONE NULL"),
            ("installment_schedules", "remark", "TEXT DEFAULT ''"),
            ("installment_schedules", "last_reminded_at", "TIMESTAMP WITH TIME ZONE NULL"),
            ("payments", "payment_mode", "VARCHAR(50) DEFAULT 'Online'"),
        ]
        
        for tbl, col, ctype in feature_migrations:
            try:
                cursor.execute(f"ALTER TABLE {tbl} ADD COLUMN IF NOT EXISTS {col} {ctype}")
                print(f"✅ Added column {col} to {tbl}")
            except Exception as e:
                print(f"⚠️ Could not add column {col} to {tbl}: {e}")

        # 4. Ensure Primary Keys
        print("Ensuring Primary Keys are set...")
        for table in TABLES:
            pk_col = "p_id" if table == "payments" else "id"
            try:
                cursor.execute(f"ALTER TABLE {table} ADD PRIMARY KEY ({pk_col})")
                print(f"✅ Added Primary Key to {table}")
            except Exception as e:
                # Primary key already exists or similar error
                pass

        # 5. Re-establish Foreign Key Constraints
        print("Re-establishing Foreign Key constraints...")
        fk_adds = [
            "ALTER TABLE installment_schedules ADD CONSTRAINT fk_inst_student FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE",
            "ALTER TABLE payments ADD CONSTRAINT fk_pay_student FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE",
            "ALTER TABLE student_marks ADD CONSTRAINT fk_marks_student FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE",
            "ALTER TABLE staff_payroll ADD CONSTRAINT fk_payroll_staff FOREIGN KEY (staff_id) REFERENCES staff_members(id) ON DELETE CASCADE"
        ]
        for sql in fk_adds:
            try:
                cursor.execute(sql)
                print(f"✅ Re-established constraint: {sql.split('ADD CONSTRAINT ')[1].split(' ')[0]}")
            except Exception as e:
                print(f"⚠️ Could not add FK constraint: {e}")

        # 5. Verify constraints and schema
        print("\n--- SCHEMA VERIFICATION ---")
        for table in TABLES:
            cursor.execute(f"""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = '{table}' AND column_name IN ('id', 'p_id', 'is_deleted', 'updated_at')
            """)
            cols = cursor.fetchall()
            print(f"Table: {table} -> {cols}")

    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        cursor.close()
        conn.close()
        print("Migration script completed.")

if __name__ == "__main__":
    migrate_schema()
