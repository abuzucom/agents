#!/usr/bin/env python3
"""Test the checkout pin of the digest-pinned pull_request_target workflows."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts"))
import check_compliance_tree

MANIFEST_PATH = REPOSITORY_ROOT / ".compliance-tree-exemptions.json"
CHECKOUT_PREFIX = "actions/checkout@"
# actions/checkout v7.0.1. Versions before v6.0.3 create a SHA-1 repository
# and fail every fetch from a SHA-256 remote.
FIXED_PIN = "3d3c42e5aac5ba805825da76410c181273ba90b1"


def read_trusted_workflows() -> dict:
    """Return the digest-pinned workflow entries from the manifest."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return manifest["trusted_workflows"]


def read_blob_bytes(relative_path: str) -> bytes:
    """Return a workflow file in its Git blob form with LF line endings."""
    content = (REPOSITORY_ROOT / relative_path).read_bytes()
    return content.replace(b"\r\n", b"\n")


class TrustedCheckoutPinTest(unittest.TestCase):
    """Trusted workflows check out with a release that handles SHA-256 ids."""

    def test_trusted_workflows_use_fixed_pin(self):
        stale = []
        checked_steps = 0
        for relative_path in sorted(read_trusted_workflows()):
            text = read_blob_bytes(relative_path).decode("utf-8")
            for line in text.splitlines():
                _, found, remainder = line.partition(CHECKOUT_PREFIX)
                if not found:
                    continue
                checked_steps += 1
                pin = remainder.split()[0]
                if pin != FIXED_PIN:
                    stale.append(f"{relative_path}: {pin}")
        self.assertGreater(checked_steps, 0)
        self.assertEqual(stale, [])

    def test_checker_schema_uses_fixed_pin(self):
        self.assertEqual(
            check_compliance_tree.CHECKOUT_ACTION, CHECKOUT_PREFIX + FIXED_PIN)

    def test_manifest_lists_only_current_digest(self):
        # A digest of a former file version would let a pull request restore
        # that version of a trusted workflow.
        mismatched = []
        for relative_path, entry in sorted(read_trusted_workflows().items()):
            digest = hashlib.sha256(read_blob_bytes(relative_path)).hexdigest()
            if entry["sha256"] != [digest]:
                mismatched.append(f"{relative_path}: {digest}")
        self.assertEqual(mismatched, [])


if __name__ == "__main__":
    unittest.main()
