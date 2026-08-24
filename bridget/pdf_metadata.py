"""Extract whatever metadata is available from a PDF: embedded title/author
fields and any ISBNs found in the first few pages of scanned text.

Never raises on a bad file -- a corrupt or non-PDF file just comes back
with `error` set, so a batch scan of hundreds of files can't be taken down
by one bad one.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from pypdf import PdfReader

from .isbn import find_isbns


@dataclass
class BookMetadata:
    file_path: str
    pdf_title: str | None = None
    pdf_author: str | None = None
    extracted_isbns: list[str] = field(default_factory=list)
    page_count: int = 0
    scanned_text: str = ""
    error: str | None = None


def extract_metadata(path, max_pages_to_scan: int = 5) -> BookMetadata:
    path = str(path)
    try:
        reader = PdfReader(path)
        info = reader.metadata
        pdf_title = getattr(info, "title", None) if info else None
        pdf_author = getattr(info, "author", None) if info else None
        page_count = len(reader.pages)

        text_chunks = []
        for i in range(min(max_pages_to_scan, page_count)):
            try:
                text_chunks.append(reader.pages[i].extract_text() or "")
            except Exception:  # noqa: BLE001, S112 - a single bad page shouldn't kill the scan
                continue
        scanned_text = "\n".join(text_chunks)

        return BookMetadata(
            file_path=path,
            pdf_title=pdf_title,
            pdf_author=pdf_author,
            extracted_isbns=find_isbns(scanned_text),
            page_count=page_count,
            scanned_text=scanned_text[:2000],
        )
    except Exception as exc:  # noqa: BLE001 - deliberately broad: any bad PDF must not crash a batch scan
        return BookMetadata(file_path=path, error=str(exc))
