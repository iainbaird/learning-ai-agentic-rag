from llama_index.core import VectorStoreIndex
from rag.retriever import retrieve_context

# Application-defined limit to restrict excessive query sizes.
# This does not prevent prompt injection or repeated requests.
MAX_QUERY_LENGTH = 1000


def retrieve_knowledge(index: VectorStoreIndex, query: str) -> dict:

    # SECURITY: Validate input before external embedding requests.
    if not isinstance(query, str):
        raise TypeError("Query must be a string.")

    if not query.strip():
        raise ValueError("Query must not be empty.")

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError("Query exceeds maximum permitted length.")

    retrieved_nodes = retrieve_context(index, query)

    # SECURITY: Expose only approved fields to the LLM.
    results = [
        {
            "source": result.node.metadata.get("file_name"),
            "text": result.node.text
        }
        for result in retrieved_nodes
    ]

    return {"results": results}