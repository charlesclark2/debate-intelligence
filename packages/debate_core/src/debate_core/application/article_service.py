"""ArticleService: from a URL to a stored, hashed snapshot, or to the reason there is none (v1-e04-t05).

The service composes what E04's earlier tasks built, through ports and pure procedures only. It
imports no HTTP client, no extraction library and no filesystem code: the fetcher, the extractor and
storage arrive in its constructor (architecture proposal §6), and the composition root chooses them
(v1-e04-t06).

## retrieve(url)

1. **Canonicalize** the URL (:func:`~debate_core.retrieval.canonicalize_url`, v1-e04-t01). The
   canonical form is the article's identity key, never a fetch target.
2. **Find the article** the URL belongs to, before anything is fetched (v1-e04-t08; see *Finding
   the article* below): under that key, by an identifier the URL states, DOI first, or by a
   publisher snapshot that was fetched from the URL.
3. **Re-fetch policy.** When that article's last retrieval was readable, less than
   `articles.refetch_after_hours` ago, and it has a publisher snapshot, it is answered from that
   snapshot with no fetch at all. `refresh=True` (the CLI's `--refresh`) skips this step. A snapshot
   made under older extraction rules is first extracted again from its own stored bytes (v1-e09-t44):
   text those rules left out arrives as a new snapshot, still with no fetch, and the old one stays
   for the cards cut from it. When that cannot be done the stored snapshot is the answer, and the
   outcome's reason says why. One refusal is the answer itself (v1-e09-t70): a page those rules find to
   show its article as a PDF has none of it, so step 7 ends there, with no fetch.
4. **Fetch** the URL as given, or the destination a link wrapper literally carries
   (:func:`~debate_core.retrieval.fetch_target_url`), through the
   :class:`~debate_core.application.ports.providers.ArticleFetcher` port (v1-e04-t02). Never a host
   the canonicalizer guessed, such as an AMP page's `www.` host (PM amendment 2026-10-19).
5. **Extract**, for a 2xx response, through the
   :class:`~debate_core.application.ports.providers.ContentExtractor` port (v1-e04-t04). A refusal
   is caught as the :class:`~debate_core.retrieval.extraction.ExtractionError` it is. A response with
   an empty body is given to no extractor (`v1-e09-t70`).
6. **Classify** with :class:`~debate_core.retrieval.access.AccessClassifier` (v1-e04-t03), from the
   fetch result and what extraction made of it, under thresholds built from settings.
7. **Anything but ACCESSIBLE ends here**, UNSUPPORTED_TYPE included: the article found in step 2,
   or a new one under the key, records the status, and the outcome carries the status, the
   classifier's reason and its rules version. No snapshot is made, no blob is written, and no text
   is kept. A metered page is PAYWALLED even when the whole text was served.
8. **Apply the page's rel=canonical** (:func:`~debate_core.retrieval.apply_rel_canonical`) to the URL
   that answered. A same-site canonical becomes the identity key; a cross-site one, or the site's
   root page named by a deeper page, is refused and the fetched URL's canonical form stands. The
   article is then found again, under the identity key or by an identifier any of the URLs states
   (v1-e04-t08), and a new one is made under the identity key only when neither finds one.
9. **Snapshot.** When the article's newest publisher snapshot has the same normalized-text hash
   under the current normalizer, it is reused: unchanged content makes no new snapshot, whatever
   bytes around it changed. Otherwise :class:`~debate_core.application.snapshot_service.SnapshotService`
   (v1-e03-t02) hashes and stores a new one, `provenance_mode` PUBLISHER_RETRIEVED.
10. **Upsert the article**, with `access_status` ACCESSIBLE and the identifiers its URLs state. An
    article found by its DOI keeps its own canonical URL, and a new snapshot is named by it.

## Finding the article (v1-e04-t08)

One work can arrive under several URLs: a DOI resolver's and the publisher's, a short link and the
path its page names as canonical, two search results. The article for a URL is looked for in this
order, and the first candidate that **holds a publisher retrieval** (any PUBLISHER_RETRIEVED
snapshot) is the one; when none does, the first candidate is, and when there is no candidate, a new
article is made:

1. the article under the canonical URL (:meth:`ArticleRepository.find_by_canonical_url`);
2. every article carrying an identifier the URLs state, DOI first, then arXiv id and PMID, newest
   created first (:meth:`ArticleRepository.list_by_identifier`);
3. before the fetch only, the article of the newest publisher snapshot that was fetched from the URL
   as it will be fetched, or from its canonical form
   (:meth:`ArticleRepository.find_by_fetched_url`). A redirecting short link records the URL it
   landed on, not itself, so only a link that answers in place (and names its canonical) is found
   this way.

Preferring the article that holds a retrieval is what keeps one work's snapshots on one article
when a search registered the work under two URLs, as two discovery-only articles: the second link is
answered from the first link's article, and its own discovery-only article stays as the search
stored it.

**Identifiers come from URLs only**: the URL as given, the URL fetched, the URL that answered and the
identity key. Never from the page's text, its metadata hints or a refused rel=canonical, which name
the works the page cites as readily as its own.

**Nothing a user supplied is merged.** `ingest_user_text` and `user_supplied_copy` find an article
under the canonical URL alone, so text a user supplied for one URL is never stored under the
article another URL carrying the same DOI belongs to, and the fetched-URL lookup never matches a
USER_SUPPLIED snapshot. No two stored articles are ever combined: the lookups only decide which one
a new retrieval belongs to.

**Both URLs are kept.** The article's `canonical_url` is the identity key it was first stored under
(for an article found by its DOI, an earlier URL's), and a new snapshot's `canonical_url` is the
article's, so the two agree; the snapshot's `retrieved_url` is the URL that
answered, after redirects, tracking parameters and all (`v1-e04-t10`). Until then the snapshot's
`canonical_url` held the URL that answered, and a snapshot stored so keeps it: snapshots are never
rewritten, and a reused one is reused as stored. Text a user supplied is named by its key and has no
`retrieved_url`. The outcome carries the URL as given, the URL fetched and the URL that answered as
well.

**Last readable retrieval** is the article's `updated_at` while its `access_status` is ACCESSIBLE:
this service sets both on every readable retrieval, including one that reused a snapshot, so a
source re-fetched once after the age limit is not fetched again on every later call.

## ingest_user_text(source_url, text, attested=True)

The lawful path for a metered or paywalled article the coach can read, for example through a
subscription (architecture proposal §19). The caller must name the source URL and attest that they
have the right to the text; without the attestation nothing is stored. The text is snapshotted with
`provenance_mode` USER_SUPPLIED and the `access_status` the caller reports, so every card cut from it
shows where it came from. Nothing is fetched. The text passes the same bar as a fetched page: at
least `articles.access_minimum_characters` characters and at most `http.max_response_bytes` bytes of
UTF-8. Identical text supplied again for the same article reuses its snapshot.

**Stated cite fields** (`v1-e06-t12`, the PM's ruling of 2026-11-02). The caller may state the text's
title, authors, publication and date, a :class:`~debate_core.domain.Citation` of unverified fields
stored on the snapshot (`stated_citation`). A snapshot is immutable, so the fields are part of the
copy: identical text with no stated fields, or with the newest copy's own, reuses that copy and keeps
its fields; identical text with other stated fields is a new copy holding exactly those, nothing
merged from the older one, and as the newest it is the one `user_supplied_copy` answers with.

**Reported access status** (`v1-e04-t09`). The status the caller reports is part of the copy in the
same way: identical text with no report (None), or with the newest copy's own status, reuses that
copy and its status; identical text with another reported status is a new copy holding it. A first
copy with no report is UNKNOWN. Which statuses a user may report is `ArticleFetch`'s rule
(:data:`~debate_core.application.article_fetch.REPORTABLE_ACCESS_STATUSES`); this service records
what it is given.

## user_supplied_copy(url)

What `debate-research cut --from-paste` cuts from (`v1-e06-t08`): the newest USER_SUPPLIED snapshot
stored under the URL's canonical form, answered as stored, with its reported access status. Nothing is
fetched, and a publisher snapshot never stands in: with no user-supplied text stored, the answer is
:class:`NoUserSuppliedCopy`.

## Logging

Every outcome, of each method, emits one `INFO` event from this module's logger, `article
retrieval`, `user text ingested` or `user-supplied copy read`, whose `extra` fields are the
correlation id, the canonical URL, the access status, the elapsed time by the injected clock, whether
a fetch was made, the snapshot id and whether it was reused, the provenance mode, and the
classifier's reason and rules version. A reason holds status codes, counts, marker ids and the
platform's own messages (v1-e04-t03), never a word of the page. No event carries page text,
extracted text or user-supplied text.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Final

from debate_core.application.article_lookup import article_holding_a_retrieval_first
from debate_core.application.errors import DomainError, NotFound
from debate_core.application.ports.persistence import ARTICLE_IDENTIFIER_NAMES, ArticleRepository
from debate_core.application.ports.providers import ArticleFetcher, Clock, ContentExtractor, IdGenerator
from debate_core.application.settings import ArticleSettings
from debate_core.application.snapshot_service import SnapshotService
from debate_core.domain import (
    AccessStatus,
    Article,
    ArticleIdentifiers,
    Citation,
    ProvenanceMode,
    SourceSnapshot,
)
from debate_core.evidence.hashing import sha256_text
from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize
from debate_core.retrieval import (
    InvalidUrlError,
    RelCanonicalDecision,
    apply_rel_canonical,
    canonicalize_url,
    detect_identifiers,
    fetch_target_url,
)
from debate_core.retrieval.access import AccessClassifier, AccessDecision, AccessThresholds
from debate_core.retrieval.extraction import (
    DocumentKind,
    ExtractedContent,
    ExtractionError,
    UnreadableDocument,
    UnsupportedContentType,
    document_kind,
)
from debate_core.retrieval.fetch_types import FetchResult, RobotsDisallowed, RobotsRefusalReason

__all__ = [
    "USER_TEXT_CONTENT_TYPE",
    "USER_TEXT_EXTRACTOR_VERSION",
    "ArticleService",
    "InvalidSourceUrl",
    "NoUserSuppliedCopy",
    "RetrievalOutcome",
    "UserTextNotAttested",
    "UserTextRejected",
    "access_thresholds",
]

logger = logging.getLogger(__name__)

USER_TEXT_EXTRACTOR_VERSION: Final = "user-supplied-text-1"
"""Recorded as a user-supplied snapshot's `extractor_version`: no extractor ran, the text is as given."""

