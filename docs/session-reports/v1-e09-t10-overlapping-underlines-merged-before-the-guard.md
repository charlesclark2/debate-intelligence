# Session report: v1-e09-t10-overlapping-underlines-merged-before-the-guard

| | |
|---|---|
| Task | `v1-e09-t10-overlapping-underlines-merged-before-the-guard` — Model markup spans are snapped to whole words and same-style overlaps merged before the guard, so no card is refused |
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
* **After the sync onto v1-e09-t11 (the PM's ruling of 2026-12-11).**
  * t11's promoted split-all 1.1.0 report is replayed again from this checkout and overwritten. It
    is the report `config/promoted.yaml`'s `golden_evaluation` names, and it now reproduces.
  * `scripts/compare_evals.py gate` passes against main and against dev's 1.0.0 promoted state.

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
* **The promoted 1.1.0 report was regenerated.** t11's
  `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json` was replayed before the
  snap and merge, so it no longer reproduced. It is replayed again here and overwritten (*After the
  sync*).
  * Calls, repairs and cost are unchanged: 72, 12 and $2.04.
  * Selection F1 is unchanged at 0.5213 | 0.4531.
  * Pooled read-text completeness rises from 0.4018 to 0.4053.
  * `config/promoted.yaml` is not touched; its path already names the report.
* **Since t11, the snap and merge reach `cut`.** t11 made 1.1.0 the versions `cut` runs, so every
  cut made with those defaults is now snapped and merged. This task changed no version.
* **The replayed 1.1.0 figures move only through the snap.**
  * Selection F1 is unchanged.
  * Pooled read-text completeness rises on dev, 0.4097 → 0.4151, and is unchanged on held-out
    (0.3866). Ruling B keeps every recorded repair answer, so the merge alone moves no round 1
    figure.
  * *The replayed figures* has every figure, and why it moved.

**Evidence.**
* **Red, then green, for each step** (commit ids after the sync):
  * the merge: `363f6d7` → `3c7a507`;
  * the snap: `c923b7b` → `6b40963`;
  * ruling B: `7ad43be` → `edb4960`;
  * the replayed reports: `4c12cc2` → `c51b8eb`.
  * Every red run failed on assertions.
* **53 planted breaks.**
  * 31 against the merge and the snap, before ruling B: all caught.
  * 10 against ruling B and the guard: 8 caught. One survived and is now caught by a new test. One
    is equivalent, because passing both checks raises before any model call.
  * 12 against the harness: all caught.
* **No prompt, prompt version, promotion or prod-resolved version changed.** No model was called.

The Goal is `Succeeded`: every acceptance criterion passes, and the ruling of 2026-12-11 is done.

## Questions for the PM

None open. The coordination note of 2026-12-10 was answered on 2026-12-11 with option A, and v1-e09-t11
had merged by then: *After the sync onto v1-e09-t11*.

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

**Every committed card-span report, with this branch's code after the sync** (all nine run with
`--detail` in the scratchpad):

