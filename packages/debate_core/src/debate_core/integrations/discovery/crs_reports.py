"""CRS products by search: the Congress.gov API's CRS list, held in a local title catalog.

Built in v1-e07-t12; how it reads the live detail and what a failed update does are v1-e07-t36's.

The Congressional Research Service's reports, In Focus pieces, Insights and legal sidebars are on
Congress.gov, and its API is the only official way a program may read them: the website's own search
is closed to automated access by its robots.txt, and the API "provides bulk access to CRS products"
(the Law Library of Congress, 2025-03-10). The API has no keyword search. `GET /v3/crsreport` lists
every product by update date, and `GET /v3/crsreport/{id}` gives one product's detail. So this
module keeps the list on disk and searches it here (the PM's rulings of 2026-12-11):

* **The catalog** (:class:`CrsCatalog`, in `<data dir>/crs/catalog.json`, :class:`FileCrsStore`) holds
  every listed product's id, title, publish and update dates, version, type and status, and the
  newest update date it has read (`updated_through`). The operator fills it once with
  `debate-research crs refresh` (:class:`CrsCatalogRefresh`), 58 pages of 250 and 14,329 reports when
  it was measured on 2026-12-22, which no search's 10 seconds could hold. Without it the provider is
  not built and is reported not configured, with that command as its cure.
* **Each search** first asks for the updates since `updated_through` (`fromDateTime`, usually one
  request), once per provider, so the queries of one expanded search share it. A search reads at most
  :data:`MAX_UPDATE_PAGES_PER_SEARCH` pages of updates; a catalog further behind keeps its date and
  the answer says to run the refresh.
* **An update that fails does not empty the answer** (the PM's rulings of 2026-12-22, which reverse
  v1-e07-t12's: there a failed update failed every query of the search). The live API took 11.19
  seconds over one update and 0.3 over the next two. So the whole update gets :data:`UPDATE_SHARE` of
  the provider's timeout, 4 of its 10 seconds. When it is given up there, or fails in a way that may
  pass (no connection, a `408`, a `5xx`, a `429`, an answer that cannot be read), the search reads the
  catalog exactly as it is on disk, any page of updates already read discarded, and every answer is
  partial, with a note saying why, the date the catalog is updated through and the refresh command.
  Nothing is saved and `updated_through` stays, so the next search asks for the same updates; this
  provider does not ask again. A request the API refuses outright (a key refused with `401` or `403`,
  any other `4xx`, a redirect) still fails every query: each detail would be refused too, and a person
  has to put it right. So does a catalog file that cannot be read. The refresh keeps its own limits: it
  is how a catalog catches up when the API is slow every time.
* **A query matches** a product when every one of its terms is a whole word or quoted phrase of the
  title, or of the topics of a detail already cached for the product's version, under the feeds' rule
  (:func:`~debate_core.integrations.discovery.feeds.query_terms`); never a detail call just to match.
  The date window is on the publish date. Hits are newest first, ties by id, undated last, cut to
  `max_results`.
* **Each returned hit** needs its detail, for the authors, the summary and the PDF: one
  `GET /v3/crsreport/{id}` per product and version, cached in `<data dir>/crs/details.json`
  (:class:`ReportDetail`), so a later search asks nothing for it. A detail that cannot be had leaves
  its hit out, and the answer is partial and names it. After a `429`, on the update or on a detail, no
  further detail is asked: the hits whose details are cached are answered.
* **A query answers by :data:`ANSWER_SHARE` of the timeout**, 9 of its 10 seconds, with the details it
  has by then. One still running is left out and named, and its request is cancelled unless another
  query is waiting for it; the ones already read are kept and cached.
* **Details read ahead.** The API takes over 10 seconds the first time it is asked for an address and a
  quarter of a second soon after (the operator's timings of 2026-12-22), so a search's first look at a
  report usually leaves it out. `debate-research crs refresh --details "<words>"`
  (:meth:`CrsCatalogRefresh.read_details`) reads the details a search for those words needs, with the
  refresh's long limits, and an answer that leaves reports out says how many and prints that command with
  its own words. The command also reads again the details already held: a report can be revised without
  the list's version moving, and a search then shows the older one until the command is run again.
* **A cached detail is judged by the list's version, never by its own number.** The list's items carry
  `version` and the live detail `currentVersion`, and nothing says the two always agree. So a detail is
  kept with the list's version it was asked for (`listed_version`): it is asked once per version the
  list gives, and its topics match, whatever number the detail itself carries.
* **Never a congress.gov web page.** A candidate's URL is the PDF the detail's `formats` name (an
  `https` URL whose path ends `.pdf`), which ArticleService fetches when a card is cut. A product with
  no PDF is not a candidate. The website's pages (`congress.gov/crs-product/...`), which its
  robots.txt closes to automated agents, are never stored or fetched.

**The key.** The Congress.gov API takes an api.data.gov key (its README; api.congress.gov/sign-up),
the same setting GovInfo reads (:mod:`~debate_core.integrations.discovery.data_gov`), sent as the
`X-Api-Key` header and never in a URL. Without one the provider and the refresh are not configured.

**The pace** (:data:`CRS_PACE`): the README's 5,000 requests an hour, at most 25 back to back and 5 in
flight, for the update and every detail call; a call whose turn comes too late for the timeout is not
sent, and its hit is left out.

What is here is from the API's documentation, read 2026-12-11: `Documentation/openapi.yaml`
(`/crsreport` takes `format`, `offset`, `limit` up to 250, and `fromDateTime`/`toDateTime` on the
update date; a list item has `id`, `title`, `publishDate`, `updateDate`, `version`, `contentType`,
`status` and `url`; a detail adds `authors`, `topics`, `summary` and `formats`) and
`Documentation/CRSReportEndpoint.md` in github.com/LibraryOfCongress/api.congress.gov. The openapi
file gives a detail as the report object itself, and the list wraps its items in `CRSReports`; a detail
wrapped in `CRSReport`, as Congress.gov's other single-item answers are, is read too. The live detail of
2026-12-22 differs from that documentation: it has `currentVersion` and no `version`, so the first is
read and then the second, each as a whole number or a string of digits.
"""

