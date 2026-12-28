"""`scripts/web_cut_dev_journey.py record`: one journey's counts, from hand-written log events (v1-e42-t05).

The events are in the shape `aws logs filter-log-events --output json` gives: the audit log's records as
`AuditRecord.to_json` writes them, and the cut worker's lines as its log handler formats them, with Lambda's
own among them. The expected figures are worked out by hand. Every id is invented.

The journey itself runs in a browser: `packages/debate_api/tests/browser/test_web_cut_dev_journey.py`.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Final, NoReturn

import pytest
from playwright.sync_api import TimeoutError as BrowserTimeout

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import web_cut_dev_journey as journey  # noqa: E402

FIRST, SECOND, THIRD, COACHS = "a1" * 16, "b2" * 16, "c3" * 16, "d4" * 16
STUDENT, COACH, ANOTHER = "sub-made-up-student", "sub-made-up-coach", "sub-made-up-other"
RUNNER: Final = "INFO debate_core.application.cut_jobs.runner: "


def events(*messages: str) -> dict[str, Any]:
    return {
        "events": [
            {"logStreamName": "a-stream", "timestamp": 1_800_000_000_000 + place, "message": f"{message}\n"}
            for place, message in enumerate(messages)
        ]
    }


def audit(action: str, time: str, job: str, *, by: str = STUDENT, role: str = "student", **more: Any) -> str:
    """One audit line, as the tub and the worker write it."""
    fields = {
        "format_version": 1,
        "time": f"2027-01-05T{time}Z",
        "action": action,
        "actor_role": role,
        "actor_subject": by,
        "cut_job": job,
        "cut_input": "sentence",
    }
    return json.dumps(fields | more, sort_keys=True, separators=(",", ":"))


def stages(job: str, *names: str) -> list[str]:
    return [f"{RUNNER}cut job {job}: {name}" for name in names]


AUDIT: Final = events(
    json.dumps({"format_version": 1, "time": "2027-01-05T15:59:00Z", "action": "searched", "count": 3}),
    audit("cut-requested", "16:00:00", FIRST),
    audit("cut-finished", "16:02:05", FIRST, cut_outcome="DONE", cut_cost_microusd=93_200),
    audit("cut-copied", "16:03:00", FIRST, cut_outcome="DONE", cut_cost_microusd=93_200),
    audit("cut-requested", "16:05:00", SECOND, cut_input="link"),
    audit(
        "cut-finished",
        "16:05:09",
        SECOND,
        cut_input="link",
        cut_outcome="ARTICLE_NOT_READABLE",
        cut_cost_microusd=0,
    ),
    audit("cut-requested", "16:06:00", COACHS, by=COACH, role="coach"),
    audit(
        "cut-finished", "16:07:00", COACHS, by=COACH, role="coach", cut_outcome="DONE", cut_cost_microusd=9
    ),
    audit("cut-requested", "16:10:00", THIRD),
    audit("cut-finished", "16:24:00", THIRD, cut_outcome="TOOK_TOO_LONG", cut_cost_unknown=True),
)
WORKER: Final = events(
    "START RequestId: 0000 Version: 7",
    f"{RUNNER}cut job {FIRST} started",
    *stages(FIRST, "reading-sentence", "searching"),
    # Four articles: two gave no text, the third was cut and its card failed, the fourth became the card.
    *stages(FIRST, "reading-article", "reading-article", "reading-article", "cutting", "checking"),
    *stages(FIRST, "cutting", "checking", "reading-article", "cutting", "checking"),
    f"{RUNNER}cut job {FIRST} ended DONE",
    "WARNING debate_core.application.cut_jobs.limits: a call to Anthropic failed: HTTP 529, overloaded_error",
    "REPORT RequestId: 0000\tDuration: 120000.00 ms",
    *stages(SECOND, "reading-article"),
    *stages(COACHS, "reading-article", "cutting", "checking"),
    *stages(THIRD, "reading-article", "reading-article", "cutting"),
)
TABLE: Final = [
    "| Cut | Asked with | Outcome | Cost | Seconds | Articles tried | Of those, no text to cut "
    "| Refused to the worker's address |",
    "|---:|---|---|---:|---:|---:|---:|---|",
    "| 1 | sentence | `DONE` | $0.0932 | 125 | 4 | 2 | can't be read today |",
    "| 2 | link | `ARTICLE_NOT_READABLE` | $0.0000 | 9 | 1 | 1 | can't be read today |",
    "| 3 | sentence | `TOOK_TOO_LONG` | unknown, counted as $0.75 | 840 | 2 | 1 | can't be read today |",
    "",
    "card.select: 1.3.0, and 1.4.0 for a cut with a card type.",
    "Cuts: 3. Cost of the 2 that say it: $0.0932, $0.0466 each, beside ADR-0021's $0.10. Of unknown cost: 1.",
    "Articles tried: 7. With no text to cut: 4, which is the most that can have been refused to the worker's "
    "address.",
    "Left out: 1 of a coach's.",
]


def record(tmp_path: Path, audit_log: Any, worker_log: Any, *more: str) -> tuple[int, list[str]]:
    paths = tmp_path / "audit.json", tmp_path / "worker.json"
    for path, document in zip(paths, (audit_log, worker_log), strict=True):
        path.write_text(json.dumps(document), encoding="utf-8")
    said: list[str] = []
    status = journey.main(["record", *map(str, paths), "--card-select", "1.3.0", *more], say=said.append)
    return status, said


def test_the_record_gives_each_cuts_counts_and_no_id(tmp_path: Path) -> None:
    status, said = record(tmp_path, AUDIT, WORKER, "--card-select-typed", "1.4.0")

    assert said == TABLE
    assert status == 0


def test_events_out_of_order_are_read_in_time_order(tmp_path: Path) -> None:
    """CloudWatch gives one stream after another, and a run's jobs may be in several."""
    backwards = [{"events": log["events"][::-1]} for log in (AUDIT, WORKER)]

    assert record(tmp_path, *backwards, "--card-select-typed", "1.4.0") == (0, TABLE)


