# Session report: v1-e09-t03-span-eval-harness

| | |
|---|---|
| Task | `v1-e09-t03-span-eval-harness` — Card selection and underlining eval harness |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t03-span-eval-harness.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t03-span-eval-harness.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t03-span-eval-harness` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Proposal first (PM brief, 2026-12-02): no code is written.** The session read the spec, the epic,
`plan_specs/README.md`, the corpus README and `INDEX.md`, and v1-e09-t01's report. It measured the
31 local snapshots and the committed labels, printing counts and case IDs only. Both prerequisites
are `Succeeded` (`validate_specs.py --require-succeeded`). The proposal is under *Questions for the
PM*, below, and the session waits for the ruling.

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

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
