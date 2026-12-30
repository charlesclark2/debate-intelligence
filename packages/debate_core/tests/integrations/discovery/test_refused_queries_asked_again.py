"""What one search sends Crossref and Semantic Scholar, and when, on a slow or refusing night (v1-e43-t12).

Each test sends a search's queries at once through the registry's own wrapper and the fan-out, over the
real adapter and a scripted source, on virtual time. Every expected second is written out by hand from
the pace, the answers' times and the holds above it. The adapters' own tests hold the pace without
refusals (`test_crossref.py`, `test_semantic_scholar.py`), and `test_pace.py` what the wrapper does for
every other paced source, which this task left as it was.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Coroutine, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, Final, Literal

import httpx
import pytest
from pydantic import SecretStr

from debate_core.application.errors import ProviderRateLimited
from debate_core.application.federated_search import FanOutStage, SearchTopics
from debate_core.application.federated_search_types import SearchRequest, SearchState
from debate_core.application.settings import HttpSettings, ProviderSettings, SearchProviderName
from debate_core.application.skipped_queries import SkipReason, skipped_queries
from debate_core.domain.discovery import (
    ProviderHealth,
    ProviderOutcome,
    ProviderQuery,
    ProviderResponse,
    ProviderStatus,
)
from debate_core.integrations.discovery.crossref import crossref_factory
from debate_core.integrations.discovery.federal_register import federal_register_factory
from debate_core.integrations.discovery.pace import Pace, Pacer
from debate_core.integrations.discovery.registry import ProviderRegistry
from debate_core.integrations.discovery.resilience import ResiliencePolicy, ResilientProvider
from debate_core.integrations.discovery.semantic_scholar import semantic_scholar_factory
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH
from debate_core.testing.virtual_time import EventLoopClock, run_in_virtual_time

type Source = Literal["crossref", "crossref without an email", "semantic_scholar", "federal_register"]

CONTACT_EMAIL: Final = "coach@example.org"
API_KEY: Final = "s2key-8RvQ3x"
SEARCH_SECONDS: Final = 15.0
TOPIC: Final = "policy-2026-27-nhi"
NEVER: Final = 3600.0
CROSSREF_LIMITS: Final = {
    "x-rate-limit-limit": "3",
    "x-rate-limit-interval": "1s",
    "x-concurrency-limit": "3",
}
KEYLESS_MESSAGE: Final = (
    "Too Many Requests. Please wait and try again or apply for a key for higher rate limits. "
    "https://www.semanticscholar.org/product/api#api-key-form"
)


@dataclass(frozen=True)
class Answer:
    """What the source does with one request."""

    seconds: float = 0.5
    status: int = 200
    headers: Mapping[str, str] = field(default_factory=dict[str, str])
    message: str = "Too Many Requests"


def refused(retry_after: float | None, *, seconds: float = 0.2, message: str = "Too Many Requests") -> Answer:
    headers = {} if retry_after is None else {"Retry-After": f"{retry_after:g}"}
    return Answer(seconds, 429, headers, message)


@dataclass(frozen=True)
class Searched:
    """One search of one source."""

    sent: list[tuple[int, float]]
    """Each request's query, by its number from 1, and the second it went out."""
    most_open: int
    statuses: tuple[ProviderStatus, ...]
    ended: float

    @property
    def answered(self) -> list[int]:
        """The queries answered, by number."""
        return [
            number
            for number, status in enumerate(self.statuses, start=1)
            if status.response is not None and not status.response.partial
        ]

    @property
    def skipped(self) -> dict[SkipReason, int]:
        return dict(reason for provider in skipped_queries(self.statuses) for reason in provider.skipped)


NO_RESULTS: Final[Mapping[str, dict[str, Any]]] = {
    "crossref": {"status": "ok", "message-type": "work-list", "message": {"items": []}},
    "semantic_scholar": {"total": 0, "offset": 0, "data": []},
    "federal_register": {"count": 0, "results": []},
}


