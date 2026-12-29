"""The plain letters that a PDF's joined ones stand for (v1-e09-t95).

A font may draw "fi" or "ffl" as one shape, and some PDFs store that shape as one character. A search for
"find" does not find the word then, and a card would show it oddly. The five characters here become the
letters they stand for, by this table and nothing wider: Unicode's own folding (NFKC) would change ellipses,
letters in formulas, lowered numbers and loose accents too. The two rare ones, U+FB05 and U+FB06, stay.
"""

from __future__ import annotations

from typing import Final

__all__ = ["plain_letters"]

_PLAIN: Final = str.maketrans(
    {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl"}
)


def plain_letters(text: str) -> str:
    """`text` with each joined letter written as the letters it stands for."""
    return text.translate(_PLAIN)
