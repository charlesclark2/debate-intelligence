"""The first search's wait after a cold start, read from the pilot function's own log (v1-e39-t32).

    uv run scripts/first_search_wait.py EVENTS_JSON

`EVENTS_JSON` is what the operator's one read of the function's log group wrote, over the time of
one measuring round (the evidence search runbook's "The first search after a cold start"):

    aws logs filter-log-events --log-group-name debate-dev-tub-app --start-time ... --output json

The script makes no AWS call and needs no credentials. It reads the events, groups them by log
stream (one stream is one Lambda execution environment), puts each stream's events in time order,
and splits them into requests at Lambda's `REPORT` lines: the app's lines before a `REPORT` belong to
that request. In each environment it finds the first request that loaded the index (the index
holder's `search index <id> loaded in <s> s ...` line), and reports:

* **the case**: (ii) when that request was the environment's first, its `REPORT` carrying `Init
  Duration`, so the student waited for the cold start too; (i) when the environment had served
  another request first, such as sign-in. Every search logs its query, so a loading request without
  one was a page that is not a search, a card's (in round two, a tab left open on a card), and is
  named as that, a first page rather than a first search, and counted apart;
* **the cold start**: `Init Duration`, on this request or an earlier one, or before the window;
* **the load**, its SQLite and compressed object's bytes, and its parts (`v1-e39-t32`'s `load parts` line;
  an image before that task logs none, and one before `v1-e39-t33` also times a hash of the file). Until
  `v1-e39-t44` the parts were one after another and added up to the load; since then the hash and the
  writes run beside the rest;
* **the speed the object arrived at**, which the line ends with since `v1-e39-t44`, against what the PM ruled
  for the function's memory on 2027-01-01 (:data:`RULED_MB_A_SECOND`): under it, the round goes to the PM;
* **the query** (`search answered in <n> ms`) and the rest of the request: its `Duration` less the
  load and the query, which is the suppression list and pointer reads, the render and the adapter;
* **the first search**: the request's `Duration`, with the cold start added in case (ii), against
  ADR-0019 (c) 7's 8 s. The 8 s are the student's whole wait, cold start included (the PM's ruling Q5
  of 2026-12-19 on `v1-e39-t33`), so a case (ii) request under 8 s whose cold start takes it past
  them is over;
* **the load per GB of SQLite**, and the load and that same wait projected to 1,700,000,000 SQLite
  bytes, the weekly stage's warning until `v1-e39-t35`, kept so that rounds compare with earlier ones,
  on the assumption that a load grows in step with its file;
* **the size at which the wait reaches 8 s**, on the same assumption, the rest of the wait unchanged
  (`v1-e39-t35`'s ac3): in bytes of the file the load line names, and as a multiple of it. For an index
  of format 5 that is the search half, the file a first search waits for; the card half's own line,
  `card half loaded in`, is not a load of the index and is not read.

A load into a directory that already held an index file is a new pointer's replacement, not a cold
start, and is named as such and not measured. A load whose `REPORT` is not in the window yet is not
measured either.

It prints figures, an index id and the words above, and never a log line's text, a stream's name or
a request id. The app log holds no card, school, team or query (`debate_api.app_logging`), and this
output holds less than that.

Exit status: 0 when at least one first search was measured; 1 when none was (a warm round, or an
unfinished one); 2 when the file cannot be read as the events of one `filter-log-events` read.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

ADR_FIRST_SEARCH_SECONDS: Final = 8.0
"""ADR-0019 (c) 7: the first search's wait at the top of its band, the cold start included."""

WEEKLY_WARNING_SQLITE_BYTES: Final = 1_700_000_000
"""The weekly stage's warning on the index's SQLite bytes from 2026-10-22 (ADR-0019 (c) 6) until
`v1-e39-t35` moved it: the projection's fixed point still, so that every round's line compares."""

BYTES_PER_GB: Final = 1_000_000_000

RULED_MB_A_SECOND: Final = {4096: 130.0, 5120: 160.0}
"""The least the object may arrive at, in millions of bytes a second, by the function's memory in MB."""

