#!/usr/bin/env python3
"""Test the pre-merge gate manifest check in every client shell gate."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
HOOKS = REPOSITORY_ROOT / "hooks"
SHELL_GATES = (
    ("block_destructive_bash.py", "Bash"),
    ("block_destructive_powershell.py", "PowerShell"),
    ("block_destructive_cmd.py", "Cmd"),
)
NATIVE_CLIENTS = ("codex", "gemini", "antigravity")
BASE_BRANCH = "feat/base"
HOOK_TIMEOUT_SECONDS = 60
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


def run_git(root: Path, *args: str) -> None:
    """Run one isolated Git command and fail the test setup on error."""
    subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        env={**os.environ, **ISOLATED_ENVIRONMENT},
        timeout=HOOK_TIMEOUT_SECONDS,
        check=True,
    )


def commit_file(root: Path, relative: str, content: str, message: str) -> None:
    """Write one file and commit it on the current branch."""
    (root / relative).write_text(content, encoding="utf-8")
    run_git(root, "add", relative)
    run_git(root, "commit", "--quiet", "-m", message)


def branch_with(root: Path, branch: str, relative: str, content: str) -> None:
    """Create one branch from the base that changes a single file."""
    run_git(root, "switch", "--quiet", "-c", branch, BASE_BRANCH)
    commit_file(root, relative, content, branch)
    run_git(root, "switch", "--quiet", BASE_BRANCH)


def build_repository(root: Path) -> None:
    """Build a repository with manifest, ordinary, and clean merge targets."""
    run_git(root, "init", "--quiet", f"--initial-branch={BASE_BRANCH}")
    commit_file(root, "shared-files.json", '{"a": "1"}\n', "base manifest")
    commit_file(root, "notes.txt", "one\n", "base notes")
    branch_with(root, "feat/manifest", "shared-files.json", '{"a": "2"}\n')
    branch_with(root, "feat/notes", "notes.txt", "two\n")
    branch_with(root, "feat/clean", "added.txt", "new\n")
    commit_file(root, "shared-files.json", '{"a": "3"}\n', "base manifest edit")
    commit_file(root, "notes.txt", "three\n", "base notes edit")


def resolve_commit(root: Path, branch: str) -> str:
    """Return the full commit ID one branch points to."""
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", f"{branch}^{{commit}}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, **ISOLATED_ENVIRONMENT},
        timeout=HOOK_TIMEOUT_SECONDS,
        check=True,
    )
    return result.stdout.strip()


def run_hook(arguments: list, payload: dict) -> subprocess.CompletedProcess:
    """Run one checked-in hook with a JSON payload on standard input."""
    return subprocess.run(
        [sys.executable, *arguments],
        input=json.dumps(payload),
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, **HOOK_ENVIRONMENT},
        capture_output=True,
        timeout=HOOK_TIMEOUT_SECONDS,
        check=False,
    )


def shell_decision(hook: str, tool: str, command: str, root: Path) -> tuple:
    """Return the decision and reason one Claude shell gate reaches."""
    payload = {
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "permission_mode": "default",
        "tool_input": {"command": command},
        "cwd": str(root),
    }
    result = run_hook([str(HOOKS / hook)], payload)
    if not result.stdout.strip():
        return "", ""
    details = json.loads(result.stdout)["hookSpecificOutput"]
    return details["permissionDecision"], details.get("permissionDecisionReason", "")


class MergeManifestPreflightTest(unittest.TestCase):
    """A merge that would conflict on a gate manifest stops before it runs."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        build_repository(cls.root)
        # The gate accepts only a full commit ID, so each case merges the
        # commit its branch points to.
        cls.manifest_id = resolve_commit(cls.root, "feat/manifest")
        cls.notes_id = resolve_commit(cls.root, "feat/notes")
        cls.clean_id = resolve_commit(cls.root, "feat/clean")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.directory.cleanup()

    def assert_shell_verdict(self, command: str, expected: str) -> list:
        """Assert one decision from every shell gate and return the reasons."""
        reasons = []
        for hook, tool in SHELL_GATES:
            with self.subTest(hook=hook, command=command):
                decision, reason = shell_decision(hook, tool, command, self.root)
                self.assertEqual(decision, expected, reason)
                reasons.append(reason)
        return reasons

    def test_manifest_conflict_denies_merge(self) -> None:
        command = f"git merge {self.manifest_id}"
        for reason in self.assert_shell_verdict(command, "deny"):
            self.assertIn("shared-files.json", reason)
            self.assertIn("commit-and-draft-pr", reason)

    def test_ordinary_conflict_keeps_merge(self) -> None:
        self.assert_shell_verdict(f"git merge {self.notes_id}", "")

    def test_clean_merge_keeps_verdict(self) -> None:
        self.assert_shell_verdict(f"git merge --no-ff --no-edit {self.clean_id}", "")

    def test_merge_control_skips_check(self) -> None:
        for command in ("git merge --abort", "git merge --continue", "git merge --quit"):
            self.assert_shell_verdict(command, "")

    def test_unreadable_target_denies_merge(self) -> None:
        for command in ("git merge", "git merge feat/missing",
                        "git merge feat/notes feat/clean"):
            self.assert_shell_verdict(command, "deny")

    def test_pull_denies_with_guidance(self) -> None:
        for command in ("git pull --no-tags --no-prune",
                        "git pull --no-tags --no-prune origin main"):
            for reason in self.assert_shell_verdict(command, "deny"):
                self.assertIn("git merge", reason)

    def test_native_clients_deny_manifest_conflict(self) -> None:
        payload = {
            "tool_name": "Bash",
            "tool_input": {"command": f"git merge {self.manifest_id}"},
            "cwd": str(self.root),
        }
        gate = str(HOOKS / "native_client_gate.py")
        for client in NATIVE_CLIENTS:
            with self.subTest(client=client):
                result = run_hook([gate, "--client", client], payload)
                output = result.stdout + result.stderr
                self.assertIn("deny", output)
                self.assertIn("shared-files.json", output)

    def test_pi_bash_reaches_shell_gate(self) -> None:
        sys.path.insert(0, str(HOOKS))
        import pi_client_gate
        canonical, gates = pi_client_gate.TOOL_GATES["bash"]
        self.assertEqual(canonical, "Bash")
        self.assertIn("block_destructive_bash.py", gates)
        canonical, gates = pi_client_gate.TOOL_GATES["powershell"]
        self.assertIn("block_destructive_powershell.py", gates)


if __name__ == "__main__":
    unittest.main()
