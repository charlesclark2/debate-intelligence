"""The tests of a model that sorts cards: what is drawn, what is asked, and what passes (`v1-e32-t76`).

Two invented caselists, each of seven advantages and five DAs with twelve cards apiece, but one DA that has
two. Every tag is a number in words nobody's file holds.
"""

from __future__ import annotations

import dataclasses
import json
import random
import stat
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from debate_core.application.landscape_role_stage import (
    RoleCounts,
    RoleMaterial,
    RoleNames,
    RoleRun,
    RoleWriter,
)
from debate_core.application.landscape_role_trial import (
    FrameworkTags,
    RoleTest,
    RoleTestDraw,
    RoleTestRefused,
    SortingModel,
    framework_tags,
)
from debate_core.application.landscape_run import LandscapeRunRequest, LandscapeRunResult
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.arguments.landscape.card_role_inputs import CardCopy, settled
from debate_core.arguments.landscape.link_chains import SubHeading
from debate_core.arguments.landscape.matcher import tag_words
from debate_core.arguments.landscape.role_test_draw import (
    CoachPick,
    Score,
    Verdict,
    coach_draw,
    free_cards,
    free_draw,
    scored,
    verdict,
)
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import Position, PositionKind
from debate_core.domain.landscape_card_roles import CardRole, Sureness
from debate_core.domain.landscape_report import ChainRole
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter

pytestmark = pytest.mark.anyio

REPOSITORY = Path(__file__).resolve().parents[4]
POLICY, LD = "synthpolicy27", "synthld27"
WEEK = date(2026, 12, 29)
FRAMEWORK = "harbor lives weigh more than harbor wages"


def _copy(tag: str, kind: PositionKind, *roles: ChainRole, heading: str | None = None) -> CardCopy:
    return CardCopy(
        key=(f"file of {tag}", 0),
        cluster_id=f"cluster of {tag}",
        teams=frozenset({("Invented School", "AA")}),
        kind=kind,
        roles=frozenset(roles),
        framework=False,
        tag=tag,
        headings=(),
        sub_headings=(SubHeading(heading, answer=False),) if heading else (),
        before=None,
        after=None,
    )


def _material(caselist: str, event: Event, week: date = WEEK) -> RoleMaterial:
    copies: dict[str, tuple[CardCopy, ...]] = {}
    positions: list[Position] = []
    for kind, count in ((PositionKind.ADVANTAGE, 7), (PositionKind.DA, 5)):
        for number in range(count):
            of = f"{event.value.lower()}-{kind.value}-{number}"
            side = "neg" if kind is PositionKind.DA else "aff"
            positions.append(
                Position.model_validate({"id": of, "label": f"Made-up {of}", "kind": kind, "side": side})
            )
            cards = 2 if (kind, number) == (PositionKind.DA, 4) else 12
            copies[of] = (
                *(_copy(f"{of} harbor claim {one}", kind) for one in range(cards)),
                _copy(f"Link: {of} ferries stop running", kind, ChainRole.LINK),
            )
    advantage = f"{event.value.lower()}-advantage-0"
    copies[advantage] = (*copies[advantage], _copy(FRAMEWORK, PositionKind.ADVANTAGE))
    return RoleMaterial(
        caselist=caselist,
        snapshot=week,
        topic_id="synthetic-topic",
        event=event,
        positions=tuple(settled("synthetic-topic", one, copies[one.id], tag_words) for one in positions),
        copies=copies,
        scrub=tag_words,
        names=RoleNames(schools={"Invented School": ("AA",)}, tournaments=()),
    )


class Reports:
    """What a dry run of each caselist gives the test."""

    def __init__(self) -> None:
        self.materials = {POLICY: _material(POLICY, Event.POLICY), LD: _material(LD, Event.LD)}

    async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult:
        assert request.dry_run and not request.publish
        ran = RoleRun(None, RoleCounts(), self.materials[request.caselist])
        return cast("LandscapeRunResult", SimpleNamespace(card_roles=ran))


