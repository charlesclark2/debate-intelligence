# Session report: v1-e09-t36-card-select-measured-on-sonnet-5-6

| | |
|---|---|
| Task | `v1-e09-t36-card-select-measured-on-sonnet-5-6` — card.select on Sonnet 5.6 is measured against dev's Sonnet 5.5 on the golden cards |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t36-card-select-measured-on-sonnet-5-6.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t36-card-select-measured-on-sonnet-5-6.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t36-card-select-measured-on-sonnet-5-6` |
| Session status | COMPLETE |

## Summary

**Neither card.select version meets dev's rule on Sonnet 5.6, and the PM ruled that dev does not move.** On the 10 held-out cards, selection F1 changes by -0.001 for 1.2.0 (dev's version) and by -0.014 for
1.4.0; the rule asks for an improvement. Sonnet 5.6 refused no held-out card, misquoted nothing, and costs about a
quarter more for selection at high effort. The full comparison is in
[`docs/data/card-select-sonnet-5-6.md`](../data/card-select-sonnet-5-6.md). All eight recordings replay, and their
reports are committed and pinned. All four criteria pass, and the
[ruling](#the-pms-ruling-2026-12-22-ac4) is recorded. The Goal is Succeeded. The new Sonnet 5.5 sample scored below
v1-e09-t16's for the same configuration, and [the reason](#why-120-on-sonnet-55-scored-0658-on-2026-12-15-and-0570-here)
is mostly one card answered differently. Dev's and prod's files are unchanged, and no session made a model call.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| The spec's one node (price, route, record, compare, rule) | DONE | Its acceptance command passes; recorded, compared and ruled. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: priced; the candidate file sends card.select and its repair to Sonnet 5.6 at a named effort, every other call where dev sends it; red first; dev and prod unchanged | PASS | Red first: 7 cases failed for want of the price, the file and the refusal ([the runs](#red-runs-and-planted-breaks)). They pass now: 3 in `test_routing_policy.py`, 1 in `test_usage.py`, 1 in `test_run_card_span_eval_claude_routes.py`, 2 in `test_card_span_runner.py`. `git diff --stat origin/dev -- config/model_routing.dev.yaml config/model_routing.prod.yaml config/promoted.yaml config/eval_thresholds.yaml config/profiles` prints nothing |
| ac2: a stop with `schema_enforcement_failed` or `max_tokens` goes to the repair and is never accepted | PASS | `test_stopped_card_select_answers.py`, 21 passed. **All 21 already passed on the adapter as it was**: they needed the new routing file and no code change. Accepting either stop reason fails 8 of them |
| ac3: the operator's recordings, replayed, committed and pinned; the comparison with the rule in docs/data | PASS | Nine operator runs on 2026-12-22, each `exit=0`, held-out once per version. Eight replays printed `this replay reproduces the recording`, and the eight committed reports each reproduce with `--as-recorded`. Pinned in `test_card_span_runner.py` (red first: `1 failed, 99 passed`, the eight reports unlisted; then `221 passed` with the new rule test). The rule is in `docs/data/card-select-sonnet-5-6.md` |
| ac4: the PM's ruling recorded; with no move, dev's files unchanged | PASS | [The ruling](#the-pms-ruling-2026-12-22-ac4), no move. `git diff --stat origin/dev -- config/model_routing.dev.yaml config/profiles packages/debate_core/tests/integrations/models/test_dev_routing.py` prints nothing |
| Node: `uv run pytest tests/evals/card_spans tests/scripts packages/debate_core/tests -k "card_span or routing or pricing or claude"` | PASS | 795 passed in 52.13s, after the sync |

Other checks:

| Check | Result |
|---|---|
| The affected set, after the last change and the sync onto dev | Run as two commands side by side, so the 600-second limit cut neither. `hard_stop.py 600 affected_tests.py --run`: `9305 passed, 2 xfailed` over 295 files, exit 0 after 489 s. Its slow tests, through the same script's `run_slow_tests`: exit 0, `1 passed`. Only this report changed afterwards. v1-e41-t38's race did not show |
| `ruff format --check .`, `ruff check .` | clean |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 23 kept, 0 broken |
| `validate_specs.py` | OK, 708 tasks |
| `check_thin_handlers.py`, `docs_index.py --check-descriptions`, `check_links.py` | OK |
| `check_command_blocks.py --base origin/dev` | OK |

### Sonnet 5.6 in Anthropic's documentation

Read 2026-12-21. Nothing disagrees with the spec.

| Fact | Page under `platform.claude.com/docs/en/` |
|---|---|
| $2 input and $10 output per million tokens, as Sonnet 5.5; no higher price for a long prompt | `about-claude/pricing` |
| Default effort is medium (Sonnet 5.5's is high), and the levels are calibrated differently | `build-with-claude/effort` |
| Thinking cannot be turned off, and it counts toward `max_tokens` | `build-with-claude/effort`, the migration guide |
| `schema_enforcement_failed` comes as a 200, is billed, and its content can be cut short, empty or absent: discard it | `build-with-claude/structured-outputs/output-that-never-matches` |
| A structured answer can stop with `max_tokens` **before** it reaches the limit | `build-with-claude/structured-outputs/later-models` |
| Another model answers only when the request asks for it, with `fallbacks` and a beta header | the refusals and fallback page |

The `max_tokens` row matters to the comparison: cut-off answers have to be counted by stop reason, not by
token count.

### Red runs and planted breaks

**Red run.** With the tests written and nothing else changed, 28 cases failed. Seven failed for ac1's
reasons: no price, no file, or a recording that went on to build its router with no effort named. The
other 21 are ac2's, and they failed only because the routing file did not exist, which says nothing about
the adapter. So ac2 rests on the planted breaks.

**Planted breaks.** Each was made alone on the committed code and then restored. All 12 were caught.

| Break | Caught by |
|---|---|
| The adapter accepts `schema_enforcement_failed` | 8 cases |
| The adapter accepts `max_tokens` | 8 cases |
| A cassette drops why its answer was refused | 6 replay cases |
| The adapter sends no effort | 13 cases |
| The adapter asks for `fallbacks` | 1 |
| The adapter sends the fallback beta header | 1 |
| The runner checks only the class route's effort | 1 |
| The runner checks only the prompt routes' effort | 1 |
| The candidate file names no effort | 15 cases |
| The candidate file raises `max_tokens` | 2 |
| The candidate file moves card.markup too | 2 |
| Sonnet 5.6's output priced at $15 per million | 1 |

## Dev-split results, and the effort named (2026-12-22)

The operator ran blocks 1 to 6 on 2026-12-22, for $5.47. The first call was accepted ($0.000636). Each
recording ended `record exit=0`, and each offline replay printed `this replay reproduces the recording`.
Every arm has unsupported text 0.000.

| Dev split, 20 cards | Selection F1 | Underline recall | Read-text completeness | Refused | Repairs | Cost |
|---|---|---|---|---|---|---|
| 1.2.0, Sonnet 5.5 at high (baseline) | 0.573 | 0.383 | 0.375 | 1 (`ld-016`) | 6 | $0.9310 |
| 1.2.0, Sonnet 5.6 at medium | 0.584 | 0.338 | 0.340 | 2 (`ld-009`, `pf-008`) | 5 | $1.2159 |
| 1.2.0, Sonnet 5.6 at high | 0.668 | 0.373 | 0.392 | 0 | 8 | $1.3127 |
| 1.4.0, Sonnet 5.6 at medium | 0.633 | 0.283 | 0.324 | 0 | 3 | $0.9158 |
| 1.4.0, Sonnet 5.6 at high | 0.670 | 0.362 | 0.366 | 0 | 4 | $1.0972 |

**High against medium, card by card** (`compare_card_span_reports.py`, 95% intervals by article):

| Version | Selection F1 | Interval | Underline recall | Interval |
|---|---|---|---|---|
| 1.2.0 | +0.084 | -0.007 to +0.203 | +0.036 | -0.053 to +0.128 |
| 1.4.0 | +0.037 | +0.001 to +0.100 | +0.079 | -0.010 to +0.187 |

**The effort named is high, for both versions.** It is ahead on selection and underlining for each, and it
is the effort the baselines were recorded at, so held-out will differ from them in the model alone.

**The evidence is thin.**

* On 1.2.0 nearly all of the gap is medium's two refused cards, which score 0. Without them the difference
  is +0.008 over 18 cards. Neither refusal was card.select's.
* On 1.4.0 four cards rose, none fell by more than 0.005, and one card (`pf-022`, +0.55) makes most of the
  difference.
* High costs about $0.10 (1.2.0) to $0.18 (1.4.0) more over the 20 cards.

**card.select answered cleanly.** None of its 100 answers on either model was repaired, cut off or stopped by
the schema; Sonnet 5.6's longest was 2,509 output tokens against the 16,384 limit. All 26 repairs, and the
three refusals, were card.markup's on Sonnet 4.6, one of them a repair cut off at `max_tokens`.

**A caution carried to held-out:** a refused card scores 0 for selection even when its selection was good, and
card.markup refuses different cards from run to run. With one sample per arm, one such refusal on held-out's
10 cards can move an arm's selection F1 by up to 0.10. In the event no
held-out card was refused in this task's recordings.

## Held-out results, and the rule (2026-12-22)

The operator ran blocks 7 to 9 the same day, for $2.32; the day's recordings came to $7.80 of dev's $10.

| Held-out, 10 cards, at high | Selection F1 | Underline recall | Refused | Repairs | Cost |
|---|---|---|---|---|---|
| 1.2.0, Sonnet 5.5 (baseline, sample 4) | 0.570 | 0.351 | 0 | 1 | $0.8132 |
| 1.2.0, Sonnet 5.6 | 0.569 | 0.315 | 0 | 1 | $0.7666 |
| 1.4.0, Sonnet 5.6 | 0.549 | 0.280 | 0 | 1 | $0.7446 |

| card.select | Difference in selection F1 | 95% interval | Rule |
|---|---|---|---|
| 1.2.0 | -0.001 | -0.086 to +0.080 | not met: no improvement |
| 1.4.0, against v1-e09-t17's three samples (0.563) | -0.014 | -0.075 to +0.045 | not met: no improvement |

1.2.0's gain on dev (+0.095) did not carry to held-out. One sample per arm on 10 cards cannot rule out a small gain:
recordings of one configuration differ by up to 0.11 on these cards.

## Why 1.2.0 on Sonnet 5.5 scored 0.658 on 2026-12-15 and 0.570 here

card.select 1.2.0 on Sonnet 5.5 at high scored 0.658 on held-out in v1-e09-t16
([card-span-select-candidates.md](../data/card-span-select-candidates.md)) and 0.570 in this task's sample 4. **The drop is different answers to
the same requests, and one card, `ld-011`, makes most of it.** Neither the cut edges nor refusals caused it.

| Held-out card | 2026-12-15 (v1-e09-t16) | 2026-12-22 (sample 4) | Difference |
|---|---|---|---|
| `ld-011` | 0.772 | 0.000 | -0.772 |
| `pf-021` | 0.171 | 0.090 | -0.081 |
| `pf-014` | 1.000 | 0.922 | -0.078 |
| `ld-015` | 0.645 | 0.692 | +0.047 |
| the other six | as before | as before | 0.000 |
| **Mean of the 10** | **0.658** | **0.570** | **-0.088** |

**Measured,** from the committed reports and by scoring the recorded card.select answers again offline:

| What could have changed | Its part of the -0.088 | How it was measured |
|---|---|---|
| v1-e09-t25's cut edges | **+0.025** | Each sample's answers scored with the move off and on. It moves none of the 2026-12-15 cuts. In sample 4 it moves one, `policy-005`, by +0.252; without it sample 4 would be 0.544 |
| card.markup refusals | **0** | No held-out card was refused in either sample |
| Different card.select answers | **-0.114** | What is left: both samples with the move off, 0.658 and 0.544. `ld-011` alone is -0.077 |

* **The requests were the same.** For all 10 cards the recorded request, the prompt's text, the model, the effort and
  the billed input tokens are equal in the two samples.
* **`ld-011` has two answers that recur.** The coach's passage was cut on 2026-12-15 and in v1-e09-t17's samples 2 and
  3; a passage that shares nothing with it was cut in v1-e09-t17's sample 1 and in sample 4.

**Inferred:** that the answers differ by sampling, the model's own variation from call to call. The same requests and
`ld-011`'s wrong answer already appearing on 2026-12-17 both point to it. A change to the model on Anthropic's side
between the two days cannot be ruled out from recordings.

**What it means for the rule.** The one new sample is a low draw for 1.2.0, not a high one. With the move on, its five
recordings score 0.658, 0.550, 0.628, 0.648 and 0.570, a mean of 0.611, and Sonnet 5.6's single 0.569 is 0.042 below
that. So a luckier baseline would not have helped Sonnet 5.6. This is a check, not the ruled comparison.

## Held-out cards refused, by arm

| card.select | Model, at high | Sample | Refused of 10 | Which |
|---|---|---|---|---|
| 1.2.0 | Sonnet 5.5 | 2026-12-15 (v1-e09-t16) | 0 | none |
| 1.2.0 | Sonnet 5.5 | v1-e09-t17's 1, 2 and 3 | 0, 0, 0 | none |
| 1.2.0 | Sonnet 5.5 | 4, **the ruled baseline** | 0 | none |
| 1.2.0 | Sonnet 5.6 | the one recording | 0 | none |
| 1.4.0 | Sonnet 5.5 | v1-e09-t17's 1, 2 and 3, **the ruled baseline** | 1, 0, 0 | `pf-001`, in sample 1 |
| 1.4.0 | Sonnet 5.6 | the one recording | 0 | none |

`pf-001`'s refusal was card.markup's; its selection, scored alone, is 0.742. Counting it would raise the 1.4.0 baseline
from 0.563 to 0.588 and put Sonnet 5.6 0.038 below it instead of 0.014. The result is the same.

## The PM's ruling (2026-12-22, ac4)

* **Q1, A: dev's card.select route does not move.** It stays on Sonnet 5.5 at effort high. Neither version meets the
  rule, and Sonnet 5.6 costs more. Dev's and prod's files stay unchanged.
* **Q2, A: the PM files an E09 follow-up** in the next PM batch: also score the selection of a card that card.markup
  refused. It is not built here.
* **Dev keeps 1.2.0.** Its provisional revert is not triggered: 0.569555 is not below the hybrid's 0.568758.
* **Before closing,** the PM asked for the two sections above, from the committed reports and existing cassettes only.

**One fact found after that ruling:** sample 4's 0.569555 includes v1-e09-t25's cut edges, which dev runs. Without them
it is 0.544. The hybrid's figure is the same either way, since none of its cuts move. So today's code is compared with
today's code and the trigger holds, by 0.0008 on one sample. 1.2.0's five samples average 0.611.

## Files changed

* `config/model_pricing.yaml`: the `claude-sonnet-5-6` price.
* `config/candidate_routing.claude-5-6.yaml` (new): dev's routes, card.select on Sonnet 5.6 at high.
* `scripts/run_card_span_eval.py`: refuses to record on a Claude route that names no effort.
* `packages/debate_core/tests/integrations/claude_platform/test_stopped_card_select_answers.py` (new),
  `.../models/test_routing_policy.py`, `.../models/test_usage.py`,
  `tests/scripts/test_run_card_span_eval_claude_routes.py`,
  `tests/evals/card_spans/test_card_span_runner.py`: the tests above, and the eight reports' pins.
* `tests/evals/baselines/card_spans/`: eight reports, each a JSON and a Markdown file.
* `tests/evals/card_spans/test_card_select_on_sonnet_5_6.py` (new): recomputes the rule from the reports.
* `docs/data/card-select-sonnet-5-6.md` (new), `docs/data/card-span-committed-reports.md`: the comparison, and the
  eight reports listed as reproducing.
* `docs/runbooks/claude-api-provider.md`: names the new file and the effort rule.

## Deviations from the spec

None.

## Decisions and assumptions

* **High is the committed file; both arms run from a copy.** Each Sonnet 5.6 block copies the candidate
  file and the price file outside the checkout, sets the effort there, and stops unless the copy sends
  card.select to Sonnet 5.6 at that effort.
* **The runner refuses a missing effort.** Before this, a Claude route without one could be recorded, and
  neither the report nor the cassettes would have said which effort was measured.
* **No fallback is held at the request.** The tests pin that no call carries `fallbacks` or a beta header.
  The adapter does not compare the `model` field of a response with the route's model, so a cassette names
  the model that was asked. Without `fallbacks` the documentation gives no way for the two to differ.
* **The Sonnet 5.5 baseline is sample 4.** Samples 1 to 3 are v1-e09-t17's committed names.
* **Dev and held-out cards go into separate cassette roots,** as ac3 asks. The
  comparison takes both reports as one arm, so no merged recording was needed.
* **A failed recording is not run again.** Its folder makes the block refuse, and for held-out a second
  try would break the once-per-version rule. The session decides from what was pasted.

## Operator follow-ups

**All nine blocks ran on 2026-12-22; nothing is left to run.** They are kept as the record.

| Day | Blocks | Expected cost |
|---|---|---|
| 1: Tuesday 2026-12-22 | 1 to 6: the first call and the five dev-split recordings | **Done**, $5.47 |
| Then | The session names the effort from the dev split | **Done**: high |
| Also Tuesday 2026-12-22, at the operator's request; otherwise Thursday 2026-12-24 or later, not a Wednesday | 7 to 9: the three held-out recordings | **Done**, $2.32 |

**Costs and times** come from Sonnet 5.5's committed reports: $0.80 to $1.16 for a dev-split recording and
$0.63 to $0.89 for a held-out one, at about 4 to 8 minutes and 2 to 5 minutes. Sonnet 5.6 costs the same per
token, but how much it thinks is not known yet, so its figures may differ. 1.4.0 was never recorded at medium, so
block 5's figure is a guess from the others.

**Room for the coach's cuts.** Each dev-split block needs $4.00 left, both today and in the month to date: its
$2 cap plus $2 for the coach. The held-out blocks need only their $1.50 cap: the operator asked on 2026-12-22 to
run them the same day, and about $4.52 was left after block 6. At about $2.50 for the three, about $2 stays for
the coach. Dev's $10 limit is not raised. If a block stops for budget on day 1,
run it and the ones after it on Thursday, and move the held-out blocks to a later day.

**Every recording block stops before any call** on a Wednesday, with a `DEBATE_` override in the shell, if
its folder exists, without a `debate-dev-bedrock` session, on a short or unreadable budget, or if the routing
file does not name the expected model and effort. Folders go under
`~/.debate-intelligence/t36-select-sonnet-5-6/`. Nothing is committed.

**Success, for blocks 2 to 9:** a `dev budget left: … USD; card.select on <model> at effort <effort>` line,
a line with the cost and selection F1, and `… record exit=0`. Paste back everything printed.

* `exit=1`: scored, but a card quoted text its snapshot does not hold. Paste it and stop.
* `exit=2`: stopped before scoring, and the line above says why. Paste it and do not run that block again.
* `STOP:`: no call was made.

### 1. One priced call on the candidate file

Under a cent, a few seconds. Success: one `accepted` row for `claude-sonnet-5-6` with its tokens and cost,
then `first call exit=0`. If it is not accepted, stop there. It asks a one-word question, so card.select's own
answer schema is first tried by block 2; if the API refuses it, block 2 stops with `exit=2`.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no model call on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
else
  DEBATE_ENV=dev uv run --frozen python -m debate_core.integrations.claude_platform.first_call --routing-file config/candidate_routing.claude-5-6.yaml; echo "first call exit=$?"
fi
```

### 2. Dev split, 1.2.0 on Sonnet 5.6 at medium

About $0.80, 4 to 8 minutes.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/dev-1.2.0-sonnet-5-6-medium
E=medium
F=${T}/routing-${E}/routing.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${T}/routing-${E}
  cp ${W}/config/model_pricing.yaml ${T}/routing-${E}/model_pricing.yaml
  sed "s/^    effort: high$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-6.yaml > ${F}
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.00 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-6|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-6 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 4.00 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-6 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 2 --split dev --select-version 1.2.0 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "dev 1.2.0 medium record exit=$?"
  fi
fi
```

### 3. Dev split, 1.2.0 on Sonnet 5.6 at high

About $1.00, 4 to 8 minutes.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/dev-1.2.0-sonnet-5-6-high
E=high
F=${T}/routing-${E}/routing.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${T}/routing-${E}
  cp ${W}/config/model_pricing.yaml ${T}/routing-${E}/model_pricing.yaml
  sed "s/^    effort: high$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-6.yaml > ${F}
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.00 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-6|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-6 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 4.00 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-6 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 2 --split dev --select-version 1.2.0 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "dev 1.2.0 high record exit=$?"
  fi
fi
```

### 4. Dev split, the 1.2.0 baseline on Sonnet 5.5 at high

About $1.00, 4 to 8 minutes. It runs on dev's own routing file.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/dev-1.2.0-sonnet-5-5-high
E=high
F=${W}/config/model_routing.dev.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.00 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-5|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-5 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 4.00 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-5 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 2 --split dev --select-version 1.2.0 --sample 4 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "dev baseline record exit=$?"
  fi
fi
```

### 5. Dev split, 1.4.0 on Sonnet 5.6 at medium

About $0.90, 4 to 8 minutes.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/dev-1.4.0-sonnet-5-6-medium
E=medium
F=${T}/routing-${E}/routing.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${T}/routing-${E}
  cp ${W}/config/model_pricing.yaml ${T}/routing-${E}/model_pricing.yaml
  sed "s/^    effort: high$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-6.yaml > ${F}
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.00 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-6|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-6 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 4.00 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-6 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 2 --split dev --select-version 1.4.0 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "dev 1.4.0 medium record exit=$?"
  fi
fi
```

### 6. Dev split, 1.4.0 on Sonnet 5.6 at high

About $1.10, 4 to 8 minutes. Then paste the results back and wait.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/dev-1.4.0-sonnet-5-6-high
E=high
F=${T}/routing-${E}/routing.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${T}/routing-${E}
  cp ${W}/config/model_pricing.yaml ${T}/routing-${E}/model_pricing.yaml
  sed "s/^    effort: high$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-6.yaml > ${F}
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.00 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-6|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-6 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 4.00 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-6 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 2 --split dev --select-version 1.4.0 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "dev 1.4.0 high record exit=$?"
  fi
fi
```

### 7. Held-out, 1.2.0 on Sonnet 5.6

Until 2026-12-22 blocks 7 and 8 stopped with `STOP: the session has not named the effort yet`; high is now
filled in. About $0.95, 2 to 5 minutes. Once only.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/held-out-1.2.0-sonnet-5-6
E=high
F=${T}/routing-${E}/routing.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${T}/routing-${E}
  cp ${W}/config/model_pricing.yaml ${T}/routing-${E}/model_pricing.yaml
  sed "s/^    effort: high$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-6.yaml > ${F}
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=1.50 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-6|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-6 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 1.50 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-6 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 1.5 --split held-out --select-version 1.2.0 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "held-out 1.2.0 record exit=$?"
  fi
fi
```

### 8. Held-out, 1.4.0 on Sonnet 5.6

About $0.85, 2 to 5 minutes. Once only.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/held-out-1.4.0-sonnet-5-6
E=high
F=${T}/routing-${E}/routing.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${T}/routing-${E}
  cp ${W}/config/model_pricing.yaml ${T}/routing-${E}/model_pricing.yaml
  sed "s/^    effort: high$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-6.yaml > ${F}
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=1.50 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-6|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-6 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 1.50 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-6 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 1.5 --split held-out --select-version 1.4.0 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "held-out 1.4.0 record exit=$?"
  fi
fi
```

### 9. Held-out, the 1.2.0 baseline on Sonnet 5.5 at high

About $0.70, 2 to 5 minutes.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t36-card-select-measured-on-sonnet-5-6
T=${HOME}/.debate-intelligence/t36-select-sonnet-5-6
R=${T}/held-out-1.2.0-sonnet-5-5-high
E=high
F=${W}/config/model_routing.dev.yaml
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif [ -e ${R} ]; then
  echo "STOP: ${R} exists, so this recording was already started"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=1.50 else "short", f"{m:.2f}")')
  if [ "$(grep -A5 '^  card.select:' ${F} | grep -cxE "    model_id: claude-sonnet-5-5|    effort: ${E}")" != 2 ]; then
    echo "STOP: ${F} does not send card.select to claude-sonnet-5-5 at effort ${E}"
  elif [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 1.50 USD left today or in the month to date [${B}]"
  else
    echo "dev budget left: ${B#* } USD; card.select on claude-sonnet-5-5 at effort ${E}"
    uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 1.5 --split held-out --select-version 1.2.0 --sample 4 --routing-file ${F} --cassettes ${R}/cassettes --detail ${R}/detail; echo "held-out baseline record exit=$?"
  fi
fi
```

**How the blocks were checked.** `aws`, `uv` and `date` were replaced by stand-ins and `HOME` by an empty
folder. Each recording block stopped on a Wednesday, an override, no session, a short budget and an unreadable
one, recorded once when clear, and refused a second run. The stop for a wrong model or effort was tried on
block 4. The real runner accepted each recording block's arguments as far as the point where it
would build its router.

## Follow-up work

* **card.markup's failed repairs decide some selection scores.** Every repair and refusal here was card.markup's on
  Sonnet 4.6, and a refused card scores 0 for selection. A comparison that also scores the selection of a refused card
  would keep that noise out of a card.select measurement. The PM files it in E09 (Q2).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** Claude (PM), 2026-12-22

**Notes:** Complete: ac1 to ac4 pass. Reviewed from the report's text; the PM did not rerun its tests or open the new reports.

* **Ruling, recorded as given.** Q1 A: dev's card.select stays on Sonnet 5.5 at effort high. Q2 A: the PM files the E09 follow-up that also scores the selection of a card that card.markup refused. Dev keeps 1.2.0.
* **Checked by the PM.** The cost totals, the means and the parts of the -0.088 recompute from the report's own figures. Against the reports already on dev: the 2026-12-15 figures for ld-011, pf-021, pf-014 and ld-015, ld-011's zero in v1-e09-t17's sample 1, the policy-005 effect of +0.252, and pf-001's refusal in 1.4.0's sample 1 all match.
* **The 0.658 and 0.570 question is answered.** Different answers to the same requests explain it, and ld-011 alone is -0.077 of the -0.088. That the cause is sampling is an inference, as the report says.
* **What follows from it.** One sample per arm on 10 held-out cards cannot settle a difference of this size. The PM weighs that when ruling on the samples v1-e09-t26 proposes, before any recording.
* **The affected set** ran as two commands, the main run and its slow tests, each to the end. Accepted.
* **Sync:** none needed. dev has moved only by a refresh of ROADMAP.md since the session's sync, as of 2026-12-22 02:05 CT.
