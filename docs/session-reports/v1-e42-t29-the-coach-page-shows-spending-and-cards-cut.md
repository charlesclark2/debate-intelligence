# Session report: v1-e42-t29-the-coach-page-shows-spending-and-cards-cut

| | |
|---|---|
| Task | `v1-e42-t29-the-coach-page-shows-spending-and-cards-cut` — The Coach page shows what cuts cost and how many cards the team has cut |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t29-the-coach-page-shows-spending-and-cards-cut.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t29-the-coach-page-shows-spending-and-cards-cut.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t29-the-coach-page-shows-spending-and-cards-cut` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The Coach page has a second section, **Spending and cards**. Its page shows what web cuts cost this month and what is left, on prod's page for
dev too. It has a row for each debater who cut this month, one for removed accounts and one for the coaches, and a new count of the cards cut
on the site. The code, the tests, the Terraform, the runbook, the two ADRs and the guide are done, and ac1 to ac6 pass.

**ac7 is open, so the Goal stays `InProgress` and the task merges as partial.** Nothing was deployed or applied.

What the PM should look at first:

1. **The coach looks at the made-up pages** and approves [the sentences and labels that the spec didn't have](#words-for-the-coach-to-approve):
   `~/.debate-intelligence/t29-spending-and-cards-coach-page/1-coach.html`.
2. [Two questions](#questions-for-the-pm), each with a recommendation.
3. Prod needs [one apply](#operator-follow-ups) before its tub. If prod's nine-change apply is still to come, that plan already carries it.

## Words for the coach to approve

| Where | Proposed |
|---|---|
| a. Prod can't read dev's figures, in place of dev's line | "Dev's figures can't be read right now." |
| b. Before the first card is counted, in place of "Cards cut on this site since …" | "No card has been counted on this site yet. The count starts with the first one." |
| The row of accounts removed since they cut | "Removed accounts" |
| *Cuts left today* in the rows "Removed accounts" and "Coaches" | "–" |
| Nobody has cut this month, in place of the table | "No cuts yet this month." |
| The page can't be opened, or can't be recorded | "Spending can't be opened right now. Try again in a minute." |

A debater whose newest cut is from before usernames were kept is "Username not recorded", which is `v1-e42-t28`'s approved wording.

The approved line can't be true before the first card, because it names the day of that card. That is why b is needed.

**The made-up pages**, with made-up names and figures and outside the repository, in `~/.debate-intelligence/t29-spending-and-cards-coach-page/`:

| File | What it is |
|---|---|
| `1-coach.html` | The landing page, with its two sections. Its new link opens the next file |
| `2-prod.html` | Prod's page |
| `3-prod-when-dev-cannot-be-read.html` | Prod's page when dev can't be read |
| `4-dev.html` | Dev's own page |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-coach-page-shows-spending` | Done | Its command was run in two parts side by side, each under 115 s: core 1,659 passed, API 814 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `test_every_account_that_cut_this_month_is_in_a_row_and_the_rows_add_up_to_the_teams_spending`, which also compares the rows with `CutUsageService`, what `tub cutting usage` prints. `test_the_costs_in_the_rows_add_up_to_the_cent_…`, `test_prods_spending_page_has_both_months_the_cards_and_a_row_for_everyone_who_cut`, `test_the_teams_month_of_cut_jobs_is_the_sum_of_its_days` |
| ac2 | PASS | `test_cuts_left_today_is_what_the_first_limit_to_stop_a_debater_allows`, a case for each of the four limits and past them. `test_the_spending_pages_note_has_each_limit_of_its_own_environment` reads each limit from `WEB_CUT_CAPS`. Shown failing first |
| ac3 | PASS | `test_a_cut_job_that_ends_with_a_card_its_owner_can_save_is_counted_once_for_good`, on both stores: a card, a gap in its cite, a student's joined card, one whose joins nobody measured, a coach's joined card and a failed cut, each ended by a worker that runs twice, then removed. `test_the_count_of_cards_starts_on_the_first_ones_day_in_chicago_and_keeps_it` |
| ac4 | PASS | `test_the_count_of_cards_is_one_item_more_with_no_name_and_no_expiry_beside_an_older_cut_job_worker`: jobs that an older worker ended give a new tub its dollars and no count, and the new worker's item leaves what an older tub reads as it was. The order is in the runbook, [What cuts cost](../runbooks/cut-worker.md#what-cuts-cost-and-how-many-cards-v1-e42-t29) |
| ac5 | PASS | `terraform -chdir=infrastructure/modules/evidence_search test` → 29 passed: one statement, `GetItem`, one table, one partition key, prod only. `test_another_environments_table_is_asked_once_for_the_teams_month_of_cut_jobs_and_for_nothing_else`, `test_a_page_waits_two_seconds_at_the_most_…`, `test_when_dev_cannot_be_read_…` in both packages |
| ac6 | PASS | The access matrix, `test_a_student_is_refused_on_every_path_of_the_coachs_part_…`, and `test_opening_the_spending_page_is_recorded_…` in both packages, which search the record and the log for a name |
| ac7 | NOT RUN | The coach's look is before the merge, and the operator's check is after the apply and both deploys. The check is written in the runbook |
| Node command | PASS | As above |

