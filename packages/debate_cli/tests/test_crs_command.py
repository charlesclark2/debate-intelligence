"""`debate-research crs refresh`, and CRS on a search, through Typer's runner and the real composition root
(v1-e07-t12, v1-e07-t36).

The container builds the CRS provider and the refresh itself from settings; only the transport is
replaced, under `discovery_transport`, by :class:`CongressApi`, which answers from hand-written bodies
and records every request. Nothing here reaches the network. Expected values are written by hand from
those bodies (working agreement 6).
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_cli.presenters.search_presenter import provider_summaries
from debate_core.domain.discovery import ProviderOutcome, ProviderQuery, ProviderResponse, ProviderStatus

runner = CliRunner()

API_KEY: Final = "crscli-Hk42pd"
"""A made-up api.data.gov key."""
MILITARY_AI: Final = "ld-2027-jan-feb-military-ai"
NOW: Final = datetime(2026, 12, 11, 15, tzinfo=UTC)
LIST: Final = "https://api.congress.gov/v3/crsreport"
FULL_LISTING: Final = f"{LIST}?format=json&limit=250&offset=0"
UPDATES_AFTER_THE_FILL: Final = f"{LIST}?format=json&fromDateTime=2026-12-03T18%3A20%3A00Z&limit=250&offset=0"
PDF: Final = "https://www.congress.gov/crs_external_products/R/PDF/R48999/R48999.1.pdf"

LISTED: Final = {
    "CRSReports": [
        {
            "contentType": "Reports",
            "id": "R48999",
            "publishDate": "2026-12-03T05:00:00Z",
            "status": "Active",
            "title": "Autonomous Weapon Systems and the Law of Armed Conflict",
            "updateDate": "2026-12-03T18:20:00Z",
            "url": "https://api.congress.gov/v3/crsreport/R48999",
            "version": 1,
        },
        {
            "contentType": "Reports",
            "id": "R40000",
            "publishDate": "2025-06-01T04:00:00Z",
            "status": "Active",
            "title": "Health Insurance Exchanges: An Overview",
            "updateDate": "2025-06-02T04:00:00Z",
            "url": "https://api.congress.gov/v3/crsreport/R40000",
            "version": 7,
        },
    ],
    "pagination": {"count": 2},
}
DETAIL: Final = {
    "CRSReport": {
        "authors": [{"author": "Jordan A. Example"}],
        "formats": [
            {"format": "HTML", "url": "https://www.congress.gov/crs-product/R48999"},
            {"format": "PDF", "url": PDF},
        ],
        "id": "R48999",
        "summary": "An invented summary.",
        "title": "Autonomous Weapon Systems and the Law of Armed Conflict",
        "topics": [{"topic": "Defense"}],
        "version": 1,
    }
}


@dataclass
class CongressApi:
    """The Congress.gov API's CRS answers by URL; anything else is refused and recorded as unrecorded."""

    answers: dict[str, httpx.Response] = field(default_factory=dict[str, httpx.Response])
    requests: list[httpx.Request] = field(default_factory=list[httpx.Request])
    unrecorded: list[str] = field(default_factory=list[str])

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        answer = self.answers.get(str(request.url))
        if answer is None:
            self.unrecorded.append(str(request.url))
            return httpx.Response(599)
        return answer

    def urls(self) -> list[str]:
        return [str(request.url) for request in self.requests]


@pytest.fixture
def api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[CongressApi]:
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DEBATE_PROVIDERS__API_DATA_GOV_KEY", API_KEY)
    monkeypatch.setenv("COLUMNS", "250")
    congress = CongressApi()
    transport = httpx.MockTransport(congress.handle)
    build = ServiceContainer.__init__

    def with_transport(self: ServiceContainer, **arguments: Any) -> None:
        build(self, **arguments)
        self.override("clock", lambda: NOW)
        self.override("discovery_transport", transport)
        self.override("article_fetch_transport", transport)

    monkeypatch.setattr(ServiceContainer, "__init__", with_transport)
    yield congress
    assert congress.unrecorded == [], "a request no answer was written for"


def json_answer(content: dict[str, Any], status: int = 200) -> httpx.Response:
    return httpx.Response(status, headers={"content-type": "application/json"}, content=json.dumps(content))


def invoke(*arguments: str) -> Result:
    return runner.invoke(create_app(), list(arguments))


def envelope(result: Result) -> dict[str, Any]:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"JSON output must be exactly one line on stdout, got: {result.stdout!r}"
    document: dict[str, Any] = json.loads(lines[0])
    return document


def filled(api: CongressApi, listed: dict[str, Any] = LISTED) -> None:
    """Fill the catalog with the listed products, as the operator's first refresh does."""
    api.answers[FULL_LISTING] = json_answer(listed)
    result = invoke("--json", "crs", "refresh")
    assert result.exit_code == ExitCode.OK, result.output
    api.requests.clear()


