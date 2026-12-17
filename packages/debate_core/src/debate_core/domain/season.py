"""The debate season a date falls in, 1 August to 31 July, and the season a caselist slug names.

Moved here from `debate_cli.commands.caselist_backfile` (`v1-e39-t28`), which still reads it
unchanged, so that the search pilot's camp link (:mod:`debate_core.domain.search_source_links`) and
the backfile survey count seasons by the same rule. A slug's season in words moved here from
`debate_core.application.season_indexes` (`v1-e39-t31`), so that the provenance line can name it.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Final

__all__ = ["SEASON_SLUG_PATTERN", "SEASON_STARTS_IN_MONTH", "current_season_start", "slug_season_words"]

SEASON_STARTS_IN_MONTH: Final = 8
"""A season runs 1 August to 31 July (docs/policies/caselist-data-use.md, Retention)."""


def current_season_start(today: date) -> int:
    """The year the season `today` falls in started: 2026 from 1 August 2026 to 31 July 2027."""
    return today.year if today.month >= SEASON_STARTS_IN_MONTH else today.year - 1


SEASON_SLUG_PATTERN: Final = re.compile(r"^[a-z]+(?P<year>[0-9]{2})$")
"""A caselist slug with its season's two digits: `hspolicy25`, `hsld24`."""


def slug_season_words(slug: str) -> str | None:
    """The season a caselist slug names, in words: `2025-26` for `hspolicy25`; `None` for any other name.

    A slug's two digits are the year its season starts (`docs/data/caselist-backfile-seasons.md`), so
    the words are that year and the next one's last two digits. Read from the slug alone, never from a
    snapshot or today's date. A name not shaped letters then two digits, such as `openev`, names no
    season, and none is invented for it (the PM's ruling on `v1-e39-t31`, Q3). The provenance line
    (:func:`~debate_core.domain.evidence_search.occurrence_provenance_line`) and the search page's
    season choice (:mod:`debate_core.application.season_indexes`) both read it.
    """
    match = SEASON_SLUG_PATTERN.match(slug)
    if match is None:
        return None
    start = 2000 + int(match["year"])
    return f"{start}-{(start + 1) % 100:02d}"
