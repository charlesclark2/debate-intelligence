"""Two `card.markup` formats compared over the same cuts: the section `--markup-formats` adds (v1-e09-t18).

Beside the paired scores `scripts/compare_card_span_reports.py` gives every comparison, a change of format
has questions of its own, and the PM's rulings of 2026-12-22 name them:

* Do both arms mark up exactly the same passages (Q5)? Compared sample by sample, card by card.
* How often does a stretch end mid-sentence, and how much of each card is underlined, for each arm and for
  the coach (Q4)?
* What does the baseline score with each stretch run on to its sentence's end in code? It is a reference arm
  of its own, against which the candidate is paired (Q6).
* Do the six conditions hold (:mod:`~tests.evals.card_spans.markup_format_rule`)? They are judged only over
  the whole corpus with three samples of every card in both arms.

It reads the local detail (the model's offsets) and the local snapshots, and gives counts, scores and case
IDs, never text.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.card_diagnostics import underline_f1
from tests.evals.card_spans.corpus import GoldenCase, SetupError, load_text
from tests.evals.card_spans.markup_format_rule import SAMPLES_PER_CARD, FormatFigures, judge, verdict
from tests.evals.card_spans.metrics import ModelMarks, count_case
from tests.evals.card_spans.paired_comparison import PairedResult, compare, pair_reports
from tests.evals.card_spans.sentence_ends import StretchEnds, finished, sentences_of, stretch_ends

__all__ = ["compare_markup_formats", "render_markup_formats"]

type Reports = Mapping[str, Mapping[str, Any]]
type Details = Mapping[str, Mapping[tuple[str, ...], Any]]
"""Each report's local detail, by report name and card."""
type Key = tuple[str, ...]

ARMS: Final = ("baseline", "candidate")
FINISHED: Final = "finished"


def _score(name: str) -> Any:
    return lambda row: row["decision"]["scores"].get(name)


def _ranges(values: Sequence[Sequence[int]]) -> tuple[tuple[int, int], ...]:
    return tuple((start, end) for start, end in values)


def _paired(
    baseline: Reports, candidate: Reports, metric: str, articles: Mapping[str, str], split: str | None = None
) -> PairedResult:
    pairing = pair_reports(baseline, candidate, _score(metric), articles=articles, split=split)
    return compare(pairing.cards)


def _ends(counted: StretchEnds) -> dict[str, Any]:
    return {**asdict(counted), "rate": counted.rate, "long_rate": counted.long_rate}


def _by_sample(arm: str, reports: Reports) -> dict[Any, str]:
    """Each report's name by its sample number, which must tell the arm's reports apart."""
    names: dict[Any, str] = {}
    for name, report in reports.items():
        sample = report["run"].get("sample")
        if sample in names:
            raise SetupError(
                f"the {arm} arm's reports {names[sample]} and {name} are both sample {sample}, so their "
                f"passages cannot be matched to the other arm's"
            )
        names[sample] = name
    return names


def _passage_check(
    reports: Mapping[str, Reports], details: Mapping[str, Details], split: str | None
) -> dict[str, Any]:
    """The two arms' passages, card by card in the samples of one number, and where they differ."""
    held: dict[str, dict[tuple[Any, Key], Any]] = {
        arm: {
            (sample, tuple(row["case_ids"])): details[arm][name][tuple(row["case_ids"])]["model"]["passages"]
            for sample, name in _by_sample(arm, reports[arm]).items()
            for row in reports[arm][name]["cards"]
            if split is None or row["split"] == split
        }
        for arm in ARMS
    }
    ours, theirs = held["baseline"], held["candidate"]
    both = [cut for cut in ours if cut in theirs]
    alone = [cut for one, other in ((ours, theirs), (theirs, ours)) for cut in one if cut not in other]

    def listed(cuts: Sequence[tuple[Any, Key]]) -> list[dict[str, Any]]:
        return [{"sample": sample, "case_ids": list(key)} for sample, key in cuts]

    return {
        "same": sum(1 for cut in both if ours[cut] == theirs[cut]),
        "differ": listed([cut for cut in both if ours[cut] != theirs[cut]]),
        "in_one_arm_only": listed(alone),
    }


