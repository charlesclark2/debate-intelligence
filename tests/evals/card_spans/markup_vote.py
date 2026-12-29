"""Whether underlining only what two of three saved answers mark is closer to the coach's (v1-e09-t81).

The PM's rule of 2026-12-28, committed before the count: asking the model several times is worth a recording
only if, against the mean of the three single answers on the same cuts, the vote's mean underline F1 is at
least 0.03 higher, its mean recall is at most 0.02 lower, its F1 on LD cards is not lower, and its F1 is still
higher with the card that gains most left out. A difference is rounded to three decimals and then held against
its limit.

* **The cards.** A card counts only when its three answers hold the same cut. Below 15 cards nothing is
  judged.
* **A mark.** An answer marks a sentence when its underlining, grown to whole sentences as dev grows it,
  touches any of it. The vote underlines the sentence whole, as far as the cut goes. A refused answer marks
  nothing.
* **The scores** are the committed reports': characters of the underlining, against the coach's. Beside them
  the same is counted in sentences, where one is the coach's when any of it is underlined. That judges
  nothing.

One command replays the three committed reports from the saved answers, stops unless each reproduces, and
prints the count: figures and case ids only. It calls no model:

    .venv/bin/python -m tests.evals.card_spans.markup_vote
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans import split as splits
from tests.evals.card_spans.corpus import (
    DEFAULT_SNAPSHOTS,
    FIXTURES_DIR,
    REPO_ROOT,
    GoldenCase,
    SetupError,
    group_cases,
    load_text,
    read_corpus,
)
from tests.evals.card_spans.markup_choice_rule import BASELINES, Condition
from tests.evals.card_spans.metrics import f1, ratio, scored_characters
from tests.evals.card_spans.sentence_choice_rule import LONGER_CARDS

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.sentences import split_sentences
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

__all__ = ["Answer", "CardAnswers", "Scores", "judge", "same_cut", "voted"]

SAMPLES: Final = (4, 5, 6)
SAVED_ANSWERS: Final = Path("~/.debate-intelligence/t39-golden-3/dev-state")
"""Dev's state on version 3's dev cards, one folder a sample (v1-e09-t39)."""
REPORT: Final = (
    "card.select-1.4.0+card.markup-2.2.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6"
    "__dev__golden-3__whole-sentences__sample-{sample}.json"
)

LEAST_CARDS: Final = 15
LEAST_CARDS_IN_A_ROW: Final = 8
"""A row of fewer cards is shown and is no result."""
VOTES_ASKED: Final = 2
F1_RISE: Final = 0.030
RECALL_FALL: Final = 0.020

type Characters = frozenset[int]


@dataclass(frozen=True)
class Answer:
    """One saved answer, as positions of scored characters in the card's source."""

    cut: Characters
    underline: Characters


@dataclass(frozen=True)
class CardAnswers:
    """One card: the coach's underlining, its source's sentences, and its three saved answers."""

    case_id: str
    event: str
    coach: Characters
    sentences: tuple[Characters, ...]
    answers: tuple[Answer, ...]
    markup_usd: float = 0.0
    """What the three `card.markup` calls cost together."""


@dataclass(frozen=True)
class Scores:
    precision: float
    recall: float
    f1: float


def same_cut(card: CardAnswers) -> bool:
    """Whether every answer holds the same cut, and there is one."""
    first = card.answers[0].cut
    return bool(first) and all(answer.cut == first for answer in card.answers)


def voted(card: CardAnswers, least: int = VOTES_ASKED) -> Characters:
    """The cut's sentences that at least `least` of the answers mark, each underlined whole."""
    cut = card.answers[0].cut
    return frozenset[int]().union(
        *(
            sentence & cut
            for sentence in card.sentences
            if sum(not sentence.isdisjoint(answer.underline) for answer in card.answers) >= least
        )
    )


def marked_by(cards: Sequence[CardAnswers]) -> Counter[int]:
    """How many of the cards' sentences exactly one, two and three of their answers mark."""
    return Counter(
        votes
        for card in cards
        for sentence in card.sentences
        if (votes := sum(not sentence.isdisjoint(answer.underline) for answer in card.answers))
    )


def _scores(both: int, tool: int, coach: int) -> Scores:
    precision, recall = ratio(both, tool), ratio(both, coach)
    return Scores(precision, recall, f1(precision, recall))


def by_characters(card: CardAnswers, underline: Characters) -> Scores:
    return _scores(len(underline & card.coach), len(underline), len(card.coach))


def by_sentences(card: CardAnswers, underline: Characters) -> Scores:
    tool = {place for place, one in enumerate(card.sentences) if not one.isdisjoint(underline)}
    coach = {place for place, one in enumerate(card.sentences) if not one.isdisjoint(card.coach)}
    return _scores(len(tool & coach), len(tool), len(coach))


type Scorer = Callable[[CardAnswers, Characters], Scores]


def _mean(scores: Sequence[Scores]) -> Scores:
    return Scores(*(fmean(getattr(one, name) for one in scores) for name in ("precision", "recall", "f1")))


