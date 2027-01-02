"""LandscapeRunService: one caselist's landscape report, from the store to the bucket (`v1-e32-t05`).

`debate-research landscape report` is a thin adapter over this, so the weekly sync (E34) can run the
same use case. One run, for one caselist at one weekly snapshot (the newest unless one is named):

1. **Resolves** the caselist among those this machine holds weekly manifests of, the snapshot among
   that caselist's weekly snapshots, and the topic and taxonomy `topics.yaml` puts it on. A name the
   store or the topic map does not have is a :class:`LandscapeRequestRefused`, which the command
   exits 2 on, naming the known values or the file to edit.
2. **Reads** the caselist's parsed sources on the topic as the store stood at the snapshot
   (:func:`~debate_core.application.landscape_seeding.read_seed_sources`).
3. **Classifies** them incrementally with `v1-e32-t02`'s cache
   (:class:`~debate_core.application.position_classification.PositionClassificationService`), which
   writes the cache and the review queue. Under :attr:`LandscapeModelMode.NONE` the stage is
   deterministic and the run's model budget is 0 cards. Under `replay` or `live` (`v1-e32-t07`) a
   :class:`~debate_core.application.landscape_model_stage.ModelClassificationStage` asks a model about
   the cards stage one could not place surely, at most `max_model_items` of them in a run. A run that
   held cards back over that limit, or whose stage sent more, is refused with
   :class:`ModelBudgetExceeded`, and one whose model could not be reached partway with
   :class:`~debate_core.application.landscape_model_stage.ModelStageInterrupted`: in both cases after
   the cache and the queue hold what was answered, and before the report is written, so nothing is
   written or published from it. The next run asks only about what is not cached yet. A dry run asks
   nothing: it counts what a run would ask about and hold back.
4. **Builds** `v1-e32-t03`'s bundle, with `v1-e32-t11`'s CP texts, alternatives, roles of the ballot and
   overview counts when a source of them is wired (the run's reading of each source's own paragraphs,
   cached as derived fields, by a dry run too), with `v1-e32-t04`'s trends and per-school view
   (given each of the caselist's weekly snapshots and the topic `topics.yaml` puts it on, so a trend
   stops at a topic change, and the topic's range, so the report can say whether its history is a full
   topic cycle), with `v1-e32-t09`'s per-round aff assignments when a source of them is wired (until
   then the report shows the affirmative side's unidentified share), and `v1-e34-t03`'s staleness hook
   given the sync run log, so a run the daily download cap held back makes the report stale whatever its
   snapshot's age (the PM's ruling of 2026-10-24).
   Then the roles of the cards no team labelled (`v1-e32-t76`,
   :class:`~debate_core.application.landscape_role_stage.CardRoleStage`): with answers that stand and an
   event the coach accepted, the report is built again with them, each marked; with
   :attr:`LandscapeRunRequest.card_roles` live a model is asked first. Otherwise nothing changes.
   Then the position summaries (`v1-e32-t70`,
   :class:`~debate_core.application.landscape_summary_stage.PositionSummaryStage`): the saved ones that
   still pass are printed in `schools.md`, and with :attr:`LandscapeRunRequest.position_summaries` live a
   model is asked first. Whatever stops that stage, the report is made with the summaries it has.
5. **Measures** every page the pilot will cut from `schools.md`
   (:mod:`debate_core.application.landscape_page_sizes`, `v1-e32-t57`): the result's `pages` names each
   one that would send ADR-0019's budget or more, in a dry run and a publish alike, and refuses nothing
   (the PM's ruling of 2026-11-07). Then it **scans** the bundle
   (:mod:`debate_core.application.landscape_scan`) and returns every hit: the per-school view, which
   names schools and team codes by design, for paths only, and a tournament in one of the report's own
   fixed lines counted, never a hit (`v1-e32-t60`).
6. **Writes** the bundle to `<data dir>/reports/landscape/<caselist>/<snapshot>/`, or `--out`.
7. **Publishes**, when asked, to `reports/landscape/<caselist>/<snapshot>/` in the environment's
   bucket through the E29 blob-store port, uploading only the files whose SHA-256 differs from the
   one the bucket recorded. A publish goes ahead only when every scan hit has been accepted, now or
   in an earlier run (:class:`PublishRefusal`); the run's result says which, and the bundle is still
   written locally for the operator to read.

Given `parser_version` (`v1-e40-t17`), the run reads its cards from a store restored from the bucket
and first checks that the store's newest parsed directory of the caselist is of that version: one that
is not is a :class:`ParsedVersionNotInStore`, before anything is read or written
(:mod:`debate_core.application.landscape_restored_copy`).

A **dry run** writes nothing but the plan-text and analytic-text caches: not the classification
cache, not the queue, not the bundle, not the acceptance log, not the bucket, and it asks no model.
It reads all of them and says what a run would do, with each planned key and whether it would be
uploaded. The two text caches are the one exception (`v1-e32-t30`, the PM's ruling of 2026-10-31):
they are keyed on the parser version, so the first report after a parser bump reads every on-topic
source again, and a dry run that kept none of it left the publish after it to read them all again.
They hold derived fields and never evidence text, can be rebuilt, and live in the data directory,
never in a restored copy or a bucket. A dry run writes them through the same seams and writers as a
run, each cache whole or not at all, so the publish reads them as its own and parses none of those
sources to fill them. Like every run, it still reads again, in memory, the sources holding a text the
report quotes, which no cache holds.

## What it never does

It never presigns a URL, never writes outside the `reports/landscape/` prefix, and never deletes.
The bucket is the one :class:`~debate_core.application.ports.evidence_store.EvidenceObjectStore`
the composition root builds for `DEBATE_ENV`, which is private and encrypted by its Terraform.
"""