USER_TEXT_CONTENT_TYPE: Final = "text/plain; charset=utf-8"
"""A user-supplied snapshot's raw blob is the text as given, in UTF-8."""


class InvalidSourceUrl(DomainError):
    """The URL is not an absolute http(s) URL with a usable host, so it names no source."""

    def __init__(self, url: str, reason: str) -> None:
        self.url = url
        self.reason = reason
        super().__init__(f"not a source URL: {reason}")


class UserTextNotAttested(DomainError):
    """User-supplied text arrived without the caller attesting lawful access to it; nothing was stored."""

    def __init__(self) -> None:
        super().__init__(
            "user-supplied text is stored only when the caller attests they have the right to it"
        )


class UserTextRejected(DomainError):
    """User-supplied text failed a quality gate (blank, too short or too large); nothing was stored."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"user-supplied text was not stored: {reason}")


class NoUserSuppliedCopy(DomainError):
    """No text a user supplied is stored for the URL, so there is no copy of theirs to cut from."""

    def __init__(self, url: str, canonical_url: str) -> None:
        self.url = url
        self.canonical_url = canonical_url
        super().__init__(f"no user-supplied copy of {canonical_url} is stored")


def _made_with_older_rules(why: str) -> str:
    return f"the stored snapshot is the answer, made with older extraction rules, because {why}"


def access_thresholds(settings: ArticleSettings) -> AccessThresholds:
    """The access classifier's truncation heuristic, from settings."""
    return AccessThresholds(
        minimum_characters=settings.access_minimum_characters,
        truncation_ratio=settings.access_truncation_ratio,
    )


