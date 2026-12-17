# Session report: v1-e09-t14-doctor-and-first-call-read-prompt-routes

| | |
|---|---|
| Task | `v1-e09-t14-doctor-and-first-call-read-prompt-routes` — Doctor and the first-call smoke show each prompt's own route, not only its task class's |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t14-doctor-and-first-call-read-prompt-routes.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t14-doctor-and-first-call-read-prompt-routes.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t14-doctor-and-first-call-read-prompt-routes` |
| Session status | IN PROGRESS: proposal only, waiting for the PM's rulings <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Nothing is built yet.** As the PM asked, this session stopped at a proposal. The proposal covers
what doctor, the first-call smoke and the promotion summary will print for each prompt, where each
reads its route, the files I will change, and six questions.

The gap is wider than the spec's description says. On dev's routing file today:

* `doctor --routing-file` names task classes only, with no model, so it says nothing about card.select;
* the Claude first call finds no Claude target at all, so it asks no model and exits 1;
* the prompt-promotion gate never reads `prompt_routes`.

**What the PM should look at first:**

* **Q1:** the code to change is in `debate_core.integrations`, which the spec's packages do not list;
* **Q3:** what "the promotion summary" should do when prod's file has a prompt route.

No route, prompt, version or effort changes. The only change to `config/model_routing.dev.yaml` is
the comment about where the key is read.

## Proposal (2026-12-16)

### What each one reads today

I read the code, then measured offline: dev's profile, a scratch `HOME`, no network.

| Surface | Where its routes come from | What it shows on `config/model_routing.dev.yaml` |
|---|---|---|
| `doctor --routing-file` | `RoutingPolicy.load(models.routing_file)`. `check_routing_file` keeps only `routed_task_classes` | `…/model_routing.dev.yaml: loads; routes complex_reasoning, deep_audit, embeddings, high_volume, rerank`, exit 0. No model and no prompt are named. |
| Claude first call (`python -m debate_core.integrations.claude_platform.first_call`) | `claude_targets(policy)`, which reads class routes only (`policy.resolve(task_class)`) | `claude_targets` returns `{}`. The run prints `… routes no generative task class to a Claude provider.` and exits 1. Sonnet 5.5, which card.select and its repair use on dev, gets no first call. |
| Promotion summary (`scripts/compare_evals.py gate`, the `prompt-promotion` job's summary) | `config/model_routing.prod.yaml`'s `routes` only, read from git at the head and at main | Prod has no prompt route today. If it gained one, the summary would not name it. The card section would then match the class route's report, Sonnet 4.6's, against a promotion that cuts on another model, and pass. |
| `doctor --claude`, region for `claude_platform_aws` | `reachability._regions`, which reads class routes only | Nothing changes on dev, which routes nothing to `claude_platform_aws`. A prompt route there would get "no route names claude_platform_aws". |

### What each will print, prompt by prompt, on dev's routing file

Each prompt's route below follows the rules the router applies (`PromptRouteRouter`,
`routed_prompt_id`). A prompt with a route of its own uses that route, and so does its repair. Any
other repair uses `model.repair`'s own route when the file gives it one. Otherwise the repair uses the
route of the class its call was sent on. A repair keeps the task class of the call it repairs.

| Prompt | Its route on dev | `doctor --routing-file` | Claude first call |
|---|---|---|---|
| `card.select` (complex_reasoning) | Its own route: anthropic_api `claude-sonnet-5-5`, effort high, max_tokens 16384 | A `Prompt route` row (below) | One row: `card.select, card.select's repair (model.repair)` |
| card.select's repair (`model.repair`) | card.select's route | A second `Prompt route` row | Named in card.select's row: same model, no second call (Q4) |
| `card.markup` (complex_reasoning) | The class route: bedrock `anthropic.claude-sonnet-4-6` | No row: it uses its class's route | No row: Bedrock. The Bedrock first call's `dev complex_reasoning` row asks this model, as today. |
| card.markup's repair | The same class route | No row | No row |
| `cite.choose` (draft, high_volume) | The class route: bedrock Haiku 4.5 | No row | No row |
| cite.choose's repair | high_volume's route, since a repair keeps its call's class | No row | No row |

Here is how a person would see doctor's rows on dev, with the `Routing file` row unchanged:

