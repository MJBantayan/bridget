from bridget.rules import public_domain_by_age, us_public_domain_by_age


def test_us_old_publication_is_public_domain():
    assert us_public_domain_by_age(1900, current_year=2026) is True


def test_us_recent_publication_is_not_public_domain():
    assert us_public_domain_by_age(2020, current_year=2026) is False


def test_us_none_year_is_not_public_domain():
    assert us_public_domain_by_age(None, current_year=2026) is False


def test_public_domain_by_age_us_returns_reason():
    ok, reason = public_domain_by_age("US", 1900, current_year=2026)
    assert ok is True
    assert "1900" in reason


def test_public_domain_by_age_unsupported_country_always_false():
    ok, reason = public_domain_by_age("DE", 1800, current_year=2026)
    assert ok is False
    assert "no reliable age-based public-domain rule" in reason


def test_public_domain_by_age_missing_year():
    ok, reason = public_domain_by_age("US", None, current_year=2026)
    assert ok is False
    assert "no publication year" in reason
