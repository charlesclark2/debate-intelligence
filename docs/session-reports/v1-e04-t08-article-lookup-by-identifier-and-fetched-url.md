# Session report: v1-e04-t08-article-lookup-by-identifier-and-fetched-url

| | |
|---|---|
| Task | `v1-e04-t08-article-lookup-by-identifier-and-fetched-url` — An Article found by its DOI and by a URL a snapshot was fetched from |
| Spec | [`plan_specs/v1/e04-article-retrieval/t08-article-lookup-by-identifier-and-fetched-url.yaml`](../../plan_specs/v1/e04-article-retrieval/t08-article-lookup-by-identifier-and-fetched-url.yaml) |
| Epic / release | `v1-e04-article-retrieval` / `v1.3` |
| Branch | `task/v1-e04-t08-article-lookup-by-identifier-and-fetched-url` |
| Session status | COMPLETE |

## Summary

`ArticleRepository` has two new lookups: `list_by_identifier(name, value)`, which returns every
article carrying that DOI, arXiv id or PMID, and `find_by_fetched_url(url)`, which finds the article
that a publisher snapshot fetched from that URL belongs to. The in-memory fake and the SQLite adapter
both implement them. The shared contract suite holds both to the same rules: 16 new contract
tests (20 cases, one test parametrized over the five identifier names) run against each. `ArticleService.retrieve` uses them before fetching and again after
rel=canonical, so:

* a short link whose page names another path as canonical is answered from the stored snapshot
  within the re-fetch age, and so is a tracking-parameter variant of the link;
* two URLs carrying one DOI give one Article, whether the second is answered from storage or
  fetched.

Read the **Decisions** section first. The PM's context was search results that give one work
under several URLs. To handle that, the service prefers whichever candidate article already holds
a publisher retrieval. A plain "canonical URL first" lookup would never reach the DOI, because a
search has already registered an Article under each result's URL. Nothing a user supplied is
merged, and no identifier is read from page text. Each of those rules has a test, and the test
fails when its rule is removed (13 mutants, all caught). No test uses the network or AWS.

