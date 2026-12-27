"""A cut that comes back with every word underlined is marked up once more by the model (v1-e09-t58).

The second question is `card.mark_again`: the first request unchanged, then a note that every word was
underlined. Its answer is kept when the guard accepts it and it leaves a word without underlining; otherwise
the first is delivered whole. A step that would grow the underlining to every word is left off instead.

The article is invented, and every span is counted by hand from its three paragraphs.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.card.card_world import CardWorld, news_request, paragraphs_of

from debate_core.application.budget import BudgetExceededError
from debate_core.application.card_selection import SELECTION_POLICY, SELECTION_TASK_CLASS, CardSelector
from debate_core.application.cut_jobs.limits import CutTookTooLong
from debate_core.application.errors import ModelUnavailableError
from debate_core.application.model_errors import PromptMismatchError
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import ModelPrompt
from debate_core.evidence.labelled_markup_contract import LabelledMarkup
from debate_core.evidence.selection_contract import GeneratedCardMarkup, SecondAnswer
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"
AGAIN: Final = "1.0.0"
NEED: Final = "Night buses keep shift workers employed"
PARAGRAPHS: Final = (
    "The council met on Tuesday.",
    "Night buses carry bakers to work. Without one a baker soon loses the job.",
    "Rents rise near the depot too.",
)
"""The cut is paragraphs 2 and 3: sentences of 6 and 8 words, then one of 6. Paragraph 2 is 73 characters,
its second sentence starting at 34, and paragraph 3 is 30, its last word at 26."""

NOTE: Final = (
    "A previous answer to this request underlined every word of the card. A card has to choose what is read. "
    "Mark the card up again."
)
"""What the second question adds to the first, word for word, as the PM reads it."""

LONG: Final = " ".join(["These words give the reason that the need asks us."] * 21)
"""1,070 characters, over the 1,000 an explanation may have."""

SELECTION: Final[dict[str, Any]] = {
    "passages": [{"first_paragraph": 2, "last_paragraph": 3, "start_offset": 0, "end_offset": None}],
    "tag": {
        "text": "Late transport keeps people in jobs",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.7,
    },
    "rationale": "It ties the bus to the job.",
    "confidence": 0.7,
}

type Span = tuple[int, int, int]
"""An underline kept: its paragraph and its two offsets."""


def _labels(*spans: tuple[int, int, int | None, int | None], rationale: str = "It keeps the job.") -> Any:
    """A 2.x answer underlining each (paragraph, sentence, first word, last word)."""
    return {
        "spans": [
            {
                "paragraph": paragraph,
                "first_sentence": sentence,
                "last_sentence": sentence,
                "first_word": first,
                "last_word": last,
                "style": "underline",
                "purpose": None,
            }
            for paragraph, sentence, first, last in spans
        ],
        "rationale": rationale,
    }


def _offsets(*spans: Span, rationale: str = "It keeps the job.") -> Any:
    """A 1.x answer underlining each (paragraph, start, end)."""
    return {
        "spans": [
            {"paragraph": p, "start_offset": s, "end_offset": e, "style": "underline", "purpose": None}
            for p, s, e in spans
        ],
        "rationale": rationale,
    }


EVERY_WORD: Final = _labels((2, 1, None, None), (2, 2, None, None), (3, 1, None, None))
EVERY_WORD_SPANS: Final[list[Span]] = [(2, 0, 33), (2, 34, 73), (3, 0, 30)]
ALL_BUT_ONE: Final = _labels((2, 1, None, None), (2, 2, None, None), (3, 1, 1, 5))
"""Every word but the last, "too.": 19 of 20."""
ONE_SENTENCE: Final = _labels((2, 2, None, None))
A_PHRASE_IN_EACH: Final = _labels((2, 1, 1, 3), (2, 2, 4, 8), (3, 1, 1, 2))
"""Three words of the first sentence, five of the second, two of the third."""
A_PHRASE_IN_EACH_SPANS: Final[list[Span]] = [(2, 0, 17), (2, 48, 73), (3, 0, 10)]
NOT_SHOWN: Final = _labels((9, 1, None, None))
"""A paragraph the cut does not hold: the guard refuses it."""

EVERY_WORD_BY_OFFSET: Final = _offsets((2, 0, 73), (3, 0, 30))
ALL_BUT_ONE_BY_OFFSET: Final = _offsets((2, 0, 73), (3, 0, 25))
ONE_SENTENCE_BY_OFFSET: Final = _offsets((2, 34, 73))

SPARE: Final = [ONE_SENTENCE] * 3
"""Queued last, so that a call too many fails an assertion and not an empty script."""

BY_BOTH_FORMATS: Final = pytest.mark.parametrize(
    ("version", "every_word", "all_but_one", "one_sentence"),
    [
        pytest.param(
            "1.1.0", EVERY_WORD_BY_OFFSET, ALL_BUT_ONE_BY_OFFSET, ONE_SENTENCE_BY_OFFSET, id="offsets"
        ),
        pytest.param("2.0.0", EVERY_WORD, ALL_BUT_ONE, ONE_SENTENCE, id="labels"),
    ],
)


def _over_budget() -> BudgetExceededError:
    return BudgetExceededError(
        limit_name="per-run", limit_usd=0.75, spent_usd=0.6, ceiling_usd=0.26, model_id="fake-model"
    )


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS)


@pytest.fixture
async def loaded() -> LoadedSnapshot:
    service = SnapshotService(
        blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
    )
    text = "\n\n".join(PARAGRAPHS)
    snapshot = await service.create(
        article_id="0ART0000000000000000000058",
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url="https://invented.example/night-buses",
        retrieved_at=FixedClock().now(),
        extractor_version="invented-extractor/1",
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        access_status=AccessStatus.ACCESSIBLE,
    )
    return await service.load(snapshot)


type MarkUp = Callable[..., Any]


@pytest.fixture
def mark_up(registry: PromptRegistry, loaded: LoadedSnapshot) -> MarkUp:
    async def marked(
        *answers: Any, version: str = "2.0.0", again: str | None = AGAIN, whole_sentences: bool = False
    ) -> tuple[GeneratedCardMarkup, ScriptedModelRouter]:
        router = ScriptedModelRouter([SELECTION, *answers, *SPARE])
        selector = CardSelector(
            StructuredOutputGuard(router, registry),
            markup_version=version,
            whole_sentences=whole_sentences,
            mark_again_version=again,
        )
        selected = await selector.select(loaded, NEED)
        return await selector.mark_up(loaded, selected, NEED), router

    return marked


def _asked(router: ScriptedModelRouter) -> list[str]:
    """The prompts asked after `card.select`."""
    return [call.prompt.prompt_id for call in router.calls[1:]]


def _spans(markup: GeneratedCardMarkup) -> list[Span]:
    return [(span.paragraph, span.start_offset, span.end_offset) for span in markup.markup.spans]


def _second(markup: GeneratedCardMarkup) -> SecondAnswer | None:
    return None if markup.marked_again is None else markup.marked_again.second


# --------------------------------------------------------------------------------------------
# When the model is asked again, and what it is sent
# --------------------------------------------------------------------------------------------


@BY_BOTH_FORMATS
async def test_a_cut_with_every_word_underlined_is_asked_about_once_and_the_second_answer_kept(
    mark_up: MarkUp, version: str, every_word: Any, all_but_one: Any, one_sentence: Any
) -> None:
    kept, router = await mark_up(every_word, one_sentence, version=version)

    assert _asked(router) == ["card.markup", "card.mark_again"]
    assert _spans(kept) == [(2, 34, 73)]
    assert _second(kept) is SecondAnswer.KEPT
    assert kept.every_word_underlined is False
    assert (kept.metadata.prompt_id, kept.metadata.prompt_version) == ("card.markup", version)
    assert kept.marked_again.metadata.prompt_id == "card.mark_again"


@BY_BOTH_FORMATS
async def test_a_cut_with_one_word_left_is_not_asked_about(
    mark_up: MarkUp, version: str, every_word: Any, all_but_one: Any, one_sentence: Any
) -> None:
    kept, router = await mark_up(all_but_one, version=version)

    assert _asked(router) == ["card.markup"]
    assert kept.marked_again is None
    assert "every_word_underlined" not in kept.model_dump(mode="json")


@BY_BOTH_FORMATS
async def test_the_second_question_is_the_first_request_unchanged_and_then_the_note(
    mark_up: MarkUp,
    registry: PromptRegistry,
    version: str,
    every_word: Any,
    all_but_one: Any,
    one_sentence: Any,
) -> None:
    _, router = await mark_up(every_word, one_sentence, version=version)

    first, second = router.calls[1:3]
    asked, again = registry.render(first.prompt), registry.render(second.prompt)
    assert again.system == asked.system
    assert again.user == f"{asked.user}\n\n{NOTE}"
    assert (second.output_schema, second.task_class, second.params) == (
        first.output_schema,
        first.task_class,
        first.params,
    )


async def test_a_cut_2_3_0_underlines_whole_is_asked_about_again_in_its_own_words(
    mark_up: MarkUp, registry: PromptRegistry
) -> None:
    """v1-e09-t54: the second question carries the new version's request; the step is on, as it must be."""
    kept, router = await mark_up(EVERY_WORD, ONE_SENTENCE, version="2.3.0", whole_sentences=True)

    assert _asked(router) == ["card.markup", "card.mark_again"]
    asked, again = (registry.render(call.prompt) for call in router.calls[1:3])
    assert "underlined whole afterwards" in (asked.system or "")
    assert (again.system, again.user) == (asked.system, f"{asked.user}\n\n{NOTE}")
    assert _spans(kept) == [(2, 34, 73)]
    assert (_second(kept), kept.every_word_underlined) == (SecondAnswer.KEPT, False)
    assert kept.metadata.prompt_version == "2.3.0"


