"""Which golden set a card span report was scored on: one digest, and the one definition of it.

The coach repairs golden cards (v1-e09-t37 is version 2 of the set), and a score on a repaired card is not
comparable with a score on the card before it. So each report names the set it was scored on
(`run.golden_set`), and `scripts/compare_card_span_reports.py` refuses two reports of different sets (the
PM's rulings of 2026-12-22, v1-e09-t18: Q7, and the card types after it). Nothing else in the repository
defines this digest.

**What it covers**, for each distinct card of the whole corpus, whatever split a run scores:

* the **tag** the card is cut for, read as the `research_need` in `case.json`, which is what the model is
  asked; `test_golden_set.py` fails for a case whose tag is not its need;
* the **type** the coach gave it (`card_type` in `card_types.json`), which a `card.select` version from
  1.4.0 on is told;
* the **article** (`normalized_text_sha256` of the snapshot: the text, not its address or fetch date);
* the coach's **selection** (`segments` in `expected.json`);
* the coach's **underlining** (its `underline` spans), with touching and overlapping ones as one.

**What it leaves out**: the case ID, so a card renamed is the same card; the highlighting, which is
reported and never judged; the cite and the spans' purposes; whether the coach has confirmed the type; and
how often a card appears, since two cases that are one card are scored once. The split is left out too: a
report has its own digest of it (`run.split_digest`), and the comparison refuses a difference in either.

**The sets.** :data:`GOLDEN_SETS` lists the digest of each version. A change to any of the five things
above is a new version: add it there, and `test_golden_set.py` fails until it is. A report written before
v1-e09-t18 names no set, and counts as version 1.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any, Final

from tests.evals.card_spans.card_types import CardType, type_of_card
from tests.evals.card_spans.corpus import GoldenCase

from debate_core.evidence.selection_guard import joined_ranges

__all__ = ["GOLDEN_SETS", "RUN_KEY", "golden_set_digest", "golden_set_name", "golden_set_of"]

RUN_KEY: Final = "golden_set"
"""The key of a report's `run` that holds the digest of the set it was scored on."""

GOLDEN_SETS: Final[Mapping[int, str]] = {
    1: "7c53dca5eab9522f07df703e98dd21c2fe2e20f79c0e5c52b68217debed54b59",
}
"""Each version of the committed golden set, by number, the last being the one in this checkout."""


def golden_set_digest(cases: Sequence[GoldenCase], types: Mapping[str, CardType]) -> str:
    """The SHA-256 of `cases` as a golden set: what the module docstring says it covers, and no text.

    `types` is the card types file read (`read_card_types`); a case it does not name is a `CardTypeError`.
    """
    cards = {
        json.dumps(
            {
                "tag": case.research_need,
                "type": type_of_card((case.case_id,), types).card_type,
                "article": case.record.normalized_text_sha256,
                "selection": joined_ranges(sorted(case.coach.segments)),
                "underline": joined_ranges(sorted(case.coach.underline)),
            },
            sort_keys=True,
        )
        for case in cases
    }
    return hashlib.sha256("\n".join(sorted(cards)).encode("utf-8")).hexdigest()


def golden_set_of(report: Mapping[str, Any]) -> str:
    """The digest of the set `report` was scored on: the one it names, or version 1's when it names none."""
    return (report.get("run") or {}).get(RUN_KEY) or GOLDEN_SETS[1]


def golden_set_name(digest: str) -> str:
    """How a message names a set: its version, or the start of a digest that is no listed version's."""
    for version, known in GOLDEN_SETS.items():
        if digest == known:
            return f"version {version}"
    return f"an unlisted set ({digest[:12]})"
