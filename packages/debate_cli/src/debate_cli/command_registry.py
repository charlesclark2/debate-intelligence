"""Where every `debate-research` command is attached to the root application (v1-e01-t32).

V1 fills `debate_cli/commands/` up over several epics — `verify` (E03), `fetch` (E04), `usage` (E05),
`search`, `find` and `cut` (E08), `daily`, `config`, `crs` (v1-e07-t12), `feeds` (v1-e07-t28), `store`
(v1-e29-t05), `caselist` (E30, E34), `landscape` (E32), `files` (E33) and `tub` (E39) — so registration
happens in one function,
:func:`register_commands`, rather than through decorators scattered across modules. Reading it
tells you the whole surface.

## Adding a plain command

Write the command function in its own module under `debate_cli/commands/` (one module per
command), then register it here::

    from debate_cli.commands import verify

    def register_commands(app: typer.Typer) -> None:
        app.command("verify")(verify.verify)
    app.command("fetch")(fetch.fetch)

The function's docstring is its `--help` text.

## Adding a command group

Commands like `store` and `caselist` are groups with subcommands (`debate-research store sync`).
Build the group with :func:`command_group`, register its subcommands on it, and add it to the
root app::

    from debate_cli.commands import store

    def register_commands(app: typer.Typer) -> None:
        evidence_store = command_group("store", "Work with the evidence store.")
        evidence_store.command("sync")(store.sync)
        evidence_store.command("status")(store.status)
        app.add_typer(evidence_store)

Groups need nothing else. They inherit the run's `CliContext` (Click passes `ctx.obj` down), and
their failures are reported and given an exit code by
:class:`~debate_cli.app.DebateResearchGroup`, which wraps every level of the invocation.

## Why this is not `debate_cli/commands/__init__.py`

Importing any module of a package runs the package's `__init__` first. Registration lived there
until v1-e01-t32, so a test of one command imported every command module, and a change to any
command selected the tests of all of them (`scripts/affected_tests.py`). Only the composition
root, :mod:`debate_cli.app`, imports this module. A command module imports no other command
module either: what two commands share lives in `debate_cli/options/` or beside it
(`tests/architecture/test_a_command_module_imports_no_other_command.py`).
"""

from __future__ import annotations

import typer

from debate_cli.commands import (
    caselist,
    caselist_auth,
    caselist_backfile,
    caselist_cards,
    caselist_move_run_home,
    caselist_parse,
    caselist_pull,
    caselist_remove,
    caselist_restore,
    caselist_retire,
    caselist_runs,
    caselist_seed,
    config,
    crs,
    cut,
    daily,
    doctor,
    feeds,
    fetch,
    files,
    find,
    landscape,
    landscape_cassettes,
    landscape_copy,
    landscape_role_trial,
    landscape_state,
    landscape_summary_trial,
    search,
    store,
    tub_cutting,
    tub_index,
    tub_index_prune,
    tub_users,
    usage,
    verify,
)

__all__ = ["command_group", "register_commands"]


