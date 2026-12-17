from create_tables import create_tables
from insert_data import insert_data
from queries import view_all_firs, search_criminal, view_all_criminals, view_all_officers, high_severity_cases
from db_connect import get_connection

def add_fir():
    conn = get_connection()
    cur = conn.cursor()
    print("\n--- File New FIR ---")
    criminal_id = int(input("Enter Criminal ID: "))
    officer_id = int(input("Enter Officer ID: "))
    crime_id = int(input("Enter Crime ID: "))
    court_id = int(input("Enter Court ID: "))
    cur.execute("""
        INSERT INTO fir (criminal_id, officer_id, crime_id, court_id)
        VALUES (%s, %s, %s, %s)
    """, (criminal_id, officer_id, crime_id, court_id))
    conn.commit()
    cur.close()
    conn.close()
    print("FIR filed successfully!")

def update_status():
    conn = get_connection()
    cur = conn.cursor()
    print("\n--- Update Case Status ---")
    fir_id = int(input("Enter FIR ID to update: "))
    print("Options: Open | Under Investigation | Closed | Acquitted")
    new_status = input("Enter new status: ")
    remarks = input("Enter remarks: ")
    cur.execute("UPDATE fir SET status = %s WHERE fir_id = %s", (new_status, fir_id))
    cur.execute("""
        INSERT INTO case_status (fir_id, updated_status, remarks)
        VALUES (%s, %s, %s)
    """, (fir_id, new_status, remarks))
    conn.commit()
    cur.close()
    conn.close()
    print("Status updated successfully!")

def add_criminal():
    conn = get_connection()
    cur = conn.cursor()
    print("\n--- Add New Criminal ---")
    name = input("Name: ")
    dob = input("Date of Birth (YYYY-MM-DD): ")
    gender = input("Gender (Male/Female/Other): ")
    address = input("Address: ")
    cur.execute("""
        INSERT INTO criminals (name, dob, gender, address)
        VALUES (%s, %s, %s, %s)
    """, (name, dob, gender, address))
    conn.commit()
    cur.close()
    conn.close()
    print("Criminal record added!")

def main():
    print("Setting up database...")
    create_tables()
    insert_data()

    while True:
        print("\n====== CRIME RECORD MANAGEMENT SYSTEM ======")
        print("1. View All FIRs")
        print("2. View All Criminals")
        print("3. View All Officers")
        print("4. Search Criminal by Name")
        print("5. View High Severity Cases")
        print("6. File New FIR")
        print("7. Update Case Status")
        print("8. Add New Criminal")
        print("0. Exit")
        print("=============================================")

        choice = input("Enter your choice: ")

        if choice == "1":
            view_all_firs()
        elif choice == "2":
            view_all_criminals()
        elif choice == "3":
            view_all_officers()
        elif choice == "4":
            name = input("Enter name to search: ")
            search_criminal(name)
        elif choice == "5":
            high_severity_cases()
        elif choice == "6":
            add_fir()
        elif choice == "7":
            update_status()
        elif choice == "8":
            add_criminal()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Try again.")

if __name__ == "__main__":
    main()