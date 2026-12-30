"""How wide a PDF's shown text is, by its font's own table of widths (v1-e09-t93).

pypdf works this out for itself and does not say it. It is needed to know where a word ends on the page.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import batched
from typing import Any, ClassVar, Final, cast

__all__ = ["LetterWidths", "ShownText", "Spacing"]

_SPACE: Final = 32
_FIXED_WIDTH: Final = 1
"""The flag of a font whose letters all have one width, as code is set in."""


@dataclass(frozen=True, slots=True)
class Spacing:
    """What a page adds after each letter, and how far it stretches them."""

    OPERATORS: ClassVar = frozenset({b"Tc", b"Tw", b"Tz"})

    letter: float = 0.0
    word: float = 0.0
    stretch: float = 1.0

    def after(self, operator: bytes, operands: Sequence[Any]) -> Spacing:
        try:
            value = float(operands[0])
        except (IndexError, TypeError, ValueError):
            return self
        if operator == b"Tc":
            return replace(self, letter=value)
        return replace(self, word=value) if operator == b"Tw" else replace(self, stretch=value / 100)


@dataclass(frozen=True, slots=True)
class ShownText:
    operands: Sequence[Any]
    spacing: Spacing
    after_a_move: bool
    """Whether the pen moved to where it starts. Otherwise it goes on where the text before it ended."""


type _Font = tuple[int, Callable[[int], float]]
"""How many bytes one letter takes, and each letter's width in thousandths of the type size."""


class LetterWidths:
    """The width of what is shown, reading each font once."""

    def __init__(self) -> None:
        self._fonts: dict[int, _Font | None] = {}

    def of(self, shown: Sequence[ShownText], font: Any, size: float) -> float | None:
        """How far `shown` moves the pen, before the page's own scale; None when the font does not say."""
        if id(font) not in self._fonts:
            try:
                self._fonts[id(font)] = _read(font)
            except (AttributeError, IndexError, KeyError, TypeError, ValueError):
                self._fonts[id(font)] = None  # a damaged table says nothing
        read = self._fonts[id(font)]
        if read is None or not shown:
            return None
        return sum(_advance(one, *read, size) for one in shown)


def _advance(shown: ShownText, letter_bytes: int, width_of: Callable[[int], float], size: float) -> float:
    spacing, width = shown.spacing, 0.0
    text = shown.operands[0]
    for part in cast(list[Any], text) if isinstance(text, list) else [text]:
        if isinstance(part, int | float):
            width -= float(part) / 1000 * size
            continue
        raw: bytes = getattr(part, "original_bytes", part)
        for letter in batched(raw, letter_bytes):
            code = int.from_bytes(bytes(letter))
            width += width_of(code) / 1000 * size + spacing.letter
            if letter_bytes == 1 and code == _SPACE:
                width += spacing.word
    return width * spacing.stretch


def _read(font: Any) -> _Font | None:
    if font["/Subtype"] == "/Type0":
        if font["/Encoding"] != "/Identity-H":
            return None
        inner = font["/DescendantFonts"][0].get_object()
        if _has_one_width(inner):
            return None
        # Only a look-up with [] follows a reference to another part of the file.
        table = dict(_listed(inner["/W"])) if "/W" in inner else {}
        usual = float(inner["/DW"]) if "/DW" in inner else 1000.0
        return 2, lambda code: table.get(code, usual)
    if font["/Subtype"] == "/Type3" or "/Widths" not in font or _has_one_width(font):
        return None
    first = int(font["/FirstChar"])
    widths = [float(width) for width in font["/Widths"]]
    missing = _described(font, "/MissingWidth")
    return 1, lambda code: widths[code - first] if 0 <= code - first < len(widths) else missing


def _has_one_width(font: Any) -> bool:
    return bool(int(_described(font, "/Flags")) & _FIXED_WIDTH)


def _described(font: Any, key: str) -> float:
    if "/FontDescriptor" not in font or key not in font["/FontDescriptor"]:
        return 0.0
    return float(font["/FontDescriptor"][key])


def _listed(table: Sequence[Any]) -> Iterator[tuple[int, float]]:
    """A `/W` array's letters: "first [width width ...]" or "first last width", over and over."""
    at = 0
    while at < len(table):
        first, second = int(table[at]), table[at + 1].get_object()
        if isinstance(second, list):
            widths = cast(list[Any], second)
            yield from ((first + number, float(width)) for number, width in enumerate(widths))
            at += 2
        else:
            yield from ((code, float(table[at + 2])) for code in range(first, int(second) + 1))
            at += 3
