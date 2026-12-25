# Session report: v1-e39-t32-the-first-searchs-wait-measured-on-the-function

| | |
|---|---|
| Task | `v1-e39-t32-the-first-searchs-wait-measured-on-the-function` — The first search's wait after a cold start is measured on the function itself |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t32-the-first-searchs-wait-measured-on-the-function.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t32-the-first-searchs-wait-measured-on-the-function.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t32-the-first-searchs-wait-measured-on-the-function` |
| Session status | PARTIAL: built and tested; the measurement (ac1) is the operator's, then the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Built under the PM's rulings of 2026-12-17. Nothing is measured on dev yet: that is the operator's
work, in two rounds. **ac1 is open, so the Goal stays `InProgress`**, and the session status is
PARTIAL.

* **The per-part line.** After each index load, the holder now writes a second app-log line, `search
  index <id> load parts: ...`. It gives the time spent reading the object, in gunzip, in each sha256,
  in the file writes and in the open. The existing load line is unchanged, word for word.
* **`scripts/first_search_wait.py`** reads one round's log events from a file and reports each
  environment's first search, case (i) or (ii), against ADR-0019 (c) 7's 8 s. It also gives the load
  per GB of SQLite and a projection to 1.7 GB.
* **The runbook and the data doc.** The runbook has the two-block procedure, and the data doc has a
  table for each round's figures.
* **Tests.** Every new test ran red first (16 failed, at their assertions), then green. All 22 planted
  mutants were caught, each at an assertion.
* **Round one** (2026-12-17, today's image) is recorded. The first search waited **11.75 s** after
  sign-in and **11.18 s (13.68 s with the cold start)** as a new environment's first request,
  **over (c) 7's 8 s by 3.2 to 3.8 s**. The load was 10.94 to 11.39 s of it, for an index that is
  now 1.35 GB of SQLite. Tab 1's browser waited 11.9 s. The load needs work; round two's parts, after
  this branch merges and dev is deployed, say which part, and then the PM rules.

## Proposal (before building)

### What the student waits for, and where each part is on record

Two cases. The second is the classroom one, because students searching at the same moment make Lambda
start new environments.

| Case | The wait the student sees | Read from |
|---|---|---|
| (i) An environment's first search, after it has already served sign-in or the empty page | the index load, then the query, then the render: the search request's `Duration` | `REPORT` of the request that logged the load line |
| (ii) A search that is a new environment's first request | the cold start (Python, FastAPI, the adapter, two Parameter Store reads), then all of (i) | that `REPORT`'s `Init Duration` plus its `Duration` |

Inside that wait, per environment:

* **The cold start**: `Init Duration`, on the environment's first `REPORT`.
* **The index load**: the holder's existing line, which covers the manifest read through the read-only
  open, with the SQLite and gzip byte counts.
* **The first query**: the holder's `search answered in <n> ms`.
* **The rest** (the suppression list and pointer reads, rendering, the adapter): `Duration` minus the
  load minus the query.

**What today's lines cannot show.** `SearchIndexHolder._download` runs in one thread. It reads a 1 MiB
chunk from S3, then inflates it, hashes the object and the file, and writes it, then reads the next
chunk. So the download and the CPU work add up, apart from what the kernel's socket buffer overlaps.
ADR-0019 (c) 7 assumed they overlap. In `v1-e39-t18`, the CPU part alone took 6.96 s for the 1.04 GB
index on this Mac's cores at 1.16 CPUs. At 1,250 Mbps the 387,288,605-byte object downloads in about
2.48 s. Added together, that is about 9.44 s before the query and the render, already above the 8 s
top of (c) 7's band, and Graviton cores may be slower. That figure is an estimate. The measurement
replaces it.

### What I propose to build (only under the rulings)

1. **A load-parts line** after the existing load line, which stays exactly as it is, so the runbook's
   Logs Insights query and its tests still hold:
   `search index <id> load parts: manifest <s> s, reading the object <s> s, gunzip <s> s, object sha256 <s> s, file sha256 <s> s, file writes <s> s, open <s> s`.
   It is timed with the holder's existing `timer`, around each step of `_download`. The timer calls
   cost microseconds against seconds of loading. The line holds times and an index id only, so gate
   item 4 holds. The holder's logger is already the one `INFO` logger the app log lets through, so
   `app_logging` changes only in its docstring. The two sha256 figures are separate so the PM can see
   what dropping either hash saves. "Reading the object" is the time spent waiting on S3, so it tells
   network apart from CPU. That is the number that says whether overlapping the read with the inflate
   would pay.
2. **`scripts/first_search_wait.py`**: reads the JSON of one `aws logs filter-log-events` call (from a
   file) and prints one row per environment. A row gives the case, the init, the load and its parts,
   the query, the request's `Duration`, the student's wait, and that wait against (c) 7. It also gives
   seconds per GB of SQLite and the wait projected to the weekly warning's 1,700,000,000 bytes. It
   prints numbers and the index id, never a message's text. It is tested offline on hand-written log
   events. It makes no AWS call: the operator's block makes the one read.
3. **The runbook**, `docs/runbooks/evidence-search.md`: "Measuring the pilot from the app log" gains
   the parts line and a "First search after a cold start" procedure (the blocks below), and "What a
   refusal looks like in the app log" gains a row for the parts line.

Not touched: the load's behaviour, the index format, Terraform, the image, any prompt, model route or
effort (`card.select`, `card.markup`, `cite.choose` are untouched, and no model is called).

### How a cold start is produced, with no AWS write by the session

* **Round 1, today's image (no build):** at a time when dev has had no use for at least an hour. Each
  environment's first `REPORT` shows whether it was cold, so a warm round is recognised and repeated
  rather than recorded.
* **Round 2, after this branch merges:** the operator's dev deploy (the runbook's Step 8,
  `scripts/tub_deploy.sh dev`) replaces every environment. Step 8's health check warms one of them,
  and that one serves sign-in.
* **Both cases in one round:** sign in, open a second tab on the empty search page, and search in tab
  1 (case (i)). Within three seconds, while tab 1 is still loading the index, search in tab 2. An
  environment serves one request at a time, so Lambda has to start a new one for tab 2 (case (ii)).
  The log stream and `Init Duration` confirm which case each request was.
* Optionally, the operator notes Chrome DevTools' timing for tab 1's search request, to show that the
  felt wait is the server's. That reading is from a Mac. A Chromebook adds only its own render of a
  page under 150 KB.

### What is recorded, and where

* The operator's read of the lines, then the figures: in this report's operator records, in both
  rounds.
