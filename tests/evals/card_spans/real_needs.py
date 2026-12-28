"""How often `card.select` names passages far apart, on real needs kept off this repository (v1-e09-t73).

    python -m tests.evals.card_spans.real_needs fetch FOLDER
    python -m tests.evals.card_spans.real_needs ask FOLDER --max-cost 4
    python -m tests.evals.card_spans.real_needs count FOLDER
    python -m tests.evals.card_spans.real_needs ask-again FOLDER --cards CARDS --max-cost 3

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

`ask-again` asks `card.select_again` about the first eight cuts past the distance, in the plan's order, which
was fixed before any answer was made and starts with the dev site's long card. Where the second answer is
kept, `card.markup` marks it up as prod does. Each such card is written to `CARDS` as a Word file under its
need, and names no prompt, model or step. `answers.csv` beside them is for the coach's two answers a card,
and one already there is left as it is. No card is saved in dev's store. What became of each cut is kept in
`FOLDER`, by number, for `far_passages_rule.py`. The first answers are read from the folder and never asked
for again.

**What is counted.** The gap is the largest stretch of the article between two neighbouring passages, once
they are widened to whole words and before the selector joins them. An answer that says its evidence does
not support the need makes no card (v1-e09-t70), so its gap is counted apart.

Exit status: 0 done, 2 stopped, with the reason on the last line.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import json
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.corpus import REPO_ROOT, SetupError, outside_checkout
from tests.evals.card_spans.far_passages_rule import (
    ANSWER_COLUMNS,
    SECOND_CUTS_FORMAT,
    SECOND_CUTS_NAME,
    SELECT_AGAIN_VERSION,
    RealCut,
)
from tests.evals.card_spans.reused_answers import ReusingRouter
from tests.evals.card_spans.runner import OWNER_ID, CallRecord, CountingRouter, cost_of

from debate_core.application.card_selection import (
    CARD_MARKUP_VERSION,
    CARD_SELECT_VERSION,
    CardSelector,
    snaps_selection,
)
from debate_core.application.card_service import CardService
from debate_core.application.card_types import CardFailureReason, CutRequest
from debate_core.application.citation_service import CitationService
from debate_core.application.errors import DomainError, InvalidModelOutput
from debate_core.application.evidence_verifier import EvidenceVerifier
from debate_core.application.export_service import ExportService
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.evidence.card_rendering import DocumentHeadings
from debate_core.evidence.docx_renderer import render_cards_docx
from debate_core.evidence.far_passages import FAR_APART_CHARACTERS, largest_gap
from debate_core.evidence.format_profile import load_format_profile
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import (
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_AGAIN_PROMPT_ID,
    NeedAlignment,
    SecondSelection,
)
from debate_core.evidence.word_edges import snap_selection
from debate_core.integrations.models.errors import MissingFixtureError
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.testing.fakes.card_edit_log import InMemoryCardEditLog
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.persistence import InMemoryCardRepository

__all__ = ["DISTANCES", "Counts", "RealNeed", "ask", "counted", "main", "read_plan"]

PLAN_NAME: Final = "plan.json"
FETCHED_NAME: Final = "fetched.json"
CASSETTES_NAME: Final = "first-answers"
SECOND_CASSETTES_NAME: Final = "second-answers"
ANSWERS_NAME: Final = "answers.csv"
PLAN_FORMAT: Final = "real-needs/1"
ROUTING_FILE: Final = REPO_ROOT / "config" / "model_routing.prod.yaml"
DISTANCES: Final = (3000, 5000, 8000)
FAR_APART: Final = FAR_APART_CHARACTERS
ENOUGH_CUTS: Final = 4
"""Fewer cuts than this over :data:`FAR_APART`, and the PM's ruling of 2026-12-27 stops the task."""
MOST_SECOND_CUTS: Final = 8
SECOND_STEPS: Final = frozenset({CARD_SELECT_AGAIN_PROMPT_ID, CARD_MARKUP_PROMPT_ID})
"""What `ask-again` pays for, repairs included; the first answers are the folder's."""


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


# The second question ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SecondCut:
    """What became of one need's second question, and its card as a Word file when it was kept."""

    need: RealNeed
    second: SecondSelection
    document: bytes | None = None
    markup_refused: bool = False


def _paid_for(calls: Sequence[CallRecord]) -> list[CallRecord]:
    return [call for call in calls if (call.repaired or call.prompt_id) in SECOND_STEPS]


