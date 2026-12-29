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

**Long explanations** (v1-e09-t62). A report names the revision of the rule that keeps an answer whose only
fault is a too-long explanation, and counts those answers (`run.long_explanations`; none is a report made
before the rule, whose run repaired them). When the two reports differ in it, or either is not made with this
checkout's revision, the comparison says so and gives both counts. It is a note and fails nothing there; the
gate refuses a report the head names for it, and never main's baseline (v1-e09-t65).

**The golden set's versions** (v1-e09-t37, the PM's rulings of 2026-12-22). A repaired card changes every
score taken from it, so a report names the set it was scored on (`run.golden_set`; none is version 1), and
`tests/evals/card_spans/golden_sets/versions.json` lists each version and which is current.
* No report is compared with one of another version or split, here or in `compare`.
* A candidate must be scored on the head's current version and split file. A missing versions file, a
  current version it does not list or a digest no version has is a refusal, never a pass.
* **A baseline-only promotion** is how main's baseline moves to a new version. The promotion changes the
  report `config/promoted.yaml` names and nothing else of card selection, and the new report must be one of
  exactly what main promotes, over every card, with none refused and no unsupported text. Nothing is
  compared with the old baseline. A card change in the same promotion fails.
* **Floors** (`event_floors`) are of the version they were taken from: `golden_set_version`, none meaning
  version 1. Another version's are shown and never applied, and a card change waits until floors for the
  current version are on main. New floors carry the PM's ruling, by name and date (`ruled`).

**gate** is the `prompt-promotion` job (`.github/workflows/prompt-promotion.yml`). It reads the head
and main through git, and the head's changed paths from `git diff main...head`.
* Nothing under `prompts/`, the routing files, `config/promoted.yaml`,
  `config/eval_thresholds.yaml`, the committed reports, the golden set's versions or its split file
  changed: it passes, saying so.
* The head's `config/promoted.yaml` must agree with the head's prod routing file and lock.
* A task class with no golden evaluation is "gated by name only": each change to its model or pins
  is named in the summary and passes. `model.repair` inside the card class is too.
* **A further step of the card class** (v1-e09-t56): any other prompt pinned under `complex_reasoning` is a
  step of cutting a card, and is never gated by name only. Each report the head names must record it, at its
  pin and its locked body, whether or not the diff touches card selection. Adding, moving or taking out a
  step is a card change. A released prompt that `evaluation_only` lists is not pinned, so it needs no report.
