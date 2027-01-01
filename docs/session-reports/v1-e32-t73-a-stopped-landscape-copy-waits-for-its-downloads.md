# Session report: v1-e32-t73-a-stopped-landscape-copy-waits-for-its-downloads

| | |
|---|---|
| Task | `v1-e32-t73-a-stopped-landscape-copy-waits-for-its-downloads` — A stopped landscape copy waits for its downloads before it deletes its private copy |
| Spec | [`plan_specs/v1/e32-argument-landscape/t73-a-stopped-landscape-copy-waits-for-its-downloads.yaml`](../../plan_specs/v1/e32-argument-landscape/t73-a-stopped-landscape-copy-waits-for-its-downloads.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t73-a-stopped-landscape-copy-waits-for-its-downloads` |
| Session status | COMPLETE |

## Summary

A stopped `landscape copy` now waits for every download that has started, and only then deletes its private
copy. Control-C, SIGTERM and SIGHUP no longer raise an error wherever the main thread stands. They are noted,
and the first one cancels the work through the event loop. The error is raised once every download thread has
ended. The exit codes and messages are the same as before.

All four criteria pass. The new test failed on the old code in all 20 runs of both its cases.

**Look first at:**

1. **A different private file can still be left behind**, and I did not fix it. If `landscape copy save` is
   stopped while it reads a manifest, a copy of that manifest, which names schools, stays in the Mac's
   temporary folder. The old code does this too, and so can other commands. The fix belongs in a package this
   task does not cover. See the first question.
2. **A second control-C no longer ends the command at once** (second question).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-stopped-copy-waits` | Done | The node's command collects both whole test folders. I ran the two files that test the copy by name instead: `test_landscape_copy.py` and `test_landscape_copy_command.py` |

## Acceptance criteria

The new tests are in `packages/debate_cli/tests/bucket_mode/test_landscape_copy_command.py`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a signal during a download thread's start leaves no local copy, and the command returns after that thread ends | PASS | `test_a_stop_while_a_download_thread_starts_waits_for_that_thread`. **On the old code: 40 failures in 40 runs**, 20 with SIGTERM on `save` and 20 with SIGHUP on `upload`, each because the copy was left behind. On the new code: 60 passes in 60 runs, 20 for each of its three cases |
| ac2: the three cases of `test_an_interrupted_step_leaves_no_local_copy` pass, as strict as before | PASS | The test is unchanged. 60 passes in 60 runs, 20 for each case |
| ac3: same exit code, message and handlers left behind; `report.md` not in prod after a stop | PASS | I ran the same stops on the old and new code and compared the output. Control-C exits 130 and prints nothing. SIGTERM and SIGHUP exit 1 with `RUN_TERMINATED` and the same sentence. The new test checks these, the handler and prod's files |
| ac4: every other user of the two functions | PASS | The table below |

**How the test hits the moment every time.** It gives the download a new thread, and sends the signal from
inside that thread's start. The download then holds its file back until the copy is deleted, or for 0.3 s at
most, which is the wait the existing test already had.

**Planted breaks:** six, each caught. They were a second signal that raises, asyncio's own limit on the wait, a
signal before the loop ignored, a `save` kept after a late stop, no error as the command ends, and handlers not
restored.

## A signal outside the loop, and a second signal

| When it lands | What happens now | Held by a test |
|---|---|---|
| `upload`, before its loop starts (the saved copy exists) | The work never starts, the copy is deleted, nothing reaches prod | Yes |
| `upload`, after its loop has ended | The deletion finishes, and the command then reports the stop. Prod already has all eight files | Yes. The old code left its working folder behind |
| `save`, after its loop has ended | The working folder and the saved copy are both deleted | Yes. The old code left its working folder behind |
| `save`, in the instant between its last check and its return | The command reports the stop, but the finished copy stays, as after a normal `save` | No. No step can close this gap. The runbook's last block deletes the copy, and `upload` refuses it after two hours |
| A second signal while the downloads are waited for | Nothing changes: the wait and the deletion finish | Yes, with control-C twice. The old code left the copy behind |

`asyncio.run` waits at most five minutes for its threads. The copy now waits without a limit, because one
download retried on a dead network can take longer than that.

## The other users of `terminated_on` and `terminated_on_sigterm`

**None deletes private files after its event loop, so none was changed.** I found this by reading each
command, not by stopping each one.

| User | Private files deleted after a loop | Scratch downloads deleted inside the loop |
|---|---|---|
| `terminated_on` | Only `landscape copy` used it directly. It had no other user left, so I folded it back into `terminated_on_sigterm`, as it was before `v1-e32-t72` | |
| `caselist backfile-import --execute` | No | The restored run state, and the backfile ledger |
| `caselist reimport-openev-metadata --execute` | No | The restored run state |
| `caselist remove --execute` | No | Manifests and occurrence tables, which name schools |
| `caselist unsuppress --execute` | No | The suppression list, which holds digests |
| `caselist restore-run-state` | No. What it restored before a stop stays on purpose, and it says so | The restored run state |
| `caselist parse --publish` and `--publish-only` | No | The bucket's occurrence table |
| `tub index publish`, `tub index prune --execute` | No | The index's pointer and checks |
| `caselist publish`, `caselist retire --bucket --execute`, `files publish`, `landscape report --publish`, `landscape state seed --execute`, `store sync --push --apply` | No | None found that holds a name |

All but the first three rows go through `run_holding_the_bucket_lock`. The last column is the subject of the
first question.

### Commands run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 179 of 1,022 test files. **The 600-second limit stopped it** after 4,489 of 4,754 tests. None had failed. Not run again (working agreement 10) |
| `pytest test_landscape_copy_command.py`, by name | 14 passed in 54 s, beside the affected run |
| `pytest test_landscape_copy.py` (core) | 27 passed |
| `pytest test_bucket_mode_kills.py test_bucket_mode_lock.py`, by name | 74 passed. They hold `terminated_on_sigterm`, which I tidied |
| `pytest tests/architecture` | 295 passed |
| `ruff check .`, `ruff format --check .`, `pyright` on the whole project | Passed, 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `validate_specs.py`, `check_thin_handlers.py` | OK |

**Left to the pull request's CI:** `tests/smoke`, the `bucket_mode` files not named above, and what the
stopped affected run did not reach: its last 265 tests and all its slow tests. The Mac was busy with other work
at the time, with a load of 25 to 30.

## Files changed

* **`packages/debate_cli/src/debate_cli/bucket_lock.py`:** `stopped_through_the_loop` and the loop it gives a
  command. `terminated_on` is gone.
* **`packages/debate_cli/src/debate_cli/commands/landscape_copy.py`:** both steps run inside it.
* **`packages/debate_core/src/debate_core/application/landscape_copy.py`:** each step takes the loop it runs
  on, and `save` asks once more, after deleting its working folder, whether it was stopped. What the copy
  checks and uploads is unchanged.
* **Tests:** two new test functions in `test_landscape_copy_command.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6 cases, in 2 test functions | 0 | About 9 |

## Deviations from the spec

None.

## Decisions and assumptions

* **Control-C is taken the same way as the other two.** The spec says it already worked, and one did. A second
  control-C during the wait left the copy behind.
* **The signals are taken around the whole step, not only its loop**, because the saved copy exists before
  `upload` starts its loop and after `save` ends its own.

## Operator follow-ups

None.

## Follow-up work

### Questions for the PM

1. **Should a new task stop a cancelled download from writing its file again?** `S3EvidenceObjectStore.get_file`
   runs in a thread, and cancelling it does not stop the thread. If the caller then deletes its scratch folder,
   the thread makes the folder again and writes the file. I confirmed it on `landscape copy save`, with SIGTERM
   and control-C: one manifest was left in the temporary folder, and the old code did the same. By reading, the
   commands with an entry in the last column above can do it too. **I recommend a small task** that makes
   `get_file`, and the similar download of an object's older version, wait for the thread before passing the
   cancellation on. That covers every command in one place. It is in `debate_core.integrations`, outside this
   task's packages. It need not hold up the first real copy, because only a stop at that moment leaves the file.
2. **Is it right that a second control-C does not end the command at once?** On a dead network the wait can
   last several minutes, with nothing printed. **I recommend keeping it**, since ending at once is what left
   the copy behind. `kill -9` still ends the command, and the runbook's last block then deletes the copy.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted, complete.

- **Read:** the whole change at 1c26486 against the spec. A signal is only noted, the first one cancels the work on the loop, and the copy is deleted once every download thread has ended. What the copy checks and uploads is unchanged. No fault found.
- **Tests:** joined with dev at 08b0474b, 394 passed and none failed: all of `bucket_mode`, which the affected run leaves out, and `test_landscape_copy.py`.
- **Planted faults:** 6. The tests caught 5. The sixth took out the stop raised as the loop ends. No behavior changes without it, because the block around it raises the same stop.
- **Not repeated:** the 40 failures on the old code. They stand on the session's own count.
- **Question 1:** yes, a small P3 task makes a cancelled download wait for its thread in the S3 store, for every command at once. It doesn't delay the first real copy.
- **Question 2:** yes, a second control-C keeps waiting. The same new task prints one line when the wait lasts more than a few seconds.
- **Left to CI, which must be green before the merge:** the rest of the suite and `tests/smoke`.
