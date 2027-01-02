"""`scripts/first_search_wait.py`: the first search's wait, read from hand-written log events (v1-e39-t32).

Every event below is written by hand in the shape `aws logs filter-log-events --output json` gives
the function's log group: Lambda's own `START` and `REPORT` lines, and the app's lines as
`debate_api.app_logging` writes them. The expected figures are worked out by hand from those events
(ADR-0019 (c) 7's 8 s, which include the cold start in case (ii), and the weekly warning's
1,700,000,000 SQLite bytes), never by running the script. Request ids, index ids and stream names are
invented.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import first_search_wait  # noqa: E402

HOLDER: Final = "INFO debate_core.application.search_index_holder: "
STREAM_A: Final = "2026/12/17/[$LATEST]aaaa1111aaaa1111aaaa1111aaaa1111"
STREAM_B: Final = "2026/12/17/[$LATEST]bbbb2222bbbb2222bbbb2222bbbb2222"
STREAM_C: Final = "2026/12/17/[$LATEST]cccc3333cccc3333cccc3333cccc3333"
INDEX: Final = "0123456789abcdef"
SQLITE: Final = 1_043_304_448
GZIP: Final = 387_288_605
PARTS_A: Final = (
    "manifest 40 ms, reading the object 2480 ms, gunzip 3100 ms, object sha256 300 ms, "
    "file sha256 800 ms, file writes 200 ms, open 40 ms"
)
PARTS_B: Final = (
    "manifest 50 ms, reading the object 2600 ms, gunzip 3400 ms, object sha256 320 ms, "
    "file sha256 850 ms, file writes 230 ms, open 50 ms"
)
PARTS_ZSTD: Final = (
    "manifest 60 ms, reading the object 700 ms, unzstd 2900 ms, object sha256 360 ms, "
    "file writes 1240 ms, open 10 ms"
)
"""The line as `v1-e39-t33`'s holder writes it: no hash of the file, and the object's own decoder named."""
PARTS_FIVE: Final = (
    "manifest 50 ms, reading the object 900 ms, unzstd 800 ms, object sha256 250 ms, "
    "file writes 460 ms, open 20 ms"
)
"""Format 5's search half, as `v1-e39-t35`'s holder writes its parts: the same words as format 4's."""


PARTS_ARRIVED: Final = PARTS_FIVE + "; the object arrived at {rate} MB/s"
"""The line as `v1-e39-t44`'s holder writes it. Prod logs the one above until its promotion."""


def event(stream: str, timestamp: int, message: str) -> dict[str, Any]:
    return {
        "logStreamName": stream,
        "timestamp": timestamp,
        "message": message + "\n",
        "ingestionTime": timestamp + 300,
        "eventId": f"{timestamp:020d}",
    }


def start(stream: str, timestamp: int, request: str) -> dict[str, Any]:
    return event(stream, timestamp, f"START RequestId: {request} Version: $LATEST")


def report(
    stream: str, timestamp: int, request: str, duration: str, init: str | None = None, memory: int = 2048
) -> dict[str, Any]:
    message = (
        f"REPORT RequestId: {request}\tDuration: {duration} ms\tBilled Duration: 1 ms\t"
        f"Memory Size: {memory} MB\tMax Memory Used: 412 MB\t"
    )
    if init is not None:
        message += f"Init Duration: {init} ms\t"
    return event(stream, timestamp, message)


def loaded(stream: str, timestamp: int, seconds: str, directory: int = SQLITE) -> dict[str, Any]:
    return event(
        stream,
        timestamp,
        f"{HOLDER}search index {INDEX} loaded in {seconds} s: {SQLITE} bytes from a {GZIP}-byte object; "
        f"{directory} bytes in its directory",
    )


def parts(stream: str, timestamp: int, words: str) -> dict[str, Any]:
    return event(stream, timestamp, f"{HOLDER}search index {INDEX} load parts: {words}")


def answered(stream: str, timestamp: int, ms: int) -> dict[str, Any]:
    return event(stream, timestamp, f"{HOLDER}search answered in {ms} ms")


