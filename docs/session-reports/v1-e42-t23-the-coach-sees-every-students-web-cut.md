# Session report: v1-e42-t23-the-coach-sees-every-students-web-cut

| | |
|---|---|
| Task | `v1-e42-t23-the-coach-sees-every-students-web-cut` — The coach sees every student's web cut for 90 days |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t23-the-coach-sees-every-students-web-cut.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t23-the-coach-sees-every-students-web-cut.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t23-the-coach-sees-every-students-web-cut` |
| Session status | PARTIAL: everything is built and tested; ac6 and ac7 are the operator's, so the Goal stays InProgress |

## Summary

A coach now has a page, **What debaters cut**, that lists every student's web cuts of the last 90 days by name, and a page for
one cut. A student's own pages still answer for 7 days. *Delete this cut* is now *Remove from my list*: it erases nothing, and the
coach still sees the cut, with a mark. Each opening is in the audit log before the page is sent. The approved words, policy 1.30,
the guide, ADR-0021 and the website's draft are in the same change as the code.

**Look at these first:**

1. **Don't apply prod from today's `main`.** The promotion record says prod's open apply may be made from 2026-12-28. `main` at
   `754d35b` holds the delete permission of `v1-e42-t04` and not this task, so that apply would give prod's tub a permission it
   has never had. It should wait for the promotion that carries this task. The runbook now says so, and refuses such a `main`
   ([what was checked](#prods-terraform-what-was-checked)).
2. **Is dev's Anthropic key applied?** No record says so. It has to be done before the tub is deployed, or dev's plan for this
   task holds five changes and the runbook's block refuses it.
3. **Some of the approved sentences aren't true on a coach's own cut.** Nothing was changed. [Other words are
   proposed](#words-that-arent-true-for-a-coachs-own-cut).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-coach-sees-students-cuts` | Done, but for ac6 and ac7 | Its command, `pytest packages/debate_core/tests packages/debate_api/tests packages/debate_workers/tests -k cut`, selects 1,663 tests, run by package to stay inside the 115 seconds: `debate_core` 1,095 passed (38 s), `debate_api` 399 (11 s), `debate_workers` 169 (42 s) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach sees every student's cut, with everything listed and the two marks, and no coach's cut | PASS | `test_student_cuts.py` (17 tests) and `test_coach_cut_pages.py` (12): `test_the_coach_lists_every_students_cuts_newest_first_and_no_coachs`, `test_a_cuts_coach_page_shows_who_asked_for_what_the_article_and_the_card_and_changes_nothing`, `test_a_cut_is_marked_joined_only_where_its_record_says_so` (yes, no, no answer), `test_a_cuts_coach_page_says_why_there_was_no_card`, `test_the_coachs_own_cut_and_an_id_nobody_has_are_no_page_of_a_students_cut`. All failed first |
| ac2: students are refused on every coach page and on each other's cuts; day 7, 8, 90 and 91 | PASS | `test_a_student_is_refused_on_every_path_of_the_coachs_part_even_for_their_own_cut`, `test_someone_elses_cut_page_card_file_and_removal_answer_as_if_there_were_none`, and `test_one_cut_answers_its_student_for_seven_days_and_the_coach_for_ninety`: with a set clock, just before 7 days, at 7, at 8, just before 90, at 90 and at 91, for a kept and a removed cut, for both readers. All failed first |
| ac3: recorded before the page is sent; no record, no page; nothing of the cut in the audit or a log | PASS | `test_each_page_of_cuts_the_coach_opens_is_recorded_with_the_coach_and_the_job`, `test_a_page_of_cuts_that_cannot_be_recorded_or_read_is_not_sent`, `test_the_list_and_each_cut_the_coach_opens_are_recorded_with_the_coach_and_the_job_alone`, and the record's schema test. All failed first |
| ac4: removing erases nothing and gives no cut back; removing the account erases both; an older worker reads the new record | PASS | `test_a_student_removes_their_own_cut_job_and_nothing_is_erased_and_nothing_of_theirs_answers_for_it`; `test_removing_an_account_and_its_cutting.py`, where the coach sees the cut before and not after; `test_a_worker_from_before_the_coachs_view_runs_a_cut_job_this_tub_wrote_and_loses_nothing`. Also the real code of `f1cdbc8` claimed, ran and ended a record written by the new tub, on a stand-in table: a scratch run, not in the repository |
| ac5: the approved words, exactly, with the code; the policy says from when | PASS | A scratch script read each quoted sentence out of the spec and looked for it in the page, policy, guide or website file that must carry it: all are there word for word, and the three old sentences are gone. `test_cut_page.py` and `test_coach_cut_pages.py` hold the pages' words. The website page still has `draft: true` |
| ac6: each environment's plan holds only the 90 days and the permission taken away; the PM reads it; applied after the new tub; the date recorded (operator) | NOT RUN | Needs AWS credentials and the deployed tub. The Terraform is written and tested. [Dev's steps](#operator-follow-ups) are in the runbook. **In prod the criterion can't be met as written:** prod's one plan also holds `v1-e42-t09`'s and `v1-e42-t14`'s changes, and goes before the tub, as the PM expected |
| ac7: in dev, a made-up student's cut seen, removed and still seen (operator) | NOT RUN | Needs the deploy and ac6 first. The eight steps are in the runbook |

**Shown failing first.** The names were added with bodies that decide nothing, and the tests run on that: 45 failed and 292 passed
in `debate_core`, and 31 failed with 11 errors in the API, among them a student getting a `200` on the coach's page. The new Terraform tests
failed on the old Terraform: 1 of 14 in `tub_cut` and 3 of 29 in `evidence_search`.

**Breaks on purpose.** 20 single changes were made in copies of the code, and the tests caught all 20. They include: a coach's own
cut listed, a page sent without its record, "no answer" marked as joined, a removed cut still open to its student, day 7 still open,
the username in the record's printed form, a removal that writes a record that is gone, the coach's part open to a student, and
prod planned from an old `main`.

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once | 14,367 passed in 384 s, and 59 slow tests passed in 59 s. Nothing failed. Two test names were corrected after it, and their file run again: 51 passed |
| `terraform test`, both modules, offline | `tub_cut` 14 passed, `evidence_search` 29 passed; `terraform fmt -check` clean |
| Website: 7 content, policy, routes and structure test files, in a scratch copy | 371 passed. The site's other tests are left to CI |
| `ruff check .`, `ruff format`; `pyright`, whole project | clean; 0 errors |
| `lint-imports`; `check_thin_handlers.py` | 24 kept, 0 broken; OK, 93 handlers |
| `tflint`, the two modules and both environments | clean |
| `validate_specs.py`, `check_command_blocks.py`, `check_links.py` | OK |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` (this task changed no file in either), and the rest of the website's checks |

### How the list stays fast

No page reads 90 days of cuts. A page of the list walks back a day at a time and stops at the first whole day that brings it to 25
cuts. *Older cuts* goes on from there. For each day it passes it makes one small read, the team's tally, which names that day's
accounts. For each of those accounts it makes one query of the owner index, held to that day, and then one read a cut. It opens no
card. So an empty season costs at most 91 small reads. A busy day is limited by the caps: prod's team day is $3, which is about 30
cuts at the planning figure. **This is reasoning from the calls made, not a time measured in AWS.**

It needs no new AWS permission, no scan and no new index: `GetItem`, the owner index's `Query` and `UpdateItem` are all the tub has
today.

### Prod's Terraform: what was checked

From the runbooks' records and from git, on 2026-12-28. AWS was not asked.

| The PM's reading | Found |
|---|---|
| Prod's tub was never given the delete permission | **True, by the records.** Prod's function role was last applied on 2026-12-25 from `f325570`, which holds no such statement. `v1-e42-t04` added it on 2026-12-26, and prod's later apply is recorded as open |
| Prod's waiting plan would carry this task's two changes with `v1-e42-t09`'s and `v1-e42-t14`'s | **True for a `main` that holds this task,** and not for today's. `main` at `754d35b` holds `v1-e42-t09` and `v1-e42-t04`'s delete, and neither `v1-e42-t14` nor this task |

So one apply before prod's tub takes nothing away from it, if it is made after the promotion that carries this task. It should read
`2 to add, 7 to change, 0 to destroy`: the eight changes expected before, and the 90 days. The permission needs no line of its own,
since it is never added. The runbook says this, its block expects exactly those nine, and it stops on a `main` that would add the
delete. The PM also checks in the plan's text that no delete is on the old side.

**No other use of the permission was found.** Only the old delete used it. `tub users remove` runs as the coach's `TubAccounts`, which
has its own two statements, and they stay.

### Every other place that said 7 days, "only to you" or "delete"

| Where | What was done |
|---|---|
| *Cut a card*, a cut's page, the coach's page | The approved words. *Each one is kept for 7 days* became the approved line. *You have no cuts from the last 7 days* stays: it is about the student's list |
| Two messages when a removal fails, and the status after one | Reworded from "delete" ([below](#small-words-nobody-has-approved)) |
| The address `/cut/<id>/delete` | Kept. A page opened before the deploy still sends it, and it now removes |
| Policy 1.30 | The approved words in the four places the spec names, from when they hold, the version note and the approval table. *Deleting the job on the tub does not delete it*, about Anthropic's copy, stays: it is true, and not one of the approved changes |
| ADR-0021 | Dated lines at who reads a job, the permission table and under it, the username, the audit log, how long things are kept, removing, V2's table, ruling 7 and the rejected alternative. The old text stays |
| `docs/adr/README.md` | *jobs kept 7 days* corrected |
| The guide | The two approved paragraphs. `remove` now says that it erases the cuts from the coach's page too. *No command here reads a cut* stays and points to the page |
| `cut-worker.md` | The bucket's row, the role check in both environments (two deletes now refused), the trial cut, the order of the deploys, what an older tub gets wrong, what to record. `v1-e42-t04`'s section is now two lines of history |
| `annual-purge.md`, `dev-to-main-promotion.md`, `evidence-search.md` | The 90 days; prod's open apply waits; the two new records in the log table |
| The website's draft | The two approved sentences |
| Code comments and docstrings | The record, the service, the ports, the store, account removal, the audit and the Terraform files, with the modules' READMEs |
| `tub users` and `tub cutting` texts | Read, and still true, so unchanged. `tub cutting usage` still shows no sentence and no card |
| 7 days for a temporary password, a removal request, an unfinished upload, a late weekly run, a caselist week | Other things. Unchanged |
| Earlier session reports and task specs | Records of their day. Unchanged |

## Files changed

| Where | Why |
|---|---|
| `debate_core.application.cut_jobs`, `ports`, `tub` | Two lifetimes, the username and the removal time, the coach's reads (`student_cuts.py`), one check of a card for both readers (`result.py`), the two audit actions |
| `debate_core.integrations.cut_jobs`, `testing` | The same in DynamoDB and the fake, held by one contract |
| `debate_api` | The coach's two pages, the words, and a rule that every path under `/coach` is the coach's alone |
| `infrastructure` | 90 days for the files, and the tub's role loses its two deletes |
| `docs`, `site/content` | The words, the policy, the ADR and the operator's steps |
| Tests | Below |

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 38 functions | 2: the delete that erased a job's files first, and the one kept to try again when they could not be erased. 17 more were rewritten or renamed for the new rule | About 2 (the two new files, the new contract cases and the new store tests: 70 cases, 2.1 s in one process) |

More than 25, because this is access control over what minors wrote: who may open a cut, until when, and what is recorded.

## Deviations from the spec

- **Files outside the spec's packages.** `docs/data/tub-audit-record.schema.json`, because it lists every audit action and a test
  compares it with the code. `tests/scripts` and `tests/docs`, because the runbook's and the Terraform module's tests are there.
- **ac6 in prod.** The spec says that each environment's plan is applied after the new tub and holds only this task's changes. In prod
  neither is so, as the PM's message of the build expected. The runbook follows the message.
- **ac7 puts a made-up student in dev's `card-cutting` group.** The runbook's rule is that nobody is in that group until `v1-e42-t11`. The
  check needs one account there, so the runbook makes it a made-up one, held by the coach, the only one, and removed at the end.

## Decisions and assumptions

- **A form sent again** for a cut that has left the student's list starts nothing and says "Reload the page and try again." It used
  to start the same job again once the old record was gone. It can't now, because the record is still there.
- **Every path under `/coach` is refused to a student,** also one that a later task adds and forgets to protect.
- **The coach's page of a cut shows what the spec lists,** and not the cite warning or the length warning that the student sees.
- **An address with an unreadable day** is no page. One before the 90 days gives an empty list.
- **A cut asked for before this task** shows *Username not recorded*, keeps its 7 days in the table, and its files may stay up to 90
  days in the bucket, where no page reaches them. In dev those are the coach's own.

### Words that aren't true for a coach's own cut

A coach's own cuts are not in the list, so no other coach can open them. A coach sees these approved sentences all the same. They
were left as they are, as asked. Proposed for a coach only:

| Where | The approved words say | Proposed for a coach's own |
|---|---|---|
| Above the form | "Your coach can see everything you cut here … for 90 days …" | "This site shows your own cuts only to you, for 7 days. Use this for debate work only." |
| Below the form | "If a card looks wrong, tell your coach." | No line |
| A cut's page | "Your coach can see this cut. Other students can't. If something here looks wrong, tell your coach." | "This site shows this cut only to you." |
| Remove from my list | "… Your coach can still see it until 90 days after you asked for it. …" | "This takes the cut off your list, and you won't be able to open it again. It doesn't give you a cut back." |

One more limit: "Your coach can see it for 90 days" is not yet true of a cut made in dev between the tub's deploy and the apply, whose files would
go after 7. That is why the runbook has both on one day.

### Small words nobody has approved

The pages needed these, and the spec gives none: "This cut is still running. You can take it off your list once it finishes."; "The cut
could not be taken off your list right now. Try again in a minute."; the heading "Remove from my list"; on the coach's pages "A debater's
cut", "Student", "Asked for", "Sentence", "Link given", "None", "State", "What the student was told", "Username not recorded", "Older
cuts", "No cuts to show.", "Back to Coach", "Back to What debaters cut", "The card can't be opened right now. Try again in a minute." and
"Debaters' cuts can't be opened right now. Try again in a minute."

## Operator follow-ups

After the merge, in dev, and never on a Wednesday. The full steps are in the [runbook](../runbooks/cut-worker.md#the-coach-sees-students-cuts-v1-e42-t23).

1. See that dev's Anthropic key apply is done ([its section](../runbooks/cut-worker.md#dev-the-plan)). If not, do it before the tub, from `f1cdbc8`.
2. Cutting off, then the tub, by [the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys).
3. The same day, [this task's plan](../runbooks/cut-worker.md#dev-the-plan-after-the-new-tub). It must show exactly this, and **the PM reads it before the apply**:

   ```text
   Plan: 0 to add, 2 to change, 0 to destroy.
   update module.evidence_search.aws_iam_role_policy.function: policy
   update module.tub_cut.aws_s3_bucket_lifecycle_configuration.results: rule
   ```
4. The apply, then the role check: sixteen `ok` lines.
5. The worker, and the check of its commit.
6. [The made-up student's cut](../runbooks/cut-worker.md#the-coach-sees-a-made-up-students-cut-in-dev), which is ac7.

Prod waits for the promotion that carries this task: [one plan of nine changes, before prod's tub](../runbooks/cut-worker.md#prod-the-plan-and-the-apply).

## Follow-up work

- The words for a coach's own cut, if the coach approves them. A small change to two templates (E42).
- `docs/runbooks/cut-worker.md` is about 1,600 lines. The applies that are done could move to a record of their own.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, partial. ac1 to ac5 pass. ac6 and ac7 are the operator's, after the tub's next dev deploy.

What I checked, on this branch joined with today's `dev` (75ffa30b):

* **Privacy.** Every path under `/coach` needs the coach's role. A student reaches only their own cuts, for seven days or until they remove them. The coach still sees a removed cut. The access is recorded before a page is sent, and if the record can't be written no page is sent. The username stays out of the job's `repr`.
* **Tests.** 10,198 related tests pass, and so do lint and types. I planted 15 faults and the tests caught 14. The one they missed is a log line that would hold the coach's opaque account id, which no code writes today.
* **One clash and one stale test.** Two import lines clash in `test_cut_job_routes.py`. Eight browser tests of `v1-e42-t05`'s dev journey fail once the two are joined, because their stand-in still played the old page. The commit after the merge makes them use this task's real pages, and all 22 pass. The journey's script needed no change and passes on these pages. No product code changed.

The five points:

1. **Prod's apply:** yes. It waits for the promotion that carries this task, and goes before prod's tub: 2 to add, 7 to change, 0 to destroy.
2. **Dev's Anthropic key:** nobody is sure that `v1-e42-t14`'s apply was made in dev, so a read-only check comes first. If it was not made, it is made alone, before the tub is deployed, from a `dev` commit without this task (`f1cdbc8` or `75ffa30b`; their infrastructure is the same). It needs no key: Terraform writes a placeholder, and the worker asks for no key while every route is Bedrock's. The Console steps wait until a route moves.
3. **The coach's own cuts:** the pages must not say something untrue, so the coach's own words are fixed before the dev deploy, once the coach approves them. They don't hold this merge. `v1-e42-t26` can carry them, because it changes the same pages.
4. **The small words:** the coach reads the list before the deploy. Any change goes with point 3.
5. **The made-up student in dev's card-cutting group:** yes, for ac7 only. The account is removed at the end.
