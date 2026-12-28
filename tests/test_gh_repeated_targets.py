#!/usr/bin/env python3
"""Every repository target of a gh command reaches the external owner check."""
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "hooks"))

import _gate_core

OWNER = "example-owner"
OWN = OWNER + "/example-repo"
EXTERNAL = "other-owner/other-repo"


def decide(args: list) -> str:
    """Return the gate decision for one GitHub CLI argument list."""
    return _gate_core.github_cli_verdict(args, repo_owner=OWNER)[0]


class RepeatedTargetTest(unittest.TestCase):
    """gh keeps the last target, so no earlier target clears a command."""

    def test_last_external_target_asks(self):
        for args in (["issue", "create", "--title", "x", "-R", OWN, "-R", EXTERNAL],
                     ["issue", "create", "--title", "x", "--repo", OWN, "--repo=" + EXTERNAL],
                     ["pr", "comment", "1", "-R" + OWN, "--repo", EXTERNAL],
                     ["pr", "close", "1", "-R", OWN, "-dR", EXTERNAL]):
            with self.subTest(args=args):
                self.assertEqual(decide(args), "ask")

    def test_target_shaped_value_asks(self):
        # The comment text looks like a target. The real target follows it.
        self.assertEqual(
            decide(["pr", "close", "1", "-c", "-dR" + OWN, "-R", EXTERNAL]), "ask")

    def test_unreadable_target_asks(self):
        self.assertEqual(
            decide(["issue", "create", "--title", "x", "-R", OWN, "-R", "$TARGET"]), "ask")

    def test_own_targets_pass(self):
        for args in (["issue", "create", "--title", "x", "-R", OWN],
                     ["issue", "create", "--title", "x", "-R", OWN, "-R", OWN.upper()]):
            with self.subTest(args=args):
                self.assertEqual(decide(args), "")


class RepeatedVisibilityTest(unittest.TestCase):
    """gh keeps the last visibility, so no earlier value clears a public one."""

    def test_any_public_value_denies(self):
        for args in (["repo", "edit", OWN, "--visibility", "private", "--visibility", "public"],
                     ["repo", "edit", OWN, "--visibility=internal", "--visibility=PUBLIC"],
                     ["repo", "edit", OWN, "--visibility", "private", "--visibility", "$LEVEL"]):
            with self.subTest(args=args):
                self.assertEqual(decide(args), "deny")

    def test_private_values_ask(self):
        for args in (["repo", "edit", OWN, "--visibility", "private"],
                     ["repo", "edit", OWN, "--enable-wiki"]):
            with self.subTest(args=args):
                self.assertEqual(decide(args), "ask")


if __name__ == "__main__":
    unittest.main()
