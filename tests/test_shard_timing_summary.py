#!/usr/bin/env python3
"""The suite runner records every shard time and prints a timing summary.

A Windows runner image moves the suite time by minutes. Per-class times
from one run let a fixture change be compared against a baseline on the
same image.
"""
import tempfile
import unittest
from pathlib import Path

from scripts import run_tests

SUITE_TIMEOUT_SECONDS = 30
WORKER_COUNT = 2
SHORT_SHARD_SECONDS = 1.0
LONG_SHARD_SECONDS = 3.0
WALL_SECONDS = 2.0
LISTED_LIMIT = 1
SUMMARY_PREFIX = "timing summary:"


class TimingSummaryFormatTest(unittest.TestCase):
    """The summary states totals and lists the slowest shards first."""

    def setUp(self):
        self.timings = [("short.py::Short", SHORT_SHARD_SECONDS),
                        ("long.py::Long", LONG_SHARD_SECONDS)]

    def test_summary_reports_totals(self):
        lines = run_tests.format_timing_summary(self.timings, WALL_SECONDS)
        self.assertEqual(
            lines[0],
            f"{SUMMARY_PREFIX} 2 shards, 4.0 worker-seconds, 2.0 wall seconds, "
            "2.00 average busy workers")

    def test_summary_orders_slowest_first(self):
        lines = run_tests.format_timing_summary(self.timings, WALL_SECONDS)
        self.assertEqual(lines[1:], [
            f"{SUMMARY_PREFIX} 3.0s long.py::Long",
            f"{SUMMARY_PREFIX} 1.0s short.py::Short",
        ])

    def test_summary_limits_listed_shards(self):
        lines = run_tests.format_timing_summary(
            self.timings, WALL_SECONDS, limit=LISTED_LIMIT)
        self.assertEqual(lines[1:], [f"{SUMMARY_PREFIX} 3.0s long.py::Long"])

    def test_zero_wall_omits_average(self):
        lines = run_tests.format_timing_summary(self.timings, 0.0)
        self.assertEqual(
            lines[0],
            f"{SUMMARY_PREFIX} 2 shards, 4.0 worker-seconds, 0.0 wall seconds")


class TimingCollectionTest(unittest.TestCase):
    """A real suite run records one time per shard, failures included."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "tests").mkdir()

    def write_test(self, name: str, body: str) -> None:
        """Write one synthetic test module."""
        (self.root / "tests" / name).write_text(body, encoding="utf-8")

    def test_suite_records_every_shard(self):
        self.write_test(
            "test_pair.py",
            "import unittest\n\n"
            "class First(unittest.TestCase):\n"
            "    def test_one(self):\n        self.assertTrue(True)\n\n"
            "class Second(unittest.TestCase):\n"
            "    def test_two(self):\n        self.assertTrue(True)\n",
        )
        timings = []
        result = run_tests.run_suite(
            str(self.root), workers=WORKER_COUNT, timeout=SUITE_TIMEOUT_SECONDS,
            timings=timings)
        self.assertEqual(result, 0)
        self.assertEqual(sorted(label for label, _elapsed in timings),
                         ["test_pair.py::First", "test_pair.py::Second"])
        for _label, elapsed in timings:
            self.assertGreater(elapsed, 0.0)

    def test_failed_shard_records_time(self):
        self.write_test(
            "test_failure.py",
            "import unittest\n\n"
            "class Failure(unittest.TestCase):\n"
            "    def test_failure(self):\n        self.fail('expected failure')\n",
        )
        timings = []
        result = run_tests.run_suite(
            str(self.root), workers=1, timeout=SUITE_TIMEOUT_SECONDS, timings=timings)
        self.assertEqual(result, 1)
        self.assertEqual([label for label, _elapsed in timings],
                         ["test_failure.py::Failure"])


if __name__ == "__main__":
    unittest.main()
