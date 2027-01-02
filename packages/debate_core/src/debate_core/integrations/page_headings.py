"""A heading that a page sets as the first line of a paragraph, in bold and with a line break (v1-e09-t21).

An extractor reads a line break as a space, so "<strong>What the data say</strong><br>The committee met."
comes out as one run-on line. A line is a heading here only when all of it is bold, it is no sentence, and
the line after it is one that is not bold (the PM's ruling of 2026-12-28). Any other is left as it is.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from itertools import pairwise
from typing import Final

from debate_core.integrations.page_markup import BLOCKS, NOT_SHOWN, HtmlElement, tag_of

__all__ = ["heading_ends", "with_heading_ends"]

_HOLDS_PARAGRAPHS: Final = frozenset({"p", "div", "section", "article", "main", "blockquote"})
_BOLD_STYLE: Final = re.compile(r"font-weight:\s*(?:bold|[6-9]00)", re.IGNORECASE)
_LONGEST_HEADING: Final = 15
"""Words. A longer bold line with no full stop may still be a sentence."""
_SHORTEST_SENTENCE: Final = 5
_ENDS_LIKE_A_SENTENCE: Final = re.compile(r"[.!?;:,\u2026][\"'\u201d\u2019)\]]*\Z")
_ENDS_A_SENTENCE: Final = re.compile(r"[.!?\u2026][\"'\u201d\u2019)\]]*[\s\d,\[\]\u2801-\u28ff]*\Z")
"""With the marks of its notes after it or not, and with what stands for one that came out
(:mod:`~debate_core.integrations.page_places`)."""


@dataclass(slots=True)
class _Line:
    pieces: list[tuple[str, bool]] = field(default_factory=list[tuple[str, bool]])
    """Its text, and whether each piece is bold."""
    ended_by: HtmlElement | None = None
    """The line break after it."""

    @property
    def text(self) -> str:
        return " ".join("".join(text for text, _ in self.pieces).split())

    @property
    def is_bold(self) -> bool:
        return all(bold for text, bold in self.pieces if text.strip())


def heading_ends(tree: HtmlElement) -> list[HtmlElement]:
    """The line breaks that stand between a heading and the text beside it, in the page's order."""
    ends: list[HtmlElement] = []
    with_breaks = {parent for br in tree.iter("br") if (parent := _block_around(br)) is not None}
    for block in tree.iter():
        if block in with_breaks and tag_of(block) in _HOLDS_PARAGRAPHS:
            ends += _ends_in(block)
    return ends


def with_heading_ends(tree: HtmlElement, sign: str) -> HtmlElement:
    """A copy of `tree` with `sign` after each of :func:`heading_ends`'s line breaks."""
    page = copy.deepcopy(tree)
    for br in heading_ends(page):
        br.tail = sign + (br.tail or "")
    return page


def _block_around(br: HtmlElement) -> HtmlElement | None:
    return next((above for above in br.iterancestors() if tag_of(above) in BLOCKS), None)


def _ends_in(block: HtmlElement) -> Iterator[HtmlElement]:
    for run in _runs_of_lines(block):
        shown = [line for line in run if line.text]
        for at, (line, following) in enumerate(pairwise(shown)):
            before = shown[at - 1] if at else None
            if _is_a_heading(line, following) and (before is None or _ENDS_A_SENTENCE.search(before.text)):
                if before is not None and before.ended_by is not None:
                    yield before.ended_by
                assert line.ended_by is not None, "a line comes after it"
                yield line.ended_by


def _is_a_heading(line: _Line, following: _Line) -> bool:
    words = following.text.split()
    return (
        line.is_bold
        and len(line.text.split()) <= _LONGEST_HEADING
        and any(map(str.isalpha, line.text))
        and _ENDS_LIKE_A_SENTENCE.search(line.text) is None
        and not following.is_bold
        and len(words) >= _SHORTEST_SENTENCE
        and not words[0][:1].islower()
        and _ENDS_A_SENTENCE.search(following.text) is not None
    )


def _runs_of_lines(block: HtmlElement) -> list[list[_Line]]:
    """The lines of a block's own text, in runs that no other block divides."""
    runs = [[_Line()]]

    def add(text: str | None, *, bold: bool) -> None:
        if text:
            runs[-1][-1].pieces.append((text, bold))

    def walk(element: HtmlElement, *, bold: bool) -> None:
        tag = tag_of(element)
        if tag is None or tag in NOT_SHOWN:
            return
        if tag == "br":
            runs[-1][-1].ended_by = element
            runs[-1].append(_Line())
            return
        if tag in BLOCKS and element is not block:
            runs.append([_Line()])
            return
        bold = bold or tag in {"strong", "b"} or _BOLD_STYLE.search(element.get("style") or "") is not None
        add(element.text, bold=bold)
        for child in element:
            walk(child, bold=bold)
            add(child.tail, bold=bold)

    walk(block, bold=False)
    return runs
