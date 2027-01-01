"""`debate-research landscape report`, run the way an operator runs it (`v1-e32-t05`).

Through Typer's `CliRunner` against the real application and composition root, over `synthetic26`
(:mod:`debate_core.testing.landscape_run`), with the real S3 adapter over moto for `--publish`. Dev
and prod name different moto buckets, so a publish that went to the wrong one shows. The counts are
the fixture table's, worked out by hand in that module's docstring.

Nothing here reaches AWS: moto answers botocore in-process and sockets are disabled.
"""

from __future__ import annotations

import asyncio
import dataclasses
import functools
import hashlib
import json
import logging
import os
import shlex
import shutil
from array import array
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import boto3
import pytest
from moto import mock_aws
from pydantic import BaseModel
from tests.fixtures.model_routing import EXAMPLE_ROUTING_FILE
from typer.testing import CliRunner, Result

import debate_cli.commands.landscape as landscape_module
import debate_cli.container as container_module
import debate_core.application.landscape_run as landscape_run_module
from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_core.application import landscape_scan
from debate_core.application.caselist.run_state_restore import RESTORED_COPY_MARKER, RestoredCopyMarker
from debate_core.application.coach_sample_labels_file import digest_line, digest_path, labels_digest
from debate_core.application.errors import (
    ModelAccessDenied,
    ModelRequestRejected,
    ModelUnavailableError,
    ProviderError,
    ProviderRateLimited,
)
from debate_core.application.landscape_model_evaluation import (
    BatchBreakdown,
    EvaluationBreakdown,
    FormatEvaluation,
)
from debate_core.application.landscape_model_stage import ModelClassificationStage, ParsedStoreCardTexts
from debate_core.application.landscape_page_sizes import measure_landscape_pages
from debate_core.application.landscape_report import CIRCUIT_WIDE_FILES, SCHOOL_VIEW_FILES
from debate_core.application.landscape_run import BUNDLE_FILES, LandscapeRunService, PositionClassifier
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.ports.classification_store import ClassificationStore
from debate_core.application.ports.suppression import ReasonCode, SuppressionAction, SuppressionEntry
from debate_core.application.position_classification import ClassificationRun, PositionClassificationService
from debate_core.application.review_queue_order import QueueOrderModelFile, model_file_text
from debate_core.application.settings import load_settings
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.application.sync_runs import (
    SYNC_RUN_LOG_FILENAME,
    StageEntry,
    SyncRunLog,
    SyncRunOutcome,
    SyncRunRecord,
)
from debate_core.arguments.landscape.evaluation_breakdown import (
    CardBreakdown,
    CardOutcome,
    DeterministicPlacement,
    LabelledScore,
)
from debate_core.arguments.landscape.model_stage import DEFAULT_BATCH_SIZE, NameScan
from debate_core.arguments.landscape.queue_order import QueueOrderModel
from debate_core.arguments.landscape.render import FIXED_LINES
from debate_core.arguments.landscape.scan_hits import HitField, HitKind, ScanHit
from debate_core.domain.landscape_classification import ModelStancedPositionAnswers, Stance
from debate_core.domain.landscape_pages import PAGE_FRAME_ALLOWANCE
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, TaskClass
from debate_core.integrations.docx_parser import DebateDocxParser
from debate_core.integrations.landscape.classification_store import (
    placements_path,
    queue_order_model_path,
    review_queue_path,
)
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_run import (
    SYNTHETIC_RUN_CASELIST,
    SYNTHETIC_RUN_TODAY,
    SYNTHETIC_RUN_TOPIC,
    SyntheticRun,
    plant_synthetic_run,
)
from debate_core.testing.landscape_store import PARSER_VERSION

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

runner = CliRunner()

CASELIST = SYNTHETIC_RUN_CASELIST
DEV_BUCKET = "debate-dev-evidence-moto"
PROD_BUCKET = "debate-prod-evidence-moto"
PROFILES = {"dev": "debate-dev-evidence", "prod": "debate-prod-evidence"}
BUNDLE = (
    "positions.csv",
    "top_cards.csv",
    "impact_cards.csv",
    "trends.csv",
    "schools.csv",
    "school_rounds.csv",
    "schools.md",
    "report.md",
)
KEYS = [f"reports/landscape/{CASELIST}/2026-09-15/{name}" for name in BUNDLE]
PLANTED_TOURNAMENT = {("neg-two", 0): "At Thistle Open, new spending triggers a crowd-out"}
TEXT_CACHES = {
    Path("landscape") / "plan_texts" / f"{CASELIST}.jsonl",
    Path("landscape") / "analytic_texts" / f"{CASELIST}.jsonl",
}
"""The plan-text and analytic-text caches: all a dry run writes (`v1-e32-t30`)."""


def _installation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, world: SyntheticRun) -> None:
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    config = tmp_path / "aws-config"
    config.write_text(
        "".join(f"[profile {p}]\nregion = us-east-1\n" for p in PROFILES.values()), encoding="utf-8"
    )
    credentials = tmp_path / "aws-credentials"
    credentials.write_text(
        "".join(
            f"[{p}]\naws_access_key_id = testing\naws_secret_access_key = testing\n"
            for p in PROFILES.values()
        ),
        encoding="utf-8",
    )
    for name, value in {
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_SESSION_TOKEN": "testing",
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_EC2_METADATA_DISABLED": "true",
        "AWS_CONFIG_FILE": str(config),
        "AWS_SHARED_CREDENTIALS_FILE": str(credentials),
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    for environment, bucket in (("dev", DEV_BUCKET), ("prod", PROD_BUCKET)):
        (profiles / f"{environment}.toml").write_text(
            f'[storage]\ndata_dir = "{world.data_dir}"\n'
            f'[storage.s3]\nbucket = "{bucket}"\nregion = "us-east-1"\n'
            f'aws_profile = "{PROFILES[environment]}"\n'
            f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 1.0\n',
            encoding="utf-8",
        )
    (profiles / "test.toml").write_text(
        f'allow_network = false\n[providers]\nenabled = []\n[storage]\ndata_dir = "{world.data_dir}"\n'
        f'[models]\nrouting_file = "{EXAMPLE_ROUTING_FILE}"\nbudget_usd_daily = 0.0\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("DEBATE_PROFILE_DIR", str(profiles))
    monkeypatch.setenv("DEBATE_ENV", "dev")


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SyntheticRun:
    planted = plant_synthetic_run(tmp_path / "world")
    _installation(monkeypatch, tmp_path, planted)
    return planted


@pytest.fixture
def planted_world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SyntheticRun:
    """`synthetic26` with the tournament `Thistle Open` in a tag every report lists.

    Since `v1-e32-t28` the report withholds a tag holding a team code, and quotes one holding a
    tournament's words, which the scan before sharing looks for.
    """
    planted = plant_synthetic_run(tmp_path / "world", planted_tags=PLANTED_TOURNAMENT)
    _installation(monkeypatch, tmp_path, planted)
    return planted


@pytest.fixture(autouse=True)
def pinned_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two days after the newest snapshot, so the report is current."""
    moment = datetime(
        SYNTHETIC_RUN_TODAY.year, SYNTHETIC_RUN_TODAY.month, SYNTHETIC_RUN_TODAY.day, 9, tzinfo=UTC
    )
    monkeypatch.setattr(container_module, "_utc_now", lambda: moment)


@pytest.fixture
def buckets() -> Iterator[S3Client]:
    with mock_aws():
        client: S3Client = boto3.client("s3", region_name="us-east-1")  # pyright: ignore[reportUnknownMemberType]
        for bucket in (DEV_BUCKET, PROD_BUCKET):
            client.create_bucket(Bucket=bucket)
        yield client


def _keys(client: S3Client, bucket: str) -> list[str]:
    listed = client.list_objects_v2(Bucket=bucket)
    return sorted(item["Key"] for item in listed.get("Contents", []))  # pyright: ignore[reportTypedDictNotRequiredAccess]


def landscape(world: SyntheticRun, *arguments: str, json_output: bool = True) -> Result:
    command = ["--json"] if json_output else []
    command += ["landscape", "report", "--config-dir", str(world.config_dir), *arguments]
    return runner.invoke(create_app(), command)


def _data(result: Result) -> dict[str, Any]:
    return json.loads(result.stdout)["data"]


def _error(result: Result) -> dict[str, Any]:
    return json.loads(result.stdout)["error"]


# ------------------------------------------------------------------------------------------------
# ac1: the bundle and the JSON
# ------------------------------------------------------------------------------------------------


def test_report_writes_the_bundle_and_json_names_paths_counts_methods_and_model_calls(
    world: SyntheticRun,
) -> None:
    result = landscape(world, "--caselist", CASELIST, "--no-publish", "--model-mode", "none")

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    directory = world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15"
    assert data["paths"] == {
        "directory": str(directory),
        "files": [str(directory / name) for name in BUNDLE],
    }
    assert all(Path(path).is_file() for path in data["paths"]["files"])
    assert (data["snapshot"], data["topic_id"], data["model_mode"], data["model_calls"]) == (
        "2026-09-15",
        SYNTHETIC_RUN_TOPIC,
        "none",
        0,
    )
    assert data["classification"]["cards_by_method"] == {"ALIAS": 7, "UNPLACED": 2}
    counts = data["counts"]
    assert (counts["sources"], counts["cards"], counts["cards_counted"], counts["positions"]) == (4, 9, 7, 4)
    assert (counts["rounds"], counts["teams"], counts["aff_rounds"], counts["aff_rounds_unidentified"]) == (
        4,
        3,
        2,
        0,
    )
    assert data["staleness"]["stale"] is False
    assert data["staleness"]["failed_run"] is None
    assert data["publish"] is None
    assert data["scan"] == {
        "hits": [],
        "not_yet_accepted": 0,
        "digest": data["scan"]["digest"],
        "accepted_now": False,
        "acceptance_log": None,
        "exempted": [],
    }
    assert data["notice"] is None


def test_the_review_queues_order_line_says_it_is_off_without_a_model_and_on_with_one(
    world: SyntheticRun,
) -> None:
    """`v1-e32-t26`: the container reads the order model under the data directory; nothing is placed by it."""
    off = (
        "Review queue order: off, today's order kept: no review-order model is trained for "
        f"{CASELIST} on {SYNTHETIC_RUN_TOPIC} (`scripts/compare_local_classifier.py train-queue-order`)."
    )
    first = landscape(world, "--caselist", CASELIST, "--no-publish")
    assert first.exit_code == ExitCode.OK, first.output
    assert _data(first)["review_queue"]["order"] == off
    text = landscape(world, "--caselist", CASELIST, "--no-publish", json_output=False)
    assert text.exit_code == ExitCode.OK, text.output
    assert off in text.output.splitlines()

    entries = asyncio.run(LocalParsedStore(world.data_dir).read_entries(CASELIST, PARSER_VERSION))
    model = QueueOrderModel(
        classes=("single-payer-aff", "spending-da"),
        vocabulary=("t:spending",),
        idf=array("d", [1.0]),
        coefficients=array("d", [1.0]),
        intercepts=(0.0,),
        suggest_from=0.5,
    )
    model_file = QueueOrderModelFile(
        caselist=CASELIST,
        version=PARSER_VERSION,
        topic_id=SYNTHETIC_RUN_TOPIC,
        taxonomy_version="1.0.0",
        through=None,
        seed=21,
        trained_cards=7,
        sources=tuple(sorted(entry.source_sha256 for entry in entries)),
        suppressed_at_build=(),
        model=model,
    )
    path = queue_order_model_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC)
    path.parent.mkdir(parents=True)
    path.write_text(model_file_text(model_file), encoding="utf-8")
    second = landscape(world, "--caselist", CASELIST, "--no-publish")
    assert second.exit_code == ExitCode.OK, second.output
    assert _data(second)["review_queue"]["order"] == (
        "Review queue order: by the local proxy model's confidence, highest first (trained on 7 cards); "
        "a suggestion is shown at 0.50 or above; nothing is placed by it."
    )
    assert (
        _data(second)["classification"]["cards_by_method"]
        == _data(first)["classification"]["cards_by_method"]
    )
    assert _data(second)["counts"] == _data(first)["counts"]


def test_the_command_identifies_each_aff_round_through_t09s_plan_texts(world: SyntheticRun) -> None:
    """`aff-two` names single payer only in its plan text; `aff-one` places a card under it."""
    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert data["aff_assignments"] == 1
    assert data["aff_identification"] == {"PLACED_CARD": 1, "PLAN_TEXT": 1}
    assert (world.data_dir / "landscape" / "plan_texts" / f"{CASELIST}.jsonl").is_file()


def test_the_command_reads_the_analytic_texts_into_report_md(world: SyntheticRun) -> None:
    """`v1-e32-t11`'s seam is wired: the files are read into their own cache, and report.md has the sections.

    Only `aff-two` has bytes in the blob store, and it holds a plan text and no CP text, alternative or
    overview, so each section says it found none.
    """
    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    assert (world.data_dir / "landscape" / "analytic_texts" / f"{CASELIST}.jsonl").is_file()
    report = (world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15" / "report.md").read_text(
        encoding="utf-8"
    )
    assert "## Counterplan texts, alternatives and roles of the ballot" in report
    assert "No CP text was placed under a CP the team reads." in report
    assert "No overview was placed under a position the team reads." in report


def test_report_prints_counts_and_where_it_wrote_for_a_person(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    assert "Sources 4; cards 9, 7 counted (77.8%); by method: ALIAS 7, UNPLACED 2." in result.stdout
    assert "Scan: 0 hit(s), 0 not yet accepted." in result.stdout


def test_a_model_mode_the_command_does_not_offer_is_a_usage_error(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--model-mode", "record")

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert not (world.data_dir / "reports").exists()


# ------------------------------------------------------------------------------------------------
# v1-e32-t07: the model stage
#
# synthetic26 leaves 2 of its 9 cards unplaced (the run above), each its own fingerprint. The stage is
# built over a scripted router that places every card it is asked about under spending-da at 0.8.
# ------------------------------------------------------------------------------------------------


SCRIPTED_MODEL = "fake-model"
"""The model the scripted routers answer as: the stand-in stage is looked up under it, as the container's
stage is looked up under its route's model (`v1-e32-t66`)."""


class _PlacesEverything(ScriptedModelRouter):
    parsed_dirs: list[Path | None]
    """The parsed store each stage this router was built into reads card texts from (`v1-e40-t17`)."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        items = json.loads(str(prompt.variables["items"]))
        self.enqueue(
            {
                "answers": [
                    {
                        "item": item["item"],
                        "position_id": "spending-da",
                        "confidence": 0.8,
                        "rationale": "a reason",
                        **({"stance": "reads"} if issubclass(schema, ModelStancedPositionAnswers) else {}),
                    }
                    for item in items
                ]
            }
        )
        return await super().generate_structured(task_class, prompt, schema, params)


@pytest.fixture
def model_router(monkeypatch: pytest.MonkeyPatch) -> _PlacesEverything:
    router = _PlacesEverything(model_id=SCRIPTED_MODEL)
    _wire_model_stage(monkeypatch, router)
    return router


def _wire_model_stage(
    monkeypatch: pytest.MonkeyPatch, router: _PlacesEverything, *, batch_size: int = DEFAULT_BATCH_SIZE
) -> None:
    """Build every replay model stage of the run over `router`, asking `batch_size` cards a call."""
    router.parsed_dirs = []
    registry = PromptRegistry.load(Path(__file__).resolve().parents[3] / "prompts")

    def stage(
        self: container_module.ServiceContainer,
        mode: ModelMode,
        max_items: int,
        *,
        parsed_dir: Path | None = None,
        **_: object,
    ) -> ModelClassificationStage:
        assert mode is ModelMode.REPLAY
        router.parsed_dirs.append(parsed_dir)
        return ModelClassificationStage(
            StructuredOutputGuard(router, registry),
            ParsedStoreCardTexts(LocalParsedStore(parsed_dir or self.settings.storage.data_dir)),
            max_items=max_items,
            batch_size=batch_size,
            model_id=SCRIPTED_MODEL,
        )

    monkeypatch.setattr(container_module.ServiceContainer, "landscape_model_stage", stage)


def test_replay_runs_the_model_stage_on_the_unplaced_cards_and_counts_it(
    world: SyntheticRun, model_router: _PlacesEverything
) -> None:
    result = landscape(world, "--caselist", CASELIST, "--no-publish", "--model-mode", "replay")

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert (data["model_mode"], data["model_calls"]) == ("replay", 1)
    assert data["classification"]["cards_by_method"] == {"ALIAS": 7, "MODEL": 2}
    model = data["classification"]["model"]
    assert (model["prompt_version"], model["asked"], model["held_back"], model["refused"]) == (
        "1.3.1",
        2,
        0,
        {},
    )
    assert len(model_router.calls) == 1


def test_replay_over_its_card_limit_exits_1_after_caching_what_it_asked(
    world: SyntheticRun, model_router: _PlacesEverything
) -> None:
    result = landscape(
        world, "--caselist", CASELIST, "--no-publish", "--model-mode", "replay", "--max-model-items", "1"
    )

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (
        error["code"],
        error["details"]["sent"],
        error["details"]["allowed"],
        error["details"]["held_back"],
    ) == (
        "MODEL_BUDGET_EXCEEDED",
        1,
        1,
        1,
    )
    assert review_queue_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC).is_file()
    assert not (world.data_dir / "reports").exists()

    again = landscape(
        world, "--caselist", CASELIST, "--no-publish", "--model-mode", "replay", "--max-model-items", "1"
    )
    assert again.exit_code == ExitCode.OK, again.output
    model = _data(again)["classification"]["model"]
    assert (model["asked"], model["cached"], model["held_back"]) == (1, 1, 0)
    assert len(model_router.calls) == 2


def test_a_dry_run_in_replay_asks_nothing_and_counts_what_it_would(
    world: SyntheticRun, model_router: _PlacesEverything
) -> None:
    result = landscape(
        world, "--caselist", CASELIST, "--dry-run", "--model-mode", "replay", "--max-model-items", "1"
    )

    assert result.exit_code == ExitCode.OK, result.output
    model = _data(result)["classification"]["model"]
    assert (model["asked"], model["held_back"], model["calls"]) == (1, 1, 0)
    assert model_router.calls == []


# ------------------------------------------------------------------------------------------------
# v1-e32-t32: a model stage stopped partway is retryable when its cause is
#
# The stage asks one card a call, so synthetic26's two unplaced cards are two calls: the first is
# answered and cached, and the second meets `stop`, an error as the Bedrock adapter raises it.
# ------------------------------------------------------------------------------------------------


class _StopsAfterTheFirstCall(_PlacesEverything):
    stop: ProviderError | None = None
    """What every call after the first raises; None answers every call."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if self.stop is not None and self.calls:
            self.enqueue(self.stop)
            return await ScriptedModelRouter.generate_structured(self, task_class, prompt, schema, params)
        return await super().generate_structured(task_class, prompt, schema, params)


@pytest.fixture
def stopping_router(monkeypatch: pytest.MonkeyPatch) -> _StopsAfterTheFirstCall:
    router = _StopsAfterTheFirstCall(model_id=SCRIPTED_MODEL)
    _wire_model_stage(monkeypatch, router, batch_size=1)
    return router


def _asked(router: ScriptedModelRouter) -> list[list[dict[str, Any]]]:
    """Each call's cards as the model was shown them, without the label that numbers them in a call."""
    return [
        [
            {key: value for key, value in item.items() if key != "item"}
            for item in json.loads(str(call.prompt.variables["items"]))
        ]
        for call in router.calls
    ]


def _replay(world: SyntheticRun) -> Result:
    return landscape(world, "--caselist", CASELIST, "--no-publish", "--model-mode", "replay")


@pytest.mark.parametrize(
    ("stop", "cause_code"),
    [
        (ProviderRateLimited("bedrock", "fake-model: ThrottlingException"), "PROVIDER_RATE_LIMITED"),
        (
            ModelUnavailableError("bedrock", "fake-model", "ServiceUnavailableException"),
            "PROVIDER_UNAVAILABLE",
        ),
    ],
    ids=["throttled", "model-unavailable"],
)
def test_a_landscape_model_stage_stopped_by_a_retryable_cause_exits_3_with_the_causes_code(
    world: SyntheticRun, stopping_router: _StopsAfterTheFirstCall, stop: ProviderError, cause_code: str
) -> None:
    stopping_router.stop = stop

    result = _replay(world)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["exit_code"]) == ("MODEL_STAGE_INTERRUPTED", 3)
    assert (error["details"]["cause_code"], error["details"]["sent"], error["details"]["unanswered"]) == (
        cause_code,
        1,
        1,
    )
    assert review_queue_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC).is_file()
    assert not (world.data_dir / "reports").exists()


