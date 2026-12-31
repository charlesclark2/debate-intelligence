"""A position's summary: what a model is sent, what code refuses of its answer, and when one is kept.

`v1-e32-t70`. Pure: names arrive as arguments, and nothing here is logged or named in a problem.

## What is sent

One position at a time (:func:`position_inputs`): its description, then the tags of its link chain with
their roles, its scenario names and internal links, its five most-read tags, up to three quoted texts of
each kind and up to six planks. Every text but the description, which is committed, is read as lowercase
words without a school, a team code or a tournament (:func:`~debate_core.arguments.landscape.tag_scrub.
card_tag`), so a number in one may have lost its decimal point.

A position is asked about only over the minimum (:meth:`PositionInputs.clears_the_minimum`): two teams,
three different tags, and one tag two or more teams read. Without the last, one team's file would stand
as what "teams" argue.

## What is refused

:func:`answer_problems`, each problem in words that quote nothing of the answer, since a retry's prompt
carries them. The checks can't tell a true sentence from a false one: a reversed claim built from the right
words passes them all, and only the coach's reading finds it.

## When a saved one is kept

:func:`still_stands`: the description is unchanged, every input it cites is still held, and at least half of
today's inputs are ones it was written from. Order, rank and team counts never ask again.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Final

from pydantic import JsonValue

from debate_core.arguments.landscape.matcher import tag_words
from debate_core.arguments.landscape.model_stage import echoes
from debate_core.domain.landscape import PositionKind, Taxonomy
from debate_core.domain.landscape_report import ChainRole, LandscapeReport, PositionStats
from debate_core.domain.landscape_summaries import (
    MAX_SENTENCES,
    PositionSummaryAnswer,
    SavedSummary,
    SummarySentence,
)
from debate_core.domain.landscape_texts import AnalyticTextKind

__all__ = [
    "FIRST_WORDS",
    "MAX_CHARACTERS",
    "MAX_WORDS",
    "AnswerProblem",
    "PositionInputs",
    "SummaryInput",
    "SummaryVocabulary",
    "answer_problems",
    "as_today",
    "digest_of",
    "position_inputs",
    "still_stands",
]

MAX_WORDS: Final = 30
MAX_CHARACTERS: Final = 420
"""Of the whole summary, the space between its two sentences included."""
COPIED_RUN: Final = 8
"""Words in a row no sentence may share with an input. Many tags are under the twelve
:func:`~debate_core.arguments.landscape.model_stage.echoes` uses for a rationale."""
WHOLE_TAG_WORDS: Final = 5
"""An input of this many words or more is not repeated whole."""

TOP_TAGS: Final = 5
QUOTED_TEXTS: Final = 3
PLANKS: Final = 6
MINIMUM_TEAMS: Final = 2
MINIMUM_TAGS: Final = 3
SHARED_BY_TEAMS: Final = 2

FIRST_WORDS: Final = frozenset(
    {"Teams", "They", "The", "This", "It", "Some", "One", "Other", "If", "When", "Because"}
)
"""The words a sentence may start with, the prompt's own list: any other could be a name's capital."""

_DESCRIPTION: Final = "description"
_ROLE_NAMES: Final = {role: role.value.replace("_", " ") for role in ChainRole}
_TEXT_NAMES: Final = {
    AnalyticTextKind.CP_TEXT: "counterplan text",
    AnalyticTextKind.K_ALTERNATIVE: "alternative",
    AnalyticTextKind.ROLE_OF_THE_BALLOT: "role of the ballot",
}

_WORD: Final = re.compile(r"[^\W_]+")
_ALLOWED: Final = re.compile(r"(?:[^\W_]|[ .,;:'’()/%$&–—-])+")
"""Letters, digits, spaces and plain punctuation: no quotation mark, Markdown, link or line break."""
_SECOND_SENTENCE: Final = re.compile(r"[.!?]\s+[^\W\d_a-z]")
_NUMERAL: Final = re.compile(r"\d+(?:[.,]\d+)*")
_NUMBER_WORDS: Final = frozenset(
    [
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
        "eleven",
        "twelve",
        "thirteen",
        "fourteen",
        "fifteen",
        "sixteen",
        "seventeen",
        "eighteen",
        "nineteen",
        "twenty",
        "thirty",
        "forty",
        "fifty",
        "sixty",
        "seventy",
        "eighty",
        "ninety",
        "hundred",
        "hundreds",
        "thousand",
        "thousands",
        "million",
        "millions",
        "billion",
        "billions",
        "trillion",
        "trillions",
        "dozen",
        "dozens",
        "half",
        "halves",
        "third",
        "thirds",
        "quarter",
        "quarters",
        "twice",
        "double",
        "triple",
        "percent",
        "zero",
    ]
)
_COUNTED: Final = re.compile(
    r"\b(?:most|many|few|fewer|several|all|both|half|every|each|majority|dozens|no)\s+(?:of\s+)?(?:the\s+)?"
    r"(?:[a-z]+\s+)?(?:teams?|schools?|debaters?|programs?|squads?|versions?)\b"
)


def digest_of(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class SummaryInput:
    """One text a position's prompt sends, with what it is."""

    is_a: str
    text: str = field(repr=False)

    @property
    def digest(self) -> str:
        """Of its words alone: the same tag in another role is the same input."""
        return digest_of(self.text)


