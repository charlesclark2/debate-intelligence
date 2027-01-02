"""The CLI's side of sorting cards: what may ask, which model, under which cap (`v1-e32-t76`).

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

import debate_cli.commands.landscape_role_trial as trial_module
import debate_cli.container as container_module
from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_cli.options.model_use import POLICY_FILE
from debate_core.application.landscape_role_trial import SortingModel
from debate_core.application.settings import load_settings
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain.model_contracts import TaskClass
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_run import SYNTHETIC_RUN_CASELIST, SyntheticRun, plant_synthetic_run

REPOSITORY = Path(__file__).resolve().parents[3]
DEV_ROUTING_FILE = REPOSITORY / "config" / "model_routing.dev.yaml"
HAIKU, SONNET = SortingModel.HAIKU.model_id, SortingModel.SONNET.model_id


class Asked:
    """The scripted router, and how each guard over it was built."""

    def __init__(self) -> None:
        self.router = ScriptedModelRouter(
            [
                {"cards": [{"id": "c1", "role": "uniqueness", "sure": "sure"}]},
                {"cards": [{"id": of, "role": "link", "sure": "sure"} for of in ("c1", "c2")]},
            ]
        )
        self.built: list[tuple[ModelMode, float | None, TaskClass | None, str]] = []
        self.cassettes: list[Path | None] = []


@pytest.fixture
def asked(monkeypatch: pytest.MonkeyPatch) -> Asked:
    kept = Asked()
    registry = PromptRegistry.load(REPOSITORY / "prompts")

    def guard(
        _: object, mode: ModelMode, *, cassette_dir: Path | None, route: Any, settings: Any, run: Any
    ) -> StructuredOutputGuard:
        kept.built.append((mode, settings.models.budget_usd_per_run, route, run.run_id))
        kept.cassettes.append(cassette_dir)
        return StructuredOutputGuard(kept.router, registry)

    monkeypatch.setattr(container_module.ServiceContainer, "_landscape_guard", guard)
    return kept


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SyntheticRun:
    planted = plant_synthetic_run(tmp_path / "world")
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    routed_by(DEV_ROUTING_FILE, planted, monkeypatch, tmp_path)
    return planted


def routed_by(
    routing_file: Path, planted: SyntheticRun, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    directory = tmp_path / "profiles"
    directory.mkdir(exist_ok=True)
    (directory / "dev.toml").write_text(
        f'[storage]\ndata_dir = "{planted.data_dir}"\n[models]\nrouting_file = "{routing_file}"\n', "utf-8"
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(directory))
    monkeypatch.setenv("DEBATE_ENV", "dev")


def accept(world: SyntheticRun, model_id: str) -> None:
    accepted = f"{{prompt_version: 1.0.0, model_id: '{model_id}'}}"
    (world.config_dir / "card_roles.yaml").write_text(
        f"schema_version: 1\naccepted: {{policy: {accepted}, ld: null}}\n", "utf-8"
    )


def cli(world: SyntheticRun, *arguments: str) -> tuple[int, dict[str, Any]]:
    result = CliRunner().invoke(
        create_app(), ["--json", "landscape", *arguments, "--config-dir", str(world.config_dir)]
    )
    return result.exit_code, json.loads(result.stdout)


def report(world: SyntheticRun, *arguments: str) -> tuple[int, dict[str, Any]]:
    return cli(world, "report", "--caselist", SYNTHETIC_RUN_CASELIST, "--no-publish", *arguments)


@pytest.mark.parametrize(("model_id", "route"), [(HAIKU, None), (SONNET, TaskClass.COMPLEX_REASONING)])
def test_a_report_asks_the_accepted_model_about_card_roles_for_at_most_its_cap(
    world: SyntheticRun, asked: Asked, model_id: str, route: TaskClass | None
) -> None:
    code, refused = report(world, "--card-roles", "live")
    assert (code, asked.router.calls) == (ExitCode.DOMAIN_FAILURE, [])
    assert "coach's sample" in refused["error"]["message"]

    accept(world, model_id)
    code, made = report(world, "--card-roles", "live")
    assert code == ExitCode.OK
    counts = made["data"]["card_roles"]
    assert (counts["asked"], counts["calls"], counts["given"]) == (3, 2, 3)
    assert [one[:3] for one in asked.built] == [(ModelMode.LIVE, 4.0, route)]

    # The next report asks for nothing unless told to, and still uses them.
    code, made = report(world)
    assert (made["data"]["card_roles"]["given"], len(asked.built)) == (3, 1)


def test_a_model_the_routing_file_does_not_send_to_bedrock_sorts_no_card(
    world: SyntheticRun, asked: Asked, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    accept(world, HAIKU)
    routed_by(EXAMPLE_ROUTING_FILE, world, monkeypatch, tmp_path)
    code, refused = report(world, "--card-roles", "live")
    assert (code, asked.router.calls) == (ExitCode.DOMAIN_FAILURE, [])
    assert HAIKU in refused["error"]["message"]


def test_every_recording_of_the_role_test_is_one_run_under_three_dollars(
    world: SyntheticRun, asked: Asked
) -> None:
    container = container_module.ServiceContainer(settings_loader=lambda: load_settings(environment="dev"))
    for cap, model_id in ((3.0, HAIKU), (3.0, SONNET), (None, HAIKU)):
        container.card_role_test(config_dir=world.config_dir, cap_usd=cap)._writer_for(model_id)  # pyright: ignore[reportPrivateUsage]

    modes, caps, _, runs = zip(*asked.built, strict=True)
    assert modes == (ModelMode.RECORD, ModelMode.RECORD, ModelMode.REPLAY)
    assert caps == (3.0, 3.0, 0.0) and len(set(runs)) == 1
    # Apart from each other, since a cassette does not say which model answered, and where a removal looks.
    test = world.data_dir / "landscape" / "card_role_test"
    assert asked.cassettes[:2] == [test / "cassettes-haiku", test / "cassettes-sonnet"]
    code, _ = cli(world, "role-test", "record", "--model", "haiku", "--max-cost", "3.01")
    assert code == ExitCode.USAGE_ERROR


def test_the_role_test_waits_for_the_policys_sentence_on_labelled_cards(
    world: SyntheticRun, asked: Asked, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    tags = tmp_path / "tags.md"
    tags.write_text("## 1. None\n", "utf-8")
    draw = ("role-test", "draw", "--caselist", SYNTHETIC_RUN_CASELIST, "--framework-tags", str(tags))
    record = ("role-test", "record", "--model", "haiku")
    # This branch's policy holds it: the draw goes on to what it needs next.
    code, refused = cli(world, *draw)
    assert (code, refused["error"]["message"]) == (
        ExitCode.DOMAIN_FAILURE,
        "name one Policy caselist and one LD caselist",
    )

    policy = (REPOSITORY / POLICY_FILE).read_text("utf-8")
    older = tmp_path / "checkout" / POLICY_FILE
    older.parent.mkdir(parents=True)
    older.write_text(policy.replace("at most\n300 cards that teams did label", "no card"), "utf-8")
    assert older.read_text("utf-8") != policy
    monkeypatch.setattr(trial_module, "find_repository_root", lambda *_: tmp_path / "checkout")
    for step in (draw, record):
        code, refused = cli(world, *step)
        assert (code, refused["error"]["code"]) == (ExitCode.DOMAIN_FAILURE, "MODEL_USE_NOT_YET_ALLOWED")
    assert asked.router.calls == []
