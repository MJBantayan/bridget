"""CLI entry point: `python -m bridget.cli <scan|sort> ...`"""
from __future__ import annotations

import argparse
from pathlib import Path

from .lookup import OpenLibraryLookup
from .mover import apply_moves, plan_moves
from .public_domain_db import load_catalog
from .report import write_bib, write_json_report
from .scanner import scan_folder
from .size_guard import (
    GITHUB_HARD_LIMIT_BYTES,
    GITHUB_SOFT_LIMIT_BYTES,
    SizeStatus,
    check_folder,
    check_git_staged,
)


def cmd_scan(args: argparse.Namespace) -> None:
    catalog = load_catalog()
    lookup = None if args.no_lookup else OpenLibraryLookup()
    results = scan_folder(args.folder, args.country, catalog, lookup=lookup)

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    bib_path = out_dir / "public_domain.bib"

    write_json_report(results, report_path)
    n_bib = write_bib(results, bib_path)
    n_public_domain = sum(1 for r in results if r.verdict.value == "public_domain")

    print(f"Scanned {len(results)} PDF(s): {n_public_domain} public_domain, {len(results) - n_public_domain} needs_review.")
    print(f"Report:       {report_path}")
    print(f"Bibliography: {bib_path} ({n_bib} entries)")


def cmd_sort(args: argparse.Namespace) -> None:
    plan = plan_moves(args.report, args.public_domain_dir, args.needs_review_dir)
    results = apply_moves(plan, dry_run=not args.apply)
    for src, dest, status in results:
        print(f"[{status}] {src} -> {dest}")
    if not args.apply:
        print("\nDry run only -- nothing was moved. Re-run with --apply to actually move files.")


def cmd_check_size(args: argparse.Namespace) -> int:
    hard_limit = int(args.hard_limit_mb * 1024 * 1024)
    soft_limit = int(args.soft_limit_mb * 1024 * 1024)

    if args.staged:
        results = check_git_staged(hard_limit=hard_limit, soft_limit=soft_limit)
        scope = "staged file(s)"
    else:
        results = check_folder(args.folder, hard_limit=hard_limit, soft_limit=soft_limit)
        scope = f"file(s) under {args.folder}"

    blocked = [r for r in results if r.status == SizeStatus.BLOCKED]
    warned = [r for r in results if r.status == SizeStatus.WARN]

    for r in results:
        if r.status == SizeStatus.OK:
            continue
        marker = "BLOCKED" if r.status == SizeStatus.BLOCKED else "WARN"
        print(f"[{marker}] {r.path} -- {r.reason}")

    print(f"\nChecked {len(results)} {scope}: {len(blocked)} blocked, {len(warned)} warned, "
          f"{len(results) - len(blocked) - len(warned)} ok.")

    if blocked:
        print("\nCommit/push would fail -- remove or Git-LFS-track the blocked file(s) above before committing.")
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bridget", description="Sort a PDF library by public-domain confidence.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="Scan a folder of PDFs, write a report + .bib bibliography")
    scan_parser.add_argument("--folder", required=True, help="Folder of PDFs to scan (recursive)")
    scan_parser.add_argument("--country", default="US", help="Jurisdiction for the age-based rule (only US is currently supported)")
    scan_parser.add_argument("--output-dir", default="bridget_output")
    scan_parser.add_argument("--no-lookup", action="store_true", help="Skip Open Library ISBN lookups (fully offline)")
    scan_parser.set_defaults(func=cmd_scan)

    sort_parser = subparsers.add_parser("sort", help="Move files according to a previously generated report")
    sort_parser.add_argument("--report", required=True, help="Path to a report.json from `scan`")
    sort_parser.add_argument("--public-domain-dir", default="public_domain")
    sort_parser.add_argument("--needs-review-dir", default="needs_review")
    sort_parser.add_argument("--apply", action="store_true", help="Actually move files (default is a dry run)")
    sort_parser.set_defaults(func=cmd_sort)

    check_size_parser = subparsers.add_parser(
        "check-size",
        help="Check file sizes against GitHub's limits before you commit/push",
    )
    target_group = check_size_parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument("--folder", help="Recursively check every file under this folder")
    target_group.add_argument(
        "--staged", action="store_true", help="Check only files staged for commit (`git diff --cached`)"
    )
    check_size_parser.add_argument(
        "--hard-limit-mb",
        type=float,
        default=GITHUB_HARD_LIMIT_BYTES / (1024 * 1024),
        help="Block files larger than this many MB (default: GitHub's 100MB hard limit)",
    )
    check_size_parser.add_argument(
        "--soft-limit-mb",
        type=float,
        default=GITHUB_SOFT_LIMIT_BYTES / (1024 * 1024),
        help="Warn (but don't block) files larger than this many MB (default: GitHub's 50MB soft limit)",
    )
    check_size_parser.set_defaults(func=cmd_check_size)

    args = parser.parse_args(argv)
    result = args.func(args)
    return result if isinstance(result, int) else 0


if __name__ == "__main__":
    raise SystemExit(main())
