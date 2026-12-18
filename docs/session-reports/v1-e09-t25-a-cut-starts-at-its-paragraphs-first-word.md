# Session report: v1-e09-t25-a-cut-starts-at-its-paragraphs-first-word

| | |
|---|---|
| Task | `v1-e09-t25-a-cut-starts-at-its-paragraphs-first-word` — Every cut starts at its paragraph's first word, typed or not |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t25-a-cut-starts-at-its-paragraphs-first-word.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t25-a-cut-starts-at-its-paragraphs-first-word.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t25-a-cut-starts-at-its-paragraphs-first-word` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stopped for the PM's rulings (2026-12-17). Nothing is built.** The recorded answers were replayed on
the 30 golden cards with no model call, and the three scopes are counted below. The spec's expectation
holds: on the committed 1.2.0-high report the start move changes `ld-003` only, by 15 words, and 24 of
30 cuts already fit CQ2. The session recommends start + end, and not one stretch
([Questions for the PM](#questions-for-the-pm)).

## Proposal: what each move changes, by replay

Every committed report's recorded `card.select` answers were replayed through the production
`CardSelector`, with no model call, and each move was applied to the accepted selection:

* **Start:** the first passage starts at its paragraph's first word.
* **Start + end:** also, the last passage ends at its paragraph's end.
* **One stretch:** also, everything between the first start and the last end is in the cut.

**Control:** with no move, every replayed card's selection counts equal its committed row, in all 20
reports with recordings of their own (cards the report refused are left out). The three `__replayed`
reports share their records' recordings.

Cards changed, words added over all cards, and macro selection F1 (a refused markup is not scored as 0
here, so a sample with refusals reads higher than its report):

| Recording (30 cards unless said) | Start | Start + end | One stretch | F1: none, start, start + end, one stretch |
|---|---|---|---|---|
| **1.2.0 high, committed (dev's version)** | **1** (15 words) | **3** (96) | **6** (669) | 0.626, 0.626, 0.631, 0.627 |
| 1.2.0 high, v1-e09-t17 baseline sample 1 | 0 | 1 (50) | 5 (982) | 0.561, 0.561, 0.563, 0.574 |
| 1.2.0 high, sample 2 | 0 | 2 (116) | 5 (1,281) | 0.576, 0.576, 0.585, 0.599 |
| 1.2.0 high, sample 3 | 0 | 3 (147) | 6 (1,307) | 0.619, 0.619, 0.633, 0.643 |
| 1.4.0 high, guidance samples 1 to 3 (typed cuts) | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | no change |
| **1.1.0 on Sonnet 4.6 (prod's version)** | **1** (`pf-003`, 29 words) | **2** | **16** | 0.521, 0.522, 0.522, 0.549 |
| 1.1.0 on Sonnet 5.5 | 0 | 1 | 15 | 0.546, 0.546, 0.548, 0.575 |
| 1.1.0 on Sonnet 5.5, dev split (20 cards) | 0 | 1 | 9 | 0.534, 0.534, 0.537, 0.595 |
| 1.1.0 on Sonnet 5.5, the v1-e09-t13 candidate | 0 | 1 | 14 | 0.576, 0.576, 0.578, 0.601 |
| 1.1.0 hybrid | 0 | 0 | 16 | 0.543, 0.543, 0.543, 0.594 |
| 1.2.0 medium | 0 | 1 | 8 | 0.533, 0.533, 0.533, 0.570 |
| 1.3.0 medium | 0 | 0 | 13 | 0.598, 0.598, 0.598, 0.609 |
| 1.3.0 high | 1 (`ld-003`, 15 words) | 1 | 18 | 0.636, 0.637, 0.637, 0.610 |
| 1.2.0 on Sonnet 4.6, dev split (20 cards) | 1 (`policy-015`, 55 words) | 1 | 9 | 0.511, 0.521, 0.521, 0.572 |
| 1.0.0 on Sonnet 4.6 | 6 | 10 | 25 | 0.348, 0.372, 0.413, 0.514 |
| 1.0.0 on Haiku 4.5 (1 refused) | 5 | 10 | 11 | 0.210, 0.226, 0.281, 0.305 |

* **The start move is small.** It never lowers a card's selection F1. From 1.1.0 on it adds at most 55
  words to a card.
* **The end move is the commoner miss on dev's version:** 8 of 120 cuts over the four 1.2.0-high runs,
  against 1 of 120 for the start. It adds 31 to 66 words (`ld-016`, `policy-005`, `policy-014`) and
  raises F1 each time, by 0.042 to 0.252. Over every recording it lowers F1 once, by 0.003
  (`ld-016`, 1.1.0 on Sonnet 4.6).
* **One stretch joins passages however far apart they are.** On prod's version it adds 9,461 words to
  `policy-005`; on 1.1.0 and 1.3.0 with Sonnet 5.5 it adds up to 5,813 to `ld-011`. On 1.2.0 at high it
  adds at most 650, and over the four runs it raises 7 cuts' F1 and lowers 10. Mean F1 still rises on
  most versions, because a few cards gain a lot (`pf-024`, 0.450 to 0.908).
* **Typed cuts already obey all of CQ2:** 90 of 90 on 1.4.0.
* **Not covered by start + end:** an edge of a middle passage. 1.2.0 at high has none in 120 cuts, and
  prod's version has 2 in 30.

### What the move does to the committed reports

`card.markup` is sent the passages, so a moved card's markup call has another cassette key and no
recorded answer. A report with one moved card stops there. This was checked by replaying the 10 reports
that reproduce today:

| Reports that reproduce from dev today | Start | Start + end | One stretch |
|---|---|---|---|
| 1.0.0 Haiku 4.5 | stops (5 cards) | stops (10) | stops (11) |
| 1.1.0 Sonnet 5.5, split all | reproduces | stops (1) | stops (15) |
| 1.1.0 Sonnet 5.5, dev split | reproduces | stops (1) | stops (9) |
| v1-e09-t13's candidate (card.markup 1.3.0) | reproduces | stops (1) | stops (14) |
| v1-e09-t17 baseline samples 1, 2, 3 | reproduce | stop (1, 2, 3) | stop (5, 5, 6) |
| v1-e09-t17 guidance samples 1, 2, 3 | reproduce | reproduce | reproduce |
| **Become records** | **1** | **7** | **7** |

* **Replayed:** each report the move changes no card of is replayed with `--as-recorded` after the
  build and stays pinned as reproducing, its file untouched.
* **Marked as a record:** each report it changes is pinned as a record that does not replay, with the
  reason and the number of cards, in the test and in `docs/data/card-span-committed-reports.md`. Its
  scores stand as measured. Comparisons and the promotion gate read scores, not replays.
* **The 13 that are already records** (since v1-e09-t13's schema) stay records. Where their cards would
  move, the second reason is added. `config/promoted.yaml`'s report is one of these.
* **None can be re-scored in full by replay,** since a moved card's marks were never recorded.

### What the build touches

A throwaway start move was run against the tests that use the selector, then reverted. 20 tests fail,
all in `packages/debate_core/tests` (10) and `tests/evals/card_spans` (10), because their hand-written
answers start mid-paragraph. Their expectations would be rewritten by hand. The seven CLI test files
that reach the selector (394 passed), and the two end-to-end integration files with the `cut` smoke
file (12 passed), are unaffected. The CLI's `bucket_mode` directory was not probed.

Two things fall outside the spec's packages (Q3):

* `scripts/run_card_span_eval.py` decides whether a report replays. It knows the prompts, the snap
  revision and the repair schema, not this move. Unchanged, the pin would go on saying "reproduces" for
  reports that stop, the fault v1-e09-t23 fixed.
* `tests/fixtures/model_outputs/card.markup` and `tests/fixtures/model_cassettes/card.markup` each hold
  one hand-written synthetic answer, filed under a selection that starts mid-paragraph.

## Questions for the PM

```text
v1-e09-t25, proposal (session report, "Proposal: what each move changes, by replay").
Replayed offline, no model call. Nothing is built yet.

Q1. What does the move cover, for every card.select version?
  A: start only. Changes 1 of 30 cards on the committed 1.2.0-high report (ld-003, 15 words), 0 on
     each of t17's three 1.2.0-high samples, and 1 on prod's 1.1.0 (pf-003, 29 words). 1 committed
     report stops replaying and becomes a record (1.0.0 on Haiku 4.5).
  B (recommended): start + end. Changes 3 of 30 on the committed 1.2.0-high report, 1, 2 and 3 on
     the samples, and 2 on prod's. 7 reports become records: Haiku 1.0.0, Sonnet 5.5 1.1.0 (split
     all, and dev), t13's candidate, and t17's three 1.2.0 baseline samples.
  C: start + end + one stretch. Changes 6 of 30 on the committed 1.2.0-high report, 5, 5 and 6 on the
     samples, and 16 on prod's. The same 7 reports become records.
  Why B: the coach's rule is that a card never includes part of a paragraph, and the end is the
  commoner miss: 8 of 120 cuts on 1.2.0 at high, against 1 for the start. Each adds 31 to 66 words and
  raises selection F1. The cost is that 6 more reports stop replaying; their scores still serve
  comparisons, t26's included.
  Why not C: in code it joins passages however far apart they are, up to 9,461 words on prod's
  version. On 1.2.0 at high it lowers more cuts' F1 (10) than it raises (7). 1.4.0's prompt already
  gives one stretch on all 90 typed cuts. What B leaves: an untyped cut with several passages still
  breaks CQ2, on 4 or 5 cards of 30 on 1.2.0 at high.
  Under B or C, please amend ac1 and the title, which name only the start.

Q2. Is card.markup asked about the moved cut, or about the cut as the model answered it?
  A (recommended): the moved cut, as the whole-word snap works today. The added words can be
     underlined, and the prompt describes the card that is kept.
  B: the cut as answered, with the move applied after the markup. Every recorded call is then still
     answered, so the changed reports could be replayed and re-scored instead of becoming records.
     But the added words are never marked, and the selection must carry two sets of offsets.
  Why A: B shapes the product to keep old recordings replaying.

Q3. May these be added to the task's packages?
  - scripts/run_card_span_eval.py, so the harness refuses a report the move has changed. Such a report
    gets one new key in its run, the number of its cards cut partway through a paragraph, as t23 added
    repair_schemas. No score changes.
  - tests/fixtures/model_outputs/card.markup and tests/fixtures/model_cassettes/card.markup: one
    hand-written synthetic answer in each is filed again under the moved selection, its marks unchanged.
  A (recommended): yes to both.
  B: no. The pin is then kept by hand in the test file, and --as-recorded stops on those reports with a
     missing-cassette error instead of saying why.

For information: the move reaches prod's cuts at the next promotion (Q1's counts for 1.1.0), while
config/promoted.yaml's report was measured without it. That report is already a record.
```

## PM rulings, 2026-12-17

| Question | Ruling | What it means here |
|---|---|---|
| Q1, what the move covers | **B** | Start + end, for every card.select version. ac1 and the title name both. What B leaves (untyped cuts of several passages still break CQ2, on 4 or 5 of 30 cards on 1.2.0 at high) is a known limit in `docs/data` and a follow-up for the next PM batch. |
| Q2, what card.markup is asked about | **A** | The moved cut. |
| Q3, packages | **A** | `scripts/run_card_span_eval.py` and the two `card.markup` fixture directories are added. The harness refuses a report the move changed, by a new key counting its cards cut partway through a paragraph. |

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

* **The default test selection was started by mistake** (working agreement 10). While probing which
  tests the move breaks, a shell glob failed, the file list was empty, and pytest began the default
  selection in three processes at once. `hard_stop.py` ended each at 115 seconds. No result from it is
  used; the probe was run again on named files.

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
