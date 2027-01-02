<!-- docs-index: Standing up the student evidence search pilot in dev and prod: applies, deploys, cookie keys, CLI-only settings, SES access and the school IT request -->
# Runbook: the student evidence search pilot

How the team's evidence search pilot is stood up in AWS, in dev and then in prod: the Terraform
applies, the image deploys, the settings Terraform cannot make, SES production access, and the
request to school IT. Spec:
[`v1-e39-t04-pilot-infrastructure`](../../plan_specs/v1/e39-evidence-search-pilot/t04-pilot-infrastructure.yaml).
Decision: [ADR-0019](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md). One account
and one region: [ADR-0010](../adr/0010-primary-aws-region.md). Two environments:
[ADR-0013](../adr/0013-two-environments-and-dev-main-promotion.md).

Written for an adult engineer with administrator access to the account. **Every step here is run
by a human operator.** CI has no AWS credentials, and an agent session never applies, deploys or
calls AWS.

Permission questions are answered with `aws iam simulate-principal-policy`, which evaluates the
policies **without performing the action**, as in the [team website runbook](team-website.md).

## What this builds

| | dev | prod |
|---|---|---|
| Pilot host | `https://tub.dev.wfbdebate.com/` | `https://tub.wfbdebate.com/` |
| Login host (managed login) | `auth.tub.dev.wfbdebate.com` | `auth.tub.wfbdebate.com` |
| Function and image repository | `debate-dev-tub` | `debate-prod-tub` |
| User pool and app client | `debate-dev-tub`, `debate-dev-tub-web` | `debate-prod-tub`, `debate-prod-tub-web` |
| Pool deletion protection | Off | On |
| Audit log group (400 days) | `debate-dev-tub-audit` | `debate-prod-tub-audit` |
| App log group (30 days) | `debate-dev-tub-app` | `debate-prod-tub-app` |
| Parameters | `/debate-dev-tub/client-secret`, `/debate-dev-tub/cookie-keys` | `/debate-prod-tub/client-secret`, `/debate-prod-tub/cookie-keys` |
| Budget | `debate-dev-tub-monthly`, $10 | `debate-prod-tub-monthly`, $10 |
| Deploy permission set and profile | `DebateDevTubDeployer`, `debate-dev-tub-deployer` | `DebateProdTubDeployer`, `debate-prod-tub-deployer` |
| Accounts permission set and profile | `DebateDevTubAccounts`, `debate-dev-tub-accounts` | `DebateProdTubAccounts`, `debate-prod-tub-accounts` |
| Indexable | No: `X-Robots-Tag: noindex, nofollow` | Not marked |

The function is reachable only through CloudFront: its URL requires `AWS_IAM`, and CloudFront
signs every request through origin access control. The evidence bucket is untouched: its Block
Public Access settings and policy are as they were, and the function reads it through its own role,
which may read `reports/tub/search/*`, `reports/landscape/*`, current objects under `raw/` and the
suppression list, and list `reports/landscape/` only (`v1-e39-t17`); nothing else. **The dev pool holds the maintainer and synthetic users only, never a student**
(ADR-0013), except at most two pilot validation students until the pilot's promotion to prod, whose
dev accounts the coach removes then (data-use policy 1.18).

Three settings are made here with the CLI, because provider 5.100.0, the version this repository
locks, cannot make them: the audit group's deletion protection, the managed login branding, and the
login domain's minimum TLS version. Each has a read-back check.

## The order

