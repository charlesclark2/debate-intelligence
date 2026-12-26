# Session report: v1-e09-t45-an-underlined-phrase-grows-to-its-sentence

| | |
|---|---|
| Task | `v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` — Code stretches the phrases Sonnet 5.6 underlines to whole sentences, tested once on held-out |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t45-an-underlined-phrase-grows-to-its-sentence.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t45-an-underlined-phrase-grows-to-its-sentence.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` |
| Session status | PARTIAL, waiting for the PM's ruling on dev <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**All seven conditions hold on the 30 cards, read once.** The step stretches Sonnet 5.6's underlining to whole sentences. Against what dev uses now, underlining is more
precise (0.484 to 0.542), a little less complete (recall 0.585 to 0.551) and covers 48% of a card instead of 55%.

* **The coach's rule is broken once in 90 marked cards,** on dev: `ld-009`, sample 4. No held-out card has every word underlined. What dev uses now also does it once in
  90 (`pf-010`, sample 4).
* **Two results are close.** F1 is up by 0.006 with an interval that spans zero, and two cards are over three quarters underlined, which is the most condition 5 allows.
* **Cost and time a card:** the markup costs about the same ($0.031 against $0.030) and takes 12.5 seconds instead of 7.1.
* **Waiting for:** the [PM's ruling on dev](#question-for-the-pm-does-dev-move). The step is off, and dev and prod are unchanged.
* **How held-out was run:** samples 4 and 5 were recorded [before the PM's go](#held-out-samples-4-and-5-ran-before-the-go), and the PM ruled that they stand.

## The seven conditions, read once on all 30 cards

Three samples a card: 20 dev cards and 10 held-out ones. "Now" is card.markup 2.0.0 on Sonnet 4.6, from the committed samples 4 to 6. "The step" is card.markup 2.2.0 on
Sonnet 5.6 at effort medium with whole sentences. The brackets are 95% paired intervals.

| | Condition | Now to the step | Holds |
|---|---|---|---|
| 1 | Underline precision is up, its interval above zero | 0.484 to 0.542: +0.057 (+0.019 to +0.097) | Yes |
| 2 | Underline F1 is not below | 0.490 to 0.497: +0.006 (-0.020 to +0.032) | Yes |
| 3 | Underline recall falls by at most 0.05 | 0.585 to 0.551: -0.034 (-0.070 to +0.004) | Yes |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.477 | Yes |
| 5 | At most 2 of 30 cards over three quarters underlined | 2, against 5 now | Yes, at the limit |
| 6 | On held-out, neither precision nor F1 is below | Precision 0.508 to 0.587: +0.079 (+0.001 to +0.167). F1 0.492 to 0.505: +0.012 (-0.035 to +0.060) | Yes |
| 7 | At most 3 cuts refused, and no unsupported text | 0 and 0 | Yes |

The averages behind them. The rows without the step are for information only and were never a second candidate.

| Cards | Underlining | Precision | Recall | F1 | Share underlined |
|---|---|---|---|---|---|
| Held-out, 10 | Now | 0.508 | 0.543 | 0.492 | 0.511 |
| | **The step** | **0.587** | **0.519** | **0.505** | **0.454** |
| | 5.6 without the step | 0.620 | 0.461 | 0.492 | 0.365 |
| All 30 | Now | 0.484 | 0.585 | 0.490 | 0.553 |
| | **The step** | **0.542** | **0.551** | **0.497** | **0.477** |
| | 5.6 without the step | 0.582 | 0.493 | 0.487 | 0.389 |

* **Held-out agrees with dev.** Precision and F1 are up and recall is down on both, so the idea was not only a fit to the 20 cards it was found on.
* **What is shown and what is not.** The precision gain is clear of zero. The F1 gain is not, and ten held-out cards are few.
* **Highlighting and the cuts are the same** with and without the step on all 90.

## Every card with every word underlined

Out of 90 marked cards for each: 30 cards, three samples.

| Underlining | Dev | Held-out | Over 0.90 but not every word |
|---|---|---|---|
| 2.0.0, what dev uses now | `pf-010`, sample 4 | None | `ld-017` samples 4 and 5 (0.98, 0.95), `pf-033` sample 4 (0.97) |
| Sonnet 5.6 before the step | None | None | None |
| Sonnet 5.6 after the step | `ld-009`, sample 4 (0.67 before) | None | `policy-002/policy-016`, sample 5 (0.93) |

2.0.0's 90 include one refused cut (`pf-024`, sample 6), which has no underlining to measure.

Cards over three quarters underlined on average, which condition 5 counts:

* **After the step:** `ld-009` (0.80) and `policy-002/policy-016` (0.86).
* **2.0.0 now:** `ld-013` (0.76), `ld-017` (0.92), `pf-033` (0.83), `pf-003` (0.79) and `policy-002/policy-016` (0.84).

## Cost and time a card

| | 2.0.0 on Sonnet 4.6, now | 2.2.0 on Sonnet 5.6, with the step |
|---|---|---|
| Markup, repairs included | $0.0300 | $0.0308 |
| Cut and markup together | $0.0581 | $0.0589 |
| Time for the markup, repairs included | 7.1 s | 12.5 s |
| Slowest first answer | 9.4 s | 21.9 s |
| Repairs in 90 cards | 11 | 0 |

The step runs in code and adds no model cost. The 30 held-out markups cost $0.95.

## The rule

In `LabelledPassages.grown_to_sentences`
([labelled_passages.py](../../packages/debate_core/src/debate_core/evidence/labelled_passages.py)). It runs once, after the model's answer is accepted.

> An underline starts at the first word of its first sentence and ends at the last word of its last sentence, as if the model had named those sentences whole.

| Case | What happens |
|---|---|
| A phrase across two sentences | Both sentences are underlined, as one underline |
| Two phrases in one sentence | One underline of the whole sentence |
| A sentence already underlined whole | Unchanged |
| Two neighbouring sentences, each with a phrase | Two underlines, one a sentence |
| A sentence the cut's edge runs through | Underlined to the edge and no further |
| Highlighting | Exactly where the model put it |
| The article's words | Never changed. Only the positions of the underlining move |

* **The sentences are the ones card.markup 2.2.0 was shown,** split by its own rule (version 1). A card.markup version that names no sentences is refused.
* **How to ask for it:** `CardSelector(whole_sentences=True)`, or `--whole-sentences` in the evaluation. No setting, route or command turns it on.
* **A report says so:** `run.whole_sentences` is written only when the step was on, and the report's name ends in `__whole-sentences`. `--as-recorded` reads it
  from the report and refuses the option on a report without it.

## Dev, on the three saved Sonnet 5.6 samples

20 cards, three samples each, against card.markup 2.0.0 on Sonnet 4.6. No model was called. The conditions and the baseline are unchanged.

| | Condition on dev | 2.0.0 to the step | Holds | Without the step |
|---|---|---|---|---|
| 1 | Underline precision is up | 0.473 to 0.519: +0.047 (+0.005 to +0.086) | Yes | 0.563 |
| 2 | Underline F1 is not below | 0.489 to 0.493: +0.003 (-0.030 to +0.035) | Yes | 0.484, missed |
| 3 | Underline recall falls by at most 0.05 | 0.606 to 0.567: -0.039 (-0.088 to +0.013) | Yes | 0.508, missed |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.489 | Yes | 0.401 |
| 5 | At most 1 of 20 cards over three quarters underlined | 1 (`ld-009`) | Yes | 0 |

* **Conditions 2 and 5 hold with almost no room.** The F1 gain is 0.003 and its interval spans zero, and one card is the most condition 5 allows.
* **These cards cannot confirm the rule,** because the idea was found on them. Held-out decides.
* **Checked on all 60:** the highlighting and the cut are the same with and without the step, and no underline got shorter. 57 of the 60 changed.

## How much of each card is underlined

By characters, spaces left out, as the conditions measure it. The averages are over three samples. Dev first:

| Card | 2.0.0 now | 5.6 before the step | 5.6 after | After, samples 4, 5, 6 | Every word underlined |
|---|---|---|---|---|---|
| ld-003 | 0.51 | 0.40 | 0.49 | 0.49, 0.49, 0.49 | |
| ld-006 | 0.52 | 0.31 | 0.44 | 0.33, 0.51, 0.47 | |
| **ld-009** | 0.55 | 0.54 | **0.80** | **1.00**, 0.77, 0.63 | **After the step, sample 4** (0.67 before) |
| ld-013 | 0.76 | 0.53 | 0.66 | 0.76, 0.61, 0.61 | |
| ld-016 | 0.40 | 0.24 | 0.37 | 0.32, 0.41, 0.40 | |
| ld-017 | 0.92 | 0.41 | 0.49 | 0.49, 0.49, 0.49 | |
| pf-004 | 0.53 | 0.26 | 0.35 | 0.34, 0.37, 0.34 | |
| pf-008 | 0.57 | 0.44 | 0.55 | 0.42, 0.48, 0.74 | |
| pf-010 | 0.68 | 0.52 | 0.56 | 0.88, 0.35, 0.46 | On 2.0.0 now, sample 4 |
| pf-011 | 0.58 | 0.36 | 0.38 | 0.38, 0.43, 0.33 | |
| pf-022 | 0.58 | 0.31 | 0.41 | 0.37, 0.44, 0.44 | |
| pf-024 | 0.43 | 0.31 | 0.40 | 0.34, 0.39, 0.46 | |
| pf-026 | 0.42 | 0.37 | 0.43 | 0.45, 0.45, 0.40 | |
| pf-027 | 0.40 | 0.34 | 0.40 | 0.39, 0.39, 0.42 | |
| pf-033 | 0.83 | 0.63 | 0.73 | 0.78, 0.74, 0.67 | |
| policy-003 | 0.43 | 0.33 | 0.44 | 0.50, 0.27, 0.55 | |
| policy-006 | 0.70 | 0.55 | 0.59 | 0.62, 0.59, 0.55 | |
| policy-011 | 0.62 | 0.48 | 0.58 | 0.56, 0.56, 0.63 | |
| policy-014 | 0.49 | 0.25 | 0.27 | 0.33, 0.15, 0.33 | |
| policy-015 | 0.55 | 0.43 | 0.44 | 0.45, 0.43, 0.42 | |

* **Before the step, no card has every word underlined.** After it, one does. In sample 4 the model marked a phrase in every sentence of `ld-009`.
* **What dev uses now does it too:** `pf-010`, sample 4, on 2.0.0.
* No other dev card is over 0.90 after the step.

Held-out, where no card has every word underlined in any column:

| Card | 2.0.0 now | 5.6 before the step | 5.6 after | After, samples 4, 5, 6 |
|---|---|---|---|---|
| ld-007 | 0.41 | 0.18 | 0.22 | 0.22, 0.20, 0.23 |
| ld-015 | 0.41 | 0.40 | 0.58 | 0.66, 0.57, 0.49 |
| ld-019 | 0.46 | 0.38 | 0.41 | 0.46, 0.40, 0.38 |
| pf-001 | 0.63 | 0.50 | 0.63 | 0.66, 0.65, 0.58 |
| pf-003 | 0.79 | 0.53 | 0.67 | 0.67, 0.67, 0.67 |
| pf-014 | 0.24 | 0.17 | 0.22 | 0.13, 0.33, 0.19 |
| pf-021 | 0.43 | 0.19 | 0.25 | 0.25, 0.25, 0.25 |
| pf-035 | 0.53 | 0.36 | 0.41 | 0.43, 0.39, 0.41 |
| policy-002/policy-016 | 0.84 | 0.64 | 0.86 | 0.88, 0.93, 0.77 |
| policy-005 | 0.36 | 0.30 | 0.31 | 0.31, 0.31, 0.31 |

## The held-out cap

The budget guard refuses a call when what the run has spent, plus the most that call could cost, is over the cap. One call can cost up to about $0.17 to $0.20.

| One sample of ten cards | Cap needed | Likely spend |
|---|---|---|
| Answers as long as on dev, none repaired | $0.50 | $0.35 |
| The same, the three longest cards repaired | $0.66 | $0.51 |
| The same, every card repaired | $0.93 | $0.77 |
| Every answer as long as the longest seen, every card repaired | **$1.11** | $0.95 |
| Every answer cut off at 16,384 tokens, every card repaired | $3.60 | $3.58 |

* **$1.00 leaves room for a normal run.** It falls short only when every card is repaired and every answer is as long as the longest seen. No answer in 60 on dev
  needed a repair.
* **Proposed, and accepted by the PM: $1.25,** which covers that case too. The last row is not worth a cap: it is a broken run, and it should stop.
* **How it was worked out:** the guard's own prices, the 60 saved dev answers, v1-e09-t26's five Sonnet 5.5 repairs, and the held-out cut lengths already in the
  committed 2.0.0 reports. No held-out text was opened. The longest held-out cut is 8,849 characters and the longest on dev is 3,911, so its figure is an estimate.

## Held-out samples 4 and 5 ran before the go

Charlie ran the block on 2026-12-25, from 21:24 to 21:29. The PM had not yet read the rule and the dev figures, so the go the spec asks for came late. The session had
put the runnable block in its message beside the warning to wait. It should have held the block back until the go.

* **The rule is the committed one.** `507aace` was committed at 21:16:41 Central. The model gave its first held-out answer at 21:24:34, and that file is dated
  21:24:45. No code, test, prompt or config file has changed since the commit.
* **Recorded:** samples 4 and 5, ten cards each, `exit=0`, no repair, no refusal and no unsupported text. Sample 6 was not started: the block stopped because $3.96 was
  left, under its $4.25.
* **Which block:** the second version, with a daily limit of $30 and the normal monthly one. Each sample's cap was $1.25, which the PM accepted afterwards.
* **What the session had seen when the PM ruled:** the lines the block prints, which give each sample's selection F1, underline recall and read-text completeness, with
  and without the step. It had not opened the reports or answers, compared them with the baseline, or worked out any condition.
* **What this closed:** the rule could no longer change (the spec's forbidden list). That ended the session's proposal, made at the first stop, to leave a card's
  underlining as the model put it when growing would underline every word.

**The PM's ruling, 2026-12-25,** made from the rule and the dev figures, without having seen the held-out lines:

* Samples 4 and 5 stand, on condition that the first held-out answer is dated after `507aace`. It is, by 7 minutes 53 seconds.
* Sample 6 is recorded once. The cap is $1.25 for all three samples, because the worst likely run needs $1.11.
* The rule stays exactly as committed. Every card with every word underlined is reported before and after the step, on dev and held-out, beside 2.0.0's. The PM weighs it
  when ruling on dev, even if all seven conditions hold, because the coach's rule is that it must never happen.
* ac1's last 12 replays are finished before the result is read.

**Sample 6** was recorded after that ruling, once, from 21:44 to 21:46: `exit=0`, no repair, no refusal and no unsupported text. The conditions were read after it.

## Question for the PM: does dev move?

Moving means dev's `card.markup` goes from 2.0.0 on Sonnet 4.6 to 2.2.0 on Sonnet 5.6 at effort medium, with the step on. Prod does not move.

* **A. Dev moves, and a check against underlining every word becomes its own task.** Recommended. All seven conditions hold, the cost is the same, and the coach's rule is
  broken no more often than now. The check should cover any markup version, because 2.0.0 breaks the rule too.
* **B. Dev moves only after that check exists.** Dev stays on 2.0.0 until then, which also breaks the rule once in 90.
* **C. Dev stays on 2.0.0,** and the step is removed.

The check cannot be added to this rule: the rule is closed since held-out was recorded. If it acted only on a card with every word underlined, it would change no held-out
figure here, because no held-out card is in that state.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-underlined-phrase-grows-to-its-sente` | In progress | The rule, the switch, the dev figures and the held-out reading are done. What is left follows the PM's ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the rule is committed with tests shown failing first, before any held-out answer; its dev figures are here; with the step off every committed report still replays | PASS | `507aace`. Red first: 6 of the 7 rule cases and the evaluation's test failed against a step that did nothing. "Already whole" passed, as it should. Dev figures above. All 24 committed reports that can be replayed did so with the step off, and each reproduced: the 12 with dev cards only before the first stop, and the 12 with held-out cards after the PM's go and before any condition was read |
| ac2: the PM's go, three held-out samples, the seven conditions read once | PASS | The PM's go and ruling are [recorded](#held-out-samples-4-and-5-ran-before-the-go), including that samples 4 and 5 came before it. Three samples, each `exit=0`. [The seven conditions](#the-seven-conditions-read-once-on-all-30-cards) were read once, with `tests.evals.card_spans.markup_choice_rule` unchanged |
| ac3: the ruling on dev, or the step removed | PASS | All seven hold, so the report [asks for the ruling](#question-for-the-pm-does-dev-move), with the [cost and time a card](#cost-and-time-a-card). Dev is unchanged. The work the ruling brings is still to do, so the task stays InProgress |
| Node: `pytest tests/evals/card_spans packages/debate_core/tests/evidence -k "markup or sentence"` | NOT RUN | Run at the end. Both changed test files pass, and so does all of `tests/evals/card_spans` (644) |

## Checks run so far

| Command | Result |
|---|---|
| `pytest tests/evals/card_spans` | 644 passed |
| `pytest` on the labelled markup, paragraph edge, sentence and span merge tests | 180 passed |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project), `lint-imports` | Clean. 24 contracts kept |
| Planted breaks in the rule: highlights grown too, only the end grown, only the start grown, phrases not joined, whole paragraph | 5 of 5 caught, each at its own assertion |
| The held-out block, rehearsed on dev with a one-cent cap | With no saved markup it is refused before any call. With the saved answers all three samples end `exit=0`, and every report equals the committed one or the dev replay |

The affected set, the node's own command and a sync with dev wait for the ruling, because it decides which code stays. v1-e09-t46 merged into dev on 2026-12-25. A trial merge shows
conflicts in `card_selection.py`, `run_card_span_eval.py` and the evaluation's `runner.py`, where both tasks add an option in the same places.

## Files changed

* **`packages/debate_core`:** the rule in `labelled_passages.py`, the switch in `card_selection.py`, and their tests in `test_labelled_markup.py`.
  `test_paragraph_edges.py` has one type annotation widened, which pyright asked for.
* **`scripts/run_card_span_eval.py`, `tests/evals/card_spans/runner.py`, `report.py`:** the option, the report's key and its name. `test_reused_answers.py` tests them.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 3, in 9 cases: the rule's seven, the switch being off, and one recording scored both ways | 0 | Under 1 |

## Deviations from the spec

* **Held-out samples 4 and 5 were recorded before the PM's go,** because the session showed a runnable block beside the warning to wait. The PM ruled afterwards, from
  the rule and the dev figures, that they stand. [What happened](#held-out-samples-4-and-5-ran-before-the-go).

## Decisions and assumptions

* **The 12 committed reports with held-out cards were replayed after the go.** A replay loads those cards' text, and the PM asked for nothing held-out to be opened before it.
* **The held-out block scores the same answers twice,** with the step and then without it, because the spec asks for both. The second is for information.
* **The reports with the step on are not committed yet,** three on dev and three on held-out. If the step is removed they could not be replayed. If dev moves they are
  committed with the pins that replay them. Until then the held-out ones are in `~/.debate-intelligence/t45-whole-sentences/reports/` on the operator's Mac.

## Operator follow-ups

None now. Sample 6 was the last recording, and its command was removed from this report so that it is not run twice.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **A check that no card has every word underlined,** for any markup version (E09). The coach's rule is that it must never happen. It happens once in 90 both on 2.0.0 and
  with the step.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
