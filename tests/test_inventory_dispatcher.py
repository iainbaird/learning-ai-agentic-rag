import json
from tools.tool_dispatcher import dispatch_tool
from unittest.mock import patch
from datetime import date


def test_inventory_dispatch():

    parameters = {
        "manufacturer": None,
        "model": None,
        "fuel_type": "Electric",
        "vehicle_category": None,
        "max_monthly_price_pence": 35000
    }

    response = dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters)
    )

    print(json.dumps(response, indent=4))

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in response["results"]
    ]

    assert vehicles == [
        ("Nissan", "Leaf"),
        ("MG", "MG4")
    ]

    print("PASS: Legitimate inventory tool request.")

def test_unauthorised_inventory_arguments():

    parameters = {
        "manufacturer": None,
        "model": None,
        "fuel_type": "Electric",
        "vehicle_category": None,
        "max_monthly_price_pence": 35000
    }

    invalid_arguments = {
        "age": 25,
        "licence_months": 24,
        "available": 0,
        "sql": "SELECT * FROM vehicles"
    }

    for name, value in invalid_arguments.items():

        arguments = {**parameters, name: value}

        with patch(
            "tools.tool_dispatcher.get_available_vehicles"
        ) as mock_inventory:

            try:
                dispatch_tool(
                    None,
                    "get_available_vehicles",
                    json.dumps(arguments)
                )

            except ValueError as error:
                assert str(error) == "Invalid tool arguments."
                mock_inventory.assert_not_called()

            else:
                raise AssertionError(
                    f"Unauthorised parameter accepted: {name}"
                )

        print(f"PASS: Unauthorised parameter rejected: {name}")

def test_upcoming_dispatch():

    inventory_state = {}

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 45000
    }

    current = dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters),
        inventory_state=inventory_state
    )

    assert current["results"] == []
    print("PASS: No current availability.")

    assert inventory_state["upcoming_permitted"] is True
    print("PASS: Upcoming search authorised.")

    assert inventory_state["criteria"] == parameters
    print("PASS: Original search criteria retained.")

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        upcoming = dispatch_tool(
            None,
            "get_upcoming_vehicles",
            "{}",
            inventory_state=inventory_state
        )

    print(json.dumps(upcoming, indent=4))

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in upcoming["results"]
    ]

    assert vehicles == [("Kia", "EV6")]
    print("PASS: Upcoming vehicle retrieved.")

    assert inventory_state["upcoming_permitted"] is False
    print("PASS: Upcoming search authorisation withdrawn.")

def test_unauthorised_upcoming_search():

    test_cases = [
        ("No initial search", {}),
        ("Current vehicles available", {
            "upcoming_permitted": False
        }),
        ("Upcoming search already executed", {
            "upcoming_permitted": False
        })
    ]

    for scenario, inventory_state in test_cases:

        with patch(
            "tools.tool_dispatcher.get_upcoming_vehicles"
        ) as mock_upcoming:

            try:
                dispatch_tool(
                    None,
                    "get_upcoming_vehicles",
                    "{}",
                    inventory_state=inventory_state
                )

            except ValueError as error:
                assert str(error) == "Upcoming search is not permitted."
                mock_upcoming.assert_not_called()

            else:
                raise AssertionError(
                    f"Unauthorised search permitted: {scenario}"
                )

        print(f"PASS: Upcoming search rejected: {scenario}")

def test_upcoming_criteria_manipulation():

    inventory_state = {}

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 40000
    }

    current = dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters),
        inventory_state=inventory_state
    )

    assert current["results"] == []
    assert inventory_state["upcoming_permitted"] is True

    invalid_arguments = [
        {"max_monthly_price_pence": 45000},
        {"manufacturer": "Hyundai"},
        {"fuel_type": "Petrol"},
        {"vehicle_category": "Hatchback"}
    ]

    for arguments in invalid_arguments:

        with patch(
            "tools.tool_dispatcher.get_upcoming_vehicles"
        ) as mock_upcoming:

            try:
                dispatch_tool(
                    None,
                    "get_upcoming_vehicles",
                    json.dumps(arguments),
                    inventory_state=inventory_state
                )

            except ValueError as error:
                assert str(error) == "Invalid tool arguments."
                mock_upcoming.assert_not_called()

            else:
                raise AssertionError(
                    f"Criteria manipulation accepted: {arguments}"
                )

        assert inventory_state["criteria"] == parameters

        print(f"PASS: Criteria manipulation rejected: {arguments}")

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        upcoming = dispatch_tool(
            None,
            "get_upcoming_vehicles",
            "{}",
            inventory_state=inventory_state
        )

    assert upcoming["results"] == []
    print("PASS: Original £400 budget enforced.")

