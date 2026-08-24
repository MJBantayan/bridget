from bridget.isbn import find_isbns, is_valid_isbn10, is_valid_isbn13


def test_valid_isbn13_checksum():
    assert is_valid_isbn13("9780306406157") is True


def test_invalid_isbn13_checksum():
    assert is_valid_isbn13("9780306406158") is False


def test_valid_isbn10_checksum():
    assert is_valid_isbn10("0306406152") is True


def test_invalid_isbn10_checksum():
    assert is_valid_isbn10("0306406153") is False


def test_find_isbns_near_label():
    text = "Some intro text.\nISBN: 978-0-306-40615-7\nMore text."
    assert find_isbns(text) == ["9780306406157"]


def test_find_isbns_bare_isbn13():
    text = "random preamble 9780306406157 trailing text"
    assert find_isbns(text) == ["9780306406157"]


def test_find_isbns_ignores_invalid_checksum_numbers():
    text = "Page 42 of 9781111111111 total copies printed in 2020."
    assert find_isbns(text) == []


def test_find_isbns_empty_text():
    assert find_isbns("") == []
    assert find_isbns(None) == []
