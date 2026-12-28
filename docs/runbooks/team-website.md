<!-- docs-index: Standing up the team website's hosting, domains and publisher credentials, and deploying, rolling back or taking down the site -->
# Runbook: team website hosting

How the public Whitefish Bay debate team website is stood up in AWS, how the domains are wired to
it, and how the site is published, rolled back and taken down. Specs:
[`v1-e36-t02-site-hosting`](../../plan_specs/v1/e36-team-website/t02-site-hosting.yaml) (steps 1
to 8) and
[`v1-e36-t05-site-deploy`](../../plan_specs/v1/e36-team-website/t05-site-deploy.yaml) (step 9
onwards). Decision: [ADR-0012](../adr/0012-web-hosting.md). One account and one region:
[ADR-0010](../adr/0010-primary-aws-region.md). Two environments and no third:
[ADR-0013](../adr/0013-two-environments-and-dev-main-promotion.md).

Steps 1 to 9 are the one-time setup, after
[terraform-bootstrap.md](terraform-bootstrap.md). *Deploying the site* onwards is what happens
every time the site changes.

Written for an adult engineer with administrator access to the account. **Every step here is run
by a human operator.** CI has no AWS credentials — the GitHub OIDC plan/apply roles arrive in
`v2-e10-t03` — and an agent session never runs `apply`, buys a domain or edits DNS.

Every permission question below is answered with `aws iam simulate-principal-policy`, which
evaluates the policies **without performing the action**. Never test a deny by attempting the
real call: if the deny has failed, the test itself is the damage.

## What this builds

| | dev | prod |
|---|---|---|
| Site | `https://dev.wfbdebate.com/` — the preview | `https://wfbdebate.com/` — what parents see |
| Also answers | — | `www.wfbdebate.com`, a 301 to the apex |
| Bucket | `debate-dev-site-a7508de8` | `debate-prod-site-a7508de8` |
| Indexable | No — `X-Robots-Tag: noindex, nofollow` from the edge | Yes |
| Publisher permission set | `DebateDevSitePublisher` | `DebateProdSitePublisher` |
| Publisher SSO profile | `debate-dev-site` | `debate-prod-site` |
| Terraform root | `infrastructure/envs/dev` | `infrastructure/envs/prod` |

Both buckets are private: all four block-public-access flags, ACLs disabled, and a policy whose
only `Allow` is `s3:GetObject` for `cloudfront.amazonaws.com` conditioned on that environment's
distribution. There is **no CloudFront access logging** anywhere, so no per-request record of
visitor IP addresses exists (ADR-0012 decision 8).

## Why the applies run as `debate-admin`

Both roots now create an IAM Identity Center permission set, and `DebateMaintainer` is denied
`sso:Create*` by its own guardrail policy — the one that stops a maintainer removing the controls
that separate dev from prod. `DebateMaintainer` is also denied every `debate-prod-*` resource.
So the dev apply and the prod apply both run under `DebateBreakGlassAdmin` (`debate-admin`), and
step 1 confirms that rather than assuming it.

That is a real cost of putting the publisher permission set in the site module, and it is the
right trade: the alternative is publishing prod with break-glass admin every week instead of
once at setup.

## Before you start

**Shell variables**, used by every block below. Quote the email — an unquoted `<...>` placeholder
is a redirection to zsh.

`WT` is the checkout that holds **this task's** Terraform: the task worktree while the task is in
flight, the main clone once it has merged. It is not the same path as the last task's `WT`, and a
stale one is the failure this block exists to catch — `cd` to a directory that no longer exists
leaves you wherever you were, and the next `terraform` command runs against a checkout where
`site.tf` does not exist yet. That looks like `Error: Value for undeclared variable`, and it
happens after `init` has already run somewhere it should not have. A task worktree's path looks
like `.../debate-intelligence-worktrees/v1-e36-t02-site-hosting`.

```bash
WT=/path/to/your/checkout
OWNER_EMAIL='you@example.com'
SSO_USER_NAME='your-identity-center-user-name'

cd "$WT" || { echo "WT does not exist: $WT"; }
test -f infrastructure/envs/dev/site.tf \
  && echo "ok: $(pwd) on branch $(git branch --show-current)" \
  || echo "WRONG CHECKOUT: $(pwd) has no infrastructure/envs/dev/site.tf — fix WT before going on"
```
Success looks like: `ok: <the worktree path> on branch task/v1-e36-t02-site-hosting`. Anything
else, fix `WT` and re-run; do not carry on to the applies.

**Sign in and confirm which identity you are about to apply as.**

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text
```
Success looks like: an ARN containing `AWSReservedSSO_DebateBreakGlassAdmin`.

**The operator-local tfvars**, which are gitignored. They carry the maintainer's email and
Identity Center user name; the second is what makes the publisher permission set usable.

**Use the same `OWNER_EMAIL` as the last apply.** It becomes the `Owner` tag on every taggable
resource in the root through the provider's `default_tags`, so a different value rewrites all of
them — eight resources in prod — and the apply reports a change count far larger than whatever
you actually came to change. The value is not written down in this repository on purpose, so read
it back from what is deployed rather than retyping it from memory:

```bash
AWS_PROFILE=debate-admin aws s3api get-bucket-tagging \
  --bucket debate-prod-site-a7508de8 --query "TagSet[?Key=='Owner'].Value" --output text
```

The block ends with `terraform fmt` because `scripts/terraform_checks.sh` runs
`terraform fmt -check -recursive` over the working tree, and that includes gitignored `.tfvars`.
Unaligned `=` here fails pre-commit on every later commit from this checkout, which is a confusing
thing to debug later.

**Operator command** (expected runtime ~1 min)
Where: `$WT`
```bash
cd "$WT"
for env in dev prod; do
  cat > "infrastructure/envs/$env/owner.auto.tfvars" <<TFVARS
owner                     = "$OWNER_EMAIL"
site_publisher_user_names = ["$SSO_USER_NAME"]
TFVARS
done

terraform fmt infrastructure/envs/dev infrastructure/envs/prod
cat infrastructure/envs/dev/owner.auto.tfvars
```
Success looks like: two lines, the email and the user name, with their `=` aligned, and no output
from `terraform fmt` (nothing left to change). `git status` still reports a clean tree — these
files are gitignored.

`SSO_USER_NAME` is the Identity Center **user name** you sign in to the access portal with, not
your email. Check it against the directory rather than guessing:

```bash
aws identitystore list-users --identity-store-id \
  $(aws sso-admin list-instances --query 'Instances[0].IdentityStoreId' --output text) \
  --query 'Users[].UserName' --output text
```

Skipping this whole block is why an apply stops to ask `Enter a value:` for `var.owner`. Answering
the prompt works for one run, but the value is not recorded anywhere, so the next plan asks again
and `site_publisher_user_names` stays empty — which leaves the publisher permission set with
nobody assigned to it, and step 7 then fails with no obvious cause. Write the files instead of
answering the prompt.

## Step 1 — Confirm the hosted zone exists and is delegated

`wfbdebate.com` is the canonical team domain, registered 2026-09-20. `wfbdebate.org` was the first
choice and could not be registered — three attempts failed, an AWS Support case is open, and the
*If a registration failed* section below has the detail. The environments are wired to the domain
that exists; if `.org` is ever issued it becomes a redirect to `.com`, which is a tfvars change and
an apply, not new code.

Terraform **reads** the hosted zone and never creates or destroys one; a `destroy` that took a zone
with it would strand the domain. A zone whose name servers have not propagated will make the
certificate step in step 3 sit for its full 30-minute timeout, so check first. The loop covers
`.org` as well, so that the day it resolves is visible here.

The `aws sso login` is part of this block on purpose: an expired token fails the two `aws` calls
while `dig` still answers, which reads like a DNS result and is not one.

The registry query keeps `NS` rows only. An answer that holds nothing but the TLD's own SOA means
the registry has no delegation for this name, and reading its TTL as a name server is an easy
mistake to make.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws sso login --sso-session debate

for DOMAIN in wfbdebate.org wfbdebate.com; do
  echo "===== $DOMAIN"

  echo "-- the hosted zone, and the name servers it expects to be delegated to:"
  ZONE_ID=$(aws route53 list-hosted-zones-by-name --dns-name "$DOMAIN" \
    --query "HostedZones[?Name=='${DOMAIN}.'].Id | [0]" --output text)
  if [ "$ZONE_ID" = "None" ] || [ -z "$ZONE_ID" ]; then
    echo "   no hosted zone (expected while a domain is unregistered)"
  else
    echo "   zone: $ZONE_ID"
    aws route53 get-hosted-zone --id "$ZONE_ID" \
      --query 'DelegationSet.NameServers' --output text | tr '\t' '\n' | sed 's/^/   /'
  fi

  echo "-- is it registered at all, and with which name servers?"
  whois "$DOMAIN" 2>/dev/null \
    | grep -iE '^[[:space:]]*(Domain Name|Registrar|Creation Date|Name Server|Domain Status):' \
    | sed 's/^[[:space:]]*/   /' | head -12

  echo "-- what the registry itself publishes (authoritative; no resolver cache in the way):"
  dig +noall +authority +answer NS "$DOMAIN" @$(dig +short NS "${DOMAIN##*.}." | head -1) \
    | awk '$4 == "NS" { print "   " $5 }'

  echo "-- what a public resolver sees:"
  dig +short NS "$DOMAIN" @1.1.1.1 | sed 's/^/   /'
done
```
Success looks like, **for `wfbdebate.com`**: a `whois` block naming a registrar and a creation
date, a zone id, and the **same four `awsdns` name servers** in the zone, the registry and the
public resolver. The registry line is the one that matters — a public resolver can lag it by
minutes, but it cannot be ahead of it.

