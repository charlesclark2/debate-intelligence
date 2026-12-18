# Session report: v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin

| | |
|---|---|
| Task | `v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin` — Semantic Scholar's bulk search is weighed against relevance search, and its pace keeps a margin under one a second |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin.yaml`](../../plan_specs/v1/e07-discovery-adapters/t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin` |
| Session status | COMPLETE |

## Summary

**COMPLETE. The Goal is `Succeeded`.** ac1 is ruled on Semantic Scholar's documentation, read
2026-12-02, under the PM's ruling of 2026-12-03 (Q2). The keyed comparison
(`scripts/compare_semantic_scholar_searches.py`) was refused at its first request with HTTP 429 twice:
on 2026-12-03 at `e56037f`, and again after the PM's corrected Q1 at `ef04a1e`. Either branch of
Q1 then puts ac1 on the documentation. What was built, as ruled:
1. **Relevance search stays.** The adapter's docstring says why, from the documentation.
2. **The pace is `Pace(1, 1.1 s)`**, one at a time, for `KEYED_PACE` and `KEYLESS_PACE`. It composes
   with v1-e07-t22's backoff and hold unchanged.
3. **The footer reads `not asked: the pace is 1 query every 1.1 seconds`**, through the existing phrase
   function. `provider-credentials.md` and the CLI README's search section say so (Deviation 1).

The tests were written by hand on virtual time and shown failing first: 9 red at the adapter, all
green after. Four planted mutants are caught: a pace faster than one a second, a keyless pace left at
1.0 s, bulk search's URL, and bulk search's sort.

**Look first at:**
* **Deviation 2.** `doctor --providers`'s row now reads "asked at one request every 1.1 seconds". It
  lives in `application/provider_credentials.py`, outside the task's packages. The guide quotes it, so
  leaving it would have left the guide quoting a stale rate.
* **The corrected cost of the margin.** At the default 10 s timeout it costs an expanded search no
  query, not "at most one" as first estimated (the margin section below).
* **The PM's keyed HTTPS search** of the second attempt was not pasted into this session, so its output
  is the PM's to record (Operator follow-ups).

