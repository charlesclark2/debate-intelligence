"""CardService.cut_card: a stored snapshot and a research need in, a persisted card and its verdict out.

Sections, as the spec's plan selects them: the request and result types; ``-k verified``, the
pipeline that cuts a VERIFIED card (ac1, ac4); ``-k "unverified or rejected"``, every failure saved
UNVERIFIED with its reason, one test per reason, and an inaccessible snapshot refused before any
model call (ac2, ac3).

Task v1-e06-t02. Everything is offline and synthetic: t04's pages, stored as ArticleService stores
them, and the fake router's hand-written answers under ``tests/fixtures/model_outputs/``
(``card_world.py``). Expected evidence and offsets are worked out by hand from t04's hand-written
paragraphs and written down (working agreement 6).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Final

import pytest
from pydantic import JsonValue
from tests.fixtures.card.card_world import (
    NEWS_ARGUMENT,
    NEWS_NEED,
    CardWorld,
    news_request,
    page_bytes,
    paragraphs_of,
    without_lines,
)

from debate_core.application.article_fetch import SOURCE_NOT_ACCESSIBLE_CODE
from debate_core.application.card_selection import CardSelector
from debate_core.application.card_service import failures_of
from debate_core.application.card_types import (
    CardFailure,
    CardFailureReason,
    CutRequest,
    CutResult,
    EvidenceDoesNotSupportNeed,
    NeedShortfall,
    SourceNotAccessibleError,
)
from debate_core.application.errors import (
    DomainError,
    NotFound,
    ProviderUnavailable,
    SnapshotIntegrityError,
    error_code_of,
)
from debate_core.application.snapshot_service import LoadedSnapshot
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import (
    AccessStatus,
    Article,
    ArticleIdentifiers,
    Card,
    CardSpan,
    ProvenanceMode,
    SpanPurpose,
    SpanStyle,
    VerificationStatus,
)
from debate_core.domain.card import DEFAULT_FORMAT_PROFILE
from debate_core.domain.model_contracts import ModelProvider, TaskClass
from debate_core.evidence.card_types import CardType
from debate_core.evidence.selection_contract import (
    GeneratedCardMarkup,
    GeneratedCardSelection,
    MarkupSpan,
    NeedAlignment,
    SelectedPassage,
)
from debate_core.evidence.verification_types import (
    REQUIRED_CHECKS,
    ReasonCode,
    VerificationCheck,
    VerificationReason,
    VerificationResult,
)
from debate_core.retrieval.passage_check import MissingText, PassageCheck, TextKind, Uncheckable
from debate_core.testing.fakes.model_router import ScriptedModelRouter

pytestmark = pytest.mark.anyio

STUDENT: Final = "0ST0DENT000000000000000001"
ARTICLE: Final = "0ART0000000000000000000001"
SNAPSHOT: Final = "0SNAP000000000000000000001"
WHEN: Final = datetime(2026, 10, 26, 15, 0, tzinfo=UTC)
NEWS_CANONICAL: Final = "https://www.dailymeridian.example/science/2026/09/14/mammoth-revival-years-away"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def world() -> CardWorld:
    return CardWorld()


# =============================================================================================
# The request and result types
# =============================================================================================


def test_a_request_refuses_a_need_that_says_nothing() -> None:
    with pytest.raises(ValueError, match="need"):
        CutRequest(snapshot_id=SNAPSHOT, need=" \n ", owner_id=STUDENT)


def test_a_request_refuses_a_blank_format_profile_name() -> None:
    with pytest.raises(ValueError, match="format profile"):
        CutRequest(snapshot_id=SNAPSHOT, need="A need", owner_id=STUDENT, format_profile=" ")


def test_a_request_names_the_default_format_profile_unless_told_another() -> None:
    assert CutRequest(snapshot_id=SNAPSHOT, need="A need", owner_id=STUDENT).format_profile == "team-default"
    assert DEFAULT_FORMAT_PROFILE == "team-default"


def test_a_request_with_an_argument_asks_the_model_for_the_need_within_that_argument() -> None:
    request = CutRequest(
        snapshot_id=SNAPSHOT,
        need="revival money is lost to living species",
        owner_id=STUDENT,
        argument="De-extinction DA",
    )

    assert request.research_need == "De-extinction DA: revival money is lost to living species"


def test_a_request_without_an_argument_asks_for_the_need_alone() -> None:
    request = CutRequest(snapshot_id=SNAPSHOT, need="revival money is lost", owner_id=STUDENT, argument="  ")

    assert request.research_need == "revival money is lost"


def blank_card(status: VerificationStatus = VerificationStatus.UNVERIFIED) -> Card:
    if status is VerificationStatus.UNVERIFIED:
        return Card(
            owner_id=STUDENT,
            article_id=ARTICLE,
            tag="A tag",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        )
    return Card(
        owner_id=STUDENT,
        article_id=ARTICLE,
        snapshot_id=SNAPSHOT,
        tag="A tag",
        evidence_text="abc",
        evidence_start_offset=0,
        evidence_end_offset=3,
        normalizer_version="evidence-normalizer-v1",
        spans=(CardSpan(start_offset=0, end_offset=3, style=SpanStyle.UNDERLINE),),
        verification_status=status,
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
    )


def verdict(card: Card, status: VerificationStatus) -> VerificationResult:
    verified = status is VerificationStatus.VERIFIED
    return VerificationResult(
        card_id=card.card_id,
        status=status,
        reasons=() if verified else (VerificationReason(ReasonCode.CARD_INCOMPLETE, "no evidence"),),
        checks_run=REQUIRED_CHECKS if verified else frozenset({VerificationCheck.CARD_COMPLETE}),
        verified_at=WHEN,
        verifier_version="evidence-verifier-v2",
        normalizer_version=card.normalizer_version,
        snapshot_id=card.snapshot_id,
    )


INCOMPLETE: Final = CardFailure(
    CardFailureReason.EVIDENCE_UNVERIFIED,
    "the card holds no evidence",
    verifier_code=ReasonCode.CARD_INCOMPLETE,
)


def test_a_result_whose_card_and_verdict_disagree_on_the_status_is_refused() -> None:
    verified = blank_card(VerificationStatus.VERIFIED)

    with pytest.raises(ValueError, match="status"):
        CutResult(
            card=verified.evolve(verification_status=VerificationStatus.UNVERIFIED),
            verification=verdict(verified, VerificationStatus.VERIFIED),
            metadata=(),
            reasons=(),
        )


def test_a_result_whose_verdict_is_about_another_card_is_refused() -> None:
    with pytest.raises(ValueError, match="card"):
        CutResult(
            card=blank_card(),
            verification=verdict(blank_card(), VerificationStatus.UNVERIFIED),
            metadata=(),
            reasons=(INCOMPLETE,),
        )


async def test_a_card_cannot_record_a_model_call_that_was_shown_another_snapshot(world: CardWorld) -> None:
    source = await world.add_page("news-article")
    card = (await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))).card
    elsewhere = card.generated_by[0].evolve(snapshot_ids=("0SNAP000000000000000000009",))

    with pytest.raises(ValueError, match="exactly the card's snapshot"):
        card.evolve(generated_by=(elsewhere,))
    with pytest.raises(ValueError, match="exactly the card's snapshot"):
        Card(
            owner_id=STUDENT,
            article_id=ARTICLE,
            tag="A tag",
            provenance_mode=card.provenance_mode,
            generated_by=card.generated_by,
        )


async def test_a_result_whose_metadata_is_not_its_cards_is_refused(world: CardWorld) -> None:
    source = await world.add_page("news-article")
    cut = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    with pytest.raises(ValueError, match="metadata"):
        CutResult(card=cut.card, verification=cut.verification, metadata=cut.metadata[:1], reasons=())


def test_an_unverified_result_has_to_say_why() -> None:
    card = blank_card()

    with pytest.raises(ValueError, match="reason"):
        CutResult(
            card=card, verification=verdict(card, VerificationStatus.UNVERIFIED), metadata=(), reasons=()
        )


def test_a_verified_result_cannot_carry_a_failure_reason() -> None:
    card = blank_card(VerificationStatus.VERIFIED)

    with pytest.raises(ValueError, match="reason"):
        CutResult(
            card=card,
            verification=verdict(card, VerificationStatus.VERIFIED),
            metadata=(),
            reasons=(INCOMPLETE,),
        )


def test_a_result_lists_its_reason_codes_once_each_in_order() -> None:
    card = blank_card()
    model = CardFailure(CardFailureReason.MODEL_OUTPUT_INVALID, "card.select@1.0.0 refused")
    result = CutResult(
        card=card,
        verification=verdict(card, VerificationStatus.UNVERIFIED),
        metadata=(),
        reasons=(model, INCOMPLETE, model),
    )

    assert result.reason_codes == ("MODEL_OUTPUT_INVALID", "EVIDENCE_UNVERIFIED")
    assert not result.is_verified


def test_a_citation_failure_names_the_fields_it_is_about_and_only_it_does() -> None:
    with pytest.raises(ValueError, match="field"):
        CardFailure(CardFailureReason.CITATION_UNVERIFIED, "required citation fields not verified")
    with pytest.raises(ValueError, match="field"):
        CardFailure(CardFailureReason.SPAN_MISMATCH, "the span is outside", fields=("authors",))
    with pytest.raises(ValueError, match="field"):
        CardFailure(CardFailureReason.CITATION_UNVERIFIED, "not verified", fields=("weather",))

    named = CardFailure(
        CardFailureReason.CITATION_UNVERIFIED, "not verified", fields=("authors", "published_at")
    )
    assert named.fields == ("authors", "published_at")


def test_the_typed_rejection_is_reported_under_the_fetch_commands_code() -> None:
    refused = SourceNotAccessibleError(SNAPSHOT, AccessStatus.PAYWALLED)

    assert isinstance(refused, DomainError)
    assert error_code_of(refused) == SOURCE_NOT_ACCESSIBLE_CODE == "SOURCE_NOT_ACCESSIBLE"
    assert (refused.snapshot_id, refused.access_status) == (SNAPSHOT, AccessStatus.PAYWALLED)
    assert str(refused) == f"snapshot {SNAPSHOT} is PAYWALLED, not ACCESSIBLE: no card is cut from it"


# =============================================================================================
# The pipeline: an accessible article is cut into a VERIFIED card (ac1, ac4)
# =============================================================================================

#: The news article (t04's hand-written paragraphs): P1 0-210, P2 212-420, P3 422-712, P4 714-889,
#: P5 891-1106. The committed answer names P2 0-108 and all of P3, snapshot 212-320 and 422-712. The
#: 102 characters between them, 320-422, are cut too (v1-e09-t43). Worked by hand from the paragraphs.
SEGMENT_ONE: Final = (
    "The delay follows two years of failed attempts to grow edited elephant embryos to term in surrogate "
    "animals."
)
BETWEEN: Final = (
    " The company said the setbacks were biological, not financial, and that its funding remained secure.\n\n"
)
SEGMENT_TWO: Final = (
    "Conservation biologists who have criticized the project said the timeline was never realistic. "
    "\u201cEvery year this slips, the money raised for it is money that did not go to elephants that are "
    "alive now,\u201d said Priya Ramaswamy, who studies elephant populations and was not involved in the "
    "work."
)
NEWS_TAG: Final = "Each delay in reviving the mammoth costs living elephants funding"

#: The marks, by hand, in evidence_text: P2 31-86 and 31-46 stay put (P2's passage starts at 0);
#: P3's 61-93, 119-199 and 146-199 move on by P2's 208 characters and the paragraph break's two.
NEWS_SPANS: Final = [
    (
        31,
        86,
        SpanStyle.UNDERLINE,
        SpanPurpose.WARRANT,
        "failed attempts to grow edited elephant embryos to term",
    ),
    (31, 46, SpanStyle.HIGHLIGHT, SpanPurpose.WARRANT, "failed attempts"),
    (271, 304, SpanStyle.UNDERLINE, SpanPurpose.CLAIM, "the timeline was never realistic."),
    (
        329,
        411,
        SpanStyle.UNDERLINE,
        SpanPurpose.IMPACT,
        "the money raised for it is money that did not go to elephants that are alive now,\u201d",
    ),
    (
        356,
        411,
        SpanStyle.HIGHLIGHT,
        SpanPurpose.IMPACT,
        "money that did not go to elephants that are alive now,\u201d",
    ),
]


async def test_an_accessible_article_is_cut_into_a_verified_card_whose_evidence_is_the_snapshot_slice(
    world: CardWorld,
) -> None:
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = result.card
    assert (result.is_verified, card.verification_status, result.reasons) == (
        True,
        VerificationStatus.VERIFIED,
        (),
    )
    assert card.evidence_text == SEGMENT_ONE + BETWEEN + SEGMENT_TWO
    text = source.normalized.text
    assert card.evidence_text == text[212:712]
    assert (card.evidence_start_offset, card.evidence_end_offset) == (212, 712)
    assert card.omitted_ranges == ()
    assert result.characters_joined == 102
    assert card.tag == NEWS_TAG


class PassageSpy:
    """A passage checker that keeps what it was asked and gives one answer, or fails."""

    def __init__(self, answer: PassageCheck | Exception) -> None:
        self.answer = answer
        self.asked: list[tuple[bytes, str | None, str, int, int]] = []

    def check(self, raw: bytes, *, content_type: str | None, text: str, start: int, end: int) -> PassageCheck:
        self.asked.append((raw, content_type, text, start, end))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


LACKING: Final = PassageCheck(missing=(MissingText(TextKind.BOX, 208, "Nobody on Mill Lane"),))


@pytest.mark.parametrize(
    ("answer", "said"),
    [
        (LACKING, LACKING),
        (RuntimeError("a page's words"), PassageCheck(uncheckable=Uncheckable.PAGE_UNREADABLE)),
    ],
    ids=["text is missing", "the check fails"],
)
async def test_a_cards_passage_is_compared_with_its_stored_page_and_nothing_else_about_it_changes(
    answer: PassageCheck | Exception, said: PassageCheck, caplog: pytest.LogCaptureFixture
) -> None:
    plain, spy = CardWorld(), PassageSpy(answer)
    checked = CardWorld(passages=spy)
    results: list[CutResult] = []
    for world in (plain, checked):
        source = await world.add_page("news-article")
        results.append(await world.card_service.cut_card(news_request(source.snapshot.snapshot_id)))

    assert [result.passage for result in results] == [None, said]
    ids = {"spans": {"__all__": {"span_id"}}}
    saved = [await world.cards.get(results[0].card.card_id) for world in (plain, checked)]
    assert saved[0].model_dump(exclude=ids) == saved[1].model_dump(exclude=ids)
    assert (results[1].verification, results[1].reasons) == (results[0].verification, results[0].reasons)
    assert spy.asked == [
        (source.raw_bytes, source.snapshot.content_type, source.normalized.text, 212, 712),
    ]
    assert "a page's words" not in caplog.text


async def test_the_verified_card_carries_its_snapshot_spans_and_cite(world: CardWorld) -> None:
    source = await world.add_page("news-article")
    article = await world.articles.get(source.snapshot.article_id)

    card = (await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))).card

    snapshot = source.snapshot
    assert (card.snapshot_id, card.normalized_text_hash, card.normalizer_version) == (
        snapshot.snapshot_id,
        snapshot.normalized_text_hash,
        snapshot.normalizer_version,
    )
    assert (card.article_id, card.owner_id, card.provenance_mode) == (
        article.article_id,
        STUDENT,
        ProvenanceMode.PUBLISHER_RETRIEVED,
    )
    assert [
        (
            span.start_offset,
            span.end_offset,
            span.style,
            span.purpose,
            card.evidence_text[span.start_offset : span.end_offset],
        )
        for span in sorted(
            card.spans, key=lambda span: (span.start_offset, span.style != SpanStyle.UNDERLINE)
        )
    ] == NEWS_SPANS
    assert card.citation == (await world.service.resolve(article, source)).citation
    assert card.citation.is_fully_verified
    assert card.citation.authors.value == ("Dana Whitfield",)


async def test_the_verified_card_is_saved_once_at_revision_one(world: CardWorld) -> None:
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    stored = await world.cards.get(result.card.card_id)
    assert stored == result.card
    assert stored.revision == 1
    assert [card.card_id for card in (await world.cards.list_by_article(stored.article_id)).items] == [
        stored.card_id
    ]


async def test_the_verified_card_records_the_model_prompt_and_parameters_of_both_calls(
    world: CardWorld,
) -> None:
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    stored = await world.cards.get(result.card.card_id)
    assert stored.generated_by == result.metadata
    assert [(m.prompt_id, m.prompt_version) for m in stored.generated_by] == [
        ("card.select", "1.1.0"),
        ("card.markup", "2.0.0"),
    ]
    for metadata in stored.generated_by:
        assert metadata.model_id == "fake-fixture-model"
        assert metadata.route.provider is ModelProvider.FAKE
        assert metadata.route.task_class is TaskClass.COMPLEX_REASONING
        assert metadata.temperature is None  # nothing was sent, so the route's default applied
        assert metadata.snapshot_ids == (source.snapshot.snapshot_id,)
        assert metadata.retrieval_ids == ()
        assert metadata.repair_attempted is False
    assert stored.format_profile == "team-default"


async def test_re_verifying_a_saved_verified_card_reproduces_its_status(world: CardWorld) -> None:
    source = await world.add_page("news-article")
    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    again = await world.verifier.verify(await world.cards.get(result.card.card_id))

    assert again.status is result.verification.status is VerificationStatus.VERIFIED
    assert again.reasons == result.verification.reasons == ()


async def test_the_verified_card_keeps_the_format_profile_it_was_cut_for(world: CardWorld) -> None:
    source = await world.add_page("news-article")
    request = news_request(source.snapshot.snapshot_id)

    result = await world.card_service.cut_card(
        CutRequest(
            snapshot_id=request.snapshot_id,
            need=request.need,
            owner_id=STUDENT,
            argument=request.argument,
            format_profile="camp-condensed",
        )
    )

    assert result.is_verified
    assert (await world.cards.get(result.card.card_id)).format_profile == "camp-condensed"


async def test_the_model_is_asked_for_the_need_within_its_argument_before_a_verified_card_is_cut(
    world: CardWorld,
) -> None:
    source = await world.add_page("news-article")

    await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert [prompt.prompt_id for prompt in world.router.calls] == ["card.select", "card.markup"]
    assert world.router.calls[0].variables["research_need"] == f"{NEWS_ARGUMENT}: {NEWS_NEED}"
    assert str(world.router.calls[0].variables["numbered_snapshot"]).startswith("[P1] A private laboratory")


class CardTypeSpy:
    """The production selector, keeping the card type each selection was asked with (v1-e09-t17)."""

    def __init__(self, inner: CardSelector) -> None:
        self.inner = inner
        self.card_types: list[CardType | None] = []

    async def select(
        self, loaded: LoadedSnapshot, research_need: str, card_type: CardType | None = None
    ) -> GeneratedCardSelection:
        self.card_types.append(card_type)
        return await self.inner.select(loaded, research_need, card_type)

    async def mark_up(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> GeneratedCardMarkup:
        return await self.inner.mark_up(loaded, selected, research_need)


def test_a_request_is_cut_for_no_card_type_unless_given_one() -> None:
    assert CutRequest(snapshot_id=SNAPSHOT, need="a need", owner_id=STUDENT).card_type is None


@pytest.mark.parametrize("card_type", [None, CardType.LINK, CardType.KRITIK])
async def test_the_request_s_card_type_is_the_one_card_select_is_asked_with(
    card_type: CardType | None,
) -> None:
    plain = CardWorld()
    spy = CardTypeSpy(CardSelector(StructuredOutputGuard(plain.router, plain.registry)))
    world = CardWorld(plain.router.inner, selector=spy)
    source = await world.add_page("news-article")

    await world.card_service.cut_card(replace(news_request(source.snapshot.snapshot_id), card_type=card_type))

    assert spy.card_types == [card_type]


# =============================================================================================
# Every failure after the snapshot exists is saved UNVERIFIED with its reason (ac2), and an
# inaccessible snapshot is rejected before any model call (ac3)
# =============================================================================================

NEWS_SELECTION: Final[dict[str, JsonValue]] = {
    "passages": [
        {"first_paragraph": 2, "last_paragraph": 2, "start_offset": 0, "end_offset": 108},
        {"first_paragraph": 3, "last_paragraph": 3, "start_offset": 0, "end_offset": None},
    ],
    "tag": {"text": NEWS_TAG, "argument_role": "link", "need_alignment": "direct", "confidence": 0.8},
    "rationale": "Paragraph 2 reports the failed attempts; paragraph 3 says each delay costs funding.",
    "confidence": 0.75,
}
"""The committed `card.select` answer for the news article, for a scripted router."""

PAST_THE_LAST_PARAGRAPH: Final[dict[str, JsonValue]] = {
    **NEWS_SELECTION,
    "passages": [{"first_paragraph": 9, "last_paragraph": 9, "start_offset": 0, "end_offset": None}],
}
"""A selection of paragraph 9 of a five-paragraph snapshot: the guard refuses it, and its repair."""

HIGHLIGHT_NOT_UNDERLINED: Final[dict[str, JsonValue]] = {
    "spans": [
        {
            "paragraph": 3,
            "first_sentence": 2,
            "last_sentence": 2,
            "first_word": 5,
            "last_word": 21,
            "style": "highlight",
            "purpose": "impact",
        }
    ],
    "rationale": "The highlight carries the lost funding.",
}
"""A markup answer that highlights words it does not underline: refused, and its repair."""

QUOTED_WORDS: Final = ("elephant", "mammoth", "embryos", "Ramaswamy", "funding")
"""Words of the snapshot and the tag that no failure detail may contain."""


def assert_quotes_nothing(failures: tuple[CardFailure, ...]) -> None:
    for failure in failures:
        for word in QUOTED_WORDS:
            assert word.lower() not in failure.detail.lower(), (failure.reason, word)


def scripted_world(*answers: dict[str, JsonValue] | Exception) -> CardWorld:
    return CardWorld(ScriptedModelRouter(answers))


async def assert_saved_unverified(world: CardWorld, result: CutResult) -> Card:
    stored = await world.cards.get(result.card.card_id)
    assert stored == result.card
    assert (stored.verification_status, stored.revision) == (VerificationStatus.UNVERIFIED, 1)
    assert not result.is_verified
    assert_quotes_nothing(result.reasons)
    return stored


def codes(result: CutResult) -> list[tuple[CardFailureReason, ReasonCode | None]]:
    return [(failure.reason, failure.verifier_code) for failure in result.reasons]


async def test_a_selection_the_guard_refused_is_saved_unverified_with_model_output_invalid() -> None:
    spy = PassageSpy(LACKING)
    world = CardWorld(ScriptedModelRouter([PAST_THE_LAST_PARAGRAPH, PAST_THE_LAST_PARAGRAPH]), passages=spy)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert codes(result) == [
        (CardFailureReason.MODEL_OUTPUT_INVALID, None),
        (CardFailureReason.EVIDENCE_UNVERIFIED, ReasonCode.CARD_INCOMPLETE),
    ]
    assert result.reasons[0].detail == (
        "card.select@1.1.0 was refused after 2 attempt(s): paragraph_out_of_bounds"
    )
    assert (card.evidence_text, card.spans, card.generated_by, card.tag) == ("", (), (), NEWS_NEED)
    assert card.snapshot_id == source.snapshot.snapshot_id
    assert [prompt.prompt_id for prompt in world.router.calls] == ["card.select", "model.repair"]
    assert (result.passage, spy.asked) == (None, []), "a card with no evidence has no passage to compare"


async def test_a_markup_the_guard_refused_is_saved_unverified_holding_the_snapshot_slice_unmarked() -> None:
    world = scripted_world(NEWS_SELECTION, HIGHLIGHT_NOT_UNDERLINED, HIGHLIGHT_NOT_UNDERLINED)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert codes(result) == [
        (CardFailureReason.MODEL_OUTPUT_INVALID, None),
        (CardFailureReason.EVIDENCE_UNVERIFIED, ReasonCode.CARD_INCOMPLETE),
    ]
    assert result.reasons[0].detail == (
        "card.markup@2.0.0 was refused after 2 attempt(s): highlight_not_underlined"
    )
    assert card.evidence_text == SEGMENT_ONE + BETWEEN + SEGMENT_TWO
    assert (card.spans, card.tag) == ((), NEWS_TAG)
    assert [metadata.prompt_id for metadata in card.generated_by] == ["card.select"]


@pytest.mark.parametrize("alignment", ["direct", "partial"])
async def test_a_result_says_how_the_evidence_falls_short_of_the_need_and_changes_nothing_for_it(
    alignment: str,
) -> None:
    """The need is the student's own words, without the argument the model was asked within."""
    tag: dict[str, JsonValue] = {
        "text": NEWS_TAG,
        "argument_role": "link",
        "need_alignment": alignment,
        "confidence": 0.8,
    }
    # The markup is refused, so the tag and its evidence stand on an UNVERIFIED card.
    world = scripted_world({**NEWS_SELECTION, "tag": tag}, HIGHLIGHT_NOT_UNDERLINED, HIGHLIGHT_NOT_UNDERLINED)
    source = await world.add_page("news-article")
    request = news_request(source.snapshot.snapshot_id)

    result = await world.card_service.cut_card(request)

    short = None if alignment == "direct" else NeedShortfall(NeedAlignment(alignment), request.need)
    assert result.need_shortfall == short
    assert codes(result) == [
        (CardFailureReason.MODEL_OUTPUT_INVALID, None),
        (CardFailureReason.EVIDENCE_UNVERIFIED, ReasonCode.CARD_INCOMPLETE),
    ]


