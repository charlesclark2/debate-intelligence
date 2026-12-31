"""`debate-research landscape summary-test`: the coach's reading of 20 position summaries (`v1-e32-t70`).

::

    debate-research landscape summary-test plan --caselist hspolicy26 --caselist hsld26 --restored-copy C
    debate-research landscape summary-test record --caselist hspolicy26 --caselist hsld26 --restored-copy C
    debate-research landscape summary-test result --marks <the file the page saved>

`plan` calls nothing and writes nothing but the plan-text and analytic-text caches. It counts what `record`
would send: the positions, the words the scrub took out of them, the prompts that name someone, and the most
it can cost. It exits `1` when `record` would refuse.

`record` saves the draw, asks Claude Sonnet 4.6 on Amazon Bedrock for the summaries, for at most $1 however
often it is run, and writes the coach's page under `<data dir>/landscape/position_summary_test/`. A stop
partway exits `1`; the same command goes on where it stopped. It draws nothing twice.

`result` counts the coach's marks, and exits `0` when the model passed and `1` when it did not.

Every decision is :class:`~debate_core.application.landscape_summary_trial.SummaryTest`'s. All three print
counts only: never a position, a tag, a summary, a note or a name.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated

import typer

from debate_cli.context import CliContext, cli_context, command_name
from debate_cli.exit_codes import ExitCode
from debate_cli.options.landscape_config import landscape_config_dir
from debate_cli.options.model_use import policy_refusal
from debate_cli.output import CommandFailure, JsonValue
from debate_core.application.landscape_restored_copy import (
    RESTORED_COPY_FLAG,
    restored_copy_refusal,
    unmarked_copy_refusal,
)
from debate_core.application.landscape_summary_trial import (
    TEST_CAP_USD,
    SummaryTest,
    SummaryTestPlan,
    SummaryTestRecording,
)
from debate_core.application.settings import find_repository_root
from debate_core.arguments.landscape.summary_test_draw import PASS_MARK, TEST_SIZE, Judgment

__all__ = ["plan", "record", "result"]

Caselists = Annotated[
    list[str], typer.Option("--caselist", help="One Policy and one LD caselist; give the option twice.")
]
ConfigDir = Annotated[
    Path | None,
    typer.Option(
        "--config-dir",
        file_okay=False,
        help="The directory holding topics.yaml. Default: config/landscape in this checkout.",
    ),
]
RestoredCopy = Annotated[
    Path | None,
    typer.Option(
        RESTORED_COPY_FLAG,
        file_okay=False,
        help="Read both caselists' cards from this copy restored from the bucket.",
    ),
]


def plan(
    ctx: typer.Context,
    caselist: Caselists,
    config_dir: ConfigDir = None,
    restored_copy: RestoredCopy = None,
) -> None:
    """Count what the test would send and cost, calling nothing."""
    cli = cli_context(ctx)
    planned = asyncio.run(_test(cli, ctx, config_dir, restored_copy, recording=False).plan(caselist))
    cli.output.success(command_name(ctx), plan_summary(planned), display=_plan_display(planned))
    if not _may_record(planned):
        raise typer.Exit(ExitCode.DOMAIN_FAILURE)


def record(
    ctx: typer.Context,
    caselist: Caselists,
    config_dir: ConfigDir = None,
    restored_copy: RestoredCopy = None,
) -> None:
    """Ask for the 20 drawn summaries, for at most $1, and write the coach's page."""
    cli = cli_context(ctx)
    refusal = policy_refusal(find_repository_root())
    if refusal is not None:
        _refuse(cli, ctx, refusal)
    recorded = asyncio.run(_test(cli, ctx, config_dir, restored_copy, recording=True).record(caselist))
    cli.output.success(command_name(ctx), recording_summary(recorded), display=_recording_display(recorded))
    if recorded.page is None:
        raise typer.Exit(ExitCode.DOMAIN_FAILURE)


def result(
    ctx: typer.Context,
    marks: Annotated[
        Path, typer.Option("--marks", exists=True, dir_okay=False, help="The file the page saved.")
    ],
    config_dir: ConfigDir = None,
) -> None:
    """Count the coach's marks and say whether the model passed."""
    cli = cli_context(ctx)
    judgment = _test(cli, ctx, config_dir, None, recording=False).result(marks)
    cli.output.success(command_name(ctx), judgment_summary(judgment), display=_judgment_display(judgment))
    if not judgment.passed:
        raise typer.Exit(ExitCode.DOMAIN_FAILURE)


