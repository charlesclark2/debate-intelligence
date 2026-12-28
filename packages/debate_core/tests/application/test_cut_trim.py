"""Trimming a joined cut at its two ends: it can only shorten it, and a cutter not told to never asks.

v1-e09-t56, the PM's ruling of 2026-12-25. When `card.select` 1.1.0 names several passages, the cut is
everything from the first to the last. `card.trim` is shown that cut and answers with two paragraph numbers,
and the card is one unbroken run of the cut's own whole paragraphs, whatever the model answers.

The paragraphs are invented, and every expected slice is written out from them by number.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import JsonValue
from tests.fixtures.card.card_world import CardWorld, news_request

from debate_core.application.card_selection import CardSelector
from debate_core.application.errors import InvalidModelOutput, OutputProblem, ProviderUnavailable
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import ModelPrompt
from debate_core.evidence import far_passages
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CutTrim, GeneratedCardSelection, TrimLook
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"
TRIM: Final = "1.0.0"
NEED: Final = "Night buses keep shift workers employed"
PARAGRAPHS: Final = (
    "The council met on Tuesday.",
    "Night buses carry bakers to work before dawn.",
    "Without one, a baker loses the job.",
    "The council also discussed parks.",
    "Shops then open late.",
    "The meeting ended at nine.",
)
JOINED: Final = (2, 5)
"""The cut when `card.select` names paragraphs 2 and 5: 3 and 4 lie between them."""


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
        article_id="0ART0000000000000000000056",
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url="https://invented.example/night-buses",
        retrieved_at=FixedClock().now(),
        extractor_version="invented-extractor/1",
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        access_status=AccessStatus.ACCESSIBLE,
    )
    return await service.load(snapshot)


def _selected(*passages: tuple[int, int]) -> dict[str, JsonValue]:
    return {
        "passages": [
            {"first_paragraph": first, "last_paragraph": last, "start_offset": 0, "end_offset": None}
            for first, last in passages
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


SEVERAL: Final = _selected((2, 2), (5, 5))


def _card(first: int, last: int) -> dict[str, JsonValue]:
    """An answer whose card runs from `first` to `last`; its one label is about the whole cut."""
    return {
        "parts": [{"first_paragraph": JOINED[0], "last_paragraph": JOINED[1], "does": "argument"}],
        "first_paragraph": first,
        "last_paragraph": last,
    }


MARKUP: Final[dict[str, JsonValue]] = {
    "spans": [
        {
            "paragraph": 2,
            "first_sentence": 1,
            "last_sentence": 1,
            "first_word": 1,
            "last_word": 2,
            "style": "underline",
            "purpose": None,
        }
    ],
    "rationale": "The marks keep the service itself.",
}


def _selector(
    registry: PromptRegistry, answers: list[Any], trim_version: str | None = TRIM, **versions: Any
) -> tuple[CardSelector, ScriptedModelRouter]:
    router = ScriptedModelRouter(answers)
    guard = StructuredOutputGuard(router, registry)
    return CardSelector(guard, trim_version=trim_version, **versions), router


def _asked(router: ScriptedModelRouter) -> list[str]:
    return [call.prompt.prompt_id for call in router.calls]


def _cut(loaded: LoadedSnapshot, selected: GeneratedCardSelection) -> str:
    """The text the cut quotes, as span extraction slices it: one passage, or the test fails."""
    [part] = NumberedSnapshot(loaded.normalized).evidence_selection(selected.selection).parts
    return loaded.normalized.text[part.start : part.end]  # type: ignore[union-attr]


def _text(first: int, last: int) -> str:
    return "\n\n".join(PARAGRAPHS[first - 1 : last])


@pytest.mark.parametrize(
    ("answer", "card"),
    [
        pytest.param((3, 5), (3, 5), id="starts-later"),
        pytest.param((2, 3), (2, 3), id="ends-earlier"),
        pytest.param((3, 3), (3, 3), id="one-paragraph-from-between-the-passages"),
        pytest.param((2, 5), (2, 5), id="already-right"),
        pytest.param((1, 3), (2, 3), id="an-earlier-start-adds-nothing"),
        pytest.param((3, 6), (3, 5), id="a-later-end-adds-nothing"),
        pytest.param((1, 40), (2, 5), id="numbers-outside-are-the-cut-s-own-ends"),
    ],
)
async def test_the_card_is_one_run_of_whole_paragraphs_inside_the_joined_cut(
    registry: PromptRegistry, loaded: LoadedSnapshot, answer: tuple[int, int], card: tuple[int, int]
) -> None:
    """A trim that added, moved or split a cut would quote text the first answer never chose."""
    selector, router = _selector(registry, [SEVERAL, _card(*answer)])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select", "card.trim"]
    assert _cut(loaded, selected) == _text(*card)
    assert selected.trim is not None
    assert (selected.trim.first_paragraph, selected.trim.last_paragraph) == JOINED


@pytest.mark.parametrize(
    ("answer", "joins"),
    [
        pytest.param((1, 6), True, id="nothing-cut-off"),
        pytest.param((3, 6), False, id="the-far-gap-s-start-cut-off"),
        pytest.param((1, 3), False, id="the-far-gap-s-end-cut-off"),
        pytest.param((4, 6), False, id="all-of-the-far-gap-cut-off"),
        pytest.param((2, 5), True, id="only-a-near-gap-cut-off"),
    ],
)
async def test_a_far_gap_a_trim_cut_off_the_card_does_not_count(
    registry: PromptRegistry,
    loaded: LoadedSnapshot,
    monkeypatch: pytest.MonkeyPatch,
    answer: tuple[int, int],
    joins: bool,
) -> None:
    """`v1-e42-t22`. Paragraphs 2, 5 and 6 are chosen: the gap of 3 and 4 is far, and 5 touches 6."""
    monkeypatch.setattr(far_passages, "FAR_APART_CHARACTERS", 60)
    selector, _ = _selector(registry, [_selected((2, 2), (5, 5), (6, 6)), _card(*answer)])

    assert (await selector.select(loaded, NEED)).joins_distant_parts is joins


def _cut_off(prompt_id: str) -> InvalidModelOutput:
    """What both providers raise for an answer that stopped at the token limit."""
    stopped = OutputProblem(loc=(), msg="the model stopped with 'max_tokens'", type="unfinished_answer")
    return InvalidModelOutput(prompt_id, TRIM, "the answer is not finished", problems=(stopped,))


@pytest.mark.parametrize(
    "unusable",
    [
        pytest.param([_card(3, 2)] * 2, id="backwards"),
        pytest.param([_card(6, 6)] * 2, id="past-the-cut"),
        pytest.param([_card(1, 1)] * 2, id="before-the-cut"),
        pytest.param([{"first_paragraph": 2, "last_paragraph": 3}] * 2, id="not-the-schema"),
        pytest.param([_cut_off("card.trim"), _cut_off("model.repair")], id="cut-off-at-the-token-limit"),
    ],
)
async def test_an_unusable_answer_leaves_the_cut_whole_and_refuses_no_card(
    registry: PromptRegistry, loaded: LoadedSnapshot, unusable: list[Any]
) -> None:
    selector, router = _selector(registry, [SEVERAL, *unusable])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select", "card.trim", "model.repair"]
    assert _cut(loaded, selected) == _text(*JOINED)
    assert selected.trim == TrimLook(first_paragraph=2, last_paragraph=5, metadata=None)


async def test_an_answer_repaired_once_is_used_and_both_calls_have_the_step_s_own_limit(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """At the route's own limit the budget guard would hold $0.25 a call against a student's $0.75."""
    selector, router = _selector(registry, [SEVERAL, _card(6, 6), _card(2, 3)])

    assert _cut(loaded, await selector.select(loaded, NEED)) == _text(2, 3)
    select, trim, repair = (call.params for call in router.calls)
    assert select is None or select.max_tokens is None
    assert trim is not None
    assert repair is not None
    assert (trim.max_tokens, repair.max_tokens) == (2048, 2048)


async def test_a_provider_that_cannot_answer_is_an_error_not_a_whole_cut(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """Kept as the whole cut, an outage or a spent budget would be scored as the step's answer."""
    selector, _ = _selector(registry, [SEVERAL, ProviderUnavailable("bedrock", "down")])

    with pytest.raises(ProviderUnavailable):
        await selector.select(loaded, NEED)


