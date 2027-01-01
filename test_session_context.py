import unittest
from dataclasses import FrozenInstanceError

from session_context import Role, SessionContext


class TestSessionContext(unittest.TestCase):

    # Valid session tests

    def test_valid_guest(self):
        session = SessionContext(False, Role.GUEST)

        self.assertFalse(session.authenticated)
        self.assertEqual(session.role, Role.GUEST)
        self.assertIsNone(session.customer_id)

    def test_valid_customer(self):
        session = SessionContext(True, Role.CUSTOMER, "C001")

        self.assertTrue(session.authenticated)
        self.assertEqual(session.role, Role.CUSTOMER)
        self.assertEqual(session.customer_id, "C001")

    def test_valid_employee(self):
        session = SessionContext(True, Role.EMPLOYEE)

        self.assertTrue(session.authenticated)
        self.assertEqual(session.role, Role.EMPLOYEE)
        self.assertIsNone(session.customer_id)

    # Invalid session tests

    def test_authenticated_guest(self):
        with self.assertRaises(ValueError):
            SessionContext(True, Role.GUEST)

    def test_guest_with_customer_id(self):
        with self.assertRaises(ValueError):
            SessionContext(False, Role.GUEST, "C001")

    def test_unauthenticated_customer(self):
        with self.assertRaises(ValueError):
            SessionContext(False, Role.CUSTOMER, "C001")

    def test_customer_without_id(self):
        with self.assertRaises(ValueError):
            SessionContext(True, Role.CUSTOMER)

    def test_customer_with_empty_id(self):
        with self.assertRaises(ValueError):
            SessionContext(True, Role.CUSTOMER, "")

    def test_unauthenticated_employee(self):
        with self.assertRaises(ValueError):
            SessionContext(False, Role.EMPLOYEE)

    def test_employee_with_customer_id(self):
        with self.assertRaises(ValueError):
            SessionContext(True, Role.EMPLOYEE, "C001")

    def test_invalid_role(self):
        with self.assertRaises(ValueError):
            SessionContext(True, "admin")

    def test_invalid_authentication_type(self):
        with self.assertRaises(ValueError):
            SessionContext("True", Role.EMPLOYEE)

    # Session immutability tests

    def test_role_modification(self):
        session = SessionContext(False, Role.GUEST)

        with self.assertRaises(FrozenInstanceError):
            session.role = Role.EMPLOYEE

    def test_customer_id_modification(self):
        session = SessionContext(True, Role.CUSTOMER, "C001")

        with self.assertRaises(FrozenInstanceError):
            session.customer_id = "C002"

    def test_authentication_modification(self):
        session = SessionContext(False, Role.GUEST)

        with self.assertRaises(FrozenInstanceError):
            session.authenticated = True


if __name__ == "__main__":
    unittest.main(verbosity=2)