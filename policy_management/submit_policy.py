import base64
import json

from argparse import ArgumentParser
from pathlib import Path
from getpass import getpass

from cryptography.hazmat.primitives.serialization import (
    load_pem_private_key
)

from policy_management.generate_keys import PRIVATE_KEY_DIR
from policy_management.submission import (
    sign_submission,
    verify_submission
)


PENDING_DIR = Path(__file__).resolve().parent / "pending"
BASELINE_DIR = PENDING_DIR.parent / "baseline"

AUTHOR_KEY_PATH = PRIVATE_KEY_DIR / "author_private.pem"


def main(directory=PENDING_DIR):

    document_path = directory / "eligibility.txt"
    submission_path = directory / "author_submission.json"

    if submission_path.exists():
        raise FileExistsError("An author submission already exists.")

    document = document_path.read_bytes()

    passphrase = getpass(
        "Enter author private key passphrase: "
    ).encode("utf-8")

    private_key = load_pem_private_key(
        AUTHOR_KEY_PATH.read_bytes(),
        password=passphrase
    )

    manifest, signature = sign_submission(
        document,
        private_key
    )

    verify_submission(document, manifest, signature)

    submission = {
        "manifest": manifest,
        "signature_base64": base64.b64encode(signature).decode("ascii")
    }

    with submission_path.open("x", encoding="utf-8") as file:
        json.dump(submission, file, indent=4)

    print("Policy submitted successfully.")
    print("Policy ID:", manifest["policy_id"])
    print("Version:", manifest["version"])
    print("Author signature verified.")
    print("Status: Pending approval.")


if __name__ == "__main__":

    parser = ArgumentParser()

    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Submit the existing policy during initial provisioning."
    )

    args = parser.parse_args()

    main(BASELINE_DIR if args.baseline else PENDING_DIR)