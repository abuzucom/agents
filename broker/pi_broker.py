#!/usr/bin/env python3
"""Decide pi tool calls outside the repository and record every decision.

The broker owns three things that a repository cannot hold safely.

The pin records the digest of every gate file the decision path runs and of
the broker itself. A gate that changed after the pin was written fails the
decision, so an edit to a gate in the working tree loses the decision until a
person pins the change again.

The audit log records every decision as an appended line that carries the
digest of the line before it. A record that was changed, removed, or
reordered breaks the chain, and the broker reports the break.

The approval store records one approval per act. An approval binds the
digest of the request it covers, and the broker consumes it once. A decision
that needs an answer from a human carries the ask to the caller, and the
caller returns an approval that the broker consumed.

Only a person at the controlling terminal can issue an approval. The
`approve` command shows the act on the terminal and accepts it only when the
typed line matches a one-time code. A process without a controlling
terminal, such as a pi tool call, gets a refusal. A name rule in the shell
gates would not hold, because an interpreter can run the broker under any
command line. The terminal check does not cover input injection through
`TIOCSTI` on kernels that still allow it, or a terminal session that the
agent shares with a person through a multiplexer.

The state directory lives outside the repository, so the tools that reach the
repository cannot reach the pin, the log, or the approvals. The operating
system boundary that keeps an agent out of the state directory belongs to the
sandbox work and is not in place yet.

The gates always load from the repository that holds the broker. The session
directory may be any Git work tree. The gates then judge that work tree.

Source: broker of the pi-neapple-pizza harness at commit
65f441a5f3f872fddaee7dd72d06fe15bdcfc17b, adapted for the canonical gates.

Commands:

    pin      record the current digests of the decision path
    decide   read one request on standard input and answer it
    approve  record one approval for a request that a human accepted
    status   report the pin, the approvals, and the log
"""
import argparse
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "hooks"
SHARED_MANIFEST = ROOT / "shared-files.json"
BROKER = Path(__file__).resolve()
ADAPTER = HOOKS / "pi_client_gate.py"
MAX_REQUEST_BYTES = 65536
MAX_REASON_CHARACTERS = 512
MAX_CONTEXT_CHARACTERS = 8192
MAX_AUDIT_LINE_BYTES = 65536
MAX_APPROVAL_RECORDS = 4096
LOCK_ATTEMPTS = 5
LOCK_BACKOFF_SECONDS = 0.2
PIN_VERSION = 1
STATE_NAME = "agents-pi-broker"
GIT_MARKER = ".git"
OWNER_ONLY_MODE = 0o700
FOREIGN_MODE_BITS = 0o077
APPROVAL_LOCK = "approvals.lock"
DECISION_LOCK = "decisions.lock"
# A typed code proves that a person at the controlling terminal read this
# act. Standard input carries the request, so an agent pipe cannot answer.
CONFIRMATION_CODE_LENGTH = 8
CONFIRMATION_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
MAX_CONFIRMATION_BYTES = 64
POSIX_TERMINAL = "/dev/tty"
WINDOWS_TERMINAL_INPUT = "CONIN$"
WINDOWS_TERMINAL_OUTPUT = "CONOUT$"
NO_TERMINAL_REASON = ("approve needs the controlling terminal of a person, and this "
                      "process has none, so the act stays unapproved")
UNCONFIRMED_REASON = "the typed code did not match, so the act stays unapproved"


def bounded_reason(text: str) -> str:
    """Return one printable reason bounded for a decision payload."""
    collapsed = " ".join(str(text).splitlines())
    printable = "".join(character for character in collapsed if 32 <= ord(character) < 127)
    return printable[:MAX_REASON_CHARACTERS]


