"""CRS products through the Congress.gov API, searched in a local title catalog (v1-e07-t12).

The PM's rulings of 2026-12-11: the catalog is filled once by `debate-research crs refresh` and each
search pulls only the updates since its last update date; a term matches a title, or the topics of a
detail already cached for the report's version; one detail call per returned hit, cached by id and
version, for the authors, the summary and the PDF; never a congress.gov web page, only the API and the
PDF URLs it returns; the api.data.gov key in a header; asked only on a topic whose feed file lists it.

Every answer here is hand-written from the API's documentation (`openapi.yaml` and
`CRSReportEndpoint.md`, read 2026-12-11) and lives in `packages/debate_core/tests/fixtures/discovery/crs/`;
every expected mapping is written by hand from those bodies (working agreement 6). Nothing here
reaches the network. Every test name carries `crs`, so the plan node's `-k "gao or crs"` selects it.
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
import respx
from pydantic import SecretStr

from debate_core.application.crs_catalog import CatalogRefreshSummary
from debate_core.application.errors import ProviderRateLimited, ProviderUnavailable
from debate_core.application.federated_search import FanOutStage, SearchTopics
from debate_core.application.federated_search_types import SearchRequest, SearchState
from debate_core.application.ports.providers import SearchProvider
from debate_core.application.settings import (
    TOPIC_ENABLED_PROVIDERS,
    HttpSettings,
    ProviderSettings,
    SearchProviderName,
)
from debate_core.domain.base import new_id
from debate_core.domain.discovery import (
    CandidateResult,
    DatePrecision,
    ProviderOutcome,
    ProviderQuery,
)
from debate_core.domain.enums import SourceType
from debate_core.domain.search import SearchFilters
from debate_core.integrations.discovery.crs_reports import (
    CRS_LIST_URL,
    CRS_PACE,
    LIST_PAGE_SIZE,
    MAX_UPDATE_PAGES_PER_SEARCH,
    PUBLICATION,
    CatalogEntry,
    CrsCatalog,
    CrsProvider,
    FileCrsStore,
    ReportDetail,
    candidate_from,
    crs_factory,
    crs_refresh_factory,
    detail_from_document,
    entry_from_item,
    matching_entries,
)
from debate_core.integrations.discovery.feed_config import load_feed_config
from debate_core.integrations.discovery.pace import Pace
from debate_core.integrations.discovery.redaction import PROTECTED_LOGGERS, logger
from debate_core.integrations.discovery.registry import ProviderNotConfigured, ProviderRegistry
from debate_core.testing.contracts.search_provider import (
    Recording,
    ReplayedProvider,
    ReplayFactory,
    SearchProviderContract,
    SentRequest,
    TransportFailure,
    load_recording,
)
from debate_core.testing.fakes.clock_and_ids import FixedClock
from debate_core.testing.fakes.providers import FakeSearchProvider

pytestmark = pytest.mark.anyio

CRS_FIXTURES: Final = Path(__file__).resolve().parents[2] / "fixtures" / "discovery" / "crs"
API_DATA_GOV_KEY: Final = "crskey-Zq81vw"
"""A made-up api.data.gov key, short so that no error message shortens it out of sight."""
CONTACT_EMAIL: Final = "crs-coach@example.org"
VERSION: Final = "0.0.0-test"
API_HOST: Final = "api.congress.gov"
MISSING_KEY: Final = "crs: no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY)"
MISSING_CATALOG: Final = "crs: no CRS catalog on this machine yet; run `debate-research crs refresh` once"
UPDATE_URL: Final = "https://api.congress.gov/v3/crsreport?format=json&fromDateTime=2026-12-01T00%3A00%3A00Z&limit=250&offset=0"
"""The update a search on the committed fixture catalog asks for: everything since its update date."""
AUTONOMOUS_WEAPON: Final = ProviderQuery(
    query="autonomous weapon",
    filters=SearchFilters(since=datetime(2024, 1, 1, tzinfo=UTC), max_results=3),
)
EMPTY_PAGE: Final[dict[str, Any]] = {"CRSReports": [], "pagination": {"count": 0}}


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def bare_protected_loggers() -> Iterator[None]:
    """The protected loggers start with no filters, and get theirs back afterwards (working agreement 10)."""
    saved = {name: list(logging.getLogger(name).filters) for name in PROTECTED_LOGGERS}
    for name in PROTECTED_LOGGERS:
        logging.getLogger(name).filters.clear()
    yield
    for name, filters in saved.items():
        logging.getLogger(name).filters[:] = filters


def provider_settings(
    *enabled: SearchProviderName, api_data_gov_key: str | None = API_DATA_GOV_KEY, **overrides: Any
) -> ProviderSettings:
    """The named providers enabled, with the api.data.gov key (unless `None`) and a contact email."""
    return ProviderSettings(
        enabled=enabled or (SearchProviderName.CRS,),
        api_data_gov_key=SecretStr(api_data_gov_key) if api_data_gov_key is not None else None,
        contact_email=SecretStr(CONTACT_EMAIL),
        **overrides,
    )


_copies: list[int] = [0]


def fixture_store(base: Path, *, details: bool = True) -> FileCrsStore:
    """A fresh store holding a copy of the committed fixture catalog, and its details unless told not."""
    _copies[0] += 1
    directory = base / f"crs-store-{_copies[0]}"
    directory.mkdir()
    shutil.copy(CRS_FIXTURES / "catalog.json", directory / "catalog.json")
    if details:
        shutil.copy(CRS_FIXTURES / "details.json", directory / "details.json")
    return FileCrsStore(directory)


def crs_over(
    transport: httpx.AsyncBaseTransport,
    store: FileCrsStore,
    *,
    api_data_gov_key: str | None = API_DATA_GOV_KEY,
    clock: FixedClock | None = None,
    sleep: Callable[[float], Any] | None = None,
    pace: Pace | None = None,
) -> CrsProvider:
    """The adapter exactly as the registry builds it, over `transport` and `store`."""
    extra: dict[str, Any] = {}
    if sleep is not None:
        extra["sleep"] = sleep
    if pace is not None:
        extra["pace"] = pace
    factory = crs_factory(
        HttpSettings(),
        version=VERSION,
        clock=clock or FixedClock(),
        store=store,
        transport=transport,
        **extra,
    )
    return factory(provider_settings(api_data_gov_key=api_data_gov_key))


def answers(table: dict[str, httpx.Response], seen: list[httpx.Request]) -> httpx.MockTransport:
    """A transport that answers each URL from `table` and fails the test on any other request."""

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        url = str(request.url)
        assert url in table, f"an unexpected request: {request.method} {url}"
        return table[url]

    return httpx.MockTransport(handle)


def body(name: str) -> bytes:
    return (CRS_FIXTURES / name).read_bytes()


def json_response(content: bytes | dict[str, Any], status: int = 200) -> httpx.Response:
    raw = content if isinstance(content, bytes) else json.dumps(content).encode()
    return httpx.Response(status, headers={"content-type": "application/json"}, content=raw)


def detail_url(report: str) -> str:
    return f"https://api.congress.gov/v3/crsreport/{report}?format=json"


def recorded_table() -> dict[str, httpx.Response]:
    """The answers of the recorded autonomous-weapon search, by URL."""
    return {
        UPDATE_URL: json_response(body("update_page.body.json")),
        detail_url("R48999"): json_response(body("detail_R48999.body.json")),
        detail_url("IF11150"): json_response(body("detail_IF11150.body.json")),
    }


def an_entry(**fields: Any) -> CatalogEntry:
    values: dict[str, Any] = {
        "id": "R10001",
        "title": "A Title",
        "publish_date": datetime(2025, 3, 4, 5, tzinfo=UTC),
        "update_date": datetime(2025, 3, 5, tzinfo=UTC),
        "version": 1,
        **fields,
    }
    return CatalogEntry(**values)


def a_catalog(*entries: CatalogEntry) -> CrsCatalog:
    return CrsCatalog(updated_through=datetime(2026, 12, 1, tzinfo=UTC), reports={e.id: e for e in entries})


def a_detail(**fields: Any) -> ReportDetail:
    values: dict[str, Any] = {
        "id": "R10001",
        "version": 1,
        "pdf_url": "https://www.congress.gov/crs_external_products/R/PDF/R10001/R10001.1.pdf",
        **fields,
    }
    return ReportDetail(**values)


# --------------------------------------------------------------------------------------------
# A list item and a detail, read
# --------------------------------------------------------------------------------------------


def test_crs_list_item_maps_to_a_catalog_entry() -> None:
    item = {
        "contentType": "Reports",
        "id": "R43083",
        "publishDate": "2025-02-05T11:34:25Z",
        "status": "Active",
        "title": "  SBA Assistance to Small Business Startups  ",
        "updateDate": "2025-02-07T01:36:49Z",
        "url": "https://api.congress.gov/v3/crsreport/R43083",
        "version": 145,
    }
    assert entry_from_item(item) == CatalogEntry(
        id="R43083",
        title="SBA Assistance to Small Business Startups",
        publish_date=datetime(2025, 2, 5, 11, 34, 25, tzinfo=UTC),
        update_date=datetime(2025, 2, 7, 1, 36, 49, tzinfo=UTC),
        version=145,
        content_type="Reports",
        status="Active",
    )


@pytest.mark.parametrize(
    "change",
    [
        {"id": None},
        {"id": ""},
        {"title": "   "},
        {"title": None},
        {"updateDate": "yesterday"},
        {"updateDate": None},
        {"version": "two"},
        {"id": "../catalog"},
        {"id": "R 43083"},
    ],
    ids=[
        "no-id",
        "empty-id",
        "blank-title",
        "no-title",
        "bad-update",
        "no-update",
        "bad-version",
        "path",
        "space",
    ],
)
def test_crs_list_item_without_a_usable_id_title_update_date_or_version_is_left_out(
    change: dict[str, Any],
) -> None:
    item = {"id": "R43083", "title": "A Title", "updateDate": "2025-02-07T01:36:49Z", "version": 2, **change}
    assert entry_from_item(item) is None


def test_crs_list_item_without_a_publish_date_is_kept_undated() -> None:
    entry = entry_from_item(
        {"id": "RS20001", "title": "A Title", "updateDate": "2025-02-07T01:36:49Z", "version": 1}
    )
    assert entry is not None and entry.publish_date is None


def test_crs_detail_is_read_wrapped_in_crsreport_or_as_the_documented_object() -> None:
    wrapped = json.loads(body("detail_R48999.body.json"))
    documented = json.loads(body("detail_IF11150.body.json"))
    assert detail_from_document(wrapped) == ReportDetail(
        id="R48999",
        version=1,
        authors=("Jordan A. Example", "Casey B. Sample"),
        topics=("Defense", "International Law"),
        summary="An invented summary of a report on autonomous weapon systems.\nIts second line.",
        pdf_url="https://www.congress.gov/crs_external_products/R/PDF/R48999/R48999.1.pdf",
    )
    assert detail_from_document(documented) == ReportDetail(
        id="IF11150",
        version=13,
        authors=("Kelley M. Example",),
        topics=("Defense", "Science & Technology"),
        summary="An invented summary of the primer's thirteenth version.",
        pdf_url="https://www.congress.gov/crs_external_products/IF/PDF/IF11150/IF11150.13.pdf",
    )


@pytest.mark.parametrize(
    "document",
    [
        [],
        "text",
        {"request": {}},
        {"CRSReport": "x"},
        {"CRSReport": {"id": "R1"}},
        {"id": "R1", "version": "x"},
    ],
    ids=["list", "text", "neither", "not-an-object", "no-version", "bad-version"],
)
def test_crs_detail_that_names_no_report_and_version_is_none(document: object) -> None:
    assert detail_from_document(document) is None


@pytest.mark.parametrize(
    ("formats", "expected"),
    [
        ([{"format": "HTML", "url": "https://www.congress.gov/crs-product/R1"}], None),
        ([{"format": "PDF", "url": "http://www.congress.gov/crs_external_products/R/PDF/R1/R1.1.pdf"}], None),
        ([{"format": "PDF", "url": "https://www.congress.gov/crs-product/R1"}], None),
        ([{"format": "PDF", "url": "not a url.pdf"}], None),
        ([{"format": "Word", "url": "https://www.congress.gov/crs_external_products/R/R1.1.pdf"}], None),
        (
            [
                {"format": "HTML", "url": "https://www.congress.gov/crs-product/R1"},
                {"format": "pdf", "url": "https://www.congress.gov/crs_external_products/R/PDF/R1/R1.1.PDF"},
            ],
            "https://www.congress.gov/crs_external_products/R/PDF/R1/R1.1.PDF",
        ),
        ("PDF", None),
    ],
    ids=[
        "html-only",
        "plain-http",
        "pdf-labelled-web-page",
        "not-a-url",
        "pdf-path-not-labelled-pdf",
        "pdf-after-html",
        "not-a-list",
    ],
)
def test_crs_detail_pdf_url_is_an_https_pdf_the_api_returns_and_never_a_web_page(
    formats: object, expected: str | None
) -> None:
    detail = detail_from_document({"id": "R1", "version": 1, "formats": formats})
    assert detail is not None and detail.pdf_url == expected


def test_crs_candidate_is_the_pdf_from_the_crs_dated_to_its_day() -> None:
    entry = an_entry(publish_date=datetime(2025, 3, 4, 23, 30, tzinfo=UTC))
    detail = a_detail(authors=("A. Writer",), summary="What it says.")
    assert candidate_from(entry, detail) == CandidateResult(
        provider="crs",
        provider_record_id="R10001",
        title="A Title",
        url="https://www.congress.gov/crs_external_products/R/PDF/R10001/R10001.1.pdf",
        open_access_url="https://www.congress.gov/crs_external_products/R/PDF/R10001/R10001.1.pdf",
        open_access=True,
        source_type=SourceType.GOVERNMENT,
        authors=("A. Writer",),
        publication="Congressional Research Service",
        published_at=datetime(2025, 3, 4, tzinfo=UTC),
        date_precision=DatePrecision.DAY,
        snippet="What it says.",
    )
    assert PUBLICATION == "Congressional Research Service"


def test_crs_hit_whose_detail_has_no_pdf_is_not_a_candidate() -> None:
    assert candidate_from(an_entry(), a_detail(pdf_url=None)) is None


def test_crs_undated_hit_is_a_candidate_with_no_date() -> None:
    candidate = candidate_from(an_entry(publish_date=None), a_detail())
    assert candidate is not None and (candidate.published_at, candidate.date_precision) == (None, None)


# --------------------------------------------------------------------------------------------
# Which catalog entries a query matches
# --------------------------------------------------------------------------------------------


def query(text: str, **filters: Any) -> ProviderQuery:
    return ProviderQuery(query=text, filters=SearchFilters(**filters))


def test_crs_every_term_must_be_a_whole_word_of_the_title_with_no_stemming() -> None:
    catalog = a_catalog(
        an_entry(id="R1", title="Lethal Autonomous Weapon Systems"),
        an_entry(id="R2", title="Autonomous Weapons in the NDAA"),
        an_entry(id="R3", title="Autonomous Vehicles"),
        an_entry(id="R4", title="Semiautonomous Weapon Programs"),
    )
    assert [entry.id for entry in matching_entries(catalog, {}, query("autonomous weapon"))] == ["R1"]


def test_crs_quoted_phrase_must_appear_as_a_phrase() -> None:
    catalog = a_catalog(
        an_entry(id="R1", title="Artificial Intelligence and National Security"),
        an_entry(id="R2", title="Intelligence Community Use of Artificial Sweeteners"),
    )
    assert [e.id for e in matching_entries(catalog, {}, query('"artificial intelligence"'))] == ["R1"]


def test_crs_term_matches_the_topics_of_a_detail_cached_for_the_reports_version_only() -> None:
    catalog = a_catalog(
        an_entry(id="R1", title="Drone Swarms", version=4),
        an_entry(id="R2", title="Drone Procurement", version=2),
        an_entry(id="R3", title="Drone Exports", version=1),
    )
    details = {
        "R1": a_detail(id="R1", version=4, topics=("Defense",)),
        "R2": a_detail(id="R2", version=1, topics=("Defense",)),
    }
    assert [e.id for e in matching_entries(catalog, details, query("drone defense"))] == ["R1"]


def test_crs_window_is_on_the_publish_date_and_an_undated_entry_only_without_one() -> None:
    catalog = a_catalog(
        an_entry(id="R1", title="Drones", publish_date=datetime(2023, 12, 31, tzinfo=UTC)),
        an_entry(id="R2", title="Drones", publish_date=datetime(2024, 1, 1, tzinfo=UTC)),
        an_entry(id="R3", title="Drones", publish_date=datetime(2024, 7, 1, tzinfo=UTC)),
        an_entry(id="R4", title="Drones", publish_date=None),
    )
    windowed = query(
        "drones", since=datetime(2024, 1, 1, tzinfo=UTC), until=datetime(2024, 6, 30, tzinfo=UTC)
    )
    assert [e.id for e in matching_entries(catalog, {}, windowed)] == ["R2"]
    assert {e.id for e in matching_entries(catalog, {}, query("drones"))} == {"R1", "R2", "R3", "R4"}


def test_crs_hits_are_newest_first_ties_by_id_and_undated_last() -> None:
    day = datetime(2025, 1, 1, tzinfo=UTC)
    catalog = a_catalog(
        an_entry(id="R9", title="Drones", publish_date=None),
        an_entry(id="R2", title="Drones", publish_date=day),
        an_entry(id="R1", title="Drones", publish_date=day),
        an_entry(id="R5", title="Drones", publish_date=day + timedelta(days=1)),
    )
    assert [e.id for e in matching_entries(catalog, {}, query("drones"))] == ["R5", "R1", "R2", "R9"]


def test_crs_query_of_no_words_matches_nothing() -> None:
    catalog = a_catalog(an_entry(id="R1", title="Drones"))
    assert matching_entries(catalog, {}, query('  ""  ')) == []


# --------------------------------------------------------------------------------------------
# A search: the update, the details, the store
# --------------------------------------------------------------------------------------------


async def test_crs_search_maps_the_recorded_search_and_sends_the_key_only_in_its_header(
    tmp_path: Path,
) -> None:
    seen: list[httpx.Request] = []
    provider = crs_over(answers(recorded_table(), seen), fixture_store(tmp_path))

    response = await provider.search(AUTONOMOUS_WEAPON)

    assert [result.provider_record_id for result in response.results] == ["R48999", "IF11150", "LSB11000"]
    assert not response.partial
    assert sorted(str(request.url) for request in seen) == sorted(
        [UPDATE_URL, detail_url("R48999"), detail_url("IF11150")]
    )
    assert all(request.headers["X-Api-Key"] == API_DATA_GOV_KEY for request in seen)
    assert all(API_DATA_GOV_KEY not in str(request.url) for request in seen)
    assert all(request.url.host == API_HOST and request.method == "GET" for request in seen)


async def test_crs_search_saves_the_updated_catalog_and_the_details_it_fetched(tmp_path: Path) -> None:
    store = fixture_store(tmp_path)
    provider = crs_over(answers(recorded_table(), []), store)

    await provider.search(AUTONOMOUS_WEAPON)

    catalog = store.load_catalog()
    assert catalog is not None
    assert catalog.updated_through == datetime(2026, 12, 4, 9, 15, tzinfo=UTC), "the newest update date read"
    assert len(catalog.reports) == 7, "six committed and R48999; the two unusable items left out"
    assert (catalog.reports["IF11150"].version, catalog.reports["R48999"].version) == (13, 1)
    details = store.load_details()
    assert {report: detail.version for report, detail in details.items()} == {
        "IF11150": 13,
        "LSB11000": 3,
        "R48999": 1,
    }


async def test_crs_detail_cached_for_the_version_is_not_asked_again(tmp_path: Path) -> None:
    store = fixture_store(tmp_path)
    await crs_over(answers(recorded_table(), []), store).search(AUTONOMOUS_WEAPON)
    seen: list[httpx.Request] = []
    later_update = UPDATE_URL.replace("2026-12-01T00%3A00%3A00Z", "2026-12-04T09%3A15%3A00Z")

    again = await crs_over(answers({later_update: json_response(EMPTY_PAGE)}, seen), store).search(
        AUTONOMOUS_WEAPON
    )

    assert [str(request.url) for request in seen] == [later_update], "one update, and no detail call"
    assert [result.provider_record_id for result in again.results] == ["R48999", "IF11150", "LSB11000"]


async def test_crs_queries_of_one_search_share_one_update(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []
    table = {**recorded_table(), detail_url("IF12000"): json_response(body("detail_IF11150.body.json"))}
    provider = crs_over(answers(table, seen), fixture_store(tmp_path))
    other = ProviderQuery(query="lethal autonomous", filters=SearchFilters(max_results=2))

    await asyncio.gather(provider.search(AUTONOMOUS_WEAPON), provider.search(other))

    assert [str(request.url) for request in seen].count(UPDATE_URL) == 1
    assert [str(request.url) for request in seen].count(detail_url("IF11150")) == 1, (
        "one detail call per report"
    )


async def test_crs_update_reads_every_full_page_and_stops_at_a_short_one(tmp_path: Path) -> None:
    def page(offset: int, count: int) -> list[dict[str, Any]]:
        return [
            {
                "id": f"R{70000 + offset + n}",
                "title": f"Unrelated Topic {offset + n}",
                "publishDate": "2026-12-02T05:00:00Z",
                "updateDate": "2026-12-02T06:00:00Z",
                "version": 1,
            }
            for n in range(count)
        ]

    second = UPDATE_URL.replace("offset=0", f"offset={LIST_PAGE_SIZE}")
    table = {
        UPDATE_URL: json_response({"CRSReports": page(0, LIST_PAGE_SIZE)}),
        second: json_response({"CRSReports": page(LIST_PAGE_SIZE, 3)}),
    }
    seen: list[httpx.Request] = []
    store = fixture_store(tmp_path)

    response = await crs_over(answers(table, seen), store).search(query("hypersonic"))

    assert [str(request.url) for request in seen] == [UPDATE_URL, second]
    catalog = store.load_catalog()
    assert catalog is not None and len(catalog.reports) == 6 + LIST_PAGE_SIZE + 3
    assert catalog.updated_through == datetime(2026, 12, 2, 6, tzinfo=UTC)
    assert not response.partial


async def test_crs_update_too_far_behind_for_one_search_keeps_its_date_and_says_to_refresh(
    tmp_path: Path,
) -> None:
    full = {
        "CRSReports": [
            {"id": f"R{80000 + n}", "title": "Unrelated", "updateDate": "2026-12-02T06:00:00Z", "version": 1}
            for n in range(LIST_PAGE_SIZE)
        ]
    }
    table = {
        UPDATE_URL.replace("offset=0", f"offset={page * LIST_PAGE_SIZE}"): json_response(full)
        for page in range(MAX_UPDATE_PAGES_PER_SEARCH)
    }
    table |= {
        detail_url("IF12000"): json_response(
            {
                "id": "IF12000",
                "version": 1,
                "formats": [
                    {
                        "format": "PDF",
                        "url": "https://www.congress.gov/crs_external_products/IF/PDF/IF12000/IF12000.1.pdf",
                    }
                ],
            }
        )
    }
    store = fixture_store(tmp_path)

    response = await crs_over(answers(table, []), store).search(AUTONOMOUS_WEAPON)

    assert response.partial
    assert response.error == (
        f"crs: the catalog is more than {MAX_UPDATE_PAGES_PER_SEARCH * LIST_PAGE_SIZE} updates behind; "
        "run `debate-research crs refresh`"
    )
    catalog = store.load_catalog()
    assert catalog is not None and catalog.updated_through == datetime(2026, 12, 1, tzinfo=UTC)
    assert [result.provider_record_id for result in response.results] == ["IF11150", "LSB11000", "IF12000"]


async def test_crs_detail_that_fails_leaves_its_hit_out_and_the_answer_partial(tmp_path: Path) -> None:
    table = {**recorded_table(), detail_url("R48999"): json_response(b"", status=503)}

    response = await crs_over(answers(table, []), fixture_store(tmp_path)).search(AUTONOMOUS_WEAPON)

    assert [result.provider_record_id for result in response.results] == ["IF11150", "LSB11000"]
    assert response.partial and response.error == "crs: no detail for R48999: HTTP 503"


async def test_crs_detail_rate_limited_sends_no_further_detail_call(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []
    table = {
        **recorded_table(),
        detail_url("R48999"): json_response({"error": {"code": "OVER_RATE_LIMIT"}}, status=429),
        detail_url("IF11150"): json_response({"error": {"code": "OVER_RATE_LIMIT"}}, status=429),
    }
    one_at_a_time = Pace(requests=1000, interval_seconds=1.0, burst=1000, concurrency=1)

    response = await crs_over(answers(table, seen), fixture_store(tmp_path), pace=one_at_a_time).search(
        AUTONOMOUS_WEAPON
    )

    details_sent = [str(r.url) for r in seen if str(r.url) != UPDATE_URL]
    assert len(details_sent) == 1, details_sent
    assert [result.provider_record_id for result in response.results] == ["LSB11000"]
    assert response.partial and response.error is not None and "rate limited" in response.error


async def test_crs_detail_with_no_pdf_leaves_its_hit_out_without_making_the_answer_partial(
    tmp_path: Path,
) -> None:
    no_pdf = json.loads(body("detail_R48999.body.json"))
    no_pdf["CRSReport"]["formats"] = [
        {"format": "HTML", "url": "https://www.congress.gov/crs-product/R48999"}
    ]
    table = {**recorded_table(), detail_url("R48999"): json_response(no_pdf)}

    response = await crs_over(answers(table, []), fixture_store(tmp_path)).search(AUTONOMOUS_WEAPON)

    assert [result.provider_record_id for result in response.results] == ["IF11150", "LSB11000"]
    assert not response.partial


async def test_crs_detail_calls_wait_for_the_pace_and_one_too_late_is_not_sent(tmp_path: Path) -> None:
    clock = FixedClock()

    async def sleep(seconds: float) -> None:
        clock.advance(timedelta(seconds=seconds))
        await asyncio.sleep(0)

    seen: list[httpx.Request] = []
    pace = Pace(requests=1, interval_seconds=60.0, concurrency=1)
    provider = crs_over(
        answers(recorded_table(), seen), fixture_store(tmp_path), clock=clock, sleep=sleep, pace=pace
    )

    response = await provider.search(AUTONOMOUS_WEAPON)

    assert [str(r.url) for r in seen] == [UPDATE_URL], "the update took the pace's one start a minute"
    assert [result.provider_record_id for result in response.results] == ["LSB11000"]
    assert response.partial and response.error is not None and "not asked" in response.error


def test_crs_pace_keeps_within_the_api_limit_of_5000_requests_an_hour() -> None:
    """The README's limit; `burst` divides `requests`, so no hour holds more than `requests` starts."""
    assert CRS_PACE.requests * 3600 / CRS_PACE.interval_seconds <= 5000
    assert CRS_PACE.concurrency is not None


