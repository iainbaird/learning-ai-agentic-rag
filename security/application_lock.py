import os

from pathlib import Path
from contextlib import contextmanager


LOCK_PATH = (
    Path(__file__).resolve().parent.parent
    / "policies"
    / ".application.lock"
)


@contextmanager
def application_lock():

    try:
        lock_file = LOCK_PATH.open("x", encoding="utf-8")

    except FileExistsError as error:
        raise RuntimeError(
            "Application or policy activation is already running, "
            "or an unresolved lock exists."
        ) from error

    with lock_file:
        lock_file.write(str(os.getpid()))

    try:
        yield

    finally:
        LOCK_PATH.unlink()