@dataclass(frozen=True, slots=True)
class PositionInputs:
    """What one position's prompt sends, and what the minimum reads."""

    topic_id: str
    position_id: str
    kind: PositionKind
    label: str
    description: str
    teams: int
    inputs: tuple[SummaryInput, ...] = field(repr=False)
    """The description first, when it has one."""
    tags: int
    """Its different tags, after the scrub."""
    shared_tags: int
    """Of its tags, those two or more teams read."""
    words_taken_out: int
    """Words the scrub took out of its inputs."""

    @property
    def clears_the_minimum(self) -> bool:
        return self.teams >= MINIMUM_TEAMS and self.tags >= MINIMUM_TAGS and self.shared_tags >= 1

    @property
    def disclosed(self) -> tuple[SummaryInput, ...]:
        """The inputs that came from disclosed files: all but the description."""
        return tuple(one for one in self.inputs if one.is_a != _DESCRIPTION)

    def by_id(self) -> dict[str, SummaryInput]:
        return {f"i{number}": one for number, one in enumerate(self.inputs, start=1)}

    def variables(self) -> dict[str, JsonValue]:
        """The prompt's variables."""
        listed = [{"id": name, "is": one.is_a, "text": one.text} for name, one in self.by_id().items()]
        return {
            "kind": self.kind.value,
            "label": self.label,
            "inputs": json.dumps(listed, ensure_ascii=False),
        }


def position_inputs(
    report: LandscapeReport, stats: PositionStats, scrub: Callable[[str], str | None]
) -> PositionInputs:
    """What `stats`' position would send, each disclosed text through `scrub`."""
    of = stats.position_id
    description = report.position_descriptions.get(of, "")
    top = [card for card in report.top_cards if card.position_id == of and card.rank <= TOP_TAGS]
    found: list[tuple[str, str | None]] = [
        (_ROLE_NAMES[card.role], card.tag) for card in report.chain_cards if card.position_id == of
    ]
    impacts = [card for card in report.impact_cards if card.position_id == of]
    found += [("scenario", card.scenario) for card in impacts]
    found += [(_ROLE_NAMES[ChainRole.INTERNAL_LINK], card.internal_link_tag) for card in impacts]
    found += [("tag", card.tag) for card in top]
    if report.texts is not None:
        for kind, name in _TEXT_NAMES.items():
            quoted = [one for one in report.texts.positions if (one.position_id, one.kind) == (of, kind)]
            found += [(name, text.text) for one in quoted for text in one.texts[:QUOTED_TEXTS]]
        planks = [
            plank
            for one in report.texts.planks
            if one.position_id == of
            for group in one.groups
            for plank in group.planks
        ]
        found += [("plank", plank.text) for plank in planks[:PLANKS]]
    inputs = [SummaryInput(_DESCRIPTION, description)] if description else []
    seen: set[str] = set()
    taken_out = 0
    for is_a, raw in found:
        if raw is None:
            continue
        text = scrub(raw) or ""
        words = tag_words(raw)
        if words in seen:
            continue
        seen.add(words)
        taken_out += len(words.split()) - len(text.split())
        if text and all(text != one.text for one in inputs):
            inputs.append(SummaryInput(is_a, text))
    tags = [(scrub(card.tag), card.teams_reading) for card in top if card.tag is not None]
    return PositionInputs(
        topic_id=report.header.topic_id,
        position_id=of,
        kind=stats.kind,
        label=stats.label,
        description=description,
        teams=stats.teams,
        inputs=tuple(inputs),
        tags=len({tag for tag, _ in tags if tag}),
        shared_tags=sum(teams >= SHARED_BY_TEAMS for tag, teams in tags if tag),
        words_taken_out=taken_out,
    )


@dataclass(frozen=True, slots=True)
class SummaryVocabulary:
    """The words of a topic's taxonomy, which a capitalised word may be: its labels and descriptions."""

    words: frozenset[str] = field(repr=False)

    @classmethod
    def of(cls, taxonomy: Taxonomy) -> SummaryVocabulary:
        return cls(
            frozenset(
                word
                for one in taxonomy.positions
                for text in (one.label, one.description or "")
                for word in _words(text)
            )
        )


@dataclass(frozen=True, slots=True)
class AnswerProblem:
    """What is wrong with an answer, in words that quote nothing of it: a retry's prompt carries them."""

    type: str
    msg: str


