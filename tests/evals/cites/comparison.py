"""Two cite reports compared card by card, and ac2's rule (v1-e09-t20, the PM's ruling of 2026-12-15, Q10).

Each field and the cite score are compared with t15's paired bootstrap by article
(:mod:`tests.evals.card_spans.paired_comparison`, seed 20261215, 10,000 resamples), on the cards both
reports hold. A card whose gold has no quals is left out of the quals comparison.

**ac2's rule** ("htmldate dates and model-written quals raise the metric on dev, by the paired
comparison"), as the PM ruled it, on every card both reports hold (all 30), the held-out split reported
beside it. It passes only when:

* (a) the candidate's cite score is above the baseline's, with the paired interval's lower bound above 0;
* (b) no field's mean falls by more than :data:`MAX_FIELD_DROP`;
* (c) every integrity count is 0 on the candidate;
* (d) quals are present on more cards than in the baseline.

**The credentials rule** (:func:`credentials_verdict`, ac3 of v1-e09-t42) is the same with (a) read on the
quals: the quals score rises with the paired interval's lower bound above 0.

**The web's rule** (:func:`web_verdict`, `v1-e42-t10`) is what a later version of `cite.choose` must pass to
be promoted. It is the credentials rule, and (e) the candidate's quals score is at least :data:`WEB_QUALS`.
That is 0.538, what the pinned 1.1.0 scored the web's way on the 30 golden cards on 2026-12-31. The PM's
ruling of 2026-12-30 asked for 0.65, which 1.1.0 missed. The PM pinned it all the same and set this level for
what comes after it (the ruling of 2026-12-31; `docs/data/cite-accuracy.md` says why).

**The no-worse rule** (:func:`no_worse_verdict`, `v1-e09-t103`) is for a version that may score the same: the
quals score does not fall, no other field's mean falls by more than :data:`MAX_FIELD_DROP`, and every
integrity count is 0. That no card gains another person's credentials is the rule's fourth line, and a person
reads it: no score says it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, Final

from tests.evals.card_spans.paired_comparison import PairedResult, compare, pair_reports
from tests.evals.cites.metrics import FIELDS

__all__ = [
    "CITE_SCORE",
    "MAX_FIELD_DROP",
    "WEB_QUALS",
    "Ac2Verdict",
    "ac2_verdict",
    "compare_reports",
    "credentials_verdict",
    "no_worse_verdict",
    "web_verdict",
]

CITE_SCORE: Final = "cite_score"
MAX_FIELD_DROP: Final = 0.02
WEB_QUALS: Final = 0.538
"""The pinned version's own quals score the web's way, which a later version may not fall below."""
_TOLERANCE: Final = 1e-9
"""Room for floating point, so a fall of exactly the allowance is not counted as more."""
INTEGRITY_COUNTS: Final = ("model_verified", "model_unnamed", "quals_unstated")


def compare_reports(
    baseline: Mapping[str, Any], candidate: Mapping[str, Any], *, split: str | None = None
) -> dict[str, PairedResult]:
    """The cite score's and each field's paired comparison, on the cards both reports hold (of `split`)."""
    results = {}
    for name in (CITE_SCORE, *FIELDS):
        pairing = pair_reports(
            {"baseline": baseline},
            {"candidate": candidate},
            lambda row, name=name: row["scores"][name],
            split=split,
        )
        results[name] = compare(pairing.cards)
    return results


@dataclass(frozen=True)
class Ac2Verdict:
    """ac2's rule applied: the cite score's comparison, each field's change, the quals counts, and why
    it fails, if it does."""

    cite_score: PairedResult
    field_changes: Mapping[str, float]
    """Each field's paired mean difference, candidate minus baseline."""
    quals_present: tuple[int, int]
    """Cards with quals in the baseline and in the candidate."""
    failures: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.failures


def ac2_verdict(baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> Ac2Verdict:
    """ac2's rule on every card both reports hold; see the module docstring."""
    return _verdict(baseline, candidate, CITE_SCORE, "the cite score")


def credentials_verdict(baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> Ac2Verdict:
    """The credentials rule on every card both reports hold; see the module docstring."""
    return _verdict(baseline, candidate, "quals", "the quals score")


def web_verdict(baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> Ac2Verdict:
    """The web's rule on every card both reports hold; see the module docstring."""
    verdict = credentials_verdict(baseline, candidate)
    reached = compare_reports(baseline, candidate)["quals"].candidate_mean
    if reached >= WEB_QUALS - _TOLERANCE:
        return verdict
    failure = f"(e) the quals score is {reached:.3f}, and the web asks for at least {WEB_QUALS}"
    return replace(verdict, failures=(*verdict.failures, failure))


def no_worse_verdict(baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> Ac2Verdict:
    """The no-worse rule on every card both reports hold; see the module docstring."""
    compared = compare_reports(baseline, candidate)
    quals = compared["quals"]
    fell = quals.difference < -_TOLERANCE
    failures = [f"(a) the quals score falls by {-quals.difference:.3f}"] if fell else []
    changes = {name: compared[name].difference for name in FIELDS}
    others = {name: change for name, change in changes.items() if name != "quals"}
    return Ac2Verdict(
        cite_score=quals,
        field_changes=changes,
        quals_present=(baseline["summary"]["quals_present"], candidate["summary"]["quals_present"]),
        failures=(*failures, *_falls(others), *_integrity_failures(candidate)),
    )


def _falls(changes: Mapping[str, float]) -> list[str]:
    """(b): each field whose mean falls by more than the allowance."""
    return [
        f"(b) {name} falls by {-change:.3f}, more than {MAX_FIELD_DROP}"
        for name, change in changes.items()
        if change < -(MAX_FIELD_DROP + _TOLERANCE)
    ]


def _integrity_failures(candidate: Mapping[str, Any]) -> list[str]:
    """(c): each integrity count that is not 0."""
    counts = {name: candidate["summary"]["integrity"].get(name, 0) for name in INTEGRITY_COUNTS}
    return [f"(c) {name} is {total} on the candidate, not 0" for name, total in counts.items() if total]


def _verdict(
    baseline: Mapping[str, Any], candidate: Mapping[str, Any], raised: str, named: str
) -> Ac2Verdict:
    compared = compare_reports(baseline, candidate)
    cite = compared[raised]
    failures = []
    if not (cite.difference > 0 and cite.low > 0):
        failures.append(
            f"(a) {named} changes by {cite.difference:+.3f}, interval "
            f"[{cite.low:+.3f}, {cite.high:+.3f}]: it must rise with the lower bound above 0"
        )
    changes = {name: compared[name].difference for name in FIELDS}
    failures += [*_falls(changes), *_integrity_failures(candidate)]
    present = (baseline["summary"]["quals_present"], candidate["summary"]["quals_present"])
    if present[1] <= present[0]:
        failures.append(
            f"(d) quals are present on {present[1]} cards, as against {present[0]} in the baseline"
        )
    return Ac2Verdict(
        cite_score=compared[CITE_SCORE],
        field_changes=changes,
        quals_present=present,
        failures=tuple(failures),
    )
