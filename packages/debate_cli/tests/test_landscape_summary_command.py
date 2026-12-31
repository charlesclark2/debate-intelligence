"""The CLI's side of the positions' summaries: what may ask, by which route, under which cap (`v1-e32-t70`).

Over `synthetic26` and the committed dev routing file. The guard is built over a scripted router, so no model
is reached; what the composition root gave it is kept.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner

import debate_cli.commands.landscape_summary_trial as trial_module
import debate_cli.container as container_module
from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_core.application.settings import load_settings
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_run import (
    SYNTHETIC_RUN_CASELIST,
    SyntheticRun,
    plant_positions_to_summarize,
    plant_synthetic_run,
)

REPOSITORY = Path(__file__).resolve().parents[3]
DEV_ROUTING_FILE = REPOSITORY / "config" / "model_routing.dev.yaml"
SONNET = "anthropic.claude-sonnet-4-6"
SUMMARY = "Teams say more federal borrowing pushes private lenders out."
ACCEPTED = f"schema_version: 1\naccepted: {{prompt_version: 1.0.0, model_id: {SONNET}}}\n"


class Asked:
    """The scripted router, and how each guard over it was built."""

    def __init__(self) -> None:
        answer = {"sentences": [{"text": SUMMARY, "supports": ["i2"]}]}
        self.router = ScriptedModelRouter([answer, answer], model_id=SONNET)
        self.built: list[tuple[ModelMode, float | None, str]] = []


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> Asked:
    kept = Asked()
    registry = PromptRegistry.load(REPOSITORY / "prompts")

    def guard(_: object, mode: ModelMode, *, settings: Any, run: Any, **__: object) -> StructuredOutputGuard:
        kept.built.append((mode, settings.models.budget_usd_per_run, run.run_id))
        return StructuredOutputGuard(kept.router, registry)

    monkeypatch.setattr(container_module.ServiceContainer, "_landscape_guard", guard)
    return kept


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SyntheticRun:
    planted = plant_synthetic_run(tmp_path / "world")
    plant_positions_to_summarize(planted)
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    profiles(monkeypatch, tmp_path, planted, DEV_ROUTING_FILE)
    return planted


def profiles(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, planted: SyntheticRun, routing_file: Path
) -> None:
    directory = tmp_path / "profiles"
    directory.mkdir(exist_ok=True)
    (directory / "dev.toml").write_text(
        f'[storage]\ndata_dir = "{planted.data_dir}"\n[models]\nrouting_file = "{routing_file}"\n', "utf-8"
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(directory))
    monkeypatch.setenv("DEBATE_ENV", "dev")


def cli(world: SyntheticRun, *arguments: str) -> tuple[int, dict[str, Any]]:
    result = CliRunner().invoke(
        create_app(), ["--json", "landscape", *arguments, "--config-dir", str(world.config_dir)]
    )
    return result.exit_code, json.loads(result.stdout)


def report(world: SyntheticRun, *arguments: str) -> tuple[int, dict[str, Any]]:
    return cli(world, "report", "--caselist", SYNTHETIC_RUN_CASELIST, "--no-publish", *arguments)


def test_a_report_asks_only_once_the_coachs_reading_is_accepted_and_for_at_most_its_cap(
    world: SyntheticRun, asked: Asked
) -> None:
    code, refused = report(world, "--position-summaries", "live")
    assert (code, asked.router.calls) == (ExitCode.DOMAIN_FAILURE, [])
    assert "coach's reading" in refused["error"]["message"]
    assert not (world.data_dir / "reports").exists()

    (world.config_dir / "position_summaries.yaml").write_text(ACCEPTED, "utf-8")
    code, made = report(world, "--position-summaries", "live")
    assert code == ExitCode.OK
    counts = made["data"]["position_summaries"]
    assert (counts["asked"], counts["calls"], counts["printed"]) == (2, 2, 2)
    assert SUMMARY not in json.dumps(made)
    assert [(mode, cap) for mode, cap, _ in asked.built] == [(ModelMode.LIVE, 1.5)] * 2

    # The next report asks for nothing unless told to, and still prints them.
    code, made = report(world)
    assert (made["data"]["position_summaries"]["printed"], len(asked.built)) == (2, 2)


def test_every_recording_of_the_coachs_test_is_one_run_under_one_dollar(
    world: SyntheticRun, asked: Asked
) -> None:
    container = container_module.ServiceContainer(settings_loader=lambda: load_settings(environment="dev"))
    for record in (True, True, False):
        container.position_summary_test(config_dir=world.config_dir, record=record)

    modes, caps, runs = zip(*asked.built, strict=True)
    assert modes == (ModelMode.RECORD, ModelMode.RECORD, ModelMode.REPLAY)
    assert set(caps) == {1.0} and len(set(runs)) == 1


def test_a_routing_file_without_the_summaries_own_route_is_refused(
    world: SyntheticRun, asked: Asked, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    profiles(monkeypatch, tmp_path, world, EXAMPLE_ROUTING_FILE)
    code, refused = report(world, "--position-summaries", "live")
    assert (code, asked.router.calls) == (ExitCode.DOMAIN_FAILURE, [])
    assert "landscape.position_summary" in refused["error"]["message"]


def test_the_coachs_test_wants_one_caselist_of_each_event_and_the_policys_leave_to_record(
    world: SyntheticRun, asked: Asked, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    named = ("--caselist", SYNTHETIC_RUN_CASELIST)
    code, refused = cli(world, "summary-test", "plan", *named)
    assert (code, refused["error"]["message"]) == (
        ExitCode.DOMAIN_FAILURE,
        "name one Policy caselist and one LD caselist",
    )
    monkeypatch.setattr(trial_module, "find_repository_root", lambda *_: tmp_path)
    code, refused = cli(world, "summary-test", "record", *named)
    assert (code, refused["error"]["code"]) == (ExitCode.DOMAIN_FAILURE, "MODEL_USE_NOT_YET_ALLOWED")
    assert asked.router.calls == []