from __future__ import annotations

import dataclasses
import hashlib
import os
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Final, Protocol

from debate_core.application.aff_assignment import AffAssignmentsForReport
from debate_core.application.analytic_texts import AnalyticTextsForReport
from debate_core.application.caselist.backfiles import refuse_a_landscape
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.publish_plan import manifest_prefix, snapshot_of_manifest_key
from debate_core.application.errors import DomainError, NotFound
from debate_core.application.landscape_bundle_files import REPORTS_PREFIX
from debate_core.application.landscape_late_disclosures import count_late_disclosures
from debate_core.application.landscape_model_stage import (
    DEFAULT_MAX_MODEL_ITEMS,
    ModelClassificationStage,
    ModelStageInterrupted,
)
from debate_core.application.landscape_page_sizes import measure_landscape_pages
from debate_core.application.landscape_report import (
    SCHOOL_VIEW_FILES,
    LandscapeReportInputs,
    LandscapeReportService,
    landscape_cards,
    overrides_digest,
)
from debate_core.application.landscape_restored_copy import LANDSCAPE_RUNBOOK
from debate_core.application.landscape_role_stage import CardRoleStage, RoleMode, RoleRun
from debate_core.application.landscape_scan import (
    ExemptedLines,
    ScanAcceptance,
    ScanAcceptanceLog,
    ScanHit,
    hits_digest,
    pending_hits,
    scan_bundle,
)
from debate_core.application.landscape_seeding import SeedReading, read_seed_sources
from debate_core.application.landscape_staleness import (
    DEFAULT_STALE_AFTER_DAYS,
    LandscapeStaleness,
    LandscapeStalenessCheck,
    with_stale_banner,
)
from debate_core.application.landscape_summary_stage import PositionSummaryStage, SummaryMode, SummaryRun
from debate_core.application.plan_texts import PlanTextCounts
from debate_core.application.ports.classification_store import CachedClassification, ClassificationStore
from debate_core.application.ports.evidence_store import EvidenceObjectStore, validate_object_key
from debate_core.application.ports.parsed_store import ParsedStore, parse_version_directory
from debate_core.application.ports.suppression import SuppressionList
from debate_core.application.ports.taxonomy_repository import TaxonomyRepository
from debate_core.application.position_classification import ClassificationRun, PositionClassificationService
from debate_core.application.review_queue_order import ReviewQueueOrdering
from debate_core.application.sync_runs import SyncRunLog
from debate_core.arguments.landscape.analytic_texts import CounterplanActors
from debate_core.arguments.landscape.placements import PlacementRow
from debate_core.arguments.landscape.render import render_schools_markdown
from debate_core.arguments.landscape.review_queue import DEFAULT_REVIEW_THRESHOLD, ReviewRow
from debate_core.domain.landscape import LateDisclosures, Taxonomy, Topic
from debate_core.domain.landscape_classification import OverrideRules, PositionClassification
from debate_core.domain.landscape_pages import (
    PAGE_BUDGET,
    REPORT_FILE,
    SCHOOL_VIEW_FILE,
    LandscapePageSizes,
)
from debate_core.domain.landscape_report import LandscapeCard, LandscapeReport
from debate_core.domain.landscape_schools import SchoolView
from debate_core.domain.landscape_trends import LandscapeTrends

__all__ = [
    "BUNDLE_FILES",
    "DEFAULT_MAX_MODEL_ITEMS",
    "REPORTS_PREFIX",
    "AffAssignmentsFromReading",
    "AnalyticTextsFromReading",
    "LandscapeModelMode",
    "LandscapeRequestRefused",
    "LandscapeRunRequest",
    "LandscapeRunResult",
    "LandscapeRunSeconds",
    "LandscapeRunService",
    "ModelBudgetExceeded",
    "ModelStageFactory",
    "NoTopicMapping",
    "NothingToReport",
    "ParsedVersionNotInStore",
    "PlannedUpload",
    "PositionClassifier",
    "PublishAction",
    "PublishOutcome",
    "PublishRefusal",
    "PublishedObjectMismatch",
    "ScanResult",
    "UnknownCaselist",
    "UnknownSnapshot",
    "report_key",
]

BUNDLE_FILES: Final = (
    "positions.csv",
    "top_cards.csv",
    "impact_cards.csv",
    "trends.csv",
    "schools.csv",
    "school_rounds.csv",
    "schools.md",
    "report.md",
)
"""The bundle's files, in the order they are uploaded: the page a person opens goes last.

`schools.csv`, `school_rounds.csv` (`v1-e32-t54`) and `schools.md` are `v1-e32-t04`'s per-school view,
the only files naming schools and team codes, and the only ones naming tournaments and rounds: like the
rest, they go to the local `reports/` directory and the private bucket only."""

DRY_RUN_QUEUE_LOCATION: Final = "(not written: dry run)"
DRY_RUN_PLACEMENTS_LOCATION: Final = DRY_RUN_QUEUE_LOCATION
"""The placements listing's location in a dry run (`v1-e32-t64`): not written either."""


class LandscapeModelMode(StrEnum):
    """`--model-mode` for a landscape run."""

    NONE = "none"
    """Deterministic classification only: no model is called, and no Bedrock access is needed."""

    REPLAY = "replay"
    """The model stage, answered from recorded cassettes: a card no cassette answers stops the run."""

    LIVE = "live"
    """The model stage, answered by the routed model. Real model calls, behind the data-use policy's gate."""


