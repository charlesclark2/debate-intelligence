"""The coach's test of the positions' summaries: planned, recorded and counted (`v1-e32-t70` ac5).

Three steps, over the newest reports of the caselists named (one Policy, one LD), each built by a dry run
that writes no report:

1. :meth:`SummaryTest.plan` calls nothing: how many positions would be sent, how many words the scrub took
   out of them, how many prompts name someone, and the most the test can cost.
2. :meth:`SummaryTest.record` saves the draw, then asks about each kind's positions in the draw's order until
   it has its share, and writes the coach's page. It refuses before the first call when a prompt names
   someone or the cost at most is over the cap. Run again after a stop, it goes on from the saved draw and
   the saved answers: nothing is drawn or asked twice.
3. :meth:`SummaryTest.result` counts the coach's marks. It prints no position and no note.

The files are in `<data dir>/landscape/position_summary_test/`: the draw, what the page holds by id, and the
page, which holds scrubbed inputs and summaries of both caselists. The operator deletes the directory once
the marks are counted, and a removal's block deletes it whole.
"""

from __future__ import annotations

import csv
import io
import json
import os
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol, cast

from debate_core.application.errors import DomainError
from debate_core.application.landscape_run import LandscapeRunRequest, LandscapeRunResult
from debate_core.application.landscape_summary_stage import (
    PositionSummaryStage,
    StopReason,
    SummaryMaterial,
    SummaryMode,
    SummaryWriter,
)
from debate_core.arguments.landscape.position_summaries import PositionInputs
from debate_core.arguments.landscape.summary_test_draw import (
    DRAW_SEED,
    STRATA,
    TEST_SIZE,
    Judgment,
    Mark,
    Stratum,
    Verdict,
    fixed_order,
    judged,
    spares,
)
from debate_core.arguments.landscape.summary_test_page import MARKS_COLUMNS, PageItem, summary_test_page
from debate_core.domain.caselist import Event

__all__ = [
    "SUMMARY_TEST_DIRECTORY",
    "SUMMARY_TEST_RUN_ID",
    "TEST_CAP_USD",
    "LandscapeRunner",
    "SummaryTest",
    "SummaryTestPlan",
    "SummaryTestRecording",
    "SummaryTestRefused",
]

SUMMARY_TEST_DIRECTORY: Final = "position_summary_test"
TEST_CAP_USD: Final = 1.00
"""The most the whole test may cost, however many times it is run (the PM's ruling of 2026-12-30)."""

SUMMARY_TEST_RUN_ID: Final = "position-summary-test-2026-12-30"
"""The one budget run every recording of the test counts as, so its cap holds over all of them."""

DRAW_FILE: Final = "draw.json"
DRAWN_FILE: Final = "drawn.json"
PAGE_FILE: Final = "page.html"


class SummaryTestRefused(DomainError):
    """The test can't go on as asked. The message holds counts and ids of topics only."""


class LandscapeRunner(Protocol):
    async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult: ...


@dataclass(frozen=True, slots=True)
class SummaryTestPlan:
    """What recording would send, as numbers."""

    positions_over_the_minimum: Mapping[str, int]
    """By event."""
    would_send: int
    words_taken_out: int
    prompts_naming_someone: int
    """Of every position over the minimum, since a position drawn later may take another's place."""
    most_usd: float


@dataclass(frozen=True, slots=True)
class SummaryTestRecording:
    ready: int
    """Summaries on the coach's page, of the test's 20."""
    asked: int
    calls: int
    outcomes: Mapping[str, int]
    passed_over: int
    """Positions drawn that got no summary, each replaced by the next in the draw."""
    stopped_by: StopReason | None
    page: Path | None
    """None until all are ready."""


@dataclass(frozen=True, slots=True)
class _Drawn:
    stratum: Stratum
    material: SummaryMaterial = field(repr=False)
    order: tuple[PositionInputs, ...] = field(repr=False)