```text
Routing file   …/config/model_routing.dev.yaml: loads; routes complex_reasoning, deep_audit, embeddings, high_volume, rerank
Prompt route   card.select: anthropic_api claude-sonnet-5-5, effort high, in place of complex_reasoning's bedrock anthropic.claude-sonnet-4-6
Prompt route   card.select's repair (model.repair): on card.select's route, anthropic_api claude-sonnet-5-5, effort high
```

* **`--json`.** `data.routing_file` gains `prompt_routes`: a list with one object per row, each with
  the following fields:
  * `prompt` and `repair_of`, which is `null` on the prompt's own row;
  * `provider`, `model_id`, `effort` and `max_tokens`;
  * `task_class`, and `class_route` with its provider and model id.

  A file with no prompt routes gives `[]`. The one test that pins this object whole
  (`test_doctor_routing_file_passes_and_lists_what_a_good_file_routes`) gains the key. No smoke test
  pins it.
* **A `model.repair` prompt route.** If the file ever gives `model.repair` a route of its own, its
  row reads `model.repair: <route>, for the repair of each prompt without a route of its own`.
* **Where a prompt's class comes from.** The prompt registry the build carries, read as `cut` reads
  it (`_committed_prompts()`). If a build has no `prompts/` directory, the row leaves out "in place of
  …". Doctor still passes, because a missing prompt directory is not what `--routing-file` checks.
* **Still offline.** The option still reaches no network. It now reads the prompt files as well as
  the routing file.

Here is the first call's table on dev. Today the run exits 1 with no table.

```text
| Routes | Provider | Model | Outcome | Input tokens | Output tokens | Priced cost |
|---|---|---|---|---|---|---|
| card.select, card.select's repair (model.repair) | anthropic_api | `claude-sonnet-5-5` | accepted | … | … | $… |
```

Each model is still asked once. A prompt route to a model that a class route already calls, on the
same provider and region, joins that row's names. The call goes through the real router stack in live
mode, so it is priced, logged and held to the budget as today. How it reaches the prompt's route is Q4.

Here is the promotion summary under Q3's recommended option. The test plants dev's routing file as
the head's prod file, and the summary gains a section:

```text
**Prompt routes in config/model_routing.prod.yaml:**

* `card.select`: `claude-sonnet-5-5` at max_tokens 16384, effort high, in place of complex_reasoning's `anthropic.claude-sonnet-4-6`; its repair goes there too
```

The gate also gains a `Failed:` line: the gate matches a card report against complex_reasoning's route
alone, so it cannot measure a promotion that gives card.select, card.markup or model.repair a route of
its own yet. A prompt route on any other prompt is named and gated by name only, as a class's model
change is today.

### Files I will touch

**New code:**

* `packages/debate_core/src/debate_core/integrations/models/prompt_route_findings.py` (new). It holds
  each prompt route and its repair's route, with the class route each replaces. It is kept out of
  `routing_policy.py` and the package's `__init__` on purpose: an edit to `routing_policy.py` widens
  the affected set from about 313 test files to 382, because the root conftest reaches it through
  settings. I measured this with a throwaway comment in each file, then restored them.

**Changed code:**

* `packages/debate_cli/src/debate_cli/container.py`: `routing_file_finding` adds the prompt routes,
  given the registry's prompt classes.
* `packages/debate_cli/src/debate_cli/commands/doctor.py`: the rows and the module docstring.
* `packages/debate_core/src/debate_core/integrations/claude_platform/first_call.py`: the targets
  include prompt routes, and a row names the prompt and its repair. The docstring's sentence that the
  key is read from the checkout's `.env` is wrong since v1-e05-t25, and is corrected too.
* `packages/debate_core/src/debate_core/integrations/claude_platform/reachability.py`: `_regions`
  reads prompt routes too (Q5).
* `scripts/compare_evals.py`: the summary section and the fail-closed rule (Q3).

**Configuration and docs:**

* `config/model_routing.dev.yaml`, comment only: the key is read from `~/.debate-research/dev.env`
  since v1-e05-t25, so a dev build's live model commands no longer need to start inside the main
  checkout.
* `docs/runbooks/claude-api-provider.md`:
  * `doctor --routing-file`'s prompt-route rows, and the first call on dev's file;
  * the provider table's stale "the key is set in the main checkout's `.env`".
* `docs/runbooks/prompt-promotion.md`: the gate's new section and rule, if Q3 is A.

**Tests, each written and shown failing first:**

* `packages/debate_cli/tests/commands/test_doctor_routing_file.py`: dev's committed routing file
  gives card.select's row and its repair's row, in the table and in `--json`. The example file gives
  no `Prompt route` row.