async def test_the_model_is_shown_the_need_and_the_cut_and_not_the_rest_of_the_article(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    selector, router = _selector(registry, [SEVERAL, _card(2, 5)])

    await selector.select(loaded, NEED)

    prompt = router.calls[1].prompt
    assert prompt == ModelPrompt(
        prompt_id="card.trim",
        prompt_version=TRIM,
        variables={
            "research_need": NEED,
            "first_paragraph": 2,
            "last_paragraph": 5,
            "numbered_passages": "\n\n".join(f"[P{n}] {PARAGRAPHS[n - 1]}" for n in (2, 3, 4, 5)),
        },
    )
    user = registry.render(prompt).user
    assert "The cut: paragraphs 2 to 5\n" in user
    assert PARAGRAPHS[3] in user


@pytest.mark.parametrize(
    ("first_answer", "trim_version"),
    [pytest.param(_selected((2, 5)), TRIM, id="one-passage"), pytest.param(SEVERAL, None, id="not-told-to")],
)
async def test_a_cut_of_one_passage_and_a_cutter_not_told_to_ask_nothing_more(
    registry: PromptRegistry,
    loaded: LoadedSnapshot,
    first_answer: dict[str, JsonValue],
    trim_version: str | None,
) -> None:
    """Off is the default: the same calls, and a selection whose every field is one it had before."""
    selector, router = _selector(registry, [first_answer], trim_version)

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select"]
    assert set(selected.model_dump()) == {"snapshot_id", "selection", "metadata", "characters_joined"}
    assert _cut(loaded, selected) == _text(*JOINED)


async def test_a_typed_cut_another_version_made_is_not_trimmed(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """The step is measured on 1.1.0's cuts alone, and a typed version cuts otherwise."""
    selector, router = _selector(registry, [SEVERAL], typed_select_version="1.4.0")

    await selector.select(loaded, NEED, CardType.LINK)

    assert [(call.prompt.prompt_id, call.prompt.prompt_version) for call in router.calls] == [
        ("card.select", "1.4.0")
    ]


@pytest.mark.parametrize(
    ("versions", "named"),
    [
        ({"select_version": "1.2.0"}, "card.select 1.1.0, not 1.2.0"),
        ({"extend_version": "1.0.0"}, "not both"),
    ],
    ids=["another-select-version", "beside-a-second-look"],
)
def test_a_trim_nothing_has_measured_is_refused_before_any_call(
    registry: PromptRegistry, versions: dict[str, str], named: str
) -> None:
    with pytest.raises(ValueError, match=named):
        _selector(registry, [], **versions)


async def test_a_cut_left_whole_is_marked_up_by_the_same_request_as_without_a_trim(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """The recorded markup of an unchanged cut is then reused, not paid for again."""
    without, plain = _selector(registry, [SEVERAL, MARKUP], None)
    whole, second = _selector(registry, [SEVERAL, _card(2, 5), MARKUP])
    shorter, third = _selector(registry, [SEVERAL, _card(2, 3), MARKUP])

    for selector in (without, whole, shorter):
        await selector.mark_up(loaded, await selector.select(loaded, NEED), NEED)

    assert second.calls[-1].prompt == plain.calls[-1].prompt
    assert PARAGRAPHS[4] not in str(third.calls[-1].prompt.variables["numbered_passages"])


def test_the_answer_has_no_field_that_could_hold_free_text() -> None:
    """ADR-0006: a model names where evidence is, and never writes it."""
    schema = CutTrim.model_json_schema()
    part = schema["$defs"]["CutPart"]["properties"]

    assert {name: field.get("type") for name, field in schema["properties"].items()} == {
        "parts": "array",
        "first_paragraph": "integer",
        "last_paragraph": "integer",
    }
    assert part.keys() == {"first_paragraph", "last_paragraph", "does"}
    assert schema["$defs"]["CutPartKind"]["enum"] == ["argument", "setup", "aside", "elsewhere"]


@pytest.mark.parametrize(
    ("answers", "recorded"),
    [
        pytest.param([_card(2, 3)], ["card.select", "card.trim", "card.markup"], id="usable"),
        pytest.param([_card(3, 2)] * 2, ["card.select", "card.markup"], id="unusable"),
    ],
)
async def test_a_card_records_each_call_that_shaped_it_and_is_verified_either_way(
    registry: PromptRegistry, answers: list[Any], recorded: list[str]
) -> None:
    """A shortened card whose record named only card.select would misstate which call chose its text."""
    selector, _ = _selector(registry, [SEVERAL, *answers, MARKUP])
    world = CardWorld(selector=selector)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert [made.prompt_id for made in result.metadata] == recorded
    assert result.is_verified
