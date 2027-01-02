# debate_cli

The `debate-research` command line: a Typer app with Rich output, and **no business logic**.
Commands parse arguments, ask the composition root for a service, and render what it returns;
everything a command actually *does* lives in `debate_core` (architecture proposal §4, §6, §11).

```console
$ uv run debate-research --version
debate-research 0.1.0 (local channel, dev environment, 8bfde67d2a41)
$ uv run debate-research doctor
$ uv run debate-research --json doctor | jq .data.cli_version
```

Today the app ships `--version` and `doctor`. The commands this skeleton exists for arrive with
their own tasks: `verify` (E03), `fetch` (E04), `search` and `cut` (E08), `daily` and `config`,
`store` (v1-e29-t05), `caselist` (E30; `caselist auth login|status|logout` from v1-e34-t01 and
`caselist pull` from v1-e34-t02), `landscape` (E32), `files` (E33).

`caselist pull` is the one command something other than a person runs: the weekly launchd
agent in [`ops/launchd/`](../../ops/launchd/) invokes it with `--json` and collects one object
per run ([`docs/runbooks/caselist-scheduled-sync.md`](../../docs/runbooks/caselist-scheduled-sync.md)).
That is why the envelope below is a contract rather than a convenience.

## The modules

| Module | What it is |
|---|---|
| `app.py` | The root Typer app: global options, the callback that builds the run's context, and `DebateResearchGroup`, which turns any failure into a reported error and an exit code. |
| `commands/` | One module per command. A command module imports no other command module; what two share lives in `options/` or beside it. |
| `command_registry.py` | Attaches every command to the root app. Only `app.py` imports it, so a test of one command does not import the rest. |
| `container.py` | The composition root: the only place a command obtains a service. |
| `context.py` | `CliContext` — the run's output and services — and how a command gets it. |
| `output.py` | Rich tables and error panels, the `--json` envelope, and the stdout/stderr split. |
| `exit_codes.py` | `ExitCode` and the mapping from an exception to one. |

## Writing a command

```python
def verify(ctx: typer.Context, path: Path) -> None:
    """One line of help text; the rest of the docstring is the command's long help."""
    cli = cli_context(ctx)  # the run's output and services
    report = cli.services.verification.verify(path)  # the work, done by debate_core
    cli.output.success(  # the result, rendered for both surfaces
        command_name(ctx),
        {"verified": report.verified, "unverified": report.unverified},
        display=TableSpec(columns=("Card", "Status"), rows=report.rows()),
    )
```

Then register it in `command_registry.py`, which also shows how to register a group with
subcommands (`debate-research store sync`).

Three things a command never does: catch a `DomainError` (the root group reports it and picks the
exit code), call `print` or `sys.exit` (that is `output.py` and `exit_codes.py`), or build a
service for itself (that is `container.py`).

## Global options

| Option | Effect |
|---|---|
| `--verbose`, `-v` | Progress and diagnostics on stderr, including the traceback when a command hits a bug. |
| `--json` | stdout carries exactly one JSON object — see below — and nothing else. |
| `--version` | Print the version, release channel, environment and commit, and exit 0. Works with `--json`. |
| `--help`, `-h` | Usage for the app or for a command. |

## Installed builds and release channels

A merge to `dev` publishes a GitHub pre-release `vX.Y.Z-dev.N` of this package
(`.github/workflows/dev-prerelease.yml`). Install one, outside any checkout, with:

```console
$ scripts/install_channel.sh v0.1.0-dev.3
$ debate-research --version --json | jq .data
{"package": "debate-cli", "version": "0.1.0.dev3", "channel": "dev", "commit": "…",
 "tag": "v0.1.0-dev.3", "built_at": "…", "run_id": "…",
 "environment": "dev", "environment_source": "build-channel:dev"}
```

A stable release `vX.Y.Z` is the build the team uses. It is published by
`.github/workflows/release.yml` when its tag is pushed on `main`, and only for the merge commit of
a validated dev → main promotion (v1-e09-t06). Its number is a product number: the minor number goes
up by one at each stable release, whatever the plan's release labels say.

### Install a stable release beside a dev build

Run from a checkout of the tag. The stable build gets its own folders and its own command, so the dev
build that `debate-research` runs, and the launchd plist that names it, stay as they are:

```console
$ env UV_TOOL_DIR="$HOME/.local/share/debate-research/stable/tools" UV_TOOL_BIN_DIR="$HOME/.local/share/debate-research/stable/bin" scripts/install_channel.sh v1.1.0
$ ln -sfn "$HOME/.local/share/debate-research/stable/bin/debate-research" "$HOME/.local/bin/debate-research-stable"
```

The script warns that `debate-research` on the PATH is another build, which is the point. A plain
`scripts/install_channel.sh v1.1.0`, without the two variables, replaces the dev build instead.

**Which build does a command run?** Ask it:

```console
$ debate-research --version
$ debate-research-stable --version
```