SEARCH: Final = "search"
"""An environment whose first load was a search's: its request logged the query."""

OTHER_PAGE: Final = "other page"
"""An environment whose first load was a page's that is not a search (a card's): no query logged."""

MEASURED: Final = 0
NOTHING_MEASURED: Final = 1
UNREADABLE: Final = 2

_PART: Final = r"[a-z][a-z0-9 ]* \d+ ms"
"""One step of a load and its time. Which steps there are is the function image's: `gunzip` and `file
sha256` before `v1-e39-t33`, `unzstd` or `gunzip` and no hash of the file since."""

_REPORT: Final = re.compile(r"^REPORT RequestId: \S+\s+Duration: (?P<duration>\d+(?:\.\d+)?) ms")
_MEMORY: Final = re.compile(r"\tMemory Size: (?P<memory>\d+) MB")
_INIT: Final = re.compile(r"\tInit Duration: (?P<init>\d+(?:\.\d+)?) ms")
_LOADED: Final = re.compile(
    r"search index (?P<index>[0-9a-f]+) loaded in (?P<seconds>\d+(?:\.\d+)?) s: (?P<sqlite>\d+) bytes "
    r"from a (?P<object>\d+)-byte object; (?P<directory>\d+) bytes in its directory$"
)
_PARTS: Final = re.compile(
    r"search index (?P<index>[0-9a-f]+) load parts: "
    rf"(?P<parts>{_PART}(?:, {_PART})*)(?:; the object arrived at (?P<rate>\d+\.\d) MB/s)?$"
)
_ANSWERED: Final = re.compile(r"search answered in (?P<ms>\d+) ms$")

_NOTHING_MEASURED: Final = (
    "No first search in this window: every environment already held its index. "
    "Wait an hour without using dev, then run the round again."
)


class UnreadableEvents(ValueError):
    """The file is not the events of one `filter-log-events` read."""


@dataclass(frozen=True, slots=True)
class LogEvent:
    stream: str
    timestamp: int
    message: str


@dataclass(frozen=True, slots=True)
class IndexLoad:
    index_id: str
    seconds: float
    sqlite_bytes: int
    object_bytes: int
    directory_bytes: int
    parts: str | None = None
    mb_a_second: float | None = None
    """What the object arrived at, or None on a line from before `v1-e39-t44`."""

    @property
    def replacement(self) -> bool:
        """The directory held another index file too: a new pointer's load, not a cold start's."""
        return self.directory_bytes > self.sqlite_bytes


@dataclass(frozen=True, slots=True)
class Request:
    """The app's lines of one request, closed by its `REPORT`, or `duration_ms` None when not yet."""

    duration_ms: float | None
    init_ms: float | None
    load: IndexLoad | None
    query_ms: int | None
    memory_mb: int | None = None


def read_events(document: Any) -> list[LogEvent]:
    """The events of one `filter-log-events --output json` read, or :class:`UnreadableEvents`."""
    if not isinstance(document, dict) or not isinstance(document.get("events"), list):
        raise UnreadableEvents("no events list")
    events: list[LogEvent] = []
    for raw in document["events"]:
        if not isinstance(raw, dict):
            raise UnreadableEvents("an event that is not an object")
        stream, timestamp, message = raw.get("logStreamName"), raw.get("timestamp"), raw.get("message")
        if not isinstance(stream, str) or not isinstance(timestamp, int) or not isinstance(message, str):
            raise UnreadableEvents("an event without its stream, time or message")
        events.append(LogEvent(stream, timestamp, message.rstrip("\n")))
    return events


def environments(events: Iterable[LogEvent]) -> list[list[Request]]:
    """Each stream's requests, in time order; streams in the order their first event came."""
    ordered = sorted(enumerate(events), key=lambda numbered: (numbered[1].timestamp, numbered[0]))
    streams: dict[str, list[Request]] = {}
    open_lines: dict[str, list[str]] = {}
    for _, event in ordered:
        streams.setdefault(event.stream, [])
        lines = open_lines.setdefault(event.stream, [])
        report = _REPORT.match(event.message)
        if report is None:
            lines.append(event.message)
            continue
        init = _INIT.search(event.message)
        memory = _MEMORY.search(event.message)
        closed = _request(lines, float(report["duration"]), float(init["init"]) if init else None)
        streams[event.stream].append(
            replace(closed, memory_mb=int(memory["memory"])) if memory is not None else closed
        )
        open_lines[event.stream] = []
    for stream, lines in open_lines.items():
        if lines:
            streams[stream].append(_request(lines, None, None))
    return list(streams.values())


