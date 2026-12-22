# Session report: v1-e09-t30-promotion-gate-matches-a-hybrid-report

| | |
|---|---|
| Task | `v1-e09-t30-promotion-gate-matches-a-hybrid-report` — The promotion gate and the manifest check read prompt routes, so a card prompt route can reach prod |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t30-promotion-gate-matches-a-hybrid-report.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t30-promotion-gate-matches-a-hybrid-report.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t30-promotion-gate-matches-a-hybrid-report` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The promotion gate now matches a report whose card prompts ran on routes of their own (a hybrid), and the
manifest records and checks prod's prompt routes. `config/model_routing.prod.yaml` and
`config/promoted.yaml` are unchanged, and the gate for this branch against `origin/main` still passes with a
summary identical to the old gate's.

**Matching does not get dev's card routes into prod.** All 12 committed hybrid reports of split `all` match
their own recorded routes, and all 12 then fail main's thresholds on held-out underline recall. A trial
promotion of card.select 1.2.0 at high, on the real files, matched and failed on that rule alone (below).

## The proposal and the PM's rulings

The session stopped at a proposal on 2026-12-21, with a prototype of the rule run outside the repository.
The PM ruled the same day:

* **Q1 accept.** `debate_core.integrations.models` joins `constraints.packages`; the session edits the spec.
* **Q2 accept.** Prompt routes are equal in both directions. `answered_by` holds only the select and markup
  models, plus `model.repair`'s own model only when the report shows a repair routed there.
* **Q3 accept.** A different provider does not fail the match. It is shown and recorded in the manifest.
* **Q4 accept.** `prompt_routes` sits under the pinning class, with provider, model_id, max_tokens, effort.
* **Q5 accept.** A prompt and its repair may leave the class route only when the manifest records that route,
  tested with a fixture; prod's file is unchanged.
* **Q6 accept.** The summary lists the other matching reports with pass or fail; the verdict is unchanged.
* **Q7 accept.** No threshold change.
* **Q8 accept.** The PM files three follow-ups (Follow-up work).

### What the proposal measured

Dev's untyped setup (card.select 1.2.0 on Sonnet 5.5 at high, card.markup 1.1.0 on Sonnet 4.6), against
prod's committed report. The last column loosens only the underline limit, to v1-e09-t12's 0.10 for dev:

| Recording | Held-out selection F1 (prod 0.535) | Held-out underline recall (prod 0.424) | Refused | Main's thresholds | Underline drop 0.10 |
|---|---|---|---|---|---|
| unsuffixed | 0.658 | 0.349 | 0 | fail | fail (Policy underline 0.301, floor 0.31) |
| sample 1 | 0.550 | 0.283 | 0 | fail | fail (underline) |
| sample 2 | 0.603 | 0.329 | 2 | fail | fail (refusals) |
| sample 3 | 0.623 | 0.337 | 0 | fail | pass |

The result depends on which recording is named, which is why the summary now lists the others.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `promotion-gate-matches-a-hybrid-report` | Done | Spec amendment, tests red, gate and manifest, runbooks |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the gate accepts a hybrid report whose prompt_routes match the candidate routing and refuses one that does not, by tests shown failing first, with every earlier gate test unchanged | PASS | Red, then green (below). `git diff origin/dev HEAD -- tests/scripts/test_compare_evals.py tests/evals/card_spans/test_card_span_runner.py` removes 0 lines, so no earlier gate test changed. |
| ac2: the manifest's consistency check reads prod's prompt routes, by tests shown failing first | PASS | `test_promotion_manifest.py`, red then green (below) |
| ac3: the gate for dev against main still passes, read back in the report | PASS | `compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD`, after a fetch → `### Prompt promotion: pass`, exit 0, "Card selection's promoted state is unchanged: nothing to compare." `--head-ref origin/dev` → the same. The old gate's summary for HEAD is byte-identical (`cmp`). |
| Node: `uv run pytest tests/scripts packages/debate_core/tests -k "promotion or gate or manifest"` | PASS | Whole, it was stopped at its 115-second limit while another session loaded the machine. Run in three parts, each under that limit: `tests/scripts` `306 passed`, `packages/debate_core/tests/application` `488 passed`, the rest of `packages/debate_core/tests` `172 passed`. |

### Red, then green

The four test files (`test_compare_evals.py`, `test_promotion_manifest.py`, `test_prod_routes_hold.py`,
`test_card_span_runner.py`) ran against a skeleton that accepted the new inputs and checked nothing:
`49 failed, 474 passed`. All but one failed on the missing behaviour itself; the other read a
field of the unparsed record. After the change: `523 passed`.