The stable one names the tag's version, channel `stable` and environment `prod`. `DEBATE_ENV=prod
debate-research` is still the dev build, only with prod's settings and data. To remove the stable
build, delete `~/.local/share/debate-research/stable` and `~/.local/bin/debate-research-stable`.

**Do not publish prod's search index with `v1.1.0` until prod's search function has been redeployed from
the promoted `main`** (`scripts/tub_deploy.sh prod`). This build writes index format 5. The function
deployed from the promotion of 2026-12-18 reads formats 1 to 3, so it could not read the new index. The
same holds for a weekly run image built from this release.

### What the installer checks

The script is the one-line install. It verifies the release's `SHA256SUMS` before installing anything, installs both
wheels by their file URLs, so no package index can supply either name, and holds uv to the Python
`debate_core` declares. It also holds the third-party packages to the build's tested versions (below).
Plain `uv tool install` of the two downloaded wheels also works, from a
checkout of the tag, but checks none of that and takes the newest third-party packages; it reads the
Python from `debate_core`'s pyproject, because uv ignores the upper bound of a wheel's `Requires-Python`:

```console
$ gh release download v1.1.0 --repo charlesclark2/debate-intelligence --pattern '*.whl' --dir debate-research-v1.1.0
$ uv tool install --managed-python --python "$(sed -n 's/^requires-python = "\(.*\)"$/\1/p' packages/debate_core/pyproject.toml)" "debate-cli @ file://$PWD/debate-research-v1.1.0/debate_cli-1.1.0-py3-none-any.whl" --with "debate-core @ file://$PWD/debate-research-v1.1.0/debate_core-1.1.0-py3-none-any.whl"
```

No extra is optional at install time. The CLI's own requirement names every `debate-core` extra
its commands wire, Bedrock's boto3 (`aws`) among them, so either command installs all of them.

| Where it came from | `channel` | `DEBATE_ENV` unset means | Configuration read from |
|---|---|---|---|
| A source checkout (`uv run`) | `local` | `dev` | the checkout's `config/` |
| A dev pre-release | `dev` | `dev` | the `config/` bundled in the wheel |
| A stable release (v1-e09-t06) | `stable` | `prod` | the `config/` bundled in the wheel |

**What an installed build contains.** This package requires
`debate-core[aws,docx,extraction,feeds,http,opencaselist,tub]`: the extras behind the adapters
`debate_cli.container` wires, so a channel install has boto3, lxml, trafilatura, readability-lxml,
pypdf, httpx, defusedxml, keyring and cryptography without anything added by hand. `scripts/install_channel.sh` proves it after every
install with `python -m debate_cli.installation`. That check reads the list of
`debate_core.integrations` modules from the installed container's own import statements, imports
each one, and fails unless it tried and imported them all. It also confirms that every distribution
behind the declared extras is installed. An adapter wired with an ordinary import is checked from the
day it is wired; a dynamic import makes the check refuse rather than skip it (v1-e01-t17). `doctor`
runs the same import check on any installed build, at any time (below).

**The third-party versions are the lock's.** A release carries `constraints.txt`, the versions in its
commit's `uv.lock`, and both installs are held to it (v1-e41-t43). A package it does not hold is refused, and
a build that lists the file and lost it is refused. A build from before that installs the newest packages and
says so.

**What an installed build resolved.** The installer resolves the third-party dependencies once, in
a rehearsal install that every check runs against. The real install is held to exactly what the
rehearsal installed: the rehearsal's `uv pip freeze` is passed to it as `--constraints`, and
afterwards the two environments must list the same distributions at the same versions
(v1-e01-t22). A release published to PyPI between the two installs therefore cannot reach the
build the launchd agent runs. uv records those pins in the tool's `uv-receipt.toml`.

If a command still meets a missing optional dependency, the failure says how to fix *this* kind
of installation, judged from the build's channel. An installed build is told to reinstall with
`scripts/install_channel.sh` at a fixed tag. A source checkout is told to run
`uv sync --all-packages --extra <extra>` from the workspace root. The exit status stays 70.

An explicit `DEBATE_ENV` always wins, and `DEBATE_PROFILE_DIR` overrides the bundled profiles.
`debate_cli/build_info.py` reads the stamp that `scripts/stamp_build.py` writes into a published
build (`_build_info.py` and `_bundled_config/`, both gitignored), and passes the channel and the
bundled directory to `load_settings`. The channel rules themselves are in
[`docs/process/branching-and-environments.md`](../../docs/process/branching-and-environments.md#the-v1-cli-channels-dev-pre-releases-and-stable-releases).

## Exit codes

`debate_cli.exit_codes.ExitCode` is the single source for these numbers; a command imports it
rather than writing an integer.

| Code | Name | Means |
|---|---|---|
| 0 | `OK` | The command did what it was asked to do. |
| 1 | `DOMAIN_FAILURE` | The command ran and the answer is a failure: `verify` found a card `UNVERIFIED`, a record was not found, a write lost its revision check, a profile setting names a profile the AWS config does not define, `DEBATE_REMOVAL_PROFILE` names a profile that is not signed in as the takedown role, `doctor` found a failed check (the interpreter's Unicode database is not the normalizer's pin, a wired integration does not import, or with `--evidence-profiles` a configured evidence profile is not defined). Running it again gives the same answer. |
| 2 | `USAGE_ERROR` | The command line was wrong: unknown command or option, missing argument, no command given. Nothing was executed. |
| 3 | `RETRIEVAL_FAILURE` | Something the command depends on did not answer, so there is no answer yet. An external provider — search, fetch, a model — failed or rate-limited the call, or a store could not be read or written: it was unavailable, the SSO session for it expired, or it refused access (the operating system refusing a data directory included). The same command may well succeed later. |
| 4 | `CARD_UNVERIFIED` | `cut` made a card and the evidence verifier did not pass it: the card was saved and written `UNVERIFIED`, with its banner, and each reason was printed. Never `0`, and not `1`, so a script can tell a card that needs a person's look from a cut that could not run (`v1-e06-t06`). |
| 6 | `SEARCH_PARTIAL` | `search` returned what it found while at least one provider it asked did not answer in full: it failed, timed out, was rate-limited, had its breaker open, was not configured or answered only partly. The footer names each one. A partial search with no rows is a `6` too (`v1-e08-t05`). A provider the profile enables without its key, which `search` did not name with `--providers`, is named but not counted (`v1-e07-t15`). `daily` exits `6` the same way, with its digest written (`v1-e08-t07`). |
| 7 | `NO_RESULTS` | `search` asked every provider, every one answered in full, and nothing matched. |
| 8 | `AUTO_CUT_SHORT` | `search --auto-cut N` (or `daily --auto-cut N`, or `find --cards N`) made fewer than N VERIFIED cards: every result was tried, and the rest were inaccessible, not verified or could not be cut, or a limit on the articles read, the results tried or the time ended it (`v1-e43-t13`). What was cut is written (`v1-e08-t06`). |
| 9 | `BUDGET_EXCEEDED` | `search --auto-cut N` (or `daily --auto-cut N`, or `find`) stopped short of N VERIFIED cards because the budget guard refused a model call (`--max-cost`, a daily or monthly limit, or a model with no price while a limit is set). The cards already cut are written. |
| 70 | `INTERNAL_ERROR` | A bug: an exception the CLI does not model. It is reported by its class, never its message (below). 70 is `EX_SOFTWARE` from `sysexits.h`. |

Exceptions are mapped by `exit_code_for`: `ProviderError` → 3; `StoreUnavailable`,
`StoreCredentialsExpired` and `StoreAccessDenied` (`RETRYABLE_STORE_FAILURES`) → 3 in every
command, and so are `caselist remove`'s `TakedownPreflightFailed` and `RemovalIncomplete` when one
of those three is what stopped them (`v1-e01-t20`); any other `DomainError` → 1, including
`NotFound`; a usage error → 2, and so is `search`'s `UnknownExpansionChoice` (`v1-e08-t05`);
anything else → 70. `search` takes its code from `exit_code_for_search`: 6 and 7 above, 3 when no
provider answered, 1 when none it selected is enabled. A failure that is an *outcome* rather than an
exception — `verify` finding an unverifiable card — is reported with `output.failure(...)` and then
`raise typer.Exit(code=ExitCode.DOMAIN_FAILURE)`; `cut` exporting an `UNVERIFIED` card does the same
with `ExitCode.CARD_UNVERIFIED`.

**Exit 70 names the exception's class, never its message** (`v1-e01-t25`). An exception the CLI
does not model did not get its message from this project: an `OSError` quotes the path it failed
on, which carries the home directory and, for a file in the inbox, a camp file's title. So the
panel on stderr, and the envelope with `--json`, say only which class it was and how to see more:

```json
{"schema_version": 1, "status": "error", "command": "caselist pull", "data": null,
 "error": {"code": "INTERNAL_ERROR",
           "message": "debate-research stopped on an unexpected PermissionError. Its message is not printed, because it can quote a path on this machine.",
           "exit_code": 70, "details": {"exception_type": "PermissionError"},
           "hint": "This is a bug in debate-research. Re-run with --verbose for the traceback, which includes the error's message."}}
```

The detail is in the traceback, and `--verbose` is the only thing that prints it, on stderr. Run
the same command again with the flag; with `--json` too, stdout still carries the envelope above
and nothing else:

```bash
debate-research --verbose caselist pull --dry-run
```

The scheduled agent (`ops/launchd/`) runs `--json caselist pull` without `--verbose`, so its logs
hold the class and no traceback; the same command by hand with `--verbose` shows it. Errors the CLI
models keep their own messages and exit codes: every `DomainError`, every usage error, and the
incomplete-installation message for a missing optional dependency (`v1-e01-t17`), which is exit 70
with its own fix.

**A profile the AWS config does not define is a `1`, not a `3`** (`v1-e29-t07`). When the
environment's profile setting (`storage.s3.aws_profile`), `DEBATE_REMOVAL_PROFILE` for a takedown,
or `AWS_PROFILE` names a profile that this machine's AWS config does not define, every command that
reaches the bucket ends with `STORE_PROFILE_NOT_CONFIGURED` (`StoreProfileNotConfigured`) and exit
1. It means a setting has to be corrected, or the profile added on this machine: no login and no
retry defines a profile, so it is on neither retryable list. The message and the hint name the
setting the profile's name came from, and `error.details` carries `profile` and `setting`; they
never name the AWS config's path, and the hint points at
[`docs/runbooks/evidence-store.md`](../../docs/runbooks/evidence-store.md), which lists the
evidence profiles and how they are added. Until this task it was reported as
`STORE_CREDENTIALS_EXPIRED`, exit 3, with a command to run. An expired, unavailable or refused store
is unchanged: exit 3.

**A bucket's refusal carries its fix in every command** (`v1-e29-t07`). `STORE_ACCESS_DENIED` from
the bucket keeps its exit 3, and its `hint` is written by the S3 adapter: the profile is signed in
and lacks a grant, with the profile's name and a pointer to the same runbook, and never
`aws sso login`. `store`, `caselist publish`, `caselist status` and `caselist remove` show it, where
only `caselist pull` did; `caselist remove --execute` used to offer the takedown profile's login for
it.

A failure's **error code**, the `error.code` of the `--json` envelope, is its class name in upper
snake case: `StoreUnavailable` → `STORE_UNAVAILABLE`. The word is defined once, in
`debate_core.application.errors.error_code_of`, and `error_code_for` reads it from there
(`v1-e34-t13`), because the services below record failures by the same code the CLI reports them
under. `LocalStoreAccessDenied`, which the filesystem stores raise when the operating system refuses
a directory, is reported as `STORE_ACCESS_DENIED` like its parent.

Three commands record failures by error code rather than raising them, and all three decide their
exit code with `exit_code_for_failure_codes`: 3 only when **every** recorded code is one a retry
may cure, 1 as soon as one is not. A code on neither list, and a failure with no code, count as not
retryable, so nothing exits 3 because nobody classified it. The retryable codes are those of
`RETRYABLE_STORE_FAILURES` and of `RETRYABLE_PROVIDER_FAILURES` (`PROVIDER_UNAVAILABLE`,
`PROVIDER_RATE_LIMITED`).

* `store sync --apply` and `caselist publish` carry on past one object's failure and record each
  object's code. A checksum mismatch or a file missing locally makes the run a 1: running the
  command again cannot fix that one. `caselist publish` takes a failed manifest's code from the
  publish result's `manifest_error_code`, which `--json` prints beside `manifest_error`; the
  sentence in `manifest_error` is never read for it.
* `caselist pull` records, on each failed stage, the code of every failure behind it
  (`stages[].error_codes`), and the codes of the stages that had to finish (select, download,
  import, publish) decide: 3 when the bucket or this machine's store did not answer or refused, or
  an OpenCaselist download got a 5xx, a timeout or a rate limit that is not the daily cap; 1 for a
  refused or unreadable archive, a size ceiling, an expired OpenCaselist token, a checksum mismatch,
  the daily cap on a camp file, or a profile the AWS config does not define
  (`STORE_PROFILE_NOT_CONFIGURED`). `error.code` is `CASELIST_PULL_INCOMPLETE` either way. An
  *expired* AWS session during publish is still a *pending* publish and exits 0, because what was
  captured is safe and the next run finishes it. A session that is signed in and *refused* is not
  pending: the stage fails, exits 3, and its `hint` names the fix, a permission under
  `storage.data_dir` or a grant the profile lacks, never `aws sso login`. The grant's sentence is
  the S3 adapter's, read from the error (`v1-e29-t07`).
  A profile setting that names no profile in the AWS config stops the bucket's adapter being built,
  so on a real installation it refuses the pull before any stage, with `STORE_PROFILE_NOT_CONFIGURED`
  as `error.code` and exit 1, and nothing is fetched. The run is still recorded and announced
  (`v1-e34-t22`): a `failed` record in this machine's run log, details beside it with that code
  and the fix, which names the setting, and one notification that a person should look. The
  record is owed to the bucket and the next run that can reach it publishes it.
  `doctor --evidence-profiles` finds the setting before a run does.
  Whatever ended the publish stage, the pending-work file under `storage.data_dir` then holds every
  snapshot the bucket did not confirm complete, and `--publish-pending` takes one off only when the
  bucket has (`v1-e34-t18`). A pending-work file that cannot be read fails the stage with
  `PENDING_WORK_UNREADABLE`, exit 1, and is never written over.

## `debate-research doctor`

`doctor` reports what this installation is: both package versions, the interpreter and platform,
whether settings are wired, the services the container can build, the running Python's Unicode
database beside the version the evidence normalizer is pinned to (`v1-e01-t14`), and every
`debate_core.integrations` module the composition root wires with whether it imports (`v1-e01-t22`).

With `--evidence-profiles` it also reports each AWS profile this environment is configured to reach
the evidence bucket with, `storage.s3.aws_profile` and `DEBATE_REMOVAL_PROFILE` when it is set:
whether this machine's AWS config defines it, and which permission set it is signed in as
(`v1-e34-t22`). It fails on a profile that is not defined, with `STORE_PROFILE_NOT_CONFIGURED`,
naming the profile and its setting; an expired session is reported as expired, with the login, and
does not fail it. The profile Bedrock calls are signed with, `models.aws_profile`, is reported beside
them in the same words, on a `Model profile` row, and never fails the check (`v1-e05-t08`). The option reads the AWS config and asks AWS who each defined profile is. Plain
`doctor` does neither, which is why the installer and `validate-dev` can run it on a machine with
no AWS config. `ops/launchd/install.sh --check-launchd` runs it under launchd, as the weekly agent
will run. It names a permission set and never an account, a role's full identifier or the AWS
config's path.

With `--providers` it also reports the per-user credentials file, `~/.debate-research/<env>.env`
(read, not there, or not read in the test environment), and one row for each enabled discovery
provider: whether its key or the contact email is set and which source set it, never its value, or
what a search does without it, for example `Crossref | no contact email: Crossref's public pool` and
`GovInfo | no GovInfo key: GovInfo not asked` (`v1-e41-t22`). A blank value counts as missing. On
either committed profile, Semantic Scholar without its key reads `no Semantic Scholar key: Semantic
Scholar not asked`, with the cure. It never fails on a row; a per-user file that is refused stops it as
it stops every command that loads settings, among them one that still sets
`DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP`, a removed setting, refused with the line to delete
(`v1-e07-t26`). Plain `doctor` loads no settings and reads no per-user file.

