from unittest.mock import patch

from tavily.errors import (
    BadRequestError,
    ForbiddenError,
    InvalidAPIKeyError,
    MissingAPIKeyError,
    UsageLimitExceededError,
    TimeoutError as TavilyTimeoutError
)

from requests.exceptions import ConnectionError, HTTPError
from tools.web_search_tool import search_web


def test_no_results():

    with patch("tools.web_search_tool.TavilyClient") as mock_client:

        client = mock_client.return_value
        client.search.return_value = {"results": []}

        result = search_web("Kia EV6 driving range")

        assert result["status"] == "retryable_failure"

        print("PASS: No-results failure permits reformulation.")


def test_service_failures():

    failures = [
        BadRequestError("Invalid request."),
        ForbiddenError("Access forbidden."),
        InvalidAPIKeyError("Invalid API key."),
        MissingAPIKeyError(),
        UsageLimitExceededError("Usage limit exceeded."),
        TavilyTimeoutError(10),
        ConnectionError("Connection failed."),
        HTTPError("Request failed: https://example.com/?q=confidential")
    ]

    for failure in failures:

        with patch("tools.web_search_tool.TavilyClient") as mock_client:

            client = mock_client.return_value
            client.search.side_effect = failure

            result = search_web("Kia EV6 driving range")

            assert result == {
                "status": "service_failure",
                "reason": "External search is currently unavailable."
            }

            print(
                f"PASS: {type(failure).__name__} handled "
                "without exposing exception details."
            )


def test_invalid_output():

    with patch("tools.web_search_tool.TavilyClient") as mock_client:

        client = mock_client.return_value
        client.search.return_value = {"unexpected": "response"}

        try:
            search_web("Kia EV6 driving range")

        except ValueError as error:

            assert str(error) == "Invalid Tavily results structure."

            print("PASS: Output validation failure propagated.")

        else:
            raise AssertionError("Expected output validation failure.")


if __name__ == "__main__":

    with patch(
        "tools.web_search_tool.os.getenv",
        return_value="test-api-key"
    ):

        test_no_results()
        test_service_failures()
        test_invalid_output()

    print("\nAll web search failure handling tests passed.")