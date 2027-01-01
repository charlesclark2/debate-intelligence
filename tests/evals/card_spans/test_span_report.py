"""The eval report: aggregates, the unsupported-text failure, and what it never holds (v1-e09-t03).

Three invented cards, their counts chosen so every aggregate can be worked out by hand; the working is
in each test. The PM's ruling of 2026-12-02: macro (mean per card) is the headline with micro beside
it, `n` counts distinct cards, a duplicate pair is one card, refusals score 0 and are counted, and any
unsupported text fails the run.
"""

from __future__ import annotations

import copy
import json
from dataclasses import replace
from typing import Any, Final

import pytest
from tests.evals.card_spans.metrics import METRICS, CaseCounts
from tests.evals.card_spans.report import (
    REPORT_FORMAT,
    CardResult,
    RunInfo,
    aggregate,
    build_report,
    exit_status,
    measurements,
    render_markdown,
    report_stem,
    reproduces,
)

#: Selection P 2/4, R 2/2; underline P 1/2, R 1/4; read stretches 1 of 2 covered; direct.
LD_DEV: Final = CardResult(
    case_ids=("ld-901",),
    event="LD",
    source_type="news",
    split="dev",
    counts=CaseCounts(
        selection_both=2,
        selection_model=4,
        selection_coach=2,
        underline_both=1,
        underline_model=2,
        underline_coach=4,
        underline_coach_in_selection=4,
        read_stretches=2,
        read_stretches_covered=1,
        need_alignment_direct=True,
    ),
    evidence_characters=100,
    need_alignment="direct",
    calls=2,
    input_tokens=1000,
    output_tokens=200,
    cost_usd=0.002,
)

#: Selection P 6/6, R 6/12; underline P 3/3, R 3/6; no highlight; partial.
PF_DEV: Final = CardResult(
    case_ids=("pf-901",),
    event="PF",
    source_type="journal",
    split="dev",
    counts=CaseCounts(
        selection_both=6,
        selection_model=6,
        selection_coach=12,
        underline_both=3,
        underline_model=3,
        underline_coach=6,
        underline_coach_in_selection=3,
    ),
    evidence_characters=50,
    need_alignment="partial",
    calls=3,
    repairs=1,
    input_tokens=500,
    output_tokens=100,
    cost_usd=0.001,
)

#: The duplicate pair, refused: one card, two case IDs, scored 0 everywhere.
POLICY_HELD_OUT: Final = CardResult(
    case_ids=("policy-901", "policy-902"),
    event="Policy",
    source_type="think tank",
    split="held-out",
    counts=CaseCounts(selection_coach=10, underline_coach=5, read_stretches=1, refused=True),
    refused=("MODEL_OUTPUT_INVALID",),
    calls=2,
    repairs=1,
    input_tokens=300,
    output_tokens=50,
    cost_usd=0.0005,
)

RESULTS: Final = (LD_DEV, PF_DEV, POLICY_HELD_OUT)

PROMPTS: Final = (
    {"prompt_id": "card.select", "version": "1.0.0", "body_sha256": "a" * 64},
    {"prompt_id": "card.markup", "version": "1.0.0", "body_sha256": "b" * 64},
)
RUN: Final = RunInfo(
    mode="replay",
    split="all",
    split_digest="c" * 64,
    route_name="complex_reasoning",
    route={
        "model_id": "anthropic.claude-haiku-4-5-20251001-v1:0",
        "inference_profile": "us.anthropic.claude-haiku-4-5-20251001-v1:0",
        "region": "us-east-1",
        "max_tokens": 8192,
        "temperature": None,
    },
    prompts=PROMPTS,
    answered_by=("anthropic.claude-haiku-4-5-20251001-v1:0",),
    date="2026-12-03",
    commit="0" * 40,
)


def _report(results: tuple[CardResult, ...] = RESULTS) -> dict[str, Any]:
    return build_report(results, RUN)


# --------------------------------------------------------------------------------------------
# Aggregates
# --------------------------------------------------------------------------------------------


def test_n_counts_distinct_cards_so_the_duplicate_pair_is_one() -> None:
    cell = aggregate(RESULTS)
    assert (cell["n"], cell["refused"], cell["unsupported"]) == (3, 1, 0)


