# Session report: v1-e06-t11-export-docx-refuses-a-mismatched-profile

| | |
|---|---|
| Task | `v1-e06-t11-export-docx-refuses-a-mismatched-profile` — Exporting a .docx refuses a card whose format profile is not the one it renders in |
| Spec | [`plan_specs/v1/e06-card-cutting/t11-export-docx-refuses-a-mismatched-profile.yaml`](../../plan_specs/v1/e06-card-cutting/t11-export-docx-refuses-a-mismatched-profile.yaml) |
| Epic / release | `v1-e06-card-cutting` / `v1.3` |
| Branch | `task/v1-e06-t11-export-docx-refuses-a-mismatched-profile` |
| Session status | COMPLETE |

## Summary

`ExportService` now refuses to render a .docx when any card names a format profile other than the one
the document is rendered in. It checks every card first, and the refusal, `FormatProfileMismatch` (an
`ExportRefused`), lists each such card by id with the profile it names, and the rendering profile.
The check runs before any snapshot is read or anything is rendered, so the caller gets no bytes and
writes no file, and the manifest version stays 2. It sits in the shared `_docx` step, so the
`search --auto-cut` bundle is covered as well as `export_docx` (see Decisions). An export whose cards
match produces exactly the bytes it did before: SHA-256 pins measured on the pre-check service, for
each shipped profile and for a bundle, still pass. No CLI path can reach the refusal today, so
`debate_cli` is unchanged (Decisions explains why). Two existing tests had rendered a card in a
profile it did not name. They now give it the right inputs, and what each one asserts is unchanged.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `export-docx-refuses-a-mismatched-profile` (Profile match) | Done | Tests and pre-check byte pins committed first (`96b6489`), the check second (`d601ade`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: export_docx refuses a card whose format_profile is not the rendering profile, naming the card and both profiles, and writes nothing, while a matching export is unchanged, by tests shown failing first | PASS | **Red** (commit `96b6489`: `FormatProfileMismatch` existed but no code raised it): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_export_docx.py packages/debate_core/tests/application/test_export_service.py -k "rendering_profile or mismatched or format_profile_is_not or todays_bytes" -n 0 -q --tb=line -p no:cacheprovider` → `6 failed, 7 passed`. The 6 are the new refusal tests: 5 × `DID NOT RAISE FormatProfileMismatch`, 1 × `the export read the article repository (get_snapshot) before refusing`. The 7 passing are the 4 new byte pins, which describe the pre-check service, and the 3 existing renderer pins. **Green** (commit `d601ade`): the same command → `13 passed`. |
| Node criterion "Profile match tests pass": `uv run pytest packages/debate_core/tests -k "export_docx or export_service"` | PASS | Run under `hard_stop.py 115` → `39 passed in 55.08s`. |

What the tests show:

* **Names the card and both profiles.** `test_export_docx_refuses_a_card_whose_format_profile_is_not_the_rendering_profile` has three cases: another shipped profile, the same name in another case (`Flow` in `flow`), and the reverse direction. Each asserts the exception's `cards` and `rendering_profile`, and that the message contains `card <id> names format profile '<named>'` and `rendered in '<rendering>'`.
* **Lists every mismatch.** `test_export_docx_lists_every_mismatched_card_not_only_the_first` uses four cards, two of them mismatched, and gets both in the cards' order. The matching cards' ids are not in the message. `test_bundle_refuses_cards_whose_format_profile_is_not_the_bundles_in_either_section` puts one mismatched card in the VERIFIED section and one in the UNVERIFIED section, and both are listed.
* **Writes nothing.** In every refusal test the recording renderer was never called. `test_export_docx_refuses_a_mismatched_card_before_reading_any_snapshot` hands the service a repository that fails the test on any read. The service writes no file itself: it returns bytes, and `cut` and `search --auto-cut` write them afterwards through a temp file and a rename. A refusal returns no bytes, so no `.docx` and no temp file is created.
* **A matching export is unchanged.** `test_export_docx_of_a_card_in_the_rendering_profile_writes_todays_bytes[team-default, flow, plain]` and `test_bundle_of_cards_in_the_rendering_profile_writes_todays_bytes` compare the whole .docx by SHA-256. Each digest was measured on the pre-check service, twice with the same result, and committed before the check existed. The bytes contain no wall-clock time: the zip entries carry the fixed clock's time. Span ids, which are otherwise fresh ULIDs, are fixed, as in v1-e08-t06's renderer pin.
* **The manifest version stays 2.** The task does not touch `MANIFEST_VERSION`. `packages/debate_core/tests/evidence/test_manifest.py` still asserts `MANIFEST_VERSION == 2`, and the matching-export pins include the embedded manifest.

**Mutants** (8, each applied to `export_service.py`, run against `test_export_docx.py` and `test_export_service.py` under `hard_stop.py 115 -n 0`, file restored after; Hypothesis is not involved). Every one was caught by an assertion, none by a crash:

| Mutant | Result |
|---|---|
| Check removed | 6 failed |
| Names compared case-insensitively | 1 failed (`Flow` in `flow`) |
| Only the first mismatch listed | 2 failed |
| Check moved after the snapshots are read | 1 failed (repository read before refusing) |
| Check in `export_docx` only, not the bundle | 1 failed (bundle refusal) |
| Message without the rendering profile | 3 failed |
| Message without the card's profile | 4 failed |
| Message without the card id | 4 failed |

**Before the report**, on the final code:

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | Exit 0 in 8 min 32 s, inside the bound; the Mac's load average was about 10 when it started. `130 of 829 test files (15.7%) chosen ... from 7 changed files` → `4904 passed, 1 warning in 465.81s`. Slow tests: 3 files → `11 passed`. The warning is pytest-socket's, from `tests/smoke/test_smoke_harness.py::test_pytests_own_process_has_no_network_in_an_offline_check`, which checks that a socket call is blocked. The branch touches no shared test ground. |
| `uv run ruff format --check .` | `2310 files already formatted` |
| `uv run ruff check .` | `All checks passed!` |
| `uv run --frozen pyright` (whole project, as CI runs it) | `0 errors, 0 warnings, 0 informations` |
| `uv run lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run python scripts/check_thin_handlers.py` | `OK: 77 CLI command and API route handlers within 25 statements` |
| `uv run scripts/validate_specs.py` | `OK: 704 files, 41 epics, 641 tasks, 22 releases` |

## Files changed

* `packages/debate_core/src/debate_core/application/export_service.py`: `FormatProfileMismatch` and the check in `_docx`, and the module docstring's "What it refuses" section.
* `packages/debate_core/tests/application/test_export_docx.py`: the refusal, listing and no-read tests, and the matching-export byte pins for each profile.
* `packages/debate_core/tests/application/test_export_service.py`: the bundle refusal test and the matching-bundle byte pin.
* `packages/debate_core/tests/application/test_year_and_month_dates_in_a_cite.py`: one line. The test renders one card in all three profiles to check its cite, so the card now names each profile it is rendered in. The claim and the expected cite are unchanged.
* `packages/debate_core/tests/application/test_verify_docx.py`: `test_docx_cards_naming_a_profile_this_build_lacks_cannot_be_read` stands for a document written by a build that has a `camp-style` profile. This build's export now refuses to write that document, so the test renders the changed manifest directly with `render_with`, as its sibling tests do for changed manifests. It asserts the same `InvalidManifest` at `$.cards[0].format_profile`.
* `plan_specs/v1/e06-card-cutting/t11-export-docx-refuses-a-mismatched-profile.yaml`: Goal phase set to `Succeeded`.

## Deviations from the spec

None. Two notes for the PM:

* The check also covers `export_docx_bundle`, because both methods render through `_docx`. The spec names only `export_docx`. A bundle is the same kind of document, `verify` reads it the same way, and the change stays in `debate_core.application`. No search code was edited.
* Two existing tests in `packages/debate_core/tests` changed (see Files changed). Both had rendered a document that the new rule refuses. Their assertions are unchanged.

## Decisions and assumptions

* **No CLI path can reach the refusal, so `debate_cli` is unchanged.** In `cut` (`packages/debate_cli/src/debate_cli/commands/cut.py`), one `--format` name sets both the `CutRequest.format_profile` and the rendering profile, `format_profiles()[name]`. `search --auto-cut` (`packages/debate_cli/src/debate_cli/search_auto_cut.py`, `cut_and_write`) does the same with `options.card_format`. The profile map is keyed by `profile.name`, and `load_format_profiles` refuses a file whose profile name differs from its filename, so the rendering profile's `name` is always the requested name. `CardService` and `BatchCutService` copy `request.format_profile` onto the card. No other source line sets a card's `format_profile`, and neither the API nor the workers call `export_docx`. If a future path lets them diverge, it should map `FormatProfileMismatch` to a named usage refusal, per the PM's ruling.
* **Names are compared exactly**, case included. `verify` looks a profile up by its exact name (`VerifyManifest._profile_of`), so a card naming `Flow` cannot be read back as `flow`.
* **Order of refusals.** The profile check runs after the no-renderer and stray-failures checks and before `manifest()`, which reads snapshots and applies the empty/duplicate/no-snapshot refusals. All of these come before any repository read except `manifest()`'s own reads.
* **A named subclass.** `FormatProfileMismatch` is a subclass of `ExportRefused`. Existing `except ExportRefused` handlers still catch it, and its `cards` and `rendering_profile` attributes give a future CLI mapping something to read.

## Operator follow-ups

None.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-14

**Notes:**

Accepted. Commit this verdict, `scripts/task sync` (dev moved by v1-e07-t28, which shares no file with
this branch), then plain `scripts/task pr`.

1. **Built as specified and as ruled.** Red first (6 failures, all assertions), then green. Every
   card is checked before any snapshot is read, every mismatch is listed with both profiles, nothing
   is rendered on a refusal, and the manifest version stays 2. The SHA-256 byte pins were measured on
   the pre-check service and committed before the check, which is the strongest proof that a matching
   export is unchanged. The eight mutants, each caught by an assertion, are a good addition.
2. **The bundle is covered too: accepted.** Both methods render through `_docx`, and a bundle is read
   back by `verify` the same way.
3. **No CLI mapping: accepted.** The trace through `cut` and `search --auto-cut` shows one `--format`
   name sets both profiles, and the profile loader ties a profile's name to its file. The ruling's
   "if a CLI path can reach it" did not apply.
4. **The two changed tests: accepted.** Each rendered a document the new rule refuses; their assertions
   are unchanged.
5. **The affected set ran to the end inside the bound** (130 files, 4,904 passed, slow tests 11 passed).
   The sync brings in no shared file, so no rerun is needed before the PR.
