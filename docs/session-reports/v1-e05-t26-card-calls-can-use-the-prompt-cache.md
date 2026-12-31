# Session report: v1-e05-t26-card-calls-can-use-the-prompt-cache

| | |
|---|---|
| Task | `v1-e05-t26-card-calls-can-use-the-prompt-cache` — The card calls can use the providers' prompt cache, and every cached token is counted at its price |
| Spec | [`plan_specs/v1/e05-model-router/t26-card-calls-can-use-the-prompt-cache.yaml`](../../plan_specs/v1/e05-model-router/t26-card-calls-can-use-the-prompt-cache.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t26-card-calls-can-use-the-prompt-cache` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is a proposal. No code was written and no model was called.** The PM rules on the [questions](#questions-for-the-pm) first.

**Recommendation: build only a small version of [part 3](#3-counting-cached-tokens-on-its-own), then close the task.** Caching works,
but it would save too little:

* **The last ten recordings cost $13.72. Caching would have saved at most $1.42** (counted).
* **Everything recorded so far, 53 recordings in 26 days, cost $83.99. The most it could have saved is $5.81** (counted).
* **The next two months: about $1.70** (estimated), or about $4.40 if the task on hold also runs. Both are under the $5 line.
* **No provider caches our calls unasked today,** by their documentation and by our own saved calls. So part 3 is a guard against a
  later change. It fixes no loss happening now.

**Look first at** [what the spec has wrong](#deviations-from-the-spec), and at question 6: our Bedrock price for Sonnet 4.6 may be 10% too low.

"Counted" means added up from saved calls or committed reports. "Estimated" means worked out from an average or an assumption.

## Proposal

### The provider facts, read again

Read on 2026-12-30, in the [Claude caching guide][cc], [Claude pricing][cp], [structured outputs][cs], [effort][ce],
[Claude Platform on AWS][ca], the [Bedrock caching guide][bc], [Bedrock's token usage][bu] and [cross-Region inference][bx].

| Fact | What the page says now | Source |
|---|---|---|
| Smallest prefix that is cached | 1,024 tokens on Sonnet 4.6; 512 on Sonnet 5.5, Sonnet 5.6 and Haiku 5.5; 4,096 on Haiku 4.5. The same on both providers. A shorter one is not cached, with no error | [Claude][cc], [Bedrock][bc] |
| Price of storing | 1.25 times the input price for five minutes, 2 times for an hour | [Claude][cp] |
| Price of reading | 0.1 times the input price on Sonnet 4.6, Haiku 4.5 and Haiku 5.5. **0.05 times on Sonnet 5.5 and 5.6** | [Claude][cp] |
| Lifetime | Five minutes or an hour. Each read starts it again at no cost | [Claude][cc], [Bedrock][bc] |
| When an entry can be read | Only once the first answer has begun | [Claude][cc], [Bedrock][bc] |
| A change of schema | Starts a new entry | [Claude][cs]. On Bedrock our schema is sent as a tool, which comes first in the prefix, so the same follows |
| A change of effort | "Can invalidate" the entry | [Claude][ce] |
| Caching without being asked | Bedrock, on Claude models: "Requests without cache controls aren't cached." Claude's guide only describes opting in, and never says outright that nothing else caches | [Bedrock][bc], [Claude][cc] |
| The plain input count | Leaves out cached tokens, on both. All input is plain + written + read | [Claude][cc], [Bedrock][bc] |
| Bedrock's cross-Region profile, which we use | **It can lose reads.** A request served in another Region writes a new entry, and busy times "may lead to increased cache writes" | [Bedrock][bc] |
| A long prompt's threshold (Haiku 5.5) | Counts every input token, cached ones too | [Claude][cp] |

**Not checked:**

* **Bedrock's own prices, cached or not.** The [pricing page][bp] opened, but its price tables did not load. Every Bedrock saving below
  assumes Claude's multipliers.
* **Caching on Claude Platform on AWS.** That part of the page came back only as an extract, which says it is supported. We have no route there.

### 1. Reads needed, and reads we would get

The first call pays extra to store. Each read then saves 90% or 95% of the input price.

| Lifetime | Extra to store | Reads that pay for it, Sonnet 4.6 | Sonnet 5.5 and 5.6 |
|---|---|---|---|
| Five minutes | 25% of the input | 0.28, so one read | 0.26, so one read |
| One hour | 100% of the input | 1.11, so two reads | 1.05, so two reads |

| Use | Reads for each stored prompt | Does it pay? |
|---|---|---|
| **card.select, three samples of one version** | 2 | **Yes.** card.select 1.9.0 on 26 cards: 596,568 input tokens, $1.57 in all. With the five-minute cache, $0.66 less (counted) |
| **card.markup, three samples** | About 0 | **No.** Each sample marks up its own cut, so the prompts differ. `v1-e09-t26`'s arms sent 180 calls and 180 different prompts (counted) |
| **Repairs** | 0 | **No.** The repair prompt puts its own words before the article, so nothing matches. A new repair prompt would not help: about 26% of first answers would have to need a repair, and on dev's models since 2026-12-26 it is 0 of 303 selections and 1 of 195 markups (counted). On Sonnet 4.6, prod's model, it was 43 of 182 selections, or 24%, and 28% is needed. 27 of those 43 came from a trial of card.select 1.4.0, which prod does not use |
| **Cards cut one after another** | Many, but only of the instructions | **Hardly.** About 1,000 tokens are shared, worth about $0.002 a call, or $0.20 on an arm of 81 markups (estimated). On Sonnet 4.6 that is near the smallest prefix it caches |
| **Several cards from one article** | See [part 7](#7-the-article-first-prompt-a-separate-decision) | **No** |

**The five-minute cache already fits how we record.** The three samples of a cuts-only recording ran about two minutes apart, so in the
three newest (card.select 1.7.0, 1.8.0 and 1.9.0) every repeat fell inside five minutes. The hour-long cache would have saved about half as much.

### 2. What we would still record

**The last ten recordings** (counted). A recording here is one version on one set of models, with all its samples. "Saved" marks only the
prompts that did repeat, so it is the most caching could give.

| Started (UTC) | What was recorded | Commands | Cost | Saved |
|---|---|---|---|---|
| 12-26 19:22 | card.markup 2.0.0, three cards | 1 | $0.16 | $0.00 |
| 12-26 20:59 | card.select 1.4.0 and card.markup 2.2.0, 10 cards | 3 | $1.41 | $0.23 |
| 12-26 21:08 | card.select 1.1.0 and card.markup 2.0.0, 14 cards | 3 | $2.10 | $0.46 |
| 12-26 21:23 | card.mark_again 1.0.0, two cards | 6 | $0.10 | $0.03 |
| 12-27 04:47 | card.markup 2.3.0 on Sonnet 5.6 | 3 | $2.19 | $0.01 |
| 12-27 05:05 | card.markup 2.3.0 on Sonnet 5.5 | 3 | $1.26 | $0.01 |
| 12-27 19:10 | card.select 1.9.0, 26 cards | 3 | $1.57 | $0.66 |
| 12-27 19:55 | card.select 1.1.0 on 50 real cuts, once each | 1 | $3.64 | $0.00 |
| 12-27 22:41 | card.select_again 1.0.0 | 4 | $1.23 | $0.04 |
| 12-28 22:17 | card.mark_again 1.0.0, two calls | 1 | $0.04 | $0.00 |
| **All ten** | | **28** | **$13.72** | **$1.42** |

* **As they were actually run, $1.38 of that** falls inside the five-minute lifetime.
* **Marking every call of a prompt that repeats, instead of only the repeats, saves $0.71.** Marking markup costs more than it returns.
* **If "ten recordings" means the last ten commands,** they cost $6.90 and could have saved $0.69.
* Rows are rounded, so they may not add up exactly.

**Recordings planned in open specs** (estimated, from the 1.9.0 recording's $0.66 for 26 cards):

| Task | State | What repeats | Saving |
|---|---|---|---|
| `v1-e09-t76`, tag wording | Pending | card.select, three samples on dev | $0.70 |
| `v1-e09-t51`, kritik cards | Pending, needs five cards from the coach | Two card.select versions, three samples each | $1.00 (`v1-e09-t24` would have saved $1.06) |
| `v1-e09-t81`, underlining at high effort | Its recording waits for `t84` | card.markup only | $0 |
| `v1-e09-t78`, the next candidate for students | Blocked by `t84` | Uses saved selections again; held-out is recorded once | $0 |
| **Not on hold** | | | **about $1.70** |
| `v1-e09-t84`, the next card.select wording | On hold | Up to four wordings, three samples each | up to $2.70 |
| `v1-e09-t85`, a second reader picks a cut | On hold | Not designed yet | Not estimated |
| **With `t84`** | | | **about $4.40** |

`v1-e42-t21`, `v1-e43-t03` and `v1-e43-t08` may record too. Their proposals are not written, so there is no number of samples to count.

**So the saving is likely under $5, and I recommend doing only part 3.** The recording that would prove caching costs up to $1.50 by itself.

### 3. Counting cached tokens, on its own

**What happens today if a provider reports a cached token we did not ask for:**

| Router | What it does | Effect |
|---|---|---|
| Claude | Adds written and read tokens to the input, at the plain price | A read costs too much. A write costs **too little**: 20% low for five minutes, 50% low for an hour. The comment that says it never under-counts is wrong |
| Bedrock | Reads the plain count alone | Written and read tokens are **left out and cost nothing** |

**Can it happen now? No, as far as can be checked.**

* **By the documentation:** Bedrock says it does not on Claude models. Claude's guide describes opting in only.
* **By our own calls, on Bedrock:** the same prompt was sent again within five minutes 125 times, and the input count was the same all 125
  times (counted). A cached call would have reported fewer.
* **Our Claude calls can't show it.** The router adds the counts together before saving them.
* **It could happen later.** Bedrock's guide says OpenAI and Nova models cache unasked. No route uses either.

**Three ways to do it:**

| | What changes | What stays wrong |
|---|---|---|
| **A. Count and warn (recommended)** | Bedrock's router counts written and read tokens as input, as Claude's does. Both warn once, naming the model, when a call reports cached tokens nobody asked for. The wrong comment is corrected | An unasked write would be priced 20% or 50% low on its input, with a warning in the log |
| B. Full prices now | The new fields, prices and `usage` columns of [part 4](#4-the-usage-record) | Nothing, but it is code for calls we do not make, and the operator has to read more prices |
| C. Nothing | | A cached token on Bedrock would be free in our records, with no sign of it |

A changes two routers and adds about three tests. The usage line and the price file stay as they are, so installed builds are not affected.

### 4. The usage record

Needed only if caching is built.

* **Three new counts:** tokens written for five minutes, written for an hour, and read. `ModelUsage` gets the same three.
* **`input_tokens` stays every input token,** and the new counts say how many of them were cached. Old totals keep their meaning, and a long
  prompt is still priced by its full length.
* **A call that cached nothing writes today's line exactly.** An empty count is left out, as other records in the code already do.
* **Each model gets three more prices.** A model without them may not cache.
* **The ceiling before a call uses the storing price.** Except for the prompts with a measured bound, today's ceiling already leaves out the
  instructions and the schema. So "never below what a cached call can cost" needs that gap closed too, or the criterion reworded.
* **The run, day and month limits need no change.** They add up each line's cost.

**What the coach's installed build does with a new line: every model call that has a limit stops, and so does `usage`.** The installed build,
1.2.0.dev140, refuses unknown fields. I tried a made-up line on this checkout's reader, which has the same rule:

* It stops the whole month the line is in.
* **A line written on the last day of a month stops the next month too,** because the reader opens one day either side. The spec says
  only until the month ends.
* So the new build is installed first, and no cached recording is made on the last day of a month.

An older checkout also can't replay a cached recording, because the saved call holds the same new counts.

### 5. How a recording asks, and how everything else refuses

* **An option on the card recorder,** `--prompt-cache 5m`, accepted only with `--model-mode record`. It is not a setting, a profile value or
  an environment variable, so nothing can turn it on for a cut by accident.
* **One place refuses it.** `build_model_router` takes the request as an argument, off by default, and stops with an error in any mode but
  record. The web's cut worker, `cut`, auto-cut and `find` call models live, so they can't cache even if someone passes it.
* **Tests:** the cut worker's request has no marker on either provider, and asking for caching in live mode is refused.
* **The marker:** on Claude, one field beside the request, so the messages do not change. On Bedrock, a marker after the article's text.
* **Only prompts expected to repeat are marked:** card.select and the prompts that look at a fixed cut. Never card.markup or a repair.
* **The order needs no change to the runner.** Record all the samples' cuts first with `--cuts-only`, one sample after another. Then record the
  markup with `--reuse`. Both options exist. Each card's prompt comes round again in about two to four minutes.

### 6. What a report's cost says

* **`cost_usd` keeps its meaning: the cost without the cache.** 109 committed reports and seven rule modules read it to compare models. A
  cached sample would look cheaper when the model is not.
* **A second figure, the cost paid,** is written only when something was cached, so no committed report changes.
* **`cost_usd` is already not what a recording paid.** It includes answers used again from earlier recordings. `v1-e09-t26`'s Sonnet 4.6
  reports add up to $2.87, and that recording cost $1.53.
* A replay gives both figures again, because the cached counts are in the saved call.

### 7. The article-first prompt, a separate decision

**Recommended: no.** It would lose money on the way the coach cuts.

| Dev's cards, 2026-12-15 to 12-31 (counted) | |
|---|---|
| Cards saved | 211, from 169 articles |
| Articles cut more than once | 28 |
| Later cards from the same article | 42 |
| Of those, within five minutes of the one before | 18, or 8.5% of all cards. It needs 21% |
| Within an hour | 29, or 14%. It needs 51% |

* **If every cut stored its article, those 16 days would have cost $1.45 more** with the five-minute cache, and $7.19 more with the hour
  (estimated from the average of 23,279 input tokens).
* **If only repeats cost anything, the most to gain is $0.80** in those 16 days (estimated).
* **It helps card.select only.** card.markup is sent the passages and not the article, and in dev it uses another model.
* **It also needs** a new card.select version and a golden evaluation, which has cost about $5 for three samples of a whole state.
* **Not counted:** cuts that saved no card, and cuts made on the website, which are not on this Mac.

### 8. The recording that would prove it

Only if caching is ruled in. **Claude alone, on Sonnet 5.5:** about $0.40 expected (estimated), and never over $1.40.

1. Install the new build on the coach's Mac, and check that `usage` reads the month.
2. Pick five dev golden cards of ordinary length, by id, before anything is recorded.
3. Record two samples with caching off, `--cuts-only`, each capped at $0.35 and in its own folder.
4. Record two samples with caching on, the same way, one straight after the other.
5. Replay all four. Each must reproduce its recording.
6. Check that sample 1 wrote and sample 2 read, on all five cards, and that written plus read plus plain equals the uncached input count.
7. Compare the cost paid with the Claude Console's usage page for those minutes, with nothing else running. The report says whether they
   agree, and gives no billed amount.
8. **Expected:** the cached pair's input costs 0.65 of the uncached pair's, about $0.05 less. If any second read misses, stop and report it.

**Adding Bedrock** (Sonnet 4.6) brings it to about $0.90 (estimated). Each further sample would start only if what is already spent plus its
cap stays within $1.50. I recommend against it: its cross-Region profile can lose reads, and planned recordings of card.select run on Claude.

### 9. The parts, and who else changes the same files

| Part | Files | Needs |
|---|---|---|
| **Count and warn** (3A) | Both routers and their tests | Ruling 1 |
| Prices, fields and `usage` | `domain/model_contracts.py`, `integrations/models/usage.py`, `usage_router.py`, `config/model_pricing.yaml`, `commands/usage.py`, the runbook | The operator reads the cache prices |
| Asking and refusing | Both routers, `integrations/models/factory.py`, `scripts/run_card_span_eval.py`, the worker's tests | The part above, merged and installed |
| The report's two costs | `tests/evals/card_spans/runner.py`, `report.py`, `select_cuts.py` | The part above |
| The proof | None; operator | All of them |

| Open task | Shared files |
|---|---|
| `v1-e09-t31`, an unknown cost | `run_card_span_eval.py`, the cost figure in `tests/evals` |
| `v1-e05-t11`, effort for each prompt | The routing and router code |
| `v1-e42-t17`, typed and untyped routes (blocked) | `integrations/models`, the worker, `config` |
| `v1-e42-t14`, the worker and the newer model (merged, still open) | `integrations/models`, `integrations/claude_platform`, the worker |
| `v1-e09-t76`, `t81`, `t84` | `tests/evals/card_spans` |

No other worktree on this Mac changes any of these files today. `v1-e09-t26` is Succeeded, so the order the spec asks for is met.

## Questions for the PM

1. **What should this task build?** Recommended: only 3A, count and warn. Then amend the spec to that and close it. The other choices are to
   close it with nothing built, or to build all of it.
2. **If only 3A is built, is a warning enough for an unasked write priced too low?** Recommended: yes. It can't happen on any route we have,
   and the full prices would be code for calls we do not make.
3. **What would reopen caching?** Recommended: recordings approved for the next two months that would save over $5 between them. That is about
   eight card.select versions at three samples each.
4. **Article-first prompt?** Recommended: no, and no task for it. Look again if over 21% of cards come within five minutes of another from the
   same article.
5. **If you do rule caching in, may it be Claude only, five minutes only, card.select first?** Recommended: yes. It needs no change to the
   runner, and the hour-long cache saved about half as much.
6. **May the operator read Sonnet 4.6's price for a `us.` profile again on the Bedrock page?** Recommended: yes, whatever you rule above. Our
   file has $3.00 and $15.00. The Claude pricing page says Bedrock's regional and multi-Region endpoints cost 10% more than global ones, and
   $3.00 is Claude's own base price. If ours is the global price, our log is 10% low on that model: about $4.60 on the $46.36 it logged in
   December (estimated). I could not check it, because the page's prices did not load.

[cc]: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
[cp]: https://platform.claude.com/docs/en/about-claude/pricing
[cs]: https://platform.claude.com/docs/en/build-with-claude/structured-outputs
[ce]: https://platform.claude.com/docs/en/build-with-claude/effort
[ca]: https://platform.claude.com/docs/en/build-with-claude/claude-platform-on-aws
[bc]: https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html
[bu]: https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_TokenUsage.html
[bx]: https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html
[bp]: https://aws.amazon.com/bedrock/pricing/

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-calls-can-use-the-prompt-cache` | Not started | Waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1, the proposal, and the PM's ruling before any code | NOT RUN, in part | The proposal is above. The ruling is open |
| ac2, cached tokens priced and counted everywhere | NOT RUN | No code before the ruling |
| ac3, the same text with caching on or off, off by default, refused by the worker | NOT RUN | The same |
| ac4, an uncached call writes today's line; the installed build comes first | NOT RUN | The same |
| ac5, the recording that proves it | NOT RUN | The same, and it is the operator's |
| Node: Prompt caching checks pass | NOT RUN | No code, so there is nothing new to test |

### Closing checks

| Check | Result |
|---|---|
| Affected set, once: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 1,610 passed in 181 seconds. Two sentences of this report changed after it |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | All pass, on the final text |
| `ruff`, `pyright`, `lint-imports` | Not run: no code changed |

Left to the pull request's CI: `tests/smoke` and the CLI's `bucket_mode` tests.

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

Nothing was built. These statements in the spec are wrong or out of date. I did not edit it:

1. **"In dev a select's repair goes to another model."** Not since `v1-e09-t16`: a repair goes to the model of the call it repairs.
2. **card.markup's prompt is identical "in v1-e09-t26's arms".** It is not. Each sample marked up its own cut, and all 180 prompts differ.
3. **Separate commands need the hour-long cache or a changed runner.** Cuts-only samples already repeat within five minutes.
4. **"2 to 8 repairs in 30 cards".** On dev's models since 2026-12-26, 1 in 498 first answers.
5. **A new-style line stops the installed build "until the month ends".** A line from a month's last day stops the next month too.

## Decisions and assumptions

* **Where the counts come from.** Committed reports give tokens for a whole sample, answers used again included. They do not say which prompts
  repeated or when. So I read the recordings' saved calls and dev's usage log on this Mac, read-only, and kept counts alone.
* **They agree with the committed reports.** The three newest cuts-only recordings have 549,582, 550,782 and 596,568 input tokens in both, and
  all 3,309 logged calls were matched to a saved one.
* **Which runs are recordings.** A command counts as one when at least 80% of its card calls are in the recordings' folders. The other 205
  commands with card calls are taken as cuts.
* **A repair is matched to the call logged just before it.**
* **Twelve repeated prompts on Bedrock had different counts,** all sent hours or days apart. The later count was higher each time, by exactly
  20 tokens. A cache would have made it lower.

## Operator follow-ups

None until the ruling. Question 6 would be one page to read.

## Follow-up work

* **Sonnet 4.6's Bedrock price** (question 6), for `v1-e05`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
