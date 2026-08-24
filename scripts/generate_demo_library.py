"""Generates a small synthetic PDF library so anyone cloning this repo can
try bridget immediately, with no real (and no copyrighted) files
needed. Requires fpdf2 (dev dependency only).

    python scripts/generate_demo_library.py
    python -m bridget.cli scan --folder demo_library --country US --no-lookup
"""
from __future__ import annotations

from pathlib import Path

from fpdf import FPDF
from fpdf.enums import XPos, YPos


def make_pdf(path: Path, title: str, author: str, body_lines: list[str]) -> None:
    pdf = FPDF()
    pdf.set_title(title)
    pdf.set_author(author)
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    # new_x/new_y reset the cursor to the left margin on the next line --
    # without them, multi_cell's available width shrinks with each call and
    # eventually raises "not enough horizontal space".
    pdf.multi_cell(0, 8, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.multi_cell(0, 8, f"by {author}", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    for line in body_lines:
        pdf.multi_cell(0, 8, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.output(str(path))


def main() -> None:
    out = Path("demo_library")
    out.mkdir(exist_ok=True)

    # Case 1: a well-known public-domain classic -- should match the bundled
    # catalog and come back PUBLIC_DOMAIN with high confidence.
    make_pdf(
        out / "pride_and_prejudice.pdf",
        "Pride and Prejudice",
        "Jane Austen",
        ["Chapter 1", "It is a truth universally acknowledged..."],
    )

    # Case 2: a plausible modern textbook -- not in any catalog, no ISBN
    # lookup available offline, recent enough that the age rule doesn't
    # apply either. Should default to NEEDS_REVIEW.
    make_pdf(
        out / "modern_python_textbook.pdf",
        "Modern Python for Data Engineers, 3rd Edition",
        "A. Fictional Author",
        ["Chapter 1: Introduction", "Published 2023"],
    )

    # Case 3: a corrupt / non-PDF file -- proves the scanner degrades
    # gracefully instead of crashing the whole batch.
    (out / "corrupted.pdf").write_text("this is not actually a pdf")

    print(f"Demo library created at {out}/ (3 files)")


if __name__ == "__main__":
    main()