def of_single_answers(card: CardAnswers, scorer: Scorer = by_characters) -> Scores:
    """The mean of the card's answers, each scored alone."""
    return _mean([scorer(card, answer.underline) for answer in card.answers])


def of_the_vote(card: CardAnswers, scorer: Scorer = by_characters, least: int = VOTES_ASKED) -> Scores:
    return scorer(card, voted(card, least))


def gains_most(cards: Sequence[CardAnswers], scorer: Scorer = by_characters) -> CardAnswers:
    """The card whose F1 the vote raises most over its single answers."""
    return max(cards, key=lambda card: of_the_vote(card, scorer).f1 - of_single_answers(card, scorer).f1)


def judge(cards: Sequence[CardAnswers], scorer: Scorer = by_characters) -> tuple[Condition, ...]:
    """The PM's four conditions over cards whose answers share a cut."""

    def change(of: Sequence[CardAnswers], name: str) -> float:
        vote, single = (_mean([one(card, scorer) for card in of]) for one in (of_the_vote, of_single_answers))
        return round(getattr(vote, name) - getattr(single, name), 3) + 0.0  # never -0.000

    ld_cards = [card for card in cards if card.event == "LD"]
    if not ld_cards or len(cards) < 2:
        raise SetupError("the rule needs an LD card, and a second card beside the best one")
    best = gains_most(cards, scorer)
    whole, recall, ld = change(cards, "f1"), change(cards, "recall"), change(ld_cards, "f1")
    without = change([card for card in cards if card is not best], "f1")
    return (
        Condition(1, f"F1 at least {F1_RISE:.3f} higher", f"{whole:+.3f}", whole >= F1_RISE),
        Condition(2, f"Recall at most {RECALL_FALL:.3f} lower", f"{recall:+.3f}", recall >= -RECALL_FALL),
        Condition(3, f"F1 on the {len(ld_cards)} LD cards not lower", f"{ld:+.3f}", ld >= 0),
        Condition(4, f"F1 still higher without `{best.case_id}`", f"{without:+.3f}", without > 0),
    )


# --------------------------------------------------------------------------------------------
# From the saved answers to cards
# --------------------------------------------------------------------------------------------


def _replayed(sample: int, saved: Path, snapshots: Path, detail: Path) -> dict[str, Any]:
    """The detail of one sample's replay, by case id; :class:`SetupError` unless it reproduces its report."""
    report = BASELINES / REPORT.format(sample=sample)
    said = io.StringIO()
    options = {
        "--as-recorded": report,
        "--cassettes": saved / f"sample-{sample}" / "cassettes",
        "--snapshots": snapshots,
        "--detail": detail,
    }
    with contextlib.redirect_stdout(said):
        code = harness.main([str(part) for option in options.items() for part in option])
    if code != 0 or f"this replay reproduces {report}" not in said.getvalue():
        raise SetupError(f"sample {sample} does not replay to its committed report (exit {code})")
    rows = json.loads((detail / report.stem / harness.DETAIL_NAME).read_text(encoding="utf-8"))["cards"]
    return {row["case_ids"][0]: row for row in rows}


def _markup_costs(folder: Path, pricing: ModelPricing) -> dict[str, float]:
    """What each saved `card.markup` answer cost, by its card's research need. No text is printed."""
    costs: dict[str, float] = {}
    for path in sorted(folder.glob("*/card.markup/*.json")):
        saved = json.loads(path.read_text(encoding="utf-8"))
        need, usage = saved["request"]["prompt"]["variables"]["research_need"], saved["response"]["usage"]
        model = saved["response"]["route"]["model_id"]
        cost = pricing.structured_cost(model, usage["input_tokens"], usage["output_tokens"])
        if need in costs or cost is None:
            raise SetupError(f"{path.name}: a second markup answer for one card, or one with no price")
        costs[need] = cost
    return costs


def answers_of(case: GoldenCase, rows: Sequence[Mapping[str, Any]], snapshots: Path) -> CardAnswers:
    """One card from its row in each sample's detail."""
    source = load_text(case, snapshots)
    numbered, text = NumberedSnapshot(source), source.text
    paragraphs = [numbered.paragraph(number) for number in range(1, numbered.paragraph_count + 1)]
    return CardAnswers(
        case_id=case.case_id,
        event=case.event,
        coach=scored_characters(text, case.coach.underline),
        sentences=tuple(
            scored_characters(text, [sentence])
            for paragraph in paragraphs
            for sentence in split_sentences(text, paragraph.start, paragraph.end)
        ),
        answers=tuple(
            Answer(
                cut=scored_characters(text, row["model"]["passages"]),
                underline=scored_characters(text, row["model"]["underline"]),
            )
            for row in rows
        ),
    )


