# Session report: v1-e09-t04-prompt-promotion-gate

| | |
|---|---|
| Task | `v1-e09-t04-prompt-promotion-gate` — Prompt/model promotion gate |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t04-prompt-promotion-gate.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t04-prompt-promotion-gate.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t04-prompt-promotion-gate` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

**Built to the PM's rulings of 2026-12-03 (items 1 to 4).**

* **`config/promoted.yaml`** pins what production runs, for each class the prod routing file routes:
  the model and `max_tokens`, and every prompt version a call site sends.
  * `complex_reasoning` names its golden evaluation's report, the committed Sonnet 4.6 replay.
  * `PromptRegistry.get(prompt_id, PROMOTED)` resolves through a new `PromotionManifest`.
  * A test ties every call-site version constant to its pin. That is six constants: the PM's four,
    plus `search.expand` and `landscape.classify_block`. It passes with a newer version released and
    unpromoted.
* **`scripts/compare_evals.py`** needs PyYAML alone and reads committed JSON and YAML only.
  * `compare` prints the Markdown table and exits 1 on any failed rule.
  * `gate` is the job: it matches the head's named report against the head's pins, lock digests and
    prod route, then compares it with main's report, under main's thresholds, with the
    `coach-approved` label rule.
* **`config/eval_thresholds.yaml`** holds the PM's figures.
* **`.github/workflows/prompt-promotion.yml`**: one job, `prompt-promotion`, on pull requests into
  main and on dispatch only.
* **`docs/runbooks/prompt-promotion.md`** says how to promote, make a report, read the check, and who
  applies the label.

**Evidence.**
* Tests ran red first: 109 failed against a skeleton that refuses nothing.
* Green: 124 new tests.
* All 20 planted breaks were caught on assertions, the PM's four included.
* On this repository, the gate passes this branch against `origin/main` by the first-promotion
  path. It fails both demonstration branches, locally.

**The noise recording is done (ruling 3): within 2 points.** A re-record of the promoted state's
held-out split moved the macro selection F1 by −1.05 points and underline recall by −0.19. So the
threshold stands under the ruling. Single cards moved by up to 15 points, though. See *The noise
recording's result*.

**The Goal stays `InProgress`.** Two things are the operator's, and the PM reads each:
* the demonstration dispatches, after the merge into dev;
* the required check in protect-main.

Merge with `scripts/task pr --partial`.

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

### The daily cap (2026-12-03, after the first noise-recording attempt)

**The question.** Dev's fixed $2 a day caps a month at about $62 (31 × $2), under the $100 monthly
budget. On a recording day it stops work with the month nearly untouched: the first noise-recording
attempt was refused at $2.19 spent of $100. The options:
* A, a month-to-date allowance;
* B, an even split of what remains;
* C, prod's $3 rule;
* D, keep $2.

The recommendation was A, in both profiles.

**The PM's ruling, 2026-12-03:**
1. **A, in both profiles, with a fixed daily backstop.**
   * By day *d* of a month of *N* days, the month's spend may reach the profile's monthly limit ×
     *d* / *N*, and unused days carry forward.
   * No single day may spend more than $10.00.
   * `--max-cost` still caps one run.
   * The refusal names the accrued allowance, the month's spend and the backstop.

   This is a new E05 task that the PM files in the next batch. Not this task's scope: nothing is
   built for it here.
2. **Until that task merges, a recording lifts the daily cap on its own command line only.** For the
   noise recording that is `DEBATE_MODELS__BUDGET_USD_DAILY=4` with `--max-cost 1.5`:
   * never in `.env` or the shell, never on a Wednesday;
   * the block prints the day's spend before it starts.

   The monthly limit stands. v1-e09-t09's rounds carry `DEBATE_MODELS__BUDGET_USD_DAILY=5` with
   `--max-cost 3` on the same daily ledger, so a t04 noise recording and a t09 round do not run on
   the same day if the day's spend would pass $5.

N1 below follows item 2.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `promotion-manifest` | Done | `config/promoted.yaml`, `PromotionManifest` (`debate_core.integrations.models.promotion_manifest`), `PromptRegistry.get(prompt_id, PROMOTED)`, and the test that ties six call-site constants to their pins (ruling 1, Option A). |
| `compare-script` | Done | `scripts/compare_evals.py` (`compare` and `gate`) and `config/eval_thresholds.yaml` (ruling 3). |
| `workflow` | Done | `.github/workflows/prompt-promotion.yml`, one job `prompt-promotion` (ruling 4); the runbook and the promotion checklist in `docs/process`. |
| `required-check` | Open, the operator's | The demonstrations need the workflow on dev, the default branch, for a dispatch; the required check follows the PM's reading of them and of the noise recording (done: within 2 points). Blocks D1 to D3 and R1 below. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: `config/promoted.yaml` pins prompt versions and model per class; PROMOTED resolution reads it | PASS | `uv run pytest packages/debate_core/tests/integrations/models/test_prompt_registry.py -k promoted` → 8 passed; `test_promotion_manifest.py` → the committed file agrees with the lock and the prod routing file, each of six call-site constants equals its pin, and `card.select`/`card.markup` resolve to 1.0.0 although t09 may release 1.1.0 (the test plants a newer released version). |
| ac2: `compare_evals.py` exits non-zero on a regression and prints the Markdown table | PASS | `uv run pytest tests/scripts/test_compare_evals.py` → 72 passed; `uv run scripts/compare_evals.py compare --baseline <Sonnet> --candidate <Haiku>` → exit 1, six floors and both held-out drops failed, the table per metric, split and event. |
| ac3: the workflow's triggers, committed reports only, and a required check in protect-main | NOT RUN (the required-check part) | The workflow is built: `pull_request` into `main` and `workflow_dispatch`, no paths filter, `contents: read`, no secret, no AWS action, no cassette or snapshot path, a trivial pass when nothing relevant changed. `tests/scripts/test_prompt_promotion_workflow.py` pins each of these, and that it is not in `ci.yml`. The ruleset change is R1, after the PM reads the demonstrations and the noise verdict. |
| ac4: a card prompt or model change without a matching report fails, naming the harness command | PASS by tests and locally; the CI demonstration is NOT RUN | `test_a_promoted_card_prompt_without_a_report_file_fails_naming_the_harness_command` and the match tests. Locally, `demo/prompt-promotion-gate-route-without-report` exits 1: "route.max_tokens is 16384; prod routes complex_reasoning at 12288. Make one with `uv run scripts/run_card_span_eval.py --split all --model-mode record --max-cost <dollars>` …". The CI run is D2. |
| Node `promotion-manifest`: Promoted resolution tests pass | PASS | `uv run pytest packages/debate_core/tests/integrations/models/test_prompt_registry.py -k promoted` → 8 passed, 121 deselected. |
| Node `compare-script`: Comparison script tests pass | PASS | `uv run pytest tests/scripts/test_compare_evals.py` → 72 passed. |
| Node `workflow`: Promotion workflow exists, contains `compare_evals` | PASS | `grep -c compare_evals .github/workflows/prompt-promotion.yml` → 2 (the header comment and the step that runs it). |
| Node `required-check`: Rulesets for main list the promotion check | NOT RUN | The operator's UI change, R1, after the PM's reading. |
| Node `required-check`: Demonstration PRs | NOT RUN | Local runs below; the dispatches are D1 to D3, after the merge into dev. The passing PR run is the next promotion into main. |
| Ruling 3: the noise recording | DONE: within 2 points | The operator ran N1 on 2026-12-03 at about 23:10 CST: 10 cards (11 cases), 24 calls, 4 repairs, unsupported_text_rate 0.000, and "this replay reproduces the recording". It cost $0.77. The session ran N2 (local files only): held-out macro selection F1 −1.05 points, underline recall −0.19 points. See *The noise recording's result*. |

### Red run

`69f14ba`: the tests against a skeleton that refuses nothing (the manifest parses to nothing,
`PROMOTED` resolves like `LATEST`, `compare` and `gate` pass everything, the workflow has no step).
**109 failed, 15 passed.** The 15 are the accept-the-good-case tests. Every failure was an assertion
except two `KeyError`s, from lookups into the empty skeleton manifest and the stepless workflow.

### Planted breaks

20 breaks, each applied alone to `d1c9a45`'s code, the four new test files and the registry tests run
(245 tests), then restored. All 20 were caught, each on an assertion (two also met a `ValueError` from
an unpack in a later test). The PM's four come first.

| Planted break | Caught by |
|---|---|
| Thresholds loosened beside a card change pass without the label | 3 tests, `test_loosened_thresholds_with_a_card_change_and_no_label_fail_naming_the_label` among them |
| A report matched by its route name alone | 5, `test_a_report_whose_route_name_is_right_and_model_wrong_does_not_match` among them |
| The candidate compared with itself (baseline read from the head) | 5, `test_the_baseline_is_read_from_main_even_when_the_head_rewrites_its_file` among them |
| A newer unpromoted version resolved (`PROMOTED` read as `LATEST`) | 6, `test_a_newer_released_version_is_not_promoted_until_the_manifest_pins_it` among them |
| The head's thresholds gate instead of main's | `test_with_the_label_the_change_is_allowed_and_mains_thresholds_still_gate` |
| The 2-point rule read on `all` instead of held-out | 12 |
| The 2-point rule read on the pooled figure, not macro | 3, `test_the_two_point_rule_reads_the_macro_mean_not_the_pooled_figure` among them |
| No float slack: a drop of exactly 2 points fails | `test_held_out_macro_may_drop_two_points_and_no_more[f1-down-exactly-2-points]` |
| The floors read on held-out | 8, `test_the_floors_read_all_not_held_out` among them |
| Refusals not gated | `test_a_refusal_more_than_the_baseline_on_all_fails_and_one_fewer_passes` |
| Unsupported cards per split not gated | `test_any_unsupported_text_fails_however_good_the_rest[an-unsupported-card-on-held-out]` |
| A first promotion gated by nothing | `test_a_first_promotion_under_a_floor_fails` |
| A missing report passes | `test_a_promoted_card_prompt_without_a_report_file_fails_naming_the_harness_command` |
| A body digest not checked | 2, the card and the repair digest cases |
| `answered_by` not checked | 2, two models answered and another model answered |
| A changed repair prompt passes on a report without it | `test_a_changed_repair_prompt_needs_a_report_that_carries_it` |
| A routing-only change passes trivially | `test_a_head_manifest_that_disagrees_with_the_prod_routing_file_fails` |
| A pin under another class than its lock entry | the consistency case of that name |
| A second pin of one prompt wins silently | `test_a_prompt_pinned_twice_in_one_class_is_refused_rather_than_the_last_pin_winning` |
| A pin moved without its call-site constant (`classify_position` 1.3.0) | 2, `test_every_call_site_sends_the_version_the_manifest_promotes[landscape.classify_position-1.3.1]` among them |

### Local demonstrations

`uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref <branch>`, with
`origin/main` at `3f82761`. Main has no `config/promoted.yaml`, no thresholds and no report, so each
run takes the first-promotion path: the candidate must match, and the absolute rules gate it.

| Branch | Change | Result |
|---|---|---|
| `task/v1-e09-t04-prompt-promotion-gate` (`1553985`) | this task | exit 0, "main has no promoted state … this promotion sets the baseline"; `deep_audit` and `high_volume`'s model moves (main still routes the 5.5 models) listed "gated by name only" |
| `demo/prompt-promotion-gate-haiku-regresses` (`6f2001f`) | prod `complex_reasoning` on Haiku 4.5 at 8192, the manifest naming Haiku's committed report | exit 1: the report matches, and all six event floors fail (Policy, LD and PF at about 0.21 selection F1 and 0.13 underline recall) |
| `demo/prompt-promotion-gate-route-without-report` (`4dd0fd5`) | prod `complex_reasoning` at 12288 tokens, no report recorded for it | exit 1: the Sonnet report "does not measure the promoted card selection: route.max_tokens is 16384; prod routes complex_reasoning at 12288", with the record and replay commands |

The demo branches are local, never merged, and their only commit sits on `1553985`.

### The noise recording's result

The promoted state is card.select and card.markup 1.0.0 on Sonnet 4.6, at 16384 tokens and the
committed temperature. It was re-recorded on the held-out split into a fresh cassettes root, on the
`complex_reasoning` route, and compared with the committed Sonnet report (recorded on `deep_audit`'s
route, with the same model fields).
* **The run.** 24 calls, $0.7728 by the usage log, 4 repairs ("structured output failed validation",
  then repaired). The committed recording's held-out cards made 23 calls with 3 repairs (the dry run).
* **Unchanged:** the same 10 cards, no unsupported text, no refusal.
* **Macro, the gated figure:**

  | Metric | Committed | Re-recorded | Difference |
  |---|---|---|---|
  | Selection F1 | 0.3213 | 0.3108 | −1.05 points |
  | Underline recall | 0.2858 | 0.2839 | −0.19 points |

* **Per card**, the model's answers moved more than the macro shows:

  | Card | Selection F1 | Underline recall |
  |---|---|---|
  | pf-014 | −15.37 | −7.69 |
  | ld-015 | +4.98 | +10.61 |
  | ld-007 | 0 | −8.59 |
  | policy-002 + policy-016 | 0 | +7.86 |
  | pf-001 | 0 | −2.87 |

  The other five cards moved under 2 points on both metrics.

**Plainly:** the noise is within 2 points, so under ruling 3 the threshold stands. But one re-record of
an unchanged state used about half of the selection-F1 allowance. That is one sample, not a measure
of the spread. A candidate that is truly no worse could therefore fail on noise alone. Ruling 3
accepts that ("a false fail is acceptable, a false pass is not"). The 2 points also cannot tell a
real gain or loss of about a point from noise. The PM may want this in mind before R1.

### Checks before this report

At `1553985`.

| Check | Result |
|---|---|
| `uv run ruff check .` | all checks passed |
| `uv run ruff format --check .` | 2234 files already formatted |
| `uv run pyright` (whole project) | 0 errors |
| `uv run lint-imports` | 20 kept, 0 broken |
| `uv run scripts/check_thin_handlers.py` | 76 handlers OK |
| `uv run scripts/validate_specs.py` | 696 files, 41 epics, 633 tasks, 22 releases, valid |
| `uv run scripts/check_links.py`, `check_command_blocks.py`, `docs_index.py` | 4134 links OK; 758 blocks OK; 74 documents described |
| The models tests, the three new script and workflow tests, `tests/architecture`, `tests/specs`, `tests/docs` | 1279 passed in 13.8 s |
| `uv run scripts/affected_tests.py --run --slow` under `scripts/hard_stop.py 115` | 317 of 806 files chosen from 14 changed paths (`pyproject`-free; the registry is a hub). Stopped by the hard stop at 3%, with no failure mark, at load 17 to 25. Left to the PR's CI (working agreement 10, the PM's ruling of 2026-10-19). |

## Files changed

* **`debate_core.integrations.models`**: `promotion_manifest.py` (new) reads and checks
  `config/promoted.yaml`; `prompt_registry.py` gains `PROMOTED` and the manifest it resolves
  through. `render()` refuses `PROMOTED` like `LATEST`, so every call still names its version.
* **`config/`**: `promoted.yaml` (what production runs) and `eval_thresholds.yaml` (the PM's figures).
* **`scripts/compare_evals.py`** (new): the comparison and the gate, with PyYAML alone.
* **`.github/workflows/prompt-promotion.yml`** (new): the job.
* **Tests**: `packages/debate_core/tests/integrations/models/test_promotion_manifest.py` (new),
  `test_prompt_registry.py` (the `promoted` tests), `tests/scripts/test_compare_evals.py` and
  `tests/scripts/test_prompt_promotion_workflow.py` (new), on invented reports.
* **Docs**: `docs/runbooks/prompt-promotion.md` (new); `docs/process/branching-and-environments.md`
  names the check in a promotion's evaluation gates and adds it to the checks to require.
* **Spec**: the Goal's phase `InProgress`.

Not touched: `prompts/`, the card prompts' versions, `tests/evals/card_spans/`,
`scripts/run_card_span_eval.py` (v1-e09-t09's), `docs/README.md`, `ROADMAP.md`.

## Deviations from the spec

1. **The tie covers six constants, not four.** Ruling 1 named the card, repair and
   `classify_position` constants and said "every call-site version constant"; `search.expand` and
   `landscape.classify_block` are sent by call sites too, so they are pinned and tied as well.
2. **The match also requires the route's `effort`** when either side sets one. It is a model setting
   like temperature; neither committed report nor route sets it today.
3. **A `model.repair` change needs a report that records it.** Ruling 2 matches an older report on the
   two card prompts with "model.repair unchecked". The gate does that when the repair pin is
   unchanged. When the pull request itself changes the repair pin, a report that cannot show it is
   refused: the conservative reading ("a false fail is acceptable").
4. **"A card prompt" in the label rule** is a changed card pin or any changed file under
   `prompts/card/`. A released but unpromoted card body (t09's 1.1.0) changed beside the thresholds
   therefore also needs the label. It does not make the report comparison run; a pin change does.
5. **Thresholds introduced on a first promotion need no label.** Main has no
   `config/eval_thresholds.yaml` to loosen, so the head's file is used and the summary says so. From
   the promotion that carries it to main, main's file gates.
6. **The PEP 723 header names no `requires-python`.** `tests/architecture/test_single_interpreter_source.py`
   refuses a second statement of the supported Python outside the packages; the header names PyYAML
   only.
7. **`docs/process/branching-and-environments.md`** names the check (in the spec's packages, not in
   the proposal's file list).
8. **The noise recording lifts dev's $2 daily cap on its own command line**
   (`DEBATE_MODELS__BUDGET_USD_DAILY=4`, `--max-cost 1.5`), under the PM's daily-cap ruling of
   2026-12-03, item 2. Ruling 3 had authorized the recording at about $0.75 with no override; the
   first attempt was refused by the $2 day (see *Operator follow-ups*, N1).

## Decisions and assumptions

* **The gate reads the report the head's manifest names**, not any report that happens to match.
  The failure names other committed reports that would match, so the fix is one line.
* **A head whose manifest disagrees with its own prod routing file or lock fails** before any
  comparison: a routing-only change cannot pass trivially.
* **The split digest is read from `tests/evals/card_spans/split.json` at the head**, and must equal
  both the candidate's and the baseline's.
* **Main is fetched in the job** (`fetch-depth: 0` and an explicit fetch of `main`), so a dispatch
  on any branch compares with main, and the diff is `main...head`.
* **The workflow re-runs on `labeled` and `unlabeled`**, so adding `coach-approved` re-checks.
* **The next dev → main promotion also takes the first-promotion path.** Main (`3f82761`) has no
  manifest, so that promotion sets the baseline; its job lists the `deep_audit` and `high_volume`
  moves "gated by name only".
* **The noise recording uses the default route, `complex_reasoning`**, which dev routes to
  Sonnet 4.6 with the committed report's model, `max_tokens` and temperature, into a fresh cassettes
  root, so no committed cassette folder is touched. N2 compares counts and scores only.

* **One live call was made in error.** While drafting the label block, this session ran
  `gh label list` against the repository (read-only, its first three labels printed), against the
  rule that live network calls go to the operator. Whether `coach-approved` exists was not read; the
  label block below is conditional on it.

## Operator follow-ups

Paste each block's console lines back. They hold counts, case ids and scores, never article text.

### N1. The noise recording (ruling 3, and the PM's daily-cap ruling of 2026-12-03)

Authorized by the PM's rulings of 2026-12-03. About $0.75 (10 held-out cards, about 23 calls);
`--max-cost 1.5` is the binding cap. Roughly 5 to 10 minutes, not on a Wednesday. It records the
promoted state's held-out split (Sonnet 4.6, card 1.0.0) into a fresh folder outside every checkout,
then replays it with no call.

**The daily cap.** Under the PM's daily-cap ruling (item 2), the recording command alone carries
`DEBATE_MODELS__BUDGET_USD_DAILY=4`, never `.env` or the shell. The replay makes no call and does not
carry it. The monthly limit stands.

**Before any call**, the block prints today's dev model spend from the usage log. It stops if:
* a `DEBATE_` variable is set in the shell;
* it is Wednesday;
* the folder exists already;
* today's spend plus the $1.50 cap would pass $4;
* the `debate-dev-bedrock` profile is not logged in.

v1-e09-t09's rounds share this daily ledger with a $5 cap, so do not run this recording and a t09
round on a day whose spend would pass $5. A `BUDGET_EXCEEDED_ERROR` or `MODEL_ACCESS_DENIED` goes back
to the PM, with no further override.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t04-prompt-promotion-gate
NOISE="$HOME/.debate-intelligence/noise-recording-2026-12"
LOG="$HOME/.debate-research/dev/usage/$(date +%F).jsonl"
SPENT=$(python3 -I -c 'import json, pathlib, sys; p = pathlib.Path(sys.argv[1]); t = sum(float(json.loads(l).get(sys.argv[2]) or 0) for l in p.read_text().splitlines() if l.strip()) if p.exists() else 0.0; print("%.4f" % t)' "$LOG" estimated_cost_usd)
echo "dev model spend today: ${SPENT} USD, from ${LOG}"
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday"; elif [ -e "$NOISE" ]; then echo "STOP: ${NOISE} exists; the recording needs a fresh folder"; elif python3 -I -c 'import sys; sys.exit(0 if float(sys.argv[1]) + 1.5 > 4 else 1)' "$SPENT"; then echo "STOP: today's spend plus the 1.50 USD cap would pass the 4 USD day; run it another day"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; else DEBATE_MODELS__BUDGET_USD_DAILY=4 uv run scripts/run_card_span_eval.py --split held-out --model-mode record --max-cost 1.5 --cassettes "$NOISE/cassettes" --detail "$NOISE/detail" --reports "$NOISE/reports"; R=$?; if [ "$R" = "2" ]; then echo "STOP: the recording stopped before scoring; paste the lines above"; else uv run scripts/run_card_span_eval.py --split held-out --cassettes "$NOISE/cassettes" --detail "$NOISE/detail" --reports "$NOISE/reports"; ls "$NOISE/reports"; fi; fi
```

