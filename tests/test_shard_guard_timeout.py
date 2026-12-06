#!/usr/bin/env python3
"""A per-call guard timeout stays below the shard limit it runs under."""
import unittest

try:
    from tests.shard_guard_timeout import read_guard_timeout_seconds
except ImportError:
    from shard_guard_timeout import read_guard_timeout_seconds

from scripts.check_hook_coverage import TIMEOUT_VARIABLE

DEFAULT_GUARD_SECONDS = 15
WINDOWS_SHARD_SECONDS = "90"
WINDOWS_GUARD_SECONDS = 45


class GuardTimeoutTest(unittest.TestCase):
    """The guard takes half of the shard limit from the environment."""

    def test_default_limit_halves(self):
        self.assertEqual(read_guard_timeout_seconds({}), DEFAULT_GUARD_SECONDS)

    def test_raised_limit_halves(self):
        environment = {TIMEOUT_VARIABLE: WINDOWS_SHARD_SECONDS}
        self.assertEqual(read_guard_timeout_seconds(environment), WINDOWS_GUARD_SECONDS)

    def test_guard_stays_below_limit(self):
        environment = {TIMEOUT_VARIABLE: WINDOWS_SHARD_SECONDS}
        self.assertLess(read_guard_timeout_seconds(environment), int(WINDOWS_SHARD_SECONDS))


if __name__ == "__main__":
    unittest.main()
