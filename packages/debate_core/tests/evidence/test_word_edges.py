"""The selection snap: passages widened to whole words, from `card.select` 1.1.0 on (v1-e09-t09).

The rule is the PM's ruling 2 of 2026-12-03: a boundary is inside a word when the characters on both
sides of it are letters or digits; a start moves back and an end forward only through the one word
they fall in; passages that then overlap or touch are joined; and a selection from `card.select` 1.0.0
is not snapped. Every version's cut then moves to its outer paragraphs' edges (v1-e09-t25,
`test_paragraph_edges.py`), so the selector tests below look at the edges between two passages. Until
the PM's amendment of 2026-12-10 a markup span was never moved; from `card.markup` 1.1.0 on the model's
spans are widened by the same rule (v1-e09-t10,
`test_markup_snap.py`), and a 1.0.0 answer is still used as given.

Every offset below is counted by hand from the invented paragraphs, and every expected slice is
written out (`docs/process/working-agreements.md` §6).
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest

from debate_core.application.card_selection import CardSelector
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection
from debate_core.evidence.word_edges import boundaries_inside_words, inside_word, snap_selection
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]

# P1, 43 characters: "Tidal"0-5 "mills"6-11 "grind"12-17 "barley"18-24 "near"25-29 "the"30-33
# "old"34-37 "quay"38-42 "."42-43.
P1: Final = "Tidal mills grind barley near the old quay."
# P2, 49 characters: "Engineers"0-9 "say"10-13 "the"14-17 "turbines"18-26 "don"27-30 "'"30
# "t"31-32 "stall"33-38 "in"39-41 "storms"42-48 "."48-49.
P2: Final = "Engineers say the turbines don't stall in storms."
# P3, 49 characters: "Well"0-4 "-"4 "kept"5-9 "sluices"10-17 ...
P3: Final = "Well-kept sluices feed the mill-race twice daily."
SOURCE: Final = "\n\n".join((P1, P2, P3))


def _loaded() -> LoadedSnapshot:
    async def create_and_load() -> LoadedSnapshot:
        service = SnapshotService(
            blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
        )
        snapshot = await service.create(
            article_id="0ART0000000000000000000001",
            raw_bytes=SOURCE.encode("utf-8"),
            extracted_text=SOURCE,
            canonical_url="https://invented.example/tidal-mills",
            retrieved_at=datetime(2026, 12, 3, 9, 0, tzinfo=UTC),
            extractor_version="invented-extractor/1",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
        )
        return await service.load(snapshot)

    loaded = asyncio.run(create_and_load())
    assert loaded.normalized.text == SOURCE
    return loaded


@pytest.fixture(scope="module")
def loaded() -> LoadedSnapshot:
    return _loaded()


@pytest.fixture(scope="module")
def numbered(loaded: LoadedSnapshot) -> NumberedSnapshot:
    return NumberedSnapshot(loaded.normalized)


def passage(first: int, start: int, end: int | None, last: int | None = None) -> dict[str, Any]:
    return {
        "first_paragraph": first,
        "last_paragraph": first if last is None else last,
        "start_offset": start,
        "end_offset": end,
    }


def selection(*passages: dict[str, Any]) -> CardSelection:
    return CardSelection.model_validate(
        {
            "passages": list(passages),
            "tag": {
                "text": "Water power keeps the mill working",
                "argument_role": "link",
                "need_alignment": "direct",
                "confidence": 0.7,
            },
            "rationale": "The first paragraph names the work the mill does.",
            "confidence": 0.7,
        }
    )


def passages_of(chosen: CardSelection) -> list[tuple[int, int, int, int | None]]:
    return [
        (part.first_paragraph, part.start_offset, part.last_paragraph, part.end_offset)
        for part in chosen.passages
    ]


def evidence(numbered: NumberedSnapshot, chosen: CardSelection) -> list[str]:
    """The text each passage cuts, at the snapshot offsets the evidence selection is built from."""
    return [SOURCE[start:end] for start, end in (numbered.passage_range(part) for part in chosen.passages)]


# =============================================================================================
# Inside a word
# =============================================================================================


@pytest.mark.parametrize(
    ("text", "position", "inside"),
    [
        (P1, 8, True),  # mi|lls
        (P1, 6, False),  # " "|mills: a space before
        (P1, 11, False),  # mills|" ": a space after
        (P1, 42, False),  # quay|".": a full stop after
        (P1, 0, False),  # the start of the text
        (P1, 43, False),  # the end of the text
        (P2, 30, False),  # don|"'": an apostrophe is not a letter
        (P2, 31, False),  # "'"|t
        (P3, 4, False),  # Well|"-": a hyphen is not a letter
        ("route 66b", 7, True),  # 6|6: digits are word characters
        ("route 66b", 8, True),  # 6|b
    ],
)
def test_a_boundary_is_inside_a_word_only_between_two_letters_or_digits(
    text: str, position: int, inside: bool
) -> None:
    assert inside_word(text, position) is inside


# =============================================================================================
# The snap, case by case
# =============================================================================================


def test_a_start_inside_a_word_moves_back_to_the_word_s_first_letter(numbered: NumberedSnapshot) -> None:
    snapped = snap_selection(selection(passage(1, 8, None)), numbered)

    assert passages_of(snapped) == [(1, 6, 1, None)]
    assert evidence(numbered, snapped) == ["mills grind barley near the old quay."]


def test_an_end_inside_a_word_moves_forward_to_the_word_s_last_letter(numbered: NumberedSnapshot) -> None:
    snapped = snap_selection(selection(passage(1, 0, 21)), numbered)

    assert passages_of(snapped) == [(1, 0, 1, 24)]
    assert evidence(numbered, snapped) == ["Tidal mills grind barley"]


def test_both_ends_inside_words_move_and_nothing_else_does(numbered: NumberedSnapshot) -> None:
    snapped = snap_selection(selection(passage(1, 13, 27)), numbered)

    assert passages_of(snapped) == [(1, 12, 1, 29)]
    assert evidence(numbered, snapped) == ["grind barley near"]


def test_an_answer_already_on_word_edges_is_returned_unchanged(numbered: NumberedSnapshot) -> None:
    answered = selection(passage(1, 6, 17), passage(2, 0, None))

    assert snap_selection(answered, numbered) == answered
    assert boundaries_inside_words(answered, numbered) == 0


def test_a_widening_stops_at_the_word_s_edge_and_never_crosses_a_space(numbered: NumberedSnapshot) -> None:
    """mi|lls moves to 6, the start of "mills", not on through the space to "Tidal" at 0."""
    snapped = snap_selection(selection(passage(1, 8, 16)), numbered)

    assert passages_of(snapped) == [(1, 6, 1, 17)]
    assert evidence(numbered, snapped) == ["mills grind"]


def test_a_widening_never_crosses_punctuation(numbered: NumberedSnapshot) -> None:
    """qu|ay ends at 42, before the full stop, not at the paragraph's end."""
    snapped = snap_selection(selection(passage(1, 30, 40)), numbered)

    assert passages_of(snapped) == [(1, 30, 1, 42)]
    assert evidence(numbered, snapped) == ["the old quay"]


