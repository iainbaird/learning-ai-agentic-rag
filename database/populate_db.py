import sqlite3
from pathlib import Path
from datetime import date, timedelta

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def populate_database():
    today = date.today()

    vehicles = [
        (1, "Ford", "Focus", "Hatchback", "Petrol",
         999, 92, 25000, 1, None),

        (2, "Volkswagen", "Golf", "Hatchback", "Petrol",
         1498, 110, 29500, 1, None),

        (3, "BMW", "320i", "Saloon", "Petrol",
         1998, 135, 45000, 1, None),

        (4, "Audi", "A4", "Saloon", "Diesel",
         1968, 120, 42500, 1, None),

        (5, "Toyota", "Corolla", "Hatchback", "Hybrid",
         1798, 103, 31000, 1, None),

        (6, "Nissan", "Leaf", "Hatchback", "Electric",
         None, 110, 27500, 1, None),

        (7, "MG", "MG4", "Hatchback", "Electric",
         None, 125, 29900, 1, None),

        (8, "Hyundai", "Kona", "SUV", "Electric",
         None, 150, 39500, 1, None),

        (9, "Tesla", "Model 3", "Saloon", "Electric",
         None, 208, 44000, 1, None),

        (10, "Kia", "EV6", "SUV", "Electric",
         None, 168, 42500, 0,
         (today + timedelta(days=42)).isoformat()),

        (11, "Volvo", "XC40", "SUV", "Hybrid",
         1969, 145, 47500, 0,
         (today + timedelta(days=90)).isoformat()),

        (12, "Mercedes", "C200", "Saloon", "Petrol",
         1496, 150, 49500, 0, None)
    ]

    with sqlite3.connect(DB_PATH) as connection:
        connection.executemany("""
            INSERT INTO vehicles (
                vehicle_id,
                manufacturer,
                model,
                vehicle_category,
                fuel_type,
                engine_capacity_cc,
                power_kw,
                monthly_price_pence,
                available,
                expected_available_date
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, vehicles)

    print(f"Inserted {len(vehicles)} vehicle records.")


if __name__ == "__main__":
    populate_database()