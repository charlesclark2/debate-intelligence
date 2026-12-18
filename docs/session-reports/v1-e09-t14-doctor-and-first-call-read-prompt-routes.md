# Session report: v1-e09-t14-doctor-and-first-call-read-prompt-routes

| | |
|---|---|
| Task | `v1-e09-t14-doctor-and-first-call-read-prompt-routes` — Doctor and the first-call smoke show each prompt's own route, not only its task class's |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t14-doctor-and-first-call-read-prompt-routes.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t14-doctor-and-first-call-read-prompt-routes.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t14-doctor-and-first-call-read-prompt-routes` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Doctor, the Claude first call and the prompt-promotion gate now read `prompt_routes`. On dev's
committed routing file:

* **`doctor --routing-file`** adds two `Prompt route` rows. One is card.select on anthropic_api
  `claude-sonnet-5-5`, effort high, in place of complex_reasoning's bedrock Sonnet 4.6. The other is
  card.select's repair, on card.select's route. `--json` gives them under
  `routing_file.prompt_routes`.
* **The Claude first call** asks Sonnet 5.5 once, in a row naming `card.select, card.select's repair
  (model.repair)`. Before, it found no Claude route in dev's file and exited 1.
* **The gate** lists prod's prompt routes at the head and at main. It fails a card.select,
  card.markup or model.repair route of its own that the named card report did not record.
* **`doctor --claude`** checks Claude Platform on AWS in a prompt route's region too.

card.markup, cite.choose and their repairs use their classes' routes, so they get no row (Q2 A).

**The gate does not change the coming promotion (v1-e09-t29).** I checked this before building it, as
the PM asked:

* prod's routing file has no prompt route on dev or on main;
* the new gate's summary for dev against main is byte-identical to the old one: pass, exit 0;
* the guard rule itself is held by five planted breaks, all caught.

**Nothing else moved:**

* dev's routing file changed in its comment only, which now names `~/.debate-research/dev.env`. It
  parses to the same routes.
* No prompt, version, route or effort changed.
* No model was called.

Every new test was run red first. Twelve planted breaks were all caught.

**What the PM should look at first:**

* the gate's new rule (Decisions, "The gate's prompt-route rule");
* the first call's usage-log entry: one probe recorded as `card.select` at version `first-call`
  (Q4 A).

## The proposal and the PM's rulings

The proposal as it went to the PM on 2026-12-16, then the rulings of 2026-12-17.

### Proposal (2026-12-16)

#### What each one reads today

I read the code, then measured offline: dev's profile, a scratch `HOME`, no network.

| Surface | Where its routes come from | What it shows on `config/model_routing.dev.yaml` |
|---|---|---|
| `doctor --routing-file` | `RoutingPolicy.load(models.routing_file)`. `check_routing_file` keeps only `routed_task_classes` | `…/model_routing.dev.yaml: loads; routes complex_reasoning, deep_audit, embeddings, high_volume, rerank`, exit 0. No model and no prompt are named. |
| Claude first call (`python -m debate_core.integrations.claude_platform.first_call`) | `claude_targets(policy)`, which reads class routes only (`policy.resolve(task_class)`) | `claude_targets` returns `{}`. The run prints `… routes no generative task class to a Claude provider.` and exits 1. Sonnet 5.5, which card.select and its repair use on dev, gets no first call. |
| Promotion summary (`scripts/compare_evals.py gate`, the `prompt-promotion` job's summary) | `config/model_routing.prod.yaml`'s `routes` only, read from git at the head and at main | Prod has no prompt route today. If it gained one, the summary would not name it. The card section would then match the class route's report, Sonnet 4.6's, against a promotion that cuts on another model, and pass. |
| `doctor --claude`, region for `claude_platform_aws` | `reachability._regions`, which reads class routes only | Nothing changes on dev, which routes nothing to `claude_platform_aws`. A prompt route there would get "no route names claude_platform_aws". |

#### What each will print, prompt by prompt, on dev's routing file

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

#### Files I will touch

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

#### Questions for the PM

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
| `doctor-and-first-call-read-prompt-routes` | Done | Built in this order, each part red first: findings, doctor, first call, region, gate, then the dev comment and the runbooks |

## Acceptance criteria

Commit ids are after `scripts/task sync` onto `origin/dev` `7d6fdc1`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: doctor, the promotion summary and the first-call smoke each name card.select's own route on dev's routing file, by tests shown failing first | PASS | See [ac1's evidence](#ac1-evidence-card-selects-own-route-on-devs-file). |
| ac2: doctor and the first-call smoke name card.select's repair route on dev's routing file, by tests shown failing first; dev's routing comment names `~/.debate-research/dev.env` | PASS | See [ac2's evidence](#ac2-evidence-card-selects-repair-route-and-the-key-comment). |
| Node: `uv run pytest packages/debate_cli/tests -k "doctor or routes"` | PASS | Under `hard_stop.py 115`: `135 passed in 14.90s`, before the sync. Rerun after the sync: `135 passed in 12.05s`. |

### ac1 evidence: card select's own route on dev's file

Each surface's tests read dev's committed routing file:

* **Doctor:** `test_doctor_routing_file.py`.
  * Red against the unchanged doctor: `5 failed, 8 passed`.
  * Green: `14 passed`.
  * The test `…names_card_select_s_own_route_and_its_repair_s_on_dev_s_file` holds the JSON. The test
    `…rows_for_dev_s_prompt_route_as_a_person_sees_it` holds the row
    `Prompt route card.select: anthropic_api claude-sonnet-5-5, effort high, in place of
    complex_reasoning's bedrock anthropic.claude-sonnet-4-6`.
