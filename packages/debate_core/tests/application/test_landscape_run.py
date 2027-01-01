"""LandscapeRunService on `synthetic26`, the caselist :mod:`debate_core.testing.landscape_run` plants.

Every expected count here was worked out by hand from the table in that module's docstring (working
agreement 6): four sources by three teams in two weekly snapshots, nine cards, seven of them under a
heading an alias names. The "bucket" is a second filesystem store: the same port the S3 adapter
implements, and the CLI's tests run the same publish against moto.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final

import pytest

from debate_core.application import landscape_scan
from debate_core.application.aff_assignment import AffAssignmentsForReport
from debate_core.application.analytic_texts import AnalyticTextCounts, AnalyticTextsForReport, QuotedTextsRun
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.landscape_page_sizes import measure_landscape_pages
from debate_core.application.landscape_report import round_id
from debate_core.application.landscape_run import (
    BUNDLE_FILES,
    AffAssignmentsFromReading,
    AnalyticTextsFromReading,
    LandscapeRunRequest,
    LandscapeRunResult,
    LandscapeRunService,
    ModelBudgetExceeded,
    NothingToReport,
    NoTopicMapping,
    PositionClassifier,
    PublishAction,
    PublishRefusal,
    UnknownCaselist,
    UnknownSnapshot,
    report_key,
)
from debate_core.application.landscape_scan import ExemptedLines, ScanAcceptanceLog, ScanKind, hits_digest
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.landscape_staleness import STALE_BANNER_HEADING
from debate_core.application.ports.classification_store import ClassificationStore
from debate_core.application.position_classification import ClassificationRun, PositionClassificationService
from debate_core.application.sync_runs import SYNC_RUN_LOG_FILENAME, StageEntry, SyncRunLog, SyncRunRecord
from debate_core.arguments.landscape.aff_assignment import TransitionPlanInputs
from debate_core.arguments.landscape.analytic_texts import AnalyticTextInputs, CounterplanActors, text_digest
from debate_core.arguments.landscape.kritikal_aff import KritikalAffInputs
from debate_core.arguments.landscape.render import FIXED_LINES
from debate_core.domain.caselist import Side
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import OverrideRules, PositionClassification, PositionRole
from debate_core.domain.landscape_pages import PAGE_BUDGET, PAGE_FRAME_ALLOWANCE, LandscapePage, PageSize
from debate_core.domain.landscape_report import AffAssignment
from debate_core.domain.landscape_texts import AnalyticTextKind, AnalyticTextReading, TextForm, TextPlacement
from debate_core.domain.style_profile import StructuralUnit
from debate_core.integrations.landscape.classification_store import (
    LocalClassificationStore,
    review_queue_path,
)
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository
from debate_core.integrations.local import BLOB_DIRECTORY, FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.testing.landscape_run import (
    SYNTHETIC_RUN_CASELIST,
    SYNTHETIC_RUN_TODAY,
    SYNTHETIC_RUN_TOPIC,
    SyntheticRun,
    plant_synthetic_run,
)
from debate_core.testing.landscape_store import PlantedCard, PlantedCaselist

pytestmark = pytest.mark.anyio

CASELIST = SYNTHETIC_RUN_CASELIST
NEWEST = date(2026, 9, 15)
PLANTED_CODE = {("neg-two", 0): "As PX argued, new spending triggers a crowd-out"}
"""`PX` is Harrowgate Prep's code, planted in the tag of a spending card every report lists. Since
`v1-e32-t28` the report withholds that tag, so the scan never sees it."""
PLANTED_TOURNAMENT = {("neg-two", 0): "At Thistle Open, new spending triggers a crowd-out"}
"""`Thistle Open` is a tournament of the caselist, planted in the same tag. The report withholds no
tournament's word (`v1-e32-t28`), so the tag is quoted and the scan before sharing finds the name."""
SECOND_TOURNAMENT = {("neg-one", 2): "At Lantern Classic, the states can"}


def _service(
    world: SyntheticRun,
    *,
    bucket: FsEvidenceObjectStore | None = None,
    run_log: SyncRunLog | None = None,
    aff_assignments: AffAssignmentsFromReading | None = None,
    analytic_texts: AnalyticTextsFromReading | None = None,
    classifier: object = None,
    page_budget: int | None = None,
) -> LandscapeRunService:
    data_dir = world.data_dir
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=BLOB_DIRECTORY.parent)
    taxonomies = YamlTaxonomyRepository.load(world.config_dir)
    return LandscapeRunService(
        taxonomies=taxonomies,
        config_dir=world.config_dir,
        parsed_store=LocalParsedStore(data_dir),
        local=LocalEvidence(
            objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
        ),
        suppression=RecordedSuppressionList(local_suppression_list_file(data_dir)),
        classifications=LocalClassificationStore(data_dir),
        objects=objects,
        run_log=run_log,
        reports_dir=data_dir / "reports" / "landscape",
        acceptances=ScanAcceptanceLog(data_dir / "landscape" / "scan-acceptances"),
        today=lambda: SYNTHETIC_RUN_TODAY,
        bucket=(lambda: bucket) if bucket is not None else None,
        aff_assignments=aff_assignments,
        analytic_texts=analytic_texts,
        classifier=classifier,  # pyright: ignore[reportArgumentType]
        page_budget=page_budget,
    )


@pytest.fixture
def world(tmp_path: Path) -> SyntheticRun:
    return plant_synthetic_run(tmp_path)


@pytest.fixture
def bucket(tmp_path: Path) -> FsEvidenceObjectStore:
    return FsEvidenceObjectStore(tmp_path / "bucket")


async def _run(service: LandscapeRunService, **request: object) -> LandscapeRunResult:
    return await service.run(LandscapeRunRequest(caselist=CASELIST, **request))  # pyright: ignore[reportArgumentType]


# ------------------------------------------------------------------------------------------------
# The run: resolve, classify, build, write (ac1)
# ------------------------------------------------------------------------------------------------