def test_macro_is_the_mean_per_card_with_a_refusal_counted_as_zero() -> None:
    """Selection P: (2/4 + 6/6 + 0) / 3 = 0.5. R: (1 + 1/2 + 0) / 3 = 0.5. F1: (2/3 + 2/3 + 0) / 3."""
    macro = aggregate(RESULTS)["macro"]
    assert macro["selection_precision"] == pytest.approx(0.5)
    assert macro["selection_recall"] == pytest.approx(0.5)
    assert macro["selection_f1"] == pytest.approx(4 / 9)
    assert macro["underline_precision"] == pytest.approx((1 / 2 + 1 + 0) / 3)
    assert macro["underline_recall"] == pytest.approx((1 / 4 + 1 / 2 + 0) / 3)
    assert macro["need_alignment_direct"] == pytest.approx(1 / 3)


def test_read_text_completeness_skips_a_card_with_no_highlight() -> None:
    """Macro over the two cards that have read stretches: (1/2 + 0) / 2. Pooled: 1 of 3 stretches."""
    cell = aggregate(RESULTS)
    assert cell["macro"]["read_text_completeness"] == pytest.approx(0.25)
    assert cell["micro"]["read_text_completeness"] == pytest.approx(1 / 3)
    assert (cell["read_text_cards"], cell["read_stretches"]) == (2, 3)


def test_micro_pools_the_characters_of_every_card() -> None:
    """Selection P: 8/10. R: 8/(2 + 12 + 10) = 1/3. F1 of those: 8/17. Underline P 4/5, R 4/15."""
    micro = aggregate(RESULTS)["micro"]
    assert micro["selection_precision"] == pytest.approx(0.8)
    assert micro["selection_recall"] == pytest.approx(1 / 3)
    assert micro["selection_f1"] == pytest.approx(8 / 17)
    assert micro["underline_precision"] == pytest.approx(0.8)
    assert micro["underline_recall"] == pytest.approx(4 / 15)


def test_every_metric_has_a_macro_and_a_micro_value() -> None:
    cell = aggregate(RESULTS)
    assert set(cell["macro"]) == set(cell["micro"]) == set(METRICS)


def test_an_empty_group_has_no_values() -> None:
    cell = aggregate(())
    assert cell["n"] == 0
    assert set(cell["macro"].values()) == {None}


def test_aggregates_break_down_by_split_event_and_source_type() -> None:
    aggregates = _report()["aggregates"]
    assert set(aggregates) == {"all", "dev", "held-out"}
    assert aggregates["dev"]["overall"]["n"] == 2
    assert aggregates["dev"]["overall"]["macro"]["selection_precision"] == pytest.approx(0.75)
    assert aggregates["held-out"]["overall"]["n"] == 1
    assert {event: cell["n"] for event, cell in aggregates["all"]["by_event"].items()} == {
        "Policy": 1,
        "LD": 1,
        "PF": 1,
    }
    assert list(aggregates["all"]["by_event"]) == ["Policy", "LD", "PF"]
    assert {source: cell["n"] for source, cell in aggregates["all"]["by_source_type"].items()} == {
        "news": 1,
        "think tank": 1,
        "journal": 1,
    }


def test_a_dev_run_reports_no_held_out_aggregate() -> None:
    aggregates = build_report((LD_DEV, PF_DEV), replace(RUN, split="dev"))["aggregates"]
    assert set(aggregates) == {"all", "dev"}


# --------------------------------------------------------------------------------------------
# Unsupported text fails the run
# --------------------------------------------------------------------------------------------


def test_a_clean_run_has_a_zero_unsupported_rate_and_exits_zero() -> None:
    report = _report()
    assert report["unsupported_text_rate"] == 0.0
    assert report["unsupported"] == {
        "cards": 0,
        "cards_with_evidence": 2,
        "characters": 0,
        "evidence_characters": 150,
        "character_rate": 0.0,
    }
    assert exit_status(report) == 0


def test_one_unsupported_card_reports_a_rate_above_zero_and_exits_one() -> None:
    tainted = replace(PF_DEV, unsupported=("EVIDENCE_NOT_SNAPSHOT_TEXT",))
    report = _report((LD_DEV, tainted, POLICY_HELD_OUT))
    assert report["unsupported_text_rate"] == pytest.approx(0.5)
    assert report["unsupported"]["characters"] == 50
    assert report["unsupported"]["character_rate"] == pytest.approx(50 / 150)
    assert report["aggregates"]["all"]["overall"]["unsupported"] == 1
    assert exit_status(report) == 1


