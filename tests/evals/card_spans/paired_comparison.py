"""Two recorded reports compared card by card, with a bootstrap interval clustered by article (v1-e09-t15).

A report's headline is a mean over 10 or 30 cards, so two headlines a few points apart may differ by
chance alone: the held-out split's 0.569 against 0.535 could not be told apart. This compares two
*arms* (each one or more recorded reports of one configuration) on the cards both hold:

* **Paired.** Each card's difference is the candidate's score minus the baseline's on the same card,
  and the estimate is the mean of those differences, which is the difference of the two macro means.
  Pairing removes what the cards themselves vary by, which is most of the spread.
* **Several samples per card.** When an arm holds a card more than once (two recordings of one
  configuration, or a report that holds the card twice), the card's score in that arm is the mean of
  its samples. A replay of a recording is not a sample, since it reads the same answers: an arm that
  holds a report and its replay is refused.
* **Clustered by article.** The bootstrap resamples articles, not cards: cards cut from one article
  move together, so two cards of one source never count as two independent draws. On today's corpus
  each card has its own article, so the clusters are the cards.
* **Reproducible.** The resampling draws from a fixed seed, :data:`BOOTSTRAP_SEED`, so a comparison
  gives the same interval every time it is run. The interval is the 2.5th and 97.5th percentiles of
  :data:`BOOTSTRAP_RESAMPLES` resampled means, interpolated linearly between ranks.

A difference is **resolved** when its interval excludes 0; otherwise the two arms cannot be told apart
on these cards. Everything here is scores, counts and case IDs, never text.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from statistics import fmean
from typing import Any, Final

__all__ = [
    "BOOTSTRAP_RESAMPLES",
    "BOOTSTRAP_SEED",
    "CONFIDENCE",
    "ComparisonError",
    "PairedCard",
    "PairedResult",
    "Pairing",
    "bootstrap_means",
    "compare",
    "pair_reports",
    "percentile",
]

BOOTSTRAP_SEED: Final = 20261215
"""The fixed seed every comparison draws from: the day the task was filed."""
BOOTSTRAP_RESAMPLES: Final = 10_000
CONFIDENCE: Final = 0.95

CardKey = tuple[str, ...]
RowMetric = Callable[[Mapping[str, Any]], float | None]


class ComparisonError(ValueError):
    """The two arms cannot be compared: no card in common, or an arm holds a replay of its own recording."""


@dataclass(frozen=True)
class PairedCard:
    """One card both arms hold: its article, and each arm's samples of the metric."""

    key: CardKey
    article: str
    baseline: tuple[float, ...]
    candidate: tuple[float, ...]

    @property
    def difference(self) -> float:
        """The candidate's mean over its samples less the baseline's."""
        return fmean(self.candidate) - fmean(self.baseline)


@dataclass(frozen=True)
class Pairing:
    """The cards both arms hold, and the ones only one does or that the metric does not apply to."""

    cards: tuple[PairedCard, ...]
    baseline_only: tuple[CardKey, ...] = ()
    candidate_only: tuple[CardKey, ...] = ()
    not_applicable: tuple[CardKey, ...] = ()


@dataclass(frozen=True)
class PairedResult:
    """One metric's paired comparison: the two means, their difference and its interval."""

    cards: int
    articles: int
    baseline_samples: tuple[int, int]
    """The fewest and the most samples a card has in the baseline arm."""
    candidate_samples: tuple[int, int]
    baseline_mean: float
    candidate_mean: float
    difference: float
    low: float
    high: float

    @property
    def resolved(self) -> bool:
        """Whether the interval excludes 0: the two arms differ on these cards beyond resampling."""
        return self.low > 0 or self.high < 0


def percentile(ordered: Sequence[float], fraction: float) -> float:
    """The `fraction` quantile of the sorted `ordered`, interpolated linearly between ranks."""
    rank = fraction * (len(ordered) - 1)
    below = math.floor(rank)
    above = min(below + 1, len(ordered) - 1)
    return ordered[below] + (ordered[above] - ordered[below]) * (rank - below)


