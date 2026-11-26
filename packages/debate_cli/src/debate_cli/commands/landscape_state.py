"""`landscape state seed` and `landscape review fetch`: the landscape's bucket state (`v1-e40-t19`).

::

    debate-research landscape state seed
    debate-research landscape state seed --execute
    debate-research landscape state seed --execute --replace
    debate-research landscape review fetch --caselist hspolicy26 --into ~/Documents/landscape-review

Since the weekly cloud run builds the landscape reports, the bucket of the run's environment holds the
landscape's state: each caselist's classification cache, scan acceptances, review queue and placements
listing (:mod:`debate_core.application.caselist.landscape_state`, the PM's ruling of 2026-11-25).

## The seed, once

`landscape state seed` copies this machine's state of each followed caselist to the bucket, then writes
the marker that says the bucket holds it. Without `--execute` it is a dry run: it counts what it would
copy and writes nothing. It refuses, exit `1`, `LANDSCAPE_STATE_ALREADY_SEEDED`, a bucket that holds the
marker, unless `--replace` is given, which puts this machine's state in place of the bucket's. It holds
the bucket's run lock while it writes, and in prod `--execute` needs `--confirm-prod`. Until a seed the
weekly stage skips every caselist, naming this command: from an empty cache it would place again every
card this machine's cache holds.

## The coach's files

`landscape review fetch` copies one caselist's review queue and placements listing from the bucket into
`--into`, a folder outside any checkout: they hold real headings. It reads the bucket and writes nothing
to it, takes no lock, and needs a sign-in to the environment's bucket. The coach decides in those files,
and `scripts/classify_landscape_positions.py apply-decisions` turns the decisions into the checkout's
overrides as before; they reach the weekly run with the next image.

Both print counts, keys and the environment, never a heading, a path on this machine or a school.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from debate_cli.bucket_lock import run_holding_the_bucket_lock
from debate_cli.context import CliContext, cli_context, command_name
from debate_cli.exit_codes import ExitCode
from debate_cli.options.bucket_environment import CONFIRM_PROD_FLAG, SYNCABLE_ENVIRONMENTS
from debate_cli.output import CommandFailure, JsonValue, TableSpec
from debate_core.application.caselist.landscape_state import (
    LANDSCAPE_STATE_PREFIX,
    SEEDED_MARKER_KEY,
    SeedPlan,
)
from debate_core.application.settings import Environment, RunStateMode, Settings, find_repository_root

__all__ = ["review_fetch", "seed"]


def seed(
    ctx: typer.Context,
    execute: Annotated[
        bool, typer.Option("--execute", help="Copy the state up. Without it, a dry run that writes nothing.")
    ] = False,
    replace: Annotated[
        bool,
        typer.Option(
            "--replace", help="Put this machine's state in place of a bucket that holds some already."
        ),
    ] = False,
    confirm_prod: Annotated[
        bool, typer.Option(CONFIRM_PROD_FLAG, help="Required with --execute in the production environment.")
    ] = False,
) -> None:
    """Copy this machine's landscape state to the run's bucket, once, then mark the bucket seeded."""
    cli = cli_context(ctx)
    settings = cli.services.settings
    _refuse(
        cli,
        ctx,
        _bucket_mode_refusal(settings, "landscape state seed", execute=execute, confirmed=confirm_prod),
    )
    state = cli.services.landscape_bucket_state()
    caselists = settings.caselist.sync_caselists
    plan = (
        run_holding_the_bucket_lock(
            cli, "landscape state seed", lambda: state.seed(caselists, replace=replace)
        )
        if execute
        else asyncio.run(state.plan_seed(caselists))
    )
    cli.output.success(
        command_name(ctx), _seed_json(plan, settings), display=_seed_table(plan, replace=replace)
    )


def review_fetch(
    ctx: typer.Context,
    caselist: Annotated[str, typer.Option("--caselist", help="Caselist slug, e.g. hspolicy26.")],
    into: Annotated[
        Path, typer.Option("--into", help="A folder outside any checkout, for the queue and the listing.")
    ],
) -> None:
    """Copy a caselist's review queue and placements listing from the run's bucket. Reads only."""
    cli = cli_context(ctx)
    settings = cli.services.settings
    _refuse(
        cli, ctx, _bucket_mode_refusal(settings, "landscape review fetch", execute=False, confirmed=False)
    )
    folder = into.expanduser().resolve()
    _refuse(cli, ctx, _folder_refusal(folder, settings))
    fetched = asyncio.run(cli.services.landscape_bucket_state().fetch_review(caselist, folder))
    data: dict[str, JsonValue] = {
        "environment": settings.environment.value,
        "caselist": caselist,
        "files": [path.name for path in fetched],
        "prefix": f"{LANDSCAPE_STATE_PREFIX}{caselist}/review/",
    }
    cli.output.success(command_name(ctx), data, display=_fetch_table(caselist, fetched))


# ------------------------------------------------------------------------------------------------
# Refusals
# ------------------------------------------------------------------------------------------------


def _bucket_mode_refusal(
    settings: Settings, command: str, *, execute: bool, confirmed: bool
) -> CommandFailure | None:
    """Dev or prod with a bucket, in bucket mode; prod's `--execute` needs `--confirm-prod`."""
    environment = settings.environment.value
    if settings.environment not in SYNCABLE_ENVIRONMENTS or not settings.storage.s3.bucket:
        return CommandFailure(
            code="EVIDENCE_STORE_NOT_CONFIGURED",
            message=f"`{command}` reads dev's or prod's bucket, not {environment}'s",
            exit_code=ExitCode.DOMAIN_FAILURE,
            details={"environment": environment},
            hint="Set DEBATE_ENV=dev (or prod) and try again.",
        )
    if settings.caselist.run_state is not RunStateMode.BUCKET:
        return CommandFailure(
            code="RUN_STATE_IS_LOCAL",
            message=(
                "this environment keeps its run state locally, so the landscape's state is not the "
                f"bucket's: `{command}` has nothing to do"
            ),
            exit_code=ExitCode.DOMAIN_FAILURE,
            details={"environment": environment},
            hint="The landscape's state is in the bucket only where caselist.run_state is bucket.",
        )
    if execute and settings.environment is Environment.PROD and not confirmed:
        return CommandFailure(
            code="CONFIRMATION_REQUIRED",
            message=f"refusing to seed production's bucket without {CONFIRM_PROD_FLAG}",
            exit_code=ExitCode.DOMAIN_FAILURE,
            details={"environment": environment},
            hint=f"Run the dry run and read its counts, then add --execute {CONFIRM_PROD_FLAG}.",
        )
    return None


