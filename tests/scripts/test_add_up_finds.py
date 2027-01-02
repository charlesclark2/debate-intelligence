"""`scripts/add_up_finds.py` over hand-written lines, a saved worker's log and an older report (v1-e43-t02).

The expected figures are worked out by hand. That it prints no word of a find is the commands' own test's to
show (`packages/debate_cli/tests/test_find_counts_its_articles.py`), over a real report.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import add_up_finds  # noqa: E402

from debate_core.application.find_meter import Work  # noqa: E402
from debate_core.application.find_stages import READ_STAGES, ArticleStage  # noqa: E402

OLDER_REPORT: Final = (
    REPO_ROOT / "packages/debate_cli/tests/fixtures/search/auto_cut_report_before_the_card_warnings.json"
)
JOB, ANOTHER = "a1" * 16, "b2" * 16


def line(
    *,
    seconds: float,
    usd: float | None,
    paywall: int = 0,
    not_supporting: tuple[int, int] = (0, 0),
    verified: int = 0,
    not_reached: int = 0,
    **changes: Any,
) -> dict[str, Any]:
    """A find that spent all its seconds opening and all its dollars choosing."""
    read = {stage.value: {"whole": 0, "short": 0} for stage in READ_STAGES}
    read["does_not_support"] = {"whole": not_supporting[0], "short": not_supporting[1]}
    read["card_verified"]["whole"] = verified
    tried = paywall + sum(not_supporting) + verified
    return {
        "version": 1,
        "command": "find",
        "date": "2027-01-04",
        "topic": "a-topic",
        "tool": "1.10.0",
        "ended": "COMPLETE",
        "outcome": None,
        "articles": {
            "found": tried + not_reached,
            "tried": tried,
            "not_reached": not_reached,
            "tried_past_the_20th": 0,
            "opened_in_full": not_supporting[0] + verified,
            "short_pages_read": not_supporting[1],
            "not_opened": {stage.value: 0 for stage in ArticleStage if stage not in READ_STAGES}
            | {"paywall": paywall},
            "no_usable_answer": {},
            "read": read,
            "second_way_of_reading": 0,
        },
        "seconds": {"command": seconds, "parts": dict.fromkeys(Work, 0.0) | {"opening": seconds}},
        "usd": {"command": usd, "parts": dict.fromkeys(Work, 0.0) | {"choosing": usd}},
        "prompts": {"card.select": ["1.1.0"]},
        "models": ["a-model"],
    } | changes


FINDS: Final = [
    line(seconds=60, usd=0.10, paywall=2, not_supporting=(3, 1), verified=3, not_reached=11),
    line(seconds=90, usd=0.20, paywall=1, verified=2, left_out_for_age=4),
    line(seconds=200, usd=None, not_supporting=(4, 0), ended="READ_LIMIT_REACHED", tool="1.10.1"),
    line(seconds=2, usd=0.0, ended="UNEXPECTED_ERROR", articles="not recorded") | {"seconds": "not recorded"},
]


def write(path: Path, text: str) -> str:
    path.write_text(text, encoding="utf-8")
    return str(path)


def a_month(tmp_path: Path) -> str:
    return write(tmp_path / "2027-01.jsonl", "".join(json.dumps(find) + "\n" for find in FINDS))


def a_log(tmp_path: Path) -> str:
    """The worker's log, with one job's line in it twice and one job that could not be counted."""
    runner = "INFO debate_core.application.cut_jobs.runner: cut job"
    web = line(seconds=30, usd=0.05, paywall=1, verified=1, command="web", outcome="DONE")
    messages = [
        "START RequestId: 0000 Version: 7",
        f"{runner} {JOB}: searching",
        f"{runner} {JOB}: stages: {json.dumps(web)}\n",
        f"{runner} {JOB}: stages: {json.dumps(web)}\n",
        f"{runner} {ANOTHER}: stages: not recorded\n",
        f"{runner} {ANOTHER} ended DONE\n",
    ]
    return write(
        tmp_path / "log.json", json.dumps({"events": [{"message": message} for message in messages]})
    )


def rows(printed: str) -> list[str]:
    return [" ".join(row.split()) for row in printed.splitlines()]


def test_many_finds_are_added_up_with_the_command_line_and_the_web_apart(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    month, log = a_month(tmp_path), a_log(tmp_path)

    assert add_up_finds.main([month, log, month]) == 0

    printed = rows(capsys.readouterr().out)
    for row in (
        "Finds 4 2",
        "COMPLETE 2 1",
        "UNEXPECTED_ERROR 1 0",
        "not recorded 0 1",
        "DONE 0 1",
        "Left out for age 4, in 1 of 4 finds not recorded",
        "Tried 16 100%, in 3 of 4 finds 2 100%, in 1 of 2 finds",
        "Not reached 11 69%, in 3 of 4 finds 0 0%, in 1 of 2 finds",
        "Opened in full 12 75%, in 3 of 4 finds 1 50%, in 1 of 2 finds",
        "Short pages read 1 6%, in 3 of 4 finds 0 0%, in 1 of 2 finds",
        "paywall 3 19%, in 3 of 4 finds 1 50%, in 1 of 2 finds",
        "does_not_support 8 (7 + 1) 50%, in 3 of 4 finds 0 (0 + 0) 0%, in 1 of 2 finds",
        "command 90.0, 200.0 (3 finds) 30.0, 30.0 (1 find)",
        "choosing $0.3000, $0.1000 (3 finds; 1 unknown) $0.0500, $0.0500 (1 find)",
        "for each verified card $0.0600 $0.0500",
        "1.10.1 1 0",
        "card.select@1.1.0 4 1",
    ):
        assert row in printed, row


def test_a_line_a_report_repeats_is_counted_once_and_an_older_reports_pages_are_not_split(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report = write(tmp_path / "a.report.json", json.dumps({"entries": [], "stages": FINDS[0]}))

    assert add_up_finds.main([report, a_month(tmp_path), str(OLDER_REPORT)]) == 0

    printed = rows(capsys.readouterr().out)
    assert "Finds 5 0" in printed
    assert "card_verified 6 (5 + 0, 1 unknown) 32%, in 4 of 5 finds not recorded" in printed


def test_an_older_report_is_added_up_and_what_it_lacks_is_not_recorded_and_never_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The fixture is a report from before v1-e09-t57: one page refused by robots.txt, one behind a paywall
    and one cut."""
    assert add_up_finds.main(["--json", str(OLDER_REPORT)]) == 0

    added = json.loads(capsys.readouterr().out)["command line"]
    recorded = {name: total["count"] for name, total in added["counts"].items() if total != "not recorded"}
    assert {name: count for name, count in recorded.items() if count} == {
        "tried": 3,
        "pages_read": 1,
        "robots_rule": 1,
        "paywall": 1,
        "card_verified": 1,
    }
    lacking = {name for name, total in added["counts"].items() if total == "not recorded"}
    assert {
        "left_out_for_age",
        "found",
        "opened_in_full",
        "no_usable_answer",
        "model_failed",
        "card_verified.whole",
    } <= lacking
    assert added["no_usable_answer"] == "not recorded"
    assert set(added["seconds"].values()) == {"not recorded"}
    assert added["usd"]["command"]["total"] == 0.0
    assert added["usd"]["choosing"] == "not recorded"

    assert add_up_finds.main(["--since", "2027-01-05", str(OLDER_REPORT), a_month(tmp_path)]) == 0
    printed = capsys.readouterr()
    assert "Finds 0 0" in rows(printed.out)
    assert printed.err == "Left out 1 older report(s), which have no date.\n"
