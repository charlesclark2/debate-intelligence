"""Comparing a card's passage with the page it came from (v1-e09-t44).

The verifier holds a card to its snapshot, and cannot see text the extractor never put there. A
:class:`PassageChecker` reads the page's stored bytes itself and says what stands between the passage's
first and last words that the snapshot lacks. The adapter is in `debate_core.integrations.page_blocks`,
beside the HTML parser it needs. It fetches nothing and asks no model.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from debate_core.retrieval.passage_check import PassageCheck

__all__ = ["PassageChecker"]


@runtime_checkable
class PassageChecker(Protocol):
    """Says what a page has inside a passage that the snapshot's text does not."""

    def check(self, raw: bytes, *, content_type: str | None, text: str, start: int, end: int) -> PassageCheck:
        """What `raw` shows between the words of `text[start:end]` that `text` lacks.

        `text` is the snapshot's normalized text. Never raises for a page it cannot read or line up with
        the text: that is a :class:`PassageCheck` with its `uncheckable` reason.
        """
        ...
