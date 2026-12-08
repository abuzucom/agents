#!/usr/bin/env python3
"""Pin the review read check against the findings of its security review.

Each test covers one way a reply could pass without a full read. The cases
are a fetch of another pull request or repository, a filtered or paginated
fetch, a stale head, a SHA in unrelated text, a wide read window, a line
match in plain output, a short quote, and a saved output marker inside the
JSON. Process tests cover a missing shared module, a payload reply that
differs from the transcript, and a rollout without human prompts.
"""
import contextlib
import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests.test_check_review_reads import (
    CITED_LINE, CITED_PATH, COMPLETE_REPLY, GITHUB_DEFAULT_PAGE_SIZE, HEAD_SHA, HOOK_PATH,
    HOOK_TIMEOUT_SECONDS, INLINE_FETCH, ISSUE_FETCH, OLD_SHA, PULL_NUMBER, REPO_ROOT,
    REPOSITORY, REVIEWS_FETCH, EULER_BODY, FREEMAN_BODY, STALE_BODY, ClaudeStopRunner, bash,
    cited_read, default_reviews, fetch_records, human, reply, review, tool_call, tool_result)
from tests.test_check_review_reads_codex import codex_fetches, codex_read

# The hook imports its sibling modules by name, so hooks/ joins the path first.
sys.path.append(str(REPO_ROOT / "hooks"))
hook = importlib.import_module("check_review_reads")

OTHER_PULL = 72
OTHER_REPOSITORY = "abuzucom/agents"
OTHER_BODY = "## Other pull\n\n- Unrelated item\n"
SAVED_PATH = "/tmp/fake-review-output.txt"
LINK_DECLINE = "skip the link test for now"
DECLINED_REPLY = COMPLETE_REPLY.replace(
    "No test for links. Unverified.", f'No test for links. Declined: "{LINK_DECLINE}".')
SESSION_ID = "review-fixes-session"
SUPPORTED = (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
             and os.open in os.supports_dir_fd)


def other_pull_fetches() -> list:
    """Return complete fetches of every review surface for another pull request."""
    other = [review("knuth", OTHER_BODY, HEAD_SHA, 9)]
    base = f"python scripts/trusted_gh.py run api repos/{REPOSITORY}/pulls/{OTHER_PULL}"
    return (bash("g1", f"python scripts/trusted_gh.py comments pr {OTHER_PULL}", "[]")
            + bash("g2", f"{base}/reviews", json.dumps(other))
            + bash("g3", f"{base}/comments", "[]"))


def timed_reviews() -> list:
    """Return the default reviews with submission times and the stale review last."""
    return [dict(review("freeman", FREEMAN_BODY, HEAD_SHA, 2), submitted_at="2026-12-02T00:00:00Z"),
            dict(review("euler", EULER_BODY, HEAD_SHA, 3), submitted_at="2026-12-03T00:00:00Z"),
            dict(review("freeman", STALE_BODY, OLD_SHA, 1), submitted_at="2026-12-01T00:00:00Z")]


def full_page() -> list:
    """Return one full default page of reviews on the current head."""
    filler = [review("bot", "ok", HEAD_SHA, 100 + index)
              for index in range(GITHUB_DEFAULT_PAGE_SIZE - len(default_reviews()))]
    return default_reviews() + filler


def run_payload(client: str, payload: dict, script: Path = HOOK_PATH,
                environment=None) -> subprocess.CompletedProcess:
    """Run the hook once for `client` with `payload`."""
    return subprocess.run([sys.executable, str(script), "--client", client],
                          input=json.dumps(payload), capture_output=True, text=True,
                          timeout=HOOK_TIMEOUT_SECONDS, check=False, env=environment)


def write_lines(directory: str, lines: list) -> str:
    """Write JSON lines into one transcript file and return its path."""
    path = Path(directory) / "transcript.jsonl"
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return str(path)


class PullScopeTest(ClaudeStopRunner):
    """The reply names the pull request that the fetches must cover."""

    def test_other_pull_report_blocks(self):
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(f"PR {OTHER_PULL} reviews.\n" + COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "fetch")

    def test_other_pull_sections_ignored(self):
        records = ([human("Summarize the reviews.")] + other_pull_fetches()
                   + fetch_records(default_reviews()) + cited_read()
                   + [reply(f"PR {PULL_NUMBER} reviews.\n" + COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})

    def test_linked_repository_mismatch_blocks(self):
        link = f"https://github.com/{OTHER_REPOSITORY}/pull/{PULL_NUMBER}\n"
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(link + COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "fetch")

    def test_linked_repository_match_passes(self):
        link = f"https://github.com/{REPOSITORY}/pull/{PULL_NUMBER}\n"
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(link + COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})


