"""Allow a fixed read-only npm registry query and deny every unsafe variant.

`npm view` reads public package metadata. The gate allows it without a prompt
only when nothing in the repository can redirect npm or replace the program,
and only for fields that carry structured metadata instead of free text.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.test_npm_workflow_gate import NpmFixture, _write_fake_npm

ROOT = Path(__file__).resolve().parent.parent
BRANCH_HOOK = ROOT / "hooks" / "enforce_branch_name.py"
PI_ADAPTER = ROOT / "hooks" / "pi_client_gate.py"
TIMEOUT_SECONDS = 60
BLOCKING_EXIT = 2
SHELL_TOOLS = ("Bash", "PowerShell", "Cmd")
HOOK_CLIENTS = ("claude", "codex")
ALLOWED_COMMANDS = (
    "npm view left-pad version --json",
    "npm info left-pad version",
    "npm show left-pad version",
    "npm view @scope/left-pad@1.2.3 version",
    "npm view left-pad@latest dist-tags",
    "npm view pi-mcp-adapter name version repository.url --json",
)
INVALID_OPERAND_COMMANDS = (
    "npm view",
    "npm view left-pad",
    "npm view left-pad --json",
    "npm view left-pad readme",
    "npm view . version",
    "npm view _left-pad version",
    "npm view ./pkg version",
    "npm view https://example.test/pkg version",
    "npm view left-pad@git+https://example.test/r version",
    "npm view left-pad@file:pkg version",
    "npm view left-pad@npm:other version",
    "npm view left-pad version --registry https://example.test",
    "npm view left-pad version --userconfig config",
    "npm view left-pad version --prefix other",
    "npm view -C other left-pad version",
    "npm view left-pad version --json=false",
)
UNCHANGED_COMMANDS = (
    "npm view 'left^&calc' version",
    "cp source .npmrc && npm view left-pad version",
    "npm view left-pad version | head -1",
    "npm install",
)
VIEW_COMMAND = "npm view left-pad version"


class NpmViewGateTest(NpmFixture):
    """Decide npm view forms through the command execution gate."""

    def decide_in(self, command: str, cwd: Path, tool_name: str = "") -> tuple:
        """Return the gate decision for one command run from `cwd`."""
        return self.gate.workflow_decision(command, str(self.root), tool_name=tool_name, cwd=str(cwd))

    def test_view_forms_allow_at_root(self) -> None:
        for command in ALLOWED_COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(self.decide(command), ("allow", ""))

    def test_invalid_operands_deny(self) -> None:
        for command in INVALID_OPERAND_COMMANDS:
            with self.subTest(command=command):
                self.assert_deny(command, "npm view", "repository.url")

    def test_npmrc_up_to_root_denies(self) -> None:
        nested = self.root / "packages" / "app"
        nested.mkdir(parents=True)
        for location in (self.root, self.root / "packages", nested):
            with self.subTest(location=str(location)):
                npmrc = location / ".npmrc"
                npmrc.write_text("registry=https://example.test\n", encoding="utf-8")
                decision, reason = self.decide_in(VIEW_COMMAND, nested)
                npmrc.unlink()
                self.assertEqual(decision, "deny", reason)
                self.assertIn("Remove", reason)
                self.assertIn(".npmrc", reason)

    def test_cwd_program_file_denies(self) -> None:
        nested = self.root / "app"
        nested.mkdir()
        (nested / "npm.cmd").write_text("exit 0\n", encoding="utf-8")
        decision, reason = self.decide_in(VIEW_COMMAND, nested)
        self.assertEqual(decision, "deny", reason)
        self.assertIn("npm.cmd", reason)

    def test_repository_npm_denies(self) -> None:
        planted = self.root / "bin"
        _write_fake_npm(planted)
        nested = self.root / "app"
        nested.mkdir()
        with patch.dict(os.environ, {"PATH": str(planted)}):
            for cwd in (self.root, nested):
                with self.subTest(cwd=str(cwd)):
                    decision, reason = self.decide_in(VIEW_COMMAND, cwd)
                    self.assertEqual(decision, "deny", reason)
                    self.assertIn("inside the repository", reason)

    def test_nested_cwd_asks(self) -> None:
        nested = self.root / "app"
        nested.mkdir()
        decision, reason = self.decide_in(VIEW_COMMAND, nested)
        self.assertEqual(decision, "ask", reason)
        self.assertIn("working directory", reason)

    def test_chains_keep_current_verdict(self) -> None:
        for command in UNCHANGED_COMMANDS:
            with self.subTest(command=command):
                self.assertNotEqual(self.decide(command)[0], "allow")

    def test_shell_tools_agree(self) -> None:
        for command in ALLOWED_COMMANDS + INVALID_OPERAND_COMMANDS[:3]:
            verdicts = {tool: self.decide_in(command, self.root, tool)[0] for tool in SHELL_TOOLS}
            with self.subTest(command=command):
                self.assertEqual(len(set(verdicts.values())), 1, verdicts)


class NpmViewClientTest(unittest.TestCase):
    """Run the registered command gate hook and the pi adapter through the real gates."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name).resolve()
        self.repository = base / "repository"
        subprocess.run(["git", "init", "-q", "-b", "feat/npm-view-fixture", str(self.repository)],
                       check=True, capture_output=True)
        tools = base / "tools"
        _write_fake_npm(tools)
        self.environment = dict(os.environ)
        self.environment["PATH"] = os.pathsep.join((str(tools), os.environ.get("PATH", "")))

    def branch_hook_exit(self, client: str, command: str) -> int:
        """Return the exit code of the registered command gate hook for one command."""
        payload = {"hook_event_name": "PreToolUse", "permission_mode": "default", "cwd": str(self.repository),
                   "tool_name": "Bash", "tool_input": {"command": command}}
        environment = dict(self.environment, CLAUDE_PROJECT_DIR=str(self.repository))
        result = subprocess.run([sys.executable, str(BRANCH_HOOK), "--client", client],
                                input=json.dumps(payload), capture_output=True, text=True,
                                encoding="utf-8", env=environment,
                                timeout=TIMEOUT_SECONDS, check=False)
        return result.returncode

    def pi_decision(self, command: str) -> str:
        """Return the decision the pi adapter reaches for one shell command."""
        payload = {"tool": "bash", "arguments": {"command": command}, "cwd": str(self.repository)}
        result = subprocess.run([sys.executable, str(PI_ADAPTER), "--event", "tool"],
                                input=json.dumps(payload), capture_output=True, text=True,
                                encoding="utf-8", cwd=self.repository, env=self.environment,
                                timeout=TIMEOUT_SECONDS, check=False)
        return json.loads(result.stdout)["decision"]

    def test_hook_clients_agree(self) -> None:
        for client in HOOK_CLIENTS:
            with self.subTest(client=client):
                self.assertEqual(self.branch_hook_exit(client, ALLOWED_COMMANDS[0]), 0)
                self.assertEqual(self.branch_hook_exit(client, "npm view left-pad readme"), BLOCKING_EXIT)

    def test_pi_adapter_agrees(self) -> None:
        self.assertEqual(self.pi_decision(ALLOWED_COMMANDS[0]), "allow")
        self.assertEqual(self.pi_decision("npm view left-pad readme"), "deny")


if __name__ == "__main__":
    unittest.main()
