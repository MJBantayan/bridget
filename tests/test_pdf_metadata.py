from fpdf import FPDF
from fpdf.enums import XPos, YPos

from bridget.pdf_metadata import extract_metadata


def _make_pdf(path, title, author, body_lines):
    pdf = FPDF()
    pdf.set_title(title)
    pdf.set_author(author)
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    for line in body_lines:
        # new_x/new_y reset the cursor to the left margin on the next line --
        # without them, multi_cell's available width shrinks with each call
        # and eventually raises "not enough horizontal space".
        pdf.multi_cell(0, 8, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.output(str(path))


def test_extract_metadata_reads_title_author_and_isbn(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    _make_pdf(pdf_path, "Test Book Title", "Test Author", ["ISBN: 978-0-306-40615-7", "Some body text."])

    metadata = extract_metadata(pdf_path)

    assert metadata.error is None
    assert metadata.pdf_title == "Test Book Title"
    assert metadata.pdf_author == "Test Author"
    assert metadata.extracted_isbns == ["9780306406157"]
    assert metadata.page_count == 1


def test_extract_metadata_handles_corrupt_file_gracefully(tmp_path):
    bad_path = tmp_path / "not_a_real.pdf"
    bad_path.write_text("this is definitely not a pdf")

    metadata = extract_metadata(bad_path)

    assert metadata.error is not None
    assert metadata.extracted_isbns == []
    assert metadata.page_count == 0
