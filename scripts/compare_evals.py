#!/usr/bin/env python3
# /// script
# dependencies = ["pyyaml>=6"]
# ///
"""The prompt promotion gate: a candidate's golden evaluation against main's (v1-e09-t04).

    uv run scripts/compare_evals.py compare --baseline <report.json> --candidate <report.json>
    uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD

The golden snapshots and the cassettes stay on the operator's machine, because the repository is
public, so CI can never run the card span harness (v1-e09-t03). The operator replays a candidate
locally and commits its replay report. This script reads committed JSON and YAML only. It needs
PyYAML and nothing of the workspace, so the job installs nothing else.

**compare** prints a Markdown table of a candidate report against a baseline report under
`config/eval_thresholds.yaml` (or `--thresholds`), and exits 1 when any rule fails:
* `unsupported_text_rate` at most the threshold (0), on every split, and no unsupported card;
* refused cards on `all` no more than the baseline's;
* each gated metric (selection F1, underline recall) on the held-out split's macro mean at most
  `max_drop` (2 points) below the baseline's;
* each event's macro on `all` at or above its floor.
Without a baseline (a first promotion), only the absolute rules gate and the table says so.

**gate** is the `prompt-promotion` job (`.github/workflows/prompt-promotion.yml`). It reads the head
and main through git, and the head's changed paths from `git diff main...head`.
* Nothing under `prompts/`, the routing files, `config/promoted.yaml`,
  `config/eval_thresholds.yaml` or the committed reports changed: it passes, saying so.
* The head's `config/promoted.yaml` must agree with the head's prod routing file and lock.
* A task class with no golden evaluation is "gated by name only": each change to its model or pins
  is named in the summary and passes.
* Card selection (`complex_reasoning`'s golden evaluation): when its pins, its prod route, its report
  or the repair prompt differ from main's, the report the head's manifest names must match the head's
  promoted state (:func:`match_problems`). It is then compared with the report main's manifest names,
  read from main, under main's thresholds. A missing or unmatched report fails, naming the harness
  commands that make one. When main has no manifest yet, the absolute rules alone gate.
* A diff that changes `config/eval_thresholds.yaml` and also a card prompt or the card model fails,
  unless the pull request carries the `coach-approved` label, which Charlie applies.
* Prompt routes (v1-e09-t14): a prod routing file's `prompt_routes` give a prompt a route of its own
  (v1-e09-t12), and its repair goes there too (v1-e09-t16). The summary names each, at the head and at
  main, with its provider. One for card.select, card.markup or model.repair fails unless the head's
  manifest records it and the report the manifest names ran that prompt on the same route. A change to
  one also counts as a card change. One for any other prompt is gated by name only.
* A hybrid (v1-e09-t30): a report whose card prompts ran on routes of their own matches when those routes
  are prod's, prompt by prompt, and the models that answered are the ones they name
  (:func:`match_problems`). A provider that differs is shown and does not fail the match.
* The summary lists every other committed report that matches the same promoted state, with pass or fail.
  The verdict is the named report's alone.

Exit status: 0 passed; 1 a rule failed; 2 an input could not be read.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Protocol

import yaml

PROMOTED_FILE: Final = "config/promoted.yaml"
THRESHOLDS_FILE: Final = "config/eval_thresholds.yaml"
LOCK_FILE: Final = "prompts/prompts.lock.json"
PROD_ROUTING_FILE: Final = "config/model_routing.prod.yaml"
SPLIT_FILE: Final = "tests/evals/card_spans/split.json"
REPORTS_DIR: Final = "tests/evals/baselines/card_spans"
RELEVANT_PATHS: Final = (
    "prompts/",
    "config/model_routing.",
    PROMOTED_FILE,
    THRESHOLDS_FILE,
    f"{REPORTS_DIR}/",
)
"""A change under any of these makes the gate look; anything else passes it trivially."""
CARD_PROMPT_PATHS: Final = "prompts/card/"
COACH_APPROVED_LABEL: Final = "coach-approved"
"""The label that lets one diff change thresholds and a card prompt or model; Charlie applies it."""

CARD_CLASS: Final = "complex_reasoning"
CARD_PROMPTS: Final = ("card.select", "card.markup")
REPAIR_PROMPT: Final = "model.repair"
REPORT_FORMAT: Final = "card-span-eval-report/1"
ROUTE_FIELDS: Final = ("model_id", "max_tokens", "temperature", "effort")
"""The route fields a report must match; provider, profile, region, timeout and the route's name do not."""
RECORDED_ROUTE_FIELDS: Final = ("provider", "model_id", "max_tokens", "effort")
"""What config/promoted.yaml records of a prompt's own route, each of which must equal prod's."""
SPLITS: Final = ("all", "dev", "held-out")
AGGREGATES: Final = ("macro", "micro")
METRICS: Final = (
    "selection_precision",
    "selection_recall",
    "selection_f1",
    "underline_precision",
    "underline_recall",
    "read_text_completeness",
)
SHOWN_METRICS: Final = ("selection_f1", "underline_recall", "selection_precision", "underline_precision")
"""Shown for every split, overall and by event, whether gated or not."""
TOLERANCE: Final = 1e-9
"""Float slack: a drop of exactly `max_drop` passes."""

HARNESS_COMMANDS: Final = (
    "uv run scripts/run_card_span_eval.py --split all --model-mode record --max-cost <dollars>",
    "uv run scripts/run_card_span_eval.py --split all",
)
"""How a candidate report is made (docs/runbooks/prompt-promotion.md): record, then replay."""


class InputError(Exception):
    """A gate input that cannot be read: exit 2."""


# --------------------------------------------------------------------------------------------------
# Where the files come from
# --------------------------------------------------------------------------------------------------


class Tree(Protocol):
    """A repository's files at one revision."""

    def read(self, path: str) -> bytes | None:
        """The file's bytes, or None when the revision has no such file."""
        ...

    def names(self, directory: str) -> list[str]:
        """The paths of the files directly in `directory`, sorted."""
        ...


