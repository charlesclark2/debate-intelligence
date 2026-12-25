# Session report: v1-e41-t38-the-caller-identity-no-answer-tests-wait-until-the-client-is-asked

| | |
|---|---|
| Task | `v1-e41-t38-the-caller-identity-no-answer-tests-wait-until-the-client-is-asked` — The caller-identity no-answer tests wait until the client has been asked before they count |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t38-the-caller-identity-no-answer-tests-wait-until-the-client-is-asked.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t38-the-caller-identity-no-answer-tests-wait-until-the-client-is-asked.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t38-the-caller-identity-no-answer-tests-wait-until-the-client-is-asked` |
| Session status | COMPLETE |

## Summary

Two tests in `test_sts_caller_identity.py` counted the stand-in client's calls as soon as virtual time
returned. The adapter asks on a daemon thread, which virtual time does not wait for, so on a busy
runner the count could be read before the call was made. Each test now waits for the calls it expects,
at most 30 seconds for each, before it asserts the count. The counts (1 and 2) and the virtual times (0.2 and 0.4) are
unchanged, and so is the adapter. None of the other tests `v1-e07-t16` changed has this race: none of
them starts a thread or a process. One test file changed; no test was added.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-caller-identity-no-answer-tests-wait-until-the-client-is-asked` | Done | `_NeverAnswers` releases a semaphore after it counts a call; `wait_until_asked(times)` acquires it once per expected call |

## Acceptance criteria

The delay runs put `sleep(0.05)` in as the first line of `_NeverAnswers.get_caller_identity`, before
it counts. The file was restored after each one and its SHA-1 matched the copy from before the edit.
Every run is `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 0 -q --tb=short
packages/debate_core/tests/integrations/s3/test_sts_caller_identity.py`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: with the delay, both tests fail before the change and pass after it; both pass after it without the delay; the delay is not committed | PASS | Before, delay: 2 failed, 22 passed; the two named tests, `assert 0 == 1` and `assert 0 == 2`. After, delay: 24 passed. After, no delay: 24 passed. (Before, no delay: 24 passed.) `git diff origin/dev...HEAD` holds no sleep. |
| ac2: exact count and exact virtual time kept; a call that never comes fails within 30 seconds and says so | PASS | The four assertions are untouched in the diff. With a scratch plugin that stops the last expected call's thread from starting, both tests failed after 30.01 s each: `GetCallerIdentity call 1 of 1 never came within 30 seconds` and `GetCallerIdentity call 2 of 2 never came within 30 seconds`. The bound is per call. |
| ac3: the other tests `v1-e07-t16` changed are listed with what each waits on; any with the race is fixed or named | PASS | The table below. None has the race. |
| Node: caller identity tests pass | PASS | The "after, no delay" run above: 24 passed in 0.93 s |

### The other tests v1-e07-t16 changed

Each was read, and each whole file was then run with a scratch recorder that logs every
`threading.Thread.start` (which `asyncio.to_thread` also goes through) and every `subprocess.Popen`, by
test. The recorder does see the adapter's thread in both no-answer tests.

| Test | What it waits on | Race |
|---|---|---|
| `test_search_command.py`: `test_a_provider_that_times_out_makes_the_results_partial_and_exits_6` | The command's own loop on virtual time. OpenAlex's 5 seconds are an `asyncio.sleep` in the mock transport, the timeout is on the same loop, and the output is read after the command returns | None |
| `test_search_command.py`: `test_a_partial_search_in_json_carries_its_results_and_the_failed_provider` | The same, in JSON | None |
| `test_search_command.py`: `test_on_the_committed_profile_without_a_contact_email_crossref_names_the_public_pool_in_the_footer` (dev and prod) | The same loop, and the pacer on the test's own `PacerTime`. The requests it counts are recorded on the loop, before the command returns | None |
| `test_federated_search.py`: `test_fan_out_takes_as_long_as_the_slowest_provider_not_the_sum_of_them` | Fake providers' `asyncio.sleep` on the virtual loop; the selector timeouts it checks are recorded on the same thread | None |
| `test_federated_search.py`: `test_fan_out_cuts_off_a_provider_still_running_at_the_deadline_and_keeps_the_others` | The same, and the search's deadline on that loop | None |
| `test_federated_search.py`: `test_fan_out_with_every_provider_past_the_deadline_fails_at_the_deadline` | The same | None |
| `opencaselist/test_client.py`: `test_retry_after_as_an_http_date_is_honoured` | Not on virtual time. `asyncio.run` finishes the request against respx; the client's sleep is `SimulatedTime`'s, which records it at once | None |
| `test_virtual_time.py`: `test_an_hour_of_sleep_passes_instantly_and_is_seen_by_the_loop_clock` | One `asyncio.sleep` on the virtual loop | None |
| `test_virtual_time.py`: `test_waiting_on_nothing_raises_instead_of_hanging` | A future nothing settles; the loop raises `VirtualTimeDeadlock` | None |

| File, run whole | Tests | On virtual time | Of those, starting a thread or process |
|---|---|---|---|
| `test_search_command.py` | 161 | 7 | 0 |
| `test_federated_search.py` | 49 | 36 | 0 |
| `opencaselist/test_client.py` | 72 | 0 | 0 |
| `test_virtual_time.py` | 5 | 5 | 0 |
| `test_sts_caller_identity.py` | 24 | 2 | 2, the two fixed here |

Two tests of `test_search_command.py` start a process. Neither is on virtual time, and `v1-e07-t16`
changed neither. The other 15 test files that use virtual time, which the spec does not ask about, were
run through the same recorder: 1,046 tests, 152 on virtual time, none starting a thread or process.

### Checks before the report

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 58 test files, 1,746 passed in 154 s, exit 0; no slow test among them |
| Left to the pull request's CI by `--run` | 1 test file, 4 tests (`tests/smoke`, `bucket_mode`); neither was changed here |
| `ruff format --check .`, `ruff check .` | Clean |
| `pyright packages/debate_core` | 0 errors. A first run beside the affected set was stopped at 115 s; this is the rerun |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py` | All exit 0 |

## Files changed

* `packages/debate_core/tests/integrations/s3/test_sts_caller_identity.py`: the fix.
* This report, and the task's phase in its spec.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0: the wait ends as soon as the call is counted |

## Deviations from the spec

None. The spec's last sentence, on the affected set, was replaced by CLAUDE.md's rule, as the PM's
prompt said.

## Decisions and assumptions

* The 30 seconds are for each call, as the spec words it. A second call that never comes after a first
  that was itself late could take the profile-check test past 30 seconds in all.
* The wait comes after the virtual-time assertion and outside the loop, so it cannot change the virtual
  time measured.

## Operator follow-ups

None.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Accepted as complete. Read from the report, with the change checked on the branch.

* **The race is fixed as the spec asks.** Both tests failed with the 50 ms delay before the change and pass with it after. The exact counts and virtual times are unchanged, and so is the adapter.
* **A call that never comes now fails within 30 seconds and names itself.**
* **None of the other tests `v1-e07-t16` changed has the race,** shown by reading each one and by recording every thread and process they start.
* **No test was added.** The pull request's `ci` must be green before the merge.
