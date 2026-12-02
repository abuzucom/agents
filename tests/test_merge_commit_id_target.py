#!/usr/bin/env python3
"""Test that the merge preflight binds its verdict to one immutable commit."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
HOOKS = REPOSITORY_ROOT / "hooks"
sys.path.insert(0, str(HOOKS))
import _gate_core

BASE_BRANCH = "feat/base"
MOVING_BRANCH = "feat/moving"
COMMIT_ID_REASON = "full commit ID"
GIT_TIMEOUT_SECONDS = 60
SHORT_ID_LENGTH = 12
ISOLATED_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Test Author",
    "GIT_COMMITTER_EMAIL": "author@example.invalid",
}
# Hooks receive only the config isolation. The identity gate denies a
# GIT_AUTHOR_* or GIT_COMMITTER_* override that differs from the operator
# identity, which would mask the merge verdict under test.
HOOK_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}


def run_git(root: Path, *args: str) -> str:
    """Run one isolated Git command, fail on error, and return stdout."""
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, **ISOLATED_ENVIRONMENT},
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )
    return result.stdout.strip()


def commit_file(root: Path, relative: str, content: str) -> str:
    """Write one file, commit it, and return the new commit ID."""
    (root / relative).write_text(content, encoding="utf-8")
    run_git(root, "add", relative)
    run_git(root, "commit", "--quiet", "-m", relative)
    return run_git(root, "rev-parse", "HEAD")


def build_repository(root: Path) -> tuple:
    """Return (clean_id, manifest_id) after building both merge targets."""
    run_git(root, "init", "--quiet", f"--initial-branch={BASE_BRANCH}")
    commit_file(root, "shared-files.json", '{"a": "1"}\n')
    run_git(root, "switch", "--quiet", "-c", MOVING_BRANCH)
    clean_id = commit_file(root, "added.txt", "new\n")
    run_git(root, "switch", "--quiet", "-c", "feat/manifest", BASE_BRANCH)
    manifest_id = commit_file(root, "shared-files.json", '{"a": "2"}\n')
    run_git(root, "switch", "--quiet", BASE_BRANCH)
    commit_file(root, "shared-files.json", '{"a": "3"}\n')
    return clean_id, manifest_id


def bash_decision(command: str, root: Path) -> tuple:
    """Return the decision and reason the Bash gate reaches."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "permission_mode": "default",
        "tool_input": {"command": command},
        "cwd": str(root),
    }
    result = subprocess.run(
        [sys.executable, str(HOOKS / "block_destructive_bash.py")],
        input=json.dumps(payload),
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, **HOOK_ENVIRONMENT},
        capture_output=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    if not result.stdout.strip():
        return "", ""
    details = json.loads(result.stdout)["hookSpecificOutput"]
    return details["permissionDecision"], details.get("permissionDecisionReason", "")


class MergeCommitIdTargetTest(unittest.TestCase):
    """Only a full commit ID passes, so the checked commit is the merged one."""

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.clean_id, self.manifest_id = build_repository(self.root)

    def verdict(self, target: str) -> tuple:
        """Return the shared core verdict for one merge target."""
        return _gate_core.git_verdict(["merge", target], str(self.root))

    def test_mutable_targets_deny_merge(self) -> None:
        for target in (MOVING_BRANCH, self.clean_id[:SHORT_ID_LENGTH], "HEAD~1"):
            with self.subTest(target=target):
                decision, reason = self.verdict(target)
                self.assertEqual(decision, "deny")
                self.assertIn(COMMIT_ID_REASON, reason)

    def test_checked_commit_survives_ref_move(self) -> None:
        self.assertEqual(self.verdict(self.clean_id), ("", ""))
        run_git(self.root, "branch", "--force", MOVING_BRANCH, self.manifest_id)
        self.assertEqual(self.verdict(self.clean_id), ("", ""))
        decision, reason = self.verdict(MOVING_BRANCH)
        self.assertEqual(decision, "deny")
        self.assertIn(COMMIT_ID_REASON, reason)

    def test_manifest_commit_id_denies(self) -> None:
        decision, reason = self.verdict(self.manifest_id)
        self.assertEqual(decision, "deny")
        self.assertIn("shared-files.json", reason)

    def test_bash_gate_binds_commit_id(self) -> None:
        decision, reason = bash_decision(f"git merge {MOVING_BRANCH}", self.root)
        self.assertEqual(decision, "deny")
        self.assertIn(COMMIT_ID_REASON, reason)
        self.assertEqual(bash_decision(f"git merge {self.clean_id}", self.root), ("", ""))


if __name__ == "__main__":
    unittest.main()
