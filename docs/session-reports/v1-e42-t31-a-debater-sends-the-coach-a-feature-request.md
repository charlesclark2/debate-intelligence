# Session report: v1-e42-t31-a-debater-sends-the-coach-a-feature-request

| | |
|---|---|
| Task | `v1-e42-t31-a-debater-sends-the-coach-a-feature-request` — A debater can send the coach a feature request, and the coach can post it on GitHub |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t31-a-debater-sends-the-coach-a-feature-request.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t31-a-debater-sends-the-coach-a-feature-request.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t31-a-debater-sends-the-coach-a-feature-request` |
| Session status | PARTIAL: a proposal only, waiting for the PM's ruling. No code is written <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is the [proposal](#the-proposal) the spec asks for, and [twelve questions for the PM](#questions-for-the-pm).** Nothing is built, applied or posted.

- **Posting once** rests on one conditional write before the call. Each press says which try it is, so a second press, also from another window, sends nothing.
- **Nothing in a post is a link or a mention.** The text goes out as a code block, and every `@`, `#` and web address in it is also broken by a space.
- **Two things the approved plan doesn't say.** People who watch the repository are told of any new issue, whatever its text says. And an issue stays on GitHub after its request is deleted here.
- **One apply in each environment, before its tub.** In prod it can share `v1-e42-t30`'s plan.

I recommend building it whole. Questions 1 to 5 change the design, and 6 to 12 are words, scope and order.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `a-debater-sends-a-feature-request` | Not started | Waits for the PM's ruling on the proposal |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 to ac10 | NOT RUN | Nothing is built. This session stops at the proposal |
| `Feature requests checks pass` | NOT RUN | The same |

## Files changed

