"""An invented golden corpus, snapshot folder and cassette folder, built under `tmp_path` (v1-e09-t03).

What the operator's machine holds for the real corpus, in the same layout, with invented text: four
cases (one LD, one PF with no highlight, and a Policy pair that is one card twice), their snapshot
copies as `golden_snapshots` writes them, and cassettes of hand-written model answers. The cassettes
are recorded through the production `CardSelector` and the record-and-replay router over a scripted
router, never through the harness's runner, so a runner that calls twice cannot also record twice.

Every word here is invented. Nothing reads a path outside the repository or `tmp_path`.

The coach's marks and the model's answers are written as phrases and placed with :func:`at`; the
counts each case should score are worked out by hand in `test_card_span_runner.py`.
"""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
from collections.abc import Coroutine, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import yaml

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_snapshots as snapshots  # noqa: E402

from debate_core.application.card_selection import (  # noqa: E402
    CARD_MARKUP_VERSION,
    CARD_SELECT_VERSION,
    MARKUP_SENTENCE_RULES,
    CardSelector,
    takes_card_type,
)
from debate_core.application.model_errors import ModelOutputError  # noqa: E402
from debate_core.application.snapshot_service import SnapshotService  # noqa: E402
from debate_core.application.structured_output import StructuredOutputGuard  # noqa: E402
from debate_core.domain import AccessStatus, ProvenanceMode  # noqa: E402
from debate_core.evidence.card_types import CardType  # noqa: E402
from debate_core.evidence.sentences import split_sentences, split_words  # noqa: E402
from debate_core.integrations.models.model_mode import ModelMode  # noqa: E402
from debate_core.integrations.models.prompt_registry import PromptRegistry  # noqa: E402
from debate_core.integrations.models.record_replay import RecordReplayModelRouter  # noqa: E402
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator  # noqa: E402
from debate_core.testing.fakes.model_router import ScriptedModelRouter  # noqa: E402
from debate_core.testing.fakes.persistence import InMemorySnapshotStore  # noqa: E402

FETCHED_AT: Final = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
ROUTE_DIRECTORY: Final = "complex_reasoning"
MODEL_ID: Final = "anthropic.claude-sonnet-4-6"
"""The model config/model_routing.dev.yaml routes complex_reasoning to (v1-e09-t08), which answers every
card prompt in a world by default, on the world's routing file: dev's without its prompt routes, since dev
sends card.select to Sonnet 5.5 on a route of its own (v1-e09-t12)."""
HAIKU_4_5: Final = "anthropic.claude-haiku-4-5-20251001-v1:0"
"""The model card selection was routed to until 2026-12-03, for a world recorded before the move."""
PINNED_VERSIONS: Final = (CARD_SELECT_VERSION, CARD_MARKUP_VERSION)
"""The `card.select` and `card.markup` versions `cut` runs, which a world is recorded at by default:
so a run naming no version finds its answers."""
BASELINE_VERSIONS: Final = ("1.0.0", "1.0.0")
"""The versions the committed baselines were recorded at (v1-e09-t03), no longer the pinned ones."""


def run[ResultT](coroutine: Coroutine[Any, Any, ResultT]) -> ResultT:
    return asyncio.run(coroutine)


def at(text: str, phrase: str, start: int = 0) -> tuple[int, int]:
    """Where `phrase` first occurs in `text` at or after `start`: test data, placed by hand."""
    found = text.index(phrase, start)
    return found, found + len(phrase)


