# Session report: v1-e39-t31-the-provenance-line-names-its-season

| | |
|---|---|
| Task | `v1-e39-t31-the-provenance-line-names-its-season` — A disclosed card's provenance line names its season after the caselist slug |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t31-the-provenance-line-names-its-season.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t31-the-provenance-line-names-its-season.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t31-the-provenance-line-names-its-season` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stopped at the proposal, as briefed: nothing is built yet.** The [proposal](#proposal-before-building)
says where a disclosed card's season comes from, the exact line after the slug for every season the
dev tub serves, the files to touch, and five questions for the PM. The finding to read first: the
sidecar of every built file is composed by the same function, and `files check` requires its line to
open `[Disclosed: <slug> <snapshot>`, so the season would fail `provenance-complete` on every newly
built file. Fixing that needs two modules outside `constraints.packages` (Q1, Q2).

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
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