def test_a_widening_never_leaves_the_paragraph_the_model_named(numbered: NumberedSnapshot) -> None:
    """E|ngineers starts P2 at 0; the passage stays in P2 and does not reach back into P1."""
    snapped = snap_selection(selection(passage(2, 1, 13)), numbered)

    assert passages_of(snapped) == [(2, 0, 2, 13)]
    assert evidence(numbered, snapped) == ["Engineers say"]


def test_a_passage_across_paragraphs_snaps_its_start_in_the_first_and_its_end_in_the_last(
    numbered: NumberedSnapshot,
) -> None:
    """P1 mi|lls to P2 En|gineers: the start goes to 6 in P1, the end to 9 in P2."""
    snapped = snap_selection(selection(passage(1, 8, 2, last=2)), numbered)

    assert passages_of(snapped) == [(1, 6, 2, 9)]
    assert evidence(numbered, snapped) == ["mills grind barley near the old quay.\n\nEngineers"]


def test_an_apostrophe_or_a_hyphen_is_a_word_edge_the_snap_leaves_alone(numbered: NumberedSnapshot) -> None:
    answered = selection(passage(2, 18, 30), passage(3, 5, 17))

    assert snap_selection(answered, numbered) == answered
    assert evidence(numbered, answered) == ["turbines don", "kept sluices"]