def search_over(
    source: Source, answers: Sequence[Answer] = (), *, then: Answer | None = None, queries: int = 4
) -> Coroutine[Any, Any, Searched]:
    """`queries` queries at once to `source`, whose requests get `answers` in turn and then `then`."""
    name = "crossref" if source.startswith("crossref") else source
    after = then or Answer()

    async def search() -> Searched:
        clock = EventLoopClock()
        loop = asyncio.get_running_loop()
        script = iter(answers)
        sent: list[tuple[int, float]] = []
        open_now = most_open = 0

        async def answer(request: httpx.Request) -> httpx.Response:
            nonlocal open_now, most_open
            text = next(
                request.url.params[key]
                for key in ("query.bibliographic", "query", "conditions[term]")
                if key in request.url.params
            )
            sent.append((int(text.split()[-1]), round(loop.time(), 3)))
            this = next(script, after)
            open_now += 1
            most_open = max(most_open, open_now)
            try:
                await asyncio.sleep(this.seconds)
            finally:
                open_now -= 1
            body = NO_RESULTS[name] if this.status == 200 else {"message": this.message}
            return httpx.Response(this.status, headers=dict(this.headers), content=json.dumps(body))

        transport = httpx.MockTransport(answer)
        built = SearchProviderName(name)
        factory = {
            "crossref": crossref_factory,
            "semantic_scholar": semantic_scholar_factory,
            "federal_register": federal_register_factory,
        }[name](HttpSettings(), version="0.0.0-test", clock=clock, transport=transport)
        registry = ProviderRegistry.from_settings(
            ProviderSettings(
                enabled=(built,),
                contact_email=SecretStr(CONTACT_EMAIL) if source == "crossref" else None,
                semantic_scholar_api_key=SecretStr(API_KEY),
            ),
            {built: factory},
            clock=clock,
        )
        topics = SearchTopics(known=(TOPIC,), providers={TOPIC: frozenset({name})})
        stage = FanOutStage(registry, clock=clock, deadline_seconds=SEARCH_SECONDS, topics=topics)
        state = await stage.run(
            SearchState(
                search_id="01JBX3V5Q8R2T6V0W4X7Y1Z3A5",
                request=SearchRequest(query="capture", topic_id=TOPIC),
                queries=tuple(ProviderQuery(query=f"capture {number + 1}") for number in range(queries)),
            )
        )
        return Searched(sent, most_open, state.provider_statuses, round(loop.time(), 3))

    return search()


# ------------------------------------------------------------------------------------------------
# A slow night: when each query goes, and how many are open at once
# ------------------------------------------------------------------------------------------------


def test_four_crossref_queries_at_six_seconds_an_answer_are_all_sent_and_answered_in_the_search() -> None:
    """The first goes at 0 s and has no answer at 2 s, so the second goes. Its answer at 6 s frees a
    place, and the second has been open 4 s: the third goes. The second's answer at 8 s frees a place
    again, and the third has been open 2 s: the fourth goes, and is answered at 14 s. Answers this
    slow keep 5 s back, so a query may go until 10 s."""
    searched = run_in_virtual_time(search_over("crossref", then=Answer(6.0, headers=CROSSREF_LIMITS)))

    assert searched.sent == [(1, 0.0), (2, 2.0), (3, 6.0), (4, 8.0)]
    assert searched.answered == [1, 2, 3, 4]
    assert (searched.most_open, searched.ended) == (2, 14.0)


def test_a_crossref_query_with_no_answer_lets_a_second_go_after_two_seconds_and_never_a_third() -> None:
    """The first query is never answered. The second goes at 2 s; it is answered at 2.5 s, and the first
    has been open longer than 2 s, so the third goes then and the fourth at 3 s. The first times out 10 s
    after it was sent, and a timeout is not asked again."""
    searched = run_in_virtual_time(search_over("crossref", [Answer(NEVER)]))

    assert searched.sent == [(1, 0.0), (2, 2.0), (3, 2.5), (4, 3.0)]
    assert searched.answered == [2, 3, 4]
    assert searched.skipped == {SkipReason.TIMED_OUT: 1}
    assert (searched.most_open, searched.ended) == (2, 10.0)


def test_crossref_is_asked_one_at_a_time_once_an_answer_has_stated_a_limit_of_one() -> None:
    """The first answer states one request at a time, the later ones state nothing. They take 3 s, and no
    second goes beside one that has been open 2 s."""
    searched = run_in_virtual_time(
        search_over("crossref", [Answer(0.5, headers={"x-concurrency-limit": "1"})], then=Answer(3.0))
    )

    assert searched.sent == [(1, 0.0), (2, 0.5), (3, 3.5), (4, 6.5)]
    assert (searched.answered, searched.most_open) == ([1, 2, 3, 4], 1)


def test_crossref_without_a_contact_email_never_has_two_open_and_still_sends_later() -> None:
    """A web cut's Crossref. At 6 s an answer the second query goes when the first is answered, at 6 s,
    and is answered at 12 s. A query may go until 10 s, so the others are given up then."""
    searched = run_in_virtual_time(search_over("crossref without an email", then=Answer(6.0)))

    assert searched.sent == [(1, 0.0), (2, 6.0)]
    assert searched.answered == [1, 2]
    assert searched.skipped == {SkipReason.NOT_ASKED: 2}
    assert (searched.most_open, searched.ended) == (1, 12.0)


