#!/usr/bin/env python3
"""Pin the Codex Stop check for review comment reads.

Codex passes the final reply in `last_assistant_message` and the rollout
path in `transcript_path`. Shell calls appear as `function_call` response
items and their output as `function_call_output` items.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_check_review_reads import (
    CITED_LINE, CITED_PATH, COMPLETE_REPLY, HOOK_PATH, HOOK_TIMEOUT_SECONDS, INLINE_FETCH,
    ISSUE_FETCH, REPO_ROOT, REVIEWS_FETCH, default_reviews)


def rollout_line(kind: str, payload: dict) -> dict:
    """Return one rollout line."""
    return {"timestamp": "2026-12-08T00:00:00Z", "type": kind, "payload": payload}


def user_message(text: str) -> dict:
    """Return one user message response item."""
    return rollout_line("response_item", {"type": "message", "role": "user", "content": [
        {"type": "input_text", "text": text}]})


def shell(call_id: str, command: str, output: str) -> list:
    """Return one shell function call and its output."""
    arguments = json.dumps({"command": ["bash", "-lc", command]})
    return [rollout_line("response_item", {"type": "function_call", "name": "shell",
                                           "arguments": arguments, "call_id": call_id}),
            rollout_line("response_item", {"type": "function_call_output",
                                           "call_id": call_id, "output": output})]


def codex_fetches() -> list:
    """Return complete fetches of all three review surfaces."""
    return (shell("c1", ISSUE_FETCH, "[]")
            + shell("c2", REVIEWS_FETCH, json.dumps(default_reviews()))
            + shell("c3", INLINE_FETCH, "[]"))


def codex_read() -> list:
    """Return one sed read that covers the cited line."""
    window = f"sed -n '{CITED_LINE - 2},{CITED_LINE + 2}p' {CITED_PATH}"
    return shell("c4", window, "assert result")


class CodexReviewReadTest(unittest.TestCase):
    """Codex rollouts that report on reviews."""

    def run_stop(self, lines: list, message: str) -> dict:
        """Return the parsed hook output, or an empty dict for no output."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "rollout.jsonl"
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        payload = {"hook_event_name": "Stop", "cwd": str(REPO_ROOT), "stop_hook_active": False,
                   "transcript_path": str(path), "last_assistant_message": message}
        result = subprocess.run(
            [sys.executable, str(HOOK_PATH), "--client", "codex"],
            input=json.dumps(payload), capture_output=True, text=True,
            timeout=HOOK_TIMEOUT_SECONDS, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def test_codex_unfetched_report_blocks(self):
        output = self.run_stop([user_message("Summarize the reviews.")], COMPLETE_REPLY)
        self.assertEqual(output.get("decision"), "block", output)
        self.assertIn("fetch", output["reason"].lower())

    def test_codex_complete_report_passes(self):
        lines = [user_message("Summarize the reviews.")] + codex_fetches() + codex_read()
        self.assertEqual(self.run_stop(lines, COMPLETE_REPLY), {})

    def test_codex_dropped_section_blocks(self):
        lines = [user_message("Summarize the reviews.")] + codex_fetches() + codex_read()
        partial = COMPLETE_REPLY.replace("Missing tests", "Test strictness")
        output = self.run_stop(lines, partial)
        self.assertEqual(output.get("decision"), "block", output)
        self.assertIn("section", output["reason"].lower())

    def test_codex_unread_cited_line_blocks(self):
        lines = [user_message("Summarize the reviews.")] + codex_fetches()
        output = self.run_stop(lines, COMPLETE_REPLY)
        self.assertEqual(output.get("decision"), "block", output)
        self.assertIn("read", output["reason"].lower())


if __name__ == "__main__":
    unittest.main()
