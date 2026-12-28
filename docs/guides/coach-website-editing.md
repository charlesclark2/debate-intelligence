<!-- docs-index: For coaches: adding, changing and removing events and announcements on the team website, with no code -->
# Keeping the team website current: a guide for coaches

How the Whitefish Bay debate team website's tournament schedule, results and announcements are
kept up to date, and how a change reaches parents.

Decision behind this: [ADR-0015](../adr/0015-website-content-editing.md#decision-as-accepted).
The rules about students come from the team's publishing policy,
[`docs/policies/website-publishing.md`](../policies/website-publishing.md), which governs if this
guide and the policy ever disagree. How a deploy runs:
[`docs/runbooks/team-website.md`](../runbooks/team-website.md).

## What you can change, and where

| You want to | Where it is done | Who does it |
|---|---|---|
| Add, change or remove a tournament | `site/content/tournaments.yaml`, in the repository ([Events](#events-the-tournament-schedule-file)) | Charlie, in git. A coach who does not use git sends Charlie the change |
| Add, correct or take down a result | `site/content/results.yaml`, in the repository ([Results](#results-the-seasons-results-file)) | Charlie, in git. A coach sends Charlie the tournament's published result |
| Post, change, pin, expire or take down an announcement | One file each in `site/content/announcements/`, in the repository ([Announcements](#announcements-one-file-each-in-the-announcements-folder)) | Charlie, in git. A coach who does not use git sends Charlie the words |
| Change anything else on the site (the pages about the team, the events explained, the coaches, the parent questions) | `site/content/` | Charlie. Anyone else asks Charlie |
| Put a photograph on the site | Send it to Charlie. **Never** put a photo in a content file yourself | Charlie, after checking consent |
| Change the donate page's words, or where a check goes | The words: `site/content/pages/donate.md`. Where money goes: `site/config/donations.json`, only with the donations policy ([The donate page](#the-donate-page)) | Charlie, in git. A coach sends Charlie the words; a change to the payee, memo line or address goes through Charlie and the policy |

## Never post these about students

Everything in the tournament schedule and in an announcement is **public**: anyone can read it,
including people who are not parents, and the schedule is also copied into every subscriber's
calendar app. The team's publishing policy protects students who are minors, and these rules have
no exceptions.

- **No student contact information, ever.** No email address, phone number, social media
  handle, home address or bus route for any student.
- **No student names in the tournament schedule, at all.** Write "the Public Forum teams", not
  names. An announcement can name a student only if their family's media-consent form for this
  season is on file and Charlie has checked it, and then only in the published form: the name
  exactly as `site/content/media-consent.yaml` writes it, then the graduation year in brackets,
  such as "Jordan Rivera (2028)", every time the name appears.
- **No photos.** Photos go through Charlie, who checks consent for every person in the picture.
- **Never place a named student at a time and place.** "The bus leaves at 6:30 AM" is fine.
  "Jordan rides with Mr. Smith" is not, and neither is a hotel room list or a roster.
- **Nothing sensitive about any student.** No grades, discipline, health, family matters or
  team-selection decisions.

When in doubt, leave it out, or write at team level ("A Whitefish Bay team reached the
quarterfinals") and ask Charlie.

The build enforces part of this: a schedule entry or an announcement containing an email address,
a phone number or a capitalised name nobody has reviewed **fails the build**, in the dev preview as
well as in prod. The message names the file, the tournament and the field, or the announcement's
file, and the line and column where the problem is, but never what it found: the build's output
is public, so it repeats no name, address or number ([Finding the spot a message
names](#finding-the-spot-a-message-names)). That is a backstop, not permission. It cannot
tell a ride list from a bus time.

## Events: the tournament schedule file

The season is one file: **`site/content/tournaments.yaml`**. Two things are built from it and
nothing else:

- the **Tournament Schedule** page, `/schedule/`, which lists the whole season in date order with
  the national tournaments in a section of their own;
- the **calendar file**, `/schedule.ics`, which parents subscribe to from that page in Google
  Calendar, Apple Calendar or Outlook.

There is no Google Calendar, no shared account and nothing fetched from anywhere. The file is the
source of record. (`docs/data/2026-27-tournament-schedule.md` was the seed for it and is no longer
updated.)

The comment at the top of the file lists every field. In short:

| Field | What to put | Example |
|---|---|---|
| `id` | Lower case and hyphens, **ending in the year**. Never changed once published, never reused | `glenbrooks-2026` |
| `name` | The tournament's name, written out (no "HS", "WI" or "WFB") | `Brookfield East High School` |
| `start` | The first day, as year-month-day | `2026-11-21` |
| `end` | The last day, only for a tournament of more than one day | `2026-11-23` |
| `events` | Any of `policy`, `lincoln-douglas`, `public-forum` | `[lincoln-douglas, public-forum]` |
| `held` | `in-person`, `online-at-school` (online, but debated at Whitefish Bay High School, so students come to school), or `online-from-home` | `online-at-school` |
| `where` | Where students go: town, or school and town. Required for `in-person`; left out for the online kinds. `To be announced` is an answer | `Madison, Wisconsin` |
| `overnight` | `no`, `yes` or `possibly` | `possibly` |
| `status` | `confirmed`, `tentative`, or `conditional` | `tentative` |
| `condition` | Only with `conditional`: the sentence saying what it depends on. The page shows it in full | |
| `signUpBy` | Optional: the date families must have signed up by | `2026-10-30` |
| `notes` | Optional: one or two short sentences | `Varsity only.` |
| `nationals` | `true` for a national tournament | `true` |

**Update `revised`** at the top of the file to the day you make any change. The page shows it as
"Schedule last updated", and calendar apps are given it as the date each event was issued.

### Add a tournament

1. Add an entry anywhere in the `tournaments:` list. The order in the file does not matter; the
   page sorts by date.

   ```yaml
     - id: marquette-2027
       name: Marquette University High School
       start: 2027-02-06
       events: [policy, lincoln-douglas, public-forum]
       held: in-person
       where: Milwaukee, Wisconsin
       overnight: no
       status: confirmed
       notes: Bus leaves the high school at 6:30 AM.
   ```

2. **If the events are held differently**, describe each group under `byEvent` instead of `events`,
   `held`, `where` and `overnight`. This is what Glenbrooks needs: Lincoln-Douglas and Public Forum
   debate online from the high school, Policy travels to Illinois.

   ```yaml
     - id: glenbrooks-2026
       name: Glenbrooks
       start: 2026-11-21
       end: 2026-11-23
       byEvent:
         - events: [lincoln-douglas, public-forum]
           held: online-at-school
           overnight: no
         - events: [policy]
           held: in-person
           where: Glenview, Illinois
           overnight: yes
       status: confirmed
       notes: Varsity only.
   ```

   Never describe a tournament debated from the high school as in person somewhere else, or
   leave it to `notes`: whether a student needs a ride to school is what `held` is for.

3. **If it is not certain**, say so. `tentative` for a date or place still to be confirmed.
   `conditional` with a `condition` for one that happens only if something else does:

   ```yaml
       status: conditional
       condition: >-
         Our team hosts this tournament. Our students compete in it only if enough families
         volunteer to help run it and some students still need qualifying results, called legs,
         for the state tournament.
   ```

4. **If the build names something new**, such as a host school it has not seen before, it fails
   with a message like `names something at line 47, column 12 (13 characters of capitalised
   words) that has no entry in content/media-consent.yaml`. It never prints the words: open the
   file at that line and column and read the 13 characters that start there ([Finding the spot a
   message names](#finding-the-spot-a-message-names)). If it is a school, a tournament or a place,
   add the whole phrase to `permittedNamePhrases` in `site/content/media-consent.yaml`. If it is a
   person, take it out of the schedule.

5. Update `revised`, then check it builds (see [Check a change](#check-a-change)).

**Two tournaments on the same dates** need nothing from you. The build works out which entries
share a day and marks both on the page ("Same dates as ...") and in each calendar event. Keep both
entries: never merge them, and never drop one because the team will only send students to the
other.

### Change a tournament

Edit the fields that changed, update `revised`, check it builds, and publish.

- **Never change the `id`.** A calendar app knows each tournament by it, so a new `id` is a
  different event. A parent who subscribed loses any reminder they set on the old one, and a parent
  who downloaded the file once and imported it gets a second copy that never goes away. Everything
  else (dates, name, place, status, notes) can change freely: the existing event moves or updates.
- A tournament that has happened **comes off the page**: delete its entry at the next edit, as
  under "Remove a tournament" (Charlie's decision of 2026-10-22). The page shows the rest of the
  season. How the team did goes in the season's results, not the schedule.

### Remove a tournament

Delete its entry, update `revised`, check it builds, and publish. It comes off the page at the
deploy, and off subscribers' calendars the next time their app checks the file.

If the team has simply decided not to go, consider whether families would rather see that than
have the tournament vanish: a note such as `The team is not attending this tournament.` keeps it
visible until the next deploy after the date.

**At the start of a new season**, change `season` (for example to `'2027-28'`) in three files, in
one edit: `site/content/tournaments.yaml`, `site/content/results.yaml` and
`site/content/media-consent.yaml`. The site's tests check that the three are for the same season,
so changing one of them alone fails. In the same edit:

- in the schedule, replace the entries with the new season's, update `revised`, and use new `id`s
  with the new year;
- in the results, take out last season's results (leave `results: []` until the new season's
  first) and update `revised`;
- in the consent file, change only `season`. Every consent entry lapses with the season, so Charlie
  runs the policy's
  [start-of-season check](../policies/website-publishing.md#consent-renewal-and-the-start-of-season-check)
  and brings each entry up to date before the change is published; until then the site's tests
  fail on every entry not yet brought up to date, and a prod build refuses every student the site
  names in a new item, and every photograph it shows, whose entry is not.

**Names in last season's items stay** (the coach's ruling of 2026-12-03). An announcement or a
result published during a season keeps the names that season's consent allowed: the build checks
each one against consent as of its own date, and a new item needs consent for the new season. So
at the start-of-season check, Charlie keeps each student's entry and its last-season record:

- **A student whose form is renewed:** move the entry's `season`, `consentReference` and
  `dateChecked` into a list under it called `earlierSeasons`, then write the new season's in their
  place. The entry then names the student on new items and keeps last season's items as they were:

  ```yaml
  - publishedName: Jordan Rivera
    publishedForm: full-name-and-class-year
    graduationYear: 2028
    consentReference: MC-2027-014
    season: '2027-28'
    dateChecked: 2027-08-20
    earlierSeasons:
      - season: '2026-27'
        consentReference: MC-2026-014
        dateChecked: 2026-09-18
  ```
- **A student who has graduated:** leave the entry as it is while last season's items name them.
  The build knows a graduate from the graduation year, so it does not warn about the entry, and no
  new item can name them.
- **A returning student whose form has not arrived:** leave the entry as it is. Last season's items
  keep the name, a new item cannot name them, and the build and the tests flag the entry until the
  form arrives and it is renewed as above.

**Removal on request still wins, at once.** Deleting a student's entry, or changing it to
`first-name-only`, takes the full name off every season's items in one edit: any item still naming
them fails the build, naming the file, until it is edited. That is the
[Removal on request](../policies/website-publishing.md#removal-on-request) clock, and it does not
wait for an item's expiry.

The build refuses a date outside the season, which is what catches a typed year left over from
last season.

### Check a change

From the repository root. The last command starts the site locally; then open
<http://localhost:3000/schedule/>.

```bash
pnpm --dir site test
SITE_ENV=prod SITE_URL=https://wfbdebate.com pnpm --dir site build
pnpm --dir site dev
```

The build fails, naming the tournament and the field, on a mistake in the file: a misspelt field,
a date that does not exist, an `id` used twice, a conditional entry with no condition, a place on
a tournament debated from the high school, a name nobody has reviewed, an email address or a phone
number. Fix what it names and run it again.

#### Finding the spot a message names

The build's output is public: this repository is public, so the logs of its checks are too, and
the publishing policy says no build log carries a student's name (Students 10). So a message
never repeats a name, an email address, a phone number, a picture's path, a misspelt field or
anything else that was typed into a file. It says **where** it is instead, and you look there:

- **`at line 47, column 12`**: open the file the message starts with, go to line 47, and count
  12 characters in from the start of the line, spaces included; that is where it starts. In VS
  Code, **Go > Go to Line/Column** (Ctrl+G, on a Mac too), type `47:12` and press Enter, and the
  cursor lands on it. Any editor that shows line numbers will do; on GitHub, the numbers are in
  the margin of the file's page.
- **`(13 characters of capitalised words)`**: how long the run of capitalised words is, so you can
  see where it ends. Then decide: a person (take it out, or Charlie adds a consent entry), or a
  school, tournament or place (add the whole phrase to `permittedNamePhrases`).
- **`a field at line 55`**: the line a misspelt or unknown field is on.
- **`result 3`, `tournament entry 5`, `entry-point card 4`, `primaryNavigation entry 2`**: the
  entry by its position in its list, counting from 1 at the top of the file. A tournament with a
  well-formed `id` is named by it as well, and a result by its `scheduleId` or, off the
  schedule, by its date.
- **`consent entry MC-2026-014`**: a student's entry in `site/content/media-consent.yaml`, by its
  consent reference. Search that file for the reference.
- **`of the built page`**: a line in the page the build wrote, in `site/out/`, which only the
  export checks read. Find the same words in the content file the page comes from.

Where the same words appear twice in a file, the message points at the first. That can be a
comment or a field the page does not show, rather than the copy the build read; the words are the
same, so what you decide about them is too.

**A content edit never needs a test edit.** The site's tests check `site/content/tournaments.yaml`
and `site/content/results.yaml` only for what has to be true of them whatever they hold: they
load without a mistake, they pass the publishing-policy and consent checks, no `id` is used twice,
every date is inside the season, and the schedule, the results and the consent file are for the
same season. Everything else (the page's order, the calendar file, the results page) is tested on
made-up tournaments and results of the tests' own. So adding, changing or removing a tournament
or a result, and moving a result to `tournament` and `date` once its tournament is off the
schedule, passes `pnpm --dir site test` without touching anything under `site/tests/`.

If a test fails after an edit that changed only files in `site/content/`, read the message
first: a mistake in the edit is named the same way the build names it, by file, entry and field,
and fixing it is the whole job. If the message names no mistake in what you changed, **that is a
bug in the tests, not a test to change.** Report it to Charlie with the name of the failing test,
and don't edit the test or publish the change until Charlie answers.

### Publish a change

A change to the file is a commit, and nothing reaches the public site except from `main`
([ADR-0013](../adr/0013-two-environments-and-dev-main-promotion.md),
[ADR-0015](../adr/0015-website-content-editing.md#decision-as-accepted) point 4). A change to the
website's content, pages or assets has a lane of its own, **the site lane**, which takes it to the
public site the same day without waiting for the next release
([`v1-e37-t09`](../../plan_specs/v1/e37-calendar-and-announcements/t09-site-changes-publish-without-a-release.yaml)).
Use it for every schedule change, every result, every correction and every takedown.

**What the lane is.** A `site/<what-changed>` branch from `main`, a pull request from it into
`main`, the operator's deploy, and the back-merge into `dev` the same day. GitHub refuses the pull
request if the branch changes anything outside `site/`, changes a dependency manifest or lockfile
(`site/package.json`, `site/pnpm-lock.yaml` and the like), or changes nothing: those go through a
promotion of `dev`. Before it can merge, `validate-dev` builds the commit **for prod**, where the
publishing-policy and consent guards stop the build on an unfilled consent reference, a `[[TBD]]`
marker or a name nobody has reviewed, and runs the export checks against that build. A student's
name and a photograph follow the same consent rule there: each needs a consent entry for this
season, checked during that season (1 August to 31 July), with its reference filled in, and the
prod build refuses one whose entry is for another season, not checked during this season, or still
waiting for its reference. A dev preview prints the same problems and still comes up. The policy's
[pre-publication checklist](../policies/website-publishing.md#pre-publication-checklist) is in the
pull request's template, and item 16 is unchanged: anything that names a student needs Charlie to
have seen it.

**Before you start.** The lane needs **the Mac that holds the `prod-deploy` and `dev-preview`
worktrees** (the runbook's [deploy worktrees](../runbooks/team-website.md#the-deploy-worktrees)),
signed in to `gh` and to the AWS SSO session, with `pnpm` and `uv`. Every block below runs in one
terminal window, because the first one sets `SITE_BRANCH` for the rest. The whole lane takes about
an hour, most of it waiting for checks.

**1. Start the branch** in the `dev-preview` worktree. Name it for what changes, one word or a
few joined with hyphens: `site/results-ronald-reagan`, `site/schedule-2026-11-07`. The block
refuses if that worktree holds uncommitted changes, which would be someone's unfinished work.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
SITE_BRANCH=site/results-ronald-reagan
if [ -n "$(git status --porcelain)" ]; then echo "STOP: dev-preview has uncommitted changes:"; git status --short; else git fetch origin && git switch -c "${SITE_BRANCH}" origin/main && pnpm --dir site install --frozen-lockfile; fi
```

Success looks like `Switched to a new branch 'site/results-ronald-reagan'`, and pnpm ending
`Done`.

**2. Make the change** in `site/content/` (the schedule, the results, the consent file), as the
sections above describe, and update `revised`.

**3. Check it, and commit it.** The first line is the site's own checks; the second is the prod
build and the export checks, which is what `validate-dev` will run; the last line asks the same
question GitHub will, so a refusal shows here first.

```bash
pnpm --dir site lint && pnpm --dir site typecheck && pnpm --dir site test
SITE_ENV=prod SITE_URL=https://wfbdebate.com site/scripts/export-checks.sh
git add site
git commit -m "Results from the Ronald Reagan tournament"
uv run scripts/check_promotion_source.py site-only --head "${SITE_BRANCH}"
```

Success looks like the tests and the export checks passing, and the last line printing
`OK: Every one of the N changed path(s) is under site/ and none is a dependency file.` A build that
stops on a publishing-policy problem names the file and the field: fix the fact and run the block
again from the top. `FAILED` on the last line names what is outside the lane; take it off the
branch.

**4. Preview it on dev** and read it on a phone, as a parent would. The deploy takes about four
minutes, most of it the invalidation.

```bash
aws sso login --sso-session debate
scripts/site_deploy.sh dev
uv run scripts/site_smoke.py --env dev --url https://dev.wfbdebate.com --expect-sha "$(git rev-parse HEAD)"
git rev-parse HEAD
```

Success looks like `Deployed <sha> to dev`, then `All N checks passed.` The last line prints the
commit: it goes on the pull request's `Dev build:` line.

**5. Push it and ask `validate-dev` to check it.** The dispatch runs from `dev`, whichever branch
is being checked. It takes a few minutes; the second block asks for the status, and is run again
until it says `success` or `failure`.

```bash
git push -u origin "${SITE_BRANCH}"
gh workflow run validate-dev.yml --ref dev -f sha="$(git rev-parse HEAD)" -f site_only=true
```

```bash
gh api "repos/charlesclark2/debate-intelligence/commits/$(git rev-parse HEAD)/status" --jq '.statuses[] | select(.context == "validate-dev") | .state + "  " + .description'
```

Success looks like `success  site only: nothing outside site/ changed since main; prod build,
policy and consent guards and export checks green`. `pending` means it is still running. Nothing
printed for more than a minute after the dispatch means the run refused the commit before
posting anything: `gh run list --workflow validate-dev.yml --limit 3`, then `gh run view <id> --log-failed`
says why. `failure` links the run that failed; fix the branch, commit, and repeat from step 3 (a
new commit needs its own dispatch).

**6. Open the pull request.** This opens GitHub in the browser with the site template filled in.
Write what changes, paste the commit from step 4 on the `Dev build:` line, and tick the checklist:
every item, honestly. Then create the pull request.

```bash
open "https://github.com/charlesclark2/debate-intelligence/compare/main...${SITE_BRANCH}?template=site.md&expand=1"
```

**7. Merge it** when every check is green. The first command waits for them; the second merges
with a merge commit, the only kind `main` takes.

```bash
gh pr checks "${SITE_BRANCH}" --watch
gh pr merge "${SITE_BRANCH}" --merge
```

Success looks like every check `pass`, then `Merged pull request`. A red `promotion-source` names
what is outside the lane. A red `back-merge` means the previous site change, or a hotfix, has not
been merged back into `dev`: do step 9 for it first, then
`gh pr checks "${SITE_BRANCH}" --watch` again.

**8. Deploy prod** from the `prod-deploy` worktree, exactly as the runbook's
[Deploy prod](../runbooks/team-website.md#deploy-prod) says. About five minutes.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/prod-deploy
git pull --ff-only
pnpm --dir site install --frozen-lockfile
git status --porcelain
aws sso login --sso-session debate
scripts/site_deploy.sh prod
uv run scripts/site_smoke.py --env prod --url https://wfbdebate.com --expect-sha "$(git rev-parse HEAD)"
```

Success looks like `clean, on main, and equal to origin/main.`, a clean prod build, the
invalidation completing, and `All N checks passed.` The page has changed for parents now.
Under `Deployed <sha> to prod`, the deploy also says whether the Debater login link is on, and whether
the file or the command decided that.

**9. Merge `main` back into `dev`, the same day.** The merge into `main` opened a
"Back-merge main → dev" pull request about a minute later. The first command lists it; put its
number in the next two. Merge it with a merge commit, never a squash.

```bash
gh pr list --base dev --head main --state open
```

```bash
gh pr checks <number> --watch
gh pr merge <number> --merge
```

Success looks like the pull request listed, its checks `pass`, then `Merged pull request`. If
nothing is listed after a few minutes, GitHub lost the push: run
`gh workflow run back-merge.yml --ref dev`, which opens it. If GitHub says the pull request
**has conflicts**, see [When the back-merge conflicts](#when-the-back-merge-conflicts).

**10. Put the preview worktree back on `dev`.**

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git switch --detach origin/dev
git branch -D "${SITE_BRANCH}"
```

**Something that is not a website change** still goes the old ways: anything outside `site/`
waits for the next promotion of `dev`, or, if it is urgent, the hotfix path in
[branching and environments](../process/branching-and-environments.md). A change to the site's
dependencies (`site/package.json`, its lockfile) goes into `dev` on a task branch and reaches
`main` at a promotion.

#### When the back-merge conflicts

The back-merge pull request's head is `main` itself, so a conflict cannot be fixed on it. It
happens only when `dev` changed the same lines of `site/` after your branch was cut, which is why
step 9 is the same day. Merge `main` into a branch of `dev` by hand, fix the files git names, and
merge that into `dev` with a merge commit. Then the open back-merge pull request has nothing left
to bring: close it.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview
git fetch origin
git switch -c back-merge/site-by-hand origin/dev
git merge origin/main
```

Edit each file git lists as conflicted, keeping both sides' changes, then:

```bash
git add site
git commit --no-edit
git push -u origin back-merge/site-by-hand
gh pr create --base dev --head back-merge/site-by-hand --title "Back-merge main → dev, conflicts resolved by hand" --body "Merges main into dev; the automatic back-merge pull request had conflicts in site/."
gh pr checks back-merge/site-by-hand --watch
gh pr merge back-merge/site-by-hand --merge
```

#### Bringing dev's site to main

When a site **feature** has landed on `dev` (a new page, a new section of the home page), the lane
can carry all of `dev`'s `site/` to `main` at once, with Charlie's word. It is steps 1 to 10 with
step 2 replaced by the line below, which makes the branch's `site/` exactly `dev`'s, deleted files
included. The lane refuses it if `dev`'s site dependencies differ from `main`'s: then it waits for
a promotion.

```bash
git restore --source=origin/dev --staged --worktree -- site
```

#### Installing the lane, once

The lane's check has to be on `main` before GitHub will accept a `site/` pull request, because a
pull request's checks run from its merge with `main`. The task that built it merged into `dev`;
one hotfix carries its five guard files to `main`. Run these blocks once, in order, never on a
Wednesday (the weekly cloud run's day; each block refuses one), and not before Thursday
2026-10-29's image deploy has finished.

The first block builds the hotfix branch in the `dev-preview` worktree from `main`, takes the five
files from the task's commit on `dev`, and refuses if `main`'s copies were not the ones the task
started from (then the hotfix would carry someone else's change too).

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day."; elif [ "$(date +%Y%m%d)" -lt 20261029 ]; then echo "STOP: not before Thursday 2026-10-29's image deploy."; elif [ -n "$(git -C ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview status --porcelain)" ]; then echo "STOP: dev-preview has uncommitted changes."; else cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview && git fetch origin && LANE_COMMIT="$(git log origin/dev -1 --format=%H --grep='^v1-e37-t09-site-changes-publish-without-a-release')" && echo "lane commit: ${LANE_COMMIT}" && LANE_FILES=(scripts/check_promotion_source.py .github/workflows/promotion-guard.yml .github/PULL_REQUEST_TEMPLATE/site.md tests/scripts/test_check_promotion_source.py tests/scripts/test_promotion_guard_workflow.py) && git diff --quiet origin/main "${LANE_COMMIT}^" -- "${LANE_FILES[@]}" && git switch -c hotfix/install-site-lane origin/main && git checkout "${LANE_COMMIT}" -- "${LANE_FILES[@]}" && git commit -m "Hotfix: install the site lane's guard on main (v1-e37-t09)"; fi
```

Success looks like `lane commit:` and a 40-character commit, then `Switched to a new branch
'hotfix/install-site-lane'` and a commit of 5 files. A `STOP:` line, an empty `lane commit:`, or
the block ending without a commit means stop: say what it printed.

The second block checks the branch carries those five files and nothing else, against `main`.

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day."; elif [ "$(git diff --name-only origin/main...HEAD | LC_ALL=C sort | tr '\n' ' ')" = ".github/PULL_REQUEST_TEMPLATE/site.md .github/workflows/promotion-guard.yml scripts/check_promotion_source.py tests/scripts/test_check_promotion_source.py tests/scripts/test_promotion_guard_workflow.py " ]; then echo "OK: only the lane's five guard files differ from main."; else echo "STOP: the branch differs from main in:"; git diff --name-only origin/main...HEAD; fi
```

Success looks like `OK: only the lane's five guard files differ from main.` Anything else: stop.

The third block pushes the branch and dispatches the hotfix pre-release, which builds it and asks
`validate-dev` to validate it, like any hotfix.

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day."; else git push -u origin hotfix/install-site-lane && gh workflow run dev-prerelease.yml --ref hotfix/install-site-lane; fi
```

The fourth block asks for the status on the hotfix head; run it until it says `success`, then
note the pre-release it names for the `Dev build:` line. It opens the pull request with the hotfix
template; write "The site lane's guard is not on main" as the incident.

```bash
gh api "repos/charlesclark2/debate-intelligence/commits/$(git rev-parse HEAD)/status" --jq '.statuses[] | select(.context == "validate-dev") | .state + "  " + .description'
```

```bash
open "https://github.com/charlesclark2/debate-intelligence/compare/main...hotfix/install-site-lane?template=hotfix.md&expand=1"
```

The fifth block merges it once every check is green and Charlie has approved it, and the sixth,
after the back-merge pull request has opened, merges that into `dev` (its number from
`gh pr list --base dev --head main --state open`). `dev` already holds these files, so it merges
without conflicts.

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day."; else gh pr checks hotfix/install-site-lane --watch && gh pr merge hotfix/install-site-lane --merge; fi
```

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day."; else gh pr list --base dev --head main --state open; fi
```

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day."; else gh pr checks <number> --watch && gh pr merge <number> --merge && cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/dev-preview && git switch --detach origin/dev && git branch -D hotfix/install-site-lane; fi
```

Nothing is deployed: the hotfix changes no page. From then on, the lane above works.

**What parents see, and when.** The page changes when the prod deploy finishes. A parent who
subscribed sees the change whenever their calendar app next checks the file. The file asks for once
a day, and apps treat that as a suggestion: Outlook checks about every three to six hours, Google
Calendar and Apple's Calendar do not publish a figure, and Microsoft says it "can take more than 24
hours". Nobody on the team can make it faster. For anything urgent on a tournament day, contact
families directly instead of relying on the calendar.

**Something about a student got into the schedule.** Follow the runbook's
[Taking something down on request](../runbooks/team-website.md#taking-something-down-on-request),
on the policy's 24-hour clock. If it has to be gone in minutes, the runbook's
[emergency lever](../runbooks/team-website.md#the-emergency-lever) applies, and for the schedule it
has to remove **both** files the text is in: `schedule/index.html` (with the page's other files in
`schedule/`) and `schedule.ics`.

## Results: the season's results file

How the team's students placed is one file: **`site/content/results.yaml`**. Two things are built
from it:

- the **Season results** page, `/results/`, in the main navigation after the schedule: every
  tournament with a result, newest first, each with its date and every placing won there;
- the **newest results** band on the home page, which shows the three newest placings and links
  to `/results/`. It is left off the home page until the season has a result.

A tournament comes off the schedule once it is over, and its results go here. Results are the
part of the site most likely to name a child, so the rules in the publishing policy's
[Results and awards](../policies/website-publishing.md#results-and-awards) apply to every entry,
and the build enforces most of them.

**Results are facts, taken from the tournament's own published results** (on Tabroom or the
tournament's site). Never from memory, and never estimated. If the published results are not up
yet, wait for them.

One entry per placing. The comment at the top of the file lists every field. In short:

| Field | What to put | Example |
|---|---|---|
| `scheduleId` | The tournament's `id` in `site/content/tournaments.yaml`, **while it is still there** | `west-bend-2026` |
| `tournament` | Or, once it has come off the schedule, the tournament's name | `Fort Atkinson` |
| `date` | With `tournament`: its first day, as year-month-day | `2026-10-17` |
| `end` | With `tournament`: its last day, only for a tournament of more than one day | `2026-11-14` |
| `event` | `policy`, `lincoln-douglas` or `public-forum` | `lincoln-douglas` |
| `division` | `varsity`, `junior-varsity` or `novice` | `varsity` |
| `placing` | One of the placings the site publishes, written in lower case: `first place` to `tenth place`, `top speaker`, `second speaker` to `tenth speaker`, `champion`, `finalist`, `semifinalist`, `quarterfinalist`, `octofinalist`, `double-octofinalist`, `triple-octofinalist`, or `state qualifying leg` for a leg toward the State tournament earned there (never "first" or "second": a leg is not numbered or counted, policy version 1.2) | `quarterfinalist` |
| `students` | Optional. Who placed, exactly as `site/content/media-consent.yaml` writes their name. Leave it out for the team-level form | `[Jordan Rivera]` |

**Update `revised`** at the top of the file to the day you make any change. The page shows it as
"Results last updated".

### Add a result

1. Add an entry to the `results:` list. If the list says `results: []`, replace the `[]` with the
   first entry. The order in the file does not matter; the page sorts by tournament, newest first.

   ```yaml
     - tournament: Marquette University High School
       date: 2027-02-06
       event: lincoln-douglas
       division: varsity
       placing: quarterfinalist
       students: [Jordan Rivera]
   ```

   A Public Forum or Policy result names **both partners or neither**:

   ```yaml
     - scheduleId: west-bend-2026
       event: public-forum
       division: novice
       placing: semifinalist
       students: [Jordan Rivera, Sam Okafor]
   ```

   A **speaker award** (`top speaker`, `second speaker` to `tenth speaker`) is an individual's
   award, so it names **the speaker alone**, in Public Forum and Policy too, never their partner
   (the policy's [Results and awards](../policies/website-publishing.md#results-and-awards) 1,
   version 1.4):

   ```yaml
     - tournament: Marquette University High School
       date: 2027-02-06
       event: policy
       division: varsity
       placing: third speaker
       students: [Jordan Rivera]
   ```

   The page prints it as "Third speaker, Varsity Policy debate: Jordan Rivera (2028)". If both
   partners won a speaker award, that is two entries, one for each speaker. Every other placing
   in Public Forum or Policy (a place, a round reached, a state qualifying leg) still names both
   partners or neither.

2. **Two awards at one tournament are two entries**, for example first place and top speaker. The
   page shows both under the one tournament. Never combine them into one line, and never add up a
   student's results across tournaments: a record is something this site does not publish.
3. **Naming a student needs a consent entry first.** A student is named only if Charlie has
   confirmed with the activities office that their family's media-consent form for **this season**
   is on file, and has added them to `students` in `site/content/media-consent.yaml` with their
   graduation year and the consent reference. The page prints the name with the graduation year,
   "Jordan Rivera (2028)". If you are not sure, leave `students` out: see the team-level form below.
4. Update `revised`, check it builds (as under [Check a change](#check-a-change), then open
   <http://localhost:3000/results/>), and publish it (as under
   [Publish a change](#publish-a-change)). **A result that names a student needs Charlie to have
   seen the exact line before it publishes** (the policy's
   [Pre-publication checklist](../policies/website-publishing.md#pre-publication-checklist), item
   16).

### The team-level form

Leave `students` out and the result is published without a name: "Quarterfinalist, Varsity
Lincoln-Douglas: a Whitefish Bay debater", or "a Whitefish Bay team" for a partner event. A
speaker award is always "a Whitefish Bay debater", in a partner event too: "Top speaker, Varsity
Public Forum: a Whitefish Bay debater". It is always allowed, and the page shows it exactly like a
named result, never as something lesser.

Use it when:

- the student's media-consent form for this season is not confirmed, or you are not sure;
- the student or their family asked for a first name only, or for no name;
- one partner of a partnership may not be named, because then neither is (a speaker award names
  only its speaker, so only the speaker's consent matters there);
- anything about naming them gives you pause.

**You never write a team-level line yourself.** Leaving `students` out is all it takes. The build
also switches a named result to the team-level form **by itself** whenever a named student's
consent entry is not current for the season (a form that lapsed at the start of the season, or
a check dated outside the season) or asks for less than the full name. That is why a reduced-name
request or a lapsed form is an edit to `site/content/media-consent.yaml` alone: every result
naming that student changes with it.

### Correct a result

Edit the entry, update `revised`, check it builds, and publish. A correction to a name, a placing
or a division that a family has pointed out is published as soon as it can be; one that takes a
student's name off the site is a takedown, below.

### Take a result down

**A request to take down a student's name or a result is met within 24 hours.** That is the
policy's student clock ([Removal on request](../policies/website-publishing.md#removal-on-request)),
it starts when the request arrives, a tournament weekend does not stop it, and nobody is asked for
a reason.

1. **Change the file.**
   - To take a student's **name** off: delete it from `students` in every entry that names them,
     so those results show in team-level form, and delete or change their entry in
     `site/content/media-consent.yaml` as the family asked. The team's result stays; only the name
     goes.
   - To take the **whole result** off, because the family asked for that: delete the entry.
2. **Publish it through the site lane** straight away, not at the next promotion: a `site/`
   branch from `main`, deployed to dev and checked, merged into `main`, prod deployed, and `main`
   merged back into `dev` the same day ([Publish a change](#publish-a-change)). Then follow the runbook's
   [Taking something down on request](../runbooks/team-website.md#taking-something-down-on-request)
   to confirm it is gone.
3. **If it has to be gone in minutes**, the runbook's
   [emergency lever](../runbooks/team-website.md#the-emergency-lever) applies. A result is in two
   places: the `results/` folder, and, while it is one of the three newest, **the home page**
   (`index.html`, `index.txt` and the `__next.*.txt` files at the top of the bucket). Removing the
   home page takes the front page down until the rebuild is deployed, which the policy accepts: a
   missing page is better than a name left up.

### What the build refuses

The build checks every entry and stops, in the dev preview as well as in prod, with a message
naming the entry, the field and the policy rule. It never repeats what is written in the entry: not
a student's name, the tournament's name, the placing or a misspelt field. A result is named by its
position in the file and its `scheduleId`, or "off the schedule" and its date; a misspelt field by
its line ([Finding the spot a message names](#finding-the-spot-a-message-names)). It refuses:

- a student in `students` with no entry at all in `site/content/media-consent.yaml`;
- a Public Forum or Policy result naming one partner, unless it is a speaker award;
- a speaker award naming two students, in any event, and a Lincoln-Douglas result naming two;
- a placing that is not on the list, and says so when it describes a loss ("lost in
  quarterfinals") or a record ("went 5-1", "ranked second", a points total, bids);
- a capitalised name in `tournament` or `placing`, because the build cannot tell it from an
  opponent's student, and no opponent student is ever named;
- an email address or a phone number anywhere in an entry;
- a `scheduleId` that is not in `site/content/tournaments.yaml`. A tournament that has come off
  the schedule is written with `tournament` and `date` instead;
- a date outside the season, a date that does not exist, or a field it does not know.

If the build says a tournament's name "has not been told about", and it is a school, a tournament
or a town, add the whole phrase to `permittedNamePhrases` in `site/content/media-consent.yaml`.

### Results in an email

**An email never names a student.** It cannot be taken back once it is in an inbox, so an update
about a tournament says how the team did in team-level words and links to the results page,
`https://wfbdebate.com/results/`, where the names live under the consent rules and can come down on
request. How to send one: [parent-email-updates.md](parent-email-updates.md).

## Announcements: one file each in the announcements folder

Each announcement is one Markdown file in **`site/content/announcements/`**
([ADR-0015](../adr/0015-website-content-editing.md#decision-as-accepted) point 2). Three things are
built from the files:

- the **Announcements** band on the home page: every pinned announcement, newest first, then the
  three newest that are not pinned. It is left off the home page while none is published;
- the **news page**, `/news/`, linked from the footer of every page: every published announcement,
  newest first;
- a **page of its own** for each one, `/news/<file name>/`, with its title, date, picture if it has
  one, and the whole text. The home page and the news page show the title, the date and the opening
  words, and link to it.

The folder's `README.md` is the short version of this section and is never published.

### What an announcement file looks like

```markdown
---
title: Novice orientation on Tuesday
date: 2026-11-03
expires: 2026-11-10
pinned: true
---

New debaters and their families: come to the library after school on Tuesday. We'll walk through
the season and answer your questions.
```

The part between the two `---` lines is the **front matter**; everything under it is the
announcement, in Markdown.

| Field | Needed | What to put | Example |
|---|---|---|---|
| `title` | yes | A short headline, in sentence case | `Novice orientation on Tuesday` |
| `date` | yes | The day it first appears, as year-month-day | `2026-11-03` |
| `expires` | no | The last day it appears. Leave it out to keep it up until you remove the file | `2026-11-10` |
| `pinned` | no | `true` keeps it at the top of the home page, above newer ones. Use it sparingly | `true` |
| `image` | no | A picture from the site's own `site/public/` folder, starting with `/`. **Only Charlie adds one**: see [Pictures](#pictures) | `/photos/novice-orientation-2026.jpg` |
| `alt` | with `image` | What the picture shows, for someone who cannot see it | `Two debaters at the podium` |

**The file name is the announcement's web address.** Name it for the day and what it announces, in
lower case with hyphens: `2026-11-03-novice-orientation.md` publishes at
`/news/2026-11-03-novice-orientation/`. Starting with the date keeps the folder in date order and
means a name never repeats from one year to the next. **Never put a student's name in a file
name.** The build makes the address from the file name by lower-casing it and turning every space
or other character into a hyphen, so `Novice Orientation.md` and `novice-orientation.md` would both
be `/news/novice-orientation/`: two files that come to the same address are both refused, and the
message names both.

**The body is Markdown, and only Markdown.** Paragraphs separated by a blank line, `**bold**`,
`*italic*`, lists starting `- `, and links written `[the schedule](/schedule/)` or
`[the tournament's site](https://example.org/)`. **No HTML**: a `<div>`, a `<script>`, an
`<iframe>` or any other tag fails the build rather than being quietly removed, and so do a link
that is not a page on this site, an `https://` address or a `mailto:` address, and a picture from
another website. To point at a video, a form or a calendar elsewhere, link to it; nothing is ever
embedded.

### Add an announcement

1. Make a new file in `site/content/announcements/`, named as above, with the front matter and the
   text. Copy an existing one, or the example above, and change it.
2. Read it once more against [Never post these about students](#never-post-these-about-students).
3. Check it, as under [Check a change](#check-a-change), then open <http://localhost:3000/news/>
   and the home page.
4. Publish it through the site lane: [Publish a change](#publish-a-change). **An announcement that
   names a student needs Charlie to have seen it before it publishes** (the policy's
   [pre-publication checklist](../policies/website-publishing.md#pre-publication-checklist), item
   16); one that names nobody does not.

**Which publish path.** An announcement is a content edit, so under
[ADR-0015](../adr/0015-website-content-editing.md#decision-as-accepted) point 4 it reaches the
public site only from `main`. Use the site lane for every announcement, change and takedown: it
takes a `site/` change to `main` and to the public site the same day. Nothing reaches the site
without that deploy, and no announcement path bypasses `main`.

### Schedule one for later

Give it a `date` in the future. It stays off every page until the first deploy **on or after** that
date. Deploys are run by hand, so for it to appear on its day, deploy that day. The build checks it
the day you write it, so a problem is found then, not on the morning it was meant to go out.

### Change an announcement

Edit the file and publish it the same way. Keep the file name: renaming it changes its address, and
anyone with the old link gets the "page not found" page.

### Pin and unpin

Add `pinned: true` to keep it at the top of the home page, above newer announcements; delete the
line, or write `pinned: false`, to let it fall back into date order. Every pinned announcement is
shown, and they do not count toward the three newest, so pin one or two at most. The news page
lists everything in date order, pinned or not. An expired announcement is hidden even if it is
pinned.

### Expire an announcement

Add `expires:` with the **last day** it should appear. **Expiry takes effect at the next deploy, not
on its date.** The site is static pages built at each deploy, so an announcement expiring on
Tuesday is shown through Tuesday and disappears from the first site built on Wednesday or later. If
nothing is deployed that week, it stays up. When it has to be gone on a particular day, deploy that
day. The build decides "today" in Wisconsin time (America/Chicago), whatever computer runs it.

An expired file can stay in the folder. The build checks every file, expired or not, so delete
expired files at the end of the season. A file from last season that names a student still passes
while that student's entry keeps last season's record (the start-of-season steps under
[Events](#events-the-tournament-schedule-file)); once the entry is deleted or
changed to the first name only, the file fails the build even when nobody can see it.

### Take an announcement down

- **Later, on a set day:** set `expires`, as above, and deploy on or after it.
- **Now:** delete the file and publish through the site lane straight away.

**If it names or pictures a student, or a family has asked**, it comes down within 24 hours of the
request: the policy's student clock
([Removal on request](../policies/website-publishing.md#removal-on-request)). Delete the file,
publish through the site lane, then follow the runbook's
[Taking something down on request](../runbooks/team-website.md#taking-something-down-on-request) to
confirm it is gone. If it has to be gone in minutes, the runbook's
[emergency lever](../runbooks/team-website.md#the-emergency-lever) applies. An announcement is in
up to three places in the bucket: its own folder, `news/<file name>/`; the news page, `news/`
(`index.html`, `index.txt` and its `__next.*.txt` files); and, while it is pinned or one of the three
newest, **the home page** (`index.html`, `index.txt` and the `__next.*.txt` files at the top of the
bucket). A missing page until the rebuild is deployed is better than a name left up.

### Pictures

Only Charlie adds a picture, because every person in it needs a media-consent entry for this season
first (the policy's [Photos and media consent](../policies/website-publishing.md#photos-and-media-consent)).
Send the picture to Charlie, who strips its location and camera data, puts it in
`site/public/photos/` under a name with no student's name in it, and adds its entry to `site/content/media-consent.yaml`
(under `images` for a picture of people, `nonPersonImages` for one with nobody in it). The build
refuses an image with no entry, or one whose consent is for another season or not yet confirmed.

The path in `image`, and in a picture in the text, is the file's path under `site/public/`,
starting with `/` and spelled exactly as the file is named, **capital letters included**:
`/photos/Orientation.jpg` is not `/photos/orientation.jpg`. A Mac finds the file either way, but
the public site does not, so the build checks the spelling itself and refuses a path that is not
a file there. The entry in `site/content/media-consent.yaml` carries the same path, so correct a
mistyped path in both places.

The `alt` text is published too: a screen reader reads it aloud, and a browser shows it when the
picture does not load. So is a caption written `![alt text](/photos/name.jpg "caption")`. Both are
held to the same rules as the text of the announcement. "Two debaters at the podium" is the default;
a student is named in either only as their consent allows.

### What may never be written

Everything in [Never post these about students](#never-post-these-about-students) applies to every
announcement, its title, its picture's alt text and its file name. In short: no student contact
details, no student named without a current consent entry (and never an opponent), no named student
placed at a time and place, nothing sensitive, no photo without consent, and no HTML or embed.

**A student is named in the published form, every time.** That is the name exactly as
`site/content/media-consent.yaml` writes it, then a space and the graduation year in brackets:
"Congratulations to Jordan Rivera (2028)", the same form the results page prints. Write it that way
on the second mention too, or write "she", "he" or "they" instead. A student whose family asked for
the first name only is named by the first name alone, or not at all.

### What the build refuses

The build checks every announcement file, published or not, and stops, in the dev preview as well
as in prod, with a message naming the file, the line and column of the problem and, where there is
one, the rule in the publishing policy it breaks. It never repeats what it found: a name, an
address, a number, a link, a picture's path or a `[[TBD]]` note is named by its line and column
([Finding the spot a message names](#finding-the-spot-a-message-names)), and a file whose name
holds a consented student's name by its position in the folder, in alphabetical order. It refuses:

- a missing `title` or `date`, a date that does not exist, an `expires` before the `date`, a field
  it does not know (`expiry:` for `expires:`), `pinned` that is not `true` or `false`, an `image`
  without `alt` (or `alt` without `image`), and an empty body;
- HTML of any kind, a script or an embed, a link that is not to a page on this site, an `https://`
  address or a `mailto:` address, and a picture from another website;
- an em dash, and an acronym such as PF that the announcement does not spell out;
- an email address that is not the coach's, any phone number, and a capitalised name nobody has
  reviewed, in the title, the text, the alt text or a caption;
- a picture with no media-consent entry, or one for another season;
- a picture whose path is not a file in `site/public/`, spelled letter for letter;
- a student named whose consent entry is for another season or was not checked this season;
- a student named without the published form, "Jordan Rivera (2028)", wherever the name appears:
  the year left off, another year, or the year written another way. The message names the consent
  entry, never the student. A student whose entry allows the first name only, named in full;
- a file name that comes to the same address as another's, a file name with a consented student's
  name in it, and any file in the folder that is not a `.md` file.

A `[[TBD: what is needed]]` marker shows as a "TBD" badge in the dev preview and fails the prod
build, as on every other page.

If the build says an announcement "names something at line 6, column 20", go there and read the
words that start at that column (the message gives how many characters). If they are a school, a
tournament or a place, add the **whole phrase** to `permittedNamePhrases` in `site/content/media-consent.yaml`: "Marquette
University High School", never "Marquette" on its own. A single word is refused there unless it is
on the short reviewed list in `site/src/lib/media-consent.ts` (days, months and a few words such as
"The"), because a list of single words would come to permit a student's name a word at a time.

## The donate page

The page at `/donate/` tells parents and supporters why the team needs support and how to give by
check. It is built from two files, and only one of them is words.

| File | What it holds | Who changes it |
|---|---|---|
| `site/content/pages/donate.md` | The words: the lead, why the team needs support, what a gift covers, receipts, who to ask, and the labels around the check instructions (`howToGive`) | Charlie, like any page. A coach sends Charlie the words |
| `site/config/donations.json` | Where money goes: who the check is payable to, the memo line, who it is mailed to and the address (`checkInstructions`), and the donations policy's version | Only with a change to [`docs/policies/donations.md`](../policies/donations.md) in the same pull request, approved again by Charlie |

So editing the page's words cannot change where money goes. Both files are explained for whoever
maintains the site in [`site/README.md`](../../site/README.md#the-donate-page).

### Change the page's words

Edit `site/content/pages/donate.md` as you would any other page, then check and publish it as in
[Check a change](#check-a-change) and [Publish a change](#publish-a-change). The words follow the
[donations policy](../policies/donations.md):

- **No dollar amount** that Charlie has not given: no suggested gift, no total, no cost per
  student.
- **Nothing about tax.** Do not say a gift is deductible, and do not promise a receipt from the
  team. Receipts come from the district, through the high school's main office or through Charlie
  ([Receipts and tax acknowledgments](../policies/donations.md#receipts-and-tax-acknowledgments)).
- **No student's name**, and no promise to thank a donor by name. A donor is named only by their
  own written opt-in ([Donor recognition](../policies/donations.md#donor-recognition)).
- **Never type the check instructions into the page.** The page shows them from
  `site/config/donations.json`, so the words around them are all the page file holds.

### When the payee, memo line or address changes

Tell Charlie. The change is made in `docs/policies/donations.md` first, under its
[Review and change control](../policies/donations.md#review-and-change-control), with its version
bumped and Charlie's approval recorded. `site/config/donations.json` changes in the same pull
request, with the new `policyVersion`. Never change the config file alone: the build refuses an
instruction that is not, word for word, in the approved policy.

### What the build refuses on the donate page

Every build checks the config against the policy, and then the built donate page itself, and stops,
in the dev preview as well as in prod, on the list below. A problem on the page is named by the
element's tag and its position, such as `the <a> element number 2 on the page`, never by its
address or its words:

- a payee, memo line, recipient or address in the config that is not word for word the policy's,
  or a `policyVersion` that is not the policy's version;
- anything on the page that takes payment details or personal data: a form, an input, a select, a
  text box, an embedded frame or a card-number field;
- a script from another website;
- any link to a payment provider, or marked as the donate link, while the policy records no
  payment address (today the district has none, so gifts are by check only);
- a page that does not show every check instruction word for word.

## When something goes wrong

| What happened | What to do |
|---|---|
| The build fails naming a tournament and a field | Fix that field. The message says what is wrong with it; the table under [Events](#events-the-tournament-schedule-file) says what each field takes |
| The build says a file "names something at line 47, column 12" | Go to that line and column ([Finding the spot a message names](#finding-the-spot-a-message-names)) and read the words there. A school, tournament or place: add the whole phrase to `permittedNamePhrases` in `site/content/media-consent.yaml`. A person: take it out |
| A message gives a line and column but not what is there | That is on purpose: the build's output is public and repeats nothing typed into a file. Go to the spot ([Finding the spot a message names](#finding-the-spot-a-message-names)) |
| A parent sees a tournament twice | Its `id` was changed after it was published. Put the old `id` back. A subscribed calendar drops the extra copy the next time it checks the file; a parent who imported the file once has to delete it by hand |
| A change is on the website but not in a parent's calendar | Their calendar app has not checked the file yet. It will; for anything urgent, contact families directly |
| The build fails naming a result and a field | Fix that field. The message names the policy rule; [What the build refuses](#what-the-build-refuses) says what each one means |
| A family asks for a student's name or a result to come down | Within 24 hours: [Take a result down](#take-a-result-down) |
| `pnpm --dir site test` fails after an edit to `site/content/` only, and the message names no mistake in the edit | A bug in the tests: report it to Charlie with the failing test's name. Never change a test to make a content edit pass ([Check a change](#check-a-change)) |
| A tournament is missing from the page after a deploy | Check its entry is in `site/content/tournaments.yaml` on `main`. A site change or hotfix that was not merged back into `dev` is undone by the next promotion |
| `promotion-source` fails on a `site/` pull request | It names the files: something outside `site/`, a dependency file such as `site/package.json`, or nothing at all. Take them off the branch; a dependency change goes into `dev` on a task branch |
| `back-merge` fails on a `site/` pull request | The previous site change or a hotfix has not been merged back into `dev`. Merge that back-merge pull request ([Publish a change](#publish-a-change), step 9), then check again |
| `validate-dev` never appears on a `site/` commit | The run refused it before posting: `gh run list --workflow validate-dev.yml --limit 3` and `gh run view <id> --log-failed`. Usually the commit is not the branch's head, or the branch changes something outside the lane |
| An announcement is not on the website after a deploy | Check its file is in `site/content/announcements/` on `main`, its `date` is on or before the deploy's day, and its `expires` has not passed. A future `date` waits for a deploy on or after it |
| An announcement is still up after its `expires` date | Expiry takes effect at the next deploy, not on its date: deploy ([Expire an announcement](#expire-an-announcement)) |
| The build fails naming an announcement file | Fix what is at the line and column it gives. [What the build refuses](#what-the-build-refuses-1) says what each message means |
| Something about a student is on the site and should not be | **Phone or text Charlie straight away.** Then take it out of the file and follow [Taking something down on request](../runbooks/team-website.md#taking-something-down-on-request) |

**Who to contact:** Charlie Clark, head coach, at charles.clark@wfbschools.com, or by phone or
text for anything urgent. If Charlie is unreachable and something about a student has to come down,
the second owner listed in
[website-content-accounts.md](../runbooks/website-content-accounts.md#owners) can do it.
