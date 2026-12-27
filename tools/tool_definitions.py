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

TOOLS = [KNOWLEDGE_TOOL]