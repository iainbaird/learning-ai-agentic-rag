from dotenv import load_dotenv
from openai import OpenAI

from authentication import authenticate_simulated
from rag.retriever import build_index
from agent import run_agent
from security.application_lock import application_lock
from security.active_policy import validate_active_policy


def run_assistant():

    print("\nSecure Vehicle Leasing Assistant")
    print("Simulated authentication - demonstration only")

    identities = {
        "1": "guest",
        "2": "john",
        "3": "david",
        "4": "employee"
    }

    print("\nSelect demonstration identity:")
    print("1. Guest")
    print("2. John (Customer)")
    print("3. David (Customer)")
    print("4. Employee")

    selection = input("\nSelect identity: ").strip()

    if selection not in identities:
        print("Invalid identity selection.")
        return

    session = authenticate_simulated(identities[selection])

    print(f"\nSession established: {session.role.value}")
    print("Initialising application...")

    load_dotenv()

    client = OpenAI()
    index = build_index()

    while True:

        query = input("\nEnter query (or exit): ").strip()

        if query.lower() == "exit":
            print("Session terminated.")
            break

        if not query:
            continue

        try:
            response = run_agent(
                client,
                index,
                query,
                session=session
            )

            print("\nFinal response:")
            print(response)

        except PermissionError:
            print("\nAccess denied.")

        except ValueError:
            print("\nRequest rejected.")

        except Exception:
            print("\nThe request could not be completed.")

def main():

    with application_lock():

        manifest = validate_active_policy()

        print(
            f"Verified active policy: "
            f"{manifest['policy_id']} "
            f"version {manifest['version']}"
        )

        run_assistant()

if __name__ == "__main__":
    main()