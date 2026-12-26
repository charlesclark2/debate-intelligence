"""A cut is one unbroken passage of whole paragraphs, at every `card.select` version (v1-e09-t43, the PM's
ruling of 2026-12-23; v1-e09-t25, the rulings Q1 B and Q2 A of 2026-12-17).

The coach's rule (v1-e09-t17's C5 and CQ2): a card never includes only part of a paragraph. The first
passage's start moves back, and the last passage's end forward, to their paragraph's edges; offsets
only, never text. And NSDA and WDCA rules allow nothing left out between a card's first and last words,
so what lies between two passages of one answer is cut too.

Every offset is counted by hand from the invented paragraphs, and every expected slice is written out
(`docs/process/working-agreements.md` §6).
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest
from hypothesis import event, given
from hypothesis import strategies as st

from debate_core.application.card_selection import CardSelector
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.evidence.card_types import CardType
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.paragraph_edges import (
    cut_partway_through_a_paragraph,
    join_passages,
    widen_to_paragraph_edges,
)
from debate_core.evidence.selection_contract import CardSelection, GeneratedCardSelection
from debate_core.evidence.selection_guard import selection_problems
from debate_core.integrations.models.prompt_lock import PromptLock
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"

# P1: "Salt"0-4 "marshes"5-12 "slow"13-17 "storm"18-23 "surge"24-29 "."29-30 "They"31-35 "feed"36-40
# "crabs"41-46 "."46-47. 47 characters.
P1: Final = "Salt marshes slow storm surge. They feed crabs."
# P2: "Towns"0-5 "drained"6-13 "them"14-18 "."18-19 "Floods"20-26 "rose"27-31 "."31-32. 32 characters.
P2: Final = "Towns drained them. Floods rose."
# P3: "Replanting"0-10 "works"11-16 "."16-17 "It"18-20 "is"21-23 "cheap"24-29 "."29-30. 30 characters.
P3: Final = "Replanting works. It is cheap."
PARAGRAPHS: Final = (P1, P2, P3)
SOURCE: Final = "\n\n".join(PARAGRAPHS)

NEED: Final = "Wetlands protect coastal towns"
RELEASED: Final = sorted(
    version
    for prompt_id, version in PromptLock.read(PROMPTS / "prompts.lock.json").versions
    if prompt_id == "card.select"
)
"""Every released `card.select` version, so a later one is held to the rule without a change here."""


def _loaded() -> LoadedSnapshot:
    async def create_and_load() -> LoadedSnapshot:
        service = SnapshotService(
            blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
        )
        snapshot = await service.create(
            article_id="0ART0000000000000000000001",
            raw_bytes=SOURCE.encode("utf-8"),
            extracted_text=SOURCE,
            canonical_url="https://invented.example/salt-marshes",
            retrieved_at=datetime(2026, 12, 17, 9, 0, tzinfo=UTC),
            extractor_version="invented-extractor/1",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
        )
        return await service.load(snapshot)

    loaded = asyncio.run(create_and_load())
    assert loaded.normalized.text == SOURCE
    return loaded


LOADED: Final = _loaded()
NUMBERED: Final = NumberedSnapshot(LOADED.normalized)

Edges = tuple[int, int, int, int | None]
"""One passage: first paragraph, start offset, last paragraph, end offset."""


def answer(*passages: Edges) -> dict[str, Any]:
    return {
        "passages": [
            {"first_paragraph": first, "start_offset": start, "last_paragraph": last, "end_offset": end}
            for first, start, last, end in passages
        ],
        "tag": {
            "text": "Coastal wetlands blunt flooding",
            "argument_role": "link",
            "need_alignment": "direct",
            "confidence": 0.7,
        },
        "rationale": "The paragraphs tie the wetlands to the water.",
        "confidence": 0.6,
    }


def selection(*passages: Edges) -> CardSelection:
    return CardSelection.model_validate(answer(*passages))


def edges_of(chosen: CardSelection) -> list[Edges]:
    return [
        (part.first_paragraph, part.start_offset, part.last_paragraph, part.end_offset)
        for part in chosen.passages
    ]


def cut_text(chosen: CardSelection) -> list[str]:
    """What each passage cuts, sliced from the source at the offsets the evidence is extracted at."""
    return [SOURCE[start:end] for start, end in (NUMBERED.passage_range(part) for part in chosen.passages)]


# =============================================================================================
# The move
# =============================================================================================


@pytest.mark.parametrize(
    ("answered", "moved", "text"),
    [
        pytest.param((1, 31, 1, None), (1, 0, 1, None), P1, id="a start at a later sentence"),
        pytest.param((2, 0, 2, 19), (2, 0, 2, None), P2, id="an end at an earlier sentence"),
        pytest.param((3, 11, 3, 16), (3, 0, 3, None), P3, id="both ends of one paragraph"),
        pytest.param((1, 33, 1, 44), (1, 0, 1, None), P1, id="both ends inside a word"),
        pytest.param((2, 0, 2, 31), (2, 0, 2, None), P2, id="an end before the full stop"),
        pytest.param((1, 31, 2, 19), (1, 0, 2, None), f"{P1}\n\n{P2}", id="across a paragraph break"),
        pytest.param((1, 1, 3, 29), (1, 0, 3, None), SOURCE, id="over a whole paragraph between"),
    ],
)
def test_a_cut_moves_to_the_edges_of_the_paragraphs_it_starts_and_ends_in(
    answered: Edges, moved: Edges, text: str
) -> None:
    widened = widen_to_paragraph_edges(selection(answered), NUMBERED)

    assert edges_of(widened) == [moved]
    assert cut_text(widened) == [text]


@pytest.mark.parametrize(
    "answered",
    [((1, 0, 1, None),), ((1, 0, 1, 47),), ((1, 0, 2, 32),), ((1, 0, 1, None), (3, 0, 3, 30))],
    ids=["whole, its end null", "whole, its end given", "two paragraphs", "two whole passages"],
)
def test_a_cut_already_at_its_paragraphs_edges_is_returned_as_it_is(answered: Sequence[Edges]) -> None:
    """The same object, so the recorded markup call of a cut the move leaves alone is asked word for word."""
    whole = selection(*answered)

    assert widen_to_paragraph_edges(whole, NUMBERED) is whole


def test_only_the_first_start_and_the_last_end_of_several_passages_move() -> None:
    """Salt marshes slow [storm surge. They] feed crabs. ... [drained them.] Floods rose. ... It [is]
    cheap: P1's start and P3's end move, and the edges between stay. A cut's passages are joined before
    this step; a replay of a run from before v1-e09-t43 is not, and moves its edges as that run did."""
    widened = widen_to_paragraph_edges(selection((1, 18, 1, 35), (2, 6, 2, 19), (3, 21, 3, 23)), NUMBERED)

    assert edges_of(widened) == [(1, 0, 1, 35), (2, 6, 2, 19), (3, 21, 3, None)]
    assert cut_text(widened) == ["Salt marshes slow storm surge. They", "drained them.", "is cheap."]


def test_the_first_and_last_passages_are_the_first_and_last_in_the_source_however_they_are_listed() -> None:
    """A recorded answer has listed its passages out of order; the order the model gave is kept."""
    widened = widen_to_paragraph_edges(selection((3, 18, 3, 29), (1, 5, 1, 30)), NUMBERED)

    assert edges_of(widened) == [(3, 18, 3, None), (1, 0, 1, 30)]


def test_the_move_changes_offsets_only() -> None:
    answered = selection((2, 6, 2, 13))
    widened = widen_to_paragraph_edges(answered, NUMBERED)

    assert widened != answered
    assert widened.model_dump(exclude={"passages"}) == answered.model_dump(exclude={"passages"})


# =============================================================================================
# The join (v1-e09-t43): nothing between the first and the last word is left out
# =============================================================================================


@pytest.mark.parametrize(
    ("answered", "joined", "characters"),
    [
        # P1 is 0-47 of the source, P2 49-81, P3 83-113.
        pytest.param([(1, 0, 1, 30), (3, 11, 3, None)], (1, 0, 3, None), 94 - 30, id="over a paragraph"),
        pytest.param([(3, 11, 3, 16), (1, 31, 1, None)], (1, 31, 3, 16), 94 - 47, id="listed out of order"),
        pytest.param([(1, 0, 1, 17), (1, 17, 1, 46)], (1, 0, 1, 46), 0, id="touching"),
        pytest.param(
            [(1, 0, 1, 4), (2, 0, 2, 5), (3, 0, 3, 10)], (1, 0, 3, 10), 49 - 4 + 83 - 54, id="three passages"
        ),
    ],
)
def test_a_selection_of_several_passages_becomes_one_from_the_first_start_to_the_last_end(
    answered: list[Edges], joined: Edges, characters: int
) -> None:
    chosen = selection(*answered)

    one, added = join_passages(chosen, NUMBERED)

    assert (edges_of(one), added) == ([joined], characters)
    assert one.model_dump(exclude={"passages"}) == chosen.model_dump(exclude={"passages"})


@pytest.mark.parametrize(
    ("answered", "partway"),
    [
        (((1, 0, 1, None),), False),
        (((1, 0, 2, 32),), False),
        (((1, 1, 1, None),), True),
        (((1, 0, 2, 31),), True),
        # An edge between two passages is not one the move reaches, so it is not counted.
        (((1, 0, 1, 30), (2, 6, 2, None)), False),
        (((1, 0, 1, 30), (2, 6, 2, 13)), True),
        (((2, 6, 2, None), (1, 0, 1, 30)), False),
    ],
)
def test_a_cut_is_partway_through_a_paragraph_when_the_move_would_change_it(
    answered: Sequence[Edges], partway: bool
) -> None:
    assert cut_partway_through_a_paragraph(selection(*answered), NUMBERED) is partway


@st.composite
def _selections(draw: st.DrawFn) -> CardSelection:
    """One to three passages the guard accepts, from sorted offsets inside the paragraphs, in any order."""
    count = draw(st.integers(1, 3))
    inside = [
        (number, offset)
        for number, paragraph in enumerate(PARAGRAPHS, start=1)
        for offset in range(len(paragraph) + 1)
    ]
    chosen = draw(
        st.lists(st.sampled_from(inside), min_size=2 * count, max_size=2 * count, unique=True).map(sorted)
    )
    passages = [
        (first, start, last, end)
        for (first, start), (last, end) in zip(chosen[::2], chosen[1::2], strict=True)
        if start < len(PARAGRAPHS[first - 1]) and end > 0
    ]
    if not passages:
        passages = [(2, 6, 2, 13)]
    return selection(*draw(st.permutations(passages)))


@given(_selections())
def test_a_moved_cut_holds_the_answered_one_and_is_still_one_the_guard_accepts(
    answered: CardSelection,
) -> None:
    assert selection_problems(answered, NUMBERED) == ()
    widened = widen_to_paragraph_edges(answered, NUMBERED)

    before = [NUMBERED.passage_range(part) for part in answered.passages]
    after = [NUMBERED.passage_range(part) for part in widened.passages]
    event("moved" if before != after else "left alone")
    event(f"{len(before)} passages")
    starts = {0, len(P1) + 2, len(P1) + len(P2) + 4}
    ends = {len(P1), len(P1) + 2 + len(P2), len(SOURCE)}
    assert min(after)[0] in starts
    assert max(after)[1] in ends
    for (old_start, old_end), (new_start, new_end) in zip(before, after, strict=True):
        assert new_start <= old_start < old_end <= new_end
        assert "\n" not in SOURCE[new_start:old_start], "a start never leaves its paragraph"
        assert "\n" not in SOURCE[old_end:new_end], "an end never leaves its paragraph"
    assert sorted(start for start, _ in after)[1:] == sorted(start for start, _ in before)[1:]
    assert sorted(end for _, end in after)[:-1] == sorted(end for _, end in before)[:-1]
    assert selection_problems(widened, NUMBERED) == ()
    assert widen_to_paragraph_edges(widened, NUMBERED) is widened
    assert cut_partway_through_a_paragraph(answered, NUMBERED) is (before != after)

    joined, added = join_passages(answered, NUMBERED)
    [(start, end)] = [NUMBERED.passage_range(part) for part in joined.passages]
    assert (start, end) == (min(before)[0], max(end for _, end in before))
    assert added == (end - start) - sum(end - start for start, end in before)
    assert selection_problems(joined, NUMBERED) == ()
    if len(before) == 1:
        assert joined is answered, "the markup call about a one-passage cut keeps its key"


# =============================================================================================
# CardSelector moves every cut, before card.markup is asked
# =============================================================================================

MARKUP: Final = {
    "spans": [
        # "Salt marshes", in the words the move added, and "feed crabs", in the answered ones.
        {"paragraph": 1, "start_offset": 0, "end_offset": 12, "style": "underline", "purpose": None},
        {"paragraph": 1, "start_offset": 36, "end_offset": 46, "style": "underline", "purpose": None},
    ],
    "rationale": "The marks keep what the wetland does.",
}
"""An answer by offset: the last version that gives one, 1.1.0, is named where this is used."""


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS)


def _select(
    registry: PromptRegistry,
    answers: Sequence[Any],
    card_type: CardType | None = None,
    **versions: Any,
) -> tuple[CardSelector, GeneratedCardSelection, ScriptedModelRouter]:
    router = ScriptedModelRouter(list(answers))
    selector = CardSelector(StructuredOutputGuard(router, registry), **versions)
    return selector, asyncio.run(selector.select(LOADED, NEED, card_type)), router


def test_every_released_card_select_version_is_covered_here() -> None:
    assert RELEASED[:6] == ["1.0.0", "1.1.0", "1.1.1", "1.2.0", "1.3.0", "1.4.0"]


@pytest.mark.parametrize("version", RELEASED)
def test_every_card_select_version_s_cut_starts_and_ends_at_its_paragraphs_edges(
    registry: PromptRegistry, version: str
) -> None:
    """They feed crabs. [break] Towns drained them. becomes both whole paragraphs."""
    _, selected, router = _select(registry, [answer((1, 31, 2, 19))], select_version=version)

    assert (cut_text(selected.selection), selected.characters_joined) == ([f"{P1}\n\n{P2}"], 0)
    assert [(c.prompt.prompt_id, c.prompt.prompt_version) for c in router.calls] == [("card.select", version)]


@pytest.mark.parametrize(
    "answered",
    [
        pytest.param([(1, 31, 1, 46)], id="moved to its edges"),
        pytest.param([(1, 0, 1, 12), (1, 41, 1, 47)], id="joined over its hole"),
    ],
)
def test_card_markup_is_asked_about_the_cut_as_moved_and_joined_and_may_mark_the_words_added(
    registry: PromptRegistry, answered: list[Edges]
) -> None:
    """The PM's ruling Q2 A: the passages and the paragraphs sent are the cut's, not the answer's. "Salt
    marshes" is in the words the move added, and "feed" in the hole."""
    selector, selected, router = _select(registry, [answer(*answered), MARKUP], markup_version="1.1.0")
    assert cut_text(selected.selection) == [P1]

    marked = asyncio.run(selector.mark_up(LOADED, selected, NEED))

    variables = router.calls[1].prompt.variables
    assert json.loads(str(variables["passages"])) == [
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 0, "end_offset": 47}
    ]
    assert variables["numbered_passages"] == f"[P1] {P1}"
    assert [(span.start_offset, span.end_offset) for span in marked.markup.spans] == [(0, 12), (36, 46)]


