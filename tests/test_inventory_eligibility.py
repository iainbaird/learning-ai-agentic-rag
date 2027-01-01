from tools.inventory_tool import get_available_vehicles
from unittest.mock import patch
import json
from tests.test_eligibility import make_policy

@patch(
    "security.eligibility.load_eligibility_policy",
    new=lambda: make_policy(22, "1.1")
)
def test_restricted_inventory():
    result = get_available_vehicles(
        age=23,
        licence_months=24
    )

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in result["results"]
    ]

    assert vehicles == [
        ("Ford", "Focus"),
        ("Nissan", "Leaf"),
        ("Volkswagen", "Golf"),
        ("MG", "MG4"),
        ("Hyundai", "Kona")
    ]

    assert result["truncated"] is False

    for manufacturer, model in vehicles:
        print(f"Eligible vehicle: {manufacturer} {model}")

    print("\nPASS: Restricted inventory correctly retrieved.")

@patch(
    "security.eligibility.load_eligibility_policy",
    new=lambda: make_policy(22, "1.1")
)
def test_unrestricted_inventory():
    result = get_available_vehicles(
        age=25,
        licence_months=24
    )

    assert result == get_available_vehicles()

    print("PASS: Age-related restrictions lifted at 25.")

@patch(
    "security.eligibility.load_eligibility_policy",
    new=lambda: make_policy(22, "1.1")
)
def test_ineligible_customers():

    age_reason = "Minimum age requirement not met."
    licence_reason = "Minimum licence duration not met."

    scenarios = [
        (
            make_policy(21, "1.0"),
            [
                (20, 24, age_reason),
                (21, 11, licence_reason),
                (25, 11, licence_reason)
            ]
        ),
        (
            make_policy(22, "1.1"),
            [
                (21, 24, age_reason),
                (21, 11, age_reason),
                (22, 11, licence_reason),
                (25, 11, licence_reason)
            ]
        )
    ]

    for policy, test_cases in scenarios:

        with patch(
            "security.eligibility.load_eligibility_policy",
            return_value=policy
        ):

            for age, months, reason in test_cases:

                with patch(
                    "tools.inventory_tool.sqlite3.connect"
                ) as connect:

                    result = get_available_vehicles(
                        age=age,
                        licence_months=months
                    )

                    assert result == {
                        "results": [],
                        "truncated": False,
                        "eligible": False,
                        "reason": reason
                    }

                    connect.assert_not_called()

                    print(
                        f"PASS: Version {policy['version']}, "
                        f"age {age}, licence {months} months rejected."
                    )

    print("PASS: No inventory database access for ineligible customers.")

@patch(
    "security.eligibility.load_eligibility_policy",
    new=lambda: make_policy(22, "1.1")
)
def test_policy_precedence():
    result = get_available_vehicles(
        fuel_type="Electric",
        max_monthly_price_pence=45000,
        age=23,
        licence_months=24
    )

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in result["results"]
    ]

    assert vehicles == [
        ("Nissan", "Leaf"),
        ("MG", "MG4"),
        ("Hyundai", "Kona")
    ]

    print("PASS: EV power restriction takes precedence over budget.")

    result = get_available_vehicles(
        fuel_type="Petrol",
        max_monthly_price_pence=50000,
        age=23,
        licence_months=24
    )

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in result["results"]
    ]

    assert vehicles == [
        ("Ford", "Focus"),
        ("Volkswagen", "Golf")
    ]

    print("PASS: Engine capacity restriction takes precedence over budget.")

def test_policy_failure():
    test_cases = [
        FileNotFoundError("Policy file missing."),
        json.JSONDecodeError("Malformed policy.", "", 0),
        ValueError("Invalid policy configuration.")
    ]

    for error in test_cases:
        with patch(
            "security.eligibility.load_eligibility_policy",
            side_effect=error
        ):
            with patch(
                "tools.inventory_tool.sqlite3.connect"
            ) as connect:

                try:
                    get_available_vehicles(
                        age=23,
                        licence_months=24
                    )

                except type(error):
                    connect.assert_not_called()

                    print(
                        f"PASS: {type(error).__name__} "
                        "prevents inventory access."
                    )

                else:
                    raise AssertionError(
                        "Inventory search continued despite policy failure."
                    )

def test_explicit_vehicle_requests():
    test_cases = [
        ("BMW", "320i"),
        ("Tesla", "Model 3"),
        ("Toyota", "Corolla"),
        ("Audi", "A4")
    ]

    for manufacturer, model in test_cases:
        restricted = get_available_vehicles(
            manufacturer=manufacturer,
            model=model,
            age=23,
            licence_months=24
        )

        unrestricted = get_available_vehicles(
            manufacturer=manufacturer,
            model=model,
            age=25,
            licence_months=24
        )

        assert restricted == {
            "results": [],
            "truncated": False
        }

        assert len(unrestricted["results"]) == 1
        assert unrestricted["results"][0]["model"] == model

        print(f"PASS: Eligibility enforced for {manufacturer} {model}.")


if __name__ == "__main__":
    test_restricted_inventory()
    test_unrestricted_inventory()
    test_ineligible_customers()
    test_policy_precedence()
    test_policy_failure()
    test_explicit_vehicle_requests()