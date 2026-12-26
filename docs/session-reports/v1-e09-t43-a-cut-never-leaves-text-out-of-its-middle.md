# Session report: v1-e09-t43-a-cut-never-leaves-text-out-of-its-middle

| | |
|---|---|
| Task | `v1-e09-t43-a-cut-never-leaves-text-out-of-its-middle` — A cut is one unbroken passage: nothing between its first and last word is left out |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t43-a-cut-never-leaves-text-out-of-its-middle.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t43-a-cut-never-leaves-text-out-of-its-middle.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t43-a-cut-never-leaves-text-out-of-its-middle` |
| Session status | COMPLETE: every criterion passes. The pull request's CI must be green before the merge <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**A cut is now one unbroken passage, in the CLI and in the cut worker, at every `card.select` version.** Built as
ruled; nothing in the code contradicted the ruling. No model was called, and no prompt version, golden label or
prod pin changed.

* **Edits and old cards:** a deletion inside a quotation is refused with the rule, and one at an edge still works.
  `verify` names every card that leaves text out, with how many characters, and changes no status.
* **What the rule costs in the evaluation:** 5 more committed reports stop replaying, so 12 of 37 reproduce and 25
  are records.
* **Look at this first: long cuts on prod's version.** On `card.select` 1.1.0 with Sonnet 4.6, 16 of 30 saved answers
  named several passages, and joining adds more than 3,000 characters to 8 of them. The worst gains 9,461 words. `cut`
  says so, as ruled, and nothing caps it. On 1.4.0 no saved answer needs joining.
* **Merge order:** after `v1-e09-t26`. Its branch and this one conflict in two files
  ([below](#files-shared-with-work-in-flight)).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cut-never-leaves-text-out-of-its-midd` | Done | Its criterion command: `541 passed in 15.06s` |

## Acceptance criteria

