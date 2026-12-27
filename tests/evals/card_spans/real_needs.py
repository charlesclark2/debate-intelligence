"""How often `card.select` names passages far apart, on real needs kept off this repository (v1-e09-t73).

    python -m tests.evals.card_spans.real_needs fetch FOLDER
    python -m tests.evals.card_spans.real_needs ask FOLDER --max-cost 4
    python -m tests.evals.card_spans.real_needs count FOLDER

`FOLDER` is on this machine and outside every checkout. It holds `plan.json`, which the session writes: the
needs, and for each the dev snapshot of its article or the link to fetch it from. The answers are kept
there too, as cassettes, so a later step can start from them.

**Counts only.** Nothing here prints, logs or writes into the repository a need, a title, a source or a
link. A problem is named by its kind.

`fetch` retrieves each link that has no snapshot yet, as `debate-research fetch` does, into dev's store. A
page that is refused is skipped and counted. `ask` asks each need once, with the promoted `card.select` on
prod's routing file, and no card type, underlining or card. It goes through dev's usage log and budget. An
answer the folder already holds is never asked for again, and what those answers cost counts against
`--max-cost`, so the cap is on every run together. The longest articles are asked first: the budget
guard's worst case for a call is then smallest when the least money is left. `count` replays the folder and
asks nothing.

**What is counted.** The gap is the largest stretch of the article between two neighbouring passages, once
they are widened to whole words and before the selector joins them. An answer that says its evidence does
not support the need makes no card (v1-e09-t70), so its gap is counted apart.

Exit status: 0 done, 2 stopped, with the reason on the last line.
"""

from __future__ import annotations

import argparse
import asyncio
import itertools
import json
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.corpus import REPO_ROOT, SetupError, outside_checkout
from tests.evals.card_spans.reused_answers import ReusingRouter
from tests.evals.card_spans.runner import CallRecord, CountingRouter, cost_of

from debate_core.application.card_selection import CARD_SELECT_VERSION, CardSelector, snaps_selection
from debate_core.application.errors import DomainError, InvalidModelOutput
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection, NeedAlignment
from debate_core.evidence.word_edges import snap_selection
from debate_core.integrations.models.errors import MissingFixtureError
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing

__all__ = ["DISTANCES", "Counts", "RealNeed", "ask", "counted", "largest_gap", "main", "read_plan"]

PLAN_NAME: Final = "plan.json"
FETCHED_NAME: Final = "fetched.json"
CASSETTES_NAME: Final = "first-answers"
PLAN_FORMAT: Final = "real-needs/1"
ROUTING_FILE: Final = REPO_ROOT / "config" / "model_routing.prod.yaml"
DISTANCES: Final = (3000, 5000, 8000)
FAR_APART: Final = 5000
"""The PM's distance of 2026-12-27: more than this many characters in the largest single gap."""
ENOUGH_CUTS: Final = 4
"""Fewer cuts than this over :data:`FAR_APART`, and the PM's ruling of 2026-12-27 stops the task."""


@dataclass(frozen=True)
class RealNeed:
    """One need of the plan, and the snapshot its article is in, or the link it is fetched from."""

    number: int
    need: str
    snapshot_id: str | None = None
    link: str | None = None
    known_long: bool = False
    """The one need whose cut on the dev site this task was filed for."""


@dataclass(frozen=True)
class Answer:
    """What one need's first answer came to."""

    need: RealNeed
    calls: tuple[CallRecord, ...]
    passages: int = 0
    """How many passages the kept answer named; 0 when both the answer and its repair were refused."""
    gap: int = 0
    makes_a_card: bool = False


@dataclass
class Counts:
    """What `count` prints: nothing in it names a need or an article."""

    needs: int
    without_article: int
    answers: list[Answer]

    def over(self, distance: int, *, cards: bool = True) -> int:
        return sum(answer.gap > distance and answer.makes_a_card is cards for answer in self.answers)

    def lines(self, cost: float) -> list[str]:
        asked = self.answers
        known = [answer for answer in asked if answer.need.known_long]
        rows = [
            ("needs in the plan", self.needs),
            ("skipped, the article could not be fetched", self.without_article),
            ("needs asked", len(asked)),
            ("answers refused after their repair", sum(answer.passages == 0 for answer in asked)),
            (
                "answers that say the article does not support the need, so no card",
                sum(answer.passages > 0 and not answer.makes_a_card for answer in asked),
            ),
            ("cuts", sum(answer.makes_a_card for answer in asked)),
            (
                "cuts whose answer named several passages",
                sum(answer.passages > 1 and answer.makes_a_card for answer in asked),
            ),
            *((f"cuts with a largest gap over {distance:,}", self.over(distance)) for distance in DISTANCES),
            (
                f"answers that make no card and have a gap over {FAR_APART:,}",
                self.over(FAR_APART, cards=False),
            ),
        ]
        again = "not asked" if not known else "yes" if known[0].gap > FAR_APART else "no"
        return [
            *(f"{name}: {count}" for name, count in rows),
            f"the dev site's long card has a gap over {FAR_APART:,} again: {again}",
            f"cost of every answer in the folder: ${cost:.2f}",
        ]


