# Session report: v1-e42-t32-a-debater-is-asked-to-review-the-site

| | |
|---|---|
| Task | `v1-e42-t32-a-debater-is-asked-to-review-the-site` — A debater is asked now and then how well the site works for them |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t32-a-debater-is-asked-to-review-the-site.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t32-a-debater-is-asked-to-review-the-site.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t32-a-debater-is-asked-to-review-the-site` |
| Session status | PARTIAL: every criterion passes. The applies, the deploys and dev's check are left, and are the operator's <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**A debater who has used the site on three different days is asked on the search page how it works for them, at most once in 30 days, and the coach reads and deletes the answers.** The year, the removal, the permissions, the runbook, policy 1.39, the ADR, the guide and the draft page are built with it. Nothing is applied, deployed or pushed.

- **It merges as `--partial`, and the Goal stays `InProgress`.** Every criterion passes. The operator's applies, deploys and dev's check are [left](#operator-follow-ups).
- **All eleven conditions are met,** and each is answered [below](#the-conditions-and-where-each-is-met). The PM has answered the [four questions](#questions-for-the-pm), and the code didn't change.
- **The coach's sample pages** are in `~/.debate-intelligence/t32-reviews/`: six pages, each as a file to open and as two pictures. Every debater on them is made up.

## The PM's rulings, and the school's answer

*Dated note, 2027-01-01.* The PM reviewed `5ff443c`. The code is right and doesn't change. Only words changed after it.

| Question | Ruling |
|---|---|
| 1. What goes to prod first | Settled. The school has answered, so no prod plan waits for it |
| 2. The GET forms without JavaScript | Kept, as built |
| 3. A debater who passes the box over | Waits 30 days, as built |
| 4. The new words | The coach approved the sample pages and every new word on 2026-12-31 |

**The school's answer,** as the coach reported it on 2026-12-31: the coach talked with the school about a month before, around the start of December 2026. No exact day is known. The school is fine with surveying students. The coach notifies the school if a student writes something worrying. The school set no other rule.

**What changed for it:** the policy's question 6, its sentence on from when, its list of open questions and its note on version 1.39; the guide's last bullet on reviews; and the runbook, where nothing on prod waits for the school any more and [What to record](../runbooks/cut-worker.md#what-to-record) has the answer. No test held the old sentences.

**Two sentences that I left, for the PM to judge:**

- This task's spec still says of the school's answer, "No answer has come yet." I was not asked to change the spec.
- Question 6 also says that the coach's message of 2026-12-28 asked the school about surveys. The talk that answers it was before that message. Both are written as the coach reported them.

## Questions for the PM

*All four are [ruled](#the-pms-rulings-and-the-schools-answer). They stand here as they were asked at `5ff443c`.*

1. **The school's answer now gates more than this task on prod. What goes first?** The apply turns the box on. So once a promotion carries this task to `main`, every prod plan from that `main` holds it and waits for the school. By the runbook's record, prod is still waiting for its first cutting permissions, the plan that `v1-e42-t06` needs. The spec says that no student's access waits for this task. *Recommendation:* apply what prod is waiting for from a `main` without this task, and promote this one after. It needs no code. If a prod apply is needed later and there is still no answer, a follow-up can add a setting that keeps the box off in prod.
2. **May the box be answered by a plain link-like request when JavaScript is off?** A plain form's POST is refused before it reaches the site, so the two forms go out as GET, and a script turns them into POSTs. ADR-0019 says that a GET never changes state. This is one written exception to it, in a commit of its own (`The review box is answered or refused without JavaScript`). Each form needs an id that was on one page only, the right account, and a request that the browser marks as from this site. No words are ever in an address: that field is off without JavaScript. *Recommendation:* keep it. Without it, condition 5 can't be met.
3. **A debater who passes the box over is not asked again for 30 days. Is that right?** The asking is recorded as the page goes out. That is what makes "never twice in 30 days" hold with two tabs, and the spec forbids a second question. The cost is that some debaters will miss the box on their one page. *Recommendation:* keep it.
4. **Will the coach approve these words, which the spec doesn't have?** *Recommendation:* approve them with the sample pages, before the merge.
   - On the site: "Your review wasn't sent. Try again in a minute."; "The requests and reviews can't be opened right now. Try again in a minute."; the two headings "Requests" and "Reviews"; "No reviews yet."; "Delete this review? You can't bring it back."; "Older reviews"; and the page "Thank you", with "Back to the search", that is shown without JavaScript.
   - On the coach's list, "What should we fix or add first?" stands without its "(optional)".
   - In the command: "Its cuts, counts, requests and reviews are deleted."
   - In the policy: the sentence that says from when, the Retention row, and the note in open question 6. In the guide: *Reviewing the site* and *Reading what debaters think of the site*.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `a-debater-reviews-the-site` | Done | Its check passes ([below](#acceptance-criteria)) |

## The conditions, and where each is met

| Condition | Met by |
|---|---|
| 1. Tests that fail first | [Shown failing first](#shown-failing-first). Accounts are made up, and the clock is the test's |
| 2. The days of use | **Yes, `v1-e42-t30`'s counts already hold them.** `USAGE#DAYS` has one item for each debater and Chicago day, kept 90 days. The box reads those, and there is no second record. [What that leaves out](#decisions-and-assumptions) |
| 3. The store | `REVIEWS`, `REVIEWS#OF#<account>` and `REVIEWS#ASKED`, in `debate-<env>-tub-activity`, each item with a year's expiry. The table's own keys are as they were. The worker gets nothing, and nothing scans |
| 4. The server decides | The asking is one conditional write, made before the page goes out. A page waits at most 0.25 seconds for it. After a failed or slow look nobody is asked for 60 seconds |
| 5. "Not now", Escape and no JavaScript | Both wait 30 days from that moment. Without JavaScript the box has **Send** and **Not now**, and no field for words |
| 6. A coach is never asked | Nothing is even looked up for one |
| 7. "Requests and reviews" | The approved line is used whole. The requests' addresses, marking and deleting are as they were, and `v1-e42-t31`'s tests on them pass |
| 8. The removal | It erases the reviews and the record of the asking. Before the apply it refuses, changes nothing, and names the runbook's section |
| 9. The runbook | [Reviews of the site](../runbooks/cut-worker.md#reviews-of-the-site-v1-e42-t32). `site_use_plan` names this task alone, with `v1-e42-t31`, and with both, in dev and in prod, and prod's with `v1-e42-t29` too. `cutting_access_plan prod` names it as well |
| 10. The policy | Version 1.39: `dev` has 1.38. The pages under `site/content` stay drafts |
| 11. The school | Recorded as open at `5ff443c`. [Answered](#the-pms-rulings-and-the-schools-answer) since, in the policy's question 6 and in the runbook |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: after three days of use, then not for 30 days, also in a new browser | PASS | `test_a_debater_is_asked_on_the_third_day_of_use_in_chicago_and_not_before`, `test_a_debater_who_was_asked_is_asked_again_after_thirty_days_and_not_before` (sends, says Not now, passes it over), `test_an_answer_or_not_now_waits_thirty_days_in_every_browser`, `test_pages_opened_at_once_ask_once`, and the table's `test_an_account_is_asked_once_in_thirty_days_however_many_pages_ask` → passed |
| ac2: only on the search page, by keyboard, Escape, and never the focus | PASS | In Chromium, `test_review_box_in_chromium.py`: `test_a_debater_answers_by_keyboard_alone_and_the_box_never_takes_the_focus`, `test_escape_is_not_now_and_the_page_stays_where_it_was`, `test_escape_in_the_search_field_or_while_a_review_is_sent_leaves_the_box`, `test_without_javascript_the_box_is_answered_or_refused` → 9 passed. `test_no_other_page_has_the_box_or_uses_up_the_asking` → passed |
| ac3: only a coach reads or deletes, each audited without its words | PASS | `test_a_debater_reads_and_deletes_no_review_not_even_their_own`, `test_no_review_is_given_or_deleted_that_is_not_recorded_as_a_coachs`, `test_what_cannot_be_read_or_recorded_is_not_shown_or_deleted`, `test_a_reviews_words_are_escaped_for_the_coach_and_are_in_no_log_record_error_or_address`, and the cases of the access matrix and the audit schema → passed |
| ac4: a year, and the removal | PASS | `test_each_item_of_a_review_ends_after_a_year_and_only_one_has_its_words`, `test_the_list_gives_fifty_at_a_time_and_none_past_its_year`, `test_a_removed_accounts_reviews_and_asking_are_erased_and_it_is_not_asked_again`, and the removal stopped at every call it makes and run again → passed |
| ac5: the policy, the guide and the draft page, in the same pull request | PASS | In this branch. Each rule holds in an environment from its tub's deploy, and the policy says so. `tests/docs` → passed |
| ac6: the coach has seen the box and the answers' page before the merge | PASS | The coach approved the sample pages and every new word on 2026-12-31, as the PM reports |
| ac6: the school's answer is recorded before the prod deploy | PASS | The coach reported the answer on 2026-12-31, from a talk about a month before. It is in the policy's question 6 and in the runbook's What to record. Nothing is deployed on prod |
| The applies, the deploys and dev's check (not a criterion; the Goal stays `InProgress` for them) | **NOT RUN** | They are [the operator's](#operator-follow-ups), after the merge |
| `Site reviews checks pass` | PASS | The command's selection, run in parts under the 115-second limit: 654 passed in `debate_core`, 886 in `debate_api` |

### Shown failing first

- **The rules hollowed out.** With every rule taken out of the code and the names left in, the 129 tests of the rules, the table, the removal and the pages failed 103. The 26 that passed check things that the hollow code still did.
- **The runbook as it is on `dev`,** against the new tests: 13 failed and 77 passed.
- **Planted breaks.** 18 in the code and 3 in the browser's. 20 were caught, each by the test for its rule. **One was not:** counting back the 90 days from the day in UTC and not in Chicago. It moves only the far end of those 90 days by one, in the evening, so I added no test. Which day a use falls on is Chicago's, and that is tested.

### The checks

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once | **Stopped at its 600-second limit, at 72% of its fast tests, with none failed** (338 files; other worktrees were busy at the same time, and it had waited for one of them). The slow tests that it starts afterwards were not reached. So I ran by name every test file I changed: 1,682 passed, and 56 in Chromium from the three browser files |
| `ruff check .`, `ruff format --check .`, `pyright` (the whole project, in parts) | Clean; 0 errors |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 contracts kept; 118 handlers within the limit |
| `terraform test` in `evidence_search`, offline, and `scripts/terraform_checks.sh` | 31 passed; the others passed |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | OK |
| After the rulings, on the merge of `origin/dev` at `97e850e`: `tests/docs` and `tests/scripts/test_tub_cut_runbook.py`, and the document checks | 418 passed. `validate_specs.py`, `check_links.py`, `check_command_blocks.py` and `docs_index.py --check-descriptions`: OK |
| **Left to CI** | `tests/smoke`, `packages/debate_cli/tests/bucket_mode` and the site's own checks, for one sentence of a draft page. I changed no file in the first two. Also the last 28% of the affected set's fast tests, and the other files' slow tests |

## The new permissions

All are on `debate-<env>-tub-activity` alone, each with a condition on its keys that also refuses a request with no key. No statement that was there changes.

| Who | Statement | Actions | Keys |
|---|---|---|---|
| The tub's function | `KeepListAndDeleteReviews` | `Query`, `PutItem`, `DeleteItem` | `REVIEWS` |
| | `KeepWhatFindsAnAccountsReviews` | `PutItem`, `DeleteItem` | `REVIEWS#OF#*` |
| | `AskADebaterForAReviewOnlyOnceInThirtyDays` | `Query`, `UpdateItem` | `REVIEWS#ASKED` |
| The coach's `TubAccounts` | `FindARemovedAccountsReviews` | `Query`, `DeleteItem` | `REVIEWS#OF#*` |
| | `EraseARemovedAccountsReviews` | `DeleteItem`, and it may ask for nothing back | `REVIEWS` |
| | `RefuseARemovedAccountsReviews` | `UpdateItem`, and it may ask for nothing back | `REVIEWS#ASKED` |

The function also gets the setting `TUB_REVIEWS = "on"`, and the description of `TubAccounts` changes. The cut worker and the deployer get nothing.

## Files changed

- **`debate_core`:** new `application/tub/reviews.py` (the rules), `review_asking.py` (when to ask), `review_pages.py` (answering, and the coach's list), `application/ports/reviews.py`, `integrations/cut_jobs/reviews.py` (the table), and a fake and a contract suite in `testing`. `integrations/cut_jobs/kept_for_the_coach.py` holds the code that requests and reviews share; it came out of `feature_requests.py`. Changed: `removal.py`, `audit.py`, `access_audit.py` and `tub_activity.py`, which can now count a debater's days.
- **`debate_api`:** new `reviews.py` and `review_sent.html`. Changed: the routes, the settings, the container, `search.html`, `coach.html`, `coach_requests.html`, `cut.js` and `cut.css`.
- **`debate_cli`:** the removal's container and its words.
- **`infrastructure/modules/evidence_search`:** `activity_table.tf`, `main.tf`, `pilot_access.tf`, the README and the tests.
- **Docs:** ADR-0019, the policy, the guide, three runbooks, the audit schema, the draft Students and AI page, and a dated note in this task's spec.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 187 cases net: 1,495 before and 1,682 now, in the changed test files (counted). And 9 in Chromium | None. One of the runbook's became two cases | About 7 for the three new files with the removal's, in one process (measured), and about 40 for the 9 in Chromium, which CI runs with its slow tests |

Most are cases of tests that were there, and grow with a route or a call: 84 in the matrix of who may open what, 13 in the audit schema's, 12 more in the removal's and 14 in the runbook's. The three new files hold 60, nearly all on when a debater is asked, on access and on refusals.

## Deviations from the spec

- **The table holds no days of use.** The spec says that it keeps them up to three for each account. Your condition 2 comes after it, and the spec has a dated note.
- **Files outside the spec's list:** `docs/data/tub-audit-record.schema.json`, `tests/docs` and `tests/scripts`. The audit records, the annual purge's row and the runbook's functions can't change without them. `v1-e42-t31` had the same three ruled in.
- **The dev check takes ten to fifteen minutes, and not ten.** It needs two made-up debaters, because one is asked only once: one review goes with its account, and the coach deletes the other. Three days don't pass in ten minutes, so the operator writes two earlier days of use for those two names, in dev alone. A test checks that what the block writes is what the site counts.
- **The ADR's one exception on GET,** in question 2.

## Decisions and assumptions

- **What the days of use leave out.** The three days must be within the last 90. A session that stays open past midnight and then only opens landscape pages or cuts cards isn't counted for that day, as `v1-e42-t30` has it. A count that was lost can make the question come a day later. Each only asks later, and never sooner.
- **Today counts as a day** once the debater has done something that is counted.
- **When the site isn't sure, it doesn't ask.** If a slow write arrives after its page has gone, that debater waits 30 days without having seen the box. That is the better of the two mistakes.
- **Most pages look nothing up.** Each copy of the function remembers until when a debater isn't asked. A debater with fewer than three days costs two small reads a page.
- **A page that the browser fetched ahead never uses up an asking.**
- **One asking is one review.** Pressing **Send** twice keeps one.
- **`cutting_access_plan` still doesn't name an unknown permission,** as before this task. `site_use_plan` does, and stops. The PM reads the file in both cases.
- **What only AWS can show:** that the conditions on the keys hold inside a transaction, and that CloudFront passes on the browser's mark of where a request came from. The dev check covers both, in steps 3 and 5.

## Operator follow-ups

Each environment: **the apply first, then the tub.** Not on a Wednesday. The worker isn't deployed for this task. The blocks and what success looks like are in [the runbook](../runbooks/cut-worker.md#reviews-of-the-site-v1-e42-t32).

1. **Merge into `dev`,** with `--partial`.
2. **Dev's plan:** `site_use_plan dev`. Its last line names every task that it holds. The PM reads it.
3. **Dev's apply:** `site_use_apply dev`. From the merge until this is done, `tub users remove` from the new checkout refuses in dev.
4. **Dev's tub,** from the same commit.
5. **Dev's check,** ten to fifteen minutes, with the two made-up debaters.
6. **The promotion to `main`.**
7. **Prod's plan and apply:** `cutting_access_plan prod` if prod's nine changes were never applied, or `site_use_plan prod` if they were. The PM reads it.
8. **Prod's tub,** by the order of the deploys. Also run `tub users` from a checkout of that `main` from then on: an older command doesn't erase reviews.

## Follow-up work

- **`v1-e37-t20`:** the draft Students and AI page now also waits for this task on prod. Its comment says so.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, as a partial. Every criterion passes. The applies, the deploys and dev's check are left, and they are the operator's.

- **Read:** the whole change at 5ff443c, and the word changes at f860d52. The code is the same in both. The policy, the guide and the runbook say what the coach reported of the school's answer, and nothing on prod waits for it any more. No fault found.
- **Tests:** joined with dev at 97e850eb and with `v1-e42-t34`, 2,022 passed: the files this task changed, `tests/docs`, `tests/specs` and the runbook's checks. At 5ff443c, the review box's 9 browser tests passed, and 9 planted faults were all caught.
- **Left to CI, which must be green before the merge:** the rest of the affected set, `tests/smoke`, the `bucket_mode` tests and the site's own checks.
- **The spec's "No answer has come yet":** the next PM batch adds a dated note. It doesn't change what was built.
- **The dates in question 6:** they stand as the coach reported them. The coach is asked about the date of the talk, and if it changes, a PM batch corrects the policy and the runbook. The merge doesn't wait on it.
- **When it merges:** after the full deploy of 2027-01-01 has fixed its commit at block 1, because this task changes the cloud settings. From then until dev's apply, `tub users remove` from a newer checkout refuses in dev.
