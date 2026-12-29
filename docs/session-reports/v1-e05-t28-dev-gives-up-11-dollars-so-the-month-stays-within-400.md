# Session report: v1-e05-t28-dev-gives-up-11-dollars-so-the-month-stays-within-400

| | |
|---|---|
| Task | `v1-e05-t28-dev-gives-up-11-dollars-so-the-month-stays-within-400` — Dev's models get $239 a month, so that web cuts' worst case stays inside the $400 |
| Spec | [`plan_specs/v1/e05-model-router/t28-dev-gives-up-11-dollars-so-the-month-stays-within-400.yaml`](../../plan_specs/v1/e05-model-router/t28-dev-gives-up-11-dollars-so-the-month-stays-within-400.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t28-dev-gives-up-11-dollars-so-the-month-stays-within-400` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Dev's models are held to $239 a month and its command line to $229, in the committed and the built-in profile. The $11 that
frees has a name, `WEB_CUT_OVERRUN_MONTHLY_SHARE_USD`, and a test adds every share and the $11 to exactly $400. The AWS model
alarm is $339 in Terraform, with its notices, and the runbook's plan check accepts that one change and refuses anything else.
Every document, comment and test that stated the old figures as today's has the new ones.

**The Goal stays InProgress.** `ac6` is the operator's: the plan, the PM's reading of it, the apply, the read-back and the two
Console limits. This session planned, applied and read nothing in AWS or the Console, and called no model.

**For the PM to look at first:** the plan check in `docs/runbooks/aws-account-baseline.md`, since the plan is read against it,
and the one question under [Questions for the PM](#questions-for-the-pm).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `dev-gives-up-11-dollars` | Built; `ac6` waits for the operator | The node's own command passes, below |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, dev's $239 and $229, and the $400 | PASS | `pytest test_settings_environments.py`. Failed first, with the $11 at $0 and the old split: 4 failed, at `250.0`, `0.0 == 11.0` and `240.0` twice. With the $11 beside the old split, the $400 test failed at `411`, over the committed and the built-in profiles. Now 38 passed |
| ac2, the $11 covers the worst case | PASS | ADR-0021's table: $7.22 in prod + $3.61 in dev = **$10.83**, and $11 leaves $0.17. `test_what_is_kept_aside_covers_the_most_web_cuts_can_pass_both_months_by` holds it. With $10.50 instead, it fails |
| ac3, everything else unchanged | PASS | No line of `budget.py`, `WEB_CUT_CAPS`, `DAILY_BUDGET_BACKSTOP_USD`, prod's figures or the $0.75 changed. `test_budget.py` and the web cut tests have no change. The tests that did change are listed below, and each stated dev's month or the AWS alarm |
| ac4, no old figure stated as today's | PASS | The search and both lists are [below](#where-the-old-figures-were) |
| ac5, the alarm and the plan check | PASS | `terraform test` in the module: with the old figures 2 of 4 failed, now 4 passed. The organization root: 2 passed. The plan check: 38 tests pass, and [a dry run on made-up plans](#the-plan-check-on-made-up-plans) |
| ac6, the plan read, the read-back and the Console | NOT RUN | The operator's, after the merge. [The steps](#operator-follow-ups) |
| Node: Dev's $239 month checks pass | PASS | `pytest test_settings_environments.py test_month_spending.py` → 54 passed |

### The plan check on made-up plans

* **By test,** on plans written by hand: 1 accepted, and 31 changed copies refused, each for its own reason. New ones: the
  account's budget created or updated, prod's hosting updated, an import, a second copy of the budget destroyed, an output
  changed, tags changed, other recipients than today, and a plan that failed part of the way.
* **On two plans Terraform made itself.** `terraform test -json -verbose`, offline with a mock provider and an invented address,
  applied the old module and planned the new one. The check said `PLAN OK`. With the account's budget changed too it said
  `PLAN NOT OK: other changes: aws_budgets_budget.account_monthly update`.
* **The plan and apply blocks were run in zsh** with stand-ins for `terraform` and `date`. A good plan prints the two lines
  the runbook names, one with more changes names each, and both blocks stop on a Wednesday in Chicago.
* **Eight rules of the check were broken one at a time,** and the figures three times. Each break failed the test for it.

### Closing checks

| Check | Result |
|---|---|
| Affected set, once: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit at 88%** of 21,107 tests, with no test failed, on a Mac busy with other sessions. It had chosen 655 of 986 test files. Its slow tests were not reached |
| Nearest files by name, after that: `tests/architecture`, `tests/infrastructure`, `test_budget.py`, `test_settings.py`, `test_factory.py`, `test_prod_routes_hold.py`, `test_stamp_build.py` | 962 passed |
| Smoke files changed, by name: `test_cli_smoke.py`, `test_usage_smoke.py` | 25 passed |
| Every test outside `tests/smoke` that names a changed document | 412 passed |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | clean; 0 errors; 24 contracts kept |
| `check_thin_handlers.py`, `check_command_blocks.py`, `check_links.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | all pass |
| `terraform fmt -check`, `validate`, `test`, `tflint` on the module and the root | clean, offline |

**Left to the pull request's CI, which must be green before the merge:** `tests/smoke` beyond the two files above, the CLI's
`bucket_mode` tests, the last 12% of the affected set and all of its slow tests, the 269 files reached only through the root
`conftest.py`, and `scripts/terraform_checks.sh` as a whole.

## Where the old figures were

Searched on 2026-12-28 with `git grep` over every tracked file, outside `plan_specs/` and `docs/session-reports/`, for $250, $240,
$350, $315, $262.50, `250.0`, `240.0`, `350.0` and `262.5`, for those numbers near a word for money, and for what is worked out
from them ($7.74, $136, $180, $216).

**Changed:**

* **Settings and code:** `application/settings.py` (the two constants' texts, dev's $239, the built-in $229, the new constant),
  `cut_jobs/spending.py` (two docstrings), `commands/usage.py` (`--help` now says the last $11 belongs to no part).
* **Config:** `config/profiles/dev.toml` (the value and its comments), `prod.toml` (a comment), `config/model_routing.dev.yaml` (a
  comment). `.env.example` names only the day's $28 and $7, so it did not change.
* **Terraform:** `modules/model_spend_budget` (`main.tf`, `README.md`, the test), the comment in `bootstrap/organization/budgets.tf`,
  `infrastructure/README.md`.
* **Process:** `branching-and-environments.md`: the environments table, the split and its table, the alarm's table, the Console's
  limit, and the accrual example, now $7.39 on 1 October, $129.77 on 17 September and $229 on the last day.
* **Runbooks:** `aws-account-baseline.md` (the budget, the merge check, the plan, its check, the apply, the read-back),
  `claude-api-provider.md` (the Console's $229 and each step up to $339), `cut-worker.md` (dev's $229, then $229 to $239; prod's
  $239 to $269).
* **Guide:** `evidence-search-accounts.md`, one sentence.
* **Decision records, dated lines only:** ADR-0021 has two, one under the $400 paragraph and one under the caps' last amendment,
  because both read as today's. ADR-0023 has one.

**Existing tests changed,** each where it states dev's month or the AWS alarm:

| Test file | What changed |
|---|---|
| `test_settings_environments.py` | $239, $229 three times, and the $11 in the $400 sum. One docstring said dev's month was $90 |
| `test_month_spending.py`, `test_config_command.py`, `test_version.py` | $229, once each |
| `test_usage_command.py` | $229 in the report. The warning's edges are 75% and 90% of $229: $171.75 and $206.10 |
| `tests/smoke/test_cli_smoke.py`, `test_usage_smoke.py` | $229, and $129.7667 accrued by day 17 of 30 |
| `model_spend_budget.tftest.hcl` | $339 and its four notices |
| `tests/docs/test_model_spend_budget_plan_check.py` | The one change instead of the last apply's three |

**Left as they are:**

| Where | Why |
|---|---|
| ADR-0021 and ADR-0023, their old text | History. The dated line follows it |
| `aws-account-baseline.md`, "from $350 to $339" | It names the change |
| The plan check's test, $350 and its notices | The budget before the change, and the old figures it refuses |
| `CHANGELOG.md`, earlier specs and session reports | Dated records |
| The spec of `v1-e42-t14`, still open | Another task's spec. See the question below |
| Other 240s, 250s and 350s | Milliseconds, seconds, an IP address, page sizes, document counts and micro-dollars |

## Files changed

* **`debate_core.application`, `debate_cli`, `config/`:** the figures, the new constant, their texts and one sentence of help.
* **`infrastructure/`:** the alarm's limit and notices, its test, and the words around it.
* **`docs/`:** the process document, three runbooks, one guide and two ADRs.
* **Tests:** the table above.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 1 function, and 14 cases of the plan check | 9 cases of the plan check | under 1 |

The removed cases held the account's and hosting budgets to the figures of the last apply. This plan does not change them,
so any change to them is now refused whatever its figure. The Terraform tests still hold their $400 and $25.

## Deviations from the spec

None. Two choices go a little past its words:

1. **ADR-0021 has two dated lines, not one,** for the reason above.
2. **The plan and apply blocks now read the day in Chicago.** They used the Mac's own time zone.

## Decisions and assumptions

* **The check compares the budget before and after.** It refuses a change to anything but the limit and the notices, and
  notices that would go to other addresses than today's. That also stops an edited tfvars from moving them.
* **Both the help and the process document say what the $11 is,** because `usage --month` shows shares that add up to $389
  beside a total against $400.
* **The Console's organization limit is taken to be $240 today,** from the runbook's record that dev's web key and its limits
  are not made yet. The steps say what to do if the page shows something else.

## Questions for the PM

1. **Should `v1-e42-t14`'s spec get the new Console figures?** It is still open, and it says "today's $240" and that the Console
   "never goes above $350". **I recommend yes, in your next batch:** $229 and $339. The runbook its operator follows is already
   right, so nothing waits for it.

## Operator follow-ups

**After the merge, never on a Wednesday.** The plan and the apply are one day's work. The blocks refuse a Wednesday in Chicago.

### 1. The plan, for the PM to read

**Set up the worktree, then sign in.** Use one terminal for all of part 1 and part 2.

**Operator command** (expected runtime ~1 min)
Where: a new terminal on your Mac
```bash
MAIN="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence"
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/model-spend-budget-apply"
git -C "$MAIN" fetch origin
test -d "$WT" || git -C "$MAIN" worktree add --detach "$WT" origin/dev
cd "$WT" && git switch --detach origin/dev
grep -Eq 'monthly_limit_usd += +339$' infrastructure/modules/model_spend_budget/main.tf && echo "ok: the 339 USD model budget is merged" || echo "STOP: origin/dev has no v1-e05-t28"
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text | cut -d/ -f2
```
Success looks like `ok: the 339 USD model budget is merged`, then a name starting `AWSReservedSSO_DebateBreakGlassAdmin`.

**Plan, and check the plan.** It changes nothing. It copies the settings file from the main checkout, saves the plan's text to
`/tmp/model-spend-budget-plan.txt`, and runs the runbook's own check on it.

**Operator command** (expected runtime ~2 min)
Where: the same terminal
```bash
cd "$WT"
ORG=infrastructure/bootstrap/organization
PLAN_TXT=/tmp/model-spend-budget-plan.txt
PLAN_JSON=/tmp/model-spend-budget-plan.json
rm -f "$PLAN_TXT" "$PLAN_JSON" "$ORG/model-spend-budget.tfplan"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  echo "STOP: it is Wednesday in Chicago, the cloud run's day; plan on another day"
elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then
  echo "STOP: a Terraform override is set in this shell"
elif ! grep -q '^model_budget_notification_emails' "$MAIN/$ORG/terraform.tfvars"; then
  echo "STOP: the main checkout's terraform.tfvars is missing or has no model_budget_notification_emails"
else
  cp "$MAIN/$ORG/terraform.tfvars" "$ORG/terraform.tfvars"
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" init -input=false -no-color | tail -1
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" plan -input=false -no-color -out=model-spend-budget.tfplan > "$PLAN_TXT" 2>&1
  grep -E '^Plan:|^Changes to Outputs:|^Error|must be replaced|will be destroyed' "$PLAN_TXT"
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" show -json model-spend-budget.tfplan > "$PLAN_JSON"
  sed -n "/<<'MODELBUDGETPLAN'$/,/^MODELBUDGETPLAN$/p" docs/runbooks/aws-account-baseline.md | sed '1d;$d' | python3 -I - "$PLAN_JSON"
fi
```
Success looks like `Plan: 0 to add, 1 to change, 0 to destroy.` and one line that starts `PLAN OK: one change, the model budget
updated in place, 339 USD a month` and ends `permission set or assignment changes: 0`.

**Stop here.** Send the PM those two lines and `/tmp/model-spend-budget-plan.txt`. That file holds your email address, so it goes to
the PM and nowhere else. At `PLAN NOT OK`, a `STOP` or no `Plan:` line, send what it printed and do not apply.

### 2. The apply and the read-back, the same day, after the PM's word

**Operator command** (expected runtime ~1 min)
Where: the same terminal
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  echo "STOP: it is Wednesday in Chicago, the cloud run's day; apply on another day"
elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then
  echo "STOP: a Terraform override is set in this shell"
else
  AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization apply -input=false -no-color model-spend-budget.tfplan | tail -3
fi
```
Success looks like `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` At `Saved plan is stale`, go back to the plan.

**The read-back.** It prints limits and notices only, no spend and no account id, so its output may be pasted back.

**Operator command** (expected runtime under a minute)
Where: the same terminal
```bash
ACCOUNT_ID=$(aws sts get-caller-identity --profile debate-admin --query Account --output text)
aws budgets describe-budgets --no-cli-pager --profile debate-admin --account-id "$ACCOUNT_ID" --query 'Budgets[?starts_with(BudgetName, `debate-`)].[BudgetName, BudgetLimit.Amount]' --output text | sort
aws budgets describe-notifications-for-budget --no-cli-pager --profile debate-admin --account-id "$ACCOUNT_ID" --budget-name debate-shared-bedrock-monthly --query 'Notifications[].[NotificationType, ComparisonOperator, Threshold, ThresholdType]' --output text | sort
unset ACCOUNT_ID
```
Success looks like six budgets, `debate-shared-bedrock-monthly` at `339.0` and the other five as they were (`400.0`, `25.0` twice,
`10.0` twice). Then four notices: `ACTUAL` at `254.25`, `305.1` and `339.0`, and `FORECASTED` at `339.0`.

### 3. The Claude Console's two limits, in the same week

Both go down by $11, the workspace first. No key changes. Write no workspace id in a chat or a file.

1. Open [API keys](https://platform.claude.com/keys/api-keys). Find the key your command line uses in dev and read which
   workspace it belongs to, perhaps the Default Workspace.
2. Open [Spend limits](https://platform.claude.com/spending/spend-limits). Under **Workspace limits**, choose **that** workspace,
   then **Set limit**: **from $240 to $229**. *It shows* $229 beside it. If it had no limit of its own, set $229 all the same.
   If the page refuses, go on to step 3, which then holds it alone, and tell the PM.
3. **The organization's limit changes too.** On the same page, **Adjust limit**: **from $240 to $229**. *It shows* $229.
   If it says **$250** there, dev's web cuts already have their workspace: set **$239** instead. At any other figure, stop and
   tell the PM.
4. Tell the PM the two figures the page now shows, and nothing about what was spent.

### 4. The next dev build on your Mac

**Until you install it, your Mac keeps the old split,** because an installed build keeps the profile it was built with:

* It holds dev's command line to **$240** a month, and to $240 x day / days in the month so far. The $28 day is the same.
* It warns at $180 and $216, not at $171.75 and $206.10. `usage --month` shows dev's share as $240, and its total against
  $400 is right.
* Once the Console is lowered, Claude API calls stop at $229 there, whatever the build says. Bedrock calls do not.
* `uv run` in an up-to-date checkout has the new figures at once. The stable build's limits are prod's and do not change, but
  its `usage --month` shows dev at $240 until the next stable release.

**Operator command** (expected runtime ~2 min)
Where: the same terminal, once the merge's pre-release is published
```bash
cd "$WT"
TAG="$(gh release list --repo charlesclark2/debate-intelligence --limit 1 --json tagName --jq '.[0].tagName')"
git fetch origin tag "$TAG" --no-tags
if git show "${TAG}:config/profiles/dev.toml" | grep -q '^budget_usd_monthly = 229.0$'; then
  scripts/install_channel.sh "$TAG" 2>&1 | tail -3
  cd ~ && COLUMNS=220 debate-research config show | grep 'models.budget_usd_monthly'
else
  echo "STOP: the newest build, ${TAG}, does not have dev's 229 USD month; wait for the next one"
fi
```
Success looks like `Installed debate-research <version> from <tag> at <path>.` and a row with `229.0`.

## Follow-up work

* **The runbook's cost allocation tags section still reads the day in the Mac's own time zone.** Its plan block refuses a
  Wednesday the old way (`date +%A`). It matters only when the Mac is outside Chicago's zone.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, partial. `ac1` to `ac5` pass, and `ac6` is the operator's: the plan, the apply with its read-back, and the Console's limits. The Goal stays `InProgress` until then.

- **The split is right.** $239 + $100 + $50 + $11 is $400, and the $11 covers the worst case of $10.83. Where an ADR still names the old figures, a dated line beside them gives the new ones.
- **Checked by the PM, joined with dev at b54fe13.** 1,541 tests passed: the settings, spending, usage and config tests, the two changed smoke files, and all the document, spec, architecture and infrastructure tests. The PM did not run the rest of the suite. The pull request's `ci` covers it and must be green before the merge.
- **Seven faults planted by the PM.** Six were caught by these tests: dev's old ceiling, too little kept aside, the old profile limit, and a plan check that lets through another change, another address or another field. The seventh, the module's limit put back to $350, is not seen by pytest. The module's own Terraform test asserts $339 and runs in `ci`; the PM has no Terraform and read that test without running it.
- **The question: yes.** `v1-e42-t14`'s spec gets $229 and $339 in the next PM batch.
- **The follow-up is accepted.** The cost allocation tags section's Wednesday check moves to Chicago time in a later batch.
- **After the merge:** the PM reads the plan before the apply. Both happen on one day, never a Wednesday.
