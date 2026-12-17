"""A report records the answer schema its repairs carried, and a replay checks it first (v1-e09-t23).

A `model.repair` request carries the failed answer's whole JSON schema as a variable, so a change to an
answer's schema changes every repair's cassette key: v1-e09-t13's change to `MarkupSuggestion` (300
spans, underline and highlight reworded) left 13 committed reports stopping at their first markup
repair. A run now records, for each prompt it repaired, the SHA-256 of the schema text its repairs
carried (`run.repair_schemas`), and `--as-recorded` refuses a report whose repairs carried another
schema than this checkout's would, before it replays anything (the PM's rulings Q1 A of 2026-12-17).

Offline, over the invented corpus (`invented_corpus.py`). The digests below are written by hand from
the operator's cassettes (the session report's cassette table), never computed here from the schema.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    PF_CARD,
    PINNED_VERSIONS,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
)

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

SELECTION_SCHEMA: Final = "d2012ad0437ec219d840e5c1c2ffb3ec80d5c2080f0b988329151ee670498a2d"
"""`CardSelection`'s schema as a repair carries it: unchanged since v1-e05-t06 (2026-10-25)."""
MARKUP_SCHEMA_SINCE_T13: Final = "cb8da6363a675bc395f8d83aceead8674c3242b143adfa81d706e762e6e24007"
"""`MarkupSuggestion`'s schema as a repair carries it since v1-e09-t13 (`97363ab`, 2026-12-15)."""
MARKUP_SCHEMA_BEFORE_T13: Final = "c55a434a52fc27e1684afb38c985399f42505941d9c652a0ac339f0bddff74b3"
"""`MarkupSuggestion`'s schema as a repair carried it from v1-e05-t06 until v1-e09-t13."""

DEV_STEM: Final = (
    f"card.select-{PINNED_VERSIONS[0]}+card.markup-{PINNED_VERSIONS[1]}__anthropic.claude-sonnet-4-6__dev"
)
BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}


def _world(tmp_path: Path, **repairs: bool) -> InventedWorld:
    """The LD card, and the PF card with the repairs named (`repair_selection`, `repair_markup`)."""
    return build_invented_world(tmp_path, (LD_CARD, dataclasses.replace(PF_CARD, **repairs)), BOTH_DEV)


def _report(world: InventedWorld) -> dict[str, Any]:
    return json.loads((world.reports / f"{DEV_STEM}.json").read_text(encoding="utf-8"))


def _repairs(report: dict[str, Any]) -> dict[str, int]:
    return {row["case_ids"][0]: row["repairs"] for row in report["cards"]}


# --------------------------------------------------------------------------------------------
# A run records what its repairs carried
# --------------------------------------------------------------------------------------------


def test_a_run_whose_markup_was_repaired_records_the_schema_the_repair_carried(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, repair_markup=True)
    assert harness.main(world.cli_arguments()) == 0

    report = _report(world)
    assert _repairs(report) == {"ld-901": 0, "pf-901": 1}
    assert report["run"].get("repair_schemas") == {"card.markup": MARKUP_SCHEMA_SINCE_T13}
    assert (
        f"{DEV_STEM}: its repairs carried card.markup's answer schema {MARKUP_SCHEMA_SINCE_T13}"
        in capsys.readouterr().out
    )


def test_a_run_whose_selection_was_repaired_records_the_schema_the_repair_carried(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, repair_selection=True)
    assert harness.main(world.cli_arguments()) == 0

    report = _report(world)
    assert _repairs(report) == {"ld-901": 0, "pf-901": 1}
    assert report["run"].get("repair_schemas") == {"card.select": SELECTION_SCHEMA}
    assert (
        f"{DEV_STEM}: its repairs carried card.select's answer schema {SELECTION_SCHEMA}"
        in capsys.readouterr().out
    )


def test_a_run_that_repaired_both_prompts_records_both_schemas(tmp_path: Path) -> None:
    world = _world(tmp_path, repair_selection=True, repair_markup=True)
    assert harness.main(world.cli_arguments()) == 0

    report = _report(world)
    assert _repairs(report) == {"ld-901": 0, "pf-901": 2}
    assert report["run"].get("repair_schemas") == {
        "card.markup": MARKUP_SCHEMA_SINCE_T13,
        "card.select": SELECTION_SCHEMA,
    }


def test_a_run_with_no_repair_records_no_repair_schemas(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Written only when a run repaired something, as `sample` and `replay_of` are."""
    world = _world(tmp_path)
    assert harness.main(world.cli_arguments()) == 0

    report = _report(world)
    assert _repairs(report) == {"ld-901": 0, "pf-901": 0}
    assert "repair_schemas" not in report["run"]
    assert "its repairs carried" not in capsys.readouterr().out
