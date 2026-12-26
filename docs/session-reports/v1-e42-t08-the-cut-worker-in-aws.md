# Session report: v1-e42-t08-the-cut-worker-in-aws

| | |
|---|---|
| Task | `v1-e42-t08-the-cut-worker-in-aws` — The cut worker in AWS: its table, bucket, roles, image and deploy, for dev and prod |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t08-the-cut-worker-in-aws.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t08-the-cut-worker-in-aws.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t08-the-cut-worker-in-aws` |
| Session status | PARTIAL: finished but for ac1, which is the operator's after the merge |

## Summary

The cut worker's AWS half is written and tested, and **nothing is in AWS**. A new module,
`infrastructure/modules/tub_cut`, holds the job table with its owner index, the seven-day result bucket, the
image repository, the function, its role, its log and the two key parameters. Dev and prod call it by the same
file. The tub's role and TubDeployer gain exactly what the spec lists. The image, its deploy script and
[the runbook](../runbooks/cut-worker.md) follow.

**ac2 to ac6 pass. ac1 is NOT RUN:** the dev plan needs the coach's credentials, after this merges. So the
phase stays `InProgress` and the merge is `--partial`.

No step redeploys the tub's function, and the `/cut` route stays closed.

**Look first at [the tub's cookie keys](#follow-up-work).** Checking how to keep the provider keys out of
Terraform state showed that the tub's own cookie keys are probably in it already.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `cut-worker-terraform` | Done | `terraform -chdir=infrastructure/modules/tub_cut test`: 14 passed |
| `cut-worker-image-and-deploy` | Done | `pytest tests/scripts -k tub_cut`'s three files pass (93 tests). I ran them by name, not the whole directory |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the PM reads the dev plan before the coach applies it | NOT RUN | Needs AWS credentials and the merge. [Steps 1 and 5 of the runbook](../runbooks/cut-worker.md#step-1--plan-dev-without-the-function) make the two plans the PM reads: everything but the function, then the function |
| ac2: both roles, entry by entry | PASS | `terraform test` in both modules → 14 and 27 passed. Each role is compared whole with a table written by hand from the ADR. They cover no model permission on the tub, no evidence bucket or Cognito on the worker, only the append on the audit log, and TubDeployer invoking the worker alone |
| ac3: nothing deployed turns strict links off or empties the refused hosts | PASS | `packages/debate_workers/tests/test_cut_worker_image.py` → 7 passed. It reads the function's variables from the Terraform and every instruction from the Dockerfile, loads the settings from the image's files, and runs a cut job on those files alone |
| ac4: a result and every version of it gone within days of its seventh | PASS | `terraform test`, run `results_and_every_version_of_them_are_gone_within_days_of_the_seventh`. Versioning is off, objects expire at 7 days, an older version at 1 day. `test_tub_cut_module.py` holds the rule to the whole bucket |
| ac5: deploy script and runbook | PASS | `test_tub_cut_deploy.py` → 68 passed; `test_tub_cut_runbook.py` → 19 passed. The second runs the runbook's own blocks against stubs, on a Wednesday and on a Tuesday |
| ac6: the index and the tub's Query on it alone, failing first | PASS | Red, then green, then ten planted breaks: [below](#ac6-failing-first) |
| Node: Terraform tests of the module pass | PASS | 14 passed, 0 failed |
| Node: cut worker deploy tests pass | PASS | 93 passed over the three `tub_cut` files |

### ac6, failing first

* **Without the index**, `tub_cut`'s tests: 11 passed, 3 failed. The index run failed on three assertions, and
  the run comparing what the tub is given errored. The third failure was an assertion of my own about a value
  the mock makes up; I removed it.
* **Without the grants**, `evidence_search`'s tests: 22 passed, 4 failed (the role table, the owner-index
  query, the worker's invoke, the deployer).
* **With both:** 14 and 27 passed.
* **Planted breaks for ac6**, each caught by an assertion: the index missing, another partition key, another
  sort key, `ALL` projected, a sentence projected; the Query missing, on the table, on `index/*`, on `*`, and
  given to the worker.

### Planted breaks for the rest

| Where | Breaks | Result |
|---|---|---|
| Terraform, ac6's ten included | 20 | All caught by an assertion. One, a model grant without its profile condition, first stopped the test with an error; I rewrote the assertion and it is now caught |
| Deploy script | 15 | 14 caught at once. Staging untracked files got past, because my `git` stub ignored its flags. Fixed, and caught |
| Environment, image and module text | 9 | All caught |
| Runbook | 7 | All caught |

### Final checks

| Check | Result |
|---|---|
| The changed code's test files, slow tests included: the three `tub_cut` files, `test_tub_deploy.py`, all of `debate_workers/tests`, `debate_api`'s `test_exposure.py`, `test_single_interpreter_source.py` | 281 passed in 34 s |
| `tests/infrastructure` and `tests/docs/test_backfile_import_plan_check.py`, which read files changed here | 156 passed |
| `terraform fmt`, `terraform validate` and tflint on dev and prod, tflint on both modules | clean |
| ruff format and check, pyright on the whole project, lint-imports (24 contracts), shellcheck | clean |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions` | clean |

**Left to CI**, on the PM's order of 2026-12-22: the whole affected set, which I never started here. CI must be
green before the merge. I saw no failure that I could not identify.

## Files changed

| Where | Why |
|---|---|
| `infrastructure/modules/tub_cut/` | The new module, its tests and README |
| `infrastructure/modules/evidence_search/` | The tub's four new grants and TubDeployer's, from one new input, `cut_worker` |
| `infrastructure/envs/dev`, `envs/prod` | The module's call, two variables, six outputs and the example tfvars, the same in both |
| `packages/debate_workers/` | The Dockerfile, ac3's tests, the README |
| `scripts/tub_cut_deploy.sh`, `tests/scripts/test_tub_cut_*.py` | The deploy script; tests of it, the module's text and the runbook |
| `docs/runbooks/cut-worker.md` | The operator's order for dev and prod. `evidence-search.md` gains one line pointing to it |

## Deviations from the spec

None.

## Decisions and assumptions

* **The keys' placeholder is written with `value_wo`.** Under the tub's pattern, `value` with
  `ignore_changes`, the stored key enters state. I checked with provider 5.100.0 against a stand-in for
  Parameter Store on this Mac: after a refresh the stored key was in `terraform.tfstate` and in the plan's
  JSON. With `value_wo` it was in neither, and the placeholder was not written again.
* **Policies name ARNs built from names**, so the plan the PM reads shows both roles in full instead of
  `(known after apply)`. Tests hold each name to its resource.
* **The first deploy needs a line in `owner.auto.tfvars`.** The script prints the digest, and Terraform creates
  the function from it. A later plan without that line destroys the function; the runbook says so.
* **The deploy script refuses Wednesdays in Chicago**, as the apply blocks do. `--dry-run` and `--read-back`
  change nothing and still run.
* **`evidence_search` refuses another environment's worker**, so dev's cannot be passed to prod's tub.
* **What the read-back does not prove.** It shows that the image starts, its settings load and its role reaches
  the table. It never reads a prompt, a key or a page, or calls a model. A test runs a whole job on the image's
  files, but Bedrock, the keys and the open web are first used in AWS by `v1-e42-t03`'s first real cut.
* **The image has not been built.** Its base image is not on this Mac, and pulling it is a network call. The
  script's staging ran for real, offline: 55 files, two wheels, and 51 locked packages, each with an arm64 or
  pure-Python wheel. Step 4's `--dry-run` is the first build.

## Operator follow-ups

All of it is in [the runbook](../runbooks/cut-worker.md), in order, dev and then
[prod](../runbooks/cut-worker.md#prod). Nothing is done on a Wednesday, so 2026-12-24 is the first day after
this report for an apply.

1. After the merge, plan dev without the function. **The PM reads it** (ac1). Expect 17 to add, 3 to change.
2. Apply it. Store the OpenAlex and api.data.gov keys.
3. Rehearse the image build, push it, and name its digest.
4. Plan the function. **The PM reads it.** Expect 2 to add. Apply it.
5. The read-back, the settings and the roles.
6. The same for prod, after the promotion. Its first plan may also show `v1-e39-t37`'s storage change.

The 17 and the 2 are from a plan of the module against a mocked provider. The 3 changes are read from the diff.

## Follow-up work

* **The tub's cookie keys are probably in Terraform state, in dev and in prod** (`v1-e39`). Their parameter
  uses `value` with `ignore_changes`, the pattern I saw put a stored value into state at the next refresh. The
  module's comment and [step 6 of its runbook](../runbooks/evidence-search.md#step-6--put-the-cookie-keys)
  both say they never are. I have not looked at the real state. State is private, but whoever reads it could
  forge a sign-in cookie. I recommend a small task: move the parameter to `value_wo`, then rotate the keys.
* **`v1-e09-t18` merged to `dev` while this was being written.** It touches no file changed here, but it changes
  `card_selection.py`, which the worker runs. This branch is not synced with it, and CI tests the two together.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-22

**Notes:** Reviewed from the report. Accepted for a `--partial` merge: ac2 to ac6 pass, and ac1 waits for the operator's dev plan, which the PM reads before any apply. The Goal stays InProgress.

* **ac6 holds as ruled:** one keys-only index, the tub's Query on that index's ARN alone, shown failing first and by planted breaks.
* **The decisions are accepted,** `value_wo` for the provider keys' placeholder included. It needs Terraform 1.11 or later, so the module's required version must say so and `ci` must run it.
* **The full test set is left to CI by the PM's rule of 2026-12-22,** on the merge with `v1-e09-t18`'s `card_selection.py`. The pull request's `ci` must be green before the merge.
* **No apply on a Wednesday.** The first plan is read against 17 to add and 3 to change, and the second against 2 to add. Any other count, or any change to the tub's function, stops there.
* **The tub's cookie keys:** the module does use `value` with `ignore_changes`, as the report says, so the stored keys may be in Terraform state. The PM files a task to move the parameter to `value_wo` and rotate the keys, in dev and prod.

### PM record, 2026-12-25: dev is done

Not a review; nothing above is changed. On 2026-12-24 the PM read both dev plans and the coach applied them: 17
added and 3 changed, then 2 added, as this report expected. The image is from `d17cd2cc`. The read-back answered
`not-claimed`, the six settings lines were as expected, and all 14 permission checks were `ok`. **ac1 passes.** The
figures are in [the runbook](../runbooks/cut-worker.md#what-to-record). The two provider keys are not stored in
dev: they are optional, and their parameters still hold placeholders. Prod's half follows the promotion, so the
Goal stays InProgress.

### PM record, 2026-12-25: prod is done, and the task is Succeeded

Not a review; nothing above is changed. From `main` at `f325570`, the PM read both prod plans before the coach
applied them. The first was 17 to add, 4 to change and 0 to destroy, and the apply did the same. Three of its
changes are the ones this report expected, and the fourth is `v1-e39-t37`'s temporary storage. The second was 2 to
add, and applied as 2 added. The read-back answered `not-claimed`, the six settings lines match dev's, and all 14
permission checks were `ok`. The two provider keys are not stored in prod, as in dev. They are optional.
[The runbook](../runbooks/cut-worker.md#what-to-record) holds the figures.

ac1 passed on 2026-12-24 and ac2 to ac6 passed before, so with prod done the Goal is Succeeded. Cutting stays off in
prod until `v1-e42-t11`: this image selects with `card.select` 1.1.0 and does not hold `v1-e09-t43`.
