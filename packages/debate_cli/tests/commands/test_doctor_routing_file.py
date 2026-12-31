"""`debate-research doctor --routing-file`: whether the model-routing file the settings name loads.

`v1-e05-t09`, from `v1-e05-t03`'s Deviation 4. A bad routing file stops every command that reads
settings (`v1-e05-t03` ac6), but not plain `doctor`, which loads no settings because
`scripts/install_channel.sh` and `validate-dev` run it on machines with no installation at all.
With `--routing-file`, `doctor` loads them and reports the file: the classes it routes, or the
refusal with the offending key, and then it fails.

Every installation here is a dev profile under `tmp_path` whose routing file this test writes.
Nothing reads an AWS config or reaches a network.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

from debate_cli import container
from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_core.application.settings import ConfigurationError

runner = CliRunner()

DOES_NOT_LOAD_CODE = "ROUTING_CONFIG_ERROR"
ROUTE = "    provider: bedrock\n    model_id: stand-in-model\n    region: r\n    timeout_seconds: 30\n"
BAD_ROUTING_FILES = {
    "routes.card_selection": f"version: 1\nroutes:\n  card_selection:\n{ROUTE}",
    "routes.high_volume.model_id": (
        "version: 1\nroutes:\n  high_volume:\n    provider: bedrock\n    region: r\n    timeout_seconds: 30\n"
    ),
    "routes.high_volume.temperature": f"version: 1\nroutes:\n  high_volume:\n{ROUTE}    temperature: 1.5\n",
}
DEV_ROUTING_FILE = EXAMPLE_ROUTING_FILE.parent / "model_routing.dev.yaml"
"""Dev's committed routing file: card.select on a route of its own since v1-e09-t12."""
EXAMPLE_ROUTES = ["complex_reasoning", "deep_audit", "embeddings", "high_volume", "rerank"]
"""What `config/model_routing.example.yaml` routes, read from the file, sorted."""