def _request(lines: list[str], duration_ms: float | None, init_ms: float | None) -> Request:
    load: IndexLoad | None = None
    query: int | None = None
    for line in lines:
        if (loaded := _LOADED.search(line)) and load is None:
            load = IndexLoad(
                index_id=loaded["index"],
                seconds=float(loaded["seconds"]),
                sqlite_bytes=int(loaded["sqlite"]),
                object_bytes=int(loaded["object"]),
                directory_bytes=int(loaded["directory"]),
            )
        elif (parted := _PARTS.search(line)) and load is not None and parted["index"] == load.index_id:
            rate = parted["rate"]
            load = replace(load, parts=parted["parts"], mb_a_second=float(rate) if rate else None)
        elif (answered := _ANSWERED.search(line)) and query is None:
            query = int(answered["ms"])
    return Request(duration_ms=duration_ms, init_ms=init_ms, load=load, query_ms=query)


def _environment_lines(number: int, requests: list[Request]) -> tuple[list[str], str | None]:
    """What one environment reports, and what it measured: `SEARCH`, `OTHER_PAGE` or `None`."""
    cold = requests[0].init_ms if requests else None
    request = next((one for one in requests if one.load is not None), None)
    if request is None:
        started = (
            f"cold start: Init Duration {cold:.0f} ms" if cold is not None else "no cold start in this window"
        )
        return [f"Environment {number}: no index load in this window; {started}"], None
    load = request.load
    assert load is not None
    if request.duration_ms is None:
        return [
            f"Environment {number}: an index load whose REPORT line is not in the window yet; "
            "read the log again in a minute"
        ], None
    if load.replacement:
        return [
            f"Environment {number}: a new index replacing the loaded one, not a cold start; "
            f"index load {load.seconds:.2f} s"
        ], None

    # Lambda writes `Init Duration` only on an environment's first request. Every search logs its
    # query, so a load without one was a page that is not a search: a card's, the only other that
    # needs the index.
    first_request = request.init_ms is not None
    searched = request.query_ms is not None
    what = "first search" if searched else "first page"
    if searched and first_request:
        heading = "a search as a new environment's first request (case ii)"
    elif searched:
        heading = "the first search after the environment had served another request (case i)"
    elif first_request:
        heading = (
            "the first page to need the index was not a search (a card's), "
            "as a new environment's first request (case ii)"
        )
    else:
        heading = (
            "the first page to need the index was not a search (a card's), "
            "after the environment had served another request (case i)"
        )
    if first_request:
        cold_start = f"Init Duration {request.init_ms:.0f} ms, on this request"
    else:
        cold_start = (
            f"Init Duration {cold:.0f} ms, on an earlier request"
            if cold is not None
            else "before this window"
        )

    parts = load.parts or "not in the log (the function's image is older than v1-e39-t32)"
    rest_ms = request.duration_ms - load.seconds * 1000 - (request.query_ms or 0)
    query = f"{request.query_ms} ms" if searched else "none, this request was not a search"
    waited = request.duration_ms / 1000
    measured = f"{what}: {waited:.2f} s"
    if request.init_ms is not None:
        waited += request.init_ms / 1000
        measured += f"; with the cold start: {waited:.2f} s"
        what += " with the cold start"
    verdict = f"{measured}, against ADR-0019 (c) 7's {ADR_FIRST_SEARCH_SECONDS:.0f} s: {_against(waited, '')}"
    per_gb = load.seconds / (load.sqlite_bytes / BYTES_PER_GB)
    projected_load = per_gb * WEEKLY_WARNING_SQLITE_BYTES / BYTES_PER_GB
    projected_wait = waited - load.seconds + projected_load
    return [
        f"Environment {number}: {heading}",
        f"  cold start: {cold_start}",
        f"  index {load.index_id}: {load.sqlite_bytes} SQLite bytes from a {load.object_bytes}-byte object",
        f"  index load: {load.seconds:.2f} s",
        f"  load parts: {parts}",
        *_arrived(load.mb_a_second, request.memory_mb),
        f"  query: {query}; the rest of the request: {rest_ms:.0f} ms",
        f"  {verdict}",
        f"  load per GB of SQLite: {per_gb:.2f} s; at {WEEKLY_WARNING_SQLITE_BYTES} bytes: "
        f"load {projected_load:.2f} s, {what} {projected_wait:.2f} s, "
        + _against(projected_wait, f" {ADR_FIRST_SEARCH_SECONDS:.0f} s"),
        _reached(waited - load.seconds, load),
    ], SEARCH if searched else OTHER_PAGE


