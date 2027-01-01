from pathlib import Path
from types import MappingProxyType

from cryptography.hazmat.primitives.serialization import (
    load_pem_public_key
)
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PublicKey
)


TRUSTED_KEY_DIR = Path(__file__).resolve().parent / "trusted_keys"

KEY_FILES = MappingProxyType({
    "author": "author_public.pem",
    "approver": "approver_public.pem"
})


def load_trusted_keys():

    trusted_keys = {}

    for role, filename in KEY_FILES.items():

        key_path = TRUSTED_KEY_DIR / filename
        public_key = load_pem_public_key(key_path.read_bytes())

        if not isinstance(public_key, MLDSA65PublicKey):
            raise ValueError(
                f"Invalid cryptographic algorithm for {role}."
            )

        trusted_keys[role] = public_key

    if (
        trusted_keys["author"].public_bytes_raw()
        == trusted_keys["approver"].public_bytes_raw()
    ):
        raise ValueError(
            "Author and approver must have independent keys."
        )

    return MappingProxyType(trusted_keys)