async def test_an_answer_that_does_not_support_the_need_makes_no_card_and_asks_for_no_underlining() -> None:
    tangential: dict[str, JsonValue] = {
        "text": NEWS_TAG,
        "argument_role": "link",
        "need_alignment": "tangential",
        "confidence": 0.8,
    }
    router = ScriptedModelRouter([{**NEWS_SELECTION, "tag": tangential}])
    world = CardWorld(router)
    source = await world.add_page("news-article")

    with pytest.raises(EvidenceDoesNotSupportNeed) as refused:
        await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert str(refused.value) == (
        "The article does not support what you asked for. Reword the need, or try another article."
    )
    assert error_code_of(refused.value) == "EVIDENCE_DOES_NOT_SUPPORT_NEED"
    assert [call.prompt.prompt_id for call in router.calls] == ["card.select"]
    assert (await world.cards.list_by_article(source.snapshot.article_id)).items == ()


async def test_a_card_with_no_evidence_says_nothing_of_the_need() -> None:
    """The selection answers part of the need, and none of it could be placed on the card."""
    partial: dict[str, JsonValue] = {
        "text": NEWS_TAG,
        "argument_role": "link",
        "need_alignment": "partial",
        "confidence": 0.8,
    }
    router = ScriptedModelRouter([{**NEWS_SELECTION, "tag": partial}])
    guard = StructuredOutputGuard(router, CardWorld().registry)
    world = CardWorld(router, selector=SelectionOffTheEnd(CardSelector(guard)))
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert codes(result)[0] == (CardFailureReason.SPAN_MISMATCH, None)
    assert result.need_shortfall is None