async def test_a_second_answer_that_leaves_one_word_is_enough(mark_up: MarkUp) -> None:
    kept, router = await mark_up(EVERY_WORD, ALL_BUT_ONE)

    assert _asked(router) == ["card.markup", "card.mark_again"]
    assert _second(kept) is SecondAnswer.KEPT
    assert _spans(kept) == [(2, 0, 33), (2, 34, 73), (3, 0, 25)]


async def test_a_version_that_already_asks_about_its_share_is_not_asked_a_third_time(mark_up: MarkUp) -> None:
    """`card.markup` 1.3.0 asks a second time itself, through its own template, for any share over 60%."""
    kept, router = await mark_up(EVERY_WORD_BY_OFFSET, EVERY_WORD_BY_OFFSET, version="1.3.0")

    assert _asked(router) == ["card.markup", "card.markup"]
    assert kept.marked_again is None
    assert kept.every_word_underlined is True


# --------------------------------------------------------------------------------------------
# The first answer is delivered whole
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("second", "asked", "became"),
    [
        pytest.param([EVERY_WORD], [], SecondAnswer.EVERY_WORD_AGAIN, id="every-word-again"),
        pytest.param([NOT_SHOWN, NOT_SHOWN], ["model.repair"], SecondAnswer.UNUSABLE, id="unusable"),
        pytest.param([_over_budget()], [], SecondAnswer.NOT_GIVEN, id="over-the-budget"),
        pytest.param(
            [NOT_SHOWN, _over_budget()],
            ["model.repair"],
            SecondAnswer.NOT_GIVEN,
            id="its-repair-over-the-budget",
        ),
        pytest.param(
            [ModelUnavailableError("fake", "fake-model", "timed out")],
            [],
            SecondAnswer.NOT_GIVEN,
            id="no-provider",
        ),
        pytest.param([CutTookTooLong()], [], SecondAnswer.NOT_GIVEN, id="the-jobs-time-ran-out"),
        pytest.param(
            [NOT_SHOWN, CutTookTooLong()],
            ["model.repair"],
            SecondAnswer.NOT_GIVEN,
            id="the-jobs-time-ran-out-in-its-repair",
        ),
    ],
)
async def test_the_first_answer_is_delivered_whole_when_the_second_gives_nothing_better(
    mark_up: MarkUp, second: Sequence[Any], asked: list[str], became: SecondAnswer
) -> None:
    kept, router = await mark_up(EVERY_WORD, *second)

    assert _asked(router) == ["card.markup", "card.mark_again", *asked]
    assert _spans(kept) == EVERY_WORD_SPANS
    assert _second(kept) is became
    assert kept.every_word_underlined is True
    assert kept.marked_again.metadata is None


