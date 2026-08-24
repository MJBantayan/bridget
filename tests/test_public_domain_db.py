from bridget.public_domain_db import load_catalog, matches_known_public_domain

CATALOG = [
    {"title": "Pride and Prejudice", "author": "Jane Austen", "first_publish_year": 1813, "source": "Project Gutenberg"},
]


def test_matches_exact_title_and_author():
    match = matches_known_public_domain("Pride and Prejudice", "Jane Austen", CATALOG)
    assert match is not None
    assert match["first_publish_year"] == 1813


def test_matches_case_and_punctuation_insensitive():
    match = matches_known_public_domain("PRIDE, AND PREJUDICE!!", "jane austen", CATALOG)
    assert match is not None


def test_matches_with_no_author_given():
    match = matches_known_public_domain("Pride and Prejudice", None, CATALOG)
    assert match is not None


def test_no_match_for_unrelated_title():
    assert matches_known_public_domain("Some Random Modern Book", "Someone Else", CATALOG) is None


def test_no_match_when_author_conflicts():
    assert matches_known_public_domain("Pride and Prejudice", "Charles Dickens", CATALOG) is None


def test_bundled_catalog_loads_and_has_entries():
    catalog = load_catalog()
    assert len(catalog) >= 10
    assert all("title" in entry and "author" in entry for entry in catalog)
