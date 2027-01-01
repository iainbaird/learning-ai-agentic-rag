from dataclasses import dataclass
from enum import Enum


class Role(Enum):
    GUEST = "guest"
    CUSTOMER = "customer"
    EMPLOYEE = "employee"


@dataclass(frozen=True)
class SessionContext:
    authenticated: bool
    role: Role
    customer_id: str | None = None

    def __post_init__(self):
        if not isinstance(self.authenticated, bool):
            raise ValueError("Invalid authentication status.")

        if not isinstance(self.role, Role):
            raise ValueError("Invalid role.")

        if self.role == Role.GUEST:
            if self.authenticated or self.customer_id is not None:
                raise ValueError("Invalid guest session.")

        elif self.role == Role.CUSTOMER:
            if not self.authenticated:
                raise ValueError("Customer authentication required.")

            if (
                not isinstance(self.customer_id, str)
                or not self.customer_id.strip()
            ):
                raise ValueError("Customer identifier required.")

        elif self.role == Role.EMPLOYEE:
            if not self.authenticated:
                raise ValueError("Employee authentication required.")

            if self.customer_id is not None:
                raise ValueError("Invalid employee session.")