"""Passages that lie far apart are asked about once more, for one passage (v1-e09-t73).

The second question is `card.select_again`: the first request unchanged, then a note that asks for the one
passage that best supports the need. Its answer takes the first one's place only by five rules that code can
check. In every other case the first cut is kept whole.

The article is invented. The gap between its first and third paragraphs is the second one and the two blank
lines round it, so its length is the second paragraph's plus four.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.card.card_world import CardWorld, news_request

from debate_core.application.budget import BudgetExceededError
from debate_core.application.card_selection import CardSelector
from debate_core.application.card_types import CutResult
from debate_core.application.cut_jobs.limits import CutTookTooLong
from debate_core.application.errors import ModelUnavailableError
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.evidence import far_passages
from debate_core.evidence.selection_contract import GeneratedCardSelection, SecondSelection
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"
NEED: Final = "Night buses keep shift workers employed"
AT_THE_DISTANCE: Final = 4996
"""The second paragraph's length that makes the gap exactly 5,000 characters."""

NOTE: Final = (
    "A previous answer to this request named passages that lie far apart in the source. A card is one "
    "unbroken run of the source, so that card would also hold everything between them. Answer the request "
    "again with exactly one passage: the one run of whole paragraphs that best supports the research "
    "need, with the reasons and the context the instructions ask for. When the source makes the argument "
    "in two places far apart, choose the place that makes the need's claim most directly and fully, and "
    "leave the other out. When the argument truly runs on through the text between them, name that whole "
    "run as the one passage."
)
"""What the second question adds to the first, word for word, as the PM ruled on it."""


def _answer(*passages: tuple[int, int], alignment: str = "direct") -> dict[str, Any]:
    """A `card.select` answer naming whole paragraphs, each passage as (first, last)."""
    return {
        "passages": [
            {"first_paragraph": first, "last_paragraph": last, "start_offset": 0, "end_offset": None}
            for first, last in passages
        ],
        "tag": {
            "text": "Late transport keeps people in jobs",
            "argument_role": "link",
            "need_alignment": alignment,
            "confidence": 0.7,
        },
        "rationale": "It ties the bus to the job.",
        "confidence": 0.7,
    }


APART: Final = _answer((1, 1), (3, 3))
NEARBY: Final = _answer((3, 3))
NOT_SHOWN: Final = _answer((9, 9))
"""A paragraph the article does not hold: the guard refuses it."""

SPARE: Final = [NEARBY] * 3
"""Queued last, so that a call too many fails an assertion and not an empty script."""

type Select = Callable[..., Awaitable[tuple[GeneratedCardSelection, ScriptedModelRouter]]]


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS)


async def _loaded(second_paragraph: int) -> LoadedSnapshot:
    text = "\n\n".join(
        (
            "Night buses carry bakers to work.",
            ("The depot opened in spring. " * 400)[: second_paragraph - 1] + ".",
            "Without a bus a baker soon loses the job.",
            "The council met on Tuesday.",
            "Fares pay for the late drivers.",
        )
    )
    service = SnapshotService(
        blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
    )
    snapshot = await service.create(
        article_id="0ART0000000000000000000073",
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url="https://invented.example/night-buses",
        retrieved_at=FixedClock().now(),
        extractor_version="invented-extractor/1",
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        access_status=AccessStatus.ACCESSIBLE,
    )
    return await service.load(snapshot)


@pytest.fixture
def select(registry: PromptRegistry) -> Select:
    async def selected(
        *answers: Any, second_paragraph: int = AT_THE_DISTANCE + 1, again: str | None = "1.0.0"
    ) -> tuple[GeneratedCardSelection, ScriptedModelRouter]:
        router = ScriptedModelRouter([*answers, *SPARE])
        selector = CardSelector(
            StructuredOutputGuard(router, registry), select_version="1.1.0", select_again_version=again
        )
        return await selector.select(await _loaded(second_paragraph), NEED), router

    return selected


def _asked(router: ScriptedModelRouter) -> list[str]:
    """The prompts asked after the first `card.select`."""
    return [call.prompt.prompt_id for call in router.calls[1:]]


