import os
import pg8000

def get_connection():
    password = os.environ.get("DB_PASSWORD")
    if not password:
        raise RuntimeError("The DB_PASSWORD environment variable is required.")
    conn = pg8000.connect(
        host="localhost",
        database="crime_db",
        user="postgres",
        password=password
    )
    return conn

def test_connection():
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"✅ Connected to PostgreSQL!")
        print(f"Version: {version[0]}")
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    test_connection()