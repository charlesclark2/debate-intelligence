"""Whether a `card.markup` candidate chooses its sentences better than 2.2.0 (v1-e09-t54).

The PM's rulings of 2026-12-26, with the limits fixed before any candidate was recorded. An arm passes only
when all seven conditions hold over the 27 dev cards of golden set version 3, on the mean of three samples a
card, after the second question and the whole-sentence step. Dev moves only on the PM's ruling.

**The listed sentences.** The coach underlines one finding for a reason, "unless they're all different
warrants for the same claim". Some golden labels underline several. `further_findings.json` lists those
sentences, one session's reading and not a label. Conditions 1 to 4 leave them out of both sides: their
characters count neither as the tool's underlining nor as the coach's. Conditions 5 to 7 are read on the
ordinary figures. The sentences the reader was unsure of are scored like any other.

A figure is rounded to three decimals and then held against its limit. It scores a version: nothing here, or
in the platform, refuses or shortens a card because of its underlining.

It reads the local detail of a replay (`run_card_span_eval.py --detail`) and the saved snapshots, and prints
scores and case ids only. The first option checks that today's answers still give the figures the limits were
set from:

    .venv/bin/python -m tests.evals.card_spans.sentence_choice_rule --today <sample 4> <sample 5> <sample 6>
    .venv/bin/python -m tests.evals.card_spans.sentence_choice_rule --arm "Sonnet 5.6" <three detail.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans import split as splits
from tests.evals.card_spans.corpus import (
    DEFAULT_SNAPSHOTS,
    FIXTURES_DIR,
    SetupError,
    group_cases,
    load_text,
    read_corpus,
)
from tests.evals.card_spans.markup_choice_rule import Condition
from tests.evals.card_spans.metrics import scored_characters

from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.sentences import split_sentences

__all__ = ["LONGER_CARDS", "TODAY", "CardMarks", "Figures", "figures_of", "judge", "listed_sentences"]

FURTHER_FINDINGS: Final = Path(__file__).with_name("further_findings.json")
SAMPLES_PER_CARD: Final = 3

LONGER_CARDS: Final = frozenset(
    {
        "ld-006", "ld-016", "ld-017", "ld-020", "ld-021", "ld-023", "ld-024",
        "pf-004", "pf-008", "pf-010", "pf-024",
        "policy-003", "policy-014", "policy-021",
    }
)  # fmt: skip
"""The 14 dev cards whose own cut by the coach has 412 words or more. The other 13 are the shorter ones."""

POINTS_ABOVE: Final = 0.20
MAXIMUM_CARDS_ABOVE: Final = 7
MAXIMUM_LONGER_CARDS_ABOVE: Final = 3
MAXIMUM_SHARE: Final = 0.473
PRECISION_RISE: Final = 0.020
RECALL_FALL: Final = 0.020
LONGER_PRECISION_FALL: Final = 0.020
SHORTER_PRECISION_RISE: Final = 0.030
SHORTER_RECALL_FALL: Final = 0.050
LONGER_RECALL_TARGET: Final = 0.050
"""The gain inside longer cuts the PM asks to see reported. It passes or fails nothing."""


@dataclass(frozen=True)
class CardMarks:
    """One card in one sample, as positions of scored characters in its source."""

    cut: frozenset[int]
    tool: frozenset[int]
    coach: frozenset[int]
    listed: frozenset[int] = frozenset()
    lost: bool = False
    """Refused, or holding text its source does not."""


@dataclass(frozen=True)
class Figures:
    """What the conditions read. The first eight leave the listed sentences out; the rest are ordinary."""

    precision: float
    recall: float
    f1: float
    longer_recall_in_cut: float
    longer_precision: float
    shorter_precision: float
    shorter_recall: float
    share: float
    cards_above: tuple[str, ...]
    whole_cuts: int = 0
    lost_cards: int = 0


TODAY: Final = Figures(
    precision=0.477,
    recall=0.600,
    f1=0.485,
    longer_recall_in_cut=0.632,
    longer_precision=0.461,
    shorter_precision=0.495,
    shorter_recall=0.768,
    share=0.473,
    cards_above=(
        "ld-003", "ld-009", "pf-008", "pf-010", "pf-026", "pf-027", "pf-033", "policy-003", "policy-019",
    ),
)  # fmt: skip
"""card.markup 2.2.0 on Sonnet 5.6 at medium, from v1-e09-t39's three dev samples. The limits come from it."""


