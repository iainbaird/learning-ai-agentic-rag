import os

from argparse import ArgumentParser
from pathlib import Path
from tempfile import NamedTemporaryFile

from security.application_lock import application_lock
from security import active_policy as active

from policy_management.approval import load_verified_approval


MANAGEMENT_DIR = Path(__file__).resolve().parent

PENDING_DIR = MANAGEMENT_DIR / "pending"
BASELINE_DIR = MANAGEMENT_DIR / "baseline"


def version_number(version):

    return tuple(int(part) for part in version.split("."))


def atomic_write(path, content):

    temporary_path = None

    try:
        with NamedTemporaryFile(
            dir=path.parent,
            delete=False
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            temporary_file.write(content)
            temporary_file.flush()

            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, path)

    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def activate_policy(provision=False):

    with application_lock():

        if active.ACTIVATION_MARKER.exists():
            raise RuntimeError(
                "Interrupted activation requires recovery."
            )

        directory = BASELINE_DIR if provision else PENDING_DIR

        document = (directory / "eligibility.txt").read_bytes()

        submission = (
            directory / "author_submission.json"
        ).read_bytes()

        candidate = (
            directory / "eligibility_policy.json"
        ).read_bytes()

        approval = (
            directory / "approver_approval.json"
        ).read_bytes()

        manifest = load_verified_approval(
            document,
            submission,
            candidate,
            approval
        )

        if provision:

            if (
                active.ACTIVE_SUBMISSION_PATH.exists()
                or active.ACTIVE_APPROVAL_PATH.exists()
            ):
                raise ValueError(
                    "Initial policy has already been provisioned."
                )

            if (
                active.ACTIVE_DOCUMENT_PATH.read_bytes() != document
                or active.ACTIVE_POLICY_PATH.read_bytes() != candidate
            ):
                raise ValueError(
                    "Existing active policy differs from baseline."
                )

            updates = [
                (active.ACTIVE_SUBMISSION_PATH, submission),
                (active.ACTIVE_APPROVAL_PATH, approval)
            ]

        else:

            current = active.validate_active_policy()

            if manifest["policy_id"] != current["policy_id"]:
                raise ValueError("Policy identifier mismatch.")

            if version_number(manifest["version"]) <= version_number(
                current["version"]
            ):
                raise ValueError("Policy replay or rollback rejected.")

            updates = [
                (active.ACTIVE_DOCUMENT_PATH, document),
                (active.ACTIVE_POLICY_PATH, candidate),
                (active.ACTIVE_SUBMISSION_PATH, submission),
                (active.ACTIVE_APPROVAL_PATH, approval)
            ]

        with active.ACTIVATION_MARKER.open(
            "x", encoding="utf-8"
        ) as marker:

            marker.write(manifest["version"])
            marker.flush()

            os.fsync(marker.fileno())

        for path, content in updates:
            atomic_write(path, content)

        verified = active.verify_active_files()

        if verified != manifest:
            raise ValueError("Final activation verification failed.")

        active.ACTIVATION_MARKER.unlink()

        return verified


def main():

    parser = ArgumentParser()

    parser.add_argument(
        "--provision",
        action="store_true",
        help="Register the existing signed policy."
    )

    args = parser.parse_args()

    manifest = activate_policy(provision=args.provision)

    print("Policy activation verified.")
    print("Active policy:", manifest["policy_id"])
    print("Active version:", manifest["version"])


if __name__ == "__main__":
    main()