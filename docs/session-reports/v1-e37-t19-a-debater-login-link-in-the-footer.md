# Session report: v1-e37-t19-a-debater-login-link-in-the-footer

| | |
|---|---|
| Task | `v1-e37-t19-a-debater-login-link-in-the-footer` — A Debater login link in the website's footer opens the tub at tub.wfbdebate.com |
| Spec | [`plan_specs/v1/e37-calendar-and-announcements/t19-a-debater-login-link-in-the-footer.yaml`](../../plan_specs/v1/e37-calendar-and-announcements/t19-a-debater-login-link-in-the-footer.yaml) |
| Epic / release | `v1-e37-calendar-and-announcements` / `v1.6` |
| Branch | `task/v1-e37-t19-a-debater-login-link-in-the-footer` |
| Session status | COMPLETE |

## Summary

The Debater login link is now in the footer of every page, beside the Instagram link, and opens the tub
of the environment the site was built for. It is off by default, and off, no word or address of it is in
the export. The deploy script says at the end whether the build has the link, and the runbook gives the
coach the blocks to turn it on and off and the signed-out check. The Students and AI page (`v1-e37-t20`)
is in the repository with the coach's exact words and `draft: true`, so it is not on the site.
`v1-e37-t20` stays Blocked.

**The PM should look at three things first:**

