"""What became of a find's articles, and what each part of it took and cost (v1-e43-t02).

The walk and the counting are the real ones, and every article is made up: an :class:`Ending` says what its
fetch and its cut do. The seconds are virtual time's. That a real find's dollars are its command's own is
`test_find_counts_its_articles.py`'s and the worker's to show.
"""

from __future__ import annotations

import asyncio
import itertools
import re
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import date
from types import SimpleNamespace
from typing import Any, Final, cast

import pytest
from pydantic import BaseModel, ValidationError
from tests.fixtures.card.card_world import CardWorld, news_request
from tests.fixtures.card.every_page_router import EveryPageRouter

from debate_core.application.article_fetch import FetchReport, SnapshotSummary
from debate_core.application.article_service import InvalidSourceUrl
from debate_core.application.batch_cut_service import (
    BatchCandidate,
    BatchCutRequest,
    BatchCutService,
    BatchEntry,
    BatchEntryStatus,
    BatchNeed,
    BatchReport,
    BatchStopReason,
    NotAskedFor,
    ReadingLimits,
)
from debate_core.application.budget import BudgetExceededError
from debate_core.application.card_types import (
    CardFailureReason,
    CutRequest,
    CutResult,
    EvidenceDoesNotSupportNeed,
)
from debate_core.application.errors import DomainError, NotFound, OutOfTimeError, ProviderUnavailable
from debate_core.application.find_meter import (
    FindMeter,
    Measured,
    MeasuredModel,
    Work,
    cost_of_a_call,
    measuring,
    working_on,
)
from debate_core.application.find_stages import (
    READ_STAGES,
    ArticleCounts,
    ArticleStage,
    FindLine,
    ReadCount,
    count_articles,
    find_line,
    stage_of,
)
from debate_core.domain import AccessStatus, VerificationStatus
from debate_core.domain.model_contracts import ModelPrompt, TaskClass
from debate_core.retrieval.access import AccessEvidence, AccessThresholds
from debate_core.retrieval.extraction import DocumentKind, ExtractionError
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.virtual_time import run_in_virtual_time

WHOLE: Final = 2500
"""The shortest a whole article is in these finds."""
NEED: Final = BatchNeed(argument=None, need="a sentence", heading="a sentence")
MEASURED_TEXT: Final = AccessThresholds()


@dataclass(frozen=True)
class Ending:
    """One made-up article: how its fetch ends, and its cut when it was read."""

    status: AccessStatus = AccessStatus.ACCESSIBLE
    evidence: AccessEvidence = AccessEvidence()
    unreadable: DocumentKind | None = None
    fetch_raises: DomainError | None = None
    known: AccessStatus = AccessStatus.UNKNOWN
    cut_raises: DomainError | None = None
    card: VerificationStatus = VerificationStatus.VERIFIED
    reasons: tuple[CardFailureReason, ...] = ()
    extractor: str = "trafilatura/2.0.0"


def failed(evidence: AccessEvidence, unreadable: DocumentKind | None = None) -> Ending:
    return Ending(AccessStatus.ERROR, evidence, unreadable)


def unverified(*reasons: CardFailureReason) -> Ending:
    return Ending(card=VerificationStatus.UNVERIFIED, reasons=reasons)


UNREADABLE: Final = AccessEvidence(status_code=200, extraction_refusal="UnreadableDocument")
TOO_LITTLE: Final = AccessEvidence(status_code=200, extracted_characters=90, thresholds=MEASURED_TEXT)

