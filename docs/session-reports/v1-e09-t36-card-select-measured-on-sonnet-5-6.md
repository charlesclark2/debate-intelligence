# Session report: v1-e09-t36-card-select-measured-on-sonnet-5-6

| | |
|---|---|
| Task | `v1-e09-t36-card-select-measured-on-sonnet-5-6` — card.select on Sonnet 5.6 is measured against dev's Sonnet 5.5 on the golden cards |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t36-card-select-measured-on-sonnet-5-6.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t36-card-select-measured-on-sonnet-5-6.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t36-card-select-measured-on-sonnet-5-6` |
| Session status | PARTIAL (dev split recorded, effort named; waiting for the held-out recordings) |

## Summary

The dev split is recorded and replayed, and the effort for the held-out recordings is **high**, named
from the dev split alone ([the choice](#dev-split-results-and-the-effort-named-2026-12-22)). The
held-out split is not recorded yet, so nothing here says whether dev should move.
Sonnet 5.6 is priced, and `config/candidate_routing.claude-5-6.yaml` is dev's routing file with one
value changed, card.select's model. An answer that stops with `schema_enforcement_failed` or
`max_tokens` goes to the repair and is never accepted. The adapter already did that, so those tests
passed without a code change, and planted breaks show they can fail. The runner now refuses to record on
a Claude route that names no effort. The phase stays InProgress: ac3 and ac4 need the last three of
the operator's nine blocks [below](#operator-follow-ups) and then the PM's ruling. No session made a model call, and dev's
and prod's files are unchanged.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| The spec's one node (price, route, record, compare, rule) | PARTIAL | Its acceptance command passes. The recordings, the comparison and the ruling are stage 2. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: priced; the candidate file sends card.select and its repair to Sonnet 5.6 at a named effort, every other call where dev sends it; red first; dev and prod unchanged | PASS | Red first: 7 cases failed for want of the price, the file and the refusal ([the runs](#red-runs-and-planted-breaks)). They pass now: 3 in `test_routing_policy.py`, 1 in `test_usage.py`, 1 in `test_run_card_span_eval_claude_routes.py`, 2 in `test_card_span_runner.py`. `git diff --stat origin/dev -- config/model_routing.dev.yaml config/model_routing.prod.yaml config/promoted.yaml config/eval_thresholds.yaml config/profiles` prints nothing |
| ac2: a stop with `schema_enforcement_failed` or `max_tokens` goes to the repair and is never accepted | PASS | `test_stopped_card_select_answers.py`, 21 passed. **All 21 already passed on the adapter as it was**: they needed the new routing file and no code change. Accepting either stop reason fails 8 of them |
| ac3: the operator's recordings, replayed, committed, compared | NOT RUN | Half done: the first call and the five dev-split recordings are made, and each replay reproduces its recording. Held-out, the committed reports and the comparison remain |
| ac4: the PM's ruling recorded | NOT RUN | Needs ac3's comparison and the PM's ruling |
| Node: `uv run pytest tests/evals/card_spans tests/scripts packages/debate_core/tests -k "card_span or routing or pricing or claude"` | PASS | 756 passed in 77.80s |

Other checks:

| Check | Result |
|---|---|
| `hard_stop.py 600 affected_tests.py --run --slow` | `7996 passed` in 556 s over 260 files, no failure. The 600-second limit then stopped the run (exit 124) just after the one slow test it reaches had passed, before its summary. That slow part, run again alone through the same function: `1 passed`, exit 0. v1-e41-t38's race did not show |
| `ruff format --check .`, `ruff check .` | clean |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 23 kept, 0 broken |
| `validate_specs.py` | OK, 706 tasks |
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

The `max_tokens` row matters in stage 2: cut-off answers have to be counted by stop reason, not by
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

**For the PM, before the ruling:** a refused card scores 0 for selection even when its selection was good, and
card.markup refuses different cards from run to run. With one sample per arm, one such refusal on held-out's
10 cards can move an arm's selection F1 by up to 0.10. The comparison will give the ruled figure, and beside it
the figure without the cards either arm refused.

## Files changed

* `config/model_pricing.yaml`: the `claude-sonnet-5-6` price.
* `config/candidate_routing.claude-5-6.yaml` (new): dev's routes, card.select on Sonnet 5.6 at high.
* `scripts/run_card_span_eval.py`: refuses to record on a Claude route that names no effort.
* `packages/debate_core/tests/integrations/claude_platform/test_stopped_card_select_answers.py` (new),
  `.../models/test_routing_policy.py`, `.../models/test_usage.py`,
  `tests/scripts/test_run_card_span_eval_claude_routes.py`,
  `tests/evals/card_spans/test_card_span_runner.py`: the tests above.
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
* **Dev and held-out cards go into separate cassette roots,** as ac3 asks. If the comparison needs one
  report over all 30 cards, stage 2 replays from a merged copy of the two.
* **A failed recording is not run again.** Its folder makes the block refuse, and for held-out a second
  try would break the once-per-version rule. The session decides from what was pasted.

## Operator follow-ups

Nine blocks, one step each, run from this worktree in this order.

| Day | Blocks | Expected cost |
|---|---|---|
| 1: Tuesday 2026-12-22 | 1 to 6: the first call and the five dev-split recordings | **Done**, $5.47 |
| Then | The session names the effort from the dev split | **Done**: high |
| Also Tuesday 2026-12-22, at the operator's request; otherwise Thursday 2026-12-24 or later, not a Wednesday | 7 to 9: the three held-out recordings | about $2.50 |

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

### What stage 2 does

It replays each recording offline, commits and pins the reports,
and writes the paired comparison in `docs/data/`: selection F1 with intervals by split and card
type, underline recall, refusals, repairs, cut-off answers, tokens and cost. It then applies the rule for each
version and puts it to the PM. Highlight figures are reported and decide nothing (the coach's priority of
2026-12-21).

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
