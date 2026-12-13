# Session report: v1-e07-t28-feed-entries-kept-for-thirty-days

| | |
|---|---|
| Task | `v1-e07-t28-feed-entries-kept-for-thirty-days` — A publisher feed's entries are kept for thirty days, so search and the Google News headline match reach past a feed's last read |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t28-feed-entries-kept-for-thirty-days.yaml`](../../plan_specs/v1/e07-discovery-adapters/t28-feed-entries-kept-for-thirty-days.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t28-feed-entries-kept-for-thirty-days` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Every entry a configured publisher feed serves is now kept for thirty days on the machine, in
`<data dir>/feed_history/`, and both the `rss` provider and the Google News headline match (v1-e07-t09)
search it as well as the feed's current read. Entries are kept once per link, in the newest copy, pruned
by date and bounded per feed. `debate-research feeds seed` fills the history once. It reads each site's
robots.txt first and sends one request at a time at the per-host pace. Feeds with a documented paging
parameter are read back page by page; the rest give their current read. Under the PM's scope amendment
of 2026-12-12, the military AI topic gained twenty publisher feeds. All twenty passed a live feed check,
so the topic now has 27 feeds, twelve of them paged. Everything the session can close passed, red
first. After the sync with dev on 2026-12-13, the affected set ran to the end and passed: 10,170 fast
tests and 12 slow ones (see "Closing checks"). The coach's seed run
on dev (ac3, 2026-12-13) reached 24 to 29 days on all twelve paged feeds, in 163 requests. **The Goal
is `Succeeded`**. After the PM's ACCEPTED verdict, the spec's description and forbidden entry now name
"the configured feed URLs, their paged forms and each site's robots.txt". The warm-up search's
`google_news` 0 is answered: the PM's diagnostic shows 97 of 100 Google News items had no publisher URL
the provider could resolve without asking Google, and 3 resolved by headline (see "The coach's seed run").

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `feed-entries-kept-for-thirty-days` (Thirty-day feed history) | Done | History, both providers, the seed command and its config. The node's command passes: `uv run pytest packages/debate_core/tests/integrations/discovery/test_feeds.py` → `134 passed`. ac3 waits on the coach's run |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: entries from earlier reads kept for 30 days, deduplicated, pruned by date; search and the Google News headline match find them within the window; hand-written bodies, failing first | PASS | **Red** (commit `5a0a1a2`, a skeleton that keeps everything and that neither provider reads): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/discovery/test_feeds.py -n 0 -q --tb=line` → `16 failed, 116 passed`, every failure an `AssertionError` (lists and lookups, e.g. `assert None == 'https://www.gazette.example/2026/10/30/autonomy-directive'`). **Green** (`669fd4c` onward): same command → `134 passed`. Bodies: `gazette_rss_monday.xml`, `gazette_rss_thursday.xml`, `google_news_gazette.xml`, written by hand on `.example` hosts |
| ac2: the seed reads a paged feed until 30 days or an empty or refused page, one request at a time, honours robots.txt, seeds an unpaged feed with its current read, reports days per feed; failing first | PASS | **Red** (`8306dcc`, a skeleton that reads page one only, with no robots.txt and no pace): `... -m pytest packages/debate_core/tests/integrations/discovery/test_feed_seed.py -n 0 -q --tb=line` → `17 failed, 5 passed`. Sixteen were `AssertionError`s; one was the skeleton raising the 503 it does not catch. The 5 that passed were the paged-URL test and the four paging-key validation cases, which the skeleton did not stub. **Green**: same file → `22 passed`. The CLI command: `packages/debate_cli/tests/test_feeds_command.py` → `5 passed` |
| ac3: the operator's seed run on dev for the military AI feeds, from the main checkout, recorded as counts and days reached per feed | PASS | Operator run on dev from the main checkout, 2026-12-13: `seed requests: 163`, 27 feed rows, 3028 entries read and 1835 kept. All 12 paged feeds `reached_thirty_days` (24 to 29 days); the 15 unpaged feeds are `not_paged` (12) or already a month deep (3). Per-feed counts are under "The coach's seed run (ac3, 2026-12-13)" |
| Node: `uv run pytest packages/debate_core/tests/integrations/discovery/test_feeds.py` | PASS | `134 passed` |

## Closing checks

| Check | Result |
|---|---|
| *Before the sync, 2026-12-12:* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` (341 test files) | **Stopped at the 600-second limit** (`exit 124`). It covered 341 files and 10162 tests on 11 workers, with the load average about 12. It got through about 91% of the fast phase, and every progress line before the cut was dots: no F, E, s or x. The slow phase did not run. The set is this wide because the run reads `container.py` as one file (it now loads `debate_core.application.feed_history_seed`). **Left to the PR's CI because the run hit the 600-second limit**, not because of shared test ground. Every pinned file this branch changed passed when run by name: `test_doctor.py`, `test_installation.py`, `test_container_factories.py`, `test_bucket_mode_lock.py` and `test_feeds_command.py`, rerun after the cut → `134 passed`. The two new smoke checks also passed by name earlier |
| *After the sync, 2026-12-13:* the five files named in the PM's later review: `tests/smoke/test_search_smoke.py`, `test_feeds.py`, `test_feed_seed.py`, `packages/debate_cli/tests/test_feeds_command.py`, `packages/debate_core/tests/application/test_federated_search_articles.py` | `195 passed` for the four package files (`-n 4`, 3.8 s). The smoke file gave `19 passed` with none skipped, including v1-e07-t29's check and this branch's two |
| *After the sync:* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit** (`exit 124`) at about 98.5%. It chose 341 of 831 test files in 27.5 s and collected 10,170 tests on 11 workers. 10,022 passed before the cut, and every progress line was dots: no F, E, s or x. The slow phase did not start. Again, the run reads `container.py` as one file |
| *After the sync, to the end:* the same 341 files, run in the script's own two phases with a 600-second bound on each run. The selection was saved from `uv run scripts/affected_tests.py` (stdout only). The fast phase is the script's command, `.venv/bin/python -m pytest -n auto -m "not slow and not live" <files>`, run on three slices of the selection in order. The slow phase is the script's own `run_slow_tests` on the whole selection | **Passed, every test.** Slow phase: `Slow tests: 6 test files, pytest exited 0 after 7 s; passed.` (12 passed). Fast phase: files 1 to 171 → `3881 passed in 496.21s`; files 172 to 256 → `3781 passed in 76.05s`; files 257 to 341 → `2508 passed, 3 warnings in 255.77s`. That is 10,170 in all, the bounded run's count. The 3 warnings are the network-guard smoke checks tripping the guard on purpose (`pytest_socket` `UserWarning`s) |
| `uv run --frozen ruff format --check .` | `2311 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 78 CLI command and API route handlers within 25 statements` |
| `uv run scripts/validate_specs.py` | `OK: 703 files, 41 epics, 640 tasks, 22 releases` |
| `scripts/docs_index.py --check-descriptions`, `scripts/check_links.py`, `scripts/check_command_blocks.py` | all OK |

