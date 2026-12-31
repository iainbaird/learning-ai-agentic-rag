import os
from unittest.mock import patch, Mock

import requests

from tools.ev_charging_tool import retrieve_charging_stations

location = {
    "latitude": 55.954829,
    "longitude": -3.188432
}

station_data = [
    {
        "ID": 195263,
        "AddressInfo": {
            "Title": "St James Quarter-Level B1",
            "Postcode": "EH1 3AD"
        }
    }
]

passed = 0

with (
    patch.dict(os.environ, {"OCM_API_KEY": "test-api-key"}),
    patch("tools.ev_charging_tool.resolve_postcode") as mock_resolve,
    patch("tools.ev_charging_tool.requests.get") as mock_get
):

    mock_resolve.return_value = location

    response = Mock()
    response.status_code = 200
    response.json.return_value = station_data
    mock_get.return_value = response

    result = retrieve_charging_stations("EH1 3AD")

    assert result == station_data
    print("PASS: Valid station response")
    passed += 1

    mock_resolve.assert_called_once_with("EH1 3AD")
    print("PASS: Postcode resolution invoked")
    passed += 1

    mock_get.assert_called_once_with(
        "https://api.openchargemap.io/v3/poi/",
        headers={"X-API-Key": "test-api-key"},
        params={
            "output": "json",
            "countrycode": "GB",
            "latitude": 55.954829,
            "longitude": -3.188432,
            "distance": 5,
            "distanceunit": "KM",
            "maxresults": 5,
            "compact": True,
            "verbose": False
        },
        timeout=10,
        allow_redirects=False
    )

    print("PASS: Controlled API request")
    passed += 1

    response.json.return_value = []

    assert retrieve_charging_stations("EH1 3AD") == []
    print("PASS: Empty station response")
    passed += 1

    for data in (None, {}, "invalid response", 123, True):

        response.json.return_value = data

        try:
            retrieve_charging_stations("EH1 3AD")
        except ValueError:
            print(f"PASS: Rejected response {data!r}")
            passed += 1
        else:
            raise AssertionError("Invalid response accepted")

    response.json.return_value = station_data

    for status in (301, 302, 400, 401, 403, 429, 500, 503):

        response.status_code = status

        try:
            retrieve_charging_stations("EH1 3AD")
        except RuntimeError as error:
            assert str(error) == "Charging station request unsuccessful"
            print(f"PASS: Rejected HTTP status {status}")
            passed += 1
        else:
            raise AssertionError(f"HTTP status {status} accepted")

    response.status_code = 200

    for exception in (
        requests.exceptions.ConnectionError,
        requests.exceptions.Timeout,
        requests.exceptions.SSLError,
        requests.exceptions.RequestException
    ):

        mock_get.side_effect = exception("Provider diagnostic")

        try:
            retrieve_charging_stations("EH1 3AD")
        except RuntimeError as error:
            assert str(error) == "Charging station service unavailable"
            print(f"PASS: Handled {exception.__name__}")
            passed += 1
        else:
            raise AssertionError("Network failure not handled")

    mock_get.side_effect = None

    response.json.side_effect = ValueError("Invalid JSON")

    try:
        retrieve_charging_stations("EH1 3AD")
    except RuntimeError as error:
        assert str(error) == "Invalid charging station API JSON response"
        print("PASS: Handled malformed JSON")
        passed += 1
    else:
        raise AssertionError("Malformed JSON accepted")

    response.json.side_effect = None

    mock_get.reset_mock()
    mock_resolve.reset_mock()

    with patch.dict(os.environ, {"OCM_API_KEY": ""}):

        try:
            retrieve_charging_stations("EH1 3AD")
        except RuntimeError as error:
            assert str(error) == "Charging station API key missing"
            mock_get.assert_not_called()
            mock_resolve.assert_not_called()
            print("PASS: Missing credentials prevented external requests")
            passed += 1
        else:
            raise AssertionError("Missing credentials accepted")

    mock_get.reset_mock()

    mock_resolve.side_effect = ValueError("Invalid postcode")

    try:
        retrieve_charging_stations("invalid postcode")
    except ValueError:
        mock_get.assert_not_called()
        print("PASS: Postcode failure prevented OCM request")
        passed += 1
    else:
        raise AssertionError("Postcode failure ignored")

print(f"\nAll {passed} charging station retrieval tests passed.")