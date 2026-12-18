"""The weekly run's landscape stage: each caselist's report, placed with no model, published (`v1-e40-t19`).

`caselist pull` hands :class:`WeeklyLandscapeStage` the caselists it parsed to the end in this run.
For each, in turn:

1. **Restore** the caselist's landscape state from the run's bucket into the run's data directory
   (:class:`~debate_core.application.caselist.landscape_state.LandscapeBucketState`): the
   classification cache and the scan acceptances. A bucket never seeded skips every caselist, with
   the seed command as its reason: an empty cache would place again every card the Mac's holds.
2. **Fetch the raw sources** the volume lacks (:func:`fetch_raw_sources`): every live, parsable source
   of the caselist its manifests name. A cloud run's parse fetched only what it parsed, and a report
   reads raw bytes on every run, for the quoted texts and the text caches it fills again on each
   volume (`v1-e32-t30`'s ruling keeps those caches out of the bucket).
3. **Report** with `landscape report`'s own use case
   (:class:`~debate_core.application.landscape_run.LandscapeRunService`), for the newest snapshot,
   publishing, under :attr:`~debate_core.application.landscape_run.LandscapeModelMode.NONE`: the
   deterministic matcher, the coach's overrides and the review queue, and no model. The composition
   root builds the run with no model stage at all, so a request for one is refused, not answered.
   The cache makes it classify-once: a key already cached is not placed again.
4. **Publish or hold.** The run publishes only when every scan hit is accepted. Nobody reads a hit in
   an unattended run, so one no acceptance covers holds the publish: the report says how many, never
   a hit, and the run's alert names the runbook (the PM's ruling of 2026-11-25, 4).
5. **Save** the state back, the review queue and placements listing with it, by the cache's guard.

Each caselist's details keep, besides its counts, the **seconds** of its phases: the raw-source fetch,
the text-cache refill, the placement and the publish or hold, and its total from restore to save (the
PM's ruling of 2026-12-03). Every cloud run starts on a fresh volume, so every week refills the text
caches (ruling 2 (a)): a week is that refill, the fetch, and the placement of the week's new keys. A
cold run, after a taxonomy move or a cache purge, shows as `misses` near `lookups`, with its time.

A caselist the run cannot report is **skipped with a current reason**: on no topic at its snapshot, on
a topic with no taxonomy yet, with no parsed source on its topic, or a backfile. Every other error is
that caselist's failure, reported and never raised, so one caselist cannot cost another its report,
nor the run its week: the pull's state was saved before this stage began.
"""

from __future__ import annotations

import contextlib
import dataclasses
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Final, Protocol

from debate_core.application.caselist.backfiles import BackfileHasNoLandscape
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.landscape_state import (
    LandscapeBucketState,
    LandscapeStateNotSeeded,
    RestoredLandscapeState,
    SavedLandscapeState,
)
from debate_core.application.caselist.parse_sources import (
    EnumeratedSource,
    enumerate_sources,
    live_disclosures,
)
from debate_core.application.caselist.suppression import load_suppression_state
from debate_core.application.caselist_sync import (
    LandscapeCaselistOutcome,
    LandscapeCaselistReport,
    LandscapeStageResult,
)
from debate_core.application.errors import DomainError
from debate_core.application.landscape_restored_copy import LANDSCAPE_RUNBOOK
from debate_core.application.landscape_run import (
    LandscapeModelMode,
    LandscapeRunRequest,
    LandscapeRunResult,
    NothingToReport,
    NoTopicMapping,
    PublishRefusal,
)
from debate_core.application.ports.suppression import SuppressionList

__all__ = [
    "LANDSCAPE_NEEDS_BUCKET_MODE",
    "LANDSCAPE_TURNED_OFF",
    "NO_LANDSCAPE_CONFIGURATION",
    "BucketStateUse",
    "HandReport",
    "LandscapeRunner",
    "WeeklyLandscapeStage",
    "fetch_raw_sources",
    "not_seeded_reason",
]

_DIGEST_SHOWN: Final = 12
"""How much of the overrides digest a reason line shows; the run's details keep it whole."""


class LandscapeRunner(Protocol):
    """`landscape report`'s use case, as the stage calls it."""

    async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult: ...


def not_seeded_reason(caselist: str) -> str:
    return f"{caselist}: {LandscapeStateNotSeeded()}"


