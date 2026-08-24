from bridget.lookup import FixtureLookup
from bridget.pdf_metadata import BookMetadata
from bridget.scanner import scan_folder

CATALOG = [
    {"title": "Pride and Prejudice", "author": "Jane Austen", "first_publish_year": 1813, "source": "Project Gutenberg"},
]


def _fake_extractor(path):
    name = str(path).split("/")[-1]
    if name == "classic.pdf":
        return BookMetadata(file_path=str(path), pdf_title="Pride and Prejudice", pdf_author="Jane Austen")
    if name == "modern.pdf":
        return BookMetadata(file_path=str(path), pdf_title="New Release 2024", pdf_author="Someone New", extracted_isbns=["9780306406157"])
    return BookMetadata(file_path=str(path), error="unreadable")


def test_scan_folder_classifies_every_pdf(tmp_path):
    (tmp_path / "classic.pdf").write_bytes(b"")
    (tmp_path / "modern.pdf").write_bytes(b"")
    (tmp_path / "broken.pdf").write_bytes(b"")
    (tmp_path / "not_a_pdf.txt").write_bytes(b"")  # must be ignored entirely

    lookup = FixtureLookup({"9780306406157": {"title": "New Release 2024", "authors": ["Someone New"], "publish_year": 2024}})

    results = scan_folder(tmp_path, "US", CATALOG, lookup=lookup, metadata_extractor=_fake_extractor)

    assert len(results) == 3  # the .txt file must not appear
    by_name = {r.file_path.split("/")[-1]: r for r in results}
    assert by_name["classic.pdf"].verdict.value == "public_domain"
    assert by_name["modern.pdf"].verdict.value == "needs_review"
    assert by_name["broken.pdf"].verdict.value == "needs_review"
    assert "unreadable" in by_name["broken.pdf"].evidence
