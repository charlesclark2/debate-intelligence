"""The one run of `find` over the test set's sentences: today's ranking, cut as `find` cuts it (v1-e43-t02).

It starts from the saved searches, in their completed version, and asks no source and no reader anything. Each
sentence's ranking goes to :func:`~debate_cli.search_auto_cut.cut_and_write`, the code `find` cuts with, over
a container of its own with the dev settings. What is added around it is the web's stop, as the PM ruled: one
card wanted, at most :data:`~debate_core.application.cut_jobs.limits.MAX_ARTICLES_FETCHED` articles asked for,
refused ones counted, and :data:`~debate_core.application.cut_jobs.limits.MAX_ARTICLES_CUT` cut. The web's
clock and a web job's own money limit are not.

**A throwaway store.** The database, the saved pages and the caches are in a folder inside the private one,
which goes when the find ends. Only the usage log is dev's own, so the day's and the month's limits hold and
`usage` counts the run.

**What it spends** is kept in `spend.json` before each call: the find's run id, and the most any call can have
cost whose price never came (a call under way when the command stopped, say). So :data:`MOST_USD` holds over
every paste, and what is not known counts as the most it can be.

**A sentence is finished** once its outcome is written, and is never cut again. One whose find was stopped by
a refused call, by a model that did not answer or by no site answering at all is not finished: those say
something of the moment and nothing of finds. It is cut again at the next paste.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import chain, zip_longest
from pathlib import Path
from typing import Any, Final, override

from pydantic import BaseModel
from tests.evals.find_set.grades import latest_grades
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.recorder import Runner, refuse_to_start, spent_usd
from tests.evals.find_set.saved_search import load_searches, ranking_config, replayed, search_name
from tests.evals.find_set.split import (
    EVENTS,
    HELD_OUT,
    SPLIT_PATH,
    TUNING,
    check_digests,
    committed_split,
    read_sentences,
)
from tests.evals.find_set.stopping import Stop

from debate_cli import package_version
from debate_cli.container import BatchCutting, ServiceContainer
from debate_cli.options.budget import with_max_cost
from debate_cli.search_auto_cut import DEFAULT_CONCURRENCY, AutoCutOptions, cut_and_write
from debate_core.application.batch_cut_service import (
    BatchCandidate,
    BatchCutService,
    BatchEntry,
    BatchNeed,
    BatchReport,
)
from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.cut_jobs.limits import (
    MAX_ARTICLES_CUT,
    MAX_ARTICLES_FETCHED,
    JobFetches,
    WatchedArticles,
)
from debate_core.application.errors import (
    InvalidModelOutput,
    ModelAccessDenied,
    ModelRequestRejected,
    ModelSpendLimitReached,
    ProviderRateLimited,
)
from debate_core.application.find_meter import FindMeter, cost_of_a_call, measuring
from debate_core.application.find_stages import FindLine, count_articles, find_line, stage_of
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError, Settings
from debate_core.domain.card import DEFAULT_FORMAT_PROFILE
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    TaskClass,
)
from debate_core.integrations.local import SqliteDatabase
from debate_core.integrations.models.least_for_a_card import least_for_a_card
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing, UsageLog
from debate_core.integrations.models.usage_router import RoutePricing
from debate_core.retrieval.fetch_types import RobotsRefusalReason

__all__ = [
    "LIKELY_USD_A_FIND",
    "LIMITS_SAID",
    "MOST_USD",
    "RUN_FILE",
    "RUN_FOLDER",
    "FindRun",
    "Outcome",
    "ToFind",
    "load_finds",
    "load_outcomes",
    "nothing_to_find",
    "pins_of",
    "tasks_in",
]

MOST_USD: Final = 3.00
"""The most the whole run may cost, every paste counted. The coach chose it."""
LIKELY_USD_A_FIND: Final = 0.11
"""Estimated on 2027-01-01, in the session report."""
CARDS_WANTED: Final = 1

RUN_FOLDER: Final = "find-run"
"""The run's own folder, inside the private one."""
SPEND_FILE: Final = "spend.json"
RUN_FILE: Final = "run.json"
BASELINE_PATH: Final = "tests/evals/find_set/baseline.json"

