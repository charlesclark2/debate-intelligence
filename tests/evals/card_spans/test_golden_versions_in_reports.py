"""Reports of two versions of the golden set, side by side (v1-e09-t37, the PM's rulings Q3 A and Q4 A of
2026-12-22): how each is named, which cards it is replayed and compared on, and what is refused.

An invented corpus stands in for the committed one. It is run once as version 1, frozen as version 1 is
frozen, and then one card is relabelled, which makes version 2: the coach now underlines "twelve hundred"
(13 scored characters) where version 1 underlined "added twelve hundred seasonal jobs" (30). The model's
answer is the same, 30 underlined, so version 1's underline precision is 30/30 and version 2's is 13/30.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans import golden_set, label_effect, split
from tests.evals.card_spans.card_types import read_card_types
from tests.evals.card_spans.corpus import SetupError, read_corpus
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    PF_CARD,
    REPO_ROOT,
    SPLIT,
    InventedWorld,
    at,
    build_invented_world,
)

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402
import run_card_span_eval as harness  # noqa: E402

CARDS: Final = (LD_CARD, PF_CARD)
BOTH_VERSIONS: Final = {"ld-901": "dev", "pf-901": "held-out"}
RELABELLED: Final = 13 / 30


@dataclass
class TwoVersions:
    world: InventedWorld
    stem: str
    """The version 1 report's name, without `.json`."""
    first: str
    second: str

    @property
    def report(self) -> Path:
        return self.world.reports / f"{self.stem}.json"

    @property
    def second_report(self) -> Path:
        return self.world.reports / f"{self.stem}__golden-2.json"

    def run(self, *extra: str) -> int:
        return harness.main(self.world.cli_arguments("--split", "all", *extra))


def _digest(world: InventedWorld) -> str:
    assert world.card_types_file is not None
    return golden_set.golden_set_digest(read_corpus(world.fixtures), read_card_types(world.card_types_file))


def _freeze(world: InventedWorld, folder: Path) -> None:
    """The world as `golden_sets/version-1/` holds the real corpus."""
    folder.mkdir(parents=True)
    rows = []
    for case in read_corpus(world.fixtures):
        rows.append(
            {
                "case_id": case.case_id,
                "event": case.event,
                "source_type": case.source_type,
                "research_need": case.research_need,
                "snapshot": case.record.to_json(),
                "segments": case.coach.segments,
                "underline": case.coach.underline,
                "highlight": case.coach.highlight,
            }
        )
    (folder / "cases.json").write_text(
        json.dumps({"format": "card-span-golden-cases/1", "cases": rows}), encoding="utf-8"
    )
    shutil.copyfile(world.split_file, folder / "split.json")
    assert world.card_types_file is not None
    shutil.copyfile(world.card_types_file, folder / "card_types.json")


def _relabel(world: InventedWorld) -> None:
    path = world.fixtures / "ld-901" / "expected.json"
    expected = json.loads(path.read_text(encoding="utf-8"))
    start, end = at(LD_CARD.text, "twelve hundred")
    expected["spans"] = [span for span in expected["spans"] if span["style"] == "highlight"]
    expected["spans"].append({"start": start, "end": end, "style": "underline", "purpose": None})
    path.write_text(json.dumps(expected), encoding="utf-8")


@pytest.fixture
def versions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> TwoVersions:
    world = build_invented_world(tmp_path, CARDS, BOTH_VERSIONS)
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    [report] = world.reports.glob("*.json")
    first, folder = _digest(world), tmp_path / "golden_sets"
    _freeze(world, folder / "version-1")
    _relabel(world)
    second = _digest(world)
    assert first != second
    splits = hashlib.sha256(world.split_file.read_bytes()).hexdigest()
    for name, value in {
        "VERSIONS_FILE": folder / "versions.json",
        "GOLDEN_SETS": {1: first, 2: second},
        "SPLIT_DIGESTS": {1: splits, 2: splits},
        "CURRENT_VERSION": 2,
        "FIXTURES_DIR": world.fixtures,
        "SPLIT_FILE": world.split_file,
        "CARD_TYPES_FILE": world.card_types_file,
    }.items():
        monkeypatch.setattr(golden_set, name, value)
    for module in (harness, comparison):
        monkeypatch.setattr(module, "FIXTURES_DIR", world.fixtures)
        monkeypatch.setattr(module, "CARD_TYPES_FILE", world.card_types_file)
    monkeypatch.setattr(split, "SPLIT_FILE", world.split_file)
    capsys.readouterr()
    return TwoVersions(world, report.stem, first, second)


