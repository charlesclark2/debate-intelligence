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

## The coach reads the underlining first (the PM's ruling B, 2026-12-25)

The five conditions stand as committed. The 10 held-out cards stay unrecorded until the coach has answered and the PM says
go. If the coach's last answer is no, nothing more is recorded or pinned, and the PM rules on what follows. The answers do
not change the pass rule or its result.

The page was made from the saved dev answers, with no model call. It holds article text, so it stays on the operator's Mac,
outside the repository. It shows 8 dev cards and no held-out card:

| Card | Why it is in | Model's share of the cut | Coach's share of the same cut | Coach's share of the coach's own cut |
|---|---|---|---|---|
| `policy-006` | Policy's highest share | 95% | 58% | 45% |
| `policy-015` | Policy's median | 79% | 57% | 57% |
| `ld-017` | LD's highest share, and the largest fall in selection F1 | 83% | 33% | 23% |
| `ld-009` | Nearest LD's median | 58% | 42% | 42% |
| `pf-022` | PF's highest share | 100% | 0% | 54% |
| `pf-004` | PF's median | 58% | 39% | 41% |
| `pf-024` | The second largest fall | 55% | 51% | 47% |
| `pf-026` | The next largest fall, since `ld-017` was already in | 71% | 0% | 72% |

* **A tie in LD.** `ld-006` and `ld-009` are equally near LD's median. `ld-009` was taken because more of it is underlined.
* **On `pf-022` and `pf-026`** the model and the coach cut different passages, with no text in common.

### The coach's answers, as given (2026-12-25)

**"Is this underlining acceptable for students' cuts, yes or no?" Yes.**

"Would you read this underlining in a round as it is, after light trimming, or not at all?"

| Card | Answer | Note |
|---|---|---|
| `policy-006` | After light trimming | "I would absolutely trim it, but also our own highlighting of it after the trim would work too." |
| `policy-015` | As it is | "The underlining from the model is good. And we would highlight it down a bit more rather than trimming." |
| `ld-017` | After light trimming | |
| `ld-009` | After light trimming | |
| `pf-022` | After light trimming | "The model underlined every word which shouldn't be the case ever." |
| `pf-004` | After light trimming | |
| `pf-024` | As it is | |
| `pf-026` | As it is | "I would just highlight the card down a bit." |

"Is the model's passage a usable card for this need?" `ld-017`: Yes. `pf-024`: Yes.

So 3 cards as they are, 5 after light trimming and none refused. The held-out cards wait for the PM's go.

## The held-out recording stopped partway (2026-12-25)

**It stopped on its own $1.00 cap, with $0.43 spent. Nothing has been run since, and no held-out card has been scored.**

* **Saved:** 12 answers. `ld-007`, `ld-015`, `ld-019`, `pf-001` and `pf-003` are finished. `pf-014`'s first `card.select`
  answer is saved too: its rationale ran past 1,000 characters, so it needs a repair.
* **Not asked:** `pf-014`'s repair and markup, and all of `pf-021`, `pf-035`, `policy-002` and `policy-005`.
* **Why:** the budget guard admits a call only when its worst case fits under the cap. `pf-014`'s article is 132,519
  characters, so its repair could have cost up to $0.69, and $0.57 was left. The session proposed the $1.00 cap from the
  expected cost and did not work out that worst case.

**The PM ruled A: continue the same recording** (2026-12-25). The 12 saved answers are reused as they are, `pf-014`'s refused
one included, and no card is scored before all ten are finished.

**The cap for the rest is $2.00.** The guard's own pricing was run on every call still to be made, repairs included, from
sizes alone. "Needs" is that call's worst case plus what the calls before it are likely to have cost.

| Every call repaired, and cuts of up to | The most any call needs |
|---|---|
| 8,000 characters | $1.54 |
| 16,000 characters, about double the longest dev cut | $1.59 |
| The whole article, on every card | $2.34 |

So $1.25 could refuse a normal run. $2.00 could not: only whole-article cuts with every call repaired would pass it.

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
