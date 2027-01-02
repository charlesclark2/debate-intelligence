"""`debate-research find "<sentence>" --topic <id>`: one sentence in, its best cards cut (v1-e08-t31).

The coach's ask (2026-12-14): give the tool one sentence saying what the card should prove, and it
searches and cuts the card. `search --auto-cut` needs a query, a taxonomy `--argument` and `--need`, and
`--output`; `find` needs the sentence and the topic.

1. **Read.** :class:`~debate_core.application.claim_reading.ClaimReader` sends the sentence to
   `search.claim` on the `high_volume` route and gets 2 to 4 search queries and, where one fits, the
   taxonomy argument and need the sentence is part of. Anything it cannot use falls open to the sentence
   alone as the one query, with no argument, and the warning says why. What it read is printed (on
   stderr) before anything is searched: the argument and need, or `none`, and the queries.
2. **Search.** The federated search runs as `search` runs it, over the same providers, stages and
   store (:func:`~debate_cli.search_run.run_search`), asking the reading's queries; the stored search's
   query is the sentence. With `--since DATE` the sources are asked for that date, and older articles they
   send anyway are left out of the ranking and counted (:mod:`debate_core.application.age_limit`,
   v1-e43-t16). The reading never sets a date, and nothing moves one.
3. **Cut.** `search --auto-cut`'s batch (:func:`~debate_cli.search_auto_cut.auto_cut`) cuts the ranked
   results in order until `--cards` cards are VERIFIED, 20 articles were read, the results or another
   limit run out (v1-e43-t13), or the budget guard refuses a call, into one .docx bundle with its
   manifest and report. Every card is cut for the coach's sentence itself: the research need the model
   is told is the sentence, with no argument, and the bundle's block heading is the sentence. The
   inferred argument and need are printed and kept in the report's `claim`, and change nothing cut
   (until v1-e09-t17 wires cutting by argument type).

`--max-cost` is one limit for the whole command, the reading's call and every cut's: the budget guard
puts each call to it before the call is made. A reading the guard refuses falls open, and the first
cut's call is then put to the guard in its turn, so a run with no room ends with exit 9 and its report.

## Files

`--output` is the bundle, `<name>.docx`; its manifest and report are written beside it as `search
--auto-cut`'s are. Without `--output`, the bundle is named after the sentence's first six words, in the
working directory (`autonomous-weapons-lower-the-threshold-for.docx`). The report carries everything
`search --auto-cut`'s does, and `claim`: the sentence, the queries asked, the argument and need, and
the warning when the reading fell open, and with `--since`, the date and what it left out. Every find also adds one line of counts, with none of its words, to a
file in the data directory (:mod:`debate_cli.find_count`).

## Exit codes

As `search --auto-cut`'s: 0 when `--cards` cards are VERIFIED, 8 when the results or a limit ran out and
fewer were, 9 when the budget guard stopped it short. A search that could not give results ends as `search`
does, with nothing cut: 1, 3 or 7, with the reading in the details. 2 for a usage error, an unknown
`--topic` among them, before any model call.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Coroutine
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Annotated, Any, Final

import typer

from debate_cli.context import CliContext, cli_context, command_name
from debate_cli.exit_codes import ExitCode, exit_code_for_search
from debate_cli.find_count import FindCount, counting
from debate_cli.options.budget import MaxCost
from debate_cli.output import JsonValue
from debate_cli.presenters.find_age_presenter import age_json, age_limit_line, age_result_lines
from debate_cli.presenters.search_narrowing import SearchCommandLine
from debate_cli.presenters.search_presenter import footer_lines, outcome_failure, search_payload
from debate_cli.search_auto_cut import AutoCutOptions, auto_cut, auto_cut_options
from debate_cli.search_run import run_search
from debate_core.application.batch_cut_service import BatchNeed
from debate_core.application.claim_reading import ClaimReading
from debate_core.application.federated_search_types import SearchRequest
from debate_core.application.find_meter import Work, working_on
from debate_core.domain import SearchFilters

__all__ = ["DEFAULT_CARDS", "default_output", "find", "reading_json", "reading_lines"]

DEFAULT_CARDS: Final = 3
"""How many VERIFIED cards a find cuts unless `--cards` says otherwise."""

MAX_CARDS: Final = 50
"""The most `--cards` asks for: `--auto-cut`'s own bound."""

