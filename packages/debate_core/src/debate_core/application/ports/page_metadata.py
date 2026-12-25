"""Cite candidates a stored page's bytes state beyond its markup (v1-e09-t20).

:func:`~debate_core.retrieval.citation_harvest.harvest_page` reads a page's metadata with the standard
library's parser, and reads nothing from a PDF. A :class:`PageMetadataReader` reads what that cannot:

* a web page's publication date, as htmldate finds it in the page's elements;
* a PDF's title and authors as its first page prints them, then its document information (`/Title`, and
  `/Author` when the first page states that surname, `v1-e09-t41`), and the dates its first page states
  and its creation date.

Its candidates are heuristics, never verified.
:class:`~debate_core.application.citation_service.CitationService` adds them after the page's own
candidates, so they are used only where the page states nothing better.

The adapters live in `debate_core.integrations` (`html_extractor`, `pdf_extractor`, `page_metadata`),
beside the libraries they need, which the import contracts keep there. No adapter fetches anything:
it reads the bytes it is given.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from debate_core.retrieval.citation_harvest import CitationCandidates

__all__ = ["PageMetadataReader"]


@runtime_checkable
class PageMetadataReader(Protocol):
    """Reads cite candidates from a stored page's raw bytes."""

    def read(
        self, raw: bytes, *, content_type: str | None, retrieved_url: str, retrieved_at: datetime
    ) -> CitationCandidates:
        """Every candidate `raw` states, each a heuristic; none when it states none or cannot be read.

        `retrieved_url` is the URL the bytes were read from, and `retrieved_at` when: no date after
        that day is a candidate. Never raises for a page it cannot read, and never fetches.
        """
        ...
