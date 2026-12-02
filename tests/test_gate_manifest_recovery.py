#!/usr/bin/env python3
"""Test the merge recovery exit of the complete-gate runtime hook."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
HOOK_PATH = REPOSITORY_ROOT / "hooks" / "enforce_gate_adoption.py"
BLOCKING_EXIT_CODE = 2
CLIENTS = ("claude", "codex", "gemini", "antigravity", "pi")
JSON_DECISION_CLIENTS = frozenset({"gemini", "antigravity"})
PROCESS_RUNNER = (
    "import os\n"
    "import sys\n"
    "sys.path.insert(0, os.environ['TEST_HOOKS_DIR'])\n"
    "import enforce_gate_adoption as hook\n"
    "hook.core.policy_root = lambda: os.environ['TEST_POLICY_ROOT']\n"
    "sys.exit(hook.main())\n"
)
CONFLICTED_MANIFEST = (
    "{\n"
    '  "shared": {\n'
    + "<" * 7 + " HEAD\n"
    '    "a": "1"\n'
    + "=" * 7 + "\n"
    '    "a": "2"\n'
    + ">" * 7 + " feature\n"
    "  }\n"
    "}\n"
)
PARSEABLE_MANIFEST = '{"shared": {"a": "1"}}\n'
RECOVERY_COMMANDS = (
    "git merge --abort",
    "git status",
    "git checkout --ours shared-files.json",
    "git checkout --theirs shared-files.json",
    "git checkout --ours policy-digests.json",
    "git checkout --theirs policy-digests.json",
    "python scripts/check_conflict_markers.py",
    "python3 scripts/check_conflict_markers.py",
)
DENIED_COMMANDS = (
    "git merge other",
    "git merge --abort && echo x",
    "git merge --abort; echo x",
    "git checkout --ours hooks/x.py",
    "git status --porcelain",
)
GIT_TIMEOUT_SECONDS = 60


def write_root(root: Path, manifest: str) -> None:
    """Write a failing stub checker and one manifest into a test root."""
    checker = root / "scripts" / "check_gate_adoption.py"
    checker.parent.mkdir()
    checker.write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
    (root / "shared-files.json").write_text(manifest, encoding="utf-8")


def start_merge(root: Path) -> None:
    """Initialize a repository and record an in-progress merge marker."""
    subprocess.run(
        ["git", "init", "--quiet", str(root)],
        capture_output=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )
    (root / ".git" / "MERGE_HEAD").write_text("0" * 40 + "\n", encoding="utf-8")


def payload_for(client: str, tool_name: str, tool_input: dict) -> dict:
    """Return one client-shaped hook payload."""
    if client == "antigravity":
        return {"toolCall": {"name": tool_name, "args": tool_input}}
    return {"tool_name": tool_name, "tool_input": tool_input}


def run_hook(root: Path, client: str, payload: dict) -> subprocess.CompletedProcess:
    """Run the checked-in hook for one client in a child interpreter."""
    environment = dict(os.environ)
    environment["TEST_HOOKS_DIR"] = str(HOOK_PATH.parent)
    environment["TEST_POLICY_ROOT"] = str(root)
    return subprocess.run(
        [sys.executable, "-c", PROCESS_RUNNER, "--client", client],
        cwd=REPOSITORY_ROOT,
        env=environment,
        input=json.dumps(payload),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )


class GateManifestRecoveryTest(unittest.TestCase):
    """A broken manifest or an open merge keeps fixed recovery reachable."""

    def assert_allowed(self, result: subprocess.CompletedProcess) -> None:
        """Assert that one hook run returned an allow verdict."""
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('"decision": "deny"', result.stdout)

    def assert_denied(self, client: str, result: subprocess.CompletedProcess) -> None:
        """Assert that one hook run returned the client deny verdict."""
        if client in JSON_DECISION_CLIENTS:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"decision": "deny"', result.stdout)
            return
        self.assertEqual(result.returncode, BLOCKING_EXIT_CODE, result.stderr)

    def run_commands(self, root: Path, commands: tuple, allowed: bool) -> None:
        """Run every command for every client and assert one verdict."""
        for client in CLIENTS:
            for command in commands:
                with self.subTest(client=client, command=command):
                    payload = payload_for(client, "Bash", {"command": command})
                    result = run_hook(root, client, payload)
                    if allowed:
                        self.assert_allowed(result)
                    else:
                        self.assert_denied(client, result)

    def test_conflicted_manifest_allows_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_root(root, CONFLICTED_MANIFEST)
            self.run_commands(root, RECOVERY_COMMANDS, allowed=True)

    def test_conflicted_manifest_denies_other_commands(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_root(root, CONFLICTED_MANIFEST)
            self.run_commands(root, DENIED_COMMANDS, allowed=False)

    def test_open_merge_allows_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_root(root, PARSEABLE_MANIFEST)
            start_merge(root)
            self.run_commands(root, RECOVERY_COMMANDS, allowed=True)

    def test_parseable_manifest_denies_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_root(root, PARSEABLE_MANIFEST)
            self.run_commands(root, RECOVERY_COMMANDS, allowed=False)

    def test_absent_manifest_denies_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_root(root, PARSEABLE_MANIFEST)
            (root / "shared-files.json").unlink()
            self.run_commands(root, ("git merge --abort",), allowed=False)

    def test_conflicted_manifest_denies_repository_write(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_root(root, CONFLICTED_MANIFEST)
            for client in CLIENTS:
                with self.subTest(client=client):
                    tool_input = {"file_path": "hooks/x.py", "TargetFile": "hooks/x.py"}
                    tool_name = "write_to_file" if client == "antigravity" else "Write"
                    payload = payload_for(client, tool_name, tool_input)
                    self.assert_denied(client, run_hook(root, client, payload))


if __name__ == "__main__":
    unittest.main()
