"""Widening a card selection's passages to whole words (v1-e09-t09, the PM's ruling 2 of 2026-12-03).

The coach never starts or ends a selection inside a word; the models did on about a quarter of the
golden cards (v1-e09-t03's boundary measurement), because a miscounted offset lands a character or
two into a word. :func:`snap_selection` moves each passage's start back and its end forward to the
edges of the word they fall in, and nothing more.

**Inside a word.** Position ``p`` of a paragraph's text is inside a word when the characters on both
sides of it, ``text[p - 1]`` and ``text[p]``, are letters or digits (``str.isalnum``). That is the
definition v1-e09-t03 counted the boundaries with, so the snap moves exactly what was counted. A
space, a punctuation mark, an apostrophe or a hyphen is not a letter or digit, so a boundary next to
one is not inside a word and is never moved.

**Only through the one word.** A start moves back while it is inside a word, an end forward while it
is. Each stops at the word's edge, so the snap never crosses a space, a punctuation mark or a
paragraph break. It works on the text of the paragraph the model named, so it never leaves it.

**Joined.** Passages that overlap or touch after widening are joined into one, so the contract's
"passages may touch but not overlap" still holds, and the passage count only falls.

**Offsets only** (ADR-0006). The snap returns a :class:`CardSelection` of paragraph numbers and
offsets; the evidence is still sliced from the snapshot at them and verified. A markup span is never
snapped: the coach ends spans inside a word on purpose.
"""

from __future__ import annotations

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, MarkupSuggestion, SelectedPassage

__all__ = ["boundaries_inside_words", "inside_word", "snap_markup", "snap_selection"]


def inside_word(text: str, position: int) -> bool:
    """Whether `position` of `text` falls between two letters or digits."""
    return 0 < position < len(text) and text[position - 1].isalnum() and text[position].isalnum()


def _paragraph_text(numbered: NumberedSnapshot, number: int) -> str:
    return numbered.source.paragraph_text(numbered.paragraph_id(number))


def _start_text(passage: SelectedPassage, numbered: NumberedSnapshot) -> str:
    return _paragraph_text(numbered, passage.first_paragraph)


def _end_text(passage: SelectedPassage, numbered: NumberedSnapshot) -> str:
    return _paragraph_text(numbered, passage.last_paragraph)


def _moves(passage: SelectedPassage, numbered: NumberedSnapshot) -> tuple[bool, bool]:
    """Whether the passage's start, and its end, fall inside a word. A null end is the paragraph's end."""
    start = inside_word(_start_text(passage, numbered), passage.start_offset)
    end = passage.end_offset is not None and inside_word(_end_text(passage, numbered), passage.end_offset)
    return start, end


def boundaries_inside_words(selection: CardSelection, numbered: NumberedSnapshot) -> int:
    """How many passage starts and ends of `selection` fall inside a word: the ones the snap moves."""
    return sum(sum(_moves(passage, numbered)) for passage in selection.passages)


def _widened(passage: SelectedPassage, numbered: NumberedSnapshot) -> SelectedPassage:
    start_text = _start_text(passage, numbered)
    start = passage.start_offset
    while inside_word(start_text, start):
        start -= 1
    end = passage.end_offset
    if end is not None:
        end_text = _end_text(passage, numbered)
        while inside_word(end_text, end):
            end += 1
    return passage.model_copy(update={"start_offset": start, "end_offset": end})


def snap_selection(selection: CardSelection, numbered: NumberedSnapshot) -> CardSelection:
    """`selection` with every passage widened to whole words, and passages that then meet joined.

    An answer with no boundary inside a word is returned as it is. Otherwise the passages come back in
    the snapshot's order, each widened, with any two that overlap or touch joined into one.
    """
    if not boundaries_inside_words(selection, numbered):
        return selection
    widened = sorted(
        (_widened(passage, numbered) for passage in selection.passages),
        key=lambda passage: numbered.passage_range(passage),
    )
    joined: list[SelectedPassage] = []
    for passage in widened:
        if joined:
            previous = joined[-1]
            _, previous_end = numbered.passage_range(previous)
            start, end = numbered.passage_range(passage)
            if start <= previous_end:
                if end > previous_end:
                    joined[-1] = previous.model_copy(
                        update={"last_paragraph": passage.last_paragraph, "end_offset": passage.end_offset}
                    )
                continue
        joined.append(passage)
    return selection.model_copy(update={"passages": joined})


def snap_markup(markup: MarkupSuggestion, numbered: NumberedSnapshot) -> MarkupSuggestion:
    """SKELETON for the red run: returns the answer as given."""
    return markup
