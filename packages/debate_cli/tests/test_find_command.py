"""`debate-research find "<sentence>" --topic <id>`, offline, through the real app and container (v1-e08-t31).

The seams are `search --auto-cut`'s (`test_search_command.py`'s `cutting`): the real OpenAlex and feed
adapters over recorded bodies, the HTTP cassettes for every article fetch, Crossref's recorded answer, and
fake model routers only. `search.claim` goes to the search router the test registers
(`"search_model_router"`), a :class:`ScriptedModelRouter` given the reading by hand; `card.select` and
`card.markup` to :class:`EveryPageRouter`, here behind :class:`NeedRecorder`, which keeps the research need
each cut was asked for. The live-mode checks let the container build every router itself, through the
usage log and the budget guard, over the Bedrock stand-in, which answers `search.claim` with
:data:`MODEL_CLAIM`; nothing leaves the process.

Expected lines, queries, ids and report fields are written by hand (working agreement 6).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import BaseModel
from tests.fixtures.card.every_page_router import EVERY_PAGE_MARKUP, EVERY_PAGE_TAG, EveryPageRouter
from tests.fixtures.http.cassettes import transport_with_page
from tests.fixtures.pdf_pages.journal_pages import DECLARES_A_PDF, HELP, VIEWER, article_page
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.commands import find as find_command
from debate_cli.commands.find import default_output
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_core.application.budget import BudgetExceededError
from debate_core.application.claim_reading import CLAIM_PROMPT_ID
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.structured_output import REPAIR_PROMPT_ID
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    RerankResponse,
    TaskClass,
)
from debate_core.evidence.selection_contract import CARD_MARKUP_PROMPT_ID, CARD_SELECT_PROMPT_ID
from debate_core.integrations import bedrock
from debate_core.retrieval.access import ARTICLE_IN_PDF_REASON
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.virtual_time import run_in_virtual_time

from .cards_with_warnings import EVERY_WARNING_FIELDS, assert_every_warning_is_under, warn_about_every_card
from .ceiling_spending_bedrock import MODEL_CLAIM, usage_records
from .robots_answers import (
    NOT_KNOWN_WHICH,
    REFUSED_PAGE,
    ROBOTS_ANSWERS,
    RobotsAnswer,
    says_only_what_is_known,
    transport_answering,
)
from .test_search_command import (
    EVIDENCE_WORD,
    NEWS_PAGE,
    SECTION,
    TO_THE_LAST_CENT,
    VERIFYING_PAGES,
    PacedProviders,
    Seams,
    auto_cut,
    bundle_paragraphs,
    joined,
)
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import data_dir as data_dir  # noqa: F401 - a fixture
from .test_search_command import live_cutting as live_cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

runner = CliRunner()

MILITARY_AI: Final = "ld-2027-jan-feb-military-ai"
SENTENCE: Final = "Autonomous weapons lower the threshold for war"
QUERIES: Final = ("autonomous weapons threshold for war", "military AI escalation risk")
READING: Final[dict[str, Any]] = {"queries": list(QUERIES), "argument": "threshold-for-war", "need": "link"}
"""The reading the scripted search router answers: the military AI topic's first DA, its link."""

NO_AGE_LIMIT: Final = (
    "Age limit: none. If your sentence is about how things stand now, add --since and a date."
)
READ_LINES: Final = [
    "Argument: threshold-for-war (Lowers the threshold for war)",
    "Need: link (Link)",
    NO_AGE_LIMIT,
    "Queries: autonomous weapons threshold for war | military AI escalation risk",
]
UNREAD_LINES: Final = [
    "Argument: none",
    "Need: none",
    NO_AGE_LIMIT,
    f"Queries: {SENTENCE}",
    "Warning: the model could not be asked; searched the sentence alone (PROVIDER_UNAVAILABLE)",
]


class NeedRecorder:
    """`EveryPageRouter`, keeping the research need of every `card.select` call it answers."""

    def __init__(self, inner: EveryPageRouter | None = None) -> None:
        self._inner = inner or EveryPageRouter()
        self.needs: list[str] = []

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if prompt.prompt_id == CARD_SELECT_PROMPT_ID:
            need = prompt.variables["research_need"]
            assert isinstance(need, str)
            self.needs.append(need)
        return await self._inner.generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        raise AssertionError("cutting a card embeds nothing")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        raise AssertionError("cutting a card reranks nothing")


