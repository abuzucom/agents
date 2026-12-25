#!/usr/bin/env python3
"""The tree mode scratch store takes the object format of the repository.

The checker sets the format through the scratch environment. A git that
lacks the format query echoes the query text back. A format name outside
the supported set stops the scan with an explicit error.
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from tests.retrying_temp_directory import RetryingTemporaryDirectory
except ImportError:
    from retrying_temp_directory import RetryingTemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_conflict_markers

DEFAULT_HASH_VARIABLE = "GIT_DEFAULT_HASH"


class ObjectFormatParserTest(unittest.TestCase):
    """The parser reads the answer of the object format query."""

    def test_supported_names_pass(self):
        self.assertEqual(check_conflict_markers._parse_object_format(b"sha1\n"), "sha1")
        self.assertEqual(check_conflict_markers._parse_object_format(b"sha256\n"), "sha256")

    def test_echoed_query_means_default(self):
        self.assertEqual(
            check_conflict_markers._parse_object_format(b"--show-object-format\n"), "")

    def test_unknown_name_fails(self):
        with self.assertRaisesRegex(RuntimeError, "unsupported object format 'sha3'"):
            check_conflict_markers._parse_object_format(b"sha3\n")

    def test_empty_answer_fails(self):
        with self.assertRaisesRegex(RuntimeError, "unsupported object format ''"):
            check_conflict_markers._parse_object_format(b"\n")


class ScratchEnvironmentFixture(unittest.TestCase):
    """Build a throwaway repository in one object format."""

    object_format = "sha1"
    other_format = "sha256"

    def setUp(self):
        self.tmp = RetryingTemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "repository"
        self.config_root = Path(self.tmp.name) / "config"
        self.repo.mkdir()
        self.config_root.mkdir()
        environment = {name: value for name, value in os.environ.items()
                       if name != DEFAULT_HASH_VARIABLE}
        subprocess.run(
            ["git", "init", "-q", "-b", "main", f"--object-format={self.object_format}"],
            cwd=self.repo, env=environment, capture_output=True, check=True,
        )


class ScratchEnvironmentChecks:
    """Scratch environment checks that run once for each object format."""

    def _scratch_environment(self) -> dict:
        """Return the scratch environment for the fixture repository."""
        return check_conflict_markers._scratch_git_env(
            str(self.repo), str(self.config_root))

    def test_environment_names_repository_format(self):
        environment = self._scratch_environment()
        self.assertEqual(environment[DEFAULT_HASH_VARIABLE], self.object_format)

    def test_inherited_default_is_replaced(self):
        with patch.dict(os.environ, {DEFAULT_HASH_VARIABLE: self.other_format}):
            environment = self._scratch_environment()
        self.assertEqual(environment[DEFAULT_HASH_VARIABLE], self.object_format)


class Sha256ScratchEnvironmentTest(ScratchEnvironmentChecks, ScratchEnvironmentFixture):
    """A SHA-256 repository gets a SHA-256 scratch store."""

    object_format = "sha256"
    other_format = "sha1"


class Sha1ScratchEnvironmentTest(ScratchEnvironmentChecks, ScratchEnvironmentFixture):
    """A SHA-1 repository gets a SHA-1 scratch store."""

    object_format = "sha1"
    other_format = "sha256"


class InitCommandTest(unittest.TestCase):
    """The scratch store init carries no object format option."""

    def test_init_has_no_format_option(self):
        commands = []
        real_run = subprocess.run

        def record(command, *arguments, **options):
            commands.append(list(command))
            return real_run(command, *arguments, **options)

        with RetryingTemporaryDirectory() as directory:
            environment = {name: value for name, value in os.environ.items()
                           if name != DEFAULT_HASH_VARIABLE}
            identity = ("-c", "user.name=Test",
                        "-c", "user.email=1+test@users.noreply.github.com")
            real_run(["git", "init", "-q", "-b", "main"], cwd=directory,
                     env=environment, capture_output=True, check=True)
            Path(directory, "notes.txt").write_text("notes\n", encoding="utf-8")
            real_run(["git", "add", "--", "notes.txt"], cwd=directory,
                     env=environment, capture_output=True, check=True)
            real_run(["git", *identity, "commit", "-q", "-m", "test: add tree"],
                     cwd=directory, env=environment, capture_output=True, check=True)
            head = real_run(["git", "rev-parse", "HEAD"], cwd=directory, env=environment,
                            capture_output=True, text=True, check=True).stdout.strip()
            with patch.object(check_conflict_markers.subprocess, "run", side_effect=record):
                check_conflict_markers._check_tree(directory, head)
        init_commands = [command for command in commands if "init" in command]
        self.assertEqual(len(init_commands), 1)
        self.assertFalse(
            [argument for argument in init_commands[0]
             if argument.startswith("--object-format")])


if __name__ == "__main__":
    unittest.main()