@pytest.mark.parametrize("source", ["crossref", "crossref without an email", "semantic_scholar"])
@pytest.mark.parametrize("then", [Answer(NEVER), refused(1.0), refused(None, seconds=6.0)])
def test_a_search_whose_source_is_silent_or_keeps_refusing_ends_within_its_deadline(
    source: Source, then: Answer
) -> None:
    searched = run_in_virtual_time(search_over(source, then=then))

    assert searched.answered == []
    assert searched.ended <= SEARCH_SECONDS
    assert searched.most_open <= (2 if source == "crossref" else 1)


# ------------------------------------------------------------------------------------------------
# A refused query is asked again, once
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "sent"),
    [
        ("crossref", [(1, 0.0), (2, 2.2), (3, 2.7), (4, 3.2), (1, 3.7)]),
        ("crossref without an email", [(1, 0.0), (2, 2.2), (3, 3.2), (4, 4.2), (1, 5.2)]),
        ("semantic_scholar", [(1, 0.0), (2, 2.2), (3, 4.2), (4, 6.2), (1, 8.2)]),
    ],
)
def test_a_refused_query_is_asked_again_once_after_the_wait_and_last_in_line(
    source: Source, sent: list[tuple[int, float]]
) -> None:
    """The first query is refused at 0.2 s for 2 s. Nothing goes before 2.2 s; then the three behind it
    at the source's pace, and the refused one after them. Its answer says it took two tries."""
    searched = run_in_virtual_time(search_over(source, [refused(2.0)]))

    assert searched.sent == sent
    assert searched.answered == [1, 2, 3, 4]
    responses = [status.response for status in searched.statuses if status.response is not None]
    assert [len(response.notes) for response in responses] == [1, 0, 0, 0]
    assert responses[0].notes[0].startswith("answered on its second try, after HTTP 429 (")


@pytest.mark.parametrize("source", ["crossref", "semantic_scholar"])
def test_after_two_429s_in_a_row_a_source_is_left_alone_for_the_rest_of_the_search(source: Source) -> None:
    """The second refusal asks for no wait at all, so no hold would keep the third query back."""
    searched = run_in_virtual_time(search_over(source, [refused(1.0), refused(0.0)]))

    assert [number for number, _ in searched.sent] == [1, 2]
    assert searched.skipped == {SkipReason.RATE_LIMITED: 2, SkipReason.HELD: 2}


@pytest.mark.parametrize("source", ["crossref", "semantic_scholar"])
def test_a_hold_longer_than_the_time_left_means_no_second_try(source: Source) -> None:
    searched = run_in_virtual_time(search_over(source, [refused(30.0)]))

    assert searched.sent == [(1, 0.0)]
    assert searched.skipped == {SkipReason.RATE_LIMITED: 1, SkipReason.HELD: 3}


def test_a_second_try_has_only_the_time_its_query_had_left() -> None:
    """The first query is refused at 8 s for 1 s. The second goes at 9 s and is answered at 14 s, which is
    past the first's own 10 s, though not past 10 s from its refusal: it is not asked again."""
    searched = run_in_virtual_time(
        search_over("crossref without an email", [refused(1.0, seconds=8.0), Answer(5.0)], queries=2)
    )

    assert searched.sent == [(1, 0.0), (2, 9.0)]
    assert searched.skipped == {SkipReason.RATE_LIMITED: 1}
    assert searched.ended == 14.0


@pytest.mark.parametrize("status", [403, 503])
@pytest.mark.parametrize("source", ["crossref", "semantic_scholar"])
def test_a_query_that_failed_for_another_reason_is_not_asked_again(source: Source, status: int) -> None:
    searched = run_in_virtual_time(search_over(source, [Answer(0.2, status)]))

    assert [number for number, _ in searched.sent] == [1, 2, 3, 4]
    assert searched.skipped == {SkipReason.FAILED: 1}


# ------------------------------------------------------------------------------------------------
# An older request's answer, once a 429 has come
# ------------------------------------------------------------------------------------------------


def test_the_answer_to_an_older_request_does_not_end_the_wait_a_429_asked_for() -> None:
    """The second query, sent at 2 s beside the first, is refused at 2.2 s for 3 s. The first's answer at
    3 s changes nothing: the third goes at 5.2 s, and is the second 429 in a row, so nothing follows."""
    searched = run_in_virtual_time(search_over("crossref", [Answer(3.0), refused(3.0), refused(1.0)]))

    assert searched.sent == [(1, 0.0), (2, 2.0), (3, 5.2)]
    assert searched.answered == [1]
    assert searched.skipped == {SkipReason.RATE_LIMITED: 2, SkipReason.HELD: 1}


