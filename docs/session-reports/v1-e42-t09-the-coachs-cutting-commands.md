# Session report: v1-e42-t09-the-coachs-cutting-commands

| | |
|---|---|
| Task | `v1-e42-t09-the-coachs-cutting-commands` — The coach's cutting commands, their permissions, and the budget the web's share comes out of |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t09-the-coachs-cutting-commands.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t09-the-coachs-cutting-commands.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t09-the-coachs-cutting-commands` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The code, Terraform, runbook and documents are done, and ac3, ac4, ac5 and ac7 pass. **ac8 is the operator's
and is NOT RUN**, so the Goal stays `InProgress` and this is a partial close.

The coach can turn web cutting on and off, read what it cost by day and by account, and give it to one student or
take it back. `tub users remove` now deletes a student's cuts too, with the account last. Nothing here turned
cutting on, gave it to anyone, or planned or applied Terraform.

**Do not merge before the coach has finished the key replacement and promotion of Saturday 2026-12-26.** The dev
plan comes after `v1-e42-t08`'s and `v1-e39-t38`'s applies. The runbook's block refuses to plan before that.

Please look first at [the questions](#questions-for-the-pm) and at the one permission limit I added
([Deviations](#deviations-from-the-spec)).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `coach-commands` | Done | The `created_at` fix was made first, in its own commit (`c9bd39a`) |
| `permissions-and-settings` | Done, but for ac8 | The runbook's blocks are written and tested in bash and zsh with stubbed tools. None has run against AWS |
| `budget-split` | Done | |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac3, spend per day and per student from the CLI | PASS | `test_tub_cutting.py`, in the `coach-commands` command below |
| ac4, the two shares make $10 and $100 | PASS | `test_the_command_line_and_web_cuts_together_get_ten_dollars_a_day_and_a_hundred_a_month`, for dev and prod, committed and built in. It failed first at $12 and $110, and $13 and $130 |
| ac5, the grant, the authorization matrix and removal | PASS | `test_auth_authorization_matrix.py`, `test_tub_rules.py`, `test_tub_users.py` and `test_removing_an_account_and_its_cutting.py`. Shown failing first: 58 failed, 155 passed, and 28 of the failures said the account went before its cuts |
| ac7, TubAccounts statement by statement, and no delete for the tub's role | PASS | The `permissions-and-settings` command below. It failed first: 4 failed, 25 passed |
| ac8, one permitted and one refused read as TubAccounts | **NOT RUN** | It needs the dev apply and the coach's sign-in. [The block](../runbooks/cut-worker.md#the-read-back-one-read-allowed-one-refused) |
| Node `coach-commands` | PASS | `pytest packages/debate_cli/tests/commands packages/debate_core/tests/application -k "cutting or tub_users"` → 156 passed |
| Node `permissions-and-settings` | PASS | `terraform -chdir=infrastructure/modules/evidence_search test` → 29 passed, 0 failed |
| Node `budget-split` | PASS | `pytest packages/debate_core/tests/application/test_settings_environments.py` → passed, among 243 in five budget files |

**Your five points beyond the spec:**

| Point | Result |
|---|---|
| 1. `created_at` cut short | A job made in the last half millisecond of 31 December was settled against January before the fix. That test failed first on the DynamoDB store |
| 2. Which commit is deployed | [The runbook's section](../runbooks/cut-worker.md#which-commit-the-deployed-worker-is-from). `tub cutting on` names it |
| 3. The override still works | A test sets `DEBATE_MODELS__BUDGET_USD_DAILY=20` and gets a $20 day with dev's $90 month. It is stated beside the new figures in [branching-and-environments.md](../process/branching-and-environments.md) ("Model spend") and in both profiles |
| 4. A removal that fails partway | Tested at each step: nothing is deleted while a cut may run, the account goes last, and a second run finishes |
| 5. The new CLI before an apply | Tested: `remove` refuses and changes nothing, `disable` works, `list` shows nobody with cutting |

**Checks:**

| Check | Result |
|---|---|
| Affected set, `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 596 test files in 396 s: 18,009 passed, **4 failed**. All four were mine: two tests of the old budgets, the pinned list of the CLI's services, and `tub cutting` taking its options from `tub users`' module, which the architecture test forbids. Fixed, and rerun by name with their neighbours: 545 passed. The whole set was not run again. Its slow tests: 42 passed in 53 s |
| Every test file this branch changed, but the two below | 1,298 passed |
| `tests/smoke/test_cli_smoke.py` and `bucket_mode/test_bucket_mode_lock.py`, by name | 73 passed |
| `scripts/terraform_checks.sh`, with the provider from this Mac's disk | All passed |
| ruff check and format, pyright on the whole project, `lint-imports` | Clean; 0 errors; 24 kept, 0 broken |
| `check_thin_handlers.py`, `check_command_blocks.py`, `check_links.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | OK |
| Rules broken on purpose, to see a test fail | All caught: 14 in removal, the switch and the adapters (one only after I added its test), 5 in the matrix and the logging, 14 in Terraform, 11 in the runbook's blocks |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode` (61 files, 584 tests), and 246 files that reach `settings.py` only through the root `conftest.py`. CI must be green before the merge.