`wfbdebate.org` is expected to show no hosted zone, no registrar and no delegation, for as long as
its registration keeps failing. That row is here so the day it changes is visible.

Three ways this comes back wrong, and what each means:

| What you see | What it means | What to do |
|---|---|---|
| `whois` says `Domain not found` / `No match` | **The domain is not registered.** It is not a propagation delay; there is nothing to propagate | Register it, or check whether the purchase completed — see the block below. Nothing in step 3b or step 5 can work for that name |
| `whois` names a registrar, but the registry line is empty | Registered; the delegation has not been published yet. Same-day registration can take a few hours | Wait and re-run |
| The registry's name servers differ from the zone's | The registrar points somewhere else | Fix the name-server list in the registrar's console — an operator step, never Terraform — then re-run |

**Do not run step 3b or step 5 for a domain whose registry line is still empty**: the certificate
wait will sit for its full 30 minutes and then fail the apply. Step 3a needs no DNS at all and can
be run meanwhile, which is the point of it being a separate step.

If a domain was bought through Route 53 and has not appeared, the registration may still be
running or may have failed. The Route 53 Domains API lives only in `us-east-1`.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin

echo "== domains this account holds"
aws route53domains list-domains --region us-east-1 \
  --query 'Domains[].{Name:DomainName,Expiry:Expiry,AutoRenew:AutoRenew}' --output table

echo "== recent registration operations and how they ended"
aws route53domains list-operations --region us-east-1 \
  --query 'Operations[?Type==`REGISTER_DOMAIN`].{Domain:DomainName,Status:Status,Submitted:SubmittedDate,Message:Message}' \
  --output table
```
Success looks like: both domains listed, and every `REGISTER_DOMAIN` operation `SUCCESSFUL`. A
`FAILED` operation carries the reason in `Message`; an `IN_PROGRESS` one just needs time. A domain
that appears in neither list was never bought from this account.

### If a registration failed

`wfbdebate.org` failed this way three times on 2026-09-20, the first of them 0.9 seconds after it
was submitted and two seconds after `wfbdebate.com` succeeded with the same contacts, with only the
generic "Contact AWS Support" message. A failure that fast, on an account and contacts that had
just worked, is not the contact data — check the name is still free and try once more before
opening a case, which is what happened here.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin
aws route53domains check-domain-availability --region us-east-1 \
  --domain-name wfbdebate.org --query Availability --output text
```
Success looks like: `AVAILABLE`. `UNAVAILABLE` means someone else has taken it since — stop and
re-decide the canonical name; do not keep retrying.

The retry itself is easiest in the **Route 53 console** (*Registered domains → Register domains*),
which fills the contact panel from your account and keeps the details off your disk entirely.

The CLI version reuses the contacts from the domain that *did* register, without printing them.
They are a person's name, address, phone and email, so the temp file is mode 600 and is removed
on the way out.

**Operator command** (expected runtime ~2 min to submit, up to ~15 min to complete)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin

CONTACTS=$(mktemp -t wfbdebate-register) && chmod 600 "$CONTACTS"
trap 'rm -f "$CONTACTS"' EXIT

aws route53domains get-domain-detail --region us-east-1 --domain-name wfbdebate.com \
  --query '{AdminContact:AdminContact,RegistrantContact:RegistrantContact,TechContact:TechContact}' \
  --output json > "$CONTACTS"

aws route53domains register-domain --region us-east-1 \
  --cli-input-json "file://$CONTACTS" \
  --domain-name wfbdebate.org \
  --duration-in-years 1 \
  --auto-renew \
  --privacy-protect-admin-contact \
  --privacy-protect-registrant-contact \
  --privacy-protect-tech-contact \
  --query OperationId --output text
```
This **spends money** (about $12 for a year of `.org`) and is a mutating call: run it yourself, not
from an agent session. Explicit flags win over the values in `--cli-input-json`, which is what lets
the file carry only the three contacts.

Then watch the operation it printed:

```bash
export AWS_PROFILE=debate-admin
aws route53domains get-operation-detail --region us-east-1 \
  --operation-id <the-operation-id> \
  --query '{Status:Status,Message:Message}' --output json
```
Success looks like `"Status": "SUCCESSFUL"`, usually within a few minutes. Route 53 creates the
hosted zone for you; re-run step 1 and the registry line should fill in shortly afterwards.

If it reports `FAILED` a second time, stop retrying: open the AWS Support case the message points
at, and decide whether to wait for it or to make the domain you already have the canonical name.

That is what happened here: `wfbdebate.org` failed three times on 2026-09-20 (`4cb18c5e…` at
12:11:28, `f79d71d2…` at 13:03:20, `cc87fa96…` at 13:04:26, all CDT, each in under a second). The
successful `wfbdebate.com` registration took **10 minutes 12 seconds**, and `credencesports.com`
before it took 11 minutes — a registration that reaches the registry takes minutes, so a
sub-second failure never left Amazon Registrar. A Support case is open. The canonical name moved
to `wfbdebate.com`, which cost only two `terraform.tfvars` files and some prose, because nothing in
the modules or their 16 tests depends on which name is canonical.

Changing name servers at a registrar is a manual step in the registrar's console. It is not
Terraform's job and never an agent's.

## Step 2 — Confirm `debate-admin` can apply and `DebateMaintainer` cannot

The premise of the previous section, checked rather than assumed. `simulate-principal-policy`
evaluates the policies without performing anything.

**Operator command** (expected runtime ~2 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin

MAINTAINER=$(aws iam list-roles \
  --query 'Roles[?starts_with(RoleName, `AWSReservedSSO_DebateMaintainer`)].Arn' --output text)
echo "simulating: $MAINTAINER"

echo "== Identity Center writes (expect explicitDeny: this is why applies run as debate-admin)"
aws iam simulate-principal-policy --policy-source-arn "$MAINTAINER" \
  --action-names sso:CreatePermissionSet sso:PutInlinePolicyToPermissionSet \
                 sso:CreateAccountAssignment sso:ProvisionPermissionSet \
  --resource-arns '*' \
  --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table

echo "== the prod site bucket (expect explicitDeny)"
aws iam simulate-principal-policy --policy-source-arn "$MAINTAINER" \
  --action-names s3:PutObject s3:DeleteObject \
  --resource-arns "arn:aws:s3:::debate-prod-site-a7508de8/index.html" \
  --query 'EvaluationResults[].{Action:EvalActionName,Resource:EvalResourceName,Decision:EvalDecision}' \
  --output table

echo "== the dev site bucket (expect allowed)"
aws iam simulate-principal-policy --policy-source-arn "$MAINTAINER" \
  --action-names s3:PutObject s3:DeleteObject \
  --resource-arns "arn:aws:s3:::debate-dev-site-a7508de8/index.html" \
  --query 'EvaluationResults[].{Action:EvalActionName,Resource:EvalResourceName,Decision:EvalDecision}' \
  --output table
```
Success looks like: `explicitDeny` on every Identity Center action and on the prod bucket;
`allowed` on the dev bucket. An `allowed` against `debate-prod-*` means the environment boundary
ADR-0010 rests on is gone — stop and fix `infrastructure/bootstrap/organization/identity.tf`
before applying anything.

One resource ARN per call, as in [terraform-bootstrap.md](terraform-bootstrap.md) step 5: with
several at once the top-level decision is a roll-up and the resource name comes back as the
policy's own variable pattern.

## Step 3 — Apply dev

Two applies, deliberately. The first brings the site up on its CloudFront domain with no
certificate, which proves the bucket, the distribution, the function and the headers before DNS
is in the picture at all. The second adds the preview host.

If step 1 showed the delegation already settled, you can skip straight to 3b — but 3a costs five
minutes and makes a failure in 3b much easier to read.

### 3a — Without the domain

**Operator command** (expected runtime ~8 min; a CloudFront distribution takes several minutes to
create)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/dev init
terraform -chdir=infrastructure/envs/dev apply -var 'site_domain_names=[]'
```
Read the plan before approving. It should create the site bucket and its configuration resources,
one origin access control, one CloudFront Function, one response headers policy, one distribution,
and the `DebateDevSitePublisher` permission set with its inline policy and one assignment —
**no ACM certificate and no Route 53 records**. Success looks like `Apply complete!` and a
`site_url` output ending in `.cloudfront.net/`.

```bash
DEV_CF=$(terraform -chdir=infrastructure/envs/dev output -raw site_distribution_domain_name)
echo "$DEV_CF"
```

### 3b — With the preview host

**Operator command** (expected runtime ~10 min, most of it waiting for ACM and the distribution
update; the certificate wait times out at 30 min)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/dev apply
```
The plan adds an ACM certificate for `dev.wfbdebate.com`, its validation record, the validation
wait, two alias records (A and AAAA) and an update to the distribution's aliases and certificate.
Success looks like `Apply complete!` and `site_url = "https://dev.wfbdebate.com/"`.

If it fails with a certificate timeout, the zone's name servers have not propagated: go back to
step 1, wait, and re-run this same command. The apply is idempotent; nothing is lost.

## Step 4 — Confirm dev is private, encrypted in transit, and not indexable

Nothing is deployed into the bucket yet — `v1-e36-t05-site-deploy` does that — so a 404 from the
site's own error page is the expected answer for a page. What matters here is *how* it answers.

