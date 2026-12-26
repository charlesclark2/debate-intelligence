"""A second look at a cut: it can only lengthen it, and a cutter that is not told to never takes one.

v1-e09-t46, the PM's ruling of 2026-12-25. `card.extend` is shown the article and where the cut starts and
ends, and answers with two paragraph numbers. `CardSelector` keeps the earlier start and the later end, so
the cut stays one unbroken passage of whole paragraphs that holds the first cut, whatever the model answers.

The paragraphs are invented, and every expected slice is written out from them by number.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import BaseModel, JsonValue
from tests.fixtures.card.card_world import MODEL_OUTPUTS, CardWorld, news_request

from debate_core.application.card_selection import CardSelector
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, TaskClass
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import (
    CARD_EXTEND_PROMPT_ID,
    CutExtension,
    GeneratedCardSelection,
    SecondLook,
)
from debate_core.integrations.models.fake_router import FakeModelRouter
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"
EXTEND: Final = "1.0.0"
NEED: Final = "Night buses keep shift workers employed"
PARAGRAPHS: Final = (
    "The council met on Tuesday.",
    "Bakers start work before dawn.",
    "Night buses carry them there.",
    "Without one, a baker loses the job.",
    "Shops then open late.",
    "The council also discussed parks.",
)
FIRST_CUT: Final = (3, 4)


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
        article_id="0ART0000000000000000000046",
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url="https://invented.example/night-buses",
        retrieved_at=FixedClock().now(),
        extractor_version="invented-extractor/1",
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        access_status=AccessStatus.ACCESSIBLE,
    )
    return await service.load(snapshot)


def _selected(first: int = FIRST_CUT[0], last: int = FIRST_CUT[1]) -> dict[str, JsonValue]:
    return {
        "passages": [
            {"first_paragraph": first, "last_paragraph": last, "start_offset": 0, "end_offset": None}
        ],
        "tag": {
            "text": "Late transport keeps people in jobs",
            "argument_role": "link",
            "need_alignment": "direct",
            "confidence": 0.7,
        },
        "rationale": "The chosen paragraphs tie the service to the job.",
        "confidence": 0.7,
    }


def _whole(first: int, last: int) -> dict[str, JsonValue]:
    return {"first_paragraph": first, "last_paragraph": last}


MARKUP: Final[dict[str, JsonValue]] = {
    "spans": [
        {
            "paragraph": 3,
            "first_sentence": 1,
            "last_sentence": 1,
            "first_word": 1,
            "last_word": 2,
            "style": "underline",
            "purpose": None,
        },
    ],
    "rationale": "The marks keep the service itself.",
}


def _selector(
    registry: PromptRegistry, answers: list[Any], extend_version: str | None = EXTEND
) -> tuple[CardSelector, ScriptedModelRouter]:
    router = ScriptedModelRouter(answers)
    return CardSelector(StructuredOutputGuard(router, registry), extend_version=extend_version), router


def _asked(router: ScriptedModelRouter) -> list[str]:
    return [call.prompt.prompt_id for call in router.calls]


def _cut(loaded: LoadedSnapshot, selected: GeneratedCardSelection) -> str:
    """The text the cut quotes, as span extraction slices it: one passage, or the test fails."""
    [part] = NumberedSnapshot(loaded.normalized).evidence_selection(selected.selection).parts
    return loaded.normalized.text[part.start : part.end]  # type: ignore[union-attr]


def _joined(first: int, last: int) -> str:
    return "\n\n".join(PARAGRAPHS[first - 1 : last])


@pytest.mark.parametrize(
    ("answer", "cut"),
    [
        pytest.param((2, 4), (2, 4), id="starts-earlier"),
        pytest.param((3, 5), (3, 5), id="ends-later"),
        pytest.param((1, 6), (1, 6), id="both-ends"),
        pytest.param((3, 4), (3, 4), id="already-right"),
        pytest.param((4, 4), (3, 4), id="a-later-start-is-ignored"),
        pytest.param((3, 3), (3, 4), id="an-earlier-end-is-ignored"),
        pytest.param((4, 6), (3, 6), id="one-end-ignored-and-the-other-kept"),
        pytest.param((1, 3), (1, 4), id="the-other-end-ignored"),
    ],
)
async def test_the_cut_is_one_run_of_whole_paragraphs_that_holds_the_first_cut(
    registry: PromptRegistry, loaded: LoadedSnapshot, answer: tuple[int, int], cut: tuple[int, int]
) -> None:
    """A second look that shortened, moved or split a cut would lose evidence the first answer found."""
    selector, router = _selector(registry, [_selected(), _whole(*answer)])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select", "card.extend"]
    assert _cut(loaded, selected) == _joined(*cut)
    look = selected.second_look
    assert look is not None
    assert (look.first_paragraph, look.last_paragraph) == FIRST_CUT


OUT_OF_THE_ARTICLE: Final = _whole(3, 7)
BACKWARDS: Final = _whole(4, 3)
APART: Final = _whole(5, 6)
NOT_AN_ANSWER: Final[dict[str, JsonValue]] = {"first_paragraph": 3}


@pytest.mark.parametrize(
    "unusable",
    [
        pytest.param(OUT_OF_THE_ARTICLE, id="a-paragraph-the-article-has-not"),
        pytest.param(BACKWARDS, id="backwards"),
        pytest.param(APART, id="apart-from-the-first-cut"),
        pytest.param(NOT_AN_ANSWER, id="not-the-schema"),
    ],
)
async def test_an_unusable_answer_leaves_the_first_cut_and_refuses_no_card(
    registry: PromptRegistry, loaded: LoadedSnapshot, unusable: dict[str, JsonValue]
) -> None:
    selector, router = _selector(registry, [_selected(), unusable, unusable])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select", "card.extend", "model.repair"]
    assert _cut(loaded, selected) == _joined(*FIRST_CUT)
    assert selected.second_look == SecondLook(first_paragraph=3, last_paragraph=4, metadata=None)


async def test_an_answer_repaired_once_is_used(registry: PromptRegistry, loaded: LoadedSnapshot) -> None:
    selector, _ = _selector(registry, [_selected(), APART, _whole(3, 5)])

    assert _cut(loaded, await selector.select(loaded, NEED)) == _joined(3, 5)


async def test_a_provider_that_cannot_answer_is_an_error_not_a_first_cut(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """Kept as the first cut, an outage or a spent budget would be scored as the second look's answer."""
    selector, _ = _selector(registry, [_selected(), ProviderUnavailable("anthropic_api", "down")])

    with pytest.raises(ProviderUnavailable):
        await selector.select(loaded, NEED)


