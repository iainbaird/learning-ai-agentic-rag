from dotenv import load_dotenv
from openai import OpenAI
from rag.retriever import build_index
from agent import run_agent


def main():
    load_dotenv()
    client = OpenAI()

    index = build_index()

    query = (
        "I am looking for a Kia EV6 electric SUV "
        "with a maximum budget of £450 per month. "
        "Do you have one available?"
    )

    print(f"\nUser query: {query}")

    response = run_agent(
        client,
        index,
        query,
        age=20,
        licence_months=24
    )

    print(f"\nAgent response: {response}")


if __name__ == "__main__":
    main()