## Which feeds serve older pages (from public documentation)

The PM asked for this check before the seed was built, from documentation, not live requests. A
subagent read third-party pages only: W3Techs' site profiles, WordPress's developer reference, trade
press and vendor pages. It fetched nothing from the outlets' own domains.

**WordPress feed paging.** WordPress's `WP_Query::get_posts` source, in the developer reference, sets
a feed's page size from `posts_per_rss` and keeps `paged` on for feeds. So `/feed/?paged=N` is page N of
the feed's posts, 10 a page by default. `WP::handle_404` answers 404 for a paged query that finds no
posts. Core Trac #13840 confirms that `/feed/?paged=n` works for the general feeds.
(developer.wordpress.org/reference/classes/wp_query/get_posts/,
developer.wordpress.org/reference/classes/wp/handle_404/)

| Outlet (first seven) | Platform, per public documentation | `?paged` expected |
|---|---|---|
| Defense One | Not WordPress: W3Techs lists no CMS; GovExec job copy describes a proprietary Django CMS | no (no documented paging) |
| Breaking Defense | WordPress on WP Engine (W3Techs) | yes |
| DefenseScoop | WordPress (W3Techs) | yes |
| War on the Rocks | WordPress on Kinsta (W3Techs) | yes |
| Just Security | WordPress (W3Techs) | yes |
| Wired | Condé Nast's own CMS, Copilot (Digiday 2017, Condé Nast's Copilot help page); off WordPress since about 2015 | no |
| MIT Technology Review | WordPress, hosted by Automattic, used headless behind a Vue/Node front end (W3Techs, a 2024 developer portfolio) | likely, not certain: the front end may serve `/feed/`. If it ignores `?paged`, the seed stops at the repeated page |

