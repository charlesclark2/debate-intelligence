"""Cite reports written by hand, so each condition of ac2's rule can fail alone (v1-e09-t20).

Four cards: two dev, two held-out, one of which has no quals keys. The baseline scores every card the
same; the candidate raises the date from 0.5 to 1 and the quals from 0 to 0.5, and has quals on three
cards to the baseline's one.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from tests.evals.cites.report import summarize

__all__ = ["BASE", "baseline", "candidate", "report", "row"]


def row(
    case_id: str,
    split: str,
    fields: Mapping[str, float | None],
    *,
    quals_present: bool = False,
    model_verified: int = 0,
    model_unnamed: int = 0,
    quals_unstated: int = 0,
) -> dict[str, Any]:
    scored = [value for value in fields.values() if value is not None]
    return {
        "case_ids": [case_id],
        "split": split,
        "crossref": "no_doi",
        "scores": {
            **fields,
            "first_author": fields["author"] == 1.0,
            "title_exact": fields["title"] == 1.0,
            "quals_present": quals_present,
            "quals_words": 4 if quals_present else None,
            "cite_score": sum(scored) / len(scored),
            "integrity": {
                "model_verified": model_verified,
                "model_unnamed": model_unnamed,
                "quals_unstated": quals_unstated,
            },
        },
        "fields": {},
    }


def report(arm: str, rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    return {
        "format": "cite-eval/1",
        "run": {"arm": arm, "split": "all"},
        "cards": list(rows),
        "summary": summarize(rows),
    }


BASE = {"author": 1.0, "date": 0.5, "title": 0.8, "publication": 1.0, "quals": 0.0}


def baseline() -> dict[str, Any]:
    return report(
        "baseline",
        [
            row("ld-901", "dev", BASE),
            row("pf-901", "dev", BASE, quals_present=True),
            row("pf-902", "held-out", {**BASE, "quals": None}),
            row("policy-901", "held-out", BASE),
        ],
    )


def candidate(**changes: Callable[[dict[str, Any]], dict[str, Any]]) -> dict[str, Any]:
    better = {**BASE, "date": 1.0, "quals": 0.5}
    rows = [
        row("ld-901", "dev", better, quals_present=True),
        row("pf-901", "dev", better, quals_present=True),
        row("pf-902", "held-out", {**better, "quals": None}),
        row("policy-901", "held-out", better, quals_present=True),
    ]
    for case_id, change in changes.items():
        found = next(r for r in rows if r["case_ids"] == [case_id.replace("_", "-")])
        found.update(change(found))
    return report("candidate", rows)
