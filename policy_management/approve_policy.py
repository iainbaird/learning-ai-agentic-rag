import base64
import json

from argparse import ArgumentParser
from pathlib import Path
from getpass import getpass

from cryptography.hazmat.primitives.serialization import (
    load_pem_private_key
)

from policy_management.generate_keys import PRIVATE_KEY_DIR

from policy_management.approval import (
    build_approval_manifest,
    sign_approval,
    verify_approval
)


PENDING_DIR = Path(__file__).resolve().parent / "pending"
BASELINE_DIR = PENDING_DIR.parent / "baseline"

APPROVER_KEY_PATH = PRIVATE_KEY_DIR / "approver_private.pem"


def display_document(document):

    text = document.decode("utf-8-sig").replace("\r\n", "\n")

    for line in text.split("\n"):
        print(line.encode("unicode_escape").decode("ascii"))


def main(directory=PENDING_DIR):

    document_path = directory / "eligibility.txt"
    submission_path = directory / "author_submission.json"
    candidate_path = directory / "eligibility_policy.json"
    approval_path = directory / "approver_approval.json"

    if approval_path.exists():
        raise FileExistsError("Policy approval already exists.")

    document = document_path.read_bytes()
    submission_bytes = submission_path.read_bytes()
    candidate_bytes = candidate_path.read_bytes()

    approval_manifest = build_approval_manifest(
        document,
        submission_bytes,
        candidate_bytes
    )

    print("Author submission verified.")
    print("Candidate policy validation passed.")

    print("\n--- Original policy document ---\n")
    display_document(document)

    print("\n--- Extracted structured policy ---\n")
    print(json.dumps(json.loads(candidate_bytes), indent=4))

    print("\nPolicy ID:", approval_manifest["policy_id"])
    print("Version:", approval_manifest["version"])

    print(
        "\nConfirm that the structured rules faithfully "
        "represent the original policy."
    )

    confirmation = input(
        "Type APPROVE to authorise this policy: "
    )

    if confirmation != "APPROVE":
        print("Approval cancelled. No signature generated.")
        return

    passphrase = getpass(
        "Enter approver private key passphrase: "
    ).encode("utf-8")

    private_key = load_pem_private_key(
        APPROVER_KEY_PATH.read_bytes(),
        password=passphrase
    )

    manifest, signature = sign_approval(
        document,
        submission_bytes,
        candidate_bytes,
        private_key
    )

    verify_approval(
        document,
        submission_bytes,
        candidate_bytes,
        manifest,
        signature
    )

    approval = {
        "manifest": manifest,
        "signature_base64": base64.b64encode(signature).decode("ascii")
    }

    with approval_path.open("x", encoding="utf-8") as file:
        json.dump(approval, file, indent=4)

    print("\nApprover signature verified.")
    print("Status: Approved, pending activation.")


if __name__ == "__main__":

    parser = ArgumentParser()

    parser.add_argument(
        "--baseline",
        action="store_true",
        help="Approve the existing policy during initial provisioning."
    )

    args = parser.parse_args()

    main(BASELINE_DIR if args.baseline else PENDING_DIR)