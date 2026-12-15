"""The measures v1-e09-t15 adds beside the card span metrics, none of which changes (v1-e09-t15).

* **Token-level scores.** The character-level metrics weigh a long word more than a short one; these
  count words. A word is a maximal run of characters that are not word breaks (space, newline,
  pilcrow), and it counts as inside a set of ranges when at least half its characters are. Selection
  and underline precision, recall and F1 are then taken over words as the character metrics are over
  characters, and a refused card scores 0.
* **Underline F1.** The harmonic mean of the existing underline precision and recall, from the same
  counts: the reports give the two but not their F1.
* **The underline ratio.** How much of its own selection the model underlines, against how much of
  the coach's selection the coach does, and the first over the second: 1 underlines as densely as
  the coach, below 1 more sparsely. A diagnostic, with no gate.
* **Extraction miss.** How much of the coach's card text the snapshot does not hold at all, in
  scored characters of the comparison form the golden labels were matched in. Text the snapshot
  lacks cannot be selected by any model, so a miss there is the extractor's, never the model's. The
  coach's text is looked for anywhere in the snapshot, in runs of whole words; a run of fewer than
  :data:`MINIMUM_RUN_WORDS` words that is not a whole stretch of the card counts as missing, as the
  labeller refuses one (`label_golden_card.MINIMUM_UNMARKED_WORDS`).
* **Argument-role agreement.** The model's own `argument_role` guess against the card's type. Only
  four types have a role the model can name; answers and kritik are counted apart, never as a miss.
* **A breakdown by card type** of any of these per-card scores.

Everything here is counts, scores, types and case IDs, never text.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import fmean
from typing import Any, Final

from tests.evals.card_spans.card_types import CARD_TYPES, ROLE_OF_TYPE
from tests.evals.card_spans.metrics import (
    WORD_BREAKS,
    CaseCounts,
    CoachMarks,
    ModelMarks,
    Range,
    f1,
    ratio,
    snapshots,
)

__all__ = [
    "MINIMUM_RUN_WORDS",
    "TOKEN_METRICS",
    "TYPE_METRICS",
    "ExtractionMiss",
    "TokenCounts",
    "breakdown_by_type",
    "extraction_miss",
    "role_agreement",
    "token_counts",
    "token_scores",
    "underline_f1",
    "underline_ratio",
    "word_ranges",
]

MINIMUM_RUN_WORDS: Final = 4
"""The fewest whole words a run of the coach's text needs to count as found, unless it is a whole
stretch of the card: the labeller's `MINIMUM_UNMARKED_WORDS`."""

TOKEN_METRICS: Final = (
    "token_selection_precision",
    "token_selection_recall",
    "token_selection_f1",
    "token_underline_precision",
    "token_underline_recall",
    "token_underline_f1",
)
TYPE_METRICS: Final = (
    "selection_precision",
    "selection_recall",
    "selection_f1",
    "underline_precision",
    "underline_recall",
    "underline_f1",
    "token_selection_f1",
    "token_underline_f1",
)
"""What a breakdown by type averages, where a card has it."""


@dataclass(frozen=True)
class TokenCounts:
    """One card's word counts: the words of each kind both marked, the model marked, the coach marked."""

    selection_both: int = 0
    selection_model: int = 0
    selection_coach: int = 0
    underline_both: int = 0
    underline_model: int = 0
    underline_coach: int = 0
    refused: bool = False


@dataclass(frozen=True)
class ExtractionMiss:
    """One card's coach text in scored characters, and how many of them the snapshot does not hold."""

    coach_characters: int
    missing_characters: int

    @property
    def share(self) -> float:
        """The missing characters over the coach's, or 0 for a card with no text."""
        return ratio(self.missing_characters, self.coach_characters)


def word_ranges(text: str) -> tuple[Range, ...]:
    """Every word of `text`: the maximal runs of characters that are not word breaks."""
    words: list[Range] = []
    start: int | None = None
    for position, character in enumerate(text):
        if character in WORD_BREAKS:
            if start is not None:
                words.append((start, position))
                start = None
        elif start is None:
            start = position
    if start is not None:
        words.append((start, len(text)))
    return tuple(words)


def _marked_words(words: Sequence[Range], ranges: Sequence[Range]) -> frozenset[int]:
    """The indices of `words` at least half of whose characters lie inside `ranges`."""
    marked = set()
    for index, (start, end) in enumerate(words):
        inside = sum(max(0, min(end, high) - max(start, low)) for low, high in _merged(ranges))
        if 2 * inside >= end - start:
            marked.add(index)
    return frozenset(marked)


def _merged(ranges: Sequence[Range]) -> list[Range]:
    merged: list[list[int]] = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(start, end) for start, end in merged]


def token_counts(text: str, coach: CoachMarks, model: ModelMarks | None) -> TokenCounts:
    """One card's word counts: the coach's marks against the model's, or `None` for a refused card."""
    words = word_ranges(text)
    coach_selection = _marked_words(words, coach.segments)
    coach_underline = _marked_words(words, coach.underline)
    if model is None:
        return TokenCounts(
            selection_coach=len(coach_selection), underline_coach=len(coach_underline), refused=True
        )
    selection = _marked_words(words, model.passages)
    underline = _marked_words(words, model.underline)
    return TokenCounts(
        selection_both=len(selection & coach_selection),
        selection_model=len(selection),
        selection_coach=len(coach_selection),
        underline_both=len(underline & coach_underline),
        underline_model=len(underline),
        underline_coach=len(coach_underline),
    )


