#!/usr/bin/env python3
"""Check the size bound on the tag list that latest-stable reads."""
import subprocess
import sys
import unittest

from tests.test_release_check_tag import RELEASE_PATH, load_release
from tests.shard_guard_timeout import read_guard_timeout_seconds

TIMEOUT_SECONDS = read_guard_timeout_seconds()
STABLE_TAG = "v1.2.3\n"


def run_latest_stable(stdin_text: str) -> subprocess.CompletedProcess:
    """Run the latest-stable subcommand with the given standard input."""
    return subprocess.run(
        [sys.executable, str(RELEASE_PATH), "latest-stable"],
        input=stdin_text, capture_output=True, text=True,
        timeout=TIMEOUT_SECONDS, check=False)


class TagListBoundTest(unittest.TestCase):
    """latest-stable refuses a tag list above MAX_TAG_LIST_CHARACTERS."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.limit = load_release().MAX_TAG_LIST_CHARACTERS

    def pad_to(self, length: int) -> str:
        """Return a list of one stable tag padded with blank lines to a length."""
        return STABLE_TAG + "\n" * (length - len(STABLE_TAG))

    def test_list_at_limit_accepted(self) -> None:
        result = run_latest_stable(self.pad_to(self.limit))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, STABLE_TAG)

    def test_list_over_limit_refused(self) -> None:
        result = run_latest_stable(self.pad_to(self.limit + 1))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("exceeds the size limit", result.stderr)


if __name__ == "__main__":
    unittest.main()