@dataclass(frozen=True, slots=True)
class RetrievalOutcome:
    """What one call to the service produced: the article, its snapshot or the reason there is none.

    `snapshot` is a publisher snapshot only when `access_status` is ACCESSIBLE, which construction
    checks: there is no partly readable outcome. `decision` is the classifier's, and None when
    nothing was fetched (a fresh stored snapshot answered, or the text was user-supplied).
    """

    correlation_id: str
    article: Article
    snapshot: SourceSnapshot | None
    access_status: AccessStatus
    reason: str
    """One sentence for a person: the classifier's reason, or why no fetch was needed."""
    rules_version: str | None
    """The paywall marker rules the classifier used; None when nothing was classified."""
    decision: AccessDecision | None
    fetched: bool
    """Whether the fetcher was called."""
    snapshot_reused: bool
    """Whether `snapshot` was already stored before this call."""
    requested_url: str
    """The URL as the caller gave it."""
    canonical_url: str
    """The identity key the article is stored under."""
    fetch_url: str | None
    """The URL the fetcher was asked for: the one given, or a wrapper's literal destination."""
    final_url: str | None
    """The URL that answered, after redirects."""
    rel_canonical: RelCanonicalDecision | None
    """What was made of the page's rel=canonical, for a readable page."""
    elapsed_ms: float
    pdf_address: str | None = None
    """Where the page says its PDF is, when the article is in one and the page declares an address."""
    unreadable_document: DocumentKind | None = None
    """What the document was, when one arrived and the extractor could not read it."""
    robots_refusal: RobotsRefusalReason | None = None
    """Which of three cases a ROBOTS_DISALLOWED page is. Not stored: the article keeps the status alone."""

    def __post_init__(self) -> None:
        if (
            self.snapshot is not None
            and self.snapshot.provenance_mode is ProvenanceMode.PUBLISHER_RETRIEVED
            and self.access_status is not AccessStatus.ACCESSIBLE
        ):
            raise ValueError(f"a {self.access_status.value} outcome cannot carry a publisher snapshot")


