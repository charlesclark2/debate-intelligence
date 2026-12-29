"""The prompt promotion gate, `scripts/compare_evals.py` (v1-e09-t04-prompt-promotion-gate).

Every report here is invented JSON in the shape of v1-e09-t03's card span report, written by hand with
round figures, so each expected verdict can be worked out from the numbers in the test (working
agreement 6). No golden snapshot, cassette or committed card text is read. The PM's rulings of
2026-12-03 are the contract:

* a report matches when it is a replay of split "all", its split digest is split.json's, its card
  prompts are the head's pins with the lock's body digests, and its model_id, max_tokens and
  temperature are prod's complex_reasoning; route name, profile and region are ignored;
* the baseline is the report main's promoted.yaml names; a first promotion has none;
* unsupported_text_rate 0 everywhere, held-out macro may drop at most 2 points, event floors on
  "all", refusals on "all" may not rise;
* thresholds are main's, and a diff that changes them and a card prompt or the card model fails
  without the coach-approved label.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "compare_evals.py"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("compare_evals_under_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ce = _load()

MODEL = "invented.model-large"
OTHER_MODEL = "invented.model-other"
SPLIT_BYTES = b'{"invented": "split"}\n'
SPLIT_DIGEST = hashlib.sha256(SPLIT_BYTES).hexdigest()
GOLDEN_SET = "9e" * 32
"""The one golden set of the invented repository: version 1, which a report that names no set is of."""
GOLDEN_VERSIONS = {
    "format": "card-span-golden-sets/1",
    "current": 1,
    "versions": {"1": {"golden_set": GOLDEN_SET, "split_digest": SPLIT_DIGEST}},
}
DIGESTS = {
    ("card.select", "1.0.0"): "a" * 64,
    ("card.select", "1.1.0"): "b" * 64,
    ("card.markup", "1.0.0"): "c" * 64,
    ("card.markup", "1.1.0"): "d" * 64,
    ("model.repair", "1.0.0"): "e" * 64,
    ("model.repair", "1.1.0"): "f" * 64,
    ("search.expand", "1.0.0"): "1" * 64,
    ("card.recheck", "1.0.0"): "2" * 64,
    ("card.recheck", "1.1.0"): "3" * 64,
}
REPORTS = "tests/evals/baselines/card_spans"
CURRENT = f"{REPORTS}/current.json"
CANDIDATE = f"{REPORTS}/candidate.json"

THRESHOLDS = """\
format: 1
card_spans:
  unsupported_text_rate: 0
  refused_may_not_rise: true
  non_regression:
    split: held-out
    aggregate: macro
    max_drop:
      selection_f1: 0.02
      underline_recall: 0.02
  event_floors:
    split: all
    aggregate: macro
    floors:
      Policy: {selection_f1: 0.30, underline_recall: 0.20}
      LD: {selection_f1: 0.30, underline_recall: 0.20}
      PF: {selection_f1: 0.30, underline_recall: 0.20}
