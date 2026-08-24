"""Age-based public domain rules.

Only the US rule is implemented, and deliberately so: the US uses a simple
"published before a rolling cutoff year" rule (currently: 95+ years ago),
which only needs a publication year. Most other jurisdictions (EU, UK,
Canada, and most of the world under Berne Convention norms) use "life of
the author plus 70 years," which requires the author's death date --
something this tool has no reliable way to determine from a PDF. Rather
than guess, unsupported countries always return False here; classification
falls back to catalog matching only for those cases.
"""
from __future__ import annotations

from datetime import datetime, timezone

US_AGE_CUTOFF_YEARS = 96  # a US work published this long ago (or longer) is public domain


def us_public_domain_by_age(publish_year: int | None, current_year: int | None = None) -> bool:
    if publish_year is None:
        return False
    current_year = current_year or datetime.now(timezone.utc).year
    return (current_year - publish_year) >= US_AGE_CUTOFF_YEARS


def public_domain_by_age(country: str, publish_year: int | None, current_year: int | None = None) -> tuple[bool, str]:
    """Returns (is_public_domain, human-readable reason)."""
    current_year = current_year or datetime.now(timezone.utc).year
    country = (country or "").upper()

    if country == "US":
        result = us_public_domain_by_age(publish_year, current_year)
        if publish_year is None:
            return False, "no publication year available to apply the US age rule"
        age = current_year - publish_year
        verdict = "past" if result else "under"
        return result, f"published {publish_year} ({age} years ago) -- {verdict} the US ~95-year public domain threshold"

    return False, (
        f"no reliable age-based public-domain rule implemented for country '{country or 'unspecified'}' "
        "(most jurisdictions use life-of-author-plus-70-years, which needs the author's death date -- "
        "not determinable from publication year alone)"
    )
