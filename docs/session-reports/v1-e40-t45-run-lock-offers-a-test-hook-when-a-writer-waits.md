# Session report: v1-e40-t45-run-lock-offers-a-test-hook-when-a-writer-waits

| | |
|---|---|
| Task | `v1-e40-t45-run-lock-offers-a-test-hook-when-a-writer-waits` — The run lock tells a test when a writer starts waiting, so the shared-renewal test is not a thread race |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t45-run-lock-offers-a-test-hook-when-a-writer-waits.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t45-run-lock-offers-a-test-hook-when-a-writer-waits.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t45-run-lock-offers-a-test-hook-when-a-writer-waits` |
| Session status | COMPLETE |

## Summary

`BucketRunLock` takes a new keyword argument, `on_writer_waiting`. The lock calls it under its own
condition each time a `renew()` is about to wait on a renewal already in flight. By the first call,
that `renew()` has fixed which renewal it needs. The default is a module-level no-op, and
`debate_cli`'s container does not pass the argument, so production renews, waits and orders exactly
as before; the only added work is one call to an empty function before each wait.
`test_writers_waiting_together_share_one_renewal` now runs twice, with writers started at once and
with writers started 50 ms late. In both cases it counts waiters through the hook and opens the gate
on the in-flight renewal only when all five wait. The late case failed 50 of 50 runs before the hook
(`assert 6 == 2`). On the hook, both cases passed 600 of 600 runs in one process and 1,500 of 1,500
under 8 xdist workers. The single-writer fencing test used to wait a fixed 0.2 s and assume the
writer had asked by then; it now waits on the same hook. That is the same seam, so it is fixed here
(see Decisions). The PM may want to look first at the mutation results below: one removal of a
once-only flag came out of them.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `run-lock-offers-a-test-hook-when-a-write` (Run lock hook) | Done | Red commit `6184d59` (late writers fail 50/50), hook `5daf046`, flag removed after mutation `db5d398`, message fix `4dfac4f` |

## Acceptance criteria

All test runs are bounded by `.venv/bin/python scripts/hard_stop.py 115 ...`. Repeats use a
scratch plugin that parametrizes every collected test `REPEAT_N` times, loaded with
`PYTHONPATH=<scratch plugin dir> REPEAT_N=N ... -p repeat_n` (pytest dedupes repeated node ids,
so `--count` is not available without pytest-repeat). The plugin is not committed. Load averages
are from `uptime` immediately before each run.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the shared-renewal test releases its writers on the lock's hook and gives one answer with writers started late, by a test shown failing first | PASS | **Red**, commit `6184d59` (late start added, gate still opened as the writers start, no hook), `REPEAT_N=50 ... -n 0 test_caselist_sync_run_lock.py::test_writers_waiting_together_share_one_renewal`, load 18.7 → `50 failed, 50 passed`: every `writers_started_late` run failed `assert 6 == 2`, every `writers_at_once` run passed. **Green**, final code, the shared-renewal test (both cases) and the single-writer fencing test: `REPEAT_N=200 -n 0`, load 6.5 → `600 passed in 12.50s`; `REPEAT_N=500 -n 8`, load 6.5 → `1500 passed in 6.16s`. Red against a skeleton that accepts the hook and never calls it: `REPEAT_N=3` → `9 failed`, each at `0 of five writers waited on the renewal in flight` or `the writer never waited on the renewal in flight` |
| Node: Run lock hook tests pass (`uv run pytest packages/debate_core/tests/application/test_caselist_sync_run_lock.py`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/application/test_caselist_sync_run_lock.py` → `20 passed in 5.94s`, exit 0 |

### Mutation runs (final code, `db5d398`, each restored with `git checkout HEAD --` after)

Each run covers the shared-renewal test (both cases) and the single-writer fencing test.

| Mutant in `BucketRunLock.renew` | Runs | Result |
|---|---|---|
| Hook accepted, never called (skeleton) | `REPEAT_N=3` | Caught 9/9: `0 of five writers waited ...`, `the writer never waited ...` |
| Hook called after `wait()` returns, not before | `REPEAT_N=3` | Caught 9/9: the gate never opens on the hook |
| Hook called on entering `renew()`, before it knows it must wait (so the in-flight renewal counts as a waiter) | `REPEAT_N=10` | Caught 6 of 30, all on the late-start case: `assert store.replaced == 2`. This mutant puts the race back, so it is caught by chance, not every time |
| (On `5daf046`) the once-per-call flag removed, so the hook fires on every wait | `REPEAT_N=10` | **Survived**, 30/30 passed. Before the gate opens, each writer waits exactly once either way, and after the gate opens no writer was seen waiting again. Under working agreement 8 the flag was removed in `db5d398`, and the test's `waiting.count == 5` assertion went with it |

### Pre-report checks

