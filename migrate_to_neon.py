
import ssl
import getpass
import pg8000

TABLES = [
    "users",
    "officers",
    "criminals",
    "crimes",
    "courts",
    "fir",
    "case_status"
]

ID_COLUMNS = {
    "users": "user_id",
    "officers": "officer_id",
    "criminals": "criminal_id",
    "crimes": "crime_id",
    "courts": "court_id",
    "fir": "fir_id",
    "case_status": "status_id"
}


def connect(host, database, user, password, port=5432, use_ssl=False):
    return pg8000.connect(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password,
        ssl_context=ssl.create_default_context() if use_ssl else None
    )


def count_records(conn, table):
    cur = conn.cursor()
    cur.execute(f'SELECT COUNT(*) FROM "{table}"')
    count = cur.fetchone()[0]
    cur.close()
    return count


def migrate():
    print("\n=== CRMS PostgreSQL Migration ===")

    source = None
    target = None

    try:
        # LOCAL DATABASE CONNECTION (SSL DISABLED)
        print("\n--- Local PostgreSQL ---")

        local_password = getpass.getpass(
            "Enter LOCAL PostgreSQL password: "
        )

        source = connect(
            host="localhost",
            database="crime_db",
            user="postgres",
            password=local_password,
            use_ssl=False
        )

        print("Local PostgreSQL connected successfully!")

        # NEON DATABASE CONNECTION (SSL ENABLED)
        print("\n--- Neon PostgreSQL ---")
        print("Enter your updated Neon credentials.")

        neon_host = input("Neon host: ").strip()
        neon_user = input("Neon username: ").strip()
        neon_password = getpass.getpass("Neon password: ")

        target = connect(
            host=neon_host,
            database="neondb",
            user=neon_user,
            password=neon_password,
            port=5432,
            use_ssl=True
        )

        print("Neon PostgreSQL connected successfully!")

        # CHECK DESTINATION TABLES
        print("\nChecking Neon tables...")

        for table in TABLES:
            destination_count = count_records(target, table)

            if destination_count != 0:
                raise RuntimeError(
                    f"Neon table '{table}' already contains "
                    f"{destination_count} records. "
                    "Migration stopped to prevent duplicates."
                )

        print("All destination tables are empty.")

        # DISPLAY SOURCE RECORD COUNTS
        print("\nLocal database record counts:")

        for table in TABLES:
            print(f"{table}: {count_records(source, table)}")

        confirm = input(
            "\nProceed with migration? Type YES to continue: "
        )

        if confirm != "YES":
            print("Migration cancelled.")
            return

        target_cursor = target.cursor()

        # MIGRATE RECORDS
        for table in TABLES:
            print(f"\nMigrating {table}...")

            source_cursor = source.cursor()

            source_cursor.execute(f'SELECT * FROM "{table}"')

            columns = [
                description[0]
                for description in source_cursor.description
            ]

            rows = source_cursor.fetchall()
            source_cursor.close()

            if not rows:
                print(f"No records in {table}. Skipping.")
                continue

            # CHECK TARGET COLUMNS
            target_cursor.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = %s
                """,
                (table,)
            )

            target_columns = {
                row[0] for row in target_cursor.fetchall()
            }

            missing = set(columns) - target_columns

            if missing:
                raise RuntimeError(
                    f"Missing columns in Neon {table}: {missing}"
                )

            # INSERT RECORDS
            column_sql = ", ".join(
                f'"{column}"' for column in columns
            )

            placeholders = ", ".join(
                ["%s"] * len(columns)
            )

            insert_sql = (
                f'INSERT INTO "{table}" '
                f'({column_sql}) VALUES ({placeholders})'
            )

            target_cursor.executemany(insert_sql, rows)

            print(
                f"Imported {len(rows)} records into {table}."
            )

        # RESET SERIAL ID SEQUENCES
        print("\nResetting ID sequences...")

        for table, id_column in ID_COLUMNS.items():

            target_cursor.execute(
                f"""
                SELECT setval(
                    pg_get_serial_sequence('{table}', '{id_column}'),
                    COALESCE(MAX("{id_column}"), 1),
                    COUNT(*) > 0
                )
                FROM "{table}"
                """
            )

        # COMMIT TRANSACTION
        target.commit()

        print("\n================================")
        print("     MIGRATION SUCCESSFUL!")
        print("================================")

        print("\nNeon record counts:")

        for table in TABLES:
            print(f"{table}: {count_records(target, table)}")

    except Exception as error:

        if target is not None:
            target.rollback()

        print("\nMIGRATION FAILED.")
        print("Migration transaction rolled back.")
        print("Error:", error)

    finally:

        if source is not None:
            source.close()

        if target is not None:
            target.close()


if __name__ == "__main__":
    migrate()
