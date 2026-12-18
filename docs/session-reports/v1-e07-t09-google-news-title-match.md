# Session report: v1-e07-t09-google-news-title-match

| | |
|---|---|
| Task | `v1-e07-t09-google-news-title-match` — A Google News item resolved by its headline in a configured publisher's own feed |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t09-google-news-title-match.yaml`](../../plan_specs/v1/e07-discovery-adapters/t09-google-news-title-match.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t09-google-news-title-match` |
| Session status | COMPLETE: every criterion passes; ac5, the coach's live smoke, passed on its second run (2026-12-12), recorded under "Result" |

## Summary

The Google News provider has a second way to find an item's real article. When an item's link
cannot be decoded offline, its `<source url>` is on a configured publisher's site, and exactly one
entry in that publisher's feeds has the same headline, the item takes that entry's URL. Headlines are
normalized with dedupe's own `federated_dedupe.title_tokens`. The entries come from the feed cache,
which holds the publisher-feed provider's last read of each feed (the PM ruled for this, option (a),
on 2026-12-12). Google gets no request beyond the search feed, and publishers get none either. An item
matched in no feed is still dropped, and the log line counts both the dropped and the resolved.

Under the PM's scope amendment of 2026-12-12, the task also turns this on for the Blake Tournament, on
dev only. The dev profile enables `google_news`, `military-ai.yaml` turns Google News on, and seven
defense and tech outlet feeds are configured for the military AI topic, awaiting the coach's review.
Prod's profile is unchanged.

**What the PM and the coach should read first: the measured yield is small.** In a Google News search
recorded on 2026-12-12 (five military AI queries, 340 distinct items):

* **No item decodes offline.** Without the headline match, every one of the 340 is dropped.
* **Only DefenseScoop appears** among the ten outlets the PM named (2 items), and the headline match
  resolves 1 of those 2.
* **The feeds reach back only 2 to 4 days**, while 255 of the 340 items are older than 2 days. So the
  headline match can only resolve recent stories, from outlets Google actually lists.
* **The new feeds themselves match none of the five queries** in the four feed bodies saved that day
  (85 entries), because the rss provider needs every word of a query in a title or snippet. Only the
  single word "AI" matched, 8 entries.

**The PM's rulings on that report (2026-12-12)**: prod may read the military AI feeds, and the coach
reviews the feed table at this task's review, before any promotion to main. Per-profile feed lists are
follow-up work. Every dev search asking Google News and reading these feeds is accepted. In place of
v1-e07-t13's recorded live smoke, the coach runs a one-off live smoke (ac5). **It passed on its
second run** (the first stopped at startup and the PM ruled it does not count), so Google News stays on
for dev and the task is Succeeded. The main checkout was on
dev at `2ad6775`, without this change, so the PM ruled (option 2) that it runs before review: from the
main checkout, so the keys and settings come from there, with this worktree's code, through
`uv run --frozen --project <worktree>` as t12's recordings did. If it fails, `google_news.enabled` goes
back to `false` in `config/feeds/military-ai.yaml` and the dev profile keeps `google_news`.

So for Blake this change adds a handful of current-news results, not a stream. The section for the
coach has the table and the warm-up search. Under Follow-up work are the two changes that would
raise the yield: keeping a rolling history of feed entries, and feeds from the outlets Google
actually lists.

## For the coach: the proposed feeds, and one warm-up search

**Feeds proposed for `config/feeds/military-ai.yaml`.** Each feed URL was found on the outlet's own
home page in the operator's survey of 2026-12-12, then checked with the operator's feed check
(`python -m debate_core.integrations.discovery.feed_check --url ...`) the same day. The seven that
passed are configured with `review: awaiting_coach_review`; strike any row at review. The Google News
columns count items whose `<source url>` is on the outlet's site, in the recorded search described
below (340 items).