| Command | Result |
|---|---|
| `uv run scripts/affected_tests.py` | `376 of 808 test files (46.5%) chosen in 29.1 s from 4 changed files`: well over two minutes, so left to the pull request's `ci` check (agreement 10). Not run with `--run` |
| `hard_stop.py 115 ... pytest -n auto -m "not slow and not live" test_caselist_sync_run_lock.py test_run_state_home_moved.py application/caselist integrations/s3` (the lock's own test directories) | `2222 passed in 96.30s`, load 22 |
| `hard_stop.py 115 ... pytest -n auto -m "not slow and not live" tests/architecture tests/specs debate_cli test_app.py test_help_rendering.py test_container_factories.py bucket_mode/test_bucket_mode_lock.py` (always-run list and the CLI's lock tests) | `433 passed in 53.78s`, load 23 |
| A first attempt ran both of those sets in one command | Stopped by `hard_stop.py` at 115 s, about 91% through at load 6.7; then split as above |
| `uv run ruff format --check .` | `2239 files already formatted` |
| `uv run ruff check .` | `All checks passed!` |
| `uv run pyright packages/debate_core` | `0 errors, 0 warnings, 0 informations` (after the last format) |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/validate_specs.py` (after setting `Succeeded`) | `OK: 697 files, 41 epics, 634 tasks, 22 releases` |

## Files changed

- `packages/debate_core/src/debate_core/application/caselist/run_lock.py`: adds the
  `on_writer_waiting` keyword argument (default `_nobody_listens`, a no-op) and documents it, and
  calls it in `renew()` just before `self._condition.wait()`. Nothing else in the lock changes.
- `packages/debate_core/tests/application/test_caselist_sync_run_lock.py`: adds a `WaitingWriters`
  hook that counts waits and sets an event at the expected number, and lets `held_on` pass a hook.
  The shared-renewal test is parametrized over the writers' start (at once / 50 ms late) and opens
  its gate on the hook. The single-writer fencing test opens its gate on the hook too, in place of
  `wrote.wait(timeout=0.2)`. Both tests record what they saw before opening the gate and open it
  before asserting, so a failure never leaves a renewal thread blocked.
- The task spec (phase) and this report.

## Deviations from the spec

None.

## Decisions and assumptions

- **Where the hook is called.** Just before `self._condition.wait()` in `renew()`, under the
  condition. That is the only point where the call has fixed `wanted`, the renewal it waits for,
  and is certain to wait. A hook outside the condition could not promise that. The docstring says
  the hook must return promptly and must not call the lock. The test's hook takes only a lock of its
  own and never reads `_condition`, `_renewals_*` or any other private state (the spec's forbidden
  list).
- **Every wait, not once per call.** The first version called the hook once per `renew()`, behind a
  local flag. Mutation could not tell that flag from its absence (table above), so it was removed:
  the production change is smaller, and before the gate opens the two are the same.
- **The hook also fires for the background renewer** when it finds a writer's renewal in flight.
  The spec says "writer". The background renewal waits through the same `renew()`, and splitting
  the two would add a parameter to production for no test that needs it.
- **"Started late" is a 50 ms delay inside each writer thread.** It is the PM's reproduction,
  applied at the writer's start, and it is how the test forces the bad interleaving. It is not
  part of the fix: on the hook, the gate waits for the writers however late they come.
- **The single-writer fencing test moved to the hook in this task.** It did not flake, but its
  0.2 s check passed vacuously if the writer had not yet asked when the gate opened: the writer then
  started renewal 2 itself and `replaced == 2` held anyway. It is the same seam, which the brief allows
  fixing here. It now asserts that the writer waited on the in-flight renewal before the gate
  opened.

## Operator follow-ups

None. The affected set (376 test files) runs in the pull request's `ci` check.

## Follow-up work

None found that depends on the same race. No other test drives `BucketRunLock` from several
threads. `test_the_background_thread_renews_until_released` and
`test_a_lease_taken_again_after_a_release_renews_again` poll the background renewer against a
5-second wall-clock deadline. That is a timing dependence, but not on writer order: both passed
200 of 200 runs under `REPEAT_N=100 -n 8` at load 12.7.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-04

**Notes:**

Accepted. ac1 passes, and the Goal is `Succeeded`.

* **The PM checked the diff.** Four files. The production change is 14 lines in `run_lock.py`:
  * a module-level no-op `_nobody_listens`;
  * the `on_writer_waiting` keyword argument, which defaults to it, with its docstring;
  * one call just before `self._condition.wait()` in `renew()`.

  Nothing else in the lock moves, and the CLI's container passes no hook, so production waits and
  orders as before. The test's hook takes only its own lock and reads no private state of the lock.
* **The hook is where it must be.** It sits under the condition, at the one point where the renewal
  being waited on is fixed and the wait is certain. The mutation runs show why:
  * a hook called after the wait, or never: caught 9 of 9;
  * a hook called on entry: puts the race back, caught by chance.
* **The evidence.**
  * Red: the late-start case failed 50 of 50 (`assert 6 == 2`), and the at-once case passed 50 of 50.
  * Green:
    * 600 of 600 in one process;
    * 1,500 of 1,500 under 8 workers;
    * 20 of 20 for the lock's file.
  * The lock's directories passed 2,222, and the always-run list 433, both under a load of 22 to 23.
  * ruff, pyright and the import contracts are clean.
  * The 376-file affected set runs in the pull request's `ci` (agreement 10).
* **The decisions are accepted.**
  * The once-only flag was removed after the mutation run showed no test could tell it was there
    (agreement 8). The production change is smaller for it.
  * The background renewer fires the hook too: it is the same `renew()`, and splitting the two would
    add a parameter for nothing.
  * The single-writer fencing test moved to the hook in this task. It is the same seam, and its 0.2 s
    check could pass without testing anything.
* **Follow-up:** none. The two background-renewer tests poll against a 5-second deadline, which is a
  timing dependence but not on writer order, and they passed 200 of 200 under load. If either flakes
  in CI, the PM files it then.

scripts/task pr