Without the options it fails on two checks only, the ones it can state precisely:

* **The Unicode database.** Under any database but the pin, `normalize` refuses to run, so every
  command that touches evidence text would fail on first use.
* **The wired integrations.** Each one that does not import is named, with why, and every command
  that uses it would fail. The list and the imports are `debate_cli.installation`'s, the same logic
  as the installer's post-install check, so the list is still read from the container's own imports.

| Exit | Means |
|---|---|
| 0 | The report was produced, the interpreter's Unicode database is the normalizer's pin, and every wired integration imports. |
| 1 | A check failed. The databases differ (`UNICODE_DATABASE_MISMATCH`, naming both versions and `docs/evidence/normalization.md`), or wired integrations do not import (`INTEGRATIONS_DO_NOT_IMPORT`, naming each module and why), or both (`INSTALLATION_CHECKS_FAILED`, with both messages). `--json` carries the whole report in `error.details`. |
| 70 | A check could not be made at all: the normalizer's pinned version is unknown, or the container wires an integration in a way an import statement does not show. That is a bug in the build, reported through the root handler like any unmodelled exception, never as 1. |

**Whether uv manages the interpreter** (`v1-e01-t23`). `python_uv_managed` says whether the running
Python is one uv manages, which only uv changes: a `conda update` or `brew upgrade` cannot move it
under the installed build. It is decided by place, as uv decides it: the base prefix
(`python_base_prefix`, from `sys.base_prefix`), links followed, lies strictly inside
`uv_python_directory`, the directory `uv python dir` would name. That directory is worked out from
doctor's own environment: `UV_PYTHON_INSTALL_DIR` when it is set and not empty, otherwise
`$XDG_DATA_HOME/uv/python` when `XDG_DATA_HOME` is absolute, otherwise
`$HOME/.local/share/uv/python` (on Windows, `%APPDATA%\uv\data\python`). A checkout's `.venv` can
report `no`; that is expected, and never a failure.

Every other fact is description and never changes the exit status. That includes whether uv
manages the interpreter, and a declared `debate-core` extra whose distributions are not installed
(`extras_missing_distributions`): nothing fails until a wired integration needs one, and then the
integration check names it. The installer is stricter. Its own check, `python -m debate_cli.installation`, holds a build to everything it
declares and refuses one with a distribution missing, so it stays a separate step beside `doctor`.

`scripts/install_channel.sh` runs both in its rehearsal install, so a build that fails either is
refused before it replaces anything. Which interpreter is right is not written here: it is the
`debate_core` wheel's `Requires-Python`, which the installer reads from the wheel itself, and one
that uv manages (`--managed-python`), which the installer checks after each install.

## `--json` output

One object on stdout per run, success or failure, with the same five keys:

```json
{"schema_version": 1, "status": "ok", "command": "doctor",
 "data": {"cli_version": "0.1.0", "python_version": "3.12.7"}, "error": null}
```

```json
{"schema_version": 1, "status": "error", "command": "store sync", "data": null,
 "error": {"code": "PROVIDER_UNAVAILABLE", "message": "s3: no credentials",
           "exit_code": 3, "details": {"provider": "s3"}, "hint": null}}
```

