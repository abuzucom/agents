"""Behavioral tests for the merge attribute on gate manifests."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
GATE_MANIFESTS = (
    "shared-files.json",
    "policy-digests.json",
    ".claude/settings.json",
    ".codex/hooks.json",
    ".gemini/settings.json",
    ".agents/hooks.json",
    "hooks/claude-code-settings.example.json",
)
MERGE_CONFLICT_EXIT_CODE = 1
CONFLICT_MARKER = "<" * 7
GIT_TIMEOUT_SECONDS = 60
ISOLATED_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Test Author",
    "GIT_COMMITTER_EMAIL": "author@example.invalid",
}


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess:
    """Run one isolated Git command in a repository and return the result."""
    environment = {**os.environ, **ISOLATED_ENVIRONMENT}
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=environment,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )


def commit_manifest(root: Path, content: dict, message: str) -> None:
    """Write the manifest and commit it on the current branch."""
    manifest = root / "shared-files.json"
    manifest.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    run_git(root, "add", "shared-files.json")
    run_git(root, "commit", "--quiet", "-m", message)


class GitattributesManifestMergeTest(unittest.TestCase):
    """Verify that a manifest conflict keeps a parseable working copy."""

    def test_manifests_declare_binary_merge(self) -> None:
        for relative in GATE_MANIFESTS:
            with self.subTest(path=relative):
                result = run_git(REPOSITORY_ROOT, "check-attr", "merge", "--", relative)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout.strip(), f"{relative}: merge: binary"
                )

    def test_conflicted_manifest_stays_parseable(self) -> None:
        attributes = (REPOSITORY_ROOT / ".gitattributes").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            run_git(root, "init", "--quiet", "--initial-branch=main")
            (root / ".gitattributes").write_text(attributes, encoding="utf-8")
            run_git(root, "add", ".gitattributes")
            commit_manifest(root, {"shared": {"a": "1"}}, "base")
            run_git(root, "switch", "--quiet", "-c", "feature")
            commit_manifest(root, {"shared": {"a": "2"}}, "feature")
            run_git(root, "switch", "--quiet", "main")
            commit_manifest(root, {"shared": {"a": "3"}}, "main")
            merge = run_git(root, "merge", "--no-edit", "feature")
            text = (root / "shared-files.json").read_text(encoding="utf-8")
        self.assertEqual(merge.returncode, MERGE_CONFLICT_EXIT_CODE, merge.stdout)
        self.assertNotIn(CONFLICT_MARKER, text)
        self.assertEqual(json.loads(text), {"shared": {"a": "3"}})


if __name__ == "__main__":
    unittest.main()
