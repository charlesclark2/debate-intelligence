"""The stage that has a model sort the cards no team labelled, for one landscape report (`v1-e32-t76`).

A landscape run gives it each DA's and advantage's counted cards as their teams filed them
(:attr:`~debate_core.application.landscape_report.LandscapeReportBundle.card_copies`), and gets back the
roles to build the report again with. Which cards are asked about, and what is sent of one, is
:mod:`debate_core.arguments.landscape.card_role_inputs`'.

## What a run does with it

* :attr:`RoleMode.SAVED`, every run's default: uses the answers this machine saved that still stand, and asks
  no model.
* :attr:`RoleMode.LIVE`: first asks about each card with no answer that stands. A dry run counts what it would
  ask, and writes nothing.
* :attr:`RoleMode.PLAN`: prepares the cards and changes nothing: what the two tests draw from.

An event's reports change only when `config/landscape/card_roles.yaml` accepted a prompt version and model for
that event, and an answer of theirs stands. Until then the report is byte for byte what it was.

## When an answer stands

While the card's asked tag, one copy's headings and neighbours for it, the position's name, kind and
description, the prompt version and the model are all unchanged. An answer refused twice is kept as refused,
and is asked about again under the same rule.

## Names

* **A prompt** is scanned before the first call (:func:`~debate_core.arguments.landscape.model_stage.
  name_scan`). One hit in any card's texts and nothing is asked.
* **A cassette**, in a recording, is scanned after the call that wrote it. A hit stops the calls.

Whatever stops the calls, the run goes on and its report is made with the answers it has:
:attr:`RoleCounts.stopped_by` says which. Logs and counts hold numbers only.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from enum import StrEnum
from typing import Final, cast

from debate_core.application.budget import BudgetExceededError
from debate_core.application.cassette_filing import filed_under
from debate_core.application.errors import DomainError, OutputProblem, ProviderError
from debate_core.application.landscape_seeding import SeedReading
from debate_core.application.landscape_summary_stage import StopReason
from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.ports.card_role_store import CardRoleStore
from debate_core.application.structured_output import StructuredOutputGuard, repair_prompt
from debate_core.arguments.landscape.card_role_inputs import (
    AskedCard,
    CardCopy,
    CardKey,
    GivenRole,
    RoleQuestion,
    SettledPosition,
    SortedRoles,
    answer_faults,
    digest_of_position,
    fills,
    given_roles,
    settled,
    variables,
)
from debate_core.arguments.landscape.model_stage import name_scan
from debate_core.arguments.landscape.source_headings import CaselistNames
from debate_core.arguments.landscape.tag_scrub import DisclosedNames, card_tag, code_words
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import Position, Taxonomy
from debate_core.domain.landscape_card_roles import (
    CARDS_PER_CALL,
    AcceptedRoles,
    CardRole,
    CardRoleAnswer,
    CardRoleAnswers,
    CardRoleRules,
    SavedRole,
    Sureness,
)
from debate_core.domain.landscape_report import SortedCards
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, TaskClass

__all__ = [
    "CARD_ROLE_MAX_TOKENS",
    "CARD_ROLE_PROMPT_ID",
    "CARD_ROLE_TASK_CLASS",
    "CARD_ROLE_VERSION",
    "ROLES_CAP_USD",
    "AskingRun",
    "CardRoleStage",
    "RoleBatch",
    "RoleCounts",
    "RoleMaterial",
    "RoleMode",
    "RoleNames",
    "RoleRun",
    "RoleWriter",
    "RolesNotAccepted",
    "ask_batches",
    "batches",
    "role_material",
]

logger = logging.getLogger(__name__)

CARD_ROLE_PROMPT_ID: Final = "landscape.card_role"
CARD_ROLE_VERSION: Final = "1.0.0"
CARD_ROLE_TASK_CLASS: Final = TaskClass.HIGH_VOLUME
CARD_ROLE_POLICY: Final = ValidationPolicy(fail_closed=False)
"""A role is no evidence, so asking for one is not an evidence-integrity action."""
CARD_ROLE_MAX_TOKENS: Final = 1000
"""Twenty answers take about 450 tokens; this also bounds what a call can cost."""

ROLES_CAP_USD: Final = 4.00
"""The most one report's roles may cost (the PM's ruling of 2027-01-01)."""

TOKENS_PER_CHARACTER: Final = 0.30
MOST_TOKENS_PER_CHARACTER: Final = 0.5
"""95 earlier landscape calls ran at 0.30 at the highest, so half a token is a ceiling (`v1-e32-t70`)."""
TOKENS_AROUND_A_CALL: Final = 400
TOKENS_AN_ANSWER: Final = 22
ASKED_TWICE: Final = 0.2
"""The share of calls an estimate allows a retry for."""

_CARDS_LEAD: Final = "The cards, as a JSON list:"
"""The line of the prompt the cards stand under: where a retry's copy of them is found again."""
_FIXED_ANSWERS: Final = frozenset([*CardRole, *Sureness])
_CARD_ID: Final = re.compile(r"c[0-9]{1,2}")


