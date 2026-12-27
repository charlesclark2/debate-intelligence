# Session report: v1-e42-t15-a-students-card-says-when-every-word-is-underlined

| | |
|---|---|
| Task | `v1-e42-t15-a-students-card-says-when-every-word-is-underlined` — A student's card says when every word of it is underlined |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t15-a-students-card-says-when-every-word-is-underlined.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t15-a-students-card-says-when-every-word-is-underlined.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t15-a-students-card-says-when-every-word-is-underlined` |
| Session status | COMPLETE |

## Summary

A student's card page now warns when every word of the card is underlined, and when the card has more than 750 words. A card can
show both. The Word file and Copy card are unchanged, and no card is shortened, refused or stripped of underlining.

* **Every word underlined** is judged on the finished card and kept in the cut's record as yes or no. A job from before this task has
  no answer, so its page shows no such warning and opens as before.
* **A long card** is counted when the page is opened, by the command line's own count and limit, which now live in one place in
  `debate_core`. Nothing about length is in the record, so older cards show this warning too.
* **Today's tub opens a new record** as it opens any other, but shows no warning. So the tub is deployed before the worker, and the
  runbook says so.

**Look at first:** [the approved words](#the-words-and-their-approval) and [what today's tub does](#what-todays-tub-does-with-a-new-record).
Nothing was deployed, and no model was called.

## The words, and their approval

The coach approved both on **2026-12-27**. The task's brief gives the date for both. The spec on this branch still says that the first one
waits. The page has them word for word, with the card's own count and the shared limit filled in.

> Every word of this card is underlined, so nothing on it shows what to read. Choose what you will read, and take the underline off the
> rest, before you use this card in a round.

> This card is 2,400 words long. Most cards are 750 words or fewer. Before you use it in a round, choose which underlined words you will
> read. To make it shorter, cut it again and ask for one claim, or trim it from its start or its end. Never take words out of the middle.

I propose no change to either.

**The page for the coach** shows three made-up cards as the real page draws them: every word underlined (117 words), long (2,390 words), and
both (1,201 words). It is on the operator's Mac: `~/.debate-intelligence/t15-card-warnings-coach-page/three-made-up-cards.html`. The coach had
approved the words but had not yet seen this page when the report was written.

## What today's tub does with a new record

"Today's tub" is the code on dev at `4981b12`, before this task. I ran that code on a record written by the new worker's code, with every word
underlined:

* the card's page opens, with Copy card and the download working;
* the student's list shows the cut as *Card ready*;
* no warning is shown, so the student is not told.

It reads the facts it knows by name and passes over the rest. That run used a scratch copy of the old code and is not committed. The committed
test is `test_a_cut_job_record_with_a_fact_this_build_does_not_know_reads_as_it_would_without_it`, which holds every later build to the
same rule. I did not check which commit the deployed tub was built from.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-students-card-says-when-every-word-is` | Done | Its command: 68 passed in 65 s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the record keeps whether every word is underlined, with the second question on, off, refused by the budget and out of time | PASS | `test_a_cut_jobs_record_says_whether_every_word_of_its_finished_card_is_underlined`, 9 cases: each of the four with every word underlined and with one left bare. Both stores pass the same contract tests. All failed first |
| ac2: the page warns for the first card and not the second, and an older record opens as today | PASS | `test_a_cut_page_warns_of_every_word_underlined_and_of_a_long_card`. The cases that expect a warning failed first. The others, the older record among them, passed before and after, as they should |
| ac3: the Word file and Copy card are the same with and without the warning | PASS | `test_a_cut_cards_copy_and_file_are_the_same_with_and_without_its_page_warnings` for what the tub gives, and `test_a_cut_jobs_word_file_is_the_same_whatever_its_record_says_of_its_underlining` for the file the worker writes |
| ac4: the coach has approved both warnings' words (operator) | PASS | [Approved on 2026-12-27](#the-words-and-their-approval), as the brief says |
| ac5: the long-card warning past 750 words with the card's own count, both warnings together, one count and one limit | PASS | The same page test: 750 words says nothing, 751 warns, and 1,234 with every word underlined shows both. The command line's tests are unedited and pass |
| Node: `uv run pytest packages/debate_core/tests packages/debate_api/tests packages/debate_workers/tests -k "cut and (underlined or long)"` | PASS | 68 passed in 65 s |

**Red run.** Against a skeleton that had the names and did nothing, 25 cases failed. One of them failed because the test built an invalid card;
with that fixed, it failed on the count as it should. Two others also needed a correction once the code was in: the page already had a cite warning,
and a Word file holds ids that are new each time, so the test compares the part a reader sees.

**Deliberate breaks.** 14, each alone. 12 were caught at once. Two ways of miscounting a card's words were missed, because the test's example gave
the same number either way. The example was changed, and both are now caught.

## Checks run

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 394 of 957 test files: 12,891 passed in 469 s, then 55 slow tests in 77 s. After it, only the example in `test_finished_web_card.py` changed; that file: 11 passed |
| The command line's `cut`, `daily`, `find` and warning tests, after the move alone | 203 passed |
| The cut pages in Chromium, at three sizes | 3 passed |
| `ruff check .`, `ruff format --check .`, `pyright` (whole project), `lint-imports` | clean, 0 errors, 24 contracts kept |
| `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |

**Left to the pull request's CI,** which must be green before the merge: 61 files, 585 tests, in `tests/smoke` and
`packages/debate_cli/tests/bucket_mode`. This task changed none of them.

## Files changed

* **`debate_core.evidence`:** `card_length.py` is new and holds the count and the limit of 750. `underline_share.py` can ask its every-word
  question of a finished card; both forms share one loop.
* **`debate_core.application.cut_jobs`:** the runner judges the card, the record and the page's view carry the answer, the finished card
  knows its number of words, and `page_words.py` has the two warnings.
* **`debate_core.integrations.cut_jobs`:** writes the answer as a yes or no, and reads a record without one as unknown.
* **`debate_api`:** the page shows each warning above Copy card, in the style of the ones already there.
* **`debate_cli`:** `card_notes.py` uses the shared count and limit. Its note does not change.
* **`docs/runbooks`:** `cut-worker.md` says the tub goes before the worker, and why. `evidence-search.md` named the two in the other order, and now
  agrees.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 10 (30 cases, 4 of them in the shared store tests) | 0 | about 9, in one process |

The cases pass 25 because ac1 asks for four states of the second question with two answers each.

## Deviations from the spec

None in what was built. The spec on this branch still says that the first warning's words wait for the coach. The brief says that both were
approved on 2026-12-27, and I followed it.

## Decisions and assumptions

* **"Every word" is `v1-e09-t58`'s rule:** every letter and digit. A full stop left bare does not count as a word left bare, and a highlight is
  not an underline.
* **The count is of the quotation alone.** A cut mark or a word added in brackets is not counted, as on the command line.
* **The page writes 1,201 and the command line writes 1201.** The approved words have the comma, and the command line's note was not to change.
* **The limit of 3,000 in `search_pages.py`** is for something else and was left alone.

## Operator follow-ups

* **Show the coach the page** named under [the words](#the-words-and-their-approval). Nothing waits on it unless the coach wants a change.
* **At the next deploys `v1-e42-t11` needs, deploy the tub before the worker,** in dev and in prod. The commands are the runbooks' own:
  [the tub](../runbooks/evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront), then
  [the worker](../runbooks/cut-worker.md#a-new-image-later).

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at `bcf537c`.

* **The code does what the spec asks.** Whether every word is underlined is judged on the finished card, and the record keeps only a yes or a no. The length is counted when the page is opened, with the command line's own count and limit, and is in no record. An older record gives no warning about underlining and opens as before. I planted eight faults of my own, and the tests caught all eight.
* **The words** on the page are the approved ones. The coach approved both on 2026-12-27, and the spec on dev now says so.
* **The coach's look is done.** On 2026-12-27 the coach opened the page of three made-up cards and liked how both warnings look. I could not open that page myself: I read the template and the tests.
* **Joined with dev.** At `0b7fc4a3`, 12,030 related tests passed and one failed: a caselist bundle test about SQLite's free pages. It fails the same way on dev without this task, on my machine only as far as I know, so it is not this task's. At `c6b91e00`, today's dev, it merges without a conflict, and 1,084 tests of the cut job, its page, the worker, the specs and the documents pass.
* **Left to the pull request's CI:** `tests/smoke`, the CLI's `bucket_mode` tests and the browser tests, which I did not run. They must be green before the merge.
* **The deploy order, the tub before the worker, is right.** It matches `v1-e42-t11`'s ruling. Two places still say the opposite, and `v1-e42-t11` corrects them: the promotion runbook ("Deploy the cut worker before the tub") and the trial cut's list in `cut-worker.md`. Until then, `v1-e42-t11`'s order counts: cutting off, the tub, the worker, the check, cutting on.
