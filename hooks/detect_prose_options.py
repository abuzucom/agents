#!/usr/bin/env python3
"""Block one stop when the final message offers choices in prose only.

AGENTS.md requires each open choice to reach the active human as one
question with one recommendation. Claude Code exposes AskUserQuestion for
that. This Stop hook reads the tail of the transcript. It blocks the stop
once when the last assistant message asks the human to choose and the turn
holds no question tool call.

The hook is advisory. Phrase matching cannot prove that a message offers a
choice. Any read or parse failure passes with a note on stderr, because a
false block on every stop would trap the session.
"""
import json
import os
import re
import stat
import sys

import _gate_core as core

GATE = "detect_prose_options.py"
TAIL_BYTES = 256 * 1024
MAX_LINE_CHARACTERS = 2000
QUESTION_TOOLS = frozenset({"AskUserQuestion", "ask_question"})
CHOICE_PHRASES = frozenset({"would you like me to", "do you want me to", "which option",
                            "which would you prefer", "let me know which", "option a",
                            "option 1", "or would you rather", "which approach"})
# Approval wording also appears in status text such as "Approved by CI". It
# counts only inside a question sentence and only as whole words.
APPROVAL_WORD = "approve"
APPROVAL_PHRASES = ("shall i", "should i proceed", "ok to proceed")
WORD_PATTERN = re.compile(r"[a-z]+")
# A period inside a version such as 0.99.3 is not a sentence end.
SENTENCE_ENDS = (". ", "! ")
# A report that quotes a finding or an example question asks the active
# human nothing. The scan skips fenced blocks, blockquote lines, inline code,
# and double-quoted text.
FENCE_MARKERS = ("```", "~~~")
BLOCKQUOTE_MARKER = ">"
INLINE_CODE_PATTERN = re.compile(r"`[^`\n]*`")
STRAIGHT_QUOTE_PATTERN = re.compile(r'"[^"\n]*"')
# The escapes keep this file ASCII. They match left and right curly quotes.
CURLY_QUOTE_PATTERN = re.compile("“[^”\n]*”")
QUOTED_PATTERNS = (INLINE_CODE_PATTERN, STRAIGHT_QUOTE_PATTERN, CURLY_QUOTE_PATTERN)
CLAUDE = "claude"
CODEX = "codex"
CODEX_MESSAGE_FIELD = "last_assistant_message"
QUESTION_TOOL_NAMES = {CLAUDE: "AskUserQuestion", CODEX: "request_user_input"}
BLOCK_TEMPLATE = ("The final message asks the active human to choose in prose. Ask through "
                  "{tool} instead. Use one question with two to four options and "
                  "mark the recommended option with (Recommended).")
BLOCK_REASON = BLOCK_TEMPLATE.format(tool=QUESTION_TOOL_NAMES[CLAUDE])


def _read_tail(path: str) -> str:
    """Return the decoded tail of one regular transcript file that is not a link."""
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode):
            raise OSError("transcript is not a regular file")
        handle = os.fdopen(descriptor, "rb")
    except OSError:
        os.close(descriptor)
        raise
    with handle:
        start = max(0, details.st_size - TAIL_BYTES)
        # One byte before the tail shows whether the tail starts on a record
        # boundary. Only a tail that starts inside a record drops its first line.
        handle.seek(max(0, start - 1))
        data = handle.read(TAIL_BYTES + (1 if start else 0))
    if not start:
        return data.decode("utf-8", errors="replace")
    on_boundary = data[:1] == b"\n"
    lines = data[1:].decode("utf-8", errors="replace").splitlines(keepends=True)
    return "".join(lines if on_boundary else lines[1:])


def _records(text: str) -> list:
    """Return the JSON object records of the transcript tail in order."""
    records = []
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def _message(record: dict) -> tuple:
    """Return (role, content blocks) for one transcript record."""
    message = record.get("message")
    if not isinstance(message, dict):
        return "", []
    content = message.get("content")
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    blocks = [block for block in content if isinstance(block, dict)] \
        if isinstance(content, list) else []
    return message.get("role", ""), blocks


def _is_human_turn(role: str, blocks: list) -> bool:
    """Return whether a record holds a typed human message and no tool result."""
    return role == "user" and not any(block.get("type") == "tool_result" for block in blocks)


def _current_turn(records: list) -> list:
    """Return the assistant blocks of every record after the last human message."""
    turn = []
    for record in reversed(records):
        role, blocks = _message(record)
        if _is_human_turn(role, blocks):
            break
        if role == "assistant":
            turn.append(blocks)
    turn.reverse()
    return turn


def _question_sentences(line: str) -> list:
    """Return the text of each sentence in one line that ends with a question mark."""
    sentences = []
    for part in line.split("?")[:-1]:
        start = max(part.rfind(end) for end in SENTENCE_ENDS)
        sentences.append(part[start + 1:].strip() if start >= 0 else part.strip())
    return sentences


