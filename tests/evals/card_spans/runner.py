"""Cutting each golden card with the platform's own `CardService` and scoring it (v1-e09-t03).

Each distinct card (:class:`~tests.evals.card_spans.corpus.CardGroup`) is cut as `debate-research cut`
cuts one: the production `CardSelector` behind the fail-closed structured-output guard asks
`card.select` and `card.markup`, `CardService` extracts the evidence from the snapshot at the model's
offsets, maps the marks onto the card and verifies it. The stores are in memory, filled from the case's
local snapshot copy after its digests are checked, so nothing is written to any data directory.

Then the harness checks the card itself, apart from the code that cut it: the evidence must be the
snapshot's characters at the model's offsets, code point for code point, every span must lie inside
it, and a fresh verification may give no reason but the team's unverified cite
(:func:`~tests.evals.card_spans.metrics.evidence_problems`). `card_seam` is the test seam for ac3: it
may change the card after the cut and before these checks.

A `card.select` version that reads the card's type (`card.select` 1.4.0 on, v1-e09-t17) is given each
card's: the coach's, from the card types file, passed by the entry script. `CardService` does not carry
a type yet, so the selector the harness wraps gives it to the call.

An answer that says its evidence does not support the need makes no card (v1-e09-t70): the card is counted
as refused, with that reason and no score. `cuts_unsupported_needs` cuts one from it anyway, as every run
before that rule did, so an older report still reproduces.

A card whose markup was refused scores 0, and its selection, the one the card was cut from, is counted by
itself as well (v1-e09-t38).

The router is given whole: replay over the local cassette folder, or the recording router the entry
script builds. Every call it answers is counted, with its tokens, and priced from
`config/model_pricing.yaml` when the model has a price.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from pydantic import BaseModel
from tests.evals.card_spans.corpus import TOOL_CUT, CardGroup, GoldenCase, SetupError, load_text
from tests.evals.card_spans.metrics import ModelMarks, Range, count_case, evidence_problems, snapshots
from tests.evals.card_spans.report import UNSUPPORTED_NEED, CardResult
from tests.evals.card_spans.split import in_split

from debate_core.application.card_selection import (
    CARD_MARKUP_VERSION,
    CARD_SELECT_VERSION,
    CardSelector,
    MarkupOutcome,
    snaps_selection,
)
from debate_core.application.card_service import CardService
from debate_core.application.card_types import (
    CardFailureReason,
    CutRequest,
    CutResult,
    EvidenceDoesNotSupportNeed,
)
from debate_core.application.citation_service import CitationService
from debate_core.application.errors import InvalidModelOutput
from debate_core.application.evidence_verifier import EvidenceVerifier
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import (
    REPAIR_PROMPT_ID,
    REPAIR_PROMPT_VERSION,
    StructuredOutputGuard,
    repaired_prompt_id,
)
from debate_core.domain import AccessStatus, Article, Card, ProvenanceMode, SourceSnapshot, SpanStyle
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    RerankResponse,
    TaskClass,
)
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.paragraph_edges import cut_partway_through_a_paragraph
from debate_core.evidence.selection_contract import (
    CARD_SELECT_AGAIN_PROMPT_ID,
    CardSelection,
    GeneratedCardMarkup,
    GeneratedCardSelection,
    NeedAlignment,
    SecondAnswer,
    SecondSelection,
)
from debate_core.evidence.word_edges import boundaries_inside_words
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.usage import ModelPricing
from debate_core.testing.fakes.card_edit_log import InMemoryCardEditLog
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.persistence import (
    InMemoryArticleRepository,
    InMemoryCardRepository,
    InMemorySnapshotStore,
)

__all__ = [
    "CallRecord",
    "CardRun",
    "CardSeam",
    "CountingRouter",
    "ModelAnswer",
    "PromptVersions",
    "UnderlineShare",
    "carried_schema",
    "cost_of",
    "known_sum",
    "run_groups",
    "select_groups",
    "snapshot_in_memory",
]

CardSeam = Callable[[CardGroup, Card], Card]
"""Changes a cut card before the harness checks it: the test seam ac3's injected fixture goes through."""

OWNER_ID: Final = "00000000000000000000000001"
"""The owner every golden card is cut for: the CLI's one local owner (`LOCAL_OWNER_ID`)."""