from __future__ import annotations

import asyncio
import os
import re
import shlex
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from http.cookiejar import CookieJar, DefaultCookiePolicy
from pathlib import Path
from typing import Any, ClassVar, Final, cast
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from debate_core.application.crs_catalog import (
    MAX_DETAILS,
    CatalogRefreshSummary,
    DetailsProgress,
    DetailsSummary,
    TooManyReportsMatch,
)
from debate_core.application.errors import ProviderError, ProviderRateLimited, ProviderUnavailable
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import HttpSettings, ProviderSettings, SearchProviderName
from debate_core.domain.discovery import CandidateResult, DatePrecision, ProviderQuery, ProviderResponse
from debate_core.domain.enums import SourceType
from debate_core.integrations.discovery.data_gov import API_KEY_HEADER, require_api_data_gov_key
from debate_core.integrations.discovery.feeds import in_window, newest_first, query_terms, text_matches_terms
from debate_core.integrations.discovery.http_failures import provider_error_for_status, redirect_failure
from debate_core.integrations.discovery.pace import AnswerTimes, Pace, Pacer, Sleep
from debate_core.integrations.discovery.redaction import logger
from debate_core.integrations.discovery.registry import ProviderNotConfigured

__all__ = [
    "ANSWER_SHARE",
    "CATALOG_DIRECTORY",
    "CRS_LIST_URL",
    "CRS_PACE",
    "LIST_PAGE_SIZE",
    "MAX_UPDATE_PAGES_PER_SEARCH",
    "PROVIDER_NAME",
    "PUBLICATION",
    "REFRESH_COMMAND",
    "UPDATE_SHARE",
    "CatalogEntry",
    "CatalogUnreadable",
    "CrsCatalog",
    "CrsCatalogRefresh",
    "CrsProvider",
    "FileCrsStore",
    "ReportDetail",
    "candidate_from",
    "crs_factory",
    "crs_refresh_factory",
    "detail_from_document",
    "entry_from_item",
    "matching_entries",
    "missing_catalog_reason",
]

PROVIDER_NAME: Final = SearchProviderName.CRS.value
"""The name settings enable this provider by, and every result carries."""

CRS_LIST_URL: Final = "https://api.congress.gov/v3/crsreport"
"""The CRS list; a product's detail is this with `/<id>` appended."""

PUBLICATION: Final = "Congressional Research Service"
"""Every product's issuing body."""

LIST_PAGE_SIZE: Final = 250
"""The API's largest `limit`."""

MAX_UPDATE_PAGES_PER_SEARCH: Final = 4
"""Pages of updates one search reads, 1,000 products; further behind, the refresh catches it up."""

UPDATE_SHARE: Final = 0.4
"""The share of the provider's timeout a search's whole update may take: 4 of 10 seconds."""

ANSWER_SHARE: Final = 0.9
"""The share of the provider's timeout a query answers by, with the details it has: 9 of 10 seconds."""

CATALOG_DIRECTORY: Final = "crs"
"""The directory inside `storage.data_dir` the composition root gives :class:`FileCrsStore`."""

REFRESH_COMMAND: Final = "debate-research crs refresh"
"""The command that fills the catalog, and catches it up."""

CRS_PACE: Final = Pace(requests=5000, interval_seconds=3600.0, burst=25, concurrency=5)
"""The README's 5,000 requests an hour; 25 back to back, so a search's details go at once; 5 in flight."""

_MAY_PASS: Final = frozenset({408, 429})
"""The `4xx` answers that say "not now", not "no"."""

REFRESH_TURN_SECONDS: Final = 3600.0
"""How long a refresh page may wait for its turn: the refresh has no search's timeout."""

_DIGITS: Final = re.compile(r"^[0-9]{1,9}$")
"""A version written as a string."""

_REPORT_ID: Final = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,19}$")
"""A product id as the API prints it (`R43083`, `IF11150`, `LSB11000`), safe as a key and in a URL."""


# --------------------------------------------------------------------------------------------
# What is kept
# --------------------------------------------------------------------------------------------


class CatalogEntry(BaseModel):
    """One listed CRS product, as the list gives it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(description="The product's number, `R43083`: the API's id and this provider's record id.")
    title: str
    publish_date: datetime | None = Field(default=None, description="`publishDate`, in UTC.")
    update_date: datetime = Field(description="`updateDate`, in UTC: what `fromDateTime` filters on.")
    version: int = Field(description="The product's version in the list; a detail is cached for one.")
    content_type: str | None = None
    status: str | None = None


class ReportDetail(BaseModel):
    """What a product's detail adds: its authors, topics, summary and PDF."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    version: int = Field(description="The number the detail itself carries; for information only.")
    listed_version: int | None = Field(
        default=None,
        description=(
            "The list's version this detail was asked for, which it is judged by; `None` in a file "
            "written before v1-e07-t36, whose details are judged by `version`."
        ),
    )
    authors: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    summary: str | None = None
    pdf_url: str | None = Field(
        default=None, description="The `https` PDF the detail's formats name, if any."
    )

    def is_current_for(self, entry: CatalogEntry) -> bool:
        """Whether this is the detail of the version the list gives `entry`, or of a later one."""
        judged_by = self.version if self.listed_version is None else self.listed_version
        return judged_by >= entry.version


