import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "customers.db"


def populate_customer_database():
    customers = [
        ("C001", "John Smith", "Ford", "Focus",
         25000, "2026-06-01", "2029-06-01"),

        ("C002", "David Jones", "BMW", "320i",
         45000, "2026-09-01", "2029-09-01"),

        ("C003", "Sarah Brown", "Nissan", "Leaf",
         27500, "2026-12-01", "2029-12-01")
    ]

    with sqlite3.connect(DB_PATH) as connection:
        connection.executemany("""
            INSERT INTO customer_leases (
                customer_id,
                customer_name,
                vehicle_make,
                vehicle_model,
                monthly_payment_pence,
                lease_start,
                lease_end
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, customers)

    print(f"Inserted {len(customers)} customer lease records.")


if __name__ == "__main__":
    populate_customer_database()