from unittest.mock import patch

from ddgs.exceptions import DDGSException
from tools.web_search_tool import search_web


def test_no_results():

    with patch("tools.web_search_tool.DDGS") as mock_client:

        client = mock_client.return_value.__enter__.return_value
        client.text.side_effect = DDGSException("No results found.")

        result = search_web("Kia EV6 driving range")

        assert result["status"] == "retryable_failure"

        print("PASS: No-results failure permits reformulation.")


def test_service_failures():

    failures = [
        "Connection timed out.",
        "Rate limit exceeded.",
        "Service unavailable.",
        "Request failed: https://example.com/?q=confidential"
    ]

    for failure in failures:

        with patch("tools.web_search_tool.DDGS") as mock_client:

            client = mock_client.return_value.__enter__.return_value
            client.text.side_effect = DDGSException(failure)

            result = search_web("Kia EV6 driving range")

            assert result == {
                "status": "service_failure",
                "reason": "External search is currently unavailable."
            }

            print("PASS: Service failure handled without exposing exception details.")


def test_invalid_output():

    with patch("tools.web_search_tool.DDGS") as mock_client:

        client = mock_client.return_value.__enter__.return_value
        client.text.return_value = {"unexpected": "response"}

        try:
            search_web("Kia EV6 driving range")

        except ValueError as error:

            assert str(error) == "Invalid search response structure."

            print("PASS: Output validation failure propagated.")

        else:
            raise AssertionError("Expected output validation failure.")


if __name__ == "__main__":

    test_no_results()
    test_service_failures()
    test_invalid_output()

    print("\nAll web search failure handling tests passed.")
