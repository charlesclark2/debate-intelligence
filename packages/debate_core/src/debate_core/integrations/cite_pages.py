"""Cite pages kept as files in the data directory, fetched by the article fetcher (v1-e09-t41).

:class:`FileCitePages` is the :class:`~debate_core.application.ports.cite_pages.CitePages` the CLI's `cut`
uses: one JSON file per address in `<data dir>/cite-pages/`, named by the address's SHA-256 and written in
one step, as :class:`~debate_core.integrations.crossref_doi.FileDoiCache` keeps Crossref's answers. A file
that cannot be read, or whose bytes do not match the hash it states, counts as absent.

The fetcher is the one the command fetches its article with, so a cite page is asked for under the same
robots, address, size and pacing rules. With no fetcher, as in an evaluation, only saved pages are read.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import os
import tempfile
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, ValidationError

from debate_core.application.errors import ProviderUnavailable
from debate_core.application.ports.cite_pages import CitePage, CitePageUnavailable
from debate_core.application.ports.providers import OneTryArticleFetcher
from debate_core.domain import UtcDatetime

__all__ = ["CITE_PAGES_DIRECTORY", "FileCitePages"]

CITE_PAGES_DIRECTORY: Final = "cite-pages"
"""The folder in the data directory that holds the pages."""


class _SavedPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str
    content_type: str | None
    retrieved_at: UtcDatetime
    sha256: str
    body_base64: str
    final_url: str | None = None


class FileCitePages:
    """Cite pages in one directory, created on first write."""

    def __init__(self, directory: Path, *, fetcher: OneTryArticleFetcher | None = None) -> None:
        self._directory = directory
        self._fetcher = fetcher

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self._directory)!r})"

    def saved(self, url: str) -> CitePage | None:
        try:
            stored = _SavedPage.model_validate_json(self._path(url).read_text(encoding="utf-8"))
            body = base64.b64decode(stored.body_base64, validate=True)
        except (OSError, UnicodeDecodeError, ValidationError, binascii.Error):
            return None
        page = CitePage(stored.url, stored.content_type, stored.retrieved_at, body, stored.final_url)
        return page if page.url == url and page.sha256 == stored.sha256 else None

    async def fetch(self, url: str, *, once: bool = False) -> CitePage:
        if self._fetcher is None:
            raise CitePageUnavailable("it is not saved on this machine")
        try:
            fetched = await (self._fetcher.fetch_once(url) if once else self._fetcher.fetch(url))
        except ProviderUnavailable as failure:
            raise CitePageUnavailable(str(failure)) from failure
        if fetched.error is not None:
            raise CitePageUnavailable(fetched.error.message)
        if fetched.status_code != 200 or not fetched.body:
            raise CitePageUnavailable("the site sent no page")
        return CitePage(url, fetched.content_type, fetched.fetched_at, fetched.body, fetched.final_url)

    def keep(self, page: CitePage) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        stored = _SavedPage(
            url=page.url,
            content_type=page.content_type,
            retrieved_at=page.retrieved_at,
            sha256=page.sha256,
            body_base64=base64.b64encode(page.body).decode("ascii"),
            final_url=page.final_url,
        )
        handle, temporary = tempfile.mkstemp(dir=self._directory, prefix=".", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(stored.model_dump_json())
            Path(temporary).replace(self._path(page.url))
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise

    def _path(self, url: str) -> Path:
        return self._directory / f"{hashlib.sha256(url.encode('utf-8')).hexdigest()}.json"
