# Session report: v1-e07-t12-gao-and-crs-reports

| | |
|---|---|
| Task | `v1-e07-t12-gao-and-crs-reports` — GAO reports and CRS reports can be found by search |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t12-gao-and-crs-reports.yaml`](../../plan_specs/v1/e07-discovery-adapters/t12-gao-and-crs-reports.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t12-gao-and-crs-reports` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

CRS products can now be found by search. On the PM's ruling of 2026-12-11, CRS is a topic-enabled
government provider, `crs`. It is asked only by a search on a topic whose feed file lists it, and only
when `providers.enabled` lists it. `config/feeds/military-ai.yaml` lists `[govinfo, crs]`, and no
profile enables it yet.

The Congress.gov API's `/crsreport` takes no keyword, so CRS is searched in a local catalog of every
product's title, under `<data dir>/crs/`. The new `debate-research crs refresh` fills the catalog once,
and each search then fetches only the updates since the catalog's last update date. A search matches
the title words, and the topics of a detail already cached. It makes one `/crsreport/<id>` detail call
for each hit it returns, cached by (id, version), and links each result to the product's PDF. It
fetches no congress.gov web page. GAO is left as a follow-up: the Goal was narrowed to CRS, as a PM
amendment.

The provider passes the discovery contract kit on hand-written fixtures. Its 90 tests, and the 9 CLI
tests, were run red first. Two smoke checks were added for validate-dev, and 20 planted mutants were
all caught. The affected set is the whole selection (815 of 815 files), so it is left to the PR's CI.
The live checks are under Operator follow-ups: the key check, the first refresh, and the coach's
search.

The proposal the PM ruled on follows, as it was written before building. The PM's note on
Congress.gov's terms is under Decisions.

### Sources, read 2026-12-11 (public pages only, no API call)

**GAO reports**

