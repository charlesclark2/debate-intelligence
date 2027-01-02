"""The tests of a model that sorts cards: what is drawn, and what passes (`v1-e32-t76`). Pure.

**The rules and the seed are here, committed before anything was asked.** Nothing a model answers changes
a draw.

## The coach's cards (:func:`coach_draw`)

Two pages of 60, drawn at once. A page has :data:`PAGE_SHARES` of each event and kind, taken from the
positions in turn, at most :data:`MOST_A_POSITION` a page from one, out of each position's
:data:`MOST_READ` most-read cards that no team labelled. A position that has none left is named as short, and
the next gives its place. When a kind has none left, the event's other kind does.

**What passes** (:func:`verdict`): of the first page's answered cards, :data:`PASSES_AT_ONCE` percent right
passes and under :data:`FAILS_AT_ONCE` fails. Anything between is settled by the second page, at
:data:`PASS_MARK` percent of both. Three of every four cards must be answered. An event where under
:data:`EVENT_MARK` percent is right stays off by itself.

## The free test (:func:`free_draw`)

Cards teams did label, with the label's words out of the tag and the sub-headings. It has no pass mark: teams
differ on one shared tag in eight, and a labelled card is written unlike an unlabelled one. It is a table of
which role is taken for which.

## The framework cards

`v1-e32-t75` found 36 of Policy's framework tags by its words and 20 more by their meaning. At most
:data:`MOST_FRAMEWORK_AS_IMPACT` of the 20 may be called an impact.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

from debate_core.arguments.landscape.card_role_inputs import AskedCard, CardCopy, RoleQuestion
from debate_core.arguments.landscape.impacts import tag_opening
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import PositionKind
from debate_core.domain.landscape_card_roles import CardRole, Sureness
from debate_core.domain.landscape_report import ChainRole

__all__ = [
    "CANT_TELL",
    "DRAW_SEED",
    "MOST_FRAMEWORK_AS_IMPACT",
    "MOST_LABELLED_CARDS",
    "PAGES",
    "PAGE_SHARES",
    "PAGE_SIZE",
    "CoachDraw",
    "CoachPick",
    "FreeCard",
    "Score",
    "Verdict",
    "coach_draw",
    "free_cards",
    "free_draw",
    "label_taken_out",
    "scored",
    "verdict",
    "without_label_words",
]

DRAW_SEED: Final = "v1-e32-t76 card roles, 2027-01-01"

PAGES: Final = 2
PAGE_SHARES: Final = {
    (Event.POLICY, PositionKind.ADVANTAGE): 18,
    (Event.POLICY, PositionKind.DA): 12,
    (Event.LD, PositionKind.ADVANTAGE): 18,
    (Event.LD, PositionKind.DA): 12,
}
PAGE_SIZE: Final = sum(PAGE_SHARES.values())
MOST_READ: Final = 10
MOST_A_POSITION: Final = 3

PASSES_AT_ONCE: Final = 93
FAILS_AT_ONCE: Final = 78
PASS_MARK: Final = 85
EVENT_MARK: Final = 75
MOST_FRAMEWORK_AS_IMPACT: Final = 2

FREE_CARDS_A_ROLE: Final = 30
MOST_LABELLED_CARDS: Final = 300
"""The policy's limit on labelled cards sent to test the model (version 1.40)."""
LEAST_WORDS: Final = 4
"""A tag with fewer words than this, once the label's are out, says nothing to sort it by."""

CANT_TELL: Final = "cant_tell"

_LABEL_WORDS: Final = re.compile(
    r"\b(?:uniqueness|uq|internal links?|internals?|links?|il|i l|impacts?|harms?|inherency|inh|solvency|solv"
    r"|turns case)\b"
)
_LABEL_LETTER: Final = re.compile(r"^(?:\d+ )?[ul] (?!s\b|t\b)")
"""`u` or `l` opening a tag or a heading, but not `u s` or `l t`."""
_IMPACT_LABEL: Final = re.compile(r"^(?:(?:the|our) )?impacts?\b")
_IMPACT_HEADING: Final = re.compile(r"\b(?:impacts?|harms?|turns case)\b")


def _by_seed(*parts: str) -> str:
    return hashlib.sha256("|".join((DRAW_SEED, *parts)).encode()).hexdigest()