Success: the replay prints that it reproduces the recording, and `ls` shows one
`…__anthropic.claude-sonnet-4-6__held-out.json` (and its `.md`).

**Done, 2026-12-03 at about 23:10 CST.** The block printed the day's spend as 2.1901 USD. The
recording made 10 cards (11 cases), 24 calls and 4 repairs, with `unsupported_text_rate` 0.000, and
the replay printed "this replay reproduces the recording". The day's log now holds 161 calls for
$2.96. The recording's 24 calls cost $0.77, all on `anthropic.claude-sonnet-4-6`.

**First attempt, 2026-12-03 at about 22:55 CST, with the earlier block: refused by the $2 daily budget
before any call.**
* The guard reported "the per-day budget is $2.0000, $2.1901 is already spent or held".
* That day's dev usage log holds 137 calls for $2.19, from the v1-e09-t03 and v1-e09-t08
  recordings. December's spend is $2.19 of the $100 monthly budget.
* Nothing was spent and the noise folder was not created.
* The PM's daily-cap ruling followed, and the block above replaces that one.
* Checked offline: with `DEBATE_MODELS__BUDGET_USD_DAILY=4` set, the harness's settings carry a
  $4 day, the $100 month and the $1.50 run cap; without it, $2. The spend line prints 2.1901 for
  that day's log. The $4 check stops at 2.60 and passes at 2.19, and at 2.50 the run's cap lands
  exactly on the day, which the guard allows.

