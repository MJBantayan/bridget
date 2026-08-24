"""Turns extracted metadata into a verdict.

The one rule that matters: default to NEEDS_REVIEW. A book only earns
PUBLIC_DOMAIN when there's strong, checkable evidence -- a match against
the known public-domain catalog, or the US age rule with a real
publication year. Everything else -- no ISBN, no lookup match, an
unsupported jurisdiction, a corrupt file -- falls back to NEEDS_REVIEW.
This tool is a safety net for what NOT to publish, not a permission slip.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .pdf_metadata import BookMetadata
from .public_domain_db import matches_known_public_domain
from .rules import public_domain_by_age


class Verdict(str, Enum):
    PUBLIC_DOMAIN = "public_domain"
    NEEDS_REVIEW = "needs_review"


@dataclass
class ClassificationResult:
    file_path: str
    title: str | None
    author: str | None
    isbn: str | None
    publish_year: int | None
    country: str
    verdict: Verdict
    confidence: str  # "high" or "low"
    evidence: str


def classify_book(
    metadata: BookMetadata,
    lookup_result: dict | None,
    country: str,
    catalog: list[dict],
    current_year: int | None = None,
) -> ClassificationResult:
    if metadata.error:
        return ClassificationResult(
            file_path=metadata.file_path,
            title=None,
            author=None,
            isbn=None,
            publish_year=None,
            country=country,
            verdict=Verdict.NEEDS_REVIEW,
            confidence="low",
            evidence=f"could not read PDF: {metadata.error}",
        )

    lookup_result = lookup_result or {}
    title = lookup_result.get("title") or metadata.pdf_title
    authors = lookup_result.get("authors")
    author = ", ".join(authors) if authors else metadata.pdf_author
    publish_year = lookup_result.get("publish_year")
    isbn = metadata.extracted_isbns[0] if metadata.extracted_isbns else None

    catalog_match = matches_known_public_domain(title, author, catalog) if title else None
    if catalog_match:
        return ClassificationResult(
            file_path=metadata.file_path,
            title=title,
            author=author,
            isbn=isbn,
            publish_year=publish_year or catalog_match.get("first_publish_year"),
            country=country,
            verdict=Verdict.PUBLIC_DOMAIN,
            confidence="high",
            evidence=f"matched known public-domain catalog entry (source: {catalog_match.get('source', 'unknown')})",
        )

    age_ok, age_reason = public_domain_by_age(country, publish_year, current_year)
    if age_ok:
        return ClassificationResult(
            file_path=metadata.file_path,
            title=title,
            author=author,
            isbn=isbn,
            publish_year=publish_year,
            country=country,
            verdict=Verdict.PUBLIC_DOMAIN,
            confidence="high",
            evidence=age_reason,
        )

    reasons = []
    if not isbn:
        reasons.append("no ISBN detected in scanned pages")
    if not lookup_result:
        reasons.append("no metadata lookup match")
    reasons.append(age_reason)

    return ClassificationResult(
        file_path=metadata.file_path,
        title=title,
        author=author,
        isbn=isbn,
        publish_year=publish_year,
        country=country,
        verdict=Verdict.NEEDS_REVIEW,
        confidence="low",
        evidence="; ".join(reasons),
    )
