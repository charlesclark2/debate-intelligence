"""A cite with a part nobody could confirm, and the mark that stands in that part's place (`v1-e42-t26`).

The coach's decision of 2026-12-28: a web card whose words match its article reaches the student when only its
author, title, publication or date could not be confirmed. The student adds the part from the article. The
link is never a gap: it is how the student finds the rest.

**The value is taken out first.** A page may state nothing for a part, or something the reader does not trust:
a guess, a date in a form it refuses, a site's account name. Nobody is shown which, or the value.
:func:`without_gaps` removes the field's value, source and raw text, and
:func:`~debate_core.application.citation_service.format_cite` writes the mark into the cite that is left. So
nothing made from that cite can hold the value.

**Until a person answers it** (`v1-e42-t27`). The card can't be copied or downloaded while a gap has no answer
(:mod:`~debate_core.application.cite_answers`). With one, what they typed stands in the mark's place, and
:func:`added_by_hand_note` is the cite's own word that nobody confirmed it.

Only a web cut asks for this. The command line's cite and files keep the exporter's own marks and banner.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import Final

from debate_core.domain.citation import Citation
from debate_core.domain.enums import DatePrecision

__all__ = ["GAP_MARKS", "YEAR_MARK", "added_by_hand_note", "gaps_of", "without_gaps"]

GAP_MARKS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "authors": "[ADD AUTHOR]",
        "title": "[ADD TITLE]",
        "publication": "[ADD PUBLICATION]",
        "published_at": "[ADD DATE]",
    }
)
"""The cite fields that can be a gap, in cite order, and what the full cite says in each one's place."""

YEAR_MARK: Final = "[ADD YEAR]"
"""What the short cite says in place of the year, when the date is a gap."""


_PLAIN_NAMES: Final = {
    "authors": "author",
    "title": "title",
    "publication": "publication",
    "published_at": "date",
}


def added_by_hand_note(parts: Sequence[str]) -> str:
    """What the full cite ends with when a person typed in `parts`: "author and date added by hand, not
    confirmed". It travels with the card, in the copy and in the Word file."""
    *before, last = (_PLAIN_NAMES[name] for name in parts)
    named = f"{', '.join(before)} and {last}" if before else last
    return f"{named} added by hand, not confirmed"


def gaps_of(citation: Citation) -> tuple[str, ...]:
    """The fields of `citation` a person can add, in cite order, when they are all it lacks.

    Empty for a cite that lacks nothing, and for one whose link is not confirmed, whatever else it lacks.
    """
    lacking = citation.unverified_fields
    return lacking if all(name in GAP_MARKS for name in lacking) else ()


def without_gaps(citation: Citation, gaps: Sequence[str]) -> Citation:
    """`citation` with nothing left of the fields `gaps` names. An author's credentials go with the
    author, and so does the note of what year they are as of, which names the author (`v1-e09-t52`)."""
    if not gaps:
        return citation
    changes: dict[str, object] = {name: type(getattr(citation, name))() for name in gaps if name in GAP_MARKS}
    if len(changes) != len(gaps):
        raise ValueError("only an author, a title, a publication or a date can be a gap in a cite")
    if "authors" in changes:
        changes["author_credentials"] = type(citation.author_credentials)()
        changes["credentials_dated"] = ()
        changes["authors_are_organizations"] = False
    if "published_at" in changes:
        changes["published_at_precision"] = DatePrecision.DAY
    return citation.evolve(**changes)