### N2. The run-to-run difference (seconds, no call)

Compares the re-recorded held-out report with the committed Sonnet report, card by card and macro,
and ends with a verdict line: "within 2 points" or "MORE THAN 2 POINTS". Tested on a perturbed copy
of the committed report.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t04-prompt-promotion-gate
NOISE="$HOME/.debate-intelligence/noise-recording-2026-12"
python3 -I - "$NOISE/reports" tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json <<'PY'
import json, pathlib, sys
reports = sorted(pathlib.Path(sys.argv[1]).glob("*.json"))
if len(reports) != 1:
    sys.exit(f"STOP: expected one report in {sys.argv[1]}, found {len(reports)}")
new = json.loads(reports[0].read_text())
old = json.loads(pathlib.Path(sys.argv[2]).read_text())
print("re-recorded:", reports[0].name, "| split", new["run"]["split"], "| answered_by", new["answered_by"])
def held(report):
    return {tuple(c["case_ids"]): c for c in report["cards"] if c["split"] == "held-out"}
a, b = held(old), held(new)
print("held-out cards: committed", len(a), "re-recorded", len(b), "| same cards:", sorted(a) == sorted(b))
print("unsupported_text_rate: re-recorded", new["unsupported_text_rate"])
print("refused: committed", old["aggregates"]["held-out"]["overall"]["refused"], "re-recorded", new["aggregates"]["held-out"]["overall"]["refused"])
metrics = ("selection_f1", "underline_recall")
print("card | metric | committed | re-recorded | difference (points)")
for key in sorted(set(a) & set(b)):
    for m in metrics:
        x, y = a[key]["scores"][m], b[key]["scores"][m]
        print(" ".join(key), "|", m, "|", x, "|", y, "|", "n/a" if x is None or y is None else round(100 * (y - x), 2))
