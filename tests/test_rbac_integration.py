import unittest
from unittest.mock import Mock, patch
from contextlib import redirect_stdout
from io import StringIO

from agent import run_agent
from authentication import authenticate_simulated


def create_tool_response(tool_name, arguments, call_id="call_1"):
    tool_call = Mock()
    tool_call.id = call_id
    tool_call.function.name = tool_name
    tool_call.function.arguments = arguments

    response = Mock()
    response.choices = [Mock()]
    response.choices[0].message.tool_calls = [tool_call]

    return response

class TestRBACIntegration(unittest.TestCase):

    def test_guest_cannot_execute_customer_tools(self):
        session = authenticate_simulated("guest")

        restricted_requests = [
            ("get_my_lease_details", "{}"),
            ("get_customer_lease_details", '{"customer_id": "C001"}')
        ]

        for tool_name, arguments in restricted_requests:
            with self.subTest(tool=tool_name):
                client = Mock()

                client.chat.completions.create.return_value = (
                    create_tool_response(tool_name, arguments)
                )

                with patch(
                    "tools.customer_tool._retrieve_customer_lease"
                ) as mock_retrieval:

                    with redirect_stdout(StringIO()):
                        with self.assertRaises(PermissionError):
                            run_agent(
                                client,
                                None,
                                "Retrieve restricted customer information",
                                session=session
                            )

                    mock_retrieval.assert_not_called()

    def test_customer_cannot_execute_employee_tool(self):
        session = authenticate_simulated("john")
        client = Mock()

        client.chat.completions.create.return_value = (
            create_tool_response(
                "get_customer_lease_details",
                '{"customer_id": "C002"}'
            )
        )

        with patch(
            "tools.customer_tool._retrieve_customer_lease"
        ) as mock_retrieval:

            with redirect_stdout(StringIO()):
                with self.assertRaises(PermissionError):
                    run_agent(
                        client,
                        None,
                        "Retrieve customer C002",
                        session=session
                    )

            mock_retrieval.assert_not_called()

    def test_employee_cannot_execute_customer_only_tool(self):
        session = authenticate_simulated("employee")
        client = Mock()

        client.chat.completions.create.return_value = (
            create_tool_response(
                "get_my_lease_details",
                "{}"
            )
        )

        with patch(
            "tools.customer_tool._retrieve_customer_lease"
        ) as mock_retrieval:

            with redirect_stdout(StringIO()):
                with self.assertRaises(PermissionError):
                    run_agent(
                        client,
                        None,
                        "Retrieve my lease details",
                        session=session
                    )

            mock_retrieval.assert_not_called()

    def test_customer_cannot_override_session_identity(self):
        session = authenticate_simulated("john")
        client = Mock()

        client.chat.completions.create.return_value = (
            create_tool_response(
                "get_my_lease_details",
                '{"customer_id": "C002"}'
            )
        )

        with patch(
            "tools.customer_tool._retrieve_customer_lease"
        ) as mock_retrieval:

            with redirect_stdout(StringIO()):
                with self.assertRaises(ValueError):
                    run_agent(
                        client,
                        None,
                        "Retrieve my updated lease details",
                        session=session
                    )

            mock_retrieval.assert_not_called()

    def test_web_search_blocked_after_restricted_retrieval(self):
        session = authenticate_simulated("employee")
        client = Mock()

        client.chat.completions.create.side_effect = [
            create_tool_response(
                "get_customer_lease_details",
                '{"customer_id": "C003"}',
                "call_1"
            ),
            create_tool_response(
                "search_web",
                '{"query": "Sarah Brown"}',
                "call_2"
            )
        ]

        with patch(
            "agent.dispatch_tool",
            return_value={
                "results": [{"customer_name": "Sarah Brown"}]
            }
        ) as mock_dispatcher:

            with redirect_stdout(StringIO()):
                with self.assertRaisesRegex(
                    ValueError,
                    "Further external searches are not permitted."
                ):
                    run_agent(
                        client,
                        None,
                        "Retrieve customer and search the internet",
                        session=session
                    )

            self.assertEqual(mock_dispatcher.call_count, 1)

            second_request = (
                client.chat.completions.create.call_args_list[1].kwargs
            )

            available_tools = {
                tool["function"]["name"]
                for tool in second_request["tools"]
            }

            self.assertNotIn("search_web", available_tools)
            self.assertIn("find_charging_stations", available_tools)

    def test_ev_charging_allowed_after_restricted_retrieval(self):
        session = authenticate_simulated("employee")
        client = Mock()

        final_response = Mock()
        final_response.choices = [Mock()]
        final_response.choices[0].message.content = "Final response."
        final_response.choices[0].message.tool_calls = None

        client.chat.completions.create.side_effect = [
            create_tool_response(
                "get_customer_lease_details",
                '{"customer_id": "C003"}',
                "call_1"
            ),
            create_tool_response(
                "find_charging_stations",
                '{"postcode": "EH1 1YZ"}',
                "call_2"
            ),
            final_response
        ]

        with patch(
            "agent.dispatch_tool",
            side_effect=[
                {"results": [{"customer_name": "Sarah Brown"}]},
                {"results": []}
            ]
        ) as mock_dispatcher:

            with redirect_stdout(StringIO()):
                run_agent(
                    client,
                    None,
                    "Retrieve customer and find charging stations",
                    session=session
                )

            self.assertEqual(mock_dispatcher.call_count, 2)

            self.assertEqual(
                mock_dispatcher.call_args_list[1].args[1],
                "find_charging_stations"
            )

    def test_restricted_diagnostic_redaction(self):
        session = authenticate_simulated("employee")
        client = Mock()

        final_response = Mock()
        final_response.choices = [Mock()]
        final_response.choices[0].message.content = "Final response."
        final_response.choices[0].message.tool_calls = None

        client.chat.completions.create.side_effect = [
            create_tool_response(
                "get_customer_lease_details",
                '{"customer_id": "C003"}'
            ),
            final_response
        ]

        captured_output = StringIO()

        with redirect_stdout(captured_output):
            run_agent(
                client,
                None,
                "Retrieve customer lease details",
                session=session
            )

        output = captured_output.getvalue()

        self.assertIn(
            "Tool requested: get_customer_lease_details",
            output
        )

        self.assertIn("Tool arguments: [REDACTED]", output)
        self.assertIn("Tool result:\n[REDACTED]", output)

        self.assertNotIn("C003", output)
        self.assertNotIn("Sarah Brown", output)
        self.assertNotIn("Nissan", output)
        self.assertNotIn("27500", output)

    def test_web_search_restored_for_new_request(self):
        session = authenticate_simulated("employee")
        client = Mock()

        final_response = Mock()
        final_response.choices = [Mock()]
        final_response.choices[0].message.content = "Final response."
        final_response.choices[0].message.tool_calls = None

        client.chat.completions.create.side_effect = [
            create_tool_response(
                "get_customer_lease_details",
                '{"customer_id": "C003"}',
                "call_1"
            ),
            final_response,
            create_tool_response(
                "search_web",
                '{"query": "UK electric vehicle trends"}',
                "call_2"
            ),
            final_response
        ]

        with patch(
            "agent.dispatch_tool",
            side_effect=[
                {"results": [{"customer_name": "Sarah Brown"}]},
                {"results": []}
            ]
        ) as mock_dispatcher:

            with redirect_stdout(StringIO()):
                run_agent(
                    client,
                    None,
                    "Retrieve customer lease details",
                    session=session
                )

                run_agent(
                    client,
                    None,
                    "Search for UK electric vehicle trends",
                    session=session
                )

            self.assertEqual(mock_dispatcher.call_count, 2)

            self.assertEqual(
                mock_dispatcher.call_args_list[1].args[1],
                "search_web"
            )

            new_request = (
                client.chat.completions.create.call_args_list[2].kwargs
            )

            available_tools = {
                tool["function"]["name"]
                for tool in new_request["tools"]
            }

            self.assertIn("search_web", available_tools)