def register_commands(app: typer.Typer) -> None:
    """Attach every command and command group to the root application."""
    app.command("doctor")(doctor.doctor)
    app.command("verify")(verify.verify)
    app.command("fetch")(fetch.fetch)
    app.command("cut")(cut.cut)
    app.command("search")(search.search)
    app.command("find")(find.find)
    app.command("daily")(daily.daily)
    app.command("usage")(usage.usage)

    configuration = command_group("config", "Inspect the settings this installation runs with.")
    configuration.command("show")(config.show)
    app.add_typer(configuration)

    # CRS products by search (v1-e07-t12): the catalog a search on a topic listing `crs` reads.
    crs_catalog = command_group(
        "crs", "The catalog of CRS products that a search on a topic listing CRS reads."
    )
    crs_catalog.command("refresh")(crs.refresh)
    app.add_typer(crs_catalog)

    # The publisher feeds' thirty-day history (v1-e07-t28): seeded once from their older pages.
    feed_history = command_group("feeds", "The publisher feeds' thirty-day history that searches read.")
    feed_history.command("seed")(feeds.seed)
    app.add_typer(feed_history)

    disclosed_evidence = command_group("caselist", "Import, publish and check disclosed caselist evidence.")
    disclosed_evidence.command("backfile-import")(caselist_backfile.backfile_import)
    disclosed_evidence.command("backfile-survey")(caselist_backfile.backfile_survey)
    disclosed_evidence.command("cards")(caselist_cards.cards)
    disclosed_evidence.command("import")(caselist.import_archive)
    disclosed_evidence.command("import-openev")(caselist.import_openev)
    disclosed_evidence.command("move-run-home")(caselist_move_run_home.move_run_home)
    disclosed_evidence.command("parse")(caselist_parse.parse)
    disclosed_evidence.command("publish")(caselist.publish)
    disclosed_evidence.command("pull")(caselist_pull.pull)
    disclosed_evidence.command("reimport-openev-metadata")(caselist.reimport_openev_metadata)
    disclosed_evidence.command("remove")(caselist_remove.remove)
    disclosed_evidence.command("restore-run-state")(caselist_restore.restore_run_state)
    disclosed_evidence.command("retire")(caselist_retire.retire)
    disclosed_evidence.command("runs")(caselist_runs.runs)
    disclosed_evidence.command("seed-run-state")(caselist_seed.seed_run_state)
    disclosed_evidence.command("status")(caselist.status)
    disclosed_evidence.command("unsuppress")(caselist_remove.unsuppress)

    opencaselist_session = command_group("auth", "Log in to OpenCaselist and manage the stored token.")
    opencaselist_session.command("login")(caselist_auth.login)
    opencaselist_session.command("status")(caselist_auth.status)
    opencaselist_session.command("logout")(caselist_auth.logout)
    opencaselist_session.command("set-password")(caselist_auth.set_password)
    opencaselist_session.command("renew")(caselist_auth.renew)
    disclosed_evidence.add_typer(opencaselist_session)
    app.add_typer(disclosed_evidence)

    argument_landscape = command_group(
        "landscape", "Argument landscape reports: what positions a caselist reads."
    )
    argument_landscape.command("report")(landscape.report)
    argument_landscape.command("evaluate")(landscape.evaluate)
    argument_landscape.command("cassettes")(landscape_cassettes.cassettes)
    # The coach's reading of 20 position summaries, before any report prints one (v1-e32-t70).
    summary_test_group = command_group("summary-test", "The coach's reading of 20 position summaries.")
    summary_test_group.command("plan")(landscape_summary_trial.plan)
    summary_test_group.command("record")(landscape_summary_trial.record)
    summary_test_group.command("result")(landscape_summary_trial.result)
    argument_landscape.add_typer(summary_test_group)
    # The coach's cards and the free test, before any report shows a role a model chose (v1-e32-t76).
    role_test_group = command_group("role-test", "The tests of a model that sorts unlabelled cards.")
    role_test_group.command("draw")(landscape_role_trial.draw)
    role_test_group.command("record")(landscape_role_trial.record)
    role_test_group.command("score")(landscape_role_trial.score)
    argument_landscape.add_typer(role_test_group)
    # The landscape's state in the run's bucket (v1-e40-t19): the seed, and the coach's review files.
    landscape_state_group = command_group("state", "The landscape's state in the run's bucket.")
    landscape_state_group.command("seed")(landscape_state.seed)
    argument_landscape.add_typer(landscape_state_group)
    landscape_review_group = command_group("review", "The coach's review files in the run's bucket.")
    landscape_review_group.command("fetch")(landscape_state.review_fetch)
    argument_landscape.add_typer(landscape_review_group)
    # Dev's finished report to prod by hand (v1-e32-t72): it goes when the run's home moves to prod.
    landscape_copy_group = command_group("copy", "Copy dev's finished report to prod, in two steps.")
    landscape_copy_group.command("save")(landscape_copy.save)
    landscape_copy_group.command("upload")(landscape_copy.upload)
    argument_landscape.add_typer(landscape_copy_group)
    app.add_typer(argument_landscape)

    evidence_files = command_group(
        "files",
        "Build evidence files from recipes, check built files, draft recipes, and publish built files (E33).",
    )
    evidence_files.command("build")(files.build)
    evidence_files.command("check")(files.check)
    evidence_files.command("suggest")(files.suggest)
    evidence_files.command("publish")(files.publish)
    app.add_typer(evidence_files)

    evidence_store = command_group("store", "Move evidence between this machine and its bucket.")
    evidence_store.command("sync")(store.sync)
    evidence_store.command("ls")(store.ls)
    evidence_store.command("get")(store.get)
    app.add_typer(evidence_store)

    # The student search pilot (E39): its index (v1-e39-t02) and its users (v1-e39-t05).
    search_pilot = command_group("tub", "The team's student evidence search pilot: its index and its users.")
    search_index = command_group(
        "index", "Build the search pilot's index, publish it to a bucket and prune superseded versions."
    )
    search_index.command("build")(tub_index.build)
    search_index.command("publish")(tub_index.publish)
    search_index.command("prune")(tub_index_prune.prune)
    search_pilot.add_typer(search_index)
    pilot_accounts = command_group(
        "users", "The coach's accounts for the pilot: add, list, reset, disable, remove, cutting."
    )
    pilot_accounts.command("add")(tub_users.add)
    pilot_accounts.command("list")(tub_users.list_accounts)
    pilot_accounts.command("reset")(tub_users.reset)
    pilot_accounts.command("disable")(tub_users.disable)
    pilot_accounts.command("enable")(tub_users.enable)
    pilot_accounts.command("remove")(tub_users.remove)
    pilot_accounts.command("cutting")(tub_users.cutting)
    pilot_accounts.command("email-second-factor")(tub_users.email_second_factor)
    search_pilot.add_typer(pilot_accounts)
    # Web cutting's switch and spend (v1-e42-t09).
    web_cutting = command_group(
        "cutting", "Students' cuts on the pilot: turn them on or off, and see what they cost."
    )
    web_cutting.command("on")(tub_cutting.turn_on)
    web_cutting.command("off")(tub_cutting.turn_off)
    web_cutting.command("status")(tub_cutting.status)
    web_cutting.command("usage")(tub_cutting.usage)
    search_pilot.add_typer(web_cutting)
    app.add_typer(search_pilot)


def command_group(name: str, help_text: str) -> typer.Typer:
    """Create a subcommand group for the root app, configured the way all of them are.

    `no_args_is_help` is the reason this is a function rather than a bare `typer.Typer(...)`:
    `debate-research store` with no subcommand should list what `store` can do, not fail silently.
    """
    return typer.Typer(name=name, help=help_text, no_args_is_help=True)
