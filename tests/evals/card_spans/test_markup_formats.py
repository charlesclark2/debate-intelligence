"""`compare_card_span_reports.py --markup-formats` over an invented corpus (v1-e09-t18).

Two cards, both cut whole by both arms, three samples each. Every figure is worked out by hand:

* **LD**, held out ("The subsidy program added twelve hundred seasonal jobs across the valley.", 63 scored
  characters, 11 words). The coach underlines "added ... jobs" (30), which ends mid-sentence. The baseline
  underlines "added twelve hundred" (18): F1 36/48. Run on to the sentence's end it is 46 characters, the
  coach's 30 among them: 60/76. The candidate underlines what the coach does: 1.
* **PF**, dev, a paragraph of 22 words and 121 scored characters, which the coach underlines whole. The
  baseline stops after 16 words (86): F1 172/207, and 1 when run on. The candidate starts at the third word
  and ends with the sentence (106): 212/227.

So the candidate beats the baseline on both cards, and beats it finished in code by the mean of
(1 - 60/76) and (212/227 - 1). Only PF's stretches are 15 words or more.
"""

from __future__ import annotations

import json
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.golden_set import GOLDEN_SETS
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    PF_CARD,
    REPO_ROOT,
    InventedCard,
    build_invented_world,
    record_versions,
)
from tests.golden.synthetic_team_files import SyntheticCard, team_file

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402
import run_card_span_eval as harness  # noqa: E402

SPLIT: Final = {"ld-901": "held-out", "pf-901": "dev"}
SAMPLES: Final = (1, 2, 3)
LONG: Final = (
    "Without dredging the channel narrows and cargo vessels must wait offshore while pilots watch the tide "
    "tables every single morning before dawn."
)
BASELINE_LD: Final = replace(
    LD_CARD,
    model_underline=((2, "added twelve hundred"),),
    model_highlight=((2, "twelve hundred"),),
)
BASELINE_PF: Final = replace(
    PF_CARD,
    paragraphs=(PF_CARD.paragraphs[0], LONG, PF_CARD.paragraphs[2]),
    coach_underline=((2, LONG),),
    model_paragraphs=(2, 2),
    model_underline=((2, LONG[: LONG.index(" tables")]),),
)
CANDIDATE: Final = {
    "ld-901": LD_CARD,
    "pf-901": replace(BASELINE_PF, model_underline=((2, LONG[LONG.index("the channel") :]),)),
}
OTHER_PASSAGE: Final = {**CANDIDATE, "pf-901": replace(CANDIDATE["pf-901"], model_paragraphs=(2, 3))}
"""The candidate, its PF card cut one paragraph further."""

BASELINE_F1: Final = (36 / 48 + 172 / 207) / 2
FINISHED_F1: Final = (60 / 76 + 1) / 2
CANDIDATE_F1: Final = (1 + 212 / 227) / 2


@dataclass(frozen=True)
class Arms:
    """The recorded reports by arm, and what a comparison of them needs."""

    root: Path
    reports: dict[str, list[Path]]
    options: dict[str, Any]

    def compare(self, baseline: str = "baseline", candidate: str = "candidate", **extra: Any) -> Any:
        return comparison.compare_reports(
            self.reports[baseline],
            self.reports[candidate],
            **{**self.options, "markup_formats": True, **extra},
        )

    def edited(self, arm: str, folder: Path, edit: Callable[[dict[str, Any]], None]) -> list[Path]:
        """The arm's reports with the first one edited, under their own names in `folder`."""
        folder.mkdir()
        copies = [Path(shutil.copy(path, folder / path.name)) for path in self.reports[arm]]
        report = json.loads(copies[0].read_text(encoding="utf-8"))
        edit(report)
        copies[0].write_text(json.dumps(report), encoding="utf-8")
        return copies


