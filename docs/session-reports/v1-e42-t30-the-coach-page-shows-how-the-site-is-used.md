# Session report: v1-e42-t30-the-coach-page-shows-how-the-site-is-used

| | |
|---|---|
| Task | `v1-e42-t30-the-coach-page-shows-how-the-site-is-used` — The Coach page shows how often debaters use the site |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t30-the-coach-page-shows-how-the-site-is-used.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t30-the-coach-page-shows-how-the-site-is-used.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t30-the-coach-page-shows-how-the-site-is-used` |
| Session status | PARTIAL: ac1 to ac8 pass; the applies and the check on dev are the operator's, after the merge <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Built as the PM ruled on 2026-12-30.** The site counts each debater's sign-ins, searches, and cards opened, added to the cart, copied and
downloaded, and the Coach page has *How the site is used*. The counts are in a new table, `debate-<env>-tub-activity`, that the cut worker
can't reach. Nothing is deployed or applied, and no AWS call or real plan was made.

**ac1 to ac8 pass.** The coach approved the look of each [sample page](#sample-pages) on 2026-12-30. The applies and the check on dev are the operator's, after the
merge, so the Goal stays `InProgress` and the task merges `--partial`, as the PM ruled.

**Still for the coach before the merge:** [the new words that no sample page shows](#every-new-sentence-for-the-coach) and
[the two policy texts](#the-two-policy-texts-for-the-coach). **After it,** each environment needs [one apply and then its tub](#the-plans-and-the-operators-steps).

## Sample pages

In `~/.debate-intelligence/t30-how-the-site-is-used/` on the operator's Mac, outside the repository. Every name and count is made up. Each page is one
`.html` file that opens in a browser, with a picture at a computer's size (`-computer.png`, 1366 by 768) and one at a phone's (`-phone.png`, 390 by 844).

| File | What it shows |
|---|---|
| `1-coach` | The Coach page, with its new section |
| `2-usage-with-15-debaters` | The page with 15 debaters and two months |
| `3-usage-in-its-first-month` | 12 days after counting started, with "Counting started December 18, 2026." |
| `4-usage-with-no-debater` | Nobody has signed in yet |
| `5-search-page-of-a-debater` | The debaters' sentence, under the filters |
| `6-your-account-of-a-debater` | The debaters' sentence, at the bottom |

On a phone the tables are wider than the screen. They scroll sideways, and the names stay in view.

## Every new sentence, for the coach

**Approved already, and unchanged:** the section's heading and text, the text at the top of the page, the eight column names, the debaters' sentence, the
policy's "Usage counts" paragraph, "The tool also counts how often each debater uses it. The coach can see this.", and the form of "Counting started January 12, 2027."

**New.** The coach approved the look of the sample pages on 2026-12-30, and the first three are on them. The last three are on no sample page, so they still need the
coach's word:

| Words | Where |
|---|---|
| "Team totals by month" | The usage page, over the second table |
| "Month" | That table's first column |
| "No debater to list." | The usage page, in place of the first table |
| "The counts can't be opened right now. Try again in a minute." | The usage page, when the counts can't be read or its opening can't be recorded |
| "Removed debater.2027. Its cuts and its counts are deleted. Any open session ends within five minutes." | What `tub users remove` prints. It said "Its cuts are deleted." |
| "`tub users remove` also erases the counts of how the account used the site, and may not reach them here yet. Their permission comes with v1-e42-t30's apply in this environment: "How the site is used" in docs/runbooks/cut-worker.md. `tub users disable` works without it" | What `tub users remove` adds when it is refused before the apply |

The guide, [`evidence-search-accounts.md`](../guides/evidence-search-accounts.md), also has new text: "What your coach can see" for students, "Seeing how the site is used" for the
coach, and two rows of troubles. The coach may read them there. The Students and AI page is still a draft. Its two sentences follow the paragraph that begins
"We keep a student's request".

## The two policy texts, for the coach

Policy 1.35 has the approved paragraph word for word, and two texts nobody has approved yet.

**From when,** right after the paragraph:

> **From when (version 1.35).** The rule on usage counts, and their row in Retention, hold in an environment from the day the tub with `v1-e42-t30` is
> deployed there. Nothing is counted there before that day.

**The row in Retention:**

> **The student search pilot's usage counts (E39).** A student's counts for a day: 90 days from that day. The student's username, with the day of their last
> sign-in: 90 days from that sign-in. The team's totals for a month, with no name: 400 days from the first of that month. After that nobody can see them, and
> they are erased within days. Removing the student's account erases that student's counts and username sooner. *How it ends:* Expiry, automatically;
> `tub users remove`.

The policy's change note says that Charlie approves these two by the merge of the pull request.

## The plans, and the operator's steps

The lines below come from the Terraform code and its offline tests, not from a real plan. The runbook's functions stop at any other list.
Everything is in [How the site is used](../runbooks/cut-worker.md#how-the-site-is-used-v1-e42-t30).

**Dev, and prod once its nine changes are applied:** `Plan: 1 to add, 4 to change, 0 to destroy.`

```text
create module.evidence_search.aws_dynamodb_table.activity
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
```

**Prod with nothing applied since:** `Plan: 3 to add, 7 to change, 0 to destroy.` Those nine, this task's and `v1-e42-t29`'s make ten lines, because they share
three:

```text
create module.evidence_search.aws_cognito_user_group.card_cutting
create module.evidence_search.aws_dynamodb_table.activity
create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
update module.tub_cut.aws_iam_role_policy.worker: policy
update module.tub_cut.aws_lambda_function.worker[0]: environment
update module.tub_cut.aws_s3_bucket_lifecycle_configuration.results: rule
```

**The steps, in order. None is on a Wednesday.**

1. The coach has approved the pages (ac8), and says yes to the last three new sentences and the two policy texts. Then the merge, `--partial`.
2. Dev: `site_use_plan dev`. The PM reads the lines and the file, the same day.
3. Dev: `site_use_apply dev`, and then dev's tub from the same commit.
4. Dev: the runbook's check with a made-up debater, about ten minutes. It measures a cold write and a warm one.
5. The promotion to `main`. Turn prod's cutting off.
6. Prod: `cutting_access_plan prod` (ten lines) if the nine were never applied, or `site_use_plan prod` (five) if they were. The PM reads it, the same day.
7. Prod: that plan's own apply, and then prod's tub.

The worker isn't deployed for this task. Until an environment's apply, `tub users remove` refuses there and changes nothing, and `disable` works.

## Reads and writes, from the tests

**The page makes 3 reads** for 15 debaters, 30 days and the team's months: `test_the_page_makes_three_reads_for_15_debaters_and_30_days_and_no_scan`. An
answer cut off at 1 MB takes one more for each further part.

**Writes,** from `test_what_an_action_counts_and_how_many_writes_it_makes`:

| Action | Writes |
|---|---|
| A sign-in, or a first sign-in with the authenticator | 3 |
| A search, one that finds nothing, a page loaded again, or a changed filter | 2 each |
| A card opened | 2 |
| A card's copy, or a cut's | 2 |
| A card added to the cart | 2 |
| A download of any number of cards, or a cut's file | 2 |
| The next page, *First page*, *Back to results*, a page fetched ahead, a search with no words, a refused download, a card that isn't there, a cut's page, a landscape page | 0 |

## How each ruling was met

| Ruling | What was built | What holds it |
|---|---|---|
| **A.** Waits | A page waits up to 0.25 seconds and a sign-in up to 1. An error, or two slow writes in a row, stops the counting for 60 seconds. The connection opens on a thread of its own as the function starts, with no call to AWS's API and no new permission | `test_usage_counting.py`; dev's check, step 5 |
| **B.** A write given up on | It is sent once, and its error stays on its own thread. **There are 4 threads and no queue:** when all 4 are busy, the next count is dropped at once. Each write has 1 second to connect, 1 to answer, and one try | `test_a_count_that_was_given_up_on…`, `test_counts_that_hang_do_not_pile_up` |
| **C.** The day first | The month is written only when the day took the count. The guide and the module's docstring say the two may differ | `test_a_cart_past_its_day_and_a_removed_accounts_session…` |
| **D.** Marks and expired items | Neither is a row | `test_a_row_is_a_debater_of_the_last_90_days…`, the contract test of a removed account |
| **E.** A changed filter | It counts, and the guide says so by the Back button | "a changed filter" in the table of actions |
| **F.** A cut-off answer | The reads follow DynamoDB's next page | `test_a_read_of_usage_counts_that_was_cut_off_goes_on_from_there` |
| **G.** Prod's plans | Two exact lists. `v1-e42-t29`'s own two functions are gone, because its two changes ride in either plan | `test_cutting_access_runbook.py`, `test_tub_cut_runbook.py` |
| **H.** Before the apply | `remove` refuses, changes nothing and names the runbook's section. `disable` works | `test_before_an_apply_remove_changes_nothing…`, `test_the_section_a_refused_remove_names_is_in_the_runbook` |
| **I.** Not saying more than is true | Without `TUB_ACTIVITY_TABLE` there is no section and no sentence, and the page is not found | `test_the_section_and_the_debaters_sentence_are_there_only_while_the_function_counts` |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-coach-page-shows-usage` | Done | Its acceptance command: `pytest packages/debate_core/tests packages/debate_api/tests -k "usage or coach or tub"`, less slow and live → 1,226 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each count goes up by the right number | PASS | `pytest packages/debate_api/tests/test_usage_counts.py` → 33 passed, 23 of them the actions above. Red first |
| ac2: a count that can't be written stops nothing | PASS | `test_when_the_counts_cannot_be_written_every_answer_is_the_same`, with a store that refuses and one that hangs; in Chromium, the cart works when its request fails |
| ac3: no card, search or article in a counter, request, log or audit record | PASS | `test_nothing_a_debater_does_puts_a_card_or_a_search_in_the_counts_the_audit_or_the_log`; `test_adding_to_the_cart_sends_one_request_that_says_nothing_and_works_without_its_answer` |
| ac4: the page's rows and months, with no coach in them | PASS | `test_usage_page.py` → 7 passed; `test_the_page_has_a_row_for_each_debater_and_the_teams_months` |
| ac5: only a coach, and audited first | PASS | `test_exposure.py`, `test_coach_cut_pages.py` (both list the page); `test_the_page_of_usage_is_recorded_first_and_the_record_holds_no_count_and_no_debater`; without the record there is no page |
| ac6: 90 and 400 days, and `tub users remove` | PASS | `test_each_usage_item_holds_a_number_or_a_day_and_ends_90_or_400_days_after_it_began`; `test_a_removal_erases_the_accounts_counts_alone_and_an_open_session_cant_bring_them_back` |
| ac7: the policy, the guide and the draft page | PASS | All in this branch. They say from when it holds. "Requests" and "reviews" are left for `v1-e42-t31` and `v1-e42-t32` |
| ac8: the coach has seen the page and the sentence | PASS | The coach, in this session on 2026-12-30, of the [samples](#sample-pages): "I approve the look of each of the pages as the coach." |

## Checks

- **The affected set, once:** `scripts/affected_tests.py --run --slow` under `hard_stop.py 600` ran to its end: 324 test files, 9,989 passed and 1 failed, then 107 slow
  tests passed and 1 failed. **Both failures were old tests that this task had to change,** and they are fixed:
  - `test_the_matrix_covers_every_route_the_app_serves` wanted rows for the two new routes. It has them now, so each is asked for with every kind of session.
  - The Chromium journey expected *Back to results* without its new mark, `again=1`.

  Then, by name: the matrix file → 727 passed, the journey and the cart test → 2 passed, and every file with a new test but the one in Chromium → 1,305 passed. Only tests changed after
  the affected run, so it was not run again.
- **Left to the pull request's CI:** 63 test files with 597 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file there changed.
- **Static:** `ruff check`, `ruff format --check`, `pyright` (whole project, 0 errors), `lint-imports` (24 kept), `check_thin_handlers.py` (101 handlers),
  `validate_specs.py`, `check_links.py` and `check_command_blocks.py` all pass.
- **Terraform, offline:** `terraform test` in `evidence_search` → 31 passed; `fmt`, `validate` for dev and prod, and `tflint` pass.
- **In Chromium:** the usage page is in the walk of every page at three screen sizes, with a 60-letter username → 20 passed. The new cart test passes.

**Shown failing first.** With hollow versions of the new code, the tests failed on their assertions: 23 of 35 in the API, 19 of 21 for counting and the page, 4 of 11 for the
table, and 44 of 60 for the removal and its command. **Mutants:** 21 in Python and 4 in the Terraform (no `Null` test, a scan, the team's
months for `remove`, no `ReturnValues`), and all 25 were caught. One of the 21 first crashed instead of misbehaving, and was redone.

## Files changed

- **`debate_core`:** what a count is, the counting and its limits, the page's rows, the table's adapter, the removal, and the new audit action. A fake and a contract suite for the store.
- **`debate_api`:** the calls that count, `POST /cart/added`, `/coach/usage`, the section and the sentence, and the setting `TUB_ACTIVITY_TABLE`.
- **`debate_cli`:** `tub users remove` erases the counts.
- **`infrastructure/modules/evidence_search`:** the table and two statements.
- **Docs:** the runbook for the cut worker, two other runbooks, ADR-0019, policy 1.35, the guide, the draft site page, the audit record's schema and the dated amendment in this task's spec.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 167 cases, 131 more than before | 36 cases: 26 are one removal test whose steps have new numbers, and 10 were replaced | About 10 seconds of test time, and 2 in Chromium. Run together, 4 at a time, the files take 14 seconds |

More than 25, because removals and access control keep thorough tests. 28 are the access matrix for the two new routes, 12 are the CSRF refusals that every form of the
site gets, and most of the removal's are the same removal stopped at each of its steps. 23 are the one table of actions above. I wrote 32 new test functions.

## Deviations from the spec

- **Files outside the listed packages:** `docs/data/tub-audit-record.schema.json` (ruling 7), and `tests/docs` and `tests/scripts`, which test the runbook (ruling G).
- **"Waits for a counter"** is read as the PM ruled. The amendment is in the spec, dated 2026-12-30.

## Decisions and assumptions

- **The app's log gets three new lines for each new copy of the function:** how long the connection, the first write and the second took. They name nobody and no
  action. Dev's check reads them, and they stay on afterwards, so prod can be checked in the same way.
- **A removed account leaves a mark for two days:** its opaque id and an expiry, with no count and no username. Without it, an open session could start the counts again.
- **A connection unused for 20 seconds is not used again,** because the other end may have closed it while Lambda had the function frozen. The number is my choice.
- **The cart's answer sets no cookie.** It could otherwise arrive after *Sign out* and sign the browser in again.
- **Not measured:** whether opening the connection slows a cold start, and how long a real write takes. Dev's check gives the second.
- **The cost, about $0.11 a month,** is the proposal's estimate, from a list price I did not look up.

## Operator follow-ups

The [steps above](#the-plans-and-the-operators-steps), from the runbook. Nothing is to be applied before the merge.

## Follow-up work

- **For the PM:** `v1-e42-t31`'s spec says "a table of their own". Its requests go in this table, under partitions of their own, and it adds its own statements.

## Questions for the PM

1. **Does the coach approve the [last three new sentences](#every-new-sentence-for-the-coach) and [the two policy texts](#the-two-policy-texts-for-the-coach) as they are?** The pages' look is approved. I recommend yes. Each is
   short, and says only what the code does.
2. **May the three timing lines stay in the app's log after dev's check?** I recommend yes. They cost three lines for each new copy of the function, and prod's first slow
   write would otherwise leave no figure.

## The proposal of 2026-12-29

**The PM accepted this at `7c461dc`, with rulings A to I.** It is kept as it was written, before any code. Where it differs from the sections above, they are right: its line
numbers, its wait for a sign-in and its rule for the 60 seconds are out of date.

### 1. Where the counters live

| | In the table of cuts | A table of their own | One table shared with `v1-e42-t31` |
|---|---|---|---|
| Can the cut worker reach it? | **Yes.** Its role reads and updates every item, so it could read each username and change each count | No | No |
| New permission for the tub | A query of the table. Its updates are already allowed | An update and a query | The same |
| Tables in the end | 1 | 3 | 2 |

**I recommend the shared table,** `debate-<env>-tub-activity`, and **this task first.** This task makes the table. `v1-e42-t31` then adds
its own kinds of item and its own permissions, and doesn't change the table. If `v1-e42-t31` were built first, it would make the same table.
Every choice needs one Terraform apply in each environment. That spec says "a table of their own, for requests and reviews", so the PM would amend that sentence (question 1).

The table is on demand, has no index, stream or backup, and deletes an item at its `expires_at`. Its keys are `pk` and `sk`, as in the table of cuts.

| `pk` | `sk` | Holds | Expires |
|---|---|---|---|
| `USAGE#DAYS` | `DAY#2026-12-29#<account>` | One debater's six counts for one day | 90 days after that day began |
| `USAGE#DEBATERS` | `<account>` | The username, and the day of the last sign-in | 90 days after that day began |
| `USAGE#TEAM` | `MONTH#2026-12` | The team's six counts, and the first day counted. No name and no account | 400 days after the month began |

`<account>` is the opaque id. The username is in one item only. Days and months are Chicago's, as for cuts.

### 2. How the page finds the debaters

**It makes 3 reads for 15 debaters, 30 days and the team's months.** Each asks for one `pk`, so nothing is scanned and no account is listed: the 15 items of
`USAGE#DEBATERS`, at most 450 of `USAGE#DAYS` from the last 30 days, and at most 14 of `USAGE#TEAM`. The largest answer is about 70 KB by my estimate, and
DynamoDB gives up to 1 MB at once. *What debaters cut* makes 573 reads for 15 debaters and a coach.

A debater whose name could not be written at sign-in is missing until the next sign-in, and then appears with every count.

### 3. What is counted, and where

One service in `debate_core` does the counting. For a coach it writes nothing, so a coach's own use is in no row and no total. Paths are under `packages/debate_api/src/debate_api/`.

| Count | Where | Goes up by |
|---|---|---|
| Sign-ins | `routes.py:234`, the callback, once there is a session. `routes.py:290`, once the authenticator page has made one | 1 |
| Searches | `search_pages.py:427`, beside the audit's `searched` record | 1 |
| Cards opened | `search_pages.py:484`, after the audit record is written | 1 |
| Copied | `search_pages.py:527`, after the audit record. `cut_pages.py:227`, a cut's own copy | 1 |
| Added to the cart | `static/app.js:304`, once the browser has kept the card. It calls a new route ([5](#5-the-carts-request)) | 1 |
| Downloaded | `download.py:178`, once the file is built. `cut_pages.py:243`, a cut's own file | The cards in the file |

| Case | Counts? | Are the approved words still true? |
|---|---|---|
| A page loaded again | Yes, a card or a search. No for a sign-in, whose answer works once | Yes: "Opening the same card twice counts twice" |
| *Back to results* and *First page* | No. Both links get a mark, `again=1`, and a search with it is not counted | Yes, because of the mark. Without it, one search and five cards would count as six searches |
| The browser's own Back button | Yes, if the browser asks the site again. The server can't tell | **Not quite,** for searches |
| A page the browser fetched ahead | No, when the browser says so in its `Sec-Purpose` header. The site asks for none | Yes. If the debater then opens that page, the count is one too low |
| A card opened from a link someone sent | Yes | Yes |
| A search with no words, or with nothing that can be searched for | No: no search ran | Yes |
| The next page of a search's results | No: it is the same search | Yes |
| A page that was refused, not found or not recorded in the audit log | No | Yes |
| A refused download | No. If the debater drops the refused cards, only the cards in the file count | Yes |
| A cut's own copy and download | Yes, 1 each | Yes: debaters are told "how many cards you … copy and download", with no exception |
| A cut's own page | No. It loads itself again when a cut ends, so the count would be wrong | **Not quite,** see below (question 3) |
| A card taken out of the cart | Nothing is subtracted | Yes: "Added to the cart" |

### 4. A counter never holds up a page

**The write has to finish before the answer goes out.** Lambda may freeze the function once it has answered, so a write left running, or work done "after the
response", may be lost. So the page waits, for a short, fixed time:

- **At most 0.25 seconds for all of a page's count writes together.** They run on a thread of their own, and the page goes out when the time is up.
- **After one failed or slow write, that copy of the function doesn't count for 60 seconds.** So if DynamoDB is down, a debater doesn't wait on every page.
- **One try, never a second,** which could count twice. So a count can be a little low.
- **Any error is caught.** The log gets one line that a count was not written, with no name, id or number.
- **A tub without the new setting** works as today, and shows neither the section nor the debaters' sentence.

I expect a normal write to take about 10 milliseconds. That is a guess, to be measured on dev. The cart never waits: it shows "Added to the cart." and then
sends its request, and ignores a failure.

The spec forbids "a page, the cart or a download that waits for a counter". Read strictly, Lambda makes that impossible without losing counts (question 2).

### 5. The cart's request

- **Address:** `POST /cart/added`, for a signed-in session.
- **What it holds:** nothing. The body is empty, and a request with a body is refused. So there is no place for a card.
- **The check:** the site's own, unchanged (`access.py`, `state_change_refusal`): the session's CSRF token, the site's own `Origin`, and
  `Sec-Fetch-Site: same-origin`. `app.js` also sends the hash of the empty body, as it does for *Sign out*.
- **A script:** another website can't send it. A debater's own script can, but it raises only that debater's own count, and the count stops at
  **200 a day**, by a condition in the same write. A full cart is 8 cards. Ten thousand such requests cost about a cent.

### 6. Permissions, applies and deploys

The same in dev and in prod, each on its own table. Each statement names the kinds of item it may touch, as those on the table of cuts do.

| Who | Statement | Actions | Items |
|---|---|---|---|
| The tub | Count what debaters do | `dynamodb:UpdateItem` | The three `USAGE#` kinds |
| The tub | Read the counts for the coach's page | `dynamodb:Query` | The same three |
| `TubAccounts`, for `tub users remove` | Erase a removed account's counts | `dynamodb:DeleteItem`, `dynamodb:UpdateItem`, returning nothing | `USAGE#DAYS` and `USAGE#DEBATERS`, never the team's months |
| The cut worker, `TubDeployer` | None | | |

The tub can't scan the table or delete from it, and gets no permission to read the audit log. `tub users remove` needs the update for the marks in
[part 8](#8-how-counts-end) (question 6).

**Two applies, one in each environment, each before that environment's tub deploy.** Today's tub ignores the new setting. I expect
`1 to add, 4 to change, 0 to destroy`: the table; the tub's role and its one new setting; and the `TubAccounts` policy and its description. The
real plan decides, and the PM reads it the same day, never on a Wednesday. In prod it can share a plan with `v1-e42-t29`'s, if one promotion carries
both. The worker isn't changed, so this task doesn't need it deployed.

**Between the merge and an environment's apply, `tub users remove` from the new code is refused there** and changes nothing. `disable` still
works. The runbook will say so.

### 7. What it costs

A sign-in is 3 writes: the day, the name and the month. Each of the other five is 2: the day and the month. Every other page, and any page of a coach's, is 0.

**A busy day** of 15 debaters, each with 2 sign-ins, 30 searches, 60 cards opened, 20 cart adds, 15 copies and 3 downloads, is 262 writes a debater and
**3,930 in all**. Thirty such days are about 118,000 writes, or $0.07. The cart's requests and the extra milliseconds add about $0.04. So it is **about $0.11 a
month** if every day is busy. The usage is made up, and the prices are AWS's list prices as I know them ($0.625 for a million writes), not looked up today.

### 8. How counts end

- **By time.** The end date is counted from the *start* of the day or month, so no count is ever older than 90 or 400 days. DynamoDB may take a few days
  to delete an expired item, and the page leaves it out in the meantime.
- **By `tub users remove`.** The command's first step deletes the account's oldest day, which is already past its end, so a missing permission stops the removal
  before anything changes. Once the account is signed out and disabled, and no cut is running, it replaces today's item, tomorrow's and the name's with an empty
  "removed" mark, and deletes the other days by their keys, back to 100 days ago. A mark holds no count and no username, and expires after two days.
- **While the debater is signed in.** An open session can last 5 more minutes. A count is written only where there is no mark, so that session can't bring the counts
  back. Tomorrow's mark covers midnight.
- **Stopping halfway is safe:** running the command again repeats the steps. The team's months keep their totals, which have no name.

### 9. "Last sign-in" is a day

The item holds `2026-12-29` and no time, and the page shows "Dec 29", as *Last cut* does. The item's end date gives no time away either.

### 10. Which sentences are true, and when

**True after this task,** in an environment from the day its tub is deployed:

- **The policy:** the whole "Usage counts" paragraph, and "Removing a student's account erases their counts. None of them is sent to an AI model or put in a log."
- **The debaters' sentence,** on the search page and on *Your account*. Only students see it: to a coach, "Your coach can see" is wrong.
- **The guide:** both sentences above, how to open the page, what each column counts, and that `remove` erases the counts too.
- **The draft Students and AI page:** "The tool also counts how often each debater uses it. The coach can see this." The page stays a draft.

**These wait:** the word "requests" in the policy's last sentence and in the draft page, and the policy's "Feature requests", for `v1-e42-t31`. "Reviews", the policy's
paragraph on them, and "Requests and reviews" whole, for `v1-e42-t32`.

The policy also needs two things nobody has approved: a sentence that says from when this holds, as version 1.30 has, and a row in the Retention table (question 7).

### Approved words that are not quite true

| The words | Why not quite | What I suggest |
|---|---|---|
| "how often you … search" | The browser's Back button can run a search again, and it then counts again | Keep. Say it in the guide |
| "The last 30 days" | In the first month there are fewer days than that | One more line at the top, for the coach to approve: "Counting started January 12, 2027." It would go away after 30 days (question 5) |
| "how many cards you open" | A cut's own page isn't counted. *What debaters cut* shows the cuts | Keep. Say it in the guide |
| "copy" | It counts *Copy card* being pressed and answered. Text selected by hand isn't counted, and a copy that the browser then refuses is | Keep |
| "A debater who hasn't signed in for 90 days is not listed" | A debater who is signed in on the day of the deploy is missing until the next sign-in, 12 hours later at most | Keep |
| "None of them is … put in a log" | True of the counts. But the audit log already records each search, card opened, copy and download, by account id, for 400 days, and a removal doesn't erase it | Keep: gate item 4 says it. But a parent could read more into these words |

### 11. Tests, and what the coach looks at

About 30 test cases, shown failing first:

1. Each action raises its own count by the right number and no other, and the cases above that must not count don't.
2. With a store that fails, and one that hangs, each sign-in, page, copy, download and cart request gives its normal answer within the limit.
3. After a walk through the whole site, no counter, request, log line or new audit record holds a card, a search or an article.
4. The page's rows, days, months and end dates, with no coach's use in them, and its number of reads.
5. Only a coach opens the page, and without its audit record there is no page.
6. A removal erases the counts, and an open session can't bring them back.
7. In Chromium, adding to the cart sends one empty request, and works when that request fails.
8. In Terraform's tests, each permission above and nothing more, and none for the worker.

**The coach looks at,** made from made-up counts: the Coach page's new section; the usage page with 15 debaters, and with none; and the debaters' sentence on the
search page and *Your account*, on a computer and on a phone.

### The questions, all answered on 2026-12-30

1. **Do the counters share a table with `v1-e42-t31`, with this task built first?** I recommend yes. The PM would amend "a table of their own" in that spec.
2. **May a page wait up to 0.25 seconds for a count, and then go out without it?** I recommend yes, and reading "waits for a counter" in the spec as "waits longer than
   that". The other choice is to wait for nothing and lose an unknown share of the counts.
3. **Do a cut's own copy and download count, and its page not?** I recommend yes. Leaving all three out would make the debaters' sentence less true.
4. **May *Back to results* and *First page* carry a mark so that they don't count as searches?** I recommend yes. The audit log's own `searched` record stays as it is.
5. **Should the coach be asked for "Counting started January 12, 2027."?** I recommend yes, for the page's first 30 days. The date would be read from the counts.
6. **May `tub users remove` get two actions in its one statement?** I recommend yes. With the delete alone, an open session could leave a day's counts behind for 90 days, under an
   id that no longer names anyone.
7. **May this task's pull request add a "from when" sentence and a Retention row to the policy, and change `docs/data/tub-audit-record.schema.json`?** I recommend yes. I
   would bring the two policy texts with the build. The schema is outside the listed packages, but a test holds it to the code, and opening the page needs a new audit record.
8. **Is 200 a day the right stop for the cart's count?** I recommend yes: it is 25 full carts.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, partial. The code and the report were read against rulings A to I, and all nine are met. Joined with dev at d3e9054, the PM ran every fast test of the API, the tub, the cut jobs, the command line's commands and the docs: 3,435 passed and one failed, an IPv6 test that fails in the PM's container on dev too. Of the API's slow tests 93 passed, and three keyboard tests failed that fail there without this change. The PM planted 22 faults in the counting, the page, the table, the removal and the cart's request, and the tests caught all 22. Terraform's tests were not run by the PM: the pull request's CI runs them.

Rulings. (1) The coach's yes to the last three new sentences and the two policy texts comes before the merge. The PM changes none of the five. (2) The three timing lines stay in the app's log after dev's check: they name nobody and no action, and prod's first slow write would otherwise leave no figure.

It merges with `--partial`. What is left is the operator's: the apply, the tub and the check in dev, and then prod's. The merge holds nothing up. The small dev deploy of 2026-12-31 takes the commit before this one, because this one needs its apply first.