def state_directory() -> Path:
    """Return the state directory that holds the pin, the log, and approvals."""
    override = os.environ.get("PI_BROKER_STATE", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA", "").strip()
        if base:
            return Path(base) / STATE_NAME
        return Path.home() / "AppData" / "Local" / STATE_NAME
    base = os.environ.get("XDG_STATE_HOME", "").strip()
    if base:
        return Path(base) / STATE_NAME
    return Path.home() / ".local" / "state" / STATE_NAME


def inside_work_tree(directory: Path) -> bool:
    """Return whether the directory or one of its parents holds Git metadata.

    `Path.parents` ends at the filesystem root, so the search stays bounded
    by the path depth.
    """
    for candidate in (directory, *directory.parents):
        if (candidate / GIT_MARKER).exists():
            return True
    return False


def normalized_digest(path: Path) -> str:
    """Return the digest of a file with the line endings normalized."""
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def decision_path_files() -> list:
    """Return the files the decision path runs, with their digests."""
    digests = {}
    for path in sorted(HOOKS.glob("*.py")):
        digests[f"hooks/{path.name}"] = normalized_digest(path)
    digests["broker/pi_broker.py"] = normalized_digest(BROKER)
    client = ROOT / "integrations" / "pi" / "agents-gate.ts"
    if client.is_file():
        digests["integrations/pi/agents-gate.ts"] = normalized_digest(client)
    return digests


def shared_manifest_digests() -> dict:
    """Return the recorded digests of the shared files."""
    if not SHARED_MANIFEST.is_file():
        return {}
    try:
        document = json.loads(SHARED_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    shared = document.get("shared")
    return shared if isinstance(shared, dict) else {}


def pin_path(directory: Path) -> Path:
    """Return the path of the pin file."""
    return directory / "pin.json"


def log_path(directory: Path) -> Path:
    """Return the path of the audit log."""
    return directory / "decisions.jsonl"


def approvals_path(directory: Path) -> Path:
    """Return the path of the approval store."""
    return directory / "approvals.jsonl"


def _lock_once(stream) -> None:
    """Take the exclusive lock on one open file."""
    stream.seek(0)
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextmanager
def state_lock(directory: Path, name: str):
    """Keep one operating-system lock while a chained store changes.

    The lock covers the read of the previous digest and the append, so two
    brokers cannot fork a chain or consume one approval twice. Each store
    has its own lock, and no caller holds two locks at once. A held lock is
    retried a bounded number of times before the call fails closed.
    """
    path = directory / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if os.fstat(stream.fileno()).st_size == 0:
            stream.write(b"\0")
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(LOCK_ATTEMPTS):
            try:
                _lock_once(stream)
                break
            except OSError as error:
                if attempt + 1 >= LOCK_ATTEMPTS:
                    raise OSError(
                        f"the approval store stayed locked after {LOCK_ATTEMPTS} "
                        f"attempts: {bounded_reason(str(error))}") from error
                time.sleep(LOCK_BACKOFF_SECONDS * (attempt + 1))
        yield


def request_digest(request: dict) -> str:
    """Return the digest of one request."""
    canonical = json.dumps(request, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def line_digest(record: dict, previous: str) -> str:
    """Return the digest of one audit line and the line before it."""
    body = dict(record)
    body["previous"] = previous
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_pin(directory: Path) -> dict:
    """Return the recorded pin, or an empty mapping when none exists."""
    path = pin_path(directory)
    if not path.is_file():
        return {}
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return document if isinstance(document, dict) else {}


def write_pin(directory: Path) -> int:
    """Record the current digests of the decision path."""
    ensure_state_directory(directory)
    digests = decision_path_files()
    manifest = shared_manifest_digests()
    mismatched = sorted(
        name for name, digest in manifest.items()
        if name in digests and digests[name] != digest)
    document = {
        "version": PIN_VERSION,
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "digests": digests,
        "shared": manifest,
        "shared_mismatched": mismatched,
    }
    pin_path(directory).write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"pinned": len(digests), "shared": len(manifest),
                      "shared_mismatched": mismatched}))
    return 0


def verify_pin(directory: Path) -> str:
    """Return a reason when the decision path no longer matches the pin."""
    pin = read_pin(directory)
    if not pin:
        return ("the broker holds no pin, so an operator must run the pin "
                "command before the broker decides a call")
    recorded = pin.get("digests")
    if not isinstance(recorded, dict) or not recorded:
        return "the recorded pin holds no digests"
    current = decision_path_files()
    if set(current) != set(recorded):
        return ("the decision path holds a file that the pin does not "
                "record, or the pin records a file that the decision path "
                "does not hold")
    for name in sorted(recorded):
        expected = recorded[name]
        actual = current.get(name)
        if actual is None:
            return f"the pinned file {name} is absent from the decision path"
        if actual != expected:
            return (f"the pinned file {name} changed after the pin, so the "
                    "decision fails closed")
    manifest = shared_manifest_digests()
    if not manifest:
        return ("the shared manifest is absent or unreadable, so the decision "
                "path cannot be verified")
    for name, digest in manifest.items():
        actual = current.get(name)
        if actual is None:
            continue
        if actual != digest:
            return (f"the shared file {name} no longer matches the shared "
                    "manifest")
    return ""


