#!/usr/bin/env python3
"""The POSIX process table readers parse rows and skip malformed ones."""
import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import check_hook_coverage as shard_runner

PARENT_PID = 77
PS_LISTING = (" 10  1 S\n 11 10 Z+\nbad row\n 12 x S\n 13 10\n")


def write_stat(directory: Path, text: str) -> str:
    """Write one stat file below a new process directory and return its path."""
    directory.mkdir()
    (directory / "stat").write_text(text, encoding="utf-8")
    return str(directory)


class ProcRecordTest(unittest.TestCase):
    """read_proc_record reads the fields after the last closing parenthesis."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_parenthesis_in_name(self):
        path = write_stat(self.root / "1", f"1 (odd) name)) S {PARENT_PID} 1 1\n")
        self.assertEqual(shard_runner.read_proc_record(path),
                         shard_runner.ProcessRecord(PARENT_PID, False, 0))

    def test_zombie_state_read(self):
        path = write_stat(self.root / "2", f"2 (gone) Z {PARENT_PID} 1 1\n")
        self.assertEqual(shard_runner.read_proc_record(path),
                         shard_runner.ProcessRecord(PARENT_PID, True, 0))

    def test_running_state_not_zombie(self):
        path = write_stat(self.root / "4", f"4 (live) R {PARENT_PID} 1 1\n")
        self.assertEqual(shard_runner.read_proc_record(path),
                         shard_runner.ProcessRecord(PARENT_PID, False, 0))

    def test_malformed_row_none(self):
        path = write_stat(self.root / "3", "3 (short) S\n")
        self.assertIsNone(shard_runner.read_proc_record(path))

    def test_missing_stat_none(self):
        self.assertIsNone(shard_runner.read_proc_record(str(self.root / "absent")))


class PsTableTest(unittest.TestCase):
    """read_ps_process_table keeps well-formed rows and survives a failed ps."""

    def test_rows_parsed(self):
        completed = subprocess.CompletedProcess(["ps"], 0, stdout=PS_LISTING)
        with patch.object(shard_runner.subprocess, "run", return_value=completed):
            table = shard_runner.read_ps_process_table()
        self.assertEqual(table, {
            10: shard_runner.ProcessRecord(1, False, 0),
            11: shard_runner.ProcessRecord(10, True, 0),
        })

    def test_failed_ps_reports(self):
        stderr = io.StringIO()
        with patch.object(shard_runner.subprocess, "run", side_effect=OSError("no ps")):
            with contextlib.redirect_stderr(stderr):
                self.assertEqual(shard_runner.read_ps_process_table(), {})
        self.assertIn("could not list processes (no ps)", stderr.getvalue())


@unittest.skipUnless(os.name != "nt", "the POSIX readers run only on POSIX")
class LiveTableTest(unittest.TestCase):
    """read_process_table lists the running test process."""

    def test_current_process_listed(self):
        table = shard_runner.read_process_table()
        self.assertIn(os.getpid(), table)
        self.assertEqual(table[os.getpid()].parent, os.getppid())


if __name__ == "__main__":
    unittest.main()
