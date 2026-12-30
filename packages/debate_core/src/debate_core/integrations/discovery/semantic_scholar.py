"""Semantic Scholar, scholarly discovery by relevance search (v1-e07-t04, kept in v1-e07-t25).

:class:`SemanticScholarProvider` asks the Academic Graph API's paper search for a query and maps each
paper to a :class:`~debate_core.domain.discovery.CandidateResult`. It is a plain adapter: the registry
wraps it in :class:`~debate_core.integrations.discovery.resilience.ResilientProvider`, which times it,
benches it after repeated failures and holds it through a rate limit. It searches only: it follows no
citation and downloads no PDF.

**The request** is one `GET /graph/v1/paper/search` (:func:`paper_search_parameters`): `query=` the
query, `publicationDateOrYear=` the date window as `<start>:<end>` with either end open, `limit=` the
results wanted, at most :data:`MAX_PER_REQUEST` (the endpoint's own limit, so a query asks for at
most 100 even when `max_results` allows 200), and `fields=` :data:`REQUESTED_FIELDS`. The
documentation says the search takes plain text only and that "hyphenated query terms yield no
matches", so a hyphen is sent as a space (:func:`searchable_query`). This and the answer's shape
(`total`, `offset`, `next`, `data`) are from the OpenAPI description behind
api.semanticscholar.org/api-docs/graph, read 2026-11-09.

**Relevance search, not bulk search** (the PM's ruling of 2026-12-03 on v1-e07-t25, on Semantic
Scholar's documentation read 2026-12-02). The tutorial recommends `/paper/search/bulk` "in most cases"
because relevance search is "more resource intensive" for Semantic Scholar. The adapter stays on
relevance search for two reasons. First, bulk search returns papers "without search relevance": its
only sorts are `paperId` (the default, an opaque id), `publicationDate` and `citationCount`. So the
first `max_results` papers it hands the rank stage would be the newest or the most cited papers holding
every term, not the most relevant. Second, a key's one request a second is "across all endpoints", so
bulk search saves no request at this pace. Joining an expanded search's queries into one bulk request
(its `|`) would change the ranking, and is not done. A keyed comparison of the two was refused by
Semantic Scholar at its first request on 2026-12-03, so the ruling rests on the documentation.

**The key.** When `providers.semantic_scholar_api_key` is set it is sent as the `x-api-key` header,
never in a URL, so httpx's request log line never carries it. The constructor still registers it
with :func:`~debate_core.integrations.discovery.redaction.protect_logs`, and no message this module
writes names it.

**HTTPS only** (v1-e07-t26). On 2026-11-12 Semantic Scholar's HTTPS endpoint answered keyed requests
with the unauthenticated `429` while plain HTTP answered them, and v1-e07-t20 added a person's own opt-in
to ask over HTTP, sending the key unencrypted. HTTPS answered keyed requests again on 2026-12-02 (the
keyed smoke through the CLI, on v1.1.0-dev.445), so the opt-in is removed: :data:`PAPER_SEARCH_URL` is
the only address this module asks, and `providers.semantic_scholar_insecure_http`, wherever it is still
set, is refused at load with the cure
(:data:`~debate_core.application.settings.REMOVED_SETTINGS`). No redirect is followed, so a redirect to
plain HTTP is refused like any other and the key never travels unencrypted.

**Without a key Semantic Scholar is not configured** (v1-e07-t20, the PM's amendment of 2026-11-11).
On the operator's keyless smoke of that day the shared pool refused every request with `429`, the
first included, so it is not usable for the team. :func:`semantic_scholar_factory` raises
:class:`~debate_core.integrations.discovery.registry.ProviderNotConfigured` when no key is set
(unset, empty or spaces), and the registry records Semantic Scholar as not configured, with
:func:`missing_key_reason`, instead of building it: a search names it with its cure and, when settings
enabled it and the search did not name it, does not count it as partial (v1-e07-t15). The adapter
itself still takes `api_key=None` and then sends no header, but no factory builds it so.

**The pace** (PM rulings of 2026-11-09, 2026-12-03 on v1-e07-t25 and 2026-12-29 on v1-e43-t12). Semantic
Scholar's API page (semanticscholar.org/product/api, read by the PM 2026-11-09 and again 2026-12-02)
gives a key 1 request a second on all endpoints, and keyless callers one shared pool of 1,000 a second
among all of them, which may be throttled under heavy use; it publishes no stricter figure for one
keyless caller. The pacer spaces sends on this machine's clock, so two requests sent exactly a second
apart can reach Semantic Scholar less than a second apart when the first one's trip is the slower. On a
key that is a 429 caused by timing alone, and the API licence (§5.1) allows a key that exceeds its rate
to be suspended. So v1-e07-t25 kept one request every 1.1 seconds. In the coach's five saved finds that
pace still had 4 of 6 requests refused, and in the operator's check of 2026-12-29 2 of 3, against 2 of 6 sent
2 seconds apart. So the adapter keeps one request every 2 seconds, one at a time, with a key and
without (:data:`KEYED_PACE`, :data:`KEYLESS_PACE`). Those are few requests, one refusal at 2 seconds was a
round's first request, and all four had the message for callers without a key, so why Semantic Scholar
refuses is still open. The pace runs on the shared
:class:`~debate_core.integrations.discovery.pace.Pacer` of v1-e07-t10. A query waits for its turn
only while its answer could still come before the search ends: until
`providers.search_deadline_seconds` less the reserve, Crossref's rule
(:class:`~debate_core.integrations.discovery.pace.AnswerTimes`). A query still waiting then is
never sent. It is answered at its deadline with no results, marked partial, and an error naming the
pace and, without a key, what a key would and would not do. The wrapper hears from the pacer that
it was never sent and counts it "not asked", neither a failure nor a latency sample. A query whose
turn comes while the wrapper holds Semantic Scholar after a first 429 waits the hold out (v1-e08-t32); one
whose turn comes after two in a row, or after its breaker has opened, is
refused at its turn and never sent (v1-e07-t22): on 2026-11-11 every keyless request was answered 429
and the queries behind the first were sent anyway.

**A second try** (v1-e43-t12). The wrapper asks a query answered 429 once more, last in line, because this
adapter says so (:attr:`SemanticScholarProvider.second_try_within_seconds`).

**Refusals** go through :func:`~debate_core.integrations.discovery.http_failures.provider_error_for_status`:
a `429` is :class:`~debate_core.application.errors.ProviderRateLimited`, held for its `Retry-After`
when one is sent and for the wrapper's exponential backoff when not (v1-e07-t22), and its message says
what the request was sent beside, which limits the answer stated and whether it was the message for callers
without a key (:func:`~debate_core.integrations.discovery.http_failures.rate_limit_facts`); a `403` (a key
Semantic Scholar refuses) or any other `4xx` is a refusal; a `3xx` is a refusal naming only the host
it points to. None of those is asked again.

**The mapping** (:func:`candidate_from_paper`):

* **the ids**: the paper id is the record id and `identifiers.semantic_scholar_id`; of `externalIds`,
  the `DOI` (normalized by :class:`~debate_core.domain.article.ArticleIdentifiers`, dropped if it is
  not a DOI), `ArXiv` and `PubMed` (digits only) are kept, and the rest (`MAG`, `DBLP`, `ACL`,
  `PubMedCentral`, `CorpusId`) are not;
* **the URL** is the DOI resolver's when there is a DOI, as for OpenAlex and Crossref, and the
  paper's Semantic Scholar page otherwise;
* **the date** is `publicationDate` to the day when it is a real `YYYY-MM-DD` date, otherwise the
  `year` at year precision, never an invented day
  (:class:`~debate_core.domain.discovery.DatePrecision`);
* **the type** is a :class:`~debate_core.domain.enums.SourceType` by
  :data:`SOURCE_TYPE_BY_PUBLICATION_TYPE` (:func:`source_type_for`);
* **open access** is `isOpenAccess` as stated, and the open copy is `openAccessPdf.url` when it is
  an absolute http(s) URL (Semantic Scholar sends an empty one for an open paper it knows no PDF
  for);
* **the abstract** is a snippet for discovery only: card evidence comes from a stored snapshot,
  never from here;
* `citationCount` is the citation count. `influentialCitationCount` is asked for, as the spec lists
  it, but `CandidateResult` has no field for it, so it is read nowhere.

Titles, names, venues and abstracts lose their extra whitespace. A paper with no title or no paper
id is not a candidate and is skipped; any other field in a shape this module does not read is left
empty rather than failing the search.
"""