class LandscapeRequestRefused(DomainError):
    """The run named a caselist, snapshot or topic the store or the topic map does not have.

    The command exits 2 on one of these, as on any other wrong command line, with
    :attr:`known` or :attr:`file_to_edit` in its details.
    """

    def __init__(self, message: str, *, known: Sequence[str] = (), file_to_edit: str | None = None) -> None:
        super().__init__(message)
        self.known: tuple[str, ...] = tuple(known)
        self.file_to_edit = file_to_edit


class UnknownCaselist(LandscapeRequestRefused):
    """No weekly manifest of this caselist is on this machine."""


class UnknownSnapshot(LandscapeRequestRefused):
    """The caselist has no weekly snapshot of this date on this machine."""


class NoTopicMapping(LandscapeRequestRefused):
    """`topics.yaml` puts the snapshot on no topic, or on a topic with no taxonomy yet.

    :attr:`topic_id` is the topic with no taxonomy, or `None` when the snapshot is on no topic; with
    :attr:`snapshot`, what the weekly stage words its skip reason from (`v1-e40-t19`), since the message
    names the configuration's path.
    """

    def __init__(
        self, message: str, *, file_to_edit: str, snapshot: date, topic_id: str | None = None
    ) -> None:
        super().__init__(message, file_to_edit=file_to_edit)
        self.snapshot = snapshot
        self.topic_id = topic_id


class ParsedVersionNotInStore(LandscapeRequestRefused):
    """The restored copy's newest parsed directory of the caselist is not this build's parser version."""


class NothingToReport(DomainError):
    """The store holds no parsed source on the topic through the snapshot: an empty store is no report."""


class ModelBudgetExceeded(DomainError):
    """The classification stage had more cards for the model than the run allows: sent more, or held back."""

    def __init__(self, sent: int, allowed: int, held_back: int = 0) -> None:
        if held_back:
            message = (
                f"the classification stage asked the model about {sent} card(s), the run's limit of "
                f"{allowed}, and held {held_back} more back; the cache and the review queue hold what was "
                "answered, no report was written or published, and the next run asks about the rest"
            )
        else:
            message = (
                f"the classification stage sent {sent} item(s) to the model, over the run's limit of "
                f"{allowed}; the review queue is written, and no report was written or published"
            )
        super().__init__(message)
        self.sent = sent
        self.allowed = allowed
        self.held_back = held_back


class PublishedObjectMismatch(DomainError):
    """The bucket recorded a digest for an upload that is not the digest of the file sent."""


class PositionClassifier(Protocol):
    """What classifies a reading: `v1-e32-t02`'s service, and `v1-e32-t07`'s with a model stage."""

    async def classify(self, reading: SeedReading) -> ClassificationRun: ...


class AffAssignmentsFromReading(Protocol):
    """`v1-e32-t09`'s per-round affs, built from the same reading and classifications as the report.

    :class:`~debate_core.application.aff_assignment.AffAssignmentService` is the one there is. A run
    asks it with `writes` True, a dry run too: the plan-text cache is one a dry run fills (`v1-e32-t30`).
    """

    async def assignments(
        self,
        *,
        reading: SeedReading,
        through: date,
        classifications: Sequence[PositionClassification],
        taxonomy: Taxonomy,
        writes: bool,
    ) -> AffAssignmentsForReport: ...


class AnalyticTextsFromReading(Protocol):
    """`v1-e32-t11`'s CP texts, alternatives, roles of the ballot and overviews, read for the run's reading.

    :class:`~debate_core.application.analytic_texts.AnalyticTextService` is the one there is. A run asks
    it with `writes` True, a dry run too: the analytic-text cache is one a dry run fills (`v1-e32-t30`).
    """

    async def report_inputs(
        self,
        *,
        reading: SeedReading,
        taxonomy: Taxonomy,
        overrides: OverrideRules,
        actors: CounterplanActors | None,
        writes: bool,
    ) -> AnalyticTextsForReport: ...


class PublishAction(StrEnum):
    UPLOAD = "UPLOAD"
    """Not in the bucket, or there with a different or unrecorded digest."""
    UNCHANGED = "UNCHANGED"
    """In the bucket with this file's digest: skipped."""


class PublishRefusal(StrEnum):
    """Why a publish did not go ahead. The bundle is written locally either way."""

    SCAN_HITS_NOT_ACCEPTED = "SCAN_HITS_NOT_ACCEPTED"
    """The scan found hits no acceptance covers, and no digest was given."""
    SCAN_DIGEST_STALE = "SCAN_DIGEST_STALE"
    """A digest was given, but it is not the digest of the hits this run found."""


@dataclass(frozen=True, slots=True)
class LandscapeRunRequest:
    caselist: str
    snapshot: date | None = None
    """None for the newest weekly snapshot."""
    out: Path | None = None
    """Where to write the bundle; None for `<data dir>/reports/landscape/<caselist>/<snapshot>/`."""
    publish: bool = False
    dry_run: bool = False
    accept_scan_hits: str | None = None
    """The digest the operator read the hits under, from an earlier run's refusal."""
    model_mode: LandscapeModelMode = LandscapeModelMode.NONE
    top_cards: int | None = None
    """Most-read cards per position; None for the report's default. `files suggest` asks for its `--top`."""
    max_model_items: int | None = None
    """Cards the model stage may ask about in this run; None for the service's limit."""
    position_summaries: SummaryMode = SummaryMode.SAVED
    """Whether to print the saved summaries of positions, or to ask a model first (`v1-e32-t70`)."""
    card_roles: RoleMode = RoleMode.SAVED
    """Whether to use the saved roles of cards no team labelled, or to ask a model first (`v1-e32-t76`)."""


