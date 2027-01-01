from pathlib import Path

from policy_management.approval import load_verified_approval


PROJECT_ROOT = Path(__file__).resolve().parent.parent

ACTIVE_DOCUMENT_PATH = PROJECT_ROOT / "data" / "eligibility.txt"

POLICY_DIR = PROJECT_ROOT / "policies"

ACTIVE_POLICY_PATH = POLICY_DIR / "eligibility_policy.json"
ACTIVE_SUBMISSION_PATH = POLICY_DIR / "active_author_submission.json"
ACTIVE_APPROVAL_PATH = POLICY_DIR / "active_approval.json"

ACTIVATION_MARKER = POLICY_DIR / ".activation_in_progress"


def verify_active_files():

    return load_verified_approval(
        ACTIVE_DOCUMENT_PATH.read_bytes(),
        ACTIVE_SUBMISSION_PATH.read_bytes(),
        ACTIVE_POLICY_PATH.read_bytes(),
        ACTIVE_APPROVAL_PATH.read_bytes()
    )


def validate_active_policy():

    if ACTIVATION_MARKER.exists():
        raise RuntimeError(
            "Interrupted policy activation detected."
        )

    return verify_active_files()