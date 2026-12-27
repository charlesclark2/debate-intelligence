"""How much of a card's selection a markup answer underlines, and the band it should fall in (v1-e09-t13).

On `card.markup` 1.1.0, Sonnet 5.5 underlined a median 15% of the passages it was given, where Sonnet 4.6
underlined 49% and the coach a median 40% (v1-e09-t12, v1-e09-t13's proposal). From `card.markup` 1.3.0,
:class:`~debate_core.application.card_selection.CardSelector` measures each answer's share with
:func:`underline_share` and, when it falls outside the band, asks the model once more, giving it the
measured share (the PM's rulings Q1 and Q8 of 2026-12-15).

**The share.** The selection's words that are underlined, over the selection's words. A word is a
maximal run of characters that are not whitespace, inside one passage: a passage's edge ends a word, so
only the card's own text is counted. A word counts as underlined when at least half its characters are,
v1-e09-t15's word rule for the card span evaluation. Highlights are not counted: every highlight lies
inside an underline in a guarded answer.

**The band** is 25% to 60%, both edges inside (:data:`UNDERLINE_SHARE_LOW`, :data:`UNDERLINE_SHARE_HIGH`).
The coach's own cards fall outside it on 11 of the 30 golden cards, mostly long ones; the PM kept it for
the share of the model's own, shorter selection.

**Offsets only** (ADR-0006). The measure reads the snapshot's text to find its words and returns a number.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Final

from debate_core.domain import Card, SpanStyle
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, MarkupSuggestion

__all__ = [
    "UNDERLINE_SHARE_HIGH",
    "UNDERLINE_SHARE_LOW",
    "card_underlines_every_word",
    "distance_from_band",
    "underline_share",
    "underlines_every_word",
]

UNDERLINE_SHARE_LOW: Final = 0.25
"""The lowest underline share that is not re-prompted (the PM's ruling Q1, 2026-12-15)."""

UNDERLINE_SHARE_HIGH: Final = 0.60
"""The highest underline share that is not re-prompted (the PM's ruling Q1, 2026-12-15)."""

Range = tuple[int, int]


def underline_share(
    markup: MarkupSuggestion, selection: CardSelection, numbered: NumberedSnapshot
) -> float | None:
    """The share of `selection`'s words that `markup` underlines, or None when it has no words.

    `markup` is an answer the guard accepted for `selection` in `numbered`, so every offset is valid.
    """
    text = numbered.source.text
    words = [word for passage in selection.passages for word in _words(text, numbered.passage_range(passage))]
    if not words:
        return None
    underlined = _joined(
        [numbered.span_range(span) for span in markup.spans if span.style is SpanStyle.UNDERLINE]
    )
    marked = sum(1 for word in words if 2 * _inside(word, underlined) >= word[1] - word[0])
    return marked / len(words)


def underlines_every_word(
    markup: MarkupSuggestion, selection: CardSelection, numbered: NumberedSnapshot
) -> bool:
    """Whether `markup` underlines every letter and digit of `selection` (v1-e09-t58).

    Every word and nothing less: one word left, or part of one, is enough to say no. Punctuation is not a
    word, so a dash or a full stop left alone does not count as one. A selection with no word says no.
    `markup` is an answer the guard accepted for `selection`, as for :func:`underline_share`.
    """
    return _every_letter_inside(
        numbered.source.text,
        [numbered.passage_range(passage) for passage in selection.passages],
        [numbered.span_range(span) for span in markup.spans if span.style is SpanStyle.UNDERLINE],
    )


def card_underlines_every_word(card: Card) -> bool:
    """:func:`underlines_every_word`, asked of a finished card and its own marks (`v1-e42-t15`).

    What a model was asked, and what it answered, play no part. A card with no text says no.
    """
    return _every_letter_inside(
        card.evidence_text,
        [(0, len(card.evidence_text))],
        [(span.start_offset, span.end_offset) for span in card.spans if span.style is SpanStyle.UNDERLINE],
    )


def distance_from_band(share: float) -> float:
    """How far `share` lies outside the band: 0 inside it, edges included."""
    return max(0.0, UNDERLINE_SHARE_LOW - share, share - UNDERLINE_SHARE_HIGH)


def _every_letter_inside(text: str, passages: Sequence[Range], underlined: Sequence[Range]) -> bool:
    """Whether `passages` of `text` hold a letter or digit, and `underlined` covers every one."""
    joined = _joined(underlined)
    held = False
    for passage in passages:
        for position in range(*passage):
            if text[position].isalnum():
                held = True
                if not _inside((position, position + 1), joined):
                    return False
    return held


def _words(text: str, passage: Range) -> Iterator[Range]:
    start: int | None = None
    low, high = passage
    for position in range(low, high):
        if text[position].isspace():
            if start is not None:
                yield (start, position)
                start = None
        elif start is None:
            start = position
    if start is not None:
        yield (start, high)


def _joined(ranges: Sequence[Range]) -> list[Range]:
    joined: list[list[int]] = []
    for start, end in sorted(ranges):
        if joined and start <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], end)
        else:
            joined.append([start, end])
    return [(start, end) for start, end in joined]


def _inside(word: Range, ranges: Sequence[Range]) -> int:
    start, end = word
    return sum(max(0, min(end, high) - max(start, low)) for low, high in ranges)
