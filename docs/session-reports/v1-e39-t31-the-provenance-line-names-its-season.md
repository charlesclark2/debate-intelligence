# Session report: v1-e39-t31-the-provenance-line-names-its-season

| | |
|---|---|
| Task | `v1-e39-t31-the-provenance-line-names-its-season` — A disclosed card's provenance line names its season after the caselist slug |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t31-the-provenance-line-names-its-season.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t31-the-provenance-line-names-its-season.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t31-the-provenance-line-names-its-season` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A disclosed card's provenance line now names its season after the caselist slug, from the slug's two
digits as the year the season starts: `[Disclosed: hspolicy25 (2025-26) 2026-06-30 — ...]`, for current
and backfile cards alike, on the pilot's results and card pages and in every newly built file's sidecar.
A camp card's line is unchanged, and a caselist name not shaped letters then two digits keeps today's
line (Q3). The season rule moved into `debate_core.domain.season`, so the line, the search page's season
choice and `files check` read one rule. Per the PM's rulings of 2026-12-17, the writer is now
`2026.12.16-file-writer-5` (Q1) and `files check` requires the season from `-5` on while files from the
four earlier writers still check (Q2). Tests ran red against a skeleton first (61 failed, 465 passed,
each at its assertion), then green; all 20 planted mutants were caught. The affected set (867 files, 26,205 tests) ran under its 600-second bound to 96% with no failure and was stopped there, with the Mac at a load average of about 24 from other programs; its last 4% is left to the pull request's `ci` (working agreement 10).

## Proposal (before building)

### Where the season comes from

From the caselist slug alone: its two digits are the year its season starts
(`docs/data/caselist-backfile-seasons.md`: "A slug's two digits are the year its season starts", and
the API's `year` agrees for all 15 surveyed), written as that year and the next one's last two digits,
`2025-26`. That is v1-e39-t18's `season_words` in `debate_core.application.season_indexes`, unchanged.
Never from the snapshot date, the archive date or today's date (the spec's forbidden list: "the season
comes from the slug's starting year only").

`occurrence_provenance_line` is in `debate_core.domain`, which may not import
`debate_core.application` (the `debate_core layers` contract), so the rule **moves into the domain**,
as the spec allows: `debate_core.domain.season` (which already holds `current_season_start`) gains
the slug-to-words function, and `season_indexes` imports it from there and keeps exporting
`season_words` and `season_label`, so `search_pages.py` and the season shelf read the same rule as
the line. Being in the domain also lets `debate_core.evidence` (the file checks) use it (Q2).

### The line, for each season the dev tub serves

The dev tub's current caselists are `sync_caselists = ["hsld26", "hspolicy26", "hspf26"]` and its
earlier seasons `evidence_search_earlier_seasons = ["hspolicy25", "hsld25", "hspolicy24", "hsld24"]`
(`infrastructure/envs/dev/terraform.tfvars`). The school, team and tournament below are the policy's
invented example; the backfile snapshots are each archive's date as recorded in
`docs/data/caselist-backfile-seasons.md`.

| Caselist | Season | Line |
|---|---|---|
| `hsld26` | 2026-27 | `[Disclosed: hsld26 (2026-27) 2026-09-15 — Maple Grove QX, Aff vs. Riverbend Invitational Round 4]` |
| `hspolicy26` | 2026-27 | `[Disclosed: hspolicy26 (2026-27) 2026-09-15 — Maple Grove QX, Neg vs. Riverbend Invitational Round 4]` |
| `hspf26` | 2026-27 | `[Disclosed: hspf26 (2026-27) 2026-09-15 — Maple Grove QX, Pro vs. Riverbend Invitational Round 4]` |
| `hspolicy25` | 2025-26 | `[Disclosed: hspolicy25 (2025-26) 2026-06-30 — Maple Grove QX, Aff vs. Riverbend Invitational Round 4]` |
| `hsld25` | 2025-26 | `[Disclosed: hsld25 (2025-26) 2026-06-30 — Maple Grove QX, Neg vs. Riverbend Invitational Round 4]` |
| `hspolicy24` | 2024-25 | `[Disclosed: hspolicy24 (2024-25) 2025-05-06 — Maple Grove QX, Aff vs. Riverbend Invitational Round 4]` |
| `hsld24` | 2024-25 | `[Disclosed: hsld24 (2024-25) 2025-07-01 — Maple Grove QX, Neg vs. Riverbend Invitational Round 4]` |
| any, no disclosure on record | its slug's | `[Disclosed: hsld24 (2024-25) 2025-07-01]` |
| camp (`openev`), unchanged | none | `[OpenEv: Cascade Institute 2026 — Policy, Climate Adv CP]` |

The season goes between the slug and the snapshot, in parentheses, ASCII hyphen, as policy 1.24's
own two examples write it. Nothing else in the line moves; no field about a person, school or team is
added. The rest of the line keeps today's rules (side word, `vs.`, tournament and round only where on
record).

