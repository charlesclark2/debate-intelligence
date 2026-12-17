# Session report: v1-e08-t32-find-paces-its-queries-and-says-repaired

| | |
|---|---|
| Task | `v1-e08-t32-find-paces-its-queries-and-says-repaired` — A find paces Crossref and Semantic Scholar across its queries, and a repaired model answer says it was repaired |
| Spec | [`plan_specs/v1/e08-research-workflows/t32-find-paces-its-queries-and-says-repaired.yaml`](../../plan_specs/v1/e08-research-workflows/t32-find-paces-its-queries-and-says-repaired.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t32-find-paces-its-queries-and-says-repaired` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Built on the PM's rulings of 2026-12-16 (Q1 to Q5 all A). No model was called. No card.select or
card.markup prompt, version, route or effort changed.

* **A repaired answer says it was repaired (ac2).** The guard now holds each attempt's
  `structured output failed validation` line until the call ends.
  * A repair that saves the answer writes one WARNING, `structured output failed validation and was
    repaired`, with the prompt in the record's `extra` as before.
  * A failed repair writes today's two lines, and so does a call whose repair raises.

  A find whose first `card.markup` answer was invalid now logs exactly the repaired line through the
  real container. On the guard as it was before this task, the same test fails with the coach's line.
* **A queued query waits out a provider's first 429 hold (Q2).** The pace listener is told the call's
  deadline and may defer the call to a time, keeping its place in line.
  * The wrapper defers a queued call whose turn comes inside the hold that followed the first 429 in a
    row, when the hold ends before the call stops being worth sending.
  * After a second 429 in a row, the queue is refused at its turn as before. So a provider that keeps
    refusing gets at most two requests per find.
  * `Retry-After` is honoured, and the 429'd query is never sent again.
* **A find's pacing is pinned (ac1).** A four-query find through the real container on virtual time
  sends Crossref's requests at 0, 1, 2 and 3 s and Semantic Scholar's at 0, 1.1, 2.2 and 3.3 s. Against a
  planted break that gives each query a fresh pacer, every request goes at 0 s.
* **The `Skipped:` line (ac1, Q3).** After `Ranked`, `search` and `find` print, for example,
  `Skipped: semantic_scholar: 2 of 4 queries answered HTTP 429, 2 not sent while holding off as it
  asked`. In JSON mode it is a `skipped` event. The counting is `debate_core`'s
  (`application/skipped_queries.py`).
* **The guide (Q4).** `docs/guides/find-the-card.md` gains one sentence on the line.

**Q1 is answered and ruled on** ([Q1's answer](#q1s-answer-the-coachs-first-find-from-the-dev-store)).
* Crossref's third request was answered 429 although it was sent at Crossref's documented polite-pool
  pace, with no hold in force. That meets C's condition.
* D's condition is not met: the search before the find was 31 hours earlier.
* The PM ruled Q6 A (2026-12-16): no further Crossref pacing in this task, and neither C nor D is built.
  The operator reads the per-call record of the next live find on this build (Operator follow-ups). The
  PM decides on slower polite-pool pacing from the two finds, in the next batch (Follow-up work).

**Look first at** `at_turn` in `resilience.py` (the hold rule, eight lines). Then at the two Semantic
Scholar tests rewritten by hand from the night of 2026-11-11: they pinned the old refusal that Q2
replaces.

## The PM's rulings (2026-12-16)

* **Q1, A:** the read-only jq goes into the report as one block. ac2 and the pacing pin test go ahead
  meanwhile. When the output is in, report which query 429'd and when. C or D only if it shows the case
  for it, and only after asking the PM.
* **Q2, A:** a queued query waits out the hold when its answer can still arrive in time (10 s less the
  2 s reserve). `Retry-After` honoured, the 429'd query never resent, at most 2 requests per provider
  per find.
* **Q3, A:** the `Skipped:` line on stderr after `Ranked N sources`, for `search` and `find`.
* **Q4, A:** one sentence in `docs/guides/find-the-card.md`, recorded as a deviation.
* **Q5, A:** `structured output failed validation and was repaired`; the prompt stays in the record's
  `extra`; a failed repair keeps today's two lines.

**Q6, ruled 2026-12-16, after Q1's answer:** A. No further Crossref pacing in this task; neither C nor D
is built. Q2's recovery of queued queries stands. Q1's answer and the per-provider counts go into the
report. The read-only per-call query goes in as the operator's follow-up for the next live find on this
build. Slower polite-pool pacing (Q6's option C) is decided from two finds, filed for the next PM batch.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `find-paces-its-queries-and-says-repaired` (Find paces providers) | Done | The repaired line, the hold rule, the `Skipped:` line, the pacing pin, the guide sentence. Every test was red first, or red against a planted break where it pins behaviour that already held. 15 mutants, all caught by an assertion. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — a find with four queries asks Crossref and Semantic Scholar at no more than the pacer's rate, by tests on a fake clock shown failing first, and a provider skipped for a 429 is named in the output | PASS | `test_find_command.py`, on virtual time through the real container. **Pace:** `test_a_find_of_four_queries_asks_crossref_and_semantic_scholar_no_faster_than_their_paces` → Crossref `[0.0, 1.0, 2.0, 3.0]`, Semantic Scholar `[0.0, 1.1, 2.2, 3.3]`. It is red against a planted break (a fresh `Pacer` per query in both adapters): `assert [0.0, 0.0, 0.0, 0.0] == [0.0, 1.0, 2.0, 3.0]`. **Named:** the `Skipped:` tests were red first (no line after `Ranked`; JSON `['searching', 'searched'] == [..., 'skipped']`), then green. **Hold rule:** both 429 finds were red on the pre-change wrapper (`[0.0] == [0.0, 2.25, 3.25, 4.25]`, `[0.0] == [0.0, 2.25]`), then green. Details under [Red runs](#red-runs). |
| ac2 — a repaired answer prints that it was repaired, and a failed repair keeps today's wording, by tests shown failing first | PASS | `test_structured_output.py`: the rewritten log pin and the repaired-line test were red first (`2 failed`), then `62 passed`. The kept-wording tests fail against planted mutants ([Mutants](#mutants)). At the CLI, `test_a_find_whose_markup_answer_was_repaired_says_it_was_repaired_and_not_only_that_it_failed` fails on the guard before this task (`('structured output failed validation', 'card.markup') != ('structured output failed validation and was repaired', 'card.markup')`) and passes after. |
| Node: `uv run pytest packages/debate_cli/tests -k find` (Find paces providers tests pass) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_cli/tests -k find` → `46 passed in 31.77s` |

### Red runs

Each run was against the branch as it then stood, or a planted break committed nowhere and restored
from `HEAD`. All under `scripts/hard_stop.py 115`.

| Tests | Against | Result |
|---|---|---|
| The repaired line: `test_repair_logs_…`, `test_a_repaired_answer_prints_one_line_that_says_it_was_repaired` | the guard before this task | `2 failed`: the records were `failed validation` (WARNING) and `repaired` (INFO) |
| The hold rule in the pacer and wrapper (`test_pace.py`, five tests) | the code before the change | 2 failed on assertions (only query 0 was sent). The three listener tests failed with a `TypeError`: `turn_came` took no deadline, the API they test. |
| `test_skipped_queries.py` | before the module existed | collection error: no `skipped_queries` module |
| The search's `Skipped:` tests (text and JSON) | before the presenter change | `2 failed` on their assertions |
| The two find 429 tests | the presenter before the change, the hold rule already in | `2 failed`: no `Skipped:` line (their send times already passed) |
| The find pacing pin and both 429 finds | a fresh `Pacer` per query in Crossref and Semantic Scholar | `3 failed`: `[0.0, 0.0, 0.0, 0.0]` for each |
| Both 429 finds | `pace.py` and `resilience.py` from `12d0eaf`, before the hold rule | `2 failed`: `[0.0] == [0.0, 2.25, 3.25, 4.25]`, `[0.0] == [0.0, 2.25]` |
| The find repaired-line test | `structured_output.py` from `e14a9f8`, the task's start | `1 failed`, the coach's line |

Tests of behaviour that did not change (a failed repair's two lines, a repair that raises, a valid first
answer, a hold that ends after the deadline, a call asked during a hold) passed on the old code. Each
is shown failing against a mutant below.

### Mutants

15 mutants, the three planted breaks of the red runs among them, each applied alone to the committed code and restored with `git checkout HEAD --`. The tree
was clean after each run. No property-based test is involved.

| Mutant | Caught by |
|---|---|
| A failed repair writes no lines | `test_a_failed_repair_keeps_todays_two_lines` and the sentinel test |
| A repair that raises loses the held line | `test_a_repair_the_router_refuses_still_says_the_first_answer_failed_validation` |
| The repaired line on a first valid answer too | `test_a_first_answer_that_is_valid_prints_nothing` |
| The repaired line at INFO | the log pin and `test_a_repaired_answer_prints_one_line_that_says_it_was_repaired` |
| Wait out any hold, not only the first in a row | the second-429 pace test and the night's Semantic Scholar case |
| Wait out a hold whatever the deadline | the deadline pace test and the `Retry-After: 30` Semantic Scholar test |
| The pacer ignores a deferral | both defer tests and both hold tests |
| No hold check at a call's start | `test_a_call_asked_while_a_first_hold_is_on_is_still_refused_at_its_start` (plus four older tests) |
| A fresh pacer per query (the planted break above) | the find pacing pin and both 429 finds |
| The wrapper before the hold rule | both 429 finds |
| The guard before this task | the find repaired-line test |
| A held query counted as answered 429 | four tests, the find's included |
| A query its pace never sent is not a skip | the fixed-order test |
| Reasons in the order seen | the fixed-order test |
| A provider missing configuration counted as failed | `test_a_provider_that_skipped_no_query_is_not_named[not configured]` |

## Checks before the report

**The affected set: the fast part was stopped at its 600-second bound three times, at 98%, 98% and 99%,
with no failure in any of them. The slow part was then run on its own and passed.**

* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` chose
  `391 of 854 test files (45.8%) … from 17 changed files`. The set is wide because the root conftest
  imports `fake_router`, which imports `structured_output.py`.
* The fast part was `12184 items` on 11 workers. Every test that ran passed, with no failure and no
  error. `hard_stop` stopped each of the three runs at its limit (`exit=124`):

  | Run | Started | Reached | Time |
  |---|---|---|---|
  | First, before the report | not recorded | 98% | `real 603.04` |
  | Second, after the PM's Q6 ruling | load 1.7 | 98% | `real 600.31` |
  | Third, once the load had fallen back | load 6 | 99% | `real 601.76` |

  The load average went up to 24 to 45 during each run. Most of that was the run's own 11 workers:
  between runs the busiest other process used under one core. On this Mac the selection needs a little
  more than 600 seconds, so it is not a load from other work that a quieter moment would fix. The
  branch touches no shared test ground.
* The slow part, which the script runs after the fast one, never started. So I ran it alone, exactly as
  the pull request's `slow-tests` job does, over the same 391 files:
  `.venv/bin/python scripts/hard_stop.py 600 .venv/bin/python scripts/ci_slow_tests.py --test-files <the
  391 files> --junit <scratch>` → **`12 passed in 23.74s`**, with the four tests left to validate-dev
  deselected (`exit=0`).
* The last 1% to 2% of the fast part is left to the pull request's `ci`. It was not identified, because a
  stopped run prints no summary.


| Check | Result |
|---|---|
| `uv run --frozen ruff format --check .` / `ruff check .` | `2374 files already formatted` / `All checks passed!` |
| `uv run --frozen pyright` (the whole project, after the last format) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run scripts/check_thin_handlers.py` | `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| `uv run scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | `OK: 4266 relative links …`; `OK: no '#' comments in 778 shell code blocks …` |
| `pytest tests/smoke/test_find_smoke.py tests/smoke/test_search_smoke.py tests/smoke/test_daily_smoke.py` | `27 passed` |
| `pytest packages/debate_cli/tests -k "search or find or daily or cut or presenter"` | `450 passed` |
| `pytest packages/debate_core/tests/integrations/discovery packages/debate_core/tests/application/test_skipped_queries.py` | `1367 passed` |

## Files changed

* **`packages/debate_core/src/debate_core/application/structured_output.py`:** the held failure lines,
  `FAILED_MESSAGE` and `REPAIRED_MESSAGE` (ac2, Q5).
* **`packages/debate_core/src/debate_core/application/skipped_queries.py`** (new): which queries each
  provider skipped, by reason, and the two reason constants (Q3).
* **`packages/debate_core/src/debate_core/integrations/discovery/`:**
  * `pace.py`: a listener may defer a turn to a time, told the call's deadline (Q2).
  * `resilience.py`: a queued call waits out a first hold that ends in time (Q2), and the hold's
    wording comes from `skipped_queries`.
  * `crossref.py`, `semantic_scholar.py`: their "not asked" wording comes from `skipped_queries`.
    Same text.
* **`packages/debate_cli/src/debate_cli/`:**
  * `presenters/search_presenter.py`: the `Skipped:` line and the `skipped` event after `searched`.
  * `commands/find.py`: the search runs on a module `_run`, which a test puts on virtual time, as
    `search` does.
* **Tests:**
  * `packages/debate_core/tests/application/test_structured_output.py`: the log pin rewritten, plus
    four new tests.
  * `packages/debate_core/tests/application/test_skipped_queries.py` (new).
  * `packages/debate_core/tests/integrations/discovery/test_pace.py`: the hold test rewritten to Q2,
    plus six new tests.
  * `packages/debate_core/tests/integrations/discovery/test_semantic_scholar.py`: two expectations
    rewritten by hand to Q2, and the helper's unused `then_at` removed.
  * `packages/debate_cli/tests/test_search_command.py`: the `PacedProviders` transport, a clock seam
    and three tests.
  * `packages/debate_cli/tests/test_find_command.py`: four tests.
* **`docs/guides/find-the-card.md`:** one sentence (Q4, Deviation 2).

## Deviations from the spec

1. **The spec's premise did not hold in the code.** A find is one search, and each provider's pacer
   already spanned its queries. So the pacing test pins what held, and it was shown failing against a
   planted break (a fresh pacer per query), not against `dev`. What changed is what a 429 costs a
   find's other queries (Q2). The PM ruled on this proposal (Q1 to Q5).
2. **`docs/guides/find-the-card.md` is outside `constraints.packages`** (Q4, ruled A).

## Decisions and assumptions

* **The cap of two requests is the first 429 in a row.** A queued call waits out a hold only when the
  hold followed the first 429 since the last answer. With `Retry-After: 2` on every answer, honouring
  each hold would send all four queries. Refusing after the second 429 keeps the PM's "at most 2
  requests per provider per find", and honours every `Retry-After`.
* **"In time" is the pace's own deadline.** That is the time a call may still be sent, as the pacer
  already reads it (10 s timeout less the reserve, 2 s before any answer). A hold ending at or after it
  refuses the call at its turn, as before. A call asked while a hold is on, and not queued, is still
  refused at its start.
* **The footer is unchanged.** The proposal said the footer line would gain the same split. The
  `Skipped:` line carries it, and the footer keeps its pinned shape (`rate limited on 4 of 4 queries:
  …`). The PM may ask for the footer too.
* **What counts as skipped:**
  * counted: answered 429, held back, timed out, breaker open, failed, or never sent at its pace;
  * not counted: a provider missing configuration (the footer names it with its cure), and an answer
    that is partial for another reason (some feeds failed).
* **The two wording constants live in `debate_core.application.skipped_queries`, not `errors.py`.**
  `errors.py` is imported almost everywhere, so a change there widens the affected set to nearly the
  whole suite. The wrapper and the two adapters import the constants from the new module. Their text is
  unchanged.
* **The test transport answers after 0.25 s.** A mock transport that answers at once never yields, so
  the first query's 429 came back before the other three were queued, and they were refused at their
  start. On a network every query is queued first. The core Semantic Scholar tests already answer after
  0.25 s for this reason.
* **The repaired-line CLI test reads log records, not stderr.** pytest installs a handler on the root
  logger, so Python's last-resort handler, which is what prints the line for the coach, never runs
  under pytest. The last-resort handler prints each WARNING record's message and drops anything below.
  I checked this in a plain process: `structured output failed validation` printed alone. So the test
  pins the records at WARNING and above.

## Operator follow-ups

**Q1's read of the coach's first find: done 2026-12-16; the answer is above.** The jq of the proposal
found no file:

```text
jq: error: Could not open file find-first-run.json: No such file or directory
```

It ran in the home folder. The first find wrote its JSON in whatever folder it was run from, and
Spotlight finds no `find-first-run.json` on this Mac. The same per-call record is in the dev store,
which every search writes. This query is read-only, takes seconds, needs no network and changes nothing.
It prints the first find's Crossref and Semantic Scholar calls in the search's order: time, position,
provider, outcome, milliseconds and error text, with no title or query. Then it prints the times of the
four searches up to it, to show whether another command ran just before. Paste back everything it
prints.

```bash
sqlite3 -readonly ~/.debate-research/dev/debate.sqlite3 <<'SQL'
SELECT s.created_at, p.position, json_extract(p.document, '$.provider'), json_extract(p.document, '$.outcome'), round(json_extract(p.document, '$.elapsed_ms')), json_extract(p.document, '$.error') FROM searches s JOIN search_provider_statuses p ON p.search_id = s.search_id WHERE json_extract(s.document, '$.query') LIKE 'Autonomous weapons lower the threshold%' AND json_extract(p.document, '$.provider') IN ('crossref', 'semantic_scholar') ORDER BY s.created_at, p.position;
SELECT created_at FROM searches WHERE created_at <= (SELECT max(created_at) FROM searches WHERE json_extract(document, '$.query') LIKE 'Autonomous weapons lower the threshold%') ORDER BY created_at DESC LIMIT 4;
SQL
```

Success looks like eight rows for the first find, four per provider, then up to four times. The row
whose error starts `HTTP 429` is the query Crossref or Semantic Scholar refused. Rows starting `holding
off` were never sent. Nothing printed for the first query means the coach's find ran with another data
folder (prod's is `~/.debate-research/prod`): say so.

**The next live find on this build: its per-call record** (Q6, for the PM's decision on slower
polite-pool pacing). Run this right after the coach's next live `find` on a build that has this branch,
before any other search, in any folder. It is read-only, takes seconds, needs no network and changes
nothing. It reads the dev store, as the first find's did. It prints:
* the latest search's query count;
* its Crossref and Semantic Scholar calls in the search's order: time, position, provider, outcome,
  milliseconds and error text, with no title or query;
* the times of the four searches up to it.

Paste back everything it prints.

```bash
sqlite3 -readonly ~/.debate-research/dev/debate.sqlite3 <<'SQL'
SELECT created_at, json_array_length(json_extract(document, '$.expansion.queries')) FROM searches ORDER BY created_at DESC LIMIT 1;
SELECT s.created_at, p.position, json_extract(p.document, '$.provider'), json_extract(p.document, '$.outcome'), round(json_extract(p.document, '$.elapsed_ms')), json_extract(p.document, '$.error') FROM searches s JOIN search_provider_statuses p ON p.search_id = s.search_id WHERE s.search_id = (SELECT search_id FROM searches ORDER BY created_at DESC LIMIT 1) AND json_extract(p.document, '$.provider') IN ('crossref', 'semantic_scholar') ORDER BY p.position;
SELECT created_at FROM searches ORDER BY created_at DESC LIMIT 4;
SQL
```

What to read back from it:
* Success looks like one row per query for each of the two providers.
* A row whose error starts `HTTP 429` is a query the provider refused.
* With this build, a held query is sent once the hold ends, so `holding off` rows should be rarer than in
  the first find. Each one left is a query that still was not sent: after a second 429 in a row, or a
  hold that ended too late.
* If the first line's count is empty, the search stored no expansion. Count the rows per provider
  instead.
* If the third query's first time is not the find's, another search ran after it: say so.

## Q1's answer: the coach's first find, from the dev store

The operator ran the read-only query on 2026-12-16. The find is the search stored at
`2026-12-15T02:58:32.759446` (UTC), 2026-12-14 in the coach's time. It asked six providers per query,
four queries, 24 calls. A call's position is `query × 6 + provider`, so Crossref is at 1, 7, 13 and 19,
and Semantic Scholar at 4, 10, 16 and 22.

A call's `elapsed_ms` runs from the start of the fan-out to the call's end, queue time included.

| Query | Crossref | Semantic Scholar |
|---|---|---|
| 1 | ok, ended at 0.593 s | ok, ended at 0.712 s |
| 2 | ok, ended at 0.916 s | **HTTP 429** at 1.189 s |
| 3 | **HTTP 429** at 0.802 s | held, refused at its turn at 2.202 s (1.119 s left) |
| 4 | held, refused at its turn at 1.046 s (2.313 s left) | held, refused at its turn at 2.202 s (1.119 s left) |

**Per provider**, of its four queries:

| Provider | Answered | Answered HTTP 429 | Held, never sent | Requests sent |
|---|---|---|---|---|
| Crossref (polite pool) | 2 | 1 (query 3) | 1 (query 4) | 3 |
| Semantic Scholar (keyed) | 1 | 1 (query 2) | 2 (queries 3 and 4) | 2 |

On this build the footer would read `crossref: rate limited on 2 of 4 queries` and
`semantic_scholar: rate limited on 3 of 4 queries`. The `Skipped:` line would read `crossref: 1 of 4
queries answered HTTP 429, 1 not sent while holding off as it asked` and `semantic_scholar: 1 of 4
queries answered HTTP 429, 2 not sent while holding off as it asked`. Those are the counts before Q2.

**What it shows:**

* **Crossref 429'd its third query, at its pace.**
  * Crossref was on the polite pool, so a contact email was set. Its third query ended at 0.802 s,
    before its second at 0.916 s, so two were in flight at once. The public pool allows one.
  * The polite pool's pace is 3 a second, 3 at a time. Its starts are a third of a second apart, so the
    third query was sent at about 0.667 s, with no hold in force, and answered 429 about 0.135 s later.
  * The 429 named no `Retry-After`. The fourth query was refused at 1.046 s with 2.313 s left, so the
    hold ran until 3.359 s. That is 2.557 s from the 429: the first-429 hold of 2 s, lengthened by its
    jitter.
  * The sending times are inferred from the pace and the end times; the store keeps no send time. Under
    the PM's rule this is C's condition: a later Crossref query 429'd at pace.
* **Semantic Scholar 429'd its second query, at its pace.** It was sent 1.1 s after the first, at the
  keyed pace with its 0.1 s margin, and answered 429 at 1.189 s, with no `Retry-After`. The hold ran
  until 3.321 s, so queries 3 and 4 were refused when their turns came at 2.2 s. The pace already keeps
  a margin, so this is Semantic Scholar throttling at its end, as on 2026-12-03. C is Crossref's only.
* **No command ran just before (D is not shown).** The search stored before the find was at
  `2026-12-13T19:24:05`, 31 h 34 min earlier. A non-search command that asked Crossref, such as a cut's
  DOI lookups, would not appear here. The find's own reading, just before its search, asks no provider.
* **What Q2 would have changed on this record (inferred, not run):**
  * Crossref's fourth query waits out the hold and is sent at about 3.36 s, inside its deadline of 8 to
    9 s. Crossref loses one query instead of two.
  * Semantic Scholar's third query is sent at about 3.32 s and its fourth 1.1 s later. Semantic Scholar
    loses one query instead of three, if those two are answered. If the third is answered 429 too, the
    fourth is refused: two requests after the first.

## Follow-up work

* **Slower polite-pool pacing for Crossref (Q6's option C), for the next PM batch.** The PM rules on
  it from two finds: the first live find (above) and the next live find on this build, read with the
  query under Operator follow-ups. Option C as asked: 2 a second, 2 at a time. A 4-query find then sends
  its last query at 1.5 s instead of 1.0 s, and an 11-query search at 5.0 s instead of 3.3 s, both
  inside the 8 s send deadline. A ×1.1 margin (option B) was judged unlikely to help: on this record the
  third request would go at 0.733 s instead of 0.667 s, still three inside a second.
* **The footer's split (E08, P3).** If the PM wants the footer to tell 429s from held queries as the
  `Skipped:` line does. The footer's lines are pinned in several CLI tests.

## What reading the code found (before building)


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

## The proposal (2026-12-16, as the PM ruled on it)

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

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**

## PM review, 2026-12-17

**Verdict:** ACCEPTED

**Reviewed by / date:** PM, 2026-12-17

**Notes:** Accepted (complete).

- ac1 and ac2 PASS; the node's criterion passes (46 passed). Red runs and 15 mutants accepted.
- Deviations 1 and 2 CONFIRMED (the pacing pin red against a planted break; the guide sentence per Q4 A).
- Decisions accepted: the 2-request cap counts from the first 429 in a row; "in time" is the pacer's
  deadline; the footer stays unchanged; constants live in skipped_queries.
- The affected set's fast part stopped at 600 s at 98-99% with no failure; the slow part passed alone
  (12 passed). The rest is left to CI.
- Follow-ups for the next PM batch: Q6 C (slower Crossref polite-pool pacing) decided from two finds;
  the footer's 429/held split (E08, P3).
