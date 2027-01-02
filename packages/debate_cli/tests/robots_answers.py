"""The three ways a site's robots.txt keeps a page from being fetched, and what each tells a person."""

from __future__ import annotations

from typing import Final, NamedTuple

import pytest
from tests.fixtures.http.cassettes import (
    Cassette,
    Interaction,
    ReplayTransport,
    cassette_names,
    load_cassette,
)

REFUSED_PAGE: Final = "https://www.closed-stacks.example/archive/2026/water-rights-ruling"
"""The page whose robots.txt each test answers for. No cassette holds the page itself."""

NOT_KNOWN_WHICH: Final = (
    "The site's robots rules forbid this page, or they could not be read, so it was not fetched"
)
FORBIDS: Final = ("do not allow", "forbid", "refuses this URL", "keeps the platform")
"""Words that only the first case may say."""


class RobotsAnswer(NamedTuple):
    reason: str
    status: int
    body: bytes
    in_cut: str
    """What `cut` says. `fetch` and the commands that cut several cards say :attr:`elsewhere`."""
    elsewhere: str


_DENIED: Final = "The site refused to show its robots rules, so the page was not fetched"
_UNREACHABLE: Final = (
    "The site could not be reached to read its robots rules, so nothing was fetched. Try again later"
)
ROBOTS_ANSWERS: Final = [
    pytest.param(answer, id=answer.reason)
    for answer in (
        RobotsAnswer(
            "disallowed",
            200,
            b"User-agent: *\nDisallow: /archive/\n",
            "the site's robots rules do not allow this URL to be fetched",
            "robots.txt keeps the platform from this URL",
        ),
        RobotsAnswer("robots_access_denied", 403, b"", _DENIED, _DENIED),
        RobotsAnswer("robots_unreachable", 500, b"", _UNREACHABLE, _UNREACHABLE),
    )
]


def transport_answering(answer: RobotsAnswer) -> ReplayTransport:
    """Every committed cassette, with `answer` as the robots.txt of :data:`REFUSED_PAGE`'s site."""
    robots = Interaction(
        "GET", "https://www.closed-stacks.example/robots.txt", answer.status, (), answer.body, None
    )
    made_up = Cassette("made-up", "made-up", REFUSED_PAGE, "the test's own robots.txt", (robots,))
    return ReplayTransport([*map(load_cassette, cassette_names()), made_up])


def says_only_what_is_known(answer: RobotsAnswer, said: str) -> bool:
    """Whether `said` leaves the site's rules unblamed in the two cases where nobody has read them."""
    return answer.reason == "disallowed" or not any(word in said for word in FORBIDS)