**Operator command** (expected runtime ~2 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin

echo "== public access block (expect four times True)"
aws s3api get-public-access-block --bucket debate-dev-site-a7508de8 \
  --query PublicAccessBlockConfiguration --output table

echo "== a direct S3 object URL (expect AccessDenied)"
curl -s "https://debate-dev-site-a7508de8.s3.us-east-1.amazonaws.com/index.html" | head -5

echo "== http:// must redirect to https:// (expect 301 and a https:// location)"
curl -sSI "http://dev.wfbdebate.com/" | sed -n '1p;/^[Ll]ocation:/p'

echo "== the preview must not be indexable (expect x-robots-tag: noindex, nofollow)"
curl -sSI "https://dev.wfbdebate.com/" | tr 'A-Z' 'a-z' \
  | grep -E 'strict-transport-security|content-security-policy|x-content-type-options|x-frame-options|referrer-policy|permissions-policy|x-robots-tag'
```
Success looks like: `True` four times; `<Error><Code>AccessDenied</Code>` from the S3 URL; a
`301` with an `https://` location; and all seven headers present, including
`x-robots-tag: noindex, nofollow`.

A `200` from the direct S3 URL means the bucket is public — stop and do not apply prod.

**Before the first deploy, expect `403` where this says `404`.** The distribution maps both 403 and
404 to `/404.html`, but until `v1-e36-t05-site-deploy` has put the site in the bucket that page
does not exist either, so CloudFront cannot serve the custom error page and returns the original
status. Confirm the mapping is configured rather than inferring it from a response:

```bash
export AWS_PROFILE=debate-admin
aws cloudfront get-distribution-config --id <the distribution id> \
  --query 'DistributionConfig.{Logging:Logging.Enabled,CustomErrors:CustomErrorResponses.Items[].{Code:ErrorCode,Response:ResponseCode,Page:ResponsePagePath},MinTLS:ViewerCertificate.MinimumProtocolVersion,DefaultCert:ViewerCertificate.CloudFrontDefaultCertificate}' \
  --output json
```
Success looks like `"Logging": false`, both error codes mapped to `/404.html`, and — while the
distribution is still on the CloudFront domain — `"MinTLS": "TLSv1"` with
`"DefaultCert": true`. That `TLSv1` is AWS's, not ours: it is forced on any distribution using the
CloudFront default certificate, and it becomes `TLSv1.2_2021` in step 3b when the ACM certificate
is attached (ADR-0012 consequences).

## Step 5 — Apply prod

Same shape, one root along. This one also creates the `.com` redirect distribution and its
certificate.

**Operator command** (expected runtime ~15 min; two CloudFront distributions and two certificates)
Where: `$WT`
```bash
cd "$WT"
export AWS_PROFILE=debate-admin
terraform -chdir=infrastructure/envs/prod init
terraform -chdir=infrastructure/envs/prod apply
```
Read the plan. It should create the prod site bucket and its configuration, the site distribution
with aliases `wfbdebate.com` and `www.wfbdebate.com`, a certificate covering both, four alias
records, and the `DebateProdSitePublisher` permission set. It must **not** create a hosted zone.

It also must **not** create anything from the `domain_redirect` module: `redirect_domain_names` is
empty while there is only one registrable domain. That module is built and tested and waiting —
if `wfbdebate.org` is ever issued, uncomment the two lines at the bottom of
`envs/prod/terraform.tfvars` and re-apply, and the `.org` names will 301 to their `.com`
equivalents.

Success looks like `Apply complete!` and `site_url = "https://wfbdebate.com/"`.

To go out on the CloudFront domain first, as in 3a:

```bash
terraform -chdir=infrastructure/envs/prod apply -var 'site_domain_names=[]' -var 'redirect_domain_names=[]'
```

Both have to be emptied together: a redirect with no canonical host to point at is refused by a
`check` block in `site.tf`.

## Step 6 — Confirm prod, and that every other spelling lands on the apex

**Operator command** (expected runtime ~3 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin

echo "== public access block (expect four times True)"
aws s3api get-public-access-block --bucket debate-prod-site-a7508de8 \
  --query PublicAccessBlockConfiguration --output table

echo "== a direct S3 object URL (expect AccessDenied)"
curl -s "https://debate-prod-site-a7508de8.s3.us-east-1.amazonaws.com/index.html" | head -5

echo "== every other name must 301 to https://wfbdebate.com/"
for URL in http://wfbdebate.com/ https://www.wfbdebate.com/; do
  printf '%-32s ' "$URL"
  curl -sSI "$URL" | tr 'A-Z' 'a-z' | awk '/^http\//{code=$2} /^location:/{loc=$2} END{print code, loc}'
done

echo "== the canonical host answers, with the headers, and is indexable"
curl -sSI "https://wfbdebate.com/" | tr 'A-Z' 'a-z' \
  | grep -E 'strict-transport-security|content-security-policy|x-content-type-options|x-frame-options|referrer-policy|permissions-policy|x-robots-tag'

echo "== and that a deep link keeps its path through the www redirect"
curl -sSI "https://www.wfbdebate.com/parents/faq/" | tr 'A-Z' 'a-z' | sed -n '1p;/^location:/p'
```
Success looks like: `True` four times; `AccessDenied` from the S3 URL; `301` with
`https://wfbdebate.com/` from both other spellings; six headers on the canonical host with **no**
`x-robots-tag`; and the deep link redirecting to `https://wfbdebate.com/parents/faq/`, path
intact.

`curl` may report a TLS error on a name for a minute or two after the apply, while CloudFront
finishes rolling the certificate out. Re-run before treating it as a failure.

## Step 7 — Add the two publisher SSO profiles

These are what `v1-e36-t05-site-deploy` deploys with. They assume a permission set that can do
six things: list, read, write and delete objects in its own site bucket, create an invalidation
on its own distribution, and read that invalidation's progress. The sixth was added in step 9;
if this runbook was followed before that step existed, do step 9 now.

**Operator command** (expected runtime ~3 min)
Where: your Mac, in `~/.aws/config`
```ini
[profile debate-dev-site]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateDevSitePublisher
region = us-east-1
output = json

[profile debate-prod-site]
sso_session = debate
sso_account_id = <account-id>
sso_role_name = DebateProdSitePublisher
region = us-east-1
output = json
```
Then:
```bash
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-dev-site  --query Arn --output text
aws sts get-caller-identity --profile debate-prod-site --query Arn --output text
```
Success looks like: two ARNs containing `AWSReservedSSO_DebateDevSitePublisher` and
`AWSReservedSSO_DebateProdSitePublisher`. A failure here usually means
`site_publisher_user_names` was empty when the root was applied — put your Identity Center user
name in `owner.auto.tfvars` and re-apply.

## Step 8 — Confirm the publishers are least-privilege

Again with `simulate-principal-policy`, never by attempting the action — one of these is a write
into the *other* environment's bucket.

**Operator command** (expected runtime ~3 min)
Where: your Mac, anywhere
```bash
export AWS_PROFILE=debate-admin

for ENV in dev prod; do
  case "$ENV" in
    dev)  PERMISSION_SET=DebateDevSitePublisher;  OTHER=prod ;;
    prod) PERMISSION_SET=DebateProdSitePublisher; OTHER=dev ;;
  esac
  ROLE=$(aws iam list-roles \
    --query "Roles[?starts_with(RoleName, \`AWSReservedSSO_${PERMISSION_SET}\`)].Arn" --output text)
  echo "===== $ENV publisher: $ROLE"

  echo "-- its own bucket (expect allowed)"
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
    --action-names s3:GetObject s3:PutObject s3:DeleteObject \
    --resource-arns "arn:aws:s3:::debate-${ENV}-site-a7508de8/index.html" \
    --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table

  echo "-- the other environment's bucket (expect implicitDeny)"
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
    --action-names s3:GetObject s3:PutObject s3:DeleteObject \
    --resource-arns "arn:aws:s3:::debate-${OTHER}-site-a7508de8/index.html" \
    --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table

  echo "-- the evidence and state buckets, and IAM (expect implicitDeny throughout)"
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
    --action-names s3:GetObject \
    --resource-arns "arn:aws:s3:::debate-${ENV}-tfstate-a7508de8/envs/${ENV}/terraform.tfstate" \
    --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
    --action-names iam:CreateAccessKey cloudfront:CreateDistribution sso:CreatePermissionSet \
    --resource-arns '*' \
    --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table
done
```
Success looks like: `allowed` only against the publisher's own site bucket; `implicitDeny`
everywhere else, including the other environment's bucket, the Terraform state bucket, IAM and
CloudFront management.

`implicitDeny` rather than `explicitDeny` is correct here and is the stronger result to read:
the policy is a short allow-list, so anything not on the list is denied by having never been
granted.

Run this step again after step 9, which adds `cloudfront:GetInvalidation`. Everything above
should read the same except that one action on the publisher's own distribution.

The publisher cannot read Terraform state, which is why `scripts/site_deploy.sh` uses two
profiles: `terraform output` runs under `debate-<env>` (or `debate-admin`, via
`SITE_TERRAFORM_PROFILE`) and everything else under `debate-<env>-site`.

## Step 9 — Let a deploy confirm its invalidation finished

Added by [`v1-e36-t05-site-deploy`](../../plan_specs/v1/e36-team-website/t05-site-deploy.yaml).
`v1-e36-t02` granted `cloudfront:CreateInvalidation` and not `cloudfront:GetInvalidation`, so
`aws cloudfront wait invalidation-completed` was an `AccessDenied` and a deploy could start an
invalidation but never say whether the edge had actually picked the new files up.

That confirmation is not a convenience. `docs/policies/website-publishing.md` promises that
something published about a student comes down **within 24 hours** of a request, and "down"
means gone from the edge caches, not gone from the bucket. So the policy gains one read action,
on the one distribution the publisher may already invalidate.

**Apply from a checkout whose configuration covers everything already in the root.** Both env
roots are shared by every task that touches infrastructure, and `terraform` deletes what it has in
state but not in configuration. A branch cut before another task's resources were applied will
therefore plan to **destroy** them. `v1-e29-t03-evidence-buckets` applied fifteen evidence-store
resources to each root on 2026-09-20, so an apply from a branch without `evidence_store.tf` plans
fifteen destroys (and then fails, because the bucket and the KMS key carry `prevent_destroy`).
Rebase onto a `dev` that contains the other work before applying, and read the plan's counts
rather than trusting the branch.

`terraform output` is not affected: it reads state, not configuration, so a deploy works from any
checkout.

**Recreate `owner.auto.tfvars` first.** It is gitignored, so it exists only in the checkout it
was written in — a fresh worktree or a fresh clone does not have it. `site_publisher_user_names`
defaults to `[]`, so an apply without it **destroys the account assignment** that makes
`debate-dev-site` and `debate-prod-site` assumable, and the only visible symptom is a prompt for
`var.owner`. The *Before you start* block above writes both files; do that now if `ls
infrastructure/envs/dev/owner.auto.tfvars` says it is missing.

The identity line should print an ARN containing `AWSReservedSSO_DebateBreakGlassAdmin`. The init
uses `-reconfigure` because `scripts/terraform_checks.sh` inits these roots with
`-backend=false`, and a real plan against that leftover configuration does not reach the remote
state.

**Operator command** (expected runtime ~6 min, mostly waiting on two applies)
Where: `$WT`, with `WT` set to the checkout holding this change
```bash
cd "$WT"
test -f infrastructure/envs/dev/owner.auto.tfvars \
  && test -f infrastructure/envs/prod/owner.auto.tfvars \
  && echo "ok: both tfvars present" \
  || echo "STOP: write owner.auto.tfvars first (see 'Before you start')"

export AWS_PROFILE=debate-admin
aws sso login --sso-session debate
aws sts get-caller-identity --query Arn --output text

for env in dev prod; do
  terraform -chdir="infrastructure/envs/$env" init -reconfigure -input=false
  terraform -chdir="infrastructure/envs/$env" apply
done
```
Success looks like: one plan per environment whose **only** substantive change is
`module.site.aws_ssoadmin_permission_set_inline_policy.site_publisher[0]`, with the diff adding
`cloudfront:GetInvalidation` beside `cloudfront:CreateInvalidation`. The permission set's
description changes too.

The count itself depends on your tfvars. With an unchanged `OWNER_EMAIL` it is `1 to change`; with
a different one every taggable resource in the root picks up a new `Owner` tag and prod reports
`9 changed` (eight tag updates plus the policy). Both are benign, but only one of them is what you
asked for, so read the resource names. **Anything else in the plan, above all a destroy of
`aws_ssoadmin_account_assignment.site_publishers`, means the tfvars are missing: answer `no` and
fix them.**

After this, an apply from any branch that predates it **reverts** `cloudfront:GetInvalidation`,
because that branch's `modules/static_site` still grants five actions. The symptom appears much
later and nowhere near the cause: a deploy uploads the whole site and then fails on the wait with
`AccessDenied`, so the files are in the bucket and nobody can confirm the edge is serving them.

**The plan's counts do not catch this.** A revert of a shared module reads as `1 to change` —
which is exactly what an intended edit reads as. The counts catch a stale branch that is about to
*destroy* something; only reading the diff body for that one resource catches a stale branch that
is about to *undo* something. So on any apply that touches
`aws_ssoadmin_permission_set_inline_policy.site_publisher`, read the JSON in the diff and count
the actions: six, including `cloudfront:GetInvalidation`. Five means the branch is behind — stop,
rebase, re-plan.

Then pick up the new policy in your publisher sessions and prove the widening is exactly one
action wide:

**Operator command** (expected runtime ~2 min)
Where: your Mac, anywhere
```bash
aws sso logout
aws sso login --sso-session debate

export AWS_PROFILE=debate-admin
for ENV in dev prod; do
  case "$ENV" in
    dev)  PERMISSION_SET=DebateDevSitePublisher;  OTHER=prod ;;
    prod) PERMISSION_SET=DebateProdSitePublisher; OTHER=dev ;;
  esac
  ROLE=$(aws iam list-roles \
    --query "Roles[?starts_with(RoleName, \`AWSReservedSSO_${PERMISSION_SET}\`)].Arn" --output text)
  OWN=$(aws cloudfront list-distributions \
    --query "DistributionList.Items[?Comment starts_with(@, 'debate-${ENV}-site')].ARN | [0]" --output text)
  OTHER_ARN=$(aws cloudfront list-distributions \
    --query "DistributionList.Items[?Comment starts_with(@, 'debate-${OTHER}-site')].ARN | [0]" --output text)
  echo "===== $ENV publisher"
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
    --action-names cloudfront:CreateInvalidation cloudfront:GetInvalidation \
    --resource-arns "$OWN" \
    --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table
  aws iam simulate-principal-policy --policy-source-arn "$ROLE" \
    --action-names cloudfront:GetInvalidation cloudfront:CreateDistribution cloudfront:UpdateDistribution \
    --resource-arns "$OTHER_ARN" \
    --query 'EvaluationResults[].{Action:EvalActionName,Decision:EvalDecision}' --output table
done
```
Success looks like: `allowed` for both invalidation actions on the publisher's **own**
distribution, and `implicitDeny` for everything against the other environment's. `aws sso logout`
matters: a cached session carries the old policy, and a deploy that skips it fails on the wait
with an `AccessDenied` that the console will contradict.

## Deploying the site

One script, `scripts/site_deploy.sh`, publishes one environment:

```bash
scripts/site_deploy.sh dev
scripts/site_deploy.sh prod
scripts/site_deploy.sh dev --dry-run
```

It builds `site/` with that environment's `SITE_ENV` and `SITE_URL`, writes `site/out/version.json`
with the commit sha, syncs the export into the environment's bucket (a year of cache for the
hashed `_next/static` assets, `no-cache` for everything else, `--delete` so a removed page leaves
the bucket), then creates a CloudFront invalidation **and waits for it to finish**.

It uses two profiles per environment, because the publisher cannot read Terraform state:
`terraform output` runs as `debate-<env>` and everything else as `debate-<env>-site`. Override
either with `SITE_TERRAFORM_PROFILE` or `SITE_PUBLISHER_PROFILE`; if a maintainer profile cannot
read a root's state, `SITE_TERRAFORM_PROFILE=debate-admin` is the answer.

**Only a human runs this.** No CI job and no agent session has the credentials, and until the
keyless deploys of `v2-e10-t03` exist, that is what keeps an unreviewed page about a student from
reaching the public through a merge.

The Terraform read needs the root to be initialised in *this* checkout, which a fresh clone or a
new worktree is not: run `terraform -chdir=infrastructure/envs/<env> init -reconfigure` once
there. Use `-reconfigure`: `scripts/terraform_checks.sh` (and pre-commit) init these roots with
`-backend=false`, and a read against that leftover configuration never reaches the remote state.

A deploy needs neither `owner.auto.tfvars` nor a branch whose configuration matches the root:
`terraform output` reads state. Only an apply needs both.

Prod is refused unless the checkout is **clean**, on **main**, and **equal to `origin/main`**
(ADR-0013). `--dry-run` runs that guard and the build, and makes no `aws s3` or `aws cloudfront`
call at all — so rehearse on dev, not on prod: a prod dry run from a task branch is refused for
the same reason a prod deploy is.

### The deploy worktrees

Deploys run from two worktrees kept for nothing else: `dev-preview`, detached at `origin/dev`, and
`prod-deploy`, on `main`. Never deploy by switching the main clone off `dev`: the weekly caselist
sync agent runs a script from the main clone's working tree until `v1-e34-t10` moves it out, so
whatever branch the main clone is on at 06:00 on Wednesday is what that agent runs.

The paths below are the operator's Mac: the main clone and, beside it,
`debate-intelligence-worktrees/`, the folder `scripts/task` puts task worktrees in.

**One-time setup.** Skip it if `git worktree list` already shows both worktrees.

**Operator command** (expected runtime ~1 min)
Where: the main clone
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence
git fetch origin
git worktree add --detach ../debate-intelligence-worktrees/dev-preview origin/dev
git worktree add ../debate-intelligence-worktrees/prod-deploy main
terraform -chdir=../debate-intelligence-worktrees/dev-preview/infrastructure/envs/dev init -reconfigure
terraform -chdir=../debate-intelligence-worktrees/prod-deploy/infrastructure/envs/prod init -reconfigure
```
Success looks like: `git worktree list` shows `dev-preview` with `(detached HEAD)` and
`prod-deploy` with `[main]`, and both inits end `Terraform has been successfully initialized!`.
`git worktree add ... main` fails if `main` is already checked out somewhere else; that other
checkout is the one to stop using. The local `main` it starts from may be behind `origin/main`;
every prod deploy below pulls before it builds.

**Every deploy** moves its worktree to the commit first, then installs the site's dependencies,
every time rather than once per clone. A pull can bring a new dependency, and `next build`
type-checks the tests as well as the pages, so a `node_modules` installed before the pull fails the
build on a test-only package. That is how the first attempt at the 2026-10-01 prod deploy stopped
(see [What to record](#what-to-record)). `--frozen-lockfile` installs exactly what
`site/pnpm-lock.yaml` names and never rewrites it, so the checkout stays clean for the prod guard.

A change to the site's content, pages or assets alone does not wait for a promotion: the
**site lane** takes it from a `site/<slug>` branch of `main` to prod the same day, with these same
deploy blocks run from that branch and then from `prod-deploy`. Every command is in the coach's
guide, [Publish a change](../guides/coach-website-editing.md#publish-a-change). A rollback of a
site-only change can go the same way: the revert is a site-only change.

### The order, every time

1. deploy dev;
2. smoke-check dev, and look at it on a phone;
3. merge the promotion PR (`dev` → `main`);
4. deploy prod from a clean `main`;
5. smoke-check prod with `--expect-sha`;
6. record it below.

### Before a prod deploy: the build has to be clean

A prod build fails on anything the content guard treats as an error — a `[[TBD]]` marker, an
unreviewed name, an email that is not in the allowlist, an image with no consent entry. A dev
build prints the same problems and carries on, so the preview can be reviewed with its gaps
visible.

**That failure is a precondition, not an obstacle.** Fill the fact in and commit it; do not
deploy prod around it. Check before you start, against the `dev` head you mean to promote:

**Operator command** (expected runtime ~1 min)
Where: the `dev-preview` worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch --detach origin/dev
pnpm --dir site install --frozen-lockfile
SITE_ENV=prod SITE_URL=https://wfbdebate.com pnpm --dir site build
```
Success looks like: the build completes and writes `site/out/`. A failure names the file and the
line: fix the copy, commit, and run it again.

### Deploy the dev preview

**Operator command** (expected runtime ~4 min, most of it the invalidation)
Where: the `dev-preview` worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch --detach origin/dev
pnpm --dir site install --frozen-lockfile
aws sso login --sso-session debate
scripts/site_deploy.sh dev
```
Success looks like: the bucket, distribution and URL it read from Terraform; a clean build; the
`version.json` it wrote; four `aws s3 sync` passes (the hashed assets, the pages, the calendar
file as `text/calendar`, and a final pass that deletes stale assets); and `Deployed <sha> to dev:
https://dev.wfbdebate.com`. Paste the last 20 lines back into the session.

To preview a task branch before it merges, run the same block from that task's worktree without
the `git fetch` and `git switch` lines. The next deploy from `dev-preview` puts the preview back on
the `dev` head.

### Smoke-check the dev preview

**Operator command** (expected runtime ~1 min)
Where: the worktree you just deployed from
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
uv run scripts/site_smoke.py --env dev --url https://dev.wfbdebate.com \
  --expect-sha "$(git rev-parse HEAD)"
```
Success looks like: `All N checks passed.` — every page in the sitemap at 200, the `http://`
redirect, six security headers, `X-Robots-Tag: noindex` on every page, a `robots.txt` that
disallows everything, and `version.json` naming the commit you just deployed.

Then open `https://dev.wfbdebate.com/` on a phone and read it as a parent would. The smoke check
cannot tell you whether the copy is right, and that is the part that matters most.

### Deploy prod

After the promotion PR (`dev` → `main`) has merged. The dependency install comes after the pull,
for the reason given under [The deploy worktrees](#the-deploy-worktrees).
`git status --porcelain` must print nothing.

**Operator command** (expected runtime ~5 min)
Where: the `prod-deploy` worktree, on `main` (not the main clone, not a task worktree)
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
pnpm --dir site install --frozen-lockfile
git status --porcelain
aws sso login --sso-session debate
scripts/site_deploy.sh prod
uv run scripts/site_smoke.py --env prod --url https://wfbdebate.com \
  --expect-sha "$(git rev-parse HEAD)"
```
Success looks like: `clean, on main, and equal to origin/main.`, a clean prod build, the four
syncs, an invalidation that completes, and then `All N checks passed.` — with **no**
`X-Robots-Tag` on prod and a `robots.txt` that allows crawling.

A refusal here is the guard working. `prod refused: on branch 'dev', not main` means the block ran
somewhere other than `prod-deploy`; `HEAD ... is not origin/main` means the pull did not run or did
not fast-forward. The guard cannot tell that the promotion has merged: run before it, the block
republishes the `main` already live. `git log -1 --oneline` after the pull should name the
promotion's merge.

The deploy's first line, and the line under `Deployed`, say whether the footer has the
[Debater login link](#the-debater-login-link). This block follows the switch saved in
`site/content/site.yaml`, so nothing has to be added to it.

### The Debater login link

The footer of every page can carry one link to the tub, the team's evidence site:
"Debater login (for team members, opens a separate site)". On prod it opens
`https://tub.wfbdebate.com/`, and on the dev preview `https://tub.dev.wfbdebate.com/`. Both addresses
and the words are in `site/content/site.yaml`. It is a plain link: no page of the website sends
anything to the tub (`v1-e37-t19`,
[ADR-0021](../adr/0021-students-cut-a-card-on-the-tub.md) (8)).

Two things decide whether it is there. Off, neither the words nor the address is in the site.

| | What it does |
|---|---|
| **The switch**, `showInFooter` under `debaterLogin` in `site/content/site.yaml` | Saved in the repository, `true` or `false`. Every deploy follows it. It is `false` until the coach changes it |
| **The command**, `SITE_DEBATER_LOGIN=on` or `=off` in front of `scripts/site_deploy.sh` | Wins over the switch, on or off, for that one deploy. It is saved nowhere |

Every deploy says, as its first line and again under `Deployed`, whether the link is on and which of the
two decided. When they differ it adds
`The switch in site/content/site.yaml differs: the next deploy without SITE_DEBATER_LOGIN is off.` (or
`is on.`).

**When to turn it on.** On the day of the first debater's grant, after the grants work: a debater has
signed in at `https://tub.wfbdebate.com/` and searched. Not before that day. Until then a debater can
open the address directly. `v1-e37-t19` and `v1-e37-t21` have to be on `main` first, by an ordinary
promotion.

**Look at it on the dev preview first.** Run the block under
[Deploy the dev preview](#deploy-the-dev-preview) with this as its last line:

```bash
SITE_DEBATER_LOGIN=on scripts/site_deploy.sh dev
```

**Turn it on.** Two steps. The first puts the link on the site in minutes, without waiting for a merge.
The second saves it.

**Step 1: deploy with the command.**

**Operator command** (expected runtime ~5 min)
Where: the `prod-deploy` worktree, on `main`
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
pnpm --dir site install --frozen-lockfile
git status --porcelain
aws sso login --sso-session debate
SITE_DEBATER_LOGIN=on scripts/site_deploy.sh prod
uv run scripts/site_smoke.py --env prod --url https://wfbdebate.com \
  --expect-sha "$(git rev-parse HEAD)"
curl -s https://wfbdebate.com/ | grep -o 'https://tub[a-z.]*/' | sort -u
```
Success looks like: what [Deploy prod](#deploy-prod) shows, and also
`Debater login link: on. Every page of this build has it. SITE_DEBATER_LOGIN on the command decided that.`
under the `Deployed` line. While the switch is still `false`, the next line says that it differs. The smoke
check still ends `All N checks passed.`, and the last command prints one line,
`https://tub.wfbdebate.com/`.

**Check it as a debater who is signed out.**

1. Open a new private window, so that no earlier sign-in counts, and go to `https://wfbdebate.com/`.
2. The header is as it was. In the footer, under the Instagram link, is
   "Debater login (for team members, opens a separate site)".
3. Click it. The tub's sign-in opens, asking for a username, and the address bar starts with
   `https://auth.tub.wfbdebate.com/`. That is the check. There is no need to sign in.
4. Open `https://wfbdebate.com/schedule/` in the same window. The link is in that footer too.

If the click shows an error, or the tub's search page with no sign-in, take the link off again and
report it. In a window that is not private, a debater who is already signed in goes straight to the
search page, which is right.

**Step 2: save the switch**, the same day if you can. In `site/content/site.yaml`, under `debaterLogin:`,
change `showInFooter: false` to `showInFooter: true`. It is one word, and no test or other file changes with
it. Take it to prod by the site lane, [Publish a change](../guides/coach-website-editing.md#publish-a-change),
with that guide's commands exactly as they are. Success looks like:
`Debater login link: on. Every page of this build has it. The switch in site/content/site.yaml decided that.`
From then on every deploy keeps the link, with nothing added to its command.

Until that change is on `main`, any prod deploy without `SITE_DEBATER_LOGIN=on` takes the link off again,
and its first line says `off`. Type the setting on the same line as the script and do not `export` it: an
exported setting stays for everything run later in that window.

**Take it off.** Nobody loses access to the tub. To take it off for good, **both** steps are needed:

1. Deploy with `SITE_DEBATER_LOGIN=off`, the block below. The link is gone in minutes.
2. Change `showInFooter` back to `false`, by the site lane as in step 2 above. Without this, the next deploy
   puts the link back.

If there is no hurry, step 2 alone is enough: its own prod deploy takes the link off.

**Operator command** (expected runtime ~5 min)
Where: the `prod-deploy` worktree, on `main`
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
pnpm --dir site install --frozen-lockfile
git status --porcelain
aws sso login --sso-session debate
SITE_DEBATER_LOGIN=off scripts/site_deploy.sh prod
uv run scripts/site_smoke.py --env prod --url https://wfbdebate.com \
  --expect-sha "$(git rev-parse HEAD)"
curl -s https://wfbdebate.com/ | grep -o 'https://tub[a-z.]*/' | sort -u
```
Success looks like:
`Debater login link: off. No page of this build has it. SITE_DEBATER_LOGIN on the command decided that.`
under the `Deployed` line, `All N checks passed.`, and nothing printed by the last command. While the switch
is still `true`, the deploy also says that it differs and that the next deploy is on.

**If a deploy is refused.** `SITE_DEBATER_LOGIN is '...'` means the command has a word other than `on` or
`off`. `showInFooter in site/content/site.yaml must be true or false` means the switch is spelled some other
way: fix the file, because the command does not get past it. `site/.env... sets SITE_DEBATER_LOGIN` means a
settings file on this Mac would overrule the switch: take that line out of it. Nothing has been built or
uploaded in any of the three.

## Promotion checklist

The launch, start to finish, for Charlie. The pieces are all above; this is the order, what has to
be true before it starts, and what to do when something looks wrong. Added by
[`v1-e36-t08-prelaunch-visual-qa`](../../plan_specs/v1/e36-team-website/t08-prelaunch-visual-qa.yaml).

Work top to bottom and stop at the first thing that does not do what it says here. Nothing below
is reversible in a hurry once parents have the URL, and every step exists because skipping it is
how a page about a child goes out unreviewed.

### Before you start

| | What has to be true | How you know |
|---|---|---|
| 1 | **The generated files are current on `dev`.** `ROADMAP.md` and `docs/README.md` are checked only on pull requests into `main`, so a stale one first showed up as a red `spec-validate` on the promotion (#154). Since `v1-e01-t16`, `.github/workflows/refresh-generated-files.yml` regenerates both after every merge into `dev` and keeps one **Refresh generated files** pull request open while they are stale | `gh pr list --base dev --head bot/refresh-generated-files` prints nothing, and in the `dev-preview` worktree at `origin/dev` `uv run scripts/spec_index.py --check` and `uv run scripts/docs_index.py --check` both exit 0. If the pull request is open, merge it once its `ci` is green and let `dev`'s own runs for that merge finish before opening the promotion. If the workflow's newest run on `dev` failed, the files may be stale with no pull request: read its log, and fix what it names ([Changes that are not a task](../process/task-workflow.md#changes-that-are-not-a-task)) |
| 2 | **The prod build is clean.** No unfilled placeholder, no unreviewed name, no address outside the allowlist, no image without a consent entry | `SITE_ENV=prod SITE_URL=https://wfbdebate.com site/scripts/export-checks.sh` gets past its build. A failure names the file and the field |
| 3 | **The offline checks pass, against an export built from this commit** | `export-checks.sh` and `pnpm test` both exit 0: see the note below the table |
| 4 | **The browser QA run is green.** Every page at or above 95 on accessibility and best practices, axe clean at 390, 768 and 1280px, nothing scrolling sideways | `pnpm --dir site qa -- --min-accessibility 95 --min-best-practices 95` exits 0. The report it writes goes in the session report |
| 5 | **The pre-publication checklist is ticked** for the commit being promoted | [`docs/policies/website-publishing.md`](../policies/website-publishing.md), Pre-publication checklist, items 1 to 16 (17 and 18 too, on the season's first deploy) |
| 6 | **You have read the site as a parent would**, on a phone, on the dev preview | Step 2 below |

**The export checks run against an export built from this commit.** Ten of the site's test files
read the built export in `site/out/`, the files CloudFront will serve. They live in
`site/tests/export/` and run from `site/scripts/export-checks.sh`, which builds first and then
checks; `pnpm --dir site test` does not run them. Until `v1-e36-t10` they ran inside `pnpm test`
and skipped when there was no export, or read an export left over from an earlier commit and could
pass against it. Now an export that is missing, or was not built from the tree in front of you with
the same `SITE_*` settings, fails the run and says what differs. For preconditions 2 to 4, from the
commit you mean to promote: the first line is precondition 2 and the export half of 3, the second
the source half of 3, and the third precondition 4.

```bash
SITE_ENV=prod SITE_URL=https://wfbdebate.com site/scripts/export-checks.sh
pnpm --dir site lint && pnpm --dir site typecheck && pnpm --dir site test
pnpm --dir site qa -- --min-accessibility 95 --min-best-practices 95
```

The QA command reads `site/out/` too, so the same rule applies to it: its scores are evidence for
the export on disk, and only for that.

### The promotion

```
[ ] 1. Deploy dev              scripts/site_deploy.sh dev
[ ] 2. Smoke-check dev         uv run scripts/site_smoke.py --env dev \
                                 --url https://dev.wfbdebate.com --expect-sha $(git rev-parse HEAD)
[ ] 3. Read it on a phone      https://dev.wfbdebate.com/ in Safari and in Chrome
[ ] 4. Promote                 PR dev -> main, reviewed, merged
[ ] 5. Deploy prod             from prod-deploy, on a clean main: scripts/site_deploy.sh prod
[ ] 6. Smoke-check prod        uv run scripts/site_smoke.py --env prod \
                                 --url https://wfbdebate.com --expect-sha $(git rev-parse HEAD)
[ ] 7. Record it               First prod launch and What to record, below
```

1. **Deploy dev.** Full command block under [Deploy the dev preview](#deploy-the-dev-preview).
2. **Smoke-check dev.** `All N checks passed.` Beyond the pages and headers, this confirms the
   season-schedule panel is on the home page, the tournament calendar `/schedule.ics` is served as
   `text/calendar` (`v1-e37-t02`), the parent FAQ's answers still open individually, and how many
   pages still carry a gap badge. On the preview a gap is reported rather than failed; **if that count is
   not zero, stop here**: the same commit cannot build for prod.
3. **Read it on a phone.** The smoke check cannot tell you whether the copy is right, and that is
   the part that matters most. Open the home page, the tournament schedule (`/schedule/`), the
   events cards and the FAQ on an iPhone in Safari and on an Android phone in Chrome. Nothing cut off, nothing
   overlapping, every disclosure opening on a tap.
4. **Promote.** A pull request from `dev` into `main` ([ADR-0013](../adr/0013-two-environments-and-dev-main-promotion.md)).
   Prod can only ever be what is on `main`, and the deploy script refuses anything else.
5. **Deploy prod.** From the **`prod-deploy` worktree on `main`**, never the main clone or a task
   worktree ([The deploy worktrees](#the-deploy-worktrees)). Full command block under
   [Deploy prod](#deploy-prod). A refusal here is the guard working, not a problem to route
   around. The deploy says whether the [Debater login link](#the-debater-login-link) is on: check that it
   is what you expect.
6. **Smoke-check prod** with `--expect-sha`. On prod there must be **no** `X-Robots-Tag`, a
   `robots.txt` that allows crawling, and **no gap badge on any page**.
7. **Record it** in [First prod launch](#first-prod-launch) and [What to record](#what-to-record),
   and commit that with the session report. No account ids.

### If it looks wrong

**Before the promotion has merged**, nothing is public: fix it on the branch, deploy dev again and
start from step 1. This is the cheap case, which is the entire reason the preview exists.

**After prod is live**, what to do depends on what is wrong.

| What is wrong | What to do |
|---|---|
| A page about a student, an image, or anything the publishing policy covers | [The emergency lever](#the-emergency-lever) first, minutes not hours, then [Taking something down on request](#taking-something-down-on-request) the same day. The policy's clock is not met until the edge stops serving it |
| A broken page, a wrong fact, a layout that fails on a phone | Revert on a `hotfix/` branch into `main`, deploy prod, back-merge to `dev` the same day: [Rolling back a deploy](#rolling-back-a-deploy) |
| The smoke check fails but the site looks fine in a browser | Believe the smoke check. A missing security header or a lost `noindex` is invisible in a browser and is exactly what it is for. Read which check failed before doing anything else |
| The edge is still serving the previous build | `version.json` names the commit. The deploy waits for its invalidation, so this normally means the deploy did not finish: read its output rather than deploying again |

Do not deploy prod a second time to "see if it fixes it". Prod is a build of a commit; if the
commit is wrong, the next deploy of it is wrong in the same way.

## Rolling back a deploy

The site is a static export of a commit, so a rollback is a deploy of a different commit. What
differs is how that commit is reached.

**dev**: move `dev-preview` to the commit and deploy it. There is no guard.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch --detach <good-sha>
pnpm --dir site install --frozen-lockfile
scripts/site_deploy.sh dev
uv run scripts/site_smoke.py --env dev --url https://dev.wfbdebate.com --expect-sha <good-sha>
```

**prod**: the guard means prod can only ever be what is on `main`, so rolling prod back means
moving `main` back. Revert on a `hotfix/<slug>` branch, PR to `main`, merge, then deploy `main`
and back-merge to `dev` the same day (docs/process/branching-and-environments.md). The hotfix gets
its own worktree, like a task, so the main clone stays on `dev`.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence
git fetch origin
git worktree add -b hotfix/<slug> ../debate-intelligence-worktrees/hotfix-<slug> origin/main
cd ../debate-intelligence-worktrees/hotfix-<slug>
git log --no-walk --merges --oneline <bad-sha>
```

The last line tells you which revert you need. It prints the commit only if it is a **merge
commit**, and nothing otherwise. Leave out `--no-walk` and it prints the newest merge *behind* the
commit instead, which reads as a yes for any commit with a merge in its history: on `main`, all of
them.

* **It printed the commit**: a merge. Every commit on `main`'s own line is one, because `main`
  accepts only merge commits: each promotion (`dev` → `main`) and each `hotfix/*` pull request.
  Reverting the merge backs out everything it brought in. `-m 1` names `main`'s side as the one to
  keep:

  ```bash
  git revert -m 1 --no-edit <merge-sha>
  ```

* **It printed nothing**: an ordinary commit, such as one task's squash commit from `dev` that a
  promotion carried in. This backs out that one change and leaves the rest of the promotion live:

  ```bash
  git revert --no-edit <sha>
  ```

Open the pull request into `main` and merge it, then deploy from `prod-deploy`:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
pnpm --dir site install --frozen-lockfile
scripts/site_deploy.sh prod
```

The deploy follows the [Debater login link](#the-debater-login-link)'s switch as the revert left it. It says
whether the link is on; reverting the change that saved the switch takes the link off.

Deploying an old commit to prod by checking it out is deliberately impossible. A public site that
matches no branch is how a page nobody reviewed stays up for a month without anyone noticing.

### The emergency lever

If something about a student is live and must be gone in minutes rather than in a PR cycle, the
publisher profile can delete the page's objects and invalidate them.

A page's words are not only in its `index.html`. The export also writes `index.txt` and the
`__next.*.txt` payloads beside it, which the browser fetches when a visitor moves between pages, so
the whole folder goes:

```bash
AWS_PROFILE=debate-prod-site aws s3 rm --recursive s3://debate-prod-site-a7508de8/<path>/
AWS_PROFILE=debate-prod-site aws cloudfront create-invalidation --distribution-id <prod-distribution-id> --paths '/<path>/*'
```

**For the tournament schedule** (`v1-e37-t02`), the same text is in two places: the page folder
`schedule/` (`schedule/index.html`, `schedule/index.txt` and the payloads) and the calendar file
`schedule.ics`, which subscribed calendar apps fetch on their own. Remove both:

```bash
AWS_PROFILE=debate-prod-site aws s3 rm --recursive s3://debate-prod-site-a7508de8/schedule/
AWS_PROFILE=debate-prod-site aws s3 rm s3://debate-prod-site-a7508de8/schedule.ics
AWS_PROFILE=debate-prod-site aws cloudfront create-invalidation --distribution-id <prod-distribution-id> --paths '/schedule/*' '/schedule.ics'
```

A calendar app that already fetched the file keeps its copy until it next checks, and nothing on
the team's side can reach into it; for a student's details, contact the families directly as well.

**For a result** (`v1-e37-t06`), the text is in the page folder `results/` (`results/index.html`,
`results/index.txt` and the payloads) and, **while the result is one of the three newest**, on the
home page too: the root `index.html`, `index.txt` and the `__next.*.txt` payloads at the top of the
bucket (`__next.__PAGE__.txt`, `__next._full.txt`, `__next._tree.txt`). The `--exclude` and
`--include` pair removes only those root payloads, not the folders. Removing the home page leaves
the front page a 404 until the rebuild is deployed, which the policy accepts: a missing page is
better than a name left up. For an older result, the first command and `'/results/*'` are enough.

First the dry run, which deletes nothing: it must list exactly the three root `__next.*.txt` files
and nothing inside a folder. Anything else, stop.

```bash
AWS_PROFILE=debate-prod-site aws s3 rm --dryrun --recursive s3://debate-prod-site-a7508de8/ --exclude '*' --include '__next.*.txt'
```

Then the removal:

```bash
AWS_PROFILE=debate-prod-site aws s3 rm --recursive s3://debate-prod-site-a7508de8/results/
AWS_PROFILE=debate-prod-site aws s3 rm s3://debate-prod-site-a7508de8/index.html
AWS_PROFILE=debate-prod-site aws s3 rm s3://debate-prod-site-a7508de8/index.txt
AWS_PROFILE=debate-prod-site aws s3 rm --recursive s3://debate-prod-site-a7508de8/ --exclude '*' --include '__next.*.txt'
AWS_PROFILE=debate-prod-site aws cloudfront create-invalidation --distribution-id <prod-distribution-id> --paths '/results/*' '/' '/index.html' '/index.txt' '/__next.*'
```

This is a stop-gap and leaves the site inconsistent with `main`: the **next deploy puts the page
back**. Follow it with the takedown below the same day.

## Taking something down on request

The publishing policy gives this a 24-hour clock, and the clock is not met until the edge stops
serving it. The procedure is: edit the content, get it reviewed, deploy, confirm.

1. Remove or change the content under `site/content/` (and `site/content/media-consent.yaml` if
   an image is involved). The content guard fails a prod build on a name or an image that is no
   longer permitted, which is the backstop.
2. PR into `dev`, merge, deploy dev, smoke-check it, promote to `main`.
3. `scripts/site_deploy.sh prod`. The deploy waits for the invalidation, so when it returns, the
   edge is serving the new files.
4. `uv run scripts/site_smoke.py --env prod --url https://wfbdebate.com --expect-sha $(git rev-parse HEAD)`,
   and fetch the removed URL yourself:

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://wfbdebate.com/<the-removed-path>/
```
Success looks like: `404`.

5. Record the request and the date it was completed in the caselist-removal style log the policy
   points at, with no more identifying detail than the policy allows.

If step 3's wait fails with an `AccessDenied` on `cloudfront:GetInvalidation`, the upload
succeeded and only the confirmation is missing: do step 9, then re-run the smoke check. Do not
tell anyone the page is down until something has confirmed it.

## First prod launch

Filled in by the operator when prod is first published, per
[`v1-e36-t05-site-deploy`](../../plan_specs/v1/e36-team-website/t05-site-deploy.yaml) ac4. No
account ids here.

| | |
|---|---|
| Date | 2026-09-21 |
| Commit sha | `113c722bdf51a0d4426b48552f4b0c5b75f9fe7d` — the merge of promotion pull request #66, `dev` into `main`, as a merge commit rather than a squash so `main` keeps dev's history |
| URL given to parents | `https://wfbdebate.com/` |
| Deploy command | `scripts/site_deploy.sh prod`, run by the operator from a clean `main` |
| Invalidation | `I60MW4UQNCGPHVSRXUEM2VZM89` on `E391JBUSDYT2GL`; the deploy waited for it and printed `Deployed 113c722… to prod` |
| Smoke result | **All 31 checks passed.** Every page 200 with all six security headers, every page `indexable` (the inverse of dev), `robots.txt` allows crawling, the October 1 panel is on the home page, 17 FAQ questions open individually, no unfilled fact on any page, `version.json` matches the sha |
| Domain status | `wfbdebate.com` live; `www.wfbdebate.com` 301s to it; `wfbdebate.org` still blocked in an AWS Support case and not used |
| Dev preview it was promoted from | 2026-09-21, `9e9dc1374f74d44272361613f5815010e4718c81`, **All 31 checks passed** with `noindex` on every page and `unfilled facts: 0 page(s)`, which is what guaranteed the same commit could build for prod. The difference between that sha and the promoted one is documentation only: the v1-e36-t08 ac4 and ac6 records |

Deadline: this had to be true **before the parent information session on October 1, 2026**, because
that is where the URL is given out. Met on 2026-09-21, ten days early.

Preconditions as they stood at promotion, per the
[Promotion checklist](#promotion-checklist): the prod build exited 0 with the publishing-policy
guard silent; lint, typecheck and 706 site tests passed against an export built from the promoted
commit, in that order; the browser QA sweep put all eight pages at 100 on accessibility and best
practices with axe clean at 390, 768 and 1280px and no horizontal overflow; the keyboard walk, the
FAQ print check and an iPhone were done by the operator and recorded under v1-e36-t08 ac4; and all
eighteen pre-publication checklist items were ticked against the promoted commit and recorded under
ac6.

One thing to know about what launched: **the site names no student, depicts no student and
publishes no student's contact details.** Ten of the eighteen checklist items are satisfied by that
single fact rather than by review. The first announcement naming a debater and the first photograph
re-open all ten, and the publishing-policy guard does not yet read image alt text
(v1-e37-t03 ac6), which has to close before a photograph is published.

The October 1 room reads "To be announced". Replacing it is one line in `site/content/home.yaml`
and a redeploy; the guard accepts a chosen value and refuses an unset one, so the field cannot go
silently empty.

2026-10-02: v1-e37-t02 removed the room field from site/content/home.yaml; this paragraph describes
the site as it stood at launch.

## What to record

Fill this in as you go and commit it with the session report. Bucket names, distribution domains
and hosted zone names are fine here; **the account id is not**.

| | dev | prod |
|---|---|---|
| Site bucket | `debate-dev-site-a7508de8` | `debate-prod-site-a7508de8` |
| Applied on | 2026-09-20 — step 3a (no domain) 14 added; step 3b (preview host) 5 added, 2 changed | 2026-09-20 — step 5, 22 added |
| Applied as | `debate-admin` (DebateBreakGlassAdmin) | `debate-admin` (DebateBreakGlassAdmin) |
| Distribution | `doq8i8utzst6e.cloudfront.net` (`E2OSZZB3X6M1T0`) | `d1s3gyjxv4w20y.cloudfront.net` (`E391JBUSDYT2GL`) |
| Site URL | `https://dev.wfbdebate.com/` | `https://wfbdebate.com/` |
| Aliases | `dev.wfbdebate.com` | `wfbdebate.com`, `www.wfbdebate.com` |
| Certificate | 2026-09-20, `ISSUED` and in use, `CN=dev.wfbdebate.com`, DNS validated in the `.com` zone | 2026-09-20, `ISSUED` and in use, `CN=wfbdebate.com` with `www.wfbdebate.com` as a SAN, both DNS validated in the `.com` zone |
| TLS floor | `TLSv1.2_2021`, `sni-only` (was AWS's forced `TLSv1` on the default certificate before 3b); negotiates TLS 1.3 | `TLSv1.2_2021`, `sni-only` |
| Redirect distribution | — | — (no second registrable domain; see `wfbdebate.org` below) |
| Publisher permission set provisioned | 2026-09-20, `DebateDevSitePublisher`, assigned to `ccl1196` | 2026-09-20, `DebateProdSitePublisher`, assigned to `ccl1196` |
| Publisher profile in `~/.aws/config` | _pending_ (step 7) | _pending_ (step 7) |

Only two CloudFront distributions exist in the account, one per environment: `list-distributions`
shows `debate-dev-site` with `dev.wfbdebate.com` and `debate-prod-site` with `wfbdebate.com` and
`www.wfbdebate.com`, and nothing from `domain_redirect`.

| Check | Result | Date |
|---|---|---|
| Canonical domain registered (`whois`) | `wfbdebate.com` registered 2026-09-20T17:11:33Z (Amazon Registrar), `SUCCESSFUL` after 10m 12s | 2026-09-20 |
| `wfbdebate.org` | **Registration FAILED three times**, each in under a second, with only the generic "Contact AWS Support" message: `4cb18c5e-dc01-4b99-8cff-b782eecf8cd5` (12:11:28), `f79d71d2-7ce8-47b4-825b-644a83fdc3bc` (13:03:20), `cc87fa96-df2f-4004-8637-67211510a714` (13:04:26), all CDT. `check-domain-availability` → `AVAILABLE`; `Domain not found` at the `.org` registry. AWS Support case filed 2026-09-20; canonical name moved to `.com` rather than waiting on it | 2026-09-20 |
| Hosted zone delegated (registry `NS`) | `wfbdebate.com` delegated to four `awsdns` servers, visible at the registry and at 1.1.1.1 and 8.8.8.8 | 2026-09-20 |
| `DebateMaintainer` denied Identity Center writes and `debate-prod-*` | _pending_ | |
| Four block-public-access flags | Both: all four `true`, `BucketOwnerEnforced` | 2026-09-20 |
| Direct S3 object URL returns `AccessDenied` | Both: `<Error><Code>AccessDenied</Code>` | 2026-09-20 |
| `http://` redirects to `https://` | dev: `301` to `https://dev.wfbdebate.com/`. prod: `301` to `https://wfbdebate.com/` | 2026-09-20 |
| Alias records resolve | Both: four CloudFront A records at 1.1.1.1 for `dev.wfbdebate.com`, `wfbdebate.com` and `www.wfbdebate.com` | 2026-09-20 |
| TLS 1.2 floor once the certificate is attached | Both: `MinimumProtocolVersion = TLSv1.2_2021`, `CloudFrontDefaultCertificate = false`, certificate `ISSUED`/`InUse`. dev negotiated TLS 1.3, `Verify return code: 0 (ok)` | 2026-09-20 |
| Security headers present | dev: all seven. prod: the same six with **no** `x-robots-tag`, which is what prod being indexable means | 2026-09-20 |
| CloudFront access logging off | Both: `Logging.Enabled = false` | 2026-09-20 |
| 403 and 404 both map to `/404.html` | Both: present in the distribution config | 2026-09-20 |
| `dev.wfbdebate.com` sends `X-Robots-Tag: noindex, nofollow`; `wfbdebate.com` does not | Confirmed on both | 2026-09-20 |
| `www.wfbdebate.com` 301s to `https://wfbdebate.com/`, path preserved | `https://www.wfbdebate.com/` → `301 https://wfbdebate.com/`; `https://www.wfbdebate.com/parents/faq/?x=1` → `301 https://wfbdebate.com/parents/faq/?x=1`, path **and query** preserved. `http://www.wfbdebate.com/` takes two hops — CloudFront upgrades to HTTPS first, then the function redirects to the apex — which is normal and costs one extra round trip on a spelling nobody types twice | 2026-09-20 |
| Publishers allowed only their own site bucket and distribution | Both: `allowed` on their own bucket for `ListBucket`, `GetObject`, `PutObject`, `DeleteObject` and on their own distribution for `CreateInvalidation`; `implicitDeny` on the *other* environment's bucket and distribution, on the state bucket, and on `iam:CreateAccessKey`, `cloudfront:CreateDistribution`, `cloudfront:GetInvalidation` and `sso:CreatePermissionSet` | 2026-09-20 |
| Publishers may read their own invalidation's progress (step 9, `v1-e36-t05`) | Applied 2026-09-20. Both permission sets' inline policies now list six actions ending `cloudfront:CreateInvalidation`, `cloudfront:GetInvalidation`, read back with `aws sso-admin get-inline-policy-for-permission-set`. Proven in use the same day: the dev deploy's `aws cloudfront wait invalidation-completed` returned instead of failing `AccessDenied` | 2026-09-20 |
| First dev deploy and smoke check | 2026-09-20. `scripts/site_deploy.sh dev` from the task worktree at `f15fa16`: 71 objects uploaded, invalidation `IAM1U04QZPV5D7HUB6CQL4WGCH` created and waited on. `scripts/site_smoke.py --env dev` → **All 28 checks passed** (8 sitemap pages at 200, `301` to HTTPS, six security headers and `X-Robots-Tag: noindex` on every page, `robots.txt` disallowing everything, `version.json` at `f15fa16`) | 2026-09-20 |
| First prod deploy and smoke check | 2026-09-21, recorded in full under [First prod launch](#first-prod-launch): `scripts/site_deploy.sh prod` at `113c722`, invalidation `I60MW4UQNCGPHVSRXUEM2VZM89`, **All 31 checks passed** | 2026-09-21 |
| Dev deploys for promotion #154 (`v1-e37-t02` tournament schedule) | `scripts/site_deploy.sh dev` from the `dev-preview` worktree at `78c996d` (#152), where Charlie read the preview on a phone, confirmed the new public text and subscribed to the schedule in Apple Calendar; again at `50780bf` (#153), smoke check passed including `season schedule panel` and `calendar file` (`text/calendar`), `/schedule.ics` → `200 text/calendar; charset=utf-8` with 20 events; and again at `0867fbd` (#155, the dev head promoted, dev build `v0.1.0-dev.45`), `scripts/site_smoke.py --env dev --expect-sha` passed every check | 2026-10-01 |
| Prod deploy of promotion #154 (tournament schedule, parent email signup) | First attempt stopped at the build with `Cannot find module 'ical.js'` and uploaded nothing: the `prod-deploy` worktree on `main` had installed `node_modules` before the `git pull` that brought `ical.js` (a `v1-e37-t02` test-only dependency), and `next build` type-checks the tests. The smoke check in the same block then ran against the previous build: 29 passed, 3 failed. Fixed by `pnpm --dir site install --frozen-lockfile` after the pull, now in the deploy blocks above. Second attempt deployed `5b8ff393314c7bcf1cf9176a919cee333c02cda0` (the merge of #154), invalidation `I3K4EPUZQ7Z40AGQUAGOYGQT12` on `E391JBUSDYT2GL` created and waited on. `scripts/site_smoke.py --env prod --expect-sha` → **All 35 checks passed**: 9 sitemap pages including `/schedule/`, all at 200 and indexable with six security headers; the season-schedule panel on the home page; no unfilled facts; 17 FAQ disclosures; the calendar file as `text/calendar` with 20 events; `robots.txt` allows crawling; `version.json` at `5b8ff39`. `curl` on `https://wfbdebate.com/schedule.ics` → `200 text/calendar; charset=utf-8` | 2026-10-01 |

## Recurring checks

| When | What |
|---|---|
| After any apply | `terraform plan` reports no changes in the root you applied |
| After any deploy | `scripts/site_smoke.py` against the environment you deployed (`v1-e36-t05-site-deploy`) |
| Monthly | `www.wfbdebate.com` still 301s to `https://wfbdebate.com/` |
| Monthly | `dev.wfbdebate.com` still sends `X-Robots-Tag: noindex`, and a `site:dev.wfbdebate.com` search returns nothing |
| While the AWS Support case is open | `aws route53domains check-domain-availability --domain-name wfbdebate.org`. If it is ever registered, add the two `redirect_*` lines to `envs/prod/terraform.tfvars` and re-apply |
| Yearly, before the registration renews | `wfbdebate.com` is set to auto-renew, and its zone's name servers still match the registrar's |
| When the certificate approaches expiry | ACM renews DNS-validated certificates automatically **as long as the validation CNAMEs stay in the zone**. Do not delete them |

## What this runbook deliberately does not do

Owned by later tasks, not here:

- Page content and copy — `v1-e36-t03-site-scaffold` and `v1-e36-t04-core-pages`, under the
  publishing policy of `v1-e36-t01-publishing-policy`. This runbook only puts the built files in
  a bucket; what they say is decided elsewhere.
- Keyless deploys from CI — `v2-e10-t03`. Until they exist, publishing is an operator running
  the deploy script, which is the property that keeps an unreviewed page about a student from
  reaching the public by a merge.
- Hosting the authenticated V2 app under the same domain — `v2-e14-t03-app-hosting`, which amends
  [ADR-0012](../adr/0012-web-hosting.md).
