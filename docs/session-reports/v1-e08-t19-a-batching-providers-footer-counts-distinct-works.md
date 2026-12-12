# Session report: v1-e08-t19-a-batching-providers-footer-counts-distinct-works

| | |
|---|---|
| Task | `v1-e08-t19-a-batching-providers-footer-counts-distinct-works` — A batching provider's footer counts the distinct works it returned, not one per query |
| Spec | [`plan_specs/v1/e08-research-workflows/t19-a-batching-providers-footer-counts-distinct-works.yaml`](../../plan_specs/v1/e08-research-workflows/t19-a-batching-providers-footer-counts-distinct-works.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t19-a-batching-providers-footer-counts-distinct-works` |
| Session status | COMPLETE |

## Summary

A provider the fan-out asks several queries in one call (`asked_together`) is now counted, in the
footer and in the JSON's `providers[].results`, as the distinct works that call returned, not one per
query's record. The count moved out of the CLI presenter into `debate_core.application`
(`federated_search.results_returned`, and `Digest.results_returned` for `daily`, which adds each
search's count). `SearchOutcome` now carries the fan-out's `asked_together`. Each query's record, the
JSON's `provider_calls` and the ranking are unchanged. On the recorded politics DA link search the
footer read `openalex: ok, 15 results from 7 queries` and now reads `openalex: ok, 3 results from 7
queries`. **The feeds batch the same way as OpenAlex**: an entry that two queries of one search keep is
counted once. These are the only two `MultiQuerySearchProvider`s. **The JSON's per-provider `results`
changes meaning** for these two providers (below). The PM should look first at one existing pin this
changed, the asked-alone OpenAlex search: 21 became 3 (Decisions).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-batching-providers-footer-counts-disti` (Distinct works) | Done | Four commits: the count moved to `debate_core` with every pin unchanged (`78fa255`); red tests (`16475f4`); the rule, docs and a smoke check (`09e4a57`); one existing pin updated by hand (`64b5a61`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a batching provider's footer and JSON counts are its distinct works, with attributions and ranks unchanged, by tests on recorded fixtures shown failing first | PASS | Red at `16475f4`: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 0 -p no:cacheprovider --tb=line -q packages/debate_core/tests/application/test_batched_provider_result_counts.py <the two new search tests> <the new daily test>` → `6 failed, 1 passed`. Each failure is at the count, after each query's record was asserted unchanged: `{'openalex': 7} == {'openalex': 4}`, `{'rss': 3} == {'rss': 2}`, the Crossref contrast (`openalex` 7 against 4), `openalex: ok, 15 results from 7 queries` against `3 results`, JSON `results: 15` against `3`, and daily `results: 2` against `1`. The one that passed is the one-query control. Green at `09e4a57`: the same command → `7 passed in 1.44s`. |
| Node: Distinct works tests pass (`uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "footer or batch"`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests packages/debate_cli/tests -k "footer or batch" -q -p no:cacheprovider` at `09e4a57` → `71 passed in 59.36s`. |

**The tests** (expected values written by hand from the fixtures' READMEs and bodies):

* `packages/debate_core/tests/application/test_batched_provider_result_counts.py` runs the real adapters
  over recorded bodies, through the real registry and fan-out:
  * OpenAlex over `works_joined.body.json`, three queries in one request: 3 + 2 + 2 = 7 records, 4 works.
  * The feeds over `publisher_rss.xml`, with `Senate` and `subsidy`: the Senate panel's item answers
    both. 3 records, 2 entries.
  * Crossref, asked once per query, beside OpenAlex: its 5 + 5 + 5 = 15 is unchanged, and OpenAlex
    reads 4.
  * A one-query search (control): nothing is asked together, and OpenAlex reads 4.
* `packages/debate_cli/tests/test_search_command.py` runs the politics DA link search on the recorded
  bodies:
  * the footer reads `openalex: ok, 3 results from 7 queries` and `rss: ok, 1 result from 7 queries`;
  * the JSON's `providers` read 3 and 1;
  * `provider_calls` keep 3 and then 2 six times;
  * the ranked `(rank, title, providers)` equal the order the code gave before this task.
* `packages/debate_cli/tests/test_daily_command.py`, over a new fixture `courier_two_queries_one_item.xml`
  (README row added): one item kept by both `Senate Congress` and `Senate Republicans` of one
  politics × Senate search. The calls read 0, 1, 1 and 0; the providers entry reads 1; the Markdown
  shows `rss: ok, 1 result from 4 queries`.
* `tests/smoke/test_search_smoke.py::test_the_builds_footer_counts_a_batching_providers_distinct_works`:
  the build's own OpenAlex mapping, count and presenter over `works_joined.body.json` give
  `openalex: ok, 4 results from 3 queries`, a providers entry of 4 and calls of 3, 2 and 2. It failed
  with the per-query sum swapped back in (`1 failed`) and passed with the fix (`1 passed in 0.92s`).

**Mutants** (two, on `results_returned`, each restored byte-for-byte from a saved copy):

* Counting distinct works for every provider: caught only by the Crossref contrast (`crossref: 5` against
  15). That is why that test exists.
* Adding up a batching provider's records per query: caught by 5 of the 6 new tests that run the rule.
  The one-query control passes, as it should.

## Files changed

* `packages/debate_core/src/debate_core/application/federated_search.py`: `results_returned`, the rule,
  and its paragraph in the module's docs. `federated_search_types.py`: `SearchOutcome.asked_together`.
  `digest_service.py`: `Digest.results_returned`, each search's count added up.
* `packages/debate_cli/src/debate_cli/presenters/search_presenter.py` and `daily_presenter.py`:
  `provider_summaries`, `status_footer_lines` and `partial_message` take `debate_core`'s counts
  (`returned=`, required) instead of adding up `len(results)`. The footer section of the docs is updated.
* `packages/debate_cli/README.md`: what the footer's count and the JSON's `providers[].results` and
  `provider_calls[].results` now mean.
* Tests: the new core test file, three new CLI tests, one pin updated by hand, and the new daily fixture
  and its README row.
* `tests/smoke/test_search_smoke.py`: the new smoke check.

## Deviations from the spec

* `tests/smoke/test_search_smoke.py` is outside `constraints.packages`. The PM's note asked for the smoke
  check that reads the count to be updated. None read it (the smoke checks read `providers[]`'s
  `provider`, `outcome` and `reasons`, never `results`). Working agreement 5 asks a change to a
  user-facing surface to add a smoke check, so I added one. `packages/debate_cli/README.md` is in the
  package's directory, but it is not one of the listed packages' source either.
* No schema description covers the count. `packages/debate_core/schemas/search.schema.json` describes
  the stored `Search` and has no per-provider count, and no other schema describes `search`'s JSON
  envelope. Nothing was changed there.

## Decisions and assumptions

* **Which providers batch.** Exactly two implement `MultiQuerySearchProvider`
  (`grep -rn "def search_each" packages/*/src`): OpenAlex and the publisher feeds (`rss`). The
  resilience wrapper only passes the call through. Google News, Crossref, Semantic Scholar, the Federal
  Register, GovInfo and CRS are asked once per query.
  * The feeds batch the same way: one read, every query matched against it, and an entry two queries
    keep goes to both. So they are covered by the same rule, through `asked_together`, not by naming a
    provider.
  * The feeds never give an unmatched entry to every query, as OpenAlex does, so the overcount is
    smaller for them. In the recorded search and daily fixtures before this task, no entry answered two
    queries of one search, which is why the daily pins (`rss: ok, 3 results from 4 queries` and
    `5 results`) are unchanged.
* **The rule is per call, not per digest.** A batching provider is counted by the distinct results of
  its one call in a search. A daily digest adds up each search's count, as it adds up a per-query
  provider's calls. A work two different searches of a digest both returned counts once in each. The
  spec asks about a batching provider's queries, and merging across searches would be a different count
  from the one non-batching providers get.
* **What "distinct" compares.** The whole `CandidateResult` value (frozen, hashable). OpenAlex hands the
  same record to each query it attributes, and the feeds build each query's candidate from the same entry
  in the same way. So a record given to several queries compares equal, and two different records never
  merge. Nothing is merged by DOI or URL: that is the search's dedupe, and `results` is still counted
  before it.
* **The asked-alone OpenAlex search: 21 became 3** (`test_a_typed_query_with_an_open_parenthesis_asks_openalex_each_query_alone_and_says_so`,
  v1-e08-t20).
  * A typed query with an unbalanced parenthesis sends each of the seven queries to OpenAlex in a
    request of its own, but still inside one `search_each` call. So OpenAlex is in `asked_together`.
  * Every work answers every lone query, so the records hold 21 entries of three works, and the footer
    now says 3, the distinct works it returned.
  * I updated the pin by hand, with its reason in its docstring. If the PM would rather count lone
    requests per query, the rule needs to know which requests a call was split into, which the records
    do not carry. That would be a further change.
* **The JSON's per-provider `results` changes meaning** for OpenAlex and the feeds on a search of more
  than one query. It was the sum of every query's record; it is now the distinct works returned. For
  every other provider, and for any one-query search, it is unchanged. `provider_calls[].results` keeps
  its meaning (the works attributed to that query), so the per-query counts can add up to more than the
  provider's count. The README says so.
* **Ranking.** Nothing the rank stage reads changed. `asked_together` was already on the state, and is
  now copied to the outcome. The ranked order of the recorded politics DA link search is pinned against
  the order taken at `78fa255`, before the rule. That pin is the one expected value read from a run,
  because "unchanged" can only be measured against the code before the change.
* **The counting rule lives in `debate_core.application`**, per the forbidden entry "business logic in
  debate_cli". The presenters only pass the counts through. They now must be given counts: no default
  falls back to the per-query sum.

## Test runs before this report

* **The affected set is over two minutes, so it is left to the pull request's `ci` check** (working
  agreement 10). `uv run scripts/affected_tests.py` chose 287 of 827 test files (34.7%), in 26.9 s, from
  14 changed files. `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run --slow`
  was stopped at its limit at about 18% of the run. The machine's load average was 11 to 18 from other
  sessions. **One test failed before the stop**, at about 8%, and the quiet output does not name it. That
  run was at `09e4a57`, before `64b5a61` updated the asked-alone pin, which was failing then and is in
  the set. That pin is the likely cause, but this is not proven. At HEAD, every affected-set file that
  reads a footer, a `providers` entry or the count (18 files: the search, daily, CRS, presenter and
  search-within tests, the core federated search and ranking tests, the Crossref and Semantic Scholar
  adapter tests, `test_e2e_failures.py`, `test_cli_smoke.py` and `test_search_smoke.py`) →
  `970 passed in 20.44s`. The rest of the affected set is the pull request's `ci`.
* Within the bound, instead:
  * always-run list (`tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`,
    `test_container_factories.py`) plus `tests/smoke/test_search_smoke.py` → `401 passed in 24.16s`;
  * the CLI's presenter and command tests over what changed (`test_batch_report*.py`,
    `test_crs_command.py`, `test_daily_command.py`, `test_presenters_*.py`, `test_search_*.py`) →
    `297 passed in 10.76s`. The run before it found the asked-alone pin (`1 failed, 296 passed`), which
    `64b5a61` updates;
  * the 11 core application test files importing `federated_search`, `digest_service` or
    `SearchOutcome` → `744 passed in 4.58s`. The whole `packages/debate_core/tests/application`
    directory (149 files) did not finish in 115 s at that load, so it is CI's.
* **Slow tests that call search** (the PM's request):
  `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python scripts/ci_slow_tests.py --test-files <file listing tests/integration/test_e2e_research.py and tests/integration/test_e2e_failures.py> --junit … --summary …`
  → "Ran the slow tests of 2 chosen test files, with validate-dev's markers `slow and not live and not
  eval and not operator_data`. 11 passed." It took 6 s. The other slow files that mention search
  (`test_search_pages_in_chromium.py`, `test_evidence_search_scale.py` and the two SQLite search-index
  files) exercise the evidence index, not `search`'s federated search.
* `uv run --frozen ruff format --check .` → 2296 files already formatted. `uv run --frozen ruff check .`
  → all checks passed. `uv run --frozen pyright` over the whole project → 0 errors.
* `uv run --frozen lint-imports` → 22 kept, 0 broken. `uv run --frozen python scripts/check_thin_handlers.py`
  → 77 handlers within 25 statements.
* `uv run scripts/validate_specs.py` → OK: 702 files, 41 epics, 639 tasks, 22 releases.
* `uv run --frozen python scripts/check_command_blocks.py` → OK. `scripts/docs_index.py --check-descriptions`
  → OK. `scripts/check_links.py` → OK, 4165 links.

## Operator follow-ups

None. The affected set runs in the pull request's `ci` check.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr`. The branch is rebased on `origin/dev` at
b509c48 (#1012), the worktree is clean, and it has 6 commits.

1. **Built as specified.** It was red first (6 failed, the one-query control passed), and the rule
   lives in `debate_core.application`, so the presenters only pass counts through. Attributions,
   `provider_calls` and the ranked order are unchanged, the ranked order pinned against the
   pre-change code. The Crossref contrast test is what catches the "distinct for everyone" mutant,
   which makes it a good test.
2. **The feeds under the same rule: accepted.** They are the only other `MultiQuerySearchProvider`.
   Keying the rule on `asked_together` rather than a provider name is the right generality.
3. **Asked-alone OpenAlex, 21 to 3: accepted as the intended meaning.** The count is the distinct works
   a provider returned in one search. A query split into lone requests inside one call is still one
   provider answering one search, and 3 is the truthful number for the coach. Changing the pin by
   hand, with the reason in its docstring, is right. No follow-up.
4. **Per-digest rule (per search, summed): accepted.** It matches how non-batching providers are
   counted.
5. **Deviations accepted:** the smoke check (working agreement 5), the README, and no schema change,
   since no schema describes the envelope's count.
6. **The unnamed failure in the stopped affected-set run is acceptable to leave to CI.** It came before
   `64b5a61`, whose pin was failing then, and every file at HEAD that reads a footer, a providers
   entry or the count passes (970). If the PR's `ci` shows any other failure, it comes back to this
   task before merge.