class CrsCatalog(BaseModel):
    """Every listed product by id, and the newest update date read in a complete listing."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    updated_through: datetime | None = None
    reports: dict[str, CatalogEntry] = Field(default_factory=dict[str, CatalogEntry])


class _CatalogFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: int = 1
    updated_through: datetime | None = None
    reports: tuple[CatalogEntry, ...] = ()


class _DetailsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: int = 1
    details: tuple[ReportDetail, ...] = ()


class CatalogUnreadable(Exception):  # noqa: N818 - a state of the file, as FeedConfigError's peers are
    """The catalog file is there and cannot be read: the refresh rebuilds it."""


class FileCrsStore:
    """The catalog and the cached details, two JSON files in one directory, created on first write."""

    CATALOG_FILE: Final = "catalog.json"
    DETAILS_FILE: Final = "details.json"

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    @property
    def directory(self) -> Path:
        return self._directory

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self._directory)!r})"

    def has_catalog(self) -> bool:
        """Whether a catalog file is there, readable or not: a search then reports what is wrong."""
        return (self._directory / self.CATALOG_FILE).is_file()

    def load_catalog(self) -> CrsCatalog | None:
        """The catalog, `None` when there is none; :class:`CatalogUnreadable` when it cannot be read."""
        path = self._directory / self.CATALOG_FILE
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return None
        except (OSError, UnicodeDecodeError) as error:
            raise CatalogUnreadable(f"{path.name}: {type(error).__name__}") from None
        try:
            stored = _CatalogFile.model_validate_json(text)
        except ValidationError:
            raise CatalogUnreadable(f"{path.name} is not a CRS catalog") from None
        return CrsCatalog(updated_through=stored.updated_through, reports={e.id: e for e in stored.reports})

    def save_catalog(self, catalog: CrsCatalog) -> None:
        reports = tuple(catalog.reports[report] for report in sorted(catalog.reports))
        stored = _CatalogFile(updated_through=catalog.updated_through, reports=reports)
        self._write(self.CATALOG_FILE, stored.model_dump_json())

    def load_details(self) -> dict[str, ReportDetail]:
        """The cached details by id; none when the file is missing or unreadable (a cache never fails)."""
        path = self._directory / self.DETAILS_FILE
        try:
            stored = _DetailsFile.model_validate_json(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except (OSError, UnicodeDecodeError, ValidationError) as error:
            logger.warning(
                "CRS detail cache %s unreadable (%s); asking afresh", path.name, type(error).__name__
            )
            return {}
        return {detail.id: detail for detail in stored.details}

    def save_details(self, details: Mapping[str, ReportDetail]) -> None:
        stored = _DetailsFile(details=tuple(details[report] for report in sorted(details)))
        self._write(self.DETAILS_FILE, stored.model_dump_json())

    def _write(self, name: str, text: str) -> None:
        """Write `name` in one step: a file beside it, renamed into place."""
        self._directory.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=self._directory, prefix=f".{name}.", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(text)
            Path(temporary).replace(self._directory / name)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise


# --------------------------------------------------------------------------------------------
# Reading the API's answers
# --------------------------------------------------------------------------------------------


def entry_from_item(item: Mapping[str, Any]) -> CatalogEntry | None:
    """One list item as a catalog entry; `None` without a usable id, title, update date or version."""
    report = _text(item.get("id"))
    title = _text(item.get("title"))
    update_date = _timestamp(item.get("updateDate"))
    version = _whole_number(item.get("version"))
    if report is None or _REPORT_ID.match(report) is None or title is None:
        return None
    if update_date is None or version is None:
        return None
    return CatalogEntry(
        id=report,
        title=title,
        publish_date=_timestamp(item.get("publishDate")),
        update_date=update_date,
        version=version,
        content_type=_text(item.get("contentType")),
        status=_text(item.get("status")),
    )


def detail_from_document(document: object) -> ReportDetail | None:
    """A detail answer, wrapped in `CRSReport` or as the documented object; `None` if it names no report."""
    if not isinstance(document, dict):
        return None
    fields = cast(dict[str, Any], document)
    if "CRSReport" in fields:
        inner = fields["CRSReport"]
        if not isinstance(inner, dict):
            return None
        fields = cast(dict[str, Any], inner)
    report = _text(fields.get("id"))
    version = _whole_number(fields.get("currentVersion"))
    if version is None:
        version = _whole_number(fields.get("version"))
    if report is None or _REPORT_ID.match(report) is None or version is None:
        return None
    return ReportDetail(
        id=report,
        version=version,
        authors=_named(fields.get("authors"), "author"),
        topics=_named(fields.get("topics"), "topic"),
        summary=_text(fields.get("summary")),
        pdf_url=_pdf_url(fields.get("formats")),
    )


def _named(value: object, key: str) -> tuple[str, ...]:
    """The `key` of each object in a list, in order, each once."""
    if not isinstance(value, list):
        return ()
    names = (
        _text(cast(dict[str, Any], entry).get(key))
        for entry in cast(list[object], value)
        if isinstance(entry, dict)
    )
    return tuple(dict.fromkeys(name for name in names if name is not None))


def _pdf_url(formats: object) -> str | None:
    """The first format labelled PDF whose URL is `https` and whose path ends `.pdf`; never a web page."""
    if not isinstance(formats, list):
        return None
    for entry in cast(list[object], formats):
        if not isinstance(entry, dict):
            continue
        fields = cast(dict[str, Any], entry)
        label, url = _text(fields.get("format")), _text(fields.get("url"))
        if label is None or url is None or label.casefold() != "pdf":
            continue
        parts = urlsplit(url)
        if parts.scheme == "https" and parts.hostname and parts.path.casefold().endswith(".pdf"):
            return url
    return None


def candidate_from(entry: CatalogEntry, detail: ReportDetail) -> CandidateResult | None:
    """A hit as a candidate: its PDF is its URL; `None` when the detail names no PDF."""
    if detail.pdf_url is None:
        return None
    published = entry.publish_date
    day = datetime(published.year, published.month, published.day, tzinfo=UTC) if published else None
    return CandidateResult(
        provider=PROVIDER_NAME,
        provider_record_id=entry.id,
        title=entry.title,
        url=detail.pdf_url,
        open_access_url=detail.pdf_url,
        open_access=True,
        source_type=SourceType.GOVERNMENT,
        authors=detail.authors,
        publication=PUBLICATION,
        published_at=day,
        date_precision=DatePrecision.DAY if day is not None else None,
        snippet=detail.summary,
    )


def matching_entries(
    catalog: CrsCatalog, details: Mapping[str, ReportDetail], query: ProviderQuery
) -> list[CatalogEntry]:
    """The entries `query` matches, newest first, ties by id, undated last: see the module docstring."""
    terms = query_terms(query.query)
    if not terms:
        return []
    kept: list[CatalogEntry] = []
    for report in sorted(catalog.reports):
        entry = catalog.reports[report]
        if not in_window(entry.publish_date, query.filters):
            continue
        detail = details.get(report)
        topics = detail.topics if detail is not None and detail.is_current_for(entry) else ()
        if text_matches_terms(" ".join((entry.title, *topics)), terms):
            kept.append(entry)
    return newest_first(kept, lambda entry: entry.publish_date)


def missing_catalog_reason() -> str:
    """What a search reports for CRS before the catalog is filled: the command that fills it."""
    return f"{PROVIDER_NAME}: no CRS catalog on this machine yet; run `{REFRESH_COMMAND}` once"


def _text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def _whole_number(value: object) -> int | None:
    """A whole number, or a string of digits as one."""
    text = _text(value)
    if text is not None:
        return int(text) if _DIGITS.match(text) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _timestamp(value: object) -> datetime | None:
    """An ISO timestamp in UTC (`2025-02-07T01:36:49Z`); one with no zone is read as UTC."""
    text = _text(value)
    if text is None:
        return None
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment.replace(tzinfo=UTC) if moment.tzinfo is None else moment.astimezone(UTC)


def _api_time(moment: datetime) -> str:
    """A timestamp as `fromDateTime` takes it: `YYYY-MM-DDTHH:MM:SSZ`."""
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _merged(
    reports: dict[str, CatalogEntry], entries: Sequence[CatalogEntry]
) -> tuple[int, int, datetime | None]:
    """Lay `entries` over `reports`, keeping the newer of two; the counts added and changed, and the
    newest update date among `entries`."""
    added = changed = 0
    newest: datetime | None = None
    for entry in entries:
        newest = entry.update_date if newest is None else max(newest, entry.update_date)
        old = reports.get(entry.id)
        if old is not None and (old.version, old.update_date) > (entry.version, entry.update_date):
            continue
        if old is None:
            added += 1
        elif old != entry:
            changed += 1
        reports[entry.id] = entry
    return added, changed, newest


# --------------------------------------------------------------------------------------------
# Asking the API
# --------------------------------------------------------------------------------------------


class _RequestRefused(ProviderUnavailable):
    """The API refused the request itself, by a `4xx` other than 408 and 429 or a redirect: asking
    again, or asking for something else, would be refused too, until a person puts it right."""

    ERROR_CODE: ClassVar[str] = "PROVIDER_UNAVAILABLE"

    @classmethod
    def of(cls, failure: ProviderError) -> _RequestRefused:
        return cls(PROVIDER_NAME, _without_name(failure))


class _Api:
    """The requests both the provider and the refresh send: one GET each, paced, never retried."""

    def __init__(self, client: httpx.AsyncClient, *, api_key: str, clock: Clock, pacer: Pacer) -> None:
        self.client = client
        self._api_key = api_key
        self._clock = clock
        self._pacer = pacer
        self._answer_times = AnswerTimes()

    @property
    def pace(self) -> Pace:
        return self._pacer.pace

    def reserve_seconds(self, timeout_seconds: float) -> float:
        return self._answer_times.reserve_seconds(timeout_seconds)

    async def get(
        self, url: str, params: Sequence[tuple[str, str]], *, within: float | Callable[[], float]
    ) -> httpx.Response | None:
        """The answer to one GET, `None` when its turn came too late; a :class:`ProviderError` otherwise."""
        async with self._pacer.turn(within=within) as sent:
            if not sent:
                return None
            sent_at = self._clock.now()
            try:
                response = await self.client.get(
                    url, params=tuple(params), headers={API_KEY_HEADER: self._api_key}
                )
            except httpx.TimeoutException as error:
                raise ProviderUnavailable(PROVIDER_NAME, "timed out") from error
            except httpx.HTTPError as error:
                raise ProviderUnavailable(
                    PROVIDER_NAME, f"transport failure: {type(error).__name__}"
                ) from error
            self._answer_times.answered((self._clock.now() - sent_at).total_seconds())
        if 300 <= response.status_code < 400:
            raise _RequestRefused.of(redirect_failure(PROVIDER_NAME, response.status_code, response.headers))
        failure = provider_error_for_status(
            PROVIDER_NAME, response.status_code, response.headers, now=self._clock.now()
        )
        if failure is not None:
            passes = response.status_code in _MAY_PASS or response.status_code >= 500
            raise failure if passes else _RequestRefused.of(failure)
        return response

    async def detail(
        self, entry: CatalogEntry, *, within: float | Callable[[], float]
    ) -> ReportDetail | None:
        """`entry`'s detail, marked with the list's version it was asked for; `None` if not sent."""
        response = await self.get(f"{CRS_LIST_URL}/{entry.id}", [("format", "json")], within=within)
        if response is None:
            return None
        try:
            detail = detail_from_document(_json(response))
        except ProviderUnavailable:
            detail = None
        if detail is None or detail.id != entry.id:
            raise ProviderUnavailable(PROVIDER_NAME, "unreadable response")
        return detail.model_copy(update={"listed_version": entry.version})

    async def list_page(
        self, *, offset: int, limit: int, since: datetime | None, within: float | Callable[[], float]
    ) -> tuple[int, list[CatalogEntry]] | None:
        """One page of the list: how many items it held, and the usable ones; `None` if not sent."""
        params: list[tuple[str, str]] = [("format", "json")]
        if since is not None:
            params.append(("fromDateTime", _api_time(since)))
        params += [("limit", str(limit)), ("offset", str(offset))]
        response = await self.get(CRS_LIST_URL, params, within=within)
        if response is None:
            return None
        items = _list_items(_json(response))
        entries = [entry for item in items if (entry := entry_from_item(item)) is not None]
        return len(items), entries


def _json(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError as error:
        raise ProviderUnavailable(PROVIDER_NAME, f"unreadable response: {type(error).__name__}") from error


def _list_items(document: object) -> list[dict[str, Any]]:
    """A list answer's items; an answer with no `CRSReports` and a count of zero has none."""
    if not isinstance(document, dict):
        raise ProviderUnavailable(PROVIDER_NAME, "unreadable response: not a CRS report list")
    fields = cast(dict[str, Any], document)
    items = fields.get("CRSReports")
    pagination = fields.get("pagination")
    if items is None and isinstance(pagination, dict) and cast(dict[str, Any], pagination).get("count") == 0:
        return []
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in cast(list[object], items)):
        raise ProviderUnavailable(PROVIDER_NAME, "unreadable response: not a CRS report list")
    return cast(list[dict[str, Any]], items)


