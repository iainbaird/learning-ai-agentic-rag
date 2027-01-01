import base64
import json
import unittest

from unittest.mock import patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)

from policy_management.submission import (
    AUTHOR_CONTEXT,
    canonical_manifest,
    sign_submission
)

from policy_management.approval import (
    APPROVAL_CONTEXT,
    sign_approval,
    verify_approval,
    load_verified_approval
)

from security.policy_loader import validate_eligibility_policy


class TestPolicyApproval(unittest.TestCase):

    def setUp(self):

        self.author = MLDSA65PrivateKey.generate()
        self.approver = MLDSA65PrivateKey.generate()

        keys = {
            "author": self.author.public_key(),
            "approver": self.approver.public_key()
        }

        for module in ("submission", "approval"):

            patcher = patch(
                f"policy_management.{module}.load_trusted_keys",
                return_value=keys
            )

            patcher.start()
            self.addCleanup(patcher.stop)

        self.document = (
            b"Document reference: POL-001\n"
            b"Version: 1.1\n"
            b"Applicants must be at least 22 years old."
        )

        manifest, signature = sign_submission(
            self.document,
            self.author
        )

        self.submission = self.encode_envelope(
            manifest,
            signature
        )

        self.candidate = {
            "policy_id": "POL-001",
            "version": "1.1",
            "minimum_age": 22,
            "minimum_licence_months": 12,
            "restricted_age_group": {
                "minimum_age": 22,
                "maximum_age": 24,
                "max_engine_capacity_cc": 1600,
                "max_electric_power_kw": 150
            }
        }

        self.candidate_bytes = json.dumps(
            self.candidate
        ).encode("utf-8")

        self.manifest, self.signature = sign_approval(
            self.document,
            self.submission,
            self.candidate_bytes,
            self.approver
        )

    def encode_envelope(self, manifest, signature):

        return json.dumps({
            "manifest": manifest,
            "signature_base64": base64.b64encode(
                signature
            ).decode("ascii")
        }).encode("utf-8")

    def verify(self, **changes):

        arguments = {
            "document": self.document,
            "submission_bytes": self.submission,
            "candidate_bytes": self.candidate_bytes,
            "manifest": self.manifest,
            "signature": self.signature
        }

        arguments.update(changes)

        return verify_approval(**arguments)

    def test_valid_approval(self):

        approval = self.encode_envelope(
            self.manifest,
            self.signature
        )

        result = load_verified_approval(
            self.document,
            self.submission,
            self.candidate_bytes,
            approval
        )

        self.assertEqual(result, self.manifest)

    def test_modified_document(self):

        modified = self.document.replace(b"22", b"18")

        with self.assertRaises(ValueError):
            self.verify(document=modified)

    def test_modified_candidate(self):

        self.candidate["minimum_age"] = 18
        self.candidate["restricted_age_group"]["minimum_age"] = 18

        validate_eligibility_policy(self.candidate)

        modified = json.dumps(
            self.candidate
        ).encode("utf-8")

        with self.assertRaises(ValueError):
            self.verify(candidate_bytes=modified)

    def test_modified_author_submission(self):

        modified = self.submission + b"\n"

        with self.assertRaises(ValueError):
            self.verify(submission_bytes=modified)

    def test_candidate_version_mismatch(self):

        self.candidate["version"] = "9.9"

        modified = json.dumps(
            self.candidate
        ).encode("utf-8")

        with self.assertRaises(ValueError):
            sign_approval(
                self.document,
                self.submission,
                modified,
                self.approver
            )

    def test_author_cannot_approve(self):

        with self.assertRaises(ValueError):
            sign_approval(
                self.document,
                self.submission,
                self.candidate_bytes,
                self.author
            )

    def test_direct_author_signature(self):

        signature = self.author.sign(
            canonical_manifest(self.manifest),
            context=APPROVAL_CONTEXT
        )

        with self.assertRaises(InvalidSignature):
            self.verify(signature=signature)

    def test_invalid_signature_context(self):

        signature = self.approver.sign(
            canonical_manifest(self.manifest),
            context=AUTHOR_CONTEXT
        )

        with self.assertRaises(InvalidSignature):
            self.verify(signature=signature)

    def test_modified_signature(self):

        modified = (
            bytes([self.signature[0] ^ 1])
            + self.signature[1:]
        )

        with self.assertRaises(InvalidSignature):
            self.verify(signature=modified)

    def test_invalid_approval_format(self):

        with self.assertRaises(ValueError):
            load_verified_approval(
                self.document,
                self.submission,
                self.candidate_bytes,
                b"{}"
            )


if __name__ == "__main__":
    unittest.main()