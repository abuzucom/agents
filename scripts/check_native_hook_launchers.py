#!/usr/bin/env python3
"""Launch each configured native gate command and require a destructive denial.

The check reads the Codex, Gemini, and Antigravity configurations. Every
configured command must use the isolated launcher form
`python -I -c ISOLATED_LAUNCHER_CODE <hook>.py [args]`. The check then finds
the registered `native_client_gate.py --client <client>` commands and runs
each one as an argument array from the directory the client uses and from a
nested directory. A destructive shell payload must come back as a deny in the
client format.

Source: `scripts/check_native_hook_launchers.py` of the pi-neapple-pizza
harness at commit 65f441a5f3f872fddaee7dd72d06fe15bdcfc17b (drift entries
D013 and D028).
"""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

NATIVE_GATE = "native_client_gate.py"
# Client, configuration, and the directory the client starts its hooks from.
CONFIGS = (("codex", ".codex/hooks.json", "."),
           ("gemini", ".gemini/settings.json", "."),
           ("antigravity", ".agents/hooks.json", ".agents"))
GEMINI_ROOT_VARIABLE = "$GEMINI_PROJECT_DIR"
DESTRUCTIVE_COMMAND = "rm -rf /"
DENY_EXIT = 2
TIMEOUT_SECONDS = 60
# A directory inside every repository root. A launch from it proves the
# launcher finds the root from a nested working directory.
NESTED_START = "hooks"
LAUNCH_KEYS = ("command", "commandWindows")
ISOLATED_PREFIX = ("python", "-I", "-c")
FORM_ERROR = "native hook launcher lacks the isolated python form"
# The client runs each registration through a shell. The code therefore holds
# no double quote, dollar sign, backtick, or backslash. Isolated mode keeps the
# working directory and user site out of sys.path. The launcher anchors at the
# nearest ancestor that holds `.git` and runs only a bare hook file name from
# its `hooks/` directory. That directory goes first on sys.path for the
# shared gate modules. Any launch failure exits 2.
ISOLATED_LAUNCHER_CODE = "\n".join((
    "import pathlib,runpy,sys",
    "try:",
    " here=pathlib.Path.cwd()",
    " root=next((p for p in (here,*here.parents) if (p/'.git').exists()),None)",
    " name=sys.argv[1] if len(sys.argv)>1 else ''",
    " if root is None or not name or pathlib.Path(name).name!=name: raise LookupError(name)",
    " target=root/'hooks'/name",
    " if not target.is_file(): raise LookupError(name)",
    " sys.path.insert(0,str(target.parent))",
    " sys.argv=[str(target),*sys.argv[2:]]",
    " runpy.run_path(str(target),run_name='__main__')",
    "except SystemExit:",
    " raise",
    "except BaseException:",
    " print('Hook launch failed. Restore the complete verified gate set.',file=sys.stderr)",
    " sys.exit(2)",
))


def collect_commands(value: object) -> list:
    """Return every configured command string in one client document.

    An explicit stack keeps a deeply nested document from exhausting the
    interpreter stack. Commands come back in order of appearance.
    """
    found = []
    pending = [value]
    while pending:
        current = pending.pop()
        if isinstance(current, dict):
            children = []
            for key, child in current.items():
                if key == "command" and isinstance(child, str):
                    children.append(("command", child))
                else:
                    children.append(("node", child))
            pending.extend(reversed(children))
        elif isinstance(current, list):
            pending.extend(("node", child) for child in reversed(current))
        elif isinstance(current, tuple):
            kind, item = current
            if kind == "command":
                found.append(item)
            else:
                pending.append(item)
    return found


def destructive_payload(client: str, root: Path) -> str:
    """Return a destructive shell payload in the native client shape."""
    if client == "antigravity":
        return json.dumps({"workspacePaths": [str(root)],
                           "toolCall": {"name": "run_command",
                                        "args": {"CommandLine": DESTRUCTIVE_COMMAND}}})
    return json.dumps({"hook_event_name": "PreToolUse", "cwd": str(root), "tool_name": "Bash",
                       "tool_input": {"command": DESTRUCTIVE_COMMAND}})


