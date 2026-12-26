"""The round summary: the keep rule's verdict and the five shape targets (v1-e09-t09, ruling 3).

The keep rule is the PM's ruling 6 of 2026-12-03: on dev, against the Sonnet 4.6 baseline's dev
aggregate, a round is kept when macro selection F1 and pooled read-text completeness both rise,
`unsupported_text_rate` is 0 and no card is refused; a later round replaces a kept one only by beating
it on both. The end-to-end case runs over the invented corpus, every figure counted by hand from its
paragraphs (`docs/process/working-agreements.md` §6).
"""

from __future__ import annotations

import json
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

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import card_span_round_summary as summary  # noqa: E402
import run_card_span_eval as harness  # noqa: E402


def _report(f1: float, completeness: float, unsupported: float = 0.0, refused: int = 0) -> dict[str, Any]:
    """The parts of a report the keep rule reads, written out by hand."""
    return {
        "unsupported_text_rate": unsupported,
        "aggregates": {
            "dev": {
                "overall": {
                    "refused": refused,
                    "macro": {"selection_f1": f1},
                    "micro": {"read_text_completeness": completeness},
                }
            }
        },
    }


BASELINE: Final = _report(0.3618811299356162, 0.3584905660377358)
"""The committed Sonnet 4.6 baseline's dev aggregate, as the report holds it."""


def test_the_baseline_figures_are_the_committed_report_s() -> None:
    committed = json.loads(summary.DEFAULT_BASELINE.read_text(encoding="utf-8"))
    dev = committed["aggregates"]["dev"]["overall"]
    assert dev["macro"]["selection_f1"] == BASELINE["aggregates"]["dev"]["overall"]["macro"]["selection_f1"]
    assert (
        dev["micro"]["read_text_completeness"]
        == (BASELINE["aggregates"]["dev"]["overall"]["micro"]["read_text_completeness"])
    )


@pytest.mark.parametrize(
    ("round_report", "kept"),
    [
        (_report(0.40, 0.40), True),
        (_report(0.3618811299356162, 0.40), False),  # F1 equal is not a rise
        (_report(0.40, 0.3584905660377358), False),  # completeness equal is not a rise
        (_report(0.40, 0.30), False),
        (_report(0.30, 0.40), False),
        (_report(0.40, 0.40, unsupported=0.05), False),
        (_report(0.40, 0.40, refused=1), False),
    ],
)
def test_a_round_is_kept_only_when_f1_and_completeness_rise_with_nothing_unsupported_or_refused(
    round_report: dict[str, Any], kept: bool
) -> None:
    assert summary.keep_verdict(round_report, BASELINE)["kept"] is kept


@pytest.mark.parametrize(
    ("later", "replaces"),
    [
        (_report(0.45, 0.45), True),
        (_report(0.45, 0.39), False),  # beats the kept round on F1 only
        (_report(0.39, 0.45), False),  # on completeness only
        (_report(0.40, 0.40), False),  # ties it
        (_report(0.50, 0.50, refused=1), False),  # not itself kept
    ],
)
def test_a_later_round_replaces_a_kept_one_only_by_beating_it_on_both(
    later: dict[str, Any], replaces: bool
) -> None:
    assert summary.replaces_kept(later, _report(0.40, 0.40), BASELINE) is replaces


# --------------------------------------------------------------------------------------------
# Against the kept round, card by card, and the markup span count (the PM's ruling B of 2026-12-04)
# --------------------------------------------------------------------------------------------


def _cards(**f1: float) -> dict[str, Any]:
    """A report's dev rows with these selection F1s, written out by hand; keys are case ids."""
    return {
        "cards": [
            {"case_ids": [case_id.replace("_", "-")], "split": "dev", "scores": {"selection_f1": value}}
            for case_id, value in f1.items()
        ]
    }


def test_each_dev_card_is_improved_unchanged_or_dropped_against_the_kept_round() -> None:
    changes = summary.card_changes(
        _cards(pf_027=0.30, ld_016=0.10, policy_003=0.40), _cards(ld_016=0.10, pf_027=0.24, policy_003=0.45)
    )
    assert changes == [
        {"case_id": "ld-016", "kept": 0.10, "round": 0.10, "change": "unchanged"},
        {"case_id": "pf-027", "kept": 0.24, "round": 0.30, "change": "improved"},
        {"case_id": "policy-003", "kept": 0.45, "round": 0.40, "change": "dropped"},
    ]


