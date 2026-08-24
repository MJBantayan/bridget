"""A small bundled catalog of well-known, pre-vetted public-domain works
(sourced from Project Gutenberg) for high-confidence matching by title and
author. This is intentionally a starter set, not exhaustive -- extending
it (or pointing at a larger catalog file) is the easiest way to make the
tool recognize more public-domain works with certainty.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parent / "data" / "known_public_domain.json"


def load_catalog(path: str | Path = DEFAULT_CATALOG_PATH) -> list[dict]:
    return json.loads(Path(path).read_text())


def _normalize(text: str | None) -> str:
    return re.sub(r"[^a-z0-9 ]", "", (text or "").lower()).strip()


def matches_known_public_domain(title: str | None, author: str | None, catalog: list[dict]) -> dict | None:
    """Match by exact normalized title, then a loose author check (last-name
    substring, or skipped entirely if we have no author to compare).
    """
    norm_title = _normalize(title)
    if not norm_title:
        return None

    norm_author = _normalize(author)
    for entry in catalog:
        if _normalize(entry["title"]) != norm_title:
            continue
        entry_author = _normalize(entry["author"])
        if not norm_author or norm_author in entry_author or entry_author in norm_author:
            return entry
    return None
