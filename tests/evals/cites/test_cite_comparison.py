"""Two cite reports compared card by card, and ac2's rule (v1-e09-t20, the PM's ruling of 2026-12-15, Q10).

The rule passes only when (a) the candidate's cite score is above the baseline's with the paired
interval's lower bound above 0 on all the cards, (b) no field's mean falls by more than 0.02, (c) every
integrity count is 0, and (d) quals are present on more cards. The reports here are written by hand, so
each condition can fail alone.
"""

from __future__ import annotations

import pytest
from tests.evals.card_spans.paired_comparison import ComparisonError
from tests.evals.cites.comparison import (
    MAX_FIELD_DROP,
    ac2_verdict,
    compare_reports,
    credentials_verdict,
    web_verdict,
)
from tests.evals.cites.hand_reports import BASE, baseline, candidate, report, row
from tests.evals.cites.report import summarize

FIELD_NAMES = ("author", "date", "title", "publication", "quals")


def test_each_field_and_the_cite_score_are_compared_on_the_same_cards() -> None:
    compared = compare_reports(baseline(), candidate())
    assert set(compared) == {"cite_score", *FIELD_NAMES}
    # date 0.5 -> 1 on all four cards; quals 0 -> 0.5 on the three cards that have quals keys.
    assert compared["date"].difference == pytest.approx(0.5)
    assert (compared["quals"].cards, compared["quals"].difference) == (3, pytest.approx(0.5))
    assert compared["author"].difference == 0.0
    # cite score: +0.2 on the three five-field cards (0.5 + 0.5) / 5, +0.125 on pf-902's four fields.
    assert compared["cite_score"].difference == pytest.approx((3 * 0.2 + 0.125) / 4)
    assert compared["cite_score"].low > 0


def test_one_split_is_compared_alone_when_asked() -> None:
    compared = compare_reports(baseline(), candidate(), split="held-out")
    assert compared["cite_score"].cards == 2
    with pytest.raises(ComparisonError):
        compare_reports(baseline(), candidate(), split="nowhere")


def test_the_rule_passes_when_every_condition_holds() -> None:
    verdict = ac2_verdict(baseline(), candidate())
    assert verdict.passed
    assert verdict.failures == ()
    assert verdict.quals_present == (1, 3)


def test_the_rule_fails_when_the_cite_score_does_not_rise() -> None:
    verdict = ac2_verdict(baseline(), baseline())
    assert not verdict.passed
    assert any(failure.startswith("(a)") for failure in verdict.failures)


def test_the_rule_fails_when_the_interval_reaches_zero() -> None:
    # One card in four gains, the other three are as they were: the mean rises, but a quarter of the
    # resamples hold no gaining card, so the interval's lower bound is 0.
    gained = row("ld-901", "dev", {**BASE, "date": 1.0, "quals": 0.5}, quals_present=True)
    verdict = ac2_verdict(baseline(), report("candidate", [gained, *baseline()["cards"][1:]]))
    assert verdict.cite_score.difference > 0
    assert verdict.cite_score.low == 0.0
    assert [failure[:3] for failure in verdict.failures] == ["(a)"]


def test_the_rule_fails_when_any_field_falls_by_more_than_the_allowance() -> None:
    assert MAX_FIELD_DROP == 0.02
    fell = candidate(
        ld_901=lambda r: row(
            "ld-901", "dev", {**BASE, "date": 1.0, "quals": 0.5, "title": 0.68}, quals_present=True
        )
    )
    # title falls 0.12 on one card in four: 0.03 on the mean.
    verdict = ac2_verdict(baseline(), fell)
    assert verdict.field_changes["title"] == pytest.approx(-0.03)
    assert verdict.failures == ("(b) title falls by 0.030, more than 0.02",)
    within = candidate(
        ld_901=lambda r: row(
            "ld-901", "dev", {**BASE, "date": 1.0, "quals": 0.5, "title": 0.73}, quals_present=True
        )
    )
    assert ac2_verdict(baseline(), within).passed


def test_the_rule_fails_on_any_integrity_count() -> None:
    for count in ("model_verified", "model_unnamed", "quals_unstated"):
        broken = candidate(
            pf_901=lambda r, count=count: row(
                "pf-901", "dev", {**BASE, "date": 1.0, "quals": 0.5}, quals_present=True, **{count: 1}
            )
        )
        verdict = ac2_verdict(baseline(), broken)
        assert verdict.failures == (f"(c) {count} is 1 on the candidate, not 0",)


def test_the_credentials_rule_asks_the_quals_score_to_rise_and_not_the_cite_score() -> None:
    assert credentials_verdict(baseline(), candidate()).passed
    better = {**BASE, "date": 1.0}
    dates_only = [
        row(
            card["case_ids"][0],
            card["split"],
            {**better, "quals": card["scores"]["quals"]},
            quals_present=True,
        )
        for card in baseline()["cards"]
    ]
    verdict = credentials_verdict(baseline(), report("candidate", dates_only))
    assert ac2_verdict(baseline(), report("candidate", dates_only)).passed
    assert [failure[:21] for failure in verdict.failures] == ["(a) the quals score c"]


@pytest.mark.parametrize(("quals", "passes"), [(0.538, True), (0.537, False)])
def test_the_webs_rule_also_asks_for_the_quals_score_of_the_pinned_version(
    quals: float, passes: bool
) -> None:
    """The PM's ruling of 2026-12-31 (`v1-e42-t10`), beside all that the credentials rule asks."""
    rows = [
        row(card["case_ids"][0], card["split"], {**BASE, "quals": quals}, quals_present=True)
        for card in baseline()["cards"]
    ]
    scored = report("candidate", rows)

    assert credentials_verdict(baseline(), scored).passed
    verdict = web_verdict(baseline(), scored)
    assert verdict.passed is passes
    assert [failure[:27] for failure in verdict.failures] == (
        [] if passes else ["(e) the quals score is 0.53"]
    )


def test_the_rule_fails_unless_quals_are_present_on_more_cards() -> None:
    fewer = report(
        "candidate",
        [
            row(card["case_ids"][0], card["split"], {**BASE, "date": 1.0, "quals": card["scores"]["quals"]})
            for card in baseline()["cards"]
        ],
    )
    fewer["cards"][1]["scores"]["quals_present"] = True
    fewer["summary"] = summarize(fewer["cards"])
    verdict = ac2_verdict(baseline(), fewer)
    assert verdict.quals_present == (1, 1)
    assert verdict.failures == ("(d) quals are present on 1 cards, as against 1 in the baseline",)