async def test_a_run_writes_the_bundles_files_under_the_newest_snapshot_and_counts_the_cards(
    world: SyntheticRun,
) -> None:
    result = await _run(_service(world))

    directory = world.data_dir / "reports" / "landscape" / CASELIST / "2026-09-15"
    assert result.snapshot == NEWEST
    assert result.directory == directory
    assert result.files == tuple(directory / name for name in BUNDLE_FILES)
    assert sorted(path.name for path in directory.iterdir()) == [
        "impact_cards.csv",
        "positions.csv",
        "report.md",
        "school_rounds.csv",
        "schools.csv",
        "schools.md",
        "top_cards.csv",
        "trends.csv",
    ]
    assert (result.topic_id, result.taxonomy_version, result.overrides_digest) == (
        SYNTHETIC_RUN_TOPIC,
        "1.0.0",
        "none",
    )
    counts = result.classification.counts
    assert (counts.sources, counts.cards) == (4, 9)
    assert counts.cards_by_method == {"ALIAS": 7, "UNPLACED": 2}
    assert result.model_calls == 0
    assert result.written and result.publish is None
    stats = {one.position_id: (one.rounds, one.teams) for one in result.report.positions}
    assert stats == {
        "single-payer-aff": (1, 1),
        "costs-advantage": (2, 2),
        "spending-da": (2, 2),
        "states-cp": (1, 1),
    }
    assert [(card.position_id, card.rank, card.teams_reading) for card in result.report.top_cards] == [
        ("single-payer-aff", 1, 1),
        ("costs-advantage", 1, 2),
        ("spending-da", 1, 2),
        ("spending-da", 2, 1),
        ("states-cp", 1, 1),
    ]
    assert review_queue_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC).is_file()
    assert result.scan.hits == () and result.scan.pending == ()


async def test_a_named_snapshot_reads_the_store_as_it_stood_then(world: SyntheticRun) -> None:
    result = await _run(_service(world), snapshot=date(2026, 9, 8))

    assert result.directory.name == "2026-09-08"
    assert result.classification.counts.sources == 2
    assert {one.position_id: one.rounds for one in result.report.positions}["spending-da"] == 1


async def test_a_second_run_reads_every_card_from_the_cache(world: SyntheticRun) -> None:
    service = _service(world)
    await _run(service)
    second = await _run(service)

    assert second.classification.counts.misses == 0
    assert second.classification.counts.hits == second.classification.counts.lookups > 0


async def test_out_writes_the_bundle_where_it_is_told(world: SyntheticRun, tmp_path: Path) -> None:
    result = await _run(_service(world), out=tmp_path / "elsewhere")

    assert result.directory == tmp_path / "elsewhere"
    assert sorted(path.name for path in (tmp_path / "elsewhere").iterdir()) == sorted(BUNDLE_FILES)
    assert not (world.data_dir / "reports").exists()


# ------------------------------------------------------------------------------------------------
# Refusals (ac2)
# ------------------------------------------------------------------------------------------------


async def test_an_unknown_caselist_is_refused_with_the_known_ones(world: SyntheticRun) -> None:
    with pytest.raises(UnknownCaselist) as refused:
        await _service(world).run(LandscapeRunRequest(caselist="hsnope26"))

    assert refused.value.known == (CASELIST,)
    assert not (world.data_dir / "reports").exists()


async def test_an_unknown_snapshot_is_refused_with_the_known_ones(world: SyntheticRun) -> None:
    with pytest.raises(UnknownSnapshot) as refused:
        await _run(_service(world), snapshot=date(2026, 9, 9))

    assert refused.value.known == ("2026-09-08", "2026-09-15")


async def test_a_snapshot_no_topic_covers_is_refused_naming_topics_yaml(world: SyntheticRun) -> None:
    PlantedCaselist(world.data_dir, CASELIST).source(
        "early", [PlantedCard(("1NC", "Spending DA"))], disclosures=[("2026-08-25", "A/B/A-B-Neg.docx")]
    )

    with pytest.raises(NoTopicMapping) as refused:
        await _run(_service(world), snapshot=date(2026, 8, 25))

    assert refused.value.file_to_edit == str(world.config_dir / "topics.yaml")
    assert "on no topic" in str(refused.value)


async def test_a_topic_with_no_taxonomy_is_refused_naming_topics_yaml(world: SyntheticRun) -> None:
    PlantedCaselist(world.data_dir, "synthld26").source(
        "ld", [PlantedCard(("AC", "Value"))], disclosures=[("2026-09-15", "A/B/A-B-Aff.docx")]
    )

    with pytest.raises(NoTopicMapping) as refused:
        await _service(world).run(LandscapeRunRequest(caselist="synthld26"))

    assert refused.value.file_to_edit == str(world.config_dir / "topics.yaml")
    assert "ld-synthetic-topic, which has no taxonomy" in str(refused.value)


async def test_a_snapshot_with_no_parsed_source_on_the_topic_is_no_report(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path)
    for path in (world.data_dir / "parsed").rglob("*.jsonl"):
        path.unlink()

    with pytest.raises(NothingToReport):
        await _run(_service(world))
    assert not (world.data_dir / "reports").exists()


class _SendsToTheModel:
    """`v1-e32-t02`'s classifier, reporting that it sent `items` to a model, as `v1-e32-t07`'s would."""

    def __init__(self, inner: PositionClassifier, items: int) -> None:
        self._inner = inner
        self._items = items

    async def classify(self, reading: SeedReading) -> ClassificationRun:
        run = await self._inner.classify(reading)
        counts = dataclasses.replace(run.counts, model_items=self._items, model_calls=1)
        return dataclasses.replace(run, counts=counts)


