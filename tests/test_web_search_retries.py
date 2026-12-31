from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import json

from agent import run_agent, MAX_TOOL_CALLS


def tool_response(query):

    tool_call = SimpleNamespace(
        id="call_1",
        function=SimpleNamespace(
            name="search_web",
            arguments=json.dumps({"query": query})
        )
    )

    message = SimpleNamespace(
        content=None,
        tool_calls=[tool_call]
    )

    return SimpleNamespace(
        choices=[SimpleNamespace(message=message)]
    )


def final_response():

    message = SimpleNamespace(
        content="External information is unavailable.",
        tool_calls=None
    )

    return SimpleNamespace(
        choices=[SimpleNamespace(message=message)]
    )


def test_retryable_failure():

    client = MagicMock()

    client.chat.completions.create.side_effect = [
        tool_response("Kia EV6 real-world driving range"),
        tool_response("Kia EV6 UK range"),
        final_response()
    ]

    with patch("agent.dispatch_tool") as mock_dispatch:

        mock_dispatch.side_effect = [
            {"status": "retryable_failure"},
            {"results": []}
        ]

        run_agent(client, None, "Kia EV6 range")

        assert mock_dispatch.call_count == 2

        print("PASS: Reformulated search permitted.")


def test_service_failure():

    client = MagicMock()

    client.chat.completions.create.side_effect = [
        tool_response("Kia EV6 real-world driving range"),
        tool_response("Kia EV6 UK range")
    ]

    with patch("agent.dispatch_tool") as mock_dispatch:

        mock_dispatch.return_value = {
            "status": "service_failure"
        }

        try:
            run_agent(client, None, "Kia EV6 range")

        except ValueError as error:

            assert str(error) == (
                "Further external searches are not permitted."
            )

            assert mock_dispatch.call_count == 1

            print("PASS: Retry after service failure blocked.")

        else:
            raise AssertionError("Expected retry rejection.")


def test_retry_limit():

    client = MagicMock()

    client.chat.completions.create.side_effect = [
        tool_response(f"Kia EV6 driving range search {i + 1}")
        for i in range(MAX_TOOL_CALLS)
    ] + [
        final_response()
    ]

    with patch("agent.dispatch_tool") as mock_dispatch:

        mock_dispatch.return_value = {
            "status": "retryable_failure"
        }

        run_agent(client, None, "Kia EV6 range")

        assert mock_dispatch.call_count == MAX_TOOL_CALLS

        assert client.chat.completions.create.call_count == (
            MAX_TOOL_CALLS + 1
        )

        final_request = (
            client.chat.completions.create.call_args.kwargs
        )

        assert "tools" not in final_request

        print("PASS: Global tool-call limit enforced.")


if __name__ == "__main__":

    test_retryable_failure()
    test_service_failure()
    test_retry_limit()

    print("\nAll web search retry tests passed.")
