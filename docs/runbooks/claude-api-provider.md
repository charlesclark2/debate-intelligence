<!-- docs-index: Calling Claude without Bedrock: the Claude API key in .env, its Console spend limit, doctor --claude, the first call on each Claude route, and Claude Platform on AWS's workspace and profile -->
# Runbook: calling Claude on the Claude API or Claude Platform on AWS

How a route reaches Claude without Bedrock. A route in a routing file may name one of two providers
besides `bedrock`:

* `anthropic_api`: the first-party Claude API, called with an API key;
* `claude_platform_aws`: Claude Platform on AWS, which Anthropic operates and the AWS Marketplace
  bills, called with SigV4 signing from the profile `models.aws_profile` names.

Both use the same adapter, `debate_core.integrations.claude_platform`. Embeddings and rerank stay on
Bedrock. Spec:
[`v1-e05-t23-claude-platform-on-aws-provider`](../../plan_specs/v1/e05-model-router/t23-claude-platform-on-aws-provider.yaml).
Bedrock's own setup is in [bedrock-access.md](bedrock-access.md).

Written for the coach, who holds the keys. **Every step here is run by a human.** CI has no
credentials, and an agent session never makes a real model call. Nothing in this runbook asks you to
paste a key, a workspace id or an account id anywhere, and none of them goes into the repository.

## Where things stand (2026-12-11)

| Provider | What it needs | State |
|---|---|---|
| `anthropic_api` | `DEBATE_PROVIDERS__ANTHROPIC_API_KEY` in the checkout's `.env` | Working. The key (created in the Default Workspace) is set in the main checkout's `.env`, with a Console spend limit; the doctor accepts it, and the first call was accepted and priced on both candidate routes on 2026-12-11. The routes in `config/candidate_routing.claude-5-5.yaml` use this provider. |
| `claude_platform_aws` | The Marketplace subscription, a workspace id, and an IAM grant to the profile | The subscription is refused at the account level ("registration incomplete or revoked" in CloudTrail; the same calls worked on 2026-10-27). A support case is open. The IAM grant and the budget alarm's Marketplace filter are follow-up work. |

Dev's own routes (`config/model_routing.dev.yaml`) stay on Bedrock's 4.x models. An evaluation
reads the candidate routes by name (`--routing-file config/candidate_routing.claude-5-5.yaml`).

## The API key (`anthropic_api`)

