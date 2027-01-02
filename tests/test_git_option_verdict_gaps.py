"""Git option spellings keep the verdict of the option Git reads.

Each case sends one command to the real shell gates. The three gates share
one core Git verdict, so each case checks all of them.
"""
import unittest

from tests.read_only_branch_support import BranchFixture, decision
from tests.test_gate_parity import _gate_core as core
from tests.test_gate_parity import bash, cmd, powershell

GATES = (("bash", bash), ("powershell", powershell), ("cmd", cmd))
PLAN_MODE = "plan"
CONTROL_LOOKALIKES = (
    "git merge --edit HEAD",
    "git merge --mess --abort HEAD",
    "git merge -q --abort",
    "git pull --edit --no-tags --no-prune origin main",
    "git rm --q hooks/_gate_core.py",
    "git restore --q hooks/_gate_core.py",
)
CONTROL_COMMANDS = (
    "git merge --abort", "git merge --continue", "git merge --quit",
    "git rebase --abort", "git rebase --skip", "git rebase --edit-todo",
    "git cherry-pick --quit", "git revert --continue", "git am --abort",
)
CLEAN_DELETES = (
    "git clean -fdx -exn",
    "git clean -fdxen",
    "git clean -fdx -e -n",
    "git clean -fdx --exclude -n",
    "git clean -fdx --excl --dry-run",
    "git clean -fdx -- . --dry-run",
    "git clean -fdx -- -n",
    "git clean -n --no-dry-run -fdx",
)
CLEAN_REPORTS = (
    "git clean -n", "git clean -fdn", "git clean -nfd", "git clean --dry-run",
    "git clean --dry -fdx", "git clean -fdx -e keep -n", "git clean -ekeep -n",
    "git clean -n -- docs",
)
PAGER_LAUNCHES = (
    "git grep -O pattern",
    "git grep -Ocat pattern",
    "git grep -nOcat pattern",
    "git grep -5Ocat pattern",
    "git grep --open-files-in-pager=cat pattern",
    "git grep --open=cat pattern",
    "git grep --op=cat pattern",
    "git grep -e -- -Ocat",
)
PLAIN_SEARCHES = (
    "git grep pattern", "git grep -n pattern", "git grep -eOpen",
    "git grep -o pattern", "git grep --only-matching pattern",
    "git grep -e one --or -e two",
)


class ControlFlagTest(unittest.TestCase):
    """Only an exact leading control flag marks an in-progress operation."""

    def test_control_lookalikes_deny(self) -> None:
        for command in CONTROL_LOOKALIKES:
            for name, gate in GATES:
                with self.subTest(command=command, gate=name):
                    self.assertEqual(gate(command), "deny")

    def test_quiet_reset_checks_gates(self) -> None:
        options = [("--hard", ""), ("--q", "")]
        self.assertFalse(core._has_control_flag(options, ["HEAD"]))

    def test_control_commands_pass(self) -> None:
        for command in CONTROL_COMMANDS:
            with self.subTest(command=command):
                self.assertNotEqual(bash(command), "deny")


class CleanVerdictTest(unittest.TestCase):
    """A clean asks unless a real dry-run option applies."""

    def test_clean_deletes_ask(self) -> None:
        for command in CLEAN_DELETES:
            for name, gate in GATES:
                with self.subTest(command=command, gate=name):
                    self.assertEqual(gate(command), "ask")

    def test_clean_reports_pass(self) -> None:
        for command in CLEAN_REPORTS:
            for name, gate in GATES[:2]:
                with self.subTest(command=command, gate=name):
                    self.assertEqual(gate(command), "")
            # The CMD gate adds a bulk delete check that reads only exact literals.
            with self.subTest(command=command, gate="cmd"):
                self.assertNotEqual(cmd(command), "deny")


class GrepPagerTest(unittest.TestCase):
    """A grep that starts a program asks, and denies where only reads pass."""

    def test_pager_launch_asks(self) -> None:
        for command in PAGER_LAUNCHES:
            for name, gate in GATES:
                with self.subTest(command=command, gate=name):
                    self.assertEqual(gate(command), "ask")

    def test_plan_mode_launch_denies(self) -> None:
        for command in PAGER_LAUNCHES:
            for name, gate in GATES:
                with self.subTest(command=command, gate=name):
                    self.assertEqual(gate(command, PLAN_MODE), "deny")

    def test_plain_search_passes(self) -> None:
        for command in PLAIN_SEARCHES:
            for name, gate in GATES:
                with self.subTest(command=command, gate=name):
                    self.assertEqual(gate(command), "")


class StableBranchGrepTest(unittest.TestCase):
    """The primary branch denies every spelling of the program option."""

    def test_stable_branch_launch_denies(self) -> None:
        fixture = BranchFixture(self, "main")
        for command in PAGER_LAUNCHES:
            with self.subTest(command=command):
                self.assertEqual(decision(fixture.shell(command)), "deny")

    def test_stable_branch_search_passes(self) -> None:
        fixture = BranchFixture(self, "main")
        self.assertEqual(decision(fixture.shell("git grep -n fixture")), "allow")


if __name__ == "__main__":
    unittest.main()