@dataclass(frozen=True, slots=True)
class _ArticleInPdf:
    """A stored page that today's rules refuse because its article is in a PDF (v1-e09-t70)."""

    decision: AccessDecision
    content: ExtractedContent


def _refused(
    correlation: str, article: Article, decision: AccessDecision, content: ExtractedContent | None, url: str
) -> RetrievalOutcome:
    """The outcome of a page that is not readable, as it is when nothing was fetched for it."""
    pdf = content.article_pdf if content is not None and decision.evidence.article_in_pdf else None
    return RetrievalOutcome(
        correlation_id=correlation,
        article=article,
        snapshot=None,
        access_status=decision.status,
        reason=decision.reason,
        rules_version=decision.rules_version,
        decision=decision,
        fetched=False,
        snapshot_reused=False,
        requested_url=url,
        canonical_url=article.canonical_url,
        fetch_url=None,
        final_url=None,
        rel_canonical=None,
        elapsed_ms=0.0,
        pdf_address=pdf.address if pdf is not None else None,
    )


def _unreadable_document(
    fetched: FetchResult, extraction: ExtractedContent | ExtractionError | None
) -> DocumentKind | None:
    if not isinstance(extraction, UnreadableDocument):
        return None
    try:
        return document_kind(fetched)
    except UnsupportedContentType:
        return None