| Outlet | Feed URL, and where it was found | Feed check, 2026-12-12 | In the recorded Google News search | Resolved by headline | Configured |
|---|---|---|---|---|---|
| Defense One | `https://www.defenseone.com/rss/all/`, linked in the home page | HTTP 200, 23 entries, all dated, newest Dec 11 | 0 items | - | yes, awaiting review |
| Breaking Defense | `https://breakingdefense.com/feed/`, declared in the home page's head | HTTP 200, 15 entries, all dated, newest Dec 12 | 0 items | - | yes, awaiting review |
| DefenseScoop | `https://defensescoop.com/feed/`, declared in the home page's head | HTTP 200, 10 entries, all dated, newest Dec 11 | 2 items | 1 of 2 | yes, awaiting review |
| War on the Rocks | `https://warontherocks.com/feed/`, linked in the home page | HTTP 200, 100 entries, all dated, newest Dec 11 | 0 items | - | yes, awaiting review |
| Lawfare | none found: the home page refused the survey (HTTP 403) | not run | 0 items | - | no |
| Just Security | `https://www.justsecurity.org/feed/`, declared in the home page's head | HTTP 200, 10 entries, all dated, newest Dec 11 | 0 items | - | yes, awaiting review |
| The Register | none found: the home page links no feed | not run | 0 items | - | no |
| Wired | `https://www.wired.com/feed/rss`, declared in the home page's head (the whole site, not only AI) | HTTP 200, 50 entries, all dated, newest Dec 12 | 0 items (1 from WIRED Middle East, `wired.me`, another site) | - | yes, awaiting review |
| MIT Technology Review | `https://www.technologyreview.com/feed/`, linked in the home page | HTTP 200, 10 entries, all dated, newest Dec 11 | 0 items | - | yes, awaiting review |
| Bulletin of the Atomic Scientists | `https://thebulletin.org/home/feed/`, declared in the home page's head | HTTP 403, refused, twice | 0 items | - | no: a feed that refuses would mark searches partial |

Breaking Defense and DefenseScoop also declare a comments feed. Both answered with no entries, and
neither is proposed.

**The recorded Google News search.** The operator fetched Google News's RSS search on 2026-12-12 for
five queries: the topic preset ("artificial intelligence for offensive military operations"),
"military AI", "autonomous weapons", "military AI arms race" and "AI nuclear command and control". The
window was 2026-11-12 to 2026-12-13, in the US English edition, using the provider's own `search_url`.
That gave 340 distinct items from 249 sources. The sources with the most items were SCMP and Yahoo (8
each), then The Defense Post and Bloomberg (5), then Military.com, The Guardian, Business Insider,
The New York Times and the ICRC (4). Outlets already configured for other topics appear too: NPR (3),
The Hill (1) and PBS (1). The answers and the outlets' pages stay in the session's scratch folder,
outside the repository, because they carry real headlines and the repository's fixtures are
synthetic. The figures above were counted from them offline, with the shipped `PublisherHeadlines`.

