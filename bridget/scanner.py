"""Walks a folder of PDFs and classifies each one.

`metadata_extractor` and `lookup` are injected (default to the real
implementations) so tests can run the whole pipeline against fake data
with zero filesystem PDF parsing or network calls.
"""
from __future__ import annotations

from pathlib import Path

from .classify import ClassificationResult, classify_book
from .lookup import MetadataSource
from .pdf_metadata import extract_metadata


def scan_folder(
    folder,
    country: str,
    catalog: list[dict],
    lookup: MetadataSource | None = None,
    metadata_extractor=extract_metadata,
    current_year: int | None = None,
) -> list[ClassificationResult]:
    results = []
    for pdf_path in sorted(Path(folder).rglob("*.pdf")):
        metadata = metadata_extractor(pdf_path)

        lookup_result = None
        if lookup is not None and metadata.extracted_isbns:
            for isbn in metadata.extracted_isbns:
                try:
                    lookup_result = lookup.lookup_isbn(isbn)
                except Exception:  # noqa: BLE001 - a lookup failure shouldn't kill the scan
                    lookup_result = None
                if lookup_result:
                    break

        results.append(classify_book(metadata, lookup_result, country, catalog, current_year))
    return results
