# Session report: v1-e42-t05-web-cutting-smoke-and-dev-journey

| | |
|---|---|
| Task | `v1-e42-t05-web-cutting-smoke-and-dev-journey` — Smoke checks and an operator-run dev journey for web cutting |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t05-web-cutting-smoke-and-dev-journey.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t05-web-cutting-smoke-and-dev-journey.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t05-web-cutting-smoke-and-dev-journey` |
| Session status | PARTIAL: everything a session can do is done. The journey is the operator's |

## Summary

validate-dev now checks, with no account, that *Cut a card* and a cut job give nothing without a session (ac1). The journey
on dev is ready to run and has **not** been run, so ac2 and ac3 are NOT RUN and the task stays `InProgress`. The journey is
`scripts/web_cut_dev_journey.py`, with ten runbook steps and an empty record beside ADR-0021's $0.10. It can't run until
`v1-e42-t22`, `v1-e42-t23` and `v1-e41-t45` are deployed in dev.

**Look at first:** ac3 asks how many articles were refused to the worker's AWS address, and **nothing records that number
today**. Question 1 asks for a small task before the journey runs.

The checks showed no fault in `debate_api`, `debate_core` or the cut worker, and none of the three was changed. This session
made no request to dev, no sign-in, no deploy and no model call.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `web-cutting-smoke-and-dev-journey` | Built, not complete | The checks and the journey are built. The run itself is the operator's |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: validate-dev runs the account-free checks, by the workflow's own test | PASS | `pytest tests/scripts/test_validate_dev_workflow.py` → 32 passed: the cloud job's own command collects 5 checks, 2 of them the new ones. `pytest packages/debate_api/tests/test_cloud_smoke_checks.py` → 29 passed: each check passes on the app and catches each planted fault. Against dev, run by the operator on 2026-12-28: `5 passed in 2.64s` (operator step A) |
| ac2: the dev journey has run | NOT RUN | The operator's. It waits for `v1-e42-t22` and `v1-e42-t23` in dev |
| ac3: the cost per job and the articles refused to the worker's address, beside the estimate | NOT RUN | The operator's. The cost can be recorded. The number refused can't be read today (question 1) |
| Node: smoke checks collect | PASS | `uv run pytest tests/smoke --collect-only -q` → 234 of 248 collected, 14 deselected |

**Shown failing first.**

| What | With nothing checked | With the check |
|---|---|---|
| The checks without an account | 11 failed, 18 passed: ten planted faults and the test of what is sent | 29 passed |
| `/cut` taken out of the pages sent to sign-in | 2 failed, 27 passed | 29 passed |
| The journey, with every step passing whatever it saw | 21 failed, 1 passed. The one that passes is the good run | 22 passed |
| `record`, giving no table, taking two students, quoting the browser's error | 5 failed, 6 passed | 11 passed |

Of the 6 that passed in the last row, five refuse input that is not one journey's and one holds the cost line. They were
not shown failing.

**Other checks.** `ruff format --check` and `ruff check` clean, `pyright` on the whole project 0 errors, `lint-imports` 24
kept, `check_thin_handlers.py` OK, `validate_specs.py` OK, `check_links.py`, `docs_index.py --check-descriptions` and
`check_command_blocks.py --base origin/dev` OK. The affected set: 130 of 968 test files, 4,042 passed in 246 s and 43 slow ones
passed in 63 s.

**Left to the pull request's CI:** `tests/smoke`, which holds no pull request check of this task (the cloud checks are live
and run only in validate-dev), and `packages/debate_cli/tests/bucket_mode`.

## What the checks send, and what they can't tell

17 `GET` and 3 `POST` requests, with no cookie. Each `POST` carries `x-amz-content-sha256`, and in the test a stand-in for
CloudFront answers 403 without the right one. The form sent has an empty sentence and an empty link. A made-up job id and a
badly formed one get the same answer.

- **Dev's build has the routes.** Its last recorded deploys are `52d162c9` (2026-12-26) and `v1-e39-t41`'s of 2026-12-27.
  `git show 52d162c9:` has every `/cut` route, the 401 and its words, and the 302.
- **They don't show that a route exists.** Without a session the site answers a path it has and one it hasn't alike, on
  purpose. They show that nothing is given out.

## The journey

**The most it can cost is $1.50** in model calls. In dev a cut starts only while its whole $0.75 still fits in the
account's $1.50 a day (`WEB_CUT_CAPS["dev"]`, `RESERVED_MICROUSD`). A joined card that is given back leaves its dollars
spent, so it doesn't move that line. Three cuts cost about $0.21 to $0.30. No limit was changed. A run on another day or
with another account has its own $1.50, under the team's $2.00 a day.

| Number | Read from |
|---|---|
| Cost, outcome code | The `cut-finished` audit record |
| Time | `cut-finished` less `cut-requested`, whole seconds, waiting included |
| Articles tried | The worker's `reading-article` log lines |
| Refused to the worker's address | **Can't be read today.** The record gives the articles with no text to cut, which is the most it can be |
| card.select version | The deployed worker's commit, by `cut_worker_commit dev` in the cut worker's runbook |

**To check again when each task merges.** Neither is on dev, so its steps are written from its spec and tested on a
stand-in written from the same spec. Each has its own section in the script.

| When this merges | Check again |
|---|---|
| `v1-e42-t22` | The three sentences in the script are the page's, letter for letter. The refused copy and the refused file say the first of them. Neither *Copy card* nor *Download* is on a student's joined card. Then take its part out of `PlannedTub` in the browser test, so that the test runs on the real page |
| `v1-e42-t23` | The button, question, message and mark are the pages'. The coach's page of a cut shows its sentence, tag and card text inside `main`, since the script knows the cut by those. *What debaters cut* is under **Coach**. A removed cut's page answers 404. Then take its part out of `PlannedTub` |
| Both | The runbook's step 6 list against what the script prints, and the script's test against the merged pages |

## Files changed

- `tests/smoke/cloud`, `tests/smoke/README.md`: the two new checks, and `/cut` among the pages sent to sign-in.
- `.github/workflows/validate-dev.yml`: comment lines only.
- `scripts/web_cut_dev_journey.py`: the journey and its record. `scripts/tub_dev_journey.py`: its copy, clipboard and
  download steps are functions now, so that both journeys use them. It does the same as before.
- `docs/runbooks/evidence-search.md`: the ten steps, and the smoke checks' new count. `docs/data/web-cutting-dev-journey.md`:
  the empty record. `docs/data/evidence-search-pilot.md`: `5 passed` in place of `3 passed`.
- `packages/debate_api/tests`, `tests/scripts`: the tests. `OpenCutting` and `InProcess` take a few choices, with today's
  values when none is given.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 46: 11 planted faults for the checks, 22 of the journey in Chromium, 11 of `record`, 2 live checks in validate-dev | 1, replaced: the one that counted eight `GET` requests | About 44 in the slow tier, one process, and under 3 elsewhere. The two live checks add 12 requests to validate-dev's cloud job |

More than 25, because each is one way that dev could be wrong about who may read, save or pay for a cut, and the journey is
run once, by hand, for money. The 22 are marked `slow`.

## Deviations from the spec

- **The spec doesn't name `packages/debate_api/tests`** among the task's packages, and the brief does. The tests of the
  checks and of the journey are there, beside the ones they follow. No code of `debate_api` changed.

## Decisions and assumptions

- **A second script, and not more of the first.** `tub_dev_journey.py` has one window and a seed of its own. This one has two
  windows and a record.
- **The operator types every sentence and link in the window.** So none is in a command, the shell's history or the
  repository.
- **The operator opens the student's cut on the coach's page by hand,** because `v1-e42-t23`'s spec gives no address. The
  script then checks the page.
- **What a page says is never printed.** A step that fails says which known message it was, and a browser error is named by
  its type.
- **The refusals are checked at the server too.** A form loaded before the limit is sent after it, and again after the switch
  is off, with a made-up sentence. If the site wrongly took it, that would be one more cut, inside the same $1.50.
- **A run with no joined card counts as complete,** and says that it saw none (question 2).

## Operator follow-ups

**A. Before the merge: the new checks against dev. Done on 2026-12-28: `5 passed in 2.64s`.** So the 401 comes through
CloudFront as the app gives it. The command, read-only, was:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e42-t05-web-cutting-smoke-and-dev-journey
uv run pytest tests/smoke/cloud -m "live and dev" -n 0 -p no:randomly
```