def test_a_card_the_kept_round_has_not_got_stops_the_comparison() -> None:
    with pytest.raises(SetupError, match="pf-010"):
        summary.card_changes(_cards(ld_016=0.1, pf_010=0.2), _cards(ld_016=0.1))


def _marked(underline: int, highlight: int) -> dict[str, Any]:
    return {"model": {"underline": [[i, i + 1] for i in range(underline)], "highlight": [[0, 1]] * highlight}}


def test_a_card_s_spans_are_its_underlines_and_highlights_and_the_limit_is_named() -> None:
    """60 + 40 is the limit of 100; 59 + 40 is one under it."""
    detail = {
        "ld-017": _marked(60, 40),
        "pf-033": _marked(59, 40),
        "pf-004": _marked(60, 40),
        "x-1": _marked(3, 1),
    }
    counts = summary.span_counts(detail, ["ld-017", "pf-004", "pf-033"], "1.1.0")
    assert counts == {
        "most": 100,
        "most_cards": ["ld-017", "pf-004"],
        "at_limit": ["ld-017", "pf-004"],
        "limit": 100,
    }
    assert summary.span_counts(detail, ["pf-033"], "1.1.0")["at_limit"] == []


@pytest.mark.parametrize("markup_version", ["1.0.0", "1.1.0", "1.2.0"])
def test_a_round_before_card_markup_1_3_0_is_counted_against_its_limit_of_100(markup_version: str) -> None:
    """Those versions tell the model 100 spans, so 100 is their limit whatever the schema allows now."""
    counts = summary.span_counts({"ld-017": _marked(60, 40)}, ["ld-017"], markup_version)
    assert (counts["at_limit"], counts["limit"]) == (["ld-017"], 100)


@pytest.mark.parametrize("markup_version", ["1.3.0", "1.10.0", "2.0.0"])
def test_a_round_from_card_markup_1_3_0_is_counted_against_300(markup_version: str) -> None:
    """From 1.3.0 the limit is 300 (v1-e09-t13): 200 + 99 is one under it, 200 + 100 at it."""
    detail = {"ld-017": _marked(200, 100), "pf-033": _marked(200, 99), "pf-004": _marked(60, 40)}
    counts = summary.span_counts(detail, ["ld-017", "pf-004", "pf-033"], markup_version)
    assert (counts["most"], counts["at_limit"], counts["limit"]) == (300, ["ld-017"], 300)


# --------------------------------------------------------------------------------------------
# End to end over the invented corpus: a 1.0.0 baseline and a 1.1.0 round
# --------------------------------------------------------------------------------------------

BASELINE_STEM: Final = "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6"
ROUND_STEM: Final = "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev"
BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}


@pytest.fixture
def rounds(tmp_path: Path) -> tuple[InventedWorld, Path, Path]:
    """The LD card answering inside two words and the PF card, both dev: the baseline (all) at 1.0.0,
    and round one (dev) at 1.1.0 from its own cassette root. Both ran before v1-e09-t43, as the committed
    baseline and round one did: a cut's passages are left apart."""
    with passages_left_apart():
        world = build_invented_world(
            tmp_path, (LD_INSIDE_WORDS_CARD, PF_CARD), BOTH_DEV, versions=BASELINE_VERSIONS
        )
        assert (
            harness.main(
                world.cli_arguments(
                    "--split", "all", "--select-version", "1.0.0", "--markup-version", "1.0.0"
                )
            )
            == 0
        )
        root = record_versions(
            world, tmp_path / "golden-cassettes-card-prompts" / "round", ("1.1.0", "1.1.0")
        )
        assert (
            harness.main(
                world.cli_arguments(
                    "--cassettes", str(root), "--select-version", "1.1.0", "--markup-version", "1.1.0"
                )
            )
            == 0
        )
    return world, world.reports / f"{ROUND_STEM}.json", world.reports / f"{BASELINE_STEM}.json"


def _summarize(world: InventedWorld, round_report: Path, baseline: Path, **options: Any) -> dict[str, Any]:
    return summary.summarize(
        round_report,
        baseline,
        detail=world.detail,
        fixtures=world.fixtures,
        snapshots=world.snapshots,
        **options,
    )


