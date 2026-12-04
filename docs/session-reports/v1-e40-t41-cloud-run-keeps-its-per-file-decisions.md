# Session report: v1-e40-t41-cloud-run-keeps-its-per-file-decisions

| | |
|---|---|
| Task | `v1-e40-t41-cloud-run-keeps-its-per-file-decisions` — A cloud run's decision about each listed file is kept past the log's 90 days |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t41-cloud-run-keeps-its-per-file-decisions.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t41-cloud-run-keeps-its-per-file-decisions.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t41-cloud-run-keeps-its-per-file-decisions` |
| Session status | COMPLETE |

## Summary

A bucket-mode (cloud) run now keeps what it decided about each listed archive and OpenEv camp file
in its run details, under a new `decisions` key. The details go to the bucket beside the run's record
(`reports/sync-run-details/<year>/<run id>.json`) and into the details state file
(`reports/sync/state/caselist-sync-run-details.jsonl`), and nothing expires either one. What is saved:
counts per decision, archives by caselist slug, kind and date, and OpenEv files by their numeric ids
(with the id each revision replaces). Listed names, paths, file names, titles, camps, inbox names and
notes are never saved. `caselist runs --remote` prints one line per run with the counts, or says the
decisions were not recorded for that run. `--json` gives the ids under `details.decisions` and a
per-run `decisions_recorded`. The change is additive: the details' `schema_version` stays 1, and older
details read cleanly. On a full season's listing it adds about 5.5 KB to the state file's line and
about 13 KB to the bucket object. The PM should look first at the three amended pins (Deviations 1)
and at why no opaque-id ruling was needed (Decisions 1). Nothing ships until the next dev image deploy
after the merge.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `cloud-run-keeps-its-per-file-decisions` (Decisions kept) | Done | Red tests committed first (`a6a8e36`), then the model, the monitor change and the rendering (`32d131f`), the runbook and a bytes bound (`84e8056`), typing (`b044161`) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — a cloud run saves its per-file decisions with its state, and `caselist runs --remote` reads them back, by tests on a fake bucket shown failing first, with the bytes per run stated | PASS | **Red first**, on `a6a8e36` before any code: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_run_state_keeps_per_file_decisions.py -n 0 -q --tb=line` → `5 failed, 2 passed` (each `KeyError: 'decisions'` or `'SyncRunDetails' object has no attribute 'decisions'`; the two passing were the local-mode and the listing-premise tests). `… pytest packages/debate_cli/tests/bucket_mode/test_caselist_runs_remote_reads_per_file_decisions.py -n 0` → `4 failed, 1 passed` (`KeyError: 'decisions'` / `'decisions_recorded'`; the no-planted-words test passed, since nothing was saved yet). **Green**: both files `14 passed` (core 8, CLI 6, after the bytes and runbook tests were added). The bucket is moto's in both. **Bytes**: stated below, measured and pinned by `test_a_full_seasons_decisions_add_a_few_kilobytes_to_the_runs_details` (5,000 < added < 6,000) |
| Node: Decisions kept tests pass — `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "run_state or runs"` | PASS | Run as `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests packages/debate_cli/tests -k "run_state or runs"` → `463 passed in 70.09s` (463 of 18,398 collected) |

### The tests

`packages/debate_core/tests/application/test_run_state_keeps_per_file_decisions.py`, using the run
monitor over moto, with summaries built by hand and every expected value written out from them:

* a cloud run saves its decisions in the details object in the bucket and in the state file's line;
* `read_remote_runs` (what `caselist runs --remote` reads with) gives them back;
* a cloud run that listed nothing records empty decisions, which is not the same as none recorded;
* a local-mode run's details carry no `decisions` key, so they are byte for byte what they were;
* an older cloud run's details, written out by hand as the image before this task dumps them, read
  cleanly with `decisions` `None` and every other key intact;