`test_prod_routes_hold.py` was not among the red: the router already sends a prompt and its repair to their
own route, and prod has none. Its new fixture tests are shown to bite by a planted break instead (the last
row below), and by a test that finds the move when the manifest does not record it.

### Planted breaks

20 planted, each run against its test file, all caught:

| Break | Tests that failed |
|---|---|
| Gate: a route only prod has is not a mismatch | 3 |
| Gate: a route only the report has is not a mismatch | 3 |
| Gate: effort not compared on a prompt route | 3 |
| Gate: provider compared too | 3 |
| Gate: any answering model accepted | 6 |
| Gate: the repair's model allowed without a repair shown | 1 |
| Gate: the repair's model allowed for a prompt with its own route | 1 |
| Gate: another prompt in the report is ignored | 1 |
| Gate: an unrecorded card route passes the head | 3 |
| Gate: the manifest's effort not compared | 1 |
| Gate: a recorded route prod lacks passes | 1 |
| Gate: a route under a class that does not pin the prompt passes | 1 |
| Gate: another report's failure changes the verdict | 1 |
| Gate: prod's prompt routes not passed to the match | 7 |
| Manifest: prompt routes not checked | 9 |
| Manifest: only recorded routes checked | 3 |
| Manifest: only prod's routes checked | 1 |
| Manifest: provider not compared | 1 |
| Manifest: an unpinned prompt route accepted | 1 |
| Router: a repair stays on its class's route | 10 |

### The trial promotion

In memory only: this branch's files, with dev's card.select route planted in prod's file, recorded in the
manifest, and sample 3 named. `Candidate: … matched.`, then one failure:
`underline_recall on held-out (macro) fell from 0.424 to 0.337, more than 0.020 below the baseline`. The other
three recordings were listed, each `fail` with its reasons. The card line read `card.select 1.2.0 on its own
route (anthropic_api claude-sonnet-5-5 at max_tokens 16384, effort high), card.markup 1.1.0 on
anthropic.claude-sonnet-4-6 …`.

### Checks before the report

All ran on the code as committed in `8cf619b`; only this report and the task's phase changed after it.

**The affected set: 272 of 876 test files, every one run to the end, in parts.**

1. `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` was stopped at
   its 600-second limit (exit 124) at about 95% of the fast tests, with no failure before the stop. The slow
   tests had not started. Another session's test run was loading the machine.
2. The same 272 files with CI's markers, in bounded parts:

| Part | Result |
|---|---|
| 121 files outside `bucket_mode`, 600-second limit | `3539 passed in 580.56s` |
| The other 121 files outside `bucket_mode`, 600-second limit | `5081 passed, 1 warning in 492.86s` (the warning is a network-guard test's deliberate socket block) |
| 30 `bucket_mode` files, two workers, 400-second limit | stopped (exit 124) about a third through, no failure |
| The same 30 files in two halves, five workers each, 400-second limit | `198 passed in 103.50s`, `208 passed in 101.19s` |
| Slow tests, the script's own `run_slow_tests` over the 272 files | `12 passed in 7.91s` |

**The other checks:**

| Check | Result |
|---|---|
| `uv run ruff format --check .` | `2440 files already formatted` |
| `uv run ruff check .` | `All checks passed!` |
| `uv run pyright` (whole project) | `0 errors, 0 warnings, 0 informations` |
| `uv run lint-imports` | `Contracts: 23 kept, 0 broken.` |
| `scripts/check_thin_handlers.py` | `OK: 79 CLI command and API route handlers within 25 statements` |
| `scripts/validate_specs.py` | `OK: 760 files, 42 epics, 695 tasks, 23 releases` |
| `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev`, `scripts/docs_index.py --check-descriptions` | OK, all three |

**No sync.** `origin/dev` gained `60bb914` while the tests ran: a PM batch that changes only specs of
`v1-e31` and `v1-e39`.

### After the sync onto `origin/dev` `3891e6e`

After the PM's review, `scripts/task sync` rebased the branch onto `origin/dev` `3891e6e` (the PM batch of
2026-12-21 and `v1-e31-t39`). The branch had not been pushed, so nothing was pushed. `git range-diff` shows
all five commits unchanged.

* **ac3, read again:** `.venv/bin/python scripts/compare_evals.py gate --main-ref refs/remotes/origin/main
  --head-ref HEAD`, after a fetch, against `origin/main` `a42b615` → `### Prompt promotion: pass`, exit 0,
  "Card selection's promoted state is unchanged: nothing to compare."
