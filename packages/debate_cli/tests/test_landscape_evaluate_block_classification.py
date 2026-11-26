"""`landscape evaluate --blocks`, through the container (`v1-e32-t66`, the PM's rulings of 2026-11-25).

`synthetic26` (:mod:`debate_core.testing.landscape_run`) is planted with two cards labelled by hand: its
`Costs Advantage` card costs-advantage, which its alias heading places, and `neg-two`'s `Framing` card
spending-da, which the matcher leaves unplaced. By hand: `neg-two` holds `1NC > Spending DA` (placed) and then
`1NC > Framing`, so `1NC` is the Framing card's deciding section, and its block is both cards in file order,
asking about the Framing card alone. Every card of `neg-two` is given an evidence body here, so a block that
sent one would show it. The Bedrock router is replaced by a scripted one; nothing reaches AWS. The example
routing file routes high_volume to Claude Haiku 5.5 and deep_audit to Claude Opus 5.5.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import BaseModel
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_core.application.coach_sample_labels_file import digest_line, digest_path, labels_digest
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.ports.parsed_store import OCCURRENCES_NAME, PARSED_PREFIX
from debate_core.application.settings import load_settings
from debate_core.domain.landscape_classification import card_item_id
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, TaskClass
from debate_core.integrations import bedrock
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_run import SYNTHETIC_RUN_CASELIST, SyntheticRun, plant_synthetic_run
from debate_core.testing.landscape_store import PARSER_VERSION

runner = CliRunner()

SNAPSHOT: Final = "2026-09-15"
BLOCK_PROMPT: Final = "landscape.classify_block"
LABELLED: Final = (
    ("Premiums are rising fast", "Delacroix 25", "costs-advantage"),
    ("Probability first", "Szabo 24", "spending-da"),
)
EVIDENCE: Final = "quorvantine evidence body that no block may send"
"""Planted as every `neg-two` card's evidence text: words no tag, heading or taxonomy holds."""
CITES: Final = ("szabo", "halvorsen", "delacroix")


class AnswersBlocks(ScriptedModelRouter):
    """Answers every card a block call labels: spending-da, read, and keeps every call's blocks."""

    def __init__(self, sent: list[list[dict[str, Any]]]) -> None:
        super().__init__(model_id="anthropic.claude-opus-5-5")
        self.sent = sent

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        assert prompt.prompt_id == BLOCK_PROMPT, prompt.prompt_id
        blocks: list[dict[str, Any]] = json.loads(str(prompt.variables["blocks"]))
        self.sent.append(blocks)
        asked = [entry["item"] for block in blocks for entry in block["cards"] if "item" in entry]
        self.enqueue(
            {
                "answers": [
                    {
                        "item": item,
                        "position_id": "spending-da",
                        "stance": "reads",
                        "confidence": 0.9,
                        "rationale": "the block reads a spending story",
                    }
                    for item in asked
                ]
            }
        )
        return await super().generate_structured(task_class, prompt, schema, params)