@pytest.mark.parametrize(
    ("stop", "cause_code"),
    [
        (
            ModelAccessDenied("bedrock", "fake-model", "AccessDeniedException: not granted"),
            "MODEL_ACCESS_DENIED",
        ),
        (
            ModelRequestRejected("bedrock", "fake-model", "ValidationException", "temperature is refused"),
            "MODEL_REQUEST_REJECTED",
        ),
    ],
    ids=["access-denied", "request-rejected"],
)
def test_a_landscape_model_stage_stopped_by_a_refused_call_exits_1_with_the_causes_code(
    world: SyntheticRun, stopping_router: _StopsAfterTheFirstCall, stop: ProviderError, cause_code: str
) -> None:
    stopping_router.stop = stop

    result = _replay(world)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["exit_code"], error["details"]["cause_code"]) == (
        "MODEL_STAGE_INTERRUPTED",
        1,
        cause_code,
    )


#: The keys a stopped stage puts in `error.details` (`v1-e32-t32`); `retry_after_seconds` joins them
#: only when the cause is a rate limit that said how long to wait (`v1-e32-t33`).
STOP_KEYS = {"error", "cause_code", "sent", "unanswered"}

#: A stop as the Bedrock adapter raises each cause, its code, and the wait it stated. Bedrock's
#: throttling states none today, so the first case is a rate limit from a provider that sends one.
STOPS_A_RETRY_MAY_CURE = [
    (
        ProviderRateLimited("bedrock", "fake-model: ThrottlingException", retry_after_seconds=12.5),
        "PROVIDER_RATE_LIMITED",
        12.5,
    ),
    (ProviderRateLimited("bedrock", "fake-model: ThrottlingException"), "PROVIDER_RATE_LIMITED", None),
    (
        ModelUnavailableError("bedrock", "fake-model", "ServiceUnavailableException"),
        "PROVIDER_UNAVAILABLE",
        None,
    ),
]
STOPS_A_RETRY_MAY_CURE_IDS = ["throttled-with-a-wait", "throttled-without-one", "model-unavailable"]


@pytest.mark.parametrize(
    ("stop", "cause_code", "wait"), STOPS_A_RETRY_MAY_CURE, ids=STOPS_A_RETRY_MAY_CURE_IDS
)
def test_a_throttled_landscape_model_stage_says_how_long_to_wait_only_when_the_cause_does(
    world: SyntheticRun,
    stopping_router: _StopsAfterTheFirstCall,
    stop: ProviderError,
    cause_code: str,
    wait: float | None,
) -> None:
    """`retry_after_seconds` is left out, not null, when the cause stated no wait (`v1-e32-t33`)."""
    stopping_router.stop = stop

    result = _replay(world)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    details = _error(result)["details"]
    assert set(details) == STOP_KEYS | ({"retry_after_seconds"} if wait is not None else set())
    assert (details["cause_code"], details.get("retry_after_seconds")) == (cause_code, wait)


def test_a_rerun_after_a_throttled_landscape_model_stage_asks_only_about_the_cards_not_cached(
    world: SyntheticRun, stopping_router: _StopsAfterTheFirstCall
) -> None:
    stopping_router.stop = ProviderRateLimited("bedrock", "fake-model: ThrottlingException")
    stopped = _replay(world)
    assert stopped.exit_code == ExitCode.RETRIEVAL_FAILURE, stopped.output
    answered, throttled = _asked(stopping_router)
    assert len(answered) == len(throttled) == 1
    assert answered != throttled

    stopping_router.stop = None
    stopping_router.calls.clear()
    again = _replay(world)

    assert again.exit_code == ExitCode.OK, again.output
    assert _asked(stopping_router) == [throttled]
    model = _data(again)["classification"]["model"]
    assert (model["asked"], model["cached"], model["calls"]) == (1, 1, 1)
    assert _data(again)["classification"]["cards_by_method"] == {"ALIAS": 7, "MODEL": 2}


OPEN_QUESTIONS_TABLE = (
    "## Open questions\n\n"
    "| # | Question | Status | Who resolves it | What it blocks |\n|---|---|---|---|---|\n"
)


