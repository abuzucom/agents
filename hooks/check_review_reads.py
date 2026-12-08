#!/usr/bin/env python3
"""Block one stop when a reply reports on reviews that the session never read in full.

AGENTS.md requires every review and review comment read in full before a
summary or an act. This hook runs when a reply discusses reviews. A reply
discusses reviews when it links a review or comment anchor, or when it marks
a finding verified true, verified false, or unverified, or names a review
verdict or severity tag, next to the word review or finding.

Claude Code and Codex pass a transcript. The hook checks, in order:

1. The transcript since the last compaction fetches the issue comments,
   the reviews, and the review comments of each pull request the reply
   names. A reply that names none discusses the pull request of the newest
   fetch. A filtered or piped fetch does not count. A REST fetch counts only
   for a repository that the reply links, when the reply links one.
2. Each fetch output parses in full. A full page needs the next page.
3. The reply names every Markdown heading of every review on the current
   head of the discussed pull requests and gives a finding count for each.
4. Each verified true or verified false line cites `path:line`. A read of
   at most 300 lines covers that line, or grep output lists it.
5. Each declined, handled, or minor label quotes at least three words from
   a prompt the active human typed. A transcript without such a prompt
   skips this check with a note.

Gemini passes no transcript. Its BeforeTool event records fetch commands and
file reads in the session scratch folder. Its AfterAgent event runs checks 1
and 4 against that record.

The hook is advisory. Phrase matching cannot prove a faithful summary. A
read or parse failure passes with a note on stderr, because a false block on
every stop would trap the session. A repeat stop after a block passes.
"""
import os
import sys

# Python puts the script directory first on sys.path. A hooks/ file named like a
# standard library module would then replace that module in this gate. The
# interpreter loads os and sys during startup, so these two imports skip hooks/.
_HOOKS_DIRECTORY = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
sys.path[:] = [entry for entry in sys.path
               if os.path.realpath(entry or os.curdir) != _HOOKS_DIRECTORY]
sys.path.append(_HOOKS_DIRECTORY)

import json
import re
import shlex
import stat
from pathlib import Path

try:
    import _gate_core as core
except ImportError:
    # main() reports the missing module and passes. An import failure here
    # would end the advisory check with a traceback instead of a note.
    core = None

GATE = "check_review_reads.py"
CLAUDE = "claude"
CODEX = "codex"
GEMINI = "gemini"
CLIENTS = (CLAUDE, CODEX, GEMINI)
TRANSCRIPT_TAIL_BYTES = 32 * 1024 * 1024
RECORD_TAIL_BYTES = 1024 * 1024
RECORD_NAME = "review-reads.jsonl"
PRIVATE_FILE_MODE = 0o600
COMPACT_BOUNDARY_SUBTYPE = "compact_boundary"
CODEX_COMPACTED_TYPE = "compacted"
CODEX_RESPONSE_TYPE = "response_item"
# GitHub REST returns 30 items per page without per_page. The wrapper
# comments form always asks for 100.
GITHUB_DEFAULT_PAGE_SIZE = 30
WRAPPER_PAGE_SIZE = 100
FIRST_PAGE = 1
# Claude Read returns 2000 lines from the offset when the call names no limit.
CLAUDE_READ_DEFAULT_LIMIT = 2000
WHOLE_FILE_END = float("inf")
ISSUE_COMMENTS = "issue comments"
REVIEWS = "reviews"
REVIEW_COMMENTS = "review comments"
SURFACES = (ISSUE_COMMENTS, REVIEWS, REVIEW_COMMENTS)
REST_SURFACES = {("issues", "comments"): ISSUE_COMMENTS, ("pulls", "reviews"): REVIEWS,
                 ("pulls", "comments"): REVIEW_COMMENTS}
MIN_SHA_PREFIX = 7
# gh api --paginate fetches every page, so no later page is due.
PAGINATED = 0
# A wider read window shows a file, not the one cited line.
MAX_EVIDENCE_LINES = 300
# A shorter quote matches common words in almost any prompt.
MIN_QUOTE_WORDS = 3

WRAPPER_FETCH_PATTERN = re.compile(r"trusted_gh\.py\s+comments\s+pr\s+(\d+)")
REST_FETCH_PATTERN = re.compile(
    r"repos/([\w.-]+/[\w.-]+)/(pulls|issues)/(\d+)/(reviews|comments)\b")