class BedrockStandIn:
    """`bedrock_router_factory`'s stand-in: every router it builds answers blocks and records their input."""

    def __init__(self) -> None:
        self.sent: list[list[dict[str, Any]]] = []
        self.routers = 0

    def __call__(self, registry: PromptRegistry) -> Any:
        def factory(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
            self.routers += 1
            return AnswersBlocks(self.sent)

        return factory


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[SyntheticRun]:
    """`synthetic26` under a dev profile of its own, its `neg-two` cards given an evidence body."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("CI", raising=False)
    planted = plant_synthetic_run(tmp_path / "world")
    for path in (planted.data_dir / PARSED_PREFIX / SYNTHETIC_RUN_CASELIST / PARSER_VERSION).rglob("*.jsonl"):
        if path.name == OCCURRENCES_NAME:
            continue
        lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for line in lines:
            for card in (line.get("document") or {}).get("cards", []):
                card["evidence_text"] = EVIDENCE
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "dev.toml").write_text(
        f'[storage]\ndata_dir = "{planted.data_dir}"\n'
        f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 5.0\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(profiles))
    monkeypatch.setenv("DEBATE_ENV", "dev")
    yield planted


@pytest.fixture
def stand_in(monkeypatch: pytest.MonkeyPatch) -> BedrockStandIn:
    replaced = BedrockStandIn()
    monkeypatch.setattr(bedrock, "bedrock_router_factory", replaced)
    return replaced


def write_sample(world: SyntheticRun, directory: Path, *, header: dict[str, Any]) -> tuple[Path, Path]:
    table = world.data_dir / PARSED_PREFIX / SYNTHETIC_RUN_CASELIST / PARSER_VERSION / OCCURRENCES_NAME
    item_ids: dict[str, str] = {}
    for line in table.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        item_ids[record["exact_fingerprint"]] = card_item_id(
            record["source_sha256"], record["first_element_index"]
        )
    labels = ["sample_row,position"]
    rows = [json.dumps(header)]
    for row, (tag, cite, label) in enumerate(LABELLED, start=1):
        labels.append(f"{row},{label}")
        fingerprint = hashlib.sha256(f"{tag}|{cite}".encode()).hexdigest()
        rows.append(json.dumps({"sample_row": row, "item_id": item_ids[fingerprint]}))
    csv_file, rows_file = directory / "coach-sample.csv", directory / "coach-sample.jsonl"
    csv_file.write_text("\n".join(labels) + "\n", encoding="utf-8")
    digest_path(csv_file).write_text(
        digest_line(labels_digest(csv_file.read_bytes()), csv_file), encoding="ascii"
    )
    rows_file.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return csv_file, rows_file


@pytest.fixture
def sample(world: SyntheticRun, tmp_path: Path) -> tuple[Path, Path]:
    return write_sample(world, tmp_path, header={"schema": "local-classifier-sample-1"})


def evaluate(world: SyntheticRun, sample: tuple[Path, Path], *arguments: str) -> Result:
    labels, rows = sample
    command = ["--json", "landscape", "evaluate", "--config-dir", str(world.config_dir)]
    command += ["--caselist", SYNTHETIC_RUN_CASELIST, "--snapshot", SNAPSHOT]
    return runner.invoke(
        create_app(), [*command, "--sample", str(labels), "--sample-rows", str(rows), *arguments]
    )


def payload(result: Result) -> dict[str, Any]:
    document = json.loads(result.stdout)
    return document["data"] if document["status"] == "ok" else document["error"]["details"]


def block_cassettes(world: SyntheticRun, route: str = "deep_audit") -> list[Path]:
    return sorted((world.data_dir / "landscape" / f"model-cassettes-{route}" / BLOCK_PROMPT).glob("*.json"))


RECORD: Final = ("--blocks", "--model-mode", "record", "--route", "deep_audit")


def test_a_blocks_recording_asks_the_framing_cards_block_and_scores_both_labelled_cards(
    world: SyntheticRun, sample: tuple[Path, Path], stand_in: BedrockStandIn
) -> None:
    result = evaluate(world, sample, *RECORD, "--max-cost", "5")

    assert result.exit_code == ExitCode.OK, result.output
    data = payload(result)
    assert data["blocks"] == {
        "prompt_id": BLOCK_PROMPT,
        "labelled_left_for_review": 1,
        "labelled_placed_by_headings": 1,
        "blocks": 1,
        "cards_shown": 2,
        "cards_asked": 1,
        "calls_planned": 1,
        "blocks_split_across_calls": 0,
        "blocks_in_more_than_one_stretch": 0,
    }
    assert (data["route"], data["asked"], data["calls"]) == ("deep_audit", 1, 1)
    assert (data["pipeline"]["counted"], data["pipeline"]["correct"]) == (2, 2)
    assert (data["scan"]["prompt_inputs"]["texts"], data["scan"]["prompt_inputs"]["clean"]) == (1, True)
    assert (data["scan"]["cassettes"]["texts"], data["scan"]["cassettes"]["clean"]) == (1, True)
    ((block,),) = stand_in.sent
    assert [entry["tag"] for entry in block["cards"]] == [
        "new spending triggers a crowd out",
        "probability first",
    ]
    assert [entry.get("item") for entry in block["cards"]] == [None, "item-1"]
    assert len(block_cassettes(world)) == 1


def test_a_blocks_replay_reproduces_its_recording(
    world: SyntheticRun, sample: tuple[Path, Path], stand_in: BedrockStandIn
) -> None:
    recorded = evaluate(world, sample, *RECORD)
    replayed = evaluate(world, sample, "--blocks", "--route", "deep_audit")

    assert (recorded.exit_code, replayed.exit_code) == (ExitCode.OK, ExitCode.OK), replayed.output
    assert payload(replayed) == payload(recorded)
    assert (payload(replayed)["asked"], payload(replayed)["pipeline"]["correct"]) == (1, 2)
    assert stand_in.routers == 1, "a replay builds no real router"


def test_a_block_sends_no_evidence_no_cite_and_no_placement(
    world: SyntheticRun, sample: tuple[Path, Path], stand_in: BedrockStandIn
) -> None:
    result = evaluate(world, sample, *RECORD)

    assert result.exit_code == ExitCode.OK, result.output
    (cassette,) = block_cassettes(world)
    recorded = json.loads(cassette.read_text(encoding="utf-8"))
    sent = str(recorded["request"]["prompt"]["variables"]["blocks"])
    for text in (sent, json.dumps(stand_in.sent)):
        lowered = text.lower()
        assert "quorvantine" not in lowered and "evidence body" not in lowered
        assert not [cite for cite in CITES if cite in lowered]
        assert not [
            position for position in ("spending-da", "costs-advantage", "states-cp") if position in text
        ]
        assert "counted" not in lowered and "placed" not in lowered and "left_for_review" not in lowered


def test_max_cost_stops_a_blocks_recording_before_a_call_could_pass_it(
    world: SyntheticRun, sample: tuple[Path, Path], stand_in: BedrockStandIn
) -> None:
    result = evaluate(world, sample, *RECORD, "--max-cost", "0")

    assert result.exit_code != ExitCode.OK, result.output
    assert json.loads(result.stdout)["error"]["code"].startswith("BUDGET_EXCEEDED"), result.stdout
    assert stand_in.sent == [], "the call was never made"
    assert block_cassettes(world) == []


def test_blocks_refuse_the_held_out_sample(
    world: SyntheticRun, tmp_path: Path, stand_in: BedrockStandIn
) -> None:
    held_out = write_sample(world, tmp_path, header={"schema": "local-classifier-sample-1", "holdout": True})

    result = evaluate(world, held_out, *RECORD)

    assert (json.loads(result.stdout)["error"] or {}).get("code") == "EVALUATION_REFUSED", result.stdout
    assert stand_in.sent == [] and block_cassettes(world) == []


@pytest.mark.parametrize("other", [["--breakdown"], ["--check-sample"], ["--holdout-scan-hits"]])
def test_blocks_measure_the_first_sample_alone(
    world: SyntheticRun, sample: tuple[Path, Path], stand_in: BedrockStandIn, other: list[str]
) -> None:
    result = evaluate(world, sample, "--blocks", *other)

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert json.loads(result.stdout)["error"]["code"] == "BLOCKS_FIRST_SAMPLE_ALONE"
    assert stand_in.routers == 0


def test_the_stages_are_looked_up_under_the_routing_files_model_for_their_route(world: SyntheticRun) -> None:
    container = ServiceContainer(settings_loader=load_settings)
    example = RoutingPolicy.load(EXAMPLE_ROUTING_FILE)

    default = container.landscape_model_stage(ModelMode.REPLAY, 1)
    on_route = container.landscape_model_stage(ModelMode.REPLAY, 1, route=TaskClass.DEEP_AUDIT)
    blocks = container.landscape_block_stage(ModelMode.REPLAY, route=TaskClass.DEEP_AUDIT)

    assert (
        default.model_id == example.route_for(TaskClass.HIGH_VOLUME).model_id == "anthropic.claude-haiku-5-5"
    )
    assert on_route.model_id == blocks.model_id == example.route_for(TaskClass.DEEP_AUDIT).model_id
    assert on_route.model_id == "anthropic.claude-opus-5-5"
