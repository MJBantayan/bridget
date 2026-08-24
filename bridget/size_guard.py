"""Checks file sizes against GitHub's limits *before* anything gets pushed.

GitHub hard-blocks any single file over 100MB (the push is rejected) and
warns starting at 50MB. The painful failure mode this module exists to
prevent: a slow upload of a large batch of files that gets to 99% before
failing on one oversized file near the end. Catching this at `git commit`
time (via the `check-size --staged` command + the bundled pre-commit hook)
means the failure happens in under a second, before any network transfer
starts, instead of after a long upload.

This is deliberately just size checking -- no LFS integration, no attempt to
guess whether a file *should* be tracked. It answers one question: will
GitHub accept this file as a plain blob?
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

GITHUB_HARD_LIMIT_BYTES = 100 * 1024 * 1024  # GitHub refuses the push outright
GITHUB_SOFT_LIMIT_BYTES = 50 * 1024 * 1024  # GitHub warns but still allows it


class SizeStatus(str, Enum):
    OK = "ok"
    WARN = "warn"  # over the soft limit, under the hard limit -- allowed, but risky
    BLOCKED = "blocked"  # over the hard limit -- GitHub will reject this


@dataclass
class SizeCheckResult:
    path: str
    size_bytes: int
    status: SizeStatus
    reason: str


def _classify(path: Path, size_bytes: int, hard_limit: int, soft_limit: int) -> SizeCheckResult:
    if size_bytes > hard_limit:
        return SizeCheckResult(
            path=str(path),
            size_bytes=size_bytes,
            status=SizeStatus.BLOCKED,
            reason=f"{size_bytes:,} bytes exceeds GitHub's {hard_limit:,}-byte hard limit",
        )
    if size_bytes > soft_limit:
        return SizeCheckResult(
            path=str(path),
            size_bytes=size_bytes,
            status=SizeStatus.WARN,
            reason=f"{size_bytes:,} bytes exceeds GitHub's {soft_limit:,}-byte soft limit (still allowed)",
        )
    return SizeCheckResult(path=str(path), size_bytes=size_bytes, status=SizeStatus.OK, reason="within limits")


def check_file_size(
    path,
    hard_limit: int = GITHUB_HARD_LIMIT_BYTES,
    soft_limit: int = GITHUB_SOFT_LIMIT_BYTES,
) -> SizeCheckResult:
    """Checks a single file. Missing files are reported as BLOCKED with a
    clear reason rather than raising, so callers can loop over a list of
    paths (e.g. from `git diff --cached`) without a filesystem-existence
    dance first.
    """
    p = Path(path)
    if not p.is_file():
        return SizeCheckResult(path=str(p), size_bytes=0, status=SizeStatus.BLOCKED, reason="file not found")
    return _classify(p, p.stat().st_size, hard_limit, soft_limit)


def check_folder(
    folder,
    hard_limit: int = GITHUB_HARD_LIMIT_BYTES,
    soft_limit: int = GITHUB_SOFT_LIMIT_BYTES,
) -> list[SizeCheckResult]:
    """Recursively checks every file under `folder`. Results are sorted
    largest-first so the files most likely to cause trouble show up at the
    top of the output.
    """
    root = Path(folder)
    results = [check_file_size(p, hard_limit, soft_limit) for p in sorted(root.rglob("*")) if p.is_file()]
    return sorted(results, key=lambda r: r.size_bytes, reverse=True)


def check_git_staged(
    hard_limit: int = GITHUB_HARD_LIMIT_BYTES,
    soft_limit: int = GITHUB_SOFT_LIMIT_BYTES,
    cwd=None,
) -> list[SizeCheckResult]:
    """Checks only the files currently staged for commit (added, copied, or
    modified -- deletions are excluded since there's nothing to size-check).
    This is what the pre-commit hook calls, so the check runs on exactly
    what's about to be committed, not the whole repo.
    """
    proc = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    )
    staged_paths = [line for line in proc.stdout.splitlines() if line.strip()]
    base = Path(cwd) if cwd else Path.cwd()
    results = [check_file_size(base / p, hard_limit, soft_limit) for p in staged_paths]
    return sorted(results, key=lambda r: r.size_bytes, reverse=True)


def _main(argv: list[str] | None = None) -> int:
    """Standalone entry point (`python -m bridget.size_guard --staged`) used
    by the pre-commit hook. This module has zero third-party dependencies
    (stdlib only), unlike `bridget.cli`, which pulls in pypdf/requests via
    the scan/sort commands -- so the hook works even without the project's
    full venv activated.
    """
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m bridget.size_guard",
        description="Check file sizes against GitHub's limits.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--folder", help="Recursively check every file under this folder")
    group.add_argument("--staged", action="store_true", help="Check only files staged for commit")
    parser.add_argument("--hard-limit-mb", type=float, default=GITHUB_HARD_LIMIT_BYTES / (1024 * 1024))
    parser.add_argument("--soft-limit-mb", type=float, default=GITHUB_SOFT_LIMIT_BYTES / (1024 * 1024))
    args = parser.parse_args(argv)

    hard_limit = int(args.hard_limit_mb * 1024 * 1024)
    soft_limit = int(args.soft_limit_mb * 1024 * 1024)
    results = check_git_staged(hard_limit, soft_limit) if args.staged else check_folder(args.folder, hard_limit, soft_limit)

    blocked = [r for r in results if r.status == SizeStatus.BLOCKED]
    warned = [r for r in results if r.status == SizeStatus.WARN]
    for r in results:
        if r.status != SizeStatus.OK:
            marker = "BLOCKED" if r.status == SizeStatus.BLOCKED else "WARN"
            print(f"[{marker}] {r.path} -- {r.reason}")
    print(f"\nChecked {len(results)} file(s): {len(blocked)} blocked, {len(warned)} warned, "
          f"{len(results) - len(blocked) - len(warned)} ok.")
    if blocked:
        print("\nCommit blocked -- remove or Git-LFS-track the file(s) above, then commit again.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