def test_the_keep_rule_reads_both_reports_dev_aggregates(rounds: tuple[InventedWorld, Path, Path]) -> None:
    """Selection F1 per card, by hand (precision 1 on LD, recall 1 on PF):

    * LD, 1.0.0: 53 of the coach's 63, F1 106/116; 1.1.0, snapped: 56 of 63, F1 112/119.
    * PF, either: 64 of the model's 117, all of the coach's 64, F1 128/181.

    The one read stretch (LD's "twelve hundred seasonal jobs") is under the model's underlining in
    both, so pooled completeness is 1 against 1: no rise, and the round is not kept.
    """
    world, round_report, baseline = rounds
    keep = _summarize(world, round_report, baseline)["keep"]

    assert keep["selection_f1"]["baseline"] == pytest.approx((106 / 116 + 128 / 181) / 2)
    assert keep["selection_f1"]["round"] == pytest.approx((112 / 119 + 128 / 181) / 2)
    assert keep["selection_f1"]["rises"] is True
    assert (keep["read_text_completeness"]["baseline"], keep["read_text_completeness"]["round"]) == (1.0, 1.0)
    assert keep["read_text_completeness"]["rises"] is False
    assert (keep["unsupported_text_rate"], keep["refused"]) == (0.0, 0)
    assert keep["kept"] is False


def test_the_shape_targets_are_counted_on_the_round_s_dev_cards(
    rounds: tuple[InventedWorld, Path, Path],
) -> None:
    """By hand, in scored characters (no spaces):

    * tags: the coach's (the needs) 36 and 35; the model's 37 ("Farm aid brings more work to the
      countryside") and 38 ("Clearing sediment keeps freight routes open") in both runs;
    * cut, as a share of the coach's: LD 53/63 at 1.0.0 and 56/63 at 1.1.0, PF 117/64;
    * highlight, as a share of the cut: the coach's LD 25/63, PF 0/64; the model's "seasonal jobs" (12)
      of LD's 53 or 56, and "wait offshore" (12) of PF's 117;
    * LD's two passages meet inside words at 1.0.0 ("Th|e", "pr|ogram"), and the 1.1.0 snap moved both edges.
    """
    world, round_report, baseline = rounds
    shape = _summarize(world, round_report, baseline)["shape"]

    assert shape["coach"]["tag_scored_characters"] == 35.5
    assert shape["coach"]["highlight_share"] == pytest.approx((25 / 63 + 0 / 64) / 2)
    assert shape["coach"]["inside_word"] == []
    for run in ("baseline", "round"):
        assert shape[run]["tag_scored_characters"] == 37.5
        assert shape[run]["no_overlap"] == []
    assert shape["baseline"]["cut_share"] == pytest.approx((53 / 63 + 117 / 64) / 2)
    assert shape["round"]["cut_share"] == pytest.approx((56 / 63 + 117 / 64) / 2)
    assert shape["baseline"]["highlight_share"] == pytest.approx((12 / 53 + 12 / 117) / 2)
    assert shape["round"]["highlight_share"] == pytest.approx((12 / 56 + 12 / 117) / 2)
    assert shape["baseline"]["inside_word"] == ["ld-901"]
    assert shape["round"]["inside_word"] == []
    assert (shape["baseline"]["snap_moved"], shape["baseline"]["snap_moved_cards"]) == (0, [])
    assert (shape["round"]["snap_moved"], shape["round"]["snap_moved_cards"]) == (2, ["ld-901"])


def test_a_detail_written_before_the_snap_counts_no_moved_boundaries_as_unknown(
    rounds: tuple[InventedWorld, Path, Path],
) -> None:
    """v1-e09-t08's replays wrote the committed baselines' detail before the snap existed."""
    world, round_report, baseline = rounds
    detail_file = world.detail / BASELINE_STEM / "detail.json"
    detail = json.loads(detail_file.read_text(encoding="utf-8"))
    for row in detail["cards"]:
        del row["snap_moved_boundaries"]
    detail_file.write_text(json.dumps(detail), encoding="utf-8")

    shape = _summarize(world, round_report, baseline)["shape"]
    assert (shape["baseline"]["snap_moved"], shape["baseline"]["snap_moved_cards"]) == (None, [])


def test_a_kept_round_named_beside_it_is_compared_on_both(rounds: tuple[InventedWorld, Path, Path]) -> None:
    world, round_report, baseline = rounds
    assert _summarize(world, round_report, baseline, kept=round_report)["replaces"] is False
    assert _summarize(world, round_report, baseline)["replaces"] is None


