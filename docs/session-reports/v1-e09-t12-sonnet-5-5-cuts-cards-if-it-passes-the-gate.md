# Session report: v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate

| | |
|---|---|
| Task | `v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate` — Sonnet 5.5 is measured on the golden cards, and dev's card cutting moves to it if it clears main's thresholds |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Case H2 applied: dev's card.select moves to Sonnet 5.5; card.markup and model.repair stay on Sonnet
4.6.** On the held-out split, the hybrid selected at macro F1 0.569 against Sonnet 4.6's 0.535.
Its underline recall was 0.350 against 0.424, which is 0.074 below: more than 0.02 but within the
PM's 0.10. Sonnet 5.5 alone also selected better on held-out (F1 0.569). But it underlined at 0.162,
and it fails three of the four event floors. The hybrid fails only the held-out underline rule.

What was built:

* The router change: a routing file's `prompt_routes` give one prompt a route of its own.
* Harness support for a candidate that is a hybrid.
* The dev routing move, held by a routing test that computes the case from the committed reports.

Prod's routing, `config/promoted.yaml` and the thresholds are untouched. The literal gate against main
passes and measures only the promoted Sonnet 4.6 report.

**What the PM should look at first:** a dev build carrying this needs the Claude API key for every
live model command, not only for cutting. So the coach runs it from inside the main checkout, as
ruling 1 already has them do, and reruns `doctor --claude` after the Wed Dec 16 reinstall.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `sonnet-5-5-cuts-cards-if-it-passes-the-gate` | Done | 5.5's dev split at two effort levels, held-out once at medium; the hybrid built and recorded on dev, then held-out once; both split-all replays committed; dev routing moved under case H2 |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: dev at two effort levels; held-out once at the chosen one; the `--split all` replay committed with usage and cost | PASS | The operator recorded on 2026-12-12: dev low $0.818, dev medium $0.867, held-out medium $0.6813, every run exit 0. Medium was chosen on the dev figures alone (Decisions). `run_card_span_eval.py --split all` from the medium root reproduced both per-split recordings. Committed: `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5.{json,md}` (`19a4b1f`): 30 cards, 60 calls, 0 repairs, 429,217 / 68,977 tokens, $1.548204. |
| ac2: the gate and compare tables in the report; each candidate's held-out selection F1 against Sonnet 4.6; dev's routing follows the PM's rule, by a routing test; the case recorded | PASS | The tables are under [The gate and the compare tables](#the-gate-and-the-compare-tables). Case H2: hybrid F1 0.568758 against 0.534882; underline recall 0.350066 against 0.424412, 0.074346 below. `tests/evals/card_spans/test_dev_routing.py`: 5 passed; red first (1 failed: `assert set() == {'card.select'}`); six planted breaks, all caught. |
| ac3: `prompt_routes`, read only where a call's route is resolved, by tests written red first; the harness records, guards, replays and reports a hybrid; the operator records the hybrid's dev split, then held-out once | PASS | `9bbd064`. Red first: core 18 failed / 1 passed, harness 7 failed / 1 passed. Ten planted breaks, all caught. The operator recorded on 2026-12-12: hybrid dev (43 calls, 3 repairs, $0.7841), then held-out once (22 calls, 2 repairs, $0.7795), both exit 0. The split-all replay reproduced both and is committed (`19a4b1f`): 30 cards, 65 calls, 5 repairs, 434,656 / 43,395 tokens, $1.563572. |
| Node: `uv run pytest tests/evals/card_spans -k "routing or promoted or baseline"` | PASS | 18 passed in 4.06 s |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

* `packages/debate_core/src/debate_core/integrations/models/`: `routing_policy.py` (`prompt_routes`,
  `for_prompt`, `class_policy`), `provider_dispatch.py` (`PromptRouteRouter`), `factory.py` (builds a
  prompt's routers over its own policy), `usage_router.py` (the budget's pricer prices a prompt's route).
* `packages/debate_core/tests/integrations/models/test_prompt_routes.py`: the mechanism's tests.
* `scripts/run_card_span_eval.py`, `tests/evals/card_spans/report.py`: a hybrid's report (its
  `prompt_routes`, a stem naming both models) and per-prompt model guards for recording and replay.