class RoleMode(StrEnum):
    SAVED = "saved"
    LIVE = "live"
    PLAN = "plan"


class RolesNotAccepted(DomainError):
    """A report asked a model for roles the coach's sample has not accepted for its event."""


@dataclass(frozen=True, slots=True)
class RoleBatch:
    """The cards of one call: at most twenty, of one position."""

    position: Position
    cards: tuple[AskedCard, ...] = field(repr=False)

    def prompt(self) -> ModelPrompt:
        return ModelPrompt(
            prompt_id=CARD_ROLE_PROMPT_ID,
            prompt_version=CARD_ROLE_VERSION,
            variables=variables(self.position, self.cards),
        )


def batches(position: Position, cards: Sequence[AskedCard]) -> tuple[RoleBatch, ...]:
    return tuple(
        RoleBatch(position, tuple(cards[at : at + CARDS_PER_CALL]))
        for at in range(0, len(cards), CARDS_PER_CALL)
    )


@dataclass(frozen=True, slots=True)
class RoleWriter:
    """What roles are asked through: the guard over one model's route, and what a call on it costs."""

    guard: StructuredOutputGuard
    model_id: str
    usd_per_1k: tuple[float, float]
    """The route's input and output prices."""
    cassette_texts: Callable[[], Mapping[str, str]] | None = None
    """In a recording, every cassette a call may have written, by path; None otherwise."""

    @property
    def basis(self) -> AcceptedRoles:
        return AcceptedRoles(prompt_version=CARD_ROLE_VERSION, model_id=self.model_id)

    def likely_usd(self, batch: RoleBatch) -> float:
        """An estimate: the call, and a share of its retry."""
        wrote = 15 + TOKENS_AN_ANSWER * len(batch.cards)
        first, _ = self._calls(batch, TOKENS_PER_CHARACTER, wrote)
        return first * (1 + ASKED_TWICE)

    def most_usd(self, batch: RoleBatch) -> float:
        """The most it can cost: its call and the one retry, each answered at full length."""
        return sum(self._calls(batch, MOST_TOKENS_PER_CHARACTER, CARD_ROLE_MAX_TOKENS))

    def _calls(self, batch: RoleBatch, per_character: float, wrote: int) -> tuple[float, float]:
        prompt = batch.prompt()
        rendered = self.guard.prompts.render(prompt)
        problem = OutputProblem(loc=(), type="problem", msg="x" * 80)
        retry = self.guard.prompts.render(repair_prompt(prompt, rendered, CardRoleAnswers, [problem]))
        schema = len(json.dumps(CardRoleAnswers.model_json_schema()))
        price_read, price_wrote = self.usd_per_1k
        first, second = (
            (
                ((len(one.system or "") + len(one.user) + schema) * per_character + TOKENS_AROUND_A_CALL)
                * price_read
                + wrote * price_wrote
            )
            / 1000
            for one in (rendered, retry)
        )
        return first, second


@dataclass(frozen=True, slots=True)
class RoleNames:
    """A caselist's schools, team codes and tournaments: what no prompt or cassette may hold."""

    schools: Mapping[str, Sequence[str]] = field(repr=False)
    tournaments: Collection[str] = field(repr=False)

    @classmethod
    def of(cls, reading: SeedReading) -> RoleNames:
        return cls(
            schools=reading.caselist_names,
            tournaments=frozenset(one.tournament for one in reading.disclosures if one.tournament),
        )

    def in_texts(self, texts: Iterable[str]) -> bool:
        # A list of objects, so the scan reads each text alone and no match spans two.
        listed = json.dumps([{"text": text} for text in texts])
        return name_scan([listed], self.schools, self.tournaments).named

    def naming(self, cards: Sequence[AskedCard]) -> int:
        """How many of `cards` hold a name in anything that would be sent of them."""
        if not self.in_texts(text for card in cards for text in card.texts):
            return 0
        return sum(self.in_texts(card.texts) for card in cards)

    def in_cassette(self, text: str) -> bool:
        """Whether the cards a cassette holds name someone, or anything in its answer but the fixed words."""
        recorded = cast("dict[str, dict[str, object]]", json.loads(text))
        prompt = cast("dict[str, dict[str, object]]", recorded["request"].get("prompt") or {})
        sent = prompt.get("variables") or {}
        cards = sent.get("cards")
        if not isinstance(cards, str):
            # A retry carries the whole first prompt: the cards are what follows their line.
            cards = str(sent.get("failed_user") or "").partition(_CARDS_LEAD)[2]
        held: list[object] = [
            json.loads(cards) if cards.strip() else None,
            recorded["response"].get("output"),
        ]
        return self.in_texts(one for one in _strings(held) if not _is_fixed(one.strip()))


