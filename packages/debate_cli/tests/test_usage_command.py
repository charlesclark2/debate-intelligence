"""`debate-research usage` and the `--max-cost` option helper (v1-e05-t07-usage-telemetry, ac4).

Through Typer's `CliRunner` against the real application, in a `test` environment whose data
directory is the test's own. The day's usage log is written by hand below, line by line, and every
expected group and total is added up by hand from those lines. The month's spend and the limits
beside the day's are v1-e05-t15's (ac3); the month-to-date allowance, the backstop and what remains
under each, v1-e05-t22's. Every allowance and remainder is worked by hand beside it.

`usage --month` (v1-e05-t27 ac4) runs as dev in a home folder of its own, over hand-written logs, tallies and
bill; and a command that makes a paid call warns near its month's limit (ac5).
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
import typer
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.context import cli_context, command_name
from debate_cli.exit_codes import ExitCode
from debate_cli.options.budget import MaxCost, with_max_cost
from debate_core.application.budget import BudgetLimits
from debate_core.application.cut_jobs.spending import Tally
from debate_core.application.errors import NotFound, StoreCredentialsExpired
from debate_core.application.month_spending import AwsBill
from debate_core.application.settings import Settings, load_settings
from debate_core.integrations.models.factory import budget_limits
from debate_core.integrations.models.usage import UsageLog, UsageRecord
from debate_core.testing.fakes.clock_and_ids import FixedClock

runner = CliRunner()

CHICAGO = ZoneInfo("America/Chicago")
LATE_EVENING = datetime(2026, 9, 18, 3, 30, tzinfo=UTC)
"""22:30 on 2026-09-17 in Chicago: "today" for a command run then."""

DAY_LINES: list[dict[str, Any]] = [
    {
        "run_id": "r1",
        "prompt_id": "landscape.classify-position",
        "prompt_version": "1.0.0",
        "model_id": "test.haiku",
        "attempt": 1,
        "input_tokens": 1200,
        "output_tokens": 300,
        "latency_ms": 900.0,
        "estimated_cost_usd": 0.0027,
        "recorded_at": "2026-09-17T15:00:00Z",
    },
    {
        "run_id": "r1",
        "prompt_id": "model.repair",
        "prompt_version": "1.0.0",
        "model_id": "test.haiku",
        "attempt": 2,
        "input_tokens": 1500,
        "output_tokens": 200,
        "latency_ms": 950.0,
        "estimated_cost_usd": 0.0025,
        "recorded_at": "2026-09-17T15:00:01Z",
    },
    {
        "run_id": "r2",
        "prompt_id": "landscape.classify-position",
        "prompt_version": "1.0.0",
        "model_id": "test.haiku",
        "attempt": 1,
        "input_tokens": 800,
        "output_tokens": 100,
        "latency_ms": 700.0,
        "estimated_cost_usd": 0.0013,
        "recorded_at": "2026-09-17T16:00:00Z",
    },
    {
        "run_id": "r2",
        "prompt_id": "landscape.classify-position",
        "prompt_version": "1.0.0",
        "model_id": "anthropic.claude-sonnet-5-5",
        "attempt": 1,
        "input_tokens": 1000,
        "output_tokens": 50,
        "latency_ms": 1200.0,
        "estimated_cost_usd": None,
        "recorded_at": "2026-09-17T16:00:01Z",
    },
    {
        "run_id": "r2",
        "prompt_id": None,
        "prompt_version": None,
        "model_id": "amazon.titan-embed-text-v2:0",
        "attempt": 1,
        "input_tokens": 400,
        "output_tokens": None,
        "latency_ms": 80.0,
        "estimated_cost_usd": 8e-05,
        "recorded_at": "2026-09-17T16:00:02Z",
    },
]
DAY_FILE = "".join(json.dumps(line) + "\n" for line in DAY_LINES)
"""Five calls on 2026-09-17: three to test.haiku (one a repair), one to an unpriced model, one embedding."""

EXPECTED_GROUPS = [
    # Sorted by prompt id, the embedding's none first, then by model id.
    {
        "prompt_id": None,
        "model_id": "amazon.titan-embed-text-v2:0",
        "calls": 1,
        "input_tokens": 400,
        "output_tokens": 0,
        "estimated_cost_usd": 0.00008,
        "unpriced_calls": 0,
    },
    {
        "prompt_id": "landscape.classify-position",
        "model_id": "anthropic.claude-sonnet-5-5",
        "calls": 1,
        "input_tokens": 1000,
        "output_tokens": 50,
        "estimated_cost_usd": 0.0,
        "unpriced_calls": 1,
    },
    {
        # 1200 + 800 input, 300 + 100 output, $0.0027 + $0.0013.
        "prompt_id": "landscape.classify-position",
        "model_id": "test.haiku",
        "calls": 2,
        "input_tokens": 2000,
        "output_tokens": 400,
        "estimated_cost_usd": 0.004,
        "unpriced_calls": 0,
    },
    {
        "prompt_id": "model.repair",
        "model_id": "test.haiku",
        "calls": 1,
        "input_tokens": 1500,
        "output_tokens": 200,
        "estimated_cost_usd": 0.0025,
        "unpriced_calls": 0,
    },
]

EXPECTED_TOTALS = {
    # 400 + 1000 + 2000 + 1500 input; 0 + 50 + 400 + 200 output; $0.00008 + $0.004 + $0.0025 priced.
    "calls": 5,
    "input_tokens": 4900,
    "output_tokens": 650,
    "estimated_cost_usd": 0.00658,
    "unpriced_calls": 1,
}


def month_line(cost: float, input_tokens: int, output_tokens: int, recorded_at: str) -> str:
    return (
        json.dumps(
            {
                "run_id": "r0",
                "prompt_id": "landscape.classify-position",
                "prompt_version": "1.0.0",
                "model_id": "test.haiku",
                "attempt": 1,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "latency_ms": 500.0,
                "estimated_cost_usd": cost,
                "recorded_at": recorded_at,
            }
        )
        + "\n"
    )


MONTH_FILES = {
    # 10:00 CDT on 2 September.
    "2026-09-02.jsonl": month_line(0.01, 100, 10, "2026-09-02T15:00:00Z"),
    # 22:00 CDT on 30 September, filed under 1 October as a machine in UTC files it: September's.
    "2026-10-01.jsonl": month_line(0.02, 200, 20, "2026-10-01T03:00:00Z"),
    # 23:00 CDT on 31 August, filed under 1 September by the same machine: not September's.
    "2026-09-01.jsonl": month_line(0.04, 300, 30, "2026-09-01T04:00:00Z"),
}
"""Three more calls around September 2026, each placed in its month by its own time in Chicago."""

EXPECTED_SEPTEMBER = {
    # The day's five calls, and 2 and 30 September's: 4900 + 100 + 200 input, 650 + 10 + 20 output,
    # $0.00658 + $0.01 + $0.02, and the day's one unpriced call. 31 August's $0.04 is not in it.
    "month": "2026-09",
    "zone": "America/Chicago",
    "calls": 7,
    "input_tokens": 5200,
    "output_tokens": 680,
    "estimated_cost_usd": 0.03658,
    "unpriced_calls": 1,
}


@pytest.fixture
def data_dir(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """A `test` environment with its own data directory, read in Chicago at 22:30 on 2026-09-17."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    data = tmp_path / "data"
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(data))
    monkeypatch.setattr(ServiceContainer, "clock", lambda self: FixedClock(LATE_EVENING).now)
    monkeypatch.setattr(
        ServiceContainer,
        "usage_log",
        lambda self: UsageLog.for_data_dir(self.settings.storage.data_dir, local_zone=CHICAGO),
    )
    yield data


