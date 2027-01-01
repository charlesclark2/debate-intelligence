"""A Markdown file's top-level headings and blocks, as markdown-it's tokens (`v1-e39-t43`).

:mod:`debate_core.arguments.landscape.pages` cuts a bundle's two files into pages from these, and
:mod:`debate_core.arguments.landscape.report_arguments` finds each argument's blocks in them. Nothing here
renders anything.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from markdown_it.token import Token

__all__ = ["Section", "blocks", "plain", "plain_run", "split_sections"]


@dataclass(slots=True)
class Section:
    """A top-level heading and the blocks up to the next one."""

    level: int
    text: str
    heading: list[Token]
    body: list[Token] = field(default_factory=list[Token])

    @property
    def tokens(self) -> list[Token]:
        return [*self.heading, *self.body]


def split_sections(tokens: Sequence[Token]) -> tuple[list[Token], list[Section]]:
    """The blocks before the first top-level heading, and each top-level heading with its blocks."""
    preamble: list[Token] = []
    sections: list[Section] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.type == "heading_open" and token.level == 0:
            heading = list(tokens[index : index + 3])
            sections.append(Section(level=int(token.tag[1]), text=plain(heading[1]), heading=heading))
            index += 3
            continue
        (sections[-1].body if sections else preamble).append(token)
        index += 1
    return preamble, sections


def blocks(tokens: Sequence[Token]) -> list[list[Token]]:
    """`tokens` as its top-level blocks: each paragraph, list or table, whole."""
    found: list[list[Token]] = []
    depth = 0
    for token in tokens:
        if depth == 0:
            found.append([])
        found[-1].append(token)
        depth += token.nesting
    return found


def plain(inline: Token) -> str:
    """An inline run's words as they read: text, code and line breaks, with no markup."""
    return plain_run(inline.children or []).strip()


def plain_run(children: Sequence[Token]) -> str:
    """The words of part of an inline run, with the spaces at its ends."""
    words: list[str] = []
    for child in children:
        if child.type in ("text", "code_inline"):
            words.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            words.append(" ")
        elif child.type == "image":
            words.append(plain(child))
    return "".join(words)
