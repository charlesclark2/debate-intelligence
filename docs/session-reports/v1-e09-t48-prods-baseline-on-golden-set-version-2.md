# Session report: v1-e09-t48-prods-baseline-on-golden-set-version-2

| | |
|---|---|
| Task | `v1-e09-t48-prods-baseline-on-golden-set-version-2` — Prod's baseline is recorded on version 2 of the golden set and promoted by itself |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t48-prods-baseline-on-golden-set-version-2.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t48-prods-baseline-on-golden-set-version-2.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t48-prods-baseline-on-golden-set-version-2` |
| Session status | PARTIAL: the session's work is done. ac3 needs the operator's promotion, so the phase stays InProgress <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Prod's card prompts are measured on version 2 of the golden set, and `config/promoted.yaml` names the report.** All
30 cards, one sample, `card.select` and `card.markup` 1.1.0 on Sonnet 4.6 on Bedrock, for **$1.78**. No card was refused,
missing or unsupported. No card pin, route, repair prompt or prompt changed.

* **The event floors are version 2's,** by the PM's ruling of 2026-12-25: the baseline less 5 points, rounded down.
* **What is open is ac3,** the promotion to `main`. Run locally, the gate passes this branch as a baseline-only promotion
  with the `coach-approved` label, and fails without it, as the spec expects.
