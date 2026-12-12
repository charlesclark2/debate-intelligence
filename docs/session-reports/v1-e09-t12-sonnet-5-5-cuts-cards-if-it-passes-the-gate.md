# Session report: v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate

| | |
|---|---|
| Task | `v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate` — Sonnet 5.5 is measured on the golden cards, and dev's card cutting moves to it if it clears main's thresholds |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

* **A report records the route's provider and effort** (`5d856ff`). Sonnet 5.5 is recorded at two
  effort levels on one model id, and the promotion gate (`scripts/compare_evals.py`) already matches a
  report's `route.effort` with prod's route. A report that left effort out would fail that check the
  day a promotion moved prod to 5.5 at a level. An `--as-recorded` replay of an earlier report takes
  neither key, so every committed baseline replays as before. The run's last line now also gives the
  cost and the split's headline macro figures, so a recording's figures can be pasted back without
  opening the local detail.
* **The recordings run this worktree's harness from the main checkout**, as
  `docs/runbooks/claude-api-provider.md` runs worktree code: `uv run --frozen --project <worktree>`,
  with the worktree's script named by absolute path. The settings, and so the key, come from the
  folder the run starts in. Before that, the worktree venv needed `uv sync --all-packages --frozen
  --offline` (from uv's cache), because it was created before t23 added the Anthropic SDK. The shape
  was checked offline from the main checkout in replay mode against empty scratch folders. It stopped
  at `no cassettes for the complex_reasoning route ...: record them first`, exit 2, after loading the
  corpus, the split, the prompts, the routing copy and its pricing.

* **Started blocked (2026-12-11).** v1-e05-t23, a prerequisite, was not merged when the session
  opened: PR #1012 was open with CI running, and its Goal was `Pending` on dev. No work beyond what is
  listed here was done before it merged.
* **How the installed build finds the Claude API key** (read from t23's branch, nothing run). The key,
  `providers.anthropic_api_key`, is read from only two places. One is an exported
  `DEBATE_PROVIDERS__ANTHROPIC_API_KEY`. The other is the `.env` at the root of the checkout around the
  working folder, or, outside any checkout, the working folder's own `.env` (`_default_dotenv_path` in
  `settings.py`). The per-user file `~/.debate-research/<env>.env` refuses it by name
  (`USER_CREDENTIAL_EXCLUSIONS`). An installed build run from any other folder fails on the first
  anthropic_api call with "providers.anthropic_api_key is not set"; it does not fall back to Bedrock.
* **PM ruling 1, 2026-12-11:** for Blake, the coach runs the installed build from inside the main
  checkout, and `settings.py` does not change. Allowing the key in the per-user file is a follow-up for
  the PM to file after Blake. Checked the same day: the main checkout's `.env` sets only three provider
  keys (the Claude API, OpenAlex and Semantic Scholar; names listed, no values read). It sets no
  `DEBATE_ENV`, data folder or routing file. So inside the checkout the installed build keeps its dev
  environment, bundled configuration and data, and gains only the keys.
* **PM ruling 2, 2026-12-11:** the spec's description named Claude Platform on AWS. It now names
  provider anthropic_api, the first-party API that the candidate routing file and the recordings use
  (the spec is amended in this branch, with the ruling as a comment).
* **The coach's installed build was behind dev.** It was `1.1.0.dev496` (`240870d`), from before
  v1-e09-t11 (card prompts 1.1.0 promoted) and v1-e09-t10 (snap and merge). On 2026-12-11 the operator
  installed `v1.1.0-dev.505` (`fa71505`) with `scripts/install_channel.sh`. The rehearsal and the real
  install both passed doctor: 47 of 47 integrations import. The PM plans the last reinstall before
  Blake for Wed Dec 16.
* **The Blake key check passed (2026-12-12).** The operator installed `v1.1.0-dev.506` (`b509c48`,
  the first dev build with t23): rehearsal and install both passed doctor, 47 of 47 integrations.
  Then, from inside the main checkout, `debate-research doctor --claude` read `Claude anthropic_api:
  providers.anthropic_api_key: the key is accepted (GET /v1/models)`. The `claude_platform_aws` row
  reads "not set", as expected: nothing routes there.
* **The dev split at two effort levels (recorded 2026-12-12 by the operator).** Both runs: 20 cards,
  40 calls, 0 repairs, unsupported_text_rate 0, 0 refused. Macro means on dev, against Sonnet 4.6 on
  the same prompts (the dev aggregate of the promoted report,
  `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json`):

  | Dev split, macro | Sonnet 4.6 | 5.5 low | 5.5 medium |
  |---|---|---|---|
  | Selection P / R | 0.729 / 0.531 | 0.841 / 0.462 | 0.823 / 0.460 |
  | Selection F1 | 0.515 | **0.552** | 0.534 |
  | Underline P | 0.383 | 0.539 | 0.635 |
  | Underline R | **0.407** | 0.111 | 0.157 |
  | Underline R within selection | **0.662** | 0.245 | 0.301 |
  | Read-text completeness | **0.452** | 0.132 | 0.220 |
  | Need direct | 0.75 | 0.45 | 0.45 |
  | Underline R, Policy / LD / PF | 0.410 / 0.332 / 0.455 | 0.173 / 0.128 / 0.064 | 0.159 / 0.118 / 0.182 |
  | Cost (tokens in / out) | $0.99 | $0.818 (205,470 / 40,709) | $0.867 (205,281 / 45,638) |

* **Effort: medium, on the dev figures alone.** Medium gains 4.6 points of underline recall, 8.8 of
  read-text completeness and 9.6 of underline precision over low. It loses 1.8 points of selection F1,
  inside the gate's 2-point tolerance, and costs 6% more. Underlining is where 5.5 trails Sonnet 4.6
  most, so the level that underlines better is the one to measure. The medium dev replay is committed
  (`tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev.*`):
  replayed offline from the worktree, it gives the recording's figures exactly.
* **Why 5.5 underlines so little: it is the model, not the harness** (read from the local cassettes,
  offsets and counts only). 5.5 keeps the 1.1.0 markup prompt's rules: no character is highlighted
  outside its underline, in either recording or in Sonnet 4.6's. But it underlines a median 12%
  (low) and 15% (medium) of the passages it is given, against 49% for Sonnet 4.6; and it gives about
  2.7 underline spans a card against 4.6's 6.9. No answer was cut off or repaired. The prompt says
  "Underlining is usually less than half of the card"; 5.5 reads it as a ceiling far below half,
  where Sonnet 4.6 and the coaches underline about half. Its selection is more precise than 4.6's
  (0.82 against 0.73) at a little less recall.
* **Expected outcome: 5.5 at 1.1.0 fails the gate on underline recall.** Every event's dev underline
  recall at medium is under its absolute floor on `all` (`config/eval_thresholds.yaml`: Policy 0.31,
  LD 0.18, PF 0.25). For `all` to reach the floors, the held-out cards would need a macro underline
  recall of about 0.69 (Policy, 2 cards), 0.31 (LD, 3) and 0.37 (PF, 5), two to four times the dev
  figures; the held-out 2-point rule needs at least 0.404 overall against Sonnet 4.6's 0.424. The
  PM's order still records held-out once, so the result is measured, not predicted.
* **Main has no promoted state.** `origin/main` was last moved on 2026-11-02 and holds neither
  `config/promoted.yaml` nor `config/eval_thresholds.yaml`. So `compare_evals.py gate` against main
  treats any card change as a first promotion and applies the absolute rules only. It also measures the
  report the head's `config/promoted.yaml` names, which stays Sonnet 4.6's, since this task may not
  change it. The 5.5 report is therefore measured with `compare_evals.py compare`, against the report
  dev's `config/promoted.yaml` names, under dev's thresholds: the state main will hold at the next
  release. Both outputs go in this report.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

### The dev split at two effort levels (handed over 2026-12-12; record Sun Dec 13 to Tue Dec 15)

Once, the two local copies of the candidate routing file, one per effort level, each with the pricing
file beside it (a run prices its calls from the file beside its routing file). They sit outside every
checkout and are never committed. It prints `low: complex_reasoning     effort: low` and the same for
medium.

```zsh
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; for E in low medium; do D=${HOME}/.debate-intelligence/sonnet-5-5-effort-${E}; mkdir -p ${D} && cp ${W}/config/model_pricing.yaml ${D}/model_pricing.yaml && sed "/^  complex_reasoning:/,/^  high_volume:/s/^    effort: medium$/    effort: ${E}/" ${W}/config/candidate_routing.claude-5-5.yaml > ${D}/candidate_routing.yaml && echo "${E}: complex_reasoning $(grep -A6 '^  complex_reasoning:' ${D}/candidate_routing.yaml | grep effort)"; done
```

Then each recording, from the main checkout (so the key in its `.env` is read and never copied) with
this worktree's harness, which writes the provider and effort into the report. Each refuses a Wednesday
and a shell with a `DEBATE_` override. Expected runtime about 8 to 20 minutes each (Sonnet 4.6's 46
calls on this split, sequential), and under $3: the same split cost $0.99 on Sonnet 4.6, whose prices
are half again Sonnet 5.5's. Success is `record exit=0` after two lines, the counts line and the line
giving the cost and the dev split's selection F1, underline recall, read-text completeness and refused
cards. Paste those lines back; nothing else is printed. A run that stops prints one `stopped:` line
and exits 2; paste that instead.

Low effort:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; D=${HOME}/.debate-intelligence/sonnet-5-5-effort-low; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --routing-file ${D}/candidate_routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Medium effort:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; D=${HOME}/.debate-intelligence/sonnet-5-5-effort-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --routing-file ${D}/candidate_routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Both ran on 2026-12-12 and exited 0 (figures under Decisions).

### The Blake key check (2026-12-12, passed)

Reinstall the dev build that carries t23, then run doctor from inside the main checkout (PM ruling 1).
The reinstall takes 1 to 2 minutes and leaves the current install alone if a check fails.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate && scripts/install_channel.sh v1.1.0-dev.506
```

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence && debate-research doctor --claude
```

Success is the `Claude anthropic_api` row reading `the key is accepted (GET /v1/models)`, an unbilled
call. Run the same check again after the Wed Dec 16 reinstall.

### The held-out split, once, at medium effort (handed over 2026-12-12; not on a Wednesday)

Into the medium root beside its dev cassettes, so that `--split all` replays from one root. Never run
twice: a failed candidate is not re-recorded. Expected runtime about 4 to 12 minutes (10 cards, about
20 calls) and about $0.90 (Sonnet 4.6 cost $1.04 on this split), under the $3 cap. Success is
`record exit=0` after the counts line and the cost and figures line, which give the held-out figures;
paste those back.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; D=${HOME}/.debate-intelligence/sonnet-5-5-effort-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --routing-file ${D}/candidate_routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **The installed build finds the Claude API key from any folder** (the PM's ruling 1 (b) of
  2026-12-11, for after Blake). Today the installed build reads `providers.anthropic_api_key` only
  from the environment or from the `.env` of the checkout around the working folder.
  `USER_CREDENTIAL_EXCLUSIONS` in `debate_core/application/settings.py` refuses it in
  `~/.debate-research/<env>.env`, so for Blake the coach runs the installed build from inside the main
  checkout. The smallest change: move `DEBATE_PROVIDERS__ANTHROPIC_API_KEY` from the exclusions to
  `USER_CREDENTIAL_VARIABLES`. The file is already read only when it is owner-only, and the Claude
  Console spend limit still caps the key. It also needs the runbook's "The API key" section and
  `test_settings_user_credentials.py` changed. This reverses t23's ruling, so the PM files it, in E05
  or the upkeep epic.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
