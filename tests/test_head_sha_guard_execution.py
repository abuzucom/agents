#!/usr/bin/env python3
"""Each workflow head SHA guard runs under Node.js with stand-in objects.

Four workflows test the head SHA in an `actions/github-script` step before
any API call. The tests execute the real step script. A valid head SHA must
reach the first API call with no failure. A malformed head SHA must record
the failure message and return before any API call. The suite needs Node.js
for these tests.
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIRECTORY = ROOT / ".github" / "workflows"
GUARDED_WORKFLOWS = (
    ("gate-integrity.yml", "pull request head SHA is invalid"),
    ("policy-size-report.yml", "workflow run head SHA is invalid"),
    ("quality-review-pr.yml", "workflow run head SHA is invalid"),
    ("security-review-pr.yml", "workflow run head SHA is invalid"),
)
GUARD_MARKER = "head SHA is invalid"
FIRST_API_CALL = "github.paginate"
SHA1_HEX_LENGTH = 40
SHA256_HEX_LENGTH = 64
NODE_TIMEOUT_SECONDS = 60
VALID_HEAD_SHAS = ("a1" * (SHA1_HEX_LENGTH // 2), "a1" * (SHA256_HEX_LENGTH // 2))
MALFORMED_HEAD_SHAS = (
    "a" * (SHA1_HEX_LENGTH - 1), "a" * (SHA1_HEX_LENGTH + 1),
    "a" * (SHA256_HEX_LENGTH - 1), "a" * (SHA256_HEX_LENGTH + 1),
    "A" * SHA256_HEX_LENGTH, "g" * SHA1_HEX_LENGTH, "", None,
)
# The harness gives the step script the names that actions/github-script
# provides. `core` records each failure message. Every call on `github`
# records its name and stops the script, so no request leaves the machine.
HARNESS = r"""
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));
const failures = [];
const apiCalls = [];
const reached = new Error("reached the API");
const core = new Proxy({}, {
  get: (_target, name) => (...values) => {
    if (name === "setFailed") {
      failures.push(String(values[0]));
    }
  },
});
const makeEndpoint = (path) => new Proxy(function () {}, {
  get: (_target, name) => makeEndpoint(`${path}.${String(name)}`),
  apply: () => {
    apiCalls.push(path);
    throw reached;
  },
});
const head = input.headSha === null ? {} : { sha: input.headSha };
const run = input.headSha === null ? {} : { head_sha: input.headSha };
const context = {
  payload: { pull_request: { number: 1, head }, workflow_run: run },
  repo: { owner: "example-owner", repo: "example-repository" },
};
delete process.env.HEAD_SHA;
if (input.headSha !== null) {
  process.env.HEAD_SHA = input.headSha;
}
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const step = new AsyncFunction("core", "context", "github", "require", "process", input.script);
step(core, context, makeEndpoint("github"), require, process).then(
  () => "returned",
  (error) => (error === reached ? "api" : `error: ${error.message}`),
).then((outcome) => {
  process.stdout.write(JSON.stringify({ outcome, failures, apiCalls }));
});
"""


def read_guard_script(name: str) -> str:
    """Return the one step script of a workflow that holds the head SHA guard."""
    document = yaml.safe_load((WORKFLOW_DIRECTORY / name).read_text(encoding="utf-8"))
    scripts = []
    for job in document["jobs"].values():
        for step in job.get("steps", ()):
            script = (step.get("with") or {}).get("script", "")
            if GUARD_MARKER in script:
                scripts.append(script)
    if len(scripts) != 1:
        raise ValueError(f"{name} holds {len(scripts)} head SHA guard steps. Expected one")
    return scripts[0]


def run_guard_step(node: str, script: str, head_sha: str | None) -> dict:
    """Run one step script under Node.js and return the harness report."""
    result = subprocess.run(
        [node, "-e", HARNESS], input=json.dumps({"script": script, "headSha": head_sha}),
        capture_output=True, text=True, encoding="utf-8",
        timeout=NODE_TIMEOUT_SECONDS, check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Node.js could not run the step script: {result.stderr.strip()}")
    return json.loads(result.stdout)


class HeadShaGuardExecutionTest(unittest.TestCase):
    """The workflow step accepts both full object ID lengths and no other value."""

    def setUp(self):
        self.node = shutil.which("node")
        self.assertIsNotNone(
            self.node, "Node.js runs the workflow step script. Install Node.js and run again")

    def test_valid_head_sha_reaches_api(self):
        for name, _message in GUARDED_WORKFLOWS:
            script = read_guard_script(name)
            for head_sha in VALID_HEAD_SHAS:
                with self.subTest(workflow=name, length=len(head_sha)):
                    report = run_guard_step(self.node, script, head_sha)
                    self.assertEqual(report["failures"], [])
                    self.assertEqual(report["outcome"], "api")
                    self.assertEqual(report["apiCalls"], [FIRST_API_CALL])

    def test_malformed_head_sha_fails_first(self):
        for name, message in GUARDED_WORKFLOWS:
            script = read_guard_script(name)
            for head_sha in MALFORMED_HEAD_SHAS:
                with self.subTest(workflow=name, head_sha=head_sha):
                    report = run_guard_step(self.node, script, head_sha)
                    self.assertEqual(report["failures"], [message])
                    self.assertEqual(report["outcome"], "returned")
                    self.assertEqual(report["apiCalls"], [])


if __name__ == "__main__":
    unittest.main()
