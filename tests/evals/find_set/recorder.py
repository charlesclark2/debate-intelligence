"""Reads and searches the test set's sentences as `find` does, and keeps every source's whole answer
(v1-e43-t01). The only part of the test set that calls a model or a source; the operator runs it.

For each sentence not saved yet, over a container of its own, as one `find` is:

1. `find`'s reader reads the sentence. The reading is saved at once, so a later paste never pays for it again.
2. `find`'s search asks every source the topic has, and stops there: no page is opened and nothing is cut.
3. Each call that failed is asked again up to :data:`MORE_TRIES` times, spaced out, waiting as long as the
   source said, up to :data:`LONGEST_WAIT_SECONDS`. The search as it ran is kept beside the new answers.
4. The replay must give the order the search gave, and then the search is saved.

**What it spends** is the reading alone. The runs' ids are kept in the private folder before the first call
and priced from the usage log, so :data:`MOST_USD` holds for the whole set however often it is run.

The search is stored in a throwaway database inside the private folder, never in the dev store.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import tempfile
from collections.abc import Awaitable, Callable, Coroutine, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, Final, cast
from zoneinfo import ZoneInfo

from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.saved_search import (
    AskedAgain,
    SavedReading,
    SavedSearch,
    Version,
    ranking_config,
    replayed,
    search_name,
)
from tests.evals.find_set.split import Sentence
from tests.evals.find_set.stopping import Stop

from debate_cli.container import ServiceContainer
from debate_cli.options.budget import with_max_cost
from debate_core.application.budget import UnreadableUsageLog
from debate_core.application.claim_reading import ClaimReading
from debate_core.application.federated_search import FanOutStage
from debate_core.application.federated_search_types import SearchOutcome, SearchRequest, SearchState
from debate_core.application.settings import Settings
from debate_core.domain.discovery import ProviderHealth, ProviderOutcome
from debate_core.integrations.local import SqliteDatabase
from debate_core.integrations.models.usage import UsageLog

__all__ = [
    "LONGEST_WAIT_SECONDS",
    "MORE_TRIES",
    "MOST_USD",
    "Recorder",
    "refuse_to_start",
    "spent_usd",
]

MOST_USD: Final = 0.25
"""The most the whole set's readings may cost, every run counted (the PM's ruling)."""
MORE_TRIES: Final = 3
SPACED_SECONDS: Final = (5.0, 15.0, 30.0)
"""The least wait before each further try."""
LONGEST_WAIT_SECONDS: Final = 60.0
BETWEEN_SENTENCES_SECONDS: Final = 5.0
NEEDED_SOURCE: Final = "openalex"
"""A sentence this source never answered is not saved: it gave 71 of 100 top results in the saved finds."""

SPEND_FILE: Final = "spend.json"
CHICAGO: Final = ZoneInfo("America/Chicago")
_FAILED: Final = frozenset(ProviderOutcome) - {ProviderOutcome.OK, ProviderOutcome.NOT_CONFIGURED}

type Runner = Callable[[Coroutine[Any, Any, Any]], Any]
type Sleep = Callable[[float], Awaitable[None]]


def refuse_to_start(now: datetime, environ: Mapping[str, str]) -> None:
    """Refuse a Wednesday in Chicago and any `DEBATE_` variable, which could change what is asked or spent."""
    if now.astimezone(CHICAGO).weekday() == 2:
        raise Stop("it is Wednesday in Chicago, the cloud run's day; record on another day")
    names = sorted(name for name in environ if name.startswith("DEBATE_"))
    if names:
        raise Stop(f"unset {', '.join(names)} first; the recording reads the dev settings alone")


def spent_usd(folder: PrivateFolder, log: UsageLog) -> float:
    """What the set's runs have spent so far, from the usage log's own records of them."""
    runs = {row["run_id"]: date.fromisoformat(row["day"]) for row in _runs(folder)}
    days = {day + timedelta(days=step) for day in runs.values() for step in (-1, 0, 1)}
    total = 0.0
    try:
        records = [record for day in sorted(days) for record in log.read(day) if record.run_id in runs]
    except UnreadableUsageLog:
        raise Stop("the usage log can't be read, so what the set has cost is not known") from None
    for record in records:
        if record.estimated_cost_usd is None:
            raise Stop("a call of the set's has no price, so what the set has cost is not known")
        total += record.estimated_cost_usd
    return total


def _runs(folder: PrivateFolder) -> list[dict[str, str]]:
    document = folder.read_json(SPEND_FILE)
    return [] if document is None else cast(list[dict[str, str]], document["runs"])


@dataclass(slots=True)
class Recorder:
    """Records the sentences it is given, one after another."""

    folder: PrivateFolder
    repository: Path
    settings: Settings
    max_usd: float = MOST_USD
    container: Callable[[Callable[[], Settings]], ServiceContainer] = field(
        default=lambda loader: ServiceContainer(settings_loader=loader)
    )
    run: Runner = asyncio.run
    sleep: Sleep = asyncio.sleep
    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    environ: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    say: Callable[[str], None] = print

    def record(self, sentences: Sequence[Sentence], *, commit: str) -> list[int]:
        """Record every sentence not saved yet; the numbers still to do."""
        if not 0 < self.max_usd <= MOST_USD:
            raise Stop(f"the whole set may cost at most ${MOST_USD:.2f}")
        if self.folder.read_bytes("pool.json") is not None:
            raise Stop("the grading page is built, so nothing is searched again")
        for left_by_a_kill in self.folder.path.glob(".store-*"):
            shutil.rmtree(left_by_a_kill)
        self.check_sources(sentences)
        waiting = [one for one in sentences if self.folder.read_bytes(search_name(one.number)) is None]
        left: list[int] = []
        for place, sentence in enumerate(waiting):
            refuse_to_start(self.now(), self.environ)
            if place:
                self.run(self._pause())
            if not self._record_one(sentence, commit):
                left.append(sentence.number)
        return left

    def check_sources(self, sentences: Sequence[Sentence]) -> dict[str, tuple[str, ...]]:
        """The sources each topic asks, refusing a run any enabled one would miss for want of a key or a
        catalog. Asks nobody anything."""
        asked: dict[str, tuple[str, ...]] = {}
        services = self.container(lambda: self.settings)
        with self._throwaway_store() as database:
            services.override("database", database)
            fan_out = _fan_out(services)
            for topic in dict.fromkeys(one.topic_id for one in sentences):
                request = SearchRequest(query="sources", topic_id=topic)
                unbuilt = fan_out.unbuilt(request)
                if unbuilt:
                    raise Stop(
                        f"{', '.join(unbuilt)} can't be asked on {topic}: a key or a catalog is missing"
                    )
                asked[topic] = fan_out.selection(request)
        return asked

    @contextmanager
    def _throwaway_store(self) -> Iterator[SqliteDatabase]:
        with (
            tempfile.TemporaryDirectory(dir=self.folder.path, prefix=".store-") as store,
            SqliteDatabase.open(Path(store)) as database,
        ):
            yield database

    async def _pause(self) -> None:
        await self.sleep(BETWEEN_SENTENCES_SECONDS)

    def _record_one(self, sentence: Sentence, commit: str) -> bool:
        with self._throwaway_store() as database:
            services = self.container(lambda: self._capped())
            services.override("database", database)
            reading = self._reading(services, sentence)
            outcome, again = self.run(self._search(services, sentence, reading))
        config, digest = ranking_config(self.repository)
        saved = SavedSearch(
            number=sentence.number,
            event=sentence.event,
            topic_id=sentence.topic_id,
            sentence=" ".join(sentence.text.split()),
            reading=reading,
            created_at=outcome.search.created_at,
            filters=outcome.search.filters,
            statuses=outcome.provider_statuses,
            asked_together=tuple(sorted(outcome.asked_together)),
            asked_again=again,
            commit=commit,
            ranking_sha256=digest,
        )
        live = tuple(ranked.candidate.url for ranked in outcome.ranked_candidates)
        replay = replayed(saved, config, Version.AS_IT_RAN)
        if tuple(replay.articles[key].url for key in replay.today) != live:
            raise Stop(f"sentence {sentence.number}'s replay does not give the search's own order")
        missing = saved.missing()
        named = ", ".join(f"{name} {count}" for name, count in sorted(missing.items())) or "none"
        if NEEDED_SOURCE in missing:
            self.say(f"sentence {sentence.number}: {NEEDED_SOURCE} did not answer; not saved, run again")
            return False
        self.folder.write_bytes(search_name(sentence.number), saved.model_dump_json(indent=1).encode())
        self.say(
            f"sentence {sentence.number}: saved; {len(reading.queries)} queries, "
            f"{len(saved.statuses)} calls, {len(again)} asked again, calls still missing: {named}"
        )
        return True

    def _capped(self) -> Settings:
        """The settings with what is left of the set's money as this run's limit."""
        log = UsageLog.for_data_dir(self.settings.storage.data_dir)
        return with_max_cost(self.settings, max(self.max_usd - spent_usd(self.folder, log), 0.0))

    def _reading(self, services: ServiceContainer, sentence: Sentence) -> SavedReading:
        """The sentence's reading: the kept one, or the model's, paid for once."""
        name = f"readings/{sentence.number:02d}.json"
        kept = self.folder.read_json(name)
        if kept is not None:
            return SavedReading.model_validate(kept)
        if services.settings.models.budget_usd_per_run == 0.0:
            raise Stop(f"the set has spent its ${self.max_usd:.2f}; nothing more was asked")
        day = self.now().astimezone().date().isoformat()
        run = {"run_id": services.budget_run().run_id, "day": day}
        self.folder.write_json(SPEND_FILE, {"runs": [*_runs(self.folder), run]})
        read = services.claim_reader().read(sentence.text, topic_id=sentence.topic_id)
        reading: ClaimReading = self.run(read)
        if reading.fell_open or reading.model is None:
            code = (reading.warning or "").rpartition("(")[2].rstrip(")")
            why = code if code.replace("_", "").isupper() else "no reason given"
            raise Stop(f"the model did not read sentence {sentence.number} ({why}); it was not searched")
        saved = SavedReading(
            queries=reading.queries,
            argument=reading.argument,
            need=reading.need,
            prompt=f"{reading.model.prompt_id}@{reading.model.prompt_version}",
            model_id=reading.model.model_id,
        )
        self.folder.write_json(name, saved.model_dump(mode="json"))
        return saved

    async def _search(
        self, services: ServiceContainer, sentence: Sentence, reading: SavedReading
    ) -> tuple[SearchOutcome, tuple[AskedAgain, ...]]:
        """The search `find` makes, then its failed calls asked again, over the same sources."""
        request = SearchRequest(
            query=" ".join(sentence.text.split()), queries=reading.queries, topic_id=sentence.topic_id
        )
        async with services.federated_search(model_expansion=False) as searching:
            outcome = await searching.service.search(request)
            fan_out = cast(FanOutStage, searching.service.pipeline.fan_out)
            providers = services.discovery_providers()
            failed: dict[str, list[int]] = {}
            for place, status in enumerate(outcome.provider_statuses):
                if status.outcome in _FAILED:
                    failed.setdefault(status.provider, []).append(place)
            async with asyncio.TaskGroup() as group:
                tasks = [
                    group.create_task(
                        self._ask_again(fan_out, providers.health, request, outcome, name, places)
                    )
                    for name, places in failed.items()
                ]
            again = [one for task in tasks for one in task.result()]
        return outcome, tuple(sorted(again, key=lambda one: one.place))

    async def _ask_again(
        self,
        fan_out: FanOutStage,
        health: Callable[[], Sequence[ProviderHealth]],
        request: SearchRequest,
        outcome: SearchOutcome,
        name: str,
        places: Sequence[int],
    ) -> list[AskedAgain]:
        """One source's failed calls, up to three more times: together if the search asked them together."""
        latest = {place: outcome.provider_statuses[place] for place in places}
        tries: dict[int, list[ProviderOutcome]] = {place: [] for place in places}
        for spaced in SPACED_SECONDS[:MORE_TRIES]:
            still = [place for place in places if latest[place].outcome in _FAILED]
            if not still:
                break
            await self.sleep(max(spaced, min(self._held_seconds(health(), name), LONGEST_WAIT_SECONDS)))
            groups = [still] if name in outcome.asked_together else [[place] for place in still]
            for group in groups:
                queries = tuple(latest[place].query.query for place in group)
                asked = SearchRequest(
                    query=request.query, queries=queries, topic_id=request.topic_id, providers=(name,)
                )
                state = await fan_out.run(SearchState.start(outcome.search.search_id, asked))
                for place, status in zip(group, state.provider_statuses, strict=True):
                    latest[place] = status
                    tries[place].append(status.outcome)
        return [AskedAgain(place=place, tries=tuple(tries[place]), status=latest[place]) for place in places]

    def _held_seconds(self, health: Sequence[ProviderHealth], name: str) -> float:
        """How long the source asked to be left alone, or its breaker stays open, from now."""
        ends = [
            end
            for one in health
            if one.provider == name
            for end in (one.rate_limited_until, one.open_until)
            if end is not None
        ]
        return max(((end - self.now()).total_seconds() for end in ends), default=0.0)


def _fan_out(services: ServiceContainer) -> FanOutStage:
    return cast(FanOutStage, services.federated_search(model_expansion=False).service.pipeline.fan_out)