from __future__ import annotations

import asyncio
import re
import time
from collections.abc import Callable, Mapping
from datetime import UTC, date, datetime
from http.cookiejar import CookieJar, DefaultCookiePolicy
from types import MappingProxyType
from typing import Any, Final, cast
from urllib.parse import quote, urlsplit

import httpx
from pydantic import SecretStr, ValidationError

from debate_core.application.errors import ProviderUnavailable
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import HttpSettings, ProviderSettings
from debate_core.application.skipped_queries import NOT_ASKED_REASON
from debate_core.domain.article import ArticleIdentifiers
from debate_core.domain.discovery import CandidateResult, DatePrecision, ProviderQuery, ProviderResponse
from debate_core.domain.enums import SourceType
from debate_core.integrations.discovery.http_failures import (
    provider_error_for_status,
    rate_limit_facts,
    redirect_failure,
)
from debate_core.integrations.discovery.pace import AnswerTimes, Pace, Pacer, Sleep
from debate_core.integrations.discovery.redaction import logger, protect_logs
from debate_core.integrations.discovery.registry import ProviderNotConfigured

__all__ = [
    "API_KEY_HEADER",
    "KEYED_PACE",
    "KEYLESS_PACE",
    "MAX_PER_REQUEST",
    "PAPER_SEARCH_URL",
    "PROVIDER_NAME",
    "REQUESTED_FIELDS",
    "SOURCE_TYPE_BY_PUBLICATION_TYPE",
    "SEMANTIC_SCHOLAR_KEY_VARIABLE",
    "SemanticScholarProvider",
    "candidate_from_paper",
    "missing_key_reason",
    "paper_search_parameters",
    "searchable_query",
    "semantic_scholar_factory",
    "source_type_for",
]

