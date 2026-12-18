# Session report: v1-e40-t51-moto-lock-tests-hang-intermittently

| | |
|---|---|
| Task | `v1-e40-t51-moto-lock-tests-hang-intermittently` — The moto-backed bucket-mode lock tests no longer hang intermittently |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t51-moto-lock-tests-hang-intermittently.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t51-moto-lock-tests-hang-intermittently.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t51-moto-lock-tests-hang-intermittently` |
| Session status | COMPLETE |

## Summary

**The cause: no test hangs. The bucket-mode tests spent about half their time asleep, at no CPU,
in the OpenCaselist client's request pacing, and the runs read as hung were stopped by bounds
shorter than the tests need.** The pacer waits out the data-use policy's minimum interval
(`caselist.min_request_interval_seconds`, 0.5 s, the floor settings allow) before every request,
on the real `time.monotonic` clock, which the tests' pinned clock never touched: 2.0 of 3.8 s,
3.0 of 4.7 s and 3.0 of 6.6 s of three lock tests. On the unfixed code the lock file alone at `-n 0`
took 182–233 s and the whole directory under `-n auto` 161 s, against the 115-second bound
v1-e07-t29 put on them; `time` then showed about 1 s of CPU, because the workers a group kill ends
are never counted. The affected set's 600-second stop is xdist's `load` scheduler, which
`scripts/affected_tests.py --run` uses: it leaves one worker alone on a block of about 50
neighbouring tests at the end. No watched run had a stalled test: the longest single test, 51 s once,
was CPU-bound in botocore and finished.

**The spec's lead was also real, in one place: a thread outlived its test.**
`test_a_run_killed_after_its_last_write_leaves_the_bucket_as_a_finished_run_does` plays a runner
killed before its release, which left the lock's daemon renewal thread running. Five real minutes
later it renewed through the dead test's S3 client in whichever test the process was running, and
pytest reported a `PytestUnhandledThreadExceptionWarning` against an unrelated
`test_restore_run_state.py` test, in both `-n 0` runs that lasted past five minutes. It could not
block anything (its first write raised in its own thread), but it was a leak between tests.

**Both fixes are in the bucket-mode world fixture**
(`packages/debate_cli/tests/bucket_mode/conftest.py`), each with a guard test shown failing first.
The OpenCaselist client paces on the world's `PacingClock`, which a wait moves on instead of
sleeping; the interval and the download window are still kept. And the world ends every lock
renewal its test started when the test ends. No product code changed and `tests/conftest.py` is
untouched. ac1, on the final commit: 20 of 20 runs under `-n auto` with `351 passed` each, and 5 of 5 runs with `-n 0` with `351 passed` each, no stalled test in any. The PM should read
Deviations (the bounds, which cannot be 115 s for this directory) and Follow-up work (the `load`
scheduler in `affected_tests.py --run`, and the 115-second bound against this directory) first.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `moto-lock-tests-hang-intermittently` (Lock tests stop hanging) | Done | Cause found and named; pacing fix `121a6ea`, renewal fix `538a69d`, each with a guard test; ac1 loops and the node's command pass on `538a69d`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the cause is named in the report | PASS | Summary, and "The cause, with the evidence" below, with the stacks that show it. |
| ac1: the bucket_mode files run 20 times in a row under `-n auto` without a hang, each run bounded by hard_stop | PASS | 20 of 20 runs in a row on `538a69d`, exit 0, `351 passed` each, 122–356 s at load averages 23–263 (other sessions' runs on the machine). Each run: `.venv/bin/python scripts/hard_stop.py 400 .venv/bin/python -m pytest -p stall_probe -p no:cacheprovider --basetemp=<run's own> packages/debate_cli/tests/bucket_mode -n auto -q`. Every test finished in every run; the longest per run was 11–51 s. The watchdog dumped in one run (run 8, 356 s, load about 60): three tests past 45 s, each dumped more than once with different frames each time, all CPU work in botocore (endpoint rulesets, client classes, the retry handler), and all three finished (51 s the longest). Before `538a69d`, the same loop on `121a6ea`: 20 of 20, `350 passed` each, 120–312 s. |
| ac1: the bucket_mode files run 5 times with `-n 0` without a hang, each run bounded by hard_stop | PASS | 5 of 5 runs on `538a69d`, exit 0, `351 passed` each, no warning, about 1,850 s each. The five ran side by side, each with its own basetemp and dump folder (the operator's decision, to save time; see Deviations), started at load 69: `.venv/bin/python scripts/hard_stop.py 2400 .venv/bin/python -m pytest -p stall_probe -p no:cacheprovider --basetemp=<run's own> packages/debate_cli/tests/bucket_mode -n 0 -q`. Every test finished; the longest per run was 37–43 s, with no dump. Each run lasted well past five minutes and none showed the renewal thread's warning, which both `-n 0` runs on `121a6ea` had. |
| Node criterion: `uv run pytest packages/debate_cli/tests/bucket_mode` | PASS | The loops' runs are this command (the default `-n auto` and markers from `pyproject.toml`) with the watchdog plugin, which only observes: 20 of 20 runs under `-n auto` with `351 passed` each. |
| Pacing guard fails without the fix | PASS (red) | On `121a6ea` with the fixture's `from_settings` patch line replaced by `pass`: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests/bucket_mode/test_world_paces_requests_on_its_own_clock.py -n 0 -q` → `assert 0.0 == 2.0 ± 2.0e-06`, `1 failed` (five requests, four 0.5 s waits that never reached the world's clock). Restored with `git checkout HEAD --`. |
| Renewal guard fails without the fix | PASS (red) | On `538a69d` with `World.end_renewals` looping over nothing: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests/bucket_mode/test_world_ends_the_renewals_its_test_started.py -n 0 -q` → `assert not True` where `True = <Thread(run-lock-renewal, started daemon …)>.is_alive()`, `1 failed`. Restored with `git checkout HEAD --`. |
| No thread outlives a test | PASS | A plugin listing live threads after each test's teardown, whole directory, `-n auto`: before `538a69d` one `run-lock-renewal` thread, from the killed-after-its-last-write test, alive after it and the seven tests after it on that worker (`350 passed`); on `538a69d` none after any of the `351 passed` (`.venv/bin/python scripts/hard_stop.py 400 .venv/bin/python -m pytest packages/debate_cli/tests/bucket_mode -n auto -q -p thread_probe`). |
| Affected set before the report | PASS | After the last code change (`538a69d`): `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → `93 of 836 test files (11.1%) chosen in 23.6 s from 5 changed files`, `3411 passed in 284.08s`, "Slow tests: none of the selected files holds one this run takes.", exit 0. A first attempt beside the five `-n 0` runs (load about 55) stopped at its 600-second bound at 99 % with no failure or error; rerun when they had finished. On `121a6ea`: `3410 passed in 294.05s`, exit 0. The branch touches no shared test ground. **After the sync with dev (`b4e2b74`, one line in `test_bucket_mode_lock.py`):** the folder, `.venv/bin/python scripts/hard_stop.py 400 uv run pytest packages/debate_cli/tests/bucket_mode` → `351 passed in 169.48s`, exit 0; the affected set, `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → `93 of 843 test files (11.0%) chosen in 23.8 s from 5 changed files`, `3418 passed in 310.17s`, "Slow tests: none of the selected files holds one this run takes.", exit 0. Before that clean run, two attempts at load 20–40 stopped at the 600-second bound (at 96 % with no failure, and at 90 % with one test failed whose name the stop cut off), and the disk then filled (139 MiB free, `OSError: [Errno 28] No space left on device`). This session's ac1 loops had kept 15 GB of per-run basetemps in its scratchpad; I deleted them (17 GiB free after). The unnamed failure is most likely the full disk, but I did not measure free space at that moment, so it is unproven. A run with a scratch plugin recording each failure as it happened then finished with `2 failed, 3416 passed`: both were tests that start a nested pytest, which inherited the plugin's `-p failure_log` without its path (`No module named 'failure_log'`). Rerun by name without it: `tests/scripts/test_affected_tests.py::test_run_runs_the_selection_and_exits_with_pytests_status` and `tests/scripts/test_ci_slow_tests_the_affected_set_reaches.py::test_a_planted_break_only_a_slow_test_sees_passes_the_parts_and_fails_the_slow_job` → `2 passed in 21.31s`. The clean run above followed. |
| Whole-repo checks | PASS | After the last code change: `ruff format --check .` → `2326 files already formatted`; `ruff check .` → `All checks passed!`; `pyright` (whole project) → `0 errors, 0 warnings, 0 informations`; `lint-imports` → `Contracts: 22 kept, 0 broken.`; `uv run scripts/validate_specs.py` → `OK: 725 files, 41 epics, 662 tasks, 22 releases`. |

## The cause, with the evidence

Every probe ran under `scripts/hard_stop.py`, with scratch pytest plugins kept outside the repository
(the session's scratchpad): one dumps every thread of any test past 45 s (and on SIGUSR2), per
process, so xdist workers are covered; one lists the live threads after each test; one times every
wait in `RequestPacer.slot`; one prints the asyncio task's await chain on SIGUSR1.

### No test stalls

Before the fixes: the lock file at `-n 0` three times (`53 passed` each, 182, 233 and 197 s, longest
test 6–9 s, no dump), and the directory under `-n auto` to the end once (`349 passed in 160.73s`,
slowest test 12.17 s). Two directory runs under a 115-second bound stopped with 238 and 244 of 349
tests done, tests finishing steadily up to the stop. After the pacing fix, a first run under a
115-second bound stopped too, with 239 done; the seven tests running at that stop had all started in
the 5 seconds before it. The 20 `-n auto` and two `-n 0` runs on `121a6ea` (below) all passed; one
test passed 45 s once.

### Where the time went: asleep in the pacer

The unfixed lock test `test_an_expired_lease_is_taken_over_and_the_run_says_so`, sampled with
SIGUSR1 while it ran: the main thread, and the await chain walked from the asyncio task's coroutine
(paths shortened; pytest and Typer frames left out). The main thread waits in `select` at no CPU,
and the pull waits on the pacer's `asyncio.sleep`:

```text
=== main thread
  packages/debate_cli/src/debate_cli/commands/caselist_pull.py:562 in _run
  <stdlib>/asyncio/runners.py:118 in run
  <stdlib>/asyncio/base_events.py:641 in run_forever
  <stdlib>/asyncio/base_events.py:1948 in _run_once
  <stdlib>/selectors.py:566 in select
=== task Task-1
  awaiting packages/debate_cli/src/debate_cli/bucket_lock.py:84 in cancelled_on_sigterm
  awaiting packages/debate_core/src/debate_core/application/caselist_sync.py:5827 in run_pull
  awaiting packages/debate_core/src/debate_core/application/caselist_sync.py:3664 in _selection_stage
  awaiting packages/debate_core/src/debate_core/application/caselist_sync.py:3795 in _select_openev
  awaiting packages/debate_core/src/debate_core/integrations/opencaselist/client.py:169 in list_openev
  awaiting packages/debate_core/src/debate_core/integrations/opencaselist/transport.py:335 in _with_retries
  awaiting packages/debate_core/src/debate_core/integrations/opencaselist/pacing.py:79 in slot
  awaiting <stdlib>/asyncio/tasks.py:665 in sleep
```

Of 16 samples of that test, 5 found the main thread in `select` and 4 found the task in
`RequestPacer.slot`. Timed directly: 5 slots and 2.00 s asleep of a 3.81 s call (refused while another
runner's lease is live), 8 slots and 2.98 s of 4.66 s (expired lease taken over), 8 slots and 2.95 s
of 6.59 s (lease taken while it runs). After the fix, the same three: 0.00 s asleep, 1.07, 1.62 and
1.45 s.

### Why it read as a hang

1. **The bounds.** The lock file alone needs 3–4 minutes at `-n 0`, and the directory 2–5 minutes
   under `-n auto` on the operator's Mac (161 s before the fixes; 120–312 s after, with other
   sessions' runs on the machine), so a 115-second bound stops them every time, at a test that
   depends on the load.
2. **The CPU figure.** `time` around `hard_stop.py` printed `1.17s user 0.31s system` for a directory
   run stopped at 115 s, and `594.53s user 275.12s system` for one that finished. The workers are
   the pytest controller's children: when the group kill ends the controller first, nobody reaps
   them for the timed process, so their CPU is not in its figure.
3. **The affected set's 600-second stop.** `scripts/affected_tests.py --run` runs `pytest -n auto`
   with xdist's default `load` scheduler (CI uses `worksteal`). Its `check_schedule` tops a worker up
   to `len(pending) // workers // 2` consecutive tests and never takes them back, so near the end
   one worker holds a block of about 50 neighbouring tests while the others shut down. A block of
   bucket-mode tests at 5–10 s each under load 79 is minutes of one worker alone: one test running,
   50 queued behind it, as t29 found.

### The renewal thread that outlived its test

I first ruled thread leaks out too early: the thread probe over the kill tests stopped at its
115-second bound before it reached the test that leaks. The first two `-n 0` runs of the directory on
`121a6ea` (`350 passed, 1 warning` each, 626 and 469 s; stopped after them to fix this) each warned:

```text
test_restore_run_state.py::test_in_local_mode_it_restores_nothing_and_takes_nothing[without sources]
  PytestUnhandledThreadExceptionWarning: Exception in thread run-lock-renewal
    debate_core/application/caselist/run_lock.py:950 in _renew_periodically
    debate_core/application/caselist/run_lock.py:815 in renew
    debate_core/application/caselist/run_lock.py:936 in _renew_once
    debate_core/integrations/s3/run_lock_object.py:116 in replace
    debate_core/integrations/s3/run_lock_object.py:129 in _put
    botocore/client.py:1154 in _emit_api_params
    packages/debate_cli/tests/bucket_mode/test_bucket_mode_kills.py:71 in answer
  test_bucket_mode_kills.Killed
```

`test_a_run_killed_after_its_last_write_leaves_the_bucket_as_a_finished_run_does` replaces
`BucketRun.finish` with a function that raises `Killed`, a runner dying before its release. `finish`
is what releases the lock, and `release` is what stops the renewal thread, so the thread ran on,
waiting `RENEW_EVERY` (five real minutes) between renewals. When it woke it renewed through the dead
test's S3 client, whose kill switch raised `Killed` in the thread, and pytest blamed the test running
then. A thread probe over the whole directory found this one leaker and no other: its renewal
thread was alive after it and after each of the seven tests that followed it on that worker. It could
not block a test: it shares no lock with the command, and its write raised before any request was
made. The product code has no such path: `caselist pull` calls `finish` in a `finally` whenever it
has a bracket, `BucketWriteGuard.held` releases in a `finally`, and `release` stops the renewal
before it writes.

### The longest tests after the fixes

On `538a69d`, ac1's `-n auto` run 8 (load about 60) dumped three tests past 45 s, each more than
once: every dump was CPU work in botocore (building endpoint rulesets and client classes, the retry
handler's event), the frames differed between dumps of the same test, and all three finished, the
longest in 51 s. On `121a6ea`, the loop's run 15 (load about 40) dumped once:
`test_the_same_removal_run_again_from_another_data_directory_plans_it_and_suppresses_it` took 46 s and
then passed. Its stack was work, not a wait: a thread in moto's `list_object_versions`
(`moto/s3/models.py:2093`), which deep-copies every version of every key in the bucket on each
call whatever the prefix, under `debate_core/integrations/s3/version_store.py:104 in _list_versions`,
while the main thread ran `caselist status`. It is the longest test in 13 of those 20 runs.

## Files changed

* `packages/debate_cli/tests/bucket_mode/conftest.py`: the world builds the OpenCaselist client with
  its own `PacingClock` (wrapping `OpenCaselistClient.from_settings`, which the container calls) and
  exposes it as `world.pacing`; it records every `BucketRunLock` that starts renewing and, at
  teardown, `World.end_renewals` stops each one's renewal and joins its thread. The module docstring
  says why.
* `packages/debate_cli/tests/bucket_mode/test_world_paces_requests_on_its_own_clock.py` (new): a pull
  keeps the minimum interval between its requests on the world's clock; fails if the client paces on
  the real clock again.
* `packages/debate_cli/tests/bucket_mode/test_world_ends_the_renewals_its_test_started.py` (new): a
  runner killed before its release leaves its renewal running, and the world ends it.
* `plan_specs/v1/e40-cloud-caselist-run/t51-moto-lock-tests-hang-intermittently.yaml`: Goal phase.
* This report.

## Deviations from the spec

* **The cause is not mainly the spec's lead.** The spec points at a lock, thread or moto server not
  released between tests. One thread was (the renewal above), and it is fixed, but it could not stall
  a test; what made runs look hung is the pacing sleep against bounds too short for the directory, a
  CPU figure that leaves out the xdist workers, and the `load` scheduler's tail. Both fixes are in the
  tests' fixtures, as the spec asks.
* **Bounds above 115 seconds** (working agreement 10 bounds a session's test runs at 115 s). The
  directory under `-n auto` needs 120–312 s on this machine and the lock file alone at `-n 0` 3–4
  minutes, so a 115-second bound stops every run whether or not anything hangs, which is how t29 saw
  a "hang". The ac1 loops ran at 400 s (`-n auto`) and 2,400 s (`-n 0`: a run alone took 8–11 minutes, and
  31 minutes five side by side)
  and the diagnostic runs at 300–400 s, with a watchdog that dumps every thread of any test past
  45 s, so a stall would have shown whatever the bound. Runs while working stayed at 115 s.
* **Runs over 2 minutes ran in the session** (working agreement 2 hands them to the operator). The
  PM's ruling 4 asked the session to run the loops; they ran in the background.
* **The five `-n 0` runs ran side by side, not one after another.** The operator asked for it
  mid-session to save time (about 31 minutes instead of about 50). Each was its own single-process
  pytest with its own basetemp and dump folder, so they shared nothing but the machine; running
  together made each slower and the machine busier, which is the harder condition for a stall.
  The 20 `-n auto` runs ran in a row, as ac1 says.

## Decisions and assumptions

* **A simulated clock, not a lower interval.** Settings refuse an interval under 0.5 s (`ge=0.5`,
  from the data-use policy), and the interval is a rule the client keeps, so the tests keep it and
  simulate the time. The pacer still does its arithmetic on every request; `PacingClock.sleep` still
  yields (`asyncio.sleep(0)`), so a wait is still a point where other tasks and a SIGTERM's handler
  run.
* **Patched at `OpenCaselistClient.from_settings`**, the one place the container builds the client,
  through its existing `clock` and `sleep` parameters: no product code, no private container method.
* **Renewals ended in the fixture, through the lock's private `_stop_renewing` and `_renewer`.**
  `BucketRunLock` has no public way to stop renewing without writing (`release` writes the free
  lock), and adding one is product code in `debate_core`, outside this task's packages. The test file
  already reaches a private the same way (`CaselistSyncService._timed`). Recording locks by wrapping
  `start_renewing` catches every lock a test's commands take, the pull's and the write guard's.
* **The teardown asserts that each renewal thread ended** within 10 s, so a renewal that cannot be
  stopped fails the test that started it rather than a later one.
* **The botocore and moto costs are left alone.** A process-wide cache of botocore's service listing
  cut system time on 15 lock tests from 12.7 to 6.0 s and left user time unchanged (28.5 vs 28.3 s),
  about 17 % of the CPU, by patching a library's internals from a fixture: outside the cause found
  here, so it is in Follow-up work.

## Operator follow-ups

None.

## Follow-up work

* **`scripts/affected_tests.py --run` should use `--dist worksteal`, as CI does** (E41, test
  tooling). With the default `load` scheduler a session's pre-report run ends with one worker alone
  on a block of about 50 neighbouring tests: the 600-second stop t29 reported. Outside this task's
  packages, so not changed here.
* **Working agreement 10's 115-second bound cannot hold `packages/debate_cli/tests/bucket_mode`**
  (120–312 s under `-n auto` here, CPU-bound once the sleeps are gone). A session that runs the
  directory whole at 115 s meets a stop that looks like this hang. The agreement could name the
  directory, or ask for the files a session changed.
* **The other CLI pull tests sleep the same 0.5 s per request** (E34 or E40):
  `packages/debate_cli/tests/commands/test_caselist_pull.py`, `test_caselist_pull_parses.py`,
  `test_caselist_pull_names_no_path.py` and `test_caselist_runs.py` set
  `DEBATE_CASELIST__MIN_REQUEST_INTERVAL_SECONDS` and pace on the real clock. The same
  `from_settings` wrapping, in a shared fixture, would remove the waits.
* **Bucket-mode CPU** (E40): each command builds new botocore sessions and each re-lists every
  service model on disk (11,538 `listdir` calls in one test), and moto's `list_object_versions`
  deep-copies the whole bucket on each page, which makes the longest tests (13–46 s under xdist).
* **A public way to stop a lock's renewal without a write** (E40, `debate_core`) would let the
  fixture stop renewals without reaching the lock's privates.
* **`hard_stop.py` meeting a command that holds the bucket lock:** the command's SIGTERM handler
  (`debate_cli/bucket_lock.py`) turns the group TERM into `RunTerminated` inside pytest, which carries
  on, so the stop needs the KILL 5 seconds later. Harmless, seen once; worth knowing when a stop reads
  "then sent KILL".

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED

**Reviewed by / date:** PM, 2026-12-14 (Chicago)

**Notes:**

* Checked against the worktree: the tree is clean; three commits on top of the start commit; changes only in `packages/debate_cli/tests/bucket_mode` (conftest plus two guard tests), the report and the Goal phase, all within `constraints.packages`. No product code changed, `tests/conftest.py` untouched, nothing forbidden used (no skip or deselect, no per-test timeout, no live AWS).
* ac1 PASS: the cause is named (real-clock 0.5 s pacing sleeps against bounds shorter than the directory needs, a CPU figure that leaves out killed xdist workers, and the `load` scheduler's tail), and the leaked renewal thread is found and fixed. 20 of 20 `-n auto` runs and 5 of 5 `-n 0` runs passed, 351 each, every one under hard_stop with a watchdog. Both guards shown red first. Goal Succeeded stands.
* Deviations accepted: (1) the cause is mostly not the spec's lead; (2) loop bounds of 400 s and 2,400 s, since 115 s cannot hold this directory and the watchdog would have shown a stall at any bound; (3) the loops ran in the session, per the PM's ruling; (4) the five `-n 0` runs side by side at the operator's request, the harder condition.
* Reaching the lock's private `_stop_renewing` and `_renewer` from the fixture is accepted for now; the public stop is filed as a follow-up.
* Dev has moved since the start: b4e2b74 (e08-t31) added one line to `test_bucket_mode_lock.py`, which this branch does not change. Sync, then run `uv run pytest packages/debate_cli/tests/bucket_mode` once under hard_stop 400 and the affected set again, then plain `scripts/task pr`.
* Follow-ups to file in the next PM batch: `affected_tests.py --run` uses `--dist worksteal` (E41, P3); working agreement 10's 115 s bound and the bucket_mode directory (PM amends the agreement); a shared paced-clock fixture for the other CLI pull tests (E40, P3); bucket-mode botocore and moto CPU (E40, P3); a public stop for a lock's renewal (E40, P3); a note on hard_stop's TERM-then-KILL with the bucket lock.
