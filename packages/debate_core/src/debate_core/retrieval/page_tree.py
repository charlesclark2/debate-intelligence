"""A page's HTML as a tree of elements, read with the standard library (v1-e06-t01; its own module since
v1-e09-t71).

:func:`parse_page` is forgiving, as a browser is: an end tag closes up to its own start, and a stray one is
ignored. The readers of a cite, :mod:`~debate_core.retrieval.citation_harvest` and
:mod:`~debate_core.retrieval.author_place`, work on this tree. It is parsed here and not with lxml, because
lxml stays inside the adapters (the import contracts in the workspace root).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Final

__all__ = ["BLOCKS", "HEADINGS", "NOT_TEXT", "Element", "parse_page"]

_VOID: Final = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)
NOT_TEXT: Final = frozenset({"script", "style", "noscript", "template"})
BLOCKS: Final = frozenset(
    {
        "address", "article", "aside", "blockquote", "dd", "div", "dl", "dt", "figcaption", "figure",
        "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "li", "main", "nav", "ol", "p",
        "pre", "section", "table", "td", "th", "title", "tr", "ul",
    }
)  # fmt: skip
"""Elements a browser shows apart from their neighbours: their text never runs into the next word."""

HEADINGS: Final = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})


@dataclass(eq=False)
class Element:
    tag: str
    attributes: dict[str, str]
    children: list[Element | str] = field(default_factory=list["Element | str"])

    def get(self, name: str) -> str:
        return self.attributes.get(name, "").strip()

    @property
    def tokens(self) -> frozenset[str]:
        """Its class tokens and its id, lower-cased."""
        return frozenset([*self.get("class").lower().split(), *self.get("id").lower().split()])

    def iter(self) -> Iterator[Element]:
        """This element and every element under it, in document order."""
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.iter()

    def text(self, *, leaving_out: frozenset[str] = frozenset(), spaced_blocks: bool = False) -> str:
        """Its text as a browser shows it, every whitespace run one space; with `spaced_blocks`, a block
        element's text is also kept apart from its neighbours' (`v1-e09-t20`)."""
        return " ".join("".join(self._pieces(leaving_out, spaced_blocks)).split())

    def raw_text(self) -> str:
        """Its own text, unrendered: a script's source."""
        return "".join(child for child in self.children if isinstance(child, str))

    def _pieces(self, leaving_out: frozenset[str], spaced_blocks: bool = False) -> Iterator[str]:
        for child in self.children:
            if isinstance(child, str):
                yield child
            elif child.tag not in NOT_TEXT and child.tag not in leaving_out:
                apart = spaced_blocks and child.tag in BLOCKS
                yield " " if child.tag == "br" or apart else ""
                yield from child._pieces(leaving_out, spaced_blocks)
                yield " " if apart else ""


class _TreeBuilder(HTMLParser):
    """A forgiving element tree: an end tag closes up to its own start, a stray one is ignored."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Element("#document", {})
        self._open: list[Element] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        element = Element(tag, {name: value or "" for name, value in attrs})
        self._open[-1].children.append(element)
        if tag not in _VOID:
            self._open.append(element)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._open[-1].children.append(Element(tag, {name: value or "" for name, value in attrs}))

    def handle_endtag(self, tag: str) -> None:
        for depth in range(len(self._open) - 1, 0, -1):
            if self._open[depth].tag == tag:
                del self._open[depth:]
                return

    def handle_data(self, data: str) -> None:
        self._open[-1].children.append(data)


def parse_page(markup: str) -> Element:
    """The document element of `markup`."""
    builder = _TreeBuilder()
    builder.feed(markup)
    builder.close()
    return builder.root