* **Promotion summary:** `test_compare_evals.py`.
  * Red: `10 failed, 73 passed`. With dev's card.select route planted as prod's, the old gate printed
    "Card selection's promoted state is unchanged" and passed.
  * Green: `83 passed`.
  * The summary now reads `* \`card.select\`: \`claude-sonnet-5-5\` at max_tokens 16384, effort high,
    in place of complex_reasoning's … ; its repair goes there too. main: none.`
* **First call:** `test_first_call.py`.
  * Red: `6 failed, 13 passed`. Dev's file found no target.
  * Green: `19 passed`.
  * One call goes to the route's model, with its effort, recorded as `card.select@first-call` and
    priced. `main` prints the row and exits 0.
* **The findings doctor renders:** `test_prompt_route_findings.py`.
  * Red against a skeleton that returned nothing: `7 failed, 2 passed`. The 2 that passed are the
    files with no prompt route.
  * Green: `9 passed`.

### ac2 evidence: card select's repair route and the key comment

* **Doctor:** the same tests hold the repair. The JSON row is `{"prompt": "model.repair",
  "repair_of": "card.select", …}`, and the table row is `Prompt route card.select's repair
  (model.repair): on card.select's route, anthropic_api claude-sonnet-5-5, effort high`.
  * One findings test checks each row against the route the router itself resolves for that call
    (`routed_prompt_id`, `for_prompt`).
* **First call:** the row reads `card.select, card.select's repair (model.repair)`. These tests were
  in the same red and green runs as ac1.
* **The comment:** `grep -c 'dev.env' config/model_routing.dev.yaml` → `2`. The changed sentence
  reads: the key "is read from ~/.debate-research/dev.env since v1-e05-t25, from any folder". Dev's
  file parses to the same document as before (`parsed routes identical: True`).

### Planted breaks

Each planted break ran the tests of the file it changed, and every file was restored after:

| Break | Result |
|---|---|
| Gate: guard ignores what the report records | CAUGHT (1 failed) |
| Gate: guard compares model_id only | CAUGHT (2 failed) |
| Gate: guard never runs | CAUGHT (6 failed) |
| Gate: a card prompt route change is not a card change | CAUGHT (2 failed) |
| Gate: guard skips model.repair | CAUGHT (1 failed) |
| Findings drop the repair | CAUGHT (9 failed) |
| Findings name complex_reasoning's route for every class | CAUGHT (2 failed) |
| Doctor shows no prompt-route row | CAUGHT (3 failed) |
| First call skips prompt routes | CAUGHT (5 failed) |
| First call sends the probe as its own diagnostic prompt | CAUGHT (4 failed) |
| First call names no repair | CAUGHT (3 failed) |
| Region lookup ignores prompt routes | CAUGHT (1 failed) |

### Checks before the report

All of these ran after the last code change and after the sync.

