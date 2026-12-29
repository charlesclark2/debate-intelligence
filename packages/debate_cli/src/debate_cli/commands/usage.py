"""`debate-research usage`: a day's model calls and cost, or the platform's month so far (v1-e05-t07).

::

    debate-research usage                      # today, on this machine's local date
    debate-research usage --date 2026-09-17
    debate-research --json usage --date 2026-09-17

One row per prompt and model: the calls, the input and output tokens and the estimated cost, then a
total. It reads `<data_dir>/usage/<date>.jsonl`, which every real model call made in record or live
mode appends to; replayed and fake calls cost nothing and are not there. A call to a model with no
price in `config/model_pricing.yaml` has no cost, and is counted as unpriced rather than as free.
Embedding and rerank calls run no prompt, and show as `-`.

Under the day's total, the limits the budget guard holds calls to (v1-e05-t15, v1-e05-t22): the
day's backstop, the calendar month's spend in America/Chicago, the month the budget counts, the
monthly limit, and what the month had accrued by the end of the date shown (the monthly limit x d / N
on day d of an N-day month). The month is the one the date is in, or without `--date` the one it is
now in Chicago; its spend is every record whose own time falls in it, as the guard adds it up. For
today, and only today, each limit is followed by what remains of it, never less than nothing: on
another date the month's spend includes days after it, so a remainder would mislead, and `--json`
gives `null`. An unset limit shows as `none`.

**`usage --month` is another report** (`v1-e05-t27`): the calendar month so far for the whole platform, dev
and prod together, against the coach's $400. :mod:`debate_core.application.month_spending` reads it and
:mod:`debate_cli.presenters.month_spending_presenter` shows it::

    debate-research usage --month              # the usage logs on this machine, and web cuts
    debate-research usage --month --aws        # with hosting, from Cost Explorer ($0.02)

The records and their summary are `debate_core.integrations.models.usage`'s; this is the rendering.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Final

import typer

from debate_cli.context import cli_context, command_name
from debate_cli.output import JsonValue, TableSpec
from debate_cli.presenters.month_spending_presenter import (
    LimitOverride,
    month_payload,
    month_text,
    month_warning,
)
from debate_core.application.budget import (
    BUDGET_MONTH_ZONE,
    CalendarMonth,
    budget_day,
    local_day,
    month_to_date_allowance,
)
from debate_core.application.month_spending import (
    ENVIRONMENTS,
    command_line_day_usd,
    command_line_share_usd,
)
from debate_core.application.settings import Settings

__all__ = ["usage"]

BILL_PROFILE: Final = "debate-dev"
"""The profile `--aws` signs with: the operator's everyday one, which may already read Cost Explorer."""

NO_PROMPT: Final = "-"
"""What the prompt column says for an embedding or rerank call, which runs no prompt."""

NO_LIMIT: Final = "none"
"""What the cost column says for a limit that is not set."""


class InvalidUsageDate(typer.BadParameter):
    """`--date` is not a calendar date written YYYY-MM-DD."""

    def __init__(self, value: str) -> None:
        super().__init__(f"{value!r} is not a date; write it as YYYY-MM-DD", param_hint="--date")


