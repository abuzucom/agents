#!/usr/bin/env python3
"""Test the gate manifest conflict check in the pre-merge safety script."""
import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPOSITORY_ROOT / "scripts" / "check_merge_safety.py"
BASE_BRANCH = "feat/base"
GIT_TIMEOUT_SECONDS = 60
CONFLICT_PREFIX = "gate manifest would conflict"
ISOLATED_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Test Author",
    "GIT_COMMITTER_EMAIL": "author@example.invalid",
}


def load_script():
    """Load the merge safety script from its checked-in path."""
    spec = importlib.util.spec_from_file_location("check_merge_safety", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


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


def branch_with(root: Path, branch: str, relative: str, content: str) -> None:
    """Create one branch from the base that changes a single file."""
    run_git(root, "switch", "--quiet", "-c", branch, BASE_BRANCH)
    commit_file(root, relative, content)
    run_git(root, "switch", "--quiet", BASE_BRANCH)


class MergeSafetyManifestConflictTest(unittest.TestCase):
    """The safety script names a gate manifest that a merge would conflict on."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.script = load_script()
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        run_git(cls.root, "init", "--quiet", f"--initial-branch={BASE_BRANCH}")
        commit_file(cls.root, "shared-files.json", '{"a": "1"}\n')
        commit_file(cls.root, "notes.txt", "one\n")
        branch_with(cls.root, "feat/manifest", "shared-files.json", '{"a": "2"}\n')
        branch_with(cls.root, "feat/notes", "notes.txt", "two\n")
        branch_with(cls.root, "feat/clean", "added.txt", "new\n")
        commit_file(cls.root, "shared-files.json", '{"a": "3"}\n')
        commit_file(cls.root, "notes.txt", "three\n")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.directory.cleanup()

    def test_manifest_conflict_names_file(self) -> None:
        errors = self.script.manifest_conflict_errors(self.root, "feat/manifest")
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(CONFLICT_PREFIX, errors[0])
        self.assertIn("shared-files.json", errors[0])

    def test_ordinary_conflict_passes_check(self) -> None:
        self.assertEqual(self.script.manifest_conflict_errors(self.root, "feat/notes"), [])

    def test_clean_merge_passes_check(self) -> None:
        self.assertEqual(self.script.manifest_conflict_errors(self.root, "feat/clean"), [])

    def test_missing_target_skips_check(self) -> None:
        self.assertEqual(self.script.manifest_conflict_errors(self.root, "feat/missing"), [])

    def test_verdict_includes_manifest_conflict(self) -> None:
        code, errors = self.script.verify_merge_safety("feat/manifest", self.root)
        self.assertEqual(code, 1)
        self.assertTrue(any(CONFLICT_PREFIX in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