def token_scores(counts: TokenCounts) -> dict[str, float]:
    """The token-level precision, recall and F1 of selection and underline; all 0 for a refused card."""
    if counts.refused:
        return dict.fromkeys(TOKEN_METRICS, 0.0)
    scores: dict[str, float] = {}
    for kind in ("selection", "underline"):
        both = getattr(counts, f"{kind}_both")
        precision = ratio(both, getattr(counts, f"{kind}_model"))
        recall = ratio(both, getattr(counts, f"{kind}_coach"))
        scores[f"token_{kind}_precision"] = precision
        scores[f"token_{kind}_recall"] = recall
        scores[f"token_{kind}_f1"] = f1(precision, recall)
    return scores


def underline_f1(counts: CaseCounts) -> float:
    """The character-level underline F1, from the counts the existing underline P and R come from."""
    if counts.refused:
        return 0.0
    return f1(
        ratio(counts.underline_both, counts.underline_model),
        ratio(counts.underline_both, counts.underline_coach),
    )


def underline_ratio(counts: CaseCounts) -> dict[str, float | None]:
    """The model's underline share of its selection, the coach's of theirs, and the first over the second.

    `None` where there is nothing to divide by: a model that selected nothing, a coach who underlined
    nothing.
    """
    model_share = (
        None
        if counts.refused or not counts.selection_model
        else counts.underline_model / counts.selection_model
    )
    coach_share = counts.underline_coach / counts.selection_coach if counts.selection_coach else None
    share_ratio = model_share / coach_share if model_share is not None and coach_share else None
    return {"model_share": model_share, "coach_share": coach_share, "ratio": share_ratio}


def extraction_miss(
    page: snapshots.ComparisonView, stretches: Sequence[snapshots.ComparisonView]
) -> ExtractionMiss:
    """How much of the coach's card, split at its omission markers, `page` does not hold at all.

    Each stretch is read from its start: the rest of it is found when the page holds it whole (at the
    stretch's start, or when it is at least :data:`MINIMUM_RUN_WORDS` words), else its longest prefix
    of at least that many whole words the page holds is found, else its first word is missing. The
    page is searched from its start every time: what is asked is whether the page holds the text at
    all, not where.
    """
    missing = 0
    for stretch in stretches:
        done = 0
        while done < len(stretch.text):
            remaining = stretch.text[done:]
            ends = [end - done for end in stretch.word_ends if end > done]
            if (done == 0 or len(ends) >= MINIMUM_RUN_WORDS) and remaining in page.text:
                break
            # A prefix the page holds means every shorter one is held too: search for the longest.
            usable = ends[MINIMUM_RUN_WORDS - 1 : -1]
            low, high, best = 0, len(usable) - 1, -1
            while low <= high:
                middle = (low + high) // 2
                if remaining[: usable[middle]] in page.text:
                    best, low = middle, middle + 1
                else:
                    high = middle - 1
            if best >= 0:
                done += usable[best]
                continue
            missing += ends[0]
            done += ends[0]
    return ExtractionMiss(sum(len(stretch.text) for stretch in stretches), missing)


def role_agreement(cards: Sequence[tuple[str, str | None]]) -> dict[str, Any]:
    """The model's `argument_role` guesses against the cards' types, as (type, guess) pairs.

    `agreed` of `nameable` cards (a type the model has a role for) got the role naming their type;
    `not_nameable` are answers and kritik cards, and `no_guess` are cards with no answer to guess from.
    `confusion` counts each (type, guess) pair.
    """
    agreed = nameable = not_nameable = no_guess = 0
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for card_type, guess in cards:
        if guess is None:
            no_guess += 1
            continue
        confusion[card_type][guess] += 1
        if card_type not in ROLE_OF_TYPE:
            not_nameable += 1
            continue
        nameable += 1
        agreed += ROLE_OF_TYPE[card_type] == guess
    return {
        "agreed": agreed,
        "nameable": nameable,
        "not_nameable": not_nameable,
        "no_guess": no_guess,
        "rate": agreed / nameable if nameable else None,
        "confusion": {card_type: dict(guesses) for card_type, guesses in confusion.items()},
    }


def breakdown_by_type(cards: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per card type, in :data:`~tests.evals.card_spans.card_types.CARD_TYPES` order, the cards' means.

    Each card is a mapping with `card_type`, `confirmed`, `scores` (metric to value or None) and
    `argument_role` (the model's guess, or None). A type holds `n`, `confirmed` (how many of its cards
    the coach has confirmed), the macro mean of each of :data:`TYPE_METRICS` its cards have, and the
    role agreement of its cards. A type with no card is left out.
    """
    present = [metric for metric in TYPE_METRICS if any(metric in card["scores"] for card in cards)]
    breakdown: dict[str, dict[str, Any]] = {}
    for card_type in CARD_TYPES:
        chosen = [card for card in cards if card["card_type"] == card_type]
        if not chosen:
            continue
        cell: dict[str, Any] = {
            "n": len(chosen),
            "confirmed": sum(1 for card in chosen if card["confirmed"]),
        }
        for metric in present:
            values = [card["scores"].get(metric) for card in chosen]
            known = [value for value in values if value is not None]
            cell[metric] = fmean(known) if known else None
        cell["roles"] = role_agreement([(card_type, card["argument_role"]) for card in chosen])
        breakdown[card_type] = cell
    return breakdown
