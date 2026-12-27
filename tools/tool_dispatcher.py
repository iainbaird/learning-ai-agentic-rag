import json
from llama_index.core import VectorStoreIndex
from tools.knowledge_tool import retrieve_knowledge


def dispatch_tool(
    index: VectorStoreIndex,
    tool_name: str,
    arguments: str
) -> dict:

    # SECURITY: Reject tools outside the application allowlist.
    if tool_name != "retrieve_knowledge":
        raise ValueError("Tool is not permitted.")

    # SECURITY: Treat LLM-generated arguments as untrusted input.
    try:
        parameters = json.loads(arguments)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON arguments.")

    if not isinstance(parameters, dict):
        raise ValueError("Arguments must be a JSON object.")

    # Enforce the approved argument structure.
    if set(parameters.keys()) != {"query"}:
        raise ValueError("Invalid tool arguments.")

    return retrieve_knowledge(index, parameters["query"])