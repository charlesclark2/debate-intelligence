# Session report: v1-e09-t10-overlapping-underlines-merged-before-the-guard

| | |
|---|---|
| Task | `v1-e09-t10-overlapping-underlines-merged-before-the-guard` — Overlapping same-style markup spans are merged on offsets before the guard, so they cost no repair call and refuse no card |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t10-overlapping-underlines-merged-before-the-guard.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t10-overlapping-underlines-merged-before-the-guard.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t10-overlapping-underlines-merged-before-the-guard` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Built.** From `card.markup` 1.1.0 on, `CardSelector.mark_up` tidies the model's answer before the
guard, on offsets only. Production stays on 1.0.0, so nothing it cuts changes.
* **The snap** (the PM's amendment of 2026-12-10): each span's start moves back and its end forward
  to whole words, by `word_edges`' own rule (`snap_markup`).
* **The merge:** overlapping or touching spans of one style in one paragraph are then joined into
  exactly their union (`debate_core.evidence.span_merge.merge_same_style_spans`).
* **Version gate:** both steps sit behind one constant, `MARKUP_SNAP_AND_MERGE_FROM_VERSION`
  (`1.1.0`), beside `SELECTION_SNAP_FROM_VERSION`. A 1.0.0 answer is used exactly as given.
* **What the guard sees:**
  * It judges the tidied answer, and that answer is what is kept.
  * If the tidied answer still fails, the repair is sent the problems of the model's own answer,
    unchanged. Span numbers then match what the model wrote, and recorded repair calls replay.
  * If only the model's own answer passes, it is kept as given. That can happen when a span is
    widened past a `card.select` 1.0.0 passage that is not on word edges.

**Measured offline from v1-e09-t09's cassettes.** Counts and case IDs only.
* **The merge saves 6 repair calls.** It accepts every first `card.markup` answer whose only problem
  was a same-style overlap:
  * round 1 dev: 1 (`pf-027`);
  * held-out: 1 (`pf-003`);
  * round 2 dev: 4 (`ld-016`, `pf-004`, `pf-008`, `policy-003`).
* **pf-004 and pf-008 would no longer be refused.** Round 2's two refused cards are cut.
* **The snap moves most of 1.1.0's spans.** On dev it moves 227 of 273 kept spans (100 of 131
  underlines, 127 of 142 highlights), reproducing the PM's figures; on held-out, 90 of 116.

**Look at this first: the 1.1.0 figures move, and read-text completeness falls.**
* **Both committed 1.1.0 reports, and round 2's 1.2.0 report, no longer reproduce** under
  `--as-recorded` (exit 2). Both 1.0.0 baselines reproduce exactly.
* **Selection F1 is unchanged** for 1.1.0.
* **Pooled read-text completeness falls:**
  * dev, from 0.4097 to 0.3989;
  * held-out, from 0.3866 to 0.3711.
* **Why it falls:** on `pf-027` and `pf-003` the merge keeps the model's first answer instead of
  its recorded repair answer. On every card where both answers can be compared, the first answer
  covers the same number of the coach's read stretches or fewer: 17 to 11, 16 to 12, 3 to 3, 5 to 4.
* **The snap itself only adds coverage:** +2 covered read stretches on dev, +1 on held-out.
* *Questions for the PM* gives an alternative with every figure computed. A first answer's own
  overlaps would still be repaired, and every accepted answer would be snapped and merged. That gives
  no refused card, the best completeness (0.4151 dev, 0.3866 held-out), and the recorded number of
  repair calls.

**Evidence.**
* **Red, then green.**
  * Merge: 17 failed and 13 passed against an identity skeleton (`b8be05c`); 30 passed at `e675089`.
  * Snap: 16 failed against an identity skeleton (`eac0a18`); 131 passed at `d687e8c`.
* **31 planted breaks, all caught on assertions:** 12 against the merge alone, then 19 against snap
  and merge together. The PM's breaks are among them: merging across styles or paragraphs, applying
  to 1.0.0, crossing a space, crossing a paragraph, and snapping a fixture.
* **No prompt, prompt version, promotion or prod-resolved version changed.** No model was called.

The Goal is `Succeeded`. Every criterion passes, ac2 through its "or the report says exactly which
figure moved and why" clause.

## Questions for the PM

Paste-ready:

```text
v1-e09-t10, two questions (2026-12-10). Counts and case IDs only.

