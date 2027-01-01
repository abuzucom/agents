"""Tokens before an env -S expansion stay visible to the wrapper checks.

env -S replaces its operand with several words. The wrapper checks read the
words that ran before that expansion, whatever length the expansion has.
"""
import unittest

from tests.read_only_branch_support import BranchFixture, decision
from tests.test_gate_parity import bash

FEATURE_BRANCH = "fix/example"
HIDDEN_WRAPPERS = (
    'env -C /other/repo -S "git commit -a -m x"',
    'env -C /other/repo -S "git status"',
    'env -u HOME -S "git status --short --branch"',
    'sudo env -S "cat a b c"',
    'xargs env -S "cp -f -- /tmp/payload"',
    'nice env -S "ls a b"',
)
PLAIN_WRAPPERS = ('env -S "git status"', "env git status", "command git status", "git status")


class EnvSplitPrefixTest(unittest.TestCase):
    """The branch hook denies a wrapper that an env -S expansion follows."""

    def test_hidden_wrappers_deny(self) -> None:
        fixture = BranchFixture(self, FEATURE_BRANCH)
        for command in HIDDEN_WRAPPERS:
            with self.subTest(command=command):
                self.assertEqual(decision(fixture.shell(command)), "deny")

    def test_plain_wrappers_pass(self) -> None:
        fixture = BranchFixture(self, FEATURE_BRANCH)
        for command in PLAIN_WRAPPERS:
            with self.subTest(command=command):
                result = fixture.shell(command)
                self.assertEqual(decision(result), "allow", result.stderr)

    def test_xargs_delete_asks(self) -> None:
        self.assertEqual(bash('xargs env -S "rm -f a b"'), "ask")


if __name__ == "__main__":
    unittest.main()