def test_a_refusal_alone_does_not_fail_the_run() -> None:
    assert exit_status(_report()) == 0


# --------------------------------------------------------------------------------------------
# What the report holds, and never holds
# --------------------------------------------------------------------------------------------


def test_the_report_names_its_format_versions_model_temperature_and_split() -> None:
    report = _report()
    assert report["format"] == REPORT_FORMAT
    assert report["run"]["split"] == "all"
    assert report["run"]["split_digest"] == "c" * 64
    assert report["prompts"] == [dict(prompt) for prompt in PROMPTS]
    assert report["route"]["model_id"] == "anthropic.claude-haiku-4-5-20251001-v1:0"
    assert "temperature" in report["route"] and report["route"]["temperature"] is None


def test_a_card_row_holds_ids_counts_and_scores_only() -> None:
    rows = _report()["cards"]
    assert [row["case_ids"] for row in rows] == [["ld-901"], ["pf-901"], ["policy-901", "policy-902"]]
    assert [row["duplicate"] for row in rows] == [False, False, True]
    assert set(rows[0]) == {
        "case_ids",
        "duplicate",
        "event",
        "source_type",
        "split",
        "refused",
        "unsupported",
        "need_alignment",
        "counts",
        "scores",
        "selection_before_markup",
        "calls",
        "repairs",
        "input_tokens",
        "output_tokens",
        "cost_usd",
    }


def test_the_totals_add_up_calls_tokens_and_cost() -> None:
    assert _report()["totals"] == {
        "cards": 3,
        "cases": 4,
        "calls": 7,
        "repairs": 2,
        "input_tokens": 1800,
        "output_tokens": 350,
        "cost_usd": pytest.approx(0.0035),
    }


def test_an_unknown_token_count_makes_the_total_unknown() -> None:
    unknown = replace(LD_DEV, input_tokens=None, cost_usd=None)
    totals = _report((unknown, PF_DEV, POLICY_HELD_OUT))["totals"]
    assert (totals["input_tokens"], totals["cost_usd"]) == (None, None)


def test_the_report_is_plain_json_with_no_text_field() -> None:
    serialized = json.dumps(_report())
    for word in ("tag", "rationale", "offset", "url", "evidence_text"):
        assert f'"{word}' not in serialized


def test_the_markdown_gives_the_headline_and_every_card_by_id() -> None:
    markdown = render_markdown(_report())
    assert markdown.startswith("# Card span evaluation")
    assert "card.select 1.0.0" in markdown and "card.markup 1.0.0" in markdown
    assert "anthropic.claude-haiku-4-5-20251001-v1:0" in markdown
    assert "unsupported_text_rate: 0" in markdown
    for case_id in ("ld-901", "pf-901", "policy-901, policy-902"):
        assert case_id in markdown
    assert "| dev |" in markdown and "| held-out |" in markdown


def test_the_stem_names_the_prompt_versions_and_the_model_safely() -> None:
    model = "anthropic.claude-haiku-4-5-20251001-v1:0"
    assert report_stem(PROMPTS, model, "all") == (
        "card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0"
    )
    assert report_stem(PROMPTS, model, "dev").endswith("__dev")


def test_measurements_leave_out_only_the_run_details() -> None:
    first = _report()
    second = build_report(RESULTS, replace(RUN, date="2026-12-04", commit="1" * 40, mode="record"))
    assert measurements(first) == measurements(second)
    assert measurements(first) != measurements(_report((LD_DEV, PF_DEV)))


def test_a_replay_that_differs_only_in_dollars_reproduces_and_one_token_more_does_not() -> None:
    """Every committed report was priced on its own day, so its dollars are not its replay's (v1-e05-t26)."""
    recorded = _report()
    dearer = [replace(result, cost_usd=(result.cost_usd or 0) * 1.1) for result in RESULTS]
    today = build_report(dearer, RUN) | {"nested": [{"block": {"cost_usd": 2.0, "calls": 1}}]}
    recorded["nested"] = [{"block": {"cost_usd": 1.0, "calls": 1}}]
    assert recorded["totals"]["cost_usd"] != today["totals"]["cost_usd"]
    assert reproduces(recorded, today)

    one_token_more = copy.deepcopy(today)
    one_token_more["cards"][0]["input_tokens"] += 1
    assert not reproduces(recorded, one_token_more)