def bootstrap_means(
    cards: Sequence[PairedCard], *, resamples: int = BOOTSTRAP_RESAMPLES, seed: int = BOOTSTRAP_SEED
) -> list[float]:
    """The mean card difference of each of `resamples` resamples of the articles, with replacement.

    Each draw takes as many articles as there are, and every card of each article drawn.
    """
    by_article: dict[str, list[float]] = defaultdict(list)
    for card in cards:
        by_article[card.article].append(card.difference)
    articles = [(sum(differences), len(differences)) for differences in by_article.values()]
    draw = random.Random(seed)
    means = []
    for _ in range(resamples):
        total, count = 0.0, 0
        for _ in articles:
            article_total, article_count = articles[draw.randrange(len(articles))]
            total += article_total
            count += article_count
        means.append(total / count)
    return means


def compare(
    cards: Sequence[PairedCard], *, resamples: int = BOOTSTRAP_RESAMPLES, seed: int = BOOTSTRAP_SEED
) -> PairedResult:
    """The paired comparison of `cards`: the mean difference and its 95% bootstrap interval."""
    if not cards:
        raise ComparisonError("no card to compare")
    means = sorted(bootstrap_means(cards, resamples=resamples, seed=seed))
    tail = (1 - CONFIDENCE) / 2
    baseline_samples = [len(card.baseline) for card in cards]
    candidate_samples = [len(card.candidate) for card in cards]
    return PairedResult(
        cards=len(cards),
        articles=len({card.article for card in cards}),
        baseline_samples=(min(baseline_samples), max(baseline_samples)),
        candidate_samples=(min(candidate_samples), max(candidate_samples)),
        baseline_mean=fmean(fmean(card.baseline) for card in cards),
        candidate_mean=fmean(fmean(card.candidate) for card in cards),
        difference=fmean(card.difference for card in cards),
        low=percentile(means, tail),
        high=percentile(means, 1 - tail),
    )


def _refuse_replays(arm: Mapping[str, Mapping[str, Any]]) -> None:
    for name, report in arm.items():
        recorded = (report.get("run") or {}).get("replay_of")
        if recorded is not None and recorded in arm:
            raise ComparisonError(
                f"{name} is a replay of {recorded}, which the same arm holds: a replay reads the "
                "recording's answers again, so it is not a second sample"
            )


def _samples(
    arm: Mapping[str, Mapping[str, Any]], metric: RowMetric, split: str | None
) -> dict[CardKey, list[float | None]]:
    samples: dict[CardKey, list[float | None]] = defaultdict(list)
    for report in arm.values():
        for row in report["cards"]:
            if split is None or row["split"] == split:
                samples[tuple(row["case_ids"])].append(metric(row))
    return samples


def pair_reports(
    baseline: Mapping[str, Mapping[str, Any]],
    candidate: Mapping[str, Mapping[str, Any]],
    metric: RowMetric,
    *,
    articles: Mapping[str, str] | None = None,
    split: str | None = None,
) -> Pairing:
    """The cards both arms' reports hold, each with every sample of `metric` in each arm.

    Each arm maps a report's file name to the report. :class:`ComparisonError` when an arm holds a
    report and the replay of it (`run.replay_of` naming it), or when the arms share no card.

    `articles` maps a case ID to its article (the snapshot it was cut from); a card with none is its
    own article. `split` keeps the rows of one split; None keeps every row. A card whose metric is
    None in any sample is not applicable and left out.
    """
    _refuse_replays(baseline)
    _refuse_replays(candidate)
    ours, theirs = _samples(baseline, metric, split), _samples(candidate, metric, split)
    both = sorted(set(ours) & set(theirs))
    if not both:
        raise ComparisonError("the two arms share no card" + (f" in the {split} split" if split else ""))
    cards, not_applicable = [], []
    for key in both:
        baseline_values, candidate_values = ours[key], theirs[key]
        if any(value is None for value in (*baseline_values, *candidate_values)):
            not_applicable.append(key)
            continue
        cards.append(
            PairedCard(
                key=key,
                article=(articles or {}).get(key[0], "/".join(key)),
                baseline=tuple(value for value in baseline_values if value is not None),
                candidate=tuple(value for value in candidate_values if value is not None),
            )
        )
    return Pairing(
        cards=tuple(cards),
        baseline_only=tuple(sorted(set(ours) - set(theirs))),
        candidate_only=tuple(sorted(set(theirs) - set(ours))),
        not_applicable=tuple(not_applicable),
    )
