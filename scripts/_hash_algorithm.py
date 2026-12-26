#!/usr/bin/env python3
"""Read the hash algorithm of a GitHub repository over the REST API.

A 64-character `uses:` pin names a commit only in a SHA-256 repository. In
a SHA-1 repository the same text can name a tag or a branch. The pin
checkers ask GitHub for the algorithm before they accept such a pin.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://api.github.com"
API_VERSION = "2026-03-10"
TOKEN_VARIABLE = "GH_TOKEN"
HTTP_TIMEOUT_SECONDS = 10
# A failed lookup keeps no record. The bound stops a tree with many
# unverified pins from sending one request for each pin without end.
MAX_REQUESTS = 50
# The documented answer is one short JSON object.
MAX_RESPONSE_BYTES = 4096
LOOPBACK_HOSTS = frozenset(("127.0.0.1", "localhost"))
HASH_ALGORITHMS = frozenset(("sha1", "sha256"))
SHA256_ALGORITHM = "sha256"
SHA256_COMMIT_LENGTH = 64
HEX_DIGITS = frozenset("0123456789abcdefABCDEF")
# GitHub limits an owner to 39 characters and a repository name to 100.
REPOSITORY_PATTERN = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9._-]{1,100}\Z")
DOT_NAMES = frozenset((".", ".."))
REPOSITORY_SEGMENTS = 2


class HashAlgorithmError(Exception):
    """A failed lookup with a message that states the cause."""


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    """Stop at the first redirect. The token then reaches one host only."""

    def redirect_request(self, *_arguments, **_options) -> None:
        """Return no follow-up request. urllib then raises the redirect status."""
        return None


def select_token(api_url: str, token: str) -> str:
    """Return the token for the exact GitHub API origin, or an empty string.

    The comparison covers the whole URL text. Another host, a port, user
    information, a path, or a query gets a request without credentials. A
    loopback test host gets none. That request travels in cleartext.
    """
    return token if api_url.rstrip("/") == API_URL else ""


def split_pin(reference: str) -> tuple[str, str]:
    """Return the repository and the revision of one `uses:` reference."""
    target, _separator, revision = reference.rpartition("@")
    segments = target.split("/")
    return "/".join(segments[:REPOSITORY_SEGMENTS]), revision


def is_long_commit_id(revision: str) -> bool:
    """Return whether a revision has the shape of a SHA-256 commit ID."""
    return len(revision) == SHA256_COMMIT_LENGTH and set(revision) <= HEX_DIGITS


def _parse_answer(body: bytes, repository: str) -> str:
    """Return the algorithm named by one endpoint answer."""
    if len(body) > MAX_RESPONSE_BYTES:
        raise HashAlgorithmError(
            f"GitHub sent an oversized answer for the hash algorithm of {repository}. "
            "Retry the check")
    try:
        document = json.loads(body.decode("utf-8"))
    except ValueError:
        document = None
    algorithm = document.get("hash_algorithm") if isinstance(document, dict) else None
    if algorithm not in HASH_ALGORITHMS:
        raise HashAlgorithmError(
            f"GitHub sent an unexpected answer for the hash algorithm of {repository}. "
            "Retry the check")
    return algorithm


class HashAlgorithmReader:
    """Read repository hash algorithms and remember each answer."""

    def __init__(self, api_url: str = API_URL, token: str | None = None,
                 timeout_seconds: float = HTTP_TIMEOUT_SECONDS,
                 max_requests: int = MAX_REQUESTS):
        parsed = urllib.parse.urlsplit(api_url)
        loopback = parsed.scheme == "http" and parsed.hostname in LOOPBACK_HOSTS
        if api_url.rstrip("/") != API_URL and not loopback:
            raise ValueError(f"the API URL must use {API_URL}. Fix the API URL")
        self._api_url = api_url.rstrip("/")
        supplied = os.environ.get(TOKEN_VARIABLE, "") if token is None else token
        self._token = select_token(api_url, supplied)
        self._timeout_seconds = timeout_seconds
        self._remaining_requests = max_requests
        self._opener = urllib.request.build_opener(_RefuseRedirect)
        self._algorithms: dict[str, str] = {}
        self._max_requests = max_requests

    def read(self, repository: str) -> str:
        """Return `sha1` or `sha256` for one `owner/name` repository.

        Every failure raises HashAlgorithmError. A repeated read of an
        answered repository sends no second request. A failed read keeps
        no record. The next read asks again.
        """
        key = repository.casefold()
        if key not in self._algorithms:
            self._algorithms[key] = self._fetch(repository)
        return self._algorithms[key]

    def build_request(self, repository: str) -> urllib.request.Request:
        """Return the request for one `owner/name` repository without sending it.

        A malformed repository name raises HashAlgorithmError.
        """
        name = repository.rpartition("/")[2]
        if not REPOSITORY_PATTERN.fullmatch(repository) or name in DOT_NAMES:
            raise HashAlgorithmError(
                "the pin names no owner/name repository. Pin an action as "
                "owner/name@commit")
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "action-pin-check",
            "X-GitHub-Api-Version": API_VERSION,
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return urllib.request.Request(
            f"{self._api_url}/repos/{repository}/hash-algorithm", headers=headers)

    def _fetch(self, repository: str) -> str:
        """Send one request and return the algorithm from its answer."""
        request = self.build_request(repository)
        if self._remaining_requests <= 0:
            raise HashAlgorithmError(
                f"the lookup reached its limit of {self._max_requests} requests in one "
                "run. Reduce the 64-character pins, then run the check again")
        self._remaining_requests -= 1
        try:
            with self._opener.open(request, timeout=self._timeout_seconds) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as error:
            raise HashAlgorithmError(
                f"GitHub answered {error.code} for the hash algorithm of {repository}. "
                f"Check the repository name and the token in {TOKEN_VARIABLE}") from error
        except (urllib.error.URLError, OSError) as error:
            raise HashAlgorithmError(
                f"GitHub is unreachable for the hash algorithm of {repository}. "
                "Retry the check") from error
        return _parse_answer(body, repository)


def find_long_pin_problem(reference: str, reader: HashAlgorithmReader) -> str:
    """Return why a 64-character pin is unverified, or an empty string.

    The pin passes only when GitHub reports SHA-256 for its repository.
    """
    repository, _revision = split_pin(reference)
    try:
        algorithm = reader.read(repository)
    except HashAlgorithmError as error:
        return f"has a 64-character pin that GitHub did not verify. {error}"
    if algorithm != SHA256_ALGORITHM:
        return (f"has a 64-character pin, and GitHub reports {algorithm} for {repository}. "
                "Use a full commit ID of that repository")
    return ""
