"""Which cards a model is asked the role of, what it is sent of each, and what its answers come to
(`v1-e32-t76`). Pure: names arrive inside a `scrub`, and nothing here is logged.

## Which cards

A card is a cluster of near-duplicate copies, as the report ranks them. Among a position's cards
(:func:`settled`):

* **A copy a team labelled** makes the card labelled. The role most teams gave is every team's, and the
  model is not asked. Where two roles tie, the card stays as it is without this stage.
* **A card no copy labels** is asked about, the :data:`CARDS_PER_POSITION` most-read of a position, with the
  tag most teams give it.
* **A framework card by its words** (`v1-e32-t75`) and **a copy under a team's own `AT:` heading** keep what
  the words or the team said. Neither is asked about, and neither takes another copy's role.

## What is sent

:class:`AskedCard` has four fields and no others: the tag, the headings between it and the position's own,
and the tags of the cards just before and after it in its file, under the same position heading. Each is
scrubbed (:func:`asked_text`). A tag over :data:`LONGEST_TAG_WORDS` words is likelier a pasted line of
evidence than a claim, and is never sent.

## What fills a place

A role the position's kind has, or framework, answered `sure` or `likely`. `answer`, `reply`, `unclear` and
any `guess` fill nothing.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Final

from pydantic import JsonValue

from debate_core.arguments.landscape.link_chains import SubHeading
from debate_core.domain.landscape import Position, PositionKind
from debate_core.domain.landscape_card_roles import CardRole, CardRoleAnswers, Sureness
from debate_core.domain.landscape_report import CHAIN_ROLES, ChainRole, SortedCards

__all__ = [
    "CARDS_PER_POSITION",
    "LONGEST_TAG_WORDS",
    "RUN_BY",
    "AskedCard",
    "CardCopy",
    "CardKey",
    "GivenRole",
    "RoleQuestion",
    "SettledPosition",
    "SortedRoles",
    "allowed_roles",
    "answer_faults",
    "asked_text",
    "digest_of_position",
    "fills",
    "given_roles",
    "settled",
    "unlike_tags",
    "variables",
]

CARDS_PER_POSITION: Final = 40
LONGEST_TAG_WORDS: Final = 60

RUN_BY: Final = {
    PositionKind.ADVANTAGE: "The affirmative runs this advantage.",
    PositionKind.DA: "The negative runs this disadvantage.",
}
"""Which side's argument it is, from its kind alone: what tells an answer from a reply."""
_KIND_WORDS: Final = {PositionKind.ADVANTAGE: "advantage", PositionKind.DA: "disadvantage"}

type CardKey = tuple[str, int]
type _Team = tuple[str, str]

_AUTHOR_AND_YEAR: Final = re.compile(
    r"\b(?!(?:Title|Article|Section|Chapter|Amendment|Covid|COVID|Top|Under|Over|About|Nearly|Almost|Around"
    r"|Only|Until|Since|Before|After|And|The|For|From|With|Scenario|Advantage|Contention|Point|Step|Phase"
    r"|Another|These|All)\b)"
    r"[A-Z][\w'’-]{2,}(?:,? (?:(?:and|&) [A-Z][\w'’-]+|et al\.?))?,? ['‘’]?\d{2}\b"
    r"(?!\s*(?:%|percent|st\b|nd\b|rd\b|th\b|million|billion|trillion|thousand|years?|months?|days?|states?"
    r"|countries|nations|times|[.,:]?\d))"
)
"""A cite pasted into a tag: a capitalised word with a two-digit year, such as `Orrin 25` or `Vale and Lund
'24`. A few ordinary words that stand before a number are not names."""


def asked_text(text: str | None, scrub: Callable[[str], str | None]) -> str | None:
    """`text` as the model would be sent it, or None when nothing of it is left."""
    return scrub(_AUTHOR_AND_YEAR.sub(" ", text)) if text else None


@dataclass(frozen=True, slots=True)
class AskedCard:
    """All that is sent of one card beside its id. The fields are the policy's list; nothing else has one."""

    tag: str = field(repr=False)
    headings: tuple[str, ...] = field(default=(), repr=False)
    before: str | None = field(default=None, repr=False)
    after: str | None = field(default=None, repr=False)

    @property
    def digest(self) -> str:
        sent = [self.tag, list(self.headings), self.before, self.after]
        return hashlib.sha256(json.dumps(sent, ensure_ascii=False).encode()).hexdigest()

    @property
    def texts(self) -> tuple[str, ...]:
        return tuple(one for one in (self.tag, *self.headings, self.before, self.after) if one)