def write_day(data_dir: Path, name: str = "2026-09-17.jsonl", text: str = DAY_FILE) -> None:
    usage = data_dir / "usage"
    usage.mkdir(parents=True, exist_ok=True)
    (usage / name).write_text(text, encoding="utf-8")


def write_month(data_dir: Path) -> None:
    write_day(data_dir)
    for name, text in MONTH_FILES.items():
        write_day(data_dir, name, text)


def with_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    """Round figures, not a profile's: a $10 backstop on the day and $100 a month."""
    monkeypatch.setenv("DEBATE_MODELS__BUDGET_USD_DAILY", "10.0")
    monkeypatch.setenv("DEBATE_MODELS__BUDGET_USD_MONTHLY", "100.0")


def invoke(*arguments: str) -> Result:
    return runner.invoke(create_app(), list(arguments), env={"COLUMNS": "200"})


def as_json(*arguments: str) -> dict[str, Any]:
    result = invoke("--json", *arguments)
    assert result.exit_code == 0, result.output
    [line] = [line for line in result.stdout.splitlines() if line.strip()]
    envelope: dict[str, Any] = json.loads(line)
    return envelope["data"]


def approximately(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row | {"estimated_cost_usd": pytest.approx(row["estimated_cost_usd"])} for row in rows]