def answer_problems(
    answer: PositionSummaryAnswer, held: PositionInputs, vocabulary: SummaryVocabulary
) -> tuple[AnswerProblem, ...]:
    """Every check `answer` fails, in order; none for an answer with no sentence, which is a good one."""
    found: dict[AnswerProblem, None] = {}
    for sentence in answer.sentences:
        found.update(dict.fromkeys(_support_problems(sentence, held)))
        found.update(dict.fromkeys(_shape_problems(sentence.text)))
        found.update(dict.fromkeys(_word_problems(sentence.text, held, vocabulary)))
    said = " ".join(one.text for one in answer.sentences)
    if len(answer.sentences) > MAX_SENTENCES or len(said) > MAX_CHARACTERS:
        found[AnswerProblem("too_long", f"the sentences are over {MAX_CHARACTERS} characters together")] = (
            None
        )
    if _copies(said, held):
        found[
            AnswerProblem("copied", f"it repeats {COPIED_RUN} words in a row, or a whole tag, from an input")
        ] = None
    return tuple(found)


def _support_problems(sentence: SummarySentence, held: PositionInputs) -> Iterable[AnswerProblem]:
    by_id = held.by_id()
    if len(set(sentence.supports)) != len(sentence.supports):
        yield AnswerProblem("support_twice", "a sentence names the same input twice")
    if any(name not in by_id for name in sentence.supports):
        yield AnswerProblem("support_unknown", "a sentence names an input that is not in the list")
    elif all(by_id[name].is_a == _DESCRIPTION for name in sentence.supports):
        yield AnswerProblem("support_missing", "a sentence is supported by the description alone")


def _shape_problems(text: str) -> Iterable[AnswerProblem]:
    if len(text.split()) > MAX_WORDS:
        yield AnswerProblem("sentence_too_long", f"a sentence is over {MAX_WORDS} words")
    if not _ALLOWED.fullmatch(text):
        yield AnswerProblem("marks", "a sentence holds a quotation mark, formatting or a line break")
    if not text.endswith(".") or _SECOND_SENTENCE.search(text):
        yield AnswerProblem("one_sentence", "each text is one sentence that ends with a period")
    first = _WORD.match(text)
    if first is None or first[0] not in FIRST_WORDS:
        yield AnswerProblem("first_word", "a sentence starts with a word that is not on the list")


def _word_problems(text: str, held: PositionInputs, vocabulary: SummaryVocabulary) -> Iterable[AnswerProblem]:
    own = f"{held.label} {held.description}"
    if not _numbers(text) <= _numbers(own):
        yield AnswerProblem(
            "number", "a sentence holds a number that is not in the position's name or description"
        )
    if _COUNTED.search(text.casefold()):
        yield AnswerProblem("counts_teams", "a sentence says how many teams or versions there are")
    spoken = [frozenset(_words(one.text)) for one in held.disclosed]
    for word in _WORD.findall(text)[1:]:
        folded = word.casefold()
        if word == folded or folded in vocabulary.words:
            continue
        if sum(folded in words for words in spoken) < 2:
            yield AnswerProblem(
                "capital", "a word with a capital is neither the topic's own nor in two of the inputs"
            )
            return


def _copies(said: str, held: PositionInputs) -> bool:
    padded = f" {tag_words(said)} "
    return any(echoes(said, one.text, COPIED_RUN) for one in held.inputs) or any(
        len(words.split()) >= WHOLE_TAG_WORDS and f" {words} " in padded
        for words in (tag_words(one.text) for one in held.disclosed)
    )


def _words(text: str) -> list[str]:
    return [word.casefold() for word in _WORD.findall(text)]


def _numbers(text: str) -> frozenset[str]:
    """The numbers of `text`, in digits (`2.5` is one) or in words; "one" is none."""
    words = _words(text)
    return frozenset(
        [
            *_NUMERAL.findall(text),
            *(word for word in words if word in _NUMBER_WORDS),
            # A fraction or a superscript the pattern above does not read: any such character counts.
            *(char for char in text if char.isnumeric() and not char.isdecimal()),
        ]
    )


def still_stands(saved: SavedSummary, held: PositionInputs) -> bool:
    """Whether what asking about the position came to still answers for today's inputs."""
    today = {one.digest for one in held.disclosed}
    citable = today | {one.digest for one in held.inputs}
    return (
        saved.description == digest_of(held.description)
        and all(cite in citable for sentence in saved.sentences for cite in sentence.cites)
        and 2 * len(today & set(saved.inputs)) >= len(today)
    )


def as_today(saved: SavedSummary, held: PositionInputs) -> PositionSummaryAnswer:
    """A saved summary that :func:`still_stands`, with today's ids: what the checks read again."""
    ids = {one.digest: name for name, one in reversed(held.by_id().items())}
    return PositionSummaryAnswer(
        sentences=tuple(
            SummarySentence(text=one.text, supports=tuple(ids[cite] for cite in one.cites))
            for one in saved.sentences
        )
    )