**The warm-up search, before cutting on Monday.** On each machine that will search, run one military
AI search first. Any query will do:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai
```

That search reads every configured feed into the machine's feed cache, but its own Google News
results can't be matched by headline yet: the first search on an empty cache matches nothing. Every
search after it matches against the read made by the search before it, so keep searching on the same
machine. Feeds hold only their last 2 to 4 days, so warm up on the day of cutting, not days ahead.

**The one-off live smoke, before review** (ac5, the PM's rulings for v1-e07-t13's rule). This is one
military AI search on dev, run from the main checkout with this task worktree's code, and it takes
about a minute. It asks Google News and the publisher feeds only, and prints counts and outcomes,
never a title, link or snippet.

Where each part comes from:

* **The code, the feed files and the prompts** come from this worktree: `uv run --frozen --project`
  runs the worktree's environment, and the container reads `config/feeds/` from the checkout the code
  runs from.
* **The keys** come from the main checkout's `.env` and `~/.debate-research/dev.env`, because the
  command runs in the main checkout.
* **The profile** is the one place the block points away from the main checkout:
  `DEBATE_PROFILE_DIR` names this worktree's `config/profiles`. A profile is read from the checkout
  around the working folder, and the main checkout's `dev.toml` does not enable `google_news` yet. So
  without the pointer the search would report `google_news: not enabled in settings`, a false failure.
  `config show` run both ways from the main checkout showed it: without the pointer, the enabled list
  ends at `semantic_scholar`; with it, the list ends at `google_news`, and the keys still come from
  `dotenv:.env` and `user-env:~/.debate-research/dev.env`. The two `dev.toml` files differ only in that
  line and its comments, so the data directory is the same.
* **The routing file** is the main checkout's again. Every command validates the routing file at
  startup, even one that calls no model (`search` calls one only with `--expand-llm`, which the block
  does not pass). The main checkout's file gained `prompt_routes` at dev `b3a7fe6` (v1-e09-t12), which
  this branch's code did not know before the sync, and the coach's first run stopped there (see
  "Result"). The second block pointed `DEBATE_MODELS__ROUTING_FILE` at the worktree's file instead.
  The PM then had the branch synced onto dev (`fb7b64e`), so this branch reads `prompt_routes`; the
  main checkout's routing file is now byte-for-byte this branch's, and the block no longer overrides it.

The block refuses to run, with a plain message, if a `DEBATE_` setting is left in the shell, or if the
worktree is not at the code under review: the synced commit `a792625` or later (no commit from
before the sync passes), `google_news` in its dev profile,
and `enabled: true` in its `military-ai.yaml`. It stores one search and the feed cache in the dev data
directory, as any search does, so it also serves as the warm-up.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e07-t09-google-news-title-match
if env | grep -q '^DEBATE_'; then echo "Stop: a DEBATE_ setting is set in this shell. Open a new terminal and paste again."; elif ! git -C "$W" merge-base --is-ancestor a792625 HEAD || ! grep -q '^enabled = .*"google_news"' "$W/config/profiles/dev.toml" || ! grep -q '^  enabled: true' "$W/config/feeds/military-ai.yaml"; then echo "Stop: the v1-e07-t09 worktree is not at the code under review. Send this line back."; else DEBATE_ENV=dev DEBATE_PROFILE_DIR="$W/config/profiles" uv run --frozen --project "$W" debate-research --json search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --providers google_news,rss | uv run --frozen --project "$W" python -c 'import json, sys
e = json.load(sys.stdin)
err = e.get("error") or {}
d = e.get("data") or err.get("details") or {}
print("command:", err.get("code", "OK"))
print("search status:", d.get("status"))
for p in d.get("providers", []):
    print(" ", p["provider"], p["outcome"], "queries", p["queries"], "failed", p["failed"], "results", p["results"])
    if p["provider"] == "google_news" and p["outcome"] != "ok":
        print("    why:", "; ".join(p["reasons"]))
r = d.get("results", [])
print("results:", len(r), "of which from google_news:", sum("google_news" in x.get("providers", []) for x in r))'; fi
```

**It passes** when the line for `google_news` reads `ok`, with `failed 0` and at least one query, and
`command:` is `OK` or `NO_RESULTS`. Zero Google News results still passes: on a first search, with an
empty cache, no item resolves by headline. **It fails** on any other `google_news` outcome (its `why:`
line says what happened), or on any other `command:` code. **If it fails**, `google_news.enabled` goes
back to `false` in `config/feeds/military-ai.yaml`, in a commit of its own on this branch, with the pins
that follow it; the dev profile keeps `google_news`, because with no topic turning it on it sends
nothing. Paste the printed lines back so the result can be recorded here.

**Checked offline first.** The block was run as written, with `DEBATE_ALLOW_NETWORK=false` added to the
search, so the container refused before any request: it printed `command: CONFIGURATION_ERROR` and
`results: 0`, which is the printer's error path. A shell with `DEBATE_ENV` set stopped at the first
guard. A worktree failing the second guard stopped there, tried once with a commit that is not on this
branch and once with a `military-ai.yaml` that does not turn Google News on.

**Result:**