* `tests/evals/card_spans/test_card_span_runner.py`: the hybrid's harness tests; pins for the three
  new committed reports.
* `tests/evals/card_spans/test_dev_routing.py` (new): dev's routing follows the PM's rule, computed from
  the committed reports.
* `tests/evals/card_spans/invented_corpus.py`: the invented test world names its own class-routes
  routing file, so it no longer depends on dev's.
* `tests/evals/baselines/card_spans/`: Sonnet 5.5's dev report and split-all report, and the hybrid's
  split-all report (`.json` and `.md` each).
* `config/model_routing.dev.yaml`: `prompt_routes: card.select` on Sonnet 5.5 (anthropic_api,
  medium), with a comment giving the figures.
* `packages/debate_core/tests/application/test_budget.py`, `tests/scripts/test_stamp_build.py`,
  `tests/scripts/test_run_card_span_eval_claude_routes.py`: tests that read dev's committed routing,
  updated for card.select's own route (see Deviations).
* `docs/runbooks/claude-api-provider.md` (new section on `prompt_routes`) and
  `docs/runbooks/prompt-promotion.md` (the harness's default routing is now the hybrid).
* The spec (the PM's rulings and amended criteria) and this report.

## Deviations from the spec

* **Scope widened by the PM's ruling of 2026-12-12**, amended in the spec first (`546b1eb`): a second
  candidate, the hybrid, and the router change it needs in
  `packages/debate_core/src/debate_core/integrations/models` (added to `constraints.packages`); ac2's
  rule replaced by the PM's decision rule; ac3 added for the mechanism and the hybrid's recordings.
* **`a304069` committed Sonnet 5.5's dev report without its pin** in
  `COMMITTED_REPORTS_REPRODUCE`; `test_every_committed_report_is_listed_with_whether_it_reproduces`
  failed on it and `587656d` added the entry. Found by running the card span tests before the next
  change, not by CI.
* **Two test files outside `constraints.packages`.** `tests/scripts/test_stamp_build.py` and
  `tests/scripts/test_run_card_span_eval_claude_routes.py` read dev's committed routing, as does
  `packages/debate_core/tests/application/test_budget.py`, which is inside. The move broke all three
  (`faf9e7a`, `cc4e6f9`), so they were updated with it. Only the routes they expect changed; none of
  the rules they test did:
  * the stamped-build test gives a dev build a stand-in router for each provider its routing names;
  * the budget test prices dev's largest card call on Sonnet 5.5: $0.457184, which leaves $9.542816
    of the $10 day. Prod's is still $0.685776 on Sonnet 4.6.

  With dev's prompt route removed again, all three fail at their assertions and prod's case passes.
  If the PM wants `tests/scripts` in the spec's packages, that is a one-line amendment.
* **A fourth such test failed the pull request's CI** (`test (5)`, and so the `ci` aggregate). The
  failure was `tests/smoke/test_cli_smoke.py::test_a_model_call_is_priced_from_the_pricing_file_the_build_carries`.
  Its script gives an installed dev build one Bedrock stand-in, and the factory refused the build
  because nothing could answer card.select's anthropic_api route. The stand-in now answers for both
  providers; the test's subject, a high_volume call priced from the bundled pricing file, is
  unchanged. My grep had listed the file, but I left it out of the run. Since the fix, every unrun
  file that builds a model router or sets a model mode was run: 511 passed.
* **The harness's default run is now the hybrid.** `run_card_span_eval.py` reads
  `config/model_routing.dev.yaml` by default, so its default record and replay now use the hybrid's
  routes, and a recording needs the Claude key. The prompt-promotion runbook says so and names
  `--routing-file config/model_routing.prod.yaml` for a candidate on the class routes alone. The
  invented test world now names its own class-routes routing file, so the harness's tests no longer
  follow dev's routing.
* **The whole affected set was not run in the session.** `affected_tests.py` selects 828 of 828 test
  files: the root conftest imports `debate_core.integrations.models`, and its `factory.py` changed.
  That is the whole suite, which a session does not run (working agreement 10); the pull request's
  CI runs it. Run instead, bounded at 115 s each:
  * every test file that names the changed code or dev's routing: 1614 passed;
  * the cut tests, plus the tests that load dev settings in live or record mode: 719 passed;
  * `scripts/ci_slow_tests.py` on 27 cut-test files: no slow test among them, so none ran; exit 0.
  * the tests that read the prompt-promotion runbook, the session reports, or the
    single-interpreter rule: 393 passed;
  * the 95 files a runbook-only change selects (`affected_tests.py --diff 570e0fa`): stopped at the
    115 s limit under load average 8.5, with no failure in the 57% that ran.

  Also clean: ruff check and format over the repository, whole-project pyright (0 errors),
  `lint-imports` (22 kept), `check_thin_handlers.py`, `docs_index.py --check-descriptions`,
  `check_links.py`, `check_command_blocks.py --base origin/dev`, check-merge-conflict and
  `validate_specs.py`. `origin/dev` gained three commits during the session. None touches this
  task's files or spec, so no sync was needed.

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

* **PM ruling of 2026-12-12 (revised, after the dev figures).** The coach weights selection over
  underlining over highlighting. 5.5's held-out split is recorded once at medium as ordered. A second
  candidate, the hybrid, is built for dev only: card.select on Sonnet 5.5 (anthropic_api, medium),
  card.markup and model.repair on Sonnet 4.6 (Bedrock). Dev's routing follows the PM's rule (ac2).
* **Dev's routing rule, with the PM's ruling of 2026-12-12 for a hybrid that fails its first rule**
  (in the spec's ac2). All figures are held-out macro means; Sonnet 4.6's are the held-out aggregate of
  the report `config/promoted.yaml` names (selection F1 0.535, underline recall 0.424). Δ underline is
  Sonnet 4.6's minus the hybrid's.

  | Case | Hybrid's selection F1 | Δ underline | Dev's complex_reasoning |
  |---|---|---|---|
  | H1, the hybrid passes | at least 0.535 | at most 0.02 | the hybrid |
  | H2, selection holds, underlining slips | at least 0.535 | over 0.02, at most 0.10 | the hybrid (the coach's weighting) |
  | H3, underlining falls too far | at least 0.535 | over 0.10 | Sonnet 4.6 |
  | H4, selection falls | below 0.535 | any | Sonnet 4.6, no fall-through to 5.5 |
  | N1, no hybrid, 5.5 selects better | 5.5's above 0.535 | not read | Sonnet 5.5 |
  | N2, no hybrid, 5.5 does not | 5.5's at most 0.535 | not read | Sonnet 4.6 |

* **The hybrid's mechanism: a prompt's own route, read where a call's route is decided** (the short
  note the PM asked for before building; built without waiting, `9bbd064`). A routing file may give a
  prompt a route of its own under `prompt_routes`, keyed by prompt id. Calls are routed by task class
  everywhere today: the provider dispatcher, the budget's pricer, and inside each real router (its
  resolution and its retry count). Rather than pass the prompt into both real routers, the factory
  builds a prompt's real routers over `RoutingPolicy.for_prompt(prompt_id)`, the policy in which that
  prompt's route answers every generative class, and a `PromptRouteRouter` sends the prompt's calls
  there and every other call to the class routes' routers. The budget's pricer prices by the same
  `for_prompt`. The usage recorder already logs the model that answered. So the Bedrock and Claude
  routers are unchanged, and a file with no prompt routes builds exactly what it built before (its
  routers get the same policy object). Prod's routing, `config/promoted.yaml`,
  `promotion_manifest.py` and its tests are unchanged.
* **The harness and the gate for a hybrid.** A report records `prompt_routes` beside `route` only when
  the routing file has one for a card prompt, so every earlier report is byte-for-byte unaffected. A
  hybrid's stem names both models, the select prompt's first
  (`card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6`), so it never
  takes a one-model report's name. Each prompt's cassettes and calls are held to its own route's model,
  both when recording into a root and when replaying from one. The gate needs no change: its matcher
  already refuses a report whose `answered_by` is not prod's one model, which a hybrid's never is
  (pinned by a test).
* **Evidence for the mechanism.** Red first: the routing tests ran 18 failed, 1 passed against the
  unchanged code (the one passing checks that a file with no prompt routes builds as before), and the
  harness tests 7 failed, 1 passed (the passing one is a one-model recording into a hybrid's root,
  which the existing folder guard already refused). Green: 921 passed over
  `packages/debate_core/tests/integrations/models`, `tests/evals/card_spans` and the gate's tests.
  Ten planted breaks, each caught by at least one test: the dispatcher always sending to the class
  routes; the pricer ignoring the prompt; `providers` leaving out prompt routes; `for_prompt` keeping
  the class routes; prompt routes unchecked; the factory never building a prompt's routers; the
  harness's answered-by check and folder guard each skipping prompt routes; the report dropping
  `prompt_routes`; the stem naming one model. Offline, with a dummy key and no call, the real factories
  build `RecordReplay > BudgetGuard > UsageRecording > PromptRouteRouter`, card.select on the Claude
  router at `claude-sonnet-5-5`, card.markup and model.repair on the Bedrock router at
  `anthropic.claude-sonnet-4-6`.

### The held-out results and the case

Held-out macro means, unrounded. Sonnet 4.6's are the held-out aggregate of the report
`config/promoted.yaml` names. The other two are the held-out aggregates of the committed split-all
reports, which equal the operator's recordings.

| Held-out, macro | Sonnet 4.6 (promoted) | Sonnet 5.5, medium | Hybrid |
|---|---|---|---|
| Selection F1 | 0.534882 | 0.568704 | 0.568758 |
| Underline recall | 0.424412 | 0.161682 | 0.350066 |
| Underline recall below Sonnet 4.6 | | 0.262730 | 0.074346 |
| Read-text completeness (pooled) | 0.387 | 0.206 | 0.376 |
| Recording's cost | $1.04 | $0.6813 | $0.7795 |

**Case H2.** The hybrid was recorded. Its selection F1 is at least Sonnet 4.6's (+0.034), and its
underline recall is 0.074 below: over 0.02, not over 0.10. So the hybrid goes to dev (`cc4e6f9`).
Sonnet 5.5's own held-out F1 (0.569) also beats 4.6's. But the rule reads that only when there is no
hybrid, and 5.5's held-out underline recall is 0.26 below 4.6's.

What dev runs now, from `config/model_routing.dev.yaml`:

* `card.select`: `claude-sonnet-5-5` on `anthropic_api`, max_tokens 16384, timeout 600 s, effort
  medium, exactly the route the hybrid was measured on;
* `card.markup`, `model.repair` and every other complex_reasoning call:
  `anthropic.claude-sonnet-4-6` on Bedrock, as before.

`test_dev_routing.py` holds this. It reads the case from the committed reports' held-out figures, and
the report name from `config/promoted.yaml`. It also checks:

* dev's card.select route equals the hybrid report's recorded route;
* markup and repair resolve to the Bedrock Sonnet 4.6 route;
* every prompt route in the dev, prod and example files names a registered prompt;
* prod has no prompt route.

Planted breaks, each caught: no prompt route, effort low, timeout 300, card.markup routed too, a
misspelt key, and an allowance of 0.05.

Spend on recordings in this task: $3.93 over five runs, every one under its $3 cap.

### The gate and the compare tables

**`compare_evals.py gate --main-ref origin/main --head-ref HEAD`**: `Prompt promotion: pass`, exit 0.
`origin/main` (`3f82761`, 2026-11-02) has no `config/promoted.yaml` and no thresholds. So the gate
treats the head's promoted state as a first promotion and applies only the absolute rules. It
measures the report the head's `config/promoted.yaml` names, Sonnet 4.6's, which this task may not
change. Neither 5.5 report is measured, because prod's routing does not route to them. Its gated
rules:

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | - | 0.000 |  | <= 0 | pass |
| unsupported cards (run) | all | overall | - | 0 |  | = 0 | pass |
| unsupported cards | all | overall | - | 0 |  | = 0 | pass |
| unsupported cards | dev | overall | - | 0 |  | = 0 | pass |
| unsupported cards | held-out | overall | - | 0 |  | = 0 | pass |
| refused cards | all | overall | - | 0 |  | no baseline |  |
| selection_f1 | held-out | overall | - | 0.535 |  | no baseline |  |
| underline_recall | held-out | overall | - | 0.424 |  | no baseline |  |
| selection_f1 | all | Policy | - | 0.570 |  | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | - | 0.396 |  | floor 0.31 (macro) | pass |
| selection_f1 | all | LD | - | 0.580 |  | floor 0.29 (macro) | pass |
| underline_recall | all | LD | - | 0.328 |  | floor 0.18 (macro) | pass |
| selection_f1 | all | PF | - | 0.459 |  | floor 0.28 (macro) | pass |
| underline_recall | all | PF | - | 0.475 |  | floor 0.25 (macro) | pass |

**`compare_evals.py compare`**, each candidate against the promoted Sonnet 4.6 report under
`config/eval_thresholds.yaml`, both exit 1. This is the state main will hold at the next release.

Sonnet 5.5 at medium (`…__claude-sonnet-5-5.json`): fails the held-out underline rule and three event
floors.

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | 0.000 | 0.000 | +0.000 | <= 0 | pass |
| unsupported cards (run) | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | dev | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | held-out | overall | 0 | 0 | +0 | = 0 | pass |
| refused cards | all | overall | 0 | 0 | +0 | may not rise | pass |
| selection_f1 | held-out | overall | 0.535 | 0.569 | +0.034 | drop <= 0.020 (macro) | pass |
| underline_recall | held-out | overall | 0.424 | 0.162 | -0.263 | drop <= 0.020 (macro) | **FAIL** |
| selection_f1 | all | Policy | 0.570 | 0.755 | +0.186 | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | 0.396 | 0.142 | -0.255 | floor 0.31 (macro) | **FAIL** |
| selection_f1 | all | LD | 0.580 | 0.559 | -0.021 | floor 0.29 (macro) | pass |
| underline_recall | all | LD | 0.328 | 0.125 | -0.203 | floor 0.18 (macro) | **FAIL** |
| selection_f1 | all | PF | 0.459 | 0.432 | -0.027 | floor 0.28 (macro) | pass |
| underline_recall | all | PF | 0.475 | 0.188 | -0.287 | floor 0.25 (macro) | **FAIL** |

The hybrid (`…__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json`): fails only the held-out
underline rule. Every floor passes, and PF's underline recall is the closest at 0.264 against 0.25.

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | 0.000 | 0.000 | +0.000 | <= 0 | pass |
| unsupported cards (run) | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | dev | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | held-out | overall | 0 | 0 | +0 | = 0 | pass |
| refused cards | all | overall | 0 | 0 | +0 | may not rise | pass |
| selection_f1 | held-out | overall | 0.535 | 0.569 | +0.034 | drop <= 0.020 (macro) | pass |
| underline_recall | held-out | overall | 0.424 | 0.350 | -0.074 | drop <= 0.020 (macro) | **FAIL** |
| selection_f1 | all | Policy | 0.570 | 0.763 | +0.193 | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | 0.396 | 0.450 | +0.053 | floor 0.31 (macro) | pass |
| selection_f1 | all | LD | 0.580 | 0.573 | -0.007 | floor 0.29 (macro) | pass |
| underline_recall | all | LD | 0.328 | 0.349 | +0.021 | floor 0.18 (macro) | pass |
| selection_f1 | all | PF | 0.459 | 0.414 | -0.045 | floor 0.28 (macro) | pass |
| underline_recall | all | PF | 0.475 | 0.264 | -0.211 | floor 0.25 (macro) | pass |

Overall rows the compare shows but does not gate (macro unless marked):

| Metric | Split | Sonnet 4.6 | Sonnet 5.5 | Hybrid |
|---|---|---|---|---|
| selection_f1 | all | 0.521 | 0.546 | 0.543 |
| underline_recall | all | 0.413 | 0.158 | 0.333 |
| selection_precision | all | 0.730 | 0.821 | 0.809 |
| underline_precision | all | 0.401 | 0.635 | 0.418 |
| read_text_completeness (pooled) | all | 0.405 | 0.181 | 0.342 |
| selection_f1 | dev | 0.515 | 0.534 | 0.530 |
| underline_recall | dev | 0.407 | 0.157 | 0.324 |
| selection_f1 | held-out | 0.535 | 0.569 | 0.569 |
| underline_recall | held-out | 0.424 | 0.162 | 0.350 |
| selection_precision | held-out | 0.731 | 0.816 | 0.819 |
| underline_precision | held-out | 0.435 | 0.634 | 0.471 |
| read_text_completeness (pooled) | held-out | 0.387 | 0.206 | 0.376 |

The hybrid's underlining is Sonnet 4.6's markup prompt working on 5.5's selections. Its recall
drop comes mostly from PF (all: 0.475 → 0.264); Policy and LD rose (0.396 → 0.450, 0.328 → 0.349).
This is read from the table, not diagnosed further.

### What the move changes for a dev build

* **Every live or record model command of a dev build needs the Claude API key.** The Claude router
  checks the key when it is built, and the factory builds every router the routing names. That
  includes commands whose calls all go to Bedrock, such as landscape classification. Outside the main
  checkout such a command stops with "providers.anthropic_api_key is not set" before any call. For
  Blake this is ruling 1 as it stands: the coach runs the installed build from inside the main
  checkout. Replay-mode commands, tests and CI build no real router and are unaffected.
* **Bedrock's grant is unchanged.** Terraform's `bedrock_access` reads only `.routes` of the routing
  files and keeps the Bedrock ones. `terraform console` over the module's own expression gives the
  same four model and profile pairs for dev's file before (`19a4b1f`) and after the move.
* **The budget guard prices dev's card.select on Sonnet 5.5.** The largest golden card call reserves
  $0.457184 against Sonnet 4.6's $0.685776; dev's $10 daily limit is unchanged.
* **Prod is unchanged.** Its routing, `config/promoted.yaml`, the thresholds and
  `test_promotion_manifest.py` are untouched. A dev build reports a different card.select model from
  prod's until a promotion decides otherwise, and the promotion manifest does not yet read prompt
  routes (Follow-up work).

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

### The hybrid: setup, then its dev split, then its held-out split once (handed over 2026-12-12)

Setup, once, a few seconds: dev's routing file with card.select given Sonnet 5.5 at medium, and the
pricing file beside it, outside every checkout. It prints `card.select: anthropic_api
claude-sonnet-5-5, effort medium` and `card.markup: bedrock anthropic.claude-sonnet-4-6, effort None`
and the same for `model.repair`.

```zsh
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; D=${HOME}/.debate-intelligence/hybrid-select-5-5-medium; cd ${W} && mkdir -p ${D} && cp config/model_pricing.yaml ${D}/model_pricing.yaml && cp config/model_routing.dev.yaml ${D}/hybrid_routing.yaml && printf 'prompt_routes:\n  card.select:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-5\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${D}/hybrid_routing.yaml && uv run --frozen python -c 'import sys; from pathlib import Path; from debate_core.integrations.models.routing_policy import RoutingPolicy; from debate_core.domain.model_contracts import TaskClass; policy = RoutingPolicy.load(Path(sys.argv[1])); [print(f"{prompt}: {route.provider.value} {route.model_id}, effort {route.effort.value if route.effort else None}") for prompt in ("card.select", "card.markup", "model.repair") for route in [policy.for_prompt(prompt).route_for(TaskClass.COMPLEX_REASONING)]]' ${D}/hybrid_routing.yaml
```

The markup calls go to Bedrock, so the recordings need the dev Bedrock profile's SSO session; each
block stops before any call when there is none (`aws sso login --sso-session debate`, then run it
again). Each runs from the main checkout (the key), refuses a Wednesday and a `DEBATE_` override, and
is capped at $3. Expected: dev about $0.8 to $1.0 and 8 to 20 minutes; held-out about $0.4 to $0.6
and 4 to 12 minutes. Success is `record exit=0` after the counts line and the cost and figures line.
Run the held-out block only after the dev block printed `record exit=0`, and only once.

Dev:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; D=${HOME}/.debate-intelligence/hybrid-select-5-5-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --routing-file ${D}/hybrid_routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Held-out:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate; D=${HOME}/.debate-intelligence/hybrid-select-5-5-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --routing-file ${D}/hybrid_routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Checked offline: the setup block run against a scratch home folder printed the three routes above;
the recording command's shape, from the main checkout in replay mode against that scratch copy, stopped
at `no cassettes for the complex_reasoning route ...: record them first`, exit 2.

### After this merges: the dev build that cuts on the hybrid, and the Blake check (Wed Dec 16)

This branch is not pushed. The operator runs `scripts/task pr` after the PM's review. Once it merges
into `dev`, validate-dev publishes the dev pre-release that carries it. Install that build or a later
one at the planned Wed Dec 16 reinstall, the same way as `v1.1.0-dev.506` above. Then run the key
check again from inside the main checkout. It takes a few seconds and makes one unbilled call:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence && debate-research doctor --claude
```

Success is the `Claude anthropic_api` row reading `the key is accepted (GET /v1/models)`. From that
build on, the coach runs every model command from inside the main checkout, not only `cut`. A command
started elsewhere stops before any call with `providers.anthropic_api_key is not set`. Nothing is lost
by that; rerun it from the checkout.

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
* **Prompt routes are not yet read by two checks** (v1-e09-t12). The promotion manifest
  (`promotion_manifest.py`, `test_promotion_manifest.py`) checks prod's class routes only, so a prompt
  route in `config/model_routing.prod.yaml` would pass it unseen; this task may not change its rules.
  And `claude_platform.first_call` tries the class routes' Claude models only, so a model reached only
  by a prompt route gets no first call. Before any prod file or promotion uses a prompt route, both
  should read `prompt_routes`; E09 or E05.
* **`doctor --routing-file` lists class routes only** (v1-e09-t12). Its `Routing file` row names
  what each task class routes to, not `prompt_routes`. So on a dev build it does not show that
  card.select goes to Sonnet 5.5. A short addition to the row would show it; E05 or the upkeep epic.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr` after `scripts/task sync`. Dev moved by two commits
(#1014 and the docs refresh #1007), and neither touches this branch's files. The worktree has 17
commits.

1. **The outcome follows the coach's weighting (selection > underlining > highlighting).** Case H2
   applies under the PM's rule recorded in the spec. On held-out, the hybrid selects at 0.569 against
   Sonnet 4.6's 0.535. Its underline recall is 0.350 against 0.424, 0.074 below, which is inside the
   0.10 limit. Dev's `card.select` moves to Sonnet 5.5, while `card.markup` and `model.repair` stay
   on 4.6. Sonnet 5.5 alone was rightly not chosen: its underline recall of 0.162 fails three of four
   event floors. Prod, `promoted.yaml` and the thresholds are untouched, as ordered.
2. **The mechanism is the smallest sound one.** `prompt_routes` is read only where a call's route
   resolves, and the budget prices a prompt's own route. It was red first (18 and 7 failures) with
   ten planted breaks caught. The dev routing move is held by a test that computes the case from the
   committed reports, which is the right guard.
3. **Recordings are honest.** Each split was recorded once (held-out once per candidate), and each
   split-all replay reproduces its recordings. Recording effort and provider in a report, so the gate
   can match prod's route, is accepted.
4. **Deviations accepted:** the scope widened by the PM's ruling; `tests/scripts/test_stamp_build.py`
   and `test_run_card_span_eval_claude_routes.py` updated because they read dev's routing (no rule
   changed, no spec amendment needed); and the harness's default run is now the hybrid.
5. **Operational consequence, accepted for Blake:** a dev build now needs the Claude key for live
   model commands, so the coach runs it from inside the main checkout (ruling 1 (a)). The key check
   passed on dev.506.
6. **Follow-ups for the PM to file:**
   - the installed build reading the key from the per-user file, ruling 1 (b), after Blake;
   - the promotion manifest and `first_call` reading `prompt_routes` before any prod use;
   - `doctor --routing-file` showing prompt routes;
   - a `card.markup` version for Sonnet 5.5 that asks for coach-level underlining, after Blake;
   - the owed dev-to-main promotion, since main has no promoted state.