worst = 0.0
for m in metrics:
    x = old["aggregates"]["held-out"]["overall"]["macro"][m]
    y = new["aggregates"]["held-out"]["overall"]["macro"][m]
    d = 100 * (y - x)
    worst = max(worst, abs(d))
    print(f"held-out macro {m}: committed {x:.4f} re-recorded {y:.4f} difference {d:+.2f} points")
print("VERDICT:", "MORE THAN 2 POINTS" if worst > 2 else "within 2 points", f"(largest macro difference {worst:.2f} points)")
PY
```

The re-recorded report stays in that folder; it is not committed.

**Run 2026-12-03 by the session** (local files only), after N1: "VERDICT: within 2 points (largest
macro difference 1.05 points)". The figures are in *The noise recording's result*.

### D1 to D3. The demonstrations, after this task merges into dev

A dispatch needs the workflow on dev, the default branch. D1 checks that, then pushes the two local
demo branches. They are never merged; no pull request is opened for them.

**D1.**

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t04-prompt-promotion-gate
git fetch --no-tags origin dev
if git cat-file -e origin/dev:.github/workflows/prompt-promotion.yml; then git push origin demo/prompt-promotion-gate-haiku-regresses demo/prompt-promotion-gate-route-without-report; else echo "STOP: the workflow is not on dev yet; merge this task first"; fi
```

