"""A report counts the cards its run cut partway through a paragraph or as several passages, and a replay
checks both first (v1-e09-t25, the PM's rulings Q2 A and Q3 A of 2026-12-17; v1-e09-t43).

`CardSelector` moves every cut to its paragraphs' edges, and `card.markup` is asked about the moved cut.
So a report whose run cut a card partway through a paragraph no longer replays: the recorded markup
answer was given about another cut, under another cassette key. A run records how many such cards it has
(`run.cards_cut_partway_through_a_paragraph`, absent for none), and `--as-recorded` refuses a report that
has any before it replays anything. A cut of several passages is joined into one the same way, and counted
under `run.cards_cut_as_several_passages`.

Offline, over the invented corpus (`invented_corpus.py`). `LD_PARTWAY_CARD` is answered from "p|rogram" to
"job|s", which the word snap makes 37 scored characters of the coach's 63; moved, it is the whole
paragraph. The PF card's answer
is whole paragraphs. `LD_INSIDE_WORDS_CARD` is answered as two passages of one paragraph, 56 of its 63
once snapped. A run from before either rule is made here by putting one that does nothing in the selector's
place, for the recording and the replay alike.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.invented_corpus import (
    LD_INSIDE_WORDS_CARD,
    LD_PARTWAY_CARD,
    PF_CARD,
    PINNED_VERSIONS,
    REPO_ROOT,
    InventedCard,
    InventedWorld,
    build_invented_world,
)
from tests.fixtures.card.card_world import passages_left_apart

from debate_core.application import card_selection
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import CardSelection

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import run_card_span_eval as harness  # noqa: E402

KEY: Final = "cards_cut_partway_through_a_paragraph"
SEVERAL_KEY: Final = "cards_cut_as_several_passages"
DEV_STEM: Final = (
    f"card.select-{PINNED_VERSIONS[0]}+card.markup-{PINNED_VERSIONS[1]}__anthropic.claude-sonnet-4-6__dev"
)
BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}


def _unmoved(selection: CardSelection, _: NumberedSnapshot) -> CardSelection:
    return selection


def _ran(tmp_path: Path, ld_card: InventedCard, *extra: str) -> tuple[InventedWorld, Path]:
    """A world of `ld_card` and the PF card, run over its dev split; the world and the run's report."""
    world = build_invented_world(tmp_path, (ld_card, PF_CARD), BOTH_DEV)
    assert harness.main(world.cli_arguments(*extra)) == 0
    return world, world.reports / f"{DEV_STEM}.json"


def _ran_before_the_move(tmp_path: Path, ld_card: InventedCard) -> tuple[InventedWorld, Path]:
    """The same, cut as a checkout from before v1-e09-t25 cut it; the move is back afterwards."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(card_selection, "widen_to_paragraph_edges", _unmoved)
        return _ran(tmp_path, ld_card)


def _ran_before_the_join(tmp_path: Path) -> tuple[InventedWorld, Path]:
    """`LD_INSIDE_WORDS_CARD`'s run, cut as a checkout from before v1-e09-t43 cut it."""
    with passages_left_apart():
        return _ran(tmp_path, LD_INSIDE_WORDS_CARD)


def _document(report: Path) -> dict[str, Any]:
    return json.loads(report.read_text(encoding="utf-8"))


def _selected(report: Path) -> dict[str, int]:
    return {row["case_ids"][0]: row["counts"]["selection_model"] for row in _document(report)["cards"]}


# --------------------------------------------------------------------------------------------
# What a run records
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("ld_card", [LD_PARTWAY_CARD, LD_INSIDE_WORDS_CARD], ids=["partway", "several"])
def test_a_run_cuts_the_answer_as_one_whole_paragraph_and_records_no_count(
    tmp_path: Path, ld_card: InventedCard
) -> None:
    _, report = _ran(tmp_path, ld_card)

    assert _selected(report) == {"ld-901": 63, "pf-901": 117}
    assert {KEY, SEVERAL_KEY}.isdisjoint(_document(report)["run"])


def test_a_run_that_cut_a_card_partway_through_a_paragraph_counts_it(tmp_path: Path) -> None:
    _, report = _ran_before_the_move(tmp_path, LD_PARTWAY_CARD)

    assert _selected(report) == {"ld-901": 37, "pf-901": 117}
    assert _document(report)["run"].get(KEY) == 1


def test_a_run_that_cut_a_card_as_several_passages_counts_it_apart_from_the_partway_ones(
    tmp_path: Path,
) -> None:
    _, report = _ran_before_the_join(tmp_path)

    assert _selected(report) == {"ld-901": 56, "pf-901": 117}
    run = _document(report)["run"]
    assert (run.get(SEVERAL_KEY), run.get(KEY)) == (1, None)


# --------------------------------------------------------------------------------------------
# --as-recorded refuses, before it replays, a report the move changed
# --------------------------------------------------------------------------------------------


def test_a_report_with_a_card_cut_partway_through_a_paragraph_is_refused_up_front(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Without the check its replay stops part-way, at the moved card's markup, with
    MissingFixtureError; the folders named here are not there, so nothing was read before the refusal."""
    _, report = _ran_before_the_move(tmp_path, LD_PARTWAY_CARD)
    assert harness.replay_state(harness.recorded_replay(report)) is harness.ReplayState.DOES_NOT_REPLAY
    missing = str(tmp_path / "not-there")
    folders = ("--cassettes", missing, "--snapshots", missing, "--detail", missing)
    capsys.readouterr()

    assert harness.main(["--as-recorded", str(report), *folders]) == 2
    err = capsys.readouterr().err
    assert f"{report} does not replay from this checkout" in err
    assert "its run cut cards partway through a paragraph (1), and this checkout cuts none" in err
    assert "answer schema" not in err
    assert not Path(missing).exists()


def test_write_replayed_is_refused_for_a_report_the_move_changed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _ran_before_the_move(tmp_path, LD_PARTWAY_CARD)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report), "--write-replayed")) == 2
    assert f"{report} does not replay from this checkout" in capsys.readouterr().err
    assert not (world.reports / f"{DEV_STEM}__replayed.json").exists()


def test_a_report_with_both_reasons_names_both(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    world, report = _ran_before_the_move(tmp_path, LD_PARTWAY_CARD)
    document = _document(report)
    document["run"]["repair_schemas"] = {"card.markup": "0" * 64}
    report.write_text(json.dumps(document, indent=2), encoding="utf-8")
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    err = capsys.readouterr().err
    assert f"its card.markup repairs carried the answer schema {'0' * 64}, and this checkout's carry " in err
    assert "its run cut cards partway through a paragraph (1), and this checkout cuts none" in err


def test_a_report_with_a_card_cut_as_several_passages_is_refused_for_that_reason_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _ran_before_the_join(tmp_path)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 2
    err = capsys.readouterr().err
    assert "its run cut cards as several passages (1), and this checkout cuts none" in err
    assert "partway through a paragraph" not in err


@pytest.mark.parametrize("ld_card", [LD_PARTWAY_CARD, LD_INSIDE_WORDS_CARD])
def test_a_report_that_counts_no_such_card_replays_and_reproduces(
    tmp_path: Path, ld_card: InventedCard, capsys: pytest.CaptureFixture[str]
) -> None:
    world, report = _ran(tmp_path, ld_card)
    assert harness.replay_state(harness.recorded_replay(report)) is harness.ReplayState.REPRODUCES
    shutil.rmtree(world.detail)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{DEV_STEM}: this replay reproduces {report}" in capsys.readouterr().out
