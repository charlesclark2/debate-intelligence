# Session report: v1-e09-t45-an-underlined-phrase-grows-to-its-sentence

| | |
|---|---|
| Task | `v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` — Code stretches the phrases Sonnet 5.6 underlines to whole sentences, tested once on held-out |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t45-an-underlined-phrase-grows-to-its-sentence.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t45-an-underlined-phrase-grows-to-its-sentence.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` |
| Session status | PARTIAL, waiting for held-out sample 6 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The rule is written and committed (`507aace`), and it meets all five dev conditions, two of them with no room to spare.** Held-out samples 4 and 5 were
recorded [before the PM's go](#held-out-samples-4-and-5-ran-before-the-go), and the PM ruled that they stand. The step is off unless asked for, and dev and prod are unchanged.

* **On dev,** precision goes from 0.473 to 0.519, recall from 0.606 to 0.567, F1 from 0.489 to 0.493 and the average share underlined from 0.574 to 0.489.
  These are v1-e09-t26's figures for the lead, as expected: the cards and answers are the same.
* **The coach's rule is broken once in 60 marked cards.** `ld-009`, sample 4, has every word underlined after the step and 67% before it.
* **Waiting for:** sample 6. Then the seven conditions are read once.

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

## How much of each dev card is underlined

By characters, spaces left out, as the conditions measure it. The averages are over three samples.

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
* No other card is over 0.90 after the step.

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
* **Proposed: $1.25,** which covers that case too. The last row is not worth a cap: it is a broken run, and it should stop.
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
* **What has been seen:** the lines the block prints, which give each sample's selection F1, underline recall and read-text completeness, with and without the step. The
  session has not opened the reports or answers, compared them with the baseline, or worked out any condition.
* **What this closes:** the rule can no longer change (the spec's forbidden list), so question 1's option A is gone for this test.

**The PM's ruling, 2026-12-25,** made from the rule and the dev figures, without having seen the held-out lines:

* Samples 4 and 5 stand, on condition that the first held-out answer is dated after `507aace`. It is, by 7 minutes 53 seconds.
* Sample 6 is recorded once. The cap is $1.25 for all three samples, because the worst likely run needs $1.11.
* The rule stays exactly as committed. Every card with every word underlined is reported before and after the step, on dev and held-out, beside 2.0.0's. The PM weighs it
  when ruling on dev, even if all seven conditions hold, because the coach's rule is that it must never happen.
* ac1's last 12 replays are finished before the result is read.

## Questions for the PM, as asked at the first stop

1. **A card with every word underlined.** The rule cannot change once held-out is recorded, so this needs a ruling first.
   * **A. Add one line to the rule now, and score dev again (free):** when growing would leave no word of the card bare, that card keeps the model's own
     underlining. Recommended, because the coach's rule says never, and a line added after held-out would not have been tested. I have not scored it.
   * **B. Keep the rule as it is,** and read the count on held-out beside the conditions. 2.0.0 does this too, so a check for both could be its own task.
2. **The cap:** $1.25 a sample, in place of the spec's $1.00?

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-underlined-phrase-grows-to-its-sente` | In progress | The rule, the switch and the dev figures are done. Held-out waits for the PM |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the rule is committed with tests shown failing first, before any held-out answer; its dev figures are here; with the step off every committed report still replays | PASS | `507aace`. Red first: 6 of the 7 rule cases and the evaluation's test failed against a step that did nothing. "Already whole" passed, as it should. Dev figures above. All 24 committed reports that can be replayed did so with the step off, and each reproduced: the 12 with dev cards only before the first stop, and the 12 with held-out cards after the PM's go and before any condition was read |
| ac2: the PM's go, three held-out samples, the seven conditions read once | NOT RUN | Two of three samples are recorded, before the go. No condition has been read |
| ac3: the ruling on dev, or the step removed | NOT RUN | Waits for ac2 |
| Node: `pytest tests/evals/card_spans packages/debate_core/tests/evidence -k "markup or sentence"` | NOT RUN | Run at the end. Both changed test files pass, and so does all of `tests/evals/card_spans` (644) |

