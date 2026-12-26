"""A card's passages as `card.markup` 2.0.0 reads them, and its answer as offsets again (v1-e09-t18).

The model is shown each sentence of the card's passages on a line of its own, with a label, and each word
after its number in that sentence::

    [P1.S1] 1|The 2|ferry 3|failed.
    [P1.S2] 1|Dr. 2|Ames 3|blamed 4|rust.

and answers with those numbers (:mod:`debate_core.evidence.labelled_markup_contract`). It never counts: a
number it may name is printed beside its word (the PM's ruling Q3 of 2026-12-22, ADR-0022).

:meth:`LabelledPassages.resolve` turns an answer into the
:class:`~debate_core.evidence.selection_contract.MarkupSuggestion` that `card.markup` 1.x answers with, so
the merge, the guard, the card mapping and the verifier take it as they take any other, and only offsets
are stored. A number that was not shown is a
:class:`~debate_core.evidence.selection_guard.GuardProblem`: the answer gets its one repair, and then the
card is refused. It is never moved to the nearest number.

**What is shown.** Only the words inside a passage, passages that touch being one, as the guard joins them.
A sentence a passage starts or ends inside keeps its own label, and its words keep the numbers they have in
the whole sentence. A word a passage's edge cuts through is not shown. Marking such a sentence whole marks
the words shown.

Nothing here reads text a model wrote, and no message holds the snapshot's words.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.domain import SpanStyle
from debate_core.evidence.labelled_markup_contract import LabelledMarkup, LabelledSpan
from debate_core.evidence.numbered_snapshot import PARAGRAPH_SEPARATOR, NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, MarkupSpan, MarkupSuggestion
from debate_core.evidence.selection_guard import GuardProblem, GuardProblemType, joined_ranges
from debate_core.evidence.sentences import split_sentences, split_words
from debate_core.evidence.span_merge import merge_same_style_spans

__all__ = ["LabelledPassages", "ResolvedMarkup", "sentence_label"]

type _Words = dict[int, tuple[int, int]]
"""The words shown of one sentence: each number, and the word's `[start, end)` in the snapshot."""


def sentence_label(paragraph: int, sentence: int) -> str:
    """The label sentence ``sentence`` of paragraph ``paragraph`` is shown with, such as ``[P3.S2]``."""
    return f"[P{paragraph}.S{sentence}]"


@dataclass(frozen=True, slots=True)
class ResolvedMarkup:
    """An answer as offsets, or why it names something that was not shown. One of the two is empty."""

    markup: MarkupSuggestion | None
    """The answer's spans in its own order, one for one, with its rationale; None when any has a problem."""
    problems: tuple[GuardProblem, ...] = ()


