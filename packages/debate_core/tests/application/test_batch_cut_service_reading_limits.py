"""A batch with reading limits goes on past the articles that can't be read (v1-e43-t13).

The walk alone: a made-up article is a word that says what becomes of it, and how long it takes to fetch is
the test's. Every test runs on virtual time, which is the walk's clock too. The cards are stand-ins, because
nothing here is about a card; `test_batch_cut_service.py` cuts real ones.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from types import SimpleNamespace
from typing import Final, cast

import pytest

from debate_core.application.article_fetch import FetchReport, SnapshotSummary
from debate_core.application.batch_cut_service import (
    BatchCandidate,
    BatchCutRequest,
    BatchCutService,
    BatchNeed,
    BatchReport,
    BatchStopReason,
    ReadingLimits,
)
from debate_core.application.budget import BudgetExceededError
from debate_core.application.card_types import CutRequest, CutResult, EvidenceDoesNotSupportNeed
from debate_core.application.errors import ProviderUnavailable
from debate_core.domain import AccessStatus, VerificationStatus
from debate_core.testing.virtual_time import run_in_virtual_time

SHORT: Final = 2500
NO_SUPPORT, VERIFIED, UNVERIFIED, REFUSED = "no support", "verified", "unverified", "refused"
SHORT_NO_SUPPORT, SHORT_UNVERIFIED, NO_MONEY = "short, no support", "short, unverified", "no money"
SHORT_NO_ANSWER = "short, and the model did not answer"
TEXT_CHARACTERS: Final = {SHORT_NO_SUPPORT: SHORT - 1, SHORT_UNVERIFIED: 600, SHORT_NO_ANSWER: 600}
"""Every other article is exactly as long as an article must be."""


class Articles:
    """Both of the walk's ports over `articles`, named by rank in their addresses."""

    def __init__(self, articles: Sequence[str], seconds: Callable[[int], float]) -> None:
        self._articles = articles
        self._seconds = seconds
        self.asked: list[int] = []

    async def retrieve(self, url: str) -> FetchReport:
        rank = int(url)
        self.asked.append(rank)
        await asyncio.sleep(self._seconds(rank))
        article = self._articles[rank - 1]
        refused = article == REFUSED
        return FetchReport.model_construct(
            access_status=AccessStatus.BLOCKED if refused else AccessStatus.ACCESSIBLE,
            reason="made up",
            fetched=True,
            snapshot=None if refused else SnapshotSummary.model_construct(snapshot_id=url),
            text_characters=None if refused else TEXT_CHARACTERS.get(article, SHORT),
        )

    async def cut_card(self, request: CutRequest) -> CutResult:
        article = self._articles[int(request.snapshot_id) - 1]
        if article in (NO_SUPPORT, SHORT_NO_SUPPORT):
            raise EvidenceDoesNotSupportNeed
        if article == SHORT_NO_ANSWER:
            raise ProviderUnavailable("bedrock", "no answer")
        if article == NO_MONEY:
            raise BudgetExceededError(
                limit_name="per-run", limit_usd=0.05, spent_usd=0.04, ceiling_usd=0.02, model_id="a-model"
            )
        status = VerificationStatus.VERIFIED if article == VERIFIED else VerificationStatus.UNVERIFIED
        card = SimpleNamespace(verification_status=status, card_id=request.snapshot_id)
        return cast(CutResult, SimpleNamespace(card=card, reason_codes=(), reasons=()))


def walk(
    articles: Sequence[str],
    *,
    reads: int | None,
    wanted: int = 9,
    concurrency: int = 1,
    seconds: Callable[[int], float] = lambda rank: 1.0,
) -> tuple[BatchReport, list[int]]:
    """The report of a walk over `articles` that may read `reads` of them, and the ranks it asked for."""
    ports = Articles(articles, seconds)

    async def cut() -> BatchReport:
        service = BatchCutService(fetching=ports, cutting=ports, monotonic=asyncio.get_running_loop().time)
        return await service.cut(
            BatchCutRequest(
                candidates=[
                    BatchCandidate(rank=rank, url=str(rank), title=article)
                    for rank, article in enumerate(articles, start=1)
                ],
                wanted=wanted,
                need=BatchNeed(argument=None, need="a sentence", heading="a sentence"),
                owner_id="0ST0DENT000000000000000001",
                concurrency=concurrency,
                limits=ReadingLimits(reads, SHORT) if reads is not None else None,
            )
        )

    return run_in_virtual_time(cut()), ports.asked