## Files changed

| Where | Why |
|---|---|
| `debate_core/application/tub`, `application/cut_jobs/coach.py`, `application/ports` | Removal in its own module, the grant, the switch, the spend report and four new audit actions |
| `debate_core/integrations/cut_jobs`, `integrations/cognito`, and their fakes and contract | Finding and deleting an account's jobs, keeping it from cutting, the `card-cutting` group, and `created_at` cut short |
| `debate_cli` | `tub cutting`, `tub users cutting`, `--cutting`, the *Cutting* column, and the new removal. The options both commands take are in `options/tub.py` |
| `infrastructure/modules/evidence_search` | The group, TubAccounts' five statements, `ConditionCheckItem` and three settings |
| `application/settings.py`, `config/` | The command line's budgets: $8 and $90 in dev, $7 and $70 in prod |
| `docs/runbooks`, `docs/guides`, `docs/process`, `docs/data` | The operator's blocks, the coach's guide, the split and the override, the Console limit ($90), the audit schema |

**Files `v1-e39-t38`'s branch also changes:** `docs/runbooks/evidence-search.md`,
`infrastructure/modules/evidence_search/README.md` and that module's `tests/evidence_search.tftest.hcl`. Git merges
the two branches with no conflict (`git merge-tree`, which changes nothing). I did not touch the cookie-key
parameters. A merge with `dev` as this Mac last saw it has no conflict either.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 50 functions, and 10 Terraform assertions | 9 functions | 6.8, over 136 cases |

Over 25, because nearly all of them guard a removal, access to cutting, a spending limit or a saved plan full of
secrets, which agreement 12 lets keep thorough tests. The nine removed tested behavior this task replaced, or
repeated another test.

## Deviations from the spec

1. **One limit more than your table on the job delete.** DynamoDB can answer a delete with the item it deleted,
   which would show the student's sentence. The statement therefore also requires that nothing is returned
   (`dynamodb:ReturnValues`). The commands never ask for it, so nothing else changes. **What is left:** somebody
   using the coach's credentials could hand-write a delete that fails on purpose and asks for the item back. I
   know of no permission limit for that, and could not check AWS's documents offline.
2. **A removal writes two audit records**, `account-disabled` and then `account-removed`. An abandoned removal
   then still shows why the student cannot sign in.
3. **One network call was made**, against your limit: a `git fetch origin dev` at the start. It changed only
   what this Mac knows of `dev`. No AWS or model call was made.
4. `v1-e42-t08`, a prerequisite, is still `InProgress`. Its code is on `dev`, and what is open is the operator's.
   Your brief already allowed for this.

## Decisions and assumptions

- **The expected dev plan is still 1 to add, 4 to change, 0 to destroy.** I compared the module before and after
  with Terraform's mocked provider, and got those five resources and no other. It is not a real plan.
- **The plan block also refuses a checkout older than `v1-e39-t38`**, because an apply from one would write over
  the live cookie keys. So it says `STOP` on this branch until that task merges.
- **The saved plan is readable by the coach alone, and its JSON is never a file.** The plan is deleted if it is
  not the expected one, if the block is interrupted, and after the apply whether it worked or not. The PM gets
  the readable text, in which Terraform hides secret values.
