# Session report: v1-e39-t32-the-first-searchs-wait-measured-on-the-function

| | |
|---|---|
| Task | `v1-e39-t32-the-first-searchs-wait-measured-on-the-function` — The first search's wait after a cold start is measured on the function itself |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t32-the-first-searchs-wait-measured-on-the-function.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t32-the-first-searchs-wait-measured-on-the-function.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t32-the-first-searchs-wait-measured-on-the-function` |
| Session status | IN PROGRESS: proposal, waiting for the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Stopped at the proposal below, as asked: nothing is built, measured or deployed yet. Students search
on Chromebooks through the web, but the wait for the first search happens on the server (ADR-0019
(c) 8). So the measurement reads the function's own log group, `debate-dev-tub-app`, and nothing on the
client. That log already holds Lambda's `REPORT` lines (each request's `Duration`, and `Init Duration`
on an environment's first request), and the index holder's `search index <id> loaded in <s> s` line
(`v1-e39-t10`). Nobody has read them together on dev yet: the dev row of
`docs/data/evidence-search-pilot.md`'s "Measured from the app log" table is empty. Those lines can say
whether the first search fits (c) 7. They cannot say which part of the load is slow, and so they cannot
say whether one hash or a cheaper decompress would help. Five questions for the PM are at the end of
the proposal.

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
| the-first-searchs-wait-measured-on-the-f | PROPOSED | Stopped at the proposal for the PM's ruling; nothing built |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the first search's wait on dev's function measured and recorded against ADR-0019 (c) 7, and ruled by the PM | NOT RUN | Waiting for the PM's ruling on the proposal; operator-run after it |
| Node: `uv run pytest packages/debate_api/tests -k "cold or first_search"` | NOT RUN | Nothing built yet; today it selects 4 unrelated tests (Q5) |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None of these runs before the PM's ruling. They hold no `#` comments (working agreement 9).

**Round 1, on today's image** (Q1 (A) or (C)). Start it only when nobody has used dev for at least an
hour.

**Block 1: note the start** (local, about a second). Success: a `start` line.

```bash
cd "${HOME}"; date -u +%s > "${HOME}/t32-start-seconds"; echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
```

Then, in Chrome:

1. Open `https://tub.dev.wfbdebate.com/` and sign in.
2. Open a second tab on `https://tub.dev.wfbdebate.com/search`.
3. In tab 1, search `nuclear war`.
4. Within three seconds, in tab 2, search `climate change`.
5. Wait for both result pages.

Optionally, have DevTools' Network panel open in tab 1 first, and note its search request's "Waiting
for server response" and total.

**Block 2: read the round's lines** (read-only, `debate-admin`, a few seconds). Success: lines from
two log streams, with at least two `REPORT` lines and two `search index ... loaded in` lines. Paste
them back. They hold request ids, times, bytes and an index id, and no card, school or team. If there
is no `loaded in` line, the round was warm: wait another hour and repeat both blocks.

```bash
cd "${HOME}"; S="$(cat "${HOME}/t32-start-seconds")"; aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app --start-time "$((S * 1000))" --query 'events[].[logStreamName, timestamp, message]' --output text
```

**Round 2, after this branch merges and dev is deployed** (Q1 (B) or (C)): the runbook's Step 8
deploy, then blocks 1 and 2 again with the JSON saved and read by `scripts/first_search_wait.py`. I
will write those exact blocks once the script exists.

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