class LabelledPassages:
    """The sentences and words of `selection`'s passages in `numbered`, each with the number it is named by.

    `selection` must be one the guard accepted for `numbered`, as for
    :func:`~debate_core.evidence.selection_guard.markup_problems`.
    """

    def __init__(self, numbered: NumberedSnapshot, selection: CardSelection) -> None:
        self._numbered: Final = numbered
        self._lines: Final[list[list[tuple[int, int, _Words]]]] = []
        self._shown: Final[dict[int, dict[int, _Words]]] = {}
        text = numbered.source.text
        for low, high in joined_ranges(sorted(numbered.passage_range(one) for one in selection.passages)):
            lines: list[tuple[int, int, _Words]] = []
            first, last = numbered.to_paragraph_offset(low)[0], numbered.to_paragraph_offset(high)[0]
            for number in range(first, last + 1):
                paragraph = numbered.paragraph(number)
                sentences = split_sentences(text, paragraph.start, paragraph.end)
                for sentence, (start, end) in enumerate(sentences, start=1):
                    words = {
                        word: (word_start, word_end)
                        for word, (word_start, word_end) in enumerate(split_words(text, start, end), start=1)
                        if low <= word_start and word_end <= high
                    }
                    if words:
                        lines.append((number, sentence, words))
                        self._shown.setdefault(number, {}).setdefault(sentence, {}).update(words)
            if lines:
                self._lines.append(lines)

    def render(self) -> str:
        """The text the prompt shows: a line for each sentence, and a blank line between paragraphs and
        between passages."""
        text = self._numbered.source.text
        blocks: list[list[str]] = []
        for lines in self._lines:
            before = None
            for paragraph, sentence, words in lines:
                if paragraph != before:
                    blocks.append([])
                    before = paragraph
                numbered = (f"{n}|{text[a:b]}" for n, (a, b) in words.items())
                blocks[-1].append(" ".join((sentence_label(paragraph, sentence), *numbered)))
        return PARAGRAPH_SEPARATOR.join("\n".join(block) for block in blocks)

    def passages(self) -> str:
        """The passages as the prompt lists them, each by the labels of its first and last sentences."""
        return "\n".join(
            f"- {sentence_label(*lines[0][:2])} to {sentence_label(*lines[-1][:2])}" for lines in self._lines
        )

    def resolve(self, answer: LabelledMarkup) -> ResolvedMarkup:
        """`answer` as offsets, or every number in it that names nothing shown."""
        problems: list[GuardProblem] = []
        spans: list[MarkupSpan] = []
        for index, span in enumerate(answer.spans):
            wrong = self._problems(index, span)
            problems.extend(wrong)
            if not wrong:
                first, last = self._words(span)
                shown = self._shown[span.paragraph]
                start = shown[span.first_sentence][first][0]
                end = shown[span.last_sentence][last][1]
                spans.append(
                    MarkupSpan(
                        paragraph=span.paragraph,
                        start_offset=self._numbered.to_paragraph_offset(start)[1],
                        end_offset=self._numbered.to_paragraph_offset(end)[1],
                        style=span.style,
                        purpose=span.purpose,
                    )
                )
        if problems:
            return ResolvedMarkup(None, tuple(problems))
        return ResolvedMarkup(MarkupSuggestion(spans=tuple(spans), rationale=answer.rationale))

    def named(self, answer: LabelledMarkup) -> tuple[str, ...]:
        """How a problem names each span of an answer that resolves: by label and word, not by offset."""
        names: list[str] = []
        for span in answer.spans:
            first, last = self._words(span)
            names.append(
                f"{sentence_label(span.paragraph, span.first_sentence)} word {first} to "
                f"{sentence_label(span.paragraph, span.last_sentence)} word {last}"
            )
        return tuple(names)

    def grown_to_sentences(self, markup: MarkupSuggestion) -> MarkupSuggestion:
        """`markup` with each underline grown to the whole of every sentence it marks a word of (v1-e09-t45).

        The rule, fixed before any held-out answer to it existed:

        * An underline starts at the first word shown of its first sentence and ends at the last word shown
          of its last, as if the model had named those sentences whole. The sentences are the ones the prompt
          showed, so the prompt version's own rule splits them, and a sentence the cut's edge runs through
          grows to that edge and no further.
        * A phrase across two sentences grows to both. Two phrases in one sentence become one underline of
          it. An underline that is whole already is unchanged. Two neighbouring sentences underlined apart
          stay two underlines.
        * Highlights are returned as they were given, and no text is read or changed: only offsets move.

        `markup` is an answer to these passages that the guard accepted.
        """

        def grown(span: MarkupSpan) -> MarkupSpan:
            if span.style is not SpanStyle.UNDERLINE:
                return span
            low, high = self._numbered.span_range(span)
            words = [
                word
                for lines in self._lines
                for paragraph, _, shown in lines
                if paragraph == span.paragraph and any(a < high and low < b for a, b in shown.values())
                for word in shown.values()
            ]
            return span.evolve(
                start_offset=self._numbered.to_paragraph_offset(min(a for a, _ in words))[1],
                end_offset=self._numbered.to_paragraph_offset(max(b for _, b in words))[1],
            )

        return merge_same_style_spans(markup.evolve(spans=tuple(grown(span) for span in markup.spans)))

    def _words(self, span: LabelledSpan) -> tuple[int, int]:
        """The numbers of the span's first and last words: those it names, else its sentences' own."""
        shown = self._shown[span.paragraph]
        return (
            min(shown[span.first_sentence]) if span.first_word is None else span.first_word,
            max(shown[span.last_sentence]) if span.last_word is None else span.last_word,
        )

    def _problems(self, index: int, span: LabelledSpan) -> list[GuardProblem]:
        def not_shown(field: str, named: str, shown: str = "") -> GuardProblem:
            return GuardProblem(
                ("spans", index, field),
                GuardProblemType.LABEL_NOT_SHOWN,
                f"span {index} names {named}, which is not shown{shown}",
            )

        sentences = self._shown.get(span.paragraph)
        if sentences is None:
            return [not_shown("paragraph", f"paragraph {span.paragraph}")]
        problems: list[GuardProblem] = []
        for end, sentence, word in (
            ("first", span.first_sentence, span.first_word),
            ("last", span.last_sentence, span.last_word),
        ):
            label = sentence_label(span.paragraph, sentence)
            if sentence not in sentences:
                shown = f"; paragraph {span.paragraph} shows sentences {_runs(sentences)}"
                problems.append(not_shown(f"{end}_sentence", label, shown))
            elif word is not None and word not in sentences[sentence]:
                shown = f"; {label} shows words {_runs(sentences[sentence])}"
                problems.append(not_shown(f"{end}_word", f"word {word} of {label}", shown))
        if problems:
            return problems
        reversed_range = None
        first, last = self._words(span)
        if span.last_sentence < span.first_sentence:
            reversed_range = (
                f"span {index} ends in sentence {span.last_sentence}, before it starts in sentence "
                f"{span.first_sentence}"
            )
        elif span.last_sentence == span.first_sentence and last < first:
            reversed_range = (
                f"span {index} ends at word {last} of {sentence_label(span.paragraph, span.last_sentence)}, "
                f"before it starts at word {first}"
            )
        if reversed_range is None:
            return []
        return [GuardProblem(("spans", index), GuardProblemType.REVERSED_RANGE, reversed_range)]


def _runs(numbers: Iterable[int]) -> str:
    """`numbers` as runs, such as ``1 to 2, 5 to 6``; a run of one is the number itself."""
    runs: list[list[int]] = []
    for number in sorted(numbers):
        if runs and number == runs[-1][-1] + 1:
            runs[-1].append(number)
        else:
            runs.append([number])
    return ", ".join(_run(run) for run in runs)


def _run(run: Sequence[int]) -> str:
    return str(run[0]) if len(run) == 1 else f"{run[0]} to {run[-1]}"
