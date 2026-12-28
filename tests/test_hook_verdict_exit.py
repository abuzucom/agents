"""Fail a verdict helper when a gate prints nothing and reports no clean pass.

A gate that passes a command exits 0 and leaves both output streams empty.
Any other silent reply carries no decision. Each case runs a real worker
against a small gate file and calls the verdict helpers unchanged.
"""
import json
import tempfile
import unittest
from pathlib import Path

from tests import test_gate_parity as parity
from tests import test_unresolved_write_targets as targets

COMMAND = "ls"
# (label, body of the gate main function)
NO_DECISION_BODIES = (
    ("nonzero exit", "return 1"),
    ("missing exit code", "return None"),
    ("error output", "print('gate failure', file=sys.stderr)\n    return 0"),
)
MALFORMED_BODIES = (
    ("text that is not JSON", "print('not json')\n    return 0"),
    ("JSON without a verdict", "print('{}')\n    return 0"),
    ("empty hook output", "print('{\"hookSpecificOutput\": {}}')\n    return 0"),
)
ASK_REPLY = json.dumps({"hookSpecificOutput": {
    "permissionDecision": "ask",
    "permissionDecisionReason": "example reason",
}})


class HookVerdictExitTest(unittest.TestCase):
    """Read a silent reply as a pass only after a clean exit."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write_gate(self, name: str, body: str) -> Path:
        """Write one gate file and close its worker after the test."""
        gate = self.root / f"{name}.py"
        gate.write_text(f"import sys\n\n\ndef main():\n    {body}\n", encoding="utf-8")
        self.addCleanup(self.close_worker, gate)
        return gate

    def close_worker(self, gate: Path) -> None:
        """Close the cached worker for `gate` when one started."""
        worker = parity._HOOK_WORKERS.pop(gate, None)
        if worker is not None:
            worker.close()

    def assert_both_raise(self, cases: tuple, error_type) -> None:
        """Require both helpers to raise `error_type` for each gate body."""
        for index, (label, body) in enumerate(cases):
            gate = self.write_gate(f"gate_{index}", body)
            with self.subTest(case=label, helper="read_hook_verdict"):
                with self.assertRaises(error_type):
                    targets.read_hook_verdict(gate, "Bash", COMMAND)
            with self.subTest(case=label, helper="_decision"):
                with self.assertRaises(error_type):
                    parity._decision(gate, "Bash", COMMAND)

    def test_silent_failure_raises(self):
        self.assert_both_raise(NO_DECISION_BODIES, AssertionError)

    def test_malformed_reply_raises(self):
        self.assert_both_raise(MALFORMED_BODIES, (ValueError, KeyError))

    def test_clean_silence_passes(self):
        gate = self.write_gate("clean", "return 0")
        self.assertEqual(targets.read_hook_verdict(gate, "Bash", COMMAND), ("", ""))
        self.assertEqual(parity._decision(gate, "Bash", COMMAND), "")

    def test_printed_verdict_is_kept(self):
        gate = self.write_gate("ask", f"print({ASK_REPLY!r})\n    return 0")
        self.assertEqual(
            targets.read_hook_verdict(gate, "Bash", COMMAND), ("ask", "example reason"))
        self.assertEqual(parity._decision(gate, "Bash", COMMAND), "ask")


if __name__ == "__main__":
    unittest.main()
