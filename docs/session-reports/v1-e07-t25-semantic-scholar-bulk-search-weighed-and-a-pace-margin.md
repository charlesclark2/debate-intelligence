# Session report: v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin

| | |
|---|---|
| Task | `v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin` — Semantic Scholar's bulk search is weighed against relevance search, and its pace keeps a margin under one a second |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin.yaml`](../../plan_specs/v1/e07-discovery-adapters/t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t25-semantic-scholar-bulk-search-weighed-and-a-pace-margin` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**IN PROGRESS: waiting on the PM's keyed HTTPS search, then, if it passes, the comparison once more.
No adapter code has changed.** The documentation for both endpoints and the rate rule was read on
2026-12-02 (below). On 2026-12-03 the comparison (`scripts/compare_semantic_scholar_searches.py`, at
`e56037f`) was refused at its first request with `HTTP 429`, in Semantic Scholar's keyless wording. The PM
ruled the same day (recorded below):
* the PM's keyed HTTPS search of 2026-12-02 is repeated, at least an hour after the refusal;
* if it passes, the comparison runs once more;
* if it is refused, or the comparison is refused again, ac1 is ruled on the documentation. Its three
  points are stay on relevance search, `Pace(1, 1.1 s)`, and the footer and both guides updated.

The offline check the ruling asked for is done. The comparison's request matches the adapter's except
for the limit and the User-Agent's version word. The key's bytes are identical.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `semantic-scholar-bulk-search-weighed-and` (Bulk and margin) | Not started | Waits on ac1: the operator's comparison, then the PM's ruling. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with the operator's measured comparison, is ruled on by the PM before any code | IN PROGRESS | Documentation read (below). The comparison was refused at its first request on 2026-12-03 (Operator follow-ups). The PM's ruling of 2026-12-03 (below) decides whether ac1 rests on a measurement or on the documentation, after the PM's keyed HTTPS search. |
| ac2: what the ruling asks for holds, by tests on virtual time and recorded-shape fixtures shown failing first | NOT RUN | Waits on the ruling. |
| Node: `uv run pytest packages/debate_core/tests/integrations/discovery -k semantic` | NOT RUN | Waits on the ruling. |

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

## The pace margin, before the measurement

The pacer spaces **sends** on our clock (`Pace.spacing`), one at a time. At exactly 1.0 s, two
consecutive requests can arrive at Semantic Scholar less than a second apart whenever the first one's
trip is slower than the second's: connection reuse, TLS, Wi-Fi and the server's own clock all add
jitter. On a 1 RPS key, that is a 429 caused by timing alone. A 1.1 s spacing tolerates 100 ms of
jitter between two sends.

**How it composes with v1-e07-t22.** The margin lengthens the spacing, nothing else. The 429 hold
(2 s base, doubling to a 60 s cap, jitter up to half) is still longer than one spacing, so after a 429
the next queued query is still refused at its turn. `RATE_LIMIT_HOLD_BASE_SECONDS`'s reason ("longer
than the spacing of every pace an adapter keeps") still holds at 1.1 s. The breaker and the turn-time
check are unchanged.

**What it costs an expanded search**, worked from `pace.py` with the default `providers.timeout_seconds`
of 10 s (neither profile sets it). Every query arrives at 0 s. One is sent while
`k × spacing < timeout − reserve`. The reserve is 2 s before any answer, then the median answer time,
clamped to 1–5 s:

| Reserve | Sends at 1.0 s | Sends at 1.1 s |
|---|---|---|
| 2 s (no answer seen yet) | 8 | 8 |
| 1.5 s | 9 | 8 |
| 1 s (answers under a second) | 9 | 9 |

So the margin costs an expanded search **at most one query**. A 42-query politics link search already
leaves about 33 queries `not asked` either way. The measured answer times will show which row is real.

**What the margin does not cover.** Two processes on one key (two terminals, or a search while a
digest runs) each keep their own pacer. They can together exceed one a second whatever the spacing.
That needs a pace shared across processes, which is outside this task (Follow-up work 1).

## Files changed

* `scripts/compare_semantic_scholar_searches.py` (new, `7fbe22f`): the operator's keyed comparison.
  It reuses the adapter's own `paper_search_parameters`, `searchable_query` and `REQUESTED_FIELDS`, so
  the relevance requests are exactly what the adapter sends, with `limit=100`.

## Deviations from the spec

None so far.

## Decisions and assumptions

1. **The comparison is a committed script, not an inline block.** It is about 330 lines, guards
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

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
