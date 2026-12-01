#!/usr/bin/env python3
"""Run complete_gate_adoption.py --candidate end to end on a copied root.

The fixture copies the tracked files of this repository into a new Git
repository and stages a second copy below .gate-staging. Each test runs the
script as a command, so candidate validation, file installation, and the
post-install local-path scan all run in one transaction.
"""
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from tests.test_pi_broker_snapshot import ROOT, copy_gate_root
except ImportError:
    from test_pi_broker_snapshot import ROOT, copy_gate_root

TIMEOUT_SECONDS = 600
SCRIPT = "scripts/complete_gate_adoption.py"
CANDIDATE = ".gate-staging/candidate"
SKILL_COPY = ".agents/skills/pr-steward/SKILL.md"
CORE_HOOK = "hooks/_gate_core.py"


def copy_tracked_files(target: Path) -> None:
    """Copy every tracked regular file of this repository into a folder."""
    listing = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True,
                             capture_output=True).stdout.decode("utf-8")
    for relative in filter(None, listing.split("\0")):
        source = ROOT / relative
        if not source.is_file() or source.is_symlink():
            continue
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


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
        copy_tracked_files(cls.candidate)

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