* The dev row of `docs/data/evidence-search-pilot.md`'s "Measured from the app log" table, if Q3 (A).
* The procedure: in the runbook (in `constraints.packages`).
* What follows: a recommendation in this report on whether the load needs work, and which change
  (dropping one hash, overlapping the read with the inflate on a reader thread, a faster gzip inflater
  that keeps the published object as it is, or a different compression that changes the index format).
  Each comes with the figure it saves. Per the spec, nothing changes before the PM rules.

### The operator's blocks, cost and time

They run only after the ruling. Each round costs under a tenth of a cent: two environments × about
14 s × 2 GB is about 56 GB-s at arm64's $0.0000133334, so about $0.00075, inside the free tier. On
top of that come four small S3 reads (the object download inside the region is free) and one log
read. A round takes about 5 minutes after the hour without dev use. Round 2 adds the deploy, about 3
minutes. The blocks are below, under [Operator follow-ups](#operator-follow-ups).

### Files I will touch (under Q1 (B) or (C))

* `packages/debate_core/src/debate_core/application/search_index_holder.py`: the parts line and its
  docstring section.
* `packages/debate_core/tests/application/test_search_index_holder_app_log.py`: red first. The parts
  add up to no more than the load. Each S3 read wait is exact under a scripted clock. The existing
  line is unchanged. No query is in either line.
* `packages/debate_api/tests/test_app_logging.py`: red first. The first search through a cold app
  writes the parts line to the app log with its level and logger, and never the query. The names carry
  `first_search`.
* `packages/debate_api/src/debate_api/app_logging.py`: its docstring only.
* `scripts/first_search_wait.py` (new) and `tests/scripts/test_first_search_wait.py` (new, hand-written
  events, red first).
* `docs/runbooks/evidence-search.md` as above. `docs/data/evidence-search-pilot.md` only under Q3 (A).
* This report, and the spec's `constraints.packages` only if a ruling widens it.

**The node's criterion passes today with nothing built.** `uv run pytest packages/debate_api/tests -k
"cold or first_search"` already selects 4 unrelated tests
(`test_a_season_setting_the_app_cannot_read_stops_its_cold_start[...]`, 4 of 1,194). The new tests
carry `first_search` in their names so the criterion selects them too (Q5).

### Questions for the PM

**Q1. What is built before the measurement?**
* (A) Nothing. Round 1 only, from today's lines. The parts line is built only if the load needs work.
  This is cheapest and answers "within (c) 7?" this week. Which part is slow stays an estimate from the
  Mac.
* (B) Build the parts line and the script, merge, deploy dev, and measure once (round 2). This answers
  both questions in one round, but waits for the merge and a deploy.
* (C) Both: round 1 now, from the raw lines I compute by hand, and round 2 after the deploy, with the
  parts. **Recommended.** The pilot gets its answer before `v1-e39-t10`, the parts come with the next
  dev deploy, and the parts line stays in place for prod's beta as the index grows.

**Q2. How the lines become figures.**
* (A) `scripts/first_search_wait.py`, tested on hand-written events, for round 2 and later prod reads.
  **Recommended:** pairing a load line with the `REPORT` that follows it in the same stream is
  error-prone by hand, and a figure in a report should come from computed values.
* (B) The operator pastes the raw lines and the session computes, as round 1 does under (C).
* (C) Logs Insights queries in the console. Pairing by stream and by order is awkward there.

**Q3. Where dev's figures are recorded.**
* (A) This report, plus the dev row of `docs/data/evidence-search-pilot.md`, which `v1-e39-t10` set up
  for exactly these figures. This adds `docs/data` to `constraints.packages`. **Recommended.**
* (B) This report and the runbook only, with the data table left to the PM.

**Q4. Which cases are measured.**
* (A) Both (i) and (ii), with the two-tab method, and tab 1's DevTools timing noted. **Recommended:**
  (ii) is the classroom's case, and the timing ties the server's figure to the browser.
* (B) Only (i), the first search after sign-in.

**Q5. The target, and the node's criterion.**
(c) 7's band is "6 to 8 s at the 1 GB ceiling". `v1-e39-t18`, in a reading the PM accepted, took it to
mean the first search's wait, with init's 1 to 2 s on top. Today's index is already past 1 GB.
* (A) Judge the measured wait against 8 s as it is (stricter, since the index is past 1 GB). Report
  seconds per GB and the wait projected to 1,700,000,000 bytes: at the Mac's 6.96 s per 1.04 GB,
  about 11.3 s of CPU alone. The node's criterion stays, and the new tests carry `first_search`.
  **Recommended.**
* (B) Scale the band to today's size before judging, or narrow the criterion to the new test files.

### The PM's rulings of 2026-12-17

* **Q1: C.** Round one now, from today's log lines. Build the per-part load line (the S3 read, gunzip,
  each sha256, the file writes, the open), and measure round two after the next dev deploy, which the
  operator runs.
* **Q2: A.** `scripts/first_search_wait.py`, tested offline on hand-written log events.
* **Q3: A.** This report, plus the dev row of `docs/data/evidence-search-pilot.md`. `docs/data` joins
  `constraints.packages`, which the spec now records with a comment naming the ruling.
* **Q4: A.** Both cases: the first search after sign-in, and a new environment's first request (two
  tabs), with tab 1's DevTools timing.
* **Q5: A.** Judged against 8 s as written, with seconds per GB and a projection to 1.7 GB. The new
  tests carry `first_search` in their names.
* Every test is red first. The whole affected set runs to the end (`hard_stop.py 600
  affected_tests.py --run --slow`) before the report and after any sync. No push, no pull request.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| the-first-searchs-wait-measured-on-the-f | PARTIAL | Built, red then green, 22 of 22 mutants caught; the measurement and the ruling on it are open (ac1) |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the first search's wait on dev's function is measured and recorded against ADR-0019 (c) 7, and what follows is ruled by the PM | NOT RUN (round one recorded) | Round one is measured and recorded ([Round one](#round-one-todays-image-on-dev-2026-12-17): 11.75 s and 11.18 s, over 8 s). Still needs round two, after this branch merges and dev is deployed, then the PM's ruling. The blocks are in [Operator follow-ups](#operator-follow-ups); the figures go in [the data doc's table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start) and here |
| Node: "First-search wait tests pass" (`uv run pytest packages/debate_api/tests -k "cold or first_search"`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_api/tests -k "cold or first_search" -q` → `5 passed in 5.95s`: the 4 season tests it already selected, and `test_the_first_search_on_a_cold_app_logs_its_load_parts_after_its_load_and_never_the_query` |

## How it was built

### The tests first

* **`0653395`, a commit of its own.** The four existing `v1-e39-t10` app-log tests drove the holder
  with a timer that answers a fixed list of readings, so they pinned how often the holder reads its
  timer. They now read an `AdvancingTimer`, which stands still until a fake moves it: the bucket (per
  manifest read, before the first byte, per byte, at the object's end), the reader's open, and the
  search. The words and values they pin are unchanged. They passed on the unchanged holder (4 passed)
  before anything else moved.
* **`e92037b`, the red run.** The skeleton was the script with its names and no behaviour; the holder
  was unchanged.
  * Holder (`test_search_index_holder_app_log.py`): **4 failed, 3 passed**. The two existing tests and
    the two new parts tests failed for lack of the parts line, at their list comparisons. The refused
    load, the passage search and the card-only lease passed on the old code, as the guards they are.
  * API (`test_app_logging.py`): **1 failed, 9 passed**. The new
    `test_the_first_search_on_a_cold_app_logs_its_load_parts_after_its_load_and_never_the_query`
    failed at `parts == [loads[0] + 1]`.
  * Script (`tests/scripts/test_first_search_wait.py`): **11 failed, 1 passed**. Each failed at a
    comparison with hand-written lines or an exit status. The test that the script never prints a
    message, stream or request id passed on a skeleton that prints nothing; mutant S9 below shows it
    failing.
  * Together, `16 failed, 13 passed`, every failure at an assertion.
* **How each part is pinned.** In the holder's parts tests, each step takes its own rate per byte on
  the test's clock:

  | Step | What the fake does | Rate |
  |---|---|---|
  | reading the object | the bucket, for each byte it sends | 1 µs a byte, plus 0.3 s before the first byte and 0.02 s at the end |
  | object sha256 | sees the gzip bytes | 2 µs a byte |
  | file sha256 | sees the SQLite bytes | 2 µs a byte |
  | gunzip | for each byte it gives out | 3 µs a byte |
  | file writes | for each byte written | 5 µs a byte |
  | manifest, open | fixed | 0.04 s and 0.07 s |

  So each part's expected figure is worked out by hand from the fixture's own sizes. A time booked to
  the wrong step shows as a wrong number. The fixture's object spans several reads, which the test
  asserts first.
* **The script's events are written by hand**, in `filter-log-events --output json`'s shape, with two
  streams' requests interleaved in time. The expected figures were worked out by hand, for example
  6.96 / 1.043304448 = 6.67 s per GB, × 1.7 = 11.34 s.

### Green

`2c47d65` and `9b9e55d`, with every run bounded by `hard_stop.py 115`:

* the three test files → `29 passed`;
* those, plus every `test_search_index_holder*.py`, `test_season_indexes.py` and the whole
  `packages/debate_api/tests` → `1252 passed in 11.19s`.

### Mutants: 22 of 22 caught

Each mutant was planted alone. Its test files ran under `-n 0` with a fresh
`HYPOTHESIS_STORAGE_DIRECTORY`, and the file was restored from `HEAD` after each run. The tree was
clean after the last. Every catch was an assertion, none a crash.

The first pass left three to deal with:
* **The final read (H2) survived.** The fake bucket ended its object in no time, so it now takes 0.02 s
  there.
* **One mutant (H8) was mine and ineffective.** It set a variable nothing read; it was replaced with
  the version below.
* **S1 ("case (ii) for any first request in the window") crashed on a `None`** instead of failing an
  assertion. That showed its position check was redundant, because Lambda writes `Init Duration` only
  on an environment's first request. So case (ii) is now that field alone, and S1 is "case (ii)
  never".

| Mutant | Caught by |
|---|---|
| H1 a read inside the loop not counted | 3 failed (the parts lines) |
| H2 the read that finds the object's end not counted | 1 failed (`..._give_each_steps_time_...`) |
| H3 the object's sha256 booked to the file's | 1 failed |
| H4 gunzip booked to reading | 1 failed |
| H5 the writes not counted | 1 failed |
| H6 the open not measured | 3 failed |
| H7 the manifest not measured | 3 failed |
| H8 the load line's total leaves out the open | 3 failed |
| H9 the parts in seconds, not milliseconds | 3 failed |
| H10 the parts line written inside the download, before its checks | 5 failed, among them the refused load |
| H11 the parts line before the load line | 4 failed, among them the API's order check |
| S1 case (ii) never | 2 failed |
| S2 every event read as one stream | 3 failed |
| S3 the file's order, not time order | 1 failed (`..._in_time_order_...`) |
| S4 a replacement taken for a cold start | 1 failed |
| S5 the load per GB of gzip, not SQLite | 3 failed |
| S6 the rest of the request keeps the query | 2 failed |
| S7 case (i)'s cold start read from the wrong request | 2 failed |
| S8 a load with no `REPORT` yet dropped | 1 failed |
| S9 the stream's name printed in the heading | 7 failed, among them `..._never_prints_a_message_a_stream_or_a_request_id` |
| S10 a warm round exits 0 | 3 failed |
| S11 the cold start not added in case (ii) | 2 failed |

Not tested: a first search of exactly 8.00 s (`<=` against `<`). It is one comparison, and it stated
nowhere which side the band's edge falls on.

### The whole-repo checks and the affected set

* `uv run ruff check .` → `All checks passed!`; `uv run ruff format --check .` → `2413 files already formatted`
* `uv run pyright` (the whole project, as CI) → `0 errors, 0 warnings, 0 informations`
* `uv run lint-imports` → `Contracts: 22 kept, 0 broken.`; `uv run scripts/check_thin_handlers.py` → `OK: 79 ... within 25 statements`
* `uv run scripts/validate_specs.py` → `OK: 740 files, 41 epics, 677 tasks, 22 releases` (Goal left `InProgress`)
* `uv run scripts/check_links.py` → `OK: 4320 relative links and anchors in 781 Markdown files`;
  `scripts/docs_index.py --check-descriptions` → `All 82 indexed documents under docs/ have a description`;
  `scripts/check_command_blocks.py --base origin/dev` → `OK: no '#' comments in 782 shell code blocks ...`;
  `pre-commit run check-merge-conflict --all-files` → `Passed`
**The affected set, run to the end**, at `bef04fd`. The selection was 373 of 870 test files
(42.9%), chosen in 28.4 s from 10 changed files. The holder is imported across the API and the CLI.
* **The first run was stopped by its bound.**
  `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` was stopped
  at its 600-second limit (exit 124) during pytest's session teardown. It had reported 9,146 of the
  9,162 fast tests, every one passed, with no failure and no error. The slow phase had not started.
  The Mac's load average rose to 21 during the run.
* **So each half was run to the end on its own,** over the same saved selection
  (`affected_tests.py` stdout, 373 files):
  * **The slow tests:** `affected_tests.run_slow_tests` over that list, the function `--slow` calls,
    under `hard_stop.py 600` → `42 passed in 21.70s`, then `Slow tests: 8 test files, pytest exited 0
    after 24 s; passed.`
  * **The fast tests:** `.venv/bin/python scripts/hard_stop.py 600 .venv/bin/python -m pytest -n auto
    -m "not slow and not live"` over the list, the script's own command → **`9162 passed, 3 warnings
    in 554.65s`**, exit 0. The 3 warnings are the network-guard smoke tests' own deliberate refusals
    (`pytest_socket` "A test tried to use socket..."), unrelated to this change.
* No sync was made, so there is no second run.

## Round one: today's image on dev, 2026-12-17

Run by the operator from 06:03:25 UTC (00:03 in Chicago) with the two blocks under [Operator
follow-ups](#operator-follow-ups): sign-in, then two tabs searched within three seconds of each other.
`scripts/first_search_wait.py` read the window's events and exited 0 with `First searches measured: 2,
on 2 environments in the window.` Recorded in [the data doc's
table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start).

| | Environment 1, case (i): after sign-in | Environment 2, case (ii): a new environment's first request |
|---|---|---|
| Cold start (`Init Duration`) | before the window | 2,501 ms, on this request |
| Index | `ff205f4a3c8344b2`: 1,349,345,280 SQLite bytes, 500,731,041 gzip | the same |
| Index load | 11.39 s | 10.94 s |
| Load parts | not in the log (image before this task) | the same |
| Query; rest of the request | 39 ms; 317 ms | 37 ms; 206 ms |
| **First search** (`Duration`) | **11.75 s, over 8 s by 3.75 s** | **11.18 s, over by 3.18 s**; **13.68 s with the cold start** |
| Load per GB of SQLite | 8.44 s | 8.11 s |
| At 1,700,000,000 SQLite bytes: load, first search | 14.35 s, 14.71 s (over by 6.71 s) | 13.78 s, 14.03 s (over by 6.03 s) |
| Chrome DevTools, tab 1 | *Waiting for server response* 11.9 s (total not recorded) | not timed |

**What it says**, from these figures and earlier ones, worked out here:
* **Both cases are over (c) 7's 8 s,** by 3.2 to 3.8 s. In the classroom's case the student waits
  13.68 s.
* **The wait is the server's.** Tab 1's browser waited 11.9 s for a request the function took 11.75 s
  over, so CloudFront and the network add about 0.15 s. A Chromebook would wait the same, plus its own
  render.
* **The load is nearly the whole wait.** The query is 37 to 39 ms, and the rest of the request 206 to
  317 ms.
* **The index has grown 29.3% since `v1-e39-t18`'s measurement.** It was 1,043,304,448 SQLite bytes
  and 387,288,605 gzip on 2026-11-10. The gzip object is 62.6% of the 800 MB revisit trigger, and two
  copies at a swap are 62.8% of the 4,096 MB of storage.
* **Lambda's cores are not slower than the Mac's, as far as one round shows.** Two estimates added
  together: t18's CPU rate in the image on this Mac (6.96 s for 1.04 GB), scaled to today's file, is
  about 9.00 s, and the download at 1,250 Mbps about 3.20 s, about 12.21 s in all. The function took
  10.94 to 11.39 s. Whether that is faster cores or the kernel overlapping some of the download is
  for round two's parts to say.
* **No timeout is near.** At the weekly warning's 1.7 GB, case (ii) projects to about 16.5 s (14.03
  s plus the 2.50 s cold start), under the function's and CloudFront's 30 s.
* **Environment 1's cold start was before the window.** Its first request came before 06:03:25 (a
  request to the pilot before block 1, for example). That does not change case (i)'s wait, which
  never includes the cold start.

**So the load needs work.** Which change, and what each saves, waits for round two's parts (the PM's
Q1 C). The candidates:
* overlap the S3 read with the CPU work: at most the read's share, about 3 s if the read is serial
  today;
* drop one of the two hashes: that hash's share;
* a faster gzip inflater that leaves the published object as it is: part of gunzip's share;
* another compression: a change of index format, for the build and the function both.

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

* `packages/debate_core/src/debate_core/application/search_index_holder.py`: `_LoadParts` and
  `_Stopwatch`. Each step of `_load` and `_download` is timed on the holder's timer, and the `load
  parts` line follows the load line, whose words and wall-clock total are unchanged. The docstring's
  "What the app log learns" now names three lines.
* `packages/debate_api/src/debate_api/app_logging.py`: docstring only. The holder's logger was already
  the one `INFO` logger the app log lets through.
* `scripts/first_search_wait.py` (new): the round's report from one `filter-log-events` read.
* Tests:
  * `packages/debate_core/tests/application/test_search_index_holder_app_log.py`: the advancing timer,
    the parts line in the existing tests, and three `first_search` tests.
  * `packages/debate_api/tests/test_app_logging.py`: one `first_search` test.
  * `tests/scripts/test_first_search_wait.py` (new): 9 tests, 12 cases.
* `docs/runbooks/evidence-search.md`: "The first search after a cold start (`v1-e39-t32`)" under
  "Measuring the pilot from the app log", and the parts line in the app log's table.
* `docs/data/evidence-search-pilot.md`: "The first search after a cold start", an empty table for the
  rounds (Q3 A).
* The spec: `docs/data` in `constraints.packages` (Q3 A), with a comment naming the ruling.

## Deviations from the spec

* **`constraints.packages` gains `docs/data`** by the PM's ruling Q3 (A), as recorded in the spec.
* **`tests/scripts/test_first_search_wait.py`** is outside the packages as listed. It is the test of
  `scripts/first_search_wait.py`, in the place every script's tests live (`scripts` is in the list).
* **The node's criterion selected 4 unrelated tests before this task** (`-k "cold or first_search"`
  matches `..._stops_its_cold_start`). Per Q5 (A) it stays, and the new tests carry `first_search`, so
  it now runs them as well.
* **ADR-0019 (c) 7's "decompression and hashing overlapped" is not what the code does.** The holder
  reads, inflates, hashes and writes one chunk after another in one thread. That is not changed here
  (the spec: stop for the PM's ruling before any change to the load). The parts line measures it.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

* **The parts go on a line of their own, after the load line.** The runbook's Logs Insights `parse`
  and `v1-e39-t10`'s tests read the load line word for word, so it is unchanged.
* **The parts in whole milliseconds, the total in seconds as before.** A hash of the object is a few
  hundred milliseconds on today's index. Whole milliseconds show it, and an integer is easy for a
  `parse` to read.
* **Where the small costs go.** *Reading the object* is the wait for each chunk, the first request's
  latency included, and the final read that finds the end. The file's opening, closing, chmod and
  rename count as *file writes*. The load line's total is still the wall clock from the manifest read
  to the open, so the parts add up to it, give or take the few microseconds between steps.
* **Case (ii) is the request whose `REPORT` carries `Init Duration`**, which Lambda writes only on an
  environment's first request.
* **A load into a directory already holding an index** is a new pointer's replacement, not a cold
  start, and the script names it and does not measure it.
* **The projection to 1.7 GB is linear in the SQLite bytes.** The load's CPU parts are per byte, and
  so is the download.
* **Round one's two blocks** are those already handed over in the proposal, plus a run of the script
  from this worktree, so its figures are computed and not worked out by hand from pasted lines.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

No `#` comments are in the blocks (working agreement 9). Each round costs well under a cent and takes
about 5 minutes. All it changes is the log it reads.

**Round one, on today's image** (Q1 C, now). Start it only when nobody has used dev for at least an
hour.

**Block 1: note the start** (local, about a second). Success: a `start` line.

```bash
cd "${HOME}"; date -u +%s > "${HOME}/t32-start-seconds"; echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
```

Then, in Chrome:

1. Open `https://tub.dev.wfbdebate.com/` and sign in.
2. Open a second tab on `https://tub.dev.wfbdebate.com/search`.
3. Open DevTools' Network panel in tab 1, and search `nuclear war` there.
4. Within three seconds, while tab 1 is still waiting, search `climate change` in tab 2.
5. When both result pages are shown, note tab 1's search request's *Waiting for server response* and
   its total, from its Timing tab.

**Block 2: read the round and report it** (read-only, `debate-admin`, a few seconds). It runs the
script from this task's worktree. Success: `exit 0`, an `Environment` section in `(case i)` and one
in `(case ii)`, and `First searches measured: 2`. The parts line says *not in the log*, since today's
image predates it. Paste the output back with tab 1's two DevTools figures. It holds figures and an
index id only. `exit 1` with `No first search in this window` means dev was warm: wait another hour
and run both blocks again.

```bash
cd "${HOME}/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e39-t32-the-first-searchs-wait-measured-on-the-function"; S="$(cat "${HOME}/t32-start-seconds")"; J="$(mktemp)"; aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app --start-time "$((S * 1000))" --output json > "${J}" && uv run scripts/first_search_wait.py "${J}"; echo "exit $?"; rm -f "${J}"
```

If round one's lines were already read with the proposal's raw-lines block, paste those lines instead,
and the figures will be worked out from them.

**Round two, after this branch merges** (Q1 C). Deploy dev as the evidence search runbook's [Step
8](../runbooks/evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront)
says, from an up-to-date dev worktree. Then run the runbook's [The first search after a cold
start](../runbooks/evidence-search.md#the-first-search-after-a-cold-start-v1-e39-t32) at once: its
two blocks, with the searches between them. The deploy replaces every environment, so the round is
cold. Success: `exit 0`, both cases, and every `load parts:` line with seven figures. Paste the
output back with tab 1's DevTools figures.

**After round two:** the figures go into the data doc's table and here. Then comes the recommendation
on whether the load needs work, each candidate change with the figure it saves, for the PM's ruling.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **ADR-0019 (c) 7 says the download overlaps decompression and hashing; the holder does them one
  after another.** Whether to overlap them, drop a hash, or inflate faster waits for round two's parts
  and the PM's ruling (this task's ac1). The ADR's sentence is the PM's to correct either way.
