#!/usr/bin/env python3
"""One tuning round of the card prompts against the Sonnet 4.6 baseline, in counts (v1-e09-t09).

    uv run scripts/card_span_round_summary.py tests/evals/baselines/card_spans/<round>__dev.json
    uv run scripts/card_span_round_summary.py <round>__dev.json --kept <kept round>__dev.json

**The keep rule** (the PM's ruling 6 of 2026-12-03). On the dev split, against the baseline's dev
aggregate (`--baseline`, the committed Sonnet 4.6 report by default), a round is kept when:

* macro selection F1 rises;
* pooled read-text completeness rises;
* `unsupported_text_rate` is 0;
* no dev card is refused.

A later round replaces a kept one (`--kept`) only when it is kept itself and beats the kept round on
both F1 and completeness. With `--kept` it also lists every dev card's selection F1 against the kept
round's, as improved, unchanged or dropped (the PM's ruling B of 2026-12-04).

**The run** (the same ruling): the most markup spans on any dev card, underlines and highlights
together, and the cards at the 100-span limit; and the round's calls, repairs and cost.

**The shape targets** (v1-e09-t03's findings), as medians over the round's dev cards beside the
coach's own and the baseline's:

* the tag's length, in scored characters (no spaces);
* the cut's length as a share of the coach's;
* the highlighting as a share of the cut;
* the cards whose selection misses the coach's entirely;
* the cards whose selection starts or ends inside a word;
* the passage boundaries the selection snap moved (from `card.select` 1.1.0 on).

The reports are the committed replay reports. The tags, passages, spans and snap counts come from each
report's local detail (`--detail`, `<detail>/<report stem>/detail.json`), and the snapshot text and the
coach's tags from the golden fixtures and the local snapshot copies, digests checked. It prints
counts, shares and case IDs only, never a tag or a word of text.

**Exit status.** 0: summarized, whatever the verdict. 2: a report, its detail, a fixture or a
snapshot could not be read.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.card_spans.corpus import (  # noqa: E402
    DEFAULT_DETAIL,
    DEFAULT_SNAPSHOTS,
    FIXTURES_DIR,
    GoldenCase,
    SetupError,
    load_text,
    read_corpus,
)
from tests.evals.card_spans.metrics import WORD_BREAKS  # noqa: E402

from debate_core.evidence.selection_contract import MAX_MARKUP_SPANS  # noqa: E402
from debate_core.evidence.word_edges import inside_word  # noqa: E402

__all__ = [
    "DEFAULT_BASELINE",
    "card_changes",
    "keep_verdict",
    "main",
    "replaces_kept",
    "span_counts",
    "summarize",
]

DEFAULT_BASELINE: Final = (
    REPO_ROOT
    / "tests"
    / "evals"
    / "baselines"
    / "card_spans"
    / "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json"
)
"""The Sonnet 4.6 baseline v1-e09-t03 committed: card.select and card.markup 1.0.0."""
DEV: Final = "dev"
MARKUP_SPANS_RAISED_IN: Final = "1.3.0"
"""The `card.markup` version whose span limit is `MAX_MARKUP_SPANS`, 300 (v1-e09-t13)."""
EARLIER_MARKUP_SPAN_LIMIT: Final = 100
"""The span limit `card.markup` 1.0.0 to 1.2.0 tell the model, and that a round on them is counted against."""
CHANGES: Final = ("improved", "unchanged", "dropped")
DETAIL_NAME: Final = "detail.json"


# --------------------------------------------------------------------------------------------
# The keep rule
# --------------------------------------------------------------------------------------------


def _dev(report: Mapping[str, Any]) -> Mapping[str, Any]:
    return report["aggregates"][DEV]["overall"]


def _rises(before: float | None, after: float | None) -> bool:
    return before is not None and after is not None and after > before


def keep_verdict(round_report: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    """The four figures the keep rule reads, each against the baseline's, and whether the round is kept."""
    ours, theirs = _dev(round_report), _dev(baseline)
    f1 = {"baseline": theirs["macro"]["selection_f1"], "round": ours["macro"]["selection_f1"]}
    completeness = {
        "baseline": theirs["micro"]["read_text_completeness"],
        "round": ours["micro"]["read_text_completeness"],
    }
    f1["rises"] = _rises(f1["baseline"], f1["round"])
    completeness["rises"] = _rises(completeness["baseline"], completeness["round"])
    unsupported = round_report["unsupported_text_rate"]
    refused = ours["refused"]
    return {
        "selection_f1": f1,
        "read_text_completeness": completeness,
        "unsupported_text_rate": unsupported,
        "refused": refused,
        "kept": bool(f1["rises"] and completeness["rises"] and unsupported == 0 and refused == 0),
    }