The affected set (144 files) ran past two minutes and is left to the pull request's `ci`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `semantic-scholar-bulk-search-weighed-and` (Bulk and margin) | Done | Comparison script `7fbe22f`. Red `6ac4a3c`, pace `cfbbea7`, doctor red `6422437`, doctor, guide and README `4451f24`. `-k semantic`: `205 passed`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with the operator's measured comparison, is ruled on by the PM before any code | PASS (the PM's ruling of 2026-12-03, Q2: on the documentation) | The documentation was read 2026-12-02 (below). The proposal went to the PM as a relay block before any adapter code. The comparison was refused at its first request on both attempts (Operator follow-ups), so under Q2 ac1 is ruled on the documentation, with the ruling's three points. No adapter code changed before the ruling: the first code commit after it is `6ac4a3c`. |
| ac2: what the ruling asks for holds, by tests on virtual time and recorded-shape fixtures shown failing first | PASS | Red, green and the mutants below. Ruling point 1 is held by the recorded-fixture URL and the request-parameter test, which the bulk mutants break. |
| Node: `uv run pytest packages/debate_core/tests/integrations/discovery -k semantic` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests/integrations/discovery -k semantic -p no:cacheprovider -q` → `205 passed in 2.53s`. `--frozen` only keeps uv from touching the lock file. |

### ac2: red, then green

**The tests**, in `packages/debate_core/tests/integrations/discovery/test_semantic_scholar.py`. Every
expected value was written by hand:
* `test_the_pace_with_a_key_and_without_one_keeps_a_margin_under_the_published_one_a_second` checks
  three things. `KEYED_PACE` and `KEYLESS_PACE` are `Pace(1, 1.1 s, concurrency=1)`. The adapter keeps
  that pace with a key and without. Each spacing is over a second, which is the spec's forbidden pace
  as a test.
* `test_queries_with_a_key_or_without_are_sent_1_1_seconds_apart_and_one_at_a_time`: four quick
  queries go at 0, 1.1, 2.2 and 3.3 s; slow ones stay one at a time, at 0, 1.5, 3 and 4.5 s.
* `test_eleven_quick_queries_send_nine_1_1_seconds_apart_and_answer_two_not_asked` (new). With
  answers of 0.2 s, nine queries go at 0 to 8.8 s, 1.1 s apart. The tenth and eleventh come back
  `not asked: the pace is 1 query every 1.1 seconds` at 9 s, the timeout less the 1 s reserve.
* The footer's wording, `NOT_ASKED_WITH_A_KEY` and `NOT_ASKED_WITHOUT_A_KEY`, through the existing
  eleven-query fan-out test.
* v1-e07-t22's three tests on the night's case, with their times moved to the new spacing:
  * every answer a 429: the seven queued queries are refused at 1.1 s;
  * every answer a 503: requests at 0, 1.1 and 2.2 s, the breaker open at 2.45 s, the rest refused at
    3.3 s;
  * `Retry-After: 30`: the queue is refused at 1.1 s.

  The hold's own times (2.75 s, 3 s, 8 s) are unchanged: the margin moves the turns, not the backoff.

**Red**, against the unchanged adapter (`6ac4a3c`):

```text
.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/discovery/test_semantic_scholar.py -n 0 -q --tb=line -p no:cacheprovider
9 failed, 196 passed in 1.12s
```

Every failure was at an assertion:
* the pace (`Pace(...interval_seconds=1.0...) == Pace(...1.1...)`);
* the send times (`[... 3.0] == [... 3.3]`, `[0.0, 1.0, 2.0] == [0.0, 1.1, 2.2]`);
* the refusal times (`('ProviderRateLimited', 1.0) != ('ProviderRateLimited', 1.1)`);
* the footer's wording (the eleven-query test).

**Green**, after `cfbbea7`:
* the same command → `205 passed in 0.35s`;
* the whole discovery directory, `-n 0` → `1200 passed in 10.36s`;
* `packages/debate_cli/tests/test_search_command.py`, `tests/smoke/test_search_smoke.py`,
  `packages/debate_core/tests/application/test_not_configured_is_not_partial.py` and
  `packages/debate_core/tests/integrations/discovery/test_registry.py`, `-n 6` → `182 passed in 11.75s`.

**`doctor --providers`'s row (Deviation 2).** Red: the two pins in
`packages/debate_cli/tests/commands/test_doctor_providers.py` now expect `asked at one request every 1.1
seconds`. Against the unchanged row they gave `2 failed, 16 passed`, both at assertions (`6422437`). Green,
after `4451f24`: `test_doctor_providers.py`, `test_doctor.py` and `test_settings_user_credentials.py`
gave `102 passed in 6.40s`.

**Planted mutants**, each in `semantic_scholar.py` at `cfbbea7`, run against
`test_semantic_scholar.py`. Bytecode was removed before each run (`PYTHONDONTWRITEBYTECODE=1`, and
`__pycache__` deleted). Each was restored with `git checkout HEAD --` and the tree checked clean. These
tests hold no property tests, so no Hypothesis database was involved.

| Mutant | Result |
|---|---|
| `KEYED_PACE` at 0.9 s, faster than one a second | caught: 4 failed, 201 passed |
| `KEYLESS_PACE` left at 1.0 s | caught: 6 failed, 199 passed |
| `PAPER_SEARCH_URL` set to `/paper/search/bulk` | caught: 35 failed, 170 passed |
| `sort=citationCount:desc` added to the parameters | caught: 47 failed, 158 passed |

The red run is the mutant "both paces left at 1.0 s".

### Checks before the report

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py` | 144 of 791 test files (18.2%) from 10 changed files |
| `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run --slow` | **stopped at its 115-second limit at 57%**, no failure printed before the stop, no pytest process left (load about 13). Over two minutes, so it is left to the pull request's `ci` (agreement 10). |
| Within two minutes instead: `tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`, `packages/debate_cli/tests/commands`, `tests/smoke/test_cli_smoke.py`, `-m "not slow and not live" -n 6` | `973 passed in 91.08s` |
| The changed test files with `-m slow` | `223 deselected`: they hold no slow tests |
| `uv run --frozen ruff format --check .` | `2187 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen pyright` (the whole project) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/check_thin_handlers.py` | `OK: 74 CLI command and API route handlers within 25 statements` |
| `uv run scripts/validate_specs.py` | `OK: 692 files, 41 epics, 629 tasks, 22 releases` |
| `uv run scripts/docs_index.py --check-descriptions` | `All 73 indexed documents under docs/ have a description` |
| `uv run scripts/check_links.py` | `OK: 4037 relative links and anchors in 692 Markdown files` |
| `uv run scripts/check_command_blocks.py --base origin/dev` | `OK: no # comments in 748 shell code blocks in 267 Markdown files` |
| The spec against `origin/dev` | the same but for the phase this session set: no PM amendment while it ran |

## Semantic Scholar's documentation, read 2026-12-02

Read by this session through a web fetcher. These were documentation pages only, and no search
endpoint was asked. Quotes are verbatim. The fetcher returned the first ~40,000 characters of each page
verbatim and summarised the rest; the items marked *summary* below come from those summaries.

**The OpenAPI description, `https://api.semanticscholar.org/graph/v1/swagger.json`** (`info.title`
"Academic Graph API", `info.version` "1.0"):

* *Keys:* "If you are using an API key, it must be set in the header <code>x-api-key</code>
  (case-sensitive)." No rate limit is stated anywhere in the document.
* *`GET /paper/search`, "Paper relevance search":*
  * "Can only return up to 1,000 relevance-ranked results. For larger queries, see "/search/bulk" or
    the Datasets API." "Can only return up to 10 MB of data at a time."
  * `query`: "A plain-text search query string." "No special query syntax is supported." "Hyphenated
    query terms yield no matches (replace it with space to find matches)".
  * Pagination is by `offset` (default 0) and `limit` (default 100, "Must be <= 100"). There is no
    `sort` or `token`.
  * The response's `next` is "Starting position of the next batch. Absent if no more data exists"
    (*summary*).
* *`GET /paper/search/bulk`, "Paper bulk search":*
  * "Behaves similarly to <code>/paper/search</code>, but is intended for bulk retrieval of basic
    paper data without search relevance". "Up to 1,000 papers will be returned in each call." "If
    there are more matching papers, a continuation "token" will be present." "Nested paper data, such
    as citations, references, etc, is not available via this method." "Up to 10,000,000 papers can
    be fetched via this method."
  * `query`: "Text query that will be matched against the paper's title and abstract. All terms are
    stemmed in English." "By default all terms in the query must be present in the paper." Its
    syntax: `+` (AND), `|` (OR), `-` (negates a term), quotes (phrase), `*` (prefix), parentheses,
    and `~N` (edit distance after a word, terms apart after a phrase). A hyphen is therefore an
    operator here: the adapter's hyphen-to-space rule (`searchable_query`) matters as much on bulk.
    The description calls the query optional, while the parameter is marked required.
  * `sort`: one of `paperId`, `publicationDate` or `citationCount`, written as `field:order`. "The
    default field is paperId and the default order is asc." "Ties are broken by paperId." Records
    without the sort field come last (*summary*). There is no relevance sort.
  * `token`: "This string token is provided when the original query returns, and is used to fetch
    the next batch of papers. Each call will return a new token." There is no `limit` and no
    `offset`. In the response, the token is "Present only when more results can be fetched"
    (*summary*).
  * The filters (`publicationDateOrYear`, `year`, `publicationTypes`, `openAccessPdf`,
    `minCitationCount`, `venue`, `fieldsOfStudy`) are the same as relevance search's.

**The tutorial, `https://www.semanticscholar.org/product/api/tutorial`:**

* "Paper bulk search should be used in most cases because paper relevance search is more resource
  intensive." "The paper relevance search endpoint is able to return more detailed information about
  each paper's authors, its referenced papers, and the papers that cite it." "The paper bulk search
  supports sorting and special syntax in the query parameter."
* Pagination: the bulk search's token is "returned in the response to the original request, then
  included in subsequent requests". Its example loops while `"token"` is in the response.
* Rate: "using an individual API key automatically gives a user a 1 request per second rate across
  all endpoints." "In some cases, users may be granted a slightly higher rate following a review." "Users
  without API keys are affected by the traffic from all other unauthenticated users, who share a
  single API key." "**429, Too Many Requests.** You've hit the rate limit, slow down your requests."
* The page gives no advice on pacing, backoff or `Retry-After`, and no example sleeps or retries.

**The API page, `https://www.semanticscholar.org/product/api`, and its licence,
`https://www.semanticscholar.org/product/api/license`:**

* "The introductory rate limit for an API key is 1 RPS on all endpoints." Keyless callers are
  "rate-limited to 1000 requests per second shared among all unauthenticated users. Requests may also
  be further throttled during periods of heavy use."
* Licence §5.1, "Rate Limits": "If you exceed the Rate Limits or AI2 reasonably believes that you
  have attempted to circumvent Rate Limits …, then AI2 may temporarily suspend or permanently disable
  your use of the API."
* None of these pages names a header for the key, gives advice on 429s or retries, or recommends one
  search endpoint over the other.

**What the documentation already settles.**

* **The rate is per key and across endpoints.** Bulk and relevance search draw on the same one
  request a second, so moving to bulk search saves nothing against our own pace. The tutorial's reason
  for bulk is Semantic Scholar's cost ("more resource intensive"), not the caller's allowance.
* **Bulk search has no relevance order.** Its default order is `paperId`, an opaque id, so its
  first page of up to 1,000 is arbitrary with respect to the query. The adapter keeps the first
  `max_results` (20 by default). Bulk would only be usable with `citationCount:desc` or
  `publicationDate:desc`. Either one hands the rank stage a different set: the most-cited or the
  newest papers containing every term, not the most relevant. The comparison measures how different.
* **Bulk search matches every term** by default, in the title and abstract. A template query of five
  or six words may match far fewer papers than relevance search finds.
* **Exceeding the rate risks the key itself** (licence §5.1). That is the reason for a margin.

## The pace margin

The pacer spaces **sends** on our clock (`Pace.spacing`), one at a time. At exactly 1.0 s, two
consecutive requests can arrive at Semantic Scholar less than a second apart whenever the first one's
trip is slower than the second's: connection reuse, TLS, Wi-Fi and the server's own clock all add
jitter. On a 1 RPS key, that is a 429 caused by timing alone. A 1.1 s spacing tolerates 100 ms of
jitter between two sends.

**How it composes with v1-e07-t22.** The margin lengthens the spacing, nothing else. The 429 hold
(2 s base, doubling to a 60 s cap, jitter up to half) is still longer than one spacing, so after a 429
the next queued query is still refused at its turn. `RATE_LIMIT_HOLD_BASE_SECONDS`'s reason ("longer
than the spacing of every pace an adapter keeps") still holds at 1.1 s; its docstring now names 1.1 s
for Semantic Scholar. The breaker and the turn-time check are unchanged. The night's-case tests show it:
the refusals move from 1 s to 1.1 s, and the holds do not move.

**What it costs an expanded search: no query at the default timeout.** This corrects the table in
the first proposal, which paired spacing with reserves they never meet. Worked from `pace.py` with the
default `providers.timeout_seconds` of 10 s (neither profile sets it). Every query arrives at 0 s, and
one is sent while `k × spacing < timeout − reserve`. The reserve is the median answer time, clamped to
1–5 s, and 2 s only before the first answer.
* **Answers under 1.1 s:** the spacing sets the sends, and the reserve is its least, 1 s. Nine are sent
  at either pace: 0 to 8 s, or 0 to 8.8 s. The new eleven-query test pins the 1.1 s case.
* **Answers of 1.1 s or more:** one at a time sets the sends, whatever the spacing, so the margin
  changes nothing. The existing eleven-query test, with 1.5 s answers, sends six, as before.

A 42-query politics link search still leaves about 33 queries `not asked`, as it did.

**What the margin does not cover.** Two processes on one key (two terminals, or a search while a
digest runs) each keep their own pacer. They can together exceed one a second whatever the spacing.
That is the PM's V1.x list (Follow-up work 1).

## Files changed

* `packages/debate_core/src/debate_core/integrations/discovery/semantic_scholar.py`: `KEYED_PACE` and
  `KEYLESS_PACE` are `Pace(1, 1.1 s, concurrency=1)`, with the margin's reason. The module docstring
  says why relevance search stays, and why the pace keeps a margin.
* `packages/debate_core/src/debate_core/integrations/discovery/resilience.py`: the backoff base's
  docstring names Semantic Scholar's 1.1 s spacing. Docstring only.
* `packages/debate_core/tests/integrations/discovery/test_semantic_scholar.py`: the tests above.
* `packages/debate_core/src/debate_core/application/provider_credentials.py` and
  `packages/debate_cli/tests/commands/test_doctor_providers.py`: `doctor --providers`'s Semantic Scholar
  row (Deviation 2).
* `docs/guides/provider-credentials.md`: "What a key gives" now says one request every 1.1 seconds and
  why, quotes the new footer and doctor row, and says what a key's rate risks.
* `packages/debate_cli/README.md`: the search section's Semantic Scholar sentence (Deviation 1).
* `scripts/compare_semantic_scholar_searches.py` (new): the operator's keyed comparison, refused twice.
  It is kept, because a later measurement, if the PM wants one, runs the same code.
* The task spec's Goal phase, now `Succeeded`, and this report.

## Deviations from the spec

1. **`packages/debate_cli/README.md` is outside `constraints.packages`.** The PM's ruling of 2026-12-03
   (Q2, point 3) asked for its Semantic Scholar sentence to be updated, "as a Deviation citing this
   ruling". It is one sentence, and no CLI code changed.
2. **`doctor --providers`'s row, outside the packages and not named in the ruling.** The row said
   "asked at one request a second". That stopped being true, and `provider-credentials.md` quotes it
   word for word. Leaving it would have made the guide quote a stale rate, which the ruling's "Don't
   leave it stale" rules out for the README. So:
   * `application/provider_credentials.py`'s string now says "asked at one request every 1.1 seconds";
   * its two pins in `packages/debate_cli/tests/commands/test_doctor_providers.py` were changed first,
     shown red, then green.

   If the PM would rather keep the row as it was, revert `4451f24`'s one line in
   `provider_credentials.py` and `6422437`, and put the guide's quote back.
3. **ac1's text asks for "the operator's measured comparison".** It was refused twice. The PM's ruling of
   2026-12-03 (Q2) rules ac1 on the documentation in that case. The spec's text is the PM's to amend.

## Decisions and assumptions

1. **The comparison is a committed script, not an inline block.** It is 347 lines, guards
   included. Committed, the PM can read exactly what runs, and a second measurement after the ruling
   runs the same code. It sits with the other one-off measurement scripts (`compare_*`, `count_*`).
   It has no test file: `tests/scripts` is outside this task's packages. It was checked offline instead
   (2 below).
2. **Checked offline before the hand-off.** A scratch harness ran `run()` over an `httpx.MockTransport`
   with synthetic papers whose titles, ids and key were sentinels. Results:
   * exactly 7 requests, all HTTPS, with `[2.0] × 6` waits between them;
   * the key only in `x-api-key`, never in a URL;
   * no sentinel in the output;
   * a 429 on the second request stopped the run after 2 requests, with `stopped after 2 of 7 requests`;
   * the ranks and overlaps came out as written by hand: relevance's first five papers at bulk ranks
     31–35.

   The start guards were checked too:
   * a Wednesday is refused;
   * `DEBATE_ENV` set is refused;
   * a key from a CLI override is refused ("the key came from cli");
   * no key is refused;
   * the HTTP opt-in is refused.

   Finally, `load_settings(environment="dev")` ran with `HOME` pointing at a scratch folder holding a
   fake `dev.env`. It found the fake key with the source `user-env:~/.debate-research/dev.env`. The
   operator's own file was never read by the session.
3. **What is compared.** Three queries:
   * a typed query, `carbon capture subsidies`, the one t20's keyed diagnostic asked;
   * an impact template, `economic decline causes war`, any age;
   * a link-shaped template with a five-year window, `national health insurance cost economy`.

   Each goes to relevance search (`limit=100`) and to bulk search sorted `citationCount:desc`. The
   default `paperId` order is arbitrary by the documentation, so it is not worth a request. The
   seventh request joins all three with `|` in one bulk request. It shows what one request for a whole
   expanded search would bring back, which is the only way bulk could change an expanded search's
   `not asked` count. That join loses per-query date windows, because a request carries one
   `publicationDateOrYear`.
4. **The pace in the comparison is slower than the adapter's**: 2 s after each answer, not 1 s between
   sends, as the PM allowed ("at the current pace or slower").
5. **The footer's wording comes from the existing phrase function**, as ruled. `_rate_phrase` writes
   the interval with `:g`, so `Pace(1, 1.1)` reads `1 query every 1.1 seconds`. No new code was needed.
6. **"Never faster than one a second" is a test, not only a constant.** The pace test asserts that each
   pace's spacing is over a second, so a later edit to either constant that crosses the line fails
   (the 0.9 s mutant).
7. **The keyless pace moves with the keyed one**, as ruled, although no factory builds the adapter
   without a key (v1-e07-t20). The adapter still accepts `api_key=None`, and its tests run both ways.
8. **No smoke check was added or changed.** No smoke check pins the pace or the doctor row. The offline
   search smoke runs one query, which the margin does not move. What changed is when requests are sent,
   which the virtual-time tests pin.

## Operator follow-ups

**The keyed comparison** (about 20 seconds; **not on a Wednesday**, so not 2026-12-02). Where: your Mac,
in this task's worktree. The script reads the key from `~/.debate-research/dev.env` through the dev
settings, and never prints it. It refuses to start on a Wednesday, with any `DEBATE_*` variable set,
when the key comes from anywhere but that file, or with the HTTP opt-in on. It sends seven requests,
each two seconds after the previous answer, and stops at the first answer that is not 200. It prints
counts, ranks, seconds and bytes only: no title, author or paper id.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin
git log -1 --format=%h
.venv/bin/python scripts/compare_semantic_scholar_searches.py
```

Success looks like this:
* the commit hash (`7fbe22f` or a later one of this branch's, if only the report has moved);
* `key: set, from user-env:~/.debate-research/dev.env`;
* seven request entries, each `HTTP 200` with a total, a count and a `papers with:` line;
* three `compare, query …` sections and three `joined bulk's …` lines;
* `requests sent: 7`.

Paste the whole output back. If it prints `STOP:`, `refused:` or `stopped after`, paste that and send
nothing more; the PM decides what happens next.

**Run by the operator, 2026-12-03 (Thursday), at `e56037f`.** The output, whole:

```text
e56037f
key: set, from user-env:~/.debate-research/dev.env
query 1 relevance: HTTP 429, 0.19 s, 174 bytes
  refused: Too Many Requests. Please wait and try again or apply for a key for higher rate limits. https://www.semanticscholar.org/product/api#api-key-form
stopped after 1 of 7 requests: nothing more was sent
```

One request went out, and nothing followed it. No `Retry-After` and no `x-ratelimit-*` header came
back: the script prints any it sees.

**The second attempt, 2026-12-03, at `ef04a1e`**, after the PM's ruling. The output, whole:

```text
ef04a1e
key: set, from user-env:~/.debate-research/dev.env
query 1 relevance: HTTP 429, 0.15 s, 174 bytes
  refused: Too Many Requests. Please wait and try again or apply for a key for higher rate limits. https://www.semanticscholar.org/product/api#api-key-form
stopped after 1 of 7 requests: nothing more was sent
```

The PM's keyed HTTPS search, which the ruling put first, was not pasted into this session. Its output,
and how long before this run it ran, are the PM's to record. Either way, Q2 applies:
* if it was refused, keyed HTTPS is refusing again;
* if it passed, the comparison was refused after it.

**If it passed**, the refusal points at the comparison's own request: its `limit=100` or its
User-Agent (the offline check below). A `--max-results 100` search would then ask what the comparison
asked. That would be worth one more look, not in this task.

**What it does and does not show.**
* **The key was loaded and sent.** The source line names the per-user file. The script sends the key
  in `x-api-key`, as the adapter does, and the offline check confirmed the header on every request.
* **The request matches the adapter's, but for two details.** It asks `limit=100`, where the
  adapter's default is 20, and its User-Agent's version word is `search-comparison`, not the build's
  version. Neither is known to make Semantic Scholar answer 429. The keyless wording suggests the
  request was treated as keyless, or as over a quota.
* **It matches 2026-11-12.** HTTPS then answered every keyed request with the same keyless 429. The
  keyed smoke passed over HTTPS on 2026-12-02 on `v1.1.0-dev.445`. One request cannot tell whether
  keyed HTTPS is intermittent, whether this key is now refused, or whether this request differed. So I
  sent nothing more, as the block says, and the next request is the PM's call.

## Questions for the PM (relay block)

````text
v1-e07-t25 (Semantic Scholar bulk search and pace margin): the keyed comparison was refused at its first request.

What happened (2026-12-03, Thursday, operator's Mac, branch at e56037f):
- scripts/compare_semantic_scholar_searches.py loaded the key from ~/.debate-research/dev.env (source line: user-env), sent one relevance search over HTTPS (query "carbon capture subsidies", limit=100, the adapter's fields), and got HTTP 429 in 0.19 s: "Too Many Requests. Please wait and try again or apply for a key for higher rate limits." No Retry-After, no x-ratelimit headers. It stopped; 1 of 7 requests sent.
- That is the keyless wording, and the symptom of 2026-11-12. The keyed smoke passed over HTTPS on 2026-12-02 (v1.1.0-dev.445, 20 results).
- The request differs from the adapter's only in limit=100 (the adapter's default is 20) and the User-Agent's version word. Same settings loader, same x-api-key header, same HTTPS endpoint.

Q1. What is the next live request?
  A (recommended): one run of v1-e07-t20's keyed smoke block (a), verbatim, on the installed dev build, at least an hour after 2026-12-03's refusal. It is the request that passed on 2026-12-02, through the build's own path.
     - If it passes: the comparison runs once more, right after it, as handed over.
     - If it answers 429: keyed HTTPS is refusing again. Nothing more is sent. The PM records it, and decides what it means for this task (Blocked until it holds?) and for v1-e07-t26, whose prod enabling assumes keyed HTTPS works.
     Why: it separates "Semantic Scholar is refusing this key over HTTPS" from "something in the comparison's request", for one request.
  B: the comparison once more, as it is, later today. It costs one request if refused again, but a second refusal still would not say whose it is.
  C: no more live requests now; ac1 is ruled on the documentation alone (Q2).

Q2. If C (or if A finds keyed HTTPS refusing), may ac1 be ruled on the documentation without the measurement? The documentation alone (read 2026-12-02, quoted in the report) supports:
  1. Stay on relevance search. Bulk search has no relevance order: its sorts are paperId (default, opaque), publicationDate and citationCount, so the 20 papers the adapter keeps would be the most cited or the newest papers containing every term, not the most relevant. It draws on the same one request a second per key ("across all endpoints"), so it saves no request at our pace. Only a joined OR query could cut an expanded search's "not asked" queries, at the cost of per-query date windows and of relevance; that is a ranking change, the PM's to weigh, and not proposed.
  2. A pace margin: 1.1 s between sends (KEYED_PACE and KEYLESS_PACE, Pace(1, 1.1 s)). The pacer spaces sends on our clock, so at 1.0 s two requests can arrive under a second apart with network jitter; the licence (sec. 5.1) allows a key over its rate to be suspended. It composes with v1-e07-t22 unchanged: the 2 s backoff base is still longer than one spacing, so a 429 still refuses the next queued query at its turn. Cost: at most one query of an expanded search (8 or 9 sent either way at the default 10 s timeout).
  3. The footer's "not asked: the pace is 1 query a second" becomes "1 query every 1.1 seconds" (the existing phrase function). provider-credentials.md says so. packages/debate_cli/README.md quotes the old phrase and is outside this task's packages: a Deviation if it is updated, or left stale if not.
  What is lost without the measurement: the measured overlap and ranks between the two endpoints, their answer times (which pick the row of the query-count table), and response sizes.

Q3. A pace shared across one person's processes (two searches at once on one key exceed one a second whatever the margin): file it, or not now?

Reply with: Q1 A/B/C, Q2 yes/no (and any change to points 1-3), Q3 file/not now.
````

## The PM's ruling of 2026-12-03

* **Q1: A, corrected.** The request repeated is the PM's own keyed HTTPS search of 2026-12-02, the one
  that passed (20 results, all with an S2 id), not v1-e07-t20's block (a). The PM gives the operator
  that block, on the installed dev build, at least an hour after the refusal.
  * If it passes, the comparison runs once more, right after it, as handed over.
  * If it answers 429, nothing more is sent. The PM records keyed HTTPS as refusing again, this
    task's measurement is dropped, and Q2 applies. v1-e07-t26 stays Blocked.
  * Before the operator runs anything, the session checks offline that the comparison's request
    carries what the adapter's does (below).
* **Q2: yes**, if keyed HTTPS is refusing, or if the comparison is refused again after the search
  passes. ac1 is then ruled on the documentation read on 2026-12-02, and the report says so:
  1. Stay on relevance search.
  2. `Pace(1, 1.1 s)` for `KEYED_PACE` and `KEYLESS_PACE`, composing with v1-e07-t22 unchanged.
  3. The footer reads "1 query every 1.1 seconds" through the existing phrase function.
     `provider-credentials.md` says so, and `packages/debate_cli/README.md` is updated too, as a
     Deviation citing this ruling.

  If the comparison runs, ac1 is ruled on the measurement instead, with the same three points unless
  it changes them.
* **Q3: not now.** A pace shared across one person's processes goes on the PM's V1.x list (Follow-up
  work 1).

## The comparison's request against the adapter's, checked offline (2026-12-03)

**How it was checked.**
* A scratch script (`same_request_check.py` in the session's scratchpad, not committed) loaded the dev
  settings with `HOME` pointing at a scratch folder holding a fake `~/.debate-research/dev.env`. The
  operator's file was not read.
* It captured two requests, each through an `httpx.MockTransport` that answered 429:
  * the adapter's, built by `semantic_scholar_factory` as the container builds it (version
    `1.1.0.dev445`), for a default search of `carbon capture subsidies`;
  * the comparison's first, through its own `main()`, so its client is built as on the operator's
    run.
* It ran twice: with a fake key of 43 characters including a hyphen, and with the same key followed by
  three spaces.

**The same in both:**
* the method, scheme, host, port and path: `GET https://api.semanticscholar.org/graph/v1/paper/search`;
* the header names: `accept`, `accept-encoding`, `connection`, `host`, `user-agent` and `x-api-key`,
  with the same values for every one but `user-agent`;
* `x-api-key`: sent once by each, 43 bytes from each, and byte for byte identical in both runs. Both
  strip the trailing spaces the same way: 46 characters in the file, 43 bytes sent. The key appears
  in neither URL;
* the parameters, by name and order: `query`, `limit`, `fields`, with the same query text;
* `fields`: the same twelve, in the same order;
* no body.

**Different:**
* `limit`: 100 in the comparison, 20 in the adapter's default search. This is the difference already
  listed.
* `user-agent`: `debate-research/search-comparison (+…)` against `debate-research/1.1.0.dev445 (+…)`.
  The relay block of 2026-12-03 named this too. The ruling asks me to confirm that the limit is the
  only difference, so I state it plainly: **there are two, the limit and the User-Agent's version
  word.** Neither carries the key. I left the script as handed over, as the ruling says. Giving it the
  installed build's version would be one line, if the PM wants it before the second run.

## Follow-up work

1. **A pace shared across processes on one key.** Every pacer is per process. Two of one person's
   processes asking Semantic Scholar at once can exceed the key's one a second together, whatever the
   margin. The PM's ruling of 2026-12-03 (Q3) puts it on the PM's V1.x list, not filed now: each student
   uses their own key and runs one search at a time.
2. **Keyed HTTPS was refused twice on 2026-12-03**, the day after the keyed smoke passed. Whether
   that is Semantic Scholar's state, the key's, or the comparison's `limit=100` depends on the PM's
   keyed search of the second attempt, which this session did not see. It matters for v1-e07-t26,
   which the PM keeps Blocked.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted. ac1 (on the documentation, by the PM's ruling of 2026-12-03, Q2), ac2 and the node pass, and
the Goal is `Succeeded`.

* **ac1 on the documentation is right.** The comparison was refused at its first request twice, with
  nothing more sent either time, exactly as the block promised. The documentation, read 2026-12-02 and
  quoted page by page with the date, settles both points without the measurement:
  * bulk search has no relevance order, and draws on the same one request a second per key, so
    relevance search stays;
  * the licence allows a key over its rate to be suspended, so a margin is owed.
* **Built as ruled.** `Pace(1, 1.1 s)` for both paces, one at a time, and v1-e07-t22's backoff and hold
  unchanged (its times don't move, only the turns). The footer comes from the existing phrase function.
  Relevance search stays, with the reason in the docstring.
* **The corrected cost is welcome.** At the default 10 s timeout the margin costs an expanded search no
  query (nine sent either way, pinned by the new eleven-query test). The first proposal's "at most one"
  was wrong, and the report says so.
* **The evidence.**
  * Red: 9 failed at assertions against the unchanged adapter.
  * Four mutants were caught, including a pace faster than one a second, which is now a test as well as
    a constant.
  * The offline check of the comparison's request against the adapter's was thorough: the same key
    bytes, header, endpoint and fields. The two differences, `limit` and the User-Agent's version word,
    are stated plainly.
* **Deviations 1 to 3 are accepted.** Deviation 2, the `doctor --providers` row, was right to change:
  the guide quotes it word for word, and a stale rate there is what the ruling ruled out. The PM amends
  ac1's text in the next batch.
* **`scripts/compare_semantic_scholar_searches.py` is accepted without a test file,** as a guarded
  one-off measurement script beside the other `compare_*` scripts. It refuses Wednesday, `DEBATE_*`
  variables, a key from anywhere but the per-user file, and the HTTP opt-in, and it stops at the first
  non-200.
* **Keyed HTTPS.** Two refusals on 2026-12-03, a day after the keyed smoke passed. Whether Semantic
  Scholar is refusing the key again depends on the PM's keyed search, which the PM records from the
  operator. Until then `v1-e07-t26` stays Blocked. In dev nothing breaks: a refused provider is reported
  in the footer, and the search goes on.
* **The checks.** The affected set stopped at its bound with no failure, so it goes to the pull
  request's `ci`. 973 tests in the neighbourhood, pyright, the import contracts and the doc checks are
  clean. **Merge on a green `ci`.**
* **Follow-up:** a pace shared across one person's processes is on the PM's V1.x list (Q3).

`scripts/task pr`