class ArticleService:
    """Retrieves sources into snapshots, and stores text a user lawfully supplies, by the module's rules."""

    def __init__(
        self,
        *,
        articles: ArticleRepository,
        snapshots: SnapshotService,
        fetcher: ArticleFetcher,
        extractor: ContentExtractor,
        clock: Clock,
        id_generator: IdGenerator,
        settings: ArticleSettings,
        max_user_text_bytes: int,
    ) -> None:
        """`max_user_text_bytes` is `http.max_response_bytes`: no more text than a fetch would accept."""
        self._articles = articles
        self._snapshots = snapshots
        self._fetcher = fetcher
        self._extractor = extractor
        self._clock = clock
        self._id_generator = id_generator
        self._settings = settings
        self._max_user_text_bytes = max_user_text_bytes
        self._classifier = AccessClassifier(thresholds=access_thresholds(settings))

    # ----------------------------------------------------------------------------------------
    # retrieve
    # ----------------------------------------------------------------------------------------

    async def retrieve(
        self, url: str, *, refresh: bool = False, correlation_id: str | None = None
    ) -> RetrievalOutcome:
        """Retrieve `url` into an article and a snapshot, or into an explicit non-ACCESSIBLE status.

        Raises :class:`InvalidSourceUrl` for a URL with no canonical form. A refused or failed fetch
        is an outcome, not an exception.
        """
        started = self._clock.now()
        correlation = correlation_id if correlation_id is not None else self._id_generator.new_id()
        key = _canonical(url)
        target = _fetch_target(url)
        known = await self._find_article(key, _identifiers((url, target)), fetched_urls=(target, key))

        if known is not None and not refresh:
            stored_answer = await self._fresh_snapshot(known, started)
            if stored_answer is not None:
                read_again = await self._under_the_rules_of_today(known, stored_answer)
                if isinstance(read_again, _ArticleInPdf):
                    article = await self._record_status(
                        known, key, read_again.decision.status, read_again.content, urls=(url,)
                    )
                    return self._finish(
                        started, _refused(correlation, article, read_again.decision, read_again.content, url)
                    )
                fresh, how = read_again
                age_hours = (started - known.updated_at).total_seconds() / 3600
                return self._finish(
                    started,
                    RetrievalOutcome(
                        correlation_id=correlation,
                        article=known,
                        snapshot=fresh,
                        access_status=AccessStatus.ACCESSIBLE,
                        reason=(
                            f"Last read {age_hours:.1f} hours ago, within the "
                            f"{self._settings.refetch_after_hours:g}-hour re-fetch age; {how}"
                        ),
                        rules_version=None,
                        decision=None,
                        fetched=False,
                        snapshot_reused=fresh is stored_answer,
                        requested_url=url,
                        canonical_url=known.canonical_url,
                        fetch_url=None,
                        final_url=None,
                        rel_canonical=None,
                        elapsed_ms=0.0,
                    ),
                )

        fetched = await self._fetcher.fetch(target)
        extraction = self._extract(fetched)
        decision = self._classifier.classify(fetched, extraction)
        content = extraction if isinstance(extraction, ExtractedContent) else None

        if decision.status is not AccessStatus.ACCESSIBLE or content is None:
            article = await self._record_status(
                known, key, decision.status, content, urls=(url, target, fetched.final_url)
            )
            return self._finish(
                started,
                replace(
                    _refused(correlation, article, decision, content, url),
                    fetched=True,
                    fetch_url=target,
                    final_url=fetched.final_url,
                    unreadable_document=_unreadable_document(fetched, extraction),
                    robots_refusal=(
                        fetched.error.reason if isinstance(fetched.error, RobotsDisallowed) else None
                    ),
                ),
            )

        rel_canonical = _rel_canonical(fetched.final_url, content.metadata_hints.canonical_url)
        identity = rel_canonical.canonical_url if rel_canonical is not None else key
        urls = (url, target, fetched.final_url, identity)
        stored = await self._find_article(identity, _identifiers(urls))
        article_id = stored.article_id if stored is not None else self._id_generator.new_id()
        article_url = stored.canonical_url if stored is not None else identity
        snapshot, reused = await self._publisher_snapshot(article_id, article_url, fetched, content)
        article = await self._save_readable(stored, article_id, identity, content, urls=urls)
        if not reused:
            snapshot = await self._articles.save_snapshot(snapshot)
        return self._finish(
            started,
            RetrievalOutcome(
                correlation_id=correlation,
                article=article,
                snapshot=snapshot,
                access_status=AccessStatus.ACCESSIBLE,
                reason=decision.reason,
                rules_version=decision.rules_version,
                decision=decision,
                fetched=True,
                snapshot_reused=reused,
                requested_url=url,
                canonical_url=article.canonical_url,
                fetch_url=target,
                final_url=fetched.final_url,
                rel_canonical=rel_canonical,
                elapsed_ms=0.0,
            ),
        )

    async def _find_article(
        self,
        canonical_url: str,
        identifiers: ArticleIdentifiers,
        *,
        fetched_urls: tuple[str, ...] = (),
    ) -> Article | None:
        """The article a retrieval belongs to, by the module docstring's *Finding the article*.

        Candidates are asked for lazily, so an article under the canonical URL that holds a
        retrieval costs one lookup, as before v1-e04-t08. The choice among them is
        :func:`~debate_core.application.article_lookup.article_holding_a_retrieval_first`, the rule a
        search's Article matching shares (v1-e07-t29).
        """
        return await article_holding_a_retrieval_first(
            self._articles, self._candidates(canonical_url, identifiers, fetched_urls)
        )

    async def _candidates(
        self, canonical_url: str, identifiers: ArticleIdentifiers, fetched_urls: tuple[str, ...]
    ) -> AsyncIterator[Article]:
        by_canonical_url = await self._articles.find_by_canonical_url(canonical_url)
        if by_canonical_url is not None:
            yield by_canonical_url
        for name in ARTICLE_IDENTIFIER_NAMES:
            value = getattr(identifiers, name)
            if value is not None:
                for carrying in await self._articles.list_by_identifier(name, value):
                    yield carrying
        for fetched_url in dict.fromkeys(fetched_urls):
            by_fetched_url = await self._articles.find_by_fetched_url(fetched_url)
            if by_fetched_url is not None:
                yield by_fetched_url

    def _extract(self, fetched: FetchResult) -> ExtractedContent | ExtractionError | None:
        """What the extractor made of a 2xx document, or its refusal; None when it was given none."""
        if fetched.error is not None or fetched.status_code is None or not 200 <= fetched.status_code < 300:
            return None
        if not fetched.body.strip():
            return None
        try:
            return self._extractor.extract(fetched)
        except ExtractionError as refusal:
            return refusal

    async def _fresh_snapshot(self, article: Article, now: datetime) -> SourceSnapshot | None:
        """The newest publisher snapshot, when the last readable retrieval is within the re-fetch age."""
        if article.access_status is not AccessStatus.ACCESSIBLE:
            return None
        if now - article.updated_at >= self._settings.refetch_after:
            return None
        return await self._newest(article.article_id, ProvenanceMode.PUBLISHER_RETRIEVED)

    async def _under_the_rules_of_today(
        self, article: Article, stored: SourceSnapshot
    ) -> tuple[SourceSnapshot, str] | _ArticleInPdf:
        """`stored`, or a new snapshot of its bytes when they were extracted under older rules; and which.

        Or neither, when the page shows its article as a PDF: `stored` holds the site's words and no article.
        Nothing is fetched, and `stored` is never changed: cards cut from it verify against it.
        """
        if not self._extractor.is_outdated(stored.extractor_version):
            return stored, "the stored snapshot is the answer"
        try:
            loaded = await self._snapshots.load(stored)
        except NotFound:
            return stored, _made_with_older_rules("the stored bytes are missing")
        url = stored.retrieved_url or stored.canonical_url
        page = FetchResult(
            requested_url=url,
            final_url=url,
            status_code=200,
            content_type=stored.content_type,
            body=loaded.raw_bytes,
            elapsed_ms=0.0,
            fetched_at=stored.retrieved_at,
        )
        extraction = self._extract(page)
        decision = self._classifier.classify(page, extraction)
        if not isinstance(extraction, ExtractedContent) or decision.status is not AccessStatus.ACCESSIBLE:
            if isinstance(extraction, ExtractedContent) and decision.evidence.article_in_pdf:
                return _ArticleInPdf(decision, extraction)
            return stored, _made_with_older_rules("the newer rules refuse the page")
        snapshot, unchanged = await self._publisher_snapshot(
            article.article_id, article.canonical_url, page, extraction
        )
        if unchanged:
            return stored, "the stored snapshot is the answer"
        return await self._articles.save_snapshot(
            snapshot
        ), "its stored page was extracted again with newer rules"

    async def _newest(self, article_id: str, provenance: ProvenanceMode) -> SourceSnapshot | None:
        snapshots = await self._articles.list_snapshots(article_id)
        return next((snapshot for snapshot in snapshots if snapshot.provenance_mode is provenance), None)

    async def _publisher_snapshot(
        self, article_id: str, article_url: str, fetched: FetchResult, content: ExtractedContent
    ) -> tuple[SourceSnapshot, bool]:
        """The newest publisher snapshot when its text is unchanged, else a new one (not yet saved).

        A new one is named by `article_url`, the article's canonical URL (which, for an article found
        by its DOI, is not this retrieval's identity key), and records the URL that answered as its
        `retrieved_url`.
        """
        newest = await self._newest(article_id, ProvenanceMode.PUBLISHER_RETRIEVED)
        if newest is not None and _same_text(newest, content.text):
            return newest, True
        created = await self._snapshots.create(
            article_id=article_id,
            raw_bytes=fetched.body,
            extracted_text=content.text,
            canonical_url=article_url,
            retrieved_url=fetched.final_url,
            retrieved_at=fetched.fetched_at,
            extractor_version=f"{content.extractor_name}/{content.extractor_version}",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
            content_type=fetched.content_type,
            left_out=content.left_out,
        )
        return created, False

    async def _record_status(
        self,
        known: Article | None,
        key: str,
        status: AccessStatus,
        content: ExtractedContent | None,
        *,
        urls: tuple[str, ...],
    ) -> Article:
        """Record a non-ACCESSIBLE answer on the article: the latest retrieval outcome, and nothing else."""
        now = self._clock.now()
        found = _identifiers(urls)
        if known is not None:
            return await self._articles.save(
                known.evolve(
                    access_status=status,
                    identifiers=_merged(known.identifiers, found),
                    updated_at=now,
                )
            )
        title = _hinted_title(content) or key
        return await self._articles.save(
            Article(
                article_id=self._id_generator.new_id(),
                canonical_url=key,
                title=title,
                access_status=status,
                identifiers=found,
                created_at=now,
                updated_at=now,
            )
        )

    async def _save_readable(
        self,
        stored: Article | None,
        article_id: str,
        identity: str,
        content: ExtractedContent,
        *,
        urls: tuple[str, ...],
    ) -> Article:
        now = self._clock.now()
        found = _identifiers(urls)
        hinted = _hinted_title(content)
        if stored is not None:
            # A title that was only the URL, from a failed retrieval, gives way to the page's own.
            title = hinted if hinted and stored.title == stored.canonical_url else stored.title
            return await self._articles.save(
                stored.evolve(
                    title=title,
                    access_status=AccessStatus.ACCESSIBLE,
                    identifiers=_merged(stored.identifiers, found),
                    updated_at=now,
                )
            )
        return await self._articles.save(
            Article(
                article_id=article_id,
                canonical_url=identity,
                title=hinted or identity,
                access_status=AccessStatus.ACCESSIBLE,
                identifiers=found,
                created_at=now,
                updated_at=now,
            )
        )

    # ----------------------------------------------------------------------------------------
    # ingest_user_text
    # ----------------------------------------------------------------------------------------

    async def ingest_user_text(
        self,
        *,
        source_url: str,
        text: str,
        attested: bool,
        reported_access_status: AccessStatus | None = None,
        title: str | None = None,
        stated_citation: Citation | None = None,
        owner_id: str | None = None,
        correlation_id: str | None = None,
    ) -> RetrievalOutcome:
        """Snapshot text the caller lawfully has, as USER_SUPPLIED, under the article for `source_url`.

        `attested` must be True: the caller states they have the right to this text (a subscription,
        a library copy). `reported_access_status` is recorded on the snapshot as the caller reports
        it, UNKNOWN when none is (None), and on the article only when this call creates it; a status
        the platform measured is not overwritten by a report. `title` names the article only when this
        call creates it. `stated_citation` is the cite fields the caller states for the text
        (`v1-e06-t12`); see the module docstring for when a copy is reused. Raises
        :class:`UserTextNotAttested`, :class:`InvalidSourceUrl` or :class:`UserTextRejected`, and then
        stores nothing.
        """
        started = self._clock.now()
        if attested is not True:
            raise UserTextNotAttested()
        key = _canonical(source_url)
        self._check_user_text(text)
        correlation = correlation_id if correlation_id is not None else self._id_generator.new_id()

        known = await self._articles.find_by_canonical_url(key)
        newest = None if known is None else await self._newest(known.article_id, ProvenanceMode.USER_SUPPLIED)
        reused = (
            newest is not None
            and _same_text(newest, text)
            and (stated_citation is None or stated_citation == newest.stated_citation)
            and (reported_access_status is None or reported_access_status is newest.access_status)
        )
        reported = AccessStatus.UNKNOWN if reported_access_status is None else reported_access_status
        if newest is not None and reused:
            snapshot = newest
        else:
            # The blobs first, as in retrieve: text the normalizer refuses leaves no article behind.
            snapshot = await self._snapshots.create(
                article_id=known.article_id if known is not None else self._id_generator.new_id(),
                raw_bytes=text.encode("utf-8"),
                extracted_text=text,
                canonical_url=key,
                retrieved_at=started,
                extractor_version=USER_TEXT_EXTRACTOR_VERSION,
                provenance_mode=ProvenanceMode.USER_SUPPLIED,
                access_status=reported,
                content_type=USER_TEXT_CONTENT_TYPE,
                owner_id=owner_id,
                stated_citation=stated_citation,
            )
        if known is None:
            now = self._clock.now()
            known = await self._articles.save(
                Article(
                    article_id=snapshot.article_id,
                    owner_id=owner_id,
                    canonical_url=key,
                    title=(title or "").strip() or key,
                    access_status=reported,
                    identifiers=_identifiers((source_url, key)),
                    created_at=now,
                    updated_at=now,
                )
            )
        if not reused:
            snapshot = await self._articles.save_snapshot(snapshot)
        return self._finish(
            started,
            RetrievalOutcome(
                correlation_id=correlation,
                article=known,
                snapshot=snapshot,
                access_status=snapshot.access_status,
                reason="Text supplied by a user who attests the right to it; access status as reported",
                rules_version=None,
                decision=None,
                fetched=False,
                snapshot_reused=reused,
                requested_url=source_url,
                canonical_url=key,
                fetch_url=None,
                final_url=None,
                rel_canonical=None,
                elapsed_ms=0.0,
            ),
            message="user text ingested",
        )

    # ----------------------------------------------------------------------------------------
    # user_supplied_copy
    # ----------------------------------------------------------------------------------------

    async def user_supplied_copy(self, url: str, *, correlation_id: str | None = None) -> RetrievalOutcome:
        """The newest text a user supplied for `url`, as stored; nothing is fetched.

        Raises :class:`InvalidSourceUrl` for a URL with no canonical form, and
        :class:`NoUserSuppliedCopy` when no USER_SUPPLIED snapshot is stored under its key: a publisher
        snapshot never stands in for one, and the publisher is never asked.
        """
        started = self._clock.now()
        correlation = correlation_id if correlation_id is not None else self._id_generator.new_id()
        key = _canonical(url)
        known = await self._articles.find_by_canonical_url(key)
        newest = None if known is None else await self._newest(known.article_id, ProvenanceMode.USER_SUPPLIED)
        if known is None or newest is None:
            raise NoUserSuppliedCopy(url, key)
        return self._finish(
            started,
            RetrievalOutcome(
                correlation_id=correlation,
                article=known,
                snapshot=newest,
                access_status=newest.access_status,
                reason="Text a user supplied and attested the right to, as stored; nothing was fetched",
                rules_version=None,
                decision=None,
                fetched=False,
                snapshot_reused=True,
                requested_url=url,
                canonical_url=key,
                fetch_url=None,
                final_url=None,
                rel_canonical=None,
                elapsed_ms=0.0,
            ),
            message="user-supplied copy read",
        )

    def _check_user_text(self, text: str) -> None:
        minimum = self._settings.access_minimum_characters
        if not text.strip():
            raise UserTextRejected("the text is blank")
        if len(text.strip()) < minimum:
            raise UserTextRejected(f"the text is under the {minimum}-character minimum for an article")
        try:
            size = len(text.encode("utf-8"))
        except UnicodeEncodeError as error:
            raise UserTextRejected("the text is not valid Unicode (it has a lone surrogate)") from error
        if size > self._max_user_text_bytes:
            raise UserTextRejected(
                f"the text is {size} bytes, over the {self._max_user_text_bytes}-byte limit"
            )

    # ----------------------------------------------------------------------------------------
    # The log event
    # ----------------------------------------------------------------------------------------

    def _finish(
        self, started: datetime, outcome: RetrievalOutcome, *, message: str = "article retrieval"
    ) -> RetrievalOutcome:
        elapsed_ms = (self._clock.now() - started).total_seconds() * 1000
        finished = replace(outcome, elapsed_ms=elapsed_ms)
        snapshot = finished.snapshot
        logger.info(
            message,
            extra={
                "correlation_id": finished.correlation_id,
                "canonical_url": finished.canonical_url,
                "access_status": finished.access_status.value,
                "elapsed_ms": elapsed_ms,
                "fetched": finished.fetched,
                "snapshot_id": snapshot.snapshot_id if snapshot is not None else None,
                "snapshot_reused": finished.snapshot_reused,
                "provenance_mode": snapshot.provenance_mode.value if snapshot is not None else None,
                "reason": finished.reason,
                "rules_version": finished.rules_version,
            },
        )
        return finished


