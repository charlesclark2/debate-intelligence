"""A bio's sentences, and what is left of them without whom its author thanks (v1-e09-t101).

"Mara Quell is grateful to the Tide Office at Harbor University for support" names an institution that is not
hers, and "Mara Quell is grateful to Tide College, where she is a professor" one that is. Both readers of a
bio, :mod:`~debate_core.retrieval.author_notes` and :mod:`~debate_core.retrieval.citation_harvest`, leave out
the first and keep the second.
"""

from __future__ import annotations

import re
from typing import Final

from debate_core.retrieval.person_names import CREDENTIAL, ROLE, reads_as_a_person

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
_VERB: Final = (
    r"(?!(?:is|are|was|were|has\s+been)\s+(?:\w+ly\s+)?\w+e[dn]\s+by\b)"
    r"(?:is|are|was|were|has|holds?|held|serve[sd]?|work(?:s|ed)?|teach(?:es)?|taught|directs?|directed|"
    r"leads?|led|edits?|edited)\b"
)
"""What somebody is or does, and not what is done for them: "is a fellow", never "is helped by"."""
_AFTER_THE_THANKS: Final = re.compile(rf",?\s+(?:and|but)\s+(?:(?:she|he|they)\s+)?(?={_VERB})")
_ASIDE: Final = re.compile(r"(?:\s*[,(–—]\s*|\s+)(?:who|whose)\b[^,()–—]*$")
"""The start of a clause set inside the sentence: ", whose research", before "is funded by ..."."""
_AFTER_THE_ASIDE: Final = re.compile(rf"\s*[,)–—]\s+(?={_VERB})")
_ANOTHER_CLAUSE: Final = re.compile(r"\b(?:who|whose|whom|which|where|that)\b")
_OWN: Final = r"(?:the|its|her|his|their)\b"
_POST_THERE: Final = re.compile(
    rf",\s+where\s+(?:she|he|they)\s+(?:(?:\w+ly|also|now)\s+)?{_VERB}"
    rf"(?:(?!\s+and\s+(?:to\b|{_OWN}|(?:[A-Z][\w’'-]*\s+){{1,4}}?(?!(?i:{ROLE})\b)(?i:{CREDENTIAL.pattern})))"
    r"[^,;:])*"
)
"""The author's own post at the place just named, up to the next thing they thank: ", where she is a
professor of law"."""
_LISTED: Final = re.compile(r",\s+(?:and\s+)?|\s+and\s+")
_PLACED: Final = re.compile(
    rf"(?:{_LISTED.pattern}|\s+(?:of|at|from|in|for|with|by)\s+)(?:to\s+)?(?:the\s+)?"
)
_ANOTHER_ONE: Final = re.compile(rf"to\s|{_OWN}")
_A_ROLE: Final = re.compile(rf"\b{ROLE}\b", re.IGNORECASE)
_A_POST: Final = re.compile(rf"\b(?:{ROLE}|teach(?:es)?|taught|work(?:s|ed)?)\b", re.IGNORECASE)
_LEFT_OVER: Final = re.compile(r"(?:[\s,;:—–-]|\b(?:and|but)(?=\W*$))+$")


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
    return " ".join(filter(None, map(_own_words, sentences(text))))


def _own_words(sentence: str) -> str:
    """What `sentence` says of its subject besides thanks."""
    if (thanks := _THANKS.search(sentence)) is None:
        return sentence
    before = sentence[: thanks.start()]
    aside = _ASIDE.search(before)
    names_a_place = aside is not None and CREDENTIAL.search(aside[0]) is not None
    if aside is not None and not names_a_place:
        before = before[: aside.start()]
    before = _LEFT_OVER.sub("", before)
    if aside is not None and (rest := _after(_AFTER_THE_ASIDE, sentence, thanks.end())):
        return _own_words(f"{before}{',' if names_a_place else ''} {rest}")
    post = _post_there(sentence, thanks)
    start = thanks.end() if post is None else post[1]
    rest = _after(_AFTER_THE_THANKS, sentence, start)
    if post is None and rest is None:
        return before if CREDENTIAL.search(before) is not None else ""
    return " ".join(filter(None, (post[0] if post else "", _own_words(f"{before} {rest}") if rest else "")))


def _after(end: re.Pattern[str], sentence: str, start: int) -> str | None:
    """The rest of `sentence` after the first `end` past `start`. None when another clause opens before it:
    what follows may be about somebody else."""
    found = end.search(sentence, start)
    if found is None or _ANOTHER_CLAUSE.search(sentence, start, found.start()) is not None:
        return None
    return sentence[found.end() :]


def _post_there(sentence: str, thanks: re.Match[str]) -> tuple[str, int] | None:
    """`sentence` up to the post its subject holds at the last place it thanks, without the others, and where
    that post ends: "is grateful to Tide College, where she is a professor". None when it gives no post, when
    a person is thanked too, who may be the "she", or when the place cannot be told from the others."""
    post = _POST_THERE.search(sentence, thanks.end())
    if post is None or _A_POST.search(post[0]) is None or _THANKS.search(post[0]) is not None:
        return None
    thanked = sentence[thanks.end() : post.start()]
    if _ANOTHER_CLAUSE.search(thanked) or _A_ROLE.search(thanked):
        return None
    if any(map(reads_as_a_person, _PLACED.split(re.sub(r"^\s*(?:to\s+)?(?:the\s+)?", "", thanked))[:-1])):
        return None
    place = thanked
    if listed := list(_LISTED.finditer(thanked)):
        others, place = thanked[: listed[-1].start()], thanked[listed[-1].end() :]
        both = CREDENTIAL.search(others) is not None and CREDENTIAL.search(place) is not None
        if not both and _ANOTHER_ONE.match(place) is None:
            return None
        to = "to " if thanked.lstrip().startswith("to ") else ""
        place = f" {to}{place.removeprefix('to ')}"
    said = f"{sentence[: thanks.end()]}{place}{post[0]}"
    return (said if post.end() == len(sentence) else f"{said}."), post.end()