* Card selection (`complex_reasoning`'s golden evaluation): when its pins, its prod route, its report
  or the repair prompt differ from main's, the report the head's manifest names must match the head's
  promoted state (:func:`match_problems`). It is then compared with the report main's manifest names,
  read from main, under main's thresholds. A missing or unmatched report fails, naming the harness
  commands that make one. When main has no manifest yet, the absolute rules alone gate.
* A diff that changes `config/eval_thresholds.yaml` and also a card prompt or the card model fails,
  unless the pull request carries the `coach-approved` label, which Charlie applies.
* Prompt routes (v1-e09-t14): a prod routing file's `prompt_routes` give a prompt a route of its own
  (v1-e09-t12), and its repair goes there too (v1-e09-t16). The summary names each, at the head and at
  main, with its provider. One for a prompt the card class pins fails unless the head's
  manifest records it and the report the manifest names ran that prompt on the same route. A change to
  one also counts as a card change. One for any other prompt is gated by name only.
* A hybrid (v1-e09-t30): a report whose card prompts ran on routes of their own matches when those routes
  are prod's, prompt by prompt, and the models that answered are the ones they name
  (:func:`match_problems`). A provider that differs is shown and does not fail the match.
* A typed version (v1-e09-t34, the PM's rulings of 2026-12-24): `typed_prompts` pins a second card.select
  version, for the cuts whose card type is known, and `golden_evaluation.typed_report` names its report. The
  summary then has a part for the cuts with no type and one for the cuts with a type, each with a report,
  a baseline and a verdict of its own; both must pass. A part whose pin, report, card.markup, repair and
  routes are main's is matched and not compared. A first typed pin is compared with main's untyped report,
  a later one with main's typed report, and one taken out needs no evidence. A typed pin is a card change,
  so it waits until main's baseline is on the head's golden set, and a new set moves both baselines together.
* An untyped pin on a version that reads types needs a report cut without them (`--no-card-types`).
* A type nothing measured (v1-e09-t47, v1-e09-t65): a typed pin is refused when its version guides a card type
  that no scored held-out case of its own report has (:func:`_unmeasured_types`). The head's split file says
  which cases are held-out. The types are read from the version's text (:func:`guided_types`), so a version
  with no file under `prompts/card` is refused. One such case is enough, and the summary prints the counts.
* The whole-sentence step (v1-e09-t47): code grows an underline to its sentence after the model has answered,
  so no pin or route shows it. A named report is refused when its `run.whole_sentences` (none is made without
  the step) is not what prod's profile resolves `models.card_markup_whole_sentences` to.
* The rule for long explanations (v1-e09-t65): a named report is refused when its `run.long_explanations` does
  not name this checkout's revision. No field is no revision.
* Those three are asked of every report the head names, whatever the diff holds, and never of main's baseline.
  The `coach-approved` label clears none of them.
* The summary lists every other committed report that matches the same promoted state, with pass or fail.
  The verdict is the named report's alone.

Exit status: 0 passed; 1 a rule failed; 2 an input could not be read.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any, Final, Protocol

import yaml

PROMOTED_FILE: Final = "config/promoted.yaml"
THRESHOLDS_FILE: Final = "config/eval_thresholds.yaml"
LOCK_FILE: Final = "prompts/prompts.lock.json"
PROD_ROUTING_FILE: Final = "config/model_routing.prod.yaml"
SPLIT_FILE: Final = "tests/evals/card_spans/split.json"
GOLDEN_SETS_FILE: Final = "tests/evals/card_spans/golden_sets/versions.json"
GOLDEN_SETS_FORMAT: Final = "card-span-golden-sets/1"
REPORTS_DIR: Final = "tests/evals/baselines/card_spans"
RELEVANT_PATHS: Final = (
    "prompts/",
    "config/model_routing.",
    PROMOTED_FILE,
    THRESHOLDS_FILE,
    f"{REPORTS_DIR}/",
    GOLDEN_SETS_FILE,
    SPLIT_FILE,
)
"""A change under any of these makes the gate look; anything else passes it trivially."""
CARD_PROMPT_DIR: Final = "prompts/card"
CARD_PROMPT_PATHS: Final = f"{CARD_PROMPT_DIR}/"
COACH_APPROVED_LABEL: Final = "coach-approved"
"""The label that lets one diff change thresholds and a card prompt or model; Charlie applies it."""

CARD_CLASS: Final = "complex_reasoning"
CARD_PROMPTS: Final = ("card.select", "card.markup")
SELECT_PROMPT: Final = "card.select"
CARD_TYPE_FROM_VERSION: Final = "1.4.0"
"""The first card.select version that reads the card's type: the card selector's own constant, held
a second time because this script imports nothing of the workspace; a test ties the two."""
NO_CARD_TYPES: Final = "none"
"""`run.card_types` of a report whose cards were cut with no type by a version that reads one."""
LONG_EXPLANATION_REVISION: Final = "1"
"""The revision of the rule that keeps an answer whose only fault is a long explanation, as this checkout's
cuts run it (v1-e09-t62): the card selector's own constant, held a second time; a test ties the two."""
CARD_TYPES_FILE: Final = "tests/evals/card_spans/card_types.json"
PROD_PROFILE_FILE: Final = "config/profiles/prod.toml"
WHOLE_SENTENCES_SETTING: Final = "card_markup_whole_sentences"
"""The key of prod's `[models]` table that turns the whole-sentence step on (v1-e09-t45)."""
WHOLE_SENTENCES_DEFAULT: Final = False
"""What prod runs when its profile does not name the setting: the settings' own default, held a second time;
a test ties the two."""
REPAIR_PROMPT: Final = "model.repair"
ASKS_AGAIN: Final[Mapping[str, str]] = {
    "card.mark_again": "card.markup",
    "card.select_again": "card.select",
}
"""Each prompt that asks another's request once more, on that prompt's route: the router's own rule
(`ASKS_AGAIN` beside the structured-output guard), held a second time; a test ties the two (v1-e09-t68)."""


def _measured_prompts(pins: Iterable[str]) -> tuple[str, ...]:
    """The prompts a card report has to record, given the ids the card class pins (v1-e09-t56).

    Any pin but `model.repair`'s is a step of cutting a card: production sends it on some card, so a report
    that did not run it measured something else. `card.select` and `card.markup` are always among them."""
    return (*CARD_PROMPTS, *sorted(set(pins) - {*CARD_PROMPTS, REPAIR_PROMPT}))


REPORT_FORMAT: Final = "card-span-eval-report/1"
ROUTE_FIELDS: Final = ("model_id", "max_tokens", "temperature", "effort")
"""The route fields a report must match; provider, profile, region, timeout and the route's name do not."""
REPORTED_ROUTE_FIELDS: Final = (
    "provider",
    "model_id",
    "inference_profile",
    "region",
    "max_tokens",
    "temperature",
    "effort",
)
"""Everything a report records of a route: what a baseline-only promotion holds equal to main's."""
RECORDED_ROUTE_FIELDS: Final = ("provider", "model_id", "max_tokens", "effort")
"""What config/promoted.yaml records of a prompt's own route, each of which must equal prod's."""
DEV: Final = "dev"
HELD_OUT: Final = "held-out"
SPLITS: Final = ("all", DEV, HELD_OUT)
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
# The golden set's versions
# --------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class GoldenSets:
    """`versions.json`: each version of the golden set, its two digests, and which one is current."""

    current: int
    golden_sets: Mapping[int, str]
    split_digests: Mapping[int, str]

    def version_of(self, report: Mapping[str, Any]) -> int | None:
        """The version `report` was scored on: version 1 when it names no set, None when no version has
        the set it names."""
        named = (report.get("run") or {}).get("golden_set")
        if named is None:
            return 1
        return next((version for version, digest in self.golden_sets.items() if digest == named), None)

    def problem_of(self, report: Mapping[str, Any], path: object) -> str | None:
        """Why `report` cannot be placed: a set no version has, or its version's set with another split."""
        run = report.get("run") or {}
        version = self.version_of(report)
        if version is None:
            return (
                f"`{path}` was scored on the golden set {str(run.get('golden_set'))[:12]}, which no "
                f"version in {GOLDEN_SETS_FILE} has"
            )
        if run.get("split_digest") != self.split_digests[version]:
            return f"`{path}` was scored on version {version} of the golden set with another split file"
        return None


def parse_golden_sets(text: str) -> GoldenSets:
    """`versions.json` read strictly; an `InputError` for anything that does not settle which set is which."""

    def refuse(why: str) -> InputError:
        return InputError(f"{GOLDEN_SETS_FILE}: {why}")

    try:
        document = json.loads(text)
    except json.JSONDecodeError as error:
        raise refuse(f"not valid JSON: {error}") from error
    if not isinstance(document, dict) or document.get("format") != GOLDEN_SETS_FORMAT:  # pyright: ignore[reportUnknownMemberType]
        raise refuse(f"its format is not {GOLDEN_SETS_FORMAT}")
    listed: Any = document.get("versions")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    current: Any = document.get("current")  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    if not isinstance(listed, dict) or not listed:
        raise refuse("it lists no version")
    digests: dict[str, dict[int, str]] = {"golden_set": {}, "split_digest": {}}
    for number in range(1, len(listed) + 1):  # pyright: ignore[reportUnknownArgumentType]
        entry: Any = listed.get(str(number))  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        for name, values in digests.items():
            digest = entry.get(name) if isinstance(entry, dict) else None  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            if not isinstance(digest, str) or len(digest) != 64:
                raise refuse(f"version {number} has no {name}")
            values[number] = digest
    if isinstance(current, bool) or current not in digests["golden_set"]:
        raise refuse(f"its current version is version {current}, which it does not list")
    if len(set(digests["golden_set"].values())) != len(listed):  # pyright: ignore[reportUnknownArgumentType]
        raise refuse("two versions have one digest")
    return GoldenSets(int(current), digests["golden_set"], digests["split_digest"])


def _golden_sets(head: Tree, main: Tree) -> GoldenSets:
    """The head's versions, refused unless its split file is the current one's and no version main lists has
    changed (v1-e09-t37, the PM's ruling Q2 A: the gate fails closed)."""
    text = _text(head, GOLDEN_SETS_FILE)
    if text is None:
        raise InputError(f"{GOLDEN_SETS_FILE} is missing")
    sets = parse_golden_sets(text)
    split = head.read(SPLIT_FILE)
    if split is None:
        raise InputError(f"{SPLIT_FILE} is missing")
    if hashlib.sha256(split).hexdigest() != sets.split_digests[sets.current]:
        raise InputError(f"{SPLIT_FILE} is not that of version {sets.current}, current in {GOLDEN_SETS_FILE}")
    at_main = _text(main, GOLDEN_SETS_FILE)
    before = None if at_main is None else parse_golden_sets(at_main)
    for version, digest in (before.golden_sets if before is not None else {}).items():
        assert before is not None
        if (digest, before.split_digests[version]) != (
            sets.golden_sets.get(version),
            sets.split_digests.get(version),
        ):
            raise InputError(
                f"{GOLDEN_SETS_FILE} changes version {version}, which main lists: add a new version"
            )
    return sets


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
    floors_version: int = 1
    """The version of the golden set the floors were taken from; none in the file is version 1."""
    floors_ruled: tuple[str, date] | None = None
    """Who ruled on the floors, and when; none for the floors of 2026-12-03, version 1's."""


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
    _keys(
        floors,
        {"split", "aggregate", "floors"},
        "event_floors",
        optional={"golden_set_version", "ruled"},
    )
    version = floors.get("golden_set_version", 1)
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise ValueError(f"event_floors.golden_set_version must be a version's number, not {version!r}")
    ruled = _ruling(floors["ruled"]) if "ruled" in floors else None
    if version > 1 and ruled is None:
        raise ValueError(
            f"event_floors are for version {version} of the golden set and are not ruled: new floors carry "
            "the PM's ruling, ruled: {by: <who>, date: <YYYY-MM-DD>}"
        )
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
        floors_version=version,
        floors_ruled=ruled,
    )


def _ruling(value: Any) -> tuple[str, date]:
    """`ruled`: who ruled on the floors and the day (v1-e09-t37, the PM's ruling Q8 A)."""
    where = "event_floors.ruled"
    _keys(value, {"by", "date"}, where)
    by, on = value["by"], value["date"]
    if not isinstance(by, str) or not by.strip():
        raise ValueError(f"{where}.by must name who ruled")
    if isinstance(on, str):
        try:
            on = date.fromisoformat(on)
        except ValueError as error:
            raise ValueError(f"{where}.date must be a date, not {on!r}") from error
    if type(on) is not date:
        raise ValueError(f"{where}.date must be a date, not {on!r}")
    return by.strip(), on


def _keys(value: Any, wanted: set[str], where: str, optional: Collection[str] = ()) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be a mapping")
    keys = set(value) - set(optional)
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
    baseline: Mapping[str, Any] | None,
    candidate: Mapping[str, Any],
    thresholds: Thresholds,
    *,
    golden_version: int = 1,
) -> Comparison:
    """The candidate against the baseline (None for a first promotion) under `thresholds`.

    Both were scored on `golden_version`: the caller refuses two versions before it calls this. Floors taken
    from another version are shown and not applied."""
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
    notes += _long_explanation_notes(baseline, candidate)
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
            if thresholds.floors_version != golden_version:
                rule = f"floor {floor:.2f} ({kind}), version {thresholds.floors_version}'s: not applied"
                gated.append(Row(metric, split, event, before, now, rule))
                continue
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