def largest_gap(selection: CardSelection, numbered: NumberedSnapshot) -> int:
    """The most characters of the article between two neighbouring passages; 0 for a single passage."""
    ranges = sorted(map(numbered.passage_range, selection.passages))
    return max((start - end for (_, end), (start, _) in itertools.pairwise(ranges)), default=0)


def read_plan(folder: Path) -> list[RealNeed]:
    """The plan's needs, each with the snapshot `fetch` stored for its link, if any."""
    try:
        plan = json.loads((folder / PLAN_NAME).read_text(encoding="utf-8"))
        if plan["format"] != PLAN_FORMAT:
            raise ValueError("format")
        needs = [RealNeed(**need) for need in plan["needs"]]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SetupError(f"{PLAN_NAME} cannot be read ({type(error).__name__})") from None
    fetched = _fetched(folder)
    return [
        need
        if need.snapshot_id is not None
        else RealNeed(
            need.number,
            need.need,
            fetched.get(str(need.number), {}).get("snapshot_id"),
            need.link,
            need.known_long,
        )
        for need in needs
    ]


def _fetched(folder: Path) -> dict[str, dict[str, Any]]:
    path = folder / FETCHED_NAME
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


async def _answer(
    need: RealNeed, loaded: LoadedSnapshot, router: ModelRouter, registry: PromptRegistry
) -> tuple[Answer | None, tuple[CallRecord, ...]]:
    """The need's answer and its calls; no answer when a replay lacks one of them."""
    counting = CountingRouter(router)
    selector = CardSelector(StructuredOutputGuard(counting, registry), select_version=CARD_SELECT_VERSION)
    try:
        selected = await selector.select(loaded, need.need)
    except MissingFixtureError:
        return None, tuple(counting.calls)
    except InvalidModelOutput:
        return Answer(need, tuple(counting.calls)), tuple(counting.calls)
    numbered = NumberedSnapshot(loaded.normalized)
    named = counting.selections[-1]
    if snaps_selection(CARD_SELECT_VERSION):
        named = snap_selection(named, numbered)
    calls = tuple(counting.calls)
    alignment = selected.selection.tag.need_alignment
    answer = Answer(
        need,
        calls,
        len(named.passages),
        largest_gap(named, numbered),
        alignment is not NeedAlignment.TANGENTIAL,
    )
    return answer, calls


async def counted(
    needs: Sequence[RealNeed], articles: dict[int, LoadedSnapshot], cassettes: Path, pricing: ModelPricing
) -> tuple[Counts, list[RealNeed], float]:
    """What the folder's answers come to, the needs it holds no whole answer for, and what its calls cost."""
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    replay = RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=cassettes)
    answers: list[Answer] = []
    unasked: list[RealNeed] = []
    calls: list[CallRecord] = []
    for need in needs:
        if need.number not in articles:
            continue
        answer, made = await _answer(need, articles[need.number], replay, registry)
        calls += made
        if answer is None:
            unasked.append(need)
        else:
            answers.append(answer)
    return Counts(len(needs), len(needs) - len(articles), answers), unasked, _known(cost_of(calls, pricing))


def _known(cost: float | None) -> float:
    if cost is None:
        raise SetupError("an answer in the folder has no known cost, so the cap cannot be held")
    return cost


async def ask(
    needs: Sequence[RealNeed],
    articles: dict[int, LoadedSnapshot],
    cassettes: Path,
    router: ModelRouter,
    pricing: ModelPricing,
    cap: float,
) -> None:
    """Asks each of `needs` once, the longest article first, and stops at the first failure."""
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    reusing = ReusingRouter(router, [cassettes], cassettes)
    spent = 0.0
    ordered = sorted(needs, key=lambda need: -len(articles[need.number].normalized.text))
    for done, need in enumerate(ordered, start=1):
        _, calls = await _answer(need, articles[need.number], reusing, registry)
        spent += _known(cost_of(calls, pricing))
        print(f"asked {done} of {len(ordered)}, ${spent:.2f} of ${cap:.2f}", flush=True)