@pytest.fixture(scope="module")
def arms(tmp_path_factory: pytest.TempPathFactory) -> Arms:
    """The arms, told apart by their `card.markup` version: all of 1.0.0 to 1.2.0 mark these cards alike."""
    world = build_invented_world(
        tmp_path_factory.mktemp("formats"), (BASELINE_LD, BASELINE_PF), SPLIT, versions=("1.1.0", "1.1.0")
    )
    reports: dict[str, list[Path]] = {}
    recorded: tuple[tuple[str, dict[str, InventedCard] | None, str], ...] = (
        ("baseline", None, "1.1.0"),
        ("candidate", CANDIDATE, "1.0.0"),
        ("other_passage", OTHER_PASSAGE, "1.2.0"),
    )
    for arm, cards, markup in recorded:
        root = world.cassettes
        if cards is not None:
            root = record_versions(replace(world, cards=cards), world.root / arm, ("1.1.0", markup))
        folder = world.root / f"{arm}-reports"
        for sample in SAMPLES:
            versions = ["--select-version", "1.1.0", "--markup-version", markup, "--sample", str(sample)]
            where = ["--cassettes", str(root), "--reports", str(folder), "--split", "all"]
            assert harness.main(world.cli_arguments(*where, *versions)) == 0
        reports[arm] = sorted(folder.glob("*.json"))
        assert len(reports[arm]) == len(SAMPLES)
    for card in (BASELINE_LD, BASELINE_PF):
        docx = SyntheticCard(
            tag=card.need,
            short_cite="Invented 26",
            cite_rest=" [Invented, 2026]",
            body=["{warrant}"],
            underlined=(card.paragraphs[1],),
        )
        (world.fixtures / card.case_id / "team-card.docx").write_bytes(team_file([docx]))
    types = world.root / "types.json"
    cases = {case_id: {"card_type": "link", "confirmed": True} for case_id in SPLIT}
    types.write_text(json.dumps({"format": "card-span-card-types/1", "cases": cases}), encoding="utf-8")
    return Arms(
        world.root,
        reports,
        {
            "detail": [world.detail],
            "snapshots": world.snapshots,
            "fixtures": world.fixtures,
            "card_types": types,
        },
    )


def test_both_arms_marked_up_the_same_passages(arms: Arms) -> None:
    assert arms.compare()["markup_formats"]["passages"] == {
        "same": 6,
        "differ": [],
        "in_one_arm_only": [],
    }


def test_a_cut_the_arms_do_not_share_is_named_by_sample_and_case(arms: Arms) -> None:
    result = arms.compare(candidate="other_passage")

    passages = result["markup_formats"]["passages"]
    assert passages["same"] == 3
    assert passages["differ"] == [{"sample": sample, "case_ids": ["pf-901"]} for sample in SAMPLES]
    assert "different on 3 (sample 1, pf-901; sample 2, pf-901; sample 3, pf-901)" in comparison.render(
        result
    )


def test_a_cut_only_one_arm_holds_is_named_too(arms: Arms, tmp_path: Path) -> None:
    def drop_pf(report: dict[str, Any]) -> None:
        report["cards"] = [row for row in report["cards"] if row["case_ids"] != ["pf-901"]]

    arms.reports["short"] = arms.edited("candidate", tmp_path / "short", drop_pf)
    result = arms.compare(candidate="short")["markup_formats"]

    assert (result["passages"]["same"], result["passages"]["differ"]) == (5, [])
    assert result["passages"]["in_one_arm_only"] == [{"sample": 1, "case_ids": ["pf-901"]}]


def test_stretches_that_end_mid_sentence_are_counted_for_each_arm_and_the_coach(arms: Arms) -> None:
    ends = arms.compare()["markup_formats"]["ends"]

    def cell(name: str) -> tuple[int, int, int, int]:
        counted = ends[name]
        return counted["stretches"], counted["mid_sentence"], counted["long"], counted["long_mid_sentence"]

    assert cell("coach") == (2, 1, 1, 0)
    assert cell("baseline") == (6, 6, 3, 3)
    assert cell("finished") == (6, 0, 3, 0)
    assert cell("candidate") == (6, 3, 3, 0)
    assert (ends["candidate"]["rate"], ends["candidate"]["long_rate"]) == (0.5, 0.0)


def test_each_card_s_underlined_share_is_given_for_both_arms_and_the_coach(arms: Arms) -> None:
    shares = {tuple(row["case_ids"]): row for row in arms.compare()["markup_formats"]["shares"]}

    ld, pf = shares[("ld-901",)], shares[("pf-901",)]
    assert (ld["coach"], ld["baseline"], ld["candidate"]) == pytest.approx((30 / 63, 18 / 63, 30 / 63))
    assert (pf["coach"], pf["baseline"], pf["candidate"]) == pytest.approx((1, 86 / 121, 106 / 121))