* **nothing saved is path- or name-shaped**: every string under `decisions` must match a closed word
  (`^[a-z_]+$` or `^[A-Z]+$`), a caselist slug or an ISO date, with no `/`, `\`, space or `.`. None of
  the planted words appears anywhere under `reports/` in the bucket or in the state file. The planted
  words are an invented school, debater, team code and camp, the `/openev/` path, `.docx`, `.zip` and
  the title. They sit in every OpenEv path, file name, title and camp, and in an unrecognised archive
  name. A premise test shows the listing the run was given carries every one of them;
* a full season's decisions add between 5,000 and 6,000 bytes to the details line.

`packages/debate_cli/tests/bucket_mode/test_caselist_runs_remote_reads_per_file_decisions.py`, through
the real application over `conftest.py`'s world (moto, the fictional site, the real pipeline). Two
weeks are pulled in local mode and the bucket is seeded, then the third week is pulled in bucket mode:

* `caselist runs --remote --json` gives the cloud run's decisions whole, hand-written from the world
  (`testcl26` 2026-09-01 and 09-08 `already_imported`, 09-15 `download`; camp file `512` `POLICY`
  `already_imported`), and the table's line `Run <id>: per-file decisions: archives 2
  already_imported, 1 download; OpenEv files 1 already_imported.`;
* the decisions are in the details object and in the details state file in the bucket;
* nothing under `reports/sync` names the camp file's camp, path, file name or inbox name;
* the Mac's local-mode run, and a hand-written older cloud run, read cleanly with
  `decisions_recorded: false` and `Run <id>: per-file decisions were not recorded for this run.`;
* the runbook quotes both lines as the command prints them.

### Planted breaks

Each was planted, run against the file named, and restored with `git checkout HEAD --`:

| Break | File | Result |
|---|---|---|
| The archive's listed name saved in place of its caselist (slug pattern dropped) | core | 4 failed, among them `test_nothing_saved_with_the_decisions_is_path_shaped_or_name_shaped` |
| Decisions written in local mode too | core | 1 failed: `test_a_local_mode_run_writes_its_details_as_before` |
| One group per camp file instead of one per year, event and decision | core | 3 failed, among them the bytes bound |
| `decisions` required (no default) | core | 7 failed, but every construction crashes, so it is **not counted** as a catch of the older-run test |
| Any run with details counted as `decisions_recorded` | CLI | 2 failed: both "not recorded" tests |
| A run without decisions given no line | CLI | 2 failed: both "not recorded" tests |

### Bytes per run

Measured with `/private/tmp/claude-501/s/737089197014/scratchpad/measure_decision_bytes.py`, a scratch
script that builds the summaries below and compares the details with and without `decisions`. The
state file's line is compact JSON; the bucket object is written with `indent=2`, as every details
object has been, so each id there is a line of its own.

| Listing | Added to the state file's line | Added to the bucket object |
|---|---|---|
| The 2026-09-26 listing size: 36 archives (three caselists, 11 weeklies and one complete archive each), 498 OpenEv files at `no_event_configured`, five-digit ids | 4,388 bytes | 10,975 bytes |
| A full season: 123 archives (40 weeklies and one complete archive each), the same 498 files | 5,520 bytes | 13,064 bytes |
| A full season with six-digit OpenEv ids | 6,018 bytes | 13,562 bytes |

The 498 is what the 2026-09-24 run summaries list for 2026 (`docs/runbooks/caselist-backfill.md`).
The five-digit ids are an assumption, since no real OpenEv id is in the repository: each digit more
adds about 500 bytes. For comparison, the same full-season summary's `selections` and
`openev_selections`, which the run's log line already carries, are 88,639 bytes as `json.dumps`
writes them. The log line also gains the decisions (compact), since `caselist pull --json` prints the
run's details. A year of weekly runs adds about 290 KB to the details state file, which every cloud
run restores and saves.

### Closing checks

| Check | Result |
|---|---|
| `.venv/bin/ruff format --check .` | `2244 files already formatted` |
| `.venv/bin/ruff check .` | `All checks passed!` |
| `.venv/bin/pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `.venv/bin/lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `.venv/bin/python scripts/check_thin_handlers.py` | `OK: 76 CLI command and API route handlers within 25 statements` |
| `.venv/bin/python scripts/check_command_blocks.py` | `OK: no # comments in 760 shell code blocks in 269 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 697 files, 41 epics, 634 tasks, 22 releases` |
| `uv run scripts/affected_tests.py` | **384 test files**: `sync_runs.py` is a hub module. That is well past two minutes, so per agreement 10 it is left to the pull request's `ci` check and was not run with `--run`. In its place: |
| The always-run list (`tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`), `-n 8 -m "not slow and not live"` | `380 passed in 33.56s` |
| The acceptance selection (above) | `463 passed in 70.09s` |
| Run-record, no-path and bucket-mode pull files the `-k` misses: `test_pull_run_record_is_read_by_every_build.py`, `test_pull_names_no_path_on_this_machine.py`, `test_caselist_sync_memory_figures.py`, the two bucket-mode hints files, `test_caselist_sync_names_the_cloud_cure_in_bucket_mode.py`, `test_pull_after_the_run_home_moved_is_skipped.py`, `test_caselist_sync_names_publish_only_per_caselist.py`, CLI `test_caselist_pull_names_no_path.py`, `test_pull_stage_lines.py`, `test_bucket_mode_restore.py`, `test_landscape_stage_in_the_pull.py` | `166 passed in 30.88s` |
| `commands/test_caselist_runs.py` and the bucket-mode `backfile_parser_versions`, `parse_owed` and `lock` files | `91 passed in 57.18s` |
| `tests/architecture/test_single_interpreter_source.py` (the runbook gained figures) | `55 passed` |

