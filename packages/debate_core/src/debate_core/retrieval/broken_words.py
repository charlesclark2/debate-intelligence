"""Whether a hyphen at a line's end, that the text itself says nothing about, only broke a word (v1-e09-t95).

:mod:`~debate_core.retrieval.pdf_layout` asks this when the body text spells the word neither with the hyphen
nor without it, or both ways. The answer only ever chooses between those two readings of what is printed, and
"re-sign" and "resign" are two words, so the hyphen stays unless all of this holds (the PM's rulings of
2026-12-29, in the task's spec and session report):

1. The break is not in a web address, each half has two letters or more, and the second starts with a small
   one.
2. The document prints the word with the hyphen nowhere, with any ending.
3. The first half is not a part that often takes a hyphen: :data:`PARTS`, and :data:`COMBINING_PARTS` before a
   word.
4. One of these has the word without the hyphen, asked in this order:

   * a line that was left out of the text, such as a footnote;
   * the word list (:mod:`~debate_core.retrieval.english_words`), but never for a word that starts with a
     capital, which may be a name;
   * the document, with another ending, or alone where a compound is broken ("self-govern-|ment").

   The last two count only when the halves are not both words: "in-formation" stays.
"""

from __future__ import annotations

import re
from collections import Counter
from functools import cached_property
from itertools import pairwise
from typing import Final

from debate_core.retrieval.english_words import is_a_word
from debate_core.retrieval.extraction import JoinDecision

__all__ = ["COMBINING_PARTS", "PARTS", "DocumentWords", "breaks_an_address"]

PARTS: Final = frozenset(
    {
        "anti", "auto", "bi", "bio", "co", "counter", "cross", "cyber", "eco", "electro", "ex", "exo",
        "extra", "hyper", "inter", "intra", "macro", "mega", "meta", "micro", "mid", "mini", "mono",
        "multi", "non", "over", "para", "photo", "poly", "post", "pre", "pro", "proto", "pseudo",
        "psycho", "quasi", "re", "self", "semi", "sub", "super", "supra", "techno", "trans", "tri",
        "ultra", "un", "under", "uni",
    }
)  # fmt: skip
"""First halves that a word is written with and without a hyphen after, sometimes as two different words."""

COMBINING_PARTS: Final = frozenset(
    {
        "crypto", "de", "empirico", "endo", "geo", "giga", "neo", "neuro", "ortho", "robo", "socio", "technico",
        "tele", "thanato", "thermo",
    }
)  # fmt: skip
"""First halves that are no words by themselves, and take a hyphen before a word: "de-escalate". Before
anything else they only began a word: "de-cision". The PM named six; the others are those that a stored
article prints with a hyphen. "mis" is not one: "mis-judge" and "misjudge" are the same word."""

_SHORTEST_HALF: Final = 2
_ENDINGS: Final = (
    *("s", "es", "ed", "ing", "ings", "ly", "er", "ers", "or", "ors", "ion", "ions", "al", "ally", "ment"),
    *("ments", "ness", "ity", "ities", "ive", "ively", "able", "ably", "d", "r", "rs", "'s", "\u2019s"),
)
_SHORTEST_STEM: Final = 4
_SHORTEST_RELATED_FORM: Final = 5

_IN_AN_ADDRESS: Final = re.compile(
    r"://|www\.|@|\.(?:com|org|gov|edu|net|mil|int|html?|pdf|aspx|php)\b|[/_=%&?]", re.IGNORECASE
)
_AN_ADDRESS_THAT_GOES_ON: Final = re.compile(r"(?:://|www\.).*[/\-_=?&.]\Z", re.IGNORECASE)
_HYPHENS_OF_AN_ADDRESS: Final = 4
"""So many in one unbroken run of text are the end of an address, not a compound."""


def breaks_an_address(above: str, below: str) -> bool:
    """Whether the text around a break, `above` it and `below` it, is part of a web address."""
    *before, left = above.split(" ")
    run = left + below.split(" ", 1)[0]
    return (
        _IN_AN_ADDRESS.search(run) is not None
        or run.count("-") + run.count("\u2010") >= _HYPHENS_OF_AN_ADDRESS
        or (bool(before) and _AN_ADDRESS_THAT_GOES_ON.search(before[-1]) is not None)
    )


class DocumentWords:
    """Every spelling of a document, as :mod:`~debate_core.retrieval.pdf_layout` counts them.

    Each is in small letters, with "-" for any hyphen, and no fragment beside a line's end is among them.
    """

    def __init__(self, text: Counter[str], left_out: Counter[str]) -> None:
        self._text = text
        self._left_out = left_out

    def settle(self, left: str, right: str) -> tuple[JoinDecision, int] | None:
        """What says that `left` and `right` are one word, and how often; None when the hyphen stays.

        They are the words that end and start the two lines, with "-" for any hyphen.
        """
        before, after = left.rsplit("-", 1)[-1], right.split("-", 1)[0]
        if min(len(before), len(after)) < _SHORTEST_HALF or not after[0].islower():
            return None
        starts_with_a_capital = before[0].isupper()
        first, second = before.casefold(), after.casefold()
        if any(self._forms[f"{first}-{form}"] for form in _forms_of(second)):
            return None
        ends_as_a_word = is_a_word(second)
        if first in PARTS or (first in COMBINING_PARTS and ends_as_a_word):
            return None
        whole = first + second
        if count := self._left_out[whole]:
            return JoinDecision.JOINED_FORM_IN_NOTES, count
        if ends_as_a_word and is_a_word(first):
            return None
        if not starts_with_a_capital and is_a_word(whole):
            return JoinDecision.WORD_LIST, 0
        # A form that ends inside the first half, or with it, says nothing of the second.
        least = max(_SHORTEST_RELATED_FORM, len(first) + _SHORTEST_HALF)
        count = max(self._forms[form] for form in _forms_of(whole) if len(form) >= least or form == whole)
        return (JoinDecision.RELATED_FORM_IN_DOCUMENT, count) if count else None

    @cached_property
    def _forms(self) -> Counter[str]:
        """How often the document has a word of each form, and each two neighbors of a longer compound."""
        counts: Counter[str] = Counter()
        for word, count in (self._text + self._left_out).items():
            parts = word.split("-")
            pairs = {f"{one}-{next_one}" for one, next_one in pairwise(parts)} if len(parts) > 2 else set()
            for form in {form for one in (word, *pairs) for form in _forms_of(one)}:
                counts[form] += count
        return counts


def _forms_of(word: str) -> set[str]:
    """`word`, and what it may be without its ending: "driving" gives "driv", "drive" and "drivy"."""
    forms = {word}
    for ending in _ENDINGS:
        if word.endswith(ending) and len(word) - len(ending) >= _SHORTEST_STEM:
            stem = word.removesuffix(ending)
            forms |= {stem, f"{stem}e", f"{stem}y"}
    if word.endswith("ies"):
        forms.add(f"{word[:-3]}y")
    return forms
