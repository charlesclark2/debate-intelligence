"""Lengthening a cut from a second look at it, and never anything else (v1-e09-t46).

`card.extend` is shown the source and where a cut starts and ends, and answers with the first and last
paragraph of the whole card (:class:`~debate_core.evidence.selection_contract.CutExtension`).
:func:`lengthened` keeps the earlier of the two starts and the later of the two ends, so whatever the
model answers, the cut still holds every word it held and is still one unbroken passage (v1-e09-t43).

An answer this module finds a problem with is repaired once, and then the first cut stands: the cut was
good enough to be a card before anyone looked twice. No limit on length is applied anywhere.

From `card.extend` 2.0.0 the model also labels each part it passes (v1-e09-t56), and :func:`read_labels` ends
the card where those labels do. That is the model's own judgement of the text, not a rule about length.

**Numbers only** (ADR-0006): the evidence is still sliced from the snapshot, at whole paragraphs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from debate_core.evidence.numbered_snapshot import NumberedOffsetError, NumberedSnapshot
from debate_core.evidence.selection_contract import (
    CardSelection,
    CutExtension,
    LabelledCutExtension,
    OverruledNumber,
    PassedPartKind,
    SelectedPassage,
)
from debate_core.evidence.selection_guard import GuardProblem, GuardProblemType

__all__ = ["LabelledReading", "extension_problems", "lengthened", "read_labels"]


_STOPS: Final = frozenset({PassedPartKind.REPEATS, PassedPartKind.ELSEWHERE})
_KEPT: Final = frozenset({PassedPartKind.ARGUMENT, PassedPartKind.SETUP})


@dataclass(frozen=True)
class LabelledReading:
    """What a labelled answer comes to (v1-e09-t56)."""

    ends: CutExtension
    """The card's two ends, where the answer's labels put them."""
    overruled: tuple[OverruledNumber, ...]
    """Why the labels set an end and not the answer's number, one for each such end, the start first."""


def _cut(selection: CardSelection) -> SelectedPassage:
    if len(selection.passages) != 1:
        raise ValueError(f"a second look is given one passage, not {len(selection.passages)}")
    return selection.passages[0]


def extension_problems(
    answer: CutExtension | LabelledCutExtension, selection: CardSelection, numbered: NumberedSnapshot
) -> tuple[GuardProblem, ...]:
    """Why ``answer`` cannot be read as the whole card around ``selection``'s cut; empty when it can.

    An answer inside the cut, or one that starts later or ends earlier, is not a problem: that end is
    left as it was. One that does not touch the cut is: it is another card, not this one lengthened.
    """
    cut = _cut(selection)
    try:
        numbered.passage_range(
            SelectedPassage(first_paragraph=answer.first_paragraph, last_paragraph=answer.last_paragraph)
        )
    except NumberedOffsetError as refused:
        return (GuardProblem((), GuardProblemType(refused.problem.value), refused.detail),)
    if answer.last_paragraph < cut.first_paragraph or answer.first_paragraph > cut.last_paragraph:
        return (
            GuardProblem(
                (),
                GuardProblemType.APART_FROM_THE_CUT,
                f"paragraphs {answer.first_paragraph} to {answer.last_paragraph} hold none of the first cut, "
                f"paragraphs {cut.first_paragraph} to {cut.last_paragraph}; answer with the whole card, the "
                "first cut included",
            ),
        )
    return ()


def lengthened(selection: CardSelection, answer: CutExtension) -> CardSelection:
    """``selection`` from the earlier start to the later end, at whole paragraphs.

    An end the answer does not move stays exactly as it was, so the markup call about a cut that was left
    alone is asked word for word as it would have been without a second look.
    """
    cut = _cut(selection)
    moved: dict[str, int | None] = {}
    if answer.first_paragraph < cut.first_paragraph:
        moved |= {"first_paragraph": answer.first_paragraph, "start_offset": 0}
    if answer.last_paragraph > cut.last_paragraph:
        moved |= {"last_paragraph": answer.last_paragraph, "end_offset": None}
    if not moved:
        return selection
    return selection.model_copy(update={"passages": (cut.model_copy(update=moved),)})


def read_labels(
    answer: LabelledCutExtension, selection: CardSelection, numbered: NumberedSnapshot
) -> LabelledReading:
    """Where ``answer`` puts the ends of the card around ``selection``'s cut, once its labels are read.

    On each side the card ends at the last paragraph labelled argument or setup before the first one labelled
    as a repeat or as about something else, and at the cut's own end when there is none, so it is never held
    inside the first cut. That is where the prompt tells the model to put its number. Where the number is
    somewhere else, the labels still decide, and the reading says how the two disagreed (the PM's ruling of
    2026-12-26).

    ``answer`` has no problem (:func:`extension_problems`), so its numbers are paragraphs of the article.
    """
    cut = _cut(selection)
    first, start = _end_of_one_side(
        answer, cut.first_paragraph, range(cut.first_paragraph - 1, 0, -1), answer.first_paragraph
    )
    last, end = _end_of_one_side(
        answer,
        cut.last_paragraph,
        range(cut.last_paragraph + 1, numbered.paragraph_count + 1),
        answer.last_paragraph,
    )
    return LabelledReading(
        ends=CutExtension(first_paragraph=first, last_paragraph=last),
        overruled=tuple(kind for kind in (start, end) if kind is not None),
    )


def _end_of_one_side(
    answer: LabelledCutExtension, edge: int, outwards: range, number: int
) -> tuple[int, OverruledNumber | None]:
    """The paragraph the labels end the card at, walking ``outwards`` from the cut's ``edge``, and how the
    answer's own ``number`` disagreed with it; None when it did not. A number inside the cut is its edge."""
    kept = edge
    for paragraph in outwards:
        labels = _labels(answer, paragraph)
        if labels & _STOPS:
            break
        if labels & _KEPT:
            kept = paragraph
    taken_in = outwards[: outwards.index(number) + 1] if number in outwards else outwards[:0]
    beyond = taken_in[abs(kept - edge) :]
    if beyond:
        if any(_labels(answer, paragraph) & _STOPS for paragraph in beyond):
            return kept, OverruledNumber.REPEATS_OR_ELSEWHERE
        aside = PassedPartKind.ASIDE in _labels(answer, number)
        return kept, OverruledNumber.ASIDE if aside else OverruledNumber.NO_LABEL
    return kept, OverruledNumber.SHORT_OF_ITS_LABELS if len(taken_in) < abs(kept - edge) else None


def _labels(answer: LabelledCutExtension, paragraph: int) -> set[PassedPartKind]:
    """Both sides' parts are read, so a part listed on the wrong side still counts."""
    return {
        part.does
        for part in (*answer.before, *answer.after)
        if part.first_paragraph <= paragraph <= part.last_paragraph
    }