def _ratio(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def _scores(card: CardMarks, leave_out: bool) -> dict[str, float | None]:
    out = card.listed if leave_out else frozenset[int]()
    tool, coach = card.tool - out, card.coach - out
    both, inside = tool & coach, coach & card.cut
    precision, recall = _ratio(len(both), len(tool)), _ratio(len(both), len(coach))
    return {
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "recall_in_cut": len(both) / len(inside) if inside else None,
    }


def figures_of(samples: Mapping[str, Sequence[CardMarks]], *, leave_out: bool = True) -> Figures:
    """The figures of an arm: each card is the mean of its samples, and every card counts the same.

    `leave_out` off gives the ordinary figures for conditions 1 to 4, which are printed beside the others.
    """
    for case_id, cards in samples.items():
        if len(cards) != SAMPLES_PER_CARD:
            raise SetupError(f"{case_id} has {len(cards)} samples, not {SAMPLES_PER_CARD}")

    def mean(name: str, only: Callable[[str], bool]) -> float:
        by_card: list[float] = []
        for case_id, cards in samples.items():
            held = [value for card in cards if (value := _scores(card, leave_out)[name]) is not None]
            if only(case_id) and held:
                by_card.append(fmean(held))
        return round(fmean(by_card), 3)

    def every(_: str) -> bool:
        return True

    def longer(case_id: str) -> bool:
        return case_id in LONGER_CARDS

    def shorter(case_id: str) -> bool:
        return case_id not in LONGER_CARDS

    marked = {case_id: [card for card in cards if card.cut] for case_id, cards in samples.items()}
    shares = {
        case_id: (
            fmean(len(card.tool) / len(card.cut) for card in cards),
            fmean(len(card.coach & card.cut) / len(card.cut) for card in cards),
        )
        for case_id, cards in marked.items()
        if cards
    }
    return Figures(
        precision=mean("precision", every),
        recall=mean("recall", every),
        f1=mean("f1", every),
        longer_recall_in_cut=mean("recall_in_cut", longer),
        longer_precision=mean("precision", longer),
        shorter_precision=mean("precision", shorter),
        shorter_recall=mean("recall", shorter),
        share=round(fmean(tool for tool, _ in shares.values()), 3),
        cards_above=tuple(sorted(c for c, (tool, coach) in shares.items() if tool - coach >= POINTS_ABOVE)),
        whole_cuts=sum(card.tool == card.cut for cards in marked.values() for card in cards),
        lost_cards=sum(card.lost for cards in samples.values() for card in cards),
    )


def judge(arm: Figures) -> tuple[Condition, ...]:
    """The seven conditions, against the limits `TODAY` and the PM's distances give."""

    def at_least(value: float, limit: float) -> bool:
        return value >= round(limit, 3)

    longer_above = sum(case_id in LONGER_CARDS for case_id in arm.cards_above)
    precision, recall = TODAY.precision + PRECISION_RISE, TODAY.recall - RECALL_FALL
    longer_precision = TODAY.longer_precision - LONGER_PRECISION_FALL
    shorter_precision = TODAY.shorter_precision + SHORTER_PRECISION_RISE
    shorter_recall = TODAY.shorter_recall - SHORTER_RECALL_FALL
    return (
        Condition(
            1,
            f"Precision at least {precision:.3f}",
            f"{arm.precision:.3f}",
            at_least(arm.precision, precision),
        ),
        Condition(
            2,
            f"Recall at least {recall:.3f}, F1 at least {TODAY.f1:.3f}",
            f"{arm.recall:.3f}, {arm.f1:.3f}",
            at_least(arm.recall, recall) and at_least(arm.f1, TODAY.f1),
        ),
        Condition(
            3,
            f"Longer cards: recall inside the cut at least {TODAY.longer_recall_in_cut:.3f}, "
            f"precision at least {longer_precision:.3f}",
            f"{arm.longer_recall_in_cut:.3f}, {arm.longer_precision:.3f}",
            at_least(arm.longer_recall_in_cut, TODAY.longer_recall_in_cut)
            and at_least(arm.longer_precision, longer_precision),
        ),
        Condition(
            4,
            f"Shorter cards: precision at least {shorter_precision:.3f}, recall at least "
            f"{shorter_recall:.3f}",
            f"{arm.shorter_precision:.3f}, {arm.shorter_recall:.3f}",
            at_least(arm.shorter_precision, shorter_precision)
            and at_least(arm.shorter_recall, shorter_recall),
        ),
        Condition(
            5, f"Mean share at most {MAXIMUM_SHARE:.3f}", f"{arm.share:.3f}", arm.share <= MAXIMUM_SHARE
        ),
        Condition(
            6,
            f"At most {MAXIMUM_CARDS_ABOVE} cards 20 points above the coach, at most "
            f"{MAXIMUM_LONGER_CARDS_ABOVE} of them longer",
            f"{len(arm.cards_above)}, {longer_above} longer",
            len(arm.cards_above) <= MAXIMUM_CARDS_ABOVE and longer_above <= MAXIMUM_LONGER_CARDS_ABOVE,
        ),
        Condition(
            7,
            "No cut with every word underlined, and no card lost",
            f"{arm.whole_cuts}, {arm.lost_cards}",
            arm.whole_cuts == 0 and arm.lost_cards == 0,
        ),
    )


# --------------------------------------------------------------------------------------------
# From a replay's local detail to figures
# --------------------------------------------------------------------------------------------


def listed_sentences(path: Path = FURTHER_FINDINGS) -> dict[str, tuple[tuple[int, int], ...]]:
    """Each listed sentence as its paragraph and its number in it, by case id."""

    def place(label: str) -> tuple[int, int]:
        paragraph, sentence = label.removeprefix("P").split(".S")
        return int(paragraph), int(sentence)

    held: Mapping[str, Sequence[str]] = json.loads(path.read_text(encoding="utf-8"))["listed"]
    return {case_id: tuple(place(label) for label in labels) for case_id, labels in held.items()}


def _samples(details: Iterable[Path], snapshots: Path) -> dict[str, list[CardMarks]]:
    split = splits.read_split(splits.SPLIT_FILE)
    dev = {
        group.first.case_id: group.first
        for group in group_cases(read_corpus(FIXTURES_DIR))
        if split[group.first.case_id] == "dev"
    }
    listed, texts = listed_sentences(), {case_id: load_text(case, snapshots) for case_id, case in dev.items()}
    held: dict[str, list[CardMarks]] = {case_id: [] for case_id in dev}
    for path in details:
        rows: list[dict[str, Any]] = json.loads(path.expanduser().read_text(encoding="utf-8"))["cards"]
        if {row["case_ids"][0] for row in rows} != dev.keys():
            raise SetupError(f"{path} does not hold the {len(dev)} dev cards and no others")
        for row in rows:
            case_id = row["case_ids"][0]
            text, coach = texts[case_id].text, dev[case_id].coach
            numbered = NumberedSnapshot(texts[case_id])
            sentences: list[tuple[int, int]] = []
            for number, sentence in listed.get(case_id, ()):
                paragraph = numbered.paragraph(number)
                sentences.append(split_sentences(text, paragraph.start, paragraph.end)[sentence - 1])
            held[case_id].append(
                CardMarks(
                    cut=scored_characters(text, row["model"]["passages"]),
                    tool=scored_characters(text, row["model"]["underline"]),
                    coach=scored_characters(text, coach.underline),
                    listed=scored_characters(text, sentences),
                    lost=bool(row["refused"] or row["unsupported"]),
                )
            )
    return held


def _print(name: str, samples: Mapping[str, Sequence[CardMarks]]) -> Figures:
    arm, plain = figures_of(samples), figures_of(samples, leave_out=False)
    conditions = judge(arm)
    failed = [str(one.number) for one in conditions if not one.holds]
    print(f"\n{name}: {'fails ' + ', '.join(failed) if failed else 'passes'}\n")
    print("| | Asks | Figure | Holds |\n|---|---|---|---|")
    for one in conditions:
        print(f"| {one.number} | {one.asks} | {one.figure} | {'yes' if one.holds else 'no'} |")
    target = TODAY.longer_recall_in_cut + LONGER_RECALL_TARGET
    met = arm.longer_recall_in_cut >= round(target, 3)
    print(f"\nTarget, not a condition: recall inside longer cuts {target:.3f}: {'met' if met else 'not met'}")
    print(
        f"Ordinary figures: precision {plain.precision:.3f}, recall {plain.recall:.3f}, F1 {plain.f1:.3f}; "
        f"longer, inside the cut {plain.longer_recall_in_cut:.3f}, precision {plain.longer_precision:.3f}; "
        f"shorter, precision {plain.shorter_precision:.3f}, recall {plain.shorter_recall:.3f}"
    )
    print(f"20 points above the coach: {', '.join(arm.cards_above) or 'none'}")
    return arm


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--today", nargs=SAMPLES_PER_CARD, type=Path, metavar="DETAIL")
    parser.add_argument("--arm", nargs="+", action="append", default=[], metavar="NAME DETAIL...")
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    arguments = parser.parse_args(argv)
    snapshots = arguments.snapshots.expanduser()
    try:
        if arguments.today and _print("Today", _samples(arguments.today, snapshots)) != TODAY:
            raise SetupError("these are not the figures the limits were set from")
        for name, *details in arguments.arm:
            _print(name, _samples([Path(one) for one in details], snapshots))
    except (OSError, SetupError) as problem:
        print(f"sentence_choice_rule: {problem}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
