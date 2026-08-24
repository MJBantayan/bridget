"""Find and validate ISBNs in scanned PDF text.

Deliberately conservative: candidates are only returned if they pass the
real ISBN-10/13 checksum, so a random 10-13 digit number in a page of text
(a phone number, a price, a page range) won't be mistaken for an ISBN.
"""
from __future__ import annotations

import re

_NEAR_LABEL_RE = re.compile(r"ISBN(?:-1[03])?\s*[:\-]?\s*([0-9Xx][0-9Xx\-\s]{8,16}[0-9Xx])", re.IGNORECASE)
_BARE_ISBN13_RE = re.compile(r"\b(97[89][\d\-\s]{9,14}\d)\b")


def _clean(candidate: str) -> str:
    return re.sub(r"[-\s]", "", candidate).upper()


def is_valid_isbn10(isbn: str) -> bool:
    if len(isbn) != 10:
        return False
    total = 0
    for i, ch in enumerate(isbn):
        if ch == "X" and i == 9:
            value = 10
        elif ch.isdigit():
            value = int(ch)
        else:
            return False
        total += (10 - i) * value
    return total % 11 == 0


def is_valid_isbn13(isbn: str) -> bool:
    if len(isbn) != 13 or not isbn.isdigit():
        return False
    total = sum((1 if i % 2 == 0 else 3) * int(d) for i, d in enumerate(isbn))
    return total % 10 == 0


def find_isbns(text: str) -> list[str]:
    """Return every checksum-valid ISBN found in `text`, deduplicated."""
    candidates: set[str] = set()
    for match in _NEAR_LABEL_RE.finditer(text or ""):
        candidates.add(_clean(match.group(1)))
    for match in _BARE_ISBN13_RE.finditer(text or ""):
        candidates.add(_clean(match.group(1)))

    valid = []
    for candidate in candidates:
        if len(candidate) == 13 and is_valid_isbn13(candidate) or len(candidate) == 10 and is_valid_isbn10(candidate):
            valid.append(candidate)
    return sorted(valid)
