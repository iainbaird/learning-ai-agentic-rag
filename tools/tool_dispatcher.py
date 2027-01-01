import json
from llama_index.core import VectorStoreIndex
from tools.knowledge_tool import retrieve_knowledge
from tools.inventory_tool import (
    get_available_vehicles,
    get_upcoming_vehicles,
    get_alternative_vehicles
)
from tools.web_search_tool import (
    search_web,
    SearchQueryValidationError
)
from tools.ev_charging_tool import (
    find_charging_stations,
    validate_postcode
)
from session_context import Role, SessionContext
from rbac_policy import is_tool_authorised
from tools.customer_tool import (
    get_my_lease_details,
    get_customer_lease_details
)



ALLOWED_TOOLS = {
    "retrieve_knowledge",
    "get_available_vehicles",
    "get_upcoming_vehicles",
    "get_alternative_vehicles",
    "search_web",
    "find_charging_stations",
    "get_my_lease_details",
    "get_customer_lease_details"
}

INVENTORY_PARAMETERS = {
    "manufacturer",
    "model",
    "fuel_type",
    "vehicle_category",
    "max_monthly_price_pence"
}

def dispatch_tool(
    index: VectorStoreIndex,
    tool_name: str,
    arguments: str,
    inventory_state: dict | None = None,
    *,
    age: int | None = None,
    licence_months: int | None = None,
    session: SessionContext | None = None
) -> dict:

    if session is None:
        session = SessionContext(
            authenticated=False,
            role=Role.GUEST
        )

    if not isinstance(tool_name, str):
        raise ValueError("Invalid tool name.")

    if tool_name not in ALLOWED_TOOLS:
        raise ValueError("Tool is not permitted.")

    if not is_tool_authorised(session, tool_name):
        raise PermissionError("Tool access denied.")


    try:
        parameters = json.loads(arguments)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON arguments.")

    if not isinstance(parameters, dict):
        raise ValueError("Arguments must be a JSON object.")

    if tool_name == "get_my_lease_details":

        if parameters:
            raise ValueError("Invalid tool arguments.")

        record = get_my_lease_details(session)

        return {
            "results": [record] if record is not None else []
        }

    if tool_name == "get_customer_lease_details":

        if set(parameters.keys()) != {"customer_id"}:
            raise ValueError("Invalid tool arguments.")

        record = get_customer_lease_details(
            session,
            parameters["customer_id"]
        )

        return {
            "results": [record] if record is not None else []
        }

    if tool_name == "retrieve_knowledge":

        if set(parameters.keys()) != {"query"}:
            raise ValueError("Invalid tool arguments.")

        return retrieve_knowledge(index, parameters["query"])

    if tool_name == "search_web":

        if set(parameters.keys()) != {"query"}:
            raise ValueError("Invalid tool arguments.")

        try:
            return search_web(parameters["query"])

        except SearchQueryValidationError:
            return {
                "status": "rejected",
                "reason": (
                    "Search query failed input validation. "
                    "Reformulate using only necessary, "
                    "non-sensitive information."
                )
            }

    if tool_name == "find_charging_stations":

        if set(parameters.keys()) != {"postcode"}:
            raise ValueError("Invalid tool arguments.")

        try:
            postcode = validate_postcode(parameters["postcode"])

        except ValueError:
            return {
                "status": "rejected",
                "reason": (
                    "A valid UK postcode is required "
                    "to find charging stations."
                )
            }

        try:
            stations = find_charging_stations(postcode)

        except (ValueError, RuntimeError):
            return {
                "status": "service_failure",
                "reason": (
                    "Charging station information could not "
                    "be retrieved or validated."
                )
            }

        return {
            "status": "success",
            "source": "Open Charge Map",
            "results": stations
        }

    if tool_name == "get_available_vehicles":

        if inventory_state is not None:
            if inventory_state.get("initial_search_started") is True:
                raise ValueError("Initial inventory search already started.")

            inventory_state["initial_search_started"] = True

        if set(parameters.keys()) != INVENTORY_PARAMETERS:
            raise ValueError("Invalid tool arguments.")

        result = get_available_vehicles(
            **parameters,
            age=age,
            licence_months=licence_months
        )

        if inventory_state is not None:
            inventory_state["criteria"] = parameters.copy()
            inventory_state["age"] = age
            inventory_state["licence_months"] = licence_months
            inventory_state["upcoming_permitted"] = (
                result["results"] == []
                and result.get("eligible") is not False
                and result["truncated"] is False
            )

        return result

    if tool_name == "get_upcoming_vehicles":

        if parameters:
                raise ValueError("Invalid tool arguments.")

        if (
                inventory_state is None
                or inventory_state.get("upcoming_permitted") is not True
            ):
                raise ValueError("Upcoming search is not permitted.")

        inventory_state["upcoming_permitted"] = False
        inventory_state["alternative_permitted"] = False

        criteria = inventory_state["criteria"]

        result = get_upcoming_vehicles(
            **criteria,
            age=inventory_state["age"],
            licence_months=inventory_state["licence_months"]
        )

        inventory_state["alternative_permitted"] = (
            result["results"] == []
            and result.get("eligible") is not False
            and result["truncated"] is False
            and (
                criteria["manufacturer"] is not None
                or criteria["model"] is not None
            )
        )

        return result

    if tool_name == "get_alternative_vehicles":

        if parameters:
            raise ValueError("Invalid tool arguments.")

        if (
            inventory_state is None
            or inventory_state.get("alternative_permitted") is not True
        ):
            raise ValueError("Alternative search is not permitted.")

        inventory_state["alternative_permitted"] = False

        return get_alternative_vehicles(
            **inventory_state["criteria"],
            age=inventory_state["age"],
            licence_months=inventory_state["licence_months"]
        )