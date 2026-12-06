#!/usr/bin/env python3
"""Run complete_gate_adoption.py --candidate end to end on a copied root.

The fixture copies the tracked files of this repository into a new Git
repository and stages a linked second tree below .gate-staging. Each test
runs the script as a command, so candidate validation, file installation,
and the post-install local-path scan all run in one transaction.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.check_hook_coverage import read_test_limits

try:
    from tests.test_pi_broker_snapshot import copy_gate_root
except ImportError:
    from test_pi_broker_snapshot import copy_gate_root

# Each script run gets half of the shard limit. A hung run then stops with
# its own TimeoutExpired before the shard runner kills the whole class.
SHARD_LIMIT_SHARE = 2
TIMEOUT_SECONDS = read_test_limits(os.environ)[1] / SHARD_LIMIT_SHARE
SCRIPT = "scripts/complete_gate_adoption.py"
CANDIDATE = ".gate-staging/candidate"
SKILL_COPY = ".agents/skills/pr-steward/SKILL.md"
CORE_HOOK = "hooks/_gate_core.py"
UNLINKED_DIRECTORIES = frozenset((".git", ".gate-staging"))


def link_tree(source: Path, target: Path) -> None:
    """Hard-link every regular file below source into target.

    A link writes no file data. A second full copy writes every tracked file
    again. File writes cost far more on Windows runners. The installer
    replaces each target
    through a temporary file and never writes one in place. A shared file
    therefore never carries a change from one tree into the other. A
    filesystem without hard links gets a copy.
    """
    for directory, subdirectories, files in os.walk(source):
        # os.walk reads this list after the loop body to choose subfolders.
        subdirectories[:] = [
            name for name in subdirectories if name not in UNLINKED_DIRECTORIES]
        for name in files:
            path = Path(directory) / name
            if path.is_symlink():
                continue
            destination = target / path.relative_to(source)
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(path, destination)
            except OSError:
                shutil.copy2(path, destination)


def file_digest(path: Path) -> str:
    """Return the SHA-256 digest of one file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CompleteGateAdoptionMainTest(unittest.TestCase):
    """main installs a complete candidate and refuses an incomplete one."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name).resolve()
        copy_gate_root(cls.root)
        cls.candidate = cls.root / CANDIDATE
        link_tree(cls.root, cls.candidate)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.directory.cleanup()

    def run_main(self, candidate: str) -> subprocess.CompletedProcess:
        """Run the transaction script from the copied root."""
        return subprocess.run(
            [sys.executable, SCRIPT, "--candidate", candidate], cwd=self.root,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=TIMEOUT_SECONDS, check=False)

    def test_main_complete_candidate_installs(self) -> None:
        installed = self.root / SKILL_COPY
        installed.unlink()
        self.addCleanup(shutil.copy2, self.candidate / SKILL_COPY, installed)
        result = self.run_main(CANDIDATE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gate adoption transaction completed", result.stdout)
        self.assertEqual(file_digest(installed), file_digest(self.candidate / SKILL_COPY))
        leftovers = [path.name for path in self.root.iterdir()
                     if path.name.startswith(".gate-adoption-")]
        self.assertEqual(leftovers, [])

    def test_main_incomplete_candidate_refused(self) -> None:
        removed = self.candidate / CORE_HOOK
        saved = removed.read_bytes()
        removed.unlink()
        self.addCleanup(removed.write_bytes, saved)
        before = file_digest(self.root / CORE_HOOK)
        result = self.run_main(CANDIDATE)
        self.assertEqual(result.returncode, 1)
        self.assertIn("candidate fails check_gate_adoption.py", result.stderr)
        self.assertEqual(file_digest(self.root / CORE_HOOK), before)

    def test_main_outside_staging_refused(self) -> None:
        outside = Path(tempfile.mkdtemp(dir=self.root)).resolve()
        self.addCleanup(shutil.rmtree, outside, True)
        result = self.run_main(str(outside))
        self.assertEqual(result.returncode, 1)
        self.assertIn("below .gate-staging", result.stderr)


if __name__ == "__main__":
    unittest.main()
