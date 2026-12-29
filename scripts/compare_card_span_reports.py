#!/usr/bin/env python3
"""Two recorded card span reports compared card by card, decision-grade (v1-e09-t15).

    uv run scripts/compare_card_span_reports.py --baseline <report.json> --candidate <report.json>
    uv run scripts/compare_card_span_reports.py --baseline <a.json> --candidate <b.json> --split held-out \
        --detail ~/.debate-intelligence/golden-eval --snapshots ~/.debate-intelligence/golden-snapshots

No model is called: everything is read from recorded reports (`tests/evals/baselines/card_spans/`),
and, when given, the local detail each replay wrote and the local snapshot copies, digests checked.
It prints Markdown holding counts, scores, card types and case IDs only, never a tag or a word of text.

* **The paired comparison** (`tests/evals/card_spans/paired_comparison.py`): selection F1, underline
  precision, recall and F1, each the candidate's mean less the baseline's over the cards both arms
  hold, with a 95% bootstrap interval clustered by article and drawn from a fixed seed. An arm is one
  or more reports of one configuration (`--baseline` and `--candidate` may each be given again): a
  card an arm holds more than once is scored as the mean of its samples. With `--detail` and
  `--snapshots`, token-level selection and underline F1 are compared too.
* **The underline ratio**, from the report counts: the median share of its selection each arm
  underlines, against the coach's.
* **A breakdown by card type** (`tests/evals/card_spans/card_types.json`), each arm's macro scores
  per type, and with `--detail` the model's own `argument_role` guess against the type.
* **Extraction miss**, with `--snapshots`: how much of each paired card's coach text (its
  `team-card.docx`) the snapshot does not hold at all, per card and pooled.
* **Two `card.markup` formats**, with `--markup-formats`, `--detail` and `--snapshots`
  (`tests/evals/card_spans/markup_formats.py`): whether both arms marked up the same passages, how often
  a stretch ends mid-sentence, each card's underlined share, the baseline with its sentences finished in
  code, and v1-e09-t18's six conditions for a dev move.

Reports scored on different golden sets are refused (`tests/evals/card_spans/golden_set.py`): the labels
moved, so the scores do not compare. Reports of different dev and held-out splits (`run.split_digest`) are
refused too. Two reports of one listed version are compared on that version's cards and types (v1-e09-t37):
this checkout's for the current one, the frozen files for an earlier one, which keep no coach's text, so
extraction miss is not counted there. Given `--fixtures` or `--card-types`, those are read instead, and a
detail read against another set than its report's is refused.

* **Selection F1 before markup** (v1-e09-t38), one more row of the same table when every report of both arms
  has it: selection F1 with a card whose markup was refused scored on its selection. Otherwise one line names
  the reports made before it was scored. No rule reads it.
* **For information**, when a held-out card's selection is a tool's own cut (`selection_origin`):
  held-out selection F1 without it. No rule reads it.

Exit status: 0 compared; 2 a report, a detail file, a fixture or a snapshot could not be read, or the
arms share no card or were scored on different golden sets or splits.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.card_spans.card_diagnostics import (  # noqa: E402
    breakdown_by_type,
    extraction_miss,
    role_agreement,
    token_counts,
    token_scores,
    underline_f1,
    underline_ratio,
)
from tests.evals.card_spans.card_types import (  # noqa: E402
    CARD_TYPES,
    CARD_TYPES_FILE,
    ROLE_OF_TYPE,
    CardTypeError,
    check_covers,
    read_card_types,
    type_of_card,
)
from tests.evals.card_spans.corpus import (  # noqa: E402
    DEFAULT_SNAPSHOTS,
    FIXTURES_DIR,
    TOOL_CUT,
    GoldenCase,
    SetupError,
    load_text,
    read_corpus,
)
from tests.evals.card_spans.golden_set import (  # noqa: E402
    GoldenSetError,
    GoldenSetFiles,
    golden_set_digest,
    golden_set_files_of,
    golden_set_name,
    golden_set_of,
)
from tests.evals.card_spans.markup_formats import (  # noqa: E402
    compare_markup_formats,
    render_markup_formats,
)
from tests.evals.card_spans.metrics import (  # noqa: E402
    CaseCounts,
    ModelMarks,
    case_scores,
)
from tests.evals.card_spans.metrics import snapshots as golden_snapshots  # noqa: E402
from tests.evals.card_spans.paired_comparison import (  # noqa: E402
    BOOTSTRAP_RESAMPLES,
    BOOTSTRAP_SEED,
    CONFIDENCE,
    ComparisonError,
    Pairing,
    compare,
    pair_reports,
)
from tests.evals.card_spans.report import (  # noqa: E402
    BEFORE_MARKUP_TITLE,
    SELECTION_BEFORE_MARKUP,
    scores_selection_before_markup,
)
from tests.evals.card_spans.split import HELD_OUT  # noqa: E402

from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize  # noqa: E402

__all__ = ["PAIRED_METRICS", "TOKEN_PAIRED_METRICS", "coach_stretches", "compare_reports", "main", "render"]

PAIRED_METRICS: Final = ("selection_f1", "underline_precision", "underline_recall", "underline_f1")
"""The metrics every comparison pairs, from the report counts alone."""
TOKEN_PAIRED_METRICS: Final = ("token_selection_f1", "token_underline_f1")
"""The metrics it pairs as well when the local detail and snapshots are given."""
DETAIL_NAME: Final = "detail.json"
TITLES: Final = {
    "selection_precision": "Selection P",
    "selection_recall": "Selection R",
    "selection_f1": "Selection F1",
    "underline_precision": "Underline P",
    "underline_recall": "Underline R",
    "underline_f1": "Underline F1",
    "token_selection_f1": "Token selection F1",
    "token_underline_f1": "Token underline F1",
}
ARMS: Final = ("baseline", "candidate")


# --------------------------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------------------------


def _read_json(path: Path, what: str) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SetupError(f"{what} {path} cannot be read: {error!r}") from error


def _refuse_one_name_twice(arm: str, paths: Sequence[Path]) -> None:
    """Refuse an arm holding two reports of one file name (v1-e09-t17, the PM's ruling Q4 A).

    An arm is read by report name, and a report's local detail is found by it, so two samples under
    one name would silently be read as one. A sample's report is named `<name>__sample-<N>`.
    """
    seen: dict[str, Path] = {}
    for path in paths:
        if path.name in seen:
            raise SetupError(
                f"the {arm} arm holds two reports named {path.name} ({seen[path.name]} and {path}): an arm "
                "is read by report name, so they would count as one sample; record each sample with "
                "--sample N, which names it <name>__sample-<N>"
            )
        seen[path.name] = path


def _refuse_mixed_golden_sets(
    reports: Mapping[str, Mapping[str, Mapping[str, Any]]], checkout: str | None
) -> None:
    """Refuse reports scored on different golden sets or splits, and, when the checkout's own marks are
    read, reports scored on another set than `checkout`, its digest (v1-e09-t18, the PM's rulings of
    2026-12-22). A report that names no set is version 1's.
    """
    named: dict[str, str] = {}
    for arm in reports.values():
        for name, report in arm.items():
            named.setdefault(golden_set_of(report), name)
    if len(named) > 1:
        each = "; ".join(f"{name} on {golden_set_name(digest)}" for digest, name in named.items())
        raise SetupError(f"the reports were scored on different golden sets, so they do not compare: {each}")
    split_of: dict[str | None, str] = {}
    for arm in reports.values():
        for name, report in arm.items():
            split_of.setdefault((report.get("run") or {}).get("split_digest"), name)
    if len(split_of) > 1:
        each = "; ".join(f"{name} on {(digest or 'none named')[:12]}" for digest, name in split_of.items())
        raise SetupError(
            f"the reports were scored on different dev and held-out splits, so they do not compare: {each}"
        )
    if checkout is not None and named:
        ((digest, name),) = named.items()
        if digest != checkout:
            raise SetupError(
                f"{name} was scored on {golden_set_name(digest)} of the golden set, and this checkout holds "
                f"{golden_set_name(checkout)}: compare it from a checkout of its own set"
            )


def _files_of(reports: Mapping[str, Mapping[str, Mapping[str, Any]]]) -> GoldenSetFiles:
    """The files of the one version every report was scored on (v1-e09-t37)."""
    name, report = next((name, report) for arm in reports.values() for name, report in arm.items())
    try:
        return golden_set_files_of(report)
    except GoldenSetError as error:
        raise SetupError(f"{name} does not compare from this checkout: {error}") from error


def _detail(
    folders: Sequence[Path], report: Path, rows: Sequence[Mapping[str, Any]]
) -> dict[tuple[str, ...], Any]:
    """The model's answers the replay of `report` wrote, by card, checked against the report's scores."""
    for folder in folders:
        path = folder.expanduser() / report.stem / DETAIL_NAME
        if path.is_file():
            break
    else:
        raise SetupError(f"no local detail for {report.stem} in {', '.join(str(f) for f in folders)}")
    detail = {tuple(row["case_ids"]): row for row in _read_json(path, "the detail")["cards"]}
    for row in rows:
        key = tuple(row["case_ids"])
        if key not in detail or detail[key]["scores"] != row["scores"]:
            raise SetupError(f"the detail {path} is not of the run {report.name} records ({', '.join(key)})")
    return detail


def coach_stretches(evidence_text: str, markers: Sequence[str]) -> list[golden_snapshots.ComparisonView]:
    """The coach's card body, normalized, split at its omission markers, each stretch in comparison form:
    as the labeller reads it (`label_golden_card._team_stretches`)."""
    normalized = normalize(evidence_text, NORMALIZER_VERSION).text
    ordered = sorted({marker for marker in markers if marker}, key=len, reverse=True)
    parts = (
        re.split("|".join(re.escape(marker) for marker in ordered), normalized) if ordered else [normalized]
    )
    views = [golden_snapshots.comparison_view(part) for part in parts]
    return [view for view in views if view.text]


def _coach_text(case: GoldenCase) -> list[golden_snapshots.ComparisonView]:
    import import_golden_card as golden

    from debate_core.integrations.docx_parser import DebateDocxParser

    parser = DebateDocxParser()
    card = golden.team_card(case.folder, parser)
    if card is None:
        raise SetupError(f"{case.case_id}: its team-card.docx does not read as one card")
    return coach_stretches(card.evidence_text, parser.profile.cite.wiki_ellipsis_markers)


# --------------------------------------------------------------------------------------------
# Scoring each row
# --------------------------------------------------------------------------------------------


def _scored_row(
    row: Mapping[str, Any],
    cases: Mapping[str, GoldenCase],
    detail: Mapping[tuple[str, ...], Any] | None,
    texts: Mapping[str, str] | None,
) -> dict[str, Any]:
    """`row` with what this comparison reads of it: every score, the ratio, the model's role guess."""
    counts = CaseCounts(**row["counts"])
    scores: dict[str, float | None] = {**case_scores(counts), "underline_f1": underline_f1(counts)}
    model = None if detail is None else detail[tuple(row["case_ids"])]["model"]
    if model is not None and texts is not None:
        case = cases[row["case_ids"][0]]
        marks = (
            None
            if row["refused"]
            else ModelMarks(
                passages=tuple((start, end) for start, end in model["passages"]),
                underline=tuple((start, end) for start, end in model["underline"]),
                highlight=tuple((start, end) for start, end in model["highlight"]),
                need_alignment=model.get("need_alignment") or "",
            )
        )
        scores.update(token_scores(token_counts(texts[case.case_id], case.coach, marks)))
    return {
        **row,
        "decision": {
            "scores": scores,
            "underline_ratio": underline_ratio(counts),
            "argument_role": None if model is None else model.get("argument_role"),
        },
    }


def _metric(name: str) -> Any:
    def value(row: Mapping[str, Any]) -> float | None:
        return row["decision"]["scores"].get(name)

    return value


def _median(values: Sequence[float | None]) -> float | None:
    known = [value for value in values if value is not None]
    return statistics.median(known) if known else None


def _mean(values: Sequence[float | None]) -> float | None:
    known = [value for value in values if value is not None]
    return statistics.fmean(known) if known else None


def _samples(
    arm: Mapping[str, Mapping[str, Any]], keys: Sequence[tuple[str, ...]], split: str | None
) -> dict[tuple[str, ...], list[Mapping[str, Any]]]:
    chosen: dict[tuple[str, ...], list[Mapping[str, Any]]] = defaultdict(list)
    for report in arm.values():
        for row in report["cards"]:
            key = tuple(row["case_ids"])
            if key in keys and (split is None or row["split"] == split):
                chosen[key].append(row["decision"])
    return chosen


def _without_tool_cuts(
    reports: Mapping[str, Mapping[str, Mapping[str, Any]]],
    pairing: Pairing,
    cases: Mapping[str, GoldenCase],
) -> dict[str, Any] | None:
    """Selection F1 on the paired held-out cards without those a tool cut, or None when none is one."""
    held_out = {
        tuple(row["case_ids"])
        for arm in reports.values()
        for report in arm.values()
        for row in report["cards"]
        if row["split"] == HELD_OUT
    }
    cards = [card for card in pairing.cards if card.key in held_out]
    left_out = [card.key for card in cards if cases[card.key[0]].selection_origin == TOOL_CUT]
    if not left_out:
        return None
    kept = [card for card in cards if card.key not in left_out]
    means = {arm: _mean([statistics.fmean(getattr(card, arm)) for card in kept]) for arm in ARMS}
    return {
        "left_out": [list(key) for key in left_out],
        "cards": len(kept),
        **{f"{arm}_mean": means[arm] for arm in ARMS},
    }


# --------------------------------------------------------------------------------------------
# The comparison
# --------------------------------------------------------------------------------------------


def compare_reports(
    baseline: Sequence[Path],
    candidate: Sequence[Path],
    *,
    split: str | None = None,
    detail: Sequence[Path] = (),
    snapshots: Path | None = None,
    fixtures: Path = FIXTURES_DIR,
    card_types: Path = CARD_TYPES_FILE,
    markup_formats: bool = False,
) -> dict[str, Any]:
    """The comparison of the two arms, as data: see the module docstring for what it holds."""
    for arm, paths_of_arm in (("baseline", baseline), ("candidate", candidate)):
        _refuse_one_name_twice(arm, paths_of_arm)
    reports = {
        arm: {path.name: _read_json(path, "the report") for path in paths}
        for arm, paths in (("baseline", baseline), ("candidate", candidate))
    }
    paths = {"baseline": baseline, "candidate": candidate}
    local = bool(detail)
    _refuse_mixed_golden_sets(reports, None)
    files = _files_of(reports) if (fixtures, card_types) == (FIXTURES_DIR, CARD_TYPES_FILE) else None
    corpus = read_corpus(fixtures) if files is None else files.cases()
    types = read_card_types(card_types if files is None else files.card_types)
    if files is None:
        _refuse_mixed_golden_sets(reports, golden_set_digest(corpus, types) if local else None)
    frozen = files is not None and files.fixtures is None
    cases = {case.case_id: case for case in corpus}
    check_covers(types, list(cases))
    articles = {case.case_id: case.record.normalized_text_sha256 for case in corpus}
    if markup_formats and (not local or snapshots is None):
        raise SetupError("--markup-formats reads the model's offsets: give it --detail and --snapshots")
    details_of: dict[str, dict[str, Any]] = {arm: {} for arm in ARMS}
    texts: dict[str, str] | None = None
    if local and snapshots is not None:
        wanted = {row["case_ids"][0] for arm in reports.values() for r in arm.values() for row in r["cards"]}
        texts = {
            case_id: load_text(cases[case_id], snapshots.expanduser()).text for case_id in sorted(wanted)
        }
    for arm in ARMS:
        for path in paths[arm]:
            report = reports[arm][path.name]
            rows = report["cards"]
            details = _detail(detail, path, rows) if local else None
            details_of[arm][path.name] = details
            report["cards"] = [_scored_row(row, cases, details, texts) for row in rows]

    names = PAIRED_METRICS + (TOKEN_PAIRED_METRICS if texts is not None else ())
    pairings = {
        name: pair_reports(
            reports["baseline"], reports["candidate"], _metric(name), articles=articles, split=split
        )
        for name in names
    }
    selection = pairings["selection_f1"]
    keys = [card.key for card in selection.cards]
    paired = {}
    for name, pairing in pairings.items():
        result = compare(pairing.cards)
        paired[name] = {
            **asdict(result),
            "resolved": result.resolved,
            "not_applicable": [list(key) for key in pairing.not_applicable],
        }
    made_before = sorted(
        {
            Path(name).stem
            for arm in ARMS
            for name, report in reports[arm].items()
            if not scores_selection_before_markup(report)
        }
    )
    before_markup = None
    if not made_before:
        pairing = pair_reports(
            reports["baseline"],
            reports["candidate"],
            lambda row: row[SELECTION_BEFORE_MARKUP]["f1"],
            articles=articles,
            split=split,
        )
        result = compare(pairing.cards)
        before_markup = {**asdict(result), "resolved": result.resolved}
    samples = {arm: _samples(reports[arm], keys, split) for arm in ARMS}
    card_type = {key: type_of_card(key, types) for key in keys}

    ratio: dict[str, Any] = {
        "coach_share": _median(
            [samples["baseline"][key][0]["underline_ratio"]["coach_share"] for key in keys]
        )
    }
    by_type, roles = {}, {}
    for arm in ARMS:
        ratio[arm] = {
            field: _median([_mean([s["underline_ratio"][field] for s in samples[arm][key]]) for key in keys])
            for field in ("model_share", "ratio")
        }
        cards = [
            {
                "card_type": card_type[key].card_type,
                "confirmed": card_type[key].confirmed,
                "argument_role": None,
                "scores": {
                    metric: _mean([s["scores"].get(metric) for s in samples[arm][key]])
                    for metric in samples[arm][key][0]["scores"]
                },
            }
            for key in keys
        ]
        by_type[arm] = breakdown_by_type(cards)
        guesses = [(card_type[key].card_type, s["argument_role"]) for key in keys for s in samples[arm][key]]
        roles[arm] = role_agreement(guesses) if local else None
        for kind, cell in by_type[arm].items():
            cell["roles"] = role_agreement([pair for pair in guesses if pair[0] == kind]) if local else None

    miss = None
    if snapshots is not None and not frozen:
        rows = []
        for key in keys:
            case = cases[key[0]]
            page = golden_snapshots.comparison_view(load_text(case, snapshots.expanduser()).text)
            counted = extraction_miss(page, _coach_text(case))
            rows.append(
                {
                    "case_ids": list(key),
                    "coach_characters": counted.coach_characters,
                    "missing_characters": counted.missing_characters,
                    "share": counted.share,
                }
            )
        coach = sum(row["coach_characters"] for row in rows)
        missing = sum(row["missing_characters"] for row in rows)
        miss = {
            "cards": rows,
            "coach_characters": coach,
            "missing_characters": missing,
            "share": missing / coach if coach else 0.0,
        }

    formats = (
        compare_markup_formats(reports, details_of, cases, articles, snapshots, split)
        if markup_formats and snapshots is not None
        else None
    )
    return {
        "baseline": [path.stem for path in baseline],
        "candidate": [path.stem for path in candidate],
        "split": split,
        "cards": len(keys),
        "articles": len({articles.get(key[0], "/".join(key)) for key in keys}),
        "baseline_only": [list(key) for key in selection.baseline_only],
        "candidate_only": [list(key) for key in selection.candidate_only],
        "paired": paired,
        SELECTION_BEFORE_MARKUP: before_markup,
        "selection_before_markup_missing_from": made_before,
        "without_tool_cuts": _without_tool_cuts(reports, selection, cases),
        "underline_ratio": ratio,
        "by_type": by_type,
        "roles": roles,
        "card_types": {"cards": len(keys), "confirmed": sum(1 for key in keys if card_type[key].confirmed)},
        "extraction_miss": miss,
        "extraction_miss_not_counted": snapshots is not None and frozen,
        "markup_formats": formats,
    }


# --------------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------------


def _number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def _signed(value: float) -> str:
    return f"{value:+.3f}"


def _ids(keys: Sequence[Sequence[str]]) -> str:
    return "; ".join(", ".join(key) for key in keys) if keys else "none"


def _samples_text(low: int, high: int) -> str:
    return str(low) if low == high else f"{low} to {high}"


def _role_line(arm: str, roles: Mapping[str, Any]) -> str:
    rate = "n/a" if roles["rate"] is None else f"{roles['rate']:.3f}"
    return (
        f"* {arm}: the guess names the card's type on {roles['agreed']} of the {roles['nameable']} cards "
        f"whose type the model has a role for ({rate}); {roles['not_nameable']} answers or kritik cards, "
        f"which no role names; {roles['no_guess']} with no answer to guess from."
    )


def render(result: dict[str, Any]) -> str:
    """The comparison as Markdown: counts, scores, card types and case IDs."""
    split = f", the {result['split']} split" if result["split"] else ""
    selection = result["paired"]["selection_f1"]
    lines = [
        f"### {' + '.join(result['candidate'])} against {' + '.join(result['baseline'])}{split}",
        "",
        f"Baseline: {', '.join(f'`{stem}`' for stem in result['baseline'])}. Candidate: "
        f"{', '.join(f'`{stem}`' for stem in result['candidate'])}.",
        "",
        f"{result['cards']} cards both arms hold, from {result['articles']} articles. Samples per card: "
        f"baseline {_samples_text(*selection['baseline_samples'])}, candidate "
        f"{_samples_text(*selection['candidate_samples'])}. Only the baseline holds: "
        f"{_ids(result['baseline_only'])}; only the candidate: {_ids(result['candidate_only'])}. "
        f"Each interval is the {CONFIDENCE:.0%} percentile interval of {BOOTSTRAP_RESAMPLES} resamples "
        f"of the articles, seed {BOOTSTRAP_SEED}; a difference is resolved when its interval excludes 0.",
        "",
        "| Metric | Cards | Baseline | Candidate | Difference | 95% interval | Resolved |",
        "|---|---|---|---|---|---|---|",
    ]
    rows = [(TITLES[name], cell) for name, cell in result["paired"].items()]
    if result[SELECTION_BEFORE_MARKUP] is not None:
        rows.insert(1, (BEFORE_MARKUP_TITLE, result[SELECTION_BEFORE_MARKUP]))
    for title, cell in rows:
        lines.append(
            f"| {title} | {cell['cards']} | {_number(cell['baseline_mean'])} | "
            f"{_number(cell['candidate_mean'])} | {_signed(cell['difference'])} | {_signed(cell['low'])} to "
            f"{_signed(cell['high'])} | {'yes' if cell['resolved'] else 'no'} |"
        )
    if result["selection_before_markup_missing_from"]:
        older = ", ".join(f"`{stem}`" for stem in result["selection_before_markup_missing_from"])
        lines += ["", f"{BEFORE_MARKUP_TITLE} is not compared: not every report has it. Without it: {older}."]
    figure = result["without_tool_cuts"]
    if figure is not None:
        left_out = _ids(figure["left_out"])
        ours, theirs = figure["baseline_mean"], figure["candidate_mean"]
        change = "n/a" if ours is None else _signed(theirs - ours)
        cards = f"{figure['cards']} card{'' if figure['cards'] == 1 else 's'}"
        lines += [
            "",
            f"For information only, read by no rule: held-out selection F1 without {left_out}, whose "
            f"selection is a tool's own cut, is {_number(ours)} for the baseline and {_number(theirs)} for "
            f"the candidate ({change}, {cards}).",
        ]
    ratio = result["underline_ratio"]
    lines += [
        "",
        "Underline ratio, the median over the cards: the share of its own selection each underlines, and "
        "the model's share over the coach's on the same card (1 is as dense as the coach).",
        "",
        "| Who | Underlined share of the selection | Over the coach's |",
        "|---|---|---|",
        f"| Coach | {_number(ratio['coach_share'])} | 1 |",
    ]
    for arm in ARMS:
        lines.append(
            f"| {arm.capitalize()} | {_number(ratio[arm]['model_share'])} | {_number(ratio[arm]['ratio'])} |"
        )
    types = result["card_types"]
    proposals = "; the rest are proposals" if types["confirmed"] < types["cards"] else ""
    lines += [
        "",
        f"By card type: {types['confirmed']} of {types['cards']} cards' types confirmed by the coach"
        f"{proposals}. Each cell is the mean over the type's cards.",
    ]
    for arm in ARMS:
        breakdown = result["by_type"][arm]
        metrics = [name for name in TITLES if any(name in cell for cell in breakdown.values())]
        lines += [
            "",
            f"| {arm.capitalize()}: type | n | Confirmed | "
            + " | ".join(TITLES[name] for name in metrics)
            + " | Role named |",
            "|---|---|---|" + "---|" * len(metrics) + "---|",
        ]
        for kind, cell in breakdown.items():
            roles = cell["roles"]
            named = "n/a" if roles is None else f"{roles['agreed']} of {roles['nameable']}"
            lines.append(
                f"| {kind} | {cell['n']} | {cell['confirmed']} | "
                + " | ".join(_number(cell.get(name)) for name in metrics)
                + f" | {named} |"
            )
    if result["roles"]["baseline"] is not None:
        lines += ["", "The model's own argument_role guess against the card's type:", ""]
        lines += [_role_line(arm, result["roles"][arm]) for arm in ARMS]
        guesses = [ROLE_OF_TYPE[kind] for kind in CARD_TYPES if kind in ROLE_OF_TYPE]
        for arm in ARMS:
            confusion = result["roles"][arm]["confusion"]
            lines += [
                "",
                f"| {arm.capitalize()}: type, by the role guessed | " + " | ".join(guesses) + " |",
                "|---|" + "---|" * len(guesses),
            ]
            for kind in CARD_TYPES:
                if kind in confusion:
                    lines.append(
                        f"| {kind} | "
                        + " | ".join(str(confusion[kind].get(guess, 0)) for guess in guesses)
                        + " |"
                    )
    if result["extraction_miss_not_counted"]:
        lines += [
            "",
            "Extraction miss: not counted. These reports were scored on an earlier version of the golden "
            "set, whose frozen files keep no coach's text.",
        ]
    miss = result["extraction_miss"]
    if miss is not None:
        lines += [
            "",
            f"Extraction miss: {miss['missing_characters']} of the coach's {miss['coach_characters']} scored "
            f"characters on these cards are not in their snapshot at all ({miss['share']:.4f}).",
            "",
            "| Cases | Coach characters | Missing | Share |",
            "|---|---|---|---|",
        ]
        lines += [
            f"| {', '.join(row['case_ids'])} | {row['coach_characters']} | {row['missing_characters']} | "
            f"{row['share']:.4f} |"
            for row in miss["cards"]
        ]
    if result["markup_formats"] is not None:
        lines += render_markup_formats(result["markup_formats"])
    return "\n".join(lines) + "\n"


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("--baseline", type=Path, action="append", required=True)
    parser.add_argument("--candidate", type=Path, action="append", required=True)
    parser.add_argument("--split", choices=("dev", "held-out"), help="only this split's cards")
    parser.add_argument("--detail", type=Path, action="append", default=[], help="a local detail folder")
    parser.add_argument("--snapshots", type=Path, help=f"the local snapshot copies ({DEFAULT_SNAPSHOTS})")
    parser.add_argument("--fixtures", type=Path, default=FIXTURES_DIR)
    parser.add_argument("--card-types", type=Path, default=CARD_TYPES_FILE)
    parser.add_argument(
        "--markup-formats",
        action="store_true",
        help="compare two card.markup formats too: sentence ends, shares, passages and v1-e09-t18's rule",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _arguments(argv)
    try:
        result = compare_reports(
            arguments.baseline,
            arguments.candidate,
            split=arguments.split,
            detail=arguments.detail,
            snapshots=arguments.snapshots,
            fixtures=arguments.fixtures,
            card_types=arguments.card_types,
            markup_formats=arguments.markup_formats,
        )
    except (SetupError, ComparisonError, CardTypeError) as problem:
        print(f"compare_card_span_reports: {problem}", file=sys.stderr)
        return 2
    print(render(result), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
