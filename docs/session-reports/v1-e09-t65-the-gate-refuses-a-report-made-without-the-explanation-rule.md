# Session report: v1-e09-t65-the-gate-refuses-a-report-made-without-the-explanation-rule

| | |
|---|---|
| Task | `v1-e09-t65-the-gate-refuses-a-report-made-without-the-explanation-rule` — The promotion gate refuses a report without the long explanation rule, and a card type with no held-out case |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t65-the-gate-refuses-a-report-made-without-the-explanation-rule.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t65-the-gate-refuses-a-report-made-without-the-explanation-rule.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t65-the-gate-refuses-a-report-made-without-the-explanation-rule` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The promotion gate now refuses three things it used to let through.** No label clears any of them, and each refusal says what does.

1. A card report `config/promoted.yaml` names that was not made with this checkout's rule for long explanations.
2. A typed `card.select` pin when the repository has no file under `prompts/card`.
3. A typed pin that guides a card type with no scored held-out case in its own report.

**Today's `config/promoted.yaml` passes,** with the same summary as before. No pin, prompt, golden card, split, committed report or threshold changed, and no model was called.

**The PM should look first at** [the one held-out answers card](#one-held-out-card-carries-answers). `card.select` 1.4.0 depends on it, and one committed recording had it refused.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-gate-refuses-a-report-made-without` | Done | The five `compare_evals` test files: 304 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a named report with no revision, or another one, is refused with and without the label; one with the checkout's passes | PASS | `pytest tests/scripts/test_compare_evals_explanation_rule.py` → 38 passed. [Shown failing first](#shown-failing-first) |
| ac2: a baseline with no revision or another one gives the note only; today's manifest passes against main | PASS | `test_a_baseline_not_made_with_it_is_noted_and_never_refused`, and [the gate runs](#the-gate-on-this-branch) |
| ac3: a typed pin with no file under `prompts/card` is refused with and without the label; the earlier typed tests pass with no verdict changed | PASS | `test_a_typed_pin_in_a_repository_with_no_card_prompt_file_is_refused`: six cases, failing first. The typed file: 21 passed. One `v1-e09-t47` test is deleted, [below](#deviations-from-the-spec) |
| ac4: the runbook states the three refusals and what clears each | PASS | `docs/runbooks/prompt-promotion.md`, "What the check does", step 9. `check_links.py` and `check_command_blocks.py` → OK |
| Node: Explanation rule in the gate checks pass | PASS | The node's `-k compare_evals` selects the five files, which I ran by name: 130, 21, 67, 48 and 38 passed |
| ac5: a typed pin needs a scored held-out case of each type it guides | PASS | Each clause and its test are [below](#ac5-clause-by-clause) |

### ac5, clause by clause

All in `test_compare_evals_explanation_rule.py`. The refusals were shown failing first.

| Clause | Test |
|---|---|
| Only dev cases scored: refused, naming the version and the type, with and without the label | `test_a_typed_pin_that_guides_a_type_with_no_scored_held_out_case_is_refused`, `dev-only` |
| A held-out case that was refused does not count | The same test, `dev-and-a-refused-held-out` and `a-refused-held-out` |
| Every type has a scored held-out case: passes | `test_the_summary_counts_the_held_out_cases_the_rule_asks_for`, and the typed file's passing tests |
| Every type `card.select` 1.4.0 guides has a held-out case in the committed set | `test_card_select_1_4_0_has_a_held_out_golden_case_of_each_of_its_five_types` |

### The gate on this branch

`compare_evals.py gate --main-ref <main> --head-ref HEAD`, at `de70f8b`:

| Against | Result |
|---|---|
| `origin/main` at `f4318db`, which holds the promotion | Exit 0, with and without `coach-approved`. The summary is byte for byte the old script's. Nothing the gate reads differs from main, so nothing is compared |
| `main` before that promotion, `d769ba4`, whose baseline was made without the rule | Exit 0. The note says the two reports treat long explanations differently, and nothing is refused |

**One line differs from the old script in the second run.** `v1-e09-t55`'s report, made without the rule, is no longer listed as another report that matches. Naming it would now be refused.

### Shown failing first

The new tests were run against the gate as it was: **33 failed and 5 passed.** The five are cases that must go on passing. Six of the 33 failed on the new wording, not on the verdict: five where the old gate already refused kritik for having no scored case, and the summary's new line.

**15 planted breaks, all caught.** Among them: the typed or the untyped report not asked, a dev case counted, a refused card counted, the split read from the report's rows, and an unrelated diff let through.

### Other checks

| Check | Result |
|---|---|
| The affected set, once, `--slow` | 115 test files, 3,737 passed in 208 s. No slow test was selected |
| `ruff check`, `ruff format --check`, whole-project `pyright` | Clean, 0 errors |
| `lint-imports`, `validate_specs.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions` | OK |

**Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed. They must be green before the merge.

## One held-out card carries answers

Each of the five types `card.select` 1.4.0 guides has a held-out case in the committed split, version 3 of the golden set, and a test holds that:

| impact | uniqueness | link | internal-link | answers |
|---|---|---|---|---|
| 5 | 4 | 2 | 2 | **1** (`pf-001`) |

* **If `pf-001` is refused in the recording for a pin, the pin is refused.** This has happened: of the six committed 1.4.0 reports of all 30 cards on version 2, one (with `card.markup` 1.1.0, `sample-4`) has it refused.
* **It rarely changes the verdict.** A refused card already fails a promotion whose baseline has none, and main's has none.
* **Retiring `pf-001` without another held-out answers card would block 1.4.0.** The new test would fail first.

## Files changed

* **The gate:** `scripts/compare_evals.py`. It still imports PyYAML and the standard library only.
* **New tests:** `tests/scripts/test_compare_evals_explanation_rule.py`.
* **Earlier tests, fixtures only,** apart from the deleted test:

| File | Fixture | What it gained |
|---|---|---|
| `test_compare_evals.py` | `tree_files` | Each report given as a mapping carries `run.long_explanations` at the checkout's revision (ruling 1) |
| `test_compare_evals_typed_select.py` | `tree`, `head_tree`, `main_tree` | The text of 1.4.0 and 1.5.0, their card types, and a split file with a held-out case |
| `test_compare_evals_typed_select.py` | `invented_report`, `on_version_2` | Scored cards. Local versions of the shared ones |
| `test_compare_evals_unmeasured_reports.py` | `on_version_2`, `on_2_already` | A split with two held-out cards. Local versions of the shared ones |

* **Documents:** `docs/runbooks/prompt-promotion.md`, this report and the task's phase. The runbook also says that a change of the rule's revision needs a new named report in the same pull request.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 38 | 1 | 0.8 |

It is over 25 because the refusals run with and without the label, and on a diff that moves nothing. They come from 15 test functions.

## Deviations from the spec

None is open. Batch 2026-12-26k put both rulings below in the spec.

* **The fixture exception was widened** (the PM's ruling 1 of 2026-12-26, on `2c38f2d`). The invented report the earlier tests share named no revision, so 63 tests that needed it accepted failed. The shared helper `tree_files` now adds the field. No assertion or verdict changed.
* **One earlier test is deleted** (the PM's ruling 2): `test_a_repository_with_no_prompt_text_at_all_is_said_to_be_unchecked`. It expected a pass where ac3 now refuses. `test_a_typed_pin_in_a_repository_with_no_card_prompt_file_is_refused` replaces it, with and without the label.

## Decisions and assumptions

* **A named report that is not there is refused too.** It names no revision. Before, deleting the file passed when nothing else moved.
* **Reports without the rule are not listed or suggested as matching,** as `v1-e09-t47` does for the whole-sentence step.
* **The summary's line on types** keeps its first sentence, which earlier tests read. It then gives the scored held-out cases of the typed report by type, and the types with only dev ones. The refusal uses the same count.

## Operator follow-ups

None. Nothing is deployed, recorded or pinned for this task.

## Follow-up work

* **No committed 1.4.0 report can be named for a typed pin.** Those made with the rule are of dev cards only, and the others were made before it. So a typed pin needs a new report. It has to be made on prod's route in any case.

## After the last sync

Rebased onto dev at `d3c8819`, with `v1-e09-t39`, `v1-e09-t67` and PM batch 2026-12-26k. PM batch 2026-12-27b merged while the affected set ran, so the branch was rebased again, onto `7f56a43`. That batch holds documents and specs only, and it changed none of this branch's commits.

* **One conflict, in `docs/runbooks/prompt-promotion.md`:** the bullet on a type with no scored held-out card, which `v1-e09-t67` had also rewritten. The operator approved the new text before the sync. It says the set has no held-out kritik case, because version 3's one kritik, `ld-020`, is on dev. `v1-e09-t67`'s text let a report that scores `ld-020` pin a kritik version, which ac5 refuses. The spec merged by itself: dev's text, with this task's phase.
* **ac5 is met,** clause by clause [above](#ac5-clause-by-clause). No code or test changed.
* **The gate against `origin/main` at `db7631e`:** exit 0, with and without `coach-approved`, and the same summary. **It printed no lines on long explanations or on types,** because main and dev now hold the same prompts, pins and reports, so nothing is compared. The run against `d769ba4` [above](#the-gate-on-this-branch) stays as the example of the long explanations note. The summary said only this:

  > Prompt promotion: pass. No prompt or model change: the diff from main touches none of [the paths the gate reads].

* **Tests:** the five gate files, 304 passed. The affected set, once, at `d3c8819`: 115 files, 3,773 passed in 192 s, and none of the slow tests it reached ran. After the second rebase, the 30 files that read documents and specs or test the gate were rerun: 1,043 passed. A wider rerun of what the batch reaches was stopped by its 115-second limit at 55%, with no failure, and is left to CI.
* **Clean:** `ruff check`, `ruff format --check`, whole-project `pyright`, `lint-imports`, `validate_specs.py` and the document checks.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, complete, at `c767c4e`.

* **All three refusals hold,** with and without `coach-approved`, and on a diff that moves nothing. `main`'s baseline is asked none of them. The reviewer planted nine breaks of its own, and the new tests caught each one.
* **The held-out refusal matches ac5** as PM batch 2026-12-26k words it: the split comes from the head's split file, a refused card does not count, no type is named in the check, and a test holds the committed set to a held-out case of each type `card.select` 1.4.0 guides.
* **The earlier gate tests change in their fixtures only.** No assertion, expected verdict or parameter changed, apart from the one deleted test the PM ruled on.
* **`v1-e09-t67` can still pass.** In a scratch copy with `v1-e09-t58`, `v1-e09-t39` and batch 26k merged in, a promotion that names prod's sample 1 on version 3 passes this gate against `main` as it is today. That report names the rule's revision, so either order of merging works.
* **Version 3 keeps every type 1.4.0 guides on held-out:** impact 5 cases, uniqueness 4, link 2, internal link 2, and answers 1, `pf-001`. It is not refused in any of prod's three reports. If it is ever refused or retired, 1.4.0 cannot be pinned.
* **Tests:** 626 of the gate, golden version and document tests pass, and ruff and pyright are clean on the script.

**It merges after `v1-e09-t39`, batch 2026-12-26k and `v1-e09-t67`,** with one more sync. That sync also corrects the runbook's sentence that the golden set has no kritik case: version 3 has one, on dev only.