"""

# Reports -----------------------------------------------------------------------------------------


def scores(f1: float, underline: float) -> dict[str, float]:
    return {
        "selection_precision": 0.7,
        "selection_recall": 0.3,
        "selection_f1": f1,
        "underline_precision": 0.6,
        "underline_recall": underline,
        "read_text_completeness": 0.25,
    }


def aggregate(f1: float, underline: float, *, refused: int = 0, unsupported: int = 0) -> dict[str, Any]:
    return {
        "n": 10,
        "refused": refused,
        "unsupported": unsupported,
        "macro": scores(f1, underline),
        "micro": scores(f1 - 0.1, underline - 0.1),
    }


def split_aggregates(
    figures: tuple[float, float],
    *,
    events: dict[str, tuple[float, float]] | None = None,
    refused: int = 0,
    unsupported: int = 0,
) -> dict[str, Any]:
    events = events or dict.fromkeys(("Policy", "LD", "PF"), figures)
    return {
        "overall": aggregate(*figures, refused=refused, unsupported=unsupported),
        "by_event": {event: aggregate(*values) for event, values in events.items()},
        "by_source_type": {},
    }


def invented_report(
    *,
    held_out: tuple[float, float] = (0.40, 0.30),
    dev: tuple[float, float] = (0.50, 0.40),
    whole: tuple[float, float] = (0.45, 0.35),
    events_whole: dict[str, tuple[float, float]] | None = None,
    events_held_out: dict[str, tuple[float, float]] | None = None,
    refused_whole: int = 0,
    unsupported_rate: float = 0.0,
    unsupported_cards: int = 0,
    unsupported_held_out: int = 0,
    select: str = "1.0.0",
    markup: str = "1.0.0",
    repair: str | None = None,
    digests: dict[tuple[str, str], str] | None = None,
    model: str = MODEL,
    max_tokens: int = 4096,
    temperature: float | None = None,
    route_name: str = "complex_reasoning",
    mode: str = "replay",
    split: str = "all",
    split_digest: str = SPLIT_DIGEST,
    answered_by: list[str] | None = None,
) -> dict[str, Any]:
    digests = {**DIGESTS, **(digests or {})}
    prompts = [
        {"prompt_id": "card.select", "version": select, "body_sha256": digests[("card.select", select)]},
        {"prompt_id": "card.markup", "version": markup, "body_sha256": digests[("card.markup", markup)]},
    ]
    if repair is not None:
        prompts.append(
            {"prompt_id": "model.repair", "version": repair, "body_sha256": digests[("model.repair", repair)]}
        )
    return {
        "format": "card-span-eval-report/1",
        "run": {
            "mode": mode,
            "split": split,
            "split_digest": split_digest,
            "route_name": route_name,
            "date": "2026-12-03",
            "commit": "0" * 40,
        },
        "prompts": prompts,
        "route": {
            "model_id": model,
            "inference_profile": f"us.{model}",
            "region": "us-east-1",
            "max_tokens": max_tokens,
            "temperature": temperature,
        },
        "answered_by": answered_by if answered_by is not None else [model],
        "unsupported_text_rate": unsupported_rate,
        "unsupported": {"cards": unsupported_cards, "cards_with_evidence": 30, "characters": 0},
        "totals": {"cards": 30, "cases": 31, "calls": 70, "repairs": 10, "cost_usd": 1.5},
        "aggregates": {
            "all": split_aggregates(whole, events=events_whole, refused=refused_whole),
            "dev": split_aggregates(dev),
            "held-out": split_aggregates(held_out, events=events_held_out, unsupported=unsupported_held_out),
        },
        "cards": [],
    }


def thresholds(text: str = THRESHOLDS) -> Any:
    return ce.parse_thresholds(text, source="invented/eval_thresholds.yaml")


# compare: the thresholds ---------------------------------------------------------------------------


def test_a_candidate_equal_to_its_baseline_passes_every_rule() -> None:
    comparison = ce.compare(invented_report(), invented_report(), thresholds())

    assert comparison.passed
    assert comparison.problems == []


@pytest.mark.parametrize(
    ("candidate_held_out", "passes"),
    [((0.38, 0.30), True), ((0.379, 0.30), False), ((0.40, 0.28), True), ((0.40, 0.279), False)],
    ids=[
        "f1-down-exactly-2-points",
        "f1-down-2.1-points",
        "underline-down-exactly-2-points",
        "underline-down-2.1-points",
    ],
)
def test_held_out_macro_may_drop_two_points_and_no_more(
    candidate_held_out: tuple[float, float], passes: bool
) -> None:
    comparison = ce.compare(invented_report(), invented_report(held_out=candidate_held_out), thresholds())

    assert comparison.passed is passes, comparison.problems


def test_a_regression_names_the_metric_the_split_and_both_values() -> None:
    comparison = ce.compare(invented_report(), invented_report(held_out=(0.30, 0.30)), thresholds())

    [problem] = comparison.problems
    assert "selection_f1" in problem
    assert "held-out" in problem
    assert "0.400" in problem
    assert "0.300" in problem


def test_the_two_point_rule_reads_the_macro_mean_not_the_pooled_figure() -> None:
    """The invented micro is 0.1 under the macro; a macro drop of 0.1 must fail and micro must not matter."""
    baseline = invented_report()
    candidate = invented_report()
    candidate["aggregates"]["held-out"]["overall"]["micro"]["selection_f1"] = 0.0

    assert ce.compare(baseline, candidate, thresholds()).passed

    candidate = invented_report(held_out=(0.30, 0.30))
    candidate["aggregates"]["held-out"]["overall"]["micro"]["selection_f1"] = 0.9
    assert not ce.compare(baseline, candidate, thresholds()).passed


def test_a_drop_on_dev_or_on_all_alone_is_shown_and_does_not_gate() -> None:
    """t09 tunes on dev, so only held-out gates the 2-point rule; dev and all are shown."""
    candidate = invented_report(dev=(0.20, 0.10), whole=(0.35, 0.25))

    comparison = ce.compare(invented_report(), candidate, thresholds())

    assert comparison.passed, comparison.problems
    table = ce.render_comparison(comparison)
    assert "0.200" in table


def test_a_held_out_loss_hidden_by_a_dev_gain_fails() -> None:
    """dev +5 points, held-out -6: all would rise; the gate reads held-out."""
    candidate = invented_report(dev=(0.55, 0.40), held_out=(0.34, 0.30), whole=(0.48, 0.35))

    comparison = ce.compare(invented_report(), candidate, thresholds())

    assert not comparison.passed
    assert any("held-out" in problem for problem in comparison.problems)


@pytest.mark.parametrize(
    ("events", "named"),
    [
        ({"Policy": (0.45, 0.35), "LD": (0.45, 0.35), "PF": (0.29, 0.35)}, "PF"),
        ({"Policy": (0.45, 0.19), "LD": (0.45, 0.35), "PF": (0.45, 0.35)}, "Policy"),
    ],
    ids=["pf-selection-under-its-floor", "policy-underline-under-its-floor"],
)
def test_an_event_under_its_floor_on_all_fails_naming_the_event(
    events: dict[str, tuple[float, float]], named: str
) -> None:
    comparison = ce.compare(invented_report(), invented_report(events_whole=events), thresholds())

    [problem] = comparison.problems
    assert named in problem


def test_an_event_exactly_at_its_floor_passes() -> None:
    events = {"Policy": (0.30, 0.20), "LD": (0.30, 0.20), "PF": (0.30, 0.20)}

    assert ce.compare(invented_report(), invented_report(events_whole=events), thresholds()).passed


def test_the_floors_read_all_not_held_out() -> None:
    low = {"Policy": (0.10, 0.10), "LD": (0.10, 0.10), "PF": (0.10, 0.10)}

    assert ce.compare(invented_report(), invented_report(events_held_out=low), thresholds()).passed


def test_an_event_the_candidate_does_not_report_fails_rather_than_passing() -> None:
    events = {"Policy": (0.45, 0.35), "LD": (0.45, 0.35)}

    comparison = ce.compare(invented_report(), invented_report(events_whole=events), thresholds())

    assert not comparison.passed
    assert any("PF" in problem for problem in comparison.problems)


@pytest.mark.parametrize(
    "unsupported",
    [
        {"unsupported_rate": 0.05, "unsupported_cards": 1},
        {"unsupported_rate": 0.0, "unsupported_cards": 1},
        {"unsupported_held_out": 1},
    ],
    ids=["a-rate-above-zero", "an-unsupported-card", "an-unsupported-card-on-held-out"],
)
def test_any_unsupported_text_fails_however_good_the_rest(unsupported: dict[str, Any]) -> None:
    candidate = invented_report(held_out=(0.90, 0.90), whole=(0.90, 0.90), **unsupported)

    comparison = ce.compare(invented_report(), candidate, thresholds())

    assert not comparison.passed
    assert any("unsupported" in problem for problem in comparison.problems)


def test_a_refusal_more_than_the_baseline_on_all_fails_and_one_fewer_passes() -> None:
    assert not ce.compare(invented_report(), invented_report(refused_whole=1), thresholds()).passed
    assert ce.compare(invented_report(refused_whole=2), invented_report(refused_whole=1), thresholds()).passed


def test_with_no_baseline_the_absolute_rules_gate_and_the_relative_ones_are_said_not_to() -> None:
    """A first promotion: main promotes nothing yet."""
    passing = ce.compare(None, invented_report(held_out=(0.01, 0.01), refused_whole=3), thresholds())
    below_floor = ce.compare(
        None,
        invented_report(events_whole={"Policy": (0.1, 0.1), "LD": (0.45, 0.35), "PF": (0.45, 0.35)}),
        thresholds(),
    )
    unsupported = ce.compare(None, invented_report(unsupported_rate=0.1, unsupported_cards=1), thresholds())

    assert passing.passed, passing.problems
    assert any("no baseline" in note for note in passing.notes)
    assert not below_floor.passed
    assert not unsupported.passed


def test_two_reports_that_treat_long_explanations_differently_are_said_to() -> None:
    """A note, not a rule: the first report made with the rule is compared with one made before it."""
    before, after = invented_report(), invented_report()
    after["run"]["long_explanations"] = {"rule": "1", "shortened": 4}

    crossed = ce.compare(before, after, thresholds())
    [note] = [note for note in crossed.notes if "too-long explanation" in note]

    assert crossed.passed
    assert "**which these two reports treat differently**" in note
    assert "The baseline was made without the rule" in note
    assert "The candidate was made with revision 1: 4 such answers kept." in note
    assert note in ce.render_comparison(crossed)
    assert not [n for n in ce.compare(after, after, thresholds()).notes if "too-long explanation" in n]


def test_a_gated_metric_missing_from_the_candidate_fails_rather_than_crashing() -> None:
    candidate = invented_report()
    del candidate["aggregates"]["held-out"]["overall"]["macro"]["underline_recall"]

    comparison = ce.compare(invented_report(), candidate, thresholds())

    assert not comparison.passed
    assert any("underline_recall" in problem for problem in comparison.problems)


def test_the_table_shows_baseline_candidate_and_change_per_metric_split_and_event() -> None:
    comparison = ce.compare(invented_report(), invented_report(held_out=(0.38, 0.30)), thresholds())

    table = ce.render_comparison(comparison)

    assert "| Rule |" in table or "| Rule" in table
    assert "Baseline" in table and "Candidate" in table
    held_out_f1 = [line for line in table.splitlines() if "selection_f1" in line and "held-out" in line]
    assert any("0.400" in line and "0.380" in line and "-0.020" in line for line in held_out_f1), table
    for event in ("Policy", "LD", "PF"):
        assert event in table


# The thresholds file ------------------------------------------------------------------------------


def test_the_committed_thresholds_are_the_pms_ruling() -> None:
    committed = ce.parse_thresholds(
        (REPO_ROOT / "config" / "eval_thresholds.yaml").read_text(encoding="utf-8")
    )

    assert committed.unsupported_text_rate == 0
    assert committed.refused_may_not_rise is True
    assert (committed.non_regression_split, committed.non_regression_aggregate) == ("held-out", "macro")
    assert dict(committed.max_drop) == {"selection_f1": 0.02, "underline_recall": 0.02}
    assert (committed.floors_split, committed.floors_aggregate) == ("all", "macro")
    assert {event: dict(values) for event, values in committed.floors.items()} == {
        "Policy": {"selection_f1": 0.68, "underline_recall": 0.52},
        "LD": {"selection_f1": 0.70, "underline_recall": 0.53},
        "PF": {"selection_f1": 0.50, "underline_recall": 0.48},
    }


def test_prods_baseline_meets_the_committed_floors_and_a_report_under_ld_s_does_not() -> None:
    """On version 3 of the golden set (v1-e09-t67). The report under LD's floor is invented, because every
    committed report of all of version 3's cards meets the floors."""
    committed = ce.parse_thresholds(
        (REPO_ROOT / "config" / "eval_thresholds.yaml").read_text(encoding="utf-8")
    )
    name = (
        "card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3"
        "__explanations-shortened__sample-1"
    )
    baseline = json.loads((REPO_ROOT / REPORTS / f"{name}.json").read_text(encoding="utf-8"))
    under_ld = invented_report(events_whole={"Policy": (0.68, 0.52), "LD": (0.69, 0.53), "PF": (0.50, 0.48)})

    assert ce.compare(None, baseline, committed, golden_version=3).passed
    (problem,) = ce.compare(None, under_ld, committed, golden_version=3).problems
    assert "LD's selection_f1" in problem
    assert "0.690" in problem


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("format: 1", "format: 2"),
        ("    split: held-out", "    split: holdout"),
        ("    aggregate: macro\n    max_drop", "    aggregate: median\n    max_drop"),
        ("      selection_f1: 0.02", "      selection_f2: 0.02"),
        ("  refused_may_not_rise: true", "  refused_may_not_rise: true\n  cost_may_rise: true"),
        ("      underline_recall: 0.02", "      underline_recall: -0.02"),
    ],
    ids=[
        "another-format",
        "an-unknown-split",
        "an-unknown-aggregate",
        "an-unknown-metric",
        "an-unknown-key",
        "a-negative-drop",
    ],
)
def test_a_thresholds_file_that_is_not_one_is_refused_naming_the_file(old: str, new: str) -> None:
    assert old in THRESHOLDS

    with pytest.raises(ValueError, match="invented/eval_thresholds.yaml"):
        thresholds(THRESHOLDS.replace(old, new, 1))


