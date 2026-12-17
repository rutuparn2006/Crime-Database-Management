
import streamlit as st
import pandas as pd
import pg8000
import ssl
from datetime import date

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Crime Record Management System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# CUSTOM DESIGN
# ==========================================

st.markdown("""
<style>
    .main {
        background-color: #f5f7fb;
    }

    h1, h2, h3 {
        color: #172554;
    }

    [data-testid="stSidebar"] {
        background-color: #101827;
    }

    [data-testid="stSidebar"] * {
        color: white;
    }

    div[data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #e5e7eb;
    }

    div.stButton > button,
    div.stFormSubmitButton > button {
        background-color: #1d4ed8;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 8px 18px;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    config = st.secrets["postgres"]

    ssl_context = (
        ssl.create_default_context()
        if config.get("use_ssl", False)
        else None
    )

    return pg8000.connect(
        host=config["host"],
        port=int(config["port"]),
        database=config["database"],
        user=config["user"],
        password=config["password"],
        ssl_context=ssl_context
    )


def execute_query(query, params=None, fetch=False):

    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())

        if fetch:
            rows = cursor.fetchall()
            columns = [item[0] for item in cursor.description]
            return pd.DataFrame(rows, columns=columns)

        conn.commit()
        return True

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def fetch_data(query, params=None):
    return execute_query(query, params, fetch=True)


# ==========================================
# HEADER
# ==========================================

st.title("🛡️ Crime Record Management System")

st.caption(
    "Police Department | Crime Investigation & Records Dashboard"
)

st.divider()


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

st.sidebar.title("🛡️ CRMS")
st.sidebar.caption("Management Portal")
st.sidebar.divider()

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "FIR Records",
        "Criminal Records",
        "Officers",
        "Search Criminal",
        "Add Criminal",
        "Add Officer",
        "Register FIR",
        "Update FIR Status",
        "Delete Records"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Crime Record Management System")


# ==========================================
# DATABASE CONNECTION CHECK
# ==========================================

try:

    # ======================================
    # DASHBOARD
    # ======================================

    if page == "Dashboard":

        st.subheader("📊 Dashboard Overview")

        stats = fetch_data("""
            SELECT
                (SELECT COUNT(*) FROM fir) AS total_firs,
                (SELECT COUNT(*) FROM criminals) AS total_criminals,
                (SELECT COUNT(*) FROM fir
                 WHERE status != 'Closed') AS open_cases,
                (SELECT COUNT(*) FROM crimes
                 WHERE severity IN ('High', 'Critical'))
                 AS high_severity,
                (SELECT COUNT(*) FROM officers) AS total_officers
        """)

        values = stats.iloc[0]

        c1, c2, c3, c4, c5 = st.columns(5)

        c1.metric("Total FIRs", values["total_firs"])
        c2.metric("Criminals", values["total_criminals"])
        c3.metric("Open Cases", values["open_cases"])
        c4.metric("High Severity", values["high_severity"])
        c5.metric("Officers", values["total_officers"])

        st.divider()

        st.subheader("📋 Recent FIR Records")

        df = fetch_data("""
            SELECT
                f.fir_number,
                c.name AS criminal,
                o.name AS officer,
                cr.crime_type,
                f.incident_date,
                f.status
            FROM fir f
            LEFT JOIN criminals c
                ON f.criminal_id = c.criminal_id
            LEFT JOIN officers o
                ON f.officer_id = o.officer_id
            LEFT JOIN crimes cr
                ON f.crime_id = cr.crime_id
            ORDER BY f.fir_id DESC
            LIMIT 10
        """)

        st.dataframe(df, use_container_width=True)

        st.divider()

        st.subheader("📈 Crime Severity Distribution")

        severity = fetch_data("""
            SELECT severity, COUNT(*) AS total
            FROM crimes
            GROUP BY severity
        """)

        if not severity.empty:
            st.bar_chart(
                severity.set_index("severity")
            )


    # ======================================
    # FIR RECORDS
    # ======================================

    elif page == "FIR Records":

        st.subheader("📋 All FIR Records")

        df = fetch_data("""
            SELECT
                f.fir_id,
                f.fir_number,
                c.name AS criminal,
                o.name AS officer,
                cr.crime_type,
                co.court_name,
                f.incident_date,
                f.incident_location,
                f.status
            FROM fir f
            LEFT JOIN criminals c
                ON f.criminal_id = c.criminal_id
            LEFT JOIN officers o
                ON f.officer_id = o.officer_id
            LEFT JOIN crimes cr
                ON f.crime_id = cr.crime_id
            LEFT JOIN courts co
                ON f.court_id = co.court_id
            ORDER BY f.fir_id DESC
        """)

        st.write(f"Total FIR records: {len(df)}")

        st.dataframe(df, use_container_width=True)


    # ======================================
    # CRIMINAL RECORDS
    # ======================================

    elif page == "Criminal Records":

        st.subheader("👤 Criminal Records")

        df = fetch_data("""
            SELECT
                criminal_id,
                name,
                date_of_birth,
                address,
                crime_history,
                prior_crimes
            FROM criminals
            ORDER BY criminal_id DESC
        """)

        st.write(f"Total Criminals: {len(df)}")

        st.dataframe(df, use_container_width=True)


    # ======================================
    # OFFICERS
    # ======================================

    elif page == "Officers":

        st.subheader("👮 Police Officer Records")

        df = fetch_data("""
            SELECT
                officer_id,
                name,
                rank,
                station,
                badge_number
            FROM officers
            ORDER BY officer_id DESC
        """)

        st.write(f"Total Officers: {len(df)}")

        st.dataframe(df, use_container_width=True)


    # ======================================
    # SEARCH CRIMINAL
    # ======================================

    elif page == "Search Criminal":

        st.subheader("🔎 Search Criminal")

        search = st.text_input(
            "Enter criminal name",
            placeholder="Search by name..."
        )

        if search:

            df = fetch_data("""
                SELECT
                    criminal_id,
                    name,
                    date_of_birth,
                    address,
                    crime_history,
                    prior_crimes
                FROM criminals
                WHERE name ILIKE %s
                ORDER BY criminal_id DESC
            """, (f"%{search}%",))

            if not df.empty:
                st.success(f"{len(df)} matching record(s) found")
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No matching records found.")


    # ======================================
    # ADD CRIMINAL
    # ======================================

    elif page == "Add Criminal":

        st.subheader("➕ Register New Criminal")

        with st.form("criminal_form"):

            name = st.text_input("Full Name")

            dob = st.date_input(
                "Date of Birth",
                value=date(1990, 1, 1),
                max_value=date.today()
            )

            address = st.text_area("Address")

            history = st.text_area("Crime History")

            submitted = st.form_submit_button(
                "Add Criminal"
            )

            if submitted:

                if not name.strip():
                    st.error("Name is required.")

                else:

                    execute_query("""
                        INSERT INTO criminals
                        (name, date_of_birth, address,
                         crime_history, prior_crimes)
                        VALUES (%s, %s, %s, %s, 0)
                    """, (
                        name.strip(),
                        dob,
                        address.strip(),
                        history.strip()
                    ))

                    st.success(
                        f"Criminal '{name}' added successfully!"
                    )


    # ======================================
    # ADD OFFICER
    # ======================================

    elif page == "Add Officer":

        st.subheader("➕ Register New Police Officer")

        with st.form("officer_form"):

            name = st.text_input("Officer Name")

            rank = st.selectbox(
                "Officer Rank",
                [
                    "Constable",
                    "ASI",
                    "Sub-Inspector",
                    "Inspector",
                    "Deputy Superintendent",
                    "Other"
                ]
            )

            station = st.text_input("Police Station")

            badge = st.text_input("Badge Number")

            submitted = st.form_submit_button(
                "Register Officer"
            )

            if submitted:

                if not all([
                    name.strip(),
                    station.strip(),
                    badge.strip()
                ]):
                    st.error("Please complete all fields.")

                else:

                    execute_query("""
                        INSERT INTO officers
                        (name, rank, station, badge_number)
                        VALUES (%s, %s, %s, %s)
                    """, (
                        name.strip(),
                        rank,
                        station.strip(),
                        badge.strip()
                    ))

                    st.success(
                        f"Officer '{name}' registered successfully!"
                    )


    # ======================================
    # REGISTER FIR
    # ======================================

    elif page == "Register FIR":

        st.subheader("📑 Register New FIR")

        criminals = fetch_data("""
            SELECT criminal_id, name
            FROM criminals
            ORDER BY name
        """)

        officers = fetch_data("""
            SELECT officer_id, name
            FROM officers
            ORDER BY name
        """)

        crimes = fetch_data("""
            SELECT crime_id, crime_type
            FROM crimes
            ORDER BY crime_type
        """)

        courts = fetch_data("""
            SELECT court_id, court_name
            FROM courts
            ORDER BY court_name
        """)

        if criminals.empty:
            st.warning("Add a criminal before registering an FIR.")

        elif officers.empty:
            st.warning("Add an officer before registering an FIR.")

        elif crimes.empty:
            st.warning("Add crime categories to the database first.")

        elif courts.empty:
            st.warning("Add court records to the database first.")

        else:

            with st.form("fir_form"):

                fir_number = st.text_input("FIR Number")

                criminal = st.selectbox(
                    "Select Criminal",
                    criminals.to_dict("records"),
                    format_func=lambda x: x["name"]
                )

                officer = st.selectbox(
                    "Investigating Officer",
                    officers.to_dict("records"),
                    format_func=lambda x: x["name"]
                )

                crime = st.selectbox(
                    "Crime Type",
                    crimes.to_dict("records"),
                    format_func=lambda x: x["crime_type"]
                )

                court = st.selectbox(
                    "Select Court",
                    courts.to_dict("records"),
                    format_func=lambda x: x["court_name"]
                )

                incident_date = st.date_input(
                    "Incident Date",
                    value=date.today(),
                    max_value=date.today()
                )

                location = st.text_input("Incident Location")

                complaint = st.text_area("Complaint Details")

                submitted = st.form_submit_button(
                    "Register FIR"
                )

                if submitted:

                    if not all([
                        fir_number.strip(),
                        location.strip(),
                        complaint.strip()
                    ]):

                        st.error("Please complete all required fields.")

                    else:

                        execute_query("""
                            INSERT INTO fir (
                                fir_number,
                                criminal_id,
                                officer_id,
                                crime_id,
                                court_id,
                                incident_date,
                                incident_location,
                                complaint_text,
                                status
                            )
                            VALUES (%s, %s, %s, %s, %s,
                                    %s, %s, %s, 'Active')
                        """, (
                            fir_number.strip(),
                            criminal["criminal_id"],
                            officer["officer_id"],
                            crime["crime_id"],
                            court["court_id"],
                            incident_date,
                            location.strip(),
                            complaint.strip()
                        ))

                        st.success(
                            f"FIR {fir_number} registered successfully!"
                        )


    # ======================================
    # UPDATE FIR STATUS
    # ======================================

    elif page == "Update FIR Status":

        st.subheader("🔄 Update FIR Case Status")

        firs = fetch_data("""
            SELECT fir_id, fir_number, status
            FROM fir
            ORDER BY fir_id DESC
        """)

        if firs.empty:

            st.info("No FIR records available.")

        else:

            with st.form("status_form"):

                selected_fir = st.selectbox(
                    "Select FIR",
                    firs.to_dict("records"),
                    format_func=lambda x:
                        f"{x['fir_number']} - {x['status']}"
                )

                new_status = st.selectbox(
                    "New Status",
                    [
                        "Active",
                        "Under Investigation",
                        "Court",
                        "Closed"
                    ]
                )

                remarks = st.text_area("Status Update Remarks")

                updated_by = st.text_input("Updated By")

                submitted = st.form_submit_button(
                    "Update Status"
                )

                if submitted:

                    if not updated_by.strip():
                        st.error("Please enter the officer name.")

                    else:

                        conn = get_connection()

                        try:
                            cursor = conn.cursor()

                            cursor.execute("""
                                UPDATE fir
                                SET status = %s
                                WHERE fir_id = %s
                            """, (
                                new_status,
                                selected_fir["fir_id"]
                            ))

                            cursor.execute("""
                                INSERT INTO case_status
                                (fir_id, status, remarks, updated_by)
                                VALUES (%s, %s, %s, %s)
                            """, (
                                selected_fir["fir_id"],
                                new_status,
                                remarks.strip(),
                                updated_by.strip()
                            ))

                            conn.commit()

                            st.success(
                                f"FIR {selected_fir['fir_number']} "
                                f"updated successfully!"
                            )

                        except Exception:
                            conn.rollback()
                            raise

                        finally:
                            conn.close()



    # ======================================
    # DELETE RECORDS
    # ======================================

    elif page == "Delete Records":

        st.subheader("🗑️ Delete Records")
        st.warning(
            "Deletion is permanent. This page blocks deletion when another "
            "record depends on the selected record, to protect database links."
        )

        record_type = st.selectbox(
            "Choose record type",
            ["Criminal", "Officer", "FIR"]
        )

        if record_type == "Criminal":
            records = fetch_data("""
                SELECT criminal_id, name, address
                FROM criminals
                ORDER BY criminal_id DESC
            """)
            id_column = "criminal_id"
            table_name = "criminals"
            label_func = lambda r: (
                f"ID {r['criminal_id']} — {r['name']} "
                f"({r['address'] or 'No address'})"
            )
            dependency_query = """
                SELECT COUNT(*) FROM fir WHERE criminal_id = %s
            """
            dependency_message = (
                "This criminal is linked to one or more FIRs. "
                "Deletion is blocked so case records are not damaged."
            )

        elif record_type == "Officer":
            records = fetch_data("""
                SELECT officer_id, name, badge_number, station
                FROM officers
                ORDER BY officer_id DESC
            """)
            id_column = "officer_id"
            table_name = "officers"
            label_func = lambda r: (
                f"ID {r['officer_id']} — {r['name']} "
                f"(Badge: {r['badge_number']})"
            )
            dependency_query = """
                SELECT COUNT(*) FROM fir WHERE officer_id = %s
            """
            dependency_message = (
                "This officer is assigned to one or more FIRs. "
                "Deletion is blocked so case records are not damaged."
            )

        else:
            records = fetch_data("""
                SELECT fir_id, fir_number, status, incident_date
                FROM fir
                ORDER BY fir_id DESC
            """)
            id_column = "fir_id"
            table_name = "fir"
            label_func = lambda r: (
                f"ID {r['fir_id']} — {r['fir_number']} "
                f"({r['status']}, {r['incident_date']})"
            )
            dependency_query = """
                SELECT COUNT(*) FROM case_status WHERE fir_id = %s
            """
            dependency_message = (
                "This FIR has case-status history. Deletion is blocked "
                "to preserve its status/audit history."
            )

        if records.empty:
            st.info(f"No {record_type.lower()} records are available.")
        else:
            selected_record = st.selectbox(
                f"Select {record_type} to delete",
                records.to_dict("records"),
                format_func=label_func,
                key=f"delete_{record_type.lower()}_selection"
            )

            record_id = selected_record[id_column]

            st.write("**Selected record details**")
            st.json({
                key: (str(value) if value is not None else None)
                for key, value in selected_record.items()
            })

            st.error(
                "Please verify the selected record carefully. "
                "This action cannot be undone."
            )

            confirm_delete = st.checkbox(
                f"I confirm that I want to permanently delete this "
                f"{record_type.lower()}.",
                key=f"confirm_delete_{record_type.lower()}"
            )

            if st.button(
                f"Delete {record_type}",
                type="primary",
                disabled=not confirm_delete,
                key=f"delete_{record_type.lower()}_button"
            ):
                conn = get_connection()
                try:
                    cursor = conn.cursor()

                    cursor.execute(dependency_query, (record_id,))
                    dependent_count = cursor.fetchone()[0]

                    if dependent_count > 0:
                        conn.rollback()
                        st.error(dependency_message)
                    else:
                        cursor.execute(
                            f'DELETE FROM "{table_name}" '
                            f'WHERE "{id_column}" = %s',
                            (record_id,)
                        )

                        if cursor.rowcount == 1:
                            conn.commit()
                            st.success(
                                f"{record_type} record deleted successfully."
                            )
                            st.rerun()
                        else:
                            conn.rollback()
                            st.warning(
                                "The selected record was not found. "
                                "Refresh the page and try again."
                            )

                except Exception as delete_error:
                    conn.rollback()
                    st.error(
                        "Could not delete this record. The database may "
                        "have another linked record that prevents deletion."
                    )
                    st.code(str(delete_error))
                finally:
                    conn.close()



# ==========================================
# ERROR HANDLING
# ==========================================

except Exception as e:

    st.error("Something went wrong!")

    st.code(str(e))

    st.info(
        "Check your PostgreSQL connection, table names "
        "and database configuration."
    )


# ==========================================
# FOOTER
# ==========================================

st.divider()

st.caption(
    "Crime Record Management System | "
    "Python • Streamlit • PostgreSQL"
)
