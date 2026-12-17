"""The season a date falls in, 1 August to 31 July (`v1-e39-t28` moved it here from the backfile command)."""

from __future__ import annotations

from datetime import date

import pytest

from debate_core.domain.season import SEASON_STARTS_IN_MONTH, current_season_start, slug_season_words


@pytest.mark.parametrize(
    ("today", "start"),
    [
        (date(2026, 7, 31), 2025),
        (date(2026, 8, 1), 2026),
        (date(2026, 10, 31), 2026),
        (date(2026, 12, 31), 2026),
        (date(2027, 1, 1), 2026),
        (date(2027, 7, 31), 2026),
        (date(2027, 8, 1), 2027),
    ],
)
def test_a_season_starts_on_1_august(today: date, start: int) -> None:
    assert SEASON_STARTS_IN_MONTH == 8
    assert current_season_start(today) == start


@pytest.mark.parametrize(
    ("slug", "words"),
    [
        ("hsld26", "2026-27"),
        ("hspolicy26", "2026-27"),
        ("hspf26", "2026-27"),
        ("hspolicy25", "2025-26"),
        ("hsld25", "2025-26"),
        ("hspolicy24", "2024-25"),
        ("hsld24", "2024-25"),
        ("ndtceda09", "2009-10"),
        ("hsld99", "2099-00"),
        ("hsld00", "2000-01"),
    ],
)
def test_a_slugs_two_digits_are_the_year_its_season_starts_for_the_provenance_line(
    slug: str, words: str
) -> None:
    """`docs/data/caselist-backfile-seasons.md`: "A slug's two digits are the year its season starts"."""
    assert slug_season_words(slug) == words


@pytest.mark.parametrize(
    "slug", ["openev", "testcaselist", "hsld2026", "HSLD26", "hsld6", "26", "hs-ld26", ""]
)
def test_a_slug_not_letters_then_two_digits_has_no_season_for_the_provenance_line(slug: str) -> None:
    """The PM's Q3 ruling of 2026-12-17 on `v1-e39-t31`: no season is ever invented."""
    assert slug_season_words(slug) is None