def _paragraphs(selected: GeneratedCardSelection) -> list[tuple[int, int]]:
    return [(passage.first_paragraph, passage.last_paragraph) for passage in selected.selection.passages]


def _second(selected: GeneratedCardSelection) -> SecondSelection | None:
    return None if selected.selected_again is None else selected.selected_again.second


def _second_call(selected: GeneratedCardSelection) -> str | None:
    """The prompt the kept second answer came from, as the selection's record names it."""
    again = selected.selected_again
    return None if again is None or again.metadata is None else again.metadata.prompt_id


# --------------------------------------------------------------------------------------------
# When the model is asked again, and what it is sent
# --------------------------------------------------------------------------------------------


async def test_a_gap_of_one_character_over_the_distance_is_asked_about_once(select: Select) -> None:
    selected, router = await select(APART, NEARBY)

    assert _asked(router) == ["card.select_again"]
    assert _paragraphs(selected) == [(3, 3)]
    assert _second(selected) is SecondSelection.KEPT
    assert (selected.characters_joined, selected.joins_distant_parts) == (0, False)
    assert (selected.metadata.prompt_id, selected.metadata.prompt_version) == ("card.select", "1.1.0")
    assert _second_call(selected) == "card.select_again"


@pytest.mark.parametrize(
    ("first", "options"),
    [
        pytest.param(APART, {"second_paragraph": AT_THE_DISTANCE}, id="a gap of exactly the distance"),
        pytest.param(_answer((1, 3)), {}, id="one passage as long as the joined card"),
        pytest.param(APART, {"again": None}, id="the step off, as it is by default"),
        pytest.param(_answer((1, 1), (3, 3), alignment="tangential"), {}, id="evidence no card is made of"),
    ],
)
async def test_nothing_is_asked(select: Select, first: Any, options: dict[str, Any]) -> None:
    selected, router = await select(first, **options)

    assert _asked(router) == []
    assert _paragraphs(selected) == [(1, 3)]
    assert "selected_again" not in selected.model_dump(mode="json")


async def test_the_second_question_is_the_first_request_unchanged_and_then_the_note(
    select: Select, registry: PromptRegistry
) -> None:
    _, router = await select(APART, NEARBY)

    first, again = (registry.render(call.prompt) for call in router.calls)
    assert again.system == first.system
    assert again.user == f"{first.user}\n\n{NOTE}"
    assert router.calls[1].params.max_tokens == 2048


# --------------------------------------------------------------------------------------------
# When the second answer takes the first one's place
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "second"),
    [
        pytest.param(_answer((1, 1), (3, 3), (5, 5)), _answer((3, 5)), id="it holds only a small gap"),
        pytest.param(APART, _answer((3, 4)), id="it shares one paragraph and adds another"),
        pytest.param(
            _answer((1, 1), (3, 3), alignment="partial"),
            _answer((1, 1), alignment="partial"),
            id="it supports the need as much",
        ),
    ],
)
async def test_a_better_second_answer_is_the_selection(select: Select, first: Any, second: Any) -> None:
    selected, _ = await select(first, second)

    assert _second(selected) is SecondSelection.KEPT
    assert _paragraphs(selected) == [
        (passage["first_paragraph"], passage["last_paragraph"]) for passage in second["passages"]
    ]


