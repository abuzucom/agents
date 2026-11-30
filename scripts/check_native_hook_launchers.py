#!/usr/bin/env python3
"""Launch each configured native gate command and require a destructive denial.

The check reads the Codex, Gemini, and Antigravity configurations, finds the
registered `native_client_gate.py --client <client>` commands, and runs each
one as an argument array from the directory the client uses. A destructive
shell payload must come back as a deny in the client format.

Source: `scripts/check_native_hook_launchers.py` of the pi-neapple-pizza
harness at commit 65f441a5f3f872fddaee7dd72d06fe15bdcfc17b. The isolated
launcher form check stays out until the native launchers move to that form.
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


def native_commands(client: str, path: Path) -> list:
    """Return the native gate commands one client configuration registers."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{client} configuration is unreadable: {error}") from error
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
        for command in native_commands(client, path):
            result = subprocess.run(
                launch_arguments(command, root), input=destructive_payload(client, root),
                cwd=root / start, capture_output=True, text=True, encoding="utf-8",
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
