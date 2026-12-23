# Session report: v1-e41-t39-a-sessions-test-run-on-the-mac-is-short

| | |
|---|---|
| Task | `v1-e41-t39-a-sessions-test-run-on-the-mac-is-short` — A session's test run on the Mac is short: the slow groups go to CI, one run at a time, and fewer tests chosen by mistake |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t39-a-sessions-test-run-on-the-mac-is-short.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t39-a-sessions-test-run-on-the-mac-is-short.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t39-a-sessions-test-run-on-the-mac-is-short` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

`scripts/affected_tests.py --run` is now a short run made for the Mac. It leaves `tests/smoke` and `bucket_mode`
to the pull request's CI and says how many files and tests that is, runs one at a time across the
worktrees, and does not choose every test because the root `conftest.py` imports `settings.py`. CI's
selection has none of those exceptions. The one change to it is that a sentence in a package module's
string is no longer a dependency on the module it names.

Of 45 merged changes replayed, CI's selection is the same for 42. The other three all changed
`card_selection.py`: they chose 853, 874 and 905 files, and now choose 189, 211 and 211.
Choosing takes 17% to 39% of the time it did, in nine timed pairs. On the operator's Mac, one
`--run --slow` for the same change took 423 s with dev's scripts and 238 s with these. The second ran under
a clearly higher load, so the pair gives no precise speedup.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-sessions-test-run-on-the-mac-is-short` | Succeeded | |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: both slow groups left out of `--run` and `--run --slow`, printed, still in CI's selection | PASS | `test_a_run_leaves_the_two_slow_groups_to_ci_which_still_chooses_them`, both flags. Red on dev's scripts: the run took the groups' failing tests. CI's side is read from `ci_test_selection.py` itself. |
| ac2: two worktrees never overlap; the wait names the holder, is not counted, and a killed holder frees the lock | PASS | `test_a_second_worktrees_run_waits_for_the_first_and_its_clock_waits_too`, holder ending and holder killed; `test_hard_stop_gives_a_run_that_waited_its_whole_limit_and_no_more`. Red: the second run started at once, and hard_stop.py stopped the waiting run at its limit. |
| ac3 (amended): `card_selection.py` no longer chooses every test; `settings.py`, or a module it imports, chooses fewer in `--run`, which prints what it left, and everything in CI | PASS | `test_a_module_named_in_a_package_modules_prose_is_no_dependency` (two sentences red before; three strings that are still dependencies pass before and after) and `test_a_settings_change_runs_what_reaches_it_another_way_and_ci_runs_every_test`, for `settings.py` and for a module it imports (the choice red on dev's scripts, the printed line red before it was written). On the real repository: `ce41193`, 905 files before and 211 after. |
| ac4: at least 40 merged changes replayed, files and time, every dropped file explained | PASS | 45 replayed; see [The replay](#the-replay). Times are for nine of them, not all 45. |
| ac5: both passes carry `--dist worksteal`; one real run before and after on the Mac | PASS | `test_both_passes_deal_their_tests_with_worksteal`, red before (the not-slow pass dealt with `load`). Before: 423 s, exit 0. After: 238 s, exit 0. See [The two timed runs](#the-two-timed-runs). |
| ac6: the four places state the new rule and the interim rule is gone | PASS | `test_the_agreement_the_prompt_the_guide_and_claude_md_state_the_rule_and_not_the_interim_one`, red before. |
| Node: Short Mac runs checks pass | PASS | `uv run pytest tests/scripts -k 'affected_tests and not planted or hard_stop'`, on five workers: 191 passed in 45.24s. |

**Tests run**, each under `hard_stop.py`:

* The new tests against dev's scripts: 10 failed, 4 passed. The four are the controls: three strings that must
  stay dependencies, and a run that is still stopped at its limit after its wait.
* The eight test files that load the changed scripts (`test_affected_tests.py`, `test_hard_stop.py`,
  `test_ci_workflow_test_selection.py`, `test_ci_workflow_selection_once_and_no_queue.py`,
  `test_ci_slow_tests_the_affected_set_reaches.py`, and three in `tests/architecture`): 428 passed in 57 s.
* `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` (24 kept),
  `check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py`, `validate_specs.py`: all clean.
* The "after" timed run is also this branch's affected set on its final code: 4,660 passed, then 12 slow
  tests passed. It holds the changed test files again and `test_ci_workflow_test_job.py`.

**Left to the pull request's CI:** 11 files of `tests/smoke` and `bucket_mode`, 166 tests. They passed in the
"before" run, on the same tree. The planted-break cases are validate-dev's alone (agreement 10) and were not
run. No failure was seen in either run.

## The two timed runs

Run back to back on 2026-12-23, with nothing paused, by the PM's ruling. The change was this branch plus one
comment line in `debate_core/integrations/discovery/crs_reports.py`, which is out again and was never
committed. Each run was `hard_stop.py 600 ... affected_tests.py --run --slow`, and neither reached the limit.

| | Before (dev's scripts, `edc11ca`) | After (this branch) |
|---|---|---|
| Whole run | 423 s | 238 s |
| Choosing | 29.3 s | 9.1 s |
| Not-slow pass | 372 s, 126 files, 4,826 passed | 204 s, 115 files, 4,660 passed |
| Slow pass | 20 s, 12 passed | 21 s, 12 passed |
| Left to CI | nothing | 11 files, 166 tests |
| 1-minute load at start, highest, end | 2.9, 35.6, 10.5 | 10.5, 54.1, 43.5 |
| Test processes of other worktrees, sampled every 20 s | `v1-e39-t38` in 7 of 22 samples; the main checkout in 1 | the main checkout in 1 of 13 samples |

The load differed a lot. The second run started and finished under more of it, though part of any run's load
is its own workers, which `worksteal` keeps busier. So the times stand as measured, with no speedup claimed
from them. The other sessions open on the Mac were "Spans by sentence and word IDs" and "Tub cookie keys out
of Terraform state" just before the runs. Just after them, "Spend caps and rate limits" had opened and the
second of those had closed.

## The replay

Each change was replayed with `--diff` against its first parent, by dev's scripts and by this branch's. The
45 are the newest first-parent commits on dev at `edc11ca`, less the bot's refreshes. "`--run`" is the
number of files a session would run, and "left" the slow-group files it leaves to CI. "whole" is
shared test ground, which is every test in CI and no run on the Mac.

| Change | Task | Files changed | CI before | CI after | `--run` | Left |
|---|---|---|---|---|---|---|
| `edc11ca` | v1-e09-t37 | 59 | 320 | 320 | 279 | 41 |
| `3153ed0` | PM batch 2026-12-23a | 23 | 101 | 101 | 96 | 5 |
| `575b7c9` | v1-e42-t08 | 41 | 138 | 138 | 128 | 10 |
| `60907e4` | v1-e07-t36 | 11 | 151 | 151 | 140 | 11 |
| `ce41193` | v1-e09-t18 | 29 | 905 | 211 | 198 | 13 |
| `4e395ab` | PR #1091 | 5 | 49 | 49 | 48 | 1 |
| `82da8d7` | PR #1090 | 1 | 51 | 51 | 50 | 1 |
| `f94160e` | v1-e42-t02 | 56 | whole | whole | whole | |
| `6443216` | PR #1086 | 9 | 49 | 49 | 48 | 1 |
| `4c20559` | v1-e09-t36 | 30 | 295 | 295 | 254 | 41 |
| `468c93f` | PR #1082 | 8 | 60 | 60 | 58 | 2 |
| `0876b95` | v1-e39-t35 | 61 | 524 | 524 | 463 | 61 |
| `611e867` | PR #1080 | 2 | 36 | 36 | 35 | 1 |
| `8818ccf` | v1-e39-t37 | 12 | 374 | 374 | 313 | 61 |
| `ab8cc5b` | PR #1078 | 5 | 36 | 36 | 35 | 1 |
| `4c344fa` | PR #1077 | 9 | 49 | 49 | 48 | 1 |
| `c3015cb` | v1-e42-t07 | 12 | whole | whole | whole | |
| `10f3f33` | PR #1075 | 7 | 40 | 40 | 39 | 1 |
| `7ebdfe5` | v1-e09-t30 | 10 | 272 | 272 | 231 | 41 |
| `3891e6e` | v1-e31-t39 | 19 | 609 | 609 | 548 | 61 |
| `60bb914` | PR #1071 | 7 | 40 | 40 | 39 | 1 |
| `7388fb1` | v1-e39-t33 | 57 | whole | whole | whole | |
| `f75fae1` | v1-e09-t29 | 8 | 98 | 98 | 93 | 5 |
| `3567ba5` | v1-e09-t25 | 43 | 874 | 211 | 197 | 14 |
| `7062c31` | v1-e39-t32 | 6 | 108 | 108 | 103 | 5 |
| `6d92573` | v1-e42-t01 | 17 | 122 | 122 | 117 | 5 |
| `eb149aa` | v1-e09-t17 | 41 | 872 | 872 | 584 | 61 |
| `1ddcf04` | PR #1063 | 8 | whole | whole | whole | |
| `ce25b47` | PR #1061 | 31 | 63 | 63 | 61 | 2 |
| `d1424f5` | v1-e40-t53 | 8 | 97 | 97 | 71 | 26 |
| `f232b00` | v1-e09-t20 | 8 | 292 | 292 | 231 | 61 |
| `a074dc0` | v1-e09-t29 | 6 | 102 | 102 | 96 | 6 |
| `842c105` | v1-e39-t32 | 10 | 373 | 373 | 312 | 61 |
| `412eb70` | v1-e09-t23 | 24 | 121 | 121 | 118 | 3 |
| `455c1da` | v1-e09-t14 | 18 | 314 | 314 | 253 | 61 |
| `0e28c0a` | v1-e39-t31 | 21 | 867 | 867 | 713 | 61 |
| `7d6fdc1` | PR #1053 | 8 | 40 | 40 | 39 | 1 |
| `84d203a` | v1-e09-t22 | 2 | 49 | 49 | 48 | 1 |
| `5fb1f2a` | v1-e08-t32 | 17 | 404 | 404 | 343 | 61 |
| `55adfea` | v1-e09-t20 | 55 | whole | whole | whole | |
| `9dbd5b9` | PR #1048 | 19 | 63 | 63 | 61 | 2 |
| `dac524a` | v1-e09-t17 | 14 | 853 | 189 | 176 | 13 |
| `d6ed0d0` | v1-e09-t13 | 27 | 851 | 851 | 790 | 61 |
| `9f32c0d` | v1-e09-t16 | 35 | 847 | 847 | 574 | 61 |
| `f469cff` | v1-e40-t51 | 5 | 93 | 93 | 67 | 26 |

No change gained a file. With the prose rule switched off, this branch chose exactly dev's files for each of
the three that differ, so the rule is the whole difference.

**Why each file below is no longer chosen.** The reason is the same for all 724. `settings.py` has two
help texts that say which constant of `debate_core.application.card_selection` holds a default. The old
reading took them as `settings.py` depending on `card_selection.py`. A file then followed from
`settings.py`, either by importing it or by being beneath the root `conftest.py`, which imports it.
`settings.py` does not import `card_selection.py`. A test that reaches it by a real import is still chosen.

<details><summary>619 files no longer chosen for all three changes</summary>

* `packages/debate_api/tests/browser/test_search_pages_in_chromium.py`
* `packages/debate_api/tests/browser/test_tub_dev_journey.py`
* `packages/debate_api/tests/test_access_audit.py`
* `packages/debate_api/tests/test_app_logging.py`
* `packages/debate_api/tests/test_audit_record_schema.py`
* `packages/debate_api/tests/test_auth_account_page.py`
* `packages/debate_api/tests/test_auth_authorization_matrix.py`
* `packages/debate_api/tests/test_auth_callback.py`
* `packages/debate_api/tests/test_auth_csrf.py`
* `packages/debate_api/tests/test_auth_enrolment.py`
* `packages/debate_api/tests/test_auth_no_self_service_replacement.py`
* `packages/debate_api/tests/test_auth_pages_and_script.py`
* `packages/debate_api/tests/test_card_download.py`
* `packages/debate_api/tests/test_card_download_image.py`
* `packages/debate_api/tests/test_card_download_limits.py`
* `packages/debate_api/tests/test_cloud_smoke_checks.py`
* `packages/debate_api/tests/test_copy_card.py`
* `packages/debate_api/tests/test_exposure.py`
* `packages/debate_api/tests/test_landscape_bundles.py`
* `packages/debate_api/tests/test_landscape_image.py`
* `packages/debate_api/tests/test_landscape_pages.py`
* `packages/debate_api/tests/test_landscape_pages_golden.py`
* `packages/debate_api/tests/test_search_pages.py`
* `packages/debate_api/tests/test_search_pages_find_on_openev.py`
* `packages/debate_api/tests/test_search_pages_follow_ups.py`
* `packages/debate_api/tests/test_search_pages_passage.py`
* `packages/debate_api/tests/test_search_pages_seasons.py`
* `packages/debate_api/tests/test_session_lifetimes.py`
* `packages/debate_api/tests/test_smoke.py`
* `packages/debate_api/tests/test_suppression_in_pages.py`
* `packages/debate_cli/tests/bucket_mode/test_backfile_parser_versions_in_caselist_runs.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_auth_expired_names_the_wednesday_login.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_held_sources_drift.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_held_uploads.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_kills.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_login_hint_names_the_task_role.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_openev_reimport.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_parse_fix_names_the_cloud_run.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_publish_hint_names_the_cloud_run.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_removal.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_rerun_hint_names_the_cloud_run.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_restore.py`
* `packages/debate_cli/tests/bucket_mode/test_bucket_mode_token_errors_name_the_cloud_cure.py`
* `packages/debate_cli/tests/bucket_mode/test_caselist_runs_remote_reads_per_file_decisions.py`
* `packages/debate_cli/tests/bucket_mode/test_parse_owed.py`
* `packages/debate_cli/tests/bucket_mode/test_pull_stage_lines.py`
* `packages/debate_cli/tests/bucket_mode/test_restore_run_state.py`
* `packages/debate_cli/tests/bucket_mode/test_store_sync_leaves_the_run_state_alone.py`
* `packages/debate_cli/tests/bucket_mode/test_world_ends_the_renewals_its_test_started.py`
* `packages/debate_cli/tests/bucket_mode/test_world_paces_requests_on_its_own_clock.py`
* `packages/debate_cli/tests/commands/test_caselist_auth.py`
* `packages/debate_cli/tests/commands/test_caselist_auth_keychain_errors.py`
* `packages/debate_cli/tests/commands/test_caselist_auth_secrets_manager.py`
* `packages/debate_cli/tests/commands/test_caselist_import_late_weekly.py`
* `packages/debate_cli/tests/commands/test_caselist_path_hold_output.py`
* `packages/debate_cli/tests/commands/test_caselist_pull.py`
* `packages/debate_cli/tests/commands/test_caselist_pull_names_no_path.py`
* `packages/debate_cli/tests/commands/test_caselist_pull_parses.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_aggregates_output.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_bucket_objects_left.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_held_at_import_output.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_names_no_path.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_output_loose_ends.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_plan_output.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_requester_line.py`
* `packages/debate_cli/tests/commands/test_caselist_remove_source_plan_names_no_team.py`
* `packages/debate_cli/tests/commands/test_caselist_residue_clearing_output.py`
* `packages/debate_cli/tests/commands/test_caselist_runs.py`
* `packages/debate_cli/tests/commands/test_caselist_status_held_parsed_files.py`
* `packages/debate_cli/tests/commands/test_caselist_status_held_paths.py`
* `packages/debate_cli/tests/commands/test_caselist_status_panels.py`
* `packages/debate_cli/tests/commands/test_plain_doctor_reaches_no_network.py`
* `packages/debate_cli/tests/commands/test_tub_users.py`
* `packages/debate_cli/tests/test_batch_report_command_cost_line.py`
* `packages/debate_cli/tests/test_batch_report_refused_line.py`
* `packages/debate_cli/tests/test_caselist_backfile_survey.py`
* `packages/debate_cli/tests/test_caselist_cards.py`
* `packages/debate_cli/tests/test_caselist_import.py`
* `packages/debate_cli/tests/test_caselist_import_first_seen.py`
* `packages/debate_cli/tests/test_caselist_parse.py`
* `packages/debate_cli/tests/test_caselist_parse_newer_fingerprint_table.py`
* `packages/debate_cli/tests/test_caselist_parse_publish_only.py`
* `packages/debate_cli/tests/test_caselist_parse_publish_only_dry_run.py`
* `packages/debate_cli/tests/test_caselist_publish.py`
* `packages/debate_cli/tests/test_caselist_reimport_openev_metadata.py`
* `packages/debate_cli/tests/test_caselist_retire.py`
* `packages/debate_cli/tests/test_feeds_command.py`
* `packages/debate_cli/tests/test_fetch_command.py`
* `packages/debate_cli/tests/test_files_check_findings_presenter.py`
* `packages/debate_cli/tests/test_files_suggest_presenter.py`
* `packages/debate_cli/tests/test_landscape_cassettes.py`
* `packages/debate_cli/tests/test_landscape_evaluate_block_classification.py`
* `packages/debate_cli/tests/test_landscape_evaluate_holdout.py`
* `packages/debate_cli/tests/test_landscape_evaluate_labels_guard.py`
* `packages/debate_cli/tests/test_landscape_evaluate_route.py`
* `packages/debate_cli/tests/test_migration_from_a_newer_build.py`
* `packages/debate_cli/tests/test_missing_profile_and_missing_grant.py`
* `packages/debate_cli/tests/test_os_error_text_in_results.py`
* `packages/debate_cli/tests/test_presenters_configuration_gaps_named_with_their_cure.py`
* `packages/debate_cli/tests/test_presenters_no_provider_hint_and_partial_message.py`
* `packages/debate_cli/tests/test_pull_refused_before_the_bucket_is_built.py`
* `packages/debate_cli/tests/test_recorded_failure_codes.py`
* `packages/debate_cli/tests/test_replay_default_hint_scope.py`
* `packages/debate_cli/tests/test_retryable_store_failures.py`
* `packages/debate_cli/tests/test_search_presenter.py`
* `packages/debate_cli/tests/test_search_presenter_not_configured.py`
* `packages/debate_cli/tests/test_search_presenter_standing_feed.py`
* `packages/debate_cli/tests/test_smoke.py`
* `packages/debate_cli/tests/test_sync_notifier_kinds.py`
* `packages/debate_cli/tests/test_tub_index.py`
* `packages/debate_cli/tests/test_tub_index_prune.py`
* `packages/debate_cli/tests/test_unreadable_suppression_list_names_no_path.py`
* `packages/debate_cli/tests/test_usage_command.py`
* `packages/debate_cli/tests/test_version.py`
* `packages/debate_core/tests/application/caselist/test_a_cmir_file_is_imported_as_cmir.py`
* `packages/debate_core/tests/application/caselist/test_backfile_parser_versions.py`
* `packages/debate_core/tests/application/caselist/test_bucket_mode_held_sources_drift.py`
* `packages/debate_core/tests/application/caselist/test_camp_manifest_is_read_by_every_build.py`
* `packages/debate_core/tests/application/caselist/test_camp_metadata.py`
* `packages/debate_core/tests/application/caselist/test_camp_openev_words.py`
* `packages/debate_core/tests/application/caselist/test_camp_rows_carry_the_openev_camp_word.py`
* `packages/debate_core/tests/application/caselist/test_camp_rows_carry_upstream_identity.py`
* `packages/debate_core/tests/application/caselist/test_camp_split_into_openevs_three_camps.py`
* `packages/debate_core/tests/application/caselist/test_caselist_backfile_step_lines.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_bucket_mode_banners_name_the_next_cloud_run.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_bucket_mode_hints_point_at_the_cloud.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_bucket_mode_publish_hints_point_at_the_cloud.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_names_an_os_error_by_class_and_errno.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_names_publish_only_per_caselist.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_names_the_cloud_cure_in_bucket_mode.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_owes_a_drifted_manifest_again.py`
* `packages/debate_core/tests/application/caselist/test_caselist_sync_publish_stage_loose_ends.py`
* `packages/debate_core/tests/application/caselist/test_held_path_inbox_copies.py`
* `packages/debate_core/tests/application/caselist/test_held_path_loose_ends.py`
* `packages/debate_core/tests/application/caselist/test_held_rows_publish_nothing.py`
* `packages/debate_core/tests/application/caselist/test_held_skipped_rows_withhold_the_manifest.py`
* `packages/debate_core/tests/application/caselist/test_import_service.py`
* `packages/debate_core/tests/application/caselist/test_import_window_ordering.py`
* `packages/debate_core/tests/application/caselist/test_inbox_retention.py`
* `packages/debate_core/tests/application/caselist/test_junk_beside_a_held_link.py`
* `packages/debate_core/tests/application/caselist/test_landscape_stage.py`
* `packages/debate_core/tests/application/caselist/test_landscape_state.py`
* `packages/debate_core/tests/application/caselist/test_manifest_and_aggregate_residue.py`
* `packages/debate_core/tests/application/caselist/test_manifest_write_fsyncs_its_directory.py`
* `packages/debate_core/tests/application/caselist/test_new_count_and_first_seen.py`
* `packages/debate_core/tests/application/caselist/test_one_rule_for_rewritten_manifests_property.py`
* `packages/debate_core/tests/application/caselist/test_openev_ids_by_source.py`
* `packages/debate_core/tests/application/caselist/test_openev_import.py`
* `packages/debate_core/tests/application/caselist/test_openev_metadata_reimport.py`
* `packages/debate_core/tests/application/caselist/test_openev_metadata_reimport_republish.py`
* `packages/debate_core/tests/application/caselist/test_parse_owed_record.py`
* `packages/debate_core/tests/application/caselist/test_parsed_store_removal.py`
* `packages/debate_core/tests/application/caselist/test_path_parser.py`
* `packages/debate_core/tests/application/caselist/test_pending_work_owes_every_unpublished_snapshot.py`
* `packages/debate_core/tests/application/caselist/test_preflight_sweeps_earlier_probes.py`
* `packages/debate_core/tests/application/caselist/test_publish_plan.py`
* `packages/debate_core/tests/application/caselist/test_publish_service.py`
* `packages/debate_core/tests/application/caselist/test_pull_after_the_run_home_moved_is_skipped.py`
* `packages/debate_core/tests/application/caselist/test_pull_contains_unreadable_local_files.py`
* `packages/debate_core/tests/application/caselist/test_pull_fails_a_stage_not_the_run_on_what_it_cannot_read.py`
* `packages/debate_core/tests/application/caselist/test_pull_pending_publish_keeps_earlier_findings.py`
* `packages/debate_core/tests/application/caselist/test_pull_stage_failure_codes.py`
* `packages/debate_core/tests/application/caselist/test_refused_local_store_callers.py`
* `packages/debate_core/tests/application/caselist/test_removal_aggregates_rewrite.py`
* `packages/debate_core/tests/application/caselist/test_removal_confirms_raw_and_parsed_deletes.py`
* `packages/debate_core/tests/application/caselist/test_removal_covers_inbox_revisions.py`
* `packages/debate_core/tests/application/caselist/test_removal_covers_later_camp_uploads.py`
* `packages/debate_core/tests/application/caselist/test_removal_covers_later_uploads.py`
* `packages/debate_core/tests/application/caselist/test_removal_held_digest_files_are_this_builds.py`
* `packages/debate_core/tests/application/caselist/test_removal_held_digest_record.py`
* `packages/debate_core/tests/application/caselist/test_removal_keeps_the_parse_owed.py`
* `packages/debate_core/tests/application/caselist/test_removal_later_camp_uploads_plan.py`
* `packages/debate_core/tests/application/caselist/test_removal_later_uploads_plan.py`
* `packages/debate_core/tests/application/caselist/test_removal_lists_held_digests.py`
* `packages/debate_core/tests/application/caselist/test_removal_names_other_holders.py`
* `packages/debate_core/tests/application/caselist/test_removal_path_hold_plan.py`
* `packages/debate_core/tests/application/caselist/test_removal_path_versions.py`
* `packages/debate_core/tests/application/caselist/test_removal_plan.py`
* `packages/debate_core/tests/application/caselist/test_removal_purges_inbox.py`
* `packages/debate_core/tests/application/caselist/test_removal_reaches_full_archives.py`
* `packages/debate_core/tests/application/caselist/test_removal_reaches_landscape_school_views.py`
* `packages/debate_core/tests/application/caselist/test_removal_residue.py`
* `packages/debate_core/tests/application/caselist/test_removal_rewrites_aggregates.py`
* `packages/debate_core/tests/application/caselist/test_removal_rewrites_camp_path_aggregates.py`
* `packages/debate_core/tests/application/caselist/test_removal_school_view_selection.py`
* `packages/debate_core/tests/application/caselist/test_removal_service.py`
* `packages/debate_core/tests/application/caselist/test_removal_withdraws_one_camp_path.py`
* `packages/debate_core/tests/application/caselist/test_removed_path_hold_for_inbox_copies.py`
* `packages/debate_core/tests/application/caselist/test_removed_path_holds_later_imports.py`
* `packages/debate_core/tests/application/caselist/test_residue_clearing_gaps.py`
* `packages/debate_core/tests/application/caselist/test_run_lock_key_is_the_bucket_policys.py`
* `packages/debate_core/tests/application/caselist/test_scheduled_pull_guard.py`
* `packages/debate_core/tests/application/caselist/test_status_and_the_sweep_share_one_rule.py`
* `packages/debate_core/tests/application/caselist/test_status_mismatch_kinds.py`
* `packages/debate_core/tests/application/caselist/test_status_names_a_held_uploads_parsed_file.py`
* `packages/debate_core/tests/application/caselist/test_status_reports_held_digests.py`
* `packages/debate_core/tests/application/caselist/test_status_service.py`
* `packages/debate_core/tests/application/caselist/test_stopped_run_notices_for_a_token_code_or_a_refused_token_secret.py`
* `packages/debate_core/tests/application/caselist/test_store_sync_skip_reasons.py`
* `packages/debate_core/tests/application/caselist/test_store_sync_withholds_manifests.py`
* `packages/debate_core/tests/application/caselist/test_summary_names_no_camp_file.py`
* `packages/debate_core/tests/application/caselist/test_suppression_list.py`
* `packages/debate_core/tests/application/caselist/test_suppression_list_is_read_by_every_build.py`
* `packages/debate_core/tests/application/caselist/test_suppression_path_holds.py`
* `packages/debate_core/tests/application/caselist/test_sync_download_allowance_is_never_negative.py`
* `packages/debate_core/tests/application/caselist/test_sync_fetches_revised_camp_files.py`
* `packages/debate_core/tests/application/caselist/test_sync_held_path_refusals_are_counted_by_request.py`
* `packages/debate_core/tests/application/caselist/test_sync_report_stage_keeps_what_it_found_and_its_kind.py`
* `packages/debate_core/tests/application/caselist/test_sync_skips_suppressed_downloads.py`
* `packages/debate_core/tests/application/caselist/test_sync_state_files_are_written_durably.py`
* `packages/debate_core/tests/application/caselist/test_takedown_preflight_identity.py`
* `packages/debate_core/tests/application/caselist/test_unsuppress_and_removal_profile.py`
* `packages/debate_core/tests/application/caselist/test_version_retention.py`
* `packages/debate_core/tests/application/caselist/test_version_retention_lifecycle.py`
* `packages/debate_core/tests/application/caselist/test_withdrawn_copies_fail_status.py`
* `packages/debate_core/tests/application/test_aff_assignment.py`
* `packages/debate_core/tests/application/test_analytic_texts.py`
* `packages/debate_core/tests/application/test_analytic_texts_shown_whole_report.py`
* `packages/debate_core/tests/application/test_article_fetch.py`
* `packages/debate_core/tests/application/test_article_registration_service.py`
* `packages/debate_core/tests/application/test_article_service.py`
* `packages/debate_core/tests/application/test_batched_provider_result_counts.py`
* `packages/debate_core/tests/application/test_camp_path_on_occurrence_rows.py`
* `packages/debate_core/tests/application/test_card_edit_service.py`
* `packages/debate_core/tests/application/test_card_placer_linker_words_held_compactly.py`
* `packages/debate_core/tests/application/test_caselist_backfile_rules.py`
* `packages/debate_core/tests/application/test_caselist_backfile_survey.py`
* `packages/debate_core/tests/application/test_caselist_card_stats.py`
* `packages/debate_core/tests/application/test_caselist_fake_repository.py`
* `packages/debate_core/tests/application/test_caselist_login.py`
* `packages/debate_core/tests/application/test_caselist_parse.py`
* `packages/debate_core/tests/application/test_caselist_parse_held_uploads.py`
* `packages/debate_core/tests/application/test_caselist_parse_incremental_equivalence.py`
* `packages/debate_core/tests/application/test_caselist_parse_newer_fingerprint_table.py`
* `packages/debate_core/tests/application/test_caselist_parse_placement_state.py`
* `packages/debate_core/tests/application/test_caselist_parse_publish_only.py`
* `packages/debate_core/tests/application/test_caselist_parse_publish_only_dry_run.py`
* `packages/debate_core/tests/application/test_caselist_parse_streams_occurrence_rows.py`
* `packages/debate_core/tests/application/test_caselist_run_state_sources.py`
* `packages/debate_core/tests/application/test_caselist_sync.py`
* `packages/debate_core/tests/application/test_caselist_sync_full_archive.py`
* `packages/debate_core/tests/application/test_caselist_sync_index_stage.py`
* `packages/debate_core/tests/application/test_caselist_sync_landscape_stage.py`
* `packages/debate_core/tests/application/test_caselist_sync_late_weekly.py`
* `packages/debate_core/tests/application/test_caselist_sync_memory_figures.py`
* `packages/debate_core/tests/application/test_caselist_sync_run_lock.py`
* `packages/debate_core/tests/application/test_caselist_sync_run_state.py`
* `packages/debate_core/tests/application/test_caselist_sync_stage_times_and_volume.py`
* `packages/debate_core/tests/application/test_cassette_filing.py`
* `packages/debate_core/tests/application/test_citation_service.py`
* `packages/debate_core/tests/application/test_coach_sample_labels_file.py`
* `packages/debate_core/tests/application/test_coach_sample_relabel.py`
* `packages/debate_core/tests/application/test_configuration_gaps_named_with_their_cure.py`
* `packages/debate_core/tests/application/test_daily_presets.py`
* `packages/debate_core/tests/application/test_debate_file_parser_fake.py`
* `packages/debate_core/tests/application/test_digest_service.py`
* `packages/debate_core/tests/application/test_digest_templates.py`
* `packages/debate_core/tests/application/test_errors.py`
* `packages/debate_core/tests/application/test_evidence_profiles.py`
* `packages/debate_core/tests/application/test_evidence_search.py`
* `packages/debate_core/tests/application/test_evidence_search_cursor_check.py`
* `packages/debate_core/tests/application/test_evidence_search_passage.py`
* `packages/debate_core/tests/application/test_evidence_search_ranking.py`
* `packages/debate_core/tests/application/test_evidence_search_result_count.py`
* `packages/debate_core/tests/application/test_evidence_search_scale.py`
* `packages/debate_core/tests/application/test_evidence_sync.py`
* `packages/debate_core/tests/application/test_evidence_sync_leaves_the_run_state_alone.py`
* `packages/debate_core/tests/application/test_evidence_sync_skip_reasons.py`
* `packages/debate_core/tests/application/test_fakes.py`
* `packages/debate_core/tests/application/test_federated_dedupe.py`
* `packages/debate_core/tests/application/test_federated_dedupe_shared_doi.py`
* `packages/debate_core/tests/application/test_federated_ranking.py`
* `packages/debate_core/tests/application/test_federated_search.py`
* `packages/debate_core/tests/application/test_federated_search_articles.py`
* `packages/debate_core/tests/application/test_file_publish_service.py`
* `packages/debate_core/tests/application/test_file_quality_mutations.py`
* `packages/debate_core/tests/application/test_file_recipes.py`
* `packages/debate_core/tests/application/test_file_recipes_attributed_and_held.py`
* `packages/debate_core/tests/application/test_file_suggest_service.py`
* `packages/debate_core/tests/application/test_holdout_sitting.py`
* `packages/debate_core/tests/application/test_inbox_purge_deletions_fsync_the_directory.py`
* `packages/debate_core/tests/application/test_landscape_dry_run_text_caches.py`
* `packages/debate_core/tests/application/test_landscape_late_disclosures.py`
* `packages/debate_core/tests/application/test_landscape_page_sizes.py`
* `packages/debate_core/tests/application/test_landscape_report.py`
* `packages/debate_core/tests/application/test_landscape_restored_copy.py`
* `packages/debate_core/tests/application/test_landscape_run.py`
* `packages/debate_core/tests/application/test_landscape_scan.py`
* `packages/debate_core/tests/application/test_landscape_scan_fixed_lines.py`
* `packages/debate_core/tests/application/test_landscape_schools.py`
* `packages/debate_core/tests/application/test_landscape_seeding.py`
* `packages/debate_core/tests/application/test_landscape_staleness.py`
* `packages/debate_core/tests/application/test_landscape_transition_plans.py`
* `packages/debate_core/tests/application/test_landscape_trends.py`
* `packages/debate_core/tests/application/test_no_provider_hint_and_counted_providers.py`
* `packages/debate_core/tests/application/test_not_configured_is_not_partial.py`
* `packages/debate_core/tests/application/test_plan_texts.py`
* `packages/debate_core/tests/application/test_port_conformance.py`
* `packages/debate_core/tests/application/test_rename_into_place_writers_fsync_their_directory.py`
* `packages/debate_core/tests/application/test_repaired_prompt.py`
* `packages/debate_core/tests/application/test_restored_copy_marker.py`
* `packages/debate_core/tests/application/test_run_state_home_moved.py`
* `packages/debate_core/tests/application/test_run_state_keeps_per_file_decisions.py`
* `packages/debate_core/tests/application/test_run_state_saves_held_digests.py`
* `packages/debate_core/tests/application/test_search_index_build.py`
* `packages/debate_core/tests/application/test_search_index_holder.py`
* `packages/debate_core/tests/application/test_search_index_holder_app_log.py`
* `packages/debate_core/tests/application/test_search_index_holder_formats.py`
* `packages/debate_core/tests/application/test_search_index_holder_suppression.py`
* `packages/debate_core/tests/application/test_search_index_identical_rebuild_skipped.py`
* `packages/debate_core/tests/application/test_search_index_prune.py`
* `packages/debate_core/tests/application/test_search_index_prune_seasons.py`
* `packages/debate_core/tests/application/test_search_index_publish.py`
* `packages/debate_core/tests/application/test_search_index_publish_season.py`
* `packages/debate_core/tests/application/test_search_index_refresh_checked_against.py`
* `packages/debate_core/tests/application/test_search_index_shrink_guard.py`
* `packages/debate_core/tests/application/test_search_index_stage.py`
* `packages/debate_core/tests/application/test_search_narrowing.py`
* `packages/debate_core/tests/application/test_search_within.py`
* `packages/debate_core/tests/application/test_season_indexes.py`
* `packages/debate_core/tests/application/test_settings.py`
* `packages/debate_core/tests/application/test_settings_cloud_run.py`
* `packages/debate_core/tests/application/test_settings_environments.py`
* `packages/debate_core/tests/application/test_settings_missing_working_folder.py`
* `packages/debate_core/tests/application/test_settings_model_profile.py`
* `packages/debate_core/tests/application/test_settings_newer_build_names.py`
* `packages/debate_core/tests/application/test_settings_run_alerts.py`
* `packages/debate_core/tests/application/test_settings_semantic_scholar_insecure_http_removed.py`
* `packages/debate_core/tests/application/test_settings_stand_in_endpoints.py`
* `packages/debate_core/tests/application/test_settings_user_credentials.py`
* `packages/debate_core/tests/application/test_snapshot_canonical_url.py`
* `packages/debate_core/tests/application/test_snapshot_service.py`
* `packages/debate_core/tests/application/test_store_sync_skips_parsed.py`
* `packages/debate_core/tests/application/test_sync_runs.py`
* `packages/debate_core/tests/application/test_topic_config_plan_mechanism_words.py`
* `packages/debate_core/tests/application/test_untagged_cards_keep_the_order_of_tagged_cards.py`
* `packages/debate_core/tests/application/test_verify_manifest.py`
* `packages/debate_core/tests/application/test_year_and_month_dates_in_a_cite.py`
* `packages/debate_core/tests/application/tub/test_tub_rules.py`
* `packages/debate_core/tests/arguments/landscape/test_aff_assignment.py`
* `packages/debate_core/tests/arguments/landscape/test_analytic_texts.py`
* `packages/debate_core/tests/arguments/landscape/test_analytic_texts_own_side.py`
* `packages/debate_core/tests/arguments/landscape/test_analytic_texts_shown_whole.py`
* `packages/debate_core/tests/arguments/landscape/test_answering_stance.py`
* `packages/debate_core/tests/arguments/landscape/test_block_classification_blocks.py`
* `packages/debate_core/tests/arguments/landscape/test_coach_review_positions.py`
* `packages/debate_core/tests/arguments/landscape/test_cp_planks.py`
* `packages/debate_core/tests/arguments/landscape/test_evaluation_pipeline_score.py`
* `packages/debate_core/tests/arguments/landscape/test_evaluation_scan_hits.py`
* `packages/debate_core/tests/arguments/landscape/test_generic_answers.py`
* `packages/debate_core/tests/arguments/landscape/test_generic_k_description_rekeys.py`
* `packages/debate_core/tests/arguments/landscape/test_harms_under_impact.py`
* `packages/debate_core/tests/arguments/landscape/test_headings.py`
* `packages/debate_core/tests/arguments/landscape/test_holdout_sample.py`
* `packages/debate_core/tests/arguments/landscape/test_holdout_scan.py`
* `packages/debate_core/tests/arguments/landscape/test_impacts.py`
* `packages/debate_core/tests/arguments/landscape/test_kritikal_aff.py`
* `packages/debate_core/tests/arguments/landscape/test_link_chains.py`
* `packages/debate_core/tests/arguments/landscape/test_link_lead_ins.py`
* `packages/debate_core/tests/arguments/landscape/test_local_classifier.py`
* `packages/debate_core/tests/arguments/landscape/test_matcher.py`
* `packages/debate_core/tests/arguments/landscape/test_model_stage.py`
* `packages/debate_core/tests/arguments/landscape/test_pages.py`
* `packages/debate_core/tests/arguments/landscape/test_placements.py`
* `packages/debate_core/tests/arguments/landscape/test_plan_text.py`
* `packages/debate_core/tests/arguments/landscape/test_plan_text_sheet.py`
* `packages/debate_core/tests/arguments/landscape/test_readable_impact_chains.py`
* `packages/debate_core/tests/arguments/landscape/test_render.py`
* `packages/debate_core/tests/arguments/landscape/test_review_queue_order.py`
* `packages/debate_core/tests/arguments/landscape/test_scan_marked_hits.py`
* `packages/debate_core/tests/arguments/landscape/test_scenario_vocabulary.py`
* `packages/debate_core/tests/arguments/landscape/test_seeding.py`
* `packages/debate_core/tests/arguments/landscape/test_side_role.py`
* `packages/debate_core/tests/arguments/landscape/test_tags_in_the_tables.py`
* `packages/debate_core/tests/arguments/landscape/test_third_list_scrub.py`
* `packages/debate_core/tests/arguments/landscape/test_transition_plan_text.py`
* `packages/debate_core/tests/contracts/test_article_repository_contract.py`
* `packages/debate_core/tests/contracts/test_card_repository_contract.py`
* `packages/debate_core/tests/contracts/test_evidence_object_store_contract.py`
* `packages/debate_core/tests/contracts/test_model_router_contract.py`
* `packages/debate_core/tests/contracts/test_search_repository_contract.py`
* `packages/debate_core/tests/contracts/test_snapshot_store_contract.py`
* `packages/debate_core/tests/domain/caselist/test_entities.py`
* `packages/debate_core/tests/domain/caselist/test_minimization.py`
* `packages/debate_core/tests/domain/caselist/test_values.py`
* `packages/debate_core/tests/domain/test_article.py`
* `packages/debate_core/tests/domain/test_base.py`
* `packages/debate_core/tests/domain/test_built_file_metadata.py`
* `packages/debate_core/tests/domain/test_card.py`
* `packages/debate_core/tests/domain/test_card_occurrence.py`
* `packages/debate_core/tests/domain/test_citation.py`
* `packages/debate_core/tests/domain/test_debate_files.py`
* `packages/debate_core/tests/domain/test_discovery.py`
* `packages/debate_core/tests/domain/test_enums.py`
* `packages/debate_core/tests/domain/test_evidence_search_passage_query.py`
* `packages/debate_core/tests/domain/test_evidence_search_query.py`
* `packages/debate_core/tests/domain/test_file_provenance.py`
* `packages/debate_core/tests/domain/test_file_recipe.py`
* `packages/debate_core/tests/domain/test_landscape_classification.py`
* `packages/debate_core/tests/domain/test_landscape_late_disclosure_rule.py`
* `packages/debate_core/tests/domain/test_landscape_pages.py`
* `packages/debate_core/tests/domain/test_landscape_release.py`
* `packages/debate_core/tests/domain/test_landscape_taxonomy.py`
* `packages/debate_core/tests/domain/test_landscape_tournament_entries.py`
* `packages/debate_core/tests/domain/test_model_contracts.py`
* `packages/debate_core/tests/domain/test_prompt_spec.py`
* `packages/debate_core/tests/domain/test_roundtrip.py`
* `packages/debate_core/tests/domain/test_schemas.py`
* `packages/debate_core/tests/domain/test_search.py`
* `packages/debate_core/tests/domain/test_search_card_html.py`
* `packages/debate_core/tests/domain/test_search_source_links.py`
* `packages/debate_core/tests/domain/test_season.py`
* `packages/debate_core/tests/evidence/file_checks/test_identity.py`
* `packages/debate_core/tests/evidence/file_checks/test_placeholders.py`
* `packages/debate_core/tests/evidence/file_checks/test_report.py`
* `packages/debate_core/tests/evidence/file_checks/test_structure.py`
* `packages/debate_core/tests/evidence/test_card_mapping_properties.py`
* `packages/debate_core/tests/evidence/test_cluster_diagnosis.py`
* `packages/debate_core/tests/evidence/test_cut_index_held_compactly.py`
* `packages/debate_core/tests/evidence/test_edit_policy.py`
* `packages/debate_core/tests/evidence/test_extraction_properties.py`
* `packages/debate_core/tests/evidence/test_extractor.py`
* `packages/debate_core/tests/evidence/test_fingerprints.py`
* `packages/debate_core/tests/evidence/test_format_profile.py`
* `packages/debate_core/tests/evidence/test_hashing.py`
* `packages/debate_core/tests/evidence/test_manifest.py`
* `packages/debate_core/tests/evidence/test_markup.py`
* `packages/debate_core/tests/evidence/test_minhash_and_word_numbers_as_before.py`
* `packages/debate_core/tests/evidence/test_near_duplicates.py`
* `packages/debate_core/tests/evidence/test_normalization.py`
* `packages/debate_core/tests/evidence/test_normalization_props.py`
* `packages/debate_core/tests/evidence/test_numbered_snapshot.py`
* `packages/debate_core/tests/evidence/test_pair_shapes.py`
* `packages/debate_core/tests/evidence/test_recall_shapes.py`
* `packages/debate_core/tests/evidence/test_run_segmentation.py`
* `packages/debate_core/tests/evidence/test_short_card_recall.py`
* `packages/debate_core/tests/evidence/test_snapshot_text.py`
* `packages/debate_core/tests/evidence/test_style_classifier.py`
* `packages/debate_core/tests/evidence/test_style_classifier_cite_shapes.py`
* `packages/debate_core/tests/evidence/test_style_profile.py`
* `packages/debate_core/tests/evidence/test_underline_share.py`
* `packages/debate_core/tests/evidence/test_verifier_adversarial.py`
* `packages/debate_core/tests/evidence/test_verifier_omissions.py`
* `packages/debate_core/tests/integration/test_snapshot_local.py`
* `packages/debate_core/tests/integrations/bedrock/test_aws_extra.py`
* `packages/debate_core/tests/integrations/bedrock/test_prompt_registry_wiring.py`
* `packages/debate_core/tests/integrations/bedrock/test_router.py`
* `packages/debate_core/tests/integrations/claude_platform/test_claude_settings.py`
* `packages/debate_core/tests/integrations/claude_platform/test_contract.py`
* `packages/debate_core/tests/integrations/claude_platform/test_first_call.py`
* `packages/debate_core/tests/integrations/claude_platform/test_reachability.py`
* `packages/debate_core/tests/integrations/claude_platform/test_router.py`
* `packages/debate_core/tests/integrations/cognito/test_cognito_adapters.py`
* `packages/debate_core/tests/integrations/discovery/test_crossref.py`
* `packages/debate_core/tests/integrations/discovery/test_crs_reports.py`
* `packages/debate_core/tests/integrations/discovery/test_fake_provider.py`
* `packages/debate_core/tests/integrations/discovery/test_feed_cache.py`
* `packages/debate_core/tests/integrations/discovery/test_feed_check.py`
* `packages/debate_core/tests/integrations/discovery/test_feed_config.py`
* `packages/debate_core/tests/integrations/discovery/test_feed_failing_since.py`
* `packages/debate_core/tests/integrations/discovery/test_feed_parsing.py`
* `packages/debate_core/tests/integrations/discovery/test_feed_seed.py`
* `packages/debate_core/tests/integrations/discovery/test_feeds.py`
* `packages/debate_core/tests/integrations/discovery/test_government.py`
* `packages/debate_core/tests/integrations/discovery/test_http_failures.py`
* `packages/debate_core/tests/integrations/discovery/test_openalex.py`
* `packages/debate_core/tests/integrations/discovery/test_pace.py`
* `packages/debate_core/tests/integrations/discovery/test_redaction.py`
* `packages/debate_core/tests/integrations/discovery/test_registry.py`
* `packages/debate_core/tests/integrations/discovery/test_resilience.py`
* `packages/debate_core/tests/integrations/discovery/test_semantic_scholar.py`
* `packages/debate_core/tests/integrations/docx_file_writer/test_base_template.py`
* `packages/debate_core/tests/integrations/docx_file_writer/test_built_files_without_the_line.py`
* `packages/debate_core/tests/integrations/docx_file_writer/test_draft_header.py`
* `packages/debate_core/tests/integrations/docx_file_writer/test_example_files.py`
* `packages/debate_core/tests/integrations/docx_file_writer/test_run_copier.py`
* `packages/debate_core/tests/integrations/docx_file_writer/test_writer.py`
* `packages/debate_core/tests/integrations/docx_parser/test_first_corpus_parse_findings.py`
* `packages/debate_core/tests/integrations/docx_parser/test_inherited_run_properties.py`
* `packages/debate_core/tests/integrations/docx_parser/test_package.py`
* `packages/debate_core/tests/integrations/docx_parser/test_parser.py`
* `packages/debate_core/tests/integrations/docx_parser/test_runs.py`
* `packages/debate_core/tests/integrations/docx_parser/test_structural_fixtures.py`
* `packages/debate_core/tests/integrations/docx_parser/test_white_highlight.py`
* `packages/debate_core/tests/integrations/docx_parser/test_zip_guard_and_exporter_quirks.py`
* `packages/debate_core/tests/integrations/landscape/test_analytic_text_files.py`
* `packages/debate_core/tests/integrations/landscape/test_analytic_text_store.py`
* `packages/debate_core/tests/integrations/landscape/test_classification_store.py`
* `packages/debate_core/tests/integrations/landscape/test_kritikal_aff_files.py`
* `packages/debate_core/tests/integrations/landscape/test_override_files.py`
* `packages/debate_core/tests/integrations/landscape/test_plan_text_files.py`
* `packages/debate_core/tests/integrations/landscape/test_plan_text_store.py`
* `packages/debate_core/tests/integrations/landscape/test_topic_config_plan_mechanism_files.py`
* `packages/debate_core/tests/integrations/landscape/test_yaml_taxonomy_repository.py`
* `packages/debate_core/tests/integrations/local/test_archive_reader.py`
* `packages/debate_core/tests/integrations/local/test_fs_blob_store.py`
* `packages/debate_core/tests/integrations/local/test_fs_object_store.py`
* `packages/debate_core/tests/integrations/local/test_refused_directories.py`
* `packages/debate_core/tests/integrations/local/test_refused_parsed_store.py`
* `packages/debate_core/tests/integrations/local/test_search_index_reader_sqlite_features.py`
* `packages/debate_core/tests/integrations/local/test_search_index_sqlite_features.py`
* `packages/debate_core/tests/integrations/local/test_sqlite_caselist_repository.py`
* `packages/debate_core/tests/integrations/local/test_sqlite_db.py`
* `packages/debate_core/tests/integrations/local/test_sqlite_repos.py`
* `packages/debate_core/tests/integrations/opencaselist/test_camp_names_in_openev_files.py`
* `packages/debate_core/tests/integrations/opencaselist/test_client.py`
* `packages/debate_core/tests/integrations/opencaselist/test_keychain_errors_named.py`
* `packages/debate_core/tests/integrations/opencaselist/test_models.py`
* `packages/debate_core/tests/integrations/opencaselist/test_redaction.py`
* `packages/debate_core/tests/integrations/opencaselist/test_token_store.py`
* `packages/debate_core/tests/integrations/opencaselist/test_token_store_contract.py`
* `packages/debate_core/tests/integrations/s3/test_s3_client_endpoints.py`
* `packages/debate_core/tests/integrations/s3/test_s3_error_mapping.py`
* `packages/debate_core/tests/integrations/s3/test_s3_evidence_object_store.py`
* `packages/debate_core/tests/integrations/s3/test_s3_login_hint_for_a_bucket_mode_cloud_run.py`
* `packages/debate_core/tests/integrations/s3/test_s3_missing_profile.py`
* `packages/debate_core/tests/integrations/s3/test_s3_multipart_upload.py`
* `packages/debate_core/tests/integrations/s3/test_s3_search_index_source.py`
* `packages/debate_core/tests/integrations/s3/test_s3_snapshot_store.py`
* `packages/debate_core/tests/integrations/secrets_manager/test_managed_secret.py`
* `packages/debate_core/tests/integrations/sns/test_alerts_name_no_school.py`
* `packages/debate_core/tests/integrations/test_crossref_doi.py`
* `packages/debate_core/tests/integrations/test_html_extractor.py`
* `packages/debate_core/tests/integrations/test_http_fetcher.py`
* `packages/debate_core/tests/integrations/test_local_parsed_store.py`
* `packages/debate_core/tests/integrations/test_parsed_store_schema_versions.py`
* `packages/debate_core/tests/integrations/test_pdf_extractor.py`
* `packages/debate_core/tests/integrations/test_retry_after.py`
* `packages/debate_core/tests/retrieval/test_access.py`
* `packages/debate_core/tests/retrieval/test_canonical_url.py`
* `packages/debate_core/tests/retrieval/test_canonical_url_properties.py`
* `packages/debate_core/tests/retrieval/test_citation_harvest.py`
* `packages/debate_core/tests/retrieval/test_content_sniffing.py`
* `packages/debate_core/tests/retrieval/test_extraction.py`
* `packages/debate_core/tests/retrieval/test_fetch_types.py`
* `packages/debate_core/tests/retrieval/test_identifiers.py`
* `packages/debate_core/tests/retrieval/test_json_ld.py`
* `packages/debate_core/tests/retrieval/test_pdf_layout.py`
* `packages/debate_core/tests/retrieval/test_public_suffix.py`
* `packages/debate_core/tests/test_smoke.py`
* `packages/debate_core/tests/test_tzdata_dependency.py`
* `packages/debate_core/tests/testing/test_builders.py`
* `packages/debate_core/tests/testing/test_virtual_time.py`
* `packages/debate_workers/tests/test_smoke.py`
* `tests/cli/test_fetch_cli.py`
* `tests/cli/test_verify_cli.py`
* `tests/config/test_landscape_released_ids.py`
* `tests/config/test_landscape_taxonomies.py`
* `tests/config/test_landscape_topic_map.py`
* `tests/evals/card_spans/test_card_types.py`
* `tests/evals/card_spans/test_paired_comparison.py`
* `tests/evals/card_spans/test_span_metrics.py`
* `tests/evals/card_spans/test_split.py`
* `tests/evals/parser/test_sampling.py`
* `tests/fixtures/caselist/test_build_synthetic_archives.py`
* `tests/fixtures/test_cassette_hygiene.py`
* `tests/fixtures/test_team_samples_scrubbed.py`
* `tests/infrastructure/test_cost_allocation_tags_are_the_only_ones_managed.py`
* `tests/infrastructure/test_cost_allocation_tags_plan_check.py`
* `tests/infrastructure/test_model_spend_budget_grants_nothing.py`
* `tests/scripts/test_assign_landscape_affs.py`
* `tests/scripts/test_back_merge_workflow.py`
* `tests/scripts/test_check_promotion_source.py`
* `tests/scripts/test_classify_landscape_positions.py`
* `tests/scripts/test_compare_card_clusters.py`
* `tests/scripts/test_compare_docx_roundtrip.py`
* `tests/scripts/test_count_block_inheritance.py`
* `tests/scripts/test_count_heading_placements.py`
* `tests/scripts/test_count_late_disclosures.py`
* `tests/scripts/test_count_matching_recall.py`
* `tests/scripts/test_dev_prerelease_workflow.py`
* `tests/scripts/test_diff_cite_lines_by_their_place.py`
* `tests/scripts/test_export_recipe_schema.py`
* `tests/scripts/test_holdout_sample_script.py`
* `tests/scripts/test_landscape_dry_run_by_section.py`
* `tests/scripts/test_landscape_table_tag_words.py`
* `tests/scripts/test_measure_rebuild_scaling.py`
* `tests/scripts/test_parser_corpus_health.py`
* `tests/scripts/test_promotion_guard_workflow.py`
* `tests/scripts/test_read_landscape_texts.py`
* `tests/scripts/test_record_coach_sample_labels_digest.py`
* `tests/scripts/test_relabel_coach_sample_labels_guard.py`
* `tests/scripts/test_release_landscape_taxonomy.py`
* `tests/scripts/test_release_version.py`
* `tests/scripts/test_rerun_promotion_guards.py`
* `tests/scripts/test_sample_matching_recall.py`
* `tests/scripts/test_scrub_docx_fixture.py`
* `tests/scripts/test_seed_landscape_taxonomy.py`
* `tests/scripts/test_site_deploy.py`
* `tests/scripts/test_site_smoke.py`
* `tests/scripts/test_tub_deploy.py`
* `tests/scripts/test_tub_dev_journey_seed.py`
* `tests/scripts/test_workflow_runners.py`
* `tests/smoke/cloud/test_evidence_search_pilot_dev.py`
* `tests/smoke/test_caselist_auth.py`
* `tests/smoke/test_caselist_backfile.py`
* `tests/smoke/test_caselist_camp_identity_smoke.py`
* `tests/smoke/test_caselist_cards.py`
* `tests/smoke/test_caselist_import_smoke.py`
* `tests/smoke/test_caselist_move_run_home.py`
* `tests/smoke/test_caselist_parse.py`
* `tests/smoke/test_caselist_parses_owed.py`
* `tests/smoke/test_caselist_publish_smoke.py`
* `tests/smoke/test_caselist_pull.py`
* `tests/smoke/test_caselist_pull_in_process.py`
* `tests/smoke/test_caselist_remove_smoke.py`
* `tests/smoke/test_caselist_restore_run_state.py`
* `tests/smoke/test_caselist_retire.py`
* `tests/smoke/test_caselist_runs.py`
* `tests/smoke/test_fetch_smoke.py`
* `tests/smoke/test_landscape_smoke.py`
* `tests/smoke/test_live_canary.py`
* `tests/smoke/test_live_checks_reach_the_network.py`
* `tests/smoke/test_network_guard.py`
* `tests/smoke/test_site.py`
* `tests/smoke/test_stand_ins.py`
* `tests/smoke/test_store_cli.py`
* `tests/smoke/test_tub_index_smoke.py`
* `tests/smoke/test_usage_smoke.py`

</details>

<details><summary>45 files no longer chosen for `ce41193` and `dac524a`, not the third</summary>

* `packages/debate_cli/tests/commands/test_files.py`
* `packages/debate_core/tests/evidence/test_card_boundaries.py`
* `packages/debate_core/tests/evidence/test_in_round_markers.py`
* `packages/debate_core/tests/evidence/test_line_above_a_cite.py`
* `packages/debate_core/tests/integrations/docx_parser/test_cite_detection.py`
* `packages/debate_core/tests/integrations/docx_parser/test_cite_lines_by_their_place.py`
* `packages/debate_core/tests/integrations/docx_parser/test_in_round_marker_cites.py`
* `packages/debate_core/tests/integrations/docx_parser/test_lines_between_body_paragraphs.py`
* `packages/debate_core/tests/integrations/docx_parser/test_remaining_cite_shapes.py`
* `packages/debate_core/tests/integrations/docx_parser/test_tag_above_a_cite.py`
* `tests/evals/card_spans/test_card_diagnostics.py`
* `tests/evals/parser/test_blind_labeling.py`
* `tests/evals/parser/test_cite_shapes.py`
* `tests/evals/parser/test_digests.py`
* `tests/evals/parser/test_docx_render.py`
* `tests/evals/parser/test_labeller.py`
* `tests/evals/parser/test_labels_schema.py`
* `tests/evals/parser/test_metrics.py`
* `tests/evals/parser/test_missed_units.py`
* `tests/evals/parser/test_parser_eval.py`
* `tests/evals/parser/test_prelabel.py`
* `tests/evals/parser/test_prelabel_regeneration.py`
* `tests/evals/parser/test_select_eval_files.py`
* `tests/golden/test_case_numbers.py`
* `tests/golden/test_corpus_structure.py`
* `tests/golden/test_docx_goldens.py`
* `tests/golden/test_docx_structure.py`
* `tests/golden/test_fixture_scrubbed.py`
* `tests/golden/test_golden_snapshots.py`
* `tests/golden/test_import_golden_card.py`
* `tests/golden/test_label_golden_card.py`
* `tests/scripts/test_analyze_team_formatting.py`
* `tests/scripts/test_count_bold_in_part_tags.py`
* `tests/scripts/test_count_card_boundaries.py`
* `tests/scripts/test_count_in_round_markers.py`
* `tests/scripts/test_count_tag_above_bracketed_cite.py`
* `tests/scripts/test_count_tags_by_rule.py`
* `tests/scripts/test_diff_lines_between_body_paragraphs.py`
* `tests/scripts/test_diff_tag_above_a_cite.py`
* `tests/scripts/test_run_parser_eval_report.py`
* `tests/scripts/test_sample_bold_in_part_tags.py`
* `tests/scripts/test_sample_card_boundaries.py`
* `tests/scripts/test_sample_cite_shapes.py`
* `tests/smoke/test_files_cli.py`
* `tests/smoke/test_files_publish.py`

</details>

<details><summary>30 files no longer chosen for `3567ba5` only</summary>

* `packages/debate_cli/tests/test_landscape_command.py`
* `packages/debate_core/tests/application/test_block_classification_stage.py`
* `packages/debate_core/tests/application/test_budget.py`
* `packages/debate_core/tests/application/test_cite_choice.py`
* `packages/debate_core/tests/application/test_cite_choice_in_a_cite.py`
* `packages/debate_core/tests/application/test_coach_sample_stance.py`
* `packages/debate_core/tests/application/test_holdout_sample_reading.py`
* `packages/debate_core/tests/application/test_landscape_evaluation_breakdown.py`
* `packages/debate_core/tests/application/test_landscape_evaluation_pipeline.py`
* `packages/debate_core/tests/application/test_landscape_model_stage.py`
* `packages/debate_core/tests/application/test_position_classification.py`
* `packages/debate_core/tests/arguments/landscape/test_prompt_without_the_generic_confidence_sentence.py`
* `packages/debate_core/tests/arguments/landscape/test_repair_cassette_scan.py`
* `packages/debate_core/tests/evidence/test_markup_contract_for_sonnet_5_5.py`
* `packages/debate_core/tests/integrations/claude_platform/test_factories.py`
* `packages/debate_core/tests/integrations/models/test_cassette_caselists.py`
* `packages/debate_core/tests/integrations/models/test_factory.py`
* `packages/debate_core/tests/integrations/models/test_factory_dispatch.py`
* `packages/debate_core/tests/integrations/models/test_fixture_key.py`
* `packages/debate_core/tests/integrations/models/test_prod_routes_hold.py`
* `packages/debate_core/tests/integrations/models/test_prompt_lock.py`
* `packages/debate_core/tests/integrations/models/test_prompt_registry.py`
* `packages/debate_core/tests/integrations/models/test_prompt_route_findings.py`
* `packages/debate_core/tests/integrations/models/test_prompt_routes.py`
* `packages/debate_core/tests/integrations/models/test_usage.py`
* `tests/fixtures/caselist/test_synthetic_archive.py`
* `tests/scripts/test_lock_prompts.py`
* `tests/scripts/test_stamp_build.py`
* `tests/scripts/test_wheel_contents.py`
* `tests/smoke/test_landscape_evaluate_smoke.py`

</details>

<details><summary>16 files no longer chosen for `ce41193` only</summary>

* `packages/debate_api/tests/test_card_half_refusal.py`
* `packages/debate_api/tests/test_cut_job_routes.py`
* `packages/debate_cli/tests/test_article_fetcher_wiring.py`
* `packages/debate_core/tests/application/test_cut_job_limits.py`
* `packages/debate_core/tests/application/test_cut_job_record.py`
* `packages/debate_core/tests/application/test_cut_job_service.py`
* `packages/debate_core/tests/application/test_search_index_holder_card_half.py`
* `packages/debate_core/tests/domain/test_refused_link_hosts.py`
* `packages/debate_core/tests/domain/test_search_index_object_format.py`
* `packages/debate_core/tests/evidence/test_clusters_are_pinned_to_the_fingerprint_version.py`
* `packages/debate_core/tests/evidence/test_placed_components.py`
* `packages/debate_core/tests/integrations/cut_jobs/test_cut_job_adapters.py`
* `packages/debate_core/tests/integrations/local/test_search_index_format_five.py`
* `packages/debate_core/tests/integrations/local/test_search_index_object.py`
* `packages/debate_core/tests/integrations/test_public_addresses.py`
* `tests/scripts/test_search_index_format_five_proof.py`

</details>

<details><summary>14 files no longer chosen for `3567ba5` and `ce41193`, not the third</summary>

* `packages/debate_core/tests/application/test_card_select_typed_version_setting.py`
* `packages/debate_core/tests/application/test_card_type_choice.py`
* `packages/debate_core/tests/application/test_cite_choose_version_setting.py`
* `packages/debate_core/tests/application/test_page_metadata_in_a_cite.py`
* `packages/debate_core/tests/application/test_skipped_queries.py`
* `packages/debate_core/tests/integrations/test_page_metadata_readers.py`
* `packages/debate_core/tests/retrieval/test_cite_regions.py`
* `packages/debate_core/tests/retrieval/test_month_dates_and_split_authors.py`
* `tests/evals/cites/test_cite_comparison.py`
* `tests/evals/cites/test_cite_gold.py`
* `tests/evals/cites/test_cite_metrics.py`
* `tests/evals/cites/test_cite_report.py`
* `tests/evals/cites/test_cite_runner.py`
* `tests/scripts/test_first_search_wait.py`

</details>

**Time to choose**, in seconds, for nine changes, one process per version and nothing shared:

| Change | Before | After |
|---|---|---|
| `10f3f33` | 34.3 | 12.9 |
| `3153ed0` | 60.6 | 13.3 |
| `575b7c9` | 61.8 | 13.1 |
| `60907e4` | 63.4 | 15.0 |
| `7ebdfe5` | 38.0 | 14.5 |
| `ce41193` | 67.1 | 11.6 |
| `d1424f5` | 40.5 | 10.2 |
| `edc11ca` | 62.3 | 13.4 |
| `f232b00` | 34.4 | 13.4 |

The Mac was busy, at load averages from 12 to 23, and each pair ran one straight after the other. On a
calmer Mac `60907e4` took 27.7 s before and 10.6 s after. The time hardly depends on the change, because
the same graph is built for each. The other 36 were compared for files only, by a scratch harness that
kept parsed files between commits. The one code change since the replay is the line `--run` prints for
`settings.py`, which chooses nothing. The nine uncached pairs chose the same files as that harness.

## Files changed

* `scripts/affected_tests.py`: the prose rule, the two `--run` exceptions, `worksteal`, one walk per file.
* `scripts/one_run_at_a_time.py`: new; the lock and the wait.
* `scripts/hard_stop.py`: a clock that a waiting command can stop and restart.
* `scripts/task_helper.py`, `CLAUDE.md`, `docs/process/`: the new rule.
* `tests/scripts/test_affected_tests.py`, `tests/scripts/test_hard_stop.py`: one test per behaviour.

## Deviations from the spec

ac3's words were amended by the PM's ruling of 2026-12-23: what `settings.py` imports is narrowed in `--run` as
`settings.py` is, and `--run` prints how many files that left to CI.

## Decisions and assumptions

* **The `settings.py` exception covers what `settings.py` imports too** (accepted by the PM, 2026-12-23).
  `--run` drops the root conftest's edge to `settings.py`. A change that also reaches every test another way,
  such as `d6ed0d0`'s to `domain/enums.py`, is not narrowed.
* **The lock lives in the repository's common git directory**, which every worktree shares whatever `HOME` or
  `TMPDIR` a session has. A separate clone has its own lock.
* **The lock is taken before choosing**, so a run chooses from the files as they are when its turn comes.
* **A run that waited gets 600 seconds from the moment it starts.** hard_stop.py gives the command a file to
  say "waiting" and "running" in; a command that says nothing is bounded as before.
* **If only the script is killed, and not its process group,** its pytest runs on while the lock is free.
  hard_stop.py always stops the whole group.
* **A sentence is read narrowly.** Only a package module's string that names another package module counts, and
  only when the words before the name read as a sentence. A bare module name, `python -m ...` and an
  import statement in a string are still dependencies. The packages hold 13 such mentions today.

## Operator follow-ups

None.

## Follow-up work

* `v1-e41-t33` is absorbed here (both passes use `worksteal`), so the PM can close it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Reviewed from the report. All six criteria pass, ac3 as reworded. The task closes complete.

* **CI's coverage holds.** 42 of 45 replayed changes choose the same files, and none gains one. The 724 files the other three no longer choose share one checked reason, two help texts read as an import. dev's push run still runs everything.
* **ac5 is met by the pair as measured:** 423 s before and 238 s after, on a busy Mac. No speedup is claimed from it, which is right.
* **Accepted:** the lock in the repository's common git directory; the clock file between a waiting run and hard_stop.py; the narrow reading of a sentence; `--run`'s exception for what settings.py imports, which it prints.
* **Known limit:** a script killed without its process group leaves its pytest running with the lock free. hard_stop.py stops the whole group, so sessions run it that way.
* **CI must be green before the merge.** It runs the 11 files left to it.
* `v1-e41-t33` was already cancelled in batch 2026-12-23a. `v1-e41-t40` can start once this merges.
