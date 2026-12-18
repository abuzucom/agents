#!/usr/bin/env python3
"""A failed policy sync names its reason and the recovery step."""
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sync

COPY_NAME = "COPY.md"
# A small cap keeps the synthetic policy tiny while still exceeding it.
SMALL_POLICY_LIMIT = 16
SIZE_REASON = "assembled policy exceeds the policy size limit"
SIZE_RECOVERY = "python scripts/check_policy_size.py"


class SyncErrorReasonTest(unittest.TestCase):
    """Run sync_copies against an isolated synthetic repository."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "docs" / "agent-policy").mkdir(parents=True)
        for relative_name in sync.SUPPORTING_POLICY_FILES:
            (self.root / relative_name).write_text("detail\n", encoding="utf-8")
        (self.root / sync.SOURCE).write_text("source policy\n", encoding="utf-8")
        self.target = self.root / COPY_NAME

    def run_sync(self, check_only: bool = False) -> tuple[int, str]:
        """Run the public copy path and return its exit code and stderr."""
        script = self.root / "scripts" / "sync.py"
        stderr = StringIO()
        with mock.patch.object(sync, "__file__", str(script)), \
                mock.patch.object(sync, "COPIES", [COPY_NAME]), \
                mock.patch.object(sync, "MAX_POLICY_BYTES", SMALL_POLICY_LIMIT), \
                redirect_stdout(StringIO()), redirect_stderr(stderr):
            code = sync.sync_copies(check_only=check_only)
        return code, stderr.getvalue()

    def test_size_failure_names_reason(self):
        code, stderr = self.run_sync()
        self.assertEqual(code, 1)
        self.assertIn(COPY_NAME, stderr)
        self.assertIn(SIZE_REASON, stderr)
        self.assertIn(SIZE_RECOVERY, stderr)
        self.assertFalse(self.target.exists())

    def test_size_failure_fails_check(self):
        code, stderr = self.run_sync(check_only=True)
        self.assertEqual(code, 1)
        self.assertIn(SIZE_REASON, stderr)
        self.assertIn(SIZE_RECOVERY, stderr)

    def test_unsafe_target_names_reason(self):
        self.target.mkdir()
        code, stderr = self.run_sync()
        self.assertEqual(code, 1)
        self.assertIn(COPY_NAME, stderr)
        self.assertIn("path is not a regular file", stderr)


if __name__ == "__main__":
    unittest.main()
