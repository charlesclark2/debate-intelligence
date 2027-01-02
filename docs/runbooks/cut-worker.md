<!-- docs-index: Standing up the tub's cut worker in dev and then prod: the two applies, the provider keys, the image, the read-back, the coach's cutting permissions, the 90 days a cut is kept, the Anthropic key and its check, the order of the deploys, which commit is deployed and what it selects with, a trial cut in dev, one cut past the coach's own limit, a made-up student's cut that the coach sees, prod's one read of dev for the page of spending, the table of how the site is used and its two exact plans for prod, stopping one student's cutting from the site and its check in dev, later deploys and rollback -->
# Runbook: the tub's cut worker

**No step here redeploys the tub's own function, `debate-<env>-tub`.** `dev` carries the search index's
format 5 (`v1-e39-t35`), and a tub deployed from it waits until the PM clears
[the move to format 5](evidence-search.md#moving-the-index-to-format-5). So never run
`scripts/tub_deploy.sh` as part of this. The tub's *role* changes here, and later
[three of its settings](#the-coachs-cutting-commands-and-their-permissions-v1-e42-t09), and neither needs a deploy.
Once both functions exist, a change that needs both deployed follows [one order](#the-order-of-the-deploys), and the
tub's own deploy is [its runbook's](evidence-search.md).

**Nothing here is done on a Wednesday**, the weekly caselist run's day. The blocks that change
something, and the deploy script, refuse that day.

The cut worker is the function that cuts one card for a student's request on the tub. Decision:
[ADR-0021](../adr/0021-students-cut-a-card-on-the-tub.md). Spec:
[`v1-e42-t08-the-cut-worker-in-aws`](../../plan_specs/v1/e42-student-web-card-cutting/t08-the-cut-worker-in-aws.yaml).
Module: [`infrastructure/modules/tub_cut`](../../infrastructure/modules/tub_cut/README.md). Every step is
an operator's: CI has no AWS credentials, and an agent session never plans, applies or deploys.

No student can start a cut after this runbook. The `/cut` route stays closed until `v1-e42-t09` is applied
([its section](#the-coachs-cutting-commands-and-their-permissions-v1-e42-t09)), the coach's switch is off
until it is set, and nobody sees the page without the coach's grant.

**Before cutting is ever turned on, the deployed worker must come from a build that has `v1-e42-t03`**
([how to check](#which-commit-the-deployed-worker-is-from)). An older image does not read the switch, and it
never gives back what a job did not spend, so every cut would count at $0.75.

**That build must also have `v1-e09-t43`,** which joins a cut's passages. An older image can leave text out
between a card's first and last words, which NSDA and WDCA rules do not allow.

**What the worker selects with** (the coach, 2026-12-29). LD debaters start on `card.select` 1.1.0, the version both
environments have. This replaces the coach's choice of 2026-12-25 to wait for a newer one. About 1 cut in 5 joined two
separate passages in testing, and a debater can't save such a card (`v1-e42-t22`). It is weaker on Policy, and the site can't
hold an account to one event, so the coach tells debaters which cards to cut. Another version needs the coach's word first.
The choice turns nothing on: [the order of the deploys](#the-order-of-the-deploys) still ends with the PM's word.

## What this builds

| | dev | prod |
|---|---|---|
| Function, image repository, role, job table, log group (30 days) | `debate-dev-tub-cut` | `debate-prod-tub-cut` |
| Result bucket, emptied after 90 days (7 until [`v1-e42-t23`'s apply](#the-coach-sees-students-cuts-v1-e42-t23)) | `debate-dev-tub-cuts-a7508de8` | `debate-prod-tub-cuts-a7508de8` |
| Provider keys, under `/debate-<env>-tub-cut/` | `openalex-key`, `api-data-gov-key` and, from `v1-e42-t14`, `anthropic-key` | The same three |
| Deployed with | `debate-dev-tub-deployer` | `debate-prod-tub-deployer` |

Terraform makes everything but the function first, because a function needs an image and an image needs a
repository. The deploy script pushes the image, and a second apply creates the function from it.

## The order

| Step | What | Runs as |
|---|---|---|
| [Before you start](#before-you-start) | The checkout, the sign-in, Lambda's allowance | you |
| [1](#step-1--plan-dev-without-the-function) | Plan dev without the function; **the PM reads it** | `debate-admin` |
| [2](#step-2--apply-that-plan) | Apply that plan | `debate-admin` |
| [3](#step-3--store-the-two-provider-keys) | The coach stores the two provider keys | `debate-admin` |
| [4](#step-4--build-and-push-the-image) | Build the image, then push it | `debate-dev-tub-deployer` |
| [5](#step-5--name-the-image-and-plan-the-function) | Name the image, and plan the function; **the PM reads it** | `debate-admin` |
| [6](#step-6--apply-the-function) | Apply the function | `debate-admin` |
| [7](#step-7--read-it-back) | The read-back, the settings and the roles | both |
| [Prod](#prod) | The same seven steps, after the promotion, from a `main` worktree | |
| [The coach's cutting permissions](#the-coachs-cutting-commands-and-their-permissions-v1-e42-t09) | Later, once each in dev and prod: one plan the PM reads, its apply and its read-back | `debate-admin`, then `debate-<env>-tub-accounts` |
| [The coach sees students' cuts](#the-coach-sees-students-cuts-v1-e42-t23) | Later, once in dev, **after** the new tub: one plan the PM reads, its apply and its read-back. Prod gets it with the Anthropic key's plan, **before** its tub | `debate-admin` |
| [The Anthropic key](#the-anthropic-key-v1-e42-t14) | Later, once each in dev and prod: one plan the PM reads, its apply, the spending limits, the key and its check | `debate-admin`, the coach in the Claude Console, then `debate-<env>-tub-deployer` |
| [What cuts cost](#what-cuts-cost-and-how-many-cards-v1-e42-t29) | Later, in both: the check after the deploys. Prod's apply is in the next row's plan | the coach, `debate-admin` |
| [Where finds end](#where-finds-end-and-what-they-take-v1-e43-t02) | Later, in both: the web's lines of counts, saved at least every four weeks | `debate-admin` |
| [How the site is used](#how-the-site-is-used-v1-e42-t30) | Dev: done on 2027-01-01. Prod: later, once, **before** the new tub: one plan the PM reads and its apply. Then the check, in dev | `debate-admin`, `debate-dev-tub-accounts` |
| [Feature requests](#feature-requests-v1-e42-t31) | Dev: done on 2027-01-01. Prod: later, once, **before** the new tub: one plan the PM reads and its apply. Then the check, in dev | `debate-admin`, `debate-dev-tub-accounts` |
| [Reviews of the site](#reviews-of-the-site-v1-e42-t32) | Dev: done on 2027-01-01. Prod: later, once, **before** the new tub: one plan the PM reads and its apply. | `debate-admin`, `debate-dev-tub-accounts` |
| [The order of the deploys](#the-order-of-the-deploys) | Later, in each environment, every time the tub or the worker is deployed for web cutting | the coach, `debate-<env>-tub-deployer`, `debate-admin` |
| [Which commit is deployed](#which-commit-the-deployed-worker-is-from), and what it selects with | Before cutting is turned on, every time | `debate-admin` |
| [A trial cut in dev](#a-trial-cut-in-dev) | The coach cuts one card, turns cutting off, and takes it off the list | the coach, `debate-admin` |
| [A made-up student's cut](#the-coach-sees-a-made-up-students-cut-in-dev) | Once in dev, for `v1-e42-t23`: the coach sees it, the student removes it, and the coach still sees it | the coach, `debate-dev-tub-accounts`, `debate-admin` |

## Before you start

`WT` is a checkout of `dev` with `v1-e42-t08` merged, and with the `owner.auto.tfvars` of the checkout
that last applied dev ([how to copy it](evidence-search.md#before-you-start)).
It may be on no branch, as a worktree kept for deploys is, so the blocks move it to `origin/dev`'s newest
commit instead of pulling.

**Operator command** (expected runtime ~1 min)
Where: your Mac
```bash
WT=/path/to/your/dev/checkout
cd "$WT"
git fetch origin dev --quiet && git switch --quiet --detach origin/dev && git log --oneline -1
test -f infrastructure/envs/dev/tub_cut.tf && echo "ok: $(git branch --show-current) at $(git rev-parse --short HEAD)" || echo "STOP: this checkout does not hold v1-e42-t08"
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text
aws lambda get-account-settings --profile debate-admin --region us-east-1 --query AccountLimit.UnreservedConcurrentExecutions --output text
```
Success looks like `ok: dev at <commit>`, an ARN containing `AWSReservedSSO_DebateBreakGlassAdmin`, and a
number of at least `103`: the worker reserves 3 executions, and Lambda keeps 100 unreserved. Below 103,
step 6 would fail: [raise the allowance](evidence-search.md#before-you-start) first.

## Step 1 — Plan dev without the function

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`
```bash
cd "$WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif ! test -f infrastructure/envs/dev/tub_cut.tf; then echo "STOP: this checkout does not hold v1-e42-t08"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/dev/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; elif grep -q '^tub_cut_image_digest' infrastructure/envs/dev/owner.auto.tfvars; then echo "STOP: owner.auto.tfvars already names a cut worker image"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev plan -input=false -no-color -out=cut-worker.tfplan > /tmp/cut-worker-dev-plan.txt && grep '^Plan:' /tmp/cut-worker-dev-plan.txt && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev show -json cut-worker.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | if $c.actions == ["create"] then "create \(.address)" else "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))" end'; fi
```
Success looks like `Plan: 17 to add, 3 to change, 0 to destroy.` and then these lines, in any order:

```text
create module.tub_cut.aws_cloudwatch_log_group.worker
create module.tub_cut.aws_dynamodb_table.jobs
create module.tub_cut.aws_ecr_lifecycle_policy.worker
create module.tub_cut.aws_ecr_repository.worker
create module.tub_cut.aws_iam_role.worker
create module.tub_cut.aws_iam_role_policies_exclusive.worker
create module.tub_cut.aws_iam_role_policy.worker
create module.tub_cut.aws_iam_role_policy_attachments_exclusive.worker
create module.tub_cut.aws_s3_bucket.results
create module.tub_cut.aws_s3_bucket_lifecycle_configuration.results
create module.tub_cut.aws_s3_bucket_ownership_controls.results
create module.tub_cut.aws_s3_bucket_policy.results
create module.tub_cut.aws_s3_bucket_public_access_block.results
create module.tub_cut.aws_s3_bucket_server_side_encryption_configuration.results
create module.tub_cut.aws_s3_bucket_versioning.results
create module.tub_cut.aws_ssm_parameter.provider_key["api-data-gov-key"]
create module.tub_cut.aws_ssm_parameter.provider_key["openalex-key"]
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_ssoadmin_permission_set.deployer[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.deployer[0]: inline_policy
```

Both environments were built from these lines in December 2026. A new one, built after `v1-e42-t14`, has the third
key's too, `create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]`, and says `18 to add`.

**Send the PM those lines and the file `/tmp/cut-worker-dev-plan.txt`, and wait for the PM's word.** The
file is the whole plan, with both roles' policies written out. It holds your account id and no key.

**Stop at anything else**, and say so to the PM:

* `module.evidence_search.aws_lambda_function.pilot` in the list. That is the tub's own function, which
  nothing here changes.
* A `delete`, or an account assignment. `owner.auto.tfvars` is missing or stale.
* Any other resource. `dev` holds another task's change that is not applied yet.

## Step 2 — Apply that plan

After the PM's word, and not on a Wednesday.

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev apply -input=false cut-worker.tfplan && rm infrastructure/envs/dev/cut-worker.tfplan; fi
```
Success looks like `Apply complete! Resources: 17 added, 3 changed, 0 destroyed.` If the plan is stale, or
the apply stops partway, do step 1 again and have the new plan read. Never apply an old plan file twice.

## Step 3 — Store the two provider keys

The coach does this, with an OpenAlex key and an api.data.gov key. Terraform made both parameters with a
placeholder, and reads neither back, so a key stored here is never in its state. The function below takes a
key without showing it, and passes it through a file only you can read, which it deletes. The key is never
on a command line or in your shell history. **Never paste a key into a chat, a report or a file in the
repository.**

Paste this first. It prints nothing. [The Anthropic key](#the-anthropic-key-v1-e42-t14) is stored with it too, in its own
section and after its spending limit is set. For that key it also refuses one that is not a Claude Console key, and the
one your own command line uses.

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere
```bash
store_cut_worker_key() {
  local parameter="/debate-$1-tub-cut/$2" key key_file
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday; store the keys tomorrow"; return 1; fi
  printf 'Paste the key for %s, then press Return. Nothing is shown: ' "$parameter"
  read -rs key < /dev/tty
  echo
  case "$key" in
    "" | *[[:space:]]* | *placeholder*) echo "STOP: that is empty, has a space in it, or is the placeholder. Nothing was stored."; return 1 ;;
  esac
  if [ "$2" = anthropic-key ]; then
    case "$key" in
      sk-ant-*) ;;
      *) echo "STOP: a Claude Console key starts with sk-ant-, and that does not. Nothing was stored."; return 1 ;;
    esac
  fi
  key_file=$(mktemp) && printf '%s' "$key" > "$key_file"
  unset key
  if [ "$2" = anthropic-key ] && grep -qFf "$key_file" ~/.debate-research/dev.env ~/.debate-research/prod.env 2> /dev/null; then
    rm -f "$key_file"
    echo "STOP: that is the command line's key, from ~/.debate-research. The worker has one of its own. Nothing was stored."
    return 1
  fi
  aws ssm put-parameter --profile debate-admin --region us-east-1 --name "$parameter" \
    --type SecureString --overwrite --value "file://${key_file}" --query Version --output text
  rm -f "$key_file"
}
```

Then each key, one block at a time.

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
store_cut_worker_key dev openalex-key
```

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
store_cut_worker_key dev api-data-gov-key
```
Success looks like `2` after each: the placeholder was version 1.

**Operator command** (expected runtime seconds; prints no key)
Where: your Mac, anywhere
```bash
for KEY in openalex-key api-data-gov-key; do
  aws ssm get-parameter --profile debate-admin --region us-east-1 --name "/debate-dev-tub-cut/${KEY}" --with-decryption \
    --query "[Parameter.Name, Parameter.Version, contains(Parameter.Value, 'placeholder'), length(Parameter.Value)]" --output text
done
```
Success looks like two lines, each with the parameter's name, `2`, `False` (it is not the placeholder) and
the key's length. Check each length against the key you were given.

The worker runs without these two keys. OpenAlex then allows fewer searches, and GovInfo is not asked. **To
change a key later**, repeat this step. The worker reads them at the start of every job, so there is
nothing to deploy.

## Step 4 — Build and push the image

Docker Desktop must be running. First the rehearsal, which builds the image and makes no AWS call.

**Operator command** (expected runtime ~5 min the first time, while Docker pulls the base image)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_cut_deploy.sh dev --dry-run
```
Success looks like `Dry run complete. debate-dev-tub-cut:<commit> built; nothing was pushed and no AWS call
was made.`

A tag ending `-uncommitted-<time>` means the checkout has changes of its own. Find out what they are before
you push.

**Operator command** (expected runtime ~3 min)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
scripts/tub_cut_deploy.sh dev
```
Success looks like `pushed: <account>.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub-cut@sha256:<64 hex
digits>`, and then a line to copy:

```text
The image is in debate-dev-tub-cut's repository, and the function does not exist yet.
    tub_cut_image_digest = "sha256:<the same 64 digits>"
```

## Step 5 — Name the image, and plan the function

Put the digest step 4 printed in `DIGEST`.

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
DIGEST='sha256:the-64-hex-digits-the-deploy-printed'
if ! printf '%s' "$DIGEST" | grep -qE '^sha256:[0-9a-f]{64}$'; then echo "STOP: DIGEST is not sha256: and 64 hex digits"; elif grep -q '^tub_cut_image_digest' infrastructure/envs/dev/owner.auto.tfvars; then echo "STOP: owner.auto.tfvars already names a cut worker image"; else printf '\ntub_cut_image_digest = "%s"\n' "$DIGEST" >> infrastructure/envs/dev/owner.auto.tfvars && terraform fmt infrastructure/envs/dev && grep '^tub_cut_image_digest' infrastructure/envs/dev/owner.auto.tfvars; fi
```
Success looks like that one line with the digest in it. **Keep the line from now on.** A later plan without
it would destroy the function, so copy it with the rest of `owner.auto.tfvars` to every checkout that
applies dev.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`
```bash
cd "$WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif ! test -f infrastructure/envs/dev/tub_cut.tf; then echo "STOP: this checkout does not hold v1-e42-t08"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/dev/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; elif [ "$(grep -cE '^tub_cut_image_digest += "sha256:[0-9a-f]{64}"$' infrastructure/envs/dev/owner.auto.tfvars)" != 1 ]; then echo "STOP: owner.auto.tfvars does not hold the digest line once"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev plan -input=false -no-color -out=cut-worker-function.tfplan > /tmp/cut-worker-function-dev-plan.txt && grep '^Plan:' /tmp/cut-worker-function-dev-plan.txt && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev show -json cut-worker-function.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | if $c.actions == ["create"] then "create \(.address)" else "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))" end'; fi
```
Success looks like `Plan: 2 to add, 0 to change, 0 to destroy.` and these two lines:

```text
create module.tub_cut.aws_lambda_function.worker[0]
create module.tub_cut.aws_lambda_function_event_invoke_config.worker[0]
```
**Send the PM those lines and `/tmp/cut-worker-function-dev-plan.txt`, and wait for the PM's word.** Stop
at anything else.

## Step 6 — Apply the function

After the PM's word, and not on a Wednesday.

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev apply -input=false cut-worker-function.tfplan && rm infrastructure/envs/dev/cut-worker-function.tfplan; fi
```
Success looks like `Apply complete! Resources: 2 added, 0 changed, 0 destroyed.`

## Step 7 — Read it back

**The worker starts.** This invokes it with a job id that no job has. It shows that the image starts, that
its settings are ones a web cut may run with, and that its role reaches the job table. It reads no key,
searches nothing and calls no model, so it spends nothing.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_cut_deploy.sh dev --read-back
```
Success looks like `{"outcome": "not-claimed"}` and `Read back: debate-dev-tub-cut starts, and claimed
nothing.` For anything else, read the log group `debate-dev-tub-cut` and take it to the PM.

**Its settings.**

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-dev-tub-cut \
  --query '[MemorySize,Timeout,Architectures[0],LastUpdateStatus]' --output text
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-dev-tub-cut \
  --query "join(', ', sort(keys(Environment.Variables)))" --output text
aws lambda get-function-concurrency --profile debate-admin --region us-east-1 --function-name debate-dev-tub-cut --query ReservedConcurrentExecutions --output text
aws lambda get-function-event-invoke-config --profile debate-admin --region us-east-1 --function-name debate-dev-tub-cut \
  --query '[MaximumRetryAttempts,MaximumEventAgeInSeconds]' --output text
aws dynamodb describe-table --profile debate-admin --region us-east-1 --table-name debate-dev-tub-cut \
  --query "Table.GlobalSecondaryIndexes[].[IndexName,IndexStatus,Projection.ProjectionType,join(', ', KeySchema[].AttributeName)]" --output text
aws dynamodb describe-time-to-live --profile debate-admin --region us-east-1 --table-name debate-dev-tub-cut \
  --query 'TimeToLiveDescription.[AttributeName,TimeToLiveStatus]' --output text
```
Success looks like these six lines, with tabs between the values. `ENABLING` in the last is right for the
first hour.

```text
2048 900 arm64 Successful
TUB_AUDIT_LOG_GROUP, TUB_CUT_ANTHROPIC_KEY_PARAMETER, TUB_CUT_API_DATA_GOV_KEY_PARAMETER, TUB_CUT_FILES_ROOT, TUB_CUT_OPENALEX_KEY_PARAMETER, TUB_CUT_RESULT_BUCKET, TUB_CUT_TABLE
3
0 600
owner-created-at ACTIVE KEYS_ONLY owner, created_at
expires_at ENABLED
```
`TUB_CUT_ANTHROPIC_KEY_PARAMETER` is there once [the Anthropic key's apply](#the-anthropic-key-v1-e42-t14) is done. A name
starting `DEBATE_` in the second line is wrong: stop, and tell the PM.

**The two roles**, by IAM's simulator, which performs no action.

**Operator command** (expected runtime ~1 min; read-only)
Where: your Mac, anywhere
```bash
check_cut_worker_roles() {
  local env="$1" account tub worker deployer table index evidence
  account=$(aws sts get-caller-identity --profile debate-admin --query Account --output text) || return 1
  tub="arn:aws:iam::${account}:role/debate-${env}-tub-function"
  worker="arn:aws:iam::${account}:role/debate-${env}-tub-cut"
  table="arn:aws:dynamodb:us-east-1:${account}:table/debate-${env}-tub-cut"
  index="${table}/index/owner-created-at"
  evidence="arn:aws:s3:::debate-${env}-evidence-a7508de8"
  decide() {
    local decision
    decision=$(aws iam simulate-principal-policy --profile debate-admin --policy-source-arn "$2" --action-names "$3" \
      --resource-arns "$4" --query 'EvaluationResults[0].EvalDecision' --output text)
    [ "$decision" = "$1" ] && echo "ok    ${2##*/} $3: $decision" || echo "WRONG ${2##*/} $3 on $4: $decision, not $1"
  }
  decide allowed "$tub" dynamodb:PutItem "$table"
  decide allowed "$tub" dynamodb:Query "$index"
  decide allowed "$tub" lambda:InvokeFunction "arn:aws:lambda:us-east-1:${account}:function:debate-${env}-tub-cut"
  decide implicitDeny "$tub" dynamodb:Query "$table"
  decide implicitDeny "$tub" dynamodb:Scan "$table"
  decide implicitDeny "$tub" dynamodb:DeleteItem "$table"
  decide implicitDeny "$tub" s3:DeleteObject "arn:aws:s3:::debate-${env}-tub-cuts-a7508de8/jobs/example/card.json"
  decide implicitDeny "$tub" s3:DeleteObject "${evidence}/raw/example/file.docx"
  decide implicitDeny "$tub" bedrock:InvokeModel '*'
  decide allowed "$worker" dynamodb:UpdateItem "$table"
  decide allowed "$worker" logs:PutLogEvents "arn:aws:logs:us-east-1:${account}:log-group:debate-${env}-tub-audit:log-stream:example"
  decide implicitDeny "$worker" dynamodb:Query "$index"
  decide implicitDeny "$worker" s3:GetObject "${evidence}/raw/example/file.docx"
  decide implicitDeny "$worker" s3:ListBucket "$evidence"
  decide implicitDeny "$worker" cognito-idp:ListUsers '*'
  decide implicitDeny "$worker" logs:DeleteLogStream '*'
}
check_cut_worker_roles dev
```
Success looks like sixteen lines that start `ok`. A line that starts `WRONG` means a role is wider or
narrower than ADR-0021's: stop, and tell the PM. One case is expected, in dev alone: until
[the 90 days](#the-coach-sees-students-cuts-v1-e42-t23) are applied there, the lines for `dynamodb:DeleteItem` and for
`s3:DeleteObject` on a cut's file say `WRONG` and `allowed`.

Dev is done. Record it in [What to record](#what-to-record).

## Prod

Prod follows the same steps, after dev's are done and `v1-e42-t08` has been promoted to `main`
([the promotion](dev-to-main-promotion.md)). `MAIN_WT` is a clean `main` worktree with prod's
`owner.auto.tfvars`. The deploy script refuses any other checkout for prod.

**Operator command** (expected runtime ~1 min)
Where: your Mac
```bash
MAIN_WT=/path/to/your/main/worktree
cd "$MAIN_WT"
git pull --ff-only
test -f infrastructure/envs/prod/tub_cut.tf && echo "ok: $(git branch --show-current) at $(git rev-parse --short HEAD)" || echo "STOP: this checkout does not hold v1-e42-t08"
git status --short
aws sso login --sso-session debate
aws lambda get-account-settings --profile debate-admin --region us-east-1 --query AccountLimit.UnreservedConcurrentExecutions --output text
```
Success looks like `ok: main at <commit>`, nothing from `git status`, and a number of at least `103`.

**Step 1, the plan without the function.**

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif ! test -f infrastructure/envs/prod/tub_cut.tf; then echo "STOP: this checkout does not hold v1-e42-t08"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/prod/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; elif grep -q '^tub_cut_image_digest' infrastructure/envs/prod/owner.auto.tfvars; then echo "STOP: owner.auto.tfvars already names a cut worker image"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color -out=cut-worker.tfplan > /tmp/cut-worker-prod-plan.txt && grep '^Plan:' /tmp/cut-worker-prod-plan.txt && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod show -json cut-worker.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | if $c.actions == ["create"] then "create \(.address)" else "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))" end'; fi
```
Success looks like dev's plan with prod's names: `Plan: 17 to add, 3 to change, 0 to destroy.` and the same
twenty lines. **One more line may be there**: until `v1-e39-t37` is applied to prod, the plan also holds its
change to the tub's temporary storage, and then says `4 to change`:

```text
update module.evidence_search.aws_lambda_function.pilot: ephemeral_storage
```
That is a setting, not a deploy, and the PM says whether it goes in this apply
([its section](evidence-search.md#raising-the-functions-temporary-storage-to-10240-mb-v1-e39-t37)). Any
other setting of that function is a stop, and so is everything step 1 lists for dev. **Send the PM the lines
and `/tmp/cut-worker-prod-plan.txt`, and wait for the PM's word.**

**Step 2, the apply**, not on a Wednesday.

**Operator command** (expected runtime ~2 min)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod apply -input=false cut-worker.tfplan && rm infrastructure/envs/prod/cut-worker.tfplan; fi
```
Success looks like `Apply complete! Resources: 17 added, 3 changed, 0 destroyed.`, or `4 changed` with
`v1-e39-t37`'s.

**Step 3, the keys.** Paste [dev's function](#step-3--store-the-two-provider-keys) again if this is a new
terminal. Then each key, one block at a time.

**Operator command** (expected runtime seconds)
Where: the terminal that holds the function
```bash
store_cut_worker_key prod openalex-key
```

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
store_cut_worker_key prod api-data-gov-key
```

**Operator command** (expected runtime seconds; prints no key)
Where: your Mac, anywhere
```bash
for KEY in openalex-key api-data-gov-key; do
  aws ssm get-parameter --profile debate-admin --region us-east-1 --name "/debate-prod-tub-cut/${KEY}" --with-decryption \
    --query "[Parameter.Name, Parameter.Version, contains(Parameter.Value, 'placeholder'), length(Parameter.Value)]" --output text
done
```
Success looks like dev's: version `2`, `False` and the length, twice.

**Step 4, the image.** The rehearsal, then the push.

**Operator command** (expected runtime ~5 min)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
scripts/tub_cut_deploy.sh prod --dry-run
```
Success looks like `clean, on main, and equal to origin/main.` and `Dry run complete.`

**Operator command** (expected runtime ~3 min)
Where: `$MAIN_WT`, not on a Wednesday
```bash
cd "$MAIN_WT"
scripts/tub_cut_deploy.sh prod
```
Success looks like `pushed:` with `debate-prod-tub-cut@sha256:` and the `tub_cut_image_digest` line.

**Step 5, the digest line and the plan.** Prod's own digest, never dev's.

**Operator command** (expected runtime seconds)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
DIGEST='sha256:the-64-hex-digits-the-deploy-printed'
if ! printf '%s' "$DIGEST" | grep -qE '^sha256:[0-9a-f]{64}$'; then echo "STOP: DIGEST is not sha256: and 64 hex digits"; elif grep -q '^tub_cut_image_digest' infrastructure/envs/prod/owner.auto.tfvars; then echo "STOP: owner.auto.tfvars already names a cut worker image"; else printf '\ntub_cut_image_digest = "%s"\n' "$DIGEST" >> infrastructure/envs/prod/owner.auto.tfvars && terraform fmt infrastructure/envs/prod && grep '^tub_cut_image_digest' infrastructure/envs/prod/owner.auto.tfvars; fi
```

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif ! test -f infrastructure/envs/prod/tub_cut.tf; then echo "STOP: this checkout does not hold v1-e42-t08"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/prod/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; elif [ "$(grep -cE '^tub_cut_image_digest += "sha256:[0-9a-f]{64}"$' infrastructure/envs/prod/owner.auto.tfvars)" != 1 ]; then echo "STOP: owner.auto.tfvars does not hold the digest line once"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color -out=cut-worker-function.tfplan > /tmp/cut-worker-function-prod-plan.txt && grep '^Plan:' /tmp/cut-worker-function-prod-plan.txt && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod show -json cut-worker-function.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | if $c.actions == ["create"] then "create \(.address)" else "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))" end'; fi
```
Success looks like `Plan: 2 to add, 0 to change, 0 to destroy.` and dev's two lines. **Send the PM the lines
and `/tmp/cut-worker-function-prod-plan.txt`, and wait for the PM's word.**

**Step 6, the function**, not on a Wednesday.

**Operator command** (expected runtime ~2 min)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod apply -input=false cut-worker-function.tfplan && rm infrastructure/envs/prod/cut-worker-function.tfplan; fi
```
Success looks like `Apply complete! Resources: 2 added, 0 changed, 0 destroyed.`

**Step 7, the read-back, the settings and the roles.**

**Operator command** (expected runtime ~1 min)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
scripts/tub_cut_deploy.sh prod --read-back
```
Success looks like `{"outcome": "not-claimed"}`.

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-prod-tub-cut \
  --query '[MemorySize,Timeout,Architectures[0],LastUpdateStatus]' --output text
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-prod-tub-cut \
  --query "join(', ', sort(keys(Environment.Variables)))" --output text
aws lambda get-function-concurrency --profile debate-admin --region us-east-1 --function-name debate-prod-tub-cut --query ReservedConcurrentExecutions --output text
aws lambda get-function-event-invoke-config --profile debate-admin --region us-east-1 --function-name debate-prod-tub-cut \
  --query '[MaximumRetryAttempts,MaximumEventAgeInSeconds]' --output text
aws dynamodb describe-table --profile debate-admin --region us-east-1 --table-name debate-prod-tub-cut \
  --query "Table.GlobalSecondaryIndexes[].[IndexName,IndexStatus,Projection.ProjectionType,join(', ', KeySchema[].AttributeName)]" --output text
aws dynamodb describe-time-to-live --profile debate-admin --region us-east-1 --table-name debate-prod-tub-cut \
  --query 'TimeToLiveDescription.[AttributeName,TimeToLiveStatus]' --output text
```
Success looks like dev's six lines.

**Operator command** (expected runtime ~1 min; read-only)
Where: your Mac, anywhere
```bash
check_cut_worker_roles() {
  local env="$1" account tub worker deployer table index evidence
  account=$(aws sts get-caller-identity --profile debate-admin --query Account --output text) || return 1
  tub="arn:aws:iam::${account}:role/debate-${env}-tub-function"
  worker="arn:aws:iam::${account}:role/debate-${env}-tub-cut"
  table="arn:aws:dynamodb:us-east-1:${account}:table/debate-${env}-tub-cut"
  index="${table}/index/owner-created-at"
  evidence="arn:aws:s3:::debate-${env}-evidence-a7508de8"
  decide() {
    local decision
    decision=$(aws iam simulate-principal-policy --profile debate-admin --policy-source-arn "$2" --action-names "$3" \
      --resource-arns "$4" --query 'EvaluationResults[0].EvalDecision' --output text)
    [ "$decision" = "$1" ] && echo "ok    ${2##*/} $3: $decision" || echo "WRONG ${2##*/} $3 on $4: $decision, not $1"
  }
  decide allowed "$tub" dynamodb:PutItem "$table"
  decide allowed "$tub" dynamodb:Query "$index"
  decide allowed "$tub" lambda:InvokeFunction "arn:aws:lambda:us-east-1:${account}:function:debate-${env}-tub-cut"
  decide implicitDeny "$tub" dynamodb:Query "$table"
  decide implicitDeny "$tub" dynamodb:Scan "$table"
  decide implicitDeny "$tub" dynamodb:DeleteItem "$table"
  decide implicitDeny "$tub" s3:DeleteObject "arn:aws:s3:::debate-${env}-tub-cuts-a7508de8/jobs/example/card.json"
  decide implicitDeny "$tub" s3:DeleteObject "${evidence}/raw/example/file.docx"
  decide implicitDeny "$tub" bedrock:InvokeModel '*'
  decide allowed "$worker" dynamodb:UpdateItem "$table"
  decide allowed "$worker" logs:PutLogEvents "arn:aws:logs:us-east-1:${account}:log-group:debate-${env}-tub-audit:log-stream:example"
  decide implicitDeny "$worker" dynamodb:Query "$index"
  decide implicitDeny "$worker" s3:GetObject "${evidence}/raw/example/file.docx"
  decide implicitDeny "$worker" s3:ListBucket "$evidence"
  decide implicitDeny "$worker" cognito-idp:ListUsers '*'
  decide implicitDeny "$worker" logs:DeleteLogStream '*'
}
check_cut_worker_roles prod
```
Success looks like sixteen lines that start `ok`. Prod has no exception: a line that says a delete is `allowed` means that
prod was applied from a `main` without `v1-e42-t23`. Stop, and tell the PM.

## The coach's cutting commands, and their permissions (`v1-e42-t09`)

One apply in each environment. It lets the coach's `tub cutting` and `tub users` commands do what they now do,
and it tells the tub where the job table, the results and the worker are. **It turns nothing on.** Afterwards
the switch is still unset, which means off, and nobody is in the new `card-cutting` group.

**What comes first, in dev:**

1. `v1-e42-t09` is merged. It merges only after the key replacement and promotion of 2026-12-26.
2. Both of the cut worker's applies ([steps 2 and 6](#the-order)) are done.
3. `v1-e39-t38`'s sitting is done ([its section](evidence-search.md)): the cookie keys have left Terraform's
   state.

If 2 or 3 is not done, its changes are in this plan too, and the block below refuses it.

**Never on a Wednesday**, the plan included.

**Until the apply is done,** the new `tub users remove` refuses, and changes nothing. `disable` still works, so
that is the way to stop an account in the meantime. `list` shows nobody with cutting.

### The two functions

Paste each block once in a new terminal. They print nothing and do nothing.

The first makes the plan. The saved plan holds secrets in the clear, so only your user can read it. Its JSON is
read from a pipe and is never a file. If the plan is not exactly one that is expected, or you interrupt it, the
saved plan is deleted.

**What it expects, since `v1-e42-t23`.** In dev, where these permissions are applied, the
[Anthropic key](#the-anthropic-key-v1-e42-t14)'s three changes. In prod, ten since `v1-e42-t30`: these permissions' five, the key's three,
[the 90 days](#the-coach-sees-students-cuts-v1-e42-t23) of the result files, and
[the table of how the site is used](#how-the-site-is-used-v1-e42-t30). [Feature requests](#feature-requests-v1-e42-t31) and
[reviews](#reviews-of-the-site-v1-e42-t32) add no line, so the last line names each task whose permissions the plan holds. It refuses anything else. It refuses a `main`
that does not hold `v1-e42-t23`, which would give prod's tub a permission to delete, and one that does not hold `v1-e42-t30`.

**The function's memory, since `v1-e39-t44`.** That task takes the tub's function from 2,048 to 4,096 MB. It adds no line: the line
of `aws_lambda_function.pilot` ends `environment, memory_size`, and the last line says that the plan holds it. Any other size is refused.

**Operator command** (expected runtime seconds)
Where: your Mac, the terminal the blocks below use
```bash
cutting_access_plan() (
  set -o pipefail
  umask 077
  root="infrastructure/envs/$1"
  saved="${root}/cutting-access.tfplan"
  text="/tmp/cutting-access-$1-plan.txt"
  keep_it=no
  ended() { trap '' INT TERM HUP; [ "$keep_it" = yes ] || rm -f "$saved"; }
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  trap ended EXIT
  trap 'echo "STOP: interrupted. Nothing has changed, and no saved plan is kept." >&2; exit 130' INT TERM HUP
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; plan tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if [ "$1" = prod ] && [ "$(git branch --show-current)" != main ]; then echo "STOP: prod is planned from a main worktree"; exit 1; fi
  if ! grep -q '"aws_cognito_user_group" "card_cutting"' infrastructure/modules/evidence_search/user_pool.tf; then echo "STOP: this checkout does not hold v1-e42-t09"; exit 1; fi
  if ! grep -q '"anthropic-key"' infrastructure/modules/tub_cut/parameters.tf; then echo "STOP: this checkout does not hold v1-e42-t14"; exit 1; fi
  if [ "$1" = prod ] && grep -q '"DeleteACutJob"' infrastructure/modules/evidence_search/main.tf; then echo "STOP: this main does not hold v1-e42-t23, and an apply from it would give prod's tub a permission to delete cuts. Wait for the promotion that carries it"; exit 1; fi
  if [ "$1" = prod ] && ! test -f infrastructure/modules/evidence_search/activity_table.tf; then echo "STOP: this main does not hold v1-e42-t30, whose table is in the plan expected here. Use the copy of this section that is in that main"; exit 1; fi
  if ! grep -qE '^ +value_wo_version += 1$' infrastructure/modules/evidence_search/parameters.tf; then echo "STOP: this checkout is older than v1-e39-t38, and an apply from it would write over the cookie keys"; exit 1; fi
  if [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' "${root}/owner.auto.tfvars")" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; exit 1; fi
  if [ "$(grep -cE '^tub_cut_image_digest += "sha256:[0-9a-f]{64}"$' "${root}/owner.auto.tfvars")" != 1 ]; then echo "STOP: owner.auto.tfvars does not hold the cut worker's digest line once"; exit 1; fi
  rm -f "$saved" "$text"
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" init -input=false > /dev/null || { echo "STOP: terraform init failed"; exit 1; }
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" plan -input=false -no-color -out=cutting-access.tfplan > "$text" || { echo "STOP: the plan failed"; exit 1; }
  grep -E '^(Plan:|No changes)' "$text"
  held=$(AWS_PROFILE=debate-admin terraform "-chdir=${root}" show -json cutting-access.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | if $c.actions == ["create"] then "create \(.address)" else "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))" end' | LC_ALL=C sort) || { echo "STOP: the saved plan could not be read"; exit 1; }
  echo "$held"
  the_key='create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]
update module.tub_cut.aws_iam_role_policy.worker: policy
update module.tub_cut.aws_lambda_function.worker[0]: environment'
  all_of_prods='create module.evidence_search.aws_cognito_user_group.card_cutting
create module.evidence_search.aws_dynamodb_table.activity
create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
update module.tub_cut.aws_iam_role_policy.worker: policy
update module.tub_cut.aws_lambda_function.worker[0]: environment
update module.tub_cut.aws_s3_bucket_lifecycle_configuration.results: rule'
  gives=$(AWS_PROFILE=debate-admin terraform "-chdir=${root}" show -json cutting-access.tfplan | jq -r '
    def names($attribute): (.[$attribute] // "{\"Statement\": []}") | fromjson | [.Statement[].Sid];
    def settings: ((.environment // [{}])[0].variables // {}) | keys;
    {"v1-e42-t29": ["ReadDevsTeamTotalsOnly", "TUB_CUT_DEV_TABLE"],
     "v1-e42-t30": ["CountHowTheSiteIsUsedAndReadTheCounts", "EraseARemovedAccountsCountsOfUse", "TUB_ACTIVITY_TABLE"],
     "v1-e42-t31": ["KeepListMarkAndDeleteFeatureRequests", "KeepWhatFindsAnAccountsFeatureRequests", "CountADebatersFeatureRequestsOfADay",
       "FindARemovedAccountsFeatureRequests", "EraseARemovedAccountsFeatureRequests", "RefuseARemovedAccountsFeatureRequests", "TUB_FEATURE_REQUESTS"],
     "v1-e42-t32": ["KeepListAndDeleteReviews", "KeepWhatFindsAnAccountsReviews", "AskADebaterForAReviewOnlyOnceInThirtyDays",
       "FindARemovedAccountsReviews", "EraseARemovedAccountsReviews", "RefuseARemovedAccountsReviews", "TUB_REVIEWS"],
     "v1-e39-t44": ["memory_size 4096"]} as $tasks
    | [.resource_changes[] | .address as $address | .change as $c
        | if $address == "module.evidence_search.aws_iam_role_policy.function" then ($c.after | names("policy")) - ($c.before | names("policy"))
          elif $address == "module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]" then ($c.after | names("inline_policy")) - ($c.before | names("inline_policy"))
          elif $address == "module.evidence_search.aws_lambda_function.pilot" then (($c.after | settings) - ($c.before | settings)) + (if $c.after.memory_size == $c.before.memory_size then [] else ["memory_size \($c.after.memory_size)"] end)
          else [] end | .[]] as $gained
    | ($tasks | to_entries[] | (.value - $gained) as $missing | if $missing == [] then .key elif $missing == .value then empty else "part of \(.key)" end)') || { echo "STOP: what the saved plan gives could not be read"; exit 1; }
  faster=""
  case "$gives" in *v1-e39-t44)
    faster=" It holds v1-e39-t44's memory too."
    gives=$(printf '%s\n' "$gives" | grep -vx 'v1-e39-t44')
    all_of_prods=$(printf '%s\n' "$all_of_prods" | sed 's/function\.pilot: environment$/&, memory_size/') ;;
  esac
  both='v1-e42-t29
v1-e42-t30'
  if [ "$1" = dev ] && [ "$held" = "$the_key" ]; then how_many=three; whose=""
  elif [ "$1" = prod ] && [ "$held" = "$all_of_prods" ] && [ "$gives" = "$both" ]; then how_many=ten; whose=" It holds v1-e42-t29 and v1-e42-t30, and not v1-e42-t31 or v1-e42-t32."
  elif [ "$1" = prod ] && [ "$held" = "$all_of_prods" ] && [ "$gives" = "$both
v1-e42-t31" ]; then how_many=ten; whose=" It holds v1-e42-t29, v1-e42-t30 and v1-e42-t31, and not v1-e42-t32."
  elif [ "$1" = prod ] && [ "$held" = "$all_of_prods" ] && [ "$gives" = "$both
v1-e42-t31
v1-e42-t32" ]; then how_many=ten; whose=" It holds v1-e42-t29, v1-e42-t30, v1-e42-t31 and v1-e42-t32."
  else [ -z "$gives" ] || echo "This plan gives: ${gives}"; echo "STOP: this is not the plan expected, and it is not kept. Send the PM these lines and ${text}"; exit 1; fi
  keep_it=yes
  echo "OK: the ${how_many} changes expected and no other.${whose}${faster} Send the PM these lines and ${text}"
)
```

The second applies that saved plan, and then deletes it and its text, whether the apply worked or not.

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
cutting_access_apply() (
  root="infrastructure/envs/$1"
  saved="${root}/cutting-access.tfplan"
  text="/tmp/cutting-access-$1-plan.txt"
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if [ "$1" = prod ] && [ "$(git branch --show-current)" != main ]; then echo "STOP: prod is applied from a main worktree"; exit 1; fi
  if ! [ -f "$saved" ]; then echo "STOP: there is no saved plan. Make one, and have the PM read it"; exit 1; fi
  trap 'rm -f "$saved" "$text"' EXIT
  trap 'exit 130' INT TERM HUP
  if AWS_PROFILE=debate-admin terraform "-chdir=${root}" apply -input=false cutting-access.tfplan; then echo "OK: applied. The saved plan is deleted."; else echo "STOP: the apply did not finish. The saved plan is deleted: plan again, and send the PM what it prints"; exit 1; fi
)
```

### Dev: applied on 2026-12-26

`Plan: 1 to add, 4 to change, 0 to destroy.`, as [recorded below](#what-to-record). There is nothing to do again.
[The Anthropic key's three changes](#the-anthropic-key-v1-e42-t14) were applied in dev on 2026-12-28, so this section's plan
block has nothing left to plan there.

### The read-back: one read allowed, one refused

This is `v1-e42-t09`'s ac8. It runs as the coach's `TubAccounts`. The first read is the cutting switch, which that
set may read. The second is a job's record, which holds what a student typed, so it must be refused. The job id is
all zeros, which no job has, so nothing is shown even if the refusal fails.

**Operator command** (expected runtime ~1 min; read-only)
Where: your Mac, anywhere
```bash
cutting_access_read_back() (
  read_as_the_coach() {
    aws dynamodb get-item --profile "debate-$1-tub-accounts" --region us-east-1 --no-cli-pager \
      --table-name "debate-$1-tub-cut" --key "$2" --query "Item.pk.S" --output text 2>&1
  }
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  aws sts get-caller-identity --profile "debate-$1-tub-accounts" --query Arn --output text | grep -o 'AWSReservedSSO_Debate[A-Za-z]*TubAccounts' || { echo "STOP: not signed in as TubAccounts. Run aws sso login --sso-session debate"; exit 1; }
  if said=$(read_as_the_coach "$1" '{"pk":{"S":"SWITCH"},"sk":{"S":"CUTTING"}}'); then echo "OK: the switch may be read"; else echo "$said"; echo "STOP: the switch could not be read"; exit 1; fi
  if said=$(read_as_the_coach "$1" '{"pk":{"S":"JOB#00000000000000000000000000000000"},"sk":{"S":"JOB"}}'); then echo "STOP: a job's record may be read, and must not be"; exit 1; fi
  case "$said" in
    *AccessDeniedException*) echo "OK: a job's record is refused" ;;
    *) echo "$said"; echo "STOP: the second read failed for another reason, so nothing is shown yet"; exit 1 ;;
  esac
)
cutting_access_read_back dev
```
Success looks like:

```text
AWSReservedSSO_DebateDevTubAccounts
OK: the switch may be read
OK: a job's record is refused
```
At `STOP: a job's record may be read`, tell the PM at once, and turn nothing on. A new permission can take a
few minutes to reach AWS, so if the switch could not be read, wait five minutes and paste it again.

Then the command itself, which reads the switch and changes nothing:

**Operator command** (expected runtime seconds; read-only)
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting status --env dev
```
Success looks like `Cutting is off in dev.` If it says on, tell the PM.

Send the PM the output of both. Dev is done. Record it in [What to record](#what-to-record).

### Prod

After dev's read-back, and after **the promotion that carries `v1-e42-t23` to `main`**
([the promotion](dev-to-main-promotion.md)). It carries `v1-e42-t09` and `v1-e42-t14` too. Before it, prod's own cut worker ([all seven steps](#prod)) and prod's
sitting of `v1-e39-t38` are done. `MAIN_WT` is a clean `main` worktree with prod's `owner.auto.tfvars`.

**One plan carries all of it, ten lines:** [the Anthropic key, in prod](#prod-the-plan-and-the-apply). It carries
`v1-e42-t29`'s and `v1-e42-t30`'s changes too. Then come back for the checks below. **Never apply prod from a `main` without `v1-e42-t23`,** which would give prod's tub a permission to delete cuts
([why](#the-coach-sees-students-cuts-v1-e42-t23)). A `main` worktree from before that task has an older copy of this section,
whose plan was five lines or eight: don't use it.

After the apply, one block at a time:

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
curl -sS --max-time 60 https://tub.wfbdebate.com/healthz
```
Success looks like `{"status":"ok"}`.

**Operator command** (expected runtime ~1 min; read-only)
Where: the terminal that holds [the read-back's function](#the-read-back-one-read-allowed-one-refused)
```bash
cutting_access_read_back prod
```
Success looks like dev's three lines, with `DebateProdTubAccounts`.

**Operator command** (expected runtime seconds; read-only)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
uv run debate-research tub cutting status --env prod
```
Success looks like `Cutting is off in prod.`

**Then paste [prod's role check](#prod) again:** sixteen `ok` lines, the two refused deletes among them.

## The coach sees students' cuts (`v1-e42-t23`)

Since this task a cut is kept for 90 days and a student's *Remove from my list* erases nothing. So AWS changes in two places:

- the result bucket erases a cut's files after 90 days, not 7;
- the tub's function loses its permission to delete a cut job and that job's two files, because no page deletes one now.
  `tub users remove` still erases a student's cuts. It runs as the coach's `TubAccounts`, whose permissions don't change.

**It turns nothing on.** The job table has no days of its own to change: the tub writes each record's last day into it.

**Dev and prod differ in when the apply is done:**

| | When | Why |
|---|---|---|
| dev | **After** the new tub is deployed, on the same day | The tub that is live until then still deletes. Taking the permission away first would break a student's delete. The same day, because until the apply a new cut's files last only 7 days |
| prod | **Before** prod's tub, in [one plan with the Anthropic key's](#prod-the-plan-and-the-apply) | Prod's tub was never given the permission, so the plan takes nothing away from it |

**The one condition on prod's reading: `main` must hold this task when prod is planned.** The records say so, and a session
read them on 2026-12-28 without asking AWS:

- Prod's role was last applied on 2026-12-25, from `f325570`. That commit holds no delete for the tub.
- `v1-e42-t09`'s apply is still open in prod, and so is `v1-e42-t14`'s.
- `main` at `754d35b` holds `v1-e42-t04`'s two deletes and not this task. **An apply made from it would give prod's tub the
  permission this task takes away.** So prod's apply waits for the promotion that carries this task, and the plan block refuses
  a `main` without it.

### The two functions of dev's apply

Paste each once in a new terminal. They print nothing and do nothing. They work as [the coach's two](#the-two-functions) do:
the saved plan holds secrets, only your user can read it, and it is deleted unless it is exactly the one expected.

**Operator command** (expected runtime seconds)
Where: your Mac, the terminal the blocks below use
```bash
ninety_days_plan() (
  set -o pipefail
  umask 077
  root="infrastructure/envs/dev"
  saved="${root}/ninety-days.tfplan"
  text="/tmp/ninety-days-dev-plan.txt"
  keep_it=no
  ended() { trap '' INT TERM HUP; [ "$keep_it" = yes ] || rm -f "$saved"; }
  trap ended EXIT
  trap 'echo "STOP: interrupted. Nothing has changed, and no saved plan is kept." >&2; exit 130' INT TERM HUP
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; plan tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if ! grep -q '"erase-results-after-ninety-days"' infrastructure/modules/tub_cut/result_bucket.tf || grep -q '"DeleteACutJob"' infrastructure/modules/evidence_search/main.tf; then echo "STOP: this checkout does not hold v1-e42-t23"; exit 1; fi
  if [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' "${root}/owner.auto.tfvars")" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; exit 1; fi
  if [ "$(grep -cE '^tub_cut_image_digest += "sha256:[0-9a-f]{64}"$' "${root}/owner.auto.tfvars")" != 1 ]; then echo "STOP: owner.auto.tfvars does not hold the cut worker's digest line once"; exit 1; fi
  rm -f "$saved" "$text"
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" init -input=false > /dev/null || { echo "STOP: terraform init failed"; exit 1; }
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" plan -input=false -no-color -out=ninety-days.tfplan > "$text" || { echo "STOP: the plan failed"; exit 1; }
  grep -E '^(Plan:|No changes)' "$text"
  held=$(AWS_PROFILE=debate-admin terraform "-chdir=${root}" show -json ninety-days.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))"' | LC_ALL=C sort) || { echo "STOP: the saved plan could not be read"; exit 1; }
  echo "$held"
  expected='update module.evidence_search.aws_iam_role_policy.function: policy
update module.tub_cut.aws_s3_bucket_lifecycle_configuration.results: rule'
  if [ "$held" != "$expected" ]; then echo "STOP: this is not the plan expected, and it is not kept. Send the PM these lines and ${text}"; exit 1; fi
  keep_it=yes
  echo "OK: the two changes expected and no other. Send the PM these lines and ${text}"
)
```

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
ninety_days_apply() (
  root="infrastructure/envs/dev"
  saved="${root}/ninety-days.tfplan"
  text="/tmp/ninety-days-dev-plan.txt"
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if ! [ -f "$saved" ]; then echo "STOP: there is no saved plan. Make one, and have the PM read it"; exit 1; fi
  trap 'rm -f "$saved" "$text"' EXIT
  trap 'exit 130' INT TERM HUP
  if AWS_PROFILE=debate-admin terraform "-chdir=${root}" apply -input=false ninety-days.tfplan; then echo "OK: applied. The saved plan is deleted."; else echo "STOP: the apply did not finish. The saved plan is deleted: plan again, and send the PM what it prints"; exit 1; fi
)
```

### Dev: the plan, after the new tub

**First, see that the new tub is live.** It was deployed from a commit that holds this task ([step 2 of the
order](#the-order-of-the-deploys)). Sign in to `https://tub.dev.wfbdebate.com/` as the coach and open **Coach**. It has the link **What debaters
cut**. If it doesn't, stop: the old tub is still live, and it still deletes.

**The Anthropic key's apply in dev is done,** on 2026-12-28 ([the record](#what-to-record)), so this plan holds the 90 days'
two changes and no more. If the block shows the key's three changes too, stop and tell the PM.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
git fetch origin dev --quiet && git switch --quiet --detach origin/dev && git log --oneline -1
aws sso login --sso-session debate
ninety_days_plan
```
Success looks like exactly this:

```text
Plan: 0 to add, 2 to change, 0 to destroy.
update module.evidence_search.aws_iam_role_policy.function: policy
update module.tub_cut.aws_s3_bucket_lifecycle_configuration.results: rule
OK: the two changes expected and no other. Send the PM these lines and /tmp/ninety-days-dev-plan.txt
```

In the file, the PM looks for two things. In the function's policy, the statements `DeleteACutJob` and `DeleteACutsFiles` go and
nothing else changes. In the bucket's rule, the days go from 7 to 90, and its name changes with them.

**Stop here. Send the PM those lines and that file, and wait for the PM's word.** Never send the saved plan. If the PM
refuses the plan, delete it:

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
rm -f infrastructure/envs/dev/ninety-days.tfplan /tmp/ninety-days-dev-plan.txt
```
Success prints nothing.

### Dev: the apply

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal that holds the functions, after the PM's word and not on a Wednesday
```bash
cd "$WT"
ninety_days_apply
```
Success looks like `Apply complete! Resources: 0 added, 2 changed, 0 destroyed.` and `OK: applied. The saved plan is
deleted.` At `STOP:`, do not apply again: make a new plan, and send it to the PM.

Then paste [the role check](#step-7--read-it-back), the block that ends `check_cut_worker_roles dev`, again. Success looks like
sixteen lines that start `ok`.

A cut asked for before this task keeps its 7 days in the table, and its files now last up to 90 days in the bucket, where no
page can reach them. In dev those are the coach's own trial cuts.

**Then [see it work, with a made-up student](#the-coach-sees-a-made-up-students-cut-in-dev).** Record both in
[What to record](#what-to-record).

## What cuts cost, and how many cards (`v1-e42-t29`)

The Coach page gets **Spending and cards**. It needs both functions deployed, in [the usual order](#the-order-of-the-deploys):
**the tub, then the worker.** Prod also needs a Terraform apply, **before its tub**. Dev needs none.

The apply changes two things in prod:

- the tub's function may read one partition of dev's job table, `SPEND#TEAM`, which holds the team's totals ([ADR-0013](../adr/0013-two-environments-and-dev-main-promotion.md));
- the function is told that table's name, in `TUB_CUT_DEV_TABLE`.

**There is no plan to make for these two alone.** They change the function's policy and its settings, which
[how the site is used](#how-the-site-is-used-v1-e42-t30) changes too, so one plan carries both tasks and prints the same lines. Until
`v1-e42-t30` this section had a plan of its own, of two lines. It would stop now.

**If the tub is deployed before the apply,** nothing breaks. Prod's page shows prod's figures, and "Dev's figures can't be read right
now." in place of dev's line. After the apply dev's line is there, with no second deploy.

### The check, after both deploys

In dev after dev's two deploys, and in prod after prod's. Sign in to the tub as the coach, and open **Coach**, then **Spending and
cards**. In a terminal, print the same month:

**Operator command** (expected runtime seconds; read-only)
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting usage --env dev
```

**Operator command** (expected runtime seconds; read-only)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
uv run debate-research tub cutting usage --env prod
```
Success looks like this, with nobody cutting between the page and the command:

- **The month.** The first line's "spent" is the command's total, rounded up to a cent. On prod's page, dev's line is there and is
  dev's total the same way.
- **The rows.** Each debater's cuts and dollars are the sum of their days in the command, to within a cent.
- **The cards.** Until the new worker has finished a card, the page says "No card has been counted on this site yet. The count starts
  with the first one." After the first one it says how many, since that day.

Then the record of having opened it:

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-prod-tub-audit \
  --filter-pattern '"cut-spending-viewed"' --query 'events[-1:].message' --output text
```
Success looks like one JSON line with `"action":"cut-spending-viewed"`, the coach's id and role, and no figure and no name. Record
these in [What to record](#what-to-record).

## Where finds end, and what they take (`v1-e43-t02`)

As a job ends, the worker logs one line of counts, `cut job <id>: stages: {…}`: how many articles were found, tried and opened,
the stage each one ended in, the seconds and dollars of each part, and why the job ended. It holds counts, codes, versions, dates
and ids from the config, and none of a debater's words. The job's record and the card's files are as they were, so **no tub reads
it, an older tub works as before, and it needs no Terraform apply.** It reaches the log with the next
[worker deploy](#a-new-image-later), which keeps [the usual order](#the-order-of-the-deploys), because a new image carries everything
else on `dev` too.

**An article too long for what is left of a cut's $0.75** is counted in `money_refused` (`v1-e42-t34`). A cut from a sentence then goes
on to its next article. It ends as `TOO_LITTLE_LEFT` when less is left than any card needs, $0.2973 at today's prices. Only the
worker changes for it, so it needs no tub deploy.

`find` and `search --auto-cut` add the same line to a file on your Mac, `~/.debate-research/dev/find-stages/<month>.jsonl`, and
to the report they write.

### Save the web's lines

**At least every four weeks,** because the log keeps its lines for 30 days and then deletes them. This saves the last 29 days in a
file of today's date. Files that overlap are fine: each job is counted once.

**Operator command** (expected runtime ~1 min; read-only in AWS)
Where: your Mac, anywhere
```bash
mkdir -p "$HOME/.debate-research/dev/find-stages/web"
SAVED="$HOME/.debate-research/dev/find-stages/web/dev-$(date +%F).json"
aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name debate-dev-tub-cut \
  --start-time $(( ($(date +%s) - 29 * 86400) * 1000 )) --filter-pattern '"stages:"' --output json > "$SAVED" \
  && echo "saved: $(grep -c 'stages: ' "$SAVED") lines" || echo "STOP: nothing was saved. Sign in, then paste this again"
```
Success looks like `saved:` and one line for each cut of the last 29 days. `saved: 0 lines` is right when nobody cut, or when the
deployed worker is older than `v1-e43-t02`. For prod's cuts, put `debate-prod-tub-cut` in place of `debate-dev-tub-cut`, and `prod-`
in place of `dev-` in the file's name.

### Add them up

**Operator command** (expected runtime seconds; reads those files alone)
Where: `$WT`
```bash
cd "$WT"
find "$HOME/.debate-research/dev/find-stages" -type f \( -name '*.jsonl' -o -name '*.json' \) -exec uv run scripts/add_up_finds.py {} +
```
Success looks like a page with two columns, `command line` and `web`, that starts with how many finds each has. What it prints has
no sentence, link, title or name, so it may be sent to the PM. To add up only the finds since a day, put `--since 2027-01-04`
after `add_up_finds.py`. A line that starts `Could not read` names a file by its place in the list, and the others are added up
all the same. An older report can be given too: add its path at the end of a command of your own. What it does not hold is
`not recorded`, never 0.

## How the site is used (`v1-e42-t30`)

The Coach page gets **How the site is used**: each debater's counts for 30 days, and the team's for each month. It needs one
Terraform apply in each environment and then **the tub**. **The worker isn't deployed for this task,** and gets no permission.

The apply makes one table, `debate-<env>-tub-activity`, and changes four things:

- the tub's function may add to the counts in that table and query them;
- the function is told the table's name, in `TUB_ACTIVITY_TABLE`;
- the coach's `TubAccounts` may delete and mark a removed debater's counts;
- the description of `TubAccounts` says so.

**The order, the same in dev and in prod: the apply, then the tub.** Dev first, and not on a Wednesday.

**Until an environment's apply is done:**

- `tub users remove` refuses there, and changes nothing. Its message names this section. `disable` still works, so that is the way
  to stop an account in the meantime.
- A new tub deployed too early counts nothing. The Coach page has no section, and no debater reads that they are counted.

After the apply, a tub that is older than this task goes on as it was. It doesn't know the table.

### Which plan

| | What is not applied there yet | The plan | How many lines |
|---|---|---|---|
| dev | This task's changes, and those of [feature requests](#feature-requests-v1-e42-t31) and [reviews](#reviews-of-the-site-v1-e42-t32) if the commit holds them | `site_use_plan dev`, below | five |
| prod, if [its nine changes](#prod-the-plan-and-the-apply) were never applied | Those nine, `v1-e42-t29`'s, this task's, feature requests' and reviews' | `cutting_access_plan prod`, in [prod's own section](#prod-the-plan-and-the-apply) | ten |
| prod, once those nine are applied | This task's, feature requests', reviews', and `v1-e42-t29`'s if the nine went in without them | `site_use_plan prod`, below | five |

[What was recorded](#what-to-record) says which of the two prod is. If you take the wrong one, the block says `STOP`, shows the lines
and keeps no plan. Take the other. Each names, in its last line, every task whose permissions the plan holds.

**`v1-e39-t44`'s memory goes along** with whichever plan is made first after its merge. It adds no line to the counts above: the line of
`aws_lambda_function.pilot` ends `environment, memory_size`, and the last line names the task. If nothing else is left to apply, the plan
is that one line alone, `memory_size`, and it says `v1-e39-t44 alone`.

### The two functions of this apply

Paste each once in a new terminal. They print nothing and do nothing. They work as [the coach's two](#the-two-functions) do:
the saved plan holds secrets, only your user can read it, and it is deleted unless it is exactly the one expected. They serve
[feature requests](#feature-requests-v1-e42-t31) and [reviews](#reviews-of-the-site-v1-e42-t32) too. The three tasks change the same resources, so the first function also reads the names of
the permissions the plan gives. It stops at half of a task's, at a permission of no task, and at a change to one that was there.

**Operator command** (expected runtime seconds)
Where: your Mac, the terminal the blocks below use
```bash
site_use_plan() (
  set -o pipefail
  umask 077
  root="infrastructure/envs/$1"
  saved="${root}/site-use.tfplan"
  text="/tmp/site-use-$1-plan.txt"
  keep_it=no
  ended() { trap '' INT TERM HUP; [ "$keep_it" = yes ] || rm -f "$saved"; }
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  trap ended EXIT
  trap 'echo "STOP: interrupted. Nothing has changed, and no saved plan is kept." >&2; exit 130' INT TERM HUP
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; plan tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if [ "$1" = prod ] && [ "$(git branch --show-current)" != main ]; then echo "STOP: prod is planned from a main worktree"; exit 1; fi
  if ! test -f infrastructure/modules/evidence_search/activity_table.tf; then echo "STOP: this checkout does not hold v1-e42-t30"; exit 1; fi
  if [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' "${root}/owner.auto.tfvars")" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; exit 1; fi
  if [ "$(grep -cE '^tub_cut_image_digest += "sha256:[0-9a-f]{64}"$' "${root}/owner.auto.tfvars")" != 1 ]; then echo "STOP: owner.auto.tfvars does not hold the cut worker's digest line once"; exit 1; fi
  rm -f "$saved" "$text"
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" init -input=false > /dev/null || { echo "STOP: terraform init failed"; exit 1; }
  AWS_PROFILE=debate-admin terraform "-chdir=${root}" plan -input=false -no-color -out=site-use.tfplan > "$text" || { echo "STOP: the plan failed"; exit 1; }
  grep -E '^(Plan:|No changes)' "$text"
  held=$(AWS_PROFILE=debate-admin terraform "-chdir=${root}" show -json site-use.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | if $c.actions == ["create"] then "create \(.address)" else "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))" end' | LC_ALL=C sort) || { echo "STOP: the saved plan could not be read"; exit 1; }
  echo "$held"
  gives=$(AWS_PROFILE=debate-admin terraform "-chdir=${root}" show -json site-use.tfplan | jq -r '
    def names($attribute): (.[$attribute] // "{\"Statement\": []}") | fromjson | [.Statement[].Sid];
    def settings: ((.environment // [{}])[0].variables // {}) | keys;
    {"v1-e42-t29": ["ReadDevsTeamTotalsOnly", "TUB_CUT_DEV_TABLE"],
     "v1-e42-t30": ["CountHowTheSiteIsUsedAndReadTheCounts", "EraseARemovedAccountsCountsOfUse", "TUB_ACTIVITY_TABLE"],
     "v1-e42-t31": ["KeepListMarkAndDeleteFeatureRequests", "KeepWhatFindsAnAccountsFeatureRequests", "CountADebatersFeatureRequestsOfADay",
       "FindARemovedAccountsFeatureRequests", "EraseARemovedAccountsFeatureRequests", "RefuseARemovedAccountsFeatureRequests", "TUB_FEATURE_REQUESTS"],
     "v1-e42-t32": ["KeepListAndDeleteReviews", "KeepWhatFindsAnAccountsReviews", "AskADebaterForAReviewOnlyOnceInThirtyDays",
       "FindARemovedAccountsReviews", "EraseARemovedAccountsReviews", "RefuseARemovedAccountsReviews", "TUB_REVIEWS"],
     "v1-e39-t44": ["memory_size 4096"]} as $tasks
    | [.resource_changes[] | .address as $address | .change as $c
        | if $address == "module.evidence_search.aws_iam_role_policy.function" then ($c.after | names("policy")) - ($c.before | names("policy"))
          elif $address == "module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]" then ($c.after | names("inline_policy")) - ($c.before | names("inline_policy"))
          elif $address == "module.evidence_search.aws_lambda_function.pilot" then (($c.after | settings) - ($c.before | settings)) + (if $c.after.memory_size == $c.before.memory_size then [] else ["memory_size \($c.after.memory_size)"] end)
          else [] end | .[]] as $gained
    | ($tasks | to_entries[] | (.value - $gained) as $missing | if $missing == [] then .key elif $missing == .value then empty else "part of \(.key)" end)
    , (($gained - ($tasks | [.[][]]))[] | "something else, \(.)")
    , (.resource_changes[] | .address as $address | .change as $c
        | if $address == "module.evidence_search.aws_iam_role_policy.function" then [$c.before.policy, $c.after.policy]
          elif $address == "module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]" then [$c.before.inline_policy, $c.after.inline_policy]
          else ["{\"Statement\": []}", "{\"Statement\": []}"] end
        | map(. // "{\"Statement\": []}" | fromjson | .Statement) | (.[0] - .[1])[] | "a change to \(.Sid), which was there")') || { echo "STOP: what the saved plan gives could not be read"; exit 1; }
  updates='update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy'
  whose=$(printf '%s' "$gives" | tr '\n' ',')
  faster=no
  case "$whose" in *,v1-e39-t44) faster=yes; whose="${whose%,v1-e39-t44}"; updates=$(printf '%s\n' "$updates" | sed 's/function\.pilot: environment$/&, memory_size/') ;; esac
  with_the_table="create module.evidence_search.aws_dynamodb_table.activity
${updates}"
  case "$1 ${whose}" in
    "dev v1-e39-t44" | "prod v1-e39-t44") how_many=one; expected="update module.evidence_search.aws_lambda_function.pilot: memory_size"; says="v1-e39-t44 alone" ;;
    "dev v1-e42-t30" | "prod v1-e42-t30") how_many=five; expected="$with_the_table"; says="v1-e42-t30 alone" ;;
    "dev v1-e42-t31" | "prod v1-e42-t31") how_many=four; expected="$updates"; says="v1-e42-t31 alone" ;;
    "dev v1-e42-t30,v1-e42-t31" | "prod v1-e42-t30,v1-e42-t31") how_many=five; expected="$with_the_table"; says="v1-e42-t30 and v1-e42-t31 together" ;;
    "dev v1-e42-t32" | "prod v1-e42-t32") how_many=four; expected="$updates"; says="v1-e42-t32 alone" ;;
    "dev v1-e42-t31,v1-e42-t32" | "prod v1-e42-t31,v1-e42-t32") how_many=four; expected="$updates"; says="v1-e42-t31 and v1-e42-t32 together" ;;
    "dev v1-e42-t30,v1-e42-t31,v1-e42-t32" | "prod v1-e42-t30,v1-e42-t31,v1-e42-t32") how_many=five; expected="$with_the_table"; says="v1-e42-t30, v1-e42-t31 and v1-e42-t32 together" ;;
    "prod v1-e42-t29,v1-e42-t30") how_many=five; expected="$with_the_table"; says="v1-e42-t29 and v1-e42-t30 together" ;;
    "prod v1-e42-t29,v1-e42-t30,v1-e42-t31") how_many=five; expected="$with_the_table"; says="v1-e42-t29, v1-e42-t30 and v1-e42-t31 together" ;;
    "prod v1-e42-t29,v1-e42-t30,v1-e42-t31,v1-e42-t32") how_many=five; expected="$with_the_table"; says="v1-e42-t29, v1-e42-t30, v1-e42-t31 and v1-e42-t32 together" ;;
    *) how_many=no; expected=none; says=none ;;
  esac
  if [ "$faster" = yes ]; then case "$says" in *v1-e39-t44*) ;; *) says="${says% alone}"; says="${says% together} and v1-e39-t44" ;; esac; fi
  if [ "$held" != "$expected" ]; then echo "This plan gives: ${gives:-nothing of v1-e42-t29, t30, t31 or t32, or of v1-e39-t44}"; echo "STOP: this is not the plan expected, and it is not kept. Send the PM these lines and ${text}"; exit 1; fi
  keep_it=yes
  echo "OK: the ${how_many} changes expected and no other. This plan is for ${says}. Send the PM these lines and ${text}"
)
```

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
site_use_apply() (
  root="infrastructure/envs/$1"
  saved="${root}/site-use.tfplan"
  text="/tmp/site-use-$1-plan.txt"
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; exit 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; exit 1; fi
  if [ "$1" = prod ] && [ "$(git branch --show-current)" != main ]; then echo "STOP: prod is applied from a main worktree"; exit 1; fi
  if ! [ -f "$saved" ]; then echo "STOP: there is no saved plan. Make one, and have the PM read it"; exit 1; fi
  trap 'rm -f "$saved" "$text"' EXIT
  trap 'exit 130' INT TERM HUP
  if AWS_PROFILE=debate-admin terraform "-chdir=${root}" apply -input=false site-use.tfplan; then echo "OK: applied. The saved plan is deleted."; else echo "STOP: the apply did not finish. The saved plan is deleted: plan again, and send the PM what it prints"; exit 1; fi
)
```

### Dev: the plan, before the new tub

`WT` is the checkout of `dev` that applies dev, with its `owner.auto.tfvars`.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
git fetch origin dev --quiet && git switch --quiet --detach origin/dev && git log --oneline -1
aws sso login --sso-session debate
site_use_plan dev
```
Success looks like exactly this:

```text
Plan: 1 to add, 4 to change, 0 to destroy.
create module.evidence_search.aws_dynamodb_table.activity
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
OK: the five changes expected and no other. This plan is for v1-e42-t30, v1-e42-t31 and v1-e42-t32 together. Send the PM these lines and /tmp/site-use-dev-plan.txt
```

**Read the last line.** It names each task the commit holds, though the other lines are the same: `v1-e42-t30 alone`, `v1-e42-t30 and
v1-e42-t31 together`, or all three. Requests and reviews also give the tub a delete each. The PM then reads [feature requests'
list](#what-the-pm-looks-for-in-the-file-for-feature-requests) and [reviews'](#what-the-pm-looks-for-in-the-file-for-reviews) too, and one
apply does them all.

### What the PM looks for in the file

- **The table** is `debate-<env>-tub-activity`: `PAY_PER_REQUEST`, `ttl` on `expires_at`, no index, no stream, and point-in-time
  recovery off.
- **The function's policy** gains `CountHowTheSiteIsUsedAndReadTheCounts`. Its actions are `dynamodb:UpdateItem` and
  `dynamodb:Query`, its resource is that table, and its condition names `USAGE#DAYS`, `USAGE#DEBATERS` and `USAGE#TEAM`.
- **`TubAccounts`' policy** gains `EraseARemovedAccountsCountsOfUse`. Its actions are `dynamodb:DeleteItem` and `dynamodb:UpdateItem`, on
  that table. Its conditions name `USAGE#DAYS` and `USAGE#DEBATERS`, and `ReturnValues` is `NONE`.
- **The function's settings** gain `TUB_ACTIVITY_TABLE = "debate-<env>-tub-activity"`.
- **In prod, `v1-e42-t29`'s two as well,** if they are not applied yet. The function's policy gains `ReadDevsTeamTotalsOnly`: its
  action is `dynamodb:GetItem` alone, its resource is `debate-dev-tub-cut` alone, and its condition names one key, `SPEND#TEAM`. The
  settings gain `TUB_CUT_DEV_TABLE = "debate-dev-tub-cut"`.
- Nothing is taken away, and the audit log's group is in no new statement.

**Stop here. Send the PM the lines and that file, and wait for the PM's word, the same day.** Never send the saved plan. If the PM
refuses the plan, delete it. For prod, use `prod` in both names, from `$MAIN_WT`:

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
rm -f infrastructure/envs/dev/site-use.tfplan /tmp/site-use-dev-plan.txt
```
Success prints nothing.

### Dev: the apply, then the tub

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal that holds the functions, after the PM's word and not on a Wednesday
```bash
cd "$WT"
site_use_apply dev
```
Success looks like `Apply complete! Resources: 1 added, 4 changed, 0 destroyed.` and `OK: applied. The saved plan is
deleted.` At `STOP:`, do not apply again: make a new plan, and send it to the PM.

Then deploy dev's tub from the same commit, by [its own runbook](evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront).
If cutting is on in dev, or the commit also holds a task that needs a new worker, keep [the order of the
deploys](#the-order-of-the-deploys), cutting off first included.

### Dev: the check, with a made-up debater

Right after the tub's deploy, so that the first sign-in meets a new copy of the function. It takes about ten minutes.

1. Make a debater nobody is, `debater.trial`, as [the guide's](../guides/evidence-search-accounts.md) *Add a student* says, with
   `--env dev`. In a private window, sign in as them at `https://tub.dev.wfbdebate.com/` and set up an authenticator.
2. The search page and *Your account* each say, once: "Your coach can see how often you sign in and search, and how many cards you
   open, add to the cart, copy and download. Your coach sees the counts here, not which cards or what you searched for."
3. Search for one word. Open a card. Press **Back to results**. Open the card again, **Copy card**, **Add to cart**, and download the
   cart.
4. In your own window, sign in as the coach. Open **Coach**, then **How the site is used**. The row of `debater.trial` has 1
   sign-in with today's date, 1 search, 2 cards opened, 1 added to the cart, 1 copied and 1 downloaded. The month's total is the
   same or higher. The page says "Counting started" and today's date. There is no row for you.
5. **The time of a cold write and a warm one:**

   **Operator command** (expected runtime seconds; read-only)
   Where: your Mac, anywhere
   ```bash
   aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app \
     --start-time $(( ($(date +%s) - 3600) * 1000 )) --filter-pattern '?"counts of use took" ?"usage count was not"' \
     --query 'events[].message' --output text
   ```
   *It shows*, for each copy of the function that has counted, `the connection for the counts of use took <n> ms`, `the first write
   of the counts of use took <n> ms` and `the second write of the counts of use took <n> ms`. The first write is the cold one: a sign-in
   waits up to 1,000 ms for it, and a page up to 250. The second is the warm one, and a page waits up to 250 ms for it. If the first
   passes 1,000 or the second 250, tell the PM the numbers. A line that says `a usage count was not` written or waited for is a lost or a
   late count; one alone is nothing.
6. Remove them, and see that the counts go:

   **Operator command** (expected runtime ~1 min)
   Where: `$WT`
   ```bash
   cd "$WT"
   uv run debate-research tub users remove debater.trial --env dev
   ```
   *It asks* for the username again, and then says that the account's cuts, counts, requests and reviews are deleted. Load the coach's page again:
   the row is gone, and the month's total is as it was.
7. The record of having opened the page:

   **Operator command** (expected runtime seconds; read-only)
   Where: your Mac, anywhere
   ```bash
   aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-audit \
     --start-time $(( ($(date +%s) - 3600) * 1000 )) --filter-pattern '"usage-counts-viewed"' --query 'events[-1:].message' --output text
   ```
   *It shows* one JSON line with `"action":"usage-counts-viewed"`, your id and role, and no count and no name.

Send the PM the lines of step 5 and the row of step 4. Record them in [What to record](#what-to-record).

### Prod: the plan, the apply, then the tub

After the promotion that carries `v1-e42-t30` to `main`, and after dev's check. `MAIN_WT` is a clean `main` worktree with prod's
`owner.auto.tfvars`. Turn cutting off first ([step 1 of the order](#the-order-of-the-deploys)).

**If prod's nine changes were never applied,** don't use the blocks here. Go to [their plan](#prod-the-plan-and-the-apply), which carries
all ten, and then deploy prod's tub. **If they were applied:**

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$MAIN_WT`, not on a Wednesday
```bash
cd "$MAIN_WT"
git pull --ff-only
git status --short
aws sso login --sso-session debate
site_use_plan prod
```
Success looks like nothing from `git status`, and then dev's six lines, with `/tmp/site-use-prod-plan.txt` in the last. The last also names
`v1-e42-t29` if its two changes are not applied yet. The PM reads
[the same things](#what-the-pm-looks-for-in-the-file), the ones for prod included. After the PM's word:

**Operator command** (expected runtime ~1 min)
Where: `$MAIN_WT`, the terminal that holds the functions, not on a Wednesday
```bash
cd "$MAIN_WT"
site_use_apply prod
```
Success looks like dev's: `1 added, 4 changed, 0 destroyed`, and `OK: applied.`

Then go on with [the order of the deploys](#the-order-of-the-deploys), from step 2. From the day prod's tub counts, the guide's
and the policy's words on the counts hold in prod.

## A coach stops one student (`v1-e42-t24`)

A cut's page in the coach's part of the site gets *Stop cutting* and *Give cutting back*. What each does, beside `tub users cutting`, is
in [the guide](../guides/evidence-search-accounts.md#stopping-one-student).

**The tub alone is deployed.** There is no Terraform apply and no new permission, and the worker isn't deployed: it doesn't know of the
stop, so a cut that is running finishes. If the commit also holds a task that needs a new worker, keep [the order of the
deploys](#the-order-of-the-deploys).

**The order, the same in dev and in prod, never on a Wednesday:** first pull the worktree you run `debate-research` from, which is how the
command line gets the change, and then deploy the tub from it. Dev first. A mix of old and new lets no stopped student cut:

| | What happens |
|---|---|
| An older tub, or the tub rolled back, while a stop stands | It refuses the student's next cut too. It shows the form, and says that a cut is already running, because it has no words for a stop. It has no button to give cutting back. The new command line's `--end-stop` does it |
| An older command line, the tub new | `tub users cutting <username> on` gives the grant and leaves the stop. It says that the student can cut, which is wrong: the page is right |
| An older command line's `tub users remove` | The account and its cuts go. The stop's item stays in the job table for good. It holds a yes or a no and a time, under the removed account's internal id, and names nobody |

### Dev: the check, with a made-up student

It takes about ten minutes and costs one trial cut. As in [the check of what the coach
sees](#the-coach-sees-a-made-up-students-cut-in-dev), the coach alone holds the account, and it is removed at the end.

**1. Make the account, and turn cutting on.**

**Operator command** (expected runtime ~1 min)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
aws sso login --sso-session debate
export TUB_USER_POOL_ID="$(AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev output -raw evidence_search_user_pool_id)"
uv run debate-research tub users add debater.example --role student --cutting --env dev
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```
Success looks like `Created debater.example (student).` with a temporary password, and `Cutting is on in dev, for you and for the
accounts you gave it to.` Never put the password in a chat or a report.

**2. Start a cut as the student.** In an Incognito window, sign in to `https://tub.dev.wfbdebate.com/cut` as `debater.example`, with the
temporary password and an authenticator app. Open the same page in a second tab, fill in its form, and leave it: once a cut is running,
the page shows no form. In the first tab, type a sentence you made up, with no name in it, paste the link of a public article, and press
*Cut a card*.

**3. Stop it as the coach.** In your usual window, open **Coach**, **What debaters cut**, `debater.example`, and the cut. Under *This
student's cutting*, press *Stop cutting*, then *OK*. Success looks like the same page, saying that a coach stopped it today.

**4. See it as the student, at once.** In the second tab, press *Cut a card*. Success looks like the refusal, `Your coach has stopped card
cutting for your account. You can still search. Talk to your coach.` Load the tab again: the same sentence is there and the form
isn't. Search for one word: it works. The first tab's cut goes on to its end.

**5. The command line agrees with the page.**

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal of step 1
```bash
cd "$WT"
uv run debate-research tub users list --env dev
uv run debate-research tub users cutting debater.example on --env dev
```
Success looks like `stopped` in the *Cutting* column of `debater.example`, and then `Gave cutting to debater.example. It still can't cut: a
coach stopped its cutting on the site on` with today's date.

**6. Give it back as the coach.** On the cut's page, press *Give cutting back*. Success looks like *Stop cutting* there again, and the
form on the student's page when it is loaded.

**7. See that both were recorded.** This counts the last hour's records and prints none.

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
for ACTION in student-cutting-stopped student-cutting-given-back; do
  echo "${ACTION}: $(aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name debate-dev-tub-audit \
    --start-time "$(( ($(date +%s) - 3600) * 1000 ))" --filter-pattern "\"${ACTION}\"" --query 'length(events)' --output json)"
done
```
Success looks like `1` after each. A new record can take a minute to be found.

**8. Turn cutting off, and remove the account.**

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal of step 1
```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
uv run debate-research tub users remove debater.example --env dev
```
Success looks like `Cutting is off in dev.` and more, and `Removed debater.example. Its cuts, counts, requests and reviews are deleted.` and more.

## Feature requests (`v1-e42-t31`)

A debater gets **Request a feature** in the menu, and sends the coach up to 5 requests a day. The coach reads them under **Requests and
reviews** on the Coach page, marks each as done, or deletes it. Nothing is posted anywhere. It needs one Terraform apply in each
environment and then **the tub**. **The worker isn't deployed for this task,** and gets no permission.

The apply makes nothing new. It changes four things:

- the tub's function may keep, list, mark and delete requests in `debate-<env>-tub-activity`, under partition keys of their own. Besides
  [reviews](#reviews-of-the-site-v1-e42-t32), this is the only thing it may delete;
- the function is told so, in `TUB_FEATURE_REQUESTS`;
- the coach's `TubAccounts` may find and delete a removed debater's requests, and mark the day so that no more are taken;
- the description of `TubAccounts` says so.

**The order, the same in dev and in prod: the apply, then the tub.** Dev first, and not on a Wednesday. The table comes from [How the site
is used](#how-the-site-is-used-v1-e42-t30), so that apply goes first or is in the same plan.

**Until an environment's apply is done:**

- `tub users remove` refuses there, and changes nothing. Its message names this section. `disable` still works, so that is the way
  to stop an account in the meantime.
- A new tub deployed too early shows no form, no link and no section, and the pages answer as pages that don't exist.

After the apply, a tub that is older than this task goes on as it was. It has no such pages.

### Which plan holds feature requests

| | What is not applied there yet | The plan | How many lines | What its last line names |
|---|---|---|---|---|
| dev, once `v1-e42-t30` is applied there | This task's changes alone | `site_use_plan dev` | four | `v1-e42-t31 alone` |
| dev, if it is not | `v1-e42-t30`'s too | `site_use_plan dev` | five | `v1-e42-t30 and v1-e42-t31 together` |
| prod, if [its nine changes](#prod-the-plan-and-the-apply) were never applied | Those nine, `v1-e42-t29`'s, `v1-e42-t30`'s and this task's | `cutting_access_plan prod` | ten | `v1-e42-t29, v1-e42-t30 and v1-e42-t31` |
| prod, once those nine are applied, and not `v1-e42-t30` | `v1-e42-t30`'s and this task's, and perhaps `v1-e42-t29`'s | `site_use_plan prod` | five | Each task it holds |
| prod, once `v1-e42-t30` is applied | This task's alone | `site_use_plan prod` | four | `v1-e42-t31 alone` |

**When prod shares `v1-e42-t30`'s plan, the lines are the same five, or the same ten, as without this task,** because both tasks change the
same four resources. Only the last line and the file tell them apart. **From a commit that holds [reviews](#reviews-of-the-site-v1-e42-t32),**
the last line names `v1-e42-t32` too in each row, and the PM reads its list as well. [What was recorded](#what-to-record) says what each environment has.

### Dev: feature requests' plan, before the new tub

Paste [the two functions](#the-two-functions-of-this-apply) of *How the site is used* first, in a new terminal. `WT` is the checkout of
`dev` that applies dev.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
git fetch origin dev --quiet && git switch --quiet --detach origin/dev && git log --oneline -1
aws sso login --sso-session debate
site_use_plan dev
```
Success looks like exactly this, if `v1-e42-t30` is applied in dev:

```text
Plan: 0 to add, 4 to change, 0 to destroy.
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
OK: the four changes expected and no other. This plan is for v1-e42-t31 alone. Send the PM these lines and /tmp/site-use-dev-plan.txt
```

If the last line says `v1-e42-t30 and v1-e42-t31 together`, `v1-e42-t30` was not applied yet. Tell the PM so. One apply then does both.

### What the PM looks for in the file, for feature requests

- **The function's policy** gains three statements, all on `debate-<env>-tub-activity` and each with `Null` on its keys `false`:
  - `KeepListMarkAndDeleteFeatureRequests`: `dynamodb:Query`, `PutItem`, `UpdateItem` and `DeleteItem`, on the key `REQUESTS`;
  - `KeepWhatFindsAnAccountsFeatureRequests`: `dynamodb:PutItem` and `DeleteItem`, on the keys `REQUESTS#OF#*`;
  - `CountADebatersFeatureRequestsOfADay`: `dynamodb:UpdateItem`, on the key `REQUESTS#DAYS`.
- **There is no `dynamodb:Scan`,** and no other delete in the function's policy but [reviews'](#what-the-pm-looks-for-in-the-file-for-reviews): none of a cut and
  none of a count.
- **`TubAccounts`' policy** gains three statements on the same table:
  - `FindARemovedAccountsFeatureRequests`: `dynamodb:Query` and `DeleteItem`, on `REQUESTS#OF#*`;
  - `EraseARemovedAccountsFeatureRequests`: `dynamodb:DeleteItem`, on `REQUESTS`, with `ReturnValues` `NONE`. It has no query and no read
    there, so the command can't read a request;
  - `RefuseARemovedAccountsFeatureRequests`: `dynamodb:UpdateItem`, on `REQUESTS#DAYS`, with `ReturnValues` `NONE`.
- **The function's settings** gain `TUB_FEATURE_REQUESTS = "on"`.
- **No key, secret or address of GitHub** is anywhere in it, and nothing of the cut worker's changes.
- **If the last line names `v1-e42-t30` or `v1-e42-t29` too,** [their list](#what-the-pm-looks-for-in-the-file) as well.

**Stop here. Send the PM the lines and that file, and wait for the PM's word, the same day.** Never send the saved plan. If the PM
refuses the plan, delete it by [the block of *How the site is used*](#what-the-pm-looks-for-in-the-file).

### Dev: feature requests' apply, then the tub

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal that holds the functions, after the PM's word and not on a Wednesday
```bash
cd "$WT"
site_use_apply dev
```
Success looks like `Apply complete! Resources: 0 added, 4 changed, 0 destroyed.` and `OK: applied. The saved plan is deleted.`, or
`1 added` if the plan held `v1-e42-t30` too. At `STOP:`, do not apply again: make a new plan, and send it to the PM.

Then deploy dev's tub from the same commit, by [its own runbook](evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront).
If cutting is on in dev, or the commit also holds a task that needs a new worker, keep [the order of the
deploys](#the-order-of-the-deploys), cutting off first included.

### Dev: the check, with a made-up debater's requests

It takes about ten minutes. No test reaches AWS, so this is also the first time that AWS itself judges the new permissions.

1. Make a debater nobody is, `debater.trial`, as [the guide's](../guides/evidence-search-accounts.md) *Add a student* says, with
   `--env dev`. In a private window, sign in as them at `https://tub.dev.wfbdebate.com/`.
2. Open **Request a feature** in the menu. Type `Please add a heliotrope button.` and press **Send to your coach**. The page says "Sent. Your
   coach will read it."
3. Send four more. The sixth is refused: "You've sent 5 requests today. You can send more tomorrow."
4. In the same window, open `https://tub.dev.wfbdebate.com/coach/requests`. It answers as a page that doesn't exist.
5. In your own window, sign in as the coach. Open **Coach**, then **Requests and reviews**. The five are there, newest first, each with
   `debater.trial` and the date. Your menu has no **Request a feature**.
6. Mark one as done, and delete another. The list shows four, and one says **Done**.
7. **The words are in no log, and what you did is recorded.** This prints counts and no record. The word is the made-up one of step 2.

   **Operator command** (expected runtime seconds; read-only)
   Where: your Mac, anywhere
   ```bash
   for LOOKED_FOR in debate-dev-tub-app:heliotrope debate-dev-tub-audit:heliotrope debate-dev-tub-audit:feature-requests-viewed \
     debate-dev-tub-audit:feature-request-marked-done debate-dev-tub-audit:feature-request-deleted; do
     echo "${LOOKED_FOR}: $(aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name "${LOOKED_FOR%%:*}" \
       --start-time "$(( ($(date +%s) - 3600) * 1000 ))" --filter-pattern "\"${LOOKED_FOR#*:}\"" --query 'length(events)' --output json)"
   done
   ```
   Success looks like `0` for the first two and `1` or more for the other three. A new record can take a minute to be found.
8. Remove the account, and see that its requests go:

   **Operator command** (expected runtime ~1 min)
   Where: `$WT`
   ```bash
   cd "$WT"
   uv run debate-research tub users remove debater.trial --env dev
   ```
   *It asks* for the username again. Success looks like `Removed debater.trial. Its cuts, counts, requests and reviews are deleted.` and more. Load the
   coach's list again: none of the four is there.

At step 2, "Your request wasn't sent. Try again in a minute." means that the permission has not reached AWS yet, or is wrong. Wait five
minutes and send it again. If it is refused again, tell the PM.

Send the PM the lines of step 7 and that the other steps passed. Record them in [What to record](#what-to-record).

### Prod: feature requests' plan, the apply, then the tub

After the promotion that carries `v1-e42-t31` to `main`, and after dev's check. `MAIN_WT` is a clean `main` worktree with prod's
`owner.auto.tfvars`. Turn cutting off first ([step 1 of the order](#the-order-of-the-deploys)).

**If prod's nine changes were never applied,** don't use the blocks here. Go to [their plan](#prod-the-plan-and-the-apply), whose ten lines
carry this task's too, and then deploy prod's tub. **If they were applied,** paste [the two functions](#the-two-functions-of-this-apply) and:

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$MAIN_WT`, not on a Wednesday
```bash
cd "$MAIN_WT"
git pull --ff-only
git status --short
aws sso login --sso-session debate
site_use_plan prod
```
Success looks like nothing from `git status`, then one of prod's rows in [the table above](#which-plan-holds-feature-requests), and
`/tmp/site-use-prod-plan.txt` in the last line. The PM reads [the same things](#what-the-pm-looks-for-in-the-file-for-feature-requests).
After the PM's word:

**Operator command** (expected runtime ~1 min)
Where: `$MAIN_WT`, the terminal that holds the functions, not on a Wednesday
```bash
cd "$MAIN_WT"
site_use_apply prod
```
Success looks like dev's, with as many added as the plan said, and `OK: applied.`

Then go on with [the order of the deploys](#the-order-of-the-deploys), from step 2. From the day prod's tub holds this task, the guide's and
the policy's words on requests hold in prod.

## Reviews of the site (`v1-e42-t32`)

A debater who has used the site on three different days sees a small box on the search page, "How is this site working for you?". It
comes at most once in 30 days, and **Not now** closes it. The coach reads the answers under **Requests and reviews** on the Coach page, and may
delete one. Nothing is posted anywhere. It needs one Terraform apply in each environment and then **the tub**. **The worker isn't
deployed for this task,** and gets no permission.

The apply makes nothing new. It changes four things:

- the tub's function may keep, list and delete reviews in `debate-<env>-tub-activity`, and record when a debater was asked, under partition
  keys of their own;
- the function is told so, in `TUB_REVIEWS`;
- the coach's `TubAccounts` may find and delete a removed debater's reviews, and replace the record of when they were asked;
- the description of `TubAccounts` says so.

**The order, the same in dev and in prod: the apply, then the tub.** Dev first, and not on a Wednesday. The table, and the days of use that
the box goes by, come from [How the site is used](#how-the-site-is-used-v1-e42-t30), so that apply goes first or is in the same plan.

**Until an environment's apply is done:**

- `tub users remove` refuses there, and changes nothing. Its message names this section. `disable` still works, so that is the way
  to stop an account in the meantime.
- A new tub deployed too early asks nobody, and the Coach page's list has the requests alone.

After the apply, a tub that is older than this task goes on as it was. It has no box.

### Which plan holds reviews

| | What is not applied there yet | The plan | How many lines | What its last line names |
|---|---|---|---|---|
| dev, once `v1-e42-t31` is applied there | This task's changes alone | `site_use_plan dev` | four | `v1-e42-t32 alone` |
| dev, if only `v1-e42-t30` is | `v1-e42-t31`'s too | `site_use_plan dev` | four | `v1-e42-t31 and v1-e42-t32 together` |
| dev, if neither is | `v1-e42-t30`'s and `v1-e42-t31`'s too | `site_use_plan dev` | five | `v1-e42-t30, v1-e42-t31 and v1-e42-t32 together` |
| prod, if [its nine changes](#prod-the-plan-and-the-apply) were never applied | Those nine, and all four tasks' | `cutting_access_plan prod` | ten | `v1-e42-t29, v1-e42-t30, v1-e42-t31 and v1-e42-t32` |
| prod, once those nine are applied, and not `v1-e42-t30` | `v1-e42-t30`'s, `v1-e42-t31`'s and this task's, and perhaps `v1-e42-t29`'s | `site_use_plan prod` | five | Each task it holds |
| prod, once `v1-e42-t30` is applied | This task's, and `v1-e42-t31`'s if it isn't applied | `site_use_plan prod` | four | `v1-e42-t32 alone`, or `v1-e42-t31 and v1-e42-t32 together` |

These tasks change the same four resources, so only the last line and the file tell the plans apart. [What was
recorded](#what-to-record) says what each environment has.

### Dev: reviews' plan, before the new tub

Paste [the two functions](#the-two-functions-of-this-apply) of *How the site is used* first, in a new terminal. `WT` is the checkout of
`dev` that applies dev.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
git fetch origin dev --quiet && git switch --quiet --detach origin/dev && git log --oneline -1
aws sso login --sso-session debate
site_use_plan dev
```
Success looks like exactly this, if `v1-e42-t31` is applied in dev:

```text
Plan: 0 to add, 4 to change, 0 to destroy.
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
OK: the four changes expected and no other. This plan is for v1-e42-t32 alone. Send the PM these lines and /tmp/site-use-dev-plan.txt
```

If the last line names another task too, that one was not applied yet. Tell the PM so. One apply then does them all.

### What the PM looks for in the file, for reviews

- **The function's policy** gains three statements, all on `debate-<env>-tub-activity` and each with `Null` on its keys `false`:
  - `KeepListAndDeleteReviews`: `dynamodb:Query`, `PutItem` and `DeleteItem`, on the key `REVIEWS`;
  - `KeepWhatFindsAnAccountsReviews`: `dynamodb:PutItem` and `DeleteItem`, on the keys `REVIEWS#OF#*`;
  - `AskADebaterForAReviewOnlyOnceInThirtyDays`: `dynamodb:Query` and `UpdateItem`, on the key `REVIEWS#ASKED`.
- **There is no `dynamodb:Scan`,** and no update on `REVIEWS`: the site can't change a review.
- **`TubAccounts`' policy** gains three statements on the same table:
  - `FindARemovedAccountsReviews`: `dynamodb:Query` and `DeleteItem`, on `REVIEWS#OF#*`;
  - `EraseARemovedAccountsReviews`: `dynamodb:DeleteItem`, on `REVIEWS`, with `ReturnValues` `NONE`. It has no query and no read there, so
    the command can't read a review;
  - `RefuseARemovedAccountsReviews`: `dynamodb:UpdateItem`, on `REVIEWS#ASKED`, with `ReturnValues` `NONE`.
- **The function's settings** gain `TUB_REVIEWS = "on"`.
- **Nothing is taken away,** no statement that was there changes, the table's own keys don't change, and nothing of the cut worker's does.
- **If the last line names `v1-e42-t31`, `v1-e42-t30` or `v1-e42-t29` too,** [requests'
  list](#what-the-pm-looks-for-in-the-file-for-feature-requests) and [the counts'](#what-the-pm-looks-for-in-the-file) as well.

**Stop here. Send the PM the lines and that file, and wait for the PM's word, the same day.** Never send the saved plan. If the PM
refuses the plan, delete it by [the block of *How the site is used*](#what-the-pm-looks-for-in-the-file).

### Dev: reviews' apply, then the tub

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal that holds the functions, after the PM's word and not on a Wednesday
```bash
cd "$WT"
site_use_apply dev
```
Success looks like `Apply complete! Resources: 0 added, 4 changed, 0 destroyed.` and `OK: applied. The saved plan is deleted.`, or
`1 added` if the plan held `v1-e42-t30` too. At `STOP:`, do not apply again: make a new plan, and send it to the PM.

Then deploy dev's tub from the same commit, by [its own runbook](evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront).
If cutting is on in dev, or the commit also holds a task that needs a new worker, keep [the order of the
deploys](#the-order-of-the-deploys), cutting off first included.

### Dev: the check, with a made-up debater's review

It takes about ten minutes. No test reaches AWS, so this is also the first time that AWS itself judges the new permissions.
Every debater uses Chrome with JavaScript on, so nothing here is tried in another browser or with JavaScript off (the coach, 2027-01-01).
The tests cover the page without JavaScript, and the coach's Delete button.

1. Make a debater nobody is, `debater.trial`, as [the guide's](../guides/evidence-search-accounts.md) *Add a student* says, with
   `--env dev`. In a private window of Chrome, sign in as `debater.trial` at `https://tub.dev.wfbdebate.com/`. The search page doesn't have
   the box: it is the first day.
2. Give the debater two earlier days of use. The block writes two counts of one search each, in dev and for this name alone. They
   go with the account in step 7, and expire in two days if they don't.

   **Operator command** (expected runtime seconds)
   Where: your Mac, anywhere
   ```bash
   two_earlier_days_in_dev() (
     case "$1" in debater.trial) ;; *) echo "STOP: this is for the made-up debater alone"; exit 1 ;; esac
     account=$(aws dynamodb query --profile debate-admin --region us-east-1 --no-cli-pager --table-name debate-dev-tub-activity --consistent-read \
       --key-condition-expression "pk = :debaters" --filter-expression "username = :name" --query "Items[].sk.S" --output text \
       --expression-attribute-values "{\":debaters\": {\"S\": \"USAGE#DEBATERS\"}, \":name\": {\"S\": \"$1\"}}") || { echo "STOP: the table could not be read"; exit 1; }
     if ! printf '%s' "$account" | grep -qE '^[A-Za-z0-9-]+$'; then echo "STOP: no one account of that name has signed in. Sign in as $1 first"; exit 1; fi
     for ago in 1 2; do
       item=$(TZ=America/Chicago jq -cn --arg account "$account" --argjson ago "$ago" '{pk: {S: "USAGE#DAYS"}, searches: {N: "1"},
         sk: {S: "DAY#\(now - $ago * 86400 | strflocaltime("%Y-%m-%d"))#\($account)"}, expires_at: {N: (now + 172800 | floor | tostring)}}')
       aws dynamodb put-item --profile debate-admin --region us-east-1 --no-cli-pager --table-name debate-dev-tub-activity --item "$item" || { echo "STOP: a day was not written"; exit 1; }
     done
     echo "OK: $1 has two earlier days of use"
   )
   two_earlier_days_in_dev debater.trial
   ```
   Success looks like one `OK:` line.
3. As `debater.trial`, load the search page. The box is there, and you can search without touching it. Choose **Some**, type `Please add a
   heliotrope button.` and press **Send**. The box says "Thank you. Your coach will read this." **Don't load the page again before you
   answer:** the box is on one page only.
4. Load the search page again. Then close the private window, open a new one and sign in there again. There is no box either time. Open
   `https://tub.dev.wfbdebate.com/coach/requests` there: it answers as a page that doesn't exist.
5. In your own window, sign in as the coach. Your search page has no box. Open **Coach**, then **Requests and reviews**. The review is
   there, with its username and date. Leave it, so that step 7 shows a removal erasing it.
6. **The words are in no log, and what you did is recorded.** This prints counts and no record. The word is the made-up one of step 3.

   **Operator command** (expected runtime seconds; read-only)
   Where: your Mac, anywhere
   ```bash
   for LOOKED_FOR in debate-dev-tub-app:heliotrope debate-dev-tub-audit:heliotrope debate-dev-tub-audit:reviews-viewed debate-dev-tub-audit:review-deleted; do
     echo "${LOOKED_FOR}: $(aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name "${LOOKED_FOR%%:*}" \
       --start-time "$(( ($(date +%s) - 3600) * 1000 ))" --filter-pattern "\"${LOOKED_FOR#*:}\"" --query 'length(events)' --output json)"
   done
   ```
   Success looks like `0`, `0`, `1` or more, then `0`, because you deleted no review by hand. A new record can take a minute to be found.
7. Remove the account, and see that its review goes too:

   **Operator command** (expected runtime ~1 min)
   Where: `$WT`
   ```bash
   cd "$WT"
   uv run debate-research tub users remove debater.trial --env dev
   ```
   *It asks* for the username again. Success looks like `Removed debater.trial. Its cuts, counts, requests and reviews are deleted.` and more.
   Load the coach's list again: the review is gone.

**If there is no box at step 3,** the function may just have started, or the look at the table was slow: nobody is asked for a minute
after one. Wait a minute and load the page again. If there is still none, this counts the looks that failed or were slow in the last hour:

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name debate-dev-tub-app \
  --start-time "$(( ($(date +%s) - 3600) * 1000 ))" --filter-pattern '"nobody was asked for a review"' --query 'events[].message' --output text
```
A line that names `StoreAccessDenied` means that the permission has not reached AWS yet, or is wrong. Tell the PM.

Send the PM the lines of step 6 and that the other steps passed. Record them in [What to record](#what-to-record).

### Prod: reviews' plan, the apply, then the tub

After the promotion that carries `v1-e42-t32` to `main`, and after dev's check. `MAIN_WT` is a clean `main` worktree with
prod's `owner.auto.tfvars`. Turn cutting off first ([step 1 of the order](#the-order-of-the-deploys)).

**If prod's nine changes were never applied,** don't use the blocks here. Go to [their plan](#prod-the-plan-and-the-apply), whose ten lines
carry this task's too, and then deploy prod's tub. **If they were applied,** paste [the two functions](#the-two-functions-of-this-apply) and:

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$MAIN_WT`, not on a Wednesday
```bash
cd "$MAIN_WT"
git pull --ff-only
git status --short
aws sso login --sso-session debate
site_use_plan prod
```
Success looks like nothing from `git status`, then one of prod's rows in [the table above](#which-plan-holds-reviews), and
`/tmp/site-use-prod-plan.txt` in the last line. The PM reads [the same things](#what-the-pm-looks-for-in-the-file-for-reviews).
After the PM's word:

**Operator command** (expected runtime ~1 min)
Where: `$MAIN_WT`, the terminal that holds the functions, not on a Wednesday
```bash
cd "$MAIN_WT"
site_use_apply prod
```
Success looks like dev's, with as many added as the plan said, and `OK: applied.`

Then go on with [the order of the deploys](#the-order-of-the-deploys), from step 2. From the day prod's tub holds this task, the guide's and
the policy's words on reviews hold in prod.

## The student's delete (`v1-e42-t04`)

Applied in dev on 2026-12-26 ([the record](#what-to-record)), and never in prod. It gave the tub's function the two deletes that
[`v1-e42-t23`](#the-coach-sees-students-cuts-v1-e42-t23) takes away. There is nothing to do here.

## The Anthropic key (`v1-e42-t14`)

It gives the cut worker a third key, Claude's own, so that a later routing file may send the two card prompts to Claude
through Anthropic ([ADR-0023](../adr/0023-which-provider-runs-the-card-prompts-in-prod.md#amendment-2026-12-26-a-students-web-cut-may-leave-bedrock)).
**It turns nothing on.** While every route in `config/model_routing.prod.yaml` is Bedrock's, the worker never asks for this
key, and a cut runs as it did before.

**The order, the same in dev and in prod, with cutting off throughout:**

1. The plan, the PM's word, and the apply.
2. The spending limits, then the key. **The limit exists before the key does.**
3. Deploy the tub, by [its own runbook](evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront),
   from a commit that holds `v1-e42-t14`. **The tub goes before the worker:** an older tub cannot read this task's two new
   outcomes, and one job that ended with either would break that student's *Cut a card* page for up to seven days.
   The same holds for `v1-e09-t70`'s two outcomes, `ARTICLE_IN_PDF` and `ARTICLE_DOES_NOT_SUPPORT`, and for
   `v1-e42-t19`'s, `CITE_NOT_CONFIRMED`. `v1-e42-t15` and `v1-e42-t26` keep this order too ([why](#a-new-image-later)).
4. Deploy the worker ([A new image, later](#a-new-image-later)).
5. Check the key from the worker.

**Never on a Wednesday,** except to turn cutting or the key off. Dev's steps wait until `v1-e42-t14` is on `dev`, and are done
before a worker is deployed whose routing file names Anthropic. Without the key, every cut on such a worker ends at once with
"Card cutting is not set up right now", at $0.

### Dev: the plan

**Done in dev on 2026-12-28, and so is the apply below** ([the record](#what-to-record)). Do neither again. What is left in dev
is [the limits, then the key](#dev-the-limits-then-the-key), and only when a route is to be Anthropic's.

In a new terminal, paste [the two functions](#the-two-functions) first. `WT` is the up-to-date checkout of `dev` that applies
dev, with its `owner.auto.tfvars`.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
git fetch origin dev --quiet && git switch --quiet --detach origin/dev && git log --oneline -1
aws sso login --sso-session debate
cutting_access_plan dev
```
Success looks like exactly this:

```text
Plan: 1 to add, 2 to change, 0 to destroy.
create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]
update module.tub_cut.aws_iam_role_policy.worker: policy
update module.tub_cut.aws_lambda_function.worker[0]: environment
OK: the three changes expected and no other. Send the PM these lines and /tmp/cutting-access-dev-plan.txt
```

The file also shows **a change to an output**, `tub_cut_provider_key_parameter_names`, which gains `anthropic-key`. That is a
name and not a resource, so it is in neither count.

**Stop here. Send the PM those lines and that file, and wait for the PM's word.** The file is the readable plan. It holds your
account id, and Terraform hides the secret values in it. Never send the saved plan. A line that starts `STOP:` says what is
wrong, and nothing has changed.

**If the PM refuses the plan,** delete it:

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
rm -f infrastructure/envs/dev/cutting-access.tfplan /tmp/cutting-access-dev-plan.txt
```
Success prints nothing.

### Dev: the apply

After the PM's word, and not on a Wednesday.

**Operator command** (expected runtime ~2 min)
Where: `$WT`, the terminal that holds the functions
```bash
cd "$WT"
cutting_access_apply dev
```
Success looks like `Apply complete! Resources: 1 added, 2 changed, 0 destroyed.` and `OK: applied. The saved plan is deleted.`
At `STOP:`, do not apply again: make a new plan, and send it to the PM.

### Dev: the limits, then the key

The coach does this in the [Claude Console](https://platform.claude.com), one screen at a time, in this order. **Never write
the key, a workspace's id or the organization's id in a chat, a report or a file.**

1. **Make the workspace.** On [Workspaces](https://platform.claude.com/settings/workspaces), create `web-cuts-dev`. *It shows*
   the new name in the list.
2. **Set its limit.** On [Spend limits](https://platform.claude.com/spending/spend-limits), under **Workspace limits**: choose
   `web-cuts-dev`, **Set limit**, $10. *It shows* a monthly spend limit of $10.
3. **Hold the command line to its own $229.**
   - On [API keys](https://platform.claude.com/keys/api-keys), find the key your command line uses in dev, and read which
     workspace it belongs to. *It shows* a workspace's name, perhaps the Default Workspace.
   - On **Spend limits**, set $229 on **that** workspace, whichever it is. *It shows* $229 beside it. If it says $229 already,
     go on.
   - **If the page refuses a limit there, stop and tell the PM, and do not raise the organization's limit.** The way out is
     then a workspace of its own for the command line.
   - Anthropic notes that a limit on the Default Workspace may not stop use from the Console itself.
4. **Only then raise the organization's limit,** with **Adjust limit**, from $229 to $239. *It shows* $239. If the page refuses,
   the account's own cap is lower: stop, and tell the PM.
5. **Make the service account.** On [Service accounts](https://platform.claude.com/keys/service-accounts), create
   `cut-worker-dev`. Then **Add to workspace**, `web-cuts-dev`, as a Workspace Developer. *It shows* the workspace on the
   account. The key belongs to this account and not to a person, so it does not stop when somebody leaves.
6. **Make the key.** On **API keys**, **Create key**, and **Somewhere else** if it first offers other ways. Linked account:
   `cut-worker-dev`. Scope: `web-cuts-dev`. Expires: **Never**. *It shows* the key once. Copy it, and leave the window open
   until step 7 says `2`. **If the Console does not offer Never, the organization has a maximum key life: stop, make no key,
   and tell the PM.**
7. **Store it.** In a new terminal, paste [the function that stores a key](#step-3--store-the-two-provider-keys) first.

   **Operator command** (expected runtime seconds)
   Where: the terminal that holds the function
   ```bash
   store_cut_worker_key dev anthropic-key
   ```
   *It shows* `2`: the placeholder was version 1.
8. **Clear the clipboard.**

   **Operator command** (expected runtime seconds)
   Where: your Mac, anywhere
   ```bash
   pbcopy < /dev/null
   ```
   *It shows* nothing. Then close the Console's window.
9. **See that it is stored.** This prints no key.

   **Operator command** (expected runtime seconds)
   Where: your Mac, anywhere
   ```bash
   aws ssm get-parameter --profile debate-admin --region us-east-1 --name /debate-dev-tub-cut/anthropic-key --with-decryption \
     --query "[Parameter.Name, Parameter.Version, contains(Parameter.Value, 'placeholder')]" --output text
   ```
   *It shows* the parameter's name, `2` and `False`.

### Dev: check it from the worker

After the tub and then the worker are deployed from a commit that holds `v1-e42-t14`. The worker reads its own key and asks
Anthropic for its list of models. That is not billed, and it holds nothing of ours. It works while cutting is off, and touches
no job, tally or switch.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_cut_deploy.sh dev --check-anthropic-key
```
Success looks like `Anthropic accepts the key debate-dev-tub-cut reads.` The other answers:

| It says | What to do |
|---|---|
| `Anthropic refused the key` | The key is wrong, disabled or deleted. [Replace it](#replace-the-key) |
| `holds no key for Anthropic` | The parameter still has the placeholder. Do step 7 |
| `Anthropic did not say, so nothing is known of the key` | Try again in a few minutes |
| `cannot check the key` | The worker's image is older than `v1-e42-t14`. Deploy it |

It shows that the permission, the network and the key work. It does not show that a cut works, or that money is left: a
[trial cut](#a-trial-cut-in-dev) does, once a route is Anthropic's.

**Then see that the worker's other permissions are as they were.** Paste [the role check](#step-7--read-it-back), the block that
ends `check_cut_worker_roles dev`, again. Success looks like sixteen lines that start `ok`.

**Send the PM the key check's line and the count of `ok` lines,** and record them in [What to record](#what-to-record).

### Prod: the plan and the apply

After the promotion that carries `v1-e42-t14` **and `v1-e42-t23`** to `main`, and after dev's check. It may be the same promotion
as `v1-e42-t13`'s: a merge does not reach a deployed worker. `MAIN_WT` is a clean `main` worktree with prod's `owner.auto.tfvars`. In a new
terminal, paste [the two functions](#the-two-functions) first.

**Operator command** (expected runtime ~1 min; changes nothing)
Where: `$MAIN_WT`, not on a Wednesday
```bash
cd "$MAIN_WT"
git pull --ff-only
git status --short
aws sso login --sso-session debate
cutting_access_plan prod
```
**This apply goes before prod's tub,** though it carries `v1-e42-t23`'s two changes, which in dev go after it. Prod's tub was
never given the permission to delete, so nothing is taken away from it ([what was
checked](#the-coach-sees-students-cuts-v1-e42-t23)). The 90 days are longer than the 7 that prod's bucket has now, and nobody has
cut a card in prod.

Success looks like nothing from `git status`, and then exactly this:

```text
Plan: 3 to add, 7 to change, 0 to destroy.
create module.evidence_search.aws_cognito_user_group.card_cutting
create module.evidence_search.aws_dynamodb_table.activity
create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment, memory_size
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
update module.tub_cut.aws_iam_role_policy.worker: policy
update module.tub_cut.aws_lambda_function.worker[0]: environment
update module.tub_cut.aws_s3_bucket_lifecycle_configuration.results: rule
OK: the ten changes expected and no other. It holds v1-e42-t29, v1-e42-t30, v1-e42-t31 and v1-e42-t32. It holds v1-e39-t44's memory too. Send the PM these lines and /tmp/cutting-access-prod-plan.txt
```

**Read the last line.** From a `main` that does not hold `v1-e42-t31` or `v1-e42-t32` yet, it says `and not` with their names instead. The
ten lines are the same, and [feature requests](#feature-requests-v1-e42-t31) or [reviews](#reviews-of-the-site-v1-e42-t32) then need an apply
of their own later.

**In the file, the PM checks that the function's policy gains no delete:** neither `DeleteACutJob` nor `DeleteACutsFiles` is in it,
on either side of the change. If one is on the old side, prod's tub was given the permission after all: stop, because this
apply would then take it away from a tub that is live. The file also shows changes to outputs, as dev's does.

The same ten lines carry `v1-e42-t29`'s and `v1-e42-t30`'s changes, one new statement in the function's policy and one new setting for
each. They also carry `v1-e42-t31`'s and `v1-e42-t32`'s: for each, three statements there, three in `TubAccounts`' policy and one setting.
What the PM looks for is [here](#what-the-pm-looks-for-in-the-file) for the first two,
[here](#what-the-pm-looks-for-in-the-file-for-feature-requests) for feature requests and
[here](#what-the-pm-looks-for-in-the-file-for-reviews) for reviews.

**Stop. Send the PM the lines and that file, and wait for the PM's word.** To delete a plan the PM refuses, use
dev's block with `prod` in both names, from `$MAIN_WT`.

**Operator command** (expected runtime ~2 min)
Where: `$MAIN_WT`, after the PM's word and not on a Wednesday
```bash
cd "$MAIN_WT"
cutting_access_apply prod
```
Success looks like `Apply complete! Resources: 3 added, 7 changed, 0 destroyed.` and `OK: applied.` Then make [the coach's permissions' checks](#the-coachs-cutting-commands-and-their-permissions-v1-e42-t09)
in prod too.

### Prod: the limits, the key and its check

[Dev's nine steps](#dev-the-limits-then-the-key) again, with these in place of dev's:

1. The workspace is `web-cuts-prod`.
2. Its limit: choose `web-cuts-prod`, **Set limit**, $30.
3. The command line's $229 is already on its workspace. Look that it still is, and change nothing.
4. The organization's limit goes up by $30, from $239 to $269.
5. The service account is `cut-worker-prod`, in `web-cuts-prod`.
6. The key's linked account is `cut-worker-prod` and its scope `web-cuts-prod`. **Never dev's key again:** its cuts would then
   count against dev's $10.
7. Store it:

   **Operator command** (expected runtime seconds)
   Where: the terminal that holds the function
   ```bash
   store_cut_worker_key prod anthropic-key
   ```
   *It shows* `2`.
8. Clear the clipboard, as in dev.
9. See that it is stored. This prints no key.

   **Operator command** (expected runtime seconds)
   Where: your Mac, anywhere
   ```bash
   aws ssm get-parameter --profile debate-admin --region us-east-1 --name /debate-prod-tub-cut/anthropic-key --with-decryption \
     --query "[Parameter.Name, Parameter.Version, contains(Parameter.Value, 'placeholder')]" --output text
   ```
   *It shows* the parameter's name, `2` and `False`.

Then deploy prod's tub, then prod's worker, both from `$MAIN_WT`, and check the key:

**Operator command** (expected runtime ~1 min)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
scripts/tub_cut_deploy.sh prod --check-anthropic-key
```
Success looks like `Anthropic accepts the key debate-prod-tub-cut reads.` Then paste [prod's role check](#prod), the block that
ends `check_cut_worker_roles prod`, again: sixteen `ok` lines. Send the PM both.

### Replace the key

Every summer, and at once if it may have been seen. The worker reads the key when a job starts, so nothing is deployed.

1. Make a second key, as in [dev's step 6](#dev-the-limits-then-the-key), for the same service account and workspace.
2. Store it as in step 7. *It shows* the next number, `3` the first time. Clear the clipboard.
3. Run the check. *It shows* that Anthropic accepts the key.
4. On **API keys**, **Disable** the old key, and run the check again. *It shows* the same. If it says the key was refused, you
   disabled the new one: **Re-enable** it.
5. **Delete** the old key.

### Turn it off at once

In this order, on any day, a Wednesday included. The first stops new cuts. The second refuses a running cut's next call.

**Operator command** (expected runtime seconds)
Where: any checkout that holds `v1-e42-t09`
```bash
uv run debate-research tub cutting off --env dev
```
Success looks like `Cutting is off in dev.` and what that stops. For prod, `--env prod`.

Then, in the Console, on **API keys**, **Disable** that environment's key. *It shows* the key as disabled. **Re-enable** undoes it.

## The order of the deploys

The same in dev and in prod (the PM's ruling of 2026-12-27). Do one environment to its end before the other, dev first.
**Never on a Wednesday.**

1. **Cutting off:** [`tub cutting off`](#turning-cutting-on-and-off), and it says `Cutting is off`. Do it even if cutting
   should be off already.
2. **The tub,** by its own runbook: [dev](evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront)
   or [prod](evidence-search.md#step-11--prod).
3. **The worker,** from the same commit: [A new image, later](#a-new-image-later).
4. **The check:** [which commit the worker is from, and what it selects with](#which-commit-the-deployed-worker-is-from).
5. **Cutting on,** only when the PM says so: [`tub cutting on`](#turning-cutting-on-and-off). Otherwise it stays off.
   **In prod it stays off until `v1-e42-t06` says that everything before the first grant is met.**

**Why cutting is off first.** Neither function can safely go first while students are cutting. An old tub may not be able
to read the record a new worker writes, and an old worker refuses a card type that a new tub offers. With cutting off, no
job is made between the two. A tub older than `v1-e09-t52` can't read a card with a dated role, such as "(as of 2018)", from
a worker that holds it.

**The tub also goes before the worker for credentials that a model writes** (`v1-e42-t10`). The new worker puts them in a card,
and only the new tub says on the card's page that an AI model wrote them. An older tub calls them unconfirmed and doesn't say
who wrote them. Since `cite.choose` 1.1.0 was pinned on 2026-12-31, the new tub's form also says that an AI model looks for the
credentials. An old worker doesn't, so cutting stays off until the worker is deployed too. Roll back in the other order: the
worker first, then the tub, with cutting off.

**Where a Terraform apply goes.** An apply that adds something goes before the tub. One that takes something away goes after it.
Before the tub means after step 1 and before step 2, and a key, such as one for a route to another model, is stored there too.
After it means between steps 2 and 3. [The 90 days](#the-coach-sees-students-cuts-v1-e42-t23) take a permission away, so in dev they go
after the tub. In prod they are in one plan with things that add, and that plan goes before the tub, because prod's tub never
had the permission. [How the site is used](#how-the-site-is-used-v1-e42-t30) only adds, so it goes before the tub in both, and in prod
[the read of dev](#what-cuts-cost-and-how-many-cards-v1-e42-t29) goes with it. [Feature requests](#feature-requests-v1-e42-t31) and
[reviews](#reviews-of-the-site-v1-e42-t32) only add too, so they go before the tub in both.

## Which commit the deployed worker is from

`debate-research tub cutting on` changes nothing until you say, with `--worker-checked`, that you made this check. Do it
**before** you turn cutting on, in each environment, and again after any deploy or rollback. The build must hold:

- **`v1-e42-t03`.** An older image does not read the switch, so `off` would not stop its running cuts, and every
  cut would count at the full $0.75.
- **`v1-e09-t43`.** An older image can leave text out of a card's middle.
- **The `card.select` version the coach chose for students:** 1.1.0, for LD debaters, since 2026-12-29. An older one is
  refused in prod.

The deploy script tags each image with the commit it was built from. This reads the digest the function runs,
finds its tag, and looks in that commit for the code the first two added. Then it reads, from the same commit, the
version of `cite.choose` the worker asks for an author's credentials (`v1-e42-t10`), the `card.select` versions it sends
and the model its routing file sends them to.

**Operator command** (expected runtime seconds; read-only)
Where: any checkout of this repository
```bash
cut_worker_commit() (
  name="debate-$1-tub-cut"
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  image=$(aws lambda get-function --profile debate-admin --region us-east-1 --no-cli-pager --function-name "$name" --query Code.ResolvedImageUri --output text) || { echo "STOP: the function could not be read"; exit 1; }
  built_from=$(aws ecr describe-images --profile debate-admin --region us-east-1 --no-cli-pager --repository-name "$name" --image-ids "imageDigest=${image##*@}" --query 'imageDetails[0].imageTags[0]' --output text) || { echo "STOP: the image it runs is not in the repository"; exit 1; }
  echo "${name} runs an image built from ${built_from}"
  if ! printf '%s' "$built_from" | grep -qE '^[0-9a-f]{40}$'; then echo "STOP: that is not a commit alone, so what it holds is not known. Deploy the worker again from a clean checkout"; exit 1; fi
  if ! git cat-file -e "${built_from}^{commit}" 2> /dev/null; then echo "STOP: this checkout does not have that commit. Run git fetch origin, then paste this again"; exit 1; fi
  if git cat-file -e "${built_from}:packages/debate_core/src/debate_core/application/cut_jobs/spending.py" 2> /dev/null; then echo "OK: that commit holds v1-e42-t03"; else echo "STOP: that commit is older than v1-e42-t03. Deploy the worker again before cutting is turned on"; exit 1; fi
  if git grep -q 'def join_passages' "$built_from" -- packages/debate_core/src/debate_core/evidence/paragraph_edges.py 2> /dev/null; then echo "OK: that commit holds v1-e09-t43"; else echo "STOP: that commit is older than v1-e09-t43. Deploy the worker again before cutting is turned on"; exit 1; fi
  selector=packages/debate_core/src/debate_core/application/card_selection.py
  select=$(git show "${built_from}:${selector}" 2> /dev/null | sed -nE 's/^CARD_SELECT_VERSION: Final = "([^"]+)"$/\1/p')
  typed=$(git show "${built_from}:${selector}" 2> /dev/null | sed -nE 's/^CARD_SELECT_TYPED_VERSION: Final\[str \| None\] = "?([^"]+)"?$/\1/p')
  routing=$(git show "${built_from}:config/cut_worker.toml" 2> /dev/null | sed -nE 's/^routing_file = "([^"]+)"$/\1/p')
  model=$(git show "${built_from}:${routing}" 2> /dev/null | awk '/^[^ #]/ { part = $1; name = "" } /^  [^ #]/ { name = $1 } $1 == "model_id:" && part == "routes:" && name == "complex_reasoning:" { shared = $2 } $1 == "model_id:" && part == "prompt_routes:" && name == "card.select:" { own = $2 } END { print (own != "" ? own : shared) }')
  if [ -z "$select" ] || [ -z "$typed" ] || [ -z "$model" ]; then echo "STOP: what that commit selects with could not be read. Tell the PM"; exit 1; fi
  worker=packages/debate_workers/src/debate_workers/container.py
  cites=$(git show "${built_from}:packages/debate_core/src/debate_core/application/cite_choice.py" 2> /dev/null | sed -nE 's/^PROMOTED_CITE_CHOOSE_VERSION: Final\[str \| None\] = "?([^"]+)"?$/\1/p')
  if ! git grep -q '[( ]chooser=cite_chooser(' "$built_from" -- "$worker" 2> /dev/null; then cites=None; fi
  if [ -z "$cites" ]; then echo "STOP: which cite.choose that commit asks could not be read. Tell the PM"; exit 1; fi
  if [ "$cites" = None ]; then echo "It asks no model for an author's credentials"; else echo "It looks for an author's credentials with cite.choose ${cites}"; fi
  if [ "$typed" = None ]; then for_a_type="has no version for a cut with a card type"; else for_a_type="with ${typed} for a cut with a card type"; fi
  echo "It selects with card.select ${select} on ${model}, and ${for_a_type}"
  case "${select} ${typed}" in
    "1.1.0 None") echo "OK: the coach chose card.select 1.1.0 for LD debaters on 2026-12-29. Send the PM the line above, and wait for the PM's word" ;;
    "1.0.0 None") if [ "$1" = prod ]; then echo "STOP: card.select ${select} is not for students, so cutting stays off in prod"; exit 1; else echo "NOT FOR STUDENTS: the coach alone may try card.select ${select}, in dev, with nobody in the card-cutting group"; fi ;;
    *) echo "NEW VERSION: the coach has not chosen this one for students yet. Send the PM the line above, and wait for the PM's word" ;;
  esac
)
cut_worker_commit dev
```
Success looks like `debate-dev-tub-cut runs an image built from <commit>`, `OK: that commit holds v1-e42-t03`,
`OK: that commit holds v1-e09-t43`, a line about the author's credentials, the line that starts `It selects with`, and an
`OK:` line. For prod, run
`cut_worker_commit prod` in the same terminal.

**The line about credentials** reads `It looks for an author's credentials with cite.choose 1.1.0`, or the version that
`config/promoted.yaml` pinned in that commit. For a worker from before the pin of 2026-12-31 it reads `It asks no model for an
author's credentials`.

**Today the line reads** `It selects with card.select 1.1.0 on anthropic.claude-sonnet-4-6, and has no version for a cut
with a card type`, and the last one starts `OK: the coach chose card.select 1.1.0`. A last line that starts
`NEW VERSION:` or `NOT FOR STUDENTS:` is not an `OK:`, and no student has cutting while it says so.

At `STOP: that commit is older`, deploy the worker again ([A new image, later](#a-new-image-later)) and check
again. Dev's first image, from `d17cd2cc`, holds `v1-e42-t03` and not `v1-e09-t43`.

## Turning cutting on and off

**Nobody turns cutting on until the PM says so.** It is the last step of [the order](#the-order-of-the-deploys), after both
deploys and the check, and after the applies above.

**`tub cutting on` refuses without `--worker-checked`,** and then nothing changes and nothing is recorded. The refusal
lists what the build must hold. `off` and `status` never ask.

These commands never read a cut. The coach reads students' cuts on the tub, where each opening is recorded first. The
coach's `TubAccounts` credentials could still show one: a delete written by hand could return the job it was aimed at, with what the student typed
([ADR-0021](../adr/0021-students-cut-a-card-on-the-tub.md)). So never write one.

The commands are in the coach's guide:
[web cutting](../guides/evidence-search-accounts.md#web-cutting-the-switch-the-spend-and-who-may-cut). **To stop every
cut at once**, in either environment and at any time, a Wednesday included:

**Operator command** (expected runtime seconds)
Where: any checkout that holds `v1-e42-t09`
```bash
uv run debate-research tub cutting off --env prod
```
Success looks like `Cutting is off in prod. No new cut starts, and a running one stops before its next article.`

**If the worker's log warns `a model call used more input tokens than its bound`** (`v1-e42-t25`, in `debate-dev-tub-cut` or
`debate-prod-tub-cut`): turn cutting off in that environment if a cut also cost more than $0.75, and send the line to the PM, who can put
that call back to one token a byte. The line holds a prompt, a model and two counts, and nothing of the cut.

## A trial cut in dev

The coach cuts one card on the dev tub, turns cutting off, and takes the card off the list. It is a check, not a card to use.
Nobody is in the `card-cutting` group while it runs. **Not on a Wednesday.** `v1-e42-t04`'s ac5 was this trial, on 2026-12-26,
when a cut could still be deleted.

First, [the order of the deploys](#the-order-of-the-deploys), steps 1 to 4: cutting off, the tub, the worker, and the check, which
prints its two `OK:` lines and what the worker selects with.

**It costs about $0.10,** ADR-0021's planning figure. Its limit is the $0.75 it reserves, which one call could pass only by using more
than its [measured bound](../adr/0021-students-cut-a-card-on-the-tub.md#2-spending-reserved-before-the-job-held-again-before-each-call).

**1. Turn cutting on, in dev.**

**Operator command** (expected runtime seconds)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```
Success looks like `Cutting is on in dev, for you and for the accounts you gave it to.`

**2. Cut one card.** Sign in to `https://tub.dev.wfbdebate.com/cut` as the coach. Type one sentence of your own, with no name in
it, and paste the link of a public article you chose. Press *Cut a card* and wait on the page, a minute or two and
fifteen at the most. If it fails with a reason, that still counts as the one job: go on.
To check `v1-e42-t33`, paste the link of an arXiv paper's PDF: the card's cite should name its authors, title and date, with no `[ADD`.

**3. Turn cutting off,** as soon as the page says the cut is finished or has failed. Before that, `off` can end it.

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
```
Success looks like `Cutting is off in dev. No new cut starts, and a running one stops before its next article.`

**4. See that the job is there.** `JOB` is the 32 letters and digits at the end of the card page's address. The block
prints the job's key and its files' names, never the sentence or the card.

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, one terminal for this step and step 6
```bash
what_a_job_left_in_dev() (
  if ! printf '%s' "$1" | grep -qE '^[0-9a-f]{32}$'; then echo "STOP: that is not a job id"; exit 1; fi
  row=$(aws dynamodb get-item --profile debate-admin --region us-east-1 --no-cli-pager --table-name debate-dev-tub-cut --consistent-read --key "{\"pk\":{\"S\":\"JOB#$1\"},\"sk\":{\"S\":\"JOB\"}}" --projection-expression pk --query 'Item.pk.S' --output text) || { echo "STOP: the table could not be read"; exit 1; }
  files=$(aws s3api list-objects-v2 --profile debate-admin --region us-east-1 --no-cli-pager --bucket debate-dev-tub-cuts-a7508de8 --prefix "jobs/$1/" --query 'length(Contents || `[]`)' --output text) || { echo "STOP: the bucket could not be read"; exit 1; }
  if [ "$row" = None ] && [ "$files" = 0 ]; then echo "GONE: no row in the table and no file in the bucket"; else echo "THERE: row ${row}, files ${files}"; fi
)
JOB=put-the-job-id-here
what_a_job_left_in_dev "$JOB"
```
Success looks like `THERE: row JOB#<the id>, files 2`, or `files 0` for a cut that failed. `GONE` means the id is
wrong, because no page deletes a cut.

**5. Take it off the list.** On the card's page, press *Remove from my list*, and then *OK*. Success looks like the form with *The
cut is off your list.* The card's address now says that there is nothing there.

**6. See that nothing was erased.**

**Operator command** (expected runtime seconds; read-only)
Where: the same terminal
```bash
what_a_job_left_in_dev "$JOB"
```
Success looks like the same `THERE:` line as in step 4. Both are erased within days of the ninetieth day.

**7. What it cost, and that cutting is off.**

**Operator command** (expected runtime seconds; read-only)
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting usage --env dev
uv run debate-research tub cutting status --env dev
```
Success looks like one cut in the total, at about $0.10 and never over $0.75, and `Cutting is off in dev.` Taking a cut off the
list does not take it out of the figures. A student's card that joins two distant parts of its article is left out of the count, and
its dollars stay in (`v1-e42-t22`). So the total can show dollars with fewer cuts than were made, or with none.

## The coach goes past their own limit, in dev

`v1-e42-t18`'s ac6, once. The coach makes the day's three cuts and one more past the limit. **Not on a Wednesday.** At ADR-0021's
planning figure the four cost about $0.40. Do it on a day with no other web cuts in dev: the site's $2 a day stops a cut that would
start with more than $1.25 already spent or held, and the coach can't go past that.

**1. Deploy dev's tub,** and nothing else: [the tub's own runbook, step
8](evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront). Turn cutting off before it. The worker can
stay as it is: it reads a job written by the newer tub and leaves the new mark alone. (If a pinned prompt or the web cuts' route also
changed since the last deploy, follow [the order of the deploys](#the-order-of-the-deploys) instead.) No Terraform apply is needed.

**2. Turn cutting on,** as in [the trial cut](#a-trial-cut-in-dev), step 1.

**3. Make three cuts.** Sign in to `https://tub.dev.wfbdebate.com/cut` as the coach. Cut three cards as in the trial cut's step 2,
one after the other. A cut that fails before it costs anything gives its count back, so make another. *It shows* no dollar
figure on the form while cuts are left.

**4. Make one more.** Open the form again. *It shows* `You have reached your limit of 3 cuts a day.` with the day's count and cost, and an
empty box, *Cut one more card past my limit*. Press *Cut a card* without ticking it: the browser asks for the box, and nothing you typed is
lost. Tick it and press again. The cut starts. Afterwards open the form once more: the box is empty again.

**5. Turn cutting off, and read the figures.**

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
uv run debate-research tub cutting usage --env dev
```
Success looks like today's row for the coach's account with `4` under *Cuts* and `1` under *Past limit*. *Cuts* is lower if a cut gave its
count back, and *Past limit* never is.

## The coach sees a made-up student's cut, in dev

`v1-e42-t23`'s ac7, once, after [dev's apply](#dev-the-apply). The coach plays a student who doesn't exist, sees the cut as the coach,
takes it off the student's list, and still sees it as the coach. **Not on a Wednesday.** It costs what one trial cut does.

**The account is made up and held by the coach alone.** No debater signs in to it, its sentence is one the coach made up, and it is
removed at the end. While the check runs it is the only account in dev's `card-cutting` group: the rule that nobody is in that
group before `v1-e42-t06`'s first grant is about debaters, and this check's cut is not a card to use.

**1. Make the account, and turn cutting on.**

**Operator command** (expected runtime ~1 min)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
aws sso login --sso-session debate
export TUB_USER_POOL_ID="$(AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev output -raw evidence_search_user_pool_id)"
uv run debate-research tub users add debater.example --role student --cutting --env dev
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```
Success looks like `Created debater.example (student).` with a temporary password, and `Cutting is on in dev, for you and for the
accounts you gave it to.` Never put the password in a chat or a report.

**2. Cut one card as the student.** In an Incognito window, sign in to `https://tub.dev.wfbdebate.com/cut` as `debater.example`, with
the temporary password and an authenticator app. Above the form, read that the coach can see everything. Type a sentence you made
up, with no name in it, paste the link of a public article, and press *Cut a card*. Wait until it is finished or has failed.

**3. Turn cutting off.**

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
```
Success looks like `Cutting is off in dev. No new cut starts, and a running one stops before its next article.`

**4. See it as the coach.** In your usual window, signed in as the coach, open **Coach**, then **What debaters cut**. Success looks like
`debater.example` in the table, with `1` under *Cuts in the last 30 days*. Choose it: the cut is on that debater's page. Open the cut:
the sentence, the link, and the card or why there was none are there, and there is no button to copy, download or remove anything. The
only button is [*Stop cutting*](#a-coach-stops-one-student-v1-e42-t24).

**5. Remove it as the student.** In the Incognito window, on the cut's page, press *Remove from my list*, then *OK*. Success looks like
*The cut is off your list.* Then open `https://tub.dev.wfbdebate.com/coach/cuts` in the same window. The student is refused.

**6. See it again as the coach.** Load the debater's page again. Success looks like the same cut, now marked *Removed from the student's list.*,
and its page still opens.

**7. See that each opening was recorded.** This counts the last hour's records and prints none.

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
for ACTION in student-cuts-listed one-students-cuts-listed student-cut-viewed; do
  echo "${ACTION}: $(aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name debate-dev-tub-audit \
    --start-time "$(( ($(date +%s) - 3600) * 1000 ))" --filter-pattern "\"${ACTION}\"" --query 'length(events)' --output json)"
done
```
Success looks like a number of at least `1` after `student-cuts-listed`, and at least `2` after each of the others. A new record can take a minute to be found.

**8. Remove the account.**

**Operator command** (expected runtime ~1 min)
Where: `$WT`, the terminal of step 1
```bash
cd "$WT"
uv run debate-research tub users remove debater.example --env dev
```
Success looks like `Removed debater.example. Its cuts, counts, requests and reviews are deleted. Any open session ends within five minutes.` Load *What debaters
cut* once more: `debater.example` is gone from it.

## A new image, later

One command, from an up-to-date checkout of `dev`, or for prod from a clean `main` worktree. It builds and
pushes the image, points the function at its digest, reads the digest back and invokes the worker with the
job id no job has. Terraform is not involved, and the `tub_cut_image_digest` line stays as it is.

**Operator command** (expected runtime ~5 min)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
scripts/tub_cut_deploy.sh dev
```
Success looks like `Deployed <commit> to dev's cut worker.` and the digest the function runs. For prod, give
`prod`, from `$MAIN_WT`.

**This is step 3 of [the order of the deploys](#the-order-of-the-deploys), and never the first.** A change to
`config/cut_worker.toml`, the routing file or a prompt reaches the worker only this way. The tub's *Cut a card* page
follows the same files from its own image, so both are deployed. A
routing file that names another model changes the worker's role too, so plan and apply before you deploy. One that names
Anthropic needs [its key](#the-anthropic-key-v1-e42-t14) stored first.

**What an older tub gets wrong,** and so why the tub comes before the worker. Since
`v1-e42-t15` a cut's record also says whether every word of the card is underlined, and the card's page warns the student
when it is so. A tub from before that task opens such a record as it always did, and nothing breaks. But it shows no
warning, so a student could take a card with every word underlined and not be told.

The other way round is safe. A new tub shows no such warning for a cut that an older worker made, because that record
does not say. The page's other new warning, for a card of more than 750 words, needs the new tub alone. It shows on
older cards too.

`v1-e42-t19` adds a reason a cut can end with, `CITE_NOT_CONFIRMED`: a passage matched its article, and only its cite
could not be confirmed. A tub that holds `v1-e42-t14` but not `v1-e42-t19` still opens
the page, but the page says "Something went wrong on our side. Try again, and tell your coach if it repeats.", which is
untrue. A tub older than `v1-e42-t14` cannot open that student's *Cut a card* page for up to seven days. The other way
round is safe here too: an older worker never gives this reason, so the page shows the old words.

**A card that joins two distant parts of the article** (`v1-e42-t22`). A cut's record now also says, yes or no, whether
its card joins two parts that lie more than 5,000 characters apart in the article. A student can read such a card on its
page but not copy or download it, and that cut doesn't count toward the day's cuts. The coach can copy and download
their own, and it counts. This is why the tub goes before the worker here too, with cutting off:

- **An older tub, a new worker's record.** The page opens as it always did, and nothing breaks. But it shows no warning
  and both buttons, so a student could copy or download the joined card. The new worker gives the count back all the
  same. So deploy the tub first, and never roll the tub back alone while cutting is on.
- **A new tub, an older worker's record.** That record has no answer. A student can still read the card, but can't copy
  or download it, and the page says that this site can't tell. The cut counts. This holds for every card a student cut
  before the new worker, until its seven days are over. The coach's own page shows both buttons and no warning. The coach's
  list of students' cuts shows no mark for it, because nobody knows.
- **What a student can still do.** The page shows the whole card, so a student can select its text by hand, print the
  page or take a picture of it. Nothing tries to stop that, and nothing records it.

**The coach sees students' cuts** (`v1-e42-t23`). A cut's record now also holds the student's username and, when they take it off their
list, the time. Its last day is 90 days after the request.

- **An older tub, a new record.** It ignores both. So a student would again see a cut they took off their list, and the page would
  still promise that the cut is shown only to them. Its *Delete this cut* fails once dev's or prod's apply is done, and says so. **Never roll
  the tub back alone while cutting is on.**
- **An older worker, a new record.** It reads the record, ignores both and cuts the card. Nothing breaks, which is why the tub may go
  first.
- **A new tub, a record from before.** The coach's list shows it with *Username not recorded*, until it is erased within days of its
  seventh.

**A card whose cite has a gap** (`v1-e42-t26`). When a card's words were checked and only its author, title, publication or date could
not be confirmed, the job now ends as done with the card, and its record names the parts in `cite_gaps`. In the table the record's
`state` still reads `FAILED`, with `CITE_NOT_CONFIRMED`. That is on purpose, for a tub that does not know `cite_gaps`. The audit and the
worker's log say `DONE`.

- **An older tub, a new worker's record.** The page says that no card was cut, in `v1-e42-t19`'s words for a cite that could not be
  confirmed. It never shows the card or says that it is ready. The student loses the card until the tub is deployed, and the cut
  counts. So the tub goes first, with cutting off.
- **A new tub, an older worker's record.** It opens as before. An older worker gives no card with a gap, so the page says that the cite
  could not be confirmed. Cuts end as they did until the worker is deployed.

**A cite's missing parts are filled in first** (`v1-e42-t27`). The person who cut such a card types in the missing parts on its page,
and their record then has one more attribute, `cite_answers`. Only the tub changes. The worker neither reads nor writes it, so a worker
with `v1-e42-t26` needs no new image, and there is nothing to apply.

- **A new tub, a record from before.** A card with a gap has no answers, so its page asks for them, and Copy card and the download wait.
- **An older tub, a record with answers.** A tub with `v1-e42-t26` and not this one ignores them. The page opens and shows the marks
  again, never as filled in, and says that the cite is not finished. But it has no fields, and both buttons, so a card can be copied or
  downloaded with its marks. A tub from before `v1-e42-t26` says that no card was cut. Nothing is lost: the answers are there again when
  the newer tub is. **Never roll the tub back alone while cutting is on.**
- **"Your card can't be opened right now" on a download alone.** The tub changes the cite inside the file the worker wrote. When that file
  is not one card with the marks its record names, it gives nothing, records nothing, and logs `the Word file of cut job ... could not
  be finished`. The line has the job's id and no word of the card. Tell the maintainer.

**The count of cards** (`v1-e42-t29`). A cut that ends with a card its owner can save now also adds one to a count in the job table. It is
an item of its own, and the cut's record is what it was.

- **A new tub, an older worker.** *Spending and cards* has its dollars and its rows, and says that no card has been counted yet. The first
  card the new worker finishes starts the count, and its day is the one the page names. Cards from before it are never counted.
- **An older tub, a new worker.** Nothing on its pages changes, because it never asks for that item. The count goes up all the same.
- **The worker rolled back.** Cards finished until the newer one is back are missing from the count, and the page can't say so. Write the
  two times down in [What to record](#what-to-record).

## Rolling back

The repository keeps the last five images. List them, newest first:

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws ecr describe-images --profile debate-admin --region us-east-1 --repository-name debate-dev-tub-cut \
  --query 'reverse(sort_by(imageDetails,&imagePushedAt))[].[imagePushedAt,imageDigest,imageTags[0]]' --output text
```
Success looks like up to five lines, each with a date, a digest and the commit it was built from.

Point the function at an earlier one, then read it back:

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
ROLLBACK_DIGEST='sha256:the-digest-from-the-list'
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else ACCOUNT=$(aws sts get-caller-identity --profile debate-dev-tub-deployer --query Account --output text) && aws lambda update-function-code --profile debate-dev-tub-deployer --region us-east-1 --function-name debate-dev-tub-cut --image-uri "${ACCOUNT}.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub-cut@${ROLLBACK_DIGEST}" --query LastUpdateStatus --output text && aws lambda wait function-updated --profile debate-dev-tub-deployer --region us-east-1 --function-name debate-dev-tub-cut && scripts/tub_cut_deploy.sh dev --read-back; fi
```
Success looks like `InProgress`, then `{"outcome": "not-claimed"}`. For prod, use prod's names and
profile, from `$MAIN_WT`.

If the function is ever destroyed, the digest in `owner.auto.tfvars` may be older than the five images kept.
Replace it with one from the list before the plan that creates the function again.

## What to record

Each environment's outcome goes here, with no key and no account id: the date, the two plans' summary lines
and who read them, both applies' last lines, the key check's versions, the image's digest, the read-back's
answer, the settings' six lines, and the count of `ok` lines.

**Dev, 2026-12-24.** The PM read both plans before their applies.

| What | Outcome |
|---|---|
| First plan and apply, without the function | 17 to add, 3 to change, 0 to destroy; applied the same |
| Image | Built and pushed from `d17cd2cc`, digest `sha256:633c5946a51e625c77757c5955e094a7da1b3fb8be9c5e6f8ad3f6da82399b83` |
| Second plan and apply, the function | 2 to add; `2 added, 0 changed, 0 destroyed` |
| Read-back | `{"outcome": "not-claimed"}`: the worker starts, and claimed nothing |
| The settings' six lines | All as expected |
| The roles | 14 `ok` lines of 14 |
| The provider keys | Not stored: both parameters still hold Terraform's placeholder. The worker runs without them |

This image holds `v1-e42-t03`, so it settles its jobs and reads the switch. It does not hold
`v1-e09-t43`, so it is deployed again before cutting is ever turned on.

**Prod, 2026-12-25,** from `main` at `f325570`. The PM read both plans before their applies.

| What | Outcome |
|---|---|
| First plan and apply, without the function | 17 to add, 4 to change, 0 to destroy; applied the same. The fourth change is `v1-e39-t37`'s temporary storage |
| Image | Built and pushed, digest `sha256:f73a29dd634373db3f1f305d776659ec4b8fffdce5bb675bd447038a2756a1a8` |
| Second plan and apply, the function | 2 to add; `2 added, 0 changed, 0 destroyed` |
| Read-back | `{"outcome": "not-claimed"}`: the worker starts, and claimed nothing |
| The settings' six lines | All as expected, the same as dev's: `2048 900 arm64 Successful`, six variables and no `DEBATE_` one, `3`, `0 600`, the index `ACTIVE` with keys only, `expires_at ENABLED` |
| The roles | 14 `ok` lines of 14 |
| The provider keys | Not stored: both parameters still hold Terraform's placeholder. The worker runs without them |

**Cutting stays off in prod until `v1-e42-t11`.** This image does not hold `v1-e09-t43`, so it is replaced before cutting is
ever turned on.

For `v1-e42-t09`, in each environment: the date, the plan's `Plan:` line and who read it, the apply's last line,
and the read-back's three lines. Before cutting is turned on: every line of the check, with the commit the worker runs and
what it selects with.
For `v1-e42-t14`, in each environment: the date, the plan's `Plan:` line and who read it, the apply's last line, that the two
limits were set before the key, the key's version, the check's line, and the count of `ok` lines. No key, no id and no length.
For `v1-e42-t23`, in dev: the date, the commit the tub runs, the plan's `Plan:` line and who read it, the apply's last line, the count
of `ok` lines, and each step of the made-up student's cut, with the two counts of step 7. In prod: the same as for `v1-e42-t14`, since
it is one plan. From that day the policy's version 1.30 holds in that environment. No sentence and no link.
For `v1-e42-t29`, in prod: the commit both functions run. Its apply is in the plan of `v1-e42-t30`. In both environments: that the page and `tub cutting usage` agreed, and the day the count of cards starts from. No username and no
figure of one debater's.
For `v1-e42-t30`, in each environment: the date, which plan it was, its `Plan:` line and who read it, the apply's last line, the commit
the tub runs, and the day counting started. In dev: the milliseconds of the connection, the first write and the second. No count.
For `v1-e42-t31`, in each environment: the date, which tasks the plan's last line named, its `Plan:` line and who read it, the apply's last
line, the commit the tub runs, and that dev's check passed. No request, no username and no key of a request.
For `v1-e42-t32`, in each environment: the same as for `v1-e42-t31`, and no review, no username and no key of a review. The school's
answer on reviews is in already: around the start of December 2026 the coach asked the school about surveying students for another
purpose, and the school was fine with it. The coach takes that answer to cover reviews of the site too. The coach notifies the
school if a student writes something worrying, and the school set no other rule.

**`v1-e42-t09`, dev, 2026-12-26,** from `57a7aa03`. The PM read the full plan before the apply.

| What | Outcome |
|---|---|
| Plan | `Plan: 1 to add, 4 to change, 0 to destroy.`, the five changes expected and no other |
| Apply | `1 added, 4 changed, 0 destroyed`, and the saved plan deleted |
| The tub afterwards | `/healthz` answers `{"status":"ok"}` |
| Read-back, as `TubAccounts` | `OK: the switch may be read`, `OK: a job's record is refused` |
| The switch | `Cutting is off in dev.` Nobody is in the `card-cutting` group |

**Prod is not applied yet.** The promotion of 2026-12-26 carries `v1-e42-t09`, and the apply is done before prod's
worker is deployed for `v1-e42-t11`, in [one plan with the Anthropic key's, the 90 days and the counts of
use](#prod-the-plan-and-the-apply), from a `main` that holds `v1-e42-t30`.

**`v1-e42-t14`, dev, 2026-12-28,** the plan and the apply, from `75ffa30b`. The PM read the full plan before the apply.

| What | Outcome |
|---|---|
| Plan | `Plan: 1 to add, 2 to change, 0 to destroy.`, the three changes expected and no other |
| Apply | `1 added, 2 changed, 0 destroyed`, and the saved plan deleted |
| The key | Not made. The parameter holds Terraform's placeholder, and every route is Bedrock's |
| Cutting | Not turned on |
| Not done yet | The limits, the key, its check from the worker and the count of `ok` lines, which wait for a route that is Anthropic's |

**Dev, 2026-12-29: the tub, `v1-e42-t23`'s 90 days, then the worker,** all from `f7016e6`. The PM read the full plan before the
apply. Cutting was off until the journey.

| What | Outcome |
|---|---|
| The tub | Deployed first, from `f7016e6` |
| Plan, the 90 days | `Plan: 0 to add, 2 to change, 0 to destroy.`, the two changes expected and no other |
| Apply | Done the same day |
| The roles | 16 `ok` lines of 16 |
| The worker | Deployed from `f7016e6`, digest `sha256:0cf92c545b7ec45dcebc56b8e2cf370f0a85f2c77b099ad14e8fcc5605ca7455`; read-back `{"outcome": "not-claimed"}` |
| It selects with | `card.select` 1.1.0, and no version for a cut with a card type |
| The made-up student's journey | Every step passed: [the record](../data/web-cutting-dev-journey.md) |
| The coach's own three cuts | Each gave a card. One lacked its date, and the coach filled it in |
| The day's cuts, by `tub cutting usage` | 6, for $0.5249: the student's three and the coach's three. None was past the limit |
| The switch, afterwards | Off |
| Not done that day | The check past the coach's own daily limit (`v1-e42-t18`) and the arXiv cut (`v1-e42-t33`), both done on 2027-01-01, below |

From this day the policy's 90 days hold in dev.

**Dev, 2027-01-01: one plan for `v1-e42-t30` and `v1-e42-t31`, the tub, then the worker,** all from `ecd3deea`. The PM read the full
plan before the apply. Cutting was off until the checks of the worker.

| What | Outcome |
|---|---|
| Plan | For both tasks: `Plan: 1 to add, 4 to change, 0 to destroy.`, the five changes expected and no other |
| Apply | `1 added, 4 changed, 0 destroyed`, and the saved plan deleted |
| The tub | Deployed first, and the five checks from outside passed |
| The counts of use | Counting started this day. The first write took 51 ms and the second 40 ms. Two lines say that a connection took 19 s and 228 s. The PM read them as no real wait: the time can include an environment that stood still (`v1-e42-t44`) |
| Feature requests | The check with a made-up debater passed |
| The worker | It selects with `card.select` 1.1.0, with no version for a cut with a card type, and looks for an author's credentials with `cite.choose` 1.1.0 |
| The stop of one student (`v1-e42-t24`) | The coach stopped the made-up debater and gave cutting back. The next request was refused, and the command line agreed |
| The coach's own cuts | One arXiv paper with its cite complete (`v1-e42-t33`), two ordinary cuts, and two past the limit (`v1-e42-t18`). One of those ended with no card, because no passage held up against its article |
| Credentials an AI model wrote (`v1-e42-t10`) | On three of the four finished cards. The page said so, and the coach found all three right |
| The spending page (`v1-e42-t29`) | It agreed with `tub cutting usage`, and said that cutting is turned off (`v1-e42-t38`) |
| The made-up account | Removed. Its counts and requests are gone, and the month's totals are as they were. Opening the page of counts was audited |
| The switch, afterwards | Off |

From this day the policy's rules on usage counts and feature requests hold in dev.

**Dev, 2027-01-01, in the evening: one plan for `v1-e42-t32` and `v1-e39-t44`, the tub, then the worker,** all from `4e9d00f`. The PM read
the full plan before the apply. Cutting was off throughout.

| What | Outcome |
|---|---|
| Plan | For both tasks: `Plan: 0 to add, 4 to change, 0 to destroy.`, the four changes expected and no other. The tub's function goes to 4,096 MB in it |
| Apply | `0 added, 4 changed, 0 destroyed`, and the saved plan deleted |
| The tub | Deployed first, and the checks from outside passed |
| The first searches | 2.51 s and 2.87 s: [the round](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start) |
| The worker | Deployed after the tub |
| The box | There for a made-up debater with two earlier days of use. The review was sent, and the box was gone after a new sign-in |
| The coach's list | It showed the review |
| The logs | The review's words: 0 in the app's log and 0 in the audit log. The list's opening was audited once |
| The removal | The made-up accounts were removed, and the review went with its account |
| Not tried on dev | JavaScript off, by the coach's decision, and the coach's delete of a review. The tests cover both, and neither keeps `v1-e42-t32` open |

From this day the policy's rule on reviews holds in dev. `v1-e42-t32` stays open for prod.

**`v1-e42-t04`, dev, 2026-12-26.** The PM read the full plan before the apply.

| What | Outcome |
|---|---|
| Plan | `Plan: 0 to add, 2 to change, 0 to destroy.`, the two changes expected and no other |
| Apply | `0 added, 2 changed, 0 destroyed`, and the saved plan deleted |
| The roles | 16 `ok` lines of 16 |
| The worker and the tub | Both deployed from `52d162c9` |
| The trial cut | One cut by the coach, under the $0.75 a cut may cost. It reached a finished card on its page |
| Stored, before the delete | Not checked: the coach had already deleted the card. The PM accepted the page that showed it |
| Gone, after the delete | No job is left in the table and no file under `jobs/` in the bucket |
| The switch | `Cutting is off in dev.` |

**The card was bad.** The article's page embeds its text as a PDF, and the card held only the website's own words.
`v1-e09-t70` refuses such a page, and no student gets cutting before it.
