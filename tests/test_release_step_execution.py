#!/usr/bin/env python3
"""Run the release.yml draft steps against a fake gh binary.

The step scripts run under bash with the -e flag, as the GitHub runner runs
them. A fake gh on PATH answers each call from environment settings and
records every call in a log. The assertions read the exit status and the
log, so a broken branch inside a script fails the test.
"""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_release_draft_lookup import find_step
from tests.test_release_workflow_wiring import load_workflow
from tests.shard_guard_timeout import read_guard_timeout_seconds

TIMEOUT_SECONDS = read_guard_timeout_seconds()
TAG = "v9.8.7"
REPOSITORY = "example-owner/example-repository"
INSPECT_STEP = "Inspect existing draft"
UPLOAD_STEP = "Upload to draft release"
ASSET_NAME = "agents-policy-9.8.7.md"
BASH = shutil.which("bash")

# The fake prints "true" for an isDraft view while the call count stays below
# FAKE_GH_DRAFT_CALLS. It prints "false" from that count on. A negative count
# keeps the release a draft for every call.
FAKE_GH_SOURCE = """\
import os
import sys
from pathlib import Path

arguments = sys.argv[1:]
log = Path(os.environ["FAKE_GH_LOG"])
with log.open("a", encoding="utf-8") as handle:
    handle.write(" ".join(arguments) + "\\n")
if arguments[:2] == ["release", "view"]:
    view_error = os.environ.get("FAKE_GH_VIEW_ERROR", "")
    if view_error:
        sys.stderr.write(view_error + "\\n")
        sys.exit(1)
    if "isDraft" in arguments:
        counter = Path(os.environ["FAKE_GH_COUNTER"])
        calls = int(counter.read_text(encoding="utf-8") or "0") if counter.exists() else 0
        counter.write_text(str(calls + 1), encoding="utf-8")
        limit = int(os.environ.get("FAKE_GH_DRAFT_CALLS", "-1"))
        print("true" if limit < 0 or calls < limit else "false")
    else:
        names = os.environ.get("FAKE_GH_ASSETS", "")
        if names:
            print(names)
elif arguments[:1] == ["api"]:
    print("generated pull request list")
"""


def read_step_script(name: str) -> str:
    """Return the run script of one release job step."""
    return find_step(load_workflow()["jobs"]["release"], name)["run"]


class FakeGhFixture(unittest.TestCase):
    """Provide a runner temp folder and a fake gh binary on PATH."""

    def setUp(self) -> None:
        if BASH is None:
            self.skipTest("bash is not installed")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.runner_temp = self.workspace / "runner"
        (self.runner_temp / "release-assets").mkdir(parents=True)
        self.log = self.workspace / "gh.log"
        self.output = self.workspace / "github-output"
        self.output.write_text("", encoding="utf-8")
        self.bin = self._write_fake_gh()

    def _write_fake_gh(self) -> Path:
        """Write the fake gh executable and return its folder."""
        folder = self.workspace / "bin"
        folder.mkdir()
        fake = folder / "gh"
        fake.write_text(f"#!{sys.executable}\n{FAKE_GH_SOURCE}", encoding="utf-8")
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        return folder

    def run_step(self, name: str, settings: dict) -> subprocess.CompletedProcess:
        """Run one step script with the fake gh and the given settings."""
        environment = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ.get('PATH', '')}",
            "GITHUB_REF_NAME": TAG,
            "GITHUB_REPOSITORY": REPOSITORY,
            "GITHUB_OUTPUT": str(self.output),
            "RUNNER_TEMP": str(self.runner_temp),
            "FAKE_GH_LOG": str(self.log),
            "FAKE_GH_COUNTER": str(self.workspace / "draft-calls"),
            **settings,
        }
        return subprocess.run(
            [BASH, "-e", "-c", read_step_script(name)], env=environment,
            capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False)

    def read_calls(self) -> list[str]:
        """Return every recorded gh call."""
        if not self.log.exists():
            return []
        return self.log.read_text(encoding="utf-8").splitlines()

    def read_outputs(self) -> list[str]:
        """Return every line the step wrote to GITHUB_OUTPUT."""
        return self.output.read_text(encoding="utf-8").splitlines()


