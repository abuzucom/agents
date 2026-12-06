#!/usr/bin/env python3
"""Install one verified staged gate set without exposing ordinary work."""
import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import check_gate_adoption as adoption
    import trusted_git
except ImportError:
    from scripts import check_gate_adoption as adoption
    from scripts import trusted_git

STAGING_DIRECTORY = ".gate-staging"
EXTRA_CLIENT_CONFIGS = (".codex/config.toml",)
CHECK_TIMEOUT_SECONDS = 30
LOCAL_PATH_CHECKER = "scripts/check_local_paths.py"
LOCAL_PATH_SCAN_TIMEOUT_SECONDS = 600
# Paths per checker process, so argument lists stay far below OS limits.
LOCAL_PATH_BATCH_SIZE = 500


def _is_under(path: Path, parent: Path) -> bool:
    """Return whether a resolved path remains below its expected parent."""
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def _candidate(root: Path, value: str) -> Path:
    """Return a verified candidate directory below the fixed staging root."""
    staging = (root / STAGING_DIRECTORY).resolve(strict=True)
    candidate = Path(value).resolve(strict=True)
    if not candidate.is_dir() or not _is_under(candidate, staging):
        raise ValueError("candidate must be a directory below .gate-staging")
    return candidate


def _candidate_paths(candidate: Path) -> list[str]:
    """Return the complete static file set required for one transaction."""
    manifest_path = candidate / adoption.SHARED_MANIFEST
    document = json.loads(manifest_path.read_text(encoding="utf-8"))
    shared = document.get("shared")
    if not isinstance(shared, dict):
        raise ValueError("candidate shared-files.json is invalid")
    paths = set(shared)
    paths.update(adoption.CLIENT_HOOKS)
    paths.update(adoption.REQUIRED_CHECKERS)
    paths.update(adoption.REQUIRED_POLICY)
    paths.update(adoption.CONFIG_PATHS)
    paths.update(relative for relative, _event, _matcher in adoption.TRANSACTION_CONFIGS.values())
    paths.update(EXTRA_CLIENT_CONFIGS)
    # check_gate_adoption.py requires every skill copy, so the install set
    # carries the same list or the installed tree fails validation.
    paths.update(adoption.required_skill_files())
    return sorted(paths)


def _adoption_check_code(root: Path, tree: Path) -> int:
    """Return the exit code of the root's adoption checker over one tree."""
    checker = root / "scripts" / "check_gate_adoption.py"
    result = subprocess.run(
        [sys.executable, "-E", "-s", str(checker), "--root", str(tree)],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=CHECK_TIMEOUT_SECONDS,
        check=False,
    )
    return result.returncode


def _validate_candidate(root: Path, candidate: Path) -> None:
    """Reject an incomplete candidate before any target file changes."""
    returncode = _adoption_check_code(root, candidate)
    if returncode:
        raise ValueError("candidate fails check_gate_adoption.py")


def _tracked_files(root: Path) -> list[str]:
    """Return tracked paths from one bounded `git ls-files -z` call."""
    result = trusted_git.run_git(
        root, ["ls-files", "-z"], timeout=CHECK_TIMEOUT_SECONDS)
    if result.returncode:
        raise ValueError("cannot list tracked files for the local-path scan")
    return [name for name in result.stdout.split("\0") if name]


def _validate_local_paths(root: Path) -> None:
    """Refuse the transaction while any local-path finding is unresolved.

    The installed checker reads the installed allowlist, so this runs after
    the candidate files land and before the transaction returns. A failure
    restores every prior target.
    """
    files = _tracked_files(root)
    checker = root / LOCAL_PATH_CHECKER
    for start in range(0, len(files), LOCAL_PATH_BATCH_SIZE):
        batch = files[start:start + LOCAL_PATH_BATCH_SIZE]
        result = subprocess.run(
            [sys.executable, "-I", str(checker), "--", *batch],
            cwd=root, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=LOCAL_PATH_SCAN_TIMEOUT_SECONDS,
            check=False,
        )
        if result.returncode:
            raise ValueError(
                "unresolved local-path findings or a missing allowlist. "
                "Recovery: run 'python -I scripts/check_local_paths.py "
                "--report' over the tracked files, approve each proposed "
                "allowlist entry or replace the name, then retry.")


def _validate_installed(root: Path) -> None:
    """Verify the installed gate set, then the local-path gate."""
    returncode = _adoption_check_code(root, root)
    if returncode:
        raise ValueError(
            "installed gate set fails check_gate_adoption.py. Recovery: the "
            "transaction restores every prior target. Run 'python "
            "scripts/check_gate_adoption.py' to list the missing artifacts.")
    _validate_local_paths(root)