def read_request() -> dict:
    """Return the request read from standard input."""
    raw = sys.stdin.read(MAX_REQUEST_BYTES + 1)
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("the request exceeds the inspection bound")
    try:
        request = json.loads(raw)
    except ValueError as error:
        raise ValueError("the request is not valid JSON") from error
    if not isinstance(request, dict):
        raise ValueError("the request is not an object")
    return request


def validate_request(request: dict) -> dict:
    """Return the request with the fields the decision path needs.

    The session directory must exist inside a Git work tree. The branch,
    identity, and consent gates read that work tree, and a directory without
    one gives them no repository context to judge.
    """
    tool = request.get("tool")
    arguments = request.get("arguments")
    cwd = request.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        raise ValueError("the request names no session directory")
    resolved = Path(os.path.realpath(cwd))
    if not resolved.is_dir():
        raise ValueError("the session directory cannot be inspected")
    if not inside_work_tree(resolved):
        raise ValueError("the session directory sits outside any Git work tree")
    if tool is None:
        return {"cwd": str(resolved)}
    if not isinstance(tool, str) or not tool.strip():
        raise ValueError("the request names no tool")
    if not isinstance(arguments, dict):
        raise ValueError("the request carries no tool arguments")
    validated = {"tool": tool, "arguments": arguments, "cwd": str(resolved)}
    parent = request.get("parentToolCallId")
    if parent is not None:
        validated["parentToolCallId"] = parent
    return validated


def load_adapter():
    """Return the adapter module that runs the canonical gates."""
    if str(HOOKS) not in sys.path:
        sys.path.insert(0, str(HOOKS))
    import importlib.util

    spec = importlib.util.spec_from_file_location("pi_client_gate", ADAPTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def decide(request: dict) -> tuple:
    """Return the canonical decision, reason, and context for one request."""
    adapter = load_adapter()
    if "tool" not in request:
        decision, reason, context, warning = adapter.inspect_session(request["cwd"])
        return decision, reason, context, warning
    decision, reason = adapter.decide_tool_request(request, request["cwd"])
    context = ""
    if decision == "ask":
        context = reason
        reason = ("the act needs an answer from the active human, and the "
                  "broker holds no approval for it")
    return decision, reason, context, ""


def ensure_state_directory(directory: Path) -> None:
    """Create the state directory with owner-only permissions.

    The state directory holds the approval tokens. Another account on the
    host must not read it, so a directory that keeps group or other access
    stops the broker. Windows ignores these mode bits. There the directory
    relies on the per-user ACL of `LOCALAPPDATA`.
    """
    directory.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        return
    try:
        os.chmod(directory, OWNER_ONLY_MODE)
        mode = directory.stat().st_mode
    except OSError as error:
        raise OSError(f"the broker could not restrict the state directory: "
                      f"{bounded_reason(str(error))}. Fix the directory permissions "
                      "and run the command again") from error
    if mode & FOREIGN_MODE_BITS:
        raise OSError("the broker could not restrict the state directory to its owner. "
                      "Fix the directory permissions and run the command again")


def _generate_confirmation_code() -> str:
    """Return one random code a person types to confirm an act."""
    return "".join(secrets.choice(CONFIRMATION_ALPHABET)
                   for _index in range(CONFIRMATION_CODE_LENGTH))


@contextmanager
def _controlling_terminal():
    """Yield (reader, writer) text streams on the controlling terminal.

    A process without a controlling terminal raises OSError. Standard input
    and output never stand in for the terminal.
    """
    if os.name == "nt":
        reader = open(WINDOWS_TERMINAL_INPUT, "r", encoding="utf-8")
        writer = open(WINDOWS_TERMINAL_OUTPUT, "w", encoding="utf-8")
    else:
        descriptor = os.open(POSIX_TERMINAL, os.O_RDWR | os.O_NOCTTY)
        reader = os.fdopen(descriptor, "r", encoding="utf-8", closefd=False)
        writer = os.fdopen(descriptor, "w", encoding="utf-8", closefd=True)
    try:
        yield reader, writer
    finally:
        reader.close()
        writer.close()


def confirm_on_terminal(tool: str, digest: str, reason: str) -> None:
    """Raise OSError unless a person at the terminal types the shown code."""
    code = _generate_confirmation_code()
    try:
        with _controlling_terminal() as (reader, writer):
            writer.write(f"pi broker approval\n  tool: {bounded_reason(tool)}\n"
                         f"  request: {digest}\n  gate: {bounded_reason(reason)}\n"
                         f"Type this code to approve, or anything else to refuse. "
                         f"code: {code}\n> ")
            writer.flush()
            typed = reader.readline(MAX_CONFIRMATION_BYTES).strip()
    except OSError as error:
        raise OSError(NO_TERMINAL_REASON) from error
    if not hmac.compare_digest(typed.encode("utf-8"), code.encode("ascii")):
        raise OSError(UNCONFIRMED_REASON)


def append_record(path: Path, record: dict) -> str:
    """Append one record to a file and return the digest of the line."""
    path.parent.mkdir(parents=True, exist_ok=True)
    previous = ""
    if path.is_file():
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    previous = json.loads(line).get("digest", "")
    body = dict(record)
    body["previous"] = previous
    body["digest"] = line_digest(body, previous)
    line = json.dumps(body, sort_keys=True, separators=(",", ":"))
    if len(line) > MAX_AUDIT_LINE_BYTES:
        body = {"time": body.get("time"), "decision": "deny",
                "reason": "the audit record exceeds the line bound",
                "previous": previous}
        body["digest"] = line_digest(body, previous)
        line = json.dumps(body, sort_keys=True, separators=(",", ":"))
    digest = body["digest"]
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(descriptor, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    return digest


def verify_audit_chain(directory: Path) -> str:
    """Return a reason when the audit log chain is broken.

    Every line carries the digest of the line before it and its own digest.
    A record that was changed, removed, or reordered breaks the chain, and a
    log that lost its first lines breaks it as well.
    """
    path = log_path(directory)
    if not path.is_file():
        return ""
    previous = ""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    return "the audit log holds a record that cannot be read"
                if not isinstance(record, dict):
                    return "the audit log holds a record that is not an object"
                if record.get("previous") != previous:
                    return "the audit log chain is broken"
                digest = record.get("digest")
                if not isinstance(digest, str) or not digest:
                    return "the audit log holds a record without a digest"
                body = {key: value for key, value in record.items() if key != "digest"}
                if line_digest(body, previous) != digest:
                    return "the audit log holds a record that does not match its digest"
                previous = digest
    except OSError as error:
        return f"the audit log cannot be read: {bounded_reason(str(error))}"
    return ""


def read_approvals(directory: Path) -> list:
    """Return the recorded approvals."""
    path = approvals_path(directory)
    if not path.is_file():
        return []
    records = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))
    return records[-MAX_APPROVAL_RECORDS:]