def test_the_candidate_is_paired_against_the_baseline_finished_in_code(arms: Arms) -> None:
    result = arms.compare()

    against = result["markup_formats"]["against_finished"]
    fix = result["markup_formats"]["finished_against_baseline"]
    assert against["baseline_mean"] == pytest.approx(FINISHED_F1)
    assert against["candidate_mean"] == pytest.approx(CANDIDATE_F1)
    assert against["difference"] == pytest.approx(CANDIDATE_F1 - FINISHED_F1)
    assert (against["low"], against["high"]) == pytest.approx((212 / 227 - 1, 1 - 60 / 76))
    assert fix["baseline_mean"] == pytest.approx(BASELINE_F1)
    assert fix["difference"] == pytest.approx(FINISHED_F1 - BASELINE_F1)
    assert result["paired"]["underline_f1"]["difference"] == pytest.approx(CANDIDATE_F1 - BASELINE_F1)


def test_underline_precision_is_paired_with_an_interval(arms: Arms) -> None:
    """Every mark of either arm is the coach's; run the arms the other way round and it is still 1 and 1."""
    precision = arms.compare()["paired"]["underline_precision"]

    assert (precision["baseline_mean"], precision["candidate_mean"]) == pytest.approx((1, 1))
    assert (precision["low"], precision["high"]) == pytest.approx((0, 0))


def test_the_six_conditions_are_judged_over_three_samples_of_every_card(arms: Arms) -> None:
    result = arms.compare()
    formats = result["markup_formats"]

    assert formats["not_judged"] is None
    assert [clause["holds"] for clause in formats["clauses"]] == [True] * 6
    assert formats["clauses"][3]["figure"].startswith(f"{1 - 36 / 48:+.3f}"), "the held-out card alone"
    assert formats["clauses"][1]["figure"].startswith(f"{CANDIDATE_F1 - FINISHED_F1:+.3f}"), "the free fix"
    assert formats["clauses"][5]["figure"] == "0 refused, 0 with unsupported text"
    assert "All six clauses hold: the dev move may be put to the PM." in comparison.render(result)


def test_a_format_that_loses_to_the_free_fix_names_it_as_the_fallback(arms: Arms) -> None:
    """The arms the other way round: the old baseline as the candidate, against the better format."""
    formats = arms.compare("candidate", "baseline")["markup_formats"]

    assert [clause["holds"] for clause in formats["clauses"]] == [False, False, False, False, False, True]
    assert "The fallback to put to the PM is finishing each sentence in code." in formats["verdict"]


@pytest.mark.parametrize("arm", ["baseline", "candidate"])
def test_a_refused_card_scores_zero_and_marks_nothing(arms: Arms, tmp_path: Path, arm: str) -> None:
    def refuse_ld(report: dict[str, Any]) -> None:
        for row in report["cards"]:
            if row["case_ids"] == ["ld-901"]:
                row["refused"] = ["MODEL_OUTPUT_INVALID"]
                row["counts"]["refused"] = True

    arms.reports[f"refused_{arm}"] = arms.edited(arm, tmp_path / "refused", refuse_ld)
    formats = arms.compare(**{arm: f"refused_{arm}"})["markup_formats"]

    assert formats["ends"][arm]["stretches"] == 5
    against = formats["against_finished"]
    if arm == "baseline":
        assert against["baseline_mean"] == pytest.approx((60 / 76 * 2 / 3 + 1) / 2)
        assert formats["clauses"][5]["figure"].startswith("0 refused")
    else:
        assert against["candidate_mean"] == pytest.approx((2 / 3 + 212 / 227) / 2)
        assert formats["clauses"][5]["figure"].startswith("1 refused")


def test_the_conditions_are_not_judged_on_two_samples_or_one_split(arms: Arms) -> None:
    two = comparison.compare_reports(
        arms.reports["baseline"], arms.reports["candidate"][:2], **arms.options, markup_formats=True
    )
    assert two["markup_formats"]["clauses"] is None
    assert "the candidate arm has another number of ld-901, pf-901" in comparison.render(two)

    held_out = arms.compare(split="held-out")
    assert held_out["markup_formats"]["not_judged"] == (
        "they are judged on the whole golden set, not on the held-out split"
    )
    assert held_out["markup_formats"]["ends"]["baseline"]["stretches"] == 3
    assert held_out["markup_formats"]["passages"]["same"] == 3


def test_two_reports_of_one_sample_number_are_refused(arms: Arms, tmp_path: Path) -> None:
    def renumber(report: dict[str, Any]) -> None:
        report["run"]["sample"] = 2

    arms.reports["renumbered"] = arms.edited("candidate", tmp_path / "renumbered", renumber)
    with pytest.raises(SetupError, match="both sample 2"):
        arms.compare(candidate="renumbered")