@dataclass(frozen=True, slots=True)
class CardCopy:
    """One file's copy of a card counted for a position, as its team filed it."""

    key: CardKey
    cluster_id: str
    teams: frozenset[_Team] = field(repr=False)
    kind: PositionKind
    roles: frozenset[ChainRole]
    """What its team's labels say, by `v1-e32-t14`'s rules."""
    framework: bool
    """A framework card by its words (`v1-e32-t75`)."""
    tag: str | None = field(repr=False)
    headings: tuple[str, ...] = field(repr=False)
    """All its headings, normalized."""
    sub_headings: tuple[SubHeading, ...] = field(repr=False)
    """Those below the position's own."""
    before: str | None = field(repr=False)
    after: str | None = field(repr=False)
    """The tags of the cards beside it in its file, under the same position heading."""

    @property
    def answers(self) -> bool:
        """Its team filed it under a heading that answers something."""
        return any(one.answer for one in self.sub_headings)

    def asked(self, scrub: Callable[[str], str | None]) -> AskedCard | None:
        """What would be sent of it, or None when no words of its tag are left or it is too long."""
        tag = asked_text(self.tag, scrub)
        if tag is None or len(tag.split()) > LONGEST_TAG_WORDS:
            return None
        return AskedCard(
            tag=tag,
            headings=tuple(
                text
                for one in self.sub_headings
                if not one.answer and (text := asked_text(one.text, scrub)) is not None
            ),
            before=_beside(self.before, scrub),
            after=_beside(self.after, scrub),
        )


def _beside(tag: str | None, scrub: Callable[[str], str | None]) -> str | None:
    text = asked_text(tag, scrub)
    return None if text is None or len(text.split()) > LONGEST_TAG_WORDS else text


@dataclass(frozen=True, slots=True)
class RoleQuestion:
    """One card to ask about."""

    topic_id: str
    position_id: str
    cluster_id: str
    asked: AskedCard = field(repr=False)
    surroundings: frozenset[str] = field(repr=False)
    """The digest of the asked tag with each surrounding a copy has it in. An answer stands while the one
    it was given for is still among them."""
    keys: frozenset[CardKey] = field(repr=False)
    """The copies its role goes to."""
    shown: frozenset[CardKey] = field(repr=False)
    """Of those, the copies with the asked tag: the only ones a row may show."""
    shown_tag: str = field(repr=False)
    """The asked tag as most of those copies write it."""
    teams: int
    unlike: bool
    """A copy's tag shares under half its words with the asked one (:func:`unlike_tags`)."""


@dataclass(frozen=True, slots=True)
class SettledPosition:
    """A position's cards: the ones to ask about, and the ones its teams' labels settle."""

    position: Position
    questions: tuple[RoleQuestion, ...] = field(repr=False)
    """The most-read first, at most :data:`CARDS_PER_POSITION`."""
    labelled: Mapping[CardKey, GivenRole] = field(repr=False)
    """Every copy of a card some team labelled, with the role most teams gave it."""
    labelled_cards: int
    """Cards where the role most teams gave is now also that of a copy labelled otherwise, or not at all."""
    tied_cards: int
    """Cards whose teams gave two roles as often as each other, left as they are without this stage."""
    unasked: int
    """Cards to ask about beyond the cap."""


@dataclass(frozen=True, slots=True)
class GivenRole:
    """What a copy is, once the stage has run."""

    roles: frozenset[ChainRole] = frozenset()
    framework: bool = False
    sorted_by_ai: bool = False
    shown: bool = True
    """Whether a row may show this copy: not one whose tag was never asked about, and not an unlabelled one
    where a team labelled its own."""
    tag: str | None = field(default=None, repr=False)
    """For a sorted copy, the tag that was asked about."""


@dataclass(frozen=True, slots=True)
class SortedRoles:
    """What a report is built with when the stage is on for its event."""

    given: Mapping[CardKey, GivenRole] = field(repr=False)
    """Every copy whose role is not what its own team's labels alone would make it."""
    counts: SortedCards


def unlike_tags(asked: str, others: Iterable[str]) -> bool:
    """Whether any of `others` shares under half its words with `asked`: the words both have, over the words
    either has."""
    mine = set(asked.split())
    return any(2 * len(mine & set(one.split())) < len(mine | set(one.split())) for one in others)


def settled(
    topic_id: str, position: Position, copies: Sequence[CardCopy], scrub: Callable[[str], str | None]
) -> SettledPosition:
    """`position`'s cards, each settled by its teams' labels or made a question."""
    clusters: defaultdict[str, list[CardCopy]] = defaultdict(list)
    for copy in copies:
        # A framework card by its words, or one its team filed as an answer, keeps what that says.
        if copy.roles or not (copy.framework or copy.answers):
            clusters[copy.cluster_id].append(copy)
    labelled: dict[CardKey, GivenRole] = {}
    settled_cards = tied = 0
    found: list[RoleQuestion] = []
    for cluster, members in clusters.items():
        votes: defaultdict[ChainRole, set[_Team]] = defaultdict(set)
        for copy in members:
            for role in copy.roles:
                votes[role] |= copy.teams
        if votes:
            most = max(map(len, votes.values()))
            first = [role for role, teams in votes.items() if len(teams) == most]
            if len(first) > 1:
                tied += 1
                continue
            winner = frozenset(first)
            settled_cards += any(copy.roles != winner for copy in members)
            for copy in members:
                labelled[copy.key] = GivenRole(roles=winner, shown=winner <= copy.roles)
            continue
        question = _question(topic_id, position.id, cluster, members, scrub)
        if question is not None:
            found.append(question)
    found.sort(key=lambda one: (-one.teams, one.cluster_id))
    return SettledPosition(
        position=position,
        questions=tuple(found[:CARDS_PER_POSITION]),
        labelled=labelled,
        labelled_cards=settled_cards,
        tied_cards=tied,
        unasked=max(0, len(found) - CARDS_PER_POSITION),
    )