* **First run, 2026-12-12: stopped before the search, not a Google News result.** The coach's lines:
  `command: ROUTING_CONFIG_ERROR`, `search status: None`, `results: 0 of which from google_news: 0`.
  No provider line was printed, so no provider was asked. Reproduced offline (outbound calls forbidden),
  with the error's message added to the printer: `.../debate-intelligence/config/model_routing.dev.yaml
  is not a valid model-routing file: prompt_routes: Extra inputs are not permitted`. The main checkout
  had been pulled to dev at `b3a7fe6` after the block was checked (it was at `2ad6775`), and this
  branch's older code rejects the new key. A fault in the block's wiring, so `google_news.enabled` was
  not turned off; the PM is asked to confirm that reading. The block above now points the routing file
  at the worktree's; run offline the same way, it passes the routing check and stops only at the
  outbound-calls refusal, the last stop before a request, and `config show` in the same wiring reads the
  routing file from `env:DEBATE_MODELS__ROUTING_FILE` and ends the enabled list with `google_news`.
* **After the sync, re-checked offline** the same way (outbound calls forbidden): the block passes
  startup on the main checkout's own routing file and stops only at the outbound-calls refusal;
  `config show` in its wiring ends the enabled list with `google_news` and reads `models.routing_file`
  as `.../debate-intelligence/config/model_routing.dev.yaml`. A shell with a `DEBATE_` setting, and a
  worktree at a commit from before the sync, each stop at their guard.
* **Second run, 2026-12-12: PASS** (the PM's ruling: the first does not count; this one decides ac5
  and the revert rule). The coach's printed lines, after the search's two progress events
  (`searching`, then `searched` with `status COMPLETE`, `results 0`):

  ```text
  command: NO_RESULTS
  search status: COMPLETE
    google_news ok queries 1 failed 0 results 0
    rss ok queries 1 failed 0 results 0
  results: 0 of which from google_news: 0
  ```

  The `google_news` line reads `ok` with one query and `failed 0`, and `command:` is `NO_RESULTS`: the
  pass the rule names. Google News answered and its answer was read without a failure, so
  `google_news.enabled` stays `true` and nothing is reverted. What it does not show: **neither provider
  returned a result for "autonomous weapons"**. For `rss` that matches the survey above: the outlets'
  current entries matched none of the five military AI queries. For `google_news` the counts cannot say
  whether Google returned items that were all dropped or returned none, because the block prints counts
  only and the dropped count is in the log line. Either is consistent with a first search: the feed
  cache this search's `rss` filled is read by Google News only on the next one (the follow-up below).
  This run was also the warm-up. A second search on dev, while the feeds still hold today's entries,
  is the first that can resolve a headline. The survey suggests few will: most Google News items come
  from outlets with no configured feed.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `title-match` — Title match | Done | `PublisherHeadlines` in `google_news_rss.py`, wired into `GoogleNewsRssProvider.search`; three new feed fixtures; 24 new tests (7 functions, 18 of them cases of one rule test) and one updated log pin in `test_feeds.py` |
| Scope amendment of 2026-12-12 (no plan node; goal criteria ac2-ac4) | Done | Spec comment as its own commit (`ea3e811`); dev profile and `military-ai.yaml`; seven feeds proposed; profile, feed-list, doctor and search-footer pins; a smoke check |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — an item whose headline is in a configured publisher's fetched feed takes that entry's URL, and one in no feed is dropped and counted, by recorded fixtures shown failing first | PASS | **Red**, against a skeleton that matched nothing (commit `4dd3cd6`): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/discovery/test_feeds.py -q -p no:cacheprovider --tb=no -rf` → `10 failed, 102 passed` (22 new tests then; the two guard cases named under Mutants came after). Every failure is an assertion on the new behaviour or on the new log clause, none an import or collection error. **Green**, same command → `114 passed` (the 24 new tests and the 90 already there). The recording test `test_google_news_items_take_the_url_of_their_headline_in_the_publishers_own_feed` compares against `google_news_title_match.expected.json`, written by hand. `test_google_news_drops_and_counts_headlines_found_in_no_configured_feed` pins `google_news: 7 of 10 items dropped, publisher URL not resolvable without asking Google; 2 resolved by headline in a configured publisher's feed` |
| Node `title-match`: Feed tests pass (`uv run pytest packages/debate_core/tests/integrations/discovery/test_feeds.py`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/integrations/discovery/test_feeds.py` → `114 passed in 4.34s` |
| ac2 — dev only: the dev profile enables google_news and military-ai.yaml sets google_news.enabled true; prod unchanged | PASS | `test_the_committed_profiles_enable_the_smoke_passed_providers_semantic_scholar_last_and_no_credential` pins dev's list as the six before plus `google_news`, and prod's unchanged. `test_every_committed_feed_is_coach_reviewed_or_proposed_and_google_news_is_on_only_for_military_ai` pins Google News on for `military-ai` alone. In `test_search_command.py`, the committed-profile footers show `google_news: ok, 3 results` and a Google request on dev, and neither on prod. Doctor's committed-profile rows show "Google News no key needed" on dev only. The new smoke check `test_the_dev_build_enables_google_news_and_its_military_ai_topic_turns_it_on` passes. With `dev.toml` and `military-ai.yaml` put back to their earlier versions, the profile pin, the feed-list pin and the smoke check each fail for their reason (`3 failed, 57 passed`); restored, they pass |
| ac3 — the proposed defense and tech feeds as a table for the coach, each with its URL as found on the outlet's own page and whether it shows up in a recorded Google News military AI search; configured as proposed, awaiting review | PASS | The table above. The URLs come from the operator's survey (one GET per home page; declared `<link rel="alternate">` feeds, or feed links in the page body); the feed check is the operator's run of `feed_check --url` on 8 URLs (`8 feeds checked, 1 failed`, the Bulletin's 403); the Google columns are counted offline from the recorded search. `AWAITING_COACH_REVIEW_FEEDS` in `test_feed_config.py` pins the seven configured feeds and their review state |
| ac4 — a warm-up step for the coach | PASS | "The warm-up search, before cutting on Monday", above |
| ac5 — the coach's one-off live smoke (one military AI search on dev, from the main checkout with this worktree's code, counts only), its result recorded; `google_news.enabled: false` in military-ai.yaml if it fails | PASS | The coach's second run (2026-12-12, after the sync, from the main checkout with this worktree's code): `command: NO_RESULTS`, `search status: COMPLETE`, `google_news ok queries 1 failed 0 results 0`, `rss ok queries 1 failed 0 results 0`, `results: 0 of which from google_news: 0`. The pass rule's terms hold, so Google News stays on for dev. The first run stopped at startup on the main checkout's newer routing file (`ROUTING_CONFIG_ERROR`) before any provider was asked, and the PM ruled it does not count. Details, and what zero results means, under "Result" |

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

**Other checks, once, at the end:**

* `uv run --frozen pyright` (whole project) → `0 errors, 0 warnings, 0 informations`. The first run
  after the feed-list change found one error (a set typed without its review field). It was fixed in
  `7270743`.
* `uv run --frozen ruff check .` → `All checks passed!`; `uv run --frozen ruff format --check .` → `2298 files already formatted`.
* `uv run --frozen lint-imports` → `Contracts: 22 kept, 0 broken`; `scripts/check_thin_handlers.py` → `OK: 77 ... handlers within 25 statements`.
* `uv run scripts/validate_specs.py` → `OK: 702 files, 41 epics, 639 tasks, 22 releases`.
* **Slow tests**, through `scripts/ci_slow_tests.py` as CI's `slow-tests` job runs them: the slow
  tests that call search (`tests/integration/test_e2e_research.py`, `tests/integration/test_e2e_failures.py`)
  and every test file this branch changed → `11 passed in 5.33s` (only the two end-to-end files hold
  slow tests).
* **After the sync onto dev `fb7b64e`** (`scripts/task sync`, the PM's ruling; a clean rebase of
  17 commits, `git range-diff` showing every patch unchanged; the branch was never pushed, so the
  script pushed nothing; dev changed neither `pyproject.toml` nor `uv.lock`, and not this task's spec):
  * **The affected set, under working agreement 10's new rule**:
    `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → `284 of
    829 test files (34.3%) chosen in 25.0 s from 18 changed files`, `11 workers [8973 items]`, and the
    600-second bound stopped it (exit 124) with **8,801 of 8,973 tests reached (98%), 0 failed, 0
    errors, 5 skipped**; the slow part that follows was not reached. The machine's load average was
    about 20 over those minutes (other work on the Mac), against about 2.5 at the start. This is the
    second case the agreement leaves to the pull request's `ci`: a run the 600-second bound stops. The
    slow tests the bound kept it from reaching were run after the sync on their own, as CI's
    `slow-tests` job runs them: `scripts/ci_slow_tests.py` on every test file this branch changed plus
    `tests/integration/test_e2e_research.py` and `test_e2e_failures.py` → `11 tests, 0 failures, 0
    errors, 0 skipped` in 4.7 s (JUnit totals).
  * `ruff format --check .` → `2304 files already formatted`; `ruff check .` → `All checks passed!`;
    `pyright packages/debate_core packages/debate_cli` → `0 errors, 0 warnings, 0 informations`;
    `lint-imports` → `Contracts: 22 kept, 0 broken`; `check_thin_handlers.py` → OK;
    `validate_specs.py` → OK.
* **Before the sync, the affected set was left to the pull request's `ci` check** under the
  two-minute rule of the time. With the
  first part alone it was 140 files (5,986 tests) and was stopped at 115 seconds, with 3,096 passed
  and none failed. The dev profile and feed-list changes brought it to 282 files. Within the bound I
  ran:
  * the always-run list, the docs tests, the changed test directories, every CLI test that reads the
    committed dev profile or names Google News, `tests/config`, and the smoke files that read the
    dev profile's providers (`test_search_smoke.py`, `test_cli_smoke.py`, `test_daily_smoke.py`)
    → `2432 passed, 1 failed in 62.57s`. The failure was the doctor rows pin on dev, fixed in its own
    commit; `packages/debate_cli/tests/commands/` then → `578 passed`;
  * the remaining tests that load `config/profiles` (presenters, store, landscape, settings,
    `test_stamp_build.py`, `test_launchd_install.py`, `test_store_cli.py`) → `540 passed in 47.99s`.

## Files changed

* `packages/debate_core/src/debate_core/integrations/discovery/google_news_rss.py`: `PublisherHeadlines`,
  `headline` and `candidate_at`, the provider's second resolution route and its count in the log
  line, and the module docstring. `feed_config.py`: one docstring sentence.
* `packages/debate_core/tests/integrations/discovery/test_feeds.py` and
  `packages/debate_core/tests/fixtures/discovery/feeds/`: the headline-match tests and hand-written
  fixtures (`.example` hosts), and their README entries.
* `config/profiles/dev.toml`: `google_news` enabled last, with its comment. `config/feeds/military-ai.yaml`:
  Google News on, and the seven proposed feeds, each with its feed check in a comment.
* `packages/debate_core/tests/integrations/discovery/test_feed_config.py`,
  `packages/debate_cli/tests/test_config_command.py`, `packages/debate_cli/tests/commands/test_doctor_providers.py`,
  `packages/debate_cli/tests/test_search_command.py`: the committed-profile and committed-feed pins.
  The search test's fake network now answers Google's search URL with the hand-written Google answer,
  where before it served a publisher feed for every host.
* `tests/smoke/test_search_smoke.py`: the dev build's Google News smoke check.
* `plan_specs/.../t09-google-news-title-match.yaml`: the PM's ruling and amendment as a comment (its
  own commit), `constraints.packages` widened to the files the amendment names plus `tests/smoke`,
  ac2-ac4, and the phase.

