"""Words after the end-of-options marker are operands, not options.

Git ends its option list at `--end-of-options` as it does at `--`. The first
class runs the installed Git to confirm how it reads the words that follow.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_gate_parity import BASH_HOOK, _decision
from tests.test_gate_parity import _gate_core as core
from tests.test_gate_parity import bash, powershell
from tests.test_staged_gate_edits import run_git

GATE_PATCH = "--- /dev/null\n+++ b/hooks/sample.py\n@@ -0,0 +1 @@\n+B\n"
MARKED_CLEAN = "git clean -fdx --end-of-options . -n"
MARKED_APPLY = "git apply change.patch --end-of-options --check"


class MarkerCase(unittest.TestCase):
    """Build a scratch repository with one untracked file and one patch."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        run_git(self.root, "init", "-q", "-b", "main")
        (self.root / "change.patch").write_bytes(GATE_PATCH.encode("ascii"))


class InstalledGitTest(MarkerCase):
    """The installed Git reads a later flag as a path."""

    def test_marked_clean_deletes(self) -> None:
        untracked = self.root / "notes.txt"
        untracked.write_text("text\n", encoding="utf-8")
        run_git(self.root, "clean", "-fdx", "--end-of-options", ".", "-n")
        self.assertFalse(untracked.exists())

    def test_marked_apply_writes(self) -> None:
        # Git applies the first patch before it fails to open a second one.
        with self.assertRaises(subprocess.CalledProcessError):
            run_git(self.root, "apply", "change.patch", "--end-of-options", "--check")
        self.assertTrue((self.root / "hooks" / "sample.py").is_file())


class MarkerVerdictTest(MarkerCase):
    """The gates judge a later flag as an operand."""

    def test_marked_clean_asks(self) -> None:
        for name, gate in (("bash", bash), ("powershell", powershell)):
            with self.subTest(gate=name):
                self.assertEqual(gate(MARKED_CLEAN), "ask")

    def test_early_report_flag_passes(self) -> None:
        self.assertEqual(bash("git clean -n --end-of-options ."), "")

    def test_exclude_marker_stays_pattern(self) -> None:
        self.assertEqual(bash("git clean -fdx -e --end-of-options -n"), "")

    def test_marked_apply_denies(self) -> None:
        self.assertEqual(
            _decision(BASH_HOOK, "Bash", MARKED_APPLY, cwd=str(self.root)), "deny")

    def test_marker_splits_operands(self) -> None:
        self.assertEqual(
            core._split_preview_arguments(["-q", "--end-of-options", "--abort"], frozenset()),
            ([("-q", "")], ["--abort"]))


if __name__ == "__main__":
    unittest.main()
