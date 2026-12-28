# Session report: v1-e37-t21-the-debater-login-links-setting-is-saved-in-the-repository

| | |
|---|---|
| Task | `v1-e37-t21-the-debater-login-links-setting-is-saved-in-the-repository` — The Debater login link's setting is saved in the repository, and a command can still override it |
| Spec | [`plan_specs/v1/e37-calendar-and-announcements/t21-the-debater-login-links-setting-is-saved-in-the-repository.yaml`](../../plan_specs/v1/e37-calendar-and-announcements/t21-the-debater-login-links-setting-is-saved-in-the-repository.yaml) |
| Epic / release | `v1-e37-calendar-and-announcements` / `v1.6` |
| Branch | `task/v1-e37-t21-the-debater-login-links-setting-is-saved-in-the-repository` |
| Session status | COMPLETE |

## Summary

The Debater login link now has a saved switch: `showInFooter`, under `debaterLogin` in
`site/content/site.yaml`. **It is `false`**; turning it on is the coach's step. A build follows the switch when
`SITE_DEBATER_LOGIN` is unset, and `on` or `off` on the command wins over it, both ways. Any other word or
switch value is refused. The deploy script says as its first line, and again under `Deployed`, whether the
link is on and whether the file or the command decided, and says so when the two differ. The link's words,
addresses and place are unchanged, and so is every page and policy. Nothing was deployed.

**For the PM:**

