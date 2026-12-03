"""The weekly run's landscape stage, over `synthetic26` and a bucket that is a directory (`v1-e40-t19`).

Each week is a fresh volume, as each cloud run's is: `synthetic26` planted again under a new root, so
its cards are the same and the landscape's state can only come from the bucket. The run is the real
:class:`~debate_core.application.landscape_run.LandscapeRunService`, built as the composition root
builds the stage's: no model stage. Every school, team, tournament and tag is `synthetic26`'s invented
one (`debate_core.testing.landscape_run`).

The PM's ruling of 2026-11-25: the stage places only what the cache lacks (a key is never placed twice
under one taxonomy version), publishes when every scan hit is accepted and holds the publish otherwise,
skips with a current reason, makes no model call, and counts a taxonomy move's re-placed entries.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from debate_core.application.aff_assignment import AffAssignmentsForReport
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.landscape_stage import WeeklyLandscapeStage, fetch_raw_sources
from debate_core.application.caselist.landscape_state import (
    LANDSCAPE_STATE_PREFIX,
    LandscapeBucketState,
    LandscapeStateLayout,
    landscape_state_key,
)
from debate_core.application.caselist.parse_sources import EnumeratedSource, enumerate_sources
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.caselist_sync import LandscapeCaselistOutcome, LandscapeCaselistReport
from debate_core.application.errors import BlobIntegrityError
from debate_core.application.landscape_run import (
    LandscapeModelMode,
    LandscapeRunRequest,
    LandscapeRunResult,
    LandscapeRunService,
    UnknownCaselist,
)
from debate_core.application.landscape_scan import ScanAcceptanceLog
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.ports.classification_store import CachedClassification
from debate_core.application.ports.suppression import ReasonCode, SuppressionAction, SuppressionEntry
from debate_core.arguments.landscape.placements import PlacementRow
from debate_core.arguments.landscape.review_queue import ReviewRow
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import PositionClassification
from debate_core.integrations.landscape.classification_store import (
    LocalClassificationStore,
    classification_cache_path,
    review_directory,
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

CASELIST = SYNTHETIC_RUN_CASELIST
TOURNAMENT_IN_A_TAG = {("neg-two", 0): "At Thistle Open, new spending triggers a crowd-out"}
"""The tag every report lists, holding a tournament's words: the scan's one hit."""
REPORT_PREFIX = f"reports/landscape/{CASELIST}/2026-09-15/"
SEEDED_AT = datetime(2026, 9, 16, tzinfo=UTC)


class Clock:
    """A timer that moves only when a phase's stand-in moves it, so each phase's seconds are its own."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class SlowCache:
    """The classification cache, whose read takes `seconds`: the placement phase reads it."""

    def __init__(self, inner: LocalClassificationStore, clock: Clock, seconds: float) -> None:
        self._inner = inner
        self._clock = clock
        self._seconds = seconds

    async def read(self, caselist: str) -> tuple[CachedClassification, ...]:
        self._clock.now += self._seconds
        return await self._inner.read(caselist)

    async def replace(self, caselist: str, entries: Sequence[CachedClassification]) -> None:
        await self._inner.replace(caselist, entries)

    async def write_review_queue(
        self, caselist: str, topic_id: str, rows: Sequence[ReviewRow], *, suggestions: bool = False
    ) -> str:
        return await self._inner.write_review_queue(caselist, topic_id, rows, suggestions=suggestions)

    async def write_placements(self, caselist: str, topic_id: str, rows: Sequence[PlacementRow]) -> str:
        return await self._inner.write_placements(caselist, topic_id, rows)


class SlowTexts:
    """The plan texts' reader, taking `seconds` as a refill on an empty volume would: no aff assigned."""

    def __init__(self, clock: Clock, seconds: float) -> None:
        self._clock = clock
        self._seconds = seconds

    async def assignments(
        self,
        *,
        reading: SeedReading,
        through: date,
        classifications: Sequence[PositionClassification],
        taxonomy: Taxonomy,
        writes: bool,
    ) -> AffAssignmentsForReport:
        self._clock.now += self._seconds
        return AffAssignmentsForReport(assignments=())


def _no_model_call(mode: LandscapeModelMode, max_items: int) -> object:
    raise AssertionError(f"the weekly stage asked for the model stage ({mode.value}, {max_items})")