None of the changed files holds a slow test.

## Files changed

* `packages/debate_core/src/debate_core/application/sync_runs.py`: `ArchiveDecisions`,
  `OpenEvDecisions`, `RunDecisions` and `decisions_for_summary`. `SyncRunDetails.decisions` is
  written only when set, and the run monitor sets it in bucket mode.
* `packages/debate_cli/src/debate_cli/commands/caselist_runs.py`: one line per run below the table
  with `--remote`, `decisions_recorded` in `--json`, and a docstring section.
* `docs/runbooks/caselist-cloud-run.md`: a new section, "What a run decided about each listed file
  (`v1-e40-t41`)". It covers what is kept, its cost, and how to read it with `runs --remote`.
* New tests: the two files above.
* Amended pins: `test_caselist_sync_bucket_mode_hints_point_at_the_cloud.py`,
  `test_caselist_sync_bucket_mode_publish_hints_point_at_the_cloud.py` and
  `test_caselist_sync_names_the_cloud_cure_in_bucket_mode.py` (Deviations 1).
* The task spec's phase.

## Deviations from the spec

1. **Three pins now admit `decisions` as the one new details key.** They held a bucket-mode run's
   details to the keys an earlier build's stored schema defines (`details_schema_of_the_macs_installed_build.json`,
   `details_schema_before_parsed_stores_owed.json`). The `jsonschema.validate` against those schemas
   still passes unchanged, which is what shows that those builds read the line. Only the stricter
   subset assertion failed. Each pin now says the difference is exactly `{"decisions"}` (with
   `parsed_stores_owed` where it was already allowed). Each also asserts that the stored schema does
   not forbid additional properties. I did not follow `v1-e40-t31`'s route of nesting the new figures
   in an open entry. Decisions belong to no single stage's timing, and a top-level key written only
   when set is how `skipped` (`v1-e40-t29`) and `landscape` (`v1-e40-t19`) were added. If the PM wants
   the pins left untouched, the key can move under `bucket_run` instead; that is a small change.
2. **No smoke check.** Working agreement 5 asks for one for a changed user-facing surface. `tests/smoke`
   is outside this task's `constraints.packages`, and the smoke world's pull runs in local mode, which
   records no decisions. A follow-up is listed below.

## Decisions and assumptions

1. **No ruling on opaque ids was needed, so none was asked for.** I checked each id before writing
   code:
   * An OpenEv file is saved by its `openev_id`, OpenEv's integer `AUTO_INCREMENT` key. It names no
     school, team, debater or path, and the run summary has carried it under data-use policy rule 4
     since `v1-e34-t12`.
   * An archive is saved by its caselist slug (`^[a-z]+[0-9]{2}$`, an event and a year, such as
     `hsld26`), its kind and its date. Those are the parts of the site's own name for a weekly or
     complete archive. The listed name itself is never saved.
   * A listed name that follows neither archive pattern (`UNRECOGNISED`) could hold anything, so it
     is counted under its caselist as `undated` and never named. No digest is needed.
   * Not saved: the OpenEv file's path, file name, title, camp and inbox name (all carry its title),
     the archive's listed name, the decision's `note`, and the inbox file's SHA-256 label. The
     decision itself carries what the note says.
2. **Bucket mode only.** A local-mode run's summary file stays on the machine that ran it, with every
   decision, and its details stay byte for byte what they were (tested). Only a run with a bucket
   whose state the run keeps loses them with its working copy.
3. **Where they live.** They are a key of the run's details, not a new state file or prefix. The
   details are already the record's companion in the bucket. They are already saved and restored as
   a state file, read by `runs --remote`, and kept with the records: the bucket's lifecycle expires
   only noncurrent versions. The run role already writes there, and the details model was built for
   additive keys ("a later build adds to the details without a second file"). `schema_version` stays
   1, since the key changes no existing key's meaning (the module's rule).
4. **The model enforces the shapes.** Slugs, kinds, events and decisions are pattern-checked, so a
   name or a path cannot be written into these fields. A future decision word that matches
   `^[a-z_]+$` still reads.
5. **Grouped, not one object per file**, so that 498 camp files at `no_event_configured` cost one
   group of ids. Groups, dates and ids are sorted, so the same listing saves the same bytes.