SECOND_QUESTION_REFUSED: Final = (
    "the budget or the provider refused a card's second question, so nothing is scored: record again "
    "into the same --cassettes root, which keeps every answer given so far"
)

_REFUSALS: Final = frozenset({CardFailureReason.MODEL_OUTPUT_INVALID})


@dataclass(frozen=True)
class PromptVersions:
    """The prompt versions a run cuts with (v1-e09-t09): by default, the ones production is pinned to."""

    select: str = CARD_SELECT_VERSION
    markup: str = CARD_MARKUP_VERSION
    repair: str = REPAIR_PROMPT_VERSION
    extend: str | None = None
    """The `card.extend` version each cut is given a second look with (v1-e09-t46); None, as production
    is, gives none."""
    trim: str | None = None
    """The `card.trim` version each joined cut is asked about (v1-e09-t56); None, as production is, asks
    nothing."""
    mark_again: str | None = None
    """The `card.mark_again` version a cut with every word underlined is asked about once more
    (v1-e09-t58); None, as production is, asks nothing."""
    select_again: str | None = None
    """The `card.select_again` version a cut whose passages lie far apart is asked about once more
    (v1-e09-t73); None, as production is, asks nothing."""


@dataclass(frozen=True)
class CallRecord:
    """One call the router answered: its prompt, the model that answered, and the tokens."""

    prompt_id: str
    model_id: str | None
    input_tokens: int | None
    output_tokens: int | None
    repaired: str | None = None
    """For a `model.repair` call, the prompt it repairs: its route is the repair's when it has one
    (v1-e09-t16)."""
    effort: str | None = None
    """The effort the answer was given at, as its route reports it; `None` for a refused answer, which
    names no route, and for a route that sets none."""
    repair_schema: str | None = None
    """For a `model.repair` call, the SHA-256 of the answer schema it carried, its `json_schema` variable
    as sent (v1-e09-t23): the schema is part of the repair's cassette key, so a report records it."""


def carried_schema(prompt: ModelPrompt) -> str | None:
    """The SHA-256 of the answer schema a `model.repair` call carries, its `json_schema` variable exactly
    as sent; `None` for any other call (v1-e09-t23)."""
    if prompt.prompt_id != REPAIR_PROMPT_ID:
        return None
    schema = prompt.variables.get("json_schema")
    return hashlib.sha256(schema.encode("utf-8")).hexdigest() if isinstance(schema, str) else None