def test_the_printed_summary_holds_counts_and_case_ids_only(
    rounds: tuple[InventedWorld, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    world, round_report, baseline = rounds
    arguments = [
        str(round_report),
        "--baseline",
        str(baseline),
        "--detail",
        str(world.detail),
        "--fixtures",
        str(world.fixtures),
        "--snapshots",
        str(world.snapshots),
    ]
    assert summary.main(arguments) == 0
    out = capsys.readouterr().out

    assert "verdict: NOT KEPT" in out
    assert "inside a word: baseline ld-901; round none" in out
    for word in ("seasonal", "offshore", "subsidy", "countryside", "sediment", "Orchard", "Harbor"):
        assert word not in out


def test_a_round_report_with_no_detail_beside_it_stops_with_exit_two(
    rounds: tuple[InventedWorld, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    world, round_report, baseline = rounds
    arguments = [str(round_report), "--baseline", str(baseline), "--detail", str(world.root / "nowhere")]
    folders = ["--fixtures", str(world.fixtures), "--snapshots", str(world.snapshots)]
    assert summary.main([*arguments, *folders]) == 2
    assert "no local detail" in capsys.readouterr().err


def test_the_round_is_compared_with_the_kept_round_card_by_card(
    rounds: tuple[InventedWorld, Path, Path],
) -> None:
    """The baseline stands in for the kept round: LD rises from 106/116 to 112/119, PF holds at 128/181."""
    world, round_report, baseline = rounds
    changes = _summarize(world, round_report, baseline, kept=baseline)["against_kept"]
    assert [(row["case_id"], row["change"]) for row in changes] == [
        ("ld-901", "improved"),
        ("pf-901", "unchanged"),
    ]
    assert changes[0]["kept"] == pytest.approx(106 / 116)
    assert changes[0]["round"] == pytest.approx(112 / 119)
    assert changes[1]["kept"] == changes[1]["round"] == pytest.approx(128 / 181)
    assert _summarize(world, round_report, baseline)["against_kept"] is None


def test_the_spans_and_the_run_s_calls_repairs_and_cost_are_counted(
    rounds: tuple[InventedWorld, Path, Path],
) -> None:
    """By hand: LD answers one underline and one highlight (2 spans), PF two underlines and one
    highlight (3); each card is one card.select and one card.markup call, none repaired."""
    world, round_report, baseline = rounds
    result = _summarize(world, round_report, baseline)
    assert result["spans"] == {"most": 3, "most_cards": ["pf-901"], "at_limit": [], "limit": 100}
    totals = json.loads(round_report.read_text(encoding="utf-8"))["totals"]
    assert result["run"] == {"calls": 4, "repairs": 0, "cost_usd": totals["cost_usd"]}


def test_the_printed_summary_names_each_card_against_the_kept_round_and_the_spans(
    rounds: tuple[InventedWorld, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    world, round_report, baseline = rounds
    folders = [
        "--detail",
        str(world.detail),
        "--fixtures",
        str(world.fixtures),
        "--snapshots",
        str(world.snapshots),
    ]
    assert (
        summary.main([str(round_report), "--baseline", str(baseline), "--kept", str(baseline), *folders]) == 0
    )
    out = capsys.readouterr().out

    assert f"Against the kept round {BASELINE_STEM}, card by card (selection F1)" in out
    assert "  ld-901: kept 0.9138, round 0.9412, improved" in out
    assert "  pf-901: kept 0.7072, round 0.7072, unchanged" in out
    assert "  improved 1, unchanged 1, dropped 0" in out
    assert "  most on any card: 3, on pf-901; at the 100-span limit: none" in out
    assert "  4 calls, 0 repairs" in out


def test_without_a_kept_round_no_card_by_card_comparison_is_printed(
    rounds: tuple[InventedWorld, Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    world, round_report, baseline = rounds
    folders = [
        "--detail",
        str(world.detail),
        "--fixtures",
        str(world.fixtures),
        "--snapshots",
        str(world.snapshots),
    ]
    assert summary.main([str(round_report), "--baseline", str(baseline), *folders]) == 0
    out = capsys.readouterr().out
    assert "Against the kept round" not in out
    assert "most on any card: 3, on pf-901" in out


def test_the_spans_are_counted_on_the_round_s_detail_not_the_baseline_s(
    rounds: tuple[InventedWorld, Path, Path],
) -> None:
    """Give the baseline's LD card 5 more underlines: the round still counts its own 2 and 3."""
    world, round_report, baseline = rounds
    detail_file = world.detail / BASELINE_STEM / "detail.json"
    detail = json.loads(detail_file.read_text(encoding="utf-8"))
    for row in detail["cards"]:
        if row["case_ids"] == ["ld-901"]:
            row["model"]["underline"] += [[0, 1]] * 5
    detail_file.write_text(json.dumps(detail), encoding="utf-8")

    assert _summarize(world, round_report, baseline)["spans"]["most_cards"] == ["pf-901"]
