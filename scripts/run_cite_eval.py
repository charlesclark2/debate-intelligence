#!/usr/bin/env python3
"""The cite evaluation over the golden corpus (v1-e09-t20).

    uv run scripts/run_cite_eval.py --arm baseline --split all
    uv run scripts/run_cite_eval.py --compare tests/evals/baselines/cites/baseline__all.json \
tests/evals/baselines/cites/<candidate>__all.json
    uv run scripts/run_cite_eval.py --arm cite.choose-1.0.0 --split dev --choose 1.0.0 \
--model-mode record --max-cost 1

Each distinct card of version 1 of the golden set (frozen in
`tests/evals/card_spans/golden_sets/version-1/`, where the cite set stays, v1-e09-t37) is cited as
`debate-research cut` cites one, by the platform's own `CitationService` over in-memory stores filled
from the card's local snapshot copy, and its author, date, title, publication and quals are scored
against the coach's gold (`tests/evals/cites/cite_gold.json`; the metric is `tests/evals/cites/metrics.py`,
the PM's ruling of 2026-12-15). A pair of cases on one snapshot and one need is one card, cited once and
counted once.

**Arms.** `--arm` names the configuration this checkout cites with: the report is
`<reports>/<arm>__<split>.json`. The arm is a label: what runs is this checkout's code, wired as `cut`
wires it (Crossref, and the page metadata reader: htmldate and a PDF's metadata).

**Folders.** The snapshots (`--snapshots`) and the detail (`--detail`) stay on this machine, outside
every checkout: each is refused when it lies inside one, since the repository is public. Crossref
answers from the local DOI cache `cut` fills (`--crossref-cache`), and nothing is fetched: a DOI the cache
does not hold leaves the page's metadata, as a failed lookup does. The report (`--reports`,
`tests/evals/baselines/cites/` by default) is committed: it holds scores, sources and counts, never a
word of a page or of the gold.

**The second set** (`--set arxiv-and-reports`, v1-e09-t41). Pages behind one evening's cuts, arXiv papers
and report PDFs among them, scored by the same rules (`tests/evals/cites/second_set.py`). Its sources are
not named in the repository, so its cases, gold, pages, cassettes, reports and detail all stay in one folder
on the operator's machine (`--set-folder`), and the run stops, saying what is missing, where that folder is
not. A run says how many of its gold cites the coach has not confirmed; until none is left its score is
provisional. Its score is never added to the golden cards', and `--compare` refuses two reports of
different sets.

**Splits.** `--split dev` (the default), `held-out` or `all`, from version 1's `split.json`.

**The model step** (`--choose VERSION`). The service is also given `cite.choose` at that version, a draft
included, as dev's `models.cite_choose_version` gives it to `cut`. Replay (`--model-mode replay`, the
default) answers every call from the cassettes (`--cassettes`, by default
`~/.debate-intelligence/t20-cite-choose`, outside every checkout: they hold the regions of each page) and
calls nothing. `--model-mode record` is the operator's: it calls dev's `high_volume` route (Haiku 4.5 on
Bedrock) behind the usage log and the budget, with `--max-cost` the binding cap on the whole run, and
writes a cassette per call. `--model-mode fill` is the operator's too: it replays every answer already
recorded and records only the missing ones, under the same cap. An answer refused after its repair is
scored as the harvested cite and counted (`run.choose.fell_open`); any other fall-open (a call nobody
recorded, the budget, an unreachable model) stops the run with no report written, since its scores would
be the deterministic arm's under another name. The report's `run.choose` names the prompt version and
status, the mode, the models that answered, the fall-opens and the fields the model changed.

**The author's page** (v1-e09-t42). `cut` may read one page a source links to: its author's, or a paper's
full text. The eval reads the copies the operator saved (`--author-pages`, by default
`~/.debate-intelligence/author-pages/pages`, outside every checkout), and never fetches. An address a card
wanted and nobody saved is counted in the report (`run.pages_not_saved`) and named in the detail only.

**A student's web cut** (v1-e42-t10). `--web` cites as the cut worker does: only the credentials are taken
from an answer, and no page the source links to is read. It replays only. A card whose request nobody
recorded keeps its harvested cite, is counted (`run.choose.no_recorded_answer`) and is named in the detail
alone. `--web-with-linked-pages DETAIL` cites those cards alone, from a `--web` run's detail, with linked
pages on, as the answers were recorded. Without `--choose`, `--web` is the same code with no model step, to
compare with. `--rule web` applies the PM's rule for promoting a later version: the credentials rule, and a
quals score of at least 0.538, the pinned 1.1.0's own.

**The gold.** `--gold-file` scores either set against another gold file than its own, so that the gain from
a change to the gold is told from the gain from the code. A report says which it was scored on
(`run.gold_sha256`), and `--compare` refuses two reports that name different ones.

**Compare.** `--compare BASELINE CANDIDATE` compares two reports card by card with t15's paired
bootstrap, prints each field and the cite score with its interval, and applies ac2's rule
(`tests/evals/cites/comparison.py`): exit 0 when it passes, 1 when it does not. The cite score compared
is each card's own (its field scores' mean), averaged over the cards; it differs from a report's
headline, the mean of the five field means, because a card with no quals in its gold averages four.
`--rule credentials` applies v1-e09-t42's ac3 instead: the same rule, with the quals score the one to rise.
`--rule no-worse` asks only that nothing falls (v1-e09-t103). A new version is recorded and compared in one
command, `python -m tests.evals.cites.record_new_version`.

**Exit status.** 0: scored, and every integrity count is 0. 1: scored, and a field a model chose or wrote is
shown verified or does not name its prompt, or the page its quals name does not state them. 2: stopped
before scoring, with no report written: a folder inside a checkout, a missing snapshot or a changed digest,
a gold or split that does not cover the corpus, a `--choose` version no prompt file registers, a replay with
no cassettes, or a choice that fell open for a reason other than a refused answer (or, in a web run, an
answer nobody recorded); or a command line
argparse refuses (a recording with no `--max-cost`, a model option with no `--choose`).
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.card_spans.corpus import (  # noqa: E402
    DEFAULT_SNAPSHOTS,
    SetupError,
    group_cases,
    outside_checkout,
    read_corpus,
)
from tests.evals.card_spans.golden_set import golden_set_files  # noqa: E402
from tests.evals.card_spans.paired_comparison import ComparisonError  # noqa: E402
from tests.evals.card_spans.split import (  # noqa: E402
    DEFAULT_SPLIT,
    SPLITS,
    SplitError,
    in_split,
    read_split,
)
from tests.evals.card_spans.split import check_covers as check_split_covers  # noqa: E402
from tests.evals.cites.comparison import (  # noqa: E402
    ac2_verdict,
    compare_reports,
    credentials_verdict,
    no_worse_verdict,
    web_verdict,
)
from tests.evals.cites.fill_router import FillRouter  # noqa: E402
from tests.evals.cites.gold import (  # noqa: E402
    CITE_GOLDEN_VERSION,
    GOLD_FILE,
    CiteGoldError,
    check_cards,
    check_covers,
    read_gold,
)
from tests.evals.cites.metrics import FIELDS  # noqa: E402
from tests.evals.cites.report import build_report, detail_row  # noqa: E402
from tests.evals.cites.runner import (  # noqa: E402
    CachedDoiMetadata,
    CiteRun,
    SavedCitePages,
    citation_service,
    cite_groups,
)
from tests.evals.cites.second_set import (  # noqa: E402
    DEFAULT_FOLDER,
    SECOND_SET,
    SecondSet,
    read_second_set,
)

from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID, CiteChooser  # noqa: E402
from debate_core.application.ports.model_router import ModelRouter  # noqa: E402
from debate_core.application.structured_output import StructuredOutputGuard  # noqa: E402
from debate_core.integrations.crossref_doi import FileDoiCache  # noqa: E402
from debate_core.integrations.models.errors import UnknownPromptError  # noqa: E402
from debate_core.integrations.models.model_mode import ModelMode  # noqa: E402
from debate_core.integrations.models.prompt_registry import PromptRegistry  # noqa: E402
from debate_core.integrations.models.record_replay import RecordReplayModelRouter  # noqa: E402
from debate_core.integrations.page_metadata import PageMetadata  # noqa: E402

__all__ = ["DEFAULT_CASSETTES", "DEFAULT_CROSSREF", "DEFAULT_DETAIL", "DEFAULT_REPORTS", "main"]

DEFAULT_REPORTS: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "cites"
DEFAULT_DETAIL: Final = Path("~/.debate-intelligence/cite-eval")
DEFAULT_CROSSREF: Final = Path("~/.debate-research/dev/crossref")
"""The DOI cache dev's `cut` fills (the dev profile's data directory)."""
DEFAULT_CASSETTES: Final = Path("~/.debate-intelligence/t20-cite-choose")
"""Where a `--choose` run's cassettes are kept: outside every checkout, since they hold page text."""
DEFAULT_AUTHOR_PAGES: Final = Path("~/.debate-intelligence/author-pages/pages")
"""The author pages and full texts the operator saved: pages of people, so outside every checkout."""
CREDENTIALS_RULE: Final = "credentials"
WEB_RULE: Final = "web"
NO_WORSE_RULE: Final = "no-worse"
_RULES: Final = {
    CREDENTIALS_RULE: credentials_verdict,
    WEB_RULE: web_verdict,
    NO_WORSE_RULE: no_worse_verdict,
}
NOT_RECORDED: Final = "MISSING_FIXTURE_ERROR"
"""The other one a web run scores, as its harvested cite: nobody recorded the answer."""
REFUSED_ANSWER: Final = "INVALID_MODEL_OUTPUT"
"""The one fall-open a run scores: the model answered, and its answer was refused after a repair."""
GOLDEN_SET: Final = "golden"
FILL: Final = "fill"
"""Replay an answer that is recorded, record one that is not."""
INTEGRITY_FAILED: Final = 1
SETUP_FAILED: Final = 2


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--arm", help="the name of the configuration this checkout cites with")
    parser.add_argument("--set", choices=(GOLDEN_SET, SECOND_SET), default=GOLDEN_SET)
    parser.add_argument("--set-folder", type=Path, default=DEFAULT_FOLDER, help=f"the {SECOND_SET} set's")
    parser.add_argument("--split", choices=SPLITS, help=f"of the golden cards; default {DEFAULT_SPLIT}")
    parser.add_argument(
        "--fixtures",
        type=Path,
        help=f"default version {CITE_GOLDEN_VERSION} of the golden set, which the cite gold is for",
    )
    parser.add_argument("--split-file", type=Path, default=golden_set_files(CITE_GOLDEN_VERSION).split)
    parser.add_argument("--gold-file", type=Path, help="default: the set's own")
    parser.add_argument("--author-pages", type=Path, default=DEFAULT_AUTHOR_PAGES)
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument("--crossref-cache", type=Path, default=DEFAULT_CROSSREF)
    parser.add_argument("--reports", type=Path)
    parser.add_argument("--detail", type=Path)
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BASELINE", "CANDIDATE"))
    parser.add_argument("--rule", choices=("cite", *_RULES), default="cite", help="for --compare")
    parser.add_argument("--choose", metavar="VERSION", help="give the service cite.choose at this version")
    parser.add_argument("--model-mode", choices=(ModelMode.REPLAY.value, ModelMode.RECORD.value, FILL))
    parser.add_argument("--cassettes", type=Path)
    parser.add_argument("--max-cost", type=float, help="a recording's cap on its whole spend, in USD")
    parser.add_argument(
        "--web",
        action="store_true",
        help="cite as a student's web cut does: credentials alone, no linked page",
    )
    parser.add_argument(
        "--web-with-linked-pages",
        type=Path,
        metavar="DETAIL",
        help="credentials alone and linked pages on, for the cards with no recorded answer in a --web run",
    )
    arguments = parser.parse_args(argv)
    if arguments.compare is None and not arguments.arm:
        parser.error("--arm is required unless --compare is given")
    model_options = (arguments.model_mode, arguments.cassettes, arguments.max_cost)
    if arguments.choose is None and any(option is not None for option in model_options):
        parser.error("--model-mode, --cassettes and --max-cost go with --choose")
    if arguments.model_mode in (ModelMode.RECORD.value, FILL) and arguments.max_cost is None:
        parser.error("a recording needs --max-cost, the cap on its whole spend")
    if arguments.web and arguments.web_with_linked_pages is not None:
        parser.error("--web reads no linked page: give one of the two")
    arguments.of_the_web = arguments.web or arguments.web_with_linked_pages is not None
    if arguments.of_the_web and arguments.model_mode not in (None, ModelMode.REPLAY.value):
        parser.error("a web run replays recorded answers and records none")
    if arguments.web_with_linked_pages is not None and arguments.choose is None:
        parser.error("--web-with-linked-pages goes with --choose")
    arguments.model_mode = arguments.model_mode or ModelMode.REPLAY.value
    second = arguments.set == SECOND_SET
    if second and arguments.of_the_web:
        parser.error(f"a web run is of the {GOLDEN_SET} cards")
    if second and arguments.split is not None:
        parser.error(f"the {SECOND_SET} set has no splits")
    arguments.split = SECOND_SET if second else arguments.split or DEFAULT_SPLIT
    folder: Path = arguments.set_folder
    arguments.cassettes = arguments.cassettes or (folder / "cassettes" if second else DEFAULT_CASSETTES)
    arguments.reports = arguments.reports or (folder / "reports" if second else DEFAULT_REPORTS)
    arguments.detail = arguments.detail or (folder / "detail" if second else DEFAULT_DETAIL)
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