NOT_OPENED: Final[dict[ArticleStage, Sequence[Ending]]] = {
    ArticleStage.KNOWN_CLOSED: [Ending(known=AccessStatus.PAYWALLED)],
    ArticleStage.PAYWALL: [Ending(AccessStatus.PAYWALLED)],
    ArticleStage.BLOCKED: [Ending(AccessStatus.BLOCKED)],
    ArticleStage.ROBOTS_RULE: [Ending(AccessStatus.ROBOTS_DISALLOWED)],
    ArticleStage.NOT_FOUND: [Ending(AccessStatus.NOT_FOUND)],
    ArticleStage.TYPE_NOT_READ: [Ending(AccessStatus.UNSUPPORTED_TYPE)],
    ArticleStage.NO_USABLE_ANSWER: [
        failed(AccessEvidence(status_code=503, fetch_error="http_status")),
        failed(AccessEvidence(status_code=503, fetch_error="http_status")),
        failed(AccessEvidence(status_code=429, fetch_error="http_status")),
        failed(AccessEvidence(fetch_error="timeout")),
        failed(AccessEvidence(status_code=200, extracted_characters=0)),
        failed(AccessEvidence(status_code=204)),
        failed(AccessEvidence(status_code=200, extraction_refusal="TooManyPages")),
        Ending(fetch_raises=InvalidSourceUrl("made up", "made up")),
        Ending(fetch_raises=OutOfTimeError("made up")),
    ],
    ArticleStage.TOO_LITTLE_TEXT: [failed(TOO_LITTLE)],
    ArticleStage.ARTICLE_IN_A_PDF: [failed(TOO_LITTLE.evolve(article_in_pdf=True))],
    ArticleStage.PDF_UNREADABLE: [failed(UNREADABLE, DocumentKind.PDF)],
    ArticleStage.MARKUP_REFUSED: [failed(UNREADABLE, DocumentKind.HTML)],
}
WHY_NO_USABLE_ANSWER: Final = {
    "empty": 1,
    "http_204": 1,
    "http_429": 1,
    "http_503": 2,
    "link_not_allowed": 1,
    "out_of_time": 1,
    "refused_too_many_pages": 1,
    "timeout": 1,
}
NO_MONEY: Final = BudgetExceededError(
    limit_name="per-run", limit_usd=0.05, spent_usd=0.04, ceiling_usd=0.02, model_id="a-model"
)
READ: Final[dict[ArticleStage, Sequence[Ending]]] = {
    ArticleStage.DOES_NOT_SUPPORT: [Ending(cut_raises=EvidenceDoesNotSupportNeed())],
    ArticleStage.MODEL_FAILED: [Ending(cut_raises=ProviderUnavailable("bedrock", "no answer"))],
    ArticleStage.OUT_OF_TIME: [Ending(cut_raises=OutOfTimeError("made up"))],
    ArticleStage.NO_CARD: [Ending(cut_raises=NotFound("snapshot", "made up"))],
    ArticleStage.ONLY_THE_CITE: [unverified(CardFailureReason.CITATION_UNVERIFIED)],
    ArticleStage.CARD_NOT_VERIFIED: [
        unverified(CardFailureReason.CITATION_UNVERIFIED, CardFailureReason.SPAN_MISMATCH),
        unverified(CardFailureReason.MODEL_OUTPUT_INVALID),
    ],
    ArticleStage.CARD_VERIFIED: [Ending(extractor="readability-lxml/0.8.4"), Ending(), Ending()],
    ArticleStage.MONEY_REFUSED: [Ending(cut_raises=NO_MONEY)],
}
"""The refused money is last, because it ends the walk."""


class MadeUp:
    """Both of the walk's ports over `endings`, by rank, with every saved text `characters` long."""

    def __init__(self, endings: Sequence[Ending], characters: int) -> None:
        self._endings = endings
        self._characters = characters

    async def retrieve(self, url: str) -> FetchReport:
        ending = self._endings[int(url) - 1]
        if ending.fetch_raises is not None:
            raise ending.fetch_raises
        read = ending.status is AccessStatus.ACCESSIBLE
        return FetchReport.model_construct(
            access_status=ending.status,
            reason="made up",
            evidence=ending.evidence,
            fetched=True,
            unreadable_document=ending.unreadable,
            text_characters=self._characters if read else None,
            snapshot=(
                SnapshotSummary.model_construct(snapshot_id=url, extractor_version=ending.extractor)
                if read
                else None
            ),
        )

    async def cut_card(self, request: CutRequest) -> CutResult:
        ending = self._endings[int(request.snapshot_id) - 1]
        if ending.cut_raises is not None:
            raise ending.cut_raises
        card = SimpleNamespace(verification_status=ending.card, card_id=request.snapshot_id)
        return cast(CutResult, SimpleNamespace(card=card, reason_codes=ending.reasons, reasons=()))


def walk(endings: Sequence[Ending], *, characters: int = WHOLE) -> BatchReport:
    ports = MadeUp(endings, characters)
    request = BatchCutRequest(
        candidates=[
            BatchCandidate(rank=rank, url=str(rank), title="made up", known_access=ending.known)
            for rank, ending in enumerate(endings, start=1)
        ],
        wanted=99,
        need=NEED,
        owner_id="0ST0DENT000000000000000001",
        limits=ReadingLimits(articles_read=99, short_text_characters=WHOLE),
    )
    return run_in_virtual_time(BatchCutService(fetching=ports, cutting=ports).cut(request))


