import json
from rag.retriever import build_index
from tools.knowledge_tool import retrieve_knowledge


def main():
    index = build_index()

    query = "What is the charge for a windscreen chip?"

    response = retrieve_knowledge(index, query)

    print(json.dumps(response, indent=4, ensure_ascii=False))


if __name__ == "__main__":
    main()