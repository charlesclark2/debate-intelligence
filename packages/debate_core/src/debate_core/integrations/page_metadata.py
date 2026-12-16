"""The page metadata reader `cut` is wired with: each page to the reader for its kind (v1-e09-t20).

:class:`PageMetadata` implements :class:`~debate_core.application.ports.page_metadata.PageMetadataReader`
by sending a web page to :class:`~debate_core.integrations.html_extractor.HtmlDateReader` and a PDF to
:class:`~debate_core.integrations.pdf_extractor.PdfMetadataReader`, by the extractors' own rule
(:func:`~debate_core.retrieval.extraction.document_kind_of`): the bytes first, so a PDF served as
`application/octet-stream` is read as one. Any other kind gives no candidate.

It imports neither htmldate nor pypdf itself: they stay inside the two extractor modules, as the import
contracts in the workspace root require.
"""

from __future__ import annotations

from datetime import datetime

from debate_core.integrations.html_extractor import HtmlDateReader
from debate_core.integrations.pdf_extractor import PdfMetadataReader
from debate_core.retrieval.citation_harvest import CitationCandidates
from debate_core.retrieval.extraction import DocumentKind, UnsupportedContentType, document_kind_of

__all__ = ["PageMetadata"]


class PageMetadata:
    """Reads a stored page with the reader for its kind; see the module docstring."""

    def __init__(self, *, html: HtmlDateReader | None = None, pdf: PdfMetadataReader | None = None) -> None:
        self._html = html or HtmlDateReader()
        self._pdf = pdf or PdfMetadataReader()

    def read(
        self, raw: bytes, *, content_type: str | None, retrieved_url: str, retrieved_at: datetime
    ) -> CitationCandidates:
        try:
            kind = document_kind_of(raw, content_type)
        except UnsupportedContentType:
            return CitationCandidates()
        reader = self._pdf if kind is DocumentKind.PDF else self._html
        return reader.read(
            raw, content_type=content_type, retrieved_url=retrieved_url, retrieved_at=retrieved_at
        )