PROVIDER_NAME: Final = "semantic_scholar"
"""The name settings enable this provider by, and every result carries."""

PAPER_SEARCH_URL: Final = "https://api.semanticscholar.org/graph/v1/paper/search"
"""The relevance search endpoint (not `/paper/search/bulk`)."""

PAPER_PAGE_URL: Final = "https://www.semanticscholar.org/paper/"
"""A paper's page on Semantic Scholar's site, before its paper id."""

REQUESTED_FIELDS: Final = (
    "title",
    "authors",
    "year",
    "publicationDate",
    "venue",
    "externalIds",
    "citationCount",
    "influentialCitationCount",
    "isOpenAccess",
    "openAccessPdf",
    "publicationTypes",
    "abstract",
)
"""The spec's fields list; `paperId` comes back whatever is asked."""

MAX_PER_REQUEST: Final = 100
"""The documented most `limit=` may ask for."""

API_KEY_HEADER: Final = "x-api-key"
"""The header a key travels in."""

SEMANTIC_SCHOLAR_KEY_VARIABLE: Final = "DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY"
"""The environment variable that sets `providers.semantic_scholar_api_key`."""

# semanticscholar.org/product/api, read by the PM 2026-11-09 and again 2026-12-02: an API key's
# introductory rate is 1 request a second on all endpoints; unauthenticated callers share 1,000 a
# second among all of them and may be throttled further, with no stricter per-caller figure published
# (PM ruling 1). Two seconds, half that rate, is the PM's ruling of 2026-12-29 on v1-e43-t12.
KEYED_PACE: Final = Pace(requests=1, interval_seconds=2.0, concurrency=1)
"""One request every 2 seconds, one at a time: half a key's one a second.

At 1.1 seconds more than half of the requests seen were refused, at 2 seconds a third, on few requests
(the module's docstring has the counts).
"""

KEYLESS_WORDS: Final = "apply for a key"
"""What Semantic Scholar's 429 says, in lower case, to a caller it did not recognise a key from."""

KEYLESS_PACE: Final = Pace(requests=1, interval_seconds=2.0, concurrency=1)
"""The same without a key: the shared pool publishes no per-caller figure, so the keyed one is kept."""

SOURCE_TYPE_BY_PUBLICATION_TYPE: Final[Mapping[str, SourceType]] = MappingProxyType(
    {
        "review": SourceType.SCHOLARLY,
        "journalarticle": SourceType.SCHOLARLY,
        "casereport": SourceType.SCHOLARLY,
        "clinicaltrial": SourceType.SCHOLARLY,
        "conference": SourceType.SCHOLARLY,
        "editorial": SourceType.SCHOLARLY,
        "lettersandcomments": SourceType.SCHOLARLY,
        "metaanalysis": SourceType.SCHOLARLY,
        "study": SourceType.SCHOLARLY,
        "book": SourceType.SCHOLARLY,
        "booksection": SourceType.SCHOLARLY,
        "news": SourceType.NEWS,
        "dataset": SourceType.OTHER,
    }
)
"""The thirteen documented `publicationTypes` (the search's filter list), keyed without spaces or case.

The documentation spells the filter's `JournalArticle` as `Journal Article` in the field's example,
so both spellings are read. A paper is scholarly when any of its types is; otherwise news when any
is; otherwise other, a dataset or a type added later. A paper with no type at all is scholarly,
because Semantic Scholar indexes papers and leaves many untyped.
"""

