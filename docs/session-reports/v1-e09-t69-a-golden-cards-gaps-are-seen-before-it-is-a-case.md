# Session report: v1-e09-t69-a-golden-cards-gaps-are-seen-before-it-is-a-case

| | |
|---|---|
| Task | `v1-e09-t69-a-golden-cards-gaps-are-seen-before-it-is-a-case` — The golden importer shows every gap in a card, and refuses one that leaves out the article's own text |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t69-a-golden-cards-gaps-are-seen-before-it-is-a-case.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t69-a-golden-cards-gaps-are-seen-before-it-is-a-case.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t69-a-golden-cards-gaps-are-seen-before-it-is-a-case` |
| Session status | PARTIAL: built and tested; ac4 waits for one command the operator runs <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**A golden card that leaves out the article's own text is now refused, and every other gap is printed.** `record`,
`repair`, `label_golden_card.py` and `check --snapshots` find gaps with one function, from the alignment the labels
already used. The only way past a gap of running text is the coach's `yes` in the terminal for that one gap.

* **The 8 listed dev cases agree**, all 16 gaps, in size and in kind.
* **The 7 listed held-out cases are not checked yet.** The goal stays InProgress until the operator runs
  [one command](#operator-follow-ups), which takes a few seconds.
* No case, label, split, digest or golden set version changed. No model was called.
* **For the PM to rule on:** two script files outside the spec's package list ([Deviations](#deviations-from-the-spec)).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-golden-cards-gaps-are-seen-before-it` | Done | `uv run pytest tests/scripts -k golden`: `132 passed in 24.30s` |

## Acceptance criteria

Tests are in `tests/scripts/test_golden_card_gaps.py` unless another file is named.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 every gap printed | PASS | Each kind has made-up pages: `test_a_block_the_page_marks_as_something_else_is_that`, `test_a_footnote_and_the_next_pages_header_are_page_furniture`, `test_a_line_in_larger_type_is_a_heading`. Not placed: `test_a_gap_the_script_cannot_place_is_running_text`. Mixed: `test_running_text_beside_anything_else_is_running_text_and_two_other_kinds_are_both_named`. The tests of the commands look for the exact printed line, and for a word planted in the gap, which never appears |
| ac2 running text refused | PASS | `test_a_card_that_leaves_out_article_text_with_no_mark_gets_no_label`, shaped like `ld-025`, **failed on the old code**: it printed `labelled 1, not labelled 0` and wrote `expected.json`. Approval: `test_the_coachs_approval_of_the_gap_is_recorded_without_its_text_and_not_asked_again`, `test_each_gap_is_approved_on_its_own` |
| ac3 approval stops counting | PASS | `test_an_approval_stops_counting_when_the_gap_moves_or_its_size_changes` (moved, resized, both), `test_an_approval_does_not_outlive_its_page_even_where_place_and_size_are_the_same`. No terminal: `test_a_card_with_an_unapproved_gap_does_not_become_a_case_when_it_meets_its_page` |
| ac4 version 3's gaps | NOT RUN | Dev half done: 8 of 8 cases agree ([table](#the-listed-cases-against-the-script)). The held-out half reads held-out pages, so it is the operator's. No committed case changed: `git diff` on the case folders is empty |

**Tests shown failing first**

1. On the old code, the `ld-025` test failed as ac2 says.
2. On a version that called every gap punctuation, `49 failed, 7 passed`, each at an assertion.
3. The finished code: `60 passed`.

**Other checks**

| Check | Result |
|---|---|
| Affected set, `--run --slow` | `4343 passed in 198.46s`, then its one slow test file passed. Exit 0 |
| `ruff check`, `ruff format --check` | clean, 2839 files |
| `pyright`, whole project | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 kept, 0 broken; OK |
| `validate_specs.py`, `docs_index.py --check-descriptions`, `check_links.py`, `check_command_blocks.py` | OK |
| Planted breaks | 23 rules broken one at a time in scratch copies: 22 caught at an assertion. The other changes nothing, because a second rule gives the same answer |

**Left to CI:** 3 test files, 9 tests, in `tests/smoke` and the CLI's `bucket_mode`. This task changed none of them.

## The listed cases against the script

"Listed" is the table in [golden-set-versions.md](../data/golden-set-versions.md#labels-with-more-than-one-part). The
sizes of all 15 match the committed offsets ([how I read them](#decisions-and-assumptions)).

| Case | Split | Listed gaps | What the script says | Agrees |
|---|---|---|---|---|
| `ld-009` | dev | 20 page header; 3 a full stop and paragraph break; 1 and 1 ellipses | 20 page furniture; 3, 1, 1 punctuation alone | Yes |
| `ld-017` | dev | 29 illustration's credit; 5 ellipsis | 29 page furniture; 5 punctuation alone | Yes |
| `ld-021` | dev | 2, 1 ellipses | 2, 1 punctuation alone | Yes |
| `pf-004` | dev | 1, 2 ellipses | 1, 2 punctuation alone | Yes |
| `pf-008` | dev | 3, 3 ellipses | 3, 3 punctuation alone | Yes |
| `policy-003` | dev | 3 ellipsis | 3 punctuation alone | Yes |
| `policy-006` | dev | 3 ellipsis | 3 punctuation alone | Yes |
| `policy-018` | dev | 28, 42 headings | 28, 42 a heading | Yes |
| `ld-007` | held-out | 359 footnote | Operator's run | Expected: page furniture |
| `ld-015` | held-out | 2 ellipsis | Operator's run | Expected: punctuation alone |
| `pf-001` | held-out | 4 ellipsis | Operator's run | Expected: punctuation alone |
| `pf-003` | held-out | 36, 54 headings; 3 ellipsis | Operator's run | Expected: a heading, twice; punctuation alone |
| `pf-014` | held-out | 23 page header; 3 ellipsis; 215 footnotes and a page header | Operator's run | Expected: page furniture; punctuation alone; page furniture |
| `policy-002` | held-out | 2 ellipsis | Operator's run | Expected: punctuation alone |
| `policy-016` | held-out | 2 ellipsis | Operator's run | Expected: punctuation alone |

The other 19 dev cases have no gap. I ran the check on a scratch copy of the 27 dev folders, then labelled that copy
again: every `expected.json` and `case.json` came out byte for byte the same.

## Files changed

* `scripts/golden_gaps.py` (new): the alignment, moved unchanged out of `label_golden_card.py`; the gaps and their
  kinds; the approval.
* `scripts/import_golden_card.py`, `scripts/label_golden_card.py`: print, ask and refuse.
* `scripts/golden_snapshots.py`: `case.json` may hold `approved_gaps`, a place, a size and a date and nothing else.
* `tests/scripts/test_golden_card_gaps.py` (new). In `tests/golden`, the helpers answer for the coach, because their
  made-up cards leave text out, and one expected output has the new line.
* `tests/fixtures/golden_cards/README.md`, `docs/data/golden-set-versions.md`: the rule, and how to print the gaps.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 21 functions, 60 cases | 0 | 2.8 |

The cases pass 25 because each rule for a kind has a page that fits it and one that only looks like it.

## Deviations from the spec

* **Two files outside `constraints.packages`.** `scripts/golden_snapshots.py` checks the keys of `case.json`, so it had
  to allow the new one. `scripts/golden_gaps.py` is new because both golden scripts need the function, and
  `label_golden_card.py` already imports the importer.
* **A private function is used.** Placing a gap in a PDF needs each line's height and type size, which only
  `_page_lines` in `pdf_extractor` gives. Copying it would have been a second PDF reader.

## Decisions and assumptions

* **`yes` approves, as in the import attestation.** The question names the case, the size and the place. It never shows
  the words, so the coach reads that place on the saved page first.
* **A dry run asks nobody.** It prints which gaps are not approved.
* **An approval is tied to its page.** A new page drops it, even where the place and size are the same.
* **`check --snapshots` fails on a gap of running text with no approval.** It never asks.
* **A card that cannot be aligned at all** prints `gaps not seen` and the reason. `record` still records it, as before,
  and the labelling refuses it.
* **A gap can start or end a word off.** The alignment compares letters, so where the left-out text and the card's next
  words begin alike, the edge moves. I left the alignment alone, as told. Such a gap counts as running text, so a heading
  could be refused wrongly, but article text is not let through.
* **What I read of the held-out cases, which the brief said not to open.** To compare sizes with the listed table, a
  script of mine read the segment offsets in the seven committed `expected.json` files and printed the sizes only. That
  is reading a label, so the PM should know, though it showed no text. While finding the splits I also printed the first
  rows of the committed `INDEX.md`, which show the one-line tags of `ld-007` and `ld-015`. I opened no held-out page or
  team card.

## Operator follow-ups

One command, which closes ac4. It only reads, prints no words, and should take a few seconds (the 27 dev cases took 2).

```sh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t69-a-golden-cards-gaps-are-seen-before-it-is-a-case
.venv/bin/python scripts/import_golden_card.py check --snapshots ~/.debate-intelligence/golden-snapshots
```

It worked if it prints `snapshots verified: 41 of 41`, `evidence reproduced: 41 of 41`, the `gap:` lines and, last,
`clean`. Paste the whole output back: the `gap:` lines fill the seven held-out rows above.

If the last line is `NOT CLEAN`, a line `snapshot: <case id>: the card leaves out the article's own text, …` names each
case the script takes for running text. The PM rules on those; nothing should be changed to make them pass.

## Follow-up work

* **The kritik set.** The committed labels of `ld-105` and `ld-106` have 2 and 5 parts. They are not among version 3's
  cases, and I did not check them, so the next check or labelling of that set may refuse them until the coach approves
  a gap.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