### Where the line is shown, and what follows

* **The pilot**: the results page (`search.html`) and the card page (`card.html`) print
  `SearchHit.provenance_line` and each occurrence's line, which `debate_core.application.evidence_search`
  composes at read time from the index's stored fields. No index rebuild is needed: the new line shows
  as soon as the function is deployed, for current and backfile seasons alike.
* **The CLI**: no command prints the line today. The only CLI surfaces are `files build`, which writes
  it into each card's sidecar entry through the same function, and `files check`, which checks it
  (Q1, Q2).
* **Copies and downloads** carry no line (policy 1.11), and are unchanged. Two tests assert that a
  copy does **not** hold `FEATURED_LINE`; left at the old line they would pass vacuously after this
  change, so their constants move with the line and I will show each failing with a line planted in the
  copy.
* `scripts/tub_dev_journey.py` checks only that the card page's line starts `[Disclosed: <slug> `,
  which still holds (Q5).

### Files I will touch

In `constraints.packages`:

* `debate_core/domain/season.py`: the slug-to-season-words rule, moved from `season_indexes`.
* `debate_core/domain/evidence_search.py`: `occurrence_provenance_line` puts the season after the slug
  of a disclosed card; its docstring's examples.
* `debate_core/application/season_indexes.py`: imports the rule from the domain; its docstring's "The
  provenance line itself is unchanged" sentence goes.
* `debate_core/domain/caselist/values.py`: `CaselistSlug`'s docstring says the two digits are "the year
  the season ends in", which contradicts the recorded rule; corrected to "starts in" (comment only).
* `debate_api/templates/card.html` only if Q4 drops the "Earlier season:" label.
* Tests, each red first: `debate_core/tests/domain/test_evidence_search_query.py` (the line for each
  season above, a camp line unchanged, no disclosure, the season never from the snapshot),
  `debate_core/tests/domain/` for the moved rule, `debate_core/tests/application/test_evidence_search.py`,
  and the pinned lines in `debate_api/tests` (`test_search_pages.py`, `test_search_pages_seasons.py`,
  `test_search_pages_follow_ups.py`, `test_copy_card.py`, `browser/test_search_pages_in_chromium.py`).
  New tests carry `provenance` in their names so the node's `-k provenance` command selects them.

Outside `constraints.packages`, only with the PM's amendment (Q1, Q2):

* `debate_core/integrations/docx_file_writer/writer.py`: docstrings, and `FILE_BUILDER_VERSION` to
  `-5`, since the sidecar's bytes change. Its tests in `debate_core/tests/integrations/docx_file_writer/`
  (`test_writer.py`, `test_fidelity.py`, and `test_built_files_without_the_line.py`, whose byte-for-byte
  sidecar comparison gains the line's change as one more hand-written difference; the recorded old
  sidecars stay as recorded).
* `debate_core/evidence/file_checks/structure.py`: `_caselist_provenance`'s opening check, and its
  tests in `debate_core/tests/evidence/file_checks/test_structure.py`.

The `-k provenance` node command collects all of `packages/debate_core/tests` and
`packages/debate_api/tests`; I will run it under `hard_stop.py 115` and report the time.

### Questions for the PM

**Q1. The built file's sidecar.** The E33 writer composes each sidecar entry's `provenance_line` with
`occurrence_provenance_line` "so the sidecar and the pilot say one line" (policy rule 3: "the same
provenance"). Changing the function changes every newly built sidecar, and the writer's own rule is
that `FILE_BUILDER_VERSION` is bumped whenever a recipe's built bytes change. Removal matches on the
sidecar's digests, never on this line (no reader of `provenance_line` outside the file check).
* (A) The sidecar follows the function; `FILE_BUILDER_VERSION` becomes `2026.12.16-file-writer-5`;
  `constraints.packages` gains `debate_core.integrations` (the writer) and its tests directory is
  already in scope. **Recommended**: one line everywhere, as rule 3 and the writer promise.
* (B) The sidecar keeps today's line: the function gains a switch the writer sets. Two lines for one
  card, and the writer still needs editing.

**Q2. `files check`'s `provenance-complete` on a caselist card.** It fails an entry whose line does
not start `[Disclosed: <slug> <snapshot>`, so with (A) every newly built file would FAIL. Files built
before this change carry the old line.
* (A) Require the line to start `[Disclosed: <slug> (<the slug's season>) <snapshot>` from writer
  `-5` on, and accept today's form from earlier writers (the check is given the sidecar's
  `builder_version`). **Recommended**: a new sidecar without its season, or with a season other than
  its slug's, fails; the coach's existing files still check.
