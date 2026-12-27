# Session report: v1-e39-t41-a-first-sign-in-is-not-cut-off-at-five-minutes

| | |
|---|---|
| Task | `v1-e39-t41-a-first-sign-in-is-not-cut-off-at-five-minutes` — A first sign-in to the tub is not cut off at five minutes, and a stopped one says how to go on |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t41-a-first-sign-in-is-not-cut-off-at-five-minutes.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t41-a-first-sign-in-is-not-cut-off-at-five-minutes.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t41-a-first-sign-in-is-not-cut-off-at-five-minutes` |
| Session status | PARTIAL: built and tested; the real sign-in on dev (ac4) is the operator's |

## Summary

The tub now gives a sign-in fifteen minutes instead of five, the same as its own authenticator page.
"Sign-in did not finish" says that nothing is lost and to try again, and it and "You are signed out" link to
the team website. The guide tells a student to install the authenticator app before opening the link, and
gives each step's time.

The task stays `InProgress`. ac4 needs one real, slow sign-in on dev, and
[the steps are below](#the-operators-steps-ac4).

**For the PM first:** AWS still gives the spec's 3 and 8 minutes, but another AWS page says that managed
login cancels a sign-in not finished in **five minutes**. So fifteen minutes on our side may not be enough,
and only the operator's check can tell.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-first-sign-in-is-not-cut-off` | Built, not closed | Its tests pass. Amazon's limits are written down from its documentation and not measured |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: accepted at fourteen minutes, refused after fifteen as too slow with the cookie cleared | PASS | Two tests in `test_auth_callback.py`. Before the change, the fourteen-minute one failed with `400 == 303`. The fifteen-minute refusal passed before too, since five minutes refused it as well. The edges, 14:59 and 15:00, are in `test_tub_rules.py`, which also failed first |
| ac2: the other checks and lifetimes unchanged | PASS | `pytest packages/debate_core/tests/application/tub packages/debate_api/tests -k "sign_in or auth or session"` → `727 passed`. Only the sign-in limit's own expectations were edited: one test replaced, one renamed with its two times changed |
| ac3: both pages link to the team website, and the first says to try again | PASS | `test_the_two_signed_out_pages_lead_back`, failed first on "Nothing is lost". No accessibility check was edited; `test_tub_look_in_chromium.py` → `10 passed`. Those checks do not open these two pages, so I ran the same check on both once, at its three screen sizes, in a throwaway file: `3 passed`, no serious axe finding |
| ac4: one real first sign-in in dev, slower than five minutes | NOT RUN | Needs the operator's AWS sign-in, a deploy and a phone: [the steps](#the-operators-steps-ac4) |
| ac5: the ADR and the guide give the limits found, and the guide says to install the app first | NOT RUN | Done, except for the measured limits: both files give the tub's new limit and AWS's documented ones, and the guide says to install the app first. What dev does comes from ac4 |
| Node: First sign-in time checks pass | PASS | The spec's command, run in six parts because whole it passed 115 seconds on a busy machine: 727 (the tub and the API), then 11, 18, 6, 248 and 223 passed, none failed |

## Every changed sentence a student will see

For the coach's approval.

**"Sign-in did not finish".** The reasons above these lines are unchanged.

| Before | Now |
|---|---|
| Start again. If it keeps happening, tell your coach. | Nothing is lost. Try again. If it keeps happening, tell your coach. |
| (none) | Or go to the team website. |

**"You are signed out".**

| Before | Now |
|---|---|
| (none) | Or go to the team website. |

**The guide, "Your first sign-in".** All of it is new.

> **Install the authenticator app before you open the link.** The sign-in is timed, and installing an app can
> take longer than a step allows (how long each step has).
>
> **How long each step has**
>
> | Step | Time |
> |---|---|
> | All of it, from opening the link to being signed in | 15 minutes |
> | Choosing your own password (step 3) | 8 minutes |
> | Two-step sign-in (step 4) | 3 minutes |
> | The search's own *Set up your authenticator app* page, if you see it | 15 minutes |
>
> The times for steps 3 and 4 are from the documentation of Amazon, which runs the sign-in page. Amazon also
> says that it may stop a sign-in that takes more than five minutes in all. So have your phone in your hand,
> and do the steps without a break.
>
> If a page says that the time ran out, nothing is lost. Open <https://tub.wfbdebate.com/> and start again. If
> you had already chosen your own password, use that one. If it is not accepted, use the temporary password.
> If neither works, ask the coach for a reset.