**D2.** Three dispatches: dev (expected to pass), and the two demos (expected to fail).

```bash
gh workflow run prompt-promotion.yml --repo charlesclark2/debate-intelligence --ref dev
gh workflow run prompt-promotion.yml --repo charlesclark2/debate-intelligence --ref demo/prompt-promotion-gate-haiku-regresses
gh workflow run prompt-promotion.yml --repo charlesclark2/debate-intelligence --ref demo/prompt-promotion-gate-route-without-report
```

**D3.** A minute later, the three runs. Expected: dev `success`, both demos `failure`. Paste the
links; each run's summary holds the table or the unmatched field.

```bash
gh run list --repo charlesclark2/debate-intelligence --workflow prompt-promotion.yml --event workflow_dispatch --limit 3 --json headBranch,status,conclusion,url --jq '.[] | [.headBranch, .status, .conclusion, .url] | @tsv'
```

The passing pull-request run is the next dev → main promotion, whose `prompt-promotion` check should
pass by the first-promotion path.

### C1. Removing the demo branches, after the PM has read the runs

First list them:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t04-prompt-promotion-gate
git ls-remote origin 'refs/heads/demo/prompt-promotion-gate-*'
```

Then, if it lists exactly the two:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t04-prompt-promotion-gate
git push origin --delete demo/prompt-promotion-gate-haiku-regresses demo/prompt-promotion-gate-route-without-report
git branch -D demo/prompt-promotion-gate-haiku-regresses demo/prompt-promotion-gate-route-without-report
```

