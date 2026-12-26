#!/usr/bin/env python3
"""A change to the hash algorithm lookup module needs gate approval.

The trusted tree checker loads scripts/_hash_algorithm.py for each
64-character pin. A change to that module changes the verdict of a trusted
gate. The gate integrity checker lists the module as a protected file.
"""
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_gate_pr_integrity

LOOKUP_MODULE = "scripts/_hash_algorithm.py"


class LookupModuleProtectionTest(unittest.TestCase):
    """The lookup module sits in the protected file list."""

    def test_lookup_module_needs_approval(self):
        self.assertTrue(check_gate_pr_integrity.requires_approval([LOOKUP_MODULE]))

    def test_case_variant_needs_approval(self):
        self.assertTrue(check_gate_pr_integrity.requires_approval([LOOKUP_MODULE.upper()]))

    def test_module_file_exists(self):
        self.assertTrue((REPO_ROOT / LOOKUP_MODULE).is_file())


if __name__ == "__main__":
    unittest.main()