NEEDED_TASKS: Final = ("v1-e43-t12", "v1-e43-t13", "v1-e04-t12", "v1-e09-t103")
"""The tasks whose changes the run's figures rest on."""
TWO_PART_TASK: Final = "v1-e09-t21"
"""Its first part is on dev, and a second commit is its second."""

_STANDING_STILL: Final = datetime(2027, 1, 1, tzinfo=UTC)
"""The time the web's stops are told it always is, so that none of its clock's limits applies."""
_NOT_BILLED: Final = (ProviderRateLimited, ModelAccessDenied, ModelRequestRejected, ConfigurationError)


@dataclass(frozen=True, slots=True)
class ToFind:
    """One sentence and today's ranking of it. Neither is in its `repr`."""

    number: int
    event: str
    part: str
    topic_id: str
    need: BatchNeed = field(repr=False)
    candidates: tuple[BatchCandidate, ...] = field(repr=False)
    keys: tuple[str, ...] = field(repr=False)
    """What names each candidate's article within the set, in the same order."""


class Outcome(BaseModel):
    """One finished find, as the private folder keeps it: its line of counts, and each article it tried."""

    number: int
    event: str
    line: FindLine
    articles: tuple[dict[str, Any], ...]


# ------------------------------------------------------------------------------------------------
# What the run starts from
# ------------------------------------------------------------------------------------------------


def load_finds(folder: PrivateFolder, repository: Path) -> tuple[ToFind, ...]:
    """Every sentence of the set in the run's order: the tuning ones first, and the events in turn.

    Refuses a set that is not the committed one, a search that is missing or is not the one the baseline was
    made from, and a set whose grades are not imported."""
    content, secret = folder.read_bytes("sentences.json"), folder.read_bytes("random-value")
    if content is None or secret is None:
        raise Stop("the private folder has no sentences")
    split = committed_split(repository)
    if split is None:
        raise Stop(f"{SPLIT_PATH} is not committed")
    sentences = read_sentences(content)
    check_digests(sentences, secret, split)
    if latest_grades(folder) is None:
        raise Stop("no grades have been imported; the run comes after the grading")
    numbers = [one.number for one in sentences]
    searches = {saved.number: saved for saved in load_searches(folder, numbers)}
    try:
        kept = json.loads((repository / BASELINE_PATH).read_bytes())["searches"]
    except FileNotFoundError:
        raise Stop(f"{BASELINE_PATH} is not there, so the saved searches can't be checked") from None
    changed = [
        str(number)
        for number in numbers
        if kept.get(str(number)) != hashlib.sha256(folder.read_bytes(search_name(number)) or b"").hexdigest()
    ]
    if changed:
        raise Stop(f"the saved searches are not the committed baseline's: {', '.join(changed)}")
    config, _ = ranking_config(repository)
    finds: dict[int, ToFind] = {}
    for row in split["sentences"]:
        saved = searches[row["number"]]
        ranked = replayed(saved, config)
        finds[saved.number] = ToFind(
            number=saved.number,
            event=saved.event,
            part=row["part"],
            topic_id=saved.topic_id,
            need=BatchNeed(argument=None, need=saved.sentence, heading=saved.sentence),
            candidates=tuple(
                BatchCandidate(rank=rank, url=ranked.articles[key].url, title=ranked.articles[key].title)
                for rank, key in enumerate(ranked.today, start=1)
            ),
            keys=ranked.today,
        )
    return tuple(
        find
        for part in (TUNING, HELD_OUT)
        for find in chain.from_iterable(
            zip_longest(
                *(
                    [find for find in finds.values() if (find.part, find.event) == (part, event)]
                    for event in EVENTS
                )
            )
        )
        if find is not None
    )


