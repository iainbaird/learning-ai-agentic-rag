import base64
import hashlib
import json

from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)

from policy_management.key_registry import load_trusted_keys
from policy_management.submission import (
    canonical_manifest,
    load_verified_submission,
    reject_duplicate_fields
)

from security.policy_loader import validate_eligibility_policy


APPROVAL_CONTEXT = b"vehicle-leasing:policy-approval:v1"


def build_approval_manifest(
    document,
    submission_bytes,
    candidate_bytes
):

    author_manifest, _ = load_verified_submission(
        document,
        submission_bytes
    )

    if len(candidate_bytes) > 16 * 1024:
        raise ValueError("Candidate policy exceeds maximum size.")

    candidate = json.loads(
        candidate_bytes.decode("utf-8"),
        object_pairs_hook=reject_duplicate_fields
    )

    validate_eligibility_policy(candidate)

    if candidate["policy_id"] != author_manifest["policy_id"]:
        raise ValueError("Candidate policy identifier mismatch.")

    if candidate["version"] != author_manifest["version"]:
        raise ValueError("Candidate policy version mismatch.")

    return {
        "policy_id": author_manifest["policy_id"],
        "version": author_manifest["version"],
        "document_sha384": hashlib.sha384(
            document
        ).hexdigest(),
        "author_submission_sha384": hashlib.sha384(
            submission_bytes
        ).hexdigest(),
        "candidate_sha384": hashlib.sha384(
            candidate_bytes
        ).hexdigest(),
        "purpose": "policy_approval"
    }


def sign_approval(
    document,
    submission_bytes,
    candidate_bytes,
    private_key
):

    if not isinstance(private_key, MLDSA65PrivateKey):
        raise ValueError("Invalid signing algorithm.")

    approver_key = load_trusted_keys()["approver"]

    if (
        private_key.public_key().public_bytes_raw()
        != approver_key.public_bytes_raw()
    ):
        raise ValueError("Signer is not an authorised policy approver.")

    manifest = build_approval_manifest(
        document,
        submission_bytes,
        candidate_bytes
    )

    signature = private_key.sign(
        canonical_manifest(manifest),
        context=APPROVAL_CONTEXT
    )

    return manifest, signature


def verify_approval(
    document,
    submission_bytes,
    candidate_bytes,
    manifest,
    signature
):

    expected_manifest = build_approval_manifest(
        document,
        submission_bytes,
        candidate_bytes
    )

    if manifest != expected_manifest:
        raise ValueError("Approval manifest does not match policy.")

    approver_key = load_trusted_keys()["approver"]

    approver_key.verify(
        signature,
        canonical_manifest(expected_manifest),
        context=APPROVAL_CONTEXT
    )

    return expected_manifest


def load_verified_approval(
    document,
    submission_bytes,
    candidate_bytes,
    approval_bytes
):

    if len(approval_bytes) > 16 * 1024:
        raise ValueError("Approval exceeds maximum size.")

    approval = json.loads(
        approval_bytes.decode("utf-8"),
        object_pairs_hook=reject_duplicate_fields
    )

    if (
        not isinstance(approval, dict)
        or set(approval) != {"manifest", "signature_base64"}
    ):
        raise ValueError("Invalid approval format.")

    if not isinstance(approval["signature_base64"], str):
        raise ValueError("Invalid signature format.")

    signature = base64.b64decode(
        approval["signature_base64"],
        validate=True
    )

    if len(signature) != 3309:
        raise ValueError("Invalid ML-DSA-65 signature size.")

    return verify_approval(
        document,
        submission_bytes,
        candidate_bytes,
        approval["manifest"],
        signature
    )