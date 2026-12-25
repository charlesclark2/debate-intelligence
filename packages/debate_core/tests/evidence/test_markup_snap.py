"""The markup snap: the model's spans widened to whole words, from `card.markup` 1.1.0 on (v1-e09-t10).

The rule is the PM's amendment of 2026-12-10. Each span the model answers has its start moved back and
its end moved forward to the edges of the word they fall in, by `word_edges`' own rule: a position is
inside a word when the characters on both sides are letters or digits. A widening never crosses a
space, a punctuation mark, an apostrophe, a hyphen or a paragraph break. The snap runs before the
merge, so spans that meet once widened are joined. It applies only to the model's answer, in
`CardSelector`, before the guard: a `card.markup` 1.0.0 answer is used exactly as given, and the
golden cards' own marks, partial words and all, are never snapped (pinned in
`tests/evals/card_spans/test_card_span_runner.py`).

Every offset below is counted by hand from the invented paragraphs, and every expected slice is
written out (`docs/process/working-agreements.md` §6).
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest
from hypothesis import event, given
from hypothesis import strategies as st
from tests.fixtures.card.card_world import passages_left_apart

from debate_core.application.card_selection import CardSelector
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import MarkupSuggestion
from debate_core.evidence.word_edges import inside_word, snap_markup
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]

# P1, 38 characters: "Kiln"0-4 "-"4 "dried"5-10 "oak"11-14 "won"15-18 "'"18 "t"19-20 "warp"21-25
# ","25 "tests"27-32 "show"33-37 "."37-38.
P1: Final = "Kiln-dried oak won't warp, tests show."
# P2, 39 characters: "In"0-2 "2025"3-7 "kilns"8-13 "cut"14-17 "losses"18-24 "by"25-27 "40"28-30
# "percent"31-38 "."38-39.
P2: Final = "In 2025 kilns cut losses by 40 percent."
SOURCE: Final = "\n\n".join((P1, P2))
PARAGRAPHS: Final = {1: P1, 2: P2}

Span = tuple[int, int, int, str]
"""A span as (paragraph, start, end, style)."""


def span(paragraph: int, start: int, end: int, style: str = "underline") -> Span:
    return (paragraph, start, end, style)


def _markup_answer(*spans: Span) -> dict[str, Any]:
    return {
        "spans": [
            {"paragraph": p, "start_offset": s, "end_offset": e, "style": style, "purpose": None}
            for p, s, e, style in spans
        ],
        "rationale": "The marks keep the drying claim and the loss figure.",
    }


def markup_of(*spans: Span) -> MarkupSuggestion:
    return MarkupSuggestion.model_validate(_markup_answer(*spans))


def spans_of(markup: MarkupSuggestion) -> list[Span]:
    return [(part.paragraph, part.start_offset, part.end_offset, part.style.value) for part in markup.spans]


def marked_text(markup: MarkupSuggestion) -> list[str]:
    return [PARAGRAPHS[part.paragraph][part.start_offset : part.end_offset] for part in markup.spans]


def _loaded() -> LoadedSnapshot:
    async def create_and_load() -> LoadedSnapshot:
        service = SnapshotService(
            blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
        )
        snapshot = await service.create(
            article_id="0ART0000000000000000000001",
            raw_bytes=SOURCE.encode("utf-8"),
            extracted_text=SOURCE,
            canonical_url="https://invented.example/kiln-dried-oak",
            retrieved_at=datetime(2026, 12, 10, 9, 0, tzinfo=UTC),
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


# =============================================================================================
# The snap, case by case
# =============================================================================================


def test_a_start_and_an_end_inside_words_move_to_the_words_edges(numbered: NumberedSnapshot) -> None:
    """o|ak won't war|p (12-24) widens to "oak won't warp" (11-25)."""
    snapped = snap_markup(markup_of(span(1, 12, 24)), numbered)

    assert spans_of(snapped) == [span(1, 11, 25)]
    assert marked_text(snapped) == ["oak won't warp"]


def test_an_end_stops_at_the_word_s_last_letter_and_never_crosses_punctuation(
    numbered: NumberedSnapshot,
) -> None:
    """wa|rp (21-23) ends at 25, before the comma at 25, not through it."""
    snapped = snap_markup(markup_of(span(1, 21, 23)), numbered)

    assert marked_text(snapped) == ["warp"]
    assert spans_of(snapped) == [span(1, 21, 25)]


