# Session report: v1-e09-t10-overlapping-underlines-merged-before-the-guard

| | |
|---|---|
| Task | `v1-e09-t10-overlapping-underlines-merged-before-the-guard` — Overlapping same-style markup spans are merged on offsets before the guard, so they cost no repair call and refuse no card |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t10-overlapping-underlines-merged-before-the-guard.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t10-overlapping-underlines-merged-before-the-guard.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t10-overlapping-underlines-merged-before-the-guard` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Built.** From `card.markup` 1.1.0 on, `CardSelector.mark_up` tidies the model's markup on offsets
only, before the guard. Production stays on 1.0.0, so nothing it cuts changes.
* **The snap** (the PM's amendment of 2026-12-10): each span's start moves back and its end forward
  to whole words, by `word_edges`' own rule (`snap_markup`).
* **The merge:** overlapping or touching spans of one style in one paragraph are then joined into
  exactly their union (`debate_core.evidence.span_merge.merge_same_style_spans`).
* **Version gate:** both steps sit behind one constant, `MARKUP_SNAP_AND_MERGE_FROM_VERSION`
  (`1.1.0`), beside `SELECTION_SNAP_FROM_VERSION`. A 1.0.0 answer is used exactly as given.
* **Ruling B (the PM's second ruling of 2026-12-10, question 1).**
  * A first answer whose own spans overlap is repaired as before, with the same problems and the
    same repair call.
  * Every accepted answer, the repair's included, is snapped and merged before the guard. So a
    repair answer that still overlaps is merged and kept, not refused.
  * The guard learned this through one new, optional parameter: `StructuredOutputGuard.generate(...,
    attempt_check=...)` tells a check which attempt it is judging.
* **Replayed reports (ruling question 2).**
  * Each new card span report now records the revision of the snap and merge its cut ran
    (`run.markup_snap_and_merge`, from the new constant `MARKUP_SNAP_AND_MERGE_REVISION = "1"`).
    A report written before this task names none, and ran none.
  * `run_card_span_eval.py --as-recorded` compares figures only when a report's revision is the one
    this checkout runs at that report's `card.markup` version. That holds for every 1.0.0 baseline.
  * Any other report is checked only as a record. It is replayed to the end, with every call
    answered and scored, and the replay is compared with the replayed report beside it.
  * `--write-replayed` writes that replayed report, `<record stem>__replayed.json` and `.md`.
  * Three replayed reports are committed: 1.1.0 dev, 1.1.0 held-out and 1.2.0 dev. They were cut
    offline from the local cassettes, with no model call. The recorded reports are byte-identical.

**Measured offline, in counts and case IDs only.**
* **No card is refused in any round.** Round 2's `pf-004` and `pf-008` are cut. Their repair
  answers still overlapped; they are now merged and kept. Cut that way, they cover 22 of the
  coach's 38 read stretches and 6 of 10.
* **The merge would have accepted 6 first answers without a repair:** round 1 dev 1 (`pf-027`),
  held-out 1 (`pf-003`), round 2 dev 4 (`ld-016`, `pf-004`, `pf-008`, `policy-003`). Under ruling B
  they are repaired as before, so the recorded repair calls stay: 46, 26 and 49 calls; 6, 6 and 9
  repairs.
* **The snap moves most of 1.1.0's spans:** 227 of 273 on dev (100 of 131 underlines, 127 of 142
  highlights, reproducing the PM's figures), and 90 of 116 on held-out.

**Look at this first.**
* **v1-e09-t11 had not merged when this task finished.** So `config/promoted.yaml` is not changed
  here, and the repoint is the PM's to place.
  * The promotion gate's match rule needs a report of split `all`, and the replayed 1.1.0 reports
    are one split each.
  * A split-all 1.1.0 replay runs offline from the same cassettes: exit 0, 72 calls, every call
    answered. It was run into the scratchpad only. *Questions for the PM* has a paste-ready note.
* **The replayed 1.1.0 figures move only through the snap.**
  * Selection F1 is unchanged.
  * Pooled read-text completeness rises on dev, 0.4097 → 0.4151, and is unchanged on held-out
    (0.3866). Ruling B keeps every recorded repair answer, so the merge alone moves no round 1
    figure.
  * *The replayed figures* has every figure, and why it moved.

**Evidence.**
* **Red, then green, for each step:**
  * the merge: `b8be05c` → `e675089`;
  * the snap: `eac0a18` → `d687e8c`;
  * ruling B: `f2923f3` → `b427603`;
  * the replayed reports: `e090b0b` → `010b03f`.
  * Every red run failed on assertions.
* **53 planted breaks.**
  * 31 against the merge and the snap, before ruling B: all caught.
  * 10 against ruling B and the guard: 8 caught. One survived and is now caught by a new test. One
    is equivalent, because passing both checks raises before any model call.
  * 12 against the harness: all caught.
* **No prompt, prompt version, promotion or prod-resolved version changed.** No model was called.

The Goal is `Succeeded`: every acceptance criterion passes. The t11 repoint is conditional on t11
having merged; it had not, so it is reported, not done.

## Questions for the PM

One coordination note for the t11 repoint. Paste-ready:

```text
v1-e09-t10 finished (2026-12-11). One note for the 1.1.0 repoint. Counts only.

