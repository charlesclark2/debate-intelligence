"""The markup merge: same-style spans that overlap or touch are joined, from `card.markup` 1.1.0 on.

The rule is v1-e09-t10's spec. Two spans of one style in one paragraph that share a character, or
where one ends exactly where the other starts, become one span covering exactly their union. Its
purpose is kept when every span joined agrees, and is null otherwise. Spans of different styles are
never merged or moved, spans in different paragraphs are never merged, and nothing is widened past
the union. `CardSelector` joins before the guard (the PM's ruling B of 2026-12-10): a first answer
whose own spans overlap is repaired as before, and the repair answer, or any accepted answer, is merged,
so no card is refused for an overlap. A `card.markup` 1.0.0 answer is used exactly as given.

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

from debate_core.application.card_selection import MARKUP_SNAP_AND_MERGE_FROM_VERSION, CardSelector
from debate_core.application.model_errors import ModelOutputError
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode, SpanStyle
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import MarkupSuggestion
from debate_core.evidence.span_merge import merge_same_style_spans
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]

# P1, 46 characters: "Solar"0-5 "kilns"6-11 "dry"12-15 "timber"16-22 "faster"23-29 "than"30-34
# "open"35-39 "sheds"40-45 "."45-46.
P1: Final = "Solar kilns dry timber faster than open sheds."
# P2, 52 characters: "Kiln"0-4 "owners"5-11 "report"12-18 "fewer"19-24 "cracked"25-32
# "boards"33-39 "each"40-44 "winter"45-51 "."51-52.
P2: Final = "Kiln owners report fewer cracked boards each winter."
SOURCE: Final = "\n\n".join((P1, P2))
PARAGRAPHS: Final = {1: P1, 2: P2}

Span = tuple[int, int, int, str, str | None]
"""A span as (paragraph, start, end, style, purpose)."""


def span(paragraph: int, start: int, end: int, style: str = "underline", purpose: str | None = None) -> Span:
    return (paragraph, start, end, style, purpose)


def markup_of(*spans: Span) -> MarkupSuggestion:
    return MarkupSuggestion.model_validate(_markup_answer(*spans))


def _markup_answer(*spans: Span) -> dict[str, Any]:
    return {
        "spans": [
            {"paragraph": p, "start_offset": s, "end_offset": e, "style": style, "purpose": purpose}
            for p, s, e, style, purpose in spans
        ],
        "rationale": "The marks keep the drying claim and the winter result.",
    }


def spans_of(markup: MarkupSuggestion) -> list[Span]:
    return [
        (
            part.paragraph,
            part.start_offset,
            part.end_offset,
            part.style.value,
            part.purpose.value if part.purpose is not None else None,
        )
        for part in markup.spans
    ]


def marked_text(markup: MarkupSuggestion) -> list[str]:
    """The words each span marks, sliced from the invented paragraph it names."""
    return [PARAGRAPHS[part.paragraph][part.start_offset : part.end_offset] for part in markup.spans]


# =============================================================================================
# The merge, case by case
# =============================================================================================


def test_two_overlapping_underlines_become_one_covering_their_union() -> None:
    """kilns dry timber (6-22) and dry timber faster (12-29) share 12-22: one span, 6-29."""
    merged = merge_same_style_spans(markup_of(span(1, 6, 22), span(1, 12, 29)))

    assert spans_of(merged) == [span(1, 6, 29)]
    assert marked_text(merged) == ["kilns dry timber faster"]


def test_two_touching_underlines_become_one() -> None:
    """Solar kilns (0-11) ends where " dry timber" (11-22) starts: one span, 0-22."""
    merged = merge_same_style_spans(markup_of(span(1, 0, 11), span(1, 11, 22)))

    assert spans_of(merged) == [span(1, 0, 22)]
    assert marked_text(merged) == ["Solar kilns dry timber"]


def test_underlines_a_character_apart_are_not_joined() -> None:
    """Solar (0-5) and kilns (6-11) leave the space at 5 unmarked: the answer comes back as it is."""
    answered = markup_of(span(1, 0, 5), span(1, 6, 11))

    merged = merge_same_style_spans(answered)

    assert merged is answered
    assert marked_text(merged) == ["Solar", "kilns"]


def test_a_span_inside_another_is_absorbed_and_nothing_is_widened() -> None:
    """dry (12-15) lies inside kilns dry timber faster (6-29): the union is 6-29, no wider."""
    merged = merge_same_style_spans(markup_of(span(1, 6, 29), span(1, 12, 15)))

    assert spans_of(merged) == [span(1, 6, 29)]


def test_a_chain_of_overlapping_and_touching_spans_becomes_one() -> None:
    """0-11 overlaps 6-15, which touches 15-22: one span, 0-22, "Solar kilns dry timber"."""
    merged = merge_same_style_spans(markup_of(span(1, 0, 11), span(1, 15, 22), span(1, 6, 15)))

    assert spans_of(merged) == [span(1, 0, 22)]
    assert marked_text(merged) == ["Solar kilns dry timber"]


def test_overlapping_highlights_are_joined_and_the_underline_is_left_alone() -> None:
    """Highlights dry timber (12-22) and timber faster (16-29) join to 12-29; the underline stays 6-29."""
    merged = merge_same_style_spans(
        markup_of(span(1, 6, 29), span(1, 12, 22, "highlight"), span(1, 16, 29, "highlight"))
    )

    assert spans_of(merged) == [span(1, 6, 29), span(1, 12, 29, "highlight")]
    assert marked_text(merged) == ["kilns dry timber faster", "dry timber faster"]


def test_spans_of_different_styles_are_never_merged_or_moved() -> None:
    """An underline 6-15 and a highlight 12-22 overlap at 12-15, and touch none of their own style."""
    answered = markup_of(span(1, 6, 15), span(1, 12, 22, "highlight"))

    merged = merge_same_style_spans(answered)

    assert merged is answered
    assert spans_of(merged) == [span(1, 6, 15), span(1, 12, 22, "highlight")]


def test_spans_in_different_paragraphs_are_never_merged() -> None:
    """P1 kilns dry timber (6-22) and P2 report (12-18) would overlap if the paragraph were ignored."""
    answered = markup_of(span(1, 6, 22), span(2, 12, 18))

    merged = merge_same_style_spans(answered)

    assert merged is answered
    assert marked_text(merged) == ["kilns dry timber", "report"]


def test_a_purpose_every_joined_span_agrees_on_is_kept() -> None:
    merged = merge_same_style_spans(
        markup_of(span(2, 12, 24, purpose="impact"), span(2, 19, 32, purpose="impact"))
    )

    assert spans_of(merged) == [span(2, 12, 32, purpose="impact")]
    assert marked_text(merged) == ["report fewer cracked"]


@pytest.mark.parametrize(
    ("first", "second"),
    [("claim", "warrant"), ("claim", None), (None, "impact")],
)
def test_a_purpose_the_joined_spans_disagree_on_is_null(first: str | None, second: str | None) -> None:
    merged = merge_same_style_spans(
        markup_of(span(2, 12, 24, purpose=first), span(2, 19, 32, purpose=second))
    )

    assert spans_of(merged) == [span(2, 12, 32, purpose=None)]


def test_a_joined_span_takes_the_place_of_the_first_it_joins_and_the_others_keep_their_order() -> None:
    merged = merge_same_style_spans(
        markup_of(
            span(2, 5, 11),
            span(1, 6, 22),
            span(1, 12, 15, "highlight"),
            span(1, 12, 29),
            span(2, 33, 39),
        )
    )

    assert spans_of(merged) == [
        span(2, 5, 11),
        span(1, 6, 29),
        span(1, 12, 15, "highlight"),
        span(2, 33, 39),
    ]
    assert marked_text(merged) == ["owners", "kilns dry timber faster", "dry", "boards"]


def test_a_span_that_ends_before_it_starts_is_left_for_the_guard() -> None:
    """20-10 is reversed: it joins nothing, so the guard still sees and refuses it."""
    answered = markup_of(span(1, 6, 22), span(1, 20, 10))

    assert merge_same_style_spans(answered) is answered


def test_the_rationale_is_kept_as_written() -> None:
    answered = markup_of(span(1, 6, 22), span(1, 12, 29))

    assert merge_same_style_spans(answered).rationale == answered.rationale


# =============================================================================================
# The merge never marks a character the answer did not, and leaves no same-style overlap
# =============================================================================================

_SPANS: Final = st.lists(
    st.tuples(
        st.sampled_from([1, 2]),
        st.integers(min_value=0, max_value=30),
        st.integers(min_value=1, max_value=12),
        st.sampled_from(["underline", "highlight"]),
        st.sampled_from([None, "claim", "warrant"]),
    ).map(lambda drawn: (drawn[0], drawn[1], drawn[1] + drawn[2], drawn[3], drawn[4])),
    min_size=1,
    max_size=8,
)


def _marked(spans: list[Span]) -> set[tuple[int, str, int]]:
    return {(p, style, position) for p, start, end, style, _ in spans for position in range(start, end)}


@given(_SPANS)
def test_the_merge_marks_exactly_the_characters_the_answer_marked(answered: list[Span]) -> None:
    merged = spans_of(merge_same_style_spans(markup_of(*answered)))
    event("joined" if len(merged) < len(answered) else "nothing joined")

    assert _marked(merged) == _marked(answered)
    for index, (p, start, end, style, _) in enumerate(merged):
        for q, other_start, other_end, other_style, _ in merged[index + 1 :]:
            if (q, other_style) == (p, style):
                assert other_end < start or end < other_start
    untouched = [
        part
        for part in answered
        if not any(
            other is not part
            and (other[0], other[3]) == (part[0], part[3])
            and other[1] <= part[2]
            and part[1] <= other[2]
            for other in answered
        )
    ]
    for part in untouched:
        assert part in merged


# =============================================================================================
# CardSelector joins before the guard, from card.markup 1.1.0 on
# =============================================================================================

NEED: Final = "Solar kilns cut timber drying losses"

SELECTION: Final = {
    "passages": [{"first_paragraph": 1, "last_paragraph": 2, "start_offset": 0, "end_offset": None}],
    "tag": {
        "text": "Kilns dry wood quickly and cut losses",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.7,
    },
    "rationale": "Both paragraphs carry the drying claim and its result.",
    "confidence": 0.7,
}
"""Both invented paragraphs whole: on word edges, so the selection snap leaves it alone."""

OVERLAPPING_UNDERLINES: Final = _markup_answer(
    span(1, 6, 22, purpose="claim"), span(1, 12, 29, purpose="claim"), span(1, 12, 22, "highlight")
)
"""Underlines 6-22 and 12-29 share 12-22: the guard's one problem with it is overlapping_same_style."""