The affected set (607 test files) was stopped by its 600-second bound at 94% of the fast tests,
with nothing failed, on a machine at load 35. Under agreement 10 that run goes to the pull
request's CI.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `article-lookups` — Article lookups | Done | Port and both adapters: commit `e80e835` (red), `a256313` (green). Docs: `a7ef8cc`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a short link whose rel=canonical is another path is not fetched again within the re-fetch age, and two URLs carrying one DOI give one Article, against every adapter and fake; tests shown failing first | PASS | **Red first.** The red run used commit `e80e835`, which has the port and stub adapters that return nothing: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_article_service.py packages/debate_core/tests/contracts/test_article_repository_contract.py -k "lookup or identifier or fetched_url" -q -p no:cacheprovider --tb=line -n 0` → `50 failed, 17 passed`. Every failure is an `AssertionError` or the expected `DID NOT RAISE ValueError`, none a crash. **Green** (commit `a256313`), same files without `-k` → `194 passed`. **Against every adapter and fake:** each `test_lookup_*` service test is parametrized `[in-memory]` and `[sqlite]` by the `repository` fixture. The contract tests run under both `TestInMemoryArticleRepository` and `TestSqliteArticleRepository`. The short-link half is `test_lookup_a_short_link_whose_rel_canonical_is_another_path_is_not_fetched_again_within_the_refetch_age`. The DOI half is `test_lookup_two_urls_carrying_one_doi_give_one_article` and `..._after_the_refetch_age`. |
| Node `article-lookups`: Article service tests pass (`uv run pytest packages/debate_core/tests/application/test_article_service.py`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/application/test_article_service.py` → `96 passed in 2.70s` |
| Forbidden: an identifier read from page text | Held | `test_lookup_never_takes_an_identifier_from_page_text[in-memory,sqlite]`: the page's text states the DOI, and so does its cross-site rel=canonical (refused). The page gets a new article with no identifiers. Mutant "identifiers read from the page text too" → caught. |
| Forbidden: merging a USER_SUPPLIED snapshot into another Article | Held | `test_lookup_never_merges_user_supplied_text_into_another_article[in-memory,sqlite]` covers the service. `test_find_by_fetched_url_never_matches_a_user_supplied_snapshot` covers both adapters. Mutants "user text attached to an article found by DOI" and "SQLite fetched-URL lookup matches user-supplied snapshots" → caught. |
| Forbidden: network or AWS access in any test | Held | The new tests use the fake fetcher and extractor, an in-memory repository and a SQLite file under `tmp_path`, and nothing else. |

**Mutants** (13, each run against the two test files above; the tree was restored with `git checkout HEAD --` after each):

| Mutant | Caught by |
|---|---|
| no preference for the article holding a retrieval | `..._search_registered_under_two_urls_...`, `..._holding_a_retrieval_wins_...`, `..._never_merges_user_supplied_...` (6 failed) |
| identifiers looked up before the canonical URL | `..._inputs_own_canonical_url_wins_...`, `..._search_registered_under_two_urls_...` (4 failed) |
| no identifier lookup after rel=canonical | `..._by_doi_after_rel_canonical_...`, both `..._two_urls_carrying_one_doi_...`, `..._search_registered_article_is_filled_...` (8 failed) |
| no fetched-URL lookup before the fetch | both short-link tests (4 failed) |
| fetched-URL lookup by the fetch target only, not its canonical form | `..._tracking_variant_of_the_short_link_...` (2 failed) |
| identifiers read from the page text too | `..._never_takes_an_identifier_from_page_text` (2 failed) |
| new snapshot named by the identity key, not its article's | `..._after_the_refetch_age`, `..._search_registered_article_is_filled_...` (4 failed) |
| a failure recorded under the key's own article (t05's rule) | `..._failure_of_the_second_url_is_recorded_on_the_one_article` (2 failed) |
| user text attached to an article found by DOI | `..._never_merges_user_supplied_...` (2 failed) |
| SQLite fetched-URL lookup matches user-supplied snapshots | `test_find_by_fetched_url_never_matches_a_user_supplied_snapshot` (1 failed) |
| fake fetched-URL lookup ignores a pre-t10 snapshot's canonical URL | `test_find_by_fetched_url_reads_a_snapshot_stored_before_retrieved_urls_by_its_canonical_url` (1 failed) |
| SQLite fetched-URL lookup ignores a pre-t10 snapshot's canonical URL | same test (1 failed) |
| fake identifier lookup in insertion order | `test_list_by_identifier_returns_every_match_newest_created_first` (1 failed) |

**Before the report:**

* **Affected set: stopped by the 600-second bound, so it goes to the pull request's CI**
  (agreement 10's second case; the branch touches no shared test ground). Command:
  `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, after
  the last code change (commit `a7ef8cc`; only this report changed after it). It chose 607 test
  files, 17,534 tests across 11 xdist workers, because `application/ports/persistence.py` is
  imported almost everywhere. It reached 94% of the fast tests: **16,663 passed, 0 failed, 0
  errors, 0 skipped** when `hard_stop` stopped it at 10:00.4 (exit 124). The slow-test phase never
  started. The machine's load average was 34.8 to 37.3 during the run (another session's work), so
  the run was CPU-starved; this branch's own test files hold no slow tests. Nothing failed, so
  there was nothing to rerun by name.
* `uv run ruff format --check .` → `2304 files already formatted`; `uv run ruff check .` → `All
  checks passed!`
* `uv run pyright` (whole project, as CI) → `0 errors, 0 warnings, 0 informations` (34.7 s)
* `uv run lint-imports` → `Contracts: 22 kept, 0 broken.`;
  `uv run --frozen python scripts/check_thin_handlers.py` → `OK: 77 CLI command and API route
  handlers within 25 statements`