class _Asking:
    """The recording's calls so far, one position at a time."""

    def __init__(self, stage: PositionSummaryStage, writer: SummaryWriter) -> None:
        self._stage = stage
        self._basis = writer.basis
        self.outcomes: Counter[str] = Counter()
        self.calls = self.passed_over = 0
        self.stopped: StopReason | None = None

    async def until(
        self, wanted: int, order: Sequence[PositionInputs], material: SummaryMaterial, event: Event
    ) -> tuple[list[PageItem], tuple[PositionInputs, ...]]:
        """The first `wanted` summaries in `order`, and the positions it did not come to."""
        found: list[PageItem] = []
        for at, held in enumerate(order):
            if len(found) >= wanted or self.stopped is not None:
                return found, tuple(order[at:])
            counts = await self._stage.ask(material, [held])
            self.calls += counts.calls
            self.outcomes.update(counts.outcomes)
            self.stopped = counts.stopped_by
            answers = await self._stage.answers(material, self._basis)
            if held.position_id in answers:
                found.append(PageItem(event.value, held, answers[held.position_id]))
            elif self.stopped is None:
                self.passed_over += 1
        return found, ()


class SummaryTest:
    def __init__(
        self,
        *,
        runner: LandscapeRunner,
        stage: PositionSummaryStage,
        writer: SummaryWriter,
        directory: Path,
        cap_usd: float = TEST_CAP_USD,
    ) -> None:
        self._runner = runner
        self._stage = stage
        self._writer = writer
        self._directory = directory
        self._cap = cap_usd

    async def plan(self, caselists: Sequence[str]) -> SummaryTestPlan:
        materials = await self._materials(caselists)
        return self._plan(materials, _strata(materials, self._saved_orders()))

    async def record(self, caselists: Sequence[str]) -> SummaryTestRecording:
        materials = await self._materials(caselists)
        drawn = _strata(materials, self._saved_orders())
        plan = self._plan(materials, drawn)
        if plan.most_usd > self._cap:
            raise SummaryTestRefused(
                f"the test could cost ${plan.most_usd:.2f}, over its cap of ${self._cap:.2f}; "
                "nothing was asked"
            )
        if plan.would_send < TEST_SIZE:
            raise SummaryTestRefused(
                f"the reports hold {plan.would_send} of the {TEST_SIZE} positions the test draws; "
                "nothing was asked"
            )
        if plan.prompts_naming_someone:
            raise SummaryTestRefused(
                f"{plan.prompts_naming_someone} prompt(s) name a school, a team code or a tournament; "
                "nothing was asked"
            )
        self._save_draw(drawn)
        asking = _Asking(self._stage, self._writer)
        items: list[PageItem] = []
        for event in dict.fromkeys(one.stratum.event for one in drawn):
            kinds = [one for one in drawn if one.stratum.event is event]
            wanted = sum(one.stratum.take for one in kinds)
            left: list[tuple[PositionInputs, ...]] = []
            answered: list[PageItem] = []
            for one in kinds:
                found, rest = await asking.until(one.stratum.take, one.order, one.material, event)
                answered += found
                left.append(rest)
            more, _ = await asking.until(wanted - len(answered), spares(left), kinds[0].material, event)
            items += answered + more
        page = self._write_page(items) if len(items) == TEST_SIZE else None
        return SummaryTestRecording(
            ready=len(items),
            asked=asking.outcomes.total(),
            calls=asking.calls,
            outcomes=dict(sorted(asking.outcomes.items())),
            passed_over=asking.passed_over,
            stopped_by=asking.stopped,
            page=page,
        )

    def result(self, marks: Path) -> Judgment:
        """The coach's saved marks, counted."""
        path = self._directory / DRAWN_FILE
        if not path.is_file():
            raise SummaryTestRefused("no page was written on this machine, so there are no marks to count")
        drawn = cast("list[str]", json.loads(path.read_text(encoding="utf-8")))
        rows = csv.DictReader(io.StringIO(marks.read_text(encoding="utf-8")))
        if tuple(rows.fieldnames or ()) != MARKS_COLUMNS:
            raise SummaryTestRefused("the file is not the marks the page saves")
        flags = {"yes": True, "no": False}
        try:
            read = [
                Mark(
                    position_id=row["position_id"],
                    verdict=Verdict(row["verdict"]),
                    invented=flags[row["invented"]],
                    names_someone=flags[row["names_someone"]],
                )
                for row in rows
            ]
            return judged(read, drawn)
        except (KeyError, ValueError) as error:
            raise SummaryTestRefused(
                "the marks are not of this draw, or a line of them is damaged"
            ) from error

    async def _materials(self, caselists: Sequence[str]) -> dict[Event, SummaryMaterial]:
        found: dict[Event, SummaryMaterial] = {}
        for caselist in caselists:
            result = await self._runner.run(
                LandscapeRunRequest(caselist=caselist, dry_run=True, position_summaries=SummaryMode.PLAN)
            )
            event = result.taxonomy.event if result.taxonomy is not None else None
            material = result.summaries.material if result.summaries is not None else None
            if event is None or material is None or event in found:
                raise SummaryTestRefused("name one Policy caselist and one LD caselist")
            found[event] = material
        if found.keys() != {one.event for one in STRATA}:
            raise SummaryTestRefused("name one Policy caselist and one LD caselist")
        return found

    def _plan(self, materials: Mapping[Event, SummaryMaterial], drawn: Sequence[_Drawn]) -> SummaryTestPlan:
        first: list[PositionInputs] = []
        for event in dict.fromkeys(one.stratum.event for one in drawn):
            kinds = [one for one in drawn if one.stratum.event is event]
            taken = [held for one in kinds for held in one.order[: one.stratum.take]]
            short = sum(one.stratum.take for one in kinds) - len(taken)
            first += taken + list(spares([one.order[one.stratum.take :] for one in kinds])[:short])
        return SummaryTestPlan(
            positions_over_the_minimum={
                event.value: len(material.positions) for event, material in sorted(materials.items())
            },
            would_send=len(first),
            words_taken_out=sum(held.words_taken_out for held in first),
            prompts_naming_someone=sum(
                material.prompt_names_someone(held)
                for material in materials.values()
                for held in material.positions
            ),
            most_usd=sum(self._writer.most_usd(held) for held in first),
        )

    def _saved_orders(self) -> dict[tuple[str, str], list[str]] | None:
        path = self._directory / DRAW_FILE
        if not path.is_file():
            return None
        saved = json.loads(path.read_text(encoding="utf-8"))
        basis = self._writer.basis
        if (saved["prompt_version"], saved["model_id"]) != (basis.prompt_version, basis.model_id):
            raise SummaryTestRefused(
                "the saved draw is of another prompt version or model; a new test needs the PM's ruling and "
                "a new seed"
            )
        return {(one["event"], one["kind"]): one["order"] for one in saved["strata"]}

    def _save_draw(self, drawn: Sequence[_Drawn]) -> None:
        """Keep the draw before the first call; one already kept stands."""
        path = self._directory / DRAW_FILE
        if path.is_file():
            return
        document = {
            "seed": DRAW_SEED,
            "prompt_version": self._writer.basis.prompt_version,
            "model_id": self._writer.basis.model_id,
            "strata": [
                {
                    "event": one.stratum.event.value,
                    "kind": one.stratum.kind.value,
                    "take": one.stratum.take,
                    "order": [held.position_id for held in one.order],
                }
                for one in drawn
            ],
        }
        _write(path, json.dumps(document, indent=2) + "\n")

    def _write_page(self, items: Sequence[PageItem]) -> Path:
        _write(self._directory / DRAWN_FILE, json.dumps([one.held.position_id for one in items]) + "\n")
        path = self._directory / PAGE_FILE
        _write(path, summary_test_page(items))
        return path


def _strata(
    materials: Mapping[Event, SummaryMaterial], saved: Mapping[tuple[str, str], Sequence[str]] | None
) -> list[_Drawn]:
    """Each stratum's positions in the draw's order: the saved draw's, or the seed's."""
    drawn: list[_Drawn] = []
    for one in STRATA:
        held = {
            position.position_id: position
            for position in materials[one.event].positions
            if position.kind is one.kind
        }
        order = (
            fixed_order({of: position.teams for of, position in held.items()}, one)
            if saved is None
            else saved[(one.event.value, one.kind.value)]
        )
        drawn.append(_Drawn(one, materials[one.event], tuple(held[of] for of in order if of in held)))
    return drawn


def _write(path: Path, text: str) -> None:
    """For its owner alone, whole or not at all, through one name the next write and a removal both know."""
    path.parent.mkdir(parents=True, exist_ok=True)
    incoming = path.with_name(f"{path.name}.incoming")
    descriptor = os.open(incoming, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(text)
    os.replace(incoming, path)
