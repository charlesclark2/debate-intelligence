"""A landscape report with the cards no team labelled sorted by a scripted model (`v1-e32-t76`).

Two invented caselists. `tests/fixtures/landscape/synthetic_caselist`, with the two edits of
`../sorted_cards/`, whose README works the expected report out by hand; and `synthetic26`
(:mod:`debate_core.testing.landscape_run`), run whole with its stores, for what is saved and what stops.
"""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import pytest
import yaml
from pydantic import BaseModel

from debate_core.application import landscape_role_stage as stage_module
from debate_core.application.budget import BudgetExceededError
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.landscape_report import LandscapeReportInputs, LandscapeReportService
from debate_core.application.landscape_role_stage import (
    CARD_ROLE_PROMPT_ID,
    CARD_ROLE_VERSION,
    CardRoleStage,
    RoleMode,
    RoleRun,
    RolesNotAccepted,
    RoleWriter,
)
from debate_core.application.landscape_run import (
    LandscapeRunRequest,
    LandscapeRunResult,
    LandscapeRunService,
)
from debate_core.application.landscape_scan import ScanAcceptanceLog
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.landscape_summary_stage import StopReason
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.arguments.landscape.card_role_inputs import (
    CARDS_PER_POSITION,
    CardCopy,
    answer_faults,
    given_roles,
    settled,
)
from debate_core.arguments.landscape.link_chains import SubHeading
from debate_core.arguments.landscape.matcher import tag_words
from debate_core.arguments.landscape.pages import render_report
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import Position, PositionKind
from debate_core.domain.landscape_card_roles import (
    AcceptedRoles,
    AcceptedRolesByEvent,
    CardRole,
    CardRoleAnswers,
    CardRoleRules,
    SavedRole,
    Sureness,
)
from debate_core.domain.landscape_report import ChainRole
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, TaskClass
from debate_core.integrations.landscape.card_role_store import LocalCardRoleStore
from debate_core.integrations.landscape.classification_store import LocalClassificationStore
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository
from debate_core.integrations.local import BLOB_DIRECTORY, FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.landscape_report import read_synthetic_caselist, synthetic_staleness
from debate_core.testing.landscape_run import (
    SYNTHETIC_RUN_CASELIST,
    SYNTHETIC_RUN_TODAY,
    SyntheticRun,
    plant_positions_to_summarize,
    plant_synthetic_run,
)

pytestmark = pytest.mark.anyio

REPOSITORY = Path(__file__).resolve().parents[4]
LANDSCAPE = REPOSITORY / "tests" / "fixtures" / "landscape"
SORTED = LANDSCAPE / "sorted_cards"
MODEL = "scripted-model"
BASIS = AcceptedRoles(prompt_version=CARD_ROLE_VERSION, model_id=MODEL)
ACCEPTED = CardRoleRules(accepted=AcceptedRolesByEvent(policy=BASIS))
SCHOOL, CODE, TOURNAMENT = "Harrowgate Prep", "PX", "Thistle Open"
SCANNED_AS = {"school": SCHOOL, "code": CODE, "tournament": TOURNAMENT}

type Answer = tuple[str, str]


class SortingByTag(ScriptedModelRouter):
    """Answers each card from `answers`, by its tag as sent; `unclear`, a guess, for a tag not there."""

    def __init__(self, answers: Mapping[str, Answer] | None = None, *, fails_at: Exception | None = None):
        super().__init__(model_id=MODEL)
        self._answers = answers or {}
        self._fails_at = fails_at

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        answered = [(one["id"], self._answers.get(one["tag"], ("unclear", "guess"))) for one in _sent(prompt)]
        last = self._fails_at is not None and self.calls
        self.enqueue(
            cast("Exception", self._fails_at)
            if last
            else {"cards": [{"id": of, "role": role, "sure": sure} for of, (role, sure) in answered]}
        )
        return await super().generate_structured(task_class, prompt, schema, params)

    @property
    def asked(self) -> dict[str, list[str]]:
        """The tags sent, by the position's label, in order."""
        found: dict[str, list[str]] = {}
        for call in self.calls:
            tags = [one["tag"] for one in _sent(call.prompt)]
            found.setdefault(str(call.prompt.variables["label"]), []).extend(tags)
        return found


def _sent(prompt: ModelPrompt) -> list[dict[str, Any]]:
    return json.loads(str(prompt.variables["cards"]))


@pytest.fixture(scope="module")
def prompts() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY / "prompts")