v1-e09-t11 had not merged into dev when t10 finished: origin/dev was at b462ab3, and t11's Goal is
Pending. So t10 leaves config/promoted.yaml alone, and the repoint is yours to place, as ruled.

t10 committed three replayed reports beside the untouched records, in tests/evals/baselines/card_spans/:
  card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev__replayed.json
  card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out__replayed.json
  card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev__replayed.json
Each reproduces from this checkout under --as-recorded.

The gate's match rule (scripts/compare_evals.py, match_problems) requires run.split == "all". So
neither 1.1.0 replayed report can be golden_evaluation as it is: each is one split.

A. When the repoint is placed, write a split-all 1.1.0 replay of this checkout and point
   golden_evaluation at it. Command:
   uv run scripts/run_card_span_eval.py --split all --select-version 1.1.0 --markup-version 1.1.0 --cassettes ~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0
   It writes card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json and .md into
   the reports folder. t10 ran it offline into its scratchpad: exit 0, 30 cards (31 cases),
   72 calls, 12 repairs, no model call. Those are dev's 46 and held-out's 26 calls, and 6 + 6
   repairs. The report names snap-and-merge revision 1, so --as-recorded reproduces it.
B. Point golden_evaluation at the dev replayed report and change the gate's split rule. That is a
   v1-e09-t04 gate change.
