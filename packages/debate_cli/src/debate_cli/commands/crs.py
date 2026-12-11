"""`debate-research crs refresh`: fill the CRS catalog that searches read, or catch it up (v1-e07-t12).

The Congress.gov API lists CRS products but takes no keyword, so a search on a topic whose feed file
lists `crs` matches a catalog kept on this machine, in `<data dir>/crs/`
(:mod:`debate_core.integrations.discovery.crs_reports`). This command fills it the first time, listing
every product page by page (about 95 pages of 250, a minute or two), and afterwards lists only the
products updated since its last run. Each search catches it up too, so it needs running again only
when a search says the catalog is too far behind.

It needs the api.data.gov key, `DEBATE_PROVIDERS__API_DATA_GOV_KEY`. A missing key is a configuration
error, and an API failure ends the command with the retrieval exit code and leaves the catalog as it
was; the root group reports both.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import typer

from debate_cli.context import cli_context, command_name
from debate_cli.output import JsonValue

if TYPE_CHECKING:  # pragma: no cover - the types only; the composition root builds the refresh
    from debate_core.integrations.discovery.crs_reports import CatalogRefreshSummary, CrsCatalogRefresh

__all__ = ["refresh", "refresh_report", "refresh_sentence"]


def refresh(ctx: typer.Context) -> None:
    """Fill the CRS catalog from the Congress.gov API the first time, then list only what changed since."""
    cli = cli_context(ctx)
    refresher = cli.services.crs_catalog_refresh()
    cli.output.detail("listing CRS products from the Congress.gov API")
    summary = asyncio.run(_refresh(refresher))
    cli.output.success(command_name(ctx), refresh_report(summary), display=refresh_sentence(summary))


async def _refresh(refresher: CrsCatalogRefresh) -> CatalogRefreshSummary:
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