async def test_crs_query_of_no_words_asks_nothing_and_answers_empty(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []
    response = await crs_over(answers({}, seen), fixture_store(tmp_path)).search(query('"" '))
    assert (response.results, seen, response.partial) == ((), [], False)


async def test_crs_update_429_is_rate_limited_and_nothing_else_is_sent(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []
    refused = json_response({"error": {"code": "OVER_RATE_LIMIT", "message": "rate limit"}}, status=429)
    provider = crs_over(answers({UPDATE_URL: refused}, seen), fixture_store(tmp_path))
    with pytest.raises(ProviderRateLimited):
        await provider.search(AUTONOMOUS_WEAPON)
    assert [str(r.url) for r in seen] == [UPDATE_URL]


async def test_crs_refused_key_is_unavailable_and_never_names_the_key(tmp_path: Path) -> None:
    refused = json_response({"error": {"code": "API_KEY_INVALID"}}, status=403)
    provider = crs_over(answers({UPDATE_URL: refused}, []), fixture_store(tmp_path))
    with pytest.raises(ProviderUnavailable) as raised:
        await provider.search(AUTONOMOUS_WEAPON)
    assert API_DATA_GOV_KEY not in f"{raised.value} {raised.value!r}"


async def test_crs_redirect_is_unavailable_and_followed_nowhere(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []
    moved = httpx.Response(302, headers={"location": "https://www.congress.gov/crs-products"})
    provider = crs_over(answers({UPDATE_URL: moved}, seen), fixture_store(tmp_path))
    with pytest.raises(ProviderUnavailable, match="redirect"):
        await provider.search(AUTONOMOUS_WEAPON)
    assert [str(r.url) for r in seen] == [UPDATE_URL]


@pytest.mark.parametrize("content", [b"<html>not json</html>", b'{"CRSReports": "none"}', b"[]"])
async def test_crs_update_that_cannot_be_read_is_unavailable_and_moves_nothing(
    tmp_path: Path, content: bytes
) -> None:
    store = fixture_store(tmp_path)
    provider = crs_over(answers({UPDATE_URL: json_response(content)}, []), store)
    with pytest.raises(ProviderUnavailable, match="unreadable"):
        await provider.search(AUTONOMOUS_WEAPON)
    catalog = store.load_catalog()
    assert catalog is not None and catalog.updated_through == datetime(2026, 12, 1, tzinfo=UTC)


async def test_crs_unreadable_catalog_is_unavailable_and_names_the_refresh(tmp_path: Path) -> None:
    store = fixture_store(tmp_path)
    (store.directory / "catalog.json").write_text("{not json", encoding="utf-8")
    seen: list[httpx.Request] = []
    with pytest.raises(ProviderUnavailable, match=r"run `debate-research crs refresh`"):
        await crs_over(answers({}, seen), store).search(AUTONOMOUS_WEAPON)
    assert seen == []


def test_crs_store_round_trips_a_catalog_and_details(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "new")
    assert (store.has_catalog(), store.load_catalog(), store.load_details()) == (False, None, {})
    catalog = a_catalog(an_entry())
    store.save_catalog(catalog)
    store.save_details({"R10001": a_detail()})
    assert (store.has_catalog(), store.load_catalog(), store.load_details()) == (
        True,
        catalog,
        {"R10001": a_detail()},
    )
    assert sorted(path.name for path in store.directory.iterdir()) == ["catalog.json", "details.json"]


def test_crs_committed_fixture_catalog_is_one_the_store_reads() -> None:
    catalog = FileCrsStore(CRS_FIXTURES).load_catalog()
    assert catalog is not None and len(catalog.reports) == 6
    assert len(FileCrsStore(CRS_FIXTURES).load_details()) == 2


# --------------------------------------------------------------------------------------------
# The factory and the registry
# --------------------------------------------------------------------------------------------


def crs_registry(
    store: FileCrsStore, transport: httpx.AsyncBaseTransport, **settings: Any
) -> ProviderRegistry:
    factory = crs_factory(
        HttpSettings(), version=VERSION, clock=FixedClock(), store=store, transport=transport
    )
    return ProviderRegistry.from_settings(
        provider_settings(SearchProviderName.CRS, **settings),
        {SearchProviderName.CRS: factory},
        clock=FixedClock(),
    )


@pytest.mark.parametrize("key", [None, "", "  "], ids=["unset", "empty", "spaces"])
def test_crs_key_missing_leaves_it_unbuilt_and_recorded_not_configured(
    tmp_path: Path, key: str | None
) -> None:
    registry = crs_registry(fixture_store(tmp_path), answers({}, []), api_data_gov_key=key)
    assert (registry.names, dict(registry.not_configured)) == ((), {"crs": MISSING_KEY})


def test_crs_catalog_missing_leaves_it_unbuilt_and_names_the_refresh_command(tmp_path: Path) -> None:
    registry = crs_registry(FileCrsStore(tmp_path / "empty"), answers({}, []))
    assert (registry.names, dict(registry.not_configured)) == ((), {"crs": MISSING_CATALOG})


def test_crs_key_present_and_catalog_filled_builds_it(tmp_path: Path) -> None:
    registry = crs_registry(fixture_store(tmp_path), answers({}, []))
    assert (registry.names, dict(registry.not_configured)) == (("crs",), {})


def test_crs_repr_says_a_key_is_configured_and_nothing_more(tmp_path: Path) -> None:
    assert repr(crs_over(answers({}, []), fixture_store(tmp_path))) == "CrsProvider(api_key=configured)"


def test_crs_is_a_provider_only_a_topic_enables() -> None:
    assert SearchProviderName.CRS.value == "crs"
    assert SearchProviderName.CRS in TOPIC_ENABLED_PROVIDERS


@pytest.mark.usefixtures("bare_protected_loggers")
async def test_crs_key_reaches_no_log_line_error_repr_or_snapshot(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    surfaces: list[str] = []
    for answer in (
        recorded_table(),
        {UPDATE_URL: json_response({"error": {"code": "OVER_RATE_LIMIT"}}, status=429)},
        {UPDATE_URL: json_response({"error": {"code": "API_KEY_INVALID"}}, status=403)},
        {UPDATE_URL: json_response(b"<html>", status=200)},
    ):
        registry = crs_registry(fixture_store(tmp_path), answers(answer, []))
        provider = registry.get("crs")
        surfaces += [repr(registry), repr(provider), repr(registry.providers[0])]
        try:
            await provider.search(AUTONOMOUS_WEAPON)
        except (ProviderRateLimited, ProviderUnavailable) as error:
            surfaces += [str(error), repr(error), str(error.__cause__), repr(error.__cause__)]
        surfaces += [snapshot.model_dump_json() for snapshot in registry.health()]
    logger.warning("adapter state: key=%s", API_DATA_GOV_KEY)
    surfaces += [record.getMessage() for record in caplog.records]

    assert any("HTTP Request: GET https://api.congress.gov/v3/crsreport" in text for text in surfaces)
    assert any("adapter state: key=***" in text for text in surfaces)
    assert not [text for text in surfaces if API_DATA_GOV_KEY in text or CONTACT_EMAIL in text]


# --------------------------------------------------------------------------------------------
# Asked only on a topic that lists it
# --------------------------------------------------------------------------------------------

MILITARY_AI: Final = "ld-2027-jan-feb-military-ai"
CRS_TOPICS: Final = SearchTopics(
    known=(MILITARY_AI, "policy-2026-27-nhi"),
    providers={MILITARY_AI: frozenset({"govinfo", "crs"}), "policy-2026-27-nhi": frozenset({"govinfo"})},
)


def stand_in(name: str) -> Callable[[ProviderSettings], SearchProvider]:
    result = CandidateResult(provider=name, title=f"From {name}", url=f"https://{name}.example.org/1")
    return lambda _: FakeSearchProvider(name, default_results=(result,))


async def crs_fan_out(
    request: SearchRequest, *enabled: SearchProviderName
) -> list[tuple[str, ProviderOutcome]]:
    registry = ProviderRegistry.from_settings(
        provider_settings(*enabled), {name: stand_in(name.value) for name in enabled}, clock=FixedClock()
    )
    stage = FanOutStage(registry, clock=FixedClock(), deadline_seconds=5, topics=CRS_TOPICS)
    state = await stage.run(SearchState.start(new_id(), request))
    return [(status.provider, status.outcome) for status in state.provider_statuses]


ENABLED: Final = (SearchProviderName.OPENALEX, SearchProviderName.GOVINFO, SearchProviderName.CRS)


async def test_crs_is_asked_on_a_topic_that_lists_it() -> None:
    outcomes = await crs_fan_out(SearchRequest(query="q", topic_id=MILITARY_AI), *ENABLED)
    assert outcomes == [
        ("openalex", ProviderOutcome.OK),
        ("govinfo", ProviderOutcome.OK),
        ("crs", ProviderOutcome.OK),
    ]


@pytest.mark.parametrize("topic", [None, "policy-2026-27-nhi"], ids=["no-topic", "topic-without-it"])
async def test_crs_is_not_asked_on_a_search_whose_topic_does_not_list_it(topic: str | None) -> None:
    outcomes = await crs_fan_out(SearchRequest(query="q", topic_id=topic), *ENABLED)
    assert "crs" not in [name for name, _ in outcomes]


async def test_crs_on_its_topic_is_not_asked_unless_settings_enable_it() -> None:
    outcomes = await crs_fan_out(
        SearchRequest(query="q", topic_id=MILITARY_AI),
        SearchProviderName.OPENALEX,
        SearchProviderName.GOVINFO,
    )
    assert [name for name, _ in outcomes] == ["openalex", "govinfo"]


def test_crs_feed_file_may_list_it_as_a_government_provider(tmp_path: Path) -> None:
    path = tmp_path / "a-topic.yaml"
    path.write_text(
        "topic: a-topic\ndescription: A topic.\nsearch_topics: [a-search-topic]\n"
        "government_providers: [govinfo, crs]\n",
        encoding="utf-8",
    )
    assert load_feed_config(path).government_providers == (SearchProviderName.GOVINFO, SearchProviderName.CRS)


# --------------------------------------------------------------------------------------------
# The refresh the operator runs
# --------------------------------------------------------------------------------------------


def refresh_over(
    store: FileCrsStore,
    transport: httpx.AsyncBaseTransport,
    *,
    page_size: int = 2,
    key: str | None = API_DATA_GOV_KEY,
) -> Any:
    factory = crs_refresh_factory(
        HttpSettings(),
        version=VERSION,
        clock=FixedClock(),
        store=store,
        transport=transport,
        page_size=page_size,
    )
    return factory(provider_settings(api_data_gov_key=key))


def list_url(offset: int, *, page_size: int = 2, since: str | None = None) -> str:
    since_part = f"&fromDateTime={since}" if since is not None else ""
    return f"{CRS_LIST_URL}?format=json{since_part}&limit={page_size}&offset={offset}"


def items(*numbers: int, updated: str = "2026-11-0{n}T10:00:00Z") -> dict[str, Any]:
    return {
        "CRSReports": [
            {
                "id": f"R{number}",
                "title": f"Report {number}",
                "publishDate": "2026-10-01T04:00:00Z",
                "updateDate": updated.format(n=number % 9 + 1),
                "version": 1,
            }
            for number in numbers
        ]
    }


async def test_crs_refresh_with_no_catalog_lists_every_page_from_the_start(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "new")
    seen: list[httpx.Request] = []
    table = {
        list_url(0): json_response(items(1, 2)),
        list_url(2): json_response(items(3, 4)),
        list_url(4): json_response(items(5)),
    }
    refresh = refresh_over(store, answers(table, seen))

    summary = await refresh.refresh()
    await refresh.aclose()

    assert [str(request.url) for request in seen] == [list_url(0), list_url(2), list_url(4)]
    assert all(request.headers["X-Api-Key"] == API_DATA_GOV_KEY for request in seen)
    assert summary == CatalogRefreshSummary(
        full=True,
        pages=3,
        listed=5,
        added=5,
        changed=0,
        reports=5,
        updated_through=datetime(2026, 11, 6, 10, tzinfo=UTC),
    )
    catalog = store.load_catalog()
    assert catalog is not None and sorted(catalog.reports) == ["R1", "R2", "R3", "R4", "R5"]
    assert catalog.updated_through == datetime(2026, 11, 6, 10, tzinfo=UTC)


async def test_crs_refresh_with_a_catalog_asks_only_for_the_updates_since_its_update_date(
    tmp_path: Path,
) -> None:
    store = fixture_store(tmp_path)
    seen: list[httpx.Request] = []
    since = "2026-12-01T00%3A00%3A00Z"
    page = json.loads(body("update_page.body.json"))
    table = {list_url(0, since=since, page_size=250): json_response(page)}

    summary = await refresh_over(store, answers(table, seen), page_size=250).refresh()

    assert [str(request.url) for request in seen] == [list_url(0, since=since, page_size=250)]
    assert summary == CatalogRefreshSummary(
        full=False,
        pages=1,
        listed=2,
        added=1,
        changed=1,
        reports=7,
        updated_through=datetime(2026, 12, 4, 9, 15, tzinfo=UTC),
    )


async def test_crs_refresh_that_fails_part_way_saves_nothing_and_raises(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "new")
    table = {list_url(0): json_response(items(1, 2)), list_url(2): json_response(b"", status=503)}
    with pytest.raises(ProviderUnavailable):
        await refresh_over(store, answers(table, [])).refresh()
    assert not store.has_catalog()


async def test_crs_refresh_page_that_cannot_be_read_saves_nothing(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "new")
    with pytest.raises(ProviderUnavailable, match="unreadable"):
        await refresh_over(store, answers({list_url(0): json_response(b"<html>")}, [])).refresh()
    assert not store.has_catalog()


@pytest.mark.parametrize("key", [None, " "], ids=["unset", "spaces"])
def test_crs_refresh_without_a_key_is_not_configured(tmp_path: Path, key: str | None) -> None:
    with pytest.raises(ProviderNotConfigured) as raised:
        refresh_over(FileCrsStore(tmp_path / "new"), answers({}, []), key=key)
    assert raised.value.reason == MISSING_KEY


# --------------------------------------------------------------------------------------------
# The shared contract kit
# --------------------------------------------------------------------------------------------


def replay_with_respx(build: Callable[[httpx.AsyncBaseTransport], SearchProvider]) -> ReplayFactory:
    """Serve a recording's exchanges through respx, and nothing else (a copy of test_government.py's)."""

    def replay(recording: Recording) -> ReplayedProvider:
        router = respx.MockRouter(assert_all_called=False, assert_all_mocked=True)
        failures: dict[SentRequest, TransportFailure] = {}
        for exchange in recording.exchanges:
            if exchange.failure is not None:
                failures[SentRequest(exchange.method.upper(), exchange.url)] = exchange.failure
            elif exchange.response is not None:
                answer = exchange.response
                router.route(method=exchange.method, url=exchange.url).return_value = httpx.Response(
                    answer.status, headers=answer.headers, content=answer.body
                )
        sent: list[SentRequest] = []

        async def transport(request: httpx.Request) -> httpx.Response:
            this = SentRequest(request.method, str(request.url))
            sent.append(this)
            failure = failures.get(this)
            if failure is TransportFailure.TIMEOUT:
                raise httpx.ReadTimeout("timed out", request=request)
            if failure is TransportFailure.CONNECTION_ERROR:
                raise httpx.ConnectError("connection refused", request=request)
            return await router.async_handler(request)

        return ReplayedProvider(build(httpx.MockTransport(transport)), lambda: tuple(sent))

    return replay


class TestCrsProvider(SearchProviderContract):
    """CRS on the recorded autonomous-weapon search, over a copy of the committed fixture catalog."""

    @pytest.fixture
    def recording(self) -> Recording:
        return load_recording(CRS_FIXTURES / "search_results.json")

    @pytest.fixture
    def replay(self, tmp_path: Path) -> ReplayFactory:
        return replay_with_respx(lambda transport: crs_over(transport, fixture_store(tmp_path)))

    @pytest.fixture
    def secrets(self) -> tuple[str, ...]:
        return (API_DATA_GOV_KEY, CONTACT_EMAIL)

    @pytest.fixture
    def max_attempts(self) -> int:
        """The adapter never retries a request."""
        return 1


class TestCrsProviderOnAnEmptyResult(TestCrsProvider):
    """A search the catalog and its update have nothing for."""

    @pytest.fixture
    def recording(self) -> Recording:
        return load_recording(CRS_FIXTURES / "search_empty.json")