@pytest.mark.parametrize("refusal", [_over_budget(), CutTookTooLong()], ids=["budget", "time"])
async def test_the_first_call_still_fails_as_it_did(mark_up: MarkUp, refusal: Exception) -> None:
    with pytest.raises(type(refusal)):
        await mark_up(refusal)


# --------------------------------------------------------------------------------------------
# With a repair, and with an explanation that is only too long
# --------------------------------------------------------------------------------------------


async def test_a_repair_of_the_first_answer_comes_before_the_second_question(mark_up: MarkUp) -> None:
    """The repaired answer is the accepted one, and the second question carries `card.markup`'s request."""
    kept, router = await mark_up(NOT_SHOWN, EVERY_WORD, ONE_SENTENCE)

    assert _asked(router) == ["card.markup", "model.repair", "card.mark_again"]
    assert router.calls[3].prompt.variables["first_user"] == router.calls[2].prompt.variables["failed_user"]
    assert _spans(kept) == [(2, 34, 73)]


async def test_a_second_answer_is_repaired_once_like_any_other(mark_up: MarkUp) -> None:
    kept, router = await mark_up(EVERY_WORD, NOT_SHOWN, ONE_SENTENCE)

    assert _asked(router) == ["card.markup", "card.mark_again", "model.repair"]
    assert _spans(kept) == [(2, 34, 73)]
    assert kept.marked_again.metadata.repair_attempted is True


