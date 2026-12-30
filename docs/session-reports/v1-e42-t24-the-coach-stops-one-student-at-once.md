# Session report: v1-e42-t24-the-coach-stops-one-student-at-once

| | |
|---|---|
| Task | `v1-e42-t24-the-coach-stops-one-student-at-once` — The coach stops one student's cutting at once, from the site |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t24-the-coach-stops-one-student-at-once.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t24-the-coach-stops-one-student-at-once.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t24-the-coach-stops-one-student-at-once` |
| Session status | PARTIAL: ac1 to ac3 pass; the coach has approved the words; ac4's try in dev comes after the deploy <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**A coach can stop one student's cutting from the site, and it holds from the student's next request.** The page of one cut has a new part, *This
student's cutting*, with *Stop cutting* and *Give cutting back*. The stop is checked inside the one write that starts a cut, so two requests
at the same moment are both refused. It has no end date.

**ac1 to ac3 pass. ac4 is half done:** the coach approved [the words](#every-new-sentence-for-the-coach) and the [sample pages](#sample-pages) on 2026-12-30, and
tries the button in dev after the merge. So the Goal stays `InProgress` and the task merges `--partial`.

**No new permission is needed,** and [the tub alone is deployed](#operator-follow-ups). There is [one question for the PM](#one-question-for-the-pm). Nothing was deployed, planned
or applied, and no AWS or model call was made.

## The permissions, from the files

The stop is one item in the job table: `HOLD#<account>` / `STOP`, a yes or a no and when it was set. It is in the partition the PM expected, and what exists is enough.

| Who | What it does to the stop | What allows it |
|---|---|---|
| The tub | Reads it, checks it in the write, sets it | `infrastructure/modules/evidence_search/main.tf`, `CreateReadAndUpdateCutJobs`: `GetItem`, `PutItem`, `UpdateItem` and `ConditionCheckItem` on the whole table |
| The command line | Reads it, ends it, gives it an expiry on a removal | `infrastructure/modules/evidence_search/pilot_access.tf`, `TubAccounts`: `GetItem` and `UpdateItem` on `HOLD#*` |
| The worker | Nothing | It doesn't know of the stop |

Neither of the first two may delete a `HOLD#` item. So a stop that a coach ended stays, as an item that says no.

## The conditions

| Condition | How it is met |
|---|---|
| No end date, and nothing that clears the running place clears it | The stop is a separate item from the running place, and has no `expires_at`. The end of a cut, a removal's block and a cut out of time leave it |
| Each refusal in `create` told apart | The stop's check is the last in the write, so no other moved. Each of the six others is tested alone and with a stop beside it. A stop is read before the running place, the caps and the hour, and after the switch and a form sent twice |
| However a cut is started | Every cut starts in `create`. The button names a cut, never an account, and only a student's cut. A coach's own cut answers 404 |
| The student's page | It reads the stop each time and shows no form while it stands. The student's session is the same one throughout the test |
| The stop can't be read | No cut starts: the page and a submission answer 503. An item of a shape this build doesn't know refuses too |
| A removal | It erases the stop as its last step before the record, by an expiry one day on, because `TubAccounts` can't delete the item. That waits for the account to be gone, so a removal that is given up never leaves a stop that ends by itself. If that one write fails, the command says so. What stays is an opaque id, a yes and a time |
| Search and the landscape | Not touched. A stopped student's search is in the test |
| A running cut finishes | The stop leaves it alone, and both pages say so |

**How many more reads a page makes:** the student's form page 1, the coach's page of one cut 1, and a submission 1 besides the check in its write. Every other
page 0. Each is one read of one item by its key.

### The command line and the page

| | The grant | A stop |
|---|---|---|
| *Stop cutting* | Nothing | Makes it |
| *Give cutting back* | Nothing | Ends it |
| `tub users cutting <username> off` | Takes it back | Nothing |
| `tub users cutting <username> on` | Gives it | Nothing, and it says that the stop stands |
| `tub users cutting <username> on --end-stop` | Gives it | Ends it |

With the grant on and a stop standing, `cutting on` prints "Gave cutting to debater.2027. It still can't cut: a coach stopped its cutting on the site on December 30, 2026, and
that stop stands." and how to end it. `tub users list` shows `stopped`. If the stop can't be read, `on` changes nothing and fails.

`--end-stop` isn't in the spec. Without it a student stopped for more than 90 days could be stuck, since by then no cut of theirs has a page.

### Old beside new

- **An older tub** knows nothing of the stop. So the same write that stops a student also shuts their running place, which an older tub does check. It refuses, with the
  sentence for a cut that is already running. The place opens when a coach gives cutting back.
- **An older command line** can give the grant but not end a stop, so the student still can't cut. Its sentence says that they can, which is wrong.
- **An older command line's `tub users remove`** leaves the stop's item in the table for good. It names nobody.
- **One gap, with both old:** an older command line's removal takes the running place for a day. If that removal is then given up, the account stays and the tub is rolled
  back too, an older tub would let the student cut after that day. The new tub still refuses.

## Sample pages

In `~/.debate-intelligence/t24-stop-one-student/` on the operator's Mac, outside the repository. Every name, sentence and article is made up. Each has a picture at a computer's
width (`-computer.png`, 1366) and at a phone's (`-phone.png`, 390), and all but the question have an `.html` file.

| File | What it shows |
|---|---|
| `1-coach-before-a-stop` | The coach's page of one cut, with *Stop cutting* |
| `2-coach-the-question` | The question. The browser draws its own box, which a picture can't hold, so this box is drawn. Pressing the button in `1-coach-before-a-stop.html` shows the real one |
| `3-coach-after-a-stop` | The same page, with *Give cutting back* |
| `4-student-stopped` | The student's page, with no form |
| `5-student-stopped-while-a-cut-runs` | The same, while a cut finishes |
| `6-student-a-form-already-open` | A form that was open before the stop, when it is sent |
| `7-coach-the-stop-was-not-saved`, `8-coach-the-stop-was-not-recorded`, `9-coach-cutting-was-not-given-back` | The three messages beside the buttons when something fails |

They come from the app itself in Chromium, with the real buttons pressed: Cancel stops nobody, OK does, and giving back brings the form back. Pages 1, 3, 4 and 5 passed the site's own checks: its
security policy, no sideways scroll, and accessibility.

## Every new sentence, for the coach

**The coach approved these on 2026-12-30, in this session:** "I approve the new sentences and sample pages as the coach."

No word approved before changed. **On the coach's page of one cut:**

| Words | Where |
|---|---|
| "This student's cutting" | The heading |
| "If you stop it, their next request to cut is refused, until a coach gives it back. A cut that is running finishes, and they can still search." | Over the button, when there is no stop |
| "Stop cutting" | The button |
| "Stop this student's cutting? They can't start another cut until a coach gives it back." | The question before it acts |
| "A coach stopped this student's cutting on December 30, 2026. They can't start a cut until a coach gives it back. A cut that was already running finishes, and they can still search." | While the stop stands |
| "Giving it back ends this stop and nothing else. They can then cut again if their account still has cutting and cutting is on for the team." | Under that |
| "Give cutting back" | The button. It asks nothing |
| "The stop could not be saved, so this student may still be able to cut. Try again in a minute." | Beside the button |
| "This student's cutting is stopped, but the site's log could not record it. Press Stop cutting again." | Beside the button |
| "Cutting could not be given back, so this student may still be stopped. Try again in a minute." | Beside the button |

**What the student reads:**

| Words | Where |
|---|---|
| "Your coach has stopped card cutting for your account. You can still search. Talk to your coach." | *Cut a card*, in place of the form, and beside the button of a form that was already open |
| "Your cut that is running will finish." | After that sentence, while one runs. The link that follows it was there before |

**What the command line prints:**

| Words | Where |
|---|---|
| "It still can't cut: a coach stopped its cutting on the site on December 30, 2026, and that stop stands. To end it, press Give cutting back on one of its cuts on the site, or run: ..." and the command | `tub users cutting <username> on`, while a stop stands |
| "The stop a coach made on the site is ended too." | The same with `--end-stop` |
| "With on: also end a stop that a coach made on the site." | The help of `--end-stop` |
| "it goes with on: off leaves a coach's stop as it is" | `off --end-stop`, which is refused |
| "stopped" and "yes, unless stopped" | `tub users list`, in *Cutting* |
| "Whether a coach stopped an account's cutting on the site could not be read, so an account shown with cutting may be stopped." | Under that list |
| "the account, its cuts and its counts are deleted, but the mark that a coach had stopped its cutting may still be in the job table. It holds an account id that names nobody any more, that it was stopped and when. Do not run the command again: there is no account left to remove" | `tub users remove`, when that one write fails |

The guide, [`evidence-search-accounts.md`](../guides/evidence-search-accounts.md), also has new text: a paragraph for students under "Cutting a card", and
[Stopping one student](../guides/evidence-search-accounts.md#stopping-one-student) for the coach.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-coach-stops-one-student` | Done | Its command passes, run in two parts |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the next request is refused in the write that starts a cut, and a second one can't slip past | PASS | Shown failing first, with `create` blind to the stop: 21 failed, 275 passed, and one of the two simultaneous cuts started. With the check, `test_cut_job_adapters.py`: 296 passed. The race is `test_two_web_cuts_asked_for_as_the_coach_stops_the_student_are_both_refused` |
| ac2: only a coach stops or gives back, both are audited without a sentence, title or username, and a student is refused | PASS | `test_coach_cut_pages.py`, the authorization matrix and the audit schema: a student gets 403 on both paths, nothing changes and no record is written. Both records hold the two opaque ids and roles |
| ac3: no end date, a running cut finishes, search works, the command line and the page never disagree | PASS | `test_a_coachs_stop_is_one_item_that_no_time_ends`, `test_a_cut_job_that_is_running_when_its_account_is_stopped_finishes_and_lifts_no_stop`, `test_a_coach_stops_a_student_who_is_signed_in_and_only_a_coach_gives_it_back` (search), `test_tub_cutting.py` (the command line) |
| ac4: the coach approved the words and used the button in dev | NOT RUN | The words: approved by the coach on 2026-12-30, with the sample pages. The button in dev: not yet, since it needs the merge and dev's deploy |
| Node: `pytest packages/debate_core/tests packages/debate_api/tests -k cut` | PASS | debate_core 1,425 passed in 64 s, debate_api 542 passed in 15 s |

**Other checks:**

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once, on `c96c6e2` | **Stopped at its 600-second limit, more than 98% through** its 426 files, on a Mac that other sessions were using too. About 14,300 tests had run and one had failed: `test_only_who_asked_for_a_cut_may_fill_in_its_cite`, which said that the coach's page has no form at all. It now says that the page has no cite form and no field, and it passes. By working agreement 10 the set was not run again. Run after the fix: the node's command, the changed test files (1,743 passed) and the set's last 14 files (532 passed). The few tests the stop left out are the pull request's CI's |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project) | Formatted, no finding, 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept; 103 handlers within 25 statements |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base`, `docs_index.py --check-descriptions` | All OK |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file there changed.

**17 faults were planted, one at a time, and all 17 were caught,** each by a wrong answer and none by a crash. Among them: the check put second in the write, the running place read before the
stop, a stop of an unknown shape letting a cut start, the running place not shut, a coach's own cut counted as a student's, and `cutting on` always ending a stop.

## Files changed

| Where | Why |
|---|---|
| `debate_core/integrations/cut_jobs` | The stop's item, its check in `create`, and stopping, giving back and erasing |
| `debate_core/application/cut_jobs`, `ports` | The refusal and its sentence, the read before the form, and `stops.py`: what the two buttons do and record |
| `debate_core/application/tub` | Two audit actions, the grant beside the stop, and the removal's new step |
| `debate_core/testing` | The fake table and the contract both tables are held to |
| `debate_api` | Two POST routes for a coach, the page's part, and the student's page |
| `debate_cli` | `--end-stop`, the *Cutting* column, and what `cutting on` says |
| `docs` | ADR-0021, the accounts guide, two runbooks, and the audit record's schema |

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 93 cases: 17 new tests with 52 cases, and 41 new cases of tests that were there, 28 of them the authorization matrix's | None. Three tests' checks changed because the coach's page now has buttons: what a coach's paths accept, the form on a cut's page, and the cite form | About 11, added up over the test workers |

More than 25 cases and just over 10 seconds, because they guard access control and a spending path. The largest group, 24 cases of one test, is the PM's condition that each refusal is told apart: six refusals, with a stop and without one, on the real table's code and on the fake.

## Deviations from the spec

- **`docs/data/tub-audit-record.schema.json` changed,** and `docs/data` isn't in the spec's packages. A test holds the file to the code, so two new audit actions need it. `v1-e42-t23`, `t28`, `t29` and `t30` did the same.
- **`tub users cutting on --end-stop` is new,** for the reason [above](#the-command-line-and-the-page).

## Decisions and assumptions

- **The stop is made first and recorded second. Giving back is recorded first and done second.** So a failure leaves the student stopped. If the record of a stop fails, the page says so and asks the coach to press again.
- **The audit record names no cut.** It holds the coach's and the student's opaque ids and roles. A stop ended by `--end-stop` has no coach's id, as no command's record has.
- **Any coach can end another coach's stop.**
- **The buttons are on a cut's page alone,** so nobody can stop an account that has never cut. Taking the grant back does that.

## One question for the PM

**Should `tub users cutting <username> on` leave a stop standing, as built?** I recommend yes. The stop is a coach's decision about one student, so a command that gives the
grant shouldn't undo it unseen. The command says that the stop stands and how to end it. The other choice is for `on` to end the stop too. That is one step fewer, and `--end-stop` would go.

## Operator follow-ups

**This task needs the tub alone: no Terraform apply of its own, and no worker.** The coach has approved the words. After the merge, in this order, never on a Wednesday:

1. **Dev's command line and tub, from one commit.** This task needs the tub alone, but the next deploy of dev carries more than this task. Dev's tub and worker were last
   recorded as deployed from `f7016e6`, on 2026-12-29, and `dev` has since gained `v1-e42-t30`, whose apply goes before the tub, and tasks that change the worker's code. So follow
   [the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys), with [`v1-e42-t30`'s plan and apply](../runbooks/cut-worker.md#dev-the-plan-before-the-new-tub)
   between its steps 1 and 2. This block brings the worktree and its command line up to date first. It deploys nothing. `WT` is a worktree used for dev's deploys, on no branch.

   **Operator command** (expected runtime ~1 min)
   Where: `$WT`, not on a Wednesday
   ```bash
   WT=/path/to/your/dev/deploy/worktree
   cd "$WT" && git fetch origin && git switch --detach origin/dev && uv sync --all-packages && git log --oneline -1 --grep "v1-e42-t24-"
   ```
   Success looks like one last line that names this task. No such line means that it isn't merged yet: stop there.

2. **The coach's try in dev (ac4),** about ten minutes and one trial cut: [the runbook's eight steps](../runbooks/cut-worker.md#dev-the-check-with-a-made-up-student).
3. **Prod, after the promotion to `main`:** the same from `MAIN_WT`.

   **Operator command** (expected runtime ~4 min)
   Where: `$MAIN_WT`, the `main` worktree, not on a Wednesday
   ```bash
   MAIN_WT=/path/to/your/main/worktree
   cd "$MAIN_WT"
   git pull --ff-only
   uv sync --all-packages
   aws sso login --sso-session debate
   scripts/tub_deploy.sh prod
   ```
   Success looks like `{"status":"ok"}`, and then `Deployed <sha> to prod: https://tub.wfbdebate.com/`.

   Prod's tub waits for whatever the promotion's other tasks need first. `v1-e42-t30`'s apply is one, and [the runbook](../runbooks/cut-worker.md#which-plan) says which plan it is.

**Rolling the tub back is safe:** an older tub refuses a stopped student too.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, partial. The code and the report were read against the spec, and ac1 to ac3 are met. The stop is a condition of the one write that starts a cut, it is read consistently, no time ends it, and a stop that can't be read starts no cut. Joined with dev at 73a2b6f, the PM ran the fast tests of the core, the site, the workers and the command line without its bucket tests, and the docs, spec, infrastructure and script tests: 28,821 passed. The 104 that failed are all in nine files that fail in the PM's container without this change too. The affected set did not finish on the Mac, so the pull request's CI must be green before the merge.

The PM planted 18 faults, and the tests chosen for them caught 17. The one they missed is a gap in the tests, not in the code: nothing there fails if the account's running place keeps its old expiry when a stop shuts it. Only a tub rolled back to before this task would then let the student cut, after a day. v1-e42-t31 adds that check, because it changes the same table's tests.

**The question:** `tub users cutting <username> on` leaves a stop standing, as built. The command says so and how to end it, and a coach's decision about one student is not undone unseen. `--end-stop` and the changed audit schema are accepted.

It merges with `--partial`. ac4 is left: the coach tries the buttons in dev, with a made-up student, once dev's tub and worker are deployed from one commit that holds this task. No apply of its own is needed, and it goes to dev with v1-e42-t30's tub.
