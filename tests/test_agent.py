from dotenv import load_dotenv
from openai import OpenAI

from rag.retriever import build_index
from agent import run_agent


if __name__ == "__main__":

    load_dotenv()

    client = OpenAI()
    index = build_index()

    query = (
        "Can you find electric vehicle charging stations within 5 km of EH1 3AD?"
    )

    response = run_agent(client, index, query)

    print("\nFinal response:")
    print(response)