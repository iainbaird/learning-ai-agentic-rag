from dotenv import load_dotenv
from openai import OpenAI

from rag.retriever import build_index
from agent import run_agent


if __name__ == "__main__":

    load_dotenv()

    client = OpenAI()
    index = build_index()

    query = (
        "What is the real-world driving range of the Kia EV6 "
        "according to independent UK vehicle reviews?"
    )

    response = run_agent(client, index, query)

    print("\nFinal response:")
    print(response)