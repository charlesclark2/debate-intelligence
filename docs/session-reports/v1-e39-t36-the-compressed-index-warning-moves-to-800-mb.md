# Session report: v1-e39-t36-the-compressed-index-warning-moves-to-800-mb

| | |
|---|---|
| Task | `v1-e39-t36-the-compressed-index-warning-moves-to-800-mb` — The weekly run warns of the compressed index at ADR-0019's 800 MB trigger |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t36-the-compressed-index-warning-moves-to-800-mb.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t36-the-compressed-index-warning-moves-to-800-mb.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t36-the-compressed-index-warning-moves-to-800-mb` |
| Session status | COMPLETE |

## Summary

The weekly run now warns of the compressed index past 800,000,000 bytes, where ADR-0019's PM note of
2026-11-05 put the trigger, instead of 400,000,000. Format 4's object, 411,339,470 bytes, no longer
warns. The warning says the function's bandwidth quota is already raised and that past this size the
concern is how long the first search waits; it no longer sends anyone to `v1-e39-t04` for a quota.
`GZIP_BYTES_WARNING`, the run record's `gzip_bytes`, `SQLITE_BYTES_WARNING` and the index format are
unchanged. Four documents that named the old trigger as live are corrected. The new figure reaches the
weekly run with the next cloud run image that carries this merge.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-compressed-index-warning-moves-to-800-mb` | Done | Tests changed first and shown failing, then the constant, the text, the docstrings and the docs |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: 411,339,470 bytes gives no size warning, 800,000,001 does, constant pinned at 800,000,000, tests shown failing first | PASS | Before the code change, `pytest packages/debate_core/tests/application/test_search_index_stage.py -n 0 -k warns_past` → 6 failed (the reasons are below). After it, the whole file → 43 passed |
| ac2: the warning's text and the docs that name the live trigger say 800,000,000 bytes, with the quota already raised | PASS | The text is asserted by the two cases past the compressed line. The docs were found with `git grep` for `400,000,000`, `400_000_000` and `400 MB`; what was changed and what was left is below |
| Node: Search index stage tests pass | PASS | `pytest packages/debate_core/tests/application/test_search_index_stage.py` → 43 passed |

**The failing run, before the code changed:**

- 411,339,470 bytes: `assert 1 == 0`, one warning where none is expected, reading "past 400,000,000:
  ADR-0019's revisit trigger, at which v1-e39-t04 asks for a higher bandwidth quota".
- 800,000,001 bytes, and the case past both lines: a warning was given, but with that old text, so the
  assertion on the new text failed.
- The other three cases: the pin, `(2800000000, 400000000) == (2800000000, 800000000)`.

**Other checks:**

| Command | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 341 of 900 test files: 6576 passed in 374.80 s, then 12 slow tests passed in 27.37 s; exit 0 |
| `ruff check .`, `ruff format --check .` | All checks passed; 2539 files already formatted |
| `pyright`, the whole project | 0 errors, 0 warnings |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | OK, all four |
| `scripts/validate_specs.py` | OK: 792 files, 42 epics, 727 tasks, 23 releases |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. Neither was
changed here.

## Files changed

- `packages/debate_core/src/debate_core/application/search_index_refresh.py`: the constant, the warning's
  text, and the two docstrings that named the old figure.
- `packages/debate_core/tests/application/test_search_index_stage.py`: the existing warning cases.
- `docs/runbooks/caselist-scheduled-sync.md`: what a size warning means.
- `docs/runbooks/evidence-search.md`: the promotion list's item 13 now says the quota was granted on
  2026-11-04 and where the trigger is.
- `docs/data/search-index.md`: the introduction to the full-store builds.
- `docs/adr/0019-student-search-pilot-stack-sign-in-and-hosting.md`: a dated note under (c) 8.
- The task's spec (its phase) and this report.

**Lines naming the old figure, left as history:**

- ADR-0019 (c) 6's amendment of 2026-10-22, and (c) 8's original sentence, which the notes under it amend.
- `docs/data/search-index.md`: the build of 2026-10-20 measured against the estimate, format 2's
  measurement of 2026-10-23, and the growth working of 2026-10-22.
- Earlier session reports and other tasks' specs.

The 1,400 MB lines in `docs/runbooks/evidence-search.md` are the function's memory, a different figure.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

Three of the six existing cases were changed: one now carries 411,339,470 bytes, one 800,000,001, and the
two past the compressed line assert the new text. The pin moved to the end of the test, so that each case
fails for its own reason before the pin does.

## Deviations from the spec

None.

## Decisions and assumptions

- **The ADR got a dated note, not a rewrite.** Its amendments are written that way, and the PM's note of
  2026-11-05 already states the decision.
- **The warning comes before the 8 s line.** ADR-0019 (c) 7 estimates that a first search reaches 8 s at
  about 1.44 GB of format 5's SQLite. At the ratio measured on 2026-12-22 (410,492,667 compressed bytes
  to 635,236,352 of SQLite) that is about 930,000,000 compressed bytes, so 800,000,000 warns first. This
  is arithmetic on the ADR's estimate, not a measurement.

## Operator follow-ups

None.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