# match_problems: which report measures the promoted state -----------------------------------------

PINS = {"card.select": "1.0.0", "card.markup": "1.0.0", "model.repair": "1.0.0"}
ROUTE = {"model_id": MODEL, "max_tokens": 4096, "temperature": None}


ONE_SET = ce.GoldenSets(1, {1: GOLDEN_SET}, {1: SPLIT_DIGEST})


def problems_of(report: dict[str, Any], **route: Any) -> list[str]:
    return ce.match_problems(
        report,
        pins=PINS,
        lock=DIGESTS,
        route={**ROUTE, **route},
        split_digest=SPLIT_DIGEST,
        golden_sets=ONE_SET,
    )


def test_a_report_of_the_promoted_state_matches() -> None:
    assert problems_of(invented_report()) == []


def test_the_route_name_profile_and_region_are_ignored() -> None:
    """The Sonnet 4.6 baseline was recorded on deep_audit's route: same model, same configuration."""
    report = invented_report(route_name="deep_audit")
    report["route"]["inference_profile"] = "eu.elsewhere"
    report["route"]["region"] = "eu-west-1"

    assert problems_of(report) == []


def test_a_report_whose_route_name_is_right_and_model_wrong_does_not_match() -> None:
    """Matched by route name alone, Haiku's complex_reasoning report would stand for Sonnet's route."""
    problems = problems_of(invented_report(route_name="complex_reasoning", model=OTHER_MODEL))

    assert any("model_id" in problem for problem in problems)


@pytest.mark.parametrize(
    ("report", "named"),
    [
        (invented_report(mode="record"), "mode"),
        (invented_report(split="held-out"), "split"),
        (invented_report(split_digest="9" * 64), "split_digest"),
        (invented_report(select="1.1.0"), "card.select"),
        (invented_report(markup="1.1.0"), "card.markup"),
        (invented_report(digests={("card.select", "1.0.0"): "8" * 64}), "body_sha256"),
        (invented_report(max_tokens=8192), "max_tokens"),
        (invented_report(temperature=0.5), "temperature"),
        (invented_report(answered_by=[MODEL, OTHER_MODEL]), "answered_by"),
        (invented_report(answered_by=[OTHER_MODEL]), "answered_by"),
        (invented_report(repair="1.1.0"), "model.repair"),
        (invented_report(digests={("model.repair", "1.0.0"): "7" * 64}, repair="1.0.0"), "model.repair"),
    ],
    ids=[
        "a-recording-not-a-replay",
        "one-split-not-all",
        "another-split-file",
        "another-select-version",
        "another-markup-version",
        "a-body-the-lock-does-not-hold",
        "another-max-tokens",
        "another-temperature",
        "two-models-answered",
        "another-model-answered",
        "another-repair-version",
        "a-repair-body-the-lock-does-not-hold",
    ],
)
def test_each_difference_from_the_promoted_state_is_named(report: dict[str, Any], named: str) -> None:
    problems = problems_of(report)

    assert problems, f"expected a problem naming {named}"
    assert any(named in problem for problem in problems), problems


def test_a_report_missing_a_card_prompt_or_carrying_another_does_not_match() -> None:
    missing = invented_report()
    missing["prompts"] = missing["prompts"][:1]
    extra = invented_report()
    extra["prompts"].append({"prompt_id": "search.expand", "version": "1.0.0", "body_sha256": "1" * 64})

    assert any("card.markup" in problem for problem in problems_of(missing))
    assert any("search.expand" in problem for problem in problems_of(extra))


def test_a_report_that_carries_the_promoted_repair_prompt_matches() -> None:
    assert problems_of(invented_report(repair="1.0.0")) == []


def test_a_report_in_another_format_does_not_match() -> None:
    report = invented_report()
    report["format"] = "card-span-eval-report/2"

    assert any("format" in problem for problem in problems_of(report))


# run_gate: the job, over invented trees ---------------------------------------------------------


def manifest(
    *,
    select: str = "1.0.0",
    markup: str = "1.0.0",
    repair: str = "1.0.0",
    model: str = MODEL,
    max_tokens: int = 4096,
    report: str = CURRENT,
    small_model: str = "invented.model-small",
) -> str:
    return (
        "format: 1\n"
        "task_classes:\n"
        "  complex_reasoning:\n"
        f"    model_id: {model}\n"
        f"    max_tokens: {max_tokens}\n"
        "    prompts:\n"
        f"      card.select: {select}\n"
        f"      card.markup: {markup}\n"
        f"      model.repair: {repair}\n"
        "    golden_evaluation:\n"
        "      harness: card_spans\n"
        "      prompts: [card.select, card.markup]\n"
        f"      report: {report}\n"
        "  high_volume:\n"
        f"    model_id: {small_model}\n"
        "    max_tokens: 512\n"
        "    prompts:\n"
        "      search.expand: 1.0.0\n"
    )


def routing(
    *,
    model: str = MODEL,
    max_tokens: int = 4096,
    temperature: float | None = None,
    small_model: str = "invented.model-small",
) -> str:
    temperature_line = f"    temperature: {temperature}\n" if temperature is not None else ""
    return (
        "version: 1\n"
        "routes:\n"
        "  complex_reasoning:\n"
        "    provider: bedrock\n"
        f"    model_id: {model}\n"
        f"    max_tokens: {max_tokens}\n"
        f"{temperature_line}"
        "  high_volume:\n"
        "    provider: bedrock\n"
        f"    model_id: {small_model}\n"
        "    max_tokens: 512\n"
    )


def lock() -> str:
    prompts: dict[str, dict[str, dict[str, str]]] = {}
    for (prompt_id, version), digest in DIGESTS.items():
        prompts.setdefault(prompt_id, {})[version] = {
            "body_sha256": digest,
            "output_schema": "invented.Schema",
            "task_class": "high_volume" if prompt_id == "search.expand" else "complex_reasoning",
        }
    return json.dumps({"format": 1, "prompts": prompts})


def tree_files(**files: Any) -> dict[str, bytes | str]:
    """A repository's gate inputs: the promoted state on MODEL, its report at CURRENT; `files` override.

    A report given as a mapping was made with this checkout's rule for long explanations, unless it says
    otherwise: the gate refuses a named report that was not (v1-e09-t65). One given as text is left alone."""
    base: dict[str, Any] = {
        ce.PROMOTED_FILE: manifest(),
        ce.THRESHOLDS_FILE: THRESHOLDS,
        ce.LOCK_FILE: lock(),
        ce.PROD_ROUTING_FILE: routing(),
        ce.SPLIT_FILE: SPLIT_BYTES,
        ce.GOLDEN_SETS_FILE: json.dumps(GOLDEN_VERSIONS),
        CURRENT: invented_report(),
    }
    base.update(files)
    rule = {"long_explanations": {"rule": ce.LONG_EXPLANATION_REVISION, "shortened": 0}}
    for path, value in base.items():
        if path.startswith(REPORTS) and isinstance(value, dict):
            base[path] = value | {"run": rule | value["run"]}
    return {
        path: (json.dumps(value) if isinstance(value, dict) else value)
        for path, value in base.items()
        if value is not None
    }


def gate(head: dict[str, Any], main: dict[str, Any], changed: list[str], labels: tuple[str, ...] = ()) -> Any:
    return ce.run_gate(
        head=ce.FilesInMemory(head), main=ce.FilesInMemory(main), changed_paths=changed, labels=labels
    )


MODEL_MOVE = {
    ce.PROD_ROUTING_FILE: routing(model=OTHER_MODEL),
    ce.PROMOTED_FILE: manifest(model=OTHER_MODEL, report=CANDIDATE),
}


def test_nothing_relevant_changed_passes_and_says_so() -> None:
    result = gate(tree_files(), tree_files(), ["packages/debate_core/src/x.py", "docs/README.md"])

    assert result.passed
    assert "No prompt or model change" in result.summary


