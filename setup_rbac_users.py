
import hashlib
import uuid
import mysql.connector
import psycopg2

# Configuration
LOCAL_DB_CONFIG = { "host": "localhost", "user": "root", "password": "1123", "database": "srijan_v2" }
SUPABASE_DSN = "postgresql://postgres.smhtlscdhbzplzvqdsog:Kryto%40Naveen@aws-1-ap-south-1.pooler.supabase.com:5432/postgres?connect_timeout=10"

def get_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

def setup_users():
    users = [
        {"id": str(uuid.uuid4()), "username": "admin", "password": "Navin@2612", "role": "admin"},
        {"id": str(uuid.uuid4()), "username": "staff", "password": "Srijan@2003", "role": "staff"}
    ]

    print("--- Setting up Local MySQL Users ---")
    try:
        l_conn = mysql.connector.connect(**LOCAL_DB_CONFIG)
        l_cur = l_conn.cursor()
        
        # Clear existing users to avoid conflicts during this setup
        l_cur.execute("DELETE FROM users")
        
        for u in users:
            pw_hash = get_hash(u['password'])
            l_cur.execute(
                "INSERT INTO users (id, username, password_hash, role, is_synced) VALUES (%s, %s, %s, %s, TRUE)",
                (u['id'], u['username'], pw_hash, u['role'])
            )
            print(f"Inserted Local: {u['username']} ({u['role']})")
        
        l_conn.commit()
        l_cur.close()
        l_conn.close()
    except Exception as e:
        print(f"Local Error: {e}")

    print("\n--- Setting up Cloud Supabase Users ---")
    try:
        c_conn = psycopg2.connect(SUPABASE_DSN)
        c_cur = c_conn.cursor()
        
        # Clear existing users
        c_cur.execute("DELETE FROM users")
        
        for u in users:
            pw_hash = get_hash(u['password'])
            c_cur.execute(
                "INSERT INTO users (id, username, password_hash, role) VALUES (%s, %s, %s, %s)",
                (u['id'], u['username'], pw_hash, u['role'])
            )
            print(f"Inserted Cloud: {u['username']} ({u['role']})")
            
        c_conn.commit()
        c_cur.close()
        c_conn.close()
    except Exception as e:
        print(f"Cloud Error: {e}")

if __name__ == "__main__":
    setup_users()