async def _cut_again(
    need: RealNeed, loaded: LoadedSnapshot, router: ModelRouter, registry: PromptRegistry, store: Store
) -> tuple[SecondCut | None, list[CallRecord]]:
    """The need's second cut and the calls it is charged for; no cut when a replay lacks one of them."""
    counting, marking = CountingRouter(router), CountingRouter(router)

    def selector(calls: CountingRouter) -> CardSelector:
        return CardSelector(
            StructuredOutputGuard(calls, registry),
            select_version=CARD_SELECT_VERSION,
            markup_version=CARD_MARKUP_VERSION,
            select_again_version=SELECT_AGAIN_VERSION,
        )

    try:
        again = (await selector(counting).select(loaded, need.need)).selected_again
        if again is None:
            raise SetupError("a cut past the distance was not asked about")
        if again.second is SecondSelection.NOT_GIVEN:
            raise SetupError("the budget or the provider refused a second question")
        if again.second is not SecondSelection.KEPT:
            return SecondCut(need, again.second), _paid_for(counting.calls)
        # The card is cut from the answers just kept: only its card.markup call is new.
        document, refused = await store.card(selector(marking), loaded, need)
    except MissingFixtureError:
        return None, _paid_for(counting.calls)
    marked = [call for call in marking.calls if (call.repaired or call.prompt_id) == CARD_MARKUP_PROMPT_ID]
    return SecondCut(need, again.second, document, refused), [*_paid_for(counting.calls), *marked]


class Store:
    """Cuts a card from dev's stored article, and saves it nowhere but in the Word file it returns."""

    def __init__(self, articles: Any, snapshots: SnapshotService) -> None:
        self.articles, self.snapshots = articles, snapshots

    async def card(
        self, selector: CardSelector, loaded: LoadedSnapshot, need: RealNeed
    ) -> tuple[bytes, bool]:
        """The card under its need, and whether its underlining was refused. The manifest every Word file
        carries lists the calls that made a card, so this card is written without them."""
        clock = FixedClock(loaded.snapshot.retrieved_at)
        service = CardService(
            articles=self.articles,
            snapshots=self.snapshots,
            selector=selector,
            citations=CitationService(
                articles=self.articles,
                snapshots=self.snapshots,
                edit_log=InMemoryCardEditLog(),
                page_metadata=PageMetadata(),
            ),
            verifier=EvidenceVerifier(articles=self.articles, snapshots=self.snapshots, clock=clock),
            cards=InMemoryCardRepository(),
            clock=clock,
            id_generator=SequentialIdGenerator("CARD", start=need.number),
        )
        request = CutRequest(snapshot_id=loaded.snapshot.snapshot_id, need=need.need, owner_id=OWNER_ID)
        cut = await service.cut_card(request)
        card = cut.card.evolve(generated_by=())
        document = await ExportService(
            articles=self.articles, clock=clock, render_docx=render_cards_docx
        ).export_docx(
            [card],
            profile=load_format_profile(card.format_profile, REPO_ROOT / "config" / "format_profiles"),
            failures={card.card_id: cut.reasons},
            headings=DocumentHeadings(block=need.need),
        )
        return document, any(one.reason is CardFailureReason.MODEL_OUTPUT_INVALID for one in cut.reasons)


async def ask_again(
    needs: Sequence[RealNeed],
    articles: dict[int, LoadedSnapshot],
    router: ModelRouter,
    pricing: ModelPricing,
    store: Store,
    said: str | None = None,
) -> tuple[list[SecondCut], float]:
    """Each of `needs` asked once more, in order, up to the first a replay holds no answer for; and the
    cost of what was asked. `said` names the cap in a line for each, printed when it is given."""
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    cuts: list[SecondCut] = []
    spent = 0.0
    for done, need in enumerate(needs, start=1):
        cut, calls = await _cut_again(need, articles[need.number], router, registry, store)
        spent += _known(cost_of(calls, pricing))
        if cut is None:
            break
        cuts.append(cut)
        if said is not None:
            print(f"asked again {done} of {len(needs)}, ${spent:.2f} of {said}", flush=True)
    return cuts, spent


