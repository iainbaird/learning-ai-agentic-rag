import unittest

from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)
from cryptography.exceptions import InvalidSignature


class TestPolicySignatures(unittest.TestCase):

    def setUp(self):
        self.private_key = MLDSA65PrivateKey.generate()
        self.public_key = self.private_key.public_key()

        self.policy = b"Minimum leasing age is 21."
        self.signature = self.private_key.sign(self.policy)

    def test_valid_signature(self):
        self.public_key.verify(self.signature, self.policy)

    def test_modified_policy(self):
        modified_policy = b"Minimum leasing age is 18."

        with self.assertRaises(InvalidSignature):
            self.public_key.verify(
                self.signature, modified_policy
            )

    def test_unauthorised_signer(self):
        unauthorised_key = MLDSA65PrivateKey.generate()
        unauthorised_signature = unauthorised_key.sign(self.policy)

        with self.assertRaises(InvalidSignature):
            self.public_key.verify(
                unauthorised_signature, self.policy
            )


if __name__ == "__main__":
    unittest.main()