def read_cards(saved: Path, snapshots: Path) -> list[CardAnswers]:
    """The dev cards with their three saved answers, once each sample has replayed to its report."""
    split = splits.read_split(splits.SPLIT_FILE)
    dev = [
        group.first
        for group in group_cases(read_corpus(FIXTURES_DIR))
        if split[group.first.case_id] == splits.DEV
    ]
    pricing = ModelPricing.load(REPO_ROOT / "config" / PRICING_FILE_NAME)
    details: list[dict[str, Any]] = []
    costs: list[dict[str, float]] = []
    with tempfile.TemporaryDirectory() as folder:
        for sample in SAMPLES:
            details.append(_replayed(sample, saved, snapshots, Path(folder)))
            costs.append(_markup_costs(saved / f"sample-{sample}" / "cassettes", pricing))
            if details[-1].keys() != {case.case_id for case in dev}:
                raise SetupError(f"sample {sample} does not hold the {len(dev)} dev cards and no others")
    cards: list[CardAnswers] = []
    for case in dev:
        card = answers_of(case, [detail[case.case_id] for detail in details], snapshots)
        paid = sum(cost[case.research_need] for cost in costs)
        cards.append(replace(card, markup_usd=paid))
    return cards


# --------------------------------------------------------------------------------------------
# What is printed
# --------------------------------------------------------------------------------------------


def _rows(cards: Sequence[CardAnswers]) -> list[tuple[str, list[CardAnswers]]]:
    return [
        ("All", list(cards)),
        ("Longer", [card for card in cards if card.case_id in LONGER_CARDS]),
        ("Shorter", [card for card in cards if card.case_id not in LONGER_CARDS]),
        ("LD", [card for card in cards if card.event == "LD"]),
    ]


def _figures(cards: Sequence[CardAnswers], scorer: Scorer) -> None:
    ways: tuple[tuple[str, int | None], ...] = (
        ("Mean of the single answers", None),
        ("At least two of three", VOTES_ASKED),
        ("At least one", 1),
        ("All three", len(SAMPLES)),
    )
    print("\n| Cards | Underlined when marked by | Precision | Recall | F1 | Every word underlined |")
    print("|---|---|---|---|---|---|")
    for name, row in _rows(cards):
        few = ", too few to be a result" if len(row) < LEAST_CARDS_IN_A_ROW else ""
        for way, least in ways if row else ():
            if least is None:
                mean = _mean([of_single_answers(card, scorer) for card in row])
                full = sum(answer.underline == answer.cut for card in row for answer in card.answers)
                count = f"{full} of {len(row) * len(SAMPLES)} answers"
            else:
                mean = _mean([of_the_vote(card, scorer, least) for card in row])
                full = sum(voted(card, least) == card.answers[0].cut for card in row)
                count = f"{full} of {len(row)} cuts"
            figures = f"{mean.precision:.3f} | {mean.recall:.3f} | {mean.f1:.3f}"
            print(f"| {name} ({len(row)}{few}) | {way} | {figures} | {count} |")


def _conditions(cards: Sequence[CardAnswers], scorer: Scorer) -> None:
    print("\n| | Asks | Vote less single answers | Holds |\n|---|---|---|---|")
    for one in judge(cards, scorer):
        print(f"| {one.number} | {one.asks} | {one.figure} | {'yes' if one.holds else 'no'} |")


def print_count(cards: Sequence[CardAnswers]) -> int:
    """Print the count over `cards`; 3 when too few share a cut to judge, else 0."""
    counted, left_out = [card for card in cards if same_cut(card)], [c for c in cards if not same_cut(c)]
    events = Counter(card.event for card in counted)
    print(f"{len(counted)} of {len(cards)} cards hold the same cut in all three samples:")
    for event, total in sorted(Counter(card.event for card in cards).items()):
        print(f"* {event}: {events[event]} of {total}")
    print(f"Left out: {', '.join(card.case_id for card in left_out) or 'none'}")
    if len(counted) < LEAST_CARDS:
        pairs = sum(len({answer.cut for answer in card.answers}) == VOTES_ASKED for card in left_out)
        print(f"STOP: fewer than {LEAST_CARDS} cards. {pairs} more hold the same cut in two samples")
        return 3
    failed = [str(one.number) for one in judge(counted) if not one.holds]
    print(f"\nThe vote {'fails ' + ', '.join(failed) if failed else 'passes'}")
    _conditions(counted, by_characters)
    print("\nScored as the committed reports score:")
    _figures(counted, by_characters)
    print("\nCounted in sentences, which judges nothing:")
    _conditions(counted, by_sentences)
    _figures(counted, by_sentences)
    marked = marked_by(counted)
    print(f"\nSentences marked by one answer: {marked[1]}; by two: {marked[2]}; by all three: {marked[3]}")
    three = fmean(card.markup_usd for card in counted)
    print(f"\nThree card.markup calls cost ${three:.4f} a card, one ${three / len(SAMPLES):.4f}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--saved", type=Path, default=SAVED_ANSWERS, help="the folder of the three samples")
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    arguments = parser.parse_args(argv)
    try:
        return print_count(read_cards(arguments.saved.expanduser(), arguments.snapshots.expanduser()))
    except (OSError, SetupError) as problem:
        print(f"markup_vote: {problem}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
