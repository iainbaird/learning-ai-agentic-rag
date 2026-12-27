import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def initialise_database():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS vehicles (
                vehicle_id INTEGER PRIMARY KEY,
                manufacturer TEXT NOT NULL,
                model TEXT NOT NULL,
                vehicle_category TEXT NOT NULL,
                fuel_type TEXT NOT NULL
                    CHECK (fuel_type IN (
                        'Petrol', 'Diesel', 'Hybrid', 'Electric'
                    )),
                engine_capacity_cc INTEGER
                    CHECK (engine_capacity_cc > 0),
                power_kw INTEGER NOT NULL
                    CHECK (power_kw > 0),
                monthly_price_pence INTEGER NOT NULL
                    CHECK (monthly_price_pence > 0),
                available INTEGER NOT NULL
                    CHECK (available IN (0, 1)),
                expected_available_date TEXT
            ) STRICT
        """)

    print("Inventory database initialised successfully.")


if __name__ == "__main__":
    initialise_database()