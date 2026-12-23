# Session report: v1-e41-t40-obsolete-tests-deleted-and-new-ones-limited

| | |
|---|---|
| Task | `v1-e41-t40-obsolete-tests-deleted-and-new-ones-limited` — The obsolete tests are deleted, and a rule limits new ones |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t40-obsolete-tests-deleted-and-new-ones-limited.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t40-obsolete-tests-deleted-and-new-ones-limited.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t40-obsolete-tests-deleted-and-new-ones-limited` |
| Session status | COMPLETE |

## Summary

1,130 collected tests and 13 one-off scripts are deleted, from the coach's list and nothing beyond it. The
collected count fell from 28,011 to 26,881, exactly that number. About 300 of the roughly 1,420 tests the
review listed stay, because something live uses them or their condition is not met; the table says which and
what each protects. The rule for new tests is working agreement 12, and is in `CLAUDE.md`, the task spec
template and the session report template.

**Look at first:** the review's own list of 23 scripts for item (b) is not in the repository, so I worked it out
from the spec's words (Decisions), and two of the plan checks in item (d) turned out not to be one-time.

## The list, item by item

| Item | Deleted | Kept | Scripts deleted | Why |
|---|---|---|---|---|
| (a) `test_task_restart.py`, two generated cases per finished task | 971 (477 + 494; the review counted 963) | the other 50 | none | They re-read old reports. |
| (b) One-off corpus scripts | 95 | see the next table | 13 | No other script, package, runbook, guide, workflow or unfinished spec uses them. |
| (c) `test_the_run_schedule_alone_after_the_failed_apply.py` | 40 | 0 | none | The one plan of 2026-11-16/17, for a task that is Succeeded. |
| (d) Cost tags: `test_cost_allocation_tags_plan_check.py` | 0 | 35 | none | Live. `aws-account-baseline.md`: "Any later plan of the organization root is checked the same way." `v1-e05-t19` kept the check for that. |
| (d) Model budget: `test_model_spend_budget_plan_check.py` | 0 | 28 | none | Live. The runbook uses the check again whenever a new model is billed, and `v1-e05-t24` (Pending) changes this budget. |
| (d) Backfile alert: `test_backfile_import_plan_check.py` | 18 | 2 | none | The alert's plan was one-time. The two kept tests guard current Terraform: no third schedule exists, and the storage figure that `caselist_run.tftest.hcl` cites this file for. |
| (e) `test_cutover_plan_checks.py` | 0 | 29 | none | Condition not met. `caselist-cutover.md`, "The fallback week on the Mac", still turns the cloud schedule off and on with step 8's check, and says the Mac keeps that ability. |
| (f) `test_prod_publish_checks.py` | 0 | 46 | none | Condition not met. `caselist-cutover.md`, "Until the promotion: prod is published by hand", is in force, and `dev-to-main-promotion.md` sends the operator to it. |
| (g) Sample-label digest | 0 | 6 | none | Live. The refusal for a labels file with no digest tells the operator to run `record_coach_sample_digest.py`; `landscape-model-evaluation-record.md` has its block. |
| (g) Taxonomy seed | 0 | 6 | none | Live. `v1-e32-t52` (Pending) extends `seed_landscape_taxonomy.py`; `landscape-taxonomy.md` uses it. |
| (g) Index format 5 proof | 0 | 4 | none | Condition not met. `evidence-search.md`, "Moving the index to format 5", sends format 5 to prod only after `v1-e39-t37`'s prod apply; `v1-e39-t35` and `t37` are both InProgress. The same section runs the proof. |
| (h) "The version this task bumped to or later" | 6 | 0 | none | True of every later version. |
| **Total** | **1,130** | | **13** | |

### Item (b), script by script

| Deleted script | Tests | | Deleted script | Tests |
|---|---|---|---|---|
| `count_block_inheritance` | 16 | | `diff_cite_lines_by_their_place` | 7 |
| `count_heading_placements` | 10 | | `diff_lines_between_body_paragraphs` | 3 |
| `count_in_round_markers` | 10 | | `diff_tag_above_a_cite` | 6 |
| `count_late_disclosures` | 5 | | `sample_matching_recall` | 11 |
| `count_matching_recall` | 3 | | `landscape_dry_run_by_section` | 6 |
| `count_tag_above_bracketed_cite` | 9 | | `landscape_table_tag_words` | 7 |
| `count_tags_by_rule` | 2 | | | |

| Kept script | Tests | What uses it |
|---|---|---|
| `sample_cite_shapes` | 24 + 10 | `v1-e31-t34` (Pending) samples with it |
| `sample_card_boundaries` | 24 | `v1-e31-t28` (Pending) redraws its sample with it |
| `count_card_boundaries` | 11 | `sample_card_boundaries` imports it |
| `compare_card_clusters` | 68 | both kept samplers import it |
| `count_bold_in_part_tags` | 5 | Nothing names it, but it is the only count per caselist of the inline card, which `v1-e31-t34` must count |
| `measure_rebuild_scaling` | 17 | `v1-e31-t39` (InProgress) |
| `parser_corpus_health` | 6 | `v1-e31-t05` (InProgress) |
| `compare_local_classifier` | 11 | two runbooks, and `v1-e32-t45` (Pending) |
| `classify_landscape_positions`, `assign_landscape_affs`, `read_landscape_texts` | 12, 10, 4 | `landscape-taxonomy.md`, and a runbook for the first |
| `first_search_wait` | 17 | `evidence-search.md` |
| `survey_docx_styles`, `analyze_team_formatting` | 24, 25 | kept by the spec |

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `obsolete-tests-deleted-and-new-ones-lim` | Done | One commit per item, then the rule |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: every item deleted or kept, with counts, scripts and what each kept one protects; (e), (f), (g) answered | PASS | The tables above. |
| ac2: the count falls by the number reported, no remaining file names a deleted one, the affected tests pass | PASS, with two specs noted | `pytest --collect-only -q`, before and after, ids compared → 28,011 to 26,881: 1,130 removed, 0 added, all in the files above. `git grep` for each deleted file, past reports left out → two finished or running specs only (Deviations). Affected tests: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → 163 files, 5,142 passed, 2 expected failures, 344 s; slow tests, 1 passed; exit 0. |
| ac3: the rule in the four places, with the tests that stay thorough | PASS | Agreement 12, `CLAUDE.md`, `task.template.yaml` and `session-report-template.md`; each names evidence text, removals, access control and spending limits. |
| Node: `uv run pytest tests/scripts/test_task_restart.py tests/docs tests/specs` | PASS | 359 passed, 67 s (run through `hard_stop.py 115`) |

Other checks: `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` (24 kept),
`validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` and
`check_thin_handlers.py` → all exit 0.

**Left to the pull request's CI:** 38 test files, 492 tests in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, as
`--run` always leaves them. I changed no file in either. `v1-e09-t18` merged into dev (`52d2705`) during the last run: it
merges cleanly with this branch and names nothing deleted here, but the affected set was not run on the two together.

## Files changed

* `tests/scripts`, `tests/docs`, `tests/infrastructure`, `packages/debate_core/tests`: the deletions. No kept test was edited.
* `scripts`: 13 files deleted, 5,024 lines.
* `docs/data` (three files) and one docstring in `landscape_late_disclosures.py`: they named deleted scripts, and now name the task.
* `docs/process`, `CLAUDE.md`, `plan_specs/_templates`: the rule.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 1,130 collected (121 test functions) | 0 |

## Deviations from the spec

* **Two specs still name a deleted test.** `v1-e32-t65` (Succeeded) records `test_count_block_inheritance.py` as the
  command it was accepted on, and this task's own spec names item (c)'s file. I left both: a finished spec is a
  record, like a past report, and finished specs already name 15 paths that no longer exist.
* **One docstring outside the listed packages was edited**, in `packages/debate_core/src`. ac2 needs it: it named
  `count_late_disclosures.py`. No code changed.

## Decisions and assumptions

* **Which scripts are the 23.** The spec names three patterns "and similar". I took every script those patterns match
  that has tests, and two similar ones, `landscape_dry_run_by_section` and `landscape_table_tag_words`: each counts
  over the corpus for one closed task, and nothing names either. If the coach did not mean those two, restore them from commit `dc0c726`.
* **The three hand-written tests that go with item (a)'s walk stay**, because the list says hand-written cases stay.
* **`test_backfile_import_plan_check.py` keeps its name**, because `caselist_run.tftest.hcl` points to it.
* **The runbook sections of the finished applies stay.** They record what was done and name no test.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

**For the coach: these also look obsolete. None was deleted.**

* Three tests in `test_task_restart.py` that loop over past reports, against point 4 of the new rule:
  `test_the_walk_over_existing_reports_is_not_vacuous`, `test_the_walk_over_reports_partial_accepts_is_not_vacuous` and
  `test_the_reports_the_marker_check_alone_now_refuses_are_all_of_succeeded_tasks`. The first two only guarded the deleted cases.
* Six tests beside item (h)'s that compare the parser version with an older one: five named
  `test_its_directory_sorts_after_...`, and `test_it_is_not_the_version_the_second_corpus_parse_wrote`.
* `debate_core/evidence/recall_shapes.py` and its 21 tests. Only the two deleted recall scripts used it.
* Parts of `in_round_markers.py` and `line_above_a_cite.py`, and `hits_by_section` in `landscape_scan.py`, which only
  deleted scripts used. The rest of those modules is live, so this needs a closer look.
* `compare_semantic_scholar_searches.py` and `tally_missed_units.py`: one-off scripts with no tests, so not on the list.

**For the PM:**

* `check_image_plan.py --run-schedule-only` was for item (c)'s plan alone and now has no tests. `ops/` is outside this
  task; the mode and its runbook section could go together.
* Delete (e) when the fallback week ends, (f) when the run's home moves to prod, and the format 5 proof when prod serves
  format 5. Each could be a line in the task that ends it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Accepted as complete. Read from the report, with the deletions, the remaining references and the rule checked on the branch.

* **1,130 tests and 13 scripts are deleted, all from the coach's approved list.** The collected count fell by exactly that number, and nothing was added.
* **Keeping about 300 of the listed tests is right.** Each protects something live or its condition isn't met: (e), (f) and the format 5 proof stay.
* **Accepted deviations:** a finished spec keeps the deleted test's name as a record, and one docstring outside the packages was corrected.
* **Accepted reading of item (b):** the spec says "and similar", so `landscape_dry_run_by_section` and `landscape_table_tag_words` fall under it.
* **The further candidates are not approved.** The PM puts them to the coach. The unused `--run-schedule-only` mode, and the later deletion of (e), (f) and the format 5 proof, go into the next PM batch.
* **The pull request's `ci` must be green before the merge.** It runs this branch together with `v1-e09-t18` for the first time.