def test_a_widening_never_crosses_a_space(numbered: NumberedSnapshot) -> None:
    """k|ilns cut loss|es (9-22) becomes 8-24: back to "kilns", not through the space at 7 to "2025"."""
    snapped = snap_markup(markup_of(span(2, 9, 22)), numbered)

    assert spans_of(snapped) == [span(2, 8, 24)]
    assert marked_text(snapped) == ["kilns cut losses"]


def test_an_apostrophe_is_a_word_edge(numbered: NumberedSnapshot) -> None:
    """w|o|n (16-17) becomes "won" (15-18), and never reaches the "t" past the apostrophe at 18."""
    snapped = snap_markup(markup_of(span(1, 16, 17)), numbered)

    assert marked_text(snapped) == ["won"]


def test_a_hyphen_is_a_word_edge(numbered: NumberedSnapshot) -> None:
    """d|ri|ed (6-8) becomes "dried" (5-10), and never reaches back past the hyphen to "Kiln"."""
    snapped = snap_markup(markup_of(span(1, 6, 8)), numbered)

    assert spans_of(snapped) == [span(1, 5, 10)]
    assert marked_text(snapped) == ["dried"]


def test_digits_are_word_characters(numbered: NumberedSnapshot) -> None:
    """2|02|5 (4-6) becomes "2025" (3-7), and 4|0 (29-30) becomes "40" (28-30)."""
    snapped = snap_markup(markup_of(span(2, 4, 6), span(2, 29, 30)), numbered)

    assert marked_text(snapped) == ["2025", "40"]


def test_a_span_that_ends_with_its_paragraph_stays_in_its_paragraph(numbered: NumberedSnapshot) -> None:
    """pe|rcent. (33-39) and sh|ow. (35-38) end at their paragraph's end, and stay there."""
    snapped = snap_markup(markup_of(span(2, 33, 39), span(1, 35, 38)), numbered)

    assert spans_of(snapped) == [span(2, 31, 39), span(1, 33, 38)]
    assert marked_text(snapped) == ["percent.", "show."]


def test_a_span_starting_its_paragraph_never_reaches_into_the_one_before(numbered: NumberedSnapshot) -> None:
    """I|n (0-1) becomes "In" (0-2), its start still 0 of P2."""
    snapped = snap_markup(markup_of(span(2, 0, 1)), numbered)

    assert spans_of(snapped) == [span(2, 0, 2)]


def test_the_snap_reads_the_paragraph_the_span_names(numbered: NumberedSnapshot) -> None:
    """P2 3-7 is "2025", whole. In P1's text 3 and 7 would be inside "Kiln" and "dried"."""
    answered = markup_of(span(2, 3, 7))

    assert snap_markup(answered, numbered) is answered
    assert inside_word(P1, 3) and inside_word(P1, 7)


def test_an_answer_on_word_edges_is_returned_as_it_is(numbered: NumberedSnapshot) -> None:
    answered = markup_of(span(1, 11, 25), span(1, 21, 25, "highlight"), span(2, 8, 13))

    assert snap_markup(answered, numbered) is answered


def test_each_style_is_snapped_on_its_own_and_nothing_is_merged(numbered: NumberedSnapshot) -> None:
    """Underline 12-24 and highlight 21-23: 11-25 and 21-25, still two spans."""
    snapped = snap_markup(markup_of(span(1, 12, 24), span(1, 21, 23, "highlight")), numbered)

    assert spans_of(snapped) == [span(1, 11, 25), span(1, 21, 25, "highlight")]
    assert marked_text(snapped) == ["oak won't warp", "warp"]


@pytest.mark.parametrize(
    "answered",
    [
        span(1, 17, 16),  # reversed, both ends inside "won": widened, it would become a valid 15-18
        span(1, 30, 60),  # its end past P1's 38 characters
        span(5, 1, 3),  # a paragraph the snapshot does not have
    ],
)
def test_a_span_the_guard_must_refuse_is_left_as_given(numbered: NumberedSnapshot, answered: Span) -> None:
    markup = markup_of(span(1, 11, 14), answered)

    assert snap_markup(markup, numbered) is markup


