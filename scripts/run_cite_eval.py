#!/usr/bin/env python3
"""The cite evaluation over the golden corpus (v1-e09-t20).

    uv run scripts/run_cite_eval.py --arm baseline --split all
    uv run scripts/run_cite_eval.py --compare tests/evals/baselines/cites/baseline__all.json \
tests/evals/baselines/cites/<candidate>__all.json

Each distinct golden card (`tests/fixtures/golden_cards/`) is cited as `debate-research cut` cites one,
by the platform's own `CitationService` over in-memory stores filled from the card's local snapshot
copy, and its author, date, title, publication and quals are scored against the coach's gold
(`tests/evals/cites/cite_gold.json`; the metric is `tests/evals/cites/metrics.py`, the PM's ruling of
2026-12-15). A pair of cases on one snapshot and one need is one card, cited once and counted once.

**Arms.** `--arm` names the configuration this checkout cites with: the report is
`<reports>/<arm>__<split>.json`. The arm is a label: what runs is this checkout's code, wired as `cut`
wires it (Crossref, and the page metadata reader: htmldate and a PDF's metadata).

**Folders.** The snapshots (`--snapshots`) and the detail (`--detail`) stay on this machine, outside
every checkout: each is refused when it lies inside one, since the repository is public. Crossref
answers from the local DOI cache `cut` fills (`--crossref-cache`), and nothing is fetched: a DOI the cache
does not hold leaves the page's metadata, as a failed lookup does. The report (`--reports`,
`tests/evals/baselines/cites/` by default) is committed: it holds scores, sources and counts, never a
word of a page or of the gold.

**Splits.** `--split dev` (the default), `held-out` or `all`, from the card-span eval's `split.json`.

**Compare.** `--compare BASELINE CANDIDATE` compares two reports card by card with t15's paired
bootstrap, prints each field and the cite score with its interval, and applies ac2's rule
(`tests/evals/cites/comparison.py`): exit 0 when it passes, 1 when it does not. The cite score compared
is each card's own (its field scores' mean), averaged over the cards; it differs from a report's
headline, the mean of the five field means, because a card with no quals in its gold averages four.

**Exit status.** 0: scored, and every integrity count is 0. 1: scored, and a field a model chose or
wrote is shown verified or does not name its prompt. 2: stopped before scoring, with no report written:
a folder inside a checkout, a missing snapshot or a changed digest, a gold or split that does not
cover the corpus.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.card_spans.corpus import (  # noqa: E402
    DEFAULT_SNAPSHOTS,
    FIXTURES_DIR,
    SetupError,
    group_cases,
    outside_checkout,
    read_corpus,
)
from tests.evals.card_spans.paired_comparison import ComparisonError  # noqa: E402
from tests.evals.card_spans.split import (  # noqa: E402
    DEFAULT_SPLIT,
    SPLIT_FILE,
    SPLITS,
    SplitError,
    in_split,
    read_split,
)
from tests.evals.card_spans.split import check_covers as check_split_covers  # noqa: E402
from tests.evals.cites.comparison import ac2_verdict, compare_reports  # noqa: E402
from tests.evals.cites.gold import (  # noqa: E402
    GOLD_FILE,
    CiteGoldError,
    check_cards,
    check_covers,
    read_gold,
)
from tests.evals.cites.metrics import FIELDS  # noqa: E402
from tests.evals.cites.report import build_report, detail_row  # noqa: E402
from tests.evals.cites.runner import CachedDoiMetadata, CiteRun, citation_service, cite_groups  # noqa: E402

from debate_core.integrations.crossref_doi import FileDoiCache  # noqa: E402
from debate_core.integrations.page_metadata import PageMetadata  # noqa: E402

__all__ = ["DEFAULT_CROSSREF", "DEFAULT_DETAIL", "DEFAULT_REPORTS", "main"]

DEFAULT_REPORTS: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "cites"
DEFAULT_DETAIL: Final = Path("~/.debate-intelligence/cite-eval")
DEFAULT_CROSSREF: Final = Path("~/.debate-research/dev/crossref")
"""The DOI cache dev's `cut` fills (the dev profile's data directory)."""
INTEGRITY_FAILED: Final = 1
SETUP_FAILED: Final = 2


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--arm", help="the name of the configuration this checkout cites with")
    parser.add_argument("--split", choices=SPLITS, default=DEFAULT_SPLIT)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES_DIR)
    parser.add_argument("--split-file", type=Path, default=SPLIT_FILE)
    parser.add_argument("--gold-file", type=Path, default=GOLD_FILE)
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument("--crossref-cache", type=Path, default=DEFAULT_CROSSREF)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--detail", type=Path, default=DEFAULT_DETAIL)
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BASELINE", "CANDIDATE"))
    arguments = parser.parse_args(argv)
    if arguments.compare is None and not arguments.arm:
        parser.error("--arm is required unless --compare is given")
    return arguments


def _commit() -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )
    return completed.stdout.strip() or "unknown"


def _write_json(path: Path, document: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _figures(name: str, summary: Mapping[str, Any]) -> str:
    fields = ", ".join(
        f"{field} {value:.3f}" if (value := summary["fields"][field]) is not None else f"{field} none"
        for field in FIELDS
    )
    integrity = sum(summary["integrity"].values())
    return (
        f"{name}: cite score {summary['cite_score']:.3f} ({fields}) on {summary['cards']} cards; "
        f"first author right on {summary['first_author']}, quals on {summary['quals_present']}; "
        f"integrity {integrity}"
    )


def _cite(arguments: argparse.Namespace) -> list[CiteRun]:
    snapshot_folder = outside_checkout(arguments.snapshots, "snapshots")
    outside_checkout(arguments.detail, "detail")
    cases = read_corpus(arguments.fixtures)
    case_ids = [case.case_id for case in cases]
    splits = read_split(arguments.split_file)
    check_split_covers(splits, case_ids)
    gold = read_gold(arguments.gold_file)
    check_covers(gold, case_ids)
    groups = group_cases(cases)
    check_cards(gold, [group.case_ids for group in groups])
    chosen = [group for group in groups if in_split(splits[group.first.case_id], arguments.split)]
    doi_metadata = CachedDoiMetadata(FileDoiCache(arguments.crossref_cache.expanduser()))
    make_service = citation_service(doi_metadata, PageMetadata())
    return asyncio.run(
        cite_groups(chosen, splits, gold, snapshot_folder=snapshot_folder, make_service=make_service)
    )


def _run(arguments: argparse.Namespace) -> int:
    try:
        runs = _cite(arguments)
    except (SetupError, SplitError, CiteGoldError) as error:
        print(f"run_cite_eval: {error}", file=sys.stderr)
        return SETUP_FAILED
    stem = f"{arguments.arm}__{arguments.split}"
    report = build_report(runs, arm=arguments.arm, split=arguments.split, facts={"commit": _commit()})
    _write_json(arguments.reports / f"{stem}.json", report)
    detail = arguments.detail.expanduser().resolve() / f"{stem}.json"
    _write_json(detail, {"run": report["run"], "cards": [detail_row(run) for run in runs]})
    print(_figures(stem, report["summary"]))
    for name, summary in report["by_split"].items():
        print(_figures(f"  {name}", summary))
    print(f"report: {arguments.reports / f'{stem}.json'}; detail (local only): {detail}")
    return INTEGRITY_FAILED if any(report["summary"]["integrity"].values()) else 0


def _compare(arguments: argparse.Namespace) -> int:
    baseline_path, candidate_path = arguments.compare
    try:
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
        compared = compare_reports(baseline, candidate)
        verdict = ac2_verdict(baseline, candidate)
    except (OSError, ValueError, KeyError, ComparisonError) as error:
        print(f"run_cite_eval: {error}", file=sys.stderr)
        return SETUP_FAILED
    print(f"{candidate_path.name} against {baseline_path.name}, paired by card:")
    print(
        "  (cite_score here is each card's own, averaged over the cards; a report's headline cite score "
        "is the mean of the five field means)"
    )
    for name, result in compared.items():
        print(
            f"  {name:<12} {result.baseline_mean:.3f} -> {result.candidate_mean:.3f}  "
            f"{result.difference:+.3f} [{result.low:+.3f}, {result.high:+.3f}] on {result.cards} cards"
        )
    print(f"  quals present on {verdict.quals_present[0]} -> {verdict.quals_present[1]} cards")
    if verdict.passed:
        print("ac2's rule passes")
        return 0
    print("ac2's rule fails:")
    for failure in verdict.failures:
        print(f"  {failure}")
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _arguments(argv)
    if arguments.compare is not None:
        return _compare(arguments)
    return _run(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
