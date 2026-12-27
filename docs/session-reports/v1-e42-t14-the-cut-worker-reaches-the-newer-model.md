# Session report: v1-e42-t14-the-cut-worker-reaches-the-newer-model

| | |
|---|---|
| Task | `v1-e42-t14-the-cut-worker-reaches-the-newer-model` — The cut worker may send the two card prompts to Claude through Anthropic, and nothing else |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t14-the-cut-worker-reaches-the-newer-model.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t14-the-cut-worker-reaches-the-newer-model.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t14-the-cut-worker-reaches-the-newer-model` |
| Session status | PARTIAL: built and tested. `ac5` is the operator's, so the task stays `InProgress` |

## Summary

**The cut worker can now send the card prompts to Claude through Anthropic, and nothing has moved.** Every route in prod's file
is still Bedrock's. While that is so, the worker never asks for the new key, and a cut costs and does what it did before.
Cutting stays off. No key, Console change, plan, apply, deploy or model call was made.

What it does, once a later routing file names Anthropic:

* `card.select`, `card.markup`, `card.mark_again` and their repairs may go there. Anything else off Bedrock stops the worker from
  starting, and a call that slips past that is refused before it is sent.
* A call that fails there ends the job with a message of its own. No other article is started, and nothing goes to another
  model or provider.
* The month's report shows what went to Anthropic on a line of its own, outside the comparison with the AWS bill.

The coach's steps for the key are in [the runbook](../runbooks/cut-worker.md#the-anthropic-key-v1-e42-t14). `ac1` to `ac4` pass.
`ac5` waits for dev's plan, apply, key and check.

**For the PM to look at first:** [what I did differently](#done-differently-from-the-proposal), and the open row in
`docs/runbooks/dev-to-main-promotion.md` for prod's `v1-e42-t09` apply. That row expects 1 to add and 4 to change, which holds
only if it is applied from a `main` that does not have this task yet. I left it for the PM.

## The PM's rulings, 2026-12-26, and where each is built

| Ruling | Where |
|---|---|
| `card.mark_again` and its repair are among the allowed calls | `application/cut_jobs/allowed_calls.py`, and the start-up check in `debate_workers/container.py` |
| 1. A service account key, one workspace, expiry Never, replaced each summer. Stop if the Console does not offer Never | The runbook, dev's steps 5 and 6, and "Replace the key" |
| 2. Two new codes, `MODEL_LIMIT_REACHED` and `MODEL_NOT_SET_UP` | `application/cut_jobs/record.py` |
| 3. Our spend limit is recognised by HTTP 400, `invalid_request_error` and a message that starts "You have reached your specified", all three, in one place | `_is_spent_limit` in `integrations/claude_platform/failures.py` |
| Any other refused request (400, 404, 413) ends the job as `MODEL_UNAVAILABLE`. The log holds the status and the type only | `WatchedModel` in `application/cut_jobs/limits.py` |
| A 429 with `enforced_spend_limit_reached` in `error.details.error_code` is not sent again | `is_retried` in `failures.py` |
| 4. A timeout ends as `TOOK_TOO_LONG` | `limits.py` |
| 5. A decline counts, and is never sent again or repaired | `limits.py` and `spending.py` |
| 6. A key refused after the reading: the cut counts | `spending.py`, as `v1-e42-t03` has it |
| 7. The tub reads an unknown code as `INTERNAL_ERROR` | `_failure_of` in `integrations/cut_jobs` |
| 8. The key check answers with one of four fixed words | `check_anthropic_key` in `container.py`, and `scripts/tub_cut_deploy.sh --check-anthropic-key` |
| 9. One plan for prod: exactly the eight lines or exactly the three | `cutting_access_plan` in the runbook |
| 10. Anthropic's part of web cuts on its own line | `application/month_spending.py` and the CLI's presenter |
| 11. Dev's $240 goes on the workspace its command-line key belongs to, before the organization's limit rises | The runbook, dev's steps 3 and 4 |
| 12. The wider list of packages. ADR-0023 is left alone, and only the phase changes in the spec | Deviations |
| The student's words: version A for all six | `record.py`. The two new sentences wait for Charlie's word, and each is one line |

**The merge order changed too.** This task no longer waits for `v1-e09-t70`: whichever finishes first merges first. It still
merges before `v1-e42-t15` and `v1-e42-t13`.

## Done differently from the proposal

1. **A job that is still running, or whose cost is unknown, counts as Anthropic's in full.** The tub reserves the whole $0.75 as
   Anthropic's when it has told the student that the text goes there, and the job's end replaces that with the real part. An
   unknown cost therefore includes the sentence's reading on Bedrock, a fraction of a cent. It can only overstate Anthropic's
   line.
2. **A declined cut counts even if its cost were $0.** The proposal said "at its real cost". Without this, a decline priced at
   nothing would be given back, against ruling 5.
3. **If the second question fails and the first card did not verify, the job ends** with that failure, and no other article is
   started. If the first card did verify, it is kept, as `v1-e09-t58` rules.
4. **The rule for each call has a module of its own** in `debate_core`, so it is tested without the worker.
5. **The runbook reuses `v1-e42-t09`'s two functions.** Dev's plan now expects only the key's three lines, because `v1-e42-t09`
   is applied there. Dev's plan and apply blocks moved to the key's section.
6. **`store_cut_worker_key` refuses two mistakes for this key:** something that does not start as a Claude key does, and the key
   the coach's own command line uses.
7. **One correction outside the task's words.** `claude-api-provider.md` said that the key goes out in `x-api-key`. The SDK we
   have, 2.20.0, sends it in `Authorization`, and a test here reads it there.

# The proposal, as ruled

What follows is the proposal the PM ruled on, with the rulings written in. Section 8's steps are now in the runbook.

## 1. The calls the worker may send, and where that is checked

| Call | Where it may go | Why it follows |
|---|---|---|
| `card.select` | Bedrock or `anthropic_api` | its own prompt route |
| `card.markup` | Bedrock or `anthropic_api` | its own prompt route |
| `card.mark_again` | wherever `card.markup` goes | the router gives it markup's route; the schema refuses it a route of its own |
| A repair of any of the three | wherever the call it repairs went | the router uses the first call's route |
| Everything else, the reading of the student's sentence included | Bedrock only | |

**Checked twice, by name:**

* **When the worker starts.** `_refuse_other_providers` in `debate_workers/container.py` now refuses any provider but
  Bedrock. It becomes: every class route is Bedrock, and only the prompt routes `card.select` and `card.markup` may be
  `anthropic_api`. `claude_platform_aws`, any other prompt off Bedrock, and a route for `model.repair` are refused,
  naming the route.
* **When a call is made.** The Anthropic router is wrapped, so a call that belongs to neither prompt is refused before
  it is sent. A mistake in the routing code then cannot send the student's sentence for reading.

## 2. The key

**Which kind.** The Console's key types, read on 2026-12-26 in Anthropic's
[Developer API keys](https://platform.claude.com/docs/en/manage-claude/api-keys) page:

| Kind | Acts as | Stops working when |
|---|---|---|
| Personal | the person | the person leaves or is removed from the organization, or loses the workspace |
| **Service account (recommended)** | a named account that is not a person | the service account is archived, loses the workspace, or the workspace is archived |
| Workspace ("Not linked") | no one | the workspace is archived. Anthropic calls it legacy and says not to use it for new work |

The page says to give "a shared or unattended workload" a service account key, "which doesn't stop working when one
person leaves". Only an organization admin can make one.

**Its scope is one workspace, never the organization.** Every service account also belongs to the Default Workspace, so
an organization-wide key could spend there. It would also be refused, because the adapter sends no workspace id.

**What I could not check:** I have not seen the coach's Console. Screen names here come from the documentation.

**There is also a way with no stored key.** AWS can sign a short-lived token that Anthropic accepts
([Use WIF with AWS](https://platform.claude.com/docs/en/manage-claude/wif-providers/aws)). ADR-0023 did not consider it.
It needs an account-wide AWS setting, a new permission, and Anthropic's organization, rule and service account ids given
to the worker. I recommend the key now, as settled, and this as a later task if the PM wants it.

**How it is stored and read:**

* A third SecureString, `/debate-<env>-tub-cut/anthropic-key`, beside the two search keys. Terraform creates it with a
  placeholder through the write-only `value_wo`, so the key is in no state and no plan. `value_wo_version` stays 1.
* The function gets the parameter's **name** in `TUB_CUT_ANTHROPIC_KEY_PARAMETER`. The variable is optional, so a new
  image starts on today's function, and an old image ignores it.
* It is read at the start of a job, **only if a route needs it**. It goes into the settings as a `SecretStr` and straight
  to the client. `config/cut_worker.toml` still may not hold any key.
* The worker's log writes two loggers and no traceback, and a failure is logged as an error type and a place. The
  adapter masks anything shaped like a Claude key. A test runs a job with a marked key through each failure at debug
  level, and looks for the key in the log, the error chain, the audit line and the job.
* Terraform's tests hold that the value is write-only, its version is 1, and only the worker's role may read it.

## 3. No key, a wrong key, or the placeholder

| | No route needs it (today) | A route needs it |
|---|---|---|
| Parameter missing, empty or placeholder | Not read. Everything runs as now. | The job ends `MODEL_NOT_SET_UP` before any search or call, at $0. The cut and the dollars are given back. |
| Parameter Store does not answer | Not read. | The same code, with the store's error type in the log. |
| Wrong, disabled or deleted key | Not read. | Anthropic answers 401. The job ends `MODEL_NOT_SET_UP`. A link job has cost $0 and is given back. A sentence job has paid for its reading, so the cut counts at that cost. |

The worker still **starts** without the key. The log names the parameter and never its value. A test runs today's routes
with no key and asserts that the parameter is never asked for.

## 4. The two spending limits

**Our limit comes first: $0.75 a cut.** Before each call, the guard adds what the job has spent to the call's worst case,
and refuses the call if that passes $0.75. This code does not change. The worst case is one token for each byte of input
plus the whole answer allowance of 16,384 tokens.

| Text sent | Sonnet 5.5 or 5.6 ($2 in, $10 out per million) | Sonnet 4.6 ($3, $15) |
|---|---|---|
| 20 KB | $0.204 | $0.306 |
| 40 KB | $0.244 | $0.366 |
| 100 KB | $0.364 | $0.546 |
| 200 KB | $0.564 | $0.846, refused |

* The answer allowance alone is $0.164 a call on Sonnet 5.5 or 5.6. As a job's first call, an article of up to about
  293 KB fits. On Sonnet 4.6 it is about 168 KB.
* `card.select` sends the whole article. `card.markup` sends the chosen passage, and `card.mark_again` sends markup's
  request again, so both are far smaller. A repair costs about what its first call did, because it sends that text again.
* Six calls at their worst case would pass $0.75 on the allowance alone ($0.98). They do not, because the guard counts
  what earlier calls really cost. A late repair or second question can still be refused. A refused second question keeps
  the first card.
* The caps by day and month, and the $0.75 reservation, do not change.

**Anthropic's limit is second:** $10 a month in dev's workspace and $30 in prod's. ADR-0023 records that it can lag by
about two hours. I found no figure for the lag in the pages I read.

**The month's report (`v1-e05-t27`).** The total already counts each web cut once, from the job table. The comparison
with AWS's bill is what goes wrong: it treats every web cut as an AWS charge. If $5 of web cuts went to Anthropic, up to
$5 that AWS billed above our own log would disappear from the total.

The fix is one new number on the existing tallies, the part of each job that went to Anthropic. The report shows it as
its own line and leaves it out of the AWS comparison. If a job's cost is unknown, its whole $0.75 goes there. Older
builds ignore the number, and a missing number reads as 0. It needs no Terraform change. The Console's bill is not read,
so nothing there is counted a second time.

## 5. Each way a call can fail

In every row the job ends, no other article is started, and nothing goes to another model or provider. Only a rate limit
or a server error is sent again, to the same model, up to the route's three attempts, as now.

**These rules apply to calls sent to Anthropic.** A job on Bedrock keeps today's behaviour. If the failed call is the
second question about a card already cut, the first card is kept and the job ends `DONE`, as `v1-e09-t58` rules.

| What happened | How it shows | Outcome code | The count and the dollars |
|---|---|---|---|
| Declined by Anthropic's safety checks | HTTP 200, `stop_reason: "refusal"` | `MODEL_DECLINED` (exists) | The cut counts, at its real cost |
| Our $0.75 cap | The guard refuses before sending | `LIMIT_REACHED` (exists) | The cut counts, at its real cost |
| A spend limit we set at Anthropic | HTTP 400, message starts "You have reached your specified" | `MODEL_LIMIT_REACHED` (new) | Given back at $0; otherwise counts at its real cost |
| The account's own monthly cap, or a billing problem | HTTP 429 with code `enforced_spend_limit_reached`, or 402 | `MODEL_LIMIT_REACHED` | The same |
| Rate limit | Any other 429 | `MODEL_UNAVAILABLE` (exists) | The same |
| Any other refused request (added by the PM) | HTTP 400, 404, 413 and the like | `MODEL_UNAVAILABLE` | The same. Not sent again, not repaired |
| Outage | HTTP 500 and above, or no connection | `MODEL_UNAVAILABLE` | Cost unknown: the cut and the whole $0.75 are kept |
| Timeout | No answer within the call's time | `TOOK_TOO_LONG` (exists) | Cost unknown: the cut and the whole $0.75 are kept |
| Bad key | HTTP 401 or 403 | `MODEL_NOT_SET_UP` (new) | Given back at $0; otherwise counts at its real cost |

**What the coach sees.** The worker's log and the audit line hold the job's id and the code. `tub cutting usage` shows
each account's cuts and dollars as now, and gains one number, **declined**. It never shows the sentence, the category or
Anthropic's explanation, and none of the three is stored.

**Two versions of the student's words.** The PM chose version A for all six. It is on the page already where the code existed.

| Code | Version A | Version B |
|---|---|---|
| `MODEL_DECLINED` | The AI declined this request. Try another article or sentence, or ask your coach. | The AI's safety checks turned this request down, so no card was cut. Try another article or sentence, or ask your coach. |
| `LIMIT_REACHED` | This cut reached its spending limit before a card was finished. | This article cost too much to finish. Try a shorter one. |
| `MODEL_LIMIT_REACHED` | Card cutting has used up this month's money. Tell your coach. | The team's monthly limit for the AI is used up, so no card can be cut right now. Tell your coach. |
| `MODEL_UNAVAILABLE` | The model that cuts cards did not answer. Try again in a few minutes. | The AI is not answering right now. Try again in a few minutes. |
| `TOOK_TOO_LONG` | The cut took too long, so it was stopped. Try again. | The AI took too long to answer, so the cut was stopped. Try again, or pick a shorter article. |
| `MODEL_NOT_SET_UP` | Card cutting is not set up right now. Tell your coach. | Our connection to the AI is not working. Trying again won't help yet, so tell your coach. |

**Notes on the table:**

* **A decline is asked twice today.** The adapter reports it as a bad answer, so the guard sends the same text again as a
  repair. Anthropic says that the same model usually declines again. The adapter marks a decline, and the worker stops on it. The wording inside today's error does not change, because recorded runs depend on it. The command line and
  the evaluations keep their behaviour.
* **A decline may cost nothing, and we count it anyway.** [Some categories are not billed before any
  output](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/pricing), but the answer does not
  say which rule applied. We record its tokens at list price, so we can only overstate.
* **The 400 has no code to branch on.** Anthropic's
  [rate limits](https://platform.claude.com/docs/en/api/rate-limits#setting-your-own-spend-limit) page gives the status
  and the message's first words, and its error guidance says not to match messages. This is the one place we would, and
  the fallback is safe.
* **An outage can use up a student's day.** Two unknown costs are the $1.50 daily cap. That is `v1-e42-t03`'s rule, and I
  do not propose changing it here.
* **We never turn on Anthropic's fallback setting,** which would re-run a declined request on another model. The request
  test in section 7 would catch it.

## 6. An older tub, and which is deployed first

**The tub goes first.**

* The store turns a job's code into a known value. An unknown one fails the read. "Cut a card" reads all of the student's
  jobs, so one such job breaks the page, the job page, delete and new cuts for that student until the job expires, up to
  seven days.
* An older tub also tells the student that the text goes to Amazon, which keeps nothing, while a new worker sends it to
  Anthropic. The company is read from the tub's own copy of the routing file.

`MODEL_DECLINED` is already known to `52d162c9`, the commit dev's tub and worker run. Only the two new codes are not.
ADR-0021 (7) asks for the worker first when card types change. Cutting is off for both deploys, so no job runs in
between and the two rules do not collide. Rolling the tub back below this build is safe only once no job holds a new code.

## 7. The whole request

I built one with the installed SDK (`anthropic` 2.20.0) against a stand-in transport, with no network.

| Part | What it holds |
|---|---|
| Address | `POST https://api.anthropic.com/v1/messages` |
| `model`, `max_tokens` | From the routing file |
| `system` | The prompt's fixed text |
| `messages` | One user message, filled in from the variables below |
| `output_config` | The answer's JSON schema and the effort |
| Headers about the request | `host`, `accept`, `accept-encoding`, `connection`, `content-type`, `content-length`, `anthropic-version` |
| `authorization` | The key |
| `user-agent` and `x-stainless-*` | The SDK's version, the language and its version, the operating system and processor type, the timeout and the retry count. They describe the program. |

