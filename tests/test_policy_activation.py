import base64
import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)

from security import active_policy as active
from security.application_lock import application_lock

from policy_management import activate_policy as activation
from policy_management.submission import sign_submission
from policy_management.approval import sign_approval


class TestPolicyActivation(unittest.TestCase):

    def setUp(self):

        temporary_directory = TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)

        root = Path(temporary_directory.name)

        self.baseline = root / "baseline"
        self.pending = root / "pending"
        self.active_dir = root / "active"

        for directory in (
            self.baseline,
            self.pending,
            self.active_dir
        ):
            directory.mkdir()

        self.lock_path = root / "application.lock"

        self.author = MLDSA65PrivateKey.generate()
        self.approver = MLDSA65PrivateKey.generate()

        keys = {
            "author": self.author.public_key(),
            "approver": self.approver.public_key()
        }

        patchers = [
            patch.multiple(
                active,
                ACTIVE_DOCUMENT_PATH=self.active_dir / "eligibility.txt",
                ACTIVE_POLICY_PATH=self.active_dir / "policy.json",
                ACTIVE_SUBMISSION_PATH=self.active_dir / "submission.json",
                ACTIVE_APPROVAL_PATH=self.active_dir / "approval.json",
                ACTIVATION_MARKER=self.active_dir / "activation.marker"
            ),
            patch.multiple(
                activation,
                BASELINE_DIR=self.baseline,
                PENDING_DIR=self.pending
            ),
            patch(
                "security.application_lock.LOCK_PATH",
                self.lock_path
            ),
            patch(
                "policy_management.submission.load_trusted_keys",
                return_value=keys
            ),
            patch(
                "policy_management.approval.load_trusted_keys",
                return_value=keys
            )
        ]

        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

        self.create_release(self.baseline, "1.0", 21)
        self.create_release(self.pending, "1.1", 22)

        active.ACTIVE_DOCUMENT_PATH.write_bytes(
            (self.baseline / "eligibility.txt").read_bytes()
        )

        active.ACTIVE_POLICY_PATH.write_bytes(
            (self.baseline / "eligibility_policy.json").read_bytes()
        )

    def encode_envelope(self, manifest, signature):

        return json.dumps({
            "manifest": manifest,
            "signature_base64": base64.b64encode(
                signature
            ).decode("ascii")
        }).encode("utf-8")

    def create_release(self, directory, version, age):

        document = (
            f"Document reference: POL-001\n"
            f"Version: {version}\n"
            f"Applicants must be at least {age} years old."
        ).encode("utf-8")

        policy = {
            "policy_id": "POL-001",
            "version": version,
            "minimum_age": age,
            "minimum_licence_months": 12,
            "restricted_age_group": {
                "minimum_age": age,
                "maximum_age": 24,
                "max_engine_capacity_cc": 1600,
                "max_electric_power_kw": 150
            }
        }

        candidate = json.dumps(policy).encode("utf-8")

        manifest, signature = sign_submission(
            document,
            self.author
        )

        submission = self.encode_envelope(manifest, signature)

        manifest, signature = sign_approval(
            document,
            submission,
            candidate,
            self.approver
        )

        approval = self.encode_envelope(manifest, signature)

        files = {
            "eligibility.txt": document,
            "eligibility_policy.json": candidate,
            "author_submission.json": submission,
            "approver_approval.json": approval
        }

        for filename, content in files.items():
            (directory / filename).write_bytes(content)

    def provision(self):
        return activation.activate_policy(provision=True)

    def test_initial_provisioning(self):

        result = self.provision()

        self.assertEqual(result["version"], "1.0")
        self.assertEqual(active.validate_active_policy()["version"], "1.0")

        self.assertFalse(active.ACTIVATION_MARKER.exists())

    def test_missing_evidence_blocks_startup(self):

        with self.assertRaises(FileNotFoundError):
            active.validate_active_policy()

    def test_successful_activation(self):

        self.provision()

        result = activation.activate_policy()

        self.assertEqual(result["version"], "1.1")
        self.assertEqual(active.validate_active_policy()["version"], "1.1")

        self.assertEqual(
            active.ACTIVE_DOCUMENT_PATH.read_bytes(),
            (self.pending / "eligibility.txt").read_bytes()
        )

        self.assertEqual(
            active.ACTIVE_POLICY_PATH.read_bytes(),
            (self.pending / "eligibility_policy.json").read_bytes()
        )

        self.assertFalse(active.ACTIVATION_MARKER.exists())

    def test_replay_rejected(self):

        self.provision()
        activation.activate_policy()

        with self.assertRaises(ValueError):
            activation.activate_policy()

    def test_rollback_rejected(self):

        self.provision()
        activation.activate_policy()

        with patch.object(activation, "PENDING_DIR", self.baseline):

            with self.assertRaises(ValueError):
                activation.activate_policy()

        self.assertEqual(active.validate_active_policy()["version"], "1.1")

    def test_modified_candidate_rejected(self):

        self.provision()

        path = self.pending / "eligibility_policy.json"

        modified = path.read_bytes().replace(
            b'"minimum_age": 22',
            b'"minimum_age": 18'
        )

        path.write_bytes(modified)

        with self.assertRaises(ValueError):
            activation.activate_policy()

        self.assertEqual(active.validate_active_policy()["version"], "1.0")
        self.assertFalse(active.ACTIVATION_MARKER.exists())

    def test_missing_approval_rejected(self):

        self.provision()

        (self.pending / "approver_approval.json").unlink()

        with self.assertRaises(FileNotFoundError):
            activation.activate_policy()

        self.assertEqual(active.validate_active_policy()["version"], "1.0")

    def test_interrupted_activation(self):

        self.provision()

        original_write = activation.atomic_write

        def interrupt(path, content):

            if path == active.ACTIVE_POLICY_PATH:
                raise OSError("Simulated activation failure.")

            original_write(path, content)

        with patch.object(
            activation,
            "atomic_write",
            side_effect=interrupt
        ):

            with self.assertRaises(OSError):
                activation.activate_policy()

        self.assertTrue(active.ACTIVATION_MARKER.exists())

        with self.assertRaises(RuntimeError):
            active.validate_active_policy()

        with self.assertRaises(RuntimeError):
            activation.activate_policy()

        self.assertFalse(self.lock_path.exists())

    def test_active_policy_tampering(self):

        self.provision()

        path = active.ACTIVE_DOCUMENT_PATH
        path.write_bytes(path.read_bytes() + b"\n")

        with self.assertRaises(ValueError):
            active.validate_active_policy()

    def test_repeated_provisioning_rejected(self):

        self.provision()

        with self.assertRaises(ValueError):
            self.provision()

    def test_baseline_mismatch(self):

        path = active.ACTIVE_DOCUMENT_PATH
        path.write_bytes(path.read_bytes() + b"\n")

        with self.assertRaises(ValueError):
            self.provision()

        self.assertFalse(active.ACTIVE_APPROVAL_PATH.exists())

    def test_activation_blocked_by_running_agent(self):

        self.provision()

        with application_lock():

            with self.assertRaises(RuntimeError):
                activation.activate_policy()

        self.assertEqual(active.validate_active_policy()["version"], "1.0")


if __name__ == "__main__":
    unittest.main()