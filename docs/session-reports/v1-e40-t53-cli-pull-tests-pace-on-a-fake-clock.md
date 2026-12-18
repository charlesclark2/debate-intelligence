# Session report: v1-e40-t53-cli-pull-tests-pace-on-a-fake-clock

| | |
|---|---|
| Task | `v1-e40-t53-cli-pull-tests-pace-on-a-fake-clock` — The CLI pull tests pace on a shared fake clock, not the real one |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t53-cli-pull-tests-pace-on-a-fake-clock.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t53-cli-pull-tests-pace-on-a-fake-clock.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t53-cli-pull-tests-pace-on-a-fake-clock` |
| Session status | COMPLETE |

## Summary

**No CLI pull test sleeps on the real clock any more.** One helper,
`packages/debate_cli/tests/paced_by_a_test_clock.py`, holds t51's `PacingClock` and its
`OpenCaselistClient.from_settings` wrapping, moved unchanged from the bucket-mode conftest. The four
files the spec names take it in a short `pacing` fixture their installation fixture requests, and
the bucket-mode world calls it, as the PM ruled (Q1 to Q3, all (a)). Each of the four files has a
new guard in t51's pattern. All five guards were red against a helper that installs nothing, and
each was red again with only its own call site disabled. The four files went from **91.6 s to 9.3 s
run serially** (14.7 s to 4.4 s under `-n auto`): the probe saw 81.3 s of real sleep before and
0.02 s after, for 89 s of waits now simulated. bucket_mode was already paced and is unchanged,
129.9 s before and 114.3 s after, a difference within load noise, with 0.19 s really waited.

**The PM should read one finding first: the faster tests showed that one test relied on the
sleeps.** A run's id is the second it started. In `test_caselist_runs.py`, two pulls in one test had
been kept seconds apart by the pacing; on the test's clock they could start in the same second and
share a run id. `test_runs_shows_what_a_real_pulls_parse_stage_counted_and_that_the_next_one_did_not_run`
then failed in 6 of 8 serial runs, showing the older run with the newer one's details. Both two-pull
tests in that file now take a container clock that moves a second at each read, as the file's own
`forty_minutes_later` fixture already does. The file's guard also turns the parse stage off, which
it does not need: its pool's worker was occasionally still exiting when the run ended. No product
code changed, and no test was skipped or given a timeout.

## The proposal, as put to the PM before any change

The PM ruled on 2026-12-17: Q1 (a), Q2 (a), Q3 (a), every recommendation. The section stands as
it was put, for the record; what was built and measured after is in the sections that follow it.

### What was measured before any change

All runs on `ceea91f` (the start commit), bounded by `scripts/hard_stop.py`, load averages 5 to 12.

* **The probe.** A scratch pytest plugin outside the repository
  (`/private/tmp/claude-501/s/167949384101/scratchpad/probe/pacing_probe.py`) wraps the `sleep`
  each `OpenCaselistTransport` is built with and calls it unchanged, recording per test the seconds
  asked for and the real seconds spent. The transport's pacer waits and its retry backoff both go
  through that one `sleep`, so it sees every wait the client makes.
* **The four files, under the probe** (`-n auto`, `97 passed in 14.70s`):

  | File | Tests that waited | Waits | Seconds asked | Seconds slept |
  |---|---|---|---|---|
  | `test_caselist_pull.py` | 29 of 70 | 119 | 56.73 | 56.84 |
  | `test_caselist_pull_parses.py` | 7 of 8 | 22 | 10.98 | 11.00 |
  | `test_caselist_runs.py` | 6 of 15 | 20 | 9.98 | 9.99 |
  | `test_caselist_pull_names_no_path.py` | 2 of 4 | 7 | 3.49 | 3.50 |
  | **Total** | **44 of 97** | **168** | **81.18** | **81.33** |

  The longest: `test_a_download_answered_503_past_the_retries_exits_three_and_the_next_run_fetches_it`,
  3.49 s asleep in 8 waits.
* **The four files, serial, one at a time** (`-n 0`, the clearest before figure):
  `test_caselist_pull.py` `70 passed in 60.94s`, `test_caselist_runs.py` `15 passed in 13.38s`,
  `test_caselist_pull_parses.py` `8 passed in 12.51s`, `test_caselist_pull_names_no_path.py`
  `4 passed in 4.75s`: 91.6 s together.
* **The other CLI files that turn the API on**, under the probe (`-n auto`, `79 passed in 25.72s`):
  `commands/test_caselist_auth.py`, `commands/test_caselist_auth_secrets_manager.py`,
  `test_caselist_parse.py`, `test_pull_refused_before_the_bucket_is_built.py`,
  `test_container_factories.py`, `test_version.py`: **no wait at all**. A pacer waits only from the
  second request of one client, and no command in them makes two.
* **`bucket_mode`, whole, under the probe** (`-n auto`, bound 400 s, the PM's note in agreement 10):
  `351 passed in 129.88s`, load average 5.3 at the start and 60.8 at the end (other sessions' runs).
  231 tests waited, 1,126 waits, 563.0 s asked for and 0.30 s really spent (0.02 s at most in one
  test): the yields of `PacingClock.sleep`'s `asyncio.sleep(0)`. t51's clock works there.

Commands (the probe's runs add `PYTHONPATH=<probe dir> PACING_PROBE_OUT=<file>` and
`-p pacing_probe`; every run has its own `--basetemp` in the scratchpad and `-p no:cacheprovider`):

```text
.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests/commands/test_caselist_pull.py packages/debate_cli/tests/commands/test_caselist_pull_parses.py packages/debate_cli/tests/commands/test_caselist_pull_names_no_path.py packages/debate_cli/tests/commands/test_caselist_runs.py -q
.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests/commands/test_caselist_pull.py -n 0 -q
.venv/bin/python scripts/hard_stop.py 400 .venv/bin/python -m pytest packages/debate_cli/tests/bucket_mode -q
```

### Where the shared paced clock lives

A new helper module, **`packages/debate_cli/tests/paced_by_a_test_clock.py`**, beside the CLI
tests' existing shared helpers (`model_mode_hints.py`, `ceiling_spending_bedrock.py`). It holds:

* `PacingClock`, moved unchanged from `bucket_mode/conftest.py` (the monotonic seconds the client
  paces by, moved on by its own waits; `now` and `waited`; `sleep` still yields with
  `asyncio.sleep(0)`).
* `pace_opencaselist_on_a_test_clock(monkeypatch) -> PacingClock`: t51's wrapping, moved unchanged.
  It wraps `OpenCaselistClient.from_settings`, the one place the container builds the client, to
  pass `clock=pacing, sleep=pacing.sleep`, and returns the clock. The interval and the download
  window are still kept on every request; only the waiting is simulated. No product code changes.

Test modules reach it relatively, as `debate_core`'s tests reach a parent folder's helper today
(`from ..evidence.near_duplicates_at_start import ...` in
`packages/debate_core/tests/application/rebuild_at_start.py`): `from ..paced_by_a_test_clock import
...` from `commands/` and `bucket_mode/`. `scripts/affected_tests.py` follows the import, so a later
change to the helper selects exactly its five users (and, through the bucket-mode conftest, that
folder), not every CLI test.

### How each user takes it

* **`commands/test_caselist_pull.py`, `test_caselist_pull_parses.py`, `test_caselist_runs.py`:** a
  three-line `pacing` fixture that returns `pace_opencaselist_on_a_test_clock(monkeypatch)`, which
  the existing `installation` fixture requests, so every test that turns the API on is paced; the
  guard test requests `pacing` to read the clock. No test body changes.
* **`commands/test_caselist_pull_names_no_path.py`:** the same, requested by its `probe` fixture
  (that file's installation).
* **`bucket_mode/conftest.py`:** its own `PacingClock` class and wrapping go; the `world` fixture
  calls the helper and keeps `world.pacing` as it is, so its tests and t51's guard
  (`test_world_paces_requests_on_its_own_clock.py`) do not change. The module docstring points to
  the helper.
* **`DEBATE_CASELIST__MIN_REQUEST_INTERVAL_SECONDS` stays at `0.5` in every file.** It no longer
  costs time, but it is the policy floor the guards compute with, and leaving it keeps the diff to
  the pacing. The comment in `test_caselist_pull.py` that justifies it by time is reworded.

### The guard, red first

One guard test per file, t51's pattern: a pull against the file's own site, then
`pacing.now == interval * (requests - 1)` and `pacing.waited == pacing.now`. If a file's client
paces on the real clock again, the test clock stays at 0 and the guard fails. `bucket_mode` keeps
t51's guard, which is the same check.

1. **Red against a skeleton.** One commit adds the helper with a `pace_opencaselist_on_a_test_clock`
   that installs nothing and returns a fresh clock, the five call sites, and the four guards. The
   four new guards and t51's guard all fail (`assert 0.0 == ...`), recorded with the command.
2. **Green.** The next commit fills in the wrapping; the five guards pass, and each file whole.
3. **Each call site's own red.** On the green commit, each of the five call sites in turn is
   replaced by a bare `PacingClock()` (the wrap not installed for that file alone), its guard is run
   and seen failing, and the file is restored with `git checkout HEAD --`: five reds, recorded.

### How the report will show that no CLI pull test sleeps

* **The probe again, on the final commit, over the same three sets** (the four files, the six
  other API files, `bucket_mode`): every wait asked for, with seconds slept near zero (only
  `asyncio.sleep(0)`'s yields). The before and after per-file tables side by side.
* **Wall time before and after, the same commands:** each of the four files at `-n 0`, the four
  together at `-n auto`, and `bucket_mode` whole at `-n auto` (bound 400 s) with the load average.
  `bucket_mode` already paced on a test clock, so its figure should not move beyond load noise; it
  is recorded because ac1 asks for it.
* The node's command, `uv run pytest packages/debate_cli/tests/commands -k caselist`, under
  `hard_stop.py 115`, and the affected set under `hard_stop.py 600 ... --run --slow`.

### Files this will touch

* `packages/debate_cli/tests/paced_by_a_test_clock.py` (new): `PacingClock` and the wrapping.
* `packages/debate_cli/tests/bucket_mode/conftest.py`: uses the helper; its own copy removed.
* `packages/debate_cli/tests/commands/test_caselist_pull.py`,
  `test_caselist_pull_parses.py`, `test_caselist_pull_names_no_path.py`, `test_caselist_runs.py`: a
  `pacing` fixture, the installation fixture requesting it, one guard test each.
* The spec's Goal phase, and this report.

Nothing else: no product code, no conftest above the CLI tests, no `tests/` file, no recording.

### Questions for the PM

**Q1. Where the shared fixture lives.**

* **(a) A helper module, `packages/debate_cli/tests/paced_by_a_test_clock.py`, called from each
  file's own three-line `pacing` fixture. Recommended.** It follows the CLI tests' existing shared
  helpers, keeps the affected set of this and any later change to its five users, and adds no
  conftest. The cost is four three-line fixtures that each call the one helper.
* (b) A `pacing` fixture in a new `packages/debate_cli/tests/conftest.py`, requested by the four
  installation fixtures and the world. The neatest call sites, but a conftest above every CLI test
  puts all 120 CLI test files in the affected set of this change and of every later edit to that
  conftest; with `bucket_mode` that set may not finish inside the 600-second bound (not measured).
* (c) A pytest fixture defined in the helper module and imported by name into each module. ruff
  refuses it (F401 on the import and F811 on the parameter, checked in a scratch folder), so each
  use needs two `noqa` comments, and pytest's documentation advises against importing fixtures.

**Q2. The guard.**

* **(a) One behavioural guard per file (four new, `bucket_mode`'s from t51 kept), red against the
  skeleton and each red again with its own call site removed, plus the probe's before-and-after
  figures as the evidence that nothing sleeps. Recommended.** It tests what each file's fixture
  does, in t51's accepted pattern.
* (b) (a), plus a committed guard for the whole CLI tree: an autouse fixture in a new
  `packages/debate_cli/tests/conftest.py` that fails any test whose OpenCaselist transport sleeps on
  the real clock. It would catch a future file that forgets the helper, but it is a conftest above
  every CLI test (Q1 (b)'s affected-set cost) and patches the transport's constructor in every test.
* (c) (a), plus a static check that every CLI test module that turns the API on calls the helper.
  Cheap, but a text scan matches look-alikes and misses a fixture reached through another module.

**Q3. Which files are "every CLI pull test".**

* **(a) The four files and `bucket_mode`, as the spec names them. Recommended.** The probe shows
  they are the only CLI tests that wait; the six other API files never make two requests in one
  command.
* (b) Also pace the six other API files, for uniformity. No time saved today, six more files in the
  diff and the affected set.

The four `tests/smoke` files that set `min_request_interval_seconds = 0.5`
(`test_caselist_pull.py`, `test_caselist_pull_in_process.py`, `test_caselist_runs.py`,
`test_caselist_camp_identity_smoke.py`) are outside this task's package and are not measured here;
they are in Follow-up work.

### Relay block for the PM

```text
v1-e40-t53 (CLI pull tests pace on a fake clock): stopped at the proposal, nothing changed yet.
Measured: the four files sleep 81.3 s real in 44 of 97 tests (91.6 s serial wall); the six other
API-enabled CLI files never wait; bucket_mode already paces on t51's clock.