### R1. The required check, after the PM has read the demonstrations and the noise verdict

In the GitHub UI: Settings → Rules → Rulesets → **protect-main** → Require status checks to pass →
add **`prompt-promotion`**. Then read it back:

```bash
gh api repos/charlesclark2/debate-intelligence/rules/branches/main --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'
```

Success: the list shows `prompt-promotion` beside `ci`, `promotion-source`, `back-merge` and
`validate-dev`.

### The `coach-approved` label

The label must exist before a pull request can carry it. If it does not yet:

```bash
gh label create coach-approved --repo charlesclark2/debate-intelligence --description "The coach agreed to a threshold change beside a card prompt or model change (docs/runbooks/prompt-promotion.md)" --color 0E8A16
```

Only Charlie applies it.

## Follow-up work

* **The month-to-date budget allowance with a $10 daily backstop**, replacing the fixed daily caps
  in both profiles: a new E05 task the PM files in the next batch (the PM's daily-cap ruling of
  2026-12-03, item 1). Until it merges, recordings lift the day on their own command line.
* **`back-merge.yml` re-runs only `promotion-guard.yml`** after a back-merge (ruling 4). Should it
  re-run `prompt-promotion` too? For the PM's V1.x list.
* **The promotion pull request template's evaluation line** could name the `prompt-promotion` check.
  Release tooling's, not this task's packages.
