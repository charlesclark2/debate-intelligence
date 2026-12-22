"""Splitting a snapshot paragraph into the sentences and words `card.markup` 2.0.0 names (v1-e09-t18).

The model is shown each sentence with a label and each word with its number, and answers with those
numbers (:mod:`debate_core.evidence.labelled_passages`). So where a sentence ends is part of what a
prompt version means: :data:`SENTENCE_RULE_VERSION` names this rule, `card.markup` 2.0.0 is bound to
version 1 of it, and a change to what it splits is a new rule version and a new prompt version (the PM's
ruling Q1 of 2026-12-22).

**The rule.** A sentence ends at `.`, `!`, `?` or an ellipsis that is followed by white space, together
with the closing quotation marks and brackets and the note numbers written straight after it. When it is
not clear that a sentence ends there, it does not: the next words then belong to the same sentence, where
a phrase of them can still be named by its words. So nothing is split:

* before a word that starts in lower case, whatever opens it;
* after an abbreviation, a single letter (an initial, or `v.` in a case name) or letters with stops
  between them (`U.S.`, `a.m.`);
* after `No.`, `p.` and the like before a number. Before anything else, `no.` is the word;
* after a number or a letter that starts the sentence, which numbers a list item;
* where a note number and a decimal look the same (`2020.12 Imports`).

A sentence never crosses a paragraph break, since the caller gives one paragraph. A heading, a list item
or a caption with no stop inside it is one sentence.

A wrong split cannot misquote: every mark is still a range of the snapshot's own text. Nothing here is
stored.
"""

from __future__ import annotations

import re
from typing import Final

__all__ = ["SENTENCE_RULE_VERSION", "split_sentences", "split_words"]

SENTENCE_RULE_VERSION: Final = "1"
"""The version of the rule below. Raise it with any change that moves a split, and bind a new
`card.markup` version to it (`MARKUP_SENTENCE_RULES` in :mod:`debate_core.application.card_selection`)."""

_CLOSERS: Final = "\"'\u201d\u2019)\\]"
_NOTES: Final = (
    r"(?:\[\d{1,3}(?:\s?[,\u2013-]\s?\d{1,3})*\])+"  # [12], [12][13], [4, 7]
    r"|\d{1,3}(?:[,\u2013-]\d{1,3})*"  # 12, 12,13
    r"|[\u00b9\u00b2\u00b3\u2070-\u2079]+"  # superscript digits
)
_STOP: Final = re.compile(rf"(?P<stop>[.!?\u2026]+)(?P<closers>[{_CLOSERS}]*)(?P<notes>{_NOTES})?(?=\s)")
_WORD: Final = re.compile(r"\S+")
_BEFORE_STOP: Final = re.compile(r"[\w.]+\Z")
_LETTERS_WITH_STOPS: Final = re.compile(r"(?:[a-z]\.)+[a-z]")
_ITEM_NUMBER: Final = re.compile(r"[(\[]?(?:\d{1,3}|[a-z]|[ivxlc]{1,5})", re.IGNORECASE)
_FIRST_CHARACTER: Final = re.compile(r"[^\W_]")

# fmt: off
_ABBREVIATIONS: Final = frozenset({
    "mr", "mrs", "ms", "dr", "prof", "sen", "rep", "gov", "gen", "col", "lt", "sgt", "capt", "st", "jr",
    "sr", "hon", "rev", "pres", "inc", "ltd", "corp", "co", "dept", "est", "approx", "al", "etc", "vs",
    "cf", "ed", "eds", "ph.d", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct",
    "nov", "dec",
})
# fmt: on
"""Lower case, without the last stop. A single letter needs no entry."""
_BEFORE_A_NUMBER: Final = frozenset({"no", "nos", "vol", "pp", "fig", "figs", "sec", "art", "ch"})
"""Abbreviations only when a number follows: `no.` and `art.` end sentences as words."""


def split_sentences(text: str, start: int = 0, end: int | None = None) -> tuple[tuple[int, int], ...]:
    """The sentences of the paragraph `text[start:end]`, as ranges of `text`, in order.

    White space between and around them belongs to none. Every run of other characters is inside exactly
    one sentence, whole. A blank paragraph has no sentence.
    """
    paragraph = text[start:end]
    ranges: list[tuple[int, int]] = []
    opened = _next_word(paragraph, 0)
    for stop in _STOP.finditer(paragraph):
        following = _next_word(paragraph, stop.end())
        if following == len(paragraph):
            break
        if _ends_a_sentence(paragraph, opened, stop, following):
            ranges.append((opened, stop.end()))
            opened = following
    if opened < len(paragraph):
        ranges.append((opened, len(paragraph.rstrip())))
    return tuple((start + first, start + last) for first, last in ranges)


def split_words(text: str, start: int, end: int) -> tuple[tuple[int, int], ...]:
    """The words of `text[start:end]`, as ranges of `text`: its runs of characters with no white space."""
    return tuple((start + word.start(), start + word.end()) for word in _WORD.finditer(text[start:end]))


def _next_word(paragraph: str, position: int) -> int:
    word = _WORD.search(paragraph, position)
    return len(paragraph) if word is None else word.start()


def _ends_a_sentence(paragraph: str, opened: int, stop: re.Match[str], following: int) -> bool:
    """Whether the sentence opened at `opened` ends at `stop`, when the next word is at `following`."""
    first = _FIRST_CHARACTER.search(paragraph, following)
    if first is not None and first.group().islower():
        return False
    if stop["stop"] != ".":
        return True
    before = paragraph[opened : stop.start()]
    if stop["notes"] and not stop["closers"] and before[-1:].isdigit() and stop["notes"][0].isdigit():
        return False  # 2020.12 may be a note on 2020 or a decimal.
    if stop["notes"]:
        return True
    if _ITEM_NUMBER.fullmatch(before):
        return False
    found = _BEFORE_STOP.search(before)
    word = "" if found is None else found.group().lower()
    if word in _BEFORE_A_NUMBER:
        return not (first is not None and first.group().isdigit())
    return not (
        word in _ABBREVIATIONS or (len(word) == 1 and word.isalpha()) or _LETTERS_WITH_STOPS.fullmatch(word)
    )
