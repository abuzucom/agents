#!/usr/bin/env python3
"""Test the hook coverage time limit for the checked merge helper shard."""
import unittest

from scripts import check_hook_coverage as shard_runner

# Each case in this shard builds fixture repositories and runs real commit hooks.
MERGE_CHECKED_SHARD = "test_merge_checked.py::MergeCheckedTest"


class MergeCheckedShardLimitTest(unittest.TestCase):
    """The checked merge helper shard receives the resource time limit."""

    def test_merge_checked_shard_resource_limit(self) -> None:
        self.assertTrue(shard_runner.is_resource_heavy(MERGE_CHECKED_SHARD))

    def test_merge_checked_shard_starts_first(self) -> None:
        shards = [
            ("test_alpha.py::Alpha", "test_alpha.Alpha"),
            (MERGE_CHECKED_SHARD, "test_merge_checked.MergeCheckedTest"),
        ]
        ordered = shard_runner.prioritize_test_shards(shards)
        self.assertEqual(ordered[0][0], MERGE_CHECKED_SHARD)


if __name__ == "__main__":
    unittest.main()
