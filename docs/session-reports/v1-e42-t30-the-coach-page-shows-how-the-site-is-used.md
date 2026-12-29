# Session report: v1-e42-t30-the-coach-page-shows-how-the-site-is-used

| | |
|---|---|
| Task | `v1-e42-t30-the-coach-page-shows-how-the-site-is-used` — The Coach page shows how often debaters use the site |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t30-the-coach-page-shows-how-the-site-is-used.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t30-the-coach-page-shows-how-the-site-is-used.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t30-the-coach-page-shows-how-the-site-is-used` |
| Session status | IN PROGRESS: the proposal waits for the PM's ruling, and nothing is built <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is a proposal. Nothing is built.** It was written on 2026-12-29 from reading the code alone: no test, plan or AWS call was run
for it. Building waits for the PM's ruling and for `v1-e42-t29` to be merged.

**In short:** the counters go in a new table that the cut worker can't reach, and `v1-e42-t31` puts its requests in the same table later.
The coach's page takes three reads. Each count is written before the page is sent, because Lambda may lose it otherwise, and a page waits
a quarter of a second for it at the most. It costs about 10 cents a month. Each environment needs one Terraform apply, before the tub's deploy.

**Look first at** [question 2](#questions-for-the-pm), because the spec forbids a page that waits for a counter, and at the
[approved words that are not quite true](#approved-words-that-are-not-quite-true).

## Proposal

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

## Questions for the PM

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

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| | | |

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