@dataclass(frozen=True, slots=True)
class RoleMaterial:
    """A report's DAs and advantages, each with the cards to ask about."""

    caselist: str
    snapshot: date
    topic_id: str
    event: Event | None
    positions: tuple[SettledPosition, ...] = field(repr=False)
    """In report order."""
    copies: Mapping[str, tuple[CardCopy, ...]] = field(repr=False)
    scrub: Callable[[str], str | None] = field(repr=False)
    names: RoleNames = field(repr=False)

    @property
    def questions(self) -> tuple[RoleQuestion, ...]:
        return tuple(question for one in self.positions for question in one.questions)


def role_material(
    *,
    caselist: str,
    snapshot: date,
    reading: SeedReading,
    taxonomy: Taxonomy,
    copies: Mapping[str, tuple[CardCopy, ...]],
) -> RoleMaterial:
    """The cards of `copies`, each text through the scrub every landscape prompt uses."""
    names = CaselistNames(reading.caselist_names)
    codes = code_words(reading.caselist_names)
    disclosed = DisclosedNames.of_sources(reading.sources)

    def scrub(text: str) -> str | None:
        return card_tag(text, (), names, codes, disclosed)

    return RoleMaterial(
        caselist=caselist,
        snapshot=snapshot,
        topic_id=taxonomy.topic_id,
        event=taxonomy.event,
        positions=tuple(
            settled(taxonomy.topic_id, taxonomy.position(of), held, scrub) for of, held in copies.items()
        ),
        copies=copies,
        scrub=scrub,
        names=RoleNames.of(reading),
    )


@dataclass(frozen=True, slots=True)
class RoleCounts:
    """What the stage did, as numbers."""

    cards: int = 0
    """Cards the stage asks about: each position's most-read."""
    beyond_the_cap: int = 0
    """Cards no team labelled past each position's forty."""
    to_ask: int = 0
    """Of the cards, those with no saved answer that stands."""
    cards_naming_someone: int = 0
    asked: int = 0
    refused: int = 0
    """Of those asked in this run, the ones whose answer and retry were both refused."""
    calls: int = 0
    """Model calls made, retries included."""
    stopped_by: StopReason | None = None
    given: int = 0
    """Cards an answer gave a role or the Framework row, in the report."""
    unlike_tags: int = 0
    labelled_cards: int = 0
    tied_cards: int = 0


@dataclass(frozen=True, slots=True)
class RoleRun:
    """What a landscape run gets back: the roles to build its report with, the counts, what was prepared."""

    sorted_roles: SortedRoles | None = field(repr=False)
    """None when the report stays as it was."""
    counts: RoleCounts
    material: RoleMaterial | None = field(default=None, repr=False)


type Answers = tuple[CardRoleAnswer | None, ...]
"""One call's answers, in the order its cards were sent; None for every one when both tries were refused."""


@dataclass(frozen=True, slots=True)
class AskingRun:
    asked: int
    refused: int
    calls: int
    stopped_by: StopReason | None


