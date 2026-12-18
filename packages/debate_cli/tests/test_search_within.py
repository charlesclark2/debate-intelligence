"""`debate-research search --within <saved file> 'words'`, through Typer's runner and the app (v1-e08-t27).

`--within` reads a file `search --save` wrote and keeps its results whose title holds every word typed,
or that carry a subject holding them, in their saved rank. It asks no provider: every test here runs
under a guard that fails if the container builds the federated search or a discovery registry, or if
anything builds an HTTP client (:func:`no_provider_is_built`).

The saved files are written by hand in the shape `search --save` writes (every key of a result, the
search's own keys around them), and every expected rank, row and line is read off them by hand
(working agreement 6). `test_search_command.py` saves a real search and narrows it, end to end.
"""

from __future__ import annotations

import copy
import json
import os
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_core.integrations.discovery.registry import ProviderRegistry

runner = CliRunner()

FILE_DATE: Final = datetime(2026, 11, 12, 12, 0)
"""The saved file's modification time, local, as `--save` left it: the footer's date."""

SEARCH_KEYS: Final = {
    "search_id",
    "query",
    "status",
    "filters",
    "expansion",
    "results",
    "narrowing",
    "providers",
    "provider_calls",
    "provider_health",
}
"""Every key of a search's JSON object (`search_payload`), by hand."""


def subject(name: str) -> dict[str, Any]:
    return {"name": name, "scheme": "openalex_keyword", "id": "https://openalex.org/keywords/" + name}


def saved_result(
    rank: int,
    title: str,
    *subjects: str,
    published_at: str | None = "2024-03-01T00:00:00+00:00",
    date_precision: str | None = "day",
    open_access: bool = False,
    access_status: str | None = "UNKNOWN",
) -> dict[str, Any]:
    """One result with every key `search --save` writes, and `subjects` only when there are some."""
    result: dict[str, Any] = {
        "rank": rank,
        "provider_order": 7 - rank,
        "score": round(1.0 / rank, 3),
        "lexical_score": None,
        "features": {"lexical_relevance": 0.5},
        "contributions": {"lexical_relevance": 0.1},
        "explanation": f"placeholder reason {rank}",
        "title": title,
        "url": f"https://journal.example.org/invented/{rank}",
        "canonical_url": f"https://journal.example.org/invented/{rank}",
        "publication": "Invented Journal",
        "authors": ["Invented Author"],
        "published_at": published_at,
        "date_precision": date_precision,
        "source_type": "scholarly",
        "open_access": open_access,
        "open_access_url": None,
        "citation_count": rank,
        "identifiers": {"openalex": f"W555020000{rank}"},
        "providers": ["openalex"],
        "provider_record_ids": {"openalex": f"W555020000{rank}"},
        "matched_on": [],
        "field_sources": {"title": "openalex"},
        "article_id": f"01KAZ00000000000000000ART{rank}",
        "access_status": access_status,
    }
    if subjects:
        result["subjects"] = [subject(name) for name in subjects]
    return result