# --------------------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------------------


def _canonical(url: str) -> str:
    try:
        return canonicalize_url(url)
    except InvalidUrlError as error:
        raise InvalidSourceUrl(url, str(error)) from error


def _fetch_target(url: str) -> str:
    try:
        return fetch_target_url(url)
    except InvalidUrlError as error:
        raise InvalidSourceUrl(url, str(error)) from error


def _rel_canonical(final_url: str, declared: str | None) -> RelCanonicalDecision | None:
    """The rel=canonical decision for the URL that answered; None when that URL has no canonical form."""
    try:
        return apply_rel_canonical(final_url, declared)
    except InvalidUrlError:
        return None


def _same_text(snapshot: SourceSnapshot, text: str) -> bool:
    """Whether `text` normalizes, under the snapshot's own normalizer version, to the text it holds."""
    if snapshot.normalizer_version != NORMALIZER_VERSION:
        return False
    return sha256_text(normalize(text, NORMALIZER_VERSION).text) == snapshot.normalized_text_hash


def _identifiers(urls: tuple[str, ...]) -> ArticleIdentifiers:
    """The DOI, arXiv id and PMID the URLs state; never the page's text, whose references name others."""
    return detect_identifiers(" ".join(urls)).as_article_identifiers()


def _merged(known: ArticleIdentifiers, found: ArticleIdentifiers) -> ArticleIdentifiers:
    """`known`, with any identifier it lacks taken from `found`; a known identifier is never replaced."""
    additions = {name: value for name, value in found if value is not None and getattr(known, name) is None}
    return known.evolve(**additions) if additions else known


def _hinted_title(content: ExtractedContent | None) -> str | None:
    if content is None or content.metadata_hints.title is None:
        return None
    return content.metadata_hints.title.strip() or None
