#!/usr/bin/env python3
"""Cover the broker approval channel, audit locking, and state protection."""
import concurrent.futures
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    from tests.pi_terminal import run_approve
except ImportError:
    from pi_terminal import run_approve

ROOT = Path(__file__).resolve().parent.parent
BROKER = ROOT / "broker" / "pi_broker.py"
TIMEOUT_SECONDS = 120
PARALLEL_DECISIONS = 8
WRONG_CODE = "ZZZZZZZZ"


def load_broker():
    """Return a fresh broker module loaded from its file."""
    spec = importlib.util.spec_from_file_location("pi_broker_under_test", BROKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_git(repository: Path, *arguments: str) -> None:
    """Run one real git command in a throwaway repository."""
    subprocess.run(["git", *arguments], cwd=repository, check=True, capture_output=True)


class BrokerFixture(unittest.TestCase):
    """Give each test a state directory and a repository with one test file."""

    def setUp(self):
        state = tempfile.TemporaryDirectory()
        self.addCleanup(state.cleanup)
        self.state = Path(state.name).resolve()
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.repository = Path(workspace.name).resolve()
        run_git(self.repository, "init", "-q", "-b", "main")
        run_git(self.repository, "config", "user.name", "Test User")
        run_git(self.repository, "config", "user.email", "test@example.com")
        (self.repository / "tests").mkdir()
        (self.repository / "tests" / "test_fixture.py").write_text(
            "def test_one():\n    pass\n", encoding="utf-8")
        run_git(self.repository, "add", "-A")
        run_git(self.repository, "commit", "-q", "-m", "test: add fixture")
        run_git(self.repository, "checkout", "-q", "-b", "feat/broker-hardening")
        self.ask_request = {"tool": "write",
                            "arguments": {"path": "tests/test_fixture.py",
                                          "content": "changed\n"},
                            "cwd": str(self.repository)}

    def run_broker(self, command: str, request: dict = None,
                   new_session: bool = False) -> dict:
        """Run one broker command without a terminal and return its answer."""
        environment = dict(os.environ)
        environment["PI_BROKER_STATE"] = str(self.state)
        payload = json.dumps(request) if request is not None else ""
        result = subprocess.run(
            [sys.executable, str(BROKER), command], input=payload,
            capture_output=True, text=True, encoding="utf-8",
            timeout=TIMEOUT_SECONDS, env=environment, cwd=str(ROOT),
            start_new_session=new_session, check=False)
        return json.loads(result.stdout)


@unittest.skipIf(os.name == "nt", "the pseudo terminal driver needs POSIX")
class TerminalApprovalTest(BrokerFixture):
    """Only a person at the controlling terminal can approve an act."""

    def test_detached_approve_refuses(self):
        self.run_broker("pin")
        answer = self.run_broker("approve", self.ask_request, new_session=True)
        self.assertEqual(answer["decision"], "deny")
        self.assertIn("terminal", answer["reason"])

    def test_typed_code_issues_token(self):
        self.run_broker("pin")
        answer = run_approve(BROKER, self.state, self.ask_request, str(ROOT))
        self.assertIn("approval", answer)
        confirmed = self.run_broker("decide", {**self.ask_request,
                                               "approval": answer["approval"]})
        self.assertEqual(confirmed["decision"], "allow")

    def test_wrong_code_refuses(self):
        self.run_broker("pin")
        answer = run_approve(BROKER, self.state, self.ask_request, str(ROOT),
                             answer=WRONG_CODE)
        self.assertEqual(answer["decision"], "deny")
        self.assertNotIn("approval", answer)


class AuditLockTest(BrokerFixture):
    """Parallel decisions keep one linear audit chain."""

    def test_parallel_decisions_keep_chain(self):
        self.run_broker("pin")
        request = {"tool": "bash", "arguments": {"command": "echo hi"},
                   "cwd": str(self.repository)}
        with concurrent.futures.ThreadPoolExecutor(PARALLEL_DECISIONS) as pool:
            answers = list(pool.map(lambda _index: self.run_broker("decide", request),
                                    range(PARALLEL_DECISIONS)))
        self.assertTrue(all(answer["decision"] == "allow" for answer in answers))
        status = self.run_broker("status")
        self.assertEqual(status["chain_failure"], "")
        self.assertEqual(status["records"], PARALLEL_DECISIONS)


class StateProtectionTest(unittest.TestCase):
    """A state directory the broker cannot restrict stops the broker."""

    @unittest.skipIf(os.name == "nt", "the mode bits do not apply on this platform")
    def test_chmod_failure_fails_closed(self):
        broker = load_broker()
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "state"
            with mock.patch.object(broker.os, "chmod", side_effect=OSError("refused")):
                with self.assertRaisesRegex(OSError, "restrict"):
                    broker.ensure_state_directory(target)


@unittest.skipIf(os.name == "nt", "the pseudo terminal driver needs POSIX")
class StatusCountTest(BrokerFixture):
    """A consumed approval no longer counts as pending."""

    def test_consumed_approval_not_pending(self):
        self.run_broker("pin")
        answer = run_approve(BROKER, self.state, self.ask_request, str(ROOT))
        self.run_broker("decide", {**self.ask_request, "approval": answer["approval"]})
        status = self.run_broker("status")
        self.assertEqual(status["approvals"], 1)
        self.assertEqual(status["pending_approvals"], 0)


if __name__ == "__main__":
    unittest.main()