@pytest.mark.parametrize("card_type", [None, CardType.IMPACT])
async def test_the_model_is_shown_the_article_the_need_the_type_and_the_cut_s_two_ends(
    registry: PromptRegistry, loaded: LoadedSnapshot, card_type: CardType | None
) -> None:
    selector, router = _selector(registry, [_selected(), _whole(3, 4)])

    await selector.select(loaded, NEED, card_type)

    prompt = router.calls[1].prompt
    assert prompt == ModelPrompt(
        prompt_id=CARD_EXTEND_PROMPT_ID,
        prompt_version=EXTEND,
        variables={
            "research_need": NEED,
            "card_type": None if card_type is None else "impact",
            "first_paragraph": 3,
            "last_paragraph": 4,
            "numbered_snapshot": NumberedSnapshot(loaded.normalized).render(),
        },
    )
    user = registry.render(prompt).user
    assert "The first cut: paragraphs 3 to 4\n" in user
    assert ("Card type: impact\n" in user) is (card_type is not None)
    assert ("Card type" in user) is (card_type is not None)


async def test_a_cutter_not_told_to_takes_no_second_look_and_answers_as_before(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """Off is the default: the same calls, and a selection whose every field is one it had before."""
    selector = CardSelector(StructuredOutputGuard(router := ScriptedModelRouter([_selected()]), registry))

    selected = await selector.select(loaded, NEED, CardType.IMPACT)

    assert _asked(router) == ["card.select"]
    assert set(selected.model_dump()) == {"snapshot_id", "selection", "metadata", "characters_joined"}
    assert _cut(loaded, selected) == _joined(*FIRST_CUT)


async def test_a_cut_left_as_it_was_is_marked_up_by_the_same_request_as_without_a_second_look(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """The recorded markup of an unchanged cut is then reused, not paid for again."""
    without, plain = _selector(registry, [_selected(), MARKUP], None)
    looked, second = _selector(registry, [_selected(), _whole(3, 4), MARKUP])
    longer, third = _selector(registry, [_selected(), _whole(3, 5), MARKUP])

    for selector in (without, looked, longer):
        await selector.mark_up(loaded, await selector.select(loaded, NEED), NEED)

    assert second.calls[-1].prompt == plain.calls[-1].prompt
    assert "[P5.S1]" in str(third.calls[-1].prompt.variables["numbered_passages"])
    assert "[P5.S1]" not in str(second.calls[-1].prompt.variables["numbered_passages"])


def test_the_answer_has_no_field_that_could_hold_text() -> None:
    """ADR-0006: a model names where evidence is, and never writes it."""
    properties = CutExtension.model_json_schema()["properties"]

    assert {name: field["type"] for name, field in properties.items()} == {
        "first_paragraph": "integer",
        "last_paragraph": "integer",
    }


def _apart_from_any(first: int, last: int) -> dict[str, JsonValue]:
    return _whole(last + 5000, last + 5000 + first)


class _SecondLooks(FakeModelRouter):
    """The committed answers for the news article, and an answer to `card.extend` made from its request."""

    def __init__(self, answer: Callable[[int, int], dict[str, JsonValue]]) -> None:
        super().__init__(MODEL_OUTPUTS)
        self._second = ScriptedModelRouter()
        self._answer = answer

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if schema is not CutExtension:
            return await super().generate_structured(task_class, prompt, schema, params)
        first, last = prompt.variables.get("first_paragraph", 1), prompt.variables.get("last_paragraph", 1)
        assert isinstance(first, int)
        assert isinstance(last, int)
        self._second.enqueue(self._answer(first, last))
        return await self._second.generate_structured(task_class, prompt, schema, params)


@pytest.mark.parametrize(
    ("answer", "recorded"),
    [
        pytest.param(_whole, ["card.select", "card.extend", "card.markup"], id="usable"),
        pytest.param(_apart_from_any, ["card.select", "card.markup"], id="unusable"),
    ],
)
async def test_a_card_records_each_call_that_shaped_it_and_is_verified_either_way(
    registry: PromptRegistry, answer: Callable[[int, int], dict[str, JsonValue]], recorded: list[str]
) -> None:
    """A lengthened card whose record named only card.select would misstate which call chose its text."""
    guard = StructuredOutputGuard(_SecondLooks(answer), registry)
    world = CardWorld(selector=CardSelector(guard, extend_version=EXTEND))
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert [made.prompt_id for made in result.metadata] == recorded
    assert result.is_verified
