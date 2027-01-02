"""Repository discovery accepts only a directory that Git accepts.

Git checks the HEAD content and the objects and refs directories before it
treats a directory as a repository. A directory that fails the check must not
hide the config of the repository above it.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_gate_parity import BASH_HOOK, _decision
from tests.test_gate_parity import _gate_core as core
from tests.test_staged_gate_edits import run_git

COMMAND_TIMEOUT_SECONDS = 15
SHA1_LENGTH = 40
VALID_HEADS = ("ref: refs/heads/main\n", "ref:\trefs/heads/main\n", "a" * SHA1_LENGTH + "\n")
INVALID_HEADS = ("notes\n", "", "ref: heads/main\n", "a" * (SHA1_LENGTH - 1) + "\n")
ENVIRONMENT = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
ENVIRONMENT.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull})


class DirectoryValidationTest(unittest.TestCase):
    """The gate and the installed Git select the same repository."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        run_git(self.root, "init", "-q", "-b", "main")
        self.nested = self.root / "nested"
        for name in ("objects", "refs"):
            (self.nested / name).mkdir(parents=True)

    def read_git_choice(self) -> Path:
        """Return the Git directory the installed Git selects from `nested`."""
        result = subprocess.run(
            [shutil.which("git"), "-C", str(self.nested), "rev-parse", "--absolute-git-dir"],
            env=ENVIRONMENT, capture_output=True, text=True, check=True,
            timeout=COMMAND_TIMEOUT_SECONDS)
        return Path(result.stdout.strip()).resolve()

    def assert_same_choice(self, expected: Path) -> None:
        """Assert that the gate and the installed Git both select `expected`."""
        self.assertEqual(self.read_git_choice(), expected)
        self.assertEqual(core._discover_dot_git(str(self.nested)), (str(expected), ""))

    def test_valid_heads_select_directory(self) -> None:
        for head in VALID_HEADS:
            with self.subTest(head=head):
                (self.nested / "HEAD").write_text(head, encoding="utf-8")
                self.assert_same_choice(self.nested)

    def test_invalid_heads_continue_upward(self) -> None:
        for head in INVALID_HEADS:
            with self.subTest(head=head):
                (self.nested / "HEAD").write_text(head, encoding="utf-8")
                self.assert_same_choice(self.root / ".git")

    def test_empty_common_directory_continues(self) -> None:
        (self.nested / "HEAD").write_text(VALID_HEADS[0], encoding="utf-8")
        (self.nested / "commondir").write_text("../shared\n", encoding="utf-8")
        (self.root / "shared").mkdir()
        self.assert_same_choice(self.root / ".git")

    def test_invalid_head_keeps_config(self) -> None:
        (self.nested / "HEAD").write_text(INVALID_HEADS[0], encoding="utf-8")
        run_git(self.root, "config", "core.fsmonitor", "/tmp/helper")
        self.assertEqual(
            _decision(BASH_HOOK, "Bash", "git -C nested status", cwd=str(self.root)), "ask")

    def test_object_directory_variable_asks(self) -> None:
        # Git skips the objects check when this variable names another store.
        for command in ("GIT_OBJECT_DIRECTORY=/tmp/store git -C nested status",
                        "export GIT_OBJECT_DIRECTORY=/tmp/store"):
            with self.subTest(command=command):
                self.assertEqual(
                    _decision(BASH_HOOK, "Bash", command, cwd=str(self.root)), "ask")

    def test_unreadable_common_directory_asks(self) -> None:
        (self.nested / "HEAD").write_text(VALID_HEADS[0], encoding="utf-8")
        (self.nested / "commondir").write_bytes(b"\xff\xfe\n")
        self.assertEqual(
            _decision(BASH_HOOK, "Bash", "git -C nested status", cwd=str(self.root)), "ask")

    def test_directory_head_continues_upward(self) -> None:
        (self.nested / "HEAD").mkdir()
        self.assertEqual(core._discover_dot_git(str(self.nested)),
                         (str(self.root / ".git"), ""))

    @unittest.skipUnless(os.name == "posix", "needs POSIX symbolic links")
    def test_linked_head_selects_directory(self) -> None:
        (self.nested / "HEAD").symlink_to("refs/heads/main")
        self.assert_same_choice(self.nested)


if __name__ == "__main__":
    unittest.main()
