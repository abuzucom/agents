#!/usr/bin/env python3
"""The read-only `run api` allow never admits a gh jq filter.

gh evaluates `--jq` with gojq and loads the process environment into
`$ENV` and `env`. A filter such as `env.GH_TOKEN` would print a token, so
every jq filter keeps the earlier prompt.
"""
import unittest

from tests.test_command_execution_gate import _load_gate_module
from tests.test_enforce_branch_name import REPO_ROOT

GATE = _load_gate_module()
PROJECT_DIR = str(REPO_ROOT)
WRAPPER = "python scripts/trusted_gh.py run "

# Each request names a jq filter. None may run without a prompt.
JQ_FILTER_REQUESTS = (
    "api user --jq env.GH_TOKEN",
    "api user -q env.GH_TOKEN",
    "api user --jq $ENV",
    "api repos/OWNER/REPO/issues/5 --jq .title",
    "api repos/OWNER/REPO/issues/5 -q .body",
    "api --jq .id repos/OWNER/REPO",
    "api -X GET repos/OWNER/REPO --jq env",
    "api --paginate repos/OWNER/REPO/issues --jq .[].title",
)


def api_decision(arguments: str) -> str:
    """Return the command gate decision for one wrapper `run` call."""
    decision, _reason = GATE.workflow_decision(WRAPPER + arguments, PROJECT_DIR)
    return decision


class ApiJqFilterTest(unittest.TestCase):
    """A jq filter leaves every read at its earlier verdict."""

    def test_jq_filters_not_allowed(self):
        for arguments in JQ_FILTER_REQUESTS:
            with self.subTest(arguments=arguments):
                self.assertNotEqual(api_decision(arguments), "allow")

    def test_option_scan_rejects_jq(self):
        for arguments in (("user", "--jq", "env"), ("-q", "env", "user")):
            with self.subTest(arguments=arguments):
                self.assertEqual(GATE._api_read_path(arguments), "")


if __name__ == "__main__":
    unittest.main()