@dataclass(frozen=True)
class InventedCard:
    """One case: its page, its coach's marks as phrases, and the model's answers as phrases."""

    case_id: str
    event: str
    source_type: str
    need: str
    paragraphs: tuple[str, ...]
    coach_segments: tuple[int, ...]
    """Whole paragraphs (numbered from 1) the coach's evidence is."""
    coach_underline: tuple[tuple[int, str], ...]
    coach_highlight: tuple[tuple[int, str], ...]
    model_paragraphs: tuple[int, int]
    """First and last paragraph of the model's one passage, whole."""
    model_underline: tuple[tuple[int, str], ...]
    model_highlight: tuple[tuple[int, str], ...]
    need_alignment: str
    tag: str
    select_rationale: str
    markup_rationale: str
    refuse_selection: bool = False
    model_passages: tuple[tuple[int, int, int, int | None], ...] | None = None
    """The model's passages, each as (first paragraph, start offset, last paragraph, end offset), when they
    are not `model_paragraphs` whole: how a card answers with an edge inside a word or a paragraph."""
    reprompt_underline: tuple[tuple[int, str], ...] | None = None
    """The underline `card.markup` 1.3.0 answers when asked again (v1-e09-t13); None: no second answer."""
    reprompt_highlight: tuple[tuple[int, str], ...] = ()
    repair_selection: bool = False
    """The first selection answered is one the guard refuses, and the repair answers `select_answer`
    (v1-e09-t23): a `model.repair` call that carries card.select's answer schema."""
    repair_markup: bool = False
    """The first markup answered is one the guard refuses, and the repair answers `markup_answer`
    (v1-e09-t23): a `model.repair` call that carries card.markup's answer schema."""
    refuse_markup: bool = False
    """The markup answered and its repair are both ones the guard refuses, so the card is cut and has no marks
    (v1-e09-t38)."""

    @property
    def text(self) -> str:
        return "\n\n".join(self.paragraphs)

    def paragraph_start(self, number: int) -> int:
        return sum(len(paragraph) + 2 for paragraph in self.paragraphs[: number - 1])

    def snapshot_range(self, number: int, phrase: str) -> tuple[int, int]:
        start, end = at(self.paragraphs[number - 1], phrase)
        offset = self.paragraph_start(number)
        return offset + start, offset + end

    def select_answer(self) -> dict[str, Any]:
        whole = (self.model_paragraphs[0], 0, self.model_paragraphs[1], None)
        return {
            "passages": [
                {"first_paragraph": first, "last_paragraph": last, "start_offset": start, "end_offset": end}
                for first, start, last, end in self.model_passages or (whole,)
            ],
            "tag": {
                "text": self.tag,
                "argument_role": "link",
                "need_alignment": self.need_alignment,
                "confidence": 0.7,
            },
            "rationale": self.select_rationale,
            "confidence": 0.7,
        }

    def refused_select_answer(self) -> dict[str, Any]:
        answer = self.select_answer()
        answer["passages"] = [
            {"first_paragraph": 9, "last_paragraph": 9, "start_offset": 0, "end_offset": None}
        ]
        return answer

    def markup_answer(self, version: str = CARD_MARKUP_VERSION) -> dict[str, Any]:
        """The markup as `card.markup` `version` answers it: by character offsets, or by number."""
        offsets = self._markup(self.model_underline, self.model_highlight)
        return self._by_number(offsets) if version in MARKUP_SENTENCE_RULES else offsets

    def refused_markup_answer(self, version: str = CARD_MARKUP_VERSION) -> dict[str, Any]:
        """A markup answer the guard refuses: its one span lies in a paragraph the page does not have."""
        where = (
            {"first_sentence": 1, "last_sentence": 1, "first_word": 1, "last_word": 1}
            if version in MARKUP_SENTENCE_RULES
            else {"start_offset": 0, "end_offset": 4}
        )
        return {
            "spans": [{"paragraph": 9, **where, "style": "underline", "purpose": None}],
            "rationale": self.markup_rationale,
        }

    def _by_number(self, answer: dict[str, Any]) -> dict[str, Any]:
        """`answer`'s spans by word number, the words they touch whole: every paragraph is one sentence."""
        spans = []
        for span in answer["spans"]:
            text = self.paragraphs[span["paragraph"] - 1]
            [(first, last)] = split_sentences(text)
            touched = [
                number
                for number, (start, end) in enumerate(split_words(text, first, last), start=1)
                if start < span["end_offset"] and span["start_offset"] < end
            ]
            spans.append(
                {
                    "paragraph": span["paragraph"],
                    "first_sentence": 1,
                    "last_sentence": 1,
                    "first_word": touched[0],
                    "last_word": touched[-1],
                    "style": span["style"],
                    "purpose": span["purpose"],
                }
            )
        return {"spans": spans, "rationale": answer["rationale"]}

    def reprompt_answer(self) -> dict[str, Any] | None:
        """The answer to `card.markup` 1.3.0's corrective call, when the card has one (v1-e09-t13)."""
        if self.reprompt_underline is None:
            return None
        return self._markup(self.reprompt_underline, self.reprompt_highlight)

    def _markup(
        self, underline: tuple[tuple[int, str], ...], highlight: tuple[tuple[int, str], ...]
    ) -> dict[str, Any]:
        spans = []
        for style, marks in (("underline", underline), ("highlight", highlight)):
            for number, phrase in marks:
                start, end = at(self.paragraphs[number - 1], phrase)
                spans.append(
                    {
                        "paragraph": number,
                        "start_offset": start,
                        "end_offset": end,
                        "style": style,
                        "purpose": None,
                    }
                )
        return {"spans": spans, "rationale": self.markup_rationale}


