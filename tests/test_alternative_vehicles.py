import json
from tools.inventory_tool import (
    get_available_vehicles,
    get_alternative_vehicles
)
from unittest.mock import patch


def test_alternative_inventory():

    criteria = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 45000
    }

    original = get_available_vehicles(**criteria)

    assert original["results"] == []
    print("PASS: No matching vehicles currently available.")

    response = get_alternative_vehicles(**criteria)

    print(json.dumps(response, indent=4))

    results = response["results"]

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in results
    ]

    assert vehicles == [("Hyundai", "Kona")]
    print("PASS: Alternative vehicle retrieved.")

    assert all(
        record["fuel_type"] == "Electric"
        for record in results
    )
    print("PASS: Fuel type preserved.")

    assert all(
        record["vehicle_category"] == "SUV"
        for record in results
    )
    print("PASS: Vehicle category preserved.")

    assert all(
        record["monthly_price_pence"] <= 45000
        for record in results
    )
    print("PASS: Maximum monthly budget preserved.")

    assert response["truncated"] is False
    print("PASS: Results are not truncated.")


def test_alternative_eligibility():

    criteria = {
        "manufacturer": "BMW",
        "model": "i4",
        "fuel_type": "Electric",
        "vehicle_category": "Saloon",
        "max_monthly_price_pence": 50000
    }

    for age in (23, 24):

        response = get_alternative_vehicles(
            **criteria,
            age=age,
            licence_months=24
        )

        assert response["results"] == []
        print(f"PASS: EV power restriction enforced at age {age}.")

    response = get_alternative_vehicles(
        **criteria,
        age=25,
        licence_months=24
    )

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in response["results"]
    ]

    assert vehicles == [("Tesla", "Model 3")]
    print("PASS: Age-related restrictions lifted at 25.")

    for age, licence_months in [(20, 24), (25, 11)]:

        response = get_alternative_vehicles(
            **criteria,
            age=age,
            licence_months=licence_months
        )

        assert response["eligible"] is False
        assert response["results"] == []

        print(
            f"PASS: Age {age}, licence "
            f"{licence_months} months rejected."
        )

def test_alternative_database_access():

    for age, licence_months in [(20, 24), (25, 11)]:

        with patch("tools.inventory_tool.sqlite3.connect") as mock_connect:

            response = get_alternative_vehicles(
                manufacturer="Kia",
                model="EV6",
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

def test_alternative_input_validation():

    invalid_cases = [
        {"manufacturer": 123},
        {"manufacturer": ""},
        {"manufacturer": "   "},
        {"manufacturer": "A" * 51},
        {"model": 123},
        {"model": ""},
        {"model": "   "},
        {"model": "A" * 51}
    ]

    for criteria in invalid_cases:

        with patch("tools.inventory_tool.sqlite3.connect") as mock_connect:

            try:
                get_alternative_vehicles(**criteria)

            except (TypeError, ValueError):
                mock_connect.assert_not_called()

            else:
                raise AssertionError(
                    f"Invalid input accepted: {criteria}"
                )

        print(f"PASS: Rejected {criteria} before database access.")

def test_no_preferences_to_relax():

    test_cases = [
        {},
        {"fuel_type": "Electric"},
        {"max_monthly_price_pence": 30000},
        {"vehicle_category": "SUV"},
        {
            "fuel_type": "Electric",
            "vehicle_category": "SUV",
            "max_monthly_price_pence": 30000
        }
    ]

    for criteria in test_cases:

        with patch("tools.inventory_tool.sqlite3.connect") as mock_connect:

            try:
                get_alternative_vehicles(**criteria)

            except ValueError as error:
                assert str(error) == "No vehicle preferences to relax."
                mock_connect.assert_not_called()

            else:
                raise AssertionError(
                    f"Unnecessary alternative search permitted: {criteria}"
                )

        print(f"PASS: Alternative search prevented: {criteria}")

def test_alternative_budget_boundary():

    test_cases = [
        (45000, True),
        (39500, True),
        (39499, False),
        (30000, False)
    ]

    for budget, expected_match in test_cases:

        response = get_alternative_vehicles(
            manufacturer="Kia",
            model="EV6",
            fuel_type="Electric",
            vehicle_category="SUV",
            max_monthly_price_pence=budget
        )

        vehicles = [
            (record["manufacturer"], record["model"])
            for record in response["results"]
        ]

        expected = [("Hyundai", "Kona")] if expected_match else []

        assert vehicles == expected

        print(f"PASS: Alternative budget enforced: {budget} pence.")


if __name__ == "__main__":
    test_alternative_inventory()
    test_alternative_eligibility()
    test_alternative_database_access()
    test_alternative_input_validation()
    test_no_preferences_to_relax()
    test_alternative_budget_boundary()