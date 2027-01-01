from session_context import Role, SessionContext


def authenticate_simulated(identity: str) -> SessionContext:
    if not isinstance(identity, str):
        raise ValueError("Invalid identity type.")

    if identity == "guest":
        return SessionContext(
            authenticated=False,
            role=Role.GUEST
        )

    elif identity == "john":
        return SessionContext(
            authenticated=True,
            role=Role.CUSTOMER,
            customer_id="C001"
        )

    elif identity == "david":
        return SessionContext(
            authenticated=True,
            role=Role.CUSTOMER,
            customer_id="C002"
        )

    elif identity == "employee":
        return SessionContext(
            authenticated=True,
            role=Role.EMPLOYEE
        )

    else:
        raise ValueError("Unknown simulated identity.")