# Session report: v1-e09-t03-span-eval-harness

| | |
|---|---|
| Task | `v1-e09-t03-span-eval-harness` — Card selection and underlining eval harness |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t03-span-eval-harness.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t03-span-eval-harness.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t03-span-eval-harness` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Built (PM ruling of 2026-12-02, items 1 to 6).** The card span evaluation is in
`tests/evals/card_spans/` and `scripts/run_card_span_eval.py`, the parser evaluation's layout. Each
distinct golden card is cut by the platform's own `CardService`, over in-memory stores and the
production `CardSelector`. The harness scores selection and underlining in scored characters, plus
read-text completeness, need alignment and `unsupported_text_rate`, by event, by source type and by
split. It writes a JSON and a Markdown report keyed by prompt versions and model. Tests: 72 pass,
on an invented four-case corpus with every count worked out by hand. Before the code they ran red
(63 failed, 6 passed at `ecc58c1`). 14 planted breaks were each caught on an assertion, the PM's
five included.

**Baseline (2026-12-03).** The operator recorded both routes, and each replay reproduced its
recording with no call:
* Haiku 4.5 on `complex_reasoning`: $0.53;
* Sonnet 4.6 on `deep_audit`: $1.66.

Both replay reports are committed (`264216a`). Every string value in them was checked first: each is
an ID, enum, digest, version or date.

On the dev split, macro selection F1 is 0.283 for Haiku and 0.362 for Sonnet; on held-out, 0.064 and
0.321. Both models choose passages precisely but too few of them. Neither quotes a character its
snapshot does not hold (`unsupported_text_rate` 0 for both).

The coach reviewed Sonnet's five lowest-F1 cards and found five genuine model misses, no labelling
error. Haiku's three cards not shared with Sonnet are pending the coach.

The comparison for the routing decision, the boundary measurement and the findings for the next
prompt version are under *Baseline results*. The routing decision is not the session's. Every
criterion passes, and the Goal is `Succeeded`.

## Questions for the PM

### The proposal of 2026-12-02

Every figure below was measured in this session. Snapshot sizes come from the local copies in
`~/.debate-intelligence/golden-snapshots/`, read by `golden_snapshots.load_recorded_snapshot` with
each digest checked (31 of 31 loaded). Only counts and case IDs were printed.

#### Facts the spec does not account for

1. **No `evals` package exists.** The repository's evaluation precedent is the parser's:
   `tests/evals/parser/` (metrics and tests), `scripts/run_parser_eval.py` (the entry point) and
   `tests/evals/baselines/parser.json` (the committed baseline). A top-level `evals/` folder is
   outside pytest's `testpaths`, pyright's `include` and ci.yml's `python` path filter. A pull
   request touching only `evals/` would run no Python job at all.
2. **`policy-002` and `policy-016` are the same card.** They have the same snapshot (normalized
   text digest), the same research need and link, and `expected.json` files that are identical
   apart from `case_id`. They were imported from two team files (two candidate IDs). This is the
   only pair: no other two cases share a snapshot or a need. Retiring one would leave Policy at 7,
   below the CI floor of 8 per event.
3. **The coach's highlight is the team's read text, but `card.markup` calls underline the read
   text.** `team-default`'s description says "read text at 11 pt highlighted cyan", and the
   coach's underlining is the wider context. The `card.markup` 1.0.0 prompt and `SpanStyle` say
   underline means "read aloud" and highlight means "emphasised within". So underline-to-underline
   compares two different things. Recorded here for a later prompt version, which may be tuned on
   the dev split only.
4. **The coach's spans are fragments.** There are 1,594 underline spans and 828 highlight spans.
   Joined across word breaks (space, newline, the pilcrow) they become 499 underline stretches and
   595 highlight stretches. Three cases (`ld-003`, `ld-016`, `ld-017`) have more than 100 underline
   spans, which is `MAX_MARKUP_SPANS`, the most a model answer may give. So a metric that counts
   spans cannot be matched, and a character-level metric can.
5. **Two cases have no highlight** (`ld-007`, `pf-024`).
6. **Identical requests share a cassette key.** In record mode every call is made again and its
   cassette overwritten. So the duplicate pair would be recorded twice, and replay would give both
   cases the second answer: the record run's metrics and the replay run's would differ.
7. **Today, 2026-12-02, is a Wednesday,** so no recording can happen today.

#### 1. What replaces "warrant completeness": read-text completeness (recommended)

* **Definition.** A *coach read stretch* is a maximal run of the coach's highlight. Spans
  separated only by word breaks are joined into one run. The stretch is *covered* when at least
  80% of its scored characters lie inside the model's underlining. Every model highlight is inside
  the model's underlining (the guard requires it), so "highlight or underline" is the underlining.
  * The case's value is the share of its read stretches that are covered.
  * The aggregate is the share over all stretches pooled: 595 across 29 cases.
  * `ld-007` and `pf-024` are counted as not applicable, never as 0 or 1.
* **Why.** It pairs the coach's read text with the text the model is told to have read aloud
  (fact 3). It asks the question warrant completeness asked, whether the card read aloud still
  carries what the coach reads, without a purpose label that does not exist.
* **Alternatives.** B: drop the metric, and ac2 loses it. C: highlight-to-highlight coverage, which
  compares the coach's read text with the model's "most important words" (fact 3), so it is the
  wrong pair.

#### 2. Where the cassettes live, what CI runs, and what is committed

* **The cassettes are kept locally**, in `~/.debate-intelligence/golden-cassettes/`, keyed and laid
  out as every cassette folder is (`<prompt_id>/<key>.json`). They sit beside the golden
  snapshots they were asked about. The harness refuses a cassette or snapshot folder inside any
  checkout of the repository (t01's `outside_every_checkout`).
  * The baseline node's output `tests/fixtures/model_cassettes/card/` is dropped.
  * Its "redacted cassettes under tests/fixtures/..." becomes this folder.
  * The forbidden entry "Live model calls in CI (replay cassettes only)" holds as written.
* **The duplicate pair costs one call** (fact 6). The harness makes each distinct (snapshot,
  research need) call once in a run and scores both cases from that answer. The report flags the
  pair.
* **What CI runs.** No snapshot, no real cassette and no path outside the repository is involved:
  * the metric unit tests, with expected values written by hand (working agreement 6);
  * the runner and the report over an invented corpus of four cases, one per event and one with
    no highlight. Its invented snapshot text is committed in the local folder's own format, and
    each test writes its cassettes into `tmp_path` from hand-written answers;
  * ac3's injection test: one invented case whose card evidence differs from the snapshot at its
    offsets by one character, injected through the runner's extraction seam. The test requires
    `unsupported_text_rate > 0` in the report and a non-zero exit;
  * the split test: every case in `INDEX.md` is in exactly one split, the split follows its rule,
    and a new case with no split fails the test.
* **The committed report** is
  `tests/evals/card_spans/reports/<prompt-versions>__<model>.json` and `.md`. It holds metrics,
  IDs, versions, the model and counts only:
  * format version, date, commit, mode, the split file's digest;
  * prompt IDs, versions and body SHA-256s from `prompts.lock.json`;
  * the route's model ID, inference profile, region, `max_tokens` and temperature;
  * one row per case: ID, event, source type, split, and whether the answer was refused or held
    unsupported text, with its reason codes;
  * the case's coach and model character counts, its metric values, the `need_alignment` label
    (an enum value), its calls, repairs, tokens and cost;
  * aggregates for all cases, dev and held-out, each by event and by source type.

  No tag, rationale, offsets, URL or text. The report of record is always the **replay** run's
  output, never the record run's.
* **A local detail file** goes beside the cassettes, outside the repository. It holds the model's
  offsets, tags and rationales, plus the five lowest-F1 cases' model cards rendered as DOCX for the
  coach to read beside their `expected.docx` (the baseline node's coach review).
* **Options.** A: all of the above (recommended). B: the same, but with no local detail file. Then
  the coach's review reads the model's cards some other way, which the PM names.

#### 3. The fixed split: 20 dev, 11 held-out, stratified by event and source type

* **The rule.** Cases are grouped by snapshot, so a duplicate pair stays together. Within each
  (event, source type) stratum the groups are sorted by
  `sha256("v1-e09-t03-span-eval-harness/split/1:" + first case id)`. The first
  `floor(groups / 3 + 0.5)` groups go to held-out.
* **The result.** It is committed as `split.json`. Adding a case later never moves an existing one.

| Stratum | Held-out | Dev |
|---|---|---|
| LD government | `ld-011` | `ld-009` |
| LD news | `ld-015` | `ld-006`, `ld-016` |
| LD think tank | `ld-007` | `ld-003`, `ld-017` |
| LD unknown | | `ld-013` |
| PF journal | `pf-021` | `pf-027` |
| PF news | `pf-001` | `pf-024` |
| PF think tank | `pf-003`, `pf-014` | `pf-004`, `pf-010`, `pf-011`, `pf-026`, `pf-033` |
| PF unknown | `pf-035` | `pf-008`, `pf-022` |
| Policy news | | `policy-011` |
| Policy think tank | `policy-002`, `policy-016` (one card) | `policy-003`, `policy-015` |
| Policy unknown | `policy-005` | `policy-006`, `policy-014` |

| | Policy | LD | PF | news | think tank | government | journal | unknown | All |
|---|---|---|---|---|---|---|---|---|---|
| Held-out | 3 (2 distinct cards) | 3 | 5 | 2 | 5 | 1 | 1 | 2 | 11 |
| Dev | 5 | 6 | 9 | 4 | 9 | 1 | 1 | 5 | 20 |

* **Single-case strata** (`ld-013`, `policy-011`) are dev.
* **The harness defaults to `--split dev`.** A held-out score needs `--split held-out` or `all`,
  and every report names its split.
* **The duplicate pair: keep both, in one split, scored from one call and flagged (recommended).**
  The alternative, retiring `policy-016`, breaks the per-event floor of 8 and reopens a corpus the
  coach signed off.

#### 4. The metrics, over offsets into the snapshot

* **Ground rules.**
  * `T` is the case's snapshot normalized text, from the local copy with every digest verified.
  * Ranges are `[start, end)` in code points. The model's paragraph offsets are mapped with
    `NumberedSnapshot.to_snapshot_offset`, and an `end_offset` of null means the paragraph's end.
  * The scored characters are the positions of `T` that are not word breaks (space, newline, `¶`;
    `golden_snapshots.WORD_BREAKS`), as in the matching form of 2026-11-20. So a paragraph break
    or a trailing space never counts for or against a range.
  * `chars(R)` is the scored characters inside the union of the ranges `R`.
* **Selection.** `E` is the coach's segments and `M` the model's passages.
  * Precision is `|M∩E| / |M|`, recall is `|M∩E| / |E|`, F1 is `2PR / (P+R)`, and 0 when both
    are 0.
* **Underline.** `U` is the coach's underlining and `U'` the model's: precision is
  `|U'∩U| / |U'|`, recall is `|U'∩U| / |U|`.
  * A diagnostic with no gate: recall within the model's selection, `|U'∩U| / |U∩M|`. It separates
    a markup miss from a selection miss.
  * The same pair for highlight is reported as a diagnostic.
* **Read-text completeness.** As item 1.
* **Need-alignment proxy.** Every golden card was cut for its research need, which is the coach's
  tag, so the expected label is `direct` for all 31 cases. The proxy is the share of cases whose
  `tag.need_alignment` is `direct`. It is the model's own report, so it is shown with no gate.
* **unsupported_text_rate.** A case holds unsupported text when any of these is true:
  * the card the platform builds from the model's offsets (`EvidenceExtractor`, then
    `place_evidence_on_card`, then `EvidenceVerifier`, as `label_golden_card.py` runs them) has
    evidence that is not exactly `T`'s own characters at those offsets. The harness recomputes
    this from `T` itself, by code point equality, not in the matching form;
  * a span on the card falls outside that evidence;
  * the verifier gives any evidence reason. `CITATION_UNVERIFIED` is expected on every card,
    because the cite is the team's.

  The rate is the unsupported cases over the cases with a card. The report also gives the
  unsupported characters over the evidence characters. Any value above 0 exits 1, whatever
  else passed.
* **Refused and broken runs.**
  * A refused answer (`MODEL_OUTPUT_INVALID` after its one repair) scores 0 on every metric, is
    counted as refused, and does not fail the run.
  * A missing snapshot, a digest mismatch or an unrecorded call in replay stops the run with exit
    2, before any scoring.
* **Aggregates.** The headline is the mean per case (macro), with the pooled-character value
  (micro) beside it.
  * Each is given for all cases, dev and held-out, by event (Policy, LD, PF) and by source type
    (news, think tank, government, journal, unknown), with `n` in every cell.
  * The duplicate pair counts as two cases, as `INDEX.md` does, and is flagged.
* **Options.** A: these definitions, with macro as the headline (recommended), so that `pf-021`'s
  27,921 evidence characters do not outweigh `pf-026`'s 760. B: the same, with micro as the
  headline.

#### 5. The record run and its cost

* **Routes and versions.** `card.select` 1.0.0 and `card.markup` 1.0.0 (`CardSelector`'s defaults;
  `prompts.lock.json`). Both are `complex_reasoning`, which dev routes to
  `anthropic.claude-haiku-4-5-20251001-v1:0` (profile `us.anthropic...`, us-east-1, `max_tokens`
  8192). Temperature is unset, so the route's own applies; the report records null and says so. The
  harness runs the model as `cut` does.
* **Calls.** 30 distinct cards, so 30 `card.select` and 30 `card.markup` calls: 60, or up to 120 if
  every call needs its one repair. Run one at a time.
* **Prices, from `config/model_pricing.yaml`.** Haiku 4.5 costs $0.001 per 1k input tokens and
  $0.005 per 1k output tokens (`as_of` 2026-10-27).

| Calls | Input (measured bytes; tokens at 4 bytes each) | Output (assumed) | Cost |
|---|---|---|---|
| 30 select | 771,541 B of numbered snapshots and needs, plus 30 x 5,851 B of system prompt and tool schema = 947,071 B, about 236,800 tokens: $0.237 | 30 x 500 tokens: $0.075 | $0.31 |
| 30 markup | 162,544 B (the paragraphs the coach's segments touch, standing in for the model's selection, plus 600 B each) plus 30 x 4,218 B = 289,084 B, about 72,300 tokens: $0.072 | 30 x 2,000 tokens: $0.300 | $0.37 |
| **One recording** | | | **about $0.68**; about $1.37 if every call is repaired once |

* **Dev's $2 daily budget.** The guard admits a call while today's spend, plus the calls in
  flight, plus this call's ceiling stays within $2.00.
  * A call's ceiling counts one token per byte of its variables plus `max_tokens` at the output
    price.
  * The largest is `pf-014`'s select: 139,087 B x $0.001/1k + 8,192 x $0.005/1k = $0.180.
  * The calls run one at a time, so every call is admitted while the day's spend is at most $1.82.
  * The sum of all 60 ceilings is $3.39 (select $2.00, markup $1.39). That is a bound the guard
    reserves one call at a time, not a spend.
  * So one recording fits $2 on a day with no other dev model spend. **No override is recommended.**
* **If the PM wants headroom anyway,** the one override is `DEBATE_MODELS__BUDGET_USD_DAILY=4` on
  the record command line only, never in `.env` or the shell, as in v1-e32-t66's round one. The
  monthly $50 stands. Recording does not resume, so a run the budget stops midway is recorded again
  from the start; this session does not propose building resumption.
* **Conditions.**
  * The operator runs it, with dev Bedrock credentials, on a day that is not a Wednesday. Expected
    runtime is about 10 to 20 minutes.
  * Then a replay with no calls, which must reproduce the record's metrics. The replay's report is
    the one committed.
  * A `BUDGET_EXCEEDED_ERROR` or `MODEL_ACCESS_DENIED` goes back to the PM before anything is run
    again.
  * The exact hand-off block comes when the harness is built.

#### 6. Scope

`constraints.packages` lists `[evals, debate_core.evidence]`.

* **A (recommended): follow the parser evaluation's layout.**
  * New: `tests/evals/card_spans/`, holding `metrics.py`, `split.json`, the runner, `report.py`,
    the invented corpus, the tests, and `reports/` with the committed baseline pair;
    `scripts/run_card_span_eval.py`, the entry point.
  * Used read-only, unchanged: `scripts/golden_snapshots.py`;
    `debate_cli.container.ServiceContainer`'s `settings`, `budget_run()` and `usage_log()`, with
    `debate_core.integrations.models.factory.build_model_router` given the local cassette folder
    (as `_build_card_model_router` does); and `CardSelector`, `EvidenceExtractor`,
    `place_evidence_on_card` and `EvidenceVerifier` with t01's in-memory stores.
  * No change is planned in `debate_core.evidence`.
  * The spec's paths then change. ac1's command becomes
    `uv run scripts/run_card_span_eval.py --split all --model-mode replay`. The nodes' outputs and
    test paths move to `tests/evals/card_spans/`. The baseline artifact becomes
    `tests/evals/card_spans/reports/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json`
    (`:` written as `-`), with `contentMatch: unsupported_text_rate`.
* **B: a top-level `evals/` as the spec writes it.** It needs `pyproject.toml` (`testpaths`,
  pyright's `include`) and ci.yml's path filter. Each of those makes the affected set the whole
  selection, and both are outside this task.

**What stays open after the build, whichever is chosen.** ac1, the runner node's command, the
baseline recording and the coach's worst-case review need the operator's recording first. The
session builds and tests everything else, then hands over the record command. The Goal stays
`InProgress` until the operator's record and replay results come back.

**Reply with:** `1A 2A 3A 4A 5A 6A` (or the letter chosen for each). For 3, say whether the
duplicate pair is kept (recommended) or `policy-016` is retired. For 5, say "no override" or
"override $4 authorized".

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `metrics` | Done | `tests/evals/card_spans/metrics.py`; 23 unit tests on invented text, every count by hand. |
| `runner` | Done | `tests/evals/card_spans/runner.py`, `corpus.py`, `split.py`, `split.json` and `scripts/run_card_span_eval.py`. The golden corpus replays offline from the operator's cassettes (2026-12-03). |
| `reports` | Done | `tests/evals/card_spans/report.py`; 19 tests, the unsupported-text failure included. |
| `baseline` | Done | The operator's two recordings and replays (2026-12-03), the two replay reports committed (`264216a`), and the coach's review of Sonnet's five lowest-F1 cards. Haiku's three cards not shared with Sonnet are pending the coach and do not block the node (PM, 2026-12-03). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | Operator, 2026-12-03, run as ruling 6 words it. `uv run scripts/run_card_span_eval.py --split all` replayed the golden corpus with no call and printed "this replay reproduces the recording". It wrote `tests/evals/baselines/card_spans/<prompt-versions>__<model>.json` and `.md` for each route, with per-card rows and aggregates. Both are committed. |
| ac2 | PASS | Selection P/R/F1, underline P/R, read-text completeness (in place of warrant completeness, ruling 1) and `unsupported_text_rate`, each by event (Policy, LD, PF) and source type: `test_span_report.py` (19 passed). |
| ac3 | PASS | `test_one_changed_evidence_character_reports_unsupported_text_and_exits_non_zero`: one evidence character changed on `ld-901` → exit 1, `unsupported_text_rate` 1/3, `EVIDENCE_NOT_SNAPSHOT_TEXT`. |
| ac4 | PASS | The report records the split and `split.json`'s SHA-256, prompt ids, versions and body digests, `model_id`, `max_tokens` and `temperature`: `test_the_report_records_versions_route_and_split_and_has_markdown_beside_it`, `test_span_report.py`. |
| metrics: metric unit tests pass | PASS | `pytest tests/evals/card_spans/test_span_metrics.py` → 23 passed (spec path `evals/tests/…`, see Deviations). |
| runner: eval runs offline on replay cassettes | PASS | Golden corpus, operator, 2026-12-03: both replays reproduced their recordings: 30 cards (31 cases), Haiku 67 calls, Sonnet 70 calls, none made. Invented corpus in CI: `test_card_span_runner.py` → 21 passed. |
| reports: report tests pass | PASS | `pytest tests/evals/card_spans/test_span_report.py` → 19 passed. |
| baseline: operator records baseline cassettes | PASS | Operator, 2026-12-03 (a Thursday, after v1-e40-t19's timed runs). Record lines: "30 cards (31 cases), 67 calls, 8 repairs, unsupported_text_rate 0.000" (Haiku 4.5, `--max-cost 2`); "30 cards (31 cases), 70 calls, 10 repairs, unsupported_text_rate 0.000" (Sonnet 4.6, `--route deep_audit --max-cost 5`, daily limit $6 on that line only). No `BUDGET_EXCEEDED_ERROR` or `MODEL_ACCESS_DENIED`. Cassettes are in `~/.debate-intelligence/golden-cassettes/<route>/`, outside the repository (ruling 2). Each replay: "this replay reproduces the recording". |
| baseline: baseline report committed | PASS | `264216a`: `tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json` and `…__anthropic.claude-sonnet-4-6.json`, each with its `.md`. Both contain `unsupported_text_rate` (0.0) and are replays at `75e0399`. Before the commit, all 168 string values in each were checked against an allow-list (case IDs, events, source types, splits, need-alignment labels, refusal codes, prompt IDs, versions, digests, model IDs, dates): none fell outside it. Each `.md` equals `render_markdown` of its `.json`. The path is the PM's (review of the build, 2026-12-02). |
| baseline: coach reviews worst-scoring cases | PASS | The coach, 2026-12-03: Sonnet's five lowest-F1 cards (ld-009, ld-011, pf-022, pf-027, pf-021) are all genuine model misses. No labelling error, so no label changes. Haiku's lowest five share ld-011 and pf-022 with those. pf-001, pf-014 and policy-005 are pending the coach; the PM ruled they do not block the criterion. See *Baseline results*. |

**Red run.** `ecc58c1` committed the tests with a skeleton that refuses nothing: 63 failed, 6
passed. A few failed on a KeyError or a missing file, because the skeleton returned empty structures
and wrote no report. Green at `3e4d6d2`: 69 passed. Then `31efb99` strengthened two tests: 72
passed.

**Planted breaks**, each applied alone to the committed code, the four test files run, then the
file restored from HEAD. All 14 were caught on an assertion; none crashed.

| Planted break | Caught by |
|---|---|
| Word breaks scored (a span counted across a word break) | 8 tests, e.g. `test_a_selection_that_runs_on_over_a_paragraph_break_loses_no_precision`, and the runner's hand counts |
| Read stretches not joined across a word break | `test_highlights_separated_only_by_a_word_break_are_one_read_stretch`, the order test, and the LD hand counts |
| The duplicate pair scored twice (no grouping) | `test_the_duplicate_pair_is_cut_once_and_counted_as_one_card`, ac3's rate (1/4, not 1/3), the detail test |
| A held-out case in the default dev run | `test_the_default_run_is_the_dev_split_and_asks_nothing_about_a_held_out_card`, `test_split.py` |
| Unsupported text not failing the run | ac3's runner test (exit 0, not 1), `test_one_unsupported_card_reports_a_rate_above_zero_and_exits_one` |
| A cassette folder inside a checkout accepted | Both checkout tests' `--cassettes` cases (message, then exit 0 not 2) |
| A snapshot folder inside a checkout accepted | Both checkout tests' `--snapshots` cases |
| A detail folder inside a checkout accepted | `test_a_folder_that_would_work_is_refused_when_it_lies_inside_a_checkout[--detail-detail]` |
| Evidence compared in the matching form (case folded) | `test_a_difference_the_matching_form_would_forgive_is_still_unsupported` |
| Coverage threshold 60%, not 80% | `test_a_stretch_is_covered_at_eighty_percent_and_not_below`, `test_coverage_counts_scored_characters_only` |
| A refusal not recognised | `test_a_refused_selection_scores_zero_is_counted_and_does_not_fail_the_run` |
| The replay not compared with its recording | `test_a_replay_says_whether_it_reproduces_the_recording` |
| Another model's cassettes accepted on a route | `test_cassettes_another_model_answered_are_not_scored_as_this_routes` |
| `CARD_INCOMPLETE` allowed on a card nothing refused | `test_an_incomplete_card_is_a_problem_unless_a_model_answer_was_refused` |

**Real corpus, counts only.** `split.json` covers the 31 cases exactly. The harness groups them
into 30 cards, the one pair being `policy-002` and `policy-016`. dev is 20 cards (20 cases);
held-out is 10 cards (11 cases). All 30 snapshots load with every digest checked. The dev settings
with `--max-cost 5` resolve to per-run $5, daily $2 and monthly $50; with
`DEBATE_MODELS__BUDGET_USD_DAILY=6`, the daily limit is $6. The candidate route resolves to
`anthropic.claude-sonnet-4-6`. No AWS client was built.

**Checks before this report**, run at `33ff0d5`'s tree (the code and tests unchanged since
`31efb99`), from the worktree:

| Check | Result |
|---|---|
| `uv run --frozen ruff check .` | All checks passed |
| `uv run --frozen ruff format --check .` | 2180 files already formatted |
| `uv run --frozen pyright` (whole project, after the last format) | 0 errors, 0 warnings, 0 informations |
| `uv run --frozen lint-imports` | Contracts: 20 kept, 0 broken |
| `uv run --frozen python scripts/check_thin_handlers.py` | OK: 74 CLI command and API route handlers within 25 statements |
| `uv run scripts/validate_specs.py` | OK: 692 files, 41 epics, 629 tasks, 22 releases |
| `uv run --frozen python scripts/docs_index.py --check-descriptions` | All 73 indexed documents under docs/ have a description |
| `uv run --frozen python scripts/check_links.py` | OK: 3963 relative links and anchors in 685 Markdown files |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | OK: no `#` comments in 746 shell code blocks in 263 Markdown files |
| `pytest tests/evals/card_spans -n 0` | 72 passed in about 2.7 s |
| `uv run scripts/affected_tests.py --run --slow` under `hard_stop.py 115` | 74 of 790 test files chosen. Stopped at the 115-second limit about 95% of the way through (exit 124), with no failure or error mark before the cut. The PR's CI runs the whole set. |