- **The command line's $20 override does not raise the month.** If the month's allowance is what refuses the
  coach, the document says which setting raises that.
- **`usage` writes no audit record**, because it changes nothing.
- **Turning cutting on is recorded before it happens**, and turning it off after. If AWS fails between the two,
  the log may show a turn-on that did not happen, and never the reverse.
- The AWS model alarm stays at $200, since each environment's total did not change.

### Questions for the PM

Each is built the way that keeps cutting closed or spends the least.

1. **Should `tub cutting on` ask the coach to confirm the worker check?** (A) As built: it turns cutting on, and
   then prints the reminder, as your brief says. (B) It refuses without a flag that says the check is done.
   **Recommend B later,** when `v1-e42-t04` is near: a reminder that comes after the switch is easy to miss. Until
   then nobody can cut, so A does no harm.
2. **How long a removal waits for a running cut.** The coach's credentials may not read a job, so the command
   cannot tell that a cut ended early. It waits for the longest a cut can take, 27 minutes. (A) Keep it. (B) Let
   TubAccounts read more. **Recommend A.**
3. **An abandoned removal keeps the account from cutting for up to a day,** even after `enable`. (A) Keep it. (B)
   Have `enable` clear it. **Recommend A:** it errs toward closed, and it ends by itself.
4. **If only the last audit record fails, the account is already gone.** The command says so, and prints the
   account id for the coach to write down. (A) Keep it. (B) Record the removal before deleting. **Recommend A:** B
   could record a removal that never happened.

## Operator follow-ups

All in [the runbook's section](../runbooks/cut-worker.md#the-coachs-cutting-commands-and-their-permissions-v1-e42-t09),
one block at a time, each with its success and stop lines. Never on a Wednesday.

1. After Saturday 2026-12-26's work: merge this as `--partial`. Then finish both of `v1-e42-t08`'s dev applies and
   `v1-e39-t38`'s sitting, if they are not done.
2. [Dev's plan](../runbooks/cut-worker.md#dev-the-plan). **Stop, and send the PM the lines and the text file.**
3. [Dev's apply](../runbooks/cut-worker.md#dev-the-apply), after the PM's word.
4. [The read-back](../runbooks/cut-worker.md#the-read-back-one-read-allowed-one-refused), which closes ac8.
5. In the same week, set the Claude Console's monthly limit to **$90**
   ([where](../runbooks/claude-api-provider.md#the-console-spend-limit)).
6. [Prod](../runbooks/cut-worker.md#prod-1), after the promotion that carries this task.
7. Before anyone turns cutting on: [which commit the worker is from](../runbooks/cut-worker.md#which-commit-the-deployed-worker-is-from).

**The coach should know:** once this merges, an updated dev checkout has $8 a day and $90 a month. The month's
allowance shrinks with it, so a call may be refused although the day has money left. `debate-research usage` shows
which limit it is.

## Follow-up work

- **`v1-e42-t04`:** the tub's own delete needs the same `dynamodb:ReturnValues` limit on its role, if that role
  should not be able to read back what it deletes.
- **`v1-e41-t42`** (plan files): the two functions here already do what it asks, and can be copied.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (partial)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-24

**Notes:** Accepted as partial. The code and tests were read on the branch; the test results are the report's.

* **ac3, ac4, ac5 and ac7 pass. ac8 is not run:** it is the operator's read-back after the dev apply.
* **Questions:** Q1 A for now; v1-e42-t04 will make `tub cutting on` refuse without a flag that confirms the worker check. Q2 A, Q3 A, Q4 A.
* **The delete deviation is accepted, with a known gap.** The policy refuses a delete that asks for the old item, but DynamoDB has no condition key for `ReturnValuesOnConditionCheckFailure`. A hand-written delete that fails its condition could return a job's sentence, only to someone holding the coach's credentials. No command does this. "It can read no cut" in the permission set's description is slightly too strong; the next PM batch files the correction.
* **CI must be green before the merge.** The full affected run had 4 failures, which were fixed and rerun by name, but the whole set was not run again.
* **Merge order:** after the promotion work and v1-e09-t26's recordings, because this lowers the command line's dev budget to $8 a day and $90 a month. Sync first.
