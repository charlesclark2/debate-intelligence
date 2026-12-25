"""An arXiv paper's cite, read from its abstract page (v1-e09-t41).

:func:`arxiv_link` reads one URL whole, host and path, and says which paper and version it opens: `/abs/`,
`/pdf/`, `/html/` or `/format/` on arxiv.org or a host under it, and the same pages on ar5iv. A page that
only mentions a paper, or a host that only looks like arXiv's, is not one. The id itself is read by
:func:`~debate_core.retrieval.identifiers.detect_identifiers`. The paper's abstract page is
:attr:`ArxivLink.abstract_url`.

arXiv's HTML and PDF copies of a paper carry no citation metadata: no author, title or date a rule can
trust. The paper's abstract page states all three, and :func:`read_arxiv_abstract` reads them:

* the authors, from the `citation_author` tags, turned from "Quell, Mara" to the "Mara Quell" the page
  shows its reader;
* the title, from `citation_title`;
* the date the paper was first submitted, from the `[v1]` line of its submission history. The page's date
  tags are not read: once a paper is revised or printed in a journal they give another day;
* the publication, `arXiv:<id>`, with the version when the link named one. A journal the page names is not
  read, and neither is its DOI: the card quotes the copy on arXiv (the PM's rulings P1 and P2).

The page is believed only when its own `citation_arxiv_id` is the paper asked for. The fields are then
page metadata like any other, so a cite made from pages the platform retrieved may verify them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final
from urllib.parse import unquote, urlsplit

from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested, page_meta, page_text
from debate_core.retrieval.identifiers import detect_identifiers

__all__ = ["ArxivLink", "arxiv_link", "read_arxiv_abstract"]


@dataclass(frozen=True, slots=True)
class ArxivLink:
    """The arXiv paper a URL opens, and the version when the URL names one."""

    arxiv_id: str
    version: int | None = None
    is_abstract_page: bool = False
    """Whether the URL opens the abstract page itself; ar5iv's `/abs/` opens a copy of the paper."""

    @property
    def versioned_id(self) -> str:
        return self.arxiv_id if self.version is None else f"{self.arxiv_id}v{self.version}"

    @property
    def abstract_url(self) -> str:
        return f"https://arxiv.org/abs/{self.versioned_id}"


_AR5IV: Final = "ar5iv"
_PAPER_PATH: Final = re.compile(
    r"/(?P<page>abs|pdf|html|format)/(?P<id>\d{4}\.\d{4,5}|[a-z]+(?:-[a-z]+)?(?:\.[a-z]{2})?/\d{7})"
    r"(?:v(?P<version>[1-9]\d*))?(?:\.pdf)?/?",
    re.IGNORECASE | re.ASCII,
)


def arxiv_link(url: str) -> ArxivLink | None:
    """The paper `url` opens on arXiv or ar5iv; None for any other page."""
    parts = urlsplit(url)
    host = (parts.hostname or "").rstrip(".")
    if parts.scheme not in ("http", "https") or not (
        host in ("arxiv.org", "ar5iv.org") or host.endswith((".arxiv.org", ".ar5iv.org"))
    ):
        return None
    match = _PAPER_PATH.fullmatch(unquote(parts.path))
    found = detect_identifiers(f"arXiv:{match['id']}").arxiv_ids if match is not None else ()
    if match is None or not found:
        return None
    return ArxivLink(
        found[0],
        int(match["version"]) if match["version"] else None,
        is_abstract_page=match["page"].lower() == "abs" and _AR5IV not in host,
    )


_META_TAG: Final = CitationFieldSource.META_TAG
_MONTHS: Final = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_FIRST_VERSION: Final = re.compile(
    r"\[v1\]\s+(?:[A-Z][a-z]{2},\s+)?(?P<day>\d{1,2})\s+(?P<month>[A-Z][a-z]{2})\s+(?P<year>\d{4})\b"
)


def read_arxiv_abstract(
    raw: bytes, *, content_type: str | None, paper: ArxivLink
) -> CitationCandidates | None:
    """What the abstract page in `raw` states for `paper`'s cite; None when it is not that paper's abstract
    page, or names no author or no title."""
    meta = page_meta(raw, content_type=content_type)
    if [stated.strip().lower() for stated in meta.get("citation_arxiv_id", [])] != [paper.arxiv_id]:
        return None
    stated_authors = [name.strip() for name in meta.get("citation_author", []) if name.strip()]
    title = " ".join(next(iter(meta.get("citation_title", [])), "").split())
    if not stated_authors or not title:
        return None
    page = paper.abstract_url
    return CitationCandidates(
        authors=(
            Harvested(
                tuple(natural_order(name) for name in stated_authors),
                _META_TAG,
                f"{page}: {'; '.join(stated_authors)}",
            ),
        ),
        title=(Harvested(title, _META_TAG, f"{page}: {title}"),),
        publication=(Harvested(f"arXiv:{paper.versioned_id}", _META_TAG, f"{page}: {paper.arxiv_id}"),),
        published_at=_first_submitted(raw, content_type, page),
    )


def _first_submitted(raw: bytes, content_type: str | None, page: str) -> tuple[Harvested[datetime], ...]:
    text = page_text(raw, content_type=content_type)
    stated = _FIRST_VERSION.search(text.visible) if text is not None else None
    if stated is None or stated["month"].lower() not in _MONTHS:
        return ()
    try:
        day = datetime(
            int(stated["year"]), _MONTHS.index(stated["month"].lower()) + 1, int(stated["day"]), tzinfo=UTC
        )
    except ValueError:
        return ()
    return (Harvested(day, CitationFieldSource.BYLINE, f"{page}: {stated[0]}"),)