def test_crs_refresh_fills_the_catalog_by_listing_every_product(api: CongressApi, tmp_path: Path) -> None:
    api.answers[FULL_LISTING] = json_answer(LISTED)

    result = invoke("--json", "crs", "refresh")

    assert result.exit_code == ExitCode.OK, result.output
    assert envelope(result)["data"] == {
        "full": True,
        "pages": 1,
        "listed": 2,
        "added": 2,
        "changed": 0,
        "reports": 2,
        "updated_through": "2026-12-03T18:20:00Z",
    }
    assert api.urls() == [FULL_LISTING]
    assert [request.headers["X-Api-Key"] for request in api.requests] == [API_KEY]
    assert (tmp_path / "data" / "crs" / "catalog.json").is_file()


def test_crs_refresh_prints_one_sentence_for_a_person(api: CongressApi) -> None:
    api.answers[FULL_LISTING] = json_answer(LISTED)

    result = invoke("crs", "refresh")

    assert result.exit_code == ExitCode.OK, result.output
    assert " ".join(result.stdout.split()) == (
        "CRS catalog: 2 products, updated through 2026-12-03 18:20 UTC. "
        "Every product listed: 1 pages, 2 read, 2 added, 0 changed."
    )


def test_crs_refresh_a_second_time_lists_only_the_updates(api: CongressApi) -> None:
    filled(api)
    api.answers[UPDATES_AFTER_THE_FILL] = json_answer({"CRSReports": [], "pagination": {"count": 0}})

    result = invoke("--json", "crs", "refresh")

    assert result.exit_code == ExitCode.OK, result.output
    assert api.urls() == [UPDATES_AFTER_THE_FILL]
    assert envelope(result)["data"]["full"] is False
    assert envelope(result)["data"]["reports"] == 2


def test_crs_refresh_api_failure_exits_retrieval_failure_and_leaves_no_catalog(
    api: CongressApi, tmp_path: Path
) -> None:
    api.answers[FULL_LISTING] = httpx.Response(503)

    result = invoke("--json", "crs", "refresh")

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    assert envelope(result)["error"]["message"] == "crs: HTTP 503"
    assert not (tmp_path / "data" / "crs" / "catalog.json").exists()


