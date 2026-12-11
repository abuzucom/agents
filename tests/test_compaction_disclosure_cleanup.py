#!/usr/bin/env python3
"""Pin the lifetime of the compaction disclosure source file.

The Claude Stop check writes `.scratch/<session id>/compaction-disclosure.txt`
with a copy of the compaction summary. A passing disclosure ends the use of
that copy. The Stop check then removes the file. A blocked Stop keeps it for
the next copy attempt.
"""
import unittest

from tests.test_compaction_disclosure_divergence import (
    SOURCE_FILE_NAME, DivergenceCase)
from tests.test_compaction_disclosure_mismatch import disclosure_text
from tests.test_compaction_disclosure_stop import (
    BOUNDARY, SUMMARY_TEXT, assistant, summary)


class SourceFileLifetimeTest(DivergenceCase):
    """A passing Stop removes the source file. A blocked Stop keeps it."""

    def source_path(self):
        """Return the disclosure source file path for this session."""
        return self.session_path / SOURCE_FILE_NAME

    def test_passing_stop_removes_source(self):
        entries = [BOUNDARY, summary(), assistant("resumed")]
        self.blocked_reason(entries)
        self.assertTrue(self.source_path().is_file())
        self.assertPasses(self.stop([*entries, assistant(disclosure_text(SUMMARY_TEXT))]))
        self.assertFalse(self.source_path().exists())

    def test_blocked_stop_keeps_source(self):
        entries = [BOUNDARY, summary(), assistant("resumed")]
        self.blocked_reason(entries)
        self.blocked_reason([*entries, assistant("still no block")])
        self.assertTrue(self.source_path().is_file())

    def test_pass_without_source_succeeds(self):
        self.assertPasses(self.stop([BOUNDARY, summary(),
                                     assistant(disclosure_text(SUMMARY_TEXT))]))
        self.assertFalse(self.source_path().exists())

    def test_pass_with_empty_folder(self):
        self.session_path.mkdir(parents=True)
        self.assertPasses(self.stop([BOUNDARY, summary(),
                                     assistant(disclosure_text(SUMMARY_TEXT))]))


class SourceFileFailureTest(DivergenceCase):
    """A failed write or removal never blocks the turn or names a missing file."""

    def occupy_session_path(self):
        """Put a regular file where the session folder belongs."""
        self.session_path.parent.mkdir(exist_ok=True)
        self.session_path.write_text("not a folder", encoding="utf-8")
        self.addCleanup(self.session_path.unlink)

    def test_failed_write_omits_path(self):
        self.occupy_session_path()
        output = self.stop([BOUNDARY, summary(), assistant("resumed")])
        self.assertBlocks(output)
        self.assertNotIn(SOURCE_FILE_NAME, output["reason"])

    def test_failed_open_still_passes(self):
        self.occupy_session_path()
        self.assertPasses(self.stop([BOUNDARY, summary(),
                                     assistant(disclosure_text(SUMMARY_TEXT))]))

    def test_failed_unlink_still_passes(self):
        blocker = self.session_path / SOURCE_FILE_NAME
        blocker.mkdir(parents=True)
        self.addCleanup(blocker.rmdir)
        self.assertPasses(self.stop([BOUNDARY, summary(),
                                     assistant(disclosure_text(SUMMARY_TEXT))]))
        self.assertTrue(blocker.is_dir())

    def test_unreadable_compact_transcript_skips(self):
        missing = self.session_path.parent / f"{self.session_id}-missing.jsonl"
        output = self.run_claude({"hook_event_name": "SessionStart", "source": "compact",
                                  "transcript_path": str(missing)})
        context = output["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(context.startswith("COMPACTION EVENT DETECTED"))
        self.assertNotIn(SOURCE_FILE_NAME, context)


if __name__ == "__main__":
    unittest.main()