**What fills the user message:** `card.select` sends the research need, the numbered article and the card type.
`card.markup` sends the need, the tag and the chosen passages. `card.mark_again` sends markup's request again. A repair
sends the first call's request again, with the prompt's name, the answer's schema and a list of what was wrong. It never
sends the unusable answer.

**What is not there:** a username, an account id, a school or team code, the job's id, the topic, the link, `metadata`, a
user id, a workspace id or a feedback call.

**The test** runs whole jobs, from a sentence and from a link, through the real container, with a stand-in only at the
network's edge:

* The job's owner, account, school, team code and job id are distinctive made-up words. None may appear in any byte of
  any request, headers included.
* The body's fields and the headers must equal a list written by hand, so a new field fails until someone allows it.
* It is shown failing first, with a user id planted in `metadata` and a username planted in the prompt.

**What no test can hold:** a student may type a name into their own sentence, and that sentence is sent.

## 8. The coach's steps for the key

They are in [the runbook](../runbooks/cut-worker.md#the-anthropic-key-v1-e42-t14), for dev and then for prod, with what each step
shows, how to replace the key and how to turn it off at once. Rulings 1 and 11 changed steps 3 and 6.

## 9. The Terraform change

These counts come from reading the module, and match the PM's own reading. No plan has been run. The provider key names' output
also gains an entry, which a plan shows as a change to an output and counts in neither figure.

**Dev: 1 to add, 2 to change, 0 to destroy.**

```text
create module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]
update module.tub_cut.aws_iam_role_policy.worker: policy
update module.tub_cut.aws_lambda_function.worker[0]: environment
```

The policy gains one parameter's name in a statement that exists. The function gains one variable.

**Prod: 2 to add, 6 to change, 0 to destroy,** in one plan with `v1-e42-t09`'s half: dev's three lines, and these five.

```text
create module.evidence_search.aws_cognito_user_group.card_cutting
update module.evidence_search.aws_iam_role_policy.function: policy
update module.evidence_search.aws_lambda_function.pilot: environment
update module.evidence_search.aws_ssoadmin_permission_set.accounts[0]: description
update module.evidence_search.aws_ssoadmin_permission_set_inline_policy.accounts[0]: inline_policy
```

One plan hides nothing. The two halves are in different modules and share no resource, and the runbook's function refuses
any plan that is not exactly the lines it expects. That function changes in this pull request. If prod's half of `v1-e42-t09` is applied before `main` holds this task, prod's
plan is dev's three lines, so for prod the function accepts exactly the eight or exactly the three.

The new declined count needs no permission. The coach's role may already read those tallies.

## 10. A worker built before this task, and one promotion with `v1-e42-t13`

**An older worker refuses to start** when its own routing file names a route off Bedrock. The deploy's read-back shows
`CutWorkerFailed` with `ConfigurationError`, and by then the function already runs the bad image. No job runs and nothing
is spent.

**A promotion alone cannot cause that.** The image holds the routing file of the commit it was built from. Changing the
file on `main` does not reach a deployed worker.

**One promotion can safely carry both,** because no commit on `main` would then hold the route without the code. It needs
this task merged into `dev` before `v1-e42-t13`, which its `dependsOn` already asks for.

**The order after that promotion, for prod, with cutting off throughout:**

1. Plan, the PM's word, and the apply (section 9).
2. The workspace, limits, key and stored check (the runbook's nine steps).
3. Deploy the tub.
4. Deploy the worker (`v1-e42-t11`), which reads itself back.
5. Run the key check (section 8).

If the worker is deployed before the key is stored, every job ends `MODEL_NOT_SET_UP` at $0. Nothing is sent and nothing
is spent.

**Dev's worker reads prod's routing file too.** So dev needs its apply and key before anyone deploys a build that holds
`v1-e42-t13`'s route there. I recommend doing dev's as soon as this task is on `dev`, so the key check is proved early.

## 11. What can merge first, and what needs an operator

**The whole pull request can merge and change nothing.** No route leaves Bedrock, no key is read, the variable is
optional, and Terraform and both deploys are the operator's. Three things do differ, and only when the next build is
deployed: the tub reads an unknown code safely, `tub cutting usage` has a declined column (0), and the month's report has
an Anthropic line ($0).

| Operator step | When |
|---|---|
| Dev's plan, the PM's word, the apply | After this merges into `dev` |
| Dev's workspace, limits, key and stored check | After dev's apply |
| Dev's tub, then dev's worker, then the key check | After that |
| Prod's steps, in section 10's order | After the promotion that carries `v1-e42-t13` |

No step is done on a Wednesday, except turning cutting off.

## What was checked

* **Read:** the files and specs the PM named, and prod's routing, pricing and promotion files.
* **Anthropic's public documentation, 2026-12-26:** the pages linked above, and [Workspaces](https://platform.claude.com/docs/en/manage-claude/workspaces),
  [Claude API errors](https://platform.claude.com/docs/en/api/errors), [Get your Claude API key](https://platform.claude.com/docs/en/get-api-key),
  [Refusals and fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback) and [Workload Identity
  Federation](https://platform.claude.com/docs/en/manage-claude/workload-identity-federation).
* **Run, offline:** one request through a stand-in transport, to list its fields and headers, and the arithmetic in section 4.
* **Not checked:** the coach's Console, any AWS account, and which commit prod's tub runs. Dev's `52d162c9` is from the runbook.

## Each new behaviour, shown failing first

The tests were written first and run over wiring that called Anthropic and refused nothing (`b222d56`). The logs were read for
the reason of each failure.

| Behaviour | Failing first | Now |
|---|---|---|
| Each row of section 5, for a job's first call and for a later one (30 cases) | 25 failed: the job walked on to another article, sent a repair, or ended with another code | Pass |
| The calls allowed, by name, when the worker starts and when a call is made | `DID NOT RAISE ConfigurationError`, 10 cases | Pass |
| No key, a placeholder, or something that is not a key: `MODEL_NOT_SET_UP` at $0 | Failed: the jobs ended `DONE` | Pass |
| The key check's four words | Failed: it said `not-reached` to everything | Pass |
| A decline is not repaired, and is counted | Failed: a fourth request was sent | Pass |
| The log holds the status and the type | Failed: no such line | Pass |
| Anthropic's part of a job, of the tallies and of the month's report; an unknown code on the tub; the spend limit's words; the spent cap | 14 and 15 failed in the core's and CLI's two parts | Pass |
| The function's third key and its setting (Terraform) | The pins for two keys and six names failed | 14 of 14 Terraform tests pass |
| `--check-anthropic-key` | 7 failed: "unrecognised argument" | Pass |
| The runbook's two lists for prod and one for dev, and the guard for an older checkout | 12 failed | Pass |
| `store_cut_worker_key`'s two refusals, and the limit before the key | 5 failed | Pass |
| The import contract | `lint-imports`: 23 kept, 1 broken | 24 kept, 0 broken |

**Some tests passed from the start,** because they hold something that was already true. I showed that each can fail, by planting
a break in a copy of the commit. All eight were caught, by an assertion each time:

| Break planted | Caught by |
|---|---|
| The key is read for every job | Today's routes with no key, a placeholder and a key |
| The request gains a field that says who asked | The whole request, for a sentence and for a link |
| The log repeats Anthropic's message | The key in the log, and the status and type alone |
| A job writes the key to its log | The key in the log, three cases |
| The key check writes the key to its log | The key check, four cases |
| Every 4xx is sent again | Six rows of the table |
| A finished card is thrown away when the second question fails | The second question, five cases |
| Claude Sonnet 5.6's price is doubled | The worst case, and nothing sent past $0.75 |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-cut-worker-reaches-the-newer-model` | Built | Its command passes. `ac5` is open |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the worker starts with the allowed calls and refuses others by name | PASS | `pytest packages/debate_workers/tests/test_cut_job_anthropic.py` → 66 passed; `test_cut_job_allowed_calls.py` → 13 cases passed; failing first above |
| ac2, nothing in the request says who asked, and the key is in no log, error, state or plan | PASS | `test_nothing_a_cut_job_sends_anthropic_says_who_asked` lists every header and field; the log tests run at debug level; `terraform test` → 14 passed, the write-only value among them |
| ac3, a decline, a spend limit and an outage each end the job with their own message | PASS | 15 rows, each for a first and a later call: the code, the requests sent, no second article, the count and the dollars |
| ac4, each call is held to the $0.75 and the month's report counts it once | PASS | The dearest four calls come to $0.66336; a job that spent $0.60 on its first call is refused its second; `test_month_spending.py` and `test_usage_command.py` |
| ac5, dev's plan is read and the runbook's check passes (operator) | NOT RUN | Needs the merge, dev's plan and apply, the key, and both deploys |
| Node: `uv run pytest packages/debate_workers/tests` | PASS | Run as two parts, with `.venv/bin/python -m pytest` → 66 and 103 passed |

## Checks run

| Check | Result |
|---|---|
| The core's cut job, month's report, Claude adapter and job store tests | 442 passed |
| Tests of the code that shares the adapter, and of the structured-output guard | 1,278 and 174 passed |
| The always-run group (`tests/architecture`, `tests/specs`, the CLI's wiring) | 410 passed |
| The tub's cut pages and routes in `packages/debate_api/tests`, unchanged | 118 passed |
| `tub cutting`, `usage`, and `tests/smoke/test_usage_smoke.py` | 54 passed |
| The deploy script and both runbook test files | 158 passed |
| `tests/docs` and `tests/infrastructure` | 412 passed |
| `ruff check`, `ruff format --check`, `pyright` on the whole project, `check_thin_handlers.py`, `shellcheck` | Clean |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions`, `uv lock --check` | OK |
| `terraform fmt -check`, `validate` for the module, dev and prod, and `terraform test`, all offline | OK, 14 passed |

**Left to the pull request's CI.** `scripts/affected_tests.py` says that the whole selection is affected, because
`packages/debate_workers/pyproject.toml` is shared test ground. So the affected set was not run here (working agreement 10), and
`ci` must be green before the merge. That includes the rest of `tests/smoke` and `packages/debate_cli/tests/bucket_mode`.

**Not checked:** the worker's image was not built, because that needs Docker and is the operator's rehearsal. The Console's
screens are from Anthropic's documentation. The branch has not been synced with `dev`, which merges with no conflict as of today.

## Files changed

* **Rules, in `debate_core`:** `application/cut_jobs` (`allowed_calls.py` is new), `application/errors.py`,
  `application/month_spending.py`, `integrations/claude_platform`, `integrations/cut_jobs`, `integrations/models/usage.py`, and
  the fake and contract for the job store.
* **The worker:** `container.py`, `configuration.py`, `cut_handler.py`, and its `claude` extra in `pyproject.toml` and `uv.lock`.
* **The CLI:** `tub cutting usage` gains "Declined", and `usage --month` gains the Claude API line under web cuts. Both are
  added to the JSON as `declined` and `anthropic_usd`.
* **Terraform:** `infrastructure/modules/tub_cut` and the two environments' output descriptions.
* **Scripts and contracts:** `scripts/tub_cut_deploy.sh`, and two import contracts in the root `pyproject.toml`.
* **Documents:** the runbook; ADR-0021, four dated notes; `claude-api-provider.md`; `branching-and-environments.md`, "Model
  spend"; comments in `config/cut_worker.toml`.

No template, style, route, pin, prompt, threshold or cap changed.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 154 cases, 66 of them in the new `test_cut_job_anthropic.py` | 11 cases | About 47 for the new worker file in one process on a busy Mac, and an estimated 15 for the rest |

Of the 11, seven are the runbook's cases under new names. The others are replaced: the worker refusing every route off Bedrock
(2, now 5), the worker never reaching the Claude SDK (1, now 2), and a declined request's message (1, now 3).

## Deviations from the spec

All were ruled on by the PM on 2026-12-26. The next PM batch wrote them into the spec, and it is on `dev` already.

* **Packages the spec did not list,** each allowed: `debate_core.integrations.claude_platform` and `.cut_jobs`,
  `scripts/tub_cut_deploy.sh` and `tests/scripts`, the root `pyproject.toml`, `packages/debate_workers/pyproject.toml`, `uv.lock`
  and `docs/process`. `tests/architecture/test_import_contracts.py` changes with the contracts. `packages/debate_api/tests` and
  `tests/smoke` needed no change.
* **`card.mark_again` and its repair** are allowed wherever the spec names `card.select` and `card.markup`.
* **ADR-0023 is not touched.** The PM adds its dated line.
* **`v1-e42-t13`'s forbidden line** was reworded on `dev` by the PM.

## Decisions and assumptions

* The rules that end a job at once apply only to calls sent to Anthropic. A job on Bedrock behaves as it did.
* The key check needs no route to Anthropic, so dev's key can be proved as soon as this is deployed there.

## Operator follow-ups

1. Charlie confirms the two new sentences: "Card cutting has used up this month's money. Tell your coach." and "Card cutting is not
   set up right now. Tell your coach."
2. After the merge, never on a Wednesday: dev's plan, the PM's word, the apply, the limits, the key, dev's tub, dev's worker, the
   key check and the role check, in [the runbook's](../runbooks/cut-worker.md#the-anthropic-key-v1-e42-t14) order. That is `ac5`.
3. Prod's steps, after the promotion that carries this task.

## Follow-up work

* Signing in to Anthropic from AWS with no stored key: the PM has filed it as `v1-e42-t16`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, partial: ac1 to ac4 hold. ac5 is the operator's, after the merge.

- **Read:** the code, the Terraform, the runbook and the tests, not only this report. With no route on Anthropic the key is never asked for, and today's Bedrock calls are unchanged. The key reaches no log, plan, state, answer or stored job. A spent limit is recognized strictly and never tried again. Only `card.select`, `card.markup`, `card.mark_again` and their repairs may leave Bedrock.
- **The six departures are all accepted.** A decline that cost $0 still counts, as ruled.
- **Tests:** I planted nine faults and eight were caught. The ninth is the check on the shape of the error type written to the log, which no test covers. It is small and does not hold the merge.
- **The whole suite was run, merged with dev at 819bec5b:** 28,918 passed. All but four of the failures are ones my container shows on dev too.
- **One test had to be corrected.** The four others came from `test_the_key_check_answers_with_one_word_and_touches_no_cut_job`. It left the worker's log handler in place, so a log test that ran after it could fail, depending on the order. On its first case it also listened to nothing, because the handler removes the test's own listener. The correction is four lines in that test, written by the PM and committed with this review. The worker package's tests then passed five times out of five. No product code changed.
- **CI must be green before the merge.** The worker's image is first built in the operator's rehearsal.
- **For the PM's next batch:** the promotion runbook's row for prod's v1-e42-t09 apply, and ADR-0021's note, which says the topic is sent to Anthropic when the request does not hold it.