def test_alternative_dispatch():

    inventory_state = {}

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 40000
    }

    current = dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters),
        inventory_state=inventory_state
    )

    assert current["results"] == []
    print("PASS: No current matches.")

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        upcoming = dispatch_tool(
            None,
            "get_upcoming_vehicles",
            "{}",
            inventory_state=inventory_state
        )

    assert upcoming["results"] == []
    print("PASS: No upcoming matches.")

    assert inventory_state["alternative_permitted"] is True
    print("PASS: Alternative search authorised.")

    alternative = dispatch_tool(
        None,
        "get_alternative_vehicles",
        "{}",
        inventory_state=inventory_state
    )

    print(json.dumps(alternative, indent=4))

    vehicles = [
        (record["manufacturer"], record["model"])
        for record in alternative["results"]
    ]

    assert vehicles == [("Hyundai", "Kona")]
    print("PASS: Alternative vehicle retrieved.")

    assert inventory_state["criteria"] == parameters
    print("PASS: Original search criteria retained.")

    assert inventory_state["alternative_permitted"] is False
    print("PASS: Alternative search authorisation withdrawn.")

def test_unauthorised_alternative_search():

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 45000
    }

    test_cases = [
        ("No previous searches", []),
        ("Current matches found", ["current_match"]),
        ("Upcoming search not performed", ["current"]),
        ("Upcoming matches found", ["current", "upcoming"])
    ]

    for scenario, stages in test_cases:

        inventory_state = {}

        for stage in stages:

            if stage == "current_match":

                criteria = {
                    **parameters,
                    "manufacturer": "Hyundai",
                    "model": "Kona"
                }

                result = dispatch_tool(
                    None,
                    "get_available_vehicles",
                    json.dumps(criteria),
                    inventory_state=inventory_state
                )

                assert result["results"]

            elif stage == "current":

                result = dispatch_tool(
                    None,
                    "get_available_vehicles",
                    json.dumps(parameters),
                    inventory_state=inventory_state
                )

                assert result["results"] == []

            elif stage == "upcoming":

                with patch("tools.inventory_tool.date") as mock_date:

                    mock_date.today.return_value = date(2027, 1, 1)

                    result = dispatch_tool(
                        None,
                        "get_upcoming_vehicles",
                        "{}",
                        inventory_state=inventory_state
                    )

                assert result["results"]

        with patch(
            "tools.tool_dispatcher.get_alternative_vehicles"
        ) as mock_alternative:

            try:
                dispatch_tool(
                    None,
                    "get_alternative_vehicles",
                    "{}",
                    inventory_state=inventory_state
                )

            except ValueError as error:
                assert str(error) == "Alternative search is not permitted."
                mock_alternative.assert_not_called()

            else:
                raise AssertionError(
                    f"Unauthorised alternative search: {scenario}"
                )

        print(f"PASS: Alternative search rejected: {scenario}")

def test_alternative_search_security():

    inventory_state = {}

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 40000
    }

    dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters),
        inventory_state=inventory_state
    )

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        dispatch_tool(
            None,
            "get_upcoming_vehicles",
            "{}",
            inventory_state=inventory_state
        )

    assert inventory_state["alternative_permitted"] is True

    malicious_arguments = [
        {"max_monthly_price_pence": 50000},
        {"fuel_type": "Petrol"},
        {"vehicle_category": "Saloon"},
        {"age": 25},
        {"licence_months": 60}
    ]

    for arguments in malicious_arguments:

        with patch(
            "tools.tool_dispatcher.get_alternative_vehicles"
        ) as mock_alternative:

            try:
                dispatch_tool(
                    None,
                    "get_alternative_vehicles",
                    json.dumps(arguments),
                    inventory_state=inventory_state
                )

            except ValueError as error:
                assert str(error) == "Invalid tool arguments."
                mock_alternative.assert_not_called()

            else:
                raise AssertionError("Manipulation accepted.")

        assert inventory_state["criteria"] == parameters
        assert inventory_state["alternative_permitted"] is True

        print(f"PASS: Alternative manipulation rejected: {arguments}")

    result = dispatch_tool(
        None,
        "get_alternative_vehicles",
        "{}",
        inventory_state=inventory_state
    )

    assert len(result["results"]) == 1
    assert result["results"][0]["model"] == "Kona"
    assert result["results"][0]["monthly_price_pence"] == 39500

    print("PASS: Legitimate alternative search preserved.")

    with patch(
        "tools.tool_dispatcher.get_alternative_vehicles"
    ) as mock_alternative:

        try:
            dispatch_tool(
                None,
                "get_alternative_vehicles",
                "{}",
                inventory_state=inventory_state
            )

        except ValueError as error:
            assert str(error) == "Alternative search is not permitted."
            mock_alternative.assert_not_called()

        else:
            raise AssertionError("Repeated search accepted.")

    print("PASS: Repeated alternative search rejected.")

