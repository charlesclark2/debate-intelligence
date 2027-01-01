"""The tests of a model that sorts cards: drawn, recorded and scored (`v1-e32-t76`).

Three steps, over the newest reports of one Policy and one LD caselist, each built by a dry run:

1. :meth:`RoleTest.draw` calls nothing. It draws the coach's two pages, the free test and the framework
   cards, writes the coach's first page, and says what asking would cost. The draw is saved with the week
   each caselist was read through. It happens once.
2. :meth:`RoleTest.record` asks one model about every card drawn, all its runs together under
   :data:`ROLE_TEST_CAP_USD`. It reads the cards again, and refuses a copy of another week. Claude Haiku 4.5
   goes first; Claude Sonnet 4.6 is refused until a score says Haiku failed.
3. :meth:`RoleTest.score` counts the coach's picks against the answers, and opens the second page only when
   the first leaves the result open.

Each prints counts and position ids, never a tag. What is drawn and what passes is
:mod:`debate_core.arguments.landscape.role_test_draw`'s.

The files are in `<data dir>/landscape/card_role_test/`. The draw and the answers hold digests. The pages and
the cassettes hold scrubbed tags of both caselists. The operator deletes the directory once the PM has the
counts, and a removal's block deletes it whole.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Final, Protocol, cast

from debate_core.application.errors import DomainError
from debate_core.application.landscape_role_stage import (
    CARD_ROLE_VERSION,
    Answers,
    RoleBatch,
    RoleMaterial,
    RoleMode,
    RoleNames,
    RoleWriter,
    ask_batches,
    batches,
)
from debate_core.application.landscape_run import LandscapeRunRequest, LandscapeRunResult
from debate_core.application.landscape_summary_stage import StopReason
from debate_core.arguments.landscape.card_role_inputs import AskedCard, CardCopy
from debate_core.arguments.landscape.matcher import tag_words
from debate_core.arguments.landscape.role_test_draw import (
    CANT_TELL,
    DRAW_SEED,
    EVENT_MARK,
    MOST_FRAMEWORK_AS_IMPACT,
    MOST_LABELLED_CARDS,
    PAGE_SIZE,
    PAGES,
    Answered,
    CoachPick,
    Score,
    Verdict,
    coach_draw,
    free_cards,
    free_draw,
    label_taken_out,
    same_choice,
    scored,
    verdict,
)
from debate_core.arguments.landscape.role_test_page import PICKS_COLUMNS, PageCard, role_test_page
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import PositionKind
from debate_core.domain.landscape_card_roles import CardRole, Sureness

__all__ = [
    "CARD_ROLE_TEST_DIRECTORY",
    "ROLE_TEST_CAP_USD",
    "ROLE_TEST_RUN_ID",
    "FrameworkTags",
    "LandscapeRunner",
    "ReportCards",
    "RoleTest",
    "RoleTestDraw",
    "RoleTestRecording",
    "RoleTestRefused",
    "RoleTestScore",
    "SortingModel",
    "framework_tags",
]

CARD_ROLE_TEST_DIRECTORY: Final = "card_role_test"
ROLE_TEST_CAP_USD: Final = 3.00
"""The most both tests may cost together, on both models (the PM's ruling of 2027-01-01)."""
ROLE_TEST_RUN_ID: Final = "card-role-test-2027-01-01"
"""The one budget run every recording counts as, so the cap holds over all of them."""

DRAW_FILE: Final = "draw.json"


class SortingModel(StrEnum):
    """Which model a recording asks. Haiku first: Sonnet costs three times as much."""

    HAIKU = "haiku"
    SONNET = "sonnet"

    @property
    def model_id(self) -> str:
        return _MODEL_IDS[self]


_MODEL_IDS: Final = {
    SortingModel.HAIKU: "anthropic.claude-haiku-4-5-20251001-v1:0",
    SortingModel.SONNET: "anthropic.claude-sonnet-4-6",
}


class RoleTestRefused(DomainError):
    """The test can't go on as asked. The message holds counts only."""


class LandscapeRunner(Protocol):
    async def run(self, request: LandscapeRunRequest) -> LandscapeRunResult: ...


class _Group(StrEnum):
    COACH = "coach"
    FREE = "free"
    BY_MEANING = "framework_by_meaning"
    BY_WORDS = "framework_by_words"


@dataclass(frozen=True, slots=True)
class FrameworkTags:
    """`v1-e32-t75`'s Policy lists, each tag with the kinds of position it stands under."""

    by_words: tuple[tuple[str, frozenset[PositionKind]], ...] = field(repr=False)
    by_meaning: tuple[tuple[str, frozenset[PositionKind]], ...] = field(repr=False)


_KINDS: Final = {"adv": PositionKind.ADVANTAGE, "DA": PositionKind.DA}


_CUT: Final = 180
"""The file cuts a tag at 200 characters, which leaves at least this many of its words' letters: a listed tag
this long may be the beginning of a card's tag. No two tags share so long a beginning by chance."""


def framework_tags(text: str) -> FrameworkTags:
    """The PM's private file of framework tags: its sections 1 and 3, and in each the Policy table, whose
    rows end with the kinds and the tag."""
    found: defaultdict[str, list[tuple[str, frozenset[PositionKind]]]] = defaultdict(list)
    section = event = ""
    for line in text.splitlines():
        if line.startswith("## "):
            section, event = line[3:5], ""
        elif line.startswith("### "):
            event = line[4:].partition(":")[0]
        elif event == "Policy" and re.match(r"\| *\d", line):
            *_, under, tag, _ = (cell.strip() for cell in line.split("|"))
            found[section].append((tag_words(tag), frozenset(_KINDS[one] for one in under.split("/"))))
    return FrameworkTags(by_words=tuple(found["1."]), by_meaning=tuple(found["3."]))


@dataclass(frozen=True, slots=True)
class _Item:
    """One drawn card, as the draw keeps it: digests and ids, never a tag."""

    id: str
    group: _Group
    page: int | None
    caselist: str
    event: Event
    kind: PositionKind
    position_id: str
    card: str
    label: str | None
    """The free test's: what its teams call it."""

    @property
    def asked_as(self) -> _AskedAs:
        return (self.caselist, self.position_id, self.card)

    def as_json(self) -> dict[str, object]:
        return {
            "id": self.id,
            "group": self.group.value,
            "page": self.page,
            "caselist": self.caselist,
            "event": self.event.value,
            "kind": self.kind.value,
            "position": self.position_id,
            "card": self.card,
            "label": self.label,
        }

    @classmethod
    def of_json(cls, held: Mapping[str, Any]) -> _Item:
        return cls(
            id=held["id"],
            group=_Group(held["group"]),
            page=held["page"],
            caselist=held["caselist"],
            event=Event(held["event"]),
            kind=PositionKind(held["kind"]),
            position_id=held["position"],
            card=held["card"],
            label=held["label"],
        )


type _AskedAs = tuple[str, str, str]
"""A caselist, a position and a card's digest: a card in two groups is asked about once."""


@dataclass(frozen=True, slots=True)
class ReportCards:
    """What one caselist's report would ask about, as numbers."""

    asked: int
    unlike_tags: int
    """Of the asked cards, those with a copy whose tag shares under half its words with the asked tag."""
    tied: int
    """Labelled cards never asked about, since two roles have the most teams."""


@dataclass(frozen=True, slots=True)
class RoleTestDraw:
    """What was drawn, as numbers."""

    weeks: Mapping[str, str]
    reports: Mapping[str, ReportCards]
    coach_cards: int
    short: tuple[tuple[str, int], ...]
    """Positions whose turn came when they had no card left, with how many each gave the coach's pages."""
    free_cards: Mapping[str, int]
    """By event, kind and role."""
    framework_by_meaning: int
    framework_by_words: int
    framework_missing: int
    """Tags of the PM's file, by words or by meaning, that no card of the drawn week has."""
    labelled_cards: int
    """Of all drawn, those some team labelled: at most the policy's 300."""
    to_ask: int
    calls: int
    likely_usd: Mapping[str, float]
    most_usd: Mapping[str, float]
    page: Path


@dataclass(frozen=True, slots=True)
class RoleTestRecording:
    model: SortingModel
    cards: int
    answered: int
    """Of the cards, those with an answer saved, in this run or an earlier one."""
    asked: int
    refused: int
    calls: int
    stopped_by: StopReason | None


@dataclass(frozen=True, slots=True)
class RoleTestScore:
    """One model against the coach's picks and the two lists. Counts only."""

    model: SortingModel
    verdict: Verdict
    pages: tuple[Score, ...]
    together: Score
    by_event: Mapping[Event, Score]
    framework_as_impact: int
    framework_by_meaning: int
    by_words_as_impact: int
    framework_by_words: int
    free: Mapping[tuple[str, str], Mapping[str, int]]
    """What the model calls the cards of each event, kind and label."""
    second_page: Path | None

    @property
    def events_on(self) -> tuple[Event, ...]:
        """The events that may be switched on: none unless the model passed."""
        if self.verdict is not Verdict.PASS:
            return ()
        return tuple(event for event, score in self.by_event.items() if score.at_least(EVENT_MARK))


class RoleTest:
    def __init__(
        self, *, runner: LandscapeRunner, writer_for: Callable[[str], RoleWriter], directory: Path
    ) -> None:
        self._runner = runner
        self._writer_for = writer_for
        self._directory = directory

    # 1. The draw ------------------------------------------------------------------------------------

    async def draw(self, caselists: Sequence[str], framework: FrameworkTags) -> RoleTestDraw:
        if (self._directory / DRAW_FILE).exists():
            raise RoleTestRefused(
                "the cards are drawn already, and a draw is never made twice; the coach's page is beside it"
            )
        materials = await self._materials(caselists)
        by_event = {material.event: material for material in materials.values() if material.event is not None}
        positions = {
            (event, one.position.id): one.position
            for event, material in by_event.items()
            for one in material.positions
        }
        coach = coach_draw(
            {
                (event, kind): {
                    one.position.id: one.questions
                    for one in material.positions
                    if one.position.kind is kind and one.questions
                }
                for event, material in by_event.items()
                for kind in _KINDS.values()
            }
        )
        if any(len(page) != PAGE_SIZE for page in coach.pages):
            held = sum(map(len, coach.pages))
            raise RoleTestRefused(f"the reports hold {held} of the {PAGES * PAGE_SIZE} cards the coach sorts")

        items: list[_Item] = []
        labelled: set[_AskedAs] = set()

        def add(
            group: _Group, event: Event, of: str, card: AskedCard, page: int | None, label: str | None
        ) -> _Item:
            item = _Item(
                id=f"c{len(items) + 1:03}",
                group=group,
                page=page,
                caselist=by_event[event].caselist,
                event=event,
                kind=positions[event, of].kind,
                position_id=of,
                card=card.digest,
                label=label,
            )
            items.append(item)
            return item

        pages: list[list[PageCard]] = []
        for number, page in enumerate(coach.pages, start=1):
            pages.append([])
            for event, one in page:
                item = add(_Group.COACH, event, one.position_id, one.asked, number, None)
                pages[-1].append(PageCard(item.id, event, positions[event, one.position_id], one.asked))
        policy = by_event[Event.POLICY]
        missing = 0
        for group, tags in (
            (_Group.BY_MEANING, framework.by_meaning),
            (_Group.BY_WORDS, framework.by_words),
        ):
            for tag, kinds in tags:
                found = _framework_card(policy, tag, kinds)
                if found is None:
                    missing += 1
                else:
                    of, card, has_label = found
                    item = add(group, Event.POLICY, of, card, None, None)
                    if has_label:
                        labelled.add(item.asked_as)
        free = free_draw(
            (
                card
                for event, material in by_event.items()
                for of, copies in material.copies.items()
                for card in free_cards(event, of, copies, material.scrub)
            ),
            apart_from=(one.asked.tag for page in coach.pages for _, one in page),
            most=MOST_LABELLED_CARDS - len(labelled),
        )
        for one in free:
            item = add(_Group.FREE, one.event, one.position_id, one.asked, None, one.label.value)
            labelled.add(item.asked_as)

        wanted = self._batches(items, materials)
        naming = sum(names.naming(batch.cards) for batch, _, names in wanted)
        if naming:
            raise RoleTestRefused(f"{naming} card(s) name a school, a team code or a tournament")
        writers = {model: self._writer_for(model.model_id) for model in SortingModel}
        definitions = _definitions(wanted[0][0], writers[SortingModel.HAIKU])
        for number, cards in enumerate(pages, start=1):
            _write(self._page(number, opened=number == 1), role_test_page(number, cards, definitions))
        weeks = {of: material.snapshot.isoformat() for of, material in materials.items()}
        document = {
            "seed": DRAW_SEED,
            "prompt_version": CARD_ROLE_VERSION,
            "weeks": weeks,
            "cards": [one.as_json() for one in items],
        }
        _write(self._directory / DRAW_FILE, json.dumps(document, indent=1) + "\n")
        return RoleTestDraw(
            weeks=weeks,
            reports={
                of: ReportCards(
                    asked=sum(len(one.questions) for one in material.positions),
                    unlike_tags=sum(asked.unlike for one in material.positions for asked in one.questions),
                    tied=sum(one.tied_cards for one in material.positions),
                )
                for of, material in materials.items()
            },
            coach_cards=sum(map(len, pages)),
            short=coach.short,
            free_cards=Counter(f"{one.event.value} {one.kind.value} {one.label.value}" for one in free),
            framework_by_meaning=sum(one.group is _Group.BY_MEANING for one in items),
            framework_by_words=sum(one.group is _Group.BY_WORDS for one in items),
            framework_missing=missing,
            labelled_cards=len(labelled),
            to_ask=len({one.asked_as for one in items}),
            calls=len(wanted),
            likely_usd={
                model.value: sum(writer.likely_usd(batch) for batch, _, _ in wanted)
                for model, writer in writers.items()
            },
            most_usd={
                model.value: sum(writer.most_usd(batch) for batch, _, _ in wanted)
                for model, writer in writers.items()
            },
            page=self._page(1, opened=True),
        )

    # 2. The recording -------------------------------------------------------------------------------

    async def record(self, model: SortingModel) -> RoleTestRecording:
        weeks, items = self._drawn()
        if model is SortingModel.SONNET and self._passed(SortingModel.HAIKU) is not False:
            raise RoleTestRefused(
                "Claude Sonnet 4.6 is asked only after a score says Claude Haiku 4.5 failed"
            )
        kept = self._answers(model)
        waiting = [one for one in items if one.asked_as not in kept]
        if not waiting:
            return RoleTestRecording(model, len(items), len(items), 0, 0, 0, None)
        materials = await self._materials(list(weeks))
        for of, material in materials.items():
            if material.snapshot.isoformat() != weeks[of]:
                raise RoleTestRefused(
                    f"the cards were drawn from {of} through {weeks[of]}, and this copy's newest week is "
                    f"{material.snapshot.isoformat()}; nothing was asked"
                )
        wanted = self._batches(waiting, materials)
        if any(names.naming(batch.cards) for batch, _, names in wanted):
            raise RoleTestRefused("a card names a school, a team code or a tournament; nothing was asked")

        async def keep(at: int, answers: Answers) -> None:
            batch, caselist, _ = wanted[at]
            for card, answer in zip(batch.cards, answers, strict=True):
                found = (None, None) if answer is None else (answer.role, answer.sure)
                kept[caselist, batch.position.id, card.digest] = found
            self._keep_answers(model, kept)

        ran = await ask_batches(self._writer_for(model.model_id), wanted, keep)
        return RoleTestRecording(
            model=model,
            cards=len(items),
            answered=sum(one.asked_as in kept for one in items),
            asked=ran.asked,
            refused=ran.refused,
            calls=ran.calls,
            stopped_by=ran.stopped_by,
        )

    # 3. The score -----------------------------------------------------------------------------------

    def score(self, model: SortingModel, picks: Sequence[Path]) -> RoleTestScore:
        """The coach's saved picks, page by page, against `model`'s answers."""
        _, items = self._drawn()
        answers = self._answers(model)
        if any(one.asked_as not in answers for one in items):
            raise RoleTestRefused("the recording is not finished: some cards have no saved answer")
        if not 1 <= len(picks) <= PAGES:
            raise RoleTestRefused("give the picks of the first page, or of both pages in order")
        read: list[tuple[Event, CoachPick, Answered]] = []
        pages: list[Score] = []
        for number, path in enumerate(picks, start=1):
            on_page = {one.id: one for one in items if one.page == number}
            picked = _picks(path, on_page)
            read += [(one.event, picked[of], answers[one.asked_as]) for of, one in on_page.items()]
            pages.append(scored((picked[of], answers[one.asked_as]) for of, one in on_page.items()))
        together = scored((pick, answer) for _, pick, answer in read)
        called: dict[_Group, int] = {
            group: sum(answers[one.asked_as][0] is CardRole.IMPACT for one in items if one.group is group)
            for group in (_Group.BY_MEANING, _Group.BY_WORDS)
        }
        settled = verdict(pages[0], together if len(pages) == PAGES else None)
        if called[_Group.BY_MEANING] > MOST_FRAMEWORK_AS_IMPACT:
            settled = Verdict.FAIL
        opened: Path | None = None
        if settled is Verdict.SECOND_PAGE:
            opened = self._open_second_page()
        else:
            held = {"passed": settled is Verdict.PASS}
            _write(self._directory / f"score-{model.value}.json", json.dumps(held) + "\n")
        free: defaultdict[tuple[str, str], Counter[str]] = defaultdict(Counter)
        for one in items:
            if one.group is _Group.FREE and one.label is not None:
                free[f"{one.event.value} {one.kind.value}", one.label][_called(answers[one.asked_as])] += 1
        return RoleTestScore(
            model=model,
            verdict=settled,
            pages=tuple(pages),
            together=together,
            by_event={
                event: scored((pick, answer) for of, pick, answer in read if of is event)
                for event in dict.fromkeys(of for of, _, _ in read)
            },
            framework_as_impact=called[_Group.BY_MEANING],
            framework_by_meaning=sum(one.group is _Group.BY_MEANING for one in items),
            by_words_as_impact=called[_Group.BY_WORDS],
            framework_by_words=sum(one.group is _Group.BY_WORDS for one in items),
            free=free,
            second_page=opened,
        )

    # Shared -----------------------------------------------------------------------------------------

    async def _materials(self, caselists: Sequence[str]) -> dict[str, RoleMaterial]:
        found: dict[str, RoleMaterial] = {}
        for caselist in caselists:
            result = await self._runner.run(
                LandscapeRunRequest(caselist=caselist, dry_run=True, card_roles=RoleMode.PLAN)
            )
            material = result.card_roles.material if result.card_roles is not None else None
            if material is not None:
                found[caselist] = material
        if len(caselists) != 2 or {one.event for one in found.values()} != {Event.POLICY, Event.LD}:
            raise RoleTestRefused("name one Policy caselist and one LD caselist")
        return found

    def _batches(
        self, items: Iterable[_Item], materials: Mapping[str, RoleMaterial]
    ) -> list[tuple[RoleBatch, str, RoleNames]]:
        """The calls that ask about `items`, each card once, twenty of one position a call."""
        wanted: defaultdict[tuple[str, str], set[str]] = defaultdict(set)
        for one in items:
            wanted[one.caselist, one.position_id].add(one.card)
        found: list[tuple[RoleBatch, str, RoleNames]] = []
        for (caselist, of), digests in sorted(wanted.items()):
            material = materials[caselist]
            held = _sendable(material, of)
            if not digests <= held.keys():
                raise RoleTestRefused(
                    f"{len(digests - held.keys())} drawn card(s) of {caselist} are not in this copy as they "
                    "were drawn; nothing was asked"
                )
            position = next(one.position for one in material.positions if one.position.id == of)
            # In digest order, so that nothing says which test a card is of.
            for batch in batches(position, [held[digest] for digest in sorted(digests)]):
                found.append((batch, caselist, material.names))
        return found

    def _drawn(self) -> tuple[dict[str, str], list[_Item]]:
        path = self._directory / DRAW_FILE
        if not path.is_file():
            raise RoleTestRefused("nothing is drawn on this machine; run the draw first")
        held = json.loads(path.read_text(encoding="utf-8"))
        if (held["seed"], held["prompt_version"]) != (DRAW_SEED, CARD_ROLE_VERSION):
            raise RoleTestRefused("the saved draw is of another seed or prompt version; tell the PM")
        return held["weeks"], [_Item.of_json(one) for one in held["cards"]]

    def _answers(self, model: SortingModel) -> dict[_AskedAs, Answered]:
        path = self._directory / f"answers-{model.value}.json"
        if not path.is_file():
            return {}
        saved = cast("list[dict[str, Any]]", json.loads(path.read_text(encoding="utf-8")))
        return {
            (one["caselist"], one["position"], one["card"]): (
                CardRole(one["role"]) if one["role"] else None,
                Sureness(one["sure"]) if one["sure"] else None,
            )
            for one in saved
        }

    def _keep_answers(self, model: SortingModel, kept: Mapping[_AskedAs, Answered]) -> None:
        listed = [
            {"caselist": caselist, "position": of, "card": card, "role": role, "sure": sure}
            for (caselist, of, card), (role, sure) in sorted(kept.items())
        ]
        _write(self._directory / f"answers-{model.value}.json", json.dumps(listed, indent=1) + "\n")

    def _passed(self, model: SortingModel) -> bool | None:
        """What the model's score came to; None while there is none."""
        path = self._directory / f"score-{model.value}.json"
        return json.loads(path.read_text(encoding="utf-8"))["passed"] if path.is_file() else None

    def _page(self, number: int, *, opened: bool) -> Path:
        return self._directory / f"page-{number}.{'html' if opened else 'not-open'}"

    def _open_second_page(self) -> Path:
        waiting, opened = self._page(2, opened=False), self._page(2, opened=True)
        if waiting.exists():
            os.replace(waiting, opened)
        return opened


def _sendable(material: RoleMaterial, position_id: str) -> dict[str, AskedCard]:
    """Every card of the position as either test could send it, by digest."""
    found: dict[str, AskedCard] = {}
    for copy in material.copies.get(position_id, ()):
        asked = copy.asked(material.scrub)
        for one in (asked, label_taken_out(asked) if asked is not None else None):
            if one is not None:
                found[one.digest] = one
    return found


def _framework_card(
    material: RoleMaterial, tag: str, kinds: frozenset[PositionKind]
) -> tuple[str, AskedCard, bool] | None:
    """The card with `tag`'s words: its position, what is sent, and whether its team labelled it. An
    unlabelled copy when there is one; else a labelled one, without the label's words."""
    held: list[tuple[bool, str, str, CardCopy, AskedCard]] = []
    for of, copies in material.copies.items():
        for copy in copies:
            words = tag_words(copy.tag or "")
            if copy.kind not in kinds or not (words == tag or (len(tag) >= _CUT and words.startswith(tag))):
                continue
            asked = copy.asked(material.scrub)
            if asked is not None and copy.roles:
                asked = label_taken_out(asked)
            if asked is not None:
                held.append((bool(copy.roles), of, asked.digest, copy, asked))
    if not held:
        return None
    has_label, of, _, _, asked = min(held, key=lambda one: one[:3])
    return of, asked, has_label


def _definitions(batch: RoleBatch, writer: RoleWriter) -> dict[str, str]:
    """What each part means, in the prompt's own words: the coach approved those, and sorts by them."""
    system = writer.guard.prompts.render(batch.prompt()).system or ""
    parts = system.partition("The parts:\n")[2].partition("\n\n")[0]
    return dict(re.findall(r"^- (\w+)(?: \([^)]*\))?: (.+)$", parts, re.MULTILINE))


def _called(answer: Answered) -> str:
    role, sure = answer
    if role is None or role is CardRole.UNCLEAR or sure is Sureness.GUESS:
        return "no answer"
    return same_choice(role).value


def _picks(path: Path, on_page: Mapping[str, _Item]) -> dict[str, CoachPick]:
    """The file the page saved, every card of the page in it once."""
    rows = csv.DictReader(io.StringIO(path.read_text(encoding="utf-8")))
    if tuple(rows.fieldnames or ()) != PICKS_COLUMNS:
        raise RoleTestRefused("the file is not the picks the page saves")
    found: dict[str, CoachPick] = {}
    try:
        for row in rows:
            if row["id"] not in on_page or row["id"] in found:
                raise ValueError(row["id"])
            picked = [one for one in (row["role"], row["second"]) if one]
            found[row["id"]] = CoachPick(
                frozenset() if picked == [CANT_TELL] else frozenset(map(CardRole, picked))
            )
    except (KeyError, ValueError) as error:
        raise RoleTestRefused("the picks are not of this page, or a line of them is damaged") from error
    if len(found) != len(on_page):
        raise RoleTestRefused(f"{len(found)} of the page's {len(on_page)} cards are sorted; sort them all")
    return found


def _write(path: Path, text: str) -> None:
    """For its owner alone, whole or not at all."""
    path.parent.mkdir(parents=True, exist_ok=True)
    incoming = path.with_name(f"{path.name}.incoming")
    descriptor = os.open(incoming, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(text)
    os.replace(incoming, path)