What a scheduled consumer (v1-e34-t02's caselist sync is the first) can rely on:

* the five envelope keys and the five `error` keys are always present, `null` rather than absent;
* a command's own payload is under `data` and nowhere else, so a command may add fields there
  without breaking a consumer that reads two of them;
* branch on `status`, `error.code` and `error.exit_code`; `error.code` is the `DomainError`
  subclass name in upper snake case (`NOT_FOUND`, `REVISION_MISMATCH`, `PROVIDER_RATE_LIMITED`),
  and `error.exit_code` equals the process's exit status;
* everything else — progress, warnings, help, `--verbose` diagnostics, the human-readable form of
  an error — goes to **stderr**;
* a change that breaks any of the above bumps `schema_version`.

Evidence text never appears in the payload: `data` carries offsets, paragraph ids, counts and
metadata, which is the same rule the rest of the platform follows (architecture proposal §8).

## `debate-research verify`

`debate-research verify <manifest.json>` (`v1-e03-t06-verify-command`) checks that every card in a
card manifest is reproducible from its stored snapshot, and `debate-research verify evidence.docx`
(`v1-e06-t07`) does the same for a .docx debate-research exported, then checks its body. Each card's evidence is cut again from the
snapshot and compared exactly; snapshots are read from this environment's data directory
(`storage.data_dir`, from `DEBATE_ENV` or `DEBATE_STORAGE__DATA_DIR`) and never fetched. The work is
`VerifyManifest`'s, in `debate_core.application.verify_manifest`; the command only reads the file,
renders the report and chooses the exit code.

```console
$ uv run debate-research verify cards.json
$ uv run debate-research --json verify cards.json | jq '.data // .error.details | .cards[] | [.card_id, .status]'
$ DEBATE_ENV=test DEBATE_STORAGE__DATA_DIR=/tmp/verify-data uv run debate-research verify tests/fixtures/verify/mixed.json
$ uv run debate-research verify evidence.docx
```

The manifest is `{"manifest_version": 1, "generated_at": ..., "cards": [<Card>, ...]}`, published as
`packages/debate_core/schemas/card_manifest.v1.json`; each card is the domain `Card` and refers to
`card.schema.json`. A person sees a table of card id (with its snapshot id beneath), tag, status and
reason codes (`--verbose` adds each reason's detail on stderr). `--json` prints one envelope, published as
`packages/debate_core/schemas/verify_result.v1.json`: the report under `data` on exit 0, under
`error.details` on exit 1.

| Exit | Means |
|---|---|
| `0` | Every card is VERIFIED. |
| `1` | The manifest was read and at least one card is UNVERIFIED. Every card is still listed. |
| `1` (`BODY_CARD_NOT_IN_MANIFEST`) | A .docx's body holds a card its manifest does not list, such as one pasted in by hand. It is listed as UNVERIFIED, by its place in the body. |
| `1` (`HIDDEN_CUT`) | A .docx's body takes out the omission marker where a card cut text, so a reader cannot see the cut. The card is listed as UNVERIFIED, with the cut's offset. |
| `2` | A usage error, or a file that is not a card manifest this build reads: not JSON, not valid against `card_manifest.v1.json`, or written by a newer build of debate-research. The failing JSON path is reported and nothing is verified. |
| `2` (`NO_MANIFEST`) | A .docx with no embedded manifest, such as a hand-cut team file. verify reads only files debate-research exported; nothing is verified. |
| `3` | Verification could not run, for example because a store could not be read. No card has a verdict. |

Three rules worth knowing:

* A card whose snapshot is not in this data directory is UNVERIFIED with `SNAPSHOT_MISSING`. It is
  never skipped and never assumed.
* A card that passes the schema but is not a valid card, such as one whose `evidence_text` no
  longer fits its envelope (ADR-0018's length invariant, which a JSON Schema cannot express), is one
  UNVERIFIED row with `CARD_INVALID`. The other cards are still verified; the run is not a `2`.
* Exit `3` uses the CLI-wide `RETRIEVAL_FAILURE` number: the same command may succeed once the store
  can be read. It is never reported as `0` or `1`, because no card was judged.
* A version-2 manifest's snapshot references (`sha256`, normalized text hash, normalizer and
  extractor versions, `retrieved_at`, `canonical_url`) are checked against the stored snapshot
  record. One that differs is `SNAPSHOT_REFERENCE_MISMATCH` on every card cut from that snapshot, in
  a JSON manifest and an embedded one alike.

### A .docx

A document `debate-research cut` wrote carries its manifest, so verify needs nothing beside it. The
cards in the manifest are verified as above, then the body is read in the format profile the cards
name and each card's evidence paragraph is compared with its `evidence_text` under the edit policy:

* **text missing from a card's middle** gives the warning `TEXT_LEFT_OUT` beside the card's status, with how
  many of the source's characters are missing (`characters_left_out` in `--json`). NSDA and WDCA rules do not
  allow a card to leave out text between its first and last words, marked or not, so the card cannot be read
  in a round as it stands. It is counted from the manifest, for a card cut before `v1-e09-t43`, and from the
  body, for words deleted by hand. The status and the exit code do not change;
* deleting whole words or sentences, with or without the profile's ` … ` marker, and changing
  underlining, highlighting or sizes leave the card VERIFIED: the words it still quotes are the source's.
  A deletion at the card's start or end shortens it and gives no warning. The marker may be typed by hand as three
  full stops with a space either side, ` ... `; without the spaces they are not a marker;
* each of the card's own cuts must still show its marker, while text stands on both sides of it. A body that takes one out, on its own or
  with words deleted beside it, makes the card UNVERIFIED with `HIDDEN_CUT`, the cut's `evidence_text`
  offset and the body offset where the marker belongs, and the run exits `1`;
* a bracketed interpolation, `[like this]`, leaves it VERIFIED with the warning
  `INTERPOLATION_PRESENT` and the offset it is read before;
* a deletion that takes out a word that negates ("not", "never", "nobody", a word ending in "n't", by
  the same list the card editor flags) leaves it VERIFIED with the warning `NEGATION_REMOVED`, one per
  deletion, shown as its `evidence_text` range; `--json` gives that range and the same deletion's
  range in the snapshot (`evidence_range`, `snapshot_range`). A warning never changes the exit code.
  It is read only where the card's evidence was rebuilt from its snapshot exactly;
* any other change to the quoted words (a word changed or added, letters taken out of a word, two
  words joined, a paragraph added under the evidence) makes it UNVERIFIED with `MANUAL_EDIT`, the
  `evidence_text` range it replaced and the body range that replaced it, and the run exits `1`;
* a card whose tag is no longer in the body is UNVERIFIED with `BODY_CARD_MISSING`;
* a card in the body that the manifest does not list, such as one pasted in by hand, is a row of its
  own, named by its place in the body ("body card 2"), UNVERIFIED with `BODY_CARD_NOT_IN_MANIFEST`,
  and the run exits `1`. In `--json` it is an entry of `document.unclaimed_body_card_verdicts`, beside
  the positions in `document.unclaimed_body_cards`, and it counts in `total` and `unverified`.

The body is read as Word shows it: tracked insertions count, tracked deletions and hidden text do
not. Neither output quotes the evidence or an interpolation's words, and the file is only read.

## Not here yet

* **Settings** are v1-e02-t05. `ServiceContainer` takes a `settings_loader` and that task passes
  one in; `doctor` reports whether settings are configured.
* **Smoke checks** for the CLI surface land with the `validate-dev` gate, v1-e01-t10.

## Tests

```bash
uv run pytest packages/debate_cli/tests
```

`tests/test_output.py` covers the output contract in isolation; `tests/test_app.py` runs the real
command line through Typer's `CliRunner`, including commands that stand in for the ones later
tasks add, so the skeleton's promises are checked rather than described.

## `debate-research fetch`

`debate-research fetch <URL>` (`v1-e04-t06-fetch-command`) retrieves an article or open-access PDF
into a hashed snapshot in this environment's data directory, or says exactly why it cannot. The work
is `ArticleService`'s (`debate_core.application.article_service`), asked through `ArticleFetch`
(`debate_core.application.article_fetch`): the polite fetcher reads robots.txt and waits between
requests to one host, the access classifier decides the status, and a snapshot is stored only for an
ACCESSIBLE page. Paywalls are never bypassed.

```console
$ uv run debate-research fetch https://www.example.org/news/2026/10/some-story
$ uv run debate-research fetch https://www.example.org/news/2026/10/some-story --refresh
$ uv run debate-research --json fetch https://www.example.org/report.pdf | jq '.data.snapshot // .error.details.reason'
$ uv run debate-research fetch --paste my-copy.txt --source-url https://www.example.org/paywalled-story
$ uv run debate-research fetch --paste my-copy.txt --source-url https://www.example.org/paywalled-story --reported-status PAYWALLED
$ uv run debate-research fetch --paste my-copy.txt --source-url https://www.example.org/paywalled-story --title "The story's title" --author "First Author" --author "Second Author" --date 2026-09-14 --publication "The Example Review"
```

A person sees the canonical URL, title, identifiers, access status and reason, provenance, and the
snapshot's id, both SHA-256 hashes, paragraph count, extractor and normalizer versions; a refusal is
a panel with the status, reason, status code, marker and rules version. ROBOTS_DISALLOWED covers three cases,
and the reason says which: the site's robots rules forbid the page, the site refused to show its rules, or it
could not be reached to read them. Only the last is worth trying again later (`v1-e04-t12`). `--json` prints one envelope,
published as `packages/debate_core/schemas/fetch_result.v1.json`. Neither ever holds page text.

`--refresh` asks the publisher again even when a snapshot younger than `articles.refetch_after_hours`
is stored. Without it, that stored snapshot answers, unless an older version of the text extractor made it:
then the stored copy of the page is extracted again, the publisher is asked for nothing, and the text is kept
as a new snapshot beside the old one, which the cards cut from it still use (`v1-e09-t44`). `--paste FILE` (or `-` for stdin) with `--source-url` stores text the user lawfully has,
such as a subscriber's copy, as USER_SUPPLIED, and fetches nothing. It is stored only after the user
attests lawful access, at a prompt in a terminal or with `--i-have-lawful-access` where no prompt can
be shown (`--json`, text on stdin, no terminal).

With `--paste`, `--reported-status` states the access status of the user's own copy (`v1-e04-t09`),
in any case:

| Value | What the user attests |
|---|---|
| `PAYWALLED` | They read it through a subscription, a library login or a registration. |
| `NOT_FOUND` | The page at `--source-url` no longer resolves; their copy is from print, an archive or a file they saved. |

It is stored on the USER_SUPPLIED snapshot as reported and never checked. A person sees it as
`PAYWALLED, as you reported it; not checked`, and `--json` as `access_status`, the report's and the
snapshot's, which `fetch_result.v1.json` holds to `UNKNOWN`, `PAYWALLED` or `NOT_FOUND` for pasted
text. Without the option a new copy is `UNKNOWN`. No value says the platform retrieved the text, so
`ACCESSIBLE` is refused, as are `UNKNOWN` and the statuses that describe the platform's own fetcher
(`BLOCKED`, `ROBOTS_DISALLOWED`, `UNSUPPORTED_TYPE`, `ERROR`): each is a usage error, as is the
option without `--paste`. The attestation and the exit codes are unchanged. The status is part of
the copy, as its stated cite is: the same text again with no `--reported-status`, or the same one,
reuses the stored copy and its status; another status stores a new copy holding it, which
`cut --from-paste` then cuts from. The values are ones every build already reads.

With `--paste`, `--title`, `--author` (once per author, in order), `--date` and `--publication` state
the copy's cite (`v1-e06-t12`), because a pasted copy has no markup to read one from. They are stored
with the copy, never as verified, and `cut URL --from-paste` cites the card with them. The card stays
UNVERIFIED for its cite (`CITATION_UNVERIFIED`), as a card cut from text a user supplied always is,
and the cite marks each field `[… unverified]`. The date is a year (`2026`), a month (`2026-09`) or
a day (`2026-09-14`), and the cite prints it at that precision, `2026`, `September 2026` or
`September 14, 2026`, never completing it to a day (`v1-e06-t13`); any other form is refused. A person sees the stored fields as `Stated …` rows, and `--json` as the
snapshot's `stated_cite`. Storing the same text again with none of these options, or with the same
ones, reuses the stored copy and its fields. With other options it stores a new copy holding exactly
the fields that command states, nothing carried over, so restate `--title` when you add `--author`.
A copy stored with stated cite fields needs this build or later: an older build cannot read its
record. A year or a month date needs a build from `v1-e06-t13` on, for the copy and for every card cut
from it: an older build refuses those records rather than reading the date as the first of January.

| Exit | Means |
|---|---|
| `0` | ACCESSIBLE and stored (or answered by a recent stored snapshot), or pasted text stored as USER_SUPPLIED. |
| `1` | Refused, nothing stored: not a source URL, pasted text not attested, or pasted text rejected (blank, too short, too large). |
| `2` | A usage error, for example `--paste` without `--source-url`, a URL and `--paste` together, a cite option without `--paste` or with an empty value, a `--date` that is not `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, or a `--reported-status` outside the list or without `--paste`. |
| `3` | PAYWALLED, BLOCKED, ROBOTS_DISALLOWED, NOT_FOUND, UNSUPPORTED_TYPE or ERROR (`SOURCE_NOT_ACCESSIBLE`), or the fetcher could not run. No snapshot is stored. |

## `debate-research cut`

`debate-research cut <URL> --need "<research need>" --output evidence.docx` (`v1-e06-t06-cut-command`)
turns one article into one card. `ArticleFetch` retrieves the page, or uses a snapshot stored within
`articles.refetch_after_hours`; `CardService` asks the model (`card.select`, `card.markup`) where the
evidence for the need is and what to underline, cuts that passage from the stored text, cites it
(`CitationService`, with Crossref for a DOI) and verifies it; `ExportService` writes it in the
`--format` profile (`team-default`, `flow` or `plain`, from `config/format_profiles/`) with its
manifest embedded. The command only parses options, runs the three in order and reports what came
back; the words are `debate_cli.presenters.cut_presenter`'s, and what is said beside the card is
`debate_cli.presenters.card_notes`'s.

A card is one unbroken passage (`v1-e09-t43`). When the model names several, the cut runs from the first
one's start to the last one's end. When that adds more than 3,000 characters, a `Long cut` row says how many,
and `--json` carries `characters_joined`: read it for whether one side of the gap is enough. The same row says
how many words the card has when it is over 750, whatever made it long (`v1-e09-t57`), with both numbers when
passages were joined with any words between them; `--json` carries `card_words`. It is never a limit: some good cards are longer. The
count is of the card's whole body, underlined or not, without its tag and cite; a dash or an ellipsis standing
alone is no word.

**When a card leaves out part of its article** (`v1-e09-t44`). After the cut, the card is compared with the
stored copy of its page. When the page shows text between the card's first and last words that the card
lacks, a `Left out` row says how much, of what kind, and its first few words. Do not read that card in a
round until you have checked it against the article. A `Not checked` row says that nobody could compare the
two, and why: a card cut from a PDF or from pasted text always has one. Captions, footnotes, advertisements
and a pull quote that repeats the article are never counted. The same row counts the formulas and raised
numbers on the page that the card leaves out or may show wrongly (`v1-e09-t75`), and gives the words before the
first one. `104` for 10 to the 4th power is one, and so is a formula the card has only as code, because it
cannot be written on one line. A card cut from a PDF is looked at for its raised numbers and for fractions
stacked over a line, and for nothing else (`v1-e09-t77`): its `Not checked` row names them too. The row changes neither the card's status nor the .docx. `--json` carries
`passage_check`, with kinds and counts and none of the text, and has no such key when nothing is missing.

**The commands that cut several cards show the same warnings** (`v1-e09-t57`): `search --auto-cut`,
`daily --auto-cut` and `find`. The table's row for such a card says `see below` under `Check`, and under the
table each one is named by its rank and title, with its `Long cut`, `Underlining` (every word underlined),
`Credentials` (an author no page states a credential for, or a role two years old or more) and `Left out` or `Not checked` lines in `cut`'s own
words. An UNVERIFIED card shows its warnings too, and a card with none adds nothing. In `--json` and the saved
report the card's entry carries the keys `cut --json` has: `card_words`, `characters_joined`,
`every_word_underlined`, `authors_without_credentials`, `credentials_as_of`, `credentials_undated` and
`passage_check`. They hold counts and names, never
the article's words, and a key is absent when there is nothing to say, as all of them are in a report an older
build wrote. No warning changes a status, an exit code, the ranking, the .docx or its manifest.

```console
$ uv run debate-research cut https://www.example.org/news/2026/10/some-story --need "revival diverts conservation money" --argument "Conservation DA" --output evidence.docx
$ uv run debate-research --json cut https://www.example.org/report.pdf --need "habitat protection is cheaper" --output card.docx | jq '.data // .error.details | [.card_id, .status]'
$ DEBATE_MODEL_MODE=live uv run debate-research cut https://www.example.org/news/2026/10/some-story --need "revival diverts conservation money" --output evidence.docx
```

The model is called only in `live` or `record` mode (`DEBATE_MODEL_MODE`); otherwise its answers are
replayed from `<data dir>/cards/model-cassettes/`, and the `test` profile's fixture fake answers from
`tests/fixtures/model_outputs/`. Cassettes hold the articles' numbered text, so they stay on this machine.
When `DEBATE_MODEL_MODE` is unset, a call nobody recorded is refused with `MISSING_FIXTURE_ERROR` and a
hint to set `DEBATE_MODEL_MODE=live` for a real call, which is a model call on the environment's route
that the budget counts (`v1-e06-t09`). `search --expand-llm` is refused the same way, and each refused
cut in a `search --auto-cut` or `daily --auto-cut` report carries the same message. A replay chosen
with `DEBATE_MODEL_MODE=replay`, and a router a script or an eval runner builds itself, keep the hint
to record a cassette. For a coach, [Real model calls](../../docs/guides/daily-digests.md#real-model-calls)
says what replay is, why it is the default, and how to set live mode for a session.
A link to an arXiv paper, in any form and on ar5iv too, is cited from the paper's abstract page
(`v1-e09-t41`): its authors, its title, the day it was first submitted, and `arXiv:<id>` as the
publication. `cut` asks for that page with the same fetcher, under the same robots and pacing rules, and
keeps it in `<data dir>/cite-pages/`, so citing the paper again asks for nothing. When the page cannot be
read, the card is still cut with the cite its own page gives, and the `CITATION_UNVERIFIED` reason says why.
**An author's credentials** (`v1-e09-t42`) are written only where the model step of the cite is on
(`models.cite_choose_version`, dev only), and only from what a page says about that author. The article comes
first: its byline, the author's bio, and its hidden data. When it gives an author no role, `cut` reads the
author's own page if the article links to it on its own site, or a paper's full text if its abstract page links
to one as HTML. That is at most 3 pages and 15 seconds a cut, each asked for once, under the same robots and
address rules, and kept in `<data dir>/cite-pages/`. A page that fails or is refused never fails the cut. `cut`
never searches for a name. When no page it read states a credential, the table's Credentials row names the
author, and `--json` lists them in `authors_without_credentials`. The cite and the .docx say nothing about it.
When the article shows only the start of an author's bio, ending in "Read more", `cut` reads the author's own page
too, under the same limits (`v1-e09-t52`).
**An old role has its year** (`v1-e09-t52`). When the role an article states is two years old or more on the day
`cut` read the article, the cite says so: "Mara Quell, senior fellow at the Harbor Institute (as of 2018)". The
year is the article's, or a later one that the bio itself gives. A role read on the author's own page, and one
the cite calls "former", have none. The table's Credentials row asks you to check the role, and says why when
nobody can tell its year. `--json` has `credentials_as_of` (each author and year) and `credentials_undated`
(names). The year is in the .docx and on the web card, and never in the stored credential.
Progress is one line per stage on stderr: `fetch`, `extract`, `select`, `verify`, `export`, as event
objects under `--json`. A person then sees a table of the card id, status, file, source, snapshot,
model calls and the manifest's SHA-256. `--json` prints one envelope: the card id and status, the file,
the source, each failure reason, each model call's provenance and the embedded manifest's identity,
under `data` on exit 0 and under `error.details` on exit 4. Neither holds evidence text; the manifest,
evidence included, is the one in the .docx. Cards belong to one fixed local owner id until V2's accounts.

| Exit | Means |
|---|---|
| `0` | The card is VERIFIED and was written to `--output`. |
| `1` | The cut could not run, and nothing was saved or written: the model provider refused the call (`MODEL_ACCESS_DENIED`, `MODEL_REQUEST_REJECTED`), the snapshot is missing or damaged, a prompt is not registered, no answer was recorded for a replayed call, or the URL names no source. |
| `2` | A usage error: no `--need`, a `--format` no profile has, an `--output` in a directory that does not exist. Nothing is fetched. |
| `3` | The source is PAYWALLED, BLOCKED, ROBOTS_DISALLOWED, NOT_FOUND, UNSUPPORTED_TYPE or ERROR (`SOURCE_NOT_ACCESSIBLE`, with the status and the canonical URL), or the model provider did not answer or throttled the call. No card is saved and nothing is written. |
| `4` | The card is UNVERIFIED (`CARD_UNVERIFIED`): saved, written with its banner, and each reason printed. |

## `debate-research search`

`debate-research search "<query>"` (`v1-e08-t05-search-command`) asks every enabled discovery provider
at once and ranks what they find. `FederatedSearchService` in `debate_core` does the work: with
`--argument` and `--need` it expands the query into the taxonomy's queries for that pair
(`config/argument_taxonomy.yaml`, `v1-e08-t04`), asks each provider each query under
`providers.search_deadline_seconds`, merges what comes back into distinct sources (`v1-e08-t02`), ranks
them by seven explainable features (`config/federated_ranking.yaml`, `v1-e08-t03`), matches each to an
Article without fetching it, and stores the search. The providers are the ones `providers.enabled`
names that this build has adapters for: `openalex`, `crossref`, `semantic_scholar`, `rss` (the
publisher feeds in `config/feeds/`), `google_news`, and the government sources `federal_register`,
`govinfo` and `crs`. The committed dev and prod profiles enable `openalex`, `crossref`, `rss`, `federal_register`
and `govinfo`, the providers whose live smoke has passed on the operator's machine (`v1-e07-t13`), and
`semantic_scholar` last, since its keyed smoke passed on 2026-12-02 (dev with `v1-e07-t20`, prod with
`v1-e07-t26`). The words are `debate_cli.presenters.search_presenter`'s.

**Without a contact email or a key** a search still runs, and its footer says what is missing. Neither
goes in a profile. Each machine keeps its own in the per-user file `~/.debate-research/<env>.env`
(`~/.debate-research/dev.env` for dev), which every command reads whatever folder it runs in
(`v1-e41-t22`): [docs/guides/provider-credentials.md](../../docs/guides/provider-credentials.md) says
how to write it. It holds only `DEBATE_PROVIDERS__CONTACT_EMAIL`, `DEBATE_PROVIDERS__OPENALEX_API_KEY`,
`DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY`, `DEBATE_PROVIDERS__API_DATA_GOV_KEY` and the coach's Claude API key,
`DEBATE_PROVIDERS__ANTHROPIC_API_KEY` (dev's since `v1-e05-t25`, prod's since `v1-e09-t50`), and it is
refused unless only its owner can read it (`chmod 600`). An exported variable, or a `.env` in the
checkout or folder a command runs in, still wins over it. `debate-research config show` names where
each credential came from, with its value masked, and `debate-research doctor --providers` says, for
each enabled provider, whether its key or the email is set and what a search does without it.

* Crossref without `DEBATE_PROVIDERS__CONTACT_EMAIL` uses its public pool, which takes one query a
  second instead of three. A search of one query looks the same either way. An expanded search sends
  its queries one a second, and any whose answer could not come before the search's 15 seconds are over
  come back not asked. The footer
  then says, for example, `crossref: partial, 9 results from 12 queries: not asked: the public pool
  allows 1 query a second; set a contact email for the polite pool`, and the search exits `6`.
* **A long expanded search is partial on Crossref even with an email** (`v1-e08-t16`). Crossref is the
  one enabled provider that cannot reach every query of a long search. OpenAlex is asked every query in
  joined requests (two a page for the NHI link search, `v1-e08-t20`), the feeds are read once, and the
  Federal Register and GovInfo are asked every query at once. Crossref's pace sends a query only while
  its answer can still come back in time. The NHI politics DA link search (`--argument politics-da
  --need link --topic policy-2026-27-nhi`) asks 37 queries, 42 with `--agenda`. On the polite pool
  Crossref is asked one query at a time (`v1-e43-t12`), so it gets about 24 of them when it answers in 0.6
  seconds and 9 when it answers in 1.5; the public pool gets at most 14. That search is therefore partial
  and exits `6`. Its footer names Crossref and says the rest were not
  asked. The queries Crossref skips are the last ones, the crossed mechanism queries. The agenda item's
  five queries come eighth to twelfth, so a slow Crossref misses some of them. The results from every other
  provider except Semantic Scholar, below, are complete.
* GovInfo without `DEBATE_PROVIDERS__API_DATA_GOV_KEY` is `not configured` on a topic that lists it,
  as below. The footer names it with its cure, and it does not make the search partial.
* Semantic Scholar without `DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY` is `not configured` on every
  search that does not leave it out with `--providers`: Semantic Scholar throttles keyless requests (`429`, "apply for a
  key"), so each student needs their own. The footer says `semantic_scholar: not configured: not
  counted as partial: no Semantic Scholar key (DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY); request one
  through the form on Semantic Scholar's API page, semanticscholar.org/product/api`, and the search is
  complete without it. With a key it is asked over HTTPS at one request every 2 seconds, half the key's
  published one a second (`v1-e43-t12`), so an expanded search asks it at most 7 queries and the later ones
  come back `not asked: the pace is 1 query every 2 seconds`, and the search is then partial and exits
  `6`.

**`DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP` is refused** (`v1-e07-t26`). The setting is
removed. A per-user file, `.env`, profile or exported variable that still sets it stops the command with
a configuration error that names it, where it came from and the line to delete, or the variable to
unset.
[docs/guides/provider-credentials.md](../../docs/guides/provider-credentials.md#a-removed-semantic-scholar-setting-is-refused)
shows the message.

**A provider that answers `429` is held** (`v1-e07-t22`). It is asking us to slow down, so a search
holds it back. Queries already waiting for Crossref or Semantic Scholar wait the hold out when there is
time, and the refused query is asked once more, last (`v1-e43-t12`). The footer then says it was `answered
on its second try`, and the search is complete. After two `429`s in a row that source is left alone for the
rest of the search. A query still unanswered is skipped, the footer names the provider
`rate limited`, and the search is partial and exits `6` (`3` when no other provider answered). The
hold lasts as long as the provider's `Retry-After` says, or else 2 seconds, doubling with each `429`
in a row up to a minute, and a search a little later asks it again. A provider whose circuit breaker
has opened is skipped the same way and named `breaker open`.

**Government sources** (`v1-e07-t07`) are asked only by a search on a topic that lists them:
`--topic policy-2026-27-nhi` asks the Federal Register's rules, proposed rules and notices and GovInfo's
bills, committee reports, hearings and committee prints, because `config/feeds/health-insurance.yaml`
lists both for that topic. A search with no `--topic` never asks them, and neither does one where
`providers.enabled` does not list them; enabling them in the profiles changed neither rule. The Federal
Register takes no key. GovInfo needs a free
api.data.gov key in `DEBATE_PROVIDERS__API_DATA_GOV_KEY`, from https://api.data.gov/signup/. Without one,
a search on the topic reports `govinfo: not configured: not counted as partial: no api.data.gov key
(DEBATE_PROVIDERS__API_DATA_GOV_KEY); get a free key at api.data.gov/signup to ask GovInfo`, in the footer
and in the JSON's `reasons`. No retry could get more from it, so it is left out of the search's status
(`v1-e07-t15`): the search exits `0` when the other providers answered (`7` with no results), and `3`
when none did. A search that names GovInfo with `--providers` asked for it, so there it is still a
missing answer, with the same cure: `govinfo: not configured: no api.data.gov key
(DEBATE_PROVIDERS__API_DATA_GOV_KEY); get a free key at api.data.gov/signup to ask GovInfo`, and the
search exits `6` (`v1-e07-t23`). A provider named with `--providers` that `providers.enabled` does not
list reads `not configured: not enabled in settings (providers.enabled); enable it in
providers.enabled`, and also makes the search partial. GovInfo and the Federal Register are each asked
once per query, so the 37-query NHI politics link search sends each 37 requests, and 42 with
`--agenda`. api.data.gov allows a key 1,000 requests an hour, which is about 27 such searches an hour
(23 with `--agenda`), and then answers `429` for the rest of the hour; the footer says so.

**CRS products** (`v1-e07-t12`) are asked the same way, by a search on a topic that lists `crs`:
today `--topic ld-2027-jan-feb-military-ai` (`config/feeds/military-ai.yaml`). No committed profile
enables `crs` until its live smoke passes, so name it in `providers.enabled` to ask it. The Congress.gov
API's `/crsreport` takes no keyword, so CRS is searched in a local catalog of every product's title,
kept under the data directory's `crs/`. `debate-research crs refresh` fills it once (about a minute or
two: 58 pages of 250 and 14,329 reports on 2026-12-22), and later runs fetch only what changed since the last one. A search first
fetches the updates since the catalog's last update date, up to four pages. It then matches every query
word, as a whole word, against each title, and against the topics of a product whose detail is already
cached. It fetches one detail (`/crsreport/<id>`) for each result it returns, for the authors, summary and
PDF, caching it by the product's version. A result links to the product's PDF; a product with no PDF is
left out. The key is the same `DEBATE_PROVIDERS__API_DATA_GOV_KEY`. Without it, or before the first
refresh, CRS is `not configured`, and the reason says to run `debate-research crs refresh` once.
A catalog more than four pages behind still answers, partial, and says to run the refresh. The
API allows a key 5,000 requests an hour; after a `429` the search asks for no more details and is partial.

When the updates cannot be read (`v1-e07-t36`), because the API is slow, down, over its limit or answers
something unreadable, the search answers from the catalog as it is on disk. It gives the updates 4 of the
provider's 10 seconds (40% of `providers.timeout_seconds`). The answer is partial, and says once why, the
date the catalog is updated through and to run `debate-research crs refresh`, which waits longer. The
catalog's date does not move, so the next search asks for the same updates. After a `429` on the updates it
asks for no details, so only products whose details are already cached are returned. A refused key, another
`4xx` or a redirect is still an error. A query answers by 9 of its 10 seconds (90%): a detail not back by
then is left out and named, and the ones already read are kept.

Congress.gov takes over 10 seconds the first time it is asked for a report, and a quarter of a second soon
after, so a first search usually leaves new reports out. It says how many, and prints the command that reads
them ahead with its own words: `debate-research crs refresh --details "missile defense"`. That catches the
catalog up, says how many reports the words match (as a search matches them, of any date), then reads and
saves each one's detail, five at a time. It carries on past one that fails, ends with the counts read,
already held and failed, and exits 3 while any failed; run it again to pick those up. Words that match more
than 200 reports read nothing and ask for narrower ones. A saved detail is not asked for again by a search,
and CRS can revise a report without its list showing it, so **a search can show an older version of a report,
and link to its older PDF, until the command is run again for words that match it**.

**The feeds' thirty days** (`v1-e07-t28`). A publisher feed lists only its newest 2 to 4 days of
entries, so every entry a search reads from a configured feed is kept for thirty days on this machine, in
the data directory's `feed_history/` (one file per feed, at most 3,000 entries or 4 MiB each), and later
searches match their queries against those kept entries as well as the feed's current read, inside the
search's window. Google News items are matched by headline against the same kept entries (`v1-e07-t09`).
An entry is kept once, in the newest copy a feed served, and dropped thirty days after its date (an
undated one thirty days after a feed last served it). A feed that fails is still searched in what it
kept. The search's log line `rss: N feeds read, …, M entries from earlier reads searched` counts them.

A history only grows from the day it starts, so `debate-research feeds seed` fills it once. A feed whose
topic file names a `paging_parameter` (WordPress's `paged`) is read page by page, `?paged=2`, `3`, …,
until a page holds an entry over thirty days old, lists nothing, is refused (WordPress answers `404` past
its last page), repeats a page already read, or robots.txt disallows the next one; every other feed gives
its current read. The seed reads each site's robots.txt first and never asks for a page it disallows, sends one
request at a time, `http.per_host_interval_seconds` apart (2 seconds on dev), and fetches no article.
`--topic military-ai` seeds that file's feeds alone. It prints, per feed, the pages read, the entries read
and kept, how many days back the kept entries reach, and why it stopped, never an entry; `--json` gives
the same as `data.feeds`. [docs/runbooks/feed-history-seed.md](../../docs/runbooks/feed-history-seed.md)
is the operator's procedure.

**A politics DA's agenda item: `--agenda`** (`v1-e08-t23`). Each politics DA turns on its own agenda
item, and the coach counts a politics DA link card as relevant only when it ties the plan's mechanism
to the political fight over a specific bill. `--agenda "<bill>"` names the bill, as you would search it.
It fills the taxonomy's `{bill}`, as `--var bill=` does, and giving both exits `2`.
- **On a topic that pairs it,** the link search asks the pairing right after the seven reviewed link
  queries. Today that is `--topic policy-2026-27-nhi`, with the coach's `{query} costs political capital
  {bill}` on the resolution's words and each of the four mechanisms, for example `single payer costs
  political capital H.R. 1234 United States`.
- **A politics DA link search none of whose queries names an agenda item says so** below the table:
  `Link queries are generic: no agenda item. Name the bill with --agenda to pair it with the plan's
  mechanisms.` The JSON carries `"generic_links": true` in `expansion`.
- **Only an argument whose templates name `{bill}` takes an agenda item,** which today is only the
  politics DA. `--agenda` on any other argument exits `2`.
- **An agenda item with an unbalanced parenthesis, a lone double quote or an upper-case AND, OR or NOT**
  is asked of OpenAlex alone, five requests a page more (`v1-e08-t20`'s rule).
- **No topic preset names an agenda item:** it is always the debater's.

**A search of many queries, and the ranking.** BM25, the ranking's term-match feature, scores each result
against the distinct words of every query the search asked. Crossing a DA's link templates with the
topic's mechanisms (`v1-e08-t16`) adds no new word but one: the NHI politics link search's 37 queries
use the words of its earlier 12 plus `costs`. Each mechanism a topic adds brings its own words, and a
result that uses them anywhere scores for them, whatever its link. On `v1-e08-t14`'s labelled search
the providers' own order did better than the ranking. Until `v1-e08-t24` reworks how a many-query search
ranks, compare a result's `rank` with its `provider_order` in `--format json`.

```console
$ uv run debate-research search "midterm elections" --since 2026-09-14 --max-results 20
$ uv run debate-research search "national health insurance" --argument politics-da --need link --topic policy-2026-27-nhi
$ uv run debate-research search "de-extinction" --format json | jq '.data // .error.details | .results[] | [.rank, .title, .explanation]'
$ uv run debate-research search "national health insurance" --argument politics-da --need link --topic policy-2026-27-nhi --agenda "H.R. 1234"
$ uv run debate-research search "health insurance" --argument ptx --need uq --var bill=reconciliation --expand-llm
$ uv run debate-research search "marketplace enrollment" --topic policy-2026-27-nhi --since 2025-01-01
```

A person sees a table of rank, title, publisher or venue, date, source type, access and the ranking's
explanation, then the expansion's line and a footer with one line per provider: `openalex: ok, 12
results`, `rss: partial, 4 results: 1 of 6 feeds failed: …`, `openalex: timeout: no answer within 10s`.
An expanded search asks OpenAlex and the feeds every query at once, and a work can answer many of the
queries, so each of them counts the distinct works it returned: `openalex: ok, 3 results from 7
queries` is three works, however many of the seven queries each went to (`v1-e08-t19`). The JSON's
`providers` entries carry the same count in `results`; its `provider_calls` keep one entry per query and
provider, whose `results` counts the works attributed to that query, so they can add up to more.
`--format json` (or `--json`) prints one envelope whose search object carries, for each result, its
rank, score, eight features and their contributions, explanation, identifiers, the providers that found
it and its Article id and access status. Its `published_at` is the first instant of what is known, and
`date_precision` beside it says how much is: `day`, `month` or `year` (a Crossref work dated `2021`
alone reads `2021-01-01T00:00:00+00:00` and `year`), or null when the result is undated. Neither
surface prints a snippet or an abstract: search
returns sources, not cards, and access stays `UNKNOWN` until `fetch` or `cut` reads the page.
`--save PATH` writes the same search object to a file. `--expand-llm` also asks a model for up to three
extra queries, replayed from `<data dir>/search/model-cassettes/` unless `DEBATE_MODEL_MODE` is `live`
or `record`; it is off unless given, and a model that cannot be asked leaves a warning on stderr and the
template queries alone. Under the replay default a refused expansion's hint names live mode: see
[Real model calls](../../docs/guides/daily-digests.md#real-model-calls).

**Narrowing a search: start broad, then hone in on what the first page finds** (`v1-e08-t15`). Search
the topic in a word or two first. OpenAlex gives each work it returns a handful of keywords, short
phrases saying what the work is about, and the subjects several results on your page share are the
directions your broad search already found. Below the footer, search prints up to five of them, each
with the narrower search to run next:

```text
Narrow it: subjects OpenAlex gave 2 or more of these 20 results
  conservation ethics, on 5:  debate-research search 'de-extinction conservation ethics'
  animal welfare, on 4:  debate-research search 'de-extinction animal welfare'
```

Copy a line's command and paste it to run that search: it is your search with the subject's words added,
keeping your `--since`, `--until`, `--max-results`, `--topic` and `--providers`. Add `--save`,
`--format json` or `--auto-cut` yourself. You can narrow the same way with words of your own:
`debate-research search 'de-extinction mourning'`. The query is in single quotes, so it pastes as one
piece in zsh or bash. An apostrophe in it is written `'\''` (`'de-extinction nature'\''s value'`), and a
query with a character that would not paste as shown, such as a tab, gets no command, only its subject.

Which subjects you see:

* Each is on 2 or more of the results the table shows. One on a single result is left out.
* One on every result that has keywords is left out, because narrowing by it changes nothing.
* One whose words are all in your query already is left out, such as `extinction` on a
  `de-extinction` search.
* They are ordered by how many results carry each, then by the best rank among them, then by name.

No model is asked and no extra request is sent: the keywords come with the answer the search already
has. A narrower search costs what any search costs: one OpenAlex request per 100 results out of its
daily budget, one Crossref call, and a read of each feed. A search expanded with `--argument` and
`--need` prints none, because it asks the taxonomy's queries, not yours. Neither does a search with no
results, nor a page whose results share no keyword (only OpenAlex's results carry keywords). `--format
json` and `--save` carry the same suggestions as `narrowing`, each with its `subject`, `scheme`, `id`,
`results`, `best_rank`, `query` and `command`; the list is empty when there are none.

**Searching within a saved search** (`v1-e08-t27`). A search saved with `--save` can be narrowed
without asking any provider again:

```bash
debate-research search --within ~/Desktop/search-ld-de-extinction.json 'mourning'
```

It keeps the saved results whose title holds every word you type, or one of whose subjects does, in
their saved rank, and prints them as a search's table, with the file's date and how many of how many
were kept below it. Case does not matter, and a word matches a whole word: an apostrophe or a hyphen
splits one, so `mammoth's` is `mammoth` and `s`, and `extinct` does not match `extinction`. Since this
version each saved result carries its `subjects` (the OpenAlex keywords it came with, each with its
`name`, `scheme` and `id`, left out when it has none). A file saved before has none, so it is matched on
titles only, and the output says to run the search again with `--save` to match on subjects too.
The Date column shows a saved date as the search did, `2021` for a year known alone (`v1-e08-t12`); a
file saved before that shows such a date as its first day, `2021-01-01`. `--format json` gives a search's JSON with `within` added and no provider named as asked. Only
`--format` and `--json` go with `--within`; a new search's options exit 2. No abstract is saved or
matched.

| Exit | Means |
|---|---|
| `0` | Every provider asked answered in full, with results. One enabled without its key is named, not counted. |
| `1` | No provider was asked: each one selected is not configured, not enabled or without its key (`NO_PROVIDER_ENABLED`). The message names each on a line of its own, as the footer does, with its cure. The hint adds only what the lines leave out (`v1-e07-t24`): none when every provider is enabled and only lacks its key, as a keyless Semantic Scholar does, because its line names the key; where `providers.enabled` is, naming just the providers not enabled, when the others lack a key. Every one not enabled, or one off its topic: `Name enabled providers with --providers, or enable them in providers.enabled (config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED).` The JSON's `hint` is null when there is none. |
| `2` | A usage error: an unknown `--argument`, `--need`, `--topic` or `--var` (the valid ones are listed), `--since` after `--until`, a provider this build does not have, or `--agenda` for an argument that takes no agenda item or beside `--var bill=`; with `--within`, a file that is missing or is not a saved search (the message names the path and why), or a new search's option. Nothing is searched. |
| `3` | No provider answered (`SEARCH_FAILED`). |
| `6` | Partial (`SEARCH_PARTIAL`): results from the providers that answered, and the footer names each one that did not. The message counts and names only the providers that made the search partial, as `--auto-cut`'s report's `partial_providers` does (`1 of 2 providers did not answer in full: rss (error)`, `v1-e07-t24`); a provider left out of the status is in the footer and the JSON's `providers`, not in the message. |
| `7` | Every provider asked answered, and nothing matched (`NO_RESULTS`); with `--within`, no saved result holds the words. |

## `debate-research find`

`debate-research find "<sentence>" --topic <id>` (`v1-e08-t31`) is `search --auto-cut` from one sentence
saying what the card should prove. `ClaimReader` in `debate_core` sends the sentence, the topic's words
and the taxonomy's arguments for the topic's event to `search.claim` 1.0.0 (`prompts/search/claim.md`,
`high_volume`, locked and promoted like the others), and gets 2 to 4 search queries and, where one fits,
the argument and need as taxonomy ids. An answer that does not validate after one repair, a model that
cannot be asked, a call nobody recorded and a call the budget guard refuses all fall open to the
sentence alone as the one query, with no argument, and a warning. The reading is printed on stderr
before the search (`Argument:`, `Need:` or `none`, `Queries:`, and `Warning:` when it fell open).

The search is `search`'s, run by `debate_cli.search_run.run_search` and asking the reading's queries
(`SearchRequest.queries`); its stored query is the sentence. The cut is `search --auto-cut`'s
(`debate_cli.search_auto_cut.auto_cut`) with `--cards N` (3 unless given), `--output` (the sentence's
first six words, `.docx`, in the working directory, unless given), `--card-format` and `--max-cost`, and
every card is cut for the sentence itself: the research need is the sentence, with no argument, and the
bundle's block heading is the sentence. The inferred argument and need change nothing cut until
`v1-e09-t17` wires cutting by argument type. The report and the JSON's `data` carry `claim`: the
sentence, the queries, the argument and need, `fell_open`, the warning and the prompt. An unknown
`--topic` exits `2` before the model is asked.

**A result with ROBOTS_DISALLOWED has a line under the table** (`v1-e04-t12`) that says which of its three cases
it is. Later searches skip such a page, also when its site only could not be reached, and know the status
alone: their line says that it is not known which, and that `cut` with the page's link asks the site again.

**An article that can't be read takes no place** (`v1-e43-t13`). `find` and `search --auto-cut` go on in rank
order, past the results the search keeps and stores, until `--max-results` articles were read (20 for `find`).
They try at most twice as many, and past the first `--max-results` start none after 10 minutes. The report's
`articles` has the counts. `ReadingLimits` in `batch_cut_service.py` says which article takes a place; `daily
--auto-cut` and the web's cut give none, and try what they are given. The coach's account is
[`docs/guides/find-the-card.md`](../../docs/guides/find-the-card.md).

```console
$ uv run debate-research find "Autonomous weapons lower the threshold for war" --topic ld-2027-jan-feb-military-ai
$ uv run debate-research --json find "Drones make strikes cheaper" --topic ld-2027-jan-feb-military-ai --cards 1 --max-cost 0.5
```

| Exit | Means |
|---|---|
| `0` | `--cards` cards are VERIFIED. |
| `1`, `3`, `7` | The search gave nothing to cut, as for `search`; the details carry `claim`, and nothing is written. |
| `2` | A usage error: a blank sentence, an unknown `--topic` (the topics are listed) or `--card-format`, or `--cards` outside 1 to 50. Nothing is asked. |
| `8`, `9` | As for `search --auto-cut`. |

## `debate-research daily`

`debate-research daily <preset> --date YYYY-MM-DD` (`v1-e08-t07-daily-command`) writes one day's digest
of new research for a preset in `config/daily_presets.yaml`: `politics` (politics DA and midterms DA
uniqueness, from the politics feeds) and `nhi` (the NHI topic's spending, federalism and economy DA
uniqueness). `DigestService` in `debate_core` runs each of the preset's queries, expanded for each of
its argument/need pairs by the two-word digest templates of `config/daily_templates.yaml` (never the
taxonomy's, which `search` asks; a pair with none, such as each of `nhi`'s, asks the taxonomy's
templates as before and the digest says so; `v1-e08-t25`), through `search`'s federated search for the window: with `--date`, whole UTC
days ending with it (`--window 1d` to `31d`); with no `--date`, the `--window` days of 24 hours before
the run, dated by the run's date in `daily.time_zone`, America/Chicago in the committed profiles
(`v1-e08-t25`; the coach's account is [`docs/guides/daily-digests.md`](../../docs/guides/daily-digests.md)).
An unknown zone name stops every command at startup, naming `daily.time_zone`. The feed and Google News providers are built
for the preset's own feed topics, so a politics digest never reads the health-insurance feeds. A
preset is added by adding it to the file: every preset there is checked when `daily` runs, and an
unknown preset exits `2` listing the presets.

The digest is `digests/<preset>-<date>.md` (`--format json` writes `.json` and prints it; `--digest-dir`
names another directory): each new result under its argument and need, with its title, publisher,
date, the ranking's explanation and its URL, then `search`'s provider footer. A feed topic with a feed
still `awaiting_coach_review` is read, and the digest says so. Results a digest of the same preset
listed on another date are left out; running a date again lists its own again. What each preset has
listed is kept by canonical URL and DOI in `<data dir>/daily/seen/<preset>.json`, written only after
the digest file is, so a run that fails marks nothing seen. `--auto-cut N` then cuts the new results
as `search --auto-cut` does, each group's top result first and each card cut for its own argument and
need, into `<preset>-<date>.docx` beside the digest, with its manifest and its report,
`<preset>-<date>.manifest.json` and `<preset>-<date>.report.json` (`v1-e08-t18`): one report per
preset and date, so the next day's run does not replace it. `search --auto-cut` names its report
after `--output` the same way, `<name>.report.json`.

A preset's providers are configuration, so they count as the profile's enabled ones do (`v1-e07-t15`):
`nhi` on a machine without the api.data.gov key names GovInfo with its cure in the footer, and the
digest is complete if the others answered. So does a preset provider the profile does not enable at
all (`v1-e07-t23`): the footer names it `not configured: not counted as partial: not enabled in
settings (providers.enabled); enable it in providers.enabled`. With `--auto-cut`, the report's
`partial_providers` names only the providers that made the digest partial; the ones left out of its
status are still in the JSON's `providers`, with their reasons.

```console
$ uv run debate-research daily politics --date 2026-09-17
$ uv run debate-research daily nhi --window 3d --format json | jq '.data // .error.details | .groups[] | [.heading, (.results | length)]'
```

| Exit | Means |
|---|---|
| `0` | Every provider asked answered; the digest is written, with new results or none. One enabled without its key is named, not counted. |
| `1` | None of the preset's providers was asked, each one not enabled or without its key (`NO_PROVIDER_ENABLED`); the message names each with its cure, and nothing is written. The hint says where to enable the ones not enabled, naming them when the others lack only a key, and is null when every one lacks only a key (`v1-e07-t24`). |
| `2` | A usage error: an unknown preset (the presets are listed) or a `--window` that is not `1d` to `31d`. |
| `3` | No provider answered (`SEARCH_FAILED`); nothing is written and nothing is marked listed. |
| `6` | Partial (`SEARCH_PARTIAL`): the digest is written, and the footer names each provider that did not answer. The message counts and names only the providers in `partial_providers` (`v1-e07-t24`). |
| `8`, `9` | With `--auto-cut`, as for `search --auto-cut`. |
