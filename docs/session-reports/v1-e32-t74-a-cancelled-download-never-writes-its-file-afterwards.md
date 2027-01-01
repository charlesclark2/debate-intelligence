# Session report: v1-e32-t74-a-cancelled-download-never-writes-its-file-afterwards

| | |
|---|---|
| Task | `v1-e32-t74-a-cancelled-download-never-writes-its-file-afterwards` — A cancelled download never writes its file afterwards |
| Spec | [`plan_specs/v1/e32-argument-landscape/t74-a-cancelled-download-never-writes-its-file-afterwards.yaml`](../../plan_specs/v1/e32-argument-landscape/t74-a-cancelled-download-never-writes-its-file-afterwards.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t74-a-cancelled-download-never-writes-its-file-afterwards` |
| Session status | COMPLETE |

## Summary

A cancelled download from S3 now waits for its thread to end and then passes the cancel on, so nothing is
written after the command has cleaned up. This covers objects, older versions and the site's earlier reports.
After five seconds of waiting, a stopped command prints one line on stderr.

All four criteria pass. The tests failed on the old code first. Real signals sent to a small script gave the
same answer: the old code left a file after one SIGTERM and after two, and the new code left none.

**Look first at:**

1. **A stopped cloud run may now be killed before it finishes stopping**, but only if a download hangs. See the
   question at the end.
2. **No stop condition was met.** A run that lost its lock writes nothing after the wait.
3. **No deploy is needed for the site or the worker.** The weekly cloud run gets this with its next image.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cancelled-download-is-waited-for` | Done | The node's command collects two whole test folders. I ran the files it would pick by name instead |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a cancelled download leaves no file and no folder, for both kinds | PASS | `test_s3_cancelled_downloads.py`, against an in-memory S3. On the old code 7 of its first 8 cases failed: in 4 the thread had made the folder again, and in 3 the command returned before its thread ended. All 10 cases pass now |
| ac2: the cancel arrives after the wait, a second one doesn't end it, and an uncancelled download is unchanged | PASS | The same file sends one cancel and three, and makes the download itself fail during the wait. The stores' existing tests pass unchanged |
| ac3: the line is printed once on a long wait and never on a short one | PASS | `test_stopped_command_says_it_waits_for_a_download.py` stops a real `caselist restore-run-state --json` with three downloads under way. All three ask for the line, one is printed, and stdout is unchanged |
| ac4: the commands covered | PASS | The table below |

**Planted breaks: 16.** The tests caught 14 by failing. One made the test hang until its time limit. The last
showed that a piece of my code did nothing, so I removed it.

## How it works

* **The wait** is `download_in_a_thread` in `debate_core/integrations/cancelled_downloads.py`. It has no time
  limit, because any limit would leave the file behind again. A download that no thread has begun is dropped,
  not waited for.
* **The line.** Each S3 store takes an optional listener and calls it after five seconds of waiting. The command
  line gives every store the same listener, which speaks once. It says: "Stopping: waiting for a download that
  had already started to end, so that it leaves no file behind. On a dead network this can take several
  minutes."

## The two downloads the spec doesn't name

| Method | Who calls it | Can a cancel leave a file that names a school? | Decision |
|---|---|---|---|
| `S3EarlierReports.get_file` | The site's landscape pages, for an earlier topic's report and school view | Yes, a school view. Nothing in the site cancels a page's read, so only a forced shutdown of the server could do it | Covered |
| `S3SnapshotStore.get_file` | Only its own tests | Not today, because nothing calls it. The site reads sources with `get`, which writes no file | Left as it is |

**No page waits longer.** A read that isn't cancelled runs as before, on the same threads. The existing test of
a read that hangs passes unchanged.

## Places that cancel a task which may be downloading

| Place | What happens now |
|---|---|
| `bucket_run.py`, `caselist pull` told to stop | The download ends first. Then the run is recorded as stopped, its state is saved and the lock is released. The lock is renewed during the wait. After 60 seconds the bundle is skipped, as before |
| The same, when another runner takes the lock during the wait | The run ends `RUN_LOCK_LOST` and **writes nothing**. I ran this once against the in-memory bucket: no key changed after the wait. Every write asks the lock first |
| Control-C in any command | The first cancels the work, and the command ends once its downloads have. A second or third still leaves nothing |
| SIGTERM in a command that holds the lock | The same wait. A second SIGTERM ends the wait early, but the folder is still deleted as the process exits. Python may then print its own "Task was destroyed" message |
| `landscape copy` | Its downloads now wait themselves. Its own wait for threads, from `v1-e32-t73`, still covers uploads, but no test fails without it any more |
| `publish_service.py`, when one upload fails | It cancels uploads, not downloads. Unchanged |

## The commands this covers

| Command | What a stop could leave before |
|---|---|
| `landscape copy save` | Manifests and parsed files, which name schools |
| `landscape copy upload` | The report's files, read back to check them. The school views name schools |
| `caselist remove`, dry run and `--execute` | Manifests, their older versions and occurrence tables, which name schools |
| `caselist parse --publish` and `--publish-only` | The bucket's occurrence table, and in bucket mode raw sources |
| `caselist pull`, `caselist restore-run-state`, `caselist reimport-openev-metadata --execute`, `caselist backfile-import` | The restored run state, which holds manifests. The last one also the download ledger |
| `caselist runs --remote` | Run records |
| `landscape report` over a restored copy, and `landscape review fetch` | The bucket's landscape files, written to the folder they belong in |
| `store sync --pull`, `store get` | The file asked for, in its place or a staging file beside it |
| `tub index publish`, `tub index prune` | The index's pointer, manifest and check record |
| `caselist publish`, `caselist status`, `caselist unsuppress`, `caselist seed-run-state`, `store sync --push` | The suppression list and removal log, which hold digests |

I read each command's code for this table and stopped only three of them in tests: `landscape copy`,
`caselist restore-run-state` and `caselist pull`. Three commands in `v1-e32-t73`'s table download no file through these methods:
`caselist retire --bucket`, `files publish` and `landscape state seed`.

## Commands run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 340 of 1,027 test files. **The 600-second limit stopped it** at 59%, about 5,360 of 8,967 tests, on a busy Mac. None had failed. Not run again (working agreement 10) |
| By name: `tests/integrations/s3`, the object store contract and `test_landscape_copy.py` (core) | 155 passed |
| By name: `test_landscape_copy_command.py` and `test_stopped_command_says_it_waits_for_a_download.py` | 18 passed |
| By name: `test_bucket_mode_lock.py`, `test_bucket_mode_kills.py` and `test_restore_run_state.py` | 146 passed |
| By name: `test_container_factories.py`, `test_installation.py`, `test_app.py` and `test_output.py` | 254 passed |
| By name: the site's `test_landscape_bundles.py`, `test_landscape_pages.py` and `test_landscape_pages_earlier_topics.py` | 229 passed |
| `pytest tests/architecture` | 295 passed |
| `ruff check`, `ruff format --check`, `pyright` on the whole project | Passed, 0 errors |
| `lint-imports`, `validate_specs.py`, `check_thin_handlers.py` | 24 kept and 0 broken, OK, OK |

**Left to the pull request's CI:** `tests/smoke`, the `bucket_mode` files not named above, and what the stopped affected
run did not reach: about 3,600 tests, its slow ones included.

## Files changed

* **`debate_core/integrations`:** the shared wait, and its use in the three S3 stores.
* **`debate_cli`:** `download_wait_notice.py` prints the line. `container.py` and `app.py` hand it to the stores.
  `bucket_lock.py` changes in a comment only.
* **Tests:** two new files, and one test of `v1-e32-t73` corrected.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 14 cases, in 8 test functions | 0 | About 4 |

## Deviations from the spec

None.

## Decisions and assumptions

* **"A few seconds" is five.**
* **One test of `v1-e32-t73` changed.** It sent its second control-C when the command began to wait for its thread
  pool. The download now waits before that, so the test uses that moment instead. What it checks is the same.

## Operator follow-ups

None.

## Follow-up work

### Question for the PM

**Is it right that a stopped cloud run waits for a hung download?** ECS kills a task 120 seconds after telling it
to stop. By botocore's defaults, a read that hangs can be retried for about five minutes. Such a run would be
killed before it records the stop, saves its state or releases the lock. The next run then takes the lock over
once its lease has expired. Before this change the run did all of that at once. **I recommend accepting it**: it
needs a stop and a hung download together, and the code already allows for a killed run. The alternative is a
time limit in the cloud run alone, where the disk goes with the task.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. A stopped command now waits for a download that has started, and only then cleans up, so the download writes nothing afterwards.

- **Read:** the code at 448b958, for both kinds of download, the site's earlier reports, the line, and every place that builds an S3 store. No fault found. No caller puts a time limit around these downloads, so none is lost.
- **Real signals:** I sent a small script one control-C and two. The old way left a file each time. The new way left none.
- **Tests:** joined with dev at 6d0af55c, 2,231 passed: the S3 stores, the run state, removals, the landscape copy, the site's landscape pages, the architecture tests and the matching CLI tests. Two of them first failed because my own runner ignored control-C. They pass when it doesn't.
- **Planted faults:** 8. Seven were caught, one of them by a hang. One was not: no test fails if the site's earlier reports leave their own thread pool for the shared one. The code is right today, and a later change to that file adds the test.
- **Left to CI, which must be green before the merge:** `tests/smoke` and the rest of `bucket_mode`.
- **The question, a stopped cloud run that waits for a hung download: accepted.** It needs a stop and a dead network at once. The run is then killed at 120 seconds, its lock's lease ends within 30 minutes, and the next run takes over and says so. A time limit there would be one more rule to keep for a case the code already handles.
- **When it takes effect:** the coach's Mac with the next build, and the weekly cloud run with its next image.