# The coach's cards -----------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CoachDraw:
    pages: tuple[tuple[tuple[Event, RoleQuestion], ...], ...] = field(repr=False)
    short: tuple[tuple[str, int], ...]
    """Each position whose turn came when it had no card left, with how many it gave."""


class _Turns:
    """One event and kind's positions, which give a card each in turn. The turn goes on from page to page,
    so no position is asked first twice."""

    def __init__(self, held: Mapping[str, Sequence[RoleQuestion]]) -> None:
        self._order = sorted(held, key=_by_seed)
        self._pools = {
            of: sorted(asked[:MOST_READ], key=lambda one: _by_seed(one.asked.digest))
            for of, asked in held.items()
        }
        self.given: Counter[str] = Counter()
        self.short: set[str] = set()

    def take(self, wanted: int, on_page: Counter[str]) -> list[RoleQuestion]:
        """Up to `wanted` cards, from no position more than a page may hold of it."""
        taken: list[RoleQuestion] = []
        passed = 0
        while len(taken) < wanted and passed < len(self._order):
            position = self._order.pop(0)
            self._order.append(position)
            passed += 1
            if on_page[position] >= MOST_A_POSITION:
                continue
            if not self._pools[position]:
                self.short.add(position)
                continue
            taken.append(self._pools[position].pop(0))
            on_page[position] += 1
            self.given[position] += 1
            passed = 0
        return taken


def coach_draw(
    questions: Mapping[tuple[Event, PositionKind], Mapping[str, Sequence[RoleQuestion]]],
) -> CoachDraw:
    """Both pages from each event and kind's positions, every position's questions most-read first."""
    turns = {group: _Turns(questions.get(group, {})) for group in PAGE_SHARES}
    pages: list[tuple[tuple[Event, RoleQuestion], ...]] = []
    for _ in range(PAGES):
        on_page: Counter[str] = Counter()
        page: list[tuple[Event, RoleQuestion]] = []
        for event in dict.fromkeys(of for of, _ in PAGE_SHARES):
            groups = [group for group in PAGE_SHARES if group[0] is event]
            taken = [one for group in groups for one in turns[group].take(PAGE_SHARES[group], on_page)]
            # What one kind could not give, the event's others do.
            wanted = sum(PAGE_SHARES[group] for group in groups)
            for group in groups:
                taken += turns[group].take(wanted - len(taken), on_page)
            page += [(event, one) for one in taken]
        # By argument, so the coach reads each one's description once.
        page.sort(key=lambda one: (one[0].value, one[1].position_id, _by_seed(one[1].asked.digest)))
        pages.append(tuple(page))
    return CoachDraw(
        pages=tuple(pages),
        short=tuple((of, held.given[of]) for held in turns.values() for of in sorted(held.short)),
    )


# The free test ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class FreeCard:
    """A card every labelling team gives one role, as it is sent: without the label."""

    event: Event
    kind: PositionKind
    position_id: str
    label: ChainRole
    asked: AskedCard = field(repr=False)


def without_label_words(text: str) -> str:
    return " ".join(_LABEL_WORDS.sub(" ", _LABEL_LETTER.sub("", text)).split())


def label_taken_out(asked: AskedCard) -> AskedCard | None:
    """`asked` with the label's words out of its tag and sub-headings; None when the tag then says nothing.
    The tags beside it stay as they are, as in real use."""
    tag = without_label_words(asked.tag)
    if len(tag.split()) < LEAST_WORDS:
        return None
    headings = tuple(left for one in asked.headings if (left := without_label_words(one)))
    return AskedCard(tag=tag, headings=headings, before=asked.before, after=asked.after)


def _label(copy: CardCopy) -> ChainRole | None:
    """The one role its team's label names. An impact known only by its own first words, such as
    `extinction`, was labelled by nobody."""
    if len(copy.roles) != 1 or copy.answers:
        return None
    (role,) = copy.roles
    if role is not ChainRole.IMPACT:
        return role
    words = tag_opening(copy.tag or "")
    by_heading = any(_IMPACT_HEADING.search(one.text) for one in copy.sub_headings if not one.answer)
    return role if by_heading or _IMPACT_LABEL.match(words) else None


