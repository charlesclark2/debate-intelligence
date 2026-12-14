# Session report: v1-e05-t23-claude-platform-on-aws-provider

| | |
|---|---|
| Task | `v1-e05-t23-claude-platform-on-aws-provider` — Claude Platform on AWS is a second model provider, so dev can route to the 5.5 models Bedrock's quotas withhold |
| Spec | [`plan_specs/v1/e05-model-router/t23-claude-platform-on-aws-provider.yaml`](../../plan_specs/v1/e05-model-router/t23-claude-platform-on-aws-provider.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t23-claude-platform-on-aws-provider` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A route can now name `provider: anthropic_api` (the first-party Claude API, with a key) or
`provider: claude_platform_aws` (Claude Platform on AWS, SigV4-signed with `models.aws_profile`'s
keys), with a bare Claude model id. One adapter, `debate_core.integrations.claude_platform`, serves
both: `generate_structured` on the Messages API with structured outputs, the route's effort, the
existing backoff and repair guard, and every SDK error translated into the port's errors.
`build_model_router` now builds one router per provider the routing file names and dispatches each
task class to its route's provider, inside the same usage log, pricing, budget guard and
record/replay as before; embeddings and rerank stay on Bedrock. `doctor --claude` checks each
provider's setting and credentials with one unbilled `GET /v1/models`. The 5.5 candidate routes are
in `config/candidate_routing.claude-5-5.yaml`, read by name, so dev's default routes stay on 4.x and
v1-e09-t12 records through `--routing-file`.

The 5.5 prices are in `config/model_pricing.yaml`, as the coach read them off the Claude pricing
page on 2026-12-11. The coach's first live call on 2026-12-11 was accepted on both new routes and
priced in the dev usage log (ac8). The Goal stays `InProgress` (the branch merges with `--partial`)
for one thing only, by the PM's ruling: ac6's Terraform, deferred to follow-up work.
**The PM should look first at** the Deviations (the eval runner in `scripts/`, the candidate file's
place in `config/`, and that a Claude route refuses a temperature), at Claude Haiku 5.5's long-prompt
pricing, which the coach asks the PM to look into (Decisions), and at the coach's first doctor
check, which the API answered with HTTP 400 (ac7).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `claude-platform-on-aws-provider` | DONE except ac6 | ac1, ac2, ac3, ac4, ac5, ac7 and ac8 pass (ac4's prices read and ac8's live call run by the coach on 2026-12-11); ac6 is deferred by the PM |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: `ModelProvider` gains both providers; the schema's rules for them, Bedrock's unchanged; failing first | PASS | Red run, with only the enum values and no rules: `uv run pytest packages/debate_core/tests/integrations/models/test_routing_policy.py` → 14 failed, 84 passed, every failure `DID NOT RAISE RoutingConfigError`. Green: see the node criterion below. Mutants 1-4 below |
| ac2: dispatch by provider; embeddings and rerank on Bedrock; usage log, budget, pricing and record/replay wrap Claude calls as Bedrock's | PASS | Red run against the factory that took one router: `test_factory_dispatch.py` → 13 failed (11 `TypeError: 'dict' object is not callable`, as the old factory called the mapping; 2 `DID NOT RAISE`). Green: `test_factory_dispatch.py`, 15 passed. Mutant 5 below |
| ac3: the Claude router on both clients; structured outputs, validation, repair, effort, stop reasons, retries, usage; failing first | PASS | Red run against a refuse-nothing skeleton of `router.py`: `test_router.py` → 42 failed, 5 passed in 82.57 s. The 5 that passed: the two debug-log tests (the skeleton signed with keys that carry no session token, so there was nothing to leak), the schema-request test, the signed-with-`models.aws_profile` test, and a no-temperature test since replaced. The log-quieting therefore rests on mutant 13. `test_contract.py` runs the router contract suite over both providers. Mutants 6-15 below |
| ac4: `model_pricing.yaml` gains the 5.5 entries from the Claude page, with `as_of`, `source` and the long-prompt tier; the header names both pages | PASS | The coach read the Claude pricing page on 2026-12-11 and gave the session the figures. Per 1,000 tokens: `claude-sonnet-5-5` 0.002 input, 0.01 output; `claude-haiku-5-5` 0.0001 and 0.0005, with `long_prompt` above 100,000 input tokens at 0.0005 and 0.0025. Each entry has `as_of` 2026-12-11 and the page as `source`. The header names both pages, and `ModelPricing` reads the tier (test_usage.py, mutant 16). `test_every_model_the_candidate_file_routes_to_is_priced` fails against the file without the entries (`['claude-sonnet-5-5', 'claude-haiku-5-5']`) and passes with them. A check of the arithmetic: Haiku at 100,000 input and 500 output tokens costs $0.01025, and at 100,001 it costs $0.0512505 |
| ac5: the eval runner sends complex_reasoning to Sonnet 5.5 and high_volume to Haiku 5.5 without moving dev's routes, by a test | PASS | `tests/scripts/test_run_card_span_eval_claude_routes.py` (2 passed): `--routing-file config/candidate_routing.claude-5-5.yaml` builds both Claude routes through `real_routers`, and dev's file is unchanged |
| ac6: IAM grant and budget-alarm filter for claude_platform_aws | NOT RUN | Deferred to follow-up work by the PM (2026-12-11) |
| ac7: doctor reports each provider's setting and reachability without a billed call | PASS | `test_reachability.py` (10 passed) and `packages/debate_cli/tests/commands/test_doctor_claude.py` (4 passed): the key or the workspace id, one `GET /v1/models`, 401/403 as refused. Mutant 18 below. **The coach's first run (2026-12-11, dev, from the main checkout)**: the key row read `set; GET /v1/models answered HTTP 400 (invalid_request_error), which neither accepts nor refuses the credentials`; the workspace row read `not set`. The row did not say what the API refused, so it now carries the API's own message (shortened, anything shaped like a key masked) and the request id (commit 3b360e7; `test_a_request_the_api_refuses_shows_its_message_and_request_id_with_keys_masked`, shown failing without the message and without the mask). Offline, the request the check sends is `GET https://api.anthropic.com/v1/models?limit=1` with `anthropic-version: 2026-10-21` and the key as `Authorization: Bearer`, which is how SDK 2.20.0 sends an API key. **The rerun (2026-12-11)** named the cause: `HTTP 400 (invalid_request_error: This API key is not scoped to a workspace, so this request must include the anthropic-workspace-id header ...); request req_011ChvAkvpXFUK9hjssJ4YPg`. No `ANTHROPIC_` variable was set in the shell, and the key's line in `.env` was one clean key. The fix is a key created inside a workspace (no code change; the runbook's step 1 and doctor table now say so). **With a key created in the Default Workspace (2026-12-11)** the row reads `providers.anthropic_api_key: the key is accepted (GET /v1/models)`; the workspace row still reads `not set`, as expected while the subscription is refused |
| ac8: the runbook section, and one live dev call on each new route with its priced cost in the usage record | PASS | The runbook is [docs/runbooks/claude-api-provider.md](../runbooks/claude-api-provider.md). The first-call module (`python -m debate_core.integrations.claude_platform.first_call`) goes through `build_model_router` in live mode, so each call's usage record is priced; `test_first_call.py` (14 passed) drives it over the real adapter and a mock transport. **The coach's run, 2026-12-11** (operator follow-up 3, `DEBATE_ENV=dev`, usage recorded under `~/.debate-research/dev`): `complex_reasoning` on `anthropic_api` / `claude-sonnet-5-5`: accepted, 259 input and 12 output tokens, $0.000638; `high_volume` on `anthropic_api` / `claude-haiku-5-5`: accepted, 259 and 12, $0.000032. Totals: "2 of 2 calls accepted; 2 usage records, 518 input and 24 output tokens, $0.000670 priced."; `first call exit=0`. Both costs match the committed prices (259 × $0.002 + 12 × $0.01 per 1K = $0.000638; 259 × $0.0001 + 12 × $0.0005 per 1K = $0.0000319) |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "routing or claude_platform or factory or budget or pricing or doctor"` | PASS | 599 selected, 599 passed in 42.5 s (`-n auto`) |

## Mutants

Twenty, each applied alone to the committed code, run against the test files of its criterion with
`-n 0`, and restored with `git checkout HEAD --` (harness: one change, its tests, the failing tests
and their reasons, the restore). **All 20 were caught.** None was caught only by a crash of the
test itself; mutant 5's failure is the program's own `KeyError`, which is the behaviour the check
exists to replace with an error naming the setting.

| # | Criterion | Change | Caught by |
|---|---|---|---|
| 1 | ac1 | routing_policy.py: a claude_platform_aws route without a region allowed | test_a_claude_platform_route_without_a_region_is_refused: DID NOT RAISE RoutingConfigError |
| 2 | ac1 | an inference_profile on a Claude route allowed | test_an_inference_profile_on_a_claude_route_is_refused, both providers: DID NOT RAISE |
| 3 | ac1 | the bare-Claude-id check removed | 4 failed: a Bedrock id and a non-Claude id on each provider, DID NOT RAISE |
| 4 | ac1 | a temperature on a Claude route allowed | test_a_temperature_on_a_claude_route_is_refused, both providers: DID NOT RAISE |
| 5 | ac2 | factory.py: no check for a provider with no factory | test_a_provider_the_file_routes_to_with_no_router_passed_in_is_refused_before_any_is_built, and the single-factory test: a `KeyError` from the unguarded lookup, where the test asks for the `ConfigurationError` naming the setting |
| 6 | ac3 | router.py: a call's temperature not refused | test_a_temperature_is_refused_before_anything_is_sent: DID NOT RAISE ValueError; the contract override for both providers fails too, as the request is sent |
| 7 | ac3 | the route's effort not sent | test_the_routes_effort_is_sent_and_an_unset_one_is_not: KeyError 'effort' on the request body |
| 8 | ac3 | the stop reason not checked | 5 failed, among them the max_tokens, refusal and pause_turn answers: DID NOT RAISE InvalidModelOutput |
| 9 | ac3 | failures.py: 429 not retried | 3 failed: the Retry-After wait, the dated Retry-After, the rate limit outlasting the attempts (1 attempt, 3 expected) |
| 10 | ac3 | a Retry-After past 60 s waited out | test_a_retry_after_longer_than_the_cap_fails_at_once_carrying_the_wait: the call was sent again |
| 11 | ac3 | the SDK's own retries on (2) | 10 failed: the retry and backoff tests saw extra attempts and waits, or DID NOT RAISE ModelUnavailableError (81 s, the SDK's own sleeps) |
| 12 | ac3 | the AWS request not signed | the two signing tests: no authorization header |
| 13 | ac3 | botocore's signer log not dropped | test_debug_logs_carry_no_key_secret_or_session_token[claude_platform_aws]: the session token is in the log |
| 14 | ac3 | cache tokens not counted as input | test_a_valid_answer_is_the_schemas_instance_...: input tokens 120, 130 expected |
| 15 | ac3 | failures.py: 401 not access-denied | 3 failed: 401 is ModelRequestRejected, not ModelAccessDenied naming the setting to check |
| 16 | ac4 | usage.py: an unknown prompt length priced below the long-prompt tier | test_pricing_the_budget_ceiling_of_a_tiered_model_is_at_its_tier: 0.0050 against 0.0250 |
| 17 | settings | the per-user file no longer refuses the key | test_the_per_user_credentials_file_refuses_the_key_by_name |
| 18 | ac7 | reachability.py: a 401 not read as unreachable | test_a_refused_key_is_unreachable_naming_the_setting[401]: reachable None, False expected |
| 19 | ac8 | first_call.py: the probe's output cap not passed | test_every_call_is_capped_at_the_probe_output_limit: {2048, 16384} |
| 20 | ac8 | first_call.py: Bedrock routes not skipped | test_a_generative_route_to_bedrock_is_not_called: the call reached Bedrock's stand-in |

Mutant 20 would have survived as the tests first stood: no test routed a generative class to
Bedrock, so the first call's skip of Bedrock routes was untested. `test_a_generative_route_to_bedrock_is_not_called`
was added before the run (commit e5579a1).

## Files changed

* **`packages/debate_core/src/debate_core/integrations/claude_platform/`** (new): the adapter.
  `router.py` (the router, its request, signing and answer handling), `failures.py` (SDK errors to
  port errors), `errors.py` (configuration errors naming the setting), `reachability.py` (the
  doctor's check), `first_call.py` (the operator's first call), `__init__.py` (the factories a
  composition root passes, importing no SDK).
* **`integrations/models/`**: `routing_policy.py` (the Claude routes' rules, `providers`),
  `factory.py` and the new `provider_dispatch.py` (one router per provider, dispatch by route),
  `usage.py` (the long-prompt tier), `usage_router.py`.
* **`domain/model_contracts.py`**: the two `ModelProvider` values.
* **`application/settings.py`**: `providers.anthropic_api_key` (a secret, `.env` or environment
  only, refused in the per-user file), `models.claude_workspace_id` (never in a committed profile),
  and `models.provider` refusing the Claude values (the provider is a route's).
* **`packages/debate_cli`**: the container passes `real_routers` at its three router sites;
  `doctor --claude`; `debate-cli` requires `debate-core[claude]`.
* **`config/`**: `candidate_routing.claude-5-5.yaml` (new); `model_pricing.yaml`'s header and TODO.
* **`docs/runbooks/claude-api-provider.md`** (new).
* **`pyproject.toml`**: two import-linter contracts keeping the Anthropic SDK and `httpx2` inside the
  adapter; **`packages/debate_core/pyproject.toml`**, **`uv.lock`**: the `claude` extra,
  `anthropic[aws]` 2.20.0.
* **Tests**: `packages/debate_core/tests/integrations/claude_platform/` (new, 6 files),
  `integrations/models/` (routing, dispatch, usage), `debate_cli/tests` (doctor, installation),
  `tests/scripts/test_run_card_span_eval_claude_routes.py` (new), `tests/architecture/test_import_contracts.py`.
* **`scripts/run_card_span_eval.py`**: builds its recording router with `real_routers`.
* **Fixed after PR #1012's first CI run** (run 48922560094: parts 2, 3 and 4 of `test`, six tests,
  none of them in the session's affected set, because the `uv.lock` change makes CI's selection the
  whole suite):
  * `packages/debate_core/schemas/card.schema.json` and `search.schema.json` were stale. The new
    `ModelProvider` values reach both through a card's and a search's model metadata, and the
    committed schema would have refused a card cut on an `anthropic_api` route. They are re-exported
    with `scripts/export_schemas.py`, which adds the two enum values and nothing else.
  * `tests/scripts/test_run_card_span_eval_claude_routes.py` built a record-mode router, which
    `CI=true` refuses. Its fixture now clears `CI`, as the runner records on a developer machine.
  * `tests/scripts/test_stamp_build.py` pins the CLI's `debate-core[...]` requirement as a literal.
    The literal now includes the `claude` extra.

  All six were reproduced locally under `CI=true` (6 failed), then passed with the tests that read
  the committed schemas (316 passed, under `CI=true`).

## Deviations from the spec

1. **`scripts/run_card_span_eval.py` and `tests/scripts/`, outside `constraints.packages`.** ac5
   asks the eval runner to reach the new provider, and the runner builds its own recording router:
   it passed Bedrock's factory alone, so a Claude route would have been refused. The change is one
   call (`real_routers(registry, settings)`), and its test is in `tests/scripts/`.
2. **`tests/architecture/test_import_contracts.py`, outside `constraints.packages`.** The two new
   import-linter contracts need a planted violation each, or the always-run
   `test_every_configured_contract_is_proven_to_fail` fails. Five violations were added, each shown
   failing with the contracts removed (6 failed, the proof test included) and passing with them.
3. **The candidate routes are `config/candidate_routing.claude-5-5.yaml`**, not a file under an
   evaluation folder, because a run prices its calls from `model_pricing.yaml` beside its routing
   file. The name matches no `model_routing.*.yaml` glob, so no profile reads it, the build does not
   bundle it, and the promotion gate and `test_usage.py`'s every-routed-model-is-priced check do not
   watch it.
4. **A Claude route, and a Claude call, take no temperature.** The SDK (2.20.0) sends
   `anthropic-version: 2026-10-21`, which refuses `temperature` on every model, and its `create`
   no longer accepts one. So the schema refuses `temperature` on a Claude route, the router refuses
   a call whose `ModelParams` sets one, and the contract suite's
   `test_per_call_overrides_are_reported_on_the_route` is overridden for the Claude routes to check
   the refusal instead.
5. **`max_tokens` is required on a Claude route**, as the Messages API requires it.
6. **`models.provider` refuses `anthropic_api` and `claude_platform_aws`**: a provider is chosen per
   route, and the setting chooses only between the fake and the real routers. The error says so.
7. **Bedrock left the doctor's and the installation test's pinned lists of the container's direct
   integration imports**: the container now reaches Bedrock's factory through
   `claude_platform.real_routers`, and the lists pin direct imports only.
8. **ac6 is deferred** and **ac4's prices and ac8's live call are the operator's**, by the PM's
   ruling of 2026-12-11.

## Decisions and assumptions

* **Our own SigV4 signing for Claude Platform on AWS.** The SDK's signer builds
  `boto3.Session(profile_name=None)`, which reads `AWS_PROFILE` (and raised `ProfileNotFound` in a
  test even with explicit keys). `SignedClaudePlatformClient` turns it off (`skip_auth=True`) and
  signs each prepared request with the keys of `models.aws_profile`'s botocore session, read in a
  thread per call. The SDK reads no key, base URL or workspace from the environment: each client is
  given its own, and a test sets every such variable to a wrong value.
* **botocore's signer log is dropped on the signing thread.** `botocore.auth` logs the canonical
  request, session token included, at DEBUG; a thread-local filter drops it while signing, as the
  Secrets Manager adapter does (v1-e40-t02). Bedrock's own calls log the same way: follow-up work.
* **Retries**: the SDK's are off (`max_retries=0`); 429, 5xx and 529 are retried under the route's
  `max_attempts` with Bedrock's jittered backoff. A Retry-After up to 60 s
  (`MAX_RETRY_WAIT_SECONDS`) is waited; a longer one fails the call as rate-limited, carrying the
  wait. A timeout is not retried, as the request may have been billed.
* **Usage**: cache-creation and cache-read tokens are counted as input tokens at the input rate.
  Nothing caches today; when something does, the pricing needs a split (follow-up work).
* **Prompt-cache rates are not entered** (the page's 5-minute and 1-hour writes and its hits):
  nothing caches today, and cache tokens are counted at the input rate.
* **Haiku 5.5's long-prompt rates price the whole call**, input and output, once the prompt is over
  100,000 tokens (`above_input_tokens: 100000`), as the page's rows are per prompt. A prompt of
  exactly 100,000 tokens is on the base rates. **The coach confirmed this reading on 2026-12-11 and
  asks the PM to look into it as well.** It matters to the budget: one token past the threshold
  multiplies a Haiku call's cost by five (100,000 input and 500 output tokens cost $0.01025; 100,001
  cost $0.0512505). The budget's ceiling for a call whose prompt length is not yet known is priced at
  the higher rates, so the guard is never under. A routed classifier prompt is far below 100,000
  tokens today.
* **The long-prompt tier prices a ceiling at the higher rate** when the prompt's length is not yet
  known, so a budget is never checked against less than the call can cost.
* **Effort is sent when the route sets it, and not required**: the candidate routes set it, since
  Sonnet 5.5's default is `high` and Haiku 5.5's `medium`.
* **A refusal's stop category is named in the error, never its explanation.**
* **The key is refused in the per-user credentials file**, which every folder's commands read; it
  belongs to the checkout's `.env`, under the Console spend limit.
* **The first call writes to the operator's real usage log**, as any live call does: ac8 asks for
  the priced cost in the usage record. It is run from the checkout that holds the key, with
  `uv run --project <worktree>`, so the key is never copied into the worktree.

## Operator follow-ups

1. **The 5.5 prices (ac4): done.** The coach read them off the
   [Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing) on 2026-12-11,
   and they are committed.

2. **The doctor check (ac7): done.** The first runs answered HTTP 400; the API's message showed
   the key was scoped to no workspace (see ac7). The coach created a key in the Default Workspace,
   put it in the main checkout's `.env` and deleted the old one; the rerun on 2026-12-11 read
   `providers.anthropic_api_key: the key is accepted (GET /v1/models)`. The commands are in the
   [runbook](../runbooks/claude-api-provider.md).

3. **The first live call on each new route (ac8): done.** The coach ran it on 2026-12-11: two
   `accepted` rows, $0.000670 priced, `first call exit=0` (see ac8). The command is in the runbook.

## Follow-up work

* **ac6's Terraform** (v1-e05, deferred by the PM): grant `DebateDevBedrockInvoker` the Claude
  Platform on AWS inference action, scoped to the dev workspace and models where the service
  allows it, and make `model_spend_budget` count the Marketplace charges. Needed only once the
  subscription works.
* **Bedrock's own botocore DEBUG logging** (v1-e05): Bedrock's calls go through botocore's signer
  and endpoint loggers too, which print the session token and bodies at DEBUG; the Claude adapter's
  thread-local filter could be shared.
* **`ANTHROPIC_CUSTOM_HEADERS`** (v1-e05): the SDK still applies this variable's headers to every
  request. Nothing sets it, and it cannot move a call or change its credentials, but the adapter
  could clear it.
* **A price split by provider** (v1-e05): one entry per bare model id serves both Claude providers.
  Should the Marketplace listing charge otherwise, the two need entries of their own, and cache
  tokens would need their own rates once anything caches.
* **Effort levels in v1-e09-t12**: the candidate file sets `effort: medium` on both routes; an
  evaluation of other levels uses copies of the file, one per level.
* **`MAX_TEMPERATURE`'s docstring** in `domain/model_contracts.py` still describes Bedrock's range
  only; it could say a Claude route takes none.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-11

**Notes:**

Accepted. The Goal stays `InProgress`, and this branch merges with `scripts/task pr --partial` after
`scripts/task sync`, because its base is older than #1011. ac6 is the only open criterion, deferred
by the PM's ruling until the Marketplace subscription works (AWS support case 179697534200131).

1. **Built as ruled.** There is one adapter for both providers, and the factory dispatches by
   provider. Embeddings and rerank stay on Bedrock. The usage log, pricing, budget guard and
   record/replay wrap Claude calls the same way they wrap Bedrock calls. Dev's default routes are
   unchanged, and prod and `promoted.yaml` are untouched. Every criterion was shown failing first, and
   the 18 mutants were caught. The coach's live calls priced exactly as the committed rates predict.
2. **Prices checked against the live Claude pricing page (PM, 2026-12-11).** Sonnet 5.5 is $2 input
   and $10 output per million tokens. Haiku 5.5 is $0.10 and $0.50 for prompts up to 100,000 tokens,
   and $0.50 and $2.50 above that. The page says each request is priced on its own by prompt length,
   counting all input tokens, cache reads and writes included. So the session's reading is right: the
   higher rates price the whole call, output included. Counting cache tokens as input also matches
   how the page measures prompt length. Routed classifier prompts are around 12k tokens, so the tier
   doesn't bite today. Pricing the guard's ceiling at the higher rate is the safe choice. The page's
   1.1x data-residency multiplier doesn't apply, because no route sets a residency option.
3. **The deviations are accepted:**
   - Deviations 1 and 2: `scripts/run_card_span_eval.py`, `tests/scripts` and the import-contract
     proof test, each needed for ac5 or by the always-run proof test.
   - Deviation 3: the candidate file in `config/` under a name no profile or the gate reads, which is
     the right place, since the run prices from its sibling.
   - Deviation 4: no temperature on a Claude route. I checked that no call site sets one, so `cut`
     and the eval aren't affected.
   - Deviations 5 to 7: `max_tokens` required on a Claude route, `models.provider` refusing the new
     providers, and the doctor's pinned import lists.
4. **Doctor's HTTP 400:** this was diagnosed well. Surfacing the API's message, with keys masked, turned
   an opaque 400 into a one-line fix (a key scoped to a workspace). The runbook now says so.
5. **Decisions accepted.** Signing ourselves, so `AWS_PROFILE` is never read, matches the router's
   rule. So do the dropped signer DEBUG log, waiting at most 60 s for a Retry-After, and not
   retrying a timeout.
6. **For v1-e09-t12:** record through `--routing-file config/candidate_routing.claude-5-5.yaml`, with
   copies of the file for each effort level. Follow-ups for the PM to file: ac6's Terraform,
   botocore DEBUG logging for Bedrock, clearing `ANTHROPIC_CUSTOM_HEADERS`, a per-provider price split
   if the Marketplace prices differ, and the `MAX_TEMPERATURE` docstring.

## Operator records (recorded by the PM, 2026-12-14)

Added by the PM. Nothing above is changed, and this section is not a review.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac6: IAM grant and budget-alarm filter for claude_platform_aws | NOT RUN (deferred) | Moved | Moved to `v1-e05-t24-claude-platform-iam-and-marketplace-budget`. The Marketplace subscription was refused at account level (AWS support case open), and dev runs on `anthropic_api`, whose spend is capped in the Claude Console. Dev's card.select has run on Sonnet 5.5 through it since v1-e09-t12 |

Every other criterion passed. The Goal is `Succeeded`.