LD_CARD: Final = InventedCard(
    case_id="ld-901",
    event="LD",
    source_type="news",
    need="Orchard subsidies raise rural employment",
    paragraphs=(
        "Regional officials released the orchard report on Monday.",
        "The subsidy program added twelve hundred seasonal jobs across the valley.",
        "Critics said the figures ignored winter layoffs.",
    ),
    coach_segments=(2,),
    coach_underline=((2, "added twelve hundred seasonal jobs"),),
    coach_highlight=((2, "twelve hundred"), (2, "seasonal jobs")),
    model_paragraphs=(2, 2),
    model_underline=((2, "added twelve hundred seasonal jobs"),),
    model_highlight=((2, "seasonal jobs"),),
    need_alignment="direct",
    tag="Farm aid brings more work to the countryside",
    select_rationale="Paragraph two gives a count of new posts tied to the aid.",
    markup_rationale="The marks keep the count and what it measures.",
)

PF_CARD: Final = InventedCard(
    case_id="pf-901",
    event="PF",
    source_type="journal",
    need="Harbor dredging protects shipping lanes",
    paragraphs=(
        "Engineers measured silt depth near the eastern harbor.",
        "Without dredging the channel narrows and cargo vessels must wait offshore.",
        "The port authority approved a new dredging budget last spring.",
    ),
    coach_segments=(2,),
    coach_underline=((2, "the channel narrows and cargo vessels must wait offshore"),),
    coach_highlight=(),
    model_paragraphs=(2, 3),
    model_underline=((2, "cargo vessels must wait offshore"), (3, "approved a new dredging budget")),
    model_highlight=((2, "wait offshore"),),
    need_alignment="partial",
    tag="Clearing sediment keeps freight routes open",
    select_rationale="Paragraphs two and three link the work to traffic and to funding.",
    markup_rationale="The marks keep the delay and the money.",
)

POLICY_CARD: Final = InventedCard(
    case_id="policy-901",
    event="Policy",
    source_type="think tank",
    need="Grid batteries cut peak prices",
    paragraphs=(
        "Utilities installed storage banks beside three substations.",
        "During summer evenings the batteries discharged and wholesale peaks fell sharply.",
    ),
    coach_segments=(2,),
    coach_underline=((2, "the batteries discharged and wholesale peaks fell sharply"),),
    coach_highlight=((2, "batteries discharged"), (2, "peaks fell")),
    model_paragraphs=(1, 1),
    model_underline=((1, "installed storage banks"),),
    model_highlight=((1, "storage banks"),),
    need_alignment="partial",
    tag="Power companies are building energy reserves",
    select_rationale="Paragraph one describes where the units were placed.",
    markup_rationale="The marks keep the installation itself.",
)

LD_INSIDE_WORDS_CARD: Final = InventedCard(
    **{**LD_CARD.__dict__, "model_passages": ((2, 0, 2, 2), (2, 14, 2, None))}
)
"""The LD card again, cut as two passages whose edges between them fall inside words: "Th|e" (offset 2)
and "pr|ogram" (14). Its outer edges are the paragraph's own, so only the word snap changes it: from
v1-e09-t25 on a cut's first start and last end are paragraph edges at every version.

Paragraph 2 is "The"0-3 "subsidy"4-11 "program"12-19 "added"20-25 "twelve"26-32 "hundred"33-40
"seasonal"41-49 "jobs"50-54 "across"55-61 "the"62-65 "valley"66-72 ".": 63 scored characters. As
answered, the cut holds 53 (all but "e", "subsidy" and "pr"); widened to whole words it holds 56 (all
but "subsidy"), in one piece from "program" on, so the marked words lie inside it at either version.
Since v1-e09-t43 the two passages are joined, and the cut is the whole paragraph, 63, at every version.
"""

