"""Shortening the explanation of a card selection or a markup answer in code (v1-e09-t62).

`card.select` and `card.markup` each answer with a short explanation, `rationale`, which nothing scores and
no card shows. The schema the model is sent allows :data:`MAX_RATIONALE_CHARACTERS` characters. An answer
whose only fault is a longer one is kept as the model gave it, and :func:`shorten_explanation` cuts the
explanation to that limit, instead of a second call that would choose the evidence afresh.

Only the explanation is ever shortened: no passage, tag, span or word of evidence passes through here.
"""

from __future__ import annotations

from typing import Final

from debate_core.evidence.selection_contract import MAX_RATIONALE_CHARACTERS
from debate_core.evidence.sentences import split_sentences, split_words

__all__ = ["LONG_EXPLANATION_REVISION", "shorten_explanation"]

LONG_EXPLANATION_REVISION: Final = "1"
"""The revision of the rule for an explanation over the limit: when the answer is kept, and how its
explanation is shortened. A card span report names it (`run.long_explanations`). Raise it with any change to
either."""


def shorten_explanation(explanation: str, limit: int = MAX_RATIONALE_CHARACTERS) -> str | None:
    """`explanation` up to its last whole sentence inside `limit` characters, or its last whole word where
    there is no such sentence. None when not even one word fits: there is then nothing to keep."""
    for pieces in (split_sentences(explanation), split_words(explanation, 0, len(explanation))):
        ends = [end for _, end in pieces if end <= limit]
        if ends:
            return explanation[pieces[0][0] : ends[-1]]
    return None
