"""`debate-research tub cutting`: the coach's switch for web cuts, and what they cost (`v1-e42-t09`).

::

    debate-research tub cutting status --env prod
    debate-research tub cutting on --env prod --worker-checked
    debate-research tub cutting off --env prod
    debate-research tub cutting usage --env prod
    debate-research tub cutting usage --from 2027-01-04 --to 2027-01-10 --env prod

Every command runs as the environment's `TubAccounts` permission set, as `tub users` does. These commands
never read a cut: they read the switch and the spend figures, so nothing here can show what a student typed.
The set itself may delete a removed account's cuts, and a delete written by hand could return the one it
deletes (ADR-0021).

**`on`** lets the accounts that were given cutting (`tub users cutting`), and the coach, start a cut. It
refuses, and changes nothing, without `--worker-checked`, which says that you read which commit the deployed
cut worker was built from and that it holds what the refusal lists. **`off`** stops new cuts at once, and a
running one before its next article. Neither `off` nor `status` asks for anything.

**`usage`** gives each day's cuts and dollars, for the team and for each account, in Chicago's days. A cut
that is running, that died or that never said what it cost counts at the whole $0.75 it reserved, and the
report says how many do. It also counts the cuts the AI's safety checks **declined**, never why or what was
asked, and the cuts the coach chose to start **past the limit** of their own account (`v1-e42-t18`), also one
that gave its count back. Usernames are looked up as it runs and are kept nowhere; a removed account shows
its id alone. Without a pool id, or when the lookup fails, the figures are printed with ids.

## Exit codes

`0` when it did what it was asked. `1` for a profile this machine's AWS config does not define. `2` for a
date it cannot read, and for `on` without `--worker-checked`. `3` when the SSO session expired, the profile
was refused, or AWS did not answer.
"""

from __future__ import annotations

import shlex
from collections.abc import Mapping
from datetime import date
from typing import Annotated, Final

import typer

from debate_cli.context import cli_context, command_name
from debate_cli.options.tub import EnvironmentOption, PilotEnvironment, ProfileOption
from debate_cli.output import JsonValue, TableSpec
from debate_core.application.budget import BUDGET_MONTH_ZONE, budget_day
from debate_core.application.cut_jobs.usage import AccountUsage, DayUsage

__all__ = ["status", "turn_off", "turn_on", "usage"]

_CHECK_THE_WORKER: Final = (
    "cutting was not turned on, and nothing was changed. Check the deployed cut worker first: "
    "docs/runbooks/cut-worker.md, 'Which commit the deployed worker is from', has the command. Its build "
    "must hold v1-e42-t03, or this switch cannot stop a running cut, and v1-e09-t43, or a card can leave "
    "text out of its middle. In prod, or before any student has cutting, it must also select as v1-e42-t11 "
    "requires, never with card.select 1.1.0. When you have checked it, run:"
)

_MOST_DAYS: Final = 400
"""How long the figures are kept (ADR-0021 (5)), so a longer report could only be empty at one end."""

_DAY: Final = "YYYY-MM-DD"


class InvalidUsageDates(typer.BadParameter):
    """`--from` and `--to` do not name a span of days the report can cover."""


class WorkerNotChecked(typer.BadParameter):
    """`on` was asked for without saying that the deployed worker's build was checked."""


def turn_on(
    ctx: typer.Context,
    environment: EnvironmentOption,
    profile: ProfileOption = None,
    worker_checked: Annotated[
        bool,
        typer.Option(
            "--worker-checked",
            help="Say that you checked which build the deployed cut worker is. Without it nothing changes.",
        ),
    ] = False,
) -> None:
    """Let the accounts that were given cutting start cuts on the tub, once the worker is checked."""
    if not worker_checked:
        named = ["--profile", profile] if profile else []
        again = ["debate-research", "tub", "cutting", "on", "--env", environment.value, *named]
        raise WorkerNotChecked(f"{_CHECK_THE_WORKER} {shlex.join([*again, '--worker-checked'])}")
    _turn(ctx, environment, profile, on=True)


def turn_off(ctx: typer.Context, environment: EnvironmentOption, profile: ProfileOption = None) -> None:
    """Stop every web cut: new ones at once, a running one before its next article."""
    _turn(ctx, environment, profile, on=False)


def status(ctx: typer.Context, environment: EnvironmentOption, profile: ProfileOption = None) -> None:
    """Say whether cutting is on."""
    on = cli_context(ctx).services.tub_cutting_control(environment.value, profile).is_on()
    cli_context(ctx).output.success(
        command_name(ctx),
        {"environment": environment.value, "cutting": _switch(on)},
        display=f"Cutting is {_switch(on)} in {environment.value}.",
    )


