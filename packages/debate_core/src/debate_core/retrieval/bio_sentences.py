"""A bio's sentences, and what is left of them without whom its author thanks (v1-e09-t101).

"Mara Quell is grateful to the Tide Office at Harbor University for support" names an institution that is not
hers. Both readers of a bio, :mod:`~debate_core.retrieval.author_notes` and
:mod:`~debate_core.retrieval.citation_harvest`, leave such words out here.
"""

from __future__ import annotations

import re
from typing import Final

from debate_core.retrieval.person_names import CREDENTIAL

__all__ = ["sentences", "without_thanks"]

_NO_SENTENCE_END: Final = re.compile(
    r"(?:\b(?:[A-Z]\.)+|\b(?:Dr|Mr|Mrs|Ms|Prof|Hon|St|Jr|Sr|Inc|Gov|Sen|Rep|Gen|Lt|Col|Maj|Capt|No|vs|Ph\.D)\.)$"
)
_SENTENCE_END: Final = re.compile(r"[.!?][”\"')\]]*\s+(?=[“\"(]?[A-Z])")
_THANKS: Final = re.compile(
    r"\b(?:(?:is|are|was|were|am)\s+(?:(?:\w+ly|also|very|most)\s+){0,3}(?:grateful|thankful|indebted)\b|"
    r"(?:(?:would\s+like|wish(?:es)?)\s+to\s+)?(?:(?:\w+ly|also)\s+){0,3}(?:thanks?|thanked|acknowledges?)\b|"
    r"(?:is|are|was|were|been)\s+(?:(?:\w+ly|also)\s+){0,3}(?:supported|funded)\s+by\b)"
)
"""Where a sentence turns to whom its author thanks, or who paid for the work."""
_AFTER_THE_THANKS: Final = re.compile(
    r",?\s+(?:and|but)\s+(?:(?:she|he|they)\s+)?(?=(?:is|are|serves?|works?|teach(?:es)?|directs?|leads?)\b)"
)


def sentences(text: str) -> list[str]:
    """`text` cut at each sentence end; an initial or a title's dot ("Dr.") ends none."""
    parts: list[str] = []
    start = 0
    for end in _SENTENCE_END.finditer(text):
        stop = end.start() + 1
        if _NO_SENTENCE_END.search(text, max(start, stop - 40), stop) is None:
            parts.append(text[start : end.end()].strip())
            start = end.end()
    parts.append(text[start:].strip())
    return [part for part in parts if part] or [""]


def without_thanks(text: str) -> str:
    """`text` without what its author thanks somebody for: an institution named only there is not theirs. The
    rest of the sentence stays when it says what they are."""
    if _THANKS.search(text) is None:
        return text
    kept: list[str] = []
    for sentence in sentences(text):
        if (thanks := _THANKS.search(sentence)) is None:
            kept.append(sentence)
            continue
        before = sentence[: thanks.start()].rstrip(" ,;:—–-")
        after = _AFTER_THE_THANKS.search(sentence, thanks.end())
        if after is not None:
            kept.append(f"{before} {sentence[after.end() :]}")
        elif CREDENTIAL.search(before) is not None:
            kept.append(before)
    return " ".join(kept)