class WeeklyLandscapeStage:
    """Implements :class:`~debate_core.application.caselist_sync.LandscapeStage` over one runner and the
    bucket's state."""

    def __init__(
        self,
        *,
        runner: LandscapeRunner,
        state: LandscapeBucketState,
        fetch_sources: Callable[[str], Awaitable[int]] | None = None,
        timer: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._runner = runner
        self._state = state
        self._fetch_sources = fetch_sources
        self._timer = timer

    async def regenerate(self, *, caselists: Sequence[str]) -> LandscapeStageResult:
        if not await self._state.is_seeded():
            reports = tuple(
                LandscapeCaselistReport(
                    caselist=one, outcome=LandscapeCaselistOutcome.SKIPPED, reason=not_seeded_reason(one)
                )
                for one in caselists
            )
            return LandscapeStageResult(caselists=reports)
        reports = tuple([await self._one(caselist) for caselist in caselists])
        written = sum(1 for one in reports if one.outcome is LandscapeCaselistOutcome.PUBLISHED)
        return LandscapeStageResult(reports_written=written, caselists=reports)

    async def _one(self, caselist: str) -> LandscapeCaselistReport:
        started = self._timer()
        report = await self._reported_and_saved(caselist)
        return dataclasses.replace(report, total_seconds=self._timer() - started)

    async def _reported_and_saved(self, caselist: str) -> LandscapeCaselistReport:
        try:
            restored = await self._state.restore(caselist)
        except (DomainError, OSError) as failed:
            return _failed(caselist, failed)
        fetched = 0
        fetching: float | None = None
        if self._fetch_sources is not None:
            started = self._timer()
            try:
                fetched = await self._fetch_sources(caselist)
            except (DomainError, OSError) as failed:
                return await self._saved(
                    dataclasses.replace(_failed(caselist, failed), fetch_seconds=self._timer() - started),
                    restored,
                )
            fetching = self._timer() - started
        report: LandscapeCaselistReport
        try:
            result = await self._runner.run(
                LandscapeRunRequest(caselist=caselist, publish=True, model_mode=LandscapeModelMode.NONE)
            )
        except NoTopicMapping as refused:
            report = _skipped(caselist, _no_topic_reason(caselist, refused))
        except NothingToReport:
            report = _skipped(caselist, f"{caselist}: the parsed store holds no source on its topic yet")
        except BackfileHasNoLandscape:
            report = _skipped(caselist, f"{caselist} is a backfile, which has no landscape report")
        except (DomainError, OSError) as failed:
            report = _failed(caselist, failed)
        else:
            report = _reported(result)
        return await self._saved(
            dataclasses.replace(report, sources_fetched=fetched, fetch_seconds=fetching), restored
        )

    async def _saved(
        self, report: LandscapeCaselistReport, restored: RestoredLandscapeState
    ) -> LandscapeCaselistReport:
        try:
            saved = await self._state.save(report.caselist, restored)
        except (DomainError, OSError) as failed:
            return dataclasses.replace(
                report,
                outcome=LandscapeCaselistOutcome.FAILED,
                failure=failed,
                reason=f"{report.reason}; its landscape state was not saved",
            )
        return _with_saved(report, saved)


async def fetch_raw_sources(
    caselist: str,
    *,
    local: LocalEvidence,
    suppression: SuppressionList,
    fetch: Callable[[str, Sequence[EnumeratedSource]], Awaitable[int]],
) -> int:
    """Fetch every live, parsable source of `caselist` its manifests name and this volume lacks.

    `fetch` is the run's :meth:`~debate_core.application.caselist.run_state.RunState.fetch_sources`, which
    checks each against its digest and fetches only what is missing. A source the suppression list stops
    in every disclosure is never asked for: a removal may have deleted its bytes.
    """
    state = await load_suppression_state(suppression)
    sources = [one for one in await enumerate_sources(local, caselist) if live_disclosures(one, state)]
    return await fetch(caselist, sources)


def _no_topic_reason(caselist: str, refused: NoTopicMapping) -> str:
    when = refused.snapshot.isoformat()
    if refused.topic_id is None:
        return f"{caselist} on {when} is on no topic in topics.yaml"
    return f"{caselist} on {when} is on {refused.topic_id}, which has no taxonomy yet"


def _skipped(caselist: str, reason: str) -> LandscapeCaselistReport:
    return LandscapeCaselistReport(caselist=caselist, outcome=LandscapeCaselistOutcome.SKIPPED, reason=reason)


def _failed(caselist: str, failed: Exception) -> LandscapeCaselistReport:
    return LandscapeCaselistReport(
        caselist=caselist,
        outcome=LandscapeCaselistOutcome.FAILED,
        reason=f"{caselist}: its landscape report failed",
        failure=failed,
    )


def _reported(result: LandscapeRunResult) -> LandscapeCaselistReport:
    counts = result.classification.counts
    publish = result.publish
    held = publish is not None and publish.refused is PublishRefusal.SCAN_HITS_NOT_ACCEPTED
    where = f"{result.caselist} {result.snapshot.isoformat()}"
    placed = (
        f"taxonomy {result.taxonomy_version}, overrides {result.overrides_digest[:_DIGEST_SHOWN]}; "
        f"{counts.misses} of {counts.lookups} key(s) placed, {counts.hits} from the cache"
    )
    if held:
        outcome = LandscapeCaselistOutcome.HELD
        reason = (
            f"{where}: publish held, {len(result.scan.pending)} scan hit(s) no acceptance covers; "
            f"follow {LANDSCAPE_RUNBOOK} ({placed})"
        )
    elif publish is None or publish.refused is not None:
        outcome = LandscapeCaselistOutcome.FAILED
        reason = f"{where}: written and not published ({placed})"
    else:
        outcome = LandscapeCaselistOutcome.PUBLISHED
        reason = (
            f"{where}: published, {len(publish.uploaded)} file(s) uploaded and "
            f"{len(publish.unchanged)} unchanged ({placed})"
        )
    return LandscapeCaselistReport(
        caselist=result.caselist,
        outcome=outcome,
        reason=reason,
        snapshot=result.snapshot,
        topic_id=result.topic_id,
        taxonomy_version=result.taxonomy_version,
        overrides_digest=result.overrides_digest,
        cards=counts.cards,
        lookups=counts.lookups,
        hits=counts.hits,
        misses=counts.misses,
        review_queue_rows=result.classification.review_queue.counts.rows,
        unaccepted_hits=len(result.scan.pending) if held else 0,
        files_uploaded=len(publish.uploaded) if publish is not None else 0,
        files_unchanged=len(publish.unchanged) if publish is not None else 0,
        model_calls=result.model_calls,
        text_caches_seconds=result.seconds.text_caches if result.seconds is not None else None,
        placement_seconds=result.seconds.placement if result.seconds is not None else None,
        publish_seconds=result.seconds.publish if result.seconds is not None else None,
    )


def _with_saved(report: LandscapeCaselistReport, saved: SavedLandscapeState) -> LandscapeCaselistReport:
    reason = report.reason
    if saved.taxonomy_moves:
        reason += (
            f"; taxonomy moved ({', '.join(saved.taxonomy_moves)}), "
            f"{saved.cache_entries_replaced} cache entries replaced"
        )
    return dataclasses.replace(
        report,
        reason=reason,
        cache_entries_restored=saved.cache_entries_restored,
        cache_entries_saved=saved.cache_entries_saved,
        cache_entries_replaced=saved.cache_entries_replaced,
        taxonomy_moves=saved.taxonomy_moves,
    )


# ------------------------------------------------------------------------------------------------
# Why no stage is wired in
# ------------------------------------------------------------------------------------------------

LANDSCAPE_TURNED_OFF: Final = (
    "the landscape stage is turned off (caselist.build_landscape_reports, set by "
    "DEBATE_CASELIST__BUILD_LANDSCAPE_REPORTS in the run's environment)"
)
LANDSCAPE_NEEDS_BUCKET_MODE: Final = (
    "the landscape stage runs only in bucket mode, where the landscape's state is the bucket's; "
    "on this machine `landscape report` makes a report"
)
NO_LANDSCAPE_CONFIGURATION: Final = "this build carries no landscape configuration (config/landscape/)"


# ------------------------------------------------------------------------------------------------
# The hand path: a report from a restored copy, over the bucket's state (the PM's ruling, 6)
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BucketStateUse:
    """What a hand report did with the bucket's landscape state."""

    seeded: bool
    restored: RestoredLandscapeState | None = None
    saved: SavedLandscapeState | None = None


class HandReport:
    """`landscape report --restored-copy` in bucket mode: restore the bucket's state first, save it after.

    So the hand path and the weekly stage keep one cache. A bucket never seeded leaves the data
    directory's state as it is, as before the seed, and saves nothing: only the seed puts this
    machine's state in the bucket. A dry run restores and saves nothing back. A publish saves even
    when the report raised after placing, so what it placed is not placed again; the report's own error
    is the one raised. Built without a state (local mode, or no copy) it is the runner alone.
    """

    def __init__(self, *, runner: LandscapeRunner, state: LandscapeBucketState | None) -> None:
        self._runner = runner
        self._state = state
        self.bucket_state: BucketStateUse | None = None

    async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult:
        if self._state is None:
            return await self._runner.run(request)
        if not await self._state.is_seeded():
            self.bucket_state = BucketStateUse(seeded=False)
            return await self._runner.run(request)
        restored = await self._state.restore(request.caselist)
        self.bucket_state = BucketStateUse(seeded=True, restored=restored)
        try:
            result = await self._runner.run(request)
        except BaseException:
            if not request.dry_run:
                with contextlib.suppress(DomainError, OSError):
                    await self._state.save(request.caselist, restored)
            raise
        if not request.dry_run:
            saved = await self._state.save(request.caselist, restored)
            self.bucket_state = BucketStateUse(seeded=True, restored=restored, saved=saved)
        return result