* `uv run scripts/validate_specs.py` → `OK: 702 files, 41 epics, 639 tasks, 22 releases`; with `--require-succeeded v1-e04-t08-article-lookup-by-identifier-and-fetched-url` it passes

## Files changed

* `packages/debate_core/src/debate_core/application/ports/persistence.py`: the port gains
  `list_by_identifier` and `find_by_fetched_url`, plus `ArticleIdentifierName` and
  `ARTICLE_IDENTIFIER_NAMES` (the `ArticleIdentifiers` field names, DOI first).
* `packages/debate_core/src/debate_core/testing/fakes/persistence.py` and
  `packages/debate_core/src/debate_core/integrations/local/sqlite_repos.py`: both implementations.
* `packages/debate_core/src/debate_core/application/article_service.py`: `retrieve` finds the
  article through the new lookups (`_find_article`), and the module docstring has a new section,
  *Finding the article*.
* `packages/debate_core/src/debate_core/testing/contracts/repositories.py` and `README.md`: 16
  contract tests for the two lookups, and the rules they hold.
* `packages/debate_core/tests/application/test_article_service.py`: 13 `test_lookup_*` tests, each
  run against the fake and against SQLite (26 cases). `build_world` accepts an article repository.

## Deviations from the spec

None. Two readings of the spec are in the next section for the PM to confirm.

## Decisions and assumptions

1. **The order of the lookups, and which candidate wins.** For a URL, the candidates come in this
   order:
   1. the article under its canonical URL;
   2. every article carrying an identifier the URLs state: DOI first, then arXiv id and PMID,
      newest created first;
   3. before the fetch only, the article of the newest publisher snapshot fetched from the URL.

   The first candidate that already holds a publisher retrieval is the one used. When none does,
   the first candidate is used, and when there is none, a new article is made. I read "DOI first"
   as precedence among identifiers. The input's own canonical URL still comes before them (pinned
   by `test_lookup_the_inputs_own_canonical_url_wins_over_another_article_carrying_its_doi`).

   The preference is needed because the federated search stage registers a discovery-only
   Article (access UNKNOWN, provider DOI) under every result's canonical URL. Without it, the
   coach's flow would never reach the DOI: two results for one work, cut from both links. The
   second link would find its own discovery article by canonical URL, fetch, and store the work a
   second time. With the preference, the second link is answered from the first link's article,
   and its discovery article stays as the search stored it
   (`test_lookup_a_work_a_search_registered_under_two_urls_is_retrieved_into_one_article`).
2. **`list_by_identifier` returns every match**, not one. Nothing makes a DOI unique (see 1), and
   a "newest wins" single answer would let every new search registration hide the article that
   holds the snapshots.
3. **Identifiers come only from URLs**: the URL as given, the URL fetched, the URL that answered,
   and the identity key (a rel=canonical that was accepted, so same-site). This is the same set t05
   already stored on the article, so what is looked up and what is stored agree. The page's text,
   its metadata hints and a refused rel=canonical are never used. Identifiers already stored on a
   found article, including a search provider's DOI, are matched, but never used to look further.
4. **"Nothing a user supplied is merged."** `ingest_user_text` and `user_supplied_copy` keep the
   canonical-URL lookup alone, so user text for a URL is never stored under the article another
   URL with the same DOI belongs to. The fetched-URL lookup never matches a USER_SUPPLIED snapshot.
   No two stored articles are ever combined; the lookups only choose which one a new retrieval
   joins. **For the PM:** a publisher retrieval can still join an article that a user's text
   created, if that article carries the DOI and no other article holds a retrieval. That was
   already true for the same URL in t05, and the user's snapshot does not move. If "nothing a user
   supplied" should also keep such articles out of identifier lookups, that is a small change.
5. **An outcome lands on the article found, failures included.** A refused fetch of a second URL
   carrying the DOI records its status on the work's article, as t05 does for one URL ("most
   recent retrieval outcome"). It does not make a second Article. The outcome's `canonical_url` is
   now always the found article's own, and a new snapshot is named by it (v1-e04-t10's rule). For
   an article found by DOI, that is the URL it was first stored under, not this retrieval's
   identity key.