def nothing_to_find(folder: PrivateFolder) -> frozenset[int]:
    """The sentences with no article the coach graded 2 or 3, as the set's score counts them."""
    kept, pool = latest_grades(folder), folder.read_json("pool.json")
    if kept is None or pool is None:
        raise Stop("no grades have been imported")
    good = {row["number"] for row in pool["rows"] if kept.grades.get(row["id"], 0) >= 2}
    return frozenset(map(int, pool["sentences"])) - good


def tasks_in(repository: Path) -> dict[str, bool]:
    """Whether each task the figures rest on is in this checkout, read from its commits' titles."""
    log = subprocess.run(
        ["git", "-C", str(repository), "log", "--format=%s"], capture_output=True, check=False, text=True
    )
    if log.returncode != 0:
        raise Stop("git log failed, so which tasks are in is not known")
    titles = log.stdout.splitlines()

    def commits(task: str) -> int:
        return sum(title.startswith(f"{task}-") for title in titles)

    return {
        **{task: commits(task) > 0 for task in NEEDED_TASKS},
        f"{TWO_PART_TASK}, second part": commits(TWO_PART_TASK) > 1,
    }


def pins_of(settings: Settings) -> dict[str, str]:
    """The prompt versions the settings pin, and the model each of a card's prompts goes to."""
    models = settings.models
    routes = RoutingPolicy.from_settings(settings)
    pinned = {
        "card.select": models.card_select_version,
        "card.select (typed)": models.card_select_typed_version,
        "card.markup": models.card_markup_version,
        "card.markup, whole sentences": "yes" if models.card_markup_whole_sentences else "no",
        "card.mark_again": models.card_mark_again_version,
        "card.select_again": models.card_select_again_version,
        "cite.choose": models.cite_choose_version,
    }
    return {
        **{name: version or "not set" for name, version in pinned.items()},
        "providers": ", ".join(sorted(provider.value for provider in routes.providers)),
    }


def load_outcomes(folder: PrivateFolder) -> dict[int, Outcome]:
    """Every finished find, by its sentence's number."""
    kept = [Outcome.model_validate_json(folder.read_bytes(n) or b"") for n in folder.names("outcomes/*.json")]
    return {one.number: one for one in kept}


# ------------------------------------------------------------------------------------------------
# What the run spends
# ------------------------------------------------------------------------------------------------


class _Spending:
    """The run's money over every paste: what the usage log has, and the most of what it can't have."""

    def __init__(self, folder: PrivateFolder, log: UsageLog) -> None:
        self._folder = folder
        self._log = log

    def rows(self) -> list[dict[str, Any]]:
        document = self._folder.read_json(SPEND_FILE)
        return [] if document is None else document["runs"]

    def usd(self) -> float:
        return spent_usd(self._folder, self._log) + sum(row["unseen_usd"] for row in self.rows())

    def begin(self, run_id: str, number: int, now: datetime) -> None:
        row = {
            "run_id": run_id,
            "day": now.astimezone().date().isoformat(),
            "number": number,
            "unseen_usd": 0.0,
        }
        self._folder.write_json(SPEND_FILE, {"runs": [*self.rows(), row]})

    def unseen(self, usd: float) -> None:
        """Add to what the last find's calls may have cost with no record of it; a negative takes it off."""
        rows = self.rows()
        rows[-1]["unseen_usd"] = max(0.0, rows[-1]["unseen_usd"] + usd)
        self._folder.write_json(SPEND_FILE, {"runs": rows})


