#!/usr/bin/env python3
"""Every client that can observe a reply registers the review read check.

Claude Code and Codex run it on Stop. Gemini runs it on BeforeTool to record
fetches and reads, and on AfterAgent to check the response. Antigravity and
Pi expose no reply to repository hooks.
"""
import json
import unittest
from pathlib import Path

from tests.test_question_hook_wiring import registered_matchers

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
HOOK = "check_review_reads.py"
CLAUDE_SETTINGS = (REPOSITORY_ROOT / ".claude" / "settings.json",
                   REPOSITORY_ROOT / "hooks" / "claude-code-settings.example.json")
CODEX_HOOKS = REPOSITORY_ROOT / ".codex" / "hooks.json"
CODEX_SUFFIX = f" search {HOOK} --client codex"
GEMINI_SETTINGS = REPOSITORY_ROOT / ".gemini" / "settings.json"
GEMINI_SUFFIX = f' "$GEMINI_PROJECT_DIR" {HOOK} --client gemini'
GEMINI_EVENTS = (("AfterAgent", ""), ("BeforeTool", ".*"))


def load(path: Path) -> dict:
    """Return one parsed settings file."""
    return json.loads(path.read_text(encoding="utf-8"))


def entries_for(settings: dict, event: str, matcher: str) -> list:
    """Return the hook entries under one event and matcher."""
    return [entry for group in settings.get("hooks", {}).get(event, [])
            if group.get("matcher", "") == matcher for entry in group.get("hooks", [])]


class ReviewReadWiringTest(unittest.TestCase):
    """A check that no client registers never runs."""

    def test_claude_stop_registered(self) -> None:
        for path in CLAUDE_SETTINGS:
            with self.subTest(path=path.name):
                self.assertEqual(registered_matchers(load(path), "Stop", HOOK), {""})

    def test_claude_client_argument_present(self) -> None:
        for path in CLAUDE_SETTINGS:
            entries = entries_for(load(path), "Stop", "")
            matching = [entry for entry in entries
                        if any(str(part).endswith(f"/hooks/{HOOK}") for part in entry.get("args", []))]
            with self.subTest(path=path.name):
                self.assertEqual([entry["args"][1:] for entry in matching], [["--client", "claude"]])

    def test_codex_stop_registered(self) -> None:
        entries = entries_for(load(CODEX_HOOKS), "Stop", "")
        for key in ("command", "commandWindows"):
            with self.subTest(key=key):
                self.assertTrue(any(entry.get(key, "").endswith(CODEX_SUFFIX) for entry in entries))

    def test_gemini_events_registered(self) -> None:
        settings = load(GEMINI_SETTINGS)
        for event, matcher in GEMINI_EVENTS:
            with self.subTest(event=event):
                entries = entries_for(settings, event, matcher)
                self.assertTrue(any(entry.get("command", "").endswith(GEMINI_SUFFIX)
                                    for entry in entries))


if __name__ == "__main__":
    unittest.main()