6. **A fetched URL is the snapshot's `retrieved_url`.** A publisher snapshot stored before
   v1-e04-t10 has no `retrieved_url`, and its `canonical_url` held the URL that answered (the
   field's own description), so that is its fetched URL. Before the fetch, the service looks up
   both the URL it will fetch and its canonical form, which catches a tracking variant of the link.
7. **No SQLite migration.** Both SQLite lookups read the stored JSON documents with
   `json_extract`. A migration would add indexed columns, but a database at a newer schema version
   no longer opens in an older build (`sqlite_db`'s version check), and the operator's installed
   build shares the data directory. Measured on this Mac with a scratch script (20,000 articles, a
   third with a DOI, and 5,000 snapshots): `list_by_identifier` took a median 19.9 ms,
   `find_by_fetched_url` 6.4 ms, and the indexed `find_by_canonical_url` under 0.1 ms. These
   lookups run only when the canonical URL finds no article holding a retrieval. An identifier
   lookup also needs the URL to state an identifier.
8. **A redirecting short link is still fetched every time.** The snapshot records the URL it
   landed on, not the link, and `SourceSnapshot` has no field for the URL requested.
   `debate_core.domain` is not in this task's packages. Only a link that answers in place and names
   its canonical (the spec's case) is found by its fetched URL. This is a follow-up below.
9. **No smoke-check change.** No CLI command, route or output field changed. `fetch` and `cut`
   fetch less often and store less often.

## Operator follow-ups

None.

## Follow-up work

* **A redirecting short link** (`bit.ly`-style, or a news aggregator's link) is still fetched on
  every call. Fixing it needs the requested or fetch URL stored on the snapshot: a `SourceSnapshot`
  field and a lookup by it (E04, a domain change).
* **Search registration still dedupes by canonical URL only.** `ArticleMatchingStage`
  (`federated_search_articles.py`) registers a discovery-only Article per result URL even when an
  Article with the result's DOI exists. Retrieval now works around it (decision 1), but one work
  still lists as two search results across searches. Using `list_by_identifier` there is a small
  change for the discovery epic. I left it alone: it is outside this task's scope, and v1-e07-t09
  is changing discovery now.
* **Indexed lookups**, if the article table grows past about 100,000 rows: a migration adding
  indexed `doi` and fetched-URL columns, once a schema bump is acceptable across installed builds.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr`. The branch is rebased on `origin/dev` at 8cc290f,
the worktree is clean, and it has 5 commits.

1. **Built as specified,** against the fake and SQLite through the shared contract suite. It was red
   first (50 failed, all assertions), and 13 mutants were caught. Both forbidden entries are held,
   each by a test that fails without its rule.
2. **Decision 1, preferring the candidate that already holds a publisher retrieval, is accepted** and
   is the key insight. Without it, the search's discovery-only articles would hide the DOI, and the
   coach's two-links-one-work case would fetch twice. The input's own canonical URL still wins, and
   that is pinned.
3. **Decision 4 is ruled as built.** A publisher retrieval may join an article that a user's text
   created, when that article carries the DOI and no other holds a retrieval. That is t05's rule for
   one URL extended to its DOI. The user's snapshot neither moves nor merges, and the publisher copy
   is the better-attested one. No change.
4. **Decisions 2, 3 and 5 to 9 are accepted.** Decision 7 in particular: no migration, because a
   schema bump would lock out the installed build sharing the data directory, and the measured
   unindexed lookups (20 ms and 6 ms) run only on the slower path.
5. **The affected set:** 94% reached with 0 failed, then stopped at the 600-second bound under load 35.
   That is agreement 10's second case, so CI runs the rest.
6. **Follow-ups for the PM to file:**
   - the snapshot recording the requested URL, so redirecting short links are found (E04, domain);
   - search registration deduping by DOI through `list_by_identifier` (E07, after v1-e07-t09
     merges);
   - indexed lookups past about 100,000 articles.

