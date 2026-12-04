# Session report: v1-e09-t04-prompt-promotion-gate

| | |
|---|---|
| Task | `v1-e09-t04-prompt-promotion-gate` — Prompt/model promotion gate |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t04-prompt-promotion-gate.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t04-prompt-promotion-gate.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t04-prompt-promotion-gate` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

Proposal written (below); stopped for the PM's ruling before any code, as the spec asks.

## Questions for the PM

### The proposal of 2026-12-03

Every figure below was computed in this session from the two committed reports in
`tests/evals/baselines/card_spans/` and the files named. Nothing was run against a model.

#### Facts the proposal rests on

1. **Production call sites pin prompt versions as constants**: `CARD_SELECT_VERSION` and
   `CARD_MARKUP_VERSION` "1.0.0" (`application/card_selection.py`), `REPAIR_PROMPT_VERSION`,
   `EXPAND_PROMPT_VERSION`, `CLASSIFY_BLOCK_VERSION`, `CLASSIFY_POSITION_VERSION` "1.3.1". No
   production code asks the registry for `latest`. Only the harness does: `run_card_span_eval._prompts`
   labels every report with `registry.get(prompt_id)`, the highest *released* version.
2. **main has no promoted state to compare with.** `origin/main` (`3f82761`, 2026-11-02) is 176
   commits behind dev. It has no `config/promoted.yaml` and no card span reports, and it routes
   `complex_reasoning` to `anthropic.claude-sonnet-5-5` at 8192 tokens (v1-e05-t01's placeholder).
   So the first promotion that carries this task also carries v1-e05-t20's and v1-e09-t08's routing
   changes, and main has no baseline for it.
3. **dev is the default branch**, so `workflow_dispatch` works on any branch once this task merges
   into dev, before any promotion.
4. **The report records `card.select` and `card.markup` but not `model.repair`.** The repair prompt
   runs on every repaired card call: 10 repairs in Sonnet's 70 calls.
5. **ci.yml's `python` filter already includes `config/**`**, so a unit test that checks
   `promoted.yaml` runs on ordinary pull requests into dev.

#### 1. `config/promoted.yaml` and how "promoted" resolves

```yaml
format: 1
task_classes:
  complex_reasoning:
    model_id: anthropic.claude-sonnet-4-6
    max_tokens: 16384
    prompts:
      card.select: 1.0.0
      card.markup: 1.0.0
      model.repair: 1.0.0
    golden_evaluation:
      harness: card_spans
      prompts: [card.select, card.markup]
      report: tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json
  high_volume:
    model_id: anthropic.claude-haiku-4-5-20251001-v1:0
    max_tokens: 2048
    prompts:
      landscape.classify_block: 1.0.0
      landscape.classify_position: 1.3.1
      search.expand: 1.0.0
  deep_audit:
    model_id: anthropic.claude-sonnet-4-6
    max_tokens: 16384
    prompts: {}
  embeddings:
    model_id: amazon.titan-embed-text-v2:0
    prompts: {}
  rerank:
    model_id: cohere.rerank-v3-5:0
    prompts: {}
```

* **Every class in `model_routing.prod.yaml` appears.** Its `model_id` and `max_tokens` must equal
  prod's, which a unit test checks. Each prompt sits under the class its lock entry declares. Every
  pinned version must be released and in the lock.
* **`golden_evaluation.report` is the replay report that measures this promoted state**: today the
  Sonnet 4.6 report. At a promotion, the head's file names the candidate and main's file names the
  baseline. So a promotion can never compare a report with itself, and after the merge the candidate
  is the next baseline.
* **Resolution. Option A (recommended).**
  * A `PromotionManifest` in `debate_core.integrations.models` reads and validates the file.
  * `PromptRegistry` takes it, and `registry.get(prompt_id, PROMOTED)` returns the pinned version.
    `LATEST` keeps meaning the highest released version: the harness relies on that, and the
    harness belongs to v1-e09-t09.
  * A unit test in `packages/debate_core/tests` pins each call site's constant to the manifest's
    version. So a newer locked version (v1-e09-t09's) is sent by nothing until one pull request
    changes `promoted.yaml` and the constant together, and the promotion that carries it is gated.
* **Option B.** Call sites resolve `PROMOTED` at runtime. That touches `debate_core.application`
  and `debate_cli`'s container, which are outside this task's packages, and the installed build
  would need to ship `config/promoted.yaml`. It would be a follow-up task.

#### 2. Finding the candidate, the match rule, and classes with no golden evaluation

* **The candidate** is the report that the head's `promoted.yaml` names. It matches when all of
  these hold:
  * `format` is `card-span-eval-report/1`, `run.mode` is `replay`, and `run.split` is `all`;
  * `run.split_digest` equals the SHA-256 of the head's `tests/evals/card_spans/split.json` and
    equals the baseline's digest;
  * `prompts` is exactly `card.select` and `card.markup` at the head's pinned versions, with
    `body_sha256` equal to the head's `prompts.lock.json`;
  * `route.model_id`, `route.max_tokens` and `route.temperature` equal the head's
    `model_routing.prod.yaml` `complex_reasoning`. The inference profile, region, timeout and
    `run.route_name` are ignored, so `deep_audit`'s recording matches;
  * `answered_by` is exactly `[route.model_id]`.
* **A missing or unmatched report fails the job (ac4).** The failure names each field that differs
  and any other committed report that would match. It also names the harness commands: record with
  `uv run scripts/run_card_span_eval.py --split all --model-mode record --max-cost <cap>`, then
  replay with `uv run scripts/run_card_span_eval.py --split all`, and commit the replay's report.
* **The baseline** is the report that main's `promoted.yaml` names. The job reads it with
  `git show` from main's tip as fetched, as promotion-guard's back-merge job fetches it.
* **No change.** When the card class's pins, its route fields and its named report all equal main's,
  the job says so and compares nothing.
* **The first promotion (fact 2).** The candidate must still match. The absolute rules gate it:
  `unsupported_text_rate` 0, event floors, and refusals if ruled in. The non-regression rule is
  skipped, and the summary says "main has no promoted state; this promotion sets the baseline".
* **Classes with no golden evaluation** are `high_volume`, `deep_audit`, `embeddings`, `rerank`, and
  `model.repair` inside `complex_reasoning`. When one's pin or prod model changes, the job passes and
  the summary lists it, base → head, as "gated by name only: no golden evaluation".
* **A field to propose, not add:** the report's `prompts` should include `model.repair`. Until it
  does, a `model.repair` change is gated by name.
* **A risk for v1-e09-t09.** The harness labels its report with `LATEST` (fact 1). Once t09 releases
  `card.select` 1.1.0, the header says 1.1.0 whatever `CardSelector` actually cut with, unless t09
  passes the versions through. The match rule trusts that header.

#### 3. The thresholds, `config/eval_thresholds.yaml`

```yaml
format: 1
card_spans:
  unsupported_text_rate: 0
  refused_may_not_rise: true
  non_regression:
    split: held-out
    aggregate: macro
    max_drop:
      selection_f1: 0.02
      underline_recall: 0.02
  event_floors:
    split: all
    aggregate: macro
    floors:
      Policy: {selection_f1: 0.32, underline_recall: 0.31}
      LD: {selection_f1: 0.29, underline_recall: 0.18}
      PF: {selection_f1: 0.28, underline_recall: 0.25}
```

* **Held-out gates the 2-point rule.** t09 tunes on dev and keeps a round only if dev F1 rises. A
  gate on `all` would therefore let dev gains hide held-out losses. For example, dev +5 points and
  held-out −6 gives `all` +1.3, which passes. The gate is on the baseline's held-out macro: selection
  F1 0.3213 and underline recall 0.2858, so the candidate needs at least 0.3013 and 0.2658.
* **Macro, not pooled.** Macro is t03's ruled headline. Pooling would also let one card decide the
  gate: on held-out, `pf-021` holds 23,555 of the coach's 55,789 selected characters (42%).
* **The 2 points are finer than one card, and run-to-run noise is unmeasured.**
  * One held-out card is a tenth of the macro. A 2-point drop is one card losing 0.20 F1 with the
    others unchanged.
  * Sonnet's held-out per-card F1 values are 0, 0.09, 0.09, 0.18, 0.24, 0.30, 0.33, 0.40, 0.79 and
    0.80.
  * No repeat recording exists, so how far the same configuration moves between two recordings is
    unknown.
  * For scale: Haiku's and Sonnet's per-card held-out F1 differ with a standard deviation of 0.27,
    so the standard error of a 10-card macro difference is 0.086 (8.6 points). On dev it is 0.062.
  * A candidate that is really equal may fail.
  * **Recommended:** keep the spec's 2 points. Allow one held-out recording per candidate, never
    recorded again until it passes.
  * **Optional:** the operator records the promoted state's held-out split again into a fresh
    cassettes root, about $0.75 at t03's held-out cost of $0.7531, to measure the noise. If it moves
    more than 2 points, the tolerance comes back to the PM.
* **Event floors, on `all` by event (macro), as fixed numbers.**
  * Each floor is the Sonnet baseline minus 5 points, rounded down. The baseline is selection F1
    Policy 0.371, LD 0.348, PF 0.337, and underline recall 0.361, 0.232, 0.300.
  * They use `all` because held-out's events hold 2, 3 and 5 cards, against 7, 9 and 14 on `all`.
    One Policy card is a seventh of its mean.
  * Haiku 4.5 is below every floor (F1 0.21 for each event, underline recall 0.13).
  * The floors stay fixed when the baseline moves. The 2-point rule follows the baseline.
* **`unsupported_text_rate` is 0** on every split, and no card may be unsupported (`unsupported.cards`
  0).
* **Refusals (proposed; not in the spec's list).** Refused cards on `all` may not rise (the baseline
  has 0). This is t09's keep rule: a refused card is a card the student does not get.
* **Thresholds come from main. Option A (recommended).** A change to the thresholds takes effect
  from the next promotion. When the head's thresholds differ from main's, the summary shows both. So
  a pull request that changes thresholds and prompts together cannot loosen its own gate. **Option
  B:** A, and the job also fails when one diff changes both, unless the pull request carries a
  `coach-approved` label.
* **Shown, not gated:** precision, read-text completeness (pooled), need alignment, cost, dev and
  `all`.

#### 4. The workflow, its triggers, and the required check

* **The file and job.** `.github/workflows/prompt-promotion.yml` has one job, `prompt-promotion`,
  which is the required check's name.
  * Triggers: `pull_request` with `branches: [main]` (opened, synchronize, reopened), and
    `workflow_dispatch`.
  * It has no `paths:` filter, because a required check that never reports blocks the merge. So the
    job always runs and decides inside.
  * It is never in `ci.yml`, and it never runs on a pull request into dev.
* **What it can reach.**
  * Permissions are `contents: read`, with `persist-credentials: false`. No secret, no AWS and no
    `uv sync`.
  * It runs `scripts/compare_evals.py` through `setup-uv` and `uv run`, with PyYAML as inline
    metadata.
  * It reads only committed JSON and YAML: the checkout's, and main's through `git show` after
    fetching main as it is now.
* **The trivial pass.** When `git diff origin/main...HEAD` touches none of `prompts/`,
  `config/model_routing.*.yaml`, `config/promoted.yaml`, `config/eval_thresholds.yaml` or
  `tests/evals/baselines/card_spans/`, the job passes with "no prompt or model change".
* **The summary table.** For each metric, it shows baseline, candidate, delta, rule and pass/fail,
  for `all`, dev and held-out, overall and by event. The gated rows are marked.
* **The required check is the operator's.** In the GitHub UI, the operator adds `prompt-promotion`
  to protect-main's required checks, then runs `gh api repos/{owner}/{repo}/rules/branches/main`.
  This task updates the GitHub settings list in `branching-and-environments.md`.
* **Demonstrations, run by the operator after the merge into dev.**
  * **Fail on regression.** The session prepares a local demo branch. On it, prod's
    `complex_reasoning` goes to Haiku 4.5 at 8192 tokens, and `promoted.yaml` names the committed
    Haiku report. This is a real regressing candidate, with no invented data: it fails all three
    floors, and the 2-point rule as well once main has a baseline.
  * **Fail on a missing report (ac4).** On a second branch, the route changes and no report matches.
    The job fails and names the harness command.
  * **Pass.** A dispatch on dev takes the first-promotion path: Sonnet's report passes. The next
    promotion pull request then runs the job for real.
  * The operator pushes the demo branches, dispatches, records the links, and deletes the remote
    branches afterwards.
* **A known gap, for a follow-up.** `back-merge.yml` re-runs only `promotion-guard.yml` when main
  moves. Main's baseline changes only when a promotion or hotfix changes `promoted.yaml`, so a stale
  run is possible only after such a hotfix.

The Goal stays `InProgress` for the required-check change and the demonstration runs
(`scripts/task pr --partial`).

**Reply with:**
* 1: A or B.
* 2: the match rule as written, or the changes wanted.
* 3:
  * held-out, macro, 2 points: yes or no;
  * floors at baseline −5 on `all`: yes, or other numbers;
  * the refusal rule: add or skip;
  * thresholds from main: A or B;
  * the noise recording: authorize about $0.75, or skip.
* 4:
  * the workflow as written: yes, or the changes wanted;
  * the session prepares the two local demo branches: yes or no.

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

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
