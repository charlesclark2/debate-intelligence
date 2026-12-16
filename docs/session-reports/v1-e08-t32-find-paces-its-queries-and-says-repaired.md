# Session report: v1-e08-t32-find-paces-its-queries-and-says-repaired

| | |
|---|---|
| Task | `v1-e08-t32-find-paces-its-queries-and-says-repaired` — A find paces Crossref and Semantic Scholar across its queries, and a repaired model answer says it was repaired |
| Spec | [`plan_specs/v1/e08-research-workflows/t32-find-paces-its-queries-and-says-repaired.yaml`](../../plan_specs/v1/e08-research-workflows/t32-find-paces-its-queries-and-says-repaired.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t32-find-paces-its-queries-and-says-repaired` |
| Session status | PROPOSAL: stopped before building, awaiting the PM's rulings on Q1 to Q5 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stopped at a proposal, as the PM asked. No code is changed.** Nothing below is built until the PM
rules on the questions under [Questions for the PM](#questions-for-the-pm). No model was called and
no test was run.

What reading the code found, in short:

* **The repair line is a logging artefact, and the fix is small.** The structured-output guard
  (`debate_core/application/structured_output.py`) logs `structured output failed validation` at
  WARNING when the first answer fails, before it knows whether the repair will work. When the repair
  works it logs `structured output repaired` at INFO. The CLI configures no logging handler, so
  Python's last-resort handler prints WARNING and above as the bare message and drops INFO. The coach
  therefore saw only the failure. Measured in this worktree: logging both messages through the
  guard's logger with no handler printed `structured output failed validation` alone.
* **A find already paces Crossref and Semantic Scholar across its queries.** The spec's premise is
  that a find asks them faster than one search does. In the code a find *is* one search:
  `find` builds one `SearchRequest(queries=reading.queries)` and runs it through the container's
  one `federated_search()` singleton. That search's fan-out sends every query to one wrapped adapter
  per provider, and each adapter queues on its own `Pacer`, built once per process:
  * Crossref: 1 a second, 1 at a time on the public pool, or 3 a second, 3 at a time on the polite pool;
  * Semantic Scholar: one every 1.1 seconds, 1 at a time.

  A plain `search --argument --need` sends up to about 11 queries through the same pacers. So 429s on
  a 2 to 4 query find are not a pace this process broke, unless a test proves otherwise. The likely
  causes are a provider throttling at its own end (Semantic Scholar refused a keyed first request on
  2026-12-03), or another command run in the same minute (a pacer lasts one process). The coach's saved
  `find-first-run.json` can tell which: it holds every provider call's outcome, time and error.
* **What the coach loses today is every queued query, not just one.** After one 429, the wrapper
  holds the provider (the `Retry-After`, or 2 to 3 seconds when none is given). Every query still
  queued is refused when its turn comes, and sent never (v1-e07-t22). So one 429 makes the footer
  read `rate limited on 4 of 4 queries`.
* **The output already names the provider and why, but late.** The provider footer, printed under
  the cut table at the end, reads like
  `crossref: rate limited on 4 of 4 queries: HTTP 429; holding off as the provider asked (retry after 1.8s)`.
  It does not say which queries were answered 429 and which were never sent. It also comes only after
  the cuts, about a minute after the search.

## Proposal

### 1. Pacing across a find's queries (ac1)

* **Pin what exists, red first against a planted break.** A new test in `test_find_command.py` runs
  a four-query find through the real container. Crossref and Semantic Scholar are on recorded
  fixtures, the search is on a fake clock (the virtual-time runner `search`'s tests use, passed
  through `run_search`), and every request's send time is recorded. It asserts no two Crossref starts
  closer than its pool's spacing and no two Semantic Scholar starts closer than 1.1 s. On today's code
  that test passes, so the red run is against a planted break that gives each query a fresh adapter,
  and so a fresh pacer. That is the only way a find could ask faster than a search. The break is
  committed alone, the run is recorded, then the break is reverted. This is the spec's "shown failing
  first" for code that already holds; see Deviations.
* **Then, if the PM rules for it (Q2), stop one 429 from costing every queued query.** Today a query
  whose turn comes during a hold is refused. Instead, it waits for the hold to end and is then sent,
  if its answer could still come back in time (the pacer's own `within`: the provider timeout, 10 s,
  less the reserve, 2 s before any answer). Otherwise it is "not asked", as today. The query answered
  429 is not sent again. `Retry-After` is honoured exactly, and the backoff still doubles.
  * **What it costs under a provider that keeps refusing:** first send at 0 s → 429 → hold 2 to 3 s →
    second send at about 3 s → 429 → hold 4 to 6 s, past the 8 s limit. So queries 3 and 4 are never
    sent. That is two requests per provider per find against today's one.
  * **What changes in code:** the pace listener's last word (`PaceListener.turn_came`) may answer
    "not before T" as well as refuse. The `Pacer` then sleeps to T within the call's deadline, holding
    its place in line. `ResilientProvider.at_turn` answers the hold's end instead of raising.
  * **What stays:** the breaker's refusal at its turn is unchanged. A call that arrives while the hold
    is on (not queued) is refused at its start, as today.
* **Not proposed:**
  * **asking one provider call per query set.** Semantic Scholar's relevance search takes no `OR`, and
    joining queries into bulk search was ruled out on 2026-12-03 because it changes the ranking.
    Crossref's `query.bibliographic` is one free-text query;
  * **dropping a provider** (forbidden);
  * **any retry that ignores `Retry-After`** (forbidden).

### 2. Naming a skipped provider (ac1)

* **A line on stderr right after `Ranked N sources (partial)`,** before the cuts begin. It names each
  provider that was rate limited, timed out or benched, and why, and tells a 429 apart from a query
  held back:

  ```text
  Skipped: crossref answered HTTP 429 on 1 of 4 queries, 3 not sent while holding off as it asked; semantic_scholar answered HTTP 429 on 1 of 4 queries, 3 not sent
  ```

* **Where it is built:** in `search_run.py`, from the same `provider_summaries` the footer reads.
  `search` and `find` share it (Q3).
* **The footer line** gains the same split: answered 429 against not sent.
* **JSON:** no key is added to the JSON output, because smoke checks pin key sets whole.
  `data.search.provider_calls` already carries each call.

### 3. The repair line (ac2)

* **What the guard logs, once it knows how the call ended:**
  * The first answer's failure is no longer logged at WARNING before the repair is asked.
  * A repair that works logs one WARNING, `structured output failed validation and was repaired`,
    with today's `extra` keys. It replaces the INFO `structured output repaired`.
  * A repair that fails logs today's two WARNING lines, `structured output failed validation` for each
    attempt, with today's `extra`.
* **What changes for a failed repair:** the first of those two lines is now written after the repair
  call returns, not before it is sent. The wording and the records are today's.
* **Where:** `structured_output.py` only. It reaches every command that uses the guard (cut, find,
  landscape, search `--expand-llm`). No prompt, version, route or effort changes, so card.select and
  card.markup are untouched, as v1-e09-t17 and v1-e09-t20 need.
* **Tests:** `test_structured_output.py`'s log pin
  (`test_repair_logs_the_prompt_attempts_and_error_counts_only`) is rewritten red first to the new records. New cases cover:
  * a repaired call prints one line on stderr with no handler configured, naming the repair;
  * a failed repair prints today's two lines;
  * at the CLI, a `cut` over a scripted router whose first markup answer is invalid prints the
    repaired line, and none of `failed validation` alone.

### Files I expect to touch

| File | Why |
|---|---|
| `packages/debate_core/src/debate_core/application/structured_output.py` | the repair line (ac2) |
| `packages/debate_core/src/debate_core/integrations/discovery/pace.py` | Q2 only: a listener may answer "not before T" |
| `packages/debate_core/src/debate_core/integrations/discovery/resilience.py` | Q2 only: a queued call waits out a hold that ends in time |
| `packages/debate_cli/src/debate_cli/search_run.py`, `commands/find.py` | the `Skipped:` line; find's search on a runner a test can put on virtual time |
| `packages/debate_cli/src/debate_cli/presenters/search_presenter.py` | the skipped summary and the footer's split |
| `packages/debate_core/tests/application/test_structured_output.py` | ac2, red first |
| `packages/debate_core/tests/integrations/discovery/test_pace.py`, `test_resilience.py` | Q2, red first |
| `packages/debate_cli/tests/test_find_command.py`, `test_search_command.py`, a `cut` test | ac1 and ac2 at the CLI, red first |
| `tests/fixtures/` | recorded Crossref and Semantic Scholar answers and 429s, if the existing ones do not serve |
| `docs/guides/find-the-card.md` | Q4 only: one sentence on the `Skipped:` line (outside `constraints.packages`) |

## Questions for the PM

Paste-ready for the PM. Each has options and a recommendation.

**Q1. Read the coach's first find before building any pacing change?**
The spec's premise (a find asks faster than one search) does not hold in the code: a find is one search,
and each provider's pacer already spans its queries. The coach's `find-first-run.json` records every
call's outcome, time and error. It shows whether the first Crossref and Semantic Scholar call was
answered 429 (the provider's own throttling, or a command just before) or only a later one (our pace
too close).
* **A (recommended):** the operator runs the read-only `jq` under Operator follow-ups and pastes
  back its output, before node work on pacing starts. It is a local file, no network, seconds to run.
  The repair line (ac2) and the pin test go ahead meanwhile.
* **B:** build without it, on the reasoning above.

**Q2. What should a find do after one 429?** Today every query still queued for that provider is
refused, so one 429 loses all four.
* **A (recommended):** a queued query waits out the hold when its answer can still come back in time,
  then is sent. At most two requests per provider per find under a provider that keeps refusing; one
  429 costs one query, not four. `Retry-After` honoured, no query resent.
* **B:** keep today's refusal. Pin the pacing, improve the naming only.
* **C:** A, plus a Crossref jitter margin like Semantic Scholar's (spacing ×1.1), only if Q1's record
  shows a later Crossref query answered 429 at pace.
* **D:** a pace shared by every command on the machine (a file in the data dir), only if Q1's record
  shows the first call answered 429 right after another command. A larger change.

**Q3. The `Skipped:` line: `find` only, or `search` and `find`?**
* **A (recommended):** both, since they share `run_search`. A `search` the coach runs by hand is
  skipped the same way and should say so the same way. Pinned `search` stderr tests are updated where
  they read the line after `Ranked`.
* **B:** `find` only.

**Q4. The coach's guide.** `docs/guides/find-the-card.md` is outside `constraints.packages`.
* **A (recommended):** add one sentence on what the `Skipped:` line means and that a partial search
  still cuts. Recorded as a deviation for the PM to add to the spec.
* **B:** leave it.

**Q5. The repaired line's wording.**
* **A (recommended):** `structured output failed validation and was repaired`, with the prompt in the
  log record's `extra` only, as today. It keeps today's words and adds the outcome.
* **B:** name the prompt in the message, for example
  `card.markup 1.x: the answer failed validation and was repaired`. Clearer for the coach, but every
  failed repair's line would then change too, against "keeps today's wording".
* **C:** log a repaired call at INFO only, so the coach sees nothing. Not recommended: the spec asks
  the line to say it was repaired.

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

## Deviations from the spec

1. **The spec's premise does not hold in the code (proposed, not yet ruled).** The description says a
   find asks Crossref and Semantic Scholar faster than one search does. A find is one search, and each
   provider's pacer already spans its queries. So ac1's "tests on a fake clock shown failing first"
   can only be red against a planted break (a fresh pacer per query), recorded and reverted. Whether
   the 429s came from our pace is Q1's to settle.
2. **`docs/guides/find-the-card.md` is outside `constraints.packages`** (only if Q4 is A).

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

**Q1's read of the coach's first find** (read-only, a local file, no network, seconds). Run it in the
folder the first find was run in, where `find-first-run.json` was written. It prints only provider
names, outcomes, times in milliseconds, counts and the error text, which names a pool or a hold and no
title, query or address. Paste back everything it prints.

```bash
jq '{calls: [.data.search.provider_calls[] | select(.provider == "crossref" or .provider == "semantic_scholar") | {provider, outcome, elapsed_ms, error}], health: [.data.search.provider_health[] | select(.provider == "crossref" or .provider == "semantic_scholar") | {provider, success_count, error_count, skipped_count, not_asked_count}]}' find-first-run.json
```

Success looks like two lists: `calls` with four entries per provider (one per query) and `health` with
one entry each. If the file is gone, say so: Q1 then falls to B.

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
