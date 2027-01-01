import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from security.application_lock import application_lock


class TestApplicationLock(unittest.TestCase):

    def setUp(self):

        temp_directory = TemporaryDirectory()
        self.addCleanup(temp_directory.cleanup)

        self.lock_path = (
            Path(temp_directory.name) / "application.lock"
        )

        patcher = patch(
            "security.application_lock.LOCK_PATH",
            self.lock_path
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_normal_lock_lifecycle(self):

        self.assertFalse(self.lock_path.exists())

        with application_lock():

            self.assertTrue(self.lock_path.exists())

            self.assertEqual(
                self.lock_path.read_text(),
                str(os.getpid())
            )

        self.assertFalse(self.lock_path.exists())

    def test_second_application_blocked(self):

        with application_lock():

            with self.assertRaises(RuntimeError):

                with application_lock():
                    self.fail("Second lock acquisition succeeded.")

            self.assertTrue(self.lock_path.exists())

        self.assertFalse(self.lock_path.exists())

    def test_exception_releases_lock(self):

        with self.assertRaises(ValueError):

            with application_lock():
                raise ValueError("Simulated application failure.")

        self.assertFalse(self.lock_path.exists())

    def test_existing_stale_lock(self):

        self.lock_path.write_text(
            "12345",
            encoding="utf-8"
        )

        with self.assertRaises(RuntimeError):

            with application_lock():
                self.fail("Existing lock was bypassed.")

        self.assertEqual(
            self.lock_path.read_text(),
            "12345"
        )


if __name__ == "__main__":
    unittest.main()