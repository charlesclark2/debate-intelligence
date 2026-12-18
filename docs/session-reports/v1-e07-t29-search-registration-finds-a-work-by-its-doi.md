# Session report: v1-e07-t29-search-registration-finds-a-work-by-its-doi

| | |
|---|---|
| Task | `v1-e07-t29-search-registration-finds-a-work-by-its-doi` — A search result whose DOI an Article already carries is matched to that Article, not registered again under its URL |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t29-search-registration-finds-a-work-by-its-doi.yaml`](../../plan_specs/v1/e07-discovery-adapters/t29-search-registration-finds-a-work-by-its-doi.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t29-search-registration-finds-a-work-by-its-doi` |
| Session status | COMPLETE |

## Summary

`ArticleMatchingStage` no longer registers a second discovery-only Article for a work the store
already holds under another URL. For each ranked result it now offers two kinds of candidate, in
order: the Article under the result's canonical URL, then every Article carrying the result's
provider DOI (`ArticleRepository.list_by_identifier("doi", …)`, newest first). It picks among them
with the rule `ArticleService.retrieve` uses: the first candidate holding a publisher retrieval,
otherwise the first candidate. That rule now lives in one place,
`debate_core/application/article_lookup.py` (`article_holding_a_retrieval_first`), and both callers
use it. A result with no DOI, or with no Article carrying it, is registered as before. Nothing is
written to a matched Article, no two Articles are combined, and rank, scores, provider attribution
and the result's URL are unchanged.

**What the search output shows differently.** A matched result's row in the table shows the stored
Article's measured access in the Access column (for example `ACCESSIBLE` for a work fetched earlier at
the publisher's page) where it used to show `UNKNOWN` or `UNKNOWN (open access)`. In `--json`,
`article_id` and `access_status` are the stored Article's. `url`, `canonical_url`, `providers`, the
rank and every score are the result's own, as before. No key was added or removed. Because the
output changed, I added a smoke check to `tests/smoke/test_search_smoke.py` (working agreement 5).
That file is outside the spec's packages: see Deviations.

The affected set did not run to the end. The 600-second bound stopped it twice, on an intermittent
hang in the moto-backed bucket-mode lock tests that also happens on dev's own source. Up to the stop,
7,068 of its 7,119 fast tests had passed with no failure, and its slow tier passed when run alone. As
working agreement 10 allows, the rest is left to the PR's `ci`. *Checks before the report* gives the
details.