* **The affected set:** `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`
  → the whole selection, 314 test files, run to the end in two passes:

  1. **One run, stopped.** It stopped at its 600-second limit (exit 124) about 97% through the fast
     tests, with no failure before the stop. The load average reached about 50 to 69 while it ran
     every test on every core, and the slow tier never started.
  2. **The same selection in three bounded parts:**
     * the 288 files outside `bucket_mode`, run with CI's markers under `hard_stop.py 600` →
       `8647 passed, 3 warnings in 475.32s`. The warnings come from the network-guard smoke tests'
       deliberate socket blocks.
     * the 26 `bucket_mode` files under `hard_stop.py 400`, as working agreement 10 allows that
       directory → `351 passed in 135.74s`.
     * the slow tier, run with the script's own `run_slow_tests` over the 314 files under
       `hard_stop.py 600` → `Slow tests: 6 test files, pytest exited 0 after 7 s; passed` (12
       passed)..
* **Format and lint:** `uv run ruff format --check .` → `2406 files already formatted`;
  `uv run ruff check .` → `All checks passed!`.
* **Types:** `uv run pyright`, the whole project as CI runs it → `0 errors, 0 warnings, 0
  informations`.
* **Imports and handlers:** `uv run lint-imports` → `Contracts: 22 kept, 0 broken`;
  `scripts/check_thin_handlers.py` → `79 … within 25 statements`.
* **Docs:** `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` and
  `scripts/docs_index.py --check-descriptions` → OK.
* **Specs:** `uv run scripts/validate_specs.py` → `OK`.
* **The gate on real refs:** `uv run scripts/compare_evals.py gate --main-ref origin/main --head-ref
  origin/dev` and `--head-ref HEAD` → both `### Prompt promotion: pass`, exit 0, no prompt-route
  section. Dev's summary is byte-identical to the one taken before the change.

## Files changed

* **`debate_core.integrations.models`:** `prompt_route_findings.py` (new) holds each prompt route and
  its repair's, with the class route each replaces.
* **`debate_core.integrations.claude_platform`:**
  * `first_call.py`: prompt routes are targets, a row names the prompt and its repair, and the probe
    carries the prompt id at version `first-call`. The docstring's key sentence follows v1-e05-t25.
  * `reachability.py`: the region lookup reads prompt routes.
* **`packages/debate_cli`:**
  * `doctor.py`: the `Prompt route` rows, the JSON key, and the help and docstrings.
  * `container.py`: `prompt_route_findings()` reads the build's prompt classes.
* **`scripts/compare_evals.py`:** the prompt-route section, the guarded rule, and a card prompt route
  change counting as a card change.
* **Tests:**
  * `test_prompt_route_findings.py` (new);
  * `test_doctor_routing_file.py`, `test_first_call.py`, `test_reachability.py`,
    `test_compare_evals.py`;
  * `test_doctor.py` and `test_installation.py`, whose pinned list of the container's integrations
    gains `prompt_route_findings` (51).
* **`config/model_routing.dev.yaml`:** the key sentence of the comment only.
* **`docs/runbooks`:**
  * `claude-api-provider.md`: where the key lives, dev's prompt route, what each check shows, and what
    still reads class routes only;
  * `prompt-promotion.md`: step 7, prompt routes.
* **The spec:** `constraints.packages`, per Q1 A. Also this report.

## Deviations from the spec

* **Scope amended by the PM's ruling (Q1 A, 2026-12-17).** `debate_core.integrations.models` and
  `debate_core.integrations.claude_platform` were added to `constraints.packages` in this branch
  (`d294690`), with the ruling as a comment above them.

## Decisions and assumptions

* **The gate's prompt-route rule** (Q3 A, guarded).
  * **When it fails.** The head's prod file gives card.select, card.markup or model.repair a route of
    its own, and the report the head's `config/promoted.yaml` names does not record that prompt under
    `prompt_routes` with the same `model_id`, `max_tokens`, `temperature` and `effort`.
  * **Why.** The card section matches a report against complex_reasoning's route alone, so it never
    measured that route.
  * **A report that does record the route.** It is not failed by this rule. It still fails the
    existing `answered_by` match, because the gate does not match a report answered by two models
    (Follow-up work).
  * **Two fail-toward-more extensions.**
    * A change to a card prompt's own route counts as a card change, so the card section runs rather
      than saying "unchanged".
    * The `coach-approved` label rule reads "complex_reasoning's model" as including a card prompt's
      own prod route.
  * **Other prompts.** A prompt route for any other prompt is named and gated by name only.