def stage_over(
    week: SyntheticRun,
    bucket: FsEvidenceObjectStore,
    *,
    backfiles: Sequence[str] = (),
    fetch_sources: Callable[[str], Awaitable[int]] | None = None,
    clock: Clock | None = None,
) -> tuple[WeeklyLandscapeStage, list[LandscapeRunRequest]]:
    """The stage over one week's volume, as the composition root wires it; and the requests it made.

    With a `clock`, the cache's read takes 5 s, the plan texts 7 s and reaching the bucket to publish 2 s.
    """
    volume = week.data_dir
    objects = FsEvidenceObjectStore(volume)
    blobs = FsEvidenceObjectStore(volume, subdirectory=BLOB_DIRECTORY.parent)
    acceptances = ScanAcceptanceLog(volume / "landscape" / "scan-acceptances")
    service = LandscapeRunService(
        taxonomies=YamlTaxonomyRepository.load(week.config_dir),
        config_dir=week.config_dir,
        parsed_store=LocalParsedStore(volume),
        local=LocalEvidence(
            objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
        ),
        suppression=RecordedSuppressionList(local_suppression_list_file(volume)),
        classifications=(
            LocalClassificationStore(volume)
            if clock is None
            else SlowCache(LocalClassificationStore(volume), clock, 5.0)
        ),
        objects=objects,
        run_log=None,
        reports_dir=volume / "reports" / "landscape",
        acceptances=acceptances,
        today=lambda: SYNTHETIC_RUN_TODAY,
        bucket=lambda: bucket if clock is None else _slow_bucket(bucket, clock),
        model_stage=_no_model_call,  # pyright: ignore[reportArgumentType]
        backfile_caselists=backfiles,
        aff_assignments=None if clock is None else SlowTexts(clock, 7.0),
        **({} if clock is None else {"timer": clock}),
    )
    requests: list[LandscapeRunRequest] = []

    class Spy:
        async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult:
            requests.append(request)
            return await service.run(request)

    state = LandscapeBucketState(
        bucket=bucket,
        layout=LandscapeStateLayout(
            cache=lambda caselist: classification_cache_path(volume, caselist),
            acceptances=acceptances.path,
            review=lambda caselist: review_directory(volume, caselist),
        ),
        classifications=LocalClassificationStore(volume),
        clock=lambda: SEEDED_AT,
    )
    stage = (
        WeeklyLandscapeStage(runner=Spy(), state=state, fetch_sources=fetch_sources)
        if clock is None
        else WeeklyLandscapeStage(runner=Spy(), state=state, fetch_sources=fetch_sources, timer=clock)
    )
    return stage, requests


def _slow_bucket(bucket: FsEvidenceObjectStore, clock: Clock) -> FsEvidenceObjectStore:
    clock.now += 2.0
    return bucket


@pytest.fixture
def bucket(tmp_path: Path) -> FsEvidenceObjectStore:
    return FsEvidenceObjectStore(tmp_path / "bucket")


async def seed_empty(bucket: FsEvidenceObjectStore, tmp_path: Path) -> None:
    """A seed from a Mac that holds no state of the caselist: the marker alone."""
    week = plant_synthetic_run(tmp_path / "mac")
    stage_state = LandscapeBucketState(
        bucket=bucket,
        layout=LandscapeStateLayout(
            cache=lambda caselist: classification_cache_path(week.data_dir, caselist),
            acceptances=lambda caselist: week.data_dir / "scan" / caselist,
            review=lambda caselist: review_directory(week.data_dir, caselist),
        ),
        classifications=LocalClassificationStore(week.data_dir),
        clock=lambda: SEEDED_AT,
    )
    await stage_state.seed([CASELIST], replace=False)


async def one_week(
    root: Path, bucket: FsEvidenceObjectStore, **planted: dict[tuple[str, int], str]
) -> LandscapeCaselistReport:
    week = plant_synthetic_run(root, planted_tags=planted.get("tags"))
    stage, _ = stage_over(week, bucket)
    result = await stage.regenerate(caselists=[CASELIST])
    (report,) = result.caselists
    return report


async def keys(bucket: FsEvidenceObjectStore, prefix: str) -> list[str]:
    return [one.key for one in await bucket.list_objects(prefix)]


