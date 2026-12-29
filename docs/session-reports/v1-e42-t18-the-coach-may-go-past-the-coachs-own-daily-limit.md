# Session report: v1-e42-t18-the-coach-may-go-past-the-coachs-own-daily-limit

| | |
|---|---|
| Task | `v1-e42-t18-the-coach-may-go-past-the-coachs-own-daily-limit` — The coach can choose to go past the coach's own daily and hourly cutting limits, and never past the site's money |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t18-the-coach-may-go-past-the-coachs-own-daily-limit.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t18-the-coach-may-go-past-the-coachs-own-daily-limit.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t18-the-coach-may-go-past-the-coachs-own-daily-limit` |
| Session status | PARTIAL |

## Summary

In dev, the coach can now choose one more web cut past the coach's own three limits: 3 cuts a day, $1.50 a day and 6 requests an hour.
It is a box to tick for that one cut. Everything else still refuses it: $0.75 a cut, one cut at a time, the switch, the checks on the
sentence and the link, and the site's day and month. In prod the value is off. A student's limits, pages and answers are unchanged.
The job, its `cut-requested` record and `tub cutting usage` say which cuts went past.

**PARTIAL, and the Goal stays InProgress, because of ac6 alone.** It is the coach's one cut in dev, after this merges and dev's tub is
deployed ([steps](#operator-follow-ups)). Every other criterion passes.

**Look first at:**

1. [Every new sentence the coach will see](#new-sentences-for-the-coach-to-approve). The coach approves them before the merge.
2. [The proof that dev's worker reads the new job](#the-nine-conditions), condition 7. Only the tub has to be deployed.
3. [Two questions for the PM](#questions-for-the-pm), neither of which holds up the merge.

## New sentences for the coach to approve

Only the coach sees these. The numbers come from the caps and the day's tally.

| # | Where | Sentence |
|---|---|---|
| 1 | In the form, at the cuts a day | "You have reached your limit of 3 cuts a day." |
| 2 | In the form, at the dollars a day | "Your $1.50 a day has no room for another cut, which may cost up to $0.75." |
| 3 | In the form, at the requests an hour | "You have reached your limit of 6 requests an hour." |
| 4 | After any of 1 to 3 | "So far today: 3 cuts counted and $0.31 spent." |
| 5 | In place of 4, when a cut today has no known cost | "So far today: 3 cuts counted and $0.91 spent, with $0.75 for each cut whose cost is not known." |
| 6 | Beside the box | "Cut one more card past my limit" |
| 7 | Under the box | "This is for one cut only. The limit on what a cut may cost and the site's money for the day and the month still hold." |
| 8 | The site's day is used up | "The site's money for cutting cards is used up for today, for everyone. No cut can start until tomorrow, yours included." |
| 9 | The site's month is used up | "The site's money for cutting cards is used up for this month, for everyone. No cut can start until next month, yours included." |

When several limits are reached, their sentences follow one another, then 4 or 5 once. A cost is rounded up to the cent. Sentences 8 and
9 replace "Ask your coach if you need a card cut." for the coach, in prod too. A student still reads the old ones. The report's command,
`tub cutting usage`, has one new column, *Past limit*.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-coach-may-go-past-the-coachs-own-limit` | Done, but for ac6 | Its command passes, run by package and in parts |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `test_the_coach_at_an_own_limit_starts_one_more_web_cut_by_choosing_it_and_only_that_one`: at the count, the dollars, the hour, and all three. Without the choice each is refused as today, and the next cut is refused again. `test_the_coach_in_dev_is_refused_at_the_limit_and_starts_one_more_web_cut_by_choosing_it` does it by the route. Failed first |
| ac2 | PASS | `test_a_web_cut_past_the_limit_is_refused_to_a_student_and_in_prod_with_nothing_counted`, the route's `..._is_answered_as_an_unknown_field_is_...`, and `..._from_an_account_not_given_cutting_finds_no_page` (404). Jobs, tallies and the hour's count are the same before and after. Shown failing by [breaking the rule](#failing-first) |
| ac3 | PASS | `test_a_cut_job_past_its_accounts_limit_is_refused_by_every_other_rule` (site's day, site's month, another running, cutting off), run on the fake and on the DynamoDB store. Shown failing by breaking the rule |
| ac4 | PASS | `test_the_cut_page_offers_the_coach_one_more_cut_only_once_a_limit_is_reached` and `test_the_cut_page_at_the_limit_is_closed_with_no_choice_and_no_dollar_to_anyone_else`. In Chromium at three sizes, `test_the_coach_refused_at_the_limit_keeps_what_was_typed_and_chooses_one_more_cut`: the typed sentence stays, the focus moves to the box, which is named and described, and axe, the edge's CSP and the page width pass before and after. All 9 tests of that file: 9 passed |
| ac5 | PASS | The contract's round trip, `test_audit_a_coachs_cut_job_past_the_limit_says_so_and_any_other_says_nothing`, and `test_tub_cutting.py`'s usage tests. A record without the mark reads as within the limit in each |
| ac6 | NOT RUN | Operator: needs this branch merged, dev's tub deployed and one real cut. [Steps](#operator-follow-ups) |
| Node: `pytest … -k cut` | PASS | Core 1,299 passed, API 469 passed, CLI 252 passed (9 of them in `bucket_mode`), each part within 115 s |

## The nine conditions

| # | Condition | Evidence |
|---|---|---|
| 1 | One value for each environment, in code | `CutCaps.coach_may_go_past_own` in `WEB_CUT_CAPS`: `True` in dev, `False` in prod. The caps test pins both. Nothing reads it from a setting, a variable or a form |
| 2 | The role is the session's | The service asks `caps.may_go_past(role)` with the signed-in session's role, before anything is read or counted. A refused choice gets the answer that an unknown form field gets today: 400, "Reload the page and try again.", at the limit or within it. A form that also says `role=coach` gets the same |
| 3 | One write, without the account's two conditions | The same transaction of six. For a job marked `past_limit`, the account-day update has no condition and still adds the count and $0.75. The site's two keep theirs. The mark on the job decides it, so no cut can go past without its record saying so. The fake and the DynamoDB store pass the same contract tests |
| 4 | The hour goes past 6 | `test_a_cut_job_asked_for_past_the_hours_six_is_counted_and_a_refused_one_is_not`, on both stores: after six, a plain request is refused and the count stays 6. With the choice it becomes 7 |
| 5 | The page | ac4 above, and `test_the_coach_is_told_plainly_that_the_sites_money_for_web_cuts_is_used_up` for the day and the month, which also checks that no choice is offered then |
| 6 | What gives a cut back | `settlement_of` is unchanged. The contract test ends a cut past the limit at its own $0.75: its count comes back and its dollars stay. A cut that never started gives back both. The *Past limit* figure does not go down, because the cut did go past |
| 7 | Recorded, and read by dev's worker | ac5 above, and [the run below](#devs-reader-on-the-new-record) |
| 8 | Two choices at once start one | `test_two_web_cuts_the_coach_chooses_past_the_limit_at_once_start_one`: two threads against the DynamoDB store, held until both have read. One starts, the other is told that a cut is running |
| 9 | ADR-0021 | A line dated 2026-12-29 in (2), (3) and (4) |

**The small test.** `test_a_cut_jobs_log_leaves_out_an_anthropic_error_type_that_is_not_shaped_as_one`, with a sentence and with a word
followed by a second line. No product code changed for it. With the shape check removed, both cases fail.

### Dev's reader on the new record

Three processes passed one table's raw items along (moto, no AWS). The middle one ran `debate_core` as it was on dev before this
branch's first change. That is the same code for `cut_jobs` as `origin/dev` at `8a9f39a`.

```text
new tub writes      record knows past_limit: True
  a fourth as an ordinary cut: account-day
  a fourth past the limit: CutCreation(refusal=None, already_there=False, running_job=None)
dev's worker        record knows past_limit: False
  read: QUEUED coach
  claimed: RUNNING
  finished: True
new tub reads       record knows past_limit: True
  job: DONE CutCost(microusd=100000) past_limit True
  an ordinary one: False
  account day: cuts=4, committed_microusd=370000, held_microusd=0, past_limit=1
```

The older reader takes the attributes it knows by name and updates the item in place, so the mark survives it. A test keeps this:
`test_a_worker_from_before_the_coachs_view_runs_a_cut_job_this_tub_wrote_and_loses_nothing` now writes a job past the limit.

### Failing first

**The first run**, with the new names in place and no rule behind them: 45 failed, 737 passed. Eight of those, in the store contract,
failed for the wrong reason: a helper of mine left the first cut running. I fixed the helper and showed them failing again below.

**Rules broken one at a time**, each in its own copy of the commit, for those eight and for the tests that were green in the first run:

| Broken rule | Tests that failed |
|---|---|
| The stores keep the account's own conditions | 9 |
| The stores also leave out the site's day and month | 4 |
| The stores also leave out the running cut and the switch | 5 |
| Any role may choose | 5 |
| Any environment may choose | 5 |
| A choice not allowed is dropped in silence | 12 |
| Every choice is marked, though no limit was reached | 1 |
| The seventh request of the hour is not counted | 2 |
| Any error text is logged | 2 |
| The audit schema lets a student's record say it | 1 |
| The closing record of a cut that never started says it too | 1 |
| A refusal by the site's money offers the choice again | 0 at first. The test did not look, and now 2 fail |
| The page's script ignores the refusal (Chromium) | 3 |

## Files changed

- **`debate_core.application`** (`cut_jobs`, the port, the audit record): the value, the rule, the coach's words, the mark and the figures.
- **`debate_core.integrations.cut_jobs`** and **`debate_core.testing`**: the two stores and their shared contract.
- **`debate_api`**: the form field, the answer to a refusal, the page and its script.
- **`debate_cli`**: `tub cutting usage` has `past_limit` in its JSON and a *Past limit* column.
- **`docs`**: ADR-0021, the accounts guide, the cut worker's runbook (ac6's steps) and the audit record's schema.
- **`packages/debate_workers/tests`**: the small test.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 50 cases: 18 new tests, and 3 more cases of two older ones | 0 | About 20, one process |

