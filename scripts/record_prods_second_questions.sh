#!/usr/bin/env bash
# Records card.mark_again 1.0.0 for prod's state on golden set version 3 (v1-e09-t68), then replays it.
#
#   bash scripts/record_prods_second_questions.sh
#
# Every first answer is sample 1's, saved by v1-e09-t39, and policy-015's second answer is v1-e09-t58's
# first. The model is asked only about the other cards that come back with every word underlined: two, for
# about $0.05, under a cap of $1.15. A run that stopped can be run again: it pays only for what is missing.
# One use: v1-e09-t68 deletes it when it closes.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

SAVED="${HOME}/.debate-intelligence"
FIRST="${SAVED}/t39-golden-3/prod-state/sample-1/cassettes"
SECOND="${SAVED}/t58-second-answers/policy-015-1/cassettes"
INTO="${SAVED}/t68-prod-asks-again"
ROUTES="config/model_routing.prod.yaml"
CAP="1.15"

stop() {
  echo "STOP: $1"
  exit 1
}

files_in() {
  find "$1/" -type f 2>/dev/null | wc -l | tr -d ' '
}

if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then
  stop "it is Wednesday in Chicago. Run this on another day"
fi
if env | grep -q '^DEBATE_'; then
  stop "a DEBATE_ setting is set in this window. Open a new Terminal window and paste the command again"
fi
if [ "$(files_in "${FIRST}")" != 88 ] || [ "$(files_in "${SECOND}")" != 3 ] ||
  [ "$(files_in "${SAVED}/golden-snapshots")" = 0 ]; then
  stop "the saved answers or the article text are not all on this Mac"
fi
if [ -n "$(git status --porcelain -- prompts config packages scripts tests/evals)" ]; then
  stop "this folder has changes that are not committed"
fi
if grep -q '^prompt_routes:' "${ROUTES}" ||
  [ "$(grep -A7 '^  complex_reasoning:' "${ROUTES}" |
    grep -cxE '    provider: bedrock|    model_id: anthropic.claude-sonnet-4-6|    max_tokens: 16384')" != 3 ]; then
  stop "${ROUTES} does not send every card prompt to Sonnet 4.6 on Bedrock"
fi
if ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  stop "you are signed out of AWS. Run: aws sso login --profile debate-dev-bedrock  Then paste the command again"
fi
LEFT="$(DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c '
import json, sys
limits = json.load(sys.stdin)["data"]["limits"]
left = min(limits[name] for name in ("daily_remaining_usd", "monthly_remaining_usd", "accrued_remaining_usd"))
print("ok" if left >= float(sys.argv[1]) else "short")' "${CAP}")" || LEFT="unread"
if [ "${LEFT}" != ok ]; then
  stop "dev has under ${CAP} USD left today or this month, or its usage could not be read"
fi

evaluate() {
  uv run --frozen python scripts/run_card_span_eval.py --split all --sample 1 --routing-file "${ROUTES}" \
    --select-version 1.1.0 --markup-version 2.0.0 --mark-again-version 1.0.0 \
    --cassettes "${INTO}/cassettes" --detail "${INTO}/detail" "$@"
}

reuse=(--reuse "${FIRST}" --reuse "${SECOND}")
if [ -d "${INTO}/cassettes/complex_reasoning" ]; then
  reuse+=(--reuse "${INTO}/cassettes")
fi
evaluate --model-mode record --max-cost "${CAP}" "${reuse[@]}" ||
  stop "the recording did not finish. The answers it has are kept. Send the session everything above"
evaluate --reports "${INTO}/reports" ||
  stop "the recording does not replay. Its answers are kept. Send the session everything above"
echo "SUCCESS: prod's report with the second question on is recorded. Send the session everything above"
