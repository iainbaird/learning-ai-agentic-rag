import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA44PrivateKey,
    MLDSA65PrivateKey
)

from policy_management.key_registry import load_trusted_keys


class TestKeyRegistry(unittest.TestCase):

    def setUp(self):
        temp_directory = TemporaryDirectory()
        self.addCleanup(temp_directory.cleanup)

        self.key_dir = Path(temp_directory.name)

        patcher = patch(
            "policy_management.key_registry.TRUSTED_KEY_DIR",
            self.key_dir
        )

        patcher.start()
        self.addCleanup(patcher.stop)

        self.author_key = (
            MLDSA65PrivateKey.generate().public_key()
        )

        self.approver_key = (
            MLDSA65PrivateKey.generate().public_key()
        )

        self.write_key("author", self.author_key)
        self.write_key("approver", self.approver_key)

    def write_key(self, role, public_key):
        key_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        path = self.key_dir / f"{role}_public.pem"
        path.write_bytes(key_bytes)

    def test_valid_keys(self):
        keys = load_trusted_keys()

        self.assertEqual(
            set(keys),
            {"author", "approver"}
        )

        self.assertEqual(
            keys["author"].public_bytes_raw(),
            self.author_key.public_bytes_raw()
        )

        self.assertEqual(
            keys["approver"].public_bytes_raw(),
            self.approver_key.public_bytes_raw()
        )

    def test_missing_key(self):
        (self.key_dir / "author_public.pem").unlink()

        with self.assertRaises(FileNotFoundError):
            load_trusted_keys()

    def test_corrupted_key(self):
        path = self.key_dir / "author_public.pem"
        path.write_bytes(b"Invalid public key")

        with self.assertRaises(ValueError):
            load_trusted_keys()

    def test_invalid_algorithm(self):
        alternative_key = (
            MLDSA44PrivateKey.generate().public_key()
        )

        self.write_key("author", alternative_key)

        with self.assertRaises(ValueError):
            load_trusted_keys()

    def test_duplicate_keys(self):
        self.write_key("approver", self.author_key)

        with self.assertRaises(ValueError):
            load_trusted_keys()

    def test_immutable_registry(self):
        keys = load_trusted_keys()

        with self.assertRaises(TypeError):
            keys["author"] = self.approver_key


if __name__ == "__main__":
    unittest.main()