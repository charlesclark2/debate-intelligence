"""Add up many finds: where their articles ended, how long they took and what they cost (v1-e43-t02).

``add_up_finds.py [--since DATE] [--json] FILE...``

Each FILE is one of these, told apart by what is in it:

* a month's lines of counts, `<data dir>/find-stages/YYYY-MM.jsonl`, as `find` and `search --auto-cut` write
  them;
* the web's cut worker's log, as `aws logs filter-log-events --output json` saved it
  (`docs/runbooks/cut-worker.md` has the block);
* one find's `<bundle>.report.json`. One that has a line in another file given is counted once. One from
  before v1-e43-t02 has fewer figures, and what it lacks is "not recorded", never 0.

Command line and web are two columns. Each count has its share of the articles tried, and how many finds it
rests on when that is not all of them. "Opened in full" is the whole articles alone, and a page too short to
be one is counted beside it. "Left out for age" is the older articles a `find --since` left out, which are
in no other count. `--since` leaves out finds that ended before DATE (UTC), and older reports, which
have no date. `--json` prints the same figures as data.

**Nothing printed is a find's own words.** A report holds its sentence, links and titles, and a file is often
named after the sentence, so a file or a line that can't be read is named by its place alone ("the 3rd
file").

Exit status: 0 when every file was read; 1 when one was not, after the others are added up; 2 for a wrong
command line.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Final, cast

from debate_core.application.find_meter import Work
from debate_core.application.find_stages import NOT_RECORDED, READ_STAGES, ArticleStage, FindLine
from debate_core.application.finds_added_up import (
    LEFT_OUT_FOR_AGE,
    PAGES_READ,
    AddedUp,
    Amounts,
    Find,
    Total,
    add_up,
    find_of_line,
    find_of_report,
)

__all__ = ["main"]

_JOBS_LINE: Final = re.compile(r"cut job (?P<job>[0-9a-f]{32}): stages: (?P<line>.+)")
SIDES: Final = ("command line", "web")
_WIDTH: Final = 42


@dataclass
class _Read:
    """What the files gave so far."""

    since: date | None
    lines: list[FindLine] = field(default_factory=list[FindLine])
    from_reports: list[FindLine] = field(default_factory=list[FindLine])
    older: list[Find] = field(default_factory=list[Find])
    jobs: set[str] = field(default_factory=set[str])
    web_not_recorded: int = 0
    undated: int = 0
    problems: list[str] = field(default_factory=list[str])

    def finds(self) -> list[Find]:
        lines = [*self.lines]
        for line in self.from_reports:
            if line not in lines:
                lines.append(line)
        kept = [line for line in lines if self.since is None or line.date >= self.since]
        return [*map(find_of_line, kept), *self.older, *[Find(web=True)] * self.web_not_recorded]


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="add_up_finds.py", description="Add up what many finds counted.")
    parser.add_argument("files", nargs="+", type=Path, metavar="FILE")
    parser.add_argument("--since", type=date.fromisoformat, metavar="DATE", help="leave out earlier finds")
    parser.add_argument("--json", action="store_true", help="print the figures as data")
    options = parser.parse_args(arguments)

    read = _Read(options.since)
    given: set[Path] = set()
    for place, path in enumerate(options.files, start=1):
        if path.resolve() not in given:
            given.add(path.resolve())
            _read_file(read, path, f"the {_ordinal(place)} file")
    finds = read.finds()
    sides = {
        side: add_up([find for find in finds if find.web is (side == "web")], [work.value for work in Work])
        for side in SIDES
    }
    if options.json:
        print(json.dumps({side: added.model_dump(mode="json") for side, added in sides.items()}, indent=2))
    else:
        print("\n".join(_page(sides)))
    if read.undated:
        print(f"Left out {read.undated} older report(s), which have no date.", file=sys.stderr)
    for problem in read.problems:
        print(f"Could not read {problem}.", file=sys.stderr)
    return 1 if read.problems else 0


# ------------------------------------------------------------------------------------------------
# Reading
# ------------------------------------------------------------------------------------------------


def _read_file(read: _Read, path: Path, name: str) -> None:
    """Take in one file. No error's own text is kept, because it can hold what the file says."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        read.problems.append(name)
        return
    try:
        document = json.loads(text)
    except ValueError:
        document = None
    if isinstance(document, dict) and "version" not in document:
        try:
            _read_document(read, cast("dict[str, Any]", document), name)
        except (ValueError, TypeError, KeyError, AttributeError):
            read.problems.append(name)
        return
    lines = [(number, line) for number, line in enumerate(text.splitlines(), start=1) if line.strip()]
    if not lines:
        read.problems.append(name)
    for number, line in lines:
        try:
            read.lines.append(FindLine.model_validate_json(line))
        except ValueError:
            read.problems.append(f"line {number} of {name}")


def _read_document(read: _Read, document: dict[str, Any], name: str) -> None:
    if "events" in document:
        _read_log(read, document["events"], name)
    elif document.get("stages", NOT_RECORDED) != NOT_RECORDED:
        read.from_reports.append(FindLine.model_validate_json(json.dumps(document["stages"])))
    elif read.since is not None:
        find_of_report(document)
        read.undated += 1
    else:
        read.older.append(find_of_report(document))


