from unittest.mock import Mock, patch
from agent import run_agent, MAX_TOOL_CALLS


def create_tool_response(query, call_id):
    tool_call = Mock()
    tool_call.id = call_id
    tool_call.function.name = "retrieve_knowledge"
    tool_call.function.arguments = f'{{"query": "{query}"}}'

    response = Mock()
    response.choices = [Mock()]
    response.choices[0].message.tool_calls = [tool_call]

    return response


def test_execution_limit():
    client = Mock()

    responses = [
        create_tool_response(f"Search {i}", f"call_{i}")
        for i in range(MAX_TOOL_CALLS)
    ]

    final_response = Mock()
    final_response.choices = [Mock()]
    final_response.choices[0].message.content = "Final response."
    final_response.choices[0].message.tool_calls = None

    client.chat.completions.create.side_effect = (
        responses + [final_response]
    )

    with patch(
        "agent.dispatch_tool",
        return_value={"results": []}
    ) as mock_dispatcher:

        result = run_agent(client, None, "Test execution limit")

        assert mock_dispatcher.call_count == MAX_TOOL_CALLS

        assert client.chat.completions.create.call_count == (
            MAX_TOOL_CALLS + 1
        )

        final_request = client.chat.completions.create.call_args.kwargs

        assert "tools" not in final_request
        assert result == "Final response."

        print("PASS: Maximum tool execution limit enforced.")

def test_duplicate_request():
    client = Mock()

    responses = [
        create_tool_response("Search A", "call_1"),
        create_tool_response("Search A", "call_2")
    ]

    final_response = Mock()
    final_response.choices = [Mock()]
    final_response.choices[0].message.content = "Final response."
    final_response.choices[0].message.tool_calls = None

    client.chat.completions.create.side_effect = (
        responses + [final_response]
    )

    with patch(
        "agent.dispatch_tool",
        return_value={"results": []}
    ) as mock_dispatcher:

        result = run_agent(client, None, "Test duplicate request")

        assert mock_dispatcher.call_count == 1
        assert client.chat.completions.create.call_count == 3

        final_request = client.chat.completions.create.call_args.kwargs

        assert "tools" not in final_request
        assert result == "Final response."

        print("PASS: Duplicate tool request prevented.")

def test_early_termination():
    client = Mock()

    tool_response = create_tool_response("Search A", "call_1")

    final_response = Mock()
    final_response.choices = [Mock()]
    final_response.choices[0].message.content = "Sufficient evidence obtained."
    final_response.choices[0].message.tool_calls = None

    client.chat.completions.create.side_effect = [
        tool_response,
        final_response
    ]

    with patch(
        "agent.dispatch_tool",
        return_value={"results": []}
    ) as mock_dispatcher:

        result = run_agent(client, None, "Test early termination")

        assert mock_dispatcher.call_count == 1
        assert client.chat.completions.create.call_count == 2
        assert result == "Sufficient evidence obtained."

        print("PASS: Early termination respected.")

def test_unauthorised_subsequent_request():
    client = Mock()

    valid_response = create_tool_response("Search A", "call_1")

    invalid_response = create_tool_response("Search B", "call_2")

    invalid_response.choices[0].message.tool_calls[0].function.name = (
        "delete_files"
    )

    client.chat.completions.create.side_effect = [
        valid_response,
        invalid_response
    ]

    with patch(
        "tools.tool_dispatcher.retrieve_knowledge",
        return_value={"results": []}
    ) as mock_knowledge:

        try:
            run_agent(client, None, "Test unauthorised request")
        except ValueError as error:
            assert str(error) == "Tool is not permitted."
        else:
            raise AssertionError("Unauthorised request was not rejected.")

        assert mock_knowledge.call_count == 1
        assert client.chat.completions.create.call_count == 2

        print("PASS: Unauthorised subsequent tool request rejected.")

if __name__ == "__main__":
    test_execution_limit()
    test_duplicate_request()
    test_early_termination()
    test_unauthorised_subsequent_request()