# Session report: v1-e42-t37-a-new-debater-sees-cut-a-card-at-once

| | |
|---|---|
| Task | `v1-e42-t37-a-new-debater-sees-cut-a-card-at-once` — A debater who has just set up the authenticator sees Cut a card at once |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t37-a-new-debater-sees-cut-a-card-at-once.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t37-a-new-debater-sees-cut-a-card-at-once.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t37-a-new-debater-sees-cut-a-card-at-once` |
| Session status | COMPLETE |

## Summary

A debater who was given cutting and finishes the site's own *Set up your authenticator app* page now has *Cut a card* with their
next request. The right is read from the account's groups at the moment the page is finished.

**Only the tub has to be deployed.** There is no Terraform, no new permission and no worker deploy. The sentence in
`tub cutting on` is in the command line, so the coach has it with the next version of that.

The paragraph is gone from the accounts guide, and `tub cutting on` without its flag names no `card.select` version. No wording
on a page changed. There is no question for the PM. One follow-up is for `v1-e42-t39`.

## Which way, and why

**The groups are read again when the page is finished.** They are not carried in the pending enrolment.

* **It needs no extra call and no permission.** Finishing the page already redeems the refresh token, because it needs an access
  token to confirm the code. The answer holds a verified ID token with the account's groups, and the app threw them away. The
  five-minute check reads the groups from the same kind of answer. A test counts the requests: finishing the page still makes one.
* **It is fresher.** Carried from the sign-in, the right could be 15 minutes old at the end of the page and last 5 more, so
  about 20 minutes after it was taken back.
* **The cookie doesn't change.** So the deployed build and this one can each read the other's cookies, also after a rollback.

## How long a right that was taken back can last

| Taken back | What happens |
|---|---|
| While the page is open, before the code is sent | The session never has the right |
| During the moment the code is being confirmed | Gone at the first request five minutes after the page was finished |
| After the page is finished | The same: five minutes after it was finished, at the latest |

As today, a cut that is already running finishes. The next check is still five minutes after the page is finished. A right
that is *given* while the page is open is there at the end of it too.

## What else the ordinary sign-in sets

I compared the two field by field. `card_cutting` was the only field left out. Two others are set, but as they were at the
sign-in, up to 15 minutes earlier:

* **The role.** A role taken away or changed while the page is open is noticed at the first check, five minutes after the page.
* **`email_second_factor`.** The same. It changes only what the account page says.

This is not the same kind of gap: both are there, and both are corrected by the check as today. So I left them. An account that
was disabled, reset or removed while the page is open gets no session at all, as before.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-new-debater-sees-cut-a-card-at-once` | Done | Its selection passes: 481 tests, run as two parallel parts, one for each path (346 and 135) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: *Cut a card* opens with the next request | PASS | `test_an_enrolment_ends_with_the_web_cuts_the_account_has_then[given]`: a real sign-in, the page, the code, then `/cut` answers 200 and the menu has its link. Failed first with 404 |
| ac2: no more than today without the right, or with it taken back | PASS | The same test: `[never-given]` and `[taken-back-on-the-page]` find no page and no link. `test_web_cuts_taken_away_after_an_enrolment_are_gone_five_minutes_after_it`: still there at 4:59, gone at 5:00. The table above says what happens while the page is open |
| ac3: an older cookie is read and gives no right; a changed one is refused | PASS | `test_an_enrolment_cookie_opens_the_page_and_gives_no_web_cuts_by_itself`: the older cookie's fields written out by hand open the page and give no right. The same cookie with `card_cutting: true` added gives none either. One changed character sends the browser to the sign-in |
| ac4: the paragraph is gone from the guide | PASS | `docs/guides/evidence-search-accounts.md`; the link and command-block checks pass |
| ac5: `tub cutting on` without its flag | PASS | `test_cutting_is_not_turned_on_until_the_coach_says_the_worker_was_checked`, for dev and prod: it asks for the check to end in OK, names no `card.select`, and changes nothing. Failed first |

The refusal now says: "In prod, or before any student has cutting, that check must also end in OK." "That check" is the runbook's
section, which the refusal names in its first lines.

## What was run

* **Red first:** 5 failed, each on its own assertion: 3 of the 7 new cases, and `tub cutting on` for dev and prod. The other 4
  new cases hold what must not change, so the breaks below are their proof.
* **6 deliberate breaks,** in a throwaway clone, all caught: the right left out; the right for everyone; a second refresh; the next
  check later than five minutes after the page; the check counted from the sign-in; a cookie that needs a new field to open.
* **The affected set,** `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`: 5,048 passed in 280 s, and 92 slow ones in
  91 s.
* **Whole-repo checks:** `ruff check`, `ruff format --check`, `pyright` (0 errors), `lint-imports` (24 kept),
  `check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` and
  `validate_specs.py` all pass.
* **Left to the pull request's CI, which must be green before the merge:** `tests/smoke` and
  `packages/debate_cli/tests/bucket_mode`, 8 files with 127 tests. I changed no file in either.
* Not done: a deploy, a sign-in on dev, or any live call.

## Files changed

* `debate_core`: `tub/account_page.py` returns the groups when it confirms the code, and `tub/sign_in.py` needs them to make the session.
* `debate_api`: `routes.py` passes one to the other. `cookies.py`, `access.py` and `state.py` did not change.
* `debate_cli`: the refusal's sentence in `commands/tub_cutting.py`.
* `docs/guides/evidence-search-accounts.md`: the paragraph removed.
* Tests: `test_cut_job_routes.py` and `test_tub_cutting.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 3 functions, 7 cases | 0; the assertion on the old sentence was replaced | 0.7 |

## Deviations from the spec

`v1-e42-t23`, the prerequisite, is still `InProgress`. Its code is on `dev`, and what is open is the operator's (its ac6 and ac7).
This task needs neither, and the PM asked for it to be built now.

## Decisions and assumptions

* **How I read ac3.** The cookie gives no right by itself, as the spec's description says. A debater who has an older cookie *and* is
  in the group does get the right, because it comes from the group.
* `finish_enrolment` cannot be called without the groups, so this gap cannot come back unnoticed.
* If AWS cannot answer when the code is sent, the page fails as it did before. Nothing new can fail.

## Operator follow-ups

* **Dev:** the next tub deploy, in the runbook's usual way, with nothing extra. Then a made-up student who meets the
  authenticator page should see *Cut a card* without signing out.
* **Prod:** the promotion that carries the first group's build, as the spec says.

## Follow-up work

**`v1-e42-t39`, one sentence of its spec.** It has the journey's script say to finish the authenticator page, "sign out and in again",
and run once more. Once this is deployed, signing out and in is not needed for cutting. **I recommend** dropping those words when the
PM next edits that spec. They do no harm if they stay.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete at 4556901. The PM read the whole change. The right to cut comes only from the groups in the
verified answer that finishing the page already asks for. The pending enrolment and its cookie never hold it, and the next
check stays five minutes after the page. On the branch, which holds today's dev (7f46909), 4,502 tests of the tub, the
accounts, web cutting, the documents and the specs pass, and ruff is clean. The PM planted six faults, and the tests catch
all six. The branch also joins v1-e43-t12's with no clash, so the two merge in either order.

Rulings:
1. **Reading the groups again, not carrying them:** right. It is fresher and needs no new permission.
2. **The role and `email_second_factor` as they were at sign-in:** left as they are. The five-minute check corrects both.
3. **v1-e42-t23 still in progress:** no obstacle. Its code is on dev, and only the operator's steps are open.
4. **v1-e42-t39's words "sign out and in again":** they go at the next PM batch.
