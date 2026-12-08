#!/usr/bin/env python3
"""Pin the edge branches of the review read check.

Malformed tool arguments, foreign transcript lines, saved outputs, shell
read forms, unreadable inputs, and unknown clients each take a fixed path.
Every failure to read passes with a note instead of trapping the session.
"""
import importlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_check_review_reads import (
    COMPLETE_REPLY, HEAD_SHA, HOOK_PATH, HOOK_TIMEOUT_SECONDS, REPO_ROOT)

# The hook imports its sibling modules by name, so hooks/ joins the path first.
sys.path.append(str(REPO_ROOT / "hooks"))
hook = importlib.import_module("check_review_reads")

INFINITE = float("inf")
SESSION_ID = "edge-session"


def run_hook(arguments: list, payload) -> subprocess.CompletedProcess:
    """Run the hook once with `arguments` and a JSON payload."""
    return subprocess.run([sys.executable, str(HOOK_PATH), *arguments],
                          input=json.dumps(payload), capture_output=True, text=True,
                          timeout=HOOK_TIMEOUT_SECONDS, check=False)


class CodexShapeTest(unittest.TestCase):
    """Codex arguments, outputs, and lines outside the expected shape."""

    def test_codex_arguments_reject_garbage(self):
        self.assertEqual(hook._codex_arguments({"arguments": "{"}), {})
        self.assertEqual(hook._codex_arguments({"arguments": "[1]"}), {})
        joined = hook._codex_arguments({"arguments": json.dumps({"command": ["cat", "a b.py"]})})
        self.assertEqual(joined["command"], "cat 'a b.py'")

    def test_codex_output_unwraps_json(self):
        self.assertEqual(hook._codex_output({"output": json.dumps({"output": "x"})}), "x")
        self.assertEqual(hook._codex_output({"output": "[1]"}), "[1]")
        self.assertEqual(hook._codex_output({"output": 5}), "")

    def test_codex_foreign_lines_ignored(self):
        self.assertEqual(hook._codex_payload({"type": "event_msg", "payload": {}}), {})
        assistant = {"type": "message", "role": "assistant", "content": []}
        self.assertEqual(hook._codex_prompt(assistant), "")


class ClaudeShapeTest(unittest.TestCase):
    """Claude records outside the common shape."""

    def test_meta_prompt_not_human(self):
        self.assertFalse(hook._is_claude_prompt({"isMeta": True}, []))

    def test_result_text_list_content(self):
        block = {"content": [{"text": "a"}, {"text": "b"}, "skip"]}
        self.assertEqual(hook._result_text(block), "a\nb")
        self.assertEqual(hook._result_text({"content": 5}), "")

    def test_after_last_cuts_boundary(self):
        records = [{"a": 1}, {"type": "system", "subtype": "compact_boundary"}, {"b": 2}]
        self.assertEqual(hook.after_last(records, hook._is_claude_boundary), [{"b": 2}])

    def test_json_lines_skip_garbage(self):
        self.assertEqual(hook.json_lines("x\n[1]\n{}"), [{}])


class ReadFormTest(unittest.TestCase):
    """Shell and tool read forms map to line windows."""

    def test_command_words_bad_quote(self):
        self.assertEqual(hook._command_words("echo 'x"), [])

    def test_sed_forms_map_windows(self):
        self.assertEqual(hook.shell_reads("sed -n 'x' f.py"), [])
        self.assertEqual(hook.shell_reads("sed 's/a/b/' f.py"), [])
        self.assertEqual(hook.shell_reads("sed -n '5p' f.py"), [("f.py", 5, 5)])

    def test_cat_reads_whole_files(self):
        self.assertEqual(hook.shell_reads("cat -A a.py b.py | head"),
                         [("a.py", 1, INFINITE), ("b.py", 1, INFINITE)])

    def test_tool_read_defaults_apply(self):
        self.assertIsNone(hook.tool_read({}, False))
        self.assertEqual(hook.tool_read({"file_path": "a"}, False), ("a", 1, 2000))
        self.assertEqual(hook.tool_read({"path": "a", "offset": 0}, True), ("a", 1, INFINITE))

    def test_gemini_events_map_calls(self):
        self.assertEqual(hook.gemini_events("read_file", {"absolute_path": "a.py"}),
                         [{"read": ["a.py", 1, None]}])
        self.assertEqual(hook.gemini_events("glob", {"pattern": "*"}), [])
        self.assertEqual(hook.gemini_events("run_shell_command", {"command": "cat a.py"}),
                         [{"read": ["a.py", 1, None]}])