# The dev store and the model -------------------------------------------------------------------------------


def _container() -> Any:
    from debate_cli.container import ServiceContainer
    from debate_core.application.settings import Environment, load_settings

    return ServiceContainer(settings_loader=lambda: load_settings(environment=Environment.DEV))


async def _load(needs: Sequence[RealNeed], container: Any) -> dict[int, LoadedSnapshot]:
    from debate_core.integrations.local import FsSnapshotStore, SqliteArticleRepository
    from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator

    articles = SqliteArticleRepository(container.database)
    service = SnapshotService(
        blobs=FsSnapshotStore(container.settings.storage.data_dir),
        clock=FixedClock(),
        id_generator=SequentialIdGenerator("NEVERMADE"),
    )
    return {
        need.number: await service.load(await articles.get_snapshot(need.snapshot_id))
        for need in needs
        if need.snapshot_id is not None
    }


async def _fetch(folder: Path, container: Any) -> None:
    missing = [need for need in read_plan(folder) if need.snapshot_id is None and need.link is not None]
    became: Counter[str] = Counter()
    fetched = _fetched(folder)
    async with container.article_fetch() as fetcher:
        for need in missing:
            assert need.link is not None
            report = await fetcher.retrieve(need.link)
            became[report.access_status.value] += 1
            snapshot = None if report.snapshot is None else report.snapshot.snapshot_id
            fetched[str(need.number)] = {"status": report.access_status.value, "snapshot_id": snapshot}
            (folder / FETCHED_NAME).write_text(json.dumps(fetched), encoding="utf-8")
    print(
        f"links to fetch: {len(missing)}; "
        + (", ".join(f"{k} {v}" for k, v in sorted(became.items())) or "none")
    )


def _recorder(cassettes: Path, cap: float) -> ModelRouter:
    from debate_core.application.settings import Environment, load_settings
    from debate_core.integrations.claude_platform import real_routers
    from debate_core.integrations.models.factory import build_model_router

    settings = load_settings(
        environment=Environment.DEV,
        overrides={"models": {"routing_file": ROUTING_FILE, "budget_usd_per_run": cap}},
    )
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    return build_model_router(
        settings, mode=ModelMode.RECORD, real_router=real_routers(registry, settings), cassette_dir=cassettes
    )


async def _run(arguments: argparse.Namespace) -> None:
    folder = outside_checkout(arguments.folder, "real needs")
    container = _container()
    if arguments.step == "fetch":
        await _fetch(folder, container)
        return
    needs = read_plan(folder)
    articles = await _load(needs, container)
    cassettes = folder / CASSETTES_NAME
    cassettes.mkdir(exist_ok=True)
    pricing = ModelPricing.load(ROUTING_FILE.parent / PRICING_FILE_NAME)
    counts, unasked, cost = await counted(needs, articles, cassettes, pricing)
    if arguments.step == "ask" and unasked:
        left = arguments.max_cost - cost
        if left <= 0:
            raise SetupError(
                f"the folder's answers already cost ${cost:.2f} of the ${arguments.max_cost:.2f} cap"
            )
        print(
            f"answered already: {len(counts.answers)}, ${cost:.2f}; to ask: {len(unasked)}, ${left:.2f} left"
        )
        await ask(unasked, articles, cassettes, _recorder(cassettes, left), pricing, left)
        counts, unasked, cost = await counted(needs, articles, cassettes, pricing)
    print("\n".join(counts.lines(cost)))
    if unasked:
        raise SetupError(f"{len(unasked)} needs have no answer yet")
    if counts.over(FAR_APART) < ENOUGH_CUTS:
        print(f"RULING: fewer than {ENOUGH_CUTS} cuts have a gap over {FAR_APART:,}, so the task stops here")
    else:
        print(f"RULING: at least {ENOUGH_CUTS} cuts have a gap over {FAR_APART:,}, so stage 2 goes on")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Count how often real needs are cut from passages far apart."
    )
    steps = parser.add_subparsers(dest="step", required=True)
    for name in ("fetch", "ask", "count"):
        step = steps.add_parser(name)
        step.add_argument("folder", type=Path)
        if name == "ask":
            step.add_argument("--max-cost", type=float, required=True, help="USD, for every run together")
    arguments = parser.parse_args(argv)
    try:
        asyncio.run(_run(arguments))
    except SetupError as stopped:
        print(f"stopped: {stopped}")
        return 2
    except DomainError as error:
        print(f"stopped by {type(error).__name__}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
