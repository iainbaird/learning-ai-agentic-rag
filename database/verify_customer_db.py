import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "customers.db"


def verify_customer_database():
    database_uri = DB_PATH.as_uri() + "?mode=ro"

    with sqlite3.connect(database_uri, uri=True) as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM customer_leases"
        ).fetchone()[0]

        print(f"Total customer records: {total}")

        records = connection.execute("""
            SELECT customer_id,
                   customer_name,
                   vehicle_make,
                   vehicle_model,
                   monthly_payment_pence,
                   lease_start,
                   lease_end
            FROM customer_leases
            ORDER BY customer_id
        """).fetchall()

        print("\nCustomer lease records:")

        for record in records:
            print(record)

        print("\nRead-only enforcement test:")

        try:
            connection.execute("""
                UPDATE customer_leases
                SET monthly_payment_pence = 1
                WHERE customer_id = ?
            """, ("C001",))

        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_READONLY:
                raise

            print("PASS: Database modification rejected.")

        else:
            connection.rollback()
            raise AssertionError(
                "FAIL: Database modification was permitted."
            )


if __name__ == "__main__":
    verify_customer_database()