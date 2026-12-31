"""ArticleService (`v1-e04-t05-article-service`): retrieval, refusals, dedupe and user-supplied text.

Tests are named so the plan's criteria select them: `-k accessible` runs the readable-page pipeline
(ac1, ac6), `-k failure` the non-ACCESSIBLE outcomes (ac2), `-k dedupe` the dedupe and re-fetch
policy (ac3), and `user_text` the USER_SUPPLIED path (ac4); `log_event` is ac5. `-k lookup` runs
v1-e04-t08's lookups by identifier and by fetched URL, each against the in-memory fake and the
SQLite adapter.

Every page is invented and written out in this file, and every expected value is written by hand
from it: the raw hash is SHA-256 of the literal body, the normalized hash SHA-256 of the paragraphs
as typed here (ASCII text the normalizer leaves alone), and each reason the sentence the access
classifier's table gives for that case (`docs/process/working-agreements.md` §6). Nothing reaches
the network: the fetcher and extractor are the in-memory fakes, the extractor wrapped below so a
test can give it a page's metadata hints or a refusal.
"""

from __future__ import annotations

import ast
import hashlib
import inspect
import logging
from collections.abc import Coroutine, Iterator, Mapping
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path
from typing import Any, cast

import pytest

from debate_core.application import article_service as article_service_module
from debate_core.application.article_service import (
    USER_TEXT_CONTENT_TYPE,
    USER_TEXT_EXTRACTOR_VERSION,
    ArticleService,
    InvalidSourceUrl,
    NoUserSuppliedCopy,
    RetrievalOutcome,
    UserTextNotAttested,
    UserTextRejected,
    access_thresholds,
)
from debate_core.application.errors import NotFound, error_code_of
from debate_core.application.ports.persistence import ArticleRepository
from debate_core.application.settings import ArticleSettings
from debate_core.application.snapshot_service import SnapshotService
from debate_core.domain import (
    AccessStatus,
    Article,
    ArticleIdentifiers,
    Citation,
    CitationField,
    CitationFieldSource,
    LeftOut,
    LeftOutKind,
    ProvenanceMode,
)
from debate_core.integrations import html_extractor, pdf_extractor
from debate_core.integrations.local import SqliteArticleRepository, SqliteDatabase
from debate_core.retrieval import RelCanonicalRule
from debate_core.retrieval.access import ARTICLE_IN_PDF_REASON, AccessThresholds
from debate_core.retrieval.extraction import (
    ArticlePdf,
    DocumentKind,
    EncryptedDocument,
    ExtractedContent,
    ExtractionError,
    ExtractionQuality,
    UnreadableDocument,
    UnverifiedMetadataHints,
)
from debate_core.retrieval.fetch_types import (
    FetchResult,
    RobotsDisallowed,
    RobotsRefusalReason,
    Timeout,
    TimeoutPhase,
)
from debate_core.testing.builders import build_source_snapshot, readable_id
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH, FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.persistence import InMemoryArticleRepository, InMemorySnapshotStore
from debate_core.testing.fakes.providers import FakeArticleFetcher, FakeContentExtractor


def run[ResultT](coroutine: Coroutine[Any, Any, ResultT]) -> ResultT:
    """Drive one coroutine to completion; see the note in `test_fakes.py`."""
    try:
        coroutine.send(None)
    except StopIteration as stopped:
        return cast("ResultT", stopped.value)
    coroutine.close()
    raise AssertionError("an in-memory fake suspended; fakes must not perform real I/O")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------------------------
# The pages
# --------------------------------------------------------------------------------------------

ARTICLE_URL = "https://www.example.org/energy/grid-storage"

PARAGRAPHS = (
    "Grid-scale batteries smoothed the evening peak in three of the four regions studied, cutting "
    "the hours in which gas peaker plants ran by roughly a third over the two summers measured.",
    "The authors caution that the fourth region, which leans on imported hydropower, saw no such "
    "change, and argue that storage pays off only where solar output and demand peaks are offset.",
    "Operators interviewed for the report said interconnection queues, not battery prices, were "
    "now the binding constraint, with some projects waiting more than four years for approval.",
)
TEXT = "\n\n".join(PARAGRAPHS)
BODY = TEXT.encode("utf-8")

CHANGED_PARAGRAPHS = (*PARAGRAPHS, "A correction was appended: the third region's figure was revised down.")
CHANGED_BODY = "\n\n".join(CHANGED_PARAGRAPHS).encode("utf-8")
CHANGED_TEXT_HASH = sha256("\n\n".join(CHANGED_PARAGRAPHS).encode("utf-8"))

SENTINEL = "QUOKKA-SENTINEL-NEVER-LOGGED"
"""A phrase in every page and every supplied text whose presence in a log event is a leak."""

SENTINEL_PARAGRAPHS = (*PARAGRAPHS, f"The sentinel {SENTINEL} closes this page.")
SENTINEL_BODY = "\n\n".join(SENTINEL_PARAGRAPHS).encode("utf-8")

METERED_PAGE = (
    '<html><head><meta name="article:content_tier" content="metered"><title>Grid storage</title></head>'
    f"<body><p>{PARAGRAPHS[0]}</p><p>{PARAGRAPHS[1]}</p><p>{PARAGRAPHS[2]}</p><p>{SENTINEL}</p></body></html>"
).encode()
"""The whole text, served, on a page that declares itself metered: PAYWALLED all the same."""

CHALLENGE_PAGE = (
    b"<html><head><title>Just a moment...</title></head><body>Checking your browser.</body></html>"
)
PNG_BODY = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF_BODY = b"%PDF-1.7\n1 0 obj\n<< /Encrypt 2 0 R >>\nendobj\n"
SHORT_BODY = b"A paragraph of forty-odd characters only."


class ScriptedExtractor:
    """The fake extractor, plus per-URL metadata hints and refusals a test scripts."""

    def __init__(self) -> None:
        self._inner = FakeContentExtractor()
        self.hints: dict[str, UnverifiedMetadataHints] = {}
        self.refusals: dict[str, ExtractionError] = {}
        self.extracted: list[str] = []
        self.newer_rules_add: str | None = None
        """A paragraph a newer version of the rules finds on every page; None before there is one."""
        self.left_out: tuple[LeftOut, ...] = ()
        """What the newer rules leave out of every page."""
        self.article_pdf: ArticlePdf | None = None
        """The PDF every page has of its article."""

    @property
    def name(self) -> str:
        return self._inner.name

    def is_outdated(self, extractor_version: str) -> bool:
        return self.newer_rules_add is not None and extractor_version == f"{self.name}/{self._inner.version}"

    def extract(self, fetched: FetchResult) -> ExtractedContent:
        self.extracted.append(fetched.final_url)
        refusal = self.refusals.get(fetched.final_url)
        if refusal is not None:
            raise refusal
        content = self._inner.extract(fetched)
        if self.newer_rules_add is not None:
            paragraphs = (*content.paragraphs, self.newer_rules_add)
            content = ExtractedContent(
                paragraphs=paragraphs,
                extractor_name=content.extractor_name,
                extractor_version="fake-2.0.0",
                metadata_hints=content.metadata_hints,
                quality=ExtractionQuality(
                    character_count=sum(map(len, paragraphs)), paragraph_count=len(paragraphs)
                ),
                left_out=self.left_out,
            )
        content = content.evolve(article_pdf=self.article_pdf)
        hints = self.hints.get(fetched.final_url)
        return content if hints is None else content.evolve(metadata_hints=hints)


class SlowFetcher(FakeArticleFetcher):
    """The fake fetcher, taking 250 ms of the shared clock per fetch, so elapsed time is known."""

    def __init__(self, clock: FixedClock) -> None:
        super().__init__(clock=clock)
        self._shared_clock = clock

    async def fetch(self, url: str) -> FetchResult:
        result = await super().fetch(url)
        self._shared_clock.advance(timedelta(milliseconds=250))
        return result


@dataclass
class World:
    service: ArticleService
    articles: ArticleRepository
    blobs: InMemorySnapshotStore
    snapshots: SnapshotService
    fetcher: SlowFetcher
    extractor: ScriptedExtractor
    clock: FixedClock


def build_world(
    settings: ArticleSettings | None = None,
    *,
    max_user_text_bytes: int = 1_000_000,
    articles: ArticleRepository | None = None,
) -> World:
    """The service over in-memory fakes; `articles` swaps in another article repository."""
    clock = FixedClock()
    ids = SequentialIdGenerator()
    articles = articles if articles is not None else InMemoryArticleRepository()
    blobs = InMemorySnapshotStore()
    fetcher = SlowFetcher(clock)
    extractor = ScriptedExtractor()
    snapshots = SnapshotService(blobs=blobs, clock=clock, id_generator=ids)
    service = ArticleService(
        articles=articles,
        snapshots=snapshots,
        fetcher=fetcher,
        extractor=extractor,
        clock=clock,
        id_generator=ids,
        settings=settings if settings is not None else ArticleSettings(),
        max_user_text_bytes=max_user_text_bytes,
    )
    return World(service, articles, blobs, snapshots, fetcher, extractor, clock)


