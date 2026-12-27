import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def verify_database():
    database_uri = DB_PATH.as_uri() + "?mode=ro"

    with sqlite3.connect(database_uri, uri=True) as connection:
        total = connection.execute(
            "SELECT COUNT(*) FROM vehicles"
        ).fetchone()[0]

        available = connection.execute(
            "SELECT COUNT(*) FROM vehicles WHERE available = 1"
        ).fetchone()[0]

        unavailable = connection.execute(
            "SELECT COUNT(*) FROM vehicles WHERE available = 0"
        ).fetchone()[0]

        print(f"Total vehicles: {total}")
        print(f"Available vehicles: {available}")
        print(f"Unavailable vehicles: {unavailable}")

        print("\nUnavailable vehicle records:")

        records = connection.execute("""
            SELECT manufacturer, model, expected_available_date
            FROM vehicles
            WHERE available = 0
            ORDER BY vehicle_id
        """).fetchall()

        for record in records:
            print(record)


if __name__ == "__main__":
    verify_database()