More than 25 cases and 10 seconds: they are spending limits and access control, every store rule runs on both stores, and three open
Chromium (about 9 of the seconds).

## Checks

| Command | Result |
|---|---|
| The eight changed test files, `-n 4` | 782 passed |
| `pytest -m slow` on the two browser files that show the cut pages | 9 and 17 passed |
| `scripts/affected_tests.py --run --slow` | **Stopped at its 600 seconds,** about 95% through the tests that are not slow: 13,409 passed, 1 failed. See below |
| `ruff check .`, `ruff format --check .` | Pass |
| `pyright`, whole project | 0 errors |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 kept, 0 broken; 97 handlers within 25 statements |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |

**The affected run.** It waited nine minutes for another worktree's run, then ran with the Mac at a load of 30 to 40. The one failure was
`test_author_sources.py::test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite`, which times code this branch does not
touch. Run by name it passes, in 1.0 s.

**Left to the pull request's CI:** the last 5% of the affected set, its slow tests other than the two browser files above, `tests/smoke`, and
`packages/debate_cli/tests/bucket_mode` other than its nine `cut` tests. No file in the last two changed.

## Deviations from the spec

`docs/data/tub-audit-record.schema.json` changed, and `docs/data` is not in the task's packages. The audit record's own test requires
the schema to name every field a record can hold, so condition 7 needs it.

