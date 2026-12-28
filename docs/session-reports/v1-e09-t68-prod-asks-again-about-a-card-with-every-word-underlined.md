# Session report: v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined

| | |
|---|---|
| Task | `v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined` — Prod asks again about a card that comes back with every word underlined |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t68-prod-asks-again-about-a-card-with-every-word-underlined.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t68-prod-asks-again-about-a-card-with-every-word-underlined.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined` |
| Session status | PARTIAL: everything before the recording is done. ac2 and ac3 need the operator's recording and the PM's go, so the phase stays InProgress <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Everything that needs no recording is built, and the recording is ready for the coach to run.** Nothing is pinned, no model was
called, and prod behaves as before.

* **The first card survives a time limit** on the command line and in the cut worker, in the second question and in its repair.
  The behavior was already on dev. One of the four tests was there, and I added three.
* **The gate is mended.** It expects the second question's answers from `card.markup`'s route.
* **Prod can take the prompt from its pin,** in both places, shown on a made-up manifest.
* **The recording asks about two cards,** `ld-013` and `policy-022`. It should cost about $0.05, and cannot pass its $1.15 cap.

**Look at this first: the report may well miss.** The gate passes only if `policy-022` keeps at least 67.1% of its underline recall.
`policy-015`, the one comparable card, kept 60.6%. At that share the gate fails, by 2.40 points against 2
([the arithmetic](#what-policy-022-has-to-keep)).

## Questions for the PM

1. **May the coach run the recording, at a cap of $1.15?** I recommend yes, on any day but Wednesday. It costs about $0.05, and only
   the answer itself can say whether `policy-022` passes.
2. **If it misses, is that the end of it on Sonnet 4.6?** I recommend yes: pin nothing, leave this task's gate fix and wiring in
   place for `v1-e09-t78`'s candidate, and make no second sample. The spec already rules out another sample made for its score.
3. **Do you accept one line in `debate_workers`, which the spec's package list leaves out?** I recommend yes. The cut worker builds its
   own card selector, so without that line a pin would never reach a student's cut.
4. **Does a call's own timeout count as the command line's time limit?** I recommend yes. `debate-research cut` has no clock for the
   whole job, so a call timing out is the only way its time can run out.
5. **One pull request, or this part first?** I recommend one, after the recording. The recording runs from this worktree, and the gap
   should be short. If `v1-e09-t65` is about to start on the gate's script, merge this part first with `--partial`.

## The time limit: the four tests (ac1)

| Where | The time runs out during | Test | On dev before? |
|---|---|---|---|
| Command line | the second question | `test_cut_command.py::test_a_prod_cut_asks_again_from_its_pin_and_keeps_the_first_card_when_the_time_runs_out[time-runs-out]` | Added |
| Command line | its repair | the same test, `[time-runs-out-in-its-repair]` | Added |
| Cut worker | the second question | `test_cut_job_runner.py::test_a_cut_job_with_no_time_to_ask_again_still_delivers_the_card_it_has[the-second-question]` | Yes |
| Cut worker | its repair | the same test, `[its-repair]` | Added |

**The behavior was never missing.** Both places use one card selector, and dev already tested it for both cases, in
`test_markup_every_word_underlined.py::test_the_first_answer_is_delivered_whole_when_the_second_gives_nothing_better`, cases
`the-jobs-time-ran-out` and `the-jobs-time-ran-out-in-its-repair`. The worker's added case passed the first time it ran.

## The gate's fault

`_answered_by_problems` in `scripts/compare_evals.py` now follows `ASKS_AGAIN`. The script may import nothing of ours, so it holds its
own copy of that mapping, and a test keeps the two the same.

| Case from `v1-e09-t63`'s report | Before | Now |
|---|---|---|
| `card.select` and `card.markup` each on its own route, no second question | matches | matches |
| The same, with `card.mark_again` pinned | **refused** | matches |
| The class on the newer model, `card.markup` on its own route, `card.mark_again` pinned | matches | matches |

**A second question answered by any other model is still refused:** the class's model, a model named nowhere, and `model.repair`'s own
model. Before the fix the gate accepted the first of those.

## What the recording will ask

**The saved folders are all there,** checked by name and count: 88 answers in sample 1, 3 in `policy-015`'s second answer 1, and 124
files in `golden-snapshots`. Sample 1 replays from this checkout exactly as recorded: 40 cards, 86 calls, $2.3682.

**Three cards have every word underlined, the three the spec expects.** There is no fourth.

| Card | Split | What happens | Worst case: question + repair |
|---|---|---|---|
| `ld-013` | dev | asked | $0.2592 + $0.2872 |
| `policy-015` | dev | not asked: saved second answer 1 fits version 3's request, and was kept | none |
| `policy-022` | held-out | asked | $0.2634 + $0.2913 |

* **Worst case: $1.101,** from the budget guard's own figures. The cap is $1.15.
* **Likely cost: about $0.045.** The two cards' first markups cost $0.0195 and $0.0256.
* **Dev's budget has room.** On 2026-12-28 it had $28.00 left for the day.

### What `policy-022` has to keep

This uses the committed figures of sample 1 and `policy-015`'s saved second answer.

| Rule | Now | What it allows |
|---|---|---|
| Held-out underline recall may fall 2 points (13 cards) | 0.668 | `policy-022` may fall from 0.790 to **0.530**, 67.1% of what it has |
| Policy's underline recall floor, 0.52 (12 cards) | 0.573 | after `policy-015`'s loss, `policy-022` may fall to 0.315 |
| LD's underline recall floor, 0.53 (14 cards) | 0.589 | `ld-013` cannot fail it: at zero recall LD would be at 0.553 |

**Selection F1 cannot change,** because a second question changes only the underlining. So the first row decides the result.

`v1-e09-t58`'s six second answers are a thin guide. The three for `policy-015` each kept 60.6% of its recall. The three for `pf-010`
kept all of it, but its passage barely overlaps the coach's, so they say little.

## A cut's $0.75 (ac4)

Version 3's dearest card is `pf-014`, at $0.1426 for its two calls. I ran the real budget guard at $0.75 on saved answers, and asked the
second question of every card whether it needed one or not.

| `pf-014` | Room the guard needs | Result |
|---|---|---|
| As recorded | $0.415 | asked; the card ends at $0.170 |
| Its markup and its second question each repaired | $0.447 for the question, $0.488 for its repair | asked; the card ends at $0.234 |
| Every markup answer at the 16,384-token limit, and repaired | $0.912, with $0.64 spent already | **skipped, and the first card is delivered** |

**Over all 40 cards no job passed $0.75.** At the recorded lengths every card can be asked, and the most any needs is $0.461 (`pf-021`).
With each markup repaired it is $0.615. At the token limit with repairs every question is skipped, and the most spent is $0.644.

## The recording's script

`scripts/record_prods_second_questions.sh` is one command, for one use. This task deletes it when it closes.

**It stops before any call** if it is Wednesday in Chicago, a `DEBATE_` setting is set, a saved file is missing, the checkout has
uncommitted changes, prod's route is not Sonnet 4.6, AWS is signed out, or dev has less than $1.15 left.

**I rehearsed it with stand-ins for AWS, the date, dev's budget and the model.** Each case ran in a scratch folder.

| Rehearsal | Result |
|---|---|
| A Wednesday; a `DEBATE_` setting; signed out; $1.00 left; an uncommitted prompt file | each stops with its own message, and nothing is asked |
| The second call fails | stops, and keeps the first answer |
| Pasted again | asks only for the missing answer, then replays to the same report and prints SUCCESS |
| Pasted a third time | asks nothing and prints SUCCESS |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prod-asks-again-about-a-card-with-every` | In progress | Its command passes. The recording, the gate's verdict and the pin are open |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 the time-limit tests named; the gate expects the second question from `card.markup`'s route, the refused case shown failing first | PASS | [The four tests](#the-time-limit-the-four-tests-ac1). The gate's tests before the fix: 3 failed, 4 passed, the refused case among the 3. After: all pass |
| ac2 prod's report on version 3 with the second question on | NOT RUN | The operator's recording, on the PM's go |
| ac3 the gate passes and everything moves together, or it misses and nothing is pinned | NOT RUN | Needs ac2's report |
| ac4 the second question stays inside a cut's $0.75 or is skipped, with version 3's dearest card | PASS | [The figures](#a-cuts-075-ac4), from the real budget guard on saved answers |
| Node: `uv run pytest packages/debate_core/tests/application tests/scripts -k "markup or compare_evals"` | PASS | 413 passed in 40 s |

**Other checks**

| Check | Result |
|---|---|
| Affected set, `affected_tests.py --run --slow`, once | **Ran no test.** It says the whole selection is affected, because no test names the new script. Working agreement 10 leaves that to CI |
| The changed test files and all of `debate_workers`' tests | 603 passed in 44 s |
| The tests every pull request runs: architecture, specs, the CLI's app, help and factories | 410 passed in 35 s |
| The new wiring's tests before the wiring | 9 failed, 89 passed: 3 command line, 6 worker |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py` | clean; 0 errors; 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |
| `shellcheck` and `bash -n` on the script | clean |

**Left to CI:** the whole selection, `tests/smoke` and the CLI's `bucket_mode` included. This branch changes no file in either.

## Files changed

* **`scripts/compare_evals.py`:** the gate's fix.
* **`card_selection.py` in `debate_core`:** `CARD_MARK_AGAIN_VERSION`, which is None until a report passes.
* **The containers of `debate_cli` and `debate_workers`:** each hands that constant to the card selector. Dev's own setting still wins on
  the command line.
* **`scripts/record_prods_second_questions.sh`:** the recording.
* **Tests:** the gate's, the command line's, the job runner's, the worker's and the manifest's, with one shared made-up manifest in
  `tests/fixtures/card/second_question_pinned.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 13 | 0 | about 2 |

Seven are the gate's, three the command line's, two the worker's, and one ties the constant to the manifest. The worker's five cases for
a failed second question now turn it on through the constant, where they used to replace the selector.

## Deviations from the spec

* **`debate_workers` is not in the spec's package list.** I changed one argument and one docstring line in its container, and its tests,
  because the PM's brief asks for the cut worker to take the pin. Question 3.

## Decisions and assumptions

* **The constant is read where each program is put together,** not inside the selector. A test or the evaluation that builds a selector
  still says for itself whether it asks again.
* **A few words of one card's answer were printed to my screen.** An error in a scratch script showed part of the saved explanation for
  `ld-021`. It is a dev card. No held-out card's text or answer was opened, and my scripts then printed only error types.

## Operator follow-ups

**Only on the PM's go, and not on a Wednesday.** It takes a few minutes and costs about $0.05. If AWS is signed out it says so before
any call, and gives the command to sign in.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined && bash scripts/record_prods_second_questions.sh
```

**A good run** names `ld-013`, `policy-015` and `policy-022` as asked about again, says "this replay reproduces the recording", and ends:

> SUCCESS: prod's report with the second question on is recorded. Send the session everything above

**Anything else ends in a line that starts with STOP** and says what to do. The answers so far are kept, and pasting the command again pays
only for what is missing. What it prints has ids and figures, and no card's text.

**Keep these until this task closes,** all under `~/.debate-intelligence/`: the three folders the spec names, and the new
`t68-prod-asks-again/`.

## Follow-up work

**Step 3, in this task, after the go:**

* **Either way:** commit the report, add it to `docs/data/card-span-committed-reports.md`, run the gate against `main`'s baseline, give
  `policy-022`'s figures on their own, and delete the script.
* **If it passes, in one commit:** the pin, `evaluation_only`, the list of prompts, the named report and the constant in
  `card_selection.py`. With them go the tests that hold today's state, the comments in `config/promoted.yaml`, the runbook, and the
  message in `settings.py` that says prod "asks nothing more of it".

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
