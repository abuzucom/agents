#!/usr/bin/env python3
"""The pi extension pin names bytes that its source repository holds.

Each fixture builds a real Git repository as the extension source and a pin
manifest beside it. The checker fetches `main` of that source. It compares
the SHA-256 digest of every pinned file with the bytes at the pinned commit.
"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from scripts import check_pi_extension_source

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "sync-check.yml"
WORKFLOW_COMMAND = "python scripts/check_pi_extension_source.py"
EXTENSION_DIRECTORY = Path("integrations") / "pi"
EXTENSION_NAME = "agents-gate.ts"
FIRST_BYTES = b"export const version = 1;\n"
SECOND_BYTES = b"export const version = 2;\n"
ABSENT_COMMIT = "0" * 40
GIT_TIMEOUT_SECONDS = 60
OUTSIDE_MAIN = "is not part of main"
# A limit in the past expires before any Git command can finish.
EXPIRED_TIMEOUT_SECONDS = -1


def run_git(repository: Path, *arguments: str) -> str:
    """Run one Git command in a fixture repository and return its output."""
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("GIT_")}
    environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    identity = ("-c", "user.name=Test User", "-c", "user.email=test@example.com",
                "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false")
    result = subprocess.run(["git", *identity, *arguments], cwd=repository, env=environment,
                            capture_output=True, text=True, timeout=GIT_TIMEOUT_SECONDS,
                            check=True)
    return result.stdout.strip()


class SourceFixtureTest(unittest.TestCase):
    """The checker compares a pin manifest with a real source repository."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.source = Path(temporary.name) / "source"
        self.root = Path(temporary.name) / "adopter"
        (self.source / EXTENSION_DIRECTORY).mkdir(parents=True)
        (self.root / EXTENSION_DIRECTORY).mkdir(parents=True)
        run_git(self.source, "init", "-q", "-b", "main")
        self.first_commit = self.commit_extension(FIRST_BYTES)
        self.second_commit = self.commit_extension(SECOND_BYTES)

    def commit_extension(self, content: bytes) -> str:
        """Commit one extension version to the source and return the commit ID."""
        (self.source / EXTENSION_DIRECTORY / EXTENSION_NAME).write_bytes(content)
        run_git(self.source, "add", "--all")
        run_git(self.source, "commit", "-q", "-m", "feat: change the extension")
        return run_git(self.source, "rev-parse", "HEAD")

    def write_pin(self, commit: str, files: dict) -> None:
        """Write a pin manifest that names one commit and file contents."""
        document = {
            "source": {"repository": "abuzucom/pi-neapple-pizza", "commit": commit},
            "files": {name: hashlib.sha256(content).hexdigest()
                      for name, content in files.items()}}
        (self.root / EXTENSION_DIRECTORY / "pin.json").write_text(
            json.dumps(document), encoding="utf-8")

    def find_problems(self) -> list:
        """Return the problems of the current pin against the fixture source."""
        return check_pi_extension_source.find_source_problems(self.root, self.source.as_uri())

    def assert_one_problem(self, *texts: str) -> None:
        """Require exactly one problem that holds every text."""
        problems = self.find_problems()
        self.assertEqual(len(problems), 1, problems)
        for text in texts:
            self.assertIn(text, problems[0])

    def assert_git_failure(self) -> None:
        """Require one problem that names the source and a failed exit code."""
        self.assert_one_problem(check_pi_extension_source.SOURCE_REPOSITORY,
                                "Check that Git runs")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                check_pi_extension_source.main(["--root", str(self.root)]), 1)

    def test_main_commit_passes(self) -> None:
        self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
        self.assertEqual(self.find_problems(), [])

    def test_older_main_commit_passes(self) -> None:
        self.write_pin(self.first_commit, {EXTENSION_NAME: FIRST_BYTES})
        self.assertEqual(self.find_problems(), [])

    def test_other_digest_fails(self) -> None:
        self.write_pin(self.first_commit, {EXTENSION_NAME: SECOND_BYTES})
        self.assert_one_problem(EXTENSION_NAME, "has another SHA-256 digest")

    def test_absent_commit_fails(self) -> None:
        self.write_pin(ABSENT_COMMIT, {EXTENSION_NAME: SECOND_BYTES})
        self.assert_one_problem(ABSENT_COMMIT, OUTSIDE_MAIN)

    def test_unmerged_commit_fails(self) -> None:
        run_git(self.source, "checkout", "-q", "-b", "feat/unmerged")
        unmerged = self.commit_extension(b"export const version = 3;\n")
        self.write_pin(unmerged, {EXTENSION_NAME: b"export const version = 3;\n"})
        self.assert_one_problem(unmerged, OUTSIDE_MAIN)

    def test_file_missing_from_commit_fails(self) -> None:
        self.write_pin(self.second_commit,
                       {EXTENSION_NAME: SECOND_BYTES, "extra.ts": b"export {};\n"})
        self.assert_one_problem("extra.ts", "could not read")

    def test_unreachable_source_fails(self) -> None:
        self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
        self.source.rename(self.source.with_name("moved"))
        self.assert_one_problem("fetch")

    def test_missing_git_fails(self) -> None:
        self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
        with mock.patch.dict(os.environ, {"PATH": str(self.root)}):
            self.assert_git_failure()

    def test_hanging_git_fails(self) -> None:
        self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
        with mock.patch.object(check_pi_extension_source, "GIT_TIMEOUT_SECONDS",
                               EXPIRED_TIMEOUT_SECONDS):
            self.assert_one_problem("timed out")
            self.assert_git_failure()

    def test_manifest_read_once(self) -> None:
        self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
        with mock.patch.object(Path, "read_text", autospec=True,
                               side_effect=Path.read_text) as read_text:
            self.assertEqual(self.find_problems(), [])
        manifest = self.root / EXTENSION_DIRECTORY / "pin.json"
        self.assertEqual([call.args[0] for call in read_text.call_args_list], [manifest])

    def test_malformed_manifest_fails(self) -> None:
        (self.root / EXTENSION_DIRECTORY / "pin.json").write_text("{", encoding="utf-8")
        self.assert_one_problem("pin.json")

    def test_short_commit_skips_fetch(self) -> None:
        self.write_pin(self.second_commit[:12], {EXTENSION_NAME: SECOND_BYTES})
        self.assert_one_problem("40-digit")

    def test_caller_git_variables_ignored(self) -> None:
        self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
        redirect = {"GIT_DIR": str(self.root / "absent"), "GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": "url.file:///absent/.insteadOf",
                    "GIT_CONFIG_VALUE_0": "file:///"}
        with mock.patch.dict(os.environ, redirect):
            self.assertEqual(self.find_problems(), [])

    def test_exit_code_follows_problems(self) -> None:
        self.write_pin(self.first_commit, {EXTENSION_NAME: SECOND_BYTES})
        output = io.StringIO()
        with mock.patch.object(check_pi_extension_source, "SOURCE_URL", self.source.as_uri()), \
                contextlib.redirect_stdout(output):
            failed = check_pi_extension_source.main(["--root", str(self.root)])
            self.write_pin(self.second_commit, {EXTENSION_NAME: SECOND_BYTES})
            passed = check_pi_extension_source.main(["--root", str(self.root)])
        self.assertEqual((failed, passed), (1, 0))
        self.assertIn(EXTENSION_NAME, output.getvalue())