def test_a_new_prompt_version_released_but_not_promoted_passes_and_says_nothing_was_promoted() -> None:
    result = gate(tree_files(), tree_files(), ["prompts/card/select@1.1.0.md", "prompts/prompts.lock.json"])

    assert result.passed, result.summary
    assert "unchanged" in result.summary


def test_a_model_move_with_a_matching_report_that_holds_up_passes_with_the_table() -> None:
    head = tree_files(**MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.41, 0.31))})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    assert result.passed, result.summary
    assert "0.410" in result.summary
    assert "0.400" in result.summary


def test_a_model_move_whose_report_regresses_against_mains_baseline_fails() -> None:
    """Compared with itself, the candidate would pass: the baseline must be main's report."""
    head = tree_files(**MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.30, 0.30))})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    assert not result.passed
    assert "selection_f1" in result.summary


def test_the_baseline_is_read_from_main_even_when_the_head_rewrites_its_file() -> None:
    """A head that also edits the old report's figures down cannot lower the bar."""
    head = tree_files(
        **MODEL_MOVE,
        **{
            CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.30, 0.30)),
            CURRENT: invented_report(held_out=(0.30, 0.30)),
        },
    )

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE, CURRENT])

    assert not result.passed


def test_a_model_move_without_a_matching_report_fails_naming_the_harness_command() -> None:
    """ac4: the head still names the old model's report."""
    head = tree_files(
        **{ce.PROD_ROUTING_FILE: routing(model=OTHER_MODEL), ce.PROMOTED_FILE: manifest(model=OTHER_MODEL)}
    )

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE])

    assert not result.passed
    assert "model_id" in result.summary
    assert "scripts/run_card_span_eval.py" in result.summary


def test_a_promoted_card_prompt_without_a_report_file_fails_naming_the_harness_command() -> None:
    head = tree_files(**{ce.PROMOTED_FILE: manifest(select="1.1.0", report=CANDIDATE)})

    result = gate(head, tree_files(), [ce.PROMOTED_FILE])

    assert not result.passed
    assert CANDIDATE in result.summary
    assert "scripts/run_card_span_eval.py" in result.summary


def test_an_unmatched_report_names_a_committed_report_that_would_match() -> None:
    head = tree_files(
        **{
            ce.PROMOTED_FILE: manifest(select="1.1.0"),
            CANDIDATE: invented_report(select="1.1.0"),
        }
    )

    result = gate(head, tree_files(), [ce.PROMOTED_FILE, CANDIDATE])

    assert not result.passed
    assert CANDIDATE in result.summary


def test_a_first_promotion_matches_the_candidate_and_applies_only_the_absolute_rules() -> None:
    main = tree_files(**{ce.PROMOTED_FILE: None, ce.THRESHOLDS_FILE: None, CURRENT: None})
    head = tree_files(**{CURRENT: invented_report(held_out=(0.05, 0.05), refused_whole=4)})

    result = gate(head, main, [ce.PROMOTED_FILE, ce.THRESHOLDS_FILE, CURRENT])

    assert result.passed, result.summary
    assert "main has no promoted state" in result.summary


def test_a_first_promotion_under_a_floor_fails() -> None:
    main = tree_files(**{ce.PROMOTED_FILE: None, ce.THRESHOLDS_FILE: None, CURRENT: None})
    low = {"Policy": (0.10, 0.10), "LD": (0.45, 0.35), "PF": (0.45, 0.35)}
    head = tree_files(**{CURRENT: invented_report(events_whole=low)})

    result = gate(head, main, [ce.PROMOTED_FILE, ce.THRESHOLDS_FILE, CURRENT])

    assert not result.passed
    assert "Policy" in result.summary


def test_a_first_promotion_still_needs_a_matching_report() -> None:
    main = tree_files(**{ce.PROMOTED_FILE: None, ce.THRESHOLDS_FILE: None, CURRENT: None})
    head = tree_files(**{CURRENT: invented_report(model=OTHER_MODEL)})

    result = gate(head, main, [ce.PROMOTED_FILE, ce.THRESHOLDS_FILE, CURRENT])

    assert not result.passed
    assert "scripts/run_card_span_eval.py" in result.summary


def test_a_class_with_no_golden_evaluation_is_gated_by_name_only() -> None:
    head = tree_files(
        **{
            ce.PROD_ROUTING_FILE: routing(small_model="invented.model-tiny"),
            ce.PROMOTED_FILE: manifest(small_model="invented.model-tiny"),
        }
    )

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE])

    assert result.passed, result.summary
    assert "high_volume" in result.summary
    assert "gated by name only" in result.summary
    assert "invented.model-tiny" in result.summary


# A further step of the card class (v1-e09-t56) -----------------------------------------------------

STEP = "card.recheck"


def with_step(version: str | None = "1.0.0", **fields: Any) -> str:
    """The manifest, with a third card prompt pinned beside the two; None leaves it out."""
    document = yaml.safe_load(manifest(**fields))
    if version is not None:
        document["task_classes"]["complex_reasoning"]["prompts"][STEP] = version
    return yaml.safe_dump(document)


def step_report(version: str = "1.0.0", *, digest: str | None = None, **fields: Any) -> dict[str, Any]:
    """A report whose run asked the step too."""
    report = invented_report(**fields)
    body = digest or DIGESTS[(STEP, version)]
    report["prompts"].append({"prompt_id": STEP, "version": version, "body_sha256": body})
    return report


@pytest.mark.parametrize(
    ("report", "named"),
    [
        (invented_report(), f"does not record {STEP}"),
        (step_report("1.1.0"), f"{STEP} is 1.1.0 in the report; the head promotes 1.0.0"),
        (step_report(digest="8" * 64), f"{STEP} 1.0.0's body_sha256"),
    ],
    ids=["not-recorded", "another-version", "another-body"],
)
@pytest.mark.parametrize("already_on_main", [False, True], ids=["newly-pinned", "nothing-changed"])
def test_a_card_step_pinned_that_the_named_report_does_not_measure_is_refused(
    already_on_main: bool, report: dict[str, Any], named: str
) -> None:
    """It was only listed as gated by name, so prod could have sent a step no report had measured."""
    head = tree_files(**{ce.PROMOTED_FILE: with_step(), CURRENT: report})
    main = head if already_on_main else tree_files()

    result = gate(head, main, [ce.PROMOTED_FILE])

    assert not result.passed
    assert named in summary_of(result)
    assert f"`{STEP}` (complex_reasoning)" not in result.summary


def test_a_card_step_its_report_measures_is_compared_with_main_s_baseline() -> None:
    def promote(held_out: tuple[float, float]) -> Any:
        report = step_report(held_out=held_out)
        head = tree_files(**{ce.PROMOTED_FILE: with_step(report=CANDIDATE), CANDIDATE: report})
        return gate(head, tree_files(), [ce.PROMOTED_FILE, CANDIDATE])

    holds, falls = promote((0.41, 0.31)), promote((0.30, 0.31))

    assert holds.passed, holds.summary
    assert f"{STEP} 1.0.0" in summary_of(holds)
    assert not falls.passed
    assert "selection_f1 on held-out" in falls.summary


def test_a_card_step_taken_out_or_moved_needs_a_report_of_what_is_left() -> None:
    main = tree_files(**{ce.PROMOTED_FILE: with_step(), CURRENT: step_report()})
    out = tree_files(**{ce.PROMOTED_FILE: with_step(None), CURRENT: step_report()})
    moved = tree_files(**{ce.PROMOTED_FILE: with_step("1.1.0"), CURRENT: step_report()})

    assert f"the report records {STEP}, which the head does not pin" in summary_of(
        gate(out, main, [ce.PROMOTED_FILE])
    )
    assert f"{STEP} is 1.0.0 in the report; the head promotes 1.1.0" in summary_of(
        gate(moved, main, [ce.PROMOTED_FILE])
    )


def test_a_card_step_is_a_card_change_for_the_thresholds_label() -> None:
    loosened = THRESHOLDS.replace("selection_f1: 0.02", "selection_f1: 0.20")
    files = {ce.PROMOTED_FILE: with_step(report=CANDIDATE), CANDIDATE: step_report()}
    head = tree_files(**files, **{ce.THRESHOLDS_FILE: loosened})

    result = gate(head, tree_files(), [ce.PROMOTED_FILE, CANDIDATE, ce.THRESHOLDS_FILE])

    assert not result.passed
    assert ce.COACH_APPROVED_LABEL in result.summary