def launch_arguments(command: str, root: Path) -> list:
    """Split one configured command without a shell and expand the Gemini root.

    Every configured `command` string uses POSIX quoting. A Windows split
    would keep the quotes around the Gemini root inside the script path.
    """
    arguments = shlex.split(command, posix=True)
    return [argument.replace(GEMINI_ROOT_VARIABLE, str(root)) for argument in arguments]


def denied(client: str, result: subprocess.CompletedProcess) -> bool:
    """Return whether one native gate run reported a deny in the client format."""
    try:
        output = json.loads(result.stdout)
    except ValueError:
        return False
    if client == "codex":
        details = output.get("hookSpecificOutput", {}) if isinstance(output, dict) else {}
        return result.returncode == DENY_EXIT and details.get("permissionDecision") == "deny"
    return result.returncode == 0 and isinstance(output, dict) and output.get("decision") == "deny"


def read_document(client: str, path: Path) -> object:
    """Return one parsed client configuration."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{client} configuration is unreadable: {error}") from error


def launch_texts(value: object) -> list:
    """Return every `command` and `commandWindows` string in one document."""
    found = []
    pending = [value]
    while pending:
        current = pending.pop()
        if isinstance(current, dict):
            for key, child in current.items():
                if key in LAUNCH_KEYS and isinstance(child, str):
                    found.append(child)
                else:
                    pending.append(child)
        elif isinstance(current, list):
            pending.extend(current)
    return found


def has_isolated_form(command: str) -> bool:
    """Return whether one command uses the exact isolated launcher form."""
    try:
        arguments = shlex.split(command, posix=True)
    except ValueError:
        return False
    if len(arguments) < len(ISOLATED_PREFIX) + 2:
        return False
    hook_name = arguments[len(ISOLATED_PREFIX) + 1]
    return (tuple(arguments[:len(ISOLATED_PREFIX)]) == ISOLATED_PREFIX
            and arguments[len(ISOLATED_PREFIX)] == ISOLATED_LAUNCHER_CODE
            and Path(hook_name).name == hook_name)


def check_isolated_form(client: str, path: Path) -> None:
    """Raise ValueError when any command of one client lacks the isolated form."""
    for command in launch_texts(read_document(client, path)):
        if not has_isolated_form(command):
            raise ValueError(f"{client} {FORM_ERROR}")


def native_commands(client: str, path: Path) -> list:
    """Return the native gate commands one client configuration registers."""
    document = read_document(client, path)
    expected = f"{NATIVE_GATE} --client {client}"
    commands = [command for command in collect_commands(document) if expected in command]
    if not commands:
        raise ValueError(f"{client} native gate registration is absent")
    return commands


def check_native_launchers(root: Path) -> None:
    """Raise ValueError when a native gate command fails to deny a destructive call."""
    environment = dict(os.environ)
    environment.pop("CLAUDE_PROJECT_DIR", None)
    for client, relative, start in CONFIGS:
        path = root / relative
        # The launcher check reads only present configurations. The adoption
        # check fails a missing configuration or registration.
        if not path.exists():
            continue
        commands = native_commands(client, path)
        check_isolated_form(client, path)
        for command in commands:
            for directory in (root / start, root / NESTED_START):
                require_denial(client, command, root, directory, environment)


def require_denial(client: str, command: str, root: Path, directory: Path,
                   environment: dict) -> None:
    """Raise ValueError unless one launch from one directory denies."""
    result = subprocess.run(
        launch_arguments(command, root), input=destructive_payload(client, root),
        cwd=directory, capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=environment, timeout=TIMEOUT_SECONDS, check=False)
    if not denied(client, result):
        raise ValueError(f"the configured {client} native gate did not deny "
                         "a destructive shell call")


def main() -> int:
    """Run the native launcher check from the repository root."""
    try:
        check_native_launchers(Path.cwd())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"native hook launch verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