WRAPPER_PAGE_PATTERN = re.compile(r"--page\s+(\d+)")
REST_PAGE_PATTERN = re.compile(r"[?&]page=(\d+)")
PER_PAGE_PATTERN = re.compile(r"[?&]per_page=(\d+)")
FIELD_PAGE_PATTERN = re.compile(r"(?:-[fF]|--(?:raw-)?field)[ =]page=(\d+)")
FIELD_PER_PAGE_PATTERN = re.compile(r"(?:-[fF]|--(?:raw-)?field)[ =]per_page=(\d+)")
PAGINATE_PATTERN = re.compile(r"(?:^|\s)--paginate(?:\s|$)")
# gh api prints only the filtered result for these options.
FILTER_OPTIONS = frozenset({"--jq", "-q", "--template", "-t"})
PIPE_WORDS = frozenset({"|", "|&"})
NEXT_PAGE_NOTE_PATTERN = re.compile(r"^note: page \d+ holds .*$", re.MULTILINE)
SAVED_OUTPUT_PATTERN = re.compile(r"[Ff]ull output saved to:?\s*(\S+)")
JSON_START_PATTERN = re.compile(r"[\[{]")
WHITESPACE_PATTERN = re.compile(r"\s*")
# Claude Read prints each line after its number and a tab or a right arrow.
READ_LINE_PREFIX_PATTERN = re.compile("^ *[0-9]+(?:\t|→)", re.MULTILINE)
SED_RANGE_PATTERN = re.compile(r"^(\d+)(?:,(\d+))?p$")
REVIEW_ANCHOR_PATTERN = re.compile(r"#(?:pullrequestreview-|discussion_r|issuecomment-)\d+")
VERDICT_PATTERN = re.compile(r"\b(?:verified\s+(?:true|false)|unverified)\b", re.IGNORECASE)
REVIEW_VERDICT_PATTERN = re.compile(
    r"\b(?:BLOCK|APPROVE|CHANGES_REQUESTED|REQUEST_CHANGES|NEEDS-HUMAN)\b"
    r"|\[(?:CRITICAL|HIGH|MEDIUM|LOW)\]")
REVIEW_WORD_PATTERN = re.compile(r"\b(?:reviews?|findings?)\b", re.IGNORECASE)
PULL_REFERENCE_PATTERN = re.compile(
    r"(?:/pull/|\bPR\s*#?|\bpull request\s+#?|(?<![\w/&#])#)(\d+)", re.IGNORECASE)
LINKED_REPOSITORY_PATTERN = re.compile(r"github\.com/([\w.-]+/[\w.-]+)/pull/\d+")
HEAD_LINE_PATTERN = re.compile(r"\b(?:head|commit|sha)\b", re.IGNORECASE)
HEADING_PATTERN = re.compile(r"^ {0,3}#{1,6}[ \t](.*)$", re.MULTILINE)
HEADING_TRAILER = " \t#"
COUNT_PATTERN = re.compile(r"\b\d+\s+findings?\b", re.IGNORECASE)
MARK_PATTERN = re.compile(r"\bverified\s+(?:true|false)\b", re.IGNORECASE)
# A citation is a path token with a file extension, a colon, and a line.
CITE_PATTERN = re.compile(r"([\w./-]+):(\d+)")
DECISION_PATTERN = re.compile(r"\b(?:declined|handled|minor)\b", re.IGNORECASE)
# The escapes keep this file ASCII. They match left and right curly quotes.
QUOTE_PATTERNS = (re.compile(r'"([^"\n]+)"'), re.compile("“([^”\n]+)”"))
SHA_TOKEN_PATTERN = re.compile(r"\b[0-9a-f]{7,40}\b")
EMPHASIS_CHARACTERS = str.maketrans("", "", "*_`")
SHELL_TOOLS = frozenset({"Bash", "shell", "exec_command", "run_shell_command", "local_shell"})
READ_TOOLS = frozenset({"Read", "read_file"})
GREP_TOOLS = frozenset({"Grep"})
GREP_COMMANDS = frozenset({"grep", "egrep", "fgrep", "rg"})
PATH_KEYS = ("file_path", "absolute_path", "path")
WHOLE_FILE_COMMANDS = frozenset({"cat", "nl", "less", "more"})
SHELL_SEPARATORS = frozenset({"&&", "||", "|", ";"})
BLOCK_SUFFIX = (" Read every review and review comment in full before any summary, "
                "as AGENTS.md Review comments requires. Then send the report again.")


def normalize(text: str) -> str:
    """Return lowercase text without emphasis marks and with single spaces."""
    return " ".join(text.translate(EMPHASIS_CHARACTERS).lower().split()).rstrip(":")


def reports_on_reviews(reply: str) -> bool:
    """Return whether one reply discusses reviews or review findings."""
    if REVIEW_ANCHOR_PATTERN.search(reply):
        return True
    verdict = VERDICT_PATTERN.search(reply) or REVIEW_VERDICT_PATTERN.search(reply)
    return bool(verdict) and bool(REVIEW_WORD_PATTERN.search(reply))


