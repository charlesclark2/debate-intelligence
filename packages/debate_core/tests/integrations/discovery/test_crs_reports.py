"""CRS products through the Congress.gov API, searched in a local title catalog (v1-e07-t12, v1-e07-t36).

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
from debate_core.application.errors import DomainError, ProviderRateLimited, ProviderUnavailable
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
    RecordedResponse,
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
from debate_core.testing.virtual_time import EventLoopClock, run_in_virtual_time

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
HELD_HITS: Final = ["IF11150", "LSB11000", "IF12000"]
"""What :data:`AUTONOMOUS_WEAPON` matches in the committed fixture catalog as it is on disk, without the
update's R48999; the first two details are cached for it, IF12000's is not."""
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


def held_note(why: str) -> str:
    """What an answer from the committed fixture catalog says when its update could not be read."""
    return (
        f"crs: the updates could not be read ({why}); searched the catalog as updated through "
        "2026-12-01 00:00 UTC; run `debate-research crs refresh` to catch it up"
    )


def pdf_detail(report: str, **fields: Any) -> dict[str, Any]:
    """A detail answer in the shape read live on 2026-12-22: `currentVersion`, and no `version`."""
    url = f"https://www.congress.gov/crs_external_products/R/PDF/{report}/{report}.1.pdf"
    return {
        "CRSReport": {
            "id": report,
            "currentVersion": 1,
            "formats": [{"format": "PDF", "url": url}],
            "topics": [{"topic": "Defense"}],
            **fields,
        }
    }


def left_out(count: str, words: str = '"autonomous weapon"') -> str:
    """How an answer that left reports out ends: how many, and the command that reads their details."""
    return (
        f"crs: {count} left out, run `debate-research crs refresh --details {words}` to read the details, "
        "or search again shortly"
    )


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
    assert response.partial and response.error == (
        f"crs: no detail for R48999: HTTP 503; {left_out('1 report')}"
    )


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


async def test_crs_update_429_answers_from_cached_details_and_nothing_else_is_sent(tmp_path: Path) -> None:
    """v1-e07-t36, ruling 4: t12 failed the query here. No detail is asked after the 429; the hits whose
    details are cached are answered, and the one without is left out and named."""
    seen: list[httpx.Request] = []
    refused = json_response({"error": {"code": "OVER_RATE_LIMIT", "message": "rate limit"}}, status=429)
    provider = crs_over(answers({UPDATE_URL: refused}, seen), fixture_store(tmp_path))

    response = await provider.search(AUTONOMOUS_WEAPON)

    assert [str(r.url) for r in seen] == [UPDATE_URL]
    assert [result.provider_record_id for result in response.results] == ["IF11150", "LSB11000"]
    assert response.partial
    assert (
        response.error
        == f"{held_note('HTTP 429')}; crs: no detail for IF12000: not asked after a rate limit; "
        f"{left_out('1 report')}"
    )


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
async def test_crs_update_that_cannot_be_read_answers_from_the_held_catalog_and_moves_nothing(
    tmp_path: Path, content: bytes
) -> None:
    """v1-e07-t36, ruling 3: t12 failed the query here."""
    store = fixture_store(tmp_path)
    before = (store.directory / "catalog.json").read_bytes()
    table = {UPDATE_URL: json_response(content), detail_url("IF12000"): json_response(pdf_detail("IF12000"))}

    response = await crs_over(answers(table, []), store).search(AUTONOMOUS_WEAPON)

    assert [result.provider_record_id for result in response.results] == HELD_HITS
    assert response.partial and response.error is not None
    assert "the updates could not be read (unreadable response" in response.error
    assert (store.directory / "catalog.json").read_bytes() == before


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
# The live detail's shape, and which version a cached detail is judged by (v1-e07-t36)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("wrapped", [True, False], ids=["wrapped", "unwrapped"])
def test_crs_detail_in_the_live_shape_is_read_by_its_current_version(wrapped: bool) -> None:
    document = json.loads(body("detail_R48999_live_shape.body.json"))
    assert set(document["CRSReport"]) == {
        "authors", "contentType", "currentVersion", "formats", "id", "publishDate", "relatedMaterials",
        "status", "summary", "title", "topics", "updateDate", "url",
    }  # fmt: skip
    detail = detail_from_document(document if wrapped else document["CRSReport"])
    assert detail is not None
    assert (detail.id, detail.version, detail.authors, detail.topics, detail.summary, detail.pdf_url) == (
        "R48999",
        1,
        ("Jordan A. Example", "Casey B. Sample"),
        ("Defense", "International Law"),
        "An invented summary of a report on autonomous weapon systems.",
        "https://www.congress.gov/crs_external_products/R/PDF/R48999/R48999.1.pdf",
    )


@pytest.mark.parametrize(
    ("numbers", "expected"),
    [
        ({"currentVersion": 12}, 12),
        ({"currentVersion": "12"}, 12),
        ({"currentVersion": " 12 "}, 12),
        ({"version": "12"}, 12),
        ({"currentVersion": 12, "version": 7}, 12),
        ({"currentVersion": None, "version": 7}, 7),
        ({"currentVersion": "twelve"}, None),
        ({"currentVersion": "1.2"}, None),
        ({"currentVersion": "-1"}, None),
        ({"currentVersion": True}, None),
        ({"currentVersion": "9" * 5000}, None),
        ({}, None),
    ],
    ids=[
        "whole-number", "digits", "spaced-digits", "version-digits", "both", "current-null",
        "word", "decimal", "signed", "boolean", "absurd", "neither",
    ],
)  # fmt: skip
def test_crs_detail_version_is_current_version_then_version(
    numbers: dict[str, Any], expected: int | None
) -> None:
    detail = detail_from_document({"id": "R1", **numbers})
    assert (detail.version if detail is not None else None) == expected


async def test_crs_search_over_a_live_shaped_detail_returns_the_report_with_its_pdf(tmp_path: Path) -> None:
    table = {
        **recorded_table(),
        detail_url("R48999"): json_response(body("detail_R48999_live_shape.body.json")),
    }

    response = await crs_over(answers(table, []), fixture_store(tmp_path)).search(AUTONOMOUS_WEAPON)

    assert (response.partial, response.error) == (False, None)
    assert [(result.provider_record_id, result.url) for result in response.results][:1] == [
        ("R48999", "https://www.congress.gov/crs_external_products/R/PDF/R48999/R48999.1.pdf")
    ]


@pytest.mark.parametrize("detail_number", [3, 5, 9], ids=["lower", "equal", "higher"])
async def test_crs_detail_is_asked_once_per_list_version_whatever_number_it_carries(
    tmp_path: Path, detail_number: int
) -> None:
    """Ruling 6: a detail is judged by the list's version it was fetched for, never by its own number, so
    it is not asked again on every search and its topics match."""
    store = FileCrsStore(tmp_path / "versions")
    store.save_catalog(a_catalog(an_entry(id="R1", title="Drone Swarms", version=5)))
    detail = json_response(pdf_detail("R1", currentVersion=detail_number))
    seen: list[httpx.Request] = []

    async def search(text: str, update: dict[str, Any], since: str) -> list[str | None]:
        url = UPDATE_URL.replace("2026-12-01T00%3A00%3A00Z", since)
        table = {url: json_response(update), detail_url("R1"): detail}
        response = await crs_over(answers(table, seen), store).search(query(text))
        assert response.error is None
        return [result.provider_record_id for result in response.results]

    def details_asked() -> int:
        return [str(request.url) for request in seen].count(detail_url("R1"))

    december = "2026-12-01T00%3A00%3A00Z"
    assert await search("drone swarms", EMPTY_PAGE, december) == ["R1"]
    assert details_asked() == 1
    assert await search("drone defense", EMPTY_PAGE, december) == ["R1"], "its cached topics match"
    assert await search("drone swarms", EMPTY_PAGE, december) == ["R1"]
    assert details_asked() == 1, "not asked again for the same list version"

    moved = {
        "CRSReports": [
            {"id": "R1", "title": "Drone Swarms", "updateDate": "2026-12-05T00:00:00Z", "version": 6}
        ]
    }
    assert await search("drone swarms", moved, december) == ["R1"]
    assert details_asked() == 2, "the list's version moved, so it is asked once more"
    assert await search("drone defense", EMPTY_PAGE, "2026-12-05T00%3A00%3A00Z") == ["R1"]
    assert details_asked() == 2


def test_crs_detail_cached_before_t36_is_judged_by_its_own_number(tmp_path: Path) -> None:
    """A details file written before the list's version was kept: the committed fixture is one."""
    assert "listed_version" not in (CRS_FIXTURES / "details.json").read_text(encoding="utf-8")
    catalog = FileCrsStore(CRS_FIXTURES).load_catalog()
    assert catalog is not None
    details = FileCrsStore(CRS_FIXTURES).load_details()
    topic = details["LSB11000"].topics[0]
    assert "LSB11000" in [e.id for e in matching_entries(catalog, details, query(f'autonomous "{topic}"'))]


