#!/usr/bin/env python3
"""Every assembled policy input checks out with LF line endings.

A CRLF checkout adds one byte per line. The assembled policy sits close to
its byte limit, so a CRLF input pushes it over the limit on Windows and the
policy loader then refuses to load.
"""
import importlib.util
import subprocess
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
SYNC_SCRIPT = REPOSITORY_ROOT / "scripts" / "sync.py"
CANONICAL_POLICY = "AGENTS.md"
LF_VALUE = "lf"
CHECK_ATTR_FIELDS = 3


def load_sync_module():
    """Load scripts/sync.py for its policy input lists."""
    spec = importlib.util.spec_from_file_location("sync_policy_inputs", SYNC_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def eol_values(paths: list) -> dict:
    """Return the eol attribute that Git resolves for each path."""
    result = subprocess.run(
        ["git", "check-attr", "-z", "eol", "--", *paths],
        cwd=REPOSITORY_ROOT, capture_output=True, check=False)
    if result.returncode != 0:
        raise AssertionError(result.stderr.decode("utf-8", errors="replace"))
    fields = result.stdout.decode("utf-8").split("\0")
    values = {}
    for index in range(0, len(fields) - CHECK_ATTR_FIELDS + 1, CHECK_ATTR_FIELDS):
        path, _attribute, value = fields[index:index + CHECK_ATTR_FIELDS]
        values[path] = value
    return values


class PolicyInputLineEndingTest(unittest.TestCase):
    """Each file the policy assembly reads resolves to eol=lf."""

    def test_policy_inputs_use_lf(self) -> None:
        sync = load_sync_module()
        inputs = [CANONICAL_POLICY, *sync.ADOPTER_POLICY_FILES, *sync.SOURCE_ONLY_POLICY_FILES]
        values = eol_values(inputs)
        not_lf = [path for path in inputs if values.get(path) != LF_VALUE]
        self.assertEqual(not_lf, [])


if __name__ == "__main__":
    unittest.main()