def _rest_page_size(command: str) -> int:
    """Return the page size of one REST fetch, or PAGINATED for a --paginate fetch."""
    if PAGINATE_PATTERN.search(command):
        return PAGINATED
    size = PER_PAGE_PATTERN.search(command) or FIELD_PER_PAGE_PATTERN.search(command)
    return int(size.group(1)) if size else GITHUB_DEFAULT_PAGE_SIZE


def fetch_target(command: str):
    """Return (surface, pull number, page, page size) for one review fetch command, or None."""
    wrapper = WRAPPER_FETCH_PATTERN.search(command)
    if wrapper:
        page = WRAPPER_PAGE_PATTERN.search(command)
        return (ISSUE_COMMENTS, int(wrapper.group(1)),
                int(page.group(1)) if page else FIRST_PAGE, WRAPPER_PAGE_SIZE)
    rest = REST_FETCH_PATTERN.search(command)
    if not rest:
        return None
    surface = REST_SURFACES.get((rest.group(2), rest.group(4)))
    if surface is None:
        return None
    page = REST_PAGE_PATTERN.search(command) or FIELD_PAGE_PATTERN.search(command)
    return (surface, int(rest.group(3)), int(page.group(1)) if page else FIRST_PAGE,
            _rest_page_size(command))


def fetch_repository(command: str):
    """Return the lowercase owner/repo of one REST fetch, or None for the wrapper form."""
    rest = REST_FETCH_PATTERN.search(command)
    return rest.group(1).lower() if rest else None


