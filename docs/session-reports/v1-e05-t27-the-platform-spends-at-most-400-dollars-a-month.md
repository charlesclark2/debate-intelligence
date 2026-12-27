# Session report: v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month

| | |
|---|---|
| Task | `v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month` — The platform plans to spend at most $400 a month in all, and one report shows the month so far against it |
| Spec | [`plan_specs/v1/e05-model-router/t27-the-platform-spends-at-most-400-dollars-a-month.yaml`](../../plan_specs/v1/e05-model-router/t27-the-platform-spends-at-most-400-dollars-a-month.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The platform's $400 a month is now in the code, the alarms and the documents: $250 for dev's models, $100 for
prod's and $50 for hosting. The command line has $240 a month and $28 a day in dev, and $70 and $7 in prod as
before. A test holds the sum to exactly $400, over the committed and the built-in profiles.
`debate-research usage --month` shows the month so far against it, and with `--aws` reads hosting from the bill.
A command that made a paid call warns on stderr past 75% and 90% of its month. In Terraform the model budget is
$350, a new budget watches the whole account at $400, and the two hosting budgets are $25 each.

**The Goal stays InProgress.** What is open is the operator's: the AWS plan, apply and read-back (ac6), and the
Console's limit with the first `usage --month --aws` (ac7). Nothing was planned, applied or read from AWS, and
no model was called, by this session.

**For the PM to look at first:** the plan check in `docs/runbooks/aws-account-baseline.md`, since the plan is
read against it, and the one file changed outside the packages without a ruling, `scripts/terraform_checks.sh`.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `the-platform-spends-at-most-400-dollars` | Built; ac6 and ac7 wait for the operator | The node's own command passes, below |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the bill read before the figures | PASS | The operator read November 2026's bill on 2026-12-26, before the figures were committed (`cea0457`): over the $13 estimate, inside $50, and under $35 with the untested lines added. The section below has the lines, and no amount |
| ac2, the figures and the $400 test | PASS | Failed first: `pytest test_settings_environments.py -k 'dollars or override'` → 1 failed at `200.0 + 50.0 == 400.0`, 5 passed. After: `test_settings_environments.py`, `test_budget.py`, `test_config_command.py` and `test_version.py` → 179 passed. In `test_budget.py` only dev's limit, its margin and one docstring changed |
| ac3, no old figure stated as today's | PASS | `git grep` for the old amounts, less session reports, specs, ADRs and recorded data: what is left is prod's figures, the pilot's own $10 budget, worked examples and `CHANGELOG.md`'s entry for a past release. The list of places is under "Files changed" |
| ac4, `usage --month` | PASS | 22 tests in core and 6 in the CLI for the report pass. Not shown failing before the code existed: see Deviations 5 |
| ac5, the warning after a paid call | PASS | `test_usage_near_the_months_limit_…` over $79.99, $80 and $116 on top of $100, for a command that succeeds and one that fails: only stderr changes. Also Deviations 5 |
| ac6, the AWS budgets | NOT RUN, in part | The Terraform tests pass: `terraform test` → 4 passed in the module, 2 in the root. With the old figures put back, 2 of the 4 and both of the 2 failed. **Open, the operator's:** the plan, the PM's reading of it, the apply and the read-back |
| ac7, the Console's limit and the first `--aws` reading | NOT RUN | The operator's, after the merge |
| Node: The $400 month checks pass | PASS | `pytest packages/debate_core/tests/application packages/debate_cli/tests/test_usage_command.py tests/infrastructure -k "budget or usage or environments"` → 242 passed |

### Closing checks

| Check | Result |
|---|---|
| Affected set, once: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit at 94%** of 18,345 tests, on a busy machine (load 20 to 40). It had chosen 603 of 923 test files |
| The failure in that run | One. The files from 74% of the collection order on were run again by name: `tests/docs/test_check_links.py` failed on a runbook heading this task had renamed and an older report links to. The heading is back, and the file passes. The other 1,727 tests of that half and the 824 of the last part passed. Two earlier passes over the same files stopped at 115 seconds, at 55% and 68%, with no failure |
| Smoke files changed, by name | `test_cli_smoke.py`, `test_usage_smoke.py` → 25 passed. `test_live_canary.py` holds only live checks, so it did not run |
| `tests/architecture` and the link check, after the `pyproject.toml` edit | 338 passed |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | clean; 0 errors; 24 contracts kept |
| `check_thin_handlers.py`, `check_command_blocks.py`, `check_links.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | all pass |
| Terraform `fmt -check`, `validate`, `tflint` on the module and the root | clean, offline. `scripts/terraform_checks.sh` as a whole was left to CI |

**Left to the pull request's CI, which must be green before the merge:** the affected set to its end, slow tests
included; the 259 files reached only through the root `conftest.py`; `tests/smoke`; the CLI's `bucket_mode`
tests; and, because `pyproject.toml` changed after the run, the whole selection.

### The bill reading (ac1), 2026-12-26

The operator read November 2026, the last full month, as `debate-admin` with six read-only Cost Explorer
requests. The amounts are not recorded here, because the repository is public. The bill's parts agreed
with its total.

* **Hosting is over the $13 estimate and inside $50.** With the lines November could not test added, it is
  also under the $35 at which the PM rules on the split, even if every untagged charge that could be ours is
  counted.
* **S3 is the line that is over its estimate.** The reading did not split it into storage, requests and
  transfer, so the cause is not known.
* **The encryption keys match:** the five in Terraform were all on the bill.
* **Lines November could not test:** the cut worker in both environments, the weekly landscape stage, and
  prod's search index in use.
* **The weekly run's Fargate charge carries no tag,** so a tag filter alone misses it. The environment
  budgets filter on that tag.
* **Most untagged spend is not ours.** Nothing in `infrastructure/` creates it.
* `debate-dev` can read Cost Explorer, so the report needs no admin profile.

## Files changed

* **`debate_core.application`:** `settings.py` (each environment's day and month, hosting's $50, the $400),
  `month_spending.py` (new: the parts, the total, what is incomplete, the 75% and 90% rule),
  `cut_jobs/spending.py` (text only).
* **`debate_core.integrations`:** `cost_explorer/` (new: the bill in two requests), `models/usage.py` (a month
  split into Bedrock and the Claude API).
* **`debate_cli`:** `commands/usage.py` (`--month`, `--aws`, `--aws-profile`),
  `presenters/month_spending_presenter.py` (new), `container.py` (its factories, and whether a paid call was
  made), `app.py` (the warning as a command ends).
* **`config/`, `.env.example`:** the figures and their comments.
* **Terraform:** `modules/model_spend_budget` ($350 and its notices), `bootstrap/organization` (the account's
  budget, $25 and $25, and the root's first tests), `scripts/terraform_checks.sh` (runs a root's tests too).
* **Documents:** the process document's "Model spend", three runbooks, ADR-0021's amendment, the module and
  root READMEs, `infrastructure/README.md`, and the coach's accounts guide.
* **`pyproject.toml`:** the new integration in the import-linter lists.

### Where today's figures were found (the search, 2026-12-26, before any figure changed)

Searched the tracked files, less `plan_specs/`, earlier session reports and recorded JSON, for the two
constants, the two settings and the dollar amounts. **Every place below has since changed,** except
`model_routing.prod.yaml`, whose $7 and $70 are still right.

* **Settings and config:** `application/settings.py` (both constants and their docstrings, the
  `budget_usd_daily` field text, both built-in profiles), `config/profiles/dev.toml` and `prod.toml`,
  `config/model_routing.dev.yaml` and `model_routing.prod.yaml` (header comments), `.env.example`.
* **Code text:** `application/cut_jobs/spending.py` (the module docstring and `WEB_CUT_CAPS`'s).
* **Process and runbooks:** `docs/process/branching-and-environments.md` (the environments table and
  "Model spend"), `docs/runbooks/claude-api-provider.md`, `docs/runbooks/aws-account-baseline.md` (the
  model budget's section, its plan check and its first reading), `docs/runbooks/bedrock-access.md`.
* **Terraform:** `modules/model_spend_budget` (`main.tf`, `README.md`, the test),
  `bootstrap/organization` (`variables.tf`, `terraform.tfvars.example`), `infrastructure/README.md`.
* **Decision records:** ADR-0021, by a dated amendment. ADR-0012, 0019, 0020 and 0023 quote the figures
  of their day as context.
* **Tests that pin them:** `test_settings_environments.py`, `test_budget.py` (the committed-route
  reservation test), `test_config_command.py`, `test_version.py`, `tests/smoke/test_cli_smoke.py`,
  `test_usage_smoke.py`, `test_live_canary.py`, `tests/docs/test_model_spend_budget_plan_check.py`.
* **Outside this task's packages:** `docs/guides/evidence-search-accounts.md` (one sentence) and
  `infrastructure/modules/static_site/variables.tf` (one description). Raised with the PM.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 21 functions, 54 cases; and 2 Terraform runs | 5 functions, 14 cases | about 6, half of it one smoke check |

More than 25 cases, because these are spending limits: 15 are the plan check's, which stands between a plan and
the apply, and most of the rest are one rule of the month's total each. The removed ones pinned one $100 and one
$10 for both environments, and the budget's move into its module, which was applied long ago.

## Deviations from the spec

The first three follow the PM's rulings of 2026-12-26. `dev`'s copy of the spec already carries them.

1. **The hosting budgets are $25 and $25,** not the $15 and $35 this branch's copy of the spec says.
2. **Hosting counts the untagged Fargate charge,** marked in the report as matched and not proved. Other
   untagged charges are listed beside the total and set off no warning.
3. **Two files outside the packages, one sentence each:** `docs/guides/evidence-search-accounts.md` and
   `infrastructure/modules/static_site/variables.tf`.
4. **`scripts/terraform_checks.sh` was changed, and no ruling covers it.** It ran the tests of modules only. The
   account's budget and the hosting figures are in the organization root, so ac6's tests would never have run
   in CI. It now runs a root's tests too. No other root has any.
5. **ac4 and ac5's tests were not run before the code existed.** They were run afterwards against 19 copies with
   one rule switched off each, and every copy failed. ac2's test and the Terraform tests did fail first.

## Decisions and assumptions

* **Bedrock or the Claude API is told by the model id,** because the usage log has no provider field: Claude API
  ids start with `claude-`, Bedrock's do not. Claude Platform on AWS uses the same ids and would be counted as
  the Claude API. No route uses it.
* **Any model on the AWS bill counts as ours,** whoever called it: AWS gives model calls no tag. That errs early.
* **The two Cost Explorer requests** group by the `Environment` tag with the service, and with the usage type. A
  second page of an answer makes hosting `not read`, since what is missing would read as nothing.
* **The Fargate match** is the usage types our weekly task has: ARM, in `us-east-1`. x86 Fargate is listed with
  the charges that are not ours.
* **If both environments' logs are one folder,** it is counted once as dev's, and prod's shows as not read.
* **A web cut that never said what it cost counts at its whole $0.75,** as in `tub cutting usage`.
* **On the first day of a month** AWS has no whole day to show, so hosting is not read.

## Operator follow-ups

1. **The AWS budgets, after this merges and not on a Wednesday.** Follow
   [Applying a change to the budget](../runbooks/aws-account-baseline.md#applying-a-change-to-the-budget) in
   order: the worktree, the sign-in, the tfvars (it sets the two hosting figures to 25), the plan, and the plan
   check. About 5 minutes. **Then stop:** the plan's text and the check's line go to the PM.
   * Expected: `Plan: 1 to add, 2 to change, 0 to destroy.` (`3 to change` if dev's figure was not already 25),
     and one line starting `PLAN OK` that ends `permission set or assignment changes: 0`.
   * The apply is the coach's, after the PM has read the plan. The runbook's first reading, the day after, is
     the read-back.
2. **The Claude Console's monthly limit: $240,** in the same week as the merge
   ([where](../runbooks/claude-api-provider.md#the-console-spend-limit)). It leaves out dev's web cuts, which run
   on Bedrock.
3. **The first `usage --month --aws`,** from an installed build that has this change, on any day but the first of
   a month. It costs $0.02 and needs three sign-ins: `debate-dev`, `debate-dev-tub-accounts` and
   `debate-prod-tub-accounts`. For the report: whether hosting is inside $50, whether billed and logged model
   spend agree, and nothing in dollars.

## Follow-up work

* **The weekly run's Fargate charge could carry our tag.** If its schedule propagated the task definition's tags,
  the hosting budgets would see the charge and the report would have nothing to match. That is Terraform in
  `modules/caselist_run` (E40), for the PM to weigh.
* **S3 is the hosting line over its estimate.** The report shows the tagged total, not S3 alone; if hosting nears
  $50, S3 is the first place to look.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:**

Partial is right: the change is built, and ac6 and ac7 are the operator's.

* **The $400 is exact.** Dev $250, prod $100 and hosting $50, over the committed and the built-in profiles, with web cuts inside dev's and prod's figures. In the month's total, web cuts count once: billed model charges are compared with everything logged on Bedrock, web cuts included, and only the excess is added.
* **A part that cannot be read is never $0.** It shows `not read` with the reason, `null` in `--json`, and the total is marked incomplete. The warning goes to stderr after the command's result is settled, so the exit code and stdout stay as they are.
* **The AWS budgets match the rulings:** models $350, the whole account $400 with no filter, hosting $25 and $25. The plan check stops on any destroy, any permission set or assignment change, and any other resource.
* **The plan check does not compare the hosting budgets' filter or notices,** only their $25. The PM reads those lines in the plan's text before the apply.
* **Deviations 1 to 5 are accepted,** `scripts/terraform_checks.sh` included.
* **Tests:** merged with `dev` at `fce64ce` with no conflict, 907 related tests pass. The affected set stopped at its time limit at 94%, and the Terraform tests were not run in this review, so the pull request's CI must be green before the merge.
* **One line of the bill reading is shortened** in the commits before they are pushed: it said more than this public repository needs.

**Still open:** ac6 (the plan, the PM's reading, the apply, the read-back) and ac7 (the Console's $240 and the first `usage --month --aws`). Record limits and yes or no answers, never a billed amount.

### After the merge: ac6 and ac7 (PM, 2026-12-27)

**Both are met, and the Goal is Succeeded.** The coach ran every step and the PM read the output.

* **ac6, the AWS budgets: PASS.** The PM read the plan and the coach applied it on 2026-12-26. The reading of
  2026-12-27 shows $25 for dev's hosting and for prod's, $400 for the account and $350 for models. The account's
  notices are at $300 and $360 and a forecast of $400. The model budget's are at $262.50, $315 and $350 and a
  forecast of $350. Its spend is above zero and agrees with Cost Explorer's to within a few cents, the budget's
  running a little ahead, as the runbook allows.
* **Two more budgets are in the list,** $10 each for dev's and prod's tub. They are older than this task
  (`docs/runbooks/evidence-search.md`) and share the name prefix, so the runbook now says to expect six.
* **ac7, the Console and the first `usage --month --aws`: PASS.** The coach set the Console's limit to $240 on
  2026-12-26. Hosting is inside $50, four days before the month ends. Billed model spend is above what we logged by
  less than a tenth, so the two are close but not equal, and the report counted the higher one, as it should.
* **One part was not read:** prod's web cuts, because the permission comes with v1-e42-t09's apply in prod. The
  report said so and marked its total incomplete. Web cutting is off in prod.
