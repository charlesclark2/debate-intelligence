# infrastructure

Terraform for the platform's AWS resources. Specs:
[`v1-e29-t01-aws-account-baseline`](../plan_specs/v1/e29-cloud-evidence-store/t01-aws-account-baseline.yaml)
and [`v1-e29-t02-terraform-bootstrap`](../plan_specs/v1/e29-cloud-evidence-store/t02-terraform-bootstrap.yaml).

There are exactly two environments, `dev` and `prod`
([ADR-0013](../docs/adr/0013-two-environments-and-dev-main-promotion.md)), both in `us-east-1`
([ADR-0010](../docs/adr/0010-primary-aws-region.md)). ADR-0010 also records that they live in one
AWS account, separated by tag and resource name rather than by an account boundary, and the rules
that keeps binding.

## Layout

| Directory | What | Owning spec |
|---|---|---|
| [`bootstrap/organization/`](bootstrap/organization/) | Identity Center permission sets, organization CloudTrail, budgets and cost anomaly detection | `v1-e29-t01-aws-account-baseline` |
| [`bootstrap/state/`](bootstrap/state/) | The remote-state bucket for one environment; applied once per environment | `v1-e29-t02-terraform-bootstrap` |
| [`modules/`](modules/) | Reusable modules. No account ids, regions or credentials inside them — those are inputs | `v1-e29-t02-terraform-bootstrap` |
| [`modules/tags/`](modules/tags/) | The tagging standard | `v1-e29-t02-terraform-bootstrap` |
| [`modules/static_site/`](modules/static_site/) | One environment's public website: private bucket, CloudFront with OAC, security headers, the SitePublisher permission set | `v1-e36-t02-site-hosting` |
| [`modules/domain_redirect/`](modules/domain_redirect/) | The `.com` names, which 301 to the canonical `.org` site and hold no content | `v1-e36-t02-site-hosting` |
| [`modules/evidence_bucket/`](modules/evidence_bucket/) | One environment's evidence store: private versioned KMS-encrypted bucket, its key, and the EvidenceOperator and EvidenceRemoval permission sets | `v1-e29-t03-evidence-buckets` |
| [`modules/evidence_search/`](modules/evidence_search/) | One environment's student evidence search pilot: the function behind CloudFront, the Cognito user pool, the audit log, the TubDeployer and TubAccounts permission sets | `v1-e39-t04-pilot-infrastructure` |
| [`modules/tub_cut/`](modules/tub_cut/) | One environment's cut worker for the tub: its job table and owner index, its seven-day result bucket, image repository, function, role, log and the two provider keys' parameters | `v1-e42-t08-the-cut-worker-in-aws` |
| [`modules/caselist_run/`](modules/caselist_run/) | One environment's weekly caselist run in the cloud: the credentials key, the Tabroom password and caselist token secrets, the login and run roles, the CaselistSecretWriter permission set, and the scheduled login; the run's VPC, cluster, image repository, task definition and schedule, and the CaselistRunDeployer permission set | `v1-e40-t02-secrets-token-store-and-login`, `v1-e40-t03-run-image-and-schedule` (E40) |
| [`modules/bedrock_access/`](modules/bedrock_access/) | One environment's BedrockInvoker permission set: `bedrock:InvokeModel` on the inference profiles and models the routing files name, and its assignment | `v1-e05-t08-bedrock-invoke-access` |
| [`modules/model_spend_budget/`](modules/model_spend_budget/) | The account's model spend budget, `debate-shared-bedrock-monthly`: $200 a month (the coach's $100 in each profile) on the services and usage types model calls are billed under, notices at $100, $160 and $200 actual and $200 forecast. Called from `bootstrap/organization` | `v1-e05-t16-bedrock-budget-alarm` |
| [`envs/dev/`](envs/dev/), [`envs/prod/`](envs/prod/) | The two environment roots | `v1-e29-t02-terraform-bootstrap` |

There is no `envs/stage`, and adding one means changing ADR-0013 first.

## How the environments differ

`envs/dev` and `envs/prod` hold the same files, and `main.tf`, `providers.tf`, `versions.tf`,
`variables.tf` and `outputs.tf` are character-for-character identical in both. Only two files
differ:

* `terraform.tfvars` — `environment = "dev"` or `"prod"`.
* `backend.tf` — the environment's own state bucket and key.

A `check` block in `main.tf` refuses to plan if `var.environment` does not match the directory
name, because in a single-account setup a tfvars mix-up is what creates a prod resource named and
tagged as dev.

**Never copy a resource block from one root to the other.** Anything both environments need goes
in `modules/` and is called from both roots with different inputs. Two copies of a resource drift
the moment one of them is fixed, and there is no account boundary here to make the drift obvious.

## How to add a module

1. Create `modules/<descriptive-name>/` with `main.tf`, `variables.tf`, `outputs.tf`,
   `versions.tf` and a `README.md` saying what it is for and which spec owns it.