Recommendation: A. It costs no model spend, leaves the gate unchanged, and measures what 1.1.0 cuts
with the snap and merge. t10 did not commit that report: the ruling named dev, held-out and 1.2.0 dev.
```

## The offline count

**Method.**
* Each committed report was replayed in-process from its local cassette root, offline, through the
  harness's own `run_groups`. It ran three ways:
  * **as recorded:** no snap and no merge, which reproduces every committed report exactly;
  * **merge only:** the snap patched out;
  * **this branch:** snap, then merge, with ruling B.
* The cassette roots were
  `~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0/` (round
  1 dev and held-out) and `.../card.select-1.2.0+card.markup-1.2.0/` (round 2).
* A wrapper on the replay router records each markup attempt. A wrapper on the guard's
  `markup_problems` records the problem types of the model's own answer.
* Only figure names, numbers, problem types and case IDs were printed.
* The scratch script is not committed (*Follow-up work*):
  `/private/tmp/claude-501/s/869045414853/scratchpad/merge_savings.py`. One run of all three rounds
  took 22 seconds.

### First `card.markup` answers the merge accepts without a repair (ac3)

| Round and split | Recorded markup repairs | First answers with an overlap | Of them, overlap only | The merge would accept without a repair | Under ruling B | Refused: recorded → branch |
|---|---|---|---|---|---|---|
| Round 1 (1.1.0), dev | 4 (`ld-009`, `pf-024`, `pf-027`, `policy-006`) | 2 (`ld-009`, `pf-027`) | 1 (`pf-027`) | 1 (`pf-027`) | repaired as recorded | 0 → 0 |
| Round 1 (1.1.0), held-out | 1 (`pf-003`) | 1 (`pf-003`) | 1 | 1 (`pf-003`) | repaired as recorded | 0 → 0 |
| Round 2 (1.2.0), dev | 6 (`ld-009`, `ld-016`, `pf-004`, `pf-008`, `pf-027`, `policy-003`) | 4 (`ld-016`, `pf-004`, `pf-008`, `policy-003`) | 4 | 4 | repaired as recorded; the repair answers of `pf-004` and `pf-008` merged and kept | 2 (`pf-004`, `pf-008`) → 0 |
| Round 2 (1.2.0), held-out | not recorded (tuning stopped, t09 ruling B) | | | | | |

* **ld-009 (round 1) is repaired in every configuration.** Its first answer also had an
  `offset_out_of_bounds`, a `highlight_not_underlined` and a `quoted_snapshot_text` problem.
* **The repair is always sent the problems of the model's own answer.** So every recorded repair
  call is asked word for word and replays from its cassette.
* **No first answer in any round had a problem the snap and merge put right other than an
  overlap.** Under ruling B, such an answer would be accepted without a repair (pinned by a test).
  So under ruling B the replayed call and repair counts equal the recorded ones in every round.
* **pf-004 and pf-008 are no longer refused.** Each first answer's problems were all
  `overlapping_same_style`: 1 on `pf-004`, 3 on `pf-008`. Each recorded repair answer still
  overlapped, so the guard refused the card. Now that repair answer is merged and kept.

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
* **After the snap and merge, no kept span has an edge inside a word.** Kept spans fall from 273 to
  231 on dev, 116 to 96 on held-out and 270 to 232 on round 2: spans that met once widened were
  joined.

## The replayed figures (ac2, ac6)

**Every committed card-span report, with this branch's code.**

| Report | `--as-recorded` |
|---|---|
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | reproduces (exit 0) |
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6` | reproduces (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev` | checked only as a record; the replay reproduces its replayed report (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev__replayed` | reproduces (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out` | checked only as a record; the replay reproduces its replayed report (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out__replayed` | reproduces (exit 0) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev` | checked only as a record; the replay reproduces its replayed report (exit 0) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev__replayed` | reproduces (exit 0) |

* **The 1.1.0 and 1.2.0 runs used the local cassette roots.** Their commands were
  `.venv/bin/python scripts/run_card_span_eval.py --as-recorded <report> --cassettes
  ~/.debate-intelligence/golden-cassettes-card-prompts/<round>`. The 1.0.0 baselines were replayed
  on the final code from the default `~/.debate-intelligence/golden-cassettes/`, with `--detail`
  in the scratchpad: both exit 0, "this replay reproduces".
* **The replayed reports were written at `010b03f`**, with
  `--as-recorded <record> --cassettes <round root> --write-replayed`. Each names that commit, its
  record (`run.replay_of`) and revision 1.
* **The records are byte-identical.** `shasum -a 256 -c` over the ten files the folder held before
  printed no failure.
* **Each run also met the operator's local recording**
  (`~/.debate-intelligence/golden-eval/<stem>/record-report.json`). It printed "cut with no markup
  snap and merge: not compared", as designed.

**Which figures moved, and why.** The split's overall aggregate; macro | pooled; recorded →
replayed.

| Figure | Round 1 (1.1.0), dev | Held-out (1.1.0) | Round 2 (1.2.0), dev |
|---|---|---|---|
| Selection F1 | 0.5146 \| 0.4841, unchanged | 0.5349 \| 0.4135, unchanged | 0.4578 \| 0.4512 → 0.5110 \| 0.4962 |
| Read-text completeness | 0.4471 \| 0.4097 → 0.4524 \| 0.4151 | 0.5035 \| 0.3866, unchanged | 0.3515 \| 0.3127 → 0.4317 \| 0.3989 |
| Underline precision | 0.3830 \| 0.3542 → 0.3835 \| 0.3544 | 0.4356 \| 0.4377 → 0.4347 \| 0.4362 | 0.3650 \| 0.3585 → 0.4216 \| 0.3775 |
| Underline recall | 0.4007 \| 0.3115 → 0.4066 \| 0.3164 | 0.4209 \| 0.3664 → 0.4244 \| 0.3695 | 0.2970 \| 0.2457 → 0.3429 \| 0.2921 |
| Underline recall within the selection | 0.6520 \| 0.6383 → 0.6619 \| 0.6482 | 0.5943 \| 0.5595 → 0.5995 \| 0.5643 | 0.5280 \| 0.6246 → 0.6223 \| 0.6430 |
| Highlight precision | 0.1812 \| 0.1480 → 0.1791 \| 0.1477 | 0.1645 \| 0.1604 → 0.1662 \| 0.1623 | 0.2040 \| 0.1628 → 0.2331 \| 0.1743 |
| Highlight recall | 0.2086 \| 0.1776 → 0.2207 \| 0.1889 | 0.2676 \| 0.2215 → 0.2802 \| 0.2330 | 0.1843 \| 0.1553 → 0.2393 \| 0.1946 |
| Refused | 0 → 0 | 0 → 0 | 2 → 0 |
| `unsupported_text_rate` | 0 → 0 | 0 → 0 | 0 → 0 |
| Calls, repairs, cost | 46, 6, $0.9922, unchanged | 26, 6, $1.0441, unchanged | 49, 9, $1.0724, unchanged |

* **Round 1, dev: the snap moves every card's marks** (the counts of all 20 cards change).
  * Underlined scored characters rise from 18,700 to 18,983, of which the coach's from 6,624 to
    6,727.
  * Highlighted characters rise from 8,401 to 8,945, of which the coach's from 1,179 to 1,254.
  * Covered read stretches rise from 152 to 154 of 371: `ld-017` 13 → 14 and `pf-011` 3 → 4.
  * The merge alone moves nothing in round 1 under ruling B. Replayed with the snap patched out,
    the report reproduces the record exactly: every overlapping first answer is repaired as
    recorded, and joining overlaps in an accepted answer changes no scored character.
  * Highlight precision dips slightly. Widening adds more highlighted characters than it adds of
    the coach's.
* **Held-out: the snap moves every card's marks** (all 10).
  * Underline 10,262 → 10,386, the coach's 4,492 → 4,530.
  * Highlight 4,899 → 5,121, the coach's 714 → 751.
  * No read stretch changes (75 of 194), so completeness is unchanged.
* **Round 2, dev: the two refused cards are cut**, and the snap moves every card's marks.
  * A refused card scores 0. Cutting `pf-004` and `pf-008` raises the selection figures:
    selection characters 31,876 → 34,708, the coach's 21,351 → 24,181.
  * Covered read stretches rise from 116 to 148. `pf-004` 0 → 22 and `pf-008` 0 → 6 are most of
    the rise; `ld-013`, `pf-011`, `pf-026` and `pf-033` gain 1 each from the snap.
* **No text is added.** `unsupported_text_rate` stays 0 everywhere, as the spec requires.
* **t09's keep decision stands under the same code.** Round 1 is still ahead of round 2: F1 0.5146
  against 0.5110, pooled completeness 0.4151 against 0.3989.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `merge-same-style-spans` | Done | The merge, then the PM's snap (amendment of 2026-12-10), then ruling B and the replayed reports (second ruling of 2026-12-10), from `card.markup` 1.1.0 on; the offline count above. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — from 1.1.0, overlapping or touching same-style spans merged before the guard, by hand-counted tests shown failing first; other styles, other paragraphs and 1.0.0 untouched, each pinned | PASS | `packages/debate_core/tests/evidence/test_span_merge.py`. Red at `b8be05c`: 17 failed, 13 passed, all on assertions but one, which raised the very refusal the merge removes. Green at `e675089`: 30 passed. Pins: `test_spans_of_different_styles_are_never_merged_or_moved`, `test_spans_in_different_paragraphs_are_never_merged`, `test_a_highlight_not_underlined_is_still_repaired_because_different_styles_never_merge`, `test_a_card_markup_1_0_0_overlap_is_repaired_and_the_repair_used_exactly_as_given`, `test_touching_underlines_are_joined_from_1_1_0_and_kept_as_given_on_1_0_0`, and the property `test_the_merge_marks_exactly_the_characters_the_answer_marked`. Planted breaks caught on assertions: merging across styles (17 tests failed), across paragraphs (7), applying to 1.0.0 (6), widening past the union, touching spans not joined, purpose kept from the first span, a null purpose counted as agreeing, the joined span moved to the end, a reversed span joined. |
| ac2 — every committed card-span baseline still replays; the 1.1.0 reports reproduce, or the report says exactly which figure moved and why | PASS | *The replayed figures*: both 1.0.0 baselines reproduce (exit 0). The 1.1.0 and 1.2.0 records replay to scoring with every call answered, and are checked as records (ruling question 2). Every moved figure, and why, is in the table above. |
| ac3 — the first `card.markup` answers the merge would have accepted without a repair, per round and split, and whether pf-004 and pf-008 would still be refused, in counts and case IDs | PASS | *The offline count*: 1 on round 1 dev (`pf-027`), 1 on held-out (`pf-003`), 4 on round 2 dev (`ld-016`, `pf-004`, `pf-008`, `policy-003`). `pf-004` and `pf-008` are no longer refused. |
| ac4 — (PM amendment) spans widened to whole words before the merge and the guard, by hand-counted tests shown failing first; never across a space, punctuation or a paragraph break; a highlight stays inside its underline; 1.0.0 answers and the golden cards' own marks untouched; spans moved counted; replayed 1.1.0 figures explained | PASS | `packages/debate_core/tests/evidence/test_markup_snap.py`, `test_word_edges.py::test_a_markup_span_inside_a_word_is_moved_only_from_card_markup_1_1_0`, and `tests/evals/card_spans/test_card_span_runner.py::test_the_model_s_spans_are_snapped_from_1_1_0_and_the_coach_s_partial_words_never`. Red at `eac0a18`: 16 failed, all on assertions. Green at `d687e8c`: 131 passed across the four files. Planted breaks caught on assertions: a start crossing a space (26 failed), an end running past its paragraph (1), reading another paragraph's text (12), snapping a 1.0.0 answer (6), snapping the golden cards' coach marks (2), highlights not snapped (7), a reversed span snapped (1), the snap run after the merge (1), the tidied answer kept when only the model's own passes (3). The spans moved and the figures are under *The offline count* and *The replayed figures*. |
| ac5 — (ruling B) an overlapping first answer repaired with exactly the problems 1.0.0 would send; the repair answer, or any accepted answer, snapped and merged; shown failing first, including a schema-invalid first answer then an overlapping repair, merged, not refused | PASS | Red at `f2923f3`: 6 failed, all on assertions. Green at `b427603` (with the pyright fix `85ee72c`). Pins in `test_span_merge.py`: `test_a_first_answer_whose_own_spans_overlap_is_repaired_and_the_repair_answer_merged` (the repair is sent `(("spans", 1), "overlapping_same_style")`, as 1.0.0 sends it), `test_a_repair_after_a_first_answer_that_does_not_fit_its_schema_is_merged_not_refused`, `test_from_1_1_0_a_repair_answer_that_still_overlaps_is_merged_rather_than_refused`, `test_an_answer_with_another_problem_is_repaired_with_exactly_the_problems_1_0_0_would_send`. In `test_markup_snap.py`, `test_a_first_answer_only_the_snap_puts_right_is_accepted_without_a_repair_from_1_1_0` (`2d728b7`) catches the break that survived: it fails against that break (1 failed). In `test_structured_output.py`: `test_an_attempt_check_is_told_1_for_the_first_answer_and_2_for_the_repair_s`, `test_an_attempt_check_never_sees_an_answer_that_does_not_fit_the_schema`, `test_a_check_and_an_attempt_check_together_are_refused_before_any_model_call`. Planted breaks: an overlapping first answer merged, not repaired (3 failed); the repair answer refused, not merged (6); the repair sent the tidied answer's problems (5); the kept answer not tidied (13); the check always told attempt 1 (8); attempts numbered from 0 (7); the attempt check ignored (13); both checks accepted (1). Two did not fail. "Any first-answer problem repaired" is now caught by `2d728b7`. "The check wins over the attempt check" cannot change behaviour, because passing both raises first. |
| ac6 — (ruling B) replayed reports for 1.1.0 dev and held-out, and 1.2.0 dev, committed beside the untouched records, under a name the harness learns, each naming its record and the code's snap and merge version; `--as-recorded` reproduces each replayed report and checks a record only as a record, pinned by tests shown failing first; no model call | PASS | `10b3808`: `<record stem>__replayed.json` and `.md`, each with `run.replay_of` and `run.markup_snap_and_merge` `"1"`. Records byte-identical (`shasum -a 256 -c`). Red at `e090b0b`: 21 failed, 51 passed, all on assertions, against a skeleton that parsed `--write-replayed` and recorded no revision. Green at `010b03f`. One more test, `test_a_record_s_replay_says_it_did_not_compare_itself_with_the_recording`, was red first against the code before its fix (1 failed): the first writing run had printed "reproduces the recording" for a recording it had not compared. Committed reports pinned offline: `test_every_committed_report_is_listed_with_whether_it_reproduces`, `test_which_committed_reports_reproduce_from_this_checkout`, `test_each_committed_replayed_report_stands_beside_the_record_it_replays`. 12 planted breaks, all caught: every report reproducing as before (8 failed), none reproducing (15), the revision ignoring the version (3), a record's replay never compared with its replayed report (1), the replayed report overwriting its record (5), a plain replay overwriting a record (1), a plain replay going on past a recording of another revision (1), the replayed report naming no record (1), the record's detail overwritten (1), `--write-replayed` accepted for a reproducing report (1), reports never recording the revision (4), a report's revision never read (8). The "names no record" break first failed by a `KeyError` in the test's own read. That read now uses `.get` (`a84429e`), and the break fails on the assertion. No model call: every run was a replay. |
| Node `merge-same-style-spans`: span merge and card-span harness tests pass | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests/evidence tests/evals/card_spans packages/debate_core/tests/application/test_structured_output.py -p no:cacheprovider -q` → `2214 passed in 14.95s`. |

**Before the report.**
* **The affected set: left to the pull request's `ci` check** (agreement 10).
  * `uv run --frozen scripts/affected_tests.py` chose 394 of 815 test files (48.3%) from 20 changed
    files. The root conftest imports `fake_router`, which imports the changed `structured_output.py`.
  * `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen scripts/affected_tests.py --run` was
    stopped at its 115-second limit (exit 124). It had reached 20% of 12,454 tests, with no failure
    or error before the stop.
* **Within the two minutes**, the changed areas, the card service, the promotion manifest and gate
  tests, and the always-run list:
  * `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
    packages/debate_core/tests/evidence tests/evals/card_spans
    packages/debate_core/tests/application/test_card_service.py
    packages/debate_core/tests/application/test_card_service_e2e.py
    packages/debate_core/tests/application/test_structured_output.py tests/architecture tests/specs
    packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py
    packages/debate_cli/tests/test_container_factories.py
    packages/debate_core/tests/integrations/models/test_promotion_manifest.py
    tests/scripts/test_compare_evals.py -m "not slow and not live" -q -p no:cacheprovider`
    → `2763 passed in 44.69s`.
* **The other checks**, all passing:
  * `uv run --frozen ruff format --check .` → 2266 files already formatted;
  * `uv run --frozen ruff check .` → all checks passed;
  * `uv run --frozen pyright` (whole project, after the last format) → 0 errors;
  * `uv run --frozen lint-imports` → 20 kept, 0 broken;
  * `uv run --frozen python scripts/check_thin_handlers.py` → OK, 76 handlers;
  * `uv run scripts/validate_specs.py` (after setting the Goal to `Succeeded`) → OK: 699 files, 41 epics, 636 tasks, 22 releases.

## Files changed

* **`packages/debate_core/src/debate_core/evidence/span_merge.py`** (new): `merge_same_style_spans`,
  the merge, on offsets only.
* **`packages/debate_core/src/debate_core/evidence/word_edges.py`:** `snap_markup`, the markup snap,
  by the selection snap's rule. The module docstring says why model spans are snapped and the coach's
  never are.
* **`packages/debate_core/src/debate_core/application/card_selection.py`:**
  * `MARKUP_SNAP_AND_MERGE_FROM_VERSION`;
  * `MARKUP_SNAP_AND_MERGE_REVISION` and `markup_snap_and_merge_revision()`;
  * `mark_up`'s tidying before the guard, with ruling B.
* **`packages/debate_core/src/debate_core/application/structured_output.py`:** `AttemptCheck`, and
  `generate`'s optional `attempt_check`. Passing it together with `check` raises `ValueError`
  before any call.
* **`scripts/run_card_span_eval.py`:**
  * records and replayed reports: `reproduces_from_this_checkout`, `replayed_stem`,
    `REPLAYED_SUFFIX` and `--write-replayed`;
  * a plain replay refuses to overwrite a record, or to compare itself with a recording of another
    revision;
  * the module docstring has a section on records and replayed reports.
* **`tests/evals/card_spans/report.py`:** `RunInfo.markup_snap_and_merge` and `replay_of`, and the
  Markdown paragraph that names a replayed report's record.
* **Tests:**
  * `packages/debate_core/tests/evidence/test_span_merge.py` and `test_markup_snap.py` (new);
  * `test_word_edges.py` (its "never moved" test now pins "moved only from 1.1.0");
  * `packages/debate_core/tests/application/test_structured_output.py`;
  * `tests/evals/card_spans/invented_corpus.py` (`LD_PARTIAL_WORDS_CARD`) and
    `test_card_span_runner.py`.
* **`tests/evals/baselines/card_spans/`:** the three replayed reports, `.json` and `.md`. No
  existing file changed.
* **The spec:** both PM amendments, ac4 to ac6, and one forbidden entry reworded (*Deviations*).

## Deviations from the spec

1. **The PM's first amendment of 2026-12-10 (the snap), recorded as asked.**
   * The amendment is in the spec's description, and ac4 is added so it has a criterion.
   * The forbidden entry "Moving, widening or merging spans of different styles" now reads "Merging
     spans of different styles, or moving or widening a span other than by the markup snap to whole
     words". Read literally, the old entry forbade the snap, which widens spans of both styles.
     Please confirm the wording.
   * The amendment lifts v1-e09-t09's rule that a markup span is never snapped, which
     `test_word_edges.py` pinned. That test now pins "moved only from 1.1.0".
2. **The PM's second ruling of 2026-12-10 is recorded as an amendment, with ac5 and ac6.**
   * It reverses "cost no repair call": an overlapping first answer is repaired as before.
   * The task's title still says "so they cost no repair call and refuse no card". A rename is the
     PM's, so it was left.
3. **Under ruling B, the merge removes no repair, yet the 1.1.0 figures still move.** That is the
   snap widening the marks, not added text: `unsupported_text_rate` stays 0. The spec's "a merge can
   only remove a repair, never add text" still holds for text.
4. **The guard gained one optional parameter.** `StructuredOutputGuard.generate(...,
   attempt_check=...)` is how `mark_up` tells the first answer from the repair's.
   * The guard's rule (`markup_problems`) is unchanged, which the forbidden entry protects.
   * Every other caller is unchanged.
5. **"The code's snap/merge version" is a revision string, not the prompt version:**
   `MARKUP_SNAP_AND_MERGE_REVISION = "1"`.
   * Every new report records it as `run.markup_snap_and_merge`: `null` for a 1.0.0 cut.
   * A replayed report also records `run.replay_of`.
   * Both keys sit in `run`, which the harness's reproduction check (`measurements`) ignores, and of
     which `compare_evals.py` reads only `mode`, `split` and `split_digest`.
6. **A plain replay now refuses to overwrite a record.** It stops, with exit 2, rather than replace
   `<stem>.json` cut under another revision, and rather than compare itself with a local recording
   of another revision. This keeps the ruling's "committed recorded reports untouched": before it, a
   plain 1.1.0 replay with no local recording would have overwritten the committed record.
7. **"Committed cassettes":** t09's cassettes are not committed. The repository is public, so they
   stay local, under `~/.debate-intelligence/golden-cassettes-card-prompts/`. The counts and replayed
   reports were made from there, offline. Reading them is a few seconds over files the operator
   already has, so per working agreement 2 the session ran it.
8. **One constant for both steps.** The spec asked for a merge constant beside
   `SELECTION_SNAP_FROM_VERSION`, and the amendment put the snap "in the same place". It is named
   `MARKUP_SNAP_AND_MERGE_FROM_VERSION`.
9. **The t11 coordination was not done**, because t11 had not merged into `origin/dev`
   (`b462ab3`, fetched at the finish). So `config/promoted.yaml` is not in this task's packages and
   is not changed (*Questions for the PM*).

## Decisions and assumptions

* **How ruling B works.**
  * The check is told the attempt's number. On attempt 1, an answer whose own problems include
    `overlapping_same_style` is sent those problems for repair.
  * Any other answer is accepted when its snapped and merged form passes the guard.
  * So a first answer with no overlap, whose only problem the snap puts right, is accepted without
    a repair. An example is a highlight left ununderlined by an underline ending inside a word. The
    ruling speaks only of overlapping first answers, so that case keeps the amendment's "the snap
    applies before the guard". No such first answer occurred in the rounds, and a test pins it.
* **The repair is told the model's own answer's problems.** The tidied answer's problems would
  number spans the model never wrote, and would change the recorded repair prompt, so every replayed
  repair would miss its cassette. A planted break pins this.
* **The model's own answer is kept when only it passes.** That happens when a snapped span leaves a
  `card.select` 1.0.0 passage that is not on word edges. The harness pairs 1.1.0 with 1.1.0, so it
  does not arise there; it is pinned with 1.0.0 and 1.1.0.
* **Spans the guard must refuse are left alone.** Neither step touches a reversed span, an offset
  outside its paragraph or a missing paragraph.
* **Purposes on joined spans.** A null purpose counts as disagreeing, so a joined span keeps a
  purpose only when every span it joins names the same one. The joined span takes the first
  member's place.
* **A record's check compares its replay with the replayed report**, when one is beside it, and
  exits 2 when it does not reproduce. So `--as-recorded <record>` stays a real check after the
  ruling.
* **A record's replay writes its local detail to `<detail>/<record stem>__replayed/`.** Its
  `detail.json` names the replayed report, so `card_span_round_summary.py` reads a replayed report
  as it reads any other. It ran on the dev replayed report and exited 0.
* **A report naming any other revision is a record too.** So raising the revision for a later
  change turns today's replayed reports into records, and they are written again with
  `--write-replayed` (pinned).

## Operator follow-ups

None. Nothing was recorded, and nothing needs a credential or a device.

## Follow-up work

* **The t11 repoint and its split-all report:** *Questions for the PM*. It belongs with v1-e09-t11
  or the PM's repoint.
* **The harness's local detail could count the markup snap**, as it counts the selection snap
  (`snap_moved_boundaries`). Then the snap counts above would come from the harness, not from a
  scratch script, which the scratchpad keeps only until a reboot (E09).
* **The coach may want to see the snap's long moves.** 125 of dev's 300 inside-word edges move 4 or
  more characters, because the snap always widens. A per-card DOCX view of them would show whether
  widening is the right direction (E09, the coach's review).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
