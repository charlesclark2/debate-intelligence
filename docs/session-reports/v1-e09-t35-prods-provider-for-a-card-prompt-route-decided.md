# Session report: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided

| | |
|---|---|
| Task | `v1-e09-t35-prods-provider-for-a-card-prompt-route-decided` — Which provider and key a card prompt route uses in prod is decided, for the coach's CLI and for web cutting |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t35-prods-provider-for-a-card-prompt-route-decided.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t35-prods-provider-for-a-card-prompt-route-decided.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t35-prods-provider-for-a-card-prompt-route-decided` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The provider is decided** (coach, 2026-12-24) and recorded in
[ADR-0023](../adr/0023-which-provider-runs-the-card-prompts-in-prod.md):

* **The coach's command line (CLI)** may use the Claude API in prod once a card candidate passes the promotion gate. Until
  then it stays on Sonnet 4.6 on Bedrock. Bedrock was to be used instead if AWS granted the Sonnet 5.5 quota. AWS closed
  the requests without raising it (read 2026-12-25).
* **Web cutting** stays on Sonnet 4.6 on Bedrock.
* **Nothing changes in prod today.** No candidate passes yet, and no code, setting, route, key or policy changed here.

**What needs someone now:**

| Who | What | Where |
|---|---|---|
| PM | File five tasks. The sixth is not needed, because AWS did not grant the quota | [Tasks to file](#tasks-for-the-pm-to-file) |
| Coach | Apply policy version 1.26, in a pull request of its own | [Policy text](#policy-version-126-ready-to-apply) |

**The next card work needs no new provider.** v1.1.0 is tagged, so it waits only for `v1-e09-t43`, which is
`Pending` on dev. The order is prod's baseline on golden set version 2, promoted by itself, then card.select 1.1.1 with
card.markup 2.0.0 on Sonnet 4.6.

## Rulings of 2026-12-24

The PM relayed these on 2026-12-24. Every decision marked "Coach" is Charlie's, dated 2026-12-24. They were recorded here
before the ADR was written.

| # | By | Ruling |
|---|---|---|
| 1 | Coach | Accepted: the CLI may use the Claude API key in prod once a candidate passes the gate. Until then, Sonnet 4.6. If the quota is granted first, Bedrock |
| 2 | Coach | Accepted: web cutting stays on Sonnet 4.6 on Bedrock |
| 3 | PM | Accepted: the CLI and the web may run different models. File the web's own routing file with the option A tasks, and build it only when a CLI route is about to move |
| 4 | Coach | Accepted: a second key in its own Console workspace with its own limit. The key is created only when a route is ready to use it |
| 5 | Coach | Accepted, and Draft 1 is approved as written, as policy version 1.26 |
| 6 | PM | The order is accepted, with one change. After v1.1.0, prod's baseline is recorded on golden set version 2 and promoted by itself. Then **card.select 1.1.1**, not 1.1.0, is measured with card.markup 2.0.0, both on Sonnet 4.6. One set of recordings also serves `v1-e42-t11`. The underlining density risk is stated beside the result |
| 7 | PM | Accepted: ADR-0023 |
| 8 | PM | Accepted: the build tasks are filed as `Blocked` |
| 9 | Coach | Accepted: ask AWS once more, in all three regions, with a read-only check first. The request holds no personal details beyond what the form needs |
| Gaps | PM | The cut worker role's prompt routes and Sonnet 5.5 in the budget alarm go into one `Blocked` task, which opens only if AWS grants the quota |

card.select 1.1.1 is 1.1.0 plus the one-passage rule (`v1-e09-t34`). `v1-e09-t43` showed why it is needed: 8 of 30 saved
1.1.0 answers grow by more than 3,000 characters once their passages are joined.

## Tasks for the PM to file

Five tasks to file, and a sixth that is kept here but not needed now. `tNN` stands for the number
the PM gives. Each block is the Goal's `spec` and `status`; the header, labels and Plan are the usual ones, with one node.

| # | Task | Epic | Phase | Opens when |
|---|---|---|---|---|
| 1 | Prod's baseline on golden set version 2 | E09 | `Pending` | `v1-e09-t43` is done. v1.1.0 is tagged (read 2026-12-25) |
| 2 | card.select 1.1.1 with card.markup 2.0.0 | E09 | `Pending` | Task 1 is done |
| 3 | The Claude key allowed in `prod.env` | E09 | `Blocked` | A Claude API candidate passes the gate |
| 4 | The web's own routing file and pins | E42 | `Blocked` | The same: a CLI route is about to move |
| 5 | The CLI's card selection moves | E42 | `Blocked` | The same, after tasks 3 and 4 |
| 6 | Sonnet 5.5 on Bedrock, for the worker and the alarm | E42 | Do not file | AWS did not grant the quota ([answer](#operator-follow-ups)) |

* **They pass the validator.** I filed all six, with numbers and epic nodes, in a throwaway copy of the repository:
  `OK: 798 files, 42 epics, 733 tasks, 23 releases`. Task 1 was `Blocked` in that copy; only its phase and last sentence
  have changed since.
* **Tasks 4 to 6 are in E42** because they build on `v1-e42-t08` or on each other, and an E09 task may not depend on one of
  a later release.
* **`v1-e42-t11` should depend on task 2.** I have not seen its spec. If it also writes card.select 1.1.1 or records it,
  one of the two should give that up.
* **Task 2 changes both prompts at once,** as ruled. If the pair fails, the report alone will not say which prompt caused
  it. card.select's recorded answers can be reused to measure 1.1.1 with card.markup 1.1.0 at the markup's cost alone.

#### 1. Prod's baseline is recorded on version 2 of the golden set and promoted by itself

* **Name:** `v1-e09-tNN-prods-baseline-on-golden-set-version-2`
* **Order:** First. It waited for the v1.1.0 tag, which is out, so it is `Pending`. It still needs `v1-e09-t43`,
  which was `Pending` on dev on 2026-12-25.
* **Plan node:** effort 3h; criterion "Promotion gate tests pass": `uv run pytest tests/scripts/test_compare_evals.py`

```yaml
spec:
  description: >-
    The promotion gate refuses every card change, because main's baseline was scored on version
    1 of the golden set and the set is at version 2. Follow docs/runbooks/prompt-promotion.md,
    "Moving the baseline to a new golden set". The session writes the operator's record and
    replay commands for card.select 1.1.0 and card.markup 1.1.0 on
    config/model_routing.prod.yaml (Sonnet 4.6 on Bedrock), all 30 cards, one sample, capped at
    $3; the version 1 report cost $2.04. The checkout has v1-e09-t43, which joins a cut's
    passages before the markup call, so the recording asks what the tool now asks. The session
    commits the report, names it under golden_evaluation.report, and proposes the new event
    floors by the rule that made the present ones (the baseline less 5 points, rounded down) for
    the PM to rule on. The report states how many cuts had several passages, how many grew by
    more than 3,000 characters when joined, and the average share of a cut underlined beside the
    coach's. The promotion that carries it changes no card pin, route or repair prompt. If the
    floors travel with new files under prompts/card/, the pull request needs the coach-approved
    label, which only the coach applies. (The PM's ruling of 2026-12-24 on v1-e09-t35: after
    v1.1.0, which is tagged.)
  priority: 2
  constraints:
    packages:
      - tests/evals/baselines/card_spans
      - config
      - docs/runbooks
      - docs/data
    forbidden:
      - "A live model call by a session (the operator records)"
      - "Changing a card pin, a route, the repair prompt or a prompt"
      - "Event floors the PM has not ruled on"
      - "Recording a second sample in the hope of a different baseline"
  context:
    - kind: TaskRef
      name: v1-e09-t37-the-golden-set-has-a-version-2
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t43-a-cut-never-leaves-text-out-of-its-middle
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided
      relation: dependsOn
  acceptanceCriteria:
    - id: ac1
      description: >-
        The report of all 30 cards on golden set version 2 is committed and named in
        config/promoted.yaml, with its cost, its counts of joined cuts and its underlined
        share beside the coach's in the session report.
    - id: ac2
      description: >-
        The PM's new event floors are in config/eval_thresholds.yaml with golden_set_version
        2, who ruled and the date.
    - id: ac3
      description: >-
        The gate passes on the promotion as a baseline-only one, and the report and floors
        are on main (operator).
status:
  phase: Pending
```

#### 2. card.select 1.1.1 with card.markup 2.0.0 is measured on Sonnet 4.6, once, for the command line and for web cutting

* **Name:** `v1-e09-tNN-card-select-1-1-1-measured-with-markup-2-0-0`
* **Order:** Second. `v1-e42-t11` should depend on it, so that it reuses this report and records nothing itself.
* **Plan node:** effort 6h; criterion "Card selection and promotion checks pass": `uv run pytest packages/debate_core/tests/integrations/models/test_promotion_manifest.py packages/debate_core/tests/application/test_card_select_candidates.py`

```yaml
spec:
  description: >-
    Release card.select 1.1.1: 1.1.0's text with one change, that a card is one continuous
    passage. v1-e09-t43 found that 8 of 30 saved 1.1.0 answers grow by more than 3,000
    characters once their passages are joined. Nobody has measured the rule on Sonnet 4.6. The
    PM reads the prompt text before anything is recorded. Then measure 1.1.1 with card.markup
    2.0.0, both on Sonnet 4.6 on Bedrock (config/model_routing.prod.yaml), after the version 2
    baseline is on main. One set of recordings serves the coach's command line in prod and
    v1-e42-t11, the cut worker's newer card.select, because the worker runs the promoted
    versions on the same routes. Everything goes into one cassettes root that v1-e42-t11 names
    too. First the 20 dev cards are recorded (about $1) and the PM reads the result. If the PM
    agrees, the 10 held-out cards are recorded once (about $1), and a replay of split all from
    the same root makes the one report, with no further call. That is one sample. The session
    report gives, against the version 2 baseline: held-out selection F1 and underline recall,
    refusals, the cards answered with several passages, those that grow by more than 3,000
    characters when joined, and the cost a card. **Beside the underline result it states the
    density risk:** the average share of a cut underlined, next to what the coach underlined in
    the same cuts and the coach's own "about half". card.markup 2.0.0 underlined 0.55 of a cut
    on the dev cards, where the coach underlined 0.35. More underlining raises recall, and no
    gate rule checks the amount, so the PM and the coach judge it before anything is pinned. If
    the pair passes the gate's comparison and they agree, one pull request into dev moves both
    pins, both constants and the named report. The command line and the worker then move
    together. If the pair fails, nothing is pinned. card.select's recorded answers can be reused
    (--reuse) to measure 1.1.1 with card.markup 1.1.0 at the markup's cost alone, if the PM asks
    for it. If cuts still have several passages, the task goes back to the PM: a limit that
    refuses a card is ruled out. The golden set stays at version 2 until this is on main, so
    v1-e09-t39 waits or finishes before the baseline is recorded.
  priority: 2
  constraints:
    packages:
      - prompts
      - config
      - debate_core.application
      - packages/debate_core/tests
      - packages/debate_cli/tests
      - packages/debate_workers/tests
      - tests/evals
      - docs/data
      - docs/runbooks
    forbidden:
      - "A live model call by a session (the operator records)"
      - "Recording before the version 2 baseline is on main"
      - "Recording the held-out cards more than once, or tuning on them"
      - "Changing a released prompt version, a route or a threshold"
      - "A pin before the PM and the coach have read the density beside the scores"
  context:
    - kind: TaskRef
      name: v1-e09-tNN-prods-baseline-on-golden-set-version-2
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t18-spans-by-sentence-and-word-ids
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t43-a-cut-never-leaves-text-out-of-its-middle
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided
      relation: dependsOn
  acceptanceCriteria:
    - id: ac1
      description: >-
        card.select 1.1.1 is released with the PM's agreed text, and a test shows that it
        differs from 1.1.0 in the one-passage rule alone.
    - id: ac2
      description: >-
        One cassettes root holds the dev and held-out recordings, one report of split all is
        committed, and the session report names both for v1-e42-t11.
    - id: ac3
      description: >-
        The session report compares the pair with the version 2 baseline on every figure
        above, with the density risk stated beside the underline result.
    - id: ac4
      description: >-
        The PM's and the coach's decision is recorded with its date, and dev's pins,
        constants and named report have moved together or not at all.
status:
  phase: Pending
```

#### 3. Prod's own settings file may hold a Claude API key, and only the card prompts may use it

* **Name:** `v1-e09-tNN-prods-settings-file-allows-the-claude-key`
* **Order:** Option A.
* **Plan node:** effort 4h; criterion "Settings and prod route checks pass": `uv run pytest packages/debate_core/tests/application/test_settings_user_credentials.py packages/debate_core/tests/integrations/models/test_prod_routes_hold.py`

```yaml
spec:
  description: >-
    ADR-0023 lets the coach's command line run card.select and card.markup through the Claude
    API in prod. ~/.debate-research/prod.env refuses the key by name
    (DEV_ONLY_USER_CREDENTIALS). Allow it there, with the same private-file check and hiding as
    in dev, and correct the text that says prod has no use for it. A test holds every other prod
    call to Bedrock: in config/model_routing.prod.yaml only card.select, card.markup and their
    repair calls may name another provider, and landscape classification, which sends disclosed
    text, is named in the test. With no such route in prod's file, prod behaves as it does
    today. docs/runbooks/claude-api-provider.md gains the steps for prod's key: a new Console
    workspace, its own monthly spend limit equal to prod's models.budget_usd_monthly ($100
    today, $70 after v1-e42-t09), and a key pasted into prod.env without being printed. The
    runbook says the coach creates the key only when a route is ready to use it. No key is
    created in this task. (Blocked, 2026-12-24, the PM's ruling on v1-e09-t35.) Blocked until a
    card candidate on the Claude API passes the gate's comparison; cancelled if Bedrock is used
    instead (ADR-0023, 7).
  priority: 3
  constraints:
    packages:
      - debate_core.application
      - packages/debate_core/tests
      - tests/cli
      - docs/runbooks
    forbidden:
      - "A key created, read or printed by a session"
      - "A route, pin or threshold changed"
      - "A provider other than Bedrock for any prod call but the two card prompts and their repair"
  context:
    - kind: TaskRef
      name: v1-e05-t25-anthropic-key-from-the-per-user-settings
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t30-promotion-gate-matches-a-hybrid-report
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided
      relation: dependsOn
  acceptanceCriteria:
    - id: ac1
      description: >-
        prod.env's Claude key is read, hidden wherever settings are shown, and refused from
        a file others can read, by tests shown failing first.
    - id: ac2
      description: >-
        A prod routing file that sends any call but the two card prompts and their repair
        off Bedrock fails a test that names the call, by a test shown failing first.
    - id: ac3
      description: >-
        The runbook gives the coach the steps for prod's workspace, limit and key, and says
        when to do them.
status:
  phase: Blocked
```

#### 4. Web cutting has its own routing file and prompt pins, so the coach's command line can move without it

* **Name:** `v1-e42-tNN-web-cutting-has-its-own-routing-file-and-pins`
* **Order:** Option A, and before the next one. It is in E42 because it changes `v1-e42-t08`'s work, and an E09 task may not depend on a v1.9 one.
* **Plan node:** effort 8h; criterion "Worker and gate checks pass": `uv run pytest packages/debate_workers/tests tests/scripts/test_compare_evals.py`

```yaml
spec:
  description: >-
    config/model_routing.prod.yaml and config/promoted.yaml serve both the coach's command line
    in prod and the cut worker. The worker refuses to start when any route in its file leaves
    Bedrock, so moving the command line's card.select to the Claude API would stop web cutting
    (ADR-0023, 4). Give the web its own routing file, config/model_routing.web.yaml for example,
    named by config/cut_worker.toml and by routing_file in both environments' tub_cut.tf, and
    its own pins for card.select (typed and untyped, after v1-e09-t34) and card.markup. Both
    begin equal to prod's, so nothing a student gets changes. The promotion gate checks two
    states, the command line's and the web's, each against its own report, and its summary shows
    both. While the two states are equal, one report serves both. Proposal first, before code:
    where the web's pins live, what ties each to its constant, and how the gate names the two
    reports. The PM rules. The worker still refuses any provider but Bedrock. The new file is
    bundled with the wheel and in the worker's image, and it is among the files bedrock_access
    validates. Correct ADR-0021 (7) 1 and 4, docs/runbooks/prompt-promotion.md and
    docs/runbooks/cut-worker.md. (Blocked, 2026-12-24, the PM's ruling on v1-e09-t35.) Blocked
    until a route of the command line is about to move: a card candidate off Bedrock has passed
    the gate's comparison.
  priority: 3
  constraints:
    packages:
      - config
      - debate_core.application
      - debate_core.integrations.models
      - packages/debate_core/tests
      - debate_workers
      - packages/debate_workers/tests
      - scripts
      - tests/scripts
      - infrastructure/envs
      - docs/adr
      - docs/runbooks
    forbidden:
      - "Code before the PM's ruling on the proposal"
      - "A change of model, prompt version or threshold"
      - "A Terraform plan or apply by a session"
      - "A web route on any provider but Bedrock"
  context:
    - kind: TaskRef
      name: v1-e09-t30-promotion-gate-matches-a-hybrid-report
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t34-a-typed-select-version-can-be-promoted
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided
      relation: dependsOn
    - kind: TaskRef
      name: v1-e42-t08-the-cut-worker-in-aws
      relation: dependsOn
  acceptanceCriteria:
    - id: ac1
      description: >-
        With a prompt route off Bedrock in prod's file and none in the web's, the worker
        starts and cuts with the web's pins, by a test shown failing first.
    - id: ac2
      description: >-
        The worker refuses the web's file when any route in it leaves Bedrock, by a test
        shown failing first.
    - id: ac3
      description: >-
        The gate fails when either state has no matching report or its report fails, and
        passes with one report while the states are equal, by tests shown failing first.
    - id: ac4
      description: >-
        The worker's model grant is read from the web's file and is the same as before, by
        the module's tests and the operator's plan in each environment.
status:
  phase: Blocked
```

#### 5. The coach's command line in prod selects cards on the candidate that passed, through the Claude API

* **Name:** `v1-e42-tNN-the-coachs-prod-card-selection-moves-provider`
* **Order:** Option A, last. It is in E42 because it depends on the task above.
* **Plan node:** effort 4h; criterion "Prod route checks pass": `uv run pytest packages/debate_core/tests/integrations/models/test_prod_routes_hold.py packages/debate_core/tests/integrations/models/test_promotion_manifest.py`

```yaml
spec:
  description: >-
    Promote the candidate that passed for the coach's command line in prod, by
    docs/runbooks/prompt-promotion.md, "Promoting a card prompt route". One pull request into
    dev gives prod's routing file the prompt route, config/promoted.yaml the same route, the
    version and the report, and the call site its constant. The web's file and pins do not
    change. Before the coach's first cut in prod, the coach creates prod's workspace, spend
    limit and key by the runbook. Policy version 1.26 is on main first. The coach then cuts one
    public article in prod, and the session report records its models, its cost and that the
    usage log counted it. AWS's budget alarm does not see this spend, so the report says which
    two limits hold it. (Blocked, 2026-12-24, the PM's ruling on v1-e09-t35.) Blocked until a
    card candidate on the Claude API passes the gate's comparison. If AWS has granted the Sonnet
    5.5 quota by then, this task is ruled on again for Bedrock.
  priority: 3
  constraints:
    packages:
      - config
      - debate_core.application
      - packages/debate_core/tests
      - tests/evals/baselines/card_spans
      - docs/runbooks
    forbidden:
      - "A live model call by a session"
      - "A key created, read or printed by a session"
      - "A change to the web's routing file or pins, or to a threshold"
      - "A promotion before the web's own routing file and pins are on main"
  context:
    - kind: TaskRef
      name: v1-e09-tNN-prods-settings-file-allows-the-claude-key
      relation: dependsOn
    - kind: TaskRef
      name: v1-e42-tNN-web-cutting-has-its-own-routing-file-and-pins
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided
      relation: dependsOn
  acceptanceCriteria:
    - id: ac1
      description: >-
        The prompt-promotion check passes on the promotion, and its summary shows the
        command line's new route and the web's unchanged one (operator).
    - id: ac2
      description: >-
        The coach's first cut in prod is recorded with its models, cost and usage log entry
        (operator).
    - id: ac3
      description: >-
        Web cutting in dev still cuts on Sonnet 4.6 on Bedrock after the change (operator).
status:
  phase: Blocked
```

#### 6. Sonnet 5.5 on Bedrock works for the cut worker and is counted by the AWS budget alarm

* **Name:** `v1-e42-tNN-sonnet-5-5-on-bedrock-is-granted-and-watched`
* **Not to be filed now.** AWS closed the requests with the quota still at 0. The text stays here in case the quota is ever
  granted. Nothing else depends on it.
* **Plan node:** effort 5h; criterion "Terraform checks pass": `bash scripts/terraform_checks.sh`

```yaml
spec:
  description: >-
    Two things are missing before a card prompt can run on Sonnet 5.5 on Bedrock. (1) The cut
    worker's role reads the routing file's class routes only
    (infrastructure/modules/tub_cut/worker_role.tf), so a prompt route on Bedrock would be
    refused on its first call. Read prompt_routes for card.select, card.markup and their repair
    as v1-e41-t35 does for the command line's grant: the inference profile and the model behind
    it through that profile only, and nothing for another provider. (2) The AWS budget alarm
    lists the model names AWS bills (infrastructure/modules/model_spend_budget), and Sonnet 5.5
    is not one. AWS shows the name only after a billed call. So the operator first makes one
    small call on Sonnet 5.5 at effort high in each of the three regions, which also shows
    whether Bedrock accepts that effort under the account's retention mode of none; reads the
    billed names from Cost Explorer a day later; and the session adds them. No route changes
    here: with today's files both grants plan the same as before. The recordings a Bedrock route
    needs are the promotion's work, since a report made on the Claude API never matches a
    Bedrock model id. (Blocked, 2026-12-24, the PM's ruling on v1-e09-t35.) Blocked until the
    operator reads a Sonnet 5.5 quota above 0; the PM judges a small one first. Cancelled if AWS
    declines again.
  priority: 3
  constraints:
    packages:
      - infrastructure/modules/tub_cut
      - infrastructure/modules/model_spend_budget
      - docs/runbooks
    forbidden:
      - "A Terraform plan or apply, or a live model call, by a session"
      - "A wildcard resource, or an action other than bedrock:InvokeModel, in the model grant"
      - "Changing a route or a pin"
      - "A billed name written without the operator's reading"
  context:
    - kind: TaskRef
      name: v1-e05-t16-bedrock-budget-alarm
      relation: dependsOn
    - kind: TaskRef
      name: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided
      relation: dependsOn
    - kind: TaskRef
      name: v1-e41-t35-bedrock-grant-reads-prompt-routes
      relation: dependsOn
    - kind: TaskRef
      name: v1-e42-t08-the-cut-worker-in-aws
      relation: dependsOn
  acceptanceCriteria:
    - id: ac1
      description: >-
        On a fixture routing file, a card prompt's Bedrock route is granted to the worker
        and one on another provider grants nothing, by module tests shown failing first.
    - id: ac2
      description: >-
        With the committed routing files the worker's policy is unchanged, by the module's
        existing tests.
    - id: ac3
      description: >-
        The operator's first calls on Sonnet 5.5 are recorded by region, with the effort and
        the retention mode.
    - id: ac4
      description: >-
        The budget alarm's lists hold the billed names the operator read, with the date, and
        the operator's apply is recorded.
status:
  phase: Blocked
```

## Policy version 1.26, ready to apply

The coach approved Draft 1 as written on 2026-12-24. **This session did not change `docs/policies`.** Nine places in
[the policy](../policies/caselist-data-use.md) change together. Each text to find occurs exactly once: I made all nine
edits in a throwaway copy, and its links still resolve.

| # | Where | Find | Make it |
|---|---|---|---|
| 1 | Header, Policy version | `1.25` | `1.26` |
| 2 | Header, Status | `version 1.25`, `approved by Charlie 2026-12-17` | `version 1.26`, `approved by Charlie 2026-12-24` |
| 3 | Header, Approved by | `and 2026-12-17 (version 1.25)` at the end | the same, then ` and 2026-12-24 (version 1.26)` |
| 4 | Model provider use | after the paragraph "A student's web cut (version 1.25)" | the new paragraph below |
| 5 | Approval, first line | `**Version 1.25 of this policy is approved.**` | `**Version 1.26 of this policy is approved.**` |
| 6 | Approval | before "The standing rule for every future version" | the history paragraph below |
| 7 | Approval table, Policy version | `1.25 (2026-12-17);` at the start | `1.26 (2026-12-24); 1.25 (2026-12-17);` |
| 8 | Approval table, Approval date | `2026-12-17 (version 1.25);` at the start | `2026-12-24 (version 1.26); 2026-12-17 (version 1.25);` |
| 9 | Approval table, Scope of approval | `of version 1.25, including` | `of version 1.26, including` |

**The new paragraph (4), as approved:**

> **The coach's own cuts (version 1.26).** A public article the coach cuts from the command line is outside this policy
> (see Scope). In dev and in prod, the card prompts may send its text to Claude through Anthropic's own service as well as
> through Amazon Bedrock. Disclosed and camp text, and a student's web cut, go to Amazon Bedrock only.

**The history paragraph (6).** This is my wording, in the style of the versions before it, so please read it:

> Version 1.26 says which model providers may receive the text of a public article the coach cuts from the command line
> (ADR-0023). Those cuts were already outside this policy. It changes nothing about disclosed or camp cards or a student's
> web cut, which go to Amazon Bedrock only. Charlie approved version 1.26 on 2026-12-24, and merging its pull request
> records the approval below.

Every other mention of version 1.25 stays: it says when web cutting was added. No retention rule changes, so the annual
purge runbook does not change.

## Proposal

*As the PM and the coach ruled on it, on 2026-12-24. Kept as written; the [rulings](#rulings-of-2026-12-24) decide where
they differ.*

### Questions

| # | For | Question | Recommendation |
|---|---|---|---|
| 1 | Coach | Which provider does the **CLI** use in prod for a card prompt on Sonnet 5.5? **A** Claude API key, **B** Claude Platform on AWS, **C** Bedrock, **D** none, stay on Sonnet 4.6 | **A,** since the quota for C reads 0. Prod stays on D until a candidate passes the gate. If the quota is granted before then, C |
| 2 | Coach | Which provider does **web cutting** use? The same four | **D,** since the quota for C reads 0. Students' sentences then stay on Bedrock, where nothing is retained, and policy 1.25 stands as written |
| 3 | PM | May the CLI and the web run different models? | **Yes, if questions 1 and 2 are ruled as recommended.** The web gets its own routing file and its own prompt pins, merged before the CLI's route moves |
| 4 | Coach | If A: which key goes in `prod.env`? | **A second key, in its own Console workspace with its own spend limit.** Its limit equals prod's CLI budget: $100 a month today, $70 after `v1-e42-t09` |
| 5 | Coach | If A: does the data-use policy change? | **Add one clarifying paragraph (version 1.26, drafted below).** The policy does not cover the coach's own article cuts, so A breaks no rule. The paragraph says so, and keeps disclosed and camp text on Bedrock |
| 6 | PM | What is done about the underline rule? | **After v1.1.0, record prod's baseline on golden set version 2, then measure card.markup 2.0.0 with prod's own card.select 1.1.0,** both on Sonnet 4.6. About $2 a recording |
| 7 | PM | Where is the decision recorded? | **A new ADR-0023,** with a pointer from ADR-0021 (7) and ADR-0005. The CLI's provider is outside ADR-0021's subject |
| 8 | PM | When are the build tasks filed? | **File them with the ruling, as `Blocked` until a candidate passes the gate.** A key in prod that no route uses is only a risk |
| 9 | Coach | Does the operator ask AWS again for the Sonnet 5.5 quota? | **Yes, once, for all three regions.** AWS declined on 2026-11-04 and asked for a new request through Service Quotas after the next billing cycle. The task that held that step (`v1-e41-t20`) is cancelled, and the repository records no later request |

### What runs today, and what Friday's promotion changes

Read from `origin/dev` `c026af0` and `origin/main` `8803d27` on 2026-12-24.

| | card.select | card.markup |
|---|---|---|
| Dev's CLI, card type known | 1.4.0 on Sonnet 5.5, effort high, Claude API | 2.0.0 on Sonnet 4.6, Bedrock |
| Dev's CLI, type not known | 1.2.0, same route | 2.0.0 on Sonnet 4.6, Bedrock |
| Prod's files, on dev and on main alike | 1.1.0 on Sonnet 4.6, Bedrock | 1.1.0 on Sonnet 4.6, Bedrock |
| The cut worker, in dev and later in prod | Prod's | Prod's |

* **The promotion moves no card route or pin.** Prod's routes and pins are already the same on main and dev.
* **What changes is that somebody can run them.** The newest stable tag, v1.0.0, has no `cut` command. v1.1.0 is the
  first stable build that can cut a card, and it cuts on Sonnet 4.6.
* **The promotion also brings to main** policy 1.25 (main has 1.24), the cut worker's settings and Terraform, golden set
  version 2, and `v1-e09-t30`'s gate. Web cutting itself is not in prod: nobody has access to it, and its pages
  (`v1-e42-t04`) are not built.
* **The coach is not waiting on this decision to cut on Sonnet 5.5.** The dev build does it today.

### The four options

| | A: Claude API | B: Claude Platform on AWS | C: Bedrock | D: stay on Sonnet 4.6 |
|---|---|---|---|---|
| **CLI would run on** | Sonnet 5.5 for select, 4.6 for markup | The same | The same | 4.6 for both, as now |
| **Web would run on** | The same, if its policy, key and code change too | The same, if its policy, grant and code change too | The same | 4.6 for both, as now |
| **What blocks it** | `prod.env` refuses the key by name | The AWS Marketplace subscription, refused on 2026-12-11 | The account's quota: 0 in all three regions on 2026-12-24 | Nothing |
| **Who handles the text** | Anthropic | Anthropic, "the data processor for inference inputs and outputs" | AWS | AWS |
| **Kept by the provider** | Up to 30 days by default; none by arrangement with Anthropic's sales team | The same policy as the Claude API | Nothing: the account's mode is `none` | Nothing |
| **Policy change, CLI** | None needed; a clarifying paragraph advised | The same | None | None |
| **Policy change, web** | Yes, and the coach's approval | Yes, and the coach's approval | None | None |
| **Cost a card** | about $0.06 | about $0.06, if the Marketplace charges the listed price | about $0.06, not yet measured | $0.068 |
| **New recordings because of the provider** | None | None | Every candidate report, about $1.75 each | None |

**Where the key lives, and who can read it:**

| | CLI, on the coach's Mac | Web, in the worker |
|---|---|---|
| A | `~/.debate-research/prod.env`, readable only by the coach's own account (mode 600, checked before it is read). The code must first allow it there | A new encrypted parameter under `/debate-<env>-tub-cut/`, stored by the coach. The worker's role and account administrators can read it |
| B | No stored key: calls are signed with the coach's AWS sign-in. It needs a workspace id, which `prod.env` does not accept today | No stored key: the worker's own role signs. The workspace id needs a parameter |
| C, D | No stored key: the coach's AWS sign-in (`debate-prod-bedrock`) | No stored key: the worker's own role |

**Which spending caps see it:**

| Cap | A | B | C | D |
|---|---|---|---|---|
| The CLI's own budget, $10 a day and $100 a month, which refuses a call | Yes | Yes | Yes | Yes |
| The web's $0.75 a job, and the student and team caps | Yes | Yes | Yes | Yes |
| The AWS Budgets alarm, $200 a month, which only warns | **No** | **No**, until its filter is extended (`v1-e05-t24`) | **No**, until Sonnet 5.5 is added to its list | Yes |
| A Claude Console spend limit | Yes | Not established | No | No |

`v1-e42-t09` lowers prod's CLI budget to $7 a day and $70 a month, to make room for the web's $3 and $30.

**Cost a card, in detail.** From `config/model_pricing.yaml` and the committed reports:

| Setup | Mean a card | From |
|---|---|---|
| Prod today: 1.1.0 and 1.1.0 on Sonnet 4.6 | $0.068 | 30 cards |
| card.select 1.2.0 on Sonnet 5.5 at high, card.markup 1.1.0 | $0.056 | 150 cuts, five recordings |
| card.select 1.4.0 on Sonnet 5.5 at high, card.markup 2.0.0 | $0.058 | 90 cuts, three recordings |

The first two rows were scored on version 1 of the golden set and the third on version 2, so small differences mean
nothing. The pricing file gives Sonnet 5.5 the same price on Bedrock and on the Claude API: $2 and $10 a million tokens.
For the web, the cheaper input price also means longer articles fit under $0.75: about 293 KB at the first call, against
168 KB on Sonnet 4.6.

### What each option needs

**A, the Claude API key in prod**

* **CLI:** allow the key in `prod.env`; give prod's `card.select` its own route; record the route and version in
  `config/promoted.yaml`. A test should hold every other prod call to Bedrock, landscape classification above all,
  because once the key is there any route could use it.
* **Web:** a new policy version, the key in AWS, and changes to the worker, which refuses to start on any provider but
  Bedrock. I advise against it: it gives up "nothing is retained" for students' sentences, to gain a model that has not
  yet passed the gate.

**B, Claude Platform on AWS**

* **It does not avoid the policy question.** Anthropic operates it and processes the text, so the web needs the same
  policy change as A.
* **Its advantages:** no stored key, charges on the AWS bill, and existing Claude API reports match, because the model id
  is the same and the gate does not compare providers.
* **Its costs:** a working subscription, a grant in prod (`v1-e05-t24` covers dev only), the alarm's filter and a home for
  the workspace id. If the web ever has to leave Bedrock, B is a better way than A.

**C, Bedrock**

* **It is the simplest result,** because the CLI and the web stay together under today's policy.
* **It needs the most setup before recording:**
  * AWS must grant the quota;
  * the grant must read prompt routes (`v1-e41-t35`);
  * the **cut worker's own role has the same gap**, and no task covers it (`worker_role.tf` reads class routes only);
  * the budget alarm must list Sonnet 5.5;
  * a first call must show that Bedrock accepts Sonnet 5.5 at effort high, and under retention mode `none`.
* **Then every candidate is recorded again.** Bedrock's model ids start with `anthropic.`, so no Claude API report
  matches. Three samples of 30 cards cost about $5.25.
* **A small quota may not be enough.** Three web cuts at once could each send about 42,000 input tokens (168 KB at an
  assumed 4 bytes a token). If the quota is above 0 but low, the PM should judge it before choosing C.

**D, stay on Sonnet 4.6**

* **Prod keeps cutting as it does today.** Nothing is built, and nothing is given up yet, since no candidate can pass.
* **It still allows better prompts.** Any version measured on Sonnet 4.6 can be promoted to the CLI and the web together.

### If the CLI and the web run different models

* **Today one file decides both.** `config/model_routing.prod.yaml` is named by prod's profile, by
  `config/cut_worker.toml` and by both environments' `tub_cut.tf`.
* **If only the CLI's route moves to the Claude API, web cutting stops completely.** The worker refuses to start when any
  route in its file is not Bedrock's.
* **So the web's own file has to come first:** for example `config/model_routing.web.yaml`, named by `cut_worker.toml` and
  `tub_cut.tf`.
* **The web needs its own prompt pins too.** Both use the one card.select version in `config/promoted.yaml`. If the CLI's
  promotion moved that version, the web would run it on Sonnet 4.6, a pair nobody has passed through the gate. The gate
  would have to check two states, with a report for each.
* **This is the main cost of choosing A,** and why C is better if the quota allows it.

### What stays in the way, whatever is chosen

1. **The held-out underline rule.** A candidate may lose at most 0.02 of held-out underline recall against main's
   baseline. On golden set version 1, all 12 reports on the full set that gave a card prompt its own route lost between
   0.040 and 0.163.
2. **There is no baseline to compare with now.** The golden set is at version 2, and prod's baseline is on version 1. The
   gate refuses every card change until a new baseline is recorded (about $2.04), promoted by itself, and given new event
   floors by the PM.
3. **card.markup 2.0.0 may get past the rule, but this is not shown.**
   * Its three version 2 recordings have held-out underline recall of 0.539, 0.552 and 0.538. The 1.1.0 recordings beside
     them have 0.366, 0.351 and 0.348.
   * Prod's figure on version 2 is unknown. It was 0.424 on version 1. The two cards that could be rescored raise it to
     about 0.462, and three more changed cards need recording.
   * Those recordings use card.select 1.4.0, which needs a card type. Prod cannot promote a typed version until
     `v1-e09-t34`. One of the three also refused a card, and the gate allows no more refusals than the baseline has.
   * It also underlines more than the coach's golden cards do: 0.55 of a cut on average, against 0.35. No gate rule
     checks that.
4. **No newer markup prompt is coming.** `v1-e09-t26` finished on 2026-12-24 with no candidate passing on dev, so dev stays
   on 2.0.0 with Sonnet 4.6. Its report is not on dev yet; I read it on its branch.

**So the useful next step is question 6.** card.select 1.1.0 with card.markup 2.0.0, both on Sonnet 4.6, has never been
measured. If it passes, the CLI and the web both get it with no new provider, key or policy.

### Policy: what it says now

[Data-use policy](../policies/caselist-data-use.md) 1.25, "Model provider use":

* **Condition 1:** text goes "Only through the ModelRouter (E05, ADR-0005), to the provider configured for the environment
  (AWS Bedrock). No other provider". It governs disclosed and camp card text.
* **Condition 3:** "Bounded excerpts, never whole documents." It also governs disclosed and camp text.
* **Version 1.25, web cuts:** the sentence, the topic and the article's text "may be sent to Amazon Bedrock", condition 3
  does not apply, and "No other model provider is used for a web cut without a later version of this policy."
* **Scope:** articles are outside the policy, "except an article fetched for a student's web cut". So the coach's own CLI
  cuts are outside it.

**Draft 1, for option A or B on the CLI (question 5).** A new paragraph after the web-cut paragraph; conditions 1 and 3 do
not change:

> **The coach's own cuts (version 1.26).** A public article the coach cuts from the command line is outside this policy
> (see Scope). In dev and in prod, the card prompts may send its text to Claude through Anthropic's own service as well as
> through Amazon Bedrock. Disclosed and camp text, and a student's web cut, go to Amazon Bedrock only.

**Draft 2, only if the coach chooses A or B for the web (not recommended).** It replaces the web-cut paragraph's first and
fourth sentences:

> The student's sentence, the topic and the text of the fetched article may be sent to Amazon Bedrock or to Anthropic
> [through its own API / through Claude Platform on AWS], through the ModelRouter, under conditions 1 and 5 above, with
> Anthropic allowed as a provider for a web cut alone. Condition 2 is met on Bedrock. Anthropic deletes inputs and outputs
> within 30 days by default, keeps those flagged for breaking its usage policy for up to 2 years, and does not train on
> them by default. [Or, if arranged: Anthropic has confirmed zero data retention for the team's organization, on <date>.]
> No other model provider is used for a web cut without a later version of this policy.

Draft 2 would also change the E42 gate's first item to the new version. The coach would tell the school about the second
provider at the same time as about the AI tool (open question 6).

**Anthropic's terms, read on 2026-12-24** through a fetch tool. Read the live pages again before any policy text relies on
them.

* [Storage](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data): API inputs and
  outputs are deleted "within 30 days of receipt or generation". Flagged ones are kept "for up to 2 years".
* [Training](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training): "By default, we will not
  use your inputs or outputs from our commercial products" to train.
* [API retention](https://platform.claude.com/docs/en/build-with-claude/zero-data-retention): conversation content "is not
  retained by default". **This disagrees with the 30 days above,** and neither page explains it, so this proposal assumes
  30 days. Zero retention is arranged through Anthropic's sales team.
* [Claude Platform on AWS](https://platform.claude.com/docs/en/build-with-claude/claude-platform-on-aws): "follows the same
  data retention policy as the first-party Claude API".

### Build tasks each ruling needs

Outlines only. The full text is in [Tasks for the PM to file](#tasks-for-the-pm-to-file).

| Ruling | Tasks |
|---|---|
| A for the CLI, D for the web | 1. The web's own routing file, pins and gate check. 2. The Claude key allowed in `prod.env`, and a test that only card prompts may leave Bedrock. 3. The promotion of the passing candidate |
| C for both, if the quota is granted | 1. The operator's first call on Sonnet 5.5. 2. `v1-e41-t35`, then the same for the cut worker's role. 3. Sonnet 5.5 in the budget alarm's list. 4. Candidates recorded on Bedrock. 5. The promotion |
| B, for either | `v1-e05-t24`, then its prod half, and a home for the workspace id. For the web, also the worker's change and policy draft 2 |
| Question 6 | 1. Prod's baseline on version 2, promoted by itself, with the PM's floors. 2. card.select 1.1.0 with card.markup 2.0.0 on Sonnet 4.6, measured and, if it passes, promoted |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prods-provider-for-a-card-prompt-route-decided` | Done | Proposed, ruled on 2026-12-24 and recorded in ADR-0023 |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal sets out the four options for the CLI and web cutting, with key, policy, cost, caps and re-recording, and a numbered question and recommendation for each choice | PASS | [Proposal](#proposal) |
| ac2: the coach's decision is recorded, with its date, before the ADR is written | PASS | [Rulings](#rulings-of-2026-12-24), as the PM relayed them, committed on their own; the ADR is in a later commit |
| ac3: the ADR and the runbook state the decision, any approved policy text is ready to apply, and the build tasks are written out | PASS | [ADR-0023](../adr/0023-which-provider-runs-the-card-prompts-in-prod.md); the [runbook](../runbooks/prompt-promotion.md#promoting-a-card-prompt-route); the [policy text](#policy-version-126-ready-to-apply); the [six tasks](#tasks-for-the-pm-to-file) |
| Node: `uv run scripts/check_links.py` | PASS | `OK: 4710 relative links and anchors in 848 Markdown files` |

### Checks

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, after the sync with dev at `6d17537` on 2026-12-25 | `3210 passed in 154.47s (0:02:34)`, exit 0: 100 of 900 test files. 2 of them hold slow tests, all of which the selection leaves out, so none ran. Left to the pull request's CI: 6 files, 111 tests in `tests/smoke` and the CLI's `bucket_mode`. Only this table and the report's evidence lines were edited after it |
| `uv sync --all-packages`, before the checks | The packages moved from 1.1.0 to 1.2.0; `uv.lock` unchanged |
| `scripts/validate_specs.py` | `OK: 792 files, 42 epics, 727 tasks, 23 releases` |
| `scripts/check_command_blocks.py --base origin/dev` | OK |
| `scripts/docs_index.py --check-descriptions` | OK |
| `ruff format --check .`, `ruff check .` | OK, both |
| pyright, `lint-imports` | Not run: no Python file changed |

## Files changed

* `docs/adr/0023-which-provider-runs-the-card-prompts-in-prod.md`, new, and its row in `docs/adr/README.md`.
* `docs/adr/0021-…` (7), a new point 5, and `docs/adr/0005-…`, a dated note. Neither decision was rewritten.
* `docs/runbooks/prompt-promotion.md`: the provider, what each one still needs, the order of the next promotions, the
  underlining density and when the baseline is recorded.
* `docs/runbooks/claude-api-provider.md`: one sentence about prod's key.
* `docs/runbooks/bedrock-access.md`: the Sonnet 5.5 quota's requests, and a wrong sentence about what AWS refuses.
* This report, and the phase in the task's spec.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None. Two of the spec's facts are fuller than it states, and one of the proposal's was wrong:

* **The quota of 0 was an old reading.** The routing file's is from 2026-10-27, and the last one on record was from
  2026-12-03 (`v1-e09-t03`). The operator read it again on 2026-12-24, and it is still 0.
* **"Never matches a Bedrock route" is right, but it does not hold for option B.** A Claude API report does match a Claude
  Platform on AWS route.
* **Question 9 said the repository records no request after 2026-11-04.** That was true of the repository, but AWS holds one
  from 2026-12-03 ([Operator follow-ups](#operator-follow-ups)).

## Decisions and assumptions

* **The proposal is in this report** because the repository has no proposals folder. `v1-e42-t01` did the same.
* **Costs are computed from the committed reports' recorded costs.** The cost on Bedrock (C) assumes the same token counts
  as on the Claude API. B's assumes the Marketplace charges the listed price.
* **The 0.462 estimate** is prod's version 1 held-out underline recall (0.424) plus the changes
  [golden-set-versions.md](../data/golden-set-versions.md) records for `ld-007` (+0.312) and `pf-001` (+0.063), over 10
  cards.
* **The quota blocks were tested against a stand-in for the AWS command,** never against AWS: every stop condition, and
  the paste into an interactive zsh. That test caught a variable name zsh reserves.
* **No key was read, no model was called and no AWS call was made.** Anthropic's public pages were read.

## Operator follow-ups

**None is open. AWS did not grant the quota.** The operator asked once, by the coach's ruling 9, on 2026-12-24, and read the
answer on 2026-12-25: all three requests are closed and the quota is still 0. **Do not run block 2 again:** its stop
conditions let a closed request through, and the ruling was to ask once.

| Region | Quota | AWS default | Earlier requests | Filed on 2026-12-24 |
|---|---|---|---|---|
| us-east-1 | 0 | 6,000,000 | One, 2026-12-03, for 6,000,000: `CASE_CLOSED` | 6,001,000: `CASE_CLOSED` |
| us-east-2 | 0 | 6,000,000 | None | 6,001,000: `CASE_CLOSED` |
| us-west-2 | 0 | 6,000,000 | None | 6,001,000: `CASE_CLOSED` |

* **AWS had already been asked in us-east-1, on 2026-12-03.** That case is closed and the quota is still 0. The repository
  did not record it, so question 9 was ruled on without it. The case may say why; the operator can read it in the Support
  Center console.
* **AWS does take a request at its default.** The one of 2026-12-03 asked for exactly 6,000,000, so the extra 1,000 was not
  needed. The runbook said otherwise and is corrected.
* **Why AWS closed them is not known here.** The commands return a status, not a reason. The cases in the Support Center
  console may give one.

**To read the quota again, if AWS ever writes about it.** This only reads. Sign in first with `aws sso login --sso-session debate`.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere

```bash
for region in us-east-1 us-east-2 us-west-2; do echo "== ${region}"; aws service-quotas get-service-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code L-94A31E46 --query 'Quota.Value' --output text; aws service-quotas list-requested-service-quota-change-history-by-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code L-94A31E46 --query 'RequestedQuotas[].[Status, DesiredValue, Created]' --output text; done
```

Success looks like three regions, each with a quota and its requests. A quota above 0 opens task 6 and brings the choice of
Bedrock back to the PM. `DENIED`, or `CASE_CLOSED` with a quota still at 0, means AWS did not grant it. That was the reading
of 2026-12-25.

**1. The check, done on 2026-12-24. It only reads.**

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere

```bash
for region in us-east-1 us-east-2 us-west-2; do
  echo "== ${region}"
  code="$(aws service-quotas list-service-quotas --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --query "Quotas[?QuotaName=='Cross-region model inference tokens per minute for Anthropic Claude Sonnet 5.5'].QuotaCode" --output text | grep -oE 'L-[0-9A-Z]+' | head -1)"
  echo "code: ${code:-NOT FOUND}"
  if [ -n "${code}" ]; then
    echo "quota now, can be raised: $(aws service-quotas get-service-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'Quota.[Value, Adjustable]' --output text)"
    echo "AWS default: $(aws service-quotas get-aws-default-service-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'Quota.Value' --output text)"
    echo "requests on record: $(aws service-quotas list-requested-service-quota-change-history-by-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'length(RequestedQuotas)' --output text)"
    aws service-quotas list-requested-service-quota-change-history-by-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'RequestedQuotas[].[Status, DesiredValue, Created]' --output text
  fi
done
```

Success looks like three regions, each with a code that starts with `L-`, a quota of `0.0` that says `True` (it can be
raised), an AWS default above 0, and any earlier requests with their dates. **Do not go on to the request if** a region
shows `NOT FOUND`, `False`, a quota above 0, no default, or a request that is `PENDING` or `CASE_OPENED`. `False` means the
quota can be raised only through a Support Center case.

**2. The request, done on 2026-12-24. It files one request in each region, so it is not run again.**

It asked for the default plus 1,000 tokens a minute, because the runbook said AWS refuses a request at or below its
default. The project needs far less. The request holds the region, the quota's code and the
number, and nothing about a person, the team or the school. The block stops by itself in a region that already has an open
request or a quota above 0.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere

```bash
for region in us-east-1 us-east-2 us-west-2; do
  echo "== ${region}"
  code="$(aws service-quotas list-service-quotas --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --query "Quotas[?QuotaName=='Cross-region model inference tokens per minute for Anthropic Claude Sonnet 5.5'].QuotaCode" --output text | grep -oE 'L-[0-9A-Z]+' | head -1)"
  now="$(aws service-quotas get-service-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'Quota.Value' --output text)"
  default="$(aws service-quotas get-aws-default-service-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'Quota.Value' --output text)"
  default="${default%.0}"
  asked="$(aws service-quotas list-requested-service-quota-change-history-by-quota --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --query 'RequestedQuotas[].Status' --output text)" || asked="UNREADABLE"
  if [ "${now}" != "0.0" ]; then
    echo "STOP: the quota reads '${now}', not 0.0; nothing requested"
  elif ! echo "${default}" | grep -qE '^[1-9][0-9]*$'; then
    echo "STOP: AWS's default reads '${default}'; nothing requested"
  elif echo "${asked}" | grep -qE 'PENDING|CASE_OPENED|UNREADABLE'; then
    echo "STOP: a request is already open, or the history could not be read; nothing requested"
  else
    aws service-quotas request-service-quota-increase --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --quota-code "${code}" --desired-value "$((default + 1000))" --query 'RequestedQuota.[Status, DesiredValue]' --output text
  fi
done
```

Success looks like three regions, each followed by `PENDING` or `CASE_OPENED` and the number asked for. A line that starts
with `STOP` means nothing was requested there. If AWS opens a case and asks what the quota is for, this is enough: "An
internal tool selects and underlines passages in public news articles. Its own budget holds it to about $10 of model use
a day. The quota of 0 prevents any use, and a small quota is enough."

**Blocks 3 and 4 were run by the operator on 2026-12-24.** They only read.

**3. The Bedrock quota for Claude Sonnet. Done: Sonnet 5.5 is 0 in all three regions, so C is ruled out for now.**

Cross-region tokens a minute, the same in us-east-1, us-east-2 and us-west-2:

| Model | Quota |
|---|---|
| Claude Sonnet 5, 5.5 and 5.6 | 0 |
| Claude Sonnet 4.6 | 6,000,000 |
| Claude Sonnet 4.5 V1 | 5,000,000 |
| Claude Sonnet 4.5 V1, 1M context | 1,000,000 |

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere

```bash
for region in us-east-1 us-east-2 us-west-2; do echo "== ${region}"; aws service-quotas list-service-quotas --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --query "Quotas[?contains(QuotaName, 'Cross-region model inference tokens per minute for Anthropic Claude Sonnet')].[QuotaName, Value]" --output text; done
```

Success looks like three region headings, each followed by a line for `Claude Sonnet 5.5` and one for `Claude Sonnet 4.6`,
each ending in a number. The Sonnet 5.5 numbers are the answer: `0.0` in any region rules out C for now. No Sonnet 5.5 line
means the reading failed, not that the quota is 0.

**4. The Marketplace support case. Not read: the command answered `SubscriptionRequiredException`,** so the account's
support plan does not allow it. The case's status can be read in the Support Center console, and is needed only if B is
wanted.

## Follow-up work

* **Tasks 1 to 5 above.** The two gaps the proposal named are both in task 6, and matter only if Sonnet 5.5 ever runs on
  Bedrock.
* **`v1-e09-t34` also plans to change ADR-0021 (7) and `prompt-promotion.md`.** My edits there are small and in places of
  their own, so whichever merges second should have little to resolve.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:** Accepted as complete. The report, ADR-0023, the runbooks and the task write-ups were read on the branch, and no test was run for this review.

* **ac1 to ac3 pass, and the Goal is Succeeded.** Every ruling of 2026-12-24 is recorded as given: the command line stays on Sonnet 4.6 on Bedrock until a candidate passes the gate and may then use the Claude API with its own key, and web cutting stays on Bedrock.
* **AWS closed the three Sonnet 5.5 quota requests with the quota still 0,** and nothing here waits on them. Task 6 is not filed.
* **The PM's four corrections are in:** the support case number is out of this report, no limit refuses a card, task 2's packages include the command line's and the worker's tests, and ADR-0023 says the test on prod's other calls is still to be added.
* **Only documents and this task's spec changed.** No code, setting, route, key or policy did.
* **PM note, the policy's date:** the coach approved policy version 1.26 on 2026-12-25. Its own pull request uses that date, where this report says 2026-12-24.
* **PM note, the tasks:** 1 to 5 are filed as `v1-e09-t48`, `v1-e09-t49`, `v1-e09-t50`, `v1-e42-t12` and `v1-e42-t13`. By the PM's ruling of 2026-12-25, `v1-e09-t49` may record once `v1-e09-t48`'s report is on dev, not only once it is on main.
* **`v1-e09-t43` merged into dev on 2026-12-25,** after this was written, so task 1 no longer waits for it.
* **Not checked:** the test results are the report's, and the quota readings are the operator's.
* **Merge order:** free to merge now, with no file shared with `v1-e09-t43`. The branch is one merge behind dev, so commit this review, sync, run the affected set once more as the spec asks, then the pull request. Its `ci` must be green. `v1-e09-t34` merges later and resolves one conflict in `prompt-promotion.md`.
