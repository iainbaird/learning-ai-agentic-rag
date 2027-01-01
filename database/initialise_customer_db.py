import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "customers.db"


def initialise_customer_database():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS customer_leases (
                customer_id TEXT PRIMARY KEY NOT NULL,
                customer_name TEXT NOT NULL,
                vehicle_make TEXT NOT NULL,
                vehicle_model TEXT NOT NULL,
                monthly_payment_pence INTEGER NOT NULL
                    CHECK (monthly_payment_pence > 0),
                lease_start TEXT NOT NULL,
                lease_end TEXT NOT NULL
                    CHECK (lease_end > lease_start)
            ) STRICT
        """)

    print("Customer database initialised successfully.")


if __name__ == "__main__":
    initialise_customer_database()