SAVED: Final[dict[str, Any]] = {
    "search_id": "01KAZ0000000000000000000T7",
    "query": "de-extinction",
    "status": "COMPLETE",
    "filters": {"since": None, "until": None, "max_results": 20},
    "expansion": None,
    "results": [
        saved_result(
            1, "Reviving lost species: an invented ledger of costs", "conservation ethics", "animal welfare"
        ),
        saved_result(
            2,
            "Duties to the vanished: a placeholder essay",
            "conservation ethics",
            "nature's value",
            open_access=True,
        ),
        saved_result(
            3, "Invented ecologies after the mammoth's return", "woolly mammoth", access_status="ACCESSIBLE"
        ),
        saved_result(
            4,
            "Who speaks for the resurrected animal",
            "animal welfare",
            published_at=None,
            date_precision=None,
        ),
        saved_result(
            5,
            "Mourning the passenger pigeon: an invented elegy",
            published_at="2021-01-01T00:00:00+00:00",
            date_precision="year",
        ),
        saved_result(
            6,
            "A made-up field report on genetic rescue",
            "genetic rescue",
            published_at="2023-03-01T00:00:00+00:00",
            date_precision="month",
        ),
    ],
    "narrowing": [
        {
            "subject": "conservation ethics",
            "scheme": "openalex_keyword",
            "id": "https://openalex.org/keywords/conservation-ethics",
            "results": 2,
            "best_rank": 1,
            "query": "de-extinction conservation ethics",
            "command": "debate-research search 'de-extinction conservation ethics'",
        }
    ],
    "providers": [
        {"provider": "openalex", "outcome": "ok", "queries": 1, "failed": 0, "results": 6, "reasons": []}
    ],
    "provider_calls": [
        {
            "provider": "openalex",
            "query": "de-extinction",
            "outcome": "ok",
            "elapsed_ms": 120,
            "results": 6,
            "partial": False,
            "error": None,
        }
    ],
    "provider_health": [{"provider": "openalex", "success_count": 1, "error_count": 0}],
}
"""A de-extinction search with six results, saved by this build: the fifth carries no subjects. The
fifth is dated to its year alone and the sixth to its month (Crossref's partial dates, v1-e07-t03), the
fourth is undated, and the rest are dated to the day (v1-e08-t12)."""

OLDER_NOTE: Final = (
    "Matched on titles only: no result in this file carries subjects. A search saved before searches "
    "kept subjects has none; run it again with --save to match on subjects too."
)


@pytest.fixture(autouse=True)
def no_provider_is_built(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[list[str]]:
    """The guard: building the federated search, a discovery registry or any HTTP client fails the
    command, and is recorded, so a test fails here even if the command swallowed the error."""
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("COLUMNS", "400")
    built: list[str] = []

    def refusing(what: str) -> Callable[..., Any]:
        def refused(*_arguments: Any, **_keywords: Any) -> Any:
            built.append(what)
            raise AssertionError(f"search --within built {what}")

        return refused

    for method in ("federated_search", "discovery_providers", "_discovery_registry"):
        monkeypatch.setattr(ServiceContainer, method, refusing(f"ServiceContainer.{method}"))
    monkeypatch.setattr(ProviderRegistry, "from_settings", refusing("a ProviderRegistry"))
    monkeypatch.setattr(httpx.AsyncClient, "__init__", refusing("an httpx.AsyncClient"))
    monkeypatch.setattr(httpx.Client, "__init__", refusing("an httpx.Client"))
    yield built
    assert built == [], "search --within built a provider or an HTTP client"


def write(path: Path, document: object) -> Path:
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    stamp = FILE_DATE.timestamp()
    os.utime(path, (stamp, stamp))
    return path


@pytest.fixture
def saved_file(tmp_path: Path) -> Path:
    return write(tmp_path / "search-ld-de-extinction.json", SAVED)


@pytest.fixture
def older_file(tmp_path: Path) -> Path:
    """The same search as a build before v1-e08-t27 saved it: no result carries `subjects`, nor
    `date_precision` (v1-e08-t12)."""
    document = copy.deepcopy(SAVED)
    for result in document["results"]:
        result.pop("subjects", None)
        result.pop("date_precision")
    return write(tmp_path / "search-saved-before-subjects.json", document)


@pytest.fixture
def saved_before_date_precision(tmp_path: Path) -> Path:
    """The same search as a build between v1-e08-t27 and v1-e08-t12 saved it: subjects, but no result
    carries `date_precision`, so the year-only and month-only dates are their period's first instant."""
    document = copy.deepcopy(SAVED)
    for result in document["results"]:
        result.pop("date_precision")
    return write(tmp_path / "search-saved-before-date-precision.json", document)


def within(path: Path | str, words: str, *more: str, json_output: bool = False) -> Result:
    arguments = [*(["--json"] if json_output else []), "search", "--within", str(path), *more, words]
    return runner.invoke(create_app(), arguments)


def data_of(result: Result) -> dict[str, Any]:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"JSON output must be exactly one line on stdout, got: {result.stdout!r}"
    document: dict[str, Any] = json.loads(lines[0])
    return document["data"] if document["status"] == "ok" else document["error"]["details"]


def kept_ranks(result: Result) -> list[int]:
    return [item["rank"] for item in data_of(result)["results"]]


def below_table(result: Result) -> list[str]:
    lines = result.stdout.splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith("Within ")]
    assert starts, f"no line below the table starts with 'Within ': {result.stdout!r}"
    return lines[starts[0] :]