def _explanation_revision(report: Mapping[str, Any]) -> str | None:
    """The revision of the rule for long explanations `report` was made with; None when it names none."""
    named = (report.get("run") or {}).get("long_explanations")
    revision = named.get("rule") if isinstance(named, Mapping) else None  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    return None if revision is None else str(revision)  # pyright: ignore[reportUnknownArgumentType]


def _has_this_rule(report: Mapping[str, Any]) -> bool:
    return _explanation_revision(report) == LONG_EXPLANATION_REVISION


def _long_explanation_notes(baseline: Mapping[str, Any] | None, candidate: Mapping[str, Any]) -> list[str]:
    """What the comparison says of the rule for long explanations, unless every report was made with this
    checkout's revision of it (v1-e09-t62)."""

    def made(report: Mapping[str, Any]) -> str:
        revision = _explanation_revision(report)
        if revision is None:
            return "made without the rule: such answers were repaired"
        kept = report["run"]["long_explanations"].get("shortened")
        return f"made with revision {revision}: {kept} such answers kept"

    reports = {"baseline": baseline, "candidate": candidate}
    present = {name: report for name, report in reports.items() if report is not None}
    if all(_has_this_rule(report) for report in present.values()):
        return []
    differ = len({_explanation_revision(report) for report in present.values()}) > 1
    return [
        "Answers whose only fault is a too-long explanation"
        + (", **which these two reports treat differently**. " if differ else ". ")
        + " ".join(f"The {name} was {made(report)}." for name, report in present.items())
        + f" This checkout's cuts run revision {LONG_EXPLANATION_REVISION} of the rule."
    ]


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
    golden_sets: GoldenSets,
    prompt_routes: Mapping[str, Mapping[str, Any]] | None = None,
    typed: bool = False,
) -> list[str]:
    """Every way `report` fails to measure the promoted state; empty when it matches.

    `pins` is the card class's pinned versions, `lock` each released version's body digest, `route`
    prod's complex_reasoning fields, `split_digest` the SHA-256 of `split.json`, `golden_sets` the head's
    versions of the golden set, whose current one the report must be scored on, and `prompt_routes` prod's
    routes of single prompts (none by default). The route's name, provider, profile and region
    are ignored, so a recording on another route with the same model matches.

    A card prompt's own route must be in both the report and prod or in neither, with the same
    ROUTE_FIELDS (v1-e09-t30). The models that answered must then be the ones those routes name.

    `typed` says which cuts are measured, those with a card type or those without. A card.select version
    that reads the type sends other text for each, so its report must have been cut the same way (v1-e09-t34).
    """
    measured = _measured_prompts(pins)
    own_routes = {
        prompt_id: prod_route
        for prompt_id, prod_route in (prompt_routes or {}).items()
        if prompt_id in (*measured, REPAIR_PROMPT)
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
    version = golden_sets.version_of(report)
    if version != golden_sets.current:
        named = (
            f"version {version}'s"
            if version is not None
            else f"{str(run.get('golden_set'))[:12]}, which no version has"
        )
        problems.append(
            f"run.golden_set is {named}, not version {golden_sets.current}'s, the head's current one"
        )
    prompts: dict[str, Mapping[str, Any]] = {}
    for prompt in report.get("prompts") or []:
        prompts[str(prompt.get("prompt_id"))] = prompt
    for prompt_id in sorted(prompts.keys() - {*measured, REPAIR_PROMPT}):
        problems.append(f"the report records {prompt_id}, which the head does not pin for card selection")
    for prompt_id in (*measured, REPAIR_PROMPT):
        problems.extend(_prompt_problems(prompt_id, prompts.get(prompt_id), pins=pins, lock=lock))
    select = pins.get(SELECT_PROMPT)
    if select is not None and _reads_card_type(select):
        without_types = run.get("card_types") == NO_CARD_TYPES
        if typed and without_types:
            problems.append("it was cut with no card type, so it does not measure the cuts with one")
        elif not typed and not without_types:
            problems.append(
                f"it was cut with each card's type, which card.select {select} reads, so it does not measure "
                "the cuts with none: that report is made with `--no-card-types`"
            )
    recorded = report.get("route") or {}
    for name in ROUTE_FIELDS:
        if recorded.get(name) != route.get(name):
            problems.append(
                f"route.{name} is {recorded.get(name)!r}; prod routes {CARD_CLASS} at {route.get(name)!r}"
            )
    problems.extend(_prompt_route_problems(report.get("prompt_routes") or {}, own_routes, measured))
    problems.extend(_answered_by_problems(report, route=route, own_routes=own_routes, measured=measured))
    return problems


def _prompt_problems(
    prompt_id: str,
    prompt: Mapping[str, Any] | None,
    *,
    pins: Mapping[str, str],
    lock: Mapping[tuple[str, str], str],
) -> list[str]:
    """How `prompt`, what a report records of `prompt_id`, differs from the pin and the locked body."""
    if prompt is None:
        return [] if prompt_id == REPAIR_PROMPT else [f"the report does not record {prompt_id}"]
    wanted, version = pins.get(prompt_id), prompt.get("version")
    if version != wanted:
        return [f"{prompt_id} is {version} in the report; the head promotes {wanted}"]
    digest = lock.get((prompt_id, str(version)))
    if prompt.get("body_sha256") != digest:
        return [
            f"{prompt_id} {version}'s body_sha256 in the report is {prompt.get('body_sha256')}; "
            f"prompts.lock.json holds {digest}"
        ]
    return []


def _reads_card_type(version: str) -> bool:
    def key(text: str) -> tuple[int, ...]:
        return tuple(int(part) for part in text.split(".") if part.isdigit())

    return key(version) >= key(CARD_TYPE_FROM_VERSION)


def _prompt_route_problems(
    recorded: Mapping[str, Mapping[str, Any]],
    own_routes: Mapping[str, Mapping[str, Any]],
    measured: Sequence[str],
) -> list[str]:
    """Each prompt whose own route differs between the report and prod, whichever of them has one."""
    problems: list[str] = []
    for prompt_id in sorted(recorded.keys() | own_routes.keys()):
        in_report, in_prod = recorded.get(prompt_id), own_routes.get(prompt_id)
        if prompt_id not in (*measured, REPAIR_PROMPT):
            problems.append(f"the report routes {prompt_id}, which the head does not pin for card selection")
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
    report: Mapping[str, Any],
    *,
    route: Mapping[str, Any],
    own_routes: Mapping[str, Mapping[str, Any]],
    measured: Sequence[str],
) -> list[str]:
    """Whether the models that answered are the ones the promoted routes send the report's calls to.

    Every card prompt's model must have answered. A second question goes on the route of the prompt whose
    request it asks again, and so does its repair (:data:`ASKS_AGAIN`, v1-e09-t68). `model.repair`'s own
    route takes the repairs of the prompts without a route of their own (v1-e09-t16), so its model may
    have answered only when the report shows such a repair (`run.repair_schemas`). With no prompt route
    that is the class's model alone.
    """
    answered = report.get("answered_by")
    routed_as = {prompt_id: ASKS_AGAIN.get(prompt_id, prompt_id) for prompt_id in measured}
    models = {str(own_routes.get(owner, route).get("model_id")) for owner in routed_as.values()}
    repaired = (report.get("run") or {}).get("repair_schemas") or {}
    allowed = set(models)
    if REPAIR_PROMPT in own_routes and any(
        prompt_id in repaired and owner not in own_routes for prompt_id, owner in routed_as.items()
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
# Which card types a version guides
# --------------------------------------------------------------------------------------------------


class TypesUnreadable(ValueError):
    """A template whose tests of the card's type this script cannot read."""


_TEMPLATE_TAG: Final = re.compile(
    r"\{#.*?#\}|\{%\s*(?P<statement>.*?)\s*%\}|\{\{\s*(?P<expression>.*?)\s*\}\}", re.DOTALL
)
_TYPE_TEST: Final = re.compile(r"card_type\s*(?P<operator>==|\bin\b)\s*(?P<named>[\"'(\[].*)", re.DOTALL)
_UNNAMED_TYPE: Final = "\0"
"""Stands for every type a template does not name: no template can name it."""


def guided_types(text: str) -> frozenset[str]:
    """The card types the prompt file `text` has guidance for: those it sends other text for than for no type.

    The card selector's own `guided_card_types` renders the template to find them. This script imports nothing
    that can, so it reads the template a second time, and a test ties the two. It reads `if`, `elif`, `else`
    and `endif` on `card_type == "..."` and `card_type in (...)`, and raises :class:`TypesUnreadable` for
    any other statement, and for a version that also sends other text for types it does not name."""
    body = text.split("\n---\n", 1)[-1]
    # A dash inside a tag drops the white space beside it.
    body = re.sub(r"\s*(\{[%{#])-", r"\1", body)
    body = re.sub(r"-([%}#]\})\s*", r"\1", body)
    named = {
        name
        for tag in _TEMPLATE_TAG.finditer(body)
        if tag["statement"] and tag["statement"].startswith(("if ", "elif "))
        for name in _types_tested(tag["statement"].partition(" ")[2])
    }
    untyped = _sent(body, None)
    if _sent(body, _UNNAMED_TYPE) != untyped:
        raise TypesUnreadable("it also guides types its text does not name")
    return frozenset(name for name in named if _sent(body, name) != untyped)


def _types_tested(condition: str) -> tuple[str, ...]:
    """The types `condition` is true of."""
    test = _TYPE_TEST.fullmatch(condition.strip())
    try:
        named: Any = ast.literal_eval(test["named"]) if test else None
    except (ValueError, SyntaxError):
        named = None
    if test and test["operator"] == "==" and isinstance(named, str):
        return (named,)
    if test and test["operator"] == "in" and isinstance(named, tuple | list):
        return tuple(str(name) for name in named)  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
    raise TypesUnreadable(f"this check does not read `{condition.strip()}`")


def _sent(body: str, card_type: str | None) -> str:
    """What `body` sends for `card_type`, each expression that reads the type standing with its value."""
    sent: list[str] = []
    branches: list[tuple[bool, bool]] = []  # of each open `if`: whether this branch is taken, or any so far
    end = 0

    def text(until: int) -> None:
        if all(taken for taken, _ in branches):
            sent.append(body[end:until])

    for tag in _TEMPLATE_TAG.finditer(body):
        text(tag.start())
        end = tag.end()
        statement, expression = tag["statement"], tag["expression"]
        if expression is not None:
            if all(taken for taken, _ in branches):
                value = card_type if re.search(r"\bcard_type\b", expression) else None
                sent.append(f"\0{expression}\0{value}\0")
            continue
        if statement is None:
            continue
        word, _, condition = statement.partition(" ")
        if word == "if":
            taken = card_type in _types_tested(condition)
            branches.append((taken, taken))
        elif word in ("elif", "else", "endif") and branches:
            _, before = branches.pop()
            if word != "endif":
                taken = not before and (word == "else" or card_type in _types_tested(condition))
                branches.append((taken, before or taken))
        else:
            raise TypesUnreadable(f"this check does not read `{statement}`")
    text(len(body))
    return "".join(sent)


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

    def measured_prompts(self) -> tuple[str, ...]:
        """The prompts this revision's card report has to record, `model.repair` apart."""
        return _measured_prompts(self.pins(CARD_CLASS))

    def route(self, task_class: str) -> dict[str, Any]:
        route = self.routes.get(task_class) or {}
        return {name: route.get(name) for name in ROUTE_FIELDS}

    def report_path(self) -> str | None:
        evaluation = self.card().get("golden_evaluation") or {}
        report = evaluation.get("report")
        return str(report) if report else None

    def typed_pins(self, task_class: str) -> dict[str, str]:
        """The versions `task_class` pins for the cuts whose card type is known (v1-e09-t34)."""
        promoted = ((self.manifest or {}).get("task_classes") or {}).get(task_class) or {}
        return {str(key): str(value) for key, value in (promoted.get("typed_prompts") or {}).items()}

    def typed_version(self) -> str | None:
        """The card.select version a cut of a known type selects with; None when no typed one is pinned."""
        return self.typed_pins(CARD_CLASS).get(SELECT_PROMPT)

    def typed_report_path(self) -> str | None:
        report = (self.card().get("golden_evaluation") or {}).get("typed_report")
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


def _reported_route(route: Mapping[str, Any] | None) -> dict[str, Any]:
    """`route` as REPORTED_ROUTE_FIELDS."""
    return {name: (route or {}).get(name) for name in REPORTED_ROUTE_FIELDS}


def _card_changes(main: _State, head: _State) -> list[str]:
    """What of card selection differs between main and the head but the report named: its pins and their
    bodies, the repair prompt's among them, and every field of its routes that a report records."""
    old, new = main.pins(CARD_CLASS), head.pins(CARD_CLASS)
    changes: list[str] = []
    for prompt_id in (*_measured_prompts({**old, **new}), REPAIR_PROMPT):
        before, after = old.get(prompt_id), new.get(prompt_id)
        if before != after:
            changes.append(f"{prompt_id} {before} → {after}")
        elif main.lock.get((prompt_id, str(before))) != head.lock.get((prompt_id, str(after))):
            changes.append(f"{prompt_id} {before}'s body")
        if _reported_route(main.prompt_routes.get(prompt_id)) != _reported_route(
            head.prompt_routes.get(prompt_id)
        ):
            changes.append(f"{prompt_id}'s own route")
    before, after = main.typed_version(), head.typed_version()
    if before != after:
        changes.append(f"typed {SELECT_PROMPT} {before or 'none'} → {after or 'none'}")
    elif after and main.lock.get((SELECT_PROMPT, after)) != head.lock.get((SELECT_PROMPT, after)):
        changes.append(f"typed {SELECT_PROMPT} {after}'s body")
    if _reported_route(main.routes.get(CARD_CLASS)) != _reported_route(head.routes.get(CARD_CLASS)):
        changes.append(f"{CARD_CLASS}'s route")
    return changes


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
        problems.extend(_typed_pin_problems(state, task_class, promoted))
    problems.extend(_prompt_route_consistency(state, sorted(map(str, classes))))
    return problems


def _typed_pin_problems(state: _State, task_class: str, promoted: Mapping[str, Any]) -> list[str]:
    """Why `task_class`'s typed pin does not stand: the rules PromotionManifest holds the committed one to."""
    where = f"{PROMOTED_FILE}: {task_class}"
    pins = state.typed_pins(task_class)
    problems: list[str] = []
    for prompt_id, version in sorted(pins.items()):
        if prompt_id not in state.pins(task_class):
            problems.append(f"{where} pins a typed version of {prompt_id}, which it does not pin")
        elif (prompt_id, version) not in state.lock:
            problems.append(f"typed {prompt_id} {version} is promoted but is not a released, locked version")
        elif prompt_id != SELECT_PROMPT or not _reads_card_type(version):
            problems.append(f"{where} pins {prompt_id} {version} as typed, which reads no card type")
    named = (promoted.get("golden_evaluation") or {}).get("typed_report")
    if pins and not named:
        problems.append(f"{where} pins a typed version and its golden_evaluation names no typed_report")
    elif named and not pins:
        problems.append(f"{where}'s golden_evaluation names a typed_report and it pins no typed version")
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
        for prompt_id in (*state.measured_prompts(), REPAIR_PROMPT)
        if prompt_id in state.prompt_routes and prompt_id not in recorded
    )
    return problems


