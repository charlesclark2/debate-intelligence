"""Writes the coach's grading page: one HTML file that opens from the disk and asks no network anything
(v1-e43-t01, the PM's rulings 4, 5, 7 and 9 and condition B of 2026-12-29).

The page's text and script are `grading_page.html` beside this file. What it is given here is the rows and
no more: no rank, no source, no link and no part is in what it shows. The question and the four grades are
the coach's own approved words.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any, Final

from tests.evals.find_set.pool import ADDED, MOST_ROWS, ONE, REST, TWO

from debate_core.application.cut_jobs.choices import card_type_name
from debate_core.evidence.card_types import CardType

__all__ = ["GRADES", "NO_CARD_TYPE", "QUESTION", "made_up_pool", "page_for"]

QUESTION: Final = "From what you see here, would you open this to cut a card for this sentence?"
GRADES: Final = {
    3: "I'd open this first. It looks like it says just what the sentence says",
    2: "I'd open it. It probably supports the sentence, or a good part of it",
    1: "Right subject, but I don't expect a card for this sentence from it",
    0: "No use for this sentence: another subject, or it argues the other side",
}
"""Approved by the coach on 2026-12-29, word for word."""
NO_CARD_TYPE: Final = "none"

_TEMPLATE: Final = Path(__file__).resolve().parent / "grading_page.html"
_SHOWN: Final = ("id", "title", "outlet", "date", "snippet", "keep")


def page_for(
    pool: Mapping[str, Any], *, graded: Collection[str], typed: Collection[str], made_up: bool = False
) -> tuple[str, str]:
    """The page's id and HTML. Once the pool has added rows, the page shows only what nobody has graded."""
    rows = pool["rows"]
    second_sitting = any(row["group"] == ADDED for row in rows)
    if second_sitting:
        rows = [{**row, "group": ONE} for row in rows if row["id"] not in graded and row["group"] == ADDED]

    def shown(number: int, group: str) -> list[dict[str, Any]]:
        return [
            {name: row[name] for name in _SHOWN if name in row}
            for row in rows
            if row["number"] == number and row["group"] == group
        ]

    sentences = [
        {
            "n": number,
            "text": pool["sentences"][str(number)],
            "one": shown(number, ONE),
            "two": shown(number, TWO),
            "rest": shown(number, REST),
            "type": not second_sitting or str(number) not in typed,
        }
        for number in pool["order"]
    ]
    document: dict[str, Any] = {
        "sentences": [one for one in sentences if one["one"]],
        "most": MOST_ROWS,
        "question": QUESTION,
        "grades": [[grade, line] for grade, line in GRADES.items()],
        "types": [
            *([one.value, card_type_name(one)] for one in CardType),
            [NO_CARD_TYPE, "None of these"],
        ],
        "made_up": made_up,
    }
    ids = [row["id"] for row in rows]
    page = hashlib.sha256(json.dumps([made_up, *ids]).encode()).hexdigest()[:16]
    document["page"] = page
    data = json.dumps(document, ensure_ascii=True).replace("<", "\\u003c")
    return page, _TEMPLATE.read_text(encoding="utf-8").replace("@@DATA@@", data)


def made_up_pool() -> dict[str, Any]:
    """Three invented sentences with invented articles, for the coach to try the page on."""
    sentences = {
        "1": "Village bakeries that open before dawn sell more bread than those that open at eight",
        "2": "Painting lighthouses in stripes makes them easier to see in fog",
        "3": "Teaching geese to queue shortens the wait at the pond",
    }
    rows: list[dict[str, Any]] = []
    for number, subject in ((1, "bakery"), (2, "lighthouse"), (3, "goose queue")):
        for place in range(1, 9 if number == 1 else 6):
            words = f"An invented passage about the {subject}, written only to try this page out. "
            rows.append(
                {
                    "id": hashlib.sha256(f"{number} {place}".encode()).hexdigest()[:16],
                    "number": number,
                    "group": TWO if number == 1 and place > 5 else REST if number == 3 and place > 3 else ONE,
                    "place": place,
                    "keep": place - 6,
                    "title": f"Made-up article {place} on the {subject}",
                    "outlet": "" if place == 2 else "The Invented Journal",
                    "date": "" if place == 3 else f"2026-0{place}",
                    "snippet": "" if place == 4 else words * (12 if place == 1 else 3),
                }
            )
    rows.sort(key=lambda row: row["id"])
    return {"order": [1, 2, 3], "sentences": sentences, "rows": rows}
