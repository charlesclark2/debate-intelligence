# Session report: v1-e09-t29-v1-promoted-from-dev-to-main

| | |
|---|---|
| Task | `v1-e09-t29-v1-promoted-from-dev-to-main` — V1 is promoted from dev to main, and prod catches up |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t29-v1-promoted-from-dev-to-main.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t29-v1-promoted-from-dev-to-main.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t29-v1-promoted-from-dev-to-main` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The PM ruled the proposal on 2026-12-17, with Q1 and Q5 amended to promote as soon as V1 is ready:
a target of Friday Dec 18, a fallback of Tuesday Dec 22. The checklist is now
[`docs/runbooks/dev-to-main-promotion.md`](../runbooks/dev-to-main-promotion.md) (Q6 A). It holds
the order every promotion follows, the rollback piece by piece, and December's steps, from
Thursday's read-only checks to what waits on a stable tag, with a record table. The same commit
corrects three documents the proposal found wrong (Q6 A).

**Thursday's checks.**

* **The prod build of dev's site passes offline**, run by the session. The runbook's T1 run from
  `dev-preview` is the operator's record.
* **The prod baseline plan (T2) and the dev preview (T3) are the operator's.** Their blocks are
  under Operator follow-ups.

Nothing has been pushed, merged, deployed, applied or called. Since the ruling, no prompt, route or
spec has changed. The Goal stays `InProgress`: ac1 waits on the PM's read of the runbook, and ac2
and ac3 on Friday's steps.

**What in V1 is not ready for Friday** (the PM's question):

* **A stable release.** No tag can be cut. The version source is `1.1.0`, and
  `check_stable_release.py` refuses `v1.1.0` while E29, E30, E31 and E34 are `Pending` and the
  CHANGELOG says "Not yet released". So the coach's CLI install, t08's prod cut and t02's prod run
  image wait on `v1-e09-t06` (Q3 A). Friday promotes `main` and prod's infrastructure, site and
  routes. It cannot put prod's routes into anyone's installed CLI.
* **The student beta on prod.** It needs the hand publish (t16), then evidence-search.md's items 9
  to 12. "The next non-Wednesday day after the merge" is Saturday Dec 19, the first day of Blake,
  so the publish realistically falls on Tuesday Dec 22 or later (Deviations).
* **Nothing I can see blocks Friday's promotion itself.** The gate passes, the site's prod build
  passes, and `main` holds nothing `dev` lacks. Three things on the day can still stop it: T2 (drift),
  `ci`'s whole selection on the PR, which no session has run, and `validate-dev` on Friday's head.
  Each is a stop in the runbook.

## The PM's rulings (2026-12-17)

As they reached the session, which records them unchanged:

> PM amendment, 2026-12-17, replacing Q1 and Q5. The coach wants the promotion as soon as V1 is
> ready, not after Blake.
> Q1 (amended): the earliest ready day, target Fri 2026-12-18: merge, prod plan/apply, site deploy
> (after the coach's phone check of the dev preview), the prompt-promotion re-add and t20's first
> calls. If any read-only check on Thursday fails or the window doesn't fit Friday, stop and tell
> the PM; the fallback is Tue 12-22. t16's hand publish on the next non-Wednesday day after the
> merge.
> Q5 (amended): Thursday 12-17: the runbook, the prod build of dev's site and the read-only prod
> baseline plan (expect "No changes."); report what they show before any Friday step. Say in the
> report what in V1 is not ready for Friday, if anything.
> Q2's dev hold starts at Friday's validate-dev reading; t17 and t20 don't merge before then. Other
> rulings stand.

"Other rulings stand": no other ruling text reached the session, so I built on the proposal's
recommendations, Q2 to Q4 and Q6 to Q9 all **A**. The PM corrects this if that is not what was meant.

## The proposal (2026-12-16), for the PM's ruling

### 1. What dev carries that main lacks

`main` was last promoted on 2026-11-02 (`3f82761`, #810). Its only later commit is the site lane's
Blake announcement (`47a9e62`, #1038, 2026-12-14), and that is already in `dev`. Measured from the
local refs (`origin/main` `47a9e62`, `origin/dev` `455c1da`):

* `git rev-list --count origin/main..origin/dev`: 391 commits, of which 234 are first-parent merges
  covering 128 task ids.
* `git rev-list --count origin/dev..origin/main`: 0, so `back-merge` should pass.
* Tasks by epic: E08 25, E32 17, E09 17, E07 17, E40 15, E06 7, E41 6, E31 6, E05 5, E37 4, E04 3,
  E39 2, E38 2, E30 2.
* `git diff --stat origin/main origin/dev`: 1,577 files.

The changes that reach prod:

| Area | Files | What prod gains |
|---|---|---|
| `config/` | 21 | Prod routes on the 4.x models (`v1-e05-t20`, `v1-e09-t08`): complex_reasoning and deep_audit move to Sonnet 4.6, and high_volume to Haiku 4.5. Main names the 5.5 models, which the account's quotas hold at zero. The profile gets the $10 backstop and $100 a month (`v1-e05-t21`/`t22`), and the federated providers. `config/promoted.yaml` and `config/eval_thresholds.yaml` are new. |
| `prompts/` | 15 | New prompt versions. Prod uses only the pinned ones: card.select 1.1.0, card.markup 1.1.0, model.repair 1.0.0. |
| `infrastructure/` | 22 | In `envs/prod`: prod's Bedrock grant goes from 22 resources to 10 (the root reads both routing files); the cloud run's alerts gain a rule; `evidence_removal` gains `school_rounds.csv`; and there is a new `evidence_search_earlier_seasons` variable, empty in prod. |
| `site/` | 71 | The donate page (`v1-e38-t02`, with a `postbuild` check in `site/package.json`, which only a promotion can carry), the season-end warning, the announcement guard, the results' "West Bend Challenger", and the consent references. |
| `packages/` | most of the rest | Search, find and auto-cut on the promoted card prompts, the parser at `2026.11.03-docx-9` (main: `docx-7`), store sync leaving the run state alone (`v1-e40-t27`), and the pilot's newer work. |
| `.github/workflows/` | 2 | `prompt-promotion.yml` (new), `ci.yml`. |

### 2. What the promotion must pass

1. The PR head is `dev`, opened with the promotion template, `Dev build:` filled in, and
   `Release: none: interim promotion`. It completes no release, so it carries no release Gate.
2. `ci` on the PR. A PR into `main` runs the whole selection in eight parts.
3. `promotion-source` and `back-merge` (promotion-guard).
4. `validate-dev` green on the head commit. It is already posted when the dev head is not moving.
5. `prompt-promotion` must pass, even though it is not required while it is lifted. Measured
   locally today:
   `uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref origin/dev` →
   `### Prompt promotion: pass`, exit 0, 0.8 s. The candidate is
   `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json`, `matched`. The absolute
   rules gate it: unsupported text 0, and every event floor passes (Policy 0.570/0.396, LD
   0.580/0.328, PF 0.459/0.475 against 0.32/0.31, 0.29/0.18, 0.28/0.25). deep_audit and high_volume
   are "gated by name only", and no prompt route is listed.
6. The template's checklist: Charlie's sign-off, then *Back-merge main into dev* dispatched just
   before the merge and green, then **Create a merge commit**.

### 3. The checklist, in order

Each stage is the operator's unless it says otherwise. Every step that writes runs as two blocks,
the plan and then the run (agreement 11). After the ruling, the blocks go into the runbook (Q6). The
long check heredocs stay where they are, cited by file and line, so there is one copy of each.