def _test(
    cli: CliContext,
    ctx: typer.Context,
    config_dir: Path | None,
    restored_copy: Path | None,
    *,
    recording: bool,
) -> SummaryTest:
    copy = restored_copy.expanduser().resolve() if restored_copy is not None else None
    if copy is not None:
        reason = restored_copy_refusal(
            copy, data_dir=cli.services.settings.storage.data_dir
        ) or unmarked_copy_refusal(copy)
        if reason is not None:
            _refuse(
                cli,
                ctx,
                CommandFailure(
                    code="RESTORED_COPY_REFUSED",
                    message=f"{RESTORED_COPY_FLAG} is refused: {reason}",
                    exit_code=ExitCode.USAGE_ERROR,
                ),
            )
    return cli.services.position_summary_test(
        config_dir=landscape_config_dir(config_dir), record=recording, restored_copy=copy
    )


def _refuse(cli: CliContext, ctx: typer.Context, failure: CommandFailure) -> None:
    cli.output.failure(failure, command=command_name(ctx))
    raise typer.Exit(code=failure.exit_code)


def _may_record(planned: SummaryTestPlan) -> bool:
    return (
        planned.would_send == TEST_SIZE
        and not planned.prompts_naming_someone
        and planned.most_usd <= TEST_CAP_USD
    )


def plan_summary(planned: SummaryTestPlan) -> dict[str, JsonValue]:
    return {
        "positions_over_the_minimum": dict(planned.positions_over_the_minimum),
        "would_send": planned.would_send,
        "words_taken_out": planned.words_taken_out,
        "prompts_naming_someone": planned.prompts_naming_someone,
        "most_usd": round(planned.most_usd, 2),
        "cap_usd": TEST_CAP_USD,
        "may_record": _may_record(planned),
    }


def _plan_display(planned: SummaryTestPlan) -> str:
    over = ", ".join(f"{event} {count}" for event, count in planned.positions_over_the_minimum.items())
    return "\n".join(
        [
            f"Positions over the minimum: {over}.",
            f"Positions that would be sent: {planned.would_send} of {TEST_SIZE}.",
            f"Words the scrub took out of them: {planned.words_taken_out}.",
            f"Prompts that name someone: {planned.prompts_naming_someone}.",
            f"Cost at most: ${planned.most_usd:.2f}, with a cap of ${TEST_CAP_USD:.2f}.",
            "READY to record." if _may_record(planned) else "STOP: record would refuse. Tell the PM.",
        ]
    )


def recording_summary(recorded: SummaryTestRecording) -> dict[str, JsonValue]:
    return {
        "ready": recorded.ready,
        "asked": recorded.asked,
        "calls": recorded.calls,
        "outcomes": dict(recorded.outcomes),
        "passed_over": recorded.passed_over,
        "stopped_by": recorded.stopped_by.value if recorded.stopped_by is not None else None,
        "page": str(recorded.page) if recorded.page is not None else None,
    }


def _recording_display(recorded: SummaryTestRecording) -> str:
    outcomes = ", ".join(f"{name} {count}" for name, count in recorded.outcomes.items()) or "none"
    lines = [
        f"Summaries ready: {recorded.ready} of {TEST_SIZE}.",
        f"Asked {recorded.asked} ({recorded.calls} model calls): {outcomes}.",
        f"Positions passed over for the next in the draw: {recorded.passed_over}.",
    ]
    if recorded.page is not None:
        lines.append(f"The coach's page: {recorded.page}")
    elif recorded.stopped_by is not None:
        lines.append(f"STOP: {recorded.stopped_by.value}. Tell the PM before running this again.")
    else:
        lines.append("STOP: the draw ran out of positions. Tell the PM.")
    return "\n".join(lines)


def judgment_summary(judgment: Judgment) -> dict[str, JsonValue]:
    return {
        "drawn": judgment.drawn,
        "read": judgment.read,
        "right": judgment.right,
        "wrong": judgment.wrong,
        "unclear": judgment.unclear,
        "invented": judgment.invented,
        "names": judgment.names,
        "passed": judgment.passed,
    }


def _judgment_display(judgment: Judgment) -> str:
    if judgment.passed:
        verdict = "PASS"
    elif judgment.can_still_pass and judgment.read < TEST_SIZE:
        verdict = "NOT FINISHED: the coach has more to read"
    else:
        verdict = "FAIL"
    return "\n".join(
        [
            f"Read {judgment.read} of {TEST_SIZE}: {judgment.right} right, {judgment.wrong} wrong, "
            f"{judgment.unclear} unclear.",
            f"Saying something no input says: {judgment.invented}. Naming someone: {judgment.names}.",
            f"{verdict} (it takes {PASS_MARK} right, no invented claim and no name).",
        ]
    )
