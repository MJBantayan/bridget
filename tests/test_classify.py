from bridget.classify import Verdict, classify_book
from bridget.pdf_metadata import BookMetadata

CATALOG = [
    {"title": "Pride and Prejudice", "author": "Jane Austen", "first_publish_year": 1813, "source": "Project Gutenberg"},
]


def _metadata(**overrides):
    defaults = {
        "file_path": "book.pdf",
        "pdf_title": None,
        "pdf_author": None,
        "extracted_isbns": [],
        "page_count": 1,
        "scanned_text": "",
        "error": None,
    }
    defaults.update(overrides)
    return BookMetadata(**defaults)


def test_catalog_match_is_public_domain_high_confidence():
    metadata = _metadata(pdf_title="Pride and Prejudice", pdf_author="Jane Austen")
    result = classify_book(metadata, lookup_result=None, country="US", catalog=CATALOG)
    assert result.verdict == Verdict.PUBLIC_DOMAIN
    assert result.confidence == "high"
    assert "catalog" in result.evidence


def test_us_age_rule_is_public_domain_when_no_catalog_match():
    metadata = _metadata(pdf_title="Some Old Book", pdf_author="Some Old Author")
    lookup_result = {"title": "Some Old Book", "authors": ["Some Old Author"], "publish_year": 1900}
    result = classify_book(metadata, lookup_result, country="US", catalog=CATALOG, current_year=2026)
    assert result.verdict == Verdict.PUBLIC_DOMAIN
    assert result.confidence == "high"


def test_defaults_to_needs_review_with_no_evidence():
    metadata = _metadata(pdf_title="Modern Textbook 3rd Edition", pdf_author="A. Fictional Author")
    result = classify_book(metadata, lookup_result=None, country="US", catalog=CATALOG, current_year=2026)
    assert result.verdict == Verdict.NEEDS_REVIEW
    assert result.confidence == "low"


def test_needs_review_for_unsupported_country_even_if_old():
    metadata = _metadata(pdf_title="Some Old Book", pdf_author="Some Old Author")
    lookup_result = {"title": "Some Old Book", "authors": ["Some Old Author"], "publish_year": 1900}
    result = classify_book(metadata, lookup_result, country="DE", catalog=CATALOG, current_year=2026)
    assert result.verdict == Verdict.NEEDS_REVIEW


def test_pdf_read_error_is_needs_review():
    metadata = _metadata(error="EOF marker not found")
    result = classify_book(metadata, lookup_result=None, country="US", catalog=CATALOG)
    assert result.verdict == Verdict.NEEDS_REVIEW
    assert result.confidence == "low"
    assert "could not read PDF" in result.evidence