6. **A run that returned a summary but listed nothing** records empty decisions, which is not the
   same as "not recorded". A run that raised before it returned a summary records none.
7. **`runs` shows counts, `--json` shows ids.** The table gets one line per run, and only with
   `--remote`, as the backfile lines are. The ids would make a line hundreds of numbers long.

## Operator follow-ups

Nothing is run before the merge. The image that ships this is the next dev image deploy after the
merge (Tuesday), which is the operator's as usual, by
[caselist-cloud-run.md, "A new image, later"](../runbooks/caselist-cloud-run.md#a-new-image-later).
After the first Wednesday run on that image, this reads its decisions back:

**Operator command** (expected runtime under 1 min, after the first scheduled run on the new image)
Where: your Mac, the installed build
```bash
aws sso login --profile debate-dev-evidence
cd "$HOME" && env DEBATE_ENV=dev debate-research caselist runs --remote --last 2
```
Success looks like the newest run's line below the table reading `Run <id>: per-file decisions:
archives … ; OpenEv files … no_event_configured.` with counts above zero. The run before it, on the
older image, should read `per-file decisions were not recorded for this run.`, with exit status 0.
Paste the two lines back. Do not paste the `--json` output, which carries the ids.

## Follow-up work

1. **A smoke check for `caselist runs --remote`'s decisions line** (`tests/smoke`, outside this
   task's packages). It needs a bucket-mode pull in the smoke world. Today's smoke pull is local mode,
   so it would only show the "not recorded" line. This belongs in E40, or E41 if it is delivery
   tooling.
2. **The details state file grows without bound**, by about 6 KB a run after this change (about
   290 KB a year), and every cloud run restores and saves it. The growth itself is not new: every
   details line has always stayed. If the PM wants it bounded, a rotation of old lines would go with
   the run-record retention in the annual purge.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-04

**Notes:**

Accepted. ac1 passes, and the Goal is `Succeeded`.

* **What is saved is safe, and the model enforces it.** The PM read the new models in `sync_runs.py`:
  * the caselist slug is pattern-checked as `^[a-z]+[0-9]{2}$`;
  * kinds and events as `^[A-Z]+$`;
  * decision words as `^[a-z_]+$`;
  * OpenEv files are named by integer ids only;
  * an archive name that follows neither pattern is counted as `undated` and never named.

  Paths, file names, titles, camps, inbox names, notes and the inbox SHA-256 are never saved. The
  test plants an invented school, debater, team code, camp, path and title throughout the listing,
  and finds none of them under `reports/` in the bucket or in the state file.
* **No opaque-id ruling was needed, and the session was right not to ask.** OpenEv's id is its
  integer key, already in the run summary under data-use policy rule 4 since v1-e34-t12. A caselist
  slug plus kind plus date is the site's own archive naming.
* **Additive and compatible.** `decisions` is written only in bucket mode and only when set, and
  `schema_version` stays 1. A local-mode run's details are byte-for-byte unchanged, and an older
  cloud run's details read with `decisions_recorded: false` (both tested).
* **Deviation 1, the three amended pins: accepted.** The stored schemas' `jsonschema.validate` still
  passes unchanged. Each pin now names `{"decisions"}` as the one new key and asserts that the
  stored schema does not forbid additional properties, so the Mac's installed build reads a new
  image's details. A top-level key written only when set is the precedent of `skipped` (t29) and
  `landscape` (t19).
* **Deviation 2, no smoke check: accepted.** `tests/smoke` is outside the packages, and the smoke
  world's pull is local mode. The PM files the smoke check as a follow-up.
* **The evidence.**
  * Red first: core 5 failed, CLI 4 failed, on missing keys.
  * Green: 14 passed, and the acceptance selection 463.
  * Six planted breaks, five caught. The one that crashes every construction is rightly not counted.
  * Neighbouring runs: 380, 166, 91 and 55 passed.
  * ruff, pyright, the import contracts, thin handlers, command blocks and `validate_specs` are clean.
  * The 384-file affected set runs in the pull request's `ci` (agreement 10).
* **Bytes:** about 5.5 KB a run in the state file and 13 KB in the bucket object, on a full season,
  pinned between 5,000 and 6,000 bytes.
* **Follow-ups.**
  * The smoke check for the decisions line becomes a p3 in the next batch.
  * The details state file's growth (about 290 KB a year) goes on the V1.x list beside the annual
    purge's run-record retention.
* **The operator's read-back** after the first Wednesday run on the new image is recorded when it
  comes back. It is not a criterion. Paste only the two lines, never the `--json` output.

scripts/task pr