# ---------------------------------------------------------------------------------------------
# usage
# ---------------------------------------------------------------------------------------------


def test_usage_json_groups_a_days_calls_tokens_and_cost_by_prompt_and_model(data_dir: Path) -> None:
    write_day(data_dir)

    data = as_json("usage", "--date", "2026-09-17")

    assert data["date"] == "2026-09-17"
    assert data["groups"] == approximately(EXPECTED_GROUPS)
    assert data["totals"] == approximately([EXPECTED_TOTALS])[0]


def test_usage_table_shows_the_same_groups_and_a_total(data_dir: Path) -> None:
    write_day(data_dir)

    result = invoke("usage", "--date", "2026-09-17")

    assert result.exit_code == 0, result.output
    rows = [" ".join(line.replace("│", " ").split()) for line in result.output.splitlines()]
    assert "- amazon.titan-embed-text-v2:0 1 400 0 0.0001" in rows
    assert "landscape.classify-position anthropic.claude-sonnet-5-5 1 1000 50 0.0000 (+1 unpriced)" in rows
    assert "landscape.classify-position test.haiku 2 2000 400 0.0040" in rows
    assert "model.repair test.haiku 1 1500 200 0.0025" in rows
    assert "Total 5 4900 650 0.0066 (+1 unpriced)" in rows
    assert "Model usage on 2026-09-17" in result.output
    assert "not in the totals" in " ".join(result.output.split())


TODAY_S_LIMITS = {
    # 22:30 on 17 September in Chicago, day 17 of 30: $100 x 17/30 = $56.666667 accrued.
    "daily_usd": 10.0,
    "monthly_usd": 100.0,
    "accrued_usd": pytest.approx(56.6666666667),
    "accrued_through": "2026-09-17",
    # $10 - the day's $0.00658; $100 - the month's $0.03658; $56.666667 - $0.03658.
    "daily_remaining_usd": pytest.approx(9.99342),
    "monthly_remaining_usd": pytest.approx(99.96342),
    "accrued_remaining_usd": pytest.approx(56.6300866667),
}


