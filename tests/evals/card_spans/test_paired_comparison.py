"""The paired comparison of two recorded reports, with its clustered bootstrap interval (v1-e09-t15).

Every expected value is worked out by hand from the invented scores below
(`docs/process/working-agreements.md` §6); no report here is a real one.
"""

from __future__ import annotations

from typing import Any

import pytest
from tests.evals.card_spans.paired_comparison import (
    BOOTSTRAP_SEED,
    ComparisonError,
    PairedCard,
    bootstrap_means,
    compare,
    pair_reports,
    percentile,
)


def _card(
    name: str, baseline: tuple[float, ...], candidate: tuple[float, ...], article: str = ""
) -> PairedCard:
    return PairedCard((name,), article or name, baseline, candidate)


# --------------------------------------------------------------------------------------------
# One card, the percentile, the seed
# --------------------------------------------------------------------------------------------


def test_a_card_s_difference_is_the_candidate_s_mean_over_its_samples_less_the_baseline_s() -> None:
    """Baseline samples 0.2 and 0.4 (mean 0.3), candidate 0.5: the difference is 0.2."""
    assert _card("x", (0.2, 0.4), (0.5,)).difference == pytest.approx(0.2)


@pytest.mark.parametrize(
    ("ordered", "fraction", "expected"),
    [
        ([1.0, 2.0, 3.0, 4.0], 0.5, 2.5),  # rank 1.5: halfway between 2 and 3
        ([1.0, 2.0, 3.0, 4.0], 0.0, 1.0),
        ([1.0, 2.0, 3.0, 4.0], 1.0, 4.0),
        ([float(value) for value in range(101)], 0.025, 2.5),  # rank 2.5 of 0..100
        ([float(value) for value in range(101)], 0.975, 97.5),
        ([7.0], 0.975, 7.0),
    ],
)
def test_the_percentile_interpolates_linearly_between_ranks(
    ordered: list[float], fraction: float, expected: float
) -> None:
    assert percentile(ordered, fraction) == pytest.approx(expected)


def test_the_seed_is_fixed_so_every_comparison_draws_the_same_resamples() -> None:
    cards = [_card("a", (0.1,), (0.4,)), _card("b", (0.5,), (0.3,)), _card("c", (0.2,), (0.2,))]

    assert BOOTSTRAP_SEED == 20261215
    first = bootstrap_means(cards, resamples=200)
    assert len(first) == 200
    assert first == bootstrap_means(cards, resamples=200)
    assert first != bootstrap_means(cards, resamples=200, seed=BOOTSTRAP_SEED + 1)
    assert compare(cards) == compare(cards)


# --------------------------------------------------------------------------------------------
# Paired, clustered, resolved
# --------------------------------------------------------------------------------------------


def test_pairing_removes_the_spread_between_cards() -> None:
    """Cards at 0.1, 0.5 and 0.9 each gain exactly 0.1: unpaired, the two means' intervals would span
    most of 0 to 1; paired, every resample's mean difference is 0.1, so the interval is 0.1 to 0.1."""
    cards = [_card("a", (0.1,), (0.2,)), _card("b", (0.5,), (0.6,)), _card("c", (0.9,), (1.0,))]
    result = compare(cards)

    assert result.baseline_mean == pytest.approx(0.5)
    assert result.candidate_mean == pytest.approx(0.6)
    assert result.difference == pytest.approx(0.1)
    assert (result.low, result.high) == (pytest.approx(0.1), pytest.approx(0.1))
    assert result.resolved is True


def test_the_bootstrap_resamples_articles_so_cards_of_one_article_move_together() -> None:
    """Two cards from article A each gain 1, one card from article B gains 0. Two articles drawn with
    replacement give A+A (mean 1), A+B (two A cards and one B card: 2/3) or B+B (0). Resampling cards
    instead would also give 1/3 (one A card and two B cards), which a clustered draw never can."""
    cards = [
        _card("a1", (0.0,), (1.0,), article="A"),
        _card("a2", (0.0,), (1.0,), article="A"),
        _card("b1", (0.0,), (0.0,), article="B"),
    ]
    means = bootstrap_means(cards, resamples=400)

    assert {round(mean, 9) for mean in means} == {0.0, round(2 / 3, 9), 1.0}
    result = compare(cards)
    assert (result.cards, result.articles) == (3, 2)
    assert result.difference == pytest.approx(2 / 3)


@pytest.mark.parametrize(
    ("differences", "resolved"),
    [
        ((0.1, 0.1), True),
        ((-0.2, -0.2), True),  # a resolved loss is resolved too
        ((-0.2, 0.3), False),  # each resample is -0.2, 0.05 or 0.3: the interval holds 0
        ((0.0, 0.3), False),  # its low end is 0 itself
    ],
)
def test_a_difference_is_resolved_only_when_its_interval_excludes_zero(
    differences: tuple[float, float], resolved: bool
) -> None:
    cards = [_card(f"card-{number}", (0.5,), (0.5 + value,)) for number, value in enumerate(differences)]
    assert compare(cards).resolved is resolved


def test_the_interval_of_two_cards_runs_from_the_smaller_difference_to_the_larger() -> None:
    """Two articles: each end of the draw (both the smaller, both the larger) has a quarter of the
    resamples, more than the 2.5% each percentile cuts off."""
    result = compare([_card("a", (0.5,), (0.3,)), _card("b", (0.5,), (0.8,))])

    assert result.difference == pytest.approx(0.05)
    assert (result.low, result.high) == (pytest.approx(-0.2), pytest.approx(0.3))