def stage_over(
    data_dir: Path,
    prompts: PromptRegistry,
    router: ScriptedModelRouter | None = None,
    *,
    rules: CardRoleRules = ACCEPTED,
    cassettes: Callable[[], Mapping[str, str]] | None = None,
) -> CardRoleStage:
    writer = RoleWriter(
        guard=StructuredOutputGuard(router or SortingByTag(), prompts),
        model_id=MODEL,
        usd_per_1k=(0.001, 0.005),
        cassette_texts=cassettes,
    )
    return CardRoleStage(
        store=LocalCardRoleStore(data_dir),
        rules=rules,
        today=lambda: SYNTHETIC_RUN_TODAY,
        writer_for=lambda _: writer,
    )


# ------------------------------------------------------------------------------------------------
# The report, by the hand-written files
# ------------------------------------------------------------------------------------------------

type CardAt = tuple[str, int]


def _inputs(
    *, headings: Mapping[CardAt, Sequence[str]] | None = None, event: Event | None = None
) -> LandscapeReportInputs:
    """The synthetic caselist, with these cards' headings."""
    inputs = read_synthetic_caselist(LANDSCAPE / "synthetic_caselist")
    changed = headings or {}
    cards = tuple(
        card.model_copy(update={"headings": tuple(new), "heading_answers": (False,) * len(new)})
        if (new := changed.get((card.source_sha256[:2], card.element_index))) is not None
        else card
        for card in inputs.cards
    )
    taxonomy = inputs.taxonomy if event is None else inputs.taxonomy.model_copy(update={"event": event})
    return dataclasses.replace(inputs, cards=cards, taxonomy=taxonomy)


def _edits() -> tuple[dict[CardAt, Sequence[str]], dict[str, Answer]]:
    read = yaml.safe_load((SORTED / "edits.yaml").read_text(encoding="utf-8"))
    return (
        {(one["file"], one["element_index"]): one["headings"] for one in read["cards"]},
        {one["tag"]: (one["role"], one["sure"]) for one in read["answers"]},
    )


async def _sorted(
    stage: CardRoleStage, inputs: LandscapeReportInputs, mode: RoleMode = RoleMode.LIVE
) -> tuple[RoleRun, dict[str, str]]:
    """What the stage gave for the report of `inputs`, and the files of the report made with it."""
    service = LandscapeReportService()
    bundle = service.bundle(inputs, synthetic_staleness())
    reading = SeedReading(
        caselist=inputs.caselist,
        version="",
        topic_id=inputs.taxonomy.topic_id,
        entries=0,
        parsed=0,
        parsed_off_topic=0,
        sources=(),
    )
    ran = await stage.run(
        mode,
        caselist=inputs.caselist,
        snapshot=inputs.through,
        reading=reading,
        taxonomy=inputs.taxonomy,
        copies=bundle.card_copies,
        dry_run=False,
    )
    again = dataclasses.replace(inputs, sorted_roles=ran.sorted_roles)
    return ran, service.bundle(again, synthetic_staleness()).files


def _impact_sections(report_md: str) -> str:
    kept: list[str] = []
    inside = False
    for line in report_md.splitlines(keepends=True):
        if line.startswith(("#### Advantages: impact cards", "#### Disadvantages: impact cards")):
            inside = True
        elif inside and line.startswith(("### ", "## ", "# ")):
            inside = False
        if inside:
            kept.append(line)
    return "".join(kept)