* **Doctor's JSON** (Q2 A).
  * `routing_file.prompt_routes` is always present: `[]` for a file with no prompt route, and for a
    file that does not load.
  * The one test that pinned the object whole gained the key. No smoke test pins it (grepped).
* **Doctor on a build with no prompts.** It names each prompt route with no "in place of" and still
  passes. This was shown red with the fallback taken out (`CONFIGURATION_ERROR`, exit 1).
* **The first call's probe** (Q4 A).
  * **How it reaches the route.** A target that only a prompt route reaches is asked as that prompt at
    version `first-call`, on the first generative class the file routes. A prompt route answers every
    generative class, and the router dispatches by prompt id.
  * **Repairs.** The repair is named in the row and not called.
  * **A dedicated `model.repair` route.** It is named `model.repair (each repair of a prompt without a
    route of its own)`.
  * **A shared model.** A prompt route to a model a class route already calls joins that row, so each
    model is still asked once.
  * **The message with no Claude target** now reads "routes no generative task class and no prompt to
    a Claude provider".
* **Placement.** The findings live in a new module, outside `routing_policy.py`. An edit there widens
  the affected set from about 313 to 382 test files, because the root conftest reaches it through
  settings.
* **The sync.** `origin/dev` moved during the session by the PM batch (#1053, `7d6fdc1`), which also
  edits this spec's priority. `scripts/task sync` rebased the unpushed branch cleanly, so nothing was
  pushed. The spec carries both edits, and every check above was run after the sync.
* **Dev moved once more after the checks:** #1054 (v1-e39-t31, `0e28c0a`). It shares no file with this
  branch (`comm` of the two `--name-only` diffs is empty), so I did not sync again. The sync that
  `scripts/task pr` needs, and the docs-refresh commit that follows every merge, will need the
  affected set run again after it, by the PM's instruction.
* **The runbook's key sentences** follow the spec's statement that the key lives in
  `~/.debate-research/dev.env` since v1-e05-t25. That covers the provider table in
  `claude-api-provider.md` and the recording note in `prompt-promotion.md`.

## Operator follow-ups

None. No live call was made (Q6 A).

## Follow-up work

* **The Bedrock first call reads class routes only** (Q5 A, for the PM to file in E05 or the upkeep
  epic). `debate_core.integrations.bedrock.first_call` builds its targets from `policy.resolve(task_class)`.
  So a prompt route to a Bedrock model gets no first call, and no probe of what that model accepts.
  * No prompt route goes to Bedrock today, and dev's card.markup model is already asked as
    `dev complex_reasoning`.
  * The change would mirror the Claude one: prompt-route targets with their own rows, keyed like class
    targets, and sent as the prompt at version `first-call`.
  * It runs six probes per Claude target, so its tests are larger.
* **The gate cannot yet match a hybrid report** (Q3 C). A promotion that puts a card prompt route into
  prod's file fails today, by design:
  * if its report did not record the route, by this task's rule;
  * if it did, by `answered_by` not being one model.
  * Before any such promotion, `match_problems` needs to compare `prompt_routes` and accept the models
    those routes name as `answered_by`. `test_prod_routes_hold.py` would need its ruling revisited at
    the same time.
* **The promotion manifest's consistency check** (`promotion_manifest.py`,
  `PromotionManifest.consistency_problems`) still reads prod's class routes only. It is unchanged,
  because prod has no prompt route and the tests above hold that; it belongs with the item above.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**

**Verdict:** ACCEPTED

**Reviewed by / date:** PM (Claude), 2026-12-17

**Notes:**

Accepted (complete).

1. ac1 and ac2 PASS, and the node's criterion passes (135 passed). The red runs and the 12 of 12
   planted breaks are accepted.
2. Q3's guard is satisfied. Prod has no prompt route on dev, on main or in the batch, and the gate for
   dev against main passes, byte-identical. The rule and its two fail-toward-more extensions are
   accepted.
3. The deviation (packages, per Q1 A) is CONFIRMED. The decisions are accepted.
4. The affected set ran whole in bounded parts after the sync (8647 + 351 + 12 passed). Dev moved
   again with v1-e39-t31, which shares no file. Rerun the affected set after the sync that
   `scripts/task pr` makes.
5. Follow-ups for the next PM batch:
   * the Bedrock first call reads prompt routes (E05);
   * the gate matches a hybrid report, and the manifest's consistency check reads prompt routes,
     before any promotion carries a card prompt route to prod.
