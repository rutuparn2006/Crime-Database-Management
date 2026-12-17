from db_connect import get_connection

def insert_sample_data():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Insert officers
    officers = [
        ("Rajesh Kumar", "Inspector", "Downtown Police Station", "B1234"),
        ("Priya Sharma", "Sub-Inspector", "North District Police Station", "B1235"),
        ("Amit Singh", "Constable", "Downtown Police Station", "C7890"),
        ("Sneha Reddy", "ASI", "South Zone Police Station", "A4567"),
    ]
    cursor.executemany("""
        INSERT INTO officers (name, rank, station, badge_number) 
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (badge_number) DO NOTHING
    """, officers)
    
    # Insert criminals
    criminals = [
        ("Vikram Malhotra", "1985-03-15", "123 Crime Street, Delhi", "Theft, Burglary", 3),
        ("Ravi Sharma", "1990-07-22", "456 Bad Lane, Mumbai", "Assault", 1),
        ("Karan Verma", "1988-11-10", "789 Hideout, Lucknow", "Fraud", 2),
        ("Sunil Gupta", "1995-01-05", "321 Underground, Kolkata", "None", 0),
    ]
    cursor.executemany("""
        INSERT INTO criminals (name, date_of_birth, address, crime_history, prior_crimes) 
        VALUES (%s, %s, %s, %s, %s)
    """, criminals)
    
    # Insert crimes
    crimes = [
        ("Theft", "Medium", "Stealing property worth more than 5000", "1-3 years imprisonment"),
        ("Murder", "Critical", "Unlawful killing of a person", "Life imprisonment or death penalty"),
        ("Assault", "High", "Physical attack on a person", "1-5 years imprisonment"),
        ("Fraud", "Medium", "Cheating or forgery", "2-7 years imprisonment"),
        ("Cyber Crime", "High", "Hacking or online fraud", "3-5 years imprisonment"),
    ]
    cursor.executemany("""
        INSERT INTO crimes (crime_type, severity, description, punishment) 
        VALUES (%s, %s, %s, %s)
    """, crimes)
    
    # Insert courts
    courts = [
        ("Delhi District Court", "Delhi", "Justice Mehta"),
        ("Mumbai Sessions Court", "Mumbai", "Justice Joshi"),
        ("Lucknow High Court", "Lucknow", "Justice Singh"),
        ("Kolkata City Civil Court", "Kolkata", "Justice Banerjee"),
    ]
    cursor.executemany("""
        INSERT INTO courts (court_name, location, judge_name) 
        VALUES (%s, %s, %s)
    """, courts)
    
    # Insert FIRs
    firs = [
        ("FIR2024001", 1, 1, 1, 1, "2024-01-15", "Mall, Downtown", "Theft reported at shopping mall", "Active"),
        ("FIR2024002", 2, 2, 3, 2, "2024-02-20", "North District Park", "Assault reported near park", "Under Investigation"),
        ("FIR2024003", 3, 3, 4, 1, "2024-03-10", "Bank, Civil Lines", "Fraud case at bank", "Court"),
        ("FIR2024004", 1, 1, 1, 1, "2024-03-25", "Residential Area", "Another theft case", "Active"),
    ]
    cursor.executemany("""
        INSERT INTO fir (fir_number, criminal_id, officer_id, crime_id, court_id, incident_date, incident_location, complaint_text, status) 
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, firs)
    
    # Insert case status entries
    status_entries = [
        (1, "Registered", "2024-01-15 10:00:00", "FIR registered at police station", "Officer Rajesh"),
        (1, "Investigation", "2024-01-20 09:00:00", "Investigation started", "Officer Rajesh"),
        (2, "Registered", "2024-02-20 11:00:00", "FIR registered", "Officer Priya"),
        (2, "Investigation", "2024-02-25 14:00:00", "Evidence collected", "Officer Priya"),
        (3, "Registered", "2024-03-10 09:30:00", "Case filed", "Officer Amit"),
        (3, "Court", "2024-03-20 10:00:00", "Case sent to court", "Officer Amit"),
    ]
    cursor.executemany("""
        INSERT INTO case_status (fir_id, status, status_date, remarks, updated_by) 
        VALUES (%s, %s, %s, %s, %s)
    """, status_entries)
    
    conn.commit()
    cursor.close()
    conn.close()
    print("✅ Sample data inserted successfully!")

if __name__ == "__main__":
    insert_sample_data()