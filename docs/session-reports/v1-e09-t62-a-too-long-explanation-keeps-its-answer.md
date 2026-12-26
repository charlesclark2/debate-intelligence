# Session report: v1-e09-t62-a-too-long-explanation-keeps-its-answer

| | |
|---|---|
| Task | `v1-e09-t62-a-too-long-explanation-keeps-its-answer` — An answer whose only fault is a too-long explanation is kept, and code shortens the explanation |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t62-a-too-long-explanation-keeps-its-answer.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t62-a-too-long-explanation-keeps-its-answer.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t62-a-too-long-explanation-keeps-its-answer` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**An answer whose only fault is a long explanation is now kept.** Code shortens the explanation, and the model is not asked again. Any other fault is repaired as before, and the request sent to the model is unchanged.

**The gate passes on every event, against `main`'s report and against dev's last named one.** `config/promoted.yaml` now names a report of prod's state made under the rule. The PM accepted the free replay and approved the recording, which cost $0.163.

**The rule saves money and costs a little on dev.** Prod's selection F1 on dev falls from 0.538 to 0.532, and underlining recall from 0.478 to 0.441. Both come from `pf-027`, whose first cut misses the coach's card, where the repaired one held it.
On held-out, selection F1 rises from 0.688 to 0.743 and underlining recall from 0.579 to 0.610, from one card. Dev's pinned prompts never write a long explanation, so nothing changes there.

**The PM should look first at** [the PM's rulings](#the-pms-rulings) and [the gate's result](#the-gates-result).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-too-long-explanation-keeps-its-answer` | Done | The node's own check passes: `uv run pytest packages/debate_core/tests/application -k "structured or selection"` → 146 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: only-fault answers are kept, with no second call | PASS | `test_long_explanation_of_a_selection.py`. Red first, against code that did nothing: 14 failed, 20 passed. Now 35 passed |
| ac2: any other fault is repaired as before, copied text in the part cut off included | PASS | The same file. Red first, against a rule that kept the answer without the checks its length had hidden: 10 failed, 24 passed. Now 35 passed |
| ac3: request and key unchanged for every pinned prompt; a saved refusal for length replays under the rule | PASS | The same file checks the request and key of all five pinned prompts and their repairs against values taken at `702d0fa`, before the change. It also replays a saved refusal and checks that its file is untouched |
| ac4: the free replay of every pinned version is here, and the PM has ruled | PASS | The replay is [below](#the-free-replay). The PM accepted it on 2026-12-26 |
| ac5: reports count and name the rule; prod's named report measures its state under it; the gate passes | PASS | `test_long_explanations_in_reports.py`: 8 passed. The named report says rule 1, 4 shortened. `uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD` → pass, exit 0 |
| Node: the test command passes | PASS | As in the plan table |

## The free replay

Made from saved answers with network connections blocked. "Before" repairs a long explanation, and "after" keeps the answer and shortens the explanation. Held-out cards are given as counts and scores only. No held-out text or answer was opened.

### Each pinned version

| Pinned | Saved answers | Repairs | Kept | Saved | Dev F1 | Held-out F1 |
|---|---|---|---|---|---|---|
| Prod: `card.select` 1.1.0, Sonnet 4.6 | 30 cards | 6 → 3 | 3 | $0.0906 of $1.0307 | 0.5383 → 0.5321 | 0.6877 → 0.7432 |
| Dev: `card.select` 1.4.0, Sonnet 5.5, samples 4, 5 and 6 | 30 cards each | 0 | 0 | $0 | 0.6727, 0.7375, 0.7089, unchanged | 0.6428, 0.7060, 0.6362, unchanged |
| Dev: `card.select` 1.2.0, Sonnet 5.5, five recordings | 27 of 30 cards on golden set 2; all 30 on golden set 1 | 0 | 0 | $0 | unchanged | unchanged |
| Prod: `card.markup` 2.0.0, Sonnet 4.6, on the 27 cards whose request is unchanged | 27 cards | 2 → 1 | 1 | $0.0661 of $0.8716 | underlining recall 0.4624, unchanged | 0.6035, unchanged |
| Dev: `card.markup` 2.2.0, Sonnet 5.6, on 1.4.0's cuts, samples 4, 5 and 6 | 30 cards each | 0 | 0 | $0 | unchanged | unchanged |

**Saved answers are missing for `card.select` 1.2.0 on golden set 2:** `ld-019`, `pf-003` and `pf-021`, in all five recordings. All three are held-out, and version 2 of the golden set changed them. No `card.markup` 2.2.0 answer
is saved on 1.2.0's cuts. Neither was recorded.

### Prod's cuts that change

| Card | Before | After |
|---|---|---|
| `pf-027` (dev) | P1-20, F1 0.123 | P16-28, F1 0.000 |
| 1 held-out card | F1 over the 10 held-out cards: 0.6877 | F1 over the 10 held-out cards: 0.7432 |

* `ld-017` (dev) is kept too, with the same cut and another tag.
* `ld-009` and `pf-008` have another fault and are still repaired. So is one held-out card.
* `pf-033` (dev) keeps its first `card.markup` answer. Its underlining recall stays 0.925. Underlining precision over the 18 unmoved dev cards goes from 0.4548 to 0.4499.
* One held-out card's `card.markup` answer was also refused for length alone, but hides a second fault. It is still repaired.

Over prod's whole state, 68 calls with 8 repairs become 64 calls with 4 repairs.

### `v1-e09-t56`'s three samples (`card.select` 1.4.0 on Sonnet 4.6, 20 dev cards)

| Sample | Repairs | Kept | Saved | F1 |
|---|---|---|---|---|
| 1 | 11 → 3 | 8 | $0.2423 of $0.8185 | 0.5918 → 0.5410 |
| 2 | 6 → 1 | 5 | $0.1655 of $0.6966 | 0.6285 → 0.6241 |
| 3 | 10 → 4 | 6 | $0.1618 of $0.8019 | 0.5546 → 0.5518 |
| All | 27 → 8 | **19** | **$0.5696** of $2.3170 | |

Repaired as before: `pf-008` and `pf-024` in sample 1, and `pf-022`, `pf-024` and `policy-015` in sample 3. Each copies the article's words, which the length had hidden. `ld-009` is repaired in every sample for another fault.

| Card | Sample | Before | After |
|---|---|---|---|
| `ld-017` | 1 | P1-37, F1 0.919 | P1-54, F1 0.904 |
| `ld-017` | 2 | P1-42, F1 0.976 | P1-54, F1 0.904 |
| `ld-017` | 3 | P1-42, F1 0.976 | P1-54, F1 0.904 |
| `pf-011` | 3 | P13-18, F1 0.926 | P13-19, F1 0.874 |
| `pf-024` | 2 | P13-17, F1 0.303 | P13-23, F1 0.530 |
| `pf-026` | 1 | P7-9, F1 0.000 | P7-10, F1 0.000 |
| `pf-027` | 2 | P1-4, F1 0.436 | P1-20, F1 0.123 |
| `policy-003` | 1 | P45-51, F1 0.390 | P8-63, F1 0.264 |
| `policy-003` | 2 | P45-51, F1 0.390 | P44-51, F1 0.459 |
| `policy-003` | 3 | P45-51, F1 0.390 | P44-51, F1 0.459 |
| `policy-006` | 1 | P1-7, F1 1.000 | P4-7, F1 0.714 |
| `policy-015` | 1 | P59, F1 0.589 | P88-90, F1 0.000 |

Kept with the same cut: `pf-004`, `pf-022` and `pf-027` in sample 1; `pf-022` in sample 2; `pf-004`, `pf-010` and `pf-027` in sample 3.

## The PM's rulings

Of 2026-12-26:

1. The free replay is accepted (ac4). The small drop on dev is one card, and the rule is not there to raise scores.
2. `ld-017` is recorded again for its tag, which is within the spec's intent.
3. The recording is approved with a cap of $1.90.
4. The new report is named in `config/promoted.yaml` if no floor is missed and held-out underlining recall falls by no more than 2 points against dev's named report. Both held.

## The recording

The coach ran it once on 2026-12-26, and it ended in `SUCCESS`. It asked the model for three `card.markup` answers, for `pf-027`, `ld-017` and `pf-003`. None needed a repair, and the other 61 answers were reused.

**It cost $0.163,** from the saved answers' own token counts: 28,043 in and 5,241 out. That is above the $0.09 to $0.12 I expected and well under the cap. The report's $1.9084 is the price of all 64 answers, the reused ones included.

The free replay reproduces the recording, and `--as-recorded` reproduces both the new report and `v1-e09-t55`'s.

## The gate's result

**Pass.** No card is refused and no text is unsupported.

| Event, all 30 cards | Selection F1 (floor) | Underlining recall (floor) | Result |
|---|---|---|---|
| Policy | 0.667 (0.61) | 0.462 (0.36) | pass |
| LD | 0.718 (0.66) | 0.582 (0.31) | pass |
| PF | 0.496 (0.41) | 0.460 (0.27) | pass |

| Against | Held-out selection F1 | Held-out underlining recall | Result |
|---|---|---|---|
| `main`'s report (`v1-e09-t48`'s) | 0.688 → 0.743 | 0.425 → 0.610 | pass |
| Dev's last named report (`v1-e09-t55`'s) | 0.688 → 0.743 | 0.579 → 0.610 | pass |

