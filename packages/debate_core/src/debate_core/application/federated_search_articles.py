"""Ranked candidates become stored results: each one matched to an Article, never fetched (v1-e08-t05).

The last step of the search command's rank slot (:class:`ArticleMatchingStage`, run after
:class:`~debate_core.application.federated_ranking.FederatedRankStage`). A stored
:class:`~debate_core.domain.SearchResult` names an Article, so every ranked candidate needs one:

1. the Articles it may already have are looked up: the one under its canonical URL
   (:attr:`MergedCandidate.canonical_url`, the canonical form v1-e04-t01 gives the merged URL, by
   :meth:`~debate_core.application.ports.persistence.ArticleRepository.find_by_canonical_url`), then
   every Article carrying its provider DOI, newest first
   (:meth:`~debate_core.application.ports.persistence.ArticleRepository.list_by_identifier`,
   v1-e07-t29);
2. of those, the first that holds a publisher retrieval answers it, else the first: the rule a
   `fetch` uses to find the Article a retrieval belongs to
   (:func:`~debate_core.application.article_lookup.article_holding_a_retrieval_first`). The Article
   answers as it stands: nothing about it is rewritten, because its access status and metadata may
   come from a retrieval, which knows more than a search result does;
3. with no such Article, a **discovery-only** Article is saved from the candidate's metadata, with access
   `UNKNOWN`. Nothing is fetched here: this stage has no fetcher, and an Article's access is only
   ever measured by `fetch` or `cut` (v1-e04-t05). A date known only to its year or month (a
   Crossref deposit's, v1-e07-t03) is stored at that precision (:attr:`~debate_core.domain.Article.
   date_precision`, `v1-e06-t13`), never as a day; until then it was not stored at all.

The result is :func:`~debate_core.application.federated_ranking.search_result_for` for that Article.
A candidate with no canonical form keeps its place in the ranking and stores no result; nor does a
second candidate that names an Article already holding a place, because a stored ranking holds each
Article once (:meth:`~debate_core.application.ports.persistence.SearchRepository.save_results`).

## A work found under another URL (v1-e07-t29)

One work reaches a search under more than one URL: OpenAlex and Crossref give its `doi.org` page,
a feed or a `fetch` the publisher's. Until v1-e07-t29 the stage registered a discovery-only Article
under every result's canonical URL, so a work the coach had fetched at the publisher's page listed
as a second Article with access UNKNOWN when a search found it at its DOI. Now the result is matched
to the Article that carries its DOI, the one holding a retrieval first, and nothing new is registered;
the search then shows that Article's measured access.

* **The DOI is the provider's**, the merged candidate's
  :attr:`~debate_core.domain.ArticleIdentifiers.doi` (bare and lower case, as stored). Never a DOI
  read from a page's text, and never a title. The arXiv id and PMID a retrieval also looks up by are
  not used: the task asked for the DOI alone.
* **The result is kept as it was ranked**: its rank, scores, explanation and provider attribution
  are the candidate's, and its URL is the candidate's in the search's output. Only the Article it
  names changes. As before, a second result naming an Article already holding a place stores no
  result of its own.
* **Nothing is merged.** No two stored Articles are combined, nothing a user supplied is moved or
  rewritten, and the matched Article is not written to.
* **The Article under the result's own URL is the first candidate**, so with no DOI, or with no
  Article carrying it, the stage behaves as before; an Article an earlier search registered under the
  result's URL gives way only to one holding a retrieval, as it would for a `fetch` of a URL that
  states the DOI (a `doi.org` link).

## A result past the search's `max_results` (v1-e43-t13)

This stage never sees one: it stores no result, and no Article until the walk of `find` or `search
--auto-cut` reaches it. Then :meth:`ArticleMatchingStage.article_for` does for that one result what the
stage did for the kept ones. An earlier refusal is found, so the page is not asked for again, and a new
Article has the provider's DOI and title, which its cite is resolved from.

## A canonical URL is the platform's, not an owner's

The lookups, by canonical URL and by DOI, ignore whoever saved the Article, and a discovery-only Article is
saved with the request's owner and organization (None in V1's CLI, as every fetched Article is).
That is the rule :class:`~debate_core.application.article_service.ArticleService` already follows,
so the Article a search registers is the one a later `fetch` of the same URL finds and fills in,
rather than a second record of the same public source. An Article is a shared description of a
public source (the port's `save` is last-writer-wins for that reason); what is private is the search
and the cards, which carry their owner. V2's accounts may partition this, and then the rule changes
in one place, the lookups.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from debate_core.application.article_lookup import article_holding_a_retrieval_first
from debate_core.application.federated_ranking import RankedCandidate, search_result_for
from debate_core.application.federated_search_types import SearchState
from debate_core.application.ports.persistence import ArticleRepository
from debate_core.application.ports.providers import Clock, IdGenerator
from debate_core.domain import AccessStatus, Article, SearchResult
from debate_core.domain.discovery import DatePrecision

__all__ = ["ArticleMatchingStage", "discovery_article"]


def discovery_article(
    ranked: RankedCandidate,
    *,
    canonical_url: str,
    article_id: str,
    owner_id: str | None,
    organization_id: str | None,
    clock: Clock,
) -> Article:
    """The Article a search registers for a source no Article has yet: its metadata, access UNKNOWN."""
    candidate = ranked.candidate
    now = clock.now()
    return Article(
        article_id=article_id,
        owner_id=owner_id,
        organization_id=organization_id,
        canonical_url=canonical_url,
        title=candidate.title,
        authors=candidate.authors,
        publication=candidate.publication,
        published_at=candidate.published_at,
        date_precision=candidate.date_precision or DatePrecision.DAY,
        source_type=candidate.source_type,
        access_status=AccessStatus.UNKNOWN,
        identifiers=candidate.identifiers,
        created_at=now,
        updated_at=now,
    )


class ArticleMatchingStage:
    """Matches each ranked candidate to an Article, registering a discovery-only one where none exists."""

    def __init__(self, articles: ArticleRepository, *, clock: Clock, ids: IdGenerator) -> None:
        self._articles = articles
        self._clock = clock
        self._ids = ids

    def __repr__(self) -> str:
        return "ArticleMatchingStage()"

    async def run(self, state: SearchState) -> SearchState:
        """`results`, one per ranked candidate that has an Article, in rank order, and their `articles`."""
        results: list[SearchResult] = []
        articles: list[Article] = []
        for ranked in state.ranked_candidates:
            article = await self.article_for(
                ranked, owner_id=state.request.owner_id, organization_id=state.request.organization_id
            )
            if article is None or any(placed.article_id == article.article_id for placed in articles):
                continue
            articles.append(article)
            results.append(
                search_result_for(ranked, search_id=state.search_id, article_id=article.article_id)
            )
        return state.evolve(results=tuple(results), articles=tuple(articles))

    async def article_for(
        self, ranked: RankedCandidate, *, owner_id: str | None, organization_id: str | None
    ) -> Article | None:
        """The Article `ranked` belongs to, a discovery-only one saved now when none exists; None for a
        candidate with no canonical form."""
        canonical_url = ranked.candidate.canonical_url
        if canonical_url is None:
            return None
        known = await article_holding_a_retrieval_first(
            self._articles, self._candidates(canonical_url, ranked.candidate.identifiers.doi)
        )
        if known is not None:
            return known
        article = discovery_article(
            ranked,
            canonical_url=canonical_url,
            article_id=self._ids.new_id(),
            owner_id=owner_id,
            organization_id=organization_id,
            clock=self._clock,
        )
        return await self._articles.save(article)

    async def _candidates(self, canonical_url: str, doi: str | None) -> AsyncIterator[Article]:
        """The Article under the result's canonical URL, then every Article carrying its DOI."""
        by_canonical_url = await self._articles.find_by_canonical_url(canonical_url)
        if by_canonical_url is not None:
            yield by_canonical_url
        if doi is not None:
            for carrying in await self._articles.list_by_identifier("doi", doi):
                yield carrying
