# Session report: v1-e42-t28-the-coach-page-lists-cuts-by-debater

| | |
|---|---|
| Task | `v1-e42-t28-the-coach-page-lists-cuts-by-debater` — The Coach page lists what was cut by debater |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t28-the-coach-page-lists-cuts-by-debater.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t28-the-coach-page-lists-cuts-by-debater.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t28-the-coach-page-lists-cuts-by-debater` |
| Session status | PARTIAL |

## Summary

The Coach page is now a landing page with one section, **What debaters cut**. It leads to a table of the debaters, that to one debater's
cuts, and that to the cut, each with a link back. The words are the coach's of 2026-12-29, copied exactly. The cuts asked for are counted
from the jobs. The daily limit's count and the dollars come from the tallies `tub cutting usage` reads, and a test compares the two. One
debater's list has its own audit record, `one-students-cuts-listed`, which names the account by its opaque id.

**The Goal stays InProgress.** `ac6` is the coach's look at the pages before the merge, which no session can close. Everything else passed.

**Look first at:**

1. The pages for the coach, made from made-up cuts: open `~/.debate-intelligence/t28-cuts-by-debater-coach-page/1-coach.html` and follow
   the links.
2. [How long the list takes in AWS](#reads-and-time) is not measured. It makes 317 reads for the team, one after another.
3. [Approved sentences that are not quite true in two cases](#approved-sentences-that-are-not-quite-true-in-two-cases), and the other
   [questions](#questions-for-the-pm).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-coach-page-lists-cuts-by-debater` | Done | Its command was run in parts side by side, each under 115 s: core 1,519 passed, API 789. The browser tests are marked slow, so the command leaves them out; the affected set ran them |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `test_the_coach_goes_from_the_landing_page_to_a_debater_to_a_cut_and_back_up`. In Chromium, `test_tub_look_in_chromium.py` walks down and back up by keyboard at every page-test width, with the accessibility check and no sideways scroll |