LD_PARTWAY_CARD: Final = InventedCard(**{**LD_CARD.__dict__, "model_passages": ((2, 13, 2, 53),)})
"""The LD card again, answered from "p|rogram" (13) to "job|s" (53): partway through its paragraph at
both ends, and inside a word at both. Snapped to whole words it runs from "program" (12) to "jobs" (54)
and holds 37 scored characters (7, 5, 6, 7, 8 and 4), as card.select 1.1.0 cut it before v1-e09-t25;
since then it is the whole paragraph at every version, 63.
"""

LD_REPROMPTED_CARD: Final = InventedCard(
    **{
        **LD_CARD.__dict__,
        "model_underline": ((2, "jobs"),),
        "model_highlight": ((2, "jobs"),),
        "reprompt_underline": ((2, "added twelve hundred seasonal jobs"),),
        "reprompt_highlight": ((2, "seasonal jobs"),),
    }
)
"""The LD card underlining one word of eleven at first (1/11, below 25%), and five when asked again (5/11).

Paragraph 2, the model's passage, is "The subsidy program added twelve hundred seasonal jobs across the
valley.": 11 words. `card.markup` 1.3.0 asks again with 9 percent and keeps the second answer, nearer
the band (v1-e09-t13).
"""

LD_PARTIAL_WORDS_CARD: Final = InventedCard(
    **{
        **LD_CARD.__dict__,
        "coach_underline": ((2, "added twelve hundred seas"),),
        "coach_highlight": ((2, "twelve hund"),),
        "model_underline": ((2, "dded twelve hundred seasonal jo"),),
        "model_highlight": ((2, "seasonal jo"),),
    }
)
"""The LD card again, its coach ending marks inside words on purpose and its model missing word edges.

Paragraph 2 as for :data:`LD_INSIDE_WORDS_CARD`. The coach underlines "added twelve hundred seas" (22
scored characters: 5, 6, 7 and 4) and highlights "twelve hund" (10: 6 and 4), and the golden cards' own
marks are never snapped. The model underlines "dded twelve hundred seasonal jo" (27: 4, 6, 7, 8 and 2)
and highlights "seasonal jo" (10: 8 and 2). From `card.markup` 1.1.0 on they are snapped
(v1-e09-t10): "added twelve hundred seasonal jobs" (30) and "seasonal jobs" (12).
"""

POLICY_DUPLICATE: Final = InventedCard(**{**POLICY_CARD.__dict__, "case_id": "policy-902"})
"""The same card again under another case ID, as policy-002 and policy-016 are in the real corpus."""

CARDS: Final = (LD_CARD, PF_CARD, POLICY_CARD, POLICY_DUPLICATE)
UNTYPED_WORLD_TYPE: Final = "link"
"""Every card's type in the card types file of a world built without types."""
SPLIT: Final = {"ld-901": "dev", "pf-901": "dev", "policy-901": "held-out", "policy-902": "held-out"}


@dataclass
class InventedWorld:
    root: Path
    fixtures: Path
    snapshots: Path
    cassettes: Path
    split_file: Path
    reports: Path
    detail: Path
    cards: Mapping[str, InventedCard] = field(default_factory=dict)
    loaded: dict[str, Any] = field(default_factory=dict)
    """Each case's snapshot as the snapshot service loads it, to record more answers against."""
    routing_file: Path | None = None
    """The routing file a run reads unless the test names another: dev's class routes alone."""
    card_types: Mapping[str, str] = field(default_factory=dict)
    """Each case's card type, when the world has them: recorded into a `card.select` call that reads
    one (v1-e09-t17)."""
    card_types_file: Path | None = None
    """Every case's type, `card_types`' or `UNTYPED_WORLD_TYPE`: a run names its golden set by it."""

    def cli_arguments(self, *extra: str) -> list[str]:
        routing = ["--routing-file", str(self.routing_file)] if self.routing_file is not None else []
        types = ["--card-types", str(self.card_types_file)] if self.card_types_file is not None else []
        return [
            *routing,
            *types,
            "--fixtures",
            str(self.fixtures),
            "--split-file",
            str(self.split_file),
            "--snapshots",
            str(self.snapshots),
            "--cassettes",
            str(self.cassettes),
            "--reports",
            str(self.reports),
            "--detail",
            str(self.detail),
            *extra,
        ]