class CountingRouter:
    """Passes every call to `inner` and records it, a refused answer's included."""

    def __init__(self, inner: ModelRouter) -> None:
        self.inner = inner
        self.calls: list[CallRecord] = []
        self.selections: list[CardSelection] = []
        """Every selection a model answered and the guard's schema accepted, as answered: before any snap.
        A `card.select_again` answer is not among them."""
        self.second_selections: list[CardSelection] = []
        """The same for `card.select_again` (v1-e09-t73)."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        try:
            response = await self.inner.generate_structured(task_class, prompt, schema, params)
        except InvalidModelOutput as refused:
            usage = refused.usage
            self.calls.append(
                CallRecord(
                    prompt.prompt_id,
                    refused.model_id,
                    usage.input_tokens if usage is not None else None,
                    usage.output_tokens if usage is not None else None,
                    repaired=repaired_prompt_id(prompt),
                    repair_schema=carried_schema(prompt),
                )
            )
            raise
        self.calls.append(
            CallRecord(
                prompt.prompt_id,
                response.route.model_id,
                response.usage.input_tokens,
                response.usage.output_tokens,
                repaired=repaired_prompt_id(prompt),
                effort=None if response.route.effort is None else response.route.effort.value,
                repair_schema=carried_schema(prompt),
            )
        )
        if isinstance(response.output, CardSelection):
            again = CARD_SELECT_AGAIN_PROMPT_ID in (prompt.prompt_id, repaired_prompt_id(prompt))
            (self.second_selections if again else self.selections).append(response.output)
        return response

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self.inner.embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self.inner.rerank(query, documents)


class _RecordingSelector:
    """The production selector, keeping its answers so the harness can score them, and giving each
    selection the card's type when the run has one.

    With `cuts_unsupported_needs`, `CardService` is shown an answer that does not support the need as one
    that does in part, so it cuts the card. The answer kept, scored and marked up is the model's own.
    """

    def __init__(
        self, inner: CardSelector, card_type: CardType | None = None, *, cuts_unsupported_needs: bool = False
    ) -> None:
        self.inner = inner
        self.card_type = card_type
        self.cuts_unsupported_needs = cuts_unsupported_needs
        self.selected: GeneratedCardSelection | None = None
        self.marked: GeneratedCardMarkup | None = None
        self.outcome: MarkupOutcome | None = None

    async def select(
        self, loaded: LoadedSnapshot, research_need: str, card_type: CardType | None = None
    ) -> GeneratedCardSelection:
        """Selects with the run's type for the card: the harness's requests carry none of their own."""
        assert card_type is None, "the harness gives the type here, never in its cut requests"
        self.selected = await self.inner.select(loaded, research_need, self.card_type)
        tag = self.selected.selection.tag
        if tag.need_alignment is not NeedAlignment.TANGENTIAL or not self.cuts_unsupported_needs:
            return self.selected
        partly = tag.evolve(need_alignment=NeedAlignment.PARTIAL)
        return self.selected.evolve(selection=self.selected.selection.evolve(tag=partly))

    async def mark_up(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> GeneratedCardMarkup:
        assert self.selected is not None and self.selected.snapshot_id == selected.snapshot_id
        self.outcome = await self.inner.mark_up_measured(loaded, self.selected, research_need)
        self.marked = self.outcome.generated
        return self.marked


@dataclass(frozen=True)
class ModelAnswer:
    """What the model said, for the local detail file only: offsets and its own words. Never committed."""

    passages: tuple[Range, ...] = ()
    underline: tuple[Range, ...] = ()
    highlight: tuple[Range, ...] = ()
    tag: str | None = None
    argument_role: str | None = None
    need_alignment: str | None = None
    select_rationale: str | None = None
    markup_rationale: str | None = None


@dataclass
class CardRun:
    """One card's run: its result for the report, and what the detail folder and the coach's DOCX need."""

    group: CardGroup
    result: CardResult
    answer: ModelAnswer
    card: Card | None
    """None when no card was made, because the answer does not support the need (v1-e09-t70)."""
    snapshot: SourceSnapshot
    verifier_codes: tuple[str, ...] = field(default=())
    snap_moved_boundaries: int = 0
    """How many passage starts and ends the selection snap moved to a word's edge (v1-e09-t09); the move
    to the paragraphs' edges after it (v1-e09-t25) is not counted."""
    cut_partway: bool = False
    """Whether the card was cut partway through a paragraph, as `CardSelector` cuts none since v1-e09-t25."""
    several_passages: bool = False
    """Whether the card was cut as several passages, as `CardSelector` cuts none since v1-e09-t43."""
    passages_answered: int = 0
    """How many passages the kept selection answer named, before `CardSelector` joined them (v1-e09-t49); 0
    for a card with no selection."""
    characters_joined: int = 0
    """How many of the source's characters the join added between those passages (v1-e09-t49)."""
    underline_share: UnderlineShare | None = None
    """The markup answer's first and kept underline share, from `card.markup` 1.3.0 (v1-e09-t13)."""


@dataclass(frozen=True)
class UnderlineShare:
    """One card's underline shares, for the local detail file only (the PM's ruling Q1, v1-e09-t13)."""

    first: float | None
    """The first markup answer's share of the selection's words underlined."""
    kept: float | None
    """The kept answer's share: the corrective re-prompt's when it was nearer 25-60%."""
    reprompted: bool
    """Whether `card.markup` was asked a second time."""


def select_groups(groups: Sequence[CardGroup], splits: Mapping[str, str], chosen: str) -> list[CardGroup]:
    """The cards `chosen` (`dev`, `held-out` or `all`) runs; a card's split is its first case's."""
    return [group for group in groups if in_split(splits[group.first.case_id], chosen)]


def _moment(case: GoldenCase) -> datetime:
    return datetime.fromisoformat(case.record.fetched_on).replace(tzinfo=UTC)