def counted(report: BatchReport, *, found: int) -> ArticleCounts:
    counts = count_articles(report.entries, found=found, short_text_characters=WHOLE)
    assert counts is not None
    return counts


# ------------------------------------------------------------------------------------------------
# The stages
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("characters", [WHOLE, WHOLE - 1], ids=["whole", "short"])
def test_every_article_tried_is_counted_in_its_own_stage_and_as_the_walk_counts_it(characters: int) -> None:
    """Each of the 19 stages, and the figures v1-e43-t13 prints are these ones added up."""
    endings = [ending for made in (*NOT_OPENED.values(), *READ.values()) for ending in made]
    assert {*NOT_OPENED, *READ} == set(ArticleStage)
    report = walk([*endings, Ending(), Ending()], characters=characters)

    counts = counted(report, found=len(endings) + 2)

    short = characters < WHOLE
    assert counts.not_opened == {stage: len(made) for stage, made in NOT_OPENED.items()}
    assert counts.no_usable_answer == WHY_NO_USABLE_ANSWER
    assert counts.read == {
        stage: ReadCount(short=len(READ[stage])) if short else ReadCount(whole=len(READ[stage]))
        for stage in READ_STAGES
    }
    pages = sum(len(made) for made in READ.values())
    assert (counts.opened_in_full, counts.short_pages_read) == ((0, pages) if short else (pages, 0))
    assert (counts.found, counts.tried, counts.not_reached) == (len(endings) + 2, len(endings), 2)
    assert counts.tried_past_the_20th == len(endings) - 20
    assert counts.second_way_of_reading == 1

    assert report.stop_reason is BatchStopReason.BUDGET_EXCEEDED
    assert counts.tried == len(report.entries)
    assert sum(counts.not_opened.values()) == report.could_not_be_read
    too_short = counts.read[ArticleStage.DOES_NOT_SUPPORT].short
    assert too_short == report.short_texts == (1 if short else 0)
    assert counts.opened_in_full + counts.short_pages_read - too_short == report.articles_read


def test_an_article_refused_before_anyone_was_asked_for_it_was_not_reached() -> None:
    """A web cut's limits still give it an entry; one its clock stopped halfway was asked for."""
    halfway = NotAskedFor("made up")
    halfway.article_was_asked_for = True
    report = walk([Ending(), Ending(fetch_raises=NotAskedFor("made up")), Ending(fetch_raises=halfway)])

    counts = counted(report, found=5)

    assert len(report.entries) == 3
    assert (counts.tried, counts.not_reached) == (2, 3)
    assert counts.no_usable_answer == {"not_asked_for": 1}


def every_ending_there_is() -> list[BatchEntry]:
    """An entry for each access status, extraction refusal, entry status and failure in the code."""
    (closed,) = walk([Ending(known=AccessStatus.PAYWALLED)]).entries
    base = replace(closed, reasons=())
    reports = [
        FetchReport.model_construct(access_status=status, evidence=AccessEvidence(), unreadable_document=None)
        for status in AccessStatus
        if status not in (AccessStatus.ACCESSIBLE, AccessStatus.UNKNOWN)
    ] + [
        FetchReport.model_construct(
            access_status=AccessStatus.ERROR,
            evidence=AccessEvidence(status_code=200, extraction_refusal=refusal.__name__),
            unreadable_document=kind,
        )
        for refusal in ExtractionError.__subclasses__()
        for kind in DocumentKind
    ]
    read = replace(base, snapshot_id="1", reasons=("MADE_UP",))
    return [
        *(replace(base, fetch=report) for report in reports),
        replace(read, status=BatchEntryStatus.CUT),
        replace(read, status=BatchEntryStatus.BUDGET_EXCEEDED),
        *(
            replace(read, status=BatchEntryStatus.FAILED, failure=kind)
            for kind in DomainError.__subclasses__()
        ),
    ]


def test_no_ending_there_is_goes_without_a_stage() -> None:
    """A task that adds a status or a refusal and gives it no stage fails here, not in a find."""
    endings = every_ending_there_is()

    assert len({entry.failure for entry in endings}) > 10
    assert all(stage_of(entry) in ArticleStage for entry in endings)


