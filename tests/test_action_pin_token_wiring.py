#!/usr/bin/env python3
"""The pin checker steps receive the workflow token for the lookup.

A 64-character pin starts one request to the hash algorithm endpoint. An
anonymous request shares a low rate limit across runners. Each step that
runs a pin checker passes the workflow token in `GH_TOKEN`.
"""
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIRECTORY = ROOT / ".github" / "workflows"
TOKEN_VARIABLE = "GH_TOKEN"
WORKFLOW_TOKEN = "${{ github.token }}"
PIN_STEPS = (
    ("sync-check.yml", "python scripts/check_action_pins.py"),
    ("immutable-conflict-check.yml", 'python "$TRUSTED_CHECKER"'),
)


def find_run_steps(name: str, command: str) -> list:
    """Return every step of one workflow that runs the command."""
    document = yaml.safe_load((WORKFLOW_DIRECTORY / name).read_text(encoding="utf-8"))
    found = []
    for job in document["jobs"].values():
        for step in job.get("steps", ()):
            if command in str(step.get("run", "")):
                found.append(step)
    return found


class PinTokenWiringTest(unittest.TestCase):
    """Each pin checker step carries the workflow token."""

    def test_each_checker_runs_once(self):
        for name, command in PIN_STEPS:
            with self.subTest(workflow=name):
                self.assertEqual(len(find_run_steps(name, command)), 1)

    def test_checker_step_has_token(self):
        for name, command in PIN_STEPS:
            with self.subTest(workflow=name):
                step = find_run_steps(name, command)[0]
                self.assertEqual(step.get("env", {}).get(TOKEN_VARIABLE), WORKFLOW_TOKEN)


if __name__ == "__main__":
    unittest.main()