def _recording_router(
    arguments: argparse.Namespace, registry: PromptRegistry, cassettes: Path
) -> ModelRouter:
    """Dev's router behind the usage log and the budget, `--max-cost` the run's cap: what `cut` calls
    `cite.choose` through in dev, recording each call into `cassettes`."""
    from debate_core.application.settings import load_settings
    from debate_core.integrations.claude_platform import real_routers
    from debate_core.integrations.models.factory import build_model_router

    settings = load_settings(
        environment="dev", overrides={"models": {"budget_usd_per_run": arguments.max_cost}}
    )
    return build_model_router(
        settings, mode=ModelMode.RECORD, real_router=real_routers(registry, settings), cassette_dir=cassettes
    )


def _chooser(arguments: argparse.Namespace) -> tuple[CiteChooser, dict[str, Any]]:
    """The `cite.choose` step a `--choose` run cites with, and what its report says of it."""
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    try:
        prompt = registry.get(CITE_CHOOSE_PROMPT_ID, arguments.choose)
    except UnknownPromptError as error:
        raise SetupError(
            f"--choose names {CITE_CHOOSE_PROMPT_ID}@{arguments.choose}, "
            f"which no prompt file registers: {error}"
        ) from error
    cassettes = outside_checkout(arguments.cassettes, "cassettes")
    router: ModelRouter
    if arguments.model_mode == ModelMode.RECORD.value:
        router = _recording_router(arguments, registry, cassettes)
    elif arguments.model_mode == FILL:
        router = FillRouter(
            replay=RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=cassettes),
            record=_recording_router(arguments, registry, cassettes),
        )
    else:
        if not cassettes.is_dir():
            raise SetupError(f"no cassettes under {cassettes}: record them first")
        router = RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=cassettes)
    chooser = CiteChooser(guard=StructuredOutputGuard(router, registry), prompt_version=arguments.choose)
    facts = {
        "prompt_id": CITE_CHOOSE_PROMPT_ID,
        "version": arguments.choose,
        "status": prompt.spec.status.value,
        "model_mode": arguments.model_mode,
    }
    return chooser, facts


