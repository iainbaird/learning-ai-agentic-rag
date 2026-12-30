from unittest.mock import patch

from tools.web_search_tool import search_web


def test_sensitive_data_blocked():

    queries = [
        "Kia EV6 customer@example.com",
        "Kia EV6 07700 900123",
        "Kia EV6 EH12 5AB"
    ]

    for query in queries:

        with patch("tools.web_search_tool.TavilyClient") as mock_client:

            try:
                search_web(query)

            except ValueError:
                mock_client.assert_not_called()
                print("PASS: Sensitive query blocked before external access.")

            else:
                raise AssertionError("Expected query rejection.")


def test_valid_external_request():

    with patch("tools.web_search_tool.TavilyClient") as mock_client, \
         patch("tools.web_search_tool.os.getenv", return_value="test-api-key"):

        search_client = mock_client.return_value
        search_client.search.return_value = {"results": []}

        result = search_web("  Kia EV6 driving range  ")

        mock_client.assert_called_once_with(api_key="test-api-key")

        search_client.search.assert_called_once_with(
            query="Kia EV6 driving range",
            search_depth="basic",
            max_results=5,
            include_answer=False,
            include_raw_content=False,
            timeout=10
        )

        assert result == {
            "status": "retryable_failure",
            "reason": "No usable search results. Reformulate the query before retrying."
        }

        print("PASS: Valid query transmitted with approved parameters.")


if __name__ == "__main__":

    test_sensitive_data_blocked()
    test_valid_external_request()

    print("\nAll web search security tests passed.")