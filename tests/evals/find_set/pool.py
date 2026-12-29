"""Which articles the coach grades for each sentence, and in what order (v1-e43-t01, the PM's ruling 4).

Round one is what decides nDCG@10: today's first ten, the sources' order's first five, the sentence match's
first five and each source's own first result. Round two is the rest of today's first twenty. A doubtful
sentence starts with today's first ten alone, the most a web cut opens; its other rows wait, and the page
adds them if the coach gives one of the ten a 2 or a 3.

**Never above** :data:`MOST_ROWS`. Round two is cut from rank 20 upwards, here and, when a doubtful
sentence's other rows are added, on the page.

A row's id is keyed by the private random value, so rows in the order of their ids are shuffled, and an id
says nothing about its article.
"""

from __future__ import annotations

import hashlib
import hmac
from collections.abc import Mapping, Sequence
from typing import Any, Final

from tests.evals.find_set.saved_search import Rankings, SavedSearch
from tests.evals.find_set.split import EVENTS
from tests.evals.find_set.stopping import Stop

from debate_core.application.federated_dedupe import MergedCandidate
from debate_core.domain.discovery import DatePrecision

__all__ = ["MOST_ROWS", "add_rows", "make_pool", "row_id", "sentence_order"]

MOST_ROWS: Final = 450
POOL_FORMAT: Final = "find-set-pool/1"
ONE: Final = "one"
TWO: Final = "two"
REST: Final = "rest"
"""A doubtful sentence's other rows."""
ADDED: Final = "added"
"""Rows a later task's ranking brought in, graded in a sitting of their own."""


def row_id(secret: bytes, number: int, key: str) -> str:
    return hmac.new(secret, f"row {number} {key}".encode(), hashlib.sha256).hexdigest()[:16]


def sentence_order(events: Mapping[int, str], secret: bytes) -> list[int]:
    """The order the page shows the sentences in: shuffled, with the events taking turns."""
    turns = [
        sorted(
            (number for number, its in events.items() if its == event),
            key=lambda number: hmac.new(secret, f"turn {number}".encode(), hashlib.sha256).digest(),
        )
        for event in EVENTS
    ]
    longest = max(len(turn) for turn in turns)
    return [turn[place] for place in range(longest) for turn in turns if place < len(turn)]


def _date(article: MergedCandidate) -> str:
    if article.published_at is None:
        return ""
    form = {DatePrecision.YEAR: "%Y", DatePrecision.MONTH: "%Y-%m"}
    return article.published_at.strftime(form.get(article.date_precision or DatePrecision.DAY, "%Y-%m-%d"))


def _row(saved: SavedSearch, rankings: Rankings, key: str, group: str, secret: bytes) -> dict[str, Any]:
    article = rankings.articles[key]
    return {
        "id": row_id(secret, saved.number, key),
        "number": saved.number,
        "group": group,
        "place": rankings.today.index(key) + 1 if key in rankings.today else None,
        "key": key,
        "title": article.title,
        "outlet": article.publication or "",
        "date": _date(article),
        "snippet": article.snippet or "",
    }


def make_pool(
    searches: Sequence[tuple[SavedSearch, Rankings]], doubtful: frozenset[int], secret: bytes
) -> dict[str, Any]:
    """Every row of the first sitting, and the order its sentences are shown in."""
    rows: list[dict[str, Any]] = []
    for saved, ranked in searches:
        ten, twenty = set(ranked.today[:10]), set(ranked.today[:20])
        first = ten | set(ranked.providers[:5]) | set(ranked.sentence[:5]) | set(ranked.firsts)
        if saved.number in doubtful:
            groups = {ONE: ten, REST: (first | twenty) - ten}
        else:
            groups = {ONE: first, TWO: twenty - first}
        rows += [_row(saved, ranked, key, group, secret) for group, keys in groups.items() for key in keys]
    rows.sort(key=lambda row: row["id"])
    room = MOST_ROWS - sum(row["group"] == ONE for row in rows)
    if room < 0:
        raise Stop(f"round one alone is over {MOST_ROWS} rows; the PM rules on a smaller one")
    second = sorted((row for row in rows if row["group"] == TWO), key=lambda row: (row["place"], row["id"]))
    for keep, row in enumerate(second):
        row["keep"] = keep
    left_out = {row["id"] for row in second[room:]}
    return {
        "format": POOL_FORMAT,
        "order": sentence_order({saved.number: saved.event for saved, _ in searches}, secret),
        "sentences": {str(saved.number): saved.sentence for saved, _ in searches},
        "rows": [row for row in rows if row["id"] not in left_out],
        "left_out": len(left_out),
    }


def add_rows(
    pool: Mapping[str, Any],
    searches: Mapping[int, tuple[SavedSearch, Rankings]],
    wanted: Sequence[tuple[int, str]],
    secret: bytes,
) -> dict[str, Any]:
    """`pool` with a later ranking's articles, each named by its sentence and key; one it has stays."""
    rows = {row["id"]: row for row in pool["rows"]}
    for number, key in wanted:
        found = searches.get(number)
        if found is None or key not in found[1].articles:
            raise Stop(f"an added row of sentence {number} is not in its saved search")
        rows.setdefault(row_id(secret, number, key), _row(*found, key, ADDED, secret))
    return {**pool, "rows": sorted(rows.values(), key=lambda row: row["id"])}
