# Session report: v1-e09-t48-prods-baseline-on-golden-set-version-2

| | |
|---|---|
| Task | `v1-e09-t48-prods-baseline-on-golden-set-version-2` — Prod's baseline is recorded on version 2 of the golden set and promoted by itself |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t48-prods-baseline-on-golden-set-version-2.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t48-prods-baseline-on-golden-set-version-2.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t48-prods-baseline-on-golden-set-version-2` |
| Session status | IN PROGRESS: recorded, replayed and named. Waiting for the PM's ruling on the event floors <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Prod's card prompts are measured on version 2 of the golden set, and `config/promoted.yaml` names the report.** All
30 cards, one sample, `card.select` and `card.markup` 1.1.0 on Sonnet 4.6 on Bedrock, for **$1.78**. No card was refused,
missing or unsupported. No card pin, route, repair prompt or prompt changed.

* **First for the PM:** the event floors, [below](#question-for-the-pm-the-event-floors). `config/eval_thresholds.yaml` is
  untouched until the ruling.
* **The gate already passes this branch as a baseline-only promotion**, run locally against `main`.

## The recording

| | Version 2, 2026-12-25 | Version 1's promoted report |
|---|---|---|
| Cost | $1.78 | $2.04 |
| Calls, repairs | 73, 13 | 72, 12 |
| Refused, unsupported | 0, 0 | 0, 0 |
| Cuts that named several passages | 12 of 30 | 16 of 30 |
| Of those, grew by more than 3,000 characters when joined | 6 | not joined when recorded |
| Share of a cut underlined, mean per card | 0.365 | 0.540 |
| Share the coach underlines of the coach's own cuts | 0.379 | 0.380 |

The two columns are not a comparison of quality: the cards differ, and version 1's cuts were not joined.

* **The six that grew most:** `pf-021` 16,779 characters, `pf-033` 15,211, `ld-017` 10,472, `pf-027` 10,092, `policy-002`
  5,470 and `pf-024` 5,195. The other six grew by 38 to 2,705.
* **Underlining is about as dense as the coach's, but not in the same places.** Underline recall is 0.356 and precision 0.467
  over the 30 cards.
* The passages were counted from the saved `card.select` answers before the join, the last answer the guard accepted
  for each card.

## Question for the PM: the event floors

The rule is the baseline less 5 points, rounded down.

| Event | Cards | Selection F1 | Floor | Underline recall | Floor |
|---|---|---|---|---|---|
| Policy | 7 | 0.667 | **0.61** | 0.414 | **0.36** |
| LD | 9 | 0.718 | **0.66** | 0.364 | **0.31** |
| PF | 14 | 0.465 | **0.41** | 0.321 | **0.27** |

**The LD selection floor is inside the spread between recordings.** `card.select` 1.4.0 with `card.markup` 1.1.0 was
recorded three times on version 2, and scored 0.707, 0.721 and 0.596 on LD. The third would fail 0.66. Every other event
figure passes, in all seven committed version 2 reports of split `all`: this one, those three, and three with
`card.markup` 2.0.0.

* **A (recommended). The six floors as the rule gives them.** The gate is meant to refuse too often, not too seldom.
  The cost: a sound candidate can fail on one LD recording, and it is not recorded again in the hope of passing.
* **B. The same, with LD selection F1 at 0.59.** All seven committed reports would pass. It departs from the rule, and the
  figure is chosen to fit reports already seen.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prods-baseline-on-golden-set-version-2` | In progress | The report is in. The floors wait for the PM, the promotion for the operator |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 the report is committed and named | PASS | The replay and an `--as-recorded` replay both reproduce it, exit 0. Every string in it is an ID, enum, digest, version or date. Figures above |
| ac2 the PM's floors | NOT RUN | Proposed above; waits for the ruling |
| ac3 the gate passes, and the report and floors are on `main` | NOT RUN | The operator's promotion. Preview: `compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD` → pass, "A baseline-only promotion" |
| Node: `tests/scripts/test_compare_evals.py` | PASS | In a run of the card span, gate, manifest and routing tests: 996 passed |

## Files changed

* **`tests/evals/baselines/card_spans`:** the report and its Markdown.
* **`config/promoted.yaml`:** `golden_evaluation.report` and the comment about it. No pin.
* **Tests that pin the promoted report or list the committed ones:** `test_card_span_runner.py`, `test_dev_routing.py`,
  `test_promotion_manifest.py`, `test_compare_evals_golden_versions.py`.
* **Documents:** the promotion runbook, `card-span-committed-reports.md`, `golden-set-versions.md`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 (the parametrized checks of committed reports take in one more) | 0 | under 1 |

## Deviations from the spec

1. **Four test files outside the spec's packages.** They pin which report is promoted and list every committed one, so they
   fail when the report is named. `test_dev_routing.py` no longer checks that the version 1 report is the promoted one:
   its rule was made on that report, and `test_promotion_manifest.py` holds the promoted name.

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