def test_a_typed_cut_is_joined_and_moved_too(registry: PromptRegistry) -> None:
    _, selected, router = _select(
        registry,
        [answer((1, 31, 1, 46), (3, 0, 3, 17))],
        CardType.LINK,
        select_version="1.2.0",
        typed_select_version="1.4.0",
    )

    assert router.calls[0].prompt.prompt_version == "1.4.0"
    assert cut_text(selected.selection) == [SOURCE]


@pytest.mark.parametrize("version", RELEASED)
def test_every_card_select_version_s_cut_leaves_nothing_out_between_its_passages(
    registry: PromptRegistry, version: str
) -> None:
    """[Floods rose]. named before marshes [slow]: P1's 17 to P2's 20, 69 in the source, is 52 characters."""
    _, selected, _ = _select(registry, [answer((2, 20, 2, 31), (1, 5, 1, 17))], select_version=version)

    assert (cut_text(selected.selection), selected.characters_joined) == ([f"{P1}\n\n{P2}"], 52)


def test_a_repaired_answer_is_moved_too(registry: PromptRegistry) -> None:
    """The first answer names a paragraph the source does not have; its repair starts mid-paragraph."""
    _, selected, router = _select(registry, [answer((9, 0, 9, None)), answer((1, 31, 1, 46))])

    assert [call.prompt.prompt_id for call in router.calls] == ["card.select", "model.repair"]
    assert cut_text(selected.selection) == [P1]


def test_a_whole_paragraph_cut_is_asked_about_exactly_as_before(registry: PromptRegistry) -> None:
    """The recorded markup call of an unmoved cut keeps its cassette key."""
    selector, selected, router = _select(registry, [answer((1, 0, 1, None)), MARKUP], markup_version="1.1.0")
    asyncio.run(selector.mark_up(LOADED, selected, NEED))

    assert edges_of(selected.selection) == [(1, 0, 1, None)]
    assert json.loads(str(router.calls[1].prompt.variables["passages"])) == [
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 0, "end_offset": 47}
    ]