def two_tabs() -> list[dict[str, Any]]:
    """The round: stream A served sign-in cold, then tab 1's search; stream B started for tab 2's.

    The two streams' events interleave in time, as two tabs' requests do.
    """
    return [
        start(STREAM_A, 1_000, "a-sign-in"),
        report(STREAM_A, 1_210, "a-sign-in", "210.50", init="4115.40"),
        start(STREAM_A, 60_000, "a-search"),
        start(STREAM_B, 62_000, "b-search"),
        loaded(STREAM_A, 66_960, "6.96"),
        parts(STREAM_A, 66_961, PARTS_A),
        answered(STREAM_A, 67_003, 42),
        loaded(STREAM_B, 69_500, "7.50"),
        report(STREAM_A, 67_120, "a-search", "7120.00"),
        parts(STREAM_B, 69_501, PARTS_B),
        answered(STREAM_B, 69_531, 30),
        report(STREAM_B, 69_700, "b-search", "7700.00", init="1848.12"),
    ]


TWO_TABS_REPORT: Final = [
    "Environment 1: the first search after the environment had served another request (case i)",
    "  cold start: Init Duration 4115 ms, on an earlier request",
    f"  index {INDEX}: {SQLITE} SQLite bytes from a {GZIP}-byte object",
    "  index load: 6.96 s",
    f"  load parts: {PARTS_A}",
    "  query: 42 ms; the rest of the request: 118 ms",
    "  first search: 7.12 s, against ADR-0019 (c) 7's 8 s: within",
    "  load per GB of SQLite: 6.67 s; at 1700000000 bytes: load 11.34 s, first search 11.50 s, "
    "over 8 s by 3.50 s",
    "  8 s reached at about 1.18 GB of this SQLite file, 1.13 times its size",
    "Environment 2: a search as a new environment's first request (case ii)",
    "  cold start: Init Duration 1848 ms, on this request",
    f"  index {INDEX}: {SQLITE} SQLite bytes from a {GZIP}-byte object",
    "  index load: 7.50 s",
    f"  load parts: {PARTS_B}",
    "  query: 30 ms; the rest of the request: 170 ms",
    "  first search: 7.70 s; with the cold start: 9.55 s, against ADR-0019 (c) 7's 8 s: over by 1.55 s",
    "  load per GB of SQLite: 7.19 s; at 1700000000 bytes: load 12.22 s, "
    "first search with the cold start 14.27 s, over 8 s by 6.27 s",
    "  8 s reached at about 0.83 GB of this SQLite file, 0.79 times its size",
    "First searches measured: 2, on 2 environments in the window.",
]


def run(
    tmp_path: Path, events: list[dict[str, Any]], capsys: pytest.CaptureFixture[str]
) -> tuple[int, list[str]]:
    path = tmp_path / "events.json"
    path.write_text(json.dumps({"events": events, "searchedLogStreams": []}), encoding="utf-8")
    code = first_search_wait.main([str(path)])
    return code, capsys.readouterr().out.splitlines()


def test_first_search_in_both_cases_each_from_its_own_streams_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, lines = run(tmp_path, two_tabs(), capsys)

    assert lines == TWO_TABS_REPORT
    assert code == first_search_wait.MEASURED == 0