def _arrived(mb_a_second: float | None, memory_mb: int | None) -> list[str]:
    """The object's speed and whether it is under the ruled one, or nothing for an older line."""
    if mb_a_second is None:
        return []
    line, ruled = f"  the object arrived at {mb_a_second:.1f} MB/s", RULED_MB_A_SECOND.get(memory_mb or 0)
    memory = f"{memory_mb} MB of memory" if memory_mb is not None else "this memory"
    if ruled is None:
        return [f"{line}; none is ruled for {memory}"]
    if mb_a_second < ruled:
        return [f"{line}, UNDER the {ruled:.0f} MB/s ruled for {memory}: take it to the PM"]
    return [f"{line}, not under the {ruled:.0f} MB/s ruled for {memory}"]


def _reached(rest: float, load: IndexLoad) -> str:
    """Where the wait reaches 8 s: the rest of the wait stays, and the load grows with its file."""
    line = f"{ADR_FIRST_SEARCH_SECONDS:.0f} s"
    if rest >= ADR_FIRST_SEARCH_SECONDS:
        return f"  {line} reached without the load: the rest of the wait is {rest:.2f} s"
    times = (ADR_FIRST_SEARCH_SECONDS - rest) / load.seconds
    size = times * load.sqlite_bytes / BYTES_PER_GB
    return f"  {line} reached at about {size:.2f} GB of this SQLite file, {times:.2f} times its size"


def _against(seconds: float, named: str) -> str:
    if seconds <= ADR_FIRST_SEARCH_SECONDS:
        return "within" + named
    return f"over{named} by {seconds - ADR_FIRST_SEARCH_SECONDS:.2f} s"


def report_lines(events: list[LogEvent]) -> tuple[list[str], int]:
    """The report on one round's events, and the exit status it ends with."""
    found = environments(events)
    lines: list[str] = []
    kinds: list[str] = []
    for number, requests in enumerate(found, start=1):
        written, kind = _environment_lines(number, requests)
        lines += written
        if kind is not None:
            kinds.append(kind)
    if not kinds:
        return [*lines, _NOTHING_MEASURED], NOTHING_MEASURED
    noun = "environment" if len(found) == 1 else "environments"
    summary = f"First searches measured: {kinds.count(SEARCH)}"
    if OTHER_PAGE in kinds:
        others = kinds.count(OTHER_PAGE)
        pages = "first page that was" if others == 1 else "first pages that were"
        summary += f", and {others} {pages} not a search"
    return [*lines, f"{summary}, on {len(found)} {noun} in the window."], MEASURED


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("events", type=Path, help="the JSON one `aws logs filter-log-events` read wrote")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    try:
        events = read_events(json.loads(args.events.read_text(encoding="utf-8")))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, UnreadableEvents) as problem:
        print(
            f"first_search_wait: {args.events} cannot be read as log events: {type(problem).__name__}",
            file=sys.stderr,
        )
        return UNREADABLE
    lines, status = report_lines(events)
    print("\n".join(lines))
    return status


if __name__ == "__main__":
    sys.exit(main())