def test_the_section_needs_the_detail_and_the_snapshots(arms: Arms) -> None:
    for missing in ({"detail": []}, {"snapshots": None}):
        with pytest.raises(SetupError, match="--detail and --snapshots"):
            arms.compare(**missing)


def test_the_command_prints_the_section_and_no_word_of_text(
    arms: Arms, capsys: pytest.CaptureFixture[str]
) -> None:
    arguments = ["--markup-formats", "--detail", str(arms.options["detail"][0])]
    for name in ("snapshots", "fixtures", "card_types"):
        arguments += [f"--{name.replace('_', '-')}", str(arms.options[name])]
    for arm in ("baseline", "candidate"):
        for path in arms.reports[arm]:
            arguments += [f"--{arm}", str(path)]

    assert comparison.main(arguments) == 0
    out = capsys.readouterr().out
    assert "| Baseline, sentences finished in code | 6 | 0.000 | 3 | 0.000 |" in out
    for word in ("dredging", "offshore", "pilots", "seasonal", "valley"):
        assert word not in out


# --------------------------------------------------------------------------------------------
# Two golden sets are never compared (the PM's ruling Q7)
# --------------------------------------------------------------------------------------------


def _name_set(digest: str | None) -> Callable[[dict[str, Any]], None]:
    def edit(report: dict[str, Any]) -> None:
        report["run"].pop("golden_set")
        if digest is not None:
            report["run"]["golden_set"] = digest

    return edit


@pytest.mark.parametrize("arm", ["baseline", "candidate"])
@pytest.mark.parametrize("named", [None, GOLDEN_SETS[1]])
def test_reports_of_two_golden_sets_are_refused_and_no_set_named_is_version_one(
    arms: Arms, tmp_path: Path, arm: str, named: str | None
) -> None:
    """One report of one arm is enough, with the local folders or without."""
    arms.reports["old"] = arms.edited(arm, tmp_path / "old", _name_set(named))
    for extra in ({}, {"detail": [], "snapshots": None, "markup_formats": False}):
        with pytest.raises(SetupError, match=r"different golden sets.*version 1"):
            arms.compare(**{arm: "old"}, **extra)


def _split_of(digest: str | None) -> Callable[[dict[str, Any]], None]:
    def edit(report: dict[str, Any]) -> None:
        report["run"]["split_digest"] = digest

    return edit


@pytest.mark.parametrize("arm", ["baseline", "candidate"])
@pytest.mark.parametrize("digest", ["e" * 64, None])
def test_reports_of_two_splits_are_refused(arms: Arms, tmp_path: Path, arm: str, digest: str | None) -> None:
    """The golden set's digest leaves the split out, so its own digest is compared beside it (the PM's
    ruling of 2026-12-22)."""
    arms.reports["moved"] = arms.edited(arm, tmp_path / "moved", _split_of(digest))
    for extra in ({}, {"detail": [], "snapshots": None, "markup_formats": False}):
        with pytest.raises(SetupError, match="different dev and held-out splits"):
            arms.compare(**{arm: "moved"}, **extra)


def test_a_detail_is_not_read_against_other_card_types_than_its_report_s(arms: Arms, tmp_path: Path) -> None:
    """The same cards and marks, one card of another type in the checkout."""
    document = json.loads(Path(arms.options["card_types"]).read_text(encoding="utf-8"))
    document["cases"]["ld-901"]["card_type"] = "uniqueness"
    types = tmp_path / "types.json"
    types.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(SetupError, match="and this checkout holds"):
        arms.compare(card_types=types)


def test_a_detail_is_not_read_against_another_set_than_its_report_s(arms: Arms, tmp_path: Path) -> None:
    """Both reports of version 1, over a checkout that holds another set: their scores still compare, and
    their marks do not, since the coach's marks in the checkout are not the ones they were scored on."""
    old = {}
    for arm in ("baseline", "candidate"):
        old[arm] = arms.edited(arm, tmp_path / arm, _name_set(GOLDEN_SETS[1]))[:1]
    options = {**arms.options, "detail": [], "snapshots": None}

    assert comparison.compare_reports(old["baseline"], old["candidate"], **options)["cards"] == 2
    with pytest.raises(SetupError, match="scored on version 1 of the golden set, and this checkout holds"):
        comparison.compare_reports(old["baseline"], old["candidate"], **arms.options)