## Deviations from the spec

* **"Already fetched for the same search" is the feed cache's last read** of each feed. In a search
  that runs both providers at once, that is usually the previous search's read. The PM ruled to keep
  this (option a, 2026-12-12). The warm-up step exists because of it.
* **The match is by site, not by host.** Google gives the outlet's home page (`www.npr.org`), while
  the feed is usually on another host (`feeds.npr.org`), so the match uses the registrable domain,
  the same site rule dedupe uses.
* **Google News is enabled on dev before its live smoke was recorded.** v1-e07-t13 forbade enabling
  a provider whose smoke had not passed, and `test_config_command.py` named the profile lists for that
  rule. The PM's amendment overrides it for dev; the profile comment and the pin's docstring say so.
  The surveyed Google search shows the endpoint answering, but the provider itself has not been run
  live through the CLI. **PM ruling, 2026-12-12**: the coach's one-off live smoke stands in for it
  (ac5), and a failure turns Google News back off on dev.
* **"Prod is unchanged" holds for Google News, not for the feeds.** The feed lists are shared by every
  profile, and prod enables `rss`, which reads every topic file's feeds on every search. **PM ruling,
  2026-12-12**: prod may read them, and the coach reviews the feed table at this task's review, before
  any promotion to main. Per-profile feed lists are follow-up work.