MERGED_OVERLAPPING_UNDERLINES: Final = [span(1, 6, 29, purpose="claim"), span(1, 12, 22, "highlight")]

TOUCHING_UNDERLINES: Final = _markup_answer(span(1, 0, 11), span(1, 11, 22), span(1, 16, 22, "highlight"))
"""Underlines 0-11 and 11-22 touch, which the guard allows: no repair for any version."""

SEPARATE_SPANS: Final = _markup_answer(span(1, 6, 11), span(1, 23, 29), span(2, 25, 32))
"""Nothing to join: the repair answer the 1.0.0 tests script."""

MERGING_VERSIONS: Final = [("1.1.0", "1.1.0"), ("1.2.0", "1.2.0"), ("1.0.0", "1.1.0")]
"""(card.select, card.markup) pairs whose markup is merged: it is the markup version that decides."""


def _loaded() -> LoadedSnapshot:
    async def create_and_load() -> LoadedSnapshot:
        service = SnapshotService(
            blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
        )
        snapshot = await service.create(
            article_id="0ART0000000000000000000001",
            raw_bytes=SOURCE.encode("utf-8"),
            extracted_text=SOURCE,
            canonical_url="https://invented.example/solar-kilns",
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
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def _mark_up(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    versions: tuple[str, str],
    *markup_answers: dict[str, Any],
) -> tuple[MarkupSuggestion, ScriptedModelRouter]:
    """Cut with `versions`, the markup call answered by `markup_answers` in turn.

    One spare answer, :data:`SEPARATE_SPANS`, is queued after them, so an unexpected repair call is
    answered and the test fails on its assertion about the calls made, not on an empty script.
    """
    select_version, markup_version = versions
    router = ScriptedModelRouter([SELECTION, *markup_answers, SEPARATE_SPANS])
    selector = CardSelector(
        StructuredOutputGuard(router, registry), select_version=select_version, markup_version=markup_version
    )
    selected = asyncio.run(selector.select(loaded, NEED))
    marked = asyncio.run(selector.mark_up(loaded, selected, NEED))
    return marked.markup, router


def _called(router: ScriptedModelRouter) -> list[str]:
    return [call.prompt.prompt_id for call in router.calls]


def _repair_problems(router: ScriptedModelRouter, call: int = 2) -> list[tuple[tuple[Any, ...], str]]:
    prompt = router.calls[call].prompt
    assert prompt.prompt_id == "model.repair"
    problems: Any = prompt.variables["problems"]
    return [(tuple(problem["loc"]), problem["type"]) for problem in problems]


def test_the_merge_starts_at_card_markup_1_1_0() -> None:
    assert MARKUP_SNAP_AND_MERGE_FROM_VERSION == "1.1.0"


@pytest.mark.parametrize("versions", MERGING_VERSIONS)
def test_a_first_answer_whose_own_spans_overlap_is_repaired_and_the_repair_answer_merged(
    loaded: LoadedSnapshot, registry: PromptRegistry, versions: tuple[str, str]
) -> None:
    """The PM's ruling B of 2026-12-10: the first answer's own overlap is repaired as before, with the
    problems 1.0.0 sends, and the repair answer, overlapping again, is merged and kept, not refused."""
    kept, router = _mark_up(loaded, registry, versions, OVERLAPPING_UNDERLINES, OVERLAPPING_UNDERLINES)

    assert _called(router) == ["card.select", "card.markup", "model.repair"]
    assert _repair_problems(router) == [(("spans", 1), "overlapping_same_style")]
    assert spans_of(kept) == MERGED_OVERLAPPING_UNDERLINES
    assert marked_text(kept) == ["kilns dry timber faster", "dry timber"]


def test_a_repair_after_a_first_answer_that_does_not_fit_its_schema_is_merged_not_refused(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """The first answer has no spans, which the schema refuses, so the guard never checks it: the
    overlapping answer after it is the repair's, and is merged and kept."""
    no_spans: dict[str, Any] = {"spans": [], "rationale": "Nothing to mark."}

    kept, router = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), no_spans, OVERLAPPING_UNDERLINES)

    assert _called(router) == ["card.select", "card.markup", "model.repair"]
    assert spans_of(kept) == MERGED_OVERLAPPING_UNDERLINES