# --------------------------------------------------------------------------------------------
# ac1 and ac6: the readable page
# --------------------------------------------------------------------------------------------


def test_an_accessible_page_becomes_an_article_and_a_snapshot_with_both_hashes() -> None:
    world = build_world()
    url = "https://journals.example.org/doi/10.1234/grid.5678?utm_source=newsletter"
    world.fetcher.add(url, BODY)

    outcome = run(world.service.retrieve(url))

    assert outcome.access_status is AccessStatus.ACCESSIBLE
    assert outcome.fetched
    assert not outcome.snapshot_reused
    assert outcome.reason == "The text was extracted: 88 words"
    assert outcome.rules_version == "paywall_rules.v1"
    article = outcome.article
    assert article.canonical_url == "https://journals.example.org/doi/10.1234/grid.5678"
    assert article.identifiers.doi == "10.1234/grid.5678"
    assert article.access_status is AccessStatus.ACCESSIBLE
    assert run(world.articles.find_by_canonical_url(article.canonical_url)) == article

    snapshot = outcome.snapshot
    assert snapshot is not None
    assert snapshot.article_id == article.article_id
    assert snapshot.sha256 == sha256(BODY)
    assert snapshot.normalized_text_hash == sha256(TEXT.encode("utf-8"))
    assert snapshot.extractor_version == "fake-extractor/fake-1.0.0"
    assert snapshot.normalizer_version == "evidence-normalizer-v1"
    assert snapshot.provenance_mode is ProvenanceMode.PUBLISHER_RETRIEVED
    assert snapshot.access_status is AccessStatus.ACCESSIBLE
    assert snapshot.content_type == "text/html; charset=utf-8"
    assert snapshot.byte_size == len(BODY)
    assert snapshot.retrieved_at == FAKE_EPOCH
    assert run(world.articles.list_snapshots(article.article_id)) == (snapshot,)
    assert sha256(BODY) in world.blobs.stored_keys()


def test_an_accessible_amp_page_is_fetched_where_it_was_given_never_at_the_guessed_www_host() -> None:
    world = build_world()
    amp = "https://amp.example-news.co.uk/world/grid-storage"
    world.fetcher.add(amp, BODY)

    outcome = run(world.service.retrieve(amp))

    assert world.fetcher.requested_urls == [amp]
    assert outcome.access_status is AccessStatus.ACCESSIBLE
    assert outcome.fetch_url == amp
    # The canonicalizer's guess is the identity key, and only that.
    assert outcome.article.canonical_url == "https://www.example-news.co.uk/world/grid-storage"
    assert outcome.snapshot is not None
    # The snapshot is named as its article is, and records the host it was read from (v1-e04-t10).
    assert outcome.snapshot.canonical_url == "https://www.example-news.co.uk/world/grid-storage"
    assert outcome.snapshot.retrieved_url == amp


def test_an_accessible_page_behind_a_link_wrapper_is_fetched_at_its_literal_destination() -> None:
    world = build_world()
    destination = "https://www.example.org/report?utm_source=newsletter&id=7"
    wrapped = (
        "https://www.google.com/url?sa=t&q=https%3A%2F%2Fwww.example.org%2Freport%3Futm_source"
        "%3Dnewsletter%26id%3D7&usg=AOvVaw"
    )
    world.fetcher.add(destination, BODY)

    outcome = run(world.service.retrieve(wrapped))

    assert world.fetcher.requested_urls == [destination]
    assert outcome.access_status is AccessStatus.ACCESSIBLE
    assert outcome.requested_url == wrapped
    assert outcome.article.canonical_url == "https://www.example.org/report?id=7"


def test_an_accessible_page_naming_the_site_root_as_canonical_keeps_its_own_url() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    world.extractor.hints[ARTICLE_URL] = UnverifiedMetadataHints(canonical_url="https://www.example.org/")

    outcome = run(world.service.retrieve(ARTICLE_URL))

    assert outcome.article.canonical_url == ARTICLE_URL
    assert outcome.rel_canonical is not None
    assert outcome.rel_canonical.rule is RelCanonicalRule.SITE_ROOT_REFUSED
    assert outcome.rel_canonical.declared_url == "https://www.example.org/"
    assert run(world.articles.find_by_canonical_url("https://www.example.org/")) is None


def test_an_accessible_root_page_naming_the_site_root_as_canonical_is_accepted() -> None:
    world = build_world()
    world.fetcher.add("https://example.org/", BODY)
    world.extractor.hints["https://example.org/"] = UnverifiedMetadataHints(
        canonical_url="https://www.example.org/"
    )

    outcome = run(world.service.retrieve("https://example.org/"))

    assert outcome.rel_canonical is not None
    assert outcome.rel_canonical.rule is RelCanonicalRule.SAME_SITE
    assert outcome.article.canonical_url == "https://www.example.org/"


def test_an_accessible_page_with_a_same_site_canonical_is_stored_under_it_and_both_urls_are_kept() -> None:
    world = build_world()
    asked = "https://www.example.org/s/8812?utm_campaign=share"
    landed = "https://www.example.org/energy/2026/10/grid-storage?amp_device=1"
    canonical = "https://www.example.org/energy/2026/10/grid-storage"
    world.fetcher.add(asked, BODY, final_url=landed)
    world.extractor.hints[landed] = UnverifiedMetadataHints(
        title="Grid storage, two summers on", canonical_url=canonical
    )

    outcome = run(world.service.retrieve(asked))

    assert outcome.rel_canonical is not None
    assert outcome.rel_canonical.rule is RelCanonicalRule.SAME_SITE
    assert outcome.canonical_url == canonical
    assert outcome.article.canonical_url == canonical
    assert outcome.article.title == "Grid storage, two summers on"
    assert outcome.fetch_url == asked
    assert outcome.final_url == landed
    assert outcome.snapshot is not None
    assert outcome.snapshot.canonical_url == canonical
    assert outcome.snapshot.retrieved_url == landed


def test_an_accessible_page_with_a_cross_site_canonical_keeps_the_fetched_url() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    world.extractor.hints[ARTICLE_URL] = UnverifiedMetadataHints(
        canonical_url="https://syndication.example.net/energy/grid-storage"
    )

    outcome = run(world.service.retrieve(ARTICLE_URL))

    assert outcome.rel_canonical is not None
    assert outcome.rel_canonical.rule is RelCanonicalRule.CROSS_SITE_REFUSED
    assert outcome.article.canonical_url == ARTICLE_URL


def test_an_accessible_page_without_a_title_hint_is_titled_by_its_url() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    outcome = run(world.service.retrieve(ARTICLE_URL))
    assert outcome.article.title == ARTICLE_URL


def test_an_invalid_url_is_refused_before_anything_is_fetched() -> None:
    world = build_world()
    with pytest.raises(InvalidSourceUrl, match="not a source URL"):
        run(world.service.retrieve("ftp://files.example.org/report.pdf"))
    assert world.fetcher.requested_urls == []


def test_the_classifier_thresholds_come_from_settings() -> None:
    assert access_thresholds(ArticleSettings()) == AccessThresholds(
        minimum_characters=500, truncation_ratio=0.5
    )
    tuned = ArticleSettings(access_minimum_characters=40, access_truncation_ratio=0.25)
    assert access_thresholds(tuned) == AccessThresholds(minimum_characters=40, truncation_ratio=0.25)

    # A 41-character page is ERROR under the default minimum and ACCESSIBLE under 40.
    strict, lenient = build_world(), build_world(tuned)
    for world in (strict, lenient):
        world.fetcher.add(ARTICLE_URL, SHORT_BODY)
    assert run(strict.service.retrieve(ARTICLE_URL)).access_status is AccessStatus.ERROR
    assert run(lenient.service.retrieve(ARTICLE_URL)).access_status is AccessStatus.ACCESSIBLE


def test_the_articles_settings_defaults_are_the_classifiers_and_extractors_own() -> None:
    settings = ArticleSettings()
    assert access_thresholds(settings) == AccessThresholds()
    assert settings.html_fallback_minimum_characters == html_extractor.DEFAULT_MINIMUM_CHARACTERS == 250
    assert settings.html_max_bytes == html_extractor.DEFAULT_MAX_BYTES == 10 * 1024 * 1024
    assert settings.pdf_max_bytes == pdf_extractor.DEFAULT_MAX_BYTES == 50 * 1024 * 1024
    assert settings.pdf_max_pages == pdf_extractor.DEFAULT_MAX_PAGES == 500
    assert settings.pdf_max_stream_bytes == pdf_extractor.DEFAULT_MAX_STREAM_BYTES == 20_000_000
    assert settings.refetch_after == timedelta(days=7)


# --------------------------------------------------------------------------------------------
# ac2: every other status, with its reason and no snapshot
# --------------------------------------------------------------------------------------------

HOST_TIMEOUT = Timeout(
    url=ARTICLE_URL,
    message="www.example.org did not answer in time",
    phase=TimeoutPhase.TOTAL,
    limit_seconds=30,
)
ROBOTS = RobotsDisallowed(
    url=ARTICLE_URL,
    message="robots.txt on www.example.org refuses this URL (disallowed)",
    robots_url="https://www.example.org/robots.txt",
    reason=RobotsRefusalReason.DISALLOWED,
)


