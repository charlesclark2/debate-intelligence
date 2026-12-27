# Session report: v1-e42-t14-the-cut-worker-reaches-the-newer-model

| | |
|---|---|
| Task | `v1-e42-t14-the-cut-worker-reaches-the-newer-model` — The cut worker may send the two card prompts to Claude through Anthropic, and nothing else |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t14-the-cut-worker-reaches-the-newer-model.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t14-the-cut-worker-reaches-the-newer-model.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t14-the-cut-worker-reaches-the-newer-model` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling |

## Summary

**This is the proposal the spec asks for, and nothing else.** No code, infrastructure, key, model call or deploy has
been made. Building starts after the PM rules on the questions below.

The design is small: prod's routing file may send `card.select` and `card.markup` to Claude through Anthropic, the
worker refuses everything else twice, and today's routes run exactly as now with no key stored.

What the PM should look at first:

1. **Anthropic reports a spend limit we set as HTTP 400, not 429.** Our adapter and runbook expect 429, so today it
   would look like a rejected request. Section 5 says how the worker recognises it.
2. **The key should be a service account's**, limited to one workspace. It keeps working when a person leaves.
3. **The tub is deployed before the worker.** A tub that meets an outcome code it does not know breaks that student's
   whole "Cut a card" page for up to seven days.
4. **The month's report would hide some spending** if web cuts leave Bedrock and nothing else changes. Section 4 has
   the fix.
5. **The spec's package list is too short** for this work (Deviations).

## Already ruled

* `card.mark_again` and its repair are among the calls that may go to Anthropic (PM, relayed 2026-12-26).
* One promotion may carry this task and `v1-e42-t13`.
* This task merges after `v1-e09-t70` and before `v1-e42-t15`.

## Questions for the PM

| Question | Recommendation |
|---|---|
| **The key's kind and life.** Service account, personal or workspace key? With an expiry or without? | A service account key for one workspace, with **Never** as its expiry, replaced each summer. An expiry date would stop cutting on that day. |
| **Two new outcome codes?** `MODEL_LIMIT_REACHED` (Anthropic's spend limit) and `MODEL_NOT_SET_UP` (no key, placeholder or refused key) | Yes. In both, trying again does not help and the coach has to act, which no message says today. |
| **Recognising our own spend limit.** Anthropic gives it no error code. May the worker compare the start of the error's message? | Yes, for this one choice of words. If Anthropic rewords it, the job still ends, unsent elsewhere, as `MODEL_UNAVAILABLE`. |
| **A timeout's code.** `TOOK_TOO_LONG` or `MODEL_UNAVAILABLE`? | `TOOK_TOO_LONG`. It exists, and its words are true. |
| **A declined request's count.** Does the cut count? | Yes, at its real cost, which is `v1-e42-t03`'s rule as it stands. |
| **A refused key after the sentence was read.** The reading on Bedrock was paid for, so `v1-e42-t03`'s rule counts the cut. Keep that? | Yes. The check in section 8 finds a bad key before a student does. |
| **An unknown outcome code on the tub.** Read it as `INTERNAL_ERROR` from now on? | Yes, unless `v1-e09-t70` has already done it. The next new code then breaks no page. |
| **A key check that costs nothing,** run in the deployed worker? | Yes. The read-back never reads a key, so without this `ac5` needs a paid cut. |
| **One Terraform plan for prod,** with `v1-e42-t09`'s waiting half? | Yes: 2 to add, 6 to change, 0 to destroy, each line checked by name. |
| **The month's report.** Keep Anthropic's part of web cuts in the tallies and out of the AWS comparison? | Yes. |
| **The dev command line's $240.** Put it on the Default Workspace before the organization's limit rises? | Yes, if the Console shows that the $240 is the organization's. Otherwise dev's command line could spend the web's share too. |
| **Spec changes** listed under Deviations | Approve them before the build starts. |

The coach also picks one of two wordings for each message in section 5.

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
| Outage | HTTP 500 and above, or no connection | `MODEL_UNAVAILABLE` | Cost unknown: the cut and the whole $0.75 are kept |
| Timeout | No answer within the call's time | `TOOK_TOO_LONG` (exists) | Cost unknown: the cut and the whole $0.75 are kept |
| Bad key | HTTP 401 or 403 | `MODEL_NOT_SET_UP` (new) | Given back at $0; otherwise counts at its real cost |

**What the coach sees.** The worker's log and the audit line hold the job's id and the code. `tub cutting usage` shows
each account's cuts and dollars as now, and gains one number, **declined**. It never shows the sentence, the category or
Anthropic's explanation, and none of the three is stored.

**Two versions of the student's words.** Version A is on the page already where the code exists.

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
  repair. Anthropic says that the same model usually declines again. The adapter will mark a decline, and the worker will
  stop on it. The wording inside today's error does not change, because recorded runs depend on it. The command line and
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

**Nothing here is to be run now.** These become a section of `docs/runbooks/cut-worker.md`, one screen or block at a time.
Dev comes first. Prod's are done only when prod's worker is about to be deployed with the key.

**Dev:**

1. **Make the workspace.** Console, [Workspaces](https://platform.claude.com/settings/workspaces). Create `web-cuts-dev`.
   *It shows* the new name in the list.
2. **Set its limit before any key exists.** [Spend limits](https://platform.claude.com/spending/spend-limits), under
   **Workspace limits**: choose `web-cuts-dev`, **Set limit**, $10. *It shows* a monthly spend limit of $10.
3. **Look at where the $240 is,** on the same page. If it is the organization's, choose the Default Workspace first and
   set $240 there. *It shows* $240 beside the Default Workspace. Anthropic notes that a limit there may not stop use from
   the Console itself.
4. **Raise the organization's limit** with **Adjust limit**, from $240 to $250. *It shows* $250. If the page refuses, the
   account's own cap is lower: stop and tell the PM.
5. **Make the service account.** [Service accounts](https://platform.claude.com/keys/service-accounts): create
   `cut-worker-dev`, then **Add to workspace**, `web-cuts-dev`, as a Workspace Developer. *It shows* the workspace on the
   account.
6. **Make the key.** [API keys](https://platform.claude.com/keys/api-keys), **Create key**, and **Somewhere else** if it
   first offers other ways. Expires: **Never**. Linked account: `cut-worker-dev`. Scope: `web-cuts-dev`. *It shows* the
   key once. Copy it, and leave the window open until the next step says `2`.
7. **Store it.** The function hides what is pasted. It gains two refusals for this key: one that does not start as a
   Claude key does, and one that is already in `dev.env` or `prod.env` on this Mac.

   ```bash
   store_cut_worker_key dev anthropic-key
   ```
   *It shows* `2`.
8. **Clear the clipboard.**

   ```bash
   pbcopy < /dev/null
   ```
   *It shows* nothing.
9. **Check that it is stored, without showing it.** The block for the two search keys, with this name added. *It shows*
   the parameter's name, `2`, `False` and the key's length.
10. **Check it from the worker,** once dev's worker is this build.

    ```bash
    scripts/tub_cut_deploy.sh dev --check-anthropic-key
    ```
    *It shows* `{"anthropic": "accepted"}`. The other answers are `no-key`, `refused` and `not-reached`.

**The check** sends the worker `{"check": "anthropic-key"}`. The worker reads its own key and asks Anthropic for its list
of models, which is not billed and holds none of our text. It proves that the parameter, the permission, the network and
the key work. The API keys page shows which workspace the key belongs to. The check does not prove that a cut works or
that money is left; a trial cut in dev does.

**Prod** is the same with `prod`, `web-cuts-prod` and `cut-worker-prod`. The workspace's limit is $30, and the
organization's rises by $30, from $250 to $280. `v1-e42-t13` adds prod's command line and its $70 later, to $350 at most.

**Replace a key.** Make a second key as in step 6 and store it as in step 7 (*it shows* the next number). Run the check in
step 10. Then **Disable** the old key in the Console, run the check again, and **Delete** the old key. Jobs read the key
when they start, so nothing is deployed.

**Turn it off at once.** Two steps, in this order. The first stops new cuts. The second stops a running one at its next
call.

```bash
uv run debate-research tub cutting off --env dev
```
*It shows* `Cutting is off in dev.` and what that stops. Then **Disable** the key on the API keys page. **Re-enable** undoes it.

## 9. The Terraform change

These counts come from reading the module. No plan has been run.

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
any plan that is not exactly the lines it expects. **That function must change in this same pull request:** it expects
five lines today, and from the day `main` holds this task it would refuse prod's plan. If prod's half of `v1-e42-t09` is
applied before then, prod's plan is dev's three lines, so the function accepts that list too.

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
2. The workspace, limits, key and stored check (section 8, steps 1 to 9).
3. Deploy the tub.
4. Deploy the worker (`v1-e42-t11`), which reads itself back.
5. Run the key check (section 8, step 10).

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

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-cut-worker-reaches-the-newer-model` | Not started | Waits for the PM's ruling on this proposal |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the worker starts with the allowed calls and refuses others by name | NOT RUN | Proposal only (section 1) |
| ac2, nothing in the request says who asked, and the key is in no log, error, state or plan | NOT RUN | Proposal only (sections 2 and 7) |
| ac3, a decline, a spend limit and an outage each end the job with their own message | NOT RUN | Proposal only (section 5) |
| ac4, each call is held to the $0.75 and the month's report counts it once | NOT RUN | Proposal only (section 4) |
| ac5, dev's plan is read and the runbook's check passes (operator) | NOT RUN | Needs the build, the apply and the key |
| Node: `uv run pytest packages/debate_workers/tests` | NOT RUN | No code has changed |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None has been acted on. These need the PM before the build.