def test_first_search_of_a_zstd_index_names_its_parts_and_is_judged_with_the_cold_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The round `v1-e39-t33` asks dev for: 5.27 s of load, 5.32 s of request and a 2.28 s cold start."""
    events = [
        start(STREAM_A, 1_000, "a-search"),
        loaded(STREAM_A, 6_280, "5.27"),
        parts(STREAM_A, 6_281, PARTS_ZSTD),
        answered(STREAM_A, 6_300, 20),
        report(STREAM_A, 6_400, "a-search", "5320.00", init="2280.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines == [
        "Environment 1: a search as a new environment's first request (case ii)",
        "  cold start: Init Duration 2280 ms, on this request",
        f"  index {INDEX}: {SQLITE} SQLite bytes from a {GZIP}-byte object",
        "  index load: 5.27 s",
        f"  load parts: {PARTS_ZSTD}",
        "  query: 20 ms; the rest of the request: 30 ms",
        "  first search: 5.32 s; with the cold start: 7.60 s, against ADR-0019 (c) 7's 8 s: within",
        "  load per GB of SQLite: 5.05 s; at 1700000000 bytes: load 8.59 s, "
        "first search with the cold start 10.92 s, over 8 s by 2.92 s",
        "  8 s reached at about 1.12 GB of this SQLite file, 1.08 times its size",
        "First searches measured: 1, on 1 environment in the window.",
    ]
    assert code == 0


def test_first_search_of_a_format_five_index_counts_the_search_half_and_not_the_card_half(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Format 5 (`v1-e39-t35`): the first search loads the search half alone, and its size is the one the
    wait grows with. A card page later loads the card half, whose line is not a load of the index.
    The rest of the wait is 3.02 + 2.10 - 2.48 = 2.64 s, so 8 s is reached at (8 - 2.64) / 2.48 = 2.16
    times 540,000,000 bytes."""
    events = [
        start(STREAM_A, 1_000, "a-search"),
        event(
            STREAM_A,
            3_480,
            f"{HOLDER}search index {INDEX} loaded in 2.48 s: 540000000 bytes from a 370000000-byte object; "
            "540000000 bytes in its directory",
        ),
        parts(STREAM_A, 3_481, PARTS_FIVE),
        answered(STREAM_A, 3_500, 25),
        report(STREAM_A, 4_020, "a-search", "3020.00", init="2100.00"),
        start(STREAM_A, 9_000, "a-card"),
        event(
            STREAM_A,
            9_600,
            f"{HOLDER}search index {INDEX} card half loaded in 0.58 s: 110000000 bytes from a "
            "57000000-byte object; 650000000 bytes in its directory",
        ),
        report(STREAM_A, 9_700, "a-card", "700.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines == [
        "Environment 1: a search as a new environment's first request (case ii)",
        "  cold start: Init Duration 2100 ms, on this request",
        f"  index {INDEX}: 540000000 SQLite bytes from a 370000000-byte object",
        "  index load: 2.48 s",
        f"  load parts: {PARTS_FIVE}",
        "  query: 25 ms; the rest of the request: 515 ms",
        "  first search: 3.02 s; with the cold start: 5.12 s, against ADR-0019 (c) 7's 8 s: within",
        "  load per GB of SQLite: 4.59 s; at 1700000000 bytes: load 7.81 s, "
        "first search with the cold start 10.45 s, over 8 s by 2.45 s",
        "  8 s reached at about 1.17 GB of this SQLite file, 2.16 times its size",
        "First searches measured: 1, on 1 environment in the window.",
    ]
    assert code == 0


@pytest.mark.parametrize(
    ("memory", "rate", "said"),
    [
        (4096, "152.3", "152.3 MB/s, not under the 130 MB/s ruled for 4096 MB of memory"),
        (4096, "130.0", "130.0 MB/s, not under the 130 MB/s ruled for 4096 MB of memory"),
        (4096, "129.9", "129.9 MB/s, UNDER the 130 MB/s ruled for 4096 MB of memory: take it to the PM"),
        (5120, "159.9", "159.9 MB/s, UNDER the 160 MB/s ruled for 5120 MB of memory: take it to the PM"),
        (2048, "86.0", "86.0 MB/s; none is ruled for 2048 MB of memory"),
    ],
)
def test_first_search_gives_the_speed_the_object_arrived_at_against_the_ruled_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], memory: int, rate: str, said: str
) -> None:
    """`v1-e39-t44`, the PM's ruling of 2027-01-01. The parts are read as they are from an older line."""
    events = [
        start(STREAM_A, 1_000, "a-search"),
        loaded(STREAM_A, 3_480, "2.48"),
        parts(STREAM_A, 3_481, PARTS_ARRIVED.format(rate=rate)),
        answered(STREAM_A, 3_500, 25),
        report(STREAM_A, 4_020, "a-search", "3020.00", init="2100.00", memory=memory),
    ]

    code, lines = run(tmp_path, events, capsys)

    place = lines.index(f"  load parts: {PARTS_FIVE}")
    assert lines[place + 1] == f"  the object arrived at {said}"
    assert code == 0