* `packages/debate_core/tests/integrations/claude_platform/test_first_call.py`: a routing file
  shaped like dev's, every class on Bedrock and card.select's prompt route on anthropic_api:
  * one call, answered by the prompt route's model;
  * a row naming `card.select` and its repair;
  * exit 0;
  * nothing printed holds the key.
* `packages/debate_core/tests/integrations/models/test_prompt_route_findings.py` (new): the
  prompt-route findings for each of the prompts above, including the `model.repair` route case.
* `tests/scripts/test_compare_evals.py`: the summary names card.select's route on dev's file, planted
  as prod's, and fails closed.
* `packages/debate_core/tests/integrations/claude_platform/`: the region test, if Q5 is A.

**Unchanged:** every prompt file and version, every route and effort, prod's routing,
`config/promoted.yaml`, `promotion_manifest.py` and its consistency rules. Prod is already held by
`test_prod_routes_hold.py`, which fails if prod's file gives any prompt a route of its own. The Bedrock
first call is also unchanged (Q5).

### Questions for the PM

**Q1. Packages.**

The spec lists `debate_core.application`, but nothing in this task is in it. The code it has to change
is in these places:

* `debate_core.integrations.models`, where the routes are read;
* `debate_core.integrations.claude_platform`, for the first call and doctor's region;
* `packages/debate_cli`, which the spec already lists;
* `scripts`, also listed.

* **A (recommended):** amend `constraints.packages` to add `debate_core.integrations.models` and
  `debate_core.integrations.claude_platform`.
* **B:** keep the list, and do the reading in `debate_cli`. That puts routing rules in the CLI, which
  CLAUDE.md forbids, and the first call still could not be changed.
* **C:** move the first call out of the task.

Why A: the spec's own ac1 and ac2 need changes in both integration modules.

**Q2. What doctor shows, and under which option.**

* **A (recommended):** show only the prompts whose route differs from their class's route, each with
  its repair and the class route it replaces, under `--routing-file` only. That is two rows on dev.
* **B:** A, plus one row per generative class naming its model and the registered prompts it serves:
  three more rows on dev, which also show card.markup and cite.choose.
* **C:** A, plus the `--claude` rows naming the routes that use each provider. For example: `used by
  card.select and its repair`.

Why A: it is what the spec asks for ("where it differs from its class's"). It stays offline, and the
coach's `doctor --claude` row stays as it is.

**Q3. What "the promotion summary" is, and what it does with a prompt route.**

I read it as `scripts/compare_evals.py gate`'s job summary, the only summary the promotion reads.
`promotion_manifest.py` prints none.

* **A (recommended):** name every prompt route in prod's file at the head and at main, and fail closed
  when the head gives card.select, card.markup or model.repair a route of its own.
* **B:** name them only. This leaves the hole above: a 4.6 report would pass a hybrid promotion.
* **C:** teach the gate to match a hybrid report, comparing `prompt_routes` and `answered_by` against
  prod's prompt routes. That is a task of its own, needed before the owed dev-to-main promotion if it
  carries the hybrid.
* **D:** take the promotion summary out of ac1, because the gate reads only prod.

Why A: ac1 asks for the summary to name the route, and B would name a route the gate then passes
unmeasured. `test_prod_routes_hold.py` already stops a prod prompt route, so A adds no new
restriction. It makes the gate say why it fails.

**Q4. How the first call reaches a prompt's route.**

The real router sends a call to a prompt's route by its prompt id. So the diagnostic's own id,
`claude.first-call`, can never reach card.select's route.

* **A (recommended):** send the probe as `card.select` at version `first-call`, through the real
  stack. The usage log records one card.select call at that version, a few hundred tokens. The repair
  is named in the row by the same rule the router applies, with no second call.
* **B:** send it as a repair of card.select (`model.repair` at `first-call`, `failed_prompt`
  `card.select@first-call`). That exercises the repair dispatch live, and the usage log records
  model.repair.
* **C:** send both A and B, two calls per prompt route.

Why A: one call per model is the module's rule, and the unit tests already prove the repair dispatch
(v1-e09-t16).

**Q5. The other class-routes-only readers.**

* **A (recommended):** fix doctor `--claude`'s region lookup to read prompt routes (one expression),
  and leave the Bedrock first call alone. No prompt route goes to Bedrock, and its row already asks
  card.markup's model. A follow-up would cover a Bedrock prompt route.
