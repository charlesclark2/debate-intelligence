# ADR-0021: Students cut a card on the tub — a worker function, a reservation before every job, a cutting group, and a link from the team website

- Status: Accepted
- Date: 2026-12-17; accepted 2026-12-17 by the PM
- Deciders: Charlie Clark (coach and product owner), on the PM's review
- Architecture references:
  - [§5 AWS Cloud Architecture](../architecture/architecture_proposal.md#5-aws-cloud-architecture)
  - [§8 Evidence Integrity and Provenance](../architecture/architecture_proposal.md#8-evidence-integrity-and-provenance)
  - [§12 V2 Detailed Architecture](../architecture/architecture_proposal.md#12-v2-detailed-architecture)
  - [§14 Security, Privacy, and Student Safety](../architecture/architecture_proposal.md#14-security-privacy-and-student-safety)
  - [§15 Reliability, Observability, and Cost Controls](../architecture/architecture_proposal.md#15-reliability-observability-and-cost-controls)

## Context

Students search, copy and download cards on the tub ([ADR-0019](0019-student-search-pilot-stack-sign-in-and-hosting.md)).
Only the coach can cut a new one, from the command line. Release v1.9
([E42](../../plan_specs/v1/e42-student-web-card-cutting/epic.yaml)) lets a student paste an argument
sentence, or an article link, and get back a cut card from the same pipeline.

This record decides eight things: the job's shape, the spending caps, who may cut, the limits
against abuse, what data goes where, how a web-cut card is shown, which models and prompts it uses,
and how students reach the tub from the team website. Tasks `t02` to `t06` build against it. Where it
changes what one of them says, [What each E42 task builds](#what-each-e42-task-builds) names the
change for the PM. The open choices are numbered questions, with a recommendation each, in the
[proposal](../session-reports/v1-e42-t01-web-cutting-adr-and-proposal.md#proposal). The text below is
written as if every recommendation were taken; a different ruling changes this record before it is
accepted.

**What the decision has to fit:**

- **The tub answers within 30 seconds.** Its function times out at 30 s, matching CloudFront's
  default origin timeout. A find and cut takes about a minute (`v1-e08-t31`) and has no upper bound
  below several minutes: one model call may run 600 s and one publisher may ask the fetcher to wait
  120 s.
- **The tub's function writes nothing and calls no model.** Its role is asserted entry by entry in
  Terraform tests. The data-use policy's E39 gate depends on that.
- **Model spend has a ceiling in each environment:** $10 a day and $100 a month. The ledger behind it
  is a set of local files on the machine that ran the command, so a worker in AWS and the coach's Mac
  cannot see each other's spending.
- **Evidence integrity is absolute** ([ADR-0006](0006-exact-source-evidence-verification.md)). The
  model returns paragraph ids and offsets. The card's words are copied from the article and checked
  against it.
- **The students are minors,** on school Chromebooks, behind a school web filter.
- **V2 already specifies this feature** on a larger platform:
  [E13's jobs](../../plan_specs/v2/e13-async-jobs/epic.yaml) and
  [E14's web cut](../../plan_specs/v2/e14-web-cut-card/epic.yaml). This is the smallest version that
  can ship in V1, and it should leave V2 little to undo.

### What a cut costs

Only one live find has its cost on record: the coach's, on 2026-12-14 (`v1-e08-t31`, ac3). The golden
evaluation is the larger sample. It cuts the same way but starts from a known article, so it has no
reading call.

| Measurement | Cost |
|---|---|
| The one live find: the sentence read, 3 cards cut, 3 verified, one answer repaired | **$0.2215**, or $0.074 a card |
| 30 golden cards on prod's route and prompts (Sonnet 4.6, `card.select` 1.1.0, `card.markup` 1.1.0) | $2.036, or **$0.068 a card** |
| The same 30 cards, spread | median $0.052; 25 at or under $0.10; 27 at or under $0.15; highest $0.249 |

**Planning figure: $0.10 a job.** That is one card plus an allowance for a first article that fails. It
is an estimate until `t05` measures real jobs.

The worst case is much higher than the actual cost. Before each call the budget guard holds the most
the call could cost, which is the prompt's bytes at the input price plus the route's whole output
allowance (16,384 tokens). Computed with the repository's own pricing code, one prod `card.select` call
is held at:

| Article size | 20 KB | 40 KB | 100 KB | 200 KB |
|---|---|---|---|---|
| Held before the call | $0.31 | $0.37 | $0.55 | $0.85 |

*2026-12-28 (`v1-e42-t25`).* These are at one token a byte. The web's four card calls now have a measured bound, in
[(2)](#2-spending-reserved-before-the-job-held-again-before-each-call), which holds less.

So a job's limit must be several times its usual cost, or ordinary articles are refused.

## Decision

**A student's request becomes a job. The tub's function checks the grant and the limits, reserves the
money and starts a second function. That worker runs the command line's own find and cut services and
stores the result, and the student's page asks for the job's status until it is done.**

This applies to release v1.9, in dev and prod. No part of it changes the search pages.

### (1) The job: a worker function started asynchronously

1. **The worker** is a new Lambda function, `debate-<env>-tub-cut`, built from its own container image
   in `packages/debate_workers`. It runs on `arm64` with 2,048 MB and a timeout of **900 s**, and it
   has reserved concurrency **3**. It has no function URL and no trigger other than the tub.
2. **Starting a job.** `POST /cut` checks the request, writes the job record and the reservation in one
   transaction ([(2)](#2-spending-reserved-before-the-job-held-again-before-each-call)), then invokes
   the worker asynchronously with **the job's id and nothing else**. The answer is immediate: a
   redirect to the job's page. A repeated click carries the same submission token and returns the same
   job.
3. **Lambda's queue, set to fail rather than repeat.** Retry attempts are 0 and the maximum event age is
   600 s. Lambda's documentation says the same event can still arrive more than once, so the worker
   first moves the record from `QUEUED` to `RUNNING` with a conditional write. A second delivery finds
   it already claimed and stops, before any spending.
4. **The job record** is an item in a new on-demand DynamoDB table, `debate-<env>-tub-cut`. It holds the
   owner's Cognito subject, the input, the chosen topic and type, the state, the stage, times, the cost
   and a failure code. States are `QUEUED`, `RUNNING`, `DONE` and `FAILED`, and the last two are final.
5. **The result** (the card as JSON and the built `.docx`) goes to a new private bucket,
   `debate-<env>-tub-cuts-<suffix>`, under the job's id. The tub's function reads it and serves it. No
   browser gets an S3 address.
6. **The page polls** `GET /cut/<job id>/status` every 3 seconds. It shows the stage: reading the
   sentence, searching, reading an article, cutting, checking. If the student closes the page, the job
   carries on, and the Cut a card page lists their recent jobs.
7. **Only the owner reads a job.** Every read compares the job's owner with the session's subject. A
   job that belongs to someone else answers exactly as one that does not exist. *Amended 2026-12-27 (`v1-e42-t23`, the
   coach's decision of that day):* every route that serves a student still works this way, and answers for 7 days or until
   the student takes the cut off their list. **A coach also reads every student's jobs, for 90 days,** through reads and
   pages of their own that can change nothing. A coach's own cuts are not in that list. The list goes a day at a time: the
   team's tally names that day's accounts, and the owner index then gives each one's jobs, so nothing scans the table.
   *Amended 2026-12-29 (`v1-e42-t28`):* the list is now by debater, and no longer a day at a time. The tallies of the last 90
   days name the accounts, the owner index gives each one's jobs, and still nothing scans the table. The coach opens a
   debater, then that debater's cuts, then a cut. A debater with no cut still kept is not listed.
8. **Deadlines.** The worker starts no new article after 8 minutes and no model call it could not
   finish before 14, and then ends the job as `FAILED` with "took too long". *(PM ruling, 2026-12-22:)* a
   call still running at minute 14 is cut off, and none starts with under 120 seconds left, a repair
   call included. A call cut off may still be billed, so the job's cost is then unknown. If a worker dies, the
   status route reports the job as failed once it has been `QUEUED` for 11 minutes or `RUNNING` for 16.
9. **What a job does.**
   - *A sentence:* the sentence is read into queries, the article search runs, and the results are cut
     in rank order until **one** card is verified, with at most **3** articles cut and at most **10**
     fetched *(amended by the PM, 2026-12-22: this said "at most 3 articles tried", and many publishers
     refuse an AWS address before anything is spent)*. *Amended 2026-12-28 (`v1-e42-t26`):* when none is verified, the job
     gives the first card that lacks only parts of its cite ([(6) 3](#6-the-card-no-added-line-in-the-copy-its-origin-on-the-page)).
     It gives it also when a limit, the clock or the switch stopped the job after that card was made. *Amended 2026-12-31
     (`v1-e42-t34`):* an article too long for what is left of the job's $0.75 is passed over for the next one
     ([(2)](#2-spending-reserved-before-the-job-held-again-before-each-call)).
   - *A link:* that one article is fetched and cut for the sentence the student gives with it. The
     sentence is required, because the pipeline cuts an article *for* an argument.
   - Both run the same `debate_core` services as `find` and `cut`. The worker adds only their wiring.
   - *Amended 2026-12-29 (`v1-e42-t33`):* an arXiv paper's cite comes from its abstract page, as `cut`'s does. The job asks for the
     page once, before minute 8, while fewer than 10 articles and pages have been asked for, and waits 15 seconds at most. A page
     never takes an article's place, so 10 articles can still be fetched after it. Without the page, the card's cite has its gaps.

**Permissions stay separate:**

| | Tub function (added to what it has) | Worker |
|---|---|---|
| Job table | Read and write, and query its owner index. Delete from `v1-e42-t04` until `v1-e42-t23` | Read and update |
| Result bucket | Read. Delete from `v1-e42-t04` until `v1-e42-t23` | Write |
| Worker function | Invoke, this one only | None |
| Models | **None** | The inference profiles prod's routing file names, and no other |
| Evidence bucket, Cognito | Unchanged | **None** |
| Parameters | Unchanged | Its own provider keys, under `/debate-<env>-tub-cut/` |
| Access audit log | Unchanged: append | Append, and nothing else |

*Amended by the PM, 2026-12-22 (`v1-e42-t02`'s proposal, Q12 and Q13).* The worker writes `cut-finished`,
so its role may append to the audit log. A student may delete a job, so the tub's role gains the two
deletes with the code that uses them, in `v1-e42-t04`, and not before.

*Amended 2026-12-26 (`v1-e42-t14`).* The worker's own provider keys are three: Anthropic's joins the two search
providers'. The worker sends Anthropic the two card prompts, the second question about the underlining, and their
repairs, and refuses any other call there. That needs no permission in AWS but the key's own parameter.

*Amended by the PM, 2026-12-22 (ruling 4 on the same proposal).* The job table has one index, on `owner` and
`created_at`, that holds keys only. The tub's role may query that index and not the table. `tub users remove`
finds an account's jobs through the same index, but it runs as the coach's `TubAccounts` permission set, which
`v1-e42-t09` extends.

*Amended by the PM, 2026-12-23 (`v1-e42-t03`'s proposal, rulings 3 and 8).* The tub's role also gains
`dynamodb:ConditionCheckItem` on the job table and nowhere else, because the submission's transaction checks
the coach's switch without writing it. It gains no delete. `TubAccounts` is limited to the keys its commands
use, so its commands read the switch and the tallies and never a cut, and it can change no tally. Both are
`v1-e42-t09`'s Terraform.

*Corrected 2026-12-26 (`v1-e42-t04`, from the PM's review of `v1-e42-t09`).* This paragraph used to say that the
coach's credentials can read no student's sentence. The permission set refuses every read of a job, and a delete
that asks for the old item. But DynamoDB can also return an item when a delete's condition fails, and gives a policy
no way to forbid that. So the commands never read a cut, but a delete written by hand could return one, sentence
included, to someone who holds the coach's credentials. No permission changes for it.

*Built 2026-12-26 (`v1-e42-t04`).* The tub's role gains the two deletes: `dynamodb:DeleteItem` on the job table and
`s3:DeleteObject` on the result bucket's `jobs/` objects, each in a statement of its own.

*Amended 2026-12-27 (`v1-e42-t23`).* The tub's role loses both deletes again. A student's removal is now an update of the
record, and no page deletes a job. The coach's pages need no new permission. In dev the deletes go after the new tub is
deployed, because the old one still uses them. `TubAccounts` keeps its own two for `tub users remove`.

*Amended 2026-12-29 (`v1-e42-t29`).* In prod the tub's role may also read the team's totals in dev's job table, and nothing else
in dev ([ADR-0013](0013-two-environments-and-dev-main-promotion.md)). The worker's role is unchanged.

*Added by the PM, 2026-12-23 (ruling 7 on the same proposal).* `tub users remove` on an account whose cut is
running signs the account out, keeps it from signing in or asking for another cut, and says plainly that the
removal is not finished, with the exact command to run again once the cut must be over (27 minutes at most).

**Lambda's current maximum timeout is 1,800 s,** not the 900 s the task's spec assumed. 900 s is kept,
because a student should not wait longer than that for one card.

### (2) Spending: reserved before the job, held again before each call

Two controls, one inside the other:

- **Before the job**, the tub reserves the job's whole limit, **$0.75**, against the student's day, the
  team's day and the team's month. All three are written with the job record in one DynamoDB
  transaction. If any would pass its cap, nothing is written and no job starts. Two students racing for
  the last dollars cannot both win, because the second transaction's condition fails.
- **Before each model call**, the existing budget guard holds that call's worst case against the job's
  $0.75. This is the CLI's `--max-cost`, unchanged. A model with no price is refused.

When the job ends, the reservation is replaced by the actual cost. A job that dies keeps its full
reservation for the day, so an unknown cost counts as the highest it could be. Days and months are
America/Chicago's, as the budget's are.

**Why $0.75.** Replaying the 30 golden cards against a limit, at an estimated 4 bytes a token, all 30
finish under $0.75 and 26 under $0.50. At $0.75 the first call can take about 168 KB of article. A longer
one is refused as too long.

*Amended 2026-12-28 (`v1-e42-t25`, the PM's ruling of that day).* **The guard's input bound is measured for four calls:**
`card.select` 1.1.0, `card.markup` 2.0.0 and one repair of each, on Sonnet 4.6. It is 6,000 tokens for the prompt's wording, plus 0.35
tokens a byte for a selection or 0.65 for a markup, where the text is ordinary English. All other text, and every other
prompt, version and model, keeps one token a byte, and `cite.choose`, `search.claim` and one repair of each have the same 6,000
tokens on top of that *(corrected 2026-12-31, `v1-e42-t10`, and 2027-01-01, `v1-e42-t41`: this left out `cite.choose` and then
`search.claim`, whose bounds have counted their wording since those tasks)*. The first call can now take about 463 KB from a link and 417 KB from a sentence, and
a selection with its repair about 243 KB and 217 KB. The $0.75 and the 16,384 tokens of answer are unchanged. On 1,068 saved calls the
real count was at most 67% of the bound.

**A measured bound can be passed,** which one token a byte plus the wording could not. Then the worker's log has one warning, the job's whole
known cost is counted in all three tallies, and no later call of that job goes out once it has spent $0.75. So one call can
take a job over, once, and the job may still end with its card. No new cut starts where a limit has no room for $0.75. The worst case
needs 463,000 bytes that all pass as English, every byte a token, and all 16,384 tokens of answer. **No saved call comes
near it:** at the densest text ever saved, nothing goes over.

| Limit | The most it could be passed by | Why |
|---|---|---|
| One cut's $0.75 | $0.90 | One call |
| An account's day | $0.90, once | One cut runs at a time |
| The team's day | $3.61 in prod, $1.81 in dev | One for each cut that holds its $0.75 when the day fills: four in prod, two in dev |
| The team's month | $7.22 in prod, $3.61 in dev, once in the month | The excess is counted, so it can't repeat. A cut counts on the day it was asked for, so around midnight two days' cuts can be open at once |

The $400 a month for the whole platform is dev's $250, prod's $100 and hosting's $50, with nothing spare. So it holds while any of
them has that much unspent.

*Amended 2026-12-28 (`v1-e05-t28`, the coach's decision of that day).* Dev gives up $11, so the $400 is dev's $239, prod's $100,
hosting's $50 and $11 kept for exactly this: the two months' worst case, $7.22 + $3.61 = $10.83.

*Amended 2026-12-31 (`v1-e05-t26`, the PM's ruling of that day).* **Claude's prices on Bedrock are 10% above the ones used
until now.** Our routes go through `us.` profiles, which pay AWS's regional price: $3.30 and $16.50 per million tokens on
Sonnet 4.6. The $0.75 and the 16,384 tokens of answer stay, so shorter articles fit them:

| The longest article, in ordinary English | From a link | From a sentence |
|---|---|---|
| The first call | About 398 KB, was 463 | About 352 KB, was 417 |
| A selection with its repair | About 206 KB, was 243 | About 180 KB, was 217 |

All 40 golden cards still fit with every call repaired: the highest need is $0.685, from $0.623. The 204,000-character article's
repair no longer fits from a sentence ($0.787), and does from a link ($0.733). One call can now take a cut at most $0.85 over
its $0.75, so the table of what each limit could be passed by still holds, and so does the $11.

*Amended 2026-12-31 (`v1-e42-t34`).* **A cut from a sentence goes on past an article too long for what is left of its $0.75.** Until
now the first refused call ended the job.

- **Only the job's own $0.75 lets it go on.** The team's or the environment's day or month, a call with no price, a provider's
  spending limit, the clock and the switch each end the job as before. So does every refused call of `find`, `search --auto-cut` and
  `daily --auto-cut`.
- **It starts no article once less than $0.2973 is left.** No article, however short, could then give a card: the guard must hold
  $0.2901 for the second of a card's calls, and the first has really cost $0.0072 or more. The worker works the figure out from the
  routes, the prices and the guard's own bounds, so it moves with them. It counts the credentials' call too, which needs $0.0317 in
  all. A card whose credentials' call no longer fits is given with the cite its article states, as before.
- **No limit is raised.** The reservation is still one $0.75, money spent stays spent, and an article passed over is one of the 3 that
  may be cut.
- **What it ends as.** Whatever ended the job names it. If nothing did, and there is no card, one article passed over for its size
  makes it `LIMIT_REACHED`, whatever the other articles came to. The debater reads the same words as before, and the day's count
  comes back by the same rule.

**The one gap** is a cut of unknown cost. It keeps $0.75, so an excess in it is not counted, and the log can't show it because no token count
came back. AWS's own budget alerts are what would show it.

**The caps:**

| | Dev | Prod, for the five pilot testers |
|---|---|---|
| Cuts a student may start in a day | 3 | 5 |
| A student's day | $1.50 | $1.50 |
| The team's day | $2 | $3 |
| The team's month | $10 | $30 |

At the planning figure, prod's month is about 300 cuts. `t06` sets the figures for the whole team from
the pilot's tallies.

*Amended 2026-12-27 (the coach's choice of 2026-12-26).* The first group is the team's seven debaters, not five
testers. Prod's caps stay as they are, and `t06` reviews them after the first week. A job starts only when its whole
$0.75 still fits, so the team's day stops taking new cuts once more than $2.25 is spent, and at most four cuts run at
once.

**Staying under the environment's $10 and $100.** The web gets a fixed slice, and the command line's
budget in that environment goes down by the same amount. In prod the CLI keeps $7 a day and $70 a month;
in dev, $8 and $90. The two can then never pass $10 and $100 together, though neither can see the other's
ledger. The month-to-date allowance does not apply to the web's slice: on the first of a month it would be
about $1, enough for one job, and the $3 day already limits a runaway.

*Amended 2026-12-26 (`v1-e05-t27`, the coach's decision of 2026-12-25).* The whole platform has $400 a month.
Dev's figure is now $250 a month and $30 a day, so its command line has $240 and $28. The web's slices, the
caps above and all of prod's figures stay as they are.

*Amended 2026-12-28 (`v1-e05-t28`).* Dev's month is $239 and its command line's $229. The days and everything else here stay.

**What a student sees:**

| Situation | Message |
|---|---|
| Any time | "You have 3 cuts left today." Never dollars |
| Their own cap | "You've used today's cuts. You can cut again tomorrow." |
| The team's day or month | "The team has used its cuts for today." (or "this month") "Ask your coach if you need a card cut." |
| Other jobs hold the last of the day's money | "Other cuts are running. Try again in a few minutes." |
| Cutting is off | "Your coach has turned off card cutting for now." |

A job that fails before any model call (a dead link, a paywall) gives the cut back. One that fails after
a call counts.

*Added by the PM, 2026-12-23 (`v1-e42-t03`'s proposal, ruling 2).* **A worker that did not start** gives the cut
back only when the start definitely failed: AWS refused the request, or no connection was made. The job is
then closed with a `cut-finished` record of $0, and a worker that turns up for it does nothing. If the answer
is unclear, such as a timeout, the job keeps its $0.75, because a worker may be running it. If the $0 record
cannot be written, the job keeps its $0.75 too. A job that ran and settled counts at its actual cost even if
its `cut-finished` record could not be written.

*Amended 2026-12-27 (`v1-e42-t22`, the PM's ruling of that day).* **A student's card that joins two distant parts of its
article** can't be copied or downloaded, so that cut doesn't count toward the student's day. Only the count comes back: its
dollars stay in the account's day and in the team's day and month, and a cut of unknown cost keeps its whole $0.75. The
student's $1.50 is then what stops them, after 8 such cuts at $0.10 each or 11 at $0.07. The coach's own joined cut
counts, and so does a cut whose record does not say. The six requests an hour do not come back. `tub cutting usage`
leaves these cuts out of its count and keeps their dollars.

*Amended 2026-12-28 (`v1-e42-t25`, the coach's decision of 2026-12-27 and the PM's ruling of 2026-12-28).* **A cut that ends at its
own $0.75 with no card** doesn't count toward the day either, for every account, the coach's included, because nobody can know how long an
article is. Only the count comes back, once: the dollars stay, and a cut of unknown cost keeps its whole $0.75. One that was stopped
there but gives a card counts. The month's money running out, and a cut that took too long, keep their own rules. With both
rules on, the account's $1.50 still stops it after as many cuts as under one rule.

*Amended 2026-12-29 (`v1-e42-t18`, the coach's request of 2026-12-26).* **In dev the coach may choose one more cut past the coach's
own cuts a day and $1.50 a day.** It is a choice for that one cut. Its reservation is the same single write without the account's own
two conditions: the account's tally still goes up, and the site's day and month still refuse it, as do the switch and a cut already
running. It holds $0.75 and settles as any other does. Prod's value, beside the caps in the code, is off: there each such cut would
come out of the $3 a day the students share. Once a limit is reached, the page shows the coach which one, and the day's count and
cost. When the site's money is used up, the coach is told that, and not to ask the coach. A student's limits and words are as they
were, with no dollar figure. `tub cutting usage` counts the cuts that went past, also one that gave its count back.

**Where the counts live.** The job table holds one tally an account a day, one for the team a day and one for
the team a month, under keys of their own. A tally counts what ended jobs cost and the whole $0.75 of every
other job, so a job that dies needs nothing to notice it. The dollars and counts are kept 400 days, as (5) says.

*Amended 2026-12-29 (`v1-e42-t29`, the coach's decision of 2026-12-28).* The table also holds **one count of the cards cut on the
site**, in a partition of its own. The tallies can't give it: they count cuts that made no card, and leave out joined ones. The
worker adds one in the transaction that ends a job, when the job has a card its owner can save. So a worker that runs twice
counts it once. A student's joined card isn't counted, and a coach's is. A card with a gap in its cite is counted when the job
ends, because its owner can fill it in. The first card writes the day the count starts from. The count never expires and never
goes down, also when a cut is removed or an account erased.

**The coach's page of spending** shows the month's tally and what is left of the month's cap, on prod's page for dev too. It has
a row for each debater who cut this month, made of their days' tallies, one row for the coaches, and one for the accounts that
were removed, whose tallies stay and no longer have a name. The rows add up to the month. *Cuts left today* is the smallest of
what the debater's two limits, the team's day and the team's month still cover, in whole $0.75 reservations.

**The coach's switch** is one item in the job table, set with `tub cutting on|off` and shown by
`tub cutting status`. The submission's transaction checks it, and the worker checks it again before it
starts and before each article. Switching off therefore stops new jobs at once, and a running job ends
before its next article. If the switch is missing, cutting is off. `tub cutting usage` prints jobs and
dollars per day and per account. It cannot print a sentence, because it does not read one.

*Amended by the PM, 2026-12-25 (`v1-e42-t09`'s Q1).* `tub cutting on` changes nothing without `--worker-checked`, by which
the coach says that the deployed worker's build was checked. `off` and `status` never ask.

*Amended by the PM, 2026-12-23 (ruling 6 on the same proposal).* `usage` also shows each account's username,
looked up when the command runs and stored and logged nowhere. A removed account shows its id, and if the
lookup fails the figures still print.

### (3) Who may cut: a Cognito group the coach grants

1. **A third marker group, `card-cutting`,** in the pool from ADR-0019 (d). It follows the pattern of
   `email-second-factor`: it adds a permission and is not a role, so a student stays a `student`.
2. **The coach grants it per student:** `tub users cutting <username> on|off`, or `--cutting` on
   `tub users add`. `tub users list` shows who has it. The coach's `TubAccounts` permission set already
   allows the group calls.
3. **The grant reaches the session within five minutes,** because the app re-reads the groups when it
   revalidates. Taking it away works the same way. For an immediate stop, use the switch, or for one student
   the coach's stop below.
4. **Without the group,** the navigation shows no Cut a card link, and every cutting route answers 404.
   The check is an access level on the route, beside the existing ones, so the authorization matrix
   covers it.
5. **The coach needs no grant** and has a student's limits: the same cuts and dollars a day, one at a time,
   six submissions an hour, and the team's caps. *(Amended by the PM, 2026-12-23, ruling 5 on `v1-e42-t03`'s
   proposal.)* *Amended 2026-12-29 (`v1-e42-t18`):* where the environment allows it, which is dev, the coach may choose one more
   cut past the cuts and dollars a day and the six submissions an hour, and never past the team's caps. The role is the signed-in
   session's. The same choice from a student's account, or in prod, is refused and reserves nothing.

*Amended 2026-12-30 (`v1-e42-t24`).* **A coach can stop one student's cutting at once, from a cut's page on the site.** The stop is an
item of its own in the job table, `HOLD#<account>` / `STOP`: a yes or a no, and when it was set. The transaction that starts a cut
checks it, so it holds from the student's next request and no session has to be renewed.

- **It is apart from the grant.** A student cuts only with the switch on, the grant given and no stop. The site makes and ends stops
  and never touches the grant. `tub users cutting on` gives the grant, leaves a stop standing and says so. With `--end-stop` it ends
  the stop too. `off` takes the grant back and leaves a stop as it is.
- **It has no end.** Only a coach's giving back ends it. The item has no `expires_at`, and neither has the account's running place while
  the stop stands. Only the removal of the account gives the stop an expiry, once the account is gone. A cut that is running finishes.
- **It shuts the account's running place in the same transaction,** because a tub from before this change asks nothing else. So such a
  tub refuses a stopped student too, with the sentence for a cut that is already running.
- **It names a student only by one of their cuts,** so a coach's own account can't be stopped. If it can't be read, no cut starts.
- **No permission changed.** The tub may already read, check and write any item of the table and delete none, and `TubAccounts` may read
  and update `HOLD#` items. So a stop that ended stays as an item that says no.

### (4) Limits against abuse

All of these are checked before any model call, and the first five before a job exists:

| Limit | Value |
|---|---|
| Jobs running per student | 1 |
| Submissions per student per clock hour | 6, refused ones included, except one refused only for its form |
| Sentence | One line, 15 to 300 characters. More than one line is refused, not joined |
| Link | `http` or `https`, at most 2,048 characters, the standard ports only, no user name or password in it |
| Hosts refused by name | OpenCaselist, OpenEv, Tabroom and the team's own hosts |
| Where a link may lead | Public internet addresses only, checked at every redirect |
| Article | The existing robots, paywall and redirect rules, and a 5 MB download limit (the CLI's is 25 MB) |

*Amended by the PM, 2026-12-23 (ruling 4 on `v1-e42-t03`'s proposal).* The hour is the clock's, so a refusal can
say "Try again at 3:00 PM", in Chicago's time. Up to twelve submissions can then fall around the turn of an
hour; the daily caps still hold. A submission refused only for its form (its length, more than one line, a
missing field) does not count. Anything that gets as far as the link's check counts, whatever becomes of it.

*Amended 2026-12-29 (`v1-e42-t18`).* The coach's choice of one more cut, in dev, also goes past the 6 an hour. That submission is
counted all the same, so the hour's count goes past 6. Every other limit in the table holds for it. Its `cut-requested` record says
`cut_past_limit`, and so does the job's own record. One without it was within the limits.

**The address check is new work.** Today's fetcher refuses `localhost` and private addresses written as
numbers, but it does not look up what a *name* resolves to. On the coach's Mac that is a small risk. In a
worker that accepts links from a web form, a name pointing at the function's own internal address would be
fetched. The worker must resolve the name, refuse any address that is not public, and connect to the
address it checked. No link is accepted before this exists.

**The audit log** gains `cut-requested`, `cut-finished` and `cut-downloaded`, in the existing append-only
group, kept 400 days. Copying a web-cut card writes `cut-copied`. Each holds the time, the account's
opaque subject, the role, the job's id, whether the input was a sentence or a link, the outcome code and
the cost. **None holds the sentence, the link, the article's title or any words from the card.** The job
record does hold the sentence beside the opaque subject, never beside a username, and only for the
retention in (5). The application log holds job ids, stages and codes.

*Amended 2026-12-27 (`v1-e42-t23`).* **The job record now also holds the student's username,** which the tub writes when the
cut is asked for, so that a coach can see whose cut it is. It stays out of the audit log, the application log and the
usage report. The audit log gains `student-cuts-listed` and `student-cut-viewed`: a coach opened the list, or one cut.
Each is written before the page is sent, and if it can't be written the page isn't sent. Each holds the coach's subject
and role, and the second the job's id. Neither holds whose cut it was or anything of what it says.

*Amended 2026-12-29 (`v1-e42-t28`).* A third record, `one-students-cuts-listed`, says that a coach opened one debater's cuts. It
holds the coach's subject and role and that debater's opaque subject, never a username, and names no cut. It is written
before the page is sent, as the other two are. `student-cuts-listed` now stands for the list of debaters.

*Amended 2026-12-29 (`v1-e42-t29`).* It also gains `cut-spending-viewed`: a coach opened the page of spending. It is written before the
page is sent, and holds the coach's subject and role, with no figure and no other account.

*Amended 2026-12-30 (`v1-e42-t24`).* It also gains `student-cutting-stopped` and `student-cutting-given-back`. Each holds the coach's
subject and role and the student's opaque subject, and names no cut. A stop is made first and recorded second. Giving back is
recorded first and done second. One ended with `tub users cutting on --end-stop` has no coach's subject, as no command's record has.

### (5) Data: what is sent, what is kept, for how long

| Goes to | What | Why |
|---|---|---|
| Amazon Bedrock (Claude) | The sentence, the topic and the article's text | To write queries and choose the passage |
| The search providers (OpenAlex, Crossref, Federal Register, GovInfo) | The 2 to 4 short queries; the sentence itself if the reading fails | To find articles |
| The article's publisher | A request for the page, from an AWS address, under the project's user agent. For an arXiv paper, its abstract page too (`v1-e42-t33`) | To fetch it, and to cite it |

**None of them is sent who asked.** No username, account id, school or team code is in a prompt, a query
or a request.

Bedrock's account retention mode is `none` in the three regions its profiles use, with no invocation
logging (policy 1.19 and 1.20). AWS's page says that under `none` it "doesn't write your inputs or outputs
to durable storage or share them with the model provider", with an exception for content its systems flag
as child sexual abuse material.

*Amended 2026-12-26 (`v1-e42-t14`, policy version 1.27).* When a routing file sends the card prompts to Anthropic, the
sentence and the article's text go to Anthropic's own service for those calls, under the terms in
[ADR-0023](0023-which-provider-runs-the-card-prompts-in-prod.md#amendment-2026-12-26-a-students-web-cut-may-leave-bedrock).
Who asked is not sent there either.

| Kept | For |
|---|---|
| The sentence or link, the card and its `.docx` | **7 days**, then no longer readable; erased by DynamoDB and S3 expiry within days after. Sooner if the student deletes the job |
| The fetched article, and an arXiv paper's abstract page | Not kept. Each exists in the worker's temporary folder while the job runs, and is deleted at the end |
| The article's address, its SHA-256 and the retrieval date | With the card |
| Spend counters per account | 400 days, as dollars and counts |
| The count of cards cut on the site, and the day it starts from (`v1-e42-t29`) | No end. It names no account |
| Audit records | 400 days, as ADR-0019 (e) |

DynamoDB deletes an expired item "within a few days", so the app also refuses any job past its time.
Removing a student's account deletes their jobs and results in the same command.

*Amended 2026-12-27 (`v1-e42-t23`, the coach's decision, policy version 1.30).* **The sentence, the link, the card and its
`.docx` are kept 90 days from the request.** The student's own pages answer for 7 days, as before. **A student no longer
deletes a job: they take it off their list,** which sets a time on the record and erases nothing. From then on their pages
treat it as not there, and the coach's still show it, with a mark. After 90 days it is gone for both. There is one record
and one set of files, with no second copy for the coach. Removing the account still erases both, for the coach too. This
holds in an environment from the day the tub with that task is deployed there.

This needs the data-use policy's next version, 1.25. The current policy covers disclosed and camp cards
and puts fetched articles out of scope. The
[draft text](../session-reports/v1-e42-t01-web-cutting-adr-and-proposal.md#draft-data-use-policy-version-125)
is in the proposal. The policy file is unchanged until the coach approves it, and no student is granted
cutting before then.

### (6) The card: no added line in the copy, its origin on the page

1. **A copied or downloaded card carries no provenance line** (policy 1.11): the tag, the cite and the
   evidence, through the same copy code and Verbatim `.docx` writer as today. *Amended 2026-12-26 (the PM's ruling on
   `v1-e42-t04`, built in `v1-e42-t11`):* the file has exactly the copy's cite. It leaves out the marks, such as
   "[credentials unverified]", that a command line card's file has, and the card's page names those fields instead.
2. **The card's page shows where it came from:** the article's title, publication, author, date and link,
   the date it was fetched, and this sentence: "An AI model chose this passage and wrote the tag. The
   card's words were checked against the article." The cite's author and date are labelled as read from
   the page, to be checked by the student.
3. **Only a VERIFIED card can be copied or downloaded.** A card that fails the check is a failed job, "we
   couldn't confirm the card's words against the article", and its text is not shown. *Amended 2026-12-28 (`v1-e42-t26`,
   the coach's decision, policy version 1.31):* **with one exception.** A card can also be copied or downloaded when its
   words were checked against the article and its link is confirmed, but the site could not confirm its author, title,
   publication or date.
   - **The cite has a mark in that part's place:** "[ADD AUTHOR]", "[ADD TITLE]", "[ADD PUBLICATION]" or "[ADD DATE]", and
     "[ADD YEAR]" in the short cite. The page, the copy and the file have the same cite. The file has no banner and no other
     marks. An author's credentials are left out with the author.
   - **The value is never shown,** to the student or to the coach, and the pages say the same when the article gave none. The
     worker takes it out before it stores the card. The job's record holds the names of the parts only.
   - **The page says that the cite is not finished,** and the list says "Card ready, cite not finished". The coach's view
     names the parts.
   - **The card stays UNVERIFIED,** and nothing calls it verified. A verified card still wins. A student's card that joins two
     distant parts of its article still can't be copied or downloaded, with a mark or without.
   - This holds in an environment from the day that task is live there.

   *Amended 2026-12-28 (`v1-e42-t27`, the coach's decision, policy version 1.32):* **the missing parts are filled in first.**
   - **Copy and download are refused** until every part with a mark has an answer: what the person who cut the card typed,
     or, for an author or a date, that the article gives none. The rule for joined cards comes first, then this one. A
     refusal writes no audit record. The coach's own cuts have the same rule. A student's joined card is not asked about.
   - **The page has a field for each missing part** and for no other. The site checks that a part is filled in, and that a
     date is a real one and not in the future. It can't tell whether what was typed is right. It never shows the value it
     could not confirm, or says that there was one, also when what was typed is the same or differs.
   - **What was typed stands in the mark's place,** in the page's cite, the copy and the file, or "no author given" or
     "no date" does. The full cite ends with, for example, "author and date added by hand, not confirmed". The pages say
     "Added by you, not confirmed", and to the coach "Added by the student, not confirmed".
   - **The tub makes the finished Word file each time it is asked for,** and stores none. It takes the file the worker wrote
     and changes the words of the cite's own paragraph. Every other byte is the worker's, the embedded manifest too, which
     says UNVERIFIED and has nothing for the missing parts. This needs no new permission.
   - **The answers are kept on the job's own record,** with the time of the last change, for its 90 days, and are erased with
     it. The newest stand. Only the person who asked for the cut can give or change them, for as long as the cut is on their
     list. They are in no log and no audit record, and no model is sent them.
   - This holds in an environment from the day that task is live there.
4. **It is never labelled "Disclosed evidence".** It is not added to the search index, the evidence bucket
   or another student's results.

**Failures are named in plain words:** no article found; the page could not be reached; the site does not
allow automated reading; the article is behind a paywall; the article is too long; nothing in it supports
the sentence; the words could not be confirmed; it took too long; a cap; cutting is off.

*Added 2026-12-26 (`v1-e42-t14`):* the month's money at Anthropic is used up; card cutting is not set up, when Anthropic
refuses our key or there is none. A tub that meets an outcome it does not know shows "something went wrong", and does not
fail.

### (7) Models and prompts: prod's, in both environments

1. **The worker uses `config/model_routing.prod.yaml` and the promoted prompts in dev and in prod.** Today
   that is Bedrock only: Haiku 4.5 reads the sentence (`search.claim` 1.0.0), and Sonnet 4.6 selects
   (`card.select` 1.1.0) and marks up (`card.markup` 2.0.0, since `v1-e09-t55`; 1.1.0 until then).
   **No student gets web cutting, in dev or in prod, and it stays off in prod, while the worker selects with
   `card.select` 1.1.0** (the PM's rulings of 2026-12-25). Since `v1-e09-t43` a cut keeps everything between its passages, and
   on 1.1.0 that made 8 of 30 saved cuts more than 3,000 characters longer, the worst by 9,461 words.
   [`v1-e42-t11`](../../plan_specs/v1/e42-student-web-card-cutting/t11-the-cut-worker-selects-with-a-newer-prompt.yaml)
   brings the worker a selection that cuts one passage, once
   [`v1-e09-t56`](../../plan_specs/v1/e09-v1-quality-pilot/t56-one-passage-selection-that-passes-on-prods-model.yaml)
   has found one that passes the promotion gate. `card.select` 1.1.1 failed it on 2026-12-25 (`v1-e09-t49`), and the
   coach chose that day to wait for a better version, with no date. No cap refuses a long card. Until then the coach
   alone may try it in dev, on a worker build that has `v1-e09-t43`, as a check and not for cards to use.
   *(Amended 2026-12-29, the coach's choice:)* **LD debaters start on `card.select` 1.1.0.** The two sentences above that
   say no student gets web cutting on it, and that the coach waits for a better version, no longer hold. The rules built
   since then stay: a joined card can't be saved (`v1-e42-t22`), and a long card says so (`v1-e42-t15`). Another version
   needs the coach's word.
2. **Why dev does not use dev's routes.** Dev's `card.select` runs on Anthropic's own API, with Sonnet 5.5.
   Using it would put a second provider's key in AWS and send a sentence outside the retention setting in
   (5). It would also make the dev journey test something students will not get.
3. **The card type** (amended by `v1-e09-t34`, the PM's rulings of 2026-12-24). A version of `card.select`
   that reads the card's type is pinned beside the untyped one, under `typed_prompts` in
   `config/promoted.yaml`. **None is pinned today,** so a type chosen would do nothing, and the page shows no
   type picker. One function in `debate_core`, `offered_card_types`, says which types may be offered. The page
   asks it before it shows the picker, and the worker asks it before it cuts. It reads them from the pinned
   version's own text: for `card.select` 1.4.0 they are uniqueness, link, internal link, impact and answers.
   Kritik joins when a version with a kritik paragraph is pinned (`v1-e09-t24`), with nothing changed here. Point 7
   says what has to come first.
   Until then a kritik card is cut with the untyped version.
4. **How types reach students.** A promotion pins the typed version, with a report of its own that passes the
   gate ([the runbook](../runbooks/prompt-promotion.md#promoting-a-typed-cardselect-version)). The worker and the
   page follow the pin when each is next deployed. **Cutting is turned off, then the tub is deployed, then the worker**
   (the PM's ruling of 2026-12-27, which replaces "the worker goes first"). An old worker refuses a type it does not
   offer, and an old tub may not read a new worker's record, so no job may be made between the two
   ([the order](../runbooks/cut-worker.md#the-order-of-the-deploys)). The tub's image also has to hold `prompts/` before the page can ask which types to offer
   (`v1-e42-t04`). A promotion that changes prod's routing file reaches the web the same way. **If that route is on Anthropic's own API, the web must not follow until** the coach
   approves another policy version and the key has a home in AWS. The worker refuses a route whose
   provider is not Bedrock, so a promotion cannot make that change by accident.
5. **Added 2026-12-24 (rulings on `v1-e09-t35`): web cutting stays on Bedrock.** Before the coach's command line may move
   to another provider in prod, the web gets its own routing file and prompt pins, and the worker then reads those
   instead of prod's. [ADR-0023](0023-which-provider-runs-the-card-prompts-in-prod.md) records the decision.
6. **Added 2026-12-26: a student's cut may leave Bedrock, under policy version 1.27,** which the coach approved that day.
   In each environment points 2, 4 and 5 stand until that version is on its branch. After it, the two card prompts and
   their repairs may go to Claude through Anthropic's own service, on a state that has passed the gate, and the command
   line and the web keep one routing file. Bedrock's mode `none` in (5) then covers the reading of the sentence only.
   [ADR-0023's amendment](0023-which-provider-runs-the-card-prompts-in-prod.md#amendment-2026-12-26-a-students-web-cut-may-leave-bedrock)
   gives the terms, the sign-in and the limits.
7. **Added 2026-12-26 (`v1-e09-t47`): no type reaches students on a version nobody measured for it.** The promotion
   gate refuses a typed version that guides a card type with no scored held-out case in that version's own report (PM
   ruling, 2026-12-26, built in `v1-e09-t65`; a scored golden case of either split counted before). The golden set has
   no held-out kritik case today, so no version that guides kritik can be promoted. Two things clear the refusal:
   held-out cases of that type in the golden set and a new report, or a version that does not guide the type. The
   `coach-approved` label does not, and `v1-e09-t24`'s separate kritik cards do not count, because its paragraph was
   drafted from them. The gate also refuses a card report made with the whole-sentence step while prod runs without
   it, or the other way round. A report made as prod underlines clears that one ([the
   runbook](../runbooks/prompt-promotion.md#what-the-check-does), step 9).
8. **Added 2026-12-26 (`v1-e42-t14`): the worker can now do what point 6 allows, and no route has moved.** It refuses to
   start when the routing file sends anything off Bedrock but `card.select`, `card.markup` or `card.mark_again`, or sends
   those to a provider other than Anthropic, so point 4's rule still holds for every other call. `card.mark_again` is the
   underlining's second question, which the PM ruled in on 2026-12-26. The key's home is Parameter Store, stored by the coach
   ([the runbook](../runbooks/cut-worker.md#the-anthropic-key-v1-e42-t14)). Only a job with such a route reads it. A call that
   fails there ends the job, and is never sent to another provider or model.
9. **Added 2026-12-31 (`v1-e42-t10`, the PM's rulings of 2026-12-30 and 2026-12-31): a model may write a web card's
   credentials.** When the article's own data gives a confirmed author none, the worker asks `cite.choose` for them, at the
   version pinned under `high_volume` in `config/promoted.yaml`: 1.1.0 since 2026-12-31. With none pinned it asks nothing.
   - **The credentials alone.** The answer's author and date are never used, so a finished card gets no new gap. Only words
     the article says about that author are kept, and they are never verified. The card's page says that an AI model wrote
     them. The copy and the file have them with no mark.
   - **The article alone.** No page that the article links to is asked for, the author's own among them. That needs a sentence
     in the data-use policy first, which the coach approves. An arXiv paper's abstract page is read as point 9 of (1) says.
   - **Amazon alone.** The call and its repair go to Haiku 4.5 on Bedrock. The worker refuses to start on a file that routes
     either to another provider, and a test refuses another model.
   - **No failure costs a card.** Whatever fails, the card keeps the cite the article gives, and the job ends as it would
     have. The call is inside the job's $0.75, and one that might not fit is not sent.

### (8) The way in: a link on wfbdebate.com to tub.wfbdebate.com

**Yes, students can reach the tub through the team website, and most of it is already built.** The tub's
host is a subdomain of the team's domain, `tub.wfbdebate.com`. Opening it without a session already sends
the student to sign in and then back to the page they asked for. What is missing is a link on the website.

| Option | DNS | Certificate | CloudFront | Cognito | The site | Cost a month |
|---|---|---|---|---|---|---|
| **A. A "Debater login" link in the website's footer, to `tub.wfbdebate.com` (recommended)** | None | None | None | None | One small task and a deploy | $0 |
| B. The same link in the header | None | None | None | None | The same, plus a header redesign: it holds nine links and has no room for a tenth | $0 |
| C. The tub at `wfbdebate.com/tub` | None | None | A second origin and behaviour on the public site's distribution, with other headers, caching and methods | New callback and sign-out addresses | Its address-rewriting function must skip `/tub` | About $0, but large work |
| D. A sign-in form or the tub embedded in the website | None | None | Relax the tub's framing rule | Allow passwords to be posted by a page | Breaks the site's no-form, no-script, no-embed policy | About $0 |

**Decision: A.**

- **The journey:** wfbdebate.com → "Debater login" → managed login at `auth.tub.wfbdebate.com` (username,
  password, code) → the tub. Someone already signed in goes straight to the tub.
- **The website is already prepared.** It has a "Debater login" label and a build flag, off by default and
  pointing at `/app/`. With the flag on, the link renders in the full header, so the task moves it to the
  footer and sets its address.
- **Why not C.** The parents' pages and the students' tool would share one distribution, one origin and one
  set of failures. ADR-0019 separated them on purpose, and the only gain is a tidier address.
- **School filter.** Three names must be allowed on the Chromebooks: `wfbdebate.com`, `tub.wfbdebate.com`
  and `auth.tub.wfbdebate.com`. The request to school IT is already an open pilot step.
- **When.** The link is public, but only accounts the coach made can sign in. It goes live when the search
  pilot opens to the whole team. It does not need web cutting.

Two rules need the PM's word first: E36's task `t04` forbids an active login link "before the V2 app
exists", and the website policy does not mention the tub and still names `wfbdebate.org` as the public
site.

### Cost

For prod at 300 jobs a month, 90 seconds each:

| Item | Quantity | A month |
|---|---|---|
| Models | Capped at $30; about $30 at 300 jobs × $0.10 | **at most $30.00** |
| Worker compute | 300 × 90 s × 2 GB = 54,000 GB-s, inside the 400,000 free; $0.90 at $0.0000166667 if it were not | $0.00 |
| DynamoDB, S3, image storage, logs | Thousands of small requests, megabytes of results, one more image | under $0.50 |
| The website link | | $0.00 |

The tub's $10 a month budget alarm does not watch models. The account's model budget does.

### What V2 replaces, and what it keeps

| Decision | V2 replaces it with | Kept |
|---|---|---|
| (1) Job | [`v2-e13-t01`](../../plan_specs/v2/e13-async-jobs/t01-job-model.yaml)'s `Job` and repository, [`t02`](../../plan_specs/v2/e13-async-jobs/t02-sqs-workers.yaml)'s SQS and Fargate workers, [`t03`](../../plan_specs/v2/e13-async-jobs/t03-card-job-workflow.yaml)'s Step Functions workflow, [`t05`](../../plan_specs/v2/e13-async-jobs/t05-job-status-api.yaml)'s status API with live events | The states' names, owner-only reads, the submission token. Nothing is migrated: jobs live 7 days (90 since `v1-e42-t23`, 2026-12-27) |
| (2) Spending | E19's production quotas, on a ledger every process shares. The fixed slice ends then | Reserve, hold, settle; the student's messages; the switch |
| (3) Grant | Nothing at first: V2 keeps the pool | The group |
| (4) Limits | Limits at V2's API; `v2-e13-t05` already requires the address check | The address check, in `debate_core`; the audit's fields |
| (5) Data | A saved card library (E17), with its own retention and a new policy version | What is sent, and that no name goes with it |
| (6) Card page | [`v2-e14-t04`](../../plan_specs/v2/e14-web-cut-card/t04-cut-card-flow.yaml) to `t06`: the Next.js page, an editor and export | No provenance line; only VERIFIED is offered, or a card whose cite says which parts were added by hand (`v1-e42-t26`, `v1-e42-t27`, 2026-12-28) |
| (7) Routes | Nothing: V2 reads the same routing files | All of it |
| (8) The way in | The link's address, if V2's app takes `/app/` on the team's domain | The link and its label |

### What each E42 task builds

These are the changes to specs this record asks the PM to rule on. None has been made.

| Task | Change |
|---|---|
| `t02` | Split in two, since it is larger than its 8 hours. **First, the fetcher's address check** in `debate_core.integrations`. Then the job, worker and Terraform. Add `debate_core.integrations`, `scripts` (the worker image's deploy) and `config` to its packages. The worker signs with its role, not the profile named in `prod.toml`. Its route check refuses a provider other than Bedrock |
| `t03` | The reservation moves to submission, in the tub's function, where its spec says the worker makes it. Add the fixed slice, which lowers the CLI's budgets and changes the test that pins $10 and $100. Add `tub cutting` and `tub users cutting`, and removing an account's jobs with the account |
| `t04` | A topic picker, because the search needs a topic. The sentence is required with a link. The type picker shows only where a typed prompt is configured. Add the deletion of a job and the origin and AI sentence on the card page |
| `t05` | Record the cost, time and outcome of each job, and how often a publisher refuses the worker's AWS address |
| `t06` | Also waits for the policy's version 1.25 and the school's answer |
| New, in E37 | The footer link, its address and the website policy's two corrections |

## Consequences

- **A student gets a card without the coach,** in a minute or two, for about ten cents.
- **The tub gains its first writes.** The function that serves search can now write job records and start
  one function. It still cannot call a model or write evidence. The Terraform tests and the E39 gate's
  wording must say so exactly.
- **The coach's command line has less to spend.** Prod's goes from $100 to $70 a month and dev's to $90. If
  web cutting goes unused, that money is idle until the split is changed.
- **Some articles will fail here and work on the coach's Mac,** because publishers often treat AWS addresses
  differently. Nothing will be done to get around that. `t05` measures it.
- **The first version selects less well than dev.** Prod's `card.select` scored below dev's on the golden
  set, and card types do nothing until a promotion. Students should hear that from the coach.
- **A worst-case reservation can refuse work the team could afford.** Once more than $2.25 of the $3
  day is reserved or spent, the next job waits or is refused.
- **An AI tool is now in minors' hands.** Anthropic publishes guidelines for organizations serving minors,
  which its usage policy applies through cloud providers too. They ask for disclosure that users are dealing
  with AI. The page does that, and the proposal asks the coach about the rest.
- **The result cannot be re-verified later,** because the article is not kept. The stored hash shows whether a
  fresh copy is the same article.

## Alternatives considered

**SQS between the tub and the worker.** It adds a dead-letter queue, a visible backlog and controlled
redelivery. Redelivery is the one thing this design avoids, since a repeated job spends again. It also adds
a queue, its alarm and a visibility timeout AWS advises setting at six times the function's, which is 90
minutes here. With three workers and a few dozen jobs a day, Lambda's own queue and one conditional write do
the job. V2 brings SQS with workers that need it.

**Step Functions and Fargate now, as [ADR-0009](0009-async-job-architecture.md) decides for V2.** This is the
right platform for many job types and long jobs. It would pull in V2's network, cluster and job model for one
job of a minute or two. ADR-0009's objection to Lambda, its time limit on large parses, does not apply to one
article.

**Cutting inside the tub's function,** with longer timeouts. CloudFront allows up to 120 s and Lambda more. A
student would hold a connection for a minute or more and lose the card with the tab, and the function that
faces the internet would hold the model permission.

**One shared spend ledger in DynamoDB,** which the CLI also reads and writes. It would let either side use
money the other does not. It would also make every CLI command that calls a model depend on AWS credentials and
a network, and a ledger that cannot be reached must refuse the call. V2 needs it. The pilot does not.

**A cap on counts only.** It is simpler to explain, and students do see only counts. But the cost of a job
varies several times over with the article's length, so a count does not bound dollars.

**A new role, `student-cutter`, or cutting for every signed-in student.** A role would have to be handled
wherever `student` is checked. Cutting for everyone removes the coach's per-student decision, which the pilot
depends on.

**Keeping jobs for the season.** It would be convenient for students, and is the beginning of a card library.
It also keeps what a minor wrote for months beside an account. V2 decides that with its own policy version.
*2026-12-27 (`v1-e42-t23`):* part of this is now chosen, for another reason. A cut is kept 90 days, so that the coach can find
unsafe use and check the cards. That does keep what a minor wrote for months beside a name. In return the page says so above
the form, each opening is recorded, and removing the account erases it. Keeping jobs for the whole season, or as a card
library for students, stays rejected.

**Dev's routes in dev.** Covered in [(7)](#7-models-and-prompts-prods-in-both-environments).

## References

- The task that owns this record:
  [`v1-e42-t01`](../../plan_specs/v1/e42-student-web-card-cutting/t01-web-cutting-adr-and-proposal.yaml), and
  its [proposal, with the PM's questions and the policy draft](../session-reports/v1-e42-t01-web-cutting-adr-and-proposal.md#proposal)
- [ADR-0019: The student search pilot](0019-student-search-pilot-stack-sign-in-and-hosting.md), which this
  record extends; [ADR-0009: Async jobs](0009-async-job-architecture.md), still V2's;
  [ADR-0006: Evidence verification](0006-exact-source-evidence-verification.md);
  [ADR-0012: Web hosting](0012-web-hosting.md)
- [The caselist data-use policy](../policies/caselist-data-use.md) and the
  [website publishing policy](../policies/website-publishing.md)
- Costs: [`v1-e08-t31`'s report](../session-reports/v1-e08-t31-one-sentence-finds-and-cuts-the-card.md);
  the golden evaluation's
  [prod-route report](../../tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.md);
  [card types](../data/card-type-guidance-experiment.md)

### Documentation relied on, read 2026-12-17

| Claim | Source |
|---|---|
| Function timeout up to 1,800 s (30 minutes) | [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html), [Configure timeout](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html) |
| An asynchronous event is retried twice by default; the same event can arrive more than once | [Asynchronous error handling](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html) |
| Retry attempts 0 to 2; maximum event age 60 to 21,600 s | [PutFunctionEventInvokeConfig](https://docs.aws.amazon.com/lambda/latest/api/API_PutFunctionEventInvokeConfig.html) |
| A queue's visibility timeout should be at least six times the function's timeout | [SQS event source configuration](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html) |
| CloudFront's response timeout is 30 s by default and up to 120 s without a quota request | [Origin settings](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistValuesOrigin.html), [Quotas](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cloudfront-limits.html) |
| Expired DynamoDB items are deleted within a few days; filter them until then | [Time to live](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html) |
| A condition's grammar lists comparisons and functions and no arithmetic, so a counter is compared with the cap less the reservation | [Condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.OperatorsAndFunctions.html) |
| A user can be in several groups, and the token lists them all | [User pool groups](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-user-groups.html) |
| Lambda's free 400,000 GB-seconds a month, and $0.0000166667 per GB-second in the page's examples. The `arm64` rate did not load, so this is used as an upper bound, as ADR-0019 did | [Lambda pricing](https://aws.amazon.com/lambda/pricing/) |
| What Bedrock retention mode `none` means; no mode shares content with model providers | [Bedrock data retention](https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html) |
| Products serving minors must follow Anthropic's additional guidelines; the policy covers access through cloud providers | [Usage policy](https://www.anthropic.com/legal/aup), [Guidelines for organizations serving minors](https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors) |

## PM rulings (2026-12-17)

The PM ruled on the proposal's ten questions, each as recommended, so nothing in the decision above changes:

| Question | Ruling |
|---|---|
| 1. Handing over a job | A: an asynchronous Lambda call, no retries |
| 2. The environment's limits | A: a fixed web share off the CLI's budget (prod's CLI $7 and $70, dev's $8 and $90), with no month-to-date allowance on the web's share |
| 3. The pilot's caps | A: 5 cuts and $1.50 a student a day, $3 a day and $30 a month for the team, $0.75 a job |
| 4. Who may cut | A: a `card-cutting` Cognito group the coach adds |
| 5. A link with no sentence | A: not allowed |
| 6. Models and prompts | A: prod's in both environments, Bedrock only. Card types wait for a promotion after `v1-e09-t30` |
| 7. How long a job is kept | A: 7 days, deletable sooner. *2026-12-27, the coach's decision (`v1-e42-t23`): 90 days for the coach. A student can open it for 7, or until they take it off their list, which erases nothing* |
| 8. Telling the school | A: the coach tells the activities director and IT before any prod grant |
| 9. The way in | A: a "Debater login" footer link on wfbdebate.com to tub.wfbdebate.com |
| 10. Semantic Scholar | A: not at first |

Also on 2026-12-17:

- **The spec changes are approved and made.** The fetcher's address check is its own task,
  [`v1-e42-t07`](../../plan_specs/v1/e42-student-web-card-cutting/t07-links-lead-to-public-addresses-only.yaml), before `t02`. `t02`
  to `t06` are amended. The website link is
  [`v1-e37-t19`](../../plan_specs/v1/e37-calendar-and-announcements/t19-a-debater-login-link-in-the-footer.yaml).
- **The coach approved the data-use policy's version 1.25** as drafted, and it is in
  [the policy](../policies/caselist-data-use.md#e42--students-cut-a-card-on-the-tub-v19). Its E42 gate still has to be met before any student
  is granted cutting in prod.

Later the same day, on the three questions left:

| Question | Ruling |
|---|---|
| 11. The public statement on students and AI | A: a short page of its own, linked in the website's footer and published before the first prod grant ([`v1-e37-t20`](../../plan_specs/v1/e37-calendar-and-announcements/t20-a-page-on-students-and-ai.yaml)) |
| 12. A content filter | A: none beyond the model's own refusals for the five pilot testers. The coach reads a sample of their cards and decides for the team, and tells the school of the gap. *2026-12-27: the same holds for the first group of seven debaters, and the decision is part of the review after their first week* |
| 13. This record | **Accepted** |

On 2026-12-22 the PM ruled on `v1-e42-t02`'s proposal
([its report](../session-reports/v1-e42-t02-cut-jobs-api-and-runner.md#pm-rulings-2026-12-22)). This record
changed in three places, each marked where it stands: how many articles a job may fetch and cut, what
happens to a model call at minute 14, and two rows of the permission table with one added. The worker's
AWS half became its own task,
[`v1-e42-t08`](../../plan_specs/v1/e42-student-web-card-cutting/t08-the-cut-worker-in-aws.yaml).

On 2026-12-23 the PM ruled on `v1-e42-t03`'s proposal
([its report](../session-reports/v1-e42-t03-spend-caps-and-rate-limits.md#pm-rulings-2026-12-23)). This
record changed where a worker does not start, in the hour's submissions, in the coach's own limits, in the
two roles' permissions, in what `usage` shows and in removing an account. The task became two. `v1-e42-t03` is
the rules in code. [`v1-e42-t09`](../../plan_specs/v1/e42-student-web-card-cutting/t09-the-coachs-cutting-commands.yaml)
is the coach's commands, the group, the permissions, the function's settings and the command line's lower
budgets. Until `v1-e42-t09` is applied no cutting route exists.