**B. The merge is `--partial`,** because ac2 and ac3 are open.

**C. The journey, later.** When `v1-e42-t22`, `v1-e42-t23` and `v1-e41-t45` are deployed in dev, what the table above names
has been checked again, and the PM has said that cutting may be on. Not on a Wednesday, and about 45 minutes. The ten steps,
each with its block and what a good run prints, are in
[the runbook](../runbooks/evidence-search.md#the-web-cutting-journey-on-dev-v1-e42-t05).

## Follow-up work

**Questions for the PM**

1. **How should the number of articles refused to the worker's address be recorded?** ac3 asks for it, and the worker keeps
   no reason for an article that gave no text. **Recommendation:** a small task before the journey. The worker would log one
   line for each article it couldn't read, with the job's id, the access status as a code and the HTTP status, and never a
   host, a link or a title. `record` then gets a real number in its last column. It could ship in the same deploy as
   `v1-e42-t22` and `v1-e42-t23`. The other way is to accept "at most N" and change ac3's words.
2. **If no card is joined in the run, is the run enough?** About one in five is, so three cuts have none about half the
   time. **Recommendation:** yes. `v1-e42-t22`'s own tests cover the refusal, and more cuts to find one would cost money for
   little. The record says whether one was seen.
3. **Who changes the script when `v1-e42-t22` and `v1-e42-t23` merge?** **Recommendation:** one short follow-up in this task
   after `v1-e42-t23` merges and before the deploy. It would do the table above, and nothing else.
4. **Does the journey wait for `v1-e42-t25`?** Its spec reached dev after this work was planned. It gives the day's count
   back for a cut that ends at its spending limit. **Recommendation:** no. The operator uses articles of ordinary length, and
   `v1-e42-t25` has tests of its own. If it is in the deployed build all the same, the follow-up of question 3 also changes
   the script's words on which cuts are given back. The most the run can cost stays $1.50, because no money is given back.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, partial, at c8a500f. `ac1` passes. `ac2` and `ac3` are the operator's journey, after the one dev deploy.

Checked by the PM, joined with dev on 2026-12-28, v1-e42-t22 included:

* The affected tests the PM ran pass (2,630), except 24 that fail in the PM's container on dev too. The 26 slow browser tests of both journeys pass. The rest is CI's, which must be green.
* **One clash with dev, in `packages/debate_api/tests/test_cut_job_routes.py`.** This task and v1-e42-t22 each gave the same test helper a new parameter. Both stay. The tests above ran with it settled so, and the pull request's block settles it the same way.

**The four questions, ruled:**

1. **The articles refused to the worker's address: (a), the log line.** One line for each article the worker could not read: the job's id, the access status as a code and the HTTP status, and never a host, link, title or need. `ac3` asks for a number, and "at most N" is not one. No new task: this task's own follow-up session adds the line and has the journey's `record` command read it. A PM batch widens this task's packages to the worker first.
2. **A run with no joined card is enough.** Yes. v1-e42-t22's tests cover the refusal. The record says whether one was seen.
3. **The script against the real pages: yes, one follow-up in this task**, after v1-e42-t23 and v1-e42-t26 merge and before the dev deploy. It covers v1-e42-t22, v1-e42-t23 and v1-e42-t26, adds v1-e42-t26 to the runbook's list of what must be deployed, and holds the log line of question 1.
4. **The journey does not wait for v1-e42-t25.** If that task is in the deployed build anyway, the follow-up also updates which cuts the script says are given back.

Cutting stays off in dev until the coach says that it may be on for the journey. The journey is not run on a Wednesday.