@pytest.fixture(autouse=True)
def routing_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """A dev profile whose routing file is `tmp_path / "routing.yaml"`, not yet written. No AWS config."""
    for name in list(os.environ):
        if name.startswith(("DEBATE_", "AWS_")):
            monkeypatch.delenv(name, raising=False)
    for name in ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE"):
        monkeypatch.setenv(name, os.devnull)
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    routing = tmp_path / "routing.yaml"
    (profiles / "dev.toml").write_text(
        f'[storage]\ndata_dir = "{tmp_path / "data"}"\n'
        f'[models]\nrouting_file = "{routing}"\nbudget_usd_daily = 1.0\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(profiles))
    monkeypatch.setenv("DEBATE_ENV", "dev")
    yield routing


def doctor(*arguments: str) -> tuple[int, dict[str, Any]]:
    result: Result = runner.invoke(create_app(), ["--json", "doctor", *arguments])
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"expected one line of JSON on stdout, got {lines!r}\n{result.stderr}"
    envelope: dict[str, Any] = json.loads(lines[0])
    return result.exit_code, envelope


def as_a_person_sees_it(*arguments: str) -> tuple[int, str]:
    """The table and any panel, on one line with the box drawn around them taken off."""
    result = runner.invoke(create_app(), ["doctor", *arguments])
    text = re.sub(r"[│┃┏┓┗┛━─┡┩╇╭╮╰╯┼┬┴├┤┌┐└┘╰╯]", " ", result.stdout + result.stderr)
    return result.exit_code, " ".join(text.split())


# ------------------------------------------------------------------------------------------------
# Plain doctor is as it was
# ------------------------------------------------------------------------------------------------


def test_plain_doctor_loads_no_settings_and_passes_with_a_bad_routing_file(
    routing_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    routing_file.write_text(BAD_ROUTING_FILES["routes.high_volume.model_id"], encoding="utf-8")

    def no_settings(self: ServiceContainer) -> Any:
        pytest.fail("plain doctor loaded settings")

    monkeypatch.setattr(ServiceContainer, "settings", property(no_settings))

    exit_code, envelope = doctor()

    assert exit_code == ExitCode.OK, envelope
    assert "routing_file" not in envelope["data"]


def test_plain_doctor_shows_no_routing_file_row(routing_file: Path) -> None:
    routing_file.write_text(BAD_ROUTING_FILES["routes.high_volume.model_id"], encoding="utf-8")

    exit_code, text = as_a_person_sees_it()

    assert exit_code == ExitCode.OK, text
    assert "Routing file" not in text
    assert "routing.yaml" not in text


# ------------------------------------------------------------------------------------------------
# A routing file that does not load fails the check, naming the key
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("key", list(BAD_ROUTING_FILES))
def test_doctor_routing_file_names_a_bad_files_key_and_exits_1(routing_file: Path, key: str) -> None:
    routing_file.write_text(BAD_ROUTING_FILES[key], encoding="utf-8")

    exit_code, envelope = doctor("--routing-file")

    assert exit_code == ExitCode.DOMAIN_FAILURE
    error = envelope["error"]
    assert error["code"] == DOES_NOT_LOAD_CODE
    assert key in error["message"]
    assert (
        error["hint"] == f"Fix `{key}` in {routing_file}, or point models.routing_file at a file that loads."
    )
    found = error["details"]["routing_file"]
    assert (found["routing_file"], found["loads"], found["field"], found["routes"]) == (
        str(routing_file),
        False,
        key,
        [],
    )
    assert envelope.get("data") is None


def test_doctor_routing_file_names_a_missing_file_and_exits_1(routing_file: Path) -> None:
    exit_code, envelope = doctor("--routing-file")

    assert exit_code == ExitCode.DOMAIN_FAILURE
    error = envelope["error"]
    assert error["code"] == DOES_NOT_LOAD_CODE
    assert f"model-routing file not found: {routing_file}" in error["message"]
    assert error["hint"] == f"Fix {routing_file}, or point models.routing_file at a file that loads."
    found = error["details"]["routing_file"]
    assert (found["loads"], found["field"]) == (False, None)


def test_doctor_routing_file_failure_as_a_person_sees_it(routing_file: Path) -> None:
    routing_file.write_text(BAD_ROUTING_FILES["routes.high_volume.temperature"], encoding="utf-8")

    exit_code, text = as_a_person_sees_it("--routing-file")

    assert exit_code == ExitCode.DOMAIN_FAILURE
    assert f"Routing file {routing_file}: does not load at routes.high_volume.temperature" in text
    assert "The model-routing file does not load, so every command that reads settings will refuse" in text


# ------------------------------------------------------------------------------------------------
# A routing file that loads passes it
# ------------------------------------------------------------------------------------------------


def test_doctor_routing_file_passes_and_lists_what_a_good_file_routes(routing_file: Path) -> None:
    shutil.copyfile(EXAMPLE_ROUTING_FILE, routing_file)

    exit_code, envelope = doctor("--routing-file")

    assert exit_code == ExitCode.OK, envelope
    assert envelope["data"]["routing_file"] == {
        "routing_file": str(routing_file),
        "loads": True,
        "routes": EXAMPLE_ROUTES,
        "field": None,
        "problem": None,
        "prompt_routes": [],
    }


def test_doctor_routing_file_row_as_a_person_sees_it(routing_file: Path) -> None:
    shutil.copyfile(EXAMPLE_ROUTING_FILE, routing_file)

    exit_code, text = as_a_person_sees_it("--routing-file")

    assert exit_code == ExitCode.OK, text
    assert f"Routing file {routing_file}: loads; routes {', '.join(EXAMPLE_ROUTES)}" in text
    assert "Prompt route" not in text


# ------------------------------------------------------------------------------------------------
# Dev's file: each of its prompts' own routes and their repairs' (v1-e09-t14, v1-e09-t45, v1-e32-t70)
# ------------------------------------------------------------------------------------------------


def dev_routes() -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Each prompt route, in prompt order, and complex_reasoning's class route, read from dev's file."""
    document = yaml.safe_load(DEV_ROUTING_FILE.read_text(encoding="utf-8"))
    return dict(sorted(document["prompt_routes"].items())), document["routes"]["complex_reasoning"]


def test_doctor_routing_file_names_each_prompt_s_own_route_and_its_repair_s_on_dev_s_file(
    routing_file: Path,
) -> None:
    shutil.copyfile(DEV_ROUTING_FILE, routing_file)
    own_routes, complex_reasoning = dev_routes()
    class_route = {"provider": complex_reasoning["provider"], "model_id": complex_reasoning["model_id"]}
    rows = {
        prompt: {
            "provider": own["provider"],
            "model_id": own["model_id"],
            "effort": own.get("effort"),
            "max_tokens": own["max_tokens"],
            "task_class": "complex_reasoning",
            "class_route": class_route,
        }
        for prompt, own in own_routes.items()
    }

    exit_code, envelope = doctor("--routing-file")

    assert exit_code == ExitCode.OK, envelope
    found = envelope["data"]["routing_file"]
    assert (found["loads"], found["routes"]) == (True, EXAMPLE_ROUTES)
    assert found["prompt_routes"] == [
        {"prompt": asked, "repair_of": repair_of, **row}
        for prompt, row in rows.items()
        for asked, repair_of in ((prompt, None), ("model.repair", prompt))
    ]
    assert list(rows) == ["card.markup", "card.select", "landscape.position_summary"]


def test_doctor_routing_file_rows_for_dev_s_prompt_routes_as_a_person_sees_them(routing_file: Path) -> None:
    shutil.copyfile(DEV_ROUTING_FILE, routing_file)
    own_routes, complex_reasoning = dev_routes()

    exit_code, text = as_a_person_sees_it("--routing-file")

    assert exit_code == ExitCode.OK, text
    for prompt, route in own_routes.items():
        effort = f", effort {route['effort']}" if "effort" in route else ""
        own = f"{route['provider']} {route['model_id']}{effort}"
        assert (
            f"Prompt route {prompt}: {own}, in place of complex_reasoning's "
            f"{complex_reasoning['provider']} {complex_reasoning['model_id']}"
        ) in text
        assert f"Prompt route {prompt}'s repair (model.repair): on {prompt}'s route, {own}" in text
    assert text.count("Prompt route") == 6


def test_doctor_routing_file_row_for_model_repair_s_own_route(routing_file: Path) -> None:
    """A repair keeps its call's class, so model.repair's own route names the repairs it serves, no class."""
    text = EXAMPLE_ROUTING_FILE.read_text(encoding="utf-8") + (
        "\nprompt_routes:\n  model.repair:\n    provider: anthropic_api\n    model_id: claude-model-e\n"
        "    max_tokens: 8192\n    timeout_seconds: 300\n"
    )
    routing_file.write_text(text, encoding="utf-8")

    exit_code, shown = as_a_person_sees_it("--routing-file")

    assert exit_code == ExitCode.OK, shown
    assert (
        "Prompt route model.repair: anthropic_api claude-model-e, for the repair of each prompt without a "
        "route of its own"
    ) in shown
    assert shown.count("Prompt route") == 1


def test_doctor_routing_file_that_does_not_load_reports_no_prompt_route(routing_file: Path) -> None:
    routing_file.write_text(BAD_ROUTING_FILES["routes.high_volume.model_id"], encoding="utf-8")

    exit_code, envelope = doctor("--routing-file")

    assert exit_code == ExitCode.DOMAIN_FAILURE
    assert envelope["error"]["details"]["routing_file"]["prompt_routes"] == []


def test_doctor_routing_file_on_a_build_with_no_prompts_names_the_route_and_no_class(
    routing_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A build that carries no prompts cannot say which class a prompt route replaces; it still passes."""
    shutil.copyfile(DEV_ROUTING_FILE, routing_file)
    select = dev_routes()[0]["card.select"]

    def no_prompts() -> Path:
        raise ConfigurationError("no prompts/ directory", field="prompts")

    monkeypatch.setattr(container, "_committed_prompts", no_prompts)

    exit_code, text = as_a_person_sees_it("--routing-file")

    assert exit_code == ExitCode.OK, text
    own = f"{select['provider']} {select['model_id']}, effort {select['effort']}"
    assert f"Prompt route card.select: {own} Prompt route" in text
    assert "in place of" not in text