# --------------------------------------------------------------------------------------------
# An update that fails or is slow, and slow details, inside the provider's own limit (v1-e07-t36)
# --------------------------------------------------------------------------------------------


class SlowApi:
    """The API on virtual time: each URL's answer after its seconds; keeps what was sent and cut off."""

    def __init__(self, table: dict[str, tuple[float, httpx.Response]]) -> None:
        self._table = table
        self.sent: list[str] = []
        self.cut_off: list[tuple[str, float]] = []

    async def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.sent.append(url)
        seconds, answer = self._table[url]
        try:
            await asyncio.sleep(seconds)
        except asyncio.CancelledError:
            self.cut_off.append((url, asyncio.get_running_loop().time()))
            raise
        return answer


def on_virtual_time(
    api: SlowApi, store: FileCrsStore, *queries: tuple[float, ProviderQuery], timeout_seconds: float = 10.0
) -> list[tuple[Any, float]]:
    """Each query's answer (or what it raised) and when it came, asked at its second through the registry,
    so inside the wrapper's own timeout."""

    async def main() -> list[tuple[Any, float]]:
        clock = EventLoopClock()
        factory = crs_factory(
            HttpSettings(),
            version=VERSION,
            clock=clock,
            store=store,
            transport=httpx.MockTransport(api.handle),
        )
        registry = ProviderRegistry.from_settings(
            provider_settings(SearchProviderName.CRS, timeout_seconds=timeout_seconds),
            {SearchProviderName.CRS: factory},
            clock=clock,
        )
        provider = registry.get("crs")

        async def ask(at: float, asked: ProviderQuery) -> tuple[Any, float]:
            await asyncio.sleep(at)
            try:
                answer: Any = await provider.search(asked)
            except ProviderUnavailable as error:
                answer = error
            return answer, asyncio.get_running_loop().time()

        return list(await asyncio.gather(*(ask(at, asked) for at, asked in queries)))

    return run_in_virtual_time(main())


