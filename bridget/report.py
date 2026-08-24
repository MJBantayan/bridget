"""Writes the two outputs of a scan: the full JSON report (every book,
every verdict, every reason) and a .bib bibliography containing only the
entries verdicted PUBLIC_DOMAIN -- the only ones safe to commit alongside
the tool's own code, since a .bib entry is just metadata, not the book
itself.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

from .classify import ClassificationResult, Verdict


def write_json_report(results: list[ClassificationResult], path) -> None:
    payload = [asdict(r) for r in results]
    Path(path).write_text(json.dumps(payload, indent=2, default=str))


def _bib_key(result: ClassificationResult, index: int) -> str:
    last_name = "unknown"
    if result.author:
        last_name = re.sub(r"[^a-zA-Z]", "", result.author.split(",")[0].split()[-1]) or "unknown"
    year = str(result.publish_year) if result.publish_year else "nd"
    return f"{last_name}{year}_{index}"


def write_bib(results: list[ClassificationResult], path) -> int:
    entries = [r for r in results if r.verdict == Verdict.PUBLIC_DOMAIN]
    lines = []
    for i, r in enumerate(entries, start=1):
        lines.append(f"@book{{{_bib_key(r, i)},")
        if r.title:
            lines.append(f"  title = {{{r.title}}},")
        if r.author:
            lines.append(f"  author = {{{r.author}}},")
        if r.publish_year:
            lines.append(f"  year = {{{r.publish_year}}},")
        if r.isbn:
            lines.append(f"  isbn = {{{r.isbn}}},")
        lines.append(f"  note = {{Public domain -- {r.evidence}}},")
        lines.append("}")
        lines.append("")
    Path(path).write_text("\n".join(lines))
    return len(entries)