async def test_sorted_cards_are_marked_wherever_they_show_by_the_hand_written_golden(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    headings, answers = _edits()
    router = SortingByTag(answers)
    _, files = await _sorted(stage_over(tmp_path, prompts, router), _inputs(headings=headings))

    report = files["report.md"]
    assert _impact_sections(report) == (SORTED / "impact_sections.md").read_text(encoding="utf-8")
    rows = [line for line in files["impact_cards.csv"].splitlines(keepends=True) if line[0] != "#"]
    assert "".join(rows) == (SORTED / "impact_cards_rows.csv").read_text(encoding="utf-8")
    assert {tag for tags in router.asked.values() for tag in tags} == set(answers)
    (said,) = [line for line in report.splitlines() if line.startswith("* The model (")]
    assert "gave a role to 5 of 5 cards asked about. On 1 of those asked" in said
    assert "3 cards took the role most teams gave. 0 cards had two roles tied" in said
    # An argument's own page, read from report.md, keeps the mark of a sorted framework card.
    strikes = render_report(report, "synthpolicy26").argument("provider-strikes-da")
    assert strikes is not None and "Sorted by AI" in strikes.body_html


async def test_a_card_whose_teams_tie_reaches_no_prompt_and_prints_as_today(
    tmp_path: Path, prompts: PromptRegistry
) -> None:
    # Cluster 14: two teams under a link heading, and with this edit two under an impact heading.
    inputs = _inputs(headings={("b5", 3): ["spending da", "impact"]})
    today = LandscapeReportService().bundle(inputs, synthetic_staleness()).files["report.md"]
    router = SortingByTag({"u premiums are rising now": ("uniqueness", "sure")})

    ran, files = await _sorted(stage_over(tmp_path, prompts, router), inputs)

    assert ran.counts.tied_cards == 1
    tied = "Spending triggers a debt spiral"
    assert tag_words(tied) not in router.asked["Spending DA"]
    rows = [line for line in today.splitlines() if tied in line]
    assert len(rows) >= 2
    assert [line for line in files["report.md"].splitlines() if tied in line] == rows


async def test_the_switch_is_per_event(tmp_path: Path, prompts: PromptRegistry) -> None:
    _, answers = _edits()
    policy, ld = _inputs(event=Event.POLICY), _inputs(event=Event.LD)
    as_today = LandscapeReportService().bundle(ld, synthetic_staleness()).files
    router = SortingByTag(answers)
    stage = stage_over(tmp_path, prompts, router)

    with pytest.raises(RolesNotAccepted):
        await _sorted(stage, ld)
    assert router.calls == []
    _, sorted_files = await _sorted(stage, policy)
    assert "Sorted by AI" in sorted_files["report.md"]
    # The same cards' answers are saved now, and LD's report still does not change.
    assert (await _sorted(stage, ld, RoleMode.SAVED))[1] == as_today


# ------------------------------------------------------------------------------------------------
# Which cards are asked about, and what their answers come to
# ------------------------------------------------------------------------------------------------

LINKS, IMPACTS, NO_ROLE = frozenset({ChainRole.LINK}), frozenset({ChainRole.IMPACT}), frozenset[ChainRole]()


def _copy(cluster: str, team: str, tag: str, **given: Any) -> CardCopy:
    return CardCopy(
        **{
            "key": (f"{team}-{tag}", 0),
            "cluster_id": cluster,
            "teams": frozenset({("Invented School", team)}),
            "kind": PositionKind.DA,
            "roles": NO_ROLE,
            "framework": False,
            "tag": tag,
            "headings": ("harbor da",),
            "sub_headings": (),
            "before": None,
            "after": None,
        }
        | given
    )


def _position(kind: PositionKind = PositionKind.DA) -> Position:
    return Position.model_validate(
        {"id": "harbor-da", "label": "Harbor DA", "kind": kind, "side": "neg" if kind == "da" else "aff"}
    )


def test_only_a_card_no_copy_labels_is_asked_about_and_the_most_given_label_is_every_teams() -> None:
    answering = (SubHeading("at no link", answer=True),)
    copies = [
        _copy("labelled", "AA", "ferries stop", roles=LINKS),
        _copy("labelled", "BB", "the ferries stop"),
        _copy("outvoted", "AA", "ports close", roles=LINKS),
        _copy("outvoted", "BB", "ports close", roles=LINKS),
        _copy("outvoted", "CC", "ports close", roles=IMPACTS),
        _copy("by-its-words", "AA", "extinction outweighs", framework=True),
        _copy("answer", "AA", "no link to ferries", sub_headings=answering),
        _copy("open", "AA", "harbor jobs fall"),
        _copy("too-long", "AA", "word " * 61),
    ]
    found = settled("topic", _position(), copies, tag_words)

    assert [one.cluster_id for one in found.questions] == ["open"]
    roles = {key[0]: (given.roles, given.shown, given.sorted_by_ai) for key, given in found.labelled.items()}
    assert roles == {
        "AA-ferries stop": (LINKS, True, False),
        "BB-the ferries stop": (LINKS, False, False),
        "AA-ports close": (LINKS, True, False),
        "BB-ports close": (LINKS, True, False),
        "CC-ports close": (LINKS, False, False),
    }
    assert (found.labelled_cards, found.tied_cards) == (2, 0)


def test_only_a_positions_forty_most_read_cards_are_asked_about_whatever_order_they_come_in() -> None:
    copies = [_copy(f"{number:03}", "AA", f"harbor claim {number}") for number in range(45)]
    copies.append(_copy("044", "BB", "harbor claim 44"))
    found = settled("topic", _position(), copies, tag_words)

    asked = [one.cluster_id for one in found.questions]
    assert asked == ["044", *(f"{number:03}" for number in range(CARDS_PER_POSITION - 1))]
    assert found.unasked == 5
    backwards = settled("topic", _position(), copies[::-1], tag_words)
    assert backwards.questions == found.questions


def test_a_sorted_row_shows_only_a_copy_with_the_tag_that_was_asked_about() -> None:
    copies = [
        _copy("one", "AA", "Ferries: jobs fall"),
        _copy("one", "BB", "ferries jobs fall!"),
        _copy("one", "CC", "An unrelated line someone typed here"),
    ]
    position = settled("topic", _position(), copies, tag_words)
    given = given_roles(position, {"one": (CardRole.LINK, Sureness.SURE)})

    assert (position.questions[0].asked.tag, position.questions[0].unlike) == ("ferries jobs fall", True)
    assert {key[0]: one.shown for key, one in given.items()} == {
        "AA-Ferries: jobs fall": True,
        "BB-ferries jobs fall!": True,
        "CC-An unrelated line someone typed here": False,
    }
    assert {one.roles for one in given.values()} == {LINKS}


@pytest.mark.parametrize(
    ("role", "sure", "filled"),
    [
        ("link", "likely", True),
        ("link", "guess", False),
        ("answer", "sure", False),
        ("reply", "sure", False),
        ("unclear", "sure", False),
    ],
)
def test_an_answer_a_reply_an_unclear_card_and_a_guess_fill_nothing(
    role: str, sure: str, filled: bool
) -> None:
    position = settled("topic", _position(), [_copy("one", "AA", "harbor jobs fall")], tag_words)
    given = given_roles(position, {"one": (CardRole(role), Sureness(sure))})
    assert bool(given) is filled


@pytest.mark.parametrize(
    ("ids", "role", "allowed"),
    [
        (["c1", "c2"], "link", True),
        (["c1"], "link", False),
        (["c1", "c1"], "link", False),
        (["c1", "c3"], "link", False),
        (["c1", "c2"], "solvency", False),
    ],
    ids=["right", "one missing", "one twice", "an id never sent", "no role of a disadvantage"],
)
def test_an_answer_that_is_not_one_listed_role_a_card_is_refused(
    ids: list[str], role: str, allowed: bool
) -> None:
    cards = [{"id": one, "role": role, "sure": "sure"} for one in ids]
    answer = CardRoleAnswers.model_validate_json(json.dumps({"cards": cards}))
    assert (answer_faults(answer, 2, PositionKind.DA) == ()) is allowed


# ------------------------------------------------------------------------------------------------
# A whole run: what is sent, what is saved, and what stops the calls
# ------------------------------------------------------------------------------------------------

ANSWERS: dict[str, Answer] = {
    "premiums are rising fast": ("uniqueness", "sure"),
    "new spending triggers a crowd out": ("link", "sure"),
    "crowd out tanks the bond market": ("impact", "likely"),
}


@pytest.fixture
def world(tmp_path: Path) -> SyntheticRun:
    planted = plant_synthetic_run(tmp_path)
    plant_positions_to_summarize(planted)
    return planted


async def run(
    world: SyntheticRun,
    stage: CardRoleStage | None,
    mode: RoleMode = RoleMode.SAVED,
    *,
    dry_run: bool = False,
) -> LandscapeRunResult:
    data_dir = world.data_dir
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=BLOB_DIRECTORY.parent)
    service = LandscapeRunService(
        taxonomies=YamlTaxonomyRepository.load(world.config_dir),
        config_dir=world.config_dir,
        parsed_store=LocalParsedStore(data_dir),
        local=LocalEvidence(
            objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
        ),
        suppression=RecordedSuppressionList(local_suppression_list_file(data_dir)),
        classifications=LocalClassificationStore(data_dir),
        objects=objects,
        run_log=None,
        reports_dir=data_dir / "reports" / "landscape",
        acceptances=ScanAcceptanceLog(data_dir / "landscape" / "scan-acceptances"),
        today=lambda: SYNTHETIC_RUN_TODAY,
        card_roles=stage,
    )
    return await service.run(
        LandscapeRunRequest(caselist=SYNTHETIC_RUN_CASELIST, dry_run=dry_run, card_roles=mode)
    )


