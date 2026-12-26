"""The cite eval's report, and the local detail beside it (v1-e09-t20).

**The report** is committed (`tests/evals/baselines/cites/`). It holds scores, counts, case IDs and the
source each field was read from, never a word of a page or of the gold: the repository is public. Per
card: its case IDs, split, the Crossref outcome, its scores (:class:`~tests.evals.cites.metrics.CardScores`)
and each scored field's source and whether it is verified. Then a summary of all its cards, and one for
each split it holds, in the form t15's paired comparison reads (`cards` rows with `case_ids` and `split`).

**The detail** stays on the operator's machine, outside every checkout: each card's cite as resolved,
the gold beside it, and every field's `raw`, for reading why a card scored as it did.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict
from statistics import fmean
from typing import Any, Final

from tests.evals.cites.metrics import FIELDS, Integrity, corpus_cite_score
from tests.evals.cites.runner import CiteRun

from debate_core.application.citation_service import stated_day
from debate_core.domain import Citation

__all__ = ["REPORT_FORMAT", "build_report", "card_row", "detail_row", "summarize"]

REPORT_FORMAT: Final = "cite-eval/1"
INTEGRITY_COUNTS: Final = tuple(Integrity().as_json())
_CITATION_FIELD: Final = {
    "author": "authors",
    "date": "published_at",
    "title": "title",
    "publication": "publication",
    "quals": "author_credentials",
}
"""Each scored field's field of :class:`~debate_core.domain.Citation`."""


def card_row(run: CiteRun) -> dict[str, Any]:
    """`run`'s row of the committed report: scores and sources, no text."""
    citation = run.resolution.citation
    fields = {}
    for name in FIELDS:
        field = getattr(citation, _CITATION_FIELD[name])
        fields[name] = {"source": field.source.value, "verified": field.verified}
    return {
        "case_ids": list(run.group.case_ids),
        "split": run.split,
        "crossref": run.resolution.crossref.value,
        "scores": run.scores.as_json(),
        "fields": fields,
    }


def _values(citation: Citation) -> dict[str, Any]:
    day = stated_day(citation.published_at)
    authors = citation.authors.value
    return {
        "author": list(authors) if authors is not None else None,
        "date": day.isoformat() if day is not None else None,
        "date_precision": citation.published_at_precision.value,
        "title": citation.title.value,
        "publication": citation.publication.value,
        "quals": citation.author_credentials.value,
    }


def detail_row(run: CiteRun) -> dict[str, Any]:
    """`run`'s row of the local detail: the cite and the gold as text, the scores, and each field's `raw`."""
    citation = run.resolution.citation
    return {
        "case_ids": list(run.group.case_ids),
        "split": run.split,
        "crossref": run.resolution.crossref.value,
        "doi": run.resolution.doi,
        "cite": _values(citation),
        "gold": asdict(run.gold),
        "scores": run.scores.as_json(),
        "raw": {name: getattr(citation, _CITATION_FIELD[name]).raw for name in FIELDS},
    }


def _mean(values: Sequence[float | None]) -> float | None:
    scored = [value for value in values if value is not None]
    return fmean(scored) if scored else None


def summarize(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Each field's mean over `rows` (quals over the cards whose gold has them), the cite score, counts."""
    scores = [row["scores"] for row in rows]
    means = {name: _mean([card[name] for card in scores]) for name in FIELDS}
    return {
        "cards": len(rows),
        "fields": means,
        "cite_score": corpus_cite_score(means),
        "first_author": sum(1 for card in scores if card["first_author"]),
        "title_exact": sum(1 for card in scores if card["title_exact"]),
        "quals_scored": sum(1 for card in scores if card["quals"] is not None),
        "quals_present": sum(1 for card in scores if card["quals_present"]),
        "integrity": {
            count: sum(card["integrity"].get(count, 0) for card in scores) for count in INTEGRITY_COUNTS
        },
    }


def build_report(
    runs: Sequence[CiteRun], *, arm: str, split: str, facts: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """The committed report of `runs`: `arm` names the configuration, `split` the cards it ran, and
    `facts` adds to the run's record (the commit, the prompt version, the cost)."""
    rows = [card_row(run) for run in runs]
    splits = sorted({row["split"] for row in rows})
    return {
        "format": REPORT_FORMAT,
        "run": {"arm": arm, "split": split, **(facts or {})},
        "cards": rows,
        "summary": summarize(rows),
        "by_split": {name: summarize([row for row in rows if row["split"] == name]) for name in splits},
    }
