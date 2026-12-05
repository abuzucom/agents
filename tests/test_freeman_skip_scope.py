#!/usr/bin/env python3
"""Cover the caller scope of the freeman reviewed-head skip."""
import re
import unittest

import yaml

from tests.test_quality_review_wiring import WORKFLOW_PATH

CALLER_PATH = ".github/workflows/quality-review-pr.yml"
FREEMAN_FILTER = re.compile(
    r"freemanChecks\.filter\(isVerdictCheck\)\.map\(fromCaller\)")
CALLER_MATCH = (
    "run.event === 'workflow_run' && run.path === callerPath")


class FreemanSkipScopeTest(unittest.TestCase):
    """Keep the freeman skip limited to this caller's own verdicts."""

    def setUp(self):
        workflow = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))
        self.script = workflow["jobs"]["resolve"]["steps"][0]["with"]["script"]

    def test_freeman_skip_filters_caller(self):
        self.assertRegex(self.script, FREEMAN_FILTER)

    def test_freeman_skip_requires_actions_app(self):
        self.assertIn("check.app?.slug === 'github-actions'", self.script)

    def test_freeman_skip_matches_caller_path(self):
        self.assertIn(f"const callerPath = '{CALLER_PATH}';", self.script)
        self.assertIn(CALLER_MATCH, self.script)

    def test_freeman_reviewed_uses_filtered_verdicts(self):
        self.assertIn(
            "const freemanReviewed = freemanVerdicts.includes(true);",
            self.script)


if __name__ == "__main__":
    unittest.main()
