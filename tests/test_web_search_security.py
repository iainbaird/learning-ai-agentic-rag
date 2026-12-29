from unittest.mock import patch

from tools.web_search_tool import search_web


def test_sensitive_data_blocked():

    queries = [
        "Kia EV6 customer@example.com",
        "Kia EV6 07700 900123",
        "Kia EV6 EH12 5AB"
    ]

    for query in queries:

        with patch("tools.web_search_tool.DDGS") as mock_client:

            try:
                search_web(query)

            except ValueError:
                mock_client.assert_not_called()
                print("PASS: Sensitive query blocked before external access.")

            else:
                raise AssertionError("Expected query rejection.")


def test_valid_external_request():

    with patch("tools.web_search_tool.DDGS") as mock_client:

        search_client = mock_client.return_value.__enter__.return_value
        search_client.text.return_value = []

        result = search_web("  Kia EV6 driving range  ")

        mock_client.assert_called_once_with(timeout=10)

        search_client.text.assert_called_once_with(
            "Kia EV6 driving range",
            region="uk-en",
            max_results=5,
            backend="duckduckgo"
        )

        assert result == {"results": []}

        print("PASS: Valid query transmitted with approved parameters.")


if __name__ == "__main__":

    test_sensitive_data_blocked()
    test_valid_external_request()

    print("\nAll web search security tests passed.")