def test_a_card_step_s_own_route_must_be_the_one_its_report_ran_on() -> None:
    routes = {STEP: SELECT_ROUTE}
    promoted = with_manifest_routes(with_step(report=CANDIDATE), routes, under="complex_reasoning")

    def promote(report: dict[str, Any], promoted: str = promoted) -> Any:
        head = tree_files(
            **{
                ce.PROD_ROUTING_FILE: with_prompt_routes(routes),
                ce.PROMOTED_FILE: promoted,
                CANDIDATE: report,
            }
        )
        return gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    same = step_report(answered_by=sorted([MODEL, SELECT_MODEL]))
    same["prompt_routes"] = {STEP: recorded(SELECT_ROUTE)}

    assert promote(same).passed, promote(same).summary
    assert "gated by name only" not in promote(same).summary
    assert f"prompt_routes.{STEP} is not in the report" in promote(step_report()).summary
    assert f"gives {STEP} a route of its own that" in promote(same, with_step(report=CANDIDATE)).summary


def test_a_released_prompt_listed_for_evaluation_only_still_passes_unpinned() -> None:
    promoted = f"evaluation_only: [{STEP}]\n" + manifest()
    head = tree_files(**{ce.PROMOTED_FILE: promoted})

    result = gate(head, tree_files(), [ce.PROMOTED_FILE, "prompts/card/recheck@1.0.0.md", ce.LOCK_FILE])

    assert result.passed, result.summary


def test_a_new_golden_baseline_with_a_card_step_added_is_a_card_change() -> None:
    """A step slipped in beside a moved baseline would otherwise be compared with nothing."""
    promoted = with_step(report=CANDIDATE)
    changes = ce._card_changes(  # pyright: ignore[reportPrivateUsage]
        ce._state(ce.FilesInMemory(tree_files()), require_manifest=True),  # pyright: ignore[reportPrivateUsage]
        ce._state(  # pyright: ignore[reportPrivateUsage]
            ce.FilesInMemory(tree_files(**{ce.PROMOTED_FILE: promoted})), require_manifest=True
        ),
    )

    assert changes == [f"{STEP} None → 1.0.0"]


def test_loosened_thresholds_with_a_card_change_and_no_label_fail_naming_the_label() -> None:
    loosened = THRESHOLDS.replace("selection_f1: 0.02", "selection_f1: 0.20")
    head = tree_files(
        **MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL), ce.THRESHOLDS_FILE: loosened}
    )

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE, ce.THRESHOLDS_FILE])

    assert not result.passed
    assert ce.COACH_APPROVED_LABEL in result.summary


def test_changed_thresholds_beside_a_changed_card_prompt_file_also_need_the_label() -> None:
    loosened = THRESHOLDS.replace("selection_f1: 0.02", "selection_f1: 0.20")
    head = tree_files(**{ce.THRESHOLDS_FILE: loosened})

    result = gate(head, tree_files(), ["prompts/card/select@1.1.0.md", ce.THRESHOLDS_FILE])

    assert not result.passed
    assert ce.COACH_APPROVED_LABEL in result.summary


def test_with_the_label_the_change_is_allowed_and_mains_thresholds_still_gate() -> None:
    loosened = THRESHOLDS.replace("selection_f1: 0.02", "selection_f1: 0.20")
    changed = [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE, ce.THRESHOLDS_FILE]
    holds = tree_files(
        **MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL), ce.THRESHOLDS_FILE: loosened}
    )
    drops = tree_files(
        **MODEL_MOVE,
        **{
            CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.30, 0.30)),
            ce.THRESHOLDS_FILE: loosened,
        },
    )

    assert gate(holds, tree_files(), changed, labels=(ce.COACH_APPROVED_LABEL,)).passed
    result = gate(drops, tree_files(), changed, labels=(ce.COACH_APPROVED_LABEL,))
    assert not result.passed
    assert "selection_f1" in result.summary


def test_changed_thresholds_alone_pass_and_say_they_apply_from_the_next_promotion() -> None:
    tightened = THRESHOLDS.replace("selection_f1: 0.02", "selection_f1: 0.01")

    result = gate(tree_files(**{ce.THRESHOLDS_FILE: tightened}), tree_files(), [ce.THRESHOLDS_FILE])

    assert result.passed, result.summary
    assert "next promotion" in result.summary


def test_a_candidate_measured_on_another_split_file_than_the_baseline_fails() -> None:
    main = tree_files(**{CURRENT: invented_report(split_digest="9" * 64)})
    head = tree_files(**MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL)})

    result = gate(head, main, [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    assert not result.passed
    assert "split" in result.summary


def test_a_changed_repair_prompt_needs_a_report_that_carries_it() -> None:
    head = tree_files(**{ce.PROMOTED_FILE: manifest(repair="1.1.0")})

    result = gate(head, tree_files(), [ce.PROMOTED_FILE])

    assert not result.passed
    assert "model.repair" in result.summary


def test_a_report_without_the_repair_prompt_is_matched_and_said_to_leave_it_unchecked() -> None:
    head = tree_files(**MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL)})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    assert result.passed, result.summary
    assert "model.repair is unchecked" in result.summary


def test_a_head_manifest_that_disagrees_with_the_prod_routing_file_fails() -> None:
    head = tree_files(**{ce.PROD_ROUTING_FILE: routing(model=OTHER_MODEL)})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert not result.passed
    assert OTHER_MODEL in result.summary


# Prompt routes in prod's routing file (v1-e09-t14) -----------------------------------------------

DEV_SELECT: dict[str, Any] = yaml.safe_load(
    (REPO_ROOT / "config" / "model_routing.dev.yaml").read_text(encoding="utf-8")
)["prompt_routes"]["card.select"]
"""Dev's committed route for card.select, on its own since v1-e09-t12."""


def with_prompt_routes(prompt_routes: dict[str, Any], **route: Any) -> str:
    """Prod's routing file, with `prompt_routes` added."""
    return routing(**route) + yaml.safe_dump({"prompt_routes": prompt_routes})


def recorded(route: dict[str, Any]) -> dict[str, Any]:
    """A routing file's route as a card report records it under `prompt_routes`."""
    return {
        "model_id": route["model_id"],
        "inference_profile": route.get("inference_profile"),
        "region": route.get("region"),
        "max_tokens": route.get("max_tokens"),
        "temperature": route.get("temperature"),
        "provider": route["provider"],
        "effort": route.get("effort"),
    }


def test_dev_s_card_select_route_as_prod_s_is_named_and_fails_the_gate_unmatched() -> None:
    """The class-route report was never matched against card.select's own route, so it cannot pass it."""
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes({"card.select": DEV_SELECT})})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert not result.passed
    summary = " ".join(result.summary.split())
    assert f"**Prompt routes in `{ce.PROD_ROUTING_FILE}`:**" in summary
    assert (
        f"* `card.select`: `{DEV_SELECT['model_id']}` at max_tokens {DEV_SELECT['max_tokens']}, effort "
        f"{DEV_SELECT['effort']}, in place of complex_reasoning's `{MODEL}` at max_tokens 4096; its repair "
        "goes there too. main: none."
    ) in summary
    assert (
        f"{ce.PROD_ROUTING_FILE} gives card.select a route of its own (`{DEV_SELECT['model_id']}`), and "
        f"`{CURRENT}`, the card report config/promoted.yaml names, was not matched against it"
    ) in summary
    assert "promoted state is unchanged" not in summary


@pytest.mark.parametrize("prompt_id", ["card.markup", "model.repair"])
def test_a_route_of_its_own_for_card_markup_or_the_repair_fails_the_gate_unmatched(prompt_id: str) -> None:
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes({prompt_id: DEV_SELECT})})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert not result.passed
    assert f"gives {prompt_id} a route of its own" in " ".join(result.summary.split())


def test_a_card_report_that_records_the_same_prompt_route_is_not_failed_by_the_prompt_route_rule() -> None:
    """The guard: only a route the report was not matched against fails it here. (This report still fails the
    match. The gate matches a hybrid since v1-e09-t30, but this one's answered_by names the class's model
    alone, though the route it records sends card.select to another. And the head's manifest does not record
    the route.)"""
    report = invented_report() | {"prompt_routes": {"card.select": recorded(DEV_SELECT)}}
    head = tree_files(
        **{ce.PROD_ROUTING_FILE: with_prompt_routes({"card.select": DEV_SELECT}), CURRENT: report}
    )

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    summary = " ".join(result.summary.split())
    assert f"* `card.select`: `{DEV_SELECT['model_id']}`" in summary
    assert "was not matched against it" not in summary


