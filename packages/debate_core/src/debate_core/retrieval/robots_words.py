"""What a person is told when a site's robots.txt kept a page from being fetched (v1-e04-t12).

Three cases are all recorded as `ROBOTS_DISALLOWED`: the rules forbid the page, the site refuses to show
them, or the site can't be reached to read them. Only the first says anything about the rules. The access
classifier (:mod:`~debate_core.retrieval.access`) starts its reason with the sentence of the other two, so
whatever prints that reason says it.

**No sentence says from when robots.txt is read again.** The fetcher remembers a failed read for up to 24
hours, but only for as long as it lives, and each command and each job of the cut worker makes its own. So a
new try always reads the file again.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Final

from debate_core.retrieval.fetch_types import RobotsRefusalReason

__all__ = ["HOW_TO_ASK_AGAIN", "robots_sentence"]

_SENTENCES: Final[Mapping[str, str]] = {
    RobotsRefusalReason.DISALLOWED: "the site's robots rules do not allow this URL to be fetched",
    RobotsRefusalReason.ROBOTS_ACCESS_DENIED: (
        "The site refused to show its robots rules, so the page was not fetched"
    ),
    RobotsRefusalReason.ROBOTS_UNREACHABLE: (
        "The site could not be reached to read its robots rules, so nothing was fetched. Try again later"
    ),
}

_NOT_KNOWN_WHICH: Final = (
    "The site's robots rules forbid this page, or they could not be read, so it was not fetched"
)

HOW_TO_ASK_AGAIN: Final = (
    "Searches skip this page from now on. To ask the site again, give the page's link to "
    "`debate-research cut`"
)
"""For a command that cuts several cards: it never asks again for a page whose article has this status."""


def robots_sentence(reason: str | None) -> str:
    """The sentence for `reason`, or one that is true of all three when it is None or not one known here."""
    return _NOT_KNOWN_WHICH if reason is None else _SENTENCES.get(reason, _NOT_KNOWN_WHICH)
