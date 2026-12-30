"""A landscape run's summaries of positions, written by a scripted model (`v1-e32-t70`).

The caselist is `synthetic26` (:mod:`debate_core.testing.landscape_run`), read under a taxonomy
that puts two positions over the minimum: `costs-advantage` and `spending-da`, each with three tags, one of
them read by two teams. Every school, code, tournament, tag and summary is invented.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from debate_core.application import landscape_summary_stage as stage_module
from debate_core.application.budget import BudgetExceededError
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.landscape_run import (
    LandscapeRunRequest,
    LandscapeRunResult,
    LandscapeRunService,
)
from debate_core.application.landscape_scan import ScanAcceptanceLog
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.landscape_summary_stage import (
    POSITION_SUMMARY_PROMPT_ID,
    POSITION_SUMMARY_VERSION,
    PositionSummaryStage,
    StopReason,
    SummariesNotAccepted,
    SummaryMode,
    SummaryRun,
    SummaryWriter,
    summary_material,
)
from debate_core.application.structured_output import REPAIR_PROMPT_ID, StructuredOutputGuard
from debate_core.arguments.landscape.matcher import tag_words
from debate_core.arguments.landscape.render import ARGUES_LEAD, SUMMARY_LEAD
from debate_core.domain.landscape import PositionKind, Taxonomy
from debate_core.domain.landscape_report import ImpactCard, LandscapeReport
from debate_core.domain.landscape_summaries import (
    AcceptedSummaries,
    LeftOutKind,
    LeftOutPosition,
    SummaryRules,
)
from debate_core.domain.landscape_texts import (
    AnalyticTextKind,
    LandscapeTexts,
    PositionTexts,
    QuotedText,
)
from debate_core.integrations.landscape.classification_store import LocalClassificationStore
from debate_core.integrations.landscape.position_summary_store import LocalPositionSummaryStore
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository
from debate_core.integrations.local import BLOB_DIRECTORY, FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_run import (
    SYNTHETIC_RUN_CASELIST,
    SYNTHETIC_RUN_TODAY,
    SYNTHETIC_RUN_TOPIC,
    SyntheticRun,
    plant_positions_to_summarize,
    plant_synthetic_run,
)

pytestmark = pytest.mark.anyio

REPOSITORY = Path(__file__).resolve().parents[4]
MODEL = "scripted-model"
ACCEPTED = SummaryRules(accepted=AcceptedSummaries(prompt_version=POSITION_SUMMARY_VERSION, model_id=MODEL))
COSTS = "Teams say one public plan would slow the rise in what families pay."
SPENDING = "Teams say more federal borrowing pushes private lenders out."
SCHOOL, CODE, TOURNAMENT = "Harrowgate Prep", "PX", "Thistle Open"
SCANNED_AS = {"school": SCHOOL, "code": CODE, "tournament": TOURNAMENT}


@pytest.fixture(scope="module")
def prompts() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY / "prompts")


@pytest.fixture
def world(tmp_path: Path) -> SyntheticRun:
    planted = plant_synthetic_run(tmp_path)
    plant_positions_to_summarize(planted)
    return planted


def said(text: str, *supports: str) -> dict[str, Any]:
    return {"sentences": [{"text": text, "supports": list(supports or ("i2",))}]}


class Keeping(PositionSummaryStage):
    """The stage, which also keeps what the run gave it."""

    given: dict[str, Any]

    async def run(self, mode: SummaryMode, **given: Any) -> SummaryRun:
        self.given = given
        return await super().run(mode, **given)


def stage_over(
    world: SyntheticRun,
    prompts: PromptRegistry,
    router: Any = None,
    *,
    rules: SummaryRules = ACCEPTED,
    cassettes: Callable[[], Mapping[str, str]] | None = None,
) -> Keeping:
    writer = SummaryWriter(
        guard=StructuredOutputGuard(router or ScriptedModelRouter(model_id=MODEL), prompts),
        model_id=MODEL,
        usd_per_1k=(0.003, 0.015),
        max_tokens=600,
        cassette_texts=cassettes,
    )
    return Keeping(
        store=LocalPositionSummaryStore(world.data_dir),
        rules=rules,
        today=lambda: SYNTHETIC_RUN_TODAY,
        writer=writer,
    )


async def run(
    world: SyntheticRun,
    stage: PositionSummaryStage | None,
    mode: SummaryMode = SummaryMode.SAVED,
    *,
    dry_run: bool = False,
) -> LandscapeRunResult:
    data_dir = world.data_dir
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=BLOB_DIRECTORY.parent)
    service = LandscapeRunService(
        taxonomies=YamlTaxonomyRepository.load(world.config_dir),
        config_dir=world.config_dir,
        parsed_store=LocalParsedStore(data_dir),
        local=LocalEvidence(
            objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
        ),
        suppression=RecordedSuppressionList(local_suppression_list_file(data_dir)),
        classifications=LocalClassificationStore(data_dir),
        objects=objects,
        run_log=None,
        reports_dir=data_dir / "reports" / "landscape",
        acceptances=ScanAcceptanceLog(data_dir / "landscape" / "scan-acceptances"),
        today=lambda: SYNTHETIC_RUN_TODAY,
        summaries=stage,
    )
    return await service.run(
        LandscapeRunRequest(caselist=SYNTHETIC_RUN_CASELIST, dry_run=dry_run, position_summaries=mode)
    )


def printed(result: LandscapeRunResult) -> list[str]:
    lines = result.bundle_files["schools.md"].splitlines()
    return [line.removeprefix(SUMMARY_LEAD) for line in lines if line.startswith(SUMMARY_LEAD)]


def saved_file(world: SyntheticRun) -> Path:
    return LocalPositionSummaryStore(world.data_dir).path(SYNTHETIC_RUN_CASELIST)


async def written(world: SyntheticRun, prompts: PromptRegistry) -> None:
    """Both positions' summaries, written by a live run and saved."""
    router = ScriptedModelRouter([said(COSTS), said(SPENDING)], model_id=MODEL)
    result = await run(world, stage_over(world, prompts, router), SummaryMode.LIVE)
    assert printed(result) == [SPENDING, COSTS]


