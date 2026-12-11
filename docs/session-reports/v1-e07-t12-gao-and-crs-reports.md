# Session report: v1-e07-t12-gao-and-crs-reports

| | |
|---|---|
| Task | `v1-e07-t12-gao-and-crs-reports` — GAO reports and CRS reports can be found by search |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t12-gao-and-crs-reports.yaml`](../../plan_specs/v1/e07-discovery-adapters/t12-gao-and-crs-reports.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t12-gao-and-crs-reports` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Stopped before building, as the brief asks, for the PM's ruling on which source to build. Nothing is
built yet. The findings below come from public documentation only, read 2026-12-11; no API was
called. The recommendation is **CRS products through the Congress.gov API's `/crsreport` list, searched
in a local title catalog**. The case for it is that GAO publishes no API, and its keyword search is
closed to automated access by its own robots.txt.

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

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **GAO reports** (E07): GAO has no keyword search a program may use. A possible later provider
  would read GAO's topic feeds (`/rss/topic/National_Defense`, `/rss/topic/Science_and_Technology`)
  at most once every 420 seconds. It would keep every entry it has seen in a local catalog and match
  that catalog the way the `rss` provider does. Its coverage would grow only from the day it starts.
  A second route is to ask GAO's Intellectual Property Team (ipt@gao.gov, from its copyright page)
  whether a listing or an API exists.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
