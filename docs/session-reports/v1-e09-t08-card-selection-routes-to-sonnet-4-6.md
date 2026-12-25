# Session report: v1-e09-t08-card-selection-routes-to-sonnet-4-6

| | |
|---|---|
| Task | `v1-e09-t08-card-selection-routes-to-sonnet-4-6` — Card selection routes to Sonnet 4.6 in dev and prod, the model the golden evaluation chose |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t08-card-selection-routes-to-sonnet-4-6.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t08-card-selection-routes-to-sonnet-4-6.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t08-card-selection-routes-to-sonnet-4-6` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The move.** Card selection (`complex_reasoning`: `card.select`, `card.markup` and their repair) now
routes to Claude Sonnet 4.6 in `config/model_routing.dev.yaml` and `config/model_routing.prod.yaml`.
It uses the route the golden evaluation measured, `deep_audit`'s:
* model `anthropic.claude-sonnet-4-6`, profile `us.anthropic.claude-sonnet-4-6`, us-east-1;
* `max_tokens` 16384, timeout 600 seconds.

`high_volume` (Haiku 4.5) and `deep_audit` (Sonnet 4.6) are unchanged. In both files, the comment that
reserved the decision now records it: Charlie, 2026-12-03, with the evaluation's figures.

**What else was built.**
* **Tests**, shown failing first: the routing, pricing, settings and budget tests (6 red) and the span
  harness tests (20 red), 26 in all at `9e1b617`.
* **The grant.** A Python test now mirrors how `infrastructure/modules/bedrock_access` derives its
  resources from the two routing files. It pins the same ten resources the module's own test pins.
  The set does not change, so each environment's plan should show no change. CI's Terraform job does
  not run on a change under `config/`, so this test is what catches a routing change that widens the
  grant.
* **The budget.** The guard's largest single reservation for a card on Sonnet is **$0.685776**. That
  is pf-014's `card.select` resent as its repair, at the committed prices. It fits dev's $2 with
  **$1.314224** to spare and prod's $3 with **$2.314224**. A test pins it through the guard itself:
  the call is admitted on an empty day and refused once the day has spent a cent more than the spare.
* **The replay.** `scripts/run_card_span_eval.py --as-recorded <report>` replays a committed report
  on the route, split and prompts it records, whatever the routing file routes now. Both committed
  baselines reproduce with no call, from the operator's local cassettes, which this session ran
  offline (exit 0 for each). A replay by route of Haiku's folder is now refused (exit 2), and the
  refusal names `--as-recorded`.
* **A recording guard.** A cassette's key does not name the model, so after the move a default
  recording on `complex_reasoning` would have overwritten Haiku's baseline answers. A recording now
  refuses a route folder that holds another model's answers, before any router is built.
* **Docs.** The Bedrock runbook gains a no-change plan check for a route moved onto models the grant
  already names, and a note in step 7 on the moved route's first real call. A smoke check covers the
  routing files an installed build reads.

**The Goal stays `InProgress`** for ac3, which only the operator can close after the merge: the dev
and prod plans, read by the PM, and one real `cut` on dev's installed build. It merges with
`scripts/task pr --partial`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-selection-routes-to-sonnet-4-6` | Done | Its criterion passes (below). ac3's operator part is open. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: dev's and prod's `complex_reasoning` route to Sonnet 4.6 as the evaluation measured it, `high_volume` and `deep_audit` unchanged, by routing tests shown failing first | PASS | Red at `9e1b617`: `test_card_selection_routes_to_sonnet_4_6_as_the_golden_evaluation_measured_it[dev, prod]`, `test_pricing_file_has_an_entry_for_every_model_the_routing_files_route` and `test_prod_routes_each_class_to_the_model_dev_routes_it_to` failed on their assertions (the model was Haiku 4.5). Green at `c806f75` and since. The unchanged-routes test (`test_the_card_selection_move_leaves_high_volume_and_deep_audit_as_they_were`) holds before and after by design; the planted breaks show it failing. |
| ac2: both committed golden baselines replay with no call after the move, and the guard's largest card reservation fits each profile's daily limit, by tests | PASS | **Replay, tests** (invented corpus): `test_a_haiku_baseline_recorded_before_the_move_replays_as_recorded`, `test_a_baseline_recorded_on_the_deep_audit_route_replays_from_that_route_s_cassettes`, the refusal tests, and `test_each_committed_baseline_names_what_its_replay_needs_from_this_checkout` over both committed reports. **Replay, real cassettes** (this session, offline, outputs to the scratchpad): `run_card_span_eval.py --as-recorded <report>` for each committed report → "this replay reproduces <report>", exit 0. Haiku: 30 cards (31 cases), 67 calls, 8 repairs. Sonnet: 70 calls, 10 repairs. Both `unsupported_text_rate` 0.000. The committed files are unchanged (`shasum` before and after). The by-route replay → exit 2, "answered by anthropic.claude-haiku-4-5-20251001-v1:0, not by the route's model anthropic.claude-sonnet-4-6 … name it with --as-recorded". **Budget:** `test_the_largest_card_call_on_sonnet_4_6_fits_each_profile_s_daily_limit[dev, prod]`, red at `9e1b617` (the route was Haiku's), green since. |
| ac3: after the merge, the operator's dev and prod plans show no change, read by the PM, and one real cut on dev's installed build answers on Sonnet 4.6 | NOT RUN | The operator's, after the merge: blocks 1 to 4 under *Operator follow-ups*. No session runs Terraform or a real model call (spec, forbidden). |
| Node: Card selection on Sonnet 4.6 tests pass (`uv run pytest packages/debate_core/tests/integrations/models -k routing`) | PASS | `uv run pytest packages/debate_core/tests/integrations/models -k routing` → 81 passed in 2.49 s (at `005ab06`). |

**The red run** (`9e1b617`: the tests, the routing files still on Haiku, a harness skeleton whose
`--as-recorded` does nothing) → **26 failed, 283 passed**. All but two failed on an assertion. The
two exceptions are `test_each_committed_baseline_names_what_its_replay_needs_from_this_checkout[both]`,
which raised `KeyError: 'model_id'` on the skeleton's empty route. Green at `c806f75`: 309 passed over
the same files.

**One red-run test reached the recording router.** With the skeleton, the record-mode refusal test
went down the record path. The budget guard refused the call before it was made: it read the
operator's real dev usage log, which showed $2.19 already spent today. pytest-socket also blocks every
network socket in tests, so no call could leave the machine. The built code refuses `--as-recorded`
with `--model-mode record` before any router is built. That mutant is therefore not planted below,
since the skeleton run already showed the test failing for that reason.

**Planted breaks**, each applied alone to the committed code, six test files run, then restored from
`HEAD`:

All 13 were caught, each on an assertion; none crashed. The six files were the routing, pricing,
settings and budget tests, the span runner tests and `tests/smoke/test_cli_smoke.py`.

| Planted break | Caught by |
|---|---|
| Dev's card selection at Haiku's 8,192 tokens | 6 tests: the route as evaluated (dev), the budget (dev), the smoke check, the harness's route record, and the two dev-and-prod settings tests |
| Dev's card selection keeps the old 300-second timeout | 4: the route as evaluated (dev), the smoke check, the two settings tests |
| Prod's card selection left on Haiku 4.5 | 6: the route as evaluated (prod), the pricing pin, the budget (prod), the smoke check, the two settings tests |
| Dev's `high_volume` max_tokens changed with the move | 3: `high_volume` and `deep_audit` unchanged (dev), the two settings tests |
| Dev's card selection in us-east-2, a profile the grant does not name | 4, the grant test among them |
| `high_volume` moved to Sonnet in both files, so Haiku leaves the grant | 6: unchanged routes (dev, prod), the pricing pin, the grant, the smoke check, prod's routes |
| `--as-recorded` scores the routing file's route, not the report's | `test_a_haiku_baseline_recorded_before_the_move_replays_as_recorded`, `test_a_replay_that_does_not_reproduce_its_report_exits_two_and_leaves_it_alone` |
| `--as-recorded` does not compare the replay with the report | `test_a_replay_that_does_not_reproduce_its_report_exits_two_and_leaves_it_alone` |
| `--as-recorded` rewrites the committed report | `test_a_haiku_baseline_recorded_before_the_move_replays_as_recorded` |
| `--as-recorded` skips the prompt check | `test_a_report_recorded_with_other_prompt_versions_is_refused_by_name` |
| `--as-recorded` lets `--route` and `--split` contradict the report | `test_an_option_that_contradicts_the_report_is_refused[route, split]` |
| `--as-recorded` reads `--route`'s default folder, not the report's route | `test_a_baseline_recorded_on_the_deep_audit_route_replays_from_that_route_s_cassettes` |
| A recording no longer refuses a folder another model's answers fill (run on that one test, `771093d`'s code) | `test_a_recording_never_overwrites_another_model_s_answers_in_a_route_folder`, on its message assertion. With the guard gone the run went on toward recording, and the budget guard refused it before any call; pytest-socket blocks the network as well |

