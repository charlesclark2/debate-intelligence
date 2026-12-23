# Session report: v1-e07-t36-a-crs-search-returns-its-reports

| | |
|---|---|
| Task | `v1-e07-t36-a-crs-search-returns-its-reports` — A CRS search returns its reports: the live detail is read, and a slow update does not empty the answer |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t36-a-crs-search-returns-its-reports.yaml`](../../plan_specs/v1/e07-discovery-adapters/t36-a-crs-search-returns-its-reports.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t36-a-crs-search-returns-its-reports` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A CRS search now reads the live detail answer (`currentVersion`, then `version`), so its hits are no
longer thrown away as "unreadable response". An update that is slow or fails no longer empties the
answer: the search uses the catalog on disk, is partial, and says why, the date the catalog is updated
through and the command that catches it up.

**This reverses a decision accepted in `v1-e07-t12`**, "a failed update fails CRS for that search", on the
PM's rulings of 2026-12-22. The module's docstring says so too.

`ac1` to `ac3` pass. **`ac4`, the operator's live search, gave 0 results on its first run and 3 on its second**: the
API is slow the first time it is asked for an address, and no detail answered in time. What to do about a first
search is with the PM, so the Goal stays `InProgress`.
The block is under Operator follow-ups, ready to run from this worktree. It also prints the list's version
beside the detail's `currentVersion` for each hit, which nobody has seen side by side yet. `crs` is still
enabled in no profile (`v1-e07-t34`).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-crs-search-returns-its-reports` | Built; its criterion passes | The Goal's `ac4` (operator) is open. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a detail in the live shape gives its result with its PDF, one with `version` still does, and a cached detail is judged as this report says | PASS | `test_crs_search_over_a_live_shaped_detail_returns_the_report_with_its_pdf`; `test_crs_detail_version_is_current_version_then_version` (12 cases: numbers, strings of digits, both, neither); `test_crs_detail_is_asked_once_per_list_version_whatever_number_it_carries` for a lower, equal and higher number. Shown failing first. |
| ac2: the ruled behaviour for an update that fails or times out, within the time limit, the catalog's date unmoved | PASS | On virtual time and through the wrapper's own 10 s timeout, an 11.19 s update is given up at 4 s and both queries answer; with slow details too, the answer comes at 9 s; at a timeout of 20 s the limits are 8 s and 18 s. Fallbacks, refusals, the `429`, a second page that fails, and `catalog.json` byte for byte unchanged each have a test. Shown failing first. |
| ac3: the README and two docstrings give 58 pages and 14,329 reports, with the date, and say what a search does when the update cannot be read | PASS | `packages/debate_cli/README.md`, `debate_cli/commands/crs.py` and `crs_reports.py`. |
| ac4: the operator's live search | **Met as written on the second run; the PM's to judge** | Second run, 2026-12-22: `ok`, 3 results, each a congress.gov PDF, no "unreadable response". The API had by then been asked for those reports. First run, the same evening: 0 results, partial. The update got no answer in 4 s, so the catalog on disk was searched and matched three reports (IN12669, IF11150, IF11294). None of their details answered before the query's 9 s, about 5 s after they were asked. No reason said "unreadable response". See Operator follow-ups. |
| Node: CRS tests pass | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests packages/debate_cli/tests -k crs -q -n 4` → `143 passed in 31.89s`. |

**Failing first.** The final tests against the source before this task: `37 failed, 105 passed`. The 105
include guards that hold either way: `crs refresh` keeping its own limit, and the refused key, other `4xx`
and redirect still failing. Each of those guards was then shown failing by a mutant.

**Planted mutants.** 20 of 20 caught, among them: the detail judged by its own number, the higher number
stored, fixed 4 and 9 seconds, no update limit, details asked after a `429`, a refusal falling back, a page
saved before the update ends, a given-up request left running, a request cancelled while another query waits
for it, the refresh given a search's limit, and the note repeated in the footer.

**What was run before this report**, under the PM's replacement test rule of 2026-12-22 (the changed code's
test files, the slow tests among them, and the lint, type and spec checks):