async def test_a_long_explanation_is_shortened_in_either_answer_and_neither_is_repaired(
    mark_up: MarkUp,
) -> None:
    first = {**EVERY_WORD, "rationale": LONG}

    kept, router = await mark_up(first, {**ONE_SENTENCE, "rationale": LONG})
    stands, _ = await mark_up(first, EVERY_WORD)

    assert _asked(router) == ["card.markup", "card.mark_again"]
    assert _spans(kept) == [(2, 34, 73)]
    assert (kept.rationale_shortened_from, stands.rationale_shortened_from) == (1070, 1070)


# --------------------------------------------------------------------------------------------
# Whole sentences
# --------------------------------------------------------------------------------------------


async def test_the_step_is_left_off_when_it_would_underline_every_word_and_nothing_is_asked(
    mark_up: MarkUp,
) -> None:
    kept, router = await mark_up(A_PHRASE_IN_EACH, whole_sentences=True)

    assert _asked(router) == ["card.markup"]
    assert _spans(kept) == A_PHRASE_IN_EACH_SPANS
    assert kept.whole_sentences_left_off is True
    assert kept.every_word_underlined is False


async def test_the_step_is_taken_when_it_leaves_a_word(mark_up: MarkUp) -> None:
    kept, _ = await mark_up(_labels((2, 1, 1, 3), (2, 2, 4, 8)), whole_sentences=True)

    assert _spans(kept) == [(2, 0, 33), (2, 34, 73)]
    assert kept.whole_sentences_left_off is False


async def test_a_full_answer_is_asked_about_before_the_step_is_judged_on_the_answer_kept(
    mark_up: MarkUp,
) -> None:
    left_off, router = await mark_up(EVERY_WORD, A_PHRASE_IN_EACH, whole_sentences=True)
    taken, _ = await mark_up(EVERY_WORD, _labels((2, 1, 1, 3)), whole_sentences=True)

    assert _asked(router) == ["card.markup", "card.mark_again"]
    assert (_spans(left_off), left_off.whole_sentences_left_off) == (A_PHRASE_IN_EACH_SPANS, True)
    assert (_spans(taken), taken.whole_sentences_left_off) == ([(2, 0, 33)], False)


# --------------------------------------------------------------------------------------------
# What the card's own record says
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("second", "recorded", "every_word"),
    [
        pytest.param((3, 0, 20), ["card.select", "card.markup", "card.mark_again"], False, id="kept"),
        pytest.param((3, 0, None), ["card.select", "card.markup"], True, id="every-word-again"),
    ],
)
async def test_a_card_records_the_call_that_marked_it_and_says_when_every_word_is_underlined(
    registry: PromptRegistry, second: tuple[int, int, int | None], recorded: list[str], every_word: bool
) -> None:
    """A card marked up by the second answer whose record named only the first would misstate its call."""
    whole = len(paragraphs_of("news-article")[2])
    selection = {
        **SELECTION,
        "passages": [{"first_paragraph": 3, "last_paragraph": 3, "start_offset": 0, "end_offset": None}],
    }
    paragraph, start, end = second
    router = ScriptedModelRouter(
        [selection, _offsets((3, 0, whole)), _offsets((paragraph, start, whole if end is None else end))]
    )
    selector = CardSelector(
        StructuredOutputGuard(router, registry), markup_version="1.1.0", mark_again_version=AGAIN
    )
    world = CardWorld(selector=selector)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert [made.prompt_id for made in result.metadata] == recorded
    assert result.every_word_underlined is every_word
    assert result.is_verified


# --------------------------------------------------------------------------------------------
# Off, and what the guard lets such a prompt answer in
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("answer", [EVERY_WORD, A_PHRASE_IN_EACH], ids=["every-word", "filled-by-the-step"])
async def test_off_by_default_nothing_is_asked_measured_or_left_off(mark_up: MarkUp, answer: Any) -> None:
    kept, router = await mark_up(answer, again=None, whole_sentences=True)

    assert _asked(router) == ["card.markup"]
    assert _spans(kept) == EVERY_WORD_SPANS
    assert set(kept.model_dump(mode="json")) == {"snapshot_id", "markup", "metadata"}


async def test_the_guard_refuses_a_prompt_that_repeats_a_request_it_is_not_given(
    registry: PromptRegistry,
) -> None:
    """Its file names no schema of its own, so nothing but the first request says what it may answer in."""
    router = ScriptedModelRouter(SPARE)
    guard = StructuredOutputGuard(router, registry)
    again = ModelPrompt(
        prompt_id="card.mark_again", prompt_version=AGAIN, variables={"first_system": "s", "first_user": "u"}
    )

    with pytest.raises(PromptMismatchError):
        await guard.generate(SELECTION_TASK_CLASS, again, LabelledMarkup, policy=SELECTION_POLICY)

    assert router.calls == []
