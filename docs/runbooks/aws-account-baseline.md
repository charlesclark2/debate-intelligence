<!-- docs-index: Building and verifying the AWS account baseline: identity, audit, budgets -->
# Runbook: AWS account baseline

How the AWS baseline for the Debate Intelligence Platform is built and verified. Spec:
[`v1-e29-t01-aws-account-baseline`](../../plan_specs/v1/e29-cloud-evidence-store/t01-aws-account-baseline.yaml).
Decision: [ADR-0010](../adr/0010-primary-aws-region.md).

Written for an adult engineer with administrator access to the account. Everything here is run by
a human operator. **No step in this runbook is ever run by CI or by an agent session**, and
`terraform apply` in particular is an operator-only command.

## What the baseline is

| | |
|---|---|
| Region | `us-east-1` for every resource ([ADR-0010](../adr/0010-primary-aws-region.md)) |
| Account structure | One existing AWS Organization management account. `dev` and `prod` are separated by tag and resource name, not by an account boundary — the fallback ADR-0010 records |
| Human access | IAM Identity Center only. No IAM users for people, no long-lived access keys |
| Permission sets | `DebateBreakGlassAdmin`, `DebateMaintainer`, `DebateReadOnly` |
| Audit | One organization-wide, multi-region CloudTrail with log-file validation |
| Cost | Per-environment hosting budgets, the model spend budget and the whole account's budget ([below](#the-model-spend-budget)), a Cost Anomaly Detection monitor, and the `Project` and `Environment` cost allocation tags they filter on, kept Active ([below](#the-cost-allocation-tags)) |
| CLI profiles | `debate-dev` and `debate-prod`, used by `debate-research store` (`v1-e29-t05`) |

Terraform for this baseline lives in
[`infrastructure/bootstrap/organization/`](../../infrastructure/bootstrap/organization/). It kept
**local state** while it was the only root: it runs before any remote state bucket exists.
`v1-e29-t02-terraform-bootstrap` created those buckets and moved this root's state into the prod
one — see [terraform-bootstrap.md](terraform-bootstrap.md) step 6.

