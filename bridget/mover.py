"""Moves files according to a previously generated report.

Deliberately split into `plan_moves` (pure, no filesystem writes) and
`apply_moves` (does the actual moving, gated by `dry_run`) so a caller --
or a test -- can always see exactly what would happen before anything is
touched. `dry_run=True` is the default everywhere this is called from the
CLI.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .classify import Verdict


def plan_moves(report_path, public_domain_dir, needs_review_dir) -> list[tuple[Path, Path]]:
    entries = json.loads(Path(report_path).read_text())
    plan = []
    for entry in entries:
        src = Path(entry["file_path"])
        dest_dir = Path(public_domain_dir) if entry["verdict"] == Verdict.PUBLIC_DOMAIN.value else Path(needs_review_dir)
        plan.append((src, dest_dir / src.name))
    return plan


def apply_moves(plan: list[tuple[Path, Path]], dry_run: bool = True) -> list[tuple[Path, Path, str]]:
    results = []
    for src, dest in plan:
        if not src.exists():
            results.append((src, dest, "skipped: source file not found"))
            continue
        if dry_run:
            results.append((src, dest, "planned"))
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        results.append((src, dest, "moved"))
    return results