**Checks before this report**, at `005ab06` (load average 10 to 16 from another session's tests):

| Check | Result |
|---|---|
| `uv run pytest packages/debate_core/tests/integrations/models -k routing` (the node's criterion) | 81 passed in 2.49 s |
| `uv run scripts/affected_tests.py --run --slow` under `hard_stop.py 115` | 234 of 801 test files chosen (29.2%) in 24.3 s. Stopped at the 115-second limit at 13% (exit 124), with no failure or error mark before the cut. Over two minutes, so per agreement 10 the pull request's CI runs it. |
| The changed tests' directories and the always-run list, `-n auto -m "not live"`: `packages/debate_core/tests/integrations/models`, `tests/evals/card_spans`, `tests/architecture`, `tests/specs`, `tests/docs`, `tests/smoke/test_cli_smoke.py`, `test_budget.py`, `test_settings_environments.py` | 1358 passed in 28.83 s |
| `uv run --frozen ruff format --check .` / `ruff check .` | 2220 files already formatted / All checks passed |
| `uv run --frozen pyright` (whole project, after the last format) | 0 errors, 0 warnings, 0 informations |
| `uv run --frozen lint-imports` | Contracts: 20 kept, 0 broken |
| `uv run --frozen python scripts/check_thin_handlers.py` | OK: 76 handlers within 25 statements |
| `uv run --frozen python scripts/check_links.py` | OK: 4122 relative links and anchors in 704 Markdown files |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | OK: no `#` comments in 759 shell code blocks in 269 Markdown files |
| `uv run --frozen python scripts/docs_index.py --check-descriptions` | All 73 indexed documents have a description |
| `uv run scripts/validate_specs.py` | OK: 695 files, 41 epics, 632 tasks, 22 releases (the Goal left `InProgress` for ac3) |

The new runbook check was itself run offline on six synthetic plan JSONs. It printed `PLAN OK` for an
unchanged policy, and for one with an unrelated change elsewhere (counted as `changes outside: 1`).
It printed `PLAN STOP` for each of four others: a policy update, an assignment replaced, an eleventh
resource, and no policy at all.

## The budget (item 4 of the PM's context)

The guard reserves, for each call, its route's `max_tokens` at the output price plus one token per
UTF-8 byte of the prompt variables' compact JSON at the input price (`RoutePricing.structured_ceiling`).
The prices are `config/model_pricing.yaml`'s as committed: Sonnet 4.6 $0.003 and $0.015 per 1K
tokens, `as_of` 2026-10-27.

| | Bytes | Ceiling on Sonnet 4.6, 16384 max_tokens |
|---|---|---|
| The output part, on every card call | | 16,384 × $0.015 / 1K = **$0.24576** |
| pf-014's `card.select`, the largest call the golden corpus made | 139,087 | $0.417261 + $0.24576 = $0.663021 |
| pf-014's `card.select` resent as its `model.repair` (rendered system prompt and schema added, no problem listed) | 146,672 | $0.440016 + $0.24576 = **$0.685776** |

* **Measured** over the local digest-checked snapshot copies, through a spy on the replay router and
  the guard's own byte count. Counts only; the same 139,087 as v1-e09-t03's report.
* **Dev ($2 a day):** fits with **$1.314224** to spare.
* **Prod ($3 a day):** fits with **$2.314224** to spare.
* **Neither profile sets a per-run limit.** `--max-cost` sets one for a single command.
* **Each problem a repair lists** adds a line of field names and counts. Ten problems at about 200
  bytes each would add about $0.006.
* **The largest card call that fits a whole day's limit** on an empty day is 584,746 bytes of
  variables in dev and 918,080 in prod: four and six times the golden corpus's largest.
* **The same call on Haiku 4.5 at 8192 tokens** reserved $0.187632. The move raises the guard's
  largest card reservation 3.7 times, in line with the 3.1 times the average card costs ($0.0554
  against $0.0176, v1-e09-t03).
* **Months.** At $0.0554 a card, each profile's $100 month holds about 1,800 cards.

`test_the_largest_card_call_on_sonnet_4_6_fits_each_profile_s_daily_limit` pins this through the guard
that `build_model_router` builds from the committed profile, at the committed routes and prices:
* the call is admitted on a day with nothing spent;
* it is refused (`per-day`, with the limit and the $0.685776 ceiling) once the day has spent a cent
  more than the spare.

## The grant (item 3)

`infrastructure/modules/bedrock_access/main.tf` reads both routing files in both environment roots.
It grants `sort(distinct(...))` of three things:
* each route's inference profile ARN in its region;
* each profiled route's model in us-east-1, us-east-2 and us-west-2;
* each unprofiled route's model in its region.

Before the move, Sonnet 4.6's profile and model were already named by `deep_audit`, and Haiku 4.5's by
`complex_reasoning` and `high_volume`. After it, Sonnet 4.6's are named by `complex_reasoning` and
`deep_audit`, and Haiku 4.5's by `high_volume` alone. The distinct set is the same ten resources, so
the policy JSON is the same and the plan should show no change to `module.bedrock_access` in either
environment.

`test_the_bedrock_grant_the_routing_files_derive_is_unchanged_by_the_card_selection_move` derives the
set in Python the way the module's locals do, and pins the ten the module's `.tftest.hcl` pins. It
passes before and after the move, and fails on the two planted breaks that change the set. The
module's own Terraform test was not run (the spec forbids a session running Terraform), and CI does
not run it for this pull request: ci.yml's `infrastructure` filter does not include `config/**`.

## Files changed

* `config/model_routing.dev.yaml`, `config/model_routing.prod.yaml`: `complex_reasoning` on Sonnet
  4.6, and the comment that reserved the decision rewritten as the decision.
* `packages/debate_core/tests/integrations/models/test_routing_policy.py`: the route as evaluated, and
  `high_volume` and `deep_audit` unchanged.
* `packages/debate_core/tests/integrations/models/test_usage.py`: the routed-models pin.
* `packages/debate_core/tests/application/test_settings_environments.py`: prod's routes and their
  caps, and the grant the routing files derive.
* `packages/debate_core/tests/application/test_budget.py`: the largest card reservation, through the
  guard.
* `scripts/run_card_span_eval.py`: `--as-recorded`, with its documentation in the module docstring and
  `--help`. The other-model refusal now names `--as-recorded`, and a recording refuses a route folder
  another model's answers fill.
* `tests/evals/card_spans/invented_corpus.py`, `test_card_span_runner.py`: the invented world answers
  as dev routes card selection now (Sonnet 4.6), can be recorded on Haiku or under `deep_audit`, and
  the `--as-recorded` tests.
* `tests/smoke/test_cli_smoke.py`, `tests/smoke/README.md`: the routing files the build reads send card
  selection to Sonnet 4.6.
* `docs/runbooks/bedrock-access.md`: what the ten resources serve now; the no-change plan check; step
  7's note on the moved route's first real call.
* `docs/session-reports/v1-e09-t08-card-selection-routes-to-sonnet-4-6.md`: this report.
* `plan_specs/v1/e09-v1-quality-pilot/t08-card-selection-routes-to-sonnet-4-6.yaml`: the status only
  (`InProgress`, set at the start).

No prompt, price, Terraform file or session report other than this one changed.

## Deviations from the spec

* **The node's acceptance command does not run the new budget, settings and harness tests.** `pytest
  packages/debate_core/tests/integrations/models -k routing` selects the routing tests and the pricing
  pin. The budget, settings, smoke and harness tests are in the directories their subjects already
  had, and the report gives their runs.
* **`packages`** lists no `infrastructure/`, and none was changed. The grant is shown unchanged by a
  Python test in `packages/debate_core/tests` and by reading the module.
* **Docs: no guide or data document said card selection runs on Haiku.** A grep of `docs/guides`,
  `docs/data` and `docs/runbooks` for "Haiku" and "complex_reasoning" found the statements in the two
  routing files and the Bedrock runbook only. The runbook's other Haiku 4.5 lines are records of
  `v1-e05-t13` and `v1-e05-t20`, or concern `high_volume`, and are left as written.

## Decisions and assumptions

* **The timeout is 600 seconds.**
  - The evaluation's route, `deep_audit`, has 600 seconds for 16,384 tokens, and the evaluation ran
    on it: 70 calls, none timed out.
  - `complex_reasoning` had 300 seconds for 8,192 tokens, `high_volume` 60 for 2,048. 600 keeps the
    old route's 27.3 output tokens a second at twice the tokens.
  - So `complex_reasoning` is now `deep_audit` field for field, which a test pins.
* **`--as-recorded` takes from the report:**
  - the route's name, which is the cassette folder;
  - its fields (model, profile, region, max_tokens, temperature);
  - the split.

  It refuses a `--route` or `--split` that contradicts the report, and record mode. It also refuses a
  report whose prompt versions or bodies differ from the checkout's, by name: otherwise the next
  `card.select` version would make an old baseline fail as "an unrecorded call".
* **An `--as-recorded` replay writes no report.** It compares its result with the committed report's
  measurements (everything but `run`) and prints "this replay reproduces <report>" (exit 0) or exit 2.
  Writing would only rewrite the committed report's date and commit. The local detail is written as
  usual.
* **The recording guard is this task's, though the PM's list did not name it.** The move made the
  default recording overwrite the cassettes the Haiku baseline replays from, and ac2 asks that both
  baselines stay replayable. The guard reads each cassette's `response.route.model_id`. It refuses
  before any router is built, and the error names another `--cassettes` root as the way out.
* **The invented world now answers on Sonnet 4.6**, the model dev routes card selection to. The test
  that another model's cassettes are refused is now the post-move case itself: Haiku's answers under
  `complex_reasoning`.
* **The budget test's input is a synthetic prompt of the measured size**, not the snapshot. The
  guard's ceiling depends only on the byte count, and no real text is committed.
* **The grant test mirrors HCL in Python.** That is a second copy of the derivation. It earns its
  place because the HCL test does not run on a routing-only change. If the module's derivation
  changes, both tests change.

## Operator follow-ups

Four blocks, each **after this task merges into `dev`**. None may run on a Wednesday. Every plan is
read by the PM, and **nothing is applied** for this task unless a plan shows a change the PM accepts.

### 1. Dev's plan, a plan of its own (after the merge)

Never a second dev plan the same day (the PM's ruling of 2026-11-15). If another task's dev plan is
due the same day, this change rides in it instead: run block 1c on that plan's JSON, and leave out
1a and 1b. These blocks follow the runbook's *Before you start* and *Step 1*, in the runbook's dev
worktree.

**1a. The worktree at `origin/dev`, carrying this task** (expected runtime seconds)
Where: your Mac
```bash
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/caselist-credentials-dev"
ENVIRONMENT=dev
cd "$WT" || echo "STOP: the worktree is missing: $WT"
git fetch origin
git switch --detach origin/dev
grep -q 'v1-e09-t08' config/model_routing.dev.yaml && echo "ok: $(pwd) at origin/dev $(git rev-parse --short HEAD), carries v1-e09-t08" || echo "NOT MERGED: origin/dev has no v1-e09-t08"
test -f "infrastructure/envs/${ENVIRONMENT}/owner.auto.tfvars" && echo "ok: owner.auto.tfvars present" || echo "STOP: no owner.auto.tfvars in this worktree; copy it from the checkout that last applied ${ENVIRONMENT}"
git status --porcelain | grep -v 'owner.auto.tfvars' | head -3
date +%A
```
Success looks like both `ok:` lines, nothing from `git status`, and a day that is not `Wednesday`.
`NOT MERGED` or a `STOP` line stops you. Without `owner.auto.tfvars`, the plan would remove every
account assignment.

**1b. Sign in, and the plan, saved** (expected runtime ~2 min)
Where: `$WT`, the same shell
```bash
cd "$WT"
aws sso login --sso-session debate
aws sts get-caller-identity --profile debate-admin --query Arn --output text
if env | grep -qE '^(TF_VAR_|TF_WORKSPACE=|TF_DATA_DIR=|TF_CLI_ARGS)'; then echo "STOP: a Terraform override is set in this shell"; else AWS_PROFILE=debate-admin terraform -chdir="infrastructure/envs/${ENVIRONMENT}" init -input=false && AWS_PROFILE=debate-admin terraform -chdir="infrastructure/envs/${ENVIRONMENT}" plan -input=false -no-color -out=bedrock-access.tfplan | tee "/tmp/bedrock-access-${ENVIRONMENT}-plan.txt" | tail -5; fi
grep -E '^Plan:|No changes|must be replaced|will be destroyed' "/tmp/bedrock-access-${ENVIRONMENT}-plan.txt"
```
Success looks like an ARN containing `AWSReservedSSO_DebateBreakGlassAdmin`, then `No changes.`
(nothing else waiting in dev) or a `Plan:` line from other work, and no `must be replaced` or
`will be destroyed` line. **Do not apply.**

**1c. The no-change check** ([the runbook's block](../runbooks/bedrock-access.md#a-route-moved-onto-models-the-grant-already-names-no-change)) (expected runtime seconds)
Where: `$WT`, the same shell. Set `PLAN_JSON` from 1b's saved plan, then paste the runbook's check
block, the one that ends `BEDROCKPOLICYUNCHANGED`, unchanged.
```bash
cd "$WT"
PLAN_JSON="/tmp/bedrock-access-${ENVIRONMENT}-plan.json"
AWS_PROFILE=debate-admin terraform -chdir="infrastructure/envs/${ENVIRONMENT}" show -json bedrock-access.tfplan > "$PLAN_JSON"
```
Success looks like `PLAN OK: module.bedrock_access unchanged; its policy grants bedrock:InvokeModel on
10 resources, 6 Claude models through the 2 profiles; changes outside module.bedrock_access: 0;
permission sets or account assignments created in the whole plan: 0, none destroyed or replaced`.
Send that line and 1b's `grep` lines to the PM. `PLAN STOP`: send its line and
`/tmp/bedrock-access-dev-plan.txt` to the PM, and apply nothing.

### 2. Prod's plan, in the promotion that carries this task

Prod's root reads the routing files of the checkout it plans from, so prod sees this change only from
`origin/main`. Its plan is therefore the promotion's own prod plan: never a second prod plan that
weekend, and never on a Wednesday. In the worktree and shell the promotion plans prod from, after
that plan is saved, set the plan file's name (relative to `infrastructure/envs/prod`), then run the
runbook's check block as in 1c.

**Operator command** (expected runtime seconds)
Where: the promotion's worktree
```bash
grep -q 'v1-e09-t08' config/model_routing.prod.yaml && echo "ok: $(git rev-parse --short HEAD) carries v1-e09-t08" || echo "STOP: this checkout has no v1-e09-t08; its prod plan holds no routing change"
PROMOTION_PLAN='the-promotions-saved-plan.tfplan'
PLAN_JSON=/tmp/bedrock-access-prod-plan.json
AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod show -json "$PROMOTION_PLAN" > "$PLAN_JSON"
```
Success looks like `PLAN OK: module.bedrock_access unchanged; …`, with the promotion's own changes as
the outside counts. Send the line to the PM with the promotion's plan. A `module.bedrock_access`
change, for example an account assignment that prod's set has never had, prints `PLAN STOP` naming
it. The PM decides whether the promotion's apply may carry it.

### 3. Dev's first real cut on Sonnet 4.6 (after a dev build carrying this is installed)

One `cut` on the installed dev build, in live mode. It prints the model each call used, its output
cap, whether it was repaired, and counts. It never prints card text: `--json` holds none, and the card
goes to a `.docx` on your Desktop. A card cost $0.055 on average over the golden corpus. The guard
would refuse the call if the day's dev spend left too little; this session saw $2.19 already spent on
2026-12-03, so run it on another day.

**3a. The installed build carries the move** (expected runtime seconds)
Where: your Mac, any terminal
```bash
cd "$HOME"
debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"])'
ROUTING=$(env DEBATE_ENV=dev debate-research --json config show | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["settings"]["models.routing_file"])')
grep -A6 '^  complex_reasoning:' "$ROUTING" | grep -E 'model_id|max_tokens|timeout_seconds'
```
Success looks like the tag of a dev pre-release built after this merge, then `model_id:
anthropic.claude-sonnet-4-6`, `max_tokens: 16384` and `timeout_seconds: 600`. A Haiku `model_id`
means the installed build is older: install the newer pre-release first.

**3b. One live cut** (about a minute, a few cents)
Where: the same terminal. Set `URL` and `NEED` to an article and research need of your choice, and
`ARG` to the argument it is for, or leave `ARG` empty.
```bash
URL=
NEED=
ARG=
if [ -z "$URL" ] || [ -z "$NEED" ]; then echo "STOP: set URL and NEED"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else aws sso login --profile debate-dev-bedrock && cd "$HOME" && env DEBATE_ENV=dev DEBATE_MODEL_MODE=live debate-research --json cut "$URL" --need "$NEED" --argument "$ARG" --output "$HOME/Desktop/sonnet-cut-check.docx" > /tmp/sonnet-cut-check.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); r = e.get("error") or {}; d = e.get("data") or r.get("details") or {}; print("code", r.get("code")); print("status", d.get("status"), "reasons", [x.get("reason") for x in d.get("reasons") or []]); print("calls", [(c["prompt_id"], c["route"]["model_id"], c["route"]["max_tokens"], c["repair_attempted"]) for c in d.get("model_calls") or []])' /tmp/sonnet-cut-check.json; env DEBATE_ENV=dev debate-research usage; fi
```
Success looks like:
* `exit 0`, `code None`, `status VERIFIED`, `reasons []`;
* `calls` holding `('card.select', 'anthropic.claude-sonnet-4-6', 16384, …)` and
  `('card.markup', 'anthropic.claude-sonnet-4-6', 16384, …)`;
* the `usage` table showing today's `card.select` and `card.markup` rows on
  `anthropic.claude-sonnet-4-6`, a few cents in all.

Paste those lines back. `exit 4` with `CARD_UNVERIFIED` still answered on Sonnet, and `reasons` says
why. `BUDGET_EXCEEDED` naming `per-day` means the day's dev spend is used: run it another day, with no
override. `MODEL_ACCESS_DENIED` goes to the PM.

### 4. Prod's first cut on Sonnet 4.6 (after the promotion that carries this is installed)

Prod's grant already names Sonnet 4.6, and prod's routes answered their first calls after `v1-e05-t20`.
The new route's first real prod call is one `cut` on the installed stable build. It saves one card in
prod's data directory, as any prod cut does. Run 3a with `DEBATE_ENV=prod`, then this.

**Operator command** (about a minute, a few cents)
Where: your Mac, any terminal
```bash
URL=
NEED=
ARG=
if [ -z "$URL" ] || [ -z "$NEED" ]; then echo "STOP: set URL and NEED"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else aws sso login --profile debate-prod-bedrock && cd "$HOME" && env DEBATE_ENV=prod DEBATE_MODEL_MODE=live debate-research --json cut "$URL" --need "$NEED" --argument "$ARG" --output "$HOME/Desktop/sonnet-cut-check-prod.docx" > /tmp/sonnet-cut-check-prod.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); r = e.get("error") or {}; d = e.get("data") or r.get("details") or {}; print("code", r.get("code")); print("status", d.get("status"), "reasons", [x.get("reason") for x in d.get("reasons") or []]); print("calls", [(c["prompt_id"], c["route"]["model_id"], c["route"]["max_tokens"], c["repair_attempted"]) for c in d.get("model_calls") or []])' /tmp/sonnet-cut-check-prod.json; env DEBATE_ENV=prod debate-research usage; fi
```
Success looks like block 3b's, against prod's $3 daily limit.

## Follow-up work

* **CI does not run the Bedrock grant's Terraform test on a routing change.** ci.yml's `infrastructure`
  path filter lacks `config/model_routing.*.yaml`, although `bedrock_access.tftest.hcl` reads both
  files. This task's Python test covers the derived set. Adding the two files to the filter would let
  the module's own test run, at the cost of a Terraform job on every routing change. That belongs to
  the E41 upkeep epic, and is the PM's to place.
* **`config/profiles/dev.toml`'s `[models]` comment** still says "Cheaper models than prod for every
  text class". That has been untrue since `v1-e05-t20` (dev and prod route the same), and is not this
  task's statement. It is a one-line fix for the next task that touches the profile.
* **The next `card.select` / `card.markup` version** (v1-e09-t03's findings) records on
  `complex_reasoning`, whose folder holds Haiku's answers. The guard above now refuses that recording,
  so that task records into a fresh `--cassettes` root (or the PM rules where), and measures against
  both baselines with `--as-recorded`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a partial merge. ac1, ac2 and the node pass. ac3 is the operator's after the merge, so the
Goal stays `InProgress`.

* **The move is exactly the configuration the evaluation measured.**
  * `complex_reasoning` is `deep_audit` field for field: `anthropic.claude-sonnet-4-6`, its us-east-1
    profile, 16,384 max_tokens and a 600 s timeout.
  * `high_volume` and `deep_audit` are unchanged, and a test pins that.
  * The decision comment carries the date and the figures.
  * The PM checked the prod diff: four lines, model, profile, max_tokens and timeout.
* **The grant is shown unchanged, and the gap is named.** The Python mirror of the module's derivation
  pins the same ten resources. It earns its place, since CI's Terraform job does not run on a
  `config/` change. The filter gap is Follow-up 1, which goes to E41 on the PM's V1.x list.
* **The budget is computed and pinned through the guard itself.** The largest card reservation is
  $0.685776 (pf-014's select resent as its repair). It fits dev's $2 with $1.31 to spare and prod's
  $3 with $2.31, at the committed prices.
* **The replay design is right.**
  * `--as-recorded` takes the route, its fields and the split from the report.
  * It refuses contradicting options, record mode and other prompt versions.
  * It writes nothing.
  * Both committed baselines reproduce offline from the real cassettes, with the committed files
    unchanged.
* **The recording guard is a real find.** After the move, a default recording would have overwritten
  Haiku's baseline answers. Refusing a route folder that another model's answers fill is in scope,
  under ac2. Accepted.
* **The evidence.**
  * Red: 26 failed. The two `KeyError`s on the skeleton's empty route are explained.
  * 13 planted breaks were each caught at assertions.
  * The red-run record test reached the router and was stopped by the budget guard and
    pytest-socket, with no call made. It is stated honestly.
* **The deviations are accepted.** No doc beyond the runbook and routing files said "Haiku" for card
  selection. The node's command is narrower than the tests, which the report runs.
* **The PM checked the diff.** All 14 files are inside the task's packages.
* **Two notes for the operator's blocks, for the PM to carry when they run.**
  * **Block 1a's `cd "$WT" || echo` continues after a failed `cd`.** The PM hands a guarded form, as
    for e05-t21.
  * **The promotion's prod plan also creates the invoker assignment,** which `v1-e05-t20` step 2 set
    up on 2026-12-03. So block 2's no-change check is expected to print `PLAN STOP` naming that one
    assignment creation. The PM reads it against bedrock-access.md's promotion check ("and your
    assignment created"), which is the gate for that plan.
* **Block 3b:** leave `--argument` out when `ARG` is empty, rather than passing it an empty string.
  The PM adjusts the block when it runs.
* **Follow-ups 2 and 3 are noted.** The dev profile's stale comment goes to the next task touching
  that profile. The next prompt version records into a fresh cassettes root and measures against both
  baselines with `--as-recorded`, which goes into that task's spec.
* **The checks.** The affected set (234 files) stopped at 13% under load with no failure, so it goes to
  the pull request's `ci`. 1,358 tests in the neighbourhood pass. **Merge on a green `ci`.**

`scripts/task pr --partial`

## Operator records (recorded by the PM, 2026-12-14)

Added by the PM. Nothing above is changed, and this section is not a review.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac3, dev's plan | NOT RUN (operator) | PASS (dev) | 2026-12-14, from the `caselist-credentials-dev` worktree at `origin/dev` `50a3338`, as `debate-admin`: `Plan: 0 to add, 1 to change, 0 to destroy.`, the one change `module.evidence_search.aws_lambda_function.pilot` gaining only `TUB_EARLIER_SEASONS = hspolicy25,hsld25,hspolicy24,hsld24` (the 2026-12-08 batch's `earlier_seasons`, the one dev plan of the day as ruled). `module.bedrock_access` unchanged. The PM read the plan in place of block 1c and confirmed all four season pointers were published (2026-12-04). Applied; the recheck plan exited 0 (`No changes`) |
| ac3, dev's real cut | NOT RUN (operator) | PASS (dev) | 2026-12-14, installed `v1.1.0-dev.524`, `doctor --claude` key accepted. One live `cut` of a War on the Rocks article: `exit 0`, `VERIFIED`, `card.select` on `claude-sonnet-5-5` (anthropic_api, since v1-e09-t12's hybrid) and `card.markup` on `anthropic.claude-sonnet-4-6`, its first answer refused by the schema and repaired; $0.0586 in all. complex_reasoning answers on Sonnet 4.6 as this task moved it, and card.select's own route is v1-e09-t12's |

The dev half is complete. The Goal stays `InProgress` for prod's plan and first cut, with the promotion.

## PM correction (2026-12-17)

Added by the PM from v1-e09-t29's section 9 (item 2). Nothing above is changed. The budget figures
in this report are out of date: prod's profile is now a **$10 daily backstop and $100 a month**
(`config/profiles/prod.toml`, `models.budget_usd_daily` and `models.budget_usd_monthly`), the same
as dev's. The largest card reservation, $0.685776, still fits.

## Promotion record (2026-12-18, `v1-e09-t29`)

Added by `v1-e09-t29`'s session from the operator's results. Nothing above is changed, and this
section is not a review. The promotion's whole record is in
[dev-to-main-promotion.md](../runbooks/dev-to-main-promotion.md#the-record).

| Step | Result | Record |
|---|---|---|
| Block 2: prod's plan | PASS | Recorded as met by `v1-e05-t20`'s check, as the PM ruled (t29's Q4): this task changes no resource, and the ten resources are t20's. `PLAN OK`, 12 removed, none added. Applied, then `No changes.` |
| Prod's route answers (not this task's criterion) | recorded | Prod's first calls: the adapter's call on Sonnet 4.6, which serves `complex_reasoning`, was accepted |
| Block 4: prod's first cut on the installed build | NOT RUN | Waits for a stable tag (`v1-e09-t06`) |

ac3 waits on block 4. The Goal stays `InProgress`.

## PM correction (2026-12-23): block 4 runs `debate-research-stable`

Added by the PM. Nothing above is changed, and this section is not a review. Blocks 3a and 4 call plain
`debate-research`. On the coach's Mac that is the dev build, also with `DEBATE_ENV=prod`, so block 4 as
written would test the wrong build. The stable build is `debate-research-stable` (`v1-e09-t06`). Run
these two blocks instead, after `v1-e09-t06`'s install and not on a Wednesday. The cut publishes no
search index, so it waits for no redeploy.

**4a. The stable build carries the move** (seconds)
Where: your Mac, any terminal
```bash
cd "$HOME"
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else debate-research-stable --version --json | python3 -I -c 'import json, sys; d = json.load(sys.stdin)["data"]; print(d["tag"], d["channel"], d["environment"])'; ROUTING=$(debate-research-stable --json config show | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["settings"]["models.routing_file"])'); echo "$ROUTING"; grep -A6 '^  complex_reasoning:' "$ROUTING" | grep -E 'model_id|max_tokens|timeout_seconds'; fi
```
Success looks like `v1.1.0 stable prod`, a path ending in `model_routing.prod.yaml`, then `model_id:
anthropic.claude-sonnet-4-6`, `max_tokens: 16384` and `timeout_seconds: 600`.

**4b. Prod's first cut on Sonnet 4.6** (about a minute, a few cents)
Where: the same terminal. Set `URL` and `NEED`, and `ARG` or leave it empty, as in block 3b.
```bash
URL=
NEED=
ARG=
if [ -z "$URL" ] || [ -z "$NEED" ]; then echo "STOP: set URL and NEED"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else aws sso login --profile debate-prod-bedrock && cd "$HOME" && env DEBATE_ENV=prod DEBATE_MODEL_MODE=live debate-research-stable --json cut "$URL" --need "$NEED" --argument "$ARG" --output "$HOME/Desktop/sonnet-cut-check-prod.docx" > /tmp/sonnet-cut-check-prod.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); r = e.get("error") or {}; d = e.get("data") or r.get("details") or {}; print("code", r.get("code")); print("status", d.get("status"), "reasons", [x.get("reason") for x in d.get("reasons") or []]); print("calls", [(c["prompt_id"], c["route"]["model_id"], c["route"]["max_tokens"], c["repair_attempted"]) for c in d.get("model_calls") or []])' /tmp/sonnet-cut-check-prod.json; env DEBATE_ENV=prod debate-research-stable usage; fi
```
Success looks like block 3b's, against prod's $10 daily limit: `exit 0`, `code None`, `status VERIFIED`,
and `card.select` and `card.markup` both on `anthropic.claude-sonnet-4-6`. Prod's routing has no separate
route for `card.select`, as dev's has. Paste those lines back.

## PM correction (2026-12-23, later): blocks 4a and 4b may run on a Wednesday

Added by the PM. Nothing above is changed, and this section is not a review. Cutting a card writes only to the
Mac, so 4a and 4b may run on any day once `v1-e09-t06`'s build is installed. The Terraform blocks above still
never run on a Wednesday.

## PM note (2026-12-25): block 4's card is a check, not a card to use

Added by the PM. Nothing above is changed, and this section is not a review. `v1.1.0` is tagged without
`v1-e09-t43`, and prod selects with `card.select` 1.1.0, which often answers with several passages. So the card
that 4b cuts may leave text out of its middle, which NSDA and WDCA rules do not allow, and `v1.1.0`'s own `verify`
does not warn of it. Block 4 shows that prod's route works. Do not put its card in a file or read it in a
round; cut cards to use with the dev build that has `v1-e09-t43`.

## PM record (2026-12-25): prod's first cut passed, and the task is Succeeded

Added by the PM from the operator's output. Nothing above is changed, and this section is not a review. Both
blocks are the ones in the PM correction of 2026-12-23, run on 2026-12-25 (Chicago time).

| Block | Result | Record |
|---|---|---|
| 4a: the stable build carries the move | PASS | `v1.1.0 stable prod`; the routing file is the build's own `model_routing.prod.yaml`, with `anthropic.claude-sonnet-4-6`, `max_tokens: 16384` and `timeout_seconds: 600` |
| 4b: prod's first cut | PASS | `exit 0`, `code None`, `VERIFIED` with no reason; `card.select` and `card.markup` both on `anthropic.claude-sonnet-4-6` at 16,384 |

`card.markup`'s first answer failed validation and was repaired once, as in dev's cut. `usage` counted 3 calls,
9,671 input and 1,827 output tokens, and an estimated $0.0564, against $10 a day and $100 a month. The golden
corpus averaged $0.0554 a card.

| Criterion | Was | Now |
|---|---|---|
| ac3: dev's and prod's plans, and one real cut | dev PASS (2026-12-14), prod's plan PASS (2026-12-18), prod's cut not run | PASS |

ac1 and ac2 passed before the merge, so all three criteria are met. The Goal is Succeeded. The card itself stays
a check and not a card to use, for the reason in the note above.
