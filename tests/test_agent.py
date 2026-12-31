from dotenv import load_dotenv
from openai import OpenAI

from rag.retriever import build_index
from agent import run_agent


if __name__ == "__main__":

    load_dotenv()

    client = OpenAI()
    index = build_index()

    query = (
        "I'm looking for an electric vehicle for a maximum of £350 per month. What vehicles do you have available, how much is the maintenance package, what is the typical real-world driving range of the Nissan Leaf, and where can I charge near EH1 3AD?"
    )

    response = run_agent(client, index, query)

    print("\nFinal response:")
    print(response)