DATE_FORMAT: Final = "%Y-%m-%d"

_NAME_WORDS: Final = 6
"""How many of the sentence's words name the bundle when `--output` is not given."""


def find(
    ctx: typer.Context,
    sentence: Annotated[
        str,
        typer.Argument(
            metavar="SENTENCE",
            help='What the card should prove, in one sentence, e.g. "autonomous weapons lower the threshold '
            'for war".',
        ),
    ],
    topic: Annotated[
        str,
        typer.Option(
            "--topic",
            help="The debate topic, e.g. ld-2027-jan-feb-military-ai: its arguments are what the sentence is "
            "read against, and its government sources are asked too.",
        ),
    ],
    cards: Annotated[
        int,
        typer.Option(
            "--cards",
            metavar="N",
            min=1,
            max=MAX_CARDS,
            help=f"Cut until N cards are VERIFIED, 1 to {MAX_CARDS}.",
        ),
    ] = DEFAULT_CARDS,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            dir_okay=False,
            writable=True,
            help="The .docx bundle. Its manifest and report, <name>.manifest.json and <name>.report.json, "
            "are written beside it. Default: the sentence's first six words, .docx, in this directory.",
        ),
    ] = None,
    card_format: Annotated[
        str | None,
        typer.Option(
            "--card-format",
            metavar="PROFILE",
            help="The bundle's team format profile, team-default, flow or plain.",
        ),
    ] = None,
    since: Annotated[
        datetime | None,
        typer.Option(
            "--since",
            formats=[DATE_FORMAT],
            help="Leave out articles from before this date. Use it when the sentence is about how things "
            "stand now: give the day something changed, or about a year ago.",
        ),
    ] = None,
    max_cost: MaxCost = None,
) -> None:
    """Read one sentence saying what a card should prove, search for it, and cut its best cards.

    A model turns the sentence into 2 to 4 search queries and, where one fits, the argument and need on
    the topic it is part of; both are printed before the search. If the model cannot be used, the
    sentence alone is searched, and a warning says so. The results are then cut in rank order, skipping
    any that are paywalled, blocked or robots-disallowed, until N cards are VERIFIED or 20 articles were
    read. An article that can't be read is not one of the 20: the next result is tried, up to 40 in all,
    and past the first 20 none is started after 10 minutes. Every card is cut for the sentence itself.
    Verified cards go under one block heading, the sentence, in the bundle; UNVERIFIED cards only in its
    separate "UNVERIFIED — not finished cards" section, and never count toward N. A table and the report
    say what became of each result.

    With `--since`, the sources are asked only for articles from that date on, and older ones they send
    anyway are left out. Articles with no date that come are kept. The date is never moved: with few
    articles left, the find says so. With no `--since`, articles of any age are searched.

    Exit codes:
    0  N cards are VERIFIED
    1  no provider was asked: each one is not enabled or has no key, named with its cure
    2  usage error, for example an unknown --topic (the valid ones are listed)
    3  no provider answered: each failed, timed out or was skipped
    7  every provider answered, and nothing matched
    8  short: the results or a limit ran out, and fewer than N cards are VERIFIED
    9  budget exceeded: the budget guard stopped it short of N cards
    """
    cli = cli_context(ctx)
    if not sentence.strip():
        raise typer.BadParameter("say in one sentence what the card should prove", param_hint="SENTENCE")
    options = auto_cut_options(
        cli,
        wanted=cards,
        output=output if output is not None else default_output(sentence),
        card_format=card_format,
        concurrency=None,
        max_cost=max_cost,
        expanded=True,
    )
    assert options is not None, "a find always cuts"
    cli.services.search_topics().check(topic)
    oldest = _checked(since, today=cli.services.clock()().date())
    with counting(cli, "find") as count:
        count.topic = topic
        _find(cli, ctx, sentence, topic, oldest, options, count)


