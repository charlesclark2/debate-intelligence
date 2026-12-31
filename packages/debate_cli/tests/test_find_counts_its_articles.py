"""`find` and `search --auto-cut` leave their counts in the report and in a file of lines (v1-e43-t02).

Offline, through the real app and container, over `test_find_goes_past_unread_articles.py`'s 40 made-up
results. Which stage each ending has, and how the seconds are shared out, is `test_find_stages.py`'s.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from typer.testing import Result

from debate_cli.commands import find as find_command
from debate_cli.commands import search as search_command
from debate_cli.exit_codes import ExitCode
from debate_core.application.find_stages import FindLine
from debate_core.testing.fakes.model_router import ScriptedModelRouter

from .ceiling_spending_bedrock import usage_records
from .test_find_command import MILITARY_AI, QUERIES, READING, SENTENCE, find_into, report_of
from .test_find_goes_past_unread_articles import MadeUpArticles, MadeUpFeed
from .test_find_goes_past_unread_articles import finding as finding  # noqa: F401 - a fixture
from .test_search_command import Seams, auto_cut, search
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import live_cutting as live_cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import add_up_finds  # noqa: E402

LINES: Final = Path("data") / "find-stages"


def lines_of(tmp_path: Path) -> list[dict[str, Any]]:
    """Every line the commands wrote, each one a line the script reads."""
    texts = [line for path in (tmp_path / LINES).glob("*.jsonl") for line in path.read_text().splitlines()]
    return [FindLine.model_validate_json(text).model_dump(mode="json") for text in texts]


def search_40(out: Path, *options: str) -> Result:
    """`search --auto-cut` over the 40 made-up results, for the sentence's argument and need."""
    return search(
        QUERIES[0],
        *("--topic", MILITARY_AI, "--argument", "threshold-for-war", "--need", "link"),
        *("--auto-cut", "3", "--output", str(out), *options),
    )


def test_a_finds_report_and_its_line_say_what_became_of_every_article(finding: Seams, tmp_path: Path) -> None:
    """12 of the first 20 are refused and the 20th is short, so it goes on to the 33rd."""
    finding.articles = MadeUpArticles(refused=range(3, 15), short=[20])  # pyright: ignore[reportAttributeAccessIssue]
    out = tmp_path / "bundle.docx"

    result = find_into(out)

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    report = report_of(out)
    (line,) = lines_of(tmp_path)
    assert line == report["stages"]
    assert (line["command"], line["topic"], line["ended"]) == ("find", MILITARY_AI, report["stop_reason"])
    articles, printed = line["articles"], report["articles"]
    assert (articles["found"], articles["tried"], articles["not_reached"]) == (40, 33, 7)
    assert articles["tried_past_the_20th"] == 13
    assert articles["not_opened"]["blocked"] == 12
    assert articles["read"]["does_not_support"] == {"whole": 20, "short": 1}
    assert (articles["opened_in_full"], articles["short_pages_read"]) == (20, 1)
    assert articles["tried"] == printed["tried"]
    assert sum(articles["not_opened"].values()) == printed["could_not_be_read"]
    assert articles["read"]["does_not_support"]["short"] == printed["held_too_little_text"]
    assert line["prompts"] == {"card.select": ["1.1.0"], "search.claim": ["1.0.0"]}
    seconds = line["seconds"]
    assert all(seconds["parts"][part] > 0 for part in ("searching", "opening", "choosing"))
    ((written),) = (tmp_path / LINES).glob("*.jsonl")
    assert written.stat().st_mode & 0o777 == 0o600


def test_auto_cut_reads_as_many_articles_as_its_search_keeps(finding: Seams, tmp_path: Path) -> None:
    """v1-e43-t13's limit is `--max-results`, not 20."""
    titles = ("Autonomous weapons reduce political cost of war", f"{QUERIES[0]} risk-free warfare")
    finding.providers = MadeUpFeed(titles=titles)
    finding.articles = articles = MadeUpArticles(refused=[2])  # pyright: ignore[reportAttributeAccessIssue]
    out = tmp_path / "bundle.docx"

    result = search_40(out, "--max-results", "5")

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    report = report_of(out)
    assert (report["articles"]["read"], report["stop_reason"]) == (5, "READ_LIMIT_REACHED")
    assert len(articles.asked) == 6
    (line,) = lines_of(tmp_path)
    assert (line["command"], line) == ("search --auto-cut", report["stages"])


@pytest.mark.parametrize("command", [find_into, auto_cut], ids=["find", "search --auto-cut"])
def test_a_live_finds_dollars_by_part_add_up_to_the_commands_own(
    live_cutting: Seams, tmp_path: Path, command: Callable[[Path], Result]
) -> None:
    result = command(tmp_path / "bundle.docx")

    assert result.exit_code == ExitCode.OK, result.output
    spent: dict[str, float] = defaultdict(float)
    for call in usage_records(tmp_path / "data"):
        part = {"search.claim": "reading", "card.select": "choosing", "card.markup": "marking"}
        spent[part[call["prompt_id"]]] += call["estimated_cost_usd"]
    report = report_of(tmp_path / "bundle.docx")
    usd = report["stages"]["usd"]
    assert len(spent) == (3 if command is find_into else 2)
    assert {part: cost for part, cost in usd["parts"].items() if cost} == pytest.approx(dict(spent))
    assert usd["command"] == report["command_cost_usd"] == pytest.approx(sum(spent.values()))


