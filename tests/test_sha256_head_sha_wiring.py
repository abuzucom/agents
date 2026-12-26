#!/usr/bin/env python3
"""Four workflows accept a head SHA from a SHA-1 or a SHA-256 repository.

Each workflow tests the head SHA with a JavaScript pattern before any API
call. The tests read that pattern from the workflow text and run it. The
pattern uses only syntax that JavaScript and Python share.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIRECTORY = ROOT / ".github" / "workflows"
WORKFLOW_NAMES = (
    "gate-integrity.yml",
    "policy-size-report.yml",
    "quality-review-pr.yml",
    "security-review-pr.yml",
)
PATTERN_OPENER = "if (!/"
PATTERN_CLOSER = "/.test(headSha"
SHA1_HEX_LENGTH = 40
SHA256_HEX_LENGTH = 64
ACCEPTED_LENGTHS = (SHA1_HEX_LENGTH, SHA256_HEX_LENGTH)
REJECTED_LENGTHS = (
    SHA1_HEX_LENGTH - 1, SHA1_HEX_LENGTH + 1,
    SHA256_HEX_LENGTH - 1, SHA256_HEX_LENGTH + 1,
)


def read_head_sha_pattern(name: str) -> re.Pattern:
    """Return the compiled head SHA pattern of one workflow."""
    text = (WORKFLOW_DIRECTORY / name).read_text(encoding="utf-8")
    start = text.index(PATTERN_OPENER) + len(PATTERN_OPENER)
    end = text.index(PATTERN_CLOSER, start)
    return re.compile(text[start:end])


class HeadShaPatternTest(unittest.TestCase):
    """The head SHA pattern matches both full object ID lengths."""

    def test_each_workflow_has_one_pattern(self):
        for name in WORKFLOW_NAMES:
            with self.subTest(workflow=name):
                text = (WORKFLOW_DIRECTORY / name).read_text(encoding="utf-8")
                self.assertEqual(text.count(PATTERN_CLOSER), 1)

    def test_full_object_ids_pass(self):
        for name in WORKFLOW_NAMES:
            pattern = read_head_sha_pattern(name)
            for length in ACCEPTED_LENGTHS:
                with self.subTest(workflow=name, length=length):
                    self.assertTrue(pattern.search("a1" * (length // 2)))

    def test_other_lengths_fail(self):
        for name in WORKFLOW_NAMES:
            pattern = read_head_sha_pattern(name)
            for length in REJECTED_LENGTHS:
                with self.subTest(workflow=name, length=length):
                    self.assertFalse(pattern.search("a" * length))

    def test_uppercase_and_empty_fail(self):
        for name in WORKFLOW_NAMES:
            pattern = read_head_sha_pattern(name)
            with self.subTest(workflow=name):
                self.assertFalse(pattern.search("A" * SHA256_HEX_LENGTH))
                self.assertFalse(pattern.search("g" * SHA256_HEX_LENGTH))
                self.assertFalse(pattern.search(""))


if __name__ == "__main__":
    unittest.main()
