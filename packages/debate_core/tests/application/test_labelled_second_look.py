"""A second look that labels what it passes: only at a cut of one passage, and its labels end the card.

v1-e09-t56, the PM's ruling of 2026-12-26. `card.extend` 2.0.0 works outwards from a cut `card.select` 1.1.0
named as one passage, labels each part it passes, then answers with the whole card's first and last paragraph.
When those numbers and its labels disagree, the card ends at the last part labelled `argument` or `setup` on
that side, and never inside the first cut.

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
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import (
    GeneratedCardSelection,
    LabelledCutExtension,
    OverruledNumber,
    SecondLook,
)
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"
EXTEND: Final = "2.0.0"
NEED: Final = "Night buses keep shift workers employed"
PARAGRAPHS: Final = (
    "The council met on Tuesday.",
    "It first discussed parks.",
    "Bakers start work before dawn.",
    "They live far from the shops.",
    "Night buses carry them there.",
    "Without one, a baker loses the job.",
    "Shops then open late.",
    "A second town found the same.",
    "Empty shops then close for good.",
)
FIRST_CUT: Final = (5, 6)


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
        article_id="0ART0000000000000000000057",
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


ONE: Final = _selected(FIRST_CUT)

type Part = tuple[int, int, str]

STOP: Final = OverruledNumber.REPEATS_OR_ELSEWHERE
ASIDE: Final = OverruledNumber.ASIDE
NO_LABEL: Final = OverruledNumber.NO_LABEL
SHORT: Final = OverruledNumber.SHORT_OF_ITS_LABELS


def _card(first: int, last: int, before: list[Part], after: list[Part]) -> dict[str, JsonValue]:
    def parts(side: list[Part]) -> list[JsonValue]:
        return [{"first_paragraph": a, "last_paragraph": b, "does": does} for a, b, does in side]

    return {
        "before": parts(before),
        "after": parts(after),
        "first_paragraph": first,
        "last_paragraph": last,
    }


UNCHANGED: Final = _card(*FIRST_CUT, [(4, 4, "elsewhere")], [(7, 7, "elsewhere")])


def _selector(
    registry: PromptRegistry, answers: list[Any], **versions: Any
) -> tuple[CardSelector, ScriptedModelRouter]:
    router = ScriptedModelRouter(answers)
    guard = StructuredOutputGuard(router, registry)
    return CardSelector(guard, extend_version=EXTEND, **versions), router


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
        pytest.param(
            _card(3, 7, [(4, 4, "argument"), (3, 3, "setup"), (1, 2, "elsewhere")], [(7, 7, "argument")]),
            (3, 7),
            id="longer-at-both-ends-short-of-its-stops",
        ),
        pytest.param(
            _card(3, 9, [(3, 4, "setup")], [(7, 7, "argument"), (8, 8, "aside"), (9, 9, "argument")]),
            (3, 9),
            id="goes-through-an-aside",
        ),
        pytest.param(UNCHANGED, FIRST_CUT, id="already-right"),
        pytest.param(_card(3, 6, [(3, 4, "argument")], []), (3, 6), id="leaves-the-other-end"),
        pytest.param(
            _card(6, 5, [], []) | {"first_paragraph": 6, "last_paragraph": 6}, FIRST_CUT, id="never-shorter"
        ),
    ],
)
async def test_numbers_that_agree_with_their_labels_are_the_card_s_ends(
    registry: PromptRegistry, loaded: LoadedSnapshot, answer: dict[str, JsonValue], card: tuple[int, int]
) -> None:
    selector, router = _selector(registry, [ONE, answer])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select", "card.extend"]
    assert _cut(loaded, selected) == _text(*card)
    look = selected.second_look
    assert look is not None
    assert (look.first_paragraph, look.last_paragraph) == FIRST_CUT
    assert look.overruled == ()


@pytest.mark.parametrize(
    ("answer", "card", "overruled"),
    [
        pytest.param(
            _card(1, 6, [(3, 4, "argument"), (2, 2, "elsewhere"), (1, 1, "setup")], []),
            (3, 6),
            [STOP],
            id="support-beyond-the-stop-is-another-card",
        ),
        pytest.param(
            _card(5, 9, [], [(7, 7, "setup"), (8, 9, "repeats")]), (5, 7), [STOP], id="a-repeat-after"
        ),
        pytest.param(_card(4, 6, [(4, 4, "elsewhere")], []), FIRST_CUT, [STOP], id="next-to-the-cut"),
        pytest.param(
            _card(1, 9, [(3, 4, "aside"), (1, 2, "elsewhere")], [(7, 8, "repeats"), (9, 9, "argument")]),
            FIRST_CUT,
            [STOP, STOP],
            id="both-ends-with-nothing-to-keep",
        ),
        pytest.param(
            _card(1, 6, [(1, 1, "setup"), (2, 2, "repeats"), (3, 4, "argument")], []),
            (3, 6),
            [STOP],
            id="parts-listed-in-reading-order",
        ),
        pytest.param(
            _card(2, 6, [(1, 4, "argument"), (2, 2, "elsewhere")], []),
            (3, 6),
            [STOP],
            id="labels-that-overlap",
        ),
        pytest.param(
            _card(5, 8, [], [(5, 8, "repeats"), (7, 7, "argument")]),
            FIRST_CUT,
            [STOP],
            id="a-stop-over-the-cut",
        ),
        pytest.param(
            _card(3, 6, [(4, 4, "argument"), (3, 3, "aside")], []), (4, 6), [ASIDE], id="ends-on-an-aside"
        ),
        pytest.param(
            _card(5, 9, [], [(7, 7, "aside"), (8, 8, "elsewhere")]),
            FIRST_CUT,
            [STOP],
            id="a-stop-after-an-aside",
        ),
        pytest.param(_card(3, 9, [], []), FIRST_CUT, [NO_LABEL, NO_LABEL], id="labels-nothing-it-takes-in"),
        pytest.param(
            _card(5, 9, [], [(7, 7, "argument"), (8, 8, "aside")]),
            (5, 7),
            [NO_LABEL],
            id="ends-past-its-labels",
        ),
        pytest.param(
            _card(3, 6, [(2, 4, "setup"), (1, 1, "elsewhere")], []),
            (2, 6),
            [SHORT],
            id="stops-short-of-its-label",
        ),
        pytest.param(
            _card(5, 9, [(4, 4, "argument")], [(7, 9, "aside")]),
            (4, 6),
            [SHORT, ASIDE],
            id="each-end-on-its-own",
        ),
    ],
)
async def test_where_a_number_and_the_labels_disagree_the_labels_set_that_end(
    registry: PromptRegistry,
    loaded: LoadedSnapshot,
    answer: dict[str, JsonValue],
    card: tuple[int, int],
    overruled: list[OverruledNumber],
) -> None:
    """The PM's ruling of 2026-12-26: the card ends at the last part labelled argument or setup on that side,
    short of any stop, and never inside the first cut. Each kind is counted apart."""
    selector, _ = _selector(registry, [ONE, answer])

    selected = await selector.select(loaded, NEED)

    assert _cut(loaded, selected) == _text(*card)
    look = selected.second_look
    assert look is not None
    assert list(look.overruled) == overruled


async def test_a_label_far_outside_the_article_is_read_as_far_as_the_article_goes(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """Its labels are never a reason to refuse an answer, and a wild number must not be counted up to."""
    selector, _ = _selector(registry, [ONE, _card(5, 9, [], [(7, 10**12, "argument")])])

    selected = await selector.select(loaded, NEED)

    assert _cut(loaded, selected) == _text(5, 9)
    assert selected.second_look is not None
    assert selected.second_look.overruled == ()


NOT_THE_SCHEMA: dict[str, JsonValue] = {"before": [], "after": []}


def _cut_off(prompt_id: str) -> InvalidModelOutput:
    """What both providers raise for an answer that stopped at the token limit."""
    stopped = OutputProblem(loc=(), msg="the model stopped with 'max_tokens'", type="unfinished_answer")
    return InvalidModelOutput(prompt_id, EXTEND, "the answer is not finished", problems=(stopped,))


@pytest.mark.parametrize(
    "unusable",
    [
        pytest.param([_card(5, 10, [], [])] * 2, id="a-paragraph-the-article-has-not"),
        pytest.param([_card(8, 9, [], [])] * 2, id="apart-from-the-first-cut"),
        pytest.param([NOT_THE_SCHEMA] * 2, id="not-the-schema"),
        pytest.param([_cut_off("card.extend"), _cut_off("model.repair")], id="cut-off-at-the-token-limit"),
    ],
)
async def test_an_unusable_answer_leaves_the_first_cut_and_refuses_no_card(
    registry: PromptRegistry, loaded: LoadedSnapshot, unusable: list[Any]
) -> None:
    selector, router = _selector(registry, [ONE, *unusable])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select", "card.extend", "model.repair"]
    assert _cut(loaded, selected) == _text(*FIRST_CUT)
    assert selected.second_look == SecondLook(first_paragraph=5, last_paragraph=6, metadata=None)


async def test_a_provider_that_cannot_answer_is_an_error_not_a_first_cut(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    selector, _ = _selector(registry, [ONE, ProviderUnavailable("bedrock", "down")])

    with pytest.raises(ProviderUnavailable):
        await selector.select(loaded, NEED)


async def test_the_look_and_its_repair_have_the_step_s_own_token_limit(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """At the route's own limit the first call alone would hold $0.64 of a student's $0.75."""
    selector, router = _selector(registry, [ONE, _card(8, 9, [], []), UNCHANGED])

    await selector.select(loaded, NEED)

    select, look, repair = (call.params for call in router.calls)
    assert select is None or select.max_tokens is None
    assert look is not None
    assert repair is not None
    assert (look.max_tokens, repair.max_tokens) == (2048, 2048)


async def test_the_model_is_shown_the_need_the_whole_article_and_the_cut_s_two_ends(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    selector, router = _selector(registry, [ONE, UNCHANGED])

    await selector.select(loaded, NEED, CardType.IMPACT)

    prompt = router.calls[1].prompt
    assert prompt == ModelPrompt(
        prompt_id="card.extend",
        prompt_version=EXTEND,
        variables={
            "research_need": NEED,
            "first_paragraph": 5,
            "last_paragraph": 6,
            "numbered_snapshot": NumberedSnapshot(loaded.normalized).render(),
        },
    )
    user = registry.render(prompt).user
    assert "The first cut: paragraphs 5 to 6\n" in user
    assert PARAGRAPHS[8] in user


async def test_a_cut_that_joined_several_passages_is_left_to_the_trim(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """The two steps are ruled on by themselves, so no card may be changed by both."""
    selector, router = _selector(registry, [_selected((5, 5), (7, 7))])

    selected = await selector.select(loaded, NEED)

    assert _asked(router) == ["card.select"]
    assert set(selected.model_dump()) == {"snapshot_id", "selection", "metadata", "characters_joined"}
    assert _cut(loaded, selected) == _text(5, 7)


async def test_a_typed_cut_another_version_made_is_given_no_look(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    selector, router = _selector(registry, [ONE], typed_select_version="1.4.0")

    await selector.select(loaded, NEED, CardType.LINK)

    assert _asked(router) == ["card.select"]


def test_a_look_at_another_version_s_cuts_is_refused_before_any_call(registry: PromptRegistry) -> None:
    with pytest.raises(ValueError, match=r"card\.extend 2\.0\.0 is asked about cuts of card\.select 1\.1\.0"):
        _selector(registry, [], select_version="1.2.0")


def test_the_answer_has_no_field_that_could_hold_free_text() -> None:
    """ADR-0006: a model names where evidence is, and never writes it."""
    schema = LabelledCutExtension.model_json_schema()
    part = schema["$defs"]["PassedPart"]["properties"]

    assert {name: field.get("type") for name, field in schema["properties"].items()} == {
        "before": "array",
        "after": "array",
        "first_paragraph": "integer",
        "last_paragraph": "integer",
    }
    assert part.keys() == {"first_paragraph", "last_paragraph", "does"}
    assert schema["$defs"]["PassedPartKind"]["enum"] == ["argument", "setup", "aside", "repeats", "elsewhere"]


async def test_a_card_a_look_lengthened_is_verified_and_names_the_look(registry: PromptRegistry) -> None:
    markup: dict[str, JsonValue] = {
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
    answers = [_selected((2, 2)), _card(2, 3, [], [(3, 3, "argument")]), markup]
    selector, _ = _selector(registry, answers)
    world = CardWorld(selector=selector)
    source = await world.add_page("news-article")

    result = await world.card_service.cut_card(news_request(source.snapshot.snapshot_id))

    assert [made.prompt_id for made in result.metadata] == ["card.select", "card.extend", "card.markup"]
    assert result.is_verified
