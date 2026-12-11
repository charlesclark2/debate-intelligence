# Session report: v1-e08-t13-topic-expansion-fallback-and-templates-per-pair

| | |
|---|---|
| Task | `v1-e08-t13-topic-expansion-fallback-and-templates-per-pair` — An expansion on a topic only a feed file names falls back cleanly, and a pair's templates are capped |
| Spec | [`plan_specs/v1/e08-research-workflows/t13-topic-expansion-fallback-and-templates-per-pair.yaml`](../../plan_specs/v1/e08-research-workflows/t13-topic-expansion-fallback-and-templates-per-pair.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t13-topic-expansion-fallback-and-templates-per-pair` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Both parts are built, red first, and the Goal is `Succeeded`.

1. **The topic fallback.** `search --topic` takes every id a feed file's `search_topics` names, but with
   `--argument` the expansion refused an id that is not a taxonomy preset (exit 2). It now expands
   without a preset: `{topic}` is the query, or the topic the request gives. The expansion's `warning`
   says so, and the CLI prints it. The search's topic gate still refuses an id nobody configured. The
   military AI topic is a preset that `config/feeds/military-ai.yaml` also names; it expands exactly as
   before, with the coach's `{topic}` and no warning, and new tests at the core and the CLI confirm it.
2. **The cap.** `MAX_TEMPLATES_PER_PAIR` is 11, the PM's ruling Q1 of 2026-12-11. It is the largest pair
   today, the coach's 11 impacts for precision and just war. A pair over it fails validation with a
   message naming the pair and the cap. It replaces the per-pair check against `MAX_QUERIES_PER_SEARCH`
   (ruling Q4); 42 stays the cap on a DA's link search. No template changed.

**Look first at** the measured not-asked counts below. Crossref without a contact email, and Semantic
Scholar keyed or not, never ask templates 10 and 11 of that pair, even on a fast night. A cap of 9
(option C) is filed under Follow-up work for after Blake.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `topic-expansion-fallback-and-templates-p` (Expansion fallback and cap) | DONE | Fallback: tests `aa7e85f` (red), code `3b49414`. Spec amendment `51fd32d` (ruling Q2). Cap: tests `94620c9` (red, against the constant with no check), code `2232176`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, first half: a topic only a feed file names expands with the query in place of `{topic}` and says so, by tests shown failing first | PASS | Red: `pytest test_query_expansion.py -k "feed_file or military_ai_topic or preset_says_nothing or refuses_an_unknown_choice" -n 0`, before the change: **4 failed, 4 passed**. Each failure was `UnknownExpansionChoice: unknown topic 'pf-2027-feed-only-topic'` at `query_expansion.py:283`, the refusal this task removes. The 4 that passed are the military AI regression guard, the no-warning cases and the two remaining refusal cases. CLI red, with the pre-change `query_expansion.py` restored from git for the run (my copy put back byte-identical, `cmp`): `-k "feed_file_names or says_nothing_of_a_preset"` gave **1 failed** (exit 2 `USAGE_ERROR`, not 0) and 1 passed (military AI). Green: `test_query_expansion.py` + `test_search_command.py` **331 passed**. |
| ac1, second half: a taxonomy with more than the cap of templates on one pair fails validation naming it, by tests shown failing first | PASS | Red, against a refuse-nothing skeleton (`MAX_TEMPLATES_PER_PAIR = 11` set, no check): `-k "cap or largest_pair or largest_da_link_search" -n 0` gave **2 failed, 9 passed**. Both failures were `DID NOT RAISE InvalidArgumentTaxonomy` at the assertion: 12 templates pass the old 42 check. Green: the message is exactly `test taxonomy: Value error, test-da/uniqueness has 12 templates; a pair has at most 11 (MAX_TEMPLATES_PER_PAIR)` (and the same for `test-framework/answers`). The cap of 11 loads, and the committed taxonomy's largest pair is `precision-and-just-war/impact` at the cap. `test_query_expansion.py` **188 passed**. |
| Node: `uv run pytest packages/debate_core/tests -k "expansion or taxonomy"` | PASS | Bounded run of the same selection on the final code: **366 passed** in 14.6 s. |
| Military AI topic expands as a preset (the PM's request) | PASS | `test_the_committed_military_ai_topic_is_a_preset_and_a_feed_topic_and_expands_with_its_preset` (core: through the service, with the topics built from the committed taxonomy and `config/feeds/`) and `test_a_military_ai_search_says_nothing_of_a_preset` (CLI). Both pass before and after the change. |
| Slow tests of the search's callers (the PM's request) | PASS | `scripts/ci_slow_tests.py --test-files` with `tests/integration/test_e2e_failures.py` and `tests/integration/test_e2e_research.py`, the only slow-marked files that call search: **11 passed, 0 skipped, 0 failed** (JUnit). The cap changes no search output. |

## Measured: the not-asked counts per provider (ruling Q1)

These were measured offline, on virtual time, through the real code: the committed taxonomy's expansion
(`precision-and-just-war` / `impact`, query "AI targeting", `--topic ld-2027-jan-feb-military-ai`), the
real Crossref and Semantic Scholar factories, the registry's `ResilientProvider` and the real
`FanOutStage` with the default deadlines. The scratch scripts, not committed, were
`measure_crossref_unasked.py` and `measure_semantic_scholar_unasked.py` in the session's scratchpad. Each
checks that the queries left out are the last in the expansion's order.

**The limit is each query's 10 s provider timeout, not the 15 s search deadline.** A paced query is sent
only before `providers.timeout_seconds` (10 s) less a reserve: the median answer time, clamped to 1 to
5 s. Every query's 10 s starts together, so no paced query is sent after 9 s. By hand: on Crossref's
public pool query *k* starts at *k* × max(1 s, answer time). That gives 9 sent at answers up to 1 s, 6 at
1.5 s, 4 at 2.0 s and 3 at 2.5 s. The run matches this exactly, and also matches v1-e07-t03's committed
eleven-query pins (9 / 6 / 3).

Not asked, of the pair's 11 templates (14 with `--expand-llm`'s 3), at each answer time:

| Search | Provider and pool | 0.5 s | 1.0 s | 1.5 s | 2.0 s | 2.5 s |
|---|---|---|---|---|---|---|
| 11 templates | Crossref, public (no contact email) | 2 | 2 | 5 | 7 | 8 |
| 11 templates | Crossref, polite (contact email) | 0 | 0 | 0 | 0 | 2 |
| 11 templates | Semantic Scholar (keyed or not: same pace, 1 per 1.1 s) | 2 | 2 | 5 | 7 | 8 |
| 11 templates | OpenAlex, RSS, GovInfo (not paced) | 0 | 0 | 0 | 0 | 0 |
| 11 + 3 `--expand-llm` | Crossref, public | 5 | 5 | 8 | 10 | 11 |
| 11 + 3 `--expand-llm` | Crossref, polite | 0 | 0 | 0 | 2 | 5 |

* **Templates 10 and 11 are the ones skipped.** The left-out queries are always the last in order, so on
  a fast night Crossref's public pool and Semantic Scholar skip exactly these two:
  * `precision-and-just-war/impact/10`, "abandoning just war theory worse aggression";
  * `precision-and-just-war/impact/11`, "{query} just war restraint prevents total war".

  Together they are the coach's fourth impact. At 1.5 s the credibility chain (7 to 9) goes too.
* **The cure for Crossref is the contact email** (the PM's ruling on v1-e07-t13's Q1). **For Semantic
  Scholar nothing cures it:** a key does not change its pace.
* **Recorded runs agree.** v1-e07-t13's recorded-fixture run of the 12-query NHI link search sent 9
  Crossref requests and left 3 unasked without an email (9.15 s), and sent all 12 with one (3.82 s).
  v1-e07-t03's live smoke on 2026-11-02 answered all 7 queries of a public-pool search. The repository
  holds no live answer-time distribution for an 11-query search.

## Files changed

* `plan_specs/v1/e08-research-workflows/t13-...yaml`: the PM's ruling Q2. `debate_core.domain` and
  `config/feeds/README.md` join `constraints.packages`, with a comment above the key saying why. The
  phase is `Succeeded`.
* `packages/debate_core/src/debate_core/domain/argument_taxonomy.py`: `MAX_TEMPLATES_PER_PAIR` (11) and
  its check in `ArgumentTaxonomy._check_templates`, in place of the per-pair check against
  `MAX_QUERIES_PER_SEARCH`. The constant's docstring records the measured reason, and the module's and
  `MAX_QUERIES_PER_SEARCH`'s docstrings say what each cap covers.
* `packages/debate_core/src/debate_core/application/query_expansion.py`: the fallback
  (`no_preset_warning`; `_resolve` takes no preset values for a non-preset topic). A model fallback's
  warning is now added after an existing warning instead of replacing it. The module docstring has a
  section on topics only a feed file names.
* `packages/debate_core/src/debate_core/application/federated_search_types.py`: `ExpansionRequest.topic_id`'s
  description.
* `packages/debate_core/src/debate_core/domain/search.py` and `packages/debate_core/schemas/search.schema.json`
  (regenerated, `scripts/export_schemas.py`): the `topic_id` and `warning` descriptions. Description text
  only, no field changes.
* `packages/debate_core/tests/application/test_query_expansion.py`:
  * the fallback: six tests (a feed-only topic, a typed topic, no warning on a preset or no topic,
    through the service with its gate still refusing an unknown id, the model fallback joining, and the
    committed military AI topic), and `service_over` takes `topics`;
  * the cap: two refusal cases, the cap loading and the committed largest pair at the cap;
  * removed: the `topic` case of the unknown-choice refusal test, which pinned the refusal this task
    removes (the service's own refusal is still pinned there and in `test_government.py`);
  * replaced: `test_a_taxonomy_with_more_templates_for_one_pair_than_a_search_asks_is_refused` (43
    templates against the removed 42 check) by the cap's refusal test, and the 42-templates-on-a-pair tail
    of `test_the_taxonomy_takes_a_preset_whose_largest_da_link_search_is_the_most_a_search_asks` by the
    cap's loading test. The link-search half of that test, at exactly 42 queries, is unchanged.
* `packages/debate_cli/tests/test_search_command.py`: the CLI fallback through the real container, with
  feed lists planted under `topic_feed_lists` (exit 0, OpenAlex's joined queries, the stderr warning, the
  stored expansion), and the military AI search with no warning.
* `config/feeds/README.md`: one sentence on what an id with no taxonomy preset does.

## Deviations from the spec

1. **The cap is 11, not the description's "(8)"** (the PM's ruling Q1). The "(8)" was the largest pair
   when the spec was filed. v1-e08-t30 made `precision-and-just-war` / `impact` 11 on 2026-12-07.
2. **Files outside the original `constraints.packages`** (`debate_core.domain`, `config/feeds/README.md`)
   were accepted by the PM's ruling Q2. They are now in the spec, with a comment.

## Decisions and assumptions

* **Ruling Q4, the 42 check removed:** once a pair has at most 11 templates, checking a pair against the
  42 queries a search asks can never fail, and no test could show it failing. `MAX_QUERIES_PER_SEARCH`
  (42) still caps a DA's link search on a topic preset (`_check_link_search_sizes`), and its tests at
  43 are unchanged.
* **Ruling Q3, the whole selection:** the affected set is the whole selection, left to the PR's CI
  (below).
* **The cap's message** is `<argument>/<need> has <n> templates; a pair has at most 11
  (MAX_TEMPLATES_PER_PAIR)`. It names the pair and the cap, and the constant, so whoever hits it knows
  where the rule lives.
* **"Says so" reuses `SearchExpansion.warning`.** It is stored with the search, appears in `--json`, and
  `search` already prints it as `Warning: ...` on stderr. So the domain gains no field, the stored JSON no
  key, and the CLI's source no change. When a model fallback also happens, both are kept, joined by `; `.
* **The topic stays recorded** as the expansion's `topic_id`. It is the only record of `--topic` on a
  stored search, and the generic-links footer reads it.
* **The expansion falls back on any non-preset id; the search's gate decides what is configured.**
  `SearchTopics.check` refuses an id no preset or feed file names before any stage runs. Both callers
  that build an expansion request (`search` and `daily`'s digest) set the search's topic and the
  expansion's to the same id. The new service test pins both halves.
* **A typed `--var topic=` on such a topic** still gets the warning, worded "is the value given": the
  preset's other variables (such as `country`) are missing, so templates naming them are skipped and
  recorded.

## Checks run

All against the final code:

* `ruff format --check` (1173 files formatted) and `ruff check` on `packages/debate_core` and
  `packages/debate_cli`: clean. `pyright` over the whole project, as CI: 0 errors. `lint-imports`: 20
  kept, 0 broken. `scripts/export_schemas.py --check`: 10 schemas up to date.
  `scripts/validate_specs.py`: OK. `scripts/check_command_blocks.py --base HEAD`: OK.
  `scripts/docs_index.py --check-descriptions`: OK.
* **The affected set is the whole selection, left to the PR's CI** (the PM's ruling Q3).
  `scripts/affected_tests.py` chose 815 of 815 files, because the root `conftest.py` reaches
  `debate_core.domain`. Within the bound I ran:
  * every test file that builds or loads an argument taxonomy (8 files, among them `test_search_command.py`,
    the digest, daily-preset and batch-cut tests, `test_stamp_build.py` and the search smoke):
    **543 passed**;
  * `packages/debate_core/tests/domain` and the always-run list (`tests/architecture`, `tests/specs`,
    `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`): **1618 passed**;
  * the whole `packages/debate_core/tests/application` directory, after the fallback, in two bounded runs:
    **2872 passed, 5 skipped** and **3390 passed, 2 skipped**. The skips are the `check_an_older_build_*`
    checks, which need an older build. Since then only `test_query_expansion.py` changed in that
    directory, and the taxonomy files above cover the cap.
* **One boundary mutant** (`>` changed to `>=` in the cap's check) was caught by
  `test_a_taxonomy_with_the_cap_of_templates_on_one_pair_loads` at its assertion. The committed-taxonomy
  fixture's 5 errors in the same run are not counted as catches. The file was restored byte-identical
  (`cmp`).
* **Dev has moved** to `6781c94` (v1-e07-t12, CRS) since this branch's base. Its only overlap is a
  neighbouring paragraph of `config/feeds/README.md`, one unchanged line from this branch's sentence.
  `scripts/task sync` brings it in before the PR.

## Operator follow-ups

None.

## Follow-up work

* **A cap of 9 templates per pair (option C), for after the Blake tournament** (the PM's ruling Q1). 9 is
  the most a paced provider can ask in one search: Crossref's public pool one a second, and Semantic
  Scholar one per 1.1 s keyed or not, each before 9 s. A cap of 9 would let every provider ask every
  template on a fast night. It needs the coach to drop 2 of `precision-and-just-war` / `impact`'s 11.
  `test_the_military_ai_arguments_follow_the_coachs_impact_rule` lets only templates 1, 4, 7 and 11 go
  without changing his rule. Epic E08, or the coach's next taxonomy review.
## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-11

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr` after `scripts/task sync`. The branch is clean
and has 8 commits on a base before #1009 and #1010. The report names the only overlap, one paragraph of
`config/feeds/README.md`.

1. **The fallback is built as specified.** It was red first at the core (4 failed, each at the
   refusal this task removes) and at the CLI (exit 2). The search's topic gate still refuses an
   unconfigured id. The military AI topic expands as before with no warning, at both layers, which is
   what the PM asked to be shown. Reusing `SearchExpansion.warning` adds no field or stored key, which
   is the right economy.
2. **The cap follows rulings Q1 and Q4.** It was the coach's choice A, `MAX_TEMPLATES_PER_PAIR = 11`.
   It was red first against a skeleton with no check, the boundary mutant was caught, and its message
   names the pair, the cap and the constant. No template changed. The per-pair check against 42 is
   removed, and 42 still caps a DA's link search, its tests unchanged.
3. **The measurement is the most useful part of this report.** The limit is the 10-second provider
   timeout, not the 15-second search deadline. Templates 10 and 11 (the coach's fourth impact) are the
   ones skipped. The figures match v1-e07-t03's committed pins and v1-e07-t13's recorded run. A
   contact email cures Crossref, but nothing cures Semantic Scholar.
4. **Q2 and Q3 are recorded:** `debate_core.domain` and `config/feeds/README.md` join the packages, and
   the whole selection is left to CI. The bounded runs reported are sufficient, and the slow callers of
   search were run (11 passed).
5. **Follow-ups for the PM to file:** cap 9 (option C), at the coach's next taxonomy review after Blake.