def compare_markup_formats(
    reports: Mapping[str, Reports],
    details: Mapping[str, Details],
    cases: Mapping[str, GoldenCase],
    articles: Mapping[str, str],
    snapshots: Path,
    split: str | None,
) -> dict[str, Any]:
    """The section's figures. `reports` are the two arms' as `compare_reports` scored them."""

    def rows(arm: str) -> list[tuple[str, Mapping[str, Any]]]:
        return [
            (name, row)
            for name, report in reports[arm].items()
            for row in report["cards"]
            if split is None or row["split"] == split
        ]

    keys: list[Key] = sorted({tuple(row["case_ids"]) for arm in ARMS for _, row in rows(arm)})
    texts = {key: load_text(cases[key[0]], snapshots.expanduser()) for key in keys}
    sentences = {key: sentences_of(text) for key, text in texts.items()}

    ends = dict.fromkeys((*ARMS, FINISHED), StretchEnds())
    shares: dict[Key, dict[str, list[float]]] = {key: {arm: [] for arm in ARMS} for key in keys}
    finished_f1: dict[tuple[str, Key], float] = {}
    for arm in ARMS:
        for name, row in rows(arm):
            key = tuple(row["case_ids"])
            if row["refused"]:
                finished_f1[(name, key)] = 0.0
                continue
            text, model = texts[key].text, details[arm][name][key]["model"]
            underline, passages = _ranges(model["underline"]), _ranges(model["passages"])
            ends[arm] += stretch_ends(text, sentences[key], underline)
            share = row["decision"]["underline_ratio"]["model_share"]
            if share is not None:
                shares[key][arm].append(share)
            if arm == "baseline":
                run_on = finished(text, sentences[key], underline, passages)
                ends[FINISHED] += stretch_ends(text, sentences[key], run_on)
                marks = ModelMarks(passages, run_on, (), "")
                finished_f1[(name, key)] = underline_f1(count_case(text, cases[key[0]].coach, marks))
    coach_ends = StretchEnds()
    for key in keys:
        coach_ends += stretch_ends(texts[key].text, sentences[key], cases[key[0]].coach.underline)

    finished_arm = {
        name: {
            **report,
            "cards": [
                {
                    **row,
                    "decision": {"scores": {"underline_f1": finished_f1.get((name, tuple(row["case_ids"])))}},
                }
                for row in report["cards"]
            ],
        }
        for name, report in reports["baseline"].items()
    }
    against_finished = _paired(finished_arm, reports["candidate"], "underline_f1", articles, split)
    coach_share = {
        tuple(row["case_ids"]): row["decision"]["underline_ratio"]["coach_share"]
        for arm in ARMS
        for _, row in rows(arm)
    }

    result: dict[str, Any] = {
        "passages": _passage_check(reports, details, split),
        "ends": {"coach": _ends(coach_ends), **{name: _ends(counted) for name, counted in ends.items()}},
        "shares": [
            {
                "case_ids": list(key),
                "coach": coach_share[key],
                **{arm: statistics.fmean(shares[key][arm]) if shares[key][arm] else None for arm in ARMS},
            }
            for key in keys
        ],
        "against_finished": asdict(against_finished),
        "finished_against_baseline": asdict(
            _paired(reports["baseline"], finished_arm, "underline_f1", articles, split)
        ),
    }
    unjudged = _not_judged(reports, cases, split)
    if unjudged is not None:
        return {**result, "not_judged": unjudged, "clauses": None, "verdict": None}
    figures = FormatFigures(
        underline_f1=_paired(reports["baseline"], reports["candidate"], "underline_f1", articles),
        against_finished=against_finished,
        underline_recall=_paired(reports["baseline"], reports["candidate"], "underline_recall", articles),
        held_out_underline_f1=_paired(
            reports["baseline"], reports["candidate"], "underline_f1", articles, "held-out"
        ),
        long_mid_sentence=ends["candidate"].long_rate,
        refused_cuts=sum(1 for _, row in rows("candidate") if row["refused"]),
        cards_with_unsupported_text=sum(1 for _, row in rows("candidate") if row["unsupported"]),
    )
    return {
        **result,
        "not_judged": None,
        "clauses": [asdict(clause) for clause in judge(figures)],
        "verdict": verdict(figures),
    }


