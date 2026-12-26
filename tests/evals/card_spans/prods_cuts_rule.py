"""Whether card.markup 2.0.0 may be pinned for prod's own cuts (v1-e09-t55).

The rule, committed before the first recording. card.markup 2.0.0 marks up the cuts prod makes today
(card.select 1.1.0, Sonnet 4.6 on Bedrock), on all 30 cards of golden set version 2, one sample. A pin needs
these three, in this order:

1. **The gate.** The promotion gate's own comparison (`scripts/compare_evals.py`) with the report `main`
   promotes, `v1-e09-t48`'s, under `main`'s thresholds, passes on all 30 cards. When it fails, nothing moves
   and the coach is not asked.
2. **The coach's reading.** No gate rule checks how much is underlined, so the coach reads a page of dev
   cards made from the saved answers, kept outside the repository. :func:`page_cards` chooses them: every dev
   card with every word underlined, the :data:`LONGEST` longest dev cuts, and in each event the most
   underlined card and the one nearest the event's median. The coach is asked, of the page, "Is this
   underlining acceptable for the cuts prod makes today, yes or no?", and of each card, "Would you read this
   underlining in a round as it is, after light trimming, or not at all?". A no to the first means nothing
   moves.
3. **The PM's ruling,** after both.

**The model must never underline every word of a card** (the coach, 2026-12-25). Each card where it does is
named to the coach and the PM before the coach answers, a held-out one by its id alone. It does not fail the
gate, and no card is refused or shortened for it: the coach and the PM weigh it.

Nothing is recorded a second time, whatever the result. The cuts are the baseline's, so a report whose cuts
or selection scores differ from it is not this measurement and is refused. A refused card scores 0 on its cut
too, so it is left to the gate, which allows none.

This asks no model, and prints counts, scores and case ids only:

    .venv/bin/python -m tests.evals.card_spans.prods_cuts_rule <report.json>
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import Any, Final

from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import golden_set_of
from tests.evals.card_spans.metrics import REPO_ROOT
from tests.evals.card_spans.one_passage_rule import BASELINE, Figures, figures_of

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_evals  # noqa: E402

__all__ = ["LONGEST", "check_on_prods_cuts", "every_word_underlined", "main", "page_cards"]

VERSIONS: Final = {"card.select": "1.1.0", "card.markup": "2.0.0"}
LONGEST: Final = 3
"""How many of the longest dev cuts the coach reads: the three over 8,000 scored characters."""
CUT_COUNTS: Final = ("selection_both", "selection_model", "selection_coach")
CUT_SCORES: Final = ("selection_precision", "selection_recall", "selection_f1")

type Report = Mapping[str, Any]


def _name(row: Report) -> str:
    return "/".join(row["case_ids"])


def _share(row: Report) -> float:
    """The share of the card's cut underlined, in scored characters: 1 when every word is."""
    counts = row["counts"]
    return counts["underline_model"] / counts["selection_model"] if counts["selection_model"] else 0.0


def every_word_underlined(report: Report) -> tuple[str, ...]:
    """The cards with every word of the cut underlined, dev or held-out, by id."""
    return tuple(_name(row) for row in report["cards"] if _share(row) == 1)


def page_cards(report: Report) -> dict[str, list[str]]:
    """The dev cards the coach reads, each with why it is on the page; never a held-out card."""
    dev = [row for row in report["cards"] if row["split"] == "dev" and not row["refused"]]
    chosen: dict[str, list[str]] = {}

    def add(row: Report, why: str) -> None:
        chosen.setdefault(_name(row), []).append(why)

    for row in dev:
        if _share(row) == 1:
            add(row, "every word underlined")
    for row in sorted(dev, key=lambda row: (-row["counts"]["selection_model"], _name(row)))[:LONGEST]:
        add(row, "one of the longest dev cuts")
    for event in dict.fromkeys(row["event"] for row in dev):
        most_first = sorted((r for r in dev if r["event"] == event), key=lambda r: (-_share(r), _name(r)))
        middle = median(map(_share, most_first))
        add(most_first[0], f"{event}'s highest share")
        add(min(most_first, key=lambda r: abs(_share(r) - middle)), f"nearest {event}'s median")
    return chosen