def _named_changes(main: _State, head: _State) -> list[str]:
    """Each change to a class's model or pins, base to head, for every class and prompt the golden
    evaluation does not measure."""
    lines: list[str] = []
    classes = sorted(set(main.routes) | set(head.routes))
    for task_class in classes:
        before, after = main.route(task_class), head.route(task_class)
        if task_class != CARD_CLASS and before != after:
            lines.append(
                f"* `{task_class}` model: {_route_text(before)} → {_route_text(after)}, gated by name only"
            )
        old, new = main.pins(task_class), head.pins(task_class)
        for prompt_id in sorted(set(old) | set(new)):
            if task_class == CARD_CLASS and prompt_id != REPAIR_PROMPT:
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
    measured = {*head.measured_prompts(), *main.measured_prompts(), REPAIR_PROMPT}
    for prompt_id in sorted(set(head.prompt_routes) | set(main.prompt_routes)):
        at_head, at_main = head.prompt_route(prompt_id), main.prompt_route(prompt_id)
        if at_main is None:
            before = "none"
        elif at_main == at_head:
            before = "the same"
        else:
            before = _prompt_route_text(main, prompt_id, at_main)
        named_only = prompt_id not in measured and at_head != at_main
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
    paths = [head.report_path()]
    if head.typed_version() is not None:
        paths.append(head.typed_report_path())
    return [problem for path in paths for problem in _routes_not_recorded(head_tree, head, path)]


