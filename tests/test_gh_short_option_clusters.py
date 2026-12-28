#!/usr/bin/env python3
"""The gh gate reads clustered and attached short options the way gh does."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "hooks"))

import _gate_core
from scripts import trusted_gh

OWNER = "example-owner"
EXTERNAL = "other-owner/other-repo"
POLICY_DENIAL_EXIT_CODE = 2


def verdict(args: list) -> str:
    """Return the decision for one GitHub CLI argument list."""
    return _gate_core.github_cli_verdict(args, repo_owner=OWNER)[0]


class ApiClusterTest(unittest.TestCase):
    """A mutating API request denies in every short option spelling."""

    def test_clustered_method_denies(self):
        for args in (["api", "repos/o/r", "-iXDELETE"],
                     ["api", "repos/o/r", "-iX", "DELETE"],
                     ["api", "repos/o/r", "-iX=DELETE"],
                     ["api", "-X", "GET", "-iXPOST", "repos/o/r"]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "deny")

    def test_attached_field_denies(self):
        for args in (["api", "repos/o/r/issues/1/labels", "-flabels[]=bug"],
                     ["api", "repos/o/r/issues", "-Ftitle=x"],
                     ["api", "repos/o/r/issues", "-if", "title=x"],
                     ["api", "graphql", "-Fquery=@query.txt"]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "deny")

    def test_unknown_api_option_denies(self):
        for option in ("--unlisted", "--unlisted=x", "-z", "-iz"):
            with self.subTest(option=option):
                self.assertEqual(verdict(["api", "repos/o/r", option]), "deny")

    def test_get_forms_pass(self):
        for args in (["api", "-iXGET", "repos/o/r"],
                     ["api", "-XGET", "search/issues", "-fq=x"],
                     ["api", "repos/o/r", "--jq", ".id"],
                     ["api", "repos/o/r", "-q.id"],
                     ["api", "repos/o/r", "-HAccept: application/json"],
                     ["api", "repos/o/r", "--cache", "1h", "--paginate"]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "")


class WriteClusterTest(unittest.TestCase):
    """Label, token, base, and target options deny or ask inside a cluster."""

    def test_clustered_label_denies(self):
        for args in (["pr", "create", "-dl", "bug"],
                     ["pr", "create", "-dlbug"],
                     ["pr", "create", "-dfl=bug"],
                     ["issue", "create", "-wl", "bug"]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "deny")

    def test_attached_text_keeps_verdict(self):
        for args in (["pr", "create", "-dtall titles"],
                     ["pr", "create", "-dbplain body"]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "")

    def test_clustered_token_display_denies(self):
        for args in (["auth", "status", "-at"], ["auth", "status", "-ta"]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "deny")

    def test_clustered_base_denies(self):
        with tempfile.TemporaryDirectory() as root:
            for option in (["-dBfeature/x"], ["-dB", "feature/x"], ["-dB=feature/x"]):
                with self.subTest(option=option):
                    decision, _reason = _gate_core.pull_request_base_verdict(
                        ["pr", "create", *option], root)
                    self.assertEqual(decision, "deny")
            self.assertEqual(
                _gate_core.pull_request_base_verdict(["pr", "create", "-dBmain"], root)[0], "")

    def test_clustered_target_asks(self):
        for args in (["pr", "create", f"-dR{EXTERNAL}"],
                     ["pr", "review", "1", f"-aR{EXTERNAL}"],
                     ["issue", "comment", "1", "-wR", EXTERNAL]):
            with self.subTest(args=args):
                self.assertEqual(verdict(args), "ask")


class WrapperClusterTest(unittest.TestCase):
    """The wrapper refuses the same forms without any client hook."""

    def test_wrapper_refuses_clusters(self):
        for args in (["api", "repos/o/r", "-iXDELETE"],
                     ["api", "repos/o/r/issues/1/labels", "-flabels[]=bug"],
                     ["pr", "create", "-dl", "bug"]):
            with self.subTest(args=args), patch.object(trusted_gh, "run_gh") as run_gh, \
                    contextlib.redirect_stderr(io.StringIO()) as stderr:
                code = trusted_gh._run_requested_command(REPO_ROOT, args)
                self.assertEqual(code, POLICY_DENIAL_EXIT_CODE)
                self.assertIn("denied by policy", stderr.getvalue())
                run_gh.assert_not_called()


if __name__ == "__main__":
    unittest.main()