## Decisions and assumptions

- **A cut is marked only if a limit was in fact reached.** A page left open past midnight can send the choice when there is nothing to go
  past. That is then an ordinary cut.
- **The choice from anyone else is refused, not ignored.** Dropping it would start an ordinary cut for a student within the limits.
- **The box is in the coach's form from the start,** hidden and disabled, so a refusal can show it without loading the page again.
- **The dollars shown are the account's whole committed money.** That is what the $1.50 is checked against, so it includes cuts whose
  count came back.
- **In dev the site's $2 a day leaves little room past the dollars.** The coach's $1.50 stops the next cut once more than $0.75 is
  committed that day, and the site's $2 once more than $1.25 is. In between, the choice gives one or a few more cuts at usual costs. At
  the count of 3, usually about $0.30, there is more.

## Operator follow-ups

After the merge, and **not on a Wednesday**. The steps with what each should show are in the runbook,
[The coach goes past their own limit, in dev](../runbooks/cut-worker.md#the-coach-goes-past-their-own-limit-in-dev). It costs about $0.40.

**1. Deploy dev's tub.** The worker, Terraform and the routes stay as they are. Expected runtime about 3 minutes, from an up-to-date dev
worktree. Success ends with `Deployed <sha> to dev`.

```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
scripts/tub_deploy.sh dev
```

**2. Turn cutting on.** Success is `Cutting is on in dev, for you and for the accounts you gave it to.`

```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```

**3. Cut past the limit.** Sign in to `https://tub.dev.wfbdebate.com/cut` as the coach and make three cuts, one after the other. Open the
form again: it says that the limit of 3 cuts a day is reached, with the count and the cost. Tick *Cut one more card past my limit* and
press *Cut a card*. The cut starts.

**4. Turn cutting off, and read the figures.** Success is `4` under *Cuts* and `1` under *Past limit* in the coach's row for that day.
*Cuts* is lower if a cut gave its count back.

```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
uv run debate-research tub cutting usage --env dev
```

## Questions for the PM

1. **Other sentences still tell the coach to ask the coach.** Some reasons a cut failed end with "Tell your coach", and the switch's message
   says "Your coach has turned off card cutting for now." The coach reads both. This task's words cover only the site's money, as its spec
   says. *Recommendation:* a small later task for the coach's versions, with the coach approving the words.
2. **The page does not say beforehand that the site's money is used up.** The coach, like a student today, learns it on pressing *Cut a
   card*. *Recommendation:* leave it. The answer is plain, nothing typed is lost, and saying it earlier means one more read for each page.

## Follow-up work

Question 1, if the PM agrees.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial. ac1 to ac5 hold. ac6 is the coach's one check in dev, after the tub is deployed.

* **What I read:** the service, both stores, the caps, the audit record, the form, its script and `tub cutting usage`, against the nine conditions. The choice is refused before anything is read or counted unless the session's role is coach and the environment allows it, and prod's value is off. The reservation stays one write. Only the account's own two conditions leave it, so the $0.75, one cut at a time, the switch and the site's day and month still hold. A cut is marked only when a limit was in fact reached.
* **Tests:** joined with dev at 3c17430, 3,587 related tests passed and none failed. I planted ten faults and the tests caught all ten: prod switched on, a student let past, the refusal removed, the site's day skipped, every such cut marked, the hour's request not counted, the coach told to ask the coach, the form closed at the limit, and the mark missing from the audit record and from the stored job's reading. The rest is left to the pull request's CI, which must be green before the merge.
* **The schema file** is accepted. The audit record's new field has to be in it, and it allows the field only on a coach's `cut-requested`.
* **The nine sentences** are true to the code, and I would change none. The coach approves them before the merge.

**Answers.** 1. Yes: a small later task (P3) gives the coach wording of their own for the other messages that say "Tell your coach" or "Your coach has turned off card cutting for now." 2. Leave it: the page need not say before the press that the site's money is used up. The refusal is plain and nothing typed is lost.