def found(answer: Any) -> list[str]:
    assert not isinstance(answer, Exception), f"the query failed: {answer}"
    return [result.provider_record_id for result in answer.results]


@pytest.mark.parametrize(("timeout_seconds", "limit"), [(10.0, "4"), (20.0, "8")])
def test_crs_slow_update_is_given_up_at_its_share_of_the_timeout_and_every_query_answers(
    tmp_path: Path, timeout_seconds: float, limit: str
) -> None:
    """The live first update took 11.19 s. It is given 40% of the provider's timeout."""
    store = fixture_store(tmp_path)
    before = (store.directory / "catalog.json").read_bytes()
    api = SlowApi(
        {
            UPDATE_URL: (timeout_seconds + 1.19, json_response(body("update_page.body.json"))),
            detail_url("IF12000"): (0.5, json_response(pdf_detail("IF12000"))),
        }
    )
    other = ProviderQuery(query="lethal autonomous", filters=AUTONOMOUS_WEAPON.filters)

    (first, first_at), (second, _) = on_virtual_time(
        api, store, (0, AUTONOMOUS_WEAPON), (0, other), timeout_seconds=timeout_seconds
    )

    assert found(first) == HELD_HITS
    assert found(second), "the search's other query is answered too"
    assert (first.partial, first.error) == (True, held_note(f"no answer in {limit} s"))
    assert (second.partial, second.error) == (True, held_note(f"no answer in {limit} s"))
    assert first_at == pytest.approx(float(limit) + 0.5)
    assert api.sent.count(UPDATE_URL) == 1
    assert (store.directory / "catalog.json").read_bytes() == before, "its date has not moved"