def test_first_search_whose_wait_without_the_load_is_past_eight_seconds_says_so(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A cold start of 7.9 s leaves 8 s past before any load: no size reaches it, so none is named."""
    events = [
        start(STREAM_A, 1_000, "a-search"),
        loaded(STREAM_A, 2_000, "1.00"),
        parts(STREAM_A, 2_001, PARTS_ZSTD),
        answered(STREAM_A, 2_020, 20),
        report(STREAM_A, 2_200, "a-search", "1200.00", init="7900.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines[-2] == "  8 s reached without the load: the rest of the wait is 8.10 s"
    assert code == 0


def test_first_search_reads_events_in_time_order_whatever_order_the_file_holds(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, lines = run(tmp_path, list(reversed(two_tabs())), capsys)

    assert (code, lines) == (0, TWO_TABS_REPORT)


def test_first_search_card_page_over_eight_seconds_without_parts_is_not_called_a_search(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Round one, on an image older than the parts line: a card page was the first to need the index,
    and the environment started before the window, so its cold start is not in it."""
    events = [
        start(STREAM_C, 5_000, "c-card"),
        loaded(STREAM_C, 14_400, "9.40"),
        report(STREAM_C, 14_610, "c-card", "9610.00"),
        start(STREAM_C, 20_000, "c-search"),
        answered(STREAM_C, 20_020, 20),
        report(STREAM_C, 20_100, "c-search", "100.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines == [
        "Environment 1: the first page to need the index was not a search (a card's), "
        "after the environment had served another request (case i)",
        "  cold start: before this window",
        f"  index {INDEX}: {SQLITE} SQLite bytes from a {GZIP}-byte object",
        "  index load: 9.40 s",
        "  load parts: not in the log (the function's image is older than v1-e39-t32)",
        "  query: none, this request was not a search; the rest of the request: 210 ms",
        "  first page: 9.61 s, against ADR-0019 (c) 7's 8 s: over by 1.61 s",
        "  load per GB of SQLite: 9.01 s; at 1700000000 bytes: load 15.32 s, first page 15.53 s, "
        "over 8 s by 7.53 s",
        "  8 s reached at about 0.86 GB of this SQLite file, 0.83 times its size",
        "First searches measured: 0, and 1 first page that was not a search, on 1 environment in the window.",
    ]
    assert code == 0


def test_first_search_card_page_as_a_new_environments_first_request_is_case_two_not_a_search(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Round two's environment 1, had the cached card's tab been the environment's first request: the
    card page waits for the cold start and the load, and is still not a search. Beside it, a search."""
    events = [
        start(STREAM_C, 5_000, "c-card"),
        loaded(STREAM_C, 12_000, "7.00"),
        parts(STREAM_C, 12_001, PARTS_A),
        report(STREAM_C, 12_300, "c-card", "7300.00", init="2000.00"),
        *two_tabs()[2:],
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines[:9] == [
        "Environment 1: the first page to need the index was not a search (a card's), "
        "as a new environment's first request (case ii)",
        "  cold start: Init Duration 2000 ms, on this request",
        f"  index {INDEX}: {SQLITE} SQLite bytes from a {GZIP}-byte object",
        "  index load: 7.00 s",
        f"  load parts: {PARTS_A}",
        "  query: none, this request was not a search; the rest of the request: 300 ms",
        "  first page: 7.30 s; with the cold start: 9.30 s, against ADR-0019 (c) 7's 8 s: over by 1.30 s",
        "  load per GB of SQLite: 6.71 s; at 1700000000 bytes: load 11.41 s, "
        "first page with the cold start 13.71 s, over 8 s by 5.71 s",
        "  8 s reached at about 0.85 GB of this SQLite file, 0.81 times its size",
    ]
    assert lines[-1] == (
        "First searches measured: 2, and 1 first page that was not a search, on 3 environments in the window."
    )
    assert code == 0


def test_first_search_in_a_warm_round_is_not_measured_and_exits_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    events = [
        start(STREAM_A, 1_000, "a-1"),
        report(STREAM_A, 1_100, "a-1", "95.00", init="1900.00"),
        start(STREAM_B, 2_000, "b-1"),
        answered(STREAM_B, 2_020, 18),
        report(STREAM_B, 2_090, "b-1", "90.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines == [
        "Environment 1: no index load in this window; cold start: Init Duration 1900 ms",
        "Environment 2: no index load in this window; no cold start in this window",
        "No first search in this window: every environment already held its index. "
        "Wait an hour without using dev, then run the round again.",
    ]
    assert code == first_search_wait.NOTHING_MEASURED == 1


def test_first_search_whose_report_is_not_in_the_window_yet_is_not_measured(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    events = [
        start(STREAM_A, 1_000, "a-1"),
        loaded(STREAM_A, 8_000, "6.96"),
        parts(STREAM_A, 8_001, PARTS_A),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines == [
        "Environment 1: an index load whose REPORT line is not in the window yet; "
        "read the log again in a minute",
        "No first search in this window: every environment already held its index. "
        "Wait an hour without using dev, then run the round again.",
    ]
    assert code == 1


def test_first_search_after_a_replacement_is_not_a_cold_start(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A new pointer's load: the directory holds both files, so it is not an environment's first load."""
    events = [
        start(STREAM_A, 1_000, "a-1"),
        loaded(STREAM_A, 8_000, "6.96", directory=2 * SQLITE),
        report(STREAM_A, 8_200, "a-1", "7200.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines == [
        "Environment 1: a new index replacing the loaded one, not a cold start; index load 6.96 s",
        "No first search in this window: every environment already held its index. "
        "Wait an hour without using dev, then run the round again.",
    ]
    assert code == 1


def test_first_search_never_prints_a_message_a_stream_or_a_request_id(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    planted = event(STREAM_A, 66_990, "WARNING debate_core.somewhere: zephyr Maple Grove QX")

    code, lines = run(tmp_path, [*two_tabs(), planted], capsys)

    printed = "\n".join(lines)
    assert code == 0
    for word in ("zephyr", "Maple Grove", "QX", "aaaa1111", "bbbb2222", "a-search", "b-search", "WARNING"):
        assert word not in printed, word


@pytest.mark.parametrize(
    "content",
    ["", "not json", json.dumps({"events": [{"timestamp": 1, "message": "x"}]}), json.dumps([1, 2])],
    ids=["empty", "not-json", "an-event-without-a-stream", "not-events"],
)
def test_first_search_from_an_unreadable_file_exits_two_and_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str
) -> None:
    path = tmp_path / "events.json"
    path.write_text(content, encoding="utf-8")

    code = first_search_wait.main([str(path)])

    captured = capsys.readouterr()
    assert code == first_search_wait.UNREADABLE == 2
    assert captured.out == ""
    assert "first_search_wait: " in captured.err


def test_first_search_from_a_file_that_is_not_there_exits_two(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert first_search_wait.main([str(tmp_path / "missing.json")]) == 2
    assert capsys.readouterr().out == ""


def test_first_search_none_when_two_card_pages_loaded_the_index_counts_them_apart(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    events = [
        start(STREAM_A, 1_000, "a-card"),
        loaded(STREAM_A, 8_000, "6.96"),
        report(STREAM_A, 8_200, "a-card", "7200.00", init="2000.00"),
        start(STREAM_B, 2_000, "b-card"),
        loaded(STREAM_B, 9_500, "7.50"),
        report(STREAM_B, 9_700, "b-card", "7700.00"),
    ]

    code, lines = run(tmp_path, events, capsys)

    assert lines[-1] == (
        "First searches measured: 0, and 2 first pages that were not a search, "
        "on 2 environments in the window."
    )
    assert code == 0
