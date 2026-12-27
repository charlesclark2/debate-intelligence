"""How many words a person reads in a card's body, and past how many a card is long (`v1-e42-t15`).

One count and one limit, for the command line's note beside a card (`v1-e09-t57`) and for the warning on a
student's card page. They say a card is long and nothing more: no card is shortened or refused for it.
"""

from __future__ import annotations

import re
from typing import Final

__all__ = ["LONG_CARD_WORDS", "words_read"]

LONG_CARD_WORDS: Final = 750
"""A card with more words than this is said to be long: the upper end of what `card.select` is told is
usual (v1-e09-t57, the PM's amendment of 2026-12-25)."""

_BETWEEN_WORDS: Final = re.compile(r"\s+|\u2014|--+")
"""What stands between two words a reader reads: a space, a line's end, an em dash, or one typed as "--"."""


def words_read(body: str) -> int:
    """How many words of a card's body a person reads, underlined or not.

    A dash or an ellipsis standing alone is no word, "policy\u2014which" is two, and "well-known" is one.
    """
    return sum(1 for word in _BETWEEN_WORDS.split(body) if any(sign.isalnum() for sign in word))
