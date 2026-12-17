import hashlib
import os
from db_connect import get_connection

def create_tables():
    admin_password = os.environ.get("ADMIN_PASSWORD")
    if not admin_password:
        raise RuntimeError("Set the ADMIN_PASSWORD environment variable before creating the admin account.")
    admin_password = hashlib.sha256(admin_password.encode()).hexdigest()

    conn = get_connection()
    cursor = conn.cursor()
    
    # Drop existing tables (in correct order to avoid foreign key errors)
    cursor.execute("DROP TABLE IF EXISTS case_status CASCADE")
    cursor.execute("DROP TABLE IF EXISTS fir CASCADE")
    cursor.execute("DROP TABLE IF EXISTS officers CASCADE")
    cursor.execute("DROP TABLE IF EXISTS criminals CASCADE")
    cursor.execute("DROP TABLE IF EXISTS crimes CASCADE")
    cursor.execute("DROP TABLE IF EXISTS courts CASCADE")
    cursor.execute("DROP TABLE IF EXISTS users CASCADE")
    
    # Create users table
    cursor.execute("""
        CREATE TABLE users (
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
    
    # Create officers table
    cursor.execute("""
        CREATE TABLE officers (
            officer_id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            rank VARCHAR(50) NOT NULL,
            station VARCHAR(100) NOT NULL,
            badge_number VARCHAR(20) UNIQUE NOT NULL
        )
    """)
    
    # Create criminals table
    cursor.execute("""
        CREATE TABLE criminals (
            criminal_id SERIAL PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            date_of_birth DATE,
            address TEXT,
            crime_history TEXT,
            prior_crimes INTEGER DEFAULT 0
        )
    """)
    
    # Create crimes table
    cursor.execute("""
        CREATE TABLE crimes (
            crime_id SERIAL PRIMARY KEY,
            crime_type VARCHAR(100) NOT NULL,
            severity VARCHAR(20) CHECK (severity IN ('Low', 'Medium', 'High', 'Critical')),
            description TEXT,
            punishment VARCHAR(200)
        )
    """)
    
    # Create courts table
    cursor.execute("""
        CREATE TABLE courts (
            court_id SERIAL PRIMARY KEY,
            court_name VARCHAR(100) NOT NULL,
            location VARCHAR(100) NOT NULL,
            judge_name VARCHAR(100)
        )
    """)
    
    # Create fir table
    cursor.execute("""
        CREATE TABLE fir (
            fir_id SERIAL PRIMARY KEY,
            fir_number VARCHAR(20) UNIQUE NOT NULL,
            criminal_id INTEGER REFERENCES criminals(criminal_id),
            officer_id INTEGER REFERENCES officers(officer_id),
            crime_id INTEGER REFERENCES crimes(crime_id),
            court_id INTEGER REFERENCES courts(court_id),
            incident_date DATE NOT NULL,
            incident_location TEXT NOT NULL,
            complaint_text TEXT NOT NULL,
            date_filed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(20) DEFAULT 'Active'
        )
    """)
    
    # Create case_status table
    cursor.execute("""
        CREATE TABLE case_status (
            status_id SERIAL PRIMARY KEY,
            fir_id INTEGER REFERENCES fir(fir_id),
            status VARCHAR(50) NOT NULL,
            status_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            remarks TEXT,
            updated_by VARCHAR(100)
        )
    """)
    
    # Create trigger to update prior_crimes automatically
    cursor.execute("""
        CREATE OR REPLACE FUNCTION update_prior_crimes()
        RETURNS TRIGGER AS $$
        BEGIN
            UPDATE criminals
            SET prior_crimes = (
                SELECT COUNT(*) FROM fir WHERE criminal_id = NEW.criminal_id
            )
            WHERE criminal_id = NEW.criminal_id;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)
    
    cursor.execute("""
        DROP TRIGGER IF EXISTS update_crimes_trigger ON fir;
        CREATE TRIGGER update_crimes_trigger
        AFTER INSERT ON fir
        FOR EACH ROW
        EXECUTE FUNCTION update_prior_crimes();
    """)
    
    # Insert default admin user
    cursor.execute("""
        INSERT INTO users (username, email, password_hash, full_name, role)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (username) DO NOTHING
    """, ("admin", "admin@police.gov", admin_password, "System Administrator", "admin"))
    
    conn.commit()
    cursor.close()
    conn.close()
    print("✅ All tables created successfully with trigger and default admin!")

if __name__ == "__main__":
    create_tables()