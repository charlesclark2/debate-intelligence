<!-- docs-index: Calling Claude without Bedrock: the Claude API key in ~/.debate-research/dev.env, its Console spend limit, prod's own key and when to make it, doctor --claude, the first call on each Claude route, and Claude Platform on AWS's workspace and profile -->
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
| `anthropic_api` | `DEBATE_PROVIDERS__ANTHROPIC_API_KEY` in `~/.debate-research/dev.env` (since v1-e05-t25), a checkout's `.env` or the environment. Prod's own goes in `~/.debate-research/prod.env` ([when a route is ready](#prods-key-only-when-a-route-is-ready-to-use-it)) | Working in dev; prod has no route on it and no key. The key (created in the Default Workspace) lives in `~/.debate-research/dev.env` since v1-e05-t25, with a Console spend limit; the doctor accepts it, and the first call was accepted and priced on both candidate routes on 2026-12-11. The routes in `config/candidate_routing.claude-5-5.yaml` use this provider. |
| `claude_platform_aws` | The Marketplace subscription, a workspace id, and an IAM grant to the profile | The subscription is refused at the account level ("registration incomplete or revoked" in CloudTrail; the same calls worked on 2026-10-27), and again on the coach's last try, 2026-12-26. It is not in use and nothing waits for it: the cut worker gets a Claude API key of its own (`v1-e42-t14`). The IAM grant and the budget alarm's Marketplace filter (`v1-e05-t24`) are `Blocked`. |

Dev's class routes (`config/model_routing.dev.yaml`) stay on Bedrock's 4.x models. Dev's card.select
goes to Sonnet 5.5 on this provider and its card.markup to Sonnet 5.6 (v1-e09-t45), each with its repair, by routes of their own
([prompt routes](#a-prompt-on-a-route-of-its-own-prompt_routes)). An evaluation reads the candidate routes
by name (`--routing-file config/candidate_routing.claude-5-5.yaml`).
`config/candidate_routing.claude-5-6.yaml` is dev's file of 2026-12-22 with card.select on Claude Sonnet 5.6
(v1-e09-t36). Name an effort on every Claude route: Sonnet 5.6's own default is medium where Sonnet
5.5's is high, and `scripts/run_card_span_eval.py` refuses to record on a route that leaves it out.

## The API key (`anthropic_api`)

1. Create a key in the Claude Console **inside a workspace**: the workspace whose spend you want the
   tool's calls to count against, and whose spend limit is set below. A key that is not scoped to a
   workspace is refused on every request with HTTP 400, "This API key is not scoped to a workspace,
   so this request must include the anthropic-workspace-id header" (the coach's first key,
   2026-12-11). The adapter sends no such header, so the key must be a workspace's. Every
   organization has a **Default Workspace**, and a key created in it will do: no workspace needs to
   be created. What to avoid is a key that covers all workspaces. The Console's own description is
   [Workspaces](https://platform.claude.com/docs/en/manage-claude/workspaces).
2. Put it in your per-user settings file, `~/.debate-research/dev.env`, as one line:
   `DEBATE_PROVIDERS__ANTHROPIC_API_KEY=<the key>`. Every dev command reads that file whatever folder
   it runs in, so an installed dev build finds the key from your home folder, outside any checkout
   (v1-e05-t25). It is the same file that holds the search providers' keys
   ([provider-credentials.md](../guides/provider-credentials.md)). Never commit the key, and never
   paste it into a chat, an issue or a report.
3. The file's permissions must be `600` (`-rw-------`): only you may read or change it. The settings
   loader checks the open file's mode before it reads a byte. If your group or anyone else has any
   permission on it, read or write, it reads nothing from the file, and every command that loads
   settings stops with `~/.debate-research/dev.env has permissions -rw-r--r--, so someone other
   than its owner can read or change it, and it was not read. Run: chmod 600
   ~/.debate-research/dev.env`. An editor that saves by replacing the file can reset the mode; the
   next command says so.

### Moving the key from the main checkout's `.env`

On the coach's Mac the key is in the main checkout's `.env`. This block copies only the line that
sets the key into `~/.debate-research/dev.env`, creating the file private (mode 600) if it is not
there, and prints how many key lines the file then holds, never the key. It stops, and says why, if
a `DEBATE_` variable is set in the shell (it would win over the file and make the check below
misleading), or if the file already sets the key (it never adds a second line, which the loader
would refuse).

```zsh
if env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this shell. Open a new terminal, or unset it, then paste this block again."
elif grep -qE '^(export[[:space:]]+)?DEBATE_PROVIDERS__ANTHROPIC_API_KEY=' ~/.debate-research/dev.env 2>/dev/null; then
  echo "STOP: ~/.debate-research/dev.env already sets DEBATE_PROVIDERS__ANTHROPIC_API_KEY; this block never adds a second line."
else
  mkdir -p ~/.debate-research
  test -e ~/.debate-research/dev.env || (umask 077 && touch ~/.debate-research/dev.env)
  chmod 600 ~/.debate-research/dev.env
  if [ -s ~/.debate-research/dev.env ] && [ -n "$(tail -c 1 ~/.debate-research/dev.env)" ]; then echo >> ~/.debate-research/dev.env; fi
  grep -E '^(export[[:space:]]+)?DEBATE_PROVIDERS__ANTHROPIC_API_KEY=' /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence/.env >> ~/.debate-research/dev.env
  echo "~/.debate-research/dev.env now holds $(grep -cE '^(export[[:space:]]+)?DEBATE_PROVIDERS__ANTHROPIC_API_KEY=' ~/.debate-research/dev.env) key line(s), mode $(stat -f %Sp ~/.debate-research/dev.env)"
fi
```

It should print `1 key line(s), mode -rw-------`. `0` means the main checkout's `.env` has no such
line: open that `.env` in an editor rather than printing it, and write the line into
`~/.debate-research/dev.env` by hand. The checkout's own `.env` is left as it was. Commands run inside
the main checkout go on using that copy, which wins over the file; `doctor --claude` names which one
it used.

### Rules the code enforces

* The key is read from, highest first: the environment, the `.env` of the checkout you run in (or,
  outside a checkout, of the folder you run in), then the environment's own per-user file,
  `~/.debate-research/dev.env` or `~/.debate-research/prod.env`. A key exported
  in the shell wins over both files, and a `.env`'s key wins over the per-user file's.
* Each environment reads its own file and never the other's, with the same checks: refused unread when anyone else has a
  permission on it, and hidden wherever settings are shown. Prod's may hold a key since `v1-e09-t50`; a build older than
  that refuses it by name. Prod's routes (`config/model_routing.prod.yaml`) are all on Bedrock today, so no key belongs there
  [until a route is ready](#prods-key-only-when-a-route-is-ready-to-use-it). The `test` environment reads no per-user file.
* Everywhere settings are shown (`config show`, `doctor`, error messages and logs) the key is
  hidden. `config show` and `doctor --claude` name only its source: `env:DEBATE_PROVIDERS__ANTHROPIC_API_KEY`,
  `dotenv:<path>` or `user-env:~/.debate-research/<env>.env`. The key goes out only in the request's
  `Authorization` header.
* With a route on `anthropic_api` and no key set, the command stops before any call and names the
  variable.
* The SDK's own environment variables (`ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, and the rest) are
  ignored: the adapter passes the key and the address itself.
* Every dev command on this Mac now finds the key, from any folder, a task worktree included. The
  tool's own budget (below) and the Console's spend limit are what hold its spend, as they were for
  commands run in the main checkout.

To run code that exists only in a task worktree, run it from that worktree, or from your home folder
with `uv` pointed at it. With the key in the per-user file, neither needs the main checkout's `.env`:

```zsh
uv run --frozen --project <worktree> <command>
```

## The Console spend limit

The tool caps its own spend: the BudgetGuard refuses a call once `models.budget_usd_monthly` ($229 in dev,
a calendar month in America/Chicago) or `models.budget_usd_daily` ($28 a day in dev) would be passed
([how to raise the day's for one command](../process/branching-and-environments.md#the-v1-cli-channels-dev-pre-releases-and-stable-releases),
under "Model spend"). Only dev's routes use this provider. On `anthropic_api` the Claude Console's spend limit is the second cap, the one that holds
even if the tool's own were wrong.

Set the Console's monthly spend limit, for the organization or the key's workspace, to **$229**, to
match `budget_usd_monthly` in `config/profiles/dev.toml` (`v1-e05-t28`). That leaves out the $10 of dev's
$239 month that web cuts have. **Once the cut worker has a key of its own (`v1-e42-t14`), the $229 has to be on this key's
workspace and not only on the organization,** whose limit then covers the web's share too. [The worker's
runbook](cut-worker.md#dev-the-limits-then-the-key) moves it, in order. The organization's limit is the
sum of the workspaces in use: $229 with this one alone, $239 with dev's web cuts, $269 with prod's, and $339 with prod's
command line, the most it may be. The Console refuses calls
above its own limit whatever the profile says. If the profile's figure changes, change
the Console's in the same week. No AWS Budgets alarm sees these charges, the whole account's $400
budget included, because the Claude API bills the Console account, not AWS. `debate-research usage --month`
shows our own estimate of them; the Console holds the real figure.

## Prod's key, only when a route is ready to use it

**Do not make this key yet.** Prod's settings file may hold a Claude API key since `v1-e09-t50`, and that is all that task
changed. It does not move prod: every route in `config/model_routing.prod.yaml` is on Bedrock, so prod calls nothing new with or
without a key. Whether prod moves is decided by a promotion of its own (`v1-e42-t13`), after a candidate passes the gate
([ADR-0023](../adr/0023-which-provider-runs-the-card-prompts-in-prod.md)). Until then a key would sit unused.

**Two things come first, both true on the day:**

1. **The promotion that gives a card prompt a Claude route in prod is on `main`.**
2. **The stable build that carries it is installed.** An older build, `v1.1.0` among them, refuses a `prod.env` that holds this
   key, and then every prod command on your Mac stops until the line is taken out.

This shows both. It reads the installed build's own routing file and calls nothing:

**Operator command** (expected runtime seconds)
Where: a new terminal, your home folder
```zsh
cd ~ && COLUMNS=220 debate-research-stable doctor --routing-file | grep 'Prompt route'
```
Go on only if a row says `card.select: anthropic_api` or `card.markup: anthropic_api`. **If it prints nothing, stop: no route is
ready.** A cut made in prod between the install and the key is safe: it stops before any call and names the missing key.

### In the Claude Console

The same screens as [the cut worker's key](cut-worker.md#dev-the-limits-then-the-key), in this order. Never write the key or a
workspace's id in a chat, a report or a file in the repository.

1. **Make the workspace.** On [Workspaces](https://platform.claude.com/settings/workspaces), create `command-line-prod`. Dev's
   command line and the web's cuts each have another: every key counts against its own limit, and turning one off leaves the
   others on.
2. **Set its limit to prod's monthly budget, $70.** That is `models.budget_usd_monthly` in `config/profiles/prod.toml` (read
   2026-12-28). Read it again on the day, from the installed build, and use what it says:

   **Operator command** (expected runtime seconds)
   Where: the same terminal
   ```zsh
   cd ~ && COLUMNS=220 debate-research-stable config show | grep 'models.budget_usd_monthly'
   ```
   On [Spend limits](https://platform.claude.com/spending/spend-limits), under **Workspace limits**: choose `command-line-prod`,
   **Set limit**. *It shows* that figure beside the workspace.
3. **Only then raise the organization's limit** by the same figure, with **Adjust limit**. It is $339 at most, once dev's
   command line and both environments' web cuts are in it too. If the page refuses, stop and tell the PM.
4. **Make the key.** On [API keys](https://platform.claude.com/keys/api-keys), **Create key**, with the scope
   `command-line-prod`. Never use dev's key in prod: its calls would count against dev's limit. The Console shows the key once.
   Copy it, and leave the window open until the next section's block says `1 key line(s)`.

### Put it in `prod.env`

Paste this first. It prints nothing. The function takes the key without showing it, so the key is never on a command line or in
your shell history. It writes one line to `~/.debate-research/prod.env`, which it creates private (mode 600) or makes private
first. It refuses dev's key, a second key line, anything that is not a Claude Console key, and a shell with a `DEBATE_`
variable set, which would win over the file.

**Operator command** (expected runtime seconds)
Where: the same terminal
```zsh
store_prod_claude_key() {
  local name=DEBATE_PROVIDERS__ANTHROPIC_API_KEY folder="$HOME/.debate-research" key
  local file="$folder/prod.env"
  if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set in this shell. Open a new terminal and paste the function again."; return 1; fi
  if grep -qE "^[[:space:]]*(export[[:space:]]+)?${name}[[:space:]]*=" "$file" 2> /dev/null; then echo "STOP: prod.env already sets the key. Nothing was written."; return 1; fi
  printf 'Paste the key for prod, then press Return. Nothing is shown: '
  read -rs key < /dev/tty
  echo
  case "$key" in
    *[[:space:]]*) echo "STOP: that has a space in it. Nothing was written."; return 1 ;;
    sk-ant-?*) ;;
    *) echo "STOP: a Claude Console key starts with sk-ant-, and that does not. Nothing was written."; return 1 ;;
  esac
  if printf '%s\n' "$key" | grep -qFf - "$folder/dev.env" 2> /dev/null; then echo "STOP: that is dev's key. Prod has one of its own. Nothing was written."; return 1; fi
  mkdir -p "$folder"
  (umask 077 && touch "$file") && chmod 600 "$file" || return 1
  if [ -s "$file" ] && [ -n "$(tail -c 1 "$file")" ]; then echo >> "$file"; fi
  printf '%s=%s\n' "$name" "$key" >> "$file"
  echo "prod.env now holds $(grep -c "^${name}=" "$file") key line(s), mode $(stat -f %Sp "$file")"
}
```

**Operator command** (expected runtime seconds)
Where: the same terminal
```zsh
store_prod_claude_key
```
Success looks like `prod.env now holds 1 key line(s), mode -rw-------`. Then clear the clipboard, and close the Console's window:

**Operator command** (expected runtime seconds)
Where: the same terminal
```zsh
pbcopy < /dev/null
```

### Check it

One `GET /v1/models`, which is not billed. It generates nothing and prints no key.

**Operator command** (expected runtime seconds)
Where: the same terminal
```zsh
cd ~ && COLUMNS=220 debate-research-stable doctor --claude | grep 'Claude anthropic_api'
```
Success looks like `providers.anthropic_api_key from user-env:~/.debate-research/prod.env: the key is accepted (GET /v1/models)`.
Any other answer is in [the doctor check's table](#the-doctor-check). A source that is not `prod.env` means a `.env` or an
exported variable won.

**What holds the spend.** The tool's own `models.budget_usd_monthly` and `models.budget_usd_daily`, $70 and $7 in prod, refuse a
call first. The workspace's limit is the second stop. No AWS alarm sees these charges. If prod's monthly figure changes, change
the workspace's in the same week.

**What may use it.** Only `card.select`, `card.markup`, `card.mark_again` and their repairs. Landscape classification sends
disclosed text, so it and every other prod call stay on Bedrock:
`packages/debate_core/tests/integrations/models/test_prod_routes_hold.py` fails, naming the call, on a prod routing file that says
otherwise.

**To turn it off at once,** disable the key on **API keys** in the Console. Prod's cuts on that route then fail with a plain
message, and dev and the web are not touched.

## Prices

A call is priced from `config/model_pricing.yaml`, the file beside the routing file. While a budget
is set (it always is in dev and prod), a call to a model the file has no entry for is refused before
it is sent: an unpriced call is not a free one. The Claude entries are read from the
[Claude pricing page](https://platform.claude.com/docs/en/about-claude/pricing), not from Bedrock's,
and each entry names `as_of` and `source`. A model whose page prices long prompts higher (Claude
Haiku 5.5, here and on Bedrock) has a `long_prompt` tier: the prompt length past which the higher
rates apply, and those rates. The file's header shows the shape.

## The doctor check

```zsh
DEBATE_ENV=dev uv run debate-research doctor --claude
```

It prints one row for each Claude provider: whether its setting is set (the key, or the workspace
id), which source supplied it, and whether the provider accepts the credentials. The check is one
`GET /v1/models`, which is not billed. It never makes a generation call. A set key's row names its
source after the setting, and never the key, whole, masked or in part:

```text
providers.anthropic_api_key from user-env:~/.debate-research/dev.env: the key is accepted (GET /v1/models)
```

`from env:DEBATE_PROVIDERS__ANTHROPIC_API_KEY` means a variable exported in the shell won, and
`from dotenv:<path>` that a `.env` did; `--json` gives the same label as `source`. Possible answers:

| Row says | Meaning | What to do |
|---|---|---|
| `not set, so no anthropic_api route can be called` | No key in the environment, a `.env` or the environment's per-user file | In dev, step 2 of [The API key](#the-api-key-anthropic_api). In prod this is right until [a route is ready](#prods-key-only-when-a-route-is-ready-to-use-it) |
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

Without `--routing-file` it reads `models.routing_file`, dev's file. Since v1-e09-t14 a prompt's own
route is a target too: on dev's file every class route is on Bedrock, so the run makes one call, to
card.select's Sonnet 5.5, in a row that names `card.select, card.select's repair (model.repair)`. The
router sends a call to a prompt's route by the prompt's id, so that call is sent as `card.select` at
version `first-call`, and the usage log records it so; its repair goes to the same model and is named,
not called. Before v1-e09-t14 the run found no Claude route in dev's file and exited 1.

Exit 0 means every call was accepted. Each costs a fraction of a cent; the output cap is 2,048
tokens a call. A row that is not `accepted` names the error:

| Outcome | Meaning |
|---|---|
| `refused (ModelAccessDenied: ...)` | The key, or the AWS credentials, were refused (see the doctor check) |
| `refused (ModelRequestRejected: ...)` | The API refused the request itself, for example an unknown model id |
| `failed (UnpricedModelError: ...)` | The model has no entry in the pricing file (see [Prices](#prices)) |
| `failed (BudgetExceededError: ...)` | The day's or the month's budget would be passed |
| `failed (ModelSpendLimitReached: ...)` | A spend limit is used up: one we set in the Console, which the API answers with HTTP 400 and "You have reached your specified ...", or the account's own monthly cap, an HTTP 429 that says so. It is not sent again. Look at [the limits](#the-console-spend-limit) |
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

Dev's file has run card.select's route at effort high since v1-e09-t16, when dev moved to card.select
1.2.0 (the PM's ruling of 2026-12-15, provisional; [the comparison](../data/card-span-select-candidates.md)).

A prompt route is checked like a generative class's route, and a refusal names it as
`prompt_routes.<prompt id>`. It answers that prompt's calls whatever task class the prompt declares;
a `model.repair` call goes on the route of the call it repairs when that prompt has one (v1-e09-t16), so
card.select's repair is answered by card.select's model; any other repair stays on the class's route
unless `model.repair` has a route of its own. The usage log records the model that answered each call,
and the budget prices the model of the route that answers.

Since v1-e09-t14 the checks read prompt routes too:

* `doctor --routing-file` shows a `Prompt route` row for each prompt whose route differs from its class's,
  and one for its repair; `--json` gives them under `routing_file.prompt_routes`. On dev's file:

  ```text
  Prompt route   card.markup: anthropic_api claude-sonnet-5-6, effort medium, in place of complex_reasoning's bedrock anthropic.claude-sonnet-4-6
  Prompt route   card.markup's repair (model.repair): on card.markup's route, anthropic_api claude-sonnet-5-6, effort medium
  Prompt route   card.select: anthropic_api claude-sonnet-5-5, effort high, in place of complex_reasoning's bedrock anthropic.claude-sonnet-4-6
  Prompt route   card.select's repair (model.repair): on card.select's route, anthropic_api claude-sonnet-5-5, effort high
  ```

  A prompt on its class's route, cite.choose on dev, has no row.
* The first call above asks each prompt route's Claude model.
* `doctor --claude` checks Claude Platform on AWS in a prompt route's region as well as a class route's.
* The prompt-promotion check names prod's prompt routes, and fails one for a card prompt that the manifest
  does not record or the card report was not recorded on
  ([prompt-promotion.md](prompt-promotion.md#what-the-check-does), step 7).
* The promotion manifest records prod's prompt routes, and its consistency check fails when the two files
  differ (v1-e09-t30).

One still does not: the Bedrock first call (`debate_core.integrations.bedrock.first_call`) asks the class
routes' Bedrock models only (v1-e41-t34). Prod's routing file has no prompt route, and
`test_prod_routes_hold.py` fails on one the manifest does not record, and on one that sends any call but the card
prompts' off Bedrock (v1-e09-t50).

A run whose routing file has a prompt route on `anthropic_api` needs the key, as a class route on it
does. Until a dev build with v1-e05-t25 is installed, the coach runs the installed dev build from
inside the main checkout, so it reads that checkout's `.env` (the PM's ruling of 2026-12-11, for the
Blake Tournament, 2026-12-19 to 21). A build with v1-e05-t25 reads the key from
`~/.debate-research/dev.env` too, from any folder (the PM's ruling 1(b) of 2026-12-12). After [moving the key](#moving-the-key-from-the-main-checkouts-env)
and installing that build, the check from the home folder passes when the `anthropic_api` row reads
`providers.anthropic_api_key from user-env:~/.debate-research/dev.env: the key is accepted (GET /v1/models)`:

```zsh
cd ~ && debate-research doctor --claude
```

## Claude Platform on AWS (`claude_platform_aws`)

For when the Marketplace subscription works. It was refused again on 2026-12-26. Until the follow-up task grants the permission set the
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
