import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "inventory.db"


def test_read_only_connection():
    database_uri = DB_PATH.as_uri() + "?mode=ro"

    connection = sqlite3.connect(database_uri, uri=True)

    try:
        with connection:
            try:
                connection.execute("""
                    UPDATE vehicles
                    SET monthly_price_pence = 1
                    WHERE vehicle_id = 1
                """)
            except sqlite3.OperationalError as error:
                assert error.sqlite_errorcode == sqlite3.SQLITE_READONLY
            else:
                raise AssertionError("Read-only restriction failed.")

            price = connection.execute("""
                SELECT monthly_price_pence
                FROM vehicles
                WHERE vehicle_id = 1
            """).fetchone()[0]

            assert price == 25000

        print("PASS: Database write operation rejected.")
        print("PASS: Original vehicle price preserved.")

    finally:
        connection.close()


if __name__ == "__main__":
    test_read_only_connection()