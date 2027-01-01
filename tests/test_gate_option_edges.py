"""Edge spellings of copy options, control flags, and quoted patch names."""
import tempfile
import unittest
from pathlib import Path

from tests.test_gate_parity import BASH_HOOK, _decision
from tests.test_gate_parity import _gate_core as core
from tests.test_gate_parity import bash
from tests.test_staged_gate_edits import run_git

LONG_COPY_OPTIONS = ("--recursive", "--preserve=mode", "--no-clobber")
SINGLE_ESCAPES = (("\\t", "\t"), ("\\n", "\n"), ("\\\\", "\\"), ('\\"', '"'))
BARE_CONTROLS = ("git cherry-pick --quit", "git revert --continue", "git rebase --abort")
TRAILING_CONTROLS = ("git merge --no-verify --abort", "git rebase --quiet --abort")
UNCLOSED_NAME_PATCH = '--- /dev/null\n+++ "b/hooks/sample.py\n@@ -0,0 +1 @@\n+B\n'


class OptionEdgeTest(unittest.TestCase):
    """Less common spellings keep the verdict of the common form."""

    def test_long_copy_options_keep_targets(self) -> None:
        for option in LONG_COPY_OPTIONS:
            with self.subTest(option=option):
                self.assertEqual(bash(f"cp {option} /tmp/payload tests/"), "ask")
                self.assertEqual(bash(f"cp {option} notes.txt docs/"), "")

    def test_missing_test_directory_asks(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(
                _decision(BASH_HOOK, "Bash", "cp /tmp/payload tests", cwd=root), "ask")

    def test_bare_controls_pass(self) -> None:
        for command in BARE_CONTROLS:
            with self.subTest(command=command):
                self.assertNotEqual(bash(command), "deny")

    def test_trailing_controls_deny(self) -> None:
        for command in TRAILING_CONTROLS:
            with self.subTest(command=command):
                self.assertEqual(bash(command), "deny")


class PatchEscapeTest(unittest.TestCase):
    """Single-character escapes decode, and a malformed name denies."""

    def test_single_escapes_decode(self) -> None:
        for escape, character in SINGLE_ESCAPES:
            with self.subTest(escape=escape):
                self.assertEqual(core._decode_quoted_name(f'"a/x{escape}y" rest'),
                                 (f"a/x{character}y", " rest"))

    def test_unclosed_name_reaches_gate(self) -> None:
        # Git reads a malformed quoted name literally, so the patch still lands.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            run_git(root, "init", "-q", "-b", "main")
            patch = root / "change.patch"
            patch.write_bytes(UNCLOSED_NAME_PATCH.encode("ascii"))
            self.assertEqual(
                _decision(BASH_HOOK, "Bash", "git apply change.patch", cwd=str(root)), "deny")
            run_git(root, "apply", "change.patch")
            self.assertTrue((root / "hooks" / "sample.py").is_file())


if __name__ == "__main__":
    unittest.main()