def _routes_not_recorded(head_tree: Tree, head: _State, path: str | None) -> list[str]:
    problems: list[str] = []
    report = (_json(head_tree, path) if path else None) or {}
    recorded_routes = report.get("prompt_routes") or {}
    for prompt_id in (*head.measured_prompts(), REPAIR_PROMPT):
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


def _unmeasured_steps(head_tree: Tree, head: _State) -> list[str]:
    """Each further step the head's card class pins that a named report did not run as pinned.

    For a diff that leaves card selection as it is on main, where no report is matched: a step pinned with
    no report behind it is refused there as well (v1-e09-t56)."""
    pins = head.pins(CARD_CLASS)
    paths = [head.report_path(), *([head.typed_report_path()] if head.typed_version() is not None else [])]
    problems: list[str] = []
    for path in paths:
        report = (_json(head_tree, path) if path else None) or {}
        recorded = {str(prompt.get("prompt_id")): prompt for prompt in report.get("prompts") or []}
        for prompt_id in head.measured_prompts()[len(CARD_PROMPTS) :]:
            problems += [
                f"{PROMOTED_FILE} pins {prompt_id}, and `{path}`, the card report it names, does not measure "
                f"it: {problem}"
                for problem in _prompt_problems(prompt_id, recorded.get(prompt_id), pins=pins, lock=head.lock)
            ]
    return problems


def _unmeasured_parts(head_tree: Tree, head: _State) -> list[str]:
    """:func:`_unmeasured` for both pins, where no part of the summary holds either's verdict."""
    return [
        *_unmeasured(head_tree, head, typed=False),
        *(f"Cuts with a type: {problem}" for problem in _unmeasured(head_tree, head, typed=True)),
    ]


def _unmeasured(head_tree: Tree, head: _State, *, typed: bool) -> list[str]:
    """Why the report the head names for one pin did not measure what prod would run (v1-e09-t47, v1-e09-t65).

    Asked of the head's reports whatever changed, because prod's profile, the golden set's types and the rule
    for long explanations can change without them. No label clears a refusal."""
    if typed and head.typed_version() is None:
        return []
    path = head.typed_report_path() if typed else head.report_path()
    problems = _step_problems(head_tree, path) + _explanation_rule_problems(head_tree, path)
    return problems + (_unmeasured_types(head_tree, head) if typed else [])


def prod_whole_sentences(tree: Tree) -> bool:
    """`models.card_markup_whole_sentences` as prod resolves it: its profile's value, or the default."""
    text = _text(tree, PROD_PROFILE_FILE)
    try:
        models: Any = tomllib.loads(text or "").get("models", {})
    except tomllib.TOMLDecodeError as error:
        raise InputError(f"{PROD_PROFILE_FILE} is not valid TOML: {error}") from error
    if not isinstance(models, dict):
        raise InputError(f"{PROD_PROFILE_FILE}: models is not a table")
    value: Any = models.get(WHOLE_SENTENCES_SETTING, WHOLE_SENTENCES_DEFAULT)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    if not isinstance(value, bool):
        raise InputError(
            f"{PROD_PROFILE_FILE}: models.{WHOLE_SENTENCES_SETTING} is {value!r}, not true or false"
        )
    return value


def _step_problems(head_tree: Tree, path: str | None) -> list[str]:
    """Whether the report at `path` was made with the whole-sentence step as prod runs it."""
    in_prod = prod_whole_sentences(head_tree)
    made = _made_with_step((_json(head_tree, path) if path else None) or {})
    if made is in_prod:
        return []
    return [
        f"`{path}` was not made as prod underlines: its run.whole_sentences is {json.dumps(made)}, and "
        f"prod's models.{WHOLE_SENTENCES_SETTING} is {json.dumps(in_prod)} ({PROD_PROFILE_FILE}, or the "
        f"default when it names none). Name a report made {'with' if in_prod else 'without'} the "
        "whole-sentence step"
    ]


def _explanation_rule_problems(head_tree: Tree, path: str | None) -> list[str]:
    """Whether the report at `path` was made with this checkout's rule for long explanations (v1-e09-t65)."""
    if path is None:
        return []  # the manifest names none, which is refused where it is needed
    report = _json(head_tree, path)
    if report is None:
        return [f"`{path}` is missing, so nothing says how it treated long explanations. Commit the report"]
    if _has_this_rule(report):
        return []
    revision = _explanation_revision(report)
    return [
        f"`{path}` was not made with this checkout's rule for long explanations: its run.long_explanations "
        f"names {'no revision' if revision is None else f'revision {revision}'}, and this checkout's is "
        f"revision {LONG_EXPLANATION_REVISION}. What clears this is a report made with this checkout's rule, "
        f"named in {PROMOTED_FILE}"
    ]


def _made_with_step(report: Mapping[str, Any]) -> Any:
    """What a report's run says of the whole-sentence step; one that says nothing was made without it."""
    return (report.get("run") or {}).get("whole_sentences", False)


def _unmeasured_types(head_tree: Tree, head: _State) -> list[str]:
    """The card types the head's typed version guides and its own report has no scored held-out case of."""
    version, path = str(head.typed_version()), head.typed_report_path()
    pin = f"typed {SELECT_PROMPT} {version}"
    text = _select_text(head_tree, version)
    if text is None:
        return [
            f"{pin} has no file under `{CARD_PROMPT_DIR}`, so the card types it guides cannot be read. What "
            "clears this is that version's released file, or a typed pin whose file is there"
        ]
    try:
        guided = guided_types(text)
    except TypesUnreadable as error:
        return [
            f"the card types {pin} guides cannot be listed from its text: {error}. Pin a version that names "
            'each type it guides, in card_type == "..." or card_type in (...)'
        ]
    scored = _scored_types(head_tree, path)
    unmeasured = sorted(name for name in guided if not scored[HELD_OUT][name])
    if not unmeasured:
        return []
    one = len(unmeasured) == 1
    each = "; ".join(
        f"{name} has {'only dev ones' if scored[DEV][name] else 'no scored case at all'}"
        for name in unmeasured
    )
    return [
        f"{pin} guides {', '.join(unmeasured)}, and `{path}`, its own report, has no scored held-out case of "
        f"{'that type' if one else 'those types'}: {each}. What clears this is held-out cases of "
        f"{'that type' if one else 'each of those types'} in the golden set and a new report, or a version "
        f"that does not guide {'it' if one else 'them'}"
    ]


