"""`debate-research crs refresh`: fill the CRS catalog that searches read, or catch it up (v1-e07-t12).

The Congress.gov API lists CRS products but takes no keyword, so a search on a topic whose feed file
lists `crs` matches a catalog kept on this machine, in `<data dir>/crs/`
(:mod:`debate_core.integrations.discovery.crs_reports`). This command fills it the first time, listing
every product page by page (58 pages of 250 and 14,329 reports when it was measured on 2026-12-22, a
minute or two), and afterwards lists only the products updated since its last run. Each search catches
it up too, so it needs running again only when a search says so: the catalog is too far behind, or the
updates could not be read. In the second case the search gave the API a share of its own time limit,
then answered, partial, from the catalog as it was on disk (v1-e07-t36). This command waits longer for
each page, so it catches the catalog up when the API is slow.

`--details "<words>"` then reads the details (authors, summary, PDF link) of the reports a search for
those words matches, and keeps them (v1-e07-t36). Congress.gov takes over 10 seconds the first time it is
asked for a report, longer than a search can wait, so a search that had to leave reports out prints this
command with its own words. It says how many it will read, shows each as it is read, carries on past one
that fails, and stops with none read when the words match more than 200. Details already held are read
again, so a report revised since is brought up to date. It ends with the retrieval exit code while any
detail could not be read; the same command picks those up.

It needs the api.data.gov key, `DEBATE_PROVIDERS__API_DATA_GOV_KEY`. A missing key is a configuration
error, and an API failure ends the command with the retrieval exit code and leaves the catalog as it
was; the root group reports both.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Annotated

import typer

from debate_cli.context import cli_context, command_name
from debate_cli.exit_codes import ExitCode
from debate_cli.output import CommandFailure, JsonValue
from debate_core.application.crs_catalog import (
    CatalogRefreshSummary,
    CrsCatalogRefreshing,
    DetailsProgress,
    DetailsSummary,
)

__all__ = [
    "details_report",
    "details_sentence",
    "progress_report",
    "progress_sentence",
    "refresh",
    "refresh_report",
    "refresh_sentence",
]


def refresh(
    ctx: typer.Context,
    details: Annotated[
        str | None,
        typer.Option(
            "--details",
            metavar="WORDS",
            help="Then read the details of the reports a search for these words matches (200 at most), so "
            "that the search has them.",
        ),
    ] = None,
) -> None:
    """Fill the CRS catalog from the Congress.gov API the first time, then list only what changed since."""
    cli = cli_context(ctx)
    command = command_name(ctx)
    refresher = cli.services.crs_catalog_refresh()
    cli.output.detail("listing CRS products from the Congress.gov API")

    def on_progress(now: DetailsProgress) -> None:
        cli.output.event_line(command, "details", progress_report(now), text=progress_sentence(now, details))

    summary, read = asyncio.run(_refresh(refresher, details, on_progress))
    data, display = refresh_report(summary), refresh_sentence(summary)
    if read is not None:
        data["details"] = details_report(read)
        display = f"{display}\n{details_sentence(read)}"
        if read.failed:
            failure = CommandFailure(
                code="CRS_DETAILS_INCOMPLETE",
                message=details_sentence(read),
                exit_code=ExitCode.RETRIEVAL_FAILURE,
                details=data,
                panel_details={"not read": ", ".join(read.failed)},
                hint="Run the same command again to read the ones that failed.",
            )
            cli.output.failure(failure, command=command)
            raise typer.Exit(code=failure.exit_code)
    cli.output.success(command, data, display=display)


async def _refresh(
    refresher: CrsCatalogRefreshing, words: str | None, on_progress: Callable[[DetailsProgress], None]
) -> tuple[CatalogRefreshSummary, DetailsSummary | None]:
    try:
        summary = await refresher.refresh()
        return summary, None if words is None else await refresher.read_details(words, on_progress)
    finally:
        await refresher.aclose()


def progress_report(now: DetailsProgress) -> dict[str, JsonValue]:
    """One progress line's `data` in JSON mode."""
    return {
        "matched": now.matched,
        "already_held": now.already_held,
        "read": now.read,
        "failed": now.failed,
        "report": now.report,
        "problem": now.problem,
    }


def progress_sentence(now: DetailsProgress, words: str | None) -> str:
    """One progress line for a person: how many will be read, then each as it is done."""
    if now.report is None:
        if not now.matched:
            return f'No report matches "{words}"'
        reports = "1 report matches" if now.matched == 1 else f"{now.matched} reports match"
        return f'{reports} "{words}", {now.already_held} already held; reading {now.matched}'
    done = f"{now.read + now.failed} of {now.matched}: {now.report}"
    return f"{done} read" if now.problem is None else f"{done} failed: {now.problem}"


def details_report(read: DetailsSummary) -> dict[str, JsonValue]:
    """`details` in the `--json` envelope's `data`."""
    return {
        "words": read.words,
        "matched": read.matched,
        "already_held": read.already_held,
        "read": read.read,
        "failed": len(read.failed),
        "failed_reports": list(read.failed),
    }


def details_sentence(read: DetailsSummary) -> str:
    """The counts a run ends with."""
    return (
        f'CRS details for "{read.words}": {read.read} read, {read.already_held} already held, '
        f"{len(read.failed)} failed."
    )


def refresh_report(summary: CatalogRefreshSummary) -> dict[str, JsonValue]:
    """The `--json` envelope's `data`: what the refresh read and kept."""
    through = summary.updated_through
    return {
        "full": summary.full,
        "pages": summary.pages,
        "listed": summary.listed,
        "added": summary.added,
        "changed": summary.changed,
        "reports": summary.reports,
        "updated_through": through.isoformat().replace("+00:00", "Z") if through is not None else None,
    }


def refresh_sentence(summary: CatalogRefreshSummary) -> str:
    """The same as a person reads it."""
    how = "every product listed" if summary.full else "updates since the last refresh listed"
    through = summary.updated_through
    when = f", updated through {through:%Y-%m-%d %H:%M} UTC" if through is not None else ""
    return (
        f"CRS catalog: {summary.reports:,} products{when}. "
        f"{how.capitalize()}: {summary.pages:,} pages, {summary.listed:,} read, "
        f"{summary.added:,} added, {summary.changed:,} changed."
    )
