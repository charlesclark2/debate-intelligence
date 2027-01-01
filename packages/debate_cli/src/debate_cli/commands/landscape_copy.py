"""`landscape copy save` and `landscape copy upload`: dev's finished report copied to prod (`v1-e32-t72`).

::

    DEBATE_ENV=dev debate-research landscape copy save --caselist hsld26 --snapshot 2026-12-22 --execute
    DEBATE_ENV=prod debate-research landscape copy upload --caselist hsld26 --snapshot 2026-12-22 \\
        --execute --confirm-prod

Until the run's home moves to prod, the weekly run publishes each landscape report in dev alone. These
two copy one caselist's week, eight files, byte for byte (:mod:`debate_core.application.landscape_copy`,
which says what each checks and what stops it). Each runs in one environment, with that environment's
credentials and no other's: `save` in dev, `upload` in prod. Without `--execute` each is a dry run, which
checks everything and writes nothing.

`save` keeps its copy beside the data directory, and it names schools. Every ending of `upload` but a dry
run that passes deletes it, and so does a `save` that stops. Control-C, SIGTERM and a closed terminal
window all end a step through that deletion, after every download that has started: a second one is not
needed and changes nothing.

Neither prints or logs a school, a team code, a path or a word of a scan hit. A page over ADR-0019's
budget is named by its kind and bytes, and a position's by its id too: a school's page or a team's has
that name for its heading. `docs/runbooks/caselist-cutover.md` has the weekly order.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Annotated, Final, NoReturn

import typer

from debate_cli.bucket_lock import stopped_through_the_loop
from debate_cli.context import CliContext, cli_context, command_name
from debate_cli.exit_codes import ExitCode
from debate_cli.options.bucket_environment import CONFIRM_PROD_FLAG
from debate_cli.options.landscape_config import landscape_config_dir
from debate_cli.options.snapshot_date import parse_snapshot_date
from debate_cli.output import CommandFailure, JsonValue, TableSpec
from debate_core.application.landscape_copy import (
    CopyAction,
    LandscapeCopyResult,
    LandscapeCopyStopped,
)
from debate_core.application.settings import Environment
from debate_core.domain.landscape_pages import PAGE_BUDGET, LandscapePage, PageSize, is_position_id

__all__ = ["save", "upload"]

_DIGEST_SHOWN: Final = 12

Caselist = Annotated[str, typer.Option("--caselist", help="Caselist slug, e.g. hspolicy26.")]
Snapshot = Annotated[str, typer.Option("--snapshot", help="The report's weekly snapshot, YYYY-MM-DD.")]


def save(
    ctx: typer.Context,
    caselist: Caselist,
    snapshot: Snapshot,
    config_dir: Annotated[
        Path | None,
        typer.Option(
            "--config-dir",
            file_okay=False,
            help="The directory holding topics.yaml. Default: config/landscape in this checkout.",
        ),
    ] = None,
    execute: Annotated[
        bool,
        typer.Option("--execute", help="Save the eight files. Without it, a dry run that writes nothing."),
    ] = False,
) -> None:
    """Step one, in dev: check a published report and save its eight files beside the data directory."""
    cli = cli_context(ctx)
    _refuse_another_environment(cli, ctx, Environment.DEV)
    step = cli.services.landscape_copy_save(config_dir=landscape_config_dir(config_dir))
    day = parse_snapshot_date(snapshot)
    try:
        with stopped_through_the_loop() as loop:
            result = step.run(caselist, day, execute=execute, loop=loop)
    except LandscapeCopyStopped as stopped:
        _end(cli, ctx, _failure(stopped, cli))
    cli.output.success(command_name(ctx), _json(result, cli), display=_table(result, "save"))


def upload(
    ctx: typer.Context,
    caselist: Caselist,
    snapshot: Snapshot,
    execute: Annotated[
        bool,
        typer.Option("--execute", help="Upload the files. Without it, a dry run that writes nothing."),
    ] = False,
    confirm_prod: Annotated[bool, typer.Option(CONFIRM_PROD_FLAG, help="Required with --execute.")] = False,
) -> None:
    """Step two, in prod: check the saved copy again, upload it with report.md last, and delete it."""
    cli = cli_context(ctx)
    _refuse_another_environment(cli, ctx, Environment.PROD)
    step = cli.services.landscape_copy_upload()
    day = parse_snapshot_date(snapshot)
    try:
        with stopped_through_the_loop() as loop:
            result = step.run(caselist, day, execute=execute, confirmed=confirm_prod, loop=loop)
    except LandscapeCopyStopped as stopped:
        _end(cli, ctx, _failure(stopped, cli))
    cli.output.success(command_name(ctx), _json(result, cli), display=_table(result, "upload"))


# ------------------------------------------------------------------------------------------------
# Refusals
# ------------------------------------------------------------------------------------------------


def _refuse_another_environment(cli: CliContext, ctx: typer.Context, wanted: Environment) -> None:
    """Each step's one environment, asked before a bucket or a credential is."""
    settings = cli.services.settings
    if settings.environment is wanted and settings.storage.s3.bucket:
        return
    _end(
        cli,
        ctx,
        CommandFailure(
            code="LANDSCAPE_COPY_WRONG_ENVIRONMENT",
            message=(
                f"`{command_name(ctx)}` runs in {wanted.value}, over its bucket, and this is "
                f"{settings.environment.value}"
            ),
            exit_code=ExitCode.DOMAIN_FAILURE,
            details={"environment": settings.environment.value},
            hint=f"Set DEBATE_ENV={wanted.value} and try again. `save` runs in dev and `upload` in prod.",
        ),
    )