def _question(
    topic_id: str,
    position_id: str,
    cluster: str,
    members: Sequence[CardCopy],
    scrub: Callable[[str], str | None],
) -> RoleQuestion | None:
    asked = [(copy, card) for copy in members if (card := copy.asked(scrub)) is not None]
    if not asked:
        return None
    tags: defaultdict[str, set[_Team]] = defaultdict(set)
    for copy, card in asked:
        tags[card.tag] |= copy.teams
    tag = _most(tags)
    of_tag = [(copy, card) for copy, card in asked if card.tag == tag]
    surroundings: defaultdict[str, set[_Team]] = defaultdict(set)
    for copy, card in of_tag:
        surroundings[card.digest] |= copy.teams
    commonest = _most(surroundings)
    written = Counter(copy.tag or "" for copy, _ in of_tag)
    return RoleQuestion(
        topic_id=topic_id,
        position_id=position_id,
        cluster_id=cluster,
        asked=next(card for _, card in of_tag if card.digest == commonest),
        surroundings=frozenset(surroundings),
        keys=frozenset(copy.key for copy, _ in asked),
        shown=frozenset(copy.key for copy, _ in of_tag),
        shown_tag=min(written, key=lambda one: (-written[one], one)),
        teams=len(frozenset[_Team]().union(*(copy.teams for copy, _ in asked))),
        unlike=unlike_tags(tag, tags),
    )


def _most(found: Mapping[str, set[_Team]]) -> str:
    return min(found, key=lambda one: (-len(found[one]), one))


def allowed_roles(kind: PositionKind) -> tuple[CardRole, ...]:
    """What the model may answer for a position of `kind`, in the order it is told them."""
    return (
        *(CardRole(role.value) for role in CHAIN_ROLES[kind]),
        CardRole.FRAMEWORK,
        CardRole.ANSWER,
        CardRole.REPLY,
        CardRole.UNCLEAR,
    )


def digest_of_position(position: Position) -> str:
    """Of what is sent of the position beside its cards."""
    sent = [position.label, position.kind.value, position.description]
    return hashlib.sha256(json.dumps(sent, ensure_ascii=False).encode()).hexdigest()


def variables(position: Position, cards: Sequence[AskedCard]) -> dict[str, JsonValue]:
    """The prompt's variables for one call."""
    listed = [
        {
            "id": f"c{number}",
            "tag": one.tag,
            "headings": list(one.headings),
            "before": one.before,
            "after": one.after,
        }
        for number, one in enumerate(cards, start=1)
    ]
    return {
        "label": position.label,
        "kind": _KIND_WORDS[position.kind],
        "run_by": RUN_BY[position.kind],
        "description": position.description.strip() or "(no description)",
        "roles": ", ".join(one.value for one in allowed_roles(position.kind)),
        "cards": json.dumps(listed, ensure_ascii=False, indent=1),
    }


def answer_faults(answer: CardRoleAnswers, cards: int, kind: PositionKind) -> tuple[str, ...]:
    """What is wrong with an answer to a call of `cards` cards, in words that quote nothing of it."""
    faults: list[str] = []
    if sorted(one.id for one in answer.cards) != sorted(f"c{number}" for number in range(1, cards + 1)):
        faults.append("every id sent must be answered exactly once, and no other id")
    allowed = allowed_roles(kind)
    if any(one.role not in allowed for one in answer.cards):
        faults.append("a role is not one of the roles listed for this argument")
    return tuple(faults)


def fills(role: CardRole | None, sure: Sureness | None, kind: PositionKind) -> bool:
    """Whether the answer gives the card a place in the report."""
    if role is None or sure is None or sure is Sureness.GUESS:
        return False
    return role in allowed_roles(kind) and role not in (CardRole.ANSWER, CardRole.REPLY, CardRole.UNCLEAR)


def given_roles(
    position: SettledPosition, answers: Mapping[str, tuple[CardRole | None, Sureness | None]]
) -> dict[CardKey, GivenRole]:
    """Every copy's role with the stage on: the teams' labels, then `answers`, by cluster, that fill."""
    given = dict(position.labelled)
    for question in position.questions:
        role, sure = answers.get(question.cluster_id, (None, None))
        if role is None or not fills(role, sure, position.position.kind):
            continue
        framework = role is CardRole.FRAMEWORK
        roles = frozenset[ChainRole]() if framework else frozenset({ChainRole(role.value)})
        for key in question.keys:
            given[key] = GivenRole(
                roles=roles,
                framework=framework,
                sorted_by_ai=True,
                shown=key in question.shown,
                tag=question.shown_tag,
            )
    return given