class FetchShapeTest(unittest.TestCase):
    """Fetch commands, saved outputs, and the current head."""

    def test_fetch_target_forms(self):
        self.assertIsNone(hook.fetch_target("gh api repos/o/r/issues/5/reviews"))
        self.assertEqual(hook.fetch_target("python scripts/trusted_gh.py comments pr 7 --page 2"),
                         (hook.ISSUE_COMMENTS, 7, 2, 100))
        self.assertEqual(hook.fetch_target("run api repos/o/r/pulls/7/reviews?per_page=50&page=3"),
                         (hook.REVIEWS, 7, 3, 50))

    def test_saved_output_full_read(self):
        session = hook.Session()
        session.read_outputs.append(("/tmp/out.txt", 1, 2000, "     1\t[]"))
        saved = {"target": (hook.REVIEWS, 7, 1, 30), "output": "Full output saved to: /tmp/out.txt"}
        self.assertEqual(hook.parsed_fetch(saved, session), [])
        self.assertIsNone(hook.parsed_fetch({"target": saved["target"], "output": None}, session))
        missing = {"target": saved["target"], "output": "Full output saved to: /tmp/other.txt"}
        self.assertIsNone(hook.parsed_fetch(missing, session))

    def test_issue_comment_head_prefix(self):
        named = {"body": "Review of head 86707bf"}
        self.assertTrue(hook._on_head(named, hook.ISSUE_COMMENTS, HEAD_SHA))
        self.assertFalse(hook._on_head({"body": None}, hook.ISSUE_COMMENTS, HEAD_SHA))
        self.assertTrue(hook._on_head({}, hook.REVIEWS, None))


class FileEdgeTest(unittest.TestCase):
    """Transcript tails, roots, and session records on disk."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_read_tail_drops_partial(self):
        path = self.root / "t.jsonl"
        path.write_text("aaa\nbbb\n", encoding="utf-8")
        self.assertEqual(hook.read_tail(str(path), 5), "bbb\n")
        with self.assertRaises(OSError):
            hook.read_tail(str(self.root), 5)

    def test_project_root_absent_returns_none(self):
        self.assertIsNone(hook.project_root({"cwd": str(self.root)}))

    def test_gemini_session_without_record(self):
        (self.root / ".git").mkdir()
        self.assertEqual(hook.gemini_session(self.root, "bad id!").fetches, [])
        (self.root / ".scratch" / SESSION_ID).mkdir(parents=True)
        self.assertEqual(hook.gemini_session(self.root, SESSION_ID).fetches, [])

    def test_record_ignores_unusable_calls(self):
        hook.record_gemini_call(self.root, {"tool_name": "read_file", "tool_input": "x"})
        hook.record_gemini_call(self.root, {"session_id": SESSION_ID, "tool_name": "glob",
                                            "tool_input": {}})
        self.assertFalse((self.root / ".scratch").exists())


class ProcessEdgeTest(unittest.TestCase):
    """Whole-process paths that pass with a note."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_unknown_client_passes_noted(self):
        result = run_hook(["--client", "other"], {})
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertIn("--client", result.stderr)

    def test_non_object_payload_passes(self):
        result = run_hook(["--client", "claude"], [])
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_missing_transcript_passes_noted(self):
        result = run_hook(["--client", "claude"], {"hook_event_name": "Stop"})
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertIn("no transcript", result.stderr)

    def test_unreadable_transcript_passes_noted(self):
        payload = {"hook_event_name": "Stop", "transcript_path": str(self.root / "absent")}
        result = run_hook(["--client", "codex"], payload)
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertIn("unreadable", result.stderr)

    def test_gemini_without_root_passes(self):
        result = run_hook(["--client", "gemini"], {"cwd": str(self.root),
                                                   "hook_event_name": "AfterAgent"})
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertIn("no repository root", result.stderr)

    def test_gemini_other_event_passes(self):
        (self.root / ".git").mkdir()
        result = run_hook(["--client", "gemini"], {"cwd": str(self.root),
                                                   "hook_event_name": "SessionStart"})
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_gemini_broken_record_passes(self):
        (self.root / ".git").mkdir()
        (self.root / ".scratch" / SESSION_ID / hook.RECORD_NAME).mkdir(parents=True)
        payload = {"cwd": str(self.root), "session_id": SESSION_ID,
                   "hook_event_name": "AfterAgent", "prompt_response": COMPLETE_REPLY}
        result = run_hook(["--client", "gemini"], payload)
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertIn("record unusable", result.stderr)


if __name__ == "__main__":
    unittest.main()