* **Every dev search asks Google News and reads the new feeds**, not just military AI ones. `search`
  reads every topic file (only `daily` reads its preset's topics), and a topic file turning Google
  News on turns it on for every search. An NHI search on dev now asks Google News too: the
  committed-profile NHI tests show it. **Accepted by the PM, 2026-12-12.**
* **The smoke check was added under the amendment.** The first report said none was needed, because
  no profile enabled Google News. The amendment changed that, and `tests/smoke` was added to
  `constraints.packages`.
* **One of my commits left tests red for a while.** `83f93cd` enabled Google News on dev before I had
  run the committed-profile search and doctor tests. `d404c16` and the doctor commit fixed them. Each
  commit's message says so.

## Decisions and assumptions

* **"Normalized as dedupe normalizes titles" means equal `title_tokens`**, imported, not copied.
  Dedupe's subtitle rule (`titles_agree`) is for two copies of one paper, so it is not used.
* **Exactly one entry or none**: a headline two entries share is not guessed. **Only the publisher's
  own article**: an entry on another site, at a front page, at the item's `<source url>` or on Google
  never matches.
* **The candidate keeps Google's fields** (title without the ` - Publisher` suffix, date, `<source>`
  name, item id); only the URL comes from the feed entry.
* **Google News goes last in dev's `enabled`**, so the other providers keep their order and their
  ranking ties.