class Model(ScriptedModelRouter):
    """Calls every card a link, but the `unsure` ones, and the framework card what it is told to."""

    def __init__(self, framework: str = "framework") -> None:
        super().__init__(model_id="scripted-model")
        self._framework = framework

    async def generate_structured(self, task_class: Any, prompt: Any, schema: Any, params: Any = None) -> Any:
        cards = json.loads(str(prompt.variables["cards"]))
        answers = [
            {"id": one["id"], "role": self._framework if one["tag"] == FRAMEWORK else "link", "sure": "sure"}
            for one in cards
        ]
        self.enqueue({"cards": answers})
        return await super().generate_structured(task_class, prompt, schema, params)

    @property
    def sent(self) -> list[dict[str, Any]]:
        return [one for call in self.calls for one in json.loads(str(call.prompt.variables["cards"]))]


@pytest.fixture(scope="module")
def prompts() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY / "prompts")


def _test(directory: Path, prompts: PromptRegistry, reports: Reports, router: Model) -> RoleTest:
    return RoleTest(
        runner=reports,
        writer_for=lambda model_id: RoleWriter(
            guard=StructuredOutputGuard(router, prompts), model_id=model_id, usd_per_1k=(0.0011, 0.0055)
        ),
        directory=directory,
    )


TAGS = FrameworkTags(by_words=(), by_meaning=((FRAMEWORK, frozenset({PositionKind.ADVANTAGE})),))


async def _draw(test: RoleTest) -> RoleTestDraw:
    return await test.draw([POLICY, LD], TAGS)


def _picks(path: Path, directory: Path, page: int, roles: Mapping[int, str] | None = None) -> Path:
    """The coach's file for `page`: every card a link, but those `roles` says, by place."""
    cards = [one for one in json.loads((directory / "draw.json").read_text())["cards"] if one["page"] == page]
    rows = [f"{one['id']},{(roles or {}).get(at, 'link')}," for at, one in enumerate(cards)]
    path.write_text("\n".join(["id,role,second", *rows]) + "\n", "utf-8")
    return path


# ------------------------------------------------------------------------------------------------
# The draw
# ------------------------------------------------------------------------------------------------