async def ask_batches(
    writer: RoleWriter,
    wanted: Sequence[tuple[RoleBatch, str, RoleNames]],
    keep: Callable[[int, Answers], Awaitable[None]],
) -> AskingRun:
    """Ask each batch, with the caselist it is filed under and the names it may not hold, and `keep` each
    one's answers as they come. It stops at the cap, at a provider's error and at a name in a cassette."""
    asked = refused = calls = 0
    cassettes = writer.cassette_texts
    before = dict(cassettes()) if cassettes is not None else {}
    for at, (batch, caselist, names) in enumerate(wanted):
        try:
            answers, made = await _answers(writer, batch, caselist)
        except BudgetExceededError:
            return AskingRun(asked, refused, calls, StopReason.COST_CAP)
        except ProviderError as error:
            logger.warning("card roles interrupted", extra={"error": type(error).__name__})
            return AskingRun(asked, refused, calls, StopReason.PROVIDER)
        asked += len(answers)
        refused += sum(one is None for one in answers)
        calls += made
        await keep(at, answers)
        if cassettes is not None:
            after = dict(cassettes())
            if any(names.in_cassette(text) for name, text in after.items() if before.get(name) != text):
                return AskingRun(asked, refused, calls, StopReason.CASSETTE_NAMES_SOMEONE)
            before = after
    return AskingRun(asked, refused, calls, None)


async def _answers(writer: RoleWriter, batch: RoleBatch, caselist: str) -> tuple[Answers, int]:
    def check(answer: CardRoleAnswers) -> tuple[OutputProblem, ...]:
        faults = answer_faults(answer, len(batch.cards), batch.position.kind)
        return tuple(OutputProblem(loc=("cards",), type="card_role", msg=one) for one in faults)

    try:
        with filed_under(caselist):
            answered = await writer.guard.generate(
                CARD_ROLE_TASK_CLASS,
                batch.prompt(),
                CardRoleAnswers,
                ModelParams(max_tokens=CARD_ROLE_MAX_TOKENS),
                policy=CARD_ROLE_POLICY,
                check=check,
            )
    except ModelOutputError as invalid:
        return (None,) * len(batch.cards), invalid.attempts
    by_id = {one.id: one for one in answered.output.cards}
    return tuple(by_id[f"c{number}"] for number in range(1, len(batch.cards) + 1)), len(answered.attempts)