_DAY: Final = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_HYPHENS: Final = re.compile(r"-+")


def source_type_for(publication_types: object) -> SourceType:
    """The source type for a paper's `publicationTypes`: :data:`SOURCE_TYPE_BY_PUBLICATION_TYPE`'s rule."""
    named = [publication_types] if isinstance(publication_types, str) else publication_types
    if not isinstance(named, list):
        return SourceType.SCHOLARLY
    kinds = [
        SOURCE_TYPE_BY_PUBLICATION_TYPE.get("".join(entry.split()).lower(), SourceType.OTHER)
        for entry in cast(list[object], named)
        if isinstance(entry, str) and entry.strip()
    ]
    if not kinds:
        return SourceType.SCHOLARLY
    for kind in (SourceType.SCHOLARLY, SourceType.NEWS):
        if kind in kinds:
            return kind
    return SourceType.OTHER


# --------------------------------------------------------------------------------------------
# Mapping a paper
# --------------------------------------------------------------------------------------------


def candidate_from_paper(paper: Mapping[str, Any]) -> CandidateResult | None:
    """One paper as a candidate; `None` for a paper with no title or no paper id."""
    paper_id = _text(paper.get("paperId"))
    title = _text(paper.get("title"))
    if paper_id is None or title is None:
        return None
    ids = _mapping(paper.get("externalIds"))
    doi = _doi(ids.get("DOI"))
    published_at, precision = _publication_date(paper.get("publicationDate"), paper.get("year"))
    pdf = _mapping(paper.get("openAccessPdf"))
    is_open = paper.get("isOpenAccess")
    return CandidateResult(
        provider=PROVIDER_NAME,
        provider_record_id=paper_id,
        title=title,
        url=f"https://doi.org/{doi}" if doi else PAPER_PAGE_URL + quote(paper_id, safe=""),
        identifiers=ArticleIdentifiers(
            doi=doi,
            arxiv_id=_text(ids.get("ArXiv")),
            pmid=_pmid(ids.get("PubMed")),
            semantic_scholar_id=paper_id,
        ),
        source_type=source_type_for(paper.get("publicationTypes")),
        authors=_author_names(paper.get("authors")),
        publication=_text(paper.get("venue")),
        published_at=published_at,
        date_precision=precision,
        snippet=_text(paper.get("abstract")),
        open_access_url=_http_url(pdf.get("url")),
        open_access=is_open if isinstance(is_open, bool) else None,
        citation_count=_citation_count(paper.get("citationCount")),
    )


def _doi(value: object) -> str | None:
    """The bare lowercase DOI, by ArticleIdentifiers' rule; `None` when it is missing or not a DOI."""
    if not isinstance(value, str):
        return None
    try:
        return ArticleIdentifiers(doi=value).doi
    except ValidationError:
        return None


def _pmid(value: object) -> str | None:
    text = _text(value)
    return text if text is not None and text.isascii() and text.isdigit() else None


def _publication_date(stated: object, year: object) -> tuple[datetime | None, DatePrecision | None]:
    """`publicationDate` to the day when it is a real date; otherwise `year` at year precision."""
    matched = _DAY.fullmatch(stated) if isinstance(stated, str) else None
    if matched is not None:
        try:
            day = date(int(matched.group(1)), int(matched.group(2)), int(matched.group(3)))
        except ValueError:
            day = None
        if day is not None:
            return datetime(day.year, day.month, day.day, tzinfo=UTC), DatePrecision.DAY
    if isinstance(year, int) and not isinstance(year, bool) and 1 <= year <= 9999:
        return datetime(year, 1, 1, tzinfo=UTC), DatePrecision.YEAR
    return None, None


def _author_names(authors: object) -> tuple[str, ...]:
    if not isinstance(authors, list):
        return ()
    names = (_text(_mapping(author).get("name")) for author in cast(list[object], authors))
    return tuple(name for name in names if name is not None)


def _citation_count(value: object) -> int | None:
    """`citationCount` when it is a non-negative integer; anything else is unknown."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _http_url(value: object) -> str | None:
    """`value` when it is a URL `CandidateResult` accepts: absolute http(s), with a host, no spaces."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or any(character.isspace() for character in text):
        return None
    parts = urlsplit(text)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return None
    return text


