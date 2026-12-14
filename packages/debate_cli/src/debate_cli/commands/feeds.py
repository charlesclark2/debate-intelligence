"""`debate-research feeds seed`: fill each publisher feed's thirty-day history once (v1-e07-t28).

Searches keep every entry a configured feed serves for thirty days, in `<data dir>/feed_history/`, and
match against them (:mod:`debate_core.integrations.discovery.feed_history`). A history only grows from
the day it starts, so this command fills it once: a feed whose topic file names a `paging_parameter`
is read page by page until thirty days back, and every other feed gives its current read
(:mod:`debate_core.integrations.discovery.feed_seed`). It reads each site's robots.txt first, sends one
request at a time, `http.per_host_interval_seconds` apart, and fetches nothing but the feeds, their
older pages and robots.txt. It prints counts and days per feed, never an entry.

A feed that fails is reported in its row and costs the others nothing; the command fails only when it
cannot start (an unknown `--topic`, or an environment that forbids the network).
"""

from __future__ import annotations

import asyncio
from typing import Annotated

import typer

from debate_cli.context import cli_context, command_name
from debate_cli.output import JsonValue, TableSpec
from debate_core.application.feed_history_seed import FeedHistorySeeding, FeedSeedSummary

__all__ = ["seed", "seed_report", "seed_table"]


def seed(
    ctx: typer.Context,
    topic: Annotated[
        str | None,
        typer.Option(
            "--topic", help="Seed only this topic file's feeds (`military-ai`); every topic's by default."
        ),
    ] = None,
) -> None:
    """Fill each feed's thirty-day history once, from its older pages where it serves them."""
    cli = cli_context(ctx)
    if topic is not None and topic not in (known := cli.services.feed_topics()):
        raise typer.BadParameter(
            f"no feed topic is named {topic!r}; the topics are {', '.join(known)}", param_hint="--topic"
        )
    seeder = cli.services.feed_history_seed(topic)
    cli.output.detail("reading each feed's robots.txt, then its pages, one request at a time")
    summary = asyncio.run(_seed(seeder))
    cli.output.success(command_name(ctx), seed_report(summary), display=seed_table(summary))


async def _seed(seeder: FeedHistorySeeding) -> FeedSeedSummary:
    try:
        return await seeder.seed()
    finally:
        await seeder.aclose()


def seed_report(summary: FeedSeedSummary) -> dict[str, JsonValue]:
    """The `--json` envelope's `data`: per feed, counts and days only."""
    return {
        "requests": summary.requests,
        "feeds": [
            {
                "publisher": result.publisher,
                "paged": result.paged,
                "stop": result.stop.value,
                "pages": result.pages,
                "entries_read": result.entries_read,
                "entries_kept": result.entries_kept,
                "days_reached": result.days_reached,
                "reason": result.reason,
            }
            for result in summary.feeds
        ],
    }


def seed_table(summary: FeedSeedSummary) -> TableSpec:
    """The same as a person reads it."""
    rows = [
        [
            result.publisher,
            "yes" if result.paged else "no",
            str(result.pages),
            str(result.entries_read),
            str(result.entries_kept),
            "-" if result.days_reached is None else str(result.days_reached),
            result.stop.value.replace("_", " ") + (f" ({result.reason})" if result.reason else ""),
        ]
        for result in summary.feeds
    ]
    return TableSpec(
        columns=["Feed", "Paged", "Pages", "Read", "Kept", "Days reached", "Stopped"],
        rows=rows,
        title="Feed history seed",
        caption=f"{len(summary.feeds)} feeds, {summary.requests} requests, robots.txt included.",
    )
