import base64
import json
import unittest

from types import SimpleNamespace
from unittest.mock import Mock, patch

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)

from policy_management.submission import sign_submission
from policy_management.extract_policy import extract_policy


class TestPolicyExtraction(unittest.TestCase):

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
            b"Document reference: POL-001\n"
            b"Version: 1.1\n"
            b"Applicants must be at least 22 years old."
        )

        self.manifest, self.signature = sign_submission(
            self.document,
            self.author
        )

        self.submission = self.encode_submission(self.signature)

        self.rules = {
            "minimum_age": 22,
            "minimum_licence_months": 12,
            "restricted_age_group": {
                "minimum_age": 22,
                "maximum_age": 24,
                "max_engine_capacity_cc": 1600,
                "max_electric_power_kw": 150
            }
        }

        self.client = Mock()
        self.set_model_response()

    def encode_submission(self, signature):

        return json.dumps({
            "manifest": self.manifest,
            "signature_base64": base64.b64encode(
                signature
            ).decode("ascii")
        }).encode("utf-8")

    def set_model_response(
        self,
        finish_reason="stop",
        refusal=None
    ):

        message = SimpleNamespace(
            content=json.dumps(self.rules),
            refusal=refusal
        )

        choice = SimpleNamespace(
            finish_reason=finish_reason,
            message=message
        )

        self.client.chat.completions.create.return_value = (
            SimpleNamespace(choices=[choice])
        )

    def run_extraction(self):

        return extract_policy(
            self.client,
            self.document,
            self.submission
        )

    def test_valid_extraction(self):

        policy = self.run_extraction()

        self.assertEqual(policy["policy_id"], "POL-001")
        self.assertEqual(policy["version"], "1.1")
        self.assertEqual(policy["minimum_age"], 22)

        self.assertEqual(
            policy["restricted_age_group"],
            self.rules["restricted_age_group"]
        )

        self.client.chat.completions.create.assert_called_once()

        arguments = (
            self.client.chat.completions.create.call_args.kwargs
        )

        self.assertNotIn("tools", arguments)
        self.assertFalse(arguments["store"])

    def test_modified_document_not_sent(self):

        self.document = self.document.replace(b"22", b"18")

        with self.assertRaises(ValueError):
            self.run_extraction()

        self.client.chat.completions.create.assert_not_called()

    def test_invalid_signature_not_sent(self):

        modified = (
            bytes([self.signature[0] ^ 1])
            + self.signature[1:]
        )

        self.submission = self.encode_submission(modified)

        with self.assertRaises(InvalidSignature):
            self.run_extraction()

        self.client.chat.completions.create.assert_not_called()

    def test_missing_value(self):

        self.rules["minimum_age"] = None
        self.set_model_response()

        with self.assertRaises(ValueError):
            self.run_extraction()

    def test_inconsistent_minimum_age(self):

        self.rules["restricted_age_group"]["minimum_age"] = 21
        self.set_model_response()

        with self.assertRaises(ValueError):
            self.run_extraction()

    def test_invalid_numeric_value(self):

        self.rules["minimum_licence_months"] = -12
        self.set_model_response()

        with self.assertRaises(ValueError):
            self.run_extraction()

    def test_model_cannot_override_policy_id(self):

        self.rules["policy_id"] = "POL-999"
        self.set_model_response()

        with self.assertRaises(ValueError):
            self.run_extraction()

    def test_model_cannot_override_version(self):

        self.rules["version"] = "9.9"
        self.set_model_response()

        with self.assertRaises(ValueError):
            self.run_extraction()

    def test_model_refusal(self):

        self.set_model_response(refusal="Unable to extract.")

        with self.assertRaises(ValueError):
            self.run_extraction()

    def test_incomplete_response(self):

        self.set_model_response(finish_reason="length")

        with self.assertRaises(ValueError):
            self.run_extraction()


if __name__ == "__main__":
    unittest.main()