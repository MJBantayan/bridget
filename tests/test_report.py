import json

from bridget.classify import ClassificationResult, Verdict
from bridget.report import write_bib, write_json_report


def _result(**overrides):
    defaults = {
        "file_path": "book.pdf",
        "title": "Pride and Prejudice",
        "author": "Jane Austen",
        "isbn": None,
        "publish_year": 1813,
        "country": "US",
        "verdict": Verdict.PUBLIC_DOMAIN,
        "confidence": "high",
        "evidence": "matched known public-domain catalog entry (source: Project Gutenberg)",
    }
    defaults.update(overrides)
    return ClassificationResult(**defaults)


def test_write_json_report_round_trips(tmp_path):
    results = [_result(), _result(file_path="other.pdf", verdict=Verdict.NEEDS_REVIEW, confidence="low", evidence="no evidence")]
    path = tmp_path / "report.json"
    write_json_report(results, path)

    loaded = json.loads(path.read_text())
    assert len(loaded) == 2
    assert loaded[0]["verdict"] == "public_domain"
    assert loaded[1]["verdict"] == "needs_review"


def test_write_bib_only_includes_public_domain_entries(tmp_path):
    results = [
        _result(),
        _result(file_path="modern.pdf", title="Modern Book", author="New Author", verdict=Verdict.NEEDS_REVIEW, confidence="low", evidence="no evidence"),
    ]
    path = tmp_path / "public_domain.bib"
    count = write_bib(results, path)

    assert count == 1
    text = path.read_text()
    assert "Pride and Prejudice" in text
    assert "Modern Book" not in text
    assert text.count("@book{") == 1