def _underline_precision(path: Path) -> float:
    report = json.loads(path.read_text(encoding="utf-8"))
    return next(row for row in report["cards"] if row["case_ids"] == ["ld-901"])["scores"][
        "underline_precision"
    ]


# --------------------------------------------------------------------------------------------
# Names
# --------------------------------------------------------------------------------------------


def test_a_version_2_report_is_named_golden_2_and_leaves_version_1_s_as_it_was(versions: TwoVersions) -> None:
    before = versions.report.read_bytes()

    assert versions.run() == 0
    assert versions.report.read_bytes() == before
    assert sorted(path.name for path in versions.world.reports.glob("*.json")) == [
        f"{versions.stem}.json",
        f"{versions.stem}__golden-2.json",
    ]
    assert (_underline_precision(versions.report), _underline_precision(versions.second_report)) == (
        1.0,
        pytest.approx(RELABELLED),
    )
    assert (versions.world.detail / f"{versions.stem}__golden-2" / "detail.json").is_file()


def test_the_split_and_a_sample_s_number_come_before_and_after_the_set_s_name(versions: TwoVersions) -> None:
    assert harness.main(versions.world.cli_arguments("--split", "dev", "--sample", "2")) == 0

    assert (versions.world.reports / f"{versions.stem}__dev__golden-2__sample-2.json").is_file()


def test_a_replay_never_writes_over_a_report_of_another_set(
    versions: TwoVersions, capsys: pytest.CaptureFixture[str]
) -> None:
    """However the other report came by the name: the name alone is not trusted."""
    shutil.copyfile(versions.report, versions.second_report)
    before = versions.second_report.read_bytes()

    assert versions.run() == 2
    assert versions.second_report.read_bytes() == before
    assert "was scored on version 1 of the golden set, and this run on version 2" in capsys.readouterr().out


# --------------------------------------------------------------------------------------------
# A version 1 report, replayed
# --------------------------------------------------------------------------------------------


def test_a_version_1_report_replays_on_the_frozen_version_1(
    versions: TwoVersions, capsys: pytest.CaptureFixture[str]
) -> None:
    """On this checkout's own cards the replay would score 13/30 and not reproduce it."""
    assert versions.run("--as-recorded", str(versions.report)) == 0
    assert f"this replay reproduces {versions.report}" in capsys.readouterr().out


def test_a_version_1_report_that_names_no_set_replays_on_version_1_too(versions: TwoVersions) -> None:
    document = json.loads(versions.report.read_text(encoding="utf-8"))
    del document["run"]["golden_set"]
    versions.report.write_text(json.dumps(document), encoding="utf-8")

    assert versions.run("--as-recorded", str(versions.report)) == 0


def test_a_version_2_report_replays_on_this_checkout_s_cards(versions: TwoVersions) -> None:
    assert versions.run() == 0
    assert versions.run("--as-recorded", str(versions.second_report)) == 0


@pytest.mark.parametrize(("key", "message"), [("golden_set", "an unlisted set"), ("split_digest", "split")])
def test_a_report_of_a_set_or_split_no_version_has_is_refused(
    versions: TwoVersions, capsys: pytest.CaptureFixture[str], key: str, message: str
) -> None:
    document = json.loads(versions.report.read_text(encoding="utf-8"))
    document["run"][key] = "e" * 64
    versions.report.write_text(json.dumps(document), encoding="utf-8")

    assert versions.run("--as-recorded", str(versions.report)) == 2
    assert message in capsys.readouterr().err