def change_saved(world: SyntheticRun, old: str, new: str) -> None:
    path = saved_file(world)
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new), "utf-8")


# ------------------------------------------------------------------------------------------------
# Printed where the PM ruled, and nothing else changed
# ------------------------------------------------------------------------------------------------


async def test_a_summary_is_printed_under_the_fixed_line_of_its_own_page_and_nowhere_else(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    await written(world, prompts)
    result = await run(world, stage_over(world, prompts))

    lines = result.bundle_files["schools.md"].splitlines()
    at = lines.index("#### `spending-da`")
    assert lines[at + 1 : at + 7] == [
        "",
        f"{ARGUES_LEAD}Says new spending hurts the economy.",
        "",
        "**Written by AI from what teams disclosed. Check the files.** " + SPENDING,
        "",
        "| School | Team code | Side | Rounds | Team page |",
    ]
    others = {name: text for name, text in result.bundle_files.items() if name != "schools.md"}
    assert len(others) == 7
    assert not any(COSTS in text or SPENDING in text or "Written by AI" in text for text in others.values())
    assert result.scan.hits == ()


async def test_with_no_summary_the_report_is_byte_for_byte_as_it_was(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    before = (await run(world, None)).bundle_files

    assert (await run(world, stage_over(world, prompts))).bundle_files == before
    await written(world, prompts)
    # Saved, and the coach's reading has not accepted them: none is shown to a debater.
    not_accepted = stage_over(world, prompts, rules=SummaryRules())
    assert (await run(world, not_accepted)).bundle_files == before
    with pytest.raises(SummariesNotAccepted):
        await run(world, not_accepted, SummaryMode.LIVE)


async def test_a_run_with_the_stage_off_or_a_second_live_run_calls_no_model(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    await written(world, prompts)

    for mode in (SummaryMode.SAVED, SummaryMode.LIVE):
        router = ScriptedModelRouter(model_id=MODEL)
        result = await run(world, stage_over(world, prompts, router), mode)
        assert printed(result) == [SPENDING, COSTS]
        assert router.calls == []


async def test_a_dry_run_counts_what_it_would_ask_and_writes_nothing(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    router = ScriptedModelRouter(model_id=MODEL)
    result = await run(world, stage_over(world, prompts, router), SummaryMode.LIVE, dry_run=True)

    assert result.summaries is not None and result.summaries.material is not None
    assert (result.summaries.counts.to_ask, result.summaries.counts.asked) == (2, 0)
    assert result.summaries.material.under_minimum == 1
    assert router.calls == [] and not saved_file(world).exists()
    # What the coach's test draws from needs no accepted summary, and prints nothing.
    planned = await run(world, stage_over(world, prompts, router, rules=SummaryRules()), SummaryMode.PLAN)
    assert planned.summaries is not None and planned.summaries.material is not None
    assert (len(planned.summaries.material.positions), printed(planned), router.calls) == (2, [], [])


# ------------------------------------------------------------------------------------------------
# The coach's list
# ------------------------------------------------------------------------------------------------


async def test_a_position_on_the_list_is_never_sent_and_its_saved_summary_never_printed(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    await written(world, prompts)
    by_id = LeftOutPosition(position="spending-da", reason="The summary was wrong.")
    by_kind = LeftOutKind(topic=SYNTHETIC_RUN_TOPIC, kind=PositionKind.ADVANTAGE, reason="As the PM ruled.")
    listed = ACCEPTED.evolve(left_out=(by_id, by_kind))

    result = await run(world, stage_over(world, prompts, rules=listed))
    assert printed(result) == []
    assert (result.taxonomy_version, result.classification.counts.misses) == ("1.0.0", 0)

    saved_file(world).unlink()
    router = ScriptedModelRouter(model_id=MODEL)
    await run(world, stage_over(world, prompts, router, rules=listed), SummaryMode.LIVE)
    assert router.calls == []


# ------------------------------------------------------------------------------------------------
# Names: in what is sent, in an answer, in a cassette, in what is saved
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", SCANNED_AS.values(), ids=SCANNED_AS)
async def test_a_name_in_a_tag_a_scenario_or_a_quoted_text_is_not_sent(
    world: SyntheticRun, prompts: PromptRegistry, name: str
) -> None:
    stage = stage_over(world, prompts)
    result = await run(world, stage)
    report = _planted(result.report, f"As {name} argued, lenders leave")
    reading: SeedReading = stage.given["reading"]
    taxonomy: Taxonomy = stage.given["taxonomy"]

    material = summary_material(
        caselist=SYNTHETIC_RUN_CASELIST, reading=reading, taxonomy=taxonomy, report=report, rules=ACCEPTED
    )

    held = next(one for one in material.positions if one.position_id == "spending-da")
    texts = [(one.is_a, one.text) for one in held.disclosed]
    assert ("scenario", "as argued lenders leave scenario") in texts
    assert ("alternative", "as argued lenders leave alternative") in texts
    assert ("tag", "as argued lenders leave tag") in texts
    assert held.words_taken_out == 3 * len(name.split())
    assert not material.prompt_names_someone(held)


def _planted(report: LandscapeReport, text: str) -> LandscapeReport:
    """`report` with `text` in a spending tag, scenario name and quoted text."""
    first = next(card for card in report.top_cards if card.position_id == "spending-da")
    fields = first.model_dump() | {"tag": None, "scenario": f"{text} scenario"}
    impact = ImpactCard.model_validate(
        {name: None for name in ("internal_link_tag", "link_tag", "card_above_tag", "named_by")} | fields
    )
    quoted = QuotedText(
        position_id="spending-da",
        kind=AnalyticTextKind.K_ALTERNATIVE,
        rank=1,
        teams=1,
        text=f"{text} alternative",
    )
    texts = PositionTexts(position_id="spending-da", label="Spending DA", kind=quoted.kind, texts=(quoted,))
    tagged = tuple(
        card.model_copy(update={"tag": f"{text} tag"}) if card == first else card for card in report.top_cards
    )
    return report.model_copy(
        update={
            "top_cards": tagged,
            "impact_cards": (impact,),
            "texts": LandscapeTexts.model_construct(positions=(texts,), planks=()),
        }
    )


async def test_a_name_in_a_prompt_stops_the_stage_before_its_first_call_and_the_report_is_made(
    world: SyntheticRun, prompts: PromptRegistry, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    planted = plant_synthetic_run(
        tmp_path / "named", planted_tags={("neg-two", 0): f"At {TOURNAMENT}, lenders leave"}
    )
    plant_positions_to_summarize(planted)

    def takes_nothing_out(text: str, *_: object) -> str:
        return tag_words(text)

    # What the scan of the prompts is there to catch.
    monkeypatch.setattr(stage_module, "card_tag", takes_nothing_out)
    router = ScriptedModelRouter(model_id=MODEL)

    result = await run(planted, stage_over(planted, prompts, router), SummaryMode.LIVE)

    assert result.summaries is not None
    assert result.summaries.counts.prompts_naming_someone == 1
    assert result.summaries.counts.stopped_by is StopReason.PROMPT_NAMES_SOMEONE
    assert router.calls == [] and result.written


@pytest.mark.parametrize("name", SCANNED_AS.values(), ids=SCANNED_AS)
@pytest.mark.parametrize("in_the_retry", [False, True], ids=["first answer", "retry"])
async def test_a_name_in_an_answer_drops_that_summary_and_is_never_sent_back(
    world: SyntheticRun, prompts: PromptRegistry, name: str, in_the_retry: bool
) -> None:
    # The answer breaks another rule too, so only the name keeps it from a retry.
    named = said(f"Teams at {name} say 40 lenders leave.")
    too_long = said("They say " + "lenders leave " * 20 + "soon.")
    script = [*([too_long] if in_the_retry else []), named, said(SPENDING)]
    router = ScriptedModelRouter(script, model_id=MODEL)

    result = await run(world, stage_over(world, prompts, router), SummaryMode.LIVE)

    assert result.summaries is not None
    assert printed(result) == [SPENDING]
    assert result.summaries.counts.outcomes == {"name": 1, "written": 1}
    assert len(router.calls) == len(script)
    assert name not in saved_file(world).read_text("utf-8")
    # It is not asked about again while its inputs stand.
    again = ScriptedModelRouter(model_id=MODEL)
    await run(world, stage_over(world, prompts, again), SummaryMode.LIVE)
    assert again.calls == []


# In small letters where the scan reads any case, so the check on capitals does not refuse it first.
@pytest.mark.parametrize("name", [SCHOOL.lower(), CODE, TOURNAMENT.lower()], ids=SCANNED_AS)
async def test_a_saved_summary_that_names_someone_today_is_dropped_and_its_words_deleted(
    world: SyntheticRun, prompts: PromptRegistry, name: str
) -> None:
    await written(world, prompts)
    change_saved(world, "private lenders", f"{name} lenders")

    dry = await run(world, stage_over(world, prompts), dry_run=True)
    assert printed(dry) == [COSTS] and name in saved_file(world).read_text("utf-8")

    result = await run(world, stage_over(world, prompts))
    assert result.summaries is not None
    assert printed(result) == [COSTS]
    assert result.summaries.counts.dropped_for_a_name == 1
    assert name not in saved_file(world).read_text("utf-8")


async def test_a_name_in_a_cassette_stops_a_recording_before_the_next_call(
    world: SyntheticRun, prompts: PromptRegistry, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CI", raising=False)
    scripted = ScriptedModelRouter([said(f"Teams at {TOURNAMENT} say lenders leave.")], model_id=MODEL)
    recorder = RecordReplayModelRouter(scripted, mode=ModelMode.RECORD, cassette_dir=tmp_path / "cassettes")

    def cassettes() -> dict[str, str]:
        directories = (POSITION_SUMMARY_PROMPT_ID, REPAIR_PROMPT_ID)
        found = [path for one in directories for path in (tmp_path / "cassettes" / one).glob("*.json")]
        return {str(path): path.read_text("utf-8") for path in found}

    stage = stage_over(world, prompts, recorder, cassettes=cassettes)
    result = await run(world, stage, SummaryMode.LIVE)

    assert result.summaries is not None and result.written
    assert result.summaries.counts.stopped_by is StopReason.CASSETTE_NAMES_SOMEONE
    assert len(scripted.calls) == 1
    assert [json.loads(text)["caselists"] for text in cassettes().values()] == [[SYNTHETIC_RUN_CASELIST]]


# ------------------------------------------------------------------------------------------------
# What stops the calls, and what stops a saved summary
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "stopped"),
    [
        (
            BudgetExceededError(
                limit_name="per-run", limit_usd=1.5, spent_usd=1.49, ceiling_usd=0.02, model_id=MODEL
            ),
            StopReason.COST_CAP,
        ),
        (ProviderUnavailable("the model did not answer"), StopReason.PROVIDER),
    ],
)
async def test_at_the_cap_or_a_model_error_the_report_is_made_with_the_summaries_it_has(
    world: SyntheticRun, prompts: PromptRegistry, error: Exception, stopped: StopReason
) -> None:
    router = ScriptedModelRouter([said(COSTS), error], model_id=MODEL)
    result = await run(world, stage_over(world, prompts, router), SummaryMode.LIVE)

    assert result.summaries is not None and result.written
    assert result.summaries.counts.stopped_by is stopped
    assert printed(result) == [COSTS]
    # With the stage off the missing one is not asked for; the next live run asks only for it.
    off = ScriptedModelRouter(model_id=MODEL)
    assert printed(await run(world, stage_over(world, prompts, off))) == [COSTS]
    assert off.calls == []
    router = ScriptedModelRouter([said(SPENDING)], model_id=MODEL)
    assert printed(await run(world, stage_over(world, prompts, router), SummaryMode.LIVE)) == [
        SPENDING,
        COSTS,
    ]


@pytest.mark.parametrize("case", ["cited input gone", "fails a check", "another model", "another prompt"])
async def test_a_saved_summary_that_no_longer_passes_is_not_printed_and_a_live_run_asks_again(
    world: SyntheticRun, prompts: PromptRegistry, case: str
) -> None:
    await written(world, prompts)
    if case == "another model":
        change_saved(world, MODEL, "an-older-model")
    elif case == "another prompt":
        change_saved(world, f'"prompt_version":"{POSITION_SUMMARY_VERSION}"', '"prompt_version":"0.9.0"')
    elif case == "fails a check":
        change_saved(world, SPENDING, "Teams say 40 private lenders leave.")
    else:
        saved = [json.loads(line) for line in saved_file(world).read_text("utf-8").splitlines()]
        spending = next(one for one in saved if one["position_id"] == "spending-da")
        change_saved(world, f'"cites":["{spending["sentences"][0]["cites"][0]}"]', f'"cites":["{"0" * 64}"]')

    written_otherwise = case.startswith("another")
    expected = [] if written_otherwise else [COSTS]
    assert printed(await run(world, stage_over(world, prompts))) == expected
    script = [*([said(COSTS)] if written_otherwise else []), said(SPENDING)]
    router = ScriptedModelRouter(script, model_id=MODEL)
    assert printed(await run(world, stage_over(world, prompts, router), SummaryMode.LIVE)) == [
        SPENDING,
        COSTS,
    ]


async def test_an_answer_that_fails_twice_leaves_the_fixed_line_alone(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    bad = said("Teams say 40 private lenders leave.")
    router = ScriptedModelRouter([bad, bad, {"sentences": []}], model_id=MODEL)
    result = await run(world, stage_over(world, prompts, router), SummaryMode.LIVE)

    assert result.summaries is not None
    assert result.summaries.counts.outcomes == {"nothing": 1, "refused": 1}
    assert (result.summaries.counts.calls, printed(result)) == (3, [])


async def test_a_write_cut_short_leaves_the_file_as_it_was_and_no_second_copy(
    world: SyntheticRun, prompts: PromptRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    await written(world, prompts)
    path = saved_file(world)
    before = path.read_bytes()
    store = LocalPositionSummaryStore(world.data_dir)
    # A killed write cannot tidy up: what it left has the one name the next write replaces.
    leftover = path.with_name(f"{path.name}.incoming")
    leftover.write_text("half a line", "utf-8")
    entries = await store.read(SYNTHETIC_RUN_CASELIST)
    assert len(entries) == 2 and {one.written_on for one in entries} == {date(2026, 9, 17)}

    def cut_short(*_: object) -> None:
        raise OSError("the disk went away")

    with monkeypatch.context() as patched:
        patched.setattr("os.replace", cut_short)
        with pytest.raises(OSError, match="disk went away"):
            await store.replace(SYNTHETIC_RUN_CASELIST, entries[:1])
    assert path.read_bytes() == before
    assert [one.name for one in path.parent.iterdir()] == [path.name]