def test_a_card_markup_1_0_0_overlap_is_repaired_and_the_repair_used_exactly_as_given(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """Production is pinned to 1.0.0, and the golden baselines were recorded on it: no merge."""
    kept, router = _mark_up(loaded, registry, ("1.0.0", "1.0.0"), OVERLAPPING_UNDERLINES, SEPARATE_SPANS)

    assert _called(router) == ["card.select", "card.markup", "model.repair"]
    assert _repair_problems(router) == [(("spans", 1), "overlapping_same_style")]
    assert spans_of(kept) == [span(1, 6, 11), span(1, 23, 29), span(2, 25, 32)]


def test_a_card_markup_1_0_0_overlap_its_repair_keeps_is_refused(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """The two refused cards of v1-e09-t09's round 2, in miniature: 1.0.0 still refuses them."""
    with pytest.raises(ModelOutputError):
        _mark_up(loaded, registry, ("1.0.0", "1.0.0"), OVERLAPPING_UNDERLINES, OVERLAPPING_UNDERLINES)


@pytest.mark.parametrize(("versions", "joined"), [(("1.0.0", "1.0.0"), False), (("1.1.0", "1.1.0"), True)])
def test_touching_underlines_are_joined_from_1_1_0_and_kept_as_given_on_1_0_0(
    loaded: LoadedSnapshot, registry: PromptRegistry, versions: tuple[str, str], joined: bool
) -> None:
    kept, router = _mark_up(loaded, registry, versions, TOUCHING_UNDERLINES)

    assert _called(router) == ["card.select", "card.markup"]
    if joined:
        assert spans_of(kept) == [span(1, 0, 22), span(1, 16, 22, "highlight")]
        assert marked_text(kept) == ["Solar kilns dry timber", "timber"]
    else:
        assert spans_of(kept) == [span(1, 0, 11), span(1, 11, 22), span(1, 16, 22, "highlight")]


@pytest.mark.parametrize("markup_version", ["1.0.0", "1.1.0"])
def test_an_answer_with_another_problem_is_repaired_with_exactly_the_problems_1_0_0_would_send(
    loaded: LoadedSnapshot, registry: PromptRegistry, markup_version: str
) -> None:
    """Underlines 6-22 and 12-29 overlap, and P2 40-60 runs past P2's 52 characters.

    The merge would fix the overlap but not the offset, so the guard refuses the answer, and the repair
    is told the model's own answer's problems, numbered as the model numbered its spans: what 1.0.0
    sends, so a recorded repair call is asked again word for word.
    """
    answered = _markup_answer(span(1, 6, 22), span(1, 12, 29), span(2, 40, 60))

    kept, router = _mark_up(loaded, registry, ("1.1.0", markup_version), answered, SEPARATE_SPANS)

    assert _called(router) == ["card.select", "card.markup", "model.repair"]
    assert _repair_problems(router) == [
        (("spans", 2), "offset_out_of_bounds"),
        (("spans", 1), "overlapping_same_style"),
    ]
    assert spans_of(kept) == [span(1, 6, 11), span(1, 23, 29), span(2, 25, 32)]


def test_from_1_1_0_a_repair_answer_that_still_overlaps_is_merged_rather_than_refused(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """v1-e09-t09's pf-004 and pf-008 shape: the first answer has another problem, the repair overlaps."""
    answered = _markup_answer(span(1, 6, 22), span(1, 12, 29), span(2, 40, 60))

    kept, router = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), answered, OVERLAPPING_UNDERLINES)

    assert _called(router) == ["card.select", "card.markup", "model.repair"]
    assert spans_of(kept) == MERGED_OVERLAPPING_UNDERLINES


def test_a_highlight_not_underlined_is_still_repaired_because_different_styles_never_merge(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """Highlight 12-35 runs past underline 6-29. Joining the two would hide that; the guard still sees it."""
    answered = _markup_answer(span(1, 6, 29), span(1, 12, 35, "highlight"))

    kept, router = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), answered, SEPARATE_SPANS)

    assert _called(router) == ["card.select", "card.markup", "model.repair"]
    assert _repair_problems(router) == [(("spans", 1), "highlight_not_underlined")]
    assert spans_of(kept) == [span(1, 6, 11), span(1, 23, 29), span(2, 25, 32)]


def test_an_overlapping_highlight_inside_an_underline_is_kept_as_given(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    answered = _markup_answer(span(1, 6, 29), span(1, 12, 22, "highlight"))

    kept, router = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), answered)

    assert _called(router) == ["card.select", "card.markup"]
    assert spans_of(kept) == [span(1, 6, 29), span(1, 12, 22, "highlight")]


def test_the_kept_markup_marks_the_snapshot_s_own_characters(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """Offsets only (ADR-0006): the joined span slices the source, and only the source."""
    kept, _ = _mark_up(loaded, registry, ("1.1.0", "1.1.0"), OVERLAPPING_UNDERLINES, OVERLAPPING_UNDERLINES)

    numbered = NumberedSnapshot(loaded.normalized)
    marked = [(part.start, part.end, part.style) for part in numbered.markup_spans(kept)]
    assert [(SOURCE[start:end], style) for start, end, style in marked] == [
        ("kilns dry timber faster", SpanStyle.UNDERLINE),
        ("dry timber", SpanStyle.HIGHLIGHT),
    ]
