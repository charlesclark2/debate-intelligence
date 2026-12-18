# Session report: v1-e41-t24-the-cluster-comparison-key-test-without-a-timer-race

| | |
|---|---|
| Task | `v1-e41-t24-the-cluster-comparison-key-test-without-a-timer-race` — The cluster comparison's key test does not race a 0.3-second timer |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t24-the-cluster-comparison-key-test-without-a-timer-race.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t24-the-cluster-comparison-key-test-without-a-timer-race.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t24-the-cluster-comparison-key-test-without-a-timer-race` |
| Session status | COMPLETE |

## Summary

`tests/scripts/test_compare_card_clusters.py::test_one_key_answers_and_a_key_pressed_before_the_question_is_discarded`
no longer writes its answer key on a 0.3-second timer. `scripts/compare_card_clusters.py`'s
`read_key` takes a keyword-only `waiting` seam, called after its `TCSAFLUSH` has discarded the early
key and before it reads. It prints nothing, and none of the script's callers (nor
`sample_card_boundaries.py`'s or `sample_cite_shapes.py`'s) pass it, so an operator at a terminal
sees nothing different. The test writes its keys from the seam. It now runs at a prompt start and
under a slow start (0.5 s before the flush), kept as a parametrized case. Under that slow start the
old test answered `u` in 10 of 10 runs. The new one answered `d` in 200 of 200 runs per case
(400 passed). The whole affected set did not fit the 115-second bound on a machine at a load of 7
to 35 from other sessions, so it is left to the pull request's `ci` check (agreement 10). The files
that reach the script, the always-run list and the static checks were run and pass.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-cluster-comparison-key-test-without` (Key test) | Done | Red under a slow start first (commit `6e85a43`), then the seam and the seam-based test (commit `dee00c9`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| Goal ac1: the key test writes its keys after the script is waiting, and gives one answer under a slow start, by a test shown failing first | PASS | **Red first.** Commit `6e85a43` adds the slow start (`tty.setcbreak` delayed 0.5 s, so the delay lands before `read_key`'s flush) to the unchanged timer test: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 0 -p no:cacheprovider "tests/scripts/test_compare_card_clusters.py::test_one_key_answers_and_a_key_pressed_before_the_question_is_discarded" -q` → `[slow-start]` `AssertionError: assert 'u' == 'd'`, captured `> u`; `1 failed, 1 passed in 4.35s`. Repeated 10 times per case (scratch repeat plugin, `-n 4`): `10 failed, 10 passed in 10.80s`, every failure `assert 'u' == 'd'` and all in slow-start. **Green.** Same command at `dee00c9` → `2 passed in 0.87s`. Repeated 200 times per case, `-n 4`, load average about 7 → `400 passed in 28.06s`. |
| Node criterion "Key test tests pass": `uv run pytest tests/scripts/test_compare_card_clusters.py` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest tests/scripts/test_compare_card_clusters.py -q` → `66 passed in 3.55s`. The file holds no slow test (`-m slow` → `no tests ran`). |

### Mutants against the seam-based test

Each was applied to the committed script, run with the command above (`-n 0`, both cases), and then
restored with `git checkout HEAD --`.

| Mutant | Result |
|---|---|
| The pre-task script (`17daa48`), with no seam | `TypeError: read_key() got an unexpected keyword argument 'waiting'`, 2 failed. This is a crash, so it isn't counted as a catch; it shows the test cannot pass without the seam. |
| Seam called before the flush | `TimeoutError: read_key read no key in 10 seconds; the seam never let one through`, 2 failed (20.27 s): the flush discards the keys the seam wrote |
| Seam accepted but never called | the same `TimeoutError`, 2 failed (20.26 s) |
| No flush (`TCSAFLUSH` → `TCSANOW`) | `AssertionError: assert 's' == 'd'`, 2 failed: the early key answers |
| Two keys read (`os.read(descriptor, 2)`) | `AssertionError: assert 'du' == 'd'`, 2 failed |

### Checks before the report

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py --run --slow`, bounded with `scripts/hard_stop.py 115` | `64 of 809 test files (7.9%) chosen in 23.7 s from 4 changed files`. It was stopped at the 115-second limit at 92% of its fast part (exit 124, load average 7 to 9), with no failure printed before the stop. |
| The same 64 files in one `pytest -m "not slow and not live"`, bounded at 115 s | Stopped at the limit (exit 124), load average 35 on 11 cores. No failure was printed before the stop. An earlier attempt through `xargs` started one bounded pytest per file, which isn't a bounded run; I stopped it after 32 files, all of which had passed. |
| The affected files that reach the script (`test_compare_card_clusters`, `test_sample_card_boundaries`, `test_sample_cite_shapes`, `test_sample_bold_in_part_tags`, `test_count_matching_recall`, `test_sample_matching_recall`) plus the always-run list (`tests/architecture`, `tests/specs`, the CLI's `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`), `-m "not slow and not live"`, bounded | `518 passed in 27.78s`. With `-m slow`: `no tests ran`. |
| `uv run ruff format --check .` | `2241 files already formatted` |
| `uv run ruff check .` | `All checks passed!` |
| `.venv/bin/pyright` (whole project, as CI runs it) | `0 errors, 0 warnings, 0 informations` (33.9 s) |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/validate_specs.py` | `OK: 697 files, 41 epics, 634 tasks, 22 releases` |

The whole affected set is left to the pull request's `ci` check, which runs the same selection
(agreement 10: an affected set over about two minutes is not handed to the operator).

## Files changed

* `scripts/compare_card_clusters.py`: `read_key` takes a keyword-only `waiting` seam that defaults to
  `None`. It is called after the flush and before the read, and also before `input()` where
  there is no `termios`, so it means the same thing on both paths.
* `tests/scripts/test_compare_card_clusters.py`: the key test writes `du` from the seam (two keys
  pressed once the question is up; the first answers) instead of starting `d` at 0.3 s and `u` at
  3.0 s. It runs at a prompt start and a 0.5-second slow start, asserts the seam was called once,
  and keeps its pseudo-terminal, emulator thread and the wait for the early key to arrive.
* `plan_specs/.../t24-...yaml`: Goal phase `Succeeded`.

## Deviations from the spec

None.

## Decisions and assumptions

* **A seam, not a printed line.** Anything printed after the flush would show on the operator's
  terminal, which the spec forbids. The prompt is printed *before* the flush, so a test reading the
  prompt would race the flush just as the timer did. A keyword-only callback that defaults to
  nothing is the only change the script's callers cannot see.
* **The slow start stays in the suite.** It is a parametrized case (`slow-start`, 0.5 s before
  `tty.setcbreak`), so a future change that writes the key early fails every run instead of
  occasionally. It adds half a second.
* **A hang guard, which is not a longer timer.** If the seam is missing or misplaced, the test
  would block forever in `os.read`. A `SIGALRM` interval timer (10 s) raises `TimeoutError` instead,
  and is cleared in `finally` with the earlier handler restored. It writes no key, so the answer
  never depends on it: a correct seam answers `d` at any start delay, and only a seam that lets no
  key through meets the guard. pytest-xdist runs a test in its worker's main thread (checked with a
  probe test under `-n 2`), so `signal.signal` is allowed there. pytest-timeout isn't installed.
* **"One key answers" now has two keys behind it.** The seam writes `du` together, so a `read_key`
  that read more than one key would answer `du` (the two-keys mutant above).

## Operator follow-ups

None.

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
  * Four files, inside `scripts` and `tests/scripts`.
  * The script change is 10 lines: `read_key` gains a keyword-only `waiting=None`, called after
    `tty.setcbreak(…, TCSAFLUSH)` and before `os.read`, and before `input()` where there is no
    `termios`.
  * It prints nothing, and no caller passes it, so an operator at a terminal sees nothing different.
* **The seam is in the one place that works,** and the mutants prove it. Each of these failed both
  cases:
  * the seam before the flush;
  * the seam never called;
  * the flush removed;
  * two keys read.

  The pre-task script fails at the keyword, so the test cannot pass without the seam.
* **The evidence.**
  * Red under the 0.5-second slow start: `assert 'u' == 'd'` in 10 of 10.
  * Green:
    * 400 of 400 (200 per case) at a load of about 7;
    * 66 of 66 in the file;
    * 518 for the files that reach the script, plus the always-run list.
  * ruff, whole-project pyright, the import contracts and `validate_specs` are clean.
* **The decisions are accepted.**
  * A callback rather than a printed line: anything printed after the flush would reach the
    operator's terminal, and the prompt comes before the flush.
  * The slow start kept as a case.
  * The 10-second `SIGALRM` hang guard. It is not a longer timer in place of the fix: it writes no
    key and only turns a missing seam into a failure instead of a hang. It is cleared, and its
    handler restored, in `finally`.
* **The affected set (64 files) was stopped by the bound at a load of 7 to 35**, from the operator's
  index builds and other sessions, with no failure printed. It runs in the pull request's `ci`
  (agreement 10).

scripts/task pr
