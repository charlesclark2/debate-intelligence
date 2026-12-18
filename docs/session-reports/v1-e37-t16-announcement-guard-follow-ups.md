# Session report: v1-e37-t16-announcement-guard-follow-ups

| | |
|---|---|
| Task | `v1-e37-t16-announcement-guard-follow-ups` — Announcement guard follow-ups: a name's published form in free text, an image that exists, and names after the season rolls over |
| Spec | [`plan_specs/v1/e37-calendar-and-announcements/t16-announcement-guard-follow-ups.yaml`](../../plan_specs/v1/e37-calendar-and-announcements/t16-announcement-guard-follow-ups.yaml) |
| Epic / release | `v1-e37-calendar-and-announcements` / `v1.6` |
| Branch | `task/v1-e37-t16-announcement-guard-follow-ups` |
| Session status | COMPLETE for the session. ac2 is the PM's to record, so the Goal stays InProgress |

## Summary

All three follow-ups are built, and each was shown failing first.

1. **The published form in free text.** A consented student's name is printed only in its published
   form, "Jordan Rivera (2028)", every time it appears. That covers the body, the title, the alt
   text, and every page, since announcements use the same guard. The form has one definition,
   `publishedNameOf` in `site/src/lib/media-consent.ts`. The results build their lines from it, and
   the guard checks free text against it.
2. **An image that exists.** An announcement's picture, in the front matter or in the body, must be
   a file in `site/public/`, spelled exactly as the file is named, capital letters included.
3. **Names after the season rolls over.** The coach ruled **A** on 2026-12-03: names are checked
   against consent as of the item's own season. It is built for announcements and results alike,
   and a simulated 2027-28 rollover of the real content passes.