class CardRoleStage:
    """Asks about cards, keeps what was answered, and says what each card of a report is."""

    def __init__(
        self,
        *,
        store: CardRoleStore,
        rules: CardRoleRules,
        today: Callable[[], date],
        writer_for: Callable[[str], RoleWriter] | None = None,
    ) -> None:
        self._store = store
        self._rules = rules
        self._today = today
        self._writer_for = writer_for

    def refuse_unless_accepted(self, event: Event | None) -> None:
        """No report asks for a role by a prompt version and model its event's sample has not passed."""
        accepted = self._rules.accepted_for(event)
        if self._writer_for is None or accepted is None or accepted.prompt_version != CARD_ROLE_VERSION:
            raise RolesNotAccepted(
                "the coach's sample has not accepted this prompt version for this event, so no report of it "
                "may ask for card roles; config/landscape/card_roles.yaml says what is accepted"
            )

    async def run(
        self,
        mode: RoleMode,
        *,
        caselist: str,
        snapshot: date,
        reading: SeedReading,
        taxonomy: Taxonomy,
        copies: Callable[[], Mapping[str, tuple[CardCopy, ...]]],
        dry_run: bool,
    ) -> RoleRun:
        """The roles of the report `copies` are of, asking first when `mode` is live."""
        accepted = self._rules.accepted_for(taxonomy.event)
        if mode is RoleMode.LIVE:
            self.refuse_unless_accepted(taxonomy.event)
        saved = await self._store.read(caselist)
        if mode is RoleMode.SAVED and (accepted is None or not saved):
            return RoleRun(sorted_roles=None, counts=RoleCounts())
        material = role_material(
            caselist=caselist, snapshot=snapshot, reading=reading, taxonomy=taxonomy, copies=copies()
        )
        counts = RoleCounts(
            cards=len(material.questions), beyond_the_cap=sum(one.unasked for one in material.positions)
        )
        if mode is RoleMode.PLAN or accepted is None:
            return RoleRun(sorted_roles=None, counts=counts, material=material)
        if mode is RoleMode.LIVE:
            counts = await self._ask(material, accepted, counts, dry_run=dry_run)
        roles = self._sorted(material, accepted, await self._store.read(caselist))
        if roles is None:
            return RoleRun(sorted_roles=None, counts=counts, material=material)
        summary = roles.counts
        return RoleRun(
            sorted_roles=roles,
            counts=replace(
                counts,
                given=summary.given,
                unlike_tags=summary.unlike_tags,
                labelled_cards=summary.labelled_cards,
                tied_cards=summary.tied_cards,
            ),
            material=material,
        )

    def _sorted(
        self, material: RoleMaterial, basis: AcceptedRoles, saved: Sequence[SavedRole]
    ) -> SortedRoles | None:
        """The report's roles by the answers that stand; None when none does, and the report stays as is."""
        given: dict[CardKey, GivenRole] = {}
        asked = filled = unlike = 0
        for position in material.positions:
            standing = _Standing(material.topic_id, position.position, basis, saved)
            found = {
                question.cluster_id: (one.role, one.sure)
                for question in position.questions
                if (one := standing.answer(question)) is not None
            }
            asked += len(found)
            filled += sum(fills(role, sure, position.position.kind) for role, sure in found.values())
            unlike += sum(one.unlike for one in position.questions if one.cluster_id in found)
            given |= given_roles(position, found)
        if not asked:
            return None
        return SortedRoles(
            given=given,
            counts=SortedCards(
                prompt_version=basis.prompt_version,
                model_id=basis.model_id,
                asked=asked,
                given=filled,
                unlike_tags=unlike,
                labelled_cards=sum(one.labelled_cards for one in material.positions),
                tied_cards=sum(one.tied_cards for one in material.positions),
            ),
        )

    async def _ask(
        self, material: RoleMaterial, basis: AcceptedRoles, counts: RoleCounts, *, dry_run: bool
    ) -> RoleCounts:
        """Ask about each card with no answer that stands, saving each call's answers as they come."""
        saved = list(await self._store.read(material.caselist))
        wanted: list[RoleBatch] = []
        for one in material.positions:
            standing = _Standing(material.topic_id, one.position, basis, saved)
            waiting = [question.asked for question in one.questions if standing.answer(question) is None]
            wanted += batches(one.position, waiting)
        cards = [card for batch in wanted for card in batch.cards]
        naming = material.names.naming(cards)
        counts = replace(counts, to_ask=len(cards), cards_naming_someone=naming)
        if naming:
            return replace(counts, stopped_by=StopReason.PROMPT_NAMES_SOMEONE)
        if dry_run or not wanted or self._writer_for is None:
            return counts
        writer = self._writer_for(basis.model_id)
        if writer.basis != basis:
            raise RolesNotAccepted("the model the routing file gives for card roles is not the accepted one")
        kept = {_key(one): one for one in saved}

        async def keep(at: int, answers: Answers) -> None:
            batch = wanted[at]
            for card, answer in zip(batch.cards, answers, strict=True):
                entry = SavedRole(
                    topic_id=material.topic_id,
                    position_id=batch.position.id,
                    card=card.digest,
                    about=digest_of_position(batch.position),
                    prompt_version=basis.prompt_version,
                    model_id=basis.model_id,
                    role=None if answer is None else answer.role,
                    sure=None if answer is None else answer.sure,
                    saved_on=self._today(),
                )
                kept[_key(entry)] = entry
            await self._store.replace(material.caselist, list(kept.values()))

        ran = await ask_batches(writer, [(one, material.caselist, material.names) for one in wanted], keep)
        return replace(
            counts, asked=ran.asked, refused=ran.refused, calls=ran.calls, stopped_by=ran.stopped_by
        )


def _key(saved: SavedRole) -> tuple[str, str, str]:
    """One answer is kept for a card: a later prompt version's or model's takes its place."""
    return (saved.topic_id, saved.position_id, saved.card)


class _Standing:
    """One position's saved answers that its description, the prompt version and the model still fit."""

    def __init__(
        self, topic_id: str, position: Position, basis: AcceptedRoles, saved: Iterable[SavedRole]
    ) -> None:
        about = digest_of_position(position)
        self._by_card = {
            one.card: one
            for one in saved
            if (one.topic_id, one.position_id, one.about) == (topic_id, position.id, about)
            and (one.prompt_version, one.model_id) == (basis.prompt_version, basis.model_id)
        }

    def answer(self, question: RoleQuestion) -> SavedRole | None:
        """The answer to what would be asked today, or else the latest to a surrounding a copy still has."""
        if question.asked.digest in self._by_card:
            return self._by_card[question.asked.digest]
        held = [self._by_card[one] for one in question.surroundings if one in self._by_card]
        return max(held, key=lambda one: (one.saved_on, one.card), default=None)


def _is_fixed(text: str) -> bool:
    """One of the schema's own words or ids, which a team code may be too."""
    return text in _FIXED_ANSWERS or _CARD_ID.fullmatch(text) is not None


def _strings(value: object) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for inner in cast("Mapping[str, object]", value).values():
            yield from _strings(inner)
    elif isinstance(value, Sequence):
        for inner in cast("Sequence[object]", value):
            yield from _strings(inner)