def test_the_committed_cards_changed_with_no_new_version_stop_every_run(
    versions: TwoVersions, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(golden_set, "GOLDEN_SETS", {1: versions.first, 2: "e" * 64})

    assert versions.run() == 2
    assert "versions.json" in capsys.readouterr().err
    assert not versions.second_report.exists()


# --------------------------------------------------------------------------------------------
# The paired comparison
# --------------------------------------------------------------------------------------------


def _compared(versions: TwoVersions, report: Path, *, local: bool) -> dict[str, Any]:
    world = versions.world
    assert world.card_types_file is not None
    options: dict[str, Any] = {"detail": [world.detail], "snapshots": world.snapshots} if local else {}
    return comparison.compare_reports(
        [report], [report], fixtures=world.fixtures, card_types=world.card_types_file, **options
    )


def test_two_version_1_reports_are_compared_on_version_1_with_their_details(versions: TwoVersions) -> None:
    """Token-level underline F1 reads the coach's marks: on version 1's own it is 1 for the LD card, whose
    marks are the coach's, and 10/19 for the PF card (5 of the model's 10 words, the coach's 9)."""
    result = _compared(versions, versions.report, local=True)

    assert result["paired"]["token_underline_f1"]["cards"] == 2
    assert result["paired"]["token_underline_f1"]["baseline_mean"] == pytest.approx((1 + 10 / 19) / 2)
    assert result["extraction_miss"] is None
    assert "Extraction miss: not counted" in comparison.render(result)


def test_a_version_1_report_and_a_version_2_report_are_never_compared(versions: TwoVersions) -> None:
    assert versions.run() == 0
    world = versions.world
    assert world.card_types_file is not None

    for pair in ((versions.report, versions.second_report), (versions.second_report, versions.report)):
        with pytest.raises(SetupError, match=r"different golden sets.*version"):
            comparison.compare_reports(
                [pair[0]], [pair[1]], fixtures=world.fixtures, card_types=world.card_types_file
            )


def test_two_reports_of_a_set_no_version_has_are_not_compared(versions: TwoVersions, tmp_path: Path) -> None:
    document = json.loads(versions.report.read_text(encoding="utf-8"))
    document["run"]["golden_set"] = "e" * 64
    other = tmp_path / "other.json"
    other.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(SetupError, match="an unlisted set"):
        _compared(versions, other, local=False)


# --------------------------------------------------------------------------------------------
# Held-out selection F1 without the card a tool cut (ac5)
# --------------------------------------------------------------------------------------------


def _three_cards(root: Path, *, tool_cut: bool) -> InventedWorld:
    """The whole invented corpus, the PF card held-out beside the Policy pair, which a tool cut."""
    world = build_invented_world(root, split=SPLIT | {"pf-901": "held-out"})
    for case_id in ("policy-901", "policy-902") if tool_cut else ():
        path = world.fixtures / case_id / "case.json"
        case = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps(case | {"selection_origin": "tool-cut"}), encoding="utf-8")
    return world


def test_a_report_also_gives_held_out_selection_f1_without_a_tool_s_cut(tmp_path: Path) -> None:
    """The PF card scores 128/181 and the Policy pair 0, so held-out is half the PF card's, and without the
    pair it is the PF card's alone."""
    world = _three_cards(tmp_path, tool_cut=True)
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    [path] = world.reports.glob("*.json")
    report = json.loads(path.read_text(encoding="utf-8"))

    assert report["aggregates"]["held-out"]["overall"]["macro"]["selection_f1"] == pytest.approx(64 / 181)
    information = report["for_information"]["held_out_selection_f1_without_tool_cuts"]
    assert information == {
        "left_out": [["policy-901", "policy-902"]],
        "cards": 1,
        "macro": pytest.approx(128 / 181),
    }
    assert (
        "For information only, read by no rule: held-out selection F1 without policy-901, policy-902, whose "
        "selection is a tool's own cut, is 0.707 (macro, 1 card)."
    ) in path.with_suffix(".md").read_text(encoding="utf-8")