For the twenty added feeds, the PM's survey gave the paging. Seven are paged by `?paged`: The Defense
Post, CSET, Ars Technica, both Defense News feeds and Atlantic Council, plus The Intercept. The other
thirteen are unpaged. Lieber's feed is full, 999 entries, so it needs no paging. The Conversation pages
by `?page=N`, which this task does not read.

## The feed check for the PM's amendment (live, 2026-12-12)

Run from the worktree on the session's machine, as the amendment allowed. It printed counts and
statuses only. Candidates first:
`uv run python -m debate_core.integrations.discovery.feed_check --url <each of the 20>` →
`20 feeds checked, 0 failed`. Every candidate answered HTTP 200 with every entry dated, so all twenty
are configured and none is left out. Then
`uv run python -m debate_core.integrations.discovery.feed_check --feeds-dir config/feeds` →
`37 feeds checked, 0 failed`. The military AI rows:

```text
topic             publisher                          status    entries  dated  newest             url
military-ai       Defense One                        HTTP 200  23       23     2026-12-11T22:27Z  https://www.defenseone.com/rss/all/
military-ai       Breaking Defense                   HTTP 200  15       15     2026-12-12T02:01Z  https://breakingdefense.com/feed/
military-ai       DefenseScoop                       HTTP 200  10       10     2026-12-11T21:11Z  https://defensescoop.com/feed/
military-ai       War on the Rocks                   HTTP 200  100      100    2026-12-11T08:30Z  https://warontherocks.com/feed/
military-ai       Just Security                      HTTP 200  10       10     2026-12-11T22:14Z  https://www.justsecurity.org/feed/
military-ai       Wired                              HTTP 200  50       50     2026-12-12T13:00Z  https://www.wired.com/feed/rss
military-ai       MIT Technology Review              HTTP 200  10       10     2026-12-11T18:23Z  https://www.technologyreview.com/feed/
military-ai       The Defense Post                   HTTP 200  10       10     2026-12-12T17:22Z  https://thedefensepost.com/feed/
military-ai       The Guardian                       HTTP 200  20       20     2026-12-12T19:00Z  https://www.theguardian.com/technology/artificialintelligenceai/rss
military-ai       The Guardian                       HTTP 200  20       20     2026-12-10T05:00Z  https://www.theguardian.com/world/drones/rss
military-ai       Politico                           HTTP 200  30       30     2026-12-11T16:44Z  https://rss.politico.com/defense.xml
military-ai       CSET                               HTTP 200  10       10     2026-12-11T15:16Z  https://cset.georgetown.edu/feed/
military-ai       Ars Technica                       HTTP 200  20       20     2026-12-10T19:48Z  https://arstechnica.com/ai/feed/
military-ai       The Verge                          HTTP 200  10       10     2026-12-12T19:13Z  https://www.theverge.com/rss/ai-artificial-intelligence/index.xml
military-ai       South China Morning Post           HTTP 200  50       50     2026-12-12T16:24Z  https://www.scmp.com/rss/318199/feed
military-ai       The New York Times                 HTTP 200  56       56     2026-12-12T19:41Z  https://rss.nytimes.com/services/xml/rss/nyt/World.xml
military-ai       The New York Times                 HTTP 200  27       27     2026-12-12T10:01Z  https://rss.nytimes.com/services/xml/rss/nyt/Technology.xml
military-ai       Defense News                       HTTP 200  10       10     2026-12-11T15:37Z  https://www.defensenews.com/unmanned/feed/
military-ai       Defense News                       HTTP 200  10       10     2026-12-11T21:01Z  https://www.defensenews.com/feed/
military-ai       Foreign Affairs                    HTTP 200  20       20     2026-12-11T09:00Z  https://www.foreignaffairs.com/rss.xml
military-ai       Atlantic Council                   HTTP 200  100      100    2026-12-12T15:00Z  https://www.atlanticcouncil.org/feed/
military-ai       The Intercept                      HTTP 200  20       20     2026-12-11T21:17Z  https://theintercept.com/feed/
military-ai       Military.com                       HTTP 200  10       10     2026-12-12T14:57Z  https://www.military.com/feed/
military-ai       Business Insider                   HTTP 200  20       20     2026-12-12T20:17Z  https://feeds.businessinsider.com/custom/all
military-ai       Lieber Institute, Articles of War  HTTP 200  999      999    2026-12-11T19:35Z  https://lieber.westpoint.edu/feed/
military-ai       The Conversation                   HTTP 200  25       25     2026-12-11T13:16Z  https://theconversation.com/topics/artificial-intelligence-ai-90/articles.atom
military-ai       Responsible Statecraft             HTTP 200  30       30     2026-12-11T22:36Z  https://responsiblestatecraft.org/feeds/feed.rss
```

