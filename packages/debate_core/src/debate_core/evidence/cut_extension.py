"""Lengthening a cut from a second look at it, and never anything else (v1-e09-t46).

`card.extend` is shown the source and where a cut starts and ends, and answers with the first and last
paragraph of the whole card (:class:`~debate_core.evidence.selection_contract.CutExtension`).
:func:`lengthened` keeps the earlier of the two starts and the later of the two ends, so whatever the
model answers, the cut still holds every word it held and is still one unbroken passage (v1-e09-t43).

An answer this module finds a problem with is repaired once, and then the first cut stands: the cut was
good enough to be a card before anyone looked twice. No limit on length is applied anywhere.

From `card.extend` 2.0.0 the model also labels each part it passes (v1-e09-t56), and :func:`read_labels` holds
the cut short of a part the model itself called a repeat or about something else. That is the model's own
judgement of the text, not a rule about length.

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
    """The card's two ends: the answer's own numbers, unless a label stops them sooner."""
    stopped: bool
    """Whether a label stopped them."""
    differs: bool
    """Whether the answer's numbers are not where its own labels put the card's ends."""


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

    On each side the answer's own number stands unless it takes in a paragraph the answer labelled as a repeat
    or as about something else. Then the card ends at the last paragraph before that one labelled argument or
    setup, or at the cut's own end when there is none, so it is never held inside the first cut. Any other
    disagreement between the numbers and the labels is only recorded.

    ``answer`` has no problem (:func:`extension_problems`), so its numbers are paragraphs of the article.
    """
    cut = _cut(selection)
    count = numbered.paragraph_count
    kept_first, stop_before = _outwards(
        answer, range(cut.first_paragraph - 1, answer.first_paragraph - 1, -1), cut.first_paragraph
    )
    kept_last, stop_after = _outwards(
        answer, range(cut.last_paragraph + 1, answer.last_paragraph + 1), cut.last_paragraph
    )
    labelled_first, _ = _outwards(answer, range(cut.first_paragraph - 1, 0, -1), cut.first_paragraph)
    labelled_last, _ = _outwards(answer, range(cut.last_paragraph + 1, count + 1), cut.last_paragraph)
    answered = (
        min(answer.first_paragraph, cut.first_paragraph),
        max(answer.last_paragraph, cut.last_paragraph),
    )
    return LabelledReading(
        ends=CutExtension(
            first_paragraph=kept_first if stop_before else answer.first_paragraph,
            last_paragraph=kept_last if stop_after else answer.last_paragraph,
        ),
        stopped=stop_before or stop_after,
        differs=answered != (labelled_first, labelled_last),
    )


def _outwards(answer: LabelledCutExtension, passed: range, edge: int) -> tuple[int, bool]:
    """The last of the ``passed`` paragraphs worth keeping, walking out from the cut's ``edge``, and whether a
    labelled stop ended the walk. Both sides' parts are read, so a part listed on the wrong side still counts.
    """
    kept = edge
    for paragraph in passed:
        labels = {
            part.does
            for part in (*answer.before, *answer.after)
            if part.first_paragraph <= paragraph <= part.last_paragraph
        }
        if labels & _STOPS:
            return kept, True
        if labels & _KEPT:
            kept = paragraph
    return kept, False
