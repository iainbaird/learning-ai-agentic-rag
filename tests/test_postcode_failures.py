from copy import deepcopy
from unittest.mock import patch, Mock

import requests

from tools.ev_charging_tool import resolve_postcode

valid_response = {
    "status": 200,
    "result": {
        "postcode": "EH1 3AD",
        "country": "Scotland",
        "latitude": 55.954829,
        "longitude": -3.188432
    }
}

passed = 0

with patch("tools.ev_charging_tool.requests.get") as mock_get:

    network_failures = [
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.SSLError,
        requests.exceptions.RequestException
    ]

    for exception in network_failures:

        mock_get.side_effect = exception("Provider diagnostic")

        try:
            resolve_postcode("EH1 3AD")
        except RuntimeError as error:
            assert str(error) == "Postcode lookup service unavailable"
            print(f"PASS: Handled {exception.__name__}")
            passed += 1
        else:
            raise AssertionError("Network failure not handled")

    mock_get.side_effect = None

    response = Mock()
    response.status_code = 200
    mock_get.return_value = response

    response.json.side_effect = ValueError("Invalid JSON")

    try:
        resolve_postcode("EH1 3AD")
    except RuntimeError as error:
        assert str(error) == "Invalid postcode API JSON response"
        print("PASS: Handled malformed JSON")
        passed += 1
    else:
        raise AssertionError("Malformed JSON not handled")

    response.json.side_effect = None

    invalid_fields = [
        ("country", []),
        ("country", {}),
        ("country", 123),
        ("country", True),
        ("latitude", 10 ** 400),
        ("latitude", -(10 ** 400)),
        ("longitude", 10 ** 400),
        ("longitude", -(10 ** 400)),
        ("latitude", []),
        ("longitude", {})
    ]

    for field, value in invalid_fields:

        data = deepcopy(valid_response)
        data["result"][field] = value
        response.json.return_value = data

        try:
            resolve_postcode("EH1 3AD")
        except ValueError:
            print(f"PASS: Rejected {field}={repr(value)[:50]}")
            passed += 1
        else:
            raise AssertionError(
                f"Unexpected acceptance of {field}"
            )

    response.json.return_value = valid_response

    result = resolve_postcode("EH1 3AD")

    assert result == {
        "latitude": 55.954829,
        "longitude": -3.188432
    }

    print("PASS: Valid response remains supported")
    passed += 1

print(f"\nAll {passed} postcode failure tests passed.")