def test_an_ending_with_no_stage_makes_the_counts_unknown_and_never_leaves_an_article_out() -> None:
    (entry,) = walk([Ending()]).entries
    unheard_of = replace(entry, status=BatchEntryStatus.SKIPPED)

    assert count_articles([entry, unheard_of], found=2, short_text_characters=WHOLE) is None
    line = line_of(None, None)
    assert (line.articles, line.seconds, line.usd, line.prompts) == ("not recorded",) * 4


def line_of(measured: Measured | None, command_usd: float | None) -> Any:
    line = find_line(
        command="find",
        day=date(2027, 1, 4),
        topic="a-topic",
        tool="1.10.0",
        ended="COMPLETE",
        articles=None,
        measured=measured,
        command_usd=command_usd,
    )
    assert line is not None
    return line


@pytest.mark.parametrize("words", ["a made up sentence", "https://made-up.example/1"], ids=["spaces", "link"])
def test_a_line_takes_no_code_with_a_space_or_a_link(words: str) -> None:
    """Every field that takes a code, so that no sentence, title or link ever reaches a line."""
    line = line_of(measured_find([0.25, 0.5]), 0.75).model_dump()
    FindLine.model_validate(line)
    for planted in (
        {"topic": words},
        {"tool": words},
        {"prompts": {words: ("1.0.0",)}},
        {"prompts": {"card.select": (words,)}},
        {"models": (words,)},
    ):
        with pytest.raises(ValidationError):
            FindLine.model_validate(line | planted)


# ------------------------------------------------------------------------------------------------
# The seconds and the dollars
# ------------------------------------------------------------------------------------------------


class Answer(BaseModel):
    ok: bool


class PricedModel(ScriptedModelRouter):
    """Answers after `seconds`, and records what each call cost, as a usage log does."""

    def __init__(self, costs: Sequence[float | None], seconds: float) -> None:
        super().__init__([Answer(ok=True)] * len(costs), model_id="a-model")
        self._costs = iter(costs)
        self._seconds = seconds

    async def generate_structured(self, *args: Any, **named: Any) -> Any:
        await asyncio.sleep(self._seconds)
        cost_of_a_call(next(self._costs))
        return await super().generate_structured(*args, **named)


def measured_find(costs: Sequence[float | None]) -> Measured:
    """Two cuts at once for 10 seconds, of which one then runs 10 more alone, after 5 with nothing on.

    Each opens for 4 seconds, then asks for its passage, or its passage's repair, and is checked after.
    """

    async def cut(router: MeasuredModel, prompt: ModelPrompt, more: float) -> None:
        with working_on(Work.OPENING):
            await asyncio.sleep(4)
        with working_on(Work.CHECKING):
            await router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, Answer)
            await asyncio.sleep(more)

    async def find() -> Measured | None:
        router = MeasuredModel(PricedModel(costs, seconds=6))
        with measuring(FindMeter(asyncio.get_running_loop().time)) as meter:
            await asyncio.sleep(5)
            async with asyncio.TaskGroup() as both:
                both.create_task(cut(router, ModelPrompt(prompt_id="card.select", prompt_version="1.1.0"), 0))
                repair = ModelPrompt(
                    prompt_id="model.repair",
                    prompt_version="1.0.0",
                    variables={"failed_prompt": "card.markup@2.0.0"},
                )
                both.create_task(cut(router, repair, 10))
            return meter.finished()

    measured = run_in_virtual_time(find())
    assert measured is not None
    return measured


def test_with_two_cuts_at_once_the_seconds_of_the_parts_add_up_to_the_time_that_passed() -> None:
    measured = measured_find([0.25, 0.5])

    spent = {work: seconds for work, seconds in measured.seconds.items() if seconds}
    assert spent == pytest.approx(
        {Work.REST: 5, Work.OPENING: 4, Work.CHOOSING: 3, Work.MARKING: 3, Work.CHECKING: 10}
    )
    assert sum(measured.seconds.values()) == pytest.approx(25)
    assert {work: usd for work, usd in measured.usd.items() if usd} == {
        Work.CHOOSING: 0.25,
        Work.MARKING: 0.5,
    }
    assert measured.prompts == {"card.select": ("1.1.0",), "model.repair": ("1.0.0",)}
    assert measured.models == ("a-model",)
    assert line_of(measured, 0.75).usd.command == 0.75