def _text(value: object) -> str | None:
    """A string with its whitespace runs made single spaces; `None` for anything else or nothing left."""
    if not isinstance(value, str):
        return None
    return " ".join(value.split()) or None


def _mapping(value: object) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], value) if isinstance(value, Mapping) else {}


# --------------------------------------------------------------------------------------------
# The request
# --------------------------------------------------------------------------------------------


def searchable_query(text: str) -> str:
    """`text` with each hyphen a space and whitespace runs single spaces; `text` if nothing is left."""
    return " ".join(_HYPHENS.sub(" ", text).split()) or text


def paper_search_parameters(query: ProviderQuery) -> dict[str, str]:
    """The `/paper/search` query parameters for `query`, in a fixed order."""
    parameters = {"query": searchable_query(query.query)}
    since, until = query.filters.since, query.filters.until
    if since is not None or until is not None:
        start = since.date().isoformat() if since is not None else ""
        end = until.date().isoformat() if until is not None else ""
        parameters["publicationDateOrYear"] = f"{start}:{end}"
    parameters["limit"] = str(min(query.filters.max_results, MAX_PER_REQUEST))
    parameters["fields"] = ",".join(REQUESTED_FIELDS)
    return parameters


def _rate_phrase(pace: Pace) -> str:
    """`1 query a second`, `3 queries a second`, `1 query every 2 seconds`."""
    noun = "query" if pace.requests == 1 else "queries"
    every = "a second" if pace.interval_seconds == 1 else f"every {pace.interval_seconds:g} seconds"
    return f"{pace.requests} {noun} {every}"


# --------------------------------------------------------------------------------------------
# The adapter
# --------------------------------------------------------------------------------------------


class SemanticScholarProvider:
    """Searches Semantic Scholar's papers; a :class:`~debate_core.application.ports.providers.SearchProvider`.

    Sends at most one request per call, at its pace: the wrapper decides what happens after a failure.
    Owns `client`; close it with :meth:`aclose`.
    """

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        api_key: SecretStr | None,
        timeout_seconds: float,
        search_deadline_seconds: float,
        clock: Clock,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._client = client
        key = api_key.get_secret_value().strip() if api_key is not None else ""
        self._api_key = key or None
        """The key, or `None`: a blank `DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY=` is no key."""
        if self._api_key is not None:
            protect_logs((self._api_key,))
        self._clock = clock
        self._shortest_limit_seconds = min(timeout_seconds, search_deadline_seconds)
        self._search_deadline_seconds = search_deadline_seconds
        self._pace = KEYED_PACE if self._api_key is not None else KEYLESS_PACE
        self._pacer = Pacer(self._pace, clock=clock, sleep=sleep)
        self._answer_times = AnswerTimes()

    @property
    def name(self) -> str:
        return PROVIDER_NAME

    @property
    def pace(self) -> Pace:
        """The pace its queries are sent at."""
        return self._pace

    @property
    def reserve_seconds(self) -> float:
        """The time a query keeps back for its answer when deciding whether it is too late to send."""
        return self._answer_times.reserve_seconds(self._shortest_limit_seconds)

    @property
    def second_try_within_seconds(self) -> float:
        """How long after a query was first asked the wrapper may ask it again after a 429 (v1-e43-t12)."""
        return self._send_within()

    def __repr__(self) -> str:
        key = "configured" if self._api_key is not None else "none"
        return f"{type(self).__name__}(api_key={key})"

    async def aclose(self) -> None:
        """Close the HTTP client and its connections."""
        await self._client.aclose()

    async def search(self, query: ProviderQuery) -> ProviderResponse:
        started = time.perf_counter()
        headers = {API_KEY_HEADER: self._api_key} if self._api_key is not None else {}
        turn = self._pacer.turn(within=self._send_within)
        async with turn as sent:
            if not sent:
                return self._not_asked(started)
            sent_at = self._clock.now()
            try:
                response = await self._client.get(
                    PAPER_SEARCH_URL, params=paper_search_parameters(query), headers=headers
                )
            except httpx.TimeoutException as error:
                raise ProviderUnavailable(self.name, "timed out") from error
            except httpx.HTTPError as error:
                raise ProviderUnavailable(self.name, f"transport failure: {type(error).__name__}") from error
            refused = response.status_code == 429
            if not refused:
                self._answer_times.answered((self._clock.now() - sent_at).total_seconds())
        facts = (
            rate_limit_facts(
                response.headers,
                others_open=turn.others_open,
                seconds_since_last=turn.seconds_since_last,
                keyless_message=KEYLESS_WORDS in response.text.lower(),
            )
            if refused
            else None
        )
        failure = provider_error_for_status(
            self.name, response.status_code, response.headers, now=self._clock.now(), facts=facts
        )
        if failure is not None:
            raise failure
        if response.is_redirect:
            raise redirect_failure(self.name, response.status_code, response.headers)
        results = self._read(response)[: query.filters.max_results]
        elapsed_ms = (time.perf_counter() - started) * 1000
        return ProviderResponse(provider=self.name, results=results, elapsed_ms=elapsed_ms)

    def _send_within(self) -> float:
        """How long after a query was asked it may still be sent: the search's deadline less the reserve."""
        return self._search_deadline_seconds - self.reserve_seconds

    def _not_asked(self, started: float) -> ProviderResponse:
        reason = f"{self.name}: {NOT_ASKED_REASON}: the pace is {_rate_phrase(self._pace)}"
        if self._api_key is None:
            reason += "; an API key would identify this caller but raises nothing today"
        logger.info("discovery provider %s did not send a query: %s", self.name, reason)
        elapsed_ms = (time.perf_counter() - started) * 1000
        return ProviderResponse(provider=self.name, elapsed_ms=elapsed_ms, partial=True, error=reason)

    def _read(self, response: httpx.Response) -> tuple[CandidateResult, ...]:
        try:
            document = response.json()
        except ValueError as error:
            raise ProviderUnavailable(self.name, f"unreadable response: {type(error).__name__}") from error
        envelope = _mapping(document)
        data = envelope.get("data")
        if data is None and "data" not in envelope and envelope.get("total") == 0:
            return ()
        if not isinstance(data, list) or not all(
            isinstance(paper, dict) for paper in cast(list[object], data)
        ):
            raise ProviderUnavailable(self.name, "unreadable response: not a paper list")
        candidates = (candidate_from_paper(paper) for paper in cast(list[dict[str, Any]], data))
        return tuple(candidate for candidate in candidates if candidate is not None)


