#!/usr/bin/env python3
"""Pin the session id in the disclosure source removal notice.

A failed removal prints a notice that names the leftover file. The notice
carries the real session id so a person can delete that exact file.
"""
import contextlib
import io
import os
import unittest
from unittest.mock import patch

from tests.test_compaction_disclosure_divergence import (
    REPO_ROOT, SOURCE_FILE_NAME, DivergenceCase)
from tests.test_compaction_disclosure_stop import load_hook

SESSION_PLACEHOLDER = "<session id>"


class RemovalNoticeSessionTest(DivergenceCase):
    """The removal notice names the leftover file with the real session id."""

    def remove_source(self) -> str:
        """Run the removal for this session and return its stderr text."""
        hook = load_hook()
        payload = {"cwd": str(REPO_ROOT), "session_id": self.session_id}
        captured = io.StringIO()
        with patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(REPO_ROOT)}), \
                contextlib.redirect_stderr(captured):
            hook.remove_disclosure_source(payload)
        return captured.getvalue()

    def test_failed_unlink_names_session(self):
        blocker = self.session_path / SOURCE_FILE_NAME
        blocker.mkdir(parents=True)
        self.addCleanup(blocker.rmdir)
        notice = self.remove_source()
        self.assertIn(f".scratch/{self.session_id}/{SOURCE_FILE_NAME}", notice)
        self.assertNotIn(SESSION_PLACEHOLDER, notice)


if __name__ == "__main__":
    unittest.main()
