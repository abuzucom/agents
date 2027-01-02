"""Repository discovery stops at a directory that is itself a Git directory.

Git treats a directory with HEAD, objects, and refs as a repository and reads
its config. The first class runs the installed Git to confirm that behavior.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.read_only_branch_support import BranchFixture, decision
from tests.test_gate_parity import BASH_HOOK, CMD_HOOK, POWERSHELL_HOOK, _decision
from tests.test_gate_parity import _gate_core as core
from tests.test_staged_gate_edits import run_git

COMMAND_TIMEOUT_SECONDS = 15
GATE_HOOKS = (("bash", BASH_HOOK, "Bash"), ("powershell", POWERSHELL_HOOK, "PowerShell"),
              ("cmd", CMD_HOOK, "Cmd"))
EXECUTABLE_CONFIG = "[core]\n\tfsmonitor = /tmp/helper\n"


def write_git_directory(directory: Path, config: str, branch: str = "main") -> None:
    """Create the entries Git needs to accept `directory` as a repository."""
    (directory / "objects").mkdir(parents=True)
    (directory / "refs" / "heads").mkdir(parents=True)
    (directory / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")
    (directory / "config").write_text(config, encoding="utf-8")


class DirectoryCase(unittest.TestCase):
    """Build a repository that holds an embedded Git directory."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        run_git(self.root, "init", "-q", "-b", "main")
        self.embedded = self.root / "vendor" / "embedded.git"


@unittest.skipUnless(os.name == "posix", "the helper is a POSIX shell script")
class InstalledGitTest(DirectoryCase):
    """The installed Git runs a program that the embedded config names."""

    def test_embedded_config_runs_program(self) -> None:
        marker = self.root / "ran.txt"
        helper = self.root / "helper.sh"
        helper.write_text(f"#!/bin/sh\necho ran > '{marker}'\n", encoding="utf-8")
        helper.chmod(0o700)
        worktree = self.root / "tree"
        worktree.mkdir()
        write_git_directory(self.embedded, "[core]\n\trepositoryformatversion = 0\n"
                            f"\tworktree = {worktree}\n\tfsmonitor = {helper}\n")
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("GIT_")}
        environment.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})
        subprocess.run([shutil.which("git"), "-C", str(self.embedded), "status"],
                       env=environment, capture_output=True, check=False,
                       timeout=COMMAND_TIMEOUT_SECONDS)
        self.assertTrue(marker.is_file())


class EmbeddedConfigTest(DirectoryCase):
    """Every shell gate reads the config of the embedded directory."""

    def test_embedded_config_asks(self) -> None:
        write_git_directory(self.embedded, EXECUTABLE_CONFIG)
        for name, hook, tool in GATE_HOOKS:
            with self.subTest(gate=name):
                self.assertEqual(_decision(hook, tool, "git -C vendor/embedded.git status",
                                           cwd=str(self.root)), "ask")

    def test_common_directory_config_asks(self) -> None:
        shared = self.root / "shared"
        write_git_directory(shared, EXECUTABLE_CONFIG)
        self.embedded.mkdir(parents=True)
        (self.embedded / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (self.embedded / "commondir").write_text("../../shared\n", encoding="utf-8")
        self.assertEqual(_decision(BASH_HOOK, "Bash", "git -C vendor/embedded.git status",
                                   cwd=str(self.root)), "ask")

    def test_partial_directory_continues_upward(self) -> None:
        self.embedded.mkdir(parents=True)
        (self.embedded / "HEAD").write_text("notes\n", encoding="utf-8")
        self.assertEqual(core._discover_dot_git(str(self.embedded)),
                         (str(self.root / ".git"), ""))

    def test_git_directory_finds_itself(self) -> None:
        self.assertEqual(core._discover_dot_git(str(self.root / ".git" / "refs")),
                         (str(self.root / ".git"), ""))


class EmbeddedBranchTest(unittest.TestCase):
    """The branch hook reads the branch of the embedded directory."""

    def test_embedded_branch_decides(self) -> None:
        for branch, expected in (("main", "deny"), ("fix/example", "allow")):
            with self.subTest(branch=branch):
                fixture = BranchFixture(self, "fix/example")
                write_git_directory(fixture.root / "embedded.git", "[core]\n\tbare = true\n",
                                    branch)
                result = fixture.shell("git -C embedded.git log")
                self.assertEqual(decision(result), expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