def replaces_kept(
    round_report: Mapping[str, Any], kept: Mapping[str, Any], baseline: Mapping[str, Any]
) -> bool:
    """Whether `round_report` is kept and beats the kept round on both F1 and completeness."""
    if not keep_verdict(round_report, baseline)["kept"]:
        return False
    ours, theirs = _dev(round_report), _dev(kept)
    return _rises(theirs["macro"]["selection_f1"], ours["macro"]["selection_f1"]) and _rises(
        theirs["micro"]["read_text_completeness"], ours["micro"]["read_text_completeness"]
    )


def card_changes(round_report: Mapping[str, Any], kept: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Each dev card's selection F1 against the kept round's: improved, unchanged or dropped.

    Both F1s come from the same counts on the same card, so "unchanged" is exact equality.
    """
    kept_f1 = {row["case_ids"][0]: row["scores"]["selection_f1"] for row in kept["cards"]}
    rows = sorted(
        (row["case_ids"][0], row["scores"]["selection_f1"])
        for row in round_report["cards"]
        if row["split"] == DEV
    )
    missing = [case_id for case_id, _ in rows if case_id not in kept_f1]
    if missing:
        raise SetupError(f"the kept round has no row for {', '.join(missing)}")
    changes = []
    for case_id, ours in rows:
        theirs = kept_f1[case_id]
        change = "improved" if ours > theirs else "dropped" if ours < theirs else "unchanged"
        changes.append({"case_id": case_id, "kept": theirs, "round": ours, "change": change})
    return changes


def span_counts(
    detail: Mapping[str, Mapping[str, Any]], order: Sequence[str], markup_version: str
) -> dict[str, Any]:
    """The most markup spans on any card, and the cards at the span limit of `markup_version`.

    A card's spans are its accepted `card.markup` answer's underlines and highlights together, the
    count `MAX_MARKUP_SPANS` caps; the schema refuses more, so a card at the limit has exactly that.
    The cap was 100 until v1-e09-t13 raised it to 300 with `card.markup` 1.3.0. A round before 1.3.0
    told the model 100, so it is counted against 100 (the PM's ruling Q7 of 2026-12-15).
    """
    limit = (
        MAX_MARKUP_SPANS
        if _version_key(markup_version) >= _version_key(MARKUP_SPANS_RAISED_IN)
        else EARLIER_MARKUP_SPAN_LIMIT
    )
    counts = {
        case_id: len(detail[case_id]["model"]["underline"]) + len(detail[case_id]["model"]["highlight"])
        for case_id in order
    }
    most = max(counts.values(), default=0)
    return {
        "most": most,
        "most_cards": [case_id for case_id in order if most and counts[case_id] == most],
        "at_limit": [case_id for case_id in order if counts[case_id] >= limit],
        "limit": limit,
    }


# --------------------------------------------------------------------------------------------
# The shape targets
# --------------------------------------------------------------------------------------------


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def _markup_version(report: Mapping[str, Any]) -> str:
    (version,) = [prompt["version"] for prompt in report["prompts"] if prompt["prompt_id"] == "card.markup"]
    return str(version)


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


def _scored(text: str) -> int:
    return sum(1 for character in text if character not in WORD_BREAKS)


def _inside(text: str, ranges: Sequence[Sequence[int]]) -> bool:
    return any(inside_word(text, start) or inside_word(text, end) for start, end in ranges)


def _read_json(path: Path, what: str) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SetupError(f"{what} {path} cannot be read: {error!r}") from error


def _detail(detail: Path, report: Path) -> dict[str, Mapping[str, Any]]:
    path = detail / report.stem / DETAIL_NAME
    if not path.is_file():
        raise SetupError(f"no local detail for {report.stem} in {detail}: replay the report first")
    rows = _read_json(path, "the detail")["cards"]
    return {row["case_ids"][0]: row for row in rows}


def _run_shape(
    rows: Mapping[str, Mapping[str, Any]],
    detail: Mapping[str, Mapping[str, Any]],
    texts: Mapping[str, str],
    order: Sequence[str],
) -> dict[str, Any]:
    tags, cuts, highlights, no_overlap, inside, moved_cards = [], [], [], [], [], []
    moved: int | None = 0
    for case_id in order:
        counts, model = rows[case_id]["counts"], detail[case_id]["model"]
        if model["tag"] is not None:
            tags.append(_scored(model["tag"]))
        cuts.append(counts["selection_model"] / counts["selection_coach"])
        if counts["selection_model"]:
            highlights.append(counts["highlight_model"] / counts["selection_model"])
            if not counts["selection_both"]:
                no_overlap.append(case_id)
        if _inside(texts[case_id], model["passages"]):
            inside.append(case_id)
        count = detail[case_id].get("snap_moved_boundaries")
        if count is None:
            moved = None
        elif moved is not None:
            moved += count
        if count:
            moved_cards.append(case_id)
    return {
        "tag_scored_characters": _median(tags),
        "cut_share": _median(cuts),
        "highlight_share": _median(highlights),
        "no_overlap": no_overlap,
        "inside_word": inside,
        "snap_moved": moved,
        "snap_moved_cards": moved_cards,
    }


def _coach_shape(
    cases: Mapping[str, GoldenCase], texts: Mapping[str, str], order: Sequence[str]
) -> dict[str, Any]:
    tags, highlights, inside = [], [], []
    for case_id in order:
        case = cases[case_id]
        expected = _read_json(case.folder / "expected.json", "the expected card")
        tags.append(_scored(expected["tag"]))
        text = texts[case_id]
        selected = sum(_scored(text[start:end]) for start, end in case.coach.segments)
        highlighted = sum(_scored(text[start:end]) for start, end in case.coach.highlight)
        highlights.append(highlighted / selected)
        if _inside(text, case.coach.segments):
            inside.append(case_id)
    return {
        "tag_scored_characters": _median(tags),
        "highlight_share": _median(highlights),
        "inside_word": inside,
    }


def summarize(
    round_report: Path,
    baseline: Path,
    *,
    detail: Path,
    fixtures: Path,
    snapshots: Path,
    kept: Path | None = None,
) -> dict[str, Any]:
    """The keep verdict, the comparison with a kept round, and the shape targets on the round's dev cards."""
    ours = _read_json(round_report, "the round's report")
    theirs = _read_json(baseline, "the baseline")
    rows = {row["case_ids"][0]: row for row in ours["cards"] if row["split"] == DEV}
    baseline_rows = {row["case_ids"][0]: row for row in theirs["cards"]}
    order = sorted(rows)
    missing = [case_id for case_id in order if case_id not in baseline_rows]
    if missing:
        raise SetupError(f"the baseline has no row for {', '.join(missing)}")
    cases = {case.case_id: case for case in read_corpus(fixtures)}
    texts = {case_id: load_text(cases[case_id], snapshots).text for case_id in order}
    round_detail = _detail(detail, round_report)
    kept_report = None if kept is None else _read_json(kept, "the kept round's report")
    return {
        "round": round_report.stem,
        "baseline": baseline.stem,
        "cards": len(order),
        "keep": keep_verdict(ours, theirs),
        "replaces": (None if kept_report is None else replaces_kept(ours, kept_report, theirs)),
        "kept_round": None if kept is None else kept.stem,
        "against_kept": None if kept_report is None else card_changes(ours, kept_report),
        "spans": span_counts(round_detail, order, _markup_version(ours)),
        "run": {key: ours["totals"][key] for key in ("calls", "repairs", "cost_usd")},
        "shape": {
            "coach": _coach_shape(cases, texts, order),
            "baseline": _run_shape(baseline_rows, _detail(detail, baseline), texts, order),
            "round": _run_shape(rows, round_detail, texts, order),
        },
    }


# --------------------------------------------------------------------------------------------
# Printing
# --------------------------------------------------------------------------------------------


def _figure(value: float | None, places: int = 4) -> str:
    return "-" if value is None else f"{value:.{places}f}"


def _yes(value: bool) -> str:
    return "yes" if value else "no"


def _ids(values: Sequence[str]) -> str:
    return " ".join(values) if values else "none"


def _moved(shape: Mapping[str, Any]) -> str:
    if shape["snap_moved"] is None:
        return "not recorded"
    return f"{shape['snap_moved']} on {_ids(shape['snap_moved_cards'])}" if shape["snap_moved"] else "0"


def render(result: Mapping[str, Any]) -> str:
    """The summary as printed: counts, shares and case IDs."""
    keep, shape = result["keep"], result["shape"]
    coach, baseline, ours = shape["coach"], shape["baseline"], shape["round"]
    f1, completeness = keep["selection_f1"], keep["read_text_completeness"]
    lines = [
        f"{result['round']} against {result['baseline']}: the dev split, {result['cards']} cards",
        "Keep rule",
        f"  selection F1, macro: baseline {_figure(f1['baseline'])}, round {_figure(f1['round'])}, "
        f"rises: {_yes(f1['rises'])}",
        f"  read-text completeness, pooled: baseline {_figure(completeness['baseline'])}, "
        f"round {_figure(completeness['round'])}, rises: {_yes(completeness['rises'])}",
        f"  unsupported_text_rate: {keep['unsupported_text_rate']:.3f}, "
        f"zero: {_yes(keep['unsupported_text_rate'] == 0)}",
        f"  refused cards: {keep['refused']}, none: {_yes(keep['refused'] == 0)}",
        f"  verdict: {'KEPT' if keep['kept'] else 'NOT KEPT'}",
    ]
    if result["replaces"] is not None:
        lines.append(
            f"  against the kept round {result['kept_round']}: "
            f"{'REPLACES IT' if result['replaces'] else 'DOES NOT REPLACE IT'}"
        )
    lines += [
        "Shape (medians over the dev cards; lengths in scored characters)",
        f"  tag length: coach {_figure(coach['tag_scored_characters'], 1)}, "
        f"baseline {_figure(baseline['tag_scored_characters'], 1)}, "
        f"round {_figure(ours['tag_scored_characters'], 1)}",
        f"  cut, share of the coach's: baseline {_figure(baseline['cut_share'], 2)}, "
        f"round {_figure(ours['cut_share'], 2)}",
        f"  highlight, share of the cut: coach {_figure(coach['highlight_share'], 2)}, "
        f"baseline {_figure(baseline['highlight_share'], 2)}, round {_figure(ours['highlight_share'], 2)}",
        f"  no overlap with the coach's cut: baseline {_ids(baseline['no_overlap'])}; "
        f"round {_ids(ours['no_overlap'])}",
        f"  inside a word: baseline {_ids(baseline['inside_word'])}; round {_ids(ours['inside_word'])}",
        f"  boundaries the snap moved: baseline {_moved(baseline)}; round {_moved(ours)}",
    ]
    if result["against_kept"] is not None:
        changes = result["against_kept"]
        tally = {change: sum(1 for row in changes if row["change"] == change) for change in CHANGES}
        lines.append(f"Against the kept round {result['kept_round']}, card by card (selection F1)")
        lines += [
            f"  {row['case_id']}: kept {_figure(row['kept'])}, round {_figure(row['round'])}, {row['change']}"
            for row in changes
        ]
        lines.append("  " + ", ".join(f"{change} {tally[change]}" for change in CHANGES))
    spans, run = result["spans"], result["run"]
    lines += [
        "Markup spans (underlines and highlights, per card)",
        f"  most on any card: {spans['most']}, on {_ids(spans['most_cards'])}; "
        f"at the {spans['limit']}-span limit: {_ids(spans['at_limit'])}",
        "Run",
        f"  {run['calls']} calls, {run['repairs']} repairs, {_figure(run['cost_usd'], 2)} USD",
    ]
    return "\n".join(lines)


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0] if __doc__ else None)
    parser.add_argument("round", type=Path, help="the round's committed dev replay report (.json)")
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE)
    parser.add_argument("--kept", type=Path, help="the kept round's report, for a later round")
    parser.add_argument("--detail", type=Path, default=DEFAULT_DETAIL)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES_DIR)
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Print the round's summary; 0, or 2 when something it reads is missing."""
    arguments = _arguments(argv)
    try:
        result = summarize(
            arguments.round,
            arguments.baseline,
            detail=arguments.detail.expanduser(),
            fixtures=arguments.fixtures,
            snapshots=arguments.snapshots.expanduser(),
            kept=arguments.kept,
        )
    except (SetupError, KeyError) as error:
        print(f"stopped: {error}", file=sys.stderr)
        return 2
    print(render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
