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

It needs the api.data.gov key, `DEBATE_PROVIDERS__API_DATA_GOV_KEY`. A missing key is a configuration
error, and an API failure ends the command with the retrieval exit code and leaves the catalog as it
was; the root group reports both.
"""

from __future__ import annotations

import asyncio

import typer

from debate_cli.context import cli_context, command_name
from debate_cli.output import JsonValue
from debate_core.application.crs_catalog import CatalogRefreshSummary, CrsCatalogRefreshing

__all__ = ["refresh", "refresh_report", "refresh_sentence"]


def refresh(ctx: typer.Context) -> None:
    """Fill the CRS catalog from the Congress.gov API the first time, then list only what changed since."""
    cli = cli_context(ctx)
    refresher = cli.services.crs_catalog_refresh()
    cli.output.detail("listing CRS products from the Congress.gov API")
    summary = asyncio.run(_refresh(refresher))
    cli.output.success(command_name(ctx), refresh_report(summary), display=refresh_sentence(summary))


async def _refresh(refresher: CrsCatalogRefreshing) -> CatalogRefreshSummary:
    try:
        return await refresher.refresh()
    finally:
        await refresher.aclose()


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