async def test_the_draw_asks_nobody_and_its_page_holds_what_the_model_is_sent_and_no_answer(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    router = Model()
    test = _test(tmp_path, prompts, Reports(), router)
    drawn = await _draw(test)

    assert router.calls == []
    assert (drawn.coach_cards, drawn.framework_by_meaning, drawn.weeks) == (
        120,
        1,
        {POLICY: "2026-12-29", LD: "2026-12-29"},
    )
    page = drawn.page.read_text("utf-8")
    data = json.loads(page.partition('id="data">')[2].partition("</script>")[0])
    assert len(data["cards"]) == 60
    assert {key for one in data["cards"] for key in one} == {
        *("id", "event", "label", "kind", "runBy", "description"),
        *("tag", "headings", "before", "after"),
    }
    names = {kind: [one["name"] for one in choices] for kind, choices in data["choices"].items()}
    assert names["da"][-2:] == [
        "Answer: the affirmative's argument against this DA",
        "Reply: the negative defends its DA",
    ]
    assert names["advantage"][-2:] == [
        "Answer: the negative's argument against this advantage",
        "Reply: the affirmative defends its advantage",
    ]
    assert (
        dict(data["definitions"])["solvency"] == "the plan works: it fixes the harm, or can be carried out."
    )
    # The second page waits, and the draw itself keeps no tag.
    assert sorted(one.name for one in tmp_path.iterdir()) == ["draw.json", "page-1.html", "page-2.not-open"]
    assert "harbor" not in (tmp_path / "draw.json").read_text("utf-8")
    assert {stat.S_IMODE(one.stat().st_mode) for one in tmp_path.iterdir()} == {0o600}
    with pytest.raises(RoleTestRefused, match="never made twice"):
        await _draw(test)


async def test_a_framework_tag_the_file_cut_short_is_found_and_one_no_card_has_is_counted(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    advantages = frozenset({PositionKind.ADVANTAGE})
    long = f"{FRAMEWORK} {'because harbor lives come before wages ' * 6}".strip()
    reports = Reports()
    held = reports.materials[POLICY]
    of = held.positions[0].position.id
    copies = dict(held.copies) | {of: (*held.copies[of], _copy(long, PositionKind.ADVANTAGE))}
    reports.materials[POLICY] = dataclasses.replace(held, copies=copies)
    tags = FrameworkTags(
        by_words=((long[:197], advantages),),
        by_meaning=((FRAMEWORK, advantages), ("harbor lives weigh", advantages)),
    )

    drawn = await _test(tmp_path, prompts, reports, Model()).draw([POLICY, LD], tags)

    assert (drawn.framework_by_words, drawn.framework_by_meaning, drawn.framework_missing) == (1, 1, 1)
    # What the report would ask about, by caselist: 12 cards of 11 positions and 2 of the last, and one more.
    assert {of: one.asked for of, one in drawn.reports.items()} == {POLICY: 135, LD: 135}


def test_each_page_takes_its_shares_three_a_position_and_a_short_one_gives_its_place_to_the_next() -> None:
    def questions(shuffle: bool) -> dict[Any, Any]:
        found: dict[Any, Any] = {}
        for event, caselist in ((Event.POLICY, POLICY), (Event.LD, LD)):
            listed = list(_material(caselist, event).positions)
            if shuffle:
                random.Random(7).shuffle(listed)
            for one in listed:
                found.setdefault((event, one.position.kind), {})[one.position.id] = one.questions
        return found

    drawn = coach_draw(questions(shuffle=False))

    assert coach_draw(questions(shuffle=True)) == drawn
    for page in drawn.pages:
        kinds = Counter((event, one.position_id.split("-")[1]) for event, one in page)
        assert kinds == {
            (Event.POLICY, "advantage"): 18,
            (Event.POLICY, "da"): 12,
            (Event.LD, "advantage"): 18,
            (Event.LD, "da"): 12,
        }
        assert max(Counter(one.position_id for _, one in page).values()) == 3
    both = [one.asked.digest for page in drawn.pages for _, one in page]
    assert len(set(both)) == 120
    assert dict(drawn.short) == {"policy-da-4": 2, "ld-da-4": 2}


def test_the_free_test_takes_the_label_out_and_leaves_out_what_teams_disagree_on() -> None:
    da = PositionKind.DA
    copies = [
        _copy("Link: the ferries stop running today", da, ChainRole.LINK),
        _copy("U: harbor jobs are rising now", da, ChainRole.UNIQUENESS, heading="uniqueness 2nc"),
        _copy("Internal link: wages fall", da, ChainRole.INTERNAL_LINK),
        _copy("Extinction from harbor fires everywhere", da, ChainRole.IMPACT),
        _copy("Harbor fires reach the city", da, ChainRole.IMPACT, heading="impact"),
        _copy("Port debt spreads very quickly", da, ChainRole.LINK),
        _copy("port debt spreads very quickly!", da, ChainRole.IMPACT, heading="impact"),
        _copy("Harbor claim nobody labelled here", da),
    ]
    found = free_cards(Event.POLICY, "harbor-da", copies, tag_words)

    assert [(one.label.value, one.asked.tag, one.asked.headings) for one in found] == [
        # Not "wages fall", two words once its label is out; nor the extinction card, which no team labelled.
        ("impact", "harbor fires reach the city", ()),
        ("uniqueness", "harbor jobs are rising now", ("2nc",)),
        ("link", "the ferries stop running today", ()),
    ]


def test_the_free_test_sends_no_more_labelled_cards_than_the_policy_leaves_and_none_of_the_coachs() -> None:
    numbers = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
    cards = [
        card
        for role, what in ((ChainRole.LINK, "ferries"), (ChainRole.UNIQUENESS, "wages"))
        for card in free_cards(
            Event.POLICY,
            "harbor-da",
            [_copy(f"harbor {what} claim number {n}", PositionKind.DA, role) for n in numbers],
            tag_words,
        )
    ]
    coachs = cards[0].asked.tag

    drawn = free_draw(cards, apart_from=[coachs], most=7)

    # As many of each role, so six and not seven.
    assert Counter(one.label for one in drawn) == {ChainRole.LINK: 3, ChainRole.UNIQUENESS: 3}
    assert len(free_draw(cards, apart_from=[coachs], most=300)) == 19
    assert coachs not in {one.asked.tag for one in free_draw(cards, apart_from=[coachs], most=300)}


async def test_a_framework_card_its_team_labelled_counts_toward_the_policys_limit(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    reports = Reports()
    held = reports.materials[POLICY]
    before = await _draw(_test(tmp_path / "before", prompts, reports, Model()))
    of = held.positions[0].position.id
    labelled = _copy("harbor lives matter before any wage", PositionKind.ADVANTAGE, ChainRole.SOLVENCY)
    # Two roles, so the free test leaves it out and only the framework list draws it.
    labelled = dataclasses.replace(labelled, roles=frozenset({ChainRole.SOLVENCY, ChainRole.LINK}))
    copies = dict(held.copies) | {of: (*held.copies[of], labelled)}
    reports.materials[POLICY] = dataclasses.replace(held, copies=copies)
    tags = FrameworkTags(
        by_words=(("harbor lives matter before any wage", frozenset({PositionKind.ADVANTAGE})),),
        by_meaning=TAGS.by_meaning,
    )

    drawn = await _test(tmp_path / "after", prompts, reports, Model()).draw([POLICY, LD], tags)

    assert drawn.labelled_cards == before.labelled_cards + 1


def test_the_pms_framework_file_is_read_by_its_policy_tables_of_sections_one_and_three() -> None:
    row = "| 2 | 3 | 1 | no | {under} | {tag} |"
    text = "\n".join(
        [
            *("## 1. By the words", "### Policy: 1 tags", row.format(under="adv", tag="Harbors first!")),
            *("### LD: 1 tags", row.format(under="DA", tag="An LD tag")),
            *("## 2. Either", "### Policy: 1 tags", row.format(under="DA", tag="Either way")),
            *("## 3. By meaning", "### Policy: 1 tags", "| Teams | Cards | a | b | Under | Tag |"),
            row.format(under="DA/adv", tag="Weigh the harbor"),
        ]
    )
    assert framework_tags(text) == FrameworkTags(
        by_words=(("harbors first", frozenset({PositionKind.ADVANTAGE})),),
        by_meaning=(("weigh the harbor", frozenset({PositionKind.DA, PositionKind.ADVANTAGE})),),
    )


# ------------------------------------------------------------------------------------------------
# The recording and the score
# ------------------------------------------------------------------------------------------------


async def test_a_recording_asks_each_card_once_from_the_week_it_was_drawn_from(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    reports, router = Reports(), Model()
    test = _test(tmp_path, prompts, reports, router)
    drawn = await _draw(test)

    later = _material(LD, Event.LD, date(2027, 1, 5))
    reports.materials[LD], as_drawn = later, reports.materials[LD]
    with pytest.raises(RoleTestRefused, match="2027-01-05"):
        await test.record(SortingModel.HAIKU)
    changed = dataclasses.replace(as_drawn, copies=dict(as_drawn.copies) | {"ld-da-1": ()})
    reports.materials[LD] = changed
    with pytest.raises(RoleTestRefused, match="not in this copy"):
        await test.record(SortingModel.HAIKU)
    assert router.calls == []

    reports.materials[LD] = as_drawn
    recorded = await test.record(SortingModel.HAIKU)
    assert recorded.answered == recorded.cards
    assert len(router.sent) == drawn.to_ask
    # No label reaches the model: "Link: ..." is sent without its first word.
    assert not any("link" in one["tag"] for one in router.sent)
    again = await test.record(SortingModel.HAIKU)
    assert (again.asked, len(router.sent)) == (0, drawn.to_ask)


@pytest.mark.parametrize(
    ("wrong", "framework", "expected"),
    [
        (range(4), "framework", Verdict.PASS),
        (range(5), "framework", Verdict.SECOND_PAGE),
        (range(13), "framework", Verdict.SECOND_PAGE),
        (range(14), "framework", Verdict.FAIL),
    ],
    ids=["93 percent", "91", "78", "76"],
)
async def test_the_second_page_opens_only_between_the_two_marks_and_sonnet_only_after_haiku_fails(
    tmp_path: Path, prompts: PromptRegistry, wrong: Sequence[int], framework: str, expected: Verdict
) -> None:
    test = _test(tmp_path, prompts, Reports(), Model(framework))
    await _draw(test)
    await test.record(SortingModel.HAIKU)
    first = _picks(tmp_path / "first.csv", tmp_path, 1, dict.fromkeys(wrong, "impact"))

    score = test.score(SortingModel.HAIKU, [first])

    assert score.verdict is expected
    opened = tmp_path / "page-2.html"
    assert opened.exists() is (expected is Verdict.SECOND_PAGE) is (score.second_page is not None)
    if expected is Verdict.FAIL:
        assert (await test.record(SortingModel.SONNET)).asked > 0
        return
    with pytest.raises(RoleTestRefused, match="only after a score"):
        await test.record(SortingModel.SONNET)
    if expected is Verdict.SECOND_PAGE:
        # 5 or 13 wrong of the first 60, and none of the second: 96% and 89% of both.
        second = _picks(tmp_path / "second.csv", tmp_path, 2)
        assert test.score(SortingModel.HAIKU, [first, second]).verdict is Verdict.PASS


async def test_more_than_two_framework_tags_called_an_impact_fail_the_model(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    test = _test(tmp_path, prompts, Reports(), Model("impact"))
    advantages = frozenset({PositionKind.ADVANTAGE})
    # The same card three times over stands for three tags.
    await test.draw([POLICY, LD], FrameworkTags(by_words=(), by_meaning=((FRAMEWORK, advantages),) * 3))
    await test.record(SortingModel.HAIKU)
    score = test.score(SortingModel.HAIKU, [_picks(tmp_path / "first.csv", tmp_path, 1)])
    assert (score.framework_as_impact, score.pages[0].percent >= 93) == (3, True)
    assert (score.verdict, score.events_on) == (Verdict.FAIL, ())


async def test_an_event_under_three_quarters_right_stays_off_though_the_model_passed(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    test = _test(tmp_path, prompts, Reports(), Model())
    await _draw(test)
    await test.record(SortingModel.HAIKU)
    # LD's 30 come first on each page. 8 wrong on each leave LD at 73%, and both pages at 87%.
    wrong = dict.fromkeys(range(8), "impact")
    picks = [_picks(tmp_path / f"{page}.csv", tmp_path, page, wrong) for page in (1, 2)]
    score = test.score(SortingModel.HAIKU, picks)
    assert (score.verdict, score.events_on) == (Verdict.PASS, (Event.POLICY,))


def test_what_counts_as_answered_and_as_right() -> None:
    link, impact = CardRole.LINK, CardRole.IMPACT
    sure, guess = Sureness.SURE, Sureness.GUESS

    def one(picked: set[CardRole], role: CardRole | None, how: Sureness | None) -> tuple[int, int]:
        score = scored([(CoachPick(frozenset(picked)), (role, how))])
        return score.answered, score.right

    assert one({link}, link, sure) == (1, 1)
    assert one({link, impact}, impact, sure) == (1, 1)
    assert one({link}, impact, sure) == (1, 0)
    # "Can't tell" and an answer: it would have been printed.
    assert one(set(), link, sure) == (1, 0)
    assert one({CardRole.ANSWER}, CardRole.REPLY, sure) == (1, 1)
    assert (
        one({link}, link, guess) == one({link}, CardRole.UNCLEAR, sure) == one({link}, None, None) == (0, 0)
    )


def test_a_model_that_answers_too_few_fails_however_right_it_is() -> None:
    assert verdict(Score(60, 44, 44), None) is Verdict.FAIL
    assert verdict(Score(60, 45, 45), None) is Verdict.PASS
    assert verdict(Score(60, 50, 45), Score(120, 89, 84)) is Verdict.FAIL
    assert verdict(Score(60, 50, 45), Score(120, 100, 85)) is Verdict.PASS
    assert verdict(Score(60, 50, 45), Score(120, 100, 84)) is Verdict.FAIL