def test_crs_search_after_a_failed_update_asks_for_the_same_updates_again(tmp_path: Path) -> None:
    store = fixture_store(tmp_path)
    slow = {
        UPDATE_URL: (30.0, json_response(EMPTY_PAGE)),
        detail_url("IF12000"): (0.1, json_response(pdf_detail("IF12000"))),
    }
    on_virtual_time(SlowApi(slow), store, (0, AUTONOMOUS_WEAPON))
    quick = {url: (0.1, answer) for url, answer in recorded_table().items()}
    api = SlowApi(quick)

    [(answer, _)] = on_virtual_time(api, store, (0, AUTONOMOUS_WEAPON))

    assert api.sent[0] == UPDATE_URL
    assert (found(answer), answer.partial) == (["R48999", "IF11150", "LSB11000"], False)


@pytest.mark.parametrize(
    ("failure", "why"),
    [
        (json_response(b"", status=503), "HTTP 503"),
        (json_response(b"", status=500), "HTTP 500"),
        (json_response(b"", status=408), "HTTP 408"),
        (httpx.ConnectError("refused"), "transport failure: ConnectError"),
        (httpx.ReadTimeout("slow"), "timed out"),
    ],
    ids=["503", "500", "408", "connection", "http-timeout"],
)
async def test_crs_update_that_fails_for_a_while_answers_from_the_held_catalog(
    tmp_path: Path, failure: httpx.Response | Exception, why: str
) -> None:
    store = fixture_store(tmp_path)
    before = (store.directory / "catalog.json").read_bytes()

    def handle(request: httpx.Request) -> httpx.Response:
        if str(request.url) != UPDATE_URL:
            assert str(request.url) == detail_url("IF12000")
            return json_response(pdf_detail("IF12000"))
        if isinstance(failure, Exception):
            raise failure
        return failure

    response = await crs_over(httpx.MockTransport(handle), store).search(AUTONOMOUS_WEAPON)

    assert [result.provider_record_id for result in response.results] == HELD_HITS
    assert (response.partial, response.error) == (True, held_note(why))
    assert (store.directory / "catalog.json").read_bytes() == before


@pytest.mark.parametrize("status", [400, 401, 403, 404, 302])
async def test_crs_update_refused_outright_fails_every_query_and_asks_no_detail(
    tmp_path: Path, status: int
) -> None:
    """A refused key, another refusal or a redirect would meet each detail call too, and needs a person."""
    seen: list[httpx.Request] = []
    provider = crs_over(
        answers({UPDATE_URL: json_response(b"{}", status=status)}, seen), fixture_store(tmp_path)
    )
    for _ in range(2):
        with pytest.raises(ProviderUnavailable, match=f"HTTP {status}"):
            await provider.search(AUTONOMOUS_WEAPON)
    assert [str(request.url) for request in seen] == [UPDATE_URL]