class _CountedCalls:
    """A find's model calls, unchanged, with the most each can cost kept until its price is known."""

    def __init__(
        self,
        delegate: ModelRouter,
        spending: _Spending,
        most: Callable[[TaskClass, ModelPrompt, ModelParams | None], float],
    ) -> None:
        self._delegate = delegate
        self._spending = spending
        self._most = most
        self.refused: str | None = None
        """The limit that refused a call, or that it has no price."""
        self.unanswered = False
        """Whether a model did not answer a call, the cite's among them."""

    @property
    def ended(self) -> bool:
        return self.refused is not None or self.unanswered

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        most = self._most(task_class, prompt, params)
        self._spending.unseen(most)
        try:
            response = await self._delegate.generate_structured(task_class, prompt, schema, params)
        except (BudgetExceededError, UnpricedModelError) as refused:
            self.refused = refused.limit_name if isinstance(refused, BudgetExceededError) else "no price"
            self._spending.unseen(-most)
            raise
        except InvalidModelOutput as answered:  # a declined request among them
            self._priced(answered.usage, most)
            raise
        except _NOT_BILLED as failed:
            # A request the model refuses as it stands is this article's own; the rest are the moment's.
            if not isinstance(failed, ModelRequestRejected) or isinstance(failed, ModelSpendLimitReached):
                self.unanswered = True
            self._spending.unseen(-most)
            raise
        except BaseException:
            self.unanswered = True
            cost_of_a_call(None)
            raise
        self._priced(response.usage, most)
        return response

    def _priced(self, usage: ModelUsage | None, most: float) -> None:
        if usage is None or usage.input_tokens is None or usage.output_tokens is None:
            cost_of_a_call(None)
        else:
            self._spending.unseen(-most)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        raise Stop("a cut asked for an embedding, which the run's cost leaves out")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        raise Stop("a cut asked for a reranking, which the run's cost leaves out")


# ------------------------------------------------------------------------------------------------
# One find
# ------------------------------------------------------------------------------------------------


class RunContainer(ServiceContainer):
    """`find`'s container, with the web's stop around its cutting and the run's count around its calls."""

    def __init__(self, *, settings_loader: Callable[[], Settings], spending: _Spending) -> None:
        super().__init__(settings_loader=settings_loader)
        self._spending = spending

    def calls(self) -> _CountedCalls:
        """Only once the cutting is built."""
        return self.singleton("counted_calls", _never_built)

    @override
    def _card_model_router(self, registry: PromptRegistry) -> ModelRouter:
        def build() -> _CountedCalls:
            return _CountedCalls(
                super(RunContainer, self)._card_model_router(registry), self._spending, self._most
            )

        return self.singleton("counted_calls", build)

    def _most(self, task_class: TaskClass, prompt: ModelPrompt, params: ModelParams | None) -> float:
        guards = self.singleton("route_pricing", lambda: RoutePricing(*_routes_and_prices(self.settings)))
        return guards.structured_ceiling(task_class, prompt, params).usd or 0.0

    @override
    def _build_batch_cutting(self) -> BatchCutting:
        batch = super()._build_batch_cutting()
        calls = self.calls()

        async def nobody_is_told(_: object) -> None: ...

        async def always() -> bool:
            return True

        watched = WatchedArticles(
            fetching=self.article_fetch(),
            cutting=self.card_cutting().cards,
            fetches=JobFetches(),
            started_at=_STANDING_STILL,
            clock=lambda: _STANDING_STILL,
            report=nobody_is_told,
            gave_no_text=lambda status, code: None,
            cutting_is_on=always,
            model_ended_it=lambda: calls.ended,
        )
        batch.service = BatchCutService(
            fetching=watched, cutting=watched, spend=self.spend_tally(), command_spend=self.run_spend()
        )
        return batch


def _never_built() -> _CountedCalls:
    raise RuntimeError("the cutting is not built yet")


def _routes_and_prices(settings: Settings) -> tuple[RoutingPolicy, ModelPricing]:
    prices = ModelPricing.load(settings.models.routing_file.parent / PRICING_FILE_NAME)
    return RoutingPolicy.from_settings(settings), prices


_A_SITES_OWN_RULE: Final = (RobotsRefusalReason.DISALLOWED, RobotsRefusalReason.ROBOTS_ACCESS_DENIED)


def _a_site_answered(entry: BatchEntry) -> bool:
    if entry.fetch is None:
        return False
    evidence = entry.fetch.evidence
    return (
        entry.snapshot_id is not None
        or (evidence is not None and evidence.status_code is not None)
        or entry.fetch.robots_refusal in _A_SITES_OWN_RULE
    )