* **B:** also make the Bedrock first call ask a Bedrock prompt route's model. It runs six probes per
  target, so this is a larger change for a case nothing uses.
* **C:** change neither.

**Q6. Live evidence.**

* **A (recommended):** no live run. ac1 and ac2 are shown by tests over dev's committed file.
* **B:** after the tests, hand the operator one Claude first call on dev's routing file: one call to
  Sonnet 5.5, under $0.02, run from any folder now that the key is in `~/.debate-research/dev.env`.
  This needs your approval first.

### The PM's rulings (2026-12-17)

* **Q1 A.** `debate_core.integrations.models` and `debate_core.integrations.claude_platform` join
  `constraints.packages`. The spec is amended in this branch, with the ruling as a comment above the
  two entries.
* **Q2 A.** Doctor shows prompt routes under `--routing-file` only.
* **Q3 A, guarded.** The summary names prod's prompt routes at the head and at main. The gate fails
  only when the head gives card.select, card.markup or model.repair a route of its own that the card
  report was not matched against. Before building, I had to state whether the rule would fail the
  coming dev-to-main promotion, `v1-e09-t29` (below).
* **Q4 A.** One probe, sent as card.select at version `first-call`. Its repair is named in the same
  row.
* **Q5 A.** Doctor `--claude`'s region lookup reads prompt routes. The Bedrock first call is
  unchanged, and its case is a follow-up.
* **Q6 A.** No live call.

### Q3's rule and the coming promotion (v1-e09-t29), checked before building

**It would not fail the promotion.** The rule fires only when the head's prod file gives card.select,
card.markup or model.repair a route of its own. Neither side of the promotion has one:

* `config/model_routing.prod.yaml` holds no `prompt_routes` key on `origin/dev` (`84d203a`), on
  `origin/main` (`47a9e62`), or on the PM's unmerged `specs/pm-batch-2026-12-17` (`8b63fb2`), which
  files t29: `git show <ref>:config/model_routing.prod.yaml | grep -c prompt_routes` gives 0 for each.
* `config/promoted.yaml` on dev names the class-route report,
  `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json`, and records no prompt
  route.
* Today's gate, dev against main, passes:
  `uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref origin/dev` → `### Prompt
  promotion: pass`, exit 0. The candidate is that report, `matched`.

Dev's own `prompt_routes: card.select` is in `config/model_routing.dev.yaml`, which the gate never
reads as prod's. t29 forbids changing a route in the promotion. `test_prod_routes_hold.py` already
fails dev's tests on any prod prompt route. So the rule can fire only on a later pull request that
moves a prompt route into prod, which is where it is meant to fire. After building, the same gate
command is run again and must still pass (Acceptance criteria).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `doctor-and-first-call-read-prompt-routes` | Not started | Proposal above; waiting for Q1 to Q6 |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: doctor, the promotion summary and the first-call smoke name card.select's own route on dev's routing file, by tests shown failing first | NOT RUN | Proposal only |
| ac2: doctor and the first-call smoke name card.select's repair route on dev's routing file, by tests shown failing first; dev's routing comment names `~/.debate-research/dev.env` | NOT RUN | Proposal only |
| Node: `uv run pytest packages/debate_cli/tests -k "doctor or routes"` | NOT RUN | Proposal only |

## Files changed

This report only.

## Deviations from the spec

None yet. Q1, and Q3 if the answer is D, would amend the spec.

## Decisions and assumptions

* **Prerequisite.** `v1-e09-t12` is `Succeeded`
  (`uv run scripts/validate_specs.py --require-succeeded v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate`).
* **"The first-call smoke" is the Claude first call**
  (`debate_core.integrations.claude_platform.first_call`). That is the module v1-e09-t12's follow-up
  named, and no test under `tests/smoke` makes a first call.
* **cite.choose is described as dev runs it.** It is a draft on high_volume, with no prompt route,
  and dev leaves `models.cite_choose_version` unset. It appears in no new row. v1-e09-t17's and
  v1-e09-t20's recordings are unaffected: no prompt, version, route or effort changes.
* **Affected-set reach, measured with a throwaway comment in each file and restored after.**
  `routing_policy.py` alone reaches 337 files. The planned files without it reach 313, and with it 382.
  None reaches the whole selection, so the run before the report fits the 600-second bound.

## Operator follow-ups

None.

## Follow-up work

None yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
