from db_connect import get_connection

def get_all_officers():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT officer_id, name, rank, station, badge_number FROM officers")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results

def get_all_criminals():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT criminal_id, name, date_of_birth, address, crime_history, prior_crimes FROM criminals")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results

def get_all_firs():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT f.fir_id, f.fir_number, c.name, o.name, cr.crime_type, f.incident_date, f.status
        FROM fir f
        JOIN criminals c ON f.criminal_id = c.criminal_id
        JOIN officers o ON f.officer_id = o.officer_id
        JOIN crimes cr ON f.crime_id = cr.crime_id
    """)
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results

def search_criminal_by_name(search_term):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT criminal_id, name, date_of_birth, address, prior_crimes 
        FROM criminals 
        WHERE name ILIKE %s
    """, (f'%{search_term}%',))
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results

def add_criminal(name, dob, address, crime_history):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO criminals (name, date_of_birth, address, crime_history, prior_crimes)
        VALUES (%s, %s, %s, %s, 0)
        RETURNING criminal_id
    """, (name, dob, address, crime_history))
    new_id = cursor.fetchone()[0]
    conn.commit()
    cursor.close()
    conn.close()
    return new_id

def add_fir(fir_number, criminal_id, officer_id, crime_id, court_id, incident_date, incident_location, complaint_text):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO fir (fir_number, criminal_id, officer_id, crime_id, court_id, incident_date, incident_location, complaint_text, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Active')
        RETURNING fir_id
    """, (fir_number, criminal_id, officer_id, crime_id, court_id, incident_date, incident_location, complaint_text))
    new_fir_id = cursor.fetchone()[0]
    conn.commit()
    cursor.close()
    conn.close()
    return new_fir_id

def update_fir_status(fir_id, new_status, remarks, updated_by):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE fir SET status = %s WHERE fir_id = %s
    """, (new_status, fir_id))
    cursor.execute("""
        INSERT INTO case_status (fir_id, status, remarks, updated_by)
        VALUES (%s, %s, %s, %s)
    """, (fir_id, new_status, remarks, updated_by))
    conn.commit()
    cursor.close()
    conn.close()
    return True

def get_db_stats():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM fir")
    total_firs = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM criminals")
    total_criminals = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM fir WHERE status = 'Active'")
    open_cases = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM crimes WHERE severity IN ('High', 'Critical')")
    high_severity = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return {
        'total_firs': total_firs,
        'total_criminals': total_criminals,
        'open_cases': open_cases,
        'high_severity': high_severity
    }

if __name__ == "__main__":
    print("Testing queries...")
    print(f"Officers: {len(get_all_officers())}")
    print(f"Criminals: {len(get_all_criminals())}")
    print(f"FIRs: {len(get_all_firs())}")
    print(f"Stats: {get_db_stats()}")