"""Where an underlined stretch stops: how often partway through a sentence, and what finishing it gives.

The coach's cards stopped being underlined to the ends of sentences (the PM's audit of 2026-12-22,
v1-e09-t18). This counts it, for a model's card and for the coach's, by the sentence rule `card.markup`
2.0.0 is shown with (:mod:`debate_core.evidence.sentences`):

* A **stretch** is underlining joined across word breaks, as a read stretch is of highlighting.
* It **ends mid-sentence** when a letter or a digit is left between its end and its sentence's end.
* It is **long** at :data:`LONG_STRETCH_WORDS` words or more. The coach underlines short phrases inside
  sentences on purpose, so the rate over every stretch is not a fault by itself: the rate over the long
  ones is the one that tells a deliberate phrase from a sentence cut short.

:func:`finished` runs each stretch on to its sentence's end, inside the passage it is in. It is what code
could do for nothing, and what a new markup format has to beat (the PM's ruling Q6).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final

from tests.evals.card_spans.metrics import read_stretches

from debate_core.evidence.sentences import split_sentences
from debate_core.evidence.snapshot_text import SnapshotText

__all__ = ["LONG_STRETCH_WORDS", "StretchEnds", "finished", "sentences_of", "stretch_ends"]

LONG_STRETCH_WORDS: Final = 15

type Range = tuple[int, int]


@dataclass(frozen=True)
class StretchEnds:
    """How many underlined stretches there are, how many end mid-sentence, and the same of the long ones."""

    stretches: int = 0
    mid_sentence: int = 0
    long: int = 0
    long_mid_sentence: int = 0

    def __add__(self, other: StretchEnds) -> StretchEnds:
        return StretchEnds(
            self.stretches + other.stretches,
            self.mid_sentence + other.mid_sentence,
            self.long + other.long,
            self.long_mid_sentence + other.long_mid_sentence,
        )

    @property
    def rate(self) -> float | None:
        return self.mid_sentence / self.stretches if self.stretches else None

    @property
    def long_rate(self) -> float | None:
        return self.long_mid_sentence / self.long if self.long else None


def sentences_of(snapshot: SnapshotText) -> tuple[Range, ...]:
    """Every sentence of the snapshot, in order, as snapshot offsets."""
    return tuple(
        sentence
        for paragraph in snapshot.paragraphs
        for sentence in split_sentences(snapshot.text, paragraph.start, paragraph.end)
    )


def stretch_ends(text: str, sentences: Sequence[Range], underline: Sequence[Range]) -> StretchEnds:
    """The stretches of `underline` counted, by where each one ends."""
    counted = StretchEnds()
    for start, end in read_stretches(text, underline):
        left = text[end : _sentence_end(sentences, end)]
        mid = any(character.isalnum() for character in left)
        long = len(text[start:end].split()) >= LONG_STRETCH_WORDS
        counted += StretchEnds(1, int(mid), int(long), int(long and mid))
    return counted


def finished(
    text: str, sentences: Sequence[Range], underline: Sequence[Range], passages: Iterable[Range]
) -> tuple[Range, ...]:
    """`underline` with each stretch run on to the end of its last sentence, inside its own passage."""
    held = tuple(passages)
    ranges: list[Range] = []
    for start, end in read_stretches(text, underline):
        limit = max((high for low, high in held if low < end <= high), default=end)
        ranges.append((start, max(end, min(_sentence_end(sentences, end), limit))))
    return read_stretches(text, ranges)


def _sentence_end(sentences: Sequence[Range], end: int) -> int:
    """Where the sentence holding the character before `end` ends; `end` itself when none does."""
    return next((high for low, high in sentences if low < end <= high), end)
