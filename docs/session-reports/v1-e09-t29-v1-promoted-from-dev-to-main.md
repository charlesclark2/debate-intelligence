# Session report: v1-e09-t29-v1-promoted-from-dev-to-main

| | |
|---|---|
| Task | `v1-e09-t29-v1-promoted-from-dev-to-main` — V1 is promoted from dev to main, and prod catches up |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t29-v1-promoted-from-dev-to-main.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t29-v1-promoted-from-dev-to-main.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t29-v1-promoted-from-dev-to-main` |
| Session status | PARTIAL: stopped at the proposal, for the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

As asked, this session stopped at a proposal. Nothing is changed outside this report: no runbook,
no spec, no prompt, no route, no push, no AWS call and no model call. The proposal below gives the
promotion checklist in order, which steps belong to the operator, the command blocks, and the cost,
time, risk and rollback of each step. It ends with nine questions for the PM.

What the PM should read first:

* **No stable tag can be cut in this window.** The version source is `1.1.0`, and
  `check_stable_release.py` refuses `v1.1.0` while release v1.1's epics (E29, E30, E31, E34) are
  `Pending` and its CHANGELOG section says "Not yet released". So three prod halves wait on
  `v1-e09-t06`, not on this promotion: t08's first prod cut, t02's prod apply B (the deploy script
  refuses a dev pre-release for prod), and t06's own install. ac2 allows "the reason it waits"
  (Q3).
* **The promotion changes nothing in prod by itself.** No workflow deploys on a merge to `main`.
  Prod moves only through the operator's prod plan and apply, `site_deploy.sh prod`,
  `tub_deploy.sh prod` and the hand publish. Each of those is a step below, and each can be held.
* **The prompt-promotion gate passes dev against main today**, by the first-promotion path (main
  has no `config/promoted.yaml`). It needs no `coach-approved` label, because main has no
  thresholds file. Prod selects on Sonnet 4.6 with card.select 1.1.0 and has no prompt route.
* **Dec 23 is a Wednesday.** The spec plans the promotion for "about Dec 22-23". The prod plan and
  apply, t16's publish and t07's probe all refuse a Wednesday. I propose Tuesday Dec 22 for the
  promotion, and the next non-Wednesday day for the hand publish (Q1).
* **The consent references need no separate step.** `dev..main` holds no commit that `dev` lacks,
  so the promotion's merge takes dev's `site/content/media-consent.yaml` whole: Yvette MC-2026-004,
  Astrid 005, Julia 006, Ian 007. They reach the public site with the prod site deploy.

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
| `promotion-checklist` | IN PROGRESS | The proposal is above. The runbook follows the PM's ruling. |
| `promotion-and-prod-halves` | NOT STARTED | Depends on the ruled checklist. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the promotion checklist is in docs/runbooks, ruled by the PM before the promotion, and lists each prod half with its task, order and check, the prompt-promotion re-add and the consent references | NOT RUN | The proposal is above, awaiting the ruling. No runbook is written yet. |
| ac2: the promotion PR merged with validate-dev green, prod deployed, prod's smoke passed, and each prod half's check recorded (or the reason it waits) | NOT RUN | The operator's, after the ruling (P3 to P15, N1, N2). |
| ac3: protect-main requires prompt-promotion again, read back from the ruleset | NOT RUN | The operator's, at P8, after the merge. |
| Node `promotion-checklist`: Checklist ruled | NOT RUN | Awaiting the PM. |
| Node `promotion-and-prod-halves`: Prod caught up | NOT RUN | After the ruling. |

Measurements taken for the proposal (local, read-only, no network):

* `git rev-list --count origin/main..origin/dev` → `391`; `origin/dev..origin/main` → `0`.
* `git log --first-parent origin/main..origin/dev` → 234 merges, 128 task ids.
* `uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref origin/dev` →
  `### Prompt promotion: pass`, exit 0.
* `uv run scripts/validate_specs.py --require-succeeded v1-e09-t04-prompt-promotion-gate` →
  `Succeeded`, so the prerequisite is met.
* `DOCX_PARSER_VERSION`: `origin/main` `2026.10.27-docx-7`, `origin/dev` `2026.11.03-docx-9`.
* `packages/debate_cli/pyproject.toml` version `1.1.0`; the only stable tag is `v1.0.0`; E29, E30,
  E31 and E34 are `Pending`.
* The checks before this report: `uv run scripts/affected_tests.py` chose 49 of 868 test files from
  the 2 changed files, and `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py
  --run --slow` ran them to the end: `2394 passed in 111.50s`, exit 0. No selected file held a slow
  test. Also `scripts/check_command_blocks.py --base origin/dev` (OK, 785 blocks),
  `scripts/check_links.py` (OK, 4312 links) and `scripts/validate_specs.py` (OK, 677 tasks), all
  exit 0. No Python changed, so ruff, pyright and lint-imports have nothing new to check.
* `prod-deploy` is on `main` at `47a9e62`, holds `infrastructure/envs/prod/owner.auto.tfvars`
  (checked for existence only), and has an initialised `envs/prod`.

## Files changed

* `docs/session-reports/v1-e09-t29-v1-promoted-from-dev-to-main.md`: this proposal.

## Deviations from the spec

None so far. The spec places the promotion "about Dec 22-23", and Dec 23 is a Wednesday, the day
every prod step refuses. Q1 proposes Dec 22.

## Decisions and assumptions

* **Stopped at a proposal**, as asked. No runbook, spec or code is changed until the ruling.
* **Research was split** across three read-only reading passes (model routes, cloud caselist, and
  release, pilot and site). I checked the claims the checklist rests on myself: the routing files
  the prod grant reads, the image digest default, the prod `envs` diff, the parser versions, the
  stable-release epics rule, and the consent diff.
* **Cost estimates** for N2's S3 transfer are not measured. Every other figure is from the cited
  report or runbook.

## Operator follow-ups

None to run yet. B3 and B4 run after the PM's ruling, and the rest on the ruled day.

## Follow-up work

* The promotion template's checklist should name `prompt-promotion` (`.github/`, outside this task;
  t04's follow-up).
* Release numbering and the coach's install (`v1-e09-t06`, Q3).
* bedrock-access.md's prod first-call worktree block and run-lock-conditional-writes.md's prod pass,
  if Q6 is not A.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
