# Session report: v1-e07-t36-a-crs-search-returns-its-reports

| | |
|---|---|
| Task | `v1-e07-t36-a-crs-search-returns-its-reports` — A CRS search returns its reports: the live detail is read, and a slow update does not empty the answer |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t36-a-crs-search-returns-its-reports.yaml`](../../plan_specs/v1/e07-discovery-adapters/t36-a-crs-search-returns-its-reports.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t36-a-crs-search-returns-its-reports` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A CRS search now reads the live detail answer (`currentVersion`, then `version`), so its hits are no
longer thrown away as "unreadable response". An update that is slow or fails no longer empties the
answer: the search uses the catalog on disk, is partial, and says why, the date the catalog is updated
through and the command that catches it up.

The operator's first live search still returned nothing, because Congress.gov takes over 10 seconds the
first time it is asked for a report. So, by the PM's second set of rulings, **`debate-research crs refresh
--details "<words>"`** reads the reports for chosen words ahead of a search and keeps them, and a search
that leaves reports out says how many and prints that command with its own words.

**This reverses a decision accepted in `v1-e07-t12`**, "a failed update fails CRS for that search", on the
PM's rulings of 2026-12-22. The module's docstring says so too.

All five criteria pass. `ac4`, the operator's, passed on 2026-12-22 by the new route: 19 reports on "missile
defense", none held before, were read ahead in 22.5 s, and the search returned 8 with working PDF links.
`crs` is still enabled in no profile (`v1-e07-t34`).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-crs-search-returns-its-reports` | Done | Its criterion passes. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a detail in the live shape gives its result with its PDF, one with `version` still does, and a cached detail is judged as this report says | PASS | `test_crs_search_over_a_live_shaped_detail_returns_the_report_with_its_pdf`; `test_crs_detail_version_is_current_version_then_version` (12 cases: numbers, strings of digits, both, neither); `test_crs_detail_is_asked_once_per_list_version_whatever_number_it_carries` for a lower, equal and higher number. Shown failing first. |
| ac2: the ruled behaviour for an update that fails or times out, within the time limit, the catalog's date unmoved | PASS | On virtual time and through the wrapper's own 10 s timeout, an 11.19 s update is given up at 4 s and both queries answer; with slow details too, the answer comes at 9 s; at a timeout of 20 s the limits are 8 s and 18 s. Fallbacks, refusals, the `429`, a second page that fails, and `catalog.json` byte for byte unchanged each have a test. Shown failing first. |
| ac3: the README and two docstrings give 58 pages and 14,329 reports, with the date, and say what a search does when the update cannot be read | PASS | `packages/debate_cli/README.md`, `debate_cli/commands/crs.py` and `crs_reports.py`. |
| ac4: words nobody has searched, read with the new command, then searched | PASS | The operator's run of 2026-12-22, "missile defense": 19 reports matched, 0 held, 19 read, 0 failed, in 22.5 s. The search then returned 8 results, each a congress.gov PDF address, and left no report out. It was `partial` only because the updates got no answer in 4 s. The operator opened three of the links (IF13299, RL33745, IN12668) in a browser, and each is a PDF. |
| ac5: `crs refresh --details` does what the spec's part (4) says, and a search that leaves reports out prints it | PASS | Eight tests: a search's matches, held or not; how many before anything is asked; each saved by the time it is reported; a failure passed over, its held detail kept and picked up by the next run; 200 read and 201 refused with nothing asked; 17-second answers waited for, five at a time; a `429` stops the asking; the search's own words in the printed command, quoted phrases included; and, through the CLI, the command and then a search that needs no detail call. Shown failing first. |
| Node: CRS tests pass | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests packages/debate_cli/tests -k crs -q -n 2` → `151 passed in 42.57s`. |

**Failing first.** The first build's tests against the source before this task: `37 failed, 105 passed`. The 105
include guards that hold either way: `crs refresh` keeping its own limit, and the refused key, other `4xx`
and redirect still failing. Each of those guards was then shown failing by a mutant.

For `--details`, the new and changed tests against
the first build: `13 failed, 137 passed`.

**Planted mutants.** 8 of 8 caught for `--details`: the limit off by one, held details skipped, a detail kept
only in memory, asking on after a `429`, a search's short wait, words quoted blindly, the left-out count not
said, and failures ending with exit 0. One of them first hung a test instead of failing it, so that test and
the rate-limit one now run on virtual time. For the first build, 20 of 20 caught, among them: the detail judged by its own number, the higher number
stored, fixed 4 and 9 seconds, no update limit, details asked after a `429`, a refusal falling back, a page
saved before the update ends, a given-up request left running, a request cancelled while another query waits
for it, the refresh given a search's limit, and the note repeated in the footer.

**What was run before this report**, under the PM's replacement test rule of 2026-12-22 (the changed code's
test files, the slow tests among them, and the lint, type and spec checks):

| Command | Result |
|---|---|
| pytest on nine files: `test_crs_reports.py`, `test_crs_command.py`, `test_search_presenter.py`, `test_search_presenter_not_configured.py`, `test_search_presenter_standing_feed.py`, the two `test_presenters_*` files, `test_daily_command.py`, `test_search_command.py` | `392 passed in 48.02s` |
| The slow tests among those files | There are none. |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | Clean: 2,502 files formatted; pyright 0 errors; 24 import contracts kept, 0 broken |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions` | All OK, exit 0 |