## The coach's seed run (ac3, 2026-12-13)

Run by the operator from the main checkout on `dev`, with the block under "Operator follow-ups". The
block printed only counts, days reached and stop reasons; these are its lines as pasted back.

* **`seed requests: 163`**: 139 feed pages plus 24 robots.txt reads, one for each of the 24 hosts in
  `military-ai.yaml`. That is fewer than the block's estimate of about 200.
* **3028 entries read, 1835 kept** across the 27 feeds. An entry older than 30 days is read but not kept.
* **All 12 paged feeds stopped at `reached_thirty_days`**, reaching 24 to 29 days. *Days reached* is the age
  of the oldest entry kept, so a feed that reached past the cutoff shows under 30. Paging took 124 of the
  139 pages; The Defense Post took 59. War on the Rocks reached 27 days from its first page alone
  (100 entries a page).
* **No row reads `repeated_page`, `page_refused`, `page_limit` or any failure**, so no `paging_parameter` was
  removed and none of the paged feeds ignores `?paged`.
* **Of the 15 unpaged feeds**, three already span a month in one read: The Guardian's second feed,
  Politico and the Lieber Institute (999 entries read, 21 kept). The other twelve start at 0 to 12 days
  and build from here. This includes Wired, The Verge and both New York Times feeds at 2 to 5 days.

| Feed | Paged | Pages | Read | Kept | Days reached | Stop |
|---|---|---:|---:|---:|---:|---|
| Defense One | no | 1 | 23 | 23 | 11 | `not_paged` |
| Breaking Defense | yes | 12 | 180 | 177 | 29 | `reached_thirty_days` |
| DefenseScoop | yes | 5 | 50 | 40 | 29 | `reached_thirty_days` |
| War on the Rocks | yes | 1 | 100 | 47 | 27 | `reached_thirty_days` |
| Just Security | yes | 12 | 120 | 115 | 29 | `reached_thirty_days` |
| Wired | no | 1 | 50 | 50 | 2 | `not_paged` |
| MIT Technology Review | yes | 7 | 70 | 64 | 27 | `reached_thirty_days` |
| The Defense Post | yes | 59 | 590 | 587 | 27 | `reached_thirty_days` |
| The Guardian | no | 1 | 20 | 20 | 3 | `not_paged` |
| The Guardian | no | 1 | 20 | 16 | 29 | `reached_thirty_days` |
| Politico | no | 1 | 30 | 14 | 26 | `reached_thirty_days` |
| CSET | yes | 2 | 20 | 15 | 29 | `reached_thirty_days` |
| Ars Technica | yes | 3 | 60 | 47 | 29 | `reached_thirty_days` |
| The Verge | no | 1 | 10 | 10 | 2 | `not_paged` |
| South China Morning Post | no | 1 | 50 | 50 | 5 | `not_paged` |
| The New York Times | no | 1 | 56 | 56 | 2 | `not_paged` |
| The New York Times | no | 1 | 25 | 25 | 5 | `not_paged` |
| Defense News | yes | 2 | 20 | 10 | 24 | `reached_thirty_days` |
| Defense News | yes | 15 | 150 | 146 | 29 | `reached_thirty_days` |
| Foreign Affairs | no | 1 | 20 | 20 | 12 | `not_paged` |
| Atlantic Council | yes | 2 | 200 | 130 | 28 | `reached_thirty_days` |
| The Intercept | yes | 4 | 80 | 67 | 29 | `reached_thirty_days` |
| Military.com | no | 1 | 10 | 10 | 1 | `not_paged` |
| Business Insider | no | 1 | 20 | 20 | 0 | `not_paged` |
| Lieber Institute, Articles of War | no | 1 | 999 | 21 | 27 | `reached_thirty_days` |
| The Conversation | no | 1 | 25 | 25 | 10 | `not_paged` |
| Responsible Statecraft | no | 1 | 30 | 30 | 11 | `not_paged` |