| Step | What | Where it runs from |
|---|---|---|
| [Before you start](#before-you-start) | Variables, tools, sign-in, owner.auto.tfvars, the concurrency check | `$WT` |
| [1](#step-1--apply-dev-the-image-repository-alone) | Apply dev: the repository alone | `$WT`, as `debate-admin` |
| [2](#step-2--the-first-dev-deploy-pushes-an-image) | The first dev deploy pushes an image | `$WT`, as `debate-admin` |
| [3](#step-3--apply-dev-in-full) | Apply dev in full, which creates the function from that image | `$WT`, as `debate-admin` |
| [4](#step-4--request-ses-production-access) | Request SES production access, once the dev apply has verified the SES identity | anywhere, as `debate-admin` |
| [5](#step-5--the-settings-terraform-cannot-make) | The three CLI-only settings | `$WT`, as `debate-admin` |
| [6](#step-6--put-the-cookie-keys) | Put the cookie keys | anywhere, as `debate-admin` |
| [7](#step-7--sign-in-to-the-new-permission-sets) | Sign in to the new permission sets | your Mac |
| [8](#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront) | Deploy dev as TubDeployer; check through CloudFront; check the function URL refuses a direct call | `$WT` |
| [9](#step-9--confirm-the-roles-are-least-privilege) | Confirm the function's role and the two permission sets are least-privilege | anywhere |
| [10](#step-10--sign-in-on-dev-and-record-the-managed-logins-asset-hosts) | Sign in on dev and record the managed login's asset hosts | Chrome on your Mac |
| [The cookie keys, replaced](#replacing-the-cookie-keys-and-keeping-them-out-of-terraform-state-v1-e39-t38) | Once each in dev and prod: the keys leave Terraform state, and both are replaced. Until it is done, nobody applies other Terraform there | `$WT`, then a `main` worktree |
| [11](#step-11--prod) | Prod: the same sequence, the deploys from a `main` worktree | `$WT`, then a `main` worktree |
| [12](#step-12--the-web-filter-request-to-school-it) | The web-filter request to school IT | email |
| [Dev's smoke checks](#devs-smoke-checks-v1-e39-t10) | What validate-dev checks in dev with no account, and running it by hand | `$WT` |
| [The journey](#the-signed-in-journey-on-dev) | The signed-in journey on dev, with the synthetic seed in and out of dev's index | your Mac and `$WT` |
| [The web-cutting journey](#the-web-cutting-journey-on-dev-v1-e42-t05) | A made-up student cuts real cards on dev and the coach sees them, once, with `v1-e42-t22` and `v1-e42-t23` deployed | your Mac and `$WT` |
| [Promotion](#promoting-the-pilot-to-prod) | Everything prod needs before the coach's beta, in order, across the pilot's tasks | your Mac, `$WT` and the `main` worktree |
| [The beta](#the-coachs-beta-v1-e39-t10) | The coach's beta checklist on prod, after the promotion | a school Chromebook, and Word |
| [The app log](#measuring-the-pilot-from-the-app-log-v1-e39-t10) | Query time, cold-start index load and peak `/tmp`, from the app log | the CloudWatch console |

## Before you start

**Shell variables**, used by every block below. `WT` is the checkout holding this task's
Terraform: the task worktree while the task is in flight, the main clone once it has merged.
`PILOT_USERNAME` is the dev sign-in name you will give yourself in step 10; make it up, and never
use a student's name.

```bash
WT=/path/to/your/checkout
OWNER_EMAIL='you@example.com'
SSO_USER_NAME='your-identity-center-user-name'
PILOT_USERNAME='your-dev-pilot-username'

cd "$WT" || { echo "WT does not exist: $WT"; }
test -f infrastructure/envs/dev/evidence_search.tf \
  && echo "ok: $(pwd) on branch $(git branch --show-current)" \
  || echo "WRONG CHECKOUT: $(pwd) has no infrastructure/envs/dev/evidence_search.tf"
```
Success looks like: `ok: <the checkout> on branch task/v1-e39-t04-pilot-infrastructure` (or `dev`
or `main` once merged). Anything else, fix `WT` before going on.

**A fresh worktree needs its environment** before the deploy script can stage the image:

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
uv sync --all-packages
```
Success looks like: `Resolved ... packages` and no error.

**The tools.** Docker Desktop must be running: the deploy script builds the image with it and
refuses without it. The AWS CLI must be new enough to know the log group deletion-protection
command, which is newer than many installed copies.

**Operator command** (expected runtime ~2 min if the CLI needs upgrading, seconds otherwise)
Where: your Mac, anywhere
```bash
docker info --format '{{.ServerVersion}}'
docker buildx version
aws --version
aws logs put-log-group-deletion-protection help > /dev/null 2>&1 && echo "cli: ok" || echo "cli: upgrade needed"
```
Success looks like: a Docker server version, a `github.com/docker/buildx` line, the CLI's version
and `cli: ok`. On `cli: upgrade needed`, run `brew upgrade awscli` and repeat the block. On a
Docker error, start Docker Desktop and wait until it says it is running.

**Sign in and confirm the identity the applies run as.** Creating the two permission sets needs
break-glass, as the website's did ([team-website.md](team-website.md), "Why the applies run as
`debate-admin`"), so every apply here runs as `debate-admin`.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text
```
Success looks like: an ARN containing `AWSReservedSSO_DebateBreakGlassAdmin`.

**A fresh worktree has no `owner.auto.tfvars` of its own.** The files are gitignored, so a new
task worktree starts without them. Applying without them is not harmless: with the website's and
the evidence store's user name lists empty, the plan would remove those permission sets'
assignments. Copy both files from the checkout that last applied each root, then check that
`owner` still matches the `Owner` tag on what is deployed (team-website.md, "Before you start").
`PREVIOUS_DEV_WT` and `PREVIOUS_PROD_WT` are those checkouts.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
PREVIOUS_DEV_WT=/path/to/the/checkout/that/last/applied/dev
PREVIOUS_PROD_WT=/path/to/the/checkout/that/last/applied/prod
test -f infrastructure/envs/dev/owner.auto.tfvars || cp "${PREVIOUS_DEV_WT}/infrastructure/envs/dev/owner.auto.tfvars" infrastructure/envs/dev/
test -f infrastructure/envs/prod/owner.auto.tfvars || cp "${PREVIOUS_PROD_WT}/infrastructure/envs/prod/owner.auto.tfvars" infrastructure/envs/prod/
grep -h '^owner' infrastructure/envs/dev/owner.auto.tfvars infrastructure/envs/prod/owner.auto.tfvars
AWS_PROFILE=debate-admin aws s3api get-bucket-tagging --bucket debate-dev-site-a7508de8 --query "TagSet[?Key=='Owner'].Value" --output text
AWS_PROFILE=debate-admin aws s3api get-bucket-tagging --bucket debate-prod-site-a7508de8 --query "TagSet[?Key=='Owner'].Value" --output text
```
Success looks like: two `owner = "..."` lines and then two tag values, all four the same address.
If they differ, set `owner` to the deployed tag's value before any apply.

**The operator-local tfvars.** Add the pilot's three lines to each root's gitignored
`owner.auto.tfvars`, beside the lines already there. They name you for the two permission sets and
the budget alarm; none of it is committed. Read back the file afterwards rather than trusting the
append: `terraform fmt` aligns it, and `scripts/terraform_checks.sh` fails on an unaligned file.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
for env in dev prod; do
  test -f "infrastructure/envs/$env/owner.auto.tfvars" || echo "MISSING: infrastructure/envs/$env/owner.auto.tfvars, see team-website.md, Before you start"
  cat >> "infrastructure/envs/$env/owner.auto.tfvars" <<TFVARS
evidence_search_deployer_user_names = ["$SSO_USER_NAME"]
evidence_search_accounts_user_names = ["$SSO_USER_NAME"]
evidence_search_budget_emails       = ["$OWNER_EMAIL"]
TFVARS
done

terraform fmt infrastructure/envs/dev infrastructure/envs/prod
grep -c evidence_search infrastructure/envs/dev/owner.auto.tfvars infrastructure/envs/prod/owner.auto.tfvars
```
Success looks like: no `MISSING` line, and `3` for each file. A `6` means the block was run twice:
delete the repeated lines. The budget line is optional (the root falls back to the owner's address
without it), so a file that has only the deployer and accounts lines prints `2` and is also correct;
dev's file was written that way. `git status` still reports a clean tree; these files are gitignored.

**Every later apply needs the same lines, from whichever worktree it runs.** A task's follow-up
that applies another module (the evidence store's listing grant, for example) from a worktree whose
`owner.auto.tfvars` lacks the pilot's lines plans to destroy the `TubDeployer` and `TubAccounts`
assignments. Before any `terraform apply` in `dev` or `prod`, that root's file must hold both the
`evidence_search_deployer_user_names` and the `evidence_search_accounts_user_names` lines (the
budget line is optional), which this prints as `2`:

```bash
grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/dev/owner.auto.tfvars infrastructure/envs/prod/owner.auto.tfvars
```

A plan that destroys an account assignment means the file is missing or stale: stop and fix the
file, never apply (seen on dev on 2026-10-20; added by the PM, 2026-10-21; the count corrected by
the PM, 2026-10-22, since dev's file has no budget line).

**Lambda's concurrency allowance.** Each environment reserves 10 concurrent executions for the
pilot, and Lambda refuses a reservation that would leave fewer than 100 unreserved. A new account's
allowance can be as low as 10, so check it before applying.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
aws lambda get-account-settings --profile debate-admin --region us-east-1 \
  --query '[AccountLimit.ConcurrentExecutions,AccountLimit.UnreservedConcurrentExecutions]' --output text
```
Success looks like: two numbers, each at least `120` (usually `1000 1000`). Below that, the
function's creation in step 3 fails, so request a quota increase now. Steps 1 and 2 do not need it
and can run while AWS decides; step 3, and step 4 after it, wait until the check above shows at
least `120` twice. This account's allowance was `10 10` on 2026-10-19, and an increase to 1,000
was requested that day.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
aws service-quotas list-service-quotas --profile debate-admin --region us-east-1 --service-code lambda \
  --query "Quotas[?QuotaName=='Concurrent executions'].[QuotaCode,Value]" --output text
aws service-quotas request-service-quota-increase --profile debate-admin --region us-east-1 \
  --service-code lambda --quota-code L-B99A9384 --desired-value 1000 \
  --query 'RequestedQuota.[Id,Status]' --output text
```
Success looks like: `L-B99A9384	10.0` (use the code it prints if it differs), then a request id and
`PENDING` or `CASE_OPENED`. To follow the request, with that id:

```bash
QUOTA_REQUEST_ID='the-request-id-printed-above'
aws service-quotas get-requested-service-quota-change --profile debate-admin --region us-east-1 \
  --request-id "$QUOTA_REQUEST_ID" --query 'RequestedQuota.Status' --output text
```
`APPROVED` is the end of it; then repeat the `get-account-settings` check.

## Step 1 — Apply dev: the image repository alone

The function is created from an image in its own repository, so the repository has to exist and
hold an image first (ADR-0019 (f) 2). This apply creates the repository and nothing else.
Terraform warns that a targeted apply is for exceptional cases; this is one, and it happens once
per environment.

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/dev init
terraform -chdir=infrastructure/envs/dev apply -target=module.evidence_search.aws_ecr_repository.function
```
Read the plan before approving. It should create exactly one resource,
`module.evidence_search.aws_ecr_repository.function`, named `debate-dev-tub`, and change nothing
else. Success looks like `Warning: Applied changes may be incomplete` followed by
`Apply complete! Resources: 1 added, 0 changed, 0 destroyed.`

## Step 2 — The first dev deploy pushes an image

The deploy script normally runs as `TubDeployer`, which the full apply in step 3 creates. This
first run uses `debate-admin` instead, through `TUB_DEPLOY_PROFILE`. It builds the image, pushes
it, finds no function yet, and stops.

**Operator command** (expected runtime ~2 min, longer the first time Docker pulls the base image)
Where: `$WT`
```bash
cd "$WT"
TUB_DEPLOY_PROFILE=debate-admin scripts/tub_deploy.sh dev
```
Success looks like, in order: `requires-python ...: public.ecr.aws/lambda/python:<the version>`,
the build's output ending in `naming to docker.io/library/debate-dev-tub:<sha>`,
`pushed: <account>.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub@sha256:<64 hex digits>`, and then

```text
The image is in debate-dev-tub's repository, and the function debate-dev-tub does not exist yet.
This is an environment's first deploy: run the full apply now (docs/runbooks/evidence-search.md),
which creates the function from this image, then run this script again.
```

## Step 3 — Apply dev in full

This creates the function from the image step 2 pushed, its URL and role, CloudFront, the
certificate and DNS, the user pool with its domain and client, the SES identity, the two log groups,
the parameters, the budget and the two permission sets.

**Operator command** (expected runtime ~25 min: CloudFront, the certificate and Cognito's own
distribution for the login host each take several minutes)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/dev apply
```
Read the plan before approving. With one user name in each of the two lists, it should say
`Plan: 41 to add, 0 to change, 0 to destroy.` All 41 are under `module.evidence_search`. Check
for the names in [What this builds](#what-this-builds), and check that nothing outside
`module.evidence_search` changes: **no change to `module.evidence_store`**, the evidence bucket,
its public access block or its policy, and none to `module.site`. If any of those appears, stop.

Success looks like `Apply complete! Resources: 41 added, 0 changed, 0 destroyed.` and, among the
outputs, `evidence_search_url = "https://tub.dev.wfbdebate.com/"`.

**If the apply stops at `aws_cognito_user_pool.pilot`** with a message that the email identity is
not verified, SES has not yet seen the DKIM records the same apply wrote. Wait until this prints
`True`, then run the same apply again; it picks up where it stopped.

```bash
aws sesv2 get-email-identity --email-identity tub.dev.wfbdebate.com --region us-east-1 \
  --query VerifiedForSendingStatus --output text
```

**If the apply stops at `aws_cognito_user_pool_domain.login`** saying the parent domain does not
resolve, the `tub.dev.wfbdebate.com` A record has not propagated yet. Wait five minutes and run the
same apply again.

Then keep the values the next steps use:

```bash
cd "$WT"
POOL_ID=$(terraform -chdir=infrastructure/envs/dev output -raw evidence_search_user_pool_id)
CLIENT_ID=$(terraform -chdir=infrastructure/envs/dev output -raw evidence_search_client_id)
FUNCTION_URL=$(terraform -chdir=infrastructure/envs/dev output -raw evidence_search_function_url)
echo "$POOL_ID $CLIENT_ID $FUNCTION_URL"
```
Success looks like: `us-east-1_<letters and digits> <26 characters> https://<id>.lambda-url.us-east-1.on.aws/`.

## Step 4 — Request SES production access

Until AWS grants it, the account is in the SES sandbox: the email fallback reaches only verified
addresses, 200 a day. Sandbox status is per account and Region, and dev and prod share one account
(ADR-0010), so one request covers both, and dev's verified identity is enough to ask with. Send it
now, as soon as step 3 has verified the dev identity, rather than after prod: AWS's first answer
can take up to 96 hours, and prod waits for a promotion. TOTP sign-in and the coach's resets do not
depend on it.

The request names the pilot's prod address, because that is where students will use it, even
though prod is not applied yet.

**If step 3 is waiting on the concurrency quota** ([Before you start](#before-you-start)), this
step need not wait too: it needs only the SES identity, which a targeted apply creates on its own,
with its DKIM records. Step 3's full apply then finds those four resources already there and plans
37 to add instead of 41.

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/dev apply -target=module.evidence_search.aws_route53_record.ses_dkim
```
Success looks like: a plan of `4 to add` (`aws_sesv2_email_identity.pilot` and three
`aws_route53_record.ses_dkim`), then `Apply complete! Resources: 4 added, 0 changed, 0 destroyed.`

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws sesv2 get-email-identity --region us-east-1 --email-identity tub.dev.wfbdebate.com \
  --query VerifiedForSendingStatus --output text
```
Success looks like: `True`. On `False`, wait a few minutes and repeat; the DKIM records step 3
wrote are what verify it. Do not send the request until this says `True`.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws sesv2 put-account-details --region us-east-1 \
  --production-access-enabled \
  --mail-type TRANSACTIONAL \
  --website-url https://tub.wfbdebate.com/ \
  --contact-language EN \
  --additional-contact-email-addresses "$OWNER_EMAIL" \
  --use-case-description "Transactional email only, for a high school debate team's evidence search at https://tub.wfbdebate.com/, which opens to the team's students in the coming weeks. Amazon Cognito sends two kinds of message through this account: a one-time sign-in code to a student who has chosen email as a backup second factor, and a code to confirm that student's own email address when they add it. About 30 accounts, each created by the team's coach; nobody can sign up. Expected volume is under 500 messages a month. No marketing or bulk mail. Bounces and complaints are handled with the account-level suppression list."
aws sesv2 get-account --region us-east-1 \
  --query '[ProductionAccessEnabled,Details.ReviewDetails.Status]' --output text
```
Success looks like: no output from the request, then a review status of `PENDING`. The first
value read `True` on 2026-10-19, straight after the request, rather than the `False` an account in
the sandbox might be expected to show. So whether the account has left the sandbox is read from its
sending quota instead:

```bash
aws sesv2 get-account --region us-east-1 \
  --query '[SendQuota.Max24HourSend,SendQuota.MaxSendRate,EnforcementStatus]' --output text
```
`200	1	HEALTHY` is the sandbox: the review is still pending. AWS writes to `$OWNER_EMAIL`. Run both
checks again later: a review status of `GRANTED` and a daily quota far above 200 (typically `50000`)
are the end of this step, and they hold for prod too. If AWS asks for more information, answer from the description above. Record
the dates in [What to record](#what-to-record).

## Step 5 — The settings Terraform cannot make

### 5a — Deletion protection on the audit log group

The function can only append to the audit group, and no API edits a log event. Deletion protection
also stops anyone deleting the group or its streams until the protection is turned off, and the
organization trail records that change (ADR-0019 (e) 2).

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws logs put-log-group-deletion-protection --region us-east-1 \
  --log-group-identifier debate-dev-tub-audit --deletion-protection-enabled
aws logs describe-log-groups --region us-east-1 --log-group-name-prefix debate-dev-tub-audit \
  --query 'logGroups[].[logGroupName,retentionInDays,deletionProtectionEnabled]' --output text
```
Success looks like: no output from the first command, then exactly one line:
`debate-dev-tub-audit	400	True`.

### 5b — The managed login branding

Cognito creates no branding for an app client made through the API, and without one the managed
login pages do not render. This creates Cognito's default branding for the pilot's client.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws cognito-idp create-managed-login-branding --region us-east-1 \
  --user-pool-id "$POOL_ID" --client-id "$CLIENT_ID" --use-cognito-provided-values \
  --query 'ManagedLoginBranding.ManagedLoginBrandingId' --output text
aws cognito-idp describe-managed-login-branding-by-client --region us-east-1 \
  --user-pool-id "$POOL_ID" --client-id "$CLIENT_ID" \
  --query 'ManagedLoginBranding.UseCognitoProvidedValues' --output text
```
Success looks like: a branding id (a UUID), then `True`. If the first command says a branding
already exists for the client, the second is the check that matters.

### 5c — The login domain's minimum TLS version

Managed login on a custom domain needs a security policy of `TLS_V1_2_2021` or stricter (ADR-0019
(d)). Cognito sets it through `CustomDomainConfig.SecurityPolicy`, which provider 5.100.0 cannot
send, so it is read back here and set if it is anything else.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws cognito-idp describe-user-pool-domain --region us-east-1 --domain auth.tub.dev.wfbdebate.com \
  --query 'DomainDescription.[Status,ManagedLoginVersion,CustomDomainConfig.SecurityPolicy]' --output text
```
Success looks like: `ACTIVE	2	TLS_V1_2_2021`. If the third value is anything else, including
`None`, set it, then repeat the read-back:

```bash
CERT_ARN=$(aws cognito-idp describe-user-pool-domain --region us-east-1 --domain auth.tub.dev.wfbdebate.com \
  --query 'DomainDescription.CustomDomainConfig.CertificateArn' --output text)
aws cognito-idp update-user-pool-domain --region us-east-1 --domain auth.tub.dev.wfbdebate.com \
  --user-pool-id "$POOL_ID" --managed-login-version 2 \
  --custom-domain-config "CertificateArn=${CERT_ARN},SecurityPolicy=TLS_V1_2_2021"
```
An `Unknown parameter` error means the CLI is older than the setting: `brew upgrade awscli` and run
it again.

## Step 6 — Put the cookie keys

The session cookie is encrypted under keys only the function holds (ADR-0019 (d)). Terraform
created `/debate-dev-tub/cookie-keys` with a placeholder, through a write-only argument, so the real
keys never enter its state. Before `v1-e39-t38` they did, in dev and in prod, and
[that section](#replacing-the-cookie-keys-and-keeping-them-out-of-terraform-state-v1-e39-t38) replaced them.
They are generated here, once, and written straight into the parameter.

The value is a JSON object with a `current` and a `previous` key, each 32 random bytes in base64.
At first both are new; a later rotation moves `current` to `previous` and generates a new
`current`. The keys go through a file readable only by you, removed at once, so they are never on a
command line or in your shell history.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
KEYS_FILE=$(mktemp)
chmod 600 "$KEYS_FILE"
printf '{"current":"%s","previous":"%s"}' "$(openssl rand -base64 32)" "$(openssl rand -base64 32)" > "$KEYS_FILE"
aws ssm put-parameter --region us-east-1 --name /debate-dev-tub/cookie-keys \
  --type SecureString --overwrite --value "file://${KEYS_FILE}" --query Version --output text
rm -f "$KEYS_FILE"
aws ssm get-parameter --region us-east-1 --name /debate-dev-tub/cookie-keys --with-decryption \
  --query Parameter.Value --output text \
  | python3 -c 'import base64, json, sys; keys = json.load(sys.stdin); print(sorted(keys), all(len(base64.b64decode(value)) == 32 for value in keys.values()))'
```
Success looks like: `2` (the placeholder was version 1), then `['current', 'previous'] True`. The
check prints no key.

A later `terraform apply` leaves this value alone, as long as nothing about the parameter changes but its
tags. Raising its `value_wo_version`, changing another of its arguments, or applying from a checkout older
than `v1-e39-t38` writes over the keys. Its description is ignored, so rewording it is safe.

**The app will not start without this step.** Since `v1-e39-t05` the function reads the keys at
start-up and refuses Terraform's placeholder, so until the real keys are in place the Lambda Web
Adapter's readiness check never answers and step 8's `/healthz` check fails. After writing new
keys, deploy again (step 8) so a running environment picks them up.

## Step 7 — Sign in to the new permission sets

The deploy script runs as `TubDeployer`, and the coach's `tub users` and `tub cutting` commands
(`v1-e39-t05`, `v1-e42-t09`) as `TubAccounts`. Add four profiles; the prod pair works once prod is applied in step 11.

**Operator command** (expected runtime ~3 min)
Where: your Mac, in `~/.aws/config`
```ini
[profile debate-dev-tub-deployer]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateDevTubDeployer
region = us-east-1
output = json

[profile debate-dev-tub-accounts]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateDevTubAccounts
region = us-east-1
output = json

[profile debate-prod-tub-deployer]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateProdTubDeployer
region = us-east-1
output = json

[profile debate-prod-tub-accounts]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateProdTubAccounts
region = us-east-1
output = json
```
Then:
```bash
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-dev-tub-deployer --query Arn --output text
aws sts get-caller-identity --profile debate-dev-tub-accounts --query Arn --output text
```
Success looks like: two ARNs, containing `AWSReservedSSO_DebateDevTubDeployer` and
`AWSReservedSSO_DebateDevTubAccounts`. A failure usually means the user name lists were empty when
dev was applied: check `owner.auto.tfvars` and re-apply.

## Step 8 — Deploy dev as TubDeployer, and check it through CloudFront

This is the deploy every later change uses: no override, the deployer profile.

The image also holds the committed files that *Cut a card* follows (`v1-e42-t04`): `prompts/`, the topics, the days each
topic is debated on (`config/landscape/topics.yaml`, `v1-e42-t36`), the cut worker's settings and the routing file they
name. The script refuses to build without them. So when a pinned prompt, the web cuts' route or the list of topics in
`config/argument_taxonomy.yaml` changes, turn cutting off, deploy the tub and then
[the cut worker](cut-worker.md#a-new-image-later), and only then turn it on again. Between the two, the form could offer
types or a topic the worker does not cut, or name the wrong company. A change to a topic's days alone needs only the tub.

**Operator command** (expected runtime ~3 min)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_deploy.sh dev
```
Success looks like, at the end:

```text
==> Checking https://tub.dev.wfbdebate.com/healthz through CloudFront
{"status":"ok"}

Deployed <sha> to dev: https://tub.dev.wfbdebate.com/
Function debate-dev-tub runs <account>.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub@sha256:<digest>
```

**The pilot through CloudFront, with the edge's headers.** A request through the distribution
reaches the function. Since `v1-e39-t05` every page needs a session, so a request without one is
sent to managed login, with `private, no-store`. (Before that, the function answered `/` with a
placeholder page and `200`.)

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
curl -sS -o /dev/null -w '%{http_code} %header{cache-control}\n' https://tub.dev.wfbdebate.com/
curl -sS -o /dev/null -w '%{redirect_url}\n' https://tub.dev.wfbdebate.com/ | cut -d '?' -f 1
curl -sSI https://tub.dev.wfbdebate.com/ \
  | grep -i -E '^(content-security-policy|strict-transport-security|referrer-policy|x-frame-options|x-content-type-options|x-robots-tag):'
```
Success looks like:

```text
302 private, no-store
https://auth.tub.dev.wfbdebate.com/oauth2/authorize
content-security-policy: default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self' https://auth.tub.dev.wfbdebate.com
strict-transport-security: max-age=31536000; includeSubDomains
referrer-policy: no-referrer
x-frame-options: DENY
x-content-type-options: nosniff
x-robots-tag: noindex, nofollow
```
The header lines may come in another order.

**A direct call to the function URL is refused before the function runs.** The function URL
requires `AWS_IAM`, and an unsigned request is refused by Lambda's own check with Lambda's own body.
The app never answers 403 and never says `Forbidden`, so this answer cannot have come from it.

```bash
curl -sS -w '\n%{http_code}\n' "${FUNCTION_URL}healthz"
curl -sS -w '\n%{http_code}\n' "${FUNCTION_URL}"
```
Success looks like, twice:

```text
{"Message":"Forbidden"}
403
```
A `200` or `{"status":"ok"}` here means the function URL is open to the internet: stop, and check
in the Lambda console that the URL's auth type is `AWS_IAM`.

**Record the cold start.** ADR-0019 (c) 7 asks for the function's init duration, from its
`REPORT` lines. The first request after a deploy starts a new environment, so step 8's own requests
produced one.

```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app \
  --filter-pattern '"Init Duration"' --query 'events[-3:].message' --output text
```
Success looks like: up to three `REPORT RequestId: ...` lines, each with `Init Duration: <n> ms`.
Copy them into [What to record](#what-to-record).

## Step 9 — Confirm the roles are least-privilege

**The function's role** against ADR-0019's role table, with `simulate-principal-policy`. The bucket
and key names are dev's.

**Operator command** (expected runtime ~2 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
ROLE=$(aws iam get-role --role-name debate-dev-tub-function --query Role.Arn --output text)
BUCKET=arn:aws:s3:::debate-dev-evidence-a7508de8

echo "== reads it may make (expect allowed)"
for KEY in reports/tub/search/current.json reports/landscape/example26/2026-01-05/report.md raw/example/file.docx manifests/_suppression/suppression-list.jsonl; do
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" --action-names s3:GetObject \
    --resource-arns "${BUCKET}/${KEY}" --query 'EvaluationResults[].[EvalResourceName,EvalDecision]' --output text
done

echo "== everything else in the bucket (expect implicitDeny)"
aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names s3:GetObjectVersion s3:PutObject s3:DeleteObject \
  --resource-arns "${BUCKET}/raw/example/file.docx" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$ROLE" --action-names s3:GetObject \
  --resource-arns "${BUCKET}/parsed/example.json" \
  --query 'EvaluationResults[].[EvalResourceName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$ROLE" --action-names s3:ListBucket \
  --resource-arns "$BUCKET" --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$ROLE" --action-names s3:ListBucket \
  --resource-arns "$BUCKET" --context-entries ContextKeyName=s3:prefix,ContextKeyValues=raw/,ContextKeyType=string \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text

echo "== the one listing it may make, of the landscape bundles (expect allowed)"
aws iam simulate-principal-policy --policy-source-arn "$ROLE" --action-names s3:ListBucket \
  --resource-arns "$BUCKET" --context-entries ContextKeyName=s3:prefix,ContextKeyValues=reports/landscape/,ContextKeyType=string \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text

echo "== its log groups: append only (expect allowed, then implicitDeny)"
aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names logs:CreateLogStream logs:PutLogEvents \
  --resource-arns "arn:aws:logs:us-east-1:$(aws sts get-caller-identity --query Account --output text):log-group:debate-dev-tub-audit:log-stream:example" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names logs:DeleteLogGroup logs:DeleteLogStream logs:PutRetentionPolicy \
  --resource-arns '*' --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text

echo "== its two parameters (expect allowed), and Cognito (expect implicitDeny)"
aws iam simulate-principal-policy --policy-source-arn "$ROLE" --action-names ssm:GetParameter \
  --resource-arns "arn:aws:ssm:us-east-1:$(aws sts get-caller-identity --query Account --output text):parameter/debate-dev-tub/cookie-keys" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
  --action-names cognito-idp:AdminCreateUser cognito-idp:ListUsers \
  --resource-arns '*' --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text

echo "== attached managed policies (expect nothing printed)"
aws iam list-attached-role-policies --role-name debate-dev-tub-function --query 'AttachedPolicies[].PolicyArn' --output text
```
Success looks like: `allowed` for the four reads, the landscape listing, the two log actions and
`ssm:GetParameter`; `implicitDeny` for everything else, including `parsed/`, a listing with no
prefix and a listing of `raw/`; and an empty line for the attached policies. Any `allowed` in the
second, fifth or sixth group means the role is wider than the table: stop. Before `v1-e39-t17` the
role had three reads and no listing at all.

**The two permission sets.**

**Operator command** (expected runtime ~2 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
DEPLOYER=$(aws iam list-roles --query 'Roles[?starts_with(RoleName, `AWSReservedSSO_DebateDevTubDeployer`)].Arn' --output text)
ACCOUNTS=$(aws iam list-roles --query 'Roles[?starts_with(RoleName, `AWSReservedSSO_DebateDevTubAccounts`)].Arn' --output text)

echo "== deployer on its own function (expect allowed), on prod's and on IAM (expect implicitDeny)"
aws iam simulate-principal-policy --policy-source-arn "$DEPLOYER" --action-names lambda:UpdateFunctionCode \
  --resource-arns "arn:aws:lambda:us-east-1:${ACCOUNT}:function:debate-dev-tub" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$DEPLOYER" --action-names lambda:UpdateFunctionCode \
  --resource-arns "arn:aws:lambda:us-east-1:${ACCOUNT}:function:debate-prod-tub" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$DEPLOYER" \
  --action-names lambda:UpdateFunctionConfiguration iam:PassRole s3:GetObject \
  --resource-arns '*' --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text

echo "== accounts on its own pool (expect allowed), and a sign-in as a student (expect implicitDeny)"
aws iam simulate-principal-policy --policy-source-arn "$ACCOUNTS" --action-names cognito-idp:AdminCreateUser \
  --resource-arns "arn:aws:cognito-idp:us-east-1:${ACCOUNT}:userpool/${POOL_ID}" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
aws iam simulate-principal-policy --policy-source-arn "$ACCOUNTS" \
  --action-names cognito-idp:AdminInitiateAuth cognito-idp:AdminUpdateUserAttributes \
  --resource-arns "arn:aws:cognito-idp:us-east-1:${ACCOUNT}:userpool/${POOL_ID}" \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output text
```
Success looks like: `allowed` on the deployer's own function and the accounts set's
`AdminCreateUser`; `implicitDeny` on everything else. What `TubAccounts` may do to a student's web cuts is
limited by the item's key, and [the cut worker's runbook](cut-worker.md#the-read-back-one-read-allowed-one-refused)
checks it with one allowed and one refused read.

## Step 10 — Sign in on dev, and record the managed login's asset hosts

School IT will allow the pilot's hostnames and nothing else (ADR-0019 (a) 7), so every host the
managed login pages load from has to be on the request. The documentation names none beyond the
login host, so they are measured here, on dev, with the browser's network panel open.

This needs a dev account: the maintainer's own, in the `coach` group, made with the coach's
`tub users add` (`v1-e39-t05`, [the accounts guide](../guides/evidence-search-accounts.md)). Its
temporary password is printed once; you set a new one at the first sign-in. On 2026-10-19, before
`tub users` existed, this account was made with `aws cognito-idp admin-create-user`; if yours
exists already, run `tub users reset` in place of `add` for a new temporary password.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
export TUB_USER_POOL_ID="$POOL_ID"
uv run debate-research tub users add "$PILOT_USERNAME" --role coach --env dev
```
Success looks like `Created <your dev username> (coach).` and a temporary password, shown that once.
The command runs as `debate-dev-tub-accounts` and writes one record to the audit group's
`tub-users` stream.

Then, in Chrome on your Mac, in an **Incognito** window (⌘⇧N). A normal window logs the new-tab
page's Google traffic as well, and its saved managed-login session would skip the very pages this
step measures.

1. Open DevTools (⌥⌘I), the **Network** tab. Tick **Preserve log** and **Disable cache**.
2. Open `https://tub.dev.wfbdebate.com/` in that window. The pilot sends you to managed login.
3. Sign in with `$PILOT_USERNAME` and the temporary password, set a new password of at least 12
   characters, and set up the authenticator app: scan the QR code with an authenticator on your
   phone and enter its code.
4. You land back on `https://tub.dev.wfbdebate.com/`, signed in: the page says *Signed in as* your
   dev username. (Before `v1-e39-t05` was deployed, the callback answered `{"detail":"Not Found"}`,
   which still showed the redirect reached the pilot through CloudFront.)
5. Save the log: the Network toolbar's download arrow (Export HAR), as `tub-signin-1.har` in
   Downloads.
6. Sign out with the page's *Sign out* button, close the Incognito window, open a new one, and
   repeat steps 1 and 2. Sign in with the new password and an authenticator code: the ordinary
   sign-in. Save that log as `tub-signin-2.har`.

Then list the distinct hosts the two sign-ins loaded, with what each served and what loaded it.
The HAR files hold the sign-in form data, password included, so the same block deletes them.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
python3 - "$HOME/Downloads/tub-signin-1.har" "$HOME/Downloads/tub-signin-2.har" <<'PY'
import collections
import json
import sys
from urllib.parse import urlparse

seen = collections.defaultdict(lambda: [set(), set()])
for path in sys.argv[1:]:
    entries = json.load(open(path))["log"]["entries"]
    for entry in entries:
        host = urlparse(entry["request"]["url"]).hostname
        if not host:
            continue
        seen[host][0].add(entry.get("_resourceType", "?"))
        initiator = entry.get("_initiator", {})
        source = initiator.get("url") or ""
        if not source:
            frames = initiator.get("stack", {}).get("callFrames", [])
            source = frames[0]["url"] if frames else ""
        seen[host][1].add(urlparse(source).hostname or initiator.get("type", "?"))
for host in sorted(seen):
    types, sources = seen[host]
    print(f"{host}\t{','.join(sorted(types))}\tloaded by: {','.join(sorted(s for s in sources if s))}")
PY
rm -f "$HOME/Downloads/tub-signin-1.har" "$HOME/Downloads/tub-signin-2.har"
ls "$HOME/Downloads" | grep -c tub-signin
```
Success looks like:

- the managed login page rendered (a form for the username and password, in Cognito's default
  style), and the password change and the QR code were offered;
- one line per host, ending in `0` (both files deleted).

On 2026-10-19 the list was `auth.tub.dev.wfbdebate.com`, `tub.dev.wfbdebate.com` and three
`*.cloudfront.net` hosts. If any Google host appears (`ogs.google.com`, `*.gstatic.com`), it was
loaded by Chrome's new-tab page, not by the login: its "loaded by" column traces back to
`ogs.google.com`. Fill in [The managed login's asset hosts](#the-managed-logins-asset-hosts).

## Step 11 — Prod

The same sequence, with two differences: **the deploys run from a `main` worktree**, which the
deploy script enforces (a clean `main` equal to `origin/main`, ADR-0013), and so the prod function
can only be created after this task has been merged to `dev` and promoted to `main`. The targeted
apply can run before that.

Read every prod plan as carefully as dev's: it is the same 1, then 41, resources under
`module.evidence_search`, with prod's names, and nothing else changes.

**11a — The repository alone** (as step 1):

**Operator command** (expected runtime ~2 min)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/prod init
terraform -chdir=infrastructure/envs/prod apply -target=module.evidence_search.aws_ecr_repository.function
```
Success looks like `Apply complete! Resources: 1 added, 0 changed, 0 destroyed.`

**11b — The first prod deploy**, from a `main` worktree after the promotion. `MAIN_WT` is that
worktree, set up as the [team website runbook's deploy worktrees](team-website.md#the-deploy-worktrees)
are, including `uv sync --all-packages` after every pull.

**Operator command** (expected runtime ~3 min)
Where: the `main` worktree
```bash
MAIN_WT=/path/to/your/main/worktree
cd "$MAIN_WT"
git pull --ff-only
uv sync --all-packages
TUB_DEPLOY_PROFILE=debate-admin scripts/tub_deploy.sh prod
```
Success looks like `clean, on main, and equal to origin/main.`, a pushed `debate-prod-tub@sha256:`
digest, and the message that the function `debate-prod-tub` does not exist yet.

**11c — Apply prod in full** (as step 3), from `$WT` if it is now the merged checkout, or from
`MAIN_WT`:

**Operator command** (expected runtime ~25 min)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/prod apply
```
Success looks like `Apply complete! Resources: 41 added, 0 changed, 0 destroyed.` and
`evidence_search_url = "https://tub.wfbdebate.com/"`.

**11d — The prod settings and keys.** Repeat steps 5 and 6 with prod's names:
`debate-prod-tub-audit`, `auth.tub.wfbdebate.com`, `/debate-prod-tub/cookie-keys`, and `POOL_ID`
and `CLIENT_ID` read from `infrastructure/envs/prod`. Generate new keys for prod; never copy dev's.
Each read-back should match dev's, with prod's names.

**11e — Deploy prod as TubDeployer and check it** (as step 8, from `MAIN_WT`):

```bash
cd "$MAIN_WT"
scripts/tub_deploy.sh prod
curl -sS -o /dev/null -w '%{http_code} %header{cache-control}\n' https://tub.wfbdebate.com/
curl -sSI https://tub.wfbdebate.com/ | grep -i -c '^x-robots-tag:'
```
Success looks like the deploy ending `Deployed <sha> to prod: https://tub.wfbdebate.com/`, then
`302 private, no-store` (the redirect to managed login), then `0`: prod is not marked noindex. The direct call to prod's function
URL is refused exactly as in step 8. Repeat step 9 with prod's names.

No account is made in the prod pool here. Students' accounts are the coach's, with `tub users add`
([the accounts guide](../guides/evidence-search-accounts.md)).

**Applied in prod, 2026-11-03**, after promotion #810 (`main` at `3f827613`), each plan read by the PM:

* Prod's `owner.auto.tfvars` gained the deployer and accounts lines first (the `grep -c -E` check: 2).
  The read-only plan: `106 to add, 6 to change, 0 to destroy`, nothing replaced, and two account
  assignments, both new (the pilot's deployers and accounts). Besides the pilot it carried an idle
  copy of the cloud run's shell (no task definition and no schedule, as no prod image is set) and
  Bedrock's invoker set with nobody assigned.
* **11a:** the repository alone, `1 added`. **11b:** the image for `3f827613` pushed as `debate-admin`
  (`sha256:29dda1fe…`), the function not yet there, as expected.
* **11c:** a fresh plan matched the read one less the repository (`105 to add, 6 to change, 0 to
  destroy`) and was applied as a saved plan. It stopped at `aws_cognito_user_pool.pilot` with SES's
  identity not yet verified, after creating 85 resources, as dev's first apply did. Once
  `VerifiedForSendingStatus` read `True`, a fresh plan of the remaining `20 to add` was read and
  applied, and the plan after it said `No changes`.
* **11d:** the audit log group's deletion protection (`400 True`), managed-login branding (`True`),
  the login domain `ACTIVE`, version 2, `TLS_V1_2_2021`; prod's cookie keys generated fresh, version
  2, two 32-byte keys.
* **11e:** deployed as TubDeployer (image `sha256:e26ab269…`): `302 private, no-store` to
  `auth.tub.wfbdebate.com`, the five security headers and no `x-robots-tag`, and the function URL
  `403` twice.

When a saved plan's apply stops partway, the saved plan is stale: plan again, read it, and apply
the new one; never rerun the old file.

## Step 12 — The web-filter request to school IT

School IT allows the prod hostnames and nothing else (ADR-0019 (a) 7): the pilot host, the login
host, and any other host [step 10](#step-10--sign-in-on-dev-and-record-the-managed-logins-asset-hosts)
found, written with its prod name where it has one. Never the dev hostnames: dev holds no student.
The authenticator app runs on the student's phone and needs no hostname.

**First, confirm the asset hosts on prod's login page.** The three `*.cloudfront.net` hosts were
measured on dev's login page. AWS does not document whether every pool's managed login uses the
same ones, so prod's page is checked before the request goes out. No account is needed: loading
the login page is enough. In an Incognito window with the Network panel open, as in step 10, open
the URL this prints. Save the log as `tub-prod-login.har` in Downloads, and run step 10's listing
command with `"$HOME/Downloads/tub-prod-login.har"` in place of the two files, and that file in its
`rm` line.

```bash
cd "$WT"
PROD_CLIENT_ID=$(terraform -chdir=infrastructure/envs/prod output -raw evidence_search_client_id)
echo "https://auth.tub.wfbdebate.com/oauth2/authorize?response_type=code&client_id=${PROD_CLIENT_ID}&redirect_uri=https%3A%2F%2Ftub.wfbdebate.com%2Fauth%2Fcallback&scope=openid"
```
Success looks like: `auth.tub.wfbdebate.com` and the same three `*.cloudfront.net` hosts as the
[table](#the-managed-logins-asset-hosts). If prod lists different ones, send prod's.

Then send the request. The text, with the hosts as confirmed on prod:

```text
Subject: Web filter request: the debate team's evidence search

Hello,

The debate team's evidence search tool, approved for students by the activities director, needs
these hostnames allowed through the school web filter on student Chromebooks:

tub.wfbdebate.com
auth.tub.wfbdebate.com
dnh6qh3zeqkj3.cloudfront.net
d14wtojjlkahd9.cloudfront.net
d2gc27jy00o0yk.cloudfront.net

All five serve HTTPS only. The last three are Amazon Web Services' content network, which serves
the sign-in page's scripts, styles and images. Nothing needs installing, and students sign in with
an account the coach creates; no Google or school account is used.

Thank you,
```

Success looks like: IT's confirmation, and a Chromebook on the school network that opens
`https://tub.wfbdebate.com/` and shows the sign-in page at `auth.tub.wfbdebate.com`. Record the date.

## Dev's smoke checks (`v1-e39-t10`)

validate-dev's `cloud` job checks the pilot in dev on every run, through CloudFront, with no account:
`tests/smoke/cloud -m "live and dev"`. 17 `GET` and three `POST` requests, none signed in: `/healthz` answers
`{"status":"ok"}`; `/`, a search, `/account` and `/cut` asked for without a session are sent, `302`, to
`https://auth.tub.dev.wfbdebate.com/oauth2/authorize` with the pilot's callback; `/signed-out` links
`app.js` and `app.css` at content-hashed paths served `public, max-age=31536000, immutable`, and a
stale digest is `404`; and every answer carries CloudFront's Content-Security-Policy. For web cutting
(`v1-e42-t05`), a made-up cut job's page, status, copy and file are sent to managed login too, starting or
deleting a cut is `401`, and none of those answers says anything of a job. No request holds a sentence or a
link. The workflow
holds no secret, no AWS credential and no TOTP seed. It checks what dev serves, whichever commit was
last deployed there, so a pilot that is down in dev turns `validate-dev` red.

To run the same checks by hand, after a deploy to dev or to confirm a red `cloud` job:

**Operator command** (expected runtime ~10 s)
Where: `$WT`
```bash
cd "$WT"
uv run pytest tests/smoke/cloud -m "live and dev" -n 0 -p no:randomly
```
Success looks like `5 passed`. A failure names the request and what came back, for example
`GET /search?q=reserve+margin: 200` (a page answered without a session) or a CSP that is not the
distribution's.

## The signed-in journey on dev

What only a signed-in debater sees is checked by `scripts/tub_dev_journey.py`, which opens a Chromium
window and waits for **you to sign in** on managed login's own page with your dev account (step 10's)
and the code your authenticator app shows. Nothing stores a password, a seed or a session: the window's
profile is new and is deleted when the script ends. It then searches the dev seed's card, opens it,
copies it and downloads it; after a removal, a second command checks the card is gone.

Run it before the coach's beta, and after a deploy to dev that changes the pages. It needs the seed in
dev's index, which this section puts there by the ordinary commands and takes out again at the end,
because the weekly run indexes only the caselists it follows and its shrink guard refuses an index that
drops a store dev's current one holds: left in, the seed would stop the next Wednesday's publish.

**The seed.** One weekly archive of the synthetic caselist `testcl26`, dated 2026-10-27, three files
from three invented schools (Quillfern Academy, Ostrander Vale, Brindlecote High), each a structural
fixture of the repository (`tests/fixtures/debate_files/structural/`), so no real disclosure is in
it. `testcl26` is a slug `tub index build` accepts (`v1-e39-t22`) and no weekly run follows
(`caselist.sync_caselists` is `hsld26`, `hspolicy26`, `hspf26`), so no run imports into it, restores
it, indexes it or gives it a landscape report, and nothing of it reaches a real caselist's report.
Dev's `testcl26` already holds `RM-2026-90`'s synthetic weeks, up to 2026-09-29; none of their schools
is reused. The seed indexes to **2 documents** and 4 occurrences: one card in all three files, and the
card the journey opens, *Reserve margins are already below the planning standard*, in the Quillfern
Academy file alone, which is the file the removal takes.

**Where the stores come from.** Since the cutover the cloud run holds dev's state, and this Mac's data
directory no longer holds the weeks the cloud ran. So the index is built from a working copy restored
from the dev bucket (`caselist restore-run-state`, as for a hand publish to prod), the seed imported
into that copy, and the copy deleted at the end (data-use policy 1.18). Every block that writes runs
with the copy named for that one command (`env DEBATE_STORAGE__DATA_DIR=...`), so no override is left
set. Do it all in one terminal window, not on a Wednesday, and not while a cloud run holds the lock.

Once: `uv run playwright install chromium`, in `$WT`.

**Once, before J1: the seed's names are no real school's** (PM ruling 2026-10-31; run 2026-10-31: `0`). The seed's three
school names and its tournament are invented; this checks that no disclosed path in this Mac's
manifests holds any of them. It prints a count, never a path or a name.

**Operator command** (expected runtime seconds)
Where: any terminal
```bash
grep -rliE 'quillfern|ostrander|brindlecote|lanternfield' "$HOME/.debate-research/dev/objects/manifests" | grep -v '/testcl26/' | wc -l
```
Success looks like `0`. Anything else: stop and tell the PM, who renames the seed before it reaches
dev.

### J1 — Write the seed

**Operator command** (expected runtime seconds; writes one file under your home directory)
Where: `$WT`
```bash
cd "$WT"
uv run python scripts/tub_dev_journey.py seed --out "$HOME/tub-journey-seed"
```
Success looks like, as of `v1-e39-t10`:

```text
archive /Users/<you>/tub-journey-seed/testcl26-2026-10-27.zip
archive sha256 494c3359887c43ac5236c6d0f51701c6f978580efe9cb7c290451a0116948657
caselist testcl26, snapshot 2026-10-27
remove b3afe1c4f57df962b3200ec08b3d1efe023c0243a9b31154f787348864036fa8  Quillfern Academy/QfAn/...
keep   0cf11d8ceb4127b9cece994680afba6d38771a41d1b920ee508af25c0a7c0ab6  Ostrander Vale/OvTe/...
keep   dcb67b1adf100a78da2f7e96969b9e7d1e555eeddbe64be019f034a922a20268  Brindlecote High/BrHo/...
```
The `remove` line's sha256 is `REMOVE_SHA` in J7. The script writes the same bytes every time, so
running it again changes nothing.

### J2 — Restore a working copy from the dev bucket

It holds the dev lock while it restores and writes nothing to the bucket but the lock. About 10 GB.
It stops if a pull is running, a `DEBATE_*` override is set, or it is Wednesday.

**Operator command** (expected runtime several minutes)
Where: your Mac, the window you keep to J10
```bash
COPY="$HOME/.debate-research/dev-journey-copy"
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
echo "running pull: ${PULL:-none}"
echo "DEBATE_ overrides: ${OVERRIDES:-none}"
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set (above), or it is Wednesday, the cloud run's day"
else
  aws sso login --profile debate-dev-evidence
  cd "$HOME" && env DEBATE_ENV=dev debate-research caselist restore-run-state --into "$COPY"
  ls "$COPY/debate-research-restored-copy.json"
fi
```
Success looks like the restore's summary and then the marker's path. `RUN_LOCK_HELD`: a cloud run is
going; wait for it (`debate-research caselist runs --remote --last 1`) and run the block again.

### J3 — Import the seed into the copy

Every block from here starts with the same check, and stops unless `COPY` names a restored copy.
First the dry run, which writes nothing:

**Operator command** (expected runtime seconds)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research caselist import \
    "$HOME/tub-journey-seed/testcl26-2026-10-27.zip" --caselist testcl26 --snapshot 2026-10-27 --dry-run
fi
```
Read: **3** members, **3** first seen, nothing skipped, held or warned about. Anything held at a
removed path means the seed reuses a path `RM-2026-90` removed: stop. `SnapshotOutOfOrder` means
`testcl26` has a week after 2026-10-27: stop, and take it to the PM. Then the import, which writes the
copy only:

**Operator command** (expected runtime seconds)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research caselist import \
    "$HOME/tub-journey-seed/testcl26-2026-10-27.zip" --caselist testcl26 --snapshot 2026-10-27
fi
```
Success looks like the same counts, now applied: 3 members, 3 first seen, 3 newly stored.

### J4 — Publish the seed's week, then parse it

The function downloads a card from the bucket's `raw/`, so the seed's sources go there. The dry run
first:

**Operator command** (expected runtime seconds)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research caselist publish \
    --caselist testcl26 --snapshot 2026-10-27 --dry-run
fi
```
Read: every planned upload is `testcl26`'s: its 2026-10-27 manifest and the seed's **3** sources
under `raw/caselist/testcl26/`. Anything of another caselist: stop. Then the publish, and the parse of
the copy, which writes the copy only and is the plan of the next block's publish:

**Operator command** (expected runtime ~1 min)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research caselist publish \
    --caselist testcl26 --snapshot 2026-10-27
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research caselist parse --caselist testcl26
fi
```
Success looks like the publish making the uploads its dry run planned, then the parse's table with
**Sources 3**, **Parsed 3** and **Cards 4**, and the version it wrote. `--publish-only` takes no
`--dry-run`: that table is its plan, and it publishes that version directory of `testcl26` and nothing
else. Anything but those counts: stop. Then its aggregates to the bucket, so a removal finds them:

**Operator command** (expected runtime seconds)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research caselist parse \
    --caselist testcl26 --publish-only
fi
```
Success looks like `parsed/testcl26/<version>/` published, its uploads above zero.

### J5 — Build dev's index with the seed, and check it before it is published

The build indexes the stores dev's current index holds, read from its manifest, and `testcl26`, from
the copy. It writes the copy only. The check then compares the new manifest with the current one: every
store dev's index holds must be the same store (its `occurrences_sha256`), the suppression list the
same list, and `testcl26` must hold 2 documents. A copy that is behind the bucket, or a list the copy
lacks, stops here, before anything is published.

**Operator command** (expected runtime a few minutes, a rebuild of the full corpus)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  SEED="$HOME/tub-journey-seed"
  BUCKET=$(cd "$WT" && python3 -c 'import tomllib; print(tomllib.load(open("config/profiles/dev.toml", "rb"))["storage"]["s3"]["bucket"])')
  aws s3 cp "s3://${BUCKET}/reports/tub/search/current.json" "$SEED/current.json" --profile debate-dev-evidence
  MANIFEST_KEY=$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["manifest_key"])' "$SEED/current.json")
  aws s3 cp "s3://${BUCKET}/${MANIFEST_KEY}" "$SEED/before-manifest.json" --profile debate-dev-evidence
  STORES=$(python3 -I -c 'import json, sys; print(" ".join("--caselist " + one["caselist"] for one in json.load(open(sys.argv[1]))["stores"]))' "$SEED/before-manifest.json")
  echo "dev's index holds: $STORES"
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research --json tub index build \
    ${=STORES} --caselist testcl26 > "$SEED/seeded-build.json"
  echo "build exit $?"
  python3 -I - "$SEED/before-manifest.json" "$SEED/seeded-build.json" <<'PY'
import json, sys
before = json.load(open(sys.argv[1]))
built = json.load(open(sys.argv[2]))["data"]["manifest"]
old = {one["caselist"]: one["occurrences_sha256"] for one in before["stores"]}
new = {one["caselist"]: one["occurrences_sha256"] for one in built["stores"]}
problems = [f"{name}: not the store dev's index holds" for name in old if new.get(name) != old[name]]
if built["suppression"]["sha256"] != before["suppression"]["sha256"]:
    problems.append("the suppression list is not the one dev's index read")
seeded = built["counts"]["documents_by_store"].get("testcl26")
if seeded != 2:
    problems.append(f"testcl26 holds {seeded} documents, not 2")
print("built", built["index_id"], "from", sorted(new))
print("\n".join("STOP: " + one for one in problems) or "OK: dev's stores and list, and the seed's 2 documents")
PY
fi
```
Success looks like `build exit 0`, the new index id with the stores and `testcl26`, then `OK: ...`. Any
`STOP` line: publish nothing, delete the copy (J10) and take the lines to the PM. Then the publish,
whose shrink guard passes because no store shrinks:

**Operator command** (expected runtime ~2 min)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  INDEX_DIR=$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["data"]["directory"])' "$HOME/tub-journey-seed/seeded-build.json")
  echo "publishing $INDEX_DIR"
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research tub index publish --env dev --index "$INDEX_DIR"
fi
```
Success looks like the table ending in `reports/tub/search/current.json`, naming the index J5's check
printed. Dev's function loads it within five minutes.

### J6 — The journey

Five minutes after J5's publish:

**Operator command** (expected runtime ~3 min, most of it your sign-in)
Where: `$WT`
```bash
cd "$WT"
uv run python scripts/tub_dev_journey.py journey
```
Sign in when the window shows managed login. Success looks like one `PASS` line a step (sign in, search,
result count, open the card, provenance on the card page, back link, Copy card, the copy holds the card,
no provenance line in the copy, download offered, download), then `card path /cards/testcl26/<64 hex>`
and `journey: every step passed`. Keep the card path for J8. `FAIL download offered` means the index
was parsed by another parser than the one dev's function runs: parse and build with the build dev runs.
Record the result in the session report or `docs/data/evidence-search-pilot.md`.

### J7 — Remove the seed's Quillfern Academy file

The removal runbook's procedure, with `--source` and the exercise id `RM-2026-91` (exercise ids run
from 90, [the register](../data/caselist-removal-requests.md)), on this Mac's own data directory: in
bucket mode the removal restores the run's state first. Run it from a build carrying `v1-e30-t33`
(`$WT` on `dev` after it merged): since that task a whole-file removal reaches only the version
directories that hold the file's parsed file, and rewrites their aggregates in place, so nothing is
rebuilt afterwards. **The dry run decides whether to go on.** The run's state was saved by the cloud
run, which never saw the seed's week (the seed went in through the copy), so read the plan before
anything else.

**Operator command** (expected runtime seconds; reads only)
Where: `$WT`, a new window, so `COPY` and no other variable is set
```bash
REMOVE_SHA=b3afe1c4f57df962b3200ec08b3d1efe023c0243a9b31154f787348864036fa8
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
else
  aws sso login --profile debate-dev-evidence
  cd "$WT" && DEBATE_ENV=dev uv run debate-research caselist remove --source "$REMOVE_SHA" --request RM-2026-91 --reason POLICY
fi
```
Go on only if all of these hold:

- **WILL BE REMOVED** lists that one file, with its object under `raw/caselist/testcl26/` and its
  parsed file under `parsed/testcl26/2026.10.27-docx-7/`, and **SHARED, KEPT** lists nothing.
- **AGGREGATES REWRITTEN WITHOUT THE REMOVED ROWS** lists exactly three tables, all `bucket`, all
  under `parsed/testcl26/2026.10.27-docx-7/`: `index.jsonl` *rewritten (-1 of 3 row(s), ...)*,
  `failures.jsonl` *holds none: left as it is*, and `occurrences.jsonl` *rewritten (-2 of 4 row(s),
  ...)*. Those counts are the seed's: three files, and four occurrence rows, two of them the removed
  file's. No `here` line, since this Mac's own store never held the seed, and no other caselist or
  version directory. Write down each table's bytes: the PM records them.
- No *AGGREGATES DELETED IN RETIRED VERSION DIRECTORIES* section, and no *UNREADABLE* line.

If the plan does not find the file, or lists any other aggregate, stop: publish the teardown (J9),
delete the copy (J10), and take the plan to the PM. Otherwise the execution, the same flags with
`--execute`, which is the removal runbook's [step 5](caselist-removal.md#step-5--execute-in-dev):

**Operator command** (expected runtime about a minute; removes, and cannot be undone)
Where: the same window as the dry run
```bash
REMOVE_SHA=b3afe1c4f57df962b3200ec08b3d1efe023c0243a9b31154f787348864036fa8
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
else
  aws sso login --profile debate-dev-evidence
  aws sso login --profile debate-dev-evidence-removal
  cd "$WT" && DEBATE_ENV=dev DEBATE_REMOVAL_PROFILE=debate-dev-evidence-removal uv run debate-research caselist remove --source "$REMOVE_SHA" --request RM-2026-91 --reason POLICY --execute
fi
```
Success looks like `DONE in dev`, then *Parsed store: 2 aggregate(s) rewritten without 3 row(s); 0
in retired directories deleted. Nothing is to be rebuilt.* Then the removal runbook's
[P1b](caselist-removal.md#p1b--right-after-done-the-aggregates-were-rewritten-and-nothing-is-rebuilt),
the check, with no parse: its block for `parsed/testcl26/2026.10.27-docx-7/occurrences.jsonl`
prints `0`. `RUN_LOCK_HELD`: a cloud run is going; wait for it and run the execution again. Any
`INCOMPLETE`: run the same execution again, and tell the PM. Note the time `DONE` printed. Add
`RM-2026-91` to the register as an operator exercise, as `RM-2026-90` is.

### J8 — Five minutes after `DONE`: the card is gone

**Operator command** (expected runtime ~2 min, most of it your sign-in)
Where: `$WT`
```bash
cd "$WT"
uv run python scripts/tub_dev_journey.py removed --card-path "/cards/testcl26/the-64-hex-J6-printed"
```
Success looks like `PASS the removed card's page`, `PASS the removed card is not in the results` and
`removed: every step passed`. The other seed card stays, without Quillfern Academy's line.

### J9 — Take the seed out of dev's index

Rebuild from the copy with the stores J5 read, without `testcl26`, and publish it past the shrink guard,
which refuses an index that drops a store: that is the one store it drops. The check compares the
stores with J5's `before-manifest.json`.

**Operator command** (expected runtime a few minutes)
Where: the window J2 to J5 ran in
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  SEED="$HOME/tub-journey-seed"
  STORES=$(python3 -I -c 'import json, sys; print(" ".join("--caselist " + one["caselist"] for one in json.load(open(sys.argv[1]))["stores"]))' "$SEED/before-manifest.json")
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research --json tub index build \
    ${=STORES} > "$SEED/teardown-build.json"
  echo "build exit $?"
  python3 -I - "$SEED/before-manifest.json" "$SEED/teardown-build.json" <<'PY'
import json, sys
before = json.load(open(sys.argv[1]))
built = json.load(open(sys.argv[2]))["data"]["manifest"]
old = {one["caselist"]: one["occurrences_sha256"] for one in before["stores"]}
new = {one["caselist"]: one["occurrences_sha256"] for one in built["stores"]}
print("built", built["index_id"], "from", sorted(new))
print("OK: the stores dev's index held before the seed" if new == old else "STOP: the stores are not the ones before the seed")
PY
fi
```
Success looks like `build exit 0` and `OK: ...`. Then the publish:

**Operator command** (expected runtime ~2 min)
Where: the same window
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ ! -f "${COPY}/debate-research-restored-copy.json" ]]; then
  echo "STOP: COPY does not name a restored copy; run J2 in this window"
else
  INDEX_DIR=$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["data"]["directory"])' "$HOME/tub-journey-seed/teardown-build.json")
  cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research tub index publish --env dev \
    --index "$INDEX_DIR" --allow-shrink "v1-e39-t10 dev journey: the testcl26 seed taken out of the index"
fi
```
Success looks like the table ending in `current.json` naming the teardown index, and the shrink it
allowed naming `testcl26` alone. A shrink naming any other store: that store changed under the copy;
take it to the PM before Wednesday.

### J10 — Delete the copy

**Operator command** (expected runtime seconds)
Where: the same window
```bash
if [[ -f "${COPY}/debate-research-restored-copy.json" ]]; then
  rm -rf "$COPY" "$HOME/tub-journey-seed"
  ls -d "$COPY" 2>/dev/null | wc -l
else
  echo "STOP: COPY does not name a restored copy, so nothing is deleted"
fi
```
Success looks like `0`. The seed archive goes with it; J1 writes it again, the same bytes.

## The web-cutting journey on dev (`v1-e42-t05`)

A made-up student cuts real cards on dev, and the coach sees what the student cut. **You sign in by hand**, twice, in
Chromium windows that `scripts/web_cut_dev_journey.py` opens. Nothing stores a password, an authenticator's seed or a
session, and both windows' profiles are deleted when the script ends. The script prints steps and counts, never a
sentence, a link, a title, a word of a card, what you type into a cite, a name or an id.

It is one run, and it closes four checks: `v1-e42-t05`'s ac2 and ac3, `v1-e42-t06`'s ac5 and `v1-e42-t23`'s ac7. The
results go in [the record](../data/web-cutting-dev-journey.md).

**When.** Only when all of these are true:

- The PM has said that cutting may be turned on in dev.
- Dev's tub and cut worker both hold `v1-e42-t22`, `v1-e42-t23`, `v1-e42-t26`, `v1-e42-t27`, `v1-e41-t45` and the second
  part of `v1-e42-t05`, which has the worker's log line for an article that gave no text. Step 4 checks it.
- You have chosen the page for the second cut, as below.
- It is not a Wednesday, and Chicago's midnight is at least two hours away. A new day would start a new limit.
- Nobody else is cutting in dev.

**What it costs.** Three cuts cost about $0.21 to $0.30. **The whole journey is held to $1.50** in model calls, which one call
could pass only by using more than its [measured
bound](../adr/0021-students-cut-a-card-on-the-tub.md#2-spending-reserved-before-the-job-held-again-before-each-call). A cut starts only while its whole $0.75 still fits in the account's $1.50 a day, and a joined card that is given
back leaves its dollars spent. No limit is changed for the run. A second run on another day, or with another made-up
account, has an allowance of its own.

**How long.** About 50 minutes. The cuts take a few minutes each, and never more than 27.

**Choose the page for the second cut first.** That cut is from a link, and its card should come back with a gap in its
cite: a part this site could not confirm. The script then checks that nobody can copy or download the card, asks you to
type the part in, and checks what the student and the coach see after it. It is one of the three cuts, not one more.

- Choose a public page of a few paragraphs or more that shows **no date anywhere**: not at the top, not at the end, not
  beside "updated". An organization's background or explainer page is often like this. One that names no author may do
  too. A news story or a journal article won't, because it states both.
- A page can state a date that you can't see. Then the card comes back with its whole cite, and the script asks for the
  third cut from such a page too. So have a second page ready.
- **Write the links on paper, and type them only into the form.** Never put one in this repository, a pull request, a
  command or a message. The record names only the kind of page, such as "an explainer page with no date".

Use one terminal for every step but step 7. Before you start, once: `uv run playwright install chromium`, and sign in to
`debate-admin` and `debate-dev-tub-accounts` with `aws sso login --profile <name>`.

### 1 — Make the made-up student

The name is random letters and digits.

**Operator command** (expected runtime seconds)
Where: `$WT`, not on a Wednesday
```bash
cd "$WT"
export TUB_USER_POOL_ID="$(aws cognito-idp list-user-pools --max-results 20 --profile debate-admin --region us-east-1 --query "UserPools[?Name=='debate-dev-tub'].Id" --output text)"
export JOURNEY_STUDENT="$(openssl rand -hex 4)"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; elif [ -z "$TUB_USER_POOL_ID" ]; then echo "STOP: dev's user pool was not found"; else uv run debate-research tub users add "$JOURNEY_STUDENT" --role student --env dev; fi
```
Success looks like `Created <the name> (student).` and a temporary password, shown once. Write both on paper.

### 2 — Sign in once as the student

By hand, in a new Incognito window in Chrome, at `https://tub.dev.wfbdebate.com/`. Enter the name and the temporary
password, set a new password of at least 12 characters, and set up your authenticator app. Have the app open first:
Amazon's two-step page runs out after about three minutes. Success looks like the search page with *Signed in as* at the
top. Then choose *Sign out* and close the window.

### 3 — Grant cutting

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; elif [ -z "$JOURNEY_STUDENT" ]; then echo "STOP: no account name is set in this terminal"; else uv run debate-research tub users cutting "$JOURNEY_STUDENT" on --env dev; fi
```
Success looks like `Gave cutting to <the name>. It takes effect within five minutes.`

### 4 — Check the deploys

The tub and the worker are deployed in the cut worker runbook's order, with cutting off:
[the order of the deploys](cut-worker.md#the-order-of-the-deploys), steps 1 to 4. Its last step, `cut_worker_commit dev`,
prints `It selects with card.select <version> on <model>, and with <version> for a cut with a card type`. **Write down
the two versions.** Step 8 asks for them. An ending of `has no version for a cut with a card type` means that there is
no second one.

This reads the commit each function's image was built from, and looks for the five other tasks in its history. The second
part of `v1-e42-t05` can't be found that way, because the commits of its first part and of its second both begin with
`v1-e42-t05`. So the block looks in that commit's own code for the words of the worker's log line.

**Operator command** (expected runtime seconds; read-only)
Where: the same terminal
```bash
cd "$WT"
git fetch -q origin
holds_the_journeys_tasks() (
  missing=0
  for name in debate-dev-tub debate-dev-tub-cut; do
    image=$(aws lambda get-function --profile debate-admin --region us-east-1 --no-cli-pager --function-name "$name" --query Code.ResolvedImageUri --output text) || { echo "STOP: ${name} could not be read"; exit 1; }
    built_from=$(aws ecr describe-images --profile debate-admin --region us-east-1 --no-cli-pager --repository-name "$name" --image-ids "imageDigest=${image##*@}" --query 'imageDetails[0].imageTags[0]' --output text) || { echo "STOP: the image ${name} runs is not in its repository"; exit 1; }
    if ! printf '%s' "$built_from" | grep -qE '^[0-9a-f]{40}$'; then echo "STOP: ${name} was not built from a commit alone. Deploy it again from a clean checkout"; exit 1; fi
    if ! git cat-file -e "${built_from}^{commit}" 2> /dev/null; then echo "STOP: this checkout does not have the commit ${name} was built from"; exit 1; fi
    echo "${name} was built from ${built_from}"
    for task in v1-e42-t22 v1-e42-t23 v1-e42-t26 v1-e42-t27 v1-e41-t45; do
      if [ "$(git log --format=%s "$built_from" | grep -c "^${task}-")" -gt 0 ]; then echo "OK: ${name} holds ${task}"; else echo "MISSING: ${name} does not hold ${task}"; missing=1; fi
    done
    if git grep -q 'an article gave no text to cut' "$built_from" -- packages/debate_core/src/debate_core/application/cut_jobs/runner.py; then echo "OK: ${name} holds the second part of v1-e42-t05"; else echo "MISSING: ${name} does not hold the second part of v1-e42-t05"; missing=1; fi
  done
  if [ "$missing" = 0 ]; then echo "OK: the journey can run"; else echo "STOP: deploy what is missing first"; exit 1; fi
)
holds_the_journeys_tasks
```
Success looks like the two commits, twelve `OK:` lines, six for each function, and then `OK: the journey can run`. Write the two commits in the record.

Then the checks that need no account:

**Operator command** (expected runtime ~10 s; read-only)
Where: the same terminal
```bash
cd "$WT"
uv run pytest tests/smoke/cloud -m "live and dev" -n 0 -p no:randomly
```
Success looks like `5 passed`.

### 5 — Turn cutting on

Only after step 4's `OK: the journey can run`, and with the PM's word.

**Operator command** (expected runtime seconds)
Where: the same terminal, not on a Wednesday
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```
Success looks like `Cutting is on in dev, for you and for the accounts you gave it to.`

### 6 — Run the journey

At least five minutes after step 3.

**Operator command** (expected runtime ~35 min, most of it waiting for cuts)
Where: the same terminal, not on a Wednesday
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else date +%s > "$HOME/web-cut-journey-start-seconds"; uv run python scripts/web_cut_dev_journey.py journey; fi
```
The first line says the most it can cost. Then do what each `NOW` line asks:

1. **Sign in as the made-up student** in the window that opens.
2. **Cut from one sentence.** Use a debate sentence of your own with no name in it. The form says *2 cuts left* at first,
   not 3, because it counts only the cuts whose whole $0.75 is sure to fit.
3. **Cut from one link:** the page you chose, with a sentence that it can prove.
4. **Sign in as the coach** in the second window, when it opens. The script moves about in both windows by itself, so
   leave the coach's one alone after that.
5. **Finish the cite**, in the student's window. Open the article from its link on the page and look for the missing part.
   Type it in, or tick that the article gives none, and press **Save the cite**. If you find the part, type it: that checks
   more. You have 15 minutes.
6. **Cut again** until the day's limit closes the form. That is after three cuts, or after more if a card is joined or a
   cut fails at no cost.
7. **Turn cutting off** when the script asks: step 7, in another terminal. It waits 15 minutes for it.

After each sign-in there is a `PASS sign in`. A good run of three cuts, whose second card has the gap, then prints these
lines, with the `NOW` lines between them:

```text
PASS the first window is a student's
PASS the form is open
PASS the form says that the coach sees the cuts
PASS cut 1 started
PASS cut 1 is over
PASS cut 1, from a sentence: a card
PASS cut 1, from a sentence: it can be saved
PASS Copy card
PASS the copy holds the card
PASS download
PASS cut 2 started
PASS cut 2 is over
PASS cut 2, from a link: a card with a gap in its cite
PASS cut 2, from a link: its page says that the cite is not finished
PASS cut 2, from a link: its cite has a mark for each missing part
Missing from the cite: author, date.
PASS cut 2, from a link: an unfinished card has no button to save it
PASS cut 2, from a link: the site refuses an unfinished card's copy
PASS cut 2, from a link: the site refuses an unfinished card's file
PASS cut 2, from a link: the student's list says that the cite is not finished
PASS the second window is the coach's
PASS What debaters cut is under Coach
PASS cut 2, from a link: the coach's list and page name the gap
PASS cut 2, from a link: the cite was saved
PASS cut 2, from a link: its page says what was added by hand
PASS cut 2, from a link: the cite has what was filled in
PASS cut 2, from a link: the cite says what was added by hand
PASS cut 2, from a link: it can be saved
PASS cut 2, from a link: Copy card
PASS cut 2, from a link: the copy holds the card
PASS cut 2, from a link: download
PASS cut 2, from a link: the copy has the finished cite
PASS cut 2, from a link: the file has the finished cite
PASS cut 2, from a link: the student's list says how the cite was finished
PASS cut 2, from a link: the coach's list and page say how it was finished
PASS cut 2, from a link: the coach's page has the finished cite
PASS cut 3 started
PASS cut 3 is over
PASS cut 3, from a sentence: a card
PASS cut 3, from a sentence: it can be saved
PASS the day's limit closes the form
PASS the site refuses a cut past the limit
The limit came after 3 cuts.
NOT SEEN a joined card: no card of this run joined two distant parts, which about one in five does. The run is complete without it, and v1-e42-t22's steps are still to be seen on dev.
PASS the coach opens the student's cut
PASS the coach's page gives no copy and no file
PASS the cut is still on the student's list
PASS the student can remove the cut
PASS the site says that the cut is removed
PASS the site asks before it removes
PASS the cut is off the student's list
PASS the student can't open it again
PASS the coach still sees the cut
PASS the coach sees that it was removed
PASS removing a cut gives none back
PASS the coach's switch closes the form
PASS the site refuses a cut while it is off
journey: every step passed
```

- **`no card` for a cut is not a failure of the run.** It is a result, and step 8 gives its code.
- **`Missing from the cite`** names the parts your page did not confirm. A page with no date gives `date` alone.
- **`NOT SEEN a card with a gap in its cite`** is not a failure either. Every card came back with its whole cite, or joined,
  or there was no card. The run is complete without it. Tell the PM.
- **`NOT SEEN a joined card`** is not one either. About one card in five joins two distant parts, so a run may have none.
  When there is one, its own `PASS` lines say that neither button is there, that the site refuses its copy and its file,
  and that the day's cut is given back.
- **Any other `NOT SEEN`** means the run could not show that step. The last line counts them. Tell the PM which.
- **`FAIL`** stops the run. Do step 7 at once, then steps 8 to 10, and send the PM the line.

A student can still select the text of a joined card by hand, print the page or photograph it. The site refuses only the
copy and the file, and the journey checks no more than that.

### 7 — Switch cutting off

When the script asks, and at once if the run stops early. Any day, Wednesdays included.

**Operator command** (expected runtime seconds)
Where: another terminal, in `$WT`
```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
```
Success looks like `Cutting is off in dev. No new cut starts, and a running one stops before its next article.` Within a
few seconds the first terminal prints its last `PASS` lines.

### 8 — Read the record

Put step 4's two versions in the first two lines. Leave `SELECT_TYPED` empty if there was no second one. The block
reads the audit log and the worker's log from the start of step 6, prints counts, and deletes both files.

**Operator command** (expected runtime seconds; read-only)
Where: the first terminal
```bash
SELECT="put-the-version-here"
SELECT_TYPED=""
cd "$WT"
LOGS="$(mktemp -d)"
SINCE="$(cat "$HOME/web-cut-journey-start-seconds")000"
aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name debate-dev-tub-audit --start-time "$SINCE" --filter-pattern '?"cut-requested" ?"cut-finished"' --output json > "$LOGS/audit.json" && aws logs filter-log-events --profile debate-admin --region us-east-1 --no-cli-pager --log-group-name debate-dev-tub-cut --start-time "$SINCE" --filter-pattern '"cut job"' --output json > "$LOGS/worker.json" && uv run python scripts/web_cut_dev_journey.py record "$LOGS/audit.json" "$LOGS/worker.json" --card-select "$SELECT" --card-select-typed="$SELECT_TYPED"
rm -rf "$LOGS"
```
Success looks like a table with one row for each cut, then the version, the average beside ADR-0021's $0.10, the articles
tried, the articles refused to the worker's address, and the other reasons an article gave no text, by their codes. Paste
all of it to the PM: it holds no sentence, link, name or id. It goes in [the record](../data/web-cutting-dev-journey.md),
which also says where each number comes from.

`not known` under *Refused to the worker's address* means that the worker wrote no reason for those articles. One from before
the second part of `v1-e42-t05` writes none. Step 4 should have stopped the run then, so tell the PM.

`STOP: a cut has no finished record yet` means the logs are a minute behind: paste the block again.

### 9 — Take the grant back

**Operator command** (expected runtime seconds)
Where: the first terminal
```bash
cd "$WT"
if [ -z "$JOURNEY_STUDENT" ]; then echo "STOP: no account name is set in this terminal"; else uv run debate-research tub users cutting "$JOURNEY_STUDENT" off --env dev; fi
```
Success looks like `Took cutting back from <the name>.`

### 10 — Remove the account

After step 8, and after you have looked at anything you want to see on the coach's page: this erases the student's cuts
from there too.

**Operator command** (expected runtime ~1 min)
Where: the first terminal, not on a Wednesday
```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; elif [ -z "$JOURNEY_STUDENT" ]; then echo "STOP: no account name is set in this terminal"; else uv run debate-research tub users remove "$JOURNEY_STUDENT" --env dev && rm -f "$HOME/web-cut-journey-start-seconds"; fi
```
Success looks like `Removed <the name>. Its cuts, counts, requests and reviews are deleted. Any open session ends within five minutes.` If it says that
a cut may still be running, run the command it prints, when it says. Then remove the entry from your authenticator app.

If the terminal was closed, set `JOURNEY_STUDENT` again from your paper, and paste step 1's first two lines again.

## Measuring the pilot from the app log (`v1-e39-t10`)

The function's app log, `debate-<env>-tub-app`, holds two lines that the measurements ADR-0019 (c) 6
and 7 ask for come from, and nothing about who searched or for what
([What a refusal looks like in the app log](#what-a-refusal-looks-like-in-the-app-log)):

* `INFO debate_core.application.search_index_holder: search index <id> loaded in <s> s: <n> bytes from a <m>-byte object; <t> bytes in its directory`,
  once each time an environment fetches an index: the cold start's index load, the SQLite file's
  bytes, the compressed object's bytes, and what the holder has on `/tmp` at that moment. At a replacement
  that moment is before the old file is deleted, so `<t>` is the peak: both files. For an index of
  format 5 it is the search half's load, and its bytes are the search half's.
* `INFO debate_core.application.search_index_holder: search index <id> card half loaded in <s> s: <n> bytes from a <m>-byte object; <t> bytes in its directory`,
  since format 5 (`v1-e39-t35`): once each time an environment fetches a card half, at its first card
  page, copy or download. It is not an index load, and the query below leaves it out.
* `INFO debate_core.application.search_index_holder: search answered in <n> ms`, once each search,
  the index already loaded.

The queries below are CloudWatch Logs Insights queries, read-only, in the console (CloudWatch, Logs
Insights, log group `debate-dev-tub-app` or `debate-prod-tub-app`, a time range that covers the use).

**Query time, p50 and p95:**

```text
fields @timestamp, @message
| filter @message like /search answered in/
| parse @message "search answered in * ms" as ms
| stats count() as searches, pct(ms, 50) as p50_ms, pct(ms, 95) as p95_ms, max(ms) as max_ms
```

**The cold-start index load, and `/tmp` at each load:**

```text
fields @timestamp, @logStream, @message
| filter @message like /search index [0-9a-f]+ loaded in/
| parse @message "search index * loaded in * s: * bytes from a *-byte object; * bytes in its directory" as index_id, seconds, sqlite_bytes, gzip_bytes, directory_bytes
| sort @timestamp asc
```

A line whose `directory_bytes` equals its `sqlite_bytes` is a cold start's load into an empty
directory; one whose `directory_bytes` is larger is a replacement, and its `directory_bytes` is the
peak `/tmp` use across that replacement. The cold start as a whole, the runtime's own start included,
is in the `REPORT` lines' `Init Duration`, as in step 8:

```text
fields @timestamp, @message
| filter @message like /Init Duration/
| parse @message "Init Duration: * ms" as init_ms
| stats count() as cold_starts, pct(init_ms, 50) as p50_init_ms, max(init_ms) as max_init_ms
```

Record each as [docs/data/evidence-search-pilot.md](../data/evidence-search-pilot.md) asks: dev after
the journey, and prod after the beta's first week.

### The first search after a cold start (`v1-e39-t32`)

What a student waits for on the first search an environment answers, measured on the function
itself. The wait is the server's: a Chromebook waits for one HTML response, as any device does
(ADR-0019 (c) 8). It has two cases:

* **(i) the first search after sign-in.** The environment has already started on the sign-in or the
  empty search page, so the search waits for the index load, the query and the render: its
  request's `Duration` in the `REPORT` line.
* **(ii) a search that is a new environment's first request.** That is the classroom's case: students
  searching at the same moment make Lambda start new environments. The search also waits for the
  cold start, the same `REPORT` line's `Init Duration`, and the 8 s include it (the PM's ruling of
  2026-12-19, `v1-e39-t33`).

Since `v1-e39-t32` the holder writes a second line after each load,
`search index <id> load parts: manifest <n> ms, reading the object <n> ms, unzstd <n> ms, object sha256 <n> ms, file writes <n> ms, open <n> ms; the object arrived at <r> MB/s`.
It says `gunzip` in place of `unzstd` for an index of format 3 or earlier, and a function image from
before `v1-e39-t33` also times `file sha256`, the hash of the SQLite file. *Reading the object* is the wait for the bucket's chunks; the rest is the function's own work. **Since
`v1-e39-t44` the hash and the writes run beside the rest, so the parts no longer add up to the load**, and
the line ends with the speed the object arrived at, its bytes over the time from asking for it to its last
chunk. A line from an older image has no speed, and its parts do add up; the script reads both. An image
built before `v1-e39-t32` writes no parts line; the round still measures the wait.

`scripts/first_search_wait.py` reads one round's events from a file, pairs each environment's first
load with its own `REPORT` line, and prints, per environment, the case, the cold start, the load and
its parts, the speed the object arrived at against the one ruled for the function's memory, the query,
and the first search against (c) 7's 8 s, with its cold start in case (ii),
then the load per GB of SQLite and both projected to 1,700,000,000 bytes (the weekly warning until
`v1-e39-t35`, kept so rounds compare), then the size of that SQLite file at which the wait reaches 8 s
(`8 s reached at about <n> GB of this SQLite file`). For an index of format 5 the file is the search
half, the one a first search waits for; the card half's `card half loaded in` line is not a load. It prints figures and the index id, never
a log line, a stream or a request id, and makes no AWS call. It exits 0 when it measured a first
search or another page's first load, 1 when the round was warm or unfinished, and 2 when the file
is not one read's events.

A round is two blocks, with the searches between them. It needs an environment with no index yet:
start it right after a deploy (Step 8's own health check starts the environment that serves sign-in),
or when nobody has used the pilot for at least an hour. A warm round says so, and is run again later.
Each round costs well under a cent: two environments' cold loads, about 56 GB-s of arm64 compute, in
the free tier, plus a few small bucket reads and one log read.

**Operator command** (expected runtime about a second)
Where: your Mac, anywhere
```bash
cd "${HOME}"; date -u +%s > "${HOME}/first-search-start-seconds"; echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
```
Success looks like a `start` line. Then, in Chrome:

1. Open the pilot (`https://tub.dev.wfbdebate.com/` on dev) in a new tab and sign in. Not a tab left
   on a card: a card's page needs the index too, so its load would be the first, and not a search's.
2. Open a second tab on its `/search` page.
3. Open DevTools' Network panel in tab 1, and search `nuclear war` there.
4. Within three seconds, while tab 1 is still waiting, search `climate change` in tab 2. An
   environment answers one request at a time, so tab 2's search starts a new one (case (ii)).
5. When both result pages are shown, note tab 1's search request's *Waiting for server response* and
   its total, from the request's Timing tab.

**Operator command** (expected runtime a few seconds; read-only)
Where: `$WT`, a checkout that holds `scripts/first_search_wait.py`
```bash
cd "$WT"; S="$(cat "${HOME}/first-search-start-seconds")"; J="$(mktemp)"; aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app --start-time "$((S * 1000))" --output json > "${J}" && uv run scripts/first_search_wait.py "${J}"; echo "exit $?"; rm -f "${J}"
```
Success looks like `exit 0`, two `Environment` sections, one `(case i)` and one `(case ii)`, and
`First searches measured: 2`. A heading that says `the first page to need the index was not a search`,
and `and 1 first page that was not a search` in the last line, mean a card's page loaded that
environment's index (round two's environment 1, 2026-12-17): its figures are a card page's wait, and
the round measured one search fewer. `exit 1` with `No first search in this window` means the round was warm:
wait an hour without using the pilot, then run both blocks again. On prod, read
`debate-prod-tub-app` with a profile that reads the prod account's logs.

Record each environment's lines, with the date, the image's digest and tab 1's DevTools figures, in
[the first-search table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start). They
hold no card, school or team.

**What a round should show since `v1-e39-t44`**, at 4,096 MB. The middle column is an estimate from
2027-01-01, for a search half of 575 MB (a 393 MB object); a larger index takes longer in proportion.

| Figure | Expected | Take it to the PM when |
|---|---|---|
| The load | about 2.7 s | |
| The object's speed | about 150 MB/s | `UNDER the 130 MB/s ruled` is printed |
| Case (ii), with the cold start | about 5.0 s | It is over 6.0 s in dev's first round, or over 8 s in any |
| `8 s reached at about` | about 1.2 GB | It is a size the index reaches before June 20, 2027, at the last four weeks' growth |

**When one misses**, read the parts line first:

* **The speed is under 130 MB/s and *reading the object* is the longest part.** The network is slower than
  AWS's line for this memory ([ADR-0019 (c) 8](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md#c-the-index-one-sqlite-fts5-file-fetched-at-cold-start)).
  Check that the function reads back 4,096 MB: at 2,048 MB, 80 to 100 MB/s is right. If it does, run one more
  round an hour later, and take both to the PM.
* **The speed is under 130 MB/s and *reading the object* is short.** The function was the slower one, so the
  speed isn't the network's. Take the parts line to the PM.
* **The speed is fine and the wait is over.** The time is in the cold start, or the index has grown: the
  `Init Duration` and the object's bytes say which. Take the round to the PM.

Nothing is broken meanwhile: a first search is slower, and every later one is as fast as before.

**The next step is 5,120 MB**, for an index that grows faster than about 23 MB a week of the search half. It
needs more than the 1,250 Mbps the account's quota `L-14320ECE` gave on 2027-01-01: about 1,516, so the
3,000 Mbps requested that day comes first. Check it with the block below. Then a task changes
`function_memory_mb` in `infrastructure/modules/evidence_search/main.tf`, its test, the module's README and
ADR-0019 (a) 1, and the operator applies it as `v1-e39-t44`'s report says for 4,096. The script already holds
5,120 MB's least speed, 160 MB/s. With the quota still at 1,250, 5,120 MB gives no more than 156 MB/s.

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws service-quotas get-service-quota --profile debate-admin --region us-east-1 --service-code lambda --quota-code L-14320ECE --query Quota.Value --output text
```
Success looks like `3000.0`. `1250.0` means the request is not granted yet.

## Promoting the pilot to prod

The prod work is spread over several tasks' operator follow-ups. This is the one list, in order,
written in by the PM on 2026-10-22. Each item names where its commands are; none is repeated here.
Tick each in `docs/data/evidence-search-pilot.md` as yes or no with its date, before the coach's
beta (`v1-e39-t10`). Agreement 11 applies to every block: a dry run or plan first, read, then the
real run, in a window with no leftover `DEBATE_*` override.

1. **Promote `dev` to `main`** as [branching and environments](../process/branching-and-environments.md)
   says, then set up or update the `main` worktree ([step 11b](#step-11--prod)).
2. **Prod's `owner.auto.tfvars`** holds the deployer and accounts lines, checked with
   [Before you start](#before-you-start)'s `grep -c -E` command, before any prod plan.
3. **Step 11, in full.** Prod's plan applies everything merged since the last prod apply. Besides the
   pilot itself that includes `v1-e39-t05`'s email-second-factor group and the accounts role's
   `AdminRemoveUserFromGroup`, `v1-e39-t02`'s listing grant on `reports/tub/search/`,
   `v1-e39-t07`'s removal grant, and `v1-e31-t16`'s tagging grants on `parsed/`. Read the plan as
   dev's was read on 2026-10-22: every resource named, nothing destroyed, no account assignment
   touched.
4. **`v1-e29-t08`'s prod plan**, as its report's operator follow-ups say, if step 3 did not already
   cover it.
5. **Prod's suppression list exists** in the prod bucket, by the check `v1-e39-t07`'s runbook
   section gives. If it does not, create it as that section says before anything is published.
6. **A second promotion of `dev` to `main`, carrying the installed parser.** Item 1's promotion
   (#810, `main` at `3f827613`) carries `2026.10.27-docx-7`, and dev's parsed store and index move to
   `2026.11.03-docx-9` with Wednesday 2026-11-11's run. Download works only when prod's function and
   prod's index are at the same parser version, so prod's function is deployed from a `main` that
   carries the parser of the parsed store item 7 publishes (the PM's ruling of 2026-11-06,
   `v1-e40-t16`). Promote as item 1 does, after dev's run at the new version has recorded. Prod has
   no accounts yet, so nothing is gained by publishing before it with Download off.
7. **Prod's parsed store is current**: `2026.11.03-docx-9` for `hsld26`, `hspolicy26`, `hspf26` and
   `openev`. It is published by
   [the cutover runbook's "Until the promotion"](caselist-cutover.md#until-the-promotion-prod-is-published-by-hand)
   (`v1-e40-t16`), from a working copy restored from the dev bucket after dev's first weekly run at
   that version. It is dev's directory as restored, sent with `caselist parse --publish-only` and
   never parsed on the Mac. Each store's occurrence digest equals dev's index's, by that section's
   step 4. Not from the Mac's dev data directory, which since the cutover no longer holds the weeks
   the cloud ran (PM ruling 2026-11-01, `v1-e39-t10` Q3). A restore brings back the installed build's
   parser version alone, so this waits until dev's bucket holds it for every weekly caselist: that
   section's checks say `PARSED STORE AND INDEX: go on`. Prod never holds `docx-7`. A refusal from
   prod's suppression list is a stop for the PM, never a rebuild in the copy.
8. **Prod's first index**, built by `tub index build` from that same restored copy in the same session,
   and checked against dev's current manifest (that section's step 4: each store's
   `occurrences_sha256` and counts, the suppression list's sha256). It is published straight after
   prod's function is deployed from item 6's `main`, by [step 11e](#step-11--prod), and its
   `current.json` is read back (that section's step 7). The copy is deleted afterwards (data-use
   policy 1.18).
9. **`v1-e39-t07`'s prod removal exercise**, with a synthetic source, from a build carrying
   `v1-e30-t33`: no aggregate is rebuilt afterwards. The check is the removal runbook's
   [P1b](caselist-removal.md#p1b--right-after-done-the-aggregates-were-rewritten-and-nothing-is-rebuilt),
   with prod's names: the `DONE` line's count of rewritten aggregates equals the plan's, and each
   rewritten table names the file in no row.
10. **Retire the superseded parsed directories in prod** (`2026.09.20-docx-1`, `2026.10.10-docx-2`,
   `2026.10.12-docx-3`, `2026.10.18-docx-5` and `2026.10.20-docx-6`) by
   [the retention runbook](parsed-store-retention.md)'s step 3, judged by a build at
   `2026.11.03-docx-9`, and record the counts in `docs/data/parsed-card-store.md`. **After item 7**: a
   directory is superseded only when the bucket holds the installed build's version for that
   caselist, so before item 7 every directory reads `not yet superseded` (prod's dry run of
   2026-11-03, on `docx-7`, with `docx-6` the newest there). These are the five versions, 20
   directories, of that dry run.
11. **Step 12**, the request to school IT, with prod's hostnames only. **Done 2026-12-26:** the coach
    says that school IT has already unblocked the tub, so nothing is sent unless prod's sign-in page is
    blocked on a school Chromebook in the beta.
12. **The coach creates the beta's prod accounts.** `v1-e39-t38` replaced prod's cookie keys on 2026-12-25,
    which this waited for ([the section](#replacing-the-cookie-keys-and-keeping-them-out-of-terraform-state-v1-e39-t38)).
    The coach's own prod account was made on 2026-12-25, before that; no tester's is. The two debaters
    who used dev on 2026-10-22 get new prod accounts; dev accounts are never carried over.
13. **Ask AWS for a higher Lambda bandwidth quota** for the prod function, as ADR-0019 (c) 7's
    revisit trigger says, before the gzipped index reaches 400,000,000 bytes (about 5 s of cold
    start at the 625 Mbps cap). On 2026-10-22 it was 314,054,035 bytes and growing about 11.6% a
    week, so about three weeks out. AWS takes time to answer, so the request goes in at the
    promotion. Added by the PM, 2026-10-22, from `v1-e39-t14`'s storage working. **Requested
    2026-10-31**, ahead of the promotion (PM ruling): quota `L-14320ECE`, "Network bandwidth per
    execution environment", 625 → 1,250 Mbps, one request for the one account that holds dev and
    prod; AWS opened a support case for it. The gzip object was 318,115,067 bytes that day. Check
    it with `aws service-quotas get-requested-service-quota-change --request-id <id>`, the id in
    `v1-e39-t10`'s report, and tick this item when it reads `APPROVED`. **Granted 2026-11-04**, so
    400,000,000 bytes is no longer the trigger: at 1,250 Mbps the same 5 s is about 800,000,000 bytes,
    where the weekly run now warns, and the concern past it is how long the first search waits
    (ADR-0019 (c) 7 and 8, `v1-e39-t36`). *(Note 2027-01-01, `v1-e39-t44`.)* The quota is a cap: at
    2,048 MB of memory the function's own share is 625 Mbps, whatever the quota. 3,000 Mbps was requested
    that day, for [5,120 MB](#the-first-search-after-a-cold-start-v1-e39-t32) if it is needed.
14. *(PM note 2026-11-13.)* This item may follow the start of the coach's beta: the beta searches an
    index published once by hand (items 7 and 8), and the weekly run's move is the largest single
    piece of the promotion. It is done before Wednesday 2026-11-25's run, never on a Wednesday, and
    before the student pilot starts.
    **The weekly run's home moves to prod**, by
    [the cutover runbook's "At the pilot's promotion"](caselist-cutover.md#at-the-pilots-promotion-the-runs-home-moves-to-prod),
    once prod's run is applied and prod's lock is seeded. Dev's lock is then held for good by
    `DEBATE_ENV=dev debate-research caselist move-run-home --execute` (`v1-e40-t11`), after its dry run
    (the same command without `--execute`) shows dev's lock `free` and the `moved` holder it would
    write. Its success line reads `"applied": true` with `"home_environment": "prod"`, `"state":
    "held"` and `"kind": "moved"`, and a dev command is refused afterwards with `RUN_HOME_MOVED`, "the
    weekly run now runs from prod". A move made by mistake is undone only by `caselist move-run-home
    --release` and then `--release --execute`, and only after the coach confirms, with prod's schedule
    off ([undoing the move](caselist-cutover.md#undoing-the-move-the-release-only-after-the-coach-confirms)).

## The coach's beta (`v1-e39-t10`)

On prod, after every item of [Promoting the pilot to prod](#promoting-the-pilot-to-prod) is ticked in
[docs/data/evidence-search-pilot.md](../data/evidence-search-pilot.md), `v1-e39-t07`'s prod removal
exercise (item 9) and prod's suppression list (item 5) among them. Not before: the beta is the
first time anyone but the maintainer uses prod. **Since 2026-12-26 the coach's own check comes first,** in the
coach's prod account: rows 6 to 16. The seven debaters' accounts (item 12) follow it, once the landscape report is
ready on prod, and rows 1 to 4 are answered as each signs in. The two debaters who used dev on 2026-10-22 get
new prod accounts, never their dev ones.

The record is counts and yes or no, never a name, a username, a screenshot with a name in it, or a
quotation with an identity (data-use policy, E39 gate items 8 and 9). The coach keeps the screenshots;
the record says what they show. Each item below is one row of the beta's table in
`docs/data/evidence-search-pilot.md`.

**Each tester's first sign-in**, on their own device, with a screenshot of each managed-login page
(`v1-e39-t05`'s open finding):

1. Which second factors managed login offered: the authenticator app, the emailed code, or both.
2. Which one the tester chose.
3. Whether the pilot's own authenticator page (`/account/authenticator`) then appeared.
4. Whether the tester reached the search page signed in, without help.

**On a real Chromebook** (moved here from `v1-e39-t06`, which had no Chromebook on 2026-10-21). Row 5 needs the
school's network, so during a break it waits for the first school day. **None of this holds up an account or a
cut** (the coach's decision, 2026-12-28): the coach has no school Chromebook, so the check on one is made at the
first debater's own sign-in there:

5. Sign in, on the school's network. No record says that prod's
   addresses were opened on a school Chromebook before. If the page is blocked or has no styles, send [step 12](#step-12--the-web-filter-request-to-school-it)'s request.
6. Search for words in a tag, an author or a card's text; filter by event, caselist and side.
7. The result count above the results (`v1-e39-t11`).
8. Open a card. Its provenance line is on the card page.
9. *Back to results* returns to the same results (`v1-e39-t11`).
10. *Open on openCaselist* opens the team's page in a new tab (`v1-e39-t11`).
11. *Search by passage*: paste a sentence from a card, and that card is among the results (`v1-e39-t13`).
12. *Copy card*, then paste into Google Docs: bold, underline, highlighting and sizes kept.
13. The pasted card carries no provenance line (data-use policy 1.11).
14. *Download .docx* opens in Google Docs, and a cart of several cards downloads as one file
    (`v1-e39-t08`, closed; the operator confirmed both in Word with Verbatim and in Google Docs on
    2026-10-31).

**Once, on any computer with Word:**

15. *Copy card*, then paste into Word: formatting kept, yes or no.
16. A downloaded card opens in Word with Verbatim.

**Then the app log**, by the operator, from [Measuring the pilot from the app log](#measuring-the-pilot-from-the-app-log-v1-e39-t10)
for `debate-prod-tub-app` over the beta's days: the query time's p50 and p95, the cold-start index
loads, and the peak `/tmp` use across an index replacement if a weekly publish to prod fell inside the
beta. And the refusal lines' query from
[What a refusal looks like in the app log](#what-a-refusal-looks-like-in-the-app-log), which should
print nothing.

**What ends the beta.** Rows 6 to 16 answered, the problems found either fixed and deployed or written
down as accepted by the coach, the seven debaters' accounts made with rows 1 to 4 answered for each,
and the PM's go. No search-only week follows (the coach, 2026-12-26). Cutting is granted under
`v1-e42-t06`, whose own conditions hold, and the debaters' first week is recorded there and in the same
document.

## The managed login's asset hosts

Measured on dev in step 10. Each host here goes on the school IT request in step 12 under its prod
name.

| Host seen on dev | What it served | Prod name for the IT request |
|---|---|---|
| `auth.tub.dev.wfbdebate.com` | The login pages (document) and their own requests (fetch) | `auth.tub.wfbdebate.com` |
| `dnh6qh3zeqkj3.cloudfront.net` | The managed login's scripts and stylesheets | The same host, confirmed on prod's login page first (step 12) |
| `d14wtojjlkahd9.cloudfront.net` | A stylesheet, the login theme | The same host, confirmed on prod's login page first (step 12) |
| `d2gc27jy00o0yk.cloudfront.net` | Images, loaded by the login page's scripts | The same host, confirmed on prod's login page first (step 12) |
| `tub.dev.wfbdebate.com` | The callback page the sign-in returns to | `tub.wfbdebate.com` |

Measured 2026-10-19 over a first sign-in (password change and authenticator setup) and an ordinary
one. The capture also held `ogs.google.com`, `www.gstatic.com`, `fonts.gstatic.com`,
`ssl.gstatic.com`, `lh3.googleusercontent.com`, `play.google.com` and `accounts.google.com`. Every
one of them traced back to `ogs.google.com`, the account widget of Chrome's new-tab page, so none is
the login's, and none goes on the request.

## What the function fetches, and when

ADR-0019 (c) 3 and 5, as `v1-e39-t06` and `v1-e39-t07` built them. The function holds no index in
its image. It reads four things, five since index format 5, from its own environment's evidence bucket, with `s3:GetObject` and
nothing else, and only when a request needs them:

| What | Key | When it is read | What an unchanged read costs |
|---|---|---|---|
| The suppression list | `manifests/_suppression/suppression-list.jsonl` | Before the pointer, at most five minutes apart | A conditional GET answered `304`, no body |
| The pointer | `reports/tub/search/current.json` | Right after the list, in the same pass | A conditional GET answered `304`, no body |
| The manifest | `reports/tub/search/<index id>/manifest.json` | When the pointer names an index this environment has not loaded | — |
| The index | `reports/tub/search/<index id>/search-index.sqlite.zst` (`.gz` before format 4); the search half since format 5 | Right after its manifest, streamed through `sha256` and the decompressor into `/tmp/tub-index` | — |
| The card half (format 5) | `reports/tub/search/<index id>/search-index-cards.sqlite.zst` | At the first card page, copy or download on an environment, the same way (`v1-e39-t35`) | — |

- **Who waits.** Only a request that searches or shows a card: a results page, a card page, a copy
  and, from `v1-e39-t08`, a download. Sign-in, the callback, `/healthz`, the account page and the
  empty search page never read anything from the bucket, so a cold environment answers them at once.
- **Five minutes.** The first such request in a new environment reads the list, then the pointer,
  then fetches the index. After that, the first such request five minutes or more after the last
  check reads the list and the pointer again before it is answered. An environment Lambda froze for
  an hour does the same on its first request after thawing, so it never answers from a list or a
  pointer older than five minutes. A removal is therefore hidden within five minutes, and a weekly
  publish is picked up within five minutes, by each environment on its next request.
- **A new pointer.** The environment fetches the new index to a new file, checks both digests and
  the size against the manifest, swaps to it and deletes the old file once no request is reading it.
  That is one cold-start-length wait, once per environment per publish.
- **What the list does.** Every request that searches or shows a card hides each occurrence the
  list stops, by its source's sha256 or its disclosure digest. A card whose representative occurrence
  is stopped answers as not found until the next build chooses another; any other stopped occurrence
  leaves the card without its provenance line, with its file count recounted (and its team count
  dropped when the survivors cannot say which teams are left). A path hold is not read by the
  function: a removal that only holds a path is followed by a rebuild and publish straight away
  ([removal runbook, the student search pilot](caselist-removal.md#the-student-search-pilot-e39)).

**The list must exist before anyone searches.** The function may not list the bucket, so S3 answers
its read of a key that does not exist with `AccessDenied`, the same as a failure. The function then
refuses every search and card page, as it must for a list it cannot read. An environment that has
had a removal has the list; dev has had one since `RM-2026-90`. Check before the first deploy to an
environment, and before the pilot opens there:

**Operator command** (expected runtime seconds)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
for env in dev prod; do
  BUCKET=$(terraform -chdir="infrastructure/envs/$env" output -raw evidence_bucket_name)
  aws s3api head-object --bucket "$BUCKET" --key manifests/_suppression/suppression-list.jsonl \
    --query '[ContentLength,ServerSideEncryption]' --output text \
    || echo "NO LIST in $env: create it below before the pilot opens there"
done
unset AWS_PROFILE
```
Success looks like a size and `aws:kms` for each environment.

If an environment has no list, create it empty under the takedown profile, which is the one
credential that may write there, encrypted with the bucket's key as its policy requires. An empty
list stops nothing and every reader accepts it; the first removal appends to it.

**Operator command** (expected runtime seconds; changes the bucket)
Where: `$WT`. Set `ENV` to the environment the check named.
```bash
cd "$WT"
ENV=prod
BUCKET=$(AWS_PROFILE=debate-admin terraform -chdir="infrastructure/envs/$ENV" output -raw evidence_bucket_name)
KEY_ARN=$(AWS_PROFILE=debate-admin terraform -chdir="infrastructure/envs/$ENV" output -raw evidence_kms_key_arn)
aws sso login --profile "debate-$ENV-evidence-removal"
EMPTY=$(mktemp)
aws s3api put-object --profile "debate-$ENV-evidence-removal" --bucket "$BUCKET" \
  --key manifests/_suppression/suppression-list.jsonl --body "$EMPTY" \
  --server-side-encryption aws:kms --ssekms-key-id "$KEY_ARN" --if-none-match '*'
rm "$EMPTY"
```
Success looks like an `ETag` and `"ServerSideEncryption": "aws:kms"`. The body is an empty temporary
file because the AWS CLI takes only a regular file there: `/dev/null` is refused with `Blob values
must be a path to a file` before anything is sent (prod, 2026-11-03). Prod's list was created this way
on 2026-11-03: 0 bytes, `aws:kms` with prod's key, written by the takedown role. `--if-none-match '*'` makes
S3 refuse the write with `PreconditionFailed` if a list appeared in the meantime, so an existing
list is never replaced.

## What an identical rebuild records beside the manifest

`v1-e39-t19`. An index id is the start of its SQLite file's sha256, so a weekly run that rebuilds
under a longer suppression list, whose new entries stop nothing in the corpus, gets the same index
id. The stage does not publish it again: `current.json` already names it, and no object of the index
is uploaded twice. The published `manifest.json` therefore goes on naming the list the index was
first built from. The cutover's comparison found exactly that: a manifest recording five entries
after `RM-2026-90` had made six.

So when `current.json` already names the index a run built or kept, and that run read other digests
than the manifest records (the suppression list's, or a store's occurrence rows), the stage writes
one more object beside the manifest:

| Key | What it holds |
|---|---|
| `reports/tub/search/<index id>/checked-against.json` | What that run's rebuild read: the parser version, each store's version directory and occurrence digest, the suppression list's entries, path holds and sha256, and the counts. And `manifest_sha256`, the digest `current.json` names the manifest with |

- **Which list an index was checked against** is the record's when there is one whose
  `manifest_sha256` is the digest `current.json` names, and the manifest's otherwise. A record
  naming another digest is left over from before the same index was published again, and says
  nothing about the manifest there now.
- **When it is written.** Only when what the run read differs from what the manifest, or the
  record already there, says. A run under the same list writes nothing. It is written through the
  same bucket client as the index, so in bucket mode under the run's lock: a run that lost its
  lease writes no record, and its index stage fails with the reason.
- **Who reads it.** `caselist restore-run-state` brings it back beside the restored manifest, and
  `ops/caselist_run/compare_cloud_run.py` reads it there, so a comparison of an identical rebuild
  under a longer list agrees. The function never reads it: it reads the three keys `current.json`
  names. `tub index prune` keeps it with the current index's directory, and deletes it with a
  superseded one, like the index's other files. It holds counts, digests, slugs and versions, and
  no card, path, school or team code.

To read it by hand, for a removal's audit or a comparison:

**Operator command** (expected runtime seconds; reads only)
Where: `$WT`. Set `ENV` to the environment to read.
```bash
cd "$WT"
ENV=dev
BUCKET=$(AWS_PROFILE=debate-admin terraform -chdir="infrastructure/envs/$ENV" output -raw evidence_bucket_name)
aws s3 cp "s3://${BUCKET}/reports/tub/search/current.json" - --profile "debate-$ENV-evidence" > /tmp/tub-current.json
INDEX_ID=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["index_id"])' /tmp/tub-current.json)
aws s3 cp "s3://${BUCKET}/reports/tub/search/${INDEX_ID}/checked-against.json" - --profile "debate-$ENV-evidence" \
  || echo "no record beside ${INDEX_ID}'s manifest: the manifest says what it was checked against"
python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["manifest_sha256"])' /tmp/tub-current.json
rm /tmp/tub-current.json
```
Success looks like the record's JSON, then a sha256. The record applies when its `manifest_sha256`
is that last line, and its `suppression.entries` is then the list the published index was last
checked against. Without a record, `aws s3 cp` prints a `404` and the line after it.

## When the record means nothing is rebuilt or published again

`v1-e39-t25`. The record above stops two things from redoing work it already describes.

**The weekly stage skips the rebuild.** A bucket-mode run starts from an empty working copy, into
which `caselist restore-run-state` brings back the published `manifest.json` and, when it stands
beside that manifest, `checked-against.json`. The restored manifest names the list the index was first
built from, so on its own it differs from the bucket's list and the stage would rebuild the same index
every week, minutes of the run, only to find it identical and not publish it. Now the stage compares
the sources with the record as well. It skips the rebuild when the record's stores (each version
directory and occurrence digest), suppression list sha256 and parser version are what the stage would
build from, and the restored manifest's fingerprint version, format version and provenance limit are
this build's. The stage's row then reads:

| Stage row | What happened | What to do |
|---|---|---|
| `skipped`, `unchanged since <id>, which checked-against.json beside its restored manifest says was checked against these sources, so it is not rebuilt` … `which current.json names: nothing to build or publish` | Nothing changed since the record was written. Nothing was built, and nothing was written to the bucket, not even the lock. | Nothing. |

Any difference rebuilds, as before: a store with new rows, a longer list (the rebuild then writes the
record again), or another parser. A record naming another manifest's digest is not read here either:
the stage checks `manifest_sha256` against the restored manifest's own bytes, and rebuilds. The stage's
`--json` keys are unchanged; the reason says it.

**`tub index publish --newest` on the index `current.json` already names** uploads nothing of the
index again and never moves the pointer, so no environment's function downloads an unchanged index
again. It runs the same checks as any publish first (versions, and the compressed object against the
manifest, so a restored directory without its files is refused as before). Then:

- **What this build of it read differs from what the index is recorded as checked against** (a
  rebuild on this Mac under a longer list that stopped nothing): it writes `checked-against.json`
  and nothing else. The table is titled `Search index <id> already current: what it was checked
  against recorded`; the `--json` result's `written` is the record's key alone, `pointer` is
  `current.json` as it still is, and one key a publish's result does not have, `recorded`, holds
  the record and what it replaced.
- **It is what the index is already recorded as checked against**: it is refused with
  `SEARCH_INDEX_ALREADY_CURRENT` and writes nothing. That is the end; there is nothing to publish.

On any other index `--newest` publishes as it always has. `--index <directory>` publishes the
directory it names whole even when `current.json` already names it, as before. Both write through
the run's lock in bucket mode,
as `v1-e39-t19`'s record does: a run that lost its lease writes no record, and `tub index publish`
fails with `RUN_LOCK_LOST`.

**Older builds.** Neither change adds an object or a field: the record is `v1-e39-t19`'s, unchanged,
and the skip only reads. So `v1.1.0-dev.200`, installed on the Mac, reads a bucket this writes exactly
as it reads one `v1-e39-t19` wrote. Its own `tub index publish --newest` still republishes the current
index whole; that is the behaviour this replaces, and it is safe, only wasteful.

## Moving the index to format 2

`v1-e39-t13` changed the index's format from 1 to 2: its words are stemmed, so `grow` finds
`growing`, and search by passage needs it ([the index's data model](../data/search-index.md#the-schema-format-version-4)).
A function from `v1-e39-t13` on reads both formats; an older one reads format 1 only and refuses a
format 2 index. So the function goes first and the index second, in this order, once in dev after
the task merges and once in prod at its promotion. Agreement 11 applies to every block: a dry run or
a comparison first, read, then the real run, in a window with no leftover `DEBATE_*` override.

**1. Deploy dev's function**, from `$WT` on `dev` after the merge, with its environment synced
([Before you start](#before-you-start)). First the rehearsal, which builds the image and calls no AWS:

**Operator command** (expected runtime ~3 min)
Where: `$WT`
```bash
cd "$WT"
git pull --ff-only
uv sync --all-packages
scripts/tub_deploy.sh dev --dry-run
```
Success looks like the image built and the script stopping before the push. Then the deploy:

**Operator command** (expected runtime ~3 min; changes dev's function)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_deploy.sh dev
```
Success looks like [step 8](#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront)'s
`{"status":"ok"}` and `Deployed <sha> to dev`. Then sign in on dev and search for `zephyr`, or any
word: the results carry a count above zero and the line *Until the next weekly update of the
search, words are matched exactly as typed*. That line says the new function is serving the format
1 index; a count above zero says it is serving one at all.

**2. Build format 2 and compare it with the published index.** This builds every store the
published index holds, reads both manifests, and publishes nothing. A build of the whole dev store
took about 305 s on 2026-10-22.

**Operator command** (expected runtime ~6 min)
Where: `$WT`
```bash
cd "$WT"
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
echo "running pull: ${PULL:-none}"
echo "DEBATE_ overrides: ${OVERRIDES:-none}"
if [[ -n "$PULL" || -n "$OVERRIDES" ]]; then
  echo "STOP: the line above that is not none says why. Wait for the pull to finish, or open a new window."
else
  aws sso login --profile debate-dev-evidence
  BUCKET=$(python3 -c 'import tomllib; print(tomllib.load(open("config/profiles/dev.toml", "rb"))["storage"]["s3"]["bucket"])')
  FORMAT_TWO=$(mktemp -d)
  aws s3 cp "s3://${BUCKET}/reports/tub/search/current.json" "${FORMAT_TWO}/current.json" --profile debate-dev-evidence
  MANIFEST_KEY=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["manifest_key"])' "${FORMAT_TWO}/current.json")
  aws s3 cp "s3://${BUCKET}/${MANIFEST_KEY}" "${FORMAT_TWO}/current-manifest.json" --profile debate-dev-evidence
  STORES=$(python3 -c 'import json, sys; print(" ".join("--caselist " + one["caselist"] for one in json.load(open(sys.argv[1]))["stores"]))' "${FORMAT_TWO}/current-manifest.json")
  echo "building: ${STORES}"
  DEBATE_ENV=dev uv run debate-research --json tub index build ${=STORES} > "${FORMAT_TWO}/build.json"
  python3 - "${FORMAT_TWO}/current-manifest.json" "${FORMAT_TWO}/build.json" <<'EOF'
import json, sys
current = json.load(open(sys.argv[1]))
envelope = json.load(open(sys.argv[2]))
if not envelope.get("data"):
    print("STOP: the build failed:", (envelope.get("error") or {}).get("code"))
    raise SystemExit(1)
built = envelope["data"]["manifest"]
print("current index", current["index_id"], "format", current["format_version"], current["counts"]["documents"], "documents")
print("new index", built["index_id"], "format", built["format_version"], built["counts"]["documents"], "documents")
same_rows = {one["caselist"]: one["occurrences_sha256"] for one in current["stores"]} == {
    one["caselist"]: one["occurrences_sha256"] for one in built["stores"]
}
print("same stores and rows as the current index:", "yes" if same_rows else "no, the store changed since it was built")
before, after = current["counts"]["documents_by_store"], built["counts"]["documents_by_store"]
stop = built["format_version"] != 2
for store in sorted(set(before) | set(after)):
    was, now = before.get(store, 0), after.get(store, 0)
    print(f"{store}: {was:,} -> {now:,} documents")
    stop = stop or now == 0 or now < 0.9 * was or (same_rows and now != was)
print("STOP: not format 2, a store is empty or shrank, or the same rows gave other counts" if stop else "OK: format 2, every store kept")
print("INDEX_ID=" + built["index_id"])
EOF
fi
```
Success looks like `current index f29b81c276dd67c5 format 1` (or a later id), `new index <id>
format 2`, one line per store with the same number on both sides, and `OK: format 2, every store
kept`, then `INDEX_ID=<id>`. When the `same stores and rows` line says `yes`, the counts must be
equal: the format changes how words are matched and nothing else, and the block stops if they
differ. When it says `no`, a pull changed the store since the published index was built, and each
store may only have grown. **Stop, and take the output to the PM**, on a `STOP` line or a failed
build. Nothing has been published.

**3. Publish it, with no `--allow-shrink`.** Set `INDEX_ID` to the id the second block printed.

**Operator command** (expected runtime under a minute; changes dev's published index)
Where: `$WT`
```bash
cd "$WT"
INDEX_ID=put-the-id-from-the-block-above
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
echo "running pull: ${PULL:-none}"
echo "DEBATE_ overrides: ${OVERRIDES:-none}"
if [[ -n "$PULL" || -n "$OVERRIDES" ]]; then
  echo "STOP: the line above that is not none says why. Wait for the pull to finish, or open a new window."
else
  aws sso login --profile debate-dev-evidence
  DEBATE_ENV=dev uv run debate-research tub index publish --env dev --index "$HOME/.debate-research/dev/tub-index/${INDEX_ID}"
fi
```
Success looks like a table titled with `INDEX_ID`, whose last row is `reports/tub/search/current.json`,
and no `published past the shrink guard` line. **If it is refused** with `would shrink the published
search index`, stop and take the refusal to the PM: do not publish past the guard. Within five
minutes the function swaps to it: a search on dev no longer carries the *matched exactly as typed*
line, and *Search by passage* finds cards.

**4. Time three searches on dev**, from the function's `REPORT` lines. The function logs no query
text, so the lines are told apart by their order. Sign in on dev and search once for anything, so
the new index is fetched and the page's files are in the browser's cache. Then note the time:

**Operator command** (expected runtime seconds)
Where: the terminal you will read the lines from
```bash
START_MS=$(( $(date +%s) * 1000 ))
echo "$START_MS"
```
Then, about ten seconds apart, in this order: search `nuclear war`; tick *Search by passage* and
search `Nuclear war between great powers would cause human extinction`; untick it and search
`deter*`. Then read the lines:

**Operator command** (expected runtime seconds)
Where: the same terminal
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app \
  --start-time "$START_MS" --filter-pattern '"REPORT RequestId"' --query 'events[].message' --output text
```
Success looks like three `REPORT RequestId: ...` lines, each with a `Duration: <n> ms`: the plain
search, the passage and the prefix, in that order, each of whose pages showed a count above zero.
More than three lines means another request reached the function, such as a second tab: repeat from
the note of the time. Paste the three durations back to the PM; they go in the query-time table of
[the index's data model](../data/search-index.md#how-the-index-is-read).

**5. Reinstall the agent with this build before its next Wednesday run**, as
[Reinstalling the agent](caselist-scheduled-sync.md#reinstalling-the-agent) says. Until it is
reinstalled the agent runs a build that writes format 1: its weekly stage finds the format 2 index
is not one it would build, builds format 1 and publishes it, and dev's search is back to words
matched exactly as typed until format 2 is published again. Nothing breaks, because the function
reads both, but the move is undone.

**In prod** the order is the same, at the promotion: the prod function (step 11's deploy) before
prod's first format 2 index ([Promoting the pilot to prod](#promoting-the-pilot-to-prod), item 8).

## Moving the index to format 3

`v1-e39-t16` changed the index's format from 2 to 3: `occurrences` holds a camp file's OpenEv id
([the index's data model](../data/search-index.md#a-camp-files-openev-id-format-3)), kept for a later
per-file link. Since `v1-e39-t28` a camp card's page links to its camp's page on OpenEv from the camp
and year every format holds, not from the id
([the link](../data/search-index.md#the-camp-cards-link-to-openev)). A function from
`v1-e39-t16` on reads formats 1, 2 and 3; an older one reads 1 and 2 only and refuses a format 3
index with `its format version is not one this build reads, 1 or 2`. Since the cutover the weekly
cloud run builds and publishes dev's index, and the first run on an image carrying `v1-e39-t16`
builds format 3 even when no store changed, because an index of another format is not one it would
keep. So **dev's function is deployed with `v1-e39-t16` first, and only then the cloud run's image
that carries it**, in this order, once in dev after the task merges and once in prod at its
promotion. [A new image, later](caselist-cloud-run.md#a-new-image-later) checks the order before
every run image is applied.

**What the wrong order does.** A run image carrying `v1-e39-t16` applied before the function
publishes a format 3 index that the function refuses. An environment that already holds the
format 2 index goes on serving it, and logs the refusal; a new one has no index and answers every
search with *Search is not available right now*. Deploying the function (step 1 below) ends it
within five minutes. Nothing is rolled back and no index is rebuilt.

**1. Deploy dev's function**, from `$WT` on `dev` after the merge, with its environment synced
([Before you start](#before-you-start)). First the rehearsal, which builds the image and calls no AWS:

**Operator command** (expected runtime ~3 min)
Where: `$WT`
```bash
cd "$WT"
git pull --ff-only
uv sync --all-packages
scripts/tub_deploy.sh dev --dry-run
```
Success looks like the image built and the script stopping before the push. Then the deploy:

**Operator command** (expected runtime ~3 min; changes dev's function)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_deploy.sh dev
```
Success looks like `{"status":"ok"}` and `Deployed <sha> to dev`, where `<sha>` is a commit that
holds `v1-e39-t16`'s merge. Then sign in on dev and search for any word: the results carry a count
above zero, so the new function is serving the format 2 index. From a commit that also holds
`v1-e39-t28`'s merge, a camp card whose camp has an OpenEv word shows *Find on OpenEv* already, on
format 2: the link needs only the camp and year.

**2. The cloud run's image**, by [A new image, later](caselist-cloud-run.md#a-new-image-later), from a
dev pre-release that holds `v1-e39-t16`'s merge, never one before step 1. Its format check prints
`OK: ...` only once dev's function reads the format that image writes. The first Wednesday run on it
builds format 3, checks it against the shrink guard and publishes it; within five minutes dev's
function swaps to it. A build and publish by hand (`tub index build`, `tub index publish`) from a
checkout holding `v1-e39-t16` writes format 3 too, so it waits for step 1 as well.

**3. What to expect after the swap.** Every card is found as before, and camp cards link as they
did on format 2. **The address check is done** (the operator, 2026-10-31). The address `v1-e39-t16`
built from a stored id, `https://opencaselist.com/openev/<id>`, is OpenEv's page for a *year*: it
opened "Open Evidence Project" with the id as the year and an empty list. A camp's page,
`https://opencaselist.com/openev/<year>/<camp>`, lists each of the camp's files with its download,
and sends a reader who is not signed in to openCaselist's sign-in page. So `v1-e39-t28` links a camp
card to its camp's page, through the OpenEv word `camp_aliases.yaml` gives its camp, and with the
card's year ([the link](../data/search-index.md#the-camp-cards-link-to-openev)). **Camp cards link
from the day dev's function carries `v1-e39-t28`**, whatever the index's format. Only camps whose
word the operator has confirmed link: a camp with no word in the table shows no link. To give a camp
one, open its page signed in, and once it lists the camp's files add the word to the table's
`openev` section in a task.

**In prod** the order is the same, at the promotion: the prod function (step 11's deploy) before
prod's first format 3 index ([Promoting the pilot to prod](#promoting-the-pilot-to-prod), item 8),
and before the weekly run's home moves to prod with an image that builds one (item 14).

## Moving the index to format 4

`v1-e39-t33` changed the index's format from 3 to 4, to bring the first search after a cold start
under 8 s. The SQLite file is format 3's; the object it is published as is zstd and not gzip
([the measurement](../data/search-index.md#format-4-the-measurement-before-it)). A function from
`v1-e39-t33` on reads formats 1 to 4; an older one reads 1, 2 and 3 and refuses a format 4 index with
`its format version is not one this build reads, 1, 2 or 3`. The weekly cloud run's first run on an
image carrying `v1-e39-t33` builds and publishes format 4 even when no store changed. So **dev's
function is deployed with `v1-e39-t33` first, and only then the cloud run's image that carries it**,
then the same in prod. [A new image, later](caselist-cloud-run.md#a-new-image-later) checks the order
before every run image is applied.

**What the wrong order does.** The function refuses the format 4 index. An environment that already
holds an index goes on serving it; a new one answers every search with *Search is not available right
now*. Deploying the function (step 1) ends it within five minutes.

**1. Deploy dev's function**, with the two blocks of
[format 3's step 1](#moving-the-index-to-format-3): the rehearsal, then the deploy. Success looks like
`{"status":"ok"}` and `Deployed <sha> to dev`, where `<sha>` holds `v1-e39-t33`'s merge. Then sign in
and search for any word: the results carry a count above zero, so the new function serves the format 3
index, already with one hash fewer.

**2. The cloud run's image**, by [A new image, later](caselist-cloud-run.md#a-new-image-later), from a
dev pre-release that holds `v1-e39-t33`'s merge. Its format check prints `OK: the image writes index
format 4 ...` only once step 1 is done. The next Wednesday run builds format 4, checks it against the
shrink guard and publishes it, and dev's function swaps to it within five minutes. A build and publish
by hand from a checkout holding `v1-e39-t33` writes format 4 too, so it waits for step 1 as well.

**3. Measure the wait** with a round of
[the first search after a cold start](#the-first-search-after-a-cold-start-v1-e39-t32), an hour or
more after the run. `unzstd` in the parts line says the format 4 index was loaded. Case (ii)'s figure
*with the cold start* is the one judged against 8 s. Over it, take the lines to the PM: decompressing
on threads is what the ruling of 2026-12-19 keeps for that case.

**To go back**, the function is never the first step: one that reads format 3 at most refuses the
published index. Take it to the PM.

## Moving the index to format 5

`v1-e39-t35` changed the index's format from 4 to 5, to keep the first search after a cold start under
8 s through the season (ADR-0019 (c) 7). An index is now a pair under one index id, each half its own
zstd object: the *search half*, `search-index.sqlite.zst`, which a first search waits for, and the
*card half*, `search-index-cards.sqlite.zst`, which an environment's first card page, copy or download
fetches ([format 5 in the data model](../data/search-index.md#format-5-two-halves)). No search result
or card changes. A function from `v1-e39-t35` on reads formats 1 to 5; an older one reads 1 to 4 and
refuses a format 5 index with `its format version is not one this build reads, 1, 2, 3 or 4`. The
weekly cloud run's first run on an image carrying `v1-e39-t35` builds and publishes format 5 even when
no store changed. So **dev's function is deployed with `v1-e39-t35` first, and only then the cloud
run's image that carries it**, then the same in prod. [A new image, later](caselist-cloud-run.md#a-new-image-later)
checks the order before every run image is applied.

**What the wrong order does.** The function refuses the format 5 index. An environment that already
holds an index goes on serving it; a new one answers every search with *Search is not available right
now*. Deploying the function (step 1) ends it within five minutes.

Two things come before step 1, in this order.

**Before step 1: 10,240 MB of temporary storage** (the PM's order of 2026-12-21). Format 5's weekly
warning, 2,800,000,000 SQLite bytes, assumes a swap's two pairs and an earlier season's index fit in
10,240 MB of the function's ephemeral storage, which `v1-e39-t37` applies. So format 5's function is
deployed to dev only after `v1-e39-t37`'s dev apply, and to prod only after its prod apply. Check it:

**Operator command** (expected runtime seconds; read-only)
Where: your Mac, anywhere
```bash
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-dev-tub --query EphemeralStorage.Size --output text
```
Success looks like `10240`. `4096` means `v1-e39-t37` is not applied to dev yet: stop here until it is,
by [Raising the function's temporary storage to 10,240 MB](#raising-the-functions-temporary-storage-to-10240-mb-v1-e39-t37).
For prod, the same with `debate-prod-tub` and a profile that reads the prod account.

**Before step 1: format 4's round** (the PM's rulings Q3 and Q11 of 2026-12-21). Format 5's search half
is a larger object than it would be without row compression, with less work in it, so it is the faster
choice only while the bucket delivers more than about 108 MB/s to one environment. Format 4 is
measured on dev first: Wednesday 2026-12-23's run publishes it, and step 3 of
[Moving the index to format 4](#moving-the-index-to-format-4) measures its round.

**Why *reading the object* alone is not the bucket's speed.** The holder takes one chunk, then hashes,
decompresses and writes it before it asks for the next, and meanwhile the connection goes on receiving
into its buffer. So the next read often finds its bytes already there, and *reading the object* counts
only the waits the buffer did not cover. Round two of 2026-12-17 read 500,731,041 bytes with 765 to
1,006 ms of reading: 498 to 655 MB/s by that time alone, more than the 1,250 Mbps (156 MB/s) quota
allows. The object's bytes over the **whole load** are a lower bound instead: the whole object arrived
within the load, so the bucket delivered at least that fast. (An image from `v1-e39-t44` on downloads
otherwise, and its parts line ends with the speed itself.)

Read the round's case (ii) environment this way. The speed is the load line's object bytes ÷ the load's
seconds ÷ 1,000,000, in MB/s:

* **At or above 108 MB/s: go on**, whichever part is largest.
* **Below 108 MB/s, and *reading the object* is the largest part: stop.** Take the round to the PM before
  step 1: Q3 comes back before format 5 is published.
* **Below 108 MB/s, and another part is the largest:** go on only if *reading the object* is under a
  quarter of the load. Otherwise take the parts line to the PM before step 1.

For example, `v1-e39-t33`'s estimate for format 4 is 411,339,470 bytes in a 5.27 s load, 78 MB/s, with
*unzstd* the largest part at 2,900 ms and *reading the object* 700 ms, under a quarter of 5,270: go on.

**1. Deploy dev's function**, with the two blocks of
[format 3's step 1](#moving-the-index-to-format-3): the rehearsal, then the deploy. Success looks like
`{"status":"ok"}` and `Deployed <sha> to dev`, where `<sha>` holds `v1-e39-t35`'s merge. Then sign in,
search for any word and open one of its cards: the results carry a count above zero and the card page
shows the card, so the new function serves the format 4 index.

**2. The cloud run's image**, by [A new image, later](caselist-cloud-run.md#a-new-image-later), from a
dev pre-release that holds `v1-e39-t35`'s merge. Its format check prints `OK: the image writes index
format 5 ...` only once step 1 is done. The next Wednesday run builds format 5, checks it against the
shrink guard and publishes it: the search object, the card object, the manifest, then `current.json`.
Dev's function swaps to the pair within five minutes. The run record's `gzip_bytes` is the two
objects' bytes together. A build and publish by hand from a checkout holding `v1-e39-t35` writes
format 5 too, so it waits for step 1 as well.

**3. Measure the wait** with a round of
[the first search after a cold start](#the-first-search-after-a-cold-start-v1-e39-t32), an hour or
more after the run. The load line's SQLite bytes are the search half's, under half of format 4's file.
Case (ii)'s figure *with the cold start* is the one judged against 8 s, and its `8 s reached at about`
line is the size the round records (`v1-e39-t35`'s ac3). Then open one card on the same tab: the app
log gains one `card half loaded in` line for that environment, and the page shows the card. Over 8 s,
take the lines to the PM: threads, or more memory, are what the ruling of 2026-12-21 keeps for that
case (Q4).

**To go back**, the function is never the first step: one that reads format 4 at most refuses the
published index. Take it to the PM.

**The proof, again.** `scripts/search_index_format_five_proof.py` writes an index of format 1 to 4 as
format 5 and checks that the running reader gives every search, card and occurrence the same answer
from both: on dev's index of 2026-12-16, 798 searches, 81,944 cards and 678,171 occurrences (the PM's
ruling Q2 of 2026-12-21). It also prints each file's SQLite and zstd bytes and its decode time. It
reads no network and prints counts and sizes only, never a term, tag, cite or card. `INDEX` is a
decompressed index file of format 1 to 4 on your Mac, such as one under
`~/.debate-research/dev/tub-index/` built before `v1-e39-t35`, or a published object decompressed.
The work directory takes about twice the index's size.

**Operator command** (expected runtime about 5 to 15 minutes for dev's index of 2026-12-16)
Where: `$WT`, a checkout that holds `v1-e39-t35`
```bash
cd "$WT"
INDEX=put-the-index-file-here
WORK="$(mktemp -d)/proof"
uv run scripts/search_index_format_five_proof.py "$INDEX" "$WORK"; echo "exit $?"
rm -r "$(dirname "$WORK")"
```
Success looks like one JSON object whose `proof` has `"all_same": true`, and `searches_differ`,
`documents_differ` and `occurrences_differ` of 0, then `exit 0`. `exit 1` means an answer differed: stop, and send the JSON, which holds counts and sizes
only, to the PM. `exit 2` names the argument it refused.

**Once prod serves format 5**, the proof has done its work. The next pull request then deletes
`tests/scripts/test_search_index_format_five_proof.py` (the coach's approval of 2026-12-23), and with it the
script and this part of the runbook if nothing else uses them.

## Download .docx and the cart

`v1-e39-t08`. A card page's **Download .docx** and the cart's **Download cart** build one Verbatim
file with the E33 writer, inside the function, and send it as an attachment. The cart is a list of
card references kept in the browser tab (`sessionStorage`), never in the session cookie; the
function checks every reference again (the PM's ruling of 2026-10-22).

- **What it reads.** Each card's source, by its sha256, from the current objects under
  `raw/caselist/<slug>/` or, for a camp card, `raw/openev/<year>/`: the role's `raw/*` read. It reads
  nothing else, writes nothing to the bucket, and writes nothing to `/tmp`: the sources and the file
  stay in memory. The file carries no provenance line (data-use policy 1.11); its sidecar is built
  and dropped, and the `cards-downloaded` audit record names the cards.
- **Download is off** on every card page, with *Download is off until the search's next weekly
  update*, when the function's parser version is not the one the loaded index's manifest names. A
  card's place in its source is the paragraphs that parser found it in, so another parser could copy
  the wrong paragraphs. It happens after a deploy that changes the parser and before the next index is
  published: rebuild and publish the index with the deployed build (`tub index build` and `publish`,
  [search index guide](../guides/search-index.md)), and download comes back within five minutes.
- **Failing closed.** A card the suppression list stops when the download is asked for is refused
  and named, whatever page it was added from. A download whose audit record cannot be written is not
  sent (`503`, and the `cards-downloaded` line in the table below).

### The download's limits, and timing a download on dev

The writer parses each source it copies from, whole, and holds every source until the file is read
back, so a download costs time and memory per distinct source, in proportion to its main document
part (`word/document.xml`). Measured on 2026-10-22 on the operator's Mac (Apple M3 Pro, under other
load), with synthetic sources the size of the mean disclosed file (236 KB, 3.6 MB of document XML):

| Cart | Build time | File |
|---|---|---|
| 1 card | 0.70 s | 7.2 KB |
| 10 cards from 10 sources | 10.0 s | 41.5 KB |
| 30 cards from 30 sources | 29.1 s | 117.9 KB |
| 30 cards from 1 source | 2.5 s | 118.1 KB |
| 1 card from a camp-sized source (1,004 KB) | 4.5 s | |
| 8 cards from 8 sources at both byte limits (20.6 MB of document XML, 51.2 MB of files) | 3.7 s | |

CloudFront and the function both stop a request at 30 s, and the function has 4,096 MB (2,048 until `v1-e39-t44`), so a
download has three limits (the PM's ruling of 2026-10-22):

| Limit | Value | What it bounds |
|---|---|---|
| `TUB_DOWNLOAD_CARD_CAP` (setting) | 8 (1 to 30) | Cards in one download, so sources in one build |
| `TUB_DOWNLOAD_SOURCE_XML_BYTES` (setting) | 20,000,000 | The cart's `document.xml` bytes, summed as each fetched file's zip directory declares them, read without a parse |
| The fetch ceiling (constant) | 52,000,000 | Bytes of files held before the build: a file is held whole, whatever its XML |

**Real source sizes** (2026-10-22, the operator's dev store, read-only, aggregates only; the sources
the occurrences of index `f29b81c276dd67c5` name; 3.1 s, and 5.1 s for the p99 and the zip
directories):

| Caselist | Sources | File p50 | File p95 | File p99 | Largest file | `document.xml` p99 | Largest `document.xml` |
|---|---|---|---|---|---|---|---|
| hsld26 | 5,965 | 69,708 | 353,223 | 1,323,225 | 7,133,832 | 965,762 | 6,412,100 |
| hspf26 | 3,524 | 72,419 | 1,431,736 | 6,404,597 | 7,823,779 | 1,573,448 | 3,754,072 |
| hspolicy26 | 3,799 | 157,358 | 884,755 | 1,803,342 | 7,679,194 | 2,016,564 | 6,583,540 |
| openev | 102 | 204,500 | 2,238,723 | 4,820,010 | 6,854,554 | 7,721,413 | 10,576,664 |

So no real source is refused on its own: its `document.xml` is at most 10,576,664 bytes, under the
20,000,000 budget, and its file at most 7,823,779 bytes, under the 52,000,000 ceiling, which also
holds eight files of the largest p99 (6,404,597). A file budget of 2,000,000 bytes, as first set, would
have refused 4.72% of hspf26's documents and 23.01% of openev's: big files are big for images and
other parts, and the ones over 2 MB have a median `document.xml` of 269 KB to 2.0 MB.

**Memory at both limits.** The 8-source cart above, built in a bare process: 52 MB with the modules
loaded, 101 MB holding the 51.2 MB of files, a 634 MB peak during the build. With 150 MB allowed for
the app and its index reader, that is about 732 MB at the measured rate and 1,314 MB at twice it.

**The declared size is a claim.** A file whose zip directory declares a smaller `document.xml` than
it holds passes the budget on the claim, and is then refused by the parser, never built: `zipfile`
never inflates a part past its declared size, so its CRC fails (*MALFORMED_PACKAGE*), or with a CRC
forged to match, its XML is cut short (*MALFORMED_XML*). Above that, the parser never reads more than
64 MiB of any part, or opens a package declaring more than 128 MiB in all.

A card whose own `document.xml` is over the budget is refused by name, *Its file is too large to
download. Copy card still works.*, and can be dropped from the cart like any refused card. A cart
whose parts only add up past the budget, or whose files pass the fetch ceiling, is refused with
*These cards come from files too large to read in one download*, as is a cart whose file would pass
3 MB with its own sentence: a function URL buffers at most 6 MB of response, and the Lambda Web Adapter
sends a binary body base64-encoded. Neither setting is set by Terraform; the defaults hold until
the dev timing below says otherwise, and changing one is a change to the module's environment block.

**Time a download on dev** after the deploy that ships it, with three carts and one refusal check
(the PM's rulings of 2026-10-22). Real carts cannot reach both byte limits at once: camp files are
heavy in XML, and the largest caselist files are heavy in images. So each cart tests one limit:

| Cart | What it tests | From the index `f29b81c276dd67c5` |
|---|---|---|
| First: eight mean-size cards | An ordinary cart: eight hspolicy26 files nearest 236 KB | 1,886,141 file bytes, 8,338,181 `document.xml` bytes |
| (a) The XML budget | Eight camp files, the two largest `document.xml` parts among them | 7,345,762 file bytes, 19,997,074 `document.xml` bytes |
| (b) The fetch ceiling | The eight largest hspolicy26 files | 44,855,560 file bytes, 2,491,293 `document.xml` bytes |
| (c) The refusal check | The eight largest camp files, over the budget | 26,309,272 file bytes, 44,031,336 `document.xml` bytes |

**List the carts' card pages.** A read-only block on the operator's store: it opens the index
read-only and reads only file sizes and zip directories. It prints, for each cart, its byte totals
and its eight card-page URLs, and nothing else: no file name, team code, school or card text. Set
`INDEX_ID` to the index dev serves (the id the latest `tub index publish` printed, or the app log's
`search index <id> loaded`). It stops if a `DEBATE_*` override is set or a `caselist pull` is running.

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere
```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
echo "running pull: ${PULL:-none}"
echo "DEBATE_ overrides: ${OVERRIDES:-none}"
if [[ -n "$PULL" || -n "$OVERRIDES" ]]; then
  echo "STOP: the line above that is not none says why. Wait for the pull to finish, or open a new window."
else
  INDEX_ID=f29b81c276dd67c5
  python3 -I - "$INDEX_ID" <<'PY'
import sqlite3, sys, zipfile
from pathlib import Path
data = Path.home() / ".debate-research" / "dev"
index_id = sys.argv[1]
budget, ceiling = 20_000_000, 52_000_000
db = sqlite3.connect(f"{(data / 'tub-index' / index_id / 'search-index.sqlite').as_uri()}?mode=ro&immutable=1", uri=True)
blobs = data / "blobs" / "sha256"
def sources(caselist):
    found = {}
    rows = db.execute(
        "SELECT o.source_sha256, d.cluster_id FROM documents d JOIN occurrences o ON o.doc_id = d.doc_id "
        "AND o.ordinal = 0 WHERE d.caselist = ? AND d.completeness != 'CITE_ONLY' ORDER BY d.doc_id",
        (caselist,),
    )
    for sha, cluster in rows:
        if sha not in found:
            path = blobs / sha[0:2] / sha[2:4] / sha
            with zipfile.ZipFile(path) as archive:
                xml = archive.getinfo("word/document.xml").file_size
            found[sha] = (path.stat().st_size, xml, cluster)
    return [(size, xml, cluster) for size, xml, cluster in found.values()]
def show(name, caselist, cart):
    print(f"{name}: {len(cart)} cards, {sum(c[0] for c in cart):,} file bytes, {sum(c[1] for c in cart):,} document.xml bytes")
    for _, _, cluster in cart:
        print(f"  https://tub.dev.wfbdebate.com/cards/{caselist}/{cluster}")
policy, camp = sources("hspolicy26"), sources("openev")
show("first (mean-size)", "hspolicy26", sorted(policy, key=lambda c: (abs(c[0] - 236_000), c[2]))[:8])
by_xml = sorted(camp, key=lambda c: (-c[1], c[2]))
chosen, xml_total, file_total = [], 0, 0
for i, card in enumerate(by_xml):
    rest = sorted(c[1] for j, c in enumerate(by_xml) if j > i)[: 8 - len(chosen) - 1]
    if len(chosen) < 8 and xml_total + card[1] + sum(rest) <= budget and file_total + card[0] <= ceiling:
        chosen.append(card); xml_total += card[1]; file_total += card[0]
show("(a) XML budget", "openev", chosen)
show("(b) fetch ceiling", "hspolicy26", sorted(policy, key=lambda c: (-c[0], c[2]))[:8])
show("(c) refusal check", "openev", sorted(camp, key=lambda c: (-c[0], c[2]))[:8])
PY
fi
```
Success looks like two `none` lines and then, for index `f29b81c276dd67c5`, exactly these four
heading lines, each followed by eight `https://tub.dev.wfbdebate.com/cards/...` lines:

```text
first (mean-size): 8 cards, 1,886,141 file bytes, 8,338,181 document.xml bytes
(a) XML budget: 8 cards, 7,345,762 file bytes, 19,997,074 document.xml bytes
(b) fetch ceiling: 8 cards, 44,855,560 file bytes, 2,491,293 document.xml bytes
(c) refusal check: 8 cards, 26,309,272 file bytes, 44,031,336 document.xml bytes
```
Other totals mean the store or the index is not the one these were measured on. Stop and send the
four lines to the PM before timing anything. The block reads that index, of format 1; an index of
format 5 keeps a source's digest in `sources` and a card's completeness in its card half
([format 5](../data/search-index.md#format-5-two-halves)), so the block does not read one.

**Time each cart.** Sign in on dev. For each cart in turn: choose **Empty the cart**, open its eight
URLs and choose **Add to cart** on each, then **Download cart**, then read the function's latest
`REPORT` line before the next cart:

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app \
  --filter-pattern '"REPORT RequestId"' --query 'events[-1:].message' --output text
```
Success looks like:

- **The first cart, (a) and (b):** the file downloads, and the `REPORT` line has `Duration` under
  20,000 ms and `Max Memory Used` under 1,400 MB. A card the download refuses by name (a picture
  inside it, say) has still had its file read and parsed. Record that line, choose *Remove these from
  the cart and download the rest*, and record the next line too.
- **(c):** the cart bar says *These cards come from files too large to read in one download*,
  within a few seconds, and no file downloads. Record its `Duration`.

Record every line in [What to record](#what-to-record). A line over 20,000 ms or 1,400 MB, or (c)
building a file or taking more than a few seconds: send all the lines to the PM before the pilot
opens. The fix would be lowering `TUB_DOWNLOAD_CARD_CAP` or `TUB_DOWNLOAD_SOURCE_XML_BYTES`, or the
fetch ceiling, in proportion.

## The landscape pages

`v1-e39-t17`, under data-use policy 1.16 and the E39 gate's item 11. A signed-in member, student or
coach, opens **Landscape** in the menu and reads each caselist's newest landscape report and its
school view, rendered on the server from the bundle's own `report.md` and `schools.md`. Since `v1-e39-t39`,
under policy 1.28, the page also lists each earlier topic, with the last report on it.

- **What it reads.** At most every five minutes, before answering, an environment lists
  `reports/landscape/` (the role's one listing, limited to that prefix by `s3:prefix`), takes each
  caselist's newest snapshot that holds `report.md` (which `landscape run` uploads last), and reads
  that snapshot's `report.md` and `schools.md` again only if their size or time changed. So a
  removal that deletes a school view (`v1-e32-t13`), a republished report or a newer snapshot shows
  within five minutes, and an older snapshot's view is never shown in place of a deleted one. If the
  bucket does not answer after five minutes, the pages answer `503` rather than an older copy.
- **Earlier topics.** A report's topic is the `Topic` row of its own table of facts. The site reads the
  first 8 KB of each older report for it, six at a time, and again only when that file changes. A topic's
  last report is its latest snapshot by date, and its school view is that snapshot's or none. An earlier
  report is read when somebody opens it, served for five minutes from that read, and then read again; at
  most four are held. If these reads fail, `/landscape` and the earlier topics answer `503` and every
  newest report still opens. Once a later season's caselist with the same letters has a report, all of the
  past season's topics are earlier ones.
- **After a removal, or the annual purge,** an earlier topic's school view is not made again. The page says
  that its positions by school have been deleted.
- **A topic's name** comes from its preset in `config/argument_taxonomy.yaml`, which the image carries. A
  topic with no preset is shown by its id. A newest report whose `Topic` row can't be read is listed under
  its caselist's name, and that caselist then lists no earlier topics.
- **The pages.** `/landscape`; `/landscape/<caselist>`, the report's header and its contents list;
  `/landscape/<caselist>/report/<part>`, one page per `#` part (Affirmative, Negative, Neither side),
  by its heading's anchor; one page per argument (`v1-e39-t43`),
  `/landscape/<caselist>/report/<part>/<position id>`; `/landscape/<caselist>/schools`, the view's front
  page listing every school and position; one page per school (by its heading's anchor), per team
  (`/landscape/<caselist>/schools/<school>/<team>`) and per position (by its id). A position whose page
  would send more than 115,200 bytes is on several (`v1-e32-t71`):
  `/landscape/<caselist>/positions/<position id>` is the first, and `/2`, `/3` and on under that address
  are the rest. The site cuts them when it reads the bundle, so a deploy changes every stored report.
  An earlier topic has the same pages under `/landscape/<caselist>/topics/<topic id>`, and each says at the
  top that the topic has ended. An address without `/topics/` always means the caselist's newest report.
  The site's header, Search link and cart included, is the same as on every page; the reports
  themselves offer no search, download or share link. The only links out are the view's team pages
  on openCaselist, each checked at render.
- **A part is a short list** (`v1-e39-t43`): its arguments by kind, most teams first, each row a link to the
  argument's own page, then the sections that are about no one argument (new this week, rising, falling),
  and one closed **How this was counted** at the foot. An argument's page holds everything the part used to
  say under its name, and its row of counts under its own **How this was counted**. It and the school
  view's page for the same position link to each other when the report and the view both have it. An old
  link to a section still opens that part's list, at the section, or at the row it moved to.
- **How the site tells the arguments apart.** It reads `report.md` as the weekly run writes it, by the
  position id in each row, marker line and heading, so a deploy changes every stored report and nothing is
  published again. A report it cannot be sure of, such as one whose table of positions has no number of
  teams, shows its parts whole, as they were before.
- **The audit.** Every page view writes a `landscape-viewed` record to `debate-<env>-tub-audit`
  with the page's kind (`caselists`, `report`, `report-part`, `report-argument`, `school-view`,
  `school`, `team` or `position`, any page of one) and the bundle's caselist and snapshot, never which
  part, argument, school or position. A view whose record is not written answers `503`.

### Granting the read, then deploying

The role's read of `reports/landscape/` is a Terraform change to one resource, then a deploy, in that
order: a function deployed before the apply answers `503` on every landscape page, since its role
may not list the bundles yet. Agreement 11 applies: the plan is one block and is read before the
apply, which is another. Run the plan and the apply from a checkout of `dev` that holds the merged
change. Each block stops on a leftover `DEBATE_*` override, and on an `owner.auto.tfvars` without the
pilot's two lines ([Before you start](#before-you-start)).

**Operator command, the plan** (expected runtime ~1 min)
Where: `$WT`, a checkout of `dev` with `v1-e39-t17` merged, its `infrastructure/envs/dev/owner.auto.tfvars` in place
```bash
cd "$WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset these first: $(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/dev/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the pilot's two lines"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev plan -input=false -out=landscape-read.tfplan; fi
```
Read the plan. It should say `Plan: 0 to add, 1 to change, 0 to destroy.`, the one change
`module.evidence_search.aws_iam_role_policy.function` updated in place. Its policy diff adds
`reports/landscape/*` to the `s3:GetObject` statement's resources, renames that statement's `Sid` to
`ReadThePilotIndexLandscapeBundlesCurrentRawEvidenceAndTheSuppressionList`, and adds one statement,
`ListTheLandscapeBundlesOnly`: `s3:ListBucket` on the evidence bucket with the condition
`StringLike` `s3:prefix` `reports/landscape/*`. **Stop if anything else is in the plan**: another
resource, a destroy, an account assignment, or a listing without that condition. Something else
means `dev` holds another task's unapplied change or a stale `owner.auto.tfvars`; send the plan to
the PM before going on.

**Operator command, the apply** (expected runtime ~1 min)
Where: `$WT`, after the plan above was read
```bash
cd "$WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset the DEBATE_ overrides first"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev apply -input=false landscape-read.tfplan && rm landscape-read.tfplan; fi
```
Success looks like `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` Then run
[step 9](#step-9--confirm-the-roles-are-least-privilege)'s first block, which now checks the
landscape read and listing too.

**Operator command, the deploy** (expected runtime ~4 min)
Where: `$WT`, the same checkout
```bash
cd "$WT"
uv sync --all-packages
scripts/tub_deploy.sh dev
```
The image installs what `uv.lock` records for `debate-api`, and since `v1-e39-t17` that includes
`markdown-it-py`, which renders the bundles; nothing else needs installing. Success looks like
step 8's: `{"status":"ok"}` from `/healthz` through CloudFront, and `Deployed <sha> to dev`.

**Check the pages.** First signed out, from your Mac: every landscape route needs a session.

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere
```bash
for P in /landscape /landscape/hspolicy26 /landscape/hspolicy26/report/negative /landscape/hspolicy26/schools; do curl -sS -o /dev/null -w "$P %{http_code} %header{cache-control}\n" "https://tub.dev.wfbdebate.com$P"; done
```
Success looks like four lines ending `302 private, no-store`.

Then signed in as the coach, in a browser on `https://tub.dev.wfbdebate.com/`:

1. **Landscape** in the menu lists `Policy: National health insurance (hspolicy26)` under **Current topics**
   with its newest snapshot's date, a link to the report and one to positions by school. **Earlier topics**
   lists each topic that has ended, and is not there when none has.
2. **The report** shows its title, its header and one contents list (`Affirmative`, `Negative`,
   `Neither side` with their sections, once the bundle is in `v1-e32-t20`'s shape). Each part's link
   opens that part's list, and each section's link opens its part at the section. A row of the list opens
   that argument's page, **How this was counted** opens with a click or the Enter key, and the link at the
   top goes back to the list.
3. **Positions by school** lists the schools and the positions by kind. One school's page shows
   its table; one position's page shows its teams, and a team page opens openCaselist in a new tab.
4. **An earlier topic**, if one is listed, opens its last report. Every page of it says at the top that the
   topic has ended, with the report's date, and its links stay on that topic.

Then the audit records those views wrote, which name no school, team code or position:

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-audit \
  --filter-pattern '"landscape-viewed"' --query 'events[-5:].message' --output text
```
Success looks like up to five JSON lines, each with `"action":"landscape-viewed"`, a `page` of the
kind you opened, and `"caselist":"hspolicy26"` with the snapshot's date (none on the `caselists`
page). Record the deploy digest and these results in [What to record](#what-to-record). A `503` on
every landscape page after the deploy means the apply has not reached the role: check step 9.

## Backfile seasons (`v1-e39-t18`)

The PM's ruling of 2026-11-12 (shape 4): each backfile season is searched from an index of its own,
which the function loads when a student picks that season on the search page and holds one at a time.
The current seasons' index, the weekly stage and its shrink guard are untouched: `current.json` never
names a season index, and a search that names no season never reaches one. The measurements behind
the ruling are in [the task's session report](../session-reports/v1-e39-t18-backfiles-in-the-pilot-index.md).

**Where a season lives.** Its objects under `reports/tub/search/<index id>/`, as every index's, and its
pointer at `reports/tub/search/seasons/<season>.json`, written last. The function reads both under the
grant it already has. `tub index prune` keeps what each season pointer names and deletes the season's
superseded versions with the rest.

**Building and publishing one season**, from a restored copy that holds that season's parsed store
(`caselist restore-run-state --caselist <season>`, policy 1.18: deleted after):

```
env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research --json tub index build --caselist hspolicy25 --out "$COPY/season-index"
env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research tub index publish --env dev --season hspolicy25 --index "$COPY/season-index/<index id>"
```

`--season` refuses an index holding any store but that season's, and its shrink guard compares with
what that season's pointer names, never with `current.json`. It needs `--index`; `--newest` is the
weekly index's.

**Offering it.** Set the module's `earlier_seasons` (for example `["hspolicy25", "hsld25"]`) in the
environment's root and apply: the function's `TUB_EARLIER_SEASONS` lists them, and the search page's
*Season* choice offers each by its slug and years, `hspolicy25 (2025-26)`. Name a season only once its
pointer is published: a season picked before it is there answers "Search is not available right now".
With the list empty the function has no `TUB_EARLIER_SEASONS`, and the page has no *Season* choice.
Prod is given its first season only after its function has 10,240 MB of temporary storage
([below](#raising-the-functions-temporary-storage-to-10240-mb-v1-e39-t37)).

**A removal of a backfile card.** The one suppression list hides it from that season's search, its
page and its copy within five minutes, as for a current card (gate item 1). To take it out of the
season's index file as well, rebuild that season from a fresh restore and publish it with `--season`
(`--allow-shrink` with the removal's request id if the guard refuses), then run the removal runbook's
P4 prune, which deletes the season's superseded versions.

**Retiring a season.** Take it out of `earlier_seasons` and apply, so no student can pick it; then
delete its pointer with the takedown credential and run P4: a season pointer whose current version
is a delete marker keeps nothing, so its index's versions are deleted with the rest.

### When a new season's caselists replace this season's

**Due before `hsld27` and `hspolicy27` go into `caselist.sync_caselists`,** in autumn 2027, and again each
year. The coach asked on 2026-12-29 that the cards on this season's earlier topics, such as
de-extinction, stay searchable. All of 2026-27 they are in the default search. It holds only the
caselists the weekly run follows, so without these steps they leave it with `hsld26`. `hspolicy26` needs
the same steps, for this season's Policy cards. The coach's rule of 2026-12-30 is that a card that was
ever searchable stays searchable, apart from removals. `v1-e39-t42` would search the earlier seasons without
a season being picked. If it is live by then, its own steps replace step 3 here; if not, these steps keep the
rule. Do them for `hspf26` only if the coach wants last
season's Public Forum cards searched.

1. **Build and publish each season's own index,** in dev and then in prod, by "Building and publishing one
   season" above, with `hsld26` and `hspolicy26`. Do it once the season's last weekly run is in. In prod the
   publish takes `DEBATE_ENV=prod`, `--env prod` and `--confirm-prod`, with the same `--season` and `--index`.
2. **Offer them.** Add both to `evidence_search_earlier_seasons` in dev and in prod, beside the seasons
   already there: one plan and one apply in each. The PM reads each plan first, and nothing is applied on a
   Wednesday. Prod's function has 10,240 MB of temporary storage before it is given a season.
3. **Check.** On each site, pick `hsld26 (2026-27)` under *Season* and search for a de-extinction card. Then
   pick `hspolicy26 (2026-27)` and search for a Policy one.
4. **Only then change `sync_caselists`.** The first index without `hsld26` and `hspolicy26` holds none of
   their documents, so the
   [shrink guard](caselist-scheduled-sync.md#the-shrink-guard) refuses it in each environment, and the weekly
   run never passes the guard by itself. Plan one publish by hand with `--allow-shrink` and the reason
   `new season, last season has its own index`.

**Don't add them to `caselist.backfile_caselists` that autumn.** Searching a season doesn't need it. That
setting makes the landscape report refuse the caselist, and by the
[data-use policy](../policies/caselist-data-use.md#retention) 2026-27 becomes a backfile only when it leaves
the two-season window, at the [annual purge](annual-purge.md) of September 2028. Until then `caselist runs
--remote` doesn't name these two when a parser change leaves their cards behind, so after one check them by
hand.

## Raising the function's temporary storage to 10,240 MB (`v1-e39-t37`)

One Terraform change to one resource: the function's ephemeral storage, 4,096 to 10,240 MB. A weekly
swap holds the old index and the new one, beside the last earlier season a student picked, and by
[ADR-0019 (c) 6](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md#c-the-index-one-sqlite-fts5-file-fetched-at-cold-start)
the three could fill 4,096 MB on dev from about 2027-01-24. **Dev's apply is done before 2027-01-20.**
No image deploy is needed. Agreement 11 applies: the plan is one block, **the PM reads it**, and the
apply is another block. **Nothing is applied on a Wednesday**, when the weekly run publishes an index;
the apply block refuses that day.

**Operator command, dev's plan** (expected runtime ~1 min)
Where: `$WT`, a checkout of `dev` with `v1-e39-t37` merged, its `infrastructure/envs/dev/owner.auto.tfvars` in place
```bash
cd "$WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset these first: $(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')"; elif ! grep -q 'function_ephemeral_storage_mb = 10240' infrastructure/modules/evidence_search/main.tf; then echo "STOP: this checkout does not hold v1-e39-t37"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/dev/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the pilot's two lines"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev plan -input=false -out=function-storage.tfplan && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev show -json function-storage.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | "\(.address) \($c.actions | join("+")): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))"'; fi
```
The plan should say `Plan: 0 to add, 1 to change, 0 to destroy.` The one resource is
`module.evidence_search.aws_lambda_function.pilot`, updated in place, with `size` in its
`ephemeral_storage` block going `4096 -> 10240`. The last line lists every resource the plan changes
and which of its settings, and should be this line alone:

```text
module.evidence_search.aws_lambda_function.pilot update: ephemeral_storage
```
The plan may also show the function's `last_modified` as `(known after apply)`: AWS writes that date
itself, and the last line leaves it out. **Stop at anything else**: another resource, a destroy, an
account assignment, or another setting of the function (memory, timeout, concurrency, environment).
It means `dev` holds another task's unapplied change, or `owner.auto.tfvars` is stale. Either way,
send the PM the whole output, and wait for the PM's answer before the next block.

**Operator command, dev's apply** (expected runtime ~1 min)
Where: `$WT`, after the PM has read the plan above, not on a Wednesday
```bash
cd "$WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset the DEBATE_ overrides first"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev apply -input=false function-storage.tfplan && rm infrastructure/envs/dev/function-storage.tfplan; fi
```
Success looks like `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.` If it says the saved
plan is stale, something else was applied since: plan again, and have the new plan read. The function's
next request starts a new environment, so the first search afterwards is a cold start.

**Operator command, the read-back** (expected runtime seconds)
Where: your Mac, anywhere
```bash
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-dev-tub \
  --query '[EphemeralStorage.Size,MemorySize,Timeout,LastUpdateStatus]' --output text
aws lambda get-function-concurrency --profile debate-admin --region us-east-1 --function-name debate-dev-tub \
  --query ReservedConcurrentExecutions --output text
```
Success looks like `10240 2048 30 Successful` (separated by tabs), then `10`: the storage is raised, and
the memory, timeout and reserved concurrency are what they were. `InProgress` means the update is still
running: repeat the block.

**A search on the dev tub.** Signed in on `https://tub.dev.wfbdebate.com/`, in a browser:

1. Search a word of this season's topic, with no season chosen. It returns results.
2. Choose *Season* `hspolicy25 (2025-26)` and search again. It returns results. The environment now
   holds the current index and a season's, the case this change is for.

Then the loads those two searches made:

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere, within an hour of the searches
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app \
  --start-time "$(( $(date +%s) - 3600 ))000" --filter-pattern '"loaded in"' --query 'events[].message' --output text
```
Success looks like at least two `search index <id> loaded in ...` lines with different ids, the current
index's and the season's. Record the plan's last line, the apply's, the read-back and the two searches
in [What to record](#what-to-record).

**Prod.** Prod's apply goes with the next promotion's prod plan, from the `main` worktree, and it
**comes before prod is given an earlier season**: `evidence_search_earlier_seasons` in prod names none
until prod's function reads back 10,240 MB. With no season to hold, prod's two copies fit in 4,096 MB up
to about 2.1 GB of SQLite each, so prod does not need it sooner. That promotion's plan may carry other
tasks' changes; for `module.evidence_search.aws_lambda_function.pilot` it should show the one change
dev's showed. The PM reads it before the apply, which is not on a Wednesday. Afterwards, run the
read-back with `debate-prod-tub` in both commands, expect the same two lines, and record them.

## Replacing the cookie keys, and keeping them out of Terraform state (`v1-e39-t38`)

**Done in dev and in prod on 2026-12-25** ([the record](#what-to-record)). Do not run it again: a later change of keys
is [step 6](#step-6--put-the-cookie-keys)'s rotation. The rule below held until then.

**From the merge of `v1-e39-t38` until dev's sitting below is done, nobody applies any other dev
Terraform.** Until then every dev plan from an up-to-date checkout also holds this change, and applying
it writes a placeholder over the live cookie keys. The same is true of prod from the promotion that
carries `v1-e39-t38` until prod's sitting.

**This signs everyone out of the tub.** No step here deploys newer code: never run
`scripts/tub_deploy.sh` as part of it.

Until `v1-e39-t38`, Terraform's state held the cookie keys, and whoever reads the state could forge a
sign-in. The parameter's new form keeps them out. Moving to it overwrites the keys, so the move and two
new keys are one sitting:

1. **The plan.** It changes nothing, and the PM reads it.
2. **The sitting**, one block with no stop between its steps. It applies the plan, stores two new keys,
   replaces every running environment of the function, and checks the result.
3. **The browser check**, then **the state check**.
4. **The old saved plans** are deleted, each one confirmed.

The old `current` key is **not** kept as `previous`. This is not
[step 6](#step-6--put-the-cookie-keys)'s later rotation.

**What comes first.**

* **Dev:** the merge of `v1-e39-t38`. The cut worker's two applies are done (2026-12-24).
* **Prod:** dev's sitting, then a promotion that carries `v1-e39-t38`, as #1131 did on 2026-12-25. The cut
  worker's two applies, with
  [the function's storage](#raising-the-functions-temporary-storage-to-10240-mb-v1-e39-t37) in the first, are
  done (2026-12-25). No tester gets a prod account before prod's sitting.

**If this section's plan has anything `to destroy`, it is never applied, in dev or in prod.** It means
`owner.auto.tfvars` lacks a digest line, and the plan would delete what that line names. The plan block ends
in `STOP` on it, and keeps no saved plan.

| The line | Needed in | Without it, the plan deletes |
|---|---|---|
| `tub_cut_image_digest` | dev and prod | The cut worker's function |
| `caselist_image_digest` | dev | The weekly run's and the login's tasks and schedules, with their roles |

Copy the line from the checkout that last applied that environment, and plan again. **`dev-preview` is not used
to apply dev:** its owner file has neither line.

**What a student sees.** Between the apply and the new keys, which is seconds, open pages keep working, but
a request that needs a new environment gets an error page. While the environments are replaced, a request
may be sent to sign-in. Afterwards everyone is signed out. Somebody who signed in within the last hour may
be signed in again without a password: Cognito keeps a session of its own for an hour.

**Never apply dev or prod from a checkout older than `v1-e39-t38` again.** Its plan reads
`value_wo_version = 1 -> null`, and its apply sends an empty value over the keys. We have not confirmed that
AWS refuses an empty value. The blocks here refuse such a checkout; other runbooks' blocks do not, so bring
every checkout that applies up to date before its next apply: `dev-deploy` and `caselist-credentials-dev` for
dev, `prod-deploy` for prod. The two dev ones are on a detached commit, so `git pull` fails there; the plan
block under [Dev](#dev) has the commands that work.

**Never restore keys from the parameter's history.** Those are the exposed ones. If something fails, store
new ones with [the resume block](#if-the-sitting-stops).

### The functions the blocks use

Paste this once in each new terminal. It prints nothing and does nothing. Every function refuses a
Wednesday, a leftover override and an older checkout.

**Operator command** (expected runtime seconds)
Where: your Mac, the terminal every block below uses
```bash
tub_keys_setup() {
  set +x
  set -o pipefail
  umask 077
  TUB_ENV="$1"
  case "$TUB_ENV" in
    dev) TUB_ORIGIN=https://tub.dev.wfbdebate.com ;;
    prod) TUB_ORIGIN=https://tub.wfbdebate.com ;;
    *) echo "STOP: say dev or prod"; return 1 ;;
  esac
  TUB_NAME="debate-${TUB_ENV}-tub"
  TUB_ROOT="infrastructure/envs/${TUB_ENV}"
  TUB_PLAN=cookie-keys.tfplan
  TUB_PARAMETER="/${TUB_NAME}/cookie-keys"
  TUB_MIGRATION="update module.evidence_search.aws_ssm_parameter.cookie_keys: value_wo_version null to 1"
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; do this tomorrow"; return 1; fi
  if env | grep -qE '^(DEBATE_|TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a DEBATE_ or Terraform override is set in this shell"; return 1; fi
  if ! grep -qE '^  value_wo_version = 1$' infrastructure/modules/evidence_search/parameters.tf; then echo "STOP: this checkout is older than v1-e39-t38, and an apply from it would write over the keys"; return 1; fi
  if [ "$TUB_ENV" = prod ] && [ "$(git branch --show-current)" != main ]; then echo "STOP: prod is done from a main worktree"; return 1; fi
}

tub_keys_admin() { aws "$@" --profile debate-admin --region us-east-1 --no-cli-pager; }
tub_keys_deployer() { aws "$@" --profile "${TUB_NAME}-deployer" --region us-east-1 --no-cli-pager; }
tub_keys_terraform() { AWS_PROFILE=debate-admin terraform "-chdir=${TUB_ROOT}" "$@"; }

tub_keys_plan_holds() {
  tub_keys_terraform show -json "$TUB_PLAN" | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | "\($c.actions | join("+")) \(.address): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.]) | if . == "value_wo_version" then "\(.) \(($c.before // {})[.]) to \($c.after[.])" else . end] | join(", "))"'
}

tub_keys_interrupted() {
  exec >&2
  trap '' INT TERM HUP
  if [ -n "$TUB_RUN_NOW" ]; then echo "STOP: interrupted, and the keys may be gone. Run now: ${TUB_RUN_NOW}"; else echo "STOP: interrupted. Nothing has changed."; fi
  exit 130
}

tub_keys_plan_ends() {
  trap '' INT TERM HUP
  [ "$TUB_PLAN_IS_OK" = yes ] && return 0
  rm -f "${TUB_ROOT}/${TUB_PLAN}"
  echo "No saved plan is kept." >&2
}

tub_keys_plan() (
  tub_keys_setup "$1" || exit 1
  TUB_RUN_NOW=""
  TUB_PLAN_IS_OK=no
  trap tub_keys_plan_ends EXIT
  trap tub_keys_interrupted INT TERM HUP
  if [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' "${TUB_ROOT}/owner.auto.tfvars")" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the tub's two lines"; exit 1; fi
  rm -f "${TUB_ROOT}/${TUB_PLAN}"
  tub_keys_terraform init -input=false > /dev/null || exit 1
  if ! tub_keys_terraform plan -input=false -no-color "-out=${TUB_PLAN}" > "/tmp/cookie-keys-${TUB_ENV}-plan.txt"; then echo "STOP: the plan failed"; exit 1; fi
  grep -E '^(Plan:|No changes)' "/tmp/cookie-keys-${TUB_ENV}-plan.txt"
  held=$(tub_keys_plan_holds) || held="the saved plan could not be read"
  echo "$held"
  if [ "$held" = "$TUB_MIGRATION" ]; then trap '' INT TERM HUP; TUB_PLAN_IS_OK=yes; echo "OK: the plan moves the cookie keys' parameter and does nothing else. Send the PM these lines."; exit 0; fi
  if [ -z "$held" ]; then echo "STOP: nothing to change. The parameter has moved already."; else echo "STOP: the plan is not the migration alone. Send the PM these lines."; fi
  exit 1
)

tub_keys_can_replace() {
  if ! tub_keys_admin sts get-caller-identity > /dev/null || ! tub_keys_deployer sts get-caller-identity > /dev/null; then echo "STOP: sign in first: aws sso login --sso-session debate"; return 1; fi
  TUB_IMAGE=$(tub_keys_deployer lambda get-function --function-name "$TUB_NAME" --query Code.ResolvedImageUri --output text) || return 1
  case "$TUB_IMAGE" in
    *"/${TUB_NAME}@sha256:"*) ;;
    *) echo "STOP: could not read the image the function runs"; return 1 ;;
  esac
  [ "$1" = description ] && return 0
  tub_keys_admin ecr describe-images --repository-name "$TUB_NAME" --image-ids "imageDigest=${TUB_IMAGE##*@}" > /dev/null || { echo "STOP: the image the function runs is no longer in its repository"; return 1; }
}

tub_keys_try_cookie() {
  page=$(curl -sS --max-time 30 -b "${TUB_KEPT}/cookies" "${TUB_ORIGIN}/auth/callback?error=probe")
  case "$page" in
    *"did not check out"*) TUB_COOKIE=opens ;;
    *"took too long"*) TUB_COOKIE=refused ;;
    *) TUB_COOKIE=unknown ;;
  esac
}

tub_keys_take_cookie() {
  TUB_TAKEN_AT=$(date +%s)
  curl -sS --max-time 30 -o /dev/null -c "${TUB_KEPT}/cookies" "${TUB_ORIGIN}/"
  tub_keys_try_cookie
  [ "$TUB_COOKIE" = opens ]
}

tub_keys_write() {
  python3 -c 'import base64, json, os; print(json.dumps({name: base64.b64encode(os.urandom(32)).decode() for name in ("current", "previous")}), end="")' > "${TUB_KEPT}/keys" || return 1
  tub_keys_admin ssm put-parameter --name "$TUB_PARAMETER" --type SecureString --overwrite --value "file://${TUB_KEPT}/keys" --query Version --output text > "${TUB_KEPT}/version"
  stored=$?
  rm -f "${TUB_KEPT}/keys"
  [ "$stored" = 0 ] && echo "Two new keys are stored, as version $(cat "${TUB_KEPT}/version") of the parameter."
}

tub_keys_replace_by_image() {
  found=$(tub_keys_deployer lambda get-function --function-name "$TUB_NAME" --query '[Code.ResolvedImageUri, Configuration.RevisionId]' --output text) || return 1
  [ "$(printf '%s' "$found" | cut -f1)" = "$TUB_IMAGE" ] || { echo "Somebody deployed the function just now."; return 1; }
  TUB_ASKED_AT=$(date +%s)
  tub_keys_deployer lambda update-function-code --function-name "$TUB_NAME" --image-uri "$TUB_IMAGE" --revision-id "$(printf '%s' "$found" | cut -f2)" --query LastUpdateStatus --output text > /dev/null || return 1
  tub_keys_deployer lambda wait function-updated --function-name "$TUB_NAME"
}

tub_keys_describe() { tub_keys_admin lambda update-function-configuration --function-name "$TUB_NAME" --description "$1" > /dev/null; }

tub_keys_description_back() {
  exec >&2
  trap '' INT TERM HUP
  for attempt in 1 2 3 4 5; do
    tub_keys_admin lambda wait function-updated --function-name "$TUB_NAME"
    if tub_keys_describe "$TUB_WAS" && [ "$(tub_keys_admin lambda get-function-configuration --function-name "$TUB_NAME" --query Description --output text)" = "$TUB_WAS" ]; then echo "The function's description is back as it was."; return 0; fi
    sleep 5
  done
  echo "STOP: the function's description could not be put back, and may still end '(new cookie keys)'."
  return 1
}

tub_keys_replace_by_description() {
  TUB_WAS=$(tub_keys_admin lambda get-function-configuration --function-name "$TUB_NAME" --query Description --output text) || return 1
  TUB_WAS="${TUB_WAS% (new cookie keys)}"
  TUB_ASKED_AT=$(date +%s)
  (
    trap 'tub_keys_description_back || exit 3' EXIT
    trap 'exit 130' INT TERM HUP
    tub_keys_describe "${TUB_WAS} (new cookie keys)" && tub_keys_admin lambda wait function-updated --function-name "$TUB_NAME"
    exit $?
  )
  case $? in
    0) ;;
    3) TUB_DESCRIPTION_IS_BACK=no ;;
    *) return 1 ;;
  esac
  tub_keys_admin lambda wait function-updated --function-name "$TUB_NAME"
}

tub_keys_old_cookie_is_refused() {
  tub_keys_try_cookie
  age=$(($(date +%s) - TUB_TAKEN_AT))
  if [ "$TUB_TAKEN_AT" != 0 ] && [ "$TUB_COOKIE" = opens ]; then echo "STOP: a cookie from before still opens"; return 1; fi
  if [ "$TUB_TAKEN_AT" != 0 ] && [ "$TUB_COOKIE" = refused ] && [ "$age" -lt 290 ]; then echo "OK: a cookie from before is refused, ${age} s after it was made."; return 0; fi
  echo "NOT PROVEN: whether a cookie from before is refused. The check ran late, or had no cookie. The browser check decides."
}

tub_keys_environments_are_new() {
  curl -sS --parallel --parallel-immediate --parallel-max 5 --max-time 30 "${TUB_ORIGIN}/healthz" "${TUB_ORIGIN}/healthz" "${TUB_ORIGIN}/healthz" "${TUB_ORIGIN}/healthz" "${TUB_ORIGIN}/healthz" > /dev/null
  streams=""
  for attempt in 1 2 3 4 5 6; do
    sleep 15
    streams=$(tub_keys_admin logs filter-log-events --log-group-name "${TUB_NAME}-app" --start-time "${TUB_UPDATED_AT}000" --filter-pattern '"START RequestId"' --query 'events[].logStreamName' --output text | tr '\t' '\n' | grep -vE '^(None)?$' | sort -u)
    [ -n "$streams" ] && break
  done
  if [ -z "$streams" ]; then echo "STOP: the app log does not show yet which environments answered"; return 1; fi
  older=0
  answered=0
  while IFS= read -r stream; do
    started=$(tub_keys_admin logs describe-log-streams --log-group-name "${TUB_NAME}-app" --log-stream-name-prefix "$stream" --query 'logStreams[0].creationTime' --output text)
    answered=$((answered + 1))
    case "$started" in
      "" | *[^0-9]*) older=$((older + 1)) ;;
      *) [ "${started%???}" -ge "$TUB_ASKED_AT" ] || older=$((older + 1)) ;;
    esac
  done <<< "$streams"
  if [ "$older" != 0 ]; then echo "STOP: ${older} of the ${answered} environments that answered started before the new keys. Run: tub_keys_resume ${TUB_ENV} description"; return 1; fi
  echo "OK: every environment that answered (${answered}) started after the new keys were stored."
}

tub_keys_are_new() {
  tub_keys_admin ssm get-parameter-history --name "$TUB_PARAMETER" --with-decryption --output json | python3 -c '
import base64, json, sys
versions = sorted(json.load(sys.stdin)["Parameters"], key=lambda one: one["Version"])
def keys(one):
    try:
        held = json.loads(one["Value"])
        return [held[name] for name in ("current", "previous")]
    except (ValueError, KeyError, TypeError):
        return []
newest = keys(versions[-1])
earlier = {key for one in versions[:-1] for key in keys(one)}
new = len(set(newest)) == 2 and all(len(base64.b64decode(key)) == 32 for key in newest) and not earlier & set(newest)
print("OK: both keys are 32 bytes, and neither is in an earlier version." if new else "STOP: the newest version does not hold two new keys")
sys.exit(0 if new else 1)
'
}

tub_keys_finish() {
  tub_keys_write || { echo "STOP: the new keys were not stored. Run now: tub_keys_resume ${TUB_ENV}"; return 1; }
  TUB_DESCRIPTION_IS_BACK=yes
  "tub_keys_replace_by_$1" || { echo "STOP: the environments were not replaced. Run now: tub_keys_resume ${TUB_ENV}"; return 1; }
  now=$(tub_keys_deployer lambda get-function --function-name "$TUB_NAME" --query '[Configuration.LastUpdateStatus, Code.ResolvedImageUri]' --output text)
  [ "$now" = "$(printf 'Successful\t%s' "$TUB_IMAGE")" ] || { echo "STOP: the function's update is not Successful, or its image is not the one it ran. Tell the PM."; return 1; }
  echo "OK: the function's update is Successful, on the image it already ran."
  TUB_UPDATED_AT=$(date +%s)
  health=$(curl --fail -sS --retry 5 --retry-delay 3 --retry-all-errors --max-time 30 "${TUB_ORIGIN}/healthz")
  case "$health" in
    *'"status":"ok"'*) echo "OK: ${TUB_ORIGIN}/healthz answers." ;;
    *) echo "STOP: ${TUB_ORIGIN}/healthz does not answer. Run now: tub_keys_resume ${TUB_ENV}"; return 1 ;;
  esac
  wrong=0
  tub_keys_old_cookie_is_refused || wrong=1
  tub_keys_environments_are_new || wrong=1
  tub_keys_are_new || wrong=1
  [ "$TUB_DESCRIPTION_IS_BACK" = yes ] || wrong=1
  if [ "$wrong" = 0 ]; then echo "Finished: go on to the browser check."; else echo "STOP: read the STOP lines above, and tell the PM."; return 1; fi
}

tub_keys_sitting_ends() {
  trap '' INT TERM HUP
  rm -rf "$TUB_KEPT" "${TUB_ROOT}/${TUB_PLAN}"
  echo "The saved plan is deleted." >&2
}

tub_keys_sitting() (
  tub_keys_setup "$1" || exit 1
  TUB_RUN_NOW=""
  if ! test -f "${TUB_ROOT}/${TUB_PLAN}"; then echo "STOP: there is no saved plan. Plan first, and have the PM read it."; exit 1; fi
  TUB_KEPT=$(mktemp -d) || exit 1
  trap tub_keys_sitting_ends EXIT
  trap tub_keys_interrupted INT TERM HUP
  echo "This signs everyone out of ${TUB_ORIGIN}."
  if [ "$(tub_keys_plan_holds)" != "$TUB_MIGRATION" ]; then echo "STOP: the saved plan is not the migration alone. Nothing has changed."; exit 1; fi
  tub_keys_can_replace image || { echo "Nothing has changed."; exit 1; }
  tub_keys_take_cookie || { echo "STOP: the tub did not answer the old-cookie check. Nothing has changed."; exit 1; }
  TUB_RUN_NOW="tub_keys_resume ${TUB_ENV}"
  if ! tub_keys_terraform apply -input=false "$TUB_PLAN"; then
    case "$(tub_keys_admin ssm get-parameter --name "$TUB_PARAMETER" --with-decryption --query "contains(Parameter.Value, 'placeholder')" --output text)" in
      False) echo "STOP: the apply failed, and the old keys are still in place. Nobody is signed out. Plan again." ;;
      *) echo "STOP: the apply failed, and the keys may be gone. Run now: tub_keys_resume ${TUB_ENV}" ;;
    esac
    exit 1
  fi
  tub_keys_finish image
)

tub_keys_resume() (
  tub_keys_setup "$1" || exit 1
  method="${2:-image}"
  case "$method" in
    image | description) ;;
    *) echo "STOP: say nothing more, or description"; exit 1 ;;
  esac
  TUB_KEPT=$(mktemp -d) || exit 1
  TUB_RUN_NOW="tub_keys_resume ${TUB_ENV}${2:+ $2}"
  trap 'rm -rf "$TUB_KEPT"' EXIT
  trap tub_keys_interrupted INT TERM HUP
  echo "This writes two more new keys, and signs everyone out of ${TUB_ORIGIN}."
  tub_keys_can_replace "$method" || exit 1
  tub_keys_take_cookie || TUB_TAKEN_AT=0
  tub_keys_finish "$method"
)

tub_keys_state() (
  tub_keys_setup "$1" || exit 1
  tub_keys_terraform init -input=false > /dev/null || exit 1
  tub_keys_terraform state pull | python3 -c '
import json, sys
try:
    history = json.load(open(sys.argv[1]))["Parameters"]
    text = sys.stdin.read()
    state = json.loads(text)
except (ValueError, KeyError):
    sys.exit("STOP: the state or the parameter could not be read")
keys = set()
for one in history:
    try:
        held = json.loads(one["Value"])
        keys |= {held[name] for name in ("current", "previous")}
    except (ValueError, KeyError, TypeError):
        pass
moved = [
    instance["attributes"].get("value_wo_version")
    for resource in state["resources"]
    if (resource["type"], resource["name"]) == ("aws_ssm_parameter", "cookie_keys")
    for instance in resource["instances"]
]
held = sum(key in text for key in keys)
if not keys or moved != [1] or held:
    sys.exit("STOP: the state holds %d of the %d keys the parameter has ever held; value_wo_version is %s" % (held, len(keys), moved))
print("OK: the current state holds none of the %d keys the parameter has ever held." % len(keys))
' <(tub_keys_admin ssm get-parameter-history --name "$TUB_PARAMETER" --with-decryption --output json)
)

tub_keys_saved_plans() (
  tub_keys_setup "$1" || exit 1
  set --
  while IFS= read -r tree; do
    test -d "${tree}/${TUB_ROOT}" && set -- "$@" "${tree}/${TUB_ROOT}"
  done <<< "$(git worktree list --porcelain | sed -n 's/^worktree //p')"
  find "$@" /tmp/ -maxdepth 1 \( -name '*.tfplan' -o -name '*plan*.json' \) -exec "${TUB_KEYS_EACH:-ls}" "${TUB_KEYS_HOW:--l}" {} +
)

tub_keys_delete_saved_plans() { TUB_KEYS_EACH=rm TUB_KEYS_HOW=-i tub_keys_saved_plans "$1"; }
```

### Dev

`WT` is the `dev-deploy` worktree, which dev is applied from. Its `owner.auto.tfvars` has both digest lines.

**The plan.**

**Operator command** (expected runtime ~2 min; changes nothing)
Where: `$WT`
```bash
cd "$WT"
git fetch origin
git switch --detach origin/dev
aws sso login --sso-session debate
tub_keys_plan dev
```
Success looks like exactly this:

```text
Plan: 0 to add, 1 to change, 0 to destroy.
update module.evidence_search.aws_ssm_parameter.cookie_keys: value_wo_version null to 1
OK: the plan moves the cookie keys' parameter and does nothing else. Send the PM these lines.
```
**Send the PM those lines, and wait for the PM's word.** Any other plan ends in `STOP`, and the block
deletes it. `to destroy` in it means [a digest line is missing](#replacing-the-cookie-keys-and-keeping-them-out-of-terraform-state-v1-e39-t38).

This saved plan still holds the old keys, although no plan made after the sitting holds any. Only your user can
read it, and the sitting deletes it when it ends, however it ends. A plan block that ends without its `OK`
line, Ctrl-C included, keeps no saved plan. If the sitting is put off to another day, delete it with
`rm "$WT/infrastructure/envs/dev/cookie-keys.tfplan"` and plan again.

**The sitting.** Before it, sign in on `https://tub.dev.wfbdebate.com/` in a normal window and leave that
tab open for the browser check. Tell the PM that dev is about to be signed out.

**Operator command** (expected runtime ~4 min; signs everyone out)
Where: `$WT`, after the PM's word, not on a Wednesday
```bash
cd "$WT"
tub_keys_sitting dev
```
Success looks like these lines, after Terraform's `Resources: 0 added, 1 changed, 0 destroyed.`:

```text
Two new keys are stored, as version 4 of the parameter.
OK: the function's update is Successful, on the image it already ran.
OK: https://tub.dev.wfbdebate.com/healthz answers.
OK: a cookie from before is refused, 74 s after it was made.
OK: every environment that answered (3) started after the new keys were stored.
OK: both keys are 32 bytes, and neither is in an earlier version.
Finished: go on to the browser check.
The saved plan is deleted.
```
The version, the seconds and the count will differ. On a `STOP`, go to
[If the sitting stops](#if-the-sitting-stops). `NOT PROVEN` on the old cookie means that check ran more than
about five minutes after the cookie was made: the browser check decides instead.

**The browser check.**

1. In the tab you left signed in, open DevTools (⌥⌘I), the **Network** tab, and tick **Preserve log**. Then
   reload the page. The first request, to `tub.dev.wfbdebate.com`, must have the status **302**: your old
   session was refused. A `200` there is a stop. Do not judge by where you end up, because Cognito may sign
   you in again without asking.
2. In a new **Incognito** window (⌘⇧N), open `https://tub.dev.wfbdebate.com/` and sign in with your password
   and an authenticator code. The search page opens, and it still opens after a reload.

**The state check.** It reads the state and the parameter, and prints counts only.

**Operator command** (expected runtime ~1 min; read-only)
Where: `$WT`
```bash
cd "$WT"
tub_keys_state dev
```
Success looks like `OK: the current state holds none of the 4 keys the parameter has ever held.` The count
grows by two each time keys are stored. A `STOP` right after an apply that failed or was interrupted means
Terraform did not save its new state: tell the PM, and do the plan and the sitting again.

**The old saved plans.** Older state versions and saved plans hold the keys that are now dead. **No state
version is deleted**: the state bucket keeps superseded versions for 90 days, and then removes them itself.
Saved plans are deleted here, `terraform show -json` output in `/tmp` among them, which other runbooks'
checks leave behind.

**Operator command** (expected runtime seconds; lists, and deletes nothing)
Where: `$WT`
```bash
cd "$WT"
tub_keys_saved_plans dev
```
Success looks like one line for each file, with its date and path. **Send the list to the PM, and mark any
plan that is still waiting to be applied.** After the PM's word, this asks about each file in turn. Answer
`y` to delete it and `n` to keep one that is waiting.

**Operator command** (expected runtime ~1 min; deletes what you confirm)
Where: `$WT`, after the PM's word
```bash
cd "$WT"
tub_keys_delete_saved_plans dev
```
Then list them again: only the ones you kept are left. Record dev in [What to record](#what-to-record).

### If the sitting stops

The last `STOP` line says which of these it is.

| What stopped | Where things are | What to do |
|---|---|---|
| Before the apply (`Nothing has changed.`), Ctrl-C included | The old keys work, nobody is signed out | Fix what it names, then plan again |
| The apply, `the old keys are still in place` | The same | Plan again |
| The apply, `the keys may be gone`, or anything until `healthz` answers | New environments may not start | The resume block, now |
| `interrupted, and the keys may be gone`: Ctrl-C once the apply had started | The placeholder may be live, or the new keys may be stored and not in use everywhere | The command the line names, now |
| The terminal closed during the sitting, so there is no last line | The same | In a new terminal, paste [the functions](#the-functions-the-blocks-use) again, then the resume block, now |
| `environments ... started before the new keys` | The new keys are stored, but an old environment still holds the old ones | The fallback |
| Any other check | The new keys are stored and in use | Send the PM the lines |

**The resume block.** It needs no saved plan and is safe to repeat. It stores two more new keys, replaces the
environments and runs every check again. If the tub is down when it starts, its old-cookie line says
`NOT PROVEN`.

**Operator command** (expected runtime ~3 min; signs everyone out)
Where: `$WT`
```bash
cd "$WT"
tub_keys_resume dev
```
Success looks like the sitting's lines from `Two new keys are stored` on. Then go on to the browser check.

**The fallback.** AWS does not document that pointing a function at the image it already runs replaces its
environments, which is why the sitting reads the app log. If an older environment still answers, this does
the same as the resume block, but replaces them by changing the function's description and changing it back.
The description goes back even if a later step fails, and Ctrl-C does not stop that part. If it could not be
put back, the run says so, still makes every check, and ends in `STOP`.

**Operator command** (expected runtime ~4 min; signs everyone out)
Where: `$WT`
```bash
cd "$WT"
tub_keys_resume dev description
```
Success looks like the resume block's lines, with `The function's description is back as it was.` among them.
If an older environment answers again, stop and tell the PM.

### Prod

The same steps from `prod-deploy`, the `main` worktree, after [what comes first](#replacing-the-cookie-keys-and-keeping-them-out-of-terraform-state-v1-e39-t38).
Paste [the functions](#the-functions-the-blocks-use) again in a new terminal. Read each result as dev's, with
prod's names.

**Operator command** (expected runtime ~2 min; changes nothing)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
git pull --ff-only
aws sso login --sso-session debate
tub_keys_plan prod
```
Success looks like dev's three lines. Any other plan ends in `STOP`, and `to destroy` in it means the same as in
dev: a digest line is missing. **Send the PM the lines, and wait for the PM's word.**

**The sitting.** It signs the coach out of prod. Before it, sign in on `https://tub.wfbdebate.com/` with the
coach's own account in a normal window, and leave that tab open for the browser check.

**Operator command** (expected runtime ~4 min; signs everyone out)
Where: `$MAIN_WT`, after the PM's word, not on a Wednesday
```bash
cd "$MAIN_WT"
tub_keys_sitting prod
```
If it stops: `tub_keys_resume prod`, or `tub_keys_resume prod description`, by
[the same table](#if-the-sitting-stops).

**The browser check** is dev's, on `https://tub.wfbdebate.com/`, with the coach's own account (made on
2026-12-25): the first request after a reload of the old tab must have the status **302**, then a fresh sign-in
in an Incognito window opens the search page. Testers' accounts come after it.

**Operator command** (expected runtime ~1 min; read-only)
Where: `$MAIN_WT`
```bash
cd "$MAIN_WT"
tub_keys_state prod
tub_keys_saved_plans prod
```
Success looks like dev's `OK`, then the list, which goes to the PM as dev's did. After the PM's word:

**Operator command** (expected runtime ~1 min; deletes what you confirm)
Where: `$MAIN_WT`, after the PM's word
```bash
cd "$MAIN_WT"
tub_keys_delete_saved_plans prod
```

## What a refusal looks like in the app log

The function logs to `debate-<env>-tub-app` (30 days), one line a record, `<LEVEL> <logger>: <message>`: every `WARNING`, and the index holder's `INFO` lines alone (`v1-e39-t10`). It never logs a query, a card id, a card's
text, a school, a team code, a username or an address (data-use policy, E39 gate item 4); what it
logs about the index is the index id and the kind of failure. A student sees one page for every
refusal below, **Search is not available right now** (`503`), or for Copy card the same sentence
beside the button. A format 5 index's card half that is not loaded refuses only a card page, a copy
or a download, with **Cards are not available right now** and *The search still works, but this card
could not be loaded. Try again in a few minutes.* (`503`; a download says *the cards could not be
loaded for a download*), and never a search (`v1-e39-t35`).

| App log line (`WARNING` unless marked) | What happened | What to do |
|---|---|---|
| `search index <id> loaded in <s> s: <n> bytes from a <m>-byte object; <t> bytes in its directory` (`INFO`) | An environment fetched and checked an index, in that time, and has `<t>` bytes on `/tmp` (`v1-e39-t10`) | Nothing; [the app log's measurements](#measuring-the-pilot-from-the-app-log-v1-e39-t10) read it |
| `search index <id> load parts: manifest <n> ms, reading the object <n> ms, unzstd <n> ms, object sha256 <n> ms, file writes <n> ms, open <n> ms; the object arrived at <r> MB/s` (`INFO`) | Right after each load line: where that load's time went (`v1-e39-t32`); `gunzip` for an index of format 3 or earlier. The speed is there since `v1-e39-t44`, and since then the parts don't add up to the load | Nothing; [the first search after a cold start](#the-first-search-after-a-cold-start-v1-e39-t32) reads it |
| `search answered in <n> ms` (`INFO`) | A search was answered in that time | Nothing; the query-time measurement reads it |
| `search index <id> card half loaded in <s> s: <n> bytes from a <m>-byte object; <t> bytes in its directory` (`INFO`) | A format 5 index's card half was fetched and checked at the environment's first card page, copy or download (`v1-e39-t35`) | Nothing. Not a load of the index: the round's script does not read it |
| `search index <id> card half was not loaded, so no card is shown: <reason>` | The card half was missing, damaged or another index's (`<reason>` is the refusal's code, such as `OBJECT_DIGEST_MISMATCH`, or an error's type, such as `OSError` for a full `/tmp`). That request's card was refused; searches go on; the next card request a full five minutes later fetches it again | Nothing if it does not repeat. If it does, publish again: `tub index publish` checks both halves before it uploads either |
| `search index <id> closed and deleted` (`INFO`) | A newer index replaced it, or the environment closed it | Nothing |
| `the published search index was refused: the pointer is not a search index pointer this build reads` | `current.json` is not a pointer, or names keys outside its own index's directory | Publish again with `tub index publish`. If it says `current.json is not a pointer this build reads ... cannot be compared`, the shrink guard cannot read the current index either: compare the newest index's counts with the last run's `search_index` row, then publish with `--allow-shrink "<reason>"` ([the shrink guard](caselist-scheduled-sync.md#the-shrink-guard)) |
| `search index <id> was refused: its format version is not one this build reads, 1, 2, 3, 4 or 5` (`1, 2, 3 or 4` from a build before `v1-e39-t35`) | The index was built by a build whose format this deploy does not read | Deploy the build that wrote it, or rebuild and publish with this one |
| `search index <id> was refused: its manifest is not a search index manifest` | The manifest is unreadable or too large | Publish again. The shrink guard reads that manifest first and refuses with `cannot be compared`; then publish with `--allow-shrink "<reason>"` ([the shrink guard](caselist-scheduled-sync.md#the-shrink-guard)) |
| `search index <id> was refused: its manifest is not the one the pointer names` | The manifest's sha256 is not the pointer's | Publish again, with `--allow-shrink "<reason>"` when the shrink guard says `cannot be compared`; if it repeats, compare the bucket's objects with the build directory |
| `search index <id> was refused: its manifest and the pointer name different files` | The manifest and the pointer disagree on the index or its digests | Publish again |
| `search index <id> was refused: its object is not one whole compressed stream` | The zstd or gzip object is cut short, damaged (its own checksum does not match) or followed by other bytes | Publish again |
| `search index <id> was refused: its object is not the one the pointer names` | The compressed object's bytes or size are not the pointer's | Publish again |
| `search index <id> was refused: its object does not decompress to the size its manifest records` | The SQLite file it decompresses to is another size than the manifest's. The publish checks the file's digest, so this is a manifest written by hand or a faulty build | Publish again |
| `search index <id> was refused: the reader refuses the file it decompresses to, or it is not the format its manifest names` | The file checks out but is not a search index this build reads | Rebuild with this build, then publish |
| `the search index was not refreshed; index <id> still serves: <error type>` | A recheck of the pointer failed; the loaded index keeps serving and the next recheck is five minutes later | Nothing if it does not repeat; otherwise check the bucket and the role |
| `the suppression list was not read, so no search is answered until it is: <error type>` | The list could not be read (`StoreAccessDenied` when it does not exist, see above), or holds a line this build cannot read (`ValueError`). Every search and card page answers `503`, and every request tries again | Create the list if it is missing; otherwise read the list with the operator profile and find the line, as the removal runbook's residue section does |
| `tub audit: a card-viewed record was not written, so the card was not sent` (or `card-copied`, `cards-downloaded`, `cut-copied`, `cut-downloaded`) | The audit log refused a write; the card was not sent (gate item 4, and for a student's own cut the E42 gate's item 8) | Check the audit group exists and the role may write to it (step 9) |
| `tub audit: a searched record was not written` | A search count was lost; the search was answered | Nothing if it does not repeat |
| `tub audit: a landscape-viewed record was not written, so the page was not sent` (or `student-cuts-listed`, `one-students-cuts-listed`, `student-cut-viewed`, `cut-spending-viewed`, `usage-counts-viewed`, `feature-requests-viewed`, `reviews-viewed`) | The audit log refused a write; the landscape page, or the coach's page of what debaters cut, of one debater's cuts, of one cut, of spending, of how the site is used or of debaters' requests and reviews, was not sent (gate items 4 and 11, and the E42 gate's item 8) | As for a card view |
| `tub audit: a stop was made and not recorded: <error type>` (`v1-e42-t24`) | A coach stopped a student's cutting, and the audit log refused its record. The stop stands, and the page says so | Press *Stop cutting* again, which records it. Then as for a card's record above |
| `tub audit: cutting was not given back, since that was not recorded` | The audit log refused the record, so the stop still stands | Press *Give cutting back* again in a minute. Then as for a card's record above |
| `dev's spending on cuts was not read: <error type>` (or `this function has no name for its table`) | On prod: the coach's page of spending was sent without dev's month, and says so | Nothing if it does not repeat. `StoreAccessDenied`, or no name for the table, means that [prod's apply](cut-worker.md#what-cuts-cost-and-how-many-cards-v1-e42-t29) is not done |
| `the page of spending can't say if cutting is off: <error type>` | The coach's page of spending was sent with its figures, and without saying whether cutting is off | Nothing if it does not repeat; `tub cutting status` says whether it is off |
| `tub audit: a feature-request-marked-done record was not written, so nothing was done` (or `feature-request-deleted`, `review-deleted`) (`v1-e42-t31`, `v1-e42-t32`) | The audit log refused the record, so the request or the review is as it was, and the page says to try again | As for a card's record above |
| `a feature request was not sent: <error type>` | A debater's request was not kept, and the page told them to try again. Their words are in no log | Nothing if it does not repeat. `StoreAccessDenied` means that [the apply](cut-worker.md#feature-requests-v1-e42-t31) is not done or not whole |
| `nobody was asked for a review (<why>): nobody is for 60 seconds` (`v1-e42-t32`) | The look at whether to ask a debater for a review failed or took over 0.25 seconds. The search page went out without the box | Nothing if it does not repeat. `StoreAccessDenied` means that [the apply](cut-worker.md#reviews-of-the-site-v1-e42-t32) is not done or not whole |
| `a review was not sent: <error type>` (or `a Not now was not kept`) (`v1-e42-t32`) | A debater's answer was not kept, and the page told them to try again. Their words are in no log | As above |
| `the connection for the counts of use took <n> ms`, `the first write of the counts of use took <n> ms` and `the second write ...` (`INFO`) | What a new environment's first counts took (`v1-e42-t30`) | Nothing; [the check in dev](cut-worker.md#dev-the-check-with-a-made-up-debater) reads them |
| `a usage count was not waited for: it was slow, and may still be written` | A page went out after 0.25 seconds, or a sign-in after 1, without waiting for its count | Nothing if it does not repeat |
| `a usage count was not written (<why>): none is for 60 seconds` (or `earlier ones are not over yet`) | A count was refused, or two in a row were slow. Every page still works; that minute's use is not counted | Nothing if it does not repeat. `StoreAccessDenied` means that [the apply](cut-worker.md#how-the-site-is-used-v1-e42-t30) is not done or not whole |

A refused index leaves the last loaded one serving in an environment that has one. An environment
with none, a new one, answers `503` to every search until an index loads, and tries again on every
request. Find the lines with:

**Operator command** (expected runtime seconds)
Where: your Mac, anywhere
```bash
aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app \
  --filter-pattern '?refused ?"not read" ?"not refreshed" ?"not written" ?"not loaded"' \
  --query 'events[-20:].message' --output text
```
Success looks like nothing printed, or only `INFO app is not ready after 2000ms url=...`. That is the Lambda
Web Adapter's notice that a start took over 2 seconds, not a refusal, and `not read` may match it. Any other
line is one of the rows above. For prod, the same with `debate-prod-tub-app`.

## What to record

Fill these in as the steps complete; they are the evidence the spec's criteria and ADR-0019 ask
for.

| Item | dev | prod |
|---|---|---|
| Step 3 / 11c apply: resources added | 41 in four applies on 2026-10-19: 1 (step 1), 4 (the SES identity ahead of step 3), 22, then 15 with the app client replaced after the provider bug fixed in `beafdbe` | |
| 4: SES request sent; answer and date (one request covers both) | Sent 2026-10-19; review `PENDING`; `SendQuota` `50000.0 14.0 HEALTHY`, so already out of the sandbox | n/a |
| 5a: `deletion-protection` read-back | `debate-dev-tub-audit 400 True` | |
| 5b: branding read-back | Branding id returned; `UseCognitoProvidedValues` `True` | |
| 5c: domain security policy read-back | `ACTIVE 2 TLS_V1_2_2021` at the first read-back; no update needed | |
| 6: cookie keys version and check | `2`; `['current', 'previous'] True` | |
| 8: deploy digest | `debate-dev-tub@sha256:7ddc815bbda13a5e60676abfaa3514f299bb66366ae8661f067b68bb2cbd0e9a` (commit `47bf8a2`) | |
| 8: through CloudFront (code, cache-control) | `200 private, no-store`; all six headers as expected | |
| 8: direct function URL (code, body) | `403` `{"Message":"Forbidden"}`, for `/healthz` and `/` | |
| 8: init durations from `REPORT` lines | 4,115 ms (first environment after the deploy), 1,848 ms; 81–82 MB used | |
| Download: the four carts' totals from the listing block | | |
| Download: the first cart, eight mean-size cards (`Duration`, `Max Memory Used`) | | |
| Download: cart (a), the XML budget (`Duration`, `Max Memory Used`) | | |
| Download: cart (b), the fetch ceiling (`Duration`, `Max Memory Used`) | | |
| Download: cart (c), the refusal check (`Duration`; the message; no file) | | |
| 10: managed login rendered; asset hosts recorded | Rendered; both sign-ins reached the callback; hosts in the table above | n/a |
| 12: IT request sent; confirmed and date | n/a | |
| Landscape pages: the read grant's apply (`0 added, 1 changed`); deploy digest | | |
| Landscape pages: the coach saw the hspolicy26 report and its school view; the `landscape-viewed` lines | | |
| Temporary storage at 10,240 MB: the plan's last line, read by the PM; the apply's line and date | 2026-12-22: 0 to add, 1 to change, 0 to destroy; applied the same | 2026-12-25, in the cut worker's first apply: 17 to add, 4 to change, 0 to destroy, this setting the tub function's only change; applied the same |
| Temporary storage at 10,240 MB: the read-back (`10240 2048 30 Successful`, `10`); on dev, a search with no season and one with `hspolicy25` returned results | `10240 2048 30 Successful`, `10`; both searches returned results | `10240`, `Successful`; the plan left the memory, timeout and concurrency unchanged |
| Cookie keys replaced: the plan's lines, read by the PM; the sitting's date and its `OK` lines | 2026-12-25: 0 to add, 1 to change, 0 to destroy, the cookie-keys parameter alone; `Finished`, the parameter at version 4 | 2026-12-25: 0 to add, 1 to change, 0 to destroy, the cookie-keys parameter alone; every line `OK`, then `Finished`, the parameter at version 4 |
| Cookie keys replaced: the old tab's `302`, a fresh sign-in, the state check's line, the saved plans deleted | 2026-12-25: `302`; signed in from an Incognito window; no cookie key in the current state; the sitting's plan and the 14 older ones deleted | 2026-12-25: `302`; signed in from an Incognito window; no cookie key in the current state; the sitting's plan and `v1-promotion` deleted |

## Rolling back a deploy

The repository keeps the last five images. To go back, point the function at an earlier digest,
read from the repository by an identity that may list it (the deployer cannot):

```bash
export AWS_PROFILE=debate-admin
aws ecr describe-images --region us-east-1 --repository-name debate-dev-tub \
  --query 'reverse(sort_by(imageDetails,&imagePushedAt))[].[imagePushedAt,imageDigest,imageTags[0]]' --output text
```
Then, with the digest you want:

```bash
ROLLBACK_DIGEST='sha256:the-digest-from-the-list'
ACCOUNT=$(aws sts get-caller-identity --profile debate-dev-tub-deployer --query Account --output text)
aws lambda update-function-code --profile debate-dev-tub-deployer --region us-east-1 --function-name debate-dev-tub \
  --image-uri "${ACCOUNT}.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub@${ROLLBACK_DIGEST}" \
  --query LastUpdateStatus --output text
aws lambda wait function-updated --profile debate-dev-tub-deployer --region us-east-1 --function-name debate-dev-tub
curl -sS https://tub.dev.wfbdebate.com/healthz
```
Success looks like `InProgress`, then `{"status":"ok"}`. For prod, the same with prod's names.

**An index rolls back only to a function that reads its format** (`v1-e39-t13`, `v1-e39-t16`,
`v1-e39-t33`). An image built before `v1-e39-t13` reads format 1 alone, one built before `v1-e39-t16`
reads formats 1 and 2, one built before `v1-e39-t33` reads 1 to 3, and one built before `v1-e39-t35`
reads 1 to 4. Pointed at one while `current.json` names an index of a newer format, a new environment
refuses the index and answers every search with *Search is not available right now* until an index
of a format it reads is published, and only an older build writes one. So before you roll back,
check that the digest's image reads the published format, 5 once a weekly run has published one
([Moving the index to format 5](#moving-the-index-to-format-5)) and 4 until then: its tag is the
commit it was built from, and that commit's `search_index.py` names the format it writes, which it
reads with every earlier one.

```bash
cd "$WT"
git fetch origin
ROLLBACK_COMMIT='the-tag-from-the-list'
git show "${ROLLBACK_COMMIT%%-uncommitted-*}:packages/debate_core/src/debate_core/domain/search_index.py" \
  | grep -cE '^SEARCH_INDEX_FORMAT_VERSION: Final = [5-9]$'
```
Success looks like `1`: that image writes format 5 or later and reads format 5, and the rollback is
safe. `0`, or `fatal:` for a commit git does not have, means it reads format 4 at most: do not roll
back to it once the published index is format 5; take it to the PM. While the published index is still
format 4, `[4-9]` in place of `[5-9]` is the check.

## What this runbook deliberately does not do

- **Create a student's account.** That is the coach's `tub users add`, in prod
  ([the accounts guide](../guides/evidence-search-accounts.md)). The dev pool never holds a student, except the
  pilot validation students data-use policy 1.18 allows until the promotion.
- **Publish an index**, except the signed-in journey's two on dev ([J5 and J9](#the-signed-in-journey-on-dev)),
  which put the synthetic seed into dev's index and take it out again. `tub index publish` is
  `v1-e39-t02`'s, under the `EvidenceOperator` profile. The weekly agent run rebuilds the index when the parsed store changed and publishes it to
  dev (`v1-e39-t09`); publishing it to prod is the operator's, with `tub index publish --newest`, as
  [Publishing a pending index by hand](caselist-scheduled-sync.md#publishing-a-pending-index-by-hand)
  says. Both refuse an index that would drop a store's cards, and `--allow-shrink` is the
  operator's alone ([the shrink guard](caselist-scheduled-sync.md#the-shrink-guard), `v1-e39-t14`).
- **Delete superseded index versions.** That is `tub index prune` (`v1-e39-t15`), under the takedown
  profile, as the removal runbook's
  [P4](caselist-removal.md#p4--delete-the-superseded-index-versions-noncurrent-versions-included) runs
  it after a removal and the annual purge's step 5 each September.
- **Turn on access logging, a WAF or a second origin.** The pilot keeps no per-request record of a
  student's address, and CloudFront reaches nothing but the function (ADR-0019 (a) 4).
- **Set up or deploy the cut worker**, `debate-<env>-tub-cut`. That is [its own runbook](cut-worker.md)
  (`v1-e42-t08`), and no step of it deploys the tub.
- **Change the evidence bucket.** Its Block Public Access settings and policy are untouched; the
  function reads through its role.
