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
    sign_submission,
    verify_submission,
    load_verified_submission
)


class TestPolicySubmission(unittest.TestCase):

    def setUp(self):

        self.author = MLDSA65PrivateKey.generate()
        self.approver = MLDSA65PrivateKey.generate()

        patcher = patch(
            "policy_management.submission.load_trusted_keys",
            return_value={
                "author": self.author.public_key(),
                "approver": self.approver.public_key()
            }
        )

        patcher.start()
        self.addCleanup(patcher.stop)

        self.document = (
            b"Vehicle Leasing Eligibility Policy\n\n"
            b"Document reference: POL-001\n"
            b"Version: 1.1\n\n"
            b"Applicants must be at least 22 years old."
        )

        self.manifest, self.signature = sign_submission(
            self.document,
            self.author
        )

    def test_valid_submission(self):

        submission = json.dumps({
            "manifest": self.manifest,
            "signature_base64": base64.b64encode(
                self.signature
            ).decode("ascii")
        }).encode("utf-8")

        manifest, signature = load_verified_submission(
            self.document,
            submission
        )

        self.assertEqual(manifest, self.manifest)
        self.assertEqual(signature, self.signature)

    def test_modified_document(self):

        modified = self.document.replace(b"22", b"18")

        with self.assertRaises(ValueError):
            verify_submission(
                modified,
                self.manifest,
                self.signature
            )

    def test_modified_manifest(self):

        modified = self.manifest.copy()
        modified["version"] = "2.0"

        with self.assertRaises(ValueError):
            verify_submission(
                self.document,
                modified,
                self.signature
            )

    def test_unauthorised_signer(self):

        unauthorised_key = MLDSA65PrivateKey.generate()

        with self.assertRaises(ValueError):
            sign_submission(
                self.document,
                unauthorised_key
            )

    def test_approver_cannot_submit(self):

        with self.assertRaises(ValueError):
            sign_submission(
                self.document,
                self.approver
            )

    def test_direct_approver_signature(self):

        signature = self.approver.sign(
            canonical_manifest(self.manifest),
            context=AUTHOR_CONTEXT
        )

        with self.assertRaises(InvalidSignature):
            verify_submission(
                self.document,
                self.manifest,
                signature
            )

    def test_modified_signature(self):

        modified = (
            bytes([self.signature[0] ^ 1])
            + self.signature[1:]
        )

        with self.assertRaises(InvalidSignature):
            verify_submission(
                self.document,
                self.manifest,
                modified
            )

    def test_invalid_signature_context(self):

        signature = self.author.sign(
            canonical_manifest(self.manifest),
            context=b"vehicle-leasing:policy-approval:v1"
        )

        with self.assertRaises(InvalidSignature):
            verify_submission(
                self.document,
                self.manifest,
                signature
            )

    def test_missing_fields(self):

        with self.assertRaises(ValueError):
            load_verified_submission(
                self.document,
                b"{}"
            )

    def test_duplicate_json_fields(self):

        submission = (
            b'{"manifest": {}, "manifest": {}, '
            b'"signature_base64": ""}'
        )

        with self.assertRaises(ValueError):
            load_verified_submission(
                self.document,
                submission
            )

    def test_invalid_base64(self):

        submission = json.dumps({
            "manifest": self.manifest,
            "signature_base64": "!!!invalid!!!"
        }).encode("utf-8")

        with self.assertRaises(ValueError):
            load_verified_submission(
                self.document,
                submission
            )


if __name__ == "__main__":
    unittest.main()