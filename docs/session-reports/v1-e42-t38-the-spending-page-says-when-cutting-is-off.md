# Session report: v1-e42-t38-the-spending-page-says-when-cutting-is-off

| | |
|---|---|
| Task | `v1-e42-t38-the-spending-page-says-when-cutting-is-off` — The spending page says when cutting is off |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t38-the-spending-page-says-when-cutting-is-off.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t38-the-spending-page-says-when-cutting-is-off.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t38-the-spending-page-says-when-cutting-is-off` |
| Session status | PARTIAL: ac1 to ac3 pass; the coach has not approved the sentence yet (ac4) <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**While cutting is off, the coach's Spending and cards page says so in one sentence under the table.** It costs one read of the switch. When the
switch can't be read, the page is exactly what it is while cutting is on. No figure, audit record or right to open the page changed.

**ac1 to ac3 pass. ac4 is open:** the coach has to approve [the sentence](#the-sentence-for-the-coach) before the merge, so the Goal stays `InProgress`.

**No new permission is needed,** and [the tub alone is deployed](#operator-follow-ups). There is [one question for the PM](#one-question-for-the-pm), and
[one sentence of the accounts guide](#the-accounts-guide) for the PM to change. Nothing was deployed, planned or applied, and no AWS or model call was made.

## The sentence, for the coach

> Cutting is turned off right now, so nobody can start a cut, whatever this table says is left.

It stands in one constant, `CUTTING_IS_OFF`, in `application/cut_jobs/spending_words.py`. One test also has it word for word, so another wording changes two lines.

**The sample page** is `~/.debate-intelligence/t38-spending-page/spending-page-while-cutting-is-off.html` on the operator's Mac, outside the repository. It is the
app's own page with its styles inside. Every debater and figure is made up, its links go nowhere, and the team's mark is left out. It was looked at in Chromium at 1366 and at 390 pixels, and neither scrolls sideways.

## The conditions

| Condition | How it is met |
|---|---|
| 1. Tests that fail first | [Below](#shown-failing-first) |
| 2. One read, by the cut form's reader | `DynamoDbCutJobStore.is_on`, on the same store object and client that the form's `CutJobService.desk` asks. The test of the whole team's month counts it: 1 `is_on`, and 299 reads where there were 298 |
| 2. No new permission | `CreateReadAndUpdateCutJobs` in `infrastructure/modules/evidence_search/main.tf` allows `dynamodb:GetItem` on the whole job table, with no condition on the key. The switch is the item `SWITCH` / `CUTTING` of that table |
| 3. One constant, and nothing without a table | As above. The test of a month with no cuts now has cutting off, and still finds only "No cuts yet this month." |
| 4. A failed read | It is caught and logged with the kind of error alone, and the page opens with its figures |
| 4. A slow read | It has the limits of the page's other reads of this table: 5 seconds to connect, 10 to answer, three tries. The function stops at 30 seconds, so a read that hangs can lose the page, as any of the others already can. It has no shorter limit of its own, because that needs a second client, and condition 2 asks for the form's reader |

The read is made last, after every figure and before the record. It is also made when there is no table, where its answer is not shown.

## The other case: whether each debater may cut

Reported only. A debater can start a cut when the switch is on, the grant is given and no coach's stop stands.

| | A coach's stop (`v1-e42-t24`) | The grant, `card-cutting` |
|---|---|---|
| Where it is | The job table, `HOLD#<account>` / `STOP` | The Cognito group, and nowhere else. The tub knows it only for whoever is signed in |
| Reads | One for each debater's row: 7 for the whole team, so 306 at the most | One `ListUsersInGroup` for the page, or one `AdminListGroupsForUser` for each row |
| Permission | None new: the same statement as the switch | New. The tub's role has no Cognito permission at all. It needs one on the user pool, and a Terraform apply in dev and in prod, before the tub |
| Code | The page's store can already ask it (`stopped_since`). A mark on the row, and words the coach approves | The same, a Cognito client in the tub, its failures and time limits, and an amendment of ADR-0019's list of what the function may do |
| What else it brings | Nothing | `ListUsersInGroup` also returns each member's attributes, their email among them, to the function that faces the internet. `AdminListGroupsForUser` doesn't, but it needs a username, which a row can lack |

A disabled account can't cut either, and only Cognito knows that too.

## The accounts guide

`docs/guides/evidence-search-accounts.md`, in "What cuts cost", under *Cuts left today*, says today:

> It shows a number also when cutting is off, or when you have taken cutting away from that debater, so check `tub cutting status` and `tub users list` for that.

Proposed, once this is deployed:

> It shows a number also when cutting is off, and then a sentence under the table says so. If the site can't read whether cutting is off, the sentence is missing, so
> `tub cutting status` is the sure answer. It also shows a number when you have taken cutting away from that debater or stopped them. The page doesn't say that, so
> check `tub users list`.

The table of log lines in `docs/runbooks/evidence-search.md` also has no row for the new line. Proposed, after the row of `dev's spending on cuts was not read`:

