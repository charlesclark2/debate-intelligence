# Session report: v1-e42-t22-a-students-card-says-when-it-joins-two-distant-parts

| | |
|---|---|
| Task | `v1-e42-t22-a-students-card-says-when-it-joins-two-distant-parts` — A student can't save a card that joins two distant parts of the article |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t22-a-students-card-says-when-it-joins-two-distant-parts.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t22-a-students-card-says-when-it-joins-two-distant-parts.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t22-a-students-card-says-when-it-joins-two-distant-parts` |
| Session status | PARTIAL: one criterion is the coach's to close |

## Summary

A student whose card joins two distant parts of the article can read it on its page, and can't copy or download it. The
server refuses both addresses before anything is opened or recorded. That cut doesn't count toward the student's day, and
every dollar stays spent. A finished cut whose record has no answer is kept back in the same way, and counts. The coach's
own cuts keep both buttons and every warning.

**The phase stays InProgress for one reason: `ac6`, the coach seeing the page.** Everything else passes. The pictures for
the coach are on the operator's Mac, at `~/.debate-intelligence/t22-joined-card-coach-page/three-made-up-cards.html`: a
student's joined card, the coach's own joined card, and a student's cut with no answer.

**One question for the PM** is under [Decisions](#decisions-and-assumptions): should the long card's warning and the
underlining one also go from a student's card with no answer?

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| The plan's one node | Its command passes | 1,556 tests, run by package to stay inside the 115 seconds: `debate_core` 1,060 passed (44 s), `debate_api` 327 passed (5 s), `debate_workers` 169 passed (30 s) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the record says yes for a gap over 5,000 and no otherwise | PASS | `test_a_cut_jobs_record_says_whether_its_card_joins_two_distant_parts`: 5,000 is no; 5,001 is yes, also when the model names the passages backwards; small gaps that add up to more are no; one far gap among small ones is yes; one passage as long is no. `test_a_far_gap_a_trim_cut_off_the_card_does_not_count` covers a gap a later step cut off. All failed first |
| ac2: a student's joined card, and one with no answer, has the words, no button, no copy, no file and no record | PASS | `test_a_cut_page_shows_a_card_that_joins_distant_parts_and_a_student_no_button`, `test_a_typed_address_gives_a_cut_that_joins_distant_parts_to_the_coach_alone` and, in the service, `test_a_students_cut_that_joins_distant_parts_or_may_is_never_given_and_leaves_no_record`. All failed first; for the page test see the note below |
| ac3: the coach's own joined card has the shorter words and both buttons, and nothing else changes | PASS | The same page and address tests as the coach, and `test_the_coachs_own_cut_is_given_and_recorded_though_it_joins_distant_parts`. The other cards were compared with the code before this task: see the note below |
| ac4: every route listed, and hand selection said | PASS | [The routes](#the-routes-that-touch-a-cut) below; `docs/runbooks/cut-worker.md`, "A new image, later" |
| ac5: the count comes back once and no dollar does | PASS | `test_a_students_joined_cut_job_gives_back_its_count_once_and_no_dollar`, in the shared contract, so on the DynamoDB store (moto) and the fake: a student's joined cut, the coach's, and a cut with no answer or a no, each at a known and an unknown cost, each ended twice and then deleted. `test_a_cut_job_run_twice_gives_a_joined_cards_count_back_once` runs the worker twice. All failed first |
| ac6: the coach has seen the page as a student and as the coach | NOT RUN | Only the coach can. The pictures are made (path above) |
| Node: `pytest … -k cut` | PASS | The same three runs: 1,060, 327 and 169 passed |

**Shown failing first.** The names were added with bodies that decide nothing, and the tests were run on that: 44 failures in
`debate_core` and 10 in the API and the worker, plus the 3 browser cases. One of those reds was no proof. The page test
(5 cases) first failed on a mistake in the test, which read the card's text wrongly. With the test corrected and
`kept_back` made to keep nothing back, its two student cases fail for the right reason. With the words taken out, the
coach's case fails too.

**Two faults the affected set found.** The measure took for granted that a cut is one passage. In the product it always is,
but a test fixture makes older cards whose passages were never joined, and there it stopped with an error. It now reads any
number of passages, and three of the breaks below were repeated on it. The second: a selection written out and read back
has no answer, where the original says no. That is right, so the test that compares the two now says so.

**Every other card is the same by a character.** Before any change, 576 answers were saved from the old code: pages,
copies, files and status, for a student and for the coach, over four cards, three findings of missing text and three
answers on underlining. The new code gives the same bytes for 468 of them. The other 108 are all a student's cut with no
answer, which this task changes on purpose. The comparison was a scratch test and is not in the repository.

**Breaks on purpose.** 18 single changes were made to copies of the code, and the tests caught all 18. They include the sum
of the gaps for the largest, 5,000 counted as far, a gap counted after a trim, no answer taken for a no, the coach refused,
the count kept at an unknown cost, the dollars given back, and a record written before the refusal.

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once | 519 test files: **13 failed and 148 errors,** 15,421 passed, and 59 slow tests passed. All 161 came from two faults of this task, fixed since. The 11 files they were in, and the two of this task that read the measure, then gave 596 passed. The whole set was not run again |
| `test_tub_look_in_chromium.py` and `test_cut_page_in_chromium.py`, `-m slow` | 14 and 3 passed |
| `tests/scripts/test_tub_cut_runbook.py`, `tests/docs/test_cutting_access_runbook.py` | 88 passed |
| `ruff check .`, `ruff format --check .` | clean |
| `pyright`, whole project | 0 errors |
| `lint-imports`; `check_thin_handlers.py` | 24 kept, 0 broken; OK |
| `validate_specs.py`, `check_command_blocks.py`, `check_links.py` | OK |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. This task changed no file in either. Also a second run of the affected set, after the two fixes below |

### The routes that touch a cut

Each is for the account that asked for the cut. Anyone else gets "not found", as before.

| Route | What it gives | A student's joined card, or one with no answer |
|---|---|---|
| `GET /cut` | The form, and the student's own sentences with each cut's state | The same: no part of a card |
| `POST /cut` | The new cut's address | The same: no part of a card |
| `GET /cut/{id}` | The whole card on its page | The whole card and the warning, with no Copy card and no Download |
| `GET /cut/{id}/status` | What the cut is doing, or that it is over | The same: no part of a card |
| `GET /cut/{id}/copy` | The card's text for the clipboard | Refused: 403 and the page's own sentence. No record is written |
| `GET /cut/{id}/card.docx` | The Word file | Refused: 403 and the same sentence on a page. No record is written |
| `POST /cut/{id}/delete` | The form's address | The same: no part of a card |

No other route reads a cut's files. The search pages' downloads take cards from the evidence index only, and the `tub
cutting` commands read no cut. **A student can still select the card's text on the page by hand, print it or take a picture
of it.** Nothing stops that or records it, and the runbook says so.

### What a student sees as "cuts left today"

At prod's caps, for a day of nothing but joined cards. The form counts only cuts it is sure of, each at its whole $0.75.

| After | At $0.07 or $0.10 a card | At an unknown cost |
|---|---|---|
| no cut | 2 | 2 |
| 1 joined card | 1 | 1 |
| 2 joined cards | 1 | 0: no more today |
| 5 joined cards | 1 | cannot happen |

So the number falls from 2 to 1 after the first joined card, though that cut doesn't count, because its dollars do. It
reaches 0 after the 8th card at $0.10, with $0.80 spent, and after the 11th at $0.07, with $0.77 spent. No cost takes the
account past $1.50, counting the running cut's whole $0.75. The test is
`test_a_student_with_nothing_but_joined_web_cuts_is_stopped_by_the_days_dollars`.

## Files changed

- **`debate_core.evidence`, `debate_core.application`:** the measure (`far_passages.joins_distant_parts`), carried on the
  selection and on `CutResult`.
- **`debate_core.application.cut_jobs`:** the record's answer; `kept_back`, the one rule for who may take a card away; the
  refusal in the service; the count in `settlement_of`; the approved words.
- **`debate_core.integrations`, `debate_core.testing`:** the DynamoDB store, the fake and their shared contract.
- **`debate_api`:** the page, its template and the two refusals.
- **`docs`:** the runbook, a dated line in ADR-0021 (2), and one sentence on `tub cutting usage` in the accounts guide.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 66 cases, in 13 new tests and 4 more cases of one old test | 0; one test was renamed because it now also covers this answer | about 10, summed over the tests; less on several workers |

This is over 25 because the task is access control and spending: the cases are both roles, both routes, three answers and
both stores.

## Deviations from the spec

**"8 to 12 cuts" is 8 to 11.** The spec and the brief say one student could make about 8 to 12 cuts a day at $0.07 to $0.10
each. The sum gives 8 at $0.10 and 11 at $0.07. Twelve needs a cost of about $0.068 or less. The test and ADR-0021 say 8 and
11. No behavior depends on this.

## Decisions and assumptions

- **Question for the PM: the other warnings on a student's card with no answer.** The spec takes away the long card's warning
  and the underlining one from a student's *joined* card only, so a card with no answer keeps them. But the reason fits it
  too: advice on trimming a card is no use when the card can't be saved. I recommend taking them away there as well, in one
  line of `cut_pages.py`. It affects only cards cut before the new worker, for seven days at most.
- **No answer is never read as a no,** at any step from the measure to the page.
- **The coach's own card with no answer** has both buttons and no line about it. No words were approved for that case.
- **The two addresses answer 403** with the page's own first sentence. The one about the day's cut is on the page alone.
  The file's refusal uses the site's existing refusal page and its heading "Your cut".
- **The worker still makes and keeps the Word file.** Only the tub decides who gets it.
- **`FAR_PASSAGES_REVISION` is not raised:** neither the distance nor the rule for a better answer changed.
- **One existing test now expects something else:** `test_artifact_round_trips_through_its_stored_form`. The answer is not
  written into a stored selection, as with its neighbor for passages that touch, so it comes back as unsaid.
- **No word needs changing,** in my view.

## Operator follow-ups

**Show the coach the three pictures,** for `ac6`. Open
`~/.debate-intelligence/t22-joined-card-coach-page/three-made-up-cards.html` in a browser on the operator's Mac.

**At the next deploy, in each environment:** cutting off, then the tub, then the worker
([the order](../runbooks/cut-worker.md#the-order-of-the-deploys)). An older tub shows a joined card with both buttons and no
warning, while the new worker already gives the count back. A new tub keeps back every card an older worker made for a
student, for up to seven days. No Terraform change is needed.

## Follow-up work

`v1-e42-t23` can read this record's yes or no. It must treat a record with no answer as its own case.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete, at 9031e60. **`ac6` is met: the coach looked at the three made-up cards on 2026-12-28 and said that all of the wording looks right.** Nothing else is open, so the Goal is set to Succeeded in the commit that carries this review.

Checked by the PM, joined with dev on 2026-12-28:

* **The affected set, which the session did not run again.** The PM ran every fast test but `tests/smoke`, `bucket_mode` and one script test file: 29,138 pass and 67 fail. The same 67 fail on dev without this task, in the PM's container, so none comes from this change. The two faults the session fixed do not come back. The slow tests and what was left out are CI's, which must be green.
* **Thirteen faults planted, all caught:** the coach refused, no answer taken for a no, the server giving the copy, the server giving the file, 5,000 counted as far, a gap counted after a trim, the count given back with no answer, the dollars given back, the buttons shown, the answer lost by the store and by the worker, the gap measured after the passages are joined, and the long card's warning left on a joined card.
* The refusal comes before the card is opened and before any record, and one rule (`kept_back`) serves the page, both addresses and the count.

**The question, ruled: leave the two other warnings on a student's card with no answer.** The reason given for removing them is right, but no student has cutting yet, and the deploy goes tub first with cutting off. So nobody should meet this page, and it isn't worth a change to finished code.

"8 to 11" cuts is right, and the spec's "8 to 12" was the PM's rounding. For the next deploy: cutting off, the tub, then the worker, and never the tub rolled back alone while cutting is on.
