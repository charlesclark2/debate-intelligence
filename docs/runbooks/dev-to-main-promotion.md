<!-- docs-index: Promoting dev to main and bringing prod up to it: the gates, the order of prod plans and deploys, each prod half's check, the rollback, and the record of the V1 promotion of December 2026 -->
# Runbook: promoting `dev` to `main`, and prod catching up

A promotion moves `main` and changes nothing in prod by itself. No workflow deploys on a merge to
`main`, because no workflow holds an AWS credential before `v2-e10-t03`. Prod moves only through the
operator's commands after the merge: the prod plan and apply, `scripts/site_deploy.sh prod`,
`scripts/tub_deploy.sh prod`, the parsed store's hand publish, and a stable tag. This runbook puts
them in order, with the check for each.

[branching-and-environments.md](../process/branching-and-environments.md) holds the rule and the
gates. Each prod piece's own runbook holds its blocks, which are cited here by file and line, not
copied, so there is one copy of each. The record of the V1 promotion of December 2026
(`v1-e09-t29`) is at the end.

**Every step is the operator's** (Charlie's): every merge, plan, apply, deploy and publish. A
session writes the checklist and keeps the record. Agreement 11 applies to every block: the plan or
dry run first, read, then the real run in a separate block, in a shell with no leftover `DEBATE_*`
or `TF_*` override. **No prod step runs on a Wednesday**, the cloud run's day.

## The order, every promotion

