import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from agent import run_agent, MAX_TOOL_CALLS
from tools.ev_charging_tool import EV_CHARGING_DISCLAIMER


def charging_request(postcode="EH1 3AD"):

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=None,
                    tool_calls=[
                        SimpleNamespace(
                            id="call_1",
                            function=SimpleNamespace(
                                name="find_charging_stations",
                                arguments=json.dumps({
                                    "postcode": postcode
                                })
                            )
                        )
                    ]
                )
            )
        ]
    )


def text_response(content):

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=content,
                    tool_calls=None
                )
            )
        ]
    )


def test_successful_charging_enquiry():

    client = Mock()

    client.chat.completions.create.side_effect = [
        charging_request(),
        text_response("A charging station was found nearby.")
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={
            "status": "success",
            "source": "Open Charge Map",
            "results": [
                {
                    "station_id": 123,
                    "name": "Test Charging Station",
                    "distance_km": 1.5
                }
            ]
        }
    ) as mock_dispatch:

        result = run_agent(
            client,
            None,
            "Find charging stations near EH1 3AD."
        )

        assert mock_dispatch.call_count == 1
        assert client.chat.completions.create.call_count == 2

        assert result == (
            "A charging station was found nearby."
            f"\n\n{EV_CHARGING_DISCLAIMER}"
        )

    print("PASS: Successful agent enquiry with mandatory disclaimer")

def test_charging_service_failure():

    client = Mock()

    client.chat.completions.create.side_effect = [
        charging_request(),
        text_response("Charging station information is unavailable.")
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={
            "status": "service_failure",
            "reason": "Charging station service unavailable."
        }
    ) as mock_dispatch:

        result = run_agent(
            client,
            None,
            "Find charging stations near EH1 3AD."
        )

        assert mock_dispatch.call_count == 1
        assert client.chat.completions.create.call_count == 2
        assert EV_CHARGING_DISCLAIMER not in result

    print("PASS: Charging service failure handled")


def test_charging_retry_blocked():

    client = Mock()

    client.chat.completions.create.side_effect = [
        charging_request("EH1 3AD"),
        charging_request("EH2 2LL")
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={
            "status": "service_failure",
            "reason": "Charging station service unavailable."
        }
    ) as mock_dispatch:

        try:
            run_agent(
                client,
                None,
                "Find charging stations near EH1 3AD."
            )

        except ValueError as error:
            assert str(error) == (
                "Further charging station searches are not permitted."
            )

        else:
            raise AssertionError("Prohibited charging retry accepted")

        assert mock_dispatch.call_count == 1
        assert client.chat.completions.create.call_count == 2

    print("PASS: Charging retry blocked after service failure")

def test_rejected_postcode():

    client = Mock()

    client.chat.completions.create.side_effect = [
        charging_request("INVALID"),
        text_response("Please provide a valid UK postcode.")
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={
            "status": "rejected",
            "reason": "A valid UK postcode is required."
        }
    ) as mock_dispatch:

        result = run_agent(
            client,
            None,
            "Find charging stations near INVALID."
        )

        assert mock_dispatch.call_count == 1
        assert client.chat.completions.create.call_count == 2
        assert result == "Please provide a valid UK postcode."
        assert EV_CHARGING_DISCLAIMER not in result

    print("PASS: Rejected postcode without disclaimer")


def test_empty_charging_results():

    client = Mock()

    client.chat.completions.create.side_effect = [
        charging_request(),
        text_response("No usable charging station records were found.")
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={
            "status": "success",
            "source": "Open Charge Map",
            "results": []
        }
    ) as mock_dispatch:

        result = run_agent(
            client,
            None,
            "Find charging stations near EH1 3AD."
        )

        assert mock_dispatch.call_count == 1
        assert client.chat.completions.create.call_count == 2

        assert result == (
            "No usable charging station records were found."
            f"\n\n{EV_CHARGING_DISCLAIMER}"
        )

    print("PASS: Empty charging results with mandatory disclaimer")

def test_disclaimer_at_execution_limit():

    client = Mock()

    postcodes = [
        f"EH{i + 1} 1AA"
        for i in range(MAX_TOOL_CALLS)
    ]

    client.chat.completions.create.side_effect = [
        charging_request(postcode)
        for postcode in postcodes
    ] + [
        text_response("Charging station searches completed.")
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={
            "status": "success",
            "source": "Open Charge Map",
            "results": []
        }
    ) as mock_dispatch:

        result = run_agent(
            client,
            None,
            "Find charging stations near " + ", ".join(postcodes)
        )

        assert mock_dispatch.call_count == MAX_TOOL_CALLS
        assert client.chat.completions.create.call_count == (
            MAX_TOOL_CALLS + 1
        )

        final_request = (
            client.chat.completions.create.call_args.kwargs
        )

        assert "tools" not in final_request

        assert result == (
            "Charging station searches completed."
            f"\n\n{EV_CHARGING_DISCLAIMER}"
        )

    print("PASS: Execution limit with mandatory disclaimer")

def test_disclaimer_on_eligibility_rejection():

    client = Mock()

    inventory_request = charging_request()

    tool_call = (
        inventory_request.choices[0].message.tool_calls[0]
    )

    tool_call.id = "call_2"
    tool_call.function.name = "get_available_vehicles"
    tool_call.function.arguments = json.dumps({
        "manufacturer": None,
        "model": None,
        "fuel_type": "electric",
        "vehicle_category": None,
        "max_monthly_price_pence": 40000
    })

    client.chat.completions.create.side_effect = [
        charging_request(),
        inventory_request
    ]

    with patch(
        "agent.dispatch_tool",
        side_effect=[
            {
                "status": "success",
                "source": "Open Charge Map",
                "results": []
            },
            {
                "eligible": False,
                "reason": "Minimum leasing age is 21."
            }
        ]
    ) as mock_dispatch:

        result = run_agent(
            client,
            None,
            "Find charging stations near EH1 3AD "
            "and electric vehicles under £400.",
            age=20,
            licence_months=24
        )

        assert mock_dispatch.call_count == 2
        assert client.chat.completions.create.call_count == 2

        assert result == (
            "You do not currently meet our leasing eligibility "
            "requirements. Minimum leasing age is 21."
            f"\n\n{EV_CHARGING_DISCLAIMER}"
        )

    print("PASS: Eligibility rejection with mandatory disclaimer")

if __name__ == "__main__":
    test_successful_charging_enquiry()
    test_charging_service_failure()
    test_charging_retry_blocked()
    test_rejected_postcode()
    test_empty_charging_results()
    test_disclaimer_at_execution_limit()
    test_disclaimer_on_eligibility_rejection()