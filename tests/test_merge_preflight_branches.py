#!/usr/bin/env python3
"""Test the operand, global option, and failure paths of the merge preflight."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY_ROOT / "hooks"))
import _gate_core

BASE_BRANCH = "feat/base"
GIT_TIMEOUT_SECONDS = 60
ISOLATED_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Test Author",
    "GIT_COMMITTER_EMAIL": "author@example.invalid",
}


def run_git(root: Path, *args: str) -> None:
    """Run one isolated Git command and fail the setup on error."""
    subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        env={**os.environ, **ISOLATED_ENVIRONMENT},
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )


def commit_file(root: Path, relative: str, content: str) -> None:
    """Write one file and commit it on the current branch."""
    (root / relative).write_text(content, encoding="utf-8")
    run_git(root, "add", relative)
    run_git(root, "commit", "--quiet", "-m", relative)


def resolve_commit(root: Path, branch: str) -> str:
    """Return the full commit ID one branch points to."""
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--verify", f"{branch}^{{commit}}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, **ISOLATED_ENVIRONMENT},
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )
    return result.stdout.strip()


def build_repository(root: Path) -> None:
    """Build a base branch, a manifest conflict, and an unrelated history."""
    run_git(root, "init", "--quiet", f"--initial-branch={BASE_BRANCH}")
    commit_file(root, "shared-files.json", '{"a": "1"}\n')
    run_git(root, "switch", "--quiet", "-c", "feat/manifest")
    commit_file(root, "shared-files.json", '{"a": "2"}\n')
    run_git(root, "switch", "--quiet", "--orphan", "feat/unrelated")
    commit_file(root, "other.txt", "unrelated\n")
    run_git(root, "switch", "--quiet", BASE_BRANCH)
    commit_file(root, "shared-files.json", '{"a": "3"}\n')


class MergePreflightBranchTest(unittest.TestCase):
    """Every operand and option form reaches a deliberate verdict."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        build_repository(cls.root)
        # The gate accepts only a full commit ID, so each case merges the
        # commit its branch points to.
        cls.manifest_id = resolve_commit(cls.root, "feat/manifest")
        cls.unrelated_id = resolve_commit(cls.root, "feat/unrelated")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.directory.cleanup()

    def verdict(self, args: list, cwd: str = "") -> tuple:
        """Return the shared core verdict for one git argument list."""
        return _gate_core.git_verdict(args, cwd or str(self.root))

    def test_directory_option_reaches_repository(self) -> None:
        with tempfile.TemporaryDirectory() as elsewhere:
            decision, reason = self.verdict(
                ["-C", str(self.root), "merge", self.manifest_id], elsewhere)
        self.assertEqual(decision, "deny")
        self.assertIn("shared-files.json", reason)

    def test_config_option_denies_merge(self) -> None:
        decision, reason = self.verdict(["-c", "x.y=z", "merge", self.manifest_id])
        self.assertEqual(decision, "deny")
        self.assertIn("global options other than -C", reason)

    def test_dangling_directory_option_denies(self) -> None:
        self.assertEqual(_gate_core._merge_directory(["-C"], str(self.root)), "")

    def test_message_value_skips_operand(self) -> None:
        decision, reason = self.verdict(["merge", "-m", "note", self.manifest_id])
        self.assertEqual(decision, "deny")
        self.assertIn("shared-files.json", reason)

    def test_separator_marks_target(self) -> None:
        decision, reason = self.verdict(["merge", "--no-ff", "--", self.manifest_id])
        self.assertEqual(decision, "deny")
        self.assertIn("shared-files.json", reason)

    def test_unrelated_history_denies_trial(self) -> None:
        decision, reason = self.verdict(["merge", self.unrelated_id])
        self.assertEqual(decision, "deny")
        self.assertIn("trial merge failed", reason)

    def test_unrelated_option_reaches_trial(self) -> None:
        decision, _reason = self.verdict(
            ["merge", "--allow-unrelated-histories", self.unrelated_id])
        self.assertEqual(decision, "")

    def test_missing_git_denies_merge(self) -> None:
        with tempfile.TemporaryDirectory() as empty, \
                patch.dict(os.environ, {"PATH": empty}):
            decision, reason = self.verdict(["merge", self.manifest_id])
        self.assertEqual(decision, "deny")
        self.assertIn("does not resolve", reason)


if __name__ == "__main__":
    unittest.main()