* **The prod beta's first-search figures**: the same procedure on `debate-prod-tub-app` after the
  beta's first week, beside the "Measured from the app log" row (`v1-e39-t10`).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17

**Notes:** Accepted as a partial close.

- Round one accepted: 11.75 s after sign-in, 11.18 s (13.68 s with the cold start) as a new
  environment's first request; over 8 s; the wait is the index load, on the server side. Projection at
  1.7 GB about 14 s / 16.5 s.
- Build accepted: 22 of 22 mutants caught; the affected set passed (9,162 + 42).
- Open: round two after the next dev deploy (per-part times); the PM picks the load fix from it. The
  Goal stays `InProgress`.

## Resumed 2026-12-17: round two, starting with which image dev runs

Session status: PARTIAL. Round two has not run yet, so ac1 stays open and the Goal stays
`InProgress`.

**The sync.** `scripts/task resume` built this branch from origin/dev at `d1424f5` (PR #1060). After
`git fetch origin` it is 0 commits behind, so there was nothing to bring in. t32's own merge into dev is
`842c105` (PR #1057), and the commit that adds the per-part line is `2c47d65`.

**Does dev's function run an image with t32's timing? Not yet known for certain; the evidence says no.**
* The newest `debate-dev-tub` image this Mac has built (`docker image ls`, local and read-only) is
  `0d81c542b7bfa23d1f1d815a9c8dcfd66e408ab7`, built 2026-11-12. `scripts/tub_deploy.sh` builds every
  image on the operator's Mac and tags it with its commit, so a deploy since t32 merged would normally
  have left a newer image here.
* Round one, at 06:03 UTC today, found no `load parts` line, so dev ran a pre-t32 image then.
* Which image the function runs is the function's to say, and that is an AWS read, so it goes to the
  operator (block R2-1 below). The block names the image's digest, its commit tag and push time, and
  whether that commit holds `2c47d65`. If it says LACKS, the next block is the dev deploy. If it says
  HOLDS, the next block is round two itself.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the first search's wait on dev's function measured and recorded against ADR-0019 (c) 7, and ruled by the PM | NOT RUN | Round one is recorded above. Round two (the per-part times) waits for a dev image that holds `2c47d65`: block R2-1, then the deploy if needed, then the round |
| Node: `uv run pytest packages/debate_api/tests -k "cold or first_search"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_api/tests -k "cold or first_search" -q` → `5 passed in 6.94s` (on `d1424f5`) |
| Affected set after the sync | PASS | `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → `389 passed in 65.64s`, `Affected set: 11 test files, pytest exited 0 after 67 s.`, `Slow tests: none of the selected files holds one this run takes.` (the always-run files; the branch changes nothing yet) |

### Operator follow-ups (round two)

**Block R2-1: which image dev's function runs.** Read-only, `debate-admin`, a few seconds; run it from
this task's worktree, which holds dev's history. It prints `image`, `tags ... pushed ...`, then one
verdict line:
* `HOLDS t32's timing: commit <sha>` means round two can run on the image as it is.
* `LACKS t32's timing: commit <sha> is before 2c47d65` means dev needs a deploy first.
* `... is not in this clone` means run `git fetch origin` in the worktree and repeat.

Paste the four lines back.

```bash
cd "${HOME}/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e39-t32-the-first-searchs-wait-measured-on-the-function"; U="$(aws lambda get-function --profile debate-admin --region us-east-1 --function-name debate-dev-tub --query 'Code.ResolvedImageUri' --output text)"; echo "image ${U}"; D="${U##*@}"; T="$(aws ecr describe-images --profile debate-admin --region us-east-1 --repository-name debate-dev-tub --image-ids imageDigest="${D}" --query 'imageDetails[0].imageTags' --output text)"; P="$(aws ecr describe-images --profile debate-admin --region us-east-1 --repository-name debate-dev-tub --image-ids imageDigest="${D}" --query 'imageDetails[0].imagePushedAt' --output text)"; echo "tags ${T}; pushed ${P}"; C="${T%%[[:space:]]*}"; C="${C%%-uncommitted-*}"; if git cat-file -e "${C}^{commit}" 2>/dev/null; then if git merge-base --is-ancestor 2c47d65 "${C}"; then echo "HOLDS t32's timing: commit ${C}"; else echo "LACKS t32's timing: commit ${C} is before 2c47d65"; fi; else echo "commit ${C} is not in this clone"; fi
```

**R2-1's answer** (operator, 2026-12-17): dev's function runs
`debate-dev-tub@sha256:ef3f45026fbdda77190aad7b020b45ea53b56114c56b338a91b0ffd60d3b2fd6`, tagged
`0d81c542b7bfa23d1f1d815a9c8dcfd66e408ab7`, pushed 2026-11-12T00:02:30-06:00. The block's verdict:
`LACKS t32's timing: commit 0d81c542... is before 2c47d65`. So dev is deployed first.

**Where the deploy is built.** The image is tagged with the checkout's commit, so it is built from
`tub-deploy-dev`, the worktree the 2026-11-12 deploy used. That worktree is clean (no `git status
--porcelain` lines) and still at `0d81c54`. It is moved to `d1424f5`, origin/dev's head, which holds
`2c47d65` and whose affected set passed above. It is not built from this task branch, whose report
commit is not on dev. The dry run comes first, then the deploy (working agreement 11).

**Block R2-2: the dry run.** About 4 minutes: `uv sync`, then the image build. Docker Desktop must be
running. No AWS call and no push.

The block stops, with a message, on any of these:
* the worktree has local changes;
* Docker is not running;
* `TUB_DEPLOY_PROFILE` is set, since the deploy must use its own profile.

Success looks like `checkout d1424f5a44b2e3b8d46d249b545935e03600e34f, holds 2c47d65`, then
`Dry run complete. debate-dev-tub:d1424f5a44b2e3b8d46d249b545935e03600e34f built; nothing was pushed
and no AWS call was made.` and `exit 0`. A tag carrying `-uncommitted-` means the checkout was not
clean: stop there. Paste the last lines back.

```bash
cd "${HOME}/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/tub-deploy-dev"; if [ -n "$(git status --porcelain)" ]; then echo "STOP: tub-deploy-dev has local changes"; elif ! docker info > /dev/null 2>&1; then echo "STOP: Docker is not running; start Docker Desktop and run this again"; elif env | grep -q '^TUB_DEPLOY_PROFILE='; then echo "STOP: TUB_DEPLOY_PROFILE is set; unset it first"; else git fetch --quiet origin && git checkout --quiet --detach d1424f5a44b2e3b8d46d249b545935e03600e34f && git merge-base --is-ancestor 2c47d65 HEAD && echo "checkout $(git rev-parse HEAD), holds 2c47d65" && uv sync --all-packages --quiet && scripts/tub_deploy.sh dev --dry-run; echo "exit $?"; fi
```

The deploy itself (R2-3) follows once the dry run's lines are back, then round two's two blocks.

**R2-2's answer** (operator, 2026-12-17): `checkout d1424f5a44b2e3b8d46d249b545935e03600e34f, holds
2c47d65`; both wheels built; `Dry run complete. debate-dev-tub:d1424f5a44b2e3b8d46d249b545935e03600e34f
built; nothing was pushed and no AWS call was made.`; `exit 0`. The tag carries no `-uncommitted-`.

**What else reaches dev with this deploy.** The function moves from `0d81c54` to `d1424f5`, 365 commits.
Read from git (`git diff --stat 0d81c54 d1424f5 -- packages/debate_api/src infrastructure ...`), the app
changes in them are t18's backfile seasons (`8b6e712`, PR #912) and t32's timing line. Neither stops
the new image from starting on the function as it is configured now:
* t18's `TUB_EARLIER_SEASONS` is optional. Unset, the search page is today's. Set, as t18's Terraform
  sets it on dev (`hspolicy25,hsld25,hspolicy24,hsld24`), each season's index is read only when a
  student picks it. A default search still loads `current.json`'s index, which is what round two
  measures.
* The index source still reads `reports/tub/search/current.json`. t18 only added a pointer key per
  season.
* No other Terraform change touches the function (`infrastructure/modules/evidence_search/main.tf`
  changes only that variable).

If `/healthz` fails after the push, the function still names the new digest. The image to go back to
is the one R2-1 read: `debate-dev-tub@sha256:ef3f45026fbdda77190aad7b020b45ea53b56114c56b338a91b0ffd60d3b2fd6`.

**Block R2-3: the dev deploy.** About 3 minutes: the script builds again (cached), pushes as
`debate-dev-tub-deployer`, points `debate-dev-tub` at the new digest, and checks `/healthz` through
CloudFront. The cost is one image in ECR, a few cents a month. The deployer profile needs a live sign-in
(`aws sso login --sso-session debate`); the script says so if it has none.

The block stops, with a message, if `tub-deploy-dev` is not at `d1424f5`, has local changes, Docker is
not running, or `TUB_DEPLOY_PROFILE` is set. Success ends with `{"status":"ok"}`,
`Deployed d1424f5a44b2e3b8d46d249b545935e03600e34f to dev: https://tub.dev.wfbdebate.com/`, a
`Function debate-dev-tub runs ...@sha256:<digest>` line and `exit 0`.

```bash
cd "${HOME}/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/tub-deploy-dev"; if [ "$(git rev-parse HEAD)" != "d1424f5a44b2e3b8d46d249b545935e03600e34f" ]; then echo "STOP: tub-deploy-dev is not at d1424f5"; elif [ -n "$(git status --porcelain)" ]; then echo "STOP: tub-deploy-dev has local changes"; elif ! docker info > /dev/null 2>&1; then echo "STOP: Docker is not running; start Docker Desktop and run this again"; elif env | grep -q '^TUB_DEPLOY_PROFILE='; then echo "STOP: TUB_DEPLOY_PROFILE is set; unset it first"; else scripts/tub_deploy.sh dev; echo "exit $?"; fi
```

The deploy replaces every environment, so round two is cold as long as nobody else uses dev between the
deploy and the searches. Round two's first block (the start time and the two-tab searches) follows once
the deploy's last lines are back.

**R2-3's answer** (operator, 2026-12-17): pushed
`debate-dev-tub@sha256:1782bf3a380e08353c2b0d0c206ae4bc802ff2d7d1b832adb5b74a46eadda888` as
`debate-dev-tub-deployer`; `/healthz` answered `{"status":"ok"}`; `Deployed
d1424f5a44b2e3b8d46d249b545935e03600e34f to dev`; `exit 0`. Dev's function now runs an image that holds
`2c47d65`, t32's per-part line.

**Block R2-4: the start time, then the two-tab searches.** About a second for the block. Run it before
anyone uses dev, so the first searches load the index cold. It prints a `start` line. Then, in Chrome:

1. Open `https://tub.dev.wfbdebate.com/` and sign in.
2. Open a second tab on its `/search` page.
3. Open DevTools' Network panel in tab 1, and search `nuclear war` there.
4. Within three seconds, while tab 1 is still waiting, search `climate change` in tab 2.
5. When both result pages show, note tab 1's search request's *Waiting for server response* and its
   total, from the request's Timing tab.

```bash
cd "${HOME}"; date -u +%s > "${HOME}/first-search-start-seconds"; echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
```

The read (R2-5) follows once the `start` line and tab 1's two figures are back.

**R2-4's answer** (operator, 2026-12-17): the round started at 2026-12-17T18:09:02Z. Tab 1's DevTools
showed 206 ms waiting for the server, which no cold load can produce; R2-5's read below says why.

**R2-5: the read** (the runbook's read block, run from this worktree, read-only, `debate-admin`).
Its output, whole (it holds no card, school or team):

```text
Environment 1: the first search after the environment had served another request (case i)
  cold start: Init Duration 2270 ms, on an earlier request
  index ff205f4a3c8344b2: 1349345280 SQLite bytes from a 500731041-byte object
  index load: 10.82 s
  load parts: manifest 78 ms, reading the object 1006 ms, gunzip 6806 ms, object sha256 409 ms, file sha256 950 ms, file writes 1551 ms, open 20 ms
  query: none in this request (another page loaded the index); the rest of the request: 266 ms
  first search: 11.09 s, against ADR-0019 (c) 7's 8 s: over by 3.09 s
  load per GB of SQLite: 8.02 s; at 1700000000 bytes: load 13.63 s, first search 13.90 s, over 8 s by 5.90 s
Environment 2: a search as a new environment's first request (case ii)
  cold start: Init Duration 2296 ms, on this request
  index ff205f4a3c8344b2: 1349345280 SQLite bytes from a 500731041-byte object
  index load: 10.58 s
  load parts: manifest 51 ms, reading the object 765 ms, gunzip 6853 ms, object sha256 458 ms, file sha256 937 ms, file writes 1515 ms, open 2 ms
  query: 29 ms; the rest of the request: 284 ms
  first search: 10.89 s, against ADR-0019 (c) 7's 8 s: over by 2.89 s; with the cold start: 13.19 s
  load per GB of SQLite: 7.84 s; at 1700000000 bytes: load 13.33 s, first search 13.64 s, over 8 s by 5.64 s
First searches measured: 2, on 2 environments in the window.
exit 0
```

**The parts.** Each environment's seven parts add up to its load to the millisecond (10,820 ms and
10,581 ms). Gunzip is most of it in both: 6,806 and 6,853 ms, 63% and 65% of the load. The rest:
file writes 1.5 s, the file's sha256 0.9 s, reading the object 0.8 to 1.0 s, the object's sha256 0.4 to
0.5 s, the manifest and open under 0.1 s. The index is round one's (`ff205f4a3c8344b2`), and the loads
match round one's within 0.6 s (10.94 and 11.39 s there).

**Environment 1's load came from a request with no `search answered` line.** Only a search or a card
page loads the index (`search_pages.py`: `search_page` leases only with words, and always logs the
query; `card_page` leases without one). So the request that loaded environment 1's index was either
not a search, or a search whose query line did not land in it. Tab 1's 206 ms then fits a search on
an environment already holding the index. Which request it was is read next (R2-6), from each
request's shape only: its time, duration, cold start, and each line's level and logger, never its text.

**R2-6: each request's shape.** A one-off read (`request_shapes.py`, in the session's scratchpad, not
committed; tried first on hand-written events with a planted `WARNING` text, which it did not print). It
prints per request its start after the window's start, `Duration`, `Init Duration`, and each line as a
Lambda platform word or `<LEVEL> <logger> [loaded|parts|answered|closed|other]`. Read-only,
`debate-admin`, run by the operator. In seconds after 23:29:12Z, when environment 1 started (the
operator's start file says 18:09:02Z; nothing reached the function in between, so the round was cold):

| Seconds | Environment 1 | Environment 2 |
|---:|---|---|
| 0.0 | cold start 2,270 ms, then a 5 ms request | |
| 24.4 | 525 ms, no app line | |
| 25.1 | 11,086 ms: `loaded`, `parts`, no `answered` | |
| 36.2, 40.8, 44.1 | 4, 16 and 5 ms, no app line | 36.6: cold start 2,296 ms, then 10,893 ms: `loaded`, `parts`, `answered` |
| 59.4, 70.0 | | 84 and 86 ms: `answered` each |

The operator's account matches: the first page was a tab left on a card, sent to sign-in and back.
So environment 1's load was a card page's, after sign-in, and tab 1's search was one of environment 2's
two warm searches (84 or 86 ms on the function, 206 ms in the browser). Environment 2 is a true case
(ii): a search as a new environment's first request.

**What round two measured.**
* **Case (ii), a search: 10.89 s, 13.19 s with the cold start**, over 8 s by 2.89 s (5.19 s with it).
* **The first page after sign-in was a card's: 11.09 s**, over 8 s by 3.09 s. A student who follows a
  card link after a cold start waits this long, so it is a real first wait, but it is not a search.
  Case (i) as a search stands from round one: 11.75 s, on the same index and an image whose load did the
  same work.
* **The load, by part**, from both environments: gunzip 6.81 and 6.85 s (63 to 65% of the load); file
  writes 1.55 and 1.52 s; the file's sha256 0.95 and 0.94 s; reading the object 1.01 and 0.77 s; the
  object's sha256 0.41 and 0.46 s; the manifest and open under 0.1 s.

**The script called the card page a first search.** That was this task's mistake. It had a test
pinning the same wording for a card page, and called that page's request case (i), a first search. Fixed
in `814b094`, test first:
* Red: the card-page test's expected lines now say `the first page to need the index was not a search
  (a card's)`, `query: none, this request was not a search`, `first page: ...`, and a summary counting
  it apart (`First searches measured: 0, and 1 first page that was not a search, ...`). A second test
  puts a card page as a new environment's first request (case (ii)) beside a two-tab round, with figures
  worked out by hand (7.00 s at 1,043,304,448 bytes is 6.71 s per GB, 11.41 s at 1.7 GB, first page
  11.71 s). `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
  tests/scripts/test_first_search_wait.py -q -n 0 --tb=line` → `2 failed, 11 passed`, both at the
  heading's wording.
* Green: `13 passed`; then a third test for two such pages' plural wording → `14 passed in 0.13s`.
* Mutants, eight, each run against the test file and the file restored after (scratchpad
  `mutants.py`): searched always; the card page's case (ii) heading as case (i); the summary dropping
  other pages; the verdict always `first search`; the plural always singular; the search count counting
  every kind; every kind a search; the query line ignoring whether it searched. **8 of 8 caught, each
  at an assertion** (1 to 3 tests failing each; no other error).
* The runbook's procedure now says to sign in from a new tab, not one left on a card, and what the
  new heading and summary mean.
* `uv run ruff format` / `ruff check` on both files: clean. `uv run pyright` (the whole project, as
  CI): `0 errors`. Pyright on `scripts/first_search_wait.py` named directly reports
  `"splitlines" is not a known attribute of "None"` at `__doc__.splitlines()`. That line predates this
  fix (the same error on `HEAD~1`'s file) and is outside CI's pyright scope (`[tool.pyright] include`
  is `packages`, `tests/architecture`, `tests/smoke`).

**Recorded** in [the first-search table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start):
round two's two rows, and round one's image digest, now known from R2-1 (`ef3f4502...`, commit
`0d81c542`; dev ran it from 2026-11-12 until round two's deploy).

### The load fix: what round two's parts say, for the PM

Gunzip alone is 6.8 s. Everything else together is 4.0 s. With the cold start (2.3 s) and the rest of
the request (0.3 s), case (ii) cannot get within 8 s while gunzip stays at 6.8 s, even if every other part
went to zero (6.8 + 0.3 + 2.3 = 9.4 s). So the fix has to change how the bytes are inflated. Removing
other parts can only add to that.

| Change | What it removes, from round two's parts | Changes the index format | Measured? |
|---|---|---|---|
| Overlap reading, hashing and writing with gunzip, in threads (zlib and hashlib release the GIL on large buffers) | up to 3.9 s of the 4.0 s besides gunzip; the load becomes about gunzip's 6.8 s | no | no |
| Drop the file's sha256 (the object's sha256 already checks the bytes the file is inflated from) | 0.95 s | the manifest's file digest goes unused | no |
| A faster inflater for the same gzip (zlib-ng or ISA-L, as a wheel for arm64) | some of the 6.8 s; how much on Graviton is unknown | no | no |
| Compress the index with zstd instead of gzip | most of the 6.8 s, if zstd inflates as fast here as it usually does (several times gzip's speed) | yes: publish, manifest and holder; a new dependency in `debate_core` | no |

None of these is measured. The parts show where the time goes, not how fast a different
inflater would be on this function. Offline, a measurement would inflate today's 501 MB object with
gzip, zlib-ng and zstd in the local arm64 run image (the `debate-dev-caselist-run` image,
with `--network none`). That would turn the table's last column into figures before anything changes on the function.

### Checks at the close

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the first search's wait on dev's function measured and recorded against ADR-0019 (c) 7, and what follows ruled by the PM | PASS | Round two above (R2-5, R2-6) and round one; recorded in the data doc's first-search table; the PM's ruling of 2026-12-17 in the review below (the inflate fix goes to `v1-e39-t33`) |
| Node: `uv run pytest packages/debate_api/tests -k "cold or first_search"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_api/tests -k "cold or first_search" -q` on `a521cb3` → `5 passed in 4.01s` |
| The affected set, to the end | PASS | `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` on `a521cb3` (the final tree) → `108 of 870 test files (12.4%) chosen ... from 6 changed files`, `3960 passed in 366.85s`, `Affected set: 108 test files, pytest exited 0 after 372 s.`, `Slow tests: 2 test files, pytest exited 5 after 17 s; passed.` (the two slow files' only slow tests are deselected on a Mac) |
| `uv run scripts/validate_specs.py` | PASS | `OK: 740 files, 41 epics, 677 tasks, 22 releases` |

The run before it, on `9d79f00` (102 files), ended `1 failed, 3803 passed`: `tests/scripts/test_task_restart.py::test_an_existing_accepted_report_still_reads_accepted[v1-e39-t32-...]`,
`'PENDING' == 'ACCEPTED'`. That test walks every report whose first verdict is ACCEPTED and checks
that its last one still is, so it fails on any resumed report while its new review is empty. With the
review filled, the file passed (`989 passed in 19.76s`), and the rerun above includes it.

Dev gained two commits since this session's start (`ce25b47`, PM batch 2026-12-17b): specs and other
tasks' docs, none of this branch's files (`comm` of the two name lists, C collation, is empty), so
no sync was run.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17

**Notes:** Accepted (complete).

- ac1 PASS: measured and recorded against (c) 7 in two rounds. Round two (image d1424f5, digest
  1782bf3a): case (ii) search 10.89 s, 13.19 s with the cold start; first card page after sign-in
  11.09 s; case (i) search stands from round one (11.75 s). Load parts: gunzip 6.81/6.85 s (63-65%),
  file writes ~1.5 s, file sha256 ~0.95 s, read 0.8-1.0 s, object sha256 ~0.4 s.
- The PM's ruling on what follows: the fix must change the inflate (6.8 + 0.3 + 2.3 = 9.4 s > 8 s with
  every other part at zero). It goes to v1-e39-t33, which first benchmarks gzip, zlib-ng and zstd
  offline on today's 501 MB object in the arm64 run image (--network none), then proposes; overlapping
  read/hash/write in threads and dropping the file sha256 are added on top. Correcting ADR-0019 (c) 7's
  "overlapped" sentence goes with t33.
- 814b094 (the card-page labelling fix) accepted: red 2 failed, green 14 passed, 8 of 8 mutants
  caught; runbook updated.
- The dev deploy to d1424f5 (R2-3) recorded, with the rollback digest ef3f4502.
- Follow-up: first_search_wait.py's __doc__ pyright error outside CI scope (E41 P3).
- Set the Goal to Succeeded.