def _select_text(tree: Tree, version: str) -> str | None:
    """The file of card.select at `version`, found by its front matter; None when there is none."""
    for path in tree.names(CARD_PROMPT_DIR):
        text = _text(tree, path) or ""
        try:
            front: Any = yaml.safe_load(text.removeprefix("---\n").split("\n---\n", 1)[0])
        except yaml.YAMLError:
            continue
        if isinstance(front, dict):
            named: tuple[Any, Any] = (front.get("prompt_id"), front.get("version"))  # pyright: ignore[reportUnknownMemberType]
            if named == (SELECT_PROMPT, version):
                return text
    return None


def _scored_types(head_tree: Tree, path: str | None) -> dict[str, Counter[str]]:
    """By split, how many golden cases of each card type the report at `path` scored.

    The head's split file says which split a case is in, never the report's rows. A refused card was not
    scored, whatever zeros its row holds, and a card the split file does not name is not of the golden set."""
    split = head_tree.read(SPLIT_FILE)
    if split is None:
        raise InputError(f"{SPLIT_FILE} is missing")
    report = (_json(head_tree, path) if path else None) or {}
    scored = {
        str(case_id)
        for row in report.get("cards") or []
        if not row.get("refused") and _value(row, "scores", "selection_f1") is not None
        for case_id in row.get("case_ids") or []
    }
    types = (_json(head_tree, CARD_TYPES_FILE) or {}).get("cases") or {}
    counts: dict[str, Counter[str]] = {DEV: Counter(), HELD_OUT: Counter()}
    for case_id, name in _golden_cases(split).items():
        if case_id in scored and case_id in types and name in counts:
            counts[name][str(types[case_id].get("card_type"))] += 1
    return counts


def _golden_cases(split: bytes) -> dict[str, str]:
    """The golden set's cases, which are the split file's, each with its split."""
    try:
        return {str(case_id): str(name) for case_id, name in json.loads(split)["cases"].items()}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise InputError(f"{SPLIT_FILE} names no cases: {error!r}") from error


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
    prompts = state.measured_prompts()
    parts: list[str] = []
    for prompt_id in prompts:
        own = state.prompt_route(prompt_id)
        parts.append(
            f"{prompt_id} {pins.get(prompt_id)}"
            + (f" on its own route ({state.provider_of(prompt_id)} {_route_and_effort(own)})" if own else "")
        )
    text = ", ".join(parts)
    if all(state.prompt_route(prompt_id) for prompt_id in prompts):
        return text
    return f"{text} on {_route_text(state.route(CARD_CLASS))}"


def run_gate(*, head: Tree, main: Tree, changed_paths: Sequence[str], labels: Collection[str]) -> GateResult:
    """The `prompt-promotion` job: the head's promoted state against main's."""
    relevant = [path for path in changed_paths if path.startswith(RELEVANT_PATHS)]
    try:
        if relevant:
            return _gate(head, main, relevant, set(labels))
        problems = _unmeasured_parts(head, _state(head, require_manifest=False))
        failed = (
            "\n".join(["Failed:", *(f"* {problem}" for problem in problems)]) + "\n\n" if problems else ""
        )
        return GateResult(
            not problems,
            f"### Prompt promotion: {'FAIL' if problems else 'pass'}\n\n{failed}"
            "No prompt or model change: the diff from main touches none of "
            + ", ".join(f"`{path}`" for path in RELEVANT_PATHS)
            + ".\n",
        )
    except InputError as error:
        return GateResult(False, f"### Prompt promotion: FAIL\n\nAn input could not be read: {error}\n")