def saved(world: SyntheticRun) -> list[SavedRole]:
    path = LocalCardRoleStore(world.data_dir).path(SYNTHETIC_RUN_CASELIST)
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    return [SavedRole.model_validate_json(line) for line in lines]


async def test_a_request_holds_the_policys_fields_and_nothing_else(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    router = SortingByTag()
    await run(world, stage_over(world.data_dir, prompts, router), RoleMode.LIVE)

    (spending,) = [one.prompt for one in router.calls if one.prompt.variables["label"] == "Spending DA"]
    assert {name: value for name, value in spending.variables.items() if name != "cards"} == {
        "label": "Spending DA",
        "kind": "disadvantage",
        "run_by": "The negative runs this disadvantage.",
        "description": "Says new spending hurts the economy.",
        "roles": "uniqueness, link, internal_link, impact, framework, answer, reply, unclear",
    }
    # Not "Probability first", a framework card by its words, except as the tag beside another.
    triggers, tanks = "new spending triggers a crowd out", "crowd out tanks the bond market"
    assert _sent(spending) == [
        {"id": "c1", "tag": triggers, "headings": [], "before": None, "after": tanks},
        {"id": "c2", "tag": tanks, "headings": [], "before": triggers, "after": None},
    ]


async def test_with_nothing_accepted_every_file_is_byte_for_byte_as_it_was(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    before = (await run(world, None)).bundle_files
    on = stage_over(world.data_dir, prompts, SortingByTag(ANSWERS))
    # Accepted, and nothing asked yet: the weekly run in the cloud, whose copy holds no answers.
    assert (await run(world, on)).bundle_files == before
    assert (await run(world, on, RoleMode.LIVE)).bundle_files != before

    off = stage_over(world.data_dir, prompts, rules=CardRoleRules())
    assert (await run(world, off)).bundle_files == before
    with pytest.raises(RolesNotAccepted):
        await run(world, off, RoleMode.LIVE)


async def test_an_answer_stands_until_something_it_was_given_for_changes(
    world: SyntheticRun, prompts: PromptRegistry, tmp_path: Path
) -> None:
    first = SortingByTag(ANSWERS)
    dry = await run(world, stage_over(world.data_dir, prompts, first), RoleMode.LIVE, dry_run=True)
    assert dry.card_roles is not None and dry.card_roles.counts.to_ask > 2
    assert first.calls == [] and saved(world) == []
    files = (await run(world, stage_over(world.data_dir, prompts, first), RoleMode.LIVE)).bundle_files
    asked = sum(map(len, first.asked.values()))
    assert len(saved(world)) == asked == dry.card_roles.counts.to_ask

    for mode in (RoleMode.SAVED, RoleMode.LIVE):
        again = SortingByTag()
        unchanged = await run(world, stage_over(world.data_dir, prompts, again), mode)
        assert (again.calls, unchanged.bundle_files) == ([], files)

    taxonomy = next((world.config_dir / "taxonomies").glob("*.yaml"))
    text = taxonomy.read_text("utf-8")
    taxonomy.write_text(text.replace("hurts the economy", "slows the economy"), "utf-8")
    described = SortingByTag(ANSWERS)
    await run(world, stage_over(world.data_dir, prompts, described), RoleMode.LIVE)
    assert list(described.asked) == ["Spending DA"]

    # A tag changed in a file, which changes what stands beside its neighbour too.
    moved = plant_synthetic_run(tmp_path, planted_tags={("neg-one", 1): "Bond buyers leave"})
    plant_positions_to_summarize(moved)
    taxonomy.write_text(text.replace("hurts the economy", "slows the economy"), "utf-8")
    changed = SortingByTag(ANSWERS)
    await run(moved, stage_over(moved.data_dir, prompts, changed), RoleMode.LIVE)
    assert "bond buyers leave" in changed.asked["Spending DA"]
    assert "Costs advantage" not in changed.asked


@pytest.mark.parametrize("field", ["model_id", "prompt_version"])
async def test_an_answer_of_another_model_or_prompt_is_not_shown(
    world: SyntheticRun, prompts: PromptRegistry, field: str
) -> None:
    before = (await run(world, None)).bundle_files
    await run(world, stage_over(world.data_dir, prompts, SortingByTag(ANSWERS)), RoleMode.LIVE)
    older = [one.model_copy(update={field: "0.9.0"}) for one in saved(world)]
    await LocalCardRoleStore(world.data_dir).replace(SYNTHETIC_RUN_CASELIST, older)
    assert (await run(world, stage_over(world.data_dir, prompts))).bundle_files == before


@pytest.mark.parametrize("name", SCANNED_AS.values(), ids=SCANNED_AS)
async def test_a_name_in_a_tag_or_beside_it_is_taken_out_of_every_prompt(
    tmp_path: Path, prompts: PromptRegistry, name: str
) -> None:
    planted = plant_synthetic_run(
        tmp_path,
        planted_tags={
            ("neg-one", 1): f"As {name} argued, lenders leave",
            ("neg-two", 1): f"Orrin 25 told {name} lenders stay",
        },
    )
    plant_positions_to_summarize(planted)
    router = SortingByTag()
    result = await run(planted, stage_over(planted.data_dir, prompts, router), RoleMode.LIVE)

    assert result.card_roles is not None and result.card_roles.counts.stopped_by is None
    cards = [card for call in router.calls for card in _sent(call.prompt)]
    assert "as argued lenders leave" in {card["tag"] for card in cards}
    assert "as argued lenders leave" in {card["after"] for card in cards}
    assert "told lenders stay" in {card["tag"] for card in cards}
    assert not re.search(rf"\b(?:{name}|orrin)\b", json.dumps(cards), re.IGNORECASE)


async def test_a_name_the_scrub_missed_stops_the_stage_before_its_first_call_and_the_report_is_made(
    tmp_path: Path, prompts: PromptRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    planted = plant_synthetic_run(tmp_path, planted_tags={("neg-one", 1): f"At {TOURNAMENT}, lenders leave"})
    plant_positions_to_summarize(planted)

    def takes_nothing_out(text: str, *_: object) -> str:
        return tag_words(text)

    monkeypatch.setattr(stage_module, "card_tag", takes_nothing_out)
    router = SortingByTag()
    result = await run(planted, stage_over(planted.data_dir, prompts, router), RoleMode.LIVE)

    assert result.card_roles is not None
    assert result.card_roles.counts.stopped_by is StopReason.PROMPT_NAMES_SOMEONE
    # The card, and the one it stands beside.
    assert result.card_roles.counts.cards_naming_someone == 2
    assert router.calls == [] and result.written


async def test_a_name_in_a_cassette_stops_a_recording_before_the_next_call(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    router = SortingByTag()

    def cassettes() -> dict[str, str]:
        def one(tag: str) -> str:
            cards = json.dumps([{"id": "c1", "tag": tag}])
            output = {"cards": [{"id": "c1", "role": "link", "sure": "sure"}]}
            request = {"prompt": {"prompt_id": CARD_ROLE_PROMPT_ID, "variables": {"cards": cards}}}
            return json.dumps({"request": request, "response": {"output": output}})

        # As the recorder leaves them: one more file after each call, the first of them clean.
        tags = ["lenders leave", f"{TOURNAMENT} lenders leave".lower()]
        return {f"{number}.json": one(tag) for number, tag in enumerate(tags[: len(router.calls)])}

    planted = world.config_dir / "taxonomies"
    path = next(planted.glob("*.yaml"))
    text = path.read_text("utf-8")
    # A third position with a card of its own, so that there is a call left to stop.
    path.write_text(text.replace("kind: cp", "kind: da"), "utf-8")
    stage = stage_over(world.data_dir, prompts, router, cassettes=cassettes)
    result = await run(world, stage, RoleMode.LIVE)

    assert result.card_roles is not None and result.written
    assert result.card_roles.counts.stopped_by is StopReason.CASSETTE_NAMES_SOMEONE
    assert len(router.calls) == 2


async def test_at_the_cap_the_report_is_made_with_the_answers_it_has(
    world: SyntheticRun, prompts: PromptRegistry
) -> None:
    cap = BudgetExceededError(
        limit_name="per-run", limit_usd=4.0, spent_usd=3.99, ceiling_usd=0.02, model_id=MODEL
    )
    router = SortingByTag(ANSWERS, fails_at=cap)
    result = await run(world, stage_over(world.data_dir, prompts, router), RoleMode.LIVE)

    assert result.card_roles is not None and result.written
    counts = result.card_roles.counts
    assert counts.stopped_by is StopReason.COST_CAP
    assert 0 < counts.asked < counts.to_ask
    assert "Sorted by AI" in result.bundle_files["report.md"]
    # The next live run asks only about the rest.
    rest = SortingByTag(ANSWERS)
    await run(world, stage_over(world.data_dir, prompts, rest), RoleMode.LIVE)
    assert sum(map(len, rest.asked.values())) == counts.to_ask - counts.asked
