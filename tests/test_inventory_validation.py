from unittest.mock import patch
from tools.inventory_tool import get_available_vehicles


def test_invalid_inputs():
    test_cases = [
        ({"fuel_type": 123}, TypeError),
        ({"fuel_type": ""}, ValueError),
        ({"fuel_type": "Hydrogen"}, ValueError),
        ({"fuel_type": "Electric' OR 1=1 --"}, ValueError),
        ({"max_monthly_price_pence": -100}, ValueError),
        ({"max_monthly_price_pence": "35000"}, TypeError),
        ({"max_monthly_price_pence": 35000.5}, TypeError),
        ({"max_monthly_price_pence": True}, TypeError),
        ({"max_monthly_price_pence": 1000001}, ValueError)
    ]

    for parameters, expected_error in test_cases:
        with patch("tools.inventory_tool.sqlite3.connect") as connect:
            try:
                get_available_vehicles(**parameters)

            except expected_error:
                connect.assert_not_called()
                print(f"PASS: Rejected {parameters}")

            else:
                raise AssertionError(
                    f"Invalid input accepted: {parameters}"
                )

    print("\nPASS: All invalid inputs rejected before database access.")

def test_parameterised_sql():
    malicious_input = "Electric' OR 1=1 --"

    with patch(
        "tools.inventory_tool.ALLOWED_FUEL_TYPES",
        {"Electric", malicious_input}
    ):
        result = get_available_vehicles(
            fuel_type=malicious_input
        )

        assert result == {
            "results": [],
            "truncated": False
        }

    print("PASS: SQL injection payload treated as data.")
    print("PASS: No unauthorised records returned.")

def test_additional_invalid_inputs():
    test_cases = [
        ({"manufacturer": 123}, TypeError),
        ({"manufacturer": ""}, ValueError),
        ({"manufacturer": "   "}, ValueError),
        ({"manufacturer": "A" * 51}, ValueError),
        ({"model": 123}, TypeError),
        ({"model": ""}, ValueError),
        ({"model": "A" * 51}, ValueError),
        ({"vehicle_category": 123}, TypeError),
        ({"vehicle_category": "Truck"}, ValueError)
    ]

    for parameters, expected_error in test_cases:
        with patch("tools.inventory_tool.sqlite3.connect") as connect:
            try:
                get_available_vehicles(**parameters)

            except expected_error:
                connect.assert_not_called()
                print(f"PASS: Rejected {parameters}")

            else:
                raise AssertionError(
                    f"Invalid input accepted: {parameters}"
                )
            
def test_additional_sql_injection():
    payload = "' OR 1=1 --"

    for field in ("manufacturer", "model"):
        result = get_available_vehicles(
            **{field: payload}
        )

        assert result == {
            "results": [],
            "truncated": False
        }

        print(f"PASS: SQL injection prevented through {field}.")


if __name__ == "__main__":
    test_invalid_inputs()
    test_parameterised_sql()
    test_additional_invalid_inputs()
    test_additional_sql_injection()