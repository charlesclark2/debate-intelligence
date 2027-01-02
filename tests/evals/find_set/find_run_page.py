"""The committed page of the run's figures, written from its counts alone (v1-e43-t02).

What goes in is each finished find's line of counts, the saved searches' times, the usage log's records of the
set's readings and the hand check's counts. What comes out is counts, seconds, dollars, versions and ids: no
sentence, link, title, name or host. A held-out sentence is in the totals of its event and nowhere else.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date, timedelta
from typing import Any, Final

from tests.evals.find_set.find_run import NEEDED_TASKS, Outcome
from tests.evals.find_set.hand_check import ANSWERS, CHECKED_CLASSES
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.recorder import SPEND_FILE
from tests.evals.find_set.saved_search import SavedSearch
from tests.evals.find_set.split import EVENTS

from debate_core.application.find_meter import Work
from debate_core.application.find_stages import READ_STAGES, ArticleStage
from debate_core.application.finds_added_up import AddedUp, Amounts, Find, Total, add_up, find_of_line
from debate_core.integrations.models.usage import UsageLog

__all__ = ["PAGE_PATH", "page_of", "readings_of"]

PAGE_PATH: Final = "docs/data/find-stages.md"

STAGES: Final = {
    ArticleStage.KNOWN_CLOSED: "Known to be closed, so not asked for",
    ArticleStage.PAYWALL: "Behind a paywall",
    ArticleStage.BLOCKED: "The site refused the tool",
    ArticleStage.ROBOTS_RULE: "The site's robots rules forbid it",
    ArticleStage.NOT_FOUND: "No page there",
    ArticleStage.TYPE_NOT_READ: "A kind of file the tool doesn't read",
    ArticleStage.NO_USABLE_ANSWER: "No usable answer",
    ArticleStage.TOO_LITTLE_TEXT: "Too little text on the page",
    ArticleStage.ARTICLE_IN_A_PDF: "The page only shows the article as a PDF",
    ArticleStage.PDF_UNREADABLE: "A PDF refused as unreadable",
    ArticleStage.MARKUP_REFUSED: "A page whose markup was refused",
    ArticleStage.DOES_NOT_SUPPORT: "Doesn't support the sentence",
    ArticleStage.MODEL_FAILED: "A model call failed, no card",
    ArticleStage.MONEY_REFUSED: "No money left for its call",
    ArticleStage.OUT_OF_TIME: "Out of time",
    ArticleStage.NO_CARD: "Another failure, no card",
    ArticleStage.ONLY_THE_CITE: "Card with only its cite not confirmed",
    ArticleStage.CARD_NOT_VERIFIED: "Card not verified",
    ArticleStage.CARD_VERIFIED: "Card verified",
}
"""Each stage in plain words. A stage a later task adds needs its words here before the page is written."""

WORKS: Final = {
    Work.READING: "Reading the sentence (recording)",
    Work.SEARCHING: "Searching (recording)",
    Work.OPENING: "Opening articles",
    Work.CHOOSING: "Choosing the passage",
    Work.MARKING: "Underlining",
    Work.CITE: "The cite",
    Work.CHECKING: "Checking the card",
    Work.WRITING: "Writing the files",
    Work.REST: "Everything else",
}
_ALL: Final = "All"


def readings_of(folder: PrivateFolder, log: UsageLog) -> tuple[Find, ...]:
    """What each reading of the recording took and cost, from the usage log's records of its runs."""
    kept = folder.read_json(SPEND_FILE) or {"runs": []}
    runs = {row["run_id"]: date.fromisoformat(row["day"]) for row in kept["runs"]}
    days = {day + timedelta(days=step) for day in runs.values() for step in (-1, 0, 1)}
    seconds: defaultdict[str, float] = defaultdict(float)
    usd: defaultdict[str, float] = defaultdict(float)
    for record in (one for day in sorted(days) for one in log.read(day) if one.run_id in runs):
        seconds[record.run_id] += record.latency_ms / 1000
        usd[record.run_id] += record.estimated_cost_usd or 0.0
    name = Work.READING.value
    return tuple(Find(web=False, seconds={name: seconds[run]}, usd={name: usd[run]}) for run in seconds)


def _searched(search: SavedSearch) -> float:
    """How long its search took: every source is asked at once, so its slowest call's time."""
    return max((status.elapsed_ms for status in search.statuses), default=0.0) / 1000


