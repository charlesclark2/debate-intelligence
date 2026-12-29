"""`debate-research usage` on the build under test, offline (v1-e05-t07-usage-telemetry).

The build is checked for what a person runs it for: it is installed with its help, it reads a day's
usage log from the data directory and adds it up by prompt and model, and it refuses a date that is
not one. The log is written by hand into the scratch data directory, two calls on 2026-09-17, and
the totals below are added up by hand from those two lines. No model is called: the usage log is
what earlier real calls left behind, and this reads it.
"""

from __future__ import annotations

import json

import pytest
from tests.smoke.installed_build import InstalledCli

DAY = "2026-09-17"

CALLS = [
    {
        "run_id": "smoke-run",
        "prompt_id": "landscape.classify-position",
        "prompt_version": "1.0.0",
        "model_id": "anthropic.claude-haiku-5-5",
        "attempt": 1,
        "input_tokens": 1200,
        "output_tokens": 300,
        "latency_ms": 900.0,
        "estimated_cost_usd": None,
        "recorded_at": "2026-09-17T15:00:00Z",
    },
    {
        "run_id": "smoke-run",
        "prompt_id": "model.repair",
        "prompt_version": "1.0.0",
        "model_id": "anthropic.claude-haiku-5-5",
        "attempt": 2,
        "input_tokens": 1500,
        "output_tokens": 200,
        "latency_ms": 950.0,
        "estimated_cost_usd": 0.0025,
        "recorded_at": "2026-09-17T15:00:01Z",
    },
]


def write_day(installed_cli: InstalledCli) -> None:
    usage = installed_cli.data_dir / "usage"
    usage.mkdir(parents=True, exist_ok=True)
    (usage / f"{DAY}.jsonl").write_text("".join(json.dumps(call) + "\n" for call in CALLS), encoding="utf-8")


def test_usage_is_installed_with_its_help(installed_cli: InstalledCli) -> None:
    run = installed_cli.run("usage", "--help")

    assert run.exit_code == 0, run.output
    assert "--date" in run.stdout


def test_usage_adds_up_a_days_log_by_prompt_and_model(installed_cli: InstalledCli) -> None:
    write_day(installed_cli)

    run = installed_cli.run("--json", "usage", "--date", DAY)

    assert run.exit_code == 0, run.output
    data = run.envelope()["data"]
    assert isinstance(data, dict)
    assert data["groups"] == [
        {
            "prompt_id": "landscape.classify-position",
            "model_id": "anthropic.claude-haiku-5-5",
            "calls": 1,
            "input_tokens": 1200,
            "output_tokens": 300,
            "estimated_cost_usd": 0.0,
            "unpriced_calls": 1,
        },
        {
            "prompt_id": "model.repair",
            "model_id": "anthropic.claude-haiku-5-5",
            "calls": 1,
            "input_tokens": 1500,
            "output_tokens": 200,
            "estimated_cost_usd": 0.0025,
            "unpriced_calls": 0,
        },
    ]
    assert data["totals"] == {
        "calls": 2,
        "input_tokens": 2700,
        "output_tokens": 500,
        "estimated_cost_usd": 0.0025,
        "unpriced_calls": 1,
    }


def test_usage_shows_the_dev_profile_s_backstop_and_what_the_month_had_accrued(
    installed_cli: InstalledCli,
) -> None:
    """The bundled dev profile: $28 a day and $229 a month (v1-e05-t28). By the end of 17
    September, day 17 of 30, $229 x 17/30 = $129.7667 had accrued. It is a past day, so no remainder."""
    write_day(installed_cli)

    data = installed_cli.run("--json", "usage", "--date", DAY).envelope()["data"]
    table = installed_cli.run("usage", "--date", DAY, env={"COLUMNS": "200"})

    assert isinstance(data, dict)
    assert data["limits"] == {
        "daily_usd": 28.0,
        "monthly_usd": 229.0,
        "accrued_usd": pytest.approx(229 * 17 / 30),
        "accrued_through": DAY,
        "daily_remaining_usd": None,
        "monthly_remaining_usd": None,
        "accrued_remaining_usd": None,
    }
    assert table.exit_code == 0, table.output
    rows = [" ".join(line.replace("│", " ").split()) for line in table.stdout.splitlines()]
    assert "Daily backstop 28.0000" in rows
    assert "Accrued by 2026-09-17 (day 17 of 30) 129.7667" in rows


def test_usage_month_reads_what_this_machine_has_and_never_shows_the_rest_as_zero(
    installed_cli: InstalledCli,
) -> None:
    """A scratch home as dev: its own log is there with nothing this month, prod's folder is not, no AWS
    profile is set up, and the bill is not asked for."""
    write_day(installed_cli)

    run = installed_cli.run("--json", "usage", "--month", env={"DEBATE_ENV": "dev"})

    assert run.exit_code == 0, run.output
    data = run.envelope()["data"]
    assert isinstance(data, dict)
    assert (data["limit_usd"], data["total_usd"], data["complete"]) == (400.0, 0.0, False)
    dev, prod = data["command_line"]
    assert (dev["share_usd"], dev["claude_api_usd"], dev["not_read"]) == (229.0, 0.0, None)
    assert (prod["share_usd"], prod["claude_api_usd"]) == (70.0, None)
    assert "no such folder" in prod["not_read"]["reason"]
    assert [part["spent_usd"] for part in data["web_cuts"]] == [None, None]
    assert data["hosting"]["tagged_usd"] is None


def test_usage_refuses_a_date_that_is_not_one(installed_cli: InstalledCli) -> None:
    run = installed_cli.run("usage", "--date", "2026-02-30")

    assert run.exit_code == 2, run.output