* **gao.gov search** (`/search?keyword=…`, `/reports-testimonies`, `/gao-advanced-search`): closed.
  [robots.txt](https://www.gao.gov/robots.txt) disallows `/search`, `/search?keyword=*`, `/search?*`,
  `/reports-testimonies`, `/reports-testimonies?*` and `/gao-advanced-search?*` for every user agent,
  and sets `Crawl-delay: 420`. **Not an option**: the spec forbids scraping a page whose terms forbid
  automated access.
* **An API or bulk data from GAO:** none found. `/data`, `/policies`, `/about/website-policies` and
  `/search-help` are 404, and no developer or open-data page is linked. GAO's
  [copyright page](https://www.gao.gov/copyright) says products "may be copied and distributed in
  their entirety without permission from GAO", that GAO "should be acknowledged as the source", and
  that "You may link freely". No page found mentions bots or automated access.
* **GAO's RSS feeds** ([stay connected](https://www.gao.gov/about/stay-connected)): robots.txt does
  not disallow `/rss`.
  * `/rss/reports.xml` holds all reports and testimonies, and `/rss/reports_450.xml` the same with
    shorter summaries.
  * 31 topic feeds `/rss/topic/<Topic>`, among them `National_Defense` and `Science_and_Technology`.
  * No keyword feed.
  * An item carries `title`, `link` (`/products/gao-27-109472`, the report number in lower case),
    `pubDate`, a `description` (the "What GAO Found" summary), and a `guid` equal to the link.
  * No PDF link and no report-number field. The product page shows `GAO-27-109472`, "Published" and
    "Publicly Released" dates, and the PDF at `/assets/gao-27-109472.pdf`.
  * **The feeds are a recent window**: `reports.xml` held about 16 items, all from 9-10 December 2026.
    The topic feeds' sizes were not read.
  * The 420-second crawl delay is far longer than the platform's feed cache allows. It asks a feed
    again on every search with a conditional GET, and the `rss` provider reads every topic's feeds on
    every search (`feeds.py`, `feeds_of`).
* **GovInfo `GAOREPORTS`** ([help](https://www.govinfo.gov/help/gaoreports), updated 2025-08-06):
  reports from FY95 to September 2008, an archive "as it was at the time the agreement was signed on
  September 19, 2008". Nothing on military AI. GovInfo's `CMR` (agency reports to Congress, from
  2022-12-23) and `ANNUALREP` help pages do not mention GAO. The `GOVPUB` help page did not render for
  the fetcher, so whether it holds recent GAO reports is **not confirmed**.

**CRS products**

* **Congress.gov API v3 `/crsreport`**:
  * [`openapi.yaml`](https://raw.githubusercontent.com/LibraryOfCongress/api.congress.gov/main/Documentation/openapi.yaml),
    read verbatim. `GET /crsreport` takes only `format`, `offset`, `limit` (at most 250) and
    `fromDateTime`/`toDateTime`, "the starting/ending timestamp to filter by update date". **No
    keyword**, as `v1-e07-t07` found.
  * A list item carries `id` (`R43083`), `title`, `publishDate`, `updateDate`, `status` (`Active`),
    `contentType` (`Reports`), `version` and `url` (the API's own URL).
  * `GET /crsreport/{reportNumber}` adds `authors`, `topics`, `summary`, `relatedMaterials` and
    `formats` (`{"format": "PDF", "url": "https://www.congress.gov/crs_external_products/R/PDF/R47175/R47175.1.pdf"}`).
    Its `url` example is `www.congress.gov/crs-report/R47175`.
  * [CRSReportEndpoint.md](https://github.com/LibraryOfCongress/api.congress.gov/blob/main/Documentation/CRSReportEndpoint.md):
    the content types are reports, posts, resources, infographics and testimony. `updateDate` "is not
    always the same as the date of publishing".
  * [README](https://github.com/LibraryOfCongress/api.congress.gov): "An API key is required", signed
    up for at api.congress.gov/sign-up and documented as an api.data.gov key. "The rate limit is set
    to 5,000 requests per hour." api.data.gov's own default is 1,000 (`v1-e07-t07`), so which limit
    applies, and whether the key GovInfo uses works here, is **not confirmed**. The key goes in
    `api_key` (openapi), and api.data.gov also takes the `X-Api-Key` header.
  * The [Law Library of Congress (2025-03-10)](https://blogs.loc.gov/law/2025/03/improved-public-access-to-crs-reports-on-congress-gov/)
    says "The Congress.gov API provides bulk access to CRS products": the API is the sanctioned
    automated route.
  * The total count was not read. EveryCRSReport's about page gives 23,117, which suggests about 95
    pages of 250 to list them all.
* **Congress.gov search and the old crsreports.congress.gov:** closed or gone.
  [robots.txt](https://www.congress.gov/robots.txt) disallows `/search`, `/quick-search`,
  `/advanced-search` and every `?q=` for all agents, with `Crawl-delay: 2`, and disallows everything
  for named AI agents (ClaudeBot, Claude-User, GPTBot and others). crsreports.congress.gov answers
  301 to congress.gov/crs-products. Congress.gov's help and legal-notices pages answered **403** to the
  fetcher, so its written terms were **not read**. **Not an option.**
* **EveryCRSReport.com** (Demand Progress): a `reports.csv` bulk listing (number, title, latest date,
  PDF and HTML paths). **Not official**, with no current update date. A third party says its build
  last synced in late 2024. Listed only to rule it out.

### Options

| Source | Keyword search | Key | Rate limit | Automated access | A result carries |
|---|---|---|---|---|---|
| gao.gov search | yes (`?keyword=`) | none | `Crawl-delay: 420` | **disallowed** by robots.txt | not read (disallowed) |
| GAO RSS (topic feeds) | no; matched locally on title and summary, recent window only | none | `Crawl-delay: 420` | allowed (not disallowed); free reuse with acknowledgement | title, product URL with the report number, date, summary; no PDF |
| GovInfo `GAOREPORTS` | yes (GovInfo search) | api.data.gov | GovInfo's | allowed (API) | ends September 2008 |
| Congress.gov API `/crsreport` | no; a local title catalog, kept current by update date | api.congress.gov (api.data.gov) | 5,000 an hour (README) | **the sanctioned route** | id, title, publish and update dates, type, status; with detail, authors, topics, summary and PDF |
| Congress.gov web search | yes | none | `Crawl-delay: 2` | **disallowed** by robots.txt | n/a |
| EveryCRSReport | no; a bulk CSV | none | n/a | not official | number, title, date, PDF |

**Recommended: CRS through the Congress.gov API, with a local title catalog.** It is the only official
API that carries either product line. The other routes fail:

* gao.gov's and Congress.gov's own searches are disallowed by robots.txt.
* GovInfo's GAO archive ends in 2008.
* GAO's feeds hold only their latest items, and a 7-minute crawl delay needs a pacing rule the feed
  cache doesn't have.

CRS's titles name their subjects ("U.S. Policy on Lethal Autonomous Weapon Systems"), so a whole-word
title match finds the products the coach wants. GAO is left as a follow-up (under Follow-up work).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `gao-and-crs-reports` | Done | As amended (ruling 6): CRS through the Congress.gov API and a local title catalog. Its criterion passes; see below. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the report lists each source's search options and terms | PASS | Summary: the sources read 2026-12-11 and the options table. Six sources, each with its keyword search, key, rate limit, automated-access terms and what a result carries. |
| ac1: the PM approves one | PASS | PM ruling 2026-12-11, ruling 1: CRS via the Congress.gov API with a local title catalog. Written into the spec as a PM amendment (commit `87b132e`). |
| ac1: it passes the contract kit on hand-written fixtures | PASS | `TestCrsProvider` and `TestCrsProviderOnAnEmptyResult` in `test_crs_reports.py` run `debate_core.testing.contracts.search_provider` over `fixtures/discovery/crs/search_results.json` and `search_empty.json`. The bodies are written by hand from the API's `openapi.yaml`; see the fixtures' README. `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/discovery/test_crs_reports.py packages/debate_cli/tests/test_crs_command.py -q -n 0` → `99 passed in 1.43s`. |
| ac1: it runs only for a topic that lists it | PASS | `test_crs_is_a_provider_only_a_topic_enables` (the registry gates it to topics; mutant "CRS not topic-gated" caught). The CLI tests show a search with no topic not asking CRS, and a military AI topic search answered by CRS. The smoke check `test_crs_on_the_military_ai_topic_before_the_catalog_is_filled_names_the_refresh` shows the installed build's `military-ai.yaml` lists it. |
| ac1: the approved one is CRS through the Congress.gov API | PASS | `crs_reports.py` asks only `https://api.congress.gov/v3/crsreport` and `/crsreport/<id>`. A result's URL is the PDF the detail returns, never a congress.gov page (`test_crs_detail_pdf_url_is_an_https_pdf_the_api_returns_and_never_a_web_page`). |
| Node `gao-and-crs-reports`: GAO and CRS tests pass | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/integrations/discovery -k "gao or crs"` → `91 passed in 2.18s`. |

**Red first.** The core tests ran against a skeleton that refused nothing and answered empty:
`64 failed, 25 passed`, and every failure was an assertion. The 25 that passed expect what a skeleton
also gives:

* 15 refusals that expect `None`;
* 2 empty-query cases;
* the factory builds it;
* 2 cases a provider is asked;
* the kit's 4 name and secrets checks.

The CLI tests ran with `container.py` and `command_registry.py` restored from before the task:
`9 failed`. Eight failed on "No such command 'crs'" and one on `KeyError: 'providers'`. For the smoke
checks, `app.add_typer(crs_catalog)` was replaced with `pass` and `crs` was removed from
`military-ai.yaml`: `2 failed`. The second failed at the reason naming the refresh. Every red run was
restored with `git checkout HEAD --`.

**Planted mutants** (20, run one at a time against the CRS tests, each restored with
`git checkout HEAD --`):

| Mutant | Caught by |
|---|---|
| a PDF-labelled URL kept whatever its path | `test_crs_detail_pdf_url_is_an_https_pdf_the_api_returns_and_never_a_web_page[pdf-labelled-web-page]` |
| a web page taken as the PDF (format label ignored) | survived at first; caught after adding `[pdf-path-not-labelled-pdf]` (commit `f0ba847`) |
| plain http accepted | the same test, `[plain-http]` |
| the key sent in the URL | `test_crs_search_maps_the_recorded_search_and_sends_the_key_only_in_its_header` |
| topics matched whatever the detail's version | `test_crs_term_matches_the_topics_of_a_detail_cached_for_the_reports_version_only` |
| a stale cached detail used | `test_crs_search_maps_the_recorded_search_and_sends_the_key_only_in_its_header` |
| the cache never used | the same test (an unexpected detail request) |
| one update per query, not per search | `test_crs_queries_of_one_search_share_one_update` |
| the date moved after an incomplete update | `test_crs_update_too_far_behind_for_one_search_keeps_its_date_and_says_to_refresh` |
| the date never moved | `test_crs_search_saves_the_updated_catalog_and_the_details_it_fetched` |
| detail calls go on after a 429 | `test_crs_detail_rate_limited_sends_no_further_detail_call` |
| details sent around the pacer | `test_crs_detail_calls_wait_for_the_pace_and_one_too_late_is_not_sent` |
| CRS not topic-gated | `test_crs_is_a_provider_only_a_topic_enables` |
| built without a catalog | `test_crs_catalog_missing_leaves_it_unbuilt_and_names_the_refresh_command` |
| a failed refresh saves what it read | `test_crs_refresh_that_fails_part_way_saves_nothing_and_raises` |
| the refresh always lists everything | `test_crs_refresh_with_a_catalog_asks_only_for_the_updates_since_its_update_date` |
| a time of day kept on a day-precision date | `test_crs_candidate_is_the_pdf_from_the_crs_dated_to_its_day` |
| authors kept twice | `test_crs_detail_is_read_wrapped_in_crsreport_or_as_the_documented_object` |
| hits in id order, not newest first | `test_crs_hits_are_newest_first_ties_by_id_and_undated_last` |
| an update failure answered from the catalog | `test_crs_update_429_is_rate_limited_and_nothing_else_is_sent` |

**Checks before the report**, run from the worktree on the last commit before this report:

* `uv run scripts/affected_tests.py` → `815 of 815 test files (100 percent) chosen in 26.7 s from 32
  changed files`. The root `conftest.py` imports `debate_core.application.settings`, which this task
  changes. It is the whole selection, so nothing more was run, and the run is left to the PR's CI
  (working agreement 10; the PM, 2026-10-19).
  The PR's CI then found one failure in it, in `test (2)`:
  `test_bucket_mode_lock.py::test_every_registered_command_is_classified_as_writing_a_bucket_or_not`
  failed with `unclassified: ['crs refresh']`; the other 2,903 passed. That test makes every new
  command say whether it writes an evidence bucket. `crs refresh` writes only the local data
  directory's `crs/`, so it is now in `NEVER_WRITE_A_BUCKET`. Reproduced first (`1 failed`), then the
  whole file passed: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
  packages/debate_cli/tests/bucket_mode/test_bucket_mode_lock.py` → `53 passed in 31.29s`.
* The task's test files, once: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
  <the 9 changed test files> -n auto -m "not slow and not live"` → `610 passed in 9.26s`. That covers
  `test_crs_reports.py`, `test_crs_command.py`, `test_doctor.py`, `test_installation.py`,
  `test_settings.py`, `test_federated_dedupe.py`, `test_feed_config.py`, `test_government.py` and
  `tests/smoke/test_search_smoke.py`. Earlier, the neighbouring discovery, application and CLI
  suites: `2458 passed in 55.8s`.
* `uv run --frozen ruff check .` → `All checks passed!`; `uv run --frozen ruff format --check .` →
  `2268 files already formatted`.
* `uv run --frozen pyright` (whole project) → `0 errors, 0 warnings, 0 informations`.
* `uv run --frozen lint-imports` → `Contracts: 20 kept, 0 broken.`;
  `uv run --frozen python scripts/check_thin_handlers.py` → `OK: 77 CLI command and API route
  handlers within 25 statements`.
* `uv run scripts/validate_specs.py` → `OK: 700 files, 41 epics, 637 tasks, 22 releases`.
* `scripts/docs_index.py --check-descriptions` → exit 0; `scripts/check_links.py` → `OK: 4154
  relative links and anchors in 728 Markdown files`; `scripts/check_command_blocks.py --base
  origin/dev` → `OK: no '#' comments in 761 shell code blocks`.

## Files changed

* **`packages/debate_core/src/debate_core/integrations/discovery/crs_reports.py`** (new): the
  provider, the catalog store (`FileCrsStore`, JSON files under `<data dir>/crs/`), the refresh, and
  the factories `crs_factory` and `crs_refresh_factory`.
* **`packages/debate_core/src/debate_core/application/`**:
  * `crs_catalog.py` (new): the refresh's summary and protocol, so the CLI command imports no adapter.
  * `settings.py`: `SearchProviderName.CRS`, and CRS among `TOPIC_ENABLED_PROVIDERS`.
  * `federated_dedupe.py`: CRS in the government group of the field-precedence table.
  * `provider_credentials.py`: CRS's `doctor --providers` row.
* **`packages/debate_cli/`**:
  * `commands/crs.py` (new) and `command_registry.py`: `debate-research crs refresh`.
  * `container.py`: CRS's factory, and `crs_catalog_refresh()`, which honours `allow_network`.
  * `README.md`: CRS in the search section.
* **`config/feeds/`**: `military-ai.yaml` lists `[govinfo, crs]`, and `README.md` documents `crs`.
* **Tests**:
  * `test_crs_reports.py` (new, 90 tests) and the hand-written fixtures in
    `fixtures/discovery/crs/` with their README.
  * `test_crs_command.py` (new, 9 tests).
  * Two smoke checks in `tests/smoke/test_search_smoke.py`.
  * Pinned lists updated for the new provider: `test_settings.py`, `test_federated_dedupe.py`,
    `test_feed_config.py`, `test_government.py`, `test_installation.py` and `test_doctor.py`.
* **Spec**: the PM's amendments of 2026-12-11, and `tests/smoke` found while building.

## Deviations from the spec

* **The PM's amendments of 2026-12-11** are written into the spec (commit `87b132e`). Ruling 6
  narrowed the Goal and node to CRS, with GAO a follow-up. Ruling 2 added `packages/debate_cli` to
  `constraints.packages`. `ac1` now names CRS through the Congress.gov API.
* **`tests/smoke` was added to `constraints.packages`**, found while building. Working agreement 5
  asks a task that changes a user-facing surface to add smoke checks, and `crs refresh` is a new
  command. The spec comment says so.
* **No `DEBATE_PROVIDERS__CONGRESS_GOV_KEY`.** Ruling 3 makes it conditional on the operator's
  one-call key check, whose result has not come back. CRS reuses `DEBATE_PROVIDERS__API_DATA_GOV_KEY`,
  as recommended. If the check shows a `403` at api.congress.gov, the new key is a small follow-up:
  the setting, `require_` in the factory, and the credentials row.

## Decisions and assumptions

* **Congress.gov's terms (the PM's note, 2026-12-11).** The terms check is closed.
  congress.gov/help/legal-notices does not exist; it is not a page that refused us. The governing
  terms are the API's own (the `LibraryOfCongress/api.congress.gov` README): a key is required, the
  limit is 5,000 requests an hour, and the data.gov and Library of Congress privacy policies apply.
  They set no bar on automated use. So CRS stays in `military-ai.yaml`, and Operator follow-ups has no
  line about removing it.
* **A result is the product's PDF, or nothing.** Ruling 1 allows only the API and the PDF URLs it
  returns. So a result's `url` and `open_access_url` are the detail's format labelled `PDF`, over
  https, with a host and a path ending `.pdf`. A product without one is left out, and the API's
  `crs-product` web page is never used.
* **One update per search, at most four pages.** The provider fetches the updates since the catalog's
  date once and shares them across the search's queries. Past 1,000 updates the search still answers
  from what it read, partial, with "the catalog is more than 1000 updates behind; run `debate-research
  crs refresh`". The catalog's date moves only after a complete listing, so nothing is skipped.
* **A failed update fails CRS for that search** rather than answering from the older catalog. A key
  refused or a `429` is then reported as itself, not hidden behind stale results.
* **Detail calls (ruling 4):** one per returned hit, cached by (id, version). A cached detail older
  than the catalog entry's version is fetched again. After a `429` no further detail is asked, and the
  search is partial with what it has. Details go through the provider's pacer: 5,000 an hour, burst
  25, five at a time.
* **Topic matching (ruling 5):** a term also matches the topics of a detail cached for the entry's
  current version. No detail is fetched to match.
* **Matching is the feeds' whole-word rule** (`text_matches_terms`): every query word as a whole word,
  ignoring case. "autonomous weapon" finds "Lethal Autonomous Weapon Systems" but not "Autonomous
  Weapons in the NDAA", so the coach may also search the plural.
* **Archived products stay in the catalog.** `status` is kept but not filtered: an archived CRS
  report is still citable. The date window drops old ones.
* **The detail is read in both forms**: wrapped in `CRSReport`, as the API's responses are, or as the
  object itself, as `openapi.yaml`'s `CrsReportDetail` describes it.
* **A product's date** is its `publishDate`, kept to the day. The API gives midnight Eastern as a UTC
  time.
* **The key goes in the `X-Api-Key` header**, never the URL, so it is in no log line or recording.
* **No profile enables `crs`.** Dev and prod enable a provider after its live smoke (`v1-e07-t13`),
  and CRS has had none.
* **`application/crs_catalog.py`** holds the refresh's summary and protocol. Otherwise the CLI command
  would import the adapter, which the import contract and `check_thin_handlers.py` refuse.

## Operator follow-ups

All three run from this worktree, with the api.data.gov key taken from the main checkout's `.env` as
`v1-e07-t07` set it up. If that file has no `DEBATE_PROVIDERS__API_DATA_GOV_KEY` line, get a free key
at https://api.data.gov/signup/ and add the line there first. None of them prints the key. The dev
data directory is `~/.debate-research/dev`, so the catalog the refresh fills is the one every later
dev search reads, from any checkout. Start with:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e07-t12-gao-and-crs-reports
```

**1. The one-call key check** (ruling 3, a few seconds). It lists one page of 250 CRS products and
prints counts only, no titles:

```bash
F="$(mktemp)"; KEY="$(sed -n 's/^DEBATE_PROVIDERS__API_DATA_GOV_KEY=//p' /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence/.env)"; curl -sS -D - -o "${F}" -H "X-Api-Key: ${KEY}" 'https://api.congress.gov/v3/crsreport?format=json&limit=250' | grep -iE '^(HTTP/|x-ratelimit-limit)'; jq '{count: .pagination.count, returned: (.CRSReports | length), types: ([.CRSReports[].contentType] | unique), statuses: ([.CRSReports[].status] | unique)}' "${F}"
```

Success:

* an `HTTP/2 200` line;
* an `x-ratelimit-limit` line, `5000` or `1000`;
* `count` about 23,000, with `returned: 250`.

A `403` means the key is not accepted at api.congress.gov. Then CRS needs its own key
(`DEBATE_PROVIDERS__CONGRESS_GOV_KEY`, a follow-up), and the next two blocks wait for it.

**2. Fill the catalog** (once, about 1 to 2 minutes, some 95 requests):

```bash
KEY="$(sed -n 's/^DEBATE_PROVIDERS__API_DATA_GOV_KEY=//p' /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence/.env)"; time env DEBATE_ENV=dev DEBATE_PROVIDERS__API_DATA_GOV_KEY="${KEY}" uv run debate-research --json crs refresh | jq '.data // .error'
```

Success:

* `"full": true`, `"pages"` about 95, `"reports"` about 23,000;
* `"updated_through"` within the last day or so;
* exit 0, in under about 2 minutes.

Run again, it prints `"full": false` and lists only the updates. An `.error` with `RETRIEVAL_FAILURE`
leaves the catalog as it was; paste the error.

**3. The coach's search on the military AI topic** (no model call, a few seconds). It asks CRS alone
and prints the outcome, the count, and the first five results' ids and PDF links:

```bash
KEY="$(sed -n 's/^DEBATE_PROVIDERS__API_DATA_GOV_KEY=//p' /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence/.env)"; env DEBATE_ENV=dev DEBATE_PROVIDERS__API_DATA_GOV_KEY="${KEY}" DEBATE_PROVIDERS__ENABLED='["crs"]' uv run debate-research search "autonomous weapon" --topic ld-2027-jan-feb-military-ai --since 2023-01-01 --format json | jq '(.data // .error.details) | {providers: [.providers[] | {provider, outcome}], results: ((.results // []) | length), first: [(.results // [])[:5][] | {title, url}]}'
```

Success:

* `providers` is `[{"provider": "crs", "outcome": "ok"}]`;
* `results` is above 0;
* each `url` is a `https://www.congress.gov/crs_external_products/.../PDF/....pdf` link. The Defense
  Primer on lethal autonomous weapon systems (IF11150) is expected among them.

`"not configured"` naming `debate-research crs refresh` means block 2 has not filled this data
directory. GovInfo, also listed for the topic, is not asked here, because `providers.enabled` names
only `crs`.

## Follow-up work

* **GAO reports** (E07): GAO has no keyword search a program may use. A possible later provider
  would read GAO's topic feeds (`/rss/topic/National_Defense`, `/rss/topic/Science_and_Technology`)
  at most once every 420 seconds. It would keep every entry it has seen in a local catalog and match
  that catalog the way the `rss` provider does. Its coverage would grow only from the day it starts.
  A second route is to ask GAO's Intellectual Property Team (ipt@gao.gov, from its copyright page)
  whether a listing or an API exists.
* **Enable `crs` in the dev and prod profiles** after its live smoke passes (blocks 1 to 3 above),
  the way `v1-e07-t13` did for the Federal Register and GovInfo.
* **`DEBATE_PROVIDERS__CONGRESS_GOV_KEY`**, only if block 1 answers `403`.
* **Credentials docs**: `docs/guides/provider-credentials.md` and `.env.example` should say the
  api.data.gov key also asks CRS, and that `crs refresh` fills its catalog. Both are outside this
  task's packages.
* **Plural matching** (E08): whole-word matching misses "Weapons" for "weapon". It is the feeds' shared
  rule, so a change belongs to all of them, not to CRS alone.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-11

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr`. I checked the branch against `origin/dev`: it
is rebased onto t11 (a4db4b1), the worktree is clean, and it has 10 commits and 32 files changed.

1. **Built as ruled.** Rulings 1 to 6 are all built, and each is written into the spec as an
   amendment. The provider calls only `api.congress.gov/v3/crsreport` and `/crsreport/<id>`. A result
   is the PDF the API returns, over https, or nothing, so no congress.gov web page is ever fetched.
   The catalog is filled by `crs refresh`, and each search adds only the updates since its date.
   Details are cached by (id, version), go through the pacer, and stop after a `429`. Topic matching
   uses cached details only. CRS is topic-gated, and no profile enables it.
2. **The proposal met ac1.** It covered six sources, each with its options and terms. GAO is closed
   for good reasons: robots.txt disallows its search, it has no API, and GovInfo's GAO collection is
   frozen in 2008. The terms check was closed by the PM's note.
3. **Tests.** There are 99 CRS tests, red first, and 20 planted mutants. One survived at first, and
   a test was added that catches it. Pyright, ruff, the import contracts, the thin-handler check and
   `validate_specs` are all clean. The affected set is the whole selection, so leaving it to the PR's
   CI follows the working agreement.
4. **The deviations are accepted:** `tests/smoke` joins the packages (working agreement 5), and
   `DEBATE_PROVIDERS__CONGRESS_GOV_KEY` stays conditional on block 1's answer. Several decisions are
   sound and accepted:
   - the key travels in a header, never in the URL;
   - a failed update fails CRS for that search rather than serving a stale catalog;
   - the catalog's date moves only after a complete listing;
   - archived products are kept.
5. **The title stays as it is.** It still names GAO, but the spec's comment and description say the
   Goal was narrowed. GAO's own follow-up task, which the PM owes in the next batch, will carry the
   GAO half.
6. **Operator follow-ups:** blocks 1 to 3 run from this worktree, before the merge. Their results go
   into the next PM batch: enabling `crs` in dev after the smoke passes, and `CONGRESS_GOV_KEY` only
   if block 1 answers `403`. The credentials docs, plural matching and GAO are follow-ups for the PM
   to file.