## Checks run so far

| Command | Result |
|---|---|
| `pytest tests/evals/card_spans` | 644 passed |
| `pytest` on the labelled markup, paragraph edge, sentence and span merge tests | 180 passed |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project), `lint-imports` | Clean. 24 contracts kept |
| Planted breaks in the rule: highlights grown too, only the end grown, only the start grown, phrases not joined, whole paragraph | 5 of 5 caught, each at its own assertion |
| The held-out block, rehearsed on dev with a one-cent cap | With no saved markup it is refused before any call. With the saved answers all three samples end `exit=0`, and every report equals the committed one or the dev replay |

The affected set is left for the final report.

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
* **The three dev reports with the step on are not committed yet.** If the step is removed they could not be replayed. They take seconds to make again.

## Operator follow-ups

### Held-out sample 6, Sonnet 5.6 at medium

**Samples 4 and 5 are done.** This records sample 6, once: about 3 minutes and $0.35, with a cap of $1.25. It starts only with $4.25 left, which keeps $3 for the coach, and
writes only under `~/.debate-intelligence/t45-whole-sentences/`.

* **On 2026-12-25 in Chicago** it sets a daily limit of $30 and a monthly one of $120, for its own usage check and recording. No committed setting changes.
* **From midnight Central** it uses the normal $10 and $100. The date check does not refuse it: $7.19 would be left in the month to date, going by the spending at 21:39.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t45-an-underlined-phrase-grows-to-its-sentence
W=${PWD}
T=${HOME}/.debate-intelligence/t45-whole-sentences
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${T}/routing-sonnet-5-6/routing.yaml
A='DEBATE_MODELS__BUDGET_USD_DAILY=30|DEBATE_MODELS__BUDGET_USD_MONTHLY=120'
if env | grep '^DEBATE_' | grep -qvxE "${A}"; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vxE "${A}" | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${F:h}
  cp ${W}/config/model_pricing.yaml ${F:h}/model_pricing.yaml
  cp ${W}/config/model_routing.dev.yaml ${F}
  printf '  card.markup:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-6\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${F}
  for N in 6; do
    C=${T}/cuts-sample-${N}/cassettes
    O=${T}/sample-${N}/cassettes
    if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-6|    effort: medium')" != 2 ]; then
      echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-6 at effort medium"; break
    fi
    E=(env -u DEBATE_MODELS__BUDGET_USD_DAILY -u DEBATE_MODELS__BUDGET_USD_MONTHLY)
    [ "$(TZ=America/Chicago date +%F)" = 2026-12-25 ] && E=(env DEBATE_MODELS__BUDGET_USD_DAILY=30 DEBATE_MODELS__BUDGET_USD_MONTHLY=120)
    B=$("${E[@]}" DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.25 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 4.25 USD left today or in the month to date [${B}]"; break
    fi
    echo "held-out sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split held-out --select-version 1.4.0 --markup-version 2.2.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    "${E[@]}" "${R[@]}" --whole-sentences --model-mode record --max-cost 1.25 "${P[@]}" --reuse ${C} && "${R[@]}" --whole-sentences --reports ${T}/reports && "${R[@]}" --reports ${T}/reports-as-answered
    X=$?
    echo "held-out sample ${N} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

**Success:** `held-out sample 6 exit=0`, with no `STOP`. Paste back everything it prints.

* **`STOP`** says why, and no further call is made.
* **`exit=1`:** a card quoted text its source does not hold. Paste it, and stop.
* **`exit=2`:** it stopped before scoring, and the line above says why. Paste it.
* **If it is interrupted, or stops for budget,** run the same block again. Saved answers are reused, not paid for twice.
* **`failed validation and was repaired`** is a warning, not a failure.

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
