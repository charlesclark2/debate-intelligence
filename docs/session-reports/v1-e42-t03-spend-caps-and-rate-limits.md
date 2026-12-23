# Session report: v1-e42-t03-spend-caps-and-rate-limits

| | |
|---|---|
| Task | `v1-e42-t03-spend-caps-and-rate-limits` — Web cuts stop at each student's cap and the team's daily cap, under the environment's backstop |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t03-spend-caps-and-rate-limits.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t03-spend-caps-and-rate-limits.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t03-spend-caps-and-rate-limits` |
| Session status | IN PROGRESS: proposal written, waiting for the PM's rulings <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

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

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