def _target_path(root: Path, relative: str) -> Path:
    """Return a non-symlink target path below the repository root."""
    root = root.resolve(strict=True)
    path = root / relative
    if not _is_under(path.parent.resolve(strict=False), root):
        raise ValueError(f"target escapes repository: {relative}")
    if path.is_symlink():
        raise ValueError(f"target is a symlink: {relative}")
    return path


def _replace_file(source: Path, target: Path) -> None:
    """Replace one target through a same-directory temporary file."""
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"candidate artifact is not a regular file: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".gate-adoption-", dir=target.parent)
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        shutil.copyfile(source, temporary)
        shutil.copystat(source, temporary)
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()


def _ordered_paths(paths: list[str]) -> list[str]:
    """Copy hook registrations last so one run completes the transaction."""
    transaction_paths = {relative for relative, _event, _matcher in adoption.TRANSACTION_CONFIGS.values()}
    ordinary = sorted(path for path in paths if path not in transaction_paths)
    registrations = sorted(path for path in paths if path in transaction_paths)
    return ordinary + registrations


def _backup_path(backup: Path, relative: str) -> Path:
    """Return one backup path below the transaction-owned directory."""
    path = backup / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _restore_paths(
    root: Path,
    backup: Path,
    replaced: list[tuple[str, bool]],
    created_directories: list[Path],
) -> None:
    """Restore all replaced targets in reverse order after transaction failure."""
    for relative, existed in reversed(replaced):
        target = _target_path(root, relative)
        if existed:
            _replace_file(_backup_path(backup, relative), target)
        elif target.exists():
            target.unlink()
    # One parent can gain children from several targets. Removing the
    # deepest directories first empties each parent before its own turn.
    for directory in sorted(created_directories, key=lambda path: len(path.parts), reverse=True):
        directory.rmdir()


def _create_target_parents(root: Path, target: Path) -> list[Path]:
    """Create missing target parents and return only transaction-owned paths."""
    created = []
    current = target.parent
    while current != root and not current.exists():
        created.append(current)
        current = current.parent
    target.parent.mkdir(parents=True, exist_ok=True)
    return created


def _matches_target(source: Path, target: Path) -> bool:
    """Return whether a regular target already holds the candidate bytes and mode."""
    if source.is_symlink() or not source.is_file() or not target.is_file():
        return False
    source_status = source.stat()
    target_status = target.stat()
    if stat.S_IMODE(source_status.st_mode) != stat.S_IMODE(target_status.st_mode):
        return False
    if source_status.st_size != target_status.st_size:
        return False
    return source.read_bytes() == target.read_bytes()


def _install_each(
    root: Path,
    candidate: Path,
    paths: list[str],
    backup: Path,
    changes: tuple[list, list],
) -> None:
    """Replace each changed target and record every change for rollback.

    A target that already matches its candidate stays untouched. Rewriting
    it would change nothing and costs file writes on every adoption.
    """
    replaced, created_directories = changes
    for relative in paths:
        target = _target_path(root, relative)
        if _matches_target(candidate / relative, target):
            continue
        created_directories.extend(_create_target_parents(root, target))
        existed = target.exists()
        if existed:
            _replace_file(target, _backup_path(backup, relative))
        _replace_file(candidate / relative, target)
        replaced.append((relative, existed))


def _roll_back(
    root: Path, backup: Path, changes: tuple[list, list], error: Exception,
) -> None:
    """Restore every recorded change and report a rollback that fails."""
    replaced, created_directories = changes
    try:
        _restore_paths(root, backup, replaced, created_directories)
    except (OSError, ValueError, subprocess.TimeoutExpired) as restore_error:
        raise OSError(f"{error}; rollback failed: {restore_error}") from restore_error


def _install_paths(
    root: Path, candidate: Path, paths: list[str], validate=None,
) -> None:
    """Install paths and restore every changed target if any replacement fails."""
    root = root.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix=".gate-adoption-", dir=root) as temporary:
        backup = Path(temporary)
        changes = ([], [])
        try:
            _install_each(root, candidate, paths, backup, changes)
            if validate is not None:
                validate()
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            _roll_back(root, backup, changes, error)
            raise


def main(argv: list[str]) -> int:
    """Install a complete staged candidate and verify the resulting target."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--candidate", required=True)
    options = parser.parse_args(argv)
    root = Path.cwd().resolve(strict=True)
    try:
        candidate = _candidate(root, options.candidate)
        _validate_candidate(root, candidate)
        paths = _ordered_paths(_candidate_paths(candidate))
        _install_paths(root, candidate, paths, lambda: _validate_installed(root))
    except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as error:
        print(f"gate adoption transaction failed: {error}", file=sys.stderr)
        return 1
    print("gate adoption transaction completed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