| Command | Result |
|---|---|
| pytest on nine files: `test_crs_reports.py`, `test_crs_command.py`, `test_search_presenter.py`, `test_search_presenter_not_configured.py`, `test_search_presenter_standing_feed.py`, the two `test_presenters_*` files, `test_daily_command.py`, `test_search_command.py` | `384 passed in 30.69s` |
| The slow tests among those files | There are none. |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | Clean: 2,502 files formatted; pyright 0 errors; 24 import contracts kept, 0 broken |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions` | All OK, exit 0 |

**One failure seen and not identified.** Before that rule arrived, one run of the whole affected set was
going (`hard_stop.py 600 affected_tests.py --run --slow`, 151 files). It was stopped at its 600-second limit,
at about 96% of its fast tests, with the machine at a load average of 50 to 78 and another session running its
own affected set. It showed **one failed test**, at about 65%. pytest prints names only at the end, so the
test is not known, nor whether this change, the load or something else caused it. The nine files above pass.
It was not run again, as the PM asked.

**Left to the pull request's CI**, which must be green before the merge:

* the rest of the affected set, including the last 4% or so that never ran and the unidentified failure;
* every slow test the affected set reaches, none of which ran here;
* `tests/smoke/test_search_smoke.py`, which was not run on its own here.

## Files changed

* **`debate_core.integrations`**, `discovery/crs_reports.py`: reading the detail's number, the version a
  cached detail is judged by, the update's and the answer's shares of the timeout, the fallback and its note.
* **`debate_cli`**, `presenters/search_presenter.py`: a problem several partial answers share is said once.
  `commands/crs.py` (docstring) and `README.md`: the measured figures, and what a failed update does.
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

**First run of the live search, 2026-12-22: 0 results.** The update and all three details were too slow. A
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
fit in a search's limits, so what to do about it is a question for the PM.

**Second run, 2026-12-22, after those timings: `ok`, 3 results**, each with its congress.gov PDF. The list's
version and the detail's `currentVersion` differ for two of the three, the detail's being higher each time:

| Report | List's version | Detail's `currentVersion` | PDF |
|---|---|---|---|
| IF11150 | 14 | 15 | `IF11150.15.pdf` |
| IF11294 | 8 | 8 | `IF11294.8.pdf` |
| IN12669 | 1 | 5 | `IN12669.5.pdf` |

So the two numbers cannot be compared with each other, which is why a detail is judged by the list's alone. It
also shows that a report can gain versions the list's number does not show. If the list's number then stays
where it is, the cached detail and its PDF link stay at the older version.

**The live search (`ac4`).** From this worktree. It makes no model call and takes
a few seconds. The key is read from `~/.debate-research/dev.env` and is not printed.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e07-t36-a-crs-search-returns-its-reports
```

```bash
KEY="$(sed -n 's/^DEBATE_PROVIDERS__API_DATA_GOV_KEY=//p' "${HOME}/.debate-research/dev.env")"; env DEBATE_ENV=dev DEBATE_PROVIDERS__API_DATA_GOV_KEY="${KEY}" DEBATE_PROVIDERS__ENABLED='["crs"]' uv run debate-research search "autonomous weapon" --topic ld-2027-jan-feb-military-ai --since 2023-01-01 --format json | jq '(.data // .error.details) | {providers: [.providers[] | {provider, outcome, reasons}], results: ((.results // []) | length), not_a_congress_pdf: [(.results // [])[] | select((.url // "") | test("^https://www[.]congress[.]gov/.*[.]pdf$"; "i") | not) | .url], first: [(.results // [])[:5][] | {title, url}]}'
```

Success:

* `results` is above 0;
* `not_a_congress_pdf` is `[]`;
* no reason says "unreadable response".

`outcome` is normally `ok`. If the API is slow it is `partial`, with a reason beginning "the updates could not
be read". That is this task's fallback working, and `ac4` is still met if the three points above hold.

**The two version numbers, for each hit.** Run it straight after the search. It reads two files on this
machine and asks nothing:

```bash
C="${HOME}/.debate-research/dev/crs"; jq -n --slurpfile catalog "${C}/catalog.json" --slurpfile details "${C}/details.json" '($catalog[0].reports | map({(.id): .version}) | add) as $listed | [$details[0].details[] | {id, list_version: $listed[.id], detail_current_version: .version}] | {hits: length, differ: (map(select(.list_version != .detail_current_version)) | length), versions: .}'
```

`differ` is 0 if the list's `version` and the detail's `currentVersion` agree for every hit. Any other number
is not a failure: it says the numbers do differ, which the search now allows for. Please paste both outputs.

## Follow-up work

* **The discovery contract kit** (E07): it could let a provider declare that it answers from data it holds, so
  that CRS's binding need not replace four checks. Worth doing if a second provider does the same.
* **`v1-e07-t34`** (enable `crs` in dev) waits for `ac4`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
