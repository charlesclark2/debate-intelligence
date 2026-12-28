"""Whether asking once more for one passage helps, on dev and on the coach's real cuts (v1-e09-t73).

The PM's ruling of 2026-12-27, committed before anything was recorded and never changed after. **Every
condition must hold, or it is a miss and nothing is turned on.**

**On the golden set's dev cards**: three samples, each beside prod's saved sample of the same number.

1. `pf-033` is asked about in every sample, and no other card is.
2. The other 26 cards' rows are the saved sample's, figure for figure. They are so by construction, since
   nothing is asked about them: they prove the code, not the question's words.
3. Every cut is one unbroken run of whole paragraphs, with no unsupported text and no refusal.
4. `pf-033`: the second answer is kept in at least 2 of the 3 samples.
5. `pf-033`: selection F1 averages at least 0.50, and in no sample is below its first cut's.
6. `pf-033`: at least 0.80 of the coach's underlined words are inside each cut the second answer made.
7. Selection F1 over the 27 cards averages at least 0.657.
8. Underline recall over the 27 averages at least 0.514, which is 0.005 below 0.519.
9. LD, 10 cards: selection F1 and underline recall are exactly the saved sample's.

**On the real cuts** (`real_needs.py ask-again`), read by count alone:

10. At least 4 are asked about.
11. The second answer is kept on at least 3.
12. The coach calls at least three quarters of the kept cards usable, rounded up.
13. The coach finds none that claims what its author does not.
14. The dev site's long card, if it is asked about, has a second card and the coach calls it usable.

The coach's two answers for each card are in the `answers.csv` beside the Word files. This asks no model, and
prints counts, scores and golden case ids only:

    python -m tests.evals.card_spans.far_passages_rule --reports DIR --real-cuts FOLDER --answers CSV

Exit status: 0 passed, 1 missed, 2 not ready or not this trial's reports.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.cuts_reports import condition_table, dev_rows, read_report
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import REPO_ROOT
from tests.evals.card_spans.second_look_rule import Condition

from debate_core.evidence.far_passages import FAR_PASSAGES_REVISION
from debate_core.evidence.selection_contract import CARD_SELECT_AGAIN_PROMPT_ID, SecondSelection

__all__ = [
    "ANSWER_COLUMNS",
    "SECOND_CUTS_FORMAT",
    "SECOND_CUTS_NAME",
    "RealCut",
    "judge_dev",
    "judge_real",
    "main",
    "read_answers",
    "read_real_cuts",
    "read_trial",
]

BASELINES: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
SAVED: Final = "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3__*sample-{}.json"
TRIAL: Final = "card.select-1.1.0+card.select_again-1.0.0+card.markup-2.0.0__*sample-{}.json"
SELECT_AGAIN_VERSION: Final = "1.0.0"
SAMPLES: Final = (1, 2, 3)

ASKED_CARD: Final = "pf-033"
LEAST_KEPT_SAMPLES: Final = 2
LEAST_F1_OF_THE_CARD: Final = 0.50
LEAST_UNDERLINING_INSIDE: Final = 0.80
LEAST_F1: Final = 0.657
LEAST_UNDERLINE_RECALL: Final = 0.514
DEV_CARDS: Final = 27
LD_CARDS: Final = 10

LEAST_REAL_ASKED: Final = 4
LEAST_REAL_KEPT: Final = 3
LEAST_REAL_USABLE: Final = 0.75

SECOND_CUTS_NAME: Final = "second-cuts.json"
SECOND_CUTS_FORMAT: Final = "second-cuts/1"
ANSWER_COLUMNS: Final = (
    "Card",
    "Does it prove the sentence you asked for, with nothing essential missing? (yes or no)",
    "Does it claim anything the author doesn't? (yes or no)",
)

type Row = Mapping[str, Any]
type Report = Mapping[str, Any]


@dataclass(frozen=True)
class RealCut:
    """What became of one real cut's second question: no need, title or source."""

    known_long: bool
    second: str
    card: str | None
    """The Word file's name without its ending, for a kept second answer."""


# The golden set's dev cards ---------------------------------------------------------------------------------


def _only(folder: Path, pattern: str) -> Report:
    found = sorted(folder.glob(pattern))
    if len(found) != 1:
        raise SetupError(f"{folder} holds {len(found)} reports named {pattern}, not one")
    return read_report(found[0])