* **The runbook's harness commands** name no prompt-version option, since the harness has none
  today. Refresh them when v1-e09-t09 adds one.
* **Option B, a runtime lookup of the promoted version** at the call sites, stays open as a later
  task if constants ever drift in practice (ruling 1 chose A).
* **One held-out card moves the macro mean by a tenth.** N2 measured 1.05 points of macro
  noise on selection F1 from one re-record, with single cards moving by up to 15 points. If false
  fails become a nuisance, two options stay open:
  * gate on more than one recording;
  * widen the held-out split. That is v1-e09-t01's corpus, the coach's.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a partial merge. ac1, ac2 and ac4 pass (ac4 by tests and locally). The required check,
ac3's remaining part, and the CI demonstrations are the operator's after the merge, so the Goal stays
`InProgress`.

* **Built to the rulings of 2026-12-03, items 1 to 4.**
  * `promoted.yaml` covers every class in prod's routing file.
  * `PromptRegistry.get(…, PROMOTED)` resolves through `PromotionManifest`.
  * A test ties every call-site constant to its pin, and passes with t09's newer versions released
    and unpromoted.
  * `compare_evals.py` reads committed JSON and YAML only. The baseline comes from main with
    `git show`, and main's thresholds gate.
  * The label rule is in.
  * The workflow runs on pull requests into main and on dispatch: no paths filter, `contents: read`,
    no secret, never in `ci`.