@pytest.mark.parametrize(
    ("field", "value"), [("model_id", "claude-model-other"), ("effort", "low"), ("max_tokens", 8192)]
)
def test_a_card_report_recording_another_prompt_route_is_failed_naming_what_it_records(
    field: str, value: Any
) -> None:
    report = invented_report() | {"prompt_routes": {"card.select": recorded(DEV_SELECT) | {field: value}}}
    head = tree_files(
        **{ce.PROD_ROUTING_FILE: with_prompt_routes({"card.select": DEV_SELECT}), CURRENT: report}
    )

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert not result.passed
    summary = " ".join(result.summary.split())
    assert "gives card.select a route of its own" in summary
    assert "was not matched against it" in summary


def test_a_prompt_route_main_already_has_is_said_to_be_the_same() -> None:
    files = {ce.PROD_ROUTING_FILE: with_prompt_routes({"card.select": DEV_SELECT})}

    result = gate(tree_files(**files), tree_files(**files), [ce.PROD_ROUTING_FILE])

    assert "its repair goes there too. main: the same." in " ".join(result.summary.split())


def test_a_route_of_its_own_for_another_prompt_is_named_and_gated_by_name_only() -> None:
    expand = {
        "provider": "anthropic_api",
        "model_id": "claude-model-x",
        "max_tokens": 512,
        "timeout_seconds": 60,
    }
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes({"search.expand": expand})})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert result.passed, result.summary
    assert (
        "* `search.expand`: `claude-model-x` at max_tokens 512, in place of high_volume's "
        "`invented.model-small` at max_tokens 512; its repair goes there too. main: none, gated by name only."
    ) in " ".join(result.summary.split())


def test_a_prompt_route_main_had_and_the_head_drops_is_named() -> None:
    main = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes({"card.select": DEV_SELECT})})

    result = gate(tree_files(), main, [ce.PROD_ROUTING_FILE])

    summary = " ".join(result.summary.split())
    assert f"* `card.select`: none, on complex_reasoning's route. main: `{DEV_SELECT['model_id']}`" in summary
    assert "promoted state is unchanged" not in summary


def test_a_prod_file_with_no_prompt_route_at_either_end_has_no_prompt_route_section() -> None:
    head = tree_files(**MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.41, 0.31))})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    assert result.passed, result.summary
    assert "Prompt routes" not in result.summary


# A hybrid report: card prompts answered on routes of their own (v1-e09-t30) ------------------------

SELECT_MODEL = "claude-model-select"
REPAIR_MODEL = "claude-model-repair"
SELECT_ROUTE: dict[str, Any] = {
    "provider": "anthropic_api",
    "model_id": SELECT_MODEL,
    "max_tokens": 4096,
    "timeout_seconds": 600,
    "effort": "high",
}
REPAIR_ROUTE = SELECT_ROUTE | {"model_id": REPAIR_MODEL}
OTHER_SAMPLE = f"{REPORTS}/other-sample.json"


def hybrid_report(
    prompt_routes: dict[str, dict[str, Any]] | None = None,
    *,
    answered_by: list[str] | None = None,
    repaired: tuple[str, ...] = (),
    **figures: Any,
) -> dict[str, Any]:
    """A report as the harness writes one: by default select on its own route and markup on the class's."""
    routes = {"card.select": SELECT_ROUTE} if prompt_routes is None else prompt_routes
    report = invented_report(answered_by=answered_by or sorted([MODEL, SELECT_MODEL]), **figures)
    report["prompt_routes"] = {prompt_id: recorded(route) for prompt_id, route in routes.items()}
    if repaired:
        report["run"]["repair_schemas"] = dict.fromkeys(repaired, "0" * 64)
    return report


def hybrid_problems(report: dict[str, Any], prompt_routes: dict[str, dict[str, Any]]) -> list[str]:
    return ce.match_problems(
        report,
        pins=PINS,
        lock=DIGESTS,
        route=ROUTE,
        split_digest=SPLIT_DIGEST,
        golden_sets=ONE_SET,
        prompt_routes=prompt_routes,
    )


def test_a_hybrid_report_whose_prompt_routes_are_prod_s_matches() -> None:
    assert hybrid_problems(hybrid_report(), {"card.select": SELECT_ROUTE}) == []


def test_a_report_with_every_card_prompt_on_a_route_of_its_own_matches_without_the_class_model() -> None:
    """No call went to the class's route, so its model is not among the ones that answered."""
    routes = {"card.select": SELECT_ROUTE, "card.markup": SELECT_ROUTE}

    assert hybrid_problems(hybrid_report(routes, answered_by=[SELECT_MODEL]), routes) == []


@pytest.mark.parametrize(
    ("field", "value"),
    [("model_id", "claude-model-other"), ("effort", "medium"), ("max_tokens", 8192), ("temperature", 0.5)],
)
def test_a_hybrid_report_of_another_prompt_route_does_not_match_naming_the_prompt_and_field(
    field: str, value: Any
) -> None:
    problems = hybrid_problems(hybrid_report(), {"card.select": SELECT_ROUTE | {field: value}})

    assert any(f"prompt_routes.card.select.{field}" in problem for problem in problems), problems


@pytest.mark.parametrize("prompt_id", ["card.select", "card.markup", "model.repair"])
def test_a_prompt_route_in_the_report_alone_or_in_prod_alone_does_not_match(prompt_id: str) -> None:
    """Both directions, with one model everywhere, so answered_by cannot be what refuses it."""
    same_model = SELECT_ROUTE | {"model_id": MODEL}
    routes = {prompt_id: same_model}

    in_report = hybrid_problems(hybrid_report(routes, answered_by=[MODEL]), {})
    in_prod = hybrid_problems(hybrid_report({}, answered_by=[MODEL]), routes)

    assert [problem for problem in in_report if f"prompt_routes.{prompt_id}" in problem] == in_report != []
    assert [problem for problem in in_prod if f"prompt_routes.{prompt_id}" in problem] == in_prod != []


def test_a_route_of_its_own_for_a_prompt_the_harness_does_not_run_does_not_match() -> None:
    report = hybrid_report({"card.select": SELECT_ROUTE, "search.expand": SELECT_ROUTE})

    problems = hybrid_problems(report, {"card.select": SELECT_ROUTE})

    assert any("search.expand" in problem for problem in problems), problems


def test_prod_s_route_for_a_prompt_that_is_not_card_selection_s_does_not_touch_the_match() -> None:
    routes = {"card.select": SELECT_ROUTE, "search.expand": REPAIR_ROUTE}

    assert hybrid_problems(hybrid_report(), routes) == []


@pytest.mark.parametrize(
    "answered_by",
    [[MODEL], [SELECT_MODEL], sorted([MODEL, SELECT_MODEL, OTHER_MODEL])],
    ids=["select-s-model-missing", "markup-s-model-missing", "a-third-model"],
)
def test_a_hybrid_report_answered_by_other_models_than_its_routes_does_not_match(
    answered_by: list[str],
) -> None:
    problems = hybrid_problems(hybrid_report(answered_by=answered_by), {"card.select": SELECT_ROUTE})

    assert len(problems) == 1, problems
    assert problems[0].startswith("answered_by")


def test_the_repair_s_own_model_may_answer_only_when_the_report_shows_a_repair_sent_there() -> None:
    """card.markup's repair goes on model.repair's route; card.select's follows card.select (v1-e09-t16)."""
    routes = {"card.select": SELECT_ROUTE, "model.repair": REPAIR_ROUTE}
    three = sorted([MODEL, SELECT_MODEL, REPAIR_MODEL])

    def problems(*repaired: str, answered_by: list[str] = three) -> list[str]:
        return hybrid_problems(hybrid_report(routes, answered_by=answered_by, repaired=repaired), routes)

    assert problems("card.markup") == []
    assert [problem.split(" ")[0] for problem in problems("card.select")] == ["answered_by"]
    assert [problem.split(" ")[0] for problem in problems()] == ["answered_by"]
    assert problems(answered_by=sorted([MODEL, SELECT_MODEL])) == []


MARKUP_MODEL = "claude-model-markup"
MARK_AGAIN = ("card.mark_again", "1.0.0")


