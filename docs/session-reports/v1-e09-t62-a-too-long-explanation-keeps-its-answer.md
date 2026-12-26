# Session report: v1-e09-t62-a-too-long-explanation-keeps-its-answer

| | |
|---|---|
| Task | `v1-e09-t62-a-too-long-explanation-keeps-its-answer` — An answer whose only fault is a too-long explanation is kept, and code shortens the explanation |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t62-a-too-long-explanation-keeps-its-answer.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t62-a-too-long-explanation-keeps-its-answer.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t62-a-too-long-explanation-keeps-its-answer` |
| Session status | PARTIAL: stopped for the PM's ruling, before any recording <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**An answer whose only fault is a long explanation is now kept.** Code shortens the explanation, and the model is not asked again. Any other fault is repaired as before, and the request sent to the model is
unchanged. The code, tests and free replay are done. Nothing was recorded, no report was made for prod's state, and `config/promoted.yaml` is unchanged.

**The replay found what the PM expected:** 19 of `v1-e09-t56`'s 24 answers are kept, and the same 5 are repaired.

**Scores on dev go down a little.** Prod's selection F1 falls from 0.538 to 0.532, because `pf-027`'s first cut is worse than its repaired one. On held-out it rises from 0.688 to 0.743, from one card. The rule saves
$0.09 of the $1.03 that prod's selections cost over 30 cards. Dev's pinned prompts never write a long explanation, so nothing changes there.

**The PM has two things to rule on:** the replay (ac4), and the recording that lets a report measure prod's state (ac5). Three cards need their underlining recorded again, one more than the cuts that moved. The Goal stays `InProgress`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-too-long-explanation-keeps-its-answer` | Built; ac4 and ac5 wait for the PM | The node's own check passes: `uv run pytest packages/debate_core/tests/application -k "structured or selection"` → 146 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: only-fault answers are kept, with no second call | PASS | `test_long_explanation_of_a_selection.py`. Red first, against code that did nothing: 14 failed, 20 passed. Now 35 passed |
| ac2: any other fault is repaired as before, copied text in the part cut off included | PASS | The same file. Red first, against a rule that kept the answer without the checks its length had hidden: 10 failed, 24 passed. Now 35 passed |
| ac3: request and key unchanged for every pinned prompt; a saved refusal for length replays under the rule | PASS | The same file checks the request and key of all five pinned prompts and their repairs against values taken at `702d0fa`, before the change. It also replays a saved refusal and checks that its file is untouched |
| ac4: the free replay of every pinned version is here, and the PM has ruled | NOT RUN | The replay is [below](#the-free-replay). The PM's ruling is still to come |
| ac5: reports count and name the rule; prod's named report measures its state under it; the gate passes | NOT RUN | The first part is built and tested (`test_long_explanations_in_reports.py`). The report needs three recorded answers, which wait for the ruling |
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

## What prod's state needs recorded

**Three `card.markup` calls:** `pf-027` and `ld-017` on dev, and `pf-003` on held-out. The other 61 answers are reused.

* `pf-027` and `pf-003` have a new cut.
* **`ld-017` has the same cut but another tag.** `card.markup` is sent the tag, so its request changes too. The spec speaks only of cuts that moved.

**Expected cost: about $0.09 to $0.12,** and up to about $0.25 if all three are repaired. **The cap is $1.90.** The budget guard's worst case, from an offline rehearsal with these options, is $0.876 for the three calls and $0.970 for their
repairs, $1.846 in all.

**I expect prod's state to stay above the gate's floors.** The selection scores are already settled by saved answers. The underlining column is the worst case, with nothing underlined on the three cards.

| Event | Selection F1 (floor) | Underlining recall at worst (floor) |
|---|---|---|
| Policy | 0.667 (0.61) | 0.462 (0.36) |
| LD | 0.718 (0.66) | 0.528 (0.31) |
| PF | 0.496 (0.41) | 0.412 (0.27) |

* **Against `main`'s report,** which the gate uses at a release, the comparison passes even in that worst case. Held-out underlining recall would be 0.543, against 0.425.
* **Against dev's named report,** held-out underlining recall was 0.579 and may fall by 2 points. It fails only if the one new held-out answer finds less than about half of what the last one did.
* **`pf-027` will find none of the coach's underlining.** None of it is in the new cut.

## Files changed

* **`debate_core/evidence`**: `explanations.py` is new and holds the shortening and the rule's revision. `selection_contract.py` gives a kept answer the length its explanation had (`rationale_shortened_from`).
* **`debate_core/application`**: `structured_output.py` keeps the answer and runs the hidden checks. `card_selection.py` turns the rule on for `card.select` and `card.markup`, and for no other prompt.
* **`debate_core/integrations/models/record_replay.py`**: a saved refusal whose one problem is a long explanation goes through the rule. Every other saved refusal replays as recorded.
* **`tests/evals/card_spans`, `scripts/run_card_span_eval.py`, `scripts/compare_evals.py`**: reports count and name the rule, and the comparison says when two reports differ in it.
* **`docs/runbooks/prompt-promotion.md`, `docs/data/card-span-committed-reports.md`**: how to read a report made with the rule, or before it.

No fixture, label, split, card type, prompt, pin, saved answer, committed report or cite code was changed.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 45 | 0 | About 4.5 |

This is more than 25 because the rule decides which evidence is kept. 35 cover the rule: each kind of second fault, both prompts, replay, and five pinned prompts. 8 cover the reports and 2 the comparison.

19 deliberate faults were planted in the code, and the tests caught 18. The other cannot change any result: it lets another field's length through, and the answer is still refused. One of the 18 was missed at first, a saved answer both too
long and cut off, so a case was added for it.

## Checks

| Check | Result |
|---|---|
| Affected set, `--run --slow` | Pass: 12,860 tests, and 12 slow ones. A type annotation in one test file was added afterwards, and that file was run again: 35 passed |
| Ruff, format, lint-imports, thin handlers, prompt lock, links, document descriptions, specs | All pass |
| Command blocks | Pass |
| Pyright, whole project | 0 errors |
| Four committed reports replayed with `--as-recorded` | All reproduce, prod's named report among them |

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

**This waits for the PM's ruling. It has not been run.** It records the three answers, in a few minutes, and can run on any day. Its five outcomes were rehearsed with stand-ins for `aws` and `uv`. It ends with one line that starts with
`SUCCESS` or `STOP`. It writes only to a new folder outside the repo.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t62-a-too-long-explanation-keeps-its-answer
D=${HOME}/.debate-intelligence/t62-long-explanations
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif [ -e ${D} ]; then echo "STOP: ${D} already exists; nothing was run"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif uv run --frozen scripts/run_card_span_eval.py --split all --routing-file config/model_routing.prod.yaml --select-version 1.1.0 --markup-version 2.0.0 --model-mode record --max-cost 1.90 --reuse ${HOME}/.debate-intelligence/t55-markup-on-prods-cuts/cassettes --cassettes ${D}/cassettes --detail ${D}/detail; then echo "SUCCESS: prod's state is recorded under the rule"; else echo "STOP: the recording failed; paste everything above"; fi
```

After a success, a session replays the answers for free and commits the report, which will be
`card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2__explanations-shortened.json`. It then names it in `config/promoted.yaml` and runs the gate's comparison. The present report stays as it is.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
