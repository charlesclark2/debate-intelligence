# Session report: v1-e09-t38-a-refused-cards-selection-is-scored

| | |
|---|---|
| Task | `v1-e09-t38-a-refused-cards-selection-is-scored` — The selection of a card that card.markup refused is scored too |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t38-a-refused-cards-selection-is-scored.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t38-a-refused-cards-selection-is-scored.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t38-a-refused-cards-selection-is-scored` |
| Session status | COMPLETE |

## Summary

**A card whose markup was refused now has its selection scored, in its own row and in a second selection mean.** Today's
metrics keep their values: such a card still scores 0 in them and still counts as refused. The new figure is
`selection_before_markup`, shown as "Selection F1 before markup". A report made before today has none, still replays
unedited, and is never counted as a 0. No rule and no gate reads it.

All three criteria pass and the Goal is Succeeded. The operator's offline replay ran on 2026-12-28: on card.select 1.4.0,
Sonnet 5.6 against 5.5 on held-out goes from -0.014 to -0.038, and it still does not resolve. Only v1-e09-t36's comparisons
on 1.4.0 could be replayed: five of its eight reports, card.select 1.2.0's, stopped replaying at v1-e09-t43. There is [one question for the PM](#question-for-the-pm).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-refused-cards-selection-is-scored` | DONE | Its acceptance command passes. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a card refused by card.markup is scored in its row and in the second mean, one refused by card.select scores 0 in both, and today's metrics are unchanged; red first | PASS | `tests/evals/card_spans/test_refused_card_selection.py`: `11 failed` before the code, `11 passed` with it. The refused card scores 128/181 in its row and 0.854 in the second mean, with 0 and 0.500 in today's |
| ac2: every committed report that replayed still does, unedited, and the new mean is paired only when both reports have it | PASS | By tests: an older report replays with its bytes unchanged; a figure that differs, or is missing from one row, exits 2; the comparison is tried new with new, old with new and new with old. The 85 committed reports' replay states are pinned by the existing tests, unchanged. Two committed reports of dev cards were also replayed from the saved answers and reproduced (version 2's Sonnet 5.6 sample 4, and dev's state on version 3, sample 4). `git diff --stat origin/dev -- tests/evals/baselines` prints nothing |
| ac3: docs/data gives v1-e09-t36's selection differences on both means, from an offline replay | PASS | The operator ran the block on 2026-12-28: six replays `exit=0`, `committed reports changed: 0`, and [the figures](#the-reading-2026-12-28). They are in [card-select-sonnet-5-6.md](../data/card-select-sonnet-5-6.md#with-a-refused-cards-selection-scored-v1-e09-t38), which names the two 1.2.0 dev rows that cannot be read |
| Node: `uv run pytest tests/evals/card_spans tests/scripts -k "card_span or refused"` | PASS | `1458 passed in 40.03s`, 8 workers |

Other checks:

| Check | Result |
|---|---|
| The affected set: `hard_stop.py 600 affected_tests.py --run --slow` | 125 of 985 test files: `3813 passed in 235.78s`, then its slow tests, `1 passed`; exit 0. Left to the pull request's CI: 3 files, 9 tests, in `tests/smoke` and `bucket_mode`; this task changed none of them. Only this report changed afterwards. dev has moved since only by a refresh of ROADMAP.md and docs/README.md, so there was no sync |
| `ruff check .`, `ruff format --check .` | clean |
| `pyright` (whole project) | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept, 0 broken; handlers OK |
| `validate_specs.py`, `docs_index.py --check-descriptions`, `check_links.py`, `check_command_blocks.py` | OK |

### Planted breaks

Each was made alone on the committed code and then restored. All 12 are caught.

| Break | Caught by |
|---|---|
| Every refused card's own selection scores 0 | 3 tests |
| The selection of an answer that does not support its need is scored | 1 |
| The selection is scored as answered, before its moves and the second question | 3 |
| Today's counts take the refused card's selection | 3 |
| An older report's missing figure is a difference | 2 |
| The new figure is never compared in a replay | 3 |
| The second mean is always shown | 3 |
| A plain replay writes over an older report | 1 |
| A report is scored again into a folder inside the checkout | 1 |
| A report is scored again before it has reproduced | 4 |
| The comparison looks for the figure in the baseline alone | 1, as a crash |
| The comparison pairs today's F1 under the new name | 1 |

A thirteenth changed nothing that can be seen, and the code it touched was made simpler. The first run of the
inside-the-checkout break wrote one invented report into `tests/evals/baselines/card_spans/`. It was deleted, never
committed, and the test now uses a temporary folder.

## Files changed