def test_crs_refresh_without_a_key_names_the_setting_and_asks_nothing(
    api: CongressApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DEBATE_PROVIDERS__API_DATA_GOV_KEY")

    result = invoke("--json", "crs", "refresh")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["message"] == "crs: no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY)"
    assert api.requests == []


def test_crs_refresh_where_the_network_is_forbidden_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DEBATE_PROVIDERS__API_DATA_GOV_KEY", API_KEY)

    result = invoke("--json", "crs", "refresh")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert "allow_network is false" in envelope(result)["error"]["message"]


def test_crs_answers_a_search_on_the_military_ai_topic_with_the_reports_pdf(
    api: CongressApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(api)
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["crs"]')
    api.answers[UPDATES_AFTER_THE_FILL] = json_answer({"CRSReports": [], "pagination": {"count": 0}})
    api.answers[f"{LIST}/R48999?format=json"] = json_answer(DETAIL)

    result = invoke("search", "autonomous weapon", "--topic", MILITARY_AI, "--format", "json")

    assert result.exit_code == ExitCode.OK, result.output
    data = envelope(result)["data"]
    assert [(entry["provider"], entry["outcome"]) for entry in data["providers"]] == [("crs", "ok")]
    [report] = data["results"]
    assert (
        report["title"],
        report["url"],
        report["publication"],
        report["source_type"],
        report["providers"],
    ) == (
        "Autonomous Weapon Systems and the Law of Armed Conflict",
        PDF,
        "Congressional Research Service",
        "government",
        ["crs"],
    )
    assert {request.url.host for request in api.requests} == {"api.congress.gov"}
    assert api.urls().count(UPDATES_AFTER_THE_FILL) == 1


SEVERAL_QUERIES: Final = ("--argument", "economy-da", "--need", "link")
"""Options that expand one search into several queries."""
HELD_NOTE: Final = (
    "the updates could not be read (HTTP 503); searched the catalog as updated through "
    "2026-12-03 18:20 UTC; run `debate-research crs refresh` to catch it up"
)


def test_crs_search_whose_update_fails_answers_from_the_catalog_and_says_so_once(
    api: CongressApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """v1-e07-t36: the search's queries share one failed update, and each is partial for it. The footer and
    the JSON's reasons say it once; `provider_calls` keeps each query's own reason."""
    title = "Autonomous Weapon Programs: Cost to the Economy"
    filled(api, {"CRSReports": [{**LISTED["CRSReports"][0], "title": title}]})
    before = (tmp_path / "data" / "crs" / "catalog.json").read_bytes()
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["crs"]')
    api.answers[UPDATES_AFTER_THE_FILL] = httpx.Response(503)
    api.answers[f"{LIST}/R48999?format=json"] = json_answer(DETAIL)

    result = invoke(
        "search", "autonomous weapon", "--topic", MILITARY_AI, *SEVERAL_QUERIES, "--format", "json"
    )

    assert result.exit_code == ExitCode.SEARCH_PARTIAL, result.output
    details = envelope(result)["error"]["details"]
    [crs] = details["providers"]
    assert crs["queries"] > 1 and crs["outcome"] == "partial"
    assert json.dumps(crs["reasons"]).count("the updates could not be read") == 1
    assert crs["reasons"] == [HELD_NOTE]
    assert [call["error"] for call in details["provider_calls"]] == [f"crs: {HELD_NOTE}"] * crs["queries"]
    assert [report["url"] for report in details["results"]] == [PDF]
    assert api.urls().count(UPDATES_AFTER_THE_FILL) == 1
    assert (tmp_path / "data" / "crs" / "catalog.json").read_bytes() == before


def test_crs_note_is_said_once_when_its_queries_also_differ() -> None:
    """One query adds a detail of its own to the shared note; the summary keeps that and not the note."""
    missing = "no detail for IF12000: HTTP 503"

    def partial(text: str, error: str) -> ProviderStatus:
        response = ProviderResponse(provider="crs", elapsed_ms=1.0, partial=True, error=error)
        return ProviderStatus(
            provider="crs",
            query=ProviderQuery(query=text),
            outcome=ProviderOutcome.OK,
            elapsed_ms=1.0,
            response=response,
        )

    statuses = (
        partial("one", f"crs: {HELD_NOTE}"),
        partial("two", f"crs: {HELD_NOTE}; crs: {missing}"),
        partial("three", f"crs: {HELD_NOTE}"),
    )
    [summary] = provider_summaries(statuses, returned={"crs": 0})
    assert summary.reasons == (HELD_NOTE, missing)


def details_of(api: CongressApi, answer: httpx.Response) -> None:
    """The catalog filled, nothing new since, and `answer` for the one matching report's detail."""
    filled(api)
    api.answers[UPDATES_AFTER_THE_FILL] = json_answer({"CRSReports": [], "pagination": {"count": 0}})
    api.answers[f"{LIST}/R48999?format=json"] = answer


def test_crs_refresh_details_reads_a_searchs_reports_ahead_so_that_the_search_asks_for_none(
    api: CongressApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v1-e07-t36, ac4's route: read the details for words nobody has searched, then search for them."""
    details_of(api, json_answer(DETAIL))

    read = invoke("--json", "crs", "refresh", "--details", "autonomous weapon")

    assert read.exit_code == ExitCode.OK, read.output
    data = envelope(read)["data"]
    assert data["reports"] == 2, "the catalog is caught up first, and reported as before"
    assert data["details"] == {
        "words": "autonomous weapon",
        "matched": 1,
        "already_held": 0,
        "read": 1,
        "failed": 0,
        "failed_reports": [],
    }
    events = [json.loads(line)["data"] for line in read.stderr.splitlines() if '"event"' in line]
    assert [(event["matched"], event["read"]) for event in events] == [(1, 0), (1, 1)]

    api.answers[f"{LIST}/R48999?format=json"] = httpx.Response(503)
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["crs"]')
    found = invoke("search", "autonomous weapon", "--topic", MILITARY_AI, "--format", "json")
    assert found.exit_code == ExitCode.OK, found.output
    assert [report["url"] for report in envelope(found)["data"]["results"]] == [PDF]


def test_crs_refresh_details_that_fail_end_with_the_counts_and_the_retrieval_exit_code(
    api: CongressApi,
) -> None:
    details_of(api, httpx.Response(503))

    result = invoke("crs", "refresh", "--details", "autonomous weapon")

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    said = " ".join(result.output.replace("│", " ").split())
    assert '1 report matches "autonomous weapon", 0 already held; reading 1' in said
    assert "0 read, 0 already held, 1 failed" in said
    assert "Run the same command again" in said


def test_crs_refresh_details_for_words_nothing_matches_says_so(api: CongressApi) -> None:
    details_of(api, json_answer(DETAIL))
    result = invoke("crs", "refresh", "--details", "zeppelin")
    assert result.exit_code == ExitCode.OK, result.output
    assert 'No report matches "zeppelin"' in " ".join(result.output.split())


def test_crs_is_not_asked_by_a_search_with_no_topic(
    api: CongressApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    filled(api)
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["crs"]')

    result = invoke("search", "autonomous weapon", "--format", "json")

    document = envelope(result)
    providers = (document.get("data") or document["error"]["details"])["providers"]
    assert "crs" not in [entry["provider"] for entry in providers]
    assert api.requests == []


def test_crs_on_its_topic_before_the_catalog_is_filled_is_not_configured_and_names_the_refresh(
    api: CongressApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_PROVIDERS__ENABLED", '["crs"]')

    result = invoke("search", "autonomous weapon", "--topic", MILITARY_AI, "--format", "json")

    document = envelope(result)
    providers = (document.get("data") or document["error"]["details"])["providers"]
    [crs] = [entry for entry in providers if entry["provider"] == "crs"]
    assert crs["outcome"] == "not configured"
    assert "run `debate-research crs refresh` once" in json.dumps(crs)
    assert api.requests == []