* **Look at this first:** LD's selection floor is close enough that a sound candidate can fail on it
  ([below](#the-event-floors-and-the-ld-risk)).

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

## The event floors, and the LD risk

**Ruled A (PM, 2026-12-25):** the six floors as the existing rule gives them.

| Event | Cards | Selection F1 | Floor | Underline recall | Floor |
|---|---|---|---|---|---|
| Policy | 7 | 0.667 | **0.61** | 0.414 | **0.36** |
| LD | 9 | 0.718 | **0.66** | 0.364 | **0.31** |
| PF | 14 | 0.465 | **0.41** | 0.321 | **0.27** |

**The risk: LD's selection floor is inside the spread between recordings.** `card.select` 1.4.0 with `card.markup` 1.1.0
was recorded three times on version 2, and scored **0.707, 0.721 and 0.596** on LD. The third is under 0.66. Every other
event figure passes, in all seven committed version 2 reports of split `all`: this one, those three, and three with
`card.markup` 2.0.0.

* **A candidate that fails on LD alone comes to the PM with its per-card scores.** It is not recorded again in the hope of
  passing, and no floor is lowered to fit it. The runbook now says so.
* **B, LD selection F1 at 0.59, was refused:** it fits a floor to reports already seen.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prods-baseline-on-golden-set-version-2` | In progress | The report and the ruled floors are in. The promotion is the operator's |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 the report is committed and named | PASS | The replay and an `--as-recorded` replay both reproduce it, exit 0. Every string in it is an ID, enum, digest, version or date. Figures above |
| ac2 the PM's floors | PASS | `config/eval_thresholds.yaml`: `golden_set_version: 2`, `ruled: {by: the PM, date: 2026-12-25}`, the six figures. Two tests hold them |
| ac3 the gate passes, and the report and floors are on `main` | NOT RUN | It is the operator's promotion, after this branch merges. Preview against `main`: `compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD` → fails for the missing label alone; with `--labels-json '["coach-approved"]'` → pass, "A baseline-only promotion" |
| Node: `tests/scripts/test_compare_evals.py` | PASS | Run with the gate's two other test files: 203 passed |

**Other checks**

| Check | Result |
|---|---|
| Affected set, `--run --slow` | 264 files: `8564 passed, 2 xfailed in 317.78s`, then its 1 slow test passed. Exit 0. The 2 expected failures are the parser's, not this task's |
| `pyright`, whole project | 0 errors |
| `ruff check`, `ruff format --check` | clean |
| `lint-imports` | 24 kept, 0 broken |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |

**Left to CI:** `tests/smoke` and the CLI's `bucket_mode` tests. This branch changes no file in either.

## Files changed

* **`tests/evals/baselines/card_spans`:** the report and its Markdown.
* **`config/promoted.yaml`:** `golden_evaluation.report` and the comment about it. No pin.
* **`config/eval_thresholds.yaml`:** the floors, their golden set version and the ruling.
* **Tests that pin the promoted report, the floors or the list of committed reports:** `test_compare_evals.py`,
  `test_compare_evals_golden_versions.py`, `test_card_span_runner.py`, `test_dev_routing.py`, `test_promotion_manifest.py`.
* **Documents:** the promotion runbook, `card-span-committed-reports.md`, `golden-set-versions.md`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 1 | 1 | under 1 |

The one added replaces the one removed, which held version 1 reports to version 1's floors. It shows prod's baseline meeting
the new floors, and the 0.596 recording failing on LD selection alone.

## Deviations from the spec

1. **Five test files outside the spec's packages.** They pin which report is promoted and list every committed one, so they
   fail when the report is named, or they hold the floors. `test_dev_routing.py` no longer checks that the version 1
   report is the promoted one: its rule was made on that report, and `test_promotion_manifest.py` holds the promoted name.

## Decisions and assumptions

* **The coach's share is of the coach's own cuts.** Of the text the model selected, the coach underlined 0.325.
* **Version 1's report stays committed** as the record of what `v1-e09-t11` promoted.

## Operator follow-ups

1. **Merge this into `dev`, marked partial.** ac3 cannot pass before the promotion.
2. **Then the promotion to `main`,** by [dev-to-main-promotion.md](../runbooks/dev-to-main-promotion.md), not on a Wednesday:
   * `dev` must hold no change to a card pin, a prod card route or the repair prompt, and no typed pin. A baseline-only
     promotion with one is refused.
   * It needs the `coach-approved` label, because it carries new floors and `card.markup` files `main` does not have. Only
     Charlie applies it, once the coach has agreed.
   * The `prompt-promotion` summary should say "A baseline-only promotion", from the version 1 report to the
     `__golden-2` one.
3. **After it,** ac3 is met and the Goal can be set to `Succeeded`.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (partial)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:** Accepted as partial. ac1 and ac2 pass. ac3 is open until the promotion has put the report and the floors on `main`, so the phase stays `InProgress`. The branch was read. No test suite was run for this review.

* **The six floors are the ones ruled A on 2026-12-25,** and they follow from the committed report: each event's mean less 5 points, rounded down. The file names golden set version 2, the PM and the date.
* **`config/promoted.yaml` changes only the named report and its comment.** No pin, route or repair prompt changed.
* **The report is prod's state:** `card.select` and `card.markup` 1.1.0 on Sonnet 4.6 on Bedrock, 30 cards, one sample, $1.78, none refused or unsupported. It holds no card text and no source address.
* **The gate was run for this review** with these two files and the report on `dev` at `38c2324`, against `main` at `f325570`. It fails for the missing `coach-approved` label alone, and passes with it as a baseline-only promotion.
* **Until that promotion merges, `dev` takes no change to a card pin, a prod card route or the repair prompt, and no typed pin.** New card prompt files that nothing pins are allowed. The promotion now also carries `card.select` 1.5.0, unpinned, beside the `card.markup` files.
* **The LD risk is stated rightly.** Of the seven version 2 reports of split `all`, only the 0.596 recording falls under a floor, on LD selection alone. The runbook holds the rule: such a failure comes to the PM with its per-card scores, with no new recording and no lower floor.
* **The changes to the five test files were needed.** The check dropped from `test_dev_routing.py` tied a past ruling to whichever report is promoted. `test_promotion_manifest.py` still holds the promoted name, so nothing is lost.
* **Not checked:** the counts and lengths of the joined cuts and the underlined shares, which come from saved answers on the operator's Mac, and the test results. The pull request's `ci` must be green, `tests/smoke` and `bucket_mode` included.

## PM record, 2026-12-25: the promotion carried it, and the task is Succeeded

Added by the PM. Nothing above is changed, and this section is not a review. Dates are Chicago time.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac3: the gate passes as a baseline-only promotion, and the report and floors are on `main` | NOT RUN | PASS | #1131 merged into `main` as `d769ba4b`, from `dev` at `41d299eb` (`v1.2.0-dev.19`). `main` names the `__golden-2` report and holds the six floors with `golden_set_version: 2` |

* **The gate.** The merge step ran only with every check on the pull request green and the `coach-approved` label on
  it. The PM ran the same comparison again after the merge, `f325570` against `41d299eb` with the label: it passes, and
  compares no scores, because the two reports were scored on different versions of the golden set.
* **The label** was applied by Charlie, after the coach agreed to the new floors.
* **What changed for production's cards: nothing.** The pins, prod's routes and the repair prompt are the same as before.