def fetch_filtered(command: str) -> bool:
    """Return whether one fetch command filters, templates, or pipes its output."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        words = list(lexer)
    except ValueError:
        return True
    return any(word in PIPE_WORDS or word.split("=", 1)[0] in FILTER_OPTIONS for word in words)


def fetch_record(command: str, target: tuple, output) -> dict:
    """Return the session record of one review fetch."""
    return {"target": target, "output": output, "repository": fetch_repository(command),
            "filtered": fetch_filtered(command)}


def runs_grep(command) -> bool:
    """Return whether one shell command runs grep, rg, or git grep."""
    if not isinstance(command, str):
        return False
    words = _command_words(command)
    for index, word in enumerate(words):
        name = os.path.basename(word)
        if name in GREP_COMMANDS:
            return True
        if name == "git" and words[index + 1:index + 2] == ["grep"]:
            return True
    return False


def _command_words(command: str) -> list:
    """Return the shell words of one command, or an empty list when it will not split."""
    try:
        return shlex.split(command)
    except ValueError:
        return []


def _sed_read(words: list, index: int):
    """Return one (path, start, end) read for a `sed -n 'A,Bp' path` at `index`, or None."""
    rest = words[index + 1:index + 4]
    if len(rest) < 3 or rest[0] != "-n":
        return None
    window = SED_RANGE_PATTERN.match(rest[1])
    if not window:
        return None
    start = int(window.group(1))
    end = int(window.group(2)) if window.group(2) else start
    return rest[2], start, end


def _whole_file_reads(words: list, index: int) -> list:
    """Return whole-file reads for the operands of one cat-like command at `index`."""
    reads = []
    for word in words[index + 1:]:
        if word in SHELL_SEPARATORS:
            break
        if not word.startswith("-"):
            reads.append((word, 1, WHOLE_FILE_END))
    return reads


def shell_reads(command: str) -> list:
    """Return the (path, start, end) file reads that one shell command performs."""
    words = _command_words(command)
    reads = []
    for index, word in enumerate(words):
        name = os.path.basename(word)
        if name == "sed":
            found = _sed_read(words, index)
            reads.extend([found] if found else [])
        elif name in WHOLE_FILE_COMMANDS:
            reads.extend(_whole_file_reads(words, index))
    return reads


def tool_read(tool_input: dict, zero_based: bool):
    """Return one (path, start, end) read for a Read or read_file call, or None."""
    path = next((tool_input.get(key) for key in PATH_KEYS
                 if isinstance(tool_input.get(key), str)), None)
    if path is None:
        return None
    offset = tool_input.get("offset")
    limit = tool_input.get("limit")
    start = (offset + 1 if zero_based else offset) if isinstance(offset, int) else 1
    if isinstance(limit, int):
        return path, start, start + limit - 1
    if zero_based:
        return path, start, WHOLE_FILE_END
    return path, start, start + CLAUDE_READ_DEFAULT_LIMIT - 1


class Session:
    """Hold the fetches, reads, grep outputs, and human prompts of one session window."""

    def __init__(self):
        self.fetches = []
        self.reads = []
        self.read_outputs = []
        self.grep_outputs = []
        self.humans = []
        self.has_outputs = True

    def add_call(self, name: str, tool_input: dict, output, zero_based: bool = False) -> None:
        """Record one tool call and its output text, or None when the output is unknown."""
        if name in READ_TOOLS:
            found = tool_read(tool_input, zero_based)
            self.reads.extend([found] if found else [])
        command = tool_input.get("command", tool_input.get("cmd"))
        is_shell = name in SHELL_TOOLS and isinstance(command, str)
        if is_shell:
            target = fetch_target(command)
            if target is not None:
                self.fetches.append(fetch_record(command, target, output))
                return
            self.reads.extend(shell_reads(command))
        # Only grep output lists a file line. Other output can echo review text.
        is_grep = name in GREP_TOOLS or (is_shell and runs_grep(command))
        if is_grep and isinstance(output, str):
            self.grep_outputs.append(output)


def _strip_read_prefixes(text: str) -> str:
    """Return Read tool output without its line number prefixes."""
    return READ_LINE_PREFIX_PATTERN.sub("", text)


def parsed_fetch(fetch: dict, session: Session):
    """Return the parsed item list of one fetch, or None when it is not complete."""
    output = fetch["output"]
    if fetch.get("filtered") or not isinstance(output, str):
        return None
    text = NEXT_PAGE_NOTE_PATTERN.sub("", output).strip()
    saved = SAVED_OUTPUT_PATTERN.search(text)
    json_start = JSON_START_PATTERN.search(text)
    # A marker inside the JSON comes from a review body, not from the client.
    if saved and (json_start is None or saved.start() < json_start.start()):
        text = _saved_output(saved.group(1), session)
    return json_arrays(text)


def json_arrays(text):
    """Return the items of one JSON array or of concatenated pages, or None."""
    if not isinstance(text, str) or not text:
        return None
    decoder = json.JSONDecoder()
    items, position = [], 0
    while position < len(text):
        try:
            value, position = decoder.raw_decode(text, position)
        except ValueError:
            return None
        if not isinstance(value, list):
            return None
        items.extend(value)
        position = WHITESPACE_PATTERN.match(text, position).end()
    return items


def _saved_output(path: str, session: Session):
    """Return the text of a full Read of one saved output file, or None."""
    for read_path, start, end, text in session.read_outputs:
        if read_path == path and start == 1 and end >= CLAUDE_READ_DEFAULT_LIMIT:
            return _strip_read_prefixes(text)
    return None


def discussed_pulls(session: Session, reply: str) -> set:
    """Return the pull requests the reply names, or the newest fetched one."""
    named = {int(number) for number in PULL_REFERENCE_PATTERN.findall(reply)}
    if named or not session.fetches:
        return named
    return {session.fetches[-1]["target"][1]}


def _counts_as_read(fetch: dict, repositories: set) -> bool:
    """Return whether one fetch counts toward a full read of its pull request."""
    if fetch.get("filtered") or fetch["target"][2] != FIRST_PAGE:
        return False
    repository = fetch.get("repository")
    return not isinstance(repository, str) or not repositories or repository in repositories


def fetch_defect(session: Session, reply: str):
    """Return a defect when a discussed pull request lacks a fetch of every review surface."""
    repositories = {name.lower() for name in LINKED_REPOSITORY_PATTERN.findall(reply)}
    fetched = {}
    for fetch in session.fetches:
        if _counts_as_read(fetch, repositories):
            surface, number = fetch["target"][:2]
            fetched.setdefault(number, set()).add(surface)
    complete = {number for number, surfaces in fetched.items() if surfaces >= set(SURFACES)}
    missing = sorted(discussed_pulls(session, reply) - complete)
    if missing:
        return (f"The session never fetched every review surface ({', '.join(SURFACES)}) "
                f"for pull request {missing[0]}.")
    if not complete:
        return (f"The session never fetched every review surface ({', '.join(SURFACES)}) "
                "for one pull request.")
    return None


def completeness_defect(session: Session, _reply: str):
    """Return a defect for a cut fetch output or a full page without the next page."""
    pages = {fetch["target"][:3] for fetch in session.fetches}
    for fetch in session.fetches:
        surface, number, page, size = fetch["target"]
        items = parsed_fetch(fetch, session)
        if items is None:
            return (f"The {surface} fetch for pull request {number} page {page} did not "
                    "return complete JSON. Read the full output, not a preview.")
        if size != PAGINATED and len(items) >= size and (surface, number, page + 1) not in pages:
            return (f"The {surface} fetch for pull request {number} page {page} fills its "
                    f"page. Fetch page {page + 1}.")
    return None


def _items_by_surface(session: Session, pulls=None) -> dict:
    """Return the parsed dict items of every complete fetch of `pulls`, keyed by surface."""
    found = {surface: [] for surface in SURFACES}
    for fetch in session.fetches:
        if pulls is not None and fetch["target"][1] not in pulls:
            continue
        items = parsed_fetch(fetch, session) or []
        found[fetch["target"][0]].extend(item for item in items if isinstance(item, dict))
    return found


def current_head(items: dict):
    """Return the commit of the newest review, or None when no review names one."""
    reviews = [item for item in items[REVIEWS] if isinstance(item.get("commit_id"), str)]
    if not reviews:
        return None
    timed = [item for item in reviews if isinstance(item.get("submitted_at"), str)]
    if timed:
        # GitHub writes submitted_at as UTC ISO 8601, so text order is time order.
        return max(timed, key=lambda item: item["submitted_at"])["commit_id"]
    return reviews[-1]["commit_id"]


def _line_names_head(line: str, head: str) -> bool:
    """Return whether one body line holds a prefix of `head`."""
    return any(head.startswith(token) for token in SHA_TOKEN_PATTERN.findall(line)
               if len(token) >= MIN_SHA_PREFIX)


def _on_head(item: dict, surface: str, head) -> bool:
    """Return whether one review item belongs to the current head."""
    if head is None:
        return True
    if surface != ISSUE_COMMENTS:
        return item.get("commit_id") == head
    body = item.get("body") if isinstance(item.get("body"), str) else ""
    # A SHA counts only on a line that calls it a head, commit, or sha.
    return any(_line_names_head(line, head) for line in body.splitlines()
               if HEAD_LINE_PATTERN.search(line))


def head_headings(session: Session, pulls=None) -> list:
    """Return the heading list of each current head review of `pulls` that holds headings."""
    items = _items_by_surface(session, pulls)
    head = current_head(items)
    found = []
    for surface in SURFACES:
        for item in items[surface]:
            body = item.get("body")
            headings = HEADING_PATTERN.findall(body) if isinstance(body, str) else []
            if headings and _on_head(item, surface, head):
                found.append([normalize(heading.rstrip(HEADING_TRAILER)) for heading in headings])
    return found


def section_defect(session: Session, reply: str):
    """Return a defect when the reply drops a heading or a count of a current head review."""
    reviews = head_headings(session, discussed_pulls(session, reply))
    text = normalize(reply)
    for position, headings in enumerate(reviews, start=1):
        omitted = [heading for heading in headings if heading not in text]
        if omitted:
            return (f"The reply omits {len(omitted)} section heading(s) of current head "
                    f"review {position}. Report every section of every review.")
    if len(COUNT_PATTERN.findall(reply)) < len(reviews):
        return (f"The reply gives fewer finding counts than the {len(reviews)} current head "
                "review(s) with sections. State the count for each review.")
    return None


def covers(read: tuple, path: str, line: int) -> bool:
    """Return whether one (path, start, end) read covers `line` of `path`."""
    read_path, start, end = read
    if end - start + 1 > MAX_EVIDENCE_LINES:
        return False
    normalized = read_path.replace("\\", "/")
    matches = normalized == path or normalized.endswith("/" + path)
    return matches and start <= line <= end


def _line_in_output(session: Session, path: str, line: int) -> bool:
    """Return whether grep output lists `path:line` the way grep -n prints it."""
    pattern = re.compile(rf"(?:^|[\s/]){re.escape(path)}:{line}[:-]", re.MULTILINE)
    return any(pattern.search(output) for output in session.grep_outputs)


def citation_defect(session: Session, reply: str):
    """Return a defect for an uncited or unread true or false mark."""
    for number, line in enumerate(reply.splitlines(), start=1):
        if not MARK_PATTERN.search(line):
            continue
        cites = [(path, cited) for path, cited in CITE_PATTERN.findall(line)
                 if "." in path.rsplit("/", 1)[-1]]
        if not cites:
            return (f"Reply line {number} marks a finding true or false and cites no "
                    "file and line. Cite the line that settles it.")
        for path, cited in cites:
            if not (any(covers(read, path, int(cited)) for read in session.reads)
                    or _line_in_output(session, path, int(cited))):
                return (f"Reply line {number} cites a line that no read in the session "
                        "covers. Read the cited code before marking the finding.")
    return None


def decision_defect(session: Session, reply: str):
    """Return a defect for a declined, handled, or minor label without a human quote."""
    if not session.humans:
        # A rollout shape this hook cannot parse would otherwise block every label.
        if DECISION_PATTERN.search(reply):
            print(f"{GATE}: the transcript holds no human prompt. The decision label "
                  "check did not run.", file=sys.stderr)
        return None
    prompts = [" ".join(text.split()) for text in session.humans]
    for number, line in enumerate(reply.splitlines(), start=1):
        if not DECISION_PATTERN.search(line):
            continue
        quotes = [" ".join(match.split()) for pattern in QUOTE_PATTERNS
                  for match in pattern.findall(line)]
        quotes = [quote for quote in quotes if len(quote.split()) >= MIN_QUOTE_WORDS]
        if not any(quote in prompt for quote in quotes for prompt in prompts):
            return (f"Reply line {number} labels a finding declined, handled, or minor "
                    "without a quote from the active human. Quote the decision.")
    return None


def review_defect(session: Session, reply: str):
    """Return the first defect of one reviewed reply, or None."""
    # Gemini records hold no tool outputs or prompts, so only the fetch and
    # citation checks apply there.
    if session.has_outputs:
        checks = (fetch_defect, completeness_defect, section_defect, citation_defect,
                  decision_defect)
    else:
        checks = (fetch_defect, citation_defect)
    for check in checks:
        defect = check(session, reply)
        if defect:
            return defect
    return None


def read_tail(path: str, limit: int) -> str:
    """Return the decoded tail of one regular file that is not a link."""
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode):
            raise OSError("the file is not a regular file")
        handle = os.fdopen(descriptor, "rb")
    except OSError:
        os.close(descriptor)
        raise
    with handle:
        start = max(0, details.st_size - limit)
        handle.seek(start)
        data = handle.read(limit)
    text = data.decode("utf-8", errors="replace")
    # A tail that starts inside a record drops that partial first line.
    return text.split("\n", 1)[1] if start and "\n" in text else text


def json_lines(text: str) -> list:
    """Return the JSON object lines of one transcript in order."""
    records = []
    for line in text.splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict):
            records.append(record)
    return records


def after_last(records: list, is_boundary) -> list:
    """Return the records after the last boundary record."""
    for index in range(len(records) - 1, -1, -1):
        if is_boundary(records[index]):
            return records[index + 1:]
    return records


def _claude_blocks(record: dict) -> tuple:
    """Return (role, content blocks) of one Claude transcript record."""
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    blocks = [block for block in content if isinstance(block, dict)] \
        if isinstance(content, list) else []
    role = message.get("role", "") if isinstance(message, dict) else ""
    return role, blocks


def _result_text(block: dict) -> str:
    """Return the text of one Claude tool_result block."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(part.get("text", "") for part in content
                         if isinstance(part, dict) and isinstance(part.get("text"), str))
    return ""


