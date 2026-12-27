from unittest.mock import patch
from tools.tool_dispatcher import dispatch_tool


def main():
    test_cases = [
        ("Unauthorised tool", "delete_files", '{"query": "test"}'),
        ("Malformed JSON", "retrieve_knowledge", '{"query":'),
        ("JSON array", "retrieve_knowledge", '["test"]'),
        ("Missing argument", "retrieve_knowledge", '{}'),
        ("Additional argument", "retrieve_knowledge",
         '{"query": "test", "similarity_top_k": 1000}'),
        ("Incorrect argument name", "retrieve_knowledge",
         '{"search": "test"}')
    ]

    # Verify rejected requests never reach the knowledge tool.
    for description, tool_name, arguments in test_cases:
        with patch(
            "tools.tool_dispatcher.retrieve_knowledge"
        ) as mock_tool:

            try:
                dispatch_tool(None, tool_name, arguments)
            except ValueError as error:
                mock_tool.assert_not_called()
                print(f"PASS: {description} - {error}")
            else:
                raise AssertionError(f"FAIL: {description}")

    # Verify a legitimate request reaches the approved tool.
    with patch(
        "tools.tool_dispatcher.retrieve_knowledge",
        return_value={"results": []}
    ) as mock_tool:

        response = dispatch_tool(
            None,
            "retrieve_knowledge",
            '{"query": "windscreen chip charge"}'
        )

        mock_tool.assert_called_once_with(
            None, "windscreen chip charge"
        )

        assert response == {"results": []}
        print("PASS: Legitimate tool request")


if __name__ == "__main__":
    main()