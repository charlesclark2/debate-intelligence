"""`debate-research landscape role-test`: may a model sort the cards no team labelled? (`v1-e32-t76`)

::

    debate-research landscape role-test draw --caselist P --caselist L --framework-tags F --restored-copy C
    debate-research landscape role-test record --model haiku --max-cost 3.00 --restored-copy C
    debate-research landscape role-test score --model haiku --picks <the file the page saved>

`draw` calls nothing. It draws the coach's two pages of 60 cards, the free test and the framework cards,
writes the first page under `<data dir>/landscape/card_role_test/`, and prints what asking would cost. It is
made once.

`record` asks one model on Amazon Bedrock about every card drawn. `--max-cost` holds over every run of it, on
both models, and is at most $3. A stop partway exits `1`, and the same command goes on where it stopped.
`--model sonnet` is refused until a score says Haiku failed.

`score` counts the coach's picks. It opens the second page when the first leaves the result open, and exits
`0` when the model passed and `1` otherwise. Give `--picks` twice, in order, once the second page is sorted.

`draw` and `record` are refused while the data-use policy in this checkout does not say that labelled cards
may be sent to test the model. All three print counts and position ids only, never a tag.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Annotated, Final

import typer

from debate_cli.context import CliContext, cli_context, command_name
from debate_cli.exit_codes import ExitCode
from debate_cli.options.budget import MAX_COST_OPTION
from debate_cli.options.landscape_config import landscape_config_dir
from debate_cli.options.model_use import labelled_cards_refusal
from debate_cli.output import CommandFailure, JsonValue
from debate_core.application.landscape_restored_copy import (
    RESTORED_COPY_FLAG,
    restored_copy_refusal,
    unmarked_copy_refusal,
)
from debate_core.application.landscape_role_trial import (
    ROLE_TEST_CAP_USD,
    RoleTest,
    RoleTestDraw,
    RoleTestRecording,
    RoleTestScore,
    SortingModel,
    framework_tags,
)
from debate_core.application.settings import find_repository_root
from debate_core.arguments.landscape.role_test_draw import MOST_FRAMEWORK_AS_IMPACT, Score, Verdict

__all__ = ["draw", "record", "score"]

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
Model = Annotated[SortingModel, typer.Option("--model", help="Haiku first; Sonnet only if Haiku failed.")]


def draw(
    ctx: typer.Context,
    caselist: Annotated[
        list[str],
        typer.Option("--caselist", help="One Policy and one LD caselist; give the option twice."),
    ],
    framework: Annotated[
        Path,
        typer.Option(
            "--framework-tags",
            exists=True,
            dir_okay=False,
            help="The PM's private file of Policy framework tags (v1-e32-t75).",
        ),
    ],
    config_dir: ConfigDir = None,
    restored_copy: RestoredCopy = None,
) -> None:
    """Draw the tests' cards and write the coach's first page, calling nothing."""
    cli = cli_context(ctx)
    test = _test(cli, ctx, config_dir, restored_copy, cap_usd=None, sends=True)
    drawn = asyncio.run(test.draw(caselist, framework_tags(framework.read_text(encoding="utf-8"))))
    cli.output.success(command_name(ctx), draw_summary(drawn), display=_draw_display(drawn))


def record(
    ctx: typer.Context,
    model: Model,
    max_cost: Annotated[
        float,
        typer.Option(
            MAX_COST_OPTION,
            min=0.0,
            max=ROLE_TEST_CAP_USD,
            metavar="USD",
            help="The most every recording may cost together, on both models.",
        ),
    ] = ROLE_TEST_CAP_USD,
    config_dir: ConfigDir = None,
    restored_copy: RestoredCopy = None,
) -> None:
    """Ask one model about every card drawn, for at most $3 over every run."""
    cli = cli_context(ctx)
    test = _test(cli, ctx, config_dir, restored_copy, cap_usd=max_cost, sends=True)
    recorded = asyncio.run(test.record(model))
    cli.output.success(command_name(ctx), recording_summary(recorded), display=_recording_display(recorded))
    if recorded.answered < recorded.cards:
        raise typer.Exit(ExitCode.DOMAIN_FAILURE)


def score(
    ctx: typer.Context,
    model: Model,
    picks: Annotated[
        list[Path],
        typer.Option("--picks", exists=True, dir_okay=False, help="The file a page saved; page 1, then 2."),
    ],
    config_dir: ConfigDir = None,
) -> None:
    """Count the coach's picks against a model's answers, and say whether it passed."""
    cli = cli_context(ctx)
    scored = _test(cli, ctx, config_dir, None, cap_usd=None, sends=False).score(model, picks)
    cli.output.success(command_name(ctx), score_summary(scored), display=_score_display(scored))
    if scored.verdict is not Verdict.PASS:
        raise typer.Exit(ExitCode.DOMAIN_FAILURE)


def _test(
    cli: CliContext,
    ctx: typer.Context,
    config_dir: Path | None,
    restored_copy: Path | None,
    *,
    cap_usd: float | None,
    sends: bool,
) -> RoleTest:
    refusal = labelled_cards_refusal(find_repository_root()) if sends else None
    copy = restored_copy.expanduser().resolve() if restored_copy is not None else None
    if refusal is None and copy is not None:
        reason = restored_copy_refusal(
            copy, data_dir=cli.services.settings.storage.data_dir
        ) or unmarked_copy_refusal(copy)
        if reason is not None:
            refusal = CommandFailure(
                code="RESTORED_COPY_REFUSED",
                message=f"{RESTORED_COPY_FLAG} is refused: {reason}",
                exit_code=ExitCode.USAGE_ERROR,
            )
    if refusal is not None:
        cli.output.failure(refusal, command=command_name(ctx))
        raise typer.Exit(code=refusal.exit_code)
    return cli.services.card_role_test(
        config_dir=landscape_config_dir(config_dir), cap_usd=cap_usd, restored_copy=copy
    )


def draw_summary(drawn: RoleTestDraw) -> dict[str, JsonValue]:
    return {
        "weeks": dict(drawn.weeks),
        "reports": {
            of: {"asked": one.asked, "unlike_tags": one.unlike_tags, "tied_cards": one.tied}
            for of, one in drawn.reports.items()
        },
        "coach_cards": drawn.coach_cards,
        "short_positions": dict(drawn.short),
        "free_cards": dict(drawn.free_cards),
        "framework_by_meaning": drawn.framework_by_meaning,
        "framework_by_words": drawn.framework_by_words,
        "framework_missing": drawn.framework_missing,
        "labelled_cards": drawn.labelled_cards,
        "to_ask": drawn.to_ask,
        "calls": drawn.calls,
        "likely_usd": {model: round(usd, 2) for model, usd in drawn.likely_usd.items()},
        "most_usd": {model: round(usd, 2) for model, usd in drawn.most_usd.items()},
        "cap_usd": ROLE_TEST_CAP_USD,
        "page": str(drawn.page),
    }


def _draw_display(drawn: RoleTestDraw) -> str:
    weeks = ", ".join(f"{of} through {week}" for of, week in drawn.weeks.items())
    short = ", ".join(f"{of} gave {count}" for of, count in drawn.short) or "none"
    free = [f"  {cell}: {count}" for cell, count in drawn.free_cards.items()]
    costs = [
        f"Cost on {model}, estimated: ${drawn.likely_usd[model]:.2f}, and at most ${most:.2f}."
        for model, most in drawn.most_usd.items()
    ]
    return "\n".join(
        [
            f"Drawn from {weeks}.",
            *(
                f"A report on {of} would ask about {one.asked} cards: {one.unlike_tags} have a copy with an "
                f"unlike tag. {one.tied} labelled cards are tied and never asked about."
                for of, one in drawn.reports.items()
            ),
            f"The coach's cards: {drawn.coach_cards}, over two pages.",
            f"Positions with too few cards, the next taking their place: {short}.",
            f"The free test: {sum(drawn.free_cards.values())} labelled cards.",
            *free,
            f"Framework tags found: {drawn.framework_by_meaning} by meaning, "
            f"{drawn.framework_by_words} by words, {drawn.framework_missing} in no card of this week.",
            f"Labelled cards in all: {drawn.labelled_cards}, of the 300 the policy allows.",
            f"Cards to ask about: {drawn.to_ask}, in {drawn.calls} calls.",
            *costs,
            f"The cap over both models: ${ROLE_TEST_CAP_USD:.2f}.",
            f"The coach's page: {drawn.page}",
        ]
    )


def recording_summary(recorded: RoleTestRecording) -> dict[str, JsonValue]:
    return {
        "model": recorded.model.value,
        "cards": recorded.cards,
        "answered": recorded.answered,
        "asked": recorded.asked,
        "refused": recorded.refused,
        "calls": recorded.calls,
        "stopped_by": recorded.stopped_by.value if recorded.stopped_by is not None else None,
    }


def _recording_display(recorded: RoleTestRecording) -> str:
    lines = [
        f"{recorded.model.value}: {recorded.answered} of {recorded.cards} drawn cards have a saved answer.",
        f"Asked {recorded.asked} now ({recorded.calls} model calls), {recorded.refused} refused twice.",
    ]
    if recorded.stopped_by is not None:
        lines.append(f"STOP: {recorded.stopped_by.value}. Tell the PM before running this again.")
    return "\n".join(lines)


def score_summary(scored: RoleTestScore) -> dict[str, JsonValue]:
    return {
        "model": scored.model.value,
        "verdict": scored.verdict.value,
        "pages": [_score_json(one) for one in scored.pages],
        "together": _score_json(scored.together),
        "by_event": {event.value: _score_json(one) for event, one in scored.by_event.items()},
        "events_on": [event.value for event in scored.events_on],
        "framework_by_meaning": scored.framework_by_meaning,
        "framework_called_impact": scored.framework_as_impact,
        "framework_by_words": scored.framework_by_words,
        "by_words_called_impact": scored.by_words_as_impact,
        "free_test": [
            {"kind": kind, "label": label, "called": dict(called)}
            for (kind, label), called in scored.free.items()
        ],
        "second_page": str(scored.second_page) if scored.second_page is not None else None,
    }


def _score_json(one: Score) -> dict[str, JsonValue]:
    return {
        "cards": one.cards,
        "answered": one.answered,
        "right": one.right,
        "percent": round(one.percent, 1),
    }


_VERDICTS: Final = {
    Verdict.PASS: "PASS",
    Verdict.FAIL: "FAIL",
    Verdict.SECOND_PAGE: "NOT SETTLED: sort the second page, then score both files",
}


def _score_display(scored: RoleTestScore) -> str:
    def said(name: str, one: Score) -> str:
        return f"{name}: {one.right} right of {one.answered} answered ({one.percent:.1f}%), of {one.cards}."

    lines = [said(f"Page {number}", one) for number, one in enumerate(scored.pages, start=1)]
    if len(scored.pages) > 1:
        lines.append(said("Both pages", scored.together))
    lines += [said(event.value, one) for event, one in scored.by_event.items()]
    lines += [
        f"Framework tags called an impact: {scored.framework_as_impact} of {scored.framework_by_meaning} by "
        f"meaning (at most {MOST_FRAMEWORK_AS_IMPACT}), {scored.by_words_as_impact} of "
        f"{scored.framework_by_words} by words.",
        "The free test, by what teams call a card and what the model does:",
        *(
            f"  {kind} {label}: " + ", ".join(f"{role} {count}" for role, count in sorted(called.items()))
            for (kind, label), called in scored.free.items()
        ),
        f"{scored.model.value}: {_VERDICTS[scored.verdict]}.",
    ]
    if scored.verdict is Verdict.PASS:
        lines.append(f"Events that may be switched on: {', '.join(scored.events_on) or 'none'}.")
    if scored.second_page is not None:
        lines.append(f"The second page: {scored.second_page}")
    return "\n".join(lines)