@dataclass(frozen=True)
class FailureCase:
    body: bytes = b""
    status_code: int | None = 200
    content_type: str | None = "text/html; charset=utf-8"
    error: Timeout | RobotsDisallowed | None = None
    access_status: AccessStatus = AccessStatus.UNKNOWN
    refusal: ExtractionError | None = None
    registered: bool = True


FAILURES: Mapping[str, tuple[FailureCase, AccessStatus, str]] = {
    "not-found": (
        FailureCase(registered=False),
        AccessStatus.NOT_FOUND,
        "The server has no document at this URL (404)",
    ),
    "payment-required": (
        FailureCase(body=b"<html>Subscribe</html>", status_code=402),
        AccessStatus.PAYWALLED,
        "The server requires payment (402)",
    ),
    "metered-page-with-the-whole-text": (
        FailureCase(body=METERED_PAGE),
        AccessStatus.PAYWALLED,
        "The page is behind a paywall: paywall marker content-tier-metered-meta (",
    ),
    "bot-challenge": (
        FailureCase(body=CHALLENGE_PAGE),
        AccessStatus.BLOCKED,
        "A bot challenge was served, with challenge marker cloudflare-interstitial-title (",
    ),
    "forbidden": (
        FailureCase(body=b"<html>No.</html>", status_code=403),
        AccessStatus.BLOCKED,
        "The server refused the request (403)",
    ),
    "robots-disallowed": (
        FailureCase(
            status_code=None, content_type=None, error=ROBOTS, access_status=AccessStatus.ROBOTS_DISALLOWED
        ),
        AccessStatus.ROBOTS_DISALLOWED,
        "robots.txt keeps the platform from this URL: robots.txt on www.example.org refuses this URL "
        "(disallowed)",
    ),
    "timeout": (
        FailureCase(status_code=None, content_type=None, error=HOST_TIMEOUT),
        AccessStatus.ERROR,
        "The fetch ran out of time: www.example.org did not answer in time",
    ),
    "server-error": (
        FailureCase(body=b"oops", status_code=500),
        AccessStatus.ERROR,
        "The server answered 500",
    ),
    "too-short-to-be-an-article": (
        FailureCase(body=SHORT_BODY),
        AccessStatus.ERROR,
        "The site sent a page with almost no text: 41 characters, under the 500-character minimum for an "
        "article. Open the link in a browser, and paste the text or give the PDF's link",
    ),
    "accepted-with-no-document": (
        FailureCase(body=b"", status_code=202),
        AccessStatus.ERROR,
        "The site accepted the request but sent no document. Open the link in a browser and paste the text, "
        "or try again later",
    ),
    "image": (
        FailureCase(body=PNG_BODY, content_type="image/png"),
        AccessStatus.UNSUPPORTED_TYPE,
        "No extractor reads this document (declared 'image/png', bytes look like 'image/png')",
    ),
    "plain-text-the-extractor-read": (
        FailureCase(body=BODY, content_type="text/plain; charset=utf-8"),
        AccessStatus.UNSUPPORTED_TYPE,
        "No extractor reads this document (declared 'text/plain', bytes look like None)",
    ),
    "encrypted-pdf": (
        FailureCase(body=PDF_BODY, content_type="application/pdf", refusal=EncryptedDocument()),
        AccessStatus.UNSUPPORTED_TYPE,
        "The extractor refused the document: the PDF is encrypted; its text is not extracted",
    ),
}


def register_failure(world: World, case: FailureCase) -> None:
    if case.registered:
        world.fetcher.add(
            ARTICLE_URL,
            case.body,
            status_code=case.status_code,
            content_type=case.content_type,
            access_status=case.access_status,
            error=case.error,
        )
    if case.refusal is not None:
        world.extractor.refusals[ARTICLE_URL] = case.refusal


@pytest.mark.parametrize("name", list(FAILURES))
def test_failure_outcomes_carry_the_status_and_reason_and_store_no_snapshot(name: str) -> None:
    case, expected_status, expected_reason = FAILURES[name]
    world = build_world()
    register_failure(world, case)

    outcome = run(world.service.retrieve(ARTICLE_URL))

    assert outcome.access_status is expected_status
    assert outcome.reason.startswith(expected_reason)
    assert outcome.rules_version == "paywall_rules.v1"
    assert outcome.decision is not None
    assert outcome.decision.status is expected_status
    assert outcome.fetched
    assert outcome.snapshot is None
    assert outcome.rel_canonical is None
    # Nothing of the page was kept: no snapshot record and no blob.
    assert run(world.articles.list_snapshots(outcome.article.article_id)) == ()
    assert world.blobs.stored_keys() == frozenset()
    # The article records the outcome, under the URL's canonical form.
    assert outcome.article.access_status is expected_status
    assert outcome.article.canonical_url == ARTICLE_URL
    assert run(world.articles.find_by_canonical_url(ARTICLE_URL)) == outcome.article


def test_failure_after_a_readable_retrieval_records_the_status_and_keeps_the_old_snapshot() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL))
    world.fetcher.add(ARTICLE_URL, b"<html>Gone</html>", status_code=410)

    second = run(world.service.retrieve(ARTICLE_URL, refresh=True))

    assert second.access_status is AccessStatus.NOT_FOUND
    assert second.snapshot is None
    assert second.article.article_id == first.article.article_id
    assert second.article.access_status is AccessStatus.NOT_FOUND
    assert first.snapshot is not None
    assert run(world.articles.list_snapshots(first.article.article_id)) == (first.snapshot,)
    # Its last retrieval was not readable, so the stored snapshot does not answer the next call.
    run(world.service.retrieve(ARTICLE_URL))
    assert world.fetcher.requested_urls == [ARTICLE_URL] * 3


def test_failure_outcome_cannot_carry_a_publisher_snapshot() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    readable = run(world.service.retrieve(ARTICLE_URL))
    with pytest.raises(ValueError, match="a PAYWALLED outcome cannot carry a publisher snapshot"):
        replace(readable, access_status=AccessStatus.PAYWALLED)


def test_failure_is_not_extracted_unless_the_response_was_a_2xx() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, b"<html>No.</html>", status_code=403)
    run(world.service.retrieve(ARTICLE_URL))
    assert world.extractor.extracted == []


# --------------------------------------------------------------------------------------------
# ac3: dedupe and the re-fetch policy
# --------------------------------------------------------------------------------------------


def test_dedupe_two_tracking_variants_are_one_article() -> None:
    world = build_world()
    first_link = f"{ARTICLE_URL}?utm_source=newsletter&utm_medium=email"
    second_link = f"{ARTICLE_URL}?fbclid=IwAR0abc"
    world.fetcher.add(first_link, BODY)
    world.fetcher.add(second_link, BODY)

    first = run(world.service.retrieve(first_link))
    second = run(world.service.retrieve(second_link))
    refreshed = run(world.service.retrieve(second_link, refresh=True))

    assert first.article.canonical_url == ARTICLE_URL
    assert second.article.article_id == first.article.article_id
    assert refreshed.article.article_id == first.article.article_id
    # Within the re-fetch age the second link was not fetched; refreshed, it reused the snapshot.
    assert world.fetcher.requested_urls == [first_link, second_link]
    assert first.snapshot is not None
    assert second.snapshot == first.snapshot
    assert refreshed.snapshot == first.snapshot
    assert refreshed.snapshot_reused
    assert run(world.articles.list_snapshots(first.article.article_id)) == (first.snapshot,)


def test_dedupe_within_the_refetch_age_makes_no_fetch_call() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL))
    world.clock.advance(timedelta(hours=167, minutes=59))

    again = run(world.service.retrieve(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL]
    assert not again.fetched
    assert again.snapshot == first.snapshot
    assert again.snapshot_reused
    assert again.access_status is AccessStatus.ACCESSIBLE
    assert again.decision is None
    assert again.rules_version is None
    assert (
        again.reason
        == "Last read 168.0 hours ago, within the 168-hour re-fetch age; the stored snapshot is the answer"
    )


BOXED = "A box the older rules left out says the fourth region has since signed a storage contract."


def test_a_recent_page_is_extracted_again_from_its_stored_bytes_when_the_rules_are_newer() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL)).snapshot
    assert first is not None
    world.extractor.newer_rules_add = BOXED
    world.extractor.left_out = (LeftOut(page_number=1, kind=LeftOutKind.FOOTNOTE, characters=41),)
    world.clock.advance(timedelta(hours=1))

    again = run(world.service.retrieve(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL]
    assert (again.fetched, again.snapshot_reused) == (False, False)
    assert again.snapshot is not None and again.snapshot.left_out == world.extractor.left_out
    assert first.left_out == ()
    assert again.snapshot is not None
    assert again.snapshot.snapshot_id != first.snapshot_id
    assert again.snapshot.extractor_version == "fake-extractor/fake-2.0.0"
    assert again.snapshot.normalized_text_hash == sha256("\n\n".join((*PARAGRAPHS, BOXED)).encode())
    # The page is as old as it was: the same bytes, read at the same time.
    assert (again.snapshot.sha256, again.snapshot.retrieved_at) == (first.sha256, first.retrieved_at)
    assert again.reason == (
        "Last read 1.0 hours ago, within the 168-hour re-fetch age; its stored page was extracted again "
        "with newer rules"
    )
    # A card cut from the first snapshot still verifies: its record and its text are as they were.
    assert run(world.articles.get_snapshot(first.snapshot_id)) == first
    assert run(world.snapshots.load(first)).normalized.text == TEXT
    # Once is enough.
    third = run(world.service.retrieve(ARTICLE_URL))
    assert (third.snapshot, third.snapshot_reused) == (again.snapshot, True)


@pytest.mark.parametrize("trouble", ["the stored bytes are missing", "the newer rules refuse the page"])
def test_a_recent_page_that_cannot_be_extracted_again_is_answered_as_stored_and_says_so(trouble: str) -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL)).snapshot
    assert first is not None
    world.extractor.newer_rules_add = BOXED
    if trouble == "the stored bytes are missing":
        world.blobs.lose(first.raw_blob_key)
    else:
        world.extractor.refusals[ARTICLE_URL] = UnreadableDocument("it does not parse")

    again = run(world.service.retrieve(ARTICLE_URL))

    assert (again.snapshot, again.fetched, again.snapshot_reused) == (first, False, True)
    assert again.reason == (
        "Last read 0.0 hours ago, within the 168-hour re-fetch age; the stored snapshot is the answer, made "
        f"with older extraction rules, because {trouble}"
    )