**What fell against dev's last named report, none of it gated:** PF underlining recall over all cards, 0.495 → 0.460; dev underlining recall, 0.478 → 0.441; and underlining precision over all cards, 0.476 → 0.456.

The comparison prints its note that the two reports treat long explanations differently, with 4 kept in the new one.

## Files changed

* **`debate_core/evidence`**: `explanations.py` is new and holds the shortening and the rule's revision. `selection_contract.py` gives a kept answer the length its explanation had (`rationale_shortened_from`).
* **`debate_core/application`**: `structured_output.py` keeps the answer and runs the hidden checks. `card_selection.py` turns the rule on for `card.select` and `card.markup`, and for no other prompt.
* **`debate_core/integrations/models/record_replay.py`**: a saved refusal whose one problem is a long explanation goes through the rule. Every other saved refusal replays as recorded.
* **`tests/evals/card_spans`, `scripts/run_card_span_eval.py`, `scripts/compare_evals.py`**: reports count and name the rule, and the comparison says when two reports differ in it.
* **`docs/runbooks/prompt-promotion.md`, `docs/data/card-span-committed-reports.md`**: how to read a report made with the rule, or before it.
* **`tests/evals/baselines/card_spans`, `config/promoted.yaml`**: the new report, and its name in place of `v1-e09-t55`'s. No pin moved. Two tests that list or name the reports follow.

