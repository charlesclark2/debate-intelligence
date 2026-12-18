# Session report: v1-e38-t02-donation-page

| | |
|---|---|
| Task | `v1-e38-t02-donation-page` — Donation page |
| Spec | [`plan_specs/v1/e38-donations/t02-donation-page.yaml`](../../plan_specs/v1/e38-donations/t02-donation-page.yaml) |
| Epic / release | `v1-e38-donations` / `v1.6` |
| Branch | `task/v1-e38-t02-donation-page` |
| Session status | PARTIAL: the work is done and committed; two criteria wait on the operator and the coach, so the Goal stays `InProgress` |

## Summary

`/donate/` is built: the coach's reasons for support and the receipts note come from
`site/content/pages/donate.md`, and the check instructions (payee, memo line, recipient, mailing
address) come from the reviewed `site/config/donations.json`, which the build refuses in every
environment unless each value is written verbatim in `docs/policies/donations.md`. Following the
PM's ruling 1 on `v1-e38-t01` (2026-12-02), there is no payment URL: the page has no outbound
donation link, and a post-build check (`site/scripts/check-donate-page.ts`, run as `postbuild`)
fails the build on any form or input, embed, third-party script, `cc-*` autocomplete, payment
link, link marked `data-donate-link`, or a check-instructions block that does not show every
config value. The URL path is kept and tested with a fixture config and fixture policy. The home
page and the footer of every page link to `/donate/`.