def page_of(
    outcomes: Mapping[int, Outcome],
    *,
    searches: Mapping[int, SavedSearch],
    readings: Sequence[Find],
    about: Mapping[str, Any],
    check: Mapping[str, Any],
    nothing_to_find: frozenset[int],
    spent_usd: float,
) -> str:
    """The page. `about` is the run's own file: its commit, its pins and which tasks were in."""
    finds: dict[int, Find] = {}
    for number, outcome in outcomes.items():
        find = find_of_line(outcome.line)
        finds[number] = replace(
            find, seconds={**find.seconds, Work.SEARCHING.value: _searched(searches[number])}
        )
    parts = [work.value for work in Work]
    groups = {
        _ALL: add_up(list(finds.values()), parts),
        **{
            event: add_up([finds[number] for number, one in outcomes.items() if one.event == event], parts)
            for event in EVENTS
        },
    }
    read = add_up(list(readings), [Work.READING.value])
    everything = groups[_ALL]
    empty = [number for number in outcomes if number in nothing_to_find]
    without = sum(finds[number].counts.get(ArticleStage.CARD_VERIFIED.value) == 0 for number in empty)
    tasks = about["tasks"]
    second_part = next(there for task, there in tasks.items() if task not in NEEDED_TASKS)
    days = sorted({outcome.line.date.isoformat() for outcome in outcomes.values()})
    lines = [
        "<!-- docs-index: Where finds end, what each part takes and costs, measured once on the find test "
        "set's sentences (counts only) -->",
        "# Where finds end",
        "",
        f"One run of `find` over {len(outcomes)} of the {len(searches)} sentences of the "
        "[find test set](find-test-set.md) (`v1-e43-t02`). "
        f"`scripts/run_find_test_set.py write-page` wrote this page from the run's counts.",
        "",
        "## How it was run",
        "",
        f"- **When:** {' and '.join((days[0], days[-1]) if len(days) > 1 else days)} (UTC), "
        f"at commit `{about['commit']}`.",
        "- **What was searched:** nothing. Each find started from the sentence's saved search, in its "
        "completed version, in today's ranking.",
        "- **When a find stopped:** at 1 verified card, 10 articles asked for (refused ones count) or 3 "
        "articles cut, as the web's cut does. The web's clock and its money limit for a job were not used.",
        f"- **Already in:** {', '.join(NEEDED_TASKS)}. "
        f"The second part of v1-e09-t21 was {'in' if second_part else 'not in'}.",
        f"- **Settings:** {'; '.join(f'{name}: {value}' for name, value in about['pins'].items())}.",
        f"- **Prompts, and in how many finds:** {_versions(everything, 'prompts')}.",
        f"- **Models, and in how many finds:** {_versions(everything, 'models')}.",
        f"- **It cost ${spent_usd:.2f}** in all, finds that were cut again included. "
        "A call whose price never came counts as the most it could cost.",
        "- Held-out sentences are in the totals of their event and are shown nowhere else.",
        "",
        "## Where the articles ended",
        "",
        "A share is of the articles tried.",
        "",
        *_table(
            "Articles",
            groups,
            [
                ("Found", _counted("found", share=False)),
                ("**Tried**", _counted("tried", share=False)),
                ("Not reached", _counted("not_reached", share=False)),
                *((STAGES[s], _counted(s.value)) for s in ArticleStage if s not in READ_STAGES),
                ("Whole articles opened", _counted("opened_in_full")),
                ("Short pages read", _counted("short_pages_read")),
                ("Read the second way", _counted("second_way_of_reading")),
            ],
        ),
        "",
        "Of the pages that were read, whole articles + short pages:",
        "",
        *_table("Pages read", groups, [(STAGES[stage], _whole_and_short(stage)) for stage in READ_STAGES]),
        "",
        *_reasons(everything),
        f"**Sentences with nothing to find:** {without} of {len(empty)} finds ended with no verified card.",
        "",
        "## Seconds",
        "",
        "The middle find, and the slowest tenth: nine finds in ten took that or less.",
        "",
        "**The reading's and the searching's seconds come from the saved recording, not from this run.** The "
        "reading's are its model calls' own, and are not split by event. The searching's are the slowest "
        "source's, which is close to the whole search. They are in no total here.",
        "",
        *_table(
            "Seconds",
            groups,
            [
                ("**This run, from ranking to files**", _seconds("command")),
                *(
                    (WORKS[work], _seconds(work.value) if work is not Work.READING else _reading(read, _time))
                    for work in Work
                ),
            ],
        ),
        "",
        "## Dollars",
        "",
        "All finds together, and the middle find. The reading's dollars are the recording's.",
        "",
        *_table(
            "Dollars",
            groups,
            [
                ("**This run**", _usd("command")),
                *(
                    (WORKS[work], _usd(work.value) if work is not Work.READING else _reading(read, _money))
                    for work in Work
                    if work is not Work.SEARCHING
                ),
                ("**For each verified card**", lambda added, _: _each_card(added)),
            ],
        ),
        "",
        "## The hand check",
        "",
        f"The coach opened each of the {check['pages']} pages the run classed as closed, once, in a private "
        "window, and said whether the whole article can be read there without paying or signing in. **A "
        "class is wrong where it can.**",
        "",
        f"| Class | Pages | {' | '.join(words for _, words in ANSWERS)} | Class wrong |",
        "|---|---|" + "---|" * (len(ANSWERS) + 1),
        *(_checked(name, check["counts"][name]) for name in CHECKED_CLASSES.values()),
        "",
        "A page given both classes, by two finds, is in both rows.",
        "",
    ]
    return "\n".join(lines)


