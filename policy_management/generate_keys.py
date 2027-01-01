from pathlib import Path
from getpass import getpass

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PRIVATE_KEY_DIR = PROJECT_ROOT.parent / "policy-signing"
PUBLIC_KEY_DIR = PROJECT_ROOT / "policy_management" / "trusted_keys"

ROLES = ("author", "approver")


def get_passphrase(role):
    passphrase = getpass(f"Enter {role} private key passphrase: ")
    confirmation = getpass("Confirm passphrase: ")

    if len(passphrase) < 16:
        raise ValueError("Use at least 16 characters.")

    if passphrase != confirmation:
        raise ValueError("Passphrases do not match.")

    return passphrase.encode("utf-8")


def generate_key_pair(role, passphrase):

    private_key = MLDSA65PrivateKey.generate()
    public_key = private_key.public_key()

    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(
            passphrase
        )
    )

    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    private_path = PRIVATE_KEY_DIR / f"{role}_private.pem"
    public_path = PUBLIC_KEY_DIR / f"{role}_public.pem"

    with private_path.open("xb") as file:
        file.write(private_bytes)

    with public_path.open("xb") as file:
        file.write(public_bytes)

    print(f"{role.capitalize()} key pair generated successfully.")


def main():

    if not PRIVATE_KEY_DIR.is_dir():
        raise FileNotFoundError("Private key directory not found.")

    PUBLIC_KEY_DIR.mkdir(exist_ok=True)

    for role in ROLES:
        private_path = PRIVATE_KEY_DIR / f"{role}_private.pem"
        public_path = PUBLIC_KEY_DIR / f"{role}_public.pem"

        if private_path.exists() or public_path.exists():
            raise FileExistsError(
                f"Existing {role} key detected. Generation aborted."
            )

    author_passphrase = get_passphrase("author")
    approver_passphrase = get_passphrase("approver")

    if author_passphrase == approver_passphrase:
        raise ValueError("Author and approver must use different passphrases.")

    generate_key_pair("author", author_passphrase)
    generate_key_pair("approver", approver_passphrase)


if __name__ == "__main__":
    main()