def test_usage_json_shows_the_month_s_spend_the_limits_and_what_remains_today(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_limits(monkeypatch)
    write_month(data_dir)

    data = as_json("usage", "--date", "2026-09-17")

    assert data["totals"] == approximately([EXPECTED_TOTALS])[0]
    assert data["month"] == approximately([EXPECTED_SEPTEMBER])[0]
    assert data["limits"] == TODAY_S_LIMITS


def test_usage_without_a_date_shows_the_same_limits_as_today_s_date(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_limits(monkeypatch)
    write_month(data_dir)

    assert as_json("usage")["limits"] == TODAY_S_LIMITS


def test_usage_table_shows_the_limits_and_what_remains_today_under_the_day_s_total(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_limits(monkeypatch)
    write_month(data_dir)

    result = invoke("usage", "--date", "2026-09-17")

    assert result.exit_code == 0, result.output
    rows = [" ".join(line.replace("│", " ").split()) for line in result.output.splitlines()]
    labels = [row.split(" ")[0] for row in rows if row]
    assert "Total 5 4900 650 0.0066 (+1 unpriced)" in rows
    assert "Daily backstop 10.0000" in rows
    assert "Daily backstop remaining 9.9934" in rows
    assert "Month 2026-09 (America/Chicago) 7 5200 680 0.0366 (+1 unpriced)" in rows
    assert "Monthly limit 100.0000" in rows
    assert "Monthly limit remaining 99.9634" in rows
    assert "Accrued by 2026-09-17 (day 17 of 30) 56.6667" in rows
    assert "Accrued remaining 56.6301" in rows
    # Under the day's total, in that order.
    assert labels.index("Total") < labels.index("Daily") < labels.index("Month") < labels.index("Accrued")


def test_usage_of_a_past_day_shows_the_allowance_at_its_end_and_no_remainder(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """2 September: $100 x 2/30 = $6.666667 had accrued by its end. What remains is today's alone."""
    with_limits(monkeypatch)
    write_month(data_dir)

    data = as_json("usage", "--date", "2026-09-02")
    result = invoke("usage", "--date", "2026-09-02")

    assert data["limits"] == {
        "daily_usd": 10.0,
        "monthly_usd": 100.0,
        "accrued_usd": pytest.approx(6.6666666667),
        "accrued_through": "2026-09-02",
        "daily_remaining_usd": None,
        "monthly_remaining_usd": None,
        "accrued_remaining_usd": None,
    }
    rows = [" ".join(line.replace("│", " ").split()) for line in result.output.splitlines()]
    assert "Accrued by 2026-09-02 (day 2 of 30) 6.6667" in rows
    assert not [row for row in rows if "remaining" in row]


def test_usage_of_the_last_day_of_a_31_day_month_has_accrued_the_whole_month(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_limits(monkeypatch)

    data = as_json("usage", "--date", "2026-10-31")

    assert (data["limits"]["accrued_usd"], data["limits"]["accrued_through"]) == (100.0, "2026-10-31")


def test_usage_without_a_date_shows_this_month_in_chicago(data_dir: Path) -> None:
    write_month(data_dir)

    data = as_json("usage")

    assert data["month"] == approximately([EXPECTED_SEPTEMBER])[0]


def test_usage_shows_an_unset_limit_as_none(data_dir: Path) -> None:
    """The test profile sets the day's limit to $0 and leaves the month's unset: nothing accrues."""
    write_day(data_dir)

    result = invoke("usage", "--date", "2026-09-17")

    rows = [" ".join(line.replace("│", " ").split()) for line in result.output.splitlines()]
    assert "Daily backstop 0.0000" in rows
    # $0 - $0.00658 spent: nothing remains, never less than nothing.
    assert "Daily backstop remaining 0.0000" in rows
    assert "Monthly limit none" in rows
    assert "Monthly limit remaining none" in rows
    assert "Accrued by 2026-09-17 (day 17 of 30) none" in rows
    assert "Accrued remaining none" in rows
    assert as_json("usage", "--date", "2026-09-17")["limits"] == {
        "daily_usd": 0.0,
        "monthly_usd": None,
        "accrued_usd": None,
        "accrued_through": "2026-09-17",
        "daily_remaining_usd": 0.0,
        "monthly_remaining_usd": None,
        "accrued_remaining_usd": None,
    }


def test_usage_without_a_date_reads_today_on_the_local_clock(data_dir: Path) -> None:
    """At 22:30 on the 17th in Chicago it is the 18th in UTC; today is the 17th."""
    write_day(data_dir)
    write_day(data_dir, "2026-09-18.jsonl", "")

    data = as_json("usage")

    assert data["date"] == "2026-09-17"
    assert data["totals"]["calls"] == 5


def test_usage_of_a_day_with_no_calls_says_so(data_dir: Path) -> None:
    result = invoke("usage", "--date", "2026-09-16")

    assert result.exit_code == 0, result.output
    assert "No real model call was recorded on this day" in " ".join(result.output.split())
    assert as_json("usage", "--date", "2026-09-16") == {
        "date": "2026-09-16",
        "groups": [],
        "totals": {
            "calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "estimated_cost_usd": 0.0,
            "unpriced_calls": 0,
        },
        "month": {
            "month": "2026-09",
            "zone": "America/Chicago",
            "calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "estimated_cost_usd": 0.0,
            "unpriced_calls": 0,
        },
        "limits": {
            "daily_usd": 0.0,
            "monthly_usd": None,
            "accrued_usd": None,
            "accrued_through": "2026-09-16",
            "daily_remaining_usd": None,
            "monthly_remaining_usd": None,
            "accrued_remaining_usd": None,
        },
    }


@pytest.mark.parametrize("value", ["17-09-2026", "2026-09-31", "yesterday"])
def test_usage_refuses_a_date_that_is_not_one(value: str, data_dir: Path) -> None:
    result = invoke("usage", "--date", value)

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert "YYYY-MM-DD" in result.output


def test_usage_help_says_what_it_shows() -> None:
    result = invoke("usage", "--help")

    assert result.exit_code == 0
    assert "--date" in result.output
    assert "tokens and estimated cost" in " ".join(result.output.split())


# ---------------------------------------------------------------------------------------------
# --max-cost
# ---------------------------------------------------------------------------------------------


def probe_app(settings: Settings, seen: list[float | None]) -> typer.Typer:
    """A one-command app adopting `--max-cost` as the helper's docstring says a command does."""
    app = typer.Typer()

    @app.command()
    def classify(max_cost: MaxCost = None) -> None:  # pyright: ignore[reportUnusedFunction]
        seen.append(with_max_cost(settings, max_cost).models.budget_usd_per_run)

    return app


@pytest.fixture
def settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    return load_settings(
        environment="test", overrides={"models": {"budget_usd_per_run": 1.5}}, env_file=tmp_path / "no.env"
    )


def test_max_cost_sets_the_per_run_limit_for_the_one_command(settings: Settings) -> None:
    seen: list[float | None] = []

    result = runner.invoke(probe_app(settings, seen), ["--max-cost", "0.05"])

    assert result.exit_code == 0, result.output
    assert seen == [0.05]
    assert settings.models.budget_usd_per_run == 1.5


def test_max_cost_left_out_keeps_the_settings_limit(settings: Settings) -> None:
    seen: list[float | None] = []

    runner.invoke(probe_app(settings, seen), [])

    assert seen == [1.5]


def test_max_cost_below_zero_is_a_usage_error(settings: Settings) -> None:
    seen: list[float | None] = []

    result = runner.invoke(probe_app(settings, seen), ["--max-cost", "-0.01"])

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert seen == []


def test_max_cost_is_the_limit_the_router_s_budget_guard_is_built_with(settings: Settings) -> None:
    limited = with_max_cost(settings, 0.05)

    assert budget_limits(limited) == BudgetLimits(
        per_run_usd=0.05,
        per_day_usd=settings.models.budget_usd_daily,
        per_month_usd=settings.models.budget_usd_monthly,
    )


def test_the_router_s_budget_guard_is_built_with_the_monthly_limit(settings: Settings) -> None:
    monthly = settings.model_copy(
        update={"models": settings.models.model_copy(update={"budget_usd_monthly": 50.0})}
    )

    assert budget_limits(monthly).per_month_usd == 50.0


# ---------------------------------------------------------------------------------------------
# usage --month: the whole platform's month so far (v1-e05-t27)
# ---------------------------------------------------------------------------------------------


class HandTallies:
    """One environment's web cuts: so many microdollars on 2 September, and nothing on any other day."""

    def __init__(self, microusd: int, anthropics: int = 0) -> None:
        self._spent = Tally(committed_microusd=microusd, anthropic_microusd=anthropics)

    def account_day(self, account: str, day: date) -> Tally:
        raise AssertionError("the month is the team's")

    def team_day(self, day: date) -> tuple[Tally, frozenset[str]]:
        return self._spent if day == date(2026, 9, 2) else Tally(), frozenset()


class HandBill:
    def bill(self, first: date, end: date) -> AwsBill:
        return AwsBill(
            models_usd=70.0,
            hosting_tagged_usd=12.0,
            hosting_fargate_usd=3.0,
            others=(("Amazon DynamoDB", 5.0),),
        )


def cost_line(model_id: str, cost: float, recorded_at: str = "2026-09-02T15:00:00Z") -> str:
    line = DAY_LINES[0] | {"model_id": model_id, "estimated_cost_usd": cost, "recorded_at": recorded_at}
    return json.dumps(line) + "\n"


@pytest.fixture
def dev_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """The dev environment in a home folder of its own, on 17 September in Chicago: dev's log has $40 on
    Bedrock and $60 on the Claude API, prod's $20, web cuts cost $0.50 and $3.50."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("DEBATE_ENV", "dev")
    monkeypatch.chdir(tmp_path)
    write_day(
        home / ".debate-research" / "dev",
        "2026-09-02.jsonl",
        cost_line("anthropic.claude-sonnet-4-6", 40.0) + cost_line("claude-sonnet-5-5", 60.0),
    )
    write_day(
        home / ".debate-research" / "prod",
        "2026-09-02.jsonl",
        # August's $9 in the same file is not September's.
        cost_line("amazon.titan-embed-text-v2:0", 20.0)
        + cost_line("claude-sonnet-5-5", 9.0, "2026-09-01T04:00:00Z"),
    )
    monkeypatch.setattr(ServiceContainer, "clock", lambda self: FixedClock(LATE_EVENING).now)
    monkeypatch.setattr(
        ServiceContainer,
        "_tub_cut_jobs",
        lambda self, environment, profile: HandTallies({"dev": 500_000, "prod": 3_500_000}[environment]),
    )
    monkeypatch.setattr(ServiceContainer, "aws_bill", lambda self, aws_profile: HandBill())
    return home / ".debate-research"


def test_usage_month_shows_every_part_against_its_share_and_the_total_against_400(dev_home: Path) -> None:
    result = invoke("usage", "--month", "--aws")

    assert result.exit_code == 0, result.output
    rows = [" ".join(line.split()) for line in result.stdout.splitlines()]
    # 100 + 20 + 4 web + 15 hosting, and 6 of AWS's 70 for models that the 40 + 20 + 4 logged is short of.
    for row in (
        "Dev, command line 100.00 229.00",
        "Bedrock 40.00",
        "Claude API, our estimate 60.00",
        "Prod, command line 20.00 70.00",
        "Web cuts, dev 0.50 10.00",
        "Web cuts, prod 3.50 30.00",
        "AWS hosting 15.00 50.00",
        "Tagged as ours 12.00",
        "Fargate, matched and not proved 3.00",
        "AWS model charges above what we logged 6.00",
        "Total 145.00 400.00 36%",
        "Amazon DynamoDB 5.00",
    ):
        assert row in rows
    assert "another project using ARM Fargate" in result.stdout
    assert "Override" not in result.stdout
    assert result.stderr == ""


def test_usage_month_shows_anthropics_part_of_the_web_cuts_on_its_own_line(
    dev_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        ServiceContainer,
        "_tub_cut_jobs",
        lambda self, environment, profile: HandTallies(3_500_000, {"dev": 0, "prod": 3_000_000}[environment]),
    )

    text = invoke("usage", "--month", "--aws").stdout
    data = as_json("usage", "--month")

    rows = [" ".join(line.split()) for line in text.splitlines()]
    place = rows.index("Web cuts, prod 3.50 30.00")
    assert rows[place + 1] == "Claude API, our estimate 3.00"
    assert rows[rows.index("Web cuts, dev 3.50 10.00") + 1] == rows[place], "nothing of Anthropic's, no line"
    assert "we logged 64.00 on Bedrock, web cuts on Bedrock included" in " ".join(text.split())
    assert [part["anthropic_usd"] for part in data["web_cuts"]] == [0.0, 3.0]


def test_usage_month_says_which_parts_were_not_read_and_marks_the_total_incomplete(
    dev_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def signed_out(self: ServiceContainer, environment: str, profile: str) -> HandTallies:
        raise StoreCredentialsExpired(hint=f"aws sso login --profile {profile}")

    monkeypatch.setattr(ServiceContainer, "_tub_cut_jobs", signed_out)
    (dev_home / "prod" / "usage" / "2026-09-02.jsonl").unlink()
    (dev_home / "prod" / "usage").rmdir()

    text = invoke("usage", "--month")
    data = as_json("usage", "--month")

    assert text.exit_code == 0
    rows = [" ".join(line.split()) for line in text.stdout.splitlines()]
    assert "Total at least 100.00 400.00 25% INCOMPLETE: 4 part(s) not read" in rows
    assert "Prod, command line not read 70.00" in rows
    assert any("aws sso login --profile debate-prod-tub-accounts" in row for row in rows)
    assert "AWS hosting not read 50.00" in rows
    assert (data["complete"], data["total_usd"]) == (False, 100.0)
    assert data["command_line"][1]["bedrock_usd"] is None
    assert data["web_cuts"][0]["spent_usd"] is None
    assert data["hosting"]["tagged_usd"] is None
    assert data["hosting"]["not_read"]["reason"].startswith("the AWS bill is read only with --aws")


def test_usage_month_warns_on_stderr_and_shows_an_override_set_now(
    dev_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """$180 more in dev: 145 + 180 = $325, past 75% of $400 and short of 90%."""
    write_day(dev_home / "dev", "2026-09-03.jsonl", cost_line("claude-sonnet-5-5", 180.0))
    monkeypatch.setenv("DEBATE_MODELS__BUDGET_USD_DAILY", "60")

    result = invoke("usage", "--month", "--aws")
    quiet = invoke("--json", "usage", "--month", "--aws")

    warning = "warning: the platform has spent $325.00 this month, past 75% of its $400.00.\n"
    assert (result.exit_code, result.stderr) == (0, warning)
    assert (quiet.exit_code, quiet.stderr) == (0, warning)
    data = json.loads(quiet.stdout)["data"]
    assert (data["complete"], data["warning_percent"]) == (True, 75)
    assert (
        "Override set now: models.budget_usd_daily = 60.00 (normally 28.00),"
        " from env:DEBATE_MODELS__BUDGET_USD_DAILY"
    ) in result.stdout


@pytest.mark.parametrize(
    "arguments",
    [("--month", "--date", "2026-09-17"), ("--aws",), ("--month", "--aws-profile", "debate-admin")],
)
def test_usage_refuses_month_options_that_do_not_go_together(
    dev_home: Path, arguments: tuple[str, ...]
) -> None:
    assert invoke("usage", *arguments).exit_code == ExitCode.USAGE_ERROR


# ---------------------------------------------------------------------------------------------
# The warning after a paid call (v1-e05-t27 ac5)
# ---------------------------------------------------------------------------------------------


def paying_app() -> typer.Typer:
    """The real application, with a command that logs one paid call as a model router does."""
    app = create_app()

    @app.command("pay")
    def pay(ctx: typer.Context, cost: float, fail: bool = False) -> None:  # pyright: ignore[reportUnusedFunction]
        cli = cli_context(ctx)
        line = json.loads(cost_line("claude-sonnet-5-5", cost))
        cli.services.usage_log().append(UsageRecord.model_validate(line))
        if fail:
            raise NotFound("Card", "c1")
        cli.output.success(command_name(ctx), {"cost": cost}, display="paid")

    return app


@pytest.mark.parametrize(
    ("cost", "percent"),
    [
        (71.74, None),  # 100 + 71.74 of dev's $229: a cent short of 75%, $171.75
        (71.75, 75),
        (106.1, 90),  # $206.10
    ],
)
@pytest.mark.parametrize("fail", [False, True], ids=["succeeds", "fails"])
def test_usage_near_the_months_limit_is_a_warning_after_a_paid_call_and_nothing_else_changes(
    cost: float, percent: int | None, fail: bool, dev_home: Path
) -> None:
    arguments = ["--json", "pay", str(cost), *(["--fail"] if fail else [])]

    result = runner.invoke(paying_app(), arguments)

    warnings = [line for line in result.stderr.splitlines() if line.startswith("warning: ")]
    expected = (
        []
        if percent is None
        else [
            f"warning: dev's command line has spent ${100 + cost:.2f} on models this month, past {percent}%"
            " of its $229.00. `debate-research usage --month` shows the whole platform's."
        ]
    )
    assert warnings == expected
    assert result.exit_code == (ExitCode.DOMAIN_FAILURE if fail else ExitCode.OK)
    [envelope] = [json.loads(line) for line in result.stdout.splitlines()]
    assert envelope["status"] == ("error" if fail else "ok")


def test_a_command_that_paid_for_nothing_says_nothing_of_its_usage(dev_home: Path) -> None:
    write_day(dev_home / "dev", "2026-09-03.jsonl", cost_line("claude-sonnet-5-5", 130.0))

    result = invoke("usage")

    assert (result.exit_code, result.stderr) == (0, "")