* (B) Accept either form from any writer. Simpler, but a new sidecar missing its season passes.
* (C) Require the season from every writer; older files fail until rebuilt, with a `rebuild_notes`
  line saying so, as for the provenance-line writers.
Each needs `debate_core.evidence` in `constraints.packages`.

**Q3. A disclosed card whose caselist is not letters then two digits.** Every caselist slug is
validated to that shape (`CASELIST_SLUG_PATTERN`), so none should reach the line, but the function
takes a plain string.
* (A) The line names no season, exactly today's line. **Recommended**: never invents one, and the card
  page still renders.
* (B) Raise, so the card page answers 500.

**Q4. The card page's "Earlier season: hspolicy25 (2025-26)" label** (v1-e39-t18), shown above the
line on a backfile card's page, now repeats what the line says.
* (A) Keep it. **Recommended**: the line names a season but not that it is an earlier one, and the
  spec does not ask to remove it.
* (B) Drop it, and its tests.

**Q5. `scripts/tub_dev_journey.py`'s line check** (`startswith("[Disclosed: <slug> ")`) still passes.
* (A) Leave it. **Recommended**: the pilot's tests pin the whole line; `scripts/` is outside the spec.
* (B) Tighten it to the season form (adds `scripts/` to the spec).

### The PM's rulings of 2026-12-17

* **Q1: A.** The sidecar follows `occurrence_provenance_line`; `FILE_BUILDER_VERSION` becomes
  `2026.12.16-file-writer-5`; `debate_core.integrations` joins `constraints.packages`.
* **Q2: A.** From writer `-5` on, `provenance-complete` requires `[Disclosed: <slug> (<slug's season>)
  <snapshot>`; today's form is accepted from earlier writers, keyed on the sidecar's `builder_version`.
  `debate_core.evidence` joins `constraints.packages`.
* **Q3: A.** A slug not shaped letters then two digits gets no season: today's line.
* **Q4: A.** The "Earlier season" label stays.
* **Q5: A.** `scripts/tub_dev_journey.py` is left as it is.

