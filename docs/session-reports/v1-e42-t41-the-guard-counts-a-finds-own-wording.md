# Session report: v1-e42-t41-the-guard-counts-a-finds-own-wording

| | |
|---|---|
| Task | `v1-e42-t41-the-guard-counts-a-finds-own-wording` — The spending guard counts the whole call that reads a sentence |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t41-the-guard-counts-a-finds-own-wording.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t41-the-guard-counts-a-finds-own-wording.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t41-the-guard-counts-a-finds-own-wording` |
| Session status | COMPLETE |

## Summary

The budget guard now counts the whole call that reads a sentence: the variables, as before, and 6,000 tokens for the wording, the
system prompt and the schema. That holds for `search.claim` and its one repair, in every version and on every model. It is the code
`v1-e42-t10` built for `cite.choose`, with one more prompt in its list. No cap, pin or prompt moved.

**In practice nobody should notice.** The guard holds $0.0066 more for a reading, $0.0244 to $0.0305 in all. A web cut has its whole
$0.75 when it asks.

**The gap was real in the rule, but not in the 29 calls we have.** The variables hold the topic's list of arguments, so they alone
were counted at more than any saved call used. See [The saved records](#the-saved-records).

**The worker needs no deploy of its own.** The change reaches web cuts with the worker's next deploy. The tub needs nothing.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| The whole call is counted | Done | Its command passes: 242 passed |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the figure for `search.claim` and its repair covers the wording, the system prompt and the schema, on the promoted version and each model a route gives it, shown failing first | PASS | `test_a_short_calls_budget_bound_covers_every_byte_of_its_request`, for every registered version and every model in `config/*_routing.*.yaml`. Its 6 `search.claim` cases failed before the change |
| ac2: a cut with room for the old figure and not the new one is refused that call, and no cut passes $0.75 | PASS | `test_a_cut_is_refused_the_reading_its_budget_has_no_room_for_with_its_wording`, at the guard. `test_a_cut_job_is_refused_the_readings_repair_that_its_money_covers_only_without_the_wording`, in the whole worker: the job ends at $0.7259 |
| ac3: the counts for `card.select`, `card.markup` and their repairs are unchanged | PASS | `test_a_measured_card_call_counts_its_wording_and_a_rate_for_each_byte_of_english` and the rest of that file's card tests pass, unedited. So do the three for `least_for_a_card` ($0.2973102) |
| ac4: no saved record of `search.claim` used more input tokens than the new figure | PASS | 29 records, none above it. The highest is 32% of the lowest figure the guard could now give |
| Node: `uv run pytest packages/debate_core/tests -k "budget or measured_input or usage_router"` | PASS | 242 passed in 46 seconds |

## Do the 6,000 tokens cover it?

Yes, with room, so `search.claim` has no allowance of its own. The 6,000 and the other calls' counts are as they were.

| What a request sends besides its variables | First call | Repair |
|---|---|---|
| `search.claim` 1.0.0, the only registered version | 1,845 bytes | 901 bytes |
| `cite.choose`, the larger of its two versions | 5,061 bytes | About 2,200 bytes |

No tokenizer makes more than one token of a byte. The test also leaves 700 tokens for the words Anthropic adds to a tool call. A repair
sends less outside its variables because they already hold the first call's wording and schema.

The test renders each registered version and builds the request as each provider's own router does, for the three models the routing
files name: Haiku 4.5 on Bedrock, which dev and prod use, and Haiku 5.5 on Bedrock and on Anthropic's own service, which only the
example and a candidate file name. A new version, or a new model in a routing file, is tested without a change here.

## What the guard holds now

On Haiku 4.5, at $1.10 and $5.50 a million tokens, with the route's 2,048 tokens of answer. The range is from a short sentence to one of 300
two-byte characters.

| Topic | The reading, before | Now | Its repair, before | Now |
|---|---|---|---|---|
| The two LD topics | $0.0178 to $0.0184 | $0.0244 to $0.0250 | $0.0213 to $0.0219 | $0.0279 to $0.0285 |
| The Policy topic | $0.0233 to $0.0239 | $0.0299 to $0.0305 | $0.0268 to $0.0274 | $0.0334 to $0.0340 |

**A web cut.** The reading is the first call, so all $0.75 is there. Its repair would be refused only after a first answer that cost over
$0.71, and the dearest saved one could have cost at most $0.0155. So no real web cut should be refused by this.

**`find` on the command line** uses the same guard. It has no limit for one run unless `--max-cost` is given.

| Limit | What changes |
|---|---|
| `--max-cost` | The reading needs $0.0244 to $0.0305 of it, from $0.0178 to $0.0239. With less, `find` searches the sentence alone and says so, as it did before. A card's first call is held at $0.16 or more in dev and $0.27 or more in prod, so such a limit gave no card before either |
| The day: $28 in dev, $7 in prod | The reading is refused $0.0066 sooner, in the last 3 cents of the day |
| The month to date, of $229 in dev and $70 in prod | The same |

A call that is refused costs nothing, and what a call really cost is recorded as before.

## The saved records

Read on the Mac, read-only, from both environments' usage logs. Counts only.

| | Count |
|---|---|
| Records of `search.claim` | 29, all dev's, all 1.0.0 on Haiku 4.5 |
| Input tokens used | 2,560 to 3,861 |
| The lowest figure the guard could give, before and now | 5,889 and 11,889 tokens |
| Records above the lowest figure now | 0 |
| Records above the lowest figure before | 0 |
| Repairs of `search.claim` | None found |

- A record doesn't hold its request. So each was compared with the lowest figure any request can have: a one-letter sentence on
  today's shortest topic.
- A record of a repair doesn't say what it repairs. None follows a `search.claim` record of its own run.
- Web cuts keep their records in AWS, so they aren't in this count.

## Files changed

- **`debate_core.integrations.models`:** `measured_input.py`, the list of prompts counted whole, and the comment in `usage_router.py`.
- **`debate_core.application`:** two comments in `budget.py`.
- **`docs/adr/0021`:** (2), the sentence on what every other prompt keeps.
- **Tests:** `debate_core`, `debate_workers` and one stand-in of `debate_cli`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 21 cases: 2 new tests (7 cases), and `cite.choose`'s test of 4 cases is now one of 18 for both prompts | 0 | About 1, in one process |

- **Red first:** in `900ca42`, 11 cases failed against the old code, each at its own assertion, and 101 passed.
- **Planted breaks:** 6, each caught: the prompt not listed, the repair left out, the first call left out, one model only, the allowance at 5,900,
  and a schema grown past the allowance.
- **One test changed with the behavior:** `test_a_cut_jobs_log_says_when_a_call_used_more_than_its_bound` billed every call 20,000 tokens. That is now
  above `search.claim`'s figure and would rightly warn, so its reading is billed 10,000.

## Checks

- **The affected set was stopped at its 600 seconds,** at 86% of its first pass, with no failure. It is 475 of 1,030 test files, because much of the suite reaches
  `measured_input.py`. What it did not reach is left to the pull request's `ci`, with its slow pass, `tests/smoke` and
  `packages/debate_cli/tests/bucket_mode`. I changed no file in those two.
- **Run by name:** the files I changed (112 passed). Before one test's rename, also those two with the finds, the search and the daily command (370
  passed), and all of `debate_workers` with the finds, the budget and the reading of a sentence (455 passed). None of these files has a slow test.
- `ruff format --check`, `ruff check`, `pyright` on the whole project (0 errors), `lint-imports` (24 kept), `check_thin_handlers.py`, `check_links.py`,
  `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` and `validate_specs.py` pass.

## Deviations from the spec

- **Two test files outside the listed packages changed,** beside `debate_workers`' one test above. The worker's stand-in can now give a poor reading.
  The command line's stand-in says it bills each call at the guard's ceiling, so it now asks the guard's own count.

## Decisions and assumptions

- **The guard can now warn about `search.claim`,** as it does for `cite.choose`: one line in the log if a call used more than its figure. No request
  can, so a line would mean the allowance is wrong.
- **The article sizes in ADR-0021 stay.** Its "from a sentence" figures count a search at its worst, $0.0535, from the old figures. By the new ones that would
  be $0.0667, and the longest first article about 341 KB instead of 352. What fits doesn't change, because the guard counts what
  the search really cost, a cent or so.

## Operator follow-ups

None for this task. The change goes out with the worker's next deploy, by [the runbook's order](../runbooks/cut-worker.md#the-order-of-the-deploys).

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. The guard now counts the wording, the system prompt and the schema of the call that reads a sentence, and of its repair.

- **Read:** the whole change at 1f1af6b. It adds one prompt to the list v1-e42-t10 made. No cap, pin, prompt or card figure moves, and no call can go out that was refused before. No fault found.
- **Tests:** joined with dev at 36c9a07c, 1,894 passed: the tests that touch the guard, the pricing, the finds and the cuts, all of the worker, `tests/docs` and `tests/specs`. One more, in `test_daily_command.py`, fails in the PM's container on dev as well.
- **Planted faults:** 6, all caught: either prompt off the list, the first call or the repair left out, a smaller allowance, and no warning.
- **Not repeated:** the count over the 29 saved records, which are on the coach's Mac.
- **The tests outside the listed packages: right to change.** They held the old figure, and the command line's stand-in now asks the guard for its own count.
- **ADR-0021's article sizes: leave them.** The guard counts what the search really cost, so what fits doesn't change.
- **Left to CI, which must be green before the merge:** the rest of the affected set, its slow tests, `tests/smoke` and the `bucket_mode` tests.