def _is_claude_boundary(record: dict) -> bool:
    """Return whether one record is a Claude compaction boundary."""
    return record.get("type") == "system" and record.get("subtype") == COMPACT_BOUNDARY_SUBTYPE


def _is_claude_prompt(record: dict, blocks: list) -> bool:
    """Return whether one user record holds a prompt the active human typed."""
    if record.get("isMeta") is True or record.get("isCompactSummary") is True:
        return False
    return not any(block.get("type") == "tool_result" for block in blocks)


def _claude_record(record: dict, calls: dict, results: dict, session: Session) -> str:
    """Record one Claude transcript record and return its assistant text."""
    role, blocks = _claude_blocks(record)
    if role == "user" and _is_claude_prompt(record, blocks):
        session.humans.extend(block.get("text", "") for block in blocks
                              if block.get("type") == "text")
        return ""
    texts = []
    for block in blocks:
        kind = block.get("type")
        if kind == "tool_use" and isinstance(block.get("input"), dict):
            calls[block.get("id")] = (block.get("name"), block["input"])
        elif kind == "tool_result":
            results[block.get("tool_use_id")] = _result_text(block)
        elif kind == "text" and role == "assistant":
            texts.append(block.get("text", ""))
    return "\n".join(texts)


def claude_session(records: list) -> tuple:
    """Return (session, last assistant text) for Claude records after the last compaction."""
    session = Session()
    calls, results = {}, {}
    last_text = ""
    for record in after_last(records, _is_claude_boundary):
        text = _claude_record(record, calls, results, session)
        last_text = text or last_text
    for call_id, (name, tool_input) in calls.items():
        output = results.get(call_id)
        session.add_call(name, tool_input, output)
        found = tool_read(tool_input, False) if name in READ_TOOLS else None
        if found and isinstance(output, str):
            session.read_outputs.append((*found, output))
    return session, last_text