PDF_BESIDE_FORTY_CHARACTERS = ArticlePdf(address="https://www.example.org/a/12/34", characters_beside_it=40)


def test_a_recent_page_whose_article_is_in_a_pdf_under_newer_rules_is_refused_with_no_request() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL)).snapshot
    assert first is not None
    world.extractor.newer_rules_add = BOXED
    world.extractor.article_pdf = PDF_BESIDE_FORTY_CHARACTERS
    world.clock.advance(timedelta(hours=1))

    again = run(world.service.retrieve(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL]
    assert (again.fetched, again.snapshot, again.access_status) == (False, None, AccessStatus.ERROR)
    assert again.reason == ARTICLE_IN_PDF_REASON
    assert again.decision is not None and again.decision.evidence.article_in_pdf
    assert again.pdf_address == PDF_BESIDE_FORTY_CHARACTERS.address
    assert run(world.articles.get(again.article.article_id)).access_status is AccessStatus.ERROR
    # What was cut from it before still verifies: its snapshot and its bytes are as they were.
    assert run(world.articles.list_snapshots(again.article.article_id)) == (first,)
    assert run(world.snapshots.load(first)).normalized.text == TEXT
    # Asked again, it is fetched, as any page that failed.
    run(world.service.retrieve(ARTICLE_URL))
    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL]


def test_a_fetched_page_whose_article_is_in_a_pdf_is_refused_with_the_address_it_declares() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    world.extractor.article_pdf = PDF_BESIDE_FORTY_CHARACTERS

    outcome = run(world.service.retrieve(ARTICLE_URL))

    assert (outcome.access_status, outcome.reason) == (AccessStatus.ERROR, ARTICLE_IN_PDF_REASON)
    assert outcome.pdf_address == PDF_BESIDE_FORTY_CHARACTERS.address
    world.extractor.article_pdf = PDF_BESIDE_FORTY_CHARACTERS.evolve(characters_beside_it=500)
    readable = run(world.service.retrieve(ARTICLE_URL))
    assert (readable.access_status, readable.pdf_address) == (AccessStatus.ACCESSIBLE, None)


@pytest.mark.parametrize(("body", "kind"), [(PDF_BODY, DocumentKind.PDF), (METERED_PAGE, DocumentKind.HTML)])
def test_a_document_the_extractor_could_not_read_says_what_it_was(body: bytes, kind: DocumentKind) -> None:
    """A find counts a PDF it could not read apart from a page whose markup it refused (v1-e43-t02)."""
    world = build_world()
    world.fetcher.add(ARTICLE_URL, body)
    world.extractor.refusals[ARTICLE_URL] = UnreadableDocument("it does not parse")

    assert run(world.service.retrieve(ARTICLE_URL)).unreadable_document is kind


def test_pasted_text_is_stored_and_answered_whatever_a_page_with_a_pdf_would_be_told() -> None:
    world = build_world()
    world.extractor.article_pdf = PDF_BESIDE_FORTY_CHARACTERS
    help_only = " ".join(["Use the download link to open the PDF in a reader."] * 11)

    run(world.service.ingest_user_text(source_url=ARTICLE_URL, text=help_only, attested=True))
    copy = run(world.service.user_supplied_copy(ARTICLE_URL))

    assert copy.snapshot is not None
    assert run(world.snapshots.load(copy.snapshot)).normalized.text == help_only
    assert world.extractor.extracted == []


def test_dedupe_after_the_refetch_age_fetches_and_reuses_the_snapshot_when_the_text_is_unchanged() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL))
    world.clock.advance(timedelta(hours=168))
    # Different bytes, the same text: the page's blank lines changed, the paragraphs did not.
    reflowed = BODY.replace(b"\n\n", b"\n\n\n\n")
    world.fetcher.add(ARTICLE_URL, reflowed)

    again = run(world.service.retrieve(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL]
    assert again.fetched
    assert again.snapshot_reused
    assert again.snapshot == first.snapshot
    assert run(world.articles.list_snapshots(first.article.article_id)) == (first.snapshot,)
    assert sha256(reflowed) not in world.blobs.stored_keys()

    # That re-fetch counts as the last readable retrieval, so the next call inside the age is not fetched.
    world.clock.advance(timedelta(hours=1))
    run(world.service.retrieve(ARTICLE_URL))
    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL]


def test_dedupe_after_the_refetch_age_changed_text_makes_a_new_snapshot() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL))
    world.clock.advance(timedelta(hours=200))
    world.fetcher.add(ARTICLE_URL, CHANGED_BODY)

    again = run(world.service.retrieve(ARTICLE_URL))

    assert not again.snapshot_reused
    assert again.snapshot is not None
    assert first.snapshot is not None
    assert again.snapshot.snapshot_id != first.snapshot.snapshot_id
    assert again.snapshot.normalized_text_hash == CHANGED_TEXT_HASH
    assert again.article.article_id == first.article.article_id
    assert run(world.articles.list_snapshots(first.article.article_id)) == (again.snapshot, first.snapshot)


def test_dedupe_compares_with_the_newest_snapshot_only() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    original = run(world.service.retrieve(ARTICLE_URL))
    world.fetcher.add(ARTICLE_URL, CHANGED_BODY)
    world.clock.advance(timedelta(minutes=1))
    changed = run(world.service.retrieve(ARTICLE_URL, refresh=True))
    world.fetcher.add(ARTICLE_URL, BODY)
    world.clock.advance(timedelta(minutes=1))

    reverted = run(world.service.retrieve(ARTICLE_URL, refresh=True))

    # Back to the original text: a third snapshot, so the newest is always what was last read.
    assert reverted.snapshot is not None
    assert reverted.snapshot not in (original.snapshot, changed.snapshot)
    assert not reverted.snapshot_reused


def test_dedupe_finds_an_article_stored_under_its_rel_canonical() -> None:
    world = build_world()
    short_link = "https://www.example.org/s/8812"
    canonical = "https://www.example.org/energy/2026/10/grid-storage"
    for url in (short_link, canonical):
        world.fetcher.add(url, BODY)
        world.extractor.hints[url] = UnverifiedMetadataHints(canonical_url=canonical)

    through_the_short_link = run(world.service.retrieve(short_link))
    direct = run(world.service.retrieve(canonical))

    assert through_the_short_link.article.canonical_url == canonical
    # Found under the canonical URL before any fetch, so it was not fetched again.
    assert world.fetcher.requested_urls == [short_link]
    assert direct.article.article_id == through_the_short_link.article.article_id
    assert direct.snapshot == through_the_short_link.snapshot
    refreshed = run(world.service.retrieve(short_link, refresh=True))
    assert refreshed.article.article_id == through_the_short_link.article.article_id
    assert refreshed.snapshot_reused


def test_dedupe_never_reuses_a_snapshot_made_under_another_normalizer_version() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL))
    assert first.snapshot is not None
    older = first.snapshot.evolve(
        snapshot_id="0000000000000000000000AGED", normalizer_version="evidence-normalizer-v0"
    )
    world.clock.advance(timedelta(seconds=1))
    run(world.articles.save_snapshot(older.evolve(retrieved_at=world.clock.now())))

    again = run(world.service.retrieve(ARTICLE_URL, refresh=True))

    # The newest snapshot holds the same text hash, but under rules this build does not run.
    assert again.snapshot is not None
    assert not again.snapshot_reused
    assert again.snapshot.snapshot_id not in (first.snapshot.snapshot_id, "0000000000000000000000AGED")
    assert again.snapshot.normalizer_version == "evidence-normalizer-v1"