> | `the page of spending can't say if cutting is off: <error type>` | The coach's page of spending was sent with its figures, and without saying whether cutting is off | Nothing if it does not repeat; `tub cutting status` says whether it is off |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-spending-page-says-when-cutting-is-off` | Done | Its command passes, run in two parts side by side: core 136 passed in 19 s, API 27 passed in 4 s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the sentence with the switch off, and not with it on | PASS | `test_the_spending_page_says_under_its_table_that_cutting_is_off_and_nothing_when_that_cannot_be_read`: with cutting off the page is the page with cutting on plus that one paragraph, right after the table. The wording is the PM's draft until ac4 |
| ac2: a switch that can't be read | PASS | The same test: the page is identical to the page with cutting on. `test_the_switch_changes_no_figure_or_record_…[unreadable]`: the figures are the same, and the log has no detail of the error |
| ac3: the figures, the record and who may open it | PASS | `test_the_switch_changes_no_figure_or_record_…`: all the page's data is equal but for the switch, and the audit record is the same. The access matrix and the audit schema's tests pass unchanged |
| ac4: the coach's approval | NOT RUN | The coach's, before the merge |
| Node command | PASS | As above |

### Shown failing first

Before the code, 4 of the 36 cases in the two test files failed. The page's test failed because the sentence was missing, and the count of reads because `is_on` was not there. The two
cases of the service's test failed on the missing field, which proves little, so the faults below stand in for them.

**8 faults planted, one at a time, all caught by a wrong answer:** the sentence never said; said while cutting is on; a failed read that fails the page; a failed read taken for "off"; the switch
read twice; the error's detail in the log; the sentence shown with no table; the sentence above the table.

### Checks

| Check | Result |
|---|---|
| Affected set, `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | **Stopped at 600 s** (exit 124), about 93% through the first pass of its 14,387 tests, with no failure by then. The slow pass did not start. Other sessions were using the Mac, at a load of 20 to 34. By working agreement 10 it was not run again |
| The changed files' tests, the coach's pages, the access matrix, the audit schema and the store's adapters | 1,397 passed |
| `ruff check .`, `ruff format --check .`, `pyright` (whole project) | Passed, 0 errors |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 contracts kept; 112 handlers within 25 statements |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | All OK |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, where no file changed. Also what the stopped run did not reach: about 7% of
its first pass, and its slow tests but the 3 in Chromium below. CI must be green before the merge.

**Run by name after the stop:**

| Tests | Result |
|---|---|
| All of `packages/debate_api/tests`, without the slow ones | 2,168 passed |
| The page in Chromium, `test_tub_look_in_chromium.py -k cut_account`: keyboard, accessibility, no sideways scroll | 3 passed |
| Five of the cut worker's nine test files | 61 passed |
| The cut worker's other four files; `tests/architecture` and `tests/specs`; the store's and the cut service's tests | Three runs, each stopped at 115 s with no failure. The store's adapters had passed whole before, in the 1,397 |

## Files changed

- **`packages/debate_core`**: `team_spending.py` asks the switch, `spending_words.py` has the sentence, and the port of the page's store gains the switch's read.
- **`packages/debate_api`**: the route passes the sentence on, and the template shows it under the table.
- **Tests**: `test_team_spending.py` and `test_coach_spending_page.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 2 tests, 3 cases. Two tests that were there check more: the count of reads, and the month with no cuts | 0 | Under 1 |

## Deviations from the spec

None.

## Decisions and assumptions

- **A switch that was never set is off,** as it is for the cut form, so the sentence shows then too.
- **"Nobody can start a cut" is about the site.** The switch also stops a coach's own web cuts. The command line's `find` and `cut` don't ask it, and the paragraph under the sentence already says that their cuts are not in the table.

## One question for the PM

**Should a later task mark the debaters whom a coach stopped?** I recommend yes, for the stop alone: seven more reads at the most, no permission and the tub alone, with words the coach approves. I
recommend against the grant, because it would give the function that faces the internet a permission on the user pool, for something `tub users list` already shows.

## Operator follow-ups

**Before the merge:** the coach looks at the sample page and approves the sentence, or gives another.

**After the merge, the tub alone is deployed:** dev, then prod after the promotion, and never on a Wednesday. This task needs no Terraform apply and no worker. The deploy carries whatever else is on
the branch by then, and that may need an apply or the worker, so follow [the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys).

**The check is part of that order.** Cutting is off after its step 1, so once the tub is deployed the coach opens **Coach**, then **Spending and cards**. If anyone has cut this month, the sentence is
under the table. It is gone the next time the page is opened after cutting is turned on.

## Follow-up work

- The guide's sentence and the runbook's row, [above](#the-accounts-guide) (the PM's).
- The mark for a stopped debater, if the PM agrees (E42).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted. It merges as a partial only because the Goal still says InProgress; a PM batch closes it.

- **Read:** the whole change at 47c93d8. The switch is asked once, after every figure. A failed read is logged by its kind alone and leaves the page as it is while cutting is on. No figure, audit record or right to open the page changed. No fault found.
- **ac4:** the coach opened the sample page and approved the sentence as written on 2026-12-31.
- **Tests:** joined with dev at 8bb9dc6e, 8,896 passed and none failed: every test file of `debate_core`, `debate_api`, `debate_workers` and the command line's commands that names cut jobs, the coach's pages or spending, with `tests/architecture`. The 13 slow tests of the site on those pages pass too.
- **Planted faults:** 5, and the tests caught every one.
- **The question:** yes to a mark for a debater whom a coach has stopped, as a small P3 task with words the coach approves. No to the cutting grant, which would give the function that faces the internet a permission on the user pool.
- **The guide's sentence and the runbook's row:** both as proposed, in the next PM batch.
- **The deploy:** the tub alone. The next deploy of dev's tub takes it.
- **Left to CI, which must be green before the merge:** the rest of the suite, `tests/smoke` and `bucket_mode`.
