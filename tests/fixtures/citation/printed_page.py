"""An invented article page, and the cite the platform makes of it with no model (v1-e09-t72)."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Final

from tests.fixtures.citation.citation_world import CitationWorld

from debate_core.application.citation_service import CitationService
from debate_core.application.ports.page_metadata import PageMetadataReader
from debate_core.domain import Article, Citation
from debate_core.domain.model_contracts import JsonValue

URL: Final = "https://www.harbornews.example/work/silt"
TITLE: Final = "Silt Rises in the Harbor"
SITE: Final = "Harbor News"
TEXT: Final = "The harbor took on silt through the winter and the dredgers came late, said the port. " * 5


def link(text: str, address: str) -> str:
    return f'<a href="{address}">{text}</a>'


def box(*lines: str) -> str:
    return f"<div>{''.join(f'<p>{line}</p>' for line in lines)}</div>"


def typed(**fields: JsonValue) -> str:
    """The page's article as typed data."""
    return f'<script type="application/ld+json">{json.dumps({"@type": "Article", **fields})}</script>'


def tag(name: str, content: str) -> str:
    return f'<meta name="{name}" content="{content}">'


def page(
    under: str = "", *, over: str = "", after: str = "", head: str = "", title: str = TITLE,
    text: str = TEXT, site: str = SITE, title_element: str | None = None, footer: str = "",
) -> bytes:  # fmt: skip
    """A page with `over` above its title, `under` between its title and its text, and `after` its text."""
    named = f'<meta property="og:site_name" content="{site}">' if site else ""
    return (
        f"<html><head><title>{title if title_element is None else title_element}</title>"
        f'<meta property="og:title" content="{title}">{named}{head}</head><body>'
        f"<main>{over}<h1>{title}</h1>{under}<p>{text}</p><p>{TEXT}</p>{after}</main>{footer}</body></html>"
    ).encode()


def cite(raw: bytes, *, url: str = URL, reader: PageMetadataReader | None = None) -> Citation:
    """The cite of `raw`, retrieved from `url` on October 26, 2026, as the web worker makes it."""

    async def scenario() -> Citation:
        world = CitationWorld()
        service: Any = CitationService(
            articles=world.articles, snapshots=world.snapshots, edit_log=world.edit_log, page_metadata=reader
        )
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000072", canonical_url=url, title=url)
        )
        return (await service.resolve(article, await world.add_snapshot(article, raw, url))).citation

    return asyncio.run(scenario())
