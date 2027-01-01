"""A line that starts with "by" and is no byline, because it goes on with the sentence above it (v1-e09-t105).

"Low water is a term coined in 1955 / by Dana Pike, a hydrologist, who measured it" breaks a sentence, and its
second line opens as a byline does. Dana Pike is somebody the article mentions, so neither the post after the
name (:mod:`~debate_core.retrieval.author_notes`, `v1-e09-t101`) nor the name
(:mod:`~debate_core.retrieval.report_cover`) is the author's. Both readers ask :func:`goes_on_with_by`.
"""

from __future__ import annotations

import re
from typing import Final

from debate_core.retrieval.bio_sentences import sentences

__all__ = ["SAYS", "VERB", "goes_on_with_by"]

VERB: Final = (
    r"(?:is|was|are|were|serves|served|works|worked|writes|wrote|covers|covered|teaches|taught|leads|led|"
    r"directs|directed|holds|held|reports|reported|graduated|maintains|joined|studies|studied|researches|"
    r"specializes|founded|co-founded|edits|edited|has|earned|received|currently|previously)\b"
)
SAYS: Final = re.compile(rf"\b(?:said\b|says\b|{VERB})")
"""A verb that makes a line a sentence, about whoever it names, and not a role set under a name."""
_CARRIES_ON: Final = re.compile(r"by\s")
_ENDS_A_SENTENCE: Final = re.compile(r"[.!?:;][”\"')\]]*\s*$")
_WHO_DID: Final = re.compile(r",\s+who\s+\w+ed\b")
_READ: Final = 1400


def goes_on_with_by(above: str | None, line: str, *, in_running_text: bool = False) -> bool:
    """Whether `line` carries on the sentence of `above`, with "by" and somebody it mentions.

    The line above has a verb and no end, and the line runs on past what the person is, as no byline does:
    ", who defined it as ...". `in_running_text` says that the caller sees the line stand in a paragraph, and
    that shows as much. `above` is None for a page's first line.
    """
    if _CARRIES_ON.match(line) is None:
        return False
    if above is not None and (_ENDS_A_SENTENCE.search(above) or SAYS.search(above) is None):
        return False
    return in_running_text or _WHO_DID.search(sentences(line[:_READ])[0]) is not None