**The Goal stays `InProgress`.** Two criteria are open, and no session can close either: the
coach's review of the copy on the dev preview (ac5), which needs an operator deploy on a day the
PM names, and one run of the whole offline site suite, which the session's tool permissions
refused (it ran every site test file the change reaches instead: 16 files, 540 tests). The PM
should look first at the [copy questions for the coach](#for-the-coachs-review) and at
[Deviations](#deviations-from-the-spec).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `donation-config` (Approved payment config) | Done | `site/config/donations.json` and `site/src/lib/donations.ts`. No URL, per the PM's ruling |
| `content-and-page` (Donate content and page) | Done | `content/pages/donate.md`, `src/app/donate/` (route, view, copy loader). Instructions in `data-donate-instructions`; no `data-donate-link` |
| `build-guard` (Build-time payment-safety and link check) | Done | `scripts/check-donate-page.ts` as `postbuild`, 18 HTML fixtures, a fixture config and policy with a URL. Red run first, then planted breaks on the real build |
| `navigation-links` (Home and footer links) | Done | A sentence in `home.md`; the footer already lists every published page the header does not |
| `quality-and-review` (Lint, accessibility and coach review) | Partly done | Lint and the axe sweeps pass. Whole site suite and the coach's review are [operator follow-ups](#operator-follow-ups) |

## Acceptance criteria

Goal criteria as amended by the PM on 2026-12-02 (ruling 1 on `v1-e38-t01`), then every node
criterion. Commands ran from the task worktree on 2026-12-02.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the build emits `out/donate/index.html` whose copy comes from `site/content`, with no invented amounts | PASS | `pnpm --dir site build` → exit 0, `site/out/donate/index.html` 20,879 bytes. `pnpm --dir site test tests/donate-page.test.tsx` (inside the 16-file run below): the title, lead and body render from `donate.md`; no copy string, payee or address appears in any file under `src/app/donate/`; no `$` figure or "dollars" in the file or the page; nothing about tax; receipts "come from the Whitefish Bay School District" and no sentence says the team issues one. `tests/export/donate.export-test.ts` checks the exported page for amounts too |
| ac2 (amended): the config holds `policyVersion` and the check instructions; the build fails when any is not verbatim in `donations.md`; `approvedUrl`/`approvedHost` optional, guarded, absent today | PASS | `tests/donate-page-guard.test.ts`, 50 tests: the config equals the hand-written expected values; 10 altered values (payee "Whitefish Bay", memo "Deb", "debate", an abbreviated address, a recipient cut short at either end, ...) and a wrong version are each refused for that field alone; a URL the real policy does not record is refused; the fixture config with a URL loads against the fixture policy; plain http, credentials, a host mismatch and a URL without its host are refused. **Planted breaks on the real build:** payee changed in the config → `pnpm --dir site build` exit 1, `checkInstructions.payee "Whitefish Bay Debate Boosters" is not written, exactly and whole, ...`; memo line changed in the policy → exit 1, `checkInstructions.memoLine "Debate" ...`. Both restored, tree clean |
| ac3: the check fails on form, input, select, textarea, iframe, third-party script, `cc-*` autocomplete; with no approved URL, on any `data-donate-link` or payment-provider link; fixtures prove each | PASS | `pnpm --dir site test tests/donate-page-guard.test.ts` → `Tests 50 passed (50)`. 16 refused fixtures, each refused for its one rule alone (`toEqual([rule])`), 11 under today's config and 5 under the fixture config with a URL; the real route, rendered, and 2 accepted fixtures pass. **Red run first**, against a guard that refused nothing: `Tests 19 failed, 30 passed (49)`, all 18 guard-rule tests failing, plus one config test that exposed a weak recipient check (fixed, see Decisions). **Planted breaks on the real build:** an `<input name="amount">` in the view → `pnpm --dir site build` exit 1, `[forbidden-element] <input name="amount">`; a `data-donate-link` anchor → exit 1, `[donate-link-without-approved-url]`. Restored |
| ac4 (amended): the home page and the footer link to `/donate/`; the "leaving the team site" label only when a URL exists; the instructions in `data-donate-instructions` | PASS | `pnpm --dir site test tests/donate-links.test.ts` → `Tests 4 passed (4)` (the file is `.tsx`; vitest matches the name). `tests/export/donate.export-test.ts`: the home page's `<main>` links to `/donate/`, and the footer of every exported HTML file does. `tests/donate-page.test.tsx`: no `data-donate-link` today; with the fixture config, exactly one, `href` exactly the URL, `rel="noopener noreferrer"`, text "Give online (opens the district's payment page)"; a URL without link words fails the build |
| ac5: axe (WCAG 2.1 AA) passes on the page; Charlie approves the copy and check instructions on the dev preview against `donations.md` | axe PASS; review **NOT RUN** | `tests/pages-a11y.test.tsx` now renders the real donate route (it fell through to the generic one before) and `tests/export/pages-a11y.export-test.ts` covers the exported page: both pass (in the runs below). The coach's review needs the dev-preview deploy, which is the operator's on a day the PM names: [operator follow-ups](#operator-follow-ups) |
| `donation-config`: Donation config records the policy version | PASS | `grep -c policyVersion site/config/donations.json` → `1` |
| `content-and-page`: Static export builds with the donate page | PASS | `pnpm --dir site build` → exit 0; route list shows `○ /donate` |
| `content-and-page`: Donate page exported, `contentMatch` `data-donate-instructions` (amended from `data-donate-link`) | PASS | `grep -c data-donate-instructions site/out/donate/index.html` → `2` (lines: the element, and Next's payload); `grep -c data-donate-link` → `0` |
| `build-guard`: Guard rejects every forbidden fixture and accepts the real page | PASS | `pnpm --dir site test tests/donate-page-guard.test.ts` → `Tests 50 passed (50)` |
| `build-guard`: Build runs the donate guard and passes | PASS | `pnpm --dir site build` → `donate page check: passed (policy 1.0, check instructions shown verbatim, no payment link).`, exit 0. Also a prod-mode build, `SITE_ENV=prod SITE_URL=https://wfbdebate.com pnpm --dir site build` → exit 0 with the same line |
| `navigation-links`: Home and footer link to the donate page | PASS | `pnpm --dir site test tests/donate-links.test.ts` → `Tests 4 passed (4)` |
| `quality-and-review`: Site lint passes | PASS | `pnpm --dir site lint` → exit 0, no warnings; `pnpm --dir site typecheck` → exit 0 |
| `quality-and-review`: Full offline site test suite passes | **NOT RUN** | The session's `pnpm test` was refused by its tool permissions. It ran instead every site test file the change reaches: `vitest run` over routes, navigation, content, content-policy, shipped-content, seo, page-structure, offline, home, layout-guard, contact, export-checks-run, the three donate files and pages-a11y → `Test Files 16 passed (16)`, `Tests 540 passed (540)`, 4.8 s; and after `SITE_ENV=dev node site/scripts/build-export.mjs`, the export checks donate, navigation, pages-a11y, content-policy, no-third-party-scripts and routes → `Test Files 6 passed (6)`, `Tests 118 passed (118)`. The whole run is [operator follow-up 1](#1-the-whole-site-check) (about a minute) |
| `quality-and-review`: Charlie approves the donate page on the dev preview | **NOT RUN** | Needs the deploy and the coach: [operator follow-ups 2 to 5](#operator-follow-ups). There is no link to follow; he reads the copy and the check instructions against `donations.md` |

A further planted break: with `Whitefish Bay School District` taken out of `permittedNamePhrases`,
the prod build fails, `content/pages/donate.md: names "Whitefish Bay School District", which has no
entry in content/media-consent.yaml`. The new name phrases are load-bearing. Restored.

## Files changed

- `site/config/donations.json`: the reviewed config. Policy version 1.0 and the check instructions,
  each copied from `donations.md`'s District process section.
- `site/src/lib/donations.ts`: its schema and loader; the URL rules (https, no credentials, host
  matching, both or neither); and the verbatim check against the policy. Imports packages and
  `node:` modules only, so Node can run it with type stripping from the post-build check.
- `site/src/app/donate/`: `page.tsx` (the route), `DonatePageView.tsx` (the markup, which the
  tests render with either config), `donate-copy.ts` (the labels around the instructions, from
  `donate.md`'s front matter).
- `site/content/pages/donate.md`: the copy. `site/content/pages/home.md`: one sentence linking to it.
- `site/content/media-consent.yaml`: three reviewed phrases, `Whitefish Bay School District`,
  `Whitefish Bay High School's` and `East Fairmount Avenue`.
- `site/src/lib/content.ts`: `DONATE_SLUG`, added to `COMPOSED_SLUGS`.
- `site/scripts/check-donate-page.ts`, `site/scripts/jsdom.d.ts`, `site/package.json` (`postbuild`).
- `site/tests/`: `donate-page-guard.test.ts`, `donate-page.test.tsx`, `donate-links.test.tsx`,
  `export/donate.export-test.ts`, `fixtures/donate/` (18 pages, a config and policy with a URL),
  and the donate route in `pages-a11y.test.tsx`.
- `site/README.md`: a section on the donate page, its config and its check.

## Deviations from the spec

1. **No payment URL (PM ruling 1 on `v1-e38-t01`, 2026-12-02).** The district has no online
   account. As the PM directed, recorded here until the spec is amended in the PM's next batch:
   `site/config/donations.json` holds `policyVersion` and `checkInstructions` (payee, memo line,
   delivery), and the build fails when any is not verbatim in `donations.md`; `approvedUrl` and
   `approvedHost` are optional and absent, with their guard kept and tested against a fixture; ac3
   refuses any `data-donate-link` or payment-provider link while there is no URL; ac4's
   "leaving the team site" label applies only with a URL, and the page shows the instructions in a
   block marked `data-donate-instructions`; the `content-and-page` node's `contentMatch` is
   `data-donate-instructions`; ac5's review has no link to follow. The spec file is unchanged.
2. **Paths.** The spec names `site/app/...` and `site/lib/donations.ts`; the site keeps them under
   `site/src/` (`v1-e36-t03`'s scaffold). The files are `site/src/app/donate/` and
   `site/src/lib/donations.ts`.
3. **Three files outside `constraints.packages`**, each needed:
   - `site/src/lib/content.ts`: `donate` joins `COMPOSED_SLUGS`. Without it the generic
     `[slug]` route also generates `/donate/`, and a static and a dynamic segment claiming one path
     is a build error. Eight lines; the other composed pages (FAQ, events, schedule) do the same.
   - `site/package.json`: the `postbuild` script that runs the check, which the spec places "as a
     postbuild step". pnpm 10 runs it after `pnpm build`, so `site_deploy.sh`, `build-export.mjs`
     (CI's site job) and a plain build all run it.
   - `site/README.md`: documentation of the config, who may change it, and the check.
4. **The footer component is unchanged.** The spec asks for a Donate link in the footer component.
   Since `v1-e36-t07` the footer lists every published page the header does not, so `donate.md`
   (`navLabel: Donate`, `navOrder: 80`) puts the link in every page's footer by itself, after
   News and before Accessibility. The header is unchanged (it was full at nine links).
5. **`tests/donate-links.test.ts` is `tests/donate-links.test.tsx` and renders the components**
   rather than reading the export. Since `v1-e36-t10` a test under `tests/` that `pnpm test` runs
   must not read `site/out/`; the export reads are in `tests/export/donate.export-test.ts`, run by
   `site/scripts/export-checks.sh`. The spec's command, `pnpm --dir site test
   tests/donate-links.test.ts`, still selects the file (vitest matches by name) and passes.
6. **The check refuses a little more than the spec lists**: `frame`, `object` and `embed` with the
   five elements named, a `<link as="script">` or `modulepreload` from another origin with
   `<script src>`, and a page whose `data-donate-instructions` block is missing, doubled, or does
   not show every config value verbatim (the amended ac4 and pre-publication checklist 9). With a
   URL, exactly one `data-donate-link` is required.
7. **The delivery is two config fields**, `deliveryRecipient` ("Whitefish Bay High School's main
   office") and `deliveryAddress` ("1200 East Fairmount Avenue, Whitefish Bay, WI 53217"), so the
   envelope's addressee is config rather than copy. Each is checked against the policy's
   "Mail to ...: `address`" line.

## Decisions and assumptions

- **Copy.** From the coach's words to parents on 2026-11-30: team travel, tournament costs (entry
  fees), helping offset travel to nationals, and supplies; judging stays, from the spec's list.
  Camp scholarships are left out (the PM's instruction). No dollar figure, nothing about tax,
  receipts from the district through the high school's main office or the coach, no student name,
  and nothing about donor recognition (`v1-e38-t03`). "Hotels on overnight trips" under team travel
  is from the spec's list ("travel and hotel for overnight tournaments"), not the coach's words.
  The account is named with the policy's own description, "the debate team's account with the
  Whitefish Bay School District". The page asks donors not to write a student's name on the check,
  which follows the policy's default that gifts go to the team as a whole.
- **Page order.** Title and lead, then the check instructions in a tinted band, then the prose:
  the facts a donor came for before the explanation, as the other pages' at-a-glance blocks do.
- **"Verbatim" means whole.** A substring test would pass a memo line of "Deb" or a payee of
  "Whitefish Bay". The payee, memo line and address must each be one of the policy's code spans in
  its District process section, the recipient the whole text between "Mail to" and an address,
  and a URL a code span, autolink or link target in that section. The red run found the first
  recipient rule (whole words) passed "Whitefish Bay High School's main", cut at a word boundary;
  the "Mail to" rule replaced it. If the policy rewords that line, the build fails until the check
  is updated: it fails closed.
- **The check runs under Node's type stripping** (`node --experimental-strip-types`, accepted
  from Node 22.6; the site needs 22.13) with the experimental and typeless-package warnings
  silenced. It parses the page with jsdom, already installed for vitest; `scripts/jsdom.d.ts`
  declares the one class it uses, since jsdom ships no types and adding `@types/jsdom` would
  mean a lockfile change. The rules are a function over a DOM `Document`, which the tests call
  with `DOMParser`.
- **Install.** The worktree had no `site/node_modules`; the session ran
  `pnpm --dir site install --offline --frozen-lockfile` (3.4 s, from the local store, no network,
  lockfile unchanged).
- **Smoke checks.** `scripts/site_smoke.py` already checks every sitemap page, `/donate/`
  included, for 200, headers and noindex. No donate-specific smoke check was added: `scripts/` is
  outside this task's packages. See Follow-up work.

## Operator follow-ups

The deploy is yours, on a day the PM names, **never a Wednesday**. The blocks follow the runbook's
[Deploy the dev preview](../runbooks/team-website.md#deploy-the-dev-preview), from this task's
worktree, which the runbook allows for previewing a branch before it merges. The next deploy from
`dev-preview` puts the preview back on the `dev` head. Paste each result back into the session.

### 1. The whole site check

**Operator command** (expected runtime about 1 minute)
Where: your Mac, this task's worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e38-t02-donation-page
site/scripts/pre-commit-checks.sh
```
Success looks like: lint, typecheck and `pnpm test` pass, the build prints `donate page check:
passed (policy 1.0, check instructions shown verbatim, no payment link).`, and the export checks
end with every test file passed. Paste the last 20 lines.

### 2. One-time: initialise the dev root in this worktree

A new worktree's Terraform root is not initialised, and the deploy reads its outputs.

**Operator command** (expected runtime about 30 seconds)
Where: this task's worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e38-t02-donation-page
aws sso login --sso-session debate
terraform -chdir=infrastructure/envs/dev init -reconfigure
```
Success looks like: `Terraform has been successfully initialized!`

### 3. Rehearse the dev deploy

A dry run builds and reads Terraform but makes no `aws s3` or `aws cloudfront` call.

**Operator command** (expected runtime about 1 minute)
Where: this task's worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e38-t02-donation-page
pnpm --dir site install --frozen-lockfile
scripts/site_deploy.sh dev --dry-run
```
Read before going on: the build log must contain `donate page check: passed`, and the last line
must be `Dry run complete. The dev build is clean and nothing was uploaded.` Stop on anything else,
including a refusal over a leftover `SITE_` variable, and paste it back.

### 4. Deploy the dev preview

**Operator command** (expected runtime about 4 minutes, most of it the invalidation)
Where: this task's worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e38-t02-donation-page
scripts/site_deploy.sh dev
```
Success looks like: the four `aws s3 sync` passes and `Deployed <sha> to dev:
https://dev.wfbdebate.com`. Paste the last 20 lines.

### 5. Smoke-check the preview

**Operator command** (expected runtime about 1 minute)
Where: this task's worktree
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e38-t02-donation-page
uv run scripts/site_smoke.py --env dev --url https://dev.wfbdebate.com \
  --expect-sha "$(git rev-parse HEAD)"
```
Success looks like: `All N checks passed.`, with `/donate/` among the sitemap pages at 200.

### For the coach's review

Charlie opens `https://dev.wfbdebate.com/donate/` (on a phone too) with
[`docs/policies/donations.md`](../policies/donations.md) beside it, and checks:

1. The payee reads exactly `Whitefish Bay School District` and the memo line exactly `Debate`.
2. "Mail it to" reads `Whitefish Bay High School's main office`, then
   `1200 East Fairmount Avenue, Whitefish Bay, WI 53217`.
3. The reasons are his: team travel (the page adds "including hotels on overnight trips", from the
   spec), tournament entry fees, travel to nationals, judging when the team must pay for judges,
   and supplies. **Camp scholarships are left out**; he adds them at review if he wants them.
4. No amount anywhere; nothing about tax; receipts from the district, through the main office or
   through him.
5. The home page's sentence ("support the team with a gift") and the footer's Donate link on any
   page both open the page.

His verdict, and any copy change, comes back to the session, which records it here.

## Follow-up work

- **A policy-only change does not run the site job.** CI's `site` path filter covers `site/`, not
  `docs/policies/donations.md`. A pull request that changed the payee in the policy alone would not
  rebuild the site, so the disagreement with the config would surface at the next site change or
  deploy build (which fails, so it cannot ship). Adding the policy to the filter is a `ci.yml`
  change for the PM to decide; the policy's change control already asks for both in one pull
  request. The same file is outside `scripts/export-fingerprint.mjs`'s record, which covers
  `site/` only; the export test re-reads the policy, so it is not stale.
- **A donate smoke check** in `scripts/site_smoke.py`: the deployed `/donate/` carries
  `data-donate-instructions` and no `data-donate-link`. A small `v1-e38` or E41 task.
- **The FAQ's cost answer** says the team "is raising money to offset those family costs" and
  could link to `/donate/`. It also mentions camp scholarships, which the donate page now leaves
  out. The coach's call.
- **The coach's editing guide** (`docs/guides/coach-website-editing.md`) could say that the
  donate page's words are `donate.md` and that the check instructions are config that changes only
  with the policy.

## Final checks

Run on the final tree, with this report written.

| Command | Result |
|---|---|
| `uv run scripts/validate_specs.py` | `OK: 692 files, 41 epics, 629 tasks, 22 releases` |
| `uv run ruff format --check` / `uv run ruff check` | `2185 files already formatted` / `All checks passed!` |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| pyright | Not run: no Python changed, so there is no changed package to check |
| `uv run scripts/check_command_blocks.py` | `OK: no '#' comments in 747 shell code blocks in 266 Markdown files` |
| `pnpm --dir site lint` / `pnpm --dir site typecheck` | exit 0 / exit 0 |
| `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 115-second limit** at 49% of 4,350 tests (131 of 791 files), no failure before the stop. No Python changed: the files are chosen through paths that name `site/config/donations.json`, `site/src/lib/content.ts` or `site/README.md` (`--explain`), and the script says `site/ changed: the site's own pnpm checks test it; pytest does not.` Left to the pull request's `ci` check under agreement 10 |
| The always-run list (`affected_tests.py --explain`, "is always run", 8 files) under `hard_stop.py 115 ... pytest -n auto -m "not slow and not live"` | `242 passed in 30.28s` |
| `tests/specs` under the same bound | `82 passed in 4.45s` |

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-02

**Notes:**

Accepted for a partial merge. ac1 to ac4, the config, page, guard and navigation nodes, and lint and axe
all pass. Two items stay open, so the Goal stays `InProgress`: the coach's review on the dev preview
(ac5), and the whole offline site suite.

* **Built to the PM's amendment (ruling 1 on `v1-e38-t01`).**
  * The page holds check instructions only: payee, memo line, recipient and address, each refused by
    the build unless it is a whole code span of the approved policy.
  * The URL path is kept and tested against a fixture policy, for the day the district has one.
  * The post-build guard runs on every build path (`postbuild`), dev and prod.
* **The evidence is strong.**
  * Red: 19 failed against a guard that refused nothing. The red run itself exposed a weak recipient
    rule, and the session replaced it with a stricter one that fails closed.
  * Planted breaks were run on the real build: a payee change, a memo change in the policy, an `input`,
    a `data-donate-link`, and the name phrase removed from the consent guard. Each failed the build.
  * The donate fixtures each fail for their one rule alone.
* **The copy is within the coach's words.** No amount, nothing about tax, receipts from the district by
  either route, no student name, no recognition promise, camp scholarships left out. "Hotels on
  overnight trips" is the spec's phrase, and it is flagged for the coach's review.
* **Deviations 1 to 7 are accepted.** The `site/src` paths are the scaffold's. `content.ts`,
  `package.json` (the postbuild) and the README are each needed and small. The footer link comes from
  `donate.md` by the existing footer rule. The `.tsx` test respects `v1-e36-t10`'s no-`out/` rule. The
  extra refusals only tighten the guard. The delivery split into recipient and address is accepted.
  The three name phrases in `media-consent.yaml` are load-bearing, as the planted break shows.
* **The whole site suite** was refused to the session by its tool permissions. It ran the 16 files and
  540 tests the change reaches, plus the export checks. The pull request's `ci` site job runs the whole
  suite, so **merge only on a green `ci`**. Operator follow-up 1 is then optional.
* **Next: after the merge,** the operator deploys the dev preview from `dev` through the runbook's
  normal path, on Thursday 2026-12-03 or Friday 2026-12-04 (never a Wednesday), and the coach reviews
  `/donate/` against `donations.md`. The PM records ac5 and sets the Goal. The page reaches prod only
  with the coach's approval: with the 2026-12-07 promotion if he has approved by then, otherwise the
  next one.
* **Follow-ups, into the PM's batch:** `docs/policies/donations.md` in CI's `site` path filter (E41,
  p3); a donate smoke check in `site_smoke.py` (p3); the coach's editing guide on `donate.md` and the
  config (a PM doc edit). The FAQ's camp-scholarship line and a link to `/donate/` are the coach's call
  at his review.

`scripts/task pr --partial`

## Operator records (recorded by the PM, 2026-12-03)

Added by the PM. Nothing above is changed, and this section is not a review.

**ac5 passes.** The operator deployed the dev preview from `dev` at `c9092a7` on 2026-12-03 through the
runbook's normal path: the build printed `donate page check: passed (policy 1.0, check instructions
shown verbatim, no payment link).`, and the smoke check printed `All 44 checks passed.`, with
`/donate/` at 200, all six headers and `noindex`. Charlie reviewed `/donate/` on the preview against
`docs/policies/donations.md` the same day and approved it as written: the payee, the memo line, the
recipient and the address verbatim, his reasons, receipts from the district, nothing about tax, and no
camp scholarships. The page reaches prod with the next promotion. The Goal is `Succeeded`.