def test_dedupe_refresh_fetches_inside_the_refetch_age() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    first = run(world.service.retrieve(ARTICLE_URL))
    world.fetcher.add(ARTICLE_URL, CHANGED_BODY)

    refreshed = run(world.service.retrieve(ARTICLE_URL, refresh=True))

    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL]
    assert refreshed.snapshot is not None
    assert first.snapshot is not None
    assert refreshed.snapshot.snapshot_id != first.snapshot.snapshot_id


def test_dedupe_refetch_age_comes_from_settings() -> None:
    world = build_world(ArticleSettings(refetch_after_hours=1))
    world.fetcher.add(ARTICLE_URL, BODY)
    run(world.service.retrieve(ARTICLE_URL))
    world.clock.advance(timedelta(minutes=59))
    run(world.service.retrieve(ARTICLE_URL))
    assert world.fetcher.requested_urls == [ARTICLE_URL]
    world.clock.advance(timedelta(minutes=1))
    run(world.service.retrieve(ARTICLE_URL))
    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL]


def test_dedupe_a_failed_last_retrieval_is_fetched_again() -> None:
    world = build_world()
    first = run(world.service.retrieve(ARTICLE_URL))
    assert first.access_status is AccessStatus.NOT_FOUND
    world.fetcher.add(ARTICLE_URL, BODY)

    second = run(world.service.retrieve(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL]
    assert second.access_status is AccessStatus.ACCESSIBLE
    assert second.article.article_id == first.article.article_id


def test_dedupe_a_known_article_with_only_user_text_is_fetched() -> None:
    world = build_world()
    run(
        world.service.ingest_user_text(
            source_url=ARTICLE_URL, text=TEXT, attested=True, reported_access_status=AccessStatus.ACCESSIBLE
        )
    )
    world.fetcher.add(ARTICLE_URL, BODY)

    outcome = run(world.service.retrieve(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL]
    assert outcome.snapshot is not None
    assert outcome.snapshot.provenance_mode is ProvenanceMode.PUBLISHER_RETRIEVED


# --------------------------------------------------------------------------------------------
# v1-e04-t08: an Article found by its DOI and by a URL a snapshot was fetched from
# --------------------------------------------------------------------------------------------

DOI = "10.1234/grid.5678"
RESOLVER_URL = "https://doi.org/10.1234/grid.5678"
PUBLISHER_URL = "https://journals.example.org/doi/10.1234/grid.5678?utm_source=newsletter"
PUBLISHER_CANONICAL = "https://journals.example.org/doi/10.1234/grid.5678"
SHARE_LINK = "https://journals.example.org/s/q7Rk2"
SHORT_LINK = "https://www.example.org/s/8812"
SHORT_LINK_CANONICAL = "https://www.example.org/energy/2026/10/grid-storage"


@pytest.fixture(params=["in-memory", "sqlite"])
def repository(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[ArticleRepository]:
    """Each lookup test runs against the fake and against the SQLite adapter (the spec's "every adapter")."""
    if request.param == "in-memory":
        yield InMemoryArticleRepository()
        return
    with SqliteDatabase.open(tmp_path) as database:
        yield SqliteArticleRepository(database)


def discovery_article(number: int, canonical_url: str, *, minutes: int = 0) -> Article:
    """An Article as a search registers one: metadata only, access UNKNOWN, the DOI its provider gave."""
    created = FAKE_EPOCH + timedelta(minutes=minutes)
    return Article(
        article_id=readable_id("SRCH", number),
        canonical_url=canonical_url,
        title="Grid storage, two summers on",
        access_status=AccessStatus.UNKNOWN,
        identifiers=ArticleIdentifiers(doi=DOI),
        created_at=created,
        updated_at=created,
    )


def test_lookup_a_short_link_whose_rel_canonical_is_another_path_is_not_fetched_again_within_the_refetch_age(
    repository: ArticleRepository,
) -> None:
    world = build_world(articles=repository)
    world.fetcher.add(SHORT_LINK, BODY)
    world.extractor.hints[SHORT_LINK] = UnverifiedMetadataHints(canonical_url=SHORT_LINK_CANONICAL)
    first = run(world.service.retrieve(SHORT_LINK))
    world.clock.advance(timedelta(hours=167, minutes=59))

    again = run(world.service.retrieve(SHORT_LINK))

    assert first.article.canonical_url == SHORT_LINK_CANONICAL
    assert world.fetcher.requested_urls == [SHORT_LINK]
    assert not again.fetched
    assert again.snapshot_reused
    assert again.snapshot == first.snapshot
    assert again.article.article_id == first.article.article_id
    assert again.requested_url == SHORT_LINK
    assert again.canonical_url == SHORT_LINK_CANONICAL
    assert run(repository.find_by_canonical_url(SHORT_LINK)) is None

    # Past the age it is fetched again, and lands on the same article and snapshot.
    world.clock.advance(timedelta(minutes=1))
    later = run(world.service.retrieve(SHORT_LINK))
    assert world.fetcher.requested_urls == [SHORT_LINK, SHORT_LINK]
    assert later.article.article_id == first.article.article_id
    assert later.snapshot == first.snapshot


def test_lookup_a_tracking_variant_of_the_short_link_is_not_fetched_either(
    repository: ArticleRepository,
) -> None:
    """Its canonical form is the URL that answered last time, so that snapshot names its article."""
    world = build_world(articles=repository)
    world.fetcher.add(SHORT_LINK, BODY)
    world.extractor.hints[SHORT_LINK] = UnverifiedMetadataHints(canonical_url=SHORT_LINK_CANONICAL)
    first = run(world.service.retrieve(SHORT_LINK))

    shared = run(world.service.retrieve(f"{SHORT_LINK}?utm_source=twitter&fbclid=IwAR0abc"))

    assert world.fetcher.requested_urls == [SHORT_LINK]
    assert not shared.fetched
    assert shared.article.article_id == first.article.article_id
    assert shared.snapshot == first.snapshot


def test_lookup_two_urls_carrying_one_doi_give_one_article(repository: ArticleRepository) -> None:
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    world.fetcher.add(PUBLISHER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))

    second = run(world.service.retrieve(PUBLISHER_URL))

    assert first.article.canonical_url == RESOLVER_URL
    assert first.article.identifiers.doi == DOI
    # Found by its DOI before any fetch, inside the re-fetch age: not fetched.
    assert world.fetcher.requested_urls == [RESOLVER_URL]
    assert not second.fetched
    assert second.article.article_id == first.article.article_id
    assert second.canonical_url == RESOLVER_URL
    assert second.snapshot == first.snapshot

    # Fetched on request, the same text lands on the same article and reuses its snapshot.
    refreshed = run(world.service.retrieve(PUBLISHER_URL, refresh=True))
    assert world.fetcher.requested_urls == [RESOLVER_URL, PUBLISHER_URL]
    assert refreshed.article.article_id == first.article.article_id
    assert refreshed.canonical_url == RESOLVER_URL
    assert refreshed.snapshot_reused
    assert refreshed.snapshot == first.snapshot
    assert run(repository.find_by_canonical_url(PUBLISHER_CANONICAL)) is None
    assert run(repository.list_by_identifier("doi", DOI)) == (refreshed.article,)


def test_lookup_two_urls_carrying_one_doi_give_one_article_after_the_refetch_age(
    repository: ArticleRepository,
) -> None:
    """Past the age the second URL is fetched, and its changed text is a new snapshot of the same article."""
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))
    world.clock.advance(timedelta(hours=168))
    world.fetcher.add(PUBLISHER_URL, CHANGED_BODY)

    second = run(world.service.retrieve(PUBLISHER_URL))

    assert world.fetcher.requested_urls == [RESOLVER_URL, PUBLISHER_URL]
    assert second.article.article_id == first.article.article_id
    assert second.snapshot is not None
    assert first.snapshot is not None
    assert not second.snapshot_reused
    assert second.snapshot.normalized_text_hash == CHANGED_TEXT_HASH
    # A new snapshot is named by its article's canonical URL, and records the URL that answered.
    assert second.snapshot.canonical_url == RESOLVER_URL
    assert second.snapshot.retrieved_url == PUBLISHER_URL
    assert run(repository.list_snapshots(first.article.article_id)) == (second.snapshot, first.snapshot)
    assert run(repository.find_by_canonical_url(PUBLISHER_CANONICAL)) is None


def test_lookup_by_doi_after_rel_canonical_joins_a_link_that_names_no_identifier_to_its_work(
    repository: ArticleRepository,
) -> None:
    """Nothing before the fetch names the work; the page's same-site canonical carries its DOI."""
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))
    world.fetcher.add(SHARE_LINK, BODY)
    world.extractor.hints[SHARE_LINK] = UnverifiedMetadataHints(canonical_url=PUBLISHER_CANONICAL)

    shared = run(world.service.retrieve(SHARE_LINK))

    assert world.fetcher.requested_urls == [RESOLVER_URL, SHARE_LINK]
    assert shared.rel_canonical is not None
    assert shared.rel_canonical.rule is RelCanonicalRule.SAME_SITE
    assert shared.article.article_id == first.article.article_id
    assert shared.canonical_url == RESOLVER_URL
    assert shared.snapshot_reused
    assert shared.snapshot == first.snapshot
    assert run(repository.find_by_canonical_url(PUBLISHER_CANONICAL)) is None


