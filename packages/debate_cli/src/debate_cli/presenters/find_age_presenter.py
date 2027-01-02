"""What `find` says about the age of its articles (v1-e43-t16). The coach approves these words.

A find with no date has one line, before it searches. One with a date says how many older articles it left
out, always, and when few or none from the date on were found. An article with no date was kept, and is
counted apart.
"""

from __future__ import annotations

from datetime import date
from typing import Final

from debate_cli.output import JsonValue
from debate_core.application.federated_search_types import SearchOutcome
from debate_core.domain import SearchStatus

__all__ = ["FEW", "age_json", "age_limit_line", "age_result_lines"]

FEW: Final = 10
"""Under this many articles from the date on, a find says that an earlier date would bring more: the most
articles one web cut asks for."""


def age_limit_line(since: date | None) -> str:
    """Said before the search: the date that was given, or that one can be."""
    if since is None:
        return "Age limit: none. If your sentence is about how things stand now, add --since and a date."
    return f"Age limit: {since.isoformat()}, the date you gave."


def age_result_lines(since: date, outcome: SearchOutcome) -> list[str]:
    """Said after a search from `since` on."""
    dated, undated = _dated_and_undated(outcome)
    lines = [
        f"Left out for age: {_articles(outcome.left_out_for_age, 'older ')}. "
        "The sources were asked only for newer ones, so most old articles never came."
    ]
    if outcome.status is SearchStatus.FAILED:
        return lines
    if dated == 0:
        lines.append(f"No article from {since.isoformat()} or later was found. Try an earlier date.")
    elif dated < FEW:
        verb = "is" if dated == 1 else "are"
        lines.append(
            f"Only {_articles(dated)} {verb} from {since.isoformat()} or later. "
            "An earlier date would bring more."
        )
    if undated == 1:
        lines.append("No date: 1 article. It was kept. Check when it was written.")
    elif undated:
        lines.append(f"No date: {_articles(undated)}. They were kept. Check when they were written.")
    return lines


def age_json(since: date, outcome: SearchOutcome) -> dict[str, JsonValue]:
    """The same facts, as `claim.age_limit` in the report and the JSON."""
    dated, undated = _dated_and_undated(outcome)
    return {
        "since": since.isoformat(),
        "left_out_for_age": outcome.left_out_for_age,
        "dated": dated,
        "undated": undated,
    }


def _dated_and_undated(outcome: SearchOutcome) -> tuple[int, int]:
    """Every article the find can try, by whether it has a date."""
    every = (*outcome.ranked_candidates, *outcome.further_ranked)
    undated = sum(entry.candidate.published_at is None for entry in every)
    return len(every) - undated, undated


def _articles(number: int, kind: str = "") -> str:
    return f"{number} {kind}{'article' if number == 1 else 'articles'}"
