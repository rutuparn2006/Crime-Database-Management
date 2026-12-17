from db_connect import get_connection
import hashlib
import os

def create_users_table():
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password:
        raise RuntimeError("Set the ADMIN_PASSWORD environment variable before creating the admin account.")
    admin_password = hashlib.sha256(admin_password.encode()).hexdigest()

    conn = get_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            full_name VARCHAR(100),
            badge_number VARCHAR(20),
            role VARCHAR(50) DEFAULT 'officer',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    """)
    
    # Insert default admin user (if not exists)
    cursor.execute("""
        INSERT INTO users (username, email, password_hash, full_name, role)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (username) DO NOTHING
    """, ("admin", "admin@police.gov", admin_password, "System Administrator", "admin"))
    
    conn.commit()
    cursor.close()
    conn.close()
    print("=" * 50)
    print("✅ Users table created successfully!")
    print("   Admin username: admin")
    print("   Use the ADMIN_PASSWORD environment variable to set its password.")
    print("=" * 50)

if __name__ == "__main__":
    create_users_table()