def test_the_rationale_is_kept_as_written(numbered: NumberedSnapshot) -> None:
    answered = markup_of(span(1, 12, 24))

    assert snap_markup(answered, numbered).rationale == answered.rationale


# =============================================================================================
# The snap only widens through the words an edge falls in, and keeps a highlight in its underline
# =============================================================================================

_PLACED: Final = st.tuples(
    st.sampled_from([1, 2]), st.integers(min_value=0, max_value=37), st.integers(min_value=1, max_value=12)
).map(lambda drawn: (drawn[0], drawn[1], min(drawn[1] + drawn[2], len(PARAGRAPHS[drawn[0]]))))


@given(_PLACED, st.integers(min_value=0, max_value=12), st.integers(min_value=0, max_value=12))
def test_a_widened_span_covers_the_answer_and_only_whole_words_more(
    placed: tuple[int, int, int], trim_start: int, trim_end: int
) -> None:
    """An underline and a highlight inside it: the highlight is still inside it after both widen."""
    paragraph, start, end = placed
    text = PARAGRAPHS[paragraph]
    highlight_start = min(start + trim_start, end - 1)
    highlight_end = max(end - trim_end, highlight_start + 1)
    answered = markup_of(
        span(paragraph, start, end), span(paragraph, highlight_start, highlight_end, "highlight")
    )
    numbered = NumberedSnapshot(_loaded_once().normalized)

    snapped = snap_markup(answered, numbered)
    event("moved" if snapped is not answered else "already on word edges")

    for before, after in zip(answered.spans, snapped.spans, strict=True):
        assert after.paragraph == before.paragraph
        assert after.start_offset <= before.start_offset and before.end_offset <= after.end_offset
        assert not inside_word(text, after.start_offset) and not inside_word(text, after.end_offset)
        added = text[after.start_offset : before.start_offset] + text[before.end_offset : after.end_offset]
        assert all(character.isalnum() for character in added)
    underline, highlight = snapped.spans
    assert underline.start_offset <= highlight.start_offset and highlight.end_offset <= underline.end_offset


_LOADED: list[LoadedSnapshot] = []


def _loaded_once() -> LoadedSnapshot:
    if not _LOADED:
        _LOADED.append(_loaded())
    return _LOADED[0]


# =============================================================================================
# CardSelector snaps, then merges, before the guard, from card.markup 1.1.0 on
# =============================================================================================

NEED: Final = "Kiln drying cuts timber losses"


def _selection(first: int, start: int, last: int, end: int | None) -> dict[str, Any]:
    return {
        "passages": [
            {"first_paragraph": first, "last_paragraph": last, "start_offset": start, "end_offset": end}
        ],
        "tag": {
            "text": "Dried oak holds its shape and saves money",
            "argument_role": "link",
            "need_alignment": "direct",
            "confidence": 0.7,
        },
        "rationale": "Both paragraphs carry the warping claim and the loss figure.",
        "confidence": 0.7,
    }


WHOLE_SOURCE: Final = _selection(1, 0, 2, None)
"""Both invented paragraphs whole: on word edges, so the selection snap leaves it alone."""

INSIDE_WORDS: Final = _markup_answer(span(1, 12, 24), span(1, 12, 14, "highlight"), span(2, 9, 22))
"""o|ak won't war|p underlined, o|ak highlighted, k|ilns cut loss|es underlined."""

SPARE: Final = _markup_answer(span(1, 11, 14))
"""Queued after the scripted answers, so an unexpected repair fails an assertion, not an empty script."""


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def _mark_up(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    versions: tuple[str, str],
    selection: dict[str, Any],
    *markup_answers: dict[str, Any],
) -> tuple[MarkupSuggestion, list[str]]:
    select_version, markup_version = versions
    router = ScriptedModelRouter([selection, *markup_answers, SPARE])
    selector = CardSelector(
        StructuredOutputGuard(router, registry), select_version=select_version, markup_version=markup_version
    )
    selected = asyncio.run(selector.select(loaded, NEED))
    marked = asyncio.run(selector.mark_up(loaded, selected, NEED))
    return marked.markup, [call.prompt.prompt_id for call in router.calls]