@dataclass(frozen=True, slots=True)
class ScanResult:
    hits: tuple[ScanHit, ...] = field(repr=False)
    pending: tuple[ScanHit, ...] = field(repr=False)
    """The hits no earlier acceptance covered when the run started."""
    digest: str
    """:func:`~debate_core.application.landscape_scan.hits_digest` of :attr:`pending`."""
    accepted_now: bool = False
    """This run recorded the operator's acceptance of :attr:`pending`."""
    acceptance_log: str | None = None
    """Where an acceptance was recorded, when this run recorded one."""
    exempted: tuple[ExemptedLines, ...] = ()
    """The report's own fixed lines a tournament was found in, by file and tournament: counts, never a line,
    and no hit (`v1-e32-t60`)."""


@dataclass(frozen=True, slots=True)
class PlannedUpload:
    name: str
    key: str
    sha256: str
    size: int
    action: PublishAction | None
    """None when the bucket was not asked: a dry run with no publish."""


@dataclass(frozen=True, slots=True)
class PublishOutcome:
    planned: tuple[PlannedUpload, ...]
    refused: PublishRefusal | None = None
    uploaded: tuple[str, ...] = ()
    """The keys this run put in the bucket."""

    @property
    def unchanged(self) -> tuple[str, ...]:
        return tuple(one.key for one in self.planned if one.action is PublishAction.UNCHANGED)


@dataclass(frozen=True, slots=True)
class LandscapeRunSeconds:
    """How long a run's phases took, in seconds (`v1-e40-t19`, the PM's ruling of 2026-12-03).

    The weekly stage keeps them in the run's details, so a cloud week shows its text-cache refill
    (ruling 2's bound) apart from the rest. The rest of the run, reading the parsed store and building
    and scanning the bundle, is what the stage's total leaves.
    """

    placement: float
    """Classifying every key: the cache read, and the matcher on each key the cache lacked."""
    text_caches: float | None = None
    """Reading the plan texts and the analytic texts, parsing into their caches those not cached: the
    refill on a fresh volume. None when the run was wired with neither."""
    publish: float | None = None
    """Planning and uploading the bundle, or holding it; None when no publish was asked for."""


@dataclass(frozen=True, slots=True)
class LandscapeRunResult:
    caselist: str
    snapshot: date
    report_date: date
    topic_id: str
    taxonomy_version: str
    overrides_digest: str
    parsed_version: str
    model_mode: LandscapeModelMode
    dry_run: bool
    classification: ClassificationRun = field(repr=False)
    report: LandscapeReport = field(repr=False)
    trends: LandscapeTrends = field(repr=False)
    schools: SchoolView = field(repr=False)
    staleness: LandscapeStaleness
    aff_assignments: int
    directory: Path
    files: tuple[Path, ...]
    written: bool
    scan: ScanResult
    publish: PublishOutcome | None = None
    """None when no publish was asked for: `--no-publish`, and a dry run without `--publish`."""
    analytic_texts: AnalyticTextsForReport | None = field(default=None, repr=False)
    """`v1-e32-t11`'s reading of the analytic texts and its counts; None when no source of them is wired."""
    plan_texts: PlanTextCounts | None = None
    """How `v1-e32-t09`'s plan texts were read for the aff seam, from their cache or by parsing; None when the
    aff source read none (`v1-e32-t30`)."""
    taxonomy: Taxonomy | None = field(default=None, repr=False)
    """The taxonomy the report counted under, for a reader of :attr:`report` (`files suggest`)."""
    overrides: OverrideRules | None = field(default=None, repr=False)
    """The coach's heading overrides the report placed under, so `files suggest` places a heading alike."""
    plan_mechanism_words: tuple[str, ...] = field(default=(), repr=False)
    """The coach's words for the topic's plan mechanisms, which `files suggest` marks a CP draft's block by
    (`v1-e33-t14`); empty when the topic has no such file. No count reads them."""
    cards: tuple[LandscapeCard, ...] = field(default=(), repr=False)
    """Every card the report ranked from, with its cluster and its headings as the matcher reads them."""
    pages: LandscapePageSizes = field(default_factory=LandscapePageSizes)
    """Every page the pilot will cut from `schools.md`, measured against ADR-0019's budget; those over it
    are named and published all the same (`v1-e32-t57`, the PM's ruling of 2026-11-07)."""
    bundle_files: Mapping[str, str] = field(default_factory=dict[str, str], repr=False)
    """The bundle's files as rendered, by name: what the scan read, in memory, written or not. A dry run's
    scan is counted by section from them (`v1-e32-t16`); they are never logged."""
    seconds: LandscapeRunSeconds | None = None
    """How long its phases took (`v1-e40-t19`); None only from a result built by hand."""
    summaries: SummaryRun | None = field(default=None, repr=False)
    """What the position summaries came to (`v1-e32-t70`); None when the run was wired without the stage."""
    card_roles: RoleRun | None = field(default=None, repr=False)
    """What the roles of cards came to (`v1-e32-t76`); None when the run was wired without the stage."""

    @property
    def model_calls(self) -> int:
        return self.classification.counts.model_calls


