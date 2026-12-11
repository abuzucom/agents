#!/usr/bin/env python3
"""Pin the restart write and the removal notice for the disclosure source file.

A compact `SessionStart` event can fire before the new summary reaches the
transcript. The last summary there then belongs to the previous compaction.
A passing disclosure of that summary marks it as old. The hook then writes no
file and names none. The Stop check writes the file on its first block.

A platform without `dir_fd` support in `os.unlink` cannot remove the file
link-safely. The Stop check then prints a notice that names the file.
"""
import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

from tests.test_compaction_disclosure_divergence import (
    REPO_ROOT, SOURCE_FILE_NAME, DivergenceCase)
from tests.test_compaction_disclosure_mismatch import disclosure_text
from tests.test_compaction_disclosure_stop import (
    BOUNDARY, SUMMARY_TEXT, assistant, load_hook, summary)

PENDING_NOTE_TEXT = "The Stop check writes the disclosure source file on its first block."
WRITTEN_NOTE_TEXT = "The hook wrote the exact disclosure block"
REMOVAL_NOTICE_TEXT = "disclosure source file not removed"


class RestartWriteTest(DivergenceCase):
    """A restart that sees only an already disclosed summary writes no file."""

    def restart_context(self, entries: list) -> str:
        """Run one compact SessionStart over `entries` and return its context."""
        output = self.run_claude({"hook_event_name": "SessionStart", "source": "compact",
                                  "transcript_path": self.transcript(entries)})
        return output["hookSpecificOutput"]["additionalContext"]

    def test_disclosed_summary_skips_restart_write(self):
        context = self.restart_context([BOUNDARY, summary(),
                                        assistant(disclosure_text(SUMMARY_TEXT))])
        self.assertNotIn(WRITTEN_NOTE_TEXT, context)
        self.assertNotIn(SOURCE_FILE_NAME, context)
        self.assertIn(PENDING_NOTE_TEXT, context)
        self.assertFalse((self.session_path / SOURCE_FILE_NAME).exists())

    def test_undisclosed_summary_still_written(self):
        context = self.restart_context([BOUNDARY, summary(), assistant("resumed")])
        self.assertIn(WRITTEN_NOTE_TEXT, context)
        self.assertTrue((self.session_path / SOURCE_FILE_NAME).is_file())


class RemovalNoticeTest(DivergenceCase):
    """A platform without dir_fd unlink names a leftover source file."""

    def remove_without_dir_fd_unlink(self, project_dir: str = str(REPO_ROOT)) -> str:
        """Run the removal with `os.unlink` absent from `supports_dir_fd`."""
        hook = load_hook()
        reduced = {function for function in os.supports_dir_fd if function is not os.unlink}
        payload = {"cwd": project_dir, "session_id": self.session_id}
        captured = io.StringIO()
        with patch.object(os, "supports_dir_fd", reduced), \
                patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": project_dir}), \
                contextlib.redirect_stderr(captured):
            hook.remove_disclosure_source(payload)
        return captured.getvalue()

    def test_unresolved_root_prints_notice(self):
        with tempfile.TemporaryDirectory() as foreign_dir:
            notice = self.remove_without_dir_fd_unlink(foreign_dir)
        self.assertIn(REMOVAL_NOTICE_TEXT, notice)
        self.assertIn("ValueError", notice)

    def test_leftover_source_prints_notice(self):
        self.blocked_reason([BOUNDARY, summary(), assistant("resumed")])
        notice = self.remove_without_dir_fd_unlink()
        self.assertIn(REMOVAL_NOTICE_TEXT, notice)
        self.assertIn(SOURCE_FILE_NAME, notice)
        self.assertTrue((self.session_path / SOURCE_FILE_NAME).is_file())

    def test_absent_source_prints_nothing(self):
        self.assertEqual(self.remove_without_dir_fd_unlink(), "")


if __name__ == "__main__":
    unittest.main()
