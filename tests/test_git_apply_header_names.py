"""The git apply check reads patch header names the way Git reads them.

Git decodes C-style quoted names and drops a timestamp after a traditional
header name. The first class applies such patches with the installed Git.
"""
import tempfile
import unittest
from pathlib import Path

from tests.test_staged_gate_edits import load_core, run_git

TARGET = "scripts/check_gate_adoption.py"
HUNK = "@@ -1 +1 @@\n-A\n+B\n"
TIMESTAMP = " 2024-01-01 00:00:00.000000000 +0000"
DIRECTORY_ESCAPE = "\\163cripts/check_gate_adoption.py"
FILE_ESCAPE = "scripts/check_gate_adoption\\056py"


def build_patch(name: str, suffix: str = "", git_header: bool = True) -> str:
    """Return a one-line patch whose headers spell `name` as given."""
    quote = '"' if "\\" in name else ""
    old, new = f"{quote}a/{name}{quote}", f"{quote}b/{name}{quote}"
    first = f"diff --git {old} {new}\n" if git_header else ""
    return f"{first}--- {old}{suffix}\n+++ {new}{suffix}\n{HUNK}"


GATE_PATCHES = {
    "directory escape": build_patch(DIRECTORY_ESCAPE),
    "file escape": build_patch(FILE_ESCAPE),
    "space timestamp": build_patch(TARGET, TIMESTAMP, git_header=False),
    "tab timestamp": build_patch(TARGET, "\t" + TIMESTAMP.strip(), git_header=False),
}
ORDINARY_PATCHES = {
    "plain": build_patch("docs/readme.md"),
    "escaped": build_patch("docs/caf\\303\\251.md"),
    "timestamp": build_patch("docs/readme.md", TIMESTAMP, git_header=False),
}


class HeaderNameCase(unittest.TestCase):
    """Write patches below a scratch repository."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.patch = self.root / "change.patch"

    def write_patch(self, text: str) -> str:
        """Store one patch with LF line endings and return its path."""
        self.patch.write_bytes(text.encode("utf-8"))
        return str(self.patch)


class InstalledGitTest(HeaderNameCase):
    """The installed Git applies each spelling to the decoded path."""

    def test_git_decodes_header_names(self) -> None:
        run_git(self.root, "init", "-q", "-b", "main")
        target = self.root / TARGET
        target.parent.mkdir(parents=True)
        for label, text in GATE_PATCHES.items():
            with self.subTest(label=label):
                target.write_text("A\n", encoding="utf-8")
                run_git(self.root, "apply", self.write_patch(text))
                self.assertEqual(target.read_text(encoding="utf-8"), "B\n")


class ApplyVerdictTest(HeaderNameCase):
    """The core denies each spelling that reaches a gate file."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.core = load_core()

    def verdict(self, text: str) -> tuple:
        """Return the core verdict for applying one patch."""
        path = self.write_patch(text)
        return self.core.gate_revision_verdict("apply", [path], ["apply", path], str(self.root))

    def test_gate_names_deny(self) -> None:
        for label, text in GATE_PATCHES.items():
            with self.subTest(label=label):
                self.assertEqual(self.verdict(text)[0], "deny")

    def test_escaped_rename_denies(self) -> None:
        text = f'diff --git a/x.py b/y.py\nrename from x.py\nrename to "{DIRECTORY_ESCAPE}"\n'
        self.assertEqual(self.verdict(text)[0], "deny")

    def test_malformed_name_denies(self) -> None:
        for name in ('"a/docs/x', '"a/docs/\\q.md"', '"a/docs/\\9.md"'):
            with self.subTest(name=name):
                self.assertEqual(self.verdict(f"--- {name}\n+++ {name}\n{HUNK}")[0], "deny")

    def test_ordinary_names_pass(self) -> None:
        for label, text in ORDINARY_PATCHES.items():
            with self.subTest(label=label):
                self.assertEqual(self.verdict(text), ("", ""))


if __name__ == "__main__":
    unittest.main()