* `tests/evals/card_spans/metrics.py`, `runner.py`, `report.py`: the figure, its mean, its place in the tables, and what
  a replay must reproduce.
* `scripts/run_card_span_eval.py`: the last line; an older report is compared without the figure and is not written
  over; `--score-again-into`.
* `scripts/compare_card_span_reports.py`: the new row with its interval, or one line naming the reports without it.
* `tests/evals/card_spans/test_refused_card_selection.py` (new), `invented_corpus.py` (an invented card whose markup is
  refused), `test_span_report.py` (its list of a row's keys has the new one).
* `docs/data/`: `card-select-sonnet-5-6.md` (the table), `card-span-paired-comparison.md` (what the row means),
  `card-span-committed-reports.md` (what older reports lack).

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 11 cases in 7 tests | 0 | about 7 in one process, 3 with 6 workers |

## Deviations from the spec

None.

## Decisions and assumptions

* **The name.** `selection_before_markup` says when the selection is scored: before markup could be refused. It stands
  beside `scores` and `macro`, never inside them, so nothing that reads today's metrics can pick it up.
* **Every row has it,** an accepted card's too, equal to that card's own scores. So its absence always means an older
  report.
* **Which cards it changes.** Those whose evidence was cut and whose markup was then refused. A refused card.select cuts
  no evidence and an unsupported need makes no card, so both score 0, as ruling 2 says.
* **`--score-again-into FOLDER` is new.** `--as-recorded` writes no report, and ac3 needs the two means of old reports.
  It writes only after the replay has reproduced the report, and only outside every checkout.
* **A plain replay refuses to write over a report without the figure.** Without that, running one again would have
  added the figure to a committed report. v1-e09-t62 and v1-e09-t70 guard their reports in the same way.
* **v1-e09-t17's three samples are in the block.** They are the baseline of v1-e09-t36's 1.4.0 comparison and hold all
  of its refused cards. Without them there is no difference to read.
* **Rows filled in without a replay.** Where neither report refused a card the two means are equal by definition, so
  1.2.0's held-out row comes from the committed reports.
* **Token-level selection F1 still gives a refused card 0.** The spec asks for the character-level figure only.

## Question for the PM

**Should the two dev rows for card.select 1.2.0 stay "not known"?** They compare Sonnet 5.5 with 5.6, and medium effort with
high. One report in each refused cards (`ld-016`; `ld-009` and `pf-008`) and no longer replays from dev.

* **A, recommended: leave them.** The ruling of 2026-12-22 rested on held-out cards, and 1.2.0's held-out row is known:
  no card was refused, so its -0.001 does not move.
* **B:** file a task that scores those three selections from the saved answers, without replaying the markup.

## Operator follow-ups

**The block ran on 2026-12-28; nothing is left to run.** It is kept as the record.

### The reading, 2026-12-28

| card.select 1.4.0 | Cards | Selection F1: difference (95% interval) | Before markup: difference (95% interval) |
|---|---|---|---|
| Held-out, 5.5 → 5.6 at high | 10 | 0.563 → 0.549: -0.014 (-0.075 to +0.045) | 0.588 → 0.549: -0.038 (-0.122 to +0.038) |
| Dev, 5.5 → 5.6 at high | 20 | 0.674 → 0.670: -0.003 (-0.167 to +0.155) | 0.706 → 0.670: -0.036 (-0.211 to +0.131) |
| All, 5.5 → 5.6 at high | 30 | 0.637 → 0.630: -0.007 (-0.116 to +0.099) | 0.667 → 0.630: -0.037 (-0.154 to +0.076) |
| Dev, 5.6 at medium → high | 20 | 0.633 → 0.670: +0.037 (+0.001 to +0.100) | the same |

Today's column equals v1-e09-t36's committed figures. Each replay also printed its recording's cost and lines saying
`structured output failed validation`: those are the recorded answers read again, and nothing was spent.

### The block

**One block, offline: no model call, no AWS session, nothing recorded.** It replays six committed reports from the
answers saved on the Mac, writes them scored again to a new folder
`~/.debate-intelligence/t38-scored-again-<date>-<time>`, and prints four comparisons on both means. Expect under a minute.
If this worktree is gone by then, run it from any checkout that has this task by changing the first line.

```zsh
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t38-a-refused-cards-selection-is-scored
cd ${W}
R=${W}/tests/evals/baselines/card_spans
A=${HOME}/.debate-intelligence
T=${A}/t38-scored-again-$(date +%Y%m%d-%H%M%S)
S=card.select-1.4.0+card.markup-1.1.0__claude-sonnet
H=+anthropic.claude-sonnet-4-6
t38_replay() {
  uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode replay --as-recorded "${R}/${1}.json" --cassettes "${A}/${2}/cassettes" --detail "${T}/detail" --score-again-into "${T}/reports" | grep -E 'macro over|does not reproduce'
  echo "replay of ${2} exit=${pipestatus[1]}"
}
t38_compare() {
  echo "== ${1}"
  shift
  uv run --frozen --project ${W} ${W}/scripts/compare_card_span_reports.py "$@" | grep -E '^\| (Metric|Selection F1)|is not compared'
}
t38_replay "${S}-5-5@high${H}__sample-1" t17-type-guidance-synced/guided-sample-1
t38_replay "${S}-5-5@high${H}__sample-2" t17-type-guidance-synced/guided-sample-2
t38_replay "${S}-5-5@high${H}__sample-3" t17-type-guidance-synced/guided-sample-3
t38_replay "${S}-5-6@high${H}__held-out" t36-select-sonnet-5-6/held-out-1.4.0-sonnet-5-6
t38_replay "${S}-5-6@high${H}__dev" t36-select-sonnet-5-6/dev-1.4.0-sonnet-5-6-high
t38_replay "${S}-5-6${H}__dev" t36-select-sonnet-5-6/dev-1.4.0-sonnet-5-6-medium
N=${T}/reports
B=(--baseline "${N}/${S}-5-5@high${H}__sample-1.json" --baseline "${N}/${S}-5-5@high${H}__sample-2.json" --baseline "${N}/${S}-5-5@high${H}__sample-3.json")
t38_compare "held-out: Sonnet 5.6 at high against 5.5" --split held-out "${B[@]}" --candidate "${N}/${S}-5-6@high${H}__held-out.json"
t38_compare "dev: Sonnet 5.6 at high against 5.5" --split dev "${B[@]}" --candidate "${N}/${S}-5-6@high${H}__dev.json"
t38_compare "all 30: Sonnet 5.6 at high against 5.5" "${B[@]}" --candidate "${N}/${S}-5-6@high${H}__dev.json" --candidate "${N}/${S}-5-6@high${H}__held-out.json"
t38_compare "dev: Sonnet 5.6 at high against medium" --split dev --baseline "${N}/${S}-5-6${H}__dev.json" --candidate "${N}/${S}-5-6@high${H}__dev.json"
echo "committed reports changed: $(git -C ${W} status --porcelain -- tests/evals/baselines | wc -l | tr -d ' ')"
```

**Success:** six lines ending `exit=0`; four comparisons, each with a `Selection F1` row and a `Selection F1 before markup`
row; and `committed reports changed: 0`. Paste back everything printed.

* `exit=2`: that report did not replay, and the line above says why. The comparisons that need it then stop as well.
  Paste it. Record nothing, even if the message says "record them first".
* **Held-out cards:** nothing of them is printed, only means over the split.

**Not in the block:** the five reports of v1-e09-t36 that no longer replay, because their cuts were several passages
(v1-e09-t43). All are card.select 1.2.0 with card.markup 1.1.0:

* Sonnet 5.6 at medium, dev
* Sonnet 5.6 at high, dev
* Sonnet 5.6 at high, held-out
* Sonnet 5.5 at high, dev, sample 4
* Sonnet 5.5 at high, held-out, sample 4

**How the block was tried.** The text above ran in an interactive zsh on six made-up older reports with the real names,
their first line pointing at a made-up checkout, `HOME` at an empty folder, and `uv` replaced by a stand-in that adds the
made-up cards' folders. All six replays exited 0, both means printed, and no report changed. With one report altered
and one folder of answers missing, those two said `exit=2`, and the last line counted the altered report.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete.

* **What I checked:** I read the change, and ran 2,351 related tests (evals, card span scripts, specs, docs) on this branch joined with today's dev and with `v1-e09-t91`. 2,344 passed. The other 7 are tests of the deploy scripts, which this task does not touch; they fail in my container on dev too, and CI runs them. I planted five faults and the tests caught each one. No committed report changed, and no rule or gate reads the new figure.
* **The new option, `--score-again-into`:** accepted. It writes only after a replay reproduces its report, and only outside every checkout.
* **The reading:** it closes ac3. I read its figures in the report and did not run the replay again. No difference between Sonnet 5.5 and 5.6 is resolved on either mean, so the ruling of 2026-12-22 stands and dev stays on Sonnet 5.5. The one interval that doesn't hold 0, Sonnet 5.6 at medium against high effort on dev, compares two efforts of a model we don't use, and changes nothing.

**Ruling on the question:** A. The two dev rows for `card.select` 1.2.0 stay "not known". Its held-out row is known, and no open decision reads the others.

**Before the merge:** CI must be green. It runs `tests/smoke` and `bucket_mode`.