* **What "found on the outlet's own page" admitted.** A `<link rel="alternate">` in the head, or a feed
  link in the page body (Defense One, War on the Rocks, MIT Technology Review). No URL was guessed or
  taken from memory. An outlet whose page gave none (The Register) or refused (Lawfare) is in the
  table as not found.
* **Whole-site feeds over section feeds.** Every proposed feed is the one the home page offers. The rss
  provider keeps only entries matching the query, so a broad feed costs reading time, not noise.
* **Real headlines stay out of the repository.** The survey's pages, feeds and Google answers are in
  the session's scratch folder, and the report gives counts and site names only.
* The model router, routing files and `cut` were not touched.

## Operator follow-ups

* None. The coach's live smoke (ac5) has run and passed. Before cutting on the day, run one military
  AI search on dev to fill the feed cache (the warm-up above).

## Follow-up work

* **This search's read instead of the last one** (option b, filed as the PM ruled): a task in E07 that
  has the container hand both providers one shared read of the publisher feeds, so a search's Google
  News items match the feeds that same search read, and no warm-up is needed.
* **A rolling history of feed entries** (E07, p2 if Blake matters): keep each feed's entries for the
  length of a search window (30 days), not only its last read. Feeds hold 2 to 4 days, while three
  quarters of the recorded Google News items are more than 2 days old, and over half more than a week. This is what would raise the
  headline match's yield, and the rss provider's too.
* **Feeds from the outlets Google actually lists** (the coach): The Defense Post, Military.com, the
  ICRC and others in the recorded search's top sources. Each would need the same survey and feed
  check.
* **Per-profile feed lists** (filed as the PM ruled, 2026-12-12): a topic's feeds, like its Google News
  switch, could then be read on dev without prod reading them. Today every profile reads every topic
  file's feeds.
* **`config/feeds/README.md`** still says Google News is off on every topic and does not mention the
  headline route. The file is outside this task's packages.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr` after `scripts/task sync`. Dev moved by #1015,
#1016 and #1017, and none of them touches this branch's files. The branch has 19 commits.

1. **Built as specified and as ruled.** It was red first (10 failed, all behaviour assertions). It
   reuses dedupe's `title_tokens`, not a copy, and reads the feed cache (option (a)). It sends no
   extra request to Google or to the publishers, and an unmatched item is still dropped and counted.
   The dev profile enables `google_news`, only `military-ai.yaml` turns it on, and prod's profile is
   unchanged. Each of those is pinned, and each pin fails when the change is put back.
2. **ac5: the coach's live smoke passed on its second run.** The first stopped at startup on the
   newer routing file and does not count, per the PM's ruling. Zero results on that query is a valid
   pass under the rule, which checks the provider's health (`ok`, `failed 0`), not the yield.
3. **The measured yield is reported honestly, and it is small.** No item decodes offline, the feeds
   reach back only 2 to 4 days, and only DefenseScoop of the named outlets appears. For Blake this
   adds a few current results, as the report says, and the warm-up search on the day of cutting is
   the right instruction.
4. **The feed table goes to the coach at this review.** The seven feeds are Defense One, Breaking
   Defense, DefenseScoop, War on the Rocks, Just Security, Wired and MIT Technology Review. Lawfare,
   The Register and the Bulletin were rightly left out. Any feed the coach strikes is removed in this
   branch before the PR, with `AWAITING_COACH_REVIEW_FEEDS` updated. The PM recommends keeping all
   seven, since the rss provider keeps only entries matching the query.
5. **The pre-report affected set** ran under the new agreement 10: 98% reached, 0 failed, then stopped
   at the 600-second bound. The rest is CI's, as the agreement allows.
6. **Follow-ups for the PM to file:**
   - a rolling feed-entry history, P2 after Blake, since it is what raises the yield for every news
     topic;
   - a shared read of the feeds within one search (option b);
   - per-profile feed lists;
   - feeds from the outlets Google actually lists, the coach's survey;
   - `config/feeds/README.md` brought up to date.