| Report | `--as-recorded` |
|---|---|
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | reproduces (exit 0) |
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6` | reproduces (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev` | checked only as a record; the replay reproduces its replayed report (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev__replayed` | reproduces (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out` | checked only as a record; the replay reproduces its replayed report (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out__replayed` | reproduces (exit 0) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6` (split all; t11's, replayed again here) | reproduces (exit 0) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev` | checked only as a record; the replay reproduces its replayed report (exit 0) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev__replayed` | reproduces (exit 0) |

* **The 1.1.0 and 1.2.0 runs used the local cassette roots.** Their commands were
  `.venv/bin/python scripts/run_card_span_eval.py --as-recorded <report> --cassettes
  ~/.debate-intelligence/golden-cassettes-card-prompts/<round>`. The 1.0.0 baselines were replayed
  on the final code from the default `~/.debate-intelligence/golden-cassettes/`, with `--detail`
  in the scratchpad: both exit 0, "this replay reproduces".
* **The replayed reports were written with
  `--as-recorded <record> --cassettes <round root> --write-replayed`.** Each names its record
  (`run.replay_of`) and revision 1.
  * They were first written at `010b03f`, before the sync (that commit is `c51b8eb` after it).
  * The rebase made that commit unreachable, so they were written again at `b86a46b`. Only
    `run.commit` changed (`a73f9b3`).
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
| ac1 — from 1.1.0, overlapping or touching same-style spans merged before the guard, by hand-counted tests shown failing first; other styles, other paragraphs and 1.0.0 untouched, each pinned | PASS | `packages/debate_core/tests/evidence/test_span_merge.py`. Red at `363f6d7`: 17 failed, 13 passed, all on assertions but one, which raised the very refusal the merge removes. Green at `3c7a507`: 30 passed. Pins: `test_spans_of_different_styles_are_never_merged_or_moved`, `test_spans_in_different_paragraphs_are_never_merged`, `test_a_highlight_not_underlined_is_still_repaired_because_different_styles_never_merge`, `test_a_card_markup_1_0_0_overlap_is_repaired_and_the_repair_used_exactly_as_given`, `test_touching_underlines_are_joined_from_1_1_0_and_kept_as_given_on_1_0_0`, and the property `test_the_merge_marks_exactly_the_characters_the_answer_marked`. Planted breaks caught on assertions: merging across styles (17 tests failed), across paragraphs (7), applying to 1.0.0 (6), widening past the union, touching spans not joined, purpose kept from the first span, a null purpose counted as agreeing, the joined span moved to the end, a reversed span joined. |
| ac2 — every committed card-span baseline still replays; the 1.1.0 reports reproduce, or the report says exactly which figure moved and why | PASS | *The replayed figures*: both 1.0.0 baselines reproduce (exit 0). The 1.1.0 and 1.2.0 records replay to scoring with every call answered, and are checked as records (ruling question 2). Every moved figure, and why, is in the table above. After the sync all nine committed reports pass `--as-recorded` (exit 0), t11's split-all 1.1.0 report among them, replayed again under the ruling of 2026-12-11 (*After the sync onto v1-e09-t11*). |
| ac3 — the first `card.markup` answers the merge would have accepted without a repair, per round and split, and whether pf-004 and pf-008 would still be refused, in counts and case IDs | PASS | *The offline count*: 1 on round 1 dev (`pf-027`), 1 on held-out (`pf-003`), 4 on round 2 dev (`ld-016`, `pf-004`, `pf-008`, `policy-003`). `pf-004` and `pf-008` are no longer refused. |
| ac4 — (PM amendment) spans widened to whole words before the merge and the guard, by hand-counted tests shown failing first; never across a space, punctuation or a paragraph break; a highlight stays inside its underline; 1.0.0 answers and the golden cards' own marks untouched; spans moved counted; replayed 1.1.0 figures explained | PASS | `packages/debate_core/tests/evidence/test_markup_snap.py`, `test_word_edges.py::test_a_markup_span_inside_a_word_is_moved_only_from_card_markup_1_1_0`, and `tests/evals/card_spans/test_card_span_runner.py::test_the_model_s_spans_are_snapped_from_1_1_0_and_the_coach_s_partial_words_never`. Red at `c923b7b`: 16 failed, all on assertions. Green at `6b40963`: 131 passed across the four files. Planted breaks caught on assertions: a start crossing a space (26 failed), an end running past its paragraph (1), reading another paragraph's text (12), snapping a 1.0.0 answer (6), snapping the golden cards' coach marks (2), highlights not snapped (7), a reversed span snapped (1), the snap run after the merge (1), the tidied answer kept when only the model's own passes (3). The spans moved and the figures are under *The offline count* and *The replayed figures*. |
| ac5 — (ruling B) an overlapping first answer repaired with exactly the problems 1.0.0 would send; the repair answer, or any accepted answer, snapped and merged; shown failing first, including a schema-invalid first answer then an overlapping repair, merged, not refused | PASS | Red at `7ad43be`: 6 failed, all on assertions. Green at `edb4960` (with the pyright fix `a9a003c`). Pins in `test_span_merge.py`: `test_a_first_answer_whose_own_spans_overlap_is_repaired_and_the_repair_answer_merged` (the repair is sent `(("spans", 1), "overlapping_same_style")`, as 1.0.0 sends it), `test_a_repair_after_a_first_answer_that_does_not_fit_its_schema_is_merged_not_refused`, `test_from_1_1_0_a_repair_answer_that_still_overlaps_is_merged_rather_than_refused`, `test_an_answer_with_another_problem_is_repaired_with_exactly_the_problems_1_0_0_would_send`. In `test_markup_snap.py`, `test_a_first_answer_only_the_snap_puts_right_is_accepted_without_a_repair_from_1_1_0` (`377873e`) catches the break that survived: it fails against that break (1 failed). In `test_structured_output.py`: `test_an_attempt_check_is_told_1_for_the_first_answer_and_2_for_the_repair_s`, `test_an_attempt_check_never_sees_an_answer_that_does_not_fit_the_schema`, `test_a_check_and_an_attempt_check_together_are_refused_before_any_model_call`. Planted breaks: an overlapping first answer merged, not repaired (3 failed); the repair answer refused, not merged (6); the repair sent the tidied answer's problems (5); the kept answer not tidied (13); the check always told attempt 1 (8); attempts numbered from 0 (7); the attempt check ignored (13); both checks accepted (1). Two did not fail. "Any first-answer problem repaired" is now caught by `377873e`. "The check wins over the attempt check" cannot change behaviour, because passing both raises first. |
| ac6 — (ruling B) replayed reports for 1.1.0 dev and held-out, and 1.2.0 dev, committed beside the untouched records, under a name the harness learns, each naming its record and the code's snap and merge version; `--as-recorded` reproduces each replayed report and checks a record only as a record, pinned by tests shown failing first; no model call | PASS | `641011f`: `<record stem>__replayed.json` and `.md`, each with `run.replay_of` and `run.markup_snap_and_merge` `"1"`. Records byte-identical (`shasum -a 256 -c`). Red at `4c12cc2`: 21 failed, 51 passed, all on assertions, against a skeleton that parsed `--write-replayed` and recorded no revision. Green at `c51b8eb`. One more test, `test_a_record_s_replay_says_it_did_not_compare_itself_with_the_recording`, was red first against the code before its fix (1 failed): the first writing run had printed "reproduces the recording" for a recording it had not compared. Committed reports pinned offline: `test_every_committed_report_is_listed_with_whether_it_reproduces`, `test_which_committed_reports_reproduce_from_this_checkout`, `test_each_committed_replayed_report_stands_beside_the_record_it_replays`. 12 planted breaks, all caught: every report reproducing as before (8 failed), none reproducing (15), the revision ignoring the version (3), a record's replay never compared with its replayed report (1), the replayed report overwriting its record (5), a plain replay overwriting a record (1), a plain replay going on past a recording of another revision (1), the replayed report naming no record (1), the record's detail overwritten (1), `--write-replayed` accepted for a reproducing report (1), reports never recording the revision (4), a report's revision never read (8). The "names no record" break first failed by a `KeyError` in the test's own read. That read now uses `.get` (`3a947da`), and the break fails on the assertion. No model call: every run was a replay. |
| Node `merge-same-style-spans`: span merge and card-span harness tests pass | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests/evidence tests/evals/card_spans packages/debate_core/tests/application/test_structured_output.py -p no:cacheprovider -q` → `2214 passed in 14.95s` before the sync; `2217 passed in 16.06s` after it. |

**Before the report** (after the sync onto v1-e09-t11).
* **The affected set: left to the pull request's `ci` check** (agreement 10).
  * `uv run --frozen scripts/affected_tests.py` chose 394 of 815 test files (48.3%) from 22 changed
    files. The root conftest imports `fake_router`, which imports the changed `structured_output.py`.
  * `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen scripts/affected_tests.py --run` was
    stopped at its 115-second limit (exit 124). It had reached 20% of 12,460 tests, with no failure
    or error before the stop. The same run before the sync also stopped at 20%, of 12,454 tests.
* **Within the two minutes**, the changed areas and the files t11 touched (the card service, export,
  `cut` and the model-integration tests, the promotion gate's tests) and the always-run list:
  * `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
    packages/debate_core/tests/evidence tests/evals/card_spans
    packages/debate_core/tests/application/test_card_service.py
    packages/debate_core/tests/application/test_card_service_e2e.py
    packages/debate_core/tests/application/test_structured_output.py
    packages/debate_core/tests/application/test_export_service.py
    packages/debate_cli/tests/test_cut_command.py tests/architecture tests/specs
    packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py
    packages/debate_cli/tests/test_container_factories.py packages/debate_core/tests/integrations/models
    tests/scripts/test_compare_evals.py -m "not slow and not live" -q -p no:cacheprovider`
    → `3422 passed in 51.17s`.
* **The other checks**, all passing:
  * `uv run --frozen ruff format --check .` → 2268 files already formatted;
  * `uv run --frozen ruff check .` → all checks passed;
  * `uv run --frozen pyright` (whole project, after the last format) → 0 errors;
  * `uv run --frozen lint-imports` → 20 kept, 0 broken;
  * `uv run --frozen python scripts/check_thin_handlers.py` → OK, 76 handlers;
  * `uv run scripts/validate_specs.py` → OK: 700 files, 41 epics, 637 tasks, 22 releases.

## After the sync onto v1-e09-t11 (the PM's ruling of 2026-12-11)

**The sync.**
* `scripts/task sync v1-e09-t10-overlapping-underlines-merged-before-the-guard` rebased 19 commits
  onto `origin/dev` at `a4db4b1`, t11's merge. It pushed nothing, because the branch is not on origin.
* It stopped once, on a conflict in `scripts/run_card_span_eval.py`'s module docstring. t11 added a
  paragraph on its promoted report and this task one on records. Both are kept.
* `card_selection.py` merged cleanly: t11's 1.1.0 pins and this task's constants sit side by side.
* Two of this task's tests, and its list of committed reports, used names t11 changed, because the
  default run is now 1.1.0. They now use t11's `BASELINE_VERSIONS`, `BASELINE_OPTIONS` and
  `BASELINE_STEM` for 1.0.0. The list also names t11's split-all report as one that must reproduce
  (`731a12b`).
* The re-keyed fake-router fixtures needed nothing more: the card service, export and `cut` tests
  pass with the snap and merge applied.

**The split-all report, replayed again** (`b584543`).
* The command:
  `.venv/bin/python scripts/run_card_span_eval.py --split all --select-version 1.1.0
  --markup-version 1.1.0 --cassettes
  ~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0`.
  It ran offline with no model call: exit 0, 30 cards (31 cases), 72 calls, 12 repairs.
* The first attempt exited 2. This task's plain-replay guard refuses to overwrite a report cut with
  another revision, and t11's names none. The ruling asked for exactly that overwrite, so t11's two
  files were removed and the replay was run again.
* `--as-recorded` on the new report → "this replay reproduces", exit 0.
* `shasum -a 256 -c` over the folder taken just before: only that report's `.json` and `.md`
  changed.
* Prompts, route, `answered_by`, split digest, totals and `unsupported_text_rate` (0) are identical to
  t11's. `run` gains `markup_snap_and_merge` `"1"`.

| Figure, split all (macro \| pooled) | t11's report | Replayed here |
|---|---|---|
| Selection F1 | 0.5213 \| 0.4531 | unchanged |
| Read-text completeness | 0.4653 \| 0.4018 | 0.4688 \| 0.4053 |
| Underline precision | 0.4006 \| 0.3838 | 0.4005 \| 0.3833 |
| Underline recall | 0.4075 \| 0.3316 | 0.4125 \| 0.3358 |
| Underline recall within the selection | 0.6314 \| 0.6039 | 0.6396 \| 0.6116 |
| Highlight precision | 0.1759 \| 0.1524 | 0.1750 \| 0.1528 |
| Highlight recall | 0.2276 \| 0.1919 | 0.2399 \| 0.2033 |
| Refused; calls, repairs, cost | 0; 72, 12, $2.0363 | unchanged |
| Covered read stretches | 227 of 565 | 229 of 565 |

Its dev and held-out aggregates equal the dev and held-out replayed reports' exactly. The figures
move for the reasons under *The replayed figures*.

**The gate, run locally.**
* `git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main`, then
  `uv run scripts/compare_evals.py gate --main-ref <ref> --head-ref HEAD`, as t11 ran it.
  `--frozen` cannot be used: the script carries inline metadata and has no lock file.
* **Against main** (`origin/main` at `3f82761`, no `config/promoted.yaml`) → exit 0, "Prompt
  promotion: pass". The candidate is this report, matched. Main has no promoted state, so this
  promotion sets the baseline, and only the absolute rules apply:

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | - | 0.000 |  | <= 0 | pass |
| unsupported cards (run) | all | overall | - | 0 |  | = 0 | pass |
| unsupported cards | all | overall | - | 0 |  | = 0 | pass |
| unsupported cards | dev | overall | - | 0 |  | = 0 | pass |
| unsupported cards | held-out | overall | - | 0 |  | = 0 | pass |
| refused cards | all | overall | - | 0 |  | no baseline |  |
| selection_f1 | held-out | overall | - | 0.535 |  | no baseline |  |
| underline_recall | held-out | overall | - | 0.424 |  | no baseline |  |
| selection_f1 | all | Policy | - | 0.570 |  | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | - | 0.396 |  | floor 0.31 (macro) | pass |
| selection_f1 | all | LD | - | 0.580 |  | floor 0.29 (macro) | pass |
| underline_recall | all | LD | - | 0.328 |  | floor 0.18 (macro) | pass |
| selection_f1 | all | PF | - | 0.459 |  | floor 0.28 (macro) | pass |
| underline_recall | all | PF | - | 0.475 |  | floor 0.25 (macro) | pass |

* **Against dev's 1.0.0 promoted state** (`--main-ref 24a077e`, dev before t11's merge, as t11
  ran it) → exit 0, "Prompt promotion: pass". The baseline is the Sonnet 4.6 1.0.0 report, read
  from that commit:

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | 0.000 | 0.000 | +0.000 | <= 0 | pass |
| unsupported cards (run) | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | dev | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | held-out | overall | 0 | 0 | +0 | = 0 | pass |
| refused cards | all | overall | 0 | 0 | +0 | may not rise | pass |
| selection_f1 | held-out | overall | 0.321 | 0.535 | +0.214 | drop <= 0.020 (macro) | pass |
| underline_recall | held-out | overall | 0.286 | 0.424 | +0.139 | drop <= 0.020 (macro) | pass |
| selection_f1 | all | Policy | 0.371 | 0.570 | +0.199 | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | 0.361 | 0.396 | +0.035 | floor 0.31 (macro) | pass |
| selection_f1 | all | LD | 0.348 | 0.580 | +0.232 | floor 0.29 (macro) | pass |
| underline_recall | all | LD | 0.232 | 0.328 | +0.096 | floor 0.18 (macro) | pass |
| selection_f1 | all | PF | 0.337 | 0.459 | +0.122 | floor 0.28 (macro) | pass |
| underline_recall | all | PF | 0.300 | 0.475 | +0.175 | floor 0.25 (macro) | pass |

* **Against current dev** (`origin/dev` at `a4db4b1`, t11's merge) → exit 0, "Card selection's
  promoted state is unchanged: nothing to compare". The pins and the report path are t11's;
  only the report's contents changed.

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
* **`tests/evals/baselines/card_spans/`:**
  * the three replayed reports, `.json` and `.md`;
  * t11's split-all 1.1.0 report, replayed again (the ruling of 2026-12-11).
  * No other existing file changed.
* **The spec:** both PM amendments of 2026-12-10, the ruling of 2026-12-11, ac4 to ac6, and one
  forbidden entry reworded (*Deviations*).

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
   * The task's title still said "so they cost no repair call and refuse no card". A rename is the
     PM's, so it was left. In review (2026-12-11) the PM retitled the task to the title in this
     report's header, and the spec, the epic node and the header now carry it.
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
9. **The t11 coordination, then the PM's ruling of 2026-12-11.**
   * At the first finish t11 had not merged, so the repoint was left to the PM.
   * The ruling (option A) came after t11 merged. Its promoted split-all 1.1.0 report was replayed
     before the snap and merge, so it no longer reproduced from this checkout.
   * After the sync it was replayed again and overwritten, so `golden_evaluation` names a report
     that reproduces. The ruling is recorded in the spec's description.
   * `config/promoted.yaml` was not touched: its path already names the report. So it is not added
     to the packages.
   * Overwriting it meant removing t11's two files first. This task's own guard refuses a plain
     replay over a report of another revision, which is the protection the guard exists for. The
     ruling asked for the overwrite of this one report.
   * The three replayed reports were written again after the rebase, so `run.commit` names a
     reachable commit.
10. **After the PM's verdict: the PR's `slow-tests` job failed, and one e2e test was changed outside
    the packages.** For the PM to confirm, with the two paths added to the spec's packages.
    * **What failed.** `tests/integration/test_e2e_failures.py::test_cut_writes_each_kind_of_sources_card_from_its_snapshot_and_verify_agrees`
      failed for 3 of its 4 sources (news, think-tank, government PDF). The job runs a pull
      request's slow tests, which my runs never select (`-m "not slow"` is the default), and the
      affected set before the report stopped at 20%.
    * **Why.** The test's router, `tests/fixtures/card/every_page_router.py`, answers every
      `card.markup` call with one underline ending at offset 20. The test pinned the underlined
      stretch as the evidence's first 20 characters. Since t11, `cut` runs 1.1.0, so this task's snap
      widens that end to the end of its word. For 3 sources character 20 is inside a word, so the
      underline now ends at 21, 26 and 21. In the journal article, character 20 is a space, so its
      end stays at 20. That is the snap working as ruled, not a fault in it.
    * **The change.** It changes only the test's expectation. Each `Source` now carries
      `underlined_end`, hand-counted from the hand-written expected extractions: news 21, think-tank
      26, government PDF 21, journal 20. Only offsets are added, no evidence text. Both files'
      docstrings say the snap widens the router's end. The router's answer is unchanged.
    * **Evidence.**
      * Red, at d60079f: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
        tests/integration/test_e2e_failures.py -m slow -q -p no:cacheprovider --tb=line -k
        test_cut_writes_each` → `3 failed, 1 passed`, the same three assertions as CI's log.
      * Green, CI's own step on the job's five files: `.venv/bin/python scripts/hard_stop.py 115 uv
        run --frozen python scripts/ci_slow_tests.py --test-files <the five files> --junit <file>` →
        exit 0, `12 passed`, the 12 tests CI ran.
      * Planted break: with `MARKUP_SNAP_AND_MERGE_FROM_VERSION` set to `9.9.9`, so no answer is
        snapped, the same three sources fail (`3 failed, 1 passed`). The constant was restored.
    * **The rest of the PR's checks passed**: all eight test parts, typecheck, lint,
      import-boundaries, spec-validate and test-selection. `ci` failed only because `slow-tests`
      did.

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

* **The harness's local detail could count the markup snap**, as it counts the selection snap
  (`snap_moved_boundaries`). Then the snap counts above would come from the harness, not from a
  scratch script, which the scratchpad keeps only until a reboot (E09).
* **The coach may want to see the snap's long moves.** 125 of dev's 300 inside-word edges move 4 or
  more characters, because the snap always widens. A per-card DOCX view of them would show whether
  widening is the right direction (E09, the coach's review).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-11

**Notes:**

Accepted, phase `Succeeded`, plain `scripts/task pr`, once the retitle below is committed. I checked
the branch against `origin/dev`: it is rebased onto t11, the worktree is clean, and it has 24 commits.

1. **Both rulings are built as ruled.** The snap and the merge run from `card.markup` 1.1.0 on, on the
   model's answer only, and behind one constant. Under ruling B, an overlapping first answer is
   repaired as before, and every accepted answer is snapped and merged. No card is refused in any
   round: round 2's `pf-004` and `pf-008` are now cut, covering 22 of 38 and 6 of 10 of the coach's read
   stretches. Red then green for each step, and 53 planted breaks.
2. **Deviation 1, the forbidden entry's new wording, is confirmed:** "Merging spans of different
   styles, or moving or widening a span other than by the markup snap to whole words". The old wording
   would have forbidden the amendment itself.
3. **Deviation 2: the PM retitles the task.** Its title still says "cost no repair call", which ruling
   B reversed. The new title is "Model markup spans are snapped to whole words and same-style overlaps
   merged before the guard, so no card is refused". The session changes the spec's `debate/title`, the
   E09 epic node's name and description, and this report's header. The task id and branch name stay
   the same.
4. **Deviations 3 to 9 are accepted.** Two choices are especially sound. The revision string in
   `run` lets the gate and the reproduction check tell recorded figures from replayed ones. And a
   plain replay now refuses to overwrite a record of another revision, which protects the committed
   history. The overwrite of t11's promoted split-all report is what the PM's 2026-12-11 ruling asked
   for, and `golden_evaluation` now names a report that reproduces from this code.
5. **Figures:** selection F1 is unchanged everywhere. Completeness rises slightly where the snap
   widens the marks (dev 0.4097 to 0.4151, promoted split-all 0.4018 to 0.4053), and
   `unsupported_text_rate` stays 0. The gate passes against main and against dev's 1.0.0 state.
6. **What ships:** since t11, every default `cut` and auto-cut runs 1.1.0 with the snap and the merge.
   That is the build for the coach's Blake cards.


**Later review, PM (Claude), 2026-12-11: Deviation 10 confirmed (option A).** The ACCEPTED verdict
stands. The e2e cut test pinned an underline end at offset 20, and this task's snap moves that end, so
the test's new expectation belongs with this task. The change is to the test only: hand-counted ends
(news 21, think-tank 26, government PDF 21, journal 20), no evidence text, and the fake model's answer is
unchanged. It was red at d60079f, green with CI's slow-tests step, and a planted break with the snap off
fails the same three. `tests/integration/test_e2e_failures.py` and `tests/fixtures/card/every_page_router.py`
stay in `constraints.packages`, and their comment now records the PM's confirmation. Process note: since
session runs skip slow tests, a task that changes `cut`'s output should run `scripts/ci_slow_tests.py` on
the tests that call `cut` before handing back.