**The warm-up search** (`autonomous weapons`, topic `ld-2027-jan-feb-military-ai`, providers
`google_news,rss`): `search command: OK`, status `COMPLETE`, 16 results, all from `rss`. Both providers
read `ok … failed 0`. **`google_news` returned 0 results.** The printed lines cannot say why. The provider
drops a Google News item whose publisher URL it cannot resolve from the link or by headline, and drops
items outside the window. It logs `N of M items dropped … K resolved by headline`, but the block did not
print that line.

**The answer (2026-12-13).** The PM gave the coach a one-off block that ran the same search with
`google_news` alone and logging at INFO. It printed this line, from the dev data directory after the
seed:

```text
google_news: 97 of 100 items dropped, publisher URL not resolvable without asking Google; 3 resolved by headline in a configured publisher's feed
```

* **Google returned items**: 100 of them. The provider was not failing, and Google was not returning
  nothing.
* **97 were dropped as designed.** The line gives the reason: their publisher URL could not be resolved
  without asking Google. Their links are opaque Google News links, and the headline lookup found them in
  no configured publisher's feed. The provider never asks Google to resolve a link (t09), so those items
  cannot be cited.
* **3 resolved by headline**, so the headline match finds publisher entries. The line counts matches
  against the feed cache's last read and the thirty-day history together; it does not say which one
  supplied them.
* **The diagnostic did not print its result count** (its stdout went to `/dev/null`). Whether those 3
  passed the search window and the duplicate check is not shown. It was also a later run than the
  warm-up search, so Google's 100 items need not be the same ones. The warm-up's 0 fits three or fewer
  resolved items that all fell outside the window or matched an `rss` result's URL. This run cannot tell
  those apart.
* **What limits `google_news` here is coverage, not the history.** 97% of the items come from
  publishers or headlines the 27 configured feeds do not carry. More results would come from more
  feeds, or from resolving Google's links, which t09 ruled out. Either is the PM's call.

## Files changed

* `debate_core.integrations.discovery`: `feed_history.py` (new) holds the history store, the merge
  rules and the bounds. `feed_seed.py` (new) is the seed. `feeds.py` and `google_news_rss.py` read the
  history, and `feed_config.py` adds the optional `paging_parameter`.
* `debate_core.application.feed_history_seed` (new) holds the seed's summary and protocol, so the CLI
  imports no adapter (as `crs_catalog` does).
* `packages/debate_cli`: the `feeds seed` command, its registration, and the container. The container
  wires `FileFeedHistory` into both feed providers and builds the seed, and gains `feed_topics()`. The
  README has a new search-section paragraph.
* `config/feeds/military-ai.yaml`: `paging_parameter: paged` on twelve feeds, the twenty amendment
  feeds, and the header paragraphs. `config/feeds/README.md` documents the key.
* Tests:
  * `test_feeds.py` gains the history section.
  * `test_feed_seed.py` and `test_feeds_command.py` are new.
  * `test_feed_config.py` pins the feed set and the twelve paged feeds by URL.
  * Pins updated for the new command and modules: `test_bucket_mode_lock.py` (feeds seed never writes
    a bucket), `test_doctor.py` and `test_installation.py` (49 integrations; `feed_seed` needs httpx),
    and `test_container_factories.py` (topic values).
  * Hand-written fixtures in `fixtures/discovery/feeds/`.
* `tests/smoke/test_search_smoke.py`: two checks. The build carries `feeds seed`, which refuses an
  unknown topic before any request, and the bundled files page exactly the twelve feeds.
