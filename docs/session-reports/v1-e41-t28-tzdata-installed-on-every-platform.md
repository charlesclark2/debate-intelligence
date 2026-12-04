# Session report: v1-e41-t28-tzdata-installed-on-every-platform

| | |
|---|---|
| Task | `v1-e41-t28-tzdata-installed-on-every-platform` — The IANA time zone database ships with the build on every platform, not only Windows |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t28-tzdata-installed-on-every-platform.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t28-tzdata-installed-on-every-platform.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t28-tzdata-installed-on-every-platform` |
| Session status | COMPLETE |

## Summary

debate_core now declares `tzdata>=2026.5` with no platform marker, so America/Chicago resolves from
the package wherever the build installs, whether or not the machine or image has a system time zone
database. Before, the lock carried tzdata only on Windows, through tzlocal's marker.

- **Licence and version.** tzdata is licensed **Apache-2.0**: its wheel's `License:` field, and
  `LICENSE` plus `licenses/LICENSE_APACHE` inside the wheel. The IANA files it ships say of
  themselves "This file is in the public domain." The lock pins **tzdata 2026.5**, the version it
  already held for Windows.
- **The test.** A new test file shows America/Chicago resolving with `zoneinfo.reset_tzpath([])`.
  It was run and seen failing before the dependency existed.
- **How the test avoids the system database.** It asks with `ZoneInfo.no_cache`, so a zone an
  earlier test loaded from the system cannot answer. A control test blocks the `tzdata` modules and
  expects no zone. A broken copy that left the search path in place turned that control red.
- **The lock.** `uv lock --offline` could not resolve, because uv's cache on the Mac holds no index
  data. The operator ran `uv lock`, and the lock diff is the two expected lines and nothing else.
- **Tests left to CI.** `uv.lock` and a `pyproject.toml` changed, so the affected set is the whole
  selection. Per agreement 10 and the PM's brief, that run is the pull request's CI. I ran the
  always-run list and every test that reads `uv.lock` or a `pyproject.toml`: 647 passed.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `tzdata-installed-on-every-platform` (Time zones everywhere) | Done | Test written and shown red first; dependency added; lock taken from the operator's `uv lock`; tests green. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| Goal ac1: "debate_core depends on tzdata on every platform, and America/Chicago resolves with zoneinfo's system path emptied, by a test shown failing first." | PASS | **Red** (commit `c74fcb5`, before the dependency): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/test_tzdata_dependency.py -n 0 -p no:cacheprovider -q --tb=line` → `2 failed, 2 passed`. The resolution test failed with `ZoneInfoNotFoundError: 'No time zone found with key America/Chicago'`, raised while handling `ModuleNotFoundError: No module named 'tzdata'`. The lock test failed with `assert {'name': 'tzdata'} in [{'name': 'idna'}, …]`. The control and the restore test passed. **Green** (after the dependency, the operator's `uv lock` and `uv sync --all-packages`): the same command → `4 passed in 0.12s`. The lock's `debate-core` entry has `{ name = "tzdata" }` in `dependencies` and `{ name = "tzdata", specifier = ">=2026.5" }` in `requires-dist`, with no marker. |
| Node criterion "Time zones everywhere tests pass": `uv run pytest packages/debate_core/tests -k "tzdata or time_zone"` | PASS | Run as `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests -k "tzdata or time_zone" -p no:cacheprovider -q` → `13 passed in 22.31s`: the 4 new tests and the 9 existing `daily.time_zone` settings tests. |

### Showing the tests cannot pass from the system database

Mutant: in `_system_time_zone_path_emptied`, `zoneinfo.reset_tzpath([])` replaced with `pass`, so
the system path stays in place. The run used the committed test file with only that line changed,
and the file was restored with `git checkout HEAD --` afterwards. Result: `3 failed, 1 passed`.

- The control, `test_without_tzdata_america_chicago_does_not_resolve_with_the_path_emptied`, failed:
  with `tzdata` blocked, the Mac's system database resolved the zone.
- The resolution test failed at `assert zoneinfo.TZPATH == ()`.

So the resolution test only passes when the search path is empty and `tzdata` is reachable.

### Checks before the report

| Check | Result |
|---|---|
| `uv run ruff format --check packages/debate_core/tests/test_tzdata_dependency.py` | `1 file already formatted` (after the fix commit, `ruff format` left it unchanged) |
| `uv run ruff check packages/debate_core` | First run: one `SIM300` (a reversed comparison) in the new test, fixed in `c560d3d`. Then `All checks passed!` |
| `uv run pyright` (whole project, as CI runs it) | First run: one `reportDeprecated` (an `Iterator` return type on a `@contextmanager`), fixed in `c560d3d` with `Generator[None]`. Then `0 errors, 0 warnings, 0 informations` |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/validate_specs.py` | `OK: 697 files, 41 epics, 634 tasks, 22 releases` |
| `uv run scripts/affected_tests.py --run --slow` | `The whole selection is affected: packages/debate_core/pyproject.toml is shared test ground. CI runs it on the pull request; a session does not (working agreement 10).` Nothing run. |
| Always-run list plus every test that reads `uv.lock` or a `pyproject.toml` (list below), `-m "not slow and not live"`, under `scripts/hard_stop.py 115` | `647 passed in 59.61s` |

The tests in that last run:

- The always-run list: `tests/architecture`, `tests/specs`, and these in `packages/debate_cli/tests`:
  `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`.
- `packages/debate_api/tests/test_landscape_image.py` and `packages/debate_cli/tests/test_installation.py`.
- In `packages/debate_core/tests`: `evidence/test_normalization.py`,
  `integrations/bedrock/test_aws_extra.py`,
  `integrations/local/test_search_index_reader_sqlite_features.py`,
  `integrations/local/test_search_index_sqlite_features.py` and `test_tzdata_dependency.py`.
- In `tests/scripts`: `test_caselist_run_deploy.py`, `test_install_channel.py`, `test_tub_deploy.py`
  and `test_wheel_contents.py`.

The new test file holds no slow tests.

## Files changed

- `packages/debate_core/pyproject.toml`: `tzdata>=2026.5` in `dependencies`, with a comment on why,
  its licence and the floor.
- `uv.lock`: from the operator's `uv lock`. tzdata is added to `debate-core`'s `dependencies` and
  `requires-dist` (two lines). No version changed (`Resolved 151 packages`).
- `packages/debate_core/tests/test_tzdata_dependency.py` (new). It has four tests:
  - America/Chicago resolves with the system path emptied, uncached, with its winter and summer
    offsets.
  - The control: with `tzdata` blocked and the path emptied, nothing resolves.
  - The search path is restored after the test empties it.
  - The lock gives `debate-core` tzdata with no marker.
- `plan_specs/v1/e41-delivery-tooling-upkeep/t28-tzdata-installed-on-every-platform.yaml`: Goal
  phase set to `Succeeded` (`scripts/task_helper.py set-phase`).
- This report.

## Deviations from the spec

None. The lock needed the network, which the spec allows: "If uv lock needs the network, the
operator runs it and the pull request takes the result."

## Decisions and assumptions

- **`ZoneInfo.no_cache`, not `ZoneInfo(...)`.** zoneinfo caches each zone it has loaded by key. In
  an xdist worker where an earlier test (settings, budget, prune) loaded America/Chicago from the
  system, `ZoneInfo("America/Chicago")` would return that cached zone with the path emptied, and
  the test would pass without tzdata. `no_cache` reads the zone again and leaves the shared cache
  alone. Clearing the cache would have been the other way, but zoneinfo compares zones by identity,
  so clearing it could break other tests' comparisons.
- **The control blocks three modules**: `tzdata`, `tzdata.zoneinfo` and `tzdata.zoneinfo.America`.
  zoneinfo imports `tzdata.zoneinfo.America` to read the zone. Once an earlier test has imported
  it, blocking only `tzdata` would not stop it from answering.
- **The search path is restored to its previous value**, `zoneinfo.TZPATH` saved before the test,
  rather than reset to the default with `reset_tzpath()`. That way a process that set
  `PYTHONTZPATH` gets its own path back.
- **The floor `>=2026.5`** is the version the lock already held, so a pip install never gets time
  zone rules older than the ones tested. America/Chicago's rules have not changed since 2007, so
  any recent floor would resolve it.
- **No version pin in the lock test.** It checks that tzdata is declared without a marker, not
  which version is locked, so a future `uv lock --upgrade` does not break it. The version is
  recorded here instead.

## Operator follow-ups

Already run during the session: the lock. `uv lock --offline` stopped with "fastapi was not found
in the cache", because uv's cache on the Mac held no package index data. The operator ran this in
the task worktree:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e41-t28-tzdata-installed-on-every-platform
uv lock
uv sync --all-packages
git diff uv.lock
```

Result: `Resolved 151 packages in 3.00s`, and `+ tzdata==2026.5` in the venv. The lock diff was the
two lines above. The session committed it as `bbd2bab`.

No other follow-ups. The whole selection that `uv.lock` makes affected is left to the pull request's
`ci` check, per the PM's brief, with no hand-off.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-04

**Notes:**

Accepted. ac1 passes, and the Goal is `Succeeded`.

* **The PM checked the diff.**
  * Five files, all inside the packages.
  * `pyproject.toml` gains `tzdata>=2026.5` with no marker, and a comment that names why and the
    licence (Apache-2.0; the IANA data is public domain).
  * The `uv.lock` diff is exactly the two lines, in `dependencies` and `requires-dist`, and no
    version moved (151 resolved). The operator ran `uv lock` in the worktree, as the spec allows.
* **The test cannot pass from the system database, and the session proved it.**
  * Red before the dependency: `ZoneInfoNotFoundError`, raised while handling `ModuleNotFoundError: tzdata`.
  * `ZoneInfo.no_cache` keeps an earlier test's cached zone from answering.
  * The control blocks all three `tzdata` modules.
  * A copy that left the path in place turned 3 tests red.
  * The path is restored to its previous value, so `PYTHONTZPATH` survives.
* **The decisions are accepted:** `no_cache` rather than clearing the cache; the floor at the version
  already locked; no version pin in the lock test.
* **The affected set is the whole selection, and it runs in the pull request's `ci` (agreement 10).**
  The always-run list and every test that reads `uv.lock` or a `pyproject.toml` (wheel contents, the
  install channel, the tub and caselist deploys, the landscape image) passed: 647. pyright, ruff and
  the import contracts are clean.
* **For the record:** the cloud images and the pilot function now carry tzdata whether or not their
  base has `/usr/share/zoneinfo`. It is data only, with no code that runs.

scripts/task pr