This report only. The files the build would change are in [part 10](#10-the-files-and-the-open-tasks-that-share-them).

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None yet. Question 11 names files the build needs that are outside the spec's packages.

## Decisions and assumptions

They are in the proposal, and those that need a ruling are among the questions.

## The proposal

"Counted" means read from the code, the Terraform or a run. "Estimated" means my judgement. The limits marked "chosen" are mine to propose.

### 1. The items

Three kinds, in `debate-<env>-tub-activity`. The table itself doesn't change.

| `pk` | `sk` | Holds | Expires |
|---|---|---|---|
| `REQUESTS` | `<time sent, UTC>#<random id>` | The words, the account's opaque id, the username, whether it is done, and the posting fields of [part 3](#3-posting-once) | 365 days after it was sent |
| `REQUESTS#OF#<account>` | The same as the request's | Nothing. It lets a removal find an account's requests without reading one | The same day |
| `REQUESTS#DAYS` | `DAY#2026-12-30#<account>` | How many were sent that day, or a removed account's mark | 2 days after that day |

- **Newest first, with no scan.** The coach's page asks for one `pk`, `REQUESTS`, backwards, 50 at a time (chosen), with a link to older ones. That is 1 read. A request past its year is left out, even if DynamoDB hasn't deleted it yet.
- **Five a day.** One transaction adds 1 to the day's count and writes the two other items, or does none of it. Its condition is that the count is under 5. If two sends arrive together at 4, DynamoDB makes one, and the other is refused with the approved sentence. The day is Chicago's, as for cuts. Deleting a request doesn't give the send back.
- **Sizes** (chosen): 2,000 characters for a request, 200 for a title and 4,000 for the edited text.
- **Only debaters see the form.** A coach would be writing to themselves.
- **The address of a request** in the coach's pages is its time and random id, with no account in it.

`v1-e42-t32` can use the same pattern under `REVIEWS`, with no change to these keys.

### 2. The permissions

The same in dev and in prod, each on its own table, except for the key. `v1-e42-t30`'s two statements stay as they are.

| Who | Actions | Items or resource | Why |
|---|---|---|---|
| The tub | `dynamodb:Query`, `PutItem`, `UpdateItem`, `DeleteItem` | `REQUESTS` | List, send, mark or post, delete |
| The tub | `dynamodb:PutItem`, `DeleteItem` | `REQUESTS#OF#*` | Written and deleted with its request |
| The tub | `dynamodb:UpdateItem` | `REQUESTS#DAYS` | The count of five |
| The tub, **prod only** | `ssm:GetParameter` | `/debate-prod-tub/github-key`, added to the list of its own parameters | Read the key at a press |
| `TubAccounts`, for `tub users remove` | `dynamodb:Query`, `DeleteItem` | `REQUESTS#OF#*` | Find the account's requests. These items hold no words |
| `TubAccounts` | `dynamodb:DeleteItem`, answering with nothing | `REQUESTS` | Erase them |
| `TubAccounts` | `dynamodb:UpdateItem`, answering with nothing | `REQUESTS#DAYS` | Mark the account, so that an open session can send no more |
| The cut worker, `TubDeployer` | None | | The worker's role names the table of cuts alone |

- **One gap, which the table of cuts has already:** a delete written by hand with `TubAccounts`, whose condition fails, can answer with the item. AWS has no condition against that. No command here sends one.
- **The removal's order:** ask for the account's requests first, which changes nothing and stops the removal if the permission is missing. Later, mark the account's day, then delete each request, and its finder last.
- **Before an environment's apply,** the tub has no `TUB_FEATURE_REQUESTS` setting. It then shows no form, no link and no section, and the pages are not found. `tub users remove` from the new code refuses there and changes nothing, and `disable` works. This is `v1-e42-t30`'s pattern.
- **To check on dev:** that these conditions hold inside a transaction. Offline tests can show a policy's text, not AWS's answer.

### 3. Posting once

Each request has a state and a number of tries, and the draft's form carries the number it was opened at. **The site posts only if one write succeeds:** "set the state to *posting* and add 1 to the tries, if the tries are still the form's number, and it is neither posted nor being posted".

1. **Before the call:** check the title and text, read the key, write the audit record, then make that write. If any of them fails, nothing is sent. The write is sent once, and if its own answer is lost the site doesn't call GitHub.
2. **The call,** once.
3. **After it:** save *posted* and the issue's number, or *not posted* with the tries put back, or *not known*. If this save fails, the page still tells the coach what GitHub said, and the request stays at *posting*. After 60 seconds that counts as *not known*, because the function can't run past 30 (counted).

| State | How it got there | What a press does, from any window |
|---|---|---|
| Not posted | New, or GitHub refused it | Posts. Two presses at once: one wins the write, the other sends nothing |
| Posting, under 60 seconds | A press is under way | Sends nothing, and says it is being posted (new words) |
| Posted | GitHub answered with a number | Sends nothing, and says "Posted as issue 1300." |
| Not known | No clear answer | From the same window, or one opened earlier: sends nothing, and shows the approved warning again. From a draft opened since, which shows the warning on top: posts |

**What counts as which answer:**

- **Posted:** a 201 with an issue number.
- **Refused:** any other answer from 300 to 499, except 408. That includes a redirect, which the site doesn't follow.
- **Not known:** everything else. That means a 5xx, 408, no answer in time, a broken connection, or a 201 the site can't read.

**After a lost answer** the site does nothing by itself. The coach looks at the repository's newest issues. If it is there, the coach presses "Mark as done". If not, the coach opens the draft again and posts. Their edits are not kept, so the first window is the place to copy them from.

**If the browser gets no answer from the site,** today's script says "Check the connection and try again." On this form it would show the approved "GitHub didn't answer…" sentence instead.

Deleting a request, or removing its debater, during a post is safe: every later write needs the request to exist, so nothing comes back.

### 4. The text

**What is posted.** The title and the text, and no label or other field. Both are treated when the draft opens, so the coach sees the result, and again at the press:

| In the text | Posted as |
|---|---|
| `@name`, `@org/team`, `a@b.org` | `@ name`, `@ org/team`, `a@ b.org` |
| `#12`, `owner/repo#12`, `GH-12` | `# 12`, `owner/repo# 12`, `GH- 12` |
| `https://example.org`, `www.example.org` | `https:// example.org`, `www. example.org` |
| 7 or more letters and digits that could be a commit's id | In groups of 6 |
| Hidden and control characters | Taken out |
| Markup of any kind | Left as typed, because the whole text is one code block. Its fence is longer than any run of backticks inside. Lines are wrapped at 90 characters |

A title can't be a code block, so it gets the same spaces, one line, and `'` for each backtick.

**How I know that it holds:**

- **GitHub's documented forms all need the parts to touch:** a mention is "@ plus their username or team name", and a reference is "`#` and issue or pull request number" ([mentions](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax), [links](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/autolinked-references-and-urls), read 2026-12-30).
- **A code block is literal:** "The content of a code fence is treated as literal text, not parsed as inlines" ([GitHub's Markdown specification](https://github.github.com/gfm/), read the same day).
- **The pages don't say that a mention inside a code block notifies nobody,** or how a title treats one. That is why the spaces are there too.
- **I tried the rule in a throwaway script, outside the repository:** 50,000 made-up texts, 40,576 of them with a live form in them. After the rule none had one, and a Markdown parser saw one code block each time (counted). This tests the rule, not GitHub.
- **Before the first real post,** the coach can paste a sample into a new issue on GitHub and look at **Preview**, without submitting it. The sample would name the coach's own account and a real issue number, so that a live link would show.

**What it can't stop.** GitHub says of this call: "This endpoint triggers notifications." Whoever watches the repository is told of each new issue, as of any other. The approved words promise only that no mention does it (question 4).

**What keeps a username or a date out of the draft:**

- The function that makes the draft is given the request's words and nothing else, so it has no username, time or id to use.
- "Title" starts empty.
- If the debater typed their own username, the draft has "…" in its place (question 5).
- A name or a date typed any other way is the coach's to take out. The approved line above the requests says so.

### 5. The key

**The smallest permission GitHub offers for this is Issues: Read and write, on this one repository.** I found no "create only" choice: its list puts creating an issue under write access ([permissions](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens), [tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens), read 2026-12-30). Two limits of that:

- **The key could do more than the site does:** change and close issues, comment, and change labels and milestones. The site has one call and no code for the others.
- **"Tokens always include read-only access to all public repositories on GitHub."** Anyone can read those without a key. It can write to no other repository.

| | |
|---|---|
| Where it is | `/debate-prod-tub/github-key`, a SecureString beside the cookie keys. Terraform makes it with a placeholder and never reads it back |
| Who can read it | The tub's function. The operator's administrator sign-in can too, as with every secret in the account |
| When it is read | At each press, so a new key needs no deploy, and a missing one can't stop the site |
| How it stays hidden | It is kept in a type that prints as a placeholder, like the authenticator's secret. An error names the step and GitHub's status alone, never a header or an answer's text |
| With the placeholder still there | Nothing is sent, and the page shows the approved "GitHub refused it…" sentence. That isn't quite true, but the key is what the coach has to fix |

**Prod alone has one,** held in two places. Terraform makes the parameter, its permission and its setting only where the environment is `prod`, as it does for prod's read of dev. And the app builds the real caller only in `prod`; anywhere else it builds the stand-in, whatever the settings say.

**The stand-in** makes no call and answers "issue 1300". A title that starts with "refuse" or "silence" gives the other two answers, so the coach can see all three on dev. Tests of the real caller use a made-up connection, and the test run already blocks the network.

**Once a year, about 5 minutes of the coach's time (estimated):**

1. On GitHub: Settings, Developer settings, Fine-grained tokens, Generate new token. Expiration: 366 days, the longest a dated key can have.
2. Only select repositories: this one. Permissions: Issues, Read and write.
3. Store it with the runbook's function, which shows nothing of it.
4. Delete the old key on GitHub.

GitHub also removes a key that hasn't been used for a year. The pages I read don't promise a reminder before one ends, so the runbook would say to put it in a calendar. To withdraw the key at once, the coach deletes it on GitHub.

### 6. The outside call

- **One address,** fixed in the code and not a setting: `https://api.github.com/repos/<owner>/debate-intelligence/issues`. The owner's name is already in the repository's own files.
- **The wait:** 12 seconds in all, for the name lookup, the connection and the answer (chosen). GitHub stops a request itself after 10 seconds ([its troubleshooting page](https://docs.github.com/en/rest/using-the-rest-api/troubleshooting-the-rest-api), read 2026-12-30), so 12 usually hears its answer. The function's own limit is 30 (counted).
- **No redirect is followed,** no second try is made, and at most 64 KB of the answer is read.
- **What is sent:** the title, the text, the key, a fixed program name and GitHub's API version, `2026-03-10`. Nothing about a debater or the coach.
- **Meanwhile** the button is disabled, as on every form of the site, and the form says "Posting to GitHub…" (new words).

### 7. The words

**The approved words are used as they are.** The debater's page has the question, the paragraph under it, "Send to your coach", and the two answers. The coach's pages have the line on GitHub, the buttons, the two field names and the three answers. "5" and "1300" come from the code's limit and from GitHub.

**The coach's line until `v1-e42-t32` is live:** "Requests. What debaters asked for."

**New, and for the coach to approve:**

| Words | Where |
|---|---|
| "Request a feature" | The menu's link and the page's heading |
| "Type your request first, in up to 2,000 characters." | An empty or too long request that got past the browser |
| "Your request wasn't sent. Try again in a minute." | A send that failed |
| "No requests yet." / "Done" / "Older requests" | The coach's list |
| "Delete this request? You can't bring it back." | Asked once, before a delete |
| "The requests can't be opened right now. Try again in a minute." | The list, when it can't be read or its opening can't be recorded |
| "Posting to GitHub…" | While the site waits |
| "This is being posted now. Load the page again in a minute." | A second press during a post |
| "Nothing was posted. Try again in a minute." | The site's own table or log failed before the call |
| "Type a title and a text first." | An empty draft |
| "Removed debater.2027. Its cuts, counts and requests are deleted. Any open session ends within five minutes." | `tub users remove` |

**The policy, version 1.36.** 1.35 is the newest on `dev`, and nothing in the repository claims 1.36 (counted). It has the approved "Feature requests" paragraph word for word, and these three, which are new:

> Removing a student's account erases their counts and requests. None of them is sent to an AI model or put in a log.

> **From when (version 1.36).** The rule on feature requests, and their row in Retention, hold in an environment from the day the tub with `v1-e42-t31` is deployed there. No request can be sent there before that day.

> **A student's feature request (E42).** One year from the day it was sent, or until a coach deletes it. After that nobody can see it, and it is erased within days. Removing the student's account erases it sooner. An issue that a coach posted from it stays on GitHub, without the student's name. *How it ends:* Expiry, automatically; a coach; `tub users remove`.

**The draft Students and AI page:** "The tool also counts how often each debater uses it, and keeps the requests they send us. The coach can see these." It is the sentence approved for `v1-e42-t32`, without "and reviews".

### 8. The order

**The same in dev and in prod: the merge, the apply, the key (prod only), then the tub.** The worker isn't deployed for this. None of it is on a Wednesday.

**The plans to expect** (estimated from the Terraform, not from a real plan):

| Where | Plan | Lines |
|---|---|---|
| Dev, after `v1-e42-t30`'s apply | `0 to add, 4 to change` | The function's policy and settings; the `TubAccounts` policy and description |
| Prod, after `v1-e42-t30`'s apply | `1 to add, 4 to change` | Those four, and the empty key |
| Prod, sharing `v1-e42-t30`'s plan, with the nine older changes applied | `2 to add, 4 to change` | Those five, and the table |
| Prod, sharing it, with the nine never applied | `4 to add, 7 to change` | Today's ten lines, and the empty key |

**Yes, `v1-e42-t30`'s apply can share one plan with this one.** I recommend that in prod only, if one promotion carries both. In dev, `v1-e42-t30` is ready now and shouldn't wait.

**One trap in dev.** If dev's `v1-e42-t30` apply is run after this merges, its function prints the same five lines and says `OK`, though the plan then holds this task's permissions too. So either dev's apply comes before this merge, or the PM reads for both. This task updates the runbook's functions and their test.

### 9. What could be left out

**"Make a GitHub issue" can follow as its own step.** The first part would be the form, the limit of five, the coach's list, "Mark as done", "Delete", the year, the removal and the policy.

- **Alone it is worth most of the idea:** debaters stop asking in person, and nothing is forgotten. The coach can still make an issue by hand, by copying the text into GitHub.
- **It avoids** the key and its yearly renewal, the new outside service, and all of parts 3 to 6. I estimate that as half of the work and most of the risk.
- **It costs** a second task and a second apply in prod. The policy's sentence "have the site post it on GitHub" and the line "GitHub is public…" would wait for it. A post by hand also has none of part 4's protection.

**I recommend building it whole,** because the coach asked for both and approved every word as one. If the coach expects to post fewer than about ten a year, the first part alone is the better trade.

### 10. The files, and the open tasks that share them

About 45 files (estimated), and about 90 test cases, most of them for access, removal and posting once:

- **`debate_core`:** new modules for requests, the post, the text rule and GitHub's caller, with a fake and a contract suite. Changed: `application/tub/removal.py`, `application/tub/audit.py`, and `integrations/cut_jobs/tub_activity.py` for its shared calls.
- **`debate_api`:** a new module and four templates (the form, the list, one request's draft, and a section on `coach.html`). Changed: `routes.py`, `container.py`, `state.py`, `configuration.py`, `pages.py`, `base.html` and `app.js`.
- **`debate_cli`:** `container.py` and the removal's words.
- **`infrastructure/modules/evidence_search`:** `activity_table.tf`, `parameters.tf`, `main.tf`, `pilot_access.tf`, the README and the tests.
- **Docs:** ADR-0019, the policy, the guide, `cut-worker.md`, `evidence-search.md`, the draft page, and the audit record's schema.

**Audited, without the words:** opening the list or a draft, marking, deleting, and posting. A post gets two records, one before the call and one with its outcome. They hold the coach's id and the request's random id, and never the issue's number.

**Open tasks that touch the same files** (from their specs' package lists and text, not from their code):

| Task | What it shares |
|---|---|
| `v1-e42-t32` | Nearly all of it. It follows this one |
| `v1-e42-t24`, `v1-e42-t38`, `v1-e42-t35` | The coach's pages. `t24` also the audit actions, the guide and the runbook. **The spec's list of tasks never to run beside this one lacks `t38` and `t35`** |
| `v1-e42-t21`, `v1-e42-t18` | `routes.py`, the audit actions, ADR and guide |
| `v1-e42-t10`, `v1-e42-t16`, `v1-e42-t20` | `cut-worker.md` and Terraform, most likely in the worker's module |
| `v1-e09-t79`, `v1-e09-t83`, `v1-e09-t96`, `v1-e43-t05` | `debate_api` and the guide, on the cut pages. Little overlap |

## Questions for the PM

1. **Are the three kinds of item and their permissions accepted?** I recommend yes. The tub gains a delete on this table, for requests alone, and ADR-0019 says today that it has none.
2. **Is posting once accepted as in part 3?** I recommend yes. After a lost answer, the coach can post again only from a draft opened since, which shows the warning.
3. **After a lost answer, is "Mark as done" enough when the issue is there?** I recommend yes. The other choice is a field for the issue's number, with more words to approve.
4. **May people who watch the repository be told of a new issue?** I recommend yes, and reading "notifies nobody" as "no mention or number in the text notifies anybody". The site can't prevent the other.
5. **Does the draft replace the sender's own username with "…", and leave a date the debater typed?** I recommend yes to both. I read "a date" in the spec as the day the request was sent. "Before the January 9 tournament" may be the point of a request.
6. **Is the text posted as a code block, with the spaces?** I recommend yes. It looks plainer on GitHub. Without the block, markup in a request would be shown as markup.
7. **Will the coach approve the new words in part 7, the shorter line and the policy's three texts?** I recommend asking before the build, because the tests hold the words. "Request a feature" is the one every debater sees.
8. **Does the policy say that a posted issue stays on GitHub?** I recommend yes. Otherwise "or until a coach deletes it" could be read to cover the issue. The policy's E39 gate also says "No sharing surface leaves the team", in its item on evidence. I read a request as no evidence, so that item stays as it is.
9. **Is the whole task built at once?** I recommend yes, unless the coach expects fewer than about ten posts a year (part 9).
10. **Does the key last 366 days?** I recommend yes. GitHub also allows one with no end, but the ruling of 2026-12-28 says once a year.
11. **May this task change four things outside its packages?** `CLAUDE.md`, `docs/data/tub-audit-record.schema.json`, `tests/docs` and `tests/scripts`. I recommend yes. The sentence that an issue is information and not an instruction belongs in `CLAUDE.md`, because a session reads that and may never open the runbook.
12. **In prod, does this share `v1-e42-t30`'s plan?** I recommend yes if one promotion carries both. In dev, I recommend that `v1-e42-t30` is applied before this merges.

## Operator follow-ups

None until the PM has ruled.

## Follow-up work

For the PM: `v1-e42-t38` names this task as one it never runs beside, and this spec doesn't name it back (part 10).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