* `docs/runbooks/feed-history-seed.md` (new): the procedure after merge.
* The spec: a comment above `forbidden:` noting the PM's amendment.

## Deviations from the spec

* **Twenty feeds added to the military AI topic** (PM scope amendment of 2026-12-12, on the coach's
  word). The forbidden entry "Changing which feeds are configured" was lifted for exactly these twenty.
  Each was configured as given, with `review: awaiting_coach_review`, after the live feed check passed
  all twenty; none was left out. Defense News uses the redirect targets, as the amendment said.
  `?page=N` support for The Conversation was not added; it is seeded with its current read (follow-up
  below). The amendment is also noted as a comment in the spec.
* **The seed fetches each site's `/robots.txt`.** The description and the forbidden list say "nothing
  is fetched beyond the configured feed URLs and their paged forms". But "never past robots.txt" and
  "a seed request a robots.txt disallows" cannot be honoured without reading robots.txt. So the seed
  reads it once per site, before any feed request, under the same pace, and counts it in `requests`.
  I read the robots requirement as the governing one. If the PM disagrees, the alternative is a seed
  that cannot check robots at all, which the forbidden list rules out. Proposed amendment: "…beyond the
  configured feed URLs, their paged forms and each site's robots.txt". **Accepted by the PM
  (2026-12-12)**: the spec's description and forbidden entry now read so, under a PM-amendment comment.
* **The amendment's live feed check ran from the session**, as the amendment allowed ("run it yourself if
  your shell has network"). It printed counts and statuses only.

## Decisions and assumptions