#### Before Blake (Dec 17-18): only steps that change no prod state

| Step | Who | What | Time | Cost |
|---|---|---|---|---|
| B1 | PM | Rule this proposal. | | |
| B2 | session | Write the ruled checklist into `docs/runbooks` and amend this report (Q6). | ~1 h | |
| B3 | operator | Prod build of dev's site from `dev-preview`, offline: the consent and publishing guards are fatal there, and the donate page's `postbuild` check runs. | ~1 min | 0 |
| B4 | operator | Prod plan from `prod-deploy` at today's `main`, not saved. It should say `No changes.`, which gives the PM a clean baseline for the promotion's plan. | ~2 min | 0 |

**B3**, verbatim from team-website.md:825-833. Where: the `dev-preview` worktree. Success looks
like: the build completes and writes `site/out/`. A failure names the file and the line: fix the
copy in a pull request into dev, then run it again.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch --detach origin/dev
pnpm --dir site install --frozen-lockfile
SITE_ENV=prod SITE_URL=https://wfbdebate.com pnpm --dir site build
```

**B4**, read-only, with no saved plan file to apply by mistake. Where: `prod-deploy`, which is on
`main` at `47a9e62` today with its `owner.auto.tfvars` and an initialised `envs/prod`. Success looks
like `47a9e62` on the log line, nothing from `git status`, and then `No changes.` Anything else goes
to the PM before the promotion: it is drift, and the promotion's plan would carry it too.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
git log -1 --oneline
git status --porcelain
aws sso login --sso-session debate
if env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a Terraform override is set in this shell"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color | tee /tmp/prod-baseline-plan.txt | tail -3; fi
grep -E '^Plan:|No changes|must be replaced|will be destroyed' /tmp/prod-baseline-plan.txt
```

#### Promotion day: Tuesday Dec 22 (never a Wednesday)