def _codex_payload(record: dict) -> dict:
    """Return the payload of one Codex response item, or an empty dict."""
    payload = record.get("payload")
    if record.get("type") != CODEX_RESPONSE_TYPE or not isinstance(payload, dict):
        return {}
    return payload


def _codex_arguments(payload: dict) -> dict:
    """Return the tool input of one Codex function call as a dict with a command string."""
    try:
        arguments = json.loads(payload.get("arguments", ""))
    except (TypeError, ValueError):
        return {}
    if not isinstance(arguments, dict):
        return {}
    command = arguments.get("command", arguments.get("cmd"))
    if isinstance(command, list) and all(isinstance(word, str) for word in command):
        # Codex wraps a shell string as ["bash", "-lc", "<command>"].
        wrapped = len(command) == 3 and command[1] in ("-c", "-lc")
        arguments["command"] = command[2] if wrapped else shlex.join(command)
    return arguments


def _codex_output(payload: dict) -> str:
    """Return the text of one Codex function call output."""
    output = payload.get("output")
    if not isinstance(output, str):
        return ""
    try:
        wrapped = json.loads(output)
    except ValueError:
        return output
    if isinstance(wrapped, dict) and isinstance(wrapped.get("output"), str):
        return wrapped["output"]
    return output


def _codex_prompt(payload: dict) -> str:
    """Return the text of one Codex user message, or an empty string."""
    if payload.get("type") != "message" or payload.get("role") != "user":
        return ""
    content = payload.get("content")
    return "\n".join(block.get("text", "") for block in content
                     if isinstance(block, dict) and block.get("type") == "input_text") \
        if isinstance(content, list) else ""