The PM should look first at Decision 1. When an Article under the result's own URL holds no
retrieval and another Article carrying the DOI does, the one holding the retrieval wins.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `search-registration-finds-a-work-by-its-doi` (Search matches by DOI) | Done | Red tests committed alone (`65e95a1`), then the shared rule and the stage (`51a606b`), the smoke check (`b82f09f`), and the docstring fix plus Goal phase (`a3eca0e`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a result whose DOI a stored Article carries is matched to it (the one holding a retrieval first), with no new registration; a result with no DOI or no match is registered as before; nothing user-supplied is merged and the ranking is unchanged; tests on recorded fixtures against the fake and SQLite, shown failing first | PASS | **Red** on commit `65e95a1` (tests only, stage unchanged): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_federated_search_articles.py packages/debate_cli/tests/test_search_command.py -q -n 0 -k doi --tb=line` → `15 failed, 10 passed`. Every failure is an `AssertionError`: the result named the newly registered `0ART…` instead of the stored Article (8 failures), the newer carrier (2), or the one holding a retrieval (2); the service outcome lacked the fetched Article (2); and the CLI row read `UNKNOWN` instead of `ACCESSIBLE` (1). The 10 passing cases cover behaviour that should not change: no DOI, no match, a DOI found only in stored text or a matching title, and the Article under the result's own URL. **Green** after `51a606b`: the same file pair `-k "doi or stored_results_through"` → `26 passed`. The whole stage file → `35 passed`. `test_article_service.py` (retrieve on the shared rule) → `96 passed`. Results come from the recorded Crossref body `fixtures/discovery/crossref/works_query.body.json`, mapped by the Crossref adapter, and the CLI test uses the recorded `fixtures/search/` bodies through the real container and SQLite. Each stage test runs on both `InMemoryArticleRepository` and `SqliteArticleRepository`. |
| Node criterion: `uv run pytest packages/debate_core/tests/application/test_federated_search_articles.py` | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_federated_search_articles.py -q` → `35 passed in 2.40s` (after the last code change, `a3eca0e`). |

### Mutants (scoped, five, each against the stage, CLI and article-service tests)

Each mutant was applied to the committed code, run with `-k "doi or lookup or stored_results_through"` over `test_federated_search_articles.py`, `test_search_command.py` and `test_article_service.py`, and restored with `git checkout HEAD --`. Every failure is an assertion. The first two counts come from a rerun with `-n 0`, because the first run's listing was cut at 12 lines.

| Mutant | Caught by |
|---|---|
| No DOI candidates (`if doi is not None:` → `if False:`) | 15 failures: 7 stage tests × fake and SQLite, and the CLI test |
| No retrieval preference (always the first candidate) | 12 failures: 3 stage tests and 3 `test_article_service.py` lookup tests, each × fake and SQLite |
| A user-supplied copy counts as a retrieval | `test_doi_text_a_user_supplied_is_never_moved_or_rewritten` ×2 and t08's `test_lookup_never_merges_user_supplied_text_into_another_article` ×2 |
| The Article under the result's URL short-circuits the DOI lookup | `test_doi_the_article_holding_a_retrieval_wins_over_one_an_earlier_search_registered_at_the_results_url` ×2 |
| The last candidate instead of the first when none holds a retrieval | 4 stage cases and 2 article-service cases |

The smoke check fails against the pre-task stage (`git checkout af3c8f0 --` on the stage module):
`AssertionError … ['Pricing carbon capture under production subsidies', 'UNKNOWN (open access)'] != [… 'ACCESSIBLE']`.
I restored the module from HEAD afterwards.

### Checks before the report

**The affected set did not run to the end: the 600-second bound stopped it, twice, on a hang that predates this branch.** The branch touches no shared test ground, so this is the second case in working agreement 10 where the run is left to the pull request's `ci`.

* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, after the last code change (`a3eca0e`) → `228 of 829 test files (27.5%) chosen in 31.3 s from 8 changed files`. The fast tier stopped at the bound (exit 124) at 93% with no failure and no error (all dots). Load was 8 at the start and rose to about 79 during the run, with other sessions' runs on the machine. I reran once when the load had fallen to 15. That run also stopped at the bound (exit 124), this time past 99%, again with no failure, while load fell to 9. The slow tier was not reached in either run.
* **Which test hangs.** I ran the same fast tier with `-v` (`.venv/bin/python scripts/hard_stop.py 600 .venv/bin/python -m pytest -n auto -m "not slow and not live" -v <the 228 files>`) and compared the finished test ids with the collected ones. Of 7,119 tests, 7,068 passed and none failed. One was still running at the bound: `packages/debate_cli/tests/bucket_mode/test_bucket_mode_lock.py::test_each_bucket_writing_command_is_refused_while_another_runner_holds_the_lock[caselist remove]`. The other 50 were queued behind it on the same worker (rest of `test_bucket_mode_lock.py`, `test_bucket_mode_login_hint_names_the_task_role.py`, `test_bucket_mode_openev_reimport.py`).
* **It predates this branch.** The selection's 27 `bucket_mode` files, run together (`-n auto`, 115 s bound), hang at the bound using about 1 s of CPU. With the three source files put back to the task's start commit `af3c8f0` (dev), they hang the same way. That stuck test passes alone in 3.4 s. `test_bucket_mode_lock.py` alone with `-n 0` hangs too, once after one failure and once at a different test (`test_move_run_home_is_refused_while_a_run_holds_the_lock_naming_it`) with no failure. So the hang is intermittent and moves between moto-backed lock tests. Their clock is pinned (`bucket_mode/conftest.py`), so it is not a wall-clock wait. None of these files reaches the code this branch changes except through the CLI's container. Follow-up work has the lead.
* **The slow tier alone, as `--slow` runs it.** I called `affected_tests.run_slow_tests` over the same 228 files, with a 300-second bound → 4 files (`test_docx_renderer.py`, `tests/integration/test_e2e_caselist.py`, `test_e2e_failures.py`, `test_e2e_research.py`), `12 passed in 4.57s`, `Slow tests: 4 test files, pytest exited 0 after 6 s; passed.` These include the end-to-end research searches that pin ranking (agreement 10's ranking grep).
* Every test file this branch changes, run whole: `test_search_command.py`, `test_federated_search_articles.py`, `test_article_service.py` and `tests/smoke/test_search_smoke.py` → `297 passed in 14.75s`.

* `.venv/bin/ruff format --check .` → `2307 files already formatted`; `.venv/bin/ruff check .` → `All checks passed!`
* `.venv/bin/pyright` (whole project, as CI runs it) → `0 errors, 0 warnings, 0 informations` (36 s)
* `.venv/bin/lint-imports` → `Contracts: 22 kept, 0 broken.`; `.venv/bin/python scripts/check_thin_handlers.py` → `OK: 77 CLI command and API route handlers within 25 statements`
* `uv run scripts/validate_specs.py` → `OK: 704 files, 41 epics, 641 tasks, 22 releases`

## Files changed

* `packages/debate_core/src/debate_core/application/article_lookup.py` (new): the shared choice,
  `article_holding_a_retrieval_first` and `holds_publisher_retrieval`.
* `packages/debate_core/src/debate_core/application/article_service.py`: `_find_article` calls the
  shared rule. Its candidate generator is unchanged.
* `packages/debate_core/src/debate_core/application/federated_search_articles.py`: the stage offers
  the canonical-URL Article, then the DOI carriers, to the shared rule. The module docstring has a new
  section, *A work found under another URL*.
* `packages/debate_core/tests/application/test_federated_search_articles.py`: 12 new tests, each run on
  both the fake and SQLite (24 cases), one of them through `FederatedSearchService` end to end.
* `packages/debate_cli/tests/test_search_command.py`: one CLI test through the real container and
  SQLite. It seeds a fetched Article carrying the first OpenAlex work's DOI and checks the row's
  Access, the JSON's `article_id`/`access_status`/`url`/`providers`, and that nothing is stored under
  the `doi.org` URL.
* `tests/smoke/test_search_smoke.py`: one smoke check, run by the build's own interpreter: the Crossref
  mapping, the stage over the SQLite adapter and the presenter, against the hand-written works body.
* The spec: Goal phase `Succeeded`.

## Deviations from the spec

* **A smoke check outside `constraints.packages`.** `tests/smoke/test_search_smoke.py` is not among the
  spec's packages (`debate_core.application`, `packages/debate_core/tests`, `packages/debate_cli/tests`).
  I added it because the PM's brief asked for one if the user-visible output changed, and working
  agreement 5 requires it. The smoke file is not shared test ground (`conftest.py`, the plugins and
  pyproject are untouched), so the affected set could still run. Proposed spec change: add `tests/smoke`
  to `constraints.packages`.

Nothing in `debate_core.integrations.discovery` or `config/feeds` was changed. The tests import the
Crossref adapter's `candidate_from_item` to map the recorded body, as other tests and smoke checks
already do.

## Decisions and assumptions

1. **The Article under the result's own URL is a candidate, not an automatic answer.** The spec says
   "before registering, look the result up by its DOI … preferring an Article that holds a publisher
   retrieval, as ArticleService.retrieve does", and the PM asked me to reuse retrieve's candidate rule.
   Retrieve's rule puts the canonical-URL Article first in the same candidate list as the DOI carriers,
   so I did the same. In practice:
   * When the Article under the result's URL holds a retrieval, or no candidate does, it answers as
     before. The test `…_answers_when_both_hold_a_retrieval` covers the first case and
     `…_answers_when_no_article_holds_a_retrieval` the second.
   * When it holds none and another DOI carrier does, the carrier wins. This is the case of a work an
     earlier search (before this task) registered at its `doi.org` URL and the coach later fetched at
     the publisher's page. The search then shows the fetched Article rather than the stale
     discovery-only one, which is what a `fetch` of the `doi.org` link would find.
   * The narrower reading would look up the DOI only when the canonical URL finds nothing. It would
     leave every duplicate registered before this task showing `UNKNOWN`. Changing to it is one
     `return` in `_candidates`, and the mutant table shows that exactly one test pins this choice.
2. **The DOI alone, not arXiv id or PMID.** Retrieve also looks up by arXiv id and PMID. The spec
   names the DOI throughout, so the stage asks by DOI only, and the docstring says so.
3. **"Nothing user-supplied is merged" means nothing is written or moved.** The stage never writes to
   a matched Article. An Article whose only snapshot is a user-supplied copy is still a candidate,
   exactly as in retrieve's rule (it counts as "the first" when nobody holds a retrieval). A user copy
   never counts as a retrieval, so an Article holding a publisher retrieval beats a newer one that
   holds only a user's copy. The test checks both Articles and their snapshots are unchanged. If the
   PM wants such Articles excluded from search matching altogether, that needs a filter on
   `USER_SUPPLIED` in `ArticleMatchingStage._candidates`, and retrieve would then disagree with search.
4. **Within one search, two results naming one Article.** The existing rule still applies: the second
   result stores no result row. The dedupe stage already merges two records with one DOI, so this can
   only happen when a result without a DOI sits at the URL of an Article that carries another result's
   DOI. Ranks are not renumbered, as before.
5. **Cost.** A result whose canonical-URL Article exists now costs one extra snapshot listing. A
   result with a DOI and no retrieval-holding URL Article costs one `list_by_identifier` call plus one
   listing per carrier. These are SQLite reads on a page of results.

## Operator follow-ups

None.

## Follow-up work

* **An intermittent hang in the moto-backed bucket-mode lock tests (E40, before this branch).**
  `packages/debate_cli/tests/bucket_mode/test_bucket_mode_lock.py` stalls with no CPU use on the
  operator's Mac (2026-12-12), alone with `-n 0` and inside the affected set. It reproduces on dev's
  source and stopped this branch's affected run at the 600-second bound twice. If CI's parts meet it
  too, the PR's `ci` will time out in that part rather than fail. Worth a task: run that file
  with `faulthandler_timeout` to get the stack of the stuck test.

* If the PM prefers the narrower reading in Decision 1 or the exclusion in Decision 3, each is a small
  change in `ArticleMatchingStage._candidates` with its tests already in place.
* Duplicates registered before this task stay stored as they are, because the spec forbids combining
  Articles. They are only bypassed when a retrieval-holding Article carries the same DOI. A clean-up
  that retires discovery-only duplicates would need a task of its own (E04).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr` after `scripts/task sync`. Dev moved with no
overlap with this branch's files.

1. **Built as specified,** with the candidate rule shared in `article_lookup.py`
   (`article_holding_a_retrieval_first`) rather than copied, as the PM asked. Rank, scores, URL and
   attribution are unchanged, and nothing is written to a matched Article.
2. **Decision 1 is ruled as built (the broad reading).** It is the same candidate list as retrieve's, so
   search and fetch agree, and duplicates registered before this task are bypassed whenever a fetched
   copy exists. That is what the coach needs on Monday.
3. **Decision 3 is ruled as built.** A user-copy-only Article stays a candidate but never counts as a
   retrieval, the same as retrieve. Excluding it would make search and fetch disagree.
4. **Decisions 2, 4 and 5 are accepted.** Matching by DOI only follows the spec.
5. **The smoke check in `tests/smoke` is accepted** (working agreement 5). No amendment is needed for a
   smoke file.
6. **The affected set** reached 7,068 of 7,119 fast tests with no failure, then stopped twice at the
   bound on the moto bucket-mode lock hang, which reproduces on dev. The slow tier passed alone. CI
   runs the rest.
7. **Follow-ups for the PM to file:** the intermittent hang in `test_bucket_mode_lock.py` (E40, P2,
   since it can stall CI parts and every session's affected set), and a clean-up of discovery-only
   duplicates (E04, P3).

