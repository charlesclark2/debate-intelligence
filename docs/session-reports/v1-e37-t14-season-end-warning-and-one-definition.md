# Session report: v1-e37-t14-season-end-warning-and-one-definition

| | |
|---|---|
| Task | `v1-e37-t14-season-end-warning-and-one-definition` — A check dated after the season says so, and the schedule and results use one season end |
| Spec | [`plan_specs/v1/e37-calendar-and-announcements/t14-season-end-warning-and-one-definition.yaml`](../../plan_specs/v1/e37-calendar-and-announcements/t14-season-end-warning-and-one-definition.yaml) |
| Epic / release | `v1-e37-calendar-and-announcements` / `v1.6` |
| Branch | `task/v1-e37-t14-season-end-warning-and-one-definition` |
| Session status | COMPLETE |

## Summary

Two small fixes from v1-e37-t13's follow-ups; neither changes what the site publishes. (1) The
build's warning for a stale consent entry nothing publishes now adds, when the entry's
`dateChecked` is after the season's last day, "That date is after the 2026-27 season ends on
2027-07-31, which is usually a mistyped year." `isStale` and the warning share one new predicate,
`isCheckedAfterSeason` in `site/src/lib/media-consent.ts`, so the sentence appears exactly when
that half of `isStale` fires. (2) `loadSchedule` (`tournaments.ts`) and `loadResults` (`results.ts`)
take the season's last day from `seasonEnd(season)` instead of building `${year + 1}-07-31`. The
tests were committed red first (`f5265b1`), and the shipped schedule and results load byte for
byte as before across all four loaders. The coach's guide does not quote the warning, so it is
unchanged; `site/README.md`'s description of the warning is updated.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `season-end-warning-and-one-definition` | Done | Tests red in `f5265b1`, change in `2809f46`, lint fix to the new test in `c7b59b5` |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: an entry dated after its season is warned as such | PASS | Red first (`f5265b1`): `pnpm exec vitest run tests/season-end.test.ts tests/content-policy.test.ts` → `3 failed \| 133 passed`; the new warning test's diff showed all three warnings without the sentence. After `2809f46` it passes. The test pins the exact messages for a student entry dated 2027-09-18 and an image entry dated 2027-08-01 (sentence added), a last-season entry checked before the season (no sentence), and an image checked on 2027-07-31, the last day (no warning) |
| ac1: the schedule and results range checks use `seasonEnd` | PASS | `site/tests/season-end.test.ts` mocks `seasonEnd` (every other export real) and moves the fixture season's end: to 2027-06-01, the schedule refuses NSDA nationals' `start: 2027-06-13 ... (2026-08-01 to 2027-06-01)`; to 2027-06-30, a result dated 2027-07-10 is refused `(2026-08-01 to 2027-06-30)`. Both red on the old code ("expected the content to be refused, and it loaded"), green after. A third case pins the real end: a result on 2027-07-31 loads, 2027-08-01 is refused |
| ac1: the shipped schedule and results load byte for byte as before | PASS | A scratch vitest file (not committed) wrote `JSON.stringify(load(), null, 2)` for `loadSchedule`, `loadScheduleView`, `loadResults` and `loadResultsView` over the shipped `site/content/` before the change and after it; `cmp` → all four identical (sha1 `e1117186…`, `4aa13d83…`, `4a663aae…`, `3261fe4f…` both times; ten tournaments, real results). The comparison fails when it should: the same capture over a scratch copy of `content/` with only the schedule's `revised` changed → `loadSchedule.json ... differ: char 49, line 3` and `loadScheduleView.json ... differ`. The content files were not edited (`git status --short site/content` empty) |
| Node: Season end tests pass (`pnpm --dir site test`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 pnpm --dir site test` → `Test Files 33 passed (33)`, `Tests 1401 passed (1401)`, 11.0 s |

Mutants, each applied to the committed change, run against `season-end`, `content-policy` and
`messages-name-no-student` tests, then restored from `HEAD`:

| Mutant | Caught by |
|---|---|
| `isCheckedAfterSeason` uses `>=` (the last day counts as after) | 4 tests, including t13's 31 July builds and the new warning test |
| The sentence on every stale entry | The new warning test, and the lapsed-entry exact-message test |
| The image warning without the sentence | The new warning test |
| `isStale` ignores a check after the season (guard weakened) | 6 tests, t13's prod-build refusals among them |
| `loadResults` back on its own `-07-31` | `is seasonEnd's in the results' range check` |

Site checks, all from the worktree root, each bounded with `scripts/hard_stop.py 115`:

| Check | Result |
|---|---|
| `pnpm --dir site test` | 1401 passed, 11.0 s |
| `pnpm --dir site lint` | exit 0 (the first run found two `import()` type annotations in the new test; fixed in `c7b59b5`) |
| `pnpm --dir site typecheck` | exit 0 |
| `pnpm --dir site build` | exit 0 in 7.8 s, 19 static pages; postbuild `donate page check: passed`; no publishing-policy warnings for the shipped manifest |

Repository checks: see "Checks before the report" below.

## Files changed

* `site/src/lib/media-consent.ts`: `isCheckedAfterSeason`, which `isStale` now uses for its
  after-the-season half (same comparison as before, `new Date(dateChecked) > seasonEnd(season)`).
* `site/src/lib/publishing-policy.ts`: the student and image warnings add the after-the-season
  sentence when `isCheckedAfterSeason` holds.
* `site/src/lib/tournaments.ts`, `site/src/lib/results.ts`: the range checks' last day is
  `seasonEnd(season)`; the local `seasonEnd` string in `loadSchedule` is renamed `lastDay`, the
  name `loadResults` already used, since it would now shadow the import.
* `site/tests/season-end.test.ts` (new), `site/tests/content-policy.test.ts`: the tests above. Every
  name in them is invented and already in the fixtures (Jordan Rivera, Riley Moss).
* `site/README.md`: the warning paragraph says that an entry checked after the season's last day
  is lapsed too (t13) and that its warning says it is usually a mistyped year.
* `plan_specs/.../t14-season-end-warning-and-one-definition.yaml`: Goal phase `Succeeded`.

No `package.json`, lockfile or pnpm change. Dependencies were installed with
`pnpm install --frozen-lockfile --offline` from the local store (2.8 s), with no network access.

## Deviations from the spec

None.

## Decisions and assumptions

* **The wording.** The sentence goes after "has not been recorded." and before "Confirm it...":
  "That date is after the 2026-27 season ends on 2027-07-31, which is usually a mistyped year." It
  names the season's end date so a coach can see the typo without looking up the rule, and it
  holds only dates, nothing about a person (Students 10).
* **One predicate, not a second comparison.** The warning could have compared dates itself; it
  calls `isCheckedAfterSeason`, which `isStale` uses too, so the sentence can't drift from the rule
  that makes the entry stale.
* **"Through `seasonEnd`" is tested with a stand-in.** The old literal and `seasonEnd` agree on
  every season, so no real input separates them. The test replaces `seasonEnd` through `vi.mock`
  and requires each range check to follow it, which fails on the old code.
* **The byte-for-byte comparison is a session check, not a committed test.** A committed snapshot
  of the shipped schedule would fail every time the coach edits `site/content/`, which the results
  fixtures deliberately avoid (v1-e37-t10). The comparison ran over all four loaders, before and
  after, and was shown to catch a one-field change. The capture, copied into `site/tests/` for
  each run and removed after it, with `LOADED_OUTPUT_DIR` (and, for the edited copy,
  `LOADED_CONTENT_DIR`) set:

  ```ts
  import { writeFileSync } from 'node:fs'
  import { join } from 'node:path'

  import { loadResults, loadResultsView } from '@/lib/results'
  import { loadSchedule, loadScheduleView } from '@/lib/tournaments'

  const out = process.env.LOADED_OUTPUT_DIR!
  const contentDirectory = process.env.LOADED_CONTENT_DIR

  it('captures the shipped schedule and results as loaded', () => {
    const loaders = { loadSchedule, loadScheduleView, loadResults, loadResultsView }
    for (const [name, load] of Object.entries(loaders)) {
      const loaded = contentDirectory === undefined ? load() : load(contentDirectory)
      writeFileSync(join(out, `${name}.json`), JSON.stringify(loaded, null, 2) + '\n')
    }
  })
  ```
* **`tests/shipped-content.test.ts` keeps its own `-07-31`.** Its `seasonDates` check is the test's
  independent statement of the rule over the raw YAML, so it should not share the code's definition.
  The spec names only `loadSchedule` and `loadResults`.
* **The guide.** `docs/guides/coach-website-editing.md` links to the start-of-season check but does
  not quote or describe the warning, so it is unchanged.
* **Spec currency.** The spec was compared with the local `origin/dev` (`f4fa023`, last spec change
  `60a5938`), and only the phase differs. No fetch was made, since network calls are the operator's.

## Checks before the report

No Python changed. All commands were run from the worktree root.

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run` | **Stopped at its 115-second limit at 83%, no failure or error before the stop.** The selection was 70 of 811 files, none reached by a code change: the always-run list, the documentation checks that read this report, and files that name `site/README.md`, the spec or a `site/` path in a script. Per working agreement 10, a set over about two minutes is left to the pull request's `ci`, which runs the same affected set. It is not handed to the operator |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -q -p no:cacheprovider tests/architecture tests/specs packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py packages/debate_cli/tests/test_container_factories.py tests/docs tests/scripts/test_check_command_blocks.py tests/scripts/test_ci_workflow_site_changes.py tests/scripts/test_site_deploy.py` | The always-run list, the documentation checks and the site-workflow checks the set reaches: `757 passed in 38.11s` |
| `uv run ruff format --check .` / `uv run ruff check .` | `2246 files already formatted` / `All checks passed!` |
| `uv run --frozen pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` (28 s) |
| `uv run lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/validate_specs.py` | `OK: 697 files, 41 epics, 634 tasks, 22 releases` |
| `uv run scripts/check_command_blocks.py --base origin/dev` | `OK: no # comments in 760 shell code blocks in 270 Markdown files (1 session reports changed since origin/dev)` |
| `uv run scripts/check_links.py` | `OK: 4145 relative links and anchors in 715 Markdown files` |
| `uv run --frozen python scripts/docs_index.py --check-descriptions` | `All 74 indexed documents under docs/ have a description` |

## Operator follow-ups

None.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-07

**Notes:**

Accepted, phase `Succeeded`, plain `scripts/task pr`. I read the branch's diff against `dev`
(`5c07268..322cb2a`, nine files) as well as the report.

1. **ac1 passes in all three parts.** The warning's sentence comes from the same predicate as
   `isStale`'s after-the-season half (`isCheckedAfterSeason`), so the two cannot drift. Both range
   checks now take `seasonEnd(season)`. `seasonStart` and `seasonEnd` are built with `Date.UTC`, so
   `toISOString().slice(0, 10)` gives the same `YYYY-MM-DD` the old literal did in any time zone.
2. **Red first is shown** (`f5265b1`, 3 failed). The `vi.mock` stand-in for `seasonEnd` is the right
   way to prove "through `seasonEnd`", since no real season separates it from the old literal, and the
   third case pins the real end (07-31 loads, 08-01 refused).
3. **The byte-for-byte check as a session check, not a committed snapshot, is accepted.** A snapshot
   of `site/content/` would break on every coach edit (v1-e37-t10's reasoning). It was shown to catch
   a one-field change.
4. **Mutants:** all five caught, including the `>=` boundary and a weakened guard.
5. **The forbidden list holds:** no guard weakened (the stale rule is unchanged), only invented names
   from the existing fixtures, and no manifest or lockfile change.
6. **Repository checks:** the affected set stopped at its 115-second bound with no failure. Nothing
   Python changed, so leaving the rest to the pull request's `ci` follows working agreement 10.

No follow-ups and no operator steps. The site change ships with the next prod site deploy.