1. **Two of the page's statements need the coach before it is published**: that *one* part of the tool
   uses AI, and that a parent can ask what their student sent. The coach has no way to read that today.
   See [the sentence check](#the-students-and-ai-page-sentence-by-sentence).
2. **The link goes off with any later prod deploy that forgets the setting.** The runbook says so, but the
   coach's own guide still has the plain command. See [Follow-up work](#follow-up-work).
3. **The website policy's two corrections** are drafted below for the coach's approval.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `debater-login-footer-link` | Done | `pnpm --dir site test`: 33 files, 1411 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: on, one link in every footer to the environment's tub, header unchanged; off, nothing in the export; shown failing first | PASS | **Red:** the new `login-flag.test.tsx` against a version that kept the header link and refused nothing: 14 failed at their assertions, 1 passed. That one, "the same header either way", had failed at its own assertion against the original code. **Green:** 15 passed. **Export:** `site/scripts/export-checks.sh` for dev/off, prod/off and prod/on: 14 files, 154 passed each. dev/on was not built through the export checks; the unit tests render it. Screenshots at 500 and 1280 pixels show the link under Instagram and the nine header links unchanged |
| ac2: lint, typecheck, test and build pass offline; third-party and cookie checks unchanged | PASS | `pnpm --dir site lint`, `typecheck` → no errors. `test` → 1411 passed. `build` runs inside `export-checks.sh` with `SITE_ENV=prod` → 154 passed. The third-party and cookie checks were not edited, and pass with the link on and off |
| ac3: the runbook says when and how; the two policy corrections are drafted here | PASS | [The Debater login link](../runbooks/team-website.md#the-debater-login-link), and [below](#the-website-policys-two-corrections-for-the-coach) |
| Node: site tests pass | PASS | As above |

The blocks in the runbook have not been run: a session does not deploy. The one-line `grep` they end with
was tried against the local export, and prints the prod address with the link on and nothing with it off.

**`v1-e37-t20`, which stays Blocked.** Its ac1 was tried in a scratch copy only. With the draft line taken
out and a prod build, the export checks gave 158 passed, the footer listed the page on 16 of 16 pages, the
header on none, and the sitemap once. The unit tests gave 1414 passed. Its ac2 is the coach's step.

**Other checks.** `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` (24 kept),
`shellcheck scripts/site_deploy.sh`, `check_command_blocks.py`, `check_links.py` and `validate_specs.py`
all pass.

**Affected set.** Run once with `scripts/affected_tests.py --run --slow` → exit 0: 119 of 951 test files, 3,444 passed in 227 s, and no slow test to run in the 2 slow files. Left to the pull request's CI, which must be green before the merge: 5 files, 91 tests, in `tests/smoke` and `bucket_mode`. This task changed none of them.

**Planted breaks**, in a scratch copy, each caught: the loader publishing drafts (both draft tests), a draft
in the sitemap only, the layout ignoring the flag (the export test and two unit tests), and a header label
that is too long.

## Files changed

- **`site/content/`**: `site.yaml` holds the link's words and its two addresses;
  `pages/students-and-ai.md` is new, a draft; `media-consent.yaml` gains one reviewed phrase, the law's name.
- **`site/src/`**: the flag, the settings schema, the footer, the frame, the layout and the footer's style.
  The schema accepts only a team tub host, and only a note that says "team members".
- **`site/tests/`**: the link's tests rewritten, two draft-page tests, one narrowed test, seven fixtures.
- **`scripts/site_deploy.sh`** and its tests: refuses a setting other than `on` or `off`, and says which it was.
- **`docs/runbooks/team-website.md`, `site/README.md`**: the coach's steps, and the setting.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 20 cases: 15 for the link (rewritten), 2 for drafts in the export, 3 for the deploy script | 9 cases, for the header link and `/app/` | About 2: under 0.4 s for the link's tests, about 1.5 s for the deploy script's |

## Deviations from the spec

- **`v1-e37-t20`'s page is in this branch**, as the spec's amendment and the coach's prompt allow.
- **The deploy script changed**, which the spec does not ask for (`scripts` is in its packages). The build
  reads `On` or `true` as off, so a typing slip would have deployed without the link and said nothing.
- **Two things would have stopped the page from being published later**, and are fixed now. The prod build
  refused "Children's Online Privacy Protection Act" as an unreviewed name, so it is a reviewed phrase. A
  test held every page's menu label to 13 characters; it now covers only pages in the header, since
  "Students and AI" is 15 and will be in the footer only.
- **`SITE_DEBATER_LOGIN_URL` is removed.** The address comes from `site.yaml` by environment, so a prod
  build cannot be pointed at the dev tub.

## Decisions and assumptions

- **The link's words** are "Debater login (for team members, opens a separate site)", in the form the
  Instagram link uses. The coach can change them in `site/content/site.yaml`.
- **The page's description**, which search engines show, was a line the text did not have. It uses the
  approved text's first two sentences. For the coach, a shorter choice from approved words: "Our debaters
  use a team research tool to prepare for practice and tournaments."
- **The page's place in the footer** will be between Donate and Accessibility.

## What a debater meets after the click

Read from the tub's code (`debate_api/access.py` and `routes.py`, `debate_core/application/tub/`) and
[the accounts guide](../guides/evidence-search-accounts.md). Nothing was opened live.

| | What they see |
|---|---|
| **Signed out** | The tub sends them straight to its sign-in at `auth.tub.wfbdebate.com`: username, password, then a code. After that, the search page |
| **Signed out, first time** | The same, and they also choose a new password and set up an authenticator app |
| **Already signed in** | The search page at once. A sign-in ends after 1 hour without use, or after 12 hours |

What is rough, none of it changed here:

1. **A first sign-in has 5 minutes** (`sessions.py:57`). Setting up an authenticator can take longer. The
   student then reads "Sign-in did not finish" and must start again. Clicking the link in two tabs does the
   same to the first tab.
2. **On a shared computer**, whoever clicks next is the last student, until that student signs out or an
   hour passes.
3. **The names differ.** The website says "Debater login" and the tub calls itself "Team evidence search".
4. **No way back.** The "signed out" and "sign-in did not finish" pages have no link to the team website.
5. **Prod's tub does not tell search engines to stay away**; only dev's does (`distribution.tf:93`). A
   public link lets them find the address. They would meet the sign-in and no evidence.

## The Students and AI page, sentence by sentence

Checked against the policy and the code as they will be when students' cuts go to Anthropic's own service.
The words are unchanged. "Policy" is [caselist-data-use.md](../policies/caselist-data-use.md).

| Sentence | Result | Proof |
|---|---|---|
| Our debaters use a team research tool… | True from the first grant | `v1-e39-t10`; ADR-0021 |
| **One part of it uses AI** | **Coach to decide** | See 1 below |
| A student writes an argument… the tool finds a published article and picks out a passage | True. A student may also give a link, and then nothing is searched for. The AI also writes the card's tag | `cut_jobs/runner.py`, `templates/cut.html`, `cut_job.html:9` |
| The quoted words are the article's own | True | `cut_jobs/runner.py` gives out only a card that passed the check; policy, E42 gate item 7 |
| Students are taught to check the source | **The coach's word** | The tool also says so: `cut.html` |
| We use it for schoolwork only | True as the rule. No file can prove what is typed | Policy, Permitted uses; the coach's ruling in the `v1-e42-t01` report |
| Each student needs an account from the coach | True. Cutting needs a second permission too | ADR-0019; the accounts guide |
| The tool tells students when they are using AI | True | `cut.html`, `cut_job.html:9`, `page_words.py` |
| The AI that chooses the passage is Claude, made by Anthropic | True | Policy, Model provider use; `config/model_routing.prod.yaml` |
| We send Anthropic the sentence and the article | **True only after `v1-e42-t14`** (Pending). Today both go to Amazon. The topic, the card type and the tag are part of the request too | ADR-0023, amendment 1; `cut_jobs/model_company.py` |
| We never send the student's name | True of what the tool adds. A name the student types would go, and the page tells them not to type one | `WEB_CUT_OWNER_ID` (`runner.py:89`); policy, Model provider use |
| Anthropic may keep it for up to 30 days, or longer if flagged | True | Policy, Model provider use and Retention; `page_words.py` |
| We keep a student's request for seven days | True. The copy is erased within days after that. Counts and cost stay longer, without the sentence | `cut_jobs/record.py:65`; `infrastructure/modules/tub_cut/job_table.tf`, `result_bucket.tf` |
| Before that step, the sentence is also read by an AI model on Amazon's cloud service | True, except when the student gives a link, when that step is skipped | `claim_reading.py`; `runner.py:257` |
| We follow the laws… including COPPA | **The coach's word** | Policy version 1.29 records that no debate student is under 13 |
| **Parents can ask us what their student has sent** | **Coach to decide** | See 2 below |
| …or ask us to delete it | True, within limits. See 2 below | The student's Delete button (`cut_job.html:44`); `tub users remove` |
| Deleting it does not delete the copy Anthropic holds | True | `page_words.py`, `what_deleting_leaves`; policy, Retention |

**1. "One part of it uses AI."** A second part already does: an AI model sorts the arguments in the
landscape reports (`config/promoted.yaml`, `landscape.classify_position`). A third is planned, short
summaries labelled as written by AI (`v1-e32-t70` and `v1-e40-t57`, both Pending). If debaters can open
those reports when the page is published, the sentence is not accurate. It is in the description too.

**2. "Parents can ask us what their student has sent."** The coach cannot look it up. The tool shows a cut
only to the student who made it, and the guide says "No command here reads a cut". Today the answer is for
the student to open their own page, within the seven days. To delete, the student uses the Delete button.
The coach's only command, `tub users remove`, deletes the whole account. Either the coach agrees that this
is how a parent will be answered, or a small tool comes first. The policy's E42 gate item 10 rests on this.

**Left out of the page, for the coach to know:** to find articles, search companies receive short queries
made from the sentence, or the sentence itself if that step fails (policy, Model provider use).

## The website policy's two corrections, for the coach

Drafted for [website-publishing.md](../policies/website-publishing.md), version 1.6. **The policy is not
changed.** Neither correction changes a rule.

**Correction 1: `wfbdebate.com` is the public site.** The policy has the two names the wrong way round.

| Where | Now | Proposed |
|---|---|---|
| Header, Applies to | …debate team website at `wfbdebate.org`, in the dev preview and in prod… | …debate team website at `wfbdebate.com`, in the dev preview and in prod… |
| Scope, first bullet | the prod distribution at `wfbdebate.org` (`v1-e36-t02`) | the prod distribution at `wfbdebate.com` (`v1-e36-t02`) |
| Domains and continuity, first paragraph | `wfbdebate.org` is the public site. `wfbdebate.com` redirects to it and serves no content of its own; every rule in this policy applies to whatever either name resolves to. | `wfbdebate.com` is the public site. Every rule in this policy applies to whatever that name resolves to. |

**One fact for the coach to confirm.** That section also says that both domains are registered and
renewed. The runbook records that registering `wfbdebate.org` failed three times on 2026-09-20 and that the
name is not used. If that is still so, "both domains" becomes "the domain" through the whole section.

**Correction 2: the tub's pages are covered by the data-use policy.**

| Where | Proposed |
|---|---|
| Scope, last bullet | Anything else served from the team's domains before the V2 authenticated application exists, **except the tub, named below** |
| Out of scope table, new row | **Subject:** The tub, the team's evidence site for its debaters, at `tub.wfbdebate.com`, and its sign-in pages at `auth.tub.wfbdebate.com`, with the dev copies of both. **Where it lives:** [`docs/policies/caselist-data-use.md`](../policies/caselist-data-use.md). The website may link to the tub. This policy still governs the page that carries the link |

**Proposed approval row, version 1.7:** "Two corrections, no rule changed. The public site is
`wfbdebate.com`. The tub and its sign-in pages are covered by the data-use policy. Approved by Charlie Clark
on (date)."

## Operator follow-ups

Nothing is needed before the merge. Every block is in the runbook.

1. **On the day of the first debater's grant**, once this task is on `main` and the grants work: turn the
   link on and check it signed out. [The Debater login link](../runbooks/team-website.md#the-debater-login-link),
   about 5 minutes. Success: `Debater login link: on.` as the deploy ends, and the sign-in opens in a private
   window.
2. **The coach's decisions**: the two sentences, the policy corrections, and whether
   `wfbdebate.org` was ever registered.

## Follow-up work

1. **Save the setting in the repository (E37), before or soon after the link goes on.** It belongs to one
   deploy, so any prod deploy without it takes the link off. The coach's guide, step 8 of
   [Publish a change](../guides/coach-website-editing.md#publish-a-change), has the plain command, and
   `docs/guides` is outside this task. I recommend a switch in `site.yaml`, changed on the day; the lesser
   fix is a line in the guide.
2. **A way for the coach to answer a parent (E42)**: see point 2 under the sentence check.
3. **A longer first sign-in (E39)**: 5 minutes is short for setting up an authenticator.
4. **The tub's rough edges (E39)**: a way back from the two signed-out pages, one name for the site, and
   whether prod should ask search engines to stay away.
5. **`site/README.md` says the deploy blocks refuse a leftover `SITE_` variable.** I found no such check in
   the runbook or the coach's guide. Not changed here.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, complete. Read at `b4e130f`. `v1-e37-t20` stays Blocked and its page stays a draft.

* **Built twice in the PM's container, as prod.** Off: none of the 15 pages has the link, and no file of the export holds its words or the tub's address. On: all 15 have it once,
  in the footer, to `https://tub.wfbdebate.com/`, and no header has it. The 154 export checks pass both ways, and so do the 1,411 unit tests and the typecheck.
* **The deploy script** refused `On`, `true` and `on` with a space after it, each before any build. Its 25 tests pass.
* **The page's body is the approved text, word for word** (232 words compared by program). It is a draft, and no file of either build holds it.
* **The setting is saved nowhere, which is the one weakness.** A small E37 task saves it in `site.yaml`, with the command's setting still winning both ways, so that turning the link
  off never waits for a merge. It lands before the first prod deploy after the link goes on.
* **When the link goes on:** the day of the first debater's grant, once one debater has signed in on prod, and after a promotion has carried this to `main`. Not at this merge.
* **The first sign-in's five minutes:** agreed, it is short. The account page already gives 15 minutes for the same setup (`ENROLMENT_LIFETIME`). An E39 task looks at it, and at
  Cognito's own limit, before debaters get accounts.
* **The website policy:** the coach decided on 2026-12-27 that `wfbdebate.com` is the site's only name. The correction names no other domain and says nothing about one having been
  registered. It replaces correction 1 above, and still needs the coach's approval of the words.
* **The page's two sentences** ("One part of it" and "Parents can ask us") go to the coach with replacements. Nothing changes on the page until the coach approves them.
* **Left to the pull request's CI:** `tests/smoke` and `bucket_mode`. They must be green before the merge.
