import json
from unittest.mock import patch

from tools.tool_dispatcher import dispatch_tool


def test_valid_request():

    expected = {
        "status": "retryable_failure",
        "reason": "No usable search results. Reformulate the query before retrying."
    }

    with patch(
        "tools.tool_dispatcher.search_web",
        return_value=expected
    ) as mock_search:

        result = dispatch_tool(
            None,
            "search_web",
            json.dumps({"query": "Kia EV6 driving range"})
        )

        assert result == expected

        mock_search.assert_called_once_with(
            "Kia EV6 driving range"
        )

        print("PASS: Valid search request dispatched.")


def test_sensitive_queries():

    queries = [
        "Kia EV6 customer@example.com",
        "Kia EV6 07700 900123",
        "Kia EV6 EH12 5AB"
    ]

    for query in queries:

        with patch("tools.web_search_tool.TavilyClient") as mock_client:

            result = dispatch_tool(
                None,
                "search_web",
                json.dumps({"query": query})
            )

            assert result["status"] == "rejected"
            assert query not in json.dumps(result)

            mock_client.assert_not_called()

            print("PASS: Sensitive query rejected safely.")


def test_unauthorised_parameters():

    cases = [
        {},
        {"query": "Kia EV6", "max_results": 100},
        {"query": "Kia EV6", "search_depth": "advanced"},
        {"query": "Kia EV6", "timeout": 60},
        {"query": "Kia EV6", "include_raw_content": True},
        {"query": "Kia EV6", "include_answer": True}
    ]

    for parameters in cases:

        with patch(
            "tools.tool_dispatcher.search_web"
        ) as mock_search:

            try:
                dispatch_tool(
                    None,
                    "search_web",
                    json.dumps(parameters)
                )

            except ValueError:
                mock_search.assert_not_called()
                print("PASS: Invalid tool arguments rejected.")

            else:
                raise AssertionError("Expected rejection.")


def test_unrelated_error():

    with patch(
        "tools.tool_dispatcher.search_web",
        side_effect=ValueError("Invalid search response structure.")
    ):

        try:
            dispatch_tool(
                None,
                "search_web",
                json.dumps({"query": "Kia EV6"})
            )

        except ValueError as error:
            assert str(error) == "Invalid search response structure."
            print("PASS: Unrelated application error propagated.")

        else:
            raise AssertionError("Expected application error.")


if __name__ == "__main__":

    test_valid_request()
    test_sensitive_queries()
    test_unauthorised_parameters()
    test_unrelated_error()

    print("\nAll web search dispatcher tests passed.")