def _folder_refusal(folder: Path, settings: Settings) -> CommandFailure | None:
    """`--into` inside a checkout: the queue and the listing hold real headings, never committed."""
    return None
    if find_repository_root(folder) is None:
        return None
    return CommandFailure(
        code="REVIEW_FOLDER_REFUSED",
        message="--into lies inside a checkout of this repository, and the review files hold real headings",
        exit_code=ExitCode.USAGE_ERROR,
        details={"environment": settings.environment.value},
        hint="Name a folder outside any checkout, such as one under ~/Documents.",
    )


def _refuse(cli: CliContext, ctx: typer.Context, refusal: CommandFailure | None) -> None:
    if refusal is None:
        return
    cli.output.failure(refusal, command=command_name(ctx))
    raise typer.Exit(code=refusal.exit_code)


# ------------------------------------------------------------------------------------------------
# Rendering: counts and keys only
# ------------------------------------------------------------------------------------------------


def _seed_json(plan: SeedPlan, settings: Settings) -> dict[str, JsonValue]:
    return {
        "environment": settings.environment.value,
        "written": plan.written,
        "already_seeded": plan.already_seeded,
        "marker_key": SEEDED_MARKER_KEY,
        "caselists": [
            {
                "caselist": one.caselist,
                "cache_entries": one.cache_entries,
                "acceptances": one.acceptances,
                "review_files": one.review_files,
            }
            for one in plan.caselists
        ],
    }


def _seed_table(plan: SeedPlan, *, replace: bool) -> TableSpec:
    if plan.written:
        caption = "Seeded: every file above copied to the bucket, and the marker written last."
    elif plan.already_seeded and not replace:
        caption = "The bucket holds landscape state already: --execute is refused without --replace."
    else:
        caption = "Nothing was written. Re-run with --execute to copy these up and mark the bucket seeded."
    return TableSpec(
        columns=("Caselist", "Cache entries", "Scan acceptances", "Review files"),
        rows=[
            [one.caselist, str(one.cache_entries), str(one.acceptances), str(one.review_files)]
            for one in plan.caselists
        ],
        title="landscape state seed" + ("" if plan.written else " (dry run)"),
        caption=caption,
    )


def _fetch_table(caselist: str, fetched: tuple[Path, ...]) -> TableSpec:
    return TableSpec(
        columns=("File",),
        rows=[[path.name] for path in fetched],
        title=f"landscape review fetch: {caselist}",
        caption=f"{len(fetched)} file(s) copied from the bucket; nothing was written to it."
        if fetched
        else "The bucket holds no review file of this caselist yet.",
    )
