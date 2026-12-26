# Session report: v1-e39-t38-the-tubs-cookie-keys-stay-out-of-terraform-state

| | |
|---|---|
| Task | `v1-e39-t38-the-tubs-cookie-keys-stay-out-of-terraform-state` — The tub's cookie keys stay out of Terraform state, and both keys are replaced in dev and prod |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t38-the-tubs-cookie-keys-stay-out-of-terraform-state.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t38-the-tubs-cookie-keys-stay-out-of-terraform-state.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t38-the-tubs-cookie-keys-stay-out-of-terraform-state` |
| Session status | PARTIAL: finished but for ac4 and ac5, which are the operator's after the merge |

## Summary

The tub's cookie keys no longer enter Terraform state, and the runbook has the operator's blocks that replace
both keys in dev and prod. **Nothing is in AWS**: I ran no plan or apply, and read no real state or plan file.

ac1, ac2 and ac3 pass. **ac4 (dev) and ac5 (prod) are NOT RUN**, so the phase stays `InProgress` and the merge
is `--partial`.

**Look first at [Brought up to date, 2026-12-25](#brought-up-to-date-2026-12-25)**, after the PM's review: the
sync, what has been applied since, and the saved plans there are now. From the merge until dev's sitting, nobody
applies any other dev Terraform.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-tubs-cookie-keys-stay-out-of-terraf` | Done, but for the operator's steps | `terraform -chdir=infrastructure/modules/evidence_search test`: 27 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: `value_wo` at version 1, Terraform 1.11, tests that fail when the old form comes back | PASS | Red on the old module: `terraform test` 26 passed, 1 failed on the new assertion; `test_hand_written_parameters_stay_out_of_state.py` 2 failed. Green: 27 and 2 passed. `scripts/terraform_checks.sh` → `All Terraform checks passed.` |
| ac2: no stored key in any state or plan made after the migration's apply | PASS | [Measured](#what-the-apply-does-measured) on the module's own resource, taken from git before and after |
| ac3: the runbook's blocks, the module's comment and step 6 | PASS | `test_cookie_keys_runbook.py` → 43 passed: 22 before [the PM's review](#changes-after-the-pms-review-of-2026-12-23), 21 added by it. A [rehearsal](#the-rehearsal) ran the pasted blocks from the plan to the state check |
| ac4: dev | NOT RUN | The operator's, after the merge |
| ac5: prod | NOT RUN | The operator's, after dev's sitting and the next promotion |
| Node: `terraform test` in the module | PASS | 27 passed, 0 failed |

### What the apply does, measured

Provider 5.100.0 and Terraform 1.16.3, against a stand-in for Parameter Store on this Mac, with made-up keys.

| Step | What is written to the parameter | A stored key in the state | In the plan's JSON |
|---|---|---|---|
| Old module, any later apply | Nothing | **Yes** | **Yes** |
| **The migration** | **The placeholder, over the real keys** | No, afterwards | **Yes, the old key** |
| New keys written, then a plan and an apply | Nothing | No | No |
| The description reworded | Nothing: `No changes` | No | No |
| A tag changed | Nothing | No | Not checked |
| An apply from a checkout older than this | **An empty value** | No | No |

* **`ignore_changes = [description]` works.** Without it, a reworded description sent an empty value over the
  keys. With it, the plan says `No changes`. It adds nothing to a first plan, creating or migrating, so both
  modules have it.
* **Whether AWS refuses an empty value is not confirmed.** The API page I had read gives no minimum length,
  and a search said it is 1. The runbook says we have not confirmed it.

### Tests, and what they catch

The Terraform assertion and the text test were run red before the module changed. The runbook's tests were
written after its functions, so I showed them failing with planted breaks instead: 20 breaks, 17 in the runbook
and 3 in the modules, all caught by an assertion. Among them: a Wednesday allowed, an older checkout accepted,
the plan kept after the sitting, the environments replaced before the keys are stored, another image, an older
environment ignored, the description not put back, and a delete that does not ask.

### The rehearsal

The functions were pasted into an interactive zsh, then run in order: plan, sitting, state check, resume, state
check, plan. Terraform and the AWS CLI's `ssm` calls were real, against the stand-in; `lambda`, `ecr`, `logs`
and `curl` were stubs. The plan file's mode was `0600` and it was gone after the sitting. The state check found
none of the keys. No key was printed, and no key file was left.

Separately, against the real app code: a sign-in cookie from before gets "did not check out" while its key is
held, and "took too long" once both keys are replaced.

### Changes after the PM's review of 2026-12-23

Four changes to the runbook's blocks, against the stubs only. Nothing outside the runbook, its test file and
this report changed.

| Asked | What the block does now | Test, in bash and in zsh |
|---|---|---|
| 1. An interrupt during the sitting | From the moment the apply starts: `STOP: interrupted, and the keys may be gone. Run now: tub_keys_resume <env>`. Before it: `STOP: interrupted. Nothing has changed.` | Seven points, in the sitting and in the resume block |
| 2. An interrupted plan | The saved plan is deleted on every exit that did not say `OK`, and the block says `No saved plan is kept.` | While Terraform plans, and while the plan is read |
| 3. A description that cannot be put back | Every check still runs, then the run ends in `STOP`, never `Finished` | The restore fails all five times |
| 4. zsh | Skipped, with the reason, where zsh is not installed | The tests above, and one full dev sitting |

**Red first:** 20 of the 21 new cases failed on the old blocks, each for the reason in the review. The 21st, the
full sitting in zsh, passed at once, because the blocks already worked there. I showed it failing with a break
that only zsh sees, a variable named `status`: the bash cases passed and the zsh ones failed. Seven more planted
breaks were all caught.

**Three things the review did not name, fixed with it:**

* The first version of the STOP line was lost when the interrupt landed on a command whose output goes to a
  file, as the plan and the key write do. The line now goes to stderr.
* A second Ctrl-C while the fallback was putting the description back left it changed. That part now ignores
  Ctrl-C.
* An interrupted resume block says what to run too, with `description` when it was the fallback.

The "If the sitting stops" table has a row for the interrupt, and one for a terminal that closed, which leaves
no last line to read. I also pressed a real Ctrl-C in an interactive zsh, during the plan, the apply and the key
write: the STOP line showed each time, and no plan or key file was left.

**Checks for this round:** the runbook's test file, 43 passed; ruff check and format, `check_links.py` and
`check_command_blocks.py --base origin/dev`, clean. As ordered, nothing else was run again, so pyright on the
changed test file is CI's. The branch was not synced.

### Final checks

These are from before the review.

| Check | Result |
|---|---|
| The changed tests, `tests/infrastructure`, and every test file that names the two runbooks or the two modules | 380 passed in 38 s |
| `scripts/terraform_checks.sh`, both modules' `terraform test` among it | passed |
| ruff check and format, pyright on the whole project, lint-imports (24 contracts) | clean |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | clean |

**Left to CI**, by the coach's order for this task: the whole affected set, which I never started, and any slow
or browser test in the files above, which the default run leaves out. CI must be green before the merge.

## Files changed

| Where | Why |
|---|---|
| `infrastructure/modules/evidence_search/` | The parameter, its comment, the 1.11 floor, the README and the module's test |
| `infrastructure/modules/tub_cut/` | The same `ignore_changes`, and the comment and README on the empty value |
| `infrastructure/README.md` | How a parameter a person fills in is made, and the 1.11 floor |
| `docs/runbooks/evidence-search.md` | The new section, step 6, the order table, promotion item 12 and two record rows |
| `tests/infrastructure/`, `tests/docs/` | One test of both parameters' text, and the runbook's tests |
| The task spec | ac1 and ac2, reworded by the PM's rulings of 2026-12-23 |

## Deviations from the spec

ac1 and ac2 are reworded in the spec, as the PM ruled. Nothing else.

## Decisions and assumptions

* **The blocks are functions, pasted once.** Dev and prod then run the same code, and the sitting has no point
  where the operator has to decide something while the placeholder is live.
* **AWS does not document that pointing a function at its own image replaces its environments.** So the sitting
  waits for the update to be Successful, then checks in the app log that each environment that answered started
  after the new keys. An old environment that answers nothing in that minute would not be seen.
* **An older environment is judged by its log stream's creation time**, compared with this Mac's clock.
* **The fallback is `tub_keys_resume <env> description`.** It stores fresh keys again, so that its old-cookie
  check has a cookie to test.
* **A Wednesday or another refusal at the start leaves the saved plan in place.** Once the sitting starts, the
  plan is deleted however it ends. The runbook says to delete it by hand if the sitting is put off.
* **The delete block asks about each file**, so a plan that is waiting to be applied is kept by answering `n`.
* **Expected plan counts come from the merged code**, not from a real plan.

## Operator follow-ups

Steps 1 and 2, and the table of saved plans, are as of 2026-12-23.
[The newer list](#saved-plans-on-this-mac) replaces them.

All in [the runbook's section](../runbooks/evidence-search.md#replacing-the-cookie-keys-and-keeping-them-out-of-terraform-state-v1-e39-t38).
Nothing is done on a Wednesday.

1. **Now, before the merge: the JSON plan in `/tmp`.** It was made on 2026-12-21 under the old module. I have
   not opened it. It is only a printout of a saved plan and can be made again. Deleting it waits for the coach's
   word.
2. Before the merge: the 2026-12-25 promotion, and the cut worker's two dev applies.
3. Dev: the plan, **which the PM reads**, then the sitting (about 4 minutes), the browser check, the state check
   and the old saved plans.
4. Pull every checkout that applies, `caselist-credentials-dev` among them, before its next apply.
5. Prod: the same after a promotion that carries this, with the cut worker and `v1-e39-t37`'s storage applied
   first. Then the coach's own prod account, before any tester's.

**The saved plans on this Mac**, by name and date only. I opened none.

| Folder | Files |
|---|---|
| `caselist-credentials-dev/infrastructure/envs/dev` | `caselist-credentials` 10-24, `caselist-run` 10-24, `caselist-tasks` 10-24, `caselist-alerts` 10-25, `landscape-read` 10-25, `caselist-cutover-image` 10-25, `caselist-run-schedule` 10-26, `caselist-late-alarm` 10-26, `run-lock-conditional-writes` 10-31, `caselist-run-memory` 11-01, `caselist-schedule-scheduled` 11-15, `caselist-run-schedule-alone` 11-19, `bedrock-access` 12-14, `caselist-new-image` 12-21 |
| `prod-deploy/infrastructure/envs/prod` | `v1-promotion` 12-18, applied that day |
| `/tmp` | `caselist-new-image-plan.json` 12-21 |

I do not know whether `caselist-new-image` of 12-21 has been applied.

## Follow-up work

* **Other runbooks write a plan's full JSON to `/tmp`, readable by every user, and leave it there**
  (`caselist-cloud-run.md`, `caselist-run-alerts.md`, `caselist-cutover.md`, `caselist-cloud-credentials.md`,
  `bedrock-access.md`, `run-lock-conditional-writes.md`). After this task it holds no cookie key, but it still
  holds the Cognito client secret, which is in state by the PM's decision of 2026-10-19. I suggest a small task:
  pipe the JSON to the check, or write it for the operator alone and delete it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Reviewed from the report, with the runbook's blocks and both modules' parameters read on the branch. Accepted for a `--partial` merge. ac1, ac2 and ac3 pass as reworded. ac4 (dev) and ac5 (prod) are the operator's, so the Goal stays InProgress.

* **The merge waits** for the 2026-12-25 promotion and for both of the cut worker's dev applies. From the merge until dev's sitting, no other dev Terraform is applied. The branch is synced just before its PR.
* **The rulings are built as given.** `ignore_changes = [description]` was measured to stop the empty write, and both modules have it. An apply from an older checkout still empties the parameter, so every checkout that applies is pulled first.
* **Accepted:** the blocks as functions, the log-stream check with its stated blind spot, and runbook tests shown failing by planted breaks, since they were written after the functions.
* **`caselist-new-image` of 2026-12-21 was applied that day** (run image v1.1.0-dev.561, read back). So neither it nor its JSON in `/tmp` is waiting for anything, and both can be deleted.
* **The full test set is left to CI,** which must be green before the merge.
* **The PM files** the other runbooks' plan JSON left readable in `/tmp` (P3).
* **The four fixes asked for on 2026-12-23** (an interrupt during the sitting, the plan file after an interrupted check, the fallback's last line, and zsh in the tests) were read on the branch.

## Brought up to date, 2026-12-25

After the PM's review above, and not covered by it. Only the runbook and this report changed. No block, module,
test or spec did, beyond what the sync brought.

**ac4 (dev) and ac5 (prod) are still NOT RUN**: they are the operator's, dev's after the merge and prod's after
dev's sitting and a promotion that carries this. The phase stays `InProgress`, and the merge is `--partial`.

### The sync

Rebased onto `dev` at `e05e9cb` with `scripts/task sync`. One conflict, in the runbook's "What to record" table:
`dev`'s two filled-in rows on the 10,240 MB storage are kept, then the two rows on the cookie keys. `git range-diff`
shows every other commit unchanged. Item 13 of the promotion checklist keeps "Granted 2026-11-04" beside item 12.
Nothing is pushed.

### What the runbook says now

| Where | Correction |
|---|---|
| What comes first | The cut worker's applies are done: dev 2026-12-24, prod 2026-12-25 with the 10,240 MB storage. Prod still needs a promotion that carries this task: the one of 2026-12-24 did not |
| Prod's sitting | It signs the coach out of prod. The coach's account was made on 2026-12-25, so prod has dev's browser check: signed in before, a `302` on reload after, then a fresh sign-in |
| Item 12, and the record row | The same. No tester's account before prod's sitting, and the `302` is recorded for both |
| `to destroy` | In dev and in prod it means a digest line is missing from `owner.auto.tfvars`, and such a plan is never applied. A table names the lines: `tub_cut_image_digest` in both, `caselist_image_digest` in dev |
| The checkouts | Dev is applied from `dev-deploy`. It and `caselist-credentials-dev` are on a detached commit, where `git pull` fails, so the block uses `git fetch origin` and `git switch --detach origin/dev` |
| `dev-preview` | Not used to apply dev: its owner file has neither line |

"Never applied" is said of this section's plans only. A caselist image's own plan destroys the old task
definitions, as the one of 2026-12-25 did.

**The migration's own plan still holds the old key**, and so does its JSON. No state or plan made after its
apply does. The sitting deletes that plan when it ends, whether it passed, failed or was interrupted. Measured
again on 2026-12-25 on the module's own resource, against the stand-in with made-up keys, with the same result
as in the table above.

**The blocks already stop where they must**, tried in zsh against the stubs. A dev or prod plan that also deletes the
cut worker's function, and a dev plan that also deletes the weekly run's task, end in `STOP` with no saved plan
kept. The sitting refuses such a plan before the apply. At `dev-preview`'s commit, `82da8d7`, the plan block stops
as an older checkout, before any call.

### Saved plans on this Mac

By name and date only. I opened none.

| Where | Files |
|---|---|
| `caselist-credentials-dev`, dev | `caselist-credentials` 10-24, `caselist-run` 10-24, `caselist-tasks` 10-24, `caselist-alerts` 10-25, `landscape-read` 10-25, `caselist-cutover-image` 10-25, `caselist-run-schedule` 10-26, `caselist-late-alarm` 10-26, `run-lock-conditional-writes` 10-31, `caselist-run-memory` 11-01, `caselist-schedule-scheduled` 11-15, `caselist-run-schedule-alone` 11-19, `bedrock-access` 12-14, `caselist-new-image` 12-21 |
| `prod-deploy`, prod | `v1-promotion` 12-18 |
| `dev-deploy`, dev | `caselist-new-image` 12-25: applied that day (2 added, 4 changed, 2 destroyed). The coach was deleting it, and it was gone when I listed again |
| `/tmp` | `caselist-new-image-plan.json` 12-25: the same plan's JSON, also gone. It had replaced the one of 12-21 |

The PM's review says the `caselist-new-image` plan of 12-21 was applied and can be deleted. After each sitting,
the runbook lists what is left and asks about each file.

### Checks, after the sync

| Check | Result |
|---|---|
| `test_cookie_keys_runbook.py` and `test_hand_written_parameters_stay_out_of_state.py`, by name | 45 passed |
| The affected set, once: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 118 test files: 3,273 passed in 270 s. Then 26 slow and browser tests in 3 files: passed in 35 s |
| `scripts/terraform_checks.sh` | `All Terraform checks passed.` A first run beside the affected set was stopped by my own 118 s limit, with no failure up to there. The full run after it passed |
| ruff check and format, pyright on the whole project, lint-imports (24 contracts), `validate_specs.py` | clean |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | clean |

**Left to CI:** the 6 files (99 tests) in `tests/smoke` and the CLI's `bucket_mode` that `--run` always leaves.
This branch changes none of them.

**Tests added by this task:** 13 test functions, 45 cases, and one new assertion in the module's own test.
**Removed:** none. **Seconds added:** about 24 in one process, about 5 on this Mac's usual parallel run. That is more than 25 cases and 10 seconds, because the blocks
guard access control: a sitting that stops badly leaves the tub down or an old key live, so each failure and
interrupt is run, and the interrupts in the operator's zsh too. Today's work added no test.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (partial)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:** This review covers what changed since the one of 2026-12-23, read on the branch at `f87d3a6`. Accepted for a `--partial` merge. ac4 (dev) and ac5 (prod) are the operator's, so the Goal stays InProgress.

* **The sync is clean.** The accepted commits are unchanged by it, except for the "What to record" table, which keeps `dev`'s two filled-in rows and then the two on the cookie keys. The code, the blocks' functions and the first review are as accepted.
* **The runbook's corrections are right:** what has been applied, prod's browser check with the coach's account, `to destroy` meaning a missing digest line, and commands that work in `dev-deploy`. So are the notes on `dev-preview`, the applied `caselist-new-image` plan, and the migration's plan still holding the old keys.
* **The plans should hold the migration alone.** `dev` has no other Terraform change since the last applies in dev and in prod, and both owner files have their digest lines. This was read from the files, not from a plan.
* **The order:** the merge, dev's sitting, the next promotion, then prod's sitting. From the merge until dev's sitting, nobody applies other dev Terraform. From the promotion until prod's sitting, nobody applies other prod Terraform. Neither sitting is on a Wednesday, and the PM reads each plan first.
* **If dev's sitting cannot come before the promotion's checks,** the merge waits until after the promotion.
* **Every checkout that applies is brought up to date after the merge:** `dev-deploy` and `caselist-credentials-dev` now, `prod-deploy` after the promotion.
* **Not checked by the PM:** no test was run again, and no real plan, state or key was read. CI must be green before the merge.

## PM record, 2026-12-25: both keys are replaced in dev and prod, and the task is Succeeded

Added by the PM. Nothing above is changed, and this section is not a review. Dates are Chicago time.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac4: dev | NOT RUN | PASS | The PM read the plan: `0 to add, 1 to change, 0 to destroy`, the cookie-keys parameter alone. The sitting ended in `Finished`, with the parameter at version 4. The state check found no cookie key in the current state. In the tab from before, the old cookie got a `302` to sign-in, and a fresh sign-in in an Incognito window worked |
| ac5: prod | NOT RUN | PASS | After the promotion that carries this task (#1131, `d769ba4b`), from the `main` worktree. The PM read the plan: `0 to add, 1 to change, 0 to destroy`, the same one change; applied the same. Two new 32-byte keys are stored as version 4 of the parameter, neither of them in an earlier version. The function was updated on the image it already ran, `/healthz` answered, a cookie from before was refused, and the one environment that answered had started after the keys were stored. It ended in `Finished`. The current state holds none of the 4 keys the parameter has ever held. The old tab got a `302`, and a fresh sign-in in an Incognito window worked |

* **Saved plans.** Each sitting deleted its own. The 14 older ones in `caselist-credentials-dev` and `v1-promotion` in
  `prod-deploy`, listed above, are gone too: the PM looked for them by file name the same evening and found none.
* **Other Terraform.** Dev and prod can be planned and applied again, from a checkout that has this task.
* **Testers' accounts.** `v1-e39-t10`'s item 12 no longer waits for this task.

Every criterion passes, and the Goal is `Succeeded`.