def _expected(card: InventedCard) -> dict[str, Any]:
    segments = [
        [card.paragraph_start(number), card.paragraph_start(number) + len(card.paragraphs[number - 1])]
        for number in card.coach_segments
    ]
    spans = [
        {"start": start, "end": end, "style": style, "purpose": None}
        for style, marks in (("underline", card.coach_underline), ("highlight", card.coach_highlight))
        for start, end in (card.snapshot_range(number, phrase) for number, phrase in marks)
    ]
    return {
        "format": snapshots.EXPECTED_FORMAT,
        "case_id": card.case_id,
        "tag": card.need,
        "cite": {"short_cite": "Invented 26", "full_cite": "Invented 26, an invented source for a test"},
        "research_need": card.need,
        "segments": segments,
        "spans": sorted(spans, key=lambda span: (span["start"], span["style"])),
    }


def _store(card: InventedCard, number: int) -> tuple[SnapshotService, Any]:
    service = SnapshotService(
        blobs=InMemorySnapshotStore(),
        clock=FixedClock(FETCHED_AT),
        id_generator=SequentialIdGenerator(f"S{number}"),
    )
    page = "".join(f"<p>{paragraph}</p>" for paragraph in card.paragraphs)
    snapshot = run(
        service.create(
            article_id=SequentialIdGenerator(f"A{number}").new_id(),
            raw_bytes=f"<html><body>{page}</body></html>".encode(),
            extracted_text=card.text,
            canonical_url=f"https://invented.example/{card.case_id.split('-')[0]}",
            retrieved_at=FETCHED_AT,
            extractor_version="invented-extractor/1",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
            content_type="text/html",
        )
    )
    return service, snapshot


def _record(
    card: InventedCard,
    loaded: Any,
    cassettes: Path,
    registry: PromptRegistry,
    model_id: str,
    versions: tuple[str, str] = PINNED_VERSIONS,
    card_type: str | None = None,
) -> None:
    answers: list[Any]
    if card.refuse_selection:
        answers = [card.refused_select_answer(), card.refused_select_answer()]
    else:
        answers = [
            *([card.refused_select_answer()] if card.repair_selection else []),
            card.select_answer(),
            *([card.refused_markup_answer(versions[1])] if card.repair_markup or card.refuse_markup else []),
            card.refused_markup_answer(versions[1])
            if card.refuse_markup
            else card.markup_answer(versions[1]),
        ]
        reprompt = card.reprompt_answer()
        if reprompt is not None:
            answers.append(reprompt)
    router = RecordReplayModelRouter(
        ScriptedModelRouter(answers, model_id=model_id),
        mode=ModelMode.RECORD,
        cassette_dir=cassettes,
        environ={},
    )
    select_version, markup_version = versions
    selector = CardSelector(
        StructuredOutputGuard(router, registry), select_version=select_version, markup_version=markup_version
    )
    given = CardType(card_type) if card_type is not None and takes_card_type(select_version) else None
    try:
        selected = run(selector.select(loaded, card.need, given))
    except ModelOutputError:
        return
    try:
        run(selector.mark_up(loaded, selected, card.need))
    except ModelOutputError:
        if not card.refuse_markup:
            raise


def write_class_routing(folder: Path) -> Path:
    """Dev's routing file without its prompt routes, with the pricing file beside it, in `folder`.

    The routes a world's cassettes are answered on: one model, complex_reasoning's, for every card prompt.
    Dev itself sends card.select to Sonnet 5.5 since v1-e09-t12; a test of that names a hybrid world.
    """
    folder.mkdir(parents=True, exist_ok=True)
    document = yaml.safe_load((REPO_ROOT / "config" / "model_routing.dev.yaml").read_text(encoding="utf-8"))
    document.pop("prompt_routes", None)
    routing_file = folder / "model_routing.yaml"
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copyfile(REPO_ROOT / "config" / "model_pricing.yaml", folder / "model_pricing.yaml")
    return routing_file


