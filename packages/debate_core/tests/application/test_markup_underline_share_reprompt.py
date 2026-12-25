"""One corrective `card.markup` call when an answer's underline share falls outside 25-60% (v1-e09-t13).

From `card.markup` 1.3.0, :class:`CardSelector` measures the kept answer's underline share (the
selection's words that are underlined) after the snap and merge. Outside the band it asks once more, with
the measured share as a whole percent and the answer's spans, on the same prompt and so the same route.
The PM's rulings of 2026-12-15:

* Q1: the band is 25-60%, edges inside; each card's first and kept share are recorded;
* Q8: the re-prompt's answer is kept only when it passes the guard and its share is nearer the band than
  the first's; otherwise the first answer is kept, and a card is never refused for its density.

An earlier version never re-prompts and is sent exactly the variables it always was.

Every offset and share is counted by hand from the invented paragraphs
(`docs/process/working-agreements.md` §6).
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest

from debate_core.application.card_selection import CardSelector, MarkupOutcome
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import ModelRequest
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]

# P1, 38 characters, 8 words:
#   "Dry"0-3 "oak"4-7 "holds"8-13 "its"14-17 "shape"18-23 "for"24-27 "ten"28-31 "years."32-38
P1: Final = "Dry oak holds its shape for ten years."
# P2, 21 characters, 4 words: "Kilns"0-5 "cut"6-9 "every"10-15 "loss."16-21
P2: Final = "Kilns cut every loss."
# P3, 27 characters, 6 words: "Wet"0-3 "pine"4-8 "warps"9-14 "in"15-17 "one"18-21 "week."22-27
P3: Final = "Wet pine warps in one week."
SOURCE: Final = "\n\n".join((P1, P2, P3))
NEED: Final = "Dried oak lasts"

Span = tuple[int, int, int, str]


def span(paragraph: int, start: int, end: int, style: str = "underline") -> Span:
    return (paragraph, start, end, style)


def _markup_answer(*spans: Span) -> dict[str, Any]:
    return {
        "spans": [
            {"paragraph": p, "start_offset": s, "end_offset": e, "style": style, "purpose": None}
            for p, s, e, style in spans
        ],
        "rationale": "The marks keep the drying claim and the loss.",
    }


def _selection(*passages: tuple[int, int, int, int | None]) -> dict[str, Any]:
    return {
        "passages": [
            {"first_paragraph": first, "last_paragraph": last, "start_offset": start, "end_offset": end}
            for first, start, last, end in passages
        ],
        "tag": {
            "text": "Dried oak holds its shape",
            "argument_role": "link",
            "need_alignment": "direct",
            "confidence": 0.7,
        },
        "rationale": "Both paragraphs carry the claim.",
        "confidence": 0.7,
    }


BOTH_WHOLE: Final = _selection((1, 0, 2, None))
"""The first two paragraphs whole: 12 words."""

TEN_WORDS: Final = _selection((2, 0, 3, None))
"""The last two paragraphs whole: 10 words."""

TWO_OF_TWELVE: Final = _markup_answer(span(1, 0, 7))
"""Underline "Dry oak": 2 of 12 words, 0.167, 0.083 below the band."""

ONE_OF_TWELVE: Final = _markup_answer(span(1, 0, 3))
"""Underline "Dry": 1 of 12, 0.083, 0.167 below the band."""

FIVE_OF_TWELVE: Final = _markup_answer(span(1, 0, 23), span(1, 4, 7, "highlight"))
"""Underline "Dry oak holds its shape", highlight "oak": 5 of 12, 0.417, inside the band."""

ALL_TWELVE: Final = _markup_answer(span(1, 0, 38), span(2, 0, 21))
"""Underline both paragraphs whole: 12 of 12, 1.0, 0.40 above the band."""

OUTSIDE_THE_PASSAGES: Final = _markup_answer(span(3, 0, 4))
"""A span in a paragraph the snapshot does not have: the guard refuses it."""

SPARE: Final = _markup_answer(span(1, 4, 7))
"""Queued last, so an unexpected call fails an assertion, not an empty script."""


@pytest.fixture(scope="module")
def loaded() -> LoadedSnapshot:
    async def create_and_load() -> LoadedSnapshot:
        service = SnapshotService(
            blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
        )
        snapshot = await service.create(
            article_id="0ART0000000000000000000001",
            raw_bytes=SOURCE.encode("utf-8"),
            extracted_text=SOURCE,
            canonical_url="https://invented.example/dry-oak",
            retrieved_at=datetime(2026, 12, 15, 9, 0, tzinfo=UTC),
            extractor_version="invented-extractor/1",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
        )
        return await service.load(snapshot)

    loaded = asyncio.run(create_and_load())
    assert loaded.normalized.text == SOURCE
    return loaded


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def _mark_up(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    markup_version: str,
    selection: dict[str, Any],
    *markup_answers: dict[str, Any],
) -> tuple[MarkupOutcome, list[ModelRequest]]:
    router = ScriptedModelRouter([selection, *markup_answers, SPARE])
    selector = CardSelector(
        StructuredOutputGuard(router, registry), select_version="1.1.0", markup_version=markup_version
    )
    selected = asyncio.run(selector.select(loaded, NEED))
    outcome = asyncio.run(selector.mark_up_measured(loaded, selected, NEED))
    return outcome, router.calls


def spans_of(outcome: MarkupOutcome) -> list[Span]:
    return [
        (part.paragraph, part.start_offset, part.end_offset, part.style.value)
        for part in outcome.generated.markup.spans
    ]


def prompts_of(calls: list[ModelRequest]) -> list[str]:
    return [call.prompt.prompt_id for call in calls]


def test_an_answer_inside_the_band_is_kept_with_no_second_call(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    outcome, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, FIVE_OF_TWELVE)

    assert prompts_of(calls) == ["card.select", "card.markup"]
    assert spans_of(outcome) == [span(1, 0, 23), span(1, 4, 7, "highlight")]
    assert outcome.first_share == pytest.approx(5 / 12)
    assert outcome.kept_share == pytest.approx(5 / 12)
    assert outcome.reprompted is False


def test_the_first_call_says_there_is_no_earlier_markup(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    _, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, FIVE_OF_TWELVE)

    variables = calls[1].prompt.variables
    assert variables["earlier_spans"] is None
    assert variables["earlier_underline_percent"] is None


def test_an_answer_below_the_band_is_asked_again_and_a_nearer_answer_kept(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    outcome, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, FIVE_OF_TWELVE)

    assert prompts_of(calls) == ["card.select", "card.markup", "card.markup"]
    assert spans_of(outcome) == [span(1, 0, 23), span(1, 4, 7, "highlight")]
    assert outcome.first_share == pytest.approx(2 / 12)
    assert outcome.kept_share == pytest.approx(5 / 12)
    assert outcome.reprompted is True


def test_the_second_call_gives_the_measured_share_and_the_earlier_spans(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """2 of 12 is 16.7%, given as 17; the spans as paragraph, offsets and style, no text."""
    _, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, FIVE_OF_TWELVE)

    first, second = calls[1].prompt, calls[2].prompt
    assert (second.prompt_id, second.prompt_version) == ("card.markup", "1.3.0")
    assert second.variables["earlier_underline_percent"] == 17
    assert json.loads(str(second.variables["earlier_spans"])) == [
        {"paragraph": 1, "start_offset": 0, "end_offset": 7, "style": "underline"}
    ]
    unchanged = {key: value for key, value in second.variables.items() if not key.startswith("earlier_")}
    assert unchanged == {
        key: value for key, value in first.variables.items() if not key.startswith("earlier_")
    }


def test_the_rendered_second_call_carries_the_share_and_the_first_does_not(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    _, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, FIVE_OF_TWELVE)

    first = registry.render(calls[1].prompt).user
    second = registry.render(calls[2].prompt).user
    assert "earlier markup" not in first
    assert "underlined 17 percent of the card's words" in second
    assert second.startswith(first)


def test_an_answer_above_the_band_is_asked_again_too(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    outcome, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, ALL_TWELVE, FIVE_OF_TWELVE)

    assert prompts_of(calls) == ["card.select", "card.markup", "card.markup"]
    assert calls[2].prompt.variables["earlier_underline_percent"] == 100
    assert outcome.first_share == pytest.approx(1.0)
    assert outcome.kept_share == pytest.approx(5 / 12)
    assert spans_of(outcome) == [span(1, 0, 23), span(1, 4, 7, "highlight")]


def test_a_second_answer_farther_from_the_band_is_not_kept(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    outcome, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, ONE_OF_TWELVE)

    assert prompts_of(calls) == ["card.select", "card.markup", "card.markup"]
    assert spans_of(outcome) == [span(1, 0, 7)]
    assert outcome.first_share == pytest.approx(2 / 12)
    assert outcome.kept_share == pytest.approx(2 / 12)
    assert outcome.reprompted is True


def test_a_second_answer_as_far_from_the_band_is_not_kept(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """ "oak holds" (4-13) is 2 of 12 as well: no nearer, so the first answer stays."""
    outcome, _ = _mark_up(
        loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, _markup_answer(span(1, 4, 13))
    )

    assert spans_of(outcome) == [span(1, 0, 7)]


def test_a_second_answer_still_outside_but_nearer_is_kept(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """1.0 is 0.40 above; P1 whole (0-38) is 8 of 12, 0.667, 0.067 above: nearer, so kept, though
    still outside the band."""
    nearer = _markup_answer(span(1, 0, 38))
    outcome, _ = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, ALL_TWELVE, nearer)

    assert outcome.kept_share == pytest.approx(8 / 12)
    assert spans_of(outcome) == [span(1, 0, 38)]


def test_an_unusable_second_answer_keeps_the_first_and_the_card(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """The second answer and its repair both name a paragraph the snapshot lacks: the guard gives up on
    the second call, and the first answer, which passed, is kept."""
    outcome, calls = _mark_up(
        loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, OUTSIDE_THE_PASSAGES, OUTSIDE_THE_PASSAGES
    )

    assert prompts_of(calls) == ["card.select", "card.markup", "card.markup", "model.repair"]
    assert spans_of(outcome) == [span(1, 0, 7)]
    assert outcome.kept_share == pytest.approx(2 / 12)
    assert outcome.reprompted is True


def test_a_second_answer_the_guard_repairs_is_kept_with_that_call_s_provenance(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """The second answer names a missing paragraph; its repair answers "Dry oak holds its shape", 5 of
    12, nearer, so kept. The kept metadata is the second call's: repaired, where the first was not."""
    outcome, calls = _mark_up(
        loaded, registry, "1.3.0", BOTH_WHOLE, TWO_OF_TWELVE, OUTSIDE_THE_PASSAGES, FIVE_OF_TWELVE
    )

    assert prompts_of(calls) == ["card.select", "card.markup", "card.markup", "model.repair"]
    assert spans_of(outcome) == [span(1, 0, 23), span(1, 4, 7, "highlight")]
    metadata = outcome.generated.metadata
    assert (metadata.prompt_id, metadata.prompt_version) == ("card.markup", "1.3.0")
    assert metadata.repair_attempted is True
    assert metadata.snapshot_ids == (outcome.generated.snapshot_id,)