**The guide, "When something goes wrong", the row for *Sign-in did not finish*.**

| | Before | Now |
|---|---|---|
| What it means | The sign-in took more than five minutes, or was started in another tab | Most often, the sign-in took more than fifteen minutes, or was started in another tab or browser. The page gives the reason |
| What to do | Choose *Start again* | Choose *Try again*. Nothing is lost |

**The guide, for the coach, "Adding a student".** New:

> **Have the student install an authenticator app before they open the link.** The first sign-in is timed (how
> long each step has). A student who runs out of time opens the link and starts again with the same account.
> Run `reset` only if neither password is accepted.

## Amazon's own limits, read again on 2026-12-27

From AWS's documentation. **None of this is tested.**

| Limit | What the page says | The same as the spec? |
|---|---|---|
| Multi-factor authentication | 3 minutes ([Things to know about authentication](https://docs.aws.amazon.com/cognito/latest/developerguide/authentication-flow-things-to-know.html), "Authentication session flow duration") | Yes |
| The forced password change at a first sign-in | 8 minutes, on the same page | Yes |
| The app client's "Authentication flow session duration" | It applies to the user pools API, not to managed login's two times | Yes |
| A sign-in as a whole | Cancelled if not complete within five minutes; the page shows "Something went wrong" ([User pool managed login](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-managed-login.html)) | **Not in the spec** |

- **The two pages do not agree**, and neither mentions the other. The five minutes is where ADR-0019's figure
  came from.
- **Neither page says how long setting up an authenticator may take.** The 3 minutes is for "multi-factor
  authentication", which may or may not include it. That is the step a new student is slowest at.

## Files changed

- **`debate_core/application/tub`**: the limit in `sessions.py`, and the words that state it in `sign_in.py`.
- **`debate_api`**: the two templates, and one line of `cookies.py`'s description. No style, script or image.
- **Tests**: `test_auth_callback.py`, `test_auth_pages_and_script.py`, `test_tub_rules.py`.
- **`docs/adr/0019-…`**: the dated line in the table, and Amazon's documented limits under it.
- **`docs/guides/evidence-search-accounts.md`**: the parts quoted above.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 3: accepted at fourteen minutes, refused after fifteen, the two pages lead back | 1: refused after five minutes | Under 1 |

## Checks run

| Check | Result |
|---|---|
| The three changed test files | `129 passed` |
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at 600 seconds**, with 5,535 of 7,865 fast tests run and one failure it had not named. See below |
| `ruff format --check .`, `ruff check .` | Clean |
| `pyright packages/debate_api packages/debate_core` | `0 errors` |
| `lint-imports` | `24 kept, 0 broken` |
| `check_links.py`, `check_command_blocks.py` | OK |
| `validate_specs.py` | OK, with the phase left at `InProgress` |

**The affected set, finished in parts.** Other work had the machine at a load of about 50 to 80. I ran all 265
chosen files again in smaller groups, and every fast test passed. The slow tests the set reaches passed too: 55,
without the 17 left to validate-dev. **I could not name the one failure.** It did not come back, so I read it as the
machine's load, but that is not proved. The pull request's CI runs the same files.

Four tests in `test_affected_tests.py` failed in one of those groups because of a logging plugin I had added to the
run. Without it the file passes (170).

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. It must be green
before the merge.

## Deviations from the spec

The spec says that ADR-0019's five minutes agrees with neither of Amazon's figures. It agrees with a third
one, on the managed login page. The ADR and the guide therefore give all three.

## Decisions and assumptions

- **Both links go to `https://wfbdebate.com/` everywhere**, as the spec says. On dev, the menu's "Team website"
  link goes to `https://dev.wfbdebate.com/` instead, so the two differ there. In prod they are the same.
- **An account with no role also reads "Nothing is lost. Try again."**, under "Your account is not set up for
  the search yet. Ask your coach." One wording serves every reason, as before.
- **The guide does not promise which password works after a stopped sign-in.** It says to try the new one, then
  the temporary one. The operator's check settles it if Amazon stops the sign-in.

## Operator follow-ups

### The operator's steps (ac4)

About 20 minutes, **not on a Wednesday**. Use one terminal window throughout, and paste one block at a time. You
need Docker running, and a phone with an authenticator app already on it.

**When:** I recommend after the PM's review and before the pull request, so that the guide's correction goes in
the same one. The deploy is from this worktree, which is `dev` plus this task. If it has merged first, use an
up-to-date checkout of `dev` for the first line of steps 1 and 2.

**Send back** what step 5 asks for, and the last line of steps 2, 3 and 7. Do not send the account's name, a
password, a code, the QR code or an address.

**This deploy also brings dev the new look (`v1-e39-t40`) and newer card prompts than its cut worker has.** So
leave cutting off in dev until the worker is deployed too
([the runbook](../runbooks/evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront)).

#### Step 1: sign in to AWS, and check that cutting is off

About 2 minutes. Changes nothing in AWS.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e39-t41-a-first-sign-in-is-not-cut-off-at-five-minutes
uv sync --all-packages
aws sso login --sso-session debate
docker info --format '{{.ServerVersion}}'
uv run debate-research tub cutting status --env dev
```

Success looks like a Docker version number, then `Cutting is off in dev.` If it is on, stop and tell the PM.

#### Step 2: deploy dev's tub

About 4 minutes.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e39-t41-a-first-sign-in-is-not-cut-off-at-five-minutes
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; elif env | grep -qE '^(DEBATE_|TUB_DEPLOY_PROFILE=)'; then echo "STOP: a DEBATE_ or deploy override is set in this window"; else scripts/tub_deploy.sh dev; fi
```

Success looks like `{"status":"ok"}`, then `Deployed <commit> to dev: https://tub.dev.wfbdebate.com/` and the
function's digest.

#### Step 3: check that dev has the new limit

A few seconds.

```bash
curl -sS -o /dev/null -D - https://tub.dev.wfbdebate.com/ | grep -i 'tub_signin' | grep -oi 'max-age=[0-9]*'
```

Success looks like `Max-Age=900`, which is fifteen minutes. `Max-Age=300` is the old tub: stop.

#### Step 4: make one made-up account

About 1 minute. The name is random letters and digits.

```bash
export TUB_USER_POOL_ID="$(aws cognito-idp list-user-pools --max-results 20 --profile debate-admin --region us-east-1 --query "UserPools[?Name=='debate-dev-tub'].Id" --output text)"
export CHECK_USERNAME="$(openssl rand -hex 4)"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; elif [ -z "$TUB_USER_POOL_ID" ]; then echo "STOP: dev's user pool was not found"; else uv run debate-research tub users add "$CHECK_USERNAME" --role student --env dev; fi
```

Success looks like `Created <the name> (student).` and a temporary password, shown once. Keep both on paper until
step 7.

#### Step 5: sign in slowly

About 8 minutes, in a new Incognito window in Chrome, with a stopwatch.

1. Start the stopwatch as you open `https://tub.dev.wfbdebate.com/`.
2. Enter the name and the temporary password.
3. On the page that asks for a new password, wait until the stopwatch says **2:00**. Then set one of at least 12
   characters.
4. When the two-step sign-in page appears, write down the time. Choose the **authenticator app**, and scan the QR
   code.
5. **Wait 4 minutes from the time you wrote down**, then enter the newest code. The stopwatch will be past 6:00.
6. Write down what the page says, word for word, and the time.
7. If the tub shows its own *Set up your authenticator app* page, write that down too. Finish it without waiting.

Success looks like the search page, with *Signed in as* at the top. A page that says the sign-in stopped is also a
result, not a mistake.

**If it stopped,** open `https://tub.dev.wfbdebate.com/` again and sign in without waiting. Write down which
password worked, the new one or the temporary one, and whether it asked you to set up the app again.

**If you are signed in,** choose *Sign out*. The page should say *You are signed out*, and its "team website" link
should open the team's site.

| Write down | |
|---|---|
| Time on the new-password page, and what happened | |
| Time on the two-step page, and what happened | |
| Time in all | |
| The exact words of any page that stopped you | |
| If it stopped: which password worked the second time, and whether the app was set up again | |

#### Step 6: check that the account to remove is there

A few seconds. Changes nothing.

```bash
uv run debate-research tub users list --env dev | grep -c "$CHECK_USERNAME"
```

Success looks like `1`. At anything else, do not go on to step 7. If the window was closed, set `CHECK_USERNAME`
again from your paper, and paste step 4's first line again.

#### Step 7: remove the account

About 1 minute.

```bash
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; elif [ -z "$CHECK_USERNAME" ]; then echo "STOP: no account name is set in this window"; else uv run debate-research tub users remove "$CHECK_USERNAME" --env dev; fi
```

Success looks like `Removed <the name>. Its cuts are deleted. Any open session ends within five minutes.` Then
delete the entry in your authenticator app, and the paper. If it says that the removal is not finished, run the
command it prints.

### What changes in the guide for each result

| Result | In the guide | In ADR-0019 |
|---|---|---|
| **Amazon's page let the slow step pass** | The 3-minute row and the five-minute sentence go. In their place: a sign-in that took the measured time went through on that date, and Amazon's documentation gives less. The advice to install the app first stays, and so do the 8 minutes, which this check does not reach | "Not yet measured on dev" becomes the date and the times measured |
| **Amazon's page stopped it** | The times stay, and the text says that we saw it happen. "When something goes wrong" gains a row with the page's exact words, and "Open the link and start again". The sentence on which password to use says the one that worked | The same, with the page's words. No setting of ours changes it |
| **The tub's own "Sign-in did not finish" appeared before fifteen minutes** | Nothing yet. That is a fault in this task, and I fix it first | Nothing yet |

If it is stopped after 4 minutes on the step and 6 in all, the check cannot say which of Amazon's limits did it. The
guide's advice is the same either way.

### After that

I record the times here, make those changes, and mark ac4 and ac5. The prod tub gets the new limit with the
promotion and deploy that come before the seven accounts.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted as built, at `c6b1669`. The task is partial: ac4 is the operator's, and ac5 waits for its times.

* **The code does what the spec asks.** The sign-in limit and its cookie are fifteen minutes. No other lifetime or check changed. I planted five faults (the old limit, sixteen minutes, a longer authenticator page, and each page without its link), and the tests caught all five.
* **Joined with dev** (`e9f35470`), it merges without a conflict, and the tub's, the API's and the worker's tests pass, with the spec, document and architecture tests. 90 script tests fail and 4 stop with an error in my container, and the same number do on dev without this task: the container lacks tools they need.
* **The unnamed failure** is still unnamed, and I found no trace of it. It does not hold this up: the pull request's CI runs the same files and must be green before the merge.
* **Amazon's limits.** I found the same figures on AWS's two pages: 3 and 8 minutes on one, five minutes for the whole on the other. Only the check on dev can tell which one holds.
* **The order: the slow sign-in on dev comes before the pull request,** as the report recommends. The guide's correction then goes in the same pull request, and the task can close complete.
* **Three corrections to the operator's steps,** in the blocks the PM gives. (1) dev is merged into this branch before the deploy, so the site also gets `v1-e42-t15`'s two warnings. (2) Dev's tub already has the new look, so this deploy does not bring it. (3) Cutting need not stay off. The extra prompt files are pinned nowhere, and the pinned versions, the routes and the card types are the same as in the worker's build (`52d162c9`). Until that worker is deployed again, only the warning about every word underlined is missing.
* **If Amazon stops the slow sign-in,** no setting of ours changes it, and the limit stays at fifteen minutes. The guide then tells the student to open the link and start again with the authenticator app ready.
* **Next:** the session records the times, corrects the guide and the ADR, and adds a new PM review section below this one.

## The slow sign-in on dev, 2026-12-27

Added after the PM's review above. Everything before this heading is as it was, so its `PARTIAL` status, its
`NOT RUN` rows and two of its statements about the deploy are out of date. This part replaces them.

## Summary

**Amazon's page stopped the slow sign-in.** The code was entered about four minutes after the temporary
password, and the page said "Session expired. Login again." Our own fifteen minutes was never reached. No
setting of ours changes Amazon's limit, so the guide now carries the remedy: install the app first, and if the
time runs out, start again from a new window.

The account was not harmed. The new password worked from a new Incognito window, with no reset.

The coach approved the sentences listed above on 2026-12-27. The guide has [new ones](#new-sentences-in-the-guide)
since then. All five criteria pass, so the Goal is `Succeeded`. For ac4 that is a reading, given in its row.

## What each page did

From the operator, on dev, with one made-up account. The times are to the minute, not from a stopwatch.

| Step | Time | What happened |
|---|---|---|
| The deploy, and the new limit | | The deploy printed ok, and the sign-in cookie's `Max-Age` was 900 |
| Temporary password entered | 4:59 PM | Accepted |
| New password set | 4:59 PM | Accepted. Set right away, so this page was **not** tested slowly |
| Code entered on Amazon's two-step page | 5:03 PM | Refused: "Session expired. Login again." |
| The first tries after that | Not recorded | Neither the new password nor the temporary one signed in |
| A new Incognito window | Not recorded | The new password worked. The tub's own *Set up your authenticator app* page came next |
| A code from the first entry in the app | Not recorded | Refused |
| The new QR code scanned, and its code entered | Not recorded | Accepted, and the search opened |
| Sign out | Not recorded | "You are signed out", and its link opened the team website |
| The account | | Removed |

**What this shows, and what it does not:**

- **The two-step page does not wait four minutes.** The code came more than three minutes after the new password
  was set, which fits AWS's 3 minutes.
- **It is not proved that the 3 minutes did it.** When the sign-in page was opened was not recorded, so AWS's five
  minutes for the whole is not ruled out. The page's words are not the "Something went wrong" AWS gives for that one.
- **The 8 minutes for the password change is not tested.** The guide gives it as Amazon's figure.
- **Refusing the first entry's code is expected.** The tub's page makes a new key each time it opens.

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: accepted at fourteen minutes, refused after fifteen as too slow with the cookie cleared | PASS | As above, and again on this branch with dev merged: the three changed test files, in a run of `144 passed` |
| ac2: the other checks and lifetimes unchanged | PASS | As above. This part changes no code |
| ac3: both pages link to the team website, and the first says to try again | PASS | As above. On dev, the link on "You are signed out" opened the team website |
| ac4: one real first sign-in in dev, slower than five minutes, recorded with what each page said | PASS, by the reading here | The table above. The sign-in was **stopped at about four minutes**, so it is not shown to have passed five. I count it because Amazon ended it, and the steps the PM accepted name that as a result. The password page's time was not measured. If the PM reads ac4 more strictly, the phase goes back to `InProgress` |
| ac5: the ADR and the guide give the limits found, and the guide says to install the app first | PASS | ADR-0019's *Lifetimes* and the guide's "How long each step has" and "If the time runs out" |
| Node: First sign-in time checks pass | PASS | As above. No code has changed since, apart from the merge of dev |

## New sentences in the guide

The website's pages have no new sentence. These are in the guide, and **the coach has not seen them.**

**"How long each step has".** Added in the paragraph under the table:

> **It does stop a slow one.** When we tried it on 27 December 2026, the code from the app was entered about four
> minutes after the temporary password, and the page said *Session expired. Login again.*

**"If the time runs out".** A new part. It replaces the paragraph that began "If a page says that the time ran out":

> Nothing is lost, and your account still works.
>
> 1. Close the window, and open <https://tub.wfbdebate.com/> in a new one.
> 2. Sign in with the password you chose at step 3. If you had not chosen one yet, use the temporary password.
> 3. If a page asks you to set up the authenticator app again, delete the first entry for the search from your app.
>    Then scan the new QR code and enter the code it gives. Codes from the first entry no longer work.
>
> Ask the coach for a reset only if neither password works from a new window.

**"When something goes wrong".** A new row:

| What you see | What it means | What to do |
|---|---|---|
| *Session expired. Login again.* | Amazon's sign-in page ran out of time | Nothing is lost. Close the window, open the link in a new one and start again (which password, and the app) |

**For the coach, "Adding a student".** Its last two sentences now read:

> A student who runs out of time goes on with the same account, from a new window (what they do). Run `reset` only if
> neither password works from a new window.

## Two corrections to the report above

Both are in the PM's review too.

- **Dev's tub already had the new look** (`v1-e39-t40`), so this deploy did not bring it.
- **Cutting need not stay off in dev because of this deploy.** No pinned prompt, route or card type that the web
  worker uses differs from its build (`52d162c9`). The one new pin since then, `card_mark_again_version` in
  `config/profiles/dev.toml`, is for the `cut` command on the coach's Mac, and the worker refuses that setting.

## Files changed in this part

- **`docs/guides/evidence-search-accounts.md`** and **`docs/adr/0019-…`**: the result above.
- **The task's spec**: the Goal's phase only.

No code, page or test changed, so no test was added or removed.

## Checks run in this part

| Check | Result |
|---|---|
| The three sign-in test files, with `test_tub_cutting.py`, which reads the guide | `144 passed` |
| `tests/docs`, `tests/specs`, `test_check_command_blocks.py`, `test_validate_specs_epic_graphs.py` | `501 passed` |
| `validate_specs.py`, with the phase at `Succeeded` | OK |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | OK |
| `ruff format --check .`, `ruff check .` | Clean |

I did not run the affected set again. This part changes only documents and the spec's phase, and the PM tested this
branch joined with dev. The pull request's CI runs the whole selection, with `tests/smoke` and `bucket_mode`, and must
be green before the merge.

## Deviations from the spec

ac4's reading, in its row above. No spec text was changed.

## For the PM

- **What worked was a new Incognito window.** The guide says "a new window", as you asked. An ordinary Chrome window
  keeps its cookies when it is closed, and that was not tried. It may be why the first tries failed.
- **Amazon let the second sign-in through to the tub before the app was set up.** The operator's notes do not say
  whether Amazon asked for anything besides the password, and I have no explanation for it. The tub held: it starts
  no session for an account with no authenticator app, and sent this one to set it up first.

## Operator follow-ups

None on dev. Prod's tub gets the new limit with the promotion and deploy that come before the seven accounts.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete. Read at `2800a99`, which already holds dev `e9f35470`. All five criteria pass.

* **ac4 passes, by the PM's reading.** It asks for a sign-in slower than five minutes in all, with what each page allowed and said. Amazon ended this one at about four, so on dev a slow first sign-in could not reach five on that page. The criterion was there to find which limit comes first, and that is found: Amazon's, before ours. What stays unmeasured is said plainly in the report: the password page's 8 minutes, and which of Amazon's limits it was.
* **Nothing opens without the authenticator app.** Amazon passed the account on before its app was set up, and the tub still gave it no session. `sign_in_decision` reads the account's own factors at each sign-in, and a pending enrolment opens only the authenticator page and sign-out. I broke both checks, and the tests caught each. The tub was built for this case, so no follow-up task. Why Amazon passed it on is not explained: its page says that a browser cookie can sign a user in again for an hour whatever has changed in the factors, which may be it.
* **"A new window" is not settled.** Only a new Incognito window is known to work. An ordinary window keeps its cookies. The guide's step should send the student to Incognito when an ordinary window fails, and to the coach when Incognito is blocked. The next PM batch makes that change once the coach has approved the words. It does not hold this pull request.
* **Before the seven accounts are made:** one try on dev in an ordinary Chrome window.
* **Tests.** 1,637 passed for the tub and its sign-in, 396 for the documents and specs, and the spec and link checks are OK. The pull request's CI runs the whole selection and must be green.
* **The coach's approval of the guide's new sentences** was asked for on 2026-12-27, and comes before the merge.