| Step | Who | What | Time | Cost |
|---|---|---|---|---|
| P1 | PM | Hold merges into `dev` from P2 until P8, including the bot's refresh pull request (Q2). Confirm that no site-lane change (Blake results, say) is on `main` without its back-merge. | | |
| P2 | operator | Dev's site preview: deploy and smoke (team-website.md:839-866). This is the runbook's order: dev first, then the merge, then prod. | ~5 min | invalidation, free tier |
| P3 | operator | Read the dev head's `validate-dev` status and run the gate locally on that head. | ~1 min | 0 |
| P4 | operator | Open the promotion PR with the body the session writes after the ruling (the task list, the gate's table, manual checks, rollback). | ~1 min | 0 |
| P5 | operator | `gh pr checks --watch`: `ci`, `promotion-source`, `back-merge`, `validate-dev` and `prompt-promotion`, all green. | ~10 min | Actions minutes on a public repository |
| P6 | Charlie | Sign the checklist. Dispatch *Back-merge main into dev* from `dev`, wait for it to go green, and check the PR is still green. | ~5 min | 0 |
| P7 | operator | Merge with a merge commit. | | |
| P8 | operator | Re-add `prompt-promotion` to protect-main (in the UI) and read it back (ac3). | ~2 min | 0 |
| P9 | operator | `prod-deploy`: pull, then `uv sync --all-packages`, then add the invoker line to `owner.auto.tfvars` (t20 step 3). | ~3 min | 0 |
| P10 | operator, then PM | Prod plan, saved as `v1-promotion.tfplan`. Then t20's plan check against it (`BEDROCKPOLICYUPDATE`), and the PM reads the whole resource list. | ~3 min | 0 |
| P11 | operator | Apply the saved plan, only on the PM's word. Then a re-plan reads `No changes.` | ~3 min | cents a month |
| P12 | operator | Prod site deploy and smoke from `prod-deploy` (team-website.md:874-900). | ~5 min | invalidation, free tier |
| P13 | operator | t20 step 5, the `debate-prod-bedrock` profile (bedrock-access.md:441-449, with `ENVIRONMENT=prod`). | ~1 min | 0 |
| P14 | operator | t20 step 6, prod's first calls from `prod-deploy` (bedrock-access.md:764-768, with `WT` set to `prod-deploy`). | ~2 min | 16 Bedrock requests, $0.05 to $0.30 |
| P15 | session | Record P3 to P14 in this report and in t20's and t08's reports. Lift the freeze. | | |

**P3.** Where: this task's worktree. Success looks like `success` and a description naming the
pre-release, then `### Prompt promotion: pass`. Anything else stops the day: dev's head is not
validated, or the gate changed.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t29-v1-promoted-from-dev-to-main
git fetch origin
HEAD_SHA=$(git rev-parse origin/dev)
echo "dev head ${HEAD_SHA}"
gh api "repos/charlesclark2/debate-intelligence/commits/${HEAD_SHA}/status" --jq '.statuses[] | select(.context == "validate-dev") | .state + " " + .description'
uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref "$HEAD_SHA" | head -1
```

**P10, the plan.** Where: `prod-deploy`, after P9. It saves a plan, so it is a separate block from
P11's apply.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git log -1 --oneline
git status --porcelain
aws sso login --sso-session debate
if env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a Terraform override is set in this shell"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod init -input=false >/dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color -out=v1-promotion.tfplan | tee /tmp/v1-promotion-prod-plan.txt | tail -3; fi
grep -E '^Plan:|must be replaced|will be destroyed' /tmp/v1-promotion-prod-plan.txt
grep -E '^  # ' /tmp/v1-promotion-prod-plan.txt
```

What I expect the plan to hold. This is read from the diff, not measured: no plan has run. If B4
read `No changes.`, the plan should hold:

* the Bedrock invoker policy updated (22 resources to 10);
* the invoker account assignment created;
* the cloud run's `launch_refused` rule and target created;
* the `schedule_failed` alarm and the alerts topic's policy updated;
* `evidence_removal`'s inline policy updated.

That is about `3 to add, 4 to change, 0 to destroy`. Then set
`PROMOTION_PLAN='v1-promotion.tfplan'` and run bedrock-access.md:241-245 and its check at :251-318.
It should print `PLAN OK: module.bedrock_access: 1 policy update, and your assignment created; …;
12 removed, none added`. Any destroyed or replaced permission set or assignment prints
`PLAN STOP`. The PM reads that line and the `# ` list together.

**P11, the apply.** Only on the PM's word, from the same shell.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod apply -input=false v1-promotion.tfplan; fi
```

#### The next non-Wednesday day after P15 (Thursday Dec 24, or Monday Dec 28)

| Step | Who | What | Time | Cost |
|---|---|---|---|---|
| N1 | operator | t20 step 7, the spend names, the day after P14 (`v1-e05-t20` report :270-309). The Goal of `v1-e05-t20` can then close. | ~1 min | 0 |
| N2 | operator | t16's hand publish, steps 1 to 8 of caselist-cutover.md:786-1430. It includes prod's function, deployed from `prod-deploy` by evidence-search.md:841-851 (step 11e) in step 7, then prod's first index. This completes the pilot's items 6 to 8. It needs 20 GB free, and the dev lock free. | ~1.5 to 2.5 h, mostly the 15 to 25 min restore and the publishes | ~15 GB of S3 downloads to the Mac (inside AWS's monthly free transfer, an estimate) and ~18k PUTs, under $2 |
| N3 | operator, optional | t07's prod probe (run-lock-conditional-writes.md:137-155, `ENVIRONMENT=prod`), only to record that the deny already live since 2026-11-03 answers `(AccessDenied)`. | ~1 min | 0 |

#### Later, not this promotion's: waits on a stable tag (`v1-e09-t06`) or on E39's own items

| Prod half | Waits on |
|---|---|
| `v1-e09-t08` block 4, prod's first cut on the installed stable build | a stable tag |
| `v1-e40-t02` prod apply B, the coach's prod password, the first prod scheduled login | a stable tag (the image), then E40's home move |
| `v1-e09-t06` tag, release and the coach's install | release numbering (Q3) |
| `v1-e39-t10` prod beta | evidence-search.md items 9 to 12 after N2 (the removal exercise, retiring old parsed directories, the school IT request, the coach's accounts), then the 16 checks at :1501-1553 |

### 4. Each InProgress task's prod half

| Task | Its prod half | Where in the checklist | Its check | After this promotion |
|---|---|---|---|---|
| `v1-e05-t20` prod routes on the 4.x models | tfvars line, plan check, apply, profile, first calls, spend names | P9 to P14, N1 | `PLAN OK …`; `AWSReservedSSO_DebateProdBedrockInvoker`; `first call exit=0` with both models `accepted`; `SPEND NAMES OK` | Succeeded once N1 is recorded |
| `v1-e09-t08` card selection on Sonnet 4.6 | prod's plan (block 2), prod's first cut (block 4) | P10 (block 2, read through t20's check, Q4); block 4 later | block 3b's success with prod's names | InProgress: block 4 waits on a stable tag |
| `v1-e40-t02` token store and login | prod apply A, password, apply B, scheduled login | P10 shows whether apply A is complete (it was applied on 2026-11-03 from #810) | `Apply complete!`, then the first prod login | InProgress: apply B waits on a stable tag |
| `v1-e40-t07` / `v1-e40-t27` | none open: t07 is Succeeded with its deny live since 2026-11-03; t27 is code only | N3, optional | step 4's probe lines | unchanged (both Succeeded) |
| `v1-e40-t16` prod re-parse after a parser bump | the hand publish at docx-9, the function and index together | N2 | caselist-cutover.md:1399-1402 and :1423 | Succeeded once N2 is recorded |
| `v1-e09-t06` stable release | tag, release and install | later | `check_stable_release.py` all `pass` | InProgress (Q3) |
| `v1-e39-t10` prod beta | items 6 to 12, then the beta | item 6 is P7, items 7 and 8 are N2 | evidence-search.md:1501-1553 | InProgress |

### 5. The prompt-promotion re-add (ac3)

The re-add is P8, right after the merge. The check was lifted on 2026-12-14 because a pull request
into `main` reads its workflows from its merge with `main`. `main` had no `prompt-promotion.yml`, so
the site lane's Blake announcement waited on a required check that could never report. Once the
promotion merges, `main` has the workflow. Every later site-lane or hotfix pull request then runs
it, and passes it with "nothing relevant changed". Re-adding it before the merge would block any
site-lane change again. The read-back is prompt-promotion.md's block. It should list
`prompt-promotion` beside `ci`, `promotion-source`, `back-merge` and `validate-dev`:

```bash
gh api repos/charlesclark2/debate-intelligence/rules/branches/main --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'
```

### 6. The consent references

On `main`, the references are Julia MC-2026-004, Ian 005, Astrid 006, Yvette 007. On `dev`, they are
Yvette 004 and Astrid 005 (forms of 2026-11-14), then Julia 006 and Ian 007 (forms of 2026-12-14).
The merge base of the promotion is `main`'s head, so the merge commit's tree for this file is
dev's. P12's prod build runs the consent guard against it. The record after P7 should read 004
Yvette, 005 Astrid, 006 Julia, 007 Ian:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git show origin/main:site/content/media-consent.yaml | grep -B4 'consentReference: MC-2026-00[4-7]' | grep -E 'publishedName|consentReference'
```

### 7. Blake (Dec 19-21): what runs before it, and what waits

**Before, safely:** B1 to B4. They change no prod state, and nothing a student or parent sees
changes. The promotion merge itself would change nothing in prod either, but every step after it
(the applies, the site and the function) is a change that someone has to be free to watch and roll
back. During Blake the coach is at the tournament and may need the site lane for results. A
promotion open across Blake would also hold dev still while t17 and t20 record against it from
Thursday.

**After:** P1 onward. A Blake results change through the site lane must be on `main` and
back-merged into `dev` before P3, or `back-merge` fails the promotion.

### 8. What could go wrong, and the rollback

| What | Seen as | Response |
|---|---|---|
| `dev` moves while the PR is open | `validate-dev` pending on the new head, merge blocked | Q2's freeze. Otherwise wait for the new head's pre-release and validation (~10 min). |
| `ci`'s whole selection fails on a test the affected sets missed | a red part on the PR | Not merged. A fix goes into `dev` by a task PR; the promotion waits for it. |
| B4 shows drift | anything other than `No changes.` | The PM reads it before P10. Nothing is applied on top of an unexplained change. |
| The plan destroys or replaces an assignment or permission set | t20's check prints `PLAN STOP` | Not applied. Re-plan after the cause is found (most likely an `owner.auto.tfvars` line missing). |
| An apply stops partway | an error from the apply | Plan again, read it, apply the new plan; never rerun the old file (evidence-search.md:877-878). |
| The prod site build fails | the consent or publishing guard names a file | The prod deploy is not made, and prod keeps serving the old `main` build. The fix goes through `dev` (B3 is there to find this earlier). |
| The prod site is wrong after the deploy | `site_smoke.py` fails, or it looks wrong | team-website.md:994-1054: a revert on a `hotfix/` branch into `main`, then deploy `main`, then back-merge. Do not redeploy to "see if it fixes it". |
| A first prod call is refused | `MODEL_ACCESS_DENIED`, or a probe refused | Stop and send the file to the PM. Nobody runs prod's routes yet: no stable build carries them. |
| Prod's function or index is wrong after N2 | step 7's checks, or `/healthz` | evidence-search.md:2373-2415: point the function at the previous digest (the repository keeps five), checking the index format first. Prod has no index today and no users before the beta. |

**Rollback as a whole.** I propose no revert of the merge itself. Prod moves only through the
operator's steps, so stopping at any step leaves prod where it was, and each piece above has its
own way back. A `git revert -m 1` of a 391-commit merge would make the next promotion
re-introduce everything through a revert of the revert. It is the last resort, on the site's
hotfix path (Q9). The CLI rolls back by itself: nobody's installed build changes until a stable
tag is cut and installed.

### 9. What the reports and runbooks say that is now wrong

These come out of reading for the checklist. The runbook written after the ruling corrects the
first five where they are in this task's packages. The rest go to the PM.

1. **t08's block 2 will print `PLAN STOP` for two things.** The PM's note expects it to name the
   assignment creation (t08 report :442-445). The promotion's plan also holds t20's policy
   update, 22 resources to 10, because prod's root reads main's prod routing file, which names the
   5.5 models (`origin/main:infrastructure/envs/prod/bedrock_access.tf` :28-31). t20's check is the
   gate (Q4).
2. **Budget figures are out of date.** t08 uses prod's $3 a day (:30-33, :137), and t20 says "$50
   monthly" (:17). Dev's prod profile is a $10 backstop and $100 a month with accrual. The largest
   card reservation, $0.685776, still fits.
3. **bedrock-access.md's prod first-call worktree block** (:744-754) runs `git switch --detach
   origin/main`. Used in `prod-deploy`, that would take the deploy worktree off the `main`
   branch. P14 runs only the call block (:764-768) there.
4. **run-lock-conditional-writes.md's prod pass cannot print `PLAN OK`.** Its plan check accepts
   only the bucket policy gaining the deny, which prod has had since 2026-11-03. Its "Before you
   start" block also switches to `origin/dev` (:82). N3 uses the probe alone.
5. **t02's open row says prod's plan is `17 to add`** (:724). Apply A rode in #810's prod apply on
   2026-11-03 (evidence-search.md:856-869). The record does not say whether prod's
   `owner.auto.tfvars` named the secret writer and run deployer then. P10 shows it.
6. **branching-and-environments.md says prod deploys "Automatic on merge to `main`"** (the
   Environments table). That is V2's plan (`v2-e12-t07`). Today every prod deploy is an operator
   command. This file is in `docs/process`, inside this task's packages (Q6).
7. **t06's install block** (report :249-262) is written for a student's laptop, and it warns
   against a plain install on the operator's Mac because that would replace the launchd agent's
   build. The PM's amendment of 2026-12-17 makes the install the coach's, on his Mac. That is
   `v1-e09-t06`'s to settle.
8. **The promotion template's checklist** does not name `prompt-promotion` (a follow-up of t04's
   review). `.github/` is outside this task's packages.

### 10. Questions for the PM

**Q1. When does the promotion run?**
* **A (recommended):** Tuesday Dec 22 for P1 to P15. N2 (t16's publish) on the next
  non-Wednesday day, Thursday Dec 24 or Monday Dec 28, and N1 the day after P14.
* **B:** everything on Dec 22, N2 included. That makes a 4 to 5 hour day.
* **C:** after the holidays (Dec 28 onward). This would leave the student pilot little of its week
  before 2027-01-01.

Why A: the spec's Dec 23 is a Wednesday, and every prod step refuses one. N2 is the long step, and
it has its own day rules. A keeps the merge day to about two hours with the PM reading.

**Q2. Is `dev` held still during the promotion?**
* **A (recommended):** no merges into `dev` from P3 until P7, the bot's refresh pull request
  included. The PM announces the hold and lifts it at P15.
* **B:** no hold. Each move waits for the new head's pre-release and validation.

Why A: every merge into `dev` is followed by a refresh pull request, so one merge moves the head
twice. t17 and t20 merge into `dev` from Thursday.

**Q3. What about the prod halves that need a stable build?**
* **A (recommended):** t29 records that t08's block 4, t02's apply B and t06 wait on a stable tag,
  which ac2 allows. Release numbering (the version source is `1.1.0`, and releases v1.1 to v1.5 are
  all untagged) goes to `v1-e09-t06` or a PM batch.
* **B:** the PM settles the numbering now so a tag can be cut in this window. That is a scope
  change to t06, not this task.

Why A: `check_stable_release.py` refuses `v1.1.0` today (epics `Pending`, CHANGELOG "Not yet
released"). A `v1.5.0` would need E09 itself `Succeeded`, and E09 includes t06 and t29.

**Q4. What gates the promotion's prod plan?**
* **A (recommended):** one prod plan, from `prod-deploy`. t20's check (`BEDROCKPOLICYUPDATE`) plus
  the PM reading the whole resource list. t08's block 2 is recorded as met by it, since t08
  changes no resource and its expected 10 resources are t20's.
* **B:** run both checks, t08's `BEDROCKPOLICYUNCHANGED` as well, and reconcile its expected
  `PLAN STOP` by hand.

Why A: t08's check cannot pass on this plan, by design. One prod plan a weekend is the runbooks'
rule.

**Q5. What runs before Blake?**
* **A (recommended):** B1 to B4 only.
* **B:** the merge as well (Dec 17-18), with the prod steps after Blake.
* **C:** nothing; rule the proposal after Blake.

Why A: B3 and B4 find a guard failure or drift while there is still time to fix it through
`dev`, and they change nothing. B would put a `main` nobody has deployed under any site-lane change
made at Blake, and hold `dev` still while t17 and t20 record.

**Q6. Where does the checklist go?**
* **A (recommended):** a new `docs/runbooks/dev-to-main-promotion.md`. It holds the reusable order
  (gates, prod pieces, rollback) and this promotion's prod halves with their record. It also
  corrects branching-and-environments.md's "Automatic on merge" row and the runbook errors in
  section 9, items 3 and 4.
* **B:** a one-off `docs/runbooks/v1-promotion-2026-12.md`.
* **C:** a section in branching-and-environments.md.

Why A: the next promotion needs the same order, and today it is spread over eight runbooks.

**Q7. t02 and t07 in prod?**
* **A (recommended):** P10 shows whether t02's apply A is complete in prod. The coach's prod
  password waits for apply B, because a stored password has no use without the prod run. t07's
  probe (N3) is recorded once, optionally.
* **B:** the coach writes prod's Tabroom password now, so apply B is the only step left.

Why A: a password stored months before any login reads it is one more secret to rotate.

**Q8. Is the site deployed on promotion day?**
* **A (recommended):** yes, P12, after P2's dev preview has been looked at on a phone. The donate
  page, the season-end warning and the corrected consent references go public.
* **B:** hold P12 until the coach has reviewed the donate page on dev. The next site-lane deploy
  publishes all of it anyway, since it deploys `main`.

Why A: holding it only delays the change. The first site-lane change after the merge publishes the
same pages, with less attention on them.

**Q9. How is the promotion rolled back?**
* **A (recommended):** piece by piece, as section 8 sets out. A revert of the merge only on the
  site's hotfix path, as a last resort.
* **B:** a single "revert the promotion" procedure in the runbook.

Why A: prod moves only through operator steps, so each piece rolls back on its own. A revert of the
merge costs the next promotion a revert of the revert.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `promotion-checklist` | WRITTEN, for the PM's read | The proposal was ruled on 2026-12-17. [`docs/runbooks/dev-to-main-promotion.md`](../runbooks/dev-to-main-promotion.md) follows the ruling. |
| `promotion-and-prod-halves` | NOT STARTED | Thursday's checks T1 to T3, then Friday's F1 to F13, all the operator's. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the promotion checklist is in docs/runbooks, ruled by the PM before the promotion, and lists each prod half with its task, order and check, the prompt-promotion re-add and the consent references | NOT RUN | The runbook is written to the ruling of 2026-12-17. It lists every prod half with its task, step, order and check ("The prod halves at a glance"), the re-add (F6) and the consent references (F10). It passes once the PM has read the written runbook before Friday. |
| ac2: the promotion PR merged with validate-dev green, prod deployed, prod's smoke passed, and each prod half's check recorded (or the reason it waits) | NOT RUN | Friday's F1 to F12, then the hand publish. The reasons t08, t02 and t06 wait are in the runbook ("Later"). |
| ac3: protect-main requires prompt-promotion again, read back from the ruleset | NOT RUN | The operator's, at F6, after the merge. |
| Node `promotion-checklist`: Checklist ruled | NOT RUN | The proposal is ruled; the PM's read of the runbook closes it. |
| Node `promotion-and-prod-halves`: Prod caught up | NOT RUN | Friday onward. |

**Thursday's check the session could run itself.** The prod build of `dev`'s site, offline, in this
worktree. Its `site/` is identical to `origin/dev` (`git diff --quiet origin/dev HEAD -- site`).
`pnpm --dir site install --frozen-lockfile --offline` (3.2 s), then
`NEXT_TELEMETRY_DISABLED=1 SITE_ENV=prod SITE_URL=https://wfbdebate.com .venv/bin/python
scripts/hard_stop.py 115 pnpm --dir site build` → exit 0:

* 20 static pages, `/donate` among them;
* no guard warning or error;
* the `postbuild` check: `donate page check: passed (policy 1.0, check instructions shown verbatim,
  no payment link).`

The consent and publishing guards are fatal in a prod build, so they passed on dev's references.
The operator's T1 runs the same build from `dev-preview` as the runbook's record. T2 and T3 need AWS,
so they are the operator's.

Measurements for the proposal (local, read-only, no network):

* `git rev-list --count origin/main..origin/dev` → `391`; `origin/dev..origin/main` → `0`.
* `git log --first-parent origin/main..origin/dev` → 234 merges, 128 task ids.
* `uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref origin/dev` →
  `### Prompt promotion: pass`, exit 0.
* `uv run scripts/validate_specs.py --require-succeeded v1-e09-t04-prompt-promotion-gate` →
  `Succeeded`, so the prerequisite is met.
* `DOCX_PARSER_VERSION`: `origin/main` `2026.10.27-docx-7`, `origin/dev` `2026.11.03-docx-9`.
* `packages/debate_cli/pyproject.toml` version `1.1.0`; the only stable tag is `v1.0.0`; E29, E30,
  E31 and E34 are `Pending`.
* `prod-deploy` is on `main` at `47a9e62`, holds `infrastructure/envs/prod/owner.auto.tfvars`
  (checked for existence only), and has an initialised `envs/prod`.

**The checks before this report**, after the last change:

* `uv run scripts/affected_tests.py` chose 102 of 868 test files from 6 changed files.
* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` ran to
  the end: `3851 passed in 218.58s`, exit 0.
* The slow tier reached two files. Their only slow tests are the two Lambda-image SQLite checks
  that are left to validate-dev, so `no tests ran`, which the script reads as passed.
* The proposal's earlier run, on the report alone: 49 files, `2394 passed in 111.50s`.
* `scripts/check_command_blocks.py --base origin/dev`: OK, 798 blocks.
* `scripts/check_links.py`: OK, 4336 links and anchors.
* `scripts/validate_specs.py`: OK.
* No Python changed, so ruff, pyright and lint-imports have nothing new to check.

## Files changed

* `docs/runbooks/dev-to-main-promotion.md` (new): the promotion's order, the rollback, and
  December's checklist with its record.
* `docs/process/branching-and-environments.md`: the Environments table's Deploy row. In V1 nothing
  deploys on a merge; the automatic deploy is V2's plan.
* `docs/runbooks/bedrock-access.md`: in the promotion's own worktree, skip the prod worktree block,
  so `prod-deploy` stays on `main`.
* `docs/runbooks/run-lock-conditional-writes.md`: prod has had the deny since 2026-11-03, so the
  prod pass is the probe alone, from `main`.
* `docs/session-reports/v1-e09-t29-v1-promoted-from-dev-to-main.md`: this report.

## Deviations from the spec

* **Timing.** The spec's comment plans the promotion "after the Blake tournament … about Dec
  22-23". The PM's amendment of 2026-12-17 moves it to Friday Dec 18, with Dec 22 as the fallback.
  I left the spec unchanged; amending it is the PM's.
* **The hand publish's day.** The ruling puts it on "the next non-Wednesday day after the merge".
  After a Friday merge that is Saturday Dec 19, the first day of Blake. The publish takes 1.5 to 2.5
  hours of the operator's attention, so the runbook names Tuesday Dec 22 as the first day after
  Blake, and leaves Saturday to the coach's choice. The PM rules if Saturday is meant.

## Decisions and assumptions

* **"Other rulings stand"** is read as the proposal's recommendations: Q2 to Q4 and Q6 to Q9, all
  **A**. No other ruling text reached the session.
* **The runbook cites the long check blocks by section rather than copying them**, so each has one
  copy. The new blocks are only those no runbook had: the baseline plan, the head reading, the
  pull request, the sweep, the merge, the promotion's plan and apply, and the consent record.
* **The pull request's body is written on Friday from F1's output**, because the task list and
  the dev build depend on Friday's head.
* **Research was split** across three read-only reading passes. I checked the claims the
  checklist rests on myself.
* **Cost estimates** for the hand publish's S3 transfer are not measured. Every other figure comes
  from the cited report or runbook.

## Operator follow-ups

Thursday Dec 17, all read-only for prod: T1, T2 and T3 of
[the runbook](../runbooks/dev-to-main-promotion.md#thursday-2026-12-17-the-read-only-checks), in
order. Paste each result back before any Friday step.

**T1. The prod build of `dev`'s site** (~1 min). Where: `dev-preview`. Success looks like the build
completing, then `donate page check: passed (…)`.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch --detach origin/dev
pnpm --dir site install --frozen-lockfile
SITE_ENV=prod SITE_URL=https://wfbdebate.com pnpm --dir site build
```

**T2. Prod's baseline plan, not saved** (~2 min). Where: `prod-deploy`. Success looks like `main`'s
head on the log line, nothing from `git status`, then `No changes.` Anything else: send the `Plan:`
line and `grep -E '^  # ' /tmp/prod-baseline-plan.txt` to the PM, and stop.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
git log -1 --oneline
git status --porcelain
aws sso login --sso-session debate
if env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a Terraform override is set in this shell"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -no-color | tee /tmp/prod-baseline-plan.txt | tail -3; fi
grep -E '^Plan:|No changes|must be replaced|will be destroyed' /tmp/prod-baseline-plan.txt
```

**T3. The dev preview, for the coach's phone check** (~5 min). Where: `dev-preview`, after T1. It
changes the dev site only. Success looks like `Deployed <sha> to dev: https://dev.wfbdebate.com`,
then `All N checks passed.`, then the commit to keep for Friday.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
aws sso login --sso-session debate
scripts/site_deploy.sh dev
uv run scripts/site_smoke.py --env dev --url https://dev.wfbdebate.com --expect-sha "$(git rev-parse HEAD)"
git rev-parse HEAD
```

Friday's blocks (F1 to F13) are in the runbook, each to be run on the PM's go after Thursday's
results.

## Follow-up work

* The promotion template's checklist should name `prompt-promotion` (`.github/`, outside this task;
  t04's follow-up).
* Release numbering and the coach's install (`v1-e09-t06`, Q3): no stable tag can be cut until
  it is settled.
* The stale figures in t08's report ($3 a day) and t20's ($50 a month), and t02's open row
  (`17 to add`): the PM's, in those tasks' records.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17

**Notes:**

Accepted as a partial close.

* **Rulings.** Q2 to Q4 and Q6 to Q9 are A, as the session read them. Q1 and Q5 are as amended:
  target Fri 12-18, fallback Tue 12-22.
* **ac1: PASS.** The PM has read the runbook as reported: the order, the prod halves with their
  task, step and check, the re-add at F6, and the consent record at F10.
* **Deviation 1:** amend the spec's timing comment to the ruling in this branch.
* **Deviation 2: CONFIRMED.** The hand publish (N2) is Tue 12-22, not Saturday.
* **Section 9's fixes are accepted.** Items 2, 5, 7 and 8 go to the next PM batch.
* **Still open.** ac2, ac3 and the second node stay open for Thursday's T1 to T3 and Friday's F1
  to F13. The Goal stays `InProgress`.

Commit. Don't push or open a PR.

## After the PM review

Done by the session in this branch:

* The spec's timing comment now records the ruling (Deviation 1).
* The runbook's hand publish is dated Tuesday 2026-12-22 (Deviation 2).
* The PM's review is in the template's PM review slot, not appended after it. An appended second
  review leaves the empty `PENDING` slot counted as an earlier review. Then
  `scripts/task pr --partial` reads only the appended section for open items, and finds none; two
  tests in `tests/scripts/test_task_restart.py` failed on it. The PR body would also show the empty
  slot. The PM's text is unchanged.

ac2 and ac3 stay NOT RUN until Thursday's T1 to T3 and Friday's F1 to F13 are recorded.

Checks after these changes:

* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` chose
  102 of 868 files and ran them to the end: `3853 passed in 259.74s`, exit 0. The slow tier reached
  only the two Lambda-image SQLite checks left to validate-dev.
* The run before the fix, with the appended review: `2 failed, 3850 passed`. Both failures were in
  `test_task_restart.py`, on this report.
* `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` and
  `scripts/validate_specs.py`: OK.

## Resumed 2026-12-17: the promotion's pull request, and the record of the day

**Where it stands.** F1 passed on 2026-12-17 at 19:44 CT, as the operator reported it, and the hold
on `dev` is on. The session wrote F2's pull request body from that head. F2 onward is the operator's.

**T2 was not clean, and the PM accepted it (ruling A, 2026-12-17).** The saved output
(`/tmp/prod-baseline-plan.txt`, 2026-12-17 11:00) reads `Plan: 2 to add, 0 to change, 0 to destroy`
where the runbook expected `No changes.` Both additions are recorded as deviations below.

The runbook now says, as ruled:

* F8 expects about `4 to add, 4 to change, 0 to destroy`. This is an estimate, not a measured plan.
* The operator reads the real plan before F9, and any destroy stops the run. The PM's own read before
  F9 stays as it was.
* After F9, the coach confirms AWS's subscription email, and a block checks that the subscription
  shows `Confirmed`. The record has a row for it.

The session also made F8's list of changes print `<user>` in place of the operator's user name, which
the invoker assignment's address carries.

### Deviations recorded on 2026-12-17

* **The baseline plan adds the Bedrock invoker assignment.** Expected: its line was already in
  `prod-deploy`'s variables file, before F7 would have added it. F9 creates it.
* **The baseline plan adds the run alerts' email subscription.** It was removed outside Terraform,
  probably because it was never confirmed (unverified). F9 recreates it and the coach confirms it.
  Prod schedules no caselist run, so no run alert was missed.

### Follow-up for the next PM batch

* A check that the alerts subscription is confirmed. Today nothing reports an unconfirmed one: T2
  showed the loss only once the subscription was gone.

### What else T2 showed, and where each criterion stands

**Also from T2, for `v1-e40-t02`:** prod's variables file names no caselist password writer and no run
deployer, so both permission sets have nobody assigned.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The PM's review above. |
| ac2: promotion merged, prod deployed and smoke-checked, each prod half recorded | NOT RUN | F1 PASS. F2 onward is open. |
| ac3: protect-main requires prompt-promotion again | NOT RUN | F6, after the merge. |
| Node `promotion-checklist` | PASS | The PM's review above. |
| Node `promotion-and-prod-halves` | NOT RUN | F2 onward is open. |

Checks on the pull request's body, all local:

* `scripts/check_promotion_source.py template --body-file …` → `OK: Every required template line is
  filled in: Dev build.`
* `scripts/check_promotion_source.py source` and `back-merge`, `dev` into `main` → `OK`.
* The task list comes from dev's 243 first-parent merges: 132 tasks, 127 of them `Succeeded`.
* The coach's phone check passed, as the operator reported on 2026-12-18: everything looked good.
  T1's result and T3's smoke check have not been reported to this session. The body carries the
  smoke check and the phone check as boxes for Charlie to tick.

The affected set (`hard_stop.py 580 affected_tests.py --run --slow`), run again after the ruling's
edits: 3536 passed, 1 failed in 178.74 s, and no slow test selected. The failure is
`test_an_existing_accepted_report_still_reads_accepted` for this report. It reads the empty review
below as `PENDING`, which the resumed-task rule asks for, so it stays red until the PM's verdict is
in that slot. The test was not changed.

## Resumed 2026-12-18: the PM's rulings for the promotion day

As they reached the session, recorded unchanged:

> PM rulings, 2026-12-18 (v1-e09-t29). Append; don't edit earlier text.
> 1. A: GO for F2-F7 today, once item 2 is closed and every F3 check is green. Any red check stops
>    before F5.
> 2. T1 and T3: the PM has no recorded result for either. Rerun both before the merge (T1 prod build
>    of dev's site, expect "donate page check: passed"; T3 smoke check of the dev preview, expect
>    "All N checks passed.") and record the output in the report.
> 3. Hold CONFIRMED: nothing merges into dev, the refresh bot's PR included, until the PM lifts it at
>    F13. If the head moves anyway, stop and return to F1.
> 4. F8 -> F9: paste the real prod plan to the PM; the PM is available all day. Expected about 4 add,
>    4 change, 0 destroy. Any destroy stops the run.
> 5. F12 -> F13: paste the record of prod's first Bedrock calls; the PM lifts the hold after reading
>    it.
>
> 6-10: noted for the next PM batch (alerts subscription check, prod caselist password writer and run
> deployer assignments before v1-e40-t02 apply B, release numbering and stable-install Mac for
> v1-e09-t06, stale budget and "17 to add" records, prompt-promotion in the promotion template
> checklist). None blocks today.
>
> ac2 and ac3 stay NOT RUN until the PM review after F13.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac2: promotion merged, prod deployed and smoke-checked, each prod half recorded | NOT RUN | Waits on the PM's review after F13. |
| ac3: protect-main requires prompt-promotion again | NOT RUN | F6, then the PM's review after F13. |

### T1 and T3, rerun before the merge (ruling 2): both PASS

The operator ran both on 2026-12-18. `dev`'s head was still `c93d294`, F1's head.

**T1, the prod build of `dev`'s site**, at `c93d294` (the route list is left out):

```text
head ok
✓ Compiled successfully in 720ms
✓ Finished TypeScript in 1129ms
✓ Generating static pages using 10 workers (20/20) in 579ms
donate page check: passed (policy 1.0, check instructions shown verbatim, no payment link).
```

**T3, the smoke check of the dev preview**, at `d1424f5`, the commit the coach looked at on a phone.
`site/` is the same there and at `c93d294`, so the preview was not deployed again. The 13 pages each
passed `page`, `headers` and `noindex`; those 39 lines are left out:

```text
[PASS] https redirect: 301 to https://dev.wfbdebate.com/
[PASS] sitemap: 13 pages listed
[PASS] season schedule panel: on the home page
[PASS] unfilled facts: 0 page(s) on the preview: none. A prod build would refuse them.
[PASS] faq disclosures: 17 questions open individually
[PASS] calendar file: text/calendar, 8 events
[PASS] robots.txt: disallows everything
[PASS] version.json: commit d1424f5a44b2e3b8d46d249b545935e03600e34f
All 47 checks passed.
```

Item 2 of the rulings is closed, so F2 to F7 may run, with F5 only on green F3 checks.

### F2 and F3: the pull request is open and every check passes

The operator opened PR #1067 on 2026-12-18. `gh pr checks 1067 --watch` ended with `All checks were
successful`, `0 cancelled, 0 failing, 45 successful, 5 skipped, and 0 pending checks`. `ci`,
`promotion-source`, `back-merge`, `validate-dev` (`v1.1.0-dev.554`) and `prompt-promotion` are all
among the passes.

The five skipped are `slow-tests` (push and pull request), and `coverage`, `test-durations` (both
pull request) and `dispatch-ci`.

### F4: the back-merge check before the merge passes

On 2026-12-18 the operator dispatched *Back-merge main into dev* from `dev` (run 50319991053). Both
jobs finished green, and the first found nothing on `main` that `dev` lacks. Read again after it,
#1067's checks were 45 successful, 5 skipped, none failing. `dev` was at `c93d294` and `main` at
`47a9e62`, both unmoved since F1.

### F5: merged. F6: not in place yet

The operator merged #1067 on 2026-12-18 with a merge commit, `a42b615`, whose parents are `47a9e62`
and `c93d294`. `git diff --stat origin/main origin/dev` printed nothing, and `dev` is still at
`c93d294`.

F6's first read-back listed `ci`, `promotion-source`, `back-merge` and `validate-dev`, without
`prompt-promotion`. So ac3 is not met, and the step is to be done again.

### F7: `prod-deploy` is at the merge

On 2026-12-18 the operator moved `prod-deploy` to `a42b615`. `git status --porcelain` printed
nothing, `uv sync --all-packages` finished, and the variables file holds one
`bedrock_invoker_user_names` line.

### F6: `prompt-promotion` is required again

On 2026-12-18 the second read-back of `protect-main`'s required checks listed `ci`,
`promotion-source`, `back-merge`, `validate-dev` and `prompt-promotion`. That is what ac3 asks for.
By ruling, ac3 stays NOT RUN until the PM's review after F13.

### F8: the real prod plan, read against the expected list

The operator saved the plan on 2026-12-18: `Plan: 4 to add, 4 to change, 0 to destroy.` The session
read a copy with the owner's values, account id, user id and email masked. It holds the eight
expected changes and nothing else:

| Resource | Action | What it does |
|---|---|---|
| Bedrock invoker assignment | create | The operator's, T2's first deviation. |
| Bedrock invoker's inline policy | update | Removes the twelve 5.5 resources, adds none, leaves ten. |
| `launch_refused` event rule | create | Alerts when ECS refuses a schedule's start. |
| `launch_refused` event target | create | Sends it to the alerts topic. |
| `schedule_failed` alarm | update | Counts messages sent to the dead-letter queues, over 6 periods. |
| Alerts topic's policy | update | The plan shows the new text as `(known after apply)`, because it names the new rule. The module's diff adds that one rule to the publishers and changes nothing else. |
| Coach's email subscription | create | T2's second deviation. |
| `evidence_removal`'s inline policy | update | Adds `school_rounds.csv`, and removes nothing. |

Open: the runbook's Bedrock plan check (`PLAN OK`), and the PM's read and word for F9.

### F8 closed: the Bedrock check passes, and the PM's word for F9

The operator ran the runbook's `BEDROCKPOLICYUPDATE` check on the saved plan, and the PM ruled. As
the ruling reached the session, recorded unchanged:

> PM ruling, 2026-12-18 (v1-e09-t29). F8 -> F9: A, GO. Apply the saved plan v1-promotion.tfplan as
> read: 4 to add, 4 to change, 0 to destroy, nothing replaced. Bedrock check: "PLAN OK:
> module.bedrock_access: 1 policy update, and your assignment created; bedrock:InvokeModel on 10
> resources, 6 Claude models through the 2 profiles; 12 removed, none added; changes outside
> module.bedrock_access: 6; permission sets or account assignments created in the whole plan: 1, none
> destroyed or replaced". Accepted as read: items 1-8, including the alerts topic policy (item 7)
> shown as "known after apply", whose code change adds only the launch_refused rule as a publisher;
> check the applied policy text after F9 and record it. The two warnings (no caselist password
> writer, no run deployer) stay on the next PM batch. F6 recorded: protect-main requires all five
> checks, prompt-promotion included. After F9, the coach confirms the alerts subscription email and
> the subscription shows Confirmed. Then continue to F12 and send the PM the record of prod's first
> Bedrock calls before F13.

### F9: applied, and the alerts subscription is confirmed

On 2026-12-18 the operator applied the saved plan: `Apply complete! Resources: 4 added, 4 changed, 0
destroyed.` The plan run after it read `No changes. Your infrastructure matches the configuration.`

**The applied alerts policy** (the PM's check on item 7), read from SNS and compared with the
expected publishers:

```text
TheseRulesPublish: credentials-key-changed, credentials-secret-policy-changed, launch-refused, login-role-changed, login-stopped, login-task-changed, password-read, run-stopped
TheseAlarmsPublish: run-late, schedule-failed
POLICY OK: 8 rules and 2 alarms publish, launch-refused among them; nothing else
```

Each name carries the prefix `debate-prod-caselist-`. The check also holds each statement to
`sns:Publish`, its one AWS service, the alerts topic and the expected conditions.

**The subscription.** The coach followed the link in AWS's email, and the check printed `Confirmed`.
T2's two deviations are closed.

### F10 and F11: the prod site is live at the merge, and the prod profile works

**F10.** On 2026-12-18 the operator ran `scripts/site_deploy.sh prod` from `prod-deploy` at
`a42b615`. The guard printed `clean, on main, and equal to origin/main.`, the prod build made 20
pages, and the donate page check passed. The build's time is 15:17 UTC and its invalidation
`I5VN9B5MCBP8438ARBWQ4ZIK8Y`. The smoke check ended `All 47 checks passed.`: all 13 pages answer 200
and are indexable, no fact is unfilled, `robots.txt` allows crawling, and `version.json` names
`a42b615`.

**The consent references**, read by the session from `origin/main`'s
`site/content/media-consent.yaml`, are MC-2026-004, 005, 006 and 007, each beside the name the
runbook's F10 lists.

**F11.** The new profile `debate-prod-bedrock` signs in as
`AWSReservedSSO_DebateProdBedrockInvoker`.

### F12 and F13: prod's first calls are accepted, and the hold is lifted

As the ruling reached the session, recorded unchanged:

> PM ruling, 2026-12-18 (v1-e09-t29). F12 -> F13: A. Record ACCEPTED: first call exit=0; sonnet-4-6
> (complex_reasoning, deep_audit) and haiku-4-5 (high_volume) adapter calls accepted;
> titan-embed-text-v2 (1024 dims) and cohere rerank-v3-5 accepted; 15 accepted, 7470 in / 538 out
> tokens. The one refusal (haiku-4-5 "effort low": model does not support effort) is a probe, not
> the adapter's call; record as a deviation. Follow-up for the next PM batch: a test that no prod
> route or prompt sends effort to a model that refuses it (high_volume/haiku-4-5). F9-F11 recorded as
> reported (plan after apply "No changes."; alerts policy 8 rules + 2 alarms incl. launch-refused;
> subscription Confirmed; site a42b615 "All 47 checks passed.", consent refs MC-2026-004 to 007;
> DebateProdBedrockInvoker). F13: the hold on dev is LIFTED. Write the resumed report for PM review
> (ac2, ac3).

The session read the saved output (`/tmp/bedrock-first-call-prod.md`), and it agrees with the ruling.

## Resumed 2026-12-18: the report for the PM's review of ac2 and ac3

**V1 is promoted.** #1067 merged `dev` into `main` as `a42b615`. Prod's Terraform and website are at
that merge, prod's Bedrock routes answer, and `protect-main` requires `prompt-promotion` again. One
piece of prod has not caught up: its evidence search index, which is Tuesday's hand publish.

### Acceptance criteria

The PM ruled that ac2 and ac3 stay NOT RUN until this review. The evidence for each is complete:

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The PM's review of 2026-12-17. |
| ac2: promotion merged with validate-dev green | NOT RUN until the PM's review | `gh pr checks 1067` → 45 successful, none failing, `validate-dev` on `v1.1.0-dev.554`; `gh pr merge 1067 --merge` → `a42b615`. |
| ac2: prod deploys | NOT RUN until the PM's review | `terraform apply v1-promotion.tfplan` → `4 added, 4 changed, 0 destroyed`, then `No changes.`; `site_deploy.sh prod` → `Deployed a42b615… to prod`. |
| ac2: prod's smoke passes | NOT RUN until the PM's review | `site_smoke.py --env prod` → `All 47 checks passed.` |
| ac2: each prod half's check recorded in its task, or the reason it waits | NOT RUN until the PM's review | A dated record in each of the five tasks' reports; the table below. |
| ac3: protect-main requires prompt-promotion, read back | NOT RUN until the PM's review | `gh api …/rules/branches/main` → `ci`, `promotion-source`, `back-merge`, `validate-dev`, `prompt-promotion`. |
| Node `promotion-checklist` | PASS | The PM's review of 2026-12-17. |
| Node `promotion-and-prod-halves` | NOT RUN until the PM's review | Prod deploys, the smoke passes and the check is required, as above. |

| Prod half | Done on 2026-12-18 | What it waits for |
|---|---|---|
| `v1-e05-t20` prod routes on the 4.x models | grant, assignment, profile, first calls | the spend names, from 2026-12-19 |
| `v1-e09-t08` card selection on Sonnet 4.6 | the plan | a stable tag, for prod's first cut |
| `v1-e40-t02` token store and login | the plan shows nothing left of apply A | a stable tag, then apply B |
| `v1-e40-t16` prod re-parse | the merge it waited for | the hand publish, Tuesday 2026-12-22 |
| `v1-e39-t10` prod beta | the merge it waited for | the hand publish, then its items 9 to 12 |

### Question for the PM: does this task close now?

* **A (recommended):** ac2 and ac3 PASS, and the Goal becomes `Succeeded`.
* **B:** ac3 PASS, and ac2 stays open until the hand publish is recorded. The Goal stays
  `InProgress`, and the task needs another session after Tuesday.

Why A: ac2 asks for each half's check "or the reason it waits", and both are recorded. What is left
belongs to other tasks that are still open, so nothing is lost by closing this one.

### Deviations

* **T2's two**, the invoker assignment and the alerts subscription: recorded above, both closed by F9
  and the coach's confirmation.
* **Prod's first calls had one refusal:** `effort low` on Haiku 4.5, "This model does not support the
  effort parameter." It is a probe, not the adapter's own call, and dev's run had the same refusal.
  No route in `config/model_routing.prod.yaml` sets an effort today.
* **Records in five other tasks' reports.** `docs/session-reports` is not in this task's packages,
  but ac2 and the runbook's F13 put each half's record in its task. Each is a section added at the
  end, with nothing above it changed.
* **One `git fetch origin` by the session**, on 2026-12-18 after F13. Network calls are the
  operator's. It was read-only, and it found `dev` and `main` unmoved.

### Files changed since the last review

* `docs/runbooks/dev-to-main-promotion.md`: the record, F8's expected plan and masked output, and the
  coach's confirmation after F9.
* This report, and the promotion record in the reports of `v1-e05-t20`, `v1-e09-t08`, `v1-e40-t02`,
  `v1-e40-t16` and `v1-e39-t10`.

### Operator follow-ups

1. **The spend names** (`v1-e05-t20` step 7), any day from 2026-12-19 except the first of a month:
   the block in [that report](v1-e05-t20-prod-routes-on-the-4x-models.md#operator-follow-ups), with
   `WT` set to `prod-deploy`. It should print `SPEND NAMES OK: nothing to add`.
2. **The hand publish** (`v1-e40-t16`), Tuesday 2026-12-22:
   [caselist-cutover.md](../runbooks/caselist-cutover.md#until-the-promotion-prod-is-published-by-hand),
   steps 1 to 8, about 1.5 to 2.5 hours.

### For the next PM batch

* A test that no prod route or prompt sends an effort to a model that refuses it.
* A check that the run alerts subscription is confirmed.
* Prod's caselist password writer and run deployer, before `v1-e40-t02`'s apply B.
* Release numbering, and whose Mac gets the stable install (`v1-e09-t06`).
* The promotion template's checklist should name `prompt-promotion`: already filed as `v1-e09-t33`.
* Item 6 in `docs/data/evidence-search-pilot.md`'s promotion table is done as of 2026-12-18.

### Checks

* `.venv/bin/python scripts/hard_stop.py 580 uv run scripts/affected_tests.py --run --slow`, to the
  end on the committed work: 3536 passed, 1 failed in 230.60 s, and no slow test selected. The
  failure is `test_an_existing_accepted_report_still_reads_accepted` for this report, which reads the
  empty review below as `PENDING`. With `ACCEPTED` filled in for a moment, on 2026-12-17, that test
  file passed whole (989 passed).
* `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` and
  `scripts/validate_specs.py`: OK.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-18

**Notes:**

Accepted as complete.

* **ac2: PASS.** #1067 merged as a42b615 with validate-dev green; prod apply 4 added, 4 changed, 0
  destroyed, then "No changes."; site 47/47 smoke checks; each prod half's result or reason it waits
  is recorded in its own report (e05-t20 spend names from 12-19; e40-t16 hand publish Tue 12-22, then
  e39-t10's beta; e09-t08 and e40-t02 wait on a stable tag).
* **ac3: PASS.** protect-main ruleset read-back lists all five required checks, prompt-promotion
  included.
* **Set the Goal to Succeeded.**
* **Deviations CONFIRMED:** dated records appended to five other tasks' reports (outside packages;
  required by ac2 and runbook F13); one read-only git fetch by the session; Haiku 4.5 "effort low"
  probe refusal (no prod route sets effort today); T2 baseline drift (ruled 12-17).
* Rerun the affected set to the end (hard_stop.py 600 affected_tests.py --run --slow) after this
  verdict is in; the one failing test should now pass. Don't push or open a PR.
* **Follow-ups for the next PM batch:** alerts subscription confirmed check; prod caselist password
  writer and run deployer names before v1-e40-t02 apply B; release numbering and stable-install Mac
  (v1-e09-t06); stale budget records (e09-t08 $3/day, e05-t20 $50/month) and "17 to add" in e40-t02;
  a test that no prod route sends effort to a model that refuses it. prompt-promotion in the template
  is already v1-e09-t33.

## Checks after the PM review

On 2026-12-18 the branch was rebased with `scripts/task sync` onto `dev` at `3567ba5` (`v1-e42-t01`,
`v1-e39-t32` and `v1-e09-t25` merged since F13), with no conflict and no push. The whole affected set
(`hard_stop.py 600 affected_tests.py --run --slow`) then ran to the end: 98 test files, 3697 passed,
none failed, in 184.89 s, and no slow test selected.
`test_an_existing_accepted_report_still_reads_accepted` passes for this report.
