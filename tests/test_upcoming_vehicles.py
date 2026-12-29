import json
from datetime import date, timedelta
from tools.inventory_tool import get_upcoming_vehicles
from unittest.mock import patch

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
from tools.inventory_tool import DB_PATH


def test_upcoming_inventory():

    response = get_upcoming_vehicles()
    print(json.dumps(response, indent=4))

    results = response["results"]

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in results
    ]

    assert vehicles == [("Kia", "EV6")]
    print("PASS: Expected upcoming vehicle retrieved.")

    assert ("Volvo", "XC40") not in vehicles
    print("PASS: Vehicle outside availability window excluded.")

    assert ("Mercedes", "C200") not in vehicles
    print("PASS: Vehicle with unknown availability excluded.")

    today = date(2027, 1, 1)
    end_date = today + timedelta(days=60)

    for record in results:
        expected_date = date.fromisoformat(
            record["expected_available_date"]
        )

        assert today <= expected_date <= end_date

    print("PASS: Availability dates within permitted window.")

    assert response["truncated"] is False
    print("PASS: Results are not truncated.")

def test_upcoming_eligibility():

    for age in (23, 24):
        response = get_upcoming_vehicles(
            age=age,
            licence_months=24
        )

        assert response["results"] == []
        print(f"PASS: EV power restriction enforced at age {age}.")

    response = get_upcoming_vehicles(
        age=25,
        licence_months=24
    )

    assert len(response["results"]) == 1
    assert response["results"][0]["model"] == "EV6"
    print("PASS: Age-related restrictions lifted at 25.")

    for age, licence_months in [(20, 24), (25, 11)]:
        response = get_upcoming_vehicles(
            age=age,
            licence_months=licence_months
        )

        assert response["eligible"] is False
        assert response["results"] == []

        print(
            f"PASS: Age {age}, licence "
            f"{licence_months} months rejected."
        )

def test_upcoming_database_access():

    for age, licence_months in [(20, 24), (25, 11)]:

        with patch("tools.inventory_tool.sqlite3.connect") as mock_connect:

            response = get_upcoming_vehicles(
                age=age,
                licence_months=licence_months
            )

            assert response["eligible"] is False
            assert response["results"] == []

            mock_connect.assert_not_called()

        print(
            f"PASS: No database access for age {age}, "
            f"licence {licence_months} months."
        )

def test_upcoming_search_preferences():

    test_cases = [
        ({"fuel_type": "Electric"}, True),
        ({"fuel_type": "Petrol"}, False),
        ({"max_monthly_price_pence": 42500}, True),
        ({"max_monthly_price_pence": 42499}, False),
        ({"manufacturer": "Kia"}, True),
        ({"manufacturer": "BMW"}, False),
        ({"vehicle_category": "SUV"}, True),
        ({"vehicle_category": "Hatchback"}, False),
        ({
            "fuel_type": "Electric",
            "vehicle_category": "SUV",
            "max_monthly_price_pence": 45000
        }, True)
    ]

    for criteria, expected_match in test_cases:

        response = get_upcoming_vehicles(**criteria)

        vehicles = [
            (record["manufacturer"], record["model"])
            for record in response["results"]
        ]

        expected = [("Kia", "EV6")] if expected_match else []

        assert vehicles == expected

        print(f"PASS: Search preferences enforced: {criteria}")

def test_upcoming_date_boundaries():

    fixed_today = date(2027, 1, 1)

    test_cases = [
        ("Yesterday", -1, 0),
        ("Today", 0, 0),
        ("Day1", 1, 0),
        ("Day59", 59, 0),
        ("Day60", 60, 0),
        ("Day61", 61, 0),
        ("Unknown", None, 0),
        ("CurrentlyAvailable", 1, 1)
    ]

    with TemporaryDirectory() as temp_dir:

        test_db = Path(temp_dir) / "inventory.db"

        with closing(sqlite3.connect(
            DB_PATH.as_uri() + "?mode=ro", uri=True
        )) as source:

            with closing(sqlite3.connect(test_db)) as destination:
                source.backup(destination)

                destination.execute("DELETE FROM vehicles")

                for vehicle_id, (model, offset, available) in enumerate(
                    test_cases, start=1
                ):

                    expected_date = (
                        (fixed_today + timedelta(days=offset)).isoformat()
                        if offset is not None else None
                    )

                    destination.execute("""
                        INSERT INTO vehicles (
                            vehicle_id, manufacturer, model,
                            vehicle_category, fuel_type,
                            engine_capacity_cc, power_kw,
                            monthly_price_pence, available,
                            expected_available_date
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        vehicle_id, "Test", model,
                        "Hatchback", "Electric",
                        None, 100, 30000, available,
                        expected_date
                    ))

                invalid_dates = [
                    "2027-02-30",
                    "2027-02-29",
                    "2027-02-99",
                    "2027-02-15abc",
                    "invalid-date",
                    "2027-02-15 12:00:00"
                ]

                for vehicle_id, invalid_date in enumerate(
                    invalid_dates, start=9
                ):
                    destination.execute("""
                        INSERT INTO vehicles (
                            vehicle_id, manufacturer, model,
                            vehicle_category, fuel_type,
                            engine_capacity_cc, power_kw,
                            monthly_price_pence, available,
                            expected_available_date
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        vehicle_id, "Test", f"InvalidDate{vehicle_id}",
                        "Hatchback", "Electric",
                        None, 100, 30000, 0,
                        invalid_date
                    ))

                destination.commit()
        with patch("tools.inventory_tool.DB_PATH", test_db):
            with patch("tools.inventory_tool.date") as mock_date:

                mock_date.today.return_value = fixed_today

                response = get_upcoming_vehicles()

        models = [
            record["model"]
            for record in response["results"]
        ]
        print("Retrieved models:", models)
        assert models == ["Today", "Day1", "Day59", "Day60"]
        print("PASS: All six malformed availability dates excluded.")

        print("PASS: Today included.")
        print("PASS: Day 1 included.")
        print("PASS: Day 59 included.")
        print("PASS: Day 60 included.")
        print("PASS: Past availability excluded.")
        print("PASS: Day 61 excluded.")
        print("PASS: Unknown availability excluded.")
        print("PASS: Currently available vehicles excluded.")


if __name__ == "__main__":

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        test_upcoming_inventory()
        test_upcoming_eligibility()
        test_upcoming_database_access()
        test_upcoming_search_preferences()

    test_upcoming_date_boundaries()