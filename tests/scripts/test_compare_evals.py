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
DIGESTS = {
    ("card.select", "1.0.0"): "a" * 64,
    ("card.select", "1.1.0"): "b" * 64,
    ("card.markup", "1.0.0"): "c" * 64,
    ("card.markup", "1.1.0"): "d" * 64,
    ("model.repair", "1.0.0"): "e" * 64,
    ("model.repair", "1.1.0"): "f" * 64,
    ("search.expand", "1.0.0"): "1" * 64,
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
        "Policy": {"selection_f1": 0.32, "underline_recall": 0.31},
        "LD": {"selection_f1": 0.29, "underline_recall": 0.18},
        "PF": {"selection_f1": 0.28, "underline_recall": 0.25},
    }


def test_the_committed_sonnet_baseline_meets_the_committed_floors_and_haiku_does_not() -> None:
    committed = ce.parse_thresholds(
        (REPO_ROOT / "config" / "eval_thresholds.yaml").read_text(encoding="utf-8")
    )
    sonnet = json.loads(
        (
            REPO_ROOT / REPORTS / "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json"
        ).read_text()
    )
    haiku = json.loads(
        (
            REPO_ROOT
            / REPORTS
            / "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json"
        ).read_text()
    )

    assert ce.compare(None, sonnet, committed).passed
    against_haiku = ce.compare(sonnet, haiku, committed)
    assert not against_haiku.passed
    assert sum("floor" in problem for problem in against_haiku.problems) == 6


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


def problems_of(report: dict[str, Any], **route: Any) -> list[str]:
    return ce.match_problems(
        report, pins=PINS, lock=DIGESTS, route={**ROUTE, **route}, split_digest=SPLIT_DIGEST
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
    """A repository's gate inputs: the promoted state on MODEL, its report at CURRENT; `files` override."""
    base: dict[str, Any] = {
        ce.PROMOTED_FILE: manifest(),
        ce.THRESHOLDS_FILE: THRESHOLDS,
        ce.LOCK_FILE: lock(),
        ce.PROD_ROUTING_FILE: routing(),
        ce.SPLIT_FILE: SPLIT_BYTES,
        CURRENT: json.dumps(invented_report()),
    }
    base.update(files)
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

DEV_PROMPT_ROUTES: dict[str, Any] = yaml.safe_load(
    (REPO_ROOT / "config" / "model_routing.dev.yaml").read_text(encoding="utf-8")
)["prompt_routes"]
"""Dev's committed prompt routes: card.select on a route of its own since v1-e09-t12."""
DEV_SELECT = DEV_PROMPT_ROUTES["card.select"]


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
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes(DEV_PROMPT_ROUTES)})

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
    """The guard: only a route the report was not matched against fails it here. (The report's
    answered_by still fails the match: the gate does not yet match a hybrid, v1-e09-t14's Q3 C.)"""
    report = invented_report() | {"prompt_routes": {"card.select": recorded(DEV_SELECT)}}
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes(DEV_PROMPT_ROUTES), CURRENT: report})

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
    head = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes(DEV_PROMPT_ROUTES), CURRENT: report})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE])

    assert not result.passed
    summary = " ".join(result.summary.split())
    assert "gives card.select a route of its own" in summary
    assert "was not matched against it" in summary


def test_a_prompt_route_main_already_has_is_said_to_be_the_same() -> None:
    files = {ce.PROD_ROUTING_FILE: with_prompt_routes(DEV_PROMPT_ROUTES)}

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
    main = tree_files(**{ce.PROD_ROUTING_FILE: with_prompt_routes(DEV_PROMPT_ROUTES)})

    result = gate(tree_files(), main, [ce.PROD_ROUTING_FILE])

    summary = " ".join(result.summary.split())
    assert f"* `card.select`: none, on complex_reasoning's route. main: `{DEV_SELECT['model_id']}`" in summary
    assert "promoted state is unchanged" not in summary


def test_a_prod_file_with_no_prompt_route_at_either_end_has_no_prompt_route_section() -> None:
    head = tree_files(**MODEL_MOVE, **{CANDIDATE: invented_report(model=OTHER_MODEL, held_out=(0.41, 0.31))})

    result = gate(head, tree_files(), [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE])

    assert result.passed, result.summary
    assert "Prompt routes" not in result.summary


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