def _versions(added: AddedUp, what: str) -> str:
    return ", ".join(f"{code} ({count})" for code, count in added.versions[what].items())


type _Cell = Callable[[AddedUp, str], str]


def _table(title: str, groups: Mapping[str, AddedUp], rows: Sequence[tuple[str, _Cell]]) -> list[str]:
    heads = " | ".join(f"{name} ({added.finds} finds)" for name, added in groups.items())
    return [
        f"| {title} | {heads} |",
        "|---|" + "---|" * len(groups),
        *(
            f"| {label} | {' | '.join(cell(added, name) for name, added in groups.items())} |"
            for label, cell in rows
        ),
    ]


def _counted(name: str, *, share: bool = True) -> _Cell:
    return lambda added, _: _total(added, added.counts[name], share=share)


def _total(added: AddedUp, total: Total | str, parts: str | None = None, *, share: bool = True) -> str:
    if not isinstance(total, Total):
        return total
    shared = f" ({total.share_of_tried:.0%})" if share and total.share_of_tried is not None else ""
    resting = "" if total.finds == added.finds else f", in {total.finds} finds"
    return f"{parts or total.count}{shared}{resting}"


def _whole_and_short(stage: ArticleStage) -> _Cell:
    def cell(added: AddedUp, _: str) -> str:
        whole, short = (added.counts[f"{stage.value}.{kind}"] for kind in ("whole", "short"))
        if not isinstance(whole, Total) or not isinstance(short, Total):
            return "not recorded"
        return _total(added, added.counts[stage.value], f"{whole.count} + {short.count}")

    return cell


def _reasons(added: AddedUp) -> list[str]:
    reasons = added.no_usable_answer
    if not isinstance(reasons, dict) or not reasons:
        return []
    return [f"No usable answer, by reason: {', '.join(f'`{r}` {n}' for r, n in reasons.items())}.", ""]


def _time(amounts: Amounts | str) -> str:
    if not isinstance(amounts, Amounts) or amounts.middle is None or amounts.slowest_tenth is None:
        return "not recorded"
    return f"{amounts.middle:.1f}, {amounts.slowest_tenth:.1f}"


def _money(amounts: Amounts | str) -> str:
    if not isinstance(amounts, Amounts) or amounts.middle is None:
        return "not recorded"
    unknown = f", {amounts.unknown} unknown" if amounts.unknown else ""
    return f"${amounts.total:.4f}, ${amounts.middle:.4f}{unknown}"


def _seconds(name: str) -> _Cell:
    return lambda added, _: _time(added.seconds[name])


def _usd(name: str) -> _Cell:
    return lambda added, _: _money(added.usd[name])


def _reading(read: AddedUp, said: Callable[[Amounts | str], str]) -> _Cell:
    amounts = (read.seconds if said is _time else read.usd)[Work.READING.value]
    return lambda _, name: said(amounts) if name == _ALL else "not split"


def _each_card(added: AddedUp) -> str:
    usd = added.usd_for_each_verified_card
    if usd is None:
        return "no verified card"
    return usd if isinstance(usd, str) else f"${usd:.4f}"


def _checked(name: str, counts: Mapping[str, int]) -> str:
    given = [counts.get(answer, 0) for answer, _ in ANSWERS]
    return f"| {name} | {sum(given)} | {' | '.join(map(str, given))} | {given[0]} |"
