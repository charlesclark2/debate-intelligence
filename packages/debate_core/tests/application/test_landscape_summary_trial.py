"""The coach's test of the positions' summaries, rehearsed on made-up positions (`v1-e32-t70` ac5).

Two invented topics, one Policy and one LD, each with four positions of every kind the draw takes from. No
report is built: the runner below hands the test the material a planned run would.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from debate_core.application.landscape_run import LandscapeRunRequest
from debate_core.application.landscape_summary_stage import (
    PositionSummaryStage,
    SummaryMaterial,
    SummaryMode,
    SummaryWriter,
)
from debate_core.application.landscape_summary_trial import SummaryTest, SummaryTestRefused
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.arguments.landscape.position_summaries import (
    PositionInputs,
    SummaryInput,
    SummaryVocabulary,
)
from debate_core.arguments.landscape.summary_test_draw import (
    STRATA,
    TEST_SIZE,
    Mark,
    Stratum,
    Verdict,
    fixed_order,
    judged,
)
from debate_core.arguments.landscape.summary_test_page import MARKS_COLUMNS
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import PositionKind
from debate_core.domain.landscape_summaries import SummaryRules
from debate_core.integrations.landscape.position_summary_store import LocalPositionSummaryStore
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_run import SYNTHETIC_RUN_TODAY

REPOSITORY = Path(__file__).resolve().parents[4]
CASELISTS = {"madeup26": Event.POLICY, "madeupld26": Event.LD}
GOOD: dict[str, Any] = {
    "sentences": [
        {"text": "Teams say the change takes money away from town libraries.", "supports": ["i2"]},
        {
            "text": "They say towns with no library lose the one free place to study.",
            "supports": ["i3", "i4"],
        },
    ]
}
NOTHING: dict[str, Any] = {"sentences": []}
EARLIER = ("aff", "advantage", "da", "cp")
"""The LD kinds the draw takes before its kritik."""


def position(event: Event, kind: PositionKind, number: int, tag: str = "budget shifts") -> PositionInputs:
    return PositionInputs(
        topic_id=f"made-up-{event.value.lower()}",
        position_id=f"{event.value.lower()}-{kind.value}-{number}",
        kind=kind,
        label=f"Library {kind.value} {number}",
        description="Says the change closes libraries.",
        teams=number + 1,
        inputs=(
            SummaryInput("description", "Says the change closes libraries."),
            SummaryInput("tag", f"{tag} drain what small towns spend on reading rooms"),
            SummaryInput("tag", "students without internet at home lose a place to work"),
            SummaryInput("impact", "closed reading rooms widen the gap in grades"),
        ),
        tags=3,
        shared_tags=1,
        words_taken_out=1,
    )


class MadeUpReports:
    """Each caselist's positions over the minimum, as a planned run hands them on."""

    def __init__(self) -> None:
        self.positions = {
            event: [position(event, one.kind, n) for one in STRATA if one.event is event for n in range(1, 5)]
            for event in CASELISTS.values()
        }

    async def run(self, request: LandscapeRunRequest) -> Any:
        assert (request.dry_run, request.position_summaries) == (True, SummaryMode.PLAN)
        event = CASELISTS[request.caselist]
        material = SummaryMaterial(
            caselist=request.caselist,
            topic_id=f"made-up-{event.value.lower()}",
            read=40,
            left_out=0,
            under_minimum=0,
            positions=tuple(self.positions[event]),
            vocabulary=SummaryVocabulary(frozenset()),
            caselist_names={"Quillmere Academy": ("QW",)},
            tournaments=frozenset({"Lantern Classic"}),
            disclosures=(),
        )
        return SimpleNamespace(
            taxonomy=SimpleNamespace(event=event), summaries=SimpleNamespace(material=material)
        )