Q1 Where the shared fixture lives.
  (a) RECOMMENDED: helper module packages/debate_cli/tests/paced_by_a_test_clock.py (PacingClock and
      the from_settings wrap, moved from bucket_mode/conftest.py), called from a 3-line `pacing`
      fixture in each file and from the bucket-mode world. Narrow affected set, existing precedent.
  (b) A `pacing` fixture in a new packages/debate_cli/tests/conftest.py: all 120 CLI test files
      become affected by this and every later edit; may not finish within the 600 s bound.
  (c) A fixture imported by name: ruff F401 + F811, two noqa per use.
Q2 The guard.
  (a) RECOMMENDED: one behavioural guard per file in t51's pattern (bucket_mode keeps t51's), red
      against a do-nothing helper, then red per call site; the scratch probe's before/after as
      evidence nothing sleeps.
  (b) (a) plus an autouse whole-CLI guard in a new conftest (catches a future file; Q1 (b)'s cost).
  (c) (a) plus a static scan of API-enabling modules (look-alike and indirection risk).
Q3 Scope.
  (a) RECOMMENDED: the four files and bucket_mode, as the spec says.
  (b) Also the six other API files (no time saved).
```

## What was built and measured

### The red runs

* **Against the do-nothing helper** (`70a60ca`: the five call sites and four guards in place, the
  helper returning a `PacingClock` without wrapping anything): the four new guards and t51's guard,
  `-n 0` → `5 failed in 11.36s`, each on the pacing assertion after the exit code and the request
  count had passed: `assert 0.0 == 2.0 ± 2.0e-06` in `test_caselist_pull.py`,
  `test_caselist_pull_names_no_path.py`, `test_caselist_runs.py` and bucket_mode's
  `test_world_paces_requests_on_its_own_clock.py`, and `assert 0.0 == 1.5 ± 1.5e-06` in
  `test_caselist_pull_parses.py` (two weeks listed, four requests).
* **Green** (`a35b19d`, the wrapping filled in): the same five → `5 passed in 1.54s`.
* **Each call site's own red** (on `a35b19d`, one site at a time replaced by a bare `PacingClock()`,
  its guard run, the file restored with `git checkout HEAD --`): all five failed alone on their
  pacing assertion (`assert 0.0 == 2.0`, `0.0 == 1.5` for the parses file), in 2.3 to 3.0 s each.
  The runs file's guard, changed afterwards (below), was shown red the same way again on `4a632e0`:
  `assert 0.0 == 2.0 ± 2.0e-06`, `1 failed in 2.78s`.

### The test that relied on the sleeps

On `a35b19d`, `test_caselist_runs.py` serially failed 6 of 8 times, always
`test_runs_shows_what_a_real_pulls_parse_stage_counted_and_that_the_next_one_did_not_run`:
`assert older["details"]["parse"] == by_hand` → `assert None == {...}`. With `-l`, a failing run
showed both pulls under one run id, `20261217T073907Z`. The id is the run's start to the second
(`caselist_sync.py`: `run_id=started.strftime("%Y%m%dT%H%M%SZ")`), and the details of both are then
read by that one id. Before, the first pull slept 2.5 s, so the second always started in a later
second. Real runs are a week apart and hold the run lock, so this is a test's assumption, not a
product fault.

Every test in the four files that runs two real pulls was listed from the code (an AST scan for
pull calls without `--dry-run`): nine. Seven never compare two runs by id. In
`test_runs_shows_what_the_newest_runs_parse_stage_did` a shared id happens to give the right answer
(the newest details win the lookup, and it asks for the newest). Both of those `test_caselist_runs.py`
tests now take `a_second_per_read`, a container clock from the real now that moves a second at each
read (`7e6b88f`). The other three files ran 8 of 8 clean serially on `a35b19d`.

After that, 2 of 12 serial runs of the file ended with `hard_stop: the command exited with 0 but
left processes running in its group`, which the start commit's file never did (0 of 8). The new
guard was the file's last test and ended straight after a pull whose parse stage starts a one-worker
process pool; alone, it left a process 1 of 10 times, and an existing pull test that reads
`caselist runs` after its pull, 0 of 10. The guard needs no parse stage, so it sets
`DEBATE_CASELIST__PARSE_IMPORTED_SOURCES=false` (`4a632e0`): then 12 of 12 runs of the file and 10 of
10 of the guard alone were clean. I did not identify the leftover process by name; the pool's worker
is the inference from those counts.

### Before and after

Same commands, same machine; before on `ceea91f`, after on `4a632e0`. Serial runs one file at a
time (`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest <file> -n 0 -q`):

| File | Before | After |
|---|---|---|
| `test_caselist_pull.py` | `70 passed in 60.94s` | `71 passed in 3.43s` |
| `test_caselist_runs.py` | `15 passed in 13.38s` | `16 passed in 3.25s` |
| `test_caselist_pull_parses.py` | `8 passed in 12.51s` | `9 passed in 1.43s` |
| `test_caselist_pull_names_no_path.py` | `4 passed in 4.75s` | `5 passed in 1.19s` |
| **Together** | **91.6 s** | **9.3 s** |
| The four under `-n auto` | `97 passed in 14.70s` | `101 passed in 4.39s` |
| `bucket_mode` whole, `-n auto`, bound 400 s | `351 passed in 129.88s`; load 5.3 at the start, 60.8 at the end | `351 passed in 114.30s`; load 7.5 at the start, 124.6 at the end (other sessions) |

Load averages: 5 to 12 before, 3 to 5 after for the four files; bucket_mode as noted in its cell.

The probe over the same runs (seconds the transport asked to wait, and really spent waiting):

| Set | Before: tests, waits, asked, slept | After: tests, waits, asked, slept |
|---|---|---|
| `test_caselist_pull.py` | 29, 119, 56.73 s, 56.84 s | 30, 123, 59.00 s, 0.014 s |
| `test_caselist_pull_parses.py` | 7, 22, 10.98 s, 11.00 s | 8, 25, 12.50 s, 0.003 s |
| `test_caselist_runs.py` | 6, 20, 9.98 s, 9.99 s | 7, 24, 12.00 s, 0.003 s |
| `test_caselist_pull_names_no_path.py` | 2, 7, 3.49 s, 3.50 s | 3, 11, 5.50 s, 0.001 s |
| The six other API files | none | none |
| `bucket_mode` | 231, 1,126, 563.0 s, 0.30 s | 231, 1,126, 563.0 s, 0.19 s |

After, the most any one test spent waiting is 0.002 s: `PacingClock.sleep`'s `asyncio.sleep(0)`
yields. Each file has one more waiting test (its guard). The seconds asked for rose a little because
a real-clock wait was shortened by the time the work since the last request had already taken; on
the test's clock nothing else moves it, so every wait is the whole interval.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `cli-pull-tests-pace-on-a-fake-clock` (Pull tests on a fake clock) | Done | Red `70a60ca`, green `a35b19d`, the run-id fix `7e6b88f`, the runs guard without the parse stage `4a632e0`; the node's command and ac1 pass on `4a632e0`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the four files and bucket_mode use one shared paced-clock fixture | PASS | `paced_by_a_test_clock.py`'s `pace_opencaselist_on_a_test_clock`, called from each file's `pacing` fixture (requested by `installation`, or `probe` in the names-no-path file) and from bucket_mode's `world`; bucket_mode's own copy removed (`a35b19d`). |
| ac1: no real-clock pacing sleep, by a guard test shown failing first | PASS | Five guards, red against the do-nothing helper (`5 failed`, `assert 0.0 == 2.0 ± 2.0e-06`), green after (`5 passed in 1.54s`), and each red alone with its own call site disabled ("The red runs"). The probe after: 0.021 s really spent across 183 waits in the four files, 0.19 s across bucket_mode's 1,126, none in the six other API files. |
| ac1: wall time before and after recorded | PASS | "Before and after": serial 91.6 s → 9.3 s; `-n auto` 14.70 s → 4.39 s; bucket_mode 129.88 s → 114.30 s (already paced; load noise). |
| Node criterion: `uv run pytest packages/debate_cli/tests/commands -k caselist` | PASS | On `4a632e0`, `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_cli/tests/commands -k caselist` → `271 passed in 20.52s`, exit 0. |
| Affected set before the report | PASS | After the last code change (`4a632e0`), at load 17.8 at the start and 45.9 at the end: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → `97 of 870 test files (11.1%) chosen in 24.0 s from 8 changed files`, `3540 passed in 245.73s`, "Slow tests: none of the selected files holds one this run takes.", exit 0. The branch touches no shared test ground. |
| Whole-repo checks | PASS | On `4a632e0`: `ruff format --check .` → `2417 files already formatted`; `ruff check .` → `All checks passed!`; `pyright` (whole project) → `0 errors, 0 warnings, 0 informations`; `lint-imports` → `Contracts: 22 kept, 0 broken.`; `uv run scripts/validate_specs.py` → `OK: 740 files, 41 epics, 677 tasks, 22 releases`, after the Goal phase was set to Succeeded. |

## Files changed

* `packages/debate_cli/tests/paced_by_a_test_clock.py` (new): `PacingClock` and
  `pace_opencaselist_on_a_test_clock`, moved from bucket_mode's conftest, with the module docstring
  saying why.
* `packages/debate_cli/tests/bucket_mode/conftest.py`: the world takes the helper; its own class and
  wrapping removed; the docstring points to the helper. `world.pacing` is unchanged, so no bucket-mode
  test changed.
* `packages/debate_cli/tests/commands/test_caselist_pull.py`, `test_caselist_pull_parses.py`,
  `test_caselist_pull_names_no_path.py`, `test_caselist_runs.py`: a `pacing` fixture and its request,
  `MIN_REQUEST_INTERVAL` named once and used for the setting, and one guard each.
  `test_caselist_runs.py` also gains `a_second_per_read`, taken by its two two-pull tests.
  `test_caselist_pull.py`'s comment on the interval now says why it is kept, not what it costs.
* The spec's Goal phase, and this report.

## Deviations from the spec

None. Two test changes beyond the proposal's file list, both inside `packages/debate_cli/tests` and
in files it named: the stepping clock for two `test_caselist_runs.py` tests, and the parse stage off in
that file's guard. Both are explained above; neither skips, deselects or times out a test.

## Decisions and assumptions

* **A stepping clock rather than a wait.** Two pulls that must be two runs get two run ids from the
  container's clock (the file's own `forty_minutes_later` pattern), started at the real now so the
  download allowance's window and the run list's ages read as before. Sleeping a second between
  pulls would bring back the real-clock wait this task removes.
* **The interval setting stays at 0.5 s**, named once per file as `MIN_REQUEST_INTERVAL`, which the
  guard computes with. It costs nothing now.
* **bucket_mode at 400 s** for its before and after figures, per the PM's note in agreement 10.
  Every other run was bounded at 115 s, the affected set at 600 s.
* **The probe stays in the scratchpad**, as the PM ruled (Q2 (a)): it is evidence, not a test.

## Operator follow-ups

None.

## Follow-up work

* **The smoke tests in `tests/smoke` pace on the real clock too** (E40 or E41):
  `test_caselist_pull.py`, `test_caselist_pull_in_process.py`, `test_caselist_runs.py` and
  `test_caselist_camp_identity_smoke.py` set `min_request_interval_seconds = 0.5`. Most run the
  installed CLI in a subprocess, where the client cannot be wrapped; `test_caselist_pull_in_process.py`
  runs in process and could take the same helper. Outside this task's package; not measured.
* **Run ids are to the second** (E40, no action proposed): two runs started in one second share an
  id and each other's details. A scheduled run never does (a week apart, behind the run lock); a test
  that runs two pulls and compares them needs a stepping clock, as here. Worth knowing for any future
  test, or a manual double run.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED

**Reviewed by / date:** PM, 2026-12-17

**Notes:**

* ACCEPTED (complete).
* ac1 PASS on all three parts: one shared helper (`paced_by_a_test_clock.py`) used by the four files and bucket_mode's world; five guards red against the do-nothing helper and red again per call site, green after; wall time 91.6 s -> 9.3 s serial, 14.70 s -> 4.39 s `-n auto`, bucket_mode within load noise. The node's criterion passes (271 passed).
* The two changes beyond the proposal's list are CONFIRMED: `a_second_per_read` for `test_caselist_runs.py`'s two two-pull tests (the run-id collision the old sleeps hid), and the parse stage off in that file's guard. Neither skips, deselects or times out a test.
* Decisions accepted, including keeping the 0.5 s interval as `MIN_REQUEST_INTERVAL` and the probe left in the scratchpad.
* The affected set ran to the end (3540 passed, exit 0); whole-repo checks clean.
* Follow-ups for the next PM batch: `tests/smoke` caselist tests pace on the real clock (`test_caselist_pull_in_process.py` can take the helper), E40/E41; run ids to the second, noted under E40, no action.
