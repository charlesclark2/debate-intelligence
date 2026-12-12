# Session report: v1-e07-t09-google-news-title-match

| | |
|---|---|
| Task | `v1-e07-t09-google-news-title-match` — A Google News item resolved by its headline in a configured publisher's own feed |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t09-google-news-title-match.yaml`](../../plan_specs/v1/e07-discovery-adapters/t09-google-news-title-match.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t09-google-news-title-match` |
| Session status | COMPLETE |

## Summary

The Google News provider now has a second way to find an item's real article. Before, it dropped
any item whose link it could not decode offline. Now, when the item's `<source url>` is on a
configured publisher's site and exactly one entry in that publisher's feeds has the same headline,
the item takes that entry's URL. Headlines are normalized with dedupe's own
`federated_dedupe.title_tokens`. Google gets no request beyond the search feed, and publishers
get none either: the entries come from the shared feed cache, where the publisher-feed provider
keeps its last read of each feed. An item matched in no feed is still dropped, and the log line now
also counts the items resolved by headline. **The PM should look first at Deviations**: in a
search that runs both providers at once, "already fetched for the same search" is usually the
previous search's read. **For Blake (Dec 19-21) this changes nothing**: Google News is off in every
topic file and in both the dev and prod profiles, and `military-ai.yaml` lists no publisher feeds.

**Before building, as the PM asked:**

* *Feeds a military AI search reads.* `military-ai.yaml` lists none. The rss provider reads every
  committed topic file's feeds on every search (the container passes it all of `config/feeds/`):
  politics.yaml's NPR, PBS NewsHour, Politico and The Hill, and health-insurance.yaml's KFF Health
  News, NPR, STAT, Healthcare Dive, KFF and The Hill's health care section. Google News is off in
  all three topic files and enabled in neither profile, so a military AI search asks Google News
  nothing. Whether those outlets appear in Google News items for the topic was not measured: that
  needs a live fetch, which is the operator's to run.
* *What a recorded fixture drops today.* `google_news_search.xml` drops 2 of its 5 items: its only
  current-format item ("Insurers file new rates", Example Herald, inside the window) and one whose
  decoded URL is Google's own. The new `google_news_title_match.xml` dropped 9 of 10 before this
  change. After it, with the two publisher feeds read, it drops 7 and resolves 2 by headline.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `title-match` — Title match | Done | `PublisherHeadlines` in `google_news_rss.py`, wired into `GoogleNewsRssProvider.search`; three new feed fixtures; 24 new tests (7 functions, 18 of them cases of one rule test) and one updated log pin in `test_feeds.py` |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — an item whose headline is in a configured publisher's fetched feed takes that entry's URL, and one in no feed is dropped and counted, by recorded fixtures shown failing first | PASS | **Red**, against a skeleton that matched nothing (commit `4dd3cd6`): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/discovery/test_feeds.py -q -p no:cacheprovider --tb=no -rf` → `10 failed, 102 passed` (22 new tests then; the two guard cases named under Mutants came after). Every failure is an assertion on the new behaviour or on the new log clause, none an import or collection error. **Green**, same command → `114 passed` (the 24 new tests and the 90 already there). The recording test `test_google_news_items_take_the_url_of_their_headline_in_the_publishers_own_feed` compares against `google_news_title_match.expected.json`, written by hand. `test_google_news_drops_and_counts_headlines_found_in_no_configured_feed` pins `google_news: 7 of 10 items dropped, publisher URL not resolvable without asking Google; 2 resolved by headline in a configured publisher's feed` |