class Rehearsal:
    def __init__(self, data_dir: Path) -> None:
        self.reports = MadeUpReports()
        self.data_dir = data_dir
        self.directory = data_dir / "test"

    def test(
        self, script: Sequence[Any] = (), cap_usd: float = 1.0
    ) -> tuple[SummaryTest, ScriptedModelRouter]:
        router = ScriptedModelRouter(list(script), model_id="scripted-model")
        writer = SummaryWriter(
            guard=StructuredOutputGuard(router, PromptRegistry.load(REPOSITORY / "prompts")),
            model_id="scripted-model",
            usd_per_1k=(0.003, 0.015),
            max_tokens=600,
        )
        stage = PositionSummaryStage(
            store=LocalPositionSummaryStore(self.data_dir),
            rules=SummaryRules(),
            today=lambda: SYNTHETIC_RUN_TODAY,
            writer=writer,
        )
        made = SummaryTest(
            runner=self.reports, stage=stage, writer=writer, directory=self.directory, cap_usd=cap_usd
        )
        return made, router

    def drawn(self) -> list[str]:
        return json.loads((self.directory / "drawn.json").read_text("utf-8"))


@pytest.fixture
def rehearsal(tmp_path: Path) -> Rehearsal:
    return Rehearsal(tmp_path)


@pytest.mark.anyio
async def test_a_stopped_recording_goes_on_with_the_first_draw_and_passes_over_an_empty_answer(
    rehearsal: Rehearsal,
) -> None:
    plan = await rehearsal.test()[0].plan([*CASELISTS])
    assert (plan.would_send, plan.words_taken_out, plan.prompts_naming_someone) == (20, 20, 0)
    assert 0 < plan.most_usd < 1
    assert not rehearsal.directory.exists()

    # Nothing for the first position; the model goes away after the seventh call.
    first, _ = rehearsal.test([NOTHING, *[GOOD] * 6, ConnectionError("gone")])
    with pytest.raises(ConnectionError):
        await first.record([*CASELISTS])
    draw = (rehearsal.directory / "draw.json").read_bytes()
    assert not (rehearsal.directory / "page.html").exists()

    # The next report counts teams differently, which would have drawn in another order.
    for event, held in rehearsal.reports.positions.items():
        rehearsal.reports.positions[event] = [replace(one, teams=9 - one.teams) for one in held]
    second, router = rehearsal.test([GOOD] * (TEST_SIZE - 6))
    recorded = await second.record([*CASELISTS])

    assert (recorded.ready, recorded.calls, recorded.passed_over) == (TEST_SIZE, TEST_SIZE - 6, 1)
    assert len(router.calls) == TEST_SIZE - 6
    assert (rehearsal.directory / "draw.json").read_bytes() == draw
    drawn = rehearsal.drawn()
    assert len(set(drawn)) == TEST_SIZE
    advantages = json.loads(draw)["strata"][0]["order"]
    assert drawn[:2] == advantages[1:3]
    # The page is local and says nothing of the model.
    page = (rehearsal.directory / "page.html").read_text("utf-8")
    assert "scripted-model" not in page and "http://" not in page and "https://" not in page


@pytest.mark.anyio
async def test_a_kind_with_no_position_left_is_made_up_from_the_events_other_kinds(
    rehearsal: Rehearsal,
) -> None:
    ld = rehearsal.reports.positions[Event.LD]
    ld[:] = [one for one in ld if one.kind is not PositionKind.K or one.position_id.endswith("1")]
    policy = sum(one.take for one in STRATA if one.event is Event.POLICY)
    before_k = policy + sum(one.take for one in STRATA if one.event is Event.LD and one.kind.value in EARLIER)
    test, _ = rehearsal.test([*[GOOD] * before_k, NOTHING, *[GOOD] * (TEST_SIZE - before_k)])

    assert (await test.plan([*CASELISTS])).would_send == TEST_SIZE
    recorded = await test.record([*CASELISTS])

    assert (recorded.ready, recorded.passed_over) == (TEST_SIZE, 1)
    of_ld = [one.split("-")[1] for one in rehearsal.drawn() if one.startswith("ld-")]
    assert "k" not in of_ld and of_ld[-1] == "aff" and of_ld.count("aff") == 3