def _pace_phrase(pace: Pace) -> str:
    return f"{pace.requests} requests every {pace.interval_seconds:g} seconds"


def _without_name(failure: ProviderError) -> str:
    return str(failure).removeprefix(f"{PROVIDER_NAME}: ")


def _held_catalog_note(catalog: CrsCatalog, why: str) -> str:
    """What every answer from the catalog on disk says when its updates could not be read."""
    through = catalog.updated_through
    until = f" as updated through {through:%Y-%m-%d %H:%M} UTC" if through is not None else " on disk"
    return (
        f"{PROVIDER_NAME}: the updates could not be read ({why}); searched the catalog{until}; "
        f"run `{REFRESH_COMMAND}` to catch it up"
    )


def _left_out_note(count: int, words: str) -> str:
    """How many reports an answer left out, and the command that reads their details for its words. No
    `"; "` of its own: that is what joins one answer's problems."""
    quoted = f'"{words}"' if not set(words) & set('"$`\\!') else shlex.quote(words)
    reports = "1 report" if count == 1 else f"{count} reports"
    return (
        f"{PROVIDER_NAME}: {reports} left out, run `{REFRESH_COMMAND} --details {quoted}` to read the "
        "details, or search again shortly"
    )


def _detail_problem(report: str, message: str) -> str:
    return f"{PROVIDER_NAME}: no detail for {report}: {message}"