| Node `title-match`: Feed tests pass (`uv run pytest packages/debate_core/tests/integrations/discovery/test_feeds.py`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/integrations/discovery/test_feeds.py` → `114 passed in 4.34s` |

**Forbidden entries.** *Any request to Google beyond the RSS search feed*: the recording tests
assert that the only request sent is the search URL. The provider sends no other request at all,
because it reads publisher feeds from the cache, and
`test_google_news_with_no_publisher_feed_read_yet_drops_every_undecodable_item` uses a transport
that refuses every other URL. *A `<source url>` as a candidate URL*: `url_for` matches on the source
URL and never returns it. Three cases cover it: an entry at the source URL, an entry at the site's
front page, and an entry at the bare site URL; each has its own mutant below. *Network or AWS access
in any test*: every test uses `httpx.MockTransport` or respx over hand-written fixtures.

**Mutants** (12, on `google_news_rss.py`, against `test_feeds.py` under `-n 0`; each applied
alone and the file restored from HEAD). All 12 were caught by failing assertions, never by an error:
off-site entries kept, front pages kept, Google-hosted entries kept, wordless headlines kept, the
first of several same headlines taken, the source-URL check removed, raw title instead of
`title_tokens`, Google's ` - Publisher` suffix kept, exact host instead of site, headline-resolved
items not counted, headline match switched off, and any publisher's feed instead of the item's own.
To make sure no guard was covered only by another one, I first added cases that only one guard
answers: a front page on a different host from the source URL, an entry at a source URL that has a
path, a configured Google News topic feed, and an entry with no words.

**Other checks, once, before this report:**

* `uv run --frozen pyright` (whole project, as CI runs it) → `0 errors, 0 warnings, 0 informations` (34 s).
* `uv run --frozen ruff check .` → `All checks passed!`; `uv run --frozen ruff format --check .` → `2298 files already formatted`.
* `uv run --frozen lint-imports` → `Contracts: 22 kept, 0 broken`; `scripts/check_thin_handlers.py` → `OK: 77 ... handlers within 25 statements`.
* `uv run scripts/validate_specs.py` → `OK: 702 files, 41 epics, 639 tasks, 22 releases`.
* The test directory of what changed: `packages/debate_core/tests/integrations/discovery` → `1314 passed in 3.62s`.
* **The slow tests that call search**, as the PM asked: `tests/integration/test_e2e_research.py` and
  `tests/integration/test_e2e_failures.py` (the only slow-marked files that run a search; the third
  match, the Lambda-image SQLite check, is left to validate-dev) through
  `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python scripts/ci_slow_tests.py --test-files <those two> --junit ... --summary ...`
  → `11 passed in 4.41s`.
* **The affected set did not fit in two minutes.** `uv run scripts/affected_tests.py --run --slow`
  chose 140 test files (5,986 tests) and was stopped at its 115-second limit. By then 3,096 had
  passed and none had failed. The import of `federated_dedupe` and `debate_core.retrieval` into
  the Google News module widens the set to the CLI. As agreement 10 says, the full set is left to
  the pull request's `ci` check, with no hand-off. Within the two minutes I ran the always-run list
  plus the CLI tests that name Google News (`tests/architecture/`, `tests/specs/`, the CLI's
  `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`, `test_search_command.py`,
  `test_installation.py`, `test_presenters_no_provider_hint_and_partial_message.py`,
  `commands/test_doctor.py`, `commands/test_doctor_providers.py`) → `636 passed in 39.83s`.

## Files changed

* `packages/debate_core/src/debate_core/integrations/discovery/google_news_rss.py`: `PublisherHeadlines`
  (read from the feed cache, `url_for` per item), `headline` and `candidate_at` split out of
  `candidate_from_item` (whose behaviour is unchanged), the provider's second resolution route and its
  count in the log line, and the module docstring.
* `packages/debate_core/src/debate_core/integrations/discovery/feed_config.py`: one docstring sentence on
  the two ways an item can now be resolved.
* `packages/debate_core/tests/integrations/discovery/test_feeds.py`: the new tests, and the existing log
  pin, which gains the `0 resolved by headline` clause.
* `packages/debate_core/tests/fixtures/discovery/feeds/`: `herald_rss.xml`, `bulletin_rss.xml`,
  `google_news_title_match.xml` and its `.json` recording and `.expected.json` (all written by hand,
  synthetic, `.example` hosts), and their README entries.
* `plan_specs/.../t09-google-news-title-match.yaml`: phase `Succeeded`.

## Deviations from the spec

* **"Already fetched for the same search" is the latest read of that feed, which in a search that
  asks both providers is usually the previous search's.** The two providers share only the feed
  cache, and the federated search runs them at the same time in one `TaskGroup`. Google News answers
  after one request, while the feed provider reads every configured feed four at a time, so Google
  News usually looks at the cache before this search's read has landed. It then matches against the
  feed provider's previous read (the CLI keeps it in `<data dir>/feeds/` between commands), and on a
  machine whose cache holds nothing it matches nothing. A stale read can only miss a headline newer
  than it; it cannot give a wrong URL, because every match is still the publisher's own entry with
  that headline. Two other designs would make it this search's read, and both reach outside this
  task's packages:
  * Google News waits for the feed provider's read, through one object the container hands both
    factories. That touches `debate_cli/container.py`, which is outside `constraints.packages`.
  * Google News fetches the matched publisher's feeds itself, conditionally, through the shared
    cache. That needs no container change, but it sends publishers requests the spec did not ask
    for: one per expanded query, because Google News answers each query separately.

  I took the cache read because it sends no request at all. The PM can rule to keep it, or file one
  of the other two.
* **The match is by site, not by host.** The spec says "an item's `<source url>` host is a
  configured publisher". Google gives the outlet's home page (`www.npr.org`), while the configured
  feed is usually on another host (`feeds.npr.org`, `rss.politico.com`), so exact hosts would almost
  never match. The match uses the registrable domain (`debate_core.retrieval.registrable_domain`, the
  same site rule dedupe uses), and every configured feed on that site counts as the publisher's own.
  That includes The Hill's two feeds.

## Decisions and assumptions

* **"Normalized as dedupe normalizes titles" means equal `title_tokens`**, the function dedupe
  normalizes with, imported, not copied. Dedupe's `titles_agree` also lets a title drop its subtitle.
  That rule is about two providers' copies of one paper, not about "the same headline", so it is not
  used here.
* **Exactly one entry or none.** When two entries on the site share the normalized headline at
  different links (live blogs, daily digests), the item is dropped rather than guessed. The same link
  listed in two of the publisher's feeds counts once.
* **Only the publisher's own article is taken.** An entry linking to another site (a syndicator), to
  a front page, to the item's own `<source url>`, or to Google is never a match, so the citation names
  the outlet it was read at.
* **The candidate keeps Google's fields** (its title without the ` - Publisher` suffix, its date, its
  `<source>` name as the publication, its item id). Only the URL comes from the feed entry, as the spec
  says.
* **Counting.** An item is "dropped" when neither route gives it a URL, as before, and "resolved by
  headline" only when it also makes a valid candidate. An item resolved and then outside the window is
  neither, as before. The log line keeps its first half word for word and adds `; N resolved by
  headline in a configured publisher's feed`, with counts only and never a title.
* **No smoke check.** The search output users see does not change. No committed profile enables
  `google_news` and no topic file turns it on, so a user's search output and exit codes are the same,
  and no smoke or integration test searches Google News. Working agreement 5 applies once a profile
  or topic turns Google News on, and that change is a config task of its own.
* The model router, routing files and `cut` were not touched, as the PM asked.

## Operator follow-ups

None. No live fetch was run. The question of whether NPR, PBS NewsHour, Politico or The Hill appear
in Google News items for the military AI topic is answered only by a live fetch. That hand-off is
offered under Follow-up work and needs the PM's word first.

## Follow-up work

* **For Blake, the code is not the blocker; the configuration is** (PM, coach). Google News can only
  help a military AI search when (1) `google_news` is in the dev profile's `providers.enabled`, (2)
  `military-ai.yaml` sets `google_news.enabled: true`, and (3) the publishers Google lists for the
  topic have configured feeds: defense and tech outlets such as Defense News, Breaking Defense or
  DefenseScoop, each added with `review: awaiting_coach_review` and its own feed check. Right now the
  only configured feeds are politics and health. Whether that is worth doing before Monday is the
  coach's call. Even with all three, only items whose headline is still in the publisher's feed
  resolve.
* **`config/feeds/README.md` lines 36-38** still say that most Google News items "are dropped and few
  results" come back. That is still broadly true, but it does not mention the headline route. The file
  is outside this task's packages; one sentence would fix it in whichever task next touches the
  topic files.
* **This search's read instead of the last one** (see Deviations), if the PM rules for it: a task in
  E07 that gives both factories a shared read of the publisher feeds through the container.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
