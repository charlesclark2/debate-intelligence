"""Shortening a joined cut at its two ends, and never anywhere else (v1-e09-t56).

`card.select` often names several passages, and the cut is everything from the first to the last
(v1-e09-t43), which can hold a long stretch about something else. `card.trim` is shown that cut and answers
with the card's first and last paragraph (:class:`~debate_core.evidence.selection_contract.CutTrim`).
:func:`trimmed` keeps the cut between them, so whatever the model answers, the card is one unbroken run of
whole paragraphs the cut already held.

A number outside the cut counts as the cut's own end, since a trim cannot add. An answer this module finds a
problem with is repaired once, and then the cut stands whole. No length is looked at anywhere: how much comes
off is the model's judgement of the argument, and a long argument stays long.

**Numbers only** (ADR-0006): the evidence is still sliced from the snapshot, at whole paragraphs.
"""

from __future__ import annotations

from debate_core.evidence.selection_contract import CardSelection, CutTrim, SelectedPassage
from debate_core.evidence.selection_guard import GuardProblem, GuardProblemType

__all__ = ["trim_problems", "trimmed"]


def _cut(selection: CardSelection) -> SelectedPassage:
    if len(selection.passages) != 1:
        raise ValueError(f"a trim is given one passage, not {len(selection.passages)}")
    return selection.passages[0]


def trim_problems(answer: CutTrim, selection: CardSelection) -> tuple[GuardProblem, ...]:
    """Why ``answer`` cannot be read as part of ``selection``'s cut; empty when it can.

    Its labels are never a reason: they are how the model works, and refusing them would lose a good cut."""
    cut = _cut(selection)
    first, last = answer.first_paragraph, answer.last_paragraph
    if first > last:
        return (
            GuardProblem(
                (),
                GuardProblemType.REVERSED_RANGE,
                f"the card starts at paragraph {first} and ends at paragraph {last}",
            ),
        )
    if last < cut.first_paragraph or first > cut.last_paragraph:
        return (
            GuardProblem(
                (),
                GuardProblemType.APART_FROM_THE_CUT,
                f"paragraphs {first} to {last} hold none of the cut, paragraphs {cut.first_paragraph} to "
                f"{cut.last_paragraph}; answer with the part of the cut that is the card",
            ),
        )
    return ()


def trimmed(selection: CardSelection, answer: CutTrim) -> CardSelection:
    """``selection`` from the later start to the earlier end, at whole paragraphs.

    An end the answer does not move stays exactly as it was, so the markup call about a cut left whole is
    asked word for word as it would have been without a trim.
    """
    cut = _cut(selection)
    moved: dict[str, int | None] = {}
    if answer.first_paragraph > cut.first_paragraph:
        moved |= {"first_paragraph": answer.first_paragraph, "start_offset": 0}
    if answer.last_paragraph < cut.last_paragraph:
        moved |= {"last_paragraph": answer.last_paragraph, "end_offset": None}
    if not moved:
        return selection
    return selection.model_copy(update={"passages": (cut.model_copy(update=moved),)})