def test_only_an_article_that_was_read_takes_a_place() -> None:
    """A short page takes none when it supports nothing, and only then; one just long enough takes one."""
    articles = [REFUSED, SHORT_NO_SUPPORT, SHORT_UNVERIFIED, NO_SUPPORT, REFUSED, SHORT_NO_ANSWER, VERIFIED]

    report, asked = walk(articles, reads=3)

    assert asked == [1, 2, 3, 4, 5, 6]
    assert [entry.rank for entry in report.entries if entry.took_a_place] == [3, 4, 6]
    assert (report.articles_read, report.could_not_be_read, report.short_texts) == (3, 2, 1)
    assert report.stop_reason is BatchStopReason.READ_LIMIT_REACHED


@pytest.mark.parametrize(
    ("articles", "seconds", "tried", "reason"),
    [
        ([REFUSED] * 9, 1, 6, BatchStopReason.TRIED_LIMIT_REACHED),
        ([REFUSED] * 9, 150, 4, BatchStopReason.TIME_LIMIT_REACHED),
        ([REFUSED] * 9, 700, 3, BatchStopReason.TIME_LIMIT_REACHED),
        ([*[REFUSED] * 4, NO_MONEY, REFUSED], 1, 5, BatchStopReason.BUDGET_EXCEEDED),
        ([*[REFUSED] * 4, NO_SUPPORT], 1, 5, BatchStopReason.CANDIDATES_EXHAUSTED),
        ([REFUSED] * 6, 1, 6, BatchStopReason.ALL_REMAINING_INACCESSIBLE),
        ([*[REFUSED] * 4, VERIFIED, REFUSED], 1, 5, BatchStopReason.COMPLETE),
    ],
    ids=["tries", "ten minutes", "the first ones have no clock", "budget", "results", "all refused", "cards"],
)
def test_a_walk_that_may_read_three_says_what_ended_it(
    articles: list[str], seconds: float, tried: int, reason: BatchStopReason
) -> None:
    report, asked = walk(articles, reads=3, wanted=1, seconds=lambda rank: seconds)

    assert (asked, report.stop_reason) == (list(range(1, tried + 1)), reason)


def test_an_article_waiting_its_turn_past_the_first_ones_does_not_start_after_ten_minutes() -> None:
    """The third is let in at 400 seconds, and its turn comes at 800."""
    report, asked = walk([REFUSED] * 9, reads=2, seconds=lambda rank: 400)

    assert asked == [1, 2]
    assert report.stop_reason is BatchStopReason.TIME_LIMIT_REACHED


@pytest.mark.parametrize("slow", [0, 1], ids=["the even ranks end last", "the odd ranks end last"])
def test_with_two_cuts_at_once_the_same_articles_are_tried_whichever_ends_first(slow: int) -> None:
    """The third place is open while the 5th and the 6th could each fill it, so the 6th waits for the 5th."""
    articles = [NO_SUPPORT, REFUSED, NO_SUPPORT, REFUSED, NO_SUPPORT, NO_SUPPORT, NO_SUPPORT]

    report, asked = walk(articles, reads=3, concurrency=2, seconds=lambda rank: 50 if rank % 2 == slow else 1)

    assert sorted(asked) == [1, 2, 3, 4, 5]
    assert [entry.rank for entry in report.entries if entry.took_a_place] == [1, 3, 5]


def test_a_walk_with_no_limits_tries_every_result_it_is_given_however_long_it_takes() -> None:
    """What `daily --auto-cut` and the web's cut ask for: short texts are nothing to it either."""
    articles = [NO_SUPPORT, SHORT_NO_SUPPORT] * 15

    report, asked = walk(articles, reads=None, wanted=1, seconds=lambda rank: 100)

    assert asked == list(range(1, 31))
    assert (report.stop_reason, report.limits, report.short_texts) == (
        BatchStopReason.CANDIDATES_EXHAUSTED,
        None,
        0,
    )
