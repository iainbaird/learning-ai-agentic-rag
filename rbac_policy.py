from types import MappingProxyType

from session_context import Role, SessionContext


PUBLIC_TOOLS = frozenset({
    "retrieve_knowledge",
    "get_available_vehicles",
    "get_upcoming_vehicles",
    "get_alternative_vehicles",
    "search_web",
    "find_charging_stations"
})


ROLE_PERMISSIONS = MappingProxyType({
    Role.GUEST: PUBLIC_TOOLS,

    Role.CUSTOMER: PUBLIC_TOOLS | frozenset({
        "get_my_lease_details"
    }),

    Role.EMPLOYEE: PUBLIC_TOOLS | frozenset({
        "get_customer_lease_details"
    })
})


def get_permitted_tools(session: SessionContext) -> frozenset[str]:
    if not isinstance(session, SessionContext):
        return frozenset()

    if session.role != Role.GUEST and not session.authenticated:
        return frozenset()

    return ROLE_PERMISSIONS.get(session.role, frozenset())


def is_tool_authorised(
    session: SessionContext,
    tool_name: str
) -> bool:
    if not isinstance(tool_name, str):
        return False

    return tool_name in get_permitted_tools(session)