def _not_judged(
    reports: Mapping[str, Reports], cases: Mapping[str, GoldenCase], split: str | None
) -> str | None:
    """Why the six conditions cannot be judged on these reports, or None when they can."""
    if split is not None:
        return f"they are judged on the whole golden set, not on the {split} split"
    for arm in ARMS:
        samples = dict.fromkeys(cases, 0)
        for report in reports[arm].values():
            for row in report["cards"]:
                for case_id in row["case_ids"]:
                    samples[case_id] = samples.get(case_id, 0) + 1
        short = sorted(case_id for case_id, count in samples.items() if count != SAMPLES_PER_CARD)
        if short:
            return (
                f"they need {SAMPLES_PER_CARD} samples of every card in each arm, and the {arm} arm has "
                f"another number of {', '.join(short)}"
            )
    return None


def _number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def _interval(result: Mapping[str, Any]) -> str:
    return f"{result['difference']:+.3f} ({result['low']:+.3f} to {result['high']:+.3f})"


def _where(cuts: Sequence[Mapping[str, Any]]) -> str:
    named = "; ".join(f"sample {cut['sample']}, {', '.join(cut['case_ids'])}" for cut in cuts)
    return f" ({named})" if named else ""


def render_markup_formats(result: Mapping[str, Any]) -> list[str]:
    """The section as Markdown lines."""
    passages = result["passages"]
    lines = [
        "",
        "#### The markup format",
        "",
        f"The passages the two arms marked up: the same on {passages['same']} cuts, different on "
        f"{len(passages['differ'])}{_where(passages['differ'])}. Cuts only one arm holds: "
        f"{len(passages['in_one_arm_only'])}{_where(passages['in_one_arm_only'])}.",
    ]
    lines += [
        "",
        "| Underlining | Stretches | End mid-sentence | Of 15 words or more | End mid-sentence |",
        "|---|---|---|---|---|",
    ]
    names = {
        "coach": "Coach",
        "baseline": "Baseline",
        FINISHED: "Baseline, sentences finished in code",
        "candidate": "Candidate",
    }
    for name, title in names.items():
        cell = result["ends"][name]
        lines.append(
            f"| {title} | {cell['stretches']} | {_number(cell['rate'])} | {cell['long']} | "
            f"{_number(cell['long_rate'])} |"
        )
    fix, against = result["finished_against_baseline"], result["against_finished"]
    lines += [
        "",
        "| Underline F1 | Mean | Against | Difference (95% interval) |",
        "|---|---|---|---|",
        f"| Baseline, sentences finished in code | {_number(fix['candidate_mean'])} | the baseline, "
        f"{_number(fix['baseline_mean'])} | {_interval(fix)} |",
        f"| Candidate | {_number(against['candidate_mean'])} | the baseline finished in code, "
        f"{_number(against['baseline_mean'])} | {_interval(against)} |",
        "",
        "The share of each card's selection underlined, the mean over its samples:",
        "",
        "| Cases | Coach | Baseline | Candidate |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {', '.join(row['case_ids'])} | {_number(row['coach'])} | {_number(row['baseline'])} | "
        f"{_number(row['candidate'])} |"
        for row in result["shares"]
    ]
    if result["not_judged"] is not None:
        return [*lines, "", f"The six conditions are not judged: {result['not_judged']}."]
    lines += ["", "| Clause | Asks | Figure | Holds |", "|---|---|---|---|"]
    lines += [
        f"| {clause['number']} | {clause['asks']} | {clause['figure']} | "
        f"{'yes' if clause['holds'] else 'no'} |"
        for clause in result["clauses"]
    ]
    return [*lines, "", result["verdict"]]
