#!/usr/bin/env python3
"""Pin the gate adoption check for the Codex and Gemini review read hooks.

Codex runs the review read check on `Stop`. Gemini records calls on
`BeforeTool` and checks the response on `AfterAgent`. Each registration
names its own `--client` value. A copy that drops one or names the wrong
client fails the adoption check.
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts"))
import check_gate_adoption

HOOK_NAME = "check_review_reads.py"
COPIED_DIRECTORIES = ("docs", "hooks", "scripts", "skills", "tests",
                      ".claude", ".codex", ".agents", ".gemini")
CODEX_CONFIG = ".codex/hooks.json"
GEMINI_CONFIG = ".gemini/settings.json"


def run_check(root: Path) -> tuple:
    """Return the exit code and stderr text of one adoption check."""
    stderr = io.StringIO()
    with contextlib.redirect_stderr(stderr):
        code = check_gate_adoption.main(["--root", str(root)])
    return code, stderr.getvalue()


def drop_hook(document: dict, event: str) -> None:
    """Remove every review read entry under `event` in one client document."""
    for group in document["hooks"][event]:
        group["hooks"] = [entry for entry in group["hooks"]
                          if HOOK_NAME not in json.dumps(entry)]


class ReviewReadAdoptionTest(unittest.TestCase):
    """Codex and Gemini registrations of the review read check."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "adopter"
        self.root.mkdir()
        for relative in COPIED_DIRECTORIES:
            shutil.copytree(REPOSITORY_ROOT / relative, self.root / relative)
        for relative in check_gate_adoption.REQUIRED_POLICY:
            shutil.copy(REPOSITORY_ROOT / relative, self.root / relative)

    def edit(self, relative: str, change) -> None:
        """Apply `change` to one copied client document and write it back."""
        path = self.root / relative
        document = json.loads(path.read_text(encoding="utf-8"))
        change(document)
        path.write_text(json.dumps(document), encoding="utf-8")

    def assert_reported(self, client: str, event: str) -> None:
        """Assert one failed check that names the client, the hook, and the event."""
        code, output = run_check(self.root)
        self.assertEqual(code, 1, output)
        self.assertIn(f"{client} does not register {HOOK_NAME} under {event}", output)

    def test_live_registrations_pass(self):
        self.assertEqual(check_gate_adoption.check_review_read_registrations(REPOSITORY_ROOT), [])

    def test_codex_stop_removal_reported(self):
        self.edit(CODEX_CONFIG, lambda document: drop_hook(document, "Stop"))
        self.assert_reported("codex", "Stop")

    def test_gemini_record_removal_reported(self):
        self.edit(GEMINI_CONFIG, lambda document: drop_hook(document, "BeforeTool"))
        self.assert_reported("gemini", "BeforeTool")

    def test_gemini_wrong_client_reported(self):
        def rename_client(document: dict) -> None:
            for group in document["hooks"]["AfterAgent"]:
                for entry in group["hooks"]:
                    entry["command"] = entry["command"].replace(
                        f"{HOOK_NAME} --client gemini", f"{HOOK_NAME} --client claude")
        self.edit(GEMINI_CONFIG, rename_client)
        self.assert_reported("gemini", "AfterAgent")


if __name__ == "__main__":
    unittest.main()