1. Should the merge rescue a FIRST card.markup answer, or only a repair answer?
   As built (the spec: "cost no repair call"), the merge accepts a first answer whose only problem is
   a same-style overlap. On every card where both a merged first answer and a usable recorded repair
   answer exist, the first answer covers the same number of the coach's read stretches or fewer:
   pf-027 17 to 11 of 17, pf-003 16 to 12 of 17, ld-016 3 to 3 of 53, policy-003 5 to 4 of 8.
   Replayed figures (selection F1 macro / read-text completeness pooled / calls, repairs, cost / refused):
     round 1 dev (1.1.0):  as recorded 0.5146 / 0.4097 / 46, 6, $0.99 / 0
                           A as built   0.5146 / 0.3989 / 45, 5, $0.97 / 0
                           B            0.5146 / 0.4151 / 46, 6, $0.99 / 0
     held-out (1.1.0):     as recorded 0.5349 / 0.3866 / 26, 6, $1.04 / 0
                           A as built   0.5349 / 0.3711 / 25, 5, $1.02 / 0
                           B            0.5349 / 0.3866 / 26, 6, $1.04 / 0
     round 2 dev (1.2.0):  as recorded 0.4578 / 0.3127 / 49, 9, $1.07 / 2 (pf-004, pf-008)
                           A as built   0.5110 / 0.3854 / 45, 5, $0.98 / 0
                           B            0.5110 / 0.3989 / 49, 9, $1.07 / 0
   A. Keep it as built: no repair call for an overlap; completeness falls on the 2 cards above.
   B. A first answer whose own spans overlap is repaired as before (same problems, same repair
      call); every accepted answer, the repair's included, is snapped and merged. No card refused
      in any round; the recorded repair calls stay.
   Recommendation: B. The merge's purpose before Blake is that no card is refused, and B refuses none.
   It keeps the better repair answers, at about $0.03 a repair. It is a small change to
   CardSelector.mark_up and its tests, but it reverses the spec's "cost no repair call", so it is
   yours to rule. Caveat: 4 cards is small; the direction is consistent (3 fell, 1 tied).