def check_on_prods_cuts(baseline: Report, candidate: Report) -> None:
    """Refuse a report that is not card.markup 2.0.0 on the baseline's own 30 cuts."""
    versions = {one["prompt_id"]: one["version"] for one in candidate["prompts"]}
    for prompt_id, version in VERSIONS.items():
        if versions.get(prompt_id) != version:
            raise SetupError(
                f"the rule is for {prompt_id} {version}, not {prompt_id} {versions.get(prompt_id)}"
            )
    if candidate["route"] != baseline["route"] or candidate.get("prompt_routes"):
        raise SetupError("the candidate was not recorded on the baseline's route")
    if golden_set_of(candidate) != golden_set_of(baseline):
        raise SetupError("the candidate was scored on another golden set than the baseline")
    ours, theirs = ({_name(row): row for row in one["cards"]} for one in (baseline, candidate))
    if ours.keys() != theirs.keys():
        raise SetupError(f"the candidate does not hold the baseline's {len(ours)} cards")
    moved = [
        name
        for name, row in theirs.items()
        if not row["refused"]
        and (
            any(row["counts"][key] != ours[name]["counts"][key] for key in CUT_COUNTS)
            or any(row["scores"][key] != ours[name]["scores"][key] for key in CUT_SCORES)
        )
    ]
    if moved:
        raise SetupError(f"these cuts are not the baseline's: {', '.join(moved)}")


def _figures(baseline: Report, candidate: Report) -> list[str]:
    """What the gate does not show, by split: how much is underlined, beside the coach, and the cost."""
    lines = ["| | Split | Baseline | Candidate |", "|---|---|---|---|"]
    fields = {
        "Underline recall": "underline_recall",
        "Underline precision": "underline_precision",
        "Share of a cut underlined": "share_underlined",
        "The coach's share of those same cuts": "coach_share_of_these_cuts",
        "Average cost of a card, USD": "cost_per_card",
        "Dearest card, USD": "dearest_card",
    }
    for split in ("dev", "held-out", "all"):
        pair: tuple[Figures, Figures] = (figures_of(baseline, split), figures_of(candidate, split))
        for name, field in fields.items():
            before, now = (getattr(one, field) for one in pair)
            lines.append(f"| {name} | {split} | {before:.3f} | {now:.3f} |")
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    """The gate's exit status: 0 passed, 1 failed, 2 for a report this rule was not made for."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("report", type=Path, help="the candidate's replay report, all 30 cards")
    path = parser.parse_args(argv).report.expanduser()
    try:
        baseline, candidate = (json.loads(one.read_text(encoding="utf-8")) for one in (BASELINE, path))
        check_on_prods_cuts(baseline, candidate)
    except (OSError, ValueError, SetupError) as problem:
        print(f"prods_cuts_rule: {problem}", file=sys.stderr)
        return 2
    status = compare_evals.main(
        [
            "compare",
            *("--baseline", str(BASELINE), "--candidate", str(path)),
            *("--thresholds", str(REPO_ROOT / compare_evals.THRESHOLDS_FILE)),
            *("--golden-sets", str(REPO_ROOT / compare_evals.GOLDEN_SETS_FILE)),
        ]
    )
    if status == 2:
        return 2
    print("\n" + "\n".join(_figures(baseline, candidate)))
    print(f"\nEvery word underlined: {', '.join(every_word_underlined(candidate)) or 'no card'}")
    if status != 0:
        print("\nNOT PASSED: nothing moves, and nothing more is recorded")
        return status
    print(
        "\nPASSED the gate. Nothing is pinned until the coach has read these dev cards and the PM has ruled:"
    )
    for name, why in page_cards(candidate).items():
        print(f"* {name}: {'; '.join(why)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