**One failure seen and not identified.** During the first build, before that rule arrived, one run of the whole affected set was
going (`hard_stop.py 600 affected_tests.py --run --slow`, 151 files, without `--details`, which came later). It was stopped at its 600-second limit,
at about 96% of its fast tests, with the machine at a load average of 50 to 78 and another session running its
own affected set. It showed **one failed test**, at about 65%. pytest prints names only at the end, so the
test is not known, nor whether this change, the load or something else caused it. The files above pass, and
so they did then. It was not run again, as the PM asked.

**Left to the pull request's CI**, which must be green before the merge:

* the whole affected set of the finished branch, including the last 4% or so that never ran and the unidentified failure;
* every slow test the affected set reaches, none of which ran here;
* `tests/smoke/test_search_smoke.py`, which was not run on its own here.

## Files changed

* **`debate_core.integrations`**, `discovery/crs_reports.py`: reading the detail's number, the version a
  cached detail is judged by, the update's and the answer's shares of the timeout, the fallback and its note,
  the refresh's `read_details`, and what an answer that left reports out says.
* **`debate_cli`**, `presenters/search_presenter.py`: a problem several partial answers share is said once.
  `commands/crs.py`: `--details`, its progress lines, counts and exit code; the docstring and `README.md`: the
  measured figures, what a failed update does, and that a search can show an older version.
* **`debate_core.application`**, `crs_catalog.py`: the port's `read_details`, its progress and summary, the limit
  of 200 and its error.
