"""What a feature request is, how many a debater may send, and for how long one is kept (`v1-e42-t31`, the
coach's decisions of 2026-12-28 and 30).

A debater tells the coach what they would like the site to do. The words are kept with their username for a
year, or until a coach deletes them, and only a coach can read them. The site posts them nowhere and sends
them to no model.

**A request's key** is the moment it was sent and an id: `20261230T180503123456Z-<32 hex>`. It is the
request's place in the list, newest last, and its address in the coach's pages, so it says when and never
whose. The id comes from the form it was sent with, the account and the words, so one form pressed twice sends
one request. A form that was changed in between sends the second one too: it says something else.

**No sentence here has a limit typed into it.** Each is written from the constant that holds it.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from typing import Final

from debate_core.application.cut_jobs.spending import day_bounds
from debate_core.application.errors import DomainError

__all__ = [
    "LONGEST_REQUEST",
    "NOT_SENT",
    "NO_MORE_TODAY",
    "REQUESTS_A_DAY",
    "REQUESTS_A_PAGE",
    "REQUESTS_KEPT",
    "TYPE_IT_FIRST",
    "FeatureRequest",
    "RequestNotAccepted",
    "RequestSent",
    "checked_words",
    "day_count_ends",
    "is_request_key",
    "plain_words",
    "request_id",
    "request_key",
]

LONGEST_REQUEST: Final = 2000
"""Characters."""

REQUESTS_A_DAY: Final = 5
"""How many one debater may send in a day in Chicago. Deleting one doesn't give the send back."""

REQUESTS_KEPT: Final = timedelta(days=365)

REQUESTS_A_PAGE: Final = 50

_DAY_COUNT_KEPT: Final = timedelta(days=2)
"""Past the day it counts, wherever that day's hours fall."""

TYPE_IT_FIRST: Final = f"Type your request first, in up to {LONGEST_REQUEST:,} characters."
NO_MORE_TODAY: Final = f"You've sent {REQUESTS_A_DAY} requests today. You can send more tomorrow."
NOT_SENT: Final = "Your request wasn't sent. Try again in a minute."

_FORM_TOKEN: Final = re.compile(r"[A-Za-z0-9_-]{16,64}")
_KEY: Final = re.compile(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{32}")


class RequestNotAccepted(DomainError):
    """The form can't be sent as it is. `reason` is for the debater."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class RequestSent(StrEnum):
    """How a send ended. The day's count decides it in the write that keeps the request."""

    SENT = "sent"
    """It is kept, by this press or by an earlier one of the same form."""
    NO_MORE_TODAY = "no-more-today"
    ACCOUNT_REMOVED = "account-removed"


@dataclass(frozen=True, slots=True)
class FeatureRequest:
    """One request. Its `repr` leaves out who sent it and what it says."""

    key: str
    sent_at: datetime
    account: str = field(repr=False)
    username: str = field(repr=False)
    words: str = field(repr=False)
    is_done: bool = False

    @property
    def ends(self) -> datetime:
        """From when nobody may see it, whether or not the table has deleted it yet."""
        return self.sent_at + REQUESTS_KEPT


def request_key(sent_at: datetime, identity: str) -> str:
    """The key of a request sent at `sent_at` in UTC."""
    return f"{sent_at.astimezone(UTC):%Y%m%dT%H%M%S%f}Z-{identity}"


def is_request_key(text: str) -> bool:
    """Whether `text` has a key's shape, checked before an address's words reach the table."""
    return _KEY.fullmatch(text) is not None


def request_id(account: str, form_token: str, words: str) -> str:
    """The id of one form's one request. The token is random, so the id tells nobody the words."""
    if _FORM_TOKEN.fullmatch(form_token) is None:
        raise RequestNotAccepted(NOT_SENT)
    return hashlib.sha256(f"{account}\n{form_token}\n{words}".encode()).hexdigest()[:32]


def plain_words(typed: str) -> str:
    """What was typed, as it is kept: its own lines, with no control character and nothing around them."""
    lines = typed.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    words = "".join(one for one in lines if one == "\n" or unicodedata.category(one) not in {"Cc", "Cs"})
    return words.strip()


def checked_words(typed: str) -> str:
    """The request as it is kept, which is never empty and never too long."""
    words = plain_words(typed)
    if not 1 <= len(words) <= LONGEST_REQUEST:
        raise RequestNotAccepted(TYPE_IT_FIRST)
    return words


def day_count_ends(day: date) -> datetime:
    """When the count of what was sent on `day` is no longer kept."""
    return day_bounds(day + _DAY_COUNT_KEPT)[0]