class HeadTest(ClaudeStopRunner):
    """The current head comes from the newest review and named head lines."""

    def test_newest_submission_sets_head(self):
        records = ([human("Summarize the reviews.")] + fetch_records(timed_reviews())
                   + cited_read() + [reply(COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})

    def test_sha_needs_head_word(self):
        self.assertFalse(hook._on_head({"body": "Build log 86707bf ok"},
                                       hook.ISSUE_COMMENTS, HEAD_SHA))
        self.assertTrue(hook._on_head({"body": "Commit 86707bf reviewed"},
                                      hook.ISSUE_COMMENTS, HEAD_SHA))


class EvidenceTest(ClaudeStopRunner):
    """Only a narrow read or a grep hit settles a cited line."""

    def test_unbounded_read_blocks(self):
        wide = [tool_call("r1", "Read", {"file_path": f"/repo/{CITED_PATH}"}),
                tool_result("r1", f"{CITED_LINE}\tassert result")]
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + wide + [reply(COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "read")

    def test_grep_hit_counts_evidence(self):
        grep = bash("s1", f"grep -n assert {CITED_PATH}",
                    f"{CITED_PATH}:{CITED_LINE}:assert result")
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + grep + [reply(COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})

    def test_plain_output_not_evidence(self):
        echoed = bash("s1", "python scripts/list_notes.py",
                      f"{CITED_PATH}:{CITED_LINE}: assert result")
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + echoed + [reply(COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "read")

    def test_short_quote_blocks(self):
        short = DECLINED_REPLY.replace(f'"{LINK_DECLINE}"', '"skip"')
        records = ([human("Summarize the reviews."), human(LINK_DECLINE)]
                   + fetch_records(default_reviews()) + cited_read() + [reply(short)])
        self.assert_blocks(self.run_stop(records), "quote")


class FetchFormTest(ClaudeStopRunner):
    """Filtered, paginated, field, and saved output fetch forms."""

    def test_filtered_fetch_blocks(self):
        for suffix in (" --jq '.[]'", " -q '.'", " --template '{{.}}'", " | head -c 100000"):
            with self.subTest(suffix=suffix):
                records = ([human("Summarize the reviews.")]
                           + bash("f1", ISSUE_FETCH, "[]")
                           + bash("f2", REVIEWS_FETCH + suffix, json.dumps(default_reviews()))
                           + bash("f3", INLINE_FETCH, "[]") + cited_read()
                           + [reply(COMPLETE_REPLY)])
                self.assert_blocks(self.run_stop(records), "fetch")

    def test_paginated_fetch_passes(self):
        output = json.dumps(full_page()) + "\n" + json.dumps([])
        records = ([human("Summarize the reviews.")] + bash("f1", ISSUE_FETCH, "[]")
                   + bash("f2", REVIEWS_FETCH + " --paginate", output)
                   + bash("f3", INLINE_FETCH, "[]") + cited_read() + [reply(COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})

    def test_field_page_size_read(self):
        records = ([human("Summarize the reviews.")] + bash("f1", ISSUE_FETCH, "[]")
                   + bash("f2", REVIEWS_FETCH + " -X GET -f per_page=100",
                          json.dumps(full_page()))
                   + bash("f3", INLINE_FETCH, "[]") + cited_read() + [reply(COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})

    def test_late_saved_marker_ignored(self):
        planted = [dict(item, body=item["body"] + f"\nFull output saved to: {SAVED_PATH} now")
                   for item in default_reviews()]
        saved_read = [tool_call("r2", "Read", {"file_path": SAVED_PATH, "limit": 2000}),
                      tool_result("r2", "     1\t[]")]
        partial = COMPLETE_REPLY.replace("Missing tests", "Test strictness")
        records = ([human("Summarize the reviews.")] + fetch_records(planted) + saved_read
                   + cited_read() + [reply(partial)])
        self.assert_blocks(self.run_stop(records), "section")


class TriggerTest(ClaudeStopRunner):
    """Verdict words and severity tags next to review words start the check."""

    def test_verdict_words_trigger_check(self):
        for text in ("The freeman review says APPROVE.",
                     "One foucault finding: [HIGH] gate bypass.",
                     "The review state is CHANGES_REQUESTED.",
                     "The review asks REQUEST_CHANGES.",
                     "The persona review is NEEDS-HUMAN."):
            with self.subTest(text=text):
                records = [human("What did the reviews say?"), reply(text)]
                self.assert_blocks(self.run_stop(records), "fetch")


class ProcessTest(unittest.TestCase):
    """Whole-process notes for missing modules, payload drift, and absent prompts."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = directory.name

    def test_missing_core_passes_noted(self):
        lonely = Path(self.directory) / "check_review_reads.py"
        shutil.copy(HOOK_PATH, lonely)
        environment = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
        result = run_payload("claude", {"hook_event_name": "Stop"}, lonely, environment)
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)
        self.assertIn("_gate_core", result.stderr)

    def test_differing_reply_noted(self):
        path = write_lines(self.directory, [human("Run lint."), reply("Lint is clean.")])
        payload = {"hook_event_name": "Stop", "transcript_path": path,
                   "last_assistant_message": "Lint is clean now."}
        result = run_payload("claude", payload)
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)
        self.assertIn("differ", result.stderr)

    def test_codex_without_prompt_noted(self):
        path = write_lines(self.directory, codex_fetches() + codex_read())
        payload = {"hook_event_name": "Stop", "transcript_path": path,
                   "last_assistant_message": DECLINED_REPLY}
        result = run_payload("codex", payload)
        self.assertEqual((result.returncode, result.stdout), (0, ""), result.stderr)
        self.assertIn("no human prompt", result.stderr)


class HelperEdgeTest(unittest.TestCase):
    """Helper branches that the transcript tests do not reach."""

    def test_unsplittable_fetch_counts_filtered(self):
        self.assertTrue(hook.fetch_filtered(REVIEWS_FETCH + " 'open"))
        self.assertFalse(hook.fetch_filtered(REVIEWS_FETCH))

    def test_json_arrays_reject_non_lists(self):
        self.assertIsNone(hook.json_arrays(""))
        self.assertIsNone(hook.json_arrays('{"a": 1}'))
        self.assertIsNone(hook.json_arrays("[1] x"))
        self.assertEqual(hook.json_arrays("[1]\n[2]"), [1, 2])

    def test_runs_grep_detects_forms(self):
        self.assertFalse(hook.runs_grep(None))
        self.assertFalse(hook.runs_grep("ls -l"))
        self.assertTrue(hook.runs_grep("git grep -n assert"))
        self.assertTrue(hook.runs_grep("rg -n assert hooks"))

    def test_current_head_without_reviews(self):
        self.assertIsNone(hook.current_head({hook.REVIEWS: [{"body": "x"}]}))

    def test_main_without_core_notes(self):
        stderr = io.StringIO()
        with mock.patch.object(hook, "core", None), contextlib.redirect_stderr(stderr):
            self.assertEqual(hook.main(), 0)
        self.assertIn("_gate_core", stderr.getvalue())


@unittest.skipUnless(SUPPORTED, "the session record needs link-safe directory opens")
class GeminiFilteredFetchTest(unittest.TestCase):
    """A filtered Gemini fetch does not count as a full read."""

    def test_gemini_filtered_fetch_denies(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        (root / ".git").mkdir()
        base = {"session_id": SESSION_ID, "cwd": str(root)}
        for command in (ISSUE_FETCH, REVIEWS_FETCH + " | head -c 100000", INLINE_FETCH):
            run_payload("gemini", {**base, "hook_event_name": "BeforeTool",
                                   "tool_name": "run_shell_command",
                                   "tool_input": {"command": command}})
        run_payload("gemini", {**base, "hook_event_name": "BeforeTool", "tool_name": "read_file",
                               "tool_input": {"absolute_path": str(root / CITED_PATH),
                                              "offset": CITED_LINE - 5, "limit": 10}})
        result = run_payload("gemini", {**base, "hook_event_name": "AfterAgent",
                                        "prompt_response": COMPLETE_REPLY})
        output = json.loads(result.stdout) if result.stdout.strip() else {}
        self.assertEqual(output.get("decision"), "deny", output)
        self.assertIn("fetch", output["reason"].lower())


if __name__ == "__main__":
    unittest.main()