def test_lookup_a_failure_of_the_second_url_is_recorded_on_the_one_article(
    repository: ArticleRepository,
) -> None:
    """Past the age a URL carrying the DOI is fetched and refused: the work's article records it."""
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))
    world.clock.advance(timedelta(hours=169))

    failed = run(world.service.retrieve(PUBLISHER_URL))

    assert failed.access_status is AccessStatus.NOT_FOUND
    assert failed.article.article_id == first.article.article_id
    assert failed.article.access_status is AccessStatus.NOT_FOUND
    assert failed.canonical_url == RESOLVER_URL
    assert run(repository.list_snapshots(first.article.article_id)) == (first.snapshot,)
    assert run(repository.find_by_canonical_url(PUBLISHER_CANONICAL)) is None


def test_lookup_never_takes_an_identifier_from_page_text(repository: ArticleRepository) -> None:
    """The page states the DOI in its text and in a cross-site canonical; neither is an identifier."""
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))
    citing_page = BODY + b"\n\nCite this work as doi:10.1234/grid.5678 (https://doi.org/10.1234/grid.5678)."
    world.fetcher.add(ARTICLE_URL, citing_page)
    world.extractor.hints[ARTICLE_URL] = UnverifiedMetadataHints(canonical_url=RESOLVER_URL)

    other = run(world.service.retrieve(ARTICLE_URL))

    assert other.rel_canonical is not None
    assert other.rel_canonical.rule is RelCanonicalRule.CROSS_SITE_REFUSED
    assert other.article.article_id != first.article.article_id
    assert other.article.canonical_url == ARTICLE_URL
    assert other.article.identifiers.is_empty
    assert run(repository.list_snapshots(first.article.article_id)) == (first.snapshot,)
    assert run(repository.list_by_identifier("doi", DOI)) == (first.article,)


def test_lookup_never_merges_user_supplied_text_into_another_article(repository: ArticleRepository) -> None:
    """Text a user supplied for a URL carrying the DOI stays on that URL's own article."""
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))

    supplied = run(
        world.service.ingest_user_text(
            source_url=PUBLISHER_URL,
            text="\n\n".join(CHANGED_PARAGRAPHS),
            attested=True,
            reported_access_status=AccessStatus.PAYWALLED,
        )
    )

    assert supplied.snapshot is not None
    assert supplied.article.article_id != first.article.article_id
    assert supplied.article.canonical_url == PUBLISHER_CANONICAL
    assert supplied.snapshot.article_id == supplied.article.article_id
    assert run(repository.list_snapshots(first.article.article_id)) == (first.snapshot,)
    with pytest.raises(NoUserSuppliedCopy):
        run(world.service.user_supplied_copy(RESOLVER_URL))

    # Retrieving that URL is answered from the publisher's snapshot; the user's copy stays where it is.
    again = run(world.service.retrieve(PUBLISHER_URL))
    assert not again.fetched
    assert again.article.article_id == first.article.article_id
    assert again.snapshot == first.snapshot
    assert run(repository.list_snapshots(supplied.article.article_id)) == (supplied.snapshot,)
    assert run(world.service.user_supplied_copy(PUBLISHER_URL)).snapshot == supplied.snapshot


def test_lookup_the_article_holding_a_retrieval_wins_over_one_a_search_registered(
    repository: ArticleRepository,
) -> None:
    """A search registered the work under the publisher's URL after it was read through the resolver."""
    world = build_world(articles=repository)
    world.fetcher.add(RESOLVER_URL, BODY)
    first = run(world.service.retrieve(RESOLVER_URL))
    registered = run(repository.save(discovery_article(1, PUBLISHER_CANONICAL, minutes=5)))

    again = run(world.service.retrieve(PUBLISHER_URL))

    assert world.fetcher.requested_urls == [RESOLVER_URL]
    assert again.article.article_id == first.article.article_id
    assert again.snapshot == first.snapshot
    assert run(repository.get(registered.article_id)) == registered
    assert run(repository.list_snapshots(registered.article_id)) == ()


def test_lookup_a_work_a_search_registered_under_two_urls_is_retrieved_into_one_article(
    repository: ArticleRepository,
) -> None:
    """The coach's Monday: one work in the results twice, cut from both links."""
    world = build_world(articles=repository)
    through_resolver = run(repository.save(discovery_article(1, RESOLVER_URL)))
    through_publisher = run(repository.save(discovery_article(2, PUBLISHER_CANONICAL, minutes=1)))
    world.fetcher.add(RESOLVER_URL, BODY)
    world.fetcher.add(PUBLISHER_URL, BODY)

    first = run(world.service.retrieve(RESOLVER_URL))
    second = run(world.service.retrieve(PUBLISHER_URL))

    # The first link fills the article registered under it, title and all ...
    assert first.article.article_id == through_resolver.article_id
    assert first.article.title == "Grid storage, two summers on"
    assert first.article.access_status is AccessStatus.ACCESSIBLE
    # ... and the second is answered from it, not fetched, though a search registered it apart.
    assert world.fetcher.requested_urls == [RESOLVER_URL]
    assert second.article.article_id == through_resolver.article_id
    assert second.snapshot == first.snapshot
    assert run(repository.get(through_publisher.article_id)) == through_publisher
    assert run(repository.list_snapshots(through_publisher.article_id)) == ()


def test_lookup_a_search_registered_article_is_filled_by_a_retrieval_through_another_url_carrying_its_doi(
    repository: ArticleRepository,
) -> None:
    world = build_world(articles=repository)
    registered = run(repository.save(discovery_article(1, PUBLISHER_CANONICAL)))
    world.fetcher.add(RESOLVER_URL, BODY)

    outcome = run(world.service.retrieve(RESOLVER_URL))

    assert outcome.article.article_id == registered.article_id
    assert outcome.canonical_url == PUBLISHER_CANONICAL
    assert outcome.snapshot is not None
    assert outcome.snapshot.canonical_url == PUBLISHER_CANONICAL
    assert outcome.snapshot.retrieved_url == RESOLVER_URL
    assert run(repository.find_by_canonical_url(RESOLVER_URL)) is None


def test_lookup_the_inputs_own_canonical_url_wins_over_another_article_carrying_its_doi(
    repository: ArticleRepository,
) -> None:
    """Two articles already hold retrievals of one work (stored before this task): the URL's own answers."""
    world = build_world(articles=repository)
    world.fetcher.add(PUBLISHER_URL, BODY)
    through_publisher = run(world.service.retrieve(PUBLISHER_URL))
    own = run(
        repository.save(
            discovery_article(9, RESOLVER_URL, minutes=-60).evolve(access_status=AccessStatus.ACCESSIBLE)
        )
    )
    own_snapshot = run(
        repository.save_snapshot(
            build_source_snapshot(
                snapshot_id=readable_id("SNAP", 9),
                article_id=own.article_id,
                owner_id=None,
                organization_id=None,
                canonical_url=RESOLVER_URL,
                retrieved_at=FAKE_EPOCH - timedelta(minutes=60),
            )
        )
    )
    world.clock.advance(timedelta(minutes=1))
    run(repository.save(own.evolve(updated_at=world.clock.now())))

    outcome = run(world.service.retrieve(RESOLVER_URL))

    assert world.fetcher.requested_urls == [PUBLISHER_URL]
    assert outcome.article.article_id == own.article_id
    assert outcome.snapshot == own_snapshot
    assert outcome.article.article_id != through_publisher.article.article_id


def test_lookup_a_deleted_article_is_not_answered_for_its_short_link(repository: ArticleRepository) -> None:
    """A removal deletes the article; its short link is then fetched afresh, never answered from it."""
    world = build_world(articles=repository)
    world.fetcher.add(SHORT_LINK, BODY)
    world.extractor.hints[SHORT_LINK] = UnverifiedMetadataHints(canonical_url=SHORT_LINK_CANONICAL)
    first = run(world.service.retrieve(SHORT_LINK))
    run(repository.delete(first.article.article_id))

    again = run(world.service.retrieve(SHORT_LINK))

    assert world.fetcher.requested_urls == [SHORT_LINK, SHORT_LINK]
    assert again.article.article_id != first.article.article_id
    with pytest.raises(NotFound):
        run(repository.get(first.article.article_id))


# --------------------------------------------------------------------------------------------
# ac4: user-supplied text
# --------------------------------------------------------------------------------------------

PAYWALLED_URL = "https://www.example-daily.com/2026/10/grid-storage?utm_source=twitter"
PAYWALLED_CANONICAL = "https://www.example-daily.com/2026/10/grid-storage"