# --------------------------------------------------------------------------------------------
# The provider
# --------------------------------------------------------------------------------------------


type _DetailAnswer = tuple[ReportDetail | None, str | None]
"""A hit's detail, or what went wrong instead."""


@dataclass(slots=True)
class _DetailRequest:
    """One detail call in the air, and how many queries are waiting for it."""

    task: asyncio.Task[_DetailAnswer]
    waiting: int = 0


@dataclass(slots=True)
class _Prepared:
    """One provider's catalog, after its update or as it was on disk when that failed; the details it
    knows; and what the update could not do."""

    catalog: CrsCatalog
    details: dict[str, ReportDetail]
    note: str | None


class CrsProvider:
    """Searches the CRS catalog; a :class:`~debate_core.application.ports.SearchProvider`.

    The first query brings the catalog up to date, or finds that it cannot; every query then matches the
    catalog and asks for the details of its hits it does not have. All of it fits inside
    `timeout_seconds`, by :data:`UPDATE_SHARE` and :data:`ANSWER_SHARE`. Owns `client`; close it with
    :meth:`aclose`.
    """

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        api_key: str,
        store: FileCrsStore,
        clock: Clock,
        timeout_seconds: float,
        sleep: Sleep = asyncio.sleep,
        pace: Pace = CRS_PACE,
    ) -> None:
        self._api = _Api(client, api_key=api_key, clock=clock, pacer=Pacer(pace, clock=clock, sleep=sleep))
        self._store = store
        self._timeout_seconds = timeout_seconds
        self._lock = asyncio.Lock()
        self._prepared: _Prepared | None = None
        self._update_failure: ProviderError | None = None
        self._fetching: dict[tuple[str, int], _DetailRequest] = {}
        self._rate_limited = False

    @property
    def name(self) -> str:
        return PROVIDER_NAME

    @property
    def pace(self) -> Pace:
        """The pace its requests are sent at."""
        return self._api.pace

    def __repr__(self) -> str:
        return f"{type(self).__name__}(api_key=configured)"

    async def aclose(self) -> None:
        """Close the HTTP client and its connections."""
        await self._api.client.aclose()

    async def search(self, query: ProviderQuery) -> ProviderResponse:
        started = time.perf_counter()
        answer_by = asyncio.get_running_loop().time() + self._timeout_seconds * ANSWER_SHARE
        if not query_terms(query.query):
            return ProviderResponse(provider=self.name, elapsed_ms=(time.perf_counter() - started) * 1000)
        prepared = await self._prepare()
        hits = matching_entries(prepared.catalog, prepared.details, query)[: query.filters.max_results]
        answers = await self._details_for(hits, prepared, answer_by)
        problems = [prepared.note] if prepared.note else []
        results: list[CandidateResult] = []
        for entry, (detail, problem) in zip(hits, answers, strict=True):
            if problem is not None:
                problems.append(problem)
            candidate = candidate_from(entry, detail) if detail is not None else None
            if candidate is not None:
                results.append(candidate)
        left_out = sum(1 for detail, _ in answers if detail is None)
        if left_out:
            problems.append(_left_out_note(left_out, query.query))
        elapsed_ms = (time.perf_counter() - started) * 1000
        error = "; ".join(dict.fromkeys(problems)) or None
        return ProviderResponse(
            provider=self.name,
            results=tuple(results),
            elapsed_ms=elapsed_ms,
            partial=error is not None,
            error=error,
        )

    def _send_within(self) -> float:
        """How long after a request is wanted it may still be sent: the timeout less the reserve."""
        return self._timeout_seconds - self._api.reserve_seconds(self._timeout_seconds)

    async def _prepare(self) -> _Prepared:
        """The catalog brought up to date, or as it is on disk with a note when the update could not be
        read, once per provider. A request refused outright fails this query and every later one."""
        async with self._lock:
            if self._prepared is not None:
                return self._prepared
            if self._update_failure is not None:
                raise self._update_failure
            try:
                catalog = self._store.load_catalog()
            except CatalogUnreadable as error:
                raise ProviderUnavailable(
                    self.name, f"the CRS catalog is unreadable ({error}); run `{REFRESH_COMMAND}`"
                ) from None
            if catalog is None:
                raise ProviderUnavailable(self.name, f"no CRS catalog; run `{REFRESH_COMMAND}`")
            try:
                catalog, note = await self._update_or_held(catalog)
            except _RequestRefused as error:
                self._update_failure = error
                raise
            self._prepared = _Prepared(catalog, self._store.load_details(), note)
            return self._prepared

    async def _update_or_held(self, catalog: CrsCatalog) -> tuple[CrsCatalog, str | None]:
        """:meth:`_update` within its share of the timeout; `catalog` untouched, and a note, when it fails."""
        seconds = self._timeout_seconds * UPDATE_SHARE
        limit = asyncio.timeout(seconds)
        try:
            async with limit:
                return await self._update(catalog)
        except TimeoutError:
            if not limit.expired():
                raise
            why = f"no answer in {seconds:g} s"
        except _RequestRefused:
            raise
        except ProviderError as error:
            self._rate_limited = isinstance(error, ProviderRateLimited)
            why = _without_name(error)
        logger.warning("CRS updates not read (%s); searching the catalog on disk", why)
        return catalog, _held_catalog_note(catalog, why)

    async def _update(self, catalog: CrsCatalog) -> tuple[CrsCatalog, str | None]:
        """The catalog with the updates since its date laid over it, saved if anything changed."""
        since = catalog.updated_through
        reports = dict(catalog.reports)
        newest = since
        complete = False
        for page in range(MAX_UPDATE_PAGES_PER_SEARCH):
            answer = await self._api.list_page(
                offset=page * LIST_PAGE_SIZE, limit=LIST_PAGE_SIZE, since=since, within=self._send_within
            )
            if answer is None:
                raise ProviderUnavailable(self.name, f"not asked: the pace is {_pace_phrase(self.pace)}")
            count, entries = answer
            _, _, page_newest = _merged(reports, entries)
            if page_newest is not None:
                newest = page_newest if newest is None else max(newest, page_newest)
            if count < LIST_PAGE_SIZE:
                complete = True
                break
        note = None
        updated_through = newest if complete else since
        if not complete:
            behind = MAX_UPDATE_PAGES_PER_SEARCH * LIST_PAGE_SIZE
            note = f"{self.name}: the catalog is more than {behind} updates behind; run `{REFRESH_COMMAND}`"
        updated = CrsCatalog(updated_through=updated_through, reports=reports)
        if updated != catalog:
            self._store.save_catalog(updated)
        return updated, note

    async def _details_for(
        self, hits: Sequence[CatalogEntry], prepared: _Prepared, answer_by: float
    ) -> list[_DetailAnswer]:
        """Each hit's detail, cached or asked once per product and list version, or what went wrong.

        Waits until `answer_by`, on the event loop's clock. A detail not here by then is a problem of
        this query's; its request is cancelled when no other query is waiting for it.
        """
        cached: dict[str, ReportDetail] = {}
        requests: dict[str, _DetailRequest] = {}
        for entry in hits:
            known = prepared.details.get(entry.id)
            if known is not None and known.is_current_for(entry):
                cached[entry.id] = known
            else:
                requests[entry.id] = self._request_for(entry, prepared)
        for request in requests.values():
            request.waiting += 1
        try:
            if requests:
                left = max(answer_by - asyncio.get_running_loop().time(), 0.0)
                await asyncio.wait([request.task for request in requests.values()], timeout=left)
            too_late = f"no answer in the search's {self._timeout_seconds * ANSWER_SHARE:g} s"
            answers: list[_DetailAnswer] = []
            for entry in hits:
                if entry.id in cached:
                    answers.append((cached[entry.id], None))
                elif requests[entry.id].task.done():
                    answers.append(requests[entry.id].task.result())
                else:
                    answers.append((None, _detail_problem(entry.id, too_late)))
            return answers
        finally:
            for entry in hits:
                request = requests.get(entry.id)
                if request is not None:
                    self._stop_waiting(entry, request)

    def _request_for(self, entry: CatalogEntry, prepared: _Prepared) -> _DetailRequest:
        key = (entry.id, entry.version)
        request = self._fetching.get(key)
        if request is None:
            request = _DetailRequest(asyncio.ensure_future(self._fetch_detail(entry, prepared)))
            self._fetching[key] = request
        return request

    def _stop_waiting(self, entry: CatalogEntry, request: _DetailRequest) -> None:
        """One query fewer waits for `request`; the last one cancels it if it is still running, so a later
        query may ask again. A detail is saved in one step, with nothing awaited, so none is half-written."""
        request.waiting -= 1
        if request.waiting == 0 and not request.task.done():
            request.task.cancel()
            del self._fetching[(entry.id, entry.version)]

    async def _fetch_detail(self, entry: CatalogEntry, prepared: _Prepared) -> _DetailAnswer:
        after_limit = _detail_problem(entry.id, "not asked after a rate limit")
        if self._rate_limited:
            return None, after_limit
        try:
            detail = await self._api.detail(entry, within=self._detail_within)
        except ProviderRateLimited:
            self._rate_limited = True
            return None, _detail_problem(entry.id, "rate limited (HTTP 429); no further detail asked")
        except ProviderError as error:
            return None, _detail_problem(entry.id, _without_name(error))
        if detail is None:
            reason = (
                after_limit
                if self._rate_limited
                else _detail_problem(entry.id, f"not asked: the pace is {_pace_phrase(self.pace)}")
            )
            return None, reason
        prepared.details[entry.id] = detail
        self._store.save_details(prepared.details)
        if detail.pdf_url is None:
            logger.info("CRS product %s names no PDF; left out", entry.id)
        return detail, None

    def _detail_within(self) -> float:
        """A detail call is too late once a rate limit has stopped them, or past the send window."""
        return 0.0 if self._rate_limited else self._send_within()


