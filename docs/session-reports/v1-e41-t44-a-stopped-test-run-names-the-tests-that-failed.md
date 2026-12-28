# Session report: v1-e41-t44-a-stopped-test-run-names-the-tests-that-failed

| | |
|---|---|
| Task | `v1-e41-t44-a-stopped-test-run-names-the-tests-that-failed` — A test run stopped at its time limit still names the tests that failed |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t44-a-stopped-test-run-names-the-tests-that-failed.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t44-a-stopped-test-run-names-the-tests-that-failed.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t44-a-stopped-test-run-names-the-tests-that-failed` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A test run that `scripts/hard_stop.py` stops now ends with the names of the tests that had failed by then.
If none had, it says so. Either way it says that the tests the run did not finish or reach are unknown.
A small plugin, `tests/pytest_plugins/record_failed_tests.py`, writes each name to a file as the test
fails, and `hard_stop.py` prints them after its own message. A run that ends by itself prints what it did
before, and no exit code changed. The bundle test is in too: it needed one line in its setup.

**The pull request's CI must be green before the merge.** This branch changes `tests/pytest_plugins` and
`pyproject.toml`, which select the whole suite, so I did not run the affected set. I ran the tests named
below; the rest is left to CI.

What a stop looks like with this repository's own settings (a throwaway failing test, since deleted):

```text
hard_stop: stopped the run at its 6-second limit: sent TERM to process group 28350, which ended.
hard_stop: 1 test had failed before the stop. The tests it did not finish or reach are unknown.
  tests/scripts/test_throwaway_failure.py::test_fails_early
```

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-stopped-run-names-its-failures` | Succeeded | |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a run stopped after a failure prints that test's name, with and without xdist, shown failing first | PASS | `test_hard_stop_names_each_test_that_failed_before_the_limit_once[0]` and `[2]`: call failures, setup and teardown errors, and a file that cannot be collected, each named once. `test_the_failures_of_both_passes_reach_the_file_hard_stop_names`: the not-slow and the slow pass of `affected_tests.py`. All red first, see [Red run](#red-run) |
| ac2: a run that ends by itself prints no more; a stopped run with no failure says so; exit codes unchanged | PASS | `..._adds_nothing_to_a_run_with_failures_that_ends_by_itself` (exit 1, stderr empty), `..._says_so_when_no_test_had_failed_and_that_the_rest_are_unknown` (124). The existing exit-code and exact-output tests pass unedited |
| ac3: the bundle test passes where SQLite wipes deleted data and where it does not | PASS | With every connection set to `secure_delete = on` by a scratch plugin: failed on the old setup at `the premise: a free page`, passes now. It also passes on this Mac's SQLite, where the setting is off |
| Node: `uv run pytest tests/scripts -k hard_stop` | PASS | Run with `-n 4` under the 115-second bound: 26 passed in 21 s |

### Red run

The new tests against a plugin that did nothing and the old `hard_stop.py`: 7 failed, 2 passed. The two that
passed pin what must not change: a run that ends by itself, and a stopped command that is not pytest. After
that run I added the uncollectable file, the held test that fails on TERM, and the repeated name. Those three
were not in the red run; the planted breaks below show each of them failing.

### Planted breaks

Each was made in the working tree, run against the new tests, and taken out again.

| Break | Result |
|---|---|
| The variable stays in the environment, so a run inside a test can write to the outer file | Caught, 3 failed |
| xdist workers write too | Caught, 4 failed |
| Names not flushed as they are written | Caught, 4 failed |
| Collection errors left out | Caught, 3 failed |
| Only the call phase counted | Caught, 3 failed |
| Names read after the stop, not before | Caught, 3 failed |
| A missing file not handled | Caught, 1 failed |
| Undecodable bytes not handled | Caught, 1 failed |
| "No test had failed" said of a command that is not pytest | Caught, 1 failed |
| `affected_tests.py` drops the variable | Caught, 1 failed |
| A name from two runs printed twice | Caught, 1 failed |
| The plugin's own check for repeats removed | Not caught: `hard_stop.py` already prints a name once. I deleted the check |

### Tests run

All under `hard_stop.py 115`.