@pytest.mark.anyio
@pytest.mark.parametrize("why", ["a prompt names someone", "over its cap", "too few positions"])
async def test_the_recording_refuses_before_its_first_call(rehearsal: Rehearsal, why: str) -> None:
    policy = rehearsal.reports.positions[Event.POLICY]
    if why == "a prompt names someone":
        # In a position the draw does not reach first: it could be drawn in another's place.
        policy.append(position(Event.POLICY, PositionKind.T, 9, tag="quillmere academy says budgets"))
    elif why == "too few positions":
        policy[:] = policy[:10]
    test, router = rehearsal.test([GOOD] * TEST_SIZE, cap_usd=0.05 if why == "over its cap" else 1.0)

    with pytest.raises(SummaryTestRefused):
        await test.record([*CASELISTS])
    assert router.calls == [] and not rehearsal.directory.exists()


def test_the_draw_alternates_between_the_positions_fewer_and_more_teams_read() -> None:
    teams = {f"p{number}": number for number in range(1, 9)}
    order = fixed_order(teams, Stratum(Event.POLICY, PositionKind.DA, 3))
    assert [teams[one] <= 4 for one in order] == [True, False] * 4
    assert sorted(order) == sorted(teams)


@pytest.mark.parametrize(
    ("not_right", "read", "passed", "can_still_pass"),
    [
        ({}, 20, True, True),
        ({0: {"verdict": Verdict.UNCLEAR}, 1: {"verdict": Verdict.WRONG}}, 20, True, True),
        ({n: {"verdict": Verdict.UNCLEAR} for n in range(3)}, 20, False, False),
        ({4: {"invented": True}}, 20, False, False),
        ({4: {"names_someone": True}}, 20, False, False),
        ({}, 19, False, True),
    ],
    ids=["all right", "18 right", "17 right", "an invented claim", "a name", "one unread"],
)
def test_what_passes(
    rehearsal: Rehearsal, not_right: dict[int, dict[str, Any]], read: int, passed: bool, can_still_pass: bool
) -> None:
    drawn = [f"p{number}" for number in range(TEST_SIZE)]
    plain: dict[str, Any] = {"verdict": Verdict.RIGHT, "invented": False, "names_someone": False}
    marks = [Mark(position_id=drawn[n], **(plain | not_right.get(n, {}))) for n in range(read)]
    # Through the file the page saves, as the coach's marks come back.
    rehearsal.directory.mkdir()
    (rehearsal.directory / "drawn.json").write_text(json.dumps(drawn), "utf-8")
    yes_no = {True: "yes", False: "no"}
    rows = [
        [one.position_id, one.verdict.value, yes_no[one.invented], yes_no[one.names_someone], "a, note"]
        for one in marks
    ]
    saved = rehearsal.directory / "marks.csv"
    lines = [",".join(f'"{cell}"' for cell in row) for row in [list(MARKS_COLUMNS), *rows]]
    saved.write_text("\n".join(lines) + "\n", "utf-8")

    judgment = rehearsal.test()[0].result(saved)

    assert judgment == judged(marks, drawn)
    assert (judgment.passed, judgment.can_still_pass) == (passed, can_still_pass)


def test_marks_of_a_position_that_was_not_drawn_are_refused(rehearsal: Rehearsal) -> None:
    rehearsal.directory.mkdir()
    (rehearsal.directory / "drawn.json").write_text('["p1"]', "utf-8")
    saved = rehearsal.directory / "marks.csv"
    saved.write_text(",".join(MARKS_COLUMNS) + "\np2,right,no,no,\n", "utf-8")
    with pytest.raises(SummaryTestRefused):
        rehearsal.test()[0].result(saved)
