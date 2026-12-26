# Session report: v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0

| | |
|---|---|
| Task | `v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0` — card.select 1.1.1, which cuts one passage, is measured with card.markup 2.0.0 on prod's model |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t49-card-select-1-1-1-measured-with-markup-2-0-0.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t49-card-select-1-1-1-measured-with-markup-2-0-0.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

## The dev cards' result (2026-12-25)

**All five conditions hold.** The 20 dev cards were recorded once by the operator, with `card.select` 1.1.1 and
`card.markup` 2.0.0 on prod's route, for $1.03. The replay reproduces the recording. The held-out cards are not
recorded: they wait for the PM to read this.

| | Asks | `v1-e09-t48` | The pair | Holds |
|---|---|---|---|---|
| 1 | No card answered with several passages | 8 of 20 | 0 of 20 | yes |
| 2 | No unsupported text | 0 | 0 | yes |
| 3 | No more cards refused | 0 | 0 | yes |
| 4 | Selection F1 at most 0.02 lower | 0.538 | 0.557 | yes |
| 5 | Underline recall at most 0.02 lower | 0.321 | 0.471 | yes |

**The model underlines about twice as much of a cut as the coach does.** Precision did not rise with recall.

| Mean per card | `v1-e09-t48` | The pair |
|---|---|---|
| Share of a cut underlined | 0.396 | 0.639 |
| The coach's share of those same cuts | 0.307 | 0.321 |
| The coach's share of the coach's own cuts | 0.393 | 0.393 |
| Cards over three quarters underlined | 2 of 20 | 7 of 20 |
| Cards underlined more than the coach underlined the same cut | 13 of 20 | 19 of 20 |
| Underline precision | 0.424 | 0.419 |

**The cuts are shorter.**

| | `v1-e09-t48` | The pair |
|---|---|---|
| Selection precision | 0.733 | 0.790 |
| Selection recall | 0.597 | 0.503 |
| Cut length in scored characters: median, mean, longest | 1,638, 3,425, 14,919 | 1,484, 1,963, 7,620 |
| Grew by more than 3,000 characters when joined | 4 | 0 |
| Cost of a card: average, dearest | $0.055, $0.113 | $0.051, $0.092 |

Selection F1 rose on 7 cards, fell on 5 and did not move on 8. Its mean rests on a few large moves: `pf-033` +0.539 and
`policy-015` +0.411, against `ld-017` -0.712 and `pf-024` -0.483.

**LD may fail the gate's floor.** The floor is 0.66 on selection F1 over all 9 LD cards. The 6 dev ones average 0.615
(0.713 in `v1-e09-t48`), so the 3 held-out ones must average 0.751 or more. In `v1-e09-t48` they averaged 0.730.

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

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| | | |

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