The spec's `constraints.packages` carries the two additions, with a comment naming these rulings.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| the-provenance-line-names-its-season | DONE | Proposal, rulings, skeleton, red run, build, mutants, affected set |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: every disclosed card's line names its season after the slug, from the slug's starting year, wherever it is shown; a camp card's line unchanged; tests shown failing first | PASS | [The red run](#the-red-run) (61 failed, 465 passed on `d66759e`'s skeleton), then [green](#green-and-the-neighbouring-tests); where it is shown: the results page and card page (`test_search_pages.py`, `test_search_pages_seasons.py`, `test_search_pages_follow_ups.py`, the Chromium suite), the sidecar (`test_writer.py`, `test_built_files_without_the_line.py`), `files check` (`test_structure.py`); camp unchanged (`test_search_provenance_line_is_the_policys_line_for_a_camp_card`, the camp sidecars compared byte for byte) |
| Node: "Season in the line tests pass" (`uv run pytest packages/debate_core/tests packages/debate_api/tests -k provenance`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests packages/debate_api/tests -k provenance` → `238 passed in 45.59s` |

## How it was built

### The skeleton and the red run

`d66759e` added the names the tests need, with no behaviour: `slug_season_words` answering `None`,
`UNSEASONED_LINE_WRITERS`, and `check_provenance`'s `builder_version` keyword (passed by
`FileQualityService`, ignored). The tests were written by hand against the proposal's table: the line
for each of the seven caselists the dev tub serves, the season from the slug and never the snapshot
(`hsld24` read on 2026-09-15 is still 2024-25), `hspolicy99` and `hspolicy00` at the century's edge,
six names with no season (`testcaselist`, `hsld2026`, `HSLD26`, `hsld6`, `26`, `hs-ld26`), the sidecar
under writer `-5`, and `files check` under each writer.

#### The red run

`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n auto -q --tb=line` over the 11
changed test files → **61 failed, 465 passed in 6.61s**. Every failure was at an assertion: the line or
words compared with their hand-written form (49), `files check`'s findings (12, including the writer
version `'2026.10.24-file-writer-4' == '2026.12.16-file-writer-5'`), and two `str.index` lookups of the
expected line in the card page, which raise `ValueError: substring not found` when the line is absent.
The tests that passed on the skeleton are guards whose answer the change must not move: the camp line,
the earlier writers' lines checking, and a non-slug caselist's line.

### Green, and the neighbouring tests

All bounded at 115 s with `scripts/hard_stop.py`:

* the 11 changed files → `526 passed in 6.33s` once one test was corrected (below);
* `packages/debate_core/tests/integrations/docx_file_writer`, `.../evidence/file_checks`,
  `.../application/test_file_*.py`, `packages/debate_cli/tests/commands/test_files*.py`,
  `packages/debate_cli/tests/test_files_check_findings_presenter.py`, `packages/debate_core/tests/domain`
  → `1942 passed in 16.61s`;
* `packages/debate_api/tests` → `1164 passed in 12.17s`;
* `-m slow` over `browser/test_search_pages_in_chromium.py` and `browser/test_tub_dev_journey.py` →
  `30 passed in 29.30s`.

**One test was wrong, not the code.** `test_an_earlier_writers_provenance_line_with_a_season_fails`
planted the season in card 1 under an earlier writer, but the other three cards, built now, carry the
season too and failed with it. It now takes the season out of every card but the one it plants it in.
It passed on the skeleton as a guard; the mutant "check asks every writer for the season" shows it fails
for its reason.

### Mutants

Twenty, each committed state restored from HEAD after its run (`git checkout HEAD -- <file>`, tree clean
before and after), each against the test files of the module it breaks, `-n 4`, a fresh Hypothesis
directory each. **All 20 caught**:

| Mutant | Caught by |
|---|---|
| No season in the line | 19 failed: the line tests |
| The season from the snapshot's year | 16 failed: the season-from-the-slug and per-season tests |
| The season before the slug | 19 failed |
| The season after the snapshot | 19 failed |
| A camp line gets a season | 1 failed: `test_search_provenance_line_is_the_policys_line_for_a_camp_card` |
| The slug rule unanchored | 31 failed, among them the no-season tests |
| The slug rule case-blind | 2 failed: `HSLD26` in both no-season tests |
| The season raised a year | 29 failed |
| The season written with an en dash | 29 failed |
| The season as the year it ends | 29 failed |
| `files check` never asks for the season | 22 failed |
| `files check` asks every writer for it | 8 failed: both earlier-writer tests |
| `files check` asks only writer `-5` | 2 failed: the unknown writers in `..._without_its_season_fails_from_writer_5_on` |
| `files check` forgets `-4` wrote no season | 3 failed |
| `files check` accepts either form from `-5` | 3 failed |
| `files check` accepts any bracketed season | 4 failed: `..._naming_another_season_than_its_slugs_fails` |
| One message for both forms | 8 failed |
| The writer stays at `-4` | 12 failed |
| The search page's words diverge from the line's | 2 failed, among them `test_the_search_pages_season_words_are_the_provenance_lines` |
| The copy carries the card's line | 10 failed, among them `test_the_copy_is_the_tag_the_cite_then_the_card_with_no_provenance_line`, whose `FEATURED_LINE` now holds the season |

The last one answers the proposal's worry: the copy tests' `FEATURED_LINE` moved with the line, so
"the copy holds no provenance line" still fails on the line the pilot now shows.

### The affected set and the whole-repo checks

* `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once, after
  the last code change (`a7e11bd` plus the pyright-only test fix), 2026-12-16 21:56 to 22:06: **867 test
  files, 26,205 tests, stopped at its 600-second limit at 96%** (`hard_stop: stopped the run at its
  600-second limit`, exit 124). Up to the stop: **25,344 passed, 2 xfailed, no failure and no error**.
  The Mac's load average was 23 to 26 throughout, from other programs (Word, a virtual machine), not this
  run. The set is wide because `debate_core.domain.evidence_search` and `debate_core.domain.season` are
  imported across the tree. This is the agreement's second case, a run the bound stops: the remaining 4%
  is the pull request's `ci`. No sync was made, so there is no second run.

* `uv run ruff format --check .` and `uv run ruff check .` → `2403 files already formatted`, `All checks passed!`
* `uv run pyright packages/debate_core packages/debate_api packages/debate_cli` → `0 errors, 0 warnings,
  0 informations` (after making the test helper's writer version positional-only, `**changes` being able
  to carry it otherwise)
* `uv run lint-imports` → `Contracts: 22 kept, 0 broken.`
* `uv run scripts/validate_specs.py` → `OK: 739 files, 41 epics, 676 tasks, 22 releases` (after setting the Goal `Succeeded`)
* `uv run scripts/check_command_blocks.py` → `OK: no '#' comments in 778 shell code blocks in 304 Markdown files (1 session reports changed since origin/dev)` (with `--base origin/dev`)

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

* `debate_core/domain/season.py`: `slug_season_words` and `SEASON_SLUG_PATTERN`, the season rule moved
  from the application layer so the domain's line can read it.
* `debate_core/domain/evidence_search.py`: `occurrence_provenance_line` names a disclosed card's season
  after its slug; docstring examples.
* `debate_core/application/season_indexes.py`: `is_season` and `season_words` read the domain's pattern
  and words; its docstring no longer says the line is unchanged.
* `debate_core/domain/caselist/values.py`: `CaselistSlug`'s docstring said the two digits are the year the
  season ends; corrected to starts (comment only).
* `debate_core/integrations/docx_file_writer/writer.py` (Q1): `FILE_BUILDER_VERSION` to
  `2026.12.16-file-writer-5`, with its history comment; the sidecar line's docstring.
* `debate_core/evidence/file_checks/structure.py` (Q2): `UNSEASONED_LINE_WRITERS`, and
  `check_provenance(..., builder_version=)` requiring the season from any other writer.
* `debate_core/application/file_quality_service.py`: passes the sidecar's `builder_version` to the check.
* Tests: `debate_core/tests/domain/test_evidence_search_query.py`, `test_season.py`;
  `application/test_evidence_search.py`, `test_season_indexes.py`;
  `evidence/file_checks/test_structure.py`; `integrations/docx_file_writer/test_writer.py`,
  `test_built_files_without_the_line.py` (the recorded sidecars stay as recorded; each disclosed line's
  season is one more hand-written difference, `SIDECAR_LINES`); `debate_api/tests/test_search_pages.py`,
  `test_search_pages_seasons.py`, `test_search_pages_follow_ups.py`, `test_copy_card.py`,
  `browser/test_search_pages_in_chromium.py`.
* The spec: `constraints.packages` gains `debate_core.integrations` and `debate_core.evidence` (the PM's
  Q1 and Q2), with a comment naming the rulings; the Goal is `Succeeded`.

## Deviations from the spec

* **`constraints.packages` widened by the PM's rulings** (Q1 A, Q2 A, 2026-12-17): the writer and the
  file checks, which the spec's description did not name. Recorded in the spec.
* **"The CLI's listings"**: no CLI command prints the line. Its only CLI surfaces are `files build`
  (the sidecar) and `files check`, both covered.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

* **The rule's name in the domain** is `slug_season_words`, answering `None` for a name with no season,
  so the line needs no exception handling; `season_indexes.season_words` keeps refusing a non-season
  slug, as the season shelf needs.
* **The check's message.** A sidecar of writer `-5` or later reads "the provenance line does not name
  the card's caselist, its season and first snapshot"; an earlier writer's, and a caselist with no
  season, keep "... caselist and first snapshot", so the message never asks for a season there is none of.
* **An earlier writer's sidecar that names a season fails.** None of them wrote one, so such a line was
  not written by the writer the sidecar names.
* **An unknown writer version is held to the season**, failing toward the stricter check: only the four
  named earlier writers are exempt.
* **No index rebuild.** The pilot composes the line from the index's stored fields when it serves a
  page, so the change shows on dev and prod with the next deploy of the function, for every season
  already published.
* **`backfile_survey.season_label(start_year)`** is a second spelling of the same words, from a start
  year rather than a slug; left as it is (outside the line's path).

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None. Files built before this change keep passing `files check`; rebuilding one gives its sidecar the
season, under writer `-5`.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* `scripts/tub_dev_journey.py` still checks only that the card page's line starts `[Disclosed: <slug> `
  (Q5 A: left as it is). If the journey should prove the season on dev, that is a line in E39's next
  task that touches `scripts/`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**

## PM review, 2026-12-17

**Verdict:** ACCEPTED

**Reviewed by / date:** PM, 2026-12-17

**Notes:** Accepted (complete).

- ac1 PASS; the node's criterion passes (238 passed). Red run on the skeleton and 20 of 20 mutants
  accepted; the corrected earlier-writer test accepted.
- Deviations CONFIRMED: constraints.packages widened per Q1 A and Q2 A; no CLI command prints the
  line, so files build and files check are its CLI surfaces.
- Decisions accepted, including an unknown writer held to the season and no index rebuild.
- The affected set stopped at 600 s at 96% with no failure under outside load; the rest is left to CI.
- Follow-up noted: tub_dev_journey.py's season check goes to E39's next task touching scripts/.