@pytest.mark.parametrize(
    ("selection", "answer", "share"),
    [
        (BOTH_WHOLE, _markup_answer(span(1, 0, 13)), 3 / 12),
        (TEN_WORDS, _markup_answer(span(3, 0, 27)), 6 / 10),
    ],
    ids=["25 percent", "60 percent"],
)
def test_a_share_on_the_band_s_edge_is_inside_it(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    selection: dict[str, Any],
    answer: dict[str, Any],
    share: float,
) -> None:
    outcome, calls = _mark_up(loaded, registry, "1.3.0", selection, answer)

    assert prompts_of(calls) == ["card.select", "card.markup"]
    assert outcome.first_share == pytest.approx(share)
    assert outcome.reprompted is False


@pytest.mark.parametrize(
    ("selection", "answer", "percent"),
    [
        (BOTH_WHOLE, TWO_OF_TWELVE, 17),
        (TEN_WORDS, _markup_answer(span(2, 0, 21), span(3, 0, 14)), 70),
    ],
    ids=["just below", "just above"],
)
def test_a_share_just_outside_the_band_is_asked_again(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    selection: dict[str, Any],
    answer: dict[str, Any],
    percent: int,
) -> None:
    inside_the_band = _markup_answer(span(2, 0, 21))
    _, calls = _mark_up(loaded, registry, "1.3.0", selection, answer, inside_the_band)

    assert prompts_of(calls) == ["card.select", "card.markup", "card.markup"]
    assert calls[2].prompt.variables["earlier_underline_percent"] == percent


