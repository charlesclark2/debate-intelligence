"""Lengthening a cut from a second look at it, and never anything else (v1-e09-t46).

`card.extend` is shown the source and where a cut starts and ends, and answers with the first and last
paragraph of the whole card (:class:`~debate_core.evidence.selection_contract.CutExtension`).
:func:`lengthened` keeps the earlier of the two starts and the later of the two ends, so whatever the
model answers, the cut still holds every word it held and is still one unbroken passage (v1-e09-t43).

An answer this module finds a problem with is repaired once, and then the first cut stands: the cut was
good enough to be a card before anyone looked twice. No limit on length is applied anywhere.

**Numbers only** (ADR-0006): the evidence is still sliced from the snapshot, at whole paragraphs.
"""

from __future__ import annotations

from debate_core.evidence.numbered_snapshot import NumberedOffsetError, NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, CutExtension, SelectedPassage
from debate_core.evidence.selection_guard import GuardProblem, GuardProblemType

__all__ = ["extension_problems", "lengthened"]


def _cut(selection: CardSelection) -> SelectedPassage:
    if len(selection.passages) != 1:
        raise ValueError(f"a second look is given one passage, not {len(selection.passages)}")
    return selection.passages[0]


def extension_problems(
    answer: CutExtension, selection: CardSelection, numbered: NumberedSnapshot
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