async def test_a_stage_over_the_model_budget_is_refused_after_the_queue_and_before_the_report(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    taxonomies = YamlTaxonomyRepository.load(world.config_dir)

    def classifier(store: ClassificationStore) -> PositionClassifier:
        return _SendsToTheModel(PositionClassificationService(taxonomies=taxonomies, store=store), items=1)

    with pytest.raises(ModelBudgetExceeded) as refused:
        await _run(_service(world, bucket=bucket, classifier=classifier), publish=True)

    assert (refused.value.sent, refused.value.allowed) == (1, 0)
    assert review_queue_path(world.data_dir, CASELIST, SYNTHETIC_RUN_TOPIC).is_file()
    assert not (world.data_dir / "reports").exists()
    assert await bucket.list_objects("") == ()


# ------------------------------------------------------------------------------------------------
# Staleness and the aff seam
# ------------------------------------------------------------------------------------------------


async def test_a_run_the_download_cap_held_back_makes_the_report_stale(world: SyntheticRun) -> None:
    log = SyncRunLog(world.data_dir / SYNC_RUN_LOG_FILENAME)
    started = datetime(2026, 9, 16, 6, tzinfo=UTC)
    log.append(
        SyncRunRecord(
            run_id="20260916T060000Z",
            environment="dev",
            mode="run",
            started_at=started,
            finished_at=started,
            outcome="completed",  # pyright: ignore[reportArgumentType]
            caselists=(CASELIST,),
            archives_deferred=2,
            deferred_by_caselist={CASELIST: 2},
        )
    )

    result = await _run(_service(world, run_log=log))

    assert result.staleness.cap_bound and result.staleness.age_days == 2
    assert result.report.header.stale
    assert (result.directory / "report.md").read_text(encoding="utf-8").startswith(STALE_BANNER_HEADING)


def _weekly_run(started: datetime, *, download: str) -> SyncRunRecord:
    """A weekly run of the synthetic caselist that listed its archives, its download stage `download`."""
    return SyncRunRecord(
        run_id=started.strftime("%Y%m%dT%H%M%SZ"),
        environment="dev",
        mode="run",
        started_at=started,
        finished_at=started,
        outcome="failed" if download == "failed" else "nothing_new",  # pyright: ignore[reportArgumentType]
        caselists=(CASELIST,),
        deferred_by_caselist={CASELIST: 0},
        stages=(
            StageEntry(stage="select", outcome="completed"),
            StageEntry(
                stage="download", outcome=download, reason="0 fetched, then: OpenCaselist did not answer"
            ),
            StageEntry(stage="import", outcome="skipped"),
            StageEntry(stage="publish", outcome="skipped"),
        ),
    )


async def test_a_failed_latest_run_makes_the_report_stale_and_a_later_success_clears_it(
    world: SyntheticRun,
) -> None:
    """`v1-e34-t32` ac2: two days old would be current, but the latest run that listed it failed."""
    log = SyncRunLog(world.data_dir / SYNC_RUN_LOG_FILENAME)
    log.append(_weekly_run(datetime(2026, 9, 16, 6, tzinfo=UTC), download="failed"))

    failed = await _run(_service(world, run_log=log))

    assert failed.staleness.age_days == 2 and not failed.staleness.cap_bound
    assert failed.report.header.stale
    report = (failed.directory / "report.md").read_text(encoding="utf-8")
    assert report.startswith(STALE_BANNER_HEADING)
    assert "The latest sync run of this caselist, 20260916T060000Z, failed at its download stage." in report
    assert "# stale=true\n" in (failed.directory / "positions.csv").read_text(encoding="utf-8")

    log.append(_weekly_run(datetime(2026, 9, 17, 6, tzinfo=UTC), download="completed"))

    cleared = await _run(_service(world, run_log=log))

    assert not cleared.report.header.stale
    assert not (cleared.directory / "report.md").read_text(encoding="utf-8").startswith(STALE_BANNER_HEADING)
    assert "# stale=false\n" in (cleared.directory / "positions.csv").read_text(encoding="utf-8")


async def test_without_the_run_log_the_same_store_reads_as_current(world: SyntheticRun) -> None:
    result = await _run(_service(world, run_log=None))

    assert not result.report.header.stale


class _PlanTextFor:
    """Assigns `aff-two`'s round the single payer aff, as `v1-e32-t09` would from its plan text."""

    def __init__(self, kritikal: KritikalAffInputs | None = None, *, transition: bool = False) -> None:
        self.asked: list[tuple[date, int, str, bool]] = []
        self.kritikal = kritikal
        self.transition = transition
        """Hand on transition-plan inputs naming every assigned round as the control (`v1-e32-t24`)."""

    async def assignments(
        self,
        *,
        reading: SeedReading,
        through: date,
        classifications: Sequence[PositionClassification],
        taxonomy: Taxonomy,
        writes: bool,
    ) -> AffAssignmentsForReport:
        self.asked.append((through, len(classifications), taxonomy.taxonomy_version, writes))
        assignments = tuple(
            AffAssignment(round_id=round_id(one), position_id="single-payer-aff", method="PLAN_TEXT")
            for one in reading.disclosures
            if one.side is Side.AFF and one.tournament == "Thistle Open"
        )
        return AffAssignmentsForReport(
            assignments=assignments,
            kritikal=self.kritikal,
            transition=TransitionPlanInputs(
                refused_kritikal_carry=frozenset(),
                control_rounds=frozenset(one.round_id for one in assignments),
            )
            if self.transition
            else None,
        )


async def test_the_aff_seam_passes_the_k_aff_inputs_to_the_report(world: SyntheticRun) -> None:
    # The seam only carries them: the K aff here is the world's one aff, and no round is assigned to it.
    kritikal = KritikalAffInputs(
        position_id="single-payer-aff",
        marker_sources=frozenset(),
        heading_families={},
        families={},
        refused_by_advantage=frozenset(),
    )
    with_inputs = await _run(_service(world, aff_assignments=_PlanTextFor(kritikal)), dry_run=True)
    without = await _run(_service(world, aff_assignments=_PlanTextFor()), dry_run=True)

    assert with_inputs.report.kritikal_affs is not None
    assert (with_inputs.report.kritikal_affs.rounds, with_inputs.report.kritikal_affs.control_files) == (0, 0)
    assert without.report.kritikal_affs is None


async def test_the_aff_seam_passes_the_transition_plan_inputs_to_the_report(world: SyntheticRun) -> None:
    # `v1-e32-t24`: the seam only carries them. The world's plan-text rounds stand in for the control.
    plain = await _run(_service(world, aff_assignments=_PlanTextFor()), dry_run=True)
    with_inputs = await _run(_service(world, aff_assignments=_PlanTextFor(transition=True)), dry_run=True)

    assert plain.report.transition_plans is None
    found = with_inputs.report.transition_plans
    assert found is not None
    planned = {one.method: one.rounds for one in with_inputs.report.aff_identification}["PLAN_TEXT"]
    assert (found.refused_kritikal_carry, found.control_by_method) == (0, {"PLAN_TEXT": planned})
    assert planned > 0


async def test_the_aff_seam_passes_t09s_assignments_to_the_report(world: SyntheticRun) -> None:
    source = _PlanTextFor()
    result = await _run(_service(world, aff_assignments=source))

    assert source.asked == [(NEWEST, 21, "1.0.0", True)]
    assert result.aff_assignments == 1
    assert {(one.method, one.rounds) for one in result.report.aff_identification} == {
        ("PLAN_TEXT", 1),
        ("PLACED_CARD", 1),
    }
    assert {one.position_id: one.rounds for one in result.report.positions}["single-payer-aff"] == 2


async def test_a_dry_run_asks_the_aff_source_to_write_its_plan_text_cache(world: SyntheticRun) -> None:
    # `v1-e32-t30`: the plan-text cache is one of the two a dry run writes, so the publish parses nothing.
    source = _PlanTextFor()
    result = await _run(_service(world, aff_assignments=source), dry_run=True)

    assert [asked[3] for asked in source.asked] == [True]
    assert result.aff_assignments == 1


async def test_without_an_aff_source_the_report_shows_the_unidentified_share(world: SyntheticRun) -> None:
    result = await _run(_service(world))

    assert result.aff_assignments == 0
    assert (result.report.unclassified.aff_rounds, result.report.unclassified.aff_rounds_unidentified) == (
        2,
        1,
    )


# ------------------------------------------------------------------------------------------------
# Publishing (ac3) and the dry run
# ------------------------------------------------------------------------------------------------

KEYS = tuple(f"reports/landscape/{CASELIST}/2026-09-15/{name}" for name in BUNDLE_FILES)


async def test_publish_puts_the_bundle_under_the_reports_prefix(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    result = await _run(_service(world, bucket=bucket), publish=True)

    assert result.publish is not None and result.publish.refused is None
    assert result.publish.uploaded == KEYS
    assert tuple(info.key for info in await bucket.list_objects("")) == tuple(sorted(KEYS))
    for name, key in zip(BUNDLE_FILES, KEYS, strict=True):
        stored = bucket.path_for(key).read_bytes()
        assert stored == (result.directory / name).read_bytes()


async def test_a_second_identical_publish_uploads_nothing(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    service = _service(world, bucket=bucket)
    await _run(service, publish=True)
    second = await _run(service, publish=True)

    assert second.publish is not None
    assert second.publish.uploaded == ()
    assert second.publish.unchanged == KEYS


async def test_a_changed_file_is_the_only_one_uploaded_again(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    service = _service(world, bucket=bucket)
    await _run(service, publish=True)
    stale = world.data_dir / "stand-in.md"
    stale.write_text("an older report\n", encoding="utf-8")
    await bucket.put_file(KEYS[2], stale)

    second = await _run(service, publish=True)

    assert second.publish is not None and second.publish.uploaded == (KEYS[2],)


async def test_a_dry_run_lists_the_planned_uploads_and_writes_nothing(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    # No text seam is wired here, so nothing at all; with them, nothing but their caches
    # (test_landscape_dry_run_text_caches.py, `v1-e32-t30`).
    result = await _run(_service(world, bucket=bucket), publish=True, dry_run=True)

    assert result.publish is not None
    assert [(one.key, one.action) for one in result.publish.planned] == [
        (key, PublishAction.UPLOAD) for key in KEYS
    ]
    assert result.publish.uploaded == () and not result.written
    assert await bucket.list_objects("") == ()
    assert not (world.data_dir / "reports").exists()
    assert not (world.data_dir / "landscape").exists()
    assert result.classification.review_queue_location == "(not written: dry run)"
    assert result.classification.counts.misses > 0
    assert result.classification.counts.cache_written is False


async def test_a_dry_run_after_a_publish_plans_nothing_to_upload(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    service = _service(world, bucket=bucket)
    await _run(service, publish=True)
    result = await _run(service, publish=True, dry_run=True)

    assert result.publish is not None
    assert {one.action for one in result.publish.planned} == {PublishAction.UNCHANGED}


async def test_a_dry_run_without_publish_names_the_keys_and_asks_no_bucket(world: SyntheticRun) -> None:
    result = await _run(_service(world), dry_run=True)

    assert result.publish is not None
    assert [(one.key, one.action) for one in result.publish.planned] == [(key, None) for key in KEYS]


async def test_a_dry_run_holds_in_memory_the_files_a_run_writes(world: SyntheticRun) -> None:
    # What the dry run's scan counts by section is read from these (v1-e32-t16); a run writes them.
    dry = await _run(_service(world), dry_run=True)
    assert not dry.written and not (world.data_dir / "reports").exists()
    written = await _run(_service(world))
    assert sorted(dry.bundle_files) == sorted(BUNDLE_FILES)
    assert {
        name: path.read_text(encoding="utf-8") for name, path in zip(BUNDLE_FILES, written.files, strict=True)
    } == dict(dry.bundle_files)


# ------------------------------------------------------------------------------------------------
# The scan before sharing (the PM's rulings of 2026-10-24)
# ------------------------------------------------------------------------------------------------


async def test_a_planted_team_code_is_withheld_before_the_scan(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_CODE)
    result = await _run(_service(world))

    assert result.scan.hits == ()
    assert "PX" not in (result.directory / "top_cards.csv").read_text(encoding="utf-8")


async def test_the_scan_lists_a_planted_tournament_with_its_line(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    result = await _run(_service(world))

    assert [(hit.file, hit.kind, hit.term) for hit in result.scan.hits] == [
        ("top_cards.csv", ScanKind.TOURNAMENT, "Thistle Open")
    ]
    assert "At Thistle Open" in result.scan.hits[0].line
    assert result.scan.pending == result.scan.hits
    assert result.scan.digest == hits_digest(result.scan.hits)


async def test_publish_with_a_hit_nobody_accepted_is_refused_and_writes_locally(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    bucket = FsEvidenceObjectStore(tmp_path / "bucket")
    result = await _run(_service(world, bucket=bucket), publish=True)

    assert result.publish is not None
    assert result.publish.refused is PublishRefusal.SCAN_HITS_NOT_ACCEPTED
    assert result.publish.uploaded == ()
    assert await bucket.list_objects("") == ()
    assert (result.directory / "top_cards.csv").is_file()
    assert not (world.data_dir / "landscape" / "scan-acceptances").exists()


@pytest.mark.parametrize(("kind", "files"), [("da", ["report.md", "schools.md"]), ("cp", ["schools.md"])])
async def test_a_school_named_in_a_positions_description_stops_the_publish(
    tmp_path: Path, kind: str, files: list[str]
) -> None:
    """`v1-e32-t69`: the CP has only a table row in report.md, so its line is in the school view alone,
    where the names around it are no hits."""
    world = plant_synthetic_run(tmp_path)
    taxonomy = world.config_dir / "taxonomies" / f"{SYNTHETIC_RUN_TOPIC}.yaml"
    planted = f"kind: {kind}, description: The case Quillmere Academy reads,"
    taxonomy.write_text(
        taxonomy.read_text(encoding="utf-8").replace(f"kind: {kind},", planted), encoding="utf-8"
    )
    bucket = FsEvidenceObjectStore(tmp_path / "bucket")
    result = await _run(_service(world, bucket=bucket), publish=True)

    assert [(hit.file, hit.kind, hit.term, hit.line) for hit in result.scan.hits] == [
        (file, ScanKind.SCHOOL, "Quillmere Academy", "What it argues: The case Quillmere Academy reads")
        for file in files
    ]
    assert result.publish is not None
    assert result.publish.refused is PublishRefusal.SCAN_HITS_NOT_ACCEPTED
    assert await bucket.list_objects("") == ()


async def test_publish_with_the_digest_of_the_hits_goes_ahead_and_records_them(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    bucket = FsEvidenceObjectStore(tmp_path / "bucket")
    service = _service(world, bucket=bucket)
    digest = (await _run(service)).scan.digest

    result = await _run(service, publish=True, accept_scan_hits=digest)

    assert result.publish is not None and result.publish.refused is None
    assert result.publish.uploaded == KEYS
    assert result.scan.accepted_now
    log = ScanAcceptanceLog(world.data_dir / "landscape" / "scan-acceptances")
    assert log.accepted(CASELIST) == {hit.key for hit in result.scan.hits}


async def test_a_digest_of_other_hits_is_stale_and_refused(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    bucket = FsEvidenceObjectStore(tmp_path / "bucket")
    service = _service(world, bucket=bucket)
    read_earlier = (await _run(service)).scan.digest
    plant_synthetic_run(tmp_path, planted_tags={**PLANTED_TOURNAMENT, **SECOND_TOURNAMENT})

    result = await _run(service, publish=True, accept_scan_hits=read_earlier)

    assert result.publish is not None
    assert result.publish.refused is PublishRefusal.SCAN_DIGEST_STALE
    assert result.publish.uploaded == () and await bucket.list_objects("") == ()
    assert result.scan.digest != read_earlier
    assert not result.scan.accepted_now


async def test_a_later_run_stops_only_on_hits_not_yet_accepted(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    bucket = FsEvidenceObjectStore(tmp_path / "bucket")
    service = _service(world, bucket=bucket)
    first = await _run(service)
    await _run(service, publish=True, accept_scan_hits=first.scan.digest)

    again = await _run(service, publish=True)
    assert again.publish is not None and again.publish.refused is None
    assert again.scan.pending == () and len(again.scan.hits) == 1

    plant_synthetic_run(tmp_path, planted_tags={**PLANTED_TOURNAMENT, **SECOND_TOURNAMENT})
    later = await _run(service, publish=True)
    assert later.publish is not None and later.publish.refused is PublishRefusal.SCAN_HITS_NOT_ACCEPTED
    assert [hit.term for hit in later.scan.pending] == ["Lantern Classic"]
    assert len(later.scan.hits) == 2


def _as_a_fixed_line(monkeypatch: pytest.MonkeyPatch, file: str, line: str) -> None:
    """The world's tournaments share no word with the template, so a planted tag's line stands in for one of
    the report's own fixed lines (`v1-e32-t60`): what the run does with the scan's count is the test."""
    fixed = {**FIXED_LINES, file: FIXED_LINES.get(file, frozenset[str]()) | {line}}
    monkeypatch.setattr(landscape_scan, "FIXED_LINES", fixed)


async def test_the_run_returns_the_fixed_lines_the_scan_passed_over_by_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    service = _service(world)
    line = (await _run(service, dry_run=True)).scan.hits[0].line
    _as_a_fixed_line(monkeypatch, "top_cards.csv", line)

    result = await _run(service, dry_run=True)

    assert result.scan.hits == () and result.scan.pending == ()
    assert result.scan.exempted == (ExemptedLines("top_cards.csv", "Thistle Open", 1),)


async def test_an_acceptance_keeps_the_count_of_what_the_scan_passed_over(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags={**PLANTED_TOURNAMENT, **SECOND_TOURNAMENT})
    service = _service(world, bucket=FsEvidenceObjectStore(tmp_path / "bucket"))
    first = await _run(service, dry_run=True)
    thistle = next(hit for hit in first.scan.hits if hit.term == "Thistle Open")
    _as_a_fixed_line(monkeypatch, thistle.file, thistle.line)
    digest = (await _run(service, dry_run=True)).scan.digest

    result = await _run(service, publish=True, accept_scan_hits=digest)

    assert result.scan.accepted_now
    assert [hit.term for hit in result.scan.hits] == ["Lantern Classic"]
    assert result.scan.exempted == (ExemptedLines(thistle.file, "Thistle Open", 1),)


async def test_a_dry_run_records_no_acceptance(tmp_path: Path) -> None:
    world = plant_synthetic_run(tmp_path, planted_tags=PLANTED_TOURNAMENT)
    bucket = FsEvidenceObjectStore(tmp_path / "bucket")
    service = _service(world, bucket=bucket)
    digest = (await _run(service, dry_run=True)).scan.digest

    result = await _run(service, publish=True, dry_run=True, accept_scan_hits=digest)

    assert result.publish is not None and result.publish.refused is None
    assert not result.scan.accepted_now
    assert not (world.data_dir / "landscape" / "scan-acceptances").exists()


# ------------------------------------------------------------------------------------------------
# Trends and the school view in the run (`v1-e32-t04`)
# ------------------------------------------------------------------------------------------------

TOPICS_WITH_A_CHANGE = f"""\
schema_version: 1
topics:
  - id: policy-earlier-topic
    event: POLICY
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-01, to: 2026-09-08}}
  - id: {SYNTHETIC_RUN_TOPIC}
    event: POLICY
    taxonomy_version: 1.0.0
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-09, to: 2026-12-31}}
"""
"""`synthetic26`'s first snapshot on a topic of its own, before the one with the taxonomy."""


async def test_a_run_gives_the_trends_every_snapshots_topic_and_the_topics_range(world: SyntheticRun) -> None:
    result = await _run(_service(world))

    assert (result.trends.windows, result.trends.previous_snapshot, result.trends.topic_change) == (
        (date(2026, 9, 8), NEWEST),
        date(2026, 9, 8),
        None,
    )
    assert (result.trends.topic_from, result.trends.topic_to) == (date(2026, 9, 1), date(2026, 12, 31))
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert "of a topic that runs 2026-09-01 to 2026-12-31: less than a full topic cycle" in report
    assert "# full_topic_cycle=false\n" in (result.directory / "trends.csv").read_text(encoding="utf-8")


async def test_a_run_reads_a_topic_change_from_topics_yaml_and_draws_no_trend_across_it(
    world: SyntheticRun,
) -> None:
    (world.config_dir / "topics.yaml").write_text(TOPICS_WITH_A_CHANGE, encoding="utf-8")

    result = await _run(_service(world))

    change = result.trends.topic_change
    assert change is not None
    assert (change.previous_snapshot, change.previous_topic_id) == (date(2026, 9, 8), "policy-earlier-topic")
    assert (result.trends.previous_snapshot, result.trends.windows) == (None, (NEWEST,))
    assert {row.trend.value for row in result.trends.rows} == {"NEW"}
    assert all(row.delta_points is None for row in result.trends.rows)
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert "The topic changed: the previous snapshot, 2026-09-08, is on policy-earlier-topic." in report


async def test_the_school_view_is_written_locally_and_its_names_are_not_scan_hits(
    world: SyntheticRun,
) -> None:
    result = await _run(_service(world))

    schools = (result.directory / "schools.md").read_text(encoding="utf-8")
    assert "### Quillmere Academy" in schools
    assert "| QW | aff | `single-payer-aff` | 1 |\n" in schools
    # `v1-e32-t57`: the team's page is a heading in schools.md, and the scan takes it as the school view.
    assert "- QW: [round by round](#qw), no openCaselist page\n" in schools
    assert "\n#### QW\n" in schools
    assert (result.schools.schools, result.schools.teams) == (3, 3)
    assert result.scan.hits == ()
    for name in ("report.md", "positions.csv", "trends.csv"):
        text = (result.directory / name).read_text(encoding="utf-8")
        assert "Quillmere" not in text and "QW" not in text


# ------------------------------------------------------------------------------------------------
# The pilot's pages against the page budget (v1-e32-t57)
# ------------------------------------------------------------------------------------------------

EVERY_PAGE: Final = [
    (LandscapePage.SCHOOL_VIEW, "", None),
    (LandscapePage.SCHOOL, "Brindle Valley", None),
    (LandscapePage.TEAM, "ZT", "Brindle Valley"),
    (LandscapePage.SCHOOL, "Harrowgate Prep", None),
    (LandscapePage.TEAM, "PX", "Harrowgate Prep"),
    (LandscapePage.SCHOOL, "Quillmere Academy", None),
    (LandscapePage.TEAM, "QW", "Quillmere Academy"),
    (LandscapePage.POSITION, "spending-da", None),
    (LandscapePage.POSITION, "states-cp", None),
    (LandscapePage.POSITION, "single-payer-aff", None),
    (LandscapePage.POSITION, "costs-advantage", None),
    (LandscapePage.REPORT_PART, "Affirmative", None),
    (LandscapePage.REPORT_ARGUMENT, "single-payer-aff", None),
    (LandscapePage.REPORT_ARGUMENT, "costs-advantage", None),
    (LandscapePage.REPORT_PART, "Negative", None),
    (LandscapePage.REPORT_ARGUMENT, "spending-da", None),
    (LandscapePage.REPORT_ARGUMENT, "states-cp", None),
    (LandscapePage.REPORT_PART, "Neither side", None),
]
"""synthetic26's pages, by hand from its table: the school view's three schools of one team each and the four
positions they read, the negative's by kind and then the affirmative's; then the report's three parts, each
followed by the arguments it lists (`v1-e39-t43`)."""


def _named(pages: tuple[PageSize, ...]) -> list[tuple[LandscapePage, str, str | None]]:
    return [(page.kind, page.page, page.school) for page in pages]


async def test_a_run_measures_every_page_the_pilot_cuts_and_none_is_over_the_budget(
    world: SyntheticRun,
) -> None:
    result = await _run(_service(world), dry_run=True)

    assert _named(result.pages.pages) == EVERY_PAGE
    assert (result.pages.budget, result.pages.over_budget) == (PAGE_BUDGET, ())
    assert result.pages.largest is not None and result.pages.largest_position is not None


async def test_a_dry_run_names_every_page_over_the_budget(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    """A budget one byte over the frame puts every page over it, so every page is named."""
    result = await _run(
        _service(world, bucket=bucket, page_budget=PAGE_FRAME_ALLOWANCE + 1), publish=True, dry_run=True
    )

    assert _named(result.pages.over_budget) == EVERY_PAGE
    assert result.publish is not None and result.publish.uploaded == ()


async def test_a_publish_names_every_page_over_the_budget_and_goes_on(
    world: SyntheticRun, bucket: FsEvidenceObjectStore
) -> None:
    """The PM's ruling of 2026-11-07, Q2: named, and published; the dry run before it is where to stop."""
    result = await _run(_service(world, bucket=bucket, page_budget=PAGE_FRAME_ALLOWANCE + 1), publish=True)

    assert _named(result.pages.over_budget) == EVERY_PAGE
    assert result.publish is not None and result.publish.refused is None
    assert len(result.publish.uploaded) == len(BUNDLE_FILES)
    published = bucket.path_for(report_key(CASELIST, NEWEST, "schools.md")).read_text(encoding="utf-8")
    report = bucket.path_for(report_key(CASELIST, NEWEST, "report.md")).read_text(encoding="utf-8")
    assert result.pages == measure_landscape_pages(
        report, published, CASELIST, budget=PAGE_FRAME_ALLOWANCE + 1
    )


# ------------------------------------------------------------------------------------------------
# The analytic-text seam (v1-e32-t11)
# ------------------------------------------------------------------------------------------------

STATES_TEXT = "The fifty states should establish a sample program."
CODED_TEXT = "The fifty states should copy what PX argued."
"""`PX` is Harrowgate Prep's code: a quoted text holding it must be a scan hit in report.md."""


class _TextsFor:
    """Places a CP text under `states-cp` in `neg-one`'s file, as `v1-e32-t11`'s reader would."""

    def __init__(self, text: str = STATES_TEXT) -> None:
        self.text = text
        self.asked: list[tuple[str, int, bool, bool]] = []

    async def report_inputs(
        self,
        *,
        reading: SeedReading,
        taxonomy: Taxonomy,
        overrides: OverrideRules,
        actors: CounterplanActors | None,
        writes: bool,
    ) -> AnalyticTextsForReport:
        self.asked.append((taxonomy.taxonomy_version, len(overrides.overrides), actors is None, writes))
        (neg_one,) = {
            one.source_sha256
            for one in reading.disclosures
            if one.side is Side.NEG and one.tournament == "Lantern Classic"
        }
        reading_of = AnalyticTextReading(
            kind=AnalyticTextKind.CP_TEXT,
            form=TextForm.BY_PLACE,
            label_element_index=4,
            element_index=4,
            unit=StructuralUnit.ANALYTIC,
            kept=False,
            digest=text_digest(self.text),
            placement=TextPlacement.PLACED,
            position_id="states-cp",
            role=PositionRole.READS,
        )
        counts = AnalyticTextCounts(
            sources=1,
            hits=0,
            parsed=1,
            refused=0,
            unread=0,
            readings={"CP_TEXT": 1},
            placed={"CP_TEXT": 1},
            refused_by_guard=0,
            cache_written=writes,
        )
        return AnalyticTextsForReport(
            inputs=AnalyticTextInputs(
                readings={neg_one: (reading_of,)},
                texts={(neg_one, 4): self.text},
                caselist_names=reading.caselist_names,
            ),
            read=counts,
            quoted=QuotedTextsRun(
                texts={(neg_one, 4): self.text}, sources=1, wanted=1, mismatched=0, unread=0
            ),
        )


async def test_the_texts_seam_puts_the_quoted_texts_in_report_md_and_nowhere_else(
    world: SyntheticRun,
) -> None:
    source = _TextsFor()
    result = await _run(_service(world, analytic_texts=source))

    assert source.asked == [("1.0.0", 0, True, True)]
    assert result.analytic_texts is not None and result.analytic_texts.read.parsed == 1
    texts = result.report.texts
    assert texts is not None
    assert [(one.position_id, [(row.teams, row.text) for row in one.texts]) for one in texts.positions] == [
        ("states-cp", [(1, STATES_TEXT)])
    ]
    for name in BUNDLE_FILES:
        written = (result.directory / name).read_text(encoding="utf-8")
        assert (STATES_TEXT in written) is (name == "report.md"), name


async def test_a_dry_run_asks_the_texts_source_to_write_its_analytic_text_cache(world: SyntheticRun) -> None:
    # `v1-e32-t30`: the analytic-text cache is the other cache a dry run writes.
    source = _TextsFor()
    result = await _run(_service(world, analytic_texts=source), dry_run=True)

    assert [asked[3] for asked in source.asked] == [True]
    assert result.report.texts is not None


async def test_without_a_texts_source_the_report_has_no_text_sections(world: SyntheticRun) -> None:
    result = await _run(_service(world))

    assert result.report.texts is None
    assert "## Counterplan texts" not in (result.directory / "report.md").read_text(encoding="utf-8")


async def test_a_team_code_in_a_quoted_text_is_a_scan_hit_in_report_md(world: SyntheticRun) -> None:
    result = await _run(_service(world, analytic_texts=_TextsFor(CODED_TEXT)), dry_run=True)

    assert [(hit.file, hit.kind, hit.term) for hit in result.scan.hits if CODED_TEXT in hit.line] == [
        ("report.md", ScanKind.TEAM_CODE, "PX")
    ]


# ------------------------------------------------------------------------------------------------
# Late disclosures on the earlier topic, and the report's line (`v1-e32-t51`)
# ------------------------------------------------------------------------------------------------


def _topics_with_an_earlier_topic(*, key: bool, check_words: bool = True) -> str:
    """synthetic26's topic change of TOPICS_WITH_A_CHANGE, with the late-disclosure key and check words."""
    earlier = "\n    label: Earlier policy\n    check_words: [states]" if check_words else ""
    later = "\n    check_words: [single payer]" if check_words else ""
    keyed = ", late_disclosures_on_earlier_topic: true" if key else ""
    return f"""\
schema_version: 1
topics:
  - id: policy-earlier-topic
    event: POLICY{earlier}
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-01, to: 2026-09-08}}
  - id: {SYNTHETIC_RUN_TOPIC}
    event: POLICY
    taxonomy_version: 1.0.0{later}
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-09, to: 2026-12-31{keyed}}}
"""


def _disclose_late(world: SyntheticRun) -> None:
    """Brindle Valley's 09-08 file disclosed again in 09-15, from a later round of its 09-08 tournament."""
    manifests = world.data_dir / "objects" / "manifests" / CASELIST
    first = next(
        json.loads(line)
        for line in (manifests / "2026-09-08.jsonl").read_text(encoding="utf-8").splitlines()
        if "Brindle Valley" in line
    )
    late = {**first, "path": "Brindle Valley/ZT/Brindle Valley-ZT-Neg-Lantern Classic-Round 4.docx"}
    with (manifests / "2026-09-15.jsonl").open("a", encoding="utf-8") as rows:
        rows.write(json.dumps(late, sort_keys=True) + "\n")


async def test_with_the_key_on_a_late_disclosure_is_left_out_and_the_line_says_where_it_went(
    world: SyntheticRun,
) -> None:
    _disclose_late(world)
    (world.config_dir / "topics.yaml").write_text(_topics_with_an_earlier_topic(key=True), encoding="utf-8")

    result = await _run(_service(world))

    late = result.report.header.late_disclosures
    assert late is not None
    assert (late.disclosures, late.late, late.late_sources, late.moved) == (3, 1, 1, True)
    assert (late.this_topic_only, late.earlier_topic_only) == (0, 1)
    assert result.classification.counts.sources == 2
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert (
        "**Earlier topic:** 1 of 3 disclosures this week (33.3%) name a tournament first disclosed "
        "before this topic began on 2026-09-09, and are counted on Earlier policy, not here. Of their 1 "
        "file, 0 hold only this topic's words in tags and headings, and 1 only the earlier topic's.\n"
    ) in report
    assert "Lantern" not in report.split("## About this report")[0]


async def test_with_the_key_off_the_late_disclosure_is_counted_here_and_the_line_says_so(
    world: SyntheticRun,
) -> None:
    _disclose_late(world)
    (world.config_dir / "topics.yaml").write_text(_topics_with_an_earlier_topic(key=False), encoding="utf-8")

    result = await _run(_service(world))

    late = result.report.header.late_disclosures
    assert late is not None and (late.late, late.moved) == (1, False)
    assert result.classification.counts.sources == 3
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert (
        "**Late disclosures:** 1 of 3 disclosures this week (33.3%) name a tournament first disclosed before "
        "this topic began on 2026-09-09, and are counted here. Of their 1 file, 1 hold only the earlier "
        "topic's words in tags and headings, and 0 only this topic's.\n"
    ) in report


async def test_the_line_is_shown_at_zero_and_without_check_words_has_no_check(world: SyntheticRun) -> None:
    (world.config_dir / "topics.yaml").write_text(
        _topics_with_an_earlier_topic(key=True, check_words=False), encoding="utf-8"
    )

    result = await _run(_service(world))

    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert (
        "**Earlier topic:** 0 of 2 disclosures this week (0.0%) name a tournament first disclosed before "
        "this topic began on 2026-09-09, and are counted on policy-earlier-topic, not here.\n"
    ) in report


async def test_a_topic_with_no_earlier_topic_has_no_late_disclosure_line(world: SyntheticRun) -> None:
    result = await _run(_service(world))

    assert result.report.header.late_disclosures is None
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert "**Earlier topic:**" not in report and "**Late disclosures:**" not in report


# ------------------------------------------------------------------------------------------------
# Files on the earlier topic from an early tournament, set apart (`v1-e32-t67`)
# ------------------------------------------------------------------------------------------------


def _topics_with_an_early_tournament(*, key: bool) -> str:
    """Lantern Classic, 09-08's only tournament, on synthetic26's topic a week before its range begins."""
    keyed = "\n        earlier_topic_files_set_apart: true" if key else ""
    return f"""\
schema_version: 1
topics:
  - id: policy-earlier-topic
    event: POLICY
    label: Earlier policy
    check_words: [states]
    caselists:
      - {{caselist: {CASELIST}, from: 2026-09-01, to: 2026-09-07}}
  - id: {SYNTHETIC_RUN_TOPIC}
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
        to: 2026-09-08{keyed}
"""


@pytest.mark.parametrize("snapshot", [date(2026, 9, 8), NEWEST])
async def test_an_early_tournaments_other_topic_file_is_in_no_position_team_count_or_trend(
    world: SyntheticRun, snapshot: date
) -> None:
    # By hand: aff-one (Single Payer) and neg-one (States CP) are the tournament's files, so neg-one, the
    # only Brindle Valley file and the only one reading the States CP, is the other topic's.
    (world.config_dir / "topics.yaml").write_text(
        _topics_with_an_early_tournament(key=True), encoding="utf-8"
    )

    result = await _run(_service(world), snapshot=snapshot)

    newest = snapshot == NEWEST
    assert result.classification.counts.sources == (3 if newest else 1)
    assert result.report.header.teams == (2 if newest else 1)
    assert "states-cp" not in {one.position_id for one in result.report.positions}
    assert "states-cp" not in (result.directory / "trends.csv").read_text(encoding="utf-8")
    assert "Brindle Valley" not in (result.directory / "schools.md").read_text(encoding="utf-8")
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert (
        "**Other topic:** 1 of 2 files from this topic's early tournaments hold Earlier policy's words in "
        "tags and headings and none of this topic's, and are in no position, team count or trend here. Files "
        "holding both topics' words (0) or neither's (0) stay on this topic.\n"
    ) in report
    partial = (
        "compared with 2026-09-02 to 2026-09-08, a partial base: only the 1 of its 2 disclosures its 1 early "
        "tournament puts on this topic"
        if newest
        else "only through its 1 early tournament: this report reads 1 of the snapshot's 2 disclosures, "
        "theirs on this topic, not the whole week."
    )
    assert partial in report
    assert "Lantern" not in report


async def test_without_the_entrys_key_its_other_topic_file_is_counted_and_no_line_is_shown(
    world: SyntheticRun,
) -> None:
    (world.config_dir / "topics.yaml").write_text(
        _topics_with_an_early_tournament(key=False), encoding="utf-8"
    )

    result = await _run(_service(world))

    assert "states-cp" in {one.position_id for one in result.report.positions}
    report = (result.directory / "report.md").read_text(encoding="utf-8")
    assert "**Other topic:**" not in report
    assert "its tournament entry (The Lantern Classic) puts on this topic" in report