def _failure(stopped: LandscapeCopyStopped, cli: CliContext) -> CommandFailure:
    return CommandFailure(
        code=stopped.stop.value,
        message=str(stopped),
        exit_code=ExitCode.DOMAIN_FAILURE,
        details={"environment": cli.services.settings.environment.value},
        hint=stopped.hint,
    )


def _end(cli: CliContext, ctx: typer.Context, failure: CommandFailure) -> NoReturn:
    cli.output.failure(failure, command=command_name(ctx))
    raise typer.Exit(code=failure.exit_code)


# ------------------------------------------------------------------------------------------------
# Rendering: names of files, counts, dates and digests only
# ------------------------------------------------------------------------------------------------


def _json(result: LandscapeCopyResult, cli: CliContext) -> dict[str, JsonValue]:
    actions = Counter(one.action for one in result.files)
    return {
        "environment": cli.services.settings.environment.value,
        "caselist": result.caselist,
        "snapshot": result.snapshot.isoformat(),
        "executed": result.executed,
        "files": [
            {"name": one.name, "size": one.size, "sha256": one.sha256, "action": one.action.value}
            for one in result.files
        ],
        "save": actions[CopyAction.SAVE],
        "upload": actions[CopyAction.UPLOAD],
        "unchanged": actions[CopyAction.UNCHANGED],
        "report_written_at": result.report_written_at.isoformat(),
        "weeks": result.weeks,
        "scan_hits_accepted": result.accepted_hits,
        "page_budget": PAGE_BUDGET,
        "pages_over_budget": [
            {"kind": page.kind.value, "position": _position(page), "bytes": page.bytes}
            for page in result.over_budget
        ],
    }


def _position(page: PageSize) -> str | None:
    """The id, from the taxonomy, of a position's or an argument's page; None for any other, whose heading
    can name somebody."""
    name = page.page.split(", page ")[0]
    named_by_id = page.kind in (LandscapePage.POSITION, LandscapePage.REPORT_ARGUMENT)
    return name if named_by_id and is_position_id(name) else None


def _table(result: LandscapeCopyResult, step: str) -> TableSpec:
    actions = Counter(one.action for one in result.files)
    if step == "save":
        done = "Saved beside the data directory. Upload it next, in prod: `landscape copy upload`."
        planned = "Nothing was saved. Run it again with --execute to save the files."
    else:
        counts = f"{actions[CopyAction.UPLOAD]} uploaded, {actions[CopyAction.UNCHANGED]} unchanged"
        done = f"{counts}; each of the 8 read back the same, and the local copy is deleted."
        planned = f"Nothing was uploaded. Run it again with --execute {CONFIRM_PROD_FLAG} to upload."
    return TableSpec(
        columns=("File", "Bytes", "SHA-256", "Action"),
        rows=[
            [one.name, f"{one.size:,}", one.sha256[:_DIGEST_SHOWN], one.action.value] for one in result.files
        ],
        title=f"landscape copy {step}: {result.caselist} {result.snapshot.isoformat()}"
        + ("" if result.executed else " (dry run)"),
        lines_below=(
            done if result.executed else planned,
            f"Report written {result.report_written_at:%Y-%m-%d %H:%M} UTC, from {result.weeks} week(s); "
            f"{result.accepted_hits} scan hit(s), all accepted before.",
            *(
                f"Over the page budget of {PAGE_BUDGET:,} bytes: a {page.kind.value} page"
                f"{f' ({name})' if (name := _position(page)) else ''}, {page.bytes:,} bytes"
                for page in result.over_budget
            ),
        ),
    )
