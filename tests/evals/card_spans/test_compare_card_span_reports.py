"""`scripts/compare_card_span_reports.py` end to end, over the invented corpus (v1-e09-t15).

Two arms on the same two dev cards, as in `test_round_summary.py`: a 1.0.0 baseline whose LD card
is two passages with an edge inside a word each, and a 1.1.0 round that snaps them to whole words.
Every figure is worked out by hand from the invented paragraphs
(`docs/process/working-agreements.md` §6).

Both arms are runs from before v1-e09-t43, which left a cut's passages apart; the committed 1.0.0 and
1.1.0 reports are such runs. Every figure:

* **LD** ("The subsidy program added twelve hundred seasonal jobs across the valley.", 63 scored
  characters, 11 words, all the coach's selection). The model selects 53 characters at 1.0.0 and 56
  at 1.1.0, all the coach's: selection F1 106/116, then 112/119. In words, both runs hold 10 of the
  11 ("subsidy" is out; "The" is 2 or 3 of its 3 characters and "program" 5 or 7 of its 7, at least
  half): F1 20/21 in both. The coach and the model underline "added twelve hundred seasonal jobs" (30
  characters, 5 words).
* **PF** (paragraph 2, 64 characters and 11 words, is the coach's; the model selects paragraphs 2 and
  3, 117 characters and 21 words). Selection F1 128/181 in characters, 11/16 in words. The coach
  underlines 48 characters (9 words); the model 28 of them (5 words) and 26 more (5): underline
  recall 28/48, F1 56/102 in characters and 10/19 in words.

The two arms differ only in LD's characters, so only selection F1 moves, by (112/119 - 106/116) / 2.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.corpus import SetupError
from tests.evals.card_spans.invented_corpus import (
    BASELINE_VERSIONS,
    LD_INSIDE_WORDS_CARD,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
    record_versions,
)
from tests.fixtures.card.card_world import passages_left_apart
from tests.golden.synthetic_team_files import SyntheticCard, team_file

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402
import run_card_span_eval as harness  # noqa: E402

BASELINE_STEM: Final = "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6"
ROUND_STEM: Final = "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev"
BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}
LD_F1: Final = (106 / 116, 112 / 119)
PF_F1: Final = 128 / 181
INVENTED_WORDS: Final = ("subsidy", "seasonal", "dredging", "offshore", "Pilots", "countryside", "sediment")


def _team_cards(world: InventedWorld) -> None:
    """Each case's coach card as a team file: LD's is its paragraph, which the page holds whole; PF's
    adds "Pilots logged seven missed tides." (29 scored characters), which the page does not hold."""
    cards = {
        "ld-901": SyntheticCard(
            tag="Orchard subsidies raise rural employment",
            short_cite="Invented 26",
            cite_rest=" [Invented, 2026]",
            body=["The subsidy program {warrant} across the valley."],
            underlined=("added twelve hundred seasonal jobs",),
        ),
        "pf-901": SyntheticCard(
            tag="Harbor dredging protects shipping lanes",
            short_cite="Invented 26",
            cite_rest=" [Invented, 2026]",
            body=["Without dredging the channel narrows and {warrant}. Pilots logged seven missed tides."],
            underlined=("cargo vessels must wait offshore",),
        ),
    }
    for case_id, card in cards.items():
        (world.fixtures / case_id / "team-card.docx").write_bytes(team_file([card]))


def _card_types(world: InventedWorld) -> Path:
    path = world.root / "card_types.json"
    document = {
        "format": "card-span-card-types/1",
        "cases": {
            "ld-901": {"card_type": "link", "confirmed": True},
            "pf-901": {"card_type": "answers", "confirmed": False},
        },
    }
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def arms(tmp_path_factory: pytest.TempPathFactory) -> tuple[InventedWorld, Path, Path, Path]:
    with passages_left_apart():
        world = build_invented_world(
            tmp_path_factory.mktemp("arms"),
            (LD_INSIDE_WORDS_CARD, PF_CARD),
            BOTH_DEV,
            versions=BASELINE_VERSIONS,
            card_types={"ld-901": "link", "pf-901": "answers"},
        )
        assert (
            harness.main(
                world.cli_arguments(
                    "--split", "all", "--select-version", "1.0.0", "--markup-version", "1.0.0"
                )
            )
            == 0
        )
        root = record_versions(world, world.root / "round-cassettes", ("1.1.0", "1.1.0"))
        assert (
            harness.main(
                world.cli_arguments(
                    "--cassettes", str(root), "--select-version", "1.1.0", "--markup-version", "1.1.0"
                )
            )
            == 0
        )
    _team_cards(world)
    return (
        world,
        world.reports / f"{BASELINE_STEM}.json",
        world.reports / f"{ROUND_STEM}.json",
        _card_types(world),
    )


def _compare(arms: tuple[InventedWorld, Path, Path, Path], *, local: bool = True) -> dict[str, Any]:
    world, baseline, candidate, types = arms
    options: dict[str, Any] = {"detail": [world.detail], "snapshots": world.snapshots} if local else {}
    return comparison.compare_reports(
        [baseline], [candidate], fixtures=world.fixtures, card_types=types, **options
    )


def test_selection_f1_is_paired_on_both_cards_and_its_interval_holds_zero(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    """Two articles: a resample is LD twice (the whole LD gain), LD and PF (half of it) or PF twice (0)."""
    result = _compare(arms)
    selection = result["paired"]["selection_f1"]
    gain = LD_F1[1] - LD_F1[0]

    assert (result["cards"], result["articles"]) == (2, 2)
    assert selection["baseline_mean"] == pytest.approx((LD_F1[0] + PF_F1) / 2)
    assert selection["candidate_mean"] == pytest.approx((LD_F1[1] + PF_F1) / 2)
    assert selection["difference"] == pytest.approx(gain / 2)
    assert (selection["low"], selection["high"]) == (pytest.approx(0.0), pytest.approx(gain))
    assert selection["resolved"] is False


def test_underline_recall_and_f1_are_paired_and_do_not_move(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    paired = _compare(arms)["paired"]

    for name, value in (("underline_recall", (1 + 28 / 48) / 2), ("underline_f1", (1 + 56 / 102) / 2)):
        assert paired[name]["baseline_mean"] == pytest.approx(value)
        assert paired[name]["candidate_mean"] == pytest.approx(value)
        assert paired[name]["difference"] == pytest.approx(0.0)


def test_token_level_f1_is_paired_beside_the_character_level_and_sees_no_gain(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    """The snap moves LD's characters but not which of its words are selected."""
    paired = _compare(arms)["paired"]

    assert paired["token_selection_f1"]["baseline_mean"] == pytest.approx((20 / 21 + 11 / 16) / 2)
    assert paired["token_selection_f1"]["difference"] == pytest.approx(0.0)
    assert paired["token_underline_f1"]["candidate_mean"] == pytest.approx((1 + 10 / 19) / 2)