def row_with(result: Result, text: str) -> str:
    """The table's line holding `text`."""
    found = [line for line in result.stdout.splitlines() if text in line]
    assert found, f"no line holds {text!r}: {result.stdout!r}"
    return found[0]


def flat(text: str) -> str:
    return " ".join(text.replace("│", " ").split())


def test_the_within_guard_fails_a_command_that_builds_its_providers(no_provider_is_built: list[str]) -> None:
    """The guard earns its trust: a plain search, which builds the federated search, is stopped and
    recorded. The record is cleared afterwards, so this test alone does not fail at teardown."""
    result = runner.invoke(create_app(), ["search", "ethics"])

    assert result.exit_code == ExitCode.INTERNAL_ERROR, result.output
    assert no_provider_is_built == ["ServiceContainer.federated_search"]
    no_provider_is_built.clear()


# ------------------------------------------------------------------------------------------------
# What is kept
# ------------------------------------------------------------------------------------------------


def test_within_keeps_a_result_whose_title_holds_the_words(saved_file: Path) -> None:
    result = within(saved_file, "passenger pigeon", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    assert kept_ranks(result) == [5]


def test_within_keeps_a_result_on_its_subject_alone(saved_file: Path) -> None:
    result = within(saved_file, "conservation ethics", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    assert kept_ranks(result) == [1, 2]


def test_within_a_word_in_neither_title_nor_subject_keeps_nothing_and_exits_7(saved_file: Path) -> None:
    result = within(saved_file, "cloning", json_output=True)

    assert result.exit_code == ExitCode.NO_RESULTS == 7, result.output
    error = json.loads(result.stdout)["error"]
    assert error["code"] == "NO_RESULTS"
    assert error["message"] == f'no result saved in {saved_file} holds every word of "cloning"'
    assert error["details"]["results"] == []
    assert error["details"]["within"]["kept"] == 0


def test_within_needs_every_word_not_any_word(saved_file: Path) -> None:
    """Only rank 3's title holds both. With any word, ranks 1 and 5 (`invented`) would join it."""
    result = within(saved_file, "invented mammoth", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    assert kept_ranks(result) == [3]


def test_within_keeps_the_saved_rank_and_order(saved_file: Path) -> None:
    """`invented` is in ranks 1, 3 and 5's titles: by title they would be 3, 5, 1; renumbered, 1, 2, 3."""
    result = within(saved_file, "invented", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    assert [(item["rank"], item["title"]) for item in data_of(result)["results"]] == [
        (1, "Reviving lost species: an invented ledger of costs"),
        (3, "Invented ecologies after the mammoth's return"),
        (5, "Mourning the passenger pigeon: an invented elegy"),
    ]


def test_within_ignores_case_and_splits_on_an_apostrophe(saved_file: Path) -> None:
    assert kept_ranks(within(saved_file, "NATURE'S", json_output=True)) == [2]
    assert kept_ranks(within(saved_file, "Mammoth’s", json_output=True)) == [3]


# ------------------------------------------------------------------------------------------------
# What it prints
# ------------------------------------------------------------------------------------------------


def test_within_prints_the_searchs_table_and_a_footer_naming_the_file_and_no_provider(
    saved_file: Path,
) -> None:
    result = within(saved_file, "animal")

    assert result.exit_code == ExitCode.OK, result.output
    text = result.stdout
    assert '2 of 6 saved results for "animal" within "de-extinction"' in text
    for header in ("Rank", "Title", "Publisher / venue", "Date", "Type", "Access", "Why"):
        assert header in text
    first = row_with(result, "Reviving lost species")
    fourth = row_with(result, "resurrected animal")
    assert flat(first).split(" ")[0] == "1"
    assert all(
        cell in first
        for cell in ("Invented Journal", "2024-03-01", "scholarly", "UNKNOWN", "placeholder reason 1")
    )
    assert all(cell in fourth for cell in ("undated", "placeholder reason 4"))
    assert text.index("Reviving lost species") < text.index("resurrected animal")
    assert "Duties to the vanished" not in text
    assert below_table(result) == [
        f"Within {saved_file} (file dated 2026-11-12): 2 of 6 results kept, in their saved rank.",
        "No provider was asked. Matched on titles and subjects.",
    ]


def test_within_shows_access_as_a_search_does(saved_file: Path) -> None:
    result = within(saved_file, "duties")
    third = within(saved_file, "ecologies")

    assert "UNKNOWN (open access)" in row_with(result, "Duties")
    assert "ACCESSIBLE" in row_with(third, "mammoth's return")


def test_within_json_has_the_searchs_shape_and_the_saved_results_unchanged(saved_file: Path) -> None:
    result = within(saved_file, "conservation ethics", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    data = data_of(result)
    assert set(data) == SEARCH_KEYS | {"within"}
    assert data["results"] == [SAVED["results"][0], SAVED["results"][1]]
    assert {key: data[key] for key in ("search_id", "query", "status", "filters", "expansion")} == {
        key: SAVED[key] for key in ("search_id", "query", "status", "filters", "expansion")
    }
    assert (data["narrowing"], data["providers"], data["provider_calls"], data["provider_health"]) == (
        [],
        [],
        [],
        [],
    )
    assert data["within"] == {
        "file": str(saved_file),
        "file_date": "2026-11-12",
        "words": "conservation ethics",
        "kept": 2,
        "of": 6,
        "matched_on": ["title", "subjects"],
        "note": None,
    }


def test_within_never_prints_an_abstract_a_hand_edited_file_carries(tmp_path: Path) -> None:
    document = copy.deepcopy(SAVED)
    document["results"][0]["abstract"] = "ABSTRACTSENTINEL words of an abstract"
    document["results"][0]["snippet"] = "SNIPPETSENTINEL words of a snippet"
    path = write(tmp_path / "edited.json", document)

    as_json = within(path, "reviving", json_output=True)
    table = within(path, "reviving")

    assert as_json.exit_code == table.exit_code == ExitCode.OK, as_json.output
    for result in (as_json, table):
        assert "SENTINEL" not in result.stdout + result.stderr
    assert data_of(as_json)["results"] == [SAVED["results"][0]]


# ------------------------------------------------------------------------------------------------
# A saved date's precision (v1-e08-t12)
# ------------------------------------------------------------------------------------------------

NO_KEY: Final = "<no date_precision key>"
"""What a lookup reads when a result has no `date_precision`, so a missing key fails at an assertion."""

DATE_COLUMN: Final = 3
"""The table's Date cell: after Rank, Title and Publisher / venue."""


def date_shown(result: Result, text: str) -> str:
    """The Date cell of the table's row holding `text` (a row, not the title above the table)."""
    found = [line for line in result.stdout.splitlines() if text in line and "│" in line]
    assert found, f"no row holds {text!r}: {result.stdout!r}"
    return [cell.strip() for cell in found[0].split("│")[1:-1]][DATE_COLUMN]


def test_within_shows_a_saved_year_only_date_as_the_year_as_a_search_does(saved_file: Path) -> None:
    result = within(saved_file, "pigeon")

    assert result.exit_code == ExitCode.OK, result.output
    assert date_shown(result, "passenger pigeon") == "2021"
    assert "2021-01" not in result.stdout


def test_within_shows_a_saved_month_only_date_as_the_month_as_a_search_does(saved_file: Path) -> None:
    result = within(saved_file, "genetic rescue")

    assert result.exit_code == ExitCode.OK, result.output
    assert date_shown(result, "genetic rescue") == "2023-03"
    assert "2023-03-01" not in result.stdout


def test_within_shows_a_saved_day_to_the_day_and_an_undated_result_as_undated(saved_file: Path) -> None:
    result = within(saved_file, "animal")

    assert result.exit_code == ExitCode.OK, result.output
    assert (date_shown(result, "Reviving lost species"), date_shown(result, "resurrected animal")) == (
        "2024-03-01",
        "undated",
    )


def test_within_json_carries_each_saved_date_precision_beside_published_at(saved_file: Path) -> None:
    result = within(saved_file, "invented", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    kept = data_of(result)["results"]
    assert [(item["rank"], item["published_at"], item.get("date_precision", NO_KEY)) for item in kept] == [
        (1, "2024-03-01T00:00:00+00:00", "day"),
        (3, "2024-03-01T00:00:00+00:00", "day"),
        (5, "2021-01-01T00:00:00+00:00", "year"),
    ]
    for item in kept:
        keys = [*item, "<end>"]
        assert keys[keys.index("published_at") + 1] == "date_precision", keys


def test_within_carries_an_undated_results_null_precision(saved_file: Path) -> None:
    result = within(saved_file, "resurrected", json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    [item] = data_of(result)["results"]
    assert (item["published_at"], item.get("date_precision", NO_KEY)) == (None, None)


def test_within_a_file_saved_before_date_precision_shows_its_dates_to_the_day_and_says_nothing_new(
    saved_before_date_precision: Path,
) -> None:
    """Such a file does not say how precisely a date was known, so its dates show as they always did:
    the year-only and month-only dates as their period's first day. The footer is the newer file's."""
    year = within(saved_before_date_precision, "pigeon")
    month = within(saved_before_date_precision, "genetic rescue")
    as_json = within(saved_before_date_precision, "invented", json_output=True)

    assert year.exit_code == month.exit_code == as_json.exit_code == ExitCode.OK, year.output
    assert (date_shown(year, "passenger pigeon"), date_shown(month, "genetic rescue")) == (
        "2021-01-01",
        "2023-03-01",
    )
    assert below_table(year) == [
        f"Within {saved_before_date_precision} (file dated 2026-11-12): 1 of 6 results kept, in their "
        "saved rank.",
        "No provider was asked. Matched on titles and subjects.",
    ]
    on_file = json.loads(saved_before_date_precision.read_text(encoding="utf-8"))["results"]
    assert data_of(as_json)["results"] == [on_file[0], on_file[2], on_file[4]]
    assert data_of(as_json)["within"]["note"] is None


# ------------------------------------------------------------------------------------------------
# A file saved before results kept their subjects
# ------------------------------------------------------------------------------------------------


def test_within_an_older_file_matches_titles_only_with_a_note_to_search_again(older_file: Path) -> None:
    table = within(older_file, "mourning")
    as_json = within(older_file, "mourning", json_output=True)

    assert table.exit_code == as_json.exit_code == ExitCode.OK, table.output
    assert below_table(table) == [
        f"Within {older_file} (file dated 2026-11-12): 1 of 6 results kept, in their saved rank.",
        f"No provider was asked. {OLDER_NOTE}",
    ]
    within_block = data_of(as_json)["within"]
    assert (within_block["matched_on"], within_block["note"]) == (["title"], OLDER_NOTE)
    assert kept_ranks(as_json) == [5]


def test_within_an_older_file_finds_nothing_by_subject_and_says_why(older_file: Path) -> None:
    result = within(older_file, "conservation ethics")

    assert result.exit_code == ExitCode.NO_RESULTS, result.output
    said = flat(result.stderr)
    assert f'no result saved in {older_file} holds every word of "conservation ethics" in its title' in said
    assert flat(OLDER_NOTE) in said


# ------------------------------------------------------------------------------------------------
# Refusals: exit 2, naming the path and why
# ------------------------------------------------------------------------------------------------


def test_within_a_missing_file_exits_2_naming_it(tmp_path: Path) -> None:
    missing = tmp_path / "no-such-search.json"

    table = within(missing, "ethics")
    as_json = within(missing, "ethics", json_output=True)

    assert table.exit_code == as_json.exit_code == ExitCode.USAGE_ERROR == 2, table.output
    assert f"{missing}: no such file" in flat(table.stderr)
    error = json.loads(as_json.stdout)["error"]
    assert (error["code"], error["exit_code"]) == ("USAGE_ERROR", 2)
    assert f"{missing}: no such file" in error["message"]


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        pytest.param("not json at all\n", "is not JSON", id="not-json"),
        pytest.param(
            "[1, 2, 3]\n", "is not a saved search: it holds a JSON array, not a search object", id="an-array"
        ),
        pytest.param(
            '{"status": "ok", "data": {}}\n', "is not a saved search: it has no search_id", id="an-envelope"
        ),
        pytest.param(
            json.dumps({**SAVED, "results": None}),
            "is not a saved search: it has no results list",
            id="no-results",
        ),
        pytest.param(
            json.dumps({**SAVED, "results": [{"title": "no rank"}]}),
            "is not a saved search: its result 1 has no rank",
            id="a-result-without-a-rank",
        ),
    ],
)
def test_within_a_file_that_is_not_a_saved_search_exits_2_saying_why(
    tmp_path: Path, content: str, reason: str
) -> None:
    path = tmp_path / "not-a-search.json"
    path.write_text(content, encoding="utf-8")

    result = within(path, "ethics", json_output=True)

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    error = json.loads(result.stdout)["error"]
    assert error["code"] == "USAGE_ERROR"
    assert f"{path} {reason}" in error["message"]


def test_within_a_directory_exits_2_naming_it(tmp_path: Path) -> None:
    result = within(tmp_path, "ethics")

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert f"{tmp_path} is a directory, not a saved search" in flat(result.stderr)


def test_within_words_with_no_letters_or_digits_exit_2(saved_file: Path) -> None:
    result = within(saved_file, "' - !")

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert "has no words to match" in flat(result.stderr)


@pytest.mark.parametrize(
    "option",
    [
        ["--since", "2020-01-01"],
        ["--max-results", "20"],
        ["--providers", "openalex"],
        ["--argument", "politics-da", "--need", "link"],
        ["--topic", "policy-2026-27-nhi"],
        ["--save", "again.json"],
        ["--auto-cut", "2"],
    ],
)
def test_within_refuses_a_new_searchs_options(saved_file: Path, option: list[str]) -> None:
    result = within(saved_file, "ethics", *option)

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    said = flat(result.stderr)
    assert "--within reads a saved search and asks no provider" in said
    assert option[0] in said


def test_within_takes_the_format_option(saved_file: Path) -> None:
    result = within(saved_file, "ethics", "--format", "json")

    assert result.exit_code == ExitCode.OK, result.output
    assert kept_ranks(result) == [1, 2]


def test_help_says_within_narrows_a_saved_search_without_asking_a_provider() -> None:
    result = runner.invoke(create_app(), ["search", "--help"], env={"COLUMNS": "250"})

    assert result.exit_code == ExitCode.OK
    help_text = flat(result.stdout)
    assert "--within" in help_text
    assert "asks no provider" in help_text
