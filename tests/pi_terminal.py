#!/usr/bin/env python3
"""Drive the pi broker approve command through a real pseudo terminal.

The broker reads the request on standard input and the confirmation code on
its controlling terminal. The driver feeds the request through a pipe and
answers the terminal prompt, so both channels stay separate as in real use.
"""
import json
import os
import re
import select
import sys
from pathlib import Path

CODE_PATTERN = re.compile(rb"code: ([A-Z0-9]{8})")
READ_CHUNK_BYTES = 4096
READ_TIMEOUT_SECONDS = 60
CHILD_EXEC_FAILURE = 127


def _read_until(master: int, pattern: re.Pattern, output: bytearray):
    """Read terminal output until the pattern matches or the child closes it."""
    while True:
        match = pattern.search(bytes(output))
        if match:
            return match
        ready, _, _ = select.select([master], [], [], READ_TIMEOUT_SECONDS)
        if not ready:
            raise TimeoutError("the broker terminal stayed silent")
        try:
            chunk = os.read(master, READ_CHUNK_BYTES)
        except OSError:
            return None
        if not chunk:
            return None
        output.extend(chunk)


def _drain(master: int, output: bytearray) -> None:
    """Read the remaining terminal output until the child closes it."""
    while True:
        try:
            chunk = os.read(master, READ_CHUNK_BYTES)
        except OSError:
            return
        if not chunk:
            return
        output.extend(chunk)


def _spawn(broker: Path, environment: dict, read_end: int, cwd: str) -> tuple:
    """Fork the broker with the pty as its terminal and the pipe as stdin."""
    import pty

    pid, master = pty.fork()
    if pid == 0:
        try:
            os.dup2(read_end, 0)
            os.chdir(cwd)
            os.execve(sys.executable, [sys.executable, str(broker), "approve"], environment)
        finally:
            os._exit(CHILD_EXEC_FAILURE)
    return pid, master


def run_approve(broker: Path, state: Path, request: dict, cwd: str,
                answer: str = "") -> dict:
    """Run approve on a pseudo terminal and return its JSON answer.

    With an empty `answer` the driver types the code the broker shows.
    Otherwise it types `answer`.
    """
    environment = dict(os.environ)
    environment["PI_BROKER_STATE"] = str(state)
    read_end, write_end = os.pipe()
    pid, master = _spawn(broker, environment, read_end, cwd)
    os.close(read_end)
    os.write(write_end, json.dumps(request).encode("utf-8"))
    os.close(write_end)
    output = bytearray()
    match = _read_until(master, CODE_PATTERN, output)
    if match is not None:
        typed = answer or match.group(1).decode("ascii")
        os.write(master, typed.encode("ascii") + b"\n")
    _drain(master, output)
    os.close(master)
    os.waitpid(pid, 0)
    for line in reversed(bytes(output).decode("utf-8", "replace").splitlines()):
        line = line.strip()
        if line.startswith("{"):
            return json.loads(line)
    raise AssertionError(f"the broker printed no answer: {bytes(output)!r}")