def test_a_cut_with_no_finished_record_is_said_and_the_record_is_not_complete(tmp_path: Path) -> None:
    status, said = record(
        tmp_path, events(audit("cut-requested", "16:00:00", FIRST)), events(), "--card-select-typed="
    )

    row = "| 1 | sentence | `no finished record` | unknown, counted as $0.75 | unknown | 0 | 0 "
    assert said[2] == row + "| can't be read today |"
    assert said[4] == "card.select: 1.3.0, and none for a cut with a card type."
    assert said[-1].startswith("STOP: a cut has no finished record yet.")
    assert status == 1


@pytest.mark.parametrize(
    ("audit_log", "more", "status", "said"),
    [
        (
            events(
                audit("cut-requested", "16:00:00", FIRST),
                audit("cut-requested", "16:01:00", SECOND, by=ANOTHER),
            ),
            [],
            2,
            "STOP: cuts of more than one student: the times given are not one journey's alone",
        ),
        (events(), [], 1, "STOP: no student asked for a cut in these logs"),
        ({"Events": []}, [], 2, "STOP: no events list"),
        (events("not a record: a made-up sentence"), [], 2, "STOP: an audit line that is not a record"),
        (
            events(
                audit("cut-requested", "16:00:00", FIRST),
                audit(
                    "cut-finished", "16:01:00", FIRST, cut_outcome="a made-up sentence", cut_cost_microusd=1
                ),
            ),
            [],
            2,
            "STOP: an outcome that is not a code",
        ),
        (
            AUDIT,
            ["--card-select-typed", "newest"],
            2,
            "STOP: a card.select version is three numbers with dots between them",
        ),
    ],
    ids=["two students", "no cut", "not events", "not a record", "not a code", "not a version"],
)
def test_logs_that_are_not_one_journeys_give_no_table(
    tmp_path: Path, audit_log: Any, more: list[str], status: int, said: str
) -> None:
    assert record(tmp_path, audit_log, WORKER, *more) == (status, [said])


def test_the_first_line_of_a_journey_says_the_most_it_can_cost_by_devs_limits() -> None:
    """The figures the runbook and the coach were given. One that moves with the code is changed there too."""
    assert journey.what_it_can_cost() == (
        "These are real cuts. Together they can cost at most $1.50: a cut starts only while its whole $0.75 "
        "still fits in the account's $1.50 a day. 3 cuts cost about $0.21 to $0.30."
    )
    assert journey.MOST_CUTS == 5


def test_an_error_of_the_browsers_is_named_and_its_text_is_not_said(monkeypatch: pytest.MonkeyPatch) -> None:
    def stops() -> NoReturn:
        raise BrowserTimeout("waiting for a made-up sentence at /cut/0123")

    @contextmanager
    def windows() -> Iterator[Any]:
        yield stops, Path()

    monkeypatch.setattr(journey, "windows", windows)
    said: list[str] = []

    assert journey.main(["journey"], say=said.append) == 1
    assert said[1:] == ["FAIL the browser: it stopped with TimeoutError, after the last line above"]