def _snapshot_record(case: GoldenCase, number: int) -> SourceSnapshot:
    record = case.record
    moment = _moment(case)
    return SourceSnapshot(
        snapshot_id=SequentialIdGenerator("SNAP", start=number).new_id(),
        owner_id=None,
        organization_id=None,
        article_id=SequentialIdGenerator("ART", start=number).new_id(),
        canonical_url=record.canonical_url,
        retrieved_at=moment,
        access_status=AccessStatus(record.access_status),
        provenance_mode=ProvenanceMode(record.provenance_mode),
        raw_blob_key=record.raw_sha256,
        normalized_blob_key=record.normalized_document_sha256,
        sha256=record.raw_sha256,
        normalized_text_hash=record.normalized_text_sha256,
        extractor_version=record.extractor_version,
        normalizer_version=record.normalizer_version,
        content_type=record.content_type,
        byte_size=record.raw_byte_size,
        created_at=moment,
        updated_at=moment,
    )


def _answer(
    text: Any, selected: GeneratedCardSelection | None, marked: GeneratedCardMarkup | None
) -> ModelAnswer:
    if selected is None:
        return ModelAnswer()
    numbered = NumberedSnapshot(text)
    selection = selected.selection
    passages = tuple((part.start, part.end) for part in numbered.evidence_selection(selection).parts)
    underline: tuple[Range, ...] = ()
    highlight: tuple[Range, ...] = ()
    if marked is not None:
        spans = numbered.markup_spans(marked.markup)
        underline = tuple((span.start, span.end) for span in spans if span.style is SpanStyle.UNDERLINE)
        highlight = tuple((span.start, span.end) for span in spans if span.style is SpanStyle.HIGHLIGHT)
    return ModelAnswer(
        passages=passages,
        underline=underline,
        highlight=highlight,
        tag=selection.tag.text,
        argument_role=selection.tag.argument_role.value,
        need_alignment=selection.tag.need_alignment.value,
        select_rationale=selection.rationale,
        markup_rationale=marked.markup.rationale if marked is not None else None,
    )


def known_sum[NumberT: (int, float)](values: Sequence[NumberT | None]) -> NumberT | None:
    """The sum, or None when any value is unknown."""
    return None if any(value is None for value in values) else sum(value or 0 for value in values)  # type: ignore[return-value]


def cost_of(calls: Sequence[CallRecord], pricing: ModelPricing | None) -> float | None:
    total = 0.0
    for call in calls:
        price = pricing.price_for(call.model_id) if pricing is not None and call.model_id else None
        if (
            price is None
            or price.input_usd_per_1k_tokens is None
            or price.output_usd_per_1k_tokens is None
            or call.input_tokens is None
            or call.output_tokens is None
        ):
            return None
        total += (
            call.input_tokens * price.input_usd_per_1k_tokens
            + call.output_tokens * price.output_usd_per_1k_tokens
        ) / 1000
    return total


async def snapshot_in_memory(
    case: GoldenCase, number: int, folder: Path, ids: SequentialIdGenerator
) -> tuple[SourceSnapshot, InMemoryArticleRepository, SnapshotService]:
    """The case's article and snapshot, from its local copy, in stores that write to no data directory."""
    snapshot = _snapshot_record(case, number)
    articles = InMemoryArticleRepository()
    blobs = InMemorySnapshotStore()
    await articles.save(
        Article(article_id=snapshot.article_id, canonical_url=case.record.canonical_url, title=case.case_id)
    )
    await articles.save_snapshot(snapshot)
    await blobs.put((folder / snapshots.RAW_NAME).read_bytes())
    await blobs.put((folder / snapshots.NORMALIZED_NAME).read_bytes())
    return snapshot, articles, SnapshotService(blobs=blobs, clock=FixedClock(_moment(case)), id_generator=ids)