def test_user_text_is_snapshotted_as_user_supplied_with_the_reported_status() -> None:
    world = build_world()

    outcome = run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL,
            text=TEXT,
            attested=True,
            reported_access_status=AccessStatus.PAYWALLED,
            title="Grid storage, two summers on",
        )
    )

    assert world.fetcher.requested_urls == []
    assert not outcome.fetched
    snapshot = outcome.snapshot
    assert snapshot is not None
    assert snapshot.provenance_mode is ProvenanceMode.USER_SUPPLIED
    assert snapshot.access_status is AccessStatus.PAYWALLED
    assert snapshot.sha256 == sha256(BODY)
    assert snapshot.normalized_text_hash == sha256(TEXT.encode("utf-8"))
    assert snapshot.extractor_version == USER_TEXT_EXTRACTOR_VERSION == "user-supplied-text-1"
    assert snapshot.content_type == USER_TEXT_CONTENT_TYPE == "text/plain; charset=utf-8"
    assert snapshot.canonical_url == PAYWALLED_CANONICAL
    assert outcome.access_status is AccessStatus.PAYWALLED
    assert outcome.article.canonical_url == PAYWALLED_CANONICAL
    assert outcome.article.access_status is AccessStatus.PAYWALLED
    assert outcome.article.title == "Grid storage, two summers on"
    assert run(world.articles.list_snapshots(outcome.article.article_id)) == (snapshot,)


def test_user_text_without_the_attestation_stores_nothing() -> None:
    world = build_world()
    with pytest.raises(UserTextNotAttested):
        run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT, attested=False))
    assert run(world.articles.find_by_canonical_url(PAYWALLED_CANONICAL)) is None
    assert world.blobs.stored_keys() == frozenset()


def test_user_text_with_a_truthy_attestation_that_is_not_true_stores_nothing() -> None:
    world = build_world()
    with pytest.raises(UserTextNotAttested):
        run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT, attested="yes"))  # type: ignore[arg-type]
    assert world.blobs.stored_keys() == frozenset()


@pytest.mark.parametrize("source_url", ["", "   ", "not a url", "mailto:editor@example.org"])
def test_user_text_without_a_source_url_stores_nothing(source_url: str) -> None:
    world = build_world()
    with pytest.raises(InvalidSourceUrl):
        run(world.service.ingest_user_text(source_url=source_url, text=TEXT, attested=True))
    assert world.blobs.stored_keys() == frozenset()


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        pytest.param("  \n\n \t", "the text is blank", id="blank"),
        pytest.param(
            SHORT_BODY.decode(), "the text is under the 500-character minimum for an article", id="short"
        ),
        pytest.param(TEXT + "x" * 1000, "the text is 1551 bytes, over the 1500-byte limit", id="too-large"),
        pytest.param(
            TEXT + "\ud800", "the text is not valid Unicode (it has a lone surrogate)", id="lone-surrogate"
        ),
    ],
)
def test_user_text_quality_gates_store_nothing(text: str, reason: str) -> None:
    world = build_world(max_user_text_bytes=1500)
    with pytest.raises(UserTextRejected) as refused:
        run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=text, attested=True))
    assert refused.value.reason == reason
    assert run(world.articles.find_by_canonical_url(PAYWALLED_CANONICAL)) is None
    assert world.blobs.stored_keys() == frozenset()


def test_user_text_attaches_to_the_article_a_paywalled_retrieval_recorded() -> None:
    world = build_world()
    world.fetcher.add(PAYWALLED_URL, b"<html>Subscribe</html>", status_code=402)
    refused = run(world.service.retrieve(PAYWALLED_URL))

    supplied = run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT, attested=True))

    assert supplied.article.article_id == refused.article.article_id
    # The platform measured PAYWALLED; a report does not overwrite it.
    assert supplied.article.access_status is AccessStatus.PAYWALLED
    assert supplied.snapshot is not None
    assert supplied.snapshot.access_status is AccessStatus.UNKNOWN
    assert supplied.snapshot.provenance_mode is ProvenanceMode.USER_SUPPLIED


def test_user_text_supplied_twice_reuses_its_snapshot() -> None:
    world = build_world()
    first = run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT, attested=True))
    second = run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT + "\n", attested=True))
    assert second.snapshot == first.snapshot
    assert second.snapshot_reused
    changed = run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL, text="\n\n".join(CHANGED_PARAGRAPHS), attested=True
        )
    )
    assert changed.snapshot != first.snapshot
    assert not changed.snapshot_reused


def test_user_text_supplied_again_with_no_reported_status_reuses_the_copy_and_its_status() -> None:
    """A snapshot is immutable, so its reported status is part of the copy (v1-e04-t09), as its stated
    cite is: no report keeps the newest copy's, the same one reuses it, another makes a new copy."""
    world = build_world()
    paywalled = AccessStatus.PAYWALLED
    first = run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL, text=TEXT, attested=True, reported_access_status=paywalled
        )
    )
    unstated = run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT, attested=True))
    same = run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL, text=TEXT, attested=True, reported_access_status=paywalled
        )
    )

    for again in (unstated, same):
        assert again.snapshot == first.snapshot
        assert again.snapshot_reused
        assert again.access_status is paywalled


def test_user_text_supplied_again_with_another_reported_status_is_a_new_copy_holding_it() -> None:
    world = build_world()
    first = run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=TEXT, attested=True))
    world.clock.advance(timedelta(hours=1))

    again = run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL, text=TEXT, attested=True, reported_access_status=AccessStatus.NOT_FOUND
        )
    )

    assert first.snapshot is not None and first.snapshot.access_status is AccessStatus.UNKNOWN
    assert again.snapshot is not None and again.snapshot != first.snapshot
    assert not again.snapshot_reused
    assert (again.snapshot.access_status, again.snapshot.provenance_mode) == (
        AccessStatus.NOT_FOUND,
        ProvenanceMode.USER_SUPPLIED,
    )
    assert again.access_status is AccessStatus.NOT_FOUND
    assert again.article.access_status is AccessStatus.UNKNOWN, "a report sets the article's only on creation"
    newest = run(world.service.user_supplied_copy(PAYWALLED_URL))
    assert newest.snapshot == again.snapshot


def test_user_text_stays_distinguishable_from_the_publisher_snapshot() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    readable = run(world.service.retrieve(ARTICLE_URL))
    supplied = run(world.service.ingest_user_text(source_url=ARTICLE_URL, text=TEXT, attested=True))

    again = run(world.service.retrieve(ARTICLE_URL))

    # The same text, but two snapshots: one the publisher served, one a user supplied.
    assert supplied.snapshot is not None
    assert readable.snapshot is not None
    assert supplied.snapshot.snapshot_id != readable.snapshot.snapshot_id
    assert supplied.snapshot.normalized_text_hash == readable.snapshot.normalized_text_hash
    assert supplied.snapshot.provenance_mode is ProvenanceMode.USER_SUPPLIED
    # A retrieval answers with the publisher's snapshot, never the user's.
    assert again.snapshot == readable.snapshot
    assert again.snapshot is not None
    assert again.snapshot.provenance_mode is ProvenanceMode.PUBLISHER_RETRIEVED


# --------------------------------------------------------------------------------------------
# The stored user-supplied copy `cut --from-paste` cuts from (v1-e06-t08)
# --------------------------------------------------------------------------------------------


def test_a_stored_user_copy_is_answered_as_stored_and_nothing_is_fetched() -> None:
    world = build_world()
    supplied = run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL, text=TEXT, attested=True, reported_access_status=AccessStatus.PAYWALLED
        )
    )

    outcome = run(world.service.user_supplied_copy(PAYWALLED_URL))

    assert world.fetcher.requested_urls == []
    assert (outcome.fetched, outcome.snapshot_reused, outcome.decision) == (False, True, None)
    assert outcome.snapshot == supplied.snapshot
    assert outcome.snapshot is not None and outcome.snapshot.provenance_mode is ProvenanceMode.USER_SUPPLIED
    assert outcome.access_status is AccessStatus.PAYWALLED, "the status is the user's report, kept as given"
    assert (outcome.requested_url, outcome.canonical_url) == (PAYWALLED_URL, PAYWALLED_CANONICAL)
    assert (outcome.fetch_url, outcome.final_url) == (None, None)
    assert outcome.article == supplied.article


def test_the_newest_user_copy_answers_and_never_the_publishers_snapshot() -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    run(world.service.retrieve(ARTICLE_URL))
    run(world.service.ingest_user_text(source_url=ARTICLE_URL, text=TEXT, attested=True))
    world.clock.advance(timedelta(hours=1))
    changed = run(
        world.service.ingest_user_text(
            source_url=ARTICLE_URL, text="\n\n".join(CHANGED_PARAGRAPHS), attested=True
        )
    )
    world.clock.advance(timedelta(hours=1))
    run(world.service.retrieve(ARTICLE_URL, refresh=True))

    outcome = run(world.service.user_supplied_copy(ARTICLE_URL))

    assert world.fetcher.requested_urls == [ARTICLE_URL, ARTICLE_URL], "only the two retrievals fetched"
    assert outcome.snapshot == changed.snapshot
    assert outcome.snapshot is not None and outcome.snapshot.normalized_text_hash == CHANGED_TEXT_HASH