async def test_crs_update_that_fails_after_a_page_discards_that_page(tmp_path: Path) -> None:
    """Ruling 5: the search reads the catalog exactly as it is on disk, so the note's date is true."""
    page = [
        {"id": f"R{70000 + n}", "title": "Autonomous Weapon Notes", "publishDate": "2026-12-02T05:00:00Z",
         "updateDate": "2026-12-02T06:00:00Z", "version": 1}
        for n in range(LIST_PAGE_SIZE)
    ]  # fmt: skip
    table = {
        UPDATE_URL: json_response({"CRSReports": page}),
        UPDATE_URL.replace("offset=0", f"offset={LIST_PAGE_SIZE}"): json_response(b"", status=503),
        detail_url("IF12000"): json_response(pdf_detail("IF12000")),
    }
    seen: list[httpx.Request] = []
    store = fixture_store(tmp_path)
    before = (store.directory / "catalog.json").read_bytes()

    response = await crs_over(answers(table, seen), store).search(AUTONOMOUS_WEAPON)

    assert len(seen) == 3, "two pages and IF12000's detail"
    assert [result.provider_record_id for result in response.results] == HELD_HITS
    assert response.error == held_note("HTTP 503")
    assert (store.directory / "catalog.json").read_bytes() == before


@pytest.mark.parametrize(("timeout_seconds", "limit"), [(10.0, "9"), (20.0, "18")])
def test_crs_slow_detail_is_left_out_at_the_answers_share_and_the_others_are_kept_and_cached(
    tmp_path: Path, timeout_seconds: float, limit: str
) -> None:
    store = fixture_store(tmp_path)
    table = {url: (0.3, answer) for url, answer in recorded_table().items()}
    table[detail_url("IF11150")] = (60.0, table[detail_url("IF11150")][1])
    api = SlowApi(table)

    [(answer, at)] = on_virtual_time(api, store, (0, AUTONOMOUS_WEAPON), timeout_seconds=timeout_seconds)

    assert found(answer) == ["R48999", "LSB11000"]
    assert (answer.partial, answer.error) == (
        True,
        f"crs: no detail for IF11150: no answer in the search's {limit} s; {left_out('1 report')}",
    )
    assert at == pytest.approx(float(limit))
    assert api.cut_off == [(detail_url("IF11150"), pytest.approx(float(limit)))], "its request is cancelled"
    assert "R48999" in store.load_details(), "read before the limit, so cached"
    assert store.load_details()["IF11150"].version == 12, "the older cached detail is as it was"
    assert sorted(path.name for path in store.directory.iterdir()) == ["catalog.json", "details.json"]


def test_crs_slow_update_and_slow_details_still_answer_inside_the_timeout(tmp_path: Path) -> None:
    api = SlowApi(
        {
            UPDATE_URL: (60.0, json_response(EMPTY_PAGE)),
            detail_url("IF12000"): (60.0, json_response(EMPTY_PAGE)),
        }
    )
    [(answer, at)] = on_virtual_time(api, fixture_store(tmp_path), (0, AUTONOMOUS_WEAPON))
    assert found(answer) == ["IF11150", "LSB11000"]
    assert at == pytest.approx(9.0)
    assert answer.error == (
        f"{held_note('no answer in 4 s')}; crs: no detail for IF12000: no answer in the search's 9 s; "
        f"{left_out('1 report')}"
    )


def test_crs_detail_one_query_gives_up_on_is_kept_for_another_still_waiting(tmp_path: Path) -> None:
    table = {url: (0.0, answer) for url, answer in recorded_table().items()}
    table[detail_url("R48999")] = (11.0, table[detail_url("R48999")][1])
    api = SlowApi(table)

    (early, early_at), (late, late_at) = on_virtual_time(
        api, fixture_store(tmp_path), (0, AUTONOMOUS_WEAPON), (5, AUTONOMOUS_WEAPON)
    )

    assert (found(early), early_at) == (["IF11150", "LSB11000"], pytest.approx(9.0))
    assert (found(late), late_at) == (["R48999", "IF11150", "LSB11000"], pytest.approx(11.0))
    assert api.sent.count(detail_url("R48999")) == 1 and api.cut_off == []