@pytest.mark.parametrize("versions", [("1.1.0", "1.1.0"), ("1.2.0", "1.2.0")])
def test_from_1_1_0_the_model_s_spans_are_kept_widened_to_whole_words(
    loaded: LoadedSnapshot, registry: PromptRegistry, versions: tuple[str, str]
) -> None:
    kept, called = _mark_up(loaded, registry, versions, WHOLE_SOURCE, INSIDE_WORDS)

    assert called == ["card.select", "card.markup"]
    assert spans_of(kept) == [span(1, 11, 25), span(1, 11, 14, "highlight"), span(2, 8, 24)]
    assert marked_text(kept) == ["oak won't warp", "oak", "kilns cut losses"]


def test_a_card_markup_1_0_0_answer_is_kept_exactly_as_given(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    kept, called = _mark_up(loaded, registry, ("1.0.0", "1.0.0"), WHOLE_SOURCE, INSIDE_WORDS)

    assert called == ["card.select", "card.markup"]
    assert spans_of(kept) == [span(1, 12, 24), span(1, 12, 14, "highlight"), span(2, 9, 22)]
    assert marked_text(kept) == ["ak won't war", "ak", "ilns cut loss"]


def test_a_highlight_ending_inside_its_underline_s_last_word_stays_inside_it(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """Underline oa|k won't wa|rp (12-23) and highlight wa|rp (21-23) both end at 25: still inside."""
    answered = _markup_answer(span(1, 12, 23), span(1, 21, 23, "highlight"))

    kept, called = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), WHOLE_SOURCE, answered)

    assert called == ["card.select", "card.markup"]
    assert spans_of(kept) == [span(1, 11, 25), span(1, 21, 25, "highlight")]
    assert marked_text(kept) == ["oak won't warp", "warp"]


@pytest.mark.parametrize(
    ("markup_version", "expected_calls", "expected_spans"),
    [
        ("1.1.0", ["card.select", "card.markup"], [span(1, 11, 25), span(1, 21, 25, "highlight")]),
        ("1.0.0", ["card.select", "card.markup", "model.repair"], [span(1, 11, 14)]),
    ],
)
def test_a_first_answer_only_the_snap_puts_right_is_accepted_without_a_repair_from_1_1_0(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    markup_version: str,
    expected_calls: list[str],
    expected_spans: list[Span],
) -> None:
    """Underline o|ak won't wa (12-23) leaves the highlight warp (21-25) ununderlined at 23-25, a
    problem that is not an overlap. From 1.1.0 the snapped answer, underline 11-25, puts it right, so
    the first answer is accepted as snapped; 1.0.0 repairs it, and keeps the spare answer (11-14)."""
    answered = _markup_answer(span(1, 12, 23), span(1, 21, 25, "highlight"))

    kept, called = _mark_up(loaded, registry, ("1.1.0", markup_version), WHOLE_SOURCE, answered)

    assert called == expected_calls
    assert spans_of(kept) == expected_spans


def test_spans_that_meet_once_widened_are_then_merged(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """r|ied o|ak (6-12) and oa|k w|on (13-16) leave 12-13 between them; widened, 5-14 and 11-18
    overlap, and are joined into "dried oak won" (5-18)."""
    answered = _markup_answer(span(1, 6, 12), span(1, 13, 16))

    kept, called = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), WHOLE_SOURCE, answered)

    assert called == ["card.select", "card.markup"]
    assert spans_of(kept) == [span(1, 5, 18)]
    assert marked_text(kept) == ["dried oak won"]


def test_a_span_widened_past_a_selection_off_word_edges_is_kept_as_the_model_gave_it(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """A `card.select` 1.0.0 passage, Kiln-dried oak won't wa|rp (P1 0-23), is not snapped, and as the
    first of two its end is not the cut's, so it is not moved to its paragraph's edge either
    (v1-e09-t25). Only a cut from before v1-e09-t43 has such an edge, as an older report's replay does: its
    passages are left apart here. The underline o|ak won't wa (12-23) would widen to 11-25, past the
    passage; the model's own answer passes the guard, so it is kept as given, with no repair."""
    answered = _markup_answer(span(1, 12, 23))
    selection = _selection(1, 0, 1, 23)
    selection["passages"] += _selection(2, 0, 2, None)["passages"]

    with passages_left_apart():
        kept, called = _mark_up(loaded, registry, ("1.0.0", "1.1.0"), selection, answered)

    assert called == ["card.select", "card.markup"]
    assert spans_of(kept) == [span(1, 12, 23)]