def missing_key_reason() -> str:
    """What a search reports for Semantic Scholar when no key is set: the setting to set, never a value."""
    return f"{PROVIDER_NAME}: no Semantic Scholar key ({SEMANTIC_SCHOLAR_KEY_VARIABLE})"


def semantic_scholar_factory(
    http: HttpSettings,
    *,
    version: str,
    clock: Clock,
    sleep: Sleep = asyncio.sleep,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Callable[[ProviderSettings], SemanticScholarProvider]:
    """The registry's factory for `semantic_scholar`: an adapter over a client built from the HTTP settings.

    Raises :class:`~debate_core.integrations.discovery.registry.ProviderNotConfigured` when no key is
    set (unset, empty or spaces), so the registry records Semantic Scholar as not configured and builds
    nothing (v1-e07-t20). The client identifies the platform with the article fetcher's User-Agent,
    keeps no cookies, follows no redirect and reads nothing from the environment (no `~/.netrc`, no
    proxy). It asks :data:`PAPER_SEARCH_URL`, over HTTPS, and nothing else. Its own timeouts are the HTTP
    settings'; the wrapper's `providers.timeout_seconds` bounds the whole call, and the pacer reads
    `providers.search_deadline_seconds` to know when a query is too late to send. `sleep` and `transport`
    are for tests, which pass virtual time and a mock.
    """

    def build(settings: ProviderSettings) -> SemanticScholarProvider:
        secret = settings.semantic_scholar_api_key
        if secret is None or not secret.get_secret_value().strip():
            raise ProviderNotConfigured(PROVIDER_NAME, missing_key_reason())
        client = httpx.AsyncClient(
            headers={"User-Agent": http.user_agent(version)},
            timeout=httpx.Timeout(http.request_timeout_seconds, connect=http.connect_timeout_seconds),
            follow_redirects=False,
            cookies=CookieJar(policy=DefaultCookiePolicy(allowed_domains=[])),
            trust_env=False,
            transport=transport,
        )
        return SemanticScholarProvider(
            client,
            api_key=settings.semantic_scholar_api_key,
            timeout_seconds=settings.timeout_seconds,
            search_deadline_seconds=settings.search_deadline_seconds,
            clock=clock,
            sleep=sleep,
        )

    return build