### Shown failing first

| Tests | Before the code |
|---|---|
| The store's | 9 failed: no count was written |
| The service's and the words' | 27 failed against a skeleton |
| The pages' | 6 failed, and the audit schema's file failed while setting up, because the schema refused the new record |
| Terraform's | 1 run failed, with both new assertions |
| The runbook's | 7 failed against the runbook as it was |

**22 planted mistakes, all caught:** 18 in the code and 4 in the Terraform. One was caught by the code itself and not by an assertion: with the page
opened to students, the app refuses to start.

### Checks

| Check | Result |
|---|---|
| Affected set, `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at 600 s** (exit 124), about 69% through its first pass. Two tests had failed by then, and both are explained [below](#the-stopped-run). The slow pass did not start |
| The page in Chromium, `test_tub_look_in_chromium.py -k cut_account` | 3 passed: by keyboard there and back, the accessibility check, and no sideways scroll at every page-test width, a phone's among them |
| `ruff check .`, `ruff format --check .` | Passed |
| `pyright`, whole project | 0 errors |
| `lint-imports`; `scripts/check_thin_handlers.py` | 24 contracts kept; 99 handlers within 25 statements |
| `terraform fmt -check`, `validate`, `test` for the module; `tflint` | Passed |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | Passed |

### The stopped run

Another session was using the machine, at a load of 20 to 40. Of the two tests that had failed:

- `test_exposure.py::test_exposure_every_route_has_a_path_here` **was this task's miss.** The new page was not in that file's list of paths, which
  keeps every address out of public view. It is added. All of the file passes, 28 tests with the next one's file.
- `test_author_sources.py::test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite` is a time limit of 5 seconds. It passed once alone and failed
  once more under load. This branch does not touch it, and dev raised the limit to 20 seconds today in #1296, which this branch doesn't have yet.

Then run by name, all passed: the access matrix, the coach's pages, the page look and the page with a gap (687); the page in Chromium (3); the worker's
settings (40) and handler (11); the sign-in service's adapters (45); the tub's rules (78).

**Left to the pull request's CI, which must be green before the merge:** what the stopped run didn't reach, with all its slow tests but the 3 in Chromium;
`packages/debate_workers/tests/test_cut_job_anthropic.py`, stopped alone at 105 s with no failure; and, as always, `tests/smoke` and
`packages/debate_cli/tests/bucket_mode`, where no file changed.

## The figures

- **Spent** is the team's own tally of the month, the one the caps are checked against. A running cut, or one of unknown cost, is in it at $0.75.
  **Left** is the cap less that, never under zero.
- **Removed accounts.** `tub users remove` deletes an account's jobs and keeps its tallies. `tub cutting usage` then still prints its days, under the
  opaque id with no username. The page puts all such accounts in one row, "Removed accounts": the cuts and dollars are true, and it says no
  more than is known. A coach's removed account would be there too, because nothing says any more that it was a coach's.
- **Rounding.** The total is rounded up to a cent, once. Each row is cut down to a cent, and the missing cents go to the rows that lost
  most. So the rows always add up to the total exactly, and no row is a whole cent off. A row can be one cent less than the same debater's figure on
  "What debaters cut", which rounds each up. `tub cutting usage` prints four decimals.
- **Cuts this month** counts what counts toward the daily limit, as `tub cutting usage` does. A cut that failed at no cost, a student's
  joined card and a cut stopped at its own limit are not in it, though their dollars are. So a row can show 0 cuts and a cost.
- **Cuts left today** is a number also when cutting is off, or when the coach has taken cutting away from that debater. It can mislead then: it says
  2, and the debater can start none. The page doesn't say so, because no approved word does. The guide does. This is question 2.
- The figures are read one after another, so a cut that ends in the middle can make the rows and the total differ on that one view.
- **The count of cards** starts with the first card the new worker finishes. Cards from before aren't in it. If the worker is rolled back, cards
  finished meanwhile are missing from it, and the runbook says to write the times down.

## Reads

The whole team, 7 debaters and a coach, each cutting on all 31 days of a month, held by `test_the_spending_of_the_whole_team_and_a_full_month_reads_each_days_tally_once`:

| Page | Reads |
|---|---|
| This page on prod | **298**: 31 team days, 248 account days, 8 queries, 8 jobs, the month, the count, and dev's month |
| This page on dev | 297 |
| `v1-e42-t28`'s list of debaters, 90 days | 317 |

Each day's tally is read once. That is the worst case, and most debaters don't cut every day. Like `v1-e42-t28`'s, the reads are one after another, and
the time in AWS is not measured. Dev can add two seconds at most.

## The data-use policy

The rule "The coach reads web cuts" covers a coach seeing each student's web cuts by name, and says that opening them is recorded. It names the
sentence, the link, the article and the card. **It doesn't name what they cost or how many cuts are left.** The page shows less about a student than the
pages it already covers, for the same purpose and to the same person, and the PM ruled no change for `v1-e42-t28`, which shows the same dollars.
So I read it as covered. The policy is not changed.

## Files changed

- **`packages/debate_core`**: the count in the write that ends a job, the read of a month and the read of dev (`integrations/cut_jobs`, `ports/cut_jobs.py`,
  `record.py`). The page's figures and words (`team_spending.py`, `spending_words.py`). The new audit action. The fake store and the store contract.
- **`packages/debate_api`**: the route, the template, the landing page's section, the setting `TUB_CUT_DEV_TABLE`.
- **`infrastructure/modules/evidence_search`**: prod's one statement and one setting, with tests. Dev's plan doesn't change.
- **`docs`**: the runbooks for the cut worker and for evidence search, ADR-0013, ADR-0021, the guide, the audit record's schema.
- **`tests/scripts/test_tub_cut_runbook.py`**: the runbook's new blocks.
- **`packages/debate_api/tests/test_exposure.py`**: the new page's path.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 24 tests, 79 cases, and two assertions in Terraform | 0 | About 6, in one process |

79 cases is over 25. Most are the same few tests run over a table: 14 are the access matrix's for one new path, 19 are the store's on both stores, and
the rest are the limits, the rounding and the audit record. They are access control and spending limits, which keep their thorough tests. Nothing was removed, because
no behavior was replaced.

## Deviations from the spec

1. `docs/data/tub-audit-record.schema.json` is changed and is not among the task's packages. The new kind of record can't be written without it. `v1-e42-t28`
   did the same.

## Decisions and assumptions

- **The count has a partition of its own,** and not a place beside the team's totals, so the permission prod gets in dev can't read it.
- **Dev is asked with one second to connect, one to answer and no second try.** Every failure gives the same sentence, and the log has the kind of error
  only.
- **The page is recorded after its figures are read and before anything is sent,** as the coach's other pages are. When the record can't be written, nothing is given.

## Questions for the PM

1. **Should "Cuts this month" keep leaving out cuts that don't count toward the limit?** The page agrees with `tub cutting usage`, and "What debaters
   cut" counts every cut a debater asked for. So one debater can have two numbers on two pages, and a row can say 0 cuts beside a cost.
   *Recommendation:* keep it. The spec wants agreement with the command, and the guide explains the difference.
2. **Should the page say when cutting is off, or when a debater may not cut?** *Recommendation:* not in this task. For cutting being off, one sentence
   under the table in a later task would do, with words the coach approves. It costs one read.

## Operator follow-ups

After the merge, in this order. The blocks, what each prints and what the PM looks for are in the runbook, under
[What cuts cost, and how many cards](../runbooks/cut-worker.md#what-cuts-cost-and-how-many-cards-v1-e42-t29).

1. **Dev:** the tub, then the worker, by [the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys). No apply.
2. **Prod, after the promotion and never on a Wednesday:** the plan, which the PM reads the same day, and the apply. Then the tub, then the worker.
   The plan must be `Plan: 0 to add, 2 to change, 0 to destroy.`: the function's policy, with one new statement, and its settings, with one new name.
3. **The check of ac7:** the page beside `tub cutting usage`, in dev and in prod.

If prod's tub is deployed before the apply, its page shows prod's figures and says that dev's can't be read. Nothing else is wrong, and the
apply mends it with no second deploy.

## Follow-up work

- The time this page and `v1-e42-t28`'s take in AWS, from the function's log after the deploys. If either is slow, reading the account days in batches is the
  first thing to try (E42).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial: ac1 to ac6 pass, and ac7's second half, the check beside `tub cutting usage`, is the operator's after the apply and the deploys.

- **What the PM read:** all of the code and the Terraform, the runbook's new section and the report. Only a coach opens the page, the opening is recorded before anything is sent, and the record holds no figure and no name. Every account that cut this month is in one row, so the rows add up to the team's tally.
- **Dev on prod's page:** one `GetItem` on one partition of one table. The partition also holds the team's days, as ruled; the app asks for the month's item only.
- **Tests, joined with dev at 79c101b:** 2,627 passed: 1,090 of the API's, 886 of the core's and 651 of the worker's, the runbook's, the docs' and the specs'. 12 faults planted, 12 caught. The Terraform tests were not run again. The rest is the pull request's CI, which must be green.
- **The clash with dev:** one paragraph of ADR-0021's audit log, where `v1-e42-t28`'s corrected note and this task's stand side by side. The PM joined them and kept both.
- **The coach's look:** on 2026-12-29 the coach approved the made-up pages, having been shown the six new wordings with them.
- **The schema file** outside the packages is accepted: the audit test requires it.

**Rulings.** 1. *Cuts this month* stays as built, in agreement with `tub cutting usage`. 2. Not in this task. A small later task adds one sentence for cutting being off, in words the coach approves.

**Prod.** The nine changes are not applied yet. If the promotion that carries this task comes first, their one plan carries this read too, and the PM looks for `ReadDevsTeamTotalsOnly` and `TUB_CUT_DEV_TABLE` in it. Otherwise this task has its own plan of two changes.