* **The affected set: the same 272 files (of 878), every one run to the end, in parts.**
  `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` was stopped at its
  600-second limit (exit 124) at 97% of the fast tests, with no failure before the stop; the machine's load
  rose from about 3 to about 60 during it, from other sessions' runs. The same files then ran in bounded
  parts, with CI's markers:

| Part | Result |
|---|---|
| 80 files outside `bucket_mode`, 600-second limit | `2490 passed, 1 warning in 245.76s` (a network-guard test's deliberate socket block) |
| 81 files outside `bucket_mode`, 600-second limit | `2520 passed in 401.28s` |
| 81 files outside `bucket_mode`, 600-second limit | `3614 passed in 338.76s` |
| 15 `bucket_mode` files, 400-second limit | `208 passed in 167.19s` |
| 15 `bucket_mode` files, 400-second limit | `198 passed in 167.19s` |
| Slow tests, the script's own `run_slow_tests` over the 272 files | `Slow tests: 6 test files, pytest exited 0 after 7 s; passed.` |

## Files changed

* **`scripts/compare_evals.py`:** the match reads prompt routes; the head check reads the manifest's; the
  summary names each card prompt's route and provider and lists the other matching reports.
* **`packages/debate_core/src/debate_core/integrations/models/promotion_manifest.py`:**
  `PromotedPromptRoute`, `prompt_routes`, and the consistency and shape rules.
* **Tests:** `tests/scripts/test_compare_evals.py`, `tests/evals/card_spans/test_card_span_runner.py`,
  `test_promotion_manifest.py` (added to), and `test_prod_routes_hold.py` (revisited, Q5).
* **`docs/runbooks/prompt-promotion.md`, `docs/runbooks/claude-api-provider.md`:** the new rules, and what
  promoting a card prompt route needs.
* **The task spec:** the package Q1 added, and the phase.

## Deviations from the spec

None beyond the package added by ruling Q1.

## Decisions and assumptions

* **The gate got stricter in one case that is not a hybrid promotion.** A report that ran a card prompt on a
  route of its own no longer matches a prod with no prompt route, even when the same model answered at another
  effort. The old gate accepted that. No committed report is affected.
* **An unrecorded prod route for a prompt that is not a card prompt is only named by the gate**, because an
  earlier gate test pins it. `test_promotion_manifest.py` fails on one, in dev's CI.
* **A report without `run.repair_schemas` shows no repair**, so `model.repair`'s own model may not have
  answered it.
* **A committed report that cannot be read is left out of the list of others.** It decides nothing.
* **One earlier test's docstring is out of date.**
  `test_a_card_report_that_records_the_same_prompt_route_is_not_failed_by_the_prompt_route_rule` says the
  gate does not yet match a hybrid. ac1 keeps earlier gate tests unchanged, so I left it.
* **The first call needed nothing here.** The Claude one has read prompt routes since v1-e09-t14; Bedrock's
  is v1-e41-t34, untouched.

## Operator follow-ups

None.

## Follow-up work

The PM files the first three in the next batch (Q8):

1. **The Bedrock grant reads `prompt_routes`.** `infrastructure/modules/bedrock_access` (`main.tf`,
   `variables.tf`) reads the routing files' `routes` only, so a Bedrock prompt route would get no permission.
2. **A way to promote a typed select version.** The manifest pins one version per prompt, and prod's settings
   refuse `models.card_select_typed_version`. ADR-0021 (7) says this task is how card types reach students;
   it is not enough alone.
3. **Prod's provider and key for a card prompt route.** `prod.env` refuses the Claude API key, ADR-0021 keeps
   web cutting on Bedrock, and the routing file records Sonnet 5.5's Bedrock quota as 0.

Also open, for the PM and the coach: the thresholds (Q7), and whether a promotion should pool several
recordings of one state instead of naming one (Q6).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-21

**Notes:** Built as ruled 2026-12-21 (Q1-Q8 all accept). Tests first (49 red, then 523 passed), 20 planted breaks all caught, no earlier gate test changed. ac1-ac3 PASS. The PM recomputed the held-out figures from the committed reports: 12 hybrid reports, underline recall down 0.040 to 0.163 against 0.02 allowed. The affected set ran to the end in parts after the 600-second stop: accepted. The stricter match on a card prompt's own route is accepted. Next PM batch: Bedrock grant reads prompt_routes; a way to promote a typed select version; prod's provider and key for a card prompt route; the one out-of-date gate test docstring. Thresholds and pooled recordings stay open for the coach, after v1-e09-t26.
