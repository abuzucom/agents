#!/usr/bin/env python3
"""Test that the trusted digest check rejects a tree with the old checkout pin.

The cases feed the checker the committed manifest and workflow digests. One
tree holds the trusted workflows as committed. The other holds each trusted
workflow with the actions/checkout v4.4.0 pin restored.
"""
import hashlib
import sys
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts"))
import check_compliance_tree

# actions/checkout v7.0.1 handles SHA-256 repositories. v4.4.0 creates a
# SHA-1 repository and fails every fetch from a SHA-256 remote.
FIXED_PIN_LINE = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1"
LEGACY_PIN_LINE = "actions/checkout@11d5960a326750d5838078e36cf38b85af677262  # v4.4.0"
MISMATCH_MESSAGE = "trusted workflow does not match a manifest sha256"


def read_blob_bytes(relative_path: str) -> bytes:
    """Return a workflow file in its Git blob form with LF line endings."""
    content = (REPOSITORY_ROOT / relative_path).read_bytes()
    return content.replace(b"\r\n", b"\n")


def restore_legacy_pin(blob: bytes) -> bytes:
    """Return a workflow blob with the v4.4.0 checkout pin restored."""
    return blob.replace(FIXED_PIN_LINE.encode(), LEGACY_PIN_LINE.encode())


class TrustedOldPinTreeTest(unittest.TestCase):
    """The committed manifest admits only the v7.0.1 form of each workflow."""

    def setUp(self) -> None:
        self.exemptions = check_compliance_tree.load_exemptions(REPOSITORY_ROOT)
        self.trusted_paths = sorted(self.exemptions.trusted_workflows)
        self.assertGreater(len(self.trusted_paths), 0)

    def find_violations(self, blobs: dict) -> list:
        """Run the pinned digest check over one tree of workflow blobs."""
        digests = {path: hashlib.sha256(blob).hexdigest() for path, blob in blobs.items()}
        return check_compliance_tree._pinned_digest_violations(self.exemptions, digests)

    def test_committed_tree_passes(self) -> None:
        blobs = {path: read_blob_bytes(path) for path in self.trusted_paths}
        self.assertEqual(self.find_violations(blobs), [])

    def test_old_pin_tree_fails(self) -> None:
        blobs = {}
        for path in self.trusted_paths:
            committed = read_blob_bytes(path)
            legacy = restore_legacy_pin(committed)
            # A workflow without the fixed pin line would make this case vacuous.
            self.assertNotEqual(legacy, committed, path)
            blobs[path] = legacy
        expected = [f"{path}: {MISMATCH_MESSAGE}" for path in self.trusted_paths]
        self.assertEqual(self.find_violations(blobs), expected)

    def test_one_old_pin_fails(self) -> None:
        for legacy_path in self.trusted_paths:
            blobs = {path: read_blob_bytes(path) for path in self.trusted_paths}
            blobs[legacy_path] = restore_legacy_pin(blobs[legacy_path])
            self.assertEqual(
                self.find_violations(blobs), [f"{legacy_path}: {MISMATCH_MESSAGE}"])


if __name__ == "__main__":
    unittest.main()