def read_trial(reports: Path, baselines: Path = BASELINES) -> list[tuple[Report, Report]]:
    """Each sample's saved report and the trial's beside it; anything else than this trial is refused."""
    pairs = []
    for sample in SAMPLES:
        saved, trial = _only(baselines, SAVED.format(sample)), _only(reports, TRIAL.format(sample))
        named = f"sample {sample} of the trial"
        if saved["run"].get("sample") != sample or trial["run"].get("sample") != sample:
            raise SetupError(f"{named} or its saved report is another sample")
        versions = {one["prompt_id"]: (one["version"], one["body_sha256"]) for one in trial["prompts"]}
        again = versions.pop(CARD_SELECT_AGAIN_PROMPT_ID, (None, None))
        if again[0] != SELECT_AGAIN_VERSION or versions != {
            one["prompt_id"]: (one["version"], one["body_sha256"]) for one in saved["prompts"]
        }:
            raise SetupError(f"{named} names other prompt versions")
        if (trial["run"].get("far_passages") or {}).get("rule") != FAR_PASSAGES_REVISION:
            raise SetupError(f"{named} was made with another revision of the rule for far-apart passages")
        if (trial["route"], trial.get("prompt_routes")) != (saved["route"], saved.get("prompt_routes")):
            raise SetupError(f"{named} was not recorded on prod's route")
        if golden_set_of(trial) != golden_set_of(saved):
            raise SetupError(f"{named} was scored on another golden set")
        if dev_rows(trial).keys() != dev_rows(saved).keys() or len(dev_rows(trial)) != DEV_CARDS:
            raise SetupError(f"{named} does not hold the {DEV_CARDS} dev cards")
        pairs.append((saved, trial))
    return pairs


def _mean(rows: Sequence[Row], metric: str) -> float:
    return fmean(row["scores"][metric] or 0.0 for row in rows)


def _ld(report: Report) -> list[Row]:
    return [row for row in dev_rows(report).values() if row["event"] == "LD"]


def judge_dev(pairs: Sequence[tuple[Report, Report]]) -> list[Condition]:
    """Conditions 1 to 9."""
    trials = [dev_rows(trial) for _, trial in pairs]
    rows = [row for trial in trials for row in trial.values()]
    asked = [sorted(card for card, row in trial.items() if "second_selection" in row) for trial in trials]
    others = sum(
        row != trial[card]
        for (saved, _), trial in zip(pairs, trials, strict=True)
        for card, row in dev_rows(saved).items()
        if card != ASKED_CARD
    )
    broken = sum(
        trial["run"].get("cards_cut_partway_through_a_paragraph", 0)
        + trial["run"].get("cards_cut_as_several_passages", 0)
        for _, trial in pairs
    )
    unsupported = sum(bool(row["unsupported"]) for row in rows)
    refused = sum(bool(row["refused"]) for row in rows)
    first = [dev_rows(saved)[ASKED_CARD]["scores"]["selection_f1"] for saved, _ in pairs]
    second = [trial[ASKED_CARD]["scores"]["selection_f1"] or 0.0 for trial in trials]
    kept = [
        trial[ASKED_CARD]
        for trial in trials
        if trial[ASKED_CARD].get("second_selection") == SecondSelection.KEPT.value
    ]
    inside = [
        row["counts"]["underline_coach_in_selection"] / row["counts"]["underline_coach"] for row in kept
    ]
    f1, recall = _mean(rows, "selection_f1"), _mean(rows, "underline_recall")
    ld = [
        [(_mean(_ld(report), "selection_f1"), _mean(_ld(report), "underline_recall")) for report in pair]
        for pair in pairs
    ]
    same_ld = all(before == after for before, after in ld) and all(
        len(_ld(trial)) == LD_CARDS for _, trial in pairs
    )

    def each(values: Sequence[float]) -> str:
        return ", ".join(f"{value:.3f}" for value in values) or "none"

    return [
        Condition(
            "1",
            f"`{ASKED_CARD}` asked about in every sample, and no other",
            "; ".join(", ".join(cards) or "none" for cards in asked),
            all(cards == [ASKED_CARD] for cards in asked),
        ),
        Condition(
            "2", "The other 26 cards are the saved sample's", f"{others} rows that are not", others == 0
        ),
        Condition(
            "3",
            "Whole paragraphs in one run, no unsupported text, no refusal",
            f"{broken}, {unsupported} and {refused} cards that are not",
            broken + unsupported + refused == 0,
        ),
        Condition(
            "4",
            f"`{ASKED_CARD}`: second answer kept in at least {LEAST_KEPT_SAMPLES} samples",
            str(len(kept)),
            len(kept) >= LEAST_KEPT_SAMPLES,
        ),
        Condition(
            "5",
            f"`{ASKED_CARD}`: mean F1 at least {LEAST_F1_OF_THE_CARD:.2f}, none below its first cut",
            f"{fmean(second):.3f} ({each(second)}); first {each(first)}",
            fmean(second) >= LEAST_F1_OF_THE_CARD
            and all(after >= before for before, after in zip(first, second, strict=True)),
        ),
        Condition(
            "6",
            f"`{ASKED_CARD}`: {LEAST_UNDERLINING_INSIDE:.2f} of the coach's underlining in each second cut",
            each(inside),
            all(share >= LEAST_UNDERLINING_INSIDE for share in inside),
        ),
        Condition("7", f"All 27: mean F1 at least {LEAST_F1}", f"{f1:.4f}", f1 >= LEAST_F1),
        Condition(
            "8",
            f"All 27: mean underline recall at least {LEAST_UNDERLINE_RECALL}",
            f"{recall:.4f}",
            recall >= LEAST_UNDERLINE_RECALL,
        ),
        Condition(
            "9",
            "LD: F1 and underline recall exactly the saved sample's",
            "; ".join(f"{after[0]:.3f} and {after[1]:.3f}" for _, after in ld),
            same_ld,
        ),
    ]