# ------------------------------------------------------------------------------------------------
# Never seeded: skipped, naming the seed
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_bucket_never_seeded_skips_every_caselist_naming_the_seed(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    stage, requests = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket)

    result = await stage.regenerate(caselists=[CASELIST, "hsld26"])

    assert [(one.caselist, one.outcome) for one in result.caselists] == [
        (CASELIST, LandscapeCaselistOutcome.SKIPPED),
        ("hsld26", LandscapeCaselistOutcome.SKIPPED),
    ]
    assert all("landscape state seed" in one.reason for one in result.caselists)
    assert (result.reports_written, requests) == (0, [])
    assert await keys(bucket, "") == []


# ------------------------------------------------------------------------------------------------
# Placed once, published
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_the_first_week_places_every_key_publishes_and_saves_the_state(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)

    report = await one_week(tmp_path / "week-1", bucket)

    assert report.outcome is LandscapeCaselistOutcome.PUBLISHED, report.reason
    assert (report.snapshot is not None and report.snapshot.isoformat()) == "2026-09-15"
    assert (report.topic_id, report.taxonomy_version) == (SYNTHETIC_RUN_TOPIC, "1.0.0")
    assert report.overrides_digest is not None
    assert report.lookups > 0
    assert (report.misses, report.hits) == (report.lookups, 0)
    assert report.model_calls == 0
    assert f"taxonomy 1.0.0, overrides {report.overrides_digest[:12]}" in report.reason
    assert report.files_uploaded > 0
    assert await keys(bucket, REPORT_PREFIX), "the bundle is published"
    assert (report.cache_entries_restored, report.cache_entries_replaced) == (0, 0)
    assert report.cache_entries_saved == report.lookups
    assert landscape_state_key(CASELIST, "classifications.jsonl") in await keys(
        bucket, LANDSCAPE_STATE_PREFIX
    )


