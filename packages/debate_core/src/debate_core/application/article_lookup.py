"""Which stored Article a work belongs to, among the candidates a lookup found (v1-e04-t08, v1-e07-t29).

One work can reach the platform under several URLs, and so be stored as several Articles: a search
registered it under two links, or found it at its `doi.org` URL after a `fetch` read the publisher's
page. Two callers ask which of them the work belongs to:

* :class:`~debate_core.application.article_service.ArticleService`, for the Article a retrieval is
  stored on (candidates by canonical URL, by the identifiers the URLs state, by fetched URL);
* :class:`~debate_core.application.federated_search_articles.ArticleMatchingStage`, for the Article a
  search result names (candidates by canonical URL, then by the provider's DOI).

They answer by one rule, :func:`article_holding_a_retrieval_first`: the first candidate that holds a
publisher retrieval (any PUBLISHER_RETRIEVED snapshot) is the one; when none does, the first
candidate is; when there is no candidate, None. Each caller decides which candidates to offer, in
which order; this module only chooses among them. It never writes, so no two stored Articles are
ever combined by it: the losers stay exactly as they were stored.
"""

from __future__ import annotations

from collections.abc import AsyncIterable

from debate_core.application.ports.persistence import ArticleRepository
from debate_core.domain import Article, ProvenanceMode

__all__ = ["article_holding_a_retrieval_first", "holds_publisher_retrieval"]


async def holds_publisher_retrieval(articles: ArticleRepository, article_id: str) -> bool:
    """Whether the Article has any snapshot a publisher retrieval made (never a user-supplied copy)."""
    snapshots = await articles.list_snapshots(article_id)
    return any(snapshot.provenance_mode is ProvenanceMode.PUBLISHER_RETRIEVED for snapshot in snapshots)


async def article_holding_a_retrieval_first(
    articles: ArticleRepository, candidates: AsyncIterable[Article]
) -> Article | None:
    """The first candidate holding a publisher retrieval, else the first candidate, else None.

    Candidates are read lazily and stop at the first that holds a retrieval, so a caller that offers
    its likeliest candidate first pays one snapshot listing for it. A candidate offered twice (an
    Article under the canonical URL that also carries the DOI) is asked about once.
    """
    first: Article | None = None
    seen: set[str] = set()
    async for candidate in candidates:
        if candidate.article_id in seen:
            continue
        seen.add(candidate.article_id)
        if await holds_publisher_retrieval(articles, candidate.article_id):
            return candidate
        if first is None:
            first = candidate
    return first