def _why_not_finished(report: BatchReport, calls: _CountedCalls) -> str | None:
    """What of the moment, and not of finds, ended this one; None for a find that is finished."""
    if calls.refused == "per-run":
        return "the run's money has no room for its next call"
    if calls.refused is not None:
        return f"dev's own limit refused a call ({calls.refused})"
    if calls.unanswered:
        return "a model did not answer; check the sign-in and the key"
    asked = [entry for entry in report.entries if entry.asked]
    if asked and not any(map(_a_site_answered, asked)):
        return "no site answered; check that the Mac is online"
    return None


# ------------------------------------------------------------------------------------------------
# The run
# ------------------------------------------------------------------------------------------------


@dataclass(slots=True)
class FindRun:
    """The run over the finds it is given, one after another."""

    folder: PrivateFolder
    """The run's own folder."""
    settings: Settings
    max_usd: float = MOST_USD
    run: Runner = asyncio.run
    now: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    environ: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    say: Callable[[str], None] = print

    def __post_init__(self) -> None:
        if not 0 < self.max_usd <= MOST_USD:
            raise Stop(f"the whole run may cost at most ${MOST_USD:.2f}")

    def ready(self, tasks: Mapping[str, bool]) -> None:
        """Refuse what would make the run's figures another thing than they say. Asks nobody anything."""
        refuse_to_start(self.now(), self.environ)
        missing = [task for task in NEEDED_TASKS if not tasks[task]]
        if missing:
            raise Stop(f"{', '.join(missing)} must be in this checkout before the run")
        begun = self.folder.read_json(RUN_FILE)
        if begun is not None and begun["pins"] != pins_of(self.settings):
            raise Stop("the finished finds ran with other prompts or models; ask the PM")
        routes = RoutingPolicy.from_settings(self.settings)
        needs_key = ModelProvider.ANTHROPIC_API in routes.providers
        if needs_key and self.settings.providers.anthropic_api_key is None:
            raise Stop("the Anthropic key is not set; it belongs in ~/.debate-research/dev.env")

    def spent_usd(self) -> float:
        return self._spending().usd()

    def out_of_money(self) -> bool:
        """Whether the limit has ended the run: it refused a call, or has less left than any card needs."""
        begun = self.folder.read_json(RUN_FILE)
        if begun is not None and begun["refused_under_usd"] is not None:
            return True
        least = least_for_a_card(
            *_routes_and_prices(self.settings), cite_version=self.settings.models.cite_choose_version
        )
        return self.spent_usd() + (least or 0.0) > self.max_usd

    def execute(self, finds: Sequence[ToFind], *, commit: str, tasks: Mapping[str, bool]) -> None:
        """Cut every sentence that is not finished, until they all are or something stops the run."""
        self.ready(tasks)
        for left_by_a_kill in self.folder.path.glob(".store-*"):
            shutil.rmtree(left_by_a_kill)
        if self.folder.read_json(RUN_FILE) is None:
            about = {"commit": commit, "tasks": dict(tasks), "pins": pins_of(self.settings)}
            self.folder.write_json(RUN_FILE, {**about, "refused_under_usd": None})
        begun = self.folder.read_json(RUN_FILE)
        if (begun["refused_under_usd"] or self.max_usd) < self.max_usd:  # a higher limit than refused it
            self.folder.write_json(RUN_FILE, {**begun, "refused_under_usd": None})
        done = set(load_outcomes(self.folder))
        for find in finds:
            if find.number in done:
                continue
            refuse_to_start(self.now(), self.environ)
            if self.out_of_money():
                return
            why_not = self._find_one(find)
            if why_not is not None:
                self.say(f"stopped: {why_not}")
                return
            done.add(find.number)
            self.say(f"{len(done)} of {len(finds)} finds finished; ${self.spent_usd():.2f} spent")

    def _spending(self) -> _Spending:
        return _Spending(self.folder, UsageLog.for_data_dir(self.settings.storage.data_dir))

    def _find_one(self, find: ToFind) -> str | None:
        """Cut one sentence's ranking and keep its outcome; or why it is not finished, with nothing kept."""
        spending = self._spending()
        settings = with_max_cost(self.settings, max(self.max_usd - spending.usd(), 0.0))
        with self._throwaway(settings) as (store, its_settings, database):
            services = RunContainer(settings_loader=lambda: its_settings, spending=spending)
            services.override("database", database)
            spending.begin(services.budget_run().run_id, find.number, self.now())
            options = AutoCutOptions(
                wanted=CARDS_WANTED,
                output=store / "card.docx",
                card_format=DEFAULT_FORMAT_PROFILE,
                concurrency=DEFAULT_CONCURRENCY,
                max_cost=None,
            )
            with measuring(FindMeter()) as meter:
                batch = services.batch_cutting()
                try:
                    report, files = self.run(cut_and_write(batch, find.candidates, find.need, options))
                except ExceptionGroup as several:  # so that the line a fault came from is what is said
                    raise several.exceptions[0] from None
                measured = meter.finished()
            why_not = _why_not_finished(report, services.calls())
            if why_not is not None:
                if services.calls().refused == "per-run":
                    begun = self.folder.read_json(RUN_FILE)
                    self.folder.write_json(RUN_FILE, {**begun, "refused_under_usd": self.max_usd})
                return why_not
            line = find_line(
                command="find",
                day=self.now().date(),
                topic=find.topic_id,
                tool=package_version(),
                ended=next(
                    (entry.reasons[0] for entry in report.entries if not entry.asked),
                    report.stop_reason.value,
                ),
                articles=count_articles(
                    report.entries,
                    found=len(find.candidates),
                    short_text_characters=batch.short_text_characters,
                ),
                measured=measured,
                command_usd=report.command_cost_usd,
            )
            if line is None:
                raise Stop(f"find {find.number} could not be counted")
            if files.bundle is not None and files.manifest is not None:
                name = f"cards/{find.number:02d}"
                self.folder.write_bytes(f"{name}.docx", files.bundle.read_bytes())
                self.folder.write_bytes(f"{name}.manifest.json", files.manifest.read_bytes())
        self._keep(find, line, report)
        return None

    def _keep(self, find: ToFind, line: FindLine, report: BatchReport) -> None:
        """Write the find's outcome, which is what makes its sentence finished."""
        keys = {candidate.rank: key for candidate, key in zip(find.candidates, find.keys, strict=True)}
        outcome = Outcome(
            number=find.number,
            event=find.event,
            line=line,
            articles=tuple(
                {
                    "rank": entry.rank,
                    "key": keys[entry.rank],
                    "url": entry.url,
                    "title": entry.title,
                    "stage": stage_of(entry).value,
                    "verdict": entry.verdict,
                    "reasons": entry.reasons,
                    "details": entry.details,
                }
                for entry in report.entries
                if entry.asked
            ),
        )
        self.folder.write_bytes(
            f"outcomes/{find.number:02d}.json", outcome.model_dump_json(indent=1).encode()
        )

    @contextmanager
    def _throwaway(self, settings: Settings) -> Iterator[tuple[Path, Settings, SqliteDatabase]]:
        """A store of this find's own, whose usage log is dev's."""
        usage = UsageLog.for_data_dir(settings.storage.data_dir).directory
        usage.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.folder.path, prefix=".store-") as made:
            store = Path(made)
            (store / usage.name).symlink_to(usage, target_is_directory=True)
            storage = settings.storage.model_copy(update={"data_dir": store})
            with SqliteDatabase.open(store) as database:
                yield store, settings.model_copy(update={"storage": storage}), database


LIMITS_SAID: Final = (
    f"each find: {CARDS_WANTED} card wanted, at most {MAX_ARTICLES_FETCHED} articles asked for and "
    f"{MAX_ARTICLES_CUT} cut"
)
