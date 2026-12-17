# Session report: v1-e40-t53-cli-pull-tests-pace-on-a-fake-clock

| | |
|---|---|
| Task | `v1-e40-t53-cli-pull-tests-pace-on-a-fake-clock` — The CLI pull tests pace on a shared fake clock, not the real one |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t53-cli-pull-tests-pace-on-a-fake-clock.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t53-cli-pull-tests-pace-on-a-fake-clock.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t53-cli-pull-tests-pace-on-a-fake-clock` |
| Session status | PARTIAL: stopped at the proposal for the PM, before any change, as the brief asks |

## Summary

**Stopped at the proposal, before changing anything, as the task's brief asks.** Nothing in the
tree has changed but this report. Measured first, with a scratch probe that only observes: the four
files the spec names sleep **81.3 s of real time** in the OpenCaselist client's pacing, across 44 of
their 97 tests (the probe's per-file figures are below); their serial wall time is 91.6 s, so the
sleep is about nine tenths of it. The six other CLI test files that turn the API on never wait
(each command they run makes at most one request), so the scope is exactly the four files plus
`bucket_mode`, as the spec says. `bucket_mode` already paces on t51's clock (563 s of waits asked for in 231 of its 351 tests, 0.30 s really spent).

The proposal: move t51's `PacingClock` and its `from_settings` wrapping into one helper module
beside the CLI tests' existing shared helpers, call it from each file's fixture and from the
bucket-mode world, and add one guard test per file in t51's pattern, each shown red against a
helper that installs nothing and again with that file's call removed. **Three questions for the PM
are at the end of the Proposal section (Q1 to Q3), each with a recommendation**; the relay block
after them is ready to paste.

## Proposal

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

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `cli-pull-tests-pace-on-a-fake-clock` (Pull tests on a fake clock) | Not started | Waiting for the PM's answers to Q1 to Q3. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: one shared paced-clock fixture in the four files and `bucket_mode`; no real-clock pacing sleep, by a guard test shown failing first; wall time before and after recorded | NOT RUN | Before figures measured (Proposal section); the change waits for the PM. |
| Node criterion: `uv run pytest packages/debate_cli/tests/commands -k caselist` | NOT RUN | Waits for the change. |

## Files changed

* This report (the proposal). No code yet.

## Deviations from the spec

None so far.

## Decisions and assumptions

* **Measured before proposing.** The spec names four files; the probe confirms they are the only CLI
  tests outside `bucket_mode` that wait, and that the waits are the pacer's and the retry backoff's,
  both through the transport's one `sleep`.
* **`bucket_mode` at 400 s,** per the PM's note of 2026-12-16 in agreement 10, for the before figure
  ac1 asks for. Every other run was bounded at 115 s.

## Operator follow-ups

None.

## Follow-up work

* **The smoke tests in `tests/smoke` pace on the real clock too** (E40 or E41):
  `test_caselist_pull.py`, `test_caselist_pull_in_process.py`, `test_caselist_runs.py` and
  `test_caselist_camp_identity_smoke.py` set `min_request_interval_seconds = 0.5`. Most run the
  installed CLI in a subprocess, where the client cannot be wrapped; `test_caselist_pull_in_process.py`
  runs in process and could take the same helper. Outside this task's package; not measured.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
