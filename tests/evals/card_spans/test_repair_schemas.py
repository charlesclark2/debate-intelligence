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
import shutil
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

from debate_core.evidence.labelled_markup_contract import LabelledMarkup

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

SELECTION_SCHEMA: Final = "d2012ad0437ec219d840e5c1c2ffb3ec80d5c2080f0b988329151ee670498a2d"
"""`CardSelection`'s schema as a repair carries it: unchanged since v1-e05-t06 (2026-10-25)."""
MARKUP_SCHEMA_SINCE_T13: Final = "cb8da6363a675bc395f8d83aceead8674c3242b143adfa81d706e762e6e24007"
"""`MarkupSuggestion`'s schema as a repair carries it since v1-e09-t13 (`97363ab`, 2026-12-15)."""
LABELLED_MARKUP_SCHEMA: Final = "df5e1bb631b6881181d1465d24eae945bd20732df65ab6ddb796979e972e5e0b"
"""`LabelledMarkup`'s, the promoted card.markup 2.0.0's answer (v1-e09-t18), read off the recorded repairs."""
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
    assert report["run"].get("repair_schemas") == {"card.markup": LABELLED_MARKUP_SCHEMA}
    assert (
        f"{DEV_STEM}: its repairs carried card.markup's answer schema {LABELLED_MARKUP_SCHEMA}"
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
        "card.markup": LABELLED_MARKUP_SCHEMA,
        "card.select": SELECTION_SCHEMA,
    }


def test_a_repair_whose_answer_was_refused_still_records_the_schema_it_carried(tmp_path: Path) -> None:
    """A refused answer is filed under its call's key too, the repair's schema and all (v1-e05-t10's
    shape), and replays as the router's refusal: PF's markup repair is refused, and the card with it."""
    world = _world(tmp_path, repair_markup=True)
    [repair] = (world.cassettes / "complex_reasoning" / "model.repair").glob("*.json")
    document = json.loads(repair.read_text(encoding="utf-8"))
    document["response"] = {
        "model_id": document["response"]["route"]["model_id"],
        "output": document["response"]["output"],
        "problems": [{"loc": ["spans", 0], "type": "invented", "msg": "invented"}],
        "prompt_id": "model.repair",
        "prompt_version": "1.0.0",
        "usage": document["response"]["usage"],
    }
    repair.write_text(json.dumps(document), encoding="utf-8")
    assert harness.main(world.cli_arguments()) == 0

    report = _report(world)
    assert _repairs(report) == {"ld-901": 0, "pf-901": 1}
    assert report["aggregates"]["all"]["overall"]["refused"] == 1
    assert report["run"].get("repair_schemas") == {"card.markup": LABELLED_MARKUP_SCHEMA}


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


# --------------------------------------------------------------------------------------------
# --as-recorded refuses, before it replays, a report whose repairs carried another schema
# --------------------------------------------------------------------------------------------


def _recorded(tmp_path: Path, **repairs: bool) -> tuple[InventedWorld, Path]:
    world = _world(tmp_path, **repairs)
    assert harness.main(world.cli_arguments()) == 0
    return world, world.reports / f"{DEV_STEM}.json"


def _carried(report: Path, prompt_id: str, digest: str) -> None:
    """Rewrite the report as one whose `prompt_id` repairs carried the schema `digest`."""
    document = json.loads(report.read_text(encoding="utf-8"))
    document["run"]["repair_schemas"][prompt_id] = digest
    report.write_text(json.dumps(document, indent=2), encoding="utf-8")


def test_a_report_whose_markup_repairs_carried_the_schema_before_t13_is_refused_up_front(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Its cassettes answer this checkout here, so without the check it would replay and reproduce."""
    world, report = _recorded(tmp_path, repair_markup=True)
    _carried(report, "card.markup", MARKUP_SCHEMA_BEFORE_T13)
    detail = world.detail / DEV_STEM
    shutil.rmtree(detail)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    err = capsys.readouterr().err
    assert f"{report} does not replay from this checkout" in err
    assert (
        f"its card.markup repairs carried the answer schema {MARKUP_SCHEMA_BEFORE_T13}, and this checkout's "
        f"carry {LABELLED_MARKUP_SCHEMA}"
    ) in err
    assert not detail.exists(), "refused before the replay wrote its detail"


def test_a_report_whose_selection_repairs_carried_another_schema_is_refused_up_front(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _recorded(tmp_path, repair_selection=True, repair_markup=True)
    other = "0" * 64
    _carried(report, "card.select", other)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    err = capsys.readouterr().err
    assert f"its card.select repairs carried the answer schema {other}, and this checkout's carry " in err
    assert SELECTION_SCHEMA in err
    assert "card.markup repairs" not in err


def test_a_schema_changed_since_the_recording_is_refused_before_the_replay_reaches_a_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A planted change to the markup answer's schema: v1-e09-t13's kind. Without the check the replay
    stops part-way, at its first markup repair, with MissingFixtureError."""
    world, report = _recorded(tmp_path, repair_markup=True)
    unchanged = LabelledMarkup.model_json_schema()

    def changed(*_: object, **__: object) -> dict[str, Any]:
        return {**unchanged, "description": "a markup answer, reworded"}

    monkeypatch.setattr(LabelledMarkup, "model_json_schema", changed)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    err = capsys.readouterr().err
    assert f"{report} does not replay from this checkout" in err
    assert f"its card.markup repairs carried the answer schema {LABELLED_MARKUP_SCHEMA}" in err
    assert "MissingFixtureError" not in err


def test_write_replayed_is_refused_for_a_report_that_does_not_replay(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _recorded(tmp_path, repair_markup=True)
    _carried(report, "card.markup", MARKUP_SCHEMA_BEFORE_T13)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report), "--write-replayed")) == 2
    assert f"{report} does not replay from this checkout" in capsys.readouterr().err
    assert not (world.reports / f"{DEV_STEM}__replayed.json").exists()


def test_a_report_whose_repairs_carried_this_checkout_s_schemas_replays_and_reproduces(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _recorded(tmp_path, repair_selection=True, repair_markup=True)
    recorded = harness.recorded_replay(report)
    assert harness.replay_state(recorded) is harness.ReplayState.REPRODUCES
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{DEV_STEM}: this replay reproduces {report}" in capsys.readouterr().out


def test_a_report_that_names_no_repair_schemas_replays_as_before(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A report written before v1-e09-t23 names none: nothing is compared, and the replay decides."""
    world, report = _recorded(tmp_path, repair_markup=True)
    document = json.loads(report.read_text(encoding="utf-8"))
    del document["run"]["repair_schemas"]
    report.write_text(json.dumps(document, indent=2), encoding="utf-8")
    assert harness.replay_state(harness.recorded_replay(report)) is harness.ReplayState.REPRODUCES
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{DEV_STEM}: this replay reproduces {report}" in capsys.readouterr().out


def test_the_checkout_s_repair_schemas_are_the_ones_its_repairs_carry() -> None:
    """What the comparison reads of this checkout, taken through `repair_prompt` itself."""
    assert harness.checkout_repair_schema("card.markup", "1.1.0") == MARKUP_SCHEMA_SINCE_T13
    assert harness.checkout_repair_schema("card.markup", "1.3.0") == MARKUP_SCHEMA_SINCE_T13
    assert harness.checkout_repair_schema("card.select", "1.2.0") == SELECTION_SCHEMA