def test_live_is_refused_while_the_policy_leaves_question_four_open(
    world: SyntheticRun, model_router: _PlacesEverything, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    checkout = tmp_path / "checkout"
    (checkout / "docs" / "policies").mkdir(parents=True)
    (checkout / "docs" / "policies" / "caselist-data-use.md").write_text(
        OPEN_QUESTIONS_TABLE + "| 4 | The provider's no-retention terms | **Open** | Operator | E32 gate |\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(landscape_module, "find_repository_root", lambda *_: checkout)

    result = landscape(world, "--caselist", CASELIST, "--no-publish", "--model-mode", "live")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["details"]["open_question"]) == ("MODEL_USE_NOT_YET_ALLOWED", 4)
    assert model_router.calls == []
    assert not (world.data_dir / "landscape").exists()


def test_the_container_builds_the_model_stage_from_the_committed_prompt(world: SyntheticRun) -> None:
    container = container_module.ServiceContainer(settings_loader=lambda: load_settings(environment="test"))
    built = container.landscape_model_stage(ModelMode.REPLAY, 7)

    assert (built.prompt_id, built.prompt_version, built.max_items) == (
        "landscape.classify_position",
        "1.3.1",
        7,
    )


def test_out_inside_a_checkout_is_refused(world: SyntheticRun) -> None:
    inside = Path(__file__).resolve().parent / "landscape-out"
    result = landscape(world, "--caselist", CASELIST, "--out", str(inside))

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert not inside.exists()


# ------------------------------------------------------------------------------------------------
# v1-e32-t12: the bundle's files (eight since v1-e32-t54), the trends and the school view
#
# Worked by hand from the fixture table in `debate_core.testing.landscape_run`. The 2026-09-15
# window's rounds are `neg-two` and `aff-two`, both Harrowgate Prep's; the 2026-09-08 window's are
# `aff-one` and `neg-one`. So each window has one team disclosing on each side, and:
#
# * single payer: aff-one's placed card before, aff-two's plan text now: 1 of 1 both weeks, STEADY;
# * costs advantage: aff-one before, aff-two now: 1 of 1 both weeks, STEADY;
# * spending DA: neg-one before, neg-two now: 1 of 1 both weeks, STEADY;
# * states CP: neg-one before, nobody now: down 100 points, but one team is under the floor of
#   three, so STEADY and held back.
#
# The school view is a row per team, side and position: Quillmere's aff single payer and costs
# advantage, Brindle Valley's neg spending DA and states CP, Harrowgate's aff single payer and costs
# advantage and neg spending DA. Seven rows, three schools, three team codes.
# ------------------------------------------------------------------------------------------------

BUNDLE_MARKS = [
    ("positions.csv", "circuit_wide"),
    ("top_cards.csv", "circuit_wide"),
    ("impact_cards.csv", "circuit_wide"),
    ("trends.csv", "circuit_wide"),
    ("schools.csv", "school_view"),
    ("school_rounds.csv", "school_view"),
    ("schools.md", "school_view"),
    ("report.md", "circuit_wide"),
]
FICTIONAL_IDENTITIES = (
    "Quillmere",
    "Brindle",
    "Harrowgate",
    "Lantern Classic",
    "Thistle Open",
    '"QW"',
    '"PX"',
)


def _flat(text: str) -> str:
    """`text` with Rich's panel borders gone and its whitespace run together, as a person reads it."""
    return " ".join(text.replace("│", " ").split())


def test_json_marks_each_of_the_bundle_files_circuit_wide_or_school_view(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    directory = world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15"
    assert _data(result)["bundle"] == [
        {"name": name, "path": str(directory / name), "view": view} for name, view in BUNDLE_MARKS
    ]


def test_the_bundle_files_are_t04s_constants_not_a_copy() -> None:
    """The hand-written list above is the bundle t04 made, split as t04 splits it."""
    assert [name for name, _ in BUNDLE_MARKS] == list(BUNDLE_FILES)
    assert {name for name, view in BUNDLE_MARKS if view == "circuit_wide"} == set(CIRCUIT_WIDE_FILES)
    assert {name for name, view in BUNDLE_MARKS if view == "school_view"} == set(SCHOOL_VIEW_FILES)


def test_json_counts_the_trend_rows_by_label_and_the_rows_the_team_floor_held_back(
    world: SyntheticRun,
) -> None:
    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["trends"] == {
        "rows_by_label": {"NEW": 0, "RISING": 0, "FALLING": 0, "STEADY": 4},
        "held_back_by_team_floor": 1,
    }


def test_json_counts_the_school_view_and_names_no_school(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["school_view"] == {"schools": 3, "team_codes": 3, "rows": 7}
    for identity in FICTIONAL_IDENTITIES:
        assert identity not in result.stdout, identity


def test_the_first_window_on_a_topic_is_all_new_and_holds_nothing_back(world: SyntheticRun) -> None:
    """At 2026-09-08 there is no earlier window: its four positions are NEW (single payer, costs
    advantage, spending DA, states CP), and the school view is Quillmere's two rows and Brindle
    Valley's two."""
    result = landscape(world, "--caselist", CASELIST, "--snapshot", "2026-09-08")

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert data["trends"] == {
        "rows_by_label": {"NEW": 4, "RISING": 0, "FALLING": 0, "STEADY": 0},
        "held_back_by_team_floor": 0,
    }
    assert data["tournament_entry_snapshots"] == []
    assert data["school_view"] == {"schools": 2, "team_codes": 2, "rows": 4}


def test_report_tells_a_person_which_files_name_schools_and_counts_trends_and_schools(
    world: SyntheticRun,
) -> None:
    result = landscape(world, "--caselist", CASELIST, json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    directory = world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15"
    lines = result.stdout.splitlines()
    assert "Trends: NEW 0, RISING 0, FALLING 0, STEADY 4; 1 held back by the team floor." in lines
    assert "School view: 3 school(s), 3 team code(s), 7 row(s)." in lines
    wrote = lines.index(f"Wrote 8 files to {directory}:")
    assert lines[wrote + 1 : wrote + 3] == [
        "  circuit-wide: positions.csv, top_cards.csv, impact_cards.csv, trends.csv, report.md",
        "  school view, naming schools and team codes: schools.csv, school_rounds.csv, schools.md",
    ]
    for identity in ("Quillmere", "Brindle", "Harrowgate"):
        assert identity not in result.stdout, identity


def test_a_dry_run_tells_a_person_the_bundle_files_it_would_write(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--dry-run", json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    directory = world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15"
    lines = result.stdout.splitlines()
    would = lines.index(f"Dry run: the bundle is not written; its 8 files would go to {directory}:")
    assert lines[would + 1 : would + 3] == [
        "  circuit-wide: positions.csv, top_cards.csv, impact_cards.csv, trends.csv, report.md",
        "  school view, naming schools and team codes: schools.csv, school_rounds.csv, schools.md",
    ]
    assert not (world.data_dir / "reports").exists()


def test_help_names_the_bundle_files_and_which_name_schools() -> None:
    result = runner.invoke(create_app(), ["landscape", "report", "--help"])

    assert result.exit_code == ExitCode.OK, result.output
    shown = _flat(result.stdout)
    assert (
        "Circuit-wide: report.md, positions.csv, top_cards.csv, impact_cards.csv, trends.csv. "
        "School view, naming schools and team codes: schools.csv, school_rounds.csv, schools.md."
    ) in shown


def test_the_module_docstring_names_the_bundle_files() -> None:
    documented = _flat(landscape_module.__doc__ or "")

    assert "eight files" in documented
    for name in BUNDLE_FILES:
        assert f"`{name}`" in documented, name
    assert "`report.md`, `positions.csv`, `top_cards.csv` and `impact_cards.csv`, under" not in documented


# ------------------------------------------------------------------------------------------------
# v1-e32-t12 ac3 (the PM's amendment from v1-e34-t32's ruling 4): a failed latest run
#
# Synthetic run logs in the installation's data directory, as `caselist pull` writes them. Each
# record's reason or message names the fixture's fictional school and a disclosure path, which must
# not reach the output; the hook's sentence, which the command prints as it is, holds neither.
# ------------------------------------------------------------------------------------------------

FAILED_RUN_ID = "20260916T060000Z"
LEAKY = "HTTP 403 for Harrowgate Prep/PX/Harrowgate Prep-PX-Neg-Thistle Open-Round 2.docx"


def _logged(world: SyntheticRun, record: SyncRunRecord) -> None:
    SyncRunLog(world.data_dir / SYNC_RUN_LOG_FILENAME).append(record)


def _failed_run(**fields: Any) -> SyncRunRecord:
    started = datetime(2026, 9, 16, 6, tzinfo=UTC)
    return SyncRunRecord(
        run_id=FAILED_RUN_ID,
        environment="dev",
        mode="run",
        started_at=started,
        finished_at=started,
        outcome=SyncRunOutcome.FAILED,
        caselists=(CASELIST,),
        **fields,
    )


def test_a_run_that_failed_at_a_stage_prints_the_hooks_sentence_on_the_status_line(
    world: SyntheticRun,
) -> None:
    _logged(
        world,
        _failed_run(
            deferred_by_caselist={CASELIST: 0},
            stages=(
                StageEntry(stage="download", outcome="failed", reason=LEAKY),
                StageEntry(stage="import", outcome="skipped"),
            ),
        ),
    )

    shown = landscape(world, "--caselist", CASELIST, json_output=False)
    machine = landscape(world, "--caselist", CASELIST)

    assert shown.exit_code == ExitCode.OK, shown.output
    assert (
        "STALE: newest snapshot 2026-09-15, 2 day(s) old, 0 archive(s) awaiting download. "
        "The latest sync run of this caselist, 20260916T060000Z, failed at its download stage."
    ) in shown.stdout.splitlines()
    assert machine.exit_code == ExitCode.OK, machine.output
    staleness = _data(machine)["staleness"]
    assert staleness["stale"] is True
    assert staleness["failed_run"] == {
        "run_id": FAILED_RUN_ID,
        "stages": ["download"],
        "stopped_before_stages": False,
        "error_class": None,
    }
    for result in (shown, machine):
        for part in ("Harrowgate", ".docx", "HTTP 403"):
            assert part not in result.stdout, part


def test_a_run_that_stopped_before_its_stages_names_its_error_class_and_never_its_message(
    world: SyntheticRun,
) -> None:
    _logged(world, _failed_run(error_class="CaselistAuthExpired", error_message=LEAKY))

    shown = landscape(world, "--caselist", CASELIST, json_output=False)
    machine = landscape(world, "--caselist", CASELIST)

    assert shown.exit_code == ExitCode.OK, shown.output
    assert (
        "STALE: newest snapshot 2026-09-15, 2 day(s) old, 0 archive(s) awaiting download. "
        "The latest sync run of this caselist, 20260916T060000Z, stopped before its stages "
        "(CaselistAuthExpired)."
    ) in shown.stdout.splitlines()
    assert machine.exit_code == ExitCode.OK, machine.output
    assert _data(machine)["staleness"]["failed_run"] == {
        "run_id": FAILED_RUN_ID,
        "stages": [],
        "stopped_before_stages": True,
        "error_class": "CaselistAuthExpired",
    }
    for result in (shown, machine):
        for part in ("Harrowgate", ".docx", "HTTP 403"):
            assert part not in result.stdout, part


# ------------------------------------------------------------------------------------------------
# ac2: refusals
# ------------------------------------------------------------------------------------------------


def test_an_unknown_caselist_exits_2_with_the_known_caselists(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", "hsnope26")

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    error = _error(result)
    assert (error["code"], error["details"]["known"]) == ("UNKNOWN_CASELIST", [CASELIST])


def test_an_unknown_snapshot_exits_2_with_the_known_snapshots(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--snapshot", "2026-09-09")

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    error = _error(result)
    assert (error["code"], error["details"]["known"]) == ("UNKNOWN_SNAPSHOT", ["2026-09-08", "2026-09-15"])


def test_a_caselist_topics_yaml_does_not_map_exits_2_naming_the_file(world: SyntheticRun) -> None:
    topics = world.config_dir / "topics.yaml"
    topics.write_text(topics.read_text(encoding="utf-8").replace("from: 2026-09-01", "from: 2026-10-01"))

    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    error = _error(result)
    assert (error["code"], error["details"]["file_to_edit"]) == ("NO_TOPIC_MAPPING", str(topics))
    assert error["hint"] == f"Edit {topics}."


class _SendsToTheModel:
    def __init__(self, inner: PositionClassifier) -> None:
        self._inner = inner

    async def classify(self, reading: SeedReading) -> ClassificationRun:
        import dataclasses

        run = await self._inner.classify(reading)
        return dataclasses.replace(run, counts=dataclasses.replace(run.counts, model_items=3, model_calls=1))


def test_publish_over_the_model_budget_exits_1_after_the_review_queue_without_publishing(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    taxonomies = YamlTaxonomyRepository.load(world.config_dir)

    def classifier(store: ClassificationStore) -> PositionClassifier:
        return _SendsToTheModel(PositionClassificationService(taxonomies=taxonomies, store=store))

    monkeypatch.setattr(
        container_module, "LandscapeRunService", functools.partial(LandscapeRunService, classifier=classifier)
    )

    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["details"]["sent"], error["details"]["allowed"]) == (
        "MODEL_BUDGET_EXCEEDED",
        3,
        0,
    )
    assert review_queue_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC).is_file()
    assert not (world.data_dir / "reports").exists()
    assert _keys(buckets, DEV_BUCKET) == []


# ------------------------------------------------------------------------------------------------
# ac3: publishing against moto
# ------------------------------------------------------------------------------------------------


def test_publish_puts_the_bundle_under_reports_landscape_in_the_dev_bucket(
    world: SyntheticRun, buckets: S3Client
) -> None:
    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.OK, result.output
    assert _keys(buckets, DEV_BUCKET) == sorted(KEYS)
    assert _keys(buckets, PROD_BUCKET) == []
    data = _data(result)
    assert data["publish"]["uploaded"] == KEYS
    assert data["publish"]["bucket"] == DEV_BUCKET
    local = Path(data["paths"]["directory"]) / "report.md"
    stored = buckets.get_object(Bucket=DEV_BUCKET, Key=KEYS[BUNDLE.index("report.md")])["Body"].read()
    assert stored == local.read_bytes()
    assert "presign" not in result.stdout.casefold() and "X-Amz-Signature" not in result.stdout


def test_publish_a_second_identical_run_uploads_nothing(world: SyntheticRun, buckets: S3Client) -> None:
    assert landscape(world, "--caselist", CASELIST, "--publish").exit_code == ExitCode.OK
    second = landscape(world, "--caselist", CASELIST, "--publish")

    assert second.exit_code == ExitCode.OK, second.output
    publish = _data(second)["publish"]
    assert (publish["uploaded"], publish["unchanged"]) == ([], KEYS)
    assert {one["action"] for one in publish["planned"]} == {"UNCHANGED"}


def test_publish_dry_run_lists_the_planned_uploads_and_writes_nothing_but_the_text_caches(
    world: SyntheticRun, buckets: S3Client
) -> None:
    result = landscape(world, "--caselist", CASELIST, "--publish", "--dry-run")

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert [(one["key"], one["action"]) for one in data["publish"]["planned"]] == [
        (key, "UPLOAD") for key in KEYS
    ]
    assert data["publish"]["uploaded"] == [] and data["written"] is False
    assert _keys(buckets, DEV_BUCKET) == []
    assert not (world.data_dir / "reports").exists()
    # `v1-e32-t30`: the plan-text and analytic-text caches are the one thing a dry run keeps.
    landscape_state = world.data_dir / "landscape"
    assert {
        path.relative_to(world.data_dir) for path in landscape_state.rglob("*") if path.is_file()
    } == TEXT_CACHES


# ------------------------------------------------------------------------------------------------
# The school view's pages against the page budget (v1-e32-t57)
# ------------------------------------------------------------------------------------------------

EVERY_PAGE = [
    ("school-view", "", None),
    ("school", "Brindle Valley", None),
    ("team", "ZT", "Brindle Valley"),
    ("school", "Harrowgate Prep", None),
    ("team", "PX", "Harrowgate Prep"),
    ("school", "Quillmere Academy", None),
    ("team", "QW", "Quillmere Academy"),
    ("position", "spending-da", None),
    ("position", "states-cp", None),
    ("position", "single-payer-aff", None),
    ("position", "costs-advantage", None),
    ("report-part", "Affirmative", None),
    ("report-argument", "single-payer-aff", None),
    ("report-argument", "costs-advantage", None),
    ("report-part", "Negative", None),
    ("report-argument", "spending-da", None),
    ("report-argument", "states-cp", None),
    ("report-part", "Neither side", None),
]
"""synthetic26's pages, by hand from its table: three schools of one team each, then the four positions they
read, then the report's three parts, each followed by the arguments it lists."""
OVER_THE_FRAME = PAGE_FRAME_ALLOWANCE + 1
"""A budget every page is over: one byte more than the frame allowance."""


@pytest.fixture
def every_page_over(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(landscape_run_module, "PAGE_BUDGET", OVER_THE_FRAME)


def _pages(result: Result) -> dict[str, Any]:
    data = _data(result)
    assert "pages" in data, "the run reports no pages"
    return data["pages"]


def _pages_line(result: Result) -> int:
    lines = result.stdout.splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith("PAGES:")]
    assert len(starts) == 1, "the run prints one PAGES: line"
    return starts[0]


def _pages_named(pages: dict[str, Any]) -> list[tuple[str, str, str | None]]:
    return [(page["kind"], page["page"], page["school"]) for page in pages["over_budget"]]


def test_a_dry_run_measures_every_page_the_pilot_cuts_and_names_none_under_the_budget(
    world: SyntheticRun, buckets: S3Client
) -> None:
    result = landscape(world, "--caselist", CASELIST, "--publish", "--dry-run")

    assert result.exit_code == ExitCode.OK, result.output
    pages = _pages(result)
    assert set(pages) == {
        "budget",
        "frame_allowance",
        "checked",
        "over_budget",
        "largest",
        "largest_position",
    }
    assert (pages["budget"], pages["frame_allowance"], pages["checked"]) == (153_600, 28_672, 18)
    assert pages["over_budget"] == []
    assert set(pages["largest"]) == {"kind", "bytes"} and set(pages["largest_position"]) == {"page", "bytes"}
    assert PAGE_FRAME_ALLOWANCE < pages["largest_position"]["bytes"] <= pages["largest"]["bytes"] < 153_600


def test_a_dry_run_names_every_page_over_the_budget_in_its_json(
    world: SyntheticRun, buckets: S3Client, every_page_over: None
) -> None:
    result = landscape(world, "--caselist", CASELIST, "--publish", "--dry-run")

    assert result.exit_code == ExitCode.OK, result.output
    pages = _pages(result)
    assert (pages["budget"], pages["checked"]) == (OVER_THE_FRAME, 18)
    assert _pages_named(pages) == EVERY_PAGE
    assert all(page["bytes"] >= OVER_THE_FRAME for page in pages["over_budget"])
    assert _data(result)["publish"]["uploaded"] == []


def test_a_publish_names_every_page_over_the_budget_and_publishes_the_bundle(
    world: SyntheticRun, buckets: S3Client, every_page_over: None
) -> None:
    """The PM's ruling of 2026-11-07, Q2: named and published; no refusal and no flag."""
    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert _pages_named(_pages(result)) == EVERY_PAGE
    assert (data["publish"]["uploaded"], data["publish"]["refused"]) == (KEYS, None)
    published = buckets.get_object(Bucket=DEV_BUCKET, Key=KEYS[BUNDLE.index("schools.md")])["Body"].read()
    report = buckets.get_object(Bucket=DEV_BUCKET, Key=KEYS[BUNDLE.index("report.md")])["Body"].read()
    measured = measure_landscape_pages(report.decode(), published.decode(), CASELIST, budget=OVER_THE_FRAME)
    assert [page["bytes"] for page in data["pages"]["over_budget"]] == [page.bytes for page in measured.pages]


def test_a_dry_run_says_in_a_pages_line_that_no_page_reaches_the_budget(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--dry-run", json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    line = result.stdout.splitlines()[_pages_line(result)]
    assert line.startswith(
        "PAGES: none of 18 landscape pages reaches ADR-0019's 153,600 bytes (a page's body and a "
        "28,672-byte frame); the largest is "
    )
    assert ", the largest position page " in line


@pytest.mark.parametrize("arguments", [("--dry-run",), ("--publish", "--dry-run"), ("--publish",)])
def test_a_dry_run_and_a_publish_name_each_page_over_the_budget_in_the_terminal(
    world: SyntheticRun, buckets: S3Client, every_page_over: None, arguments: tuple[str, ...]
) -> None:
    result = landscape(world, "--caselist", CASELIST, *arguments, json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    lines, at = result.stdout.splitlines(), _pages_line(result)
    assert lines[at] == (
        "PAGES: 18 of 18 landscape pages reach ADR-0019's 28,673 bytes (a page's body and a 28,672-byte "
        "frame), named below; nothing is refused for it."
    )
    named = [line.split(": ", 1)[0] for line in lines[at + 1 : at + 19]]
    assert named == [
        "  the school view's front page",
        "  school Brindle Valley",
        "  team ZT of Brindle Valley",
        "  school Harrowgate Prep",
        "  team PX of Harrowgate Prep",
        "  school Quillmere Academy",
        "  team QW of Quillmere Academy",
        "  position spending-da",
        "  position states-cp",
        "  position single-payer-aff",
        "  position costs-advantage",
        "  report-part Affirmative",
        "  report-argument single-payer-aff",
        "  report-argument costs-advantage",
        "  report-part Negative",
        "  report-argument spending-da",
        "  report-argument states-cp",
        "  report-part Neither side",
    ]
    assert all(line.endswith(" bytes") for line in lines[at + 1 : at + 19])


def test_publish_with_debate_env_unset_goes_to_dev_never_prod(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DEBATE_ENV")
    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.OK, result.output
    assert (_data(result)["environment"], _keys(buckets, PROD_BUCKET)) == ("dev", [])


def test_publish_to_prod_without_confirm_prod_is_refused_before_anything_is_built(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_ENV", "prod")
    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert _error(result)["code"] == "CONFIRMATION_REQUIRED"
    assert _keys(buckets, PROD_BUCKET) == []
    assert not (world.data_dir / "reports").exists()


def test_publish_in_the_test_environment_is_refused(
    world: SyntheticRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_ENV", "test")
    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert _error(result)["code"] == "ENVIRONMENT_NOT_SYNCABLE"


# ------------------------------------------------------------------------------------------------
# The scan before sharing, through the command
# ------------------------------------------------------------------------------------------------


def test_publish_with_a_planted_tournament_is_refused_printing_the_hit_and_its_digest(
    planted_world: SyntheticRun, buckets: S3Client
) -> None:
    result = landscape(planted_world, "--caselist", CASELIST, "--publish", json_output=False)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert "Scan: 1 hit(s), 1 not yet accepted (digest " in result.stdout
    assert "top_cards.csv:" in result.stdout and "tournament 'Thistle Open'" in result.stdout
    assert "At Thistle Open" in result.stdout
    assert "SCAN_HITS_NOT_ACCEPTED" in result.output and "--accept-scan-hits" in result.output
    assert _keys(buckets, DEV_BUCKET) == []
    assert (
        planted_world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15" / "report.md"
    ).is_file()


def test_the_report_s_own_fixed_lines_a_tournament_is_in_are_counted_and_no_hit(
    planted_world: SyntheticRun, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e32-t60`: the world's tournaments share no word with the template, so the planted tag's line stands
    in for one of top_cards.csv's fixed lines. The count names the file and the tournament, never the line."""
    first = landscape(planted_world, "--caselist", CASELIST, "--dry-run")
    line = _data(first)["scan"]["hits"][0]["text"]
    fixed = {**FIXED_LINES, "top_cards.csv": FIXED_LINES["top_cards.csv"] | {line}}
    monkeypatch.setattr(landscape_scan, "FIXED_LINES", fixed)

    data = _data(landscape(planted_world, "--caselist", CASELIST, "--dry-run"))
    text = landscape(planted_world, "--caselist", CASELIST, "--dry-run", json_output=False)

    assert data["scan"]["hits"] == []
    assert data["scan"]["exempted"] == [{"file": "top_cards.csv", "term": "Thistle Open", "lines": 1}]
    assert data["notice"] is None
    assert "Scan: 0 hit(s), 0 not yet accepted." in text.stdout
    assert (
        "Passed over, the report's own fixed lines a tournament is in (no hit): "
        "top_cards.csv 'Thistle Open' 1 line(s)."
    ) in text.stdout
    assert "At Thistle Open" not in text.stdout


def test_publish_with_the_printed_digest_goes_ahead_and_a_stale_one_is_refused(
    planted_world: SyntheticRun, buckets: S3Client
) -> None:
    refused = landscape(planted_world, "--caselist", CASELIST, "--publish")
    assert refused.exit_code == ExitCode.DOMAIN_FAILURE
    error = _error(refused)
    assert error["code"] == "SCAN_HITS_NOT_ACCEPTED"
    digest = error["details"]["scan"]["digest"]
    assert error["details"]["notice"] is not None

    stale = landscape(planted_world, "--caselist", CASELIST, "--publish", "--accept-scan-hits", "0" * 12)
    assert stale.exit_code == ExitCode.DOMAIN_FAILURE
    assert _error(stale)["code"] == "SCAN_DIGEST_STALE"
    assert _keys(buckets, DEV_BUCKET) == []

    accepted = landscape(planted_world, "--caselist", CASELIST, "--publish", "--accept-scan-hits", digest)
    assert accepted.exit_code == ExitCode.OK, accepted.output
    scan = _data(accepted)["scan"]
    assert scan["accepted_now"] is True and scan["digest"] == digest
    assert _keys(buckets, DEV_BUCKET) == sorted(KEYS)

    later = landscape(planted_world, "--caselist", CASELIST, "--publish")
    assert later.exit_code == ExitCode.OK, later.output
    assert _data(later)["scan"]["not_yet_accepted"] == 0


# ------------------------------------------------------------------------------------------------
# v1-e40-t04: in bucket mode `--publish` holds the bucket's run lock (the PM's ruling 2, 2026-10-24)
# ------------------------------------------------------------------------------------------------

RUN_LOCK = "reports/sync/run-lock.json"


def _place_the_lock(client: S3Client, *, held_until: datetime | None) -> None:
    """The seeded lock object: free, or held by another runner until `held_until`."""
    stamp = "%Y-%m-%dT%H:%M:%SZ"
    holder = {"kind": "cloud", "run_id": "20260917T110005Z", "task": None, "command": "caselist pull"}
    body = {
        "format_version": 1,
        "home_environment": "dev",
        "state": "held" if held_until is not None else "free",
        "holder": holder if held_until is not None else None,
        "acquired_at": None,
        "renewed_at": None,
        "lease_expires_at": held_until.strftime(stamp) if held_until is not None else None,
        "took_over_from": None,
    }
    client.put_bucket_versioning(Bucket=DEV_BUCKET, VersioningConfiguration={"Status": "Enabled"})
    client.put_object(Bucket=DEV_BUCKET, Key=RUN_LOCK, Body=json.dumps(body).encode())


def _lock_commands(client: S3Client) -> list[str]:
    commands: list[str] = []
    for version in client.list_object_versions(Bucket=DEV_BUCKET, Prefix=RUN_LOCK).get("Versions", []):
        body = json.loads(
            client.get_object(Bucket=DEV_BUCKET, Key=RUN_LOCK, VersionId=version["VersionId"])["Body"].read()  # pyright: ignore[reportTypedDictNotRequiredAccess]
        )
        if body.get("holder"):
            commands.append(body["holder"]["command"])
    return commands


def test_publish_in_bucket_mode_takes_the_run_lock_and_releases_it(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)
    copy = _restored_copy(tmp_path / "copy-root")

    result = landscape(world, "--caselist", CASELIST, "--publish", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.OK, result.stdout
    assert set(KEYS) <= set(_keys(buckets, DEV_BUCKET))
    assert "landscape report --publish" in _lock_commands(buckets)
    assert json.loads(buckets.get_object(Bucket=DEV_BUCKET, Key=RUN_LOCK)["Body"].read())["state"] == "free"


BUCKET_CACHE_KEY = f"reports/sync/landscape/{CASELIST}/classifications.jsonl"
SEEDED_MARKER = "reports/sync/landscape/seeded.json"


def _cache_misses(result: Result) -> int:
    return _data(result)["classification"]["cache"]["misses"]


def test_before_the_landscape_seed_a_publish_from_a_copy_keeps_the_state_here_and_saves_none(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """`v1-e40-t19`, the PM's ruling 6: only the seed puts this machine's state in the bucket."""
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)

    result = landscape(
        world, "--caselist", CASELIST, "--publish", "--restored-copy", str(_restored_copy(tmp_path / "c"))
    )

    assert result.exit_code == ExitCode.OK, result.stdout
    assert _data(result)["bucket_state"] == {
        "seeded": False,
        "cache_entries_restored": None,
        "cache_entries_saved": None,
        "cache_entries_replaced": None,
        "files_saved": None,
    }
    assert not [key for key in _keys(buckets, DEV_BUCKET) if key.startswith("reports/sync/landscape/")]


def test_after_the_seed_a_publish_from_a_copy_restores_the_buckets_state_and_saves_it_back(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """One cache for the hand path and the weekly stage: a data directory that lost its cache places nothing
    again, because the publish restored the bucket's first (`v1-e40-t19`, the PM's ruling 6)."""
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)
    buckets.put_object(Bucket=DEV_BUCKET, Key=SEEDED_MARKER, Body=b'{"schema": 1}\n')
    publish = ("--caselist", CASELIST, "--publish", "--restored-copy")

    first = landscape(world, *publish, str(_restored_copy(tmp_path / "first")))

    assert first.exit_code == ExitCode.OK, first.stdout
    saved = _data(first)["bucket_state"]
    assert (saved["seeded"], saved["cache_entries_restored"]) == (True, 0)
    assert saved["cache_entries_saved"] > 0 and saved["files_saved"] > 0
    assert BUCKET_CACHE_KEY in _keys(buckets, DEV_BUCKET)
    assert _cache_misses(first) > 0
    (world.data_dir / "landscape" / "classifications" / f"{CASELIST}.jsonl").unlink()

    second = landscape(world, *publish, str(_restored_copy(tmp_path / "second")))

    assert second.exit_code == ExitCode.OK, second.stdout
    assert _data(second)["bucket_state"]["cache_entries_restored"] == saved["cache_entries_saved"]
    assert _cache_misses(second) == 0, "nothing the bucket's cache holds is placed again"


def test_a_dry_run_from_a_copy_saves_nothing_back(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)
    buckets.put_object(Bucket=DEV_BUCKET, Key=SEEDED_MARKER, Body=b'{"schema": 1}\n')
    before = _keys(buckets, DEV_BUCKET)

    result = landscape(
        world, "--caselist", CASELIST, "--dry-run", "--restored-copy", str(_restored_copy(tmp_path / "c"))
    )

    assert result.exit_code == ExitCode.OK, result.stdout
    assert _data(result)["bucket_state"]["files_saved"] is None
    assert _keys(buckets, DEV_BUCKET) == before


def test_a_report_in_local_mode_has_no_bucket_state(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--dry-run")

    assert result.exit_code == ExitCode.OK, result.stdout
    assert _data(result)["bucket_state"] is None


def test_publish_in_bucket_mode_is_refused_while_another_runner_holds_the_lock(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    today = SYNTHETIC_RUN_TODAY
    _place_the_lock(buckets, held_until=datetime(today.year, today.month, today.day, 9, 20, tzinfo=UTC))
    copy = _restored_copy(tmp_path / "copy-root")

    result = landscape(world, "--caselist", CASELIST, "--publish", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.stdout
    assert _error(result)["code"] == "RUN_LOCK_HELD"
    assert _keys(buckets, DEV_BUCKET) == [RUN_LOCK], "nothing published"


def test_publish_in_bucket_mode_after_the_run_home_moved_is_refused_naming_the_move(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """`v1-e40-t11`: dev's lock held for good by the move of the run's home, written out by hand."""
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    moved = {
        "format_version": 1,
        "home_environment": "prod",
        "state": "held",
        "holder": {
            "kind": "moved",
            "run_id": "20261204T150000Z",
            "task": None,
            "command": "caselist move-run-home",
            "by": "mac",
            "build": "v1.1.0-dev.300",
        },
        "acquired_at": "2026-12-04T15:00:00Z",
        "renewed_at": None,
        "lease_expires_at": None,
        "took_over_from": None,
    }
    buckets.put_bucket_versioning(Bucket=DEV_BUCKET, VersioningConfiguration={"Status": "Enabled"})
    buckets.put_object(Bucket=DEV_BUCKET, Key=RUN_LOCK, Body=json.dumps(moved).encode())
    copy = _restored_copy(tmp_path / "copy-root")

    result = landscape(world, "--caselist", CASELIST, "--publish", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.stdout
    assert _error(result)["code"] == "RUN_HOME_MOVED"
    assert _error(result)["message"].startswith("the weekly run now runs from prod: ")
    assert _keys(buckets, DEV_BUCKET) == [RUN_LOCK], "nothing published"
    assert json.loads(buckets.get_object(Bucket=DEV_BUCKET, Key=RUN_LOCK)["Body"].read()) == moved


# ------------------------------------------------------------------------------------------------
# v1-e40-t17: a report over a copy restored from the bucket (the PM's ruling of 2026-10-30)
#
# The data directory is `synthetic26` as the Mac's last pull left it: through 2026-09-08 only, and its
# raw sources gone, since the PM ruled the bytes are read from the copy alone. The copy is the whole
# caselist through 2026-09-15, its parsed directory this build's, as `caselist restore-run-state
# --with-sources` and then `caselist parse` into it leave one. So, by hand from the fixture table: a
# report over the copy counts 2026-09-15, four sources and nine cards, seven placed by an alias, and
# identifies `aff-two` by its plan text, whose bytes only the copy holds. Every piece of the
# landscape's own state is written in the data directory, and none in the copy.
# ------------------------------------------------------------------------------------------------

THIS_BUILD = DebateDocxParser().parser_version
LANDSCAPE_STATE = (
    Path("landscape") / "classifications" / f"{CASELIST}.jsonl",
    Path("landscape") / "review" / CASELIST / f"{SYNTHETIC_RUN_TOPIC}-review-queue.csv",
    Path("landscape") / "plan_texts" / f"{CASELIST}.jsonl",
    Path("landscape") / "analytic_texts" / f"{CASELIST}.jsonl",
    Path("reports") / "landscape" / CASELIST / "2026-09-15" / "report.md",
)
RUNBOOK = "docs/runbooks/landscape-report-from-the-cloud-run.md"


def _marked(copy: Path) -> Path:
    """The marker `caselist restore-run-state` writes at a copy's root (`v1-e40-t21`), as it writes it."""
    marker = RestoredCopyMarker(
        environment="dev",
        bucket=DEV_BUCKET,
        restored_at=datetime(2026, 9, 16, 9, tzinfo=UTC),
        build_tag=None,
    )
    (copy / RESTORED_COPY_MARKER).write_text(marker.as_json(), encoding="utf-8")
    return copy


def _restored_copy(
    root: Path, *, planted_tags: dict[tuple[str, int], str] | None = None, marked: bool = True
) -> Path:
    """`synthetic26` through 2026-09-15 under `root/data`, parsed by this build: a copy to report from.

    It holds the restore's marker unless `marked` is false (`v1-e40-t23`).
    """
    copy = plant_synthetic_run(root, planted_tags=planted_tags).data_dir
    parsed = copy / "parsed" / CASELIST
    (parsed / PARSER_VERSION).rename(parsed / THIS_BUILD)
    return (_marked(copy) if marked else copy).resolve()


@pytest.fixture
def stale_world(world: SyntheticRun) -> SyntheticRun:
    """The data directory through 2026-09-08 only, with no raw source: the Mac's, after the cutover."""
    (world.data_dir / "objects" / "manifests" / CASELIST / "2026-09-15.jsonl").unlink()
    shutil.rmtree(world.data_dir / "blobs")
    return world


def _nothing_written(data_dir: Path) -> bool:
    return not (data_dir / "landscape").exists() and not (data_dir / "reports").exists()


def test_a_report_over_a_restored_copy_counts_its_newest_snapshot_and_keeps_the_state_here(
    stale_world: SyntheticRun, tmp_path: Path
) -> None:
    alone = landscape(stale_world, "--caselist", CASELIST, "--dry-run")
    assert alone.exit_code == ExitCode.OK, alone.output
    assert _data(alone)["snapshot"] == "2026-09-08"
    copy = _restored_copy(tmp_path / "copy-root")

    result = landscape(stale_world, "--caselist", CASELIST, "--no-publish", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert (data["snapshot"], data["parsed_version"], data["restored_copy"]) == (
        "2026-09-15",
        THIS_BUILD,
        str(copy),
    )
    assert data["classification"]["cards_by_method"] == {"ALIAS": 7, "UNPLACED": 2}
    assert (data["counts"]["sources"], data["counts"]["cards"]) == (4, 9)
    assert data["aff_identification"] == {"PLACED_CARD": 1, "PLAN_TEXT": 1}
    assert [str(path) for path in LANDSCAPE_STATE if not (stale_world.data_dir / path).is_file()] == []
    assert not (copy / "landscape").exists()
    assert not (copy / "reports").exists()


def test_a_source_the_copys_suppression_list_holds_is_not_counted(
    stale_world: SyntheticRun, tmp_path: Path
) -> None:
    """`neg-two` (Spending DA, Framing) suppressed in the copy alone: 3 sources, 7 cards, 6 by alias."""
    copy = _restored_copy(tmp_path / "copy-root")
    withdrawn = SuppressionEntry(
        action=SuppressionAction.SUPPRESS,
        sha256=hashlib.sha256(b"neg-two").hexdigest(),
        recorded_at=datetime(2026, 9, 16, tzinfo=UTC),
        reason=ReasonCode.REQUESTED_BY_TEAM,
        request_id="RM-2026-01",
    )
    asyncio.run(local_suppression_list_file(copy).append_lines([withdrawn.model_dump_json()]))

    result = landscape(stale_world, "--caselist", CASELIST, "--dry-run", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert (data["counts"]["sources"], data["counts"]["cards"]) == (3, 7)
    assert data["classification"]["cards_by_method"] == {"ALIAS": 6, "UNPLACED": 1}


def test_the_status_line_reads_the_copys_run_log(stale_world: SyntheticRun, tmp_path: Path) -> None:
    """The cloud run's log came with the copy; the data directory's says nothing of it."""
    copy = _restored_copy(tmp_path / "copy-root")
    SyncRunLog(copy / SYNC_RUN_LOG_FILENAME).append(
        _failed_run(
            deferred_by_caselist={CASELIST: 0},
            stages=(
                StageEntry(stage="download", outcome="failed", reason=LEAKY),
                StageEntry(stage="import", outcome="skipped"),
            ),
        )
    )

    result = landscape(stale_world, "--caselist", CASELIST, "--dry-run", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.OK, result.output
    staleness = _data(result)["staleness"]
    assert (staleness["stale"], staleness["failed_run"]["run_id"]) == (True, FAILED_RUN_ID)


def test_a_report_from_the_data_directory_says_it_read_no_copy(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--dry-run")

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["restored_copy"] is None


def test_a_second_report_over_a_fresh_copy_classifies_nothing_already_classified(
    stale_world: SyntheticRun, tmp_path: Path, model_router: _PlacesEverything
) -> None:
    first_copy = _restored_copy(tmp_path / "first-copy")
    first = landscape(
        stale_world, "--caselist", CASELIST, "--no-publish", "--model-mode", "replay",
        "--restored-copy", str(first_copy),
    )  # fmt: skip
    assert first.exit_code == ExitCode.OK, first.output
    asked = _data(first)["classification"]["model"]
    assert (asked["asked"], asked["calls"]) == (2, 1)
    shutil.rmtree(first_copy.parent)

    second_copy = _restored_copy(tmp_path / "second-copy")
    second = landscape(
        stale_world, "--caselist", CASELIST, "--no-publish", "--model-mode", "replay",
        "--restored-copy", str(second_copy),
    )  # fmt: skip

    assert second.exit_code == ExitCode.OK, second.output
    data = _data(second)
    model = data["classification"]["model"]
    assert (model["asked"], model["cached"], model["calls"]) == (0, 2, 0)
    cache = data["classification"]["cache"]
    assert (cache["misses"], cache["hits"] == cache["lookups"] > 0) == (0, True)
    assert data["classification"]["cards_by_method"] == {"ALIAS": 7, "MODEL": 2}
    assert len(model_router.calls) == 1
    assert model_router.parsed_dirs == [first_copy, second_copy]


def test_the_container_reads_the_model_stages_card_texts_from_the_directory_it_is_given(
    world: SyntheticRun, tmp_path: Path
) -> None:
    copy = _restored_copy(tmp_path / "copy-root")
    source = next((copy / "parsed" / CASELIST / THIS_BUILD).glob("sha256/*/*/*.jsonl"))
    lines = source.read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[1])
    record["document"]["cards"][0]["evidence_text"] = "An invented card body, only in the copy."
    source.write_text("\n".join([lines[0], json.dumps(record)]) + "\n", encoding="utf-8")
    sha = record["source_sha256"]
    container = container_module.ServiceContainer(settings_loader=lambda: load_settings(environment="test"))

    built = container.landscape_model_stage(ModelMode.REPLAY, 7, parsed_dir=copy)
    texts = asyncio.run(built._texts.evidence_texts(CASELIST, THIS_BUILD, {sha: {0}}))  # pyright: ignore[reportPrivateUsage]

    assert texts == {(sha, 0): "An invented card body, only in the copy."}


def test_every_dry_run_says_how_many_cards_it_would_ask_the_model_about(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--dry-run")
    shown = landscape(world, "--caselist", CASELIST, "--dry-run", json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["classification"]["model"]["would_ask"] == 0
    assert "Dry run: would ask the model about 0 card(s); --model-mode none asks it nothing." in _flat(
        shown.stdout
    )


def test_a_replay_dry_run_says_what_it_would_ask_and_hold_back_and_asks_nothing(
    world: SyntheticRun, model_router: _PlacesEverything
) -> None:
    arguments = ("--caselist", CASELIST, "--dry-run", "--model-mode", "replay", "--max-model-items", "1")
    result = landscape(world, *arguments)
    shown = landscape(world, *arguments, json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    model = _data(result)["classification"]["model"]
    assert (model["would_ask"], model["held_back"], model["calls"]) == (1, 1, 0)
    assert "Dry run: would ask the model about 1 card(s), and hold 1 more back for a later run." in _flat(
        shown.stdout
    )
    assert model_router.calls == []


def test_a_run_that_writes_has_no_would_ask_count(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST, "--no-publish")
    shown = landscape(world, "--caselist", CASELIST, "--no-publish", json_output=False)

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["classification"]["model"]["would_ask"] is None
    assert "would ask the model" not in _flat(shown.stdout)


def _not_a_copy(where: str, data_dir: Path, tmp_path: Path) -> Path:
    """A directory `--restored-copy` must refuse, by what it is."""
    if where == "the data directory":
        return data_dir
    if where == "inside it":
        (data_dir / "copy").mkdir()
        return data_dir / "copy"
    if where == "holding it":
        return data_dir.parent
    if where == "inside a checkout":
        checkout = tmp_path / "checkout"
        (checkout / "config" / "profiles").mkdir(parents=True)
        (checkout / "copy").mkdir()
        return checkout / "copy"
    return tmp_path / "never-restored"


@pytest.mark.parametrize(
    "where", ["the data directory", "inside it", "holding it", "inside a checkout", "no directory at all"]
)
def test_a_copy_that_is_not_one_is_refused_with_exit_2_and_nothing_is_written(
    stale_world: SyntheticRun, tmp_path: Path, where: str
) -> None:
    copy = _not_a_copy(where, stale_world.data_dir, tmp_path)

    result = landscape(stale_world, "--caselist", CASELIST, "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert _error(result)["code"] == "RESTORED_COPY_REFUSED"
    assert _nothing_written(stale_world.data_dir)


def test_a_copy_without_the_caselist_is_refused_with_exit_2(
    stale_world: SyntheticRun, tmp_path: Path
) -> None:
    empty = tmp_path / "empty-copy"
    empty.mkdir()
    _marked(empty)

    result = landscape(stale_world, "--caselist", CASELIST, "--restored-copy", str(empty))

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert _error(result)["code"] == "UNKNOWN_CASELIST"
    assert _nothing_written(stale_world.data_dir)


def test_a_copy_no_build_of_this_version_parsed_is_refused_naming_caselist_parse(
    stale_world: SyntheticRun, tmp_path: Path
) -> None:
    copy = _marked(plant_synthetic_run(tmp_path / "copy-root").data_dir)

    result = landscape(stale_world, "--caselist", CASELIST, "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    error = _error(result)
    assert (error["code"], error["details"]["known"]) == ("PARSED_VERSION_NOT_IN_STORE", [PARSER_VERSION])
    assert THIS_BUILD in error["message"]
    assert "caselist parse" in error["message"]
    assert _nothing_written(stale_world.data_dir)


@pytest.mark.parametrize(
    "mode",
    [
        pytest.param("local, a dry run", id="local mode, a dry run"),
        pytest.param("bucket, a publish", id="bucket mode, a publish through HandReport"),
    ],
)
def test_a_copy_without_the_marker_is_refused_with_exit_2_before_it_is_read(
    stale_world: SyntheticRun,
    buckets: S3Client,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    mode: str,
) -> None:
    """`v1-e40-t23`: a whole copy, parsed by this build, that a report would read, but for the marker.

    The report's service, which reads the copy and in bucket mode the bucket, is never built. A dry run
    that read the copy would write the text caches here, and a publish would take the run lock; neither
    happens. The refusal names no path, and nothing from inside the copy.
    """
    copy = _restored_copy(tmp_path / "copy-root", planted_tags=PLANTED_TOURNAMENT, marked=False)
    built: list[Path | None] = []

    def never_built(self: object, **wiring: Any) -> None:  # noqa: ARG001 - the container's own signature
        built.append(wiring.get("restored_copy"))
        raise AssertionError("the report's service was built for a copy the command should have refused")

    monkeypatch.setattr(container_module.ServiceContainer, "landscape_hand_report", never_built)
    if mode.startswith("bucket"):
        monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
        _place_the_lock(buckets, held_until=None)
        buckets.put_object(Bucket=DEV_BUCKET, Key=SEEDED_MARKER, Body=b'{"schema": 1}\n')
        arguments: tuple[str, ...] = ("--publish",)
    else:
        arguments = ("--dry-run",)
    before = _keys(buckets, DEV_BUCKET)

    result = landscape(stale_world, "--caselist", CASELIST, *arguments, "--restored-copy", str(copy))

    assert built == [], "refused before the copy or the bucket is read"
    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    error = _error(result)
    assert error["code"] == "RESTORED_COPY_UNMARKED"
    assert "caselist restore-run-state" in error["hint"]
    assert _nothing_written(stale_world.data_dir)
    assert not (copy / "landscape").exists() and not (copy / "reports").exists()
    assert _keys(buckets, DEV_BUCKET) == before, "no bucket write"
    assert _lock_commands(buckets) == [], "the lock was never taken"
    assert str(tmp_path) not in result.output
    for identity in FICTIONAL_IDENTITIES:
        assert identity not in result.output


def test_a_marked_copy_is_accepted_where_the_same_copy_unmarked_is_refused(
    stale_world: SyntheticRun, tmp_path: Path
) -> None:
    copy = _restored_copy(tmp_path / "copy-root", marked=False)

    refused = landscape(stale_world, "--caselist", CASELIST, "--dry-run", "--restored-copy", str(copy))
    _marked(copy)
    accepted = landscape(stale_world, "--caselist", CASELIST, "--dry-run", "--restored-copy", str(copy))

    assert refused.exit_code == ExitCode.USAGE_ERROR, refused.output
    assert accepted.exit_code == ExitCode.OK, accepted.output
    assert (_data(accepted)["snapshot"], _data(accepted)["restored_copy"]) == ("2026-09-15", str(copy))


def test_a_publish_in_bucket_mode_without_a_copy_is_refused_naming_the_runbook(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)

    result = landscape(world, "--caselist", CASELIST, "--publish")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert error["code"] == "PUBLISH_NEEDS_A_RESTORED_COPY"
    assert RUNBOOK in error["hint"]
    assert _keys(buckets, DEV_BUCKET) == [RUN_LOCK], "nothing published"
    assert _lock_commands(buckets) == [], "the lock was never taken"
    assert _nothing_written(world.data_dir)


@pytest.mark.parametrize(
    "arguments",
    [pytest.param(("--publish", "--dry-run"), id="a publish's dry run"), pytest.param((), id="no publish")],
)
def test_in_bucket_mode_a_dry_run_or_a_report_kept_here_needs_no_copy(
    world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, arguments: tuple[str, ...]
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)

    result = landscape(world, "--caselist", CASELIST, *arguments)

    assert result.exit_code == ExitCode.OK, result.output
    assert _keys(buckets, DEV_BUCKET) == [RUN_LOCK]


def test_scan_acceptances_from_a_copys_publish_are_kept_in_the_data_directory(
    stale_world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)
    copy = _restored_copy(tmp_path / "copy-root", planted_tags=PLANTED_TOURNAMENT)
    publish = ("--caselist", CASELIST, "--publish", "--restored-copy", str(copy))

    refused = landscape(stale_world, *publish)
    assert refused.exit_code == ExitCode.DOMAIN_FAILURE, refused.output
    digest = _data_of_failure(refused)["scan"]["digest"]
    accepted = landscape(stale_world, *publish, "--accept-scan-hits", digest)

    assert accepted.exit_code == ExitCode.OK, accepted.output
    log = Path(_data(accepted)["scan"]["acceptance_log"])
    assert log.is_relative_to(stale_world.data_dir / "landscape" / "scan-acceptances")
    assert log.is_file()
    assert not (copy / "landscape").exists()
    assert set(KEYS) <= set(_keys(buckets, DEV_BUCKET))


# ------------------------------------------------------------------------------------------------
# v1-e32-t30: a dry run fills the plan-text and analytic-text caches (the PM's ruling of 2026-10-31)
#
# The two caches are keyed on the parser version, so a dry run on a new build reads every on-topic
# source, and now keeps what it read, in the data directory, for the publish after it. It writes
# nothing else: not the classification cache, the review queue, the scan acceptances, the model
# cassettes or usage log, the bundle, any bucket object, and nothing in a restored copy. Of
# `synthetic26`'s two affirmative and four on-topic sources, only `aff-two` has bytes to read.
# ------------------------------------------------------------------------------------------------

FIRST_FILL = {
    "plan_texts": {"sources": 2, "cached": 0, "read": 1, "unread": 1, "entries_written": 1, "written": True},
    "analytic_texts": {
        "sources": 4,
        "cached": 0,
        "read": 1,
        "unread": 3,
        "entries_written": 1,
        "written": True,
    },
}


def _listing(root: Path) -> dict[Path, str]:
    """Every file under `root`, by its path under it, with the SHA-256 of its bytes."""
    return {
        path.relative_to(root): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
        if path.is_file()
    }


def _only_the_text_caches_added(before: dict[Path, str], after: dict[Path, str]) -> bool:
    return set(after) - set(before) == TEXT_CACHES and all(after.get(path) == before[path] for path in before)


def test_a_dry_run_over_a_restored_copy_fills_the_text_caches_here_and_writes_nothing_in_the_copy(
    stale_world: SyntheticRun, tmp_path: Path
) -> None:
    copy = _restored_copy(tmp_path / "copy-root")
    here, there = _listing(stale_world.data_dir), _listing(copy)

    result = landscape(stale_world, "--caselist", CASELIST, "--dry-run", "--restored-copy", str(copy))

    assert result.exit_code == ExitCode.OK, result.output
    assert _listing(copy) == there
    assert _only_the_text_caches_added(here, _listing(stale_world.data_dir))
    assert _data(result)["text_caches"] == FIRST_FILL


@pytest.mark.parametrize("mode", ["none", "replay"])
def test_a_publishs_dry_run_writes_nothing_but_the_text_caches_in_any_model_mode(
    world: SyntheticRun, buckets: S3Client, model_router: _PlacesEverything, mode: str
) -> None:
    before = _listing(world.data_dir)

    result = landscape(world, "--caselist", CASELIST, "--publish", "--dry-run", "--model-mode", mode)

    assert result.exit_code == ExitCode.OK, result.output
    assert _only_the_text_caches_added(before, _listing(world.data_dir))
    assert _keys(buckets, DEV_BUCKET) == []
    assert model_router.calls == []


def test_the_publish_after_a_dry_run_reads_its_text_caches_and_parses_nothing(
    world: SyntheticRun, buckets: S3Client
) -> None:
    dry = landscape(world, "--caselist", CASELIST, "--publish", "--dry-run")
    assert dry.exit_code == ExitCode.OK, dry.output
    assert _data(dry)["text_caches"] == FIRST_FILL

    published = landscape(world, "--caselist", CASELIST, "--publish")

    assert published.exit_code == ExitCode.OK, published.output
    caches = _data(published)["text_caches"]
    assert caches["plan_texts"] == {
        "sources": 2, "cached": 1, "read": 0, "unread": 1, "entries_written": 0, "written": False,
    }  # fmt: skip
    assert caches["analytic_texts"] == {
        "sources": 4, "cached": 1, "read": 0, "unread": 3, "entries_written": 0, "written": False,
    }  # fmt: skip
    assert set(KEYS) <= set(_keys(buckets, DEV_BUCKET))


def test_a_dry_run_tells_a_person_what_it_kept_in_the_text_caches(world: SyntheticRun) -> None:
    shown = landscape(world, "--caselist", CASELIST, "--dry-run", json_output=False)

    assert shown.exit_code == ExitCode.OK, shown.output
    lines = shown.stdout.splitlines()
    assert "Plan-text cache: 1 of 2 source(s) read, 0 already cached, 1 entry written." in lines
    assert "Analytic-text cache: 1 of 4 source(s) read, 0 already cached, 1 entry written." in lines


def _data_of_failure(result: Result) -> dict[str, Any]:
    return _error(result)["details"]


# ------------------------------------------------------------------------------------------------
# v1-e32-t19: a dry run's scan refusal says it wrote no report and names the publish command
#
# The PM's publish of hspolicy26 under taxonomy 1.2.0 (2026-10-24): a `--publish --dry-run` the scan
# held back said "the report is written locally", though a dry run writes no report, and to "run
# again with --accept-scan-hits", without saying to drop `--dry-run`. A dry run's refusal now names
# the command as typed, without `--dry-run` and with `--accept-scan-hits <digest>`, in the hint and
# in `--json`'s `error.details.publish_command`. Every expected command below is written out by hand,
# in the order the command declares its options. A publish's refusal reads as before, word for word.
# ------------------------------------------------------------------------------------------------

LOCAL_BUNDLE = Path("reports") / "landscape" / CASELIST / "2026-09-15"


def test_a_dry_runs_scan_refusal_says_it_wrote_no_report_and_names_the_publish_command(
    planted_world: SyntheticRun, buckets: S3Client
) -> None:
    result = landscape(planted_world, "--caselist", CASELIST, "--publish", "--dry-run")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert error["code"] == "SCAN_HITS_NOT_ACCEPTED"
    digest = error["details"]["scan"]["digest"]
    command = (
        f"debate-research --json landscape report --caselist {CASELIST} --publish "
        f"--config-dir {planted_world.config_dir} --accept-scan-hits {digest}"
    )
    assert error["details"]["publish_command"] == command
    assert error["hint"] == (
        "This dry run wrote no report. Read each hit's line above. If none names a team, publish with "
        f"`{command}`."
    )
    assert (
        error["message"]
        == f"the scan found 1 hit(s) not yet accepted (digest {digest}); nothing was published"
    )
    assert not (planted_world.data_dir / "reports").exists()
    assert _keys(buckets, DEV_BUCKET) == []


def test_a_dry_run_given_a_stale_digest_names_the_command_with_the_digest_of_these_hits(
    planted_world: SyntheticRun, buckets: S3Client
) -> None:
    stale = "0" * 12
    result = landscape(
        planted_world, "--caselist", CASELIST, "--publish", "--dry-run", "--accept-scan-hits", stale
    )

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert error["code"] == "SCAN_DIGEST_STALE"
    digest = error["details"]["scan"]["digest"]
    assert digest != stale
    assert error["details"]["publish_command"] == (
        f"debate-research --json landscape report --caselist {CASELIST} --publish "
        f"--config-dir {planted_world.config_dir} --accept-scan-hits {digest}"
    )
    assert stale not in error["hint"]


def test_a_dry_runs_scan_refusal_panel_says_it_wrote_no_report_and_names_the_publish_command(
    planted_world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    digest = _error(landscape(planted_world, "--caselist", CASELIST, "--publish", "--dry-run"))["details"][
        "scan"
    ]["digest"]
    monkeypatch.setenv("COLUMNS", "2000")

    result = landscape(planted_world, "--caselist", CASELIST, "--publish", "--dry-run", json_output=False)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    shown = _flat(result.output)
    assert (
        "This dry run wrote no report. Read each hit's line above. If none names a team, publish with "
        f"`debate-research landscape report --caselist {CASELIST} --publish "
        f"--config-dir {planted_world.config_dir} --accept-scan-hits {digest}`."
    ) in shown
    assert "written locally" not in shown
    assert not (planted_world.data_dir / "reports").exists()


def test_a_dry_runs_publish_command_echoes_every_option_typed_and_nothing_else(
    planted_world: SyntheticRun, buckets: S3Client, tmp_path: Path
) -> None:
    out = tmp_path / "bundle-out"
    result = runner.invoke(
        create_app(),
        [
            "--verbose",
            "landscape",
            "report",
            "--dry-run",
            "--config-dir",
            str(planted_world.config_dir),
            "--max-model-items",
            "5",
            "--publish",
            "--out",
            str(out),
            "--model-mode",
            "none",
            "--snapshot",
            "2026-09-15",
            "--caselist",
            CASELIST,
            "--json",
        ],
    )

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    details = _error(result)["details"]
    assert details["publish_command"] == (
        f"debate-research --verbose landscape report --caselist {CASELIST} --snapshot 2026-09-15 "
        f"--out {out} --publish --model-mode none --max-model-items 5 "
        f"--config-dir {planted_world.config_dir} --json --accept-scan-hits {details['scan']['digest']}"
    )
    assert not out.exists()


def test_the_command_a_dry_run_names_publishes(planted_world: SyntheticRun, buckets: S3Client) -> None:
    dry = landscape(planted_world, "--caselist", CASELIST, "--publish", "--dry-run")
    program, *arguments = shlex.split(_error(dry)["details"]["publish_command"])

    published = runner.invoke(create_app(), arguments)

    assert program == "debate-research"
    assert published.exit_code == ExitCode.OK, published.output
    assert _data(published)["scan"]["accepted_now"] is True
    assert _keys(buckets, DEV_BUCKET) == sorted(KEYS)


def test_the_command_a_dry_run_over_a_restored_copy_names_publishes_from_the_copy_as_typed(
    stale_world: SyntheticRun, buckets: S3Client, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DEBATE_CASELIST__RUN_STATE", "bucket")
    _place_the_lock(buckets, held_until=None)
    copy = _restored_copy(tmp_path / "copy-root", planted_tags=PLANTED_TOURNAMENT)

    dry = landscape(
        stale_world, "--caselist", CASELIST, "--restored-copy", str(copy), "--publish", "--dry-run"
    )
    assert dry.exit_code == ExitCode.DOMAIN_FAILURE, dry.output
    details = _data_of_failure(dry)
    command = details["publish_command"]
    assert command == (
        f"debate-research --json landscape report --caselist {CASELIST} --publish "
        f"--config-dir {stale_world.config_dir} --restored-copy {copy} "
        f"--accept-scan-hits {details['scan']['digest']}"
    )
    published = runner.invoke(create_app(), shlex.split(command)[1:])

    assert published.exit_code == ExitCode.OK, published.output
    assert set(KEYS) <= set(_keys(buckets, DEV_BUCKET))


@pytest.mark.parametrize(
    ("typed", "code"),
    [
        pytest.param((), "SCAN_HITS_NOT_ACCEPTED", id="no digest"),
        pytest.param(("--accept-scan-hits", "0" * 12), "SCAN_DIGEST_STALE", id="a stale digest"),
    ],
)
def test_a_publishs_scan_refusal_reads_as_before_word_for_word(
    planted_world: SyntheticRun,
    buckets: S3Client,
    monkeypatch: pytest.MonkeyPatch,
    typed: tuple[str, ...],
    code: str,
) -> None:
    refused = landscape(planted_world, "--caselist", CASELIST, "--publish", *typed)

    assert refused.exit_code == ExitCode.DOMAIN_FAILURE, refused.output
    error = _error(refused)
    assert error["code"] == code
    digest = error["details"]["scan"]["digest"]
    hint = (
        f"Read each hit's line above. If none names a team, run again with --accept-scan-hits {digest}; "
        f"the report is written locally at {planted_world.data_dir / LOCAL_BUNDLE}."
    )
    assert error["hint"] == hint
    assert "publish_command" not in error["details"]
    assert (planted_world.data_dir / LOCAL_BUNDLE / "report.md").is_file()

    monkeypatch.setenv("COLUMNS", "2000")
    shown = landscape(planted_world, "--caselist", CASELIST, "--publish", *typed, json_output=False)

    assert shown.exit_code == ExitCode.DOMAIN_FAILURE, shown.output
    assert hint in _flat(shown.output)
    assert "dry run" not in _flat(shown.output).lower()
    assert _keys(buckets, DEV_BUCKET) == []


# ------------------------------------------------------------------------------------------------
# v1-e32-t07: `landscape evaluate` (ac4), over a stub evaluation: the service is tested in
# debate_core's test_landscape_model_stage.py; this is the handler's gate, exit codes and JSON.
# ------------------------------------------------------------------------------------------------


def _evaluated(**changes: Any) -> FormatEvaluation:
    """A stub evaluation. Unless `changes` give them, the model's and the pipeline's scores (`v1-e32-t43`)
    count what its `counted` and `correct` count, so the bar reads the same accuracy as before."""
    base = FormatEvaluation(
        caselist=CASELIST,
        event="POLICY",
        topic_id=SYNTHETIC_RUN_TOPIC,
        taxonomy_version="1.0.0",
        prompt_version="1.0.0",
        snapshot=None,
        labelled=30,
        found=30,
        asked=30,
        calls=2,
        counted=20,
        correct=18,
        placed_below_threshold=6,
        placed_labelled_none=1,
        sent=NameScan(texts=2),
        cassettes=NameScan(texts=2),
        repair_cassettes=NameScan(texts=1),
    )
    changed = dataclasses.replace(base, **changes)
    alone = LabelledScore(
        labelled=changed.labelled,
        counted=changed.counted,
        correct=changed.correct,
        refused=3,
        below_threshold=changed.placed_below_threshold,
    )
    scores = {
        "model_alone": alone,
        "pipeline": dataclasses.replace(alone, refused=2, by_headings=2, decided_none=1),
    }
    return dataclasses.replace(changed, **{name: changes.get(name, score) for name, score in scores.items()})


def _record_labels(sample: Path) -> None:
    """The sidecar the coach's sitting writes beside the labels file (`v1-e32-t58`)."""
    digest_path(sample).write_text(digest_line(labels_digest(sample.read_bytes()), sample), encoding="ascii")


@pytest.fixture
def sample_files(tmp_path: Path) -> tuple[Path, Path]:
    sample = tmp_path / "coach-sample.csv"
    sample.write_text("sample_row,position\n1,spending-da\n", encoding="utf-8")
    _record_labels(sample)
    rows = tmp_path / "coach-sample.jsonl"
    rows.write_text('{"schema": "local-classifier-sample-1"}\n', encoding="utf-8")
    return sample, rows


def _stub_evaluation(monkeypatch: pytest.MonkeyPatch, result: FormatEvaluation) -> list[bool]:
    asked: list[bool] = []

    class Stub:
        async def evaluate(
            self, caselist: str, sample: Any, rows: Any, *, snapshot: Any = None
        ) -> FormatEvaluation:
            return result

    def build(
        self: container_module.ServiceContainer,
        *,
        config_dir: Path,
        record: bool,
        route: TaskClass | None = None,
    ) -> Stub:
        asked.append(record)
        return Stub()

    monkeypatch.setattr(container_module.ServiceContainer, "landscape_evaluation", build)
    return asked


def _plain_display(world: SyntheticRun, sample_files: tuple[Path, Path]) -> str:
    """The evaluation's display, without --json."""
    sample, rows = sample_files
    command = ["landscape", "evaluate", "--config-dir", str(world.config_dir), "--caselist", CASELIST]
    return runner.invoke(create_app(), [*command, "--sample", str(sample), "--sample-rows", str(rows)]).output


def evaluate(world: SyntheticRun, sample_files: tuple[Path, Path], *arguments: str) -> Result:
    sample, rows = sample_files
    command = [
        "--json",
        "landscape",
        "evaluate",
        "--config-dir",
        str(world.config_dir),
        "--caselist",
        CASELIST,
    ]
    return runner.invoke(
        create_app(), [*command, "--sample", str(sample), "--sample-rows", str(rows), *arguments]
    )


def test_evaluate_meeting_the_bar_with_clean_scans_exits_0_and_counts_it(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _stub_evaluation(monkeypatch, _evaluated())

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.OK, result.output
    data = _data(result)
    assert (data["counted"], data["correct"], data["accuracy"], data["meets_target"]) == (20, 18, 0.9, True)
    assert data["scan"]["cassettes"] == {
        "texts": 2,
        "schools": 0,
        "team_codes": 0,
        "other_names": 0,
        "clean": True,
        "set_aside": {},
    }
    assert data["scan"]["repair_cassettes"] == {
        "texts": 1,
        "schools": 0,
        "team_codes": 0,
        "other_names": 0,
        "clean": True,
        "set_aside": {},
    }
    assert asked == [False]


# v1-e32-t44: a scan whose every named text's hits a trusted mark set aside is clean, and the bar reads it.
NOTHING_SET_ASIDE = {"texts": 0, "hits": 0, "json_key": 0, "in_taxonomy": 0}
ALL_SET_ASIDE = NameScan(
    texts=3,
    schools=3,
    team_codes=2,
    texts_left=0,
    set_aside={"texts": 3, "hits": 27, "json_key": 22, "in_taxonomy": 5},
)


def test_evaluate_meets_the_bar_with_a_cassette_scan_whose_every_hit_was_set_aside(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _evaluated(cassettes=ALL_SET_ASIDE))

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["scan"]["cassettes"] == {
        "texts": 3,
        "schools": 3,
        "team_codes": 2,
        "other_names": 0,
        "clean": True,
        "set_aside": {"texts": 3, "hits": 27, "json_key": 22, "in_taxonomy": 5},
    }
    shown = " ".join(_plain_display(world, sample_files).split())
    assert (
        "Of the cassettes: 3 text(s), 3 naming a school, 2 a team code, 0 a tournament (3 set aside as "
        "clean: 27 hit(s), each a JSON key's name or a taxonomy word; a JSON key 22, a taxonomy word 5)."
    ) in shown


def test_evaluate_displays_the_repair_cassettes_scan(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _evaluated())

    shown = " ".join(_plain_display(world, sample_files).split())

    assert "Of the repair cassettes: 1 text(s), 0 naming a school, 0 a team code, 0 a tournament." in shown


# ------------------------------------------------------------------------------------------------
# v1-e32-t43: the pipeline's score (stage one's sure placements, the model for the rest) beside the
# model's own, in the JSON and the display; the bar reads the pipeline's (the PM's ruling, 2026-11-02).
# ------------------------------------------------------------------------------------------------

#: The model alone 10 of 20 (50%); the pipeline 19 of 21 (90.5%), 4 of them by the headings.
PIPELINE_MEETS = {
    "counted": 20,
    "correct": 10,
    "model_alone": LabelledScore(labelled=30, counted=20, correct=10, refused=3, below_threshold=6),
    "pipeline": LabelledScore(
        labelled=30, counted=21, correct=19, refused=2, below_threshold=6, by_headings=4, decided_none=1
    ),
}
#: The model alone 18 of 20 (90%); the pipeline 16 of 21 (76.2%).
MODEL_ALONE_MEETS = {
    "counted": 20,
    "correct": 18,
    "model_alone": LabelledScore(labelled=30, counted=20, correct=18, refused=3, below_threshold=6),
    "pipeline": LabelledScore(
        labelled=30, counted=21, correct=16, refused=2, below_threshold=6, by_headings=4, decided_none=1
    ),
}


def test_evaluate_json_reports_the_pipelines_score_beside_the_models_own(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _evaluated(**PIPELINE_MEETS))

    data = _data(evaluate(world, sample_files))

    assert (data["bar_reads"], data["route"]) == ("pipeline", "high_volume")
    assert data["model_alone"] == {
        "labelled": 30,
        "counted": 20,
        "correct": 10,
        "accuracy": 0.5,
        "refused": 3,
        "below_threshold": 6,
        "coverage": 20 / 30,
    }
    assert data["pipeline"] == {
        "labelled": 30,
        "counted": 21,
        "correct": 19,
        "accuracy": 19 / 21,
        "refused": 2,
        "below_threshold": 6,
        "coverage": 21 / 30,
        "by_headings": 4,
        "decided_none": 1,
    }
    assert (data["accuracy"], data["meets_target"]) == (0.5, True)


def test_evaluate_bar_reads_the_pipeline_and_not_the_model_alone(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _evaluated(**PIPELINE_MEETS))
    meeting = evaluate(world, sample_files)
    _stub_evaluation(monkeypatch, _evaluated(**MODEL_ALONE_MEETS))
    missing = evaluate(world, sample_files)

    assert meeting.exit_code == ExitCode.OK, meeting.output
    assert missing.exit_code == ExitCode.DOMAIN_FAILURE, missing.output
    error = _error(missing)
    assert (error["code"], error["details"]["meets_target"], error["details"]["accuracy"]) == (
        "EVALUATION_BELOW_BAR",
        False,
        0.9,
    )
    assert "the pipeline's accuracy" in error["message"]


def test_evaluate_displays_the_pipelines_score_and_the_models_own(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _evaluated(**PIPELINE_MEETS))

    shown = " ".join(_plain_display(world, sample_files).split())

    assert (
        "As students meet it (the headings' sure placements, the model for the rest): counted 21, "
        "correct 19: 90.5% (bar 85%); 4 by the headings, 1 decided none by an override, 2 refused, "
        "6 below the threshold; coverage 21 of 30 (70.0%)."
    ) in shown
    assert (
        "The model alone: counted 20, correct 10: 50.0%; 3 refused, 6 below the threshold, 1 labelled none; "
        "coverage 20 of 30 (66.7%)."
    ) in shown


@pytest.mark.parametrize(
    "changes",
    [
        {"correct": 16},
        {"counted": 0, "correct": 0},
        {"cassettes": NameScan(texts=2, team_codes=1)},
        {"repair_cassettes": NameScan(texts=1, other_names=1)},
        {"cassettes": NameScan(texts=2, schools=1, texts_left=1, set_aside=NOTHING_SET_ASIDE)},
    ],
)
def test_evaluate_under_the_bar_or_with_a_name_in_a_cassette_exits_1(
    world: SyntheticRun,
    sample_files: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    changes: dict[str, Any],
) -> None:
    _stub_evaluation(monkeypatch, _evaluated(**changes))

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert _error(result)["code"] == "EVALUATION_BELOW_BAR"


def test_evaluate_record_is_refused_while_the_policy_leaves_question_four_open(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked = _stub_evaluation(monkeypatch, _evaluated())
    checkout = tmp_path / "checkout"
    (checkout / "docs" / "policies").mkdir(parents=True)
    (checkout / "docs" / "policies" / "caselist-data-use.md").write_text(
        OPEN_QUESTIONS_TABLE + "| 4 | The provider's no-retention terms | **Open** | Operator | E32 gate |\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(landscape_module, "find_repository_root", lambda *_: checkout)

    result = evaluate(world, sample_files, "--model-mode", "record")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert _error(result)["code"] == "MODEL_USE_NOT_YET_ALLOWED"
    assert asked == []


# ------------------------------------------------------------------------------------------------
# v1-e32-t37: the model-use gate reads open question 4 from the policy's open-questions table
#
# The real policy numbers a clause register row, a permitted use and an open question 4, in that order.
# Before this task the gate read the first `| 4 |` row, the clause register's, so it let a recording or
# a live run through while question 4 was open. `_policy_shaped` copies the real file's tables in order.
# ------------------------------------------------------------------------------------------------

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]


def _policy_shaped(question_four_status: str) -> str:
    return (
        "# Caselist and OpenEv data-use policy\n\n"
        "## Sources and terms\n\n### Clause register\n\n"
        "| # | Clause | What it says | What it means for us |\n|---|---|---|---|\n"
        "| 4 | Acceptable Use — rate limits | No downloading beyond set rate limits | A set rate |\n\n"
        "## Permitted uses\n\n| # | Use | Conditions |\n|---|---|---|\n"
        "| 4 | **Parsing, hashing, fingerprinting** of the corpus | Derived artefacts inherit the rules |\n\n"
        f"{OPEN_QUESTIONS_TABLE}"
        "| 3 | **OpenEv's distribution terms** | **Accepted as a known gap**, 2026-09-19 | The coach | — |\n"
        "| 4 | Confirmation that the model provider does not retain or train on our inputs | "
        f"{question_four_status} | Operator | [E32 gate](#e32--model-classification-of-the-corpus) |\n\n"
        "## Review and change control\n\n- Reviewed each season.\n"
    )


def _checkout_with_policy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, policy: str) -> None:
    checkout = tmp_path / "checkout"
    (checkout / "docs" / "policies").mkdir(parents=True)
    (checkout / "docs" / "policies" / "caselist-data-use.md").write_text(policy, encoding="utf-8")
    monkeypatch.setattr(landscape_module, "find_repository_root", lambda *_: checkout)


def test_model_use_gate_refuses_a_live_run_while_the_open_questions_table_leaves_question_four_open(
    world: SyntheticRun, model_router: _PlacesEverything, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _checkout_with_policy(monkeypatch, tmp_path, _policy_shaped("**Open**"))

    result = landscape(world, "--caselist", CASELIST, "--no-publish", "--model-mode", "live")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["details"]["open_question"]) == ("MODEL_USE_NOT_YET_ALLOWED", 4)
    assert "still open" in error["message"]
    assert model_router.calls == []
    assert not (world.data_dir / "landscape").exists()


def test_model_use_gate_refuses_a_recording_while_the_open_questions_table_leaves_question_four_open(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked = _stub_evaluation(monkeypatch, _evaluated())
    _checkout_with_policy(monkeypatch, tmp_path, _policy_shaped("**Open**"))

    result = evaluate(world, sample_files, "--model-mode", "record")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert _error(result)["code"] == "MODEL_USE_NOT_YET_ALLOWED"
    assert asked == []


def test_model_use_gate_allows_a_recording_once_the_open_questions_table_resolves_question_four(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked = _stub_evaluation(monkeypatch, _evaluated())
    _checkout_with_policy(
        monkeypatch,
        tmp_path,
        _policy_shaped("**Resolved** 2026-11-01 (version 1.20), by the coach's decision"),
    )

    result = evaluate(world, sample_files, "--model-mode", "record")

    assert result.exit_code == ExitCode.OK, result.output
    assert asked == [True]


def test_model_use_gate_refuses_a_recording_when_the_policy_has_no_open_questions_heading(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    asked = _stub_evaluation(monkeypatch, _evaluated())
    policy = _policy_shaped("**Resolved** 2026-11-01").replace("## Open questions\n", "## Questions\n")
    _checkout_with_policy(monkeypatch, tmp_path, policy)

    result = evaluate(world, sample_files, "--model-mode", "record")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert error["code"] == "MODEL_USE_NOT_YET_ALLOWED"
    assert "no `## Open questions` heading" in error["message"]
    assert asked == []


def test_model_use_gate_allows_a_recording_under_the_policy_in_this_checkout(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Version 1.20 resolved question 4 (2026-11-01). Reopening it fails this test, as it should."""
    asked = _stub_evaluation(monkeypatch, _evaluated())
    assert (REPOSITORY_ROOT / "docs" / "policies" / "caselist-data-use.md").is_file()
    monkeypatch.setattr(landscape_module, "find_repository_root", lambda *_: REPOSITORY_ROOT)

    result = evaluate(world, sample_files, "--model-mode", "record")

    assert result.exit_code == ExitCode.OK, result.output
    assert asked == [True]


# ------------------------------------------------------------------------------------------------
# v1-e32-t33: an evaluation the model stopped partway is judged by its stop, as a report's is
#
# The stub evaluation meets the bar on the cards it was answered about, so before this task the stop
# went unnoticed (exit 0); stopped below the bar it read as a verdict (exit 1, EVALUATION_BELOW_BAR).
# A cause on RETRYABLE_PROVIDER_FAILURES exits 3, a refused or unclassified one 1. `error.details`
# keeps every key of the evaluation's summary and adds the stop's.
# ------------------------------------------------------------------------------------------------

#: `landscape evaluate`'s summary keys, written out from `evaluation_summary`: none is removed or renamed.
EVALUATION_KEYS = {
    "caselist",
    "event",
    "topic_id",
    "taxonomy_version",
    "prompt_version",
    "snapshot",
    "labelled",
    "found",
    "asked",
    "calls",
    "counted",
    "correct",
    "accuracy",
    "target",
    "meets_target",
    "placed_below_threshold",
    "placed_labelled_none",
    "refused",
    "input_tokens",
    "output_tokens",
    "interrupted",
    "scan",
    "bar_reads",
    "model_alone",
    "pipeline",
    "route",
}


def _stopped(stop: ProviderError, **changes: Any) -> FormatEvaluation:
    """Stopped after 12 of the 30 labelled cards, the 12 answered meeting the bar."""
    return _evaluated(
        **{"interrupted_by": stop, "asked": 12, "unanswered": 18, "counted": 10, "correct": 9, **changes}
    )


@pytest.mark.parametrize(
    ("stop", "cause_code", "wait"), STOPS_A_RETRY_MAY_CURE, ids=STOPS_A_RETRY_MAY_CURE_IDS
)
def test_evaluate_stopped_by_a_retryable_cause_exits_3_with_the_causes_code(
    world: SyntheticRun,
    sample_files: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    stop: ProviderError,
    cause_code: str,
    wait: float | None,
) -> None:
    _stub_evaluation(monkeypatch, _stopped(stop))

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["exit_code"]) == ("MODEL_STAGE_INTERRUPTED", 3)
    details = error["details"]
    assert set(details) == EVALUATION_KEYS | STOP_KEYS | (
        {"retry_after_seconds"} if wait is not None else set()
    )
    assert (details["cause_code"], details["error"], details["sent"], details["unanswered"]) == (
        cause_code,
        type(stop).__name__,
        12,
        18,
    )
    assert (details["interrupted"], details["asked"], details["meets_target"]) == (
        type(stop).__name__,
        12,
        True,
    )
    assert details.get("retry_after_seconds") == wait


@pytest.mark.parametrize(
    ("stop", "cause_code"),
    [
        (
            ModelAccessDenied("bedrock", "fake-model", "AccessDeniedException: not granted"),
            "MODEL_ACCESS_DENIED",
        ),
        (
            ModelRequestRejected("bedrock", "fake-model", "ValidationException", "temperature is refused"),
            "MODEL_REQUEST_REJECTED",
        ),
        (ProviderError("bedrock", "a failure nobody classified"), "PROVIDER_ERROR"),
    ],
    ids=["access-denied", "request-rejected", "unclassified"],
)
def test_evaluate_stopped_by_a_refused_or_unclassified_cause_exits_1_with_the_causes_code(
    world: SyntheticRun,
    sample_files: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    stop: ProviderError,
    cause_code: str,
) -> None:
    _stub_evaluation(monkeypatch, _stopped(stop))

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["exit_code"], error["details"]["cause_code"]) == (
        "MODEL_STAGE_INTERRUPTED",
        1,
        cause_code,
    )
    assert set(error["details"]) == EVALUATION_KEYS | STOP_KEYS


def test_evaluate_throttled_below_the_bar_is_judged_by_its_stop_not_the_bar(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _stopped(ProviderRateLimited("bedrock", "ThrottlingException"), correct=5))

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    assert (_error(result)["code"], _error(result)["details"]["meets_target"]) == (
        "MODEL_STAGE_INTERRUPTED",
        False,
    )


def test_evaluate_completed_below_the_bar_exits_1_with_no_stop_in_its_details(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_evaluation(monkeypatch, _evaluated(correct=16))

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert (error["code"], error["exit_code"]) == ("EVALUATION_BELOW_BAR", 1)
    assert set(error["details"]) == EVALUATION_KEYS


def test_evaluate_throttled_with_a_name_in_a_cassette_exits_1_for_the_scan(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A name the scan found is a verdict a retry does not change, so it decides before the stop."""
    named = _stopped(
        ProviderRateLimited("bedrock", "ThrottlingException"), cassettes=NameScan(texts=2, team_codes=1)
    )
    _stub_evaluation(monkeypatch, named)

    result = evaluate(world, sample_files)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert _error(result)["code"] == "EVALUATION_BELOW_BAR"


# ------------------------------------------------------------------------------------------------
# v1-e32-t39: `landscape evaluate --breakdown`, over a stub breakdown holding one card of each counted
# outcome and a planted hit. The hit's words reach the terminal only: never `--json`, a log or a file.
# ------------------------------------------------------------------------------------------------

#: An invented hit's words, distinctive so that a leak of any of them is found wherever it lands.
PLANTED_HIT = ScanHit(
    text="cassette 2",
    where=HitField.RATIONALE,
    kind=HitKind.SCHOOL,
    matched="quillfeather academy",
    before="as read at",
    after="in the final",
)


def _broken_down() -> EvaluationBreakdown:
    placed = DeterministicPlacement(position_id=None, method=None, confidence=0.0, sent_to_model=True)
    return EvaluationBreakdown(
        evaluation=_evaluated(labelled=3, found=3, asked=3, calls=2, counted=2, correct=1),
        cards=(
            CardBreakdown(
                "spending-da",
                "da",
                CardOutcome.CORRECT,
                answer="spending-da",
                confidence=0.9,
                deterministic=placed,
                sample_row=1,
                batch=1,
            ),
            CardBreakdown(
                "spending-da",
                "da",
                CardOutcome.WRONG_KIND,
                answer="states-cp",
                confidence=0.8,
                deterministic=placed,
                sample_row=2,
                batch=1,
            ),
            CardBreakdown(
                "none",
                "none",
                CardOutcome.REFUSED,
                refusal="NO_POSITION",
                deterministic=placed,
                sample_row=3,
                batch=1,
            ),
        ),
        batches=(
            BatchBreakdown(
                number=1, cards=3, calls=2, outcome="repaired", problems={"string_too_long": 1}, error_count=1
            ),
        ),
        cassette_hits=(PLANTED_HIT,),
    )


def _stub_breakdown(monkeypatch: pytest.MonkeyPatch, result: EvaluationBreakdown) -> list[bool]:
    asked: list[bool] = []

    class Stub:
        async def break_down(
            self, caselist: str, sample: Any, rows: Any, *, snapshot: Any = None
        ) -> EvaluationBreakdown:
            logging.getLogger("debate_core").info("broken down", extra={"cards": len(result.cards)})
            return result

    def build(
        self: container_module.ServiceContainer,
        *,
        config_dir: Path,
        record: bool,
        route: TaskClass | None = None,
    ) -> Stub:
        asked.append(record)
        return Stub()

    monkeypatch.setattr(container_module.ServiceContainer, "landscape_evaluation", build)
    return asked


def _breakdown(world: SyntheticRun, sample_files: tuple[Path, Path], *arguments: str) -> Result:
    sample, rows = sample_files
    return runner.invoke(
        create_app(),
        [
            *arguments,
            "landscape",
            "evaluate",
            "--config-dir",
            str(world.config_dir),
            "--caselist",
            CASELIST,
            "--sample",
            str(sample),
            "--sample-rows",
            str(rows),
            "--breakdown",
        ],
    )


def test_evaluate_breakdown_json_counts_the_hits_and_holds_none_of_their_words(
    world: SyntheticRun,
    sample_files: tuple[Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    tmp_path: Path,
) -> None:
    asked = _stub_breakdown(monkeypatch, _broken_down())
    monkeypatch.setattr(landscape_module, "_stdout_is_a_terminal", lambda: True)
    caplog.set_level(logging.DEBUG)

    result = _breakdown(world, sample_files, "--json")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert asked == [False]
    details = _error(result)["details"]
    breakdown = details["breakdown"]
    assert breakdown["outcomes"]["correct"] == 1
    assert sum(breakdown["outcomes"].values()) == 3
    assert breakdown["batches"] == [
        {
            "batch": 1,
            "cards": 3,
            "calls": 2,
            "outcome": "repaired",
            "problems": {"string_too_long": 1},
            "error_count": 1,
        }
    ]
    assert breakdown["scan_hits"]["cassettes"] == {
        "hits": 1,
        "by_kind_and_field": {"school": {"model rationale": 1}},
        "tournament_hits_naming_a_team": 0,
        "in_taxonomy": 0,
        "json_key": 0,
        "in_input": 0,
        "marks_by_field": {
            "model rationale": {"hits": 1, "team_name": 0, "in_taxonomy": 0, "json_key": 0, "in_input": 0}
        },
    }
    leaked = [PLANTED_HIT.matched, PLANTED_HIT.before, PLANTED_HIT.after, "quillfeather"]
    assert not any(words in result.output for words in leaked)
    assert not any(words in caplog.text for words in leaked)
    for path in tmp_path.rglob("*"):
        if path.is_file():
            assert "quillfeather" not in path.read_bytes().decode("utf-8", errors="replace"), path


def test_evaluate_breakdown_counts_the_answers_naming_a_generic_position(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e32-t49`: row 1 is a named kritik's card answered generic and counted wrong, row 2 a generic card
    answered generic below the threshold; the stub's other card names no generic position."""
    placed = DeterministicPlacement(position_id=None, method=None, confidence=0.0, sent_to_model=True)
    result = EvaluationBreakdown(
        evaluation=_evaluated(labelled=3, found=3, asked=3, calls=1, counted=2, correct=1),
        cards=(
            CardBreakdown(
                "cap-k",
                "k",
                CardOutcome.WRONG_POSITION_SAME_KIND,
                answer="generic-k",
                confidence=0.9,
                deterministic=placed,
                sample_row=1,
            ),
            CardBreakdown(
                "generic-k",
                "k",
                CardOutcome.BELOW_THRESHOLD,
                answer="generic-k",
                confidence=0.5,
                deterministic=placed,
                sample_row=2,
            ),
            CardBreakdown(
                "spending-da",
                "da",
                CardOutcome.CORRECT,
                answer="spending-da",
                confidence=0.9,
                deterministic=placed,
                sample_row=3,
            ),
        ),
        batches=(),
        generic={"generic-k": "k"},
    )
    _stub_breakdown(monkeypatch, result)

    outcome = _breakdown(world, sample_files, "--json")

    assert _error(outcome)["details"]["breakdown"]["generic_answers"] == {
        "answers": 2,
        "above_threshold": 1,
        "correct": 0,
        "wrong": 1,
        "named_label_rows": [1],
    }


def test_evaluate_breakdown_lists_each_hit_in_a_terminal(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _stub_breakdown(monkeypatch, _broken_down())
    monkeypatch.setattr(landscape_module, "_stdout_is_a_terminal", lambda: True)

    result = _breakdown(world, sample_files)

    shown = _flat(result.stdout)
    assert (
        "1. cassette 2 | model rationale | school | ... as read at [quillfeather academy] in the final ..."
        in shown
    )
    assert landscape_module.HITS_NOTICE in shown
    assert (
        "Breakdown of the 3 labelled card(s): correct 1, wrong_stance 0, wrong_position_same_kind 0, "
        "wrong_kind 1" in shown
    )
    assert "Batches: 1: 3 card(s), 2 call(s), repaired (string_too_long 1)." in shown


def test_evaluate_breakdown_withholds_the_hits_when_stdout_is_not_a_terminal(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`> file` or `| tee` makes a file of the output: the hits are counted there, never shown."""
    _stub_breakdown(monkeypatch, _broken_down())

    result = _breakdown(world, sample_files)

    assert "quillfeather" not in result.output
    assert "1 scan hit(s) withheld: stdout is not a terminal." in _flat(result.stdout)
    assert "Scan hits in the cassettes: 1 (school: model rationale 1)." in _flat(result.stdout)


def test_evaluate_breakdown_refuses_record_mode_before_building_anything(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _stub_breakdown(monkeypatch, _broken_down())

    result = _breakdown(world, sample_files, "--json")
    asked.clear()
    sample, rows = sample_files
    refused = runner.invoke(
        create_app(),
        [
            "--json",
            "landscape",
            "evaluate",
            "--config-dir",
            str(world.config_dir),
            "--caselist",
            CASELIST,
            "--sample",
            str(sample),
            "--sample-rows",
            str(rows),
            "--breakdown",
            "--model-mode",
            "record",
        ],
    )

    assert result.exit_code == ExitCode.DOMAIN_FAILURE
    assert refused.exit_code == ExitCode.USAGE_ERROR, refused.output
    assert _error(refused)["code"] == "BREAKDOWN_REPLAYS_ONLY"
    assert asked == []


def test_evaluate_breakdown_counts_the_cards_scored_correct_on_their_second_label(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """v1-e32-t41: card 1 is right on its second label, card 2 has one it missed; card 3 has none."""
    original = _broken_down()
    first, second, third = original.cards
    cards = (
        dataclasses.replace(first, label="states-cp", label_kind="cp", also="spending-da"),
        dataclasses.replace(second, also="costs-advantage"),
        third,
    )
    _stub_breakdown(monkeypatch, dataclasses.replace(original, cards=cards))

    result = _breakdown(world, sample_files, "--json")

    breakdown = _error(result)["details"]["breakdown"]
    assert breakdown["second_label"] == {"cards": 2, "correct": 1}
    assert [card["also"] for card in breakdown["cards"]] == ["spending-da", "costs-advantage", None]
    assert {"label": "states-cp", "answer": "spending-da", "cards": 1} in breakdown["confusion"]
    shown = _flat(_breakdown(world, sample_files).stdout)
    assert "Second labels: 2 card(s), 1 scored correct on the second label." in shown


# ------------------------------------------------------------------------------------------------
# v1-e32-t41: `landscape evaluate --check-sample` reads the coach's sample as the evaluation does and
# counts it, over the real container and synthetic26's taxonomy, reading no card and asking no model.
# ------------------------------------------------------------------------------------------------


def _sample(tmp_path: Path, csv_text: str) -> tuple[Path, Path]:
    sample = tmp_path / "coach-sample-labelled.csv"
    sample.write_text(csv_text, encoding="utf-8")
    _record_labels(sample)
    rows = tmp_path / "coach-sample.jsonl"
    lines = ['{"schema": "local-classifier-sample-1"}']
    lines += [json.dumps({"sample_row": row, "item_id": f"{'a' * 64}:{row}"}) for row in range(1, 6)]
    rows.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sample, rows


def _asks_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reading a card or asking the model fails the test."""

    def refuse(*_: Any, **__: Any) -> Any:
        raise AssertionError("--check-sample read a card or asked the model")

    monkeypatch.setattr("debate_core.application.landscape_model_evaluation.read_seed_sources", refuse)
    monkeypatch.setattr(ModelClassificationStage, "run", refuse)


def _check_sample(world: SyntheticRun, files: tuple[Path, Path], *arguments: str) -> Result:
    sample, rows = files
    command = [
        "--json",
        "landscape",
        "evaluate",
        "--config-dir",
        str(world.config_dir),
        "--caselist",
        CASELIST,
    ]
    return runner.invoke(
        create_app(),
        [
            *command,
            "--snapshot",
            "2026-09-15",
            "--sample",
            str(sample),
            "--sample-rows",
            str(rows),
            *arguments,
        ],
    )


def test_evaluate_check_sample_counts_the_rows_by_label_kind_and_asks_no_model(
    world: SyntheticRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _asks_nothing(monkeypatch)
    files = _sample(
        tmp_path,
        "sample_row,position,also\n1,states-cp,spending-da\n2,spending-da,\n3,none,\n4,unsure,\n"
        "5,costs-advantage,single-payer-aff\n",
    )

    result = _check_sample(world, files, "--check-sample")

    assert result.exit_code == ExitCode.OK, result.output
    assert json.loads(result.stdout)["data"] == {
        "caselist": CASELIST,
        "topic_id": SYNTHETIC_RUN_TOPIC,
        "taxonomy_version": "1.0.0",
        "snapshot": "2026-09-15",
        "labelled": 4,
        "by_label_kind": {"advantage": 1, "cp": 1, "da": 1, "none": 1},
        "second_labels": {"rows": 2, "by_kind": {"aff": 1, "da": 1}},
        "by_stance": {"answers": 0, "reads": 3},
    }


def test_evaluate_check_sample_displays_its_counts(
    world: SyntheticRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _asks_nothing(monkeypatch)
    sample, rows = _sample(tmp_path, "sample_row,position\n1,states-cp\n2,none\n")
    command = ["landscape", "evaluate", "--config-dir", str(world.config_dir), "--caselist", CASELIST]

    result = runner.invoke(
        create_app(),
        [
            *command,
            "--snapshot",
            "2026-09-15",
            "--sample",
            str(sample),
            "--sample-rows",
            str(rows),
            "--check-sample",
        ],
    )

    assert result.exit_code == ExitCode.OK, result.output
    assert (
        f"The coach's sample reads against {SYNTHETIC_RUN_TOPIC} 1.0.0 ({CASELIST}, snapshot 2026-09-15): "
        "2 labelled row(s); by the label's kind: cp 1, none 1; by the label's stance: answers 0, reads 1. "
        "Second labels: 0. No model was asked."
    ) in _flat(result.stdout)


# v1-e32-t46: a label written `at:<id>` answers the position; `--check-sample` counts the stances.


def test_evaluate_check_sample_counts_the_rows_by_their_labels_stance(
    world: SyntheticRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _asks_nothing(monkeypatch)
    files = _sample(
        tmp_path,
        "sample_row,position,also\n1,at:states-cp,\n2,spending-da,at:spending-da\n3,none,\n"
        "4,AT:costs-advantage,\n",
    )

    result = _check_sample(world, files, "--check-sample")

    assert result.exit_code == ExitCode.OK, result.output
    data = json.loads(result.stdout)["data"]
    assert data["by_stance"] == {"answers": 2, "reads": 1}
    assert data["by_label_kind"] == {"advantage": 1, "cp": 1, "da": 1, "none": 1}
    assert data["second_labels"] == {"rows": 1, "by_kind": {"da": 1}}


@pytest.mark.parametrize("cell", ["at:none", "at:", "at:made-up-cp"])
def test_evaluate_check_sample_refuses_a_stance_label_naming_nothing_by_its_row(
    world: SyntheticRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, cell: str
) -> None:
    _asks_nothing(monkeypatch)

    result = _check_sample(
        world, _sample(tmp_path, f"sample_row,position\n1,states-cp\n2,{cell}\n"), "--check-sample"
    )

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert error["code"] == "EVALUATION_REFUSED"
    assert "row 2" in error["message"]
    assert "made-up" not in error["message"]


def test_evaluate_breakdown_gives_each_card_its_stances_and_counts_wrong_stances(
    world: SyntheticRun, sample_files: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """v1-e32-t46: card 1 answers its label's position with the other stance; card 2's label answers."""
    original = _broken_down()
    first, second, third = original.cards
    sure = DeterministicPlacement(
        position_id="states-cp", method="ALIAS", confidence=1.0, sent_to_model=False, stance=Stance.ANSWERS
    )
    cards = (
        dataclasses.replace(
            first,
            outcome=CardOutcome.WRONG_STANCE,
            stance=Stance.ANSWERS,
            answer_stance=Stance.READS,
            deterministic=sure,
        ),
        dataclasses.replace(second, stance=Stance.ANSWERS, answer_stance=Stance.READS),
        third,
    )
    _stub_breakdown(monkeypatch, dataclasses.replace(original, cards=cards))

    result = _breakdown(world, sample_files, "--json")

    breakdown = _error(result)["details"]["breakdown"]
    assert breakdown["outcomes"]["wrong_stance"] == 1
    card = breakdown["cards"][0]
    assert (card["outcome"], card["stance"], card["also_stance"], card["answer_stance"]) == (
        "wrong_stance",
        "answers",
        "reads",
        "reads",
    )
    assert card["deterministic"]["stance"] == "answers"
    assert breakdown["cards"][2]["answer_stance"] is None
    assert {"label": "at:spending-da", "answer": "spending-da", "cards": 1} in breakdown["confusion"]
    shown = _flat(_breakdown(world, sample_files).stdout)
    assert "row 1, None: at:spending-da (da) -> wrong_stance, spending-da 0.90" in shown


@pytest.mark.parametrize(
    ("csv_text", "refused"),
    [
        ("sample_row,position,also\n1,states-cp,states-cp\n", "row 1's second label is its first"),
        ("sample_row,position,also\n1,states-cp,none\n", "row 1's second label is none"),
        ("sample_row,position,also\n1,states-cp,made-up-cp\n", "row 1's second label is not an active id"),
        ("sample_row,position,also\n1,none,states-cp\n", "row 1 is labelled none and names a second label"),
    ],
)
def test_evaluate_check_sample_refuses_a_bad_second_label_by_its_row(
    world: SyntheticRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, csv_text: str, refused: str
) -> None:
    _asks_nothing(monkeypatch)

    result = _check_sample(world, _sample(tmp_path, csv_text), "--check-sample")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = _error(result)
    assert error["code"] == "EVALUATION_REFUSED"
    assert refused in error["message"]


@pytest.mark.parametrize("other", [("--breakdown",), ("--model-mode", "record")])
def test_evaluate_check_sample_runs_alone(
    world: SyntheticRun, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, other: tuple[str, ...]
) -> None:
    asked = _stub_breakdown(monkeypatch, _broken_down())

    result = _check_sample(
        world, _sample(tmp_path, "sample_row,position\n1,states-cp\n"), "--check-sample", *other
    )

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert _error(result)["code"] == "CHECK_SAMPLE_ASKS_NO_MODEL"
    assert asked == []


LATE_DISCLOSURE_TOPICS = f"""\
schema_version: 1
topics:
  - id: policy-earlier-topic
    event: POLICY
    label: Earlier policy
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-01, to: 2026-09-08}}
  - id: policy-synthetic-topic
    event: POLICY
    taxonomy_version: 1.0.0
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-09, to: 2026-12-31, late_disclosures_on_earlier_topic: true}}
"""
"""synthetic26 with a topic before its taxonomy's and the late-disclosure key (`v1-e32-t51`)."""


def test_json_gives_the_late_disclosures_even_at_zero_when_the_range_has_an_earlier_topic(
    world: SyntheticRun,
) -> None:
    (world.config_dir / "topics.yaml").write_text(LATE_DISCLOSURE_TOPICS, encoding="utf-8")

    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["late_disclosures"] == {
        "snapshot": "2026-09-15",
        "range_from": "2026-09-09",
        "earlier_topic": "Earlier policy",
        "moved": True,
        "disclosures": 2,
        "late": 0,
        "late_sources": 0,
        "this_topic_only": None,
        "earlier_topic_only": None,
    }


def test_json_has_no_late_disclosures_key_when_the_range_has_no_earlier_topic(world: SyntheticRun) -> None:
    result = landscape(world, "--caselist", CASELIST)

    assert result.exit_code == ExitCode.OK, result.output
    assert "late_disclosures" not in _data(result)
    assert "other_topic_files" not in _data(result)


EARLY_TOURNAMENT_TOPICS = f"""\
schema_version: 1
topics:
  - id: policy-earlier-topic
    event: POLICY
    label: Earlier policy
    check_words: [states]
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-01, to: 2026-09-07}}
  - id: policy-synthetic-topic
    event: POLICY
    taxonomy_version: 1.0.0
    check_words: [single payer]
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-09, to: 2026-12-31}}
    tournaments:
      - caselist: {CASELIST}
        name: The Lantern Classic
        spellings: [lantern]
        from: 2026-09-08
        to: 2026-09-08
        earlier_topic_files_set_apart: true
"""
"""synthetic26's 09-08 tournament on the taxonomy's topic early, its other files set apart (`v1-e32-t67`)."""


def test_a_dry_runs_json_counts_the_files_set_apart_as_the_other_topics(world: SyntheticRun) -> None:
    (world.config_dir / "topics.yaml").write_text(EARLY_TOURNAMENT_TOPICS, encoding="utf-8")

    result = landscape(world, "--caselist", CASELIST, "--dry-run")

    assert result.exit_code == ExitCode.OK, result.output
    assert _data(result)["other_topic_files"] == {
        "other_topic": "Earlier policy",
        "files": 2,
        "set_apart": 1,
        "both_topics": 0,
        "neither_topic": 0,
    }


# ------------------------------------------------------------------------------------------------
# The placements listing beside the queue (v1-e32-t64)
# ------------------------------------------------------------------------------------------------


def test_a_report_run_writes_the_placements_listing_beside_the_queue(world: SyntheticRun) -> None:
    """Counted by hand from `synthetic26`: `spending da` places three cards of teams ZT and PX, and `costs
    advantage` two of teams QW and PX; `single payer` and `states cp` are one team's each, left out."""
    result = landscape(world, "--caselist", CASELIST, "--no-publish")
    assert result.exit_code == ExitCode.OK, result.output
    path = placements_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC)
    assert _data(result)["placements"] == {
        "rows": 2,
        "placed_rows": 2,
        "none_rows": 0,
        "left_out_below_minimum_teams": 2,
        "location": str(path),
    }
    assert path.read_text(encoding="utf-8").splitlines() == [
        "normalized_heading,answer,placed_by,position,documents,teams,aff_teams,neg_teams,cards,"
        "cards_inherited,cards_tag_names_another,candidate_positions,decision",
        "spending da,false,alias,spending-da,2,2,0,2,3,0,0,,",
        "costs advantage,false,alias,costs-advantage,2,2,2,0,2,0,0,,",
    ]
    text = landscape(world, "--caselist", CASELIST, "--no-publish", json_output=False)
    assert text.exit_code == ExitCode.OK, text.output
    assert f"Placements listing: 2 rows ({path})." in text.output.splitlines()
