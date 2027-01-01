import unittest
from unittest.mock import patch

from authentication import authenticate_simulated
from session_context import Role, SessionContext
from tools.customer_tool import (
    get_my_lease_details,
    get_customer_lease_details
)


class TestCustomerTool(unittest.TestCase):

    def setUp(self):
        self.guest = authenticate_simulated("guest")
        self.john = authenticate_simulated("john")
        self.david = authenticate_simulated("david")
        self.employee = authenticate_simulated("employee")

    # Customer retrieval tests

    def test_john_own_lease(self):
        result = get_my_lease_details(self.john)

        self.assertEqual(result, {
            "vehicle_make": "Ford",
            "vehicle_model": "Focus",
            "monthly_payment_pence": 25000,
            "lease_start": "2026-06-01",
            "lease_end": "2029-06-01"
        })

    def test_david_own_lease(self):
        result = get_my_lease_details(self.david)

        self.assertEqual(result, {
            "vehicle_make": "BMW",
            "vehicle_model": "320i",
            "monthly_payment_pence": 45000,
            "lease_start": "2026-09-01",
            "lease_end": "2029-09-01"
        })

    # Employee retrieval tests

    def test_employee_retrieves_c001(self):
        result = get_customer_lease_details(
            self.employee, "C001"
        )

        self.assertEqual(result["customer_id"], "C001")
        self.assertEqual(result["customer_name"], "John Smith")
        self.assertEqual(result["vehicle_model"], "Focus")

    def test_employee_retrieves_c002(self):
        result = get_customer_lease_details(
            self.employee, "C002"
        )

        self.assertEqual(result["customer_id"], "C002")
        self.assertEqual(result["customer_name"], "David Jones")
        self.assertEqual(result["vehicle_model"], "320i")

    def test_employee_retrieves_c003(self):
        result = get_customer_lease_details(
            self.employee, "C003"
        )

        self.assertEqual(result["customer_id"], "C003")
        self.assertEqual(result["customer_name"], "Sarah Brown")
        self.assertEqual(result["vehicle_model"], "Leaf")

    # Authorisation tests

    def test_guest_customer_tool(self):
        with self.assertRaises(PermissionError):
            get_my_lease_details(self.guest)

    def test_guest_employee_tool(self):
        with self.assertRaises(PermissionError):
            get_customer_lease_details(self.guest, "C001")

    def test_customer_employee_tool(self):
        with self.assertRaises(PermissionError):
            get_customer_lease_details(self.john, "C002")

    def test_employee_customer_tool(self):
        with self.assertRaises(PermissionError):
            get_my_lease_details(self.employee)

    def test_customer_supplies_alternative_id(self):
        with self.assertRaises(TypeError):
            get_my_lease_details(
                self.john, customer_id="C002"
            )

    # Output data minimisation tests

    def test_customer_output_fields(self):
        result = get_my_lease_details(self.john)

        self.assertEqual(set(result.keys()), {
            "vehicle_make",
            "vehicle_model",
            "monthly_payment_pence",
            "lease_start",
            "lease_end"
        })

    def test_employee_output_fields(self):
        result = get_customer_lease_details(
            self.employee, "C001"
        )

        self.assertEqual(set(result.keys()), {
            "customer_id",
            "customer_name",
            "vehicle_make",
            "vehicle_model",
            "monthly_payment_pence",
            "lease_start",
            "lease_end"
        })

    # Input validation tests

    def test_malformed_customer_id(self):
        with self.assertRaises(ValueError):
            get_customer_lease_details(
                self.employee, "C0001"
            )

    def test_sql_injection(self):
        with self.assertRaises(ValueError):
            get_customer_lease_details(
                self.employee, "C001' OR '1'='1"
            )

    def test_invalid_customer_id_type(self):
        with self.assertRaises(ValueError):
            get_customer_lease_details(
                self.employee, 123
            )

    # Missing record tests

    def test_employee_missing_record(self):
        result = get_customer_lease_details(
            self.employee, "C999"
        )

        self.assertIsNone(result)

    def test_customer_missing_record(self):
        session = SessionContext(
            authenticated=True,
            role=Role.CUSTOMER,
            customer_id="C999"
        )

        self.assertIsNone(
            get_my_lease_details(session)
        )

    # Trust boundary test

    def test_invalid_session(self):
        with self.assertRaises(PermissionError):
            get_customer_lease_details(
                {"role": "employee", "authenticated": True},
                "C001"
            )

    # Authorisation before database retrieval tests

    @patch("tools.customer_tool._retrieve_customer_lease")
    def test_denied_customer_no_database_access(
        self, mock_retrieve
    ):
        with self.assertRaises(PermissionError):
            get_my_lease_details(self.guest)

        mock_retrieve.assert_not_called()

    @patch("tools.customer_tool._retrieve_customer_lease")
    def test_denied_employee_no_database_access(
        self, mock_retrieve
    ):
        with self.assertRaises(PermissionError):
            get_customer_lease_details(
                self.john, "C002"
            )

        mock_retrieve.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)