@pytest.mark.anyio
async def test_the_second_week_on_a_fresh_volume_places_nothing_the_cache_holds(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    """Classify-once: the same cards, a new volume, every key a hit and none placed again."""
    await seed_empty(bucket, tmp_path)
    first = await one_week(tmp_path / "week-1", bucket)

    second = await one_week(tmp_path / "week-2", bucket)

    assert second.outcome is LandscapeCaselistOutcome.PUBLISHED, second.reason
    assert (second.lookups, second.hits, second.misses) == (first.lookups, first.lookups, 0)
    assert (second.cache_entries_restored, second.cache_entries_saved) == (
        first.cache_entries_saved,
        first.cache_entries_saved,
    )
    assert f"0 of {first.lookups} key(s) placed, {first.lookups} from the cache" in second.reason


@pytest.mark.anyio
async def test_the_review_queue_and_placements_listing_are_saved_for_the_coach(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)

    await one_week(tmp_path / "week-1", bucket)

    assert await keys(bucket, landscape_state_key(CASELIST, "review") + "/") == [
        landscape_state_key(CASELIST, f"review/{SYNTHETIC_RUN_TOPIC}-placements.csv"),
        landscape_state_key(CASELIST, f"review/{SYNTHETIC_RUN_TOPIC}-review-queue.csv"),
    ]


@pytest.mark.anyio
async def test_the_stage_asks_for_no_model_and_reaches_none(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    """The service is built with a model stage that fails the test if asked for (`_no_model_call`)."""
    await seed_empty(bucket, tmp_path)
    stage, requests = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket)

    result = await stage.regenerate(caselists=[CASELIST])

    assert [request.model_mode for request in requests] == [LandscapeModelMode.NONE]
    assert [(request.publish, request.dry_run, request.accept_scan_hits) for request in requests] == [
        (True, False, None)
    ]
    assert result.caselists[0].model_calls == 0


# ------------------------------------------------------------------------------------------------
# A scan hit holds the publish
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_scan_hit_no_acceptance_covers_holds_the_publish_and_says_how_many(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)

    report = await one_week(tmp_path / "week-1", bucket, tags=TOURNAMENT_IN_A_TAG)

    assert report.outcome is LandscapeCaselistOutcome.HELD, report.reason
    assert report.unaccepted_hits > 0
    assert f"publish held, {report.unaccepted_hits} scan hit(s)" in report.reason
    assert "docs/runbooks/landscape-report-from-the-cloud-run.md" in report.reason
    assert "Thistle" not in report.reason, "a count, never a hit"
    assert await keys(bucket, "reports/landscape/") == [], "nothing published"
    assert report.cache_entries_saved > 0, "what it placed is kept, so it is not placed again"


# ------------------------------------------------------------------------------------------------
# Current skip reasons, and one caselist's failure
# ------------------------------------------------------------------------------------------------


def _rewrite_topics(week: SyntheticRun, old: str, new: str) -> None:
    topics = week.config_dir / "topics.yaml"
    text = topics.read_text(encoding="utf-8")
    assert old in text
    topics.write_text(text.replace(old, new), encoding="utf-8")


@pytest.mark.anyio
async def test_a_caselist_on_no_topic_at_its_snapshot_is_skipped_saying_so(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    week = plant_synthetic_run(tmp_path / "week-1")
    _rewrite_topics(
        week,
        f"{{caselist: {CASELIST}, from: 2026-09-01, to: 2026-12-31}}",
        f"{{caselist: {CASELIST}, from: 2027-01-01, to: 2027-06-30}}",
    )
    stage, _ = stage_over(week, bucket)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert (report.outcome, report.reason) == (
        LandscapeCaselistOutcome.SKIPPED,
        f"{CASELIST} on 2026-09-15 is on no topic in topics.yaml",
    )
    assert str(tmp_path) not in report.reason


@pytest.mark.anyio
async def test_a_caselist_whose_topic_has_no_taxonomy_is_skipped_saying_so(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    week = plant_synthetic_run(tmp_path / "week-1")
    _rewrite_topics(week, "    taxonomy_version: 1.0.0\n", "")
    (week.config_dir / "taxonomies" / f"{SYNTHETIC_RUN_TOPIC}.yaml").unlink()
    stage, _ = stage_over(week, bucket)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert (report.outcome, report.reason) == (
        LandscapeCaselistOutcome.SKIPPED,
        f"{CASELIST} on 2026-09-15 is on {SYNTHETIC_RUN_TOPIC}, which has no taxonomy yet",
    )


@pytest.mark.anyio
async def test_a_backfile_is_skipped_saying_so(bucket: FsEvidenceObjectStore, tmp_path: Path) -> None:
    await seed_empty(bucket, tmp_path)
    stage, _ = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket, backfiles=(CASELIST,))

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert (report.outcome, report.reason) == (
        LandscapeCaselistOutcome.SKIPPED,
        f"{CASELIST} is a backfile, which has no landscape report",
    )


@pytest.mark.anyio
async def test_one_caselists_failure_is_its_own_and_the_next_is_still_published(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    stage, _ = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket)

    result = await stage.regenerate(caselists=["nosuch26", CASELIST])

    failed, published = result.caselists
    assert (failed.caselist, failed.outcome) == ("nosuch26", LandscapeCaselistOutcome.FAILED)
    assert isinstance(failed.failure, UnknownCaselist)
    assert published.outcome is LandscapeCaselistOutcome.PUBLISHED
    assert result.reports_written == 1


# ------------------------------------------------------------------------------------------------
# A taxonomy move places every key again, and says how many it replaced
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_taxonomy_move_places_every_key_again_and_counts_the_entries_it_replaced(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    first = await one_week(tmp_path / "week-1", bucket)
    week = plant_synthetic_run(tmp_path / "week-2")
    _rewrite_topics(week, "taxonomy_version: 1.0.0", "taxonomy_version: 1.1.0")
    taxonomy = week.config_dir / "taxonomies" / f"{SYNTHETIC_RUN_TOPIC}.yaml"
    taxonomy.write_text(
        taxonomy.read_text(encoding="utf-8").replace("taxonomy_version: 1.0.0", "taxonomy_version: 1.1.0"),
        encoding="utf-8",
    )
    stage, _ = stage_over(week, bucket)

    (second,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert second.outcome is LandscapeCaselistOutcome.PUBLISHED, second.reason
    assert second.taxonomy_version == "1.1.0"
    assert (second.misses, second.hits) == (second.lookups, 0), "new keys: placed under the new version"
    assert second.cache_entries_restored == first.cache_entries_saved
    assert second.cache_entries_replaced == first.cache_entries_saved
    assert second.taxonomy_moves == (f"{SYNTHETIC_RUN_TOPIC}: 1.0.0 -> 1.1.0",)
    assert f"{first.cache_entries_saved} cache entries replaced" in second.reason


# ------------------------------------------------------------------------------------------------
# The raw sources a volume lacks are fetched first
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_the_raw_sources_are_fetched_before_the_report_and_counted(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    order: list[str] = []

    async def fetch(caselist: str) -> int:
        order.append(f"fetch {caselist}")
        return 3

    stage, requests = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket, fetch_sources=fetch)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert order == [f"fetch {CASELIST}"]
    assert len(requests) == 1
    assert (report.outcome, report.sources_fetched) == (LandscapeCaselistOutcome.PUBLISHED, 3)


@pytest.mark.anyio
async def test_a_fetch_that_fails_is_the_caselists_failure_and_nothing_is_published(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)

    async def fetch(caselist: str) -> int:
        raise BlobIntegrityError(f"raw/{caselist}/planted", "0" * 64)

    stage, requests = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket, fetch_sources=fetch)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert report.outcome is LandscapeCaselistOutcome.FAILED
    assert isinstance(report.failure, BlobIntegrityError)
    assert requests == [], "no report from a volume missing its sources"
    assert await keys(bucket, "reports/landscape/") == []


# ------------------------------------------------------------------------------------------------
# Each phase's seconds (the PM's ruling of 2026-12-03)
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_each_phase_records_the_seconds_it_took_and_the_total_holds_them_all(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    clock = Clock()

    async def fetch(caselist: str) -> int:
        clock.now += 3.0
        return 1

    stage, _ = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket, fetch_sources=fetch, clock=clock)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert report.outcome is LandscapeCaselistOutcome.PUBLISHED, report.reason
    assert (
        report.fetch_seconds,
        report.text_caches_seconds,
        report.placement_seconds,
        report.publish_seconds,
        report.total_seconds,
    ) == (3.0, 7.0, 5.0, 2.0, 17.0)


@pytest.mark.anyio
async def test_a_held_publish_records_its_seconds_as_the_publish_phase(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    clock = Clock()
    week = plant_synthetic_run(tmp_path / "week-1", planted_tags=TOURNAMENT_IN_A_TAG)
    stage, _ = stage_over(week, bucket, clock=clock)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert report.outcome is LandscapeCaselistOutcome.HELD
    assert (report.publish_seconds, report.fetch_seconds, report.total_seconds) == (2.0, None, 14.0)


@pytest.mark.anyio
async def test_a_failed_fetch_keeps_its_seconds_and_the_caselists_total(
    bucket: FsEvidenceObjectStore, tmp_path: Path
) -> None:
    await seed_empty(bucket, tmp_path)
    clock = Clock()

    async def fetch(caselist: str) -> int:
        clock.now += 4.0
        raise BlobIntegrityError(f"raw/{caselist}/planted", "0" * 64)

    stage, _ = stage_over(plant_synthetic_run(tmp_path / "week-1"), bucket, fetch_sources=fetch, clock=clock)

    (report,) = (await stage.regenerate(caselists=[CASELIST])).caselists

    assert report.outcome is LandscapeCaselistOutcome.FAILED
    assert (report.fetch_seconds, report.total_seconds) == (4.0, 4.0)
    never_reached = (report.text_caches_seconds, report.placement_seconds, report.publish_seconds)
    assert never_reached == (None, None, None)


@pytest.mark.anyio
async def test_fetch_raw_sources_asks_for_every_live_source_and_never_a_suppressed_one(
    tmp_path: Path,
) -> None:
    week = plant_synthetic_run(tmp_path / "week-1")
    volume = week.data_dir
    objects = FsEvidenceObjectStore(volume)
    blobs = FsEvidenceObjectStore(volume, subdirectory=BLOB_DIRECTORY.parent)
    local = LocalEvidence(
        objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
    )
    every = [one.sha256 for one in await enumerate_sources(local, CASELIST)]
    removed = every[0]
    listing = local_suppression_list_file(volume)
    listing.path.parent.mkdir(parents=True, exist_ok=True)
    entry = SuppressionEntry(
        action=SuppressionAction.SUPPRESS,
        sha256=removed,
        recorded_at=SEEDED_AT,
        reason=ReasonCode.REQUESTED_BY_TEAM,
        request_id="RM-2026-01",
    )
    listing.path.write_text(entry.to_line() + "\n", encoding="utf-8")
    asked: list[tuple[str, list[str]]] = []

    async def fetch(caselist: str, sources: Sequence[EnumeratedSource]) -> int:
        asked.append((caselist, [one.sha256 for one in sources]))
        return len(sources)

    fetched = await fetch_raw_sources(
        CASELIST, local=local, suppression=RecordedSuppressionList(listing), fetch=fetch
    )

    assert len(every) == 4
    assert asked == [(CASELIST, every[1:])]
    assert fetched == 3