def test_a_call_with_no_known_price_makes_its_part_and_the_total_unknown_and_never_nothing() -> None:
    measured = measured_find([None, 0.5])

    usd = line_of(measured, 0.5).usd
    assert (usd.command, usd.parts[Work.CHOOSING], usd.parts[Work.MARKING]) == (None, None, 0.5)
    assert line_of(measured_find([0.25, 0.5]), 0.8).usd == "not recorded", "the parts are not the command's"


def test_the_time_a_cite_takes_is_the_cites_and_not_the_checkings() -> None:
    """The real card service, as the walk runs it: only the cite takes time here."""

    async def cut() -> Measured | None:
        world = CardWorld(EveryPageRouter())
        snapshot = (await world.add_page("news-article")).snapshot
        resolve = world.service.resolve

        async def slowly(*args: Any) -> Any:
            await asyncio.sleep(7)
            return await resolve(*args)

        request = news_request(snapshot.snapshot_id)
        with (
            pytest.MonkeyPatch.context() as patch,
            measuring(FindMeter(asyncio.get_running_loop().time)) as meter,
            working_on(Work.CHECKING),
        ):
            patch.setattr(world.service, "resolve", slowly)
            await world.card_service.cut_card(request)
            return meter.finished()

    measured = run_in_virtual_time(cut())

    assert measured is not None
    assert (measured.seconds[Work.CITE], measured.seconds[Work.CHECKING]) == (7, 0)


# ------------------------------------------------------------------------------------------------
# Measuring changes nothing
# ------------------------------------------------------------------------------------------------


SPAN_ID: Final = re.compile(r'"span_id":"\w+"')
"""Drawn at random for every cut, so it is no part of what must stay the same."""


def broken_clock() -> float:
    raise RuntimeError("made up")


def clock_that_breaks_once() -> Callable[[], float]:
    """It is right again long before the find ends, whose figures lack the moment it was not."""
    ticks = itertools.count()

    def read() -> float:
        now = next(ticks)
        return broken_clock() if now == 2 else float(now)

    return read


@pytest.mark.parametrize("clock", [broken_clock, clock_that_breaks_once()], ids=["always", "once"])
def test_a_find_is_the_same_measured_or_not_and_when_the_measuring_fails(clock: Callable[[], float]) -> None:
    """Real cuts, two at once: the same entries, cards, model calls and errors passed through."""

    def found(meter: FindMeter | None) -> tuple[list[Any], list[Any], list[Any]]:
        router = EveryPageRouter(tangential={2}, refuse={3: ProviderUnavailable("bedrock", "no answer")})
        world = CardWorld(MeasuredModel(router))

        class Pages:
            async def retrieve(self, url: str) -> FetchReport:
                snapshot = (await world.add_page(url)).snapshot
                return FetchReport.model_construct(
                    access_status=AccessStatus.ACCESSIBLE,
                    reason="read",
                    evidence=None,
                    fetched=True,
                    snapshot=SnapshotSummary.model_construct(
                        snapshot_id=snapshot.snapshot_id, extractor_version=snapshot.extractor_version
                    ),
                )

        names = ["news-article", "think-tank-report", "open-access-pdf", "government-press-release"]
        candidates = [BatchCandidate(rank=n, url=name, title=name) for n, name in enumerate(names, start=1)]
        request = BatchCutRequest(
            candidates=candidates, wanted=4, need=NEED, owner_id="0ST0DENT000000000000000001", concurrency=2
        )
        service = BatchCutService(fetching=Pages(), cutting=world.card_service)
        with measuring(meter) if meter is not None else nullcontext():
            report = run_in_virtual_time(service.cut(request))
        cards = [
            SPAN_ID.sub("a span's id", result.card.model_dump_json())
            for result in (*report.verified, *report.unverified)
        ]
        return list(report.entries), cards, router.prompts

    broken = FindMeter(clock)
    entries, cards, prompts = plain = found(None)

    assert found(FindMeter()) == plain
    assert found(broken) == plain
    assert broken.finished() is None
    assert [entry.verdict for entry in entries] == ["VERIFIED", "FAILED", "FAILED", "UNVERIFIED"]
    assert (len(cards), len(prompts)) == (2, 6)