def codex_session(records: list) -> Session:
    """Return the session of one Codex rollout after the last compaction."""
    session = Session()
    calls, results = {}, {}
    for record in after_last(records, lambda item: item.get("type") == CODEX_COMPACTED_TYPE):
        payload = _codex_payload(record)
        kind = payload.get("type")
        if kind == "function_call":
            calls[payload.get("call_id")] = (payload.get("name"), _codex_arguments(payload))
        elif kind == "function_call_output":
            results[payload.get("call_id")] = _codex_output(payload)
        else:
            prompt = _codex_prompt(payload)
            session.humans.extend([prompt] if prompt else [])
    for call_id, (name, tool_input) in calls.items():
        session.add_call(name, tool_input, results.get(call_id))
    return session


def block(client: str, defect: str) -> None:
    """Print one block in the native format of `client`."""
    decision = "deny" if client == GEMINI else "block"
    print(json.dumps({"decision": decision, "reason": defect + BLOCK_SUFFIX}))


def checked_reply(payload: dict, last_text: str) -> str:
    """Return the payload reply, or the last transcript reply when the payload has none."""
    reply = payload.get("last_assistant_message")
    if not isinstance(reply, str) or not reply:
        return last_text
    if last_text and reply.strip() != last_text.strip():
        print(f"{GATE}: the Stop payload reply and the last transcript reply differ. "
              "The check reads the payload reply.", file=sys.stderr)
    return reply


def check_transcript(client: str, payload: dict) -> int:
    """Check one Claude or Codex Stop event against its transcript."""
    path = payload.get("transcript_path")
    if not isinstance(path, str) or not path:
        print(f"{GATE}: the Stop payload names no transcript. The check passed "
              "without a scan.", file=sys.stderr)
        return 0
    try:
        records = json_lines(read_tail(path, TRANSCRIPT_TAIL_BYTES))
    except (OSError, ValueError) as error:
        print(f"{GATE}: transcript unreadable ({type(error).__name__}). The check "
              "passed without a scan.", file=sys.stderr)
        return 0
    if client == CODEX:
        session, last_text = codex_session(records), ""
    else:
        session, last_text = claude_session(records)
    reply = checked_reply(payload, last_text)
    if reports_on_reviews(reply):
        defect = review_defect(session, reply)
        if defect:
            block(client, defect)
    return 0


def project_root(payload: dict):
    """Return the nearest directory at or above the payload cwd that holds .git, or None."""
    cwd = payload.get("cwd")
    start = Path(cwd) if isinstance(cwd, str) and cwd else Path(
        os.environ.get("GEMINI_PROJECT_DIR", os.getcwd()))
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def _record_supported(session_id) -> bool:
    """Return whether the session id and platform allow a link-safe record file."""
    import _zones
    return (_zones.valid_session_id(session_id) and hasattr(os, "O_NOFOLLOW")
            and hasattr(os, "O_DIRECTORY") and os.open in os.supports_dir_fd)


def _open_record(root: Path, session_id: str, flags: int) -> int:
    """Open the session record below `.scratch/<session id>/` without following a link."""
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    for name in (".scratch", session_id):
        try:
            child = os.open(name, directory_flags, dir_fd=descriptor)
        finally:
            os.close(descriptor)
        descriptor = child
    try:
        return os.open(RECORD_NAME, flags | os.O_NOFOLLOW, PRIVATE_FILE_MODE, dir_fd=descriptor)
    finally:
        os.close(descriptor)