1. **One changed sentence in the coach's guide needs the coach's approval**:
   [below](#the-coachs-guide-one-sentence-for-the-coachs-approval).
2. **No deploy block refuses a leftover `SITE_` variable.** `v1-e37-t19`'s session was right. The README's
   sentence is corrected, and so is a code comment that said the same. A forgotten `SITE_BUILD_DATE` can
   therefore reach a prod build. See [Follow-up work](#follow-up-work).
3. **The deploy also refuses a `site/.env` file that sets `SITE_DEBATER_LOGIN`**, which the spec does not ask
   for. See [Deviations](#deviations-from-the-spec).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-link-setting-is-saved` | Done | `tests/scripts/test_site_deploy.py`: 35 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: with the command unset, the link is in every footer when the switch is true and nowhere in the export when it is false; shown failing first | PASS | **Red**, with the switch in the file and nothing reading it: `login-flag.test.tsx` 13 failed, 12 passed. The export checks, on a real build with the switch true, gave 1 failed, 153 passed: `expected [] to deeply equal [ 'A' ]`. **Green:** 25 passed, and the export runs in the table below |
| ac2: `on` and `off` each win over either switch value; any other word or value is refused | PASS | Site tests: both commands against both values; `true`, `false`, `ON` and `off ` refused on the command; `on`, `yes`, `'true'`, `1` and nothing refused in the file. Deploy tests: `On` refused on the command, and four bad switches refused before anything runs, even with the command set |
| ac3: the deploy script says whether the link is on, which decided, and when they differ | PASS | `test_site_deploy.py`, 7 cases, each checking the first lines and the lines under `Deployed`. **Red:** 12 failed, 23 passed. **Green:** 35 passed |
| ac4: the switch is false, and changing it to true needs no test edited | PASS | The table below. `test_site_deploy.py` was also run in a copy whose `site.yaml` says true: 35 passed |
| ac5: the runbook, the coach's guide and `site/README.md` say what the deploy now does | PASS | [The Debater login link](../runbooks/team-website.md#the-debater-login-link), [Publish a change](../guides/coach-website-editing.md#publish-a-change) step 8, and [Settings](../../site/README.md#settings). `check_links.py` and `check_command_blocks.py` pass |
| Node: saved link setting checks pass | PASS | As ac3 |

**ac4, with each value of the switch.** Two copies of the committed site. In the second, the switch's one word
was the only change.

| Run | Switch `false` | Switch `true` |
|---|---|---|
| `pnpm --dir site test` | 1421 passed | 1421 passed |
| `export-checks.sh`, prod, command unset | 154 passed; the prod tub's address in 0 of 15 pages, and no tub address in any file | 154 passed; in 15 of 15 pages |
| `export-checks.sh`, prod, the command saying the opposite | `on`: 154 passed; in 15 of 15 pages | `off`: 154 passed; in 0 of 15 pages, and in no file |
| `export-checks.sh`, dev, command unset | 154 passed; in 0 of 15 pages, and in no file | 154 passed; the dev tub's address in 15 of 15 pages, prod's in none |

The first `pnpm --dir site test` pair, run beside other sessions at a load of 31 to 57, failed 4 tests with the
switch `false` and 1 with it `true`. All five are accessibility tests this task does not touch: four passed their
10-second limit, and one could not start because a timed-out one was still running. The table has the second pair,
with three workers (`--maxWorkers=3`). No test was changed between the two.

The runbook's blocks have not been run: a session does not deploy.

**Other checks.** `ruff format --check`, `ruff check`, `pyright` (whole project, 0 errors), `lint-imports`, `shellcheck
scripts/site_deploy.sh`, `pnpm --dir site lint`, `typecheck` and `validate_specs.py` pass.

**Affected set.** Run once, on the committed change, with `scripts/affected_tests.py --run --slow` → exit 0: 117 of
963 test files, 3,607 passed in 198 s, and no slow test to run in the 2 slow files. Left to the pull request's CI,
which must be green before the merge: 5 files, 91 tests, in `tests/smoke` and `bucket_mode`. This task changed none
of them.

## Files changed

- **`site/content/site.yaml`**: the switch, and the comment that says what it does and when it may change.
- **`site/src/`**: the settings schema takes only true or false, and the flag follows the command, then the
  switch. The rest is comments.
- **`site/tests/`**: the link's tests set the switch themselves; the export check works out its own answer; seven
  fixtures gain the new line.
- **`scripts/site_deploy.sh`** and its tests: reads the switch, says what decided, and no longer sets
  `SITE_DEBATER_LOGIN` for the build. The build inherits it when the operator set it.
- **`docs/runbooks/team-website.md`, `docs/guides/coach-website-editing.md`, `site/README.md`**: ac5.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 27 cases: 15 for the site, 12 for the deploy script | 7 cases, for "unset or misspelled means off" and the old last line | About 10 on a loaded Mac: 9 for the deploy script's link cases, under 1 for the site's |

Over 25 because the rule is a grid, two settings with two values each, and every refused spelling is a row. They
are rows of seven tests.

## The coach's guide: one sentence, for the coach's approval

[Publish a change](../guides/coach-website-editing.md#publish-a-change), step 8, after "The page has changed for
parents now." The command there is unchanged. New:

> Under `Deployed <sha> to prod`, the deploy also says whether the Debater login link is on, and whether the file
> or the command decided that.

## Deviations from the spec

- **A `site/.env` file that sets `SITE_DEBATER_LOGIN` is refused.** `next build` reads such files. The script used
  to set the variable for every build, which overruled them. Now that it passes the setting on only when it is
  set, as the spec asks, such a file would decide while the deploy said the switch had. No such file exists here.
- **A comment in `site/src/lib/announcements.ts` is corrected** with the README's sentence. It made the same
  claim.

## Decisions and assumptions

- **The name is `showInFooter`**, so that the line reads as what it does.
- **`SITE_DEBATER_LOGIN` set to nothing counts as unset**, as `SITE_BUILD_DATE` already does.
- **A bad switch is refused even when the command is set**, because the build refuses the file as well.
- **The script reads the switch strictly**: one line, `  showInFooter: true` or `false`, a comment allowed after
  it. A spelling YAML would take but the script cannot read, such as `True`, stops the deploy instead of being
  guessed at.
- **The two lines now say "Every page of this build has it"**, which is true at the start as well as at the end.

## Operator follow-ups

Nothing is needed before the merge. On the day of the first debater's grant or later, with this task on `main`:
the runbook's [two steps](../runbooks/team-website.md#the-debater-login-link), the command first and then the
switch by the site lane.

## Follow-up work

- **A leftover `SITE_BUILD_DATE` reaches a prod build unnoticed** (E37). It would publish the wrong day's
  announcements. A small task could have `site_deploy.sh prod` refuse it, or name the date it built for.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at f385c12. All five criteria hold.

**The coach approved the guide's new sentence on 2026-12-27**, word for word as it stands in step 8 of "Publish a change".

Checked by the PM, joined with `dev` at a16f0271: all 1,421 site tests passed, and so did the deploy script's tests with the document and spec tests (431). With the switch changed to `true` and nothing else, the link's tests (25) and the deploy script's (35) still passed. Six planted faults were each caught: the file ignored, `off` on the command ignored, any word accepted on the command, a quoted switch accepted, no line when the two differ, and a `site/.env` file let through. The export checks on a real build were not repeated here; the pull request's CI must be green.

The refusal of a `site/.env` file that sets `SITE_DEBATER_LOGIN` goes past the spec and is right: without it, the deploy could say that the switch decided when it had not.

A forgotten `SITE_BUILD_DATE` deserves a small P3 task: a prod deploy refuses to run while it is set, and a dev deploy names the date it built for. Nothing waits for it.