def record_approval(directory: Path, request: dict) -> int:
    """Record one approval for a request that a human accepted.

    The approval answers a real gate decision. The broker records nothing
    unless the gate asked for an answer, so an approval cannot be recorded
    for an act the policy would have allowed or denied.
    """
    ensure_state_directory(directory)
    failure = verify_pin(directory)
    if failure:
        raise OSError(failure)
    validated = validate_request(request)
    decision, _reason, context, _warning = decide(validated)
    if decision != "ask":
        raise OSError("the act needs no answer from the active human")
    digest = request_digest(validated)
    confirm_on_terminal(validated.get("tool", "session"), digest, context)
    token = secrets.token_hex(32)
    record = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "request": digest,
        "token": token,
    }
    with state_lock(directory, APPROVAL_LOCK):
        append_record(approvals_path(directory), record)
    print(json.dumps({"approval": token, "request": record["request"]}))
    return 0


def verify_approval_chain(directory: Path) -> str:
    """Return a reason when the approval store chain is broken.

    The store carries the digest of the line before it, so a record that
    was changed, removed, or reordered breaks the chain.
    """
    path = approvals_path(directory)
    if not path.is_file():
        return ""
    previous = ""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    return "the approval store holds a record that cannot be read"
                if not isinstance(record, dict):
                    return "the approval store holds a record that is not an object"
                if record.get("previous") != previous:
                    return "the approval store chain is broken"
                digest = record.get("digest")
                if not isinstance(digest, str) or not digest:
                    return "the approval store holds a record without a digest"
                body = {key: value for key, value in record.items() if key != "digest"}
                if line_digest(body, previous) != digest:
                    return ("the approval store holds a record that does not "
                            "match its digest")
                previous = digest
    except OSError as error:
        return f"the approval store cannot be read: {bounded_reason(str(error))}"
    return ""