* **The PM checked the diff.** The 14 files are inside the amended packages, and none of t09's files
  is touched.
* **The evidence.**
  * Red: 109 failed, 15 passed: the accept-the-good-case tests, as they should.
  * 20 planted breaks were caught on assertions, the PM's four among them.
  * Locally, the gate passes this branch by the first-promotion path, and fails both demonstration
    branches for the right reasons: Haiku under every event floor, and the unmatched route naming the
    harness command.
* **The noise recording is honest about what one sample can say.** −1.05 and −0.19 points macro is
  within 2, so the threshold stands. A card moved by 15 points. A false fail on an equal candidate
  stays possible, and ruling 3 accepts that. If false fails become a nuisance, the options in
  Follow-up work come back to the PM (more than one recording, or a wider held-out split, which is
  the coach's corpus).
* **Deviations 1 to 8 are accepted.** Six constants tied rather than four is the ruling's own
  "every". Refusing a changed repair pin on a report that cannot show it, and asking for the label on
  a card body change beside the thresholds, are both conservative readings, which is right.
* **One live call, stated by the session.** `gh label list` was read-only and printed three label
  names. It is against the sessions' rule that network calls are the operator's. Noted, with no harm
  done, and not to be repeated.
* **After the merge, the operator's order:**
  1. D1 to D3, the pushes and dispatches;
  2. the PM reads the three runs;
  3. C1 deletes the demo branches;
  4. the `coach-approved` label is created if missing;
  5. R1, the required check, only on the PM's word.

  If this merges before the next promotion, that promotion's pull request runs `prompt-promotion`
  as an ordinary, not-yet-required check. It should pass by the first-promotion path. The PM reads
  it as the pass demonstration.
* **Follow-ups go to the PM's list:** the month-to-date budget task (filed in the next batch),
  back-merge.yml re-running the gate, the promotion template's line, and the runbook's harness
  commands once v1-e09-t09 adds its version options.
* **The checks.** The affected set (317 files, through the registry) stopped at 3% under load, with no
  failure. It goes to the pull request's `ci`. The 1,279 tests in the neighbourhood pass. **Merge on
  a green `ci`.**

`scripts/task pr --partial`

## PM close-out, 2026-12-10

The operator's items after the partial merge are done, so the Goal is `Succeeded`. The PM recorded this in PM batch 2026-12-10.

* **D1** (2026-12-10): the workflow is on `dev`, and both demonstration branches were pushed.
* **D2 and D3** (2026-12-10): the three dispatches ended as expected:
  * `dev`: `success` ([run 48719040561](https://github.com/charlesclark2/debate-intelligence/actions/runs/48719040561));
  * `demo/prompt-promotion-gate-haiku-regresses`: `failure` ([run 48719043925](https://github.com/charlesclark2/debate-intelligence/actions/runs/48719043925));
  * `demo/prompt-promotion-gate-route-without-report`: `failure` ([run 48719047367](https://github.com/charlesclark2/debate-intelligence/actions/runs/48719047367)).

  The PM read the conclusions only, not each run's summary table.
* **C1** (2026-12-10): both demonstration branches were deleted, on GitHub and locally.
* **R1** (2026-12-10): `protect-main` requires `prompt-promotion`. The read-back listed `ci`, `promotion-source`, `back-merge`, `validate-dev` and `prompt-promotion`.
* **ac3 and the `required-check` node: PASS.** The passing pull-request run is the next dev → main promotion.
* **The `coach-approved` label** is created when a pull request first needs it (the block is under *Operator follow-ups*).