| ac2 | PASS | `test_every_debater_with_a_cut_still_kept_is_listed_by_name_and_no_coach_is`, `test_the_debaters_are_listed_with_their_cuts_count_dollars_and_last_day` (one row of zeros, one removed cut), `test_one_debaters_page_has_their_cuts_newest_first_with_what_was_asked`. Shown failing first |
| ac3 | PASS | `test_a_debaters_figures_are_the_tallies_tub_cutting_usage_reads_whatever_became_of_each_cut`: a plain card, a joined card, one stopped at its own limit, one failed at no cost, one of unknown cost and one running. It compares every figure with `CutUsageService`, which the command prints, for the same 30 days |
| ac4 | PASS | The access matrix and `test_a_student_is_refused_on_every_path_of_the_coachs_part_even_for_their_own_cut`; `test_the_debaters_a_debaters_cuts_and_a_cut_that_cannot_be_recorded_are_not_given`; `test_each_page_of_cuts_the_coach_opens_is_recorded_by_opaque_id_and_no_username_is_kept_anywhere`, which searches the addresses, the records and the log |
| ac5 | PASS | `test_the_whole_teams_ninety_days_and_a_debaters_longest_page_keep_the_page_budget` (under 150 KB, ADR-0019 (b) 1, with 15 debaters). The figures are [below](#reads-and-time) |
| ac6 | NOT RUN | The coach's, before the merge. The words were approved on 2026-12-29, and the pages are made |
| Node command | PASS | As above |

### Shown failing first

The tests were run against a skeleton: this branch with reads that return nothing, no new audit rule, and the old templates and schema.
**50 failed**, 661 passed, and 11 errored. The 11 are all of `test_audit_record_schema.py`, which failed while setting up and not at an
assertion, so its new rules were shown failing by the mutants below instead.

**20 mutants, all caught.** One was missed at first: the day of the last cut shown in UTC. The test now uses a cut asked for at 10 PM in
Chicago. Two were stopped by the code's own guards and not by an assertion: a username in the audit record, and the debater's page opened
to students.

### Checks

| Check | Result |
|---|---|
| Affected set, `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 14,019 passed in 317 s, then the slow tests, 104 passed in 89 s, the browser tests among them |
| `ruff check .`, `ruff format --check .` | Passed |
| `pyright`, whole project | 0 errors |
| `lint-imports`; `scripts/check_thin_handlers.py` | 24 contracts kept; 98 handlers within 25 statements |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | Passed |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either changed.

## Reads and time

Every read is one the tub's role may already make: a job or a tally by its key, and the owner index. No permission and no index was added.

| Page, with 90 days of cuts | Reads | Time on the fake store | Size with its script and stylesheets |
|---|---|---|---|
| The debaters: 7 and a coach | 317: 91 team days, 8 index queries, 8 jobs, 210 account days | 2–3 ms; the whole request 10–15 ms | 31 KB |
| The debaters: 15 and a coach | 573 | 5–7 ms | 32 KB |
| One debater's cuts | 27: 1 query and 26 jobs | 1 ms | 34 KB |

The reads don't grow with the number of cuts: 1 a day and 5 a day gave the same 317. They do grow with the days a debater cut on, and here
everyone cut on every day, which is the most there can be.

**The time in AWS is not measured.** The reads go one after another, so the fake store says little about it. If each takes 3 to 10 ms,
which is my guess and not a figure from dev, the list takes about 1 to 3 seconds in that fullest case. See question 1.

## Where a debater's name comes from

The tallies and the index name an account by its opaque id. The username is the one kept on the account's newest job, so the page asks
nothing of the account list. A job from before the username was kept has none: its debater is listed last, as *Username not recorded*, and
that is the heading of their page too. Both are words the pages already had. The role comes from the same job, which is how a coach's own
cuts stay out: no command changes an account's role.

An address holds the opaque id: `/coach/debaters/<id>`. The username is on the page and in the browser tab's title, and nowhere else.

## The data-use policy

**It already covers what is shown.** "The coach reads web cuts" lets a coach see each student's cuts by name for 90 days, and gives its
purposes. It does not name the counts and the cost beside a username, which are sums over those same cuts. Item 8 of the E42 gate and
that rule say that opening "the list or a cut" is recorded, and one debater's list is recorded too. The policy was not edited. If the PM
wants it to say so outright, I propose: "A coach also sees how many cuts each student asked for and what they cost."

## Files changed

- **`debate_core.application`**: `cut_jobs/student_cuts.py` gives the debaters and one debater's cuts. `ports/cut_jobs.py` lets the coach's
  view read an account's day. `tub/audit.py` and `tub/access_audit.py` have the new record. `cut_jobs/page_words.py` makes its dollars
  function public.
- **`debate_api`**: the two pages, the new route, the landing page, the cut's link back, the table's style, and Coach marked in the menu.
- **Tests** of both, the browser tests among them.
- **`docs/guides/evidence-search-accounts.md`**: the way to a cut, and what the figures are. **`docs/runbooks/cut-worker.md`** and
  **`evidence-search.md`**: the coach's check goes through the debater and counts the new record.
- **`docs/data/tub-audit-record.schema.json`** and **`scripts/web_cut_dev_journey.py`**: see Deviations.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 34 cases, net | The tests of the old list of every student's cuts, rewritten for the new pages and inside the net figure | About 1 (seven changed files in one process: 813 tests in 27.8 s before, 847 in 28.9 s after) |

Net by file: 14 in the access matrix, which tries the new route as every kind of visitor; 9 for the audit record; 8 in the API's tests of
the pages; 3 in core. It is over 25 because of the first two, which are access control and what may be recorded.

## Deviations from the spec

1. **`docs/data/tub-audit-record.schema.json` changed,** outside the listed packages. A test holds it to the code, so the new record can't
   be added without it.
2. **`scripts/web_cut_dev_journey.py` changed,** outside them too. The journey found the student's cut on the list this task replaced. It now
   goes through the debater's page. Its steps and their names are the same.

## Decisions and assumptions

- The debaters are in alphabetical order by username. The ruling gave no order.
- The page rounds the cost up to a cent, as the cut pages do. `tub cutting usage` shows four decimals.
- `tub cutting usage` also has coaches and accounts that were removed. The page has neither.
- With no debater to list, the page shows only "No debater has cut a card in the last 90 days."
- An old address, `/coach/cuts?before=<day>`, now shows the debaters.
- A debater's page keeps the words the old list had: "Older cuts" and the marks beside a cut. No new sentence was added to the site.

### Approved sentences that are not quite true in two cases

The note under the table is used as approved. Two cases differ from it:

- **A cut that was declined and cost $0 still counts toward the limit.** The note says that a cut that failed before it cost anything
  doesn't.
- **A joined card whose cost isn't known doesn't count toward the limit,** though it costs $0.75 here. The note says that a cut whose cost
  isn't known "counts as $0.75", which can be read as counting toward both.

## Questions for the PM

1. **Should the list read side by side before it is slow?** I recommend no: open it once on dev after the deploy, and file a task if it takes
   more than about 2 seconds. The other choice is to read several days at once now, which adds threads to a page nobody has found slow.
2. **Should the note cover the two cases above?** I recommend leaving it. Both are rare, and the figures themselves are right.
3. **May ADR-0021 be amended?** Its (1) item 7 says that the coach's list goes a day at a time, and its paragraph on the audit log names two of
   the three records. `docs/adr` is outside this task. I recommend one amendment in the PM's next batch.

## Operator follow-ups

1. **The coach looks at the made-up pages** (`ac6`), before the merge: `~/.debate-intelligence/t28-cuts-by-debater-coach-page/1-coach.html`.
2. After the next deploy to dev, open **Coach**, then **What debaters cut**, and note how long it takes (question 1).

## Follow-up work

- ADR-0021's amendment (question 3), in the PM's batch.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted. ac1 to ac5 hold. **ac6 is met too:** the coach approved the words on 2026-12-29 and looked at the made-up pages the same day, and said that all of them look great. The spec's phase is left for the next PM batch, so this merges as partial.

* **What I read:** the reads behind the three pages, the routes and who may open them, the audit record and its schema, the templates and the journey's change. Every page is the coach's alone. Each opening is recorded before anything is given, and nothing is given when the record can't be written. An address and a record hold the opaque id and never the username. The words are the approved ones, compared by a script.
* **Tests:** joined with dev at f7016e6, 3,478 related tests passed and none failed, 62 of them in Chromium. I planted ten faults and all ten were caught: a student let in, an opening not recorded, a page given without its record, a coach listed, a coach's cut shown, an older debater hidden, 31 days counted, a username in an address, the link to older cuts lost, and a record of one debater's list without its account. The rest is left to the pull request's CI, which must be green before the merge.
* **The two files outside the packages** are accepted. The audit test needs the schema, and the dev journey read the list that this task replaced.

**Answers.** 1. No reading side by side now. Open the page once on dev after the tub's next deploy, and file a task if it takes more than about 2 seconds. 2. Leave the note: both cases are rare and the figures are right. 3. Yes: ADR-0021 (1) item 7 and its paragraph on the audit log are amended in the next PM batch. The policy needs no change, because it already lets a coach see each student's cuts by name.