def second_question_problems(
    class_model: str,
    own_routes: tuple[str, ...],
    answered_by: list[str],
    *,
    asked: bool,
    repaired: bool = False,
) -> list[str]:
    """What the gate says of a report whose card prompts in `own_routes` have routes of their own, `asked`
    when `card.mark_again` is pinned and recorded, `repaired` when its answer needed one."""
    routes = {"card.select": SELECT_ROUTE, "card.markup": SELECT_ROUTE | {"model_id": MARKUP_MODEL}}
    prod = {prompt_id: routes[prompt_id] for prompt_id in own_routes}
    if repaired:
        prod["model.repair"] = REPAIR_ROUTE
    lock = DIGESTS | {MARK_AGAIN: "4" * 64}
    report = hybrid_report(
        prod, answered_by=answered_by, repaired=(MARK_AGAIN[0],) if repaired else (), model=class_model
    )
    if asked:
        prompt_id, version = MARK_AGAIN
        report["prompts"].append(
            {"prompt_id": prompt_id, "version": version, "body_sha256": lock[MARK_AGAIN]}
        )
    return ce.match_problems(
        report,
        pins=PINS | dict([MARK_AGAIN]) if asked else PINS,
        lock=lock,
        route=ROUTE | {"model_id": class_model},
        split_digest=SPLIT_DIGEST,
        golden_sets=ONE_SET,
        prompt_routes=prod,
    )


@pytest.mark.parametrize(
    ("class_model", "own_routes", "asked"),
    [
        (MODEL, ("card.select", "card.markup"), False),
        (MODEL, ("card.select", "card.markup"), True),
        (SELECT_MODEL, ("card.markup",), True),
    ],
    ids=["no-second-question", "second-question-goes-where-markup-goes", "class-on-the-select-model"],
)
def test_the_second_question_is_expected_from_card_markup_s_route(
    class_model: str, own_routes: tuple[str, ...], asked: bool
) -> None:
    """v1-e09-t63's three cases. `card.mark_again` may have no route of its own, so the class's model never
    answers it when `card.markup` has one."""
    assert second_question_problems(class_model, own_routes, [MARKUP_MODEL, SELECT_MODEL], asked=asked) == []


@pytest.mark.parametrize(
    ("stranger", "repaired"),
    [(MODEL, False), (OTHER_MODEL, False), (REPAIR_MODEL, True)],
    ids=["the-class-s-model", "a-model-no-route-names", "the-repair-s-own-model"],
)
def test_a_second_question_any_other_model_answered_is_refused(stranger: str, repaired: bool) -> None:
    """Its repair follows `card.markup`'s route too, so `model.repair`'s own route takes none of it."""
    [problem] = second_question_problems(
        MODEL,
        ("card.select", "card.markup"),
        sorted([MARKUP_MODEL, SELECT_MODEL, stranger]),
        asked=True,
        repaired=repaired,
    )

    assert problem.startswith("answered_by")
    assert stranger in problem


def test_a_hybrid_recorded_on_another_provider_still_matches() -> None:
    """The PM's ruling Q3 of 2026-12-21: the provider is shown and recorded, never compared."""
    elsewhere = SELECT_ROUTE | {"provider": "claude_platform_aws", "region": "us-east-1"}

    assert hybrid_problems(hybrid_report(), {"card.select": elsewhere}) == []


def test_the_committed_recordings_of_1_2_0_at_high_match_that_hybrid_and_the_medium_one_does_not() -> None:
    """The real reports, against the real lock and prod route, and version 1 of the golden set, which they
    were scored on: v1-e09-t16's and v1-e09-t17's."""
    versions = json.loads((REPO_ROOT / ce.GOLDEN_SETS_FILE).read_text(encoding="utf-8"))["versions"]
    first = ce.GoldenSets(1, {1: versions["1"]["golden_set"]}, {1: versions["1"]["split_digest"]})
    locked = json.loads((REPO_ROOT / ce.LOCK_FILE).read_text(encoding="utf-8"))["prompts"]
    prod = yaml.safe_load((REPO_ROOT / ce.PROD_ROUTING_FILE).read_text(encoding="utf-8"))
    route = {name: prod["routes"]["complex_reasoning"].get(name) for name in ce.ROUTE_FIELDS}
    select = {"model_id": "claude-sonnet-5-5", "max_tokens": 16384, "effort": "high"}
    stem = "card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5"
    tail = "+anthropic.claude-sonnet-4-6"

    def problems(name: str) -> list[str]:
        return ce.match_problems(
            json.loads((REPO_ROOT / REPORTS / f"{name}.json").read_text(encoding="utf-8")),
            pins={"card.select": "1.2.0", "card.markup": "1.1.0", "model.repair": "1.0.0"},
            lock={
                (p, v): entry["body_sha256"]
                for p, versions in locked.items()
                for v, entry in versions.items()
            },
            route=route,
            split_digest=first.split_digests[1],
            golden_sets=first,
            prompt_routes={"card.select": select},
        )

    for suffix in ("", "__sample-1", "__sample-2", "__sample-3"):
        assert problems(f"{stem}@high{tail}{suffix}") == []
    assert [problem.split(" ")[0] for problem in problems(f"{stem}{tail}")] == [
        "prompt_routes.card.select.effort"
    ]


def with_manifest_routes(text: str, prompt_routes: dict[str, dict[str, Any]], *, under: str) -> str:
    """The manifest `text`, recording `prompt_routes` under the class `under`."""
    document = yaml.safe_load(text)
    document["task_classes"][under]["prompt_routes"] = {
        prompt_id: {name: route.get(name) for name in ("provider", "model_id", "max_tokens", "effort")}
        for prompt_id, route in prompt_routes.items()
    }
    return yaml.safe_dump(document)


def hybrid_promotion(
    report: dict[str, Any] | None = None, *, prod: dict[str, Any] | None = None, **files: Any
) -> dict[str, Any]:
    """A head that gives card.select a route of its own in prod, records it and names a hybrid report."""
    return tree_files(
        **{
            ce.PROD_ROUTING_FILE: with_prompt_routes(prod or {"card.select": SELECT_ROUTE}),
            ce.PROMOTED_FILE: with_manifest_routes(
                manifest(report=CANDIDATE), {"card.select": SELECT_ROUTE}, under="complex_reasoning"
            ),
            CANDIDATE: report or hybrid_report(held_out=(0.41, 0.31)),
            **files,
        }
    )


HYBRID_CHANGES = [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE]


def summary_of(result: Any) -> str:
    return " ".join(result.summary.split())


def test_a_promotion_of_a_card_prompt_route_with_its_hybrid_report_passes_naming_the_route() -> None:
    result = gate(hybrid_promotion(), tree_files(), HYBRID_CHANGES)

    assert result.passed, result.summary
    summary = summary_of(result)
    assert f"Candidate: `{CANDIDATE}`, matched." in summary
    assert (
        f"card.select 1.0.0 on its own route (anthropic_api `{SELECT_MODEL}` at max_tokens 4096, effort "
        f"high), card.markup 1.0.0 on `{MODEL}` at max_tokens 4096; main promotes card.select 1.0.0, "
        f"card.markup 1.0.0 on `{MODEL}`"
    ) in summary


def test_a_promotion_of_a_hybrid_that_regresses_fails_on_the_thresholds_not_the_match() -> None:
    result = gate(hybrid_promotion(hybrid_report(held_out=(0.50, 0.25))), tree_files(), HYBRID_CHANGES)

    assert not result.passed
    assert f"Candidate: `{CANDIDATE}`, matched." in summary_of(result)
    assert "underline_recall on held-out (macro) fell from 0.300 to 0.250" in summary_of(result)


def test_a_promotion_of_a_card_prompt_route_naming_a_hybrid_at_another_effort_fails() -> None:
    report = hybrid_report({"card.select": SELECT_ROUTE | {"effort": "medium"}}, held_out=(0.60, 0.60))

    result = gate(hybrid_promotion(report), tree_files(), HYBRID_CHANGES)

    assert not result.passed
    assert "prompt_routes.card.select.effort" in summary_of(result)


def test_an_unmatched_hybrid_promotion_names_the_committed_hybrid_that_would_match() -> None:
    head = hybrid_promotion(invented_report(), **{OTHER_SAMPLE: hybrid_report()})

    result = gate(head, tree_files(), HYBRID_CHANGES)

    assert not result.passed
    assert f"`{OTHER_SAMPLE}` would match" in summary_of(result)