@dataclass(frozen=True)
class FilesInMemory:
    """A tree given as a mapping of path to content."""

    files: Mapping[str, bytes | str]

    def read(self, path: str) -> bytes | None:
        content = self.files.get(path)
        if content is None:
            return None
        return content if isinstance(content, bytes) else content.encode("utf-8")

    def names(self, directory: str) -> list[str]:
        prefix = directory.rstrip("/") + "/"
        return sorted(
            path for path in self.files if path.startswith(prefix) and "/" not in path[len(prefix) :]
        )


@dataclass(frozen=True)
class GitTree:
    """The committed files of `revision` in the repository at `root`."""

    root: Path
    revision: str

    def read(self, path: str) -> bytes | None:
        completed = subprocess.run(
            ["git", "-C", str(self.root), "show", f"{self.revision}:{path}"], capture_output=True, check=False
        )
        return completed.stdout if completed.returncode == 0 else None

    def names(self, directory: str) -> list[str]:
        completed = subprocess.run(
            ["git", "-C", str(self.root), "ls-tree", "--name-only", f"{self.revision}:{directory}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            return []
        return sorted(f"{directory}/{name}" for name in completed.stdout.splitlines() if name)


def changed_paths(root: Path, main_ref: str, head_ref: str) -> list[str]:
    """The paths the head changed since it left main."""
    completed = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", f"{main_ref}...{head_ref}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise InputError(f"git diff {main_ref}...{head_ref} failed: {completed.stderr.strip()}")
    return [line for line in completed.stdout.splitlines() if line]


# --------------------------------------------------------------------------------------------------
# Thresholds
# --------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Thresholds:
    """`config/eval_thresholds.yaml`'s `card_spans` section."""

    unsupported_text_rate: float = 0.0
    refused_may_not_rise: bool = False
    non_regression_split: str = "held-out"
    non_regression_aggregate: str = "macro"
    max_drop: Mapping[str, float] = field(default_factory=dict[str, float])
    floors_split: str = "all"
    floors_aggregate: str = "macro"
    floors: Mapping[str, Mapping[str, float]] = field(default_factory=dict[str, Mapping[str, float]])


def parse_thresholds(text: str, *, source: str = THRESHOLDS_FILE) -> Thresholds:
    """The thresholds in `text`; a `ValueError` naming `source` when they are not valid."""
    try:
        document = yaml.safe_load(text)
        return _thresholds(document)
    except (yaml.YAMLError, ValueError, TypeError, KeyError) as error:
        raise ValueError(f"{source}: {error}") from error


def _thresholds(document: Any) -> Thresholds:
    _keys(document, {"format", "card_spans"}, "the file")
    if document["format"] != 1:
        raise ValueError(f"format {document['format']!r} is not 1")
    spans = document["card_spans"]
    _keys(
        spans,
        {"unsupported_text_rate", "refused_may_not_rise", "non_regression", "event_floors"},
        "card_spans",
    )
    regression = spans["non_regression"]
    _keys(regression, {"split", "aggregate", "max_drop"}, "non_regression")
    floors = spans["event_floors"]
    _keys(floors, {"split", "aggregate", "floors"}, "event_floors")
    rate = _number(spans["unsupported_text_rate"], "unsupported_text_rate")
    if not isinstance(spans["refused_may_not_rise"], bool):
        raise ValueError("refused_may_not_rise must be true or false")
    max_drop = _metric_numbers(regression["max_drop"], "non_regression.max_drop")
    if not isinstance(floors["floors"], dict) or not floors["floors"]:
        raise ValueError("event_floors.floors must map each event to its floors")
    return Thresholds(
        unsupported_text_rate=rate,
        refused_may_not_rise=spans["refused_may_not_rise"],
        non_regression_split=_choice(regression["split"], SPLITS, "non_regression.split"),
        non_regression_aggregate=_choice(regression["aggregate"], AGGREGATES, "non_regression.aggregate"),
        max_drop=max_drop,
        floors_split=_choice(floors["split"], SPLITS, "event_floors.split"),
        floors_aggregate=_choice(floors["aggregate"], AGGREGATES, "event_floors.aggregate"),
        floors={
            str(event): _metric_numbers(values, f"event_floors.floors.{event}")
            for event, values in floors["floors"].items()
        },
    )


def _keys(value: Any, wanted: set[str], where: str) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be a mapping")
    keys = set(value)
    if keys != wanted:
        unknown, missing = sorted(map(str, keys - wanted)), sorted(wanted - keys)
        raise ValueError(f"{where}: unknown keys {unknown}, missing keys {missing}")


def _number(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or value < 0:
        raise ValueError(f"{where} must be a number at least 0, not {value!r}")
    return float(value)


def _choice(value: Any, choices: Sequence[str], where: str) -> str:
    if value not in choices:
        raise ValueError(f"{where} is {value!r}, not one of {', '.join(choices)}")
    return str(value)


def _metric_numbers(value: Any, where: str) -> dict[str, float]:
    if not isinstance(value, dict) or not value:
        raise ValueError(f"{where} must map metrics to numbers")
    unknown = sorted(str(metric) for metric in value if metric not in METRICS)
    if unknown:
        raise ValueError(f"{where}: unknown metrics {unknown}")
    return {str(metric): _number(number, f"{where}.{metric}") for metric, number in value.items()}


# --------------------------------------------------------------------------------------------------
# Comparing two reports
# --------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Row:
    """One line of the table: a value of the baseline and of the candidate, and its rule if gated."""

    metric: str
    split: str
    group: str
    baseline: float | None
    candidate: float | None
    rule: str = ""
    passed: bool | None = None
    """None when the row is shown and not gated."""


@dataclass(frozen=True)
class Comparison:
    """The rows, the failed rules and the notes of one comparison."""

    rows: list[Row] = field(default_factory=list[Row])
    problems: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])

    @property
    def passed(self) -> bool:
        return not self.problems


def _value(report: Mapping[str, Any] | None, *path: str) -> float | None:
    node: Any = report
    for key in path:
        if not isinstance(node, Mapping) or key not in node:
            return None
        node = node[key]  # pyright: ignore[reportUnknownVariableType]
    if isinstance(node, bool) or not isinstance(node, int | float):
        return None
    return float(node)


def _events(report: Mapping[str, Any] | None, split: str) -> list[str]:
    by_event: Any = (((report or {}).get("aggregates") or {}).get(split) or {}).get("by_event") or {}
    return [str(event) for event in by_event]  # pyright: ignore[reportUnknownVariableType]


def compare(
    baseline: Mapping[str, Any] | None, candidate: Mapping[str, Any], thresholds: Thresholds
) -> Comparison:
    """The candidate against the baseline (None for a first promotion) under `thresholds`."""
    gated: list[Row] = []
    problems: list[str] = []
    notes: list[str] = []

    def gate(row: Row, problem: str) -> None:
        gated.append(row)
        if row.passed is False:
            problems.append(problem)

    # Unsupported text: the absolute rule, on the run and every split.
    limit = thresholds.unsupported_text_rate
    rate = _value(candidate, "unsupported_text_rate")
    gate(
        Row(
            "unsupported_text_rate",
            "all",
            "overall",
            _value(baseline, "unsupported_text_rate"),
            rate,
            f"<= {limit:g}",
            rate is not None and rate <= limit + TOLERANCE,
        ),
        f"unsupported_text_rate is {rate}, above {limit:g}: the candidate quotes text its snapshot "
        "does not hold",
    )
    cards = _value(candidate, "unsupported", "cards")
    gate(
        Row(
            "unsupported cards (run)",
            "all",
            "overall",
            _value(baseline, "unsupported", "cards"),
            cards,
            "= 0",
            cards == 0,
        ),
        f"{cards} unsupported cards: every card must quote only its snapshot's text",
    )
    for split in SPLITS:
        count = _value(candidate, "aggregates", split, "overall", "unsupported")
        gate(
            Row(
                "unsupported cards",
                split,
                "overall",
                _value(baseline, "aggregates", split, "overall", "unsupported"),
                count,
                "= 0",
                count == 0,
            ),
            f"{count} unsupported cards on {split}: every card must quote only its snapshot's text",
        )

    # Refusals on all: relative.
    if thresholds.refused_may_not_rise:
        refused = _value(candidate, "aggregates", "all", "overall", "refused")
        if baseline is None:
            gated.append(Row("refused cards", "all", "overall", None, refused, "no baseline"))
        else:
            before = _value(baseline, "aggregates", "all", "overall", "refused")
            passed = refused is not None and before is not None and refused <= before
            gate(
                Row("refused cards", "all", "overall", before, refused, "may not rise", passed),
                f"refused cards on all rose from {before:g} to {refused:g}",
            )

    # The 2-point rule: relative, on the held-out split's macro mean.
    split, kind = thresholds.non_regression_split, thresholds.non_regression_aggregate
    for metric, drop in thresholds.max_drop.items():
        now = _value(candidate, "aggregates", split, "overall", kind, metric)
        if baseline is None:
            gated.append(Row(metric, split, "overall", None, now, "no baseline"))
            continue
        before = _value(baseline, "aggregates", split, "overall", kind, metric)
        passed = now is not None and before is not None and before - now <= drop + TOLERANCE
        gate(
            Row(metric, split, "overall", before, now, f"drop <= {drop:.3f} ({kind})", passed),
            f"{metric} on {split} ({kind}) fell from {_shown(before)} to {_shown(now)}, "
            f"more than {drop:.3f} below the baseline",
        )
    if baseline is None:
        notes.append(
            "There is no baseline on main, so the relative rules (the drop on "
            f"{split} and refusals) were not applied; the absolute rules gated this candidate."
        )

    # Event floors: absolute, on all.
    split, kind = thresholds.floors_split, thresholds.floors_aggregate
    for event, floors in thresholds.floors.items():
        for metric, floor in floors.items():
            now = _value(candidate, "aggregates", split, "by_event", event, kind, metric)
            before = _value(baseline, "aggregates", split, "by_event", event, kind, metric)
            passed = now is not None and now >= floor - TOLERANCE
            gate(
                Row(metric, split, event, before, now, f"floor {floor:.2f} ({kind})", passed),
                f"{event}'s {metric} on {split} ({kind}) is {_shown(now)}, under its floor of {floor:.2f}",
            )

    shown: list[Row] = []
    for split in SPLITS:
        for group in ("overall", *_events(candidate, split)):
            prefix = (
                ("aggregates", split, "overall")
                if group == "overall"
                else ("aggregates", split, "by_event", group)
            )
            for metric in SHOWN_METRICS:
                shown.append(
                    Row(
                        metric,
                        split,
                        group,
                        _value(baseline, *prefix, "macro", metric),
                        _value(candidate, *prefix, "macro", metric),
                    )
                )
        prefix = ("aggregates", split, "overall")
        shown.append(
            Row(
                "read_text_completeness (pooled)",
                split,
                "overall",
                _value(baseline, *prefix, "micro", "read_text_completeness"),
                _value(candidate, *prefix, "micro", "read_text_completeness"),
            )
        )
    return Comparison(rows=gated + shown, problems=problems, notes=notes)


def _shown(value: float | None) -> str:
    return "missing" if value is None else f"{value:.3f}"


def _cell(row: Row, value: float | None, *, absent: str) -> str:
    if value is None:
        return absent
    return f"{value:g}" if _counts(row) else f"{value:.3f}"


def _counts(row: Row) -> bool:
    return row.metric.endswith(("cards", "cards (run)"))


def _change(row: Row) -> str:
    if row.baseline is None or row.candidate is None:
        return ""
    change = row.candidate - row.baseline
    return f"{change:+g}" if _counts(row) else f"{change:+.3f}"


def render_comparison(comparison: Comparison) -> str:
    """The comparison as Markdown: the gated rules, then every metric shown, then the notes."""
    verdict = {True: "pass", False: "**FAIL**", None: ""}
    gated = [row for row in comparison.rows if row.rule]
    shown = [row for row in comparison.rows if not row.rule]
    lines = [
        "#### Gated rules",
        "",
        "| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |",
        "|---|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {row.metric} | {row.split} | {row.group} | {_cell(row, row.baseline, absent='-')} "
        f"| {_cell(row, row.candidate, absent='missing')} | {_change(row)} | {row.rule} "
        f"| {verdict[row.passed]} |"
        for row in gated
    ]
    lines += [
        "",
        "#### Shown, not gated (macro unless marked)",
        "",
        "| Metric | Split | Group | Baseline | Candidate | Change |",
        "|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {row.metric} | {row.split} | {row.group} | {_cell(row, row.baseline, absent='-')} "
        f"| {_cell(row, row.candidate, absent='missing')} | {_change(row)} |"
        for row in shown
    ]
    if comparison.notes:
        lines += ["", *comparison.notes]
    if comparison.problems:
        lines += ["", "Failed:", *(f"* {problem}" for problem in comparison.problems)]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------------
# Which report measures the promoted state
# --------------------------------------------------------------------------------------------------


def match_problems(
    report: Mapping[str, Any],
    *,
    pins: Mapping[str, str],
    lock: Mapping[tuple[str, str], str],
    route: Mapping[str, Any],
    split_digest: str,
    prompt_routes: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[str]:
    """Every way `report` fails to measure the promoted state; empty when it matches.

    `pins` is the card class's pinned versions, `lock` each released version's body digest, `route`
    prod's complex_reasoning fields, `split_digest` the SHA-256 of `split.json`, and `prompt_routes`
    prod's routes of single prompts (none by default). The route's name, provider, profile and region
    are ignored, so a recording on another route with the same model matches.

    A card prompt's own route must be in both the report and prod or in neither, with the same
    ROUTE_FIELDS (v1-e09-t30). The models that answered must then be the ones those routes name.
    """
    own_routes = {
        prompt_id: prod_route
        for prompt_id, prod_route in (prompt_routes or {}).items()
        if prompt_id in (*CARD_PROMPTS, REPAIR_PROMPT)
    }
    problems: list[str] = []
    run = report.get("run") or {}
    if report.get("format") != REPORT_FORMAT:
        problems.append(f"format is {report.get('format')!r}, not {REPORT_FORMAT}")
    if run.get("mode") != "replay":
        problems.append(f"run.mode is {run.get('mode')!r}: the report of record is a replay")
    if run.get("split") != "all":
        problems.append(f"run.split is {run.get('split')!r}: the gate needs a report of split all")
    if run.get("split_digest") != split_digest:
        problems.append(f"run.split_digest is {run.get('split_digest')!r}, not split.json's {split_digest}")
    prompts: dict[str, Mapping[str, Any]] = {}
    for prompt in report.get("prompts") or []:
        prompts[str(prompt.get("prompt_id"))] = prompt
    for prompt_id in sorted(prompts.keys() - {*CARD_PROMPTS, REPAIR_PROMPT}):
        problems.append(f"the report records {prompt_id}, which is not a card selection prompt")
    for prompt_id in (*CARD_PROMPTS, REPAIR_PROMPT):
        prompt = prompts.get(prompt_id)
        if prompt is None:
            if prompt_id != REPAIR_PROMPT:
                problems.append(f"the report does not record {prompt_id}")
            continue
        wanted = pins.get(prompt_id)
        version = prompt.get("version")
        if version != wanted:
            problems.append(f"{prompt_id} is {version} in the report; the head promotes {wanted}")
            continue
        digest = lock.get((prompt_id, str(version)))
        if prompt.get("body_sha256") != digest:
            problems.append(
                f"{prompt_id} {version}'s body_sha256 in the report is {prompt.get('body_sha256')}; "
                f"prompts.lock.json holds {digest}"
            )
    recorded = report.get("route") or {}
    for name in ROUTE_FIELDS:
        if recorded.get(name) != route.get(name):
            problems.append(
                f"route.{name} is {recorded.get(name)!r}; prod routes {CARD_CLASS} at {route.get(name)!r}"
            )
    problems.extend(_prompt_route_problems(report.get("prompt_routes") or {}, own_routes))
    problems.extend(_answered_by_problems(report, route=route, own_routes=own_routes))
    return problems


def _prompt_route_problems(
    recorded: Mapping[str, Mapping[str, Any]], own_routes: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    """Each prompt whose own route differs between the report and prod, whichever of them has one."""
    problems: list[str] = []
    for prompt_id in sorted(recorded.keys() | own_routes.keys()):
        in_report, in_prod = recorded.get(prompt_id), own_routes.get(prompt_id)
        if prompt_id not in (*CARD_PROMPTS, REPAIR_PROMPT):
            problems.append(f"the report routes {prompt_id}, which is not a card selection prompt")
        elif in_report is None:
            problems.append(
                f"prompt_routes.{prompt_id} is not in the report; prod gives {prompt_id} a route of its own"
            )
        elif in_prod is None:
            problems.append(
                f"prompt_routes.{prompt_id} is in the report; prod gives {prompt_id} no route of its own"
            )
        else:
            problems.extend(
                f"prompt_routes.{prompt_id}.{name} is {in_report.get(name)!r}; prod routes {prompt_id} at "
                f"{in_prod.get(name)!r}"
                for name in ROUTE_FIELDS
                if in_report.get(name) != in_prod.get(name)
            )
    return problems


def _answered_by_problems(
    report: Mapping[str, Any], *, route: Mapping[str, Any], own_routes: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    """Whether the models that answered are the ones the promoted routes send the report's calls to.

    Every card prompt's model must have answered. `model.repair`'s own route takes the repairs of the
    prompts without a route of their own (v1-e09-t16), so its model may have answered only when the
    report shows such a repair (`run.repair_schemas`). With no prompt route that is the class's model
    alone.
    """
    answered = report.get("answered_by")
    models = {str(own_routes.get(prompt_id, route).get("model_id")) for prompt_id in CARD_PROMPTS}
    repaired = (report.get("run") or {}).get("repair_schemas") or {}
    allowed = set(models)
    if REPAIR_PROMPT in own_routes and any(
        prompt_id in repaired and prompt_id not in own_routes for prompt_id in CARD_PROMPTS
    ):
        allowed.add(str(own_routes[REPAIR_PROMPT].get("model_id")))
    if isinstance(answered, list) and any(answered == sorted(wanted) for wanted in (models, allowed)):
        return []
    if not own_routes:
        return [f"answered_by is {answered!r}, not [{route.get('model_id')!r}] alone"]
    return [
        f"answered_by is {answered!r}; the promoted routes send the report's calls to {sorted(allowed)!r}"
    ]


# --------------------------------------------------------------------------------------------------
# The gate
# --------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class GateResult:
    """The job's verdict and its summary in Markdown."""

    passed: bool
    summary: str


@dataclass(frozen=True)
class _State:
    """One revision's promoted state, as the gate reads it."""

    manifest: Mapping[str, Any] | None
    routes: Mapping[str, Any]
    lock: Mapping[tuple[str, str], str]
    thresholds_text: str | None
    prompt_routes: Mapping[str, Any] = field(default_factory=dict[str, Any])

    def card(self) -> Mapping[str, Any]:
        return ((self.manifest or {}).get("task_classes") or {}).get(CARD_CLASS) or {}

    def pins(self, task_class: str) -> dict[str, str]:
        promoted = ((self.manifest or {}).get("task_classes") or {}).get(task_class) or {}
        return {str(key): str(value) for key, value in (promoted.get("prompts") or {}).items()}

    def route(self, task_class: str) -> dict[str, Any]:
        route = self.routes.get(task_class) or {}
        return {name: route.get(name) for name in ROUTE_FIELDS}

    def report_path(self) -> str | None:
        evaluation = self.card().get("golden_evaluation") or {}
        report = evaluation.get("report")
        return str(report) if report else None

    def prompt_route(self, prompt_id: str) -> dict[str, Any] | None:
        """`prompt_id`'s own route in prod's routing file, as ROUTE_FIELDS; None when it has none."""
        route = self.prompt_routes.get(prompt_id)
        return None if route is None else {name: route.get(name) for name in ROUTE_FIELDS}

    def provider_of(self, prompt_id: str) -> str | None:
        """The provider of `prompt_id`'s own route in prod's routing file; None when it has no such route."""
        route = self.prompt_routes.get(prompt_id)
        return None if route is None else str(route.get("provider"))

    def recorded_routes(self, task_class: str) -> dict[str, Mapping[str, Any]]:
        """The prompt routes the manifest records under `task_class` (v1-e09-t30)."""
        promoted = ((self.manifest or {}).get("task_classes") or {}).get(task_class) or {}
        return {str(key): value or {} for key, value in (promoted.get("prompt_routes") or {}).items()}

    def class_of(self, prompt_id: str) -> str | None:
        """The class the manifest pins `prompt_id` under, or None."""
        classes = (self.manifest or {}).get("task_classes") or {}
        return next((str(name) for name in classes if prompt_id in self.pins(str(name))), None)


def _text(tree: Tree, path: str) -> str | None:
    content = tree.read(path)
    return None if content is None else content.decode("utf-8")


def _yaml(tree: Tree, path: str, *, required: bool) -> Any:
    text = _text(tree, path)
    if text is None:
        if required:
            raise InputError(f"{path} is missing")
        return None
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise InputError(f"{path} is not valid YAML: {error}") from error


def _json(tree: Tree, path: str) -> Any:
    text = _text(tree, path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise InputError(f"{path} is not valid JSON: {error}") from error


def _state(tree: Tree, *, require_manifest: bool) -> _State:
    manifest = _yaml(tree, PROMOTED_FILE, required=require_manifest)
    routing = _yaml(tree, PROD_ROUTING_FILE, required=True) or {}
    lock_document = _json(tree, LOCK_FILE) or {}
    lock = {
        (str(prompt_id), str(version)): str(entry.get("body_sha256"))
        for prompt_id, versions in (lock_document.get("prompts") or {}).items()
        for version, entry in versions.items()
    }
    return _State(
        manifest=manifest,
        routes=routing.get("routes") or {},
        lock=lock,
        thresholds_text=_text(tree, THRESHOLDS_FILE),
        prompt_routes=routing.get("prompt_routes") or {},
    )


def _consistency(state: _State) -> list[str]:
    """How the head's manifest disagrees with its prod routing file and lock."""
    problems: list[str] = []
    classes = (state.manifest or {}).get("task_classes") or {}
    for task_class in sorted(set(state.routes) | set(classes)):
        promoted, route = classes.get(task_class), state.routes.get(task_class)
        if promoted is None or route is None:
            where = "config/promoted.yaml" if promoted is None else PROD_ROUTING_FILE
            problems.append(f"{task_class} is missing from {where}")
            continue
        if (promoted.get("model_id"), promoted.get("max_tokens")) != (
            route.get("model_id"),
            route.get("max_tokens"),
        ):
            problems.append(
                f"{task_class}: config/promoted.yaml records {promoted.get('model_id')} at max_tokens "
                f"{promoted.get('max_tokens')}, but {PROD_ROUTING_FILE} routes {route.get('model_id')} at "
                f"max_tokens {route.get('max_tokens')}"
            )
        for prompt_id, version in state.pins(task_class).items():
            if (prompt_id, version) not in state.lock:
                problems.append(f"{prompt_id} {version} is promoted but is not a released, locked version")
    problems.extend(_prompt_route_consistency(state, sorted(map(str, classes))))
    return problems


def _prompt_route_consistency(state: _State, classes: Sequence[str]) -> list[str]:
    """How the prompt routes the head's manifest records disagree with its prod routing file's.

    The rule PromotionManifest.consistency_problems holds the committed files to, but for one case: a prod
    route the manifest does not record fails here for a card prompt or its repair, while any other
    prompt's is only named in the summary, as a class with no golden evaluation is.
    """
    problems: list[str] = []
    recorded: set[str] = set()
    for task_class in classes:
        for prompt_id, record in sorted(state.recorded_routes(task_class).items()):
            recorded.add(prompt_id)
            if prompt_id not in state.pins(task_class):
                problems.append(
                    f"{PROMOTED_FILE}: {task_class} records a route of its own for {prompt_id}, which it "
                    "does not pin"
                )
            route = state.prompt_routes.get(prompt_id)
            if route is None:
                problems.append(
                    f"{PROMOTED_FILE} records a route of its own for {prompt_id}, which {PROD_ROUTING_FILE} "
                    "does not give it"
                )
                continue
            problems.extend(
                f"{prompt_id}'s own route: {PROMOTED_FILE} records {name} {record.get(name)!r}, but "
                f"{PROD_ROUTING_FILE} gives {route.get(name)!r}"
                for name in RECORDED_ROUTE_FIELDS
                if record.get(name) != route.get(name)
            )
    problems.extend(
        f"{PROD_ROUTING_FILE} gives {prompt_id} a route of its own that {PROMOTED_FILE} does not record"
        for prompt_id in (*CARD_PROMPTS, REPAIR_PROMPT)
        if prompt_id in state.prompt_routes and prompt_id not in recorded
    )
    return problems


def _named_changes(main: _State, head: _State) -> list[str]:
    """Each change to a class's model or pins, base to head, for every class and prompt the golden
    evaluation does not measure."""
    lines: list[str] = []
    classes = sorted(set(main.routes) | set(head.routes))
    measured = set(CARD_PROMPTS)
    for task_class in classes:
        before, after = main.route(task_class), head.route(task_class)
        if task_class != CARD_CLASS and before != after:
            lines.append(
                f"* `{task_class}` model: {_route_text(before)} → {_route_text(after)}, gated by name only"
            )
        old, new = main.pins(task_class), head.pins(task_class)
        for prompt_id in sorted(set(old) | set(new)):
            if task_class == CARD_CLASS and prompt_id in measured:
                continue
            if main.manifest is not None and old.get(prompt_id) != new.get(prompt_id):
                lines.append(
                    f"* `{prompt_id}` ({task_class}): {old.get(prompt_id, 'not pinned')} → "
                    f"{new.get(prompt_id, 'not pinned')}, gated by name only"
                )
    return lines


def _prompt_route_lines(main: _State, head: _State) -> list[str]:
    """Each prompt prod's routing file gives a route of its own, at the head and at main."""
    lines: list[str] = []
    for prompt_id in sorted(set(head.prompt_routes) | set(main.prompt_routes)):
        at_head, at_main = head.prompt_route(prompt_id), main.prompt_route(prompt_id)
        if at_main is None:
            before = "none"
        elif at_main == at_head:
            before = "the same"
        else:
            before = _prompt_route_text(main, prompt_id, at_main)
        named_only = prompt_id not in (*CARD_PROMPTS, REPAIR_PROMPT) and at_head != at_main
        lines.append(
            f"* `{prompt_id}`: "
            + (
                _prompt_route_text(head, prompt_id, at_head)
                if at_head is not None
                else f"none, on {head.class_of(prompt_id) or 'its class'}'s route"
            )
            + f". main: {before}"
            + (", gated by name only" if named_only else "")
            + "."
            + _provider_text(head.provider_of(prompt_id), main.provider_of(prompt_id))
        )
    return lines


def _provider_text(at_head: str | None, at_main: str | None) -> str:
    """The provider of a prompt's own route, and main's when it differs: shown, never compared."""
    if at_head is None:
        return ""
    moved = f"; main's: {at_main}" if at_main not in (None, at_head) else ""
    return f" Provider: {at_head}{moved}."


def _prompt_route_text(state: _State, prompt_id: str, route: Mapping[str, Any]) -> str:
    text = _route_and_effort(route)
    if prompt_id == REPAIR_PROMPT:
        return f"{text}, for the repair of each prompt without a route of its own"
    task_class = state.class_of(prompt_id)
    replaced = f", in place of {task_class}'s {_route_text(state.route(task_class))}" if task_class else ""
    return f"{text}{replaced}; its repair goes there too"


def _unmatched_prompt_routes(head_tree: Tree, head: _State) -> list[str]:
    """Each card prompt the head's prod file gives a route of its own that its card report did not record."""
    problems: list[str] = []
    path = head.report_path()
    report = (_json(head_tree, path) if path else None) or {}
    recorded_routes = report.get("prompt_routes") or {}
    for prompt_id in (*CARD_PROMPTS, REPAIR_PROMPT):
        route = head.prompt_route(prompt_id)
        if route is None:
            continue
        recorded = recorded_routes.get(prompt_id)
        if recorded is not None and {name: recorded.get(name) for name in ROUTE_FIELDS} == route:
            continue
        records = (
            _route_and_effort(recorded) if recorded is not None else f"no route of its own for {prompt_id}"
        )
        problems.append(
            f"{PROD_ROUTING_FILE} gives {prompt_id} a route of its own (`{route['model_id']}`), and "
            f"`{path}`, the card report {PROMOTED_FILE} names, was not matched against it: it records "
            f"{records}"
        )
    return problems


def _route_text(route: Mapping[str, Any]) -> str:
    if route.get("model_id") is None:
        return "not routed"
    tokens = f" at max_tokens {route['max_tokens']}" if route.get("max_tokens") is not None else ""
    return f"`{route['model_id']}`{tokens}"


def _route_and_effort(route: Mapping[str, Any]) -> str:
    return _route_text(route) + (f", effort {route['effort']}" if route.get("effort") is not None else "")


def _card_prompts_text(state: _State) -> str:
    """The card prompts' pins and where each runs: its own route when prod gives it one, else the class's."""
    pins = state.pins(CARD_CLASS)
    parts: list[str] = []
    for prompt_id in CARD_PROMPTS:
        own = state.prompt_route(prompt_id)
        parts.append(
            f"{prompt_id} {pins.get(prompt_id)}"
            + (f" on its own route ({state.provider_of(prompt_id)} {_route_and_effort(own)})" if own else "")
        )
    text = ", ".join(parts)
    if all(state.prompt_route(prompt_id) for prompt_id in CARD_PROMPTS):
        return text
    return f"{text} on {_route_text(state.route(CARD_CLASS))}"


def run_gate(*, head: Tree, main: Tree, changed_paths: Sequence[str], labels: Collection[str]) -> GateResult:
    """The `prompt-promotion` job: the head's promoted state against main's."""
    relevant = [path for path in changed_paths if path.startswith(RELEVANT_PATHS)]
    if not relevant:
        return GateResult(
            True,
            "### Prompt promotion: pass\n\nNo prompt or model change: the diff from main touches none of "
            + ", ".join(f"`{path}`" for path in RELEVANT_PATHS)
            + ".\n",
        )
    try:
        return _gate(head, main, relevant, set(labels))
    except InputError as error:
        return GateResult(False, f"### Prompt promotion: FAIL\n\nAn input could not be read: {error}\n")


def _gate(head_tree: Tree, main_tree: Tree, relevant: list[str], labels: set[str]) -> GateResult:
    head = _state(head_tree, require_manifest=True)
    main = _state(main_tree, require_manifest=False)
    problems = _consistency(head)
    sections: list[str] = ["Changed paths the gate reads: " + ", ".join(f"`{path}`" for path in relevant)]

    named = _named_changes(main, head)
    if named:
        sections.append("**No golden evaluation:**\n\n" + "\n".join(named))
    prompt_routes = _prompt_route_lines(main, head)
    if prompt_routes:
        sections.append(f"**Prompt routes in `{PROD_ROUTING_FILE}`:**\n\n" + "\n".join(prompt_routes))
    problems.extend(_unmatched_prompt_routes(head_tree, head))

    head_pins, main_pins = head.pins(CARD_CLASS), main.pins(CARD_CLASS)
    card_pins_changed = any(head_pins.get(p) != main_pins.get(p) for p in CARD_PROMPTS)
    card_prompts_changed = card_pins_changed or any(path.startswith(CARD_PROMPT_PATHS) for path in relevant)
    card_model_changed = head.route(CARD_CLASS) != main.route(CARD_CLASS) or any(
        head.prompt_route(p) != main.prompt_route(p) for p in (*CARD_PROMPTS, REPAIR_PROMPT)
    )
    repair_changed = main.manifest is not None and head_pins.get(REPAIR_PROMPT) != main_pins.get(
        REPAIR_PROMPT
    )

    # Thresholds are main's. A diff that changes them beside a card prompt or model needs the label.
    thresholds_changed = main.thresholds_text is not None and head.thresholds_text != main.thresholds_text
    if thresholds_changed and (card_prompts_changed or card_model_changed):
        if COACH_APPROVED_LABEL in labels:
            sections.append(
                f"`{THRESHOLDS_FILE}` and a card prompt or model changed together; the pull request "
                f"carries `{COACH_APPROVED_LABEL}`."
            )
        else:
            problems.append(
                f"this diff changes `{THRESHOLDS_FILE}` and a card prompt or complex_reasoning's model; "
                f"that needs the coach's approval, the `{COACH_APPROVED_LABEL}` label, which Charlie applies"
            )
    elif thresholds_changed:
        sections.append(
            f"`{THRESHOLDS_FILE}` changed; main's thresholds gate this promotion and the head's apply "
            "from the next promotion."
        )
    thresholds_text = main.thresholds_text if main.thresholds_text is not None else head.thresholds_text
    if thresholds_text is None:
        raise InputError(f"{THRESHOLDS_FILE} is missing from main and the head")
    try:
        thresholds = parse_thresholds(thresholds_text)
    except ValueError as error:
        raise InputError(str(error)) from error
    if main.thresholds_text is None:
        sections.append(f"main has no `{THRESHOLDS_FILE}`; the head's thresholds are introduced and used.")
    else:
        sections.append("The thresholds are main's.")

    card_changed = (
        main.manifest is None
        or card_pins_changed
        or card_model_changed
        or repair_changed
        or head.report_path() != main.report_path()
    )
    if not card_changed:
        sections.append("Card selection's promoted state is unchanged: nothing to compare.")
    else:
        sections.append(_card_section(head_tree, main_tree, head, main, thresholds, repair_changed, problems))

    passed = not problems
    lines = [f"### Prompt promotion: {'pass' if passed else 'FAIL'}", ""]
    if problems:
        lines += ["Failed:", *(f"* {problem}" for problem in problems), ""]
    lines += [section + "\n" for section in sections]
    return GateResult(passed, "\n".join(lines))


def _card_section(
    head_tree: Tree,
    main_tree: Tree,
    head: _State,
    main: _State,
    thresholds: Thresholds,
    repair_changed: bool,
    problems: list[str],
) -> str:
    """Match the candidate, compare it with main's baseline, and return the section's Markdown."""
    pins = head.pins(CARD_CLASS)
    route = head.route(CARD_CLASS)
    split = head_tree.read(SPLIT_FILE)
    if split is None:
        raise InputError(f"{SPLIT_FILE} is missing")
    digest = hashlib.sha256(split).hexdigest()
    commands = (
        "Make one with `"
        + "`, then `".join(HARNESS_COMMANDS)
        + "`, and commit the replay's report (docs/runbooks/prompt-promotion.md)."
    )
    path = head.report_path()
    lines = [
        f"**Card selection** (complex_reasoning): {_card_prompts_text(head)}; main promotes "
        + (_card_prompts_text(main) if main.manifest is not None else "nothing yet")
        + "."
    ]

    def mismatches_of(report: Mapping[str, Any]) -> list[str]:
        return match_problems(
            report,
            pins=pins,
            lock=head.lock,
            route=route,
            split_digest=digest,
            prompt_routes=head.prompt_routes,
        )

    candidate = _json(head_tree, path) if path else None
    if candidate is None:
        problems.append(
            f"no committed replay report measures the promoted card selection: `{path}` is missing. "
            + commands
        )
        return "\n".join(lines)
    mismatches = mismatches_of(candidate)
    others = _other_matching_reports(head_tree, path, mismatches_of)
    if mismatches:
        hint = f" `{'`, `'.join(others)}` would match; name it in {PROMOTED_FILE}." if others else ""
        problems.append(
            f"`{path}` does not measure the promoted card selection: "
            + "; ".join(mismatches)
            + f".{hint} {commands}"
        )
        return "\n".join(lines)
    lines.append(f"Candidate: `{path}`, matched.")
    lines += _provider_notes(candidate, head)
    if not _records_repair(candidate):
        if repair_changed:
            problems.append(
                f"{REPAIR_PROMPT} changed ({main.pins(CARD_CLASS).get(REPAIR_PROMPT)} → "
                f"{pins.get(REPAIR_PROMPT)}) "
                f"and `{path}` does not record it, so it cannot show the change. {commands}"
            )
            return "\n".join(lines)
        lines.append(f"{REPAIR_PROMPT} is unchecked for this report: it does not record the repair prompt.")

    if main.manifest is None:
        lines.append(
            "main has no promoted state (no config/promoted.yaml): this promotion sets the baseline."
        )
        baseline = None
    else:
        baseline_path = main.report_path()
        baseline = _json(main_tree, baseline_path) if baseline_path else None
        if baseline is None:
            problems.append(f"main's baseline report `{baseline_path}` cannot be read from main")
            return "\n".join(lines)
        if (baseline.get("run") or {}).get("split_digest") != digest:
            problems.append(
                f"the candidate is measured on another split file than main's baseline `{baseline_path}`; "
                "replay the baseline on this split first"
            )
            return "\n".join(lines)
        lines.append(f"Baseline: `{baseline_path}`, read from main.")
    comparison = compare(baseline, candidate, thresholds)
    problems.extend(comparison.problems)
    lines.append("")
    lines.append(render_comparison(comparison))
    if others:
        lines.append(
            f"Other committed reports that match the promoted state, under the same rules (the verdict is "
            f"`{path}`'s alone):\n"
        )
        for other, report in others.items():
            failed = compare(baseline, report, thresholds).problems
            if repair_changed and not _records_repair(report):
                failed = [f"it does not record {REPAIR_PROMPT}, which changed", *failed]
            lines.append(f"* `{other}`: " + (f"fail ({'; '.join(failed)})" if failed else "pass"))
    return "\n".join(lines)


def _records_repair(report: Mapping[str, Any]) -> bool:
    return any(prompt.get("prompt_id") == REPAIR_PROMPT for prompt in report.get("prompts") or [])


def _other_matching_reports(
    tree: Tree, named: str | None, mismatches_of: Callable[[Mapping[str, Any]], list[str]]
) -> dict[str, Mapping[str, Any]]:
    """Each committed report but the named one that measures the promoted state. One that cannot be read
    is left out: it is not the candidate, so it decides nothing."""
    matching: dict[str, Mapping[str, Any]] = {}
    for path in tree.names(REPORTS_DIR):
        if not path.endswith(".json") or path == named:
            continue
        try:
            report = _json(tree, path)
        except InputError:
            continue
        if isinstance(report, Mapping) and not mismatches_of(report):
            matching[path] = report
    return matching


def _provider_notes(report: Mapping[str, Any], head: _State) -> list[str]:
    """Each card prompt recorded on another provider than prod's route for it: shown, never compared."""
    recorded = report.get("prompt_routes") or {}
    return [
        f"{prompt_id} was recorded on {recorded[prompt_id].get('provider')} and prod sends it to "
        f"{head.provider_of(prompt_id)}: shown, not compared."
        for prompt_id in (*CARD_PROMPTS, REPAIR_PROMPT)
        if prompt_id in recorded
        and head.provider_of(prompt_id) not in (None, recorded[prompt_id].get("provider"))
    ]


# --------------------------------------------------------------------------------------------------
# The command line
# --------------------------------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    compare_command = commands.add_parser("compare", help="a candidate report against a baseline report")
    compare_command.add_argument("--baseline", type=Path, required=True)
    compare_command.add_argument("--candidate", type=Path, required=True)
    compare_command.add_argument("--thresholds", type=Path, default=Path(THRESHOLDS_FILE))
    gate_command = commands.add_parser("gate", help="the prompt-promotion job")
    gate_command.add_argument("--repository", type=Path, default=Path())
    gate_command.add_argument("--main-ref", required=True)
    gate_command.add_argument("--head-ref", default="HEAD")
    gate_command.add_argument(
        "--labels-json", default="[]", help="the pull request's label names as JSON; null on a dispatch"
    )
    gate_command.add_argument(
        "--summary-file", type=Path, help="where to append the summary (the job summary)"
    )
    return parser


def _labels(text: str) -> list[str]:
    try:
        labels = json.loads(text) if text.strip() else None
    except json.JSONDecodeError as error:
        raise InputError(f"--labels-json is not JSON: {error}") from error
    if labels is None:
        return []
    if not isinstance(labels, list):
        raise InputError("--labels-json must be a JSON list of label names")
    return [str(label) for label in labels]  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]


def _append(path: Path | None, text: str) -> None:
    if path is not None:
        with path.open("a", encoding="utf-8") as summary:
            summary.write(text)


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "compare":
            comparison = _compare_files(arguments.baseline, arguments.candidate, arguments.thresholds)
            print(render_comparison(comparison), end="")
            return 0 if comparison.passed else 1
        root = arguments.repository.resolve()
        result = run_gate(
            head=GitTree(root, arguments.head_ref),
            main=GitTree(root, arguments.main_ref),
            changed_paths=changed_paths(root, arguments.main_ref, arguments.head_ref),
            labels=_labels(arguments.labels_json),
        )
    except InputError as error:
        print(f"compare_evals: {error}", file=sys.stderr)
        return 2
    print(result.summary, end="")
    _append(arguments.summary_file, result.summary)
    return 0 if result.passed else 1


def _compare_files(baseline: Path, candidate: Path, thresholds: Path) -> Comparison:
    def load(path: Path) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise InputError(f"{path}: {error}") from error

    try:
        rules = parse_thresholds(thresholds.read_text(encoding="utf-8"), source=str(thresholds))
    except (OSError, ValueError) as error:
        raise InputError(str(error)) from error
    return compare(load(baseline), load(candidate), rules)


if __name__ == "__main__":
    sys.exit(main())