def test_a_late_429_to_a_request_already_open_lengthens_the_wait_and_does_not_end_the_search() -> None:
    """The second query is refused at 2.2 s for 2 s, and the first, open since 0 s, at 3 s for 4 s. That is
    one refusal, not two in a row: at 7 s the rest go, and then both refused queries again."""
    searched = run_in_virtual_time(search_over("crossref", [refused(4.0, seconds=3.0), refused(2.0)]))

    assert searched.sent == [(1, 0.0), (2, 2.0), (3, 7.0), (4, 7.5), (2, 8.0), (1, 8.5)]
    assert searched.answered == [1, 2, 3, 4]


def test_a_late_429_that_asks_for_less_does_not_shorten_the_wait() -> None:
    """Two queries open together, the second refused at 0.3 s for 5 s and the first at 3 s for 1 s: the
    source is held until 5.3 s, not 4 s. No second try is in time here, so nothing else is sent."""

    class TwoOpen:
        name = "crossref"
        second_try_within_seconds = 0.0

        def __init__(self) -> None:
            self.pacer = Pacer(Pace(requests=10, interval_seconds=1.0, concurrency=2), clock=EventLoopClock())

        async def search(self, query: ProviderQuery) -> ProviderResponse:
            seconds, asks = (3.0, 1.0) if query.query == "first" else (0.2, 5.0)
            async with self.pacer.turn(within=10.0):
                await asyncio.sleep(seconds)
                raise ProviderRateLimited(self.name, "HTTP 429", retry_after_seconds=asks)

    async def both() -> ProviderHealth:
        provider = ResilientProvider(TwoOpen(), ResiliencePolicy(), clock=EventLoopClock())
        await asyncio.gather(
            *(provider.search(ProviderQuery(query=text)) for text in ("first", "second")),
            return_exceptions=True,
        )
        return provider.health()

    health = run_in_virtual_time(both())
    assert health.rate_limited_until == FAKE_EPOCH + timedelta(seconds=5.3)


def test_a_late_429_after_the_wait_is_over_starts_a_new_wait_and_not_the_end_of_the_search() -> None:
    """The second query is refused at 2.2 s for 1 s, and the third, sent at 3.2 s, is answered at 3.7 s. Then
    the first, open since 0 s, is refused at 3.9 s for 1 s: a first refusal again. The fourth is open, and
    both refused queries go again from 4.9 s."""
    searched = run_in_virtual_time(search_over("crossref", [refused(1.0, seconds=3.9), refused(1.0)]))

    assert searched.sent == [(1, 0.0), (2, 2.0), (3, 3.2), (4, 3.7), (2, 4.9), (1, 5.4)]
    assert searched.answered == [1, 2, 3, 4]


# ------------------------------------------------------------------------------------------------
# What is saved of a 429
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("source", "answers", "errors"),
    [
        (
            "crossref",
            [
                Answer(3.0),
                Answer(0.2, 429, {**CROSSREF_LIMITS, "Retry-After": "30"}, f"slow down {CONTACT_EMAIL}"),
            ],
            "crossref: HTTP 429 (1 other request open, 2.0 s after the last one was sent, "
            "stated limits of 3 a second and 3 at once) (retry after 30.0s)",
        ),
        (
            "semantic_scholar",
            [refused(30.0, message=KEYLESS_MESSAGE)],
            "semantic_scholar: HTTP 429 (no other request open, the first one sent, stated no limits, "
            "the message for callers without a key) (retry after 30.0s)",
        ),
        (
            "semantic_scholar",
            [Answer(), refused(30.0, message=f"key {API_KEY} is over its limit")],
            "semantic_scholar: HTTP 429 (no other request open, 2.0 s after the last one was sent, stated no "
            "limits, not the message for callers without a key) (retry after 30.0s)",
        ),
    ],
)
def test_the_saved_error_of_a_429_says_what_was_open_and_nothing_of_the_request(
    source: Source, answers: list[Answer], errors: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="debate_core")
    searched = run_in_virtual_time(search_over(source, answers))

    (saved,) = [
        status.error
        for status in searched.statuses
        if status.outcome is ProviderOutcome.RATE_LIMITED and "HTTP 429" in (status.error or "")
    ]
    assert saved == errors
    everything = " ".join([*(status.error or "" for status in searched.statuses), *caplog.messages])
    for private in (CONTACT_EMAIL, API_KEY, "capture", "slow down", "over its limit"):
        assert private not in everything


# ------------------------------------------------------------------------------------------------
# Every other source
# ------------------------------------------------------------------------------------------------


def test_a_source_without_a_pace_is_asked_every_query_at_once_and_a_refused_one_never_again() -> None:
    """The Federal Register, as before this task: two refusals of four, and nothing sent after them."""
    searched = run_in_virtual_time(search_over("federal_register", [refused(1.0), refused(1.0)]))

    assert searched.sent == [(1, 0.0), (2, 0.0), (3, 0.0), (4, 0.0)]
    assert searched.answered == [3, 4]
    assert searched.skipped == {SkipReason.RATE_LIMITED: 2}