* **Synced with dev on 2026-12-13** (`scripts/task sync`, after the PM's later review). The branch now
  sits on `c58082b`: v1-e07-t29 (`3aa06c3`) and the ROADMAP refresh. The rebase replayed every one of
  this branch's commits unchanged (`git range-diff` shows `=` on each), so their hashes changed, but not
  their content. For example, `cbd4842`, the commit the ac3 block's guard names, is now `b17b9f1`; the
  block had already run. The only file both sides changed is `tests/smoke/test_search_smoke.py`. Both
  sides' checks are in it: dev's copy is contained whole (0 lines removed, 46 added: this branch's two
  checks). The reruns by name and the affected set after the sync are under "Closing checks".
* **"Newest copy wins" means the copy from the latest read.** The rule holds even when that copy
  carries an older date or a corrected headline (pinned). One consequence: a Google News item that still
  carries a publisher's *old* headline no longer resolves by headline once the feed serves the corrected
  one.
* **The guid fallback is never needed.** The parser skips any entry without an absolute link, so every
  kept entry has one; the link is always the key, and no unreachable branch was written.
* **Undated entries age from the last read that served them**, since they cannot be pruned "by entry
  date"; a feed that keeps listing one keeps it.
* **A search matches the current read in full plus the kept history**, so an entry the feed still
  lists is found even past thirty days, as before this task. A feed that fails in a search is searched
  in its history alone; the answer stays partial, as before.
* **Size bound**: at most 3,000 entries and 4 MiB of JSON per feed, the newest kept, so the 27 military
  AI feeds stay under about 110 MiB in the worst case. The bound is per configured feed: a feed later
  removed from the config keeps its file (follow-up).
* **Pace**: one request at a time across the whole seed, which is stricter than one per host, with
  `http.per_host_interval_seconds` between any two requests (2 s on dev, 1 s by default). `Crawl-delay`
  is not read, as the article fetcher does not read it (`robots_rules.py`).
* **Extra stops beyond the spec's**, all toward fewer requests: a page that lists only links already
  read (a feed ignoring `?paged`) and a 100-page limit. Days reached is measured from the history after
  the seed, so it is at most 30.
* **The search's log line** `rss: N feeds read, U unchanged, F failed, M entries from earlier reads
  searched` replaces the old summary line (pins updated); the per-feed "x of y entries matched" now
  counts the searched entries.

## Operator follow-ups

**Done, 2026-12-13**: the operator ran this block, and its output is recorded under "The coach's seed
run". Kept below as it was run.

**ac3: the seed run, then the warm-up search** (expected runtime about 5 to 15 minutes; the coach's Mac).
Where: run it in a new terminal. It changes into the main checkout, which is on `dev` at `09bb460`;
dev's changes since this branch touch no config. It runs this worktree's code with
`uv run --frozen --project`, so the twenty new feeds and the `paging_parameter` keys come from the
worktree's `config/feeds/`. The keys and the dev profile come from the main checkout, as in t09's
smoke. It writes only the dev data directory: `feed_history/`, plus one stored search and the feed cache
from the search. It sends about 200 requests, one at a time, 2 seconds apart, to the 27 feeds, their
older pages and each site's robots.txt. It prints counts, days and stop reasons per feed, and the
search's provider counts, never a title or link. It refuses to run if a `DEBATE_` setting is left in the
shell, or if the worktree is not at the code under review (commit `cbd4842` or later, 27 feeds).

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e07-t28-feed-entries-kept-for-thirty-days
if env | grep -q '^DEBATE_'; then echo "Stop: a DEBATE_ setting is set in this shell. Open a new terminal and paste again."; elif ! git -C "$W" merge-base --is-ancestor cbd4842 HEAD || [ "$(grep -c '^  - url:' "$W/config/feeds/military-ai.yaml")" != 27 ]; then echo "Stop: the v1-e07-t28 worktree is not at the code under review. Send this line back."; else DEBATE_ENV=dev uv run --frozen --project "$W" debate-research --json feeds seed --topic military-ai | uv run --frozen --project "$W" python -c 'import json, sys
e = json.load(sys.stdin)
err = e.get("error")
if err:
    print("seed command:", err.get("code"), "-", err.get("message"))
else:
    d = e["data"]
    print("seed requests:", d["requests"])
    for f in d["feeds"]:
        print("%-34s paged %-3s pages %3d read %4d kept %4d days %4s  %s %s" % (f["publisher"], "yes" if f["paged"] else "no", f["pages"], f["entries_read"], f["entries_kept"], f["days_reached"], f["stop"], f["reason"] or ""))'; DEBATE_ENV=dev uv run --frozen --project "$W" debate-research --json search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --providers google_news,rss | uv run --frozen --project "$W" python -c 'import json, sys
e = json.load(sys.stdin)
err = e.get("error") or {}
d = e.get("data") or err.get("details") or {}
print("search command:", err.get("code", "OK"))
print("search status:", d.get("status"))
for p in d.get("providers", []):
    print(" ", p["provider"], p["outcome"], "queries", p["queries"], "failed", p["failed"], "results", p["results"])
r = d.get("results", [])
print("results:", len(r), "of which from google_news:", sum("google_news" in x.get("providers", []) for x in r))'; fi
```

**Success looks like**: a `seed requests:` line, then 27 feed rows. Most paged rows should read
`reached_thirty_days`, or `page_refused HTTP 404…` with the days they reached. Unpaged rows read
`not_paged`, or `reached_thirty_days` where one read already spans a month. The search lines should
read `search command: OK` (or `NO_RESULTS`), with `rss ok … failed 0` and `google_news ok … failed 0`.
A `repeated_page` row means that feed ignores `?paged`; I would then remove its `paging_parameter`.
Paste every printed line back, and the rows are recorded here for ac3.

**Checked offline first**: I ran the block's seed command from the worktree with `DEBATE_ENV=dev DEBATE_ALLOW_NETWORK=false` and a scratch data directory, so nothing was fetched and the dev store was not touched. It exits 1 with `seed command: CONFIGURATION_ERROR - this environment forbids outbound calls (allow_network is false), so the feed history cannot be seeded…`, and the block's printer reads that error. An unknown topic exits 2 with `USAGE_ERROR` before any request. I also checked the guards in this worktree: `cbd4842` is an ancestor of HEAD, `military-ai.yaml` has 27 `- url:` lines, and no `DEBATE_` setting was set. The live run itself is the coach's.

## Follow-up work

* **Resolved (2026-12-13): why the warm-up search's `google_news` returned 0.** The coach's diagnostic
  printed `google_news: 97 of 100 items dropped, publisher URL not resolvable without asking Google; 3
  resolved by headline in a configured publisher's feed`. Google returned items, and the headline match
  resolves some of them. The rest are Google News items whose publishers or headlines no configured
  feed carries (see "The coach's seed run"). Nothing here needs a fix. Whether to widen coverage is the
  PM's call.
* **`?page=N` paging for The Conversation** (E07): it serves older pages by `?page=N`. The seed already
  takes any parameter name, so this is probably `paging_parameter: page` on that feed, once its
  documentation confirms that page numbers start at 2. Left out of this task, as the PM directed.
* **A removed feed's history file stays** in `feed_history/` (at most 4 MiB). A prune of files for
  feeds no longer configured would bound the directory by the current config.
* **A shared read of the feeds within one search** (t09's option b) is still open. With the history,
  its value is smaller: Google News items now match thirty days of kept entries.
* **`config/feeds/README.md`** still says Google News is off on every topic (t09's note), and it is not
  updated here beyond the new key.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted. Plain `scripts/task pr` after the coach's seed run (ac3) is recorded here and the Goal is set
to `Succeeded`, then `scripts/task sync`, since dev moved with no overlap. If the seed cannot run
before the PR, the PR goes up with `--partial`, and ac3 is recorded on resume.

1. **Built as specified.** Each provider was red first (16 and 17 failures, all assertions). The history
   is deduplicated by link, pruned by date and bounded per feed. Both the `rss` provider and the Google
   News headline match read it within the search window. The seed reads robots.txt, sends one request
   at a time at the host's pace, stops at 30 days or at an empty, refused or repeated page, and
   reports per feed. Real feed text was not committed.
2. **The robots.txt deviation is accepted, with the proposed amendment.** Honouring robots.txt requires
   reading it, so the governing rule wins. The spec's description and forbidden entry are amended to
   say "the configured feed URLs, their paged forms and each site's robots.txt". The session commits
   that amendment with ac3.
3. **The twenty added feeds are accepted** under the PM scope amendment on the coach's word. All passed
   the live feed check, and each is `awaiting_coach_review` like the first seven. The paging survey
   was done from third-party documentation only, as asked, and a `repeated_page` stop guards a
   front-end that ignores `?paged`.
4. **The affected set:** about 91% reached with nothing failed, then stopped at the 600-second bound
   (agreement 10's second case). The pinned files the branch changed passed by name.
5. **Follow-ups for the PM to file:** `?page=N` paging for The Conversation, and the coach's review of
   all 27 feeds before promotion to main.


---

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-13 (later review, after ac3)

**Notes:**

Accepted. ac3 is recorded, the Goal is `Succeeded`, and the robots.txt amendment is in the spec. Plain
`scripts/task pr` after `scripts/task sync`.

1. **ac3 meets the criterion.** 163 requests, 27 rows, all twelve paged feeds `reached_thirty_days`
   (24 to 29 days), and no `repeated_page`, `page_refused` or failure row, so no `paging_parameter` comes
   out. The twelve unpaged feeds that start shallow build from here, as designed.
2. **The warm-up search's `google_news` 0 does not block the PR.** ac3 asks for the seed's counts and
   days, which are recorded. The headline match through the history is pinned by ac1's tests. Checked:
   the `google_news: N of M items dropped … K resolved by headline` line is a `logger.info`, and the CLI
   configures no logging handler, so the coach's block could never have printed it, with or without
   `--verbose`. The PM gave the coach a one-off block that prints it before Monday; the result goes to
   the follow-up below, not to this PR.
3. **Sync.** dev moved by v1-e07-t29 and the ROADMAP refresh. The only file both sides changed is
   `tests/smoke/test_search_smoke.py`; keep both sides' checks. After the sync, rerun by name
   `tests/smoke/test_search_smoke.py`, `test_feeds.py`, `test_feed_seed.py`, `test_feeds_command.py` and
   `packages/debate_core/tests/application/test_federated_search_articles.py`, then the affected set
   under the 600-second bound as agreement 10 says.
4. **Follow-ups for the PM to file** (with the earlier review's two): the CLI sends discovery `INFO`
   lines nowhere, so `--verbose` should write them to stderr (E07); why `google_news` returned 0, if the
   coach's diagnostic shows a resolving problem (E07); prune history files of feeds no longer configured
   (E07, P3); `config/feeds/README.md` still says Google News is off on every topic (E07, P3).