def _write_second_cuts(cuts: Sequence[SecondCut], folder: Path, cards: Path) -> list[RealCut]:
    """The kept cards as `card-1.docx`, `card-2.docx`, ..., a sheet for the coach's answers, and the
    outcomes by number in `folder`."""
    cards.mkdir(parents=True, exist_ok=True)
    written: list[RealCut] = []
    for cut in cuts:
        name = None
        if cut.document is not None:
            name = f"card-{sum(one.card is not None for one in written) + 1}"
            (cards / f"{name}.docx").write_bytes(cut.document)
        written.append(RealCut(cut.need.known_long, cut.second.value, name))
    sheet = cards / ANSWERS_NAME
    if not sheet.exists():
        with sheet.open("w", encoding="utf-8", newline="") as file:
            csv.writer(file).writerows([ANSWER_COLUMNS, *([one.card, "", ""] for one in written if one.card)])
    document = {"format": SECOND_CUTS_FORMAT, "cuts": [asdict(one) for one in written]}
    (folder / SECOND_CUTS_NAME).write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return written


# The dev store and the model -------------------------------------------------------------------------------


def _container() -> Any:
    from debate_cli.container import ServiceContainer
    from debate_core.application.settings import Environment, load_settings

    return ServiceContainer(settings_loader=lambda: load_settings(environment=Environment.DEV))


async def _load(needs: Sequence[RealNeed], container: Any) -> tuple[dict[int, LoadedSnapshot], Store]:
    from debate_core.integrations.local import FsSnapshotStore, SqliteArticleRepository

    articles = SqliteArticleRepository(container.database)
    service = SnapshotService(
        blobs=FsSnapshotStore(container.settings.storage.data_dir),
        clock=FixedClock(),
        id_generator=SequentialIdGenerator("NEVERMADE"),
    )
    loaded = {
        need.number: await service.load(await articles.get_snapshot(need.snapshot_id))
        for need in needs
        if need.snapshot_id is not None
    }
    return loaded, Store(articles, service)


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
    articles, store = await _load(needs, container)
    cassettes = folder / CASSETTES_NAME
    cassettes.mkdir(exist_ok=True)
    pricing = ModelPricing.load(ROUTING_FILE.parent / PRICING_FILE_NAME)
    counts, unasked, cost = await counted(needs, articles, cassettes, pricing)
    if arguments.step == "ask-again":
        if unasked:
            raise SetupError(f"{len(unasked)} needs have no first answer yet")
        await _run_ask_again(arguments, folder, counts, articles, store, pricing)
        return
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


async def _run_ask_again(
    arguments: argparse.Namespace,
    folder: Path,
    counts: Counts,
    articles: dict[int, LoadedSnapshot],
    store: Store,
    pricing: ModelPricing,
) -> None:
    cards = outside_checkout(arguments.cards, "cards")
    far = [one.need for one in counts.answers if one.makes_a_card and one.gap > FAR_APART]
    chosen = sorted(far, key=lambda need: need.number)[:MOST_SECOND_CUTS]
    first, second = folder / CASSETTES_NAME, folder / SECOND_CASSETTES_NAME
    second.mkdir(exist_ok=True)
    nothing = RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=second)
    done, spent = await ask_again(
        chosen, articles, ReusingRouter(nothing, [first, second], second), pricing, store
    )
    if len(done) < len(chosen):
        left = arguments.max_cost - spent
        if left <= 0:
            raise SetupError(f"the second answers already cost ${spent:.2f} of the cap")
        print(f"cuts past the distance: {len(far)}; to ask again: {len(chosen)}; done: {len(done)}")
        router = ReusingRouter(_recorder(second, left), [first, second], second, may_ask=SECOND_STEPS)
        done, spent = await ask_again(
            chosen, articles, router, pricing, store, said=f"${arguments.max_cost:.2f}"
        )
    written = _write_second_cuts(done, folder, cards)
    became = Counter(one.second for one in written)
    print(f"real cuts asked about: {len(written)}")
    print("second answers: " + ", ".join(f"{name} {count}" for name, count in sorted(became.items())))
    print(f"cards written: {sum(one.card is not None for one in written)}")
    print(f"cards whose underlining was refused: {sum(one.markup_refused for one in done)}")
    long = next((one for one in written if one.known_long), None)
    print(f"the dev site's long card: {'not asked about' if long is None else long.second}")
    print(f"cost of every second answer in the folder: ${spent:.2f}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Count how often real needs are cut from passages far apart."
    )
    steps = parser.add_subparsers(dest="step", required=True)
    for name in ("fetch", "ask", "count", "ask-again"):
        step = steps.add_parser(name)
        step.add_argument("folder", type=Path)
        if name in ("ask", "ask-again"):
            step.add_argument("--max-cost", type=float, required=True, help="USD, for every run together")
        if name == "ask-again":
            step.add_argument("--cards", type=Path, required=True, help="where the Word files are written")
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