def test_a_report_with_no_held_out_tool_cut_has_no_such_figure(tmp_path: Path) -> None:
    """So a version 1 report still replays figure for figure, and a dev report says nothing of held-out."""
    plain = _three_cards(tmp_path / "plain", tool_cut=False)
    assert harness.main(plain.cli_arguments("--split", "all")) == 0
    tool = _three_cards(tmp_path / "tool", tool_cut=True)
    assert harness.main(tool.cli_arguments("--split", "dev")) == 0
    for world in (plain, tool):
        [path] = world.reports.glob("*.json")
        assert "for_information" not in json.loads(path.read_text(encoding="utf-8"))


def test_a_comparison_also_gives_held_out_selection_f1_without_a_tool_s_cut(tmp_path: Path) -> None:
    world = _three_cards(tmp_path, tool_cut=True)
    assert harness.main(world.cli_arguments("--split", "all")) == 0
    [path] = world.reports.glob("*.json")
    assert world.card_types_file is not None

    def compared(**options: Any) -> dict[str, Any]:
        return comparison.compare_reports(
            [path], [path], fixtures=world.fixtures, card_types=world.card_types_file, **options
        )

    figure = compared()["without_tool_cuts"]
    assert (figure["cards"], figure["left_out"]) == (1, [["policy-901", "policy-902"]])
    assert (figure["baseline_mean"], figure["candidate_mean"]) == (
        pytest.approx(128 / 181),
        pytest.approx(128 / 181),
    )
    printed = comparison.render(compared(split="held-out"))
    assert (
        "For information only, read by no rule: held-out selection F1 without policy-901, policy-902, whose "
        "selection is a tool's own cut, is 0.707 for the baseline and 0.707 for the "
        "candidate (+0.000, 1 card)."
    ) in printed
    assert compared(split="dev")["without_tool_cuts"] is None


# The labels' effect on saved answers (ac6) -------------------------------------------------------


def _effects(versions: TwoVersions, **new: Any) -> list[label_effect.LabelEffect]:
    old = {case.case_id: case for case in golden_set.golden_set_files(1).cases()}
    current = {case.case_id: case for case in golden_set.golden_set_files(2).cases()}
    current["ld-901"] = replace(current["ld-901"], **new)
    return label_effect.label_effects(
        ["ld-901"],
        old=old,
        new=current,
        baselines=versions.world.reports,
        answers=versions.world.detail,
        snapshots=versions.world.snapshots,
        scored_on=1,
    )


def test_a_saved_answer_is_scored_under_both_labels_from_the_version_1_report_alone(
    versions: TwoVersions,
) -> None:
    """The version 2 report beside it already has the new label, so it shows no effect and is left out."""
    assert versions.run() == 0
    assert versions.second_report.is_file()

    [effect] = _effects(versions)

    assert (effect.report, effect.case_id) == (versions.stem, "ld-901")
    assert effect.before["underline_precision"] == 1.0
    assert effect.after["underline_precision"] == pytest.approx(RELABELLED)
    assert effect.before["selection_f1"] == effect.after["selection_f1"]
    assert "1.000 → 0.433 (-0.567)" in label_effect.render([effect])


def test_an_answer_that_does_not_give_the_committed_counts_is_refused(versions: TwoVersions) -> None:
    path = versions.world.detail / versions.stem / "detail.json"
    detail = json.loads(path.read_text(encoding="utf-8"))
    for card in detail["cards"]:
        card["model"]["underline"] = []
    path.write_text(json.dumps(detail), encoding="utf-8")

    with pytest.raises(SetupError, match="no saved answer gives the committed counts of ld-901"):
        _effects(versions)


def test_a_card_with_a_new_tag_is_not_rescored(versions: TwoVersions) -> None:
    with pytest.raises(SetupError, match="answer another question"):
        _effects(versions, research_need="A tag the model was never asked with")
