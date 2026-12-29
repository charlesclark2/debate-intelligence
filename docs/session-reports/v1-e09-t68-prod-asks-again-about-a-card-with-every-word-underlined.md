# Session report: v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined

| | |
|---|---|
| Task | `v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined` — Prod asks again about a card that comes back with every word underlined |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t68-prod-asks-again-about-a-card-with-every-word-underlined.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t68-prod-asks-again-about-a-card-with-every-word-underlined.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t68-prod-asks-again-about-a-card-with-every-word-underlined` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The gate passes, and `card.mark_again` 1.0.0 is pinned for prod.** Once this is on `main` and deployed, a card that comes back with
every word underlined is marked up once more by the same model, on the coach's command line and in the cut worker. Everything that moves
with the pin is in one commit, `fdee316`.

* **The pass is narrow, and it rests on one sample.** One held-out card decides it. Held-out underline recall falls 1.31 points, and it
  may fall 2.
* **Three of the 40 cards came back with every word underlined.** None does after the second question.
* **It costs `policy-022` more than it gives.** The card loses 21.5% of its underline recall, for 1.4 points of precision.
* **The gate's fault is mended.** The second question's answers are now expected from `card.markup`'s route.

No prod cut changes until the next promotion, and then a build or a deploy. No card text was opened: this report has ids and figures only.

## The verdict

| Rule that decides | Before | After | Change | Allowed | Result |
|---|---|---|---|---|---|
| Held-out underline recall | 0.668 | 0.655 | **-1.31 points** | -2 points | pass |
| Policy underline recall, all cards | 0.573 | 0.545 | -2.7 points | floor 0.52 | pass |
| LD underline recall, all cards | 0.589 | 0.584 | -0.5 points | floor 0.53 | pass |

Selection F1 does not move, because the second question changes only the underlining. PF has no card that was asked.

**How narrow it is.** `policy-022` is the only held-out card that was asked, so it carries the whole fall. It kept 78.5% of its underline
recall, and the gate needed 67.1%. `policy-015`, on dev, kept 60.6%. Had `policy-022` kept that share, the gate would have failed. By the
PM's ruling this one sample decides, and no other was made.

**The PM's message gave a fall of at most 1.96 points,** worked out from the printed figures. The report's own figure is 1.31.

## The three cards (ac2)

| Card | Split | Underlined share before | After | Kept |
|---|---|---|---|---|
| `ld-013` | dev | 100% | **48.0%** | the second answer |
| `policy-015` | dev | 100% | **38.9%** | the second answer, `v1-e09-t58`'s saved answer 1 |
| `policy-022` | held-out | 100% | **77.0%** | the second answer |

| Card | Underline recall | Underline precision | Highlight recall | Highlight precision | Read-aloud stretches covered |
|---|---|---|---|---|---|
| `ld-013` | 0.504 → 0.433 | 0.559 → 1.000 | 0.347 → 0.473 | 0.423 → 0.742 | 10 of 16 → 10 |
| `policy-015` | 0.399 → 0.242 | 0.545 → 0.848 | 0.280 → 0.226 | 0.734 → 0.704 | 6 of 14 → 6 |
| `policy-022` | **0.790 → 0.620** | **0.708 → 0.722** | 0.668 → 0.526 | 0.252 → 0.259 | **24 of 24 → 17** |

**What the underlining loses on `policy-022`.** The second answer took the underlining off 321 of the card's 1,394 characters. The coach had
underlined 212 of those 321, about two in three. Seven of the 24 stretches the coach reads aloud are no longer covered, which takes 80% of a stretch underlined. So on this
card the question takes away more of the right words than the wrong ones. On `ld-013` it did the reverse: everything it left underlined is
the coach's.

## The recording

The operator ran it on 2026-12-28, once, under the $1.15 cap. **Two questions were asked and 87 answers reused.** The report's run costs
$2.4223, against $2.3682 for the same sample without the question, so three second answers cost $0.054 in all. The two new ones were $0.040
of that.

The committed report is a byte-for-byte copy of the recorded one. It still replays from the saved answers after `dev` was merged in, with no
call: "this replay reproduces".

## The gate

```bash
uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD
```

**Pass, exit 0,** on `fdee316` against `main` at `754d35b`. In its own words:

> **Card selection** (complex_reasoning): card.select 1.1.0, card.markup 2.0.0, card.mark_again 1.0.0 on `anthropic.claude-sonnet-4-6` at
> max_tokens 16384; main promotes card.select 1.1.0, card.markup 2.0.0 on `anthropic.claude-sonnet-4-6` at max_tokens 16384.
> Candidate: […], matched. Baseline: […], read from main.

It used `main`'s thresholds, and no rule, floor or threshold changed. `compare`, against the report `main` names, gives this table:

**Gated rules**

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | 0.000 | 0.000 | +0.000 | <= 0 | pass |
| unsupported cards (run) | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | dev | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | held-out | overall | 0 | 0 | +0 | = 0 | pass |
| refused cards | all | overall | 0 | 0 | +0 | may not rise | pass |
| selection_f1 | held-out | overall | 0.728 | 0.728 | +0.000 | drop <= 0.020 (macro) | pass |
| underline_recall | held-out | overall | 0.668 | 0.655 | -0.013 | drop <= 0.020 (macro) | pass |
| selection_f1 | all | Policy | 0.731 | 0.731 | +0.000 | floor 0.68 (macro) | pass |
| underline_recall | all | Policy | 0.573 | 0.545 | -0.027 | floor 0.52 (macro) | pass |
| selection_f1 | all | LD | 0.760 | 0.760 | +0.000 | floor 0.70 (macro) | pass |
| underline_recall | all | LD | 0.589 | 0.584 | -0.005 | floor 0.53 (macro) | pass |
| selection_f1 | all | PF | 0.555 | 0.555 | +0.000 | floor 0.50 (macro) | pass |
| underline_recall | all | PF | 0.539 | 0.539 | +0.000 | floor 0.48 (macro) | pass |

**Shown, not gated (macro unless marked)**

| Metric | Split | Group | Baseline | Candidate | Change |
|---|---|---|---|---|---|
| selection_f1 | all | overall | 0.680 | 0.680 | +0.000 |
| underline_recall | all | overall | 0.567 | 0.557 | -0.010 |
| selection_precision | all | overall | 0.801 | 0.801 | +0.000 |
| underline_precision | all | overall | 0.474 | 0.493 | +0.019 |
| selection_f1 | all | Policy | 0.731 | 0.731 | +0.000 |
| underline_recall | all | Policy | 0.573 | 0.545 | -0.027 |
| selection_precision | all | Policy | 0.885 | 0.885 | +0.000 |
| underline_precision | all | Policy | 0.539 | 0.566 | +0.026 |
| selection_f1 | all | LD | 0.760 | 0.760 | +0.000 |
| underline_recall | all | LD | 0.589 | 0.584 | -0.005 |
| selection_precision | all | LD | 0.898 | 0.898 | +0.000 |
| underline_precision | all | LD | 0.492 | 0.524 | +0.032 |
| selection_f1 | all | PF | 0.555 | 0.555 | +0.000 |
| underline_recall | all | PF | 0.539 | 0.539 | +0.000 |
| selection_precision | all | PF | 0.633 | 0.633 | +0.000 |
| underline_precision | all | PF | 0.400 | 0.400 | +0.000 |
| read_text_completeness (pooled) | all | overall | 0.623 | 0.612 | -0.011 |
| selection_f1 | dev | overall | 0.657 | 0.657 | +0.000 |
| underline_recall | dev | overall | 0.518 | 0.510 | -0.008 |
| selection_precision | dev | overall | 0.814 | 0.814 | +0.000 |
| underline_precision | dev | overall | 0.448 | 0.475 | +0.028 |
| selection_f1 | dev | Policy | 0.683 | 0.683 | +0.000 |
| underline_recall | dev | Policy | 0.540 | 0.520 | -0.020 |
| selection_precision | dev | Policy | 0.902 | 0.902 | +0.000 |
| underline_precision | dev | Policy | 0.538 | 0.575 | +0.038 |
| selection_f1 | dev | LD | 0.791 | 0.791 | +0.000 |
| underline_recall | dev | LD | 0.541 | 0.534 | -0.007 |
| selection_precision | dev | LD | 0.938 | 0.938 | +0.000 |
| underline_precision | dev | LD | 0.458 | 0.503 | +0.044 |
| selection_f1 | dev | PF | 0.484 | 0.484 | +0.000 |
| underline_recall | dev | PF | 0.473 | 0.473 | +0.000 |
| selection_precision | dev | PF | 0.599 | 0.599 | +0.000 |
| underline_precision | dev | PF | 0.356 | 0.356 | +0.000 |
| read_text_completeness (pooled) | dev | overall | 0.592 | 0.592 | +0.000 |
| selection_f1 | held-out | overall | 0.728 | 0.728 | +0.000 |
| underline_recall | held-out | overall | 0.668 | 0.655 | -0.013 |
| selection_precision | held-out | overall | 0.774 | 0.774 | +0.000 |
| underline_precision | held-out | overall | 0.529 | 0.530 | +0.001 |
| selection_f1 | held-out | Policy | 0.828 | 0.828 | +0.000 |
| underline_recall | held-out | Policy | 0.639 | 0.596 | -0.042 |
| selection_precision | held-out | Policy | 0.849 | 0.849 | +0.000 |
| underline_precision | held-out | Policy | 0.542 | 0.546 | +0.004 |
| selection_f1 | held-out | LD | 0.682 | 0.682 | +0.000 |
| underline_recall | held-out | LD | 0.711 | 0.711 | +0.000 |
| selection_precision | held-out | LD | 0.797 | 0.797 | +0.000 |
| underline_precision | held-out | LD | 0.577 | 0.577 | +0.000 |
| selection_f1 | held-out | PF | 0.684 | 0.684 | +0.000 |
| underline_recall | held-out | PF | 0.657 | 0.657 | +0.000 |
| selection_precision | held-out | PF | 0.694 | 0.694 | +0.000 |
| underline_precision | held-out | PF | 0.479 | 0.479 | +0.000 |
| read_text_completeness (pooled) | held-out | overall | 0.680 | 0.649 | -0.032 |

## What moved with the pin

| File | Change |
|---|---|
| `config/promoted.yaml` | `card.mark_again: 1.0.0`; off `evaluation_only`; into the golden evaluation's prompts; the named report; both comments |
| `card_selection.py` | `CARD_MARK_AGAIN_VERSION` is `"1.0.0"` |
| `settings.py` | Prod still refuses `card_mark_again_version`. It now says that prod asks again with the pinned version and no other. The setting's description says that unset is the pin |

**These also said that prod, or a cut, asks nothing more, and now say what it does:**

* **`config/profiles/dev.toml`.** It said that deleting dev's line turns the question off. Now that asks at the pin.
* **`scripts/run_card_span_eval.py`,** the help for `--mark-again-version`.
* **The docstrings** of the two containers.
* **`docs/runbooks/prompt-promotion.md`.** Its list of evaluation-only prompts is right again. Its commands for a new report carry
  `--mark-again-version 1.0.0`, because the gate refuses a report without the second question.
* **Tests that held the old state,** in `test_promotion_manifest.py` and `test_cut_command.py`.

`settings.py` still says that prod "asks nothing more" of `card.select`. That is `v1-e09-t73`'s other question, and it is still true.

## The time limit: the four tests (ac1)

| Where | The time runs out during | Test | On dev before? |
|---|---|---|---|
| Command line | the second question | `test_cut_command.py::test_a_prod_cut_asks_again_from_its_pin_and_keeps_the_first_card_when_the_time_runs_out[time-runs-out]` | Added |
| Command line | its repair | the same test, `[time-runs-out-in-its-repair]` | Added |
| Cut worker | the second question | `test_cut_job_runner.py::test_a_cut_job_with_no_time_to_ask_again_still_delivers_the_card_it_has[the-second-question]` | Yes |
| Cut worker | its repair | the same test, `[its-repair]` | Added |

**The behavior was never missing.** Both places use one card selector, and dev already tested it for both cases, in
`test_markup_every_word_underlined.py::test_the_first_answer_is_delivered_whole_when_the_second_gives_nothing_better`, cases
`the-jobs-time-ran-out` and `the-jobs-time-ran-out-in-its-repair`. The worker's added case passed the first time it ran.

## The gate's fault

`_answered_by_problems` in `scripts/compare_evals.py` now follows `ASKS_AGAIN`. The script may import nothing of ours, so it holds its
own copy of that mapping, and a test keeps the two the same.

| Case from `v1-e09-t63`'s report | Before | Now |
|---|---|---|
| `card.select` and `card.markup` each on its own route, no second question | matches | matches |
| The same, with `card.mark_again` pinned | **refused** | matches |
| The class on the newer model, `card.markup` on its own route, `card.mark_again` pinned | matches | matches |

**A second question answered by any other model is still refused:** the class's model, a model named nowhere, and `model.repair`'s own
model. Before the fix the gate accepted the first of those.

## A cut's $0.75 (ac4)

Version 3's dearest card is `pf-014`, at $0.1426 for its two calls. I ran the real budget guard at $0.75 on saved answers, and asked the
second question of every card whether it needed one or not.

| `pf-014` | Room the guard needs | Result |
|---|---|---|
| As recorded | $0.415 | asked; the card ends at $0.170 |
| Its markup and its second question each repaired | $0.447 for the question, $0.488 for its repair | asked; the card ends at $0.234 |
| Every markup answer at the 16,384-token limit, and repaired | $0.912, with $0.64 spent already | **skipped, and the first card is delivered** |

**Over all 40 cards no job passed $0.75.** At the recorded lengths every card can be asked, and the most any needs is $0.461 (`pf-021`).
With each markup repaired it is $0.615. At the token limit with repairs every question is skipped, and the most spent is $0.644.

**The recording agrees.** The three cards that were asked cost $0.051, $0.062 and $0.064 each, second question included.

## The PM's rulings, 2026-12-28

1. The recording was made at the $1.15 cap.
2. On a miss, nothing would have been pinned, and no second sample is made either way.
3. The line in `debate_workers` is accepted. The spec has a dated amendment, and the package and its tests are on its list.
4. A call's own timeout is the command line's time limit.
5. One pull request.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prod-asks-again-about-a-card-with-every` | Done | Its command passes, and so does the gate |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 the time-limit tests named; the gate expects the second question from `card.markup`'s route, the refused case shown failing first | PASS | [The four tests](#the-time-limit-the-four-tests-ac1). The gate's tests before the fix: 3 failed, 4 passed, the refused case among the 3. After: all pass |
| ac2 prod's report on version 3 with the second question on, and each card asked | PASS | [The three cards](#the-three-cards-ac2), from the committed report |
| ac3 the gate passes, and the pin, constant, list and named report move together | PASS | [The gate](#the-gate): exit 0. All four are in `fdee316` |
| ac4 the second question stays inside a cut's $0.75 or is skipped, with version 3's dearest card | PASS | [The figures](#a-cuts-075-ac4), from the real budget guard on saved answers |
| Node: `uv run pytest packages/debate_core/tests/application tests/scripts -k "markup or compare_evals"` | PASS | 413 passed in 22 s |

**Other checks,** all on the pin commit's code

| Check | Result |
|---|---|
| Affected set | **Not run here.** `affected_tests.py` chooses all 978 files, because the root `conftest.py` imports `settings.py`, whose message changed. The PM's ruling leaves that to CI |
| All of `debate_workers`' tests | 172 passed |
| `test_cut_command.py`, the job runner, the setting's tests and all of `integrations/models` | 1,265 passed |
| The gate's tests and all of `tests/evals/card_spans` | 1,420 passed |
| The other 37 files that cut cards or read the changed files | 1,370 passed |
| Architecture, specs, and the CLI's app, help and factories | 410 passed |
| The constant put back to None by itself | 5 failed, as they should: the manifest's, the worker's and three on the command line |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py` | clean; 0 errors; 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |

One combined run of these tests hit the 115-second stop at 59%, with no failure. I then ran them in the parts above, and every part finished.

**Left to CI:** the whole selection, `tests/smoke` and the CLI's `bucket_mode` included. This branch changes no file in either.

## Files changed

* **`config/`:** the pin, and the comment in dev's profile.
* **`debate_core`, `debate_cli`, `debate_workers`:** the constant, the line in each container that hands it to the card selector, and the
  settings' wording. Dev's own setting still wins on the command line.
* **`scripts/`:** the gate's fix, and one option's help. The one-use recording script is deleted.
* **`tests/evals/baselines/card_spans/`:** the recorded report.
* **`docs/`:** the promotion runbook, and the page that lists the committed reports.
* **The spec:** the PM's amendment and rulings of 2026-12-28.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 16 | 1 | about 2 |

Seven are the gate's, three the command line's, two the worker's, one the manifest's, and three hold the new report. The one removed said
that a cut with no setting asks once. The made-up manifest of the first part is gone too: its tests now run on the real pin.

## Deviations from the spec

* **`debate_workers`** was outside the package list. The PM accepted it, and the spec is amended.
* **`card-span-committed-reports.md` had missed `v1-e09-t73`'s three reports.** Its totals could not be right without them, so I added their
  rows. It now lists all 85 reports.

## Decisions and assumptions

* **The constant is read where each program is put together,** not inside the selector. A test or the evaluation that builds a selector
  still says for itself whether it asks again.
* **The evaluation still asks the second question only when told to.** Its other two card versions default to the pins. I left that alone and
  put the option in the runbook's commands.
* **A few words of one card's answer were printed to my screen** in the first part. An error in a scratch script showed part of the saved
  explanation for `ld-021`, a dev card.

## Operator follow-ups

1. **Merge into `dev`** once the PM has accepted and CI is green.
2. **The question starts with the next promotion to `main`,** then the coach's next stable build and the cut worker's next deploy. Not on a
   Wednesday. Dev's cut worker asks it from its next deploy after the merge.
3. **Delete no saved folder under `~/.debate-intelligence/` before the merge.** I recommend keeping `t68-prod-asks-again` and
   `golden-snapshots` after it: prod's named report can be replayed only from them.

## Follow-up work

* **Watch what the second question does to a card like `policy-022`,** which was mostly right when underlined whole. `v1-e09-t78`'s candidate
  is read against this report, so its own second answers will show whether that repeats (`v1-e09-v1-quality-pilot`).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete, at `8570e66`. All four criteria pass.

**What was checked.**

- I ran the gate myself on this branch against `main` at `754d35b`: exit 0. It gives the same figures as this report. Held-out underline recall falls 1.31 points of the 2 allowed, the floors for Policy and LD hold, and selection F1 does not move.
- The pin, the constant, the evaluation's prompts, the named report and the list of evaluation-only prompts move together in `fdee316`. No threshold, floor or rule changed.
- The cut worker was already allowed to send `card.mark_again`, so the pin reaches a debater's cut at the worker's next deploy.
- 4,189 related tests pass here: the worker's, the job runner's, the model route's, the `cut` command's, all of `tests/evals`, the architecture, the specs and the documents. Before the pin I also ran the application, command line and script tests. Ruff and pyright are clean.

**The affected set left to CI.** Accepted. The script chooses everything because `settings.py` reaches every test, so a local run would repeat what the pull request runs. CI must be green before the merge.

**`policy-022`.** It carries the whole held-out fall, and on that card the second answer takes away more of the coach's words than others. The pass stands, because the rule was fixed first and one sample decides. It is a narrow result on three cards, though, and not proof that the second question helps every card. It still ends in a card that shows a debater what to read, where before every word was underlined. `v1-e09-t78`'s candidate is read against this report, so its own second answers will show whether the loss repeats.

**The three rows added for `v1-e09-t73`'s reports** are right to add here.

**Keep** `t68-prod-asks-again` and `golden-snapshots` after the merge: the report prod's gate names can be replayed only from them.