def gemini_events(tool: str, tool_input: dict) -> list:
    """Return the record lines for one Gemini tool call."""
    if tool in READ_TOOLS:
        found = tool_read(tool_input, True)
        return [{"read": [found[0], found[1], found[2] if found[2] != WHOLE_FILE_END else None]}] \
            if found else []
    command = tool_input.get("command")
    if tool not in SHELL_TOOLS or not isinstance(command, str):
        return []
    target = fetch_target(command)
    if target is not None:
        return [{"fetch": list(target), "repository": fetch_repository(command),
                 "filtered": fetch_filtered(command)}]
    return [{"read": [path, start, end if end != WHOLE_FILE_END else None]}
            for path, start, end in shell_reads(command)]


def record_gemini_call(root: Path, payload: dict) -> None:
    """Append the fetches and reads of one Gemini tool call to the session record."""
    import prepare_session_workspace
    session_id = payload.get("session_id")
    tool, tool_input = payload.get("tool_name"), payload.get("tool_input")
    if not isinstance(tool, str) or not isinstance(tool_input, dict):
        return
    lines = gemini_events(tool, tool_input)
    if not lines or not _record_supported(session_id):
        return
    prepare_session_workspace.prepare(str(root), session_id)
    descriptor = _open_record(root, session_id, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    with os.fdopen(descriptor, "a", encoding="utf-8") as handle:
        handle.write("".join(json.dumps(line) + "\n" for line in lines))


def gemini_session(root: Path, session_id) -> Session:
    """Return the session that the Gemini record holds. Gemini records no outputs."""
    session = Session()
    session.has_outputs = False
    if not _record_supported(session_id):
        return session
    try:
        descriptor = _open_record(root, session_id, os.O_RDONLY)
    except FileNotFoundError:
        return session
    with os.fdopen(descriptor, "rb") as handle:
        text = handle.read()[-RECORD_TAIL_BYTES:].decode("utf-8", errors="replace")
    for line in json_lines(text):
        if isinstance(line.get("fetch"), list):
            repository = line.get("repository")
            session.fetches.append({
                "target": tuple(line["fetch"]), "output": None,
                "repository": repository if isinstance(repository, str) else None,
                "filtered": line.get("filtered") is True})
        elif isinstance(line.get("read"), list):
            path, start, end = line["read"]
            session.reads.append((path, start, WHOLE_FILE_END if end is None else end))
    return session


def check_gemini(payload: dict) -> int:
    """Record one Gemini BeforeTool call or check one AfterAgent response."""
    root = project_root(payload)
    if root is None:
        print(f"{GATE}: no repository root above the Gemini cwd. The check passed "
              "without a scan.", file=sys.stderr)
        return 0
    event = payload.get("hook_event_name")
    try:
        if event == "BeforeTool":
            record_gemini_call(root, payload)
            return 0
        response = payload.get("prompt_response")
        if event != "AfterAgent" or not isinstance(response, str):
            return 0
        if reports_on_reviews(response):
            defect = review_defect(gemini_session(root, payload.get("session_id")), response)
            if defect:
                block(GEMINI, defect)
    except (ImportError, OSError, ValueError, TypeError) as error:
        print(f"{GATE}: session record unusable ({type(error).__name__}). The check "
              "passed without a scan.", file=sys.stderr)
    return 0


def read_client() -> str:
    """Return the client named by `--client`, or an empty string for other arguments."""
    arguments = sys.argv[1:]
    if len(arguments) == 2 and arguments[0] == "--client" and arguments[1] in CLIENTS:
        return arguments[1]
    return ""


def main() -> int:
    """Read one event payload and check a reply that reports on reviews."""
    if core is None:
        print(f"{GATE}: the shared module _gate_core is missing. Restore the complete "
              "gate set. The check passed without a scan.", file=sys.stderr)
        return 0
    client = read_client()
    if not client:
        # A hook that exits 2 blocks every stop on Codex. The advisory check
        # passes with a note so a registration fault stays visible.
        print(f"{GATE}: the hook arguments name no known --client value. Use one of "
              f"{', '.join(CLIENTS)}. The check passed without a scan.", file=sys.stderr)
        return 0
    payload = core.read_payload()
    if not isinstance(payload, dict) or payload.get("stop_hook_active") is True:
        return 0
    if client == GEMINI:
        return check_gemini(payload)
    return check_transcript(client, payload)


if __name__ == "__main__":
    sys.exit(main())
