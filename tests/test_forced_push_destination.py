"""A forced push to a remote stable branch denies.

The branch gate reads only the local checked-out branch. A forced push from
a feature branch can still name a stable branch as its destination. The
command gate therefore reads the refspec destination. A forced push with no
named destination denies, because the configured upstream can be a stable
branch. A forced push to a feature destination keeps its consent route.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

# discover -s tests puts this directory on the path; a direct
# `unittest tests.<module>` run does not, and CI uses both.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_block_destructive_bash import BLOCKING_EXIT_CODE, run_hook, run_hook_in
from test_tag_push_resolution import _gate_core

STABLE_DESTINATION_PUSHES = (
    "git push --force-with-lease origin HEAD:main",
    "git push -f origin main",
    "git push origin +HEAD:main",
    "git push --force origin refs/heads/main",
    "git push --force-if-includes origin HEAD:develop",
    "git push --force origin feat/x:test",
    "git push --force origin HEAD:Main",
    "git push --force origin HEAD:master",
)

UNNAMED_DESTINATION_PUSHES = (
    "git push --force",
    "git push --force-with-lease",
    "git push --force origin",
    "git push --force origin HEAD",
    "git push --force origin @",
    "git push --force origin 'refs/heads/*'",
    "git push --mirror origin",
    "git push --force --all origin",
)

FEATURE_DESTINATION_PUSHES = (
    "git push --force-with-lease origin feat/x",
    "git push --force origin HEAD:feat/x",
    "git push origin +feat/x",
)

MALFORMED_PRIMARY_BRANCH = b"one\ntwo\n"
PRIMARY_BRANCH_RECOVERY = "Fix hooks/primary-branch.txt, then name a feature branch destination"
REPOSITORY_LOCATION_RECOVERY = ("Fix the repository location, then name a feature "
                                "branch destination")


class ForcedPushDestinationTest(unittest.TestCase):
    """The destination of a forced push decides deny or ask."""

    def assert_denied(self, commands: tuple) -> None:
        """Assert that every command denies with the blocking exit code."""
        for command in commands:
            with self.subTest(command=command):
                code, decision = run_hook(command)
                self.assertEqual(decision, "deny")
                self.assertEqual(code, BLOCKING_EXIT_CODE)

    def test_forced_push_stable_destination_denies(self):
        self.assert_denied(STABLE_DESTINATION_PUSHES)

    def test_forced_push_without_destination_denies(self):
        self.assert_denied(UNNAMED_DESTINATION_PUSHES)

    def test_forced_push_feature_destination_asks(self):
        for command in FEATURE_DESTINATION_PUSHES:
            with self.subTest(command=command):
                code, decision = run_hook(command)
                self.assertEqual(decision, "ask")
                self.assertEqual(code, 0)

    def test_unforced_push_stable_unchanged(self):
        code, decision = run_hook("git push origin main")
        self.assertEqual(decision, "")
        self.assertEqual(code, 0)

    def test_malformed_primary_branch_denies(self):
        with tempfile.TemporaryDirectory() as directory:
            hooks = Path(directory) / "hooks"
            hooks.mkdir()
            (hooks / "primary-branch.txt").write_bytes(MALFORMED_PRIMARY_BRANCH)
            code, decision = run_hook_in(
                "git push --force-with-lease origin feat/x", directory)
        self.assertEqual(decision, "deny")
        self.assertEqual(code, BLOCKING_EXIT_CODE)

    def test_malformed_primary_branch_names_recovery(self):
        """The deny reason names the file and the recovery step."""
        with tempfile.TemporaryDirectory() as directory:
            hooks = Path(directory) / "hooks"
            hooks.mkdir()
            (hooks / "primary-branch.txt").write_bytes(MALFORMED_PRIMARY_BRANCH)
            decision, reason = _gate_core.git_verdict(
                ["push", "--force", "origin", "feat/x"], directory, [])
        self.assertEqual(decision, "deny")
        self.assertIn(PRIMARY_BRANCH_RECOVERY, reason)

    def test_unresolved_repository_location_denies(self):
        """An unresolved GIT_DIR leaves the stable branches unknown."""
        with tempfile.TemporaryDirectory() as directory:
            verdict = _gate_core.git_verdict(
                ["push", "--force", "origin", "feat/x"], directory, [("GIT_DIR", "")])
        self.assertEqual(verdict[0], "deny")
        self.assertIn(REPOSITORY_LOCATION_RECOVERY, verdict[1])

    def test_plain_directory_feature_push_asks(self):
        """The malformed file, not the plain directory, causes the deny above."""
        with tempfile.TemporaryDirectory() as directory:
            code, decision = run_hook_in(
                "git push --force-with-lease origin feat/x", directory)
        self.assertEqual(decision, "ask")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