def _choice_facts(runs: Sequence[CiteRun]) -> dict[str, Any]:
    """What the model step did across `runs`: who answered, where it fell open, what it changed."""
    answered = {run.resolution.choice_model.route.model_id for run in runs if run.resolution.choice_model}
    fell_open = Counter(code for run in runs if (code := run.resolution.choice_code) is not None)
    changed = Counter(field for run in runs for field in run.resolution.chosen_fields)
    return {
        "answered_by": sorted(answered),
        "fell_open": dict(sorted(fell_open.items())),
        "chosen_fields": dict(sorted(changed.items())),
    }


def _saved_pages(arguments: argparse.Namespace, second: SecondSet | None) -> SavedCitePages:
    own = [] if second is None else [second.folder / "pages"]
    return SavedCitePages(*own, outside_checkout(arguments.author_pages, "author pages"))


def _cite_second_set(
    arguments: argparse.Namespace, second: SecondSet, chooser: CiteChooser | None, pages: SavedCitePages
) -> list[CiteRun]:
    outside_checkout(arguments.detail, "detail")
    outside_checkout(arguments.reports, "reports")
    doi_metadata = CachedDoiMetadata(FileDoiCache(arguments.crossref_cache.expanduser()))
    make_service = citation_service(doi_metadata, PageMetadata(), chooser, pages)
    return asyncio.run(
        cite_groups(
            second.groups,
            second.splits,
            second.gold,
            snapshot_folder=second.folder / "snapshots",
            make_service=make_service,
            cite_pages=pages,
        )
    )