def test_the_other_matching_reports_are_listed_with_pass_or_fail_and_leave_the_verdict_alone() -> None:
    """The PM's ruling Q6 of 2026-12-21: several recordings of one state can differ, so all are shown."""
    good, bad = hybrid_report(held_out=(0.41, 0.31)), hybrid_report(held_out=(0.41, 0.20))

    passing = gate(hybrid_promotion(good, **{OTHER_SAMPLE: bad}), tree_files(), HYBRID_CHANGES)
    failing = gate(hybrid_promotion(bad, **{OTHER_SAMPLE: good}), tree_files(), HYBRID_CHANGES)

    assert passing.passed, passing.summary
    assert f"* `{OTHER_SAMPLE}`: fail (underline_recall on held-out (macro) fell" in summary_of(passing)
    assert not failing.passed
    assert f"* `{OTHER_SAMPLE}`: pass" in summary_of(failing)
    for result in (passing, failing):
        assert f"`{CURRENT}`: " not in result.summary, "a report of another state is not listed"


def test_no_other_matching_report_adds_nothing_and_an_unreadable_one_does_not_change_the_verdict() -> None:
    alone = gate(hybrid_promotion(), tree_files(), HYBRID_CHANGES)
    broken = gate(hybrid_promotion(**{OTHER_SAMPLE: "{not json"}), tree_files(), HYBRID_CHANGES)

    assert "Other committed reports" not in alone.summary
    assert broken.passed, broken.summary
    assert broken.summary == alone.summary


def test_a_provider_other_than_the_recording_s_is_shown_and_does_not_fail_the_promotion() -> None:
    elsewhere = {"card.select": SELECT_ROUTE | {"provider": "claude_platform_aws", "region": "us-east-1"}}
    head = hybrid_promotion(prod=elsewhere)
    head[ce.PROMOTED_FILE] = with_manifest_routes(
        manifest(report=CANDIDATE), elsewhere, under="complex_reasoning"
    )

    result = gate(head, tree_files(), HYBRID_CHANGES)

    assert result.passed, result.summary
    assert (
        "card.select was recorded on anthropic_api and prod sends it to claude_platform_aws: shown, not "
        "compared."
    ) in summary_of(result)


def test_a_provider_moved_between_main_and_the_head_is_named_beside_the_prompt_route() -> None:
    elsewhere = {"card.select": SELECT_ROUTE | {"provider": "claude_platform_aws", "region": "us-east-1"}}

    result = gate(hybrid_promotion(prod=elsewhere), hybrid_promotion(), [ce.PROD_ROUTING_FILE])

    assert "main: the same. Provider: claude_platform_aws; main's: anthropic_api." in summary_of(result)


@pytest.mark.parametrize("prompt_id", ["card.select", "card.markup", "model.repair"])
def test_a_card_prompt_route_the_manifest_does_not_record_fails_the_head(prompt_id: str) -> None:
    routes = {prompt_id: SELECT_ROUTE}
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes(routes)})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert not result.passed
    assert (
        f"{ce.PROD_ROUTING_FILE} gives {prompt_id} a route of its own that config/promoted.yaml does not "
        "record"
    ) in summary_of(result)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("provider", "claude_platform_aws"),
        ("model_id", "claude-model-other"),
        ("max_tokens", 8192),
        ("effort", "medium"),
    ],
)
def test_a_manifest_recording_another_prompt_route_than_prod_s_fails_the_head(field: str, value: Any) -> None:
    head = hybrid_promotion()
    head[ce.PROMOTED_FILE] = with_manifest_routes(
        manifest(report=CANDIDATE),
        {"card.select": SELECT_ROUTE | {field: value}},
        under="complex_reasoning",
    )

    result = gate(head, tree_files(), HYBRID_CHANGES)

    assert not result.passed
    assert f"card.select's own route: config/promoted.yaml records {field} {value!r}" in summary_of(result)


def test_a_recorded_prompt_route_prod_does_not_have_fails_the_head_whatever_the_prompt() -> None:
    text = with_manifest_routes(manifest(), {"search.expand": SELECT_ROUTE}, under="high_volume")

    result = gate(tree_files(**{ce.PROMOTED_FILE: text}), tree_files(), [ce.PROMOTED_FILE])

    assert not result.passed
    assert (
        f"config/promoted.yaml records a route of its own for search.expand, which {ce.PROD_ROUTING_FILE} "
        "does not give it"
    ) in summary_of(result)


def test_a_prompt_route_recorded_under_a_class_that_does_not_pin_the_prompt_fails_the_head() -> None:
    head = hybrid_promotion()
    head[ce.PROMOTED_FILE] = with_manifest_routes(
        manifest(report=CANDIDATE), {"card.select": SELECT_ROUTE}, under="high_volume"
    )

    result = gate(head, tree_files(), HYBRID_CHANGES)

    assert not result.passed
    assert "high_volume records a route of its own for card.select, which it does not pin" in summary_of(
        result
    )


# The command line, over a real git repository ---------------------------------------------------


def git(repository: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repository), *arguments], check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository whose `main` promotes MODEL with its report, and a `head` branch off it."""
    for name in list(os.environ):
        if name.startswith("GIT_"):
            monkeypatch.delenv(name)
    root = tmp_path / "repository"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "gate@example.invalid")
    git(root, "config", "user.name", "Gate test")
    git(root, "config", "commit.gpgsign", "false")
    for path, content in tree_files().items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "main")
    git(root, "switch", "-q", "-c", "head")
    return root


def commit_files(root: Path, files: dict[str, Any]) -> None:
    for path, content in tree_files(**files).items():
        if path in files:
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "head")


def run_gate_command(root: Path, *extra: str) -> tuple[int, str, str]:
    summary = root.parent / "summary.md"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "gate",
            "--repository",
            str(root),
            "--main-ref",
            "main",
            "--head-ref",
            "head",
            "--summary-file",
            str(summary),
            *extra,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return (
        completed.returncode,
        completed.stdout,
        summary.read_text(encoding="utf-8") if summary.exists() else "",
    )


def test_the_gate_command_fails_a_regressing_model_move_and_writes_the_summary(repository: Path) -> None:
    commit_files(
        repository, {**MODEL_MOVE, CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.30, 0.30))}
    )

    status, stdout, summary = run_gate_command(repository, "--labels-json", "null")

    assert status == 1, stdout
    assert "selection_f1" in summary
    assert "selection_f1" in stdout


def test_the_gate_command_passes_a_head_that_changes_nothing_relevant(repository: Path) -> None:
    (repository / "notes.md").write_text("unrelated\n", encoding="utf-8")
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "unrelated")

    status, stdout, summary = run_gate_command(repository, "--labels-json", "[]")

    assert status == 0, stdout
    assert "No prompt or model change" in summary


def test_the_gate_command_reads_labels_from_the_pull_requests_json(repository: Path) -> None:
    loosened = THRESHOLDS.replace("selection_f1: 0.02", "selection_f1: 0.20")
    commit_files(
        repository,
        {**MODEL_MOVE, CANDIDATE: invented_report(model=OTHER_MODEL), ce.THRESHOLDS_FILE: loosened},
    )

    without, _, _ = run_gate_command(repository, "--labels-json", '["promotion"]')
    with_label, stdout, _ = run_gate_command(
        repository, "--labels-json", json.dumps(["promotion", ce.COACH_APPROVED_LABEL])
    )

    assert without == 1
    assert with_label == 0, stdout


def test_the_compare_command_prints_the_table_and_exits_one_on_a_regression(tmp_path: Path) -> None:
    baseline = tmp_path / "baseline.json"
    candidate = tmp_path / "candidate.json"
    rules = tmp_path / "thresholds.yaml"
    baseline.write_text(json.dumps(invented_report()), encoding="utf-8")
    candidate.write_text(json.dumps(invented_report(held_out=(0.30, 0.30))), encoding="utf-8")
    rules.write_text(THRESHOLDS, encoding="utf-8")
    sets = tmp_path / "versions.json"
    sets.write_text(json.dumps(GOLDEN_VERSIONS), encoding="utf-8")

    def run(candidate_path: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "compare",
                "--baseline",
                str(baseline),
                "--candidate",
                str(candidate_path),
                "--thresholds",
                str(rules),
                "--golden-sets",
                str(sets),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    regressing = run(candidate)
    same = run(baseline)

    assert regressing.returncode == 1
    assert "| " in regressing.stdout and "selection_f1" in regressing.stdout
    assert same.returncode == 0


def test_the_script_needs_nothing_but_pyyaml() -> None:
    """The job runs it with `uv run`, which installs only its inline dependencies: no debate_core."""
    text = SCRIPT.read_text(encoding="utf-8")
    header = text.split("# ///", 2)[1].splitlines()[1:]

    assert tomllib.loads("\n".join(line.removeprefix("# ") for line in header)) == {
        "dependencies": ["pyyaml>=6"]
    }
    assert "debate_core" not in text.split('"""', 2)[2]