**Checks after the baseline (2026-12-03).** These ran on the tree with the two reports committed
(`264216a`), the Goal set to `Succeeded` and this report. No code or test changed since `31efb99`.

| Check | Result |
|---|---|
| `uv run --frozen ruff check .` / `ruff format --check .` | All checks passed / 2182 files already formatted |
| `uv run --frozen pyright` (whole project) | 0 errors, 0 warnings, 0 informations |
| `uv run --frozen lint-imports` | Contracts: 20 kept, 0 broken |
| `uv run --frozen python scripts/check_thin_handlers.py` | OK: 74 handlers within 25 statements |
| `uv run scripts/validate_specs.py` | OK: 692 files, 41 epics, 629 tasks, 22 releases |
| `uv run --frozen python scripts/docs_index.py --check-descriptions` | All 73 indexed documents have a description |
| `uv run --frozen python scripts/check_links.py` | OK: 3963 relative links and anchors in 687 Markdown files |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | OK: no `#` comments in 746 shell code blocks in 265 Markdown files |
| `affected_tests.py --diff 75e0399` (the reports' commit): its 32 files plus `tests/evals/card_spans`, under `hard_stop.py 115` | 1883 passed in 59 s |

## Baseline results (2026-12-03)

The comparison the routing decision needs, both recordings, read from the committed replay reports.
The recordings are Haiku 4.5 on `complex_reasoning` and Sonnet 4.6 on `deep_audit` (`stand_ins`),
both with prompts `card.select` 1.0.0 and `card.markup` 1.0.0 and split digest `0ed2ad97…`.

**The routing decision is not the session's.** The PM puts the dev-split comparison to the coach and
the product owner. The account's 5.x model quotas still read 0.0 on 2026-12-03, and v1-e41-t20 is
`Blocked`. So the choice today is between Haiku 4.5 and Sonnet 4.6, and a later move to the 5.x
routes records this evaluation again on the new routes.

### Dev split first (20 cards), held-out beside it (10 cards, 11 cases)

Macro is the headline (mean per card) and micro is pooled. Read-text completeness's ruled aggregate
is the pooled one: dev has 371 coach read stretches on 19 cards; held-out has 194 on 9.

| Metric | Haiku dev macro / micro | Sonnet dev macro / micro | Haiku held-out macro / micro | Sonnet held-out macro / micro |
|---|---|---|---|---|
| Selection precision | 0.944 / 0.899 | 0.760 / 0.759 | 0.533 / 0.367 | 0.779 / 0.781 |
| Selection recall | 0.189 / 0.122 | 0.279 / 0.251 | 0.045 / 0.022 | 0.241 / 0.139 |
| **Selection F1** | **0.283** / 0.215 | **0.362** / 0.378 | **0.064** / 0.042 | **0.321** / 0.237 |
| Underline precision | 0.617 / 0.527 | 0.381 / 0.377 | 0.305 / 0.352 | 0.531 / 0.504 |
| Underline recall | 0.158 / 0.123 | 0.298 / 0.274 | 0.077 / 0.055 | 0.286 / 0.266 |
| Read-text completeness | 0.169 / **0.156** | 0.356 / **0.358** | 0.082 / **0.093** | 0.379 / **0.314** |
| Need alignment "direct" | 0.700 | 0.800 | 0.700 | 0.700 |
| Underline recall within the model's selection (diagnostic) | 0.797 / 0.717 | 0.833 / 0.829 | 0.741 / 0.863 | 0.812 / 0.767 |

| Per split | Haiku dev | Sonnet dev | Haiku held-out | Sonnet held-out |
|---|---|---|---|---|
| Cards (n) | 20 | 20 | 10 | 10 |
| Refused | 0 | 0 | 1 (policy-005) | 0 |
| Unsupported text | 0 | 0 | 0 | 0 |
| Calls / repairs | 44 / 4 | 47 / 7 | 23 / 4 | 23 / 3 |
| Cost / cost per card | $0.2505 / $0.0125 | $0.9076 / $0.0454 | $0.2788 / $0.0279 | $0.7531 / $0.0753 |

The whole corpus (30 cards) costs $0.5293 for Haiku ($0.0176 per card) and $1.6608 for Sonnet
($0.0554 per card, 3.1 times as much). Both are at the committed prices of
`config/model_pricing.yaml`.

**What the numbers say:**
* **Sonnet scores higher on dev**, on selection F1, underline recall and read-text completeness
  (0.358 against 0.156 pooled). Haiku has the higher precision on dev, because it selects very
  little.
* **Haiku falls away on held-out.** Selection F1 drops from 0.283 to 0.064, and it has the one
  refusal (policy-005). Sonnet holds: 0.362 on dev, 0.321 on held-out.
* **Both models cut far too little.** Selection recall is 0.19 to 0.28 on dev.
* **Neither recording quotes unsupported text.**

No prompt was edited on any of these results.

### Selection boundaries inside a word (item 4)

Counted offline, with no call. The model's offsets come from the local detail files
(`~/.debate-intelligence/golden-eval/<stem>/detail.json`), and the characters from the
digest-checked snapshot copies. Only counts and case IDs were printed. A boundary is inside a word
when the characters on both sides of it in the snapshot text are letters or digits.

| Ranges | Ranges counted | Starts inside a word | Ends inside a word | Cards with either |
|---|---|---|---|---|
| Coach's segments (golden) | 53 on 30 cards | 0 | 0 | 0 |
| Haiku 4.5 passages | 32 on 29 cards | 6 | 5 | 8: ld-003, ld-007, pf-003, pf-004, pf-014, policy-002, policy-014, policy-015 |
| Sonnet 4.6 passages | 59 on 30 cards | 4 | 8 | 7: ld-007, ld-011, ld-016, pf-003, pf-027, policy-005, policy-015 |

The coach never starts or ends a selection inside a word; both models do, on about a quarter of
their cards. Sonnet's ld-011 starts inside a word, which is what the coach saw.

**Underline and highlight spans are another matter.** The coach's own spans sometimes end inside a
word:
* underline: 2 starts and 27 ends inside a word, of 1,551 spans (8 cards);
* highlight: 5 starts and 38 ends inside a word, of 789 spans (13 cards).

Reading part of a word is a choice a coach makes. The models do it far more often:

| Model | Underline starts / ends inside a word | Highlight starts / ends inside a word |
|---|---|---|
| Haiku | 21 / 21 of 49 | 35 / 30 of 56 |
| Sonnet | 35 / 57 of 127 | 72 / 71 of 126 |

So a rule that snaps every span to whole words would undo the coach's deliberate cuts too.

**Nothing after the model snaps a boundary to a word.** The model answers with offsets into a
numbered paragraph (`debate_core/evidence/selection_contract.py`, `SelectedPassage` and the markup
span). `NumberedSnapshot.evidence_selection` and `markup_spans` turn them into snapshot offsets
(`debate_core/evidence/numbered_snapshot.py`), and `EvidenceExtractor.extract`
(`debate_core/evidence/extractor.py`) slices the snapshot at exactly those offsets. `CardService`
(`debate_core/application/card_service.py`) passes them through unchanged. The only word-edge rule
in the evidence package is `negation.py`'s flag on cuts that remove a negation, which never moves a
boundary.

A proposed fix is under *Follow-up work*. The renderer and the prompts are unchanged in this task.

### The coach's review (2026-12-03), restated without card text

All five of Sonnet's lowest-F1 cards are **genuine model misses**; none is a labelling error, so no
label changes. The figures beside each are scored characters from the local files.

| Card | Split | The coach's reading | Measured |
|---|---|---|---|
| ld-009 | dev | The cut is far too short, and the tag is about as long as the highlighted evidence. | Sonnet's cut is 0.34 of the coach's and misses it entirely. Tag/highlight 0.74 (coach's own card 0.26). |
| ld-011 | held-out | The cut starts in the middle of a word, the tag is longer than the highlighted evidence, and too little of the article is cut. | Starts inside a word (above). Cut 0.29 of the coach's, no overlap. Tag/highlight 0.76 (coach 0.10). |
| pf-022 | dev | The tag is longer than the evidence, and the cut is from a different part of the article, on a neighbouring topic rather than the one the card is about. | No overlap with the coach's segments. Tag/highlight 0.56 (coach 0.18). |
| pf-027 | dev | A different part of the article; everything it cut is highlighted; the highlighting does not match the tag's claim; the tag is far too long. | No overlap. 41% of the cut is highlighted, more than any of the coach's 30 cards (their median is 12%, their highest 39%). Ends inside a word. |
| pf-021 | held-out | Closer; the tag is still long, and the cut is too short against the expected card. | Selection F1 0.09. Cut 0.05 of the coach's. Tag/highlight 0.50 (coach 0.25). |

Haiku's lowest five are ld-011, pf-001, pf-014, pf-022 and policy-005, all at selection F1 0.
- **Reviewed for Sonnet:** ld-011 and pf-022. The coach's calls were on Sonnet's cuts. Haiku's cuts
  of these two also miss the coach's segments entirely. On pf-022, both models selected the same
  number of scored characters (787), which suggests the same wrong passage. Whether the same verdict
  applies to Haiku's cuts is the coach's to say.
- **Refused:** policy-005, so it has no card to review.
- **Pending the coach:** pf-001, pf-014 and policy-005. The PM relays the calls, and they go in an
  append-only dated section below.

### Findings for the next `card.select` / `card.markup` version (dev split only)

The coach's four patterns, measured over the 30 cards. Each count is of cards.

1. **The tag is too long for the read text.**
   - Sonnet's tags are a median 151 scored characters and Haiku's 128, against the coach's 53. Each
     model's tag is more than twice the coach's on 24 of 30 cards (Sonnet) and 19 of 29 (Haiku).
   - Against the highlighted text, the tag is a median 0.55 of it for Sonnet and 1.36 for Haiku. On
     the coach's cards it is 0.17, and never more than 0.75.
   - So a tag of the coach's length, one claim sentence, is the change for both prompts.
2. **The cut is too short.**
   - The model selects a median 0.35 of the coach's scored characters (Sonnet) and 0.13 (Haiku).
   - It selects under half on 18 cards for Sonnet (11 on dev) and 26 for Haiku (18 on dev).
   - This is the recall gap behind the low F1. `card.select` should be told to take the whole warrant
     and its context, not the one sentence that states the claim.
3. **The wrong passage is chosen.**
   - The model's selection does not overlap the coach's segments at all on 4 cards for Sonnet
     (ld-009, ld-011, pf-022 and pf-027; three on dev) and 4 for Haiku (ld-011, pf-001, pf-014 and
     pf-022; one on dev).
   - The coach saw this on pf-022 and pf-027: the model took a neighbouring topic of the same
     article.
   - On all eight, the model still labelled its need alignment "direct" or "partial", so it did not
     notice the miss.
4. **The whole cut is highlighted.**
   - The coach highlights a median 12% of a cut, never more than 39%. Sonnet highlights a median 38%
     and Haiku 30%.
   - It is every character of the cut on Haiku's pf-014 and Sonnet's policy-005 (for Sonnet, the
     cards over 75% are policy-005 alone, plus pf-027 at 41%).
   - `card.markup` should be told that highlighting is the few words read aloud, a fraction of the
     underlining.

Boundaries inside a word (above) are a fifth finding. Per ruling 1, the read-text guidance (F3) goes
into the same `card.markup` version. Tuning is on the dev split only.

## Files changed

* `tests/evals/card_spans/`: the harness:
  * `metrics.py`, the scoring;
  * `split.py` and `split.json`, the fixed split;
  * `corpus.py`, reading the corpus and refusing folders inside a checkout;
  * `runner.py`, the cut through `CardService` and the counting router;
  * `report.py`, the report and its Markdown;
  * `invented_corpus.py` and four test files.
* `scripts/run_card_span_eval.py`: the entry point. It handles options, replay and record routers,
  the report, the local detail, the DOCX for the coach, and the comparison of a replay with its
  recording.
* `tests/evals/baselines/card_spans/`: the two replay reports, JSON and Markdown, from the operator's
  recordings of 2026-12-03 (`264216a`).
* `docs/session-reports/v1-e09-t03-span-eval-harness.md`: this report.
* `plan_specs/v1/e09-v1-quality-pilot/t03-span-eval-harness.yaml`: the status, `InProgress`.

## Deviations from the spec

All of these follow the PM's ruling of 2026-12-02. The PM amends the spec in the next batch
(ruling 6): `constraints.packages`, ac1's command, the nodes' outputs and the baseline artifact.

* **Packages (ruling 6).** `tests/evals` and `scripts`, not `evals` and `debate_core.evidence`.
  Nothing in `debate_core.evidence` changed.
* **Paths (ruling 6).**

  | Spec | Built |
  |---|---|
  | `evals/card_spans/metrics.py` | `tests/evals/card_spans/metrics.py` |
  | `evals/card_spans/__main__.py` | `scripts/run_card_span_eval.py` |
  | `evals/card_spans/split.json` | `tests/evals/card_spans/split.json` |
  | `evals/card_spans/report.py` | `tests/evals/card_spans/report.py` |
  | `evals/tests/test_span_metrics.py` | `tests/evals/card_spans/test_span_metrics.py` |
  | `evals/tests/test_span_report.py` | `tests/evals/card_spans/test_span_report.py` |
  | ac1: `uv run python -m evals.card_spans --split all --model-mode replay` | `uv run scripts/run_card_span_eval.py --split all` (replay is the default) |
  | `evals/reports/<prompt-versions>__<model>.json` | `tests/evals/baselines/card_spans/<prompt-versions>__<model>[__<split>].json` |
  | baseline artifact `evals/reports/baseline.json` | One replay report per model in `tests/evals/baselines/card_spans/` (ruling 5: keyed by model) |

* **Cassettes (ruling 2).** They go in `~/.debate-intelligence/golden-cassettes/<route>/`, never
  `tests/fixtures/model_cassettes/card/`, which is dropped. The harness refuses any cassette,
  snapshot or detail folder inside a checkout.
* **Warrant completeness becomes read-text completeness (ruling 1).** A coach read stretch is
  covered when at least 80% of its scored characters are inside the model's underlining. The
  report pools this over the stretches (the ruled aggregate) and also shows the per-card mean.
  `ld-007` and `pf-024` are n/a.

## Decisions and assumptions

* **What counts as a refusal.** An answer refused after its repair (`MODEL_OUTPUT_INVALID`, or a
  `SPAN_MISMATCH` with no verifier code) counts as a refusal. That card scores 0 on every metric
  that applies and is counted in `refused`. A refused markup makes the whole card refused, since the
  card has no marks to score.
* **Allowed verifier codes.** The fresh verification may give `CITATION_UNVERIFIED` on every card,
  because the cite is the team's. It may give `CARD_INCOMPLETE` only where an answer was refused.
  Any other code counts as unsupported text, and so does a span outside the evidence. A card that
  quotes nothing holds no unsupported text.
* **Where ac3's seam sits.** The injection seam (`card_seam`) changes the cut card after
  `CardService` and before the harness's own checks. The checks recompute the evidence from the
  snapshot at the model's offsets, so they never trust the cut.
* **One cassette folder per route.** Cassette keys do not name the route, so each route gets its
  own folder. A replay also stops (exit 2) when its cassettes were answered by a model other than
  the route's. Without that check, Haiku's answers filed under `deep_audit` would be reported as
  Sonnet's.
* **What a recording writes.** A recording writes its report only to the local detail folder, as
  `record-report.json`. The replay compares its measurements (everything but run date, mode and
  commit) with that file. If they differ, it exits 2 and writes no report. So the committed report
  is always the replay's (ruling 2).
* **The record router.** It is built from the `dev` settings with the routing file set to
  `config/model_routing.dev.yaml` and `--max-cost` as the per-run limit. The candidate goes on the
  `deep_audit` route by `stand_ins`, as v1-e32-t43 built it. Only the daily limit is lifted, and
  only on that command line.
* **The local detail** is in `~/.debate-intelligence/golden-eval/<stem>/`:
  * `detail.json` holds the model's offsets, tag, role, alignment and rationales per card.
  * `lowest-f1/` holds the five lowest-selection-F1 cards, ties broken by case ID. Each is rendered
    by the platform's renderer as `<rank>-<case>.model.docx`, beside a copy of that case's
    `expected.docx`.
  * A card the renderer refuses (for example, a refused one with no evidence) is listed on the
    console as not rendered.
* **The invented corpus** lives in a Python module and is written to the folder format under
  `tmp_path` at test time. Its cassettes are recorded there through the production `CardSelector`
  from hand-written answers. Nothing invented is committed as a snapshot or cassette file.
* **Two tests added after green (`31efb99`).** The first checkout test passed the golden fixtures
  folder. That folder has no cassettes or snapshots, so the run would have stopped even with the
  refusal removed. A new test marks the world's own working folders as a checkout, so only the
  refusal can stop the run. Both tests also check the message. The second new test covers a replay
  of another model's cassettes. The planted breaks above show both failing.

## Operator follow-ups

**Done, 2026-12-03:** recordings 1 and 2 and their replays (see *Acceptance criteria*), and the
coach's review of Sonnet's five cards. **Still open:** the coach's call on Haiku's pf-001, pf-014
and policy-005. Block 3's first folder opens them. The blocks below are kept as they were run.

Not on a Wednesday. Both recordings are authorized by the PM's ruling of 2026-12-02 (item 5), and
again in the PM's review of the build (2026-12-02). Run them only after v1-e40-t19's timed runs have
finished, never alongside them. The blocks cannot check that, so it is yours to confirm before
pasting.
Each block stops before any call:
* if a `DEBATE_` variable is set;
* if it is a Wednesday;
* if the `debate-dev-bedrock` profile is not logged in.

Each records, then replays with no call. The replay must print "reproduces the recording". It writes
the report into `tests/evals/baselines/card_spans/`, and the next session commits it. A
`BUDGET_EXCEEDED_ERROR` or `MODEL_ACCESS_DENIED` goes back to the PM. Paste each block's console
lines and `git status`; they hold counts and the report's file name, no article text.

**1. The baseline as routed: `complex_reasoning` on Haiku 4.5.** It makes about 60 calls, sequential,
and should take roughly 5 to 15 minutes. The estimate is about $0.68, or about $1.37 if every call
is repaired once. `--max-cost 2` is the binding cap. No override is needed.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t03-span-eval-harness
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday; the PM's ruling keeps the record run off Wednesdays"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; else uv run scripts/run_card_span_eval.py --split all --model-mode record --max-cost 2; R=$?; if [ "$R" = "2" ]; then echo "STOP: the recording stopped before scoring; paste the lines above"; else uv run scripts/run_card_span_eval.py --split all; git status --short; fi; fi
```

**2. The candidate: `card.select` and `card.markup` on the `deep_audit` route (Sonnet 4.6).** It
makes about 60 calls, roughly 10 to 25 minutes. The estimate at the committed prices
($0.003 / $0.015 per 1k tokens) is about $2.05, or about $4.1 if every call is repaired once. That
does not fit dev's $2 daily budget, so `DEBATE_MODELS__BUDGET_USD_DAILY=6` is set on the record
command line only (authorized). The guard's largest single-call reservation is pf-014's select, at
about $0.66. `--max-cost 5` is the binding cap, and the monthly ceiling stands.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t03-span-eval-harness
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday; the PM's ruling keeps the record run off Wednesdays"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; else DEBATE_MODELS__BUDGET_USD_DAILY=6 uv run scripts/run_card_span_eval.py --split all --model-mode record --route deep_audit --max-cost 5; R=$?; if [ "$R" = "2" ]; then echo "STOP: the recording stopped before scoring; paste the lines above"; else uv run scripts/run_card_span_eval.py --split all --route deep_audit; git status --short; fi; fi
```

**3. The coach's review, after 1 and 2.** This opens the five lowest-F1 cards for each model, each
beside its `expected.docx`. For each case, the coach says whether it is a labelling error (fix the
label) or a genuine model miss (keep, and note it in the report). The comparison is read on the dev
split first, with held-out beside it (ruling 5).

```bash
open ~/.debate-intelligence/golden-eval/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0/lowest-f1 ~/.debate-intelligence/golden-eval/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6/lowest-f1
```

The session's check results are recorded under *Acceptance criteria*, in *Checks before this
report*.

## Follow-up work

* **F3, the markup prompt's read-text guidance (ruling 1).** This is for a later `card.markup`
  version, tuned on the dev split only.
* **The spec amendment of ruling 6.** It covers `constraints.packages`, ac1's command, the nodes'
  outputs and the baseline artifact (see *Deviations*). It also covers the Goal's wording,
  "warrant completeness" → read-text completeness.
* **A deterministic boundary snap for selections (proposed, for the PM to place).**
  - The coach never starts or ends a selection inside a word. Both models do, on about a quarter of
    their cards.
  - A pure function in `debate_core.evidence` would widen a passage's start back and its end forward
    to the edges of the word it falls in. It would sit where `NumberedSnapshot.passage_range` maps
    offsets, before extraction, and record that it moved a boundary.
  - It stays deterministic and quotes only snapshot text, so ADR-0006 holds.
  - Markup spans should not be snapped this way: the coach ends spans inside a word deliberately
    (27 of 1,551 underline spans and 38 of 789 highlights end inside a word). Spans are better left
    to the next `card.markup` version below, or to a narrower rule the coach agrees.
  - The alternative to the snap is to leave selections to the prompt as well.
* **The next `card.select` / `card.markup` version.** It covers the four findings under *Baseline
  results* (tag length, cut length, wrong passage, highlight density), the boundaries and F3. It is
  tuned on the dev split only and measured with this harness against the two baselines.
* **Recording again on the 5.x routes.** Once v1-e41-t20 unblocks (the account's 5.x quotas read
  0.0 on 2026-12-03), any route move records this evaluation again on the new route and commits its
  replay report beside these two.
* **The coach's calls on Haiku's pf-001, pf-014 and policy-005.** The PM relays them, and they are
  appended below in a dated section.
* **The routing decision.** Prod's routing file reserves a decision for this task: whether
  `complex_reasoning` moves to Sonnet 4.6 before the student release. That decision is not the
  session's. The PM puts the two reports' dev-split comparison to the coach and the product owner
  (PM review of the build, 2026-12-02; context of 2026-12-03). The comparison is under *Baseline
  results*.

## Addendum 2026-12-03: the coach's calls on Haiku's pending cards

Appended after the report above. Earlier sections that say these cards are pending the coach are
left as written. The coach gave his calls in the session on 2026-12-03, after opening Haiku's
lowest-F1 DOCX files beside each case's `expected.docx`. They are restated here in my words, with no
card text. The counts beside them come from the local detail file and the digest-checked snapshot
copies; only counts were printed.

| Card | Split | The coach's call | Measured (Haiku 4.5) |
|---|---|---|---|
| pf-001 | held-out | **Genuine model miss.** Only about six words are highlighted, the tag is much longer than the highlighted text, and the card is much shorter than the expected one. | 6 whole words highlighted, plus 2 part-words. The tag is 18 words. The cut is 84 words against the coach's 551, with no overlap. |
| pf-014 | held-out | **Genuine model miss: no card was really cut.** Only three whole words are in it, and it opens on a stray letter left over from the word before. | The cut is 3 whole words after one part-word: it starts inside a word, one of Haiku's 6 such starts. Every character is highlighted. The tag is 21 words; the coach's cut is 632 words. |
| policy-005 | held-out | **Genuine model miss: no card was cut.** The card has no words, yet it shows a tag, and it misses the expected card entirely. | Haiku's selection was refused after its repair (`MODEL_OUTPUT_INVALID`), so the card has no evidence (`CARD_INCOMPLETE`) and scores 0 on every metric. Sonnet cut this card. |

None of the three is a labelling error, so no label changes. Haiku's lowest five, with the coach's
calls:
* pf-001, pf-014 and policy-005: genuine model misses.
* ld-011 and pf-022: called genuine misses on Sonnet's cuts. Haiku's cuts of both also miss the
  coach's segments entirely.

**Why the policy-005 card has a tag.** `CardService.cut_card` starts every card with the research
need as its tag (`packages/debate_core/src/debate_core/application/card_service.py:134`). Only a
selection that is answered replaces it with the model's tag (line 144). When the selection is
refused, the card keeps the need as its tag, and the renderer draws it in the tag's place. The model
wrote no tag for it. The detail file confirms this: it records no model tag for policy-005.

**Follow-ups:**
* **The harness's DOCX for a refused card**, here: it should be labelled as refused, or the tag left
  blank, so the coach is not shown the need as if it were the model's tag. That is a small change in
  `scripts/run_card_span_eval.py`, for the PM to place.
* **Whether `cut` should show the research need as the tag of a card whose selection was refused**,
  in the product: a question for the epic that owns `CardService` (v1-e05). Nothing was changed in
  this task.
* **pf-014's opening fragment** is the selection-boundary finding under *Baseline results*.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. ac1 to ac4 and all four nodes pass, and the Goal is `Succeeded`.

* **The harness is built as ruled on 2026-12-02 (items 1 to 6).**
  * The platform's own `CardService` is scored in scored characters, by event, source type and split.
  * Read-text completeness stands in place of warrant completeness.
  * The fixed split is 20 dev cards and 10 held-out (11 cases).
  * The cassettes live outside every checkout, and a folder inside one is refused.
  * The report of record is always the replay.
* **The evidence.**
  * Red: 63 failed.
  * 14 planted breaks were caught, the PM's five among them.
  * The two tests strengthened after green are explained, and earn their place.
* **The baseline.**
  * Both recordings replay exactly, with no call. Neither quotes unsupported text.
  * Both reports are committed.
  * The PM re-checked every string in both: 168 each, of which the only long ones are three SHA-256
    digests, with no text.
* **The comparison is clear.** Sonnet 4.6 beats Haiku 4.5:
  * on dev selection F1, 0.362 against 0.283;
  * on held-out, 0.321 against 0.064;
  * on pooled read-text completeness, 0.358 against 0.156.

  It refused nothing, at 3.1 times the cost per card ($0.055 against $0.018). Both cut far too
  little.
* **Item 4's boundary measurement is a real find.** The coach never starts or ends a selection inside
  a word; both models do on about a quarter of their cards. The point that the coach ends underline
  and highlight spans inside a word on purpose, so a snap must not touch spans, is exactly right.
  The code path showing nothing snaps a boundary is accepted.
* **The findings are measured.** Tag length, cut length, the wrong passage and highlight density
  each come with counts against the coach's own cards. They are the brief for the next prompt
  version, tuned on the dev split only.
* **The coach's review is complete.** Sonnet's five and Haiku's three are all real model misses, with
  no label changed. The addendum explains policy-005's tag, the research need standing in for a
  refused selection, from the code.
* **The deviations are ruling 6's.** The PM amends the spec (packages, ac1's command, the outputs,
  the baseline artifact, and read-text completeness) in the batch after this merges.
* **Follow-ups, for the PM to place:**
  * the selection boundary snap in `debate_core.evidence`, for selections only;
  * the next `card.select` / `card.markup` version, with the four findings, the boundaries and F3;
  * the harness's DOCX for a refused card;
  * whether `cut` should show the research need as the tag of a refused card;
  * recording again on the 5.x routes;
  * the routing decision, which the PM puts to the product owner now.
* **The checks.** The affected run stopped at its bound at 95% with no failure. After the baseline,
  1,883 passed. The pull request's `ci` runs the whole set. The branch is behind `dev`, so run
  `scripts/task sync` if `scripts/task pr` asks. **Merge on a green `ci`.**

`scripts/task pr`

## Operator records (recorded by the PM, 2026-12-03)

Added by the PM. Nothing above is changed, and this section is not a review.

**The routing decision.** The PM put the dev-split comparison under *Baseline results* to Charlie on
2026-12-03. He chose Sonnet 4.6 for `complex_reasoning`, in dev and prod, now. That is
`v1-e09-t08-card-selection-routes-to-sonnet-4-6`, merged 2026-12-03, which keeps both baselines here
replayable with `--as-recorded`. The spec is amended to ruling 6's layout in the PM batch of 2026-12-03 (e).
