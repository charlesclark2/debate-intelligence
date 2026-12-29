# Session report: v1-e09-t81-whether-underlining-can-get-better-is-measured

| | |
|---|---|
| Task | `v1-e09-t81-whether-underlining-can-get-better-is-measured` — Whether underlining can still get better is measured on the longer cuts, starting with a free count |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t81-whether-underlining-can-get-better-is-measured.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t81-whether-underlining-can-get-better-is-measured.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t81-whether-underlining-can-get-better-is-measured` |
| Session status | PARTIAL: step 1 is done, steps 2 and 3 are open |

## Summary

**Step 1 is done, and the vote fails the PM's rule.** Underlining a sentence only when two of three saved answers mark it
changes F1 by +0.001 on the 16 cards that can be counted. The rule asks for +0.030. Conditions 1, 3 and 4 fail, and
condition 2 holds. By the rule, asking the model several times is ruled out.

* **The three answers mostly agree,** so a vote has little to change: 102 of the 129 sentences they mark are marked by all
  three.
* **The count says little about longer cards or LD.** Only 5 of each hold the same cut in all three samples.
* **Nothing was recorded or asked of a model.** No prompt, pin, setting, golden card or committed report changed.
* **Steps 2 and 3 were not touched,** so the goal stays InProgress. There is [one question for the PM](#question-for-the-pm).

## Step 1: the rule, written before the count

**The question.** If a sentence were underlined only when at least two of three saved answers mark it, would the
underlining be closer to the coach's?

**What gain counts, ruled by the PM on 2026-12-28.** The vote is worth a recording later only if all four hold, against
the mean of the three single answers on the same cuts:

1. The mean underlining F1 is at least 0.03 higher, with precision and recall read by sentence as the committed reports do.
2. The mean recall is no more than 0.02 lower.
3. F1 on LD cards is not lower.
4. The gain does not rest on one card: with the best card left out, F1 is still higher.

If one fails, asking the model several times is ruled out. The rule does not change after a figure is seen.

**How I read it, settled before any figure of this count existed:**

* **The answers.** Samples 4 to 6 of `card.markup` 2.2.0 on Sonnet 5.6 at medium, with whole sentences and the second
  question, on version 3's dev cards. Each must first replay to its committed report.
* **The cards.** A card counts only when its three samples hold the same cut, compared by the characters they hold. With
  fewer than 15 cards the count stops.
* **"By sentence as the committed reports do".** Those reports grow every underline to its whole sentence and then score
  its characters, so the four conditions are read that way. The coach often underlines part of a sentence, so I also give
  precision and recall counted in sentences, where a sentence is the coach's when any of it is underlined. That second
  reading decides nothing. If it would give another verdict, it goes to the PM as a question.
* **The listed further findings stay in.** `v1-e09-t54` left 28 sentences out of some of its figures. The committed reports
  do not, so this count does not.
* **A mark.** An answer marks a sentence when its underlining touches any word of it. The vote underlines that sentence whole.
* **A refused answer** marks nothing and scores 0, as in the committed reports. If only its markup was refused, its card
  still counts, and both other answers must agree for a sentence to be underlined. A refused selection has no cut, so its
  card does not count.
* **The mean of the single answers.** Each answer is scored alone, F1 included. A card is the mean of its three, and every
  card counts the same.
* **Rounding.** Each difference is taken from the unrounded means, rounded to three decimals, then held against its limit.
* **The best card** is the one whose F1 the vote raises most.
* **Longer cards** are `v1-e09-t54`'s 14, where the coach's own cut has 412 words or more. The others are shorter.
* **Condition 3 is read however many LD cards are left.** A row of fewer than 8 cards is still called no result by itself.

**What I had already seen.** `v1-e09-t54`'s report counts sentences marked by at least two of the three samples, on all 27
cards. It gives no F1 for a vote and no comparison with the single answers.

## Step 1: the result

The full tables, with "at least one" and "all three" for every row, are in
[`docs/data/card-span-vote-of-three.md`](../data/card-span-vote-of-three.md).

**The replays.** Samples 4, 5 and 6 each reproduce their committed report. The command checks this every time it runs.

**The cards.** 16 of 27 hold the same cut in all three samples, above the limit of 15.

| Event | Counted | Dev cards |
|---|---|---|
| LD | 5 | 10 |
| PF | 6 | 9 |
| Policy | 5 | 8 |

Left out for different cuts: `ld-006`, `ld-009`, `ld-020`, `ld-021`, `ld-024`, `pf-008`, `pf-010`, `pf-024`,
`policy-003`, `policy-014` and `policy-015`. Nine of these 11 are longer cards. No answer was refused.

**The rule: fails 1, 3 and 4.**

| | Asks | Vote less single answers | Holds |
|---|---|---|---|
| 1 | F1 at least 0.030 higher | +0.001 | no |
| 2 | Recall at most 0.020 lower | -0.003 | yes |
| 3 | F1 on the 5 LD cards not lower | -0.004 | no |
| 4 | F1 still higher without `policy-011` | -0.003 | no |

Condition 3 rests on 5 cards, so that row is no result by itself. Conditions 1 and 4 fail without it.

**The figures.** In each cell: precision, recall, F1.

| Cards | Mean of the single answers | At least two of three | At least one | All three |
|---|---|---|---|---|
| All (16) | 0.495, 0.650, 0.533 | 0.497, 0.647, 0.534 | 0.479, 0.689, 0.535 | 0.510, 0.614, 0.528 |
| Longer (5, too few to be a result) | 0.465, 0.427, 0.408 | 0.459, 0.424, 0.403 | 0.460, 0.473, 0.422 | 0.477, 0.385, 0.398 |
| Shorter (11) | 0.509, 0.751, 0.590 | 0.514, 0.748, 0.593 | 0.488, 0.788, 0.587 | 0.525, 0.718, 0.588 |
| LD (5, too few to be a result) | 0.455, 0.485, 0.425 | 0.444, 0.487, 0.420 | 0.435, 0.498, 0.415 | 0.489, 0.470, 0.438 |

* **Every word underlined:** no cut, in any row and by any of the four ways.
* **Counted in sentences,** the verdict is the same: F1 changes by +0.000, recall by -0.007, F1 on LD by -0.003, and F1
  without the best card by -0.003.
* **Cost:** three `card.markup` calls cost $0.0887 a card on average over the 16 cards, against $0.0296 for one.

**Checked another way.** I averaged the 16 cards' rows in the three committed reports, without the new code, and got the
same single-answer figures: 0.495, 0.650 and 0.533. The 27 cards together give 0.481, 0.561 and 0.480, which are
`v1-e09-t54`'s. On each of the 16 cards the three answers are three separate requests, and no card's three are all
identical.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `whether-underlining-can-get-better` | Step 1 done | Steps 2 and 3 are open, by the PM's instruction for this session |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before any recording | NOT RUN | The free count and what gain counts are here. The recording's rule and cost, and the plan for the second marking, belong to steps 2 and 3 |
| ac2: the free count runs again from the saved answers with no model call, and is recorded for longer cards, shorter cards and LD | PASS | `.venv/bin/python -m tests.evals.card_spans.markup_vote` → exit 0 twice, with the same figures. It replays saved answers only |
| ac3: the recording is read once against its rule | NOT RUN | It waits for `v1-e09-t84`, and no recording was made |
| ac4: the coach's second marking | NOT RUN | It is for January |
| Node: `uv run pytest tests/evals/card_spans -k markup` | PASS | `406 passed in 20.87s` for step 1's code. The node stays open with steps 2 and 3 |

Other checks:

| Check | Result |
|---|---|
| The affected set: `hard_stop.py 600 affected_tests.py --run --slow` | 60 of 991 test files: `1888 passed in 150.76s`, no slow test among them; exit 0. Left to the pull request's CI: 1 file, 4 tests, in `tests/smoke` or `bucket_mode`; this task changed neither |
| `ruff check .`, `ruff format --check .` | clean |
| `pyright` (whole project) | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept, 0 broken; handlers OK |
| `validate_specs.py`, `docs_index.py --check-descriptions`, `check_links.py`, `check_command_blocks.py` | OK |
| `git diff --stat origin/dev -- tests/evals/baselines config prompts tests/fixtures` | prints nothing: no report, pin, setting, prompt or golden card changed |

### Planted breaks

Thirteen were made one at a time on the committed code and then restored. All 13 are caught.

| Break | Tests that fail |
|---|---|
| One answer is enough | 11 |
| The vote underlines past the cut's edge | 1 |
| Only the first two cuts are compared | 3 |
| A card with no cut counts | 1 |
| Exactly +0.030 F1 fails | 3 |
| Exactly -0.020 recall fails | 1 |
| F1 on LD may fall | 2 |
| No gain without the best card passes | 1 |
| The card that gains least is left out | 7 |
| 14 cards are judged | 1 |
| A small row is called a result | 1 |
| A replay that fails is scored | 1 |
| A second markup answer for one card is accepted | 1 |

## Files changed

* `tests/evals/card_spans/markup_vote.py` (new): the command that replays, counts and judges.
* `tests/evals/card_spans/test_markup_vote.py` (new): its tests, on made-up answers.
* `docs/data/card-span-vote-of-three.md` (new): the result, beside the other card span figures.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 18 cases in 12 tests | 0 | about 1 |

## Deviations from the spec

None.

## Decisions and assumptions

* **How the rule is read** was written down and committed (`5c05327`) before the counting code existed. The code was
  committed before its first run (`fc90b61`). After that run I added one line, the number of sentences marked by one,
  two and three answers, and stopped a zero printing as -0.000. No figure changed.
* **Cost** is the mean over the counted cards, from the saved token counts and `config/model_pricing.yaml`. It leaves
  out `card.select`, which would still be asked once.

## Question for the PM

**Does the ruling out hold for longer cards as well?** The rule failed over all the cards. But only 5 of the 14 longer
cards could be counted, because `card.select` cut the other 9 differently from sample to sample.

* **A, recommended: yes.** The rule was fixed for all cards and it failed. On the 5 longer cards F1 falls by 0.005, so
  nothing there points to a gain. Of the sentences marked on the 16 cards, 79% are marked by all three answers, so there
  is little for a vote to change.
* **B:** after `v1-e09-t84`, mark up one fixed cut of each longer card three times. That is a recording of its own, at
  about $0.09 a card or more, and this task allows only one recording.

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

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial. Step 1 is done and ac2 holds. Steps 2 and 3 stay open.

* **The rule** was committed before the counting code, and the code before its first run. It was applied as written, and the second reading, by sentences, judges nothing.
* **The figures.** From the three committed reports, with my own few lines and none of the new code, I got the same figures for the single answers: over the 16 cards, the 5 LD cards and all 27. The vote's own figures need the saved answers on the coach's Mac, so I did not run them again; I read the code that makes them.
* **Tests:** joined with dev at 9160a2d, 1,829 tests passed and none failed. I planted four faults of my own in the count and the tests caught all four. The rest is left to the pull request's CI, which must be green before the merge.

**The question: A.** The rule was fixed for all cards, so its answer holds for the longer ones too. No recording is made for B. Step 2, one recording at high effort, still waits for `v1-e09-t84`.

**For the merge:** the coach marks cards a second time in January and should not see this count before then. So the pull request is opened with a neutral text, and the first line of the new page in `docs/data`, which the documents' index repeats, no longer states the outcome. The operator's block makes that one change.