def no_provider_answers(seams: Seams, monkeypatch: pytest.MonkeyPatch) -> None:
    seams.providers.openalex_status = seams.providers.feed_status = 500


def nothing_matches(seams: Seams, monkeypatch: pytest.MonkeyPatch) -> None:
    seams.providers = MadeUpFeed(items=0)


def breaks(error: BaseException) -> Callable[[Seams, pytest.MonkeyPatch], None]:
    def set_up(seams: Seams, monkeypatch: pytest.MonkeyPatch) -> None:
        def broken(*_: object, **__: object) -> None:
            raise error

        for command in (find_command, search_command):
            monkeypatch.setattr(command, "run_search", broken)

    return set_up


@pytest.mark.parametrize("command", [find_into, search_40], ids=["find", "search --auto-cut"])
@pytest.mark.parametrize(
    ("set_up", "ended", "exit_code"),
    [
        (no_provider_answers, "SEARCH_FAILED", ExitCode.RETRIEVAL_FAILURE),
        (nothing_matches, "NOTHING_FOUND", ExitCode.NO_RESULTS),
        (breaks(RuntimeError(SENTENCE)), "UNEXPECTED_ERROR", None),
        (breaks(KeyboardInterrupt()), "INTERRUPTED", None),
    ],
    ids=["search failed", "nothing found", "unexpected error", "interrupted"],
)
def test_a_find_that_cuts_nothing_still_leaves_its_line(
    finding: Seams,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    command: Callable[[Path], Result],
    set_up: Callable[[Seams, pytest.MonkeyPatch], None],
    ended: str,
    exit_code: ExitCode | None,
) -> None:
    set_up(finding, monkeypatch)

    result = command(tmp_path / "bundle.docx")

    assert result.exit_code == exit_code if exit_code is not None else result.exit_code != 0
    (line,) = lines_of(tmp_path)
    assert line["ended"] == ended
    articles = line["articles"]
    assert (
        articles == "not recorded" if exit_code is None else (articles["found"], articles["tried"]) == (0, 0)
    )


def test_counts_that_cannot_be_written_are_a_warning_and_change_nothing_else(
    finding: Seams, tmp_path: Path
) -> None:
    finding.articles = MadeUpArticles(refused=())  # pyright: ignore[reportAttributeAccessIssue]
    (tmp_path / "data").mkdir()
    (tmp_path / LINES).write_text("a file where the directory would be")

    result = find_into(tmp_path / "bundle.docx")

    assert result.exit_code == ExitCode.AUTO_CUT_SHORT, result.output
    warning = "Warning: this find's counts were not saved (FileExistsError). Nothing else about it changed."
    assert warning in result.stderr.splitlines()
    assert report_of(tmp_path / "bundle.docx")["stages"]["ended"] == "READ_LIMIT_REACHED"


def test_no_word_of_a_find_is_in_its_line_or_in_what_the_script_prints_of_it(
    finding: Seams, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The report the script reads holds them all, and so do the names of the files it is given."""
    finding.router = ScriptedModelRouter([READING, READING])
    finding.articles = MadeUpArticles(refused=range(3, 15))  # pyright: ignore[reportAttributeAccessIssue]
    out = tmp_path / "autonomous-weapons-lower-the-threshold.docx"
    find_into(out)
    report = out.with_name(f"{out.stem}.report.json")
    broken = tmp_path / "autonomous-weapons.jsonl"
    broken.write_text(json.dumps({"version": 1, "command": SENTENCE}) + "\n" + SENTENCE + "\n")
    unread = tmp_path / "threshold.report.json"
    unread.write_text(json.dumps({"entries": [{"title": SENTENCE}], "stop_reason": SENTENCE}))
    missing = tmp_path / "escalation-risk.jsonl"
    planted = ("weapons", "threshold", "escalation", "made-up-", ".example", "Courier", "Military AI", "http")
    for word in planted[:5]:
        assert word in report.read_text()
    (lines,) = (tmp_path / LINES).glob("*.jsonl")

    capsys.readouterr()
    files = [str(path) for path in (report, lines, broken, unread, missing)]
    statuses = [add_up_finds.main(files), add_up_finds.main(["--json", *files])]
    printed = capsys.readouterr()

    assert statuses == [1, 1]
    assert json.loads(printed.out[printed.out.index("{") :])["command line"]["finds"] == 1, "counted once"
    said = lines.read_text() + printed.out + printed.err
    assert [word for word in (*planted, str(tmp_path)) if word.lower() in said.lower()] == []
    assert printed.err.splitlines()[:4] == [
        "Could not read line 1 of the 3rd file.",
        "Could not read line 2 of the 3rd file.",
        "Could not read the 4th file.",
        "Could not read the 5th file.",
    ]