def test_the_samples_each_arm_holds_per_card_are_counted() -> None:
    result = compare([_card("a", (0.1, 0.3), (0.4,)), _card("b", (0.2, 0.2, 0.2), (0.6,))])

    assert result.baseline_samples == (2, 3)
    assert result.candidate_samples == (1, 1)
    assert result.baseline_mean == pytest.approx((0.2 + 0.2) / 2)
    assert result.difference == pytest.approx(((0.4 - 0.2) + (0.6 - 0.2)) / 2)


def test_no_card_cannot_be_compared() -> None:
    with pytest.raises(ComparisonError):
        compare([])


# --------------------------------------------------------------------------------------------
# Pairing two arms' reports
# --------------------------------------------------------------------------------------------


def _row(*case_ids: str, value: float | None, split: str = "held-out") -> dict[str, Any]:
    return {"case_ids": list(case_ids), "split": split, "value": value}


def _report(*rows: dict[str, Any], replay_of: str | None = None) -> dict[str, Any]:
    run: dict[str, Any] = {"mode": "replay"}
    if replay_of is not None:
        run["replay_of"] = replay_of
    return {"run": run, "cards": list(rows)}


def _value(row: Any) -> float | None:
    return row["value"]


def test_the_arms_are_paired_on_the_cards_both_hold_and_the_rest_are_named() -> None:
    baseline = {
        "a.json": _report(
            _row("ld-1", value=0.2),
            _row("pf-1", value=0.5),
            _row("pf-2", value=None),
            _row("ld-9", value=0.1),
        )
    }
    candidate = {
        "b.json": _report(
            _row("ld-1", value=0.4), _row("pf-1", value=0.5), _row("pf-2", value=0.3), _row("pf-7", value=0.6)
        )
    }
    pairing = pair_reports(baseline, candidate, _value)

    assert [(card.key, card.baseline, card.candidate) for card in pairing.cards] == [
        (("ld-1",), (0.2,), (0.4,)),
        (("pf-1",), (0.5,), (0.5,)),
    ]
    assert pairing.baseline_only == (("ld-9",),)
    assert pairing.candidate_only == (("pf-7",),)
    assert pairing.not_applicable == (("pf-2",),)


def test_a_card_an_arm_holds_twice_is_two_samples_of_it() -> None:
    """Two recordings of one configuration in the candidate arm, and one report holding a card twice."""
    baseline = {"a.json": _report(_row("ld-1", value=0.2), _row("ld-1", value=0.4))}
    candidate = {"b.json": _report(_row("ld-1", value=0.5)), "b-again.json": _report(_row("ld-1", value=0.7))}
    (card,) = pair_reports(baseline, candidate, _value).cards

    assert (card.baseline, card.candidate) == ((0.2, 0.4), (0.5, 0.7))
    assert card.difference == pytest.approx(0.3)


def test_a_card_is_clustered_by_the_article_of_its_first_case() -> None:
    baseline = {
        "a.json": _report(_row("ld-1", value=0.2), _row("ld-2", value=0.3), _row("pf-1", "pf-2", value=0.1))
    }
    candidate = {
        "b.json": _report(_row("ld-1", value=0.4), _row("ld-2", value=0.3), _row("pf-1", "pf-2", value=0.2))
    }
    pairing = pair_reports(
        baseline, candidate, _value, articles={"ld-1": "sha-x", "ld-2": "sha-x", "pf-1": "sha-y"}
    )

    assert {card.key: card.article for card in pairing.cards} == {
        ("ld-1",): "sha-x",
        ("ld-2",): "sha-x",
        ("pf-1", "pf-2"): "sha-y",
    }
    assert compare(pairing.cards).articles == 2


def test_a_card_with_no_article_known_is_its_own() -> None:
    pairing = pair_reports(
        {"a.json": _report(_row("ld-1", value=0.2), _row("ld-2", value=0.3))},
        {"b.json": _report(_row("ld-1", value=0.4), _row("ld-2", value=0.3))},
        _value,
    )
    assert compare(pairing.cards).articles == 2


def test_a_split_keeps_its_own_rows_only() -> None:
    baseline = {"a.json": _report(_row("ld-1", value=0.2, split="dev"), _row("pf-1", value=0.5))}
    candidate = {"b.json": _report(_row("ld-1", value=0.4, split="dev"), _row("pf-1", value=0.6))}

    assert [card.key for card in pair_reports(baseline, candidate, _value, split="held-out").cards] == [
        ("pf-1",)
    ]
    assert [card.key for card in pair_reports(baseline, candidate, _value, split="dev").cards] == [("ld-1",)]
    assert len(pair_reports(baseline, candidate, _value).cards) == 2


def test_an_arm_holding_a_recording_and_its_own_replay_is_refused() -> None:
    """A replay reads the recording's answers again: a second copy of one sample, not a second sample."""
    candidate = {
        "b__held-out.json": _report(_row("pf-1", value=0.5)),
        "b__held-out__replayed.json": _report(_row("pf-1", value=0.5), replay_of="b__held-out.json"),
    }
    with pytest.raises(ComparisonError, match="replay"):
        pair_reports({"a.json": _report(_row("pf-1", value=0.4))}, candidate, _value)


def test_two_arms_with_no_card_in_common_are_refused() -> None:
    with pytest.raises(ComparisonError, match="no card"):
        pair_reports(
            {"a.json": _report(_row("ld-1", value=0.2))}, {"b.json": _report(_row("pf-1", value=0.4))}, _value
        )
