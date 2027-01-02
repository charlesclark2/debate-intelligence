"""The parts of a card on its page, from top to bottom (`v1-e42-t42`)."""

from __future__ import annotations

from html.parser import HTMLParser
from typing import Final

_VOID: Final = frozenset({"br", "img", "input", "link", "meta"})


class _CardParts(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._depth = 0
        """How far inside the card's `article`, which is 1."""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _VOID or (tag != "article" and not self._depth):
            return
        if self._depth == 1:
            marks = [name.removeprefix("data-tub-") for name, _ in attrs if name.startswith("data-tub-")]
            self.parts.append(marks[0] if marks else dict(attrs).get("class") or "")
        self._depth += 1

    def handle_endtag(self, tag: str) -> None:
        if self._depth and tag not in _VOID:
            self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._depth == 2 and not self.parts[-1]:
            self.parts[-1] = " ".join(data.split()[:5])


def card_parts(page: str) -> list[str]:
    """Every part of the page's card, in order, so that none is left out: each by its `data-tub-` mark, its
    class, or the first five words of a plain heading or line."""
    reader = _CardParts()
    reader.feed(page)
    return reader.parts