1. **First of all, `cite_choose_sample`:** the block in [The coach's sample](#the-coachs-sample-before-main-pins-a-new-citechoose).
   At `STOP`, no promotion is opened or merged until the coach has read ten cards and the result is on `dev`.
2. **Before the day: the read-only checks.**
   * The prod build of the `dev` head's site, from `dev-preview`
     ([team-website.md](team-website.md#before-a-prod-deploy-the-build-has-to-be-clean)).
   * A prod plan from `prod-deploy` at today's `main`, not saved. It should read `No changes.`, so
     the promotion's plan holds only the promotion's changes.
   * The dev preview deployed and looked at on a phone ([deploy](team-website.md#deploy-the-dev-preview),
     [smoke check](team-website.md#smoke-check-the-dev-preview)).
3. **The refresh pull request, then the hold.** The hold starts with one merge still to make: the
   open **Refresh generated files** pull request. `ci` on a pull request into `main` refuses a stale
   `ROADMAP.md` or `docs/README.md`, which every task merge into `dev` leaves behind. So merge that
   pull request first. Check that its branch's parent is the head of `dev`: `git rev-parse` on the
   branch's head commit with `^`. The pull request's title never names a commit, so a check that looks
   for one there always stops. Then wait for the new head's pre-release, and only then read `validate-dev`, on
   that head. From there until the promotion merges, the PM holds every merge into `dev`: each one
   moves the head, needs another refresh, and starts this step again.
4. **The gates** on the promotion pull request:
   * `ci`, which on a pull request into `main` runs the whole selection;
   * `promotion-source` and `back-merge`;
   * `validate-dev` on the head;
   * `prompt-promotion` ([prompt-promotion.md](prompt-promotion.md));
   * the template's checklist, then *Back-merge main into dev* dispatched just before the merge;
   * `cite_choose_sample` once more, which must say `OK`, because `prompt-promotion` passes a pin of `cite.choose`
     without comparing anything;
   * then **Create a merge commit**.

   A site-lane or hotfix change on `main` must be back-merged into `dev` first, or `back-merge`
   fails.
5. **Prod Terraform**: one prod plan from `prod-deploy`, saved and read by the PM with every prod
   half's plan check that applies, then applied. A re-plan then reads `No changes.` Never two prod
   plans the same weekend.
6. **The prod site**: deployed and smoke-checked from `prod-deploy`
   ([team-website.md](team-website.md#deploy-prod)).
7. **Each prod half**, by its own task's steps and order (below for December 2026).
8. **The record**: in this runbook and in each task's report.

## The coach's sample, before `main` pins a new `cite.choose`

`cite.choose` writes the author's credentials in a cite, for the coach's cuts and the students' (`v1-e42-t10`). **No check
compares its answers:** `prompt-promotion` names the pin and passes it. So the coach reads ten cards before `main` gets a
version that `dev` pins (the PM's ruling of 2026-12-31, set before anyone had read one).

**Operator command** (expected runtime seconds; read-only)
Where: any checkout of this repository
```bash
cite_choose_sample() (
  git fetch -q origin main dev || { echo "STOP: main and dev could not be fetched"; exit 1; }
  main_pins=$(git show "origin/main:config/promoted.yaml") && dev_pins=$(git show "origin/dev:config/promoted.yaml") || { echo "STOP: the pins on main or dev could not be read"; exit 1; }
  pinned() { sed -nE 's/^ +cite\.choose: *([^ ]+) *$/\1/p'; }
  on_main=$(printf '%s\n' "$main_pins" | pinned)
  on_dev=$(printf '%s\n' "$dev_pins" | pinned)
  if [ -z "$on_dev" ]; then echo "OK: dev pins no cite.choose"; exit 0; fi
  if [ "$on_dev" = "$on_main" ]; then echo "OK: main already pins cite.choose ${on_dev}"; exit 0; fi
  if git show origin/dev:docs/runbooks/dev-to-main-promotion.md | grep -F "| ${on_dev} |" | grep -qE '\| Passed \|$'; then echo "OK: the coach's sample of cite.choose ${on_dev} passed"; exit 0; fi
  echo "STOP: this promotion takes cite.choose ${on_dev} to prod, and no sample of it has passed. Open and merge no promotion"
  exit 1
)
cite_choose_sample
```
Success looks like a line that starts `OK:`.

**The sample is ten new cards whose credentials a model wrote,** cut in dev with the version `dev` pins, after the deploy of the
tub and then the worker. At least five are web cuts, and all ten may be. Web cuts are the simplest: their page says "An AI
model wrote them", and the command line doesn't. Take the cards in the order they were cut, and swap none.

**All ten must give the cite's own author a role the article states.** The coach opens each card's article and looks for it.

* **All ten do:** a pull request into `dev` fills in the version's row below, with `Passed` in the last column.
* **One gives somebody else's role, or a role the article doesn't state:** there is no promotion. The row says `Failed`, and the pin
  comes out of `dev` first. A task takes out the release and the pin together, and keeps this section and its row. It doesn't
  revert the whole pull request, which would take the record out too. Then dev's worker is deployed, and then its tub. That order is [the rollback's](cut-worker.md#the-order-of-the-deploys).

Record the counts only. No title, author, link or card text goes in this repository.

| `cite.choose` | Read by the coach on | Cards | Web cuts among them | Right | Result |
|---|---|---|---|---|---|
| 1.1.0 | 2027-01-01 | 10 | 10 | 10 | Passed |

**Two texts also come first.** Before `main` has 1.1.0, the coach has approved the new words of the data-use policy and of the
Students and AI page, and they are on `dev` (the PM, 2026-12-31).

## Rolling back

Prod moves one piece at a time, so stopping at any step leaves prod where it was. Each piece rolls
back on its own:

| Piece | Back to the previous state |
|---|---|
| The merge | Nothing in prod changed by itself. A revert of the merge (`git revert -m 1` on a `hotfix/` branch) is the last resort: the next promotion then needs a revert of the revert. |
| Prod Terraform | When an apply stops partway, plan again from the same worktree, read the new plan, and apply it; never rerun the old file ([evidence-search.md, step 11](evidence-search.md#step-11--prod)). When a change must be undone, that change goes back through a hotfix or the next promotion, and is then planned and applied. Never `-target`. |
| The prod site | [team-website.md](team-website.md#rolling-back-a-deploy): a revert on a `hotfix/` branch into `main`, deploy `main`, then back-merge. Prod can only be what is on `main`. |
| Prod's search function | [evidence-search.md](evidence-search.md#rolling-back-a-deploy): the previous image digest (the repository keeps five), after checking that the index format is one that function reads. |
| The CLI | Nobody's installed build changes until a stable tag is cut and installed. To go back, reinstall the previous tag with `scripts/install_channel.sh`. |
| A prod model route | No stable build carries a route until it is tagged and installed; until then, nobody runs it. |

## The V1 promotion of December 2026 (`v1-e09-t29`)

Ruled by the PM on 2026-12-17: the promotion as soon as V1 is ready, with a target of **Friday
2026-12-18** and a fallback of **Tuesday 2026-12-22**. If any Thursday check fails, or Friday's
window does not fit, the operator stops and tells the PM, and the promotion moves to the fallback.
The Blake tournament is Dec 19-21.

`main` was last promoted on 2026-11-02 (`3f82761`, #810). On 2026-12-16, `dev` carried 391 commits
(234 first-parent merges, 128 tasks) that `main` lacks, and `main` held none that `dev` lacks.

### What prod gains, and what it does not

* **Gains, on the day:**
  * prod's routes on the 4.x models (Sonnet 4.6, Haiku 4.5), with no prompt route;
  * card.select 1.1.0 and card.markup 1.1.0 pinned in `config/promoted.yaml`;
  * prod's Bedrock grant narrowed from 22 resources to 10;
  * the cloud run's newer alerts;
  * the site's donate page, season-end warning and consent references;
  * the prompt-promotion workflow on `main`.
* **Gains the next non-Wednesday day:** the parsed store, the search function and its first index,
  all at `2026.11.03-docx-9` (`v1-e40-t16`).
* **Not in this promotion:**
  * **A stable release.** The version source is `1.1.0`, and `scripts/check_stable_release.py`
    refuses `v1.1.0` while E29, E30, E31 and E34 are `Pending` and the CHANGELOG section says "Not
    yet released". So the coach's CLI, t08's prod cut and t02's prod run image wait on `v1-e09-t06`.
  * **The student beta on prod.** It follows evidence-search.md's items 9 to 12, after the hand
    publish.

### Thursday 2026-12-17: the read-only checks

None of these changes prod. Report every result to the PM before any Friday step.

**T1. The prod build of `dev`'s site.** Where: the `dev-preview` worktree. Expected runtime ~1 min.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch --detach origin/dev
pnpm --dir site install --frozen-lockfile
SITE_ENV=prod SITE_URL=https://wfbdebate.com pnpm --dir site build
```

Success looks like the build completing, then `donate page check: passed (…)`. A failure names the
file and line: the fix goes into `dev` by a pull request, and Friday waits for it.

**T2. Prod's baseline plan, not saved.** Where: `prod-deploy`. Expected runtime ~2 min. It reads
state and AWS and writes nothing; with no `-out`, there is no plan file to apply by mistake.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
git log -1 --oneline
git status --porcelain
aws sso login --sso-session debate
if env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a Terraform override is set in this shell"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color | tee /tmp/prod-baseline-plan.txt | tail -3; fi
grep -E '^Plan:|No changes|must be replaced|will be destroyed' /tmp/prod-baseline-plan.txt
```

Success looks like `main`'s head on the log line (`47a9e62` on 2026-12-16, unless a site-lane change
has landed since), nothing from `git status`, and then `No changes.` Anything else is drift. Send
the `Plan:` line and the `# ` lines (`grep -E '^  # ' /tmp/prod-baseline-plan.txt`) to the PM, and
stop: the promotion's plan would carry it.

**T3. The dev preview, for the coach's phone check.** Where: `dev-preview`, after T1. Expected
runtime ~5 min. This changes the dev site only. It is the deploy and smoke blocks of
team-website.md ([deploy](team-website.md#deploy-the-dev-preview),
[smoke check](team-website.md#smoke-check-the-dev-preview)):

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
aws sso login --sso-session debate
scripts/site_deploy.sh dev
uv run scripts/site_smoke.py --env dev --url https://dev.wfbdebate.com --expect-sha "$(git rev-parse HEAD)"
git rev-parse HEAD
```

Success looks like `Deployed <sha> to dev: https://dev.wfbdebate.com`, then `All N checks passed.`
Keep the last line, the preview's commit (`PREVIEW_SHA` on Friday). The coach then looks at
`https://dev.wfbdebate.com` on a phone, the donate page among the rest.

### Friday 2026-12-18: the promotion

**F1. The hold begins; the head is read.** The PM announces the hold on `dev`. Where: this task's
worktree. Expected runtime ~1 min.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t29-v1-promoted-from-dev-to-main
git fetch --tags origin
HEAD_SHA=$(git rev-parse origin/dev)
echo "dev head ${HEAD_SHA}"
git tag --points-at "$HEAD_SHA" | grep -E '^v[0-9]+[.][0-9]+[.][0-9]+-dev[.][0-9]+$'
gh api "repos/charlesclark2/debate-intelligence/commits/${HEAD_SHA}/status" --jq '.statuses[] | select(.context == "validate-dev") | .state + " " + .description'
git rev-list --count origin/dev..origin/main
uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref "$HEAD_SHA" | head -1
```

Success looks like:

* the head;
* its pre-release tag;
* `success` and a description naming that pre-release;
* `0` (`main` holds nothing `dev` lacks);
* `### Prompt promotion: pass`.

No tag, or a status other than `success`, means the head is not validated yet: wait for it, or
stop. A count above `0` means a site-lane change needs its back-merge first.

If T3's preview is older than this head, compare the site between them:
`git diff --stat PREVIEW_SHA "$HEAD_SHA" -- site`. If that prints anything, deploy the preview
again (T3) and the coach looks again.

**F2. The pull request.** Paste F1's output into the session, which writes the body from the
promotion template:

* `Release: none: interim promotion`;
* every task merged since `3f82761`, with its spec path;
* `Dev build:` F1's tag;
* the gate's summary;
* the manual checks (T1 to T3);
* the rollback above.

The session gives the body's path. Then, from this task's worktree:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t29-v1-promoted-from-dev-to-main
gh pr create --base main --head dev --title "Promote dev to main: V1 (v1-e09-t29)" --body-file BODY_FILE_THE_SESSION_NAMED
```

**F3. The checks**, about 10 minutes for `ci`'s whole selection:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t29-v1-promoted-from-dev-to-main
gh pr checks PR_NUMBER --watch
```

Every check must pass: `ci`, `promotion-source`, `back-merge`, `validate-dev` and `prompt-promotion`
(it is not required while it is lifted; it must pass all the same). A red check stops the day.

**F4. The sign-off and the guard sweep.** Charlie ticks the template's checklist. Then dispatch
*Back-merge main into dev* from `dev`, watch it finish green, and read the checks again:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t29-v1-promoted-from-dev-to-main
gh workflow run back-merge.yml --ref dev
sleep 10
gh run watch "$(gh run list --workflow back-merge.yml --limit 1 --json databaseId --jq '.[0].databaseId')" --exit-status
gh pr checks PR_NUMBER
```

**F5. The merge**, with a merge commit:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t29-v1-promoted-from-dev-to-main
gh pr merge PR_NUMBER --merge
git fetch origin
git log -1 --oneline origin/main
```

Success looks like `origin/main` naming the merge of the promotion pull request.

**F6. `prompt-promotion` required again** (ac3). The check was lifted on 2026-12-14: `main` had no
`prompt-promotion.yml`, so the site lane's pull request waited on a check that could never report.
From the merge on, `main` has the workflow, and a site-lane or hotfix pull request passes it with
"nothing relevant changed". In the GitHub UI: Settings → Rules → Rulesets → **protect-main** →
Require status checks to pass → add **`prompt-promotion`**. Then read it back:

```bash
gh api repos/charlesclark2/debate-intelligence/rules/branches/main --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'
```

Success looks like `prompt-promotion` beside `ci`, `promotion-source`, `back-merge` and
`validate-dev`.

**F7. `prod-deploy` at the merge, and the invoker line** (`v1-e05-t20` step 3). Expected runtime ~3
min. `SSO_USER_NAME` is your Identity Center user name. It is never pasted into a session; the
block prints only a count.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
git log -1 --oneline
uv sync --all-packages
SSO_USER_NAME='your-identity-center-user-name'
test -f infrastructure/envs/prod/owner.auto.tfvars || echo "STOP: no owner.auto.tfvars in prod-deploy"
grep -q '^bedrock_invoker_user_names' infrastructure/envs/prod/owner.auto.tfvars || printf 'bedrock_invoker_user_names = ["%s"]\n' "$SSO_USER_NAME" >> infrastructure/envs/prod/owner.auto.tfvars
terraform fmt infrastructure/envs/prod
grep -c '^bedrock_invoker_user_names' infrastructure/envs/prod/owner.auto.tfvars
```

Success looks like the promotion's merge on the log line, then `1`, and no `STOP`.

**F8. The prod plan, saved.** Expected runtime ~3 min.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git status --porcelain
aws sso login --sso-session debate
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday"; elif env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a Terraform override is set in this shell"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod init -input=false >/dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color -out=v1-promotion.tfplan | tee /tmp/v1-promotion-prod-plan.txt | tail -3; fi
grep -E '^Plan:|must be replaced|will be destroyed' /tmp/v1-promotion-prod-plan.txt
grep -E '^  # ' /tmp/v1-promotion-prod-plan.txt | sed -E 's/(invokers\[")[^"]*/\1<user>/'
```

The last line replaces your user name with `<user>`, so its output can be pasted.

What to expect. This comes from the diff of 2026-12-16 and T2's result of 2026-12-17,
not from a measured plan:

* `module.bedrock_access`'s inline policy updated, 22 resources to 10 (`v1-e05-t20`);
* the invoker account assignment created (F7's line);
* the cloud run's `launch_refused` event rule and target created;
* its `schedule_failed` alarm and the alerts topic's policy updated;
* `evidence_removal`'s inline policy updated (`school_rounds.csv`);
* the alerts topic's email subscription created again. T2 found it removed outside Terraform,
  probably because it was never confirmed (unverified). The PM accepted that on 2026-12-17. The plan
  may also say `aws_sns_topic_subscription.coach has been deleted`: that is the same drift, not a
  destroy.

That is about `4 to add, 4 to change, 0 to destroy`.

**The operator reads the real plan against this list before F9.** Any destroy or replacement stops
the run: a `Plan:` line that does not end `0 to destroy`, or any `will be destroyed` or
`must be replaced` line. Do not go on to F9; send the lines to the PM.

Then the Bedrock check, in the same shell:

1. Set `SSO_USER_NAME` as in F7 and `PROMOTION_PLAN='v1-promotion.tfplan'`.
2. Run bedrock-access.md's `show -json` block for the promotion's plan and then its plan check,
   the block that ends `BEDROCKPOLICYUPDATE`
   ([bedrock-access.md](bedrock-access.md#when-the-set-already-exists-one-inline-policy-updated)).
3. It should print `PLAN OK: module.bedrock_access: 1 policy update, and your assignment created; …;
   12 removed, none added`, with the plan's other changes as the outside count.

This is the gate for `v1-e09-t08`'s block 2 too: t08 changes no resource, and its expected 10
resources are t20's. t08's own no-change check prints `PLAN STOP` on this plan by design, and is not
run.

Send the PM the `Plan:` line, the `# ` lines and the `PLAN` line. Nothing is applied until the PM
answers.

**F9. The apply**, only on the PM's word, from the same shell. Expected runtime ~3 min.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod apply -input=false v1-promotion.tfplan; fi
```

Success looks like `Apply complete!` with the plan's totals. Then T2's block again, which should
read `No changes.`

**After F9: the coach confirms the alerts subscription.** AWS emails the coach an `AWS Notification -
Subscription Confirmation` message from `no-reply@sns.amazonaws.com` within a few minutes of the
apply. Look in spam if it is missing. The coach follows **Confirm subscription** once, the same day:
until then no prod run alert reaches anyone, and an unconfirmed subscription can lapse again. Check
that the message names `debate-prod-caselist-run-alerts`. Then the operator checks it. Expected
runtime ~1 min.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
TOPIC=$(AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod output -raw caselist_alert_topic_arn)
SUBSCRIPTION=$(aws sns list-subscriptions-by-topic --profile debate-admin --region us-east-1 --topic-arn "$TOPIC" --query 'Subscriptions[].SubscriptionArn' --output text)
case "$SUBSCRIPTION" in *PendingConfirmation*) echo "Not confirmed: the link has not been followed yet";; arn:aws:sns:*) echo "Confirmed";; *) echo "STOP: no subscription on the topic";; esac
```

Success looks like `Confirmed`. `Not confirmed` means the coach follows the link and the operator
runs the block again. `STOP` goes to the PM.

**F10. The prod site.** Run [team-website.md's "Deploy prod" block](team-website.md#deploy-prod) from `prod-deploy` after the
coach's phone check (T3). Expected runtime ~5 min. Success looks like `clean, on main, and equal to
origin/main.`, a clean prod build, `donate page check: passed`, and `All N checks passed.`. Then
the consent record:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git show origin/main:site/content/media-consent.yaml | grep -B4 'consentReference: MC-2026-00[4-7]' | grep -E 'publishedName|consentReference'
```

It should read Yvette Nikolova MC-2026-004, Astrid Clauss 005, Julia Sample 006, Ian Hubbard 007:
dev's references, which the merge carries whole.

**F11. Prod's Bedrock profile** (`v1-e05-t20` step 5). Run [bedrock-access.md's step 4](bedrock-access.md#step-4--the-profile) block with
`ENVIRONMENT=prod` set first. It should print `AWSReservedSSO_DebateProdBedrockInvoker`; if the role
does not exist yet, wait a minute and run it again.

**F12. Prod's first calls** (`v1-e05-t20` step 6). Expected runtime ~2 min, 16 billed requests,
$0.05 to $0.30. Use the "Prod's first calls" block in [bedrock-access.md](bedrock-access.md#prod) with
`WT=~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy`. Skip
that section's worktree block, which would take `prod-deploy` off the `main` branch: F7 already put
it at the merge.

Success looks like:

* `Signed with AWS profile debate-prod-bedrock`;
* the adapter's call `accepted` for Haiku 4.5 and for Sonnet 4.6;
* the embedding and the rerank accepted;
* `first call exit=0`.

Send the PM `/tmp/bedrock-first-call-prod.md`.

**F13.** The PM lifts the hold on `dev`. The session records F1 to F12 here and in the tasks'
reports.

### Tuesday 2026-12-22: the hand publish (`v1-e40-t16`)

This is [caselist-cutover.md's "Until the promotion: prod is published by hand"](caselist-cutover.md#until-the-promotion-prod-is-published-by-hand),
steps 1 to 8. Step
7 deploys prod's function from `prod-deploy` ([evidence-search.md, step 11e](evidence-search.md#step-11--prod)) and then publishes
prod's first index, at `2026.11.03-docx-9`.

* It needs 20 GB free, the dev lock free, and no backfile rebuild running.
* It takes ~1.5 to 2.5 hours: the restore is 15 to 25 minutes, and each store's publish more.
* It downloads ~15 GB from the dev bucket and makes ~18,000 PUTs to prod's, under $2 (an estimate).
* The PM set Tuesday Dec 22 (2026-12-17), not Saturday Dec 19: Saturday to Monday are Blake, and
  Wednesday Dec 23 is the cloud run's day. If the promotion itself falls back to Tuesday, the PM
  sets this step's day.
* It completes the pilot's items 7 and 8 (docs/data/evidence-search-pilot.md). Item 6 is the merge.

On the same day or any later one:

* **`v1-e05-t20` step 7, the spend names.** The day after F12 or later, never on the first of a
  month: step 7's block in the
  [`v1-e05-t20` report](../session-reports/v1-e05-t20-prod-routes-on-the-4x-models.md#operator-follow-ups). It should print `SPEND NAMES OK: nothing to add`.
* **`v1-e40-t07`'s prod probe, optional.** [run-lock-conditional-writes.md step 1](run-lock-conditional-writes.md#1-the-probe-before-the-apply-it-must-find-no-deny-yet)'s probe with
  `ENVIRONMENT=prod`, to record that the deny applied on 2026-11-03 answers. It should print
  `lock: absent`, `(BadDigest)`, `(AccessDenied) explicit deny in a resource-based policy`,
  `(NoSuchKey)`, `lock unchanged: absent`.

### Later: each waits on something else

| Prod half | Waits on |
|---|---|
| `v1-e09-t08` block 4, prod's first cut on the installed stable build | a stable tag (`v1-e09-t06`) |
| `v1-e40-t02` prod apply B, the coach's prod password, the first prod login | a stable tag, for the run image; then E40's home move. Apply A was applied on 2026-11-03; F8's plan shows whether anything of it is left. |
| `v1-e09-t06` stable tag, release and the coach's install | release numbering, the PM's |
| `v1-e39-t10` the coach's beta on prod | evidence-search.md items 9 to 12 after the hand publish, then [the coach's beta](evidence-search.md#the-coachs-beta-v1-e39-t10) |

### The prod halves at a glance

| Task | Steps | Its check | After |
|---|---|---|---|
| `v1-e05-t20` prod routes on the 4.x models | F7, F8, F9, F11, F12, the spend names | `PLAN OK …`, the invoker role, `first call exit=0`, `SPEND NAMES OK` | can be Succeeded |
| `v1-e09-t08` card selection on Sonnet 4.6 | F8 (block 2, through t20's check); block 4 later | block 3b's success with prod's names | InProgress: a stable tag |
| `v1-e40-t02` token store and login | F8 shows what is left; apply B later | `Apply complete!`, then the first prod login | InProgress: a stable tag |
| `v1-e40-t07`, `v1-e40-t27` | the optional probe; t27 is code only | the probe's lines | already Succeeded |
| `v1-e40-t16` prod re-parse after a parser bump | the hand publish | caselist-cutover.md steps 6 to 8's success lines | can be Succeeded |
| `v1-e09-t06` stable release | later | `check_stable_release.py` all `pass` | InProgress |
| `v1-e39-t10` prod beta | item 6 is F5, items 7 and 8 the hand publish | evidence-search.md, "The coach's beta" | InProgress |

### The record

Dates and results only: no account ids, no user names (this repository is public).

| Step | Date | Result |
|---|---|---|
| T1 prod build of `dev`'s site | 2026-12-18 | PASS at `c93d294`: 20 pages, `donate page check: passed`. |
| T2 prod baseline plan | 2026-12-17 | Not clean: `2 to add, 0 to change, 0 to destroy`. The Bedrock invoker assignment (F7's line was already in `prod-deploy`'s variables file), and the alerts topic's email subscription, removed outside Terraform, probably never confirmed (unverified). The PM accepted both the same day (ruling A). Two warnings: nobody is named as prod's caselist password writer or run deployer (`v1-e40-t02`). |
| T3 dev preview, the coach's phone check | 2026-12-18 | PASS. Preview at `d1424f5`, whose `site/` is the same as `c93d294`'s. Smoke check: `All 47 checks passed.`, no page with a gap. Phone check: everything looked good. |
| F1 head, pre-release, `validate-dev`, gate | 2026-12-17, 19:44 CT | PASS. `c93d294`, `v1.1.0-dev.554`, `validate-dev` `success`, `0`, `### Prompt promotion: pass`. `site/` unchanged since the preview (`d1424f5`). |
| F2, F3 the pull request, its checks | 2026-12-18 | PASS. PR #1067: 45 successful, 5 skipped, none failing, `prompt-promotion` among the passes. |
| F4, F5 sign-off, sweep, merge | 2026-12-18 | PASS. The sweep is green; #1067 merged into `main` as `a42b615`, with the same files as `dev`'s `c93d294`. |
| F6 `prompt-promotion` required, read back | 2026-12-18 | PASS. The read-back lists all five checks. |
| F7 `prod-deploy` at the merge, the invoker line | 2026-12-18 | PASS. `a42b615`, a clean tree, `1`. |
| F8 prod plan, the PM's read | 2026-12-18 | `4 to add, 4 to change, 0 to destroy`, as expected. `PLAN OK`, 12 removed, none added, 6 changes outside `module.bedrock_access`. The PM read it: GO. |
| F9 apply, then `No changes.` | 2026-12-18 | PASS. `4 added, 4 changed, 0 destroyed`, then `No changes.` The applied alerts policy: 8 rules and 2 alarms publish, `launch-refused` among them, nothing else. |
| After F9: the coach confirms the alerts subscription, `Confirmed` | 2026-12-18 | PASS. `Confirmed`. |
| F10 prod site, smoke, consent references | 2026-12-18 | PASS. `a42b615` deployed, invalidation `I5VN9B5MCBP8438ARBWQ4ZIK8Y`, `All 47 checks passed.` The consent references on `main` are MC-2026-004 to 007, as listed in F10. |
| F11 prod profile | 2026-12-18 | PASS. `AWSReservedSSO_DebateProdBedrockInvoker`. |
| F12 prod's first calls | 2026-12-18 | PASS, the PM's read. `first call exit=0`: 15 accepted, 1 refused (`effort low` on Haiku 4.5, a probe), 7470 input and 538 output tokens. |
| F13 the hold on `dev` | 2026-12-18 | Lifted by the PM. |
| The hand publish (`v1-e40-t16`) | | |
| The spend names (`v1-e05-t20` step 7) | | |
| `v1-e40-t07`'s prod probe (optional) | | |

## The promotion of 2026-12-24

Moved up from 2026-12-25 on the coach's word. Dates are Chicago time.

| Step | Date | Result |
|---|---|---|
| The refresh pull request | 2026-12-24 | #1104 merged after the first read of `validate-dev`, so the checks were read again on the new head. Step 3 above now puts it first. |
| The head | 2026-12-24 | PASS. `c026af0e`, `v1.1.0-dev.597`, validated. |
| The merge | 2026-12-24 | #1111 merged into `main` as `f325570`, a merge commit. |
| The next version | 2026-12-24 | #1112: `dev` builds are `v1.2.0-dev.N` from here. |
| The release check | 2026-12-24 | PASS on all eight lines, at `f325570`. |
| The stable tag | 2026-12-24 | PASS. `v1.1.0` on `f325570`, published by run 51716050073 ([v1-e09-t06's record](../session-reports/v1-e09-t06-packaging-release.md#pm-record-2026-12-25-v110-is-tagged-published-and-installed)). |
| `v1-e09-t08` block 4, prod's first cut on the stable build | 2026-12-25 | PASS. `VERIFIED`, both card prompts on Sonnet 4.6, $0.0564 ([the record](../session-reports/v1-e09-t08-card-selection-routes-to-sonnet-4-6.md#pm-record-2026-12-25-prods-first-cut-passed-and-the-task-is-succeeded)). |
| `v1-e42-t08` prod, the cut worker | 2026-12-25 | PASS. `17 added, 4 changed, 0 destroyed`, then `2 added, 0 changed, 0 destroyed`, as the plans the PM read. The read-back, the settings and 14 role checks are as expected ([the record](cut-worker.md#what-to-record)). Cutting stays off. |
| `v1-e39-t37` prod, the tub's temporary storage | 2026-12-25 | PASS. In the cut worker's first apply; reads back `10240`, `Successful`. |
| Prod's tub, deployed from the promoted `main` | 2026-12-25 | PASS. `f325570`, `sha256:750d5bf5492cfeaa2fd2b37d57485d53177d7e910cf3137d9834ae397b4f2b50`, `/healthz` ok. The coach signed in, searched and opened a card. Prod's function now reads index format 5, so the rule that nothing publishes prod's index before this deploy is met. |
| Accounts in prod's tub | 2026-12-25 | The coach has one. Student accounts waited for `v1-e39-t38`, done that evening; the beta's are `v1-e39-t10`'s. |
| Prod's weekly run | | Its schedule stays off (`v1-e40-t02`, `v1-e40-t06`). |
| The other prod halves | | |

## The promotion of 2026-12-25

Moved up from 2026-12-26 on the coach's word. Dates are Chicago time. It moves the card prompts' baseline to version 2 of
the golden set and changes no card pin, prod route or repair prompt.

| Step | Date | Result |
|---|---|---|
| The refresh pull request | 2026-12-25 | #1129 merged last, before the checks were read. |
| The head | 2026-12-25 | PASS. `41d299eb`, `v1.2.0-dev.19`, validated. |
| `prompt-promotion` | 2026-12-25 | PASS as a baseline-only promotion, once Charlie had applied `coach-approved` for the new floors ([v1-e09-t48's record](../session-reports/v1-e09-t48-prods-baseline-on-golden-set-version-2.md#pm-record-2026-12-25-the-promotion-carried-it-and-the-task-is-succeeded)). |
| The merge | 2026-12-25 | #1131 merged into `main` as `d769ba4b`, a merge commit, with the same files as `41d299eb`. |
| A stable tag | | None. The stable build stays `v1.1.0`. |
| `v1-e39-t38` prod, the cookie keys | 2026-12-25 | PASS. `0 added, 1 changed, 0 destroyed`, as the plan the PM read; `Finished`; the old tab got a `302` and a fresh sign-in worked ([the record](evidence-search.md#what-to-record)). |
| `v1-e40-t02` prod apply B | | Open. The cookie keys it waited for are done. |

## The promotion of 2026-12-26

Dates are Chicago time. It carries `card.markup` 2.0.0, so prod's underlining prompt changes with the next build made
from `main`.

| Step | Date | Result |
|---|---|---|
| The refresh pull request | 2026-12-26 | #1166 merged last, before the checks were read. |
| The head | 2026-12-26 | PASS. `52d162c9`, `v1.2.0-dev.46`, validated. |
| `prompt-promotion` | 2026-12-26 | PASS, with no label: the thresholds and floors did not change. |
| The merge | 2026-12-26 | #1169 merged into `main` as `f4318dba`, a merge commit, with the same files as `52d162c9`. |
| What `main` pins now | 2026-12-26 | `card.select` 1.1.0, `card.markup` 2.0.0 and `model.repair` 1.0.0, on Sonnet 4.6. |
| A stable tag | | None. The stable build stays `v1.1.0`, so the coach's prod command line cuts as before. |
| Prod's apply for `v1-e42-t09` and `v1-e42-t04` | | Open. **Since `v1-e42-t23`: not from this `main`.** Its Terraform gives prod's tub a permission to delete cuts that `v1-e42-t23` takes away, so the apply waits for the promotion that carries `v1-e42-t23`. It is then one plan, never on a Wednesday, `2 to add, 7 to change, 0 to destroy`, before prod's tub, by [the runbook](cut-worker.md#prod-the-plan-and-the-apply) of that `main`. Dev's apply for the student's delete was read back on 2026-12-26. It needs no new run image and no tub deploy first. |
| Prod's tub and cut worker | | Not deployed. Prod's tub stays on `f325570` and answers the cutting pages as not found. |

## The second promotion of 2026-12-26

Dates are Chicago time. It is a baseline-only promotion for the card prompts: `main`'s baseline and event floors move
to version 3 of the golden set (`v1-e09-t67`), and no pin or route changes.

| Step | Date | Result |
|---|---|---|
| The refresh pull request | 2026-12-26 | #1176 merged last, before the checks were read. The first check of it looked for the `dev` commit in its title, which never holds one, and stopped. It was changed to read the branch's parent (step 3 above). |
| The head | 2026-12-26 | PASS. `d3c88192`, `v1.2.0-dev.54`, validated. |
| `prompt-promotion` | 2026-12-26 | PASS as a baseline-only promotion, once the operator had applied `coach-approved`. The label was needed because the new floors travelled with `prompts/card/mark_again.md` (`v1-e09-t58`), which nothing pins. |
| The merge | 2026-12-26 | #1180 merged into `main` as `db7631e1`, a merge commit, with the same files as `d3c88192`. |
| What `main` pins now | 2026-12-26 | As before: `card.select` 1.1.0, `card.markup` 2.0.0 and `model.repair` 1.0.0, on Sonnet 4.6. The baseline is sample 1 on version 3. |
| A stable tag | | None. The stable build stays `v1.1.0`. |
| Prod's apply for `v1-e42-t09` and `v1-e42-t04` | | Still open, as in the promotion before this one, and not from this `main` either. |