def test_an_end_of_null_stays_null(numbered: NumberedSnapshot) -> None:
    snapped = snap_selection(selection(passage(2, 20, None)), numbered)

    assert passages_of(snapped) == [(2, 18, 2, None)]


def test_passages_that_overlap_after_widening_are_joined(numbered: NumberedSnapshot) -> None:
    """Tidal mil|ls (0-9) widens to 0-11 and mill|s grind barley (10-24) to 6-24: one passage, 0-24."""
    snapped = snap_selection(selection(passage(1, 0, 9), passage(1, 10, 24)), numbered)

    assert passages_of(snapped) == [(1, 0, 1, 24)]
    assert evidence(numbered, snapped) == ["Tidal mills grind barley"]


def test_passages_that_touch_after_widening_are_joined(numbered: NumberedSnapshot) -> None:
    """Tidal mi|lls (0-8) widens to 0-11, which touches " grind" (11-17): one passage, 0-17."""
    snapped = snap_selection(selection(passage(1, 0, 8), passage(1, 11, 17)), numbered)

    assert passages_of(snapped) == [(1, 0, 1, 17)]
    assert evidence(numbered, snapped) == ["Tidal mills grind"]


def test_passages_a_paragraph_break_still_separates_are_not_joined(numbered: NumberedSnapshot) -> None:
    snapped = snap_selection(selection(passage(1, 30, None), passage(2, 1, 13)), numbered)

    assert passages_of(snapped) == [(1, 30, 1, None), (2, 0, 2, 13)]


def test_the_snap_counts_the_boundaries_it_moves(numbered: NumberedSnapshot) -> None:
    assert boundaries_inside_words(selection(passage(1, 8, None)), numbered) == 1
    assert boundaries_inside_words(selection(passage(1, 13, 27)), numbered) == 2
    assert boundaries_inside_words(selection(passage(1, 0, 9), passage(1, 10, 24)), numbered) == 2
    assert boundaries_inside_words(selection(passage(2, 18, 30), passage(3, 5, 17)), numbered) == 0


def test_the_snapped_evidence_is_the_snapshot_s_own_characters(numbered: NumberedSnapshot) -> None:
    """Offsets only (ADR-0006): every snapped passage slices the source, and only the source."""
    snapped = snap_selection(selection(passage(1, 13, 27), passage(2, 20, 35)), numbered)

    for part in snapped.passages:
        start, end = numbered.passage_range(part)
        assert 0 <= start < end <= len(SOURCE)
    assert evidence(numbered, snapped) == ["grind barley near", "turbines don't stall"]


# =============================================================================================
# CardSelector snaps from card.select 1.1.0 on, and a markup span from card.markup 1.1.0 on
# =============================================================================================

INSIDE_WORDS_SELECTION: Final = {
    "passages": [passage(1, 8, 21)],
    "tag": {
        "text": "Water power keeps the mill working",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.7,
    },
    "rationale": "The first paragraph names the work the mill does.",
    "confidence": 0.7,
}
"""mi|lls grind bar|ley: both ends inside a word. The cut is P1 whole at every version (v1-e09-t25)."""

INNER_EDGES_SELECTION: Final = {
    **INSIDE_WORDS_SELECTION,
    "passages": [passage(1, 0, 8), passage(1, 21, None)],
}
"""Tidal mi|lls ... bar|ley near the old quay.: the two edges between the passages are inside words, and
the outer ones are the paragraph's own, which no move changes (v1-e09-t25)."""

INNER_EDGES_MARKUP: Final = {
    "spans": [{"paragraph": 1, "start_offset": 0, "end_offset": 5, "style": "underline", "purpose": None}],
    "rationale": "The mark keeps what drives the mill.",
}