class FailureTextTest(unittest.TestCase):
    """The error text of a Git command stays short and printable."""

    def describe(self, stderr: bytes) -> str:
        """Return the failure text for one Git error output."""
        result = subprocess.CompletedProcess(["git"], 1, b"", stderr)
        return check_pi_extension_source.describe_failure(result)

    def test_control_characters_removed(self) -> None:
        self.assertEqual(self.describe(b"fatal:\r\n  \x1b[31mno\x00 access\x07\n"),
                         "fatal: [31mno access")

    def test_long_text_truncated(self) -> None:
        limit = check_pi_extension_source.MAX_DIAGNOSTIC_CHARACTERS
        self.assertEqual(self.describe(b"x" * (limit + 1)), "x" * limit)

    def test_invalid_bytes_decoded(self) -> None:
        self.assertEqual(self.describe(b"fatal \xff"), "fatal \ufffd")


class SourceWiringTest(unittest.TestCase):
    """Required CI runs the checker against the public source repository."""

    def test_workflow_runs_checker(self) -> None:
        document = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        steps = document["jobs"]["check-sync"]["steps"]
        commands = [step.get("run") for step in steps]
        self.assertIn(WORKFLOW_COMMAND, commands)

    def test_source_is_pinned_repository(self) -> None:
        self.assertEqual(check_pi_extension_source.SOURCE_URL,
                         "https://github.com/abuzucom/pi-neapple-pizza")


if __name__ == "__main__":
    unittest.main()
