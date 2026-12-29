"""What stands in the place of a formula or a raised number of a document (v1-e09-t75).

:mod:`~debate_core.integrations.page_formulas` makes one for a web page, and the PDF extractor for a PDF
(v1-e09-t77). It is apart from :mod:`~debate_core.integrations.marks`, which looks for one in a card: that
reads a page's MathML with lxml, and the PDF extractor may not import lxml.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

__all__ = ["Mark", "MarkKind"]


class MarkKind(Enum):
    FORMULA = auto()
    RAISED_NUMBER = auto()
    NOTE = auto()
    """What leads to a note, "157" or "[7, 9]" (v1-e09-t21). A text may have it or not."""


@dataclass(frozen=True, slots=True)
class Mark:
    """One formula or raised number of a page, or the mark of a note."""

    kind: MarkKind
    written: str | None = field(repr=False)
    """In plain characters, a power with its "^", the fraction of "5 3/4" with a space before it.

    None if nobody can say it, or it may be a note.
    """
    tex: tuple[str, ...] = field(default=(), repr=False)
    """The page's own TeX for it. A text that holds one holds the formula, in another form."""
    characters: int = 0
    also: tuple[str, ...] = field(default=(), repr=False)
    """Other ways a text may say it."""
    on_page: str = field(default="", repr=False)
    """What a text that joins it to the words before it shows: a raised number's digits."""

    @property
    def shown(self) -> str:
        """What a person is shown of it, among the words around it."""
        return self.on_page if self.written is None else self.written

    @property
    def is_formula(self) -> bool:
        return self.kind is MarkKind.FORMULA