2. The committed 1.1.0 (dev, held-out) and 1.2.0 reports no longer reproduce from this checkout.
   `run_card_span_eval.py --as-recorded <report>` now exits 2 for them, because the snap and the merge
   run on replay (the spec's "the merge runs on replay too"). A plain replay at 1.1.0 would also
   exit 2: it checks itself against the local recording report, which is present and which t09
   showed equals the committed report (not run here). The 1.0.0 baselines reproduce exactly.
   A. Leave the committed reports as the records of what was recorded, and note that their replay
      check no longer passes.
   B. A follow-up task (E09) commits replay reports of this checkout beside them, under a name the
      harness learns, so v1-e09-t04's promotion gate compares against what 1.1.0 would now cut.
   C. Re-record 1.1.0 (about $2 of Bedrock, an operator run).
   Recommendation: B. No model spend, and the gate needs figures for the code that would ship;
   the recordings stay as they are.
```

## The offline count

**Method.** Each committed report was replayed in-process from its local cassette root, offline,
through the harness's own `run_groups`, in three configurations:
* **as recorded:** no snap, no merge, which reproduces every committed report exactly;
* **merge only:** the snap patched out;
* **snap then merge:** this branch.

The cassette roots were
`~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0/` (round 1
dev and held-out) and `.../card.select-1.2.0+card.markup-1.2.0/` (round 2). A wrapper on the replay
router records each markup attempt, and a wrapper on the guard's `markup_problems` records the
problem types of the model's own answer. Only figure names, numbers, problem types and case IDs were
printed. The three scratch scripts are not committed (see *Follow-up work*):
`/private/tmp/claude-501/s/869045414853/scratchpad/merge_savings.py`,
`/private/tmp/claude-501/s/869045414853/scratchpad/merge_savings_detail.py` and
`/private/tmp/claude-501/s/869045414853/scratchpad/merge_on_repair_only.py`. Each run took about
14 seconds.

### First `card.markup` answers the merge accepts without a repair (ac3)

| Round and split | Recorded markup repairs | First answers with an overlap | Of them, overlap only | Accepted without a repair | Refused, recorded → branch |
|---|---|---|---|---|---|
| Round 1 (1.1.0), dev | 4 (`ld-009`, `pf-024`, `pf-027`, `policy-006`) | 2 (`ld-009`, `pf-027`) | 1 (`pf-027`) | 1 (`pf-027`) | 0 → 0 |
| Round 1 (1.1.0), held-out | 1 (`pf-003`) | 1 (`pf-003`) | 1 | 1 (`pf-003`) | 0 → 0 |
| Round 2 (1.2.0), dev | 6 (`ld-009`, `ld-016`, `pf-004`, `pf-008`, `pf-027`, `policy-003`) | 4 (`ld-016`, `pf-004`, `pf-008`, `policy-003`) | 4 | 4 | 2 (`pf-004`, `pf-008`) → 0 |
| Round 2 (1.2.0), held-out | not recorded (tuning stopped, t09 ruling B) | | | | |

* **ld-009 (round 1) is still repaired.** Its first answer also had an `offset_out_of_bounds`, a
  `highlight_not_underlined` and a `quoted_snapshot_text` problem. The merge does not touch those, so
  the repair is sent exactly the five problems it was sent when recorded, and replays from the
  recorded cassette.
* **pf-004 and pf-008 are no longer refused.**
  * In each, the first answer's problems were all `overlapping_same_style`: 1 on `pf-004`, 3 on
    `pf-008`. So the first answer is accepted, merged.
  * Cut that way, `pf-004` covers 18 of the coach's 38 read stretches and `pf-008` 6 of 10.
  * Their recorded repair answers were also overlap only. Under option B of question 1 they would be
    merged and kept instead: 22 of 38 and 6 of 10.
* **The other held-out repairs were `card.select`'s.** Held-out's other 5 repairs (`ld-007`,
  `ld-011`, `pf-014`, `policy-002`/`policy-016`, `policy-005`) came with an accepted first markup
  answer.

### Spans the snap moves (the PM's amendment)

Counted on each card's kept `card.markup` answer as recorded: the answer the guard accepted, and the
basis of the PM's figures.

| 1.1.0 | Underline spans moved | Highlight spans moved | Edges inside a word | Within 3 characters of the nearest word edge | Within 3 characters in the direction the snap moves |
|---|---|---|---|---|---|
| Round 1, dev (20 cards) | 100 of 131 | 127 of 142 | 300 (122, 178) | 260 (104, 156) | 175 (68, 107) |
| Held-out (10 cards) | 44 of 59 | 46 of 57 | 119 (56, 63) | 93 (42, 51) | 63 (30, 33) |

* **The dev figures reproduce the PM's exactly.** 100 of 131 underlines and 127 of 142
  highlights; 260 of 300 edges within 3 characters of the nearest word edge.
* **The snap always widens.** It moves a start back and an end forward, as the amendment rules.
  So an edge 1 character past a word's start moves forward through the rest of the word. 125 of
  dev's 300 edges move 4 characters or more.
* **After the snap and merge no kept span has an edge inside a word.** Kept spans fall from 273 to
  233 on dev, and from 116 to 98 on held-out: spans that met once widened were joined.

## The replayed figures (ac2)

`run_card_span_eval.py --as-recorded` on every committed card-span report, with this branch's code:

| Report | Result |
|---|---|
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | reproduces (exit 0) |
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6` | reproduces (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev` | does not reproduce (exit 2) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out` | does not reproduce (exit 2) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev` | does not reproduce (exit 2) |

* **On the unchanged code all five reproduced** (exit 0, 26 s together), before any change.
* **Every replay ran to scoring.** No cassette was missing, because a repair is asked exactly what was
  recorded.
* **The local detail went to the scratchpad** (`--detail`), so the operator's own detail folders and
  the committed reports are untouched. `git status` was clean after each run.

**Which figures moved, and why.** The split's overall aggregate; macro | pooled.

| Figure | Round 1 dev, recorded | Merge only | Snap then merge (branch) | Held-out, recorded | Merge only | Branch |
|---|---|---|---|---|---|---|
| Selection F1 | 0.5146 \| 0.4841 | same | same | 0.5349 \| 0.4135 | same | same |
| Read-text completeness | 0.4471 \| 0.4097 | 0.4286 \| 0.3935 | 0.4338 \| 0.3989 | 0.5035 \| 0.3866 | 0.4774 \| 0.3660 | 0.4839 \| 0.3711 |
| Underline precision | 0.3830 \| 0.3542 | 0.3807 \| 0.3552 | 0.3811 \| 0.3549 | 0.4356 \| 0.4377 | 0.4310 \| 0.4302 | 0.4304 \| 0.4291 |
| Underline recall | 0.4007 \| 0.3115 | 0.3791 \| 0.3008 | 0.3851 \| 0.3057 | 0.4209 \| 0.3664 | 0.4083 \| 0.3553 | 0.4125 \| 0.3591 |
| Underline recall within the selection | 0.6520 \| 0.6383 | 0.6280 \| 0.6163 | 0.6380 \| 0.6263 | 0.5943 \| 0.5595 | 0.5748 \| 0.5426 | 0.5812 \| 0.5483 |
| Highlight precision | 0.1812 \| 0.1480 | 0.1835 \| 0.1517 | 0.1815 \| 0.1515 | 0.1645 \| 0.1604 | 0.1752 \| 0.1684 | 0.1777 \| 0.1710 |
| Highlight recall | 0.2086 \| 0.1776 | 0.2230 \| 0.1898 | 0.2353 \| 0.2012 | 0.2676 \| 0.2215 | 0.3056 \| 0.2411 | 0.3237 \| 0.2554 |
| Refused; `unsupported_text_rate` | 0; 0 | 0; 0 | 0; 0 | 0; 0 | 0; 0 | 0; 0 |
| Calls, repairs, cost | 46, 6, $0.9922 | 45, 5, $0.9656 | 45, 5, $0.9656 | 26, 6, $1.0441 | 25, 5, $1.0226 | 25, 5, $1.0226 |
| Most markup spans on a card | 39 (`ld-017`) | 38 | 36 (`ld-017`) | 14 (`pf-021`, `pf-035`) | 14 | 13 (`pf-035`) |

* **Merge only.** One card moves in each split: `pf-027` on dev, `pf-003` on held-out.
  * The merge accepts that card's first answer, so its recorded repair call is not made: one call
    and one repair fewer, and the call's tokens and cost.
  * The card is then cut from that first answer, not from the repair answer, and covers fewer of the
    coach's read stretches: `pf-027` 17 to 11 of 17, `pf-003` 16 to 12 of 17.
  * On every other card the merge only joined touching or overlapping spans of answers the guard had
    accepted anyway. That changes no scored character, since the metrics count characters, not spans.
    It changes only the span counts.
* **Snap then merge.** Every card's markup moves: all 20 dev cards and all 10 held-out cards.
  * Against merge only, scored characters underlined rise from 18,007 to 18,316 and highlighted from
    8,741 to 9,273 on dev. On held-out: 10,126 to 10,258 and 5,062 to 5,307.
  * Covered read stretches rise on 2 dev cards (146 to 148) and on 1 held-out card (71 to 72), and
    fall on none.
* **Selection figures never move for 1.1.0.** Neither step touches a passage.
* **No text is added.** `unsupported_text_rate` stays 0 in every configuration. The spec's "a merge
  can only remove a repair, never add text" holds for text, but not for the figures. Removing a
  repair changes which of the model's answers is kept (*Deviations*).

**Round 2 (1.2.0), dev, for comparison.** Recorded → branch:
* selection F1 0.4578 → 0.5110 (pooled 0.4512 → 0.4962);
* completeness 0.3127 → 0.3854 (macro 0.3515 → 0.4196);
* refused 2 → 0;
* 49, 9, $1.0724 → 45, 5, $0.9817.

Under the same code round 1 is still ahead (0.5146 and 0.3989), so t09's keep decision stands
whichever way the two are compared.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `merge-same-style-spans` | Done | Merge, then the PM's snap (amendment of 2026-12-10), before the guard from `card.markup` 1.1.0 on; the offline count above. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — from 1.1.0, overlapping or touching same-style spans merged before the guard, by hand-counted tests shown failing first; other styles, other paragraphs and 1.0.0 untouched, each pinned | PASS | `packages/debate_core/tests/evidence/test_span_merge.py`. Red at `b8be05c`: 17 failed, 13 passed, all on assertions but one, which raised the very refusal the merge removes. Green at `e675089`: 30 passed. Pins: `test_spans_of_different_styles_are_never_merged_or_moved`, `test_spans_in_different_paragraphs_are_never_merged`, `test_a_highlight_not_underlined_is_still_repaired_because_different_styles_never_merge`, `test_a_card_markup_1_0_0_overlap_is_repaired_and_the_repair_used_exactly_as_given`, `test_touching_underlines_are_joined_from_1_1_0_and_kept_as_given_on_1_0_0`, and the property `test_the_merge_marks_exactly_the_characters_the_answer_marked` (62 of 115 cases joined, 38 joined nothing, 15 invalid, with a fresh database). The planted breaks, all caught on assertions (failing tests from the 19-break run): merging across styles (17 tests failed), across paragraphs (7), applying to 1.0.0 (6), widening past the union, touching spans not joined, purpose kept from the first span, a null purpose counted as agreeing, the joined span moved to the end, a reversed span joined, the repair told the tidied answer's problems, and the kept markup not the tidied one. |
| ac2 — every committed card-span baseline still replays; the 1.1.0 reports reproduce, or the report says exactly which figure moved and why | PASS | Five `--as-recorded` replays (*The replayed figures*): both 1.0.0 baselines reproduce (exit 0), and the 1.1.0 and 1.2.0 reports replay to scoring and do not reproduce (exit 2). The figures that moved, and why, are in the table above. |
| ac3 — the first `card.markup` answers the merge would have accepted without a repair, per round and split, and whether pf-004 and pf-008 would still be refused, in counts and case IDs | PASS | *The offline count*: 1 on round 1 dev (`pf-027`), 1 on held-out (`pf-003`), 4 on round 2 dev (`ld-016`, `pf-004`, `pf-008`, `policy-003`); `pf-004` and `pf-008` are no longer refused. |
| ac4 — (PM amendment) spans widened to whole words before the merge and the guard, by hand-counted tests shown failing first; never across a space, punctuation or a paragraph break; a highlight stays inside its underline; 1.0.0 answers and the golden cards' own marks untouched; spans moved counted; replayed 1.1.0 figures explained | PASS | `packages/debate_core/tests/evidence/test_markup_snap.py`, `test_word_edges.py::test_a_markup_span_inside_a_word_is_moved_only_from_card_markup_1_1_0`, and `tests/evals/card_spans/test_card_span_runner.py::test_the_model_s_spans_are_snapped_from_1_1_0_and_the_coach_s_partial_words_never`. Red at `eac0a18`: 16 failed, all on assertions. Green at `d687e8c`: 131 passed across the four files, the snap property moving spans in 90 of 100 cases. The planted breaks, run with the merge's on the four files and all caught on assertions: a start crossing a space (26 failed), an end running past its paragraph (1), reading another paragraph's text (12), snapping a 1.0.0 answer (6), snapping the golden cards' coach marks (2), highlights not snapped (7), a reversed span snapped (1), the snap run after the merge (1), and the tidied answer kept when only the model's own passes (3). The spans moved and the figures are under *The offline count* and *The replayed figures*. |
| Node `merge-same-style-spans`: span merge and card-span harness tests pass | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests/evidence tests/evals/card_spans -p no:cacheprovider` → `2129 passed, 2 warnings in 27.01s`. |

**Before the report.**
* **The affected set:** `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python
  scripts/affected_tests.py --run --slow` chose 142 test files and was stopped at its 115-second
  limit at 33% (exit 124). It runs past two minutes, so it is left to the pull request's `ci` check
  (agreement 10).
* **Within the two minutes**, the changed test directories, the card service tests and the
  always-run list:
  * `pytest packages/debate_core/tests/evidence tests/evals/card_spans
    packages/debate_core/tests/application/test_card_service.py
    packages/debate_core/tests/application/test_card_service_e2e.py tests/architecture tests/specs
    packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py
    packages/debate_cli/tests/test_container_factories.py -m "not slow and not live"` →
    `2571 passed in 49.32s`;
  * `-m slow` over the two changed directories → 1 skipped: the LibreOffice renderer check, one of
    the four left to validate-dev.
* **The other checks**, all passing:
  * `uv run --frozen ruff format --check .` → 2263 files already formatted;
  * `uv run --frozen ruff check .` → all checks passed;
  * `uv run --frozen pyright` (whole project, after the last format) → 0 errors;
  * `uv run --frozen lint-imports` → 20 kept, 0 broken;
  * `uv run --frozen python scripts/check_thin_handlers.py` → OK, 76 handlers;
  * `uv run scripts/validate_specs.py` → OK, 699 files.

## Files changed

* **`packages/debate_core/src/debate_core/evidence/span_merge.py`** (new): `merge_same_style_spans`,
  the merge, on offsets only.
* **`packages/debate_core/src/debate_core/evidence/word_edges.py`:** `snap_markup`, the markup snap,
  by the selection snap's rule. The module docstring now says why model spans are snapped and the
  coach's never are.
* **`packages/debate_core/src/debate_core/application/card_selection.py`:**
  `MARKUP_SNAP_AND_MERGE_FROM_VERSION`, and `mark_up` tidying before the guard.
* **Tests in `packages/debate_core/tests/evidence/`:** `test_span_merge.py` and `test_markup_snap.py`
  are new. In `test_word_edges.py`, the test that pinned "a markup span is never moved" now pins
  "moved only from 1.1.0".
* **`tests/evals/card_spans/invented_corpus.py` and `test_card_span_runner.py`:**
  `LD_PARTIAL_WORDS_CARD` and its harness test. Its coach marks end inside words on purpose.
* **The spec:** the PM's amendment, ac4 and one forbidden entry reworded (*Deviations*).

## Deviations from the spec

1. **The PM's amendment of 2026-12-10, recorded as asked.**
   * The amendment is in the spec's description, and ac4 is added so it has a criterion.
   * The forbidden entry "Moving, widening or merging spans of different styles" now reads "Merging
     spans of different styles, or moving or widening a span other than by the markup snap to whole
     words". Read literally, the old entry forbade the snap, which widens spans of both styles.
     Please confirm the wording.
   * The amendment lifts v1-e09-t09's rule that a markup span is never snapped. `test_word_edges.py`
     pinned that rule, so the test now pins "moved only from 1.1.0".
2. **"A merge can only remove a repair, never add text" holds for text, not for figures.** Removing a
   repair means the card is cut from the model's first answer instead of its repair answer, which on
   `pf-027` and `pf-003` covers fewer of the coach's read stretches. The 1.1.0 completeness figures
   fall because of that, not because of any text (*Questions for the PM*, 1).
3. **"Committed cassettes":** t09's cassettes are not committed. The repository is public, so they
   stay local, under `~/.debate-intelligence/golden-cassettes-card-prompts/`. The count was read
   from there, offline and read-only. That is a few seconds over files the operator already has, so
   per working agreement 2 the session ran it.
4. **One constant for both steps.** The spec asked for one constant beside
   `SELECTION_SNAP_FROM_VERSION` for the merge, and the amendment put the snap "in the same place".
   It is named `MARKUP_SNAP_AND_MERGE_FROM_VERSION`, not a merge-only name.

## Decisions and assumptions

* **The repair is told the model's own answer's problems.** When the tidied answer still fails, the
  repair gets them unchanged. The alternative, the tidied answer's problems, numbers spans the model
  never wrote. It also changes the recorded repair prompt, so every replayed repair would miss its
  cassette: `ld-009` in round 1 is such a card. A planted break pins this.
* **The model's own answer is kept when only it passes.** A snapped span can leave a `card.select`
  1.0.0 passage that is not on word edges; in that case the model's answer is kept as given. The
  harness always pairs 1.1.0 with 1.1.0, where the selection is snapped, so this does not arise there.
  It is pinned with `card.select` 1.0.0 and `card.markup` 1.1.0.
* **Spans the guard must refuse are left alone.** Neither step touches a reversed span, an offset
  outside its paragraph or a missing paragraph. Widened, a reversed span inside one word would become
  a valid one and slip past the guard.
* **Touching spans are joined, as the spec says.** A null purpose counts as disagreeing, so a joined
  span keeps a purpose only when every span it joins names the same one. Joining touching spans of
  different purposes drops the purpose. Nothing downstream scores purposes, and how often it happens
  was not counted.
* **The joined span takes the place of the first span it joins**, and the other spans keep the
  model's order.
* **An answer with nothing to change is returned as the same object.** That is how
  `CardSelector` knows a 1.1.0 answer needs no tidying.

## Operator follow-ups

None. Nothing was recorded, and nothing needs a credential or a device.

## Follow-up work

* **The PM's two questions above:** first answer or repair answer, and replay reports for the 1.1.0
  gate. Both belong to E09, before v1-e09-t04's gate compares 1.1.0.
* **The harness's local detail could count the markup snap**, as it counts the selection snap
  (`snap_moved_boundaries`). Then this report's figures would come from the harness and not from a
  scratch script. Until then, the scratch scripts are in the session's scratchpad (paths under *The
  offline count*), which a reboot clears. If the PM wants the count kept, it belongs in that harness
  change, in E09.
* **The coach may want to see the snap's long moves.** 125 of dev's 300 inside-word edges move 4 or
  more characters, because the snap always widens, even when the nearer word edge is behind the
  edge. A per-card view of those, as DOCX, would show whether widening is the right direction for
  them (E09, the coach's review).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
