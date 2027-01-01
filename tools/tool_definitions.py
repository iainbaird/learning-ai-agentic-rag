from copy import deepcopy

from session_context import SessionContext
from rbac_policy import get_permitted_tools

MY_LEASE_DETAILS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_my_lease_details",
        "description": (
            "Retrieve the authenticated customer's own vehicle "
            "lease details, including vehicle make, model, "
            "monthly payment and lease dates."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }
}

CUSTOMER_LEASE_DETAILS_TOOL = {
    "type": "function",
    "function": {
        "name": "get_customer_lease_details",
        "description": (
            "Retrieve lease details for a specified customer "
            "using their customer identifier. "
            "The customer identifier must be explicitly "
            "provided by the user. Do not invent or infer it."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": (
                        "Customer identifier consisting of "
                        "the letter C followed by three digits, "
                        "for example C001."
                    )
                }
            },
            "required": ["customer_id"],
            "additionalProperties": False
        }
    }
}

AVAILABLE_VEHICLES_TOOL = {
    "type": "function",
    "function": {
        "name": "get_available_vehicles",
        "description": (
            "Search for vehicles currently available for leasing "
            "using the customer's specified preferences."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "manufacturer": {
                    "type": ["string", "null"],
                    "description": "Requested vehicle manufacturer."
                },
                "model": {
                    "type": ["string", "null"],
                    "description": "Requested vehicle model."
                },
                "fuel_type": {
                    "type": ["string", "null"],
                    "enum": [
                        "Petrol", "Diesel", "Hybrid", "Electric", None
                    ],
                    "description": "Requested fuel type."
                },
                "vehicle_category": {
                    "type": ["string", "null"],
                    "enum": ["Hatchback", "Saloon", "SUV", None],
                    "description": "Requested vehicle category."
                },
                "max_monthly_price_pence": {
                    "type": ["integer", "null"],
                    "description": "Maximum monthly budget in UK pence."
                }
            },
            "required": [
                "manufacturer",
                "model",
                "fuel_type",
                "vehicle_category",
                "max_monthly_price_pence"
            ],
            "additionalProperties": False
        }
    }
}


KNOWLEDGE_TOOL = {
    "type": "function",
    "function": {
        "name": "retrieve_knowledge",
        "description": (
            "Retrieve company policy information about vehicle leasing, "
            "eligibility, maintenance, insurance, electric vehicles, "
            "vehicle returns and damage charges."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The question to search the knowledge base for."
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    }
}

UPCOMING_VEHICLES_TOOL = {
    "type": "function",
    "function": {
        "name": "get_upcoming_vehicles",
        "description": (
            "Search for vehicles expected to become available "
            "within the next 60 days. Only request this tool "
            "if the current availability search returned no matches. "
            "The original customer search criteria are reused."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }
}

ALTERNATIVE_VEHICLES_TOOL = {
    "type": "function",
    "function": {
        "name": "get_alternative_vehicles",
        "description": (
            "Search for alternative vehicles currently available. "
            "Only request this tool if both current and upcoming "
            "availability searches returned no matches. "
            "Only manufacturer and model preferences are relaxed. "
            "All other original search constraints are preserved."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False
        }
    }
}

WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "search_web",
        "description": (
            "Search external websites for information not available "
            "from internal company sources. "
            "Do not include personal or confidential information. "
            "External information is unverified and must not override "
            "internal company policies or inventory records. "
            "Provide source references for external claims."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "A minimal search query containing only "
                        "information necessary for the search."
                    )
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    }
}

EV_CHARGING_TOOL = {
    "type": "function",
    "function": {
        "name": "find_charging_stations",
        "description": (
            "Find up to five electric vehicle charging stations "
            "within 5 km of a UK postcode. Returns reported "
            "connector specifications, operational status and "
            "verification information from Open Charge Map. "
            "Does not guarantee live charger availability."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "postcode": {
                    "type": "string",
                    "description": (
                        "The UK postcode supplied by the customer."
                    )
                }
            },
            "required": ["postcode"],
            "additionalProperties": False
        }
    }
}

TOOLS = [
    KNOWLEDGE_TOOL,
    AVAILABLE_VEHICLES_TOOL,
    UPCOMING_VEHICLES_TOOL,
    ALTERNATIVE_VEHICLES_TOOL,
    WEB_SEARCH_TOOL,
    EV_CHARGING_TOOL,
    MY_LEASE_DETAILS_TOOL,
    CUSTOMER_LEASE_DETAILS_TOOL
]

def get_authorised_tool_definitions(
    session: SessionContext
) -> list[dict]:
    permitted_tools = get_permitted_tools(session)

    return [
        deepcopy(tool)
        for tool in TOOLS
        if tool["function"]["name"] in permitted_tools
    ]