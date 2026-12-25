# Session report: v1-e42-t03-spend-caps-and-rate-limits

| | |
|---|---|
| Task | `v1-e42-t03-spend-caps-and-rate-limits` — Web cuts stop at each student's cap and the team's daily cap, under the environment's backstop |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t03-spend-caps-and-rate-limits.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t03-spend-caps-and-rate-limits.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t03-spend-caps-and-rate-limits` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The money rules for web cuts are built, in code only: no Terraform, no committed budget change, no permission.
A new cut is written in one DynamoDB transaction with its $0.75 reservation, or not at all. Its end settles it
in one more. The hourly limit, one cut at a time, the caps and the coach's switch all refuse before the worker
starts, and the worker reads the switch again before it begins and before each article.

**Cutting stays closed.** The routes exist only on a function that is given three settings, and no function has
them until `v1-e42-t09` is applied. A test runs the function's own startup code in that state: the coach and a
granted student both get "no such page", while the home, search, account, landscape and health pages still answer.

**Look at first:** [what `v1-e42-t09` inherits](#follow-up-work), above all that the cut worker must be deployed
again before cutting is ever turned on. The image from `v1-e42-t08` does not read the switch and never settles.

## Proposal

Written 2026-12-23, before any code. It rests on reading only: no test, plan or build was run for it. The
ten questions are [at the end](#questions-for-the-pm).

**In short:** one DynamoDB transaction reserves $0.75 on four counters or writes nothing. Split the task: the
money rules first, with no Terraform, then the coach's commands, permissions and budget change. Nothing here
opens cutting to a student.

### 1. The submission transaction

Everything is in the job table. The counters and the switch have no `owner`, so the owner index lists jobs alone.

| Item (`pk` / `sk`) | Holds | In the transaction |
|---|---|---|
| `JOB#<job id>` / `JOB` | The job, as today | Put, if the id is new |
| `SWITCH` / `CUTTING` | On or off, and when it was set | Checked: is on. Missing means off |
| `HOLD#<account>` / `RUNNING` | The account's newest job, and until when it may still be running | Updated, if none is running |
| `SPEND#ACCOUNT#<account>` / `DAY#2026-12-28` | Cuts and dollars | Updated, if one more cut and $0.75 fit |
| `SPEND#TEAM` / `DAY#2026-12-28` | The same, and which accounts cut that day | Updated, if $0.75 fits |
| `SPEND#TEAM` / `MONTH#2026-12` | The same | Updated, if $0.75 fits |

- **Counters** are whole millionths of a dollar. Each keeps what is committed (spent plus reserved) and, apart,
  what is only reserved, so the message can tell "used" from "in use". They expire after 400 days.
- **The race.** Prod's team has $2.25 of its $3 committed and two students submit at once. Each transaction
  requires "committed is at most $2.25". DynamoDB applies one, the figure becomes $3.00, and the other writes
  nothing. If the two collide, the loser is retried a few times and then meets the same condition.
- **The boundary** is midnight in America/Chicago for the day and the month, from the functions the budget guard
  uses. A job belongs to the day it was submitted, even if it ends after midnight.
- **The caps** are one table in `debate_core`, by environment, because the tub's image has no `config/`. A test
  holds the $0.75 to the worker's own limit in `config/cut_worker.toml`.

### 2. Settlement

| How the job ends | What it counts as |
|---|---|
| Finished or failed, cost known | The actual cost, written in the same transaction as the job's end |
| Failed with a known cost of $0 | Nothing: the cut and the $0.75 are given back |
| Cost unknown | $0.75, for good |
| The worker died, or the job was never picked up | $0.75, for good, because nothing ever settles it |
| The worker could not be started | Given back, if Q2 is A |

- The worker's role already has the update permission this needs.
- The worker also reads the switch before it starts and before each article. Off, or unreadable, ends the job
  with "Your coach has turned off card cutting for now."
- `cut-finished` is written after the job is settled. If only that record fails, the job counts at its actual
  cost, since the table knows it. That is narrower than the amended spec's wording, so please confirm it (Q2).

### 3. The order of refusals

All of these come before the worker is started, so before any model call. The first that applies is shown.

| | Check | What the student sees |
|---|---|---|
| 1 | No grant | The ordinary "page not found" |
| 2 | The same form sent again | The same job. Nothing is counted |
| 3 | Cutting is off | "Your coach has turned off card cutting for now." |
| 4 | Six submissions this hour | "You've asked for 6 cuts this hour. Try again at 3:00." |
| 5 | Sentence | "Write one sentence of 15 to 300 characters." |
| 6 | Link: not a web address, over 2,048 characters, an odd port, a name or password in it | "That link can't be used here. Give the address of a public article." |
| 7 | Link to a refused host | "Cards can't be cut from that site. Give a link to a public article." |
| 8 | A cut is running | "You already have a cut running. Wait for it to finish." |
| 9 | Their own cap, in cuts or dollars | "You've used today's cuts. You can cut again tomorrow." |
| 10 | The team's day or month | "The team has used its cuts for today." (or "this month") "Ask your coach if you need a card cut." |
| 11 | The team's last money is reserved by running jobs | "Other cuts are running. Try again in a few minutes." |

- Checks 3 and 8 to 11 are the transaction's. Check 3 is also read first, so "off" always wins.
- Rows 4 to 8 are my wording; the rest is ADR-0021's.
- A student who has spent more than $0.75 of their $1.50 can start no more that day, even with cuts left. The
  "cuts left" figure `v1-e42-t04` shows will say 0 then.

### 4. The coach's commands

| Command | What it does |
|---|---|
| `tub cutting on`, `off`, `status` | Sets or shows the switch. `on` and `off` are audited |
| `tub cutting usage` | Cuts and dollars, by day and by account, with how many cuts count at the full $0.75. It never reads a job, so it cannot show a sentence |
| `tub users cutting <username> on`, `off` | Adds the account to, or takes it out of, the new `card-cutting` group. Audited. Takes effect within five minutes |
| `tub users add --cutting`, `tub users list` | Grants at creation; shows who has it |

**`tub users remove`,** in this order: sign the account out, block new cuts for it, find its jobs by the owner
index, delete each job's two files and its record, delete the account, write the audit record. The jobs go
first because once the account is gone nobody can find them. A failure stops before the account is deleted,
so the command can be run again. It keeps the counters (400 days, ADR-0021 (5)) and the audit log.

If the new CLI is used before an environment's apply, `remove` is refused and changes nothing. So the apply
comes first; `disable` still works meanwhile. `list` copes with the group not existing yet.

### 5. TubAccounts, statement by statement

| Statement | Action | On | Limited to |
|---|---|---|---|
| Manage accounts in its own pool | The 13 Cognito actions it has | Its pool | Unchanged |
| Record account changes | `logs:PutLogEvents` | Its stream | Unchanged |
| Read the switch, counters and holds | `dynamodb:GetItem` | The job table | Keys `SWITCH`, `SPEND#*`, `HOLD#*` |
| Set the switch, block an account | `dynamodb:UpdateItem` | The job table | Keys `SWITCH`, `HOLD#*` |
| Find an account's jobs | `dynamodb:Query` | The owner index alone | |
| Delete an account's jobs | `dynamodb:DeleteItem` | The job table | Keys `JOB#*` |
| Delete their results | `s3:DeleteObject` | The bucket's `jobs/*` | |

- **The coach's credentials could then not read a student's sentence or change a counter.** The key limits do
  that. AWS documents them for these actions, but its examples use exact keys and not a `*`, so the dev
  apply's read-back must show both an allowed and a refused call.
- **The tub function's role gains no delete.** It gains one read-only action, `dynamodb:ConditionCheckItem`,
  which AWS requires to check the switch inside the transaction (Q3).

### 6. The budget split

| | Command line, a day / a month | Web | Total |
|---|---|---|---|
| Dev | $10 → **$8** / $100 → **$90** | $2 / $10 | $10 / $100 |
| Prod | $10 → **$7** / $100 → **$70** | $3 / $30 | $10 / $100 |

**For the coach's own cutting:**

- **Dev** changes when his checkout or installed dev build takes the merge. **Prod** changes only with a
  stable build made after the next promotion, not Saturday's.
- The month-to-date allowance shrinks too. On 28 December dev's goes from $90.32 to $81.29. On 1 January it
  goes from $3.23 to $2.90 in dev, and to $2.26 in prod once prod changes.
- If the month's spend is already past the new allowance, his next model call is refused until the allowance
  catches up. `debate-research usage` shows where he stands; he should run it before updating.
- At $0.068 a card, $7 is about 100 cards a day.
- The weekly cloud run calls no model. The $200 AWS alarm does not change.
- The Claude Console's limit is documented to match dev's month, so he lowers it from $100 to $90.
- An override such as `DEBATE_MODELS__BUDGET_USD_DAILY` can still raise the command line's part, as today.

### 7. The split

**Yes, two tasks, cut at the Terraform.**

| | `v1-e42-t03` | A new `v1-e42-t09` |
|---|---|---|
| Builds | Caps, reservation, settlement, limits, switch, the worker's checks, the usage figures | The commands, grant, removal, permissions, the tub's settings, the budget split |
| Criteria | ac1, ac2, ac6 | ac3, ac4, ac5, ac7 |
| Terraform | None | All of it |
| When merged | Changes nothing anyone can see | Changes the coach's budgets and both plans |

After `t03` alone, `/cut` still answers "page not found" to everyone, because the tub is not told the table's
name. The budgets then drop only when web cutting could first be switched on. `v1-e42-t04` waits for both.

### 8. What the plans would show

**`t03`:** nothing, in dev or prod.

**`t09`, in dev: 1 to add, 4 to change, 0 to destroy.** I read these from the code; they are not from a plan.

| | Resource | Change |
|---|---|---|
| Add | The `card-cutting` Cognito group | New |
| Change | The tub function's role policy | `ConditionCheckItem` |
| Change | TubAccounts' policy | The five new statements |
| Change | TubAccounts' description | Says what it now does |
| Change | **The tub's function** | Three settings: the job table, the result bucket and the worker's name |

The last row changes settings, not the image, so index format 5 is not deployed by it. It does restart the
function, and the first search after it is slower. Without the settings the app keeps cutting closed.

**Prod shows the same, after the promotion that follows.** These counts hold only if `v1-e42-t08`'s and
`v1-e39-t38`'s applies are done first in that environment. Otherwise their changes are in the same plan.

**After the merge and apply, cutting is still off:** the switch is missing, nobody is in the group, and the
tub's new code is not deployed.

### Questions for the PM

1. **Split at the Terraform, as in section 7?** (A) Yes. (B) One task. **Recommend A:** the money rules can be
   read alone, and only the second half touches a plan or a budget.
2. **A job whose worker could not be started.** The ADR gives such a cut back. The amended spec charges any job
   with no `cut-finished` record. (A) The tub writes `cut-finished` with a cost of $0 and gives the cut back; if
   that record fails, the $0.75 stays. (B) Charge it. **Recommend A:** both rules hold, and no student pays for
   our fault. Please also confirm the last bullet of section 2.
3. **`dynamodb:ConditionCheckItem` for the tub's role.** (A) Add it. (B) Read the switch just before the
   transaction. **Recommend A:** the ADR says the transaction checks the switch. B leaves a moment in which a
   job can slip in, though the worker would then stop it.
4. **The hourly limit.** (A) Six per clock hour, counting every new submission, badly formed ones included.
   (B) Six in any 60 minutes. **Recommend A:** it is one counter and gives a clear "try again at 3:00". Up to 12
   could fall around the turn of an hour, and the daily caps still hold.
5. **The coach's own web cuts.** (A) The same limits as a student's, with no grant needed. (B) The team's caps
   only. **Recommend A:** one rule, and he has the command line.
6. **Who is who in `usage`.** The spec says by account id, which is a long random code. (A) Show the username
   beside it, looked up when the command runs and stored nowhere. (B) Ids only. **Recommend A:** he cannot act
   on an id. It needs no new permission.
7. **Removing an account while its cut is running.** (A) Sign it out, block new cuts, and ask him to run the
   command again, at most 27 minutes later. (B) Delete at once; a result written afterwards stays unreadable in
   the bucket for up to seven days. **Recommend A:** then "deletes its jobs and results" is always true.
8. **The key limits in section 5?** (A) As listed. (B) Whole-table actions. **Recommend A.**
9. **When the budgets drop.** (A) With `t09`. (B) With `t03`. (C) With `v1-e42-t04`, when a student could first
   cut. **Recommend A:** it is before the switch can be turned on, and later than B.
10. **Packages to add:** `docs/data` (the audit record's schema gains four actions), `docs/guides` (the coach's
    accounts guide), `docs/adr` (the rulings), `tests/smoke` (`test_cli_smoke.py` pins the old budgets), and
    `plan_specs` for the split. **Recommend all.**

## PM rulings, 2026-12-23

A on questions 1 to 9 and all of question 10, with these conditions.

| Ruling | Where it is now |
|---|---|
| 1. Split. `v1-e42-t09` (P2) depends on this task and `v1-e42-t08`; `v1-e42-t04` depends on both. The wait for Saturday's promotion moves to `t09`. A test shows nobody reaches a cut route before `t09` is applied, and nothing else errors | Specs amended; `test_before_its_settings_are_deployed_nobody_reaches_a_web_cut_and_every_other_page_works` |
| 2. A cut is given back only when its start definitely failed. An unclear answer keeps the $0.75. A late worker for a closed job does nothing. A settled job counts at its actual cost even if its `cut-finished` record failed | Built; ADR-0021 (2) |
| 3. `ConditionCheckItem`, on the job table only | `t09`; ADR-0021 (1) |
| 4. A clock hour. A mistake in the form alone does not count; anything that reaches the link check does. Times are Chicago's | Built; ADR-0021 (4) |
| 5. The coach's web cuts have a student's limits and need no grant | Built; ADR-0021 (3) |
| 6. `usage` shows usernames, looked up live and kept nowhere; an id for a removed account; the figures print if the lookup fails | `t09`; ADR-0021 (2). The figures are built here |
| 7. Removal during a running cut says it is not finished and gives the command to run again; no sign-in or cut in between | `t09`; ADR-0021 (1). The store can already hold an account's place with no job in it |
| 8. `TubAccounts` limited by key, with a permitted and a refused read shown in dev | `t09`, as its ac8 |
| 9. The command line's budgets drop with `t09` | `t09`, ac4 |
| 10. All the packages | Both specs |

**Where each criterion went:** ac1, ac2 and ac6 stay here. ac3, ac4, ac5 and ac7 are `v1-e42-t09`'s, under the
same ids.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `spend-caps-and-rate-limits` | Done | Its test command passes, run in two halves |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a job past a cap is refused before any call, two racing jobs included | PASS | `test_a_cut_job_that_would_pass_a_cap_is_not_written` (both stores), `test_a_web_cut_past_a_cap_is_refused_before_the_worker_starts`, `test_two_web_cut_submissions_at_once_reserve_what_is_left_once` |
| ac2: rate limits refuse before any call; the switch stops new jobs | PASS | `test_a_web_cut_is_asked_for_six_times_an_hour_and_only_a_forms_own_mistake_is_free`, `test_a_web_cut_is_refused_while_the_students_last_one_runs_and_not_once_it_is_dead`, `test_a_web_cut_is_refused_while_the_coach_has_cutting_off`, and two in the worker's tests |
| ac6: no `cut-finished`, or an unknown cost, counts at $0.75 in the caps and in usage | PASS | `test_a_cut_job_is_settled_at_what_it_cost_or_keeps_its_reservation` (both stores), `test_web_cut_usage_counts_a_dead_job_and_an_unknown_cost_at_the_whole_reservation` |
| Node: cap tests pass | PASS | The node's `pytest … -k "cut_job or web_cut"`: `debate_core` 196 passed; `debate_api` and `debate_workers` 176 passed, before the last three test cases were added |

**The backstop in ac1.** The web's team caps ($2 and $10 in dev, $3 and $30 in prod) are what a web cut is held
to. That they and the command line's budgets add up to $10 and $100 is ac4, and becomes true with `v1-e42-t09`.

**The race** is two threads, each a whole submission through the service, against the DynamoDB stand-in (moto).
Both finish every read before either sends its transaction. moto does not isolate transactions, so the test
sends each one whole, as DynamoDB does. It has two cases: two students for the team's last dollars, and one
student in two tabs.

### Shown failing first

The tests were written after the code, then run against temporary versions of it, each restored from its commit.

| Version | Result |
|---|---|
| Refuses, settles and checks nothing; every account may cut; the routes always open | 48 of 178 `debate_core` tests failed; 15 of 82 route tests failed |
| Reads the caps first, then writes without a condition | 6 failed, with both race cases: both submissions got through |
| An unknown cost settles at $0 | 4 test groups failed |
| A mistake in the form counts toward the hour | 1 failed |
| A bad link does not count | 1 failed |
| A cut is given back though its $0 record failed | 1 failed |
| A job whose place was taken never settles | 1 failed |
| The time shown is UTC | 1 failed |
| A late worker may claim a closed job | 5 failed |
| A job whose worker never came blocks its student for 27 minutes, not 11 | 1 failed |

### Other checks

| Check | Result |
|---|---|
| The other test files that load what changed (sign-in, sessions, cookies, container, images, accounts, import contracts, thin handlers) | 657, 235 and 112 passed, in three runs |
| `ruff format`, `ruff check` | Clean |
| `pyright` over every configured path, in two halves | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py` | OK, 81 handlers |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |

**Left to the pull request's CI:** the affected set, as the brief says, and `tests/smoke`. No Terraform check was
run, because no Terraform changed. No model, AWS or network call was made.

## Files changed

| Where | Why |
|---|---|
| `debate_core/application/cut_jobs/spending.py`, `usage.py` (new) | The caps, the reservation, the settlement, each refusal and its message; the figures `usage` will print |
| `debate_core/application/cut_jobs/service.py`, `record.py` | The order of refusals, a worker that did not start, the sentence and link rules |
| `debate_core/application/cut_jobs/runner.py`, `limits.py` | The worker's switch checks |
| `debate_core/application/ports/cut_jobs.py`, `integrations/cut_jobs` | The store's transactions, tallies and switch; a start sent once, and only a definite failure called one |
| `debate_core/application/tub` (`identity`, `sessions`, `sign_in`) | Whether an account is in `card-cutting`, read with its other groups |
| `debate_api` (`configuration`, `container`, `cutting`, `cookies`, and docstrings) | The three optional settings, who may cut, and the refusals' answers |
| `debate_core/testing`, and the tests of three packages | The in-memory store, the shared store contract, and the tests above |
| `docs/adr`, `docs/runbooks/cut-worker.md`, `plan_specs/v1/e42…` | The rulings, and the split |

## Deviations from the spec

- **The tests came after the code**, and were shown failing against versions with the rules taken out, as above.
- **The specs were changed as ruled:** `t03`, `t04`, `epic.yaml`, and `t09`, which is new.

## Decisions and assumptions

- **A setting that is missing closes cutting and stops nothing else.** With one or two of the three, the function
  starts, logs which is missing, and has no cut route.
- **An unreadable switch is off** in the worker: it spends nothing more. A job stopped before it began gives the
  cut back; one stopped between articles counts at what it spent.
- **A start is sent once.** AWS's client would otherwise retry, and a refused second try could hide a first that
  was accepted.
- **A job that is never picked up** stops blocking its student after 11 minutes, and one whose worker died 16
  minutes after it started. Its $0.75 stays.
- **A cut that could not be audited** is not started and is given back, as in `v1-e42-t02`. The worker was never
  asked, so this is a definite failure to start. If AWS kept that `cut-requested` record but its answer was lost,
  the log would show a request with no finish that counts at $0.
- **A new grant** reaches a signed-in student within five minutes. A session from before this change stays signed
  in, without cutting.
- **The same click sent twice** answers with the same job before anything else is checked, so it never counts twice.

## Operator follow-ups

None. This may merge once it is accepted, outside a promotion hold. It needs no apply and no deploy.

`origin/dev` has moved since this branch was made, so expect `scripts/task sync` first.

## Follow-up work

- **`v1-e42-t09`: deploy the cut worker again before cutting is ever turned on.** The image from `v1-e42-t08`
  ignores the switch and never settles, so every cut would count at $0.75. The runbook now says so.
- **`v1-e42-t09`: the tub's role needs `dynamodb:ConditionCheckItem`** before a submission can succeed. Without it
  AWS refuses the whole transaction, so no job is made and no worker starts.
- **`v1-e42-t04`'s packages leave out `debate_core`.** "You have 3 cuts left today", the list of recent jobs and a
  student's delete all need code there. The PM may want to add it before that task starts.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Accepted as complete: ac1, ac2 and ac6. ac3, ac4, ac5 and ac7 are `v1-e42-t09`'s, by the ruling of 2026-12-23. Read from the report, with the transaction, the settlement and the closed state read in the code.

* **The rulings are met as listed.** A cut is reserved with its $0.75 or not written, and it is given back only when its start definitely failed or it failed at a known cost of $0.
* **Cutting stays closed to everyone, the coach included,** until `v1-e42-t09` is applied. This branch changes no permission, budget or Terraform.
* **Accepted:** the tests written after the code, because each rule was taken out and its test then failed; the one audit case where a request could show no finish and count at $0, because no worker was asked.
* **The worker image:** if this merges before `v1-e42-t08`'s dev image is built, that image already reads the switch and settles. `v1-e42-t09` still checks which commit the deployed worker is from before cutting is turned on.
* **The PM adds `debate_core` to `v1-e42-t04`'s packages** in the next batch.
* **After the sync, the pull request's `ci` must be green before the merge.** It runs the affected set and `tests/smoke`, which were not run here.
* **For `v1-e42-t09`, from the code reading:** the table rounds `created_at` to the millisecond, so a job made in the last half millisecond of a Chicago day or month would settle against the next one. Truncate it instead. The PM adds this to that spec.
* **It must not merge between Friday's `validate-dev` reading and the promotion's merge.**
