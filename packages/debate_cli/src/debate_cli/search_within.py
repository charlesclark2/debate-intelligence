"""`debate-research search --within <saved file> 'words'`: narrow a saved search locally (v1-e08-t27).

The command-line surface only. Reading the saved file's search and choosing the results that hold the
words are `debate_core`'s (:mod:`debate_core.application.search_within`), and the table and JSON
:mod:`debate_cli.presenters.search_within_presenter`'s. What is here: the refusals and the exit code.

**Nothing is built that could ask a provider.** This runs before `search` reads its other options and
never touches :meth:`~debate_cli.container.ServiceContainer.federated_search`, the discovery registry or
any HTTP client; `test_search_within.py` runs every case under a guard that fails if one is built.

**Exit codes**, the search command's own:

* `0`: one or more results were kept;
* `2` (`USAGE_ERROR`): the file is missing, is a directory, cannot be read, is not JSON, or is not a
  saved search; the words hold no letter or digit; or an option of a new search was given beside
  `--within` (`--since`, `--providers`, `--save`, `--auto-cut` and the rest: only `--format` and `--json`
  go with it). The message names the path and why. Nothing is read further.
* `7` (`NO_RESULTS`): no saved result holds the words, as a search that found nothing exits.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Final

import typer

from debate_cli.context import CliContext, command_name
from debate_cli.presenters.search_within_presenter import (
    WithinFile,
    within_failure,
    within_lines,
    within_payload,
    within_table,
)
from debate_core.application.search_within import (
    NotASavedSearch,
    NoWordsToMatch,
    SavedSearch,
    read_saved_search,
    within,
)

__all__ = ["search_within"]

GOES_WITH_WITHIN: Final = frozenset({"query", "within", "output_format", "json_output"})
"""The `search` parameters `--within` takes: the words, the file, and the output format. Every other
option shapes a new search, and is refused beside it."""

PARAM_HINT: Final = "--within"
SAVE_HINT: Final = "give the file search --save wrote"


def search_within(cli: CliContext, ctx: typer.Context, path: Path, typed: str) -> None:
    """Narrow the search saved at `path` to the results that hold every word of `typed`, and print them."""
    _refuse_a_new_searchs_options(ctx)
    saved, file = _read(path)
    try:
        match = within(saved, typed)
    except NoWordsToMatch:
        raise typer.BadParameter(
            f'"{typed}" has no words to match: type a word of letters or digits', param_hint="QUERY"
        ) from None
    payload = within_payload(saved, match, file, typed)
    if match.kept:
        cli.output.success(command_name(ctx), payload, display=within_table(saved, match, file, typed))
        return
    if not cli.output.is_json:
        cli.output.note("\n".join(within_lines(file, match)))
    failure = within_failure(match, file, typed, payload)
    cli.output.failure(failure, command=command_name(ctx))
    raise typer.Exit(code=failure.exit_code)


def _refuse_a_new_searchs_options(ctx: typer.Context) -> None:
    """A usage error naming every option given on the command line that only a new search takes."""
    given: list[str] = []
    for parameter in ctx.command.params:
        if parameter.name in GOES_WITH_WITHIN or parameter.name is None:
            continue
        source = ctx.get_parameter_source(parameter.name)
        # Typer vendors its own copy of Click, so its ParameterSource is compared by name.
        if source is not None and source.name == "COMMANDLINE":
            given.append(parameter.opts[0])
    if given:
        verb = "is" if len(given) == 1 else "are"
        raise typer.BadParameter(
            f"--within reads a saved search and asks no provider; {', '.join(given)} {verb} for a new search",
            param_hint=PARAM_HINT,
        )


def _read(path: Path) -> tuple[SavedSearch, WithinFile]:
    """The saved search at `path` and the file as the output names it, or a usage error saying why not."""
    if path.is_dir():
        raise typer.BadParameter(
            f"{path} is a directory, not a saved search; {SAVE_HINT}", param_hint=PARAM_HINT
        )
    try:
        text = path.read_text(encoding="utf-8")
        modified = path.stat().st_mtime
    except FileNotFoundError:
        raise typer.BadParameter(f"{path}: no such file; {SAVE_HINT}", param_hint=PARAM_HINT) from None
    except UnicodeDecodeError:
        raise typer.BadParameter(
            f"{path} is not JSON: it is not UTF-8 text; {SAVE_HINT}", param_hint=PARAM_HINT
        ) from None
    except OSError as error:
        reason = error.strerror or type(error).__name__
        raise typer.BadParameter(f"{path} could not be read: {reason}", param_hint=PARAM_HINT) from None
    try:
        document: object = json.loads(text)
    except json.JSONDecodeError as error:
        raise typer.BadParameter(
            f"{path} is not JSON: {error.msg} at line {error.lineno}; {SAVE_HINT}", param_hint=PARAM_HINT
        ) from None
    try:
        saved = read_saved_search(document)
    except NotASavedSearch as error:
        raise typer.BadParameter(
            f"{path} is not a saved search: {error}; {SAVE_HINT}", param_hint=PARAM_HINT
        ) from None
    return saved, WithinFile(path=str(path), dated=date.fromtimestamp(modified))