def usage(
    ctx: typer.Context,
    day: Annotated[
        str | None,
        typer.Option("--date", metavar="YYYY-MM-DD", help="The local day to summarize. Default: today."),
    ] = None,
    month_so_far: Annotated[
        bool,
        typer.Option(
            "--month", help="Show the platform's whole month so far instead, against its $400: see above."
        ),
    ] = False,
    aws: Annotated[
        bool,
        typer.Option(
            "--aws", help="With --month: read hosting from the AWS bill. Two requests, $0.02, and a sign-in."
        ),
    ] = False,
    aws_profile: Annotated[
        str | None,
        typer.Option(
            "--aws-profile",
            metavar="NAME",
            help=f"With --aws: the AWS profile that reads the bill. Default: {BILL_PROFILE}.",
        ),
    ] = None,
) -> None:
    """Show one day's model calls, tokens and estimated cost, by prompt and model.

    With --month, show the calendar month so far for the whole platform against its $400: dev's and prod's
    models, web cuts, and with --aws, hosting. The last $11 of the $400 belongs to no part shown: it is kept
    for web cuts that cost more than their limit. It warns at 75% and 90%. A part that cannot be read says
    so, and the total is then marked incomplete.

    What --month cannot see: Claude API charges are on no AWS bill or alarm, so theirs is our own estimate
    and the Claude Console holds the real figure. A usage log belongs to one machine, so calls from a second
    computer or another data folder are missing. A limit set for one command, such as
    DEBATE_MODELS__BUDGET_USD_MONTHLY, can take the total past $400; any that is set now is shown. AWS's
    figures can be a day late and use UTC months, where ours use Chicago's. Subscriptions, the domain, the
    newsletter service and anything else paid outside AWS and the Console are not counted.
    """
    if _wants_the_month(day, month_so_far, aws, aws_profile):
        _show_month(ctx, (aws_profile or BILL_PROFILE) if aws else None)
        return
    cli = cli_context(ctx)
    services = cli.services
    log = services.usage_log()
    now = services.clock()()
    today = local_day(now, log.local_zone)
    wanted = _parse_day(day) if day is not None else today
    month = CalendarMonth.containing(wanted) if day is not None else CalendarMonth.of(now)
    accrued_through = wanted if day is not None else budget_day(now)
    summary = log.summary(wanted)
    month_usage = log.month_usage(month)
    daily_limit = services.settings.models.budget_usd_daily
    monthly_limit = services.settings.models.budget_usd_monthly
    accrued = None if monthly_limit is None else month_to_date_allowance(monthly_limit, accrued_through)
    is_today = wanted == today
    daily_remaining = _remaining(daily_limit, summary.estimated_cost_usd) if is_today else None
    monthly_remaining = _remaining(monthly_limit, month_usage.estimated_cost_usd) if is_today else None
    accrued_remaining = _remaining(accrued, month_usage.estimated_cost_usd) if is_today else None
    groups: list[JsonValue] = [
        {
            "prompt_id": group.prompt_id,
            "model_id": group.model_id,
            "calls": group.calls,
            "input_tokens": group.input_tokens,
            "output_tokens": group.output_tokens,
            "estimated_cost_usd": group.estimated_cost_usd,
            "unpriced_calls": group.unpriced_calls,
        }
        for group in summary.groups
    ]
    payload: dict[str, JsonValue] = {
        "date": wanted.isoformat(),
        "groups": groups,
        "totals": {
            "calls": summary.calls,
            "input_tokens": summary.input_tokens,
            "output_tokens": summary.output_tokens,
            "estimated_cost_usd": summary.estimated_cost_usd,
            "unpriced_calls": summary.unpriced_calls,
        },
        "month": {
            "month": month.isoformat(),
            "zone": BUDGET_MONTH_ZONE.key,
            "calls": month_usage.calls,
            "input_tokens": month_usage.input_tokens,
            "output_tokens": month_usage.output_tokens,
            "estimated_cost_usd": month_usage.estimated_cost_usd,
            "unpriced_calls": month_usage.unpriced_calls,
        },
        "limits": {
            "daily_usd": daily_limit,
            "monthly_usd": monthly_limit,
            "accrued_usd": accrued,
            "accrued_through": accrued_through.isoformat(),
            "daily_remaining_usd": daily_remaining,
            "monthly_remaining_usd": monthly_remaining,
            "accrued_remaining_usd": accrued_remaining,
        },
    }
    rows = [
        [
            group.prompt_id or NO_PROMPT,
            group.model_id,
            str(group.calls),
            str(group.input_tokens),
            str(group.output_tokens),
            _cost(group.estimated_cost_usd, group.unpriced_calls),
        ]
        for group in summary.groups
    ]
    rows.extend(
        [
            [
                "Total",
                "",
                str(summary.calls),
                str(summary.input_tokens),
                str(summary.output_tokens),
                _cost(summary.estimated_cost_usd, summary.unpriced_calls),
            ],
            ["Daily backstop", "", "", "", "", _limit(daily_limit)],
            *_remaining_row("Daily backstop remaining", daily_remaining, daily_limit, is_today),
            [
                f"Month {month.isoformat()} ({BUDGET_MONTH_ZONE.key})",
                "",
                str(month_usage.calls),
                str(month_usage.input_tokens),
                str(month_usage.output_tokens),
                _cost(month_usage.estimated_cost_usd, month_usage.unpriced_calls),
            ],
            ["Monthly limit", "", "", "", "", _limit(monthly_limit)],
            *_remaining_row("Monthly limit remaining", monthly_remaining, monthly_limit, is_today),
            [
                f"Accrued by {accrued_through.isoformat()} "
                f"(day {accrued_through.day} of {CalendarMonth.containing(accrued_through).days})",
                "",
                "",
                "",
                "",
                _limit(accrued),
            ],
            *_remaining_row("Accrued remaining", accrued_remaining, accrued, is_today),
        ]
    )
    cli.output.success(
        command_name(ctx),
        payload,
        display=TableSpec(
            columns=("Prompt", "Model", "Calls", "Input tokens", "Output tokens", "Estimated cost (USD)"),
            rows=rows,
            title=f"Model usage on {wanted.isoformat()}",
            caption=_caption(summary.calls, summary.unpriced_calls),
        ),
    )


