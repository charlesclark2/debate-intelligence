"""What `debate-research search --within` prints: a search's table and JSON, over a saved file (v1-e08-t27).

Rendering only. Which saved results are kept, and in what order, is `debate_core`'s
(:mod:`debate_core.application.search_within`); nothing here reorders, drops or scores a result.

**The same shape as a search.** The table has a search's columns
(:data:`~debate_cli.presenters.search_presenter.RESULT_COLUMNS`), a row per kept result in saved rank.
The JSON is a search's object (`search_id`, `query`, `status`, `filters`, `expansion`, `results`,
`narrowing`, `providers`, `provider_calls`, `provider_health`), so a program that reads a search's JSON
reads this one unchanged, plus a `within` object. The search's own keys are the saved file's; each kept
result is as the file saved it, with only the keys a search writes
(:data:`~debate_cli.presenters.search_presenter.RESULT_KEYS`).

**No provider is named as asked.** `providers`, `provider_calls` and `provider_health` are empty lists,
because this command asked none, and `narrowing` is empty, because it suggests nothing. Below the table,
in place of the provider footer:

```text
Within ~/Desktop/search-ld.json (file dated 2026-11-12): 3 of 20 results kept, in their saved rank.
No provider was asked. Matched on titles and subjects.
```

The date is the file's modification date, on this machine's calendar: `--save` writes the file in one
step when the search finishes, so it is the day the search was saved unless the file was changed since.
A file whose results carry no subjects (any file saved before v1-e08-t27) says it matched titles only,
and to run the search again with `--save` (:data:`OLDER_FILE_NOTE`).

**The date column** shows a saved result's date as a search shows it (v1-e08-t12): `2021` for a date
saved with `date_precision` `year`, `2023-03` for `month`, otherwise `published_at` to the day, or
`undated`. A file saved before v1-e08-t12 has no `date_precision`, so it shows its dates to the day, a
year or month known alone as that period's first day, as it always did; nothing below the table says
anything new about it. A precision this build does not know reads as none. Nothing here gives a year or
a month a day the file does not hold.

**No evidence text.** Only a saved result's rank, title, publisher, date, type, access and explanation
are printed in the table, and only the keys a search writes in the JSON: an abstract or snippet a
hand-edited file carries is never printed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Final

from debate_cli.exit_codes import ExitCode
from debate_cli.output import CommandFailure, JsonValue, TableSpec
from debate_cli.presenters.search_presenter import NO_RESULTS_CODE, RESULT_COLUMNS, RESULT_KEYS
from debate_core.application.search_within import SavedResult, SavedSearch, WithinMatch
from debate_core.domain import AccessStatus
from debate_core.domain.discovery import DatePrecision

__all__ = [
    "OLDER_FILE_NOTE",
    "WithinFile",
    "within_failure",
    "within_lines",
    "within_payload",
    "within_table",
]

OLDER_FILE_NOTE: Final = (
    "Matched on titles only: no result in this file carries subjects. A search saved before searches "
    "kept subjects has none; run it again with --save to match on subjects too."
)
"""What a file without subjects is told: true of a file saved before v1-e08-t27, and of one whose
results came with none."""

_DAY: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_SHOWN_LENGTH: Final = {DatePrecision.YEAR.value: len("2021"), DatePrecision.MONTH.value: len("2023-03")}
"""How much of a saved `published_at` a year or a month shows; a day, or no precision, shows ten."""


@dataclass(frozen=True, slots=True)
class WithinFile:
    """The saved file as the output names it: the path as typed, and its date."""

    path: str
    dated: date


def within_lines(file: WithinFile, match: WithinMatch) -> list[str]:
    """The two lines below the table: the file, its date and the count kept; that no provider was asked."""
    matched = "Matched on titles and subjects." if match.by_subjects else OLDER_FILE_NOTE
    return [
        f"Within {file.path} (file dated {file.dated.isoformat()}): {len(match.kept)} of {match.of} results "
        "kept, in their saved rank.",
        f"No provider was asked. {matched}",
    ]


def within_table(saved: SavedSearch, match: WithinMatch, file: WithinFile, typed: str) -> TableSpec:
    """The kept results as a search's table, with :func:`within_lines` below it."""
    return TableSpec(
        title=f'{len(match.kept)} of {match.of} saved results for "{typed}" within "{saved.query}"',
        columns=RESULT_COLUMNS,
        rows=[_row(result) for result in match.kept],
        lines_below=within_lines(file, match),
    )


def within_payload(
    saved: SavedSearch, match: WithinMatch, file: WithinFile, typed: str
) -> dict[str, JsonValue]:
    """A search's JSON object over the kept results, naming no provider, with a `within` object."""
    document = saved.document
    return {
        "search_id": document.get("search_id"),
        "query": saved.query,
        "status": document.get("status"),
        "filters": document.get("filters"),
        "expansion": document.get("expansion"),
        "results": [_shown(result) for result in match.kept],
        "narrowing": [],
        "providers": [],
        "provider_calls": [],
        "provider_health": [],
        "within": {
            "file": file.path,
            "file_date": file.dated.isoformat(),
            "words": typed,
            "kept": len(match.kept),
            "of": match.of,
            "matched_on": ["title", "subjects"] if match.by_subjects else ["title"],
            "note": None if match.by_subjects else OLDER_FILE_NOTE,
        },
    }


def within_failure(
    match: WithinMatch, file: WithinFile, typed: str, payload: dict[str, JsonValue]
) -> CommandFailure:
    """Nothing kept: `NO_RESULTS`, exit 7, as a search that found nothing, with the payload as details.

    The panel prints no details: :func:`within_lines`, above it, already name the file and the count."""
    where = "" if match.by_subjects else " in its title"
    hint = (
        "Try fewer words, or run a new search with them."
        if match.by_subjects
        else "Run the search again with --save, then narrow it with --within, to match on subjects too."
    )
    return CommandFailure(
        code=NO_RESULTS_CODE,
        message=f'no result saved in {file.path} holds every word of "{typed}"{where}',
        exit_code=ExitCode.NO_RESULTS,
        details=payload,
        hint=hint,
        panel_details={},
    )


def _shown(result: SavedResult) -> dict[str, JsonValue]:
    """The saved result with only the keys a search writes, in the order the file holds them."""
    saved: dict[str, Any] = dict(result.saved)
    return {key: value for key, value in saved.items() if key in RESULT_KEYS}


def _row(result: SavedResult) -> tuple[str, ...]:
    saved = result.saved
    return (
        str(result.rank),
        result.title,
        _text(saved.get("publication")),
        _date(saved.get("published_at"), saved.get("date_precision")),
        _text(saved.get("source_type")).lower(),
        _access(saved.get("access_status"), saved.get("open_access")),
        _text(saved.get("explanation")),
    )


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _date(published_at: object, precision: object) -> str:
    """The saved date to its saved precision, `2021`, `2023-03` or `2022-05-17`, or `undated`."""
    if not (isinstance(published_at, str) and _DAY.match(published_at)):
        return "undated"
    shown = (
        _SHOWN_LENGTH.get(precision, len("2022-05-17")) if isinstance(precision, str) else len("2022-05-17")
    )
    return published_at[:shown]


def _access(status: object, open_access: object) -> str:
    """As a search shows it: a measured status, else the providers' open-access hint, else `UNKNOWN`."""
    if isinstance(status, str) and status and status != AccessStatus.UNKNOWN.value:
        return status
    if open_access is True:
        return f"{AccessStatus.UNKNOWN.value} (open access)"
    return AccessStatus.UNKNOWN.value