async def _cut(
    group: CardGroup,
    number: int,
    split: str,
    *,
    router: CountingRouter,
    registry: PromptRegistry,
    snapshot_folder: Path,
    pricing: ModelPricing | None,
    card_seam: CardSeam | None,
    versions: PromptVersions,
    card_type: CardType | None = None,
    whole_sentences: bool = False,
    shortens_explanations: bool = True,
    cuts_unsupported_needs: bool = False,
) -> CardRun:
    case = group.first
    text = load_text(case, snapshot_folder)
    clock = FixedClock(_moment(case))
    ids = SequentialIdGenerator("CARD", start=number * 1000)
    snapshot, articles, snapshot_service = await snapshot_in_memory(
        case, number, snapshot_folder / case.case_id, ids
    )
    verifier = EvidenceVerifier(articles=articles, snapshots=snapshot_service, clock=clock)
    guard = StructuredOutputGuard(router, registry, repair_prompt_version=versions.repair)
    selector = _RecordingSelector(
        CardSelector(
            guard,
            select_version=versions.select,
            markup_version=versions.markup,
            extend_version=versions.extend,
            whole_sentences=whole_sentences,
            trim_version=versions.trim,
            mark_again_version=versions.mark_again,
            select_again_version=versions.select_again,
            shortens_explanations=shortens_explanations,
        ),
        card_type,
        cuts_unsupported_needs=cuts_unsupported_needs,
    )
    first_selection = len(router.selections)
    service = CardService(
        articles=articles,
        snapshots=snapshot_service,
        selector=selector,
        citations=CitationService(
            articles=articles, snapshots=snapshot_service, edit_log=InMemoryCardEditLog()
        ),
        verifier=verifier,
        cards=InMemoryCardRepository(),
        clock=clock,
        id_generator=ids,
    )
    first_call = len(router.calls)
    card: Card | None = None
    verifier_codes: tuple[str, ...] = ()
    try:
        cut = await service.cut_card(
            CutRequest(snapshot_id=snapshot.snapshot_id, need=case.research_need, owner_id=OWNER_ID)
        )
    except EvidenceDoesNotSupportNeed:
        refused = (UNSUPPORTED_NEED,)
    else:
        card = card_seam(group, cut.card) if card_seam is not None else cut.card
        verification = await verifier.verify(card)
        verifier_codes = tuple(reason.code.value for reason in verification.reasons)
        refused = _refusals(cut)
    calls = router.calls[first_call:]
    answer = _answer(text, selector.selected, selector.marked)
    answered = router.selections[first_selection:]
    second_selection = _second_selection(selector.selected)
    if second_selection is SecondSelection.KEPT:
        answered = router.second_selections[-1:]
    numbered = NumberedSnapshot(text)
    snap_moved = (
        boundaries_inside_words(answered[-1], numbered)
        if answered and selector.selected is not None and snaps_selection(versions.select)
        else 0
    )
    cut_partway = selector.selected is not None and cut_partway_through_a_paragraph(
        selector.selected.selection, numbered
    )
    marks = (
        None
        if refused or selector.selected is None or selector.marked is None
        else ModelMarks(answer.passages, answer.underline, answer.highlight, answer.need_alignment or "")
    )
    problems = (
        ()
        if card is None
        else evidence_problems(
            text.text,
            answer.passages,
            card.evidence_text,
            [(span.start_offset, span.end_offset) for span in card.spans],
            verifier_codes,
            refused=bool(refused),
        )
    )
    # Evidence with no marks scored: the selection was cut, and only its markup was refused (v1-e09-t38). A
    # refused selection cuts no evidence, and one that does not support the need makes no card.
    selection_alone = (
        count_case(text.text, case.coach, ModelMarks(answer.passages, (), (), ""))
        if marks is None and card is not None and card.evidence_text
        else None
    )
    result = CardResult(
        case_ids=group.case_ids,
        event=case.event,
        source_type=case.source_type,
        split=split,
        counts=count_case(text.text, case.coach, marks),
        refused=refused,
        unsupported=problems,
        evidence_characters=0 if card is None else len(card.evidence_text),
        need_alignment=answer.need_alignment,
        calls=len(calls),
        repairs=sum(1 for call in calls if call.prompt_id == REPAIR_PROMPT_ID),
        input_tokens=known_sum([call.input_tokens for call in calls]),
        output_tokens=known_sum([call.output_tokens for call in calls]),
        cost_usd=cost_of(calls, pricing),
        tool_cut=case.selection_origin == TOOL_CUT,
        explanations_shortened=sum(
            kept is not None and kept.rationale_shortened_from is not None
            for kept in (selector.selected, selector.marked)
        ),
        second_selection=None if second_selection is None else second_selection.value,
        selection_alone=selection_alone,
        **_every_word(selector.marked),
    )
    return CardRun(
        group=group,
        result=result,
        answer=answer,
        card=card,
        snapshot=snapshot,
        verifier_codes=verifier_codes,
        snap_moved_boundaries=snap_moved,
        cut_partway=cut_partway,
        several_passages=selector.selected is not None and len(selector.selected.selection.passages) > 1,
        passages_answered=len(answered[-1].passages) if answered and selector.selected is not None else 0,
        characters_joined=0 if selector.selected is None else selector.selected.characters_joined,
        underline_share=_underline_share(selector.outcome),
    )