class SelectionOffTheEnd:
    """A selector whose selection was never checked: it names paragraph 9 of five."""

    def __init__(self, inner: CardSelector) -> None:
        self.inner = inner
        self.marked_up = False

    async def select(
        self, loaded: LoadedSnapshot, research_need: str, card_type: CardType | None = None
    ) -> GeneratedCardSelection:
        selected = await self.inner.select(loaded, research_need, card_type)
        passages = (SelectedPassage(first_paragraph=9, last_paragraph=9),)
        return selected.evolve(selection=selected.selection.evolve(passages=passages))

    async def mark_up(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> GeneratedCardMarkup:
        self.marked_up = True
        return await self.inner.mark_up(loaded, selected, research_need)


class MarkupOutsideTheCut:
    """A selector whose markup was never checked: it underlines P1 100-150, before the card's first word."""

    def __init__(self, inner: CardSelector) -> None:
        self.inner = inner

    async def select(
        self, loaded: LoadedSnapshot, research_need: str, card_type: CardType | None = None
    ) -> GeneratedCardSelection:
        return await self.inner.select(loaded, research_need, card_type)

    async def mark_up(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> GeneratedCardMarkup:
        marked = await self.inner.mark_up(loaded, selected, research_need)
        outside = MarkupSpan(paragraph=1, start_offset=100, end_offset=150, style=SpanStyle.UNDERLINE)
        return marked.evolve(markup=marked.markup.evolve(spans=(outside,)))


def unchecked_world(selector: type[SelectionOffTheEnd | MarkupOutsideTheCut]) -> CardWorld:
    plain = CardWorld()
    return CardWorld(
        plain.router.inner,
        selector=selector(CardSelector(StructuredOutputGuard(plain.router, plain.registry))),
    )


async def test_a_selection_that_does_not_fit_the_snapshot_is_saved_unverified_with_span_mismatch() -> None:
    world = unchecked_world(SelectionOffTheEnd)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert codes(result) == [
        (CardFailureReason.SPAN_MISMATCH, None),
        (CardFailureReason.EVIDENCE_UNVERIFIED, ReasonCode.CARD_INCOMPLETE),
    ]
    assert result.reasons[0].detail.startswith(
        "the selection does not fit the snapshot: paragraph_out_of_bounds"
    )
    assert (card.evidence_text, card.spans, card.tag) == ("", (), NEWS_TAG)
    assert [metadata.prompt_id for metadata in card.generated_by] == ["card.select"]
    assert isinstance(world.selector, SelectionOffTheEnd) and not world.selector.marked_up


async def test_markup_that_does_not_fit_the_evidence_is_saved_unverified_with_span_mismatch() -> None:
    world = unchecked_world(MarkupOutsideTheCut)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert codes(result) == [
        (CardFailureReason.SPAN_MISMATCH, None),
        (CardFailureReason.EVIDENCE_UNVERIFIED, ReasonCode.CARD_INCOMPLETE),
    ]
    assert result.reasons[0].detail.startswith("the markup does not fit the evidence: ")
    assert (card.evidence_text, card.spans) == (SEGMENT_ONE + BETWEEN + SEGMENT_TWO, ())
    assert [metadata.prompt_id for metadata in card.generated_by] == ["card.select", "card.markup"]


NEWS_DATES: Final = (b'"datePublished"', b"article:published_time", b"<time datetime")
NEWS_AUTHORS: Final = (b'<meta name="author"', b'"author": [', b'class="byline"')


async def test_a_card_whose_page_states_no_date_is_saved_unverified_naming_published_at(
    world: CardWorld,
) -> None:
    source = await world.add_page(
        "news-article", raw_bytes=without_lines(page_bytes("news-article"), *NEWS_DATES)
    )

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert codes(result) == [(CardFailureReason.CITATION_UNVERIFIED, ReasonCode.CITATION_UNVERIFIED)]
    assert result.reasons[0].fields == ("published_at",)
    assert result.reasons[0].detail == "required citation fields not verified: published_at"
    assert card.evidence_text == SEGMENT_ONE + BETWEEN + SEGMENT_TWO and len(card.spans) == 5
    assert card.citation.published_at.source.value == "heuristic"  # the URL's own /2026/09/14/


async def test_a_card_whose_page_names_no_author_is_saved_unverified_naming_authors(world: CardWorld) -> None:
    source = await world.add_page(
        "news-article", raw_bytes=without_lines(page_bytes("news-article"), *NEWS_AUTHORS)
    )

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert codes(result) == [(CardFailureReason.CITATION_UNVERIFIED, ReasonCode.CITATION_UNVERIFIED)]
    assert result.reasons[0].fields == ("authors",)
    assert card.citation.authors.value is None


async def test_re_verifying_a_saved_unverified_card_reproduces_its_status_and_reasons(
    world: CardWorld,
) -> None:
    source = await world.add_page(
        "news-article", raw_bytes=without_lines(page_bytes("news-article"), *NEWS_DATES)
    )
    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    again = await world.verifier.verify(await world.cards.get(result.card.card_id))

    assert again.status is result.verification.status is VerificationStatus.UNVERIFIED
    assert again.reasons == result.verification.reasons


@pytest.mark.parametrize(
    "status", [status for status in AccessStatus if status is not AccessStatus.ACCESSIBLE]
)
async def test_a_snapshot_that_is_not_accessible_is_rejected_before_any_model_call(
    world: CardWorld, status: AccessStatus
) -> None:
    source = await world.add_page("news-article", access_status=status)

    with pytest.raises(SourceNotAccessibleError) as refused:
        await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert (refused.value.snapshot_id, refused.value.access_status) == (source.snapshot.snapshot_id, status)
    assert error_code_of(refused.value) == "SOURCE_NOT_ACCESSIBLE"
    assert world.router.calls == []
    assert (await world.cards.list_by_owner(STUDENT)).items == ()


async def pasted_news_copy(world: CardWorld, reported: AccessStatus) -> LoadedSnapshot:
    """The news article's paragraphs stored as `fetch --paste` stores them: USER_SUPPLIED, as reported."""
    article = await world.articles.save(
        Article(
            canonical_url=NEWS_CANONICAL,
            title=NEWS_CANONICAL,
            access_status=reported,
            identifiers=ArticleIdentifiers(doi=None),
        )
    )
    text = "\n\n".join(paragraphs_of("news-article"))
    snapshot = await world.snapshots.create(
        article_id=article.article_id,
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url=NEWS_CANONICAL,
        retrieved_at=WHEN,
        extractor_version="user-supplied-text-1",
        provenance_mode=ProvenanceMode.USER_SUPPLIED,
        access_status=reported,
        content_type="text/plain; charset=utf-8",
    )
    await world.articles.save_snapshot(snapshot)
    return await world.snapshots.load(snapshot)


@pytest.mark.parametrize("reported", [AccessStatus.UNKNOWN, AccessStatus.PAYWALLED, AccessStatus.ACCESSIBLE])
async def test_a_user_supplied_snapshot_is_cut_whatever_status_its_user_reported_and_unverified_for_its_cite(
    world: CardWorld, reported: AccessStatus
) -> None:
    """The access gate is about text the platform retrieved; a user's copy was attested when it was stored."""
    source = await pasted_news_copy(world, reported)

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = result.card
    assert (card.provenance_mode, card.snapshot_id) == (
        ProvenanceMode.USER_SUPPLIED,
        source.snapshot.snapshot_id,
    )
    assert card.evidence_text == SEGMENT_ONE + BETWEEN + SEGMENT_TWO
    assert card.tag == NEWS_TAG
    assert len(world.router.calls) == 2
    assert card.verification_status is VerificationStatus.UNVERIFIED
    assert [(failure.reason, failure.verifier_code, failure.fields) for failure in result.reasons] == [
        (
            CardFailureReason.CITATION_UNVERIFIED,
            ReasonCode.CITATION_UNVERIFIED,
            ("authors", "title", "publication", "published_at", "canonical_url"),
        )
    ]
    assert result.verification.checks_run >= REQUIRED_CHECKS, "every check against the snapshot ran"


async def test_a_user_supplied_card_with_no_evidence_placed_still_says_user_supplied() -> None:
    """A refused selection places no evidence, so nothing copies provenance from the snapshot later:
    the card CardService makes must already say whose text it is (v1-e06-t08)."""
    world = scripted_world(PAST_THE_LAST_PARAGRAPH, PAST_THE_LAST_PARAGRAPH)
    source = await pasted_news_copy(world, AccessStatus.UNKNOWN)

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    card = await assert_saved_unverified(world, result)
    assert card.evidence_text == ""
    assert card.provenance_mode is ProvenanceMode.USER_SUPPLIED
    assert ReasonCode.PROVENANCE_MISMATCH not in [reason.code for reason in result.verification.reasons]


async def test_a_snapshot_that_is_not_stored_is_rejected_and_nothing_is_saved(world: CardWorld) -> None:
    with pytest.raises(NotFound):
        await world.card_service.cut_card(news_request(SNAPSHOT))

    assert world.router.calls == []
    assert (await world.cards.list_by_owner(STUDENT)).items == ()


async def test_a_damaged_snapshot_is_rejected_before_any_model_call(world: CardWorld) -> None:
    source = await world.add_page("news-article")
    world.blobs.corrupt(source.snapshot.raw_blob_key, b"<p>Another page.</p>")

    with pytest.raises(SnapshotIntegrityError):
        await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert world.router.calls == []
    assert (await world.cards.list_by_owner(STUDENT)).items == ()


async def test_a_model_provider_that_cannot_answer_is_rejected_and_nothing_is_saved() -> None:
    world = scripted_world(ProviderUnavailable("bedrock", "timed out"))
    source = await world.add_page("news-article")

    with pytest.raises(ProviderUnavailable):
        await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert (await world.cards.list_by_owner(STUDENT)).items == ()


VERIFIER_CODE_TO_REASON: Final = {
    ReasonCode.CITATION_UNVERIFIED: CardFailureReason.CITATION_UNVERIFIED,
    ReasonCode.TEXT_MISMATCH: CardFailureReason.SPAN_MISMATCH,
    ReasonCode.SPAN_OUT_OF_RANGE: CardFailureReason.SPAN_MISMATCH,
    ReasonCode.SNAPSHOT_MISSING: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.HASH_MISMATCH: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.UNKNOWN_NORMALIZER_VERSION: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.CARD_INCOMPLETE: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.ARTICLE_MISMATCH: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.PROVENANCE_MISMATCH: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.CARD_INVALID: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.SNAPSHOT_REFERENCE_MISMATCH: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.MANUAL_EDIT: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.BODY_CARD_MISSING: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.BODY_CARD_NOT_IN_MANIFEST: CardFailureReason.EVIDENCE_UNVERIFIED,
    ReasonCode.HIDDEN_CUT: CardFailureReason.EVIDENCE_UNVERIFIED,
}
"""Every verifier code and the card failure it becomes, written out by hand. The last six are
`verify`'s, never the verifier's (`v1-e03-t06`, `v1-e06-t07`, `v1-e06-t17`); a card cut here never
carries them."""


@pytest.mark.parametrize("code", list(ReasonCode))
def test_each_verifier_code_becomes_one_unverified_card_failure(code: ReasonCode) -> None:
    card = blank_card()
    offset = 4 if code is ReasonCode.TEXT_MISMATCH else None
    result = VerificationResult(
        card_id=card.card_id,
        status=VerificationStatus.UNVERIFIED,
        reasons=(VerificationReason(code, "offsets 0-3", offset),),
        checks_run=frozenset(),
        verified_at=WHEN,
        verifier_version="evidence-verifier-v2",
        normalizer_version=None,
        snapshot_id=None,
    )

    (failure,) = failures_of(result, card)

    assert (failure.reason, failure.verifier_code, failure.detail) == (
        VERIFIER_CODE_TO_REASON[code],
        code,
        "offsets 0-3",
    )
    if code is ReasonCode.CITATION_UNVERIFIED:
        assert failure.fields == card.citation.unverified_fields


# =============================================================================================
# ac5: the cite rules decided here, as they reach a card
# =============================================================================================

PDF_SELECTION: Final[dict[str, JsonValue]] = {
    "passages": [{"first_paragraph": 5, "last_paragraph": 5, "start_offset": 82, "end_offset": 216}],
    "tag": {
        "text": "Revival programs weaken the urgency of protecting living species",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.7,
    },
    "rationale": "Paragraph 5 names the moral hazard a revival creates for living populations.",
    "confidence": 0.7,
}
PDF_MARKUP: Final[dict[str, JsonValue]] = {
    "spans": [
        {
            "paragraph": 5,
            "first_sentence": 2,
            "last_sentence": 2,
            "first_word": 10,
            "last_word": 22,
            "style": "underline",
            "purpose": "warrant",
        },
        {
            "paragraph": 5,
            "first_sentence": 2,
            "last_sentence": 2,
            "first_word": 15,
            "last_word": 22,
            "style": "highlight",
            "purpose": "impact",
        },
    ],
    "rationale": "The underline is the hazard; the highlight is its consequence.",
}


async def test_an_open_access_pdf_is_cut_into_a_verified_card_with_its_retrieved_url_verified() -> None:
    world = scripted_world(PDF_SELECTION, PDF_MARKUP)
    source = await world.add_page("open-access-pdf")

    result = await world.card_service.cut_card(
        CutRequest(
            snapshot_id=source.snapshot.snapshot_id, need="revival creates a moral hazard", owner_id=STUDENT
        )
    )

    assert (result.is_verified, result.reasons) == (True, ())
    # The model answered the paragraph's second sentence; the cut is the whole paragraph (v1-e09-t25).
    assert result.card.evidence_text == (
        "De-extinction promises to reverse losses that conservation once treated as final. We ask whether "
        "the promise creates a moral hazard: if extinction can be undone, the urgency of protecting living "
        "populations may fade. We find that the cost-effective path for most agencies remains habitat "
        "protection, and that long-term funding for revival programs competes directly with it."
    )
    url = result.card.citation.canonical_url
    assert (url.value, url.source.value, url.verified) == (
        "https://journal.synthetic-conservation.example/doi/pdf/10.5555/jscs.2026.0012",
        "retrieval",
        True,
    )
    accessed = result.card.citation.accessed_at
    assert (accessed.source.value, accessed.verified) == ("retrieval", True)


GOVERNMENT_SELECTION: Final[dict[str, JsonValue]] = {
    "passages": [{"first_paragraph": 1, "last_paragraph": 1, "start_offset": 0, "end_offset": None}],
    "tag": {
        "text": "The agency is funding habitat protection now",
        "argument_role": "uniqueness",
        "need_alignment": "direct",
        "confidence": 0.7,
    },
    "rationale": "Paragraph 1 announces the grants.",
    "confidence": 0.7,
}
GOVERNMENT_MARKUP: Final[dict[str, JsonValue]] = {
    "spans": [
        {
            "paragraph": 1,
            "first_sentence": 1,
            "last_sentence": 1,
            "first_word": 1,
            "last_word": 4,
            "style": "underline",
            "purpose": "claim",
        }
    ],
    "rationale": "The underline is the announcement.",
}


async def test_a_release_its_agency_authored_is_cut_into_a_verified_card_cited_by_the_agency_whole() -> None:
    world = scripted_world(GOVERNMENT_SELECTION, GOVERNMENT_MARKUP)
    source = await world.add_page("organization-report")

    result = await world.card_service.cut_card(
        CutRequest(
            snapshot_id=source.snapshot.snapshot_id, need="habitat grants are funded", owner_id=STUDENT
        )
    )

    assert (result.is_verified, result.reasons) == (True, ())
    citation = result.card.citation
    assert (citation.authors.value, citation.authors_are_organizations) == (
        ("Federal Office of Synthetic Wildlife",),
        True,
    )


async def test_the_same_release_naming_no_author_is_saved_unverified_naming_authors() -> None:
    world = scripted_world(GOVERNMENT_SELECTION, GOVERNMENT_MARKUP)
    source = await world.add_page("government-press-release")

    result = await world.card_service.cut_card(
        CutRequest(
            snapshot_id=source.snapshot.snapshot_id, need="habitat grants are funded", owner_id=STUDENT
        )
    )

    assert codes(result) == [(CardFailureReason.CITATION_UNVERIFIED, ReasonCode.CITATION_UNVERIFIED)]
    assert result.reasons[0].fields == ("authors", "title")
    assert result.card.citation.authors.value is None