@pytest.mark.parametrize("stored", ["nothing", "only the publisher's snapshot"])
def test_no_stored_user_copy_is_refused_and_nothing_is_fetched(stored: str) -> None:
    world = build_world()
    if stored == "only the publisher's snapshot":
        world.fetcher.add(ARTICLE_URL, BODY)
        run(world.service.retrieve(ARTICLE_URL))
    requested = list(world.fetcher.requested_urls)

    with pytest.raises(NoUserSuppliedCopy) as refused:
        run(world.service.user_supplied_copy(ARTICLE_URL))

    assert (refused.value.url, refused.value.canonical_url) == (ARTICLE_URL, ARTICLE_URL)
    assert error_code_of(refused.value) == "NO_USER_SUPPLIED_COPY"
    assert world.fetcher.requested_urls == requested


def test_a_user_copy_asked_for_by_a_string_that_is_not_a_source_url_is_refused() -> None:
    world = build_world()
    with pytest.raises(InvalidSourceUrl):
        run(world.service.user_supplied_copy("not a url"))
    assert world.fetcher.requested_urls == []


# --------------------------------------------------------------------------------------------
# ac5: one structured log event per outcome, with no page content
# --------------------------------------------------------------------------------------------

LOG_FIELDS = (
    "correlation_id",
    "canonical_url",
    "access_status",
    "elapsed_ms",
    "fetched",
    "snapshot_id",
    "snapshot_reused",
    "provenance_mode",
    "reason",
    "rules_version",
)


def events(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.name == article_service_module.__name__]


def extras(record: logging.LogRecord) -> dict[str, object]:
    """The event's structured fields, as `extra=` set them."""
    return {field: record.__dict__[field] for field in LOG_FIELDS}


def assert_no_page_text(record: logging.LogRecord) -> None:
    rendered = [record.getMessage(), *(str(value) for value in extras(record).values())]
    assert not any(SENTINEL in value for value in rendered)
    assert not any(PARAGRAPHS[0][:40] in value for value in rendered)


def test_log_event_for_a_readable_page(caplog: pytest.LogCaptureFixture) -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, SENTINEL_BODY)
    with caplog.at_level(logging.INFO, logger=article_service_module.__name__):
        outcome = run(world.service.retrieve(ARTICLE_URL, correlation_id="req-7f3a"))

    [record] = events(caplog)
    assert record.getMessage() == "article retrieval"
    assert outcome.snapshot is not None
    expected = {
        "correlation_id": "req-7f3a",
        "canonical_url": ARTICLE_URL,
        "access_status": "ACCESSIBLE",
        "elapsed_ms": 250.0,
        "fetched": True,
        "snapshot_id": outcome.snapshot.snapshot_id,
        "snapshot_reused": False,
        "provenance_mode": "PUBLISHER_RETRIEVED",
        "reason": "The text was extracted: 94 words",
        "rules_version": "paywall_rules.v1",
    }
    assert extras(record) == expected
    assert outcome.elapsed_ms == 250.0
    assert_no_page_text(record)


@pytest.mark.parametrize(
    "name", ["metered-page-with-the-whole-text", "bot-challenge", "not-found", "encrypted-pdf"]
)
def test_log_event_for_a_refusal(name: str, caplog: pytest.LogCaptureFixture) -> None:
    case, expected_status, _ = FAILURES[name]
    world = build_world()
    register_failure(world, case)
    with caplog.at_level(logging.INFO, logger=article_service_module.__name__):
        outcome = run(world.service.retrieve(ARTICLE_URL, correlation_id="req-0001"))

    [record] = events(caplog)
    assert extras(record)["correlation_id"] == "req-0001"
    assert extras(record)["canonical_url"] == ARTICLE_URL
    assert extras(record)["access_status"] == expected_status.value
    assert extras(record)["elapsed_ms"] == 250.0
    assert extras(record)["snapshot_id"] is None
    assert extras(record)["reason"] == outcome.reason
    assert extras(record)["rules_version"] == "paywall_rules.v1"
    assert_no_page_text(record)


def test_log_event_for_a_stored_snapshot_and_for_user_text(caplog: pytest.LogCaptureFixture) -> None:
    world = build_world()
    world.fetcher.add(ARTICLE_URL, BODY)
    run(world.service.retrieve(ARTICLE_URL))
    supplied = "\n\n".join(SENTINEL_PARAGRAPHS)
    with caplog.at_level(logging.INFO, logger=article_service_module.__name__):
        reused = run(world.service.retrieve(ARTICLE_URL))
        ingested = run(world.service.ingest_user_text(source_url=PAYWALLED_URL, text=supplied, attested=True))

    stored_event, user_event = events(caplog)
    assert stored_event.getMessage() == "article retrieval"
    assert extras(stored_event)["fetched"] is False
    assert extras(stored_event)["snapshot_reused"] is True
    assert extras(stored_event)["elapsed_ms"] == 0.0
    assert extras(stored_event)["correlation_id"] == reused.correlation_id
    assert user_event.getMessage() == "user text ingested"
    assert extras(user_event)["provenance_mode"] == "USER_SUPPLIED"
    assert extras(user_event)["canonical_url"] == PAYWALLED_CANONICAL
    assert extras(user_event)["access_status"] == "UNKNOWN"
    assert extras(user_event)["correlation_id"] == ingested.correlation_id
    assert ingested.correlation_id != reused.correlation_id
    assert_no_page_text(stored_event)
    assert_no_page_text(user_event)


# --------------------------------------------------------------------------------------------
# The constraint: ports only
# --------------------------------------------------------------------------------------------

FORBIDDEN_MODULES = frozenset(
    {
        "httpx",
        "trafilatura",
        "readability",
        "pypdf",
        "lxml",
        "os",
        "pathlib",
        "shutil",
        "io",
        "tempfile",
        "boto3",
    }
)


def test_the_service_imports_no_http_extraction_or_filesystem_code() -> None:
    tree = ast.parse(inspect.getsource(article_service_module))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module.split(".")[0])
    called = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }

    assert imported & FORBIDDEN_MODULES == set()
    assert "debate_core" in imported
    assert "open" not in called


# --------------------------------------------------------------------------------------------
# Stated cite fields stored with a user's copy (v1-e06-t12, the PM's ruling of 2026-11-02)
# --------------------------------------------------------------------------------------------

STATED = Citation(
    authors=CitationField[tuple[str, ...]](
        value=("Ilse Marchetti", "Kwame Osei-Barlow"),
        source=CitationFieldSource.HEURISTIC,
        raw="Ilse Marchetti; Kwame Osei-Barlow",
    ),
    title=CitationField[str](value="Grid Storage, Two Summers On", source=CitationFieldSource.HEURISTIC),
)
OTHER_STATED = Citation(
    publication=CitationField[str](value="The Storage Ledger", source=CitationFieldSource.HEURISTIC)
)


def store(world: World, *, text: str = TEXT, stated: Citation | None = None) -> RetrievalOutcome:
    return run(
        world.service.ingest_user_text(
            source_url=PAYWALLED_URL, text=text, attested=True, stated_citation=stated
        )
    )


def test_user_text_with_a_stated_cite_is_snapshotted_with_it() -> None:
    world = build_world()

    outcome = store(world, stated=STATED)

    assert outcome.snapshot is not None
    assert outcome.snapshot.stated_citation == STATED
    assert run(world.articles.list_snapshots(outcome.article.article_id)) == (outcome.snapshot,)


def test_user_text_stored_again_with_no_stated_cite_reuses_the_newest_copy_and_its_fields() -> None:
    world = build_world()
    first = store(world, stated=STATED)

    again = store(world, stated=None)

    assert (again.snapshot, again.snapshot_reused) == (first.snapshot, True)
    assert again.snapshot is not None and again.snapshot.stated_citation == STATED


def test_user_text_stored_again_with_the_same_stated_cite_reuses_the_copy() -> None:
    world = build_world()
    first = store(world, stated=STATED)

    again = store(world, stated=STATED)

    assert (again.snapshot, again.snapshot_reused) == (first.snapshot, True)
    assert len(run(world.articles.list_snapshots(first.article.article_id))) == 1


def test_user_text_stored_again_with_another_stated_cite_is_a_new_copy_holding_exactly_it() -> None:
    world = build_world()
    first = store(world, stated=STATED)
    world.clock.advance(timedelta(minutes=1))

    again = store(world, stated=OTHER_STATED)

    assert again.snapshot is not None and first.snapshot is not None
    assert not again.snapshot_reused
    assert again.snapshot.snapshot_id != first.snapshot.snapshot_id
    assert again.snapshot.stated_citation == OTHER_STATED, "nothing is merged from the older copy"
    assert again.snapshot.normalized_text_hash == first.snapshot.normalized_text_hash
    newest = run(world.service.user_supplied_copy(PAYWALLED_URL)).snapshot
    assert newest == again.snapshot
    assert run(world.articles.get_snapshot(first.snapshot.snapshot_id)) == first.snapshot, "unchanged"


def test_changed_user_text_with_no_stated_cite_is_a_new_copy_with_none() -> None:
    world = build_world()
    store(world, stated=STATED)
    world.clock.advance(timedelta(minutes=1))

    changed = store(world, text="\n\n".join(CHANGED_PARAGRAPHS))

    assert changed.snapshot is not None
    assert not changed.snapshot_reused
    assert changed.snapshot.stated_citation is None
