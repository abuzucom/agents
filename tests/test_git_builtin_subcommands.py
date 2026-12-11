"""Git merge-base and merge-tree resolve as built-in subcommands.

Git never lets an alias shadow a built-in command. The gates must not
report either subcommand as an unresolved alias. merge-base only reads.
merge-tree writes unreachable objects only. Plan mode still refuses it,
and an exec-capable merge driver in config still asks.
"""
import subprocess
import tempfile
import unittest

from tests.test_enforce_branch_name import REPO_ROOT, hook

core = hook.core
MERGE_BASE = ["merge-base", "HEAD", "HEAD"]
MERGE_TREE = ["merge-tree", "--write-tree", "HEAD", "HEAD"]
DRIVER_KEY = "merge.custom.driver"
DRIVER_VALUE = "program %O %A %B"
DRIVER_SETTING = ["-c", f"{DRIVER_KEY}={DRIVER_VALUE}"]
GIT_TIMEOUT_SECONDS = 30


def run_git(directory: str, *arguments: str) -> None:
    """Run one fixed git command in `directory` and fail on a nonzero exit."""
    subprocess.run(["git", "-C", directory, *arguments], check=True,
                   capture_output=True, timeout=GIT_TIMEOUT_SECONDS)


class GitBuiltinSubcommandTest(unittest.TestCase):
    """Resolve merge-base and merge-tree without alias lookup."""

    def assert_passes_like_status(self, command: str) -> None:
        """Assert the shell gate gives `command` the result it gives a plain read."""
        allowed = hook.command_execution_violation("git status", str(REPO_ROOT), "Bash")
        violation = hook.command_execution_violation(command, str(REPO_ROOT), "Bash")
        self.assertEqual(allowed[1], "")
        self.assertEqual(violation, allowed)

    def test_merge_base_resolves_builtin(self):
        self.assert_passes_like_status("git merge-base HEAD origin/main")

    def test_merge_tree_resolves_builtin(self):
        self.assert_passes_like_status("git merge-tree --write-tree HEAD origin/main")

    def test_merge_subcommands_skip_alias_lookup(self):
        for subcommand in ("merge-base", "merge-tree"):
            with self.subTest(subcommand=subcommand):
                name, arguments, reason = core.resolve_branch_alias(subcommand, ["HEAD"], {})
                self.assertEqual((name, arguments, reason), (subcommand, ["HEAD"], ""))

    def test_merge_base_reads_without_prompt(self):
        self.assertEqual(core.git_verdict(MERGE_BASE, str(REPO_ROOT)), ("", ""))

    def test_merge_tree_reads_without_prompt(self):
        self.assertEqual(core.git_verdict(MERGE_TREE, str(REPO_ROOT)), ("", ""))

    def test_merge_tree_driver_option_asks(self):
        decision, reason = core.git_verdict(DRIVER_SETTING + MERGE_TREE, str(REPO_ROOT))
        self.assertEqual(decision, "ask")
        self.assertIn(DRIVER_KEY, reason)

    def test_merge_tree_repository_driver_asks(self):
        with tempfile.TemporaryDirectory() as directory:
            run_git(directory, "init", "--quiet")
            run_git(directory, "config", DRIVER_KEY, DRIVER_VALUE)
            decision, reason = core.git_verdict(MERGE_TREE, directory)
        self.assertEqual(decision, "ask")
        self.assertIn(DRIVER_KEY, reason)

    def test_merge_base_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            expected = core.git_verdict(["status"], directory)
            self.assertEqual(core.git_verdict(MERGE_BASE, directory), expected)

    def test_plan_mode_allows_merge_base(self):
        base = core.git_verdict(MERGE_BASE, str(REPO_ROOT))
        verdict = core.plan_mode_git_verdict(core.PLAN_MODE, MERGE_BASE, str(REPO_ROOT), [], base)
        self.assertEqual(verdict, ("", ""))

    def test_plan_mode_denies_merge_tree(self):
        base = core.git_verdict(MERGE_TREE, str(REPO_ROOT))
        decision, reason = core.plan_mode_git_verdict(
            core.PLAN_MODE, MERGE_TREE, str(REPO_ROOT), [], base)
        self.assertEqual(decision, "deny")
        self.assertIn("merge-tree", reason)
        self.assertIn("Plan mode permits inspection only", reason)

    def test_merge_base_classified_as_read(self):
        self.assertIn("merge-base", core.READ_SUBCOMMANDS)
        self.assertIn("merge-base", core.PLAN_MODE_GIT_SUBCOMMANDS)

    def test_merge_tree_classified_apart(self):
        self.assertIn("merge-tree", core.DRIVER_CHECKED_INSPECTIONS)
        self.assertNotIn("merge-tree", core.READ_SUBCOMMANDS)
        self.assertNotIn("merge-tree", core.PLAN_MODE_GIT_SUBCOMMANDS)
        self.assertFalse(core.READ_SUBCOMMANDS & core.DRIVER_CHECKED_INSPECTIONS)


if __name__ == "__main__":
    unittest.main()