def free_cards(
    event: Event, position_id: str, copies: Iterable[CardCopy], scrub: Callable[[str], str | None]
) -> tuple[FreeCard, ...]:
    """A position's distinct labelled tags whose teams all agree, each once."""
    labels: defaultdict[str, set[ChainRole]] = defaultdict(set)
    found: defaultdict[str, list[tuple[PositionKind, AskedCard]]] = defaultdict(list)
    for copy in copies:
        label, asked = _label(copy), copy.asked(scrub)
        sent = label_taken_out(asked) if asked is not None else None
        if sent is None:
            continue
        labels[sent.tag] |= copy.roles
        if label is not None:
            found[sent.tag].append((copy.kind, sent))
    cards: list[FreeCard] = []
    for tag, held in sorted(found.items()):
        if len(labels[tag]) == 1:
            kind, sent = min(held, key=lambda one: one[1].digest)
            (label,) = labels[tag]
            cards.append(FreeCard(event, kind, position_id, label, sent))
    return tuple(cards)


def free_draw(cards: Iterable[FreeCard], *, apart_from: Iterable[str], most: int) -> tuple[FreeCard, ...]:
    """Up to :data:`FREE_CARDS_A_ROLE` of each event, kind and role, from its positions in turn, `most` in
    all. No card whose tag is among `apart_from`, the coach's."""
    drawn_already = frozenset(apart_from)
    cells: defaultdict[tuple[Event, PositionKind, ChainRole], defaultdict[str, list[FreeCard]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for card in sorted(cards, key=lambda one: _by_seed(one.asked.digest)):
        if card.asked.tag not in drawn_already:
            cells[card.event, card.kind, card.label][card.position_id].append(card)
    turned = [_in_turn(cells[key]) for key in sorted(cells, key=lambda one: tuple(map(str, one)))]
    for size in range(FREE_CARDS_A_ROLE, 0, -1):
        if sum(min(size, len(one)) for one in turned) <= most:
            return tuple(card for one in turned for card in one[:size])
    return ()


def _in_turn(held: Mapping[str, Sequence[FreeCard]]) -> list[FreeCard]:
    """One card of each position, then a second of each, and so on."""
    order = sorted(held, key=_by_seed)
    longest = max(map(len, held.values()), default=0)
    return [held[of][at] for at in range(longest) for of in order if at < len(held[of])]


# What passes -----------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CoachPick:
    """What the coach picked for one card: one role, or two that are both right; none for "Can't tell"."""

    roles: frozenset[CardRole]


@dataclass(frozen=True, slots=True)
class Score:
    cards: int
    answered: int
    right: int

    @property
    def percent(self) -> float:
        return 100 * self.right / self.answered if self.answered else 0.0

    def at_least(self, mark: int) -> bool:
        """In whole numbers, so that no rounding decides it."""
        return self.answered > 0 and 100 * self.right >= mark * self.answered


type Answered = tuple[CardRole | None, Sureness | None]


def same_choice(role: CardRole) -> CardRole:
    """`answer` and `reply` both fill nothing, and count as one choice in every score (the PM's ruling)."""
    return CardRole.ANSWER if role is CardRole.REPLY else role


def scored(picks: Iterable[tuple[CoachPick, Answered]]) -> Score:
    """A refused answer, `unclear` and any guess are no answer: none would print. Any other is right when it
    is one of the coach's picks."""
    cards = answered = right = 0
    for pick, (role, sure) in picks:
        cards += 1
        if role is None or role is CardRole.UNCLEAR or sure is Sureness.GUESS:
            continue
        answered += 1
        right += same_choice(role) in {same_choice(one) for one in pick.roles}
    return Score(cards, answered, right)


class Verdict(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    SECOND_PAGE = "second_page"


def verdict(first: Score, both: Score | None) -> Verdict:
    """What the first page's score settles; or both pages' together, once the second is read."""
    enough = 4 * first.answered >= 3 * first.cards
    if not enough or not first.at_least(FAILS_AT_ONCE):
        return Verdict.FAIL
    if first.at_least(PASSES_AT_ONCE):
        return Verdict.PASS
    if both is None:
        return Verdict.SECOND_PAGE
    passed = 4 * both.answered >= 3 * both.cards and both.at_least(PASS_MARK)
    return Verdict.PASS if passed else Verdict.FAIL
