"""What a cite's date is when its page prints one beside the title (v1-e09-t72; the PM's ruling of
2026-12-28).

:func:`credit_the_printed_day` sets the day :mod:`debate_core.retrieval.printed_date` reads against the date
that won by precedence:

* The page states no date that verifies, and nothing it states disagrees: the printed day is the cite's,
verified.
* **Two dates disagree: nothing is verified.** The cite shows the day stated for machines when that is a whole
day in a
  form that reads one way, and the printed day when it is not. A date that was verified loses its mark and
  stays.
* **The printed day stands under a label that is none of publication** ("Comments due", `v1-e09-t87`): it is
  shown as when two dates disagree, and never verified.
* They agree: nothing changes.

Crossref's date is never set against a page's line: it is the registered work's.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from debate_core.domain import Citation, CitationField
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.retrieval.printed_date import PrintedDay
from debate_core.retrieval.stated_dates import agrees_with

__all__ = ["credit_the_printed_day"]


def credit_the_printed_day(citation: Citation, printed: PrintedDay | None, fetched: date) -> Citation:
    """`citation` with its date set against the day its page, fetched on `fetched`, prints."""
    stated = citation.published_at
    if printed is None or not printed.may_be_its_publication(fetched):
        return citation
    if stated.source is CitationFieldSource.CROSSREF:
        return citation
    if stated.verified:
        if stated.raw is None or agrees_with(stated.raw, printed.day) is not False:
            return citation
        return citation.evolve(
            published_at=CitationField[datetime](value=stated.value, source=stated.source, raw=stated.raw)
        )
    a_whole_day = stated.value is not None and citation.published_at_precision is DatePrecision.DAY
    in_doubt = printed.disagrees or printed.held
    if in_doubt and a_whole_day:
        return citation
    day = printed.day
    return citation.evolve(
        published_at=CitationField[datetime](
            value=datetime(day.year, day.month, day.day, tzinfo=UTC),
            source=CitationFieldSource.BYLINE if not in_doubt else CitationFieldSource.HEURISTIC,
            verified=not in_doubt,
            raw=printed.text,
        ),
        published_at_precision=DatePrecision.DAY,
    )