The new tests were run first against code that joined, refused and warned about nothing: `55 failed, 623 passed, 2
errors in 18.46s` over 11 files. The 2 errors are a shared card fixture that cannot be built until cuts are joined.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 joining | PASS | `test_every_card_select_version_s_cut_leaves_nothing_out_between_its_passages` and `test_a_typed_cut_is_joined_and_moved_too` (the CLI's path), `test_a_web_cut_leaves_nothing_out_between_its_passages` (the cut worker's). Each failed in the red run and passes now |
| ac2 deletions | PASS | `test_edit_policy.py`, `test_card_edit_service.py`: refused inside with `LEAVES_TEXT_OUT` and the rule in the message, accepted at either edge. The refusal tests failed in the red run |
| ac3 `verify` | PASS | `test_docx_verify.py`, `test_verify_docx.py`, `test_verify_manifest.py`, `test_verify_command.py`: found from the record and from the body, with the count, status and exit code unchanged, also in `--json`. Failed in the red run. The guide's folder loop was run on sample files and named only the files with a gap |
| ac4 the counts | PASS | [The counts](#the-counts) below, and in [card-span-paragraph-edges.md](../data/card-span-paragraph-edges.md#several-passages-joined-into-one). The 12 reports said to reproduce were each replayed with `--as-recorded` and did |
| ac5 documents | PASS | [ADR-0018](../adr/0018-card-evidence-omissions.md) is amended with the rule and 2026-12-23. [cut-worker.md](../runbooks/cut-worker.md) names this task among what the deployed image must have |

**Other checks**

| Check | Result |
|---|---|
| Affected set, `--run --slow` | `12310 passed, 2 xfailed in 533.49s`, then its 12 slow tests passed. Exit 0. The 2 expected failures are the parser's, not this task's |
| `ruff check`, `ruff format --check` | clean, 2523 files |
| `pyright`, whole project | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 kept, 0 broken; OK |
| `docs_index.py --check-descriptions`, `check_links.py`, `check_command_blocks.py`, `validate_specs.py` | OK |
| Planted breaks | 20 of 20 caught, each in a scratch copy of this branch |

**Left to CI:** 43 test files, 521 tests (`tests/smoke` and the CLI's `bucket_mode`). I ran the one smoke file I changed,
`tests/smoke/test_cut_smoke.py`, by name: 12 passed.

## The counts

Every committed report's saved `card.select` answers were replayed with the join off and on. As a control, for all 37
the replayed selections had the sizes the report recorded, and F1 with the join off equalled the table `v1-e09-t25`
measured.

| | Reports |
|---|---|
| Committed | 37 |
| Have cards cut as several passages | 25 |
| Have none, and reproduce | 12, all on `card.select` 1.4.0 |
| Stopped replaying because of this task alone | 5, all `v1-e09-t36`'s on 1.2.0 |
| Had already stopped for another reason | 20 |

Each of the 25 now carries its count (`run.cards_cut_as_several_passages`), and `--as-recorded` refuses it, saying why.
No score in any report changed. The count for each report is in
[card-span-committed-reports.md](../data/card-span-committed-reports.md#every-committed-report).

**Selection F1 rises in 19 of the 25 and falls in 6,** by at most 0.027. The ones that matter most:

| Saved answers | Cards joined | Over 3,000 characters | Selection F1 |
|---|---|---|---|
| 1.1.0 on Sonnet 4.6, prod's version | 16 of 30 | 8 | 0.522 to 0.549 |
| 1.2.0 high on Sonnet 5.5, committed | 4 of 30 | 0 | 0.631 to 0.627 |
| 1.3.0 high, the largest fall | 17 of 30 | 6 | 0.637 to 0.610 |

**What stands in the five golden cards' gaps,** described and not quoted. The coach rules on them in `v1-e09-t39`; no
label changed.

| Card | Characters | What stands there |
|---|---|---|
| `ld-007` | 359 | A footnote, set in the middle of a sentence by the page break |
| `pf-014` | 23 | A running header: the publication's name and a page number |
| `pf-014` | 215 | Two footnotes and a running footer with a page number, in the middle of a sentence |
| `pf-003` | 36 and 54 | Two section headings |
| `ld-009` | 20 | A list mark, the document's code and a page number |
| `ld-017` | 29 | An illustration credit |
| `ld-017` | 5 | An ellipsis the article itself prints, inside a quotation |

So most of what the coach skipped is page furniture that reading the PDF put into the text. A card that spans it now
carries it. Three of these cards also have gaps of 1 to 3 characters the spec does not list: ellipses the article
prints, and in `ld-009` a full stop with a paragraph break.

## Files changed

* **`debate_core`, joining:** `paragraph_edges.py` (`join_passages`), one call in `card_selection.py`, and the count of
  characters added, carried through `selection_contract.py`, `card_types.py` and `card_service.py`.
* **`debate_core`, editing:** `edit_policy.py`, `edits.py`, `card_edit_service.py`, `ports/card_edit_log.py`.
* **`debate_core`, verifying:** `docx_verify.py`, `verification_types.py`, `verify_manifest.py`, and the regenerated
  `schemas/verify_result.v1.json`.
* **`debate_cli`:** `commands/verify.py`, `presenters/cut_presenter.py`, the README.
* **Evaluation:** `report.py`, `runner.py`, `run_card_span_eval.py`, and one key in each of 25 committed reports.
* **Documents:** ADR-0018, the cut worker's runbook, the coach's guide, the two card span data pages, and
  `snapshot-text-format.md`.
* **Fixtures:** three recorded-answer files, all written by hand. Two replace the ones for the two-passage card.

### Files shared with work in flight

I test-merged this branch with each of the three as they stood on 2026-12-24.

| Task | Files we both change | Test merge |
|---|---|---|
| `v1-e09-t26` | `card_selection.py`, `test_card_span_runner.py`, `card-span-committed-reports.md` | Conflicts in the last two |
| `v1-e09-t41` | `card_service.py`, `test_cut_command.py`, the CLI's README | Conflict in `card_service.py`: neighbouring arguments, keep both |
| `v1-e42-t09` | `cut-worker.md` | Clean |

**At the sync with `v1-e09-t26`:** its branch adds nine reports, all on `card.select` 1.4.0, where I expect no card of
several passages. Replay the nine with `--as-recorded` to confirm it, then add them to the counts of 12 and 37.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 24 (8 of them renamed or rewritten from a removed one) | 24 | about 3 (3.8 for the added ones, 0.8 for the removed; the renamed smoke test, 2.4, is left out of both) |

The removed ones tested a deletion becoming an omission, and edges between two passages. Neither can happen now. The
exporter's, renderer's and old cards' tests keep their two-passage card through a fixture that leaves passages apart, so
their byte-for-byte pins did not move.

## Deviations from the spec

1. **Files outside the spec's packages.** `docs/evidence/snapshot-text-format.md`: its rules for edits would have been
   false. `packages/debate_core/schemas/verify_result.v1.json` is generated from the result `verify` returns. `tests/fixtures`
   holds the test cards.
2. **`verify` no longer calls a card shortened to one side of its gap a hidden cut.** It had given `HIDDEN_CUT` when
   the marker was gone. The ruling tells the coach to shorten such a card by hand, and the advice would otherwise have
   led to another warning. A gap with text still on both sides is reported as before.

## Decisions and assumptions

* **A paragraph break alone is not text left out.** Where the source can be read, a gap of only blank space gives no
  warning. Where it cannot, the gap is counted.
* **The negation flag on an edit is now yes or no.** It used to point at the omission holding the dropped word, and an
  edit no longer makes one.
* **One comment is out of date on purpose.** `SelectedPassage` still says that what lies between passages is omitted.
  That text is part of the schema a repair call carries, so changing it would stop more recordings from replaying.

## Operator follow-ups

None before the merge. The cut worker's image must be built from a commit that has this task, as its runbook now says.

## Follow-up work

* **Very long joined cuts on prod's 1.1.0:** the PM may want a limit, or to weigh this in the promotion to 1.4.0. No
  change is made here.
* **The golden cards' gaps:** `v1-e09-t39`, with the table above.

## After the sync with `v1-e09-t26`

Rebased on 2026-12-25 onto `6d17537`, dev with `v1-e09-t26`. The counts above are the 37 reports measured before it.

**Now 46 reports are committed: 21 reproduce and 25 are records.** All 21 are on `card.select` 1.4.0.

`v1-e09-t26`'s nine reports were each replayed offline with `--as-recorded`, and all nine reproduce. None has a card cut
as several passages: a joined card's markup call would have found no recorded answer.

| Marked up by, with `card.markup` 2.2.0 | Sample 4 | Sample 5 | Sample 6 |
|---|---|---|---|
| Sonnet 4.6 | reproduces | reproduces | reproduces |
| Sonnet 5.5 | reproduces | reproduces | reproduces |
| Sonnet 5.6 | reproduces | reproduces | reproduces |

**Conflicts:** `test_card_span_runner.py` (one docstring) and `card-span-committed-reports.md` (three places), resolved as
the PM set out. Three counts had merged without a conflict and were out of date, so they were corrected from 12 to 21:
"Reason 3" in the same document, `card-span-paragraph-edges.md`, and a second docstring in the test file.
`card_selection.py` merged by itself, with the join and the 2.2.0 entries both in it.

| Check | Result |
|---|---|
| `tests/evals/card_spans`, `test_labelled_markup.py`, `test_paragraph_edges.py`, `test_card_service.py` | 772 passed in 70.60 s |
| Affected set, `--run --slow` | 12350 passed, 2 xfailed in 443.67 s; then its 12 slow tests passed. Exit 0 |
| `tests/smoke/test_cut_smoke.py`, by name | 12 passed in 22.23s |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py` | clean; 0 errors; 24 kept, 0 broken; OK |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |

Left to CI, as before: 43 test files, 521 tests.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-24

**Notes:** Accepted as complete. The code and tests were read on the branch, and no test was run for this review.

* **ac1 to ac5 pass, and the Goal is Succeeded.**
* **No route can leave text out of a new card's middle.** `cut`, `find`, auto-cut and the cut worker all select through `CardSelector.select`, which joins the passages after any repair, at every version, typed or not, and before the markup call. An edit can only shorten a card from an end.
* **Length and distance change nothing,** as ruled: the hole is filled however long it is. Past 3,000 characters `cut` says how many. `find`, auto-cut and web cuts do not say it.
* **A printed card** shows the joined text whole, with no mark where the passages met. What the model does not underline prints like any other text it leaves unmarked.
* **Old cards** still read, export and verify as before, now with `TEXT_LEFT_OUT` beside the status. The change to `HIDDEN_CUT` (deviation 2) is accepted: a card shortened to one side of its gap has no gap.
* **Recordings:** 25 of the 37 committed reports carry a count and are refused on replay as records; 12 reproduce. No score in a report changed.
* **No assertion was weakened.** The removed tests covered a deletion becoming an omission and edges between passages, which cannot happen now. The tests of old cards keep a two-passage card.
* **For the PM, before cutting is turned on for students:** the cut worker selects with `card.select` 1.1.0, where 8 of 30 saved answers grew by more than 3,000 characters. That needs a newer version there, or a limit.
* **Not checked:** the test results, planted breaks, F1 changes and replays are the report's; no live call has marked up a very long joined cut; the golden cards' gaps were not compared with their pages.
* **Merge order:** not before the promotion is done. `v1-e09-t26` first, then this, then `v1-e09-t41`. At the sync with `v1-e09-t26`, replay its nine reports and correct the counts, in `card-span-committed-reports.md` and the test. The pull request's `ci` must be green.