def _find(
    cli: CliContext,
    ctx: typer.Context,
    sentence: str,
    topic: str,
    since: date | None,
    options: AutoCutOptions,
    count: FindCount,
) -> None:
    """Read, search and cut, with `count` counting it."""
    with working_on(Work.READING):
        reading = asyncio.run(cli.services.claim_reader().read(sentence, topic_id=topic))
    for line in reading_lines(cli, reading, since):
        cli.output.note(line)
    claim = reading_json(reading)
    outcome = run_search(
        cli,
        ctx,
        SearchRequest(
            query=reading.sentence,
            queries=reading.queries,
            topic_id=topic,
            filters=SearchFilters(
                since=datetime.combine(since, time.min, tzinfo=UTC) if since is not None else None
            ),
            leave_out_older=since is not None,
        ),
        model_expansion=False,
        run=_run,
    )
    count.left_out_for_age = outcome.left_out_for_age
    if since is not None:
        claim["age_limit"] = age_json(since, outcome)
        for line in age_result_lines(since, outcome):
            cli.output.note(line)
    payload = search_payload(outcome, command_line=SearchCommandLine(since=since, topic=topic))
    exit_code = exit_code_for_search(outcome)
    if exit_code in (ExitCode.OK, ExitCode.SEARCH_PARTIAL):
        need = BatchNeed(argument=None, need=reading.sentence, heading=reading.sentence)
        return auto_cut(cli, ctx, outcome, payload, options, need=need, claim=claim, count=count)
    count.found_nothing(exit_code)
    if not cli.output.is_json:
        # No rows to cut, but the footer still says what each provider did.
        cli.output.note("\n".join(footer_lines(outcome)))
    failure = outcome_failure(outcome, {"claim": claim, **payload}, exit_code)
    cli.output.failure(failure, command=command_name(ctx))
    raise typer.Exit(code=failure.exit_code)


def _checked(since: datetime | None, *, today: date) -> date | None:
    """The day `--since` names, or a usage error for one that has not come yet, before anything is asked."""
    if since is not None and since.date() > today:
        raise typer.BadParameter(
            f"{since.date().isoformat()} is in the future; give a day up to today, {today.isoformat()}",
            param_hint="--since",
        )
    return since.date() if since is not None else None


def default_output(sentence: str) -> Path:
    """The bundle a find writes without `--output`: its sentence's first six words, in this directory."""
    words = re.findall(r"[a-z0-9]+", sentence.casefold())[:_NAME_WORDS]
    return Path(f"{'-'.join(words) or 'find'}.docx")


def reading_lines(cli: CliContext, reading: ClaimReading, since: date | None) -> list[str]:
    """What a find prints before it searches: the argument and need it read, or none, the age limit and the
    queries."""
    taxonomy = cli.services.argument_taxonomy()
    argument = taxonomy.find_argument(reading.argument) if reading.argument is not None else None
    if argument is None or reading.need is None:
        lines = ["Argument: none", "Need: none"]
    else:
        need = taxonomy.family_of(argument).need(reading.need)
        lines = [f"Argument: {argument.id} ({argument.label})", f"Need: {need.id} ({need.label})"]
    lines.append(age_limit_line(since))
    lines.append("Queries: " + " | ".join(reading.queries))
    if reading.warning is not None:
        lines.append(f"Warning: {reading.warning}")
    return lines


def reading_json(reading: ClaimReading) -> dict[str, JsonValue]:
    """How a find read its sentence, as its report and its JSON output carry it."""
    return {
        "sentence": reading.sentence,
        "queries": list[JsonValue](reading.queries),
        "argument": reading.argument,
        "need": reading.need,
        "fell_open": reading.fell_open,
        "warning": reading.warning,
        "prompt": None
        if reading.model is None
        else f"{reading.model.prompt_id}@{reading.model.prompt_version}",
    }


def _run[T](awaitable: Coroutine[Any, Any, T]) -> T:
    """Run the search to completion: `asyncio.run`, which a test replaces to put it on virtual time
    (v1-e08-t32), as `search`'s tests do its own `_run`."""
    return asyncio.run(awaitable)
