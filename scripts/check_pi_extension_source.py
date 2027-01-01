#!/usr/bin/env python3
"""Check that the pi extension pin names bytes its source repository holds.

`scripts/check_pi_extension_pin.py` proves that the copy below
`integrations/pi/` matches `pin.json`. This check proves the next link. It
fetches `main` of the source repository, reads each pinned file at the pinned
commit, and compares its SHA-256 digest with `pin.json`.

The pinned commit must be part of `main`. GitHub also serves a commit that
only a fork or an unmerged branch holds. Such a commit fails the check. A Git
object ID never counts as proof of content.

The check needs network access and no credentials. The source is public.

Exit 0 when the source holds every pinned byte. Exit 1 on any finding,
including a failed fetch. Exit 2 on a usage error.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from scripts.check_pi_extension_pin import (
        EXTENSION_DIRECTORY, MANIFEST_NAME, SOURCE_REPOSITORY, load_manifest,
        validate_manifest)
except ImportError:
    from check_pi_extension_pin import (
        EXTENSION_DIRECTORY, MANIFEST_NAME, SOURCE_REPOSITORY, load_manifest,
        validate_manifest)

SOURCE_URL = f"https://github.com/{SOURCE_REPOSITORY}"
SOURCE_BRANCH = "refs/heads/main"
FETCHED_BRANCH = "refs/remotes/origin/main"
GIT_VARIABLE_PREFIX = "GIT_"
GIT_TIMEOUT_SECONDS = 120
MAX_DIAGNOSTIC_CHARACTERS = 512


def build_environment() -> dict:
    """Return the environment without any Git variable of the caller.

    `GIT_DIR` could name another repository and `GIT_CONFIG_*` could redirect
    the source URL. Git must also fail instead of prompting for a login.
    """
    environment = {key: value for key, value in os.environ.items()
                   if not key.upper().startswith(GIT_VARIABLE_PREFIX)}
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    return environment


def run_git(repository: Path, *arguments: str) -> subprocess.CompletedProcess:
    """Run one Git command in the scratch repository."""
    return subprocess.run(["git", *arguments], cwd=repository, env=build_environment(),
                          capture_output=True, timeout=GIT_TIMEOUT_SECONDS, check=False)


def describe_failure(result: subprocess.CompletedProcess) -> str:
    """Return the bounded printable error text of one Git command."""
    text = " ".join(result.stderr.decode("utf-8", "replace").split())
    printable = "".join(character for character in text if character.isprintable())
    return printable[:MAX_DIAGNOSTIC_CHARACTERS]


def fetch_source(repository: Path, url: str) -> str:
    """Fetch the source branch without file contents and return any problem.

    Git loads the few pinned files on demand. The check does not download the
    contents of the whole history.
    """
    commands = (
        ("init", "-q", "--bare"),
        ("remote", "add", "origin", url),
        ("fetch", "-q", "--no-tags", "--filter=blob:none", "origin",
         f"+{SOURCE_BRANCH}:{FETCHED_BRANCH}"),
    )
    for command in commands:
        result = run_git(repository, *command)
        if result.returncode != 0:
            return (f"the fetch of {SOURCE_REPOSITORY} failed ({describe_failure(result)}). "
                    "Check the network and run the check again")
    return ""


def compare_source(repository: Path, commit: str, pinned: dict) -> list:
    """Return one problem per pinned file that the source commit does not hold."""
    ancestor = run_git(repository, "merge-base", "--is-ancestor", commit, FETCHED_BRANCH)
    if ancestor.returncode != 0:
        return [f"commit {commit} is not part of main in {SOURCE_REPOSITORY}. "
                "Pin a commit that main holds"]
    problems = []
    for name, digest in sorted(pinned.items()):
        path = (EXTENSION_DIRECTORY / name).as_posix()
        blob = run_git(repository, "cat-file", "blob", f"{commit}:{path}")
        if blob.returncode != 0:
            problems.append(f"Git could not read {path} at commit {commit} "
                            f"({describe_failure(blob)}). Pin a commit that holds the file")
        elif hashlib.sha256(blob.stdout).hexdigest() != digest:
            problems.append(f"{path} at commit {commit} has another SHA-256 digest than the "
                            "manifest. Copy the file and its digest from that commit")
    return problems


def find_source_problems(root: Path, url: str) -> list:
    """Return every mismatch between the pin below `root` and the source at `url`."""
    directory = root / EXTENSION_DIRECTORY
    manifest, problems = load_manifest(directory)
    if problems:
        return problems
    pinned, problems = validate_manifest(manifest, directory / MANIFEST_NAME)
    if problems:
        return problems
    # validate_manifest has already required a full commit ID in this document.
    commit = manifest["source"]["commit"]
    with tempfile.TemporaryDirectory(prefix="pi-extension-source-") as scratch:
        repository = Path(scratch)
        try:
            problem = fetch_source(repository, url)
            return [problem] if problem else compare_source(repository, commit, pinned)
        except (OSError, subprocess.SubprocessError) as error:
            return [f"Git could not read {SOURCE_REPOSITORY} ({error}). "
                    "Check that Git runs, then run the check again"]


def parse_arguments(argv: list) -> argparse.Namespace:
    """Parse the optional repository root argument."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent),
                        help="repository root that holds integrations/pi/")
    return parser.parse_args(argv)


def main(argv: list) -> int:
    """Print each source problem and return the exit code."""
    arguments = parse_arguments(argv)
    problems = find_source_problems(Path(arguments.root), SOURCE_URL)
    for problem in problems:
        print(f"pi extension source: {problem}")
    if problems:
        return 1
    print("the pinned commit holds every pinned pi extension file")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
