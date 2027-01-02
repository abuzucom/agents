"""Copy, move, and tee forms expose every file they write.

A copy into a directory writes one file per source below that directory. The
first class runs the installed cp to confirm how it reads an attached
target-directory option.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_gate_parity import BASH_HOOK, _decision, bash

COMMAND_TIMEOUT_SECONDS = 15
GATE_WRITES = (
    "cp -thooks /tmp/x/_gate_core.py",
    "cp -rthooks /tmp/x/_gate_core.py",
    "cp -t hooks /tmp/x/_gate_core.py",
    "cp --target-directory=hooks /tmp/x/_gate_core.py",
    "cp --target hooks /tmp/x/_gate_core.py",
    "mv -thooks /tmp/x/_gate_core.py",
    "cp /tmp/x/complete_gate_adoption.py scripts/",
    "cp /tmp/x/complete_gate_adoption.py scripts",
    "cp -r /tmp/x/hooks .",
    "tee notes.txt hooks/_gate_core.py",
    "sort -ohooks/_gate_core.py /tmp/payload",
)
TEST_WRITES = (
    "tee notes.txt tests/test_gate_parity.py",
    "cp /tmp/test_gate_parity.py tests/",
    "cp /tmp/test_gate_parity.py tests",
    "cp /tmp/payload tests/",
    "cp $SRC tests/",
    "mv /tmp/payload tests",
    "cp -t tests /tmp/payload",
    "cp -ttests /tmp/payload",
    "cp -r /tmp/x/tests .",
    "cp /tmp/a /tmp/test_b.py docs",
    "sed -i s/a/b/ tests/test_gate_parity.py README.md",
)
ORDINARY_WRITES = (
    "cp notes.txt docs", "cp notes.txt docs/", "cp a.txt b.txt docs/",
    "cp -t docs notes.txt", "mv old.txt new.txt", "tee notes.txt other.txt",
    "cp tests/test_gate_parity.py /tmp/copy.txt", "cp -S .bak a.txt b.txt",
)


@unittest.skipUnless(os.name == "posix" and shutil.which("cp"), "needs a POSIX cp")
class InstalledCopyTest(unittest.TestCase):
    """The installed cp reads -tDIR as a target directory."""

    def test_attached_target_directory_writes(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "out").mkdir()
            (Path(root) / "source.txt").write_text("new\n", encoding="utf-8")
            result = subprocess.run(["cp", "-tout", "source.txt"], cwd=root, check=False,
                                    capture_output=True, timeout=COMMAND_TIMEOUT_SECONDS)
            if result.returncode:
                self.skipTest("the installed cp has no -t option")
            self.assertTrue((Path(root) / "out" / "source.txt").is_file())


class WriteTargetTest(unittest.TestCase):
    """Every written path reaches the gate file and test file checks."""

    def test_gate_directory_writes_deny(self) -> None:
        for command in GATE_WRITES:
            with self.subTest(command=command):
                self.assertEqual(bash(command), "deny")

    def test_test_directory_writes_ask(self) -> None:
        for command in TEST_WRITES:
            with self.subTest(command=command):
                self.assertEqual(bash(command), "ask")

    def test_ordinary_writes_pass(self) -> None:
        for command in ORDINARY_WRITES:
            with self.subTest(command=command):
                self.assertEqual(bash(command), "")

    def test_existing_directory_gets_names(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "package").mkdir()
            command = "cp /tmp/test_sample.py package"
            self.assertEqual(_decision(BASH_HOOK, "Bash", command, cwd=root), "ask")


if __name__ == "__main__":
    unittest.main()