# --------------------------------------------------------------------------------------------
# The refresh
# --------------------------------------------------------------------------------------------


class CrsCatalogRefresh:
    """Fills the catalog, or catches it up: what `debate-research crs refresh` runs, a
    :class:`~debate_core.application.crs_catalog.CrsCatalogRefreshing`.

    With no catalog (or an unreadable one) it lists every product from the start, page by page; with
    one it lists only the updates since its date. Nothing is saved until the last page is read, so a
    refresh that fails leaves the catalog as it was. :meth:`read_details` reads the details for some
    words ahead of a search, at the same pace. Owns `client`; close it with :meth:`aclose`.
    """

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        api_key: str,
        store: FileCrsStore,
        clock: Clock,
        sleep: Sleep = asyncio.sleep,
        pace: Pace = CRS_PACE,
        page_size: int = LIST_PAGE_SIZE,
    ) -> None:
        self._api = _Api(client, api_key=api_key, clock=clock, pacer=Pacer(pace, clock=clock, sleep=sleep))
        self._store = store
        self._page_size = page_size

    def __repr__(self) -> str:
        return f"{type(self).__name__}(api_key=configured)"

    @property
    def store(self) -> FileCrsStore:
        return self._store

    async def aclose(self) -> None:
        await self._api.client.aclose()

    async def refresh(self) -> CatalogRefreshSummary:
        try:
            catalog = self._store.load_catalog()
        except CatalogUnreadable as error:
            logger.warning("CRS catalog unreadable (%s); listing every product again", error)
            catalog = None
        since = catalog.updated_through if catalog is not None else None
        reports = dict(catalog.reports) if catalog is not None else {}
        pages = listed = added = changed = 0
        newest = since
        offset = 0
        while True:
            answer = await self._api.list_page(
                offset=offset, limit=self._page_size, since=since, within=REFRESH_TURN_SECONDS
            )
            if answer is None:
                raise ProviderUnavailable(
                    PROVIDER_NAME, f"not asked: the pace is {_pace_phrase(self._api.pace)}"
                )
            count, entries = answer
            pages += 1
            listed += len(entries)
            page_added, page_changed, page_newest = _merged(reports, entries)
            added, changed = added + page_added, changed + page_changed
            if page_newest is not None:
                newest = page_newest if newest is None else max(newest, page_newest)
            if count < self._page_size:
                break
            offset += self._page_size
        self._store.save_catalog(CrsCatalog(updated_through=newest, reports=reports))
        return CatalogRefreshSummary(
            full=catalog is None,
            pages=pages,
            listed=listed,
            added=added,
            changed=changed,
            reports=len(reports),
            updated_through=newest,
        )

    async def read_details(
        self, words: str, on_progress: Callable[[DetailsProgress], None]
    ) -> DetailsSummary:
        """Read and keep the detail of every report a search for `words` matches, held already or not.

        Those not held come first. Each is saved as it is read, and one that fails leaves what was held
        and does not stop the rest, except that nothing more is asked after a `429`. Raises
        :class:`~debate_core.application.crs_catalog.TooManyReportsMatch`, with nothing asked, when more
        than :data:`~debate_core.application.crs_catalog.MAX_DETAILS` match.
        """
        catalog = self._store.load_catalog()
        if catalog is None:
            raise ProviderUnavailable(PROVIDER_NAME, f"no CRS catalog; run `{REFRESH_COMMAND}`")
        details = self._store.load_details()
        entries = matching_entries(catalog, details, ProviderQuery(query=words))
        if len(entries) > MAX_DETAILS:
            raise TooManyReportsMatch(words, len(entries))
        entries.sort(key=lambda entry: entry.id in details)
        matched, held = len(entries), sum(1 for entry in entries if entry.id in details)
        on_progress(DetailsProgress(matched=matched, already_held=held))
        read = 0
        failed: list[str] = []
        rate_limited = False

        async def read_one(entry: CatalogEntry) -> None:
            nonlocal read, rate_limited
            problem: str | None = None
            try:
                detail = await self._api.detail(
                    entry, within=lambda: 0.0 if rate_limited else REFRESH_TURN_SECONDS
                )
                if detail is None:
                    problem = "not asked after a rate limit" if rate_limited else "not asked"
                else:
                    details[entry.id] = detail
                    self._store.save_details(details)
                    read += 1
            except ProviderError as error:
                rate_limited = rate_limited or isinstance(error, ProviderRateLimited)
                problem = _without_name(error)
            if problem is not None:
                failed.append(entry.id)
            on_progress(DetailsProgress(matched, held, read, len(failed), entry.id, problem))

        async with asyncio.TaskGroup() as group:
            for entry in entries:
                group.create_task(read_one(entry))
        return DetailsSummary(words, matched, held, read, tuple(failed))