def test_crs_detail_given_up_on_is_asked_again_by_a_later_query(tmp_path: Path) -> None:
    table = {url: (0.0, answer) for url, answer in recorded_table().items()}
    table[detail_url("R48999")] = (60.0, table[detail_url("R48999")][1])
    api = SlowApi(table)
    on_virtual_time(api, fixture_store(tmp_path), (0, AUTONOMOUS_WEAPON), (9.5, AUTONOMOUS_WEAPON))
    assert api.sent.count(detail_url("R48999")) == 2
    assert [at for _, at in api.cut_off] == [pytest.approx(9.0), pytest.approx(18.5)]


def test_crs_search_cancelled_from_outside_leaves_no_detail_request_running(tmp_path: Path) -> None:
    """The search's own deadline (`providers.search_deadline_seconds`) cancels a query this way."""
    store = fixture_store(tmp_path)
    table = {url: (0.0, answer) for url, answer in recorded_table().items()}
    table[detail_url("R48999")] = (60.0, table[detail_url("R48999")][1])
    api = SlowApi(table)

    async def main() -> None:
        provider = crs_over(httpx.MockTransport(api.handle), store)
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(3):
                await provider.search(AUTONOMOUS_WEAPON)
        await asyncio.sleep(0.1)
        assert api.cut_off == [(detail_url("R48999"), pytest.approx(3.0))]

    run_in_virtual_time(main())
    assert sorted(path.name for path in store.directory.iterdir()) == ["catalog.json", "details.json"]


def test_crs_refresh_keeps_its_own_limit_when_the_api_is_slow(tmp_path: Path) -> None:
    """Ruling 1: the 4 seconds are a search's. The refresh is how a catalog catches up when it is slow."""
    store = fixture_store(tmp_path)
    before = store.load_catalog()
    api = SlowApi({UPDATE_URL: (29.0, json_response(body("update_page.body.json")))})

    async def main() -> CatalogRefreshSummary:
        factory = crs_refresh_factory(
            HttpSettings(),
            version=VERSION,
            clock=EventLoopClock(),
            store=store,
            transport=httpx.MockTransport(api.handle),
        )
        return await factory(provider_settings()).refresh()

    summary = run_in_virtual_time(main())
    after = store.load_catalog()
    assert (summary.full, summary.added) == (False, 1)
    assert before is not None and after is not None and after.updated_through != before.updated_through