def _wants_the_month(day: str | None, month: bool, aws: bool, aws_profile: str | None) -> bool:
    """Whether `--month` was asked for, refusing the options that do not go together."""
    if month and day is not None:
        raise typer.BadParameter(
            "--month is always the month so far, so it takes no --date", param_hint="--date"
        )
    if aws and not month:
        raise typer.BadParameter("--aws goes with --month", param_hint="--aws")
    if aws_profile is not None and not aws:
        raise typer.BadParameter("--aws-profile goes with --month --aws", param_hint="--aws-profile")
    return month


def _show_month(ctx: typer.Context, aws_profile: str | None) -> None:
    cli = cli_context(ctx)
    spending = cli.services.month_spending(aws_profile).so_far()
    overrides = _overrides(cli.services.settings)
    cli.output.success(
        command_name(ctx), month_payload(spending, overrides), display=month_text(spending, overrides)
    )
    warning = month_warning(spending)
    if warning is not None:
        cli.output.note(warning)


def _overrides(settings: Settings) -> list[LimitOverride]:
    """The day's and the month's limits, when something other than the environment's profile set them."""
    environment = settings.environment.value
    ours = environment in ENVIRONMENTS
    figures = (
        ("models.budget_usd_daily", settings.models.budget_usd_daily, command_line_day_usd),
        ("models.budget_usd_monthly", settings.models.budget_usd_monthly, command_line_share_usd),
    )
    sources = settings.field_sources
    return [
        LimitOverride(setting, value, sources[setting], normally(environment) if ours else None)
        for setting, value, normally in figures
        if not sources[setting].startswith(("profile:", "built-in:", "default"))
    ]


def _parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value.strip())
    except ValueError as malformed:
        raise InvalidUsageDate(value) from malformed


def _cost(usd: float, unpriced_calls: int) -> str:
    """The priced calls' cost, and how many calls had no price, which it does not include."""
    cost = f"{usd:.4f}"
    return f"{cost} (+{unpriced_calls} unpriced)" if unpriced_calls else cost


def _limit(usd: float | None) -> str:
    return NO_LIMIT if usd is None else f"{usd:.4f}"


def _remaining(limit_usd: float | None, spent_usd: float) -> float | None:
    """What is left of a limit after `spent_usd`, never less than nothing; `None` with no limit."""
    return None if limit_usd is None else max(0.0, limit_usd - spent_usd)


def _remaining_row(
    label: str, remaining_usd: float | None, limit_usd: float | None, is_today: bool
) -> list[list[str]]:
    """A row for what remains of a limit, shown for today only; `none` when the limit is unset."""
    if not is_today:
        return []
    return [[label, "", "", "", "", NO_LIMIT if limit_usd is None else _limit(remaining_usd)]]


def _caption(calls: int, unpriced_calls: int) -> str | None:
    if calls == 0:
        return "No real model call was recorded on this day. Replayed and fake calls are never recorded."
    if unpriced_calls:
        return (
            f"{unpriced_calls} call(s) went to a model with no price in config/model_pricing.yaml; "
            "their cost is unknown and not in the totals."
        )
    return None