def _cite(arguments: argparse.Namespace, chooser: CiteChooser | None, pages: SavedCitePages) -> list[CiteRun]:
    snapshot_folder = outside_checkout(arguments.snapshots, "snapshots")
    outside_checkout(arguments.detail, "detail")
    frozen = golden_set_files(CITE_GOLDEN_VERSION)
    cases = frozen.cases() if arguments.fixtures is None else read_corpus(arguments.fixtures)
    case_ids = [case.case_id for case in cases]
    splits = read_split(arguments.split_file)
    check_split_covers(splits, case_ids)
    gold = read_gold(_gold_file(arguments, None))
    check_covers(gold, case_ids)
    groups = group_cases(cases)
    check_cards(gold, [group.case_ids for group in groups])
    chosen = [group for group in groups if in_split(splits[group.first.case_id], arguments.split)]
    if arguments.web_with_linked_pages is not None:
        only = _without_an_answer(arguments.web_with_linked_pages)
        chosen = [group for group in chosen if group.first.case_id in only]
    doi_metadata = CachedDoiMetadata(FileDoiCache(arguments.crossref_cache.expanduser()))
    make_service = citation_service(
        doi_metadata,
        PageMetadata(),
        chooser,
        pages,
        credentials_only=arguments.of_the_web,
        linked_pages=not arguments.web,
    )
    return asyncio.run(
        cite_groups(
            chosen,
            splits,
            gold,
            snapshot_folder=snapshot_folder,
            make_service=make_service,
            cite_pages=pages,
        )
    )


