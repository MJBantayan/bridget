"""Look up book metadata by ISBN.

Two implementations sharing one interface, same pattern as an execution
source in a workflow monitor: a real one that calls a live API, and a
fixture-backed one for tests and offline use -- so nothing in this
codebase needs a network connection to be provably correct.
"""
from __future__ import annotations

import re
from typing import Protocol

import requests


class MetadataSource(Protocol):
    def lookup_isbn(self, isbn: str) -> dict | None: ...


def _parse_year(publish_date: str | None) -> int | None:
    if not publish_date:
        return None
    match = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", publish_date)
    return int(match.group(1)) if match else None


class OpenLibraryLookup:
    """Queries the free, keyless Open Library Books API."""

    BASE_URL = "https://openlibrary.org/api/books"

    def __init__(self, timeout: float = 10.0):
        self.timeout = timeout

    def lookup_isbn(self, isbn: str) -> dict | None:
        resp = requests.get(
            self.BASE_URL,
            params={"bibkeys": f"ISBN:{isbn}", "format": "json", "jscmd": "data"},
            timeout=self.timeout,
        )
        resp.raise_for_status()
        entry = resp.json().get(f"ISBN:{isbn}")
        if not entry:
            return None
        authors = [a.get("name") for a in entry.get("authors", []) if a.get("name")]
        return {
            "title": entry.get("title"),
            "authors": authors,
            "publish_year": _parse_year(entry.get("publish_date")),
        }


class FixtureLookup:
    """A static ISBN -> metadata dict, for tests and offline demos."""

    def __init__(self, catalog: dict[str, dict]):
        self.catalog = catalog

    def lookup_isbn(self, isbn: str) -> dict | None:
        return self.catalog.get(isbn)