1. Create a key in the Claude Console **inside a workspace**: the workspace whose spend you want the
   tool's calls to count against, and whose spend limit is set below. A key that is not scoped to a
   workspace is refused on every request with HTTP 400, "This API key is not scoped to a workspace,
   so this request must include the anthropic-workspace-id header" (the coach's first key,
   2026-12-11). The adapter sends no such header, so the key must be a workspace's. Every
   organization has a **Default Workspace**, and a key created in it will do: no workspace needs to
   be created. What to avoid is a key that covers all workspaces. The Console's own description is
   [Workspaces](https://platform.claude.com/docs/en/manage-claude/workspaces).
2. Put it in the `.env` of the checkout you run commands from, as one line:
   `DEBATE_PROVIDERS__ANTHROPIC_API_KEY=<the key>`. `.env` is in `.gitignore`. Never commit it, and
   never paste it into a chat, an issue or a report.

Rules the code enforces:

* The key is read only from that `.env` or from the environment. The per-user credentials file
  (`~/.debate-research/<env>.env`) refuses it by name, so it cannot sit next to the caselist
  credentials that file holds.
* Everywhere settings are shown (`config show`, `doctor`, error messages and logs) the key is
  hidden. It goes out only in the request's `Authorization` header.
* With a route on `anthropic_api` and no key set, the command stops before any call and names the
  variable.
* The SDK's own environment variables (`ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, and the rest) are
  ignored: the adapter passes the key and the address itself.

A task worktree has no `.env`, and the key is not copied into one. To run code that exists only in a
task worktree, run from the checkout that has the key and point `uv` at the worktree. Settings are
read from the folder you run in:

```zsh
uv run --frozen --project <worktree> <command>
```

## The Console spend limit

The tool caps its own spend: the BudgetGuard refuses a call once `models.budget_usd_monthly` ($100
in each profile, a calendar month in America/Chicago) or `models.budget_usd_daily` ($10 a day) would
be passed. On `anthropic_api` the Claude Console's spend limit is the second cap, the one that holds
even if the tool's own were wrong.

Set the Console's monthly spend limit, for the organization or the key's workspace, to **$100**, to
match `budget_usd_monthly` in `config/profiles/dev.toml`. If the profile's figure changes, change
the Console's in the same week. The AWS Budgets alarm does not see these charges, because the Claude
API bills the Console account, not AWS.

## Prices

A call is priced from `config/model_pricing.yaml`, the file beside the routing file. While a budget
is set (it always is in dev and prod), a call to a model the file has no entry for is refused before
it is sent: an unpriced call is not a free one. The Claude entries are read from the
[Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing), not from Bedrock's,
and each entry names `as_of` and `source`. A model whose page prices long prompts higher (Claude
Haiku 5.5 on the Claude API) has a `long_prompt` tier: the prompt length past which the higher
rates apply, and those rates. The file's header shows the shape.

## The doctor check

```zsh
DEBATE_ENV=dev uv run debate-research doctor --claude
```

It prints one row for each Claude provider: whether its setting is set (the key, or the workspace
id) and whether the provider accepts the credentials. The check is one `GET /v1/models`, which is
not billed. It never makes a generation call. Possible answers:

| Row says | Meaning | What to do |
|---|---|---|
| `not set, so no anthropic_api route can be called` | No key in `.env` or the environment | Step 2 of [The API key](#the-api-key-anthropic_api) |
| `set; ...` with a 401 or 403 | The key is wrong, revoked, or from another organization | Create a new key in the Console and replace the line |
| `set; ... HTTP 400 (invalid_request_error: This API key is not scoped to a workspace, ...` | The key belongs to no workspace | Create a key inside the workspace (step 1 of [The API key](#the-api-key-anthropic_api)), replace the line, and delete the old key in the Console |
| `set; no route names claude_platform_aws, ...` | The workspace id is set, but no route gives a region to check it in | Nothing, until a routing file names the provider |
| `the key is accepted (GET /v1/models)`, or `set; the workspace accepts models.aws_profile's keys in <region> (GET /v1/models)` | Ready | Go on to the first call |
| `set; GET /v1/models answered HTTP ... (<type>: <the API's message>), ...; request req_...` | Neither an acceptance nor a refusal: an outage, or a request the API refused (a 400) | Read the API's message. Run it again later for an outage; for a 400, check that no `ANTHROPIC_` variable is set in the shell (`env \| grep -oE '^ANTHROPIC_[A-Z_]*'` prints names only), then keep the request id for a support case |

`debate-research --json doctor --claude` gives the same rows under `claude_providers`.

## The first call on each Claude route

Run this once, after the doctor check passes and the models are priced. It makes one small
structured call to each Claude model the routing file names (routes on the same model count once),
through the same router every command builds. So each call is priced, held to the budget, and
written to the usage log under `storage.data_dir` like any other. It prints only the outcome, the
tokens and the priced cost from the usage records: never the key, and never the model's answer.

```zsh
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else DEBATE_ENV=dev uv run python -m debate_core.integrations.claude_platform.first_call --routing-file config/candidate_routing.claude-5-5.yaml; echo "first call exit=$?"; fi
```

Exit 0 means every call was accepted. Each costs a fraction of a cent; the output cap is 2,048
tokens a call. A row that is not `accepted` names the error:

| Outcome | Meaning |
|---|---|
| `refused (ModelAccessDenied: ...)` | The key, or the AWS credentials, were refused (see the doctor check) |
| `refused (ModelRequestRejected: ...)` | The API refused the request itself, for example an unknown model id |
| `failed (UnpricedModelError: ...)` | The model has no entry in the pricing file (see [Prices](#prices)) |
| `failed (BudgetExceededError: ...)` | The day's or the month's budget would be passed |
| `failed (ProviderRateLimited: ...)` | Over the account's rate limit tier: wait a minute and run it again |

Paste the table and the totals line into the task's session report. They hold no key, workspace id
or account id.

## A prompt on a route of its own (`prompt_routes`)

Since v1-e09-t12 a routing file may send one prompt to another model while every other prompt of its
task class keeps the class's route. The hybrid the coach asked for on 2026-12-12 selects passages on
Sonnet 5.5 and marks them up on Sonnet 4.6:

```yaml
prompt_routes:
  card.select:
    provider: anthropic_api
    model_id: claude-sonnet-5-5
    max_tokens: 16384
    timeout_seconds: 600
    effort: medium
```

A prompt route is checked like a generative class's route, and a refusal names it as
`prompt_routes.<prompt id>`. It answers that prompt's calls whatever task class the prompt declares;
`model.repair` stays on the class's route unless it has one of its own. The usage log records the model
that answered each call, and the budget prices the prompt route's model. Two things do not read prompt
routes yet: the first call above tries the class routes' Claude models only, and the promotion manifest
checks the prod file's class routes only, so prod's routing file has no prompt routes (follow-up work in
v1-e09-t12's session report).

A run whose routing file has a prompt route on `anthropic_api` needs the key, as a class route on it
does. For the Blake Tournament (2026-12-19 to 21) the coach runs the installed dev build from inside the
main checkout, so it reads that checkout's `.env` (the PM's ruling of 2026-12-11). The doctor check from
there passes when the `anthropic_api` row reads `the key is accepted (GET /v1/models)`:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence && debate-research doctor --claude
```

## Claude Platform on AWS (`claude_platform_aws`)

For when the Marketplace subscription works. Until the follow-up task grants the permission set the
service's action, calls on this provider are refused by IAM even with a working subscription.

1. Subscribe to the Claude Platform on AWS listing in the AWS Marketplace from the dev account, and
   create the Claude workspace the listing offers.
2. Put the workspace id in the `.env` of the checkout you run from, as
   `DEBATE_MODELS__CLAUDE_WORKSPACE_ID=<the id>`, or export it. A committed profile may not hold it:
   loading one that does is refused.
3. Calls are signed with the profile `models.aws_profile` names (`debate-dev-bedrock` in dev), never
   with `AWS_PROFILE`. Log in with `aws sso login --profile debate-dev-bedrock` when the session
   has expired.
4. A route names the provider and a region, and a bare model id (`claude-sonnet-5-5`, never an
   `anthropic.` id or an inference profile). Changing a candidate route from `anthropic_api` takes
   only those two lines.
5. Run the doctor check. It checks the workspace in each region a `claude_platform_aws` route
   names. Then run the first call, as above.
