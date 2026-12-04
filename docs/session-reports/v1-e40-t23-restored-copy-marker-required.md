# Session report: v1-e40-t23-restored-copy-marker-required

| | |
|---|---|
| Task | `v1-e40-t23-restored-copy-marker-required` — The leftover search drops its pre-marker list, and a report over a restored copy requires the marker |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t23-restored-copy-marker-required.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t23-restored-copy-marker-required.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t23-restored-copy-marker-required` |
| Session status | COMPLETE |

## Summary

`landscape report --restored-copy <dir>` now refuses a directory that has no
`debate-research-restored-copy.json` at its root:

* code `RESTORED_COPY_UNMARKED`, exit `2`;
* a hint that names `caselist restore-run-state --into <copy> --with-sources` and the landscape runbook.

The refusal runs before the report's service is built. So the copy is not read, no bucket call is
made and the run lock is not taken. A marked copy is accepted as before, through `HandReport` in
bucket mode and through the local path in local mode.

The "restored before the marker" search is removed from the annual purge's step 1 and the landscape
runbook's step 5. It is also removed from a third runbook that ran it, the cutover runbook's step 8.
`test_restored_copy_search.py` now expects one list. The purge still tells the operator to report
any other directory that holds `debate.sqlite3`.

What to look at first:

* **The cutover runbook is a third runbook.** The spec names two (Deviations, item 1).
* **`tests/smoke/test_landscape_smoke.py` is outside `constraints.packages`.** Its dry-run copy had no
  marker, so it had to change (Deviations, item 2).
* **The affected set is not run here.** It was 380 of 796 test files, over the two-minute line, so the
  PR's `ci` check runs it (agreement 10).

## The starting condition: the operator's passes (counts only)

| Date | Build | What ran | Printed |
|---|---|---|---|
| 2026-10-31 | `v1.1.0-dev.200` | The landscape runbook's step 5, both searches (the spec's PM record of 2026-11-01) | `restored copies: 0`, `restored before the marker: 0` |
| 2026-12-03 | `v1.1.0-dev.445` | The landscape runbook's step 5 after the hsld26 LD publish, which removed the copy | `restored copies: 0`, `restored before the marker: 0` |
| 2026-12-03 | `v1.1.0-dev.445` | The hspolicy26 pass the same day | ended with no restored copy left |

The PM's context of 2026-12-03 reports both passes. This session ran neither.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `restored-copy-marker-required` (Marker required) | Done | Red at `c4c5d64` (skeleton that refuses nothing), green at `1c125d3`, test order tightened at `bed647e` |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the operator's pass printing `restored before the marker: 0` is recorded; the second list is gone from both runbooks and their test; a `--restored-copy` with no marker is refused with its code and hint and a marked copy is accepted, by tests shown failing first | PASS | Passes recorded [above](#the-starting-condition-the-operators-passes-counts-only). Red at `c4c5d64`: `28 failed, 46 passed` ([Red run](#red-run)). Green: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_landscape_restored_copy.py tests/docs/test_restored_copy_search.py packages/debate_cli/tests/test_landscape_command.py` → `191 passed in 22.78s`; the smoke and neighbouring files → `206 passed in 38.77s`. 14 planted breaks, 14 caught ([Planted breaks](#planted-breaks)) |
| Node `restored-copy-marker-required`: Marker required tests pass (`uv run pytest packages/debate_core/tests -k restore`) | PASS | Run at `1c125d3` as `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests -k restore -q` → `147 passed in 54.42s` |

## Red run

The tests were committed with a skeleton (`c4c5d64`). In it, `unmarked_copy_refusal` exists and the
command calls it, but it refuses nothing. The three runbooks still had the second search.

```
.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -q --tb=line packages/debate_core/tests/application/test_landscape_restored_copy.py tests/docs/test_restored_copy_search.py packages/debate_cli/tests/test_landscape_command.py -k "copy or marker or restored"
28 failed, 46 passed in 10.43s
```

| Reason | Count |
|---|---|
| `one search, by the marker: no second list`: the runbook block still holds two search lines. Three tests × three runbooks × bash and zsh | 18 |
| `'restored before the marker' not in …`: each runbook still names the second list | 3 |
| `assert None is not None`: the core check refuses nothing (no marker; a marker one level down; a directory named as the marker; the no-path test) | 4 |
| The command accepts an unmarked copy. Local dry run: exit `0`. Bucket publish: exit `70`, because the test's trap fired when the report's service was built | 2 |
| `a marked copy is accepted where the same copy unmarked is refused`: the unmarked run exited `0` | 1 |

`test_the_purge_still_asks_for_any_other_directory_holding_a_database_to_be_reported` passed at red,
as it should: it guards an instruction that already exists. Planted break 14 shows that it fails
without that instruction.

## Planted breaks

Each break was applied to the worktree by a script and run against the tests that cover it, with a
new empty `HYPOTHESIS_STORAGE_DIRECTORY` (agreement 8; none of these tests uses Hypothesis). The file
was then restored with `git checkout HEAD --`, and `git status --porcelain` was empty after each
batch. Every catch is an assertion failure. None is a collection or import error.

| Break | Caught | By |
|---|---|---|
| 1. The refusal removed from the command (the PM's first) | Yes, 4 failed | the CLI refusal test (both modes), marked-against-unmarked, the smoke refusal check |
| 2. The refusal moved after the run that reads the copy (the PM's second) | Yes, 3 failed | the CLI test fails at `refused before the copy or the bucket is read`. The smoke check, which has no trap, fails at `assert not (world.data_dir / "landscape").exists()`: the dry run read the copy and wrote the text caches |
| 3. The refusal moved after the report's service is built, before the run | Yes, 2 failed | the CLI test, both modes, at `refused before the copy or the bucket is read` |
| 4. The core check refuses nothing | Yes, 8 failed | the four core tests, the CLI tests and the smoke check |
| 5. `exists()` for `is_file()` | Yes, 1 failed | `a directory named as the marker` |
| 6. The marker looked for anywhere below the copy, not at its root | Yes, 1 failed | `one level down` |
| 7. The reason names the copy's path | Yes, 4 failed | the core no-path test, the CLI test (`str(tmp_path) not in result.output`), the smoke check |
| 8. The hint drops the restore command | Yes, 3 failed | the CLI test (both modes) and the smoke check |
| 9. The code is `RESTORED_COPY_REFUSED` | Yes, 3 failed | the same |
| 10. Exit `1` instead of `2` | Yes, 4 failed | the same, and marked-against-unmarked |
| 11. The second search left in the purge's step 1 (the PM's third) | Yes, 8 failed | the search runs (bash, zsh), the purge-block-is-only-the-search test, the no-second-list test |
| 12. The second search left in the landscape runbook's step 5 | Yes, 8 failed | the same, for that runbook |
| 13. The second search left in the cutover runbook's step 8 | Yes, 8 failed | the same, for that runbook |
| 14. The purge drops its instruction on another `debate.sqlite3` directory | Yes, 1 failed | `the purge still asks for any other directory holding a database to be reported` |

The first version of the CLI test asserted the exit code before `built == []`. Under breaks 2 and 3
it therefore failed on the exit code (70, the trap's `AssertionError` reported as an internal error),
not on the line that says why. `bed647e` moves `built == []` first, and the re-run fails on it.

## Files changed

- **`packages/debate_core/src/debate_core/application/landscape_restored_copy.py`**:
  `unmarked_copy_refusal(copy)` returns a reason unless the marker is a file at the copy's root. It
  reads nothing of the copy, not even the marker's contents. The module docstring lists it.
- **`packages/debate_core/src/debate_core/application/caselist/restored_copy_marker.py`** (new): holds
  `RESTORED_COPY_MARKER`, and imports nothing. `run_state_restore.py` imports it from here and keeps
  exporting it.
- **`packages/debate_core/src/debate_core/application/caselist/run_state_restore.py`**: the constant
  moved to the new module; nothing else changed.
- **`packages/debate_cli/src/debate_cli/commands/landscape.py`**: `_copy_refusal` adds
  `RESTORED_COPY_UNMARKED` after `RESTORED_COPY_REFUSED`. The `--restored-copy` help and the
  command's help text name the refusal.
- **`packages/debate_core/tests/application/test_landscape_restored_copy.py`**: five tests of the
  marker check.
- **`packages/debate_cli/tests/test_landscape_command.py`**: `_restored_copy` writes the marker by
  default, as the restore writes it. Two tests whose copies were built by hand get the marker. Two new
  tests: the refusal before the copy is read, in local and bucket mode; and the same copy refused
  unmarked, then accepted marked.
- **`tests/smoke/test_landscape_smoke.py`**: a `restored_copy()` helper that writes the marker, used by
  the existing dry-run check, and a new smoke check of the refusal.
- **`tests/docs/test_restored_copy_search.py`**: one list. A directory holding `debate.sqlite3` and no
  marker is never listed, at any depth. No runbook keeps the second list, and the purge still asks for
  another `debate.sqlite3` directory to be reported.
- **`docs/runbooks/annual-purge.md`**: step 1 has one search and states what it does not list. Step 9's
  success line has one count. Step 10's row is "Restored copies". Item 6 of "What has no command yet"
  is rewritten.
- **`docs/runbooks/landscape-report-from-the-cloud-run.md`**: step 5 has one search, and its paragraph
  naming the hspolicy26 copy is removed. "What refuses what" names `RESTORED_COPY_UNMARKED`.
- **`docs/runbooks/caselist-cutover.md`**: step 8 has one search and one count.

## Deviations from the spec

1. **A third runbook.** The spec and the PM's context name two runbooks, but `caselist-cutover.md`'s
   step 8 (`v1-e40-t16`) ran the same two searches. `test_restored_copy_search.py` requires its search
   to equal the purge's. I removed the second search there too, because leaving it would have meant
   breaking that test or keeping a list the operator's passes had already shown empty. The file is under
   `docs/runbooks`, inside `constraints.packages`. Planted break 13 covers it.
2. **`tests/smoke/test_landscape_smoke.py` is outside `constraints.packages`.** Its check of a report
   over a restored copy used a copy with no marker. Requiring the marker would have failed it, so it now
   writes the marker. I added one smoke check of the refusal, as agreement 5 asks for a changed
   user-facing surface. No other file outside the listed packages changed.
3. **A new module under `debate_core.application.caselist`.** `landscape_restored_copy` cannot import
   `run_state_restore` without a cycle: `caselist_sync` imports the first, and `run_state` imports
   `caselist_sync`. The marker's name moved to a leaf module. `debate_core.application` is in the
   packages list; I note this only because it touches the module `v1-e40-t21` built.

## Decisions and assumptions

1. **The code is `RESTORED_COPY_UNMARKED`, exit `2` (`ExitCode.USAGE_ERROR`).** It is a code of its own,
   not a fourth reason under `RESTORED_COPY_REFUSED`, for two reasons. The cure differs: that code means
   "you named the wrong directory", and this one means "restore the copy again". And a runbook can tell
   the operator which applies. Exit `2` is what the command already uses for a refused `--restored-copy`.
   The name follows the existing `RESTORED_COPY_…` and `RUN_STATE_…` pattern.
2. **Order of the refusals.** The existing `RESTORED_COPY_REFUSED` checks come first: the data directory,
   inside or holding it, inside a checkout, not a directory. So a path that is no directory is still
   refused as before, and the dev and prod data directories, which never hold a marker, keep their own
   message. `PUBLISH_NEEDS_A_RESTORED_COPY` applies only without a copy, so it does not interact.
3. **What counts as marked.** A regular file named `debate-research-restored-copy.json` at the copy's
   root, after resolving the copy's path, so a symbolic link to a marked copy is accepted. A directory
   by that name is not a marker, nor is a marker one level down. This matches the runbooks' search
   (`-type f`). The contents are not read or checked against the environment; the spec asks only for
   the marker's presence (Follow-up work, item 2).
4. **What the refusal says.** The message is ``--restored-copy names no restored copy: it holds no
   debate-research-restored-copy.json at its root, which every copy `caselist restore-run-state` makes
   holds``. The details are `{"environment": …}`. It names no path at all, not even the one the operator
   typed. The tests plant a tournament name in the copy and assert that the output holds no fictional
   school, team code, tournament or path.
5. **"Before any read of the copy" is tested by a trap.** The CLI test replaces
   `ServiceContainer.landscape_hand_report` with a function that records its call and raises. Building
   that service is what wires the copy's stores and, in bucket mode, the bucket. The test asserts that
   it was never built, that the bucket's keys did not change, that the lock was never taken, and that
   nothing was written in the data directory or the copy. The smoke check has no trap and checks
   instead that a dry run wrote no text cache.
6. **The purge's instruction on another `debate.sqlite3`.** The search no longer lists such a
   directory, so step 1's prose now says it outright. Any directory you know of, outside the two data
   directories, that holds `debate.sqlite3` (a scratch store left by a `DEBATE_STORAGE__DATA_DIR`
   override, say): stop and tell the PM its last path part only. This is the caution from `v1-e40-t21`'s
   report. Item 6 of "What has no command yet" records that neither kind of directory is searched for
   now.
7. **Step 10's row.** It said "Data directories besides dev's and prod's", which was the pre-`v1-e40-t21`
   count. It now says "Restored copies", the count step 1 prints.
8. **The commands that take a restored copy** (the PM's question). Only `landscape report` takes one
   by flag (`--restored-copy`). Its dry runs (`--dry-run`, `--publish --dry-run`) use the same option,
   so the same refusal reaches them; the tests' local case is a dry run. The others take a copy as a data
   directory, through `DEBATE_STORAGE__DATA_DIR` or a path option, and the spec's wording does not reach
   them:
   - `caselist parse` (landscape runbook step 2; cutover runbook) and `caselist parse --publish-only`
     (cutover);
   - `caselist publish` (cutover; evidence-search runbook) and `caselist import` (evidence-search);
   - `tub index build` with `--out` inside the copy, and `tub index publish --index` from there
     (cutover; evidence-search);
   - `landscape review`, `landscape evaluate` and `apply-decisions` take no copy today.
     `v1-e40-t19`'s report proposes pointing `apply-decisions --data-dir` at a restored copy;
   - `scripts/assign_landscape_affs.py`, `scripts/classify_landscape_positions.py`,
     `scripts/compare_local_classifier.py` and `scripts/compare_card_clusters.py` take `--data-dir`.
     No runbook calls them with a copy.

   They are named under Follow-up work, not changed.

## Checks run before the report

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py` (list only) | `380 of 796 test files (47.7%) chosen in 27.7 s from 13 changed files`. That is about half of a selection that takes about six minutes, over the two-minute line, so under agreement 10 it is left to the PR's `ci` check, which runs the same set. No hand-off |
| Instead, within two minutes: the always-run list (`tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`) and `tests/docs`, `-m "not slow and not live"` | `625 passed in 42.85s` |
| Then `test_landscape_command.py`, both smoke files, the core landscape-copy, marker, either-data-directory, run-state-sources and landscape-stage tests, and `bucket_mode/test_restore_run_state.py` | `385 passed in 44.62s` |
| A first try with all of those and the whole `bucket_mode/` directory, at a load average of 17 | stopped by `hard_stop.py` at 115 s. Split as above; `bucket_mode/`'s other 21 test files (none changed) are left to `ci` |
| `uv run ruff format --check .` | `2203 files already formatted` |
| `uv run ruff check .` | `All checks passed!` |
| `uv run pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/check_thin_handlers.py` | `OK: 76 CLI command and API route handlers within 25 statements` |
| `uv run scripts/check_command_blocks.py` | `OK: no '#' comments in 751 shell code blocks in 266 Markdown files` |
| `uv run scripts/check_links.py` | `OK: 4115 relative links and anchors in 699 Markdown files` |
| `uv run scripts/validate_specs.py` (after the phase change) | `OK: 694 files, 41 epics, 631 tasks, 22 releases`; no warning names this task |

## Operator follow-ups

None. The affected set runs in the PR's `ci` check.

## Follow-up work

1. **The other commands that take a copy** (Decisions, item 8). `caselist parse`, `caselist publish`,
   `caselist parse --publish-only` and `tub index build`/`publish` take a restored copy as
   `DEBATE_STORAGE__DATA_DIR`, and nothing checks that it holds the marker. The cutover runbook's prod
   publish is the case that matters: there, a copy restored by an older build, or a stray store, would
   be published to prod. A guard would have to tell a copy apart from the data directory, which never
   holds a marker. It belongs to E40, after the PM rules whether a data-directory override that is
   neither the dev nor the prod directory must hold the marker.
2. **The marker's environment is not checked.** A copy restored in prod (`"environment": "prod"`)
   passes a dev report's check. `v1-e40-t24` refuses either data directory as a restore target, but
   nothing compares a copy's origin with the report's environment. Whether it should is the PM's call
   (E40).
3. **Older session reports still show the second list** (`v1-e40-t21`, `v1-e40-t19`, `v1-e32-t51`).
   They are history and were not edited.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. ac1 and the node pass, and the Goal is `Succeeded`.

* **The starting condition is recorded as the PM gave it.** Three passes, counts only, and the
  session says it ran none of them.
* **The refusal is built as asked.**
  * `RESTORED_COPY_UNMARKED`, exit 2, with a hint naming `caselist restore-run-state`.
  * It is checked after the existing `RESTORED_COPY_REFUSED` checks, and before the report's service
    is built. So the copy is not read, the bucket is not called, and the lock is not taken. The trap
    test proves this in both modes.
  * The message names no path, not even the one the operator typed. That is stricter than asked, and
    welcome.
  * A symbolic link to a marked copy is accepted. A directory named as the marker, or a marker one
    level down, is not.
* **Decision 1 is accepted.** A code of its own is right, because the cure differs from
  `RESTORED_COPY_REFUSED`'s. Decisions 2 to 8 are accepted.
* **The evidence.**
  * Red: 28 failed, every one at an assertion. The one test that passed red is explained, and planted
    break 14 earns it.
  * 14 planted breaks were all caught, the PM's three among them.
  * Reordering the trap assertion so the test fails on the line that says why is the right kind of
    care.
* **The deviations are accepted.**
  * The cutover runbook's step 8 ran the same second search, and its test ties it to the purge's.
    Removing it there too is right, and it sits inside `docs/runbooks`.
  * `tests/smoke` had to change, because its copy had no marker. The PM adds `tests/smoke` to the
    packages in the next batch.
  * The leaf module breaks an import cycle, inside `debate_core.application`.
* **The PM checked the diff.** Only `tests/smoke/test_landscape_smoke.py` sits outside the packages.
* **Follow-ups, to the PM:**
  * **(1) A data-directory override pointed at an unmarked store,** above all the cutover runbook's
    prod publish. This is an E40 question the PM rules on, and goes on the V1.x list for now. The
    cutover is a one-time, runbook-guarded step that has already happened.
  * **(2) The marker's environment against the report's.** V1.x.
  * **(3) Older reports stay as history.**
* **The checks.** The affected set (380 files) is left to the pull request's `ci` (agreement 10).
  **Merge on a green `ci`.**

`scripts/task pr`