def test_the_share_is_measured_on_the_snapped_and_merged_answer(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """D|r and r|y o|a (1-2, 2-5) snap to 0-3 and 0-7 and merge into "Dry oak", 0-7: 2 of 12 as
    snapped; the spans given back are the snapped ones."""
    answered = _markup_answer(span(1, 1, 2), span(1, 2, 5))

    outcome, calls = _mark_up(loaded, registry, "1.3.0", BOTH_WHOLE, answered, FIVE_OF_TWELVE)

    assert outcome.first_share == pytest.approx(2 / 12)
    assert json.loads(str(calls[2].prompt.variables["earlier_spans"])) == [
        {"paragraph": 1, "start_offset": 0, "end_offset": 7, "style": "underline"}
    ]


@pytest.mark.parametrize("markup_version", ["1.1.0", "1.2.0"])
def test_an_earlier_version_never_asks_again_and_is_sent_what_it_always_was(
    loaded: LoadedSnapshot, registry: PromptRegistry, markup_version: str
) -> None:
    outcome, calls = _mark_up(loaded, registry, markup_version, BOTH_WHOLE, TWO_OF_TWELVE)

    assert prompts_of(calls) == ["card.select", "card.markup"]
    assert set(calls[1].prompt.variables) == {"research_need", "tag", "passages", "numbered_passages"}
    assert spans_of(outcome) == [span(1, 0, 7)]
    assert outcome.first_share is None
    assert outcome.kept_share is None
    assert outcome.reprompted is False


def test_mark_up_returns_the_kept_answer(loaded: LoadedSnapshot, registry: PromptRegistry) -> None:
    router = ScriptedModelRouter([BOTH_WHOLE, TWO_OF_TWELVE, FIVE_OF_TWELVE, SPARE])
    selector = CardSelector(
        StructuredOutputGuard(router, registry), select_version="1.1.0", markup_version="1.3.0"
    )
    selected = asyncio.run(selector.select(loaded, NEED))

    marked = asyncio.run(selector.mark_up(loaded, selected, NEED))

    assert [(s.paragraph, s.start_offset, s.end_offset) for s in marked.markup.spans] == [
        (1, 0, 23),
        (1, 4, 7),
    ]