def test_the_underline_ratio_is_each_arm_s_median_beside_the_coach_s(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    """LD: 30 of 53 (then 56) against the coach's 30 of 63; PF: 54 of 117 against 48 of 64. Two cards,
    so each median is the mean of the two."""
    ratio = _compare(arms)["underline_ratio"]

    assert ratio["coach_share"] == pytest.approx((30 / 63 + 48 / 64) / 2)
    assert ratio["baseline"]["model_share"] == pytest.approx((30 / 53 + 54 / 117) / 2)
    assert ratio["candidate"]["model_share"] == pytest.approx((30 / 56 + 54 / 117) / 2)
    assert ratio["baseline"]["ratio"] == pytest.approx(((30 / 53) / (30 / 63) + (54 / 117) / (48 / 64)) / 2)


def test_each_arm_is_broken_down_by_card_type_with_its_role_agreement(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    """Every invented answer guesses "link": right for the LD card (a link), and the PF card is an
    answers card, which no role names."""
    result = _compare(arms)
    baseline = result["by_type"]["baseline"]

    assert list(baseline) == ["link", "answers"]
    assert (baseline["link"]["n"], baseline["link"]["confirmed"]) == (1, 1)
    assert baseline["link"]["selection_f1"] == pytest.approx(LD_F1[0])
    assert baseline["link"]["token_selection_f1"] == pytest.approx(20 / 21)
    assert (baseline["answers"]["n"], baseline["answers"]["confirmed"]) == (1, 0)
    assert result["by_type"]["candidate"]["link"]["selection_f1"] == pytest.approx(LD_F1[1])
    for arm in ("baseline", "candidate"):
        roles = result["roles"][arm]
        assert (roles["agreed"], roles["nameable"], roles["not_nameable"], roles["rate"]) == (1, 1, 1, 1.0)
    assert result["card_types"] == {"cards": 2, "confirmed": 1}


def test_extraction_miss_counts_the_coach_text_the_snapshot_does_not_hold(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    """LD's 63 characters are all on the page; PF's 64 are, and its 29 added are not: 29 of 156."""
    miss = _compare(arms)["extraction_miss"]

    assert [
        (row["case_ids"], row["coach_characters"], row["missing_characters"]) for row in miss["cards"]
    ] == [
        (["ld-901"], 63, 0),
        (["pf-901"], 93, 29),
    ]
    assert (miss["coach_characters"], miss["missing_characters"]) == (156, 29)
    assert miss["share"] == pytest.approx(29 / 156)


def test_without_the_local_folders_only_the_report_measures_are_given(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    result = _compare(arms, local=False)

    assert set(result["paired"]) == {
        "selection_f1",
        "underline_precision",
        "underline_recall",
        "underline_f1",
    }
    assert result["roles"] == {"baseline": None, "candidate": None}
    assert result["extraction_miss"] is None
    assert "token_selection_f1" not in result["by_type"]["baseline"]["link"]


def test_the_printed_comparison_holds_scores_counts_types_and_case_ids_only(
    arms: tuple[InventedWorld, Path, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    world, baseline, candidate, types = arms
    arguments = [
        "--baseline",
        str(baseline),
        "--candidate",
        str(candidate),
        "--detail",
        str(world.detail),
        "--snapshots",
        str(world.snapshots),
        "--fixtures",
        str(world.fixtures),
        "--card-types",
        str(types),
    ]
    assert comparison.main(arguments) == 0
    out = capsys.readouterr().out

    assert "| Selection F1 |" in out
    assert "ld-901" in out
    assert "| answers |" in out
    assert "1 of 2 cards' types confirmed by the coach" in out
    for word in INVENTED_WORDS:
        assert word not in out


def test_a_report_that_cannot_be_read_or_arms_with_no_card_in_common_stop_with_exit_two(
    arms: tuple[InventedWorld, Path, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    world, baseline, _, types = arms
    folders = ["--fixtures", str(world.fixtures), "--card-types", str(types)]
    assert (
        comparison.main(["--baseline", str(baseline), "--candidate", str(world.root / "none.json"), *folders])
        == 2
    )
    assert "none.json" in capsys.readouterr().err

    held_out_only = world.root / "held-out-only.json"
    report = json.loads(baseline.read_text(encoding="utf-8"))
    report["cards"] = [{**row, "split": "held-out"} for row in report["cards"]]
    held_out_only.write_text(json.dumps(report), encoding="utf-8")
    arguments = ["--baseline", str(held_out_only), "--candidate", str(baseline), "--split", "dev", *folders]
    assert comparison.main(arguments) == 2
    assert "no card" in capsys.readouterr().err


# --------------------------------------------------------------------------------------------
# The committed reports
# --------------------------------------------------------------------------------------------

COMMITTED: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
HYBRID: Final = (
    COMMITTED / "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json"
)
SONNET_4_6_HELD_OUT: Final = (
    COMMITTED / "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json"
)


def test_the_paired_difference_on_the_committed_held_out_reports_is_the_difference_of_their_headlines() -> (
    None
):
    """The paired mean difference is the difference of the two macro means, as each report gives it."""
    result = comparison.compare_reports([SONNET_4_6_HELD_OUT], [HYBRID], split="held-out")
    selection = result["paired"]["selection_f1"]

    def headline(path: Path) -> float:
        report = json.loads(path.read_text(encoding="utf-8"))
        return report["aggregates"]["held-out"]["overall"]["macro"]["selection_f1"]

    assert result["cards"] == 10
    assert selection["baseline_mean"] == pytest.approx(headline(SONNET_4_6_HELD_OUT))
    assert selection["candidate_mean"] == pytest.approx(headline(HYBRID))
    assert selection["difference"] == pytest.approx(headline(HYBRID) - headline(SONNET_4_6_HELD_OUT))
    assert selection["low"] < selection["difference"] < selection["high"]


def test_a_detail_from_another_run_than_its_report_is_refused(
    arms: tuple[InventedWorld, Path, Path, Path], tmp_path: Path
) -> None:
    """The model's answers must be the ones the report scored: a detail whose scores differ is not."""
    world, baseline, candidate, types = arms
    other = tmp_path / "golden-eval"
    shutil.copytree(world.detail, other)
    detail_file = other / BASELINE_STEM / "detail.json"
    detail = json.loads(detail_file.read_text(encoding="utf-8"))
    detail["cards"][0]["scores"]["selection_f1"] = 0.5
    detail_file.write_text(json.dumps(detail), encoding="utf-8")

    with pytest.raises(SetupError, match="not of the run"):
        comparison.compare_reports(
            [baseline],
            [candidate],
            detail=[other],
            snapshots=world.snapshots,
            fixtures=world.fixtures,
            card_types=types,
        )


def test_the_coach_s_text_is_split_at_its_omission_markers_in_comparison_form() -> None:
    stretches = comparison.coach_stretches("Alpha beta … gamma “delta”", ["…", "..."])

    assert [stretch.text for stretch in stretches] == ["alphabeta", 'gamma"delta"']
    assert [len(stretch.word_ends) for stretch in stretches] == [2, 2]


def test_a_refused_card_scores_zero_in_words_whatever_its_detail_holds(
    arms: tuple[InventedWorld, Path, Path, Path], tmp_path: Path
) -> None:
    """As in characters, a refused card's marks are not scored: LD refused leaves PF's 11/16 alone."""
    world, baseline, candidate, types = arms
    refused = tmp_path / baseline.name
    report = json.loads(baseline.read_text(encoding="utf-8"))
    for row in report["cards"]:
        if row["case_ids"] == ["ld-901"]:
            row["refused"] = ["MODEL_OUTPUT_INVALID"]
            row["counts"]["refused"] = True
    refused.write_text(json.dumps(report), encoding="utf-8")

    result = comparison.compare_reports(
        [refused],
        [candidate],
        detail=[world.detail],
        snapshots=world.snapshots,
        fixtures=world.fixtures,
        card_types=types,
    )
    assert result["paired"]["token_selection_f1"]["baseline_mean"] == pytest.approx((0 + 11 / 16) / 2)
    assert result["paired"]["selection_f1"]["baseline_mean"] == pytest.approx((0 + PF_F1) / 2)


def test_a_comparison_whose_types_are_all_confirmed_calls_none_a_proposal(
    arms: tuple[InventedWorld, Path, Path, Path],
) -> None:
    result = _compare(arms, local=False)
    assert "the rest are proposals" in comparison.render(result)

    result["card_types"] = {"cards": 2, "confirmed": 2}
    out = comparison.render(result)
    assert "2 of 2 cards' types confirmed by the coach. Each cell" in out
    assert "proposal" not in out
