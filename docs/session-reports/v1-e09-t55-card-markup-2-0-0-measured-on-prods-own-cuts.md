# Session report: v1-e09-t55-card-markup-2-0-0-measured-on-prods-own-cuts

| | |
|---|---|
| Task | `v1-e09-t55-card-markup-2-0-0-measured-on-prods-own-cuts` — card.markup 2.0.0 is measured on the cuts prod makes today, and the coach reads the underlining before any pin |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t55-card-markup-2-0-0-measured-on-prods-own-cuts.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t55-card-markup-2-0-0-measured-on-prods-own-cuts.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t55-card-markup-2-0-0-measured-on-prods-own-cuts` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Nothing is recorded yet.** The rule is committed, the saved answers that can be reused are counted, and the cap is set
from the budget guard's own worst case. The PM gave the go on 2026-12-25, and the
operator records.

## The rule, before any recording

It is [`tests/evals/card_spans/prods_cuts_rule.py`](../../tests/evals/card_spans/prods_cuts_rule.py), first committed in
`64361f3`. A pin needs all three, in this order:

1. **The gate.** `compare_evals.py compare` against the report `main` promotes (`v1-e09-t48`'s), under `main`'s thresholds,
   passes on all 30 cards. If it fails, nothing moves and the coach is not asked.
2. **The coach's reading,** on a page of dev cards kept outside the repository. A fixed rule chooses the cards: every dev card
   with every word underlined, the three longest dev cuts (`pf-033`, `ld-017`, `pf-027`), and in each event the most
   underlined card and the one nearest the median. A no from the coach means nothing moves.
3. **The PM's ruling,** after both.

Every card with every word underlined is named before the coach answers, a held-out one by its id alone. That does not fail
the gate, and no card is refused or shortened for it. A report whose cuts or selection scores are not the baseline's is refused.

## What is reused, and what is left to ask

Counted offline on copies of the saved answers, with a stand-in for the model.

| | Needed | Reused | Left to ask |
|---|---|---|---|
| `card.select` 1.1.0, first answers | 30 | 30, from `v1-e09-t48` | 0 |
| `card.select` 1.1.0, repairs | 6 | 6, from `v1-e09-t48` | 0 |
| `card.markup` 2.0.0, first answers | 30 | 2, from `v1-e09-t49` (`ld-015`, `ld-019`) | 28 |
| `card.markup` 2.0.0, repairs | Not known before the run | 0 | 0 to 28 |

**On 11 more cards `v1-e09-t49` marked up the same cut, but with another tag.** `card.markup` is sent the tag that
`card.select` wrote, and 1.1.1 worded it differently from 1.1.0. So those answers are to another question, and a cassette's
key covers the tag. The command asks these 11 again, on prod's own tags.

**The PM ruled A on 2026-12-25: ask them again.** Another tag is another question, not a second sample. Only identical requests
are reused: the 36 `card.select` answers and the 2 `card.markup` ones.

## The worst case, and the cap

**The PM approved the $4.50 cap on 2026-12-25,** for one sample: 28 first calls and their repairs. Its command
stops before the first call unless the day and the month to date each have $4.50 left. If
it stops partway, the operator pastes the output before anything runs again, and the saved answers are kept.

**The operator raised dev's $10 daily limit to $20 for this one command** (2026-12-25), so it may run that day. The PM had set
2026-12-26 or later because the month-to-date allowance is tight. That allowance is unchanged, and the command still checks it.

**The cap is $4.50. The expected cost is $0.80 to $1.00.** The guard admits a call only when what is spent plus that call's
worst case fits under the cap. Its worst case is the route's full 16,384 output tokens plus the call's size. "Needs" is the
most any call needs at the moment it is asked, on top of what the calls before it cost.

| If | The run costs | It needs a cap of |
|---|---|---|
| No answer needs a repair, and answers are of the usual length (860 tokens) | $0.81 | $1.04 |
| All 28 need a repair, at the usual length | $1.92 | $2.17 |
| All 28 need a repair, and every answer is as long as `v1-e09-t49`'s longest (1,586 tokens) | $2.54 | $2.79 |
| All 28 need a repair, and every answer is twice that long | $3.88 | $4.10 |
| Every answer and every repair runs to the route's limit | $14.97 | $15.00 |

* **$4.50 covers the first four.** Only runaway answers on most of the cards reach it. In `v1-e09-t49`, 3 of 30 markups needed a repair.
* **No cap covers the last.** It is over dev's $10 daily limit.
* **The guard's worst cases add up to $15.94:** $7.46 for the 28 first calls and $8.48 for their repairs. The largest single one is
  $0.365, `pf-021`'s repair.

The guard's worst case for each call, repairs sized with ten long problems each:

| Card | Split | `v1-e09-t49`'s answer | First call | Its repair |
|---|---|---|---|---|
| `ld-003` | dev | Same cut, another tag | $0.252 | $0.288 |
| `ld-006` | dev | Another cut | $0.261 | $0.297 |
| `ld-007` | held-out | Same cut, another tag | $0.262 | $0.298 |
| `ld-009` | dev | Same cut, another tag | $0.257 | $0.293 |
| `ld-013` | dev | Same cut, another tag | $0.253 | $0.290 |
| `ld-015` | held-out | Reused | | |
| `ld-016` | dev | Another cut | $0.249 | $0.286 |
| `ld-017` | dev | Another cut | $0.316 | $0.353 |
| `ld-019` | held-out | Reused | | |
| `pf-001` | held-out | Another cut | $0.269 | $0.306 |
| `pf-003` | held-out | Same cut, another tag | $0.251 | $0.287 |
| `pf-004` | dev | Another cut | $0.258 | $0.294 |
| `pf-008` | dev | Another cut | $0.252 | $0.288 |
| `pf-010` | dev | Another cut | $0.250 | $0.286 |
| `pf-011` | dev | Same cut, another tag | $0.259 | $0.296 |
| `pf-014` | held-out | Another cut | $0.263 | $0.299 |
| `pf-021` | held-out | Same cut, another tag | $0.329 | $0.365 |
| `pf-022` | dev | Another cut | $0.249 | $0.285 |
| `pf-024` | dev | Another cut | $0.276 | $0.313 |
| `pf-026` | dev | Another cut | $0.262 | $0.298 |
| `pf-027` | dev | Another cut | $0.307 | $0.343 |
| `pf-033` | dev | Another cut | $0.328 | $0.364 |
| `pf-035` | held-out | Same cut, another tag | $0.264 | $0.300 |
| `policy-002`, `policy-016` | held-out | Another cut | $0.282 | $0.318 |
| `policy-003` | dev | Same cut, another tag | $0.263 | $0.299 |
| `policy-005` | held-out | Another cut | $0.251 | $0.287 |
| `policy-006` | dev | Same cut, another tag | $0.252 | $0.289 |
| `policy-011` | dev | Another cut | $0.251 | $0.287 |
| `policy-014` | dev | Same cut, another tag | $0.249 | $0.285 |
| `policy-015` | dev | Another cut | $0.250 | $0.286 |

**The command was rehearsed offline** with the stand-in: it reused 38 answers, asked for 28, and the replay's cuts and selection
scores equalled the baseline's on all 30 cards.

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

* **"The very same cut" is read as the very same request** (the PM's ruling, 2026-12-25). The spec reuses `v1-e09-t49`'s answer
  wherever it marked up the same cut. On 11 cards the cut is the same and the tag sent with it is not, so they are asked again.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **Dev's $10 daily limit.** The operator wants development to always override it (2026-12-25). It is pinned at $10 in
  `config/profiles/dev.toml`, by a test and in `docs/process/branching-and-environments.md`, so changing it is a task of its own.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