def _asks_approval(sentence: str) -> bool:
    """Return whether one question sentence asks the human to approve an act."""
    if APPROVAL_WORD in WORD_PATTERN.findall(sentence):
        return True
    padded = f" {sentence} "
    return any(
        f" {phrase} " in padded for phrase in APPROVAL_PHRASES)


def _strip_inline(line: str) -> str:
    """Return one line without inline code spans or double-quoted text."""
    for pattern in QUOTED_PATTERNS:
        line = pattern.sub(" ", line)
    return line


def _strip_quoted(text: str) -> str:
    """Return the message text without closed fences, blockquotes, code, or quoted regions.

    Only a closed fence hides its lines. A message that ends inside a fence
    keeps the lines after the unmatched opening marker in the scan. An
    unclosed fence would otherwise hide a real question.
    """
    kept = []
    fenced = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(FENCE_MARKERS):
            in_fence = not in_fence
            fenced = []
            continue
        if in_fence:
            fenced.append(line)
        elif not stripped.startswith(BLOCKQUOTE_MARKER):
            kept.append(_strip_inline(line))
    if in_fence:
        kept.extend(_strip_inline(line) for line in fenced
                    if not line.lstrip().startswith(BLOCKQUOTE_MARKER))
    return "\n".join(kept)


def _offers_prose_choice(text: str) -> bool:
    """Return whether one message asks a question and names a choice phrase."""
    lowered = _strip_quoted(text).lower()
    if "?" not in lowered:
        return False
    lines = [line[:MAX_LINE_CHARACTERS] for line in lowered.splitlines()]
    if any(phrase in line for line in lines for phrase in CHOICE_PHRASES):
        return True
    return any(_asks_approval(sentence) for line in lines
               for sentence in _question_sentences(line))


def needs_question_tool(records: list) -> bool:
    """Return whether the current turn offers prose choices without a question call."""
    turn = _current_turn(records)
    blocks = [block for record_blocks in turn for block in record_blocks]
    if any(block.get("type") == "tool_use" and block.get("name") in QUESTION_TOOLS
           for block in blocks):
        return False
    texts = [block.get("text") for record_blocks in turn for block in record_blocks
             if block.get("type") == "text" and isinstance(block.get("text"), str)]
    return bool(texts) and _offers_prose_choice(texts[-1])


def _read_client() -> str:
    """Return the client named by `--client`, Claude without arguments, or an empty string.

    An empty string marks arguments the hook cannot read. Running the Claude
    transcript path on another client's payload would pass every stop
    without a scan, so the caller reports the fault.
    """
    arguments = sys.argv[1:]
    if not arguments:
        return CLAUDE
    if len(arguments) == 2 and arguments[0] == "--client" and arguments[1] in QUESTION_TOOL_NAMES:
        return arguments[1]
    return ""


def check_codex(payload: dict) -> int:
    """Block one Codex stop when the final message offers choices in prose.

    Codex passes the final text in `last_assistant_message`. A turn that
    reaches Stop has already resolved any question call, so a final prose
    question never showed the user option buttons.
    """
    if CODEX_MESSAGE_FIELD not in payload:
        # Codex declares the field required and nullable. An absent field
        # marks a changed payload contract, which would pass every stop.
        print(f"{GATE}: the Codex Stop payload has no {CODEX_MESSAGE_FIELD} "
              "field. Check the Codex hook schema. The check passed without a "
              "scan.", file=sys.stderr)
        return 0
    message = payload.get(CODEX_MESSAGE_FIELD)
    if isinstance(message, str) and _offers_prose_choice(message):
        reason = BLOCK_TEMPLATE.format(tool=QUESTION_TOOL_NAMES[CODEX])
        print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def main() -> int:
    """Read one Stop payload and block the stop once when prose offers choices."""
    client = _read_client()
    if not client:
        # A Stop hook that exits 2 blocks every stop on Codex. The advisory
        # check passes with a note so a registration fault stays visible.
        print(f"{GATE}: the hook arguments name no known --client value. Use "
              f"--client {CLAUDE} or --client {CODEX}. The check passed without a "
              "scan.", file=sys.stderr)
        return 0
    payload = core.read_payload()
    if not isinstance(payload, dict) or payload.get("stop_hook_active") is True:
        return 0
    if client == CODEX:
        return check_codex(payload)
    path = payload.get("transcript_path")
    if not isinstance(path, str) or not path:
        return 0
    try:
        records = _records(_read_tail(path))
    except (OSError, ValueError) as error:
        print(f"{GATE}: transcript unreadable ({type(error).__name__}). The check "
              "passed without a scan.", file=sys.stderr)
        return 0
    if needs_question_tool(records):
        print(json.dumps({"decision": "block", "reason": BLOCK_REASON}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