def _read_log(read: _Read, events: Sequence[dict[str, Any]], name: str) -> None:
    """The worker's lines of counts, each job's once, whatever else the log holds."""
    for number, event in enumerate(events, start=1):
        found = _JOBS_LINE.search(event["message"])
        if found is None or found["job"] in read.jobs:
            continue
        read.jobs.add(found["job"])
        if found["line"].strip() == NOT_RECORDED:
            read.web_not_recorded += 1
            continue
        try:
            read.lines.append(FindLine.model_validate_json(found["line"]))
        except ValueError:
            read.problems.append(f"event {number} of {name}")


def _ordinal(number: int) -> str:
    ending = "th" if number % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{ending}"


# ------------------------------------------------------------------------------------------------
# Printing
# ------------------------------------------------------------------------------------------------

_BEFORE_THE_STAGES: Final = {
    LEFT_OUT_FOR_AGE: "Left out for age",
    "found": "Found",
    "tried": "Tried",
    "not_reached": "Not reached",
    "tried_past_the_20th": "Tried past the 20th result",
    PAGES_READ: "Pages read",
    "opened_in_full": "  Opened in full",
    "short_pages_read": "  Short pages read",
    "second_way_of_reading": "  Read the second way",
}


def _page(sides: dict[str, AddedUp]) -> list[str]:
    both = list(sides.values())
    page = [_row("", *SIDES), _row("Finds", *(str(added.finds) for added in both))]
    page += _codes("How they ended", [added.ended for added in both])
    page += _codes("The web job's outcome", [added.outcomes for added in both])
    page += ["", "Articles (and their share of those tried)"]
    page += [_counts(both, name, label) for name, label in _BEFORE_THE_STAGES.items()]
    page += ["", "Where each article tried ended: not opened"]
    page += [
        _counts(both, stage.value, f"  {stage.value}") for stage in ArticleStage if stage not in READ_STAGES
    ]
    page += _codes("  no_usable_answer, by reason", [added.no_usable_answer for added in both])
    page += ["", "Where each article tried ended: read (whole + short pages)"]
    page += [_read_stage(both, stage) for stage in READ_STAGES]
    page += ["", "Seconds for each find: the middle, and what nine in ten took at most"]
    page += [
        _row(f"  {name}", *(_seconds(added.seconds[name]) for added in both)) for name in both[0].seconds
    ]
    page += ["", "Dollars: all finds together, and the middle find"]
    page += [_row(f"  {name}", *(_usd(added.usd[name]) for added in both)) for name in both[0].usd]
    page.append(_row("  for each verified card", *(_each_card(added) for added in both)))
    for what in ("tool", "topic", "prompts", "models"):
        page += _codes(f"Finds by {what}", [added.versions[what] for added in both])
    return page


def _row(label: str, *cells: str) -> str:
    return (f"{label:<36}" + "".join(f"{cell:<{_WIDTH}}" for cell in cells)).rstrip()


def _codes(title: str, sides: Sequence[dict[str, int] | str]) -> list[str]:
    codes = sorted({code for side in sides if isinstance(side, dict) for code in side})
    indent = " " * (len(title) - len(title.lstrip()) + 2)
    rows = [
        _row(
            f"{indent}{code}",
            *(str(side.get(code, 0)) if isinstance(side, dict) else NOT_RECORDED for side in sides),
        )
        for code in codes
    ]
    return ["", title, *rows] if codes else []


def _resting_on(finds: int, added: AddedUp) -> str:
    return "" if finds == added.finds else f", in {finds} of {added.finds} finds"


def _counts(both: Sequence[AddedUp], name: str, label: str) -> str:
    return _row(label, *(_count(added.counts[name], added) for added in both))


def _count(total: Total | str, added: AddedUp, parts: str = "") -> str:
    if not isinstance(total, Total):
        return NOT_RECORDED
    share = "" if total.share_of_tried is None else f" {total.share_of_tried:.0%}"
    return f"{total.count}{parts}{share}{_resting_on(total.finds, added)}"


def _read_stage(both: Sequence[AddedUp], stage: ArticleStage) -> str:
    """A stage of the pages read, with its whole and its short pages when a find told them apart."""
    cells: list[str] = []
    for added in both:
        every, whole, short = (added.counts[f"{stage.value}{part}"] for part in ("", ".whole", ".short"))
        parts = ""
        if isinstance(every, Total) and isinstance(whole, Total) and isinstance(short, Total):
            unsplit = every.count - whole.count - short.count
            parts = f" ({whole.count} + {short.count}{f', {unsplit} unknown' if unsplit else ''})"
        cells.append(_count(every, added, parts))
    return _row(f"  {stage.value}", *cells)


def _finds(number: int) -> str:
    return f"{number} find" if number == 1 else f"{number} finds"


def _seconds(amounts: Amounts | str) -> str:
    if not isinstance(amounts, Amounts) or amounts.middle is None or amounts.slowest_tenth is None:
        return NOT_RECORDED
    return f"{amounts.middle:.1f}, {amounts.slowest_tenth:.1f} ({_finds(amounts.finds)})"


def _usd(amounts: Amounts | str) -> str:
    if not isinstance(amounts, Amounts):
        return NOT_RECORDED
    unknown = f"; {amounts.unknown} unknown" if amounts.unknown else ""
    if amounts.middle is None:
        return f"unknown{unknown}"
    return f"${amounts.total:.4f}, ${amounts.middle:.4f} ({_finds(amounts.finds)}{unknown})"


def _each_card(added: AddedUp) -> str:
    usd = added.usd_for_each_verified_card
    if usd is None:
        return "no verified card"
    return usd if isinstance(usd, str) else f"${usd:.4f}"


if __name__ == "__main__":
    raise SystemExit(main())