def usage(
    ctx: typer.Context,
    environment: EnvironmentOption,
    first: Annotated[
        str | None,
        typer.Option("--from", metavar=_DAY, help="The first day. Default: the 1st of the last day's month."),
    ] = None,
    last: Annotated[
        str | None, typer.Option("--to", metavar=_DAY, help="The last day. Default: today, in Chicago.")
    ] = None,
    pool_id: Annotated[
        str | None,
        typer.Option(
            "--pool-id",
            envvar="TUB_USER_POOL_ID",
            help="The pilot's user pool id, to show usernames. Without it accounts are shown by id.",
        ),
    ] = None,
    profile: ProfileOption = None,
) -> None:
    """What web cuts cost, by day and by account."""
    cli = cli_context(ctx)
    to = _parsed(last, "--to") or budget_day(cli.services.clock()())
    since = _parsed(first, "--from") or to.replace(day=1)
    if not 0 <= (to - since).days < _MOST_DAYS:
        raise InvalidUsageDates(
            f"name a first day and a last day that is not before it, at most {_MOST_DAYS} days in all",
            param_hint="--from",
        )
    used = cli.services.tub_cutting_spend(environment.value, pool_id, profile).usage(since, to)
    names = used.usernames
    if names is None:
        cli.output.note("The usernames were not looked up, so accounts are shown by id.")
    at_full_price = sum(day.at_full_price for day in used.days)
    cost = sum(day.cost_microusd for day in used.days)
    cuts = sum(day.cuts for day in used.days)
    declined = sum(day.declined for day in used.days)
    past_limit = sum(day.past_limit for day in used.days)
    counts = (at_full_price, declined, past_limit)
    cli.output.success(
        command_name(ctx),
        {
            "environment": environment.value,
            "from": since.isoformat(),
            "to": to.isoformat(),
            "zone": BUDGET_MONTH_ZONE.key,
            "usernames_looked_up": names is not None,
            "days": [_day(day, names or {}) for day in used.days],
            "total": {
                "cuts": cuts,
                "cost_usd": _usd(cost),
                "at_full_price": at_full_price,
                "declined": declined,
                "past_limit": past_limit,
            },
        },
        display=TableSpec(
            columns=(
                *("Day", "Username", "Account", "Cuts", "Cost (USD)", "At the full $0.75", "Declined"),
                "Past limit",
            ),
            rows=[
                *(row for day in used.days for row in _rows(day, names or {})),
                ("Total", "", "", str(cuts), _shown(cost), *map(str, counts)),
            ],
            title=f"Web cuts in {environment.value}, {since.isoformat()} to {to.isoformat()}",
            caption=(
                "A cut still running, one that died and one of unknown cost each count at the full $0.75."
                if at_full_price
                else None
            ),
        ),
    )


def _turn(ctx: typer.Context, environment: PilotEnvironment, profile: str | None, *, on: bool) -> None:
    cli_context(ctx).services.tub_cutting_control(environment.value, profile).turn(on=on)
    said = (
        "for you and for the accounts you gave it to."
        if on
        else "No new cut starts, and a running one stops before its next article."
    )
    cli_context(ctx).output.success(
        command_name(ctx),
        {"environment": environment.value, "cutting": _switch(on)},
        display=f"Cutting is {_switch(on)} in {environment.value}{', ' if on else '. '}{said}",
    )


def _switch(on: bool) -> str:
    return "on" if on else "off"


def _parsed(value: str | None, option: str) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError as malformed:
        raise InvalidUsageDates(
            f"{value!r} is not a date; write it as {_DAY}", param_hint=option
        ) from malformed


def _day(day: DayUsage, names: Mapping[str, str]) -> dict[str, JsonValue]:
    return {
        "day": day.day.isoformat(),
        **_figures(day),
        "accounts": [
            {"account": who.account, "username": names.get(who.account), **_figures(who)}
            for who in day.accounts
        ],
    }


def _figures(used: DayUsage | AccountUsage) -> dict[str, JsonValue]:
    return {
        "cuts": used.cuts,
        "cost_usd": _usd(used.cost_microusd),
        "at_full_price": used.at_full_price,
        "declined": used.declined,
        "past_limit": used.past_limit,
    }


def _rows(day: DayUsage, names: Mapping[str, str]) -> list[tuple[str, ...]]:
    def row(username: str, account: str, used: DayUsage | AccountUsage) -> tuple[str, ...]:
        counts = (used.at_full_price, used.declined, used.past_limit)
        figures = (str(used.cuts), _shown(used.cost_microusd), *map(str, counts))
        return day.day.isoformat(), username, account, *figures

    accounts = [row(names.get(who.account, "-"), who.account, who) for who in day.accounts]
    return [row("The team", "", day), *accounts]


def _usd(microusd: int) -> float:
    return microusd / 1_000_000


def _shown(microusd: int) -> str:
    return f"{_usd(microusd):.4f}"
