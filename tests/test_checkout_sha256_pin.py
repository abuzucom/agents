#!/usr/bin/env python3
"""Test that workflow checkout pins can clone SHA-256 repositories."""
import hashlib
import json
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_DIRECTORY = REPOSITORY_ROOT / ".github" / "workflows"
MANIFEST_PATH = REPOSITORY_ROOT / ".compliance-tree-exemptions.json"
CHECKOUT_PREFIX = "actions/checkout@"
# actions/checkout v6.0.3 is the first release that initializes a SHA-256
# repository. The v4.4.0 pin fails every fetch from a SHA-256 remote.
LEGACY_PIN_LINE = "actions/checkout@11d5960a326750d5838078e36cf38b85af677262  # v4.4.0"
FIXED_PIN = "3d3c42e5aac5ba805825da76410c181273ba90b1"
FIXED_PIN_LINE = f"{CHECKOUT_PREFIX}{FIXED_PIN}  # v7.0.1"


def read_trusted_workflows() -> dict:
    """Return the digest-pinned workflow entries from the base manifest."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return manifest["trusted_workflows"]


def collect_checkout_pins(workflow_path: Path) -> list[str]:
    """Return the revision of every checkout step in one workflow file."""
    pins = []
    for line in workflow_path.read_text(encoding="utf-8").splitlines():
        _, found, remainder = line.partition(CHECKOUT_PREFIX)
        if found:
            pins.append(remainder.split()[0])
    return pins


class CheckoutPinTest(unittest.TestCase):
    """Checkout steps use a release that handles SHA-256 object ids."""

    def test_unpinned_workflows_use_fixed_release(self):
        trusted_paths = set(read_trusted_workflows())
        stale = []
        checked_steps = 0
        for workflow_path in sorted(WORKFLOW_DIRECTORY.glob("*.yml")):
            relative_path = workflow_path.relative_to(REPOSITORY_ROOT).as_posix()
            if relative_path in trusted_paths:
                continue
            pins = collect_checkout_pins(workflow_path)
            checked_steps += len(pins)
            stale.extend(f"{relative_path}: {pin}" for pin in pins if pin != FIXED_PIN)
        self.assertGreater(checked_steps, 0)
        self.assertEqual(stale, [])

    def test_manifest_admits_upgraded_workflows(self):
        # The trusted checker reads the manifest from the base branch. The
        # base must list the upgraded digest before a pull request may change
        # a digest-pinned workflow.
        missing = []
        for relative_path, entry in sorted(read_trusted_workflows().items()):
            content = (REPOSITORY_ROOT / relative_path).read_bytes()
            # The trusted checker hashes the Git blob. A Windows checkout
            # converts line endings, so hash the LF form of the file.
            blob_content = content.replace(b"\r\n", b"\n")
            upgraded = blob_content.replace(LEGACY_PIN_LINE.encode(), FIXED_PIN_LINE.encode())
            digest = hashlib.sha256(upgraded).hexdigest()
            if digest not in entry["sha256"]:
                missing.append(f"{relative_path}: {digest}")
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
