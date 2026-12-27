from unittest.mock import patch
from llama_index.core.schema import TextNode, NodeWithScore
from tools.knowledge_tool import retrieve_knowledge


def main():

    # Simulate a retrieval result containing sensitive internal metadata.
    node = TextNode(
        id_="internal-node-001",
        text="Windscreen chip charge: £75",
        metadata={
            "file_name": "vehicle_charges.png",
            "file_path": r"C:\Private\data\vehicle_charges.png",
            "classification": "Confidential",
            "internal_reference": "INTERNAL-001"
        }
    )

    retrieved_node = NodeWithScore(node=node, score=0.85)

    with patch(
        "tools.knowledge_tool.retrieve_context",
        return_value=[retrieved_node]
    ):
        response = retrieve_knowledge(
            None, "What is the charge for a windscreen chip?"
        )

    # Verify that only approved fields cross the trust boundary.
    expected_response = {
        "results": [
            {
                "source": "vehicle_charges.png",
                "text": "Windscreen chip charge: £75"
            }
        ]
    }

    assert response == expected_response

    print("PASS: Output allowlist enforced.")
    print(response)


if __name__ == "__main__":
    main()