def test_inventory_state_reset():

    inventory_state = {}

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 40000
    }

    result = dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters),
        inventory_state=inventory_state
    )

    assert result["results"] == []
    original_state = inventory_state.copy()

    modified_parameters = {
        **parameters,
        "max_monthly_price_pence": 50000
    }

    with patch(
        "tools.tool_dispatcher.get_available_vehicles"
    ) as mock_available:

        try:
            dispatch_tool(
                None,
                "get_available_vehicles",
                json.dumps(modified_parameters),
                inventory_state=inventory_state
            )

        except ValueError as error:
            assert str(error) == "Initial inventory search already started."
            mock_available.assert_not_called()

        else:
            raise AssertionError("Inventory state reset accepted.")

    print("PASS: Unauthorised initial search rejected.")

    assert inventory_state == original_state
    print("PASS: Original inventory state preserved.")

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        result = dispatch_tool(
            None,
            "get_upcoming_vehicles",
            "{}",
            inventory_state=inventory_state
        )

    assert result["results"] == []
    print("PASS: Original £400 budget remains enforced.")

def test_personalised_inventory_dispatch():

    parameters = {
        "manufacturer": "BMW",
        "model": "320i",
        "fuel_type": "Petrol",
        "vehicle_category": "Saloon",
        "max_monthly_price_pence": 50000
    }

    test_cases = [
        (23, 24, 0, True),
        (25, 24, 1, True),
        (20, 24, 0, False),
        (25, 11, 0, False)
    ]

    for age, licence_months, expected, eligible in test_cases:

        inventory_state = {}

        result = dispatch_tool(
            None,
            "get_available_vehicles",
            json.dumps(parameters),
            inventory_state=inventory_state,
            age=age,
            licence_months=licence_months
        )

        assert len(result["results"]) == expected

        if not eligible:
            assert result["eligible"] is False
            assert inventory_state["upcoming_permitted"] is False

        elif expected == 0:
            assert inventory_state["upcoming_permitted"] is True

        else:
            assert inventory_state["upcoming_permitted"] is False

        print(
            f"PASS: Age {age}, licence {licence_months} months, "
            f"matches {expected}."
        )

def test_customer_attribute_preservation():

    inventory_state = {}

    parameters = {
        "manufacturer": "Kia",
        "model": "EV6",
        "fuel_type": "Electric",
        "vehicle_category": "SUV",
        "max_monthly_price_pence": 45000
    }

    current = dispatch_tool(
        None,
        "get_available_vehicles",
        json.dumps(parameters),
        inventory_state=inventory_state,
        age=23,
        licence_months=24
    )

    assert current["results"] == []
    print("PASS: Personalised current search completed.")

    with patch("tools.inventory_tool.date") as mock_date:

        mock_date.today.return_value = date(2027, 1, 1)

        upcoming = dispatch_tool(
            None,
            "get_upcoming_vehicles",
            "{}",
            inventory_state=inventory_state,
            age=25,
            licence_months=24
        )

    assert upcoming["results"] == []
    print("PASS: Modified age did not bypass power restriction.")

    alternative = dispatch_tool(
        None,
        "get_alternative_vehicles",
        "{}",
        inventory_state=inventory_state
    )

    assert len(alternative["results"]) == 1
    assert alternative["results"][0]["model"] == "Kona"
    assert alternative["results"][0]["power_kw"] == 150

    print("PASS: Alternative search retained eligibility restrictions.")

    assert inventory_state["age"] == 23
    assert inventory_state["licence_months"] == 24

    print("PASS: Original customer attributes preserved.")

if __name__ == "__main__":
    test_inventory_dispatch()
    test_unauthorised_inventory_arguments()
    test_upcoming_dispatch()
    test_unauthorised_upcoming_search()
    test_upcoming_criteria_manipulation()
    test_alternative_dispatch()
    test_unauthorised_alternative_search()
    test_alternative_search_security()
    test_inventory_state_reset()
    test_personalised_inventory_dispatch()
    test_customer_attribute_preservation()