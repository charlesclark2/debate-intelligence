# Session report: v1-e05-t21-the-model-budget-is-100-dollars-a-month-in-each-profile

| | |
|---|---|
| Task | `v1-e05-t21-the-model-budget-is-100-dollars-a-month-in-each-profile` — The model budget is $100 a month in each profile, and the account alarm watches $200 |
| Spec | [`plan_specs/v1/e05-model-router/t21-the-model-budget-is-100-dollars-a-month-in-each-profile.yaml`](../../plan_specs/v1/e05-model-router/t21-the-model-budget-is-100-dollars-a-month-in-each-profile.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t21-the-model-budget-is-100-dollars-a-month-in-each-profile` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The coach's decision of 2026-12-03 is in the code, the configuration, the module and the documents.
`MONTHLY_MODEL_BUDGET_CEILING_USD` is 100.0, documented as the ceiling in each profile. Dev and prod
both hold `budget_usd_monthly = 100.0`, in the committed and the built-in profiles. Prod's
`budget_usd_daily` is 3.0 and dev's stays 2.0. `modules/model_spend_budget` holds $200, with actual
notices at $100, $160 and $200 and a forecast notice at $200. The runbook's plan check now passes
only that shape. The usage log's refusal logic is unchanged; only the numbers moved. Every changed
test was shown failing against the old values first, and the module's `terraform test` passes.
**The Goal stays `InProgress`.** ac2's last part, the operator's org-root plan read by the PM, can
only happen after the merge, so this merges with `scripts/task pr --partial`. Look first at
**Old figures found**, then at **Deviations** (two test files outside the listed packages).

## Old figures found

Grepped before editing: `50.0`, `$50`, `1.50`/`1.5` near a budget, `$80`, `$100`, `100 a month`,
`100 USD`, `fifty`, `budget_usd`, `MONTHLY_MODEL_BUDGET` across `packages`, `config`,
`infrastructure`, `docs/process`, `docs/runbooks` and `tests`, then the whole repository except
`docs/session-reports/` and `plan_specs/`.

**Changed** (each a statement of the coach's figures):

| Where | What it said | What it says now |
|---|---|---|
| `packages/debate_core/src/debate_core/application/settings.py` | `MONTHLY_MODEL_BUDGET_CEILING_USD = 50.0`, "across dev and prod"; built-in prod `budget_usd_daily` 1.5; the `budget_usd_daily` field's description ("prod's $1.50, the coach's $50") | 100.0, "in each profile", the account's total two profiles' worth; built-in prod 3.0; "prod's $3, the coach's $100" |
| `config/profiles/dev.toml` | `budget_usd_monthly = 50.0` and its comment; the daily comment's "above prod's $1.50 on purpose" | 100.0; the daily comment says dev's $2 is now below prod's $3 |
| `config/profiles/prod.toml` | `budget_usd_daily = 1.5`, `budget_usd_monthly = 50.0` and their comments | 3.0 and 100.0 |
| `config/model_routing.prod.yaml` | header: "$50 a month" | "$100 a month" |
| `infrastructure/modules/model_spend_budget/main.tf` | limit 100; notices 50, 80, 100 actual and 100 forecast; header comment | 200; 100, 160, 200 and 200; comment rewritten |
| `infrastructure/modules/model_spend_budget/README.md` | Limit and Notices rows | rewritten for $200 |
| `infrastructure/modules/model_spend_budget/tests/model_spend_budget.tftest.hcl` | limit 100, the four notices, header | 200, the new notices; the run renamed `one_budget_of_200_usd_a_month` |
| `infrastructure/README.md` | the module's row: $100, notices at $50, $80, $100 / $100 | $200, notices at $100, $160, $200 / $200 |
| `docs/process/branching-and-environments.md` | the Model spend table row and the "Model spend" paragraph | $2 / $100 dev, $3 / $100 prod; paragraph rewritten |
| `docs/runbooks/aws-account-baseline.md`, "The model spend budget" | intro ($100, $50 per profile, notices); the plan check's `notices` list, `limit != 100.0` and its `PLAN OK` line; the first reading's success text | $200 and the new notices throughout |
| `packages/debate_core/tests/application/test_settings_environments.py` | ceiling 50.0, profiles 1.5 / 50.0, built-in 1.5 | 100.0, 3.0 / 100.0, plus the built-in months and a rule test (below) |
| `packages/debate_core/tests/application/test_settings.py` | committed profiles (2.0, 1.5), (50.0, 50.0) | (2.0, 3.0), (100.0, 100.0) |
| `packages/debate_cli/tests/test_config_command.py`, `test_version.py` | `config show` from the checkout and from an installed build: prod 1.5, month 50.0 | 3.0, 100.0 |
| `packages/debate_cli/tests/test_usage_command.py` | `with_limits`, "the bundled prod values: $1.50 a day and $50 a month", and the limits it shows | $3 and $100 |
| `tests/smoke/test_cli_smoke.py` | the installed build's dev/prod budgets | (2.0, 3.0), (100.0, 100.0) |
| `tests/docs/test_model_spend_budget_plan_check.py` | the synthetic plan's limit and notices, the `PLAN OK` line, the refusal reasons | $200 and the new notices; two refusals added (below) |

**Left as they are**, each with the reason:

* `packages/debate_core/tests/application/test_budget.py`: `BudgetLimits(per_month_usd=50.0)` and
  its comments ("$49.9999 spent ... over $50"). These are amounts the guard's own tests choose for
  the boundary. They do not state the profile. Changing them would touch the refusal logic's tests
  for no reason, and the PM forbade anything beyond the numbers there.
* `packages/debate_cli/tests/test_usage_command.py`, `test_the_router_s_budget_guard_is_built_with_the_monthly_limit`:
  sets 50.0 on a copy to show the limit reaches `BudgetLimits`. Any number does.
* `packages/debate_cli/tests/test_config_command.py`, the synthetic `prod.toml` with
  `budget_usd_daily = 1.5` (and its comment, "this test's prod.toml"): a profile written to
  `tmp_path` so dev and prod differ. It is not the committed one.
* `tests/smoke/test_live_canary.py` (`<= DEV_DAILY_BUDGET_CAP_USD`) and `tests/scripts/test_stamp_build.py`
  (not None): no figure.
* `docs/runbooks/landscape-model-evaluation-record.md`: "$1.50 with a repair" is a call's cost.
* `docs/runbooks/bedrock-access.md`: names the limits, no figures.
* `infrastructure/bootstrap/organization`'s `monthly_budget_usd`: the per-environment account
  budgets, not model spend.
* `ROADMAP.md` (t16's title): generated, refreshed on dev.
* Session reports, the cancelled `v1-e05-t14`'s spec and the t15/t16 specs: history.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-model-budget-is-100-dollars-a-month` (Model budget at $100 a profile) | Done | Tests first (commit `701b130`, red), then the change (`877f409`), then a docstring wrap for ruff (`4550c68`). Its criterion passes. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| Node: "Model budget at $100 a profile tests pass" | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/application/test_settings_environments.py` → `40 passed in 2.35s` |
| ac1: both committed profiles hold $100 a month and prod $3.00 a day, the constant is 100.0, and no committed profile passes it, by tests shown failing first | PASS | **Red** (tests at `701b130`, old values): `pytest -n 4 test_settings_environments.py test_settings.py test_config_command.py test_version.py test_usage_command.py tests/docs/test_model_spend_budget_plan_check.py` → `14 failed, 189 passed`, every failure an assertion on a value (`50.0 == 100.0`, `1.5 == 3.0`, `(2.0, 1.5) == (2.0, 3.0)`, the plan check's limit and notices). `tests/smoke/test_cli_smoke.py::test_dev_and_prod_get_their_own_data_directory_routing_file_and_budget` → `1 failed` (`(2.0, 1.5) == (2.0, 3.0)`). **Green** (`877f409`): the same files plus that smoke test → `204 passed in 4.81s`. **Still refuses a profile above the constant**, by planted breaks restored with `git checkout HEAD --` (below). |
| ac2: the model spend budget's Terraform holds $200 with notices at $100, $160 and $200 actual and $200 forecast, its module test passes, and the operator's org-root plan, read by the PM, changes that budget alone, in place, before its apply (operator) | **NOT RUN** (the Terraform and its test: PASS) | `main.tf` holds `monthly_limit_usd = 200`, `actual_notices_usd = [100, 160, 200]`, `forecast_notice_usd = 200`. **Red** (old `main.tf`, new test): `terraform test` → `one_budget_of_200_usd_a_month... fail`, `four_notices_in_dollars... fail`, `Failure! 2 passed, 2 failed.` **Green**: `Success! 4 passed, 0 failed.` (Terraform 1.16.3, `init -backend=false` with its own `TF_DATA_DIR`). `terraform fmt -check`, `validate` on the module and on `bootstrap/organization`, and `tflint` on the module: clean. **The plan and the PM's read are the operator's, after the merge** (Operator follow-ups). A session cannot run them. |

**Planted breaks**, each run against `-k "above_the_coach_s_ceiling or rounded_down"` in
`test_settings_environments.py`, then restored (4 passed after):

| Plant | Caught by |
|---|---|
| `prod.toml` `budget_usd_monthly = 100.5` | `test_no_committed_or_built_in_budget_is_above_the_coach_s_ceiling[prod]` |
| `dev.toml` `budget_usd_monthly = 150.0` | `test_no_committed_or_built_in_budget_is_above_the_coach_s_ceiling[dev]` |
| built-in prod `budget_usd_monthly = 120.0` (settings.py) | the same `[prod]`, and `test_prod_s_day_is_its_month_over_thirty_days_rounded_down_to_the_half_dollar[built in]` |
| `prod.toml` `budget_usd_daily = 3.5` | `test_prod_s_day_is_..._rounded_down_to_the_half_dollar[committed]` |

The rule test passed at red, as it should: $1.50 from $50 follows the same rule. It was added so that a
day out of step with its month fails even when someone updates the pins together. Plants 3 and 4 show
it failing.

**Before the report**:

* `uv run scripts/affected_tests.py` → **796 test files, the whole selection**: "The root
  conftest.py imports debate_core.application.settings ..., which changed." That is over two
  minutes, so under agreement 10 it is the pull request's `ci` check, with no hand-off. Run instead,
  within the bound: the tests that read the committed or built-in budgets (`grep -lE
  'BUILTIN_PROFILES|MONTHLY_MODEL|budget_usd_monthly|DEV_DAILY_BUDGET|per_month_usd'`: 10 files),
  `tests/docs`, `tests/infrastructure`, the always-run list (`tests/architecture`, `tests/specs`,
  `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`) and
  `tests/smoke/test_usage_smoke.py`, with CI's markers → `1113 passed in 35.10s`.
* **Not run: the whole `packages/debate_core/tests/application/` directory** (the directory of the
  module under change). It was stopped at its 115-second limit twice, at 65% with no failure, while
  the machine's load was 30 to 42. Splitting it into halves was refused by the session's permission
  classifier as running a large selection in parts, which agreement 10 forbids. The PR's `ci` runs it.
* `uv run --frozen ruff format --check .` → `2200 files already formatted`; `ruff check .` → `All
  checks passed!`; `uv run --frozen pyright` (whole project) → `0 errors, 0 warnings`; `lint-imports`
  → `Contracts: 20 kept, 0 broken.`; `check_thin_handlers.py` → OK; `docs_index.py
  --check-descriptions` → OK; `check_links.py` → `OK: 4107 relative links`;
  `check_command_blocks.py --base origin/dev` → OK; `uv run scripts/validate_specs.py` → `OK: 694
  files, 41 epics, 631 tasks, 22 releases` (run again after this report, below).

## Files changed

* `packages/debate_core/src/debate_core/application/settings.py`: the constant, its docstring, the
  built-in prod day, the daily field's description.
* `config/profiles/dev.toml`, `config/profiles/prod.toml`, `config/model_routing.prod.yaml`: the
  committed figures and their comments.
* `infrastructure/modules/model_spend_budget/` (`main.tf`, `README.md`, the `.tftest.hcl`) and
  `infrastructure/README.md`: $200 and its notices.
* `docs/process/branching-and-environments.md`, `docs/runbooks/aws-account-baseline.md`: the
  figures, and the runbook's plan check.
* Tests: `packages/debate_core/tests/application/test_settings_environments.py`, `test_settings.py`;
  `packages/debate_cli/tests/test_config_command.py`, `test_version.py`, `test_usage_command.py`;
  `tests/smoke/test_cli_smoke.py`; `tests/docs/test_model_spend_budget_plan_check.py`.

## Deviations from the spec

1. **Two test files outside `constraints.packages`.** `tests/smoke/test_cli_smoke.py` pins the
   installed build's dev and prod budgets at the old values, and failed red. `tests/docs/test_model_spend_budget_plan_check.py`
   runs the runbook's plan check (`docs/runbooks/`, in scope), so it changes when that check
   changes. Neither directory is in the list (`tests/infrastructure` is), and both had to change or
   the pull request would be red. Only figures and their comments changed in them, plus two
   refusal cases in the plan-check test.
2. **The affected set was not run** because it is the whole selection (above). That follows
   agreement 10, and the pull request's `ci` runs it.

## Decisions and assumptions

1. **The plan check refuses the old budget by name.** Two cases were added to its refusal table: "the
   old $100 limit" (`the limit is 100, not 200`) and "the old notices at $50, $80 and $100". A plan
   made from a stale worktree is then stopped with its reason. The "$80 notice at $90" and "forecast
   at $80" cases became "$160 notice at $150" and "forecast at $160", so they still move one notice
   off the expected list.
2. **A rule test for prod's day**, `daily == floor(monthly / 30 * 2) / 2`, for the committed and the
   built-in profile, beside the hand-written 3.0 pins (working agreement 6: the pins are hand-written;
   the rule test says why 3.0).
3. **Dev's daily comment changed meaning.** It said dev's $2 was "above prod's $1.50 on purpose".
   With prod at $3 that is no longer true. It now says dev's $2 is below prod's $3 since this task,
   and still points to the cap. The environments doc drops "on purpose" for the same reason.
4. **The module's comment keeps one line of history** ($100 with notices at $50, $80, $100 from t16
   until t21), so the next reader of an old notice email knows why it was at $50.
5. **No `docs/runbooks` change beyond the figures.** The apply sequence is unchanged; the follow-ups
   below copy it, with one added check line (decision 6).
6. **The follow-ups' every-time block adds one line** that checks the worktree's `main.tf` holds
   `monthly_limit_usd   = 200`. Without it, a worktree at a stale `origin/dev` would pass the
   runbook's own check (which only asks whether t16 is merged), and its plan would show no change.

## Operator follow-ups

### After the merge (ac2): the org-root plan, the PM's read, then the apply

These are copied from `docs/runbooks/aws-account-baseline.md`, "Applying a change to the budget",
plus one check line for this task. **Never on a Wednesday**, the cloud run's day: the plan and
apply blocks refuse to start on one. Run them from a detached worktree at `origin/dev`, never in the
main checkout. The `model-spend-budget-apply` worktree from `v1-e05-t16` serves, if it is still there.
**Never run `terraform plan` or `apply` from this session's worktree.** The order is: variables,
worktree, sign-in, tfvars, plan, plan check, **the PM's read**, apply. The budget's reading comes
the next day.

**Shell variables**, used by every block below. `COACH_EMAIL` is where the budget's notices go.
Replace the placeholder in your own shell only; it is never written to the repository.

```bash
MAIN="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence"
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/model-spend-budget-apply"
COACH_EMAIL='the-coach@example.org'
```

**Once, if the worktree is missing.** It is created detached, without switching the main checkout's branch.

```bash
git -C "$MAIN" fetch origin
test -d "$WT" || git -C "$MAIN" worktree add --detach "$WT" origin/dev
```

**The worktree at `origin/dev`, with this task merged.** The last line is the one this task adds.

```bash
cd "$WT" || echo "STOP: the worktree is missing: $WT"
git fetch origin
git switch --detach origin/dev
test -f infrastructure/modules/model_spend_budget/main.tf && echo "ok: $(pwd) at origin/dev $(git rev-parse --short HEAD), model_spend_budget merged" || echo "NOT MERGED: origin/dev has no v1-e05-t16"
git status --porcelain | grep -v 'terraform.tfvars' | head -3
grep -q 'monthly_limit_usd   = 200' infrastructure/modules/model_spend_budget/main.tf && echo "ok: v1-e05-t21 merged, the budget is 200" || echo "NOT MERGED: origin/dev has no v1-e05-t21"
```

Success looks like the `ok: ... model_spend_budget merged` line, nothing from `git status`, and
`ok: v1-e05-t21 merged, the budget is 200`. If either line says `NOT MERGED`, stop and wait.

**Sign in, and confirm the identity the plan runs as.** This root holds the permission sets, so it
is planned and applied as `debate-admin`. The block prints the role's name, not its account.
Expected runtime about 1 minute. Where: `$WT`.

```bash
cd "$WT"
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text | cut -d/ -f2
```

Success looks like a name starting `AWSReservedSSO_DebateBreakGlassAdmin`.

**The tfvars.** This copies the main checkout's gitignored `terraform.tfvars` into the worktree,
after backing it up. It is idempotent: after t16 it finds nothing to delete and nothing to add. It
prints counts, never the addresses. Expected runtime under a minute. Where: `$WT`.

```bash
cd "$WT"
TFVARS="$MAIN/infrastructure/bootstrap/organization/terraform.tfvars"
if ! test -f "$TFVARS"; then
  echo "STOP: no terraform.tfvars in the main checkout's organization root: $TFVARS"
elif [ -z "$COACH_EMAIL" ] || [ "$COACH_EMAIL" = 'the-coach@example.org' ]; then
  echo "STOP: set COACH_EMAIL to the address the budget's notices go to"
else
  mkdir -p ~/aws-backups/debate-terraform-state
  cp "$TFVARS" ~/aws-backups/debate-terraform-state/organization-tfvars-$(date +%Y%m%d-%H%M%S)
  sed -i '' '/^[[:space:]]*bedrock_monthly_budget_usd[[:space:]]*=/d' "$TFVARS"
  grep -q '^model_budget_notification_emails' "$TFVARS" || printf 'model_budget_notification_emails = ["%s"]\n' "$COACH_EMAIL" >> "$TFVARS"
  cp "$TFVARS" infrastructure/bootstrap/organization/terraform.tfvars
  echo "bedrock_monthly_budget_usd lines: $(grep -c 'bedrock_monthly_budget_usd' infrastructure/bootstrap/organization/terraform.tfvars)"
  echo "model_budget_notification_emails lines: $(grep -c '^model_budget_notification_emails' infrastructure/bootstrap/organization/terraform.tfvars)"
fi
```

Success looks like `bedrock_monthly_budget_usd lines: 0` and `model_budget_notification_emails
lines: 1`, and no `STOP` line.

**The plan**, saved to a file, so the apply applies exactly what the PM read. It refuses a Wednesday,
a Terraform override in the shell, and a tfvars that is not ready. Expected runtime about 2 minutes.
Where: `$WT`.

```bash
cd "$WT"
ORG=infrastructure/bootstrap/organization
PLAN_TXT=/tmp/model-spend-budget-plan.txt
rm -f "$PLAN_TXT"
if [ "$(date +%A)" = "Wednesday" ]; then
  echo "STOP: it is Wednesday, the cloud run's day; plan on another day"
elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then
  echo "STOP: a Terraform override is set in this shell"
elif grep -q 'bedrock_monthly_budget_usd' "$ORG/terraform.tfvars"; then
  echo "STOP: terraform.tfvars still sets bedrock_monthly_budget_usd; run the tfvars block again"
elif ! grep -q '^model_budget_notification_emails' "$ORG/terraform.tfvars"; then
  echo "STOP: terraform.tfvars has no model_budget_notification_emails; run the tfvars block again"
else
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" init -input=false -no-color | tail -1
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" plan -input=false -no-color -out=model-spend-budget.tfplan > "$PLAN_TXT" 2>&1
  tail -3 "$PLAN_TXT"
fi
grep -E '^Plan:|must be replaced|will be destroyed' "$PLAN_TXT"
grep -E '^  # ' "$PLAN_TXT" | grep -v -e '^  # module\.model_spend_budget\.aws_budgets_budget\.model_spend will be updated in-place$' -e '^  # (moved from aws_budgets_budget\.bedrock_monthly)$'
echo "permission set or assignment change lines: $(grep -E '^  # ' "$PLAN_TXT" | grep -c 'aws_ssoadmin_')"
```

**What to read, and what stops you.** The first `grep` must print exactly `Plan: 0 to add, 1 to
change, 0 to destroy.`, with no `must be replaced` or `will be destroyed` line. The second must print
nothing, and the count must read `permission set or assignment change lines: 0`. Anything else stops
you: send `/tmp/model-spend-budget-plan.txt` to the PM and do not apply. That includes changes other
tasks merged into this root but never applied; they are the PM's call, not this apply's. The plan
text holds the coach's address, so it stays on your Mac.

**The plan check.** It prints `PLAN OK` only for the budget updated in place at $200 with the four
new notices and the counted filter, and no other change. Expected runtime about 1 minute. Where: `$WT`.

```bash
cd "$WT"
AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization show -json model-spend-budget.tfplan > /tmp/model-spend-budget-plan.json
python3 -I - /tmp/model-spend-budget-plan.json <<'MODELBUDGETPLAN'
import json, sys
plan = json.load(open(sys.argv[1]))
address = "module.model_spend_budget.aws_budgets_budget.model_spend"
moved_from = "aws_budgets_budget.bedrock_monthly"
services = [
    "Amazon Bedrock",
    "Claude Haiku 4.5 (Amazon Bedrock Edition)",
    "Claude Sonnet 4.6 (Amazon Bedrock Edition)",
    "Cohere Rerank v3.5 (Amazon Bedrock Edition)",
]
usage_types = [
    "USE1-MP:USE1_InputTokenCount-Units",
    "USE1-MP:USE1_OutputTokenCount-Units",
    "USE1-MP:USE1_search_units-Units",
    "USE1-TitanEmbeddingV2-Text-input-tokens",
]
notices = sorted([("ACTUAL", 100.0), ("ACTUAL", 160.0), ("ACTUAL", 200.0), ("FORECASTED", 200.0)])
changes = [c for c in plan.get("resource_changes", []) if c["change"]["actions"] not in (["no-op"], ["read"])]
grants = sum(1 for c in changes if c["type"].startswith("aws_ssoadmin_"))
problems = []
others = sorted(c["address"] + " " + "/".join(c["change"]["actions"]) for c in changes if c["address"] != address)
if others:
    problems.append("other changes: " + ", ".join(others))
budget = [c for c in changes if c["address"] == address]
recipients = set()
if len(budget) != 1:
    problems.append("the budget is changed %d times, not once" % len(budget))
else:
    change = budget[0]
    actions = change["change"]["actions"]
    if actions != ["update"]:
        problems.append("the budget is " + "/".join(actions) + ", not updated in place")
    if change.get("previous_address") not in (None, moved_from):
        problems.append("the budget moves from " + str(change.get("previous_address")))
    after = change["change"].get("after") or {}
    if after.get("name") != "debate-shared-bedrock-monthly":
        problems.append("the budget is named " + str(after.get("name")))
    if (after.get("budget_type"), after.get("time_unit"), after.get("limit_unit")) != ("COST", "MONTHLY", "USD"):
        problems.append("the budget is not a monthly cost budget in USD")
    try:
        limit = float(after.get("limit_amount"))
    except (TypeError, ValueError):
        limit = None
    if limit != 200.0:
        problems.append("the limit is " + str(after.get("limit_amount")) + ", not 200")
    filters = {f.get("name"): sorted(f.get("values") or []) for f in after.get("cost_filter") or []}
    if filters != {"Service": sorted(services), "UsageType": sorted(usage_types)}:
        problems.append("the filter is " + json.dumps(filters, sort_keys=True))
    planned = after.get("notification") or []
    shape = sorted((n.get("notification_type"), float(n.get("threshold") or 0)) for n in planned)
    kinds = {(n.get("comparison_operator"), n.get("threshold_type")) for n in planned}
    if shape != notices or kinds != {("GREATER_THAN", "ABSOLUTE_VALUE")}:
        problems.append("the notices are " + "; ".join("%s %s" % s for s in shape) + " " + str(sorted(kinds)))
    recipients = {tuple(sorted(n.get("subscriber_email_addresses") or [])) for n in planned}
    if len(recipients) != 1 or not min(recipients):
        problems.append("the notices do not all go to one non-empty list of addresses")
    if any(n.get("subscriber_sns_topic_arns") for n in planned):
        problems.append("a notice goes to an SNS topic")
if problems:
    print("PLAN NOT OK: " + " | ".join(problems) + " | permission set or assignment changes: %d" % grants)
else:
    moved = "moved from " + moved_from if budget[0].get("previous_address") == moved_from else "already in the module"
    print("PLAN OK: one change, %s updated in place (%s); 200 USD a month; notices at 100, 160 and 200 actual and 200 forecast, to %d address(es); filter of %d services and %d usage types; permission set or assignment changes: %d" % (address, moved, len(min(recipients)), len(services), len(usage_types), grants))
MODELBUDGETPLAN
```

Success looks like one line: `PLAN OK: one change, module.model_spend_budget.aws_budgets_budget.model_spend
updated in place (already in the module); 200 USD a month; notices at 100, 160 and 200 actual and
200 forecast, to 1 address(es); filter of 4 services and 4 usage types; permission set or
assignment changes: 0`. The address count is however many t16's tfvars holds. `PLAN NOT OK` names
what differs: send it to the PM and do not apply. **Paste the three plan lines (the `Plan:` line, the
empty second grep, the count) and the plan check's line into the session for the PM.** Never paste
the plan text: it holds the address.

**The apply: only after the PM's word on the plan**, the same day, and not on a Wednesday. Expected
runtime about 1 minute. Where: `$WT`.

```bash
cd "$WT"
if [ "$(date +%A)" = "Wednesday" ]; then
  echo "STOP: it is Wednesday, the cloud run's day; apply on another day"
elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then
  echo "STOP: a Terraform override is set in this shell"
else
  AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization apply -input=false -no-color model-spend-budget.tfplan | tail -3
  AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization output -no-color budget_names
fi
```

Success looks like `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`, then the three
budget names, `debate-shared-bedrock-monthly` among them. `Saved plan is stale` means something
changed since the plan: go back to the plan. Never `-target`, and never edit the budget in the console.

**The budget's reading, the next day** (not on the first of a month). This is the runbook's last
block, "The budget's first reading", run as written there. Expected runtime under a minute, from any
terminal. Success now looks like a limit of `200.0` and four notices: `ACTUAL GREATER_THAN 100.0
ABSOLUTE_VALUE`, the same at `160.0` and `200.0`, and `FORECASTED GREATER_THAN 200.0 ABSOLUTE_VALUE`.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a partial merge. ac1 and the node pass. ac2's Terraform and its module test pass, and
its last part (the operator's org-root plan, read by the PM, then the apply) follows the merge, so the
Goal stays `InProgress`.

* **The coach's decision is built exactly.**
  * The constant is 100.0, documented as the ceiling in each profile.
  * Both committed profiles and the built-in ones hold $100 a month.
  * Prod's day is $3.00 and dev's stays $2.00.
  * The module holds $200, with notices at $100, $160 and $200 actual and $200 forecast.
  * The usage log's refusal logic is untouched.
* **The old-figures sweep is thorough and honest about what it left.** `test_budget.py`'s
  boundary amounts, the synthetic `prod.toml` in `test_config_command.py`, and the per-environment
  account budgets each have a sound reason to stay.
* **The evidence.**
  * Red: 14 failed plus the smoke pin, every one an assertion on a value.
  * Green: 204.
  * `terraform test` was red at 2 of 4, then green at 4 of 4. `fmt`, `validate` and `tflint` are clean.
  * Four planted breaks were each caught.
* **Decision 2, the rule test for prod's day,** is a good addition: it explains the 3.0 pin and
  catches a day that drifts from its month.
* **Decisions 1, 3 to 6 are accepted.** The plan check refusing the old $100 shape by name, and the
  added `= 200` line in the worktree block, both stop a plan from a stale worktree.
* **Deviation 1 is accepted.** `tests/smoke` and `tests/docs` had to change with the figures. The PM
  adds both to the packages in the next batch.
* **Deviation 2 is accepted.** The affected set is the whole selection through `settings.py`, so it
  is the pull request's `ci` (agreement 10).
* **One note for the operator's run, not a change here.** The worktree block's
  `cd "$WT" || echo "STOP ..."` goes on to `git switch --detach` in whatever folder the shell is in
  if the `cd` fails. It is copied from the runbook, and the block before it makes the worktree, so the
  `cd` should not fail. Even so, the PM hands the operator a guarded form when the plan runs.
* **After the merge:**
  1. the operator's plan, from a detached worktree at `origin/dev`, never on a Wednesday;
  2. the three plan lines and the `PLAN OK` line to the PM;
  3. the apply, only on the PM's word;
  4. the budget's reading the next day.

  The PM then records ac2 and sets the Goal. Prod's new day and month reach prod with the next
  promotion.

**Merge on a green `ci`.**

`scripts/task pr --partial`

## Operator records (recorded by the PM, 2026-12-14)

Added by the PM. Nothing above is changed, and this section is not a review.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac2: the org-root plan read by the PM changes the budget alone, in place, before its apply | NOT RUN (operator) | PASS | 2026-12-14, from the detached `model-spend-budget-apply` worktree at `origin/dev` `5f82d9d`, as `debate-admin` (break-glass role). The tfvars block printed `bedrock_monthly_budget_usd lines: 0` and `model_budget_notification_emails lines: 1`. The plan printed `No changes`, with 0 permission set or assignment lines: the budget had already been applied (the 2026-12-04 operator items), so nothing was applied. The reading, from `aws budgets describe-budgets`: `debate-shared-bedrock-monthly` (the module's name), limit 200.0 USD, 4 notices (3 actual, 1 forecast), actual 7.538, forecast 10.76 |

The Goal is `Succeeded`. Prod's day and month reach prod with the next promotion.
