"""What a debater's review of the site is, when they are asked for one, and for how long it is kept
(`v1-e42-t32`, the coach's decisions of 2026-12-28).

**When.** A debater who has used the site on :data:`DAYS_OF_USE_FIRST` different days is asked, and after that
at most once in :data:`ASKED_AGAIN_AFTER`. The time runs from when they were asked, and starts again when they
answer or say "Not now". A coach is never asked.

**The days of use are those the site counts already** (:mod:`~debate_core.application.tub.usage`): a day in
Chicago on which the debater signed in, searched, or opened, added, copied or downloaded a card. Nothing else
keeps them. A count is kept for 90 days, so the three are three of the last 90. Once a debater has been asked,
the days are not looked at again until that record ends, a year after.

**One asking is one review.** Each has a random id, which the box carries. It is the review's own id too, so a
second press sends nothing more, and a review that the site didn't ask for can't be sent.

A review carries the debater's username, and the box says so. Only a coach can read it. The site posts it
nowhere and sends it to no model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Final

from debate_core.application.errors import DomainError
from debate_core.application.tub.usage import DAYS_KEPT

__all__ = [
    "ASKED_AGAIN_AFTER",
    "DAYS_LOOKED_AT",
    "DAYS_OF_USE_FIRST",
    "LONGEST_REVIEW",
    "REVIEWS_A_PAGE",
    "REVIEWS_KEPT",
    "REVIEW_NOT_SENT",
    "Helped",
    "ReviewNotAccepted",
    "SiteReview",
    "is_asking",
]

DAYS_OF_USE_FIRST: Final = 3
DAYS_LOOKED_AT: Final = DAYS_KEPT.days
"""How many days back the days of use are looked for, today included: as far as they are kept."""

ASKED_AGAIN_AFTER: Final = timedelta(days=30)
"""Thirty times 24 hours."""

REVIEWS_KEPT: Final = timedelta(days=365)
"""A review from when it was sent, and the record of when a debater was asked from that moment."""

LONGEST_REVIEW: Final = 2000
"""Characters."""

REVIEWS_A_PAGE: Final = 50

REVIEW_NOT_SENT: Final = "Your review wasn't sent. Try again in a minute."

_ASKING: Final = re.compile(r"[0-9a-f]{32}")


class Helped(StrEnum):
    """The answers to "Has it helped you prepare in the last month?", in the order the box has them."""

    A_LOT = "a-lot"
    SOME = "some"
    A_LITTLE = "a-little"
    NOT_AT_ALL = "not-at-all"

    @property
    def words(self) -> str:
        """`A lot`."""
        return self.value.replace("-", " ").capitalize()


class ReviewNotAccepted(DomainError):
    """The form is not one the box could send. `reason` is for the debater."""

    def __init__(self, reason: str = REVIEW_NOT_SENT) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True, slots=True)
class SiteReview:
    """One review. Its `repr` leaves out who sent it and what it says.

    Its key has a feature request's shape
    (:func:`~debate_core.application.tub.feature_requests.request_key`): the moment it was sent, and the id of
    the asking it answers."""

    key: str
    sent_at: datetime
    account: str = field(repr=False)
    username: str = field(repr=False)
    helped: Helped = field(repr=False)
    words: str = field(default="", repr=False)
    """What to fix or add first. Empty when the debater left it so."""

    @property
    def ends(self) -> datetime:
        """From when nobody may see it, whether or not the table has deleted it yet."""
        return self.sent_at + REVIEWS_KEPT


def is_asking(text: str) -> bool:
    """Whether `text` has the shape of an asking's id, checked before a form's words reach the table."""
    return _ASKING.fullmatch(text) is not None
