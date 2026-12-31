"""Running one federated search from a command, with its progress on stderr (v1-e08-t31).

`search` and `find` run the same search the same way: the container's
:class:`~debate_cli.container.FederatedSearching`, the progress lines before and after, and the expansion's
warning, if it has one. It lived in `commands/search.py` until `find` needed it too; a command module
imports no other command module (`tests/architecture/test_a_command_module_imports_no_other_command.py`).

`run` is how the coroutine is run: `asyncio.run` unless a command passes its own, as `search` passes its
module's `_run`, which its tests put on virtual time.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

import typer

from debate_cli.container import FederatedSearching
from debate_cli.context import CliContext, command_name
from debate_cli.presenters.search_presenter import SearchProgress
from debate_core.application.federated_search_types import SearchOutcome, SearchRequest
from debate_core.application.find_meter import Work, working_on

__all__ = ["SearchRunner", "run_search"]

type SearchRunner = Callable[[Coroutine[Any, Any, SearchOutcome]], SearchOutcome]


def run_search(
    cli: CliContext,
    ctx: typer.Context,
    request: SearchRequest,
    *,
    model_expansion: bool,
    run: SearchRunner = asyncio.run,
) -> SearchOutcome:
    """Run the search with its progress on stderr, and say why a model expansion fell back, if it did."""
    progress = SearchProgress(cli.output, command_name(ctx))
    progress.searching(request.query, request.providers)
    with working_on(Work.SEARCHING):
        outcome = run(_search(cli.services.federated_search(model_expansion=model_expansion), request))
    progress.searched(outcome)
    expansion = outcome.search.expansion
    if expansion is not None and expansion.warning is not None:
        cli.output.note(f"Warning: {expansion.warning}")
    return outcome


async def _search(searching: FederatedSearching, request: SearchRequest) -> SearchOutcome:
    """Run the search, closing every provider when it ends, however it ends."""
    async with searching:
        return await searching.service.search(request)
