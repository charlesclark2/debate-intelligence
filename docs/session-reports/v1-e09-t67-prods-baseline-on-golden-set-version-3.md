# Session report: v1-e09-t67-prods-baseline-on-golden-set-version-3

| | |
|---|---|
| Task | `v1-e09-t67-prods-baseline-on-golden-set-version-3` — Prod's baseline and event floors move to version 3 of the golden set |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t67-prods-baseline-on-golden-set-version-3.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t67-prods-baseline-on-golden-set-version-3.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t67-prods-baseline-on-golden-set-version-3` |
| Session status | PARTIAL: the session's work is done. ac3 needs the operator's promotion, so the phase stays InProgress <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Prod's baseline and event floors are version 3's on this branch.** `config/promoted.yaml` names sample 1 of `v1-e09-t39`'s
recording of prod's state on all 41 cases, and `config/eval_thresholds.yaml` holds the six floors the PM ruled on 2026-12-26.
No pin, route, prompt or committed report changed. No model was called and nothing was recorded.

* **The gate refuses this branch only for want of the `coach-approved` label,** because `prompts/card/mark_again.md` is on dev
  and not on `main`. Run again as if the label were there, it passes as a baseline-only promotion ([below](#the-gate-against-main)).
* **What is open is ac3,** the promotion to `main`. Until it merges, `dev` must take no card prompt, pin or route.

## What was checked first

| Condition | Result |
|---|---|
| `main` pins what dev pins, on the same prod route | Holds. `origin/main` (`f4318db`) and `origin/dev` (`06de26c`) both pin card.select 1.1.0, card.markup 2.0.0 and model.repair 1.0.0, on Sonnet 4.6 at 16,384 tokens. `config/model_routing.prod.yaml` is the same file in both |
| Version 3 is current on dev, with 41 cases and no `ld-025` | Holds. `split.json` lists 41 cases, and names `ld-025` only in the text of its rule |
| Sample 1 is on dev and complete | Holds. 41 cases in 40 rows (`policy-002` and `policy-016` are one card), split `all`, none refused, 0 unsupported characters |

## The floors, worked out again

From sample 1's own figures: each event's mean per card over both splits, less 5 points, rounded down. **None differs from the ruling.**

| Event | Cards | Selection F1 | Floor | Underline recall | Floor |
|---|---|---|---|---|---|
| Policy | 12 | 0.7314 | **0.68** | 0.5727 | **0.52** |
| LD | 14 | 0.7596 | **0.70** | 0.5895 | **0.53** |
| PF | 14 | 0.5554 | **0.50** | 0.5390 | **0.48** |

## The gate against main

Run on `1744964`, which holds every change but this report, against `origin/main` at `f4318db`:

```bash
uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD
```

**With no label: FAIL, exit 1, for one reason.** Its summary, less the list of changed paths and the table of figures shown and not gated:

> **Prompt promotion: FAIL**
>
> Failed:
> * this diff changes `config/eval_thresholds.yaml` and a card prompt or complex_reasoning's model; that needs the coach's approval, the `coach-approved` label, which Charlie applies
>
> The thresholds are main's.
>
> **Card selection** (complex_reasoning): card.select 1.1.0, card.markup 2.0.0 on `anthropic.claude-sonnet-4-6` at max_tokens 16384; main promotes card.select 1.1.0, card.markup 2.0.0 on `anthropic.claude-sonnet-4-6` at max_tokens 16384.
> Candidate: `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3__explanations-shortened__sample-1.json`, matched.
>
> A baseline-only promotion: main's baseline moves from `…__golden-2__explanations-shortened.json`, scored on version 2 of the golden set, to `…__golden-3__explanations-shortened__sample-1.json`, on version 3, because the golden set has a new version. main and the head promote the same card pins, routes, providers, efforts and repair prompt, and the new report scores every card with none refused.
>
> Gated rules: unsupported text rate 0.000, and 0 unsupported cards in the run, on all, on dev and on held-out: all pass.
>
> No old figure is shown: the two reports were scored on different cards, so they are not compared. main's floors are version 2's, so none is applied; a card change waits for floors of version 3.

The one file under `prompts/card` that differs from `main` is `mark_again.md`. The prod route does not differ.

**As if the label were there** (`--labels-json '["coach-approved"]'`): **pass, exit 0.** The same baseline-only text, and in place of
the failure: "`config/eval_thresholds.yaml` and a card prompt or model changed together; the pull request carries `coach-approved`."

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prods-baseline-on-golden-set-version-3` | In progress | The report is named and the floors are in. The promotion is the operator's |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 `config/promoted.yaml` names sample 1 of prod's state on all 41 cases, and main's pins match it | PASS | The checks above. The gate says the report is "matched", and `test_promotion_manifest.py` holds the name |
| ac2 the six floors, `golden_set_version: 3`, who ruled and the date; the runbook says version 3, and its kritik sentence is corrected | PASS | `ruled: {by: the PM, date: 2026-12-26}`. Two tests hold the figures, the version and the ruling. The runbook says that version 3 has one kritik case, `ld-020`, on dev and none held-out |
| ac3 the gate passes as a baseline-only promotion, and the report and floors are on `main` | NOT RUN | It is the operator's promotion, after this branch merges. The preview above passes with the label |
| Node: `tests/scripts -k compare_evals` | PASS | Its three files with `test_promotion_manifest.py`: 285 passed |

**Other checks**

| Check | Result |
|---|---|
| Affected set, `affected_tests.py --run --slow`, once | 250 test files: 8,062 passed in 302 s, then its 1 slow test passed. Exit 0 |
| `test_card_span_runner.py` | 344 passed |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports` | clean; 0 errors; 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |

**Left to CI:** 41 files, 331 tests: `tests/smoke` and the CLI's `bucket_mode`. This branch changes no file in either.

**The changed tests fail when they should.** Before the edits, the new config failed exactly four tests, the ones that pinned the old
report or floors. In a copy of the commit I then broke the config four ways, and each was caught:

| Break | Tests that failed |
|---|---|
| LD's selection floor put back to 0.66 | 2 |
| The floors marked as version 2's | 2 |
| The version 2 report named again | 1 of the 3 run; `test_promotion_manifest.py`, not run in the copy, also pins the name |
| PF's selection floor put above the baseline, at 0.56 | 2 |

## Files changed

* **`config/promoted.yaml`:** `golden_evaluation.report` and the comment about it. No pin.
* **`config/eval_thresholds.yaml`:** the six floors, their golden set version, the ruling and the comment. No other threshold.
* **Tests that pin the promoted report or the floors:** `test_compare_evals.py`, `test_compare_evals_golden_versions.py` and
  `test_promotion_manifest.py`. In `test_card_span_runner.py` only two comments changed.
* **Documents:** the promotion runbook, `golden-set-versions.md` and `card-span-committed-reports.md`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

Four tests moved to version 3, and two of them have new names. **The one that shows a report failing on LD uses a made-up report,** 0.69 on LD's
selection F1 with every other figure at its floor. All three committed version 3 reports on all cards meet every floor, so none could show it.

## Deviations from the spec

None.

## Decisions and assumptions

* **The runbook's risk note on LD is reworded.** It said LD's floor was close, which was measured on version 2. It now gives that
  spread as version 2's, keeps the rule for a candidate that fails on LD alone, and adds that the 2-point rule can fail by chance too.
* **Three other places in the runbook spoke of version 2 as current** and were brought up to date: the order of the next card
  promotions, what a typed pin waits for, and the weight of one held-out card (one of 13 now, so 2 points is one card losing 0.26).

## Operator follow-ups

1. **Merge this into `dev`, marked partial.** ac3 cannot pass before the promotion.
2. **Until the promotion to `main` has merged, these must not merge into `dev`:**
   * **any card prompt:** a new or changed file under `prompts/card`, pinned or not;
   * **any card pin,** typed pins included, or a change to the repair prompt. `v1-e09-t68`, which pins `v1-e09-t58`'s second question for prod, is one;
   * **any card route** in `config/model_routing.prod.yaml`.
3. **Then the promotion to `main`,** by [dev-to-main-promotion.md](../runbooks/dev-to-main-promotion.md), not on a Wednesday. It needs the
   `coach-approved` label, unless another promotion has taken `mark_again.md` to `main` first. Only Charlie applies it, once the coach has agreed.
   The `prompt-promotion` summary should say "A baseline-only promotion", to the `__golden-3__explanations-shortened__sample-1` report.
4. **After it,** ac3 is met and the Goal can be set to `Succeeded`.

## Follow-up work

* **The runbook's typed recording still quotes version 2's cost,** about $2 for 30 cards. Version 3 has 40 cards, and prod's state
  costs about $2.37 for them. It is for whoever next records a typed version (`v1-e09-v1-quality-pilot`).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, partial. Read at `81b5954`. Only ac3, the promotion to `main`, is open, and it is the operator's.

* **The baseline is the right report.** `config/promoted.yaml` names sample 1 of `v1-e09-t39`'s recording of prod's state, the sample fixed before any score was seen. It holds all 41 cases in 40 rows, with none refused and no unsupported text, and it was made with the rule for long explanations. No pin, route, prompt or committed report changed.
* **The six floors are right.** I worked them out again from the report: each event's mean less 5 points, rounded down. They are the ones ruled on 2026-12-26.
* **The gate against `main` at `f4318db`,** run on this branch alone and again with dev at `1615d0b` merged in: it fails with no label, only for want of `coach-approved`, and passes with it as a baseline-only promotion. The label is needed because `mark_again.md` (`v1-e09-t58`) is on dev and not yet on `main`.
* **The tests:** the gate's tests and the promotion manifest's, 267, pass with that dev merged in. The made-up report under LD's floor is a fair replacement, because every committed version 3 report of all cards meets the floors.
* **Until the promotion has merged,** nothing that adds or changes a card prompt, a card pin or a card route may merge into `dev`.
* **CI must cover** `tests/smoke` and the CLI's `bucket_mode`, and be green before the merge.