@pytest.mark.parametrize(
    ("answers", "became"),
    [
        pytest.param([_answer((1, 1), (3, 3))], SecondSelection.SEVERAL_PASSAGES, id="several again"),
        pytest.param([_answer((3, 3), (4, 4))], SecondSelection.SEVERAL_PASSAGES, id="two that touch"),
        pytest.param([_answer((4, 5))], SecondSelection.ELSEWHERE, id="a third place"),
        pytest.param([_answer((1, 3))], SecondSelection.HOLDS_A_FAR_GAP, id="the whole run"),
        pytest.param(
            [_answer((1, 2))], SecondSelection.HOLDS_A_FAR_GAP, id="the gap but for its last blank line"
        ),
        pytest.param(
            [_answer((3, 3), alignment="partial")], SecondSelection.SUPPORTS_LESS, id="weaker support"
        ),
        pytest.param([NOT_SHOWN, NOT_SHOWN], SecondSelection.UNUSABLE, id="refused, and so is its repair"),
        pytest.param(
            [ModelUnavailableError("fake", "fake-model", "down")],
            SecondSelection.NOT_GIVEN,
            id="the provider is down",
        ),
        pytest.param(
            [
                BudgetExceededError(
                    limit_name="per-run", limit_usd=0.75, spent_usd=0.6, ceiling_usd=0.26, model_id="fake"
                )
            ],
            SecondSelection.NOT_GIVEN,
            id="over budget",
        ),
        pytest.param([CutTookTooLong()], SecondSelection.NOT_GIVEN, id="the job is out of time"),
    ],
)
async def test_the_first_cut_is_kept_whole_otherwise(
    select: Select, answers: list[Any], became: SecondSelection
) -> None:
    unasked, _ = await select(APART, again=None)
    selected, _ = await select(APART, *answers)

    assert _second(selected) is became
    assert selected.selection == unasked.selection
    assert selected.characters_joined == unasked.characters_joined == AT_THE_DISTANCE + 5
    assert selected.joins_distant_parts is unasked.joins_distant_parts is True
    assert _second_call(selected) is None


async def test_a_second_answer_the_guard_refuses_once_is_repaired_and_kept(select: Select) -> None:
    selected, router = await select(APART, NOT_SHOWN, NEARBY)

    assert _asked(router) == ["card.select_again", "model.repair"]
    assert _second(selected) is SecondSelection.KEPT


@pytest.fixture
def cut_news(
    registry: PromptRegistry, monkeypatch: pytest.MonkeyPatch
) -> Callable[..., Awaitable[CutResult]]:
    """Cuts a card from the invented news article, whose passages are apart once the distance is lowered."""
    monkeypatch.setattr(far_passages, "FAR_APART_CHARACTERS", 10)
    span = {"paragraph": 3, "start_offset": 0, "end_offset": 20, "style": "underline", "purpose": None}
    markup = {"spans": [span], "rationale": "It keeps the job."}

    async def cut(*seconds: Any, again: str | None = "1.0.0") -> CutResult:
        router = ScriptedModelRouter([APART, *seconds, markup])
        selector = CardSelector(
            StructuredOutputGuard(router, registry), markup_version="1.1.0", select_again_version=again
        )
        world = CardWorld(selector=selector)
        source = await world.add_page("news-article")
        return await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    return cut


async def test_a_card_records_the_second_call_when_it_chose_the_evidence(
    cut_news: Callable[..., Awaitable[CutResult]],
) -> None:
    cut = await cut_news(NEARBY)

    assert [made.prompt_id for made in cut.metadata] == ["card.select", "card.select_again", "card.markup"]
    assert cut.characters_joined == 0


@pytest.mark.parametrize(
    "seconds",
    [
        pytest.param([APART], id="not better"),
        pytest.param([NOT_SHOWN, NOT_SHOWN], id="refused"),
        pytest.param([ModelUnavailableError("fake", "fake-model", "down")], id="not given"),
    ],
)
async def test_a_card_whose_second_answer_is_not_kept_is_the_first_byte_for_byte(
    cut_news: Callable[..., Awaitable[CutResult]], seconds: list[Any]
) -> None:
    """All but the random id each cut gives its marks. `characters_joined` is what the warning beside a
    joined card is made from (v1-e09-t43)."""
    ids = {"spans": {"__all__": {"span_id"}}}
    first, cut = await cut_news(again=None), await cut_news(*seconds)

    assert cut.card.model_dump_json(exclude=ids) == first.card.model_dump_json(exclude=ids)
    assert cut.characters_joined == first.characters_joined > 0


@pytest.mark.parametrize(("extend", "trim"), [("1.0.0", None), (None, "1.0.0")], ids=["look", "trim"])
def test_the_question_is_not_set_beside_a_second_look_or_a_trim(
    registry: PromptRegistry, extend: str | None, trim: str | None
) -> None:
    with pytest.raises(ValueError, match="not both"):
        CardSelector(
            StructuredOutputGuard(ScriptedModelRouter([]), registry),
            select_again_version="1.0.0",
            extend_version=extend,
            trim_version=trim,
        )
