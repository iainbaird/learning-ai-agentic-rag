import hashlib
import json
import re
import base64

from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)

from policy_management.key_registry import load_trusted_keys


AUTHOR_CONTEXT = b"vehicle-leasing:policy-author:v1"
MAX_DOCUMENT_SIZE = 64 * 1024


def build_manifest(document: bytes) -> dict:

    if (
        not isinstance(document, bytes)
        or not document
        or len(document) > MAX_DOCUMENT_SIZE
    ):
        raise ValueError("Invalid policy document.")

    lines = document.decode("utf-8-sig").splitlines()

    references = [
        line for line in lines
        if line.startswith("Document reference:")
    ]

    versions = [
        line for line in lines
        if line.startswith("Version:")
    ]

    if references != ["Document reference: POL-001"]:
        raise ValueError("Invalid policy reference.")

    if len(versions) != 1:
        raise ValueError("Invalid policy version.")

    match = re.fullmatch(
        r"Version: ([1-9][0-9]{0,3}\.(?:0|[1-9][0-9]{0,3}))",
        versions[0]
    )

    if match is None:
        raise ValueError("Invalid policy version format.")

    return {
        "policy_id": "POL-001",
        "version": match.group(1),
        "document_sha384": hashlib.sha384(document).hexdigest(),
        "purpose": "policy_submission"
    }


def canonical_manifest(manifest: dict) -> bytes:

    return json.dumps(
        manifest,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    ).encode("utf-8")


def sign_submission(document: bytes, private_key):

    if not isinstance(private_key, MLDSA65PrivateKey):
        raise ValueError("Invalid signing algorithm.")

    author_key = load_trusted_keys()["author"]

    if (
        private_key.public_key().public_bytes_raw()
        != author_key.public_bytes_raw()
    ):
        raise ValueError("Signer is not an authorised policy author.")

    manifest = build_manifest(document)

    signature = private_key.sign(
        canonical_manifest(manifest),
        context=AUTHOR_CONTEXT
    )

    return manifest, signature


def verify_submission(
    document: bytes,
    manifest: dict,
    signature: bytes
) -> dict:

    expected_manifest = build_manifest(document)

    if manifest != expected_manifest:
        raise ValueError("Policy manifest does not match document.")

    author_key = load_trusted_keys()["author"]

    author_key.verify(
        signature,
        canonical_manifest(expected_manifest),
        context=AUTHOR_CONTEXT
    )

    return expected_manifest

def reject_duplicate_fields(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")

        result[key] = value

    return result


def load_verified_submission(
    document: bytes,
    submission_bytes: bytes
):

    if len(submission_bytes) > 16 * 1024:
        raise ValueError("Submission exceeds maximum size.")

    submission = json.loads(
        submission_bytes.decode("utf-8"),
        object_pairs_hook=reject_duplicate_fields
    )

    if (
        not isinstance(submission, dict)
        or set(submission) != {"manifest", "signature_base64"}
    ):
        raise ValueError("Invalid submission format.")

    if not isinstance(submission["signature_base64"], str):
        raise ValueError("Invalid signature format.")

    signature = base64.b64decode(
        submission["signature_base64"],
        validate=True
    )

    if len(signature) != 3309:
        raise ValueError("Invalid ML-DSA-65 signature size.")

    manifest = verify_submission(
        document,
        submission["manifest"],
        signature
    )

    return manifest, signature