No fixture, label, split, card type, prompt, pin, saved answer, earlier report or cite code was changed.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 45 | 0 | About 4.5 |

This is more than 25 because the rule decides which evidence is kept. 35 cover the rule: each kind of second fault, both prompts, replay, and five pinned prompts. 8 cover the reports and 2 the comparison. The new report also adds a few cases to the tests that run once per committed report.

19 deliberate faults were planted in the code, and the tests caught 18. The other cannot change any result: it lets another field's length through, and the answer is still refused. One of the 18 was missed at first, a saved answer both too
long and cut off, so a case was added for it.

## Checks

| Check | Result |
|---|---|
| Affected set for the rule, `--run --slow` | Pass: 12,860 tests, and 12 slow ones. A type annotation in one test file was added afterwards, and that file was run again: 35 passed |
| Affected set for the new named report, `--base 0ea4395 --run --slow` | Pass: 7,734 tests and 1 slow one, with 2 expected failures |
| Ruff, format, lint-imports, thin handlers, prompt lock, links, document descriptions, specs | All pass |
| Command blocks | Pass |
| Pyright, whole project | 0 errors |
| Five committed reports replayed with `--as-recorded` | All reproduce, the new named report and `v1-e09-t55`'s among them |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed.

## Deviations from the spec

None in the code. The spec names cuts that moved as what needs recording again, and `ld-017` needs it too, for its tag.

## Decisions and assumptions

* **The hidden checks read the explanation as the model wrote it.** If one fails, the answer goes to `model.repair`, which is told only of the length, as before. The saved repairs therefore still replay.
* **A repair's own answer is kept too** if a long explanation is its only fault. Before, the card was refused.
* **A recording saves the explanation whole.** It is shortened after the answer is saved, so a later rule can be replayed on the model's own words.
* **The comparison prints a note and does not fail** when its reports differ in the rule. Failing would block the first release with the rule, since `main`'s report was made before it.
* **A report's name gets `__explanations-shortened` only when an answer was kept.** Dev's reports keep their names. Every new report names the rule's revision inside.
* **A report that names no rule is replayed without it by `--as-recorded`,** so the committed reports still reproduce.
* **The rule applies wherever cards are cut, once released.** No pin controls it. The evaluation can turn it off for a replay with `--repair-long-explanations`.

## Operator follow-ups

None. The recording is done.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:**

**ACCEPTED (complete), at `c956165`.**

* **Only the length is forgiven.** An answer is kept when its one problem is the explanation's length, the rest fits the schema
  and passes the call's checks, and the explanation as the model wrote it copies none of the article. Bedrock and the Claude
  API both refuse an answer cut off at the token limit before this rule is reached, and a saved one replays as refused.
* **Nothing the model is sent changed.** The schema, prompts and pins are as before, and tests hold the request and key of
  all five pinned prompts. Other saved refusals replay as recorded.
* **The named report matches the gate's table.** Four answers were kept. Only four cards differ from `v1-e09-t55`'s report:
  `ld-017`, `pf-003`, `pf-027` and `pf-033`. The gate passes against main. `config/promoted.yaml` names only this report for the
  card class, and no earlier report changed.
* **The replay (ac4) and the ungated drops are accepted:** they come from `pf-027`, and the rule was never meant to raise scores.
* **What it reaches:** no pin controls the rule, so it applies wherever cards are cut from a build that has it: dev's command
  line at the next build, prod's at the next promotion, and web cuts at the cut worker's next deploy. A few cards keep the
  model's first cut where a repair would have moved it, and cost less.
* **A gap in the gate, for its own task:** a named report made without the rule, or with another revision of it, still passes.
  The comparison only prints a note. Today's named report was made with the rule, so this release is measured rightly. A
  baseline made without it must stay allowed; a candidate should not.
* **Checked by the PM:** the gate run again at this commit, and 12,439 related tests pass with `v1-e09-t59` and the PM's next
  batch merged in. One further test, on the caselist's SQLite bundle, fails in the PM's container on dev as well. The replay itself
  needs the saved answers, so it is the session's.
* **Before the merge:** the pull request's CI must be green, `tests/smoke` and `bucket_mode` included.