def _refusals(cut: CutResult) -> tuple[str, ...]:
    """Why the model's answers made no scored card, when one of them was refused."""
    return tuple(
        dict.fromkeys(
            failure.reason.value
            for failure in cut.reasons
            if failure.reason in _REFUSALS
            or (failure.reason is CardFailureReason.SPAN_MISMATCH and failure.verifier_code is None)
        )
    )


def _second_selection(selected: GeneratedCardSelection | None) -> SecondSelection | None:
    """What became of the question a cut of far-apart passages was asked (v1-e09-t73); None unasked.

    One the budget or the provider refused is no answer to score, as for :func:`_every_word`.
    """
    again = None if selected is None or selected.selected_again is None else selected.selected_again.second
    if again is SecondSelection.NOT_GIVEN:
        raise SetupError(SECOND_QUESTION_REFUSED)
    return again


def _every_word(marked: GeneratedCardMarkup | None) -> dict[str, Any]:
    """What a card's result says of the check for every word underlined (v1-e09-t58): nothing without one.

    A second question the budget or the provider refused is no answer to score: `cut` delivers the first,
    and a recording stops, since a report of it would say what no model did.
    """
    if marked is None:
        return {}
    second = None if marked.marked_again is None else marked.marked_again.second
    if second is SecondAnswer.NOT_GIVEN:
        raise SetupError(SECOND_QUESTION_REFUSED)
    return {
        "second_answer": None if second is None else second.value,
        "every_word_underlined": marked.every_word_underlined,
        "whole_sentences_left_off": marked.whole_sentences_left_off,
    }


def _underline_share(outcome: MarkupOutcome | None) -> UnderlineShare | None:
    """The shares a markup answer was measured at, or None for a version that measures none."""
    if outcome is None or (outcome.first_share is None and not outcome.reprompted):
        return None
    return UnderlineShare(first=outcome.first_share, kept=outcome.kept_share, reprompted=outcome.reprompted)


async def run_groups(
    groups: Sequence[CardGroup],
    splits: Mapping[str, str],
    *,
    router: ModelRouter,
    registry: PromptRegistry,
    snapshot_folder: Path,
    pricing: ModelPricing | None = None,
    card_seam: CardSeam | None = None,
    versions: PromptVersions | None = None,
    card_types: Mapping[tuple[str, ...], CardType] | None = None,
    whole_sentences: bool = False,
    shortens_explanations: bool = True,
    cuts_unsupported_needs: bool = False,
) -> tuple[list[CardRun], list[CallRecord]]:
    """Cut and score every card in `groups`, one at a time; the runs, and every call made.

    `versions` are the `card.select`, `card.markup` and `model.repair` versions the cut asks for: by
    default the ones `CardSelector` and the guard are pinned to, which are what `cut` runs.
    `card_types` gives each card, by its case IDs, the type its selection is given; a card it does not
    name, or every card when it is None, is given none. `whole_sentences` grows each accepted answer's
    underlining to whole sentences (v1-e09-t45). `shortens_explanations`, off, repairs an answer whose
    only fault is a long explanation, as every run before v1-e09-t62 did. `cuts_unsupported_needs` cuts a
    card from an answer that does not support its need, as every run before v1-e09-t70 did.

    Raises :class:`~tests.evals.card_spans.corpus.SetupError` for a snapshot that is missing or whose
    digests differ, and lets the router's own errors through (an unrecorded call in replay, a budget
    refusal in record): the caller stops the run before any scoring is written.
    """
    for group in groups:
        load_text(group.first, snapshot_folder)
    counting = CountingRouter(router)
    runs = []
    for number, group in enumerate(groups, start=1):
        runs.append(
            await _cut(
                group,
                number,
                splits[group.first.case_id],
                router=counting,
                registry=registry,
                snapshot_folder=snapshot_folder,
                pricing=pricing,
                card_seam=card_seam,
                versions=versions or PromptVersions(),
                card_type=(card_types or {}).get(group.case_ids),
                whole_sentences=whole_sentences,
                shortens_explanations=shortens_explanations,
                cuts_unsupported_needs=cuts_unsupported_needs,
            )
        )
    return runs, counting.calls
