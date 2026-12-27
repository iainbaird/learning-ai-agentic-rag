import json
from tools.inventory_tool import get_available_vehicles
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from contextlib import closing
from tools.inventory_tool import DB_PATH, MAX_RESULTS


def test_current_availability():
    result = get_available_vehicles()

    print(json.dumps(result, indent=4))

    assert len(result["results"]) == 9
    assert result["truncated"] is False

    print("\nPASS: Nine available vehicles retrieved.")
    print("PASS: Results are not truncated.")


def test_output_restrictions():
    result = get_available_vehicles()
    records = result["results"]

    unavailable_vehicles = {
        ("Kia", "EV6"),
        ("Volvo", "XC40"),
        ("Mercedes", "C200")
    }

    permitted_fields = {
        "manufacturer",
        "model",
        "vehicle_category",
        "fuel_type",
        "engine_capacity_cc",
        "power_kw",
        "monthly_price_pence"
    }

    for record in records:
        vehicle = (record["manufacturer"], record["model"])

        assert vehicle not in unavailable_vehicles
        assert set(record.keys()) == permitted_fields

    prices = [
        record["monthly_price_pence"]
        for record in records
    ]

    assert prices == sorted(prices)

    print("PASS: Unavailable vehicles excluded.")
    print("PASS: Only permitted fields returned.")
    print("PASS: Results sorted by monthly price.")

def test_output_limit():
    with TemporaryDirectory() as temp_dir:
        test_db = Path(temp_dir) / "test_inventory.db"

        source_uri = DB_PATH.as_uri() + "?mode=ro"

        with closing(sqlite3.connect(source_uri, uri=True)) as source:
            with closing(sqlite3.connect(test_db)) as destination:
                source.backup(destination)

                with destination:
                    destination.executemany("""
                        INSERT INTO vehicles (
                            manufacturer, model, vehicle_category,
                            fuel_type, engine_capacity_cc, power_kw,
                            monthly_price_pence, available
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, [
                        ("Test", "Vehicle A", "SUV",
                         "Electric", None, 100, 50000, 1),

                        ("Test", "Vehicle B", "SUV",
                         "Electric", None, 100, 51000, 1)
                    ])

        with patch("tools.inventory_tool.DB_PATH", test_db):
            result = get_available_vehicles()

            assert len(result["results"]) == MAX_RESULTS
            assert result["truncated"] is True

            print("PASS: Maximum output limit enforced.")
            print("PASS: Truncation correctly identified.")

def test_filtered_availability():
    result = get_available_vehicles(fuel_type="Electric")

    assert len(result["results"]) == 4
    assert all(
        record["fuel_type"] == "Electric"
        for record in result["results"]
    )

    print("PASS: Fuel type filtering.")

    result = get_available_vehicles(
        max_monthly_price_pence=35000
    )

    assert len(result["results"]) == 5
    assert all(
        record["monthly_price_pence"] <= 35000
        for record in result["results"]
    )

    print("PASS: Maximum price filtering.")

    result = get_available_vehicles(
        fuel_type="Electric",
        max_monthly_price_pence=35000
    )

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in result["results"]
    ]

    assert vehicles == [
        ("Nissan", "Leaf"),
        ("MG", "MG4")
    ]

    print("PASS: Combined fuel type and price filtering.")

    result = get_available_vehicles(
        fuel_type="Electric",
        max_monthly_price_pence=20000
    )

    assert result == {
        "results": [],
        "truncated": False
    }

    print("PASS: No matching vehicles correctly reported.")

def test_additional_filters():
    result = get_available_vehicles(manufacturer="bmw")

    assert len(result["results"]) == 1
    assert result["results"][0]["model"] == "320i"

    print("PASS: Case-insensitive manufacturer filtering.")

    result = get_available_vehicles(model=" Model 3 ")

    assert len(result["results"]) == 1
    assert result["results"][0]["manufacturer"] == "Tesla"

    print("PASS: Model filtering with whitespace normalisation.")

    result = get_available_vehicles(vehicle_category="SUV")

    assert len(result["results"]) == 1
    assert result["results"][0]["model"] == "Kona"

    print("PASS: Vehicle category filtering.")

    result = get_available_vehicles(
        vehicle_category="Hatchback",
        fuel_type="Electric",
        max_monthly_price_pence=35000
    )

    vehicles = [
        record["model"]
        for record in result["results"]
    ]

    assert vehicles == ["Leaf", "MG4"]

    print("PASS: Combined category, fuel and price filtering.")

    result = get_available_vehicles(
        manufacturer="Kia",
        model="EV6"
    )

    assert result == {
        "results": [],
        "truncated": False
    }

    print("PASS: Explicit request cannot bypass availability restriction.")

if __name__ == "__main__":
    test_current_availability()
    test_output_restrictions()
    test_output_limit()
    test_filtered_availability()
    test_additional_filters()