def _without_an_answer(detail: Path) -> frozenset[str]:
    """The cards a `--web` run's `detail` says nobody recorded an answer for, by their first case."""
    try:
        cards = json.loads(detail.expanduser().read_text(encoding="utf-8"))["no_recorded_answer"]
    except (OSError, ValueError, KeyError) as error:
        raise SetupError(f"{detail} is not the detail of a --web run: {type(error).__name__}") from error
    if not cards:
        raise SetupError(f"every card of {detail} has a recorded answer")
    return frozenset(cards)


def _gold_file(arguments: argparse.Namespace, second: SecondSet | None) -> Path:
    own = GOLD_FILE if second is None else second.folder / "cite_gold.json"
    return own if arguments.gold_file is None else arguments.gold_file.expanduser()


def _run(arguments: argparse.Namespace) -> int:
    facts: dict[str, Any] = {"commit": _commit()}
    try:
        second = (
            read_second_set(arguments.set_folder, arguments.gold_file)
            if arguments.set == SECOND_SET
            else None
        )
        pages = _saved_pages(arguments, second)
        if second is not None:
            facts |= {"set": SECOND_SET, "gold_unconfirmed": second.unconfirmed}
        chooser = None
        if arguments.choose is not None:
            chooser, facts["choose"] = _chooser(arguments)
        runs = (
            _cite(arguments, chooser, pages)
            if second is None
            else _cite_second_set(arguments, second, chooser, pages)
        )
        facts["gold_sha256"] = hashlib.sha256(_gold_file(arguments, second).read_bytes()).hexdigest()[:16]
        facts["pages_not_saved"] = len(pages.wanted)
    except (SetupError, SplitError, CiteGoldError) as error:
        print(f"run_cite_eval: {error}", file=sys.stderr)
        return SETUP_FAILED
    if arguments.of_the_web:
        facts["web"] = "the article alone" if arguments.web else "with linked pages"
    not_recorded = [run.group.first.case_id for run in runs if run.resolution.choice_code == NOT_RECORDED]
    if chooser is not None:
        facts["choose"] |= _choice_facts(runs)
        scored = {REFUSED_ANSWER}
        if arguments.of_the_web:
            scored.add(NOT_RECORDED)
            facts["choose"]["no_recorded_answer"] = len(not_recorded)
        stopped = {code: count for code, count in facts["choose"]["fell_open"].items() if code not in scored}
        if stopped:
            reasons = ", ".join(f"{code} on {count} card(s)" for code, count in stopped.items())
            print(
                f"run_cite_eval: cite.choose fell open for a reason other than a refused answer ({reasons}); "
                "no report is written, since its scores would be the harvested cite's",
                file=sys.stderr,
            )
            return SETUP_FAILED
    stem = f"{arguments.arm}__{arguments.split}"
    report = build_report(runs, arm=arguments.arm, split=arguments.split, facts=facts)
    report_path = arguments.reports.expanduser() / f"{stem}.json"
    _write_json(report_path, report)
    detail = arguments.detail.expanduser().resolve() / f"{stem}.json"
    _write_json(
        detail,
        {
            "run": report["run"],
            "pages_not_saved": pages.wanted,
            **({"no_recorded_answer": not_recorded} if arguments.of_the_web else {}),
            "cards": [detail_row(run) for run in runs],
        },
    )
    print(_figures(stem, report["summary"]))
    if second is None:
        for name, summary in report["by_split"].items():
            print(_figures(f"  {name}", summary))
    elif second.unconfirmed:
        print(
            f"PROVISIONAL: the coach has not confirmed {second.unconfirmed} of the {len(second.gold)} gold "
            "cites, so this is not a final score"
        )
    if arguments.of_the_web and chooser is not None:
        print(f"{len(not_recorded)} card(s) have no recorded answer, and are scored as the harvested cite")
    print(f"report: {report_path}; detail (local only): {detail}")
    return INTEGRITY_FAILED if any(report["summary"]["integrity"].values()) else 0


def _compare(arguments: argparse.Namespace) -> int:
    baseline_path, candidate_path = arguments.compare
    try:
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
        sets = [report["run"].get("set", GOLDEN_SET) for report in (baseline, candidate)]
        if sets[0] != sets[1]:
            raise ComparisonError(f"the reports are of different sets, {sets[0]} and {sets[1]}")
        golds = [report["run"].get("gold_sha256") for report in (baseline, candidate)]
        if None not in golds and golds[0] != golds[1]:
            raise ComparisonError(f"the reports are scored on different golds, {golds[0]} and {golds[1]}")
        compared = compare_reports(baseline, candidate)
        rule = _RULES.get(arguments.rule, ac2_verdict)
        verdict = rule(baseline, candidate)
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
    rule_name = "ac2's rule" if arguments.rule == "cite" else f"the {arguments.rule} rule"
    if verdict.passed:
        print(f"{rule_name} passes")
        return 0
    print(f"{rule_name} fails:")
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