def build_invented_world(
    root: Path,
    cards: Sequence[InventedCard] = CARDS,
    split: Mapping[str, str] = SPLIT,
    *,
    model_id: str = MODEL_ID,
    route_directory: str = ROUTE_DIRECTORY,
    versions: tuple[str, str] = PINNED_VERSIONS,
    card_types: Mapping[str, str] | None = None,
    confirmed: bool = True,
) -> InventedWorld:
    """The world, its cassettes answered by `model_id` at `versions` (`card.select`, `card.markup`)
    and filed under `route_directory`.

    With `card_types` (case ID to type), each card's type is recorded into a `card.select` version that
    reads one, and the card types file's every entry is `confirmed` or not. Without, the file gives every
    card `UNTYPED_WORLD_TYPE`, which is recorded into no call."""
    world = InventedWorld(
        root=root,
        fixtures=root / "golden_cards",
        snapshots=root / "golden-snapshots",
        cassettes=root / "golden-cassettes",
        split_file=root / "split.json",
        reports=root / "reports",
        detail=root / "golden-eval",
        cards={card.case_id: card for card in cards},
        routing_file=write_class_routing(root / "routing"),
        card_types=dict(card_types or {}),
    )
    world.card_types_file = root / "card_types.json"
    kinds = card_types if card_types is not None else {card.case_id: UNTYPED_WORLD_TYPE for card in cards}
    types = {case_id: {"card_type": kind, "confirmed": confirmed} for case_id, kind in kinds.items()}
    root.mkdir(parents=True, exist_ok=True)
    world.card_types_file.write_text(
        json.dumps({"format": "card-span-card-types/1", "cases": types}, indent=2), encoding="utf-8"
    )
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    recorded: set[tuple[str, str]] = set()
    for number, card in enumerate(cards, start=1):
        service, snapshot = _store(card, number)
        loaded = run(service.load(snapshot))
        world.loaded[card.case_id] = loaded
        snapshots.write_snapshot_copy(loaded, world.snapshots / card.case_id)
        record = snapshots.SnapshotRecord.of(loaded, url=snapshot.canonical_url, final_url=None)
        folder = world.fixtures / card.case_id
        folder.mkdir(parents=True)
        case = {
            "case_id": card.case_id,
            "event": card.event,
            "season": "2026-27",
            "source_type": card.source_type,
            "research_need": card.need,
            "coach_cut_and_reviewed_for_names": True,
            "snapshot": record.to_json(),
        }
        (folder / "case.json").write_text(json.dumps(case, indent=2), encoding="utf-8")
        (folder / "expected.json").write_text(json.dumps(_expected(card), indent=2), encoding="utf-8")
        key = (card.text, card.need)
        if key not in recorded:
            recorded.add(key)
            _record(
                card,
                loaded,
                world.cassettes / route_directory,
                registry,
                model_id,
                versions,
                world.card_types.get(card.case_id),
            )
    document = {"format": "card-span-split/1", "cases": {card.case_id: split[card.case_id] for card in cards}}
    world.split_file.write_text(json.dumps(document, indent=2), encoding="utf-8")
    return world


def record_versions(
    world: InventedWorld,
    cassettes: Path,
    versions: tuple[str, str],
    *,
    model_id: str = MODEL_ID,
    route_directory: str = ROUTE_DIRECTORY,
) -> Path:
    """Record the world's cards again at `versions` into `cassettes`, a new root; it is returned.

    How a tuning round is recorded beside the baseline: the same cards and answers, another prompt
    version, another cassette root (the PM's ruling 5 of 2026-12-03).
    """
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    recorded: set[tuple[str, str]] = set()
    for case_id, card in world.cards.items():
        key = (card.text, card.need)
        if key not in recorded:
            recorded.add(key)
            _record(
                card,
                world.loaded[case_id],
                cassettes / route_directory,
                registry,
                model_id,
                versions,
                world.card_types.get(case_id),
            )
    return cassettes


def as_priced_when_recorded(report: Mapping[str, Any]) -> dict[str, Any]:
    """`report` with dollars no price today gives: $1 for its first card, $2 for the next, and so on."""
    priced = json.loads(json.dumps(report))
    for number, row in enumerate(priced["cards"], start=1):
        row["cost_usd"] = float(number)
    priced["totals"]["cost_usd"] = float(sum(range(1, len(priced["cards"]) + 1)))
    return priced


def dollars_of(report: Mapping[str, Any]) -> list[float]:
    """Each card's dollars, then their total."""
    return [*(row["cost_usd"] for row in report["cards"]), report["totals"]["cost_usd"]]
