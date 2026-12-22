"""Ask before a shell write to a target the gate cannot resolve.

A write target such as `~/$NPMRC` names no startup file or .npmrc until the
shell expands it. The startup file check cannot rule out either file, so the
write asks. A source operand that holds an expansion does not decide where
the write lands, so it still passes.
"""
import unittest

from tests.test_gate_parity import _gate_core as core
from tests.test_gate_parity import bash, powershell

UNRESOLVED_REASON_TEXT = "a write to an unresolved path"
NPMRC_REASON_TEXT = "sets the npm registry and its token"
BASH_ASK_COMMANDS = (
    "cp x ~/$NPMRC",
    "echo a > $RC",
    'tee "$F"',
    "cp x `pwd`/.bashrc",
)
BASH_PASS_COMMANDS = (
    "cp $SRC notes.txt",
    "cat $FILE",
)


class UnresolvedWriteTargetTest(unittest.TestCase):
    """Ask for a write to an unresolved target and pass an unresolved source."""

    def test_bash_unresolved_target_asks(self):
        for command in BASH_ASK_COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(bash(command), "ask")

    def test_bash_unresolved_source_passes(self):
        for command in BASH_PASS_COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(bash(command), "")

    def test_profile_verdict_names_unresolved_target(self):
        decision, reason = core.profile_verdict("cp", ["x", "~/$NPMRC"], [])
        self.assertEqual(decision, "ask")
        self.assertIn(UNRESOLVED_REASON_TEXT, reason)

    def test_literal_npmrc_keeps_npm_reason(self):
        decision, reason = core.profile_verdict("cp", ["x", "~/.npmrc"], [])
        self.assertEqual(decision, "ask")
        self.assertIn(NPMRC_REASON_TEXT, reason)

    def test_powershell_unresolved_path_asks(self):
        self.assertEqual(powershell("Set-Content -Path $p -Value x"), "ask")


if __name__ == "__main__":
    unittest.main()
