#!/usr/bin/env python3
"""Pin the Claude Code Stop check for review comment reads.

AGENTS.md requires every review and review comment read in full before a
summary. The hook reads the transcript since the last compaction. A reply
that reports on reviews blocks once when the transcript lacks a full fetch,
when the reply drops a section of a fetched review, when a true or false
mark lacks a cited and read line, or when a declined label lacks a quote
from the active human.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOK_PATH = REPO_ROOT / "hooks" / "check_review_reads.py"
HOOK_TIMEOUT_SECONDS = 30
HEAD_SHA = "86707bf0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6"
OLD_SHA = "eab10ad0c1d2e3f4a5b6c7d8e9f0a1b2c3d4e5f6"
REPOSITORY = "abuzucom/agents-personas"
PULL_NUMBER = 71
GITHUB_DEFAULT_PAGE_SIZE = 30
ISSUE_FETCH = f"python scripts/trusted_gh.py comments pr {PULL_NUMBER}"
REVIEWS_FETCH = f"python scripts/trusted_gh.py run api repos/{REPOSITORY}/pulls/{PULL_NUMBER}/reviews"
INLINE_FETCH = f"python scripts/trusted_gh.py run api repos/{REPOSITORY}/pulls/{PULL_NUMBER}/comments"
CITED_PATH = "hooks/example_gate.py"
CITED_LINE = 42
FREEMAN_BODY = ("BLOCK\n\n## Bad tests\n\n- Assertion too loose\n\n"
                "## Missing tests\n\n- No test for empty input\n- No test for links\n")
EULER_BODY = "APPROVE\n\n## Notes\n\n- Naming reads well\n"
STALE_BODY = "## Stale section\n\n- Old finding\n"
COMPLETE_REPLY = (
    "Reviews on the current head, read in full from the fetched bodies.\n\n"
    "freeman (3 findings):\n"
    "- Bad tests: Assertion too loose. Verified true at "
    f"{CITED_PATH}:{CITED_LINE}.\n"
    "- Missing tests: No test for empty input. Unverified.\n"
    "- Missing tests: No test for links. Unverified.\n\n"
    "euler (1 finding):\n"
    "- Notes: Naming reads well. Unverified.\n")


def review(login: str, body: str, commit: str, review_id: int) -> dict:
    """Return one pull review object as the REST endpoint returns it."""
    return {"id": review_id, "user": {"login": login}, "body": body,
            "commit_id": commit, "state": "COMMENTED",
            "html_url": f"https://github.com/{REPOSITORY}/pull/{PULL_NUMBER}"
                        f"#pullrequestreview-{review_id}"}


def default_reviews() -> list:
    """Return two reviews on the current head and one on an earlier head."""
    return [review("freeman", STALE_BODY, OLD_SHA, 1),
            review("freeman", FREEMAN_BODY, HEAD_SHA, 2),
            review("euler", EULER_BODY, HEAD_SHA, 3)]


def human(text: str) -> dict:
    """Return one prompt the active human typed."""
    return {"type": "user", "message": {"role": "user", "content": text}}


def tool_call(call_id: str, name: str, tool_input: dict) -> dict:
    """Return one assistant tool call record."""
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": call_id, "name": name, "input": tool_input}]}}


def tool_result(call_id: str, text: str) -> dict:
    """Return one tool result record."""
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": call_id, "content": text}]}}


def reply(text: str) -> dict:
    """Return one assistant text record."""
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "text", "text": text}]}}


def bash(call_id: str, command: str, output: str) -> list:
    """Return one Bash call and its result."""
    return [tool_call(call_id, "Bash", {"command": command}), tool_result(call_id, output)]


def fetch_records(reviews: list) -> list:
    """Return complete fetches of issue comments, reviews, and review comments."""
    return (bash("f1", ISSUE_FETCH, "[]")
            + bash("f2", REVIEWS_FETCH, json.dumps(reviews))
            + bash("f3", INLINE_FETCH, "[]"))


def cited_read() -> list:
    """Return one Read call that covers the cited line."""
    return [tool_call("r1", "Read", {"file_path": f"/repo/{CITED_PATH}",
                                     "offset": CITED_LINE - 2, "limit": 10}),
            tool_result("r1", f"{CITED_LINE}\tassert result")]


class ClaudeStopRunner(unittest.TestCase):
    """Write a transcript and send one Claude Stop event to the hook."""

    def run_stop(self, records: list, active: bool = False) -> dict:
        """Return the parsed hook output, or an empty dict for no output."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "transcript.jsonl"
        path.write_text("".join(json.dumps(record) + "\n" for record in records),
                        encoding="utf-8")
        payload = {"hook_event_name": "Stop", "stop_hook_active": active,
                   "transcript_path": str(path), "cwd": str(REPO_ROOT)}
        result = subprocess.run(
            [sys.executable, str(HOOK_PATH), "--client", "claude"],
            input=json.dumps(payload), capture_output=True, text=True,
            timeout=HOOK_TIMEOUT_SECONDS, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def assert_blocks(self, output: dict, keyword: str) -> None:
        """Assert one block whose reason names `keyword`."""
        self.assertEqual(output.get("decision"), "block", output)
        self.assertIn(keyword, output.get("reason", "").lower())


class ClaudeReviewReadTest(ClaudeStopRunner):
    """Claude transcripts that report on reviews."""

    def test_unfetched_review_report_blocks(self):
        records = [human("Summarize the reviews."), reply(COMPLETE_REPLY)]
        self.assert_blocks(self.run_stop(records), "fetch")

    def test_missing_inline_fetch_blocks(self):
        records = ([human("Summarize the reviews.")]
                   + bash("f1", ISSUE_FETCH, "[]")
                   + bash("f2", REVIEWS_FETCH, json.dumps(default_reviews()))
                   + cited_read() + [reply(COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "fetch")

    def test_dropped_section_report_blocks(self):
        partial = COMPLETE_REPLY.replace("Missing tests", "Test strictness")
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(partial)])
        self.assert_blocks(self.run_stop(records), "section")

    def test_complete_report_passes(self):
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(COMPLETE_REPLY)])
        self.assertEqual(self.run_stop(records), {})

    def test_missing_count_report_blocks(self):
        uncounted = COMPLETE_REPLY.replace(" (3 findings)", "").replace(" (1 finding)", "")
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(uncounted)])
        self.assert_blocks(self.run_stop(records), "count")

    def test_uncited_verified_mark_blocks(self):
        uncited = COMPLETE_REPLY.replace(f" at {CITED_PATH}:{CITED_LINE}", "")
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(uncited)])
        self.assert_blocks(self.run_stop(records), "cite")

    def test_unread_cited_line_blocks(self):
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + [reply(COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "read")

    def test_unquoted_decline_blocks(self):
        declined = COMPLETE_REPLY.replace("No test for links. Unverified.",
                                          "No test for links. Declined as minor.")
        records = ([human("Summarize the reviews.")] + fetch_records(default_reviews())
                   + cited_read() + [reply(declined)])
        self.assert_blocks(self.run_stop(records), "quote")

    def test_quoted_human_decline_passes(self):
        declined = COMPLETE_REPLY.replace(
            "No test for links. Unverified.",
            'No test for links. Declined: "skip the link test for now".')
        records = ([human("Summarize the reviews."), human("skip the link test for now")]
                   + fetch_records(default_reviews()) + cited_read() + [reply(declined)])
        self.assertEqual(self.run_stop(records), {})

    def test_truncated_fetch_output_blocks(self):
        cut = json.dumps(default_reviews())[:200]
        records = ([human("Summarize the reviews.")]
                   + bash("f1", ISSUE_FETCH, "[]") + bash("f2", REVIEWS_FETCH, cut)
                   + bash("f3", INLINE_FETCH, "[]") + cited_read() + [reply(COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "full")

    def test_full_page_without_next_blocks(self):
        filler = [review("bot", "ok", HEAD_SHA, 100 + index)
                  for index in range(GITHUB_DEFAULT_PAGE_SIZE - 3)]
        records = ([human("Summarize the reviews.")]
                   + fetch_records(default_reviews() + filler) + cited_read()
                   + [reply(COMPLETE_REPLY)])
        self.assert_blocks(self.run_stop(records), "page")

    def test_unrelated_reply_passes(self):
        records = [human("Run lint."), reply("Lint is clean.")]
        self.assertEqual(self.run_stop(records), {})

    def test_repeat_stop_passes(self):
        records = [human("Summarize the reviews."), reply(COMPLETE_REPLY)]
        self.assertEqual(self.run_stop(records, active=True), {})

    def test_review_url_triggers_check(self):
        text = (f"See https://github.com/{REPOSITORY}/pull/{PULL_NUMBER}"
                "#pullrequestreview-2 for details.")
        records = [human("What did freeman say?"), reply(text)]
        self.assert_blocks(self.run_stop(records), "fetch")


if __name__ == "__main__":
    unittest.main()