INSIDE_WORD_MARKUP: Final = {
    "spans": [
        {"paragraph": 1, "start_offset": 8, "end_offset": 21, "style": "underline", "purpose": None},
        {"paragraph": 1, "start_offset": 12, "end_offset": 15, "style": "highlight", "purpose": None},
    ],
    "rationale": "The marks keep the grinding.",
}
"""Spans that start and end inside words: as the model answers them, moved from card.markup 1.1.0 on."""

NEED: Final = "Tidal power keeps mills working"


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def _cut(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    select_version: str,
    markup_version: str,
    answers: tuple[Any, Any] = (INNER_EDGES_SELECTION, INNER_EDGES_MARKUP),
) -> tuple[Any, Any, ScriptedModelRouter]:
    router = ScriptedModelRouter(list(answers))
    selector = CardSelector(
        StructuredOutputGuard(router, registry), select_version=select_version, markup_version=markup_version
    )
    selected = asyncio.run(selector.select(loaded, NEED))
    marked = asyncio.run(selector.mark_up(loaded, selected, NEED))
    return selected, marked, router


def test_card_select_1_1_0_s_passages_are_snapped_before_the_markup_call_is_asked(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    selected, _, router = _cut(loaded, registry, "1.1.0", "1.1.0")

    assert passages_of(selected.selection) == [(1, 0, 1, 11), (1, 18, 1, None)]
    markup_call = router.calls[1].prompt
    assert (markup_call.prompt_id, markup_call.prompt_version) == ("card.markup", "1.1.0")
    assert json.loads(str(markup_call.variables["passages"])) == [
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 0, "end_offset": 11},
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 18, "end_offset": 43},
    ]


def test_a_selector_built_with_no_versions_cuts_with_1_1_0_and_snaps_the_selection(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """v1-e09-t11: the selector `cut` builds (the container passes no versions) runs the promoted
    1.1.0 prompts, so its passages are widened to whole words before the markup call is asked."""
    router = ScriptedModelRouter([INNER_EDGES_SELECTION, INNER_EDGES_MARKUP])
    selector = CardSelector(StructuredOutputGuard(router, registry))

    selected = asyncio.run(selector.select(loaded, NEED))
    asyncio.run(selector.mark_up(loaded, selected, NEED))

    assert [(call.prompt.prompt_id, call.prompt.prompt_version) for call in router.calls] == [
        ("card.select", "1.1.0"),
        ("card.markup", "1.1.0"),
    ]
    assert passages_of(selected.selection) == [(1, 0, 1, 11), (1, 18, 1, None)]
    assert json.loads(str(router.calls[1].prompt.variables["passages"])) == [
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 0, "end_offset": 11},
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 18, "end_offset": 43},
    ]


def test_a_card_select_1_0_0_selection_is_not_snapped(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """The golden baselines were recorded on 1.0.0: an edge between two passages stays as answered."""
    selected, _, router = _cut(loaded, registry, "1.0.0", "1.0.0")

    assert passages_of(selected.selection) == [(1, 0, 1, 8), (1, 21, 1, None)]
    assert json.loads(str(router.calls[1].prompt.variables["passages"])) == [
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 0, "end_offset": 8},
        {"first_paragraph": 1, "last_paragraph": 1, "start_offset": 21, "end_offset": 43},
    ]


@pytest.mark.parametrize(
    ("version", "kept"),
    [
        ("1.0.0", [(1, 8, 21, "underline"), (1, 12, 15, "highlight")]),
        # mi|lls grind bar|ley widens to "mills grind barley", gri|nd to "grind" (v1-e09-t10)
        ("1.1.0", [(1, 6, 24, "underline"), (1, 12, 17, "highlight")]),
    ],
)
def test_a_markup_span_inside_a_word_is_moved_only_from_card_markup_1_1_0(
    loaded: LoadedSnapshot, registry: PromptRegistry, version: str, kept: list[tuple[int, int, int, str]]
) -> None:
    answers = (INSIDE_WORDS_SELECTION, INSIDE_WORD_MARKUP)
    _, marked, _ = _cut(loaded, registry, version, version, answers)

    assert [
        (span.paragraph, span.start_offset, span.end_offset, span.style.value) for span in marked.markup.spans
    ] == kept
