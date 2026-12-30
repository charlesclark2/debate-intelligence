"""A role two years old or more is printed with the year it is as of (v1-e09-t52).

Here a cite is written from a citation made by hand. How a page's words come to be dated is in
`test_author_sources.py`. Every name and place is invented.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any, Final

import pytest

from debate_core.application.citation_service import format_cite, undated_or_old_credentials
from debate_core.application.credential_years import CredentialYear, date_the_credentials
from debate_core.domain import Citation, CitationField, DatedCredential, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.retrieval.author_notes import SourcePage

FELLOW: Final = "senior fellow at the Harbor Institute"
MARAS: Final = DatedCredential(credentials=FELLOW, author="Mara Quell")
FETCHED: Final = datetime(2026, 10, 26, 15, 0, tzinfo=UTC)


def of(value: Any, source: CitationFieldSource = CitationFieldSource.META_TAG) -> CitationField[Any]:
    return CitationField(value=value, source=source, raw="x")


def citation(published: str | None = "2018-03-04", **fields: Any) -> Citation:
    return Citation(
        **{
            "authors": of(("Quell, Mara",)),
            "author_credentials": of(FELLOW, CitationFieldSource.MODEL),
            "credentials_dated": (MARAS,),
            "published_at": of(datetime.fromisoformat(f"{published}T00:00:00Z"))
            if published
            else CitationField(),
            "accessed_at": of(FETCHED),
            **fields,
        }
    )


def cite(found: Citation) -> str:
    return format_cite(found, provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED).full_cite


@pytest.mark.parametrize(
    ("published", "precision", "year"),
    [
        pytest.param("2024-10-27", DatePrecision.DAY, None, id="one day under two years"),
        pytest.param("2024-10-26", DatePrecision.DAY, 2024, id="exactly two years"),
        pytest.param("2024-10-25", DatePrecision.DAY, 2024, id="over two years"),
        pytest.param("2024-01-01", DatePrecision.YEAR, None, id="a year with one full year since"),
        pytest.param("2023-01-01", DatePrecision.YEAR, 2023, id="a year with two full years since"),
        pytest.param("2024-10-01", DatePrecision.MONTH, None, id="a month not two years over"),
        pytest.param("2024-09-01", DatePrecision.MONTH, 2024, id="a month two years over"),
    ],
)
def test_the_year_is_printed_from_two_years_on_counted_to_the_day_of_the_fetch(
    published: str, precision: DatePrecision, year: int | None
) -> None:
    found = citation(published, published_at_precision=precision)

    printed = f"[Mara Quell, {FELLOW} (as of {year}); " if year else f"[Mara Quell ({FELLOW}); "
    assert printed in cite(found)
    assert undated_or_old_credentials(found) == (
        (CredentialYear(FELLOW, "Mara Quell", year),) if year else ()
    )


def test_a_role_of_29_february_is_old_on_1_march() -> None:
    leap = citation("2024-02-29")
    assert "as of" not in cite(leap.evolve(accessed_at=of(datetime(2026, 2, 28, tzinfo=UTC))))
    assert "(as of 2024)" in cite(leap.evolve(accessed_at=of(datetime(2026, 3, 1, tzinfo=UTC))))


@pytest.mark.parametrize(
    ("published", "bio_year", "printed"),
    [("2018-03-04", 2021, "(as of 2021)"), ("2018-03-04", 2024, None), (None, 2021, "(as of 2021)")],
)
def test_the_bios_own_year_is_the_one_counted_and_printed(
    published: str | None, bio_year: int, printed: str | None
) -> None:
    text = cite(citation(published, credentials_dated=(MARAS.evolve(bio_year=bio_year),)))
    assert (printed in text) if printed else ("as of" not in text)


def test_with_no_date_no_year_is_printed_and_the_role_is_named_as_undated() -> None:
    found = citation(None)
    assert "as of" not in cite(found)
    assert undated_or_old_credentials(found) == (CredentialYear(FELLOW, "Mara Quell", None),)


def test_a_role_only_the_hidden_data_gives_has_no_year_once_the_article_is_old() -> None:
    hidden = (MARAS.evolve(undated=True),)
    old, new = citation(credentials_dated=hidden), citation("2026-01-02", credentials_dated=hidden)
    assert "as of" not in cite(old)
    assert undated_or_old_credentials(old) == (CredentialYear(FELLOW, "Mara Quell", None, True),)
    assert undated_or_old_credentials(new) == ()


def test_two_authors_and_only_the_old_role_has_a_year() -> None:
    both = f"Mara Quell, {FELLOW}; Tobin Asher, editor at Tide News"
    found = citation(
        authors=of(("Quell, Mara", "Asher, Tobin")),
        author_credentials=of(both, CitationFieldSource.MODEL),
        credentials_dated=(DatedCredential(credentials=f"Mara Quell, {FELLOW}", author="Mara Quell"),),
    )
    assert (
        f"[Mara Quell and Tobin Asher (Mara Quell, {FELLOW} (as of 2018); "
        "Tobin Asher, editor at Tide News); March 4, 2018" in cite(found)
    )


def test_the_year_is_never_stored_and_the_credential_keeps_its_unverified_mark() -> None:
    found = citation()
    formatted = format_cite(found, provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED)

    assert "(as of 2018)" in formatted.full_cite
    assert "author_credentials" in formatted.unverified_fields
    stored = found.model_dump(mode="json")
    assert stored["author_credentials"]["value"] == FELLOW
    assert stored["credentials_dated"] == [{"credentials": FELLOW, "author": "Mara Quell"}]


def test_an_older_or_an_edited_cite_prints_no_year() -> None:
    """A cite stored before this has nothing about years, and is stored again as it was."""
    older = citation(credentials_dated=())
    edited = citation(author_credentials=of("director of tides", CitationFieldSource.MODEL))
    assert "credentials_dated" not in older.model_dump()
    assert f"[Mara Quell ({FELLOW}); " in cite(older)
    assert "[Mara Quell (director of tides); " in cite(edited)
    assert undated_or_old_credentials(edited) == ()


BIO: Final = f"Mara Quell is a {FELLOW}. Their book Silt came out in 2022."


@pytest.mark.parametrize(
    ("page", "in_a_paper", "year"),
    [
        pytest.param(None, False, None, id="a PDF"),
        pytest.param(SourcePage((BIO,)), True, None, id="a revised encyclopedia entry"),
        pytest.param(SourcePage((BIO,)), False, 2022, id="an article's page"),
    ],
)
def test_a_role_printed_with_a_paper_is_as_of_the_papers_year(
    page: SourcePage | None, in_a_paper: bool, year: int | None
) -> None:
    found = citation(author_credentials=of(FELLOW, CitationFieldSource.BYLINE), credentials_dated=())
    dated = date_the_credentials(
        found, page, (), published=date(2018, 3, 4), fetched=FETCHED.date(), in_a_paper=in_a_paper
    )
    assert dated.credentials_dated == (MARAS.evolve(bio_year=year),)
    assert f"(as of {year or 2018})" in cite(dated)