# --------------------------------------------------------------------------------------------
# The factories
# --------------------------------------------------------------------------------------------


def _client(
    http: HttpSettings, version: str, transport: httpx.AsyncBaseTransport | None
) -> httpx.AsyncClient:
    """The platform's User-Agent, no redirect followed, no cookie kept, nothing read from the environment."""
    return httpx.AsyncClient(
        headers={"User-Agent": http.user_agent(version)},
        timeout=httpx.Timeout(http.request_timeout_seconds, connect=http.connect_timeout_seconds),
        follow_redirects=False,
        cookies=CookieJar(policy=DefaultCookiePolicy(allowed_domains=[])),
        trust_env=False,
        transport=transport,
    )


def crs_factory(
    http: HttpSettings,
    *,
    version: str,
    clock: Clock,
    store: FileCrsStore,
    sleep: Sleep = asyncio.sleep,
    pace: Pace = CRS_PACE,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Callable[[ProviderSettings], CrsProvider]:
    """The registry's factory for `crs`: an adapter over `store` and a client built from the HTTP settings.

    Raises :class:`~debate_core.integrations.discovery.registry.ProviderNotConfigured` when no
    api.data.gov key is set, or when the catalog has not been filled, so the registry records CRS as
    not configured, naming the cure. The wrapper's `providers.timeout_seconds` bounds each call, and
    the pacer reads it to know when a request is too late to send. `sleep`, `pace` and `transport` are
    for tests.
    """

    def build(settings: ProviderSettings) -> CrsProvider:
        api_key = require_api_data_gov_key(settings, PROVIDER_NAME)
        if not store.has_catalog():
            raise ProviderNotConfigured(PROVIDER_NAME, missing_catalog_reason())
        return CrsProvider(
            _client(http, version, transport),
            api_key=api_key,
            store=store,
            clock=clock,
            timeout_seconds=settings.timeout_seconds,
            sleep=sleep,
            pace=pace,
        )

    return build


def crs_refresh_factory(
    http: HttpSettings,
    *,
    version: str,
    clock: Clock,
    store: FileCrsStore,
    sleep: Sleep = asyncio.sleep,
    pace: Pace = CRS_PACE,
    page_size: int = LIST_PAGE_SIZE,
    transport: httpx.AsyncBaseTransport | None = None,
) -> Callable[[ProviderSettings], CrsCatalogRefresh]:
    """The refresh over `store`; :class:`ProviderNotConfigured` without an api.data.gov key."""

    def build(settings: ProviderSettings) -> CrsCatalogRefresh:
        api_key = require_api_data_gov_key(settings, PROVIDER_NAME)
        return CrsCatalogRefresh(
            _client(http, version, transport),
            api_key=api_key,
            store=store,
            clock=clock,
            sleep=sleep,
            pace=pace,
            page_size=page_size,
        )

    return build
