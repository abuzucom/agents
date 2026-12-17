#!/usr/bin/env python3
"""The Windows test job alone raises the shard worker count.

The Windows runner spends most shard time waiting on process starts and
small file writes, not on the CPU. More concurrent shards fill that wait.
The Linux and macOS jobs keep the default of four workers.
"""
import unittest
from pathlib import Path

import yaml

from scripts import check_hook_coverage

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "sync-check.yml"
WINDOWS_JOB = "tests-windows"
RUN_TESTS_COMMAND = "python scripts/run_tests.py"
WINDOWS_WORKERS = "8"


def load_jobs() -> dict:
    """Return the jobs mapping of the sync check workflow."""
    document = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return document["jobs"]


def find_run_tests_step(job: dict) -> dict:
    """Return the one step of a job that runs the parallel test runner."""
    steps = [step for step in job["steps"] if step.get("run") == RUN_TESTS_COMMAND]
    if len(steps) != 1:
        raise AssertionError(f"expected one run_tests.py step, found {len(steps)}")
    return steps[0]


class WindowsTestWorkersTest(unittest.TestCase):
    """Only the Windows job sets the shard worker variable."""

    def test_windows_step_sets_workers(self):
        step = find_run_tests_step(load_jobs()[WINDOWS_JOB])
        variables = step.get("env", {})
        self.assertEqual(
            variables.get(check_hook_coverage.WORKERS_VARIABLE), WINDOWS_WORKERS)

    def test_windows_workers_pass_limits(self):
        environment = {check_hook_coverage.WORKERS_VARIABLE: WINDOWS_WORKERS}
        workers, _timeout = check_hook_coverage.read_test_limits(environment)
        self.assertEqual(workers, int(WINDOWS_WORKERS))
        self.assertGreater(workers, check_hook_coverage.DEFAULT_WORKERS)

    def test_other_jobs_keep_workers(self):
        for name, job in load_jobs().items():
            if name == WINDOWS_JOB:
                continue
            for step in job.get("steps", ()):
                with self.subTest(job=name, step=step.get("name")):
                    self.assertNotIn(
                        check_hook_coverage.WORKERS_VARIABLE, step.get("env", {}))
            with self.subTest(job=name):
                self.assertNotIn(check_hook_coverage.WORKERS_VARIABLE, job.get("env", {}))


if __name__ == "__main__":
    unittest.main()