Students never receive AWS console, CLI or IAM access of any kind. Some are minors
([architecture proposal §14](../architecture/architecture_proposal.md#14-security-privacy-and-student-safety)).

## Before you start

You need:

- Administrator access to the Organization's management account, through Identity Center.
- The AWS CLI v2 and Terraform ≥ 1.10 (`aws --version`, `terraform version`). The floor moved
  from 1.7 with `v1-e29-t02-terraform-bootstrap`, which needs the S3 backend's native state
  locking.
- The account id, the Organization id and the Identity Center instance — **not recorded in this
  repository**. Read them from the account itself:

  ```bash
  aws sts get-caller-identity
  aws organizations describe-organization
  aws sso-admin list-instances
  ```

Placeholders used below: `<account-id>`, `<sso-start-url>`, `<identity-center-username>`,
`<your-email>`.

## Step 1 — Lock down the root user (manual, console)

The root user cannot be managed by Terraform. In the console, signed in as root:

1. **Enable MFA** on the root user if it is not already on.
   Verify: `aws iam get-account-summary --query 'SummaryMap.AccountMFAEnabled'` returns `1`.
2. **Delete every root access key.** Root access keys are forbidden by the task spec; a root key
   in a credentials file makes every other control here decorative.
   Verify: `aws iam get-account-summary --query 'SummaryMap.AccountAccessKeysPresent'` returns `0`.
3. **Remove any `[default]` profile in `~/.aws/credentials` that holds those keys**, so day-to-day
   CLI use goes through SSO. Confirm with `aws sts get-caller-identity` that the ARN you get is an
   `assumed-role/AWSReservedSSO_...` ARN and never `:root`.
4. Confirm the root email and its recovery phone are ones you will still control in several
   years. If the account is registered to an institutional address that can be revoked, changing
   it is a manual console step and worth doing before the account holds anything real.

Then check no IAM user is carrying long-lived keys:

```bash
aws iam list-users --query 'Users[].UserName'
aws iam list-access-keys --user-name <user-name>
```

Any IAM user with an active key should be migrated to a role or Identity Center and its key
deleted. If a key belongs to a different project sharing this account, record the decision rather
than leaving it undocumented.

## Step 2 — Enable CloudTrail trusted access on the Organization (manual, CLI)

An organization trail cannot be created until CloudTrail has trusted access to the Organization.
This is deliberately not a Terraform resource: managing it would mean importing the whole
Organization into this root's state, where a mistaken `destroy` would reach unrelated projects.

```bash
aws organizations enable-aws-service-access \
  --service-principal cloudtrail.amazonaws.com
```

Verify:

```bash
aws organizations list-aws-service-access-for-organization \
  --query 'EnabledServicePrincipals[].ServicePrincipal'
```

`cloudtrail.amazonaws.com` must appear. If you skip this, `terraform plan` reports the
`cloudtrail_trusted_access_enabled` check failure that names this step.

## Step 3 — Require MFA in IAM Identity Center (manual, console)

The AWS provider has no resource for Identity Center MFA settings, so this is a console step.

IAM Identity Center → Settings → Authentication → Multi-factor authentication:

- Prompt for MFA: **Every time they sign in** (or *only when their sign-in context changes*, if
  that is too heavy for daily use — record which you chose).
- If a user does not yet have a registered MFA device: **Require them to register an MFA device
  at sign-in**.
- Who can manage MFA devices: users can add and manage their own.

## Step 4 — Apply the baseline Terraform (operator)

The editor step fills in `terraform.tfvars`, which is gitignored: it holds your emails and Identity
Center user names.

```bash
cd infrastructure/bootstrap/organization
cp terraform.tfvars.example terraform.tfvars
$EDITOR terraform.tfvars
terraform init
terraform plan -out=baseline.tfplan
terraform apply baseline.tfplan
```

Expected runtime: about 2–4 minutes. It creates roughly 25 resources: three permission sets with
their policy attachments and account assignments, the CloudTrail KMS key and log bucket with its
policies, the organization trail, four budgets, the anomaly monitor and subscription, and (once
AWS has seen the keys, step 5) the two cost allocation tags.

`terraform.tfvars` holds your email and Identity Center user names and is gitignored. Do not
commit it, and do not put account ids in any committed file.

Notes on the apply:

- `identity_center_user_names` takes Identity Center **user names**, not emails, and adult
  maintainers only.
- `break_glass_user_names` must be a subset of `identity_center_user_names`; a check block tells
  you if it is not.
- The log bucket policy denies `s3:DeleteObject` to everything but the account root, so a
  `terraform destroy` of this root will fail on the bucket while logs are in it. That is
  intentional. To genuinely retire the trail, remove the `DenyLogDeletion` statement in a
  reviewed change first.

## Step 5 — The cost allocation tags

The two environment budgets and the anomaly monitor filter on the `Environment` and `Project` tags.
Until those tags are activated for billing they report **$0**, and a budget that always reads zero
never alerts.

Terraform keeps both Active:
[`modules/cost_allocation_tags`](../../infrastructure/modules/cost_allocation_tags/), called from
`budgets.tf` (`v1-e05-t18`). In this account they were activated by hand on 2026-10-30 and adopted
into state on 2026-10-31 by two `import` blocks, which were then removed (`v1-e05-t19`); see
[applying the cost allocation tags](#applying-the-cost-allocation-tags). Destroying either resource
sets its tag Inactive again, so a plan that destroys one is never applied.

**In a new account, this cannot happen in step 4.** A tag key only becomes activatable once AWS has
seen a resource carrying it, so the keys do not exist until step 4 has created the tagged resources,
and they can take up to 24 hours to appear afterwards. Step 4's apply creates everything else and
fails on the two tags. Once the check below lists both keys, plan and apply again: the plan creates
the two tags, which sets each one Active.

Check whether the keys have surfaced yet:

```bash
aws ce list-cost-allocation-tags \
  --query 'CostAllocationTags[?TagKey==`Project` || TagKey==`Environment`].[TagKey,Status]' \
  --output text
```

Empty output means AWS has not surfaced them yet - wait and retry. Never activate them by hand in
the console or with `aws ce update-cost-allocation-tags-status` once Terraform manages them: the
apply is what activates them, and a hand change shows as drift in the next plan.

Activation is not retroactive: spend from before activation is never attributed to these tags, so
the first days of budget figures will read low. Do not treat that as the budgets being broken.

## Step 6 — Configure the CLI SSO profiles

Two named profiles against the same account id, differing by permission set. These are what the
operator and `debate-research store sync|ls|get` (`v1-e29-t05`) use; the CLI selects the profile
from `DEBATE_ENV`.

```bash
aws configure sso
```

Answer as follows, once per profile:

| Prompt | `debate-dev` | `debate-prod` |
|---|---|---|
| SSO session name | `debate` | `debate` |
| SSO start URL | `<sso-start-url>` | same |
| SSO region | `us-east-1` | same |
| SSO registration scopes | `sso:account:access` | same |
| Account | `<account-id>` | same |
| Role (permission set) | `DebateMaintainer` | `DebateReadOnly` |
| Default client region | `us-east-1` | `us-east-1` |
| Output format | `json` | `json` |
| Profile name | `debate-dev` | `debate-prod` |

The resulting `~/.aws/config` looks like this (no secrets; SSO issues short-lived credentials):

```ini
[sso-session debate]
sso_start_url = <sso-start-url>
sso_region = us-east-1
sso_registration_scopes = sso:account:access

[profile debate-dev]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateMaintainer
region = us-east-1
output = json

[profile debate-prod]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateReadOnly
region = us-east-1
output = json
```

Sign in and verify both:

```bash
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-dev
aws sts get-caller-identity --profile debate-prod
```

Each must return an `assumed-role/AWSReservedSSO_DebateMaintainer_...` or
`.../AWSReservedSSO_DebateReadOnly_...` ARN. If either returns a `:root` ARN or an IAM user ARN,
stop and go back to step 1.

`aws sso login` is needed again whenever the session expires (8 hours for `DebateMaintainer`,
4 for `DebateReadOnly`).

**`debate-prod` is read-only today, by design.** Writing prod evidence needs the least-privilege
operator permission set that `v1-e29-t03-evidence-buckets` adds; when it lands, change
`sso_role_name` on the `debate-prod` profile to that set and update this table. Until then, a prod
write is a deliberate break-glass action through `DebateBreakGlassAdmin`.

## Step 7 — Verify the baseline

Which profile runs each check matters. `debate-dev` (`DebateMaintainer`) is **denied** every
`debate-shared-*` and `debate-prod-*` bucket by design, so the audit-bucket checks run under
`debate-prod` (`DebateReadOnly`), which has read access and no denies.

```bash
aws sso-admin list-permission-sets --instance-arn <instance-arn> --profile debate-dev

aws cloudtrail describe-trails --profile debate-dev \
  --query 'trailList[?Name==`debate-shared-organization-trail`].{Org:IsOrganizationTrail,MultiRegion:IsMultiRegionTrail,Validation:LogFileValidationEnabled,Kms:KmsKeyId}'

aws cloudtrail get-trail-status --name debate-shared-organization-trail --profile debate-dev \
  --query '{Logging:IsLogging,LastDelivery:LatestDeliveryTime}'

aws s3api get-public-access-block --bucket debate-shared-cloudtrail-<account-id> --profile debate-prod
aws s3api get-bucket-versioning   --bucket debate-shared-cloudtrail-<account-id> --profile debate-prod
aws s3api get-bucket-encryption   --bucket debate-shared-cloudtrail-<account-id> --profile debate-prod

aws budgets describe-budgets --account-id <account-id> --profile debate-dev \
  --query 'Budgets[?starts_with(BudgetName, `debate-`)].{Name:BudgetName,Limit:BudgetLimit.Amount}'
aws ce get-anomaly-monitors --profile debate-dev \
  --query 'AnomalyMonitors[?MonitorName==`debate-shared-spend-monitor`]'
```

The trail's first log delivery can take up to 15 minutes. `IsLogging` should be `true` immediately.

Trail *metadata* is readable from `debate-dev` — the maintainer denies cover `DeleteTrail`,
`StopLogging`, `UpdateTrail` and `PutEventSelectors`, not `describe-trails` or `get-trail-status`.
Seeing that the trail exists and is logging is not a privilege worth withholding.

### Verify the environment boundary actually holds

ADR-0010's single-account fallback rests on `DebateMaintainer` being unable to reach prod and
shared resources, and on it being unable to remove the guardrails. Both are worth checking on
purpose rather than assuming.

Use `iam simulate-principal-policy`, which evaluates the policies **without performing the
actions**. Do not test a deny by attempting the real call: if the deny has failed, the test
itself stops the trail or deletes the budget. Find the role, then simulate:

```bash
ROLE=$(aws iam list-roles \
  --query 'Roles[?starts_with(RoleName, `AWSReservedSSO_DebateMaintainer`)].Arn' --output text)

aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names s3:ListBucket s3:GetObject s3:PutObject \
  --resource-arns "arn:aws:s3:::debate-shared-cloudtrail-<account-id>" \
  --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table

aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names cloudtrail:StopLogging cloudtrail:DeleteTrail sso:CreateAccountAssignment iam:CreateAccessKey \
  --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table

aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names budgets:DeleteBudget budgets:ModifyBudget \
  --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table
```

Every row must read `explicitDeny`. Budgets actions go in their own call - the simulator refuses
to mix them with the others, because they use a different authorization context.

Anything reading `allowed` means the boundary is gone and the single-account fallback's premise
no longer holds: stop and fix the permission set before putting evidence in the account. Re-run
this after `v1-e29-t03-evidence-buckets` lands, against the prod evidence bucket, and after any
change to `identity.tf`.

Ordinary reads should *not* be denied. `aws organizations describe-organization`,
`aws sso-admin list-permission-sets` and `aws identitystore list-users` all work from
`debate-dev`, deliberately: a deny that shows up during routine work is one the operator learns
to ignore, and these denies need to keep meaning something.

### Confirm a budget alert actually arrives

A budget nobody receives is not a control, and email subscriptions fail silently, so prove the
delivery path once.

**Lowering one of the filtered budgets does not test anything until the evidence buckets
exist.** All three of those filter on `Environment` = `dev` or `prod`, or on Bedrock usage. Until
`v1-e29-t03-evidence-buckets` creates dev and prod resources, those budgets correctly measure $0
and no threshold can be crossed no matter how low the limit is set. The only tagged resources the
baseline itself creates are the trail's bucket and key, both `Environment = shared`.

So test the delivery path with a throwaway budget that has no cost filters and therefore measures
total account spend. Create it outside Terraform so it never enters state:

```bash
aws budgets create-budget --account-id <account-id> --budget '{
  "BudgetName": "debate-alert-delivery-test",
  "BudgetLimit": {"Amount": "1", "Unit": "USD"},
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST"
}' --notifications-with-subscribers '[{
  "Notification": {
    "NotificationType": "ACTUAL",
    "ComparisonOperator": "GREATER_THAN",
    "Threshold": 50,
    "ThresholdType": "PERCENTAGE"
  },
  "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "<your-email>"}]
}]'
```

Budgets evaluate roughly three times a day, so the email lands within about 8-24 hours. Check
spam. Then remove it:

```bash
aws budgets delete-budget --account-id <account-id> --budget-name debate-alert-delivery-test
```

Record that the alert was received. Re-test the real budgets against live spend once t03 and t05
have put evidence in the dev bucket - that is the first point at which they measure anything.

The anomaly subscription confirms itself:

```bash
aws ce get-anomaly-subscriptions \
  --query 'AnomalySubscriptions[?SubscriptionName==`debate-shared-spend-alerts`].Subscribers'
```

`Status` must read `CONFIRMED`. Cost Anomaly Detection needs about 10 days of history before it
starts reporting, and it only sees spend once the cost allocation tags from step 5 are active.

## Step 8 — Confirm Bedrock model access

The account needs model access granted before any ModelRouter call works ([ADR-0010](../adr/0010-primary-aws-region.md)
records which models, and why the region is `us-east-1`).

Bedrock console → Model access → request access for the models in the ADR-0010 availability
table. Then confirm they are visible:

```bash
aws bedrock list-foundation-models --region us-east-1 --profile debate-dev \
  --query 'modelSummaries[?contains(modelId, `claude`) || contains(modelId, `titan-embed`) || contains(modelId, `rerank`)].modelId'
aws bedrock list-inference-profiles --region us-east-1 --profile debate-dev \
  --query 'inferenceProfileSummaries[?starts_with(inferenceProfileId, `us.anthropic`)].{Id:inferenceProfileId,Status:status}'
```

The Claude models are **inference-profile only** — calls must use the `us.`-prefixed profile id,
never the bare model id.

While you are here, note the current per-token rates for the ADR-0010 models from the Bedrock
pricing page. The AWS Price List API did not carry entries for them when ADR-0010 was written, so
there is no programmatic check for this; it is a judgement call about whether the budget in step 5
is sized correctly.

## The model spend budget

`debate-shared-bedrock-monthly` holds the account's model spend to the coach's plan: $239 a month in dev
and $100 in prod, web cuts included (the coach's decision of 2026-12-28, `v1-e05-t28`), so $339 a month
for the account. It sends notices at $254.25, $305.10 and $339 of actual spend (75%, 90% and 100%) and $339
of forecast spend, by email to `model_budget_notification_emails` (the coach's address, in this root's gitignored
`terraform.tfvars`). It is [`modules/model_spend_budget`](../../infrastructure/modules/model_spend_budget/),
called from `budgets.tf`. Spec:
[`v1-e05-t16-bedrock-budget-alarm`](../../plan_specs/v1/e05-model-router/t16-bedrock-budget-alarm.yaml).

Its filter is the services and usage types model calls are billed under, as Cost Explorer reports
them, with no tag: model charges carry no cost allocation tag. Claude and Cohere models bill as AWS
Marketplace services named after the model, so **a model that has never been billed is not in the
filter**. After a new model's first billed call (the 5.x models, `v1-e41-t20`; prod's routes since
`v1-e05-t20` are dev's Haiku 4.5 and Sonnet 4.6, already in the filter),
re-run the counts below, add the new names to the module's lists and to its test, and apply. The
budget notifies; it never stops spend. What refuses a call is `models.budget_usd_monthly`
(`v1-e05-t15`), with what it has accrued by the day under the `models.budget_usd_daily` backstop
(`v1-e05-t22`).

**The other three budgets** are in `budgets.tf` itself:

| Budget | A month | Notices | To |
|---|---|---|---|
| `debate-shared-account-monthly` | $400, the coach's limit on the whole platform | $300 and $360 actual, $400 forecast | the coach |
| `debate-dev-monthly`, `debate-prod-monthly` | $25 each, together the $50 kept for hosting | 50%, 80% and 100% actual, 100% forecast | the maintainer |

- **The account's budget has no filter.** It also counts the account's other projects, so its notices
  come early: the platform's own spend is below what the email says.
- **Claude API charges are in none of these budgets.** They are billed to the Claude Console account, not
  to AWS. `debate-research usage --month` shows our own estimate of them.
- **The two environment budgets see only charges tagged with their environment.** They cannot see the
  weekly cloud run's Fargate charge, which AWS bills with no tag, nor model calls.
  `debate-research usage --month --aws` counts the Fargate charge as hosting.

**Never on a Wednesday.** The cloud run runs Wednesdays at 06:00 America/Chicago
([caselist-cloud-run.md](caselist-cloud-run.md)); every plan and apply block below refuses to start
on one.

### Counting what model calls are billed under

Read-only, as `debate-admin`, under a minute. It lists last month and this month so far three ways:
by service and usage type (the names the filter needs), by service and `Project` tag, and by record
type (credits would net spend away). It makes seven Cost Explorer requests and prints no account id.
If Cost Explorer cannot be read, it prints `STOP` and runs nothing more. Not on the first of a month,
when this month has no day to list yet.

**Operator command** (expected runtime under a minute)
Where: any terminal on your Mac
```bash
if ! aws ce get-cost-and-usage --profile debate-admin --time-period Start=$(date -v1d -v-1m +%F),End=$(date -v2d -v-1m +%F) --granularity MONTHLY --metrics UnblendedCost --query 'ResultsByTime[0].TimePeriod.Start' --output text; then
  echo "STOP: Cost Explorer could not be read as debate-admin (not enabled, or this role may not read it). Paste this output back and run nothing more."
else
  rows='(.ResultsByTime[].Groups[] | select((.Metrics.UnblendedCost.Amount | tonumber) != 0) | (.Keys | join("\t")) + "\t" + .Metrics.UnblendedCost.Amount), (if .NextPageToken then "INCOMPLETE: Cost Explorer returned more pages than this listing shows" else empty end)'
  for month_start month_end in "$(date -v1d -v-1m +%F)" "$(date -v1d +%F)" "$(date -v1d +%F)" "$(date +%F)"; do
    echo "== ${month_start} to ${month_end}, by service and usage type (USD, non-zero rows)"
    aws ce get-cost-and-usage --profile debate-admin --time-period Start=${month_start},End=${month_end} --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE Type=DIMENSION,Key=USAGE_TYPE --output json | jq -r "$rows" | sort
    echo "== ${month_start} to ${month_end}, by service and Project tag (USD, non-zero rows)"
    aws ce get-cost-and-usage --profile debate-admin --time-period Start=${month_start},End=${month_end} --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=SERVICE Type=TAG,Key=Project --output json | jq -r "$rows" | sort
    echo "== ${month_start} to ${month_end}, by record type (USD, non-zero rows)"
    aws ce get-cost-and-usage --profile debate-admin --time-period Start=${month_start},End=${month_end} --granularity MONTHLY --metrics UnblendedCost --group-by Type=DIMENSION,Key=RECORD_TYPE --output json | jq -r "$rows" | sort
  done
fi
```
Success looks like six listings and no `INCOMPLETE` line. A model charge is a row whose service is
`Amazon Bedrock` or ends in `(Amazon Bedrock Edition)`. Record names only, never amounts, and never a
model name that is not in the output.

### Applying a change to the budget

From a worktree of its own at `origin/dev`, never in the main checkout. This root is account-wide and
its state is in the prod state bucket; it also holds the permission sets, so the plan check below
refuses any change outside the budgets. The order: the worktree, the sign-in, the tfvars, the plan, the
check, **the PM's read**, the apply, and the next day, the budgets' first reading.

The figures below are `v1-e05-t28`'s change, and it is the only change the check accepts: the model budget goes
from $350 to $339 with its notices, in place. A later change edits them together with the module's.
*Applied 2026-12-29:* the PM read the plan first, and the read-back showed the $339 and its four notices, with the
other budgets' limits as they were.

**Shell variables**, used by every block below. `COACH_EMAIL` is where the model
budget's and the account budget's notices go.

```bash
MAIN="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence"
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/model-spend-budget-apply"
COACH_EMAIL='the-coach@example.org'
```

**Once: the worktree.** It is created detached, from the main checkout's repository, without
switching the main checkout's branch.

```bash
git -C "$MAIN" fetch origin
test -d "$WT" || git -C "$MAIN" worktree add --detach "$WT" origin/dev
```

**Every time: the worktree at `origin/dev`, with the module merged.**

```bash
cd "$WT" || echo "STOP: the worktree is missing: $WT"
git fetch origin
git switch --detach origin/dev
grep -Eq 'monthly_limit_usd += +339$' infrastructure/modules/model_spend_budget/main.tf && echo "ok: $(pwd) at origin/dev $(git rev-parse --short HEAD), the 339 USD model budget merged" || echo "NOT MERGED: origin/dev has no v1-e05-t28"
git status --porcelain | grep -v 'terraform.tfvars' | head -3
```
Success looks like `ok: <the worktree> at origin/dev <commit>, the 339 USD model budget merged`, and
nothing after it. `NOT MERGED` means the pull request has not merged into `dev`: stop and wait.

**Sign in, and confirm the identity the plan runs as.** This root holds the permission sets, so it
is planned and applied as `debate-admin`. The block prints the role's name, not its account.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text | cut -d/ -f2
```
Success looks like a name starting `AWSReservedSSO_DebateBreakGlassAdmin`.

**The tfvars.** The root's `terraform.tfvars` lives in the main checkout and is gitignored; this
keeps it the one copy. The block backs it up, deletes the `bedrock_monthly_budget_usd` line (the
variable is gone: the limit is fixed in the module), adds `model_budget_notification_emails` if it is
missing, sets `monthly_budget_usd` to $25 for each environment, and copies the file into the worktree.
It prints counts and the two hosting figures, never the addresses. The file has said all of this since the
apply of 2026-12-26, so the block should change none of its values.

**Operator command** (expected runtime under a minute)
Where: `$WT`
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
  python3 -I - "$TFVARS" <<'HOSTINGFIGURES'
import re, sys
path = sys.argv[1]
text = open(path, encoding="utf-8").read()
figures = "monthly_budget_usd = {\n  dev  = 25\n  prod = 25\n}\n"
block = re.compile(r"^[ \t]*monthly_budget_usd[ \t]*=[ \t]*\{[^}]*\}[ \t]*\n?", re.MULTILINE)
rest, found = block.subn("", text)
open(path, "w", encoding="utf-8").write(rest.rstrip("\n") + "\n\n" + figures)
print("monthly_budget_usd: %d block(s) replaced by dev 25, prod 25" % found)
HOSTINGFIGURES
  cp "$TFVARS" infrastructure/bootstrap/organization/terraform.tfvars
  echo "monthly_budget_usd lines: $(grep -c '^monthly_budget_usd' infrastructure/bootstrap/organization/terraform.tfvars)"
  echo "bedrock_monthly_budget_usd lines: $(grep -c 'bedrock_monthly_budget_usd' infrastructure/bootstrap/organization/terraform.tfvars)"
  echo "model_budget_notification_emails lines: $(grep -c '^model_budget_notification_emails' infrastructure/bootstrap/organization/terraform.tfvars)"
fi
```
Success looks like `monthly_budget_usd: 1 block(s) replaced by dev 25, prod 25`,
`monthly_budget_usd lines: 1`, `bedrock_monthly_budget_usd lines: 0` and
`model_budget_notification_emails lines: 1`, and no `STOP` line.

**The plan**, saved to a file, so what the apply applies is exactly what the PM read. The block
refuses a Wednesday in Chicago, a Terraform override in the shell, and a tfvars that still sets
`bedrock_monthly_budget_usd` or has no `model_budget_notification_emails`.

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
ORG=infrastructure/bootstrap/organization
PLAN_TXT=/tmp/model-spend-budget-plan.txt
rm -f "$PLAN_TXT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  echo "STOP: it is Wednesday in Chicago, the cloud run's day; plan on another day"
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
  echo "== the plan in short"
  grep -E '^Plan:|^Changes to Outputs:|must be replaced|will be destroyed' "$PLAN_TXT"
  grep -E '^  # ' "$PLAN_TXT" | grep -v '^  # module\.model_spend_budget\.aws_budgets_budget\.model_spend will be updated in-place$'
  echo "permission set or assignment change lines: $(grep -E '^  # ' "$PLAN_TXT" | grep -c 'aws_ssoadmin_')"
fi
```

**What to read, and what stops you.** Under `== the plan in short` there are exactly two lines:
`Plan: 0 to add, 1 to change, 0 to destroy.` and `permission set or assignment change lines: 0`. The one
change is the model budget's, so its own line is left out, and any other change prints a line between the
two. The count reads change lines only (`  # <address> will
be ...`), never `Refreshing state...` lines, which name every permission set the root reads.
Anything else stops you: send `/tmp/model-spend-budget-plan.txt` to the PM and do not apply. No `Plan:`
line at all means the plan failed or was refused: read the end of the file. The plan text holds the
coach's address; it stays on your Mac.

**The plan checked against exactly that shape.** `PLAN OK` only when the plan's one change is the model
budget, updated in place, in nothing but its limit and its notices: $339, the four notices, the same filter
and the same addresses as before. Anything added, destroyed, replaced or imported stops it, and so does a
change to another budget, a permission set, an account assignment or an output. It prints no account id and no
address.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization show -json model-spend-budget.tfplan > /tmp/model-spend-budget-plan.json
python3 -I - /tmp/model-spend-budget-plan.json <<'MODELBUDGETPLAN'
import json, sys
plan = json.load(open(sys.argv[1]))
model = "module.model_spend_budget.aws_budgets_budget.model_spend"
limit = 339.0
notices = [("ACTUAL", 254.25), ("ACTUAL", 305.1), ("ACTUAL", 339.0), ("FORECASTED", 339.0)]
filters = {
    "Service": [
        "Amazon Bedrock",
        "Claude Haiku 4.5 (Amazon Bedrock Edition)",
        "Claude Sonnet 4.6 (Amazon Bedrock Edition)",
        "Cohere Rerank v3.5 (Amazon Bedrock Edition)",
    ],
    "UsageType": [
        "USE1-MP:USE1_InputTokenCount-Units",
        "USE1-MP:USE1_OutputTokenCount-Units",
        "USE1-MP:USE1_search_units-Units",
        "USE1-TitanEmbeddingV2-Text-input-tokens",
    ],
}
def amount(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
def recipients(budget):
    return {tuple(sorted(n.get("subscriber_email_addresses") or [])) for n in budget.get("notification") or []}
def actions(entry):
    return "/".join(entry["change"]["actions"])
entries = plan.get("resource_changes", [])
changes = [c for c in entries if c["change"]["actions"] not in (["no-op"], ["read"]) or c["change"].get("importing")]
grants = sum(1 for c in changes if c["type"].startswith("aws_ssoadmin_"))
problems = []
if plan.get("errored"):
    problems.append("the plan did not finish")
others = sorted(c["address"] + " " + actions(c) for c in changes if c["address"] != model)
if others:
    problems.append("other changes: " + ", ".join(others))
outputs = sorted(name for name, c in plan.get("output_changes", {}).items() if c["actions"] != ["no-op"])
if outputs:
    problems.append("outputs change: " + ", ".join(outputs))
found = [c for c in entries if c["address"] == model]
if [actions(c) for c in found] != ["update"]:
    problems.append("the model budget: " + (", ".join(actions(c) for c in found) or "missing") + ", not update")
else:
    before, after = found[0]["change"].get("before") or {}, found[0]["change"].get("after") or {}
    more = sorted(k for k in {*before, *after} - {"limit_amount", "notification"} if before.get(k) != after.get(k))
    if more:
        problems.append("the model budget changes more than its limit and notices: " + ", ".join(more))
    if after.get("name") != "debate-shared-bedrock-monthly":
        problems.append("the model budget is named " + str(after.get("name")))
    if (after.get("budget_type"), after.get("time_unit"), after.get("limit_unit")) != ("COST", "MONTHLY", "USD"):
        problems.append("the model budget is not a monthly cost budget in USD")
    if amount(after.get("limit_amount")) != limit:
        problems.append("the model budget: the limit is %s, not %g" % (after.get("limit_amount"), limit))
    planned_filters = {f.get("name"): sorted(f.get("values") or []) for f in after.get("cost_filter") or []}
    if planned_filters != filters:
        problems.append("the model budget: the filter is " + json.dumps(planned_filters, sort_keys=True))
    planned = after.get("notification") or []
    shape = sorted((n.get("notification_type"), amount(n.get("threshold")) or 0.0) for n in planned)
    kinds = {(n.get("comparison_operator"), n.get("threshold_type")) for n in planned}
    if shape != notices or kinds != {("GREATER_THAN", "ABSOLUTE_VALUE")}:
        problems.append("the model budget: the notices are " + "; ".join("%s %s" % s for s in shape) + " " + str(sorted(kinds)))
    if any(n.get("subscriber_sns_topic_arns") for n in planned):
        problems.append("the model budget: a notice goes to an SNS topic")
    if len(recipients(after)) != 1 or not min(recipients(after)):
        problems.append("the notices do not all go to one non-empty list of addresses")
    elif recipients(after) != recipients(before):
        problems.append("the notices go to addresses that are not the addresses they go to now")
if problems:
    print("PLAN NOT OK: " + " | ".join(problems) + " | permission set or assignment changes: %d" % grants)
else:
    print("PLAN OK: one change, the model budget updated in place, 339 USD a month, notices at 254.25, 305.1 and 339 actual and 339 forecast, to the same %d address(es) as before; nothing added, destroyed or changed beside it; permission set or assignment changes: %d" % (len(min(recipients(after))), grants))
MODELBUDGETPLAN
```
Success looks like one line, `PLAN OK: one change, the model budget updated in place, 339 USD a month, ...;
permission set or assignment changes: 0`. A later change (new model names, or another limit) changes the
figures and lists above with the module's. `PLAN NOT OK` names what differs: send it to
the PM and do not apply. The plan check and the plan's text both go to the PM, who reads them before
the apply.

**The apply.** Only after the PM's word on the plan, the same day, and not on a Wednesday in Chicago.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  echo "STOP: it is Wednesday in Chicago, the cloud run's day; apply on another day"
elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then
  echo "STOP: a Terraform override is set in this shell"
else
  AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization apply -input=false -no-color model-spend-budget.tfplan | tail -3
  AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization output -no-color budget_names
fi
```
Success looks like `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`, then the four budget names, `debate-shared-bedrock-monthly` and
`debate-shared-account-monthly` among them. `Saved plan is stale` means something
changed in between: go back to the plan. Never `-target`, and never edit the budget in the console.

**The budgets' first reading, the next day.** AWS Budgets recalculates a budget's spend a few times a
day, so read it the day after the apply, not on the first of a month (this month has no billed day
yet), and not before this month has a billed model call. The block reads the limit of every budget whose name
starts with `debate-` (six: the four here and the two tubs', from [evidence-search.md](evidence-search.md)) and the
account budget's notices, then the model budget's limit, actual and forecast spend and four notices, then Cost Explorer's total for the same month under the same
filter (the same four services AND the same four usage types). It reads the account id into a shell
variable and never prints it.

**Operator command** (expected runtime under a minute)
Where: any terminal on your Mac
```bash
ACCOUNT_ID=$(aws sts get-caller-identity --profile debate-admin --query Account --output text)
echo "== every debate budget: name and limit (USD)"
aws budgets describe-budgets --profile debate-admin --account-id "$ACCOUNT_ID" --query 'Budgets[?starts_with(BudgetName, `debate-`)].[BudgetName, BudgetLimit.Amount]' --output text | sort
echo "== the account budget's notices"
aws budgets describe-notifications-for-budget --profile debate-admin --account-id "$ACCOUNT_ID" --budget-name debate-shared-account-monthly --query 'Notifications[].[NotificationType, ComparisonOperator, Threshold, ThresholdType]' --output text | sort
echo "== the model budget: limit, actual spend, forecast spend (USD)"
aws budgets describe-budget --profile debate-admin --account-id "$ACCOUNT_ID" --budget-name debate-shared-bedrock-monthly --query 'Budget.[BudgetLimit.Amount, CalculatedSpend.ActualSpend.Amount, CalculatedSpend.ForecastedSpend.Amount]' --output text
echo "== its notices"
aws budgets describe-notifications-for-budget --profile debate-admin --account-id "$ACCOUNT_ID" --budget-name debate-shared-bedrock-monthly --query 'Notifications[].[NotificationType, ComparisonOperator, Threshold, ThresholdType]' --output text | sort
echo "== Cost Explorer, this month so far, under the budget's filter (USD)"
aws ce get-cost-and-usage --profile debate-admin --time-period Start=$(date -v1d +%F),End=$(date +%F) --granularity MONTHLY --metrics UnblendedCost --filter '{"And":[{"Dimensions":{"Key":"SERVICE","Values":["Amazon Bedrock","Claude Haiku 4.5 (Amazon Bedrock Edition)","Claude Sonnet 4.6 (Amazon Bedrock Edition)","Cohere Rerank v3.5 (Amazon Bedrock Edition)"]}},{"Dimensions":{"Key":"USAGE_TYPE","Values":["USE1-MP:USE1_InputTokenCount-Units","USE1-MP:USE1_OutputTokenCount-Units","USE1-MP:USE1_search_units-Units","USE1-TitanEmbeddingV2-Text-input-tokens"]}}]}' --query 'ResultsByTime[0].Total.UnblendedCost.Amount' --output text
unset ACCOUNT_ID
```
Success looks like `25.0` for dev and prod, `10.0` for each tub, `400.0` for the account and `339.0` for the model budget; the
account's three notices, `ACTUAL` at `300.0` and `360.0` and `FORECASTED` at `400.0`; the model budget's
four, `ACTUAL GREATER_THAN 254.25 ABSOLUTE_VALUE`, the same at `305.1` and `339.0`, and `FORECASTED
GREATER_THAN 339.0 ABSOLUTE_VALUE`; and an actual spend
**above zero** that agrees with Cost Explorer's figure to the cent (the budget's may run a little
ahead, since it can include part of today). An actual spend of `0.0` while Cost Explorer's figure is
above zero means AWS Budgets does not match the filter the way Cost Explorer does: stop and send the
output to the PM. Both at zero means no model call has been billed this month yet: read again after
one has. Record the limits and notices in the task's report, and never a billed amount: the repository is
public.

## The cost allocation tags

The `Project` and `Environment` cost allocation tags are Active, and
[`modules/cost_allocation_tags`](../../infrastructure/modules/cost_allocation_tags/) keeps them
that way, so a reset shows in the next plan instead of silently zeroing the budgets. Spec:
[`v1-e05-t18-cost-allocation-tags-in-terraform`](../../plan_specs/v1/e05-model-router/t18-cost-allocation-tags-in-terraform.yaml).
Step 5 says how a new account gets there.

### Applying the cost allocation tags

Done on 2026-10-31 (`v1-e05-t18`), from the `cost-allocation-tags-apply` worktree at `origin/dev`
`fd9a789`. Both tags were already Active (the operator's hand change of 2026-10-30), so two `import`
blocks in `budgets.tf` adopted them. The plan read `Plan: 2 to import, 0 to add, 0 to change, 0 to
destroy.`, the plan check below printed `PLAN OK: two changes, Project imported and Environment
imported, each Active; nothing else changes; permission set or assignment changes: 0; budget changes:
0`, and the PM read both. The apply wrote only Terraform's state: `cost allocation tags in state: 2`,
and AWS read both tags back as Active. A plan after it read `No changes. Your infrastructure matches
the configuration.`, with `-detailed-exitcode` 0.

The two `import` blocks were then removed (`v1-e05-t19`): with both tags in state they did nothing,
and in a new account they would fail the whole root's plan until AWS had listed both keys.

### Planning this root after the imports

Any later plan of the organization root is checked the same way. From a worktree of its own at
`origin/dev`, never in the main checkout, and never on a Wednesday, like
[the model spend budget](#applying-a-change-to-the-budget). This root also holds the permission sets
and the budgets, so the plan check below refuses any change but the two tags. The order: the
worktree, the sign-in, the tfvars, the plan, the check, **the PM's read**.

In this account both tags are in state and Active, so the plan has nothing to do and there is nothing
to apply. Any change in the plan is the PM's to read first.

**Shell variables**, used by every block below.

```bash
MAIN="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence"
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/cost-allocation-tags-apply"
```

**Once: the worktree.** It is created detached, from the main checkout's repository, without
switching the main checkout's branch.

```bash
git -C "$MAIN" fetch origin
test -d "$WT" || git -C "$MAIN" worktree add --detach "$WT" origin/dev
```

**Every time: the worktree at `origin/dev`, with the import blocks removed.**

```bash
cd "$WT" || echo "STOP: the worktree is missing: $WT"
git fetch origin
git switch --detach origin/dev
if test -f infrastructure/modules/cost_allocation_tags/main.tf && ! grep -q '^import {' infrastructure/bootstrap/organization/budgets.tf; then echo "ok: $(pwd) at origin/dev $(git rev-parse --short HEAD), import blocks removed"; else echo "NOT MERGED: origin/dev has no v1-e05-t19"; fi
git status --porcelain | grep -v 'terraform.tfvars' | head -3
```
Success looks like `ok: <the worktree> at origin/dev <commit>, import blocks removed`, and nothing
after it. `NOT MERGED` means the pull request has not merged into `dev`: stop and wait.

**Sign in, and confirm the identity the plan runs as**, `debate-admin`, as for the budget. The block
prints the role's name, not its account.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text | cut -d/ -f2
```
Success looks like a name starting `AWSReservedSSO_DebateBreakGlassAdmin`.

**The tfvars.** The root's `terraform.tfvars` lives in the main checkout and is gitignored. The
block copies it into the worktree unchanged, and prints a count, never an address.

**Operator command** (expected runtime under a minute)
Where: `$WT`
```bash
cd "$WT"
TFVARS="$MAIN/infrastructure/bootstrap/organization/terraform.tfvars"
if ! test -f "$TFVARS"; then
  echo "STOP: no terraform.tfvars in the main checkout's organization root: $TFVARS"
else
  cp "$TFVARS" infrastructure/bootstrap/organization/terraform.tfvars
  echo "model_budget_notification_emails lines: $(grep -c '^model_budget_notification_emails' infrastructure/bootstrap/organization/terraform.tfvars)"
fi
```
Success looks like `model_budget_notification_emails lines: 1` and no `STOP` line. `0` means the
model spend budget's tfvars block was never run: run it first, then this one again.

**The plan**, saved to a file, so what the apply applies is exactly what the PM read. The block
refuses a Wednesday, a Terraform override and AWS keys in the shell (keys in the environment win
over `AWS_PROFILE`).

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
ORG=infrastructure/bootstrap/organization
PLAN_TXT=/tmp/cost-allocation-tags-plan.txt
rm -f "$PLAN_TXT" "$ORG/cost-allocation-tags.tfplan"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  echo "STOP: it is Wednesday in Chicago, the cloud run's day; plan on another day"
elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS|AWS_ACCESS_KEY_ID=|AWS_SECRET_ACCESS_KEY=|AWS_SESSION_TOKEN=)'; then
  echo "STOP: a Terraform override or AWS keys are set in this shell"
elif ! grep -q '^model_budget_notification_emails' "$ORG/terraform.tfvars"; then
  echo "STOP: terraform.tfvars has no model_budget_notification_emails; run the tfvars block again"
else
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" init -input=false -no-color | tail -1
  AWS_PROFILE=debate-admin terraform -chdir="$ORG" plan -input=false -no-color -out=cost-allocation-tags.tfplan > "$PLAN_TXT" 2>&1
  tail -3 "$PLAN_TXT"
fi
grep -E '^No changes|^Plan:|^Error:|will be destroyed|must be replaced' "$PLAN_TXT"
```

**What to read, and what stops you.** The `grep` prints exactly
`No changes. Your infrastructure matches the configuration.`, and no `Plan:`, `Error:`,
`will be destroyed` or `must be replaced` line. A `Plan:` line stops you: a tag found Inactive
(someone reset it after 2026-10-30) shows as `1 to change`, and anything else is drift elsewhere in
the root; the PM decides before anything is applied. No `No changes` or `Plan:` line at all means the
plan failed or was refused: read the end of the file. Don't judge the plan by counting `aws_ssoadmin`
lines in the text: `Refreshing state...` and read lines name every permission set the root reads, and
they inflate a text count. The check below counts change entries in the plan's JSON instead.

**The plan checked against exactly that shape.** `PLAN OK` only when the plan holds the two tags,
each unchanged (or created, in a new account; or imported with nothing to change, as `v1-e05-t18`'s
plan did), each `Active`, and no other change and no other cost allocation tag. A tag that is
destroyed, replaced, updated or planned Inactive is refused. A change entry is any resource with an
action other than `no-op` or `read`, or one being imported. The check counts permission set, account
assignment and budget entries among them by type, and prints no account id and no address.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
AWS_PROFILE=debate-admin terraform -chdir=infrastructure/bootstrap/organization show -json cost-allocation-tags.tfplan > /tmp/cost-allocation-tags-plan.json
python3 -I - /tmp/cost-allocation-tags-plan.json <<'COSTTAGSPLAN'
import json, sys
plan = json.load(open(sys.argv[1]))
tags = {
    'module.cost_allocation_tags.aws_ce_cost_allocation_tag.this["Project"]': "Project",
    'module.cost_allocation_tags.aws_ce_cost_allocation_tag.this["Environment"]': "Environment",
}
resources = plan.get("resource_changes", [])
entries = [
    c for c in resources
    if c["change"]["actions"] not in (["no-op"], ["read"]) or c["change"].get("importing")
]
grants = sum(1 for c in entries if c["type"].startswith("aws_ssoadmin_"))
budgets = sum(1 for c in entries if c["type"].startswith("aws_budgets_"))
problems = []
others = sorted(
    c["address"] + " " + "/".join(c["change"]["actions"]) for c in resources
    if c["address"] not in tags and (c in entries or c["type"] == "aws_ce_cost_allocation_tag")
)
if others:
    problems.append("other changes: " + ", ".join(others))
how = []
for address, key in tags.items():
    found = [c for c in resources if c["address"] == address]
    if len(found) != 1:
        problems.append("the %s tag is in the plan %d times, not once" % (key, len(found)))
        continue
    change = found[0]["change"]
    actions = change["actions"]
    importing = change.get("importing")
    after = change.get("after") or {}
    if actions == ["no-op"] and not importing:
        how.append(key + " unchanged")
    elif actions == ["no-op"] and importing and importing.get("id") == key:
        how.append(key + " imported")
    elif actions == ["create"] and not importing:
        how.append(key + " created")
    else:
        problems.append("the %s tag is %s%s, not unchanged, imported unchanged or created" % (key, "/".join(actions), " on import" if importing else ""))
    if (after.get("tag_key"), after.get("status")) != (key, "Active"):
        problems.append("the %s tag is planned as %s %s" % (key, after.get("tag_key"), after.get("status")))
counts = "permission set or assignment changes: %d; budget changes: %d" % (grants, budgets)
if problems:
    print("PLAN NOT OK: " + " | ".join(problems) + " | " + counts)
else:
    print("PLAN OK: the two tags, %s, each Active; nothing else changes; %s" % (" and ".join(how), counts))
COSTTAGSPLAN
```
Success looks like one line, `PLAN OK: the two tags, Project unchanged and Environment unchanged,
each Active; nothing else changes; permission set or assignment changes: 0; budget changes: 0`.
`PLAN NOT OK` names what differs: send it to the PM and do not apply. A tag found Inactive reads
`the Environment tag is update, not unchanged, imported unchanged or created`; a tag the plan
destroys reads `the Project tag is delete, ...`. A plan in which neither tag appears at all reads
`the Project tag is in the plan 0 times, not once`: it is not a plan of this root. The plan check and
the plan's text both go to the PM.

**No apply follows.** A plan the check passes in this account has no changes, and the `no-op`
entries it found are the two tags in state. A `PLAN NOT OK`, or a `Plan:` line in the text, goes to
the PM, who decides what follows; never `-target`, and never change the tags in the console.

## Recurring checks

| When | What |
|---|---|
| Monthly | Budget emails arrived and the figures look like the work actually done |
| Monthly | `aws iam get-account-summary` still shows `AccountAccessKeysPresent = 0` |
| Quarterly | Identity Center users still match the adult maintainers; remove anyone who left |
| Quarterly | Every `debate-*` resource still carries `Project` and `Environment` tags — with no account boundary, an untagged resource is outside the environment separation |
| Quarterly | No non-debate resource in the account carries an `Environment` tag. The per-environment budgets filter on `Environment` alone, because AWS Budgets ORs values within a filter key and cannot AND two tag filters |
| After any apply | `terraform plan` reports no changes. A resource that always wants replacing (the cost anomaly monitor did) never accumulates the history it needs to work |
| When E05 lands | Recheck the ADR-0010 Bedrock table against the real ModelRouter routing config |
| After a new model's first billed call | Re-run [the counts](#counting-what-model-calls-are-billed-under) and add its service and usage types to the model spend budget's filter: until then the budget does not see that model |
| Before outside student data | Revisit the single-account decision ([ADR-0010](../adr/0010-primary-aws-region.md) revisit trigger) |

## What this baseline deliberately does not do

Owned by later tasks, not here:

- Remote Terraform state and the `envs/dev` + `envs/prod` roots — `v1-e29-t02-terraform-bootstrap`.
- Evidence buckets, the evidence KMS key, and the least-privilege operator permission set that
  `debate-prod` will eventually use — `v1-e29-t03-evidence-buckets`.
- GitHub OIDC deploy roles — `v2-e10-t03`. Until they exist, CI never touches AWS.
- V2 KMS/Secrets Manager (`v2-e10-t04`) and networking (`v2-e10-t05`).
