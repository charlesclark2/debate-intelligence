"""`debate-research search "<query>"`: ask every discovery provider at once, and say which ones answered.

The deciding is `debate_core`'s (`v1-e08-t05`):
:class:`~debate_core.application.federated_search.FederatedSearchService` expands the query by argument
and need (v1-e08-t04), asks every enabled provider every query under one deadline (t01), merges what
they return into distinct sources (t02), ranks them by explainable features (t03), matches each to an
Article without fetching it, and stores the search. What is here is the command-line surface: the
options, the request, and the exit code each outcome ends with (architecture proposal §11). The table,
the JSON and the provider status footer are :mod:`debate_cli.presenters.search_presenter`'s, and the
narrower searches after the footer :mod:`debate_cli.presenters.search_narrowing`'s (v1-e08-t15).

`--topic` names the debate topic the search is for (`policy-2026-27-nhi`). The Federal Register and
GovInfo are asked only by a search on a topic whose feed file lists them (`config/feeds/`, v1-e07-t07),
and only when `providers.enabled` lists them too; with `--argument` the topic's values also fill the
expansion. An unknown topic exits 2 with the known ones.

Search returns sources, not cards: nothing it prints or stores is evidence text, and no snippet or
abstract is printed. A result's access is `UNKNOWN` until `fetch` or `cut` reads it.

## Exit codes

From :mod:`debate_cli.exit_codes` (:func:`~debate_cli.exit_codes.exit_code_for_search`):

* `0`: every provider answered in full, and there are results.
* `1`: no provider was asked, because each one selected is not configured: not enabled in
  `providers.enabled`, or enabled without its key. The message names each one with its cure, as the
  footer does (`v1-e07-t23`).
* `2`: the command line was wrong: an unknown `--argument`, `--need`, `--topic` or `--var` (the
  message lists the valid ones), `--since` after `--until`, a provider this build does not have,
  `--need` without `--argument`, or `--agenda` for an argument that takes no agenda item (only the
  politics DA takes one) or beside `--var bill=`. Nothing is searched.

## `--agenda`

The politics DA's agenda item, a bill's name or number as the debater types it (v1-e08-t23). It
fills the taxonomy's `{bill}`, as `--var bill=` does. On a topic whose preset pairs it with the plan's
mechanisms (`policy-2026-27-nhi`), the link search asks that pairing right after the reviewed link
queries. A politics DA link search none of whose queries names an agenda item says, below the table
and as `expansion.generic_links` in the JSON, that its link queries are generic.
* `3`: no provider answered: each failed, timed out, was rate-limited or had its breaker open.
* `6`: partial: results from the providers that answered, and the footer names each one that did
  not, with its reason.
* `7`: every provider answered, and nothing matched.

## `--within`

`search --within <saved file> 'words'` narrows a search saved with `--save`, asking no provider
(v1-e08-t27): it keeps the saved results whose title, or one of whose subjects, holds every word, in their
saved rank, and prints them as a search's table and JSON. It exits `0` with results, `7` with none, and
`2` for a missing or unreadable file, a file that is not a saved search, words with no letter or digit,
or an option only a new search takes. :mod:`debate_cli.search_within` runs it, before any of the
search's own options is read.

## `--format json`

The same as `--json`, after the command or before it. One object on stdout: the search under `data` on
exit 0, and under `error.details` on 6, 7 and 3, as `cut` carries its card on exit 4
(:func:`~debate_cli.presenters.search_presenter.search_payload`). Progress and the expansion's warning
are on stderr.
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
from collections.abc import Coroutine
from contextlib import nullcontext
from datetime import UTC, datetime, time
from enum import StrEnum
from pathlib import Path
from typing import Annotated, Any, NoReturn

import typer
from pydantic import ValidationError

from debate_cli.context import CliContext, cli_context, command_name
from debate_cli.exit_codes import ExitCode, exit_code_for_search
from debate_cli.find_count import FindCount, counting
from debate_cli.options.budget import MaxCost
from debate_cli.output import CliOutput, CommandFailure, JsonValue, OutputMode
from debate_cli.presenters.search_narrowing import DEFAULT_MAX_RESULTS, SearchCommandLine
from debate_cli.presenters.search_presenter import (
    footer_lines,
    outcome_failure,
    results_table,
    search_payload,
)
from debate_cli.search_auto_cut import (
    DEFAULT_CONCURRENCY,
    MAX_CONCURRENCY,
    AutoCutOptions,
    auto_cut,
    auto_cut_options,
)
from debate_cli.search_run import run_search
from debate_cli.search_within import search_within
from debate_core.application.federated_search_types import ExpansionRequest, SearchOutcome, SearchRequest
from debate_core.application.settings import SearchProviderName
from debate_core.domain import SearchFilters
from debate_core.domain.argument_taxonomy import AGENDA_VARIABLE

__all__ = ["OutputFormat", "search"]

DATE_FORMAT = "%Y-%m-%d"


class OutputFormat(StrEnum):
    """What `--format` chooses between: a table for a person, or one JSON object for a program."""

    TABLE = "table"
    JSON = "json"


def search(
    ctx: typer.Context,
    query: Annotated[str, typer.Argument(help='What to search for, e.g. "health insurance".')],
    since: Annotated[
        datetime | None,
        typer.Option("--since", formats=[DATE_FORMAT], help="Only sources published on or after this date."),
    ] = None,
    until: Annotated[
        datetime | None,
        typer.Option("--until", formats=[DATE_FORMAT], help="Only sources published on or before this date."),
    ] = None,
    max_results: Annotated[
        int,
        typer.Option(
            "--max-results",
            min=1,
            max=200,
            help="The most results to show, 1 to 200. With --auto-cut, also the most articles to read.",
        ),
    ] = DEFAULT_MAX_RESULTS,
    argument: Annotated[
        str | None,
        typer.Option(
            "--argument", help="Expand the query for a debate argument, e.g. politics-da (needs --need)."
        ),
    ] = None,
    need: Annotated[
        str | None,
        typer.Option(
            "--need",
            help="The part of the argument to find, from its family's needs: e.g. link for a DA, "
            "framework-good for a framework, solvency for a counterplan, alternative for a kritik.",
        ),
    ] = None,
    topic: Annotated[
        str | None,
        typer.Option(
            "--topic",
            help="The debate topic the search is for, e.g. policy-2026-27-nhi: its government sources "
            "are asked too, and with --argument its values fill the expansion.",
        ),
    ] = None,
    variables: Annotated[
        list[str] | None,
        typer.Option(
            "--var",
            metavar="NAME=VALUE",
            help="A value for the expansion's templates, e.g. bill=... or impact=war. Repeatable.",
        ),
    ] = None,
    agenda: Annotated[
        str | None,
        typer.Option(
            "--agenda",
            metavar="BILL",
            help="The politics DA's agenda item: a bill's name or number, e.g. \"H.R. 1234\". With --topic, "
            "its link queries pair it with the plan's mechanisms. Sets {bill}, as --var bill= does.",
        ),
    ] = None,
    providers: Annotated[
        str | None,
        typer.Option(
            "--providers",
            help="Ask only these providers, comma-separated, e.g. openalex,rss. Default: every enabled one.",
        ),
    ] = None,
    expand_llm: Annotated[
        bool,
        typer.Option(
            "--expand-llm",
            help="Also ask a model for a few extra queries. Off unless given; replayed unless "
            "DEBATE_MODEL_MODE is live or record.",
        ),
    ] = False,
    output_format: Annotated[
        OutputFormat,
        typer.Option("--format", case_sensitive=False, help="table for people, json for programs."),
    ] = OutputFormat.TABLE,
    save: Annotated[
        Path | None,
        typer.Option(
            "--save",
            dir_okay=False,
            writable=True,
            help="Also write the results, as the JSON output's search object, to this file.",
        ),
    ] = None,
    within: Annotated[
        Path | None,
        typer.Option(
            "--within",
            metavar="SAVED_FILE",
            help="Narrow a search saved with --save instead: keep its results whose title, or one of whose "
            "subjects, holds every word of the query, in their saved rank; asks no provider. Only --format "
            "and --json go with it.",
        ),
    ] = None,
    json_output: Annotated[
        bool, typer.Option("--json", help="The same as --format json: one JSON object on stdout.")
    ] = False,
    auto_cut_count: Annotated[
        int | None,
        typer.Option(
            "--auto-cut",
            metavar="N",
            min=1,
            max=50,
            help="Then cut the results in rank order until N cards are VERIFIED, into --output "
            "(needs --argument and --need).",
        ),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            dir_okay=False,
            writable=True,
            help="With --auto-cut: the .docx bundle. Its manifest and report, <name>.manifest.json and "
            "<name>.report.json, are written beside it.",
        ),
    ] = None,
    card_format: Annotated[
        str | None,
        typer.Option(
            "--card-format",
            metavar="PROFILE",
            help="With --auto-cut: the bundle's team format profile, team-default, flow or plain.",
        ),
    ] = None,
    concurrency: Annotated[
        int | None,
        typer.Option(
            "--concurrency",
            min=1,
            max=MAX_CONCURRENCY,
            help=f"With --auto-cut: how many cuts run at once, 1 to {MAX_CONCURRENCY}. "
            f"Default: {DEFAULT_CONCURRENCY}.",
        ),
    ] = None,
    max_cost: MaxCost = None,
) -> None:
    """Search every enabled discovery provider at once, and rank what they find with the reasons why.

    Prints each source's rank, title, publisher or venue, date, source type, access and a short
    explanation, then one line per provider saying whether it answered, then up to 5 narrower searches to
    copy, from the OpenAlex keywords 2 or more results share. Nothing is fetched and no card
    is cut: use fetch or cut on a result's URL. With --argument and --need the query is expanded into
    the taxonomy's queries for that argument and need. Every search is stored with its results.

    With --within SAVED_FILE, no provider is asked: the results a search saved with --save are narrowed to
    those whose title, or one of whose subjects, holds every word of the query, ignoring case, and printed
    in their saved rank with the file's date and how many of how many were kept.

    With --auto-cut N, the results are then cut in rank order, skipping any that are paywalled,
    blocked or robots-disallowed, until N cards are VERIFIED or --max-results articles were read. One that
    can't be read does not count: the next result is tried, up to twice --max-results in all, and past the
    first --max-results none is started after 10 minutes. Verified cards go under one block
    heading in --output; UNVERIFIED cards only in its separate "UNVERIFIED — not finished cards"
    section, and never count toward N. A table and the report say what became of each result.

    Exit codes:
    0  complete: every provider answered, with results; with --auto-cut, N cards are VERIFIED
    1  no provider was asked: each one selected is not enabled or has no key, named with its cure
    2  usage error, for example an unknown --argument (the valid ones are listed), --since after --until,
       or a --within file that is missing or is not a saved search
    3  no provider answered: each failed, timed out or was skipped
    6  partial: results from the providers that answered; the footer names each one that did not
    7  every provider answered, and nothing matched; with --within, no saved result holds the words
    8  auto-cut short: the results or a limit ran out, and fewer than N cards are VERIFIED
    9  budget exceeded: the budget guard stopped --auto-cut short of N cards
    """
    cli = cli_context(ctx)
    if (json_output or output_format is OutputFormat.JSON) and not cli.output.is_json:
        cli.output = CliOutput(OutputMode.JSON, verbose=cli.output.verbose)
    if within is not None:
        return search_within(cli, ctx, within, query)
    cutting = auto_cut_options(
        cli,
        wanted=auto_cut_count,
        output=output,
        card_format=card_format,
        concurrency=concurrency,
        max_cost=max_cost,
        expanded=argument is not None and need is not None,
    )
    request = SearchRequest(
        query=query,
        filters=_filters(since, until, max_results),
        providers=_providers(providers),
        expansion=_expansion(argument, need, topic, variables or [], agenda, expand_llm),
        topic_id=topic,
    )
    if save is not None and not save.parent.is_dir():
        raise typer.BadParameter(f"{save.parent} is not a directory", param_hint="--save")
    command_line = SearchCommandLine(
        since=since.date() if since is not None else None,
        until=until.date() if until is not None else None,
        max_results=max_results,
        providers=request.providers,
        topic=topic,
    )
    with counting(cli, "search --auto-cut") if cutting is not None else nullcontext() as count:
        outcome = _searched(cli, ctx, request, expand_llm=expand_llm)
        if count is not None:
            count.topic = topic
        _answer(cli, ctx, outcome, command_line, save=save, cutting=cutting, count=count)


# ------------------------------------------------------------------------------------------------
# The request
# ------------------------------------------------------------------------------------------------


def _filters(since: datetime | None, until: datetime | None, max_results: int) -> SearchFilters:
    """The date window, from the start of `--since`'s day to the end of `--until`'s, in UTC."""
    start = datetime.combine(since.date(), time.min, tzinfo=UTC) if since is not None else None
    end = datetime.combine(until.date(), time.max, tzinfo=UTC) if until is not None else None
    if start is not None and end is not None and start > end:
        raise typer.BadParameter(
            f"--since {start.date().isoformat()} is after --until {end.date().isoformat()}",
            param_hint="--since",
        )
    return SearchFilters(since=start, until=end, max_results=max_results)


def _providers(value: str | None) -> tuple[str, ...] | None:
    """The providers `--providers` names, each one this build knows, or a usage error listing them."""
    if value is None:
        return None
    names = tuple(name.strip() for name in value.split(",") if name.strip())
    known = [provider.value for provider in SearchProviderName]
    unknown = [name for name in names if name not in known]
    if not names or unknown:
        raise typer.BadParameter(
            f"no provider named {', '.join(map(repr, unknown)) or 'there'}; "
            f"the providers are {', '.join(known)}",
            param_hint="--providers",
        )
    return names


def _expansion(
    argument: str | None,
    need: str | None,
    topic: str | None,
    variables: list[str],
    agenda: str | None,
    use_model: bool,
) -> ExpansionRequest | None:
    """`--argument` and `--need` with what goes with them, or None; a usage error for half of a pair.

    Whether the taxonomy has the argument, need, topic and variables is the expansion stage's to say,
    before any provider is asked: it raises the `UnknownExpansionChoice` that exits 2 with the choices.
    `--topic` needs no pair: on its own it is the search's topic (v1-e07-t07), which the service checks
    against the known topics in the same way.
    """
    if argument is None or need is None:
        given = ["--var"] if variables else []
        if agenda is not None:
            given.append("--agenda")
        if use_model:
            given.append("--expand-llm")
        if argument is not None:
            raise typer.BadParameter(
                "--argument needs --need, the part of the argument to find", param_hint="--need"
            )
        if need is not None:
            raise typer.BadParameter(
                "--need needs --argument, the argument it is part of", param_hint="--argument"
            )
        if given:
            raise typer.BadParameter(
                f"{' and '.join(given)} expand a query for --argument and --need; give both",
                param_hint="--argument",
            )
        return None
    values: dict[str, str] = {}
    for item in variables:
        name, separator, value = item.partition("=")
        if not separator or not name.strip() or not value.strip():
            raise typer.BadParameter(f"{item!r} is not NAME=VALUE, e.g. bill=...", param_hint="--var")
        values[name.strip()] = value.strip()
    if agenda is not None:
        if AGENDA_VARIABLE in values:
            raise typer.BadParameter(
                f"--agenda and --var {AGENDA_VARIABLE}= both name the agenda item; give one",
                param_hint="--agenda",
            )
        if not agenda.strip():
            raise typer.BadParameter(
                "--agenda is a bill's name or number, and was given empty", param_hint="--agenda"
            )
        values[AGENDA_VARIABLE] = agenda.strip()
    try:
        return ExpansionRequest(
            argument=argument, need=need, topic_id=topic, variables=values, use_model=use_model
        )
    except ValidationError as invalid:
        raise typer.BadParameter(
            invalid.errors()[0]["msg"].removeprefix("Value error, "), param_hint="--var"
        ) from None


def _answer(
    cli: CliContext,
    ctx: typer.Context,
    outcome: SearchOutcome,
    command_line: SearchCommandLine,
    *,
    save: Path | None,
    cutting: AutoCutOptions | None,
    count: FindCount | None,
) -> None:
    """Print what the search found, or cut from it when the command asked for cards."""
    payload = search_payload(outcome, command_line=command_line)
    exit_code = exit_code_for_search(outcome)
    if save is not None and exit_code in (ExitCode.OK, ExitCode.SEARCH_PARTIAL):
        _write_json(save, payload)
    if cutting is not None and count is not None:
        if exit_code in (ExitCode.OK, ExitCode.SEARCH_PARTIAL):
            return auto_cut(cli, ctx, outcome, payload, cutting, count=count)
        count.found_nothing(exit_code)
    if exit_code is ExitCode.OK:
        cli.output.success(
            command_name(ctx), payload, display=results_table(outcome, command_line=command_line)
        )
        return
    if exit_code is ExitCode.SEARCH_PARTIAL and not cli.output.is_json:
        cli.output.success(
            command_name(ctx), payload, display=results_table(outcome, command_line=command_line)
        )
    elif not cli.output.is_json:
        # No rows to show, but the footer still says what each provider did.
        cli.output.note("\n".join(footer_lines(outcome)))
    _end(cli, ctx, outcome_failure(outcome, payload, exit_code))


def _searched(
    cli: CliContext, ctx: typer.Context, request: SearchRequest, *, expand_llm: bool
) -> SearchOutcome:
    """Run the search as :func:`~debate_cli.search_run.run_search` does, on this module's `_run`."""
    return run_search(cli, ctx, request, model_expansion=expand_llm, run=_run)


def _write_json(path: Path, payload: dict[str, JsonValue]) -> None:
    """Write `payload` in one step: a file beside it, renamed into place, so no half-written file is left."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2, default=str)
            stream.write("\n")
        Path(temporary).replace(path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _end(cli: CliContext, ctx: typer.Context, failure: CommandFailure) -> NoReturn:
    """Report ``failure`` and end the run with its exit code."""
    cli.output.failure(failure, command=command_name(ctx))
    raise typer.Exit(code=failure.exit_code)


def _run[T](awaitable: Coroutine[Any, Any, T]) -> T:
    """Run one coroutine to completion: a CLI command is the one caller with no event loop of its own."""
    return asyncio.run(awaitable)
