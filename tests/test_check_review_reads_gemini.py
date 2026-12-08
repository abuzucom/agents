#!/usr/bin/env python3
"""Pin the Gemini review read check.

Gemini hooks see no transcript. The `BeforeTool` event records review fetch
commands and file reads in the session scratch folder. The `AfterAgent`
event checks the final response against that record. Gemini runs only the
fetch and cited read checks.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_check_review_reads import (
    CITED_LINE, CITED_PATH, COMPLETE_REPLY, HOOK_PATH, HOOK_TIMEOUT_SECONDS, INLINE_FETCH,
    ISSUE_FETCH, REVIEWS_FETCH)

SESSION_ID = "gemini-session-1"
RECORD_NAME = "review-reads.jsonl"
SUPPORTED = (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
             and os.open in os.supports_dir_fd)


@unittest.skipUnless(SUPPORTED, "the session record needs link-safe directory opens")
class GeminiReviewReadTest(unittest.TestCase):
    """Gemini sessions that report on reviews."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / ".git").mkdir()

    def send(self, payload: dict) -> dict:
        """Send one Gemini event and return the parsed output."""
        payload = {"session_id": SESSION_ID, "cwd": str(self.root), **payload}
        result = subprocess.run(
            [sys.executable, str(HOOK_PATH), "--client", "gemini"],
            input=json.dumps(payload), capture_output=True, text=True,
            timeout=HOOK_TIMEOUT_SECONDS, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def record_shell(self, command: str) -> None:
        """Record one shell call and assert the hook allows it."""
        output = self.send({"hook_event_name": "BeforeTool", "tool_name": "run_shell_command",
                            "tool_input": {"command": command}})
        self.assertNotEqual(output.get("decision"), "deny", output)

    def record_read(self) -> None:
        """Record one read_file call that covers the cited line."""
        self.send({"hook_event_name": "BeforeTool", "tool_name": "read_file",
                   "tool_input": {"absolute_path": str(self.root / CITED_PATH),
                                  "offset": CITED_LINE - 5, "limit": 10}})

    def after_agent(self, response: str) -> dict:
        """Send one AfterAgent event with `response`."""
        return self.send({"hook_event_name": "AfterAgent", "prompt_response": response,
                          "stop_hook_active": False})

    def test_gemini_unfetched_report_denies(self):
        output = self.after_agent(COMPLETE_REPLY)
        self.assertEqual(output.get("decision"), "deny", output)
        self.assertIn("fetch", output["reason"].lower())

    def test_gemini_complete_report_passes(self):
        for command in (ISSUE_FETCH, REVIEWS_FETCH, INLINE_FETCH):
            self.record_shell(command)
        self.record_read()
        self.assertEqual(self.after_agent(COMPLETE_REPLY), {})
        self.assertTrue((self.root / ".scratch" / SESSION_ID / RECORD_NAME).is_file())

    def test_gemini_unread_cited_line_denies(self):
        for command in (ISSUE_FETCH, REVIEWS_FETCH, INLINE_FETCH):
            self.record_shell(command)
        output = self.after_agent(COMPLETE_REPLY)
        self.assertEqual(output.get("decision"), "deny", output)
        self.assertIn("read", output["reason"].lower())


if __name__ == "__main__":
    unittest.main()