def consume_approval(directory: Path, digest: str, token: str) -> bool:
    """Return whether a matching approval was consumed for one request.

    An approval covers one act and one act only. A token that already holds a
    consumption record never matches again, and the lock keeps two brokers
    from consuming one approval at the same time.
    """
    with state_lock(directory, APPROVAL_LOCK):
        chain_failure = verify_approval_chain(directory)
        if chain_failure:
            raise OSError(chain_failure)
        records = read_approvals(directory)
        issued = None
        consumed = False
        for record in records:
            if record.get("token") != token:
                continue
            if record.get("consumed"):
                consumed = True
                continue
            issued = record
        if issued is None or consumed:
            return False
        if issued.get("request") != digest:
            return False
        append_record(approvals_path(directory), {
            "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "request": digest,
            "token": token,
            "consumed": True,
        })
        return True


def decide_command(request: dict) -> int:
    """Answer one request and record the decision."""
    directory = state_directory()
    ensure_state_directory(directory)
    failure = verify_pin(directory)
    chain_failure = verify_audit_chain(directory)
    if chain_failure:
        failure = chain_failure
    if failure:
        # A broken pin or log decides the call before the request is read, so
        # the operator sees the integrity failure first.
        return record_denial(directory, request, failure)
    validated = validate_request(request)
    digest = request_digest(validated)
    token = request.get("approval")
    consumed = False
    if isinstance(token, str) and token:
        consumed = consume_approval(directory, digest, token)
    decision, reason, context, warning = decide(validated)
    if decision == "ask" and consumed:
        decision, reason, context = "allow", "", ""
    tool = validated.get("tool", "session")
    return report_decision(directory, digest, tool, consumed,
                           (decision, reason, context, warning))


def report_decision(directory: Path, digest: str, tool: str, consumed: bool,
                    outcome: tuple) -> int:
    """Record one decision in the audit log, print it, and return the exit code."""
    decision, reason, context, warning = outcome
    record = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "request": digest,
        "tool": tool,
        "decision": decision,
        "reason": reason[:MAX_REASON_CHARACTERS],
        "approval": consumed,
    }
    with state_lock(directory, DECISION_LOCK):
        append_record(log_path(directory), record)
    print(json.dumps({"decision": decision, "reason": reason[:MAX_REASON_CHARACTERS],
                      "context": context[:MAX_CONTEXT_CHARACTERS],
                      "warning": warning[:MAX_CONTEXT_CHARACTERS],
                      "record": record["request"]}))
    return 0 if decision in ("allow", "ask") else 2


def record_denial(directory: Path, request: dict, failure: str) -> int:
    """Record an integrity denial for a request the broker did not inspect."""
    tool = request.get("tool")
    label = tool if isinstance(tool, str) and tool else "session"
    return report_decision(directory, request_digest(request), label, False,
                           ("deny", failure, "", ""))


def status_command() -> int:
    """Report the pin, the approvals, and the audit log."""
    directory = state_directory()
    pin = read_pin(directory)
    failure = verify_pin(directory)
    chain_failure = verify_audit_chain(directory)
    approvals = read_approvals(directory)
    # Consumption appends its own record, so a token counts once and stays
    # pending only until a consumption record names it.
    issued = {record.get("token") for record in approvals if not record.get("consumed")}
    consumed = {record.get("token") for record in approvals if record.get("consumed")}
    pending = issued - consumed
    lines = 0
    if log_path(directory).is_file():
        with open(log_path(directory), "r", encoding="utf-8") as handle:
            lines = sum(1 for line in handle if line.strip())
    print(json.dumps({
        "state": str(directory),
        "pinned": bool(pin),
        "pin_failure": failure,
        "chain_failure": chain_failure,
        "approvals": len(issued),
        "pending_approvals": len(pending),
        "records": lines,
    }))
    return 0


def main() -> int:
    """Run one broker command."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("pin")
    commands.add_parser("decide")
    commands.add_parser("approve")
    commands.add_parser("status")
    options = parser.parse_args()
    try:
        if options.command == "pin":
            return write_pin(state_directory())
        if options.command == "approve":
            return record_approval(state_directory(), read_request())
        if options.command == "status":
            return status_command()
        return decide_command(read_request())
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        reason = " ".join(str(error).splitlines())
        print(json.dumps({"decision": "deny", "reason": reason[:MAX_REASON_CHARACTERS]}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
