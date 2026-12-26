"""The second cite set: arXiv papers and report PDFs, kept outside every checkout (v1-e09-t41).

The golden cards hold no arXiv link, so their score cannot show what a fix to arXiv cites does. This set is
the pages behind one evening's cuts, picked because some of their cites were wrong. It says whether those
faults are fixed, not how often a cite is right, and its score is never added to the golden cards' score.

**Its sources are not named in this repository, which is public** (the PM's ruling P10, 2026-12-24): what a
team is reading tells its opponents something. So one folder on the operator's Mac holds everything:

    cases.json       each case's snapshot record, in the frozen golden cases' format
    cite_gold.json   each case's cite as the coach would print it (`cite-gold/1`)
    snapshots/       a copy of each page, checked against its recorded digests before it is read
    pages/           each arXiv paper's abstract page, saved once
    cassettes/       the recorded `cite.choose` answers
    reports/         the scores, one file an arm
    detail/          each cite as text beside its gold

Cases have neutral numbers. CI holds none of this and does not score the set. A run without the folder stops
and says what is missing (:func:`read_second_set`).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from tests.evals.card_spans.corpus import (
    CardGroup,
    SetupError,
    group_cases,
    outside_checkout,
    read_frozen_corpus,
)
from tests.evals.cites.gold import CiteGold, check_covers, read_gold

__all__ = ["DEFAULT_FOLDER", "SECOND_SET", "SecondSet", "read_second_set"]

SECOND_SET: Final = "arxiv-and-reports"
"""The set's name in `--set`, and the split every one of its cases is in."""

DEFAULT_FOLDER: Final = Path("~/.debate-intelligence/arxiv-and-report-cites")


@dataclass(frozen=True)
class SecondSet:
    """The set as read from its folder."""

    folder: Path
    groups: tuple[CardGroup, ...]
    gold: Mapping[str, CiteGold]

    @property
    def splits(self) -> dict[str, str]:
        return dict.fromkeys(self.gold, SECOND_SET)

    @property
    def unconfirmed(self) -> int:
        """How many of its gold cites the coach has not confirmed yet."""
        return sum(1 for entry in self.gold.values() if not entry.confirmed)


def read_second_set(folder: Path, gold_file: Path | None = None) -> SecondSet:
    """The set in `folder`; :class:`SetupError` when it is inside a checkout or a part of it is missing.
    `gold_file` scores it against another gold than its own, such as the one before a ruling changed it."""
    resolved = outside_checkout(folder, SECOND_SET)
    missing = [
        name for name in ("cases.json", "cite_gold.json", "snapshots") if not (resolved / name).exists()
    ]
    if missing:
        raise SetupError(
            f"the {SECOND_SET} set is not on this machine: {resolved} has no {', '.join(missing)}. It is "
            "kept out of the repository on purpose, on the operator's Mac only, and CI does not score it"
        )
    cases = read_frozen_corpus(resolved / "cases.json")
    gold = read_gold(resolved / "cite_gold.json" if gold_file is None else gold_file)
    check_covers(gold, [case.case_id for case in cases])
    return SecondSet(folder=resolved, groups=tuple(group_cases(cases)), gold=gold)
