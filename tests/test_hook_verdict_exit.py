"""Fail a verdict helper when a gate reply and its exit code disagree.

A gate that passes a command exits 0 and leaves both output streams empty.
A deny exits 2. Every other printed verdict exits 0. Any other reply carries
no decision. Each case runs a real worker against a small gate file and calls
the verdict helpers unchanged.
"""
import json
import tempfile
import unittest
from pathlib import Path

from tests import test_gate_parity as parity
from tests import test_unresolved_write_targets as targets

COMMAND = "ls"
REASON = "example reason"


def build_reply(decision: str) -> str:
    """Return the JSON text a gate prints for `decision`."""
    return json.dumps({"hookSpecificOutput": {
        "permissionDecision": decision,
        "permissionDecisionReason": REASON,
    }})


# (label, body of the gate main function, text the failure message must hold)
SILENT_FAILURES = (
    ("nonzero exit", "return 1", "exit code 1"),
    ("missing exit code", "return None", "exit code None"),
    ("error output", "print('gate failure', file=sys.stderr)\n    return 0",
     "gate failure"),
)
MISMATCHED_EXITS = (
    ("ask with exit 1", f"print({build_reply('ask')!r})\n    return 1", "exit code 1"),
    ("ask with exit 2", f"print({build_reply('ask')!r})\n    return 2", "exit code 2"),
    ("deny with exit 0", f"print({build_reply('deny')!r})\n    return 0", "exit code 0"),
)
# (label, body of the gate main function, exact exception type)
MALFORMED_REPLIES = (
    ("text that is not JSON", "print('not json')\n    return 0", json.JSONDecodeError),
    ("JSON without a verdict", "print('{}')\n    return 0", KeyError),
    ("empty hook output", "print('{\"hookSpecificOutput\": {}}')\n    return 0", KeyError),
)
# (decision, exit code of a gate that prints it)
PRINTED_VERDICTS = (("ask", 0), ("deny", 2))


class HookVerdictExitTest(unittest.TestCase):
    """Read a gate reply only when its exit code agrees with it."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write_gate(self, name: str, body: str) -> Path:
        """Write one gate file and close its worker after the test."""
        gate = self.root / f"{name.replace(' ', '_')}.py"
        gate.write_text(f"import sys\n\n\ndef main():\n    {body}\n", encoding="utf-8")
        self.addCleanup(parity.close_hook_worker, gate)
        return gate

    def assert_both_raise(self, label: str, body: str, error_type: type,
                          expected_texts: tuple = ()) -> None:
        """Require each helper to raise exactly `error_type` with every text."""
        gate = self.write_gate(label, body)
        for helper in (targets.read_hook_verdict, parity._decision):
            with self.subTest(case=label, helper=helper.__name__):
                with self.assertRaises(error_type) as caught:
                    helper(gate, "Bash", COMMAND)
                self.assertIs(type(caught.exception), error_type)
                for text in expected_texts:
                    self.assertIn(text, str(caught.exception))

    def assert_gate_failures(self, cases: tuple) -> None:
        """Require a failure message that names the gate and the cause."""
        for label, body, expected_text in cases:
            gate_name = f"{label.replace(' ', '_')}.py"
            self.assert_both_raise(
                label, body, AssertionError, (gate_name, expected_text))

    def test_silent_failure_raises(self):
        self.assert_gate_failures(SILENT_FAILURES)

    def test_mismatched_exit_raises(self):
        self.assert_gate_failures(MISMATCHED_EXITS)

    def test_malformed_reply_raises(self):
        for label, body, error_type in MALFORMED_REPLIES:
            self.assert_both_raise(label, body, error_type)

    def test_missing_reason_raises(self):
        # Only read_hook_verdict returns the reason.
        reply = json.dumps({"hookSpecificOutput": {"permissionDecision": "ask"}})
        gate = self.write_gate("no reason", f"print({reply!r})\n    return 0")
        with self.assertRaises(KeyError) as caught:
            targets.read_hook_verdict(gate, "Bash", COMMAND)
        self.assertEqual(caught.exception.args, ("permissionDecisionReason",))
        self.assertEqual(parity._decision(gate, "Bash", COMMAND), "ask")

    def test_verdict_survives_error_output(self):
        body = (f"print({build_reply('ask')!r})\n"
                "    print('gate notice', file=sys.stderr)\n    return 0")
        gate = self.write_gate("noisy ask", body)
        self.assertEqual(
            targets.read_hook_verdict(gate, "Bash", COMMAND), ("ask", REASON))
        self.assertEqual(parity._decision(gate, "Bash", COMMAND), "ask")

    def test_clean_silence_passes(self):
        gate = self.write_gate("clean", "return 0")
        self.assertEqual(targets.read_hook_verdict(gate, "Bash", COMMAND), ("", ""))
        self.assertEqual(parity._decision(gate, "Bash", COMMAND), "")

    def test_printed_verdict_is_kept(self):
        for decision, code in PRINTED_VERDICTS:
            body = f"print({build_reply(decision)!r})\n    return {code}"
            gate = self.write_gate(decision, body)
            with self.subTest(decision=decision):
                self.assertEqual(
                    targets.read_hook_verdict(gate, "Bash", COMMAND), (decision, REASON))
                self.assertEqual(parity._decision(gate, "Bash", COMMAND), decision)


if __name__ == "__main__":
    unittest.main()
