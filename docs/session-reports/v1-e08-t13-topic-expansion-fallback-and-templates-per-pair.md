# Session report: v1-e08-t13-topic-expansion-fallback-and-templates-per-pair

| | |
|---|---|
| Task | `v1-e08-t13-topic-expansion-fallback-and-templates-per-pair` — An expansion on a topic only a feed file names falls back cleanly, and a pair's templates are capped |
| Spec | [`plan_specs/v1/e08-research-workflows/t13-topic-expansion-fallback-and-templates-per-pair.yaml`](../../plan_specs/v1/e08-research-workflows/t13-topic-expansion-fallback-and-templates-per-pair.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t13-topic-expansion-fallback-and-templates-per-pair` |
| Session status | PARTIAL: part (1) built; part (2), the cap, waits for the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Part (1) is built. `search --topic` already accepted every id a feed file's `search_topics` names, but
with `--argument` the expansion refused one that is not a taxonomy preset (exit 2). It now expands
without a preset: `{topic}` is the query, or the topic the request gives. The expansion's `warning` says
so, and the CLI prints it. The search's topic gate still refuses an id nobody configured. The military AI
topic is a preset that `config/feeds/military-ai.yaml` also names, and it expands exactly as before, with
the coach's `{topic}` value and no warning. New tests at the core and the CLI confirm it.

Part (2), the cap, is **not built**, as the PM asked (2026-12-11): measure first, put the options, stop.
**Look first at** the measurement and the relay block under Follow-up work. Crossref's public pool and
Semantic Scholar each ask at most 9 queries a search, whatever the cap is. So an 11-template search loses
its last 2 templates on those providers even on a fast night. Those two are the coach's just-war-theory
impact. I recommend Option A, a cap of 11, for the Blake tournament. The Goal stays `InProgress`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `topic-expansion-fallback-and-templates-p` (Expansion fallback and cap) | PARTIAL | Fallback built, red first, and committed (`aa7e85f` tests, `3b49414` code). Cap waiting for the ruling; config/argument_taxonomy.yaml untouched. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, first half: a topic only a feed file names expands with the query in place of `{topic}` and says so, by tests shown failing first | PASS | Red: `pytest test_query_expansion.py -k "feed_file or military_ai_topic or preset_says_nothing or refuses_an_unknown_choice" -n 0`, before the change: **4 failed, 4 passed**. Each failure was `UnknownExpansionChoice: unknown topic 'pf-2027-feed-only-topic'` at `query_expansion.py:283`, the refusal this task removes. The 4 that passed are the military AI regression guard, the no-warning cases and the two remaining refusal cases. CLI red, with the pre-change `query_expansion.py` restored from git for the run (byte-identical copy put back, `cmp`): `-k "feed_file_names or says_nothing_of_a_preset"` gave **1 failed** (exit 2 `USAGE_ERROR` instead of 0) and 1 passed (military AI). Green: `test_query_expansion.py` + `test_search_command.py` **331 passed**. |
| ac1, second half: a taxonomy with more than the cap of templates on one pair fails validation naming it, by tests shown failing first | NOT RUN | Not built: the cap's value waits for the PM's ruling (the PM's instruction of 2026-12-11). |
| Node: `uv run pytest packages/debate_core/tests -k "expansion or taxonomy"` | PASS (for part 1; to run again after the cap) | Bounded run of the same selection: **363 passed** in 18.5 s. |
| Military AI topic expands as a preset (the PM's request) | PASS | `test_the_committed_military_ai_topic_is_a_preset_and_a_feed_topic_and_expands_with_its_preset` (core: through the service, with the topics built from the committed taxonomy and `config/feeds/`) and `test_a_military_ai_search_says_nothing_of_a_preset` (CLI). Both pass before and after the change. |
| Slow tests of the search's callers (the PM's request) | PASS | `scripts/ci_slow_tests.py --test-files` with `tests/integration/test_e2e_failures.py` and `tests/integration/test_e2e_research.py` (the only slow-marked files that call search): **11 passed, 0 skipped, 0 failed** (JUnit). |

## Measured: how many of an 11-template search's queries go unasked

The PM's first question. Everything here is offline, run on virtual time through the real code: the
committed taxonomy's expansion (`precision-and-just-war` / `impact`, query "AI targeting", `--topic
ld-2027-jan-feb-military-ai`), the real Crossref and Semantic Scholar factories, the registry's
`ResilientProvider` and the real `FanOutStage` with the default deadlines. Scratch scripts, not
committed: `measure_crossref_unasked.py` and `measure_semantic_scholar_unasked.py` in the session's
scratchpad. Each script checks that the queries left out are the last ones in the expansion's order.

**The limit is each query's 10 s provider timeout, not the 15 s search deadline.** A paced query is sent
only before `providers.timeout_seconds` (10 s) less a reserve (the median answer time, clamped to 1 to
5 s). Every query's 10 s starts together, so no paced query is sent after 9 s, well inside the search's
15 s deadline. By hand: on the public pool query *k* starts at *k* × max(1 s, answer time). That gives
9 sent at answers up to 1 s (starts 0 to 8 s, before 9 s), 6 at 1.5 s (before 8.5 s), 4 at 2.0 s and
3 at 2.5 s. The run matches this exactly, and also matches v1-e07-t03's committed eleven-query pins
(9 / 6 / 3).

| Search | Provider and pool | answers 0.5 s | 1.0 s | 1.5 s | 2.0 s | 2.5 s |
|---|---|---|---|---|---|---|
| 11 templates | Crossref, public (no contact email) | 2 not asked | 2 | 5 | 7 | 8 |
| 11 templates | Crossref, polite (contact email) | 0 | 0 | 0 | 0 | 2 |
| 11 templates | Semantic Scholar (keyed or not: same pace, 1 per 1.1 s) | 2 | 2 | 5 | 7 | 8 |
| 11 + 3 `--expand-llm` | Crossref, public | 5 of 14 | 5 | 8 | 10 | 11 |
| 11 + 3 `--expand-llm` | Crossref, polite | 0 | 0 | 0 | 2 | 5 |
| the first 8 templates (a cap of 8) | Crossref, public | 0 of 8 | 0 | 2 | 4 | 5 |
| the first 8 templates | Crossref, polite | 0 | 0 | 0 | 0 | 0 |
| the first 8 templates | Semantic Scholar | 0 | 0 | 2 | 4 | 5 |

* **Which ones.** The left-out queries are always the last in order, so at a fast answer they are
  templates 10 and 11. Those two are the coach's fourth impact, the worse aggression that follows
  abandoning just war theory. At 1.5 s the credibility chain (7 to 9) goes too.
* **Every other provider on this branch asks all 11.** OpenAlex joins the queries into one request (one or two pages under its
  1,500-character limit), and RSS reads each feed once. Only the paced providers lose queries.
* **Recorded runs.** The repository holds no live answer-time distribution for an 11-query search. The
  recorded runs are v1-e07-t13's recorded-fixture run: the 12-query NHI link search sent 9 Crossref
  requests and left 3 unasked without an email (9.15 s), and sent all 12 with one (3.82 s). There is
  also v1-e07-t03's live smoke on 2026-11-02, where all 7 queries of a public-pool search were answered.
  Both agree with the table.
* **The cure for Crossref is the contact email** (the PM's ruling on v1-e07-t13's Q1, option C). **For
  Semantic Scholar nothing cures it:** a key does not change its pace. So with an email, an 11-template
  search still never asks templates 10 and 11 on Semantic Scholar, and a cap of 9 or less is the only way
  every paced provider asks every template on a fast night.

## The cap: options for `precision-and-just-war` / `impact`

The spec's rule is "the largest pair today (8) unless the PM rules otherwise". That was true when the
spec was filed (2026-11-02). v1-e08-t30 then made this pair 11 (taxonomy 1.8.0, the coach's review of
2026-12-07). Every other pair has 8 or fewer: `util` / `framework-good` and `heg` / `answers` have 8,
`politics-da` / `link` has 7.

* **A. Cap at 11** (recommended for Blake, Dec 19 to 21). The spec's own rule, the largest pair today,
  applied to today's taxonomy. No template changes and the coach does no work before the tournament.
  The cost is the table's first and third rows: templates 10 and 11 are never asked on Semantic Scholar,
  or on Crossref without an email. OpenAlex, RSS and GovInfo still ask all 11. The cap stops any pair
  growing past this.
* **B. Cap at 8.** The coach drops 3 of the 11 (listed below). Every provider then asks all 8 at answers
  up to 1 s. Every provider also loses the 3 dropped templates, OpenAlex included, which would have
  asked them.
* **C. Cap at 9**, the most a paced provider can send in one search. Crossref's public pool is one a
  second within 9 s, and Semantic Scholar's 1.1 s pace also gives 9. The coach drops 2. Every provider
  asks every template on a fast night, and the cap is derived from its reason (the pace and the 10 s
  timeout), not from the largest pair on one day. The constant's docstring would carry the derivation;
  it is right while the timeout and paces stand. It still needs the coach's choice of 2 before the cap
  can merge.
* **With A, optionally:** the coach could reorder the pair, so that what the paced providers skip first
  is what he values least. That changes no text, but it renumbers the template ids (`.../impact/10`), and
  it is still his reviewed list. It is a question for him, not a change I would make.

**Recommendation: A.** It keeps the coach's reviewed list exactly as he reviewed it eight days before
the tournament. On a fast night it still asks 9 of 11 on the paced providers and all 11 everywhere
else. It is the spec's own rule on today's taxonomy. C is the better long-term rule if the PM wants the
cap tied to what the providers can ask. It could follow Blake, with the coach choosing 2.

The 11 templates, for B or C (`precision-and-just-war/impact/<n>`, the committed text):

| n | Template |
|---|---|
| 1 | `civilian casualties international law adherence` |
| 2 | `international law adherence prevents war` |
| 3 | `international law collapse nuclear war extinction` |
| 4 | `{query} civilian casualties soft power` |
| 5 | `soft power prevents war` |
| 6 | `soft power decline great power war extinction` |
| 7 | `civilian casualties undermine credibility` |
| 8 | `credibility prevents great power war` |
| 9 | `credibility collapse nuclear war extinction` |
| 10 | `abandoning just war theory worse aggression` |
| 11 | `{query} just war restraint prevents total war` |

`test_the_military_ai_arguments_follow_the_coachs_impact_rule` pins the coach's rule. For each of
international law, soft power and credibility it requires one template that ends in "prevents war" or
names "prevents great power war" (only 2, 5 and 8 do), and one naming "extinction" (only 3, 6 and 9). It
also requires "abandoning just war theory" (only 10). So under B or C the test allows dropping only
templates 1, 4, 7 and 11. Dropping any other means changing the coach's rule as well.

**Once ruled, the cap is built like this:** a constant `MAX_TEMPLATES_PER_PAIR` in
`debate_core/domain/argument_taxonomy.py`, checked in `ArgumentTaxonomy._check_templates`. Its message
names the pair, for example `precision-and-just-war/impact has 12 templates; a pair has at most 11`.
Tests go red first: a synthetic taxonomy with one template over the cap on one pair fails naming it,
exactly the cap passes, and the committed taxonomy passes. The pair check against
`MAX_QUERIES_PER_SEARCH` (42) that this replaces can never fail once a cap of 8 to 11 holds, so I
propose removing it (relay question Q4).

## Files changed

* `packages/debate_core/src/debate_core/application/query_expansion.py`: the fallback
  (`no_preset_warning`; `_resolve` takes no preset values for a non-preset topic). A model fallback's
  warning is now added after an existing warning instead of replacing it. The module docstring has a
  section on topics only a feed file names.
* `packages/debate_core/src/debate_core/application/federated_search_types.py`: `ExpansionRequest.topic_id`'s
  description.
* `packages/debate_core/src/debate_core/domain/search.py` and `packages/debate_core/schemas/search.schema.json`
  (regenerated, `scripts/export_schemas.py`): the `topic_id` and `warning` descriptions, which said "the
  topic preset used" and "why model expansion was asked for" only. Description text only; no field
  changes.
* `packages/debate_core/tests/application/test_query_expansion.py`: six tests (fallback, a typed topic,
  no warning on a preset or no topic, through the service with the gate still refusing an unknown id,
  the model fallback joining, and the committed military AI topic). The helper `service_over` takes
  `topics`. The `topic` case of `test_the_taxonomy_refuses_an_unknown_choice_with_a_typed_error_listing_the_valid_ones`
  is removed: it pinned the refusal this task removes. The service's own refusal is still pinned there,
  and in `test_government.py`.
* `packages/debate_cli/tests/test_search_command.py`: the CLI fallback through the real container, with
  feed lists planted under `topic_feed_lists` (exit 0, OpenAlex's joined queries, the stderr warning,
  the stored expansion), and the military AI search with no warning.
* `config/feeds/README.md`: one sentence on what an id with no taxonomy preset does.

## Deviations from the spec

1. **Files outside `constraints.packages`.** These are `debate_core/domain/search.py` with its
   generated `search.schema.json` (two field descriptions), and `config/feeds/README.md`, where whoever
   adds the next topic's file reads about `search_topics`. Once built, the cap goes in
   `debate_core/domain/argument_taxonomy.py`, because "the taxonomy's validation" lives there. The spec
   lists `debate_core.application` only. (Relay Q2.)
2. **The cap is not built**, by the PM's instruction of 2026-12-11. The spec's "(8)" is no longer the
   largest pair (11 since v1-e08-t30). (Relay Q1.)

## Decisions and assumptions

* **"Says so" reuses `SearchExpansion.warning`.** It is stored with the search, appears in `--json`, and
  `search` already prints it as `Warning: ...` on stderr. So the domain gains no field, the stored JSON
  no key, and the CLI's source no change. When a model fallback also happens, both are kept, joined by
  `; `.
* **The topic stays recorded** as the expansion's `topic_id`. It is the only record of `--topic` on a
  stored search, and the generic-links footer reads it.
* **The expansion falls back on any non-preset id; the search's gate decides what is configured.**
  `SearchTopics.check` refuses an id no preset or feed file names before any stage runs. Both callers
  that build an expansion request (`search` and `daily`'s digest) set the search's topic and the
  expansion's to the same id. So no wiring of the feed ids into the expand stage is needed. The new
  service test pins both halves.
* **A typed `--var topic=` on such a topic** still gets the warning, worded "is the value given": the
  preset's other variables (such as `country`) are missing, so templates naming them are skipped and
  recorded.

## Checks run

* `ruff format` (993 files unchanged after the last format), `ruff check` on `packages/debate_core` and
  `packages/debate_cli`: clean. `pyright` over the whole project, as CI: 0 errors.
  `scripts/export_schemas.py --check`: 10 schemas up to date. `lint-imports`: 20 kept, 0 broken.
  `scripts/validate_specs.py`: OK. `scripts/check_command_blocks.py`: OK.
* **The affected set is the whole selection.** `scripts/affected_tests.py` chose 815 of 815 files,
  because the root `conftest.py` reaches `debate_core.domain.search`. Under working agreement 10 that run
  is the pull request's `ci`, not a hand-off. Within the bound I ran these, all against the final code:
  * `packages/debate_core/tests/domain`, `test_search_command.py` and the always-run list
    (`tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`,
    `test_container_factories.py`): **1764 passed** in 33 s.
  * The whole `packages/debate_core/tests/application` directory, in two bounded runs: **2872 passed,
    5 skipped** (82 files touching the expansion, search or digest), and **3390 passed, 2 skipped** (the
    other 63 files and the subdirectories). The skips are the `check_an_older_build_*` checks, which
    need an older build.
  * A first single run of all of these hit the 115 s bound at 59% (load about 7) with no failure, and is
    not counted.
* **Dev has moved** to `6781c94` (v1-e07-t12, CRS). Its only overlap with this branch is a neighbouring
  paragraph of `config/feeds/README.md`. The sync (`scripts/task sync`) waits until after the ruling, and
  then the affected set runs again.

## Operator follow-ups

None.

## Follow-up work

The open questions, in one block for the PM:

```text
PM questions from v1-e08-t13 (2026-12-11). Part (1), the topic fallback, is built and committed;
part (2), the cap, is not built and waits for Q1.

Q1. The cap on templates per (argument, need) pair. precision-and-just-war/impact has 11 (t30,
    the coach's review of 2026-12-07); every other pair has 8 or fewer.
    Measured offline on virtual time through the real adapters, wrapper and fan-out:
      Crossref public pool and Semantic Scholar (keyed or not) ask at most 9 queries a search
      (each query's 10 s timeout less a 1 s reserve, one start a second or 1.1 s).
      11 templates, not asked at answers of 0.5/1.0/1.5/2.0/2.5 s:
        Crossref public 2/2/5/7/8; Crossref polite 0/0/0/0/2; Semantic Scholar 2/2/5/7/8.
      The ones not asked are the last: at fast answers templates 10 and 11 (the just war theory
      impact). OpenAlex, RSS and GovInfo ask all 11. A contact email cures Crossref, not
      Semantic Scholar.
    A. Cap 11 (recommended for Blake): the spec's "largest pair today" on today's taxonomy; no
       template changes; templates 10-11 go unasked on Semantic Scholar (and Crossref without
       an email) on a fast night.
    B. Cap 8: the coach drops 3 of 11; all 8 asked everywhere at answers up to 1 s; the 3 dropped
       are lost on every provider. The coach's impact-rule test lets only 1, 4, 7 and 11 go.
    C. Cap 9, the most a paced provider can ask in one search: the coach drops 2; derived from
       the pace and timeout, not from one day's largest pair. Better long-term; could follow Blake.
       Same constraint: only 1, 4, 7 and 11 can go without changing the coach's rule.
    Optional with A: ask the coach whether to reorder the pair, so that what the paced providers
    skip is what he values least (no text change, but the template ids renumber).
    Why A: it keeps the reviewed list eight days before the tournament, still asks 9 of 11 on
    the paced providers and all 11 elsewhere, and needs no coach work.

Q2. Files outside constraints.packages: debate_core/domain/search.py's topic_id and warning
    descriptions with the regenerated search.schema.json (done), config/feeds/README.md (one
    sentence, done), and the cap's check in debate_core/domain/argument_taxonomy.py, where the
    taxonomy's validation lives (to do). Accept all three? (recommended: yes)

Q3. The domain description edits make the PR's affected set the whole selection (the root
    conftest reaches debate_core.domain.search), so CI runs everything in 8 parts. Accept, or
    revert the two descriptions and leave them stale? (recommended: accept; the cap's domain edit
    would widen it anyway)

Q4. Once a cap of 8 to 11 holds, the existing per-pair check against MAX_QUERIES_PER_SEARCH (42)
    can never fail. Remove it with the cap, and keep 42 for the link-search sizes only?
    (recommended: yes; a check no test can show failing is not one)
```

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