* **The task's spec**: the PM's rulings, part (4), `ac4` as held open, and `ac5`.
* **`packages/debate_core/tests`**: `test_crs_reports.py`, the new fixture `detail_R48999_live_shape.body.json`
  (invented values under the live answer's keys) and the fixtures' README.
* **`packages/debate_cli/tests`**: `test_crs_command.py`.

## Deviations from the spec

* **Four contract checks are CRS's own for the empty recording.** The PM approved changing `v1-e07-t12`'s 429
  and unreadable-update tests. Ruling 3 also reached the shared discovery contract kit: it has a provider
  raise when its only request fails, "since nothing was answered", and CRS now answers from its catalog.
  The kit is in `debate_core.testing`, outside this task's packages, so it is unchanged.
  `TestCrsProviderOnAnEmptyResult` replaces its four failure checks (429, 503, transport failure,
  unreadable body) with: the answer is empty and partial, says the updates could not be read, and the
  request was sent once. `TestCrsProvider` runs the kit as it is, with one more cached detail (IF12000) in
  its store, because the catalog on disk matches a report the recording has no answer for.
* **The shared search presenter changed**, to say the note once per search. Every partial answer must carry
  its reason (the contract kit checks it), so each query's stored answer and `provider_calls` keep the note,
  and the footer, the JSON's `reasons` and the partial message say it once. Before, a query that added a
  problem of its own repeated it. The rule applies to every provider's partial answers, not to failed calls.
* **The spec was amended on the PM's rulings of 2026-12-22**, as asked: part (4) and `ac5` for `--details`, `ac4`
  held open for words nobody has searched, the test rule, and `debate_core.application.crs_catalog` among the
  packages, because the command reads the refresh through that port.
* **One more `v1-e07-t12` test changed its expected text**, for the ruled count and command at the end of an
  answer that left a report out (`test_crs_detail_that_fails_leaves_its_hit_out_and_the_answer_partial`).
* **The affected set was not run to the end**, though the spec asks for it: the PM replaced that rule during the
  session (2026-12-22). What ran and what is left to CI are under Acceptance criteria.
* **No smoke check was added.** The changed behaviour needs an answer from the API, which the smoke suite's
  network guard refuses, and `tests/smoke` is not in the task's packages. The CLI test runs the search
  through the real composition root with a fake transport.

## Decisions and assumptions

**The PM's rulings of 2026-12-22 (all A), as built**

| Question | Built |
|---|---|
| How long the update may take | `UPDATE_SHARE` = 40% of `providers.timeout_seconds` for the whole update, every page: 4 s of 10. A search's only; `crs refresh` keeps its own limits (a 29-second page succeeds in a test). |
| Slow details | A query answers by `ANSWER_SHARE` = 90%: 9 s of 10. A detail not back by then is left out and named. The ones already read are kept and cached. |
| What falls back | A timeout, a connection failure, `408`, `5xx`, `429`, and an answer that cannot be read. A refused key (`401`, `403`), any other `4xx` and a redirect still fail every query, as does a missing or unreadable catalog. |
| A `429` on the update | No detail is asked. Hits whose details are cached are returned; the others are left out and named. |
| Pages read before the update failed | Discarded. The search reads the catalog as it is on disk; `catalog.json` is not written and `updated_through` does not move, so the next search asks for the same updates. |
| A cached detail's version | Judged by the list's version it was asked for (below). |

**When the two numbers differ for one product.** Each cached detail is stored with the list's version it was
asked for (`listed_version` in `details.json`), and both comparisons use that: the topics match and the
decision to ask again. The detail's own number is kept for information only.

| Detail's number against the list's | Before | Now |
|---|---|---|
| Lower | Asked again on every search; its topics never matched | One request per list version; its topics match |
| Equal | One request; its topics matched | The same |
| Higher | One request; its topics never matched | One request per list version; its topics match |

The cost: if the API's detail lags behind its list, the older text and PDF are kept until the list's version
moves again. A cached detail with no `listed_version` is judged by its own number, as before; the
operator's machine had no `details.json` on 2026-12-22.

**`crs refresh --details`, as built**

* It catches the catalog up first, so it needs the update to be read; if that fails, the command fails as
  `crs refresh` does and reads no detail.
* It matches as a search with no dates does. A search with `--since` finds some of the same reports.
* Reports not yet held are read first, then the held ones again.
* It stops asking after a `429`, as a search does, and counts the rest as failed.
* It exits 3, "try again later", while any report failed, with the counts; 0 otherwise, no match included.
* An expanded search asks several queries, each with words of its own, so the footer can print one command per
  query that left reports out.

**The rest**

* **The note** reads: "crs: the updates could not be read (no answer in 4 s); searched the catalog as updated
  through 2026-12-22 02:27 UTC; run `debate-research crs refresh` to catch it up".
* **A request given up on is cancelled**, unless another query of the search is still waiting for it, and a
  later query may ask again. A detail is written in one step (a temporary file renamed into place, with
  nothing awaited), so a cancelled request leaves nothing half-written.
* **The failed update is not retried by the same provider**, so for the rest of that command. After a `429`
  the provider sends nothing more either, which is how its `Retry-After` is kept: the answer is partial, not
  a failure, so the wrapper's rate-limit hold is not set.
* **A string of digits is read as a version in the list too**: both answers share one reader.
* **A detail with neither number is still "unreadable response"**, so another change of shape shows.
* **Past session reports keep the old figures** (95 pages, 23,000 reports), as the spec asks.

## Operator follow-ups

**The two live searches of 2026-12-22, before `--details` existed.** The first returned 0 results. The update and all three details were too slow. A
check over real local connections (a server holding the update for 20 s and answering details in 0.3 s) gave
up on the update at 4 s and had every detail by 4.4 s, so giving up on the update does not hold up the
details. The operator then timed four addresses twice each, all `200`, connecting in 0.05 to 0.19 s:

| Address | First | Second |
|---|---|---|
| The update since 2026-12-22 02:27 UTC | 17.69 s | 0.35 s |
| `crsreport/IF10237`, never asked before | 10.65 s | 0.26 s |
| `crsreport/IF11150`, asked and given up on by the search | 0.26 s | 0.26 s |
| `crsreport/IN12669`, asked and given up on by the search | 0.23 s | 0.25 s |

So the API is slow the first time it is asked for an address and fast soon after, and it seems to finish a
request the search has given up on. How long it stays fast is not known. A report's first detail does not
fit in a search's limits, which is why the PM ruled for `--details`.

**The second search, after those timings: `ok`, 3 results**, each with its congress.gov PDF. The list's
version and the detail's `currentVersion` differ for two of the three, the detail's being higher each time:

| Report | List's version | Detail's `currentVersion` | PDF |
|---|---|---|---|
| IF11150 | 14 | 15 | `IF11150.15.pdf` |
| IF11294 | 8 | 8 | `IF11294.8.pdf` |
| IN12669 | 1 | 5 | `IN12669.5.pdf` |

Over the 22 reports held after the `ac4` run, 14 numbers are equal, 8 are higher in the detail and none is lower.

So the two numbers cannot be compared with each other, which is why a detail is judged by the list's alone. It
also shows that a report can gain versions the list's number does not show. If the list's number then stays
where it is, the cached detail and its PDF link stay at the older version.

**`ac4`, run on 2026-12-22 with the blocks below.** The first: `19 reports match "missile defense", 0 already
held`, then `19 read, 0 already held, 0 failed`, 22.5 s in all, with 27 catalog entries changed. The second:
8 results, all congress.gov PDF addresses (IF13299, IN12668, RL33745, IF11623, IF10541, IF12297, IF11681,
IN12174), `partial` with "the updates could not be read (no answer in 4 s)" as its only reason. The
operator then opened three of the links in a browser (IF13299, RL33745, IN12668), and each is a PDF.

The blocks, as run from this worktree. The words are "missile defense": on 2026-12-22 the catalog had 19
such reports, 8 of them since 2023, and none has been read. The key is read from `~/.debate-research/dev.env`
and is not printed.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e07-t36-a-crs-search-returns-its-reports
```

First read the reports. Expect one to two minutes:

```bash
KEY="$(sed -n 's/^DEBATE_PROVIDERS__API_DATA_GOV_KEY=//p' "${HOME}/.debate-research/dev.env")"; time env DEBATE_ENV=dev DEBATE_PROVIDERS__API_DATA_GOV_KEY="${KEY}" uv run debate-research crs refresh --details "missile defense"
```

Success: it says about 19 reports match and 0 are already held, counts up to that number, and ends with
"19 read, 0 already held, 0 failed". If any failed, run the same line again. If it stops before saying how many
match, the update itself was too slow: run it again too.

Then search for the same words, a few seconds:

```bash
KEY="$(sed -n 's/^DEBATE_PROVIDERS__API_DATA_GOV_KEY=//p' "${HOME}/.debate-research/dev.env")"; env DEBATE_ENV=dev DEBATE_PROVIDERS__API_DATA_GOV_KEY="${KEY}" DEBATE_PROVIDERS__ENABLED='["crs"]' uv run debate-research search "missile defense" --topic ld-2027-jan-feb-military-ai --since 2023-01-01 --format json | jq '(.data // .error.details) | {providers: [.providers[] | {provider, outcome, reasons}], results: ((.results // []) | length), not_a_congress_pdf: [(.results // [])[] | select((.url // "") | test("^https://www[.]congress[.]gov/.*[.]pdf$"; "i") | not) | .url], all: [(.results // [])[] | {title, url}]}'
```

Success:

* `results` is about 8, and above 0;
* `not_a_congress_pdf` is `[]`;
* no reason says a report was left out;
* two or three of the links open as PDFs in a browser.

`outcome` may be `partial` with "the updates could not be read (no answer in 4 s)". That is expected right after a
refresh that moved the catalog's date (see Follow-up work), and `ac4` still passes.

## Follow-up work

* **The discovery contract kit** (E07): it could let a provider declare that it answers from data it holds, so
  that CRS's binding need not replace four checks. Worth doing if a second provider does the same.
* **The first search after a refresh often says its updates could not be read** (E07). A refresh that finds
  something moves the catalog's date, so the next search asks for an address the API has not seen, which is slow.
  The search still answers, 4 seconds later and marked partial. A search could skip the update when the catalog
  was caught up in the last hour or so. That is a change to when a search is partial, so it is the PM's to rule.
* **`v1-e07-t34`** (enable `crs` in dev) no longer waits for `ac4`, only for this task's merge.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-22

**Notes:** Reviewed from the report. All five criteria pass, ac4 by the operator's run of 2026-12-22 (19 reports on "missile defense" read ahead, then 8 results with congress.gov PDF links), so this task closes complete.

* **Both sets of rulings are built as given.** The reversal of `v1-e07-t12`'s "a failed update fails CRS for that search" is confirmed.
* **The deviations are accepted:** CRS's own four contract checks on an empty recording, the shared presenter saying a repeated reason once, `crs_catalog` among the packages, and no smoke check.
* **The full test set is left to CI by the PM's rule of 2026-12-22.** The pull request's `ci` must be green before the merge. The one failed test in the stopped run is unidentified, so a red `ci` is read for it first.
* **Follow-ups for the PM to file:** a search that skips the update when the catalog was caught up within about the last hour (E07, P3). The contract kit change waits until a second provider needs it.
* `v1-e07-t34` waits only for this merge.