@pytest.fixture
def finding(cutting: Seams) -> Seams:
    """`cutting`, with the reading scripted and every cut's research need kept."""
    cutting.router = ScriptedModelRouter([READING])
    cutting.card_router = NeedRecorder()
    return cutting


def find(*arguments: str, json_output: bool = False) -> Result:
    return runner.invoke(create_app(), [*(["--json"] if json_output else []), "find", *arguments])


def find_into(out: Path, *options: str, sentence: str = SENTENCE, json_output: bool = False) -> Result:
    return find(sentence, "--topic", MILITARY_AI, "--output", str(out), *options, json_output=json_output)


def report_of(out: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(
        out.with_name(f"{out.stem}.report.json").read_text(encoding="utf-8")
    )
    return document


def recorded_needs(seams: Seams) -> list[str]:
    assert isinstance(seams.card_router, NeedRecorder)
    return seams.card_router.needs


# ------------------------------------------------------------------------------------------------
# Reading the sentence (ac1)
# ------------------------------------------------------------------------------------------------


def test_find_prints_how_it_read_the_sentence_before_it_searches_and_asks_the_readings_queries(
    finding: Seams, tmp_path: Path
) -> None:
    result = find_into(tmp_path / "bundle.docx")

    assert result.exit_code == ExitCode.OK, result.output
    stderr = result.stderr.splitlines()
    assert stderr[:4] == READ_LINES
    assert stderr[4].startswith("Searching every enabled provider for"), stderr
    assert finding.providers.openalex_queries() == [joined(*QUERIES)]
    (call,) = finding.router.calls
    assert (call.prompt.prompt_id, call.task_class) == (CLAIM_PROMPT_ID, TaskClass.HIGH_VOLUME)
    variables = call.prompt.variables
    assert (variables["sentence"], variables["topic"]) == (
        SENTENCE,
        "artificial intelligence for offensive military operations",
    )
    arguments = variables["arguments"]
    assert isinstance(arguments, str)
    assert "- threshold-for-war: Lowers the threshold for war (da)" in arguments.splitlines()
    assert "- politics-da: Politics DA (da)" not in arguments.splitlines(), "a policy DA on an LD topic"


def test_a_reading_the_model_cannot_give_searches_the_sentence_alone_says_so_and_still_cuts(
    finding: Seams, tmp_path: Path
) -> None:
    finding.router = ScriptedModelRouter([ProviderUnavailable("bedrock", "unreachable")])
    out = tmp_path / "bundle.docx"

    result = find_into(out)

    assert result.exit_code == ExitCode.OK, result.output
    assert result.stderr.splitlines()[:5] == UNREAD_LINES
    assert finding.providers.openalex_queries() == [SENTENCE]
    claim = report_of(out)["claim"]
    assert (claim["queries"], claim["argument"], claim["need"], claim["fell_open"]) == (
        [SENTENCE],
        None,
        None,
        True,
    )
    assert recorded_needs(finding) and set(recorded_needs(finding)) == {SENTENCE}


def test_a_sentence_no_argument_fits_prints_none_and_searches_the_readings_queries(
    finding: Seams, tmp_path: Path
) -> None:
    finding.router = ScriptedModelRouter([{"queries": list(QUERIES), "argument": None, "need": None}])

    result = find_into(tmp_path / "bundle.docx")

    assert result.exit_code == ExitCode.OK, result.output
    assert result.stderr.splitlines()[:4] == [*UNREAD_LINES[:3], READ_LINES[3]]
    assert finding.providers.openalex_queries() == [joined(*QUERIES)]


# ------------------------------------------------------------------------------------------------
# Cutting for the sentence (ac2)
# ------------------------------------------------------------------------------------------------


def test_find_cuts_three_verified_cards_each_for_the_sentence_into_one_bundle_headed_by_it(
    finding: Seams, tmp_path: Path
) -> None:
    out = tmp_path / "bundle.docx"

    result = find_into(out)

    assert result.exit_code == ExitCode.OK, result.output
    assert recorded_needs(finding) and set(recorded_needs(finding)) == {SENTENCE}
    paragraphs = bundle_paragraphs(out)
    assert paragraphs[0] == SENTENCE
    end = paragraphs.index(SECTION) if SECTION in paragraphs else len(paragraphs)
    assert paragraphs[:end].count(EVERY_PAGE_TAG) == 3
    report = report_of(out)
    assert {entry["url"] for entry in report["entries"] if entry["status"] == "VERIFIED"} == VERIFYING_PAGES
    assert (report["wanted"], report["verified"], report["complete"], report["stop_reason"]) == (
        3,
        3,
        True,
        "COMPLETE",
    )
    assert (report["block"], report["argument"], report["need"], report["query"]) == (
        SENTENCE,
        None,
        SENTENCE,
        SENTENCE,
    )
    assert report["claim"] == {
        "sentence": SENTENCE,
        "queries": list(QUERIES),
        "argument": "threshold-for-war",
        "need": "link",
        "fell_open": False,
        "warning": None,
        "prompt": "search.claim@1.0.0",
    }
    manifest = json.loads(out.with_name("bundle.manifest.json").read_text(encoding="utf-8"))
    assert [card["verification_status"] for card in manifest["cards"][:3]] == ["VERIFIED"] * 3
    assert EVIDENCE_WORD not in result.stdout
    assert EVIDENCE_WORD not in out.with_name("bundle.report.json").read_text(encoding="utf-8")


@pytest.mark.parametrize("command", ["find", "search --auto-cut"])
def test_a_found_page_that_shows_its_article_as_a_pdf_is_passed_over_before_any_model_call(
    cutting: Seams, tmp_path: Path, command: str
) -> None:
    cutting.articles = transport_with_page(NEWS_PAGE, article_page(VIEWER + HELP, head=DECLARES_A_PDF))
    cutting.router = ScriptedModelRouter([READING])
    cutting.card_router = asked = EveryPageRouter()
    out = tmp_path / "bundle.docx"

    result = find_into(out, "--cards", "2") if command == "find" else auto_cut(out, wanted=2)

    assert result.exit_code == ExitCode.OK, result.output
    entries = {entry["url"]: entry for entry in report_of(out)["entries"]}
    passed_over = entries.pop(NEWS_PAGE)
    assert (passed_over["status"], passed_over["reasons"]) == ("SKIPPED", ["SOURCE_NOT_ACCESSIBLE"])
    assert passed_over["details"] == [ARTICLE_IN_PDF_REASON]
    cards = [entry for entry in entries.values() if entry["card_id"] is not None]
    assert asked.prompts.count(CARD_SELECT_PROMPT_ID) == len(cards) >= 2


def test_find_shows_every_warning_cut_shows_and_saves_it_as_auto_cut_does(
    finding: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    warn_about_every_card(monkeypatch)
    out = tmp_path / "bundle.docx"

    result = find_into(out, "--cards", "1")

    assert result.exit_code == ExitCode.OK, result.output
    [entry] = [entry for entry in report_of(out)["entries"] if entry["section"] is not None]
    assert_every_warning_is_under(result.stdout, entry["rank"], entry["title"])
    assert {key: entry[key] for key in EVERY_WARNING_FIELDS} == EVERY_WARNING_FIELDS


def test_cards_sets_how_many_verified_cards_a_find_stops_at(finding: Seams, tmp_path: Path) -> None:
    out = tmp_path / "bundle.docx"

    result = find_into(out, "--cards", "1")

    assert result.exit_code == ExitCode.OK, result.output
    report = report_of(out)
    assert (report["wanted"], report["verified"], report["stop_reason"]) == (1, 1, "COMPLETE")


def test_find_json_carries_the_reading_the_search_and_the_report(finding: Seams, tmp_path: Path) -> None:
    out = tmp_path / "bundle.docx"

    result = find_into(out, json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    [line] = result.stdout.splitlines()
    data = json.loads(line)["data"]
    assert list(data) == ["claim", "search", "auto_cut"]
    assert data["claim"]["queries"] == list(QUERIES)
    assert data["search"]["query"] == SENTENCE
    assert data["auto_cut"] == report_of(out)


def test_find_without_output_names_the_bundle_after_the_sentences_first_six_words(
    finding: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)

    result = find(SENTENCE, "--topic", MILITARY_AI, "--cards", "1")

    assert result.exit_code == ExitCode.OK, result.output
    assert sorted(path.name for path in tmp_path.glob("autonomous*")) == [
        "autonomous-weapons-lower-the-threshold-for.docx",
        "autonomous-weapons-lower-the-threshold-for.manifest.json",
        "autonomous-weapons-lower-the-threshold-for.report.json",
    ]


def test_a_bundle_name_takes_letters_and_digits_alone_and_a_sentence_of_neither_is_find() -> None:
    assert default_output("Drones: 2x cheaper, (and) faster!") == Path("drones-2x-cheaper-and-faster.docx")
    assert default_output("¿…?") == Path("find.docx")


def test_find_stops_at_the_budget_guard_exits_9_and_writes_its_report(finding: Seams, tmp_path: Path) -> None:
    finding.card_router = NeedRecorder(
        EveryPageRouter(
            refuse={
                2: BudgetExceededError(
                    limit_name="per-run", limit_usd=0.05, spent_usd=0.04, ceiling_usd=0.02, model_id="m"
                )
            }
        )
    )
    out = tmp_path / "bundle.docx"

    result = find_into(out, "--max-cost", "0.05")

    assert result.exit_code == ExitCode.BUDGET_EXCEEDED, result.output
    report = report_of(out)
    assert report["stop_reason"] == "BUDGET_EXCEEDED"
    assert "BUDGET_EXCEEDED" in [entry["status"] for entry in report["entries"]]
    assert report["max_cost_usd"] == 0.05
    (container,) = finding.containers
    assert container.settings.models.budget_usd_per_run == 0.05


def test_a_find_no_provider_answered_ends_as_search_does_with_its_reading_and_cuts_nothing(
    finding: Seams, tmp_path: Path
) -> None:
    finding.providers.openalex_status = 500
    finding.providers.feed_status = 500
    out = tmp_path / "bundle.docx"

    result = find_into(out, json_output=True)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    details = json.loads(result.stdout)["error"]["details"]
    assert details["claim"]["queries"] == list(QUERIES)
    assert not out.exists()
    assert not out.with_name("bundle.report.json").exists()
    assert recorded_needs(finding) == []


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        pytest.param(
            [SENTENCE, "--topic", "no-such-topic"], "unknown topic 'no-such-topic'", id="unknown topic"
        ),
        pytest.param(["  ", "--topic", MILITARY_AI], "say in one sentence", id="blank sentence"),
        pytest.param(
            [SENTENCE, "--topic", MILITARY_AI, "--card-format", "nope"], "nope", id="unknown profile"
        ),
        pytest.param([SENTENCE, "--topic", MILITARY_AI, "--cards", "0"], "0", id="no cards"),
        pytest.param([SENTENCE], "--topic", id="no topic"),
        pytest.param(
            [SENTENCE, "--topic", MILITARY_AI, "--since", "2026-10-22"], "is in the future", id="future date"
        ),
        pytest.param([SENTENCE, "--topic", MILITARY_AI, "--since", "last year"], "--since", id="no date"),
    ],
)
def test_a_wrong_command_line_exits_2_before_any_model_call_or_search(
    finding: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, arguments: list[str], message: str
) -> None:
    monkeypatch.chdir(tmp_path)

    result = find(*arguments)

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert message in " ".join(result.output.split()).replace("│", "")
    assert finding.router.calls == []
    assert finding.providers.requests == []
    assert list(tmp_path.glob("*.json")) == []


def test_find_and_search_take_every_topic_of_the_taxonomy_whatever_the_tubs_form_offers() -> None:
    """`v1-e42-t36`: a topic that is over leaves the tub's form alone. Both commands check `--topic` here."""
    services = ServiceContainer()

    for topic in services.argument_taxonomy().topics:
        services.search_topics().check(topic.id)


def test_find_help_documents_its_options_and_exit_codes() -> None:
    result = runner.invoke(create_app(), ["find", "--help"], env={"COLUMNS": "200"})

    assert result.exit_code == ExitCode.OK
    for text in (
        "--topic",
        "--cards",
        "--output",
        "--card-format",
        "--since",
        "--max-cost",
        "0  N cards are VERIFIED",
        "8  short",
        "9  budget exceeded",
    ):
        assert text in result.stdout


# ------------------------------------------------------------------------------------------------
# --max-cost holds the reading's call and every cut's, live (ac2, the spec's forbidden spending)
# ------------------------------------------------------------------------------------------------


def uncapped_calls(seams: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Every call a find with no limit makes, in a data directory of its own."""
    measured = tmp_path / "measured"
    (measured / "out").mkdir(parents=True)
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(measured / "data"))
    result = find_into(measured / "out" / "bundle.docx")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    assert result.exit_code == ExitCode.OK, result.output
    return usage_records(measured / "data")


def test_a_live_find_reads_the_sentence_first_and_counts_it_in_the_commands_cost(
    live_cutting: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = uncapped_calls(live_cutting, tmp_path, monkeypatch)

    assert calls[0]["prompt_id"] == CLAIM_PROMPT_ID
    assert {call["prompt_id"] for call in calls[1:]} == {"card.select", "card.markup"}
    assert len({call["run_id"] for call in calls}) == 1
    report = report_of(tmp_path / "measured" / "out" / "bundle.docx")
    assert report["claim"]["queries"] == MODEL_CLAIM["queries"]
    assert report["command_cost_usd"] == pytest.approx(sum(call["estimated_cost_usd"] for call in calls))
    assert report["command_cost_usd"] > report["cost_usd"]


def test_a_live_find_a_cent_short_of_what_it_needs_never_spends_past_max_cost(
    live_cutting: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    needed = sum(call["estimated_cost_usd"] for call in uncapped_calls(live_cutting, tmp_path, monkeypatch))
    limit = needed * (1 - TO_THE_LAST_CENT)
    out = tmp_path / "bundle.docx"

    result = find_into(out, "--max-cost", repr(limit))

    assert result.exit_code == ExitCode.BUDGET_EXCEEDED, result.output
    records = usage_records(tmp_path / "data")
    spent = sum(record["estimated_cost_usd"] for record in records)
    assert spent <= limit, f"the command spent ${spent:.6f} under a ${limit:.6f} limit"
    assert records[0]["prompt_id"] == CLAIM_PROMPT_ID
    report = report_of(out)
    assert report["stop_reason"] == "BUDGET_EXCEEDED"
    assert report["verified"] < 3


def test_a_live_find_with_no_room_for_the_reading_searches_the_sentence_and_spends_nothing(
    live_cutting: Seams, tmp_path: Path
) -> None:
    out = tmp_path / "bundle.docx"

    result = find_into(out, "--max-cost", "0")

    assert result.exit_code == ExitCode.BUDGET_EXCEEDED, result.output
    assert usage_records(tmp_path / "data") == []
    warning = result.stderr.splitlines()[4]
    assert warning == (
        "Warning: the budget guard refused the reading; searched the sentence alone (BUDGET_EXCEEDED_ERROR)"
    )
    assert live_cutting.providers.openalex_queries() == [SENTENCE]
    report = report_of(out)
    assert report["claim"]["fell_open"] is True
    assert [(entry["status"], entry["reasons"]) for entry in report["entries"]][-1] == (
        "BUDGET_EXCEEDED",
        ["BUDGET_EXCEEDED"],
    )
    assert report["verified"] == 0


# ------------------------------------------------------------------------------------------------
# The whole command in replay (ac2): what record mode recorded, replayed with no model to ask
# ------------------------------------------------------------------------------------------------


def no_live_model(*_: Any, **__: Any) -> Any:
    raise AssertionError("a replayed find builds no live model router")


def test_a_find_replays_the_whole_command_from_what_record_mode_recorded(
    live_cutting: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Record mode asks the stand-in and files every answer under the data directory; replay mode
    answers the reading and every cut from those files alone, with the stand-in gone, and cuts the same
    cards from the same results.

    Record mode refuses to run when `CI=true`. Like the landscape evaluate tests, this test clears the
    flag: it records the stand-in's answers into its own temporary data directory, never a committed
    cassette."""
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("DEBATE_MODEL_MODE", "record")
    recorded = find_into(tmp_path / "recorded.docx")
    assert recorded.exit_code == ExitCode.OK, recorded.output
    cassettes = tmp_path / "data" / "search" / "model-cassettes" / CLAIM_PROMPT_ID
    assert len(list(cassettes.glob("*.json"))) == 1

    monkeypatch.setenv("DEBATE_MODEL_MODE", "replay")
    monkeypatch.setattr(bedrock, "bedrock_router_factory", no_live_model)
    replayed = find_into(tmp_path / "replayed.docx")

    assert replayed.exit_code == ExitCode.OK, replayed.output
    assert replayed.stderr.splitlines()[:4] == [
        "Argument: threshold-for-war (Lowers the threshold for war)",
        "Need: link (Link)",
        NO_AGE_LIMIT,
        "Queries: " + " | ".join(MODEL_CLAIM["queries"]),
    ]
    first, second = report_of(tmp_path / "recorded.docx"), report_of(tmp_path / "replayed.docx")
    assert [(entry["url"], entry["status"]) for entry in second["entries"]] == [
        (entry["url"], entry["status"]) for entry in first["entries"]
    ]
    assert second["verified"] == 3
    assert second["claim"] == first["claim"]
    assert second["cost_usd"] == 0.0


# ------------------------------------------------------------------------------------------------
# Pacing Crossref and Semantic Scholar across a find's queries (v1-e08-t32, ac1)
# ------------------------------------------------------------------------------------------------

FOUR_QUERIES: Final = (
    "autonomous weapons threshold for war",
    "military AI escalation risk",
    "lethal autonomy deterrence stability",
    "AI arms race crisis instability",
)
FOUR_READING: Final[dict[str, Any]] = {
    "queries": list(FOUR_QUERIES),
    "argument": "threshold-for-war",
    "need": "link",
}


@pytest.fixture
def paced(finding: Seams, monkeypatch: pytest.MonkeyPatch) -> PacedProviders:
    """A find read into four queries, searched on virtual time over Crossref (the public pool: no contact
    email) and Semantic Scholar (keyed), each answering with nothing unless a test scripts a status."""
    finding.router = ScriptedModelRouter([FOUR_READING])
    providers = PacedProviders()
    providers.install(finding, monkeypatch)
    monkeypatch.setattr(find_command, "_run", run_in_virtual_time)
    return providers


def test_a_find_of_four_queries_asks_crossref_and_semantic_scholar_no_faster_than_their_paces(
    paced: PacedProviders, tmp_path: Path
) -> None:
    """Written by hand. A find is one search, and each provider's pacer spans all of its queries:
    Crossref's public pool one a second, one at a time, so its four requests go at 0, 1, 2 and 3 s, each
    answered 0.25 s later; Semantic Scholar one every 2 s, at 0, 2, 4 and 6 s. Each query is
    asked of each once, in the reading's order. Both answer with nothing, so nothing is skipped and
    nothing matched (exit 7)."""
    result = find_into(tmp_path / "find.docx")

    assert result.exit_code == ExitCode.NO_RESULTS, result.output
    assert paced.times("crossref") == [0.0, 1.0, 2.0, 3.0]
    assert paced.times("semantic_scholar") == [0.0, 2.0, 4.0, 6.0]
    assert paced.queries("crossref") == list(FOUR_QUERIES)
    assert paced.queries("semantic_scholar") == list(FOUR_QUERIES)
    assert "Skipped" not in result.stderr


def test_a_find_whose_crossref_answers_one_429_asks_that_query_again_and_misses_nothing(
    paced: PacedProviders, tmp_path: Path
) -> None:
    """Written by hand (the PM's rulings of 2026-12-16 and 2026-12-29). Crossref answers its first
    request, sent at 0 s, at 0.25 s with a 429 and Retry-After: 2, so it is held until 2.25 s. The second
    query's turn comes at 1 s, inside that first hold, which ends long before the query stops being worth
    sending (13 s: the search's 15 s less the 2 s reserve): it waits, and is sent at 2.25 s; the third and
    fourth follow at the pace, at 3.25 and 4.25 s, and the refused query is asked once more, last, at 5.25 s.
    Semantic Scholar is untouched. Every query was answered, so nothing is skipped and nothing matched
    (exit 7)."""
    paced.crossref_statuses = [429]

    result = find_into(tmp_path / "find.docx")

    assert result.exit_code == ExitCode.NO_RESULTS, result.output
    assert paced.times("crossref") == [0.0, 2.25, 3.25, 4.25, 5.25]
    assert paced.queries("crossref") == [*FOUR_QUERIES, FOUR_QUERIES[0]]
    assert paced.times("semantic_scholar") == [0.0, 2.0, 4.0, 6.0]
    assert "Skipped" not in result.stderr


def test_a_find_whose_semantic_scholar_keeps_answering_429_sends_it_two_requests_and_says_so(
    paced: PacedProviders, tmp_path: Path
) -> None:
    """Written by hand (Q2: at most two requests per provider per find). Semantic Scholar answers every
    request 0.25 s after it with a 429 and Retry-After: 2. The first query, sent at 0 s, is held until
    2.25 s; the second waits it out and is sent at 2.25 s, and its 429 at 2.5 s is the second in a row,
    held until 4.5 s. The third's turn comes at 4.25 s, a pace after the second, inside that hold:
    refused, never sent, and the fourth at once. Two requests; the line says two were answered 429 and
    two not sent."""
    paced.semantic_scholar_statuses = [429, 429, 429, 429]

    result = find_into(tmp_path / "find.docx")

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    assert paced.times("semantic_scholar") == [0.0, 2.25]
    assert paced.queries("semantic_scholar") == list(FOUR_QUERIES[:2])
    assert paced.times("crossref") == [0.0, 1.0, 2.0, 3.0]
    skipped = "semantic_scholar: 2 of 4 queries answered HTTP 429, 2 not sent while holding off as it asked"
    assert f"Skipped: {skipped}" in result.stderr.splitlines()


# ------------------------------------------------------------------------------------------------
# A repaired answer says it was repaired (v1-e08-t32, ac2)
# ------------------------------------------------------------------------------------------------


class MarkupRepairedOnce:
    """`EveryPageRouter`, but the first `card.markup` answer does not fit its schema, and the repair's
    answer is the every-page markup: what a coach's find met on 2026-12-14."""

    def __init__(self) -> None:
        self._every = EveryPageRouter()
        self._scripted = ScriptedModelRouter()
        self._broken = False
        self.prompts: list[str] = []

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        self.prompts.append(prompt.prompt_id)
        if prompt.prompt_id == CARD_MARKUP_PROMPT_ID and not self._broken:
            self._broken = True
            # Enqueued and taken in one step, as EveryPageRouter does: no other cut's call can take it.
            self._scripted.enqueue({"not_a_markup_field": True})
            return await self._scripted.generate_structured(task_class, prompt, schema, params)
        if prompt.prompt_id == REPAIR_PROMPT_ID:
            self._scripted.enqueue(EVERY_PAGE_MARKUP)
            return await self._scripted.generate_structured(task_class, prompt, schema, params)
        return await self._every.generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        raise AssertionError("cutting a card embeds nothing")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        raise AssertionError("cutting a card reranks nothing")


def test_a_find_whose_markup_answer_was_repaired_says_it_was_repaired_and_not_only_that_it_failed(
    finding: Seams, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """Through the real container. The CLI configures no logging handler, so what the coach sees on stderr
    is each WARNING record's message: one, saying the markup answer failed validation and was repaired,
    and none saying only that it failed. The cut still verifies three cards."""
    caplog.set_level(logging.DEBUG, logger="debate_core.application.structured_output")
    router = MarkupRepairedOnce()
    finding.card_router = router

    result = find_into(tmp_path / "bundle.docx")

    assert result.exit_code == ExitCode.OK, result.output
    assert router.prompts.count(REPAIR_PROMPT_ID) == 1
    seen = [
        (record.getMessage(), vars(record)["prompt_id"])
        for record in caplog.records
        if record.name == "debate_core.application.structured_output" and record.levelno >= logging.WARNING
    ]
    assert seen == [("structured output failed validation and was repaired", CARD_MARKUP_PROMPT_ID)]


@pytest.mark.parametrize("answer", ROBOTS_ANSWERS)
def test_the_list_of_articles_says_which_robots_case_kept_a_page_and_a_later_search_how_to_ask_again(
    finding: Seams, tmp_path: Path, answer: RobotsAnswer
) -> None:
    """The article's record keeps the status alone, so a later search can't say which case it was."""
    finding.articles = transport_answering(answer)
    out, later = tmp_path / "find.docx", tmp_path / "later.docx"

    shown = find_into(out, "--cards", "4")
    shown_later = auto_cut(later, wanted=4)

    (entry,) = [entry for entry in report_of(out)["entries"] if entry["url"] == REFUSED_PAGE]
    (known,) = [entry for entry in report_of(later)["entries"] if entry["url"] == REFUSED_PAGE]
    assert REFUSED_PAGE not in finding.articles.requested
    for one in (entry, known):
        assert (one["access_status"], one["reasons"]) == ("ROBOTS_DISALLOWED", ["SOURCE_NOT_ACCESSIBLE"])
    assert entry["details"][0].startswith(answer.elsewhere)
    assert says_only_what_is_known(answer, " ".join(entry["details"]))
    assert known["details"][1] == NOT_KNOWN_WHICH
    asks_again = "To ask the site again, give the page's link to `debate-research cut`"
    assert [asks_again in " ".join(one["details"]) for one in (entry, known)] == [
        answer.reason == "robots_unreachable",
        True,
    ]
    for result, one in ((shown, entry), (shown_later, known)):
        assert f"Result {one['rank']}: {'. '.join(one['details'])}." in " ".join(result.stdout.split())
