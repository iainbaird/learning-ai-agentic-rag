import unittest

from authentication import authenticate_simulated
from session_context import Role
from rbac_policy import (
    PUBLIC_TOOLS,
    ROLE_PERMISSIONS,
    get_permitted_tools,
    is_tool_authorised
)


class TestRBACPolicy(unittest.TestCase):

    def setUp(self):
        self.guest = authenticate_simulated("guest")
        self.customer = authenticate_simulated("john")
        self.employee = authenticate_simulated("employee")

        self.expected_public_tools = {
            "retrieve_knowledge",
            "get_available_vehicles",
            "get_upcoming_vehicles",
            "get_alternative_vehicles",
            "search_web",
            "find_charging_stations"
        }

        self.expected_customer_tools = (
            self.expected_public_tools | {"get_my_lease_details"}
        )

        self.expected_employee_tools = (
            self.expected_public_tools | {"get_customer_lease_details"}
        )

        self.all_tools = self.expected_public_tools | {
            "get_my_lease_details",
            "get_customer_lease_details"
        }

    # Individual tool authorisation tests

    def test_guest_permissions(self):
        for tool in sorted(self.all_tools):
            with self.subTest(tool=tool):
                self.assertEqual(
                    is_tool_authorised(self.guest, tool),
                    tool in self.expected_public_tools
                )

    def test_customer_permissions(self):
        for tool in sorted(self.all_tools):
            with self.subTest(tool=tool):
                self.assertEqual(
                    is_tool_authorised(self.customer, tool),
                    tool in self.expected_customer_tools
                )

    def test_employee_permissions(self):
        for tool in sorted(self.all_tools):
            with self.subTest(tool=tool):
                self.assertEqual(
                    is_tool_authorised(self.employee, tool),
                    tool in self.expected_employee_tools
                )

    # Unknown tool rejection tests

    def test_guest_unknown_tool(self):
        self.assertFalse(
            is_tool_authorised(self.guest, "delete_customer")
        )

    def test_customer_unknown_tool(self):
        self.assertFalse(
            is_tool_authorised(self.customer, "delete_customer")
        )

    def test_employee_unknown_tool(self):
        self.assertFalse(
            is_tool_authorised(self.employee, "delete_customer")
        )

    # Exact permission set tests

    def test_guest_permission_set(self):
        self.assertEqual(
            get_permitted_tools(self.guest),
            self.expected_public_tools
        )

    def test_customer_permission_set(self):
        self.assertEqual(
            get_permitted_tools(self.customer),
            self.expected_customer_tools
        )

    def test_employee_permission_set(self):
        self.assertEqual(
            get_permitted_tools(self.employee),
            self.expected_employee_tools
        )

    # Invalid input tests

    def test_missing_session(self):
        self.assertEqual(
            get_permitted_tools(None),
            frozenset()
        )

    def test_invalid_session(self):
        self.assertFalse(
            is_tool_authorised(
                {"role": "employee", "authenticated": True},
                "get_customer_lease_details"
            )
        )

    def test_invalid_tool_name_type(self):
        self.assertFalse(
            is_tool_authorised(self.employee, 123)
        )

    # Permission immutability tests

    def test_permission_set_modification(self):
        with self.assertRaises(AttributeError):
            PUBLIC_TOOLS.add("delete_customer")

    def test_role_mapping_modification(self):
        with self.assertRaises(TypeError):
            ROLE_PERMISSIONS[Role.GUEST] = (
                self.expected_employee_tools
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)