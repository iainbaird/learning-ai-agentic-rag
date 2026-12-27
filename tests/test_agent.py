from dotenv import load_dotenv
from openai import OpenAI
from rag.retriever import build_index
from agent import run_agent


def main():
    load_dotenv()
    client = OpenAI()

    index = build_index()

    query = (
    "How much will I be charged if I return my vehicle "
    "with a missing EV charging cable and a damaged alloy wheel?"
)

    print(f"\nUser query: {query}")

    response = run_agent(client, index, query)

    print(f"\nAgent response: {response}")


if __name__ == "__main__":
    main()