The Goal stays `InProgress` only because the PM records ac2. Ruling A loosens what the policy's
Consent renewal rules 1 and 3 and checklist item 17 say. The policy is outside this task's
packages, so the sentences it needs are proposed under
[Deviations](#deviations-from-the-spec) 5 for the PM and Charlie.

**Read first:** Deviation 3. Separately from this task's own work, the coach's first real
announcement would have failed `pnpm --dir site test`: 2 tests, or 6 if it named a student. That
blocked t03's outstanding ac5. It is fixed in `site/tests`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `announcement-guard-follow-ups` (Guard follow-ups) | Done | (1) and (2): red `5956232`, green `3261cb9` and `df0db07`, guide `80ce1b4`. The first-name-only case found by a planted break: `b772cfd`. Ruling A: red `a92f36d`, green `efb2993`, two cases found by planted breaks in `a54146a` and `ec0e3b9`, guide and manifest comments in `6412ecc`. The fixture fix (Deviation 3): `3aa765d` |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a consented name in free text without its published form, and an image path that doesn't exist, each fail the build naming the file and the rule, by tests shown failing first | PASS | **Red** (commit `5956232`, the guard unchanged): `pnpm exec vitest run tests/announcements.test.tsx tests/content-policy.test.ts` → `21 failed \| 183 passed (204)`. Every failure was an assertion that nothing was refused (`expected [] to deeply equal [...]`, and `expected [Function] to throw an error` for the build). **Green:** each refusal is matched whole. For example: `content/announcements/item.md: names the student of consent entry MC-2026-014 without the published form of the name: the name exactly as content/media-consent.yaml writes it, then " (2028)", every time it appears (docs/policies/website-publishing.md, Students 1)`, and `content/announcements/item.md: shows the image /brand/wfb-mark-navy-transparant.png, which is not a file in site/public/. Correct the path, letter case included, in this file and in its entry in content/media-consent.yaml (docs/policies/website-publishing.md, Photos and media consent 4)`. `loadAnnouncements` throws it in every environment. **Names**, each refused: the year left off, another year, the year written another way, the published form once and a bare name once, a name in the title, a name in the alt text, and a first-name-only entry named in full (with or without a year). Each message names the consent entry, never the student. The same name in the published form passes everywhere, and a result's line passes as an announcement's text. **Images**, each refused in the front matter and in the body, with a manifest entry carrying the same mistyped path: a misspelt file, another letter case (`/Brand/...`, which a Mac's disk finds but the bucket does not), a folder, and a path outside `site/public/`. A photograph with a consent entry carrying the same mistyped path is refused too, and passes once the file exists |
| ac2: the coach's ruling on names after the season rolls over is recorded and built | **NOT RUN** (recorded by the PM) | **Recorded:** the coach ruled **A** on 2026-12-03, choosing "A: as of the item's date" when the session put the choice to him (both options quoted under [Decisions](#decisions-and-assumptions)). He gave no further words. **Built:** red (commit `a92f36d`) → `13 failed \| 425 passed (438)` over `tests/announcements.test.tsx`, `tests/content-policy.test.ts` and `tests/results.test.tsx`. The cases that already passed are the strict ones: a new item needs current consent, and Removal on request wins. Green at `efb2993`, `438 passed`. **Probe on the real content**, uncommitted and restored with `git checkout HEAD -- site/content`, with no name printed. The manifest was moved to 2027-28, keeping the class-of-2027 entry as a graduate and renewing the other 4 with their 2026-27 records under `earlierSeasons`. An announcement dated 2026-10-20 named the graduate in the published form. `pnpm exec vitest run`: every name check on the real content passed. The only failures were the one-season check (the schedule and results were left at 2026-27 on purpose) and the probe's own fixture artifact (Deviation 3, before its fix). The prod build and the export checks passed (`154 passed`), with the graduate's published form on 4 built pages. A second item, dated 2027-09-14 and naming the graduate, stopped the prod build: `content/announcements/2027-09-14-probe-new-item.md: names "…", whose consent entry is for season 2026-27, checked 2026-10-01. Consent does not carry over between seasons. (…, Students 2; Consent renewal and the start-of-season check 1)` (the name is masked here). The PM records ac2 |
| Node `announcement-guard-follow-ups`: `pnpm --dir site test` | PASS | Ran as written; the session's tool permissions allowed it. At HEAD `6412ecc`: `Test Files 31 passed (31)`, `Tests 1335 passed (1335)`. `pnpm --dir site lint` and `pnpm --dir site typecheck` exit 0 |
| Prod export checks | PASS | `SITE_ENV=prod SITE_URL=https://wfbdebate.com site/scripts/export-checks.sh` at `6412ecc` → exit 0, `recorded 90 exported files`, `Test Files 14 passed (14)`, `Tests 152 passed (152)` |
| Planted breaks | PASS, with three gaps closed | Each break was applied to the committed file, the three test files run, and the file restored with `git checkout HEAD --`. All were caught at assertions. **(1) and (2):** published form never checked (9 fail); only the first mention checked (2); a path's letter case ignored (4); a folder counted as a file (2); missing pictures not refused (10). "First-name-only form ignored" **survived at first**: the fixture's reduced entry has no year, and the missing year answered for the form. The two cases with a year were added in `b772cfd` (2 fail). **Ruling A:** an item always checked against the current season (2); results always checked against the current season (2); earlier records ignored (3); any record counting whatever its season (14); every lapsed entry silent (2); graduation read a year late (1); a later or repeated earlier season accepted (1 each); a reference still to come accepted (1); built pages' seasons ignored (1). "A new item may rest on an earlier season" was caught only by a message's wording at first. A later-dated item naming a renewed student now catches it by outcome (`a54146a`, asserted first in `ec0e3b9`). "1 August read as the old season" **survived at first**. `seasonOf`'s boundary is now pinned (`a54146a`). Vitest keeps no Hypothesis database, so agreement 8's fresh-database rule has nothing to apply to. One equivalent mutant was removed rather than tested: an explicit refusal of `.` and `..` in `isPublicFile`. The folder walk already refuses both, because no folder lists them (`df0db07`) |
| Affected set (agreement 10) | Left to `ci` | `uv run scripts/affected_tests.py` → 72 of 791 test files, all reached through the guide and this report; no Python changed. `scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run --slow` was stopped at its limit at 48%, with no failure or error in the output and the load average at 18. The rest is left to the pull request's `ci`, which runs the same set. Within the bound: the always-run list plus `tests/docs` (`.venv/bin/python -m pytest -n auto -m "not slow and not live"`) → `624 passed in 32.73s` |
| Whole-repo checks | PASS | `uv run --frozen ruff format --check` → `2187 files already formatted`; `ruff check` → `All checks passed!`; `lint-imports` → `Contracts: 20 kept, 0 broken.`; `scripts/check_thin_handlers.py` → OK, 74 handlers; `scripts/check_links.py` → `OK: 4050 relative links and anchors in 693 Markdown files`; `scripts/check_command_blocks.py` → OK, 747 blocks; `scripts/docs_index.py --check-descriptions` → all 73 described. pyright: no Python file changed (`git diff --name-only origin/dev...HEAD` lists none), so no package to check. `uv run scripts/validate_specs.py` → see below |

## Files changed

- **`site/src/lib/media-consent.ts`**: `publishedNameOf`, the one definition of the published form.
  Also `seasonOf`, `consentSeasonFor`, `hasConsentFor` and `hasGraduated`. The student schema gains
  an optional `earlierSeasons`, and refuses a record that isn't before the entry's season, a season
  recorded twice, and a reference still to come.
- **`site/src/lib/publishing-policy.ts`**: the published-form and first-name-only refusals. Each
  source is checked against its own consent seasons: a page's `consentSeason`, or a built page's
  `consentSeasons`. A graduate's kept entry prints no start-of-season warning.
- **`site/src/lib/results.ts`**: who a result names comes from `publishedNameOf`, as of the results
  file's season. Its guarded pages carry that season.
- **`site/src/lib/announcements.ts`**: `isPublicFile` and the missing-picture refusal.
  `checkAnnouncements` and `loadAnnouncements` take a public directory, `site/public/` by default.
  An announcement's page carries its date's season.
- **`site/src/lib/content.ts`**: `defaultPublicDirectory`, and `ContentPage.consentSeason`.
- **`site/tests/`**: new cases in `announcements.test.tsx`, `content-policy.test.ts` and
  `results.test.tsx`.
  - `content-fixture.ts` gains `earlierSeasons`, `NEXT_SEASON`, `ROLLED_OVER` and `rolledOver`. Its
    content copy now starts with no announcements (Deviation 3).
  - `announcements-fixture.ts` copies `site/public/` into a fixture site root.
  - `export/content-policy.export-test.ts` gives `/`, `/news/` and `/results/` the seasons they
    show.
  - `seo.test.ts` pins the pages and leaves announcements' pages to their own test (Deviation 3).
  - Two existing guard cases pinned a consented name without its year passing, the gap itself.
    They now write the published form.
  - The shipped-manifest checks accept a graduate's entry kept for earlier seasons. The coach's
    ruling of 2026-10-30 said the task keeping such entries would loosen them.
- **`site/content/media-consent.yaml`**: comments only (`git diff` shows no line outside a
  comment). They describe the published form, the as-of-season rule and `earlierSeasons`.
- **`docs/guides/coach-website-editing.md`**: the published form, every time. A picture's path is
  spelled as the file is. The start-of-season steps for ruling A. What the build refuses.
- **`plan_specs/.../t16-announcement-guard-follow-ups.yaml`**: no change from this session; the
  phase stays `InProgress`.

## Deviations from the spec

1. **The published form is enforced on every page, not only in announcements.** The guard is
   shared, and t03's follow-up named every page. This tightens the rule, which needs no approval
   under the policy's Review and change control. No shipped page or result fails it: the real
   results print the form already.
2. **A first-name-only entry named in full is refused in free text.** This falls out of reusing
   the results' rule, where such an entry is team-level. Until now the guard let it through.
3. **The coach's first real announcement failed the site tests, and the tests are fixed
   (`3aa765d`).** I found this while probing ruling A. `contentWith` copied the shipped
   announcements while swapping in invented students, and `seo.test.ts` pinned the sitemap to the
   pages alone. So one real announcement failed 2 tests: the sitemap, and the home page's band
   order. Naming a student in the right form, it failed 6. Both were measured on this branch, and
   neither cause is this task's change. Without the fix, t03's ac5 block (`pnpm --dir site test`
   before publishing) would have stopped Charlie at his first announcement. Now the fixture copy
   starts with no announcements, and the sitemap test pins the pages as before. Any page after them
   must be a `/news/<slug>/` page, which `announcements.test.tsx` pins by hand. After the fix, both
   probes pass all 1,335 tests. This is in `site/tests`, inside the packages, but outside the spec's
   three items; the PM may want it named in the spec.
4. **Ruling A changed the consent manifest's shape** (an optional `earlierSeasons`) and the
   start-of-season warning (none for a graduate). Both are in `site/src`, inside the packages. Both
   were needed for A to survive a rollover: without them, a renewed student's 2026-27 items lose
   the name, and a graduate's kept entry warns all season.
5. **The policy text needs amending for ruling A.** That is in `docs/policies`, outside the
   packages, so it is the PM's change, approved by Charlie. Sentences proposed for version 1.6:
   - [Consent renewal and the start-of-season check](../policies/website-publishing.md#consent-renewal-and-the-start-of-season-check),
     at the end of rule 1: *"An announcement or a result keeps the names its own season's consent
     allowed: the build checks an item's names against consent as of the item's date, and a new
     item needs current-season consent (Charlie's ruling, 2026-12-03). Photographs are not covered:
     each needs a current-season form."*
   - Rule 3, first sentence: *"Anyone not yet renewed is named in no new item until their form
     arrives; an item published in an earlier season keeps the name under rule 1."*
   - [Students](../policies/website-publishing.md#students) rule 2, last sentence: *"The site never
     publishes a new item on the assumption that a form probably exists, or that last season's form
     is still good."*
   - Checklist item 17: *"every student named in a current-season item, or pictured, anywhere on the
     live site"* in place of *"every student named or pictured anywhere on the live site"*, and
     *"Anyone not yet renewed is named in no new item and pictured nowhere until their form
     arrives"* for its last sentence.
   - The [Graduated students](../policies/website-publishing.md#graduated-students) table already
     reads "Stay, as published" for results and announcements, so it needs no change.

## Decisions and assumptions

- **The choice as put to the coach** (with v1-e37-t06's question for results), word for word:
  - *"A: as of the item's date. An item published during a season keeps its names if that season's
    consent was in force on the item's own date. The build checks consent as of the item's date,
    and a new item needs current consent. The item still leaves by its own expiry, and Removal on
    request still takes a name down at once."*
  - *"B: names come off. At rollover, last season's names come off: their items show the team-level
    form ('a Whitefish Bay debater'), done by the build with no edit needed, and nothing published
    keeps a name past its consent season."*
  - "Other" was offered for his own words. He chose A, with no further words, on 2026-12-03.
- **What "as of the item's date" means in the build.** An announcement's season is its `date`'s,
  turning on 1 August. A result's is its file's `season`.
  - An item from an earlier season is checked against that season's consent record. Any other item
    is checked against the current season's: a new one, and one dated ahead.
  - "Stood" uses the same test as today's: a record for that season, confirmed inside it (`isStale`).
    It does not also ask for a check made on or before the item's date. That would refuse
    current-season items that pass today, which the ruling didn't ask for.
- **One entry per student, with `earlierSeasons`.** The alternative was one entry per season,
  which would let a removal edit one season's entry and leave another naming the student. With one
  entry, deleting it, or making it first-name-only, reaches every season's items at once (tested).
- **Who is a graduate.** A student whose graduation year is no later than the first year of the
  current season: the class of 2027 by 2027-28. Their kept entry gets no warning, passes the
  shipped-manifest checks, and names them on no new item.
- **A returning student whose form hasn't arrived.** Under A, their earlier items keep the name,
  and no new item can name them. Their entry still warns, and the shipped-manifest check still
  fails, until the form arrives or the entry is deleted. That check is the start-of-season gap the
  policy requires closing, so in practice Charlie renews or deletes. If he wants such an entry kept
  quietly, as a graduate's is, that is a small change. It is listed under Follow-up work as a
  question.
- **Photographs are not covered by A.** An image still needs current-season consent, as before.
- **Built pages.** The export check gives `/news/` and the home page every announcement's season,
  and `/results/` and the home page the results' season, always with the current season too. The
  guard checks each announcement and result exactly at the source, so this union is a backstop for
  pages built from several items.
- **The published form, read as a visitor reads it.** Whitespace between the name and its year
  counts as one space, so a Markdown line break is fine. The year must be the entry's.
- **A picture is checked once the guard has found its consent entry.** So a file with both
  problems reports the missing entry first, and the refused-fixture test's one-problem assertion
  holds. The rule cited is Photos and media consent 4: the manifest's image path is how consent
  attaches to the file, so a path to no file attaches it to nothing.
- **Letter case.** Each part of a path is looked up among its folder's names, not opened, because
  macOS's disk ignores case and S3 and CloudFront don't. `checkAnnouncements` takes the public
  directory as a parameter, so the build uses `site/public/` and a test can use its own.
- **Invented names only.** Every test name comes from `tests/content-fixture.ts`. A grep of
  `site/content/` found only the policy's own example in comments. The probes wrote real names
  only into the uncommitted copy of `site/content/`, and printed none.

## Operator follow-ups

None for this task. ac2 is recorded by the PM. t03's ac5 blocks are unchanged, and after
Deviation 3 the coach's first announcement passes `pnpm --dir site test`.

## Follow-up work

- **Policy version 1.6** (the PM, with Charlie's approval): the sentences in Deviation 5.
- **A returning student not renewed** (the coach): should their entry, kept for earlier items, stay
  quiet as a graduate's does, instead of warning and failing the shipped-manifest check until the
  form arrives or the entry is deleted? Today's build follows the policy's start-of-season rule.
- **The stale-consent and no-entry errors print the name in the build log** (E37, pre-existing).
  The probe's refusal of a new item printed the graduate's name. Students 10 says a build log
  carries none, and t06 changed only the warning. The error could name the consent entry, as the
  published-form error now does.
- **A consented name split across two lines of the Markdown source** is read with the line break in
  it, so it matches no entry and fails as "has no entry" (pre-existing; it fails safe). Reading
  whitespace as one space in the entry lookup would fix it.
- **Pictures on ordinary pages, and the manifest's own paths, are not checked to exist.** Only an
  announcement's pictures are. The same `isPublicFile` check could cover a page's images and every
  `images` and `nonPersonImages` path.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a partial merge. ac1 and the node pass, and the coach's ruling A is built. ac2 is recorded by
the PM in the next batch, with the policy text ruling A needs, so the Goal stays `InProgress`.

* **(1) The published form, with one definition.** `publishedNameOf` is shared by the results and the
  free-text guard, never copied. A consented name is refused in any spelling but the published form, on
  every page, title and alt text included, and each message names the consent entry, never the student.
  Deviation 1 (every page, not only announcements) is a tightening and is welcome.
* **(2) Images that exist, letter case included.** The lookup reads each folder's names, so a path that a
  Mac's disk forgives but the bucket does not is caught.
* **(3) Ruling A, as the coach chose it on 2026-12-03.** An item keeps the names its own season's consent
  allowed, and a new item needs current consent. Removal on request reaches every season's items at once
  through one entry with `earlierSeasons`. The simulated 2027-28 rollover of the real content shows both
  halves: the graduate's old item builds, and a new item naming him is refused. Photographs still need a
  current form.
* **The evidence.**
  * Red: 21 failed, then 13 failed for ruling A, all at assertions.
  * The planted breaks were broad, and two that survived (the first-name-only year, and the 1 August
    boundary) were closed with new tests, not explained away.
  * The whole site suite (1,335) and the prod export checks pass.
* **Deviation 3 is a real find.** Your first real announcement would have failed the site tests before
  publishing (t03's ac5). It is fixed inside `site/tests`. Accepted.
* **Deviations 1, 2 and 4 are accepted.** **Deviation 5, the policy:** ruling A loosens Consent renewal
  rules 1 and 3, Students 2 and checklist item 17. The PM puts the proposed sentences to the coach as
  website publishing policy 1.6 in the next batch, for his approval. Until 1 August 2027 no item is from
  an earlier season, so nothing published today relies on A before 1.6 is approved.
* **Follow-ups, into the PM's batch:**
  * **The stale-consent and no-entry errors print a student's name in the build log.** In a public
    repository, CI's site job logs are public, so this is filed at p2 (E37): the error names the consent
    entry, as the published-form error now does.
  * A name split across Markdown lines (fails safe), pictures on ordinary pages and manifest paths, and
    the coach's question on a returning student not yet renewed are noted. The last is the coach's call.
* **The checks.** The affected set stopped at its bound with no failure, so it goes to the pull request's
  `ci`. **Merge on a green `ci`.**

`scripts/task pr --partial`

## Operator records (recorded by the PM, 2026-12-03)

Added by the PM. Nothing above is changed, and this section is not a review.

**ac2 passes.** The coach's ruling on names after the season rolls over is recorded: Charlie ruled
**A** ("as of the item's date") on 2026-12-03, when the session put the choice to him. It is built,
as the review of 2026-12-03 accepted. The policy text it needed is website publishing policy 1.6
(Deviation 5's sentences, reworded so that rule 1 no longer contradicts them), approved by Charlie on
2026-12-03 and merged in the PM batch of that day. The Goal is `Succeeded`. The follow-up on build
logs is `v1-e37-t18`.