@pytest.mark.usefixtures("bare_protected_loggers")
async def test_crs_key_reaches_no_note_log_line_or_file_when_the_held_catalog_answers(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    store = fixture_store(tmp_path)
    table = {
        UPDATE_URL: json_response(b"", status=503),
        detail_url("IF12000"): json_response(pdf_detail("IF12000")),
    }

    response = await crs_registry(store, answers(table, [])).get("crs").search(AUTONOMOUS_WEAPON)

    texts = [record.getMessage() for record in caplog.records] + [response.model_dump_json()]
    texts += [path.read_text(encoding="utf-8") for path in store.directory.iterdir()]
    assert response.partial
    assert not [text for text in texts if API_DATA_GOV_KEY in text]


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
# Details read ahead for chosen words: `crs refresh --details` (v1-e07-t36, the PM's rulings on ac4)
# --------------------------------------------------------------------------------------------


def unwatched(_: object) -> None:
    """A progress callback for a test that does not look at it."""


def details_reader(store: FileCrsStore, handle: Callable[[httpx.Request], Any], clock: Any = None) -> Any:
    factory = crs_refresh_factory(
        HttpSettings(),
        version=VERSION,
        clock=clock or FixedClock(),
        store=store,
        transport=httpx.MockTransport(handle),
    )
    return factory(provider_settings())


async def test_crs_details_are_read_for_a_searchs_matches_and_a_second_run_picks_up_a_failure(
    tmp_path: Path,
) -> None:
    """Two of the four matches are held. Each detail is on disk by the time it is reported, a failure does not
    stop the rest, and a held detail whose re-read fails stays."""
    store = fixture_store(tmp_path)
    down = {"IF11150", "RL31111"}
    asked: list[str] = []
    seen: list[tuple[int, int, int, int, bool]] = []

    def handle(request: httpx.Request) -> httpx.Response:
        report = request.url.path.rsplit("/", 1)[-1]
        asked.append(report)
        if report in down:
            return json_response(b"", status=503)
        return json_response(pdf_detail(report, currentVersion=40))

    def progress(now: Any) -> None:
        saved = (
            now.report is None or now.problem is not None or store.load_details()[now.report].version == 40
        )
        seen.append((now.matched, now.already_held, now.read, now.failed, saved))

    first = await details_reader(store, handle).read_details("autonomous weapon", progress)

    assert seen[0] == (4, 2, 0, 0, True), "how many it will read, before it asks anything"
    assert len(seen) == 5 and all(saved for *_, saved in seen)
    assert sorted(asked) == ["IF11150", "IF12000", "LSB11000", "RL31111"], "a search's matches, held or not"
    assert (first.matched, first.already_held, first.read, sorted(first.failed)) == (4, 2, 2, sorted(down))
    held = store.load_details()
    assert (held["LSB11000"].version, held["IF11150"].version) == (40, 12), "re-read, and kept"

    down.clear()
    again = await details_reader(store, handle).read_details("autonomous weapon", unwatched)

    assert (again.already_held, again.read, again.failed) == (3, 4, ())
    assert store.load_details()["RL31111"].version == 40


def test_crs_details_for_more_than_200_reports_are_not_read(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "many")
    asked: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return json_response(pdf_detail(request.url.path.rsplit("/", 1)[-1]))

    async def read(matching: int) -> Any:
        store.save_catalog(a_catalog(*(an_entry(id=f"R{n}", title="Drones") for n in range(matching))))
        return await details_reader(store, handle, EventLoopClock()).read_details("drones", unwatched)

    with pytest.raises(DomainError, match="201 reports.*narrower"):
        run_in_virtual_time(read(201))
    assert asked == []
    assert run_in_virtual_time(read(200)).read == 200


def test_crs_details_wait_as_long_as_the_refresh_does_and_five_at_a_time(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "slow")
    store.save_catalog(a_catalog(*(an_entry(id=f"R{n}", title="Drones") for n in range(30))))
    running: list[int] = [0, 0]

    async def handle(request: httpx.Request) -> httpx.Response:
        running[0] += 1
        running[1] = max(running)
        await asyncio.sleep(17)
        running[0] -= 1
        return json_response(pdf_detail(request.url.path.rsplit("/", 1)[-1]))

    async def main() -> Any:
        return await details_reader(store, handle, EventLoopClock()).read_details("drones", unwatched)

    summary = run_in_virtual_time(main())
    assert (summary.read, summary.failed, running[1]) == (30, (), 5)


def test_crs_details_stop_asking_after_a_rate_limit(tmp_path: Path) -> None:
    store = FileCrsStore(tmp_path / "limited")
    store.save_catalog(a_catalog(*(an_entry(id=f"R{n}", title="Drones") for n in range(30))))
    asked: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        return json_response({"error": {"code": "OVER_RATE_LIMIT"}}, status=429)

    async def main() -> Any:
        return await details_reader(store, handle, EventLoopClock()).read_details("drones", unwatched)

    summary = run_in_virtual_time(main())

    assert (summary.read, len(summary.failed)) == (0, 30)
    assert len(asked) <= 5, "only those already in the air"


async def test_crs_search_that_leaves_reports_out_prints_the_command_with_its_own_words(
    tmp_path: Path,
) -> None:
    store = FileCrsStore(tmp_path / "words")
    titles = ("Artificial Intelligence and Drones", "Drones and Artificial Intelligence")
    store.save_catalog(a_catalog(*(an_entry(id=f"R{n}", title=title) for n, title in enumerate(titles))))
    table = {UPDATE_URL: json_response(EMPTY_PAGE)}
    table |= {detail_url(f"R{n}"): json_response(b"", status=503) for n in range(2)}

    response = await crs_over(answers(table, []), store).search(query('"artificial intelligence" drones'))

    assert response.error is not None
    assert response.error.endswith(left_out("2 reports", words="'\"artificial intelligence\" drones'"))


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


async def assert_held_catalog_answers(replay: ReplayFactory, failing: Recording) -> None:
    """The one request failed; the catalog on disk answered, with nothing, and said why."""
    replayed = replay(failing)
    response = await replayed.provider.search(failing.query)
    assert (response.results, response.partial) == ((), True)
    assert response.error is not None and "the updates could not be read" in response.error
    assert len(replayed.sent()) == 1


class TestCrsProvider(SearchProviderContract):
    """CRS on the recorded autonomous-weapon search, over a copy of the committed fixture catalog.

    IF12000's detail is cached too: it is a hit only when the recorded update fails and the catalog on
    disk is searched without it (v1-e07-t36), and the recording has no answer for it.
    """

    @pytest.fixture
    def recording(self) -> Recording:
        return load_recording(CRS_FIXTURES / "search_results.json")

    @pytest.fixture
    def replay(self, tmp_path: Path) -> ReplayFactory:
        def store() -> FileCrsStore:
            held = fixture_store(tmp_path)
            held.save_details({**held.load_details(), "IF12000": a_detail(id="IF12000")})
            return held

        return replay_with_respx(lambda transport: crs_over(transport, store()))

    @pytest.fixture
    def secrets(self) -> tuple[str, ...]:
        return (API_DATA_GOV_KEY, CONTACT_EMAIL)

    @pytest.fixture
    def max_attempts(self) -> int:
        """The adapter never retries a request."""
        return 1


class TestCrsProviderOnAnEmptyResult(TestCrsProvider):
    """A search the catalog and its update have nothing for.

    The contract has a provider raise when its only request fails, since nothing was answered. CRS holds
    a catalog on disk that answers then (v1-e07-t36, the PM's ruling 3), so for this recording those four
    checks are CRS's own: the answer is empty, partial and says the updates could not be read, and the
    request is sent once.
    """

    @pytest.fixture
    def recording(self) -> Recording:
        return load_recording(CRS_FIXTURES / "search_empty.json")

    async def test_a_429_is_rate_limited_with_its_retry_after(
        self, replay: ReplayFactory, recording: Recording
    ) -> None:
        refused = RecordedResponse(429, {"Retry-After": "120"})
        await assert_held_catalog_answers(replay, recording.with_first_answer(response=refused))

    async def test_a_server_error_is_unavailable(
        self, replay: ReplayFactory, recording: Recording, max_attempts: int
    ) -> None:
        await assert_held_catalog_answers(replay, recording.with_first_answer(response=RecordedResponse(503)))

    @pytest.mark.parametrize("failure", list(TransportFailure), ids=lambda failure: failure.value)
    async def test_a_transport_failure_is_unavailable(
        self, replay: ReplayFactory, recording: Recording, max_attempts: int, failure: TransportFailure
    ) -> None:
        await assert_held_catalog_answers(replay, recording.with_first_answer(failure=failure))

    async def test_an_unreadable_body_is_a_provider_error(
        self, replay: ReplayFactory, recording: Recording, max_attempts: int
    ) -> None:
        garbled = RecordedResponse(200, {"content-type": "application/json"}, b"<html>")
        await assert_held_catalog_answers(replay, recording.with_first_answer(response=garbled))