def report_key(caselist: str, snapshot: date, name: str) -> str:
    """`reports/landscape/<caselist>/<snapshot>/<name>`: the bundle file's key in the bucket."""
    return validate_object_key(f"{REPORTS_PREFIX}/{caselist}/{snapshot.isoformat()}/{name}")


ClassifierFactory = Callable[[ClassificationStore], PositionClassifier]
"""Builds the classifier over the store a run may write: the cache, or a dry run's read-only view."""

ModelStageFactory = Callable[[LandscapeModelMode, int], ModelClassificationStage]
"""Builds the model stage for a `replay` or `live` run, asking about at most the given number of cards."""


class LandscapeRunService:
    """One caselist's landscape report: resolve, classify, build, scan, write and publish."""

    def __init__(
        self,
        *,
        taxonomies: TaxonomyRepository,
        config_dir: Path,
        parsed_store: ParsedStore,
        local: LocalEvidence,
        suppression: SuppressionList,
        classifications: ClassificationStore,
        objects: EvidenceObjectStore,
        run_log: SyncRunLog | None,
        reports_dir: Path,
        acceptances: ScanAcceptanceLog,
        today: Callable[[], date],
        bucket: Callable[[], EvidenceObjectStore] | None = None,
        aff_assignments: AffAssignmentsFromReading | None = None,
        analytic_texts: AnalyticTextsFromReading | None = None,
        classifier: ClassifierFactory | None = None,
        model_stage: ModelStageFactory | None = None,
        stale_after_days: int = DEFAULT_STALE_AFTER_DAYS,
        review_threshold: float = DEFAULT_REVIEW_THRESHOLD,
        max_model_items: int = DEFAULT_MAX_MODEL_ITEMS,
        backfile_caselists: Sequence[str] = (),
        parser_version: str | None = None,
        queue_order: ReviewQueueOrdering | None = None,
        page_budget: int | None = None,
        summaries: PositionSummaryStage | None = None,
        card_roles: CardRoleStage | None = None,
        timer: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._taxonomies = taxonomies
        # Never classified, never a per-school view (data-use policy 1.17, `v1-e34-t34`).
        self._backfiles = tuple(backfile_caselists)
        self._config_dir = config_dir
        self._parsed = parsed_store
        self._local = local
        self._suppression = suppression
        self._classifications = classifications
        self._objects = objects
        self._run_log = run_log
        self._reports_dir = reports_dir
        self._acceptances = acceptances
        self._today = today
        self._bucket = bucket
        self._aff = aff_assignments
        self._texts = analytic_texts
        self._classifier = classifier
        self._model_stage = model_stage
        self._stale_after_days = stale_after_days
        self._threshold = review_threshold
        self._max_model_items = max_model_items
        self._parser_version = parser_version
        self._queue_order = queue_order
        # ADR-0019's budget unless a test asks for another: the check names pages against it.
        self._page_budget = page_budget
        self._summaries = summaries
        self._card_roles = card_roles
        self._timer = timer

    def _classifier_for(self, store: ClassificationStore, request: LandscapeRunRequest) -> PositionClassifier:
        """The classifier for `request`: stage one alone under `none`, with the model stage otherwise."""
        if self._classifier is not None:
            return self._classifier(store)
        stage: ModelClassificationStage | None = None
        if request.model_mode is not LandscapeModelMode.NONE:
            if self._model_stage is None:
                raise LandscapeRequestRefused(
                    f"--model-mode {request.model_mode.value} needs a model stage, and this run was built "
                    "without one; use --model-mode none"
                )
            stage = self._model_stage(request.model_mode, self._allowed(request))
            if request.dry_run:
                stage = stage.planning()
        return PositionClassificationService(
            taxonomies=self._taxonomies,
            store=store,
            review_threshold=self._threshold,
            model_stage=stage,
            queue_order=self._queue_order,
        )

    def _allowed(self, request: LandscapeRunRequest) -> int:
        """The cards a run may ask the model about: none under `none`, else the request's or the service's."""
        if request.model_mode is LandscapeModelMode.NONE:
            return 0
        return self._max_model_items if request.max_model_items is None else request.max_model_items

    async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult:
        refuse_a_landscape(request.caselist, self._backfiles)
        if request.position_summaries is SummaryMode.LIVE:
            if self._summaries is None:
                raise LandscapeRequestRefused("this run was built with no stage of position summaries")
            self._summaries.refuse_unless_accepted()
        if request.card_roles is RoleMode.LIVE and self._card_roles is None:
            raise LandscapeRequestRefused("this run was built with no stage of card roles")
        snapshot = await self._snapshot(request.caselist, request.snapshot)
        if self._parser_version is not None:
            await self._refuse_another_parser_version(request.caselist, self._parser_version)
        resolved = self._taxonomies.resolve(request.caselist, snapshot)
        topics_file = str(self._config_dir / "topics.yaml")
        if resolved is None:
            raise NoTopicMapping(
                f"{topics_file} puts {request.caselist} on {snapshot.isoformat()} on no topic; add a range "
                "for it to a topic's caselists",
                file_to_edit=topics_file,
                snapshot=snapshot,
            )
        if resolved.taxonomy is None:
            raise NoTopicMapping(
                f"{request.caselist} on {snapshot.isoformat()} is on {resolved.topic.id}, which has no "
                f"taxonomy yet; give it a taxonomy_version in {topics_file} and a file in "
                f"{self._config_dir / 'taxonomies'}",
                file_to_edit=topics_file,
                snapshot=snapshot,
                topic_id=resolved.topic.id,
            )
        taxonomy = resolved.taxonomy
        if request.card_roles is RoleMode.LIVE and self._card_roles is not None:
            self._card_roles.refuse_unless_accepted(taxonomy.event)
        reading = await read_seed_sources(
            store=self._parsed,
            local=self._local,
            suppression=self._suppression,
            topic=resolved.topic,
            caselist=request.caselist,
            through=snapshot,
            topic_map=self._taxonomies.topic_map(),
        )
        if not reading.sources:
            raise NothingToReport(
                f"the parsed store holds no source of {request.caselist} on {resolved.topic.id} through "
                f"{snapshot.isoformat()}; parse the caselist first (`caselist parse`)"
            )
        store = _ReadOnlyClassifications(self._classifications) if request.dry_run else self._classifications
        started = self._timer()
        classified = await self._classifier_for(store, request).classify(reading)
        placement = self._timer() - started
        if request.dry_run:
            # The read-only view dropped the cache write, so the counts must not report one.
            classified = dataclasses.replace(
                classified, counts=dataclasses.replace(classified.counts, cache_written=False)
            )
        counts = classified.counts
        if counts.model_interrupted_by is not None:
            raise ModelStageInterrupted(
                counts.model_interrupted_by,
                sent=counts.model_items,
                unanswered=counts.model_candidates - counts.model_items,
            ) from counts.model_interrupted_by
        allowed = self._allowed(request)
        if counts.model_items > allowed or (counts.model_held_back and not request.dry_run):
            raise ModelBudgetExceeded(counts.model_items, allowed, counts.model_held_back)
        # The two text caches are written in a dry run too, and nothing else is (`v1-e32-t30`).
        started = self._timer()
        affs = (
            await self._aff.assignments(
                reading=reading,
                through=snapshot,
                classifications=classified.classifications,
                taxonomy=taxonomy,
                writes=True,
            )
            if self._aff is not None
            else AffAssignmentsForReport(assignments=())
        )
        assignments = affs.assignments
        overrides = self._taxonomies.overrides(resolved.topic.id)
        mechanisms = self._taxonomies.plan_mechanism_words(resolved.topic.id)
        texts = (
            await self._texts.report_inputs(
                reading=reading,
                taxonomy=taxonomy,
                overrides=overrides,
                actors=self._taxonomies.cp_text_actors(resolved.topic.id),
                writes=True,
            )
            if self._texts is not None
            else None
        )
        text_caches = self._timer() - started if self._aff is not None or self._texts is not None else None
        staleness = await LandscapeStalenessCheck(
            objects=self._objects, run_log=self._run_log, stale_after_days=self._stale_after_days
        ).check(request.caselist, report_date=self._today())
        snapshot_topics = await self._snapshot_topics(request.caselist, snapshot)
        late = await self._late_disclosures(request.caselist, snapshot, reading.version)
        topic_range = _topic_range(resolved.topic, request.caselist, snapshot)
        cards = landscape_cards(
            reading.sources,
            await self._parsed.read_occurrences(request.caselist, reading.version) or (),
            reading.caselist_names,
        )
        counting = (
            LandscapeReportService(review_threshold=self._threshold)
            if request.top_cards is None
            else LandscapeReportService(review_threshold=self._threshold, top_cards=request.top_cards)
        )
        inputs = LandscapeReportInputs(
            caselist=request.caselist,
            through=snapshot,
            taxonomy=taxonomy,
            overrides=overrides,
            parser_version=parse_version_directory(reading.version)[0],
            classifications=classified.classifications,
            disclosures=reading.disclosures,
            cards=cards,
            aff_assignments=assignments,
            analytic_texts=texts.inputs if texts is not None else None,
            kritikal_affs=affs.kritikal,
            transition_plans=affs.transition,
            snapshot_topics=snapshot_topics,
            topic_range=topic_range,
            tournament_entry_snapshots=reading.tournament_entry_snapshots,
            late_disclosures=late,
            other_topic_files=reading.other_topic_files,
        )
        bundle = counting.bundle(inputs, staleness)
        # The summaries read what teams labelled alone: a sorted role would reach them without its mark.
        labelled_report = bundle.report
        card_roles: RoleRun | None = None
        if self._card_roles is not None:
            card_roles = await self._card_roles.run(
                request.card_roles,
                caselist=request.caselist,
                snapshot=snapshot,
                reading=reading,
                taxonomy=taxonomy,
                copies=bundle.card_copies,
                dry_run=request.dry_run,
            )
            if card_roles.sorted_roles is not None:
                bundle = counting.bundle(
                    dataclasses.replace(inputs, sorted_roles=card_roles.sorted_roles), staleness
                )
        summaries: SummaryRun | None = None
        if self._summaries is not None:
            summaries = await self._summaries.run(
                request.position_summaries,
                caselist=request.caselist,
                reading=reading,
                taxonomy=taxonomy,
                report=labelled_report,
                dry_run=request.dry_run,
            )
            if summaries.lines:
                # schools.md alone holds them (`v1-e32-t70`); without any, the bundle is as it was built.
                page = render_schools_markdown(bundle.schools, bundle.report, summaries.lines)
                bundle.files[SCHOOL_VIEW_FILE] = with_stale_banner(page, staleness)
        # The pages the pilot will cut from the bundle, as it will send them (`v1-e32-t57`): any over
        # ADR-0019's budget is named, in a dry run and a publish alike, and refuses nothing.
        pages = measure_landscape_pages(
            bundle.files[REPORT_FILE],
            bundle.files[SCHOOL_VIEW_FILE],
            request.caselist,
            budget=PAGE_BUDGET if self._page_budget is None else self._page_budget,
        )
        scanned = scan_bundle(bundle.files, reading.disclosures, school_view_files=SCHOOL_VIEW_FILES)
        pending = pending_hits(scanned.hits, self._acceptances.accepted(request.caselist))
        scan = ScanResult(
            hits=scanned.hits, pending=pending, digest=hits_digest(pending), exempted=scanned.exempted
        )
        directory = request.out or self._reports_dir / request.caselist / snapshot.isoformat()
        contents = {name: bundle.files[name].encode("utf-8") for name in BUNDLE_FILES}
        if not request.dry_run:
            _write_bundle(directory, contents)
        publish: PublishOutcome | None = None
        publishing: float | None = None
        if request.publish:
            started = self._timer()
            publish, scan = await self._publish(request, snapshot, directory, contents, scan)
            publishing = self._timer() - started
        elif request.dry_run:
            publish = PublishOutcome(planned=_plan(request.caselist, snapshot, contents, None))
        return LandscapeRunResult(
            caselist=request.caselist,
            snapshot=snapshot,
            report_date=staleness.report_date,
            topic_id=resolved.topic.id,
            taxonomy_version=taxonomy.taxonomy_version,
            overrides_digest=overrides_digest(overrides),
            parsed_version=reading.version,
            model_mode=request.model_mode,
            dry_run=request.dry_run,
            classification=classified,
            report=bundle.report,
            trends=bundle.trends,
            schools=bundle.schools,
            staleness=staleness,
            aff_assignments=len(assignments),
            directory=directory,
            files=tuple(directory / name for name in BUNDLE_FILES),
            written=not request.dry_run,
            scan=scan,
            publish=publish,
            analytic_texts=texts,
            plan_texts=affs.plan_texts,
            taxonomy=taxonomy,
            overrides=overrides,
            plan_mechanism_words=mechanisms.words if mechanisms is not None else (),
            cards=cards,
            bundle_files={name: bundle.files[name] for name in BUNDLE_FILES},
            pages=pages,
            seconds=LandscapeRunSeconds(placement=placement, text_caches=text_caches, publish=publishing),
            summaries=summaries,
            card_roles=card_roles,
        )

    async def _late_disclosures(self, caselist: str, snapshot: date, version: str) -> LateDisclosures | None:
        """The snapshot's late disclosures for the report's line, counted as the script counts them
        (`v1-e32-t51`); None when its range has no earlier topic of the caselist."""
        topics = self._taxonomies.topic_map()
        if topics.late_cut(caselist, snapshot) is None:
            return None
        counted = await count_late_disclosures(
            store=self._parsed,
            local=self._local,
            suppression=self._suppression,
            topic_map=topics,
            caselist=caselist,
            snapshot=snapshot,
            version=version,
        )
        return counted.for_the_report()

    async def _snapshot(self, caselist: str, asked: date | None) -> date:
        known = await self._known_caselists()
        if caselist not in known:
            raise UnknownCaselist(
                f"no weekly manifest of {caselist!r} is in this machine's evidence store; known caselists: "
                f"{', '.join(known) or 'none'}",
                known=known,
            )
        snapshots = await self._weekly_snapshots(caselist)
        if asked is None:
            return snapshots[-1]
        if asked not in snapshots:
            shown = [one.isoformat() for one in snapshots]
            raise UnknownSnapshot(
                f"{caselist} has no weekly snapshot of {asked.isoformat()}; "
                f"known snapshots: {', '.join(shown)}",
                known=shown,
            )
        return asked

    async def _refuse_another_parser_version(self, caselist: str, parser_version: str) -> None:
        """The store's newest parsed directory of `caselist` is of `parser_version`, or the run stops here.

        Without it a copy restored by this build, which holds no parsed directory until `caselist parse`
        writes one, or a copy an older build parsed, would be read at another parser's cards.
        """
        versions = await self._parsed.version_directories(caselist)
        newest = parse_version_directory(versions[-1])[0] if versions else None
        if newest == parser_version:
            return
        raise ParsedVersionNotInStore(
            f"the restored copy's newest parsed directory of {caselist} is {newest or 'none'}, not this "
            f"build's parser version {parser_version}; parse the copy first with this build (`caselist "
            f"parse --caselist {caselist}`, the copy as its data directory, never --publish), as "
            f"{LANDSCAPE_RUNBOOK} says",
            known=versions,
        )

    async def _snapshot_topics(self, caselist: str, through: date) -> dict[date, str]:
        """Each weekly snapshot of `caselist` through `through`, with the topic `topics.yaml` puts it on.

        A snapshot no range covers is left out: it holds no disclosure the report counts.
        """
        topics: dict[date, str] = {}
        for snapshot in await self._weekly_snapshots(caselist):
            if snapshot > through:
                continue
            resolved = self._taxonomies.resolve(caselist, snapshot)
            if resolved is not None:
                topics[snapshot] = resolved.topic.id
        return topics

    async def _known_caselists(self) -> tuple[str, ...]:
        """The caselists with at least one weekly manifest on this machine, by name."""
        candidates = {
            parts[1]
            for info in await self._objects.list_objects("manifests/")
            if len(parts := info.key.split("/")) == 3 and not parts[1].startswith("_")
        }
        known: list[str] = []
        for name in sorted(candidates):
            try:
                prefix = manifest_prefix(name)
            except ValueError:
                continue
            listed = await self._objects.list_objects(prefix)
            if any(snapshot_of_manifest_key(name, info.key) is not None for info in listed):
                known.append(name)
        return tuple(known)

    async def _weekly_snapshots(self, caselist: str) -> list[date]:
        found: set[date] = set()
        for info in await self._objects.list_objects(manifest_prefix(caselist)):
            named = snapshot_of_manifest_key(caselist, info.key)
            if named is None:
                continue
            try:
                found.add(date.fromisoformat(named))
            except ValueError:
                continue
        return sorted(found)

    async def _publish(
        self,
        request: LandscapeRunRequest,
        snapshot: date,
        directory: Path,
        contents: dict[str, bytes],
        scan: ScanResult,
    ) -> tuple[PublishOutcome, ScanResult]:
        if self._bucket is None:
            raise DomainError("this run was given no bucket to publish to")
        bucket = self._bucket()
        recorded: dict[str, str | None] = {}
        for name in BUNDLE_FILES:
            key = report_key(request.caselist, snapshot, name)
            try:
                recorded[key] = (await bucket.head(key)).sha256
            except NotFound:
                continue
        planned = _plan(request.caselist, snapshot, contents, recorded)
        refused = _refusal(scan, request.accept_scan_hits)
        if refused is not None or request.dry_run:
            return PublishOutcome(planned=planned, refused=refused), scan
        if scan.pending:
            log = self._acceptances.record(
                ScanAcceptance(
                    caselist=request.caselist,
                    snapshot=snapshot,
                    accepted_on=self._today(),
                    digest=scan.digest,
                    hits=scan.pending,
                )
            )
            scan = dataclasses.replace(scan, accepted_now=True, acceptance_log=str(log))
        uploaded: list[str] = []
        for one in planned:
            if one.action is not PublishAction.UPLOAD:
                continue
            stored = await bucket.put_file(one.key, directory / one.name)
            if stored.sha256 is not None and stored.sha256 != one.sha256:
                raise PublishedObjectMismatch(
                    f"the bucket recorded {stored.sha256[:12]} for {one.key}, not {one.sha256[:12]}"
                )
            uploaded.append(one.key)
        return PublishOutcome(planned=planned, uploaded=tuple(uploaded)), scan


def _refusal(scan: ScanResult, accepted: str | None) -> PublishRefusal | None:
    """Whether the scan lets a publish go ahead: every hit accepted before, or now by this digest."""
    if not scan.pending:
        return None
    if accepted is None or any(hit.never_accepted for hit in scan.pending):
        return PublishRefusal.SCAN_HITS_NOT_ACCEPTED
    if accepted.strip().lower() != scan.digest:
        return PublishRefusal.SCAN_DIGEST_STALE
    return None


def _plan(
    caselist: str, snapshot: date, contents: dict[str, bytes], recorded: dict[str, str | None] | None
) -> tuple[PlannedUpload, ...]:
    """Each bundle file's key and digest, and whether it must go up; None `recorded`: bucket not asked.

    A file goes up unless the bucket recorded this very digest for its key: an object with no
    recorded digest is read as changed, as `store sync` reads one.
    """
    planned: list[PlannedUpload] = []
    for name in BUNDLE_FILES:
        key = report_key(caselist, snapshot, name)
        digest = hashlib.sha256(contents[name]).hexdigest()
        action: PublishAction | None = None
        if recorded is not None:
            action = PublishAction.UNCHANGED if recorded.get(key) == digest else PublishAction.UPLOAD
        planned.append(
            PlannedUpload(name=name, key=key, sha256=digest, size=len(contents[name]), action=action)
        )
    return tuple(planned)


def _write_bundle(directory: Path, contents: dict[str, bytes]) -> None:
    """Each file to a second name beside it, then renamed over it, so no reader sees half a file."""
    directory.mkdir(parents=True, exist_ok=True)
    for name, body in contents.items():
        target = directory / name
        incoming = directory / f".{name}.incoming"
        with incoming.open("wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(incoming, target)


class _ReadOnlyClassifications:
    """A dry run's view of the cache: read as it is, and nothing written to it or to the queue."""

    def __init__(self, inner: ClassificationStore) -> None:
        self._inner = inner

    async def read(self, caselist: str) -> tuple[CachedClassification, ...]:
        return await self._inner.read(caselist)

    async def replace(self, caselist: str, entries: Sequence[CachedClassification]) -> None:
        return None

    async def write_review_queue(
        self, caselist: str, topic_id: str, rows: Sequence[ReviewRow], *, suggestions: bool = False
    ) -> str:
        return DRY_RUN_QUEUE_LOCATION

    async def write_placements(self, caselist: str, topic_id: str, rows: Sequence[PlacementRow]) -> str:
        return DRY_RUN_PLACEMENTS_LOCATION


def _topic_range(topic: Topic, caselist: str, snapshot: date) -> tuple[date, date] | None:
    """The topic's range of `caselist` covering `snapshot`; for a snapshot only a tournament entry puts on
    the topic (`v1-e32-t06`), the first range the topic has in the caselist after it; else None."""
    covering = topic.range_covering(caselist, snapshot)
    if covering is None:
        covering = min(
            (one for one in topic.caselists if one.caselist == caselist and one.effective_from > snapshot),
            key=lambda one: one.effective_from,
            default=None,
        )
    return (covering.effective_from, covering.effective_to) if covering is not None else None