| Tests | `-n 0` | `-n 2` |
|---|---|---|
| `test_hard_stop.py` with `test_caselist_sync_run_state.py` | 43 passed, 32 s | 43 passed, 25 s |
| run_in_parts: `test_parts_dealt_by_durations.py`, `test_parts_collect_only_their_own_files.py`, `test_ci_workflow_parts_sized_to_the_selection.py` | 89 passed, 36 s | 89 passed, 21 s |
| `test_affected_tests.py` | 171 passed, 84 s | 171 passed, 41 s |
| `test_ci_workflow_test_job.py` | not run | 25 passed, 39 s |
| `test_ci_slow_tests_the_affected_set_reaches.py`, `test_ci_workflow_selection_once_and_no_queue.py`, `tests/smoke/test_live_checks_reach_the_network.py`, `test_help_rendering.py`, `tests/docs` | not run | 1 failed, 412 passed |
| `tests/architecture`, `tests/specs` (`-n 4`) | | 370 passed |

The one failure was a guard that no plugin's text holds the word "slow": my docstring quoted the `--slow`
option. I reworded the docstring and left the guard alone. After that edit, `test_hard_stop.py`,
`test_ci_slow_tests_the_affected_set_reaches.py` and the both-passes test ran again: 65 passed with `-n 2`.
`test_hard_stop.py` alone: 25 passed with `-n 0`. Nothing else was rerun after that edit.

`ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` (24 kept), `check_links.py`,
`check_command_blocks.py` and `validate_specs.py` are clean.

**Left to the pull request's CI:** everything not listed above.

## Files changed

* `tests/pytest_plugins/record_failed_tests.py` (new): writes the names.
* `scripts/hard_stop.py`: makes the file, names it in `HARD_STOP_FAILED_TESTS`, prints it after a stop.
* `pyproject.toml`: loads the plugin.
* `tests/scripts/test_hard_stop.py`, `tests/scripts/test_affected_tests.py`: the new tests.
* `packages/debate_core/tests/application/test_caselist_sync_run_state.py`: `secure_delete = off` in the setup.
* `docs/process/working-agreements.md`: agreement 10 says how a stopped run reads, and that the names it
  prints are fixed and rerun like any other failure.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6 functions, 9 cases | 0 | About 14 |

Over 10 seconds because each case needs a real run that is really stopped. The both-passes case alone is
about 5 s, since it runs `affected_tests.py` whole.

## Deviations from the spec

None.

## Decisions and assumptions

* **A run interrupted by a signal prints the names too**, in the same words. pytest's summary is lost just
  as it is at the limit, and someone may well stop a run because they have seen an F go by.
* **The names are read just before the stop.** The stop can itself fail a test: one that holds the bucket
  lock turns TERM into an exception, and pytest records it. That test is counted among the unknown ones.
* **A file that cannot be collected is named as well.** Otherwise a run stopped in its slow pass could say
  that no test had failed after a file had failed to import.
* **A command that is not pytest gets no line about tests.** `hard_stop.py` cannot tell what it ran, so a
  pytest run writes an empty line when it starts. Without that line the message is the old one, to the
  character. This also covers `affected_tests.py` stopped while it is still choosing, and a pytest run whose
  settings do not load the plugin. Agreement 10 says how to read the silence.
* **A half-written last name is printed with `(cut off)`** rather than dropped, so a failure is never
  reported as none.
* **A run that a test starts cannot write to the outer file**, because the plugin takes the variable out of
  the environment before any test runs or any worker starts.

## Operator follow-ups

None.

## Follow-up work

* `tests/README.md` still says `pytest_plugins/` "holds the one pytest plugin of our own". There are two now.
  The file is outside this task's packages, so I left it; it needs one sentence in a PM batch.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete, at 9ac2a5a. All three criteria pass.

Checked by the PM, joined with dev on 2026-12-28:

* The tests of `hard_stop.py`, `affected_tests.py` and the parts, the CI workflow's tests and the specs, docs and architecture tests pass (1,104). The rest is CI's: this branch selects the whole suite, so every check must be green.
* **The bundle test passes in the PM's container**, whose SQLite wipes deleted data. It failed there before this change, on dev and on every branch.
* **Five faults planted, all caught:** the variable left in the environment, uncollectable files left out, names not written at once, names read after the stop, and "no test had failed" said of a command that is not pytest.

**The four choices, ruled: all stay.** Names on a signal too, because the summary is lost in the same way. Names read before the stop, so that a test the stop itself broke is not blamed. Uncollectable files named, because otherwise a run could claim that nothing had failed. No line about tests for a command that is not pytest, because the script cannot know.

The line in `tests/README.md` that counts one plugin goes into the next PM batch.
