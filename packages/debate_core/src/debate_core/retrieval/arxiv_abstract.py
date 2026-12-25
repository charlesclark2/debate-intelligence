"""An arXiv paper's cite, read from its abstract page (v1-e09-t41).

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
from datetime import UTC, datetime
from typing import Final

from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested, page_meta, page_text
from debate_core.retrieval.identifiers import ArxivLink

__all__ = ["read_arxiv_abstract"]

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