# The coach's real cuts --------------------------------------------------------------------------------------


def read_real_cuts(folder: Path) -> list[RealCut]:
    """What `real_needs ask-again` left in its folder."""
    try:
        document = json.loads((folder / SECOND_CUTS_NAME).read_text(encoding="utf-8"))
        if document["format"] != SECOND_CUTS_FORMAT:
            raise ValueError("format")
        return [RealCut(**cut) for cut in document["cuts"]]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SetupError(f"{SECOND_CUTS_NAME} cannot be read ({type(error).__name__})") from None


def read_answers(path: Path, cuts: Sequence[RealCut]) -> dict[str, tuple[bool, bool]]:
    """The coach's two answers for each kept card: whether it is usable, and whether it overclaims."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = [row for row in csv.reader(file) if any(cell.strip() for cell in row)]
    except (OSError, ValueError, csv.Error) as error:
        raise SetupError(f"the coach's answers cannot be read ({type(error).__name__})") from None
    words = {"yes": True, "y": True, "no": False, "n": False}
    answers: dict[str, tuple[bool, bool]] = {}
    for card, *given in rows[1:]:
        marks = [words.get(cell.strip().lower()) for cell in given[:2]]
        if len(marks) != 2 or None in marks:
            raise SetupError(f"{card.strip()} is not answered yes or no twice yet")
        if card.strip() in answers:
            raise SetupError(f"{card.strip()} is answered twice")
        answers[card.strip()] = (bool(marks[0]), bool(marks[1]))
    if answers.keys() != {cut.card for cut in cuts if cut.card is not None}:
        raise SetupError("the coach's answers are not for the cards that were written")
    return answers


def judge_real(cuts: Sequence[RealCut], answers: Mapping[str, tuple[bool, bool]]) -> list[Condition]:
    """Conditions 10 to 14."""
    kept = [cut.card for cut in cuts if cut.card is not None]
    usable = [card for card in kept if answers[card][0]]
    overclaim = sum(answers[card][1] for card in kept)
    needed = math.ceil(LEAST_REAL_USABLE * len(kept))
    long = [cut for cut in cuts if cut.known_long]
    return [
        Condition(
            "10",
            f"Real cuts asked about: at least {LEAST_REAL_ASKED}",
            str(len(cuts)),
            len(cuts) >= LEAST_REAL_ASKED,
        ),
        Condition(
            "11",
            f"Second answer kept on at least {LEAST_REAL_KEPT}",
            str(len(kept)),
            len(kept) >= LEAST_REAL_KEPT,
        ),
        Condition(
            "12",
            f"Usable to the coach: at least {needed} of the {len(kept)} kept",
            str(len(usable)),
            len(usable) >= needed,
        ),
        Condition("13", "None claims what the author does not", str(overclaim), overclaim == 0),
        Condition(
            "14",
            "The dev site's long card has a usable second card",
            "not asked about" if not long else "yes" if long[0].card in usable else "no",
            all(cut.card in usable for cut in long),
        ),
    ]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Judge the trial of asking once more for one passage.")
    parser.add_argument("--reports", type=Path, default=BASELINES, help="the folder of the three replays")
    parser.add_argument("--real-cuts", type=Path, help="the folder real_needs ask-again worked in")
    parser.add_argument("--answers", type=Path, help="the coach's answers.csv")
    arguments = parser.parse_args(argv)
    try:
        if (arguments.real_cuts is None) != (arguments.answers is None):
            raise SetupError("--real-cuts and --answers are given together")
        conditions = judge_dev(read_trial(arguments.reports.expanduser()))
        if arguments.real_cuts is not None:
            cuts = read_real_cuts(arguments.real_cuts.expanduser())
            conditions += judge_real(cuts, read_answers(arguments.answers.expanduser(), cuts))
    except (OSError, ValueError, KeyError, SetupError) as problem:
        print(f"far_passages_rule: {problem}", file=sys.stderr)
        return 2
    print(condition_table(conditions))
    holds = all(one.holds for one in conditions)
    if not holds:
        print("\nMISSED: nothing is turned on")
    elif arguments.real_cuts is None:
        print("\nDEV HOLDS: the coach's real cuts are still to be read")
    else:
        print("\nPASSED: the PM rules on stage 3")
    return 0 if holds else 1


if __name__ == "__main__":
    raise SystemExit(main())