2. Take account id, region, bucket names and anything else account-specific as **variables**.
   Hard-coding them is forbidden by the task spec: it is what stops the module being usable in
   both environments.
3. Pin what the module requires: `required_version` and, if it declares providers, a
   `required_providers` constraint.
4. Copy `infrastructure/.tflint.hcl` into the new directory — `scripts/terraform_checks.sh
   --sync-tflint` does it for you. tflint inherits nothing from a parent directory, so a
   directory without its own copy is silently linted with tflint's defaults; the checks script
   fails when a copy is missing or has drifted.
5. Call it from `envs/dev` and `envs/prod` and run `scripts/terraform_checks.sh`.
6. **In a module test, name each `for_each` instance by its literal key** in an assertion, rather
   than iterating the whole map, when the resource has a deprecated attribute (an
   `aws_cloudwatch_event_rule`'s `is_enabled`, for one). On Terraform 1.16 a failing assertion over
   the whole map panics while rendering its message (`value has marks, so it cannot be serialized
   as JSON`) instead of printing it, and under working agreement 8 a crash is not a clean catch
   (`v1-e40-t05`, commit `ffa220a`).

## The public team website

Both roots call [`modules/static_site`](modules/static_site/); only prod also calls
[`modules/domain_redirect`](modules/domain_redirect/), through a `count` driven by its tfvars, so
`site.tf` stays identical in the two roots. The decision is
[ADR-0012](../docs/adr/0012-web-hosting.md) and the operator steps are
[docs/runbooks/team-website.md](../docs/runbooks/team-website.md).

| | dev | prod |
|---|---|---|
| Site | `https://dev.wfbdebate.com/` — the preview, never indexable | `https://wfbdebate.com/` — what parents see |
| Other names | — | `www.wfbdebate.com`, `wfbdebate.org`, `www.wfbdebate.org`, all 301 to the apex |
| Bucket | `debate-dev-site-a7508de8` | `debate-prod-site-a7508de8` |
| Publisher profile | `debate-dev-site` | `debate-prod-site` |

The hosted zones came with the domain registration and are read with `aws_route53_zone` data
sources. **Terraform never creates or destroys a zone here**: a `destroy` that took one with it
would strand the domain. Name-server changes and anything at the registrar are operator steps.

`site_domain_names` is a variable with an empty default in both roots, so
`terraform apply -var 'site_domain_names=[]'` brings the site up on its `*.cloudfront.net` domain
with no certificate at all. That is the escape hatch for applying while DNS is still settling.

## The evidence store

Both roots call [`modules/evidence_bucket`](modules/evidence_bucket/) from `evidence_store.tf`,
which is identical in the two roots; only the retention in `terraform.tfvars` differs. The
decision is [ADR-0003](../docs/adr/0003-s3-source-of-truth-for-raw-artifacts.md), the key layout
is [docs/architecture/evidence-store-layout.md](../docs/architecture/evidence-store-layout.md)
and the operator steps are [docs/runbooks/evidence-store.md](../docs/runbooks/evidence-store.md).

| | dev | prod |
|---|---|---|
| Bucket | `debate-dev-evidence-a7508de8` | `debate-prod-evidence-a7508de8` |
| KMS alias | `alias/debate-dev-evidence` | `alias/debate-prod-evidence` |
| Superseded versions | 30 days | 365 days, Standard-IA after 30 |
| Everyday profile | `debate-dev-evidence` | `debate-prod-evidence` |
| Takedown profile | `debate-dev-evidence-removal` | `debate-prod-evidence-removal` |

The bucket and its key both carry `prevent_destroy`, and the bucket is not `force_destroy`:
`terraform destroy` in these roots has no legitimate use, and this is the system of record.

The two permission sets are separate on purpose. `EvidenceOperator` — what the operator and
`debate-research store` (`v1-e29-t05`) run as — has **no `s3:DeleteObject` at all**.
`EvidenceRemoval` is the only credential that can delete evidence, is scoped to the five prefixes
that hold disclosed material, and is assigned to one person, because a takedown purges noncurrent
versions and leaves nothing to restore from.

## The student evidence search pilot

Both roots call [`modules/evidence_search`](modules/evidence_search/) from `evidence_search.tf`,
which is identical in the two roots; only the host in `terraform.tfvars` differs, and the module
derives the rest from the environment. The decision is
[ADR-0019](../docs/adr/0019-student-search-pilot-stack-sign-in-and-hosting.md) and the operator
steps, including the targeted first apply and the CLI-only settings, are
[docs/runbooks/evidence-search.md](../docs/runbooks/evidence-search.md).

| | dev | prod |
|---|---|---|
| Pilot host | `https://tub.dev.wfbdebate.com/` | `https://tub.wfbdebate.com/` |
| Login host | `auth.tub.dev.wfbdebate.com` | `auth.tub.wfbdebate.com` |
| Function, repository, user pool | `debate-dev-tub` | `debate-prod-tub` |
| Deploy profile | `debate-dev-tub-deployer` | `debate-prod-tub-deployer` |
| Accounts profile | `debate-dev-tub-accounts` | `debate-prod-tub-accounts` |

The function reads the evidence bucket through its own role and nothing else: the bucket's Block
Public Access settings and policy are untouched, and CloudFront's only origin is the function URL.

**The cut worker** ([ADR-0021](../docs/adr/0021-students-cut-a-card-on-the-tub.md)) is a second function,
`debate-<env>-tub-cut`, which cuts a card for a student's request. Both roots call
[`modules/tub_cut`](modules/tub_cut/) from `tub_cut.tf`, and pass its `tub_access` output to
`evidence_search`, which grants the tub's function and TubDeployer what they may do with it. It is deployed
by `scripts/tub_cut_deploy.sh`, and its steps are
[docs/runbooks/cut-worker.md](../docs/runbooks/cut-worker.md).

## Calling the routed models

Both roots call [`modules/bedrock_access`](modules/bedrock_access/) from `bedrock_access.tf`, which
is identical in the two roots, and both pass it both routing files in `config/`, so the grant is
read from the routes themselves. The operator steps, with the account's one-time model access, are
[docs/runbooks/bedrock-access.md](../docs/runbooks/bedrock-access.md).

| | dev | prod |
|---|---|---|
| Permission set | `DebateDevBedrockInvoker` | `DebateProdBedrockInvoker` |
| Its profile, `models.aws_profile` | `debate-dev-bedrock` | `debate-prod-bedrock` |

The set holds `bedrock:InvokeModel` and nothing else. The Claude models behind the `us.` profiles are
granted only through those profiles (`bedrock:InferenceProfileArn`).

## Tagging

Every resource inherits five tags through the provider's `default_tags`:
`Project`, `Environment` (`dev` or `prod`), `Owner`, `CostCenter` and `ManagedBy=terraform`.
[`modules/tags`](modules/tags/) defines the standard; each root repeats it as a literal
`local.tags` map (which is what tflint can read) and a `check` block fails the plan if the two
disagree. `tflint`'s `aws_resource_missing_tags` rule fails a root that drops the block.

`bootstrap/organization` is the one documented exception: its resources are account-wide, so they
carry no `Environment` tag. That exception is a `.tflint.hcl` of its own in that directory.

## Versions

| Thing | Pin | Where |
|---|---|---|
| Terraform | `>= 1.10.0, < 2.0.0`, tested on the version in [`.terraform-version`](../.terraform-version) | every root's `versions.tf` |
| Terraform, for the write-only values below | `>= 1.11.0, < 2.0.0` | `modules/evidence_search` and `modules/tub_cut`, so both roots need it too |
| `hashicorp/aws` | `~> 5.100`, exact version in each root's `.terraform.lock.hcl` | every root's `versions.tf` |
| tflint AWS ruleset | `0.44.0` | [`.tflint.hcl`](.tflint.hcl) |

The floor of 1.10 is what makes the S3 backend's native state locking (`use_lockfile`) available,
so there is no DynamoDB lock table for this project to own.

## Secrets a person writes

A parameter that Terraform creates and a person fills in is made with `value_wo` and `value_wo_version = 1`,
and with `ignore_changes = [description]`. The tub's cookie keys and the cut worker's provider keys are
the two cases.

* `value` under `ignore_changes` does **not** keep the secret out of state: the provider reads it back at
  every refresh, and it is in the state and in a saved plan's JSON from then on.
* Raising the version, or changing anything else about the parameter but its tags, writes over the secret.

`client-secret`, in `modules/evidence_search`, is in state on purpose: Terraform makes that secret (PM,
2026-10-19). So a saved plan and its JSON still hold a secret, and are deleted once applied.

## Applies are operator-run

The only Terraform CI runs is [`scripts/terraform_checks.sh`](../scripts/terraform_checks.sh) —
`fmt -check`, `validate -backend=false` and `tflint`. It has no AWS credentials to run a plan
with: the GitHub OIDC plan/apply roles arrive in `v2-e10-t03`. Until then every `init
-migrate-state`, `plan` and `apply` is run by the operator and recorded in
[docs/runbooks/terraform-bootstrap.md](../docs/runbooks/terraform-bootstrap.md). Agent sessions
never apply.

The script runs from pre-commit today. `.github/workflows/ci.yml` does not exist yet, so the
`terraform-checks` job that calls it is added by `v1-e01-t04` along with the workflow itself; the
session report for `v1-e29-t02-terraform-bootstrap` carries the job definition to drop in.

## Operator-local files

`terraform.tfvars` under `bootstrap/` and `*.auto.tfvars` anywhere under `infrastructure/` are
gitignored: they carry the maintainer's email. Each directory that needs one ships a
`.example` beside it. Everything else — including `envs/<env>/terraform.tfvars` and
`bootstrap/state/<env>.tfvars` — is committed and account-agnostic.