class InspectDraftExecutionTest(FakeGhFixture):
    """The inspect step separates absence, lookup failure, and publication."""

    def test_inspect_absent_release_continues(self) -> None:
        result = self.run_step(INSPECT_STEP, {"FAKE_GH_VIEW_ERROR": "release not found"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.read_outputs(),
                         ["release_exists=false", "bundle_on_draft=false"])

    def test_inspect_lookup_failure_stops(self) -> None:
        result = self.run_step(INSPECT_STEP, {"FAKE_GH_VIEW_ERROR": "HTTP 502: Bad Gateway"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("HTTP 502", result.stdout)
        self.assertEqual(self.read_outputs(), [])

    def test_inspect_published_release_stops(self) -> None:
        result = self.run_step(INSPECT_STEP, {"FAKE_GH_DRAFT_CALLS": "0"})
        self.assertEqual(result.returncode, 1)
        self.assertIn("already published", result.stdout)
        self.assertEqual(self.read_outputs(), ["release_exists=true"])

    def test_inspect_draft_reports_bundle(self) -> None:
        settings = {"FAKE_GH_ASSETS": "agents-9.8.7.sigstore.json"}
        result = self.run_step(INSPECT_STEP, settings)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.read_outputs(),
                         ["release_exists=true", "bundle_on_draft=true"])


class UploadDraftExecutionTest(FakeGhFixture):
    """The upload step writes only while the release stays a draft."""

    def setUp(self) -> None:
        super().setUp()
        (self.runner_temp / "release-notes.md").write_text("notes\n", encoding="utf-8")
        (self.runner_temp / "release-assets" / ASSET_NAME).write_text(
            "policy\n", encoding="utf-8")

    def list_writes(self) -> list[str]:
        """Return the recorded calls that change the release."""
        prefixes = ("release create", "release edit", "release upload")
        return [call for call in self.read_calls() if call.startswith(prefixes)]

    def test_upload_new_draft_succeeds(self) -> None:
        result = self.run_step(UPLOAD_STEP, {"RELEASE_EXISTS": "false"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        writes = self.list_writes()
        self.assertEqual(len(writes), 2)
        self.assertTrue(writes[0].startswith(f"release create {TAG}"))
        self.assertIn("--draft", writes[0].split())
        self.assertTrue(writes[1].startswith(f"release upload {TAG}"))

    def test_upload_existing_draft_refreshes_notes(self) -> None:
        result = self.run_step(UPLOAD_STEP, {"RELEASE_EXISTS": "true"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        writes = self.list_writes()
        self.assertEqual(len(writes), 2)
        self.assertTrue(writes[0].startswith(f"release edit {TAG}"))
        self.assertIn("--notes-file", writes[0].split())
        refreshed = (self.runner_temp / "refreshed-notes.md").read_text(encoding="utf-8")
        self.assertEqual(refreshed, "notes\n\ngenerated pull request list\n")

    def test_upload_published_before_edit_stops(self) -> None:
        settings = {"RELEASE_EXISTS": "true", "FAKE_GH_DRAFT_CALLS": "0"}
        result = self.run_step(UPLOAD_STEP, settings)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no longer a draft", result.stdout)
        self.assertEqual(self.list_writes(), [])

    def test_upload_published_before_upload_stops(self) -> None:
        settings = {"RELEASE_EXISTS": "false", "FAKE_GH_DRAFT_CALLS": "0"}
        result = self.run_step(UPLOAD_STEP, settings)
        self.assertEqual(result.returncode, 1)
        self.assertIn("no longer a draft", result.stdout)
        writes = self.list_writes()
        self.assertEqual(len(writes), 1)
        self.assertTrue(writes[0].startswith(f"release create {TAG}"))

    def test_upload_unknown_draft_asset_stops(self) -> None:
        settings = {"RELEASE_EXISTS": "true", "FAKE_GH_ASSETS": "stray-file.txt"}
        result = self.run_step(UPLOAD_STEP, settings)
        self.assertEqual(result.returncode, 1)
        self.assertIn("stray-file.txt", result.stdout)
        self.assertFalse(any(call.startswith("release upload") for call in self.read_calls()))


if __name__ == "__main__":
    unittest.main()