def _gate(head_tree: Tree, main_tree: Tree, relevant: list[str], labels: set[str]) -> GateResult:
    golden_sets = _golden_sets(head_tree, main_tree)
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
    either = _measured_prompts({**head_pins, **main_pins})
    card_pins_changed = any(head_pins.get(p) != main_pins.get(p) for p in either)
    typed_pin_changed = head.typed_version() != main.typed_version()
    card_prompts_changed = (
        card_pins_changed or typed_pin_changed or any(path.startswith(CARD_PROMPT_PATHS) for path in relevant)
    )
    card_model_changed = head.route(CARD_CLASS) != main.route(CARD_CLASS) or any(
        head.prompt_route(p) != main.prompt_route(p) for p in (*either, REPAIR_PROMPT)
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
    if thresholds.floors_version not in golden_sets.golden_sets:
        raise InputError(
            f"{THRESHOLDS_FILE}: its floors are for version {thresholds.floors_version} of the golden set, "
            f"which {GOLDEN_SETS_FILE} does not list"
        )
    if thresholds_changed:
        problems.extend(_new_floors_problems(head.thresholds_text, thresholds, golden_sets))
    if main.thresholds_text is None:
        sections.append(f"main has no `{THRESHOLDS_FILE}`; the head's thresholds are introduced and used.")
    else:
        sections.append("The thresholds are main's.")

    both_changed = main.manifest is None or card_model_changed or repair_changed
    untyped = _CardPart(
        typed=False,
        pins=head_pins,
        path=head.report_path(),
        baseline_path=main.report_path(),
        changed=both_changed or card_pins_changed or head.report_path() != main.report_path(),
    )
    typed = _typed_part(
        head,
        main,
        shared_changed=both_changed
        or any(head_pins.get(p) != main_pins.get(p) for p in either if p != SELECT_PROMPT),
    )
    if not (untyped.changed or typed_pin_changed or (typed is not None and typed.changed)):
        sections.append("Card selection's promoted state is unchanged: nothing to compare.")
        sections += _baseline_version_note(main_tree, main, golden_sets)
        problems.extend(_unmeasured_steps(head_tree, head))
        problems.extend(_unmeasured_parts(head_tree, head))
    else:
        sections.append(
            _card_section(
                head_tree,
                main_tree,
                head,
                main,
                thresholds,
                golden_sets,
                repair_changed,
                problems,
                parts=(untyped, typed),
            )
        )

    passed = not problems
    lines = [f"### Prompt promotion: {'pass' if passed else 'FAIL'}", ""]
    if problems:
        lines += ["Failed:", *(f"* {problem}" for problem in problems), ""]
    lines += [section + "\n" for section in sections]
    return GateResult(passed, "\n".join(lines))


@dataclass(frozen=True)
class _CardPart:
    """The cuts one pin of card.select makes, and the reports that measure them (v1-e09-t34)."""

    typed: bool
    """Whether these are the cuts whose card type is known."""
    pins: Mapping[str, str]
    path: str | None
    baseline_path: str | None
    changed: bool
    """Whether anything these cuts run on, or their report, differs from main's."""
    first: bool = False
    """The first typed pin: main has no typed report, so the baseline is main's untyped one."""

    @property
    def heading(self) -> str:
        return "Cuts with a type" if self.typed else "Cuts with no type"

    def commands(self) -> str:
        """How this part's report is made."""
        select = self.pins.get(SELECT_PROMPT)
        reads_type = select is not None and _reads_card_type(select)
        options = f" --select-version {select}" + ("" if self.typed else " --no-card-types")
        return (
            "Make one with `"
            + "`, then `".join(command + (options if reads_type else "") for command in HARNESS_COMMANDS)
            + "`, and commit the replay's report (docs/runbooks/prompt-promotion.md)."
        )


def _typed_part(head: _State, main: _State, *, shared_changed: bool) -> _CardPart | None:
    """The head's typed pin and its reports; None when it has none. `shared_changed` says that what both
    pins run on (card.markup, the repair prompt, a route) differs from main's."""
    version, before = head.typed_version(), main.typed_version()
    if version is None:
        return None
    return _CardPart(
        typed=True,
        pins={**head.pins(CARD_CLASS), SELECT_PROMPT: version},
        path=head.typed_report_path(),
        baseline_path=main.report_path() if before is None else main.typed_report_path(),
        changed=shared_changed or version != before or head.typed_report_path() != main.typed_report_path(),
        first=before is None and main.manifest is not None,
    )


def _new_floors_problems(text: str | None, at_main: Thresholds, golden_sets: GoldenSets) -> list[str]:
    """Why the head's changed thresholds may not become main's: new floors carry the PM's ruling, by name and
    date, and it is not the ruling of the floors they replace (v1-e09-t37, the PM's ruling Q8 A)."""
    if text is None:
        return []
    try:
        head = parse_thresholds(text)
    except ValueError as error:
        return [str(error)]
    if head.floors_version not in golden_sets.golden_sets:
        return [
            f"{THRESHOLDS_FILE}: its new floors are for version {head.floors_version} of the golden set, "
            f"which {GOLDEN_SETS_FILE} does not list"
        ]
    moved = (head.floors, head.floors_version, head.floors_split, head.floors_aggregate) != (
        at_main.floors,
        at_main.floors_version,
        at_main.floors_split,
        at_main.floors_aggregate,
    )
    if moved and (head.floors_ruled is None or head.floors_ruled == at_main.floors_ruled):
        return [
            f"{THRESHOLDS_FILE} changes event_floors with no new ruling: give the PM's under "
            "event_floors.ruled, {by: <who>, date: <YYYY-MM-DD>}"
        ]
    return []


def _baseline_version_note(main_tree: Tree, main: _State, golden_sets: GoldenSets) -> list[str]:
    """For a promotion that changes no card: that main's baseline is of an older version, when it is."""
    path = main.report_path()
    baseline = _json(main_tree, path) if path else None
    version = golden_sets.version_of(baseline) if isinstance(baseline, Mapping) else golden_sets.current  # pyright: ignore[reportUnknownArgumentType]
    if version == golden_sets.current:
        return []
    named = "a set no version has" if version is None else f"version {version}"
    return [
        f"main's baseline is of {named} of the golden set, and the head's set is version "
        f"{golden_sets.current}. No card change can be promoted until a baseline-only promotion moves it "
        "(docs/runbooks/prompt-promotion.md)."
    ]


def _baseline_only_problems(
    report: Mapping[str, Any], main: _State, split: bytes, thresholds: Thresholds
) -> list[str]:
    """What `match_problems` leaves out and a baseline-only promotion does not: the routes field for field,
    the repair prompt recorded, and every card of the set scored (v1-e09-t37, the PM's ruling Q6 A)."""
    problems: list[str] = []
    routes = [("route", report.get("route"), main.routes.get(CARD_CLASS))]
    recorded = report.get("prompt_routes") or {}
    routes += [
        (f"prompt_routes.{prompt_id}", recorded.get(prompt_id), main.prompt_routes.get(prompt_id))
        for prompt_id in (*main.measured_prompts(), REPAIR_PROMPT)
        if prompt_id in recorded and prompt_id in main.prompt_routes
    ]
    for where, in_report, at_main in routes:
        ours, theirs = _reported_route(in_report), _reported_route(at_main)
        problems += [
            f"{where}.{name} is {ours[name]!r} in the report, and main's is {theirs[name]!r}"
            for name in REPORTED_ROUTE_FIELDS
            if ours[name] != theirs[name] and name not in ROUTE_FIELDS
        ]
    if not _records_repair(report):
        problems.append(f"it does not record {REPAIR_PROMPT}")
    cases = set(_golden_cases(split))
    rows = report.get("cards") or []
    scored = [str(case_id) for row in rows for case_id in row.get("case_ids") or []]
    for what, case_ids in (
        ("does not score", cases - set(scored)),
        ("scores cases the split file does not name:", set(scored) - cases),
        ("scores more than once:", {case_id for case_id in scored if scored.count(case_id) > 1}),
        ("has a refused card:", {str(row["case_ids"][0]) for row in rows if row.get("refused")}),
        ("has unsupported text on", {str(row["case_ids"][0]) for row in rows if row.get("unsupported")}),
    ):
        if case_ids:
            problems.append(f"it {what} {', '.join(sorted(case_ids))}")
    refused = _value(report, "aggregates", "all", "overall", "refused")
    if refused != 0:
        problems.append(f"its refused cards on all are {refused}, not 0")
    problems += compare(None, report, replace(thresholds, floors={})).problems
    return problems


def _baseline_only_section(
    report: Mapping[str, Any],
    paths: tuple[str | None, str | None],
    versions: tuple[int | None, int],
    floors: int,
) -> list[str]:
    """What the summary says of a baseline that moved: from which report to which, why, and its figures."""
    old, new = paths
    before = "a set no version has" if versions[0] is None else f"version {versions[0]}"
    shown = compare(None, report, Thresholds(), golden_version=versions[1])
    note = (
        "No old figure is shown: the two reports were scored on different cards, so they are not compared."
        + (
            ""
            if floors == versions[1]
            else f" main's floors are version {floors}'s, so none is applied; a card change waits for floors "
            f"of version {versions[1]}."
        )
    )
    return [
        f"A baseline-only promotion: main's baseline moves from `{old}`, scored on {before} of the golden "
        f"set, to `{new}`, on version {versions[1]}, because the golden set has a new version. main and the "
        "head promote the same card pins, routes, providers, efforts and repair prompt, and the new report "
        "scores every card with none refused.",
        "",
        render_comparison(replace(shown, notes=[note])),
    ]


def _card_section(
    head_tree: Tree,
    main_tree: Tree,
    head: _State,
    main: _State,
    thresholds: Thresholds,
    golden_sets: GoldenSets,
    repair_changed: bool,
    problems: list[str],
    *,
    parts: tuple[_CardPart, _CardPart | None],
) -> str:
    """Card selection's section: the untyped pin's cuts and, when the head or main pins a typed version, the
    typed pin's beside them, each part under a heading with a verdict of its own."""
    untyped, typed = parts

    def judge(part: _CardPart, found: list[str]) -> list[str]:
        return _card_part(
            head_tree, main_tree, head, main, thresholds, golden_sets, repair_changed, found, part
        )

    taken_out = main.typed_version() if typed is None else None
    if typed is None and taken_out is None:
        problems.extend(_unmeasured(head_tree, head, typed=False))
        return "\n".join([_both_states_text(head, main), *judge(untyped, problems)])
    lines = [_both_states_text(head, main)]
    for part in (untyped, typed):
        if part is None:
            lines += [
                "",
                "#### Cuts with a type",
                "",
                f"This promotion takes the typed pin, {taken_out}, out: a cut of a known type then selects "
                "as every other cut does, and no evidence is needed.",
            ]
            continue
        found = _unmeasured(head_tree, head, typed=part.typed)
        if part.changed or typed is not None:
            body = judge(part, found)
        else:
            body = ["Unchanged from main: nothing is compared."]
        problems.extend(f"{part.heading}: {problem}" for problem in found)
        lines += ["", f"#### {part.heading}", "", f"Verdict: {'**FAIL**' if found else 'pass'}.", *body]
        if part.typed:
            lines += _types_measured(head_tree, part.path)
    return "\n".join(lines)


def _both_states_text(head: _State, main: _State) -> str:
    """What the head promotes for card selection, and what main does."""
    named = head.typed_version() is not None or main.typed_version() is not None

    def text(state: _State) -> str:
        if state.manifest is None:
            return "nothing yet"
        typed = state.typed_version()
        for_a_type = f"{SELECT_PROMPT} {typed}" if typed is not None else "no version of its own"
        return _card_prompts_text(state) + (f"; for a known card type, {for_a_type}" if named else "")

    return f"**Card selection** (complex_reasoning): {text(head)}; main promotes {text(main)}."


def _types_measured(head_tree: Tree, path: str | None) -> list[str]:
    """The card types the golden set's cards have, and those the typed report at `path` scored held-out, which
    is what a typed version needs of each type it guides (:func:`_unmeasured_types`)."""
    document = _json(head_tree, CARD_TYPES_FILE)
    if document is None:
        return []

    def listed(counts: Counter[str]) -> str:
        return ", ".join(f"{card_type} {counts[card_type]}" for card_type in sorted(counts)) or "none"

    cases = Counter(str(case.get("card_type")) for case in (document.get("cases") or {}).values())
    scored = _scored_types(head_tree, path)
    dev_only = sorted(set(scored[DEV]) - set(scored[HELD_OUT]))
    return [
        "",
        f"Cases of the golden set by card type: {listed(cases)}. No other type is measured. Scored held-out "
        f"cases, of which a typed version needs one of each type it guides: {listed(scored[HELD_OUT])}."
        + (f" Only dev ones: {', '.join(dev_only)}." if dev_only else ""),
    ]


def _card_part(
    head_tree: Tree,
    main_tree: Tree,
    head: _State,
    main: _State,
    thresholds: Thresholds,
    golden_sets: GoldenSets,
    repair_changed: bool,
    problems: list[str],
    part: _CardPart,
) -> list[str]:
    """Match the part's candidate and, when the part changed, compare it with its baseline on main."""
    pins = part.pins
    route = head.route(CARD_CLASS)
    split = head_tree.read(SPLIT_FILE)
    if split is None:
        raise InputError(f"{SPLIT_FILE} is missing")
    digest = hashlib.sha256(split).hexdigest()
    commands = part.commands()
    path = part.path
    lines: list[str] = []

    def mismatches_of(report: Mapping[str, Any]) -> list[str]:
        return match_problems(
            report,
            pins=pins,
            lock=head.lock,
            route=route,
            split_digest=digest,
            golden_sets=golden_sets,
            prompt_routes=head.prompt_routes,
            typed=part.typed,
        )

    candidate = _json(head_tree, path) if path else None
    if candidate is None:
        problems.append(
            f"no committed replay report measures the promoted card selection: `{path}` is missing. "
            + commands
        )
        return lines
    mismatches = mismatches_of(candidate)
    in_prod = prod_whole_sentences(head_tree)
    others = {
        other: report
        for other, report in _other_matching_reports(head_tree, path, mismatches_of).items()
        if _made_with_step(report) is in_prod and _has_this_rule(report)
    }
    if mismatches:
        hint = f" `{'`, `'.join(others)}` would match; name it in {PROMOTED_FILE}." if others else ""
        problems.append(
            f"`{path}` does not measure the promoted card selection: "
            + "; ".join(mismatches)
            + f".{hint} {commands}"
        )
        return lines
    if not part.changed:
        lines.append(f"Unchanged from main: `{path}` still measures it, and nothing is compared.")
        return lines
    lines.append(f"Candidate: `{path}`, matched.")
    lines += _provider_notes(candidate, head)
    if not _records_repair(candidate):
        if repair_changed:
            problems.append(
                f"{REPAIR_PROMPT} changed ({main.pins(CARD_CLASS).get(REPAIR_PROMPT)} → "
                f"{pins.get(REPAIR_PROMPT)}) "
                f"and `{path}` does not record it, so it cannot show the change. {commands}"
            )
            return lines
        lines.append(f"{REPAIR_PROMPT} is unchecked for this report: it does not record the repair prompt.")

    current = golden_sets.current
    if main.manifest is None:
        lines.append(
            "main has no promoted state (no config/promoted.yaml): this promotion sets the baseline."
        )
        baseline = None
    else:
        baseline_path = part.baseline_path
        baseline = _json(main_tree, baseline_path) if baseline_path else None
        if baseline is None:
            problems.append(f"main's baseline report `{baseline_path}` cannot be read from main")
            return lines
        version = golden_sets.version_of(baseline)
        misplaced = golden_sets.problem_of(baseline, baseline_path)
        if misplaced is not None:
            problems.append(f"main's baseline cannot be compared with: {misplaced}")
            return lines
        if version != current:
            changes = _card_changes(main, head)
            if not changes:
                found = _baseline_only_problems(candidate, main, split, thresholds)
                if found:
                    problems.append(
                        f"`{path}` cannot be main's new baseline in a baseline-only promotion: "
                        + "; ".join(found)
                    )
                else:
                    lines += _baseline_only_section(
                        candidate, (baseline_path, path), (version, current), thresholds.floors_version
                    )
                return lines
            problems.append(
                f"main's baseline `{baseline_path}` was scored on version {version} of the golden set and "
                f"`{path}` on version {current}, so they are not compared. Move the baseline first, in a "
                "baseline-only promotion, which carries no card change (docs/runbooks/prompt-promotion.md); "
                f"this one changes {', '.join(changes)}"
            )
            return lines
        lines.append(
            f"Baseline: `{baseline_path}`, read from main."
            + (" It is the untyped report: main promotes no typed version yet." if part.first else "")
        )
    if thresholds.floors_version != current:
        problems.append(
            f"main's floors were taken from version {thresholds.floors_version} of the golden set, and this "
            f"candidate is scored on version {current}: a card change waits until floors for version "
            f"{current}, with the PM's ruling, are on main ({THRESHOLDS_FILE})"
        )
    comparison = compare(baseline, candidate, thresholds, golden_version=current)
    problems.extend(comparison.problems)
    lines.append("")
    lines.append(render_comparison(comparison))
    if others:
        lines.append(
            f"Other committed reports that match the promoted state, under the same rules (the verdict is "
            f"`{path}`'s alone):\n"
        )
        for other, report in others.items():
            failed = compare(baseline, report, thresholds, golden_version=current).problems
            if repair_changed and not _records_repair(report):
                failed = [f"it does not record {REPAIR_PROMPT}, which changed", *failed]
            lines.append(f"* `{other}`: " + (f"fail ({'; '.join(failed)})" if failed else "pass"))
    return lines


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
        for prompt_id in (*head.measured_prompts(), REPAIR_PROMPT)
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
    compare_command.add_argument("--golden-sets", type=Path, default=Path(GOLDEN_SETS_FILE))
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
            comparison = _compare_files(
                arguments.baseline, arguments.candidate, arguments.thresholds, arguments.golden_sets
            )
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


def _compare_files(baseline: Path, candidate: Path, thresholds: Path, golden_sets: Path) -> Comparison:
    def load(path: Path) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise InputError(f"{path}: {error}") from error

    try:
        rules = parse_thresholds(thresholds.read_text(encoding="utf-8"), source=str(thresholds))
    except (OSError, ValueError) as error:
        raise InputError(str(error)) from error
    try:
        sets = parse_golden_sets(golden_sets.read_text(encoding="utf-8"))
    except OSError as error:
        raise InputError(f"{golden_sets}: {error}") from error
    reports = {baseline: load(baseline), candidate: load(candidate)}
    for path, report in reports.items():
        misplaced = sets.problem_of(report, path)
        if misplaced is not None:
            raise InputError(misplaced)
    ours, theirs = (sets.version_of(reports[path]) for path in (baseline, candidate))
    if theirs is None or ours != theirs:
        raise InputError(
            f"`{baseline}` was scored on version {ours} of the golden set and `{candidate}` on version "
            f"{theirs}, so they are not compared"
        )
    return compare(reports[baseline], reports[candidate], rules, golden_version=theirs)


if __name__ == "__main__":
    sys.exit(main())