* **Packages the spec does not list.** The work also touches:
  * `debate_core.integrations.claude_platform`: marking a decline, a spend limit and a timeout.
  * `debate_core.integrations.cut_jobs`: the two new tallies, and reading an unknown code safely.
  * `scripts/tub_cut_deploy.sh` and `tests/scripts`: the key check.
  * `pyproject.toml`: `debate_workers` is on the import contract that forbids reaching the Claude SDK. It moves to the form
    the command line and API use, which forbids only a direct import.
  * `packages/debate_workers/pyproject.toml` and `uv.lock`: the worker's image gains the `claude` extra. The SDK is already
    in the lock file.
  * `docs/process/branching-and-environments.md`: "Model spend".
  * `packages/debate_api/tests` and `tests/smoke`: only where a pinned message or JSON key changes.
* **This spec's own words** name `card.select`, `card.markup` and their repairs, in its description, `forbidden` and `ac1`.
  They need `card.mark_again` added, as ruled.
* **ADR-0023's amendment, point 1,** says "two calls". It needs a dated line recording the same ruling. I would write it in
  this task. Data-use policy 1.27 is the PM's to judge, and I propose no change to it.
* **`v1-e42-t13` forbids** "A promotion before policy version 1.27 and v1-e42-t14 are on main". That rules out the one
  promotion now allowed. It could say: "A promotion that does not hold v1-e42-t14, or before policy version 1.27 is on main".

## Decisions and assumptions

* No route, pin, prompt, threshold or cap changes, and cutting stays off.
* `v1-e09-t70` merges first and also adds an outcome. If it makes the tub read an unknown code safely, this task reuses that.
* The stop-at-once rules in section 5 apply only to calls sent to Anthropic, so a Bedrock job behaves as it does today.

## Operator follow-ups

None now. The commands in section 8 are drafts for the runbook, and two of them do not exist yet.

## Follow-up work

* Signing in to Anthropic from AWS with no stored key (section 2), for the PM to file or refuse.
* `docs/runbooks/claude-api-provider.md` and the adapter's comments say that a spent limit shows as a rate limit. This task
  would correct both.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
