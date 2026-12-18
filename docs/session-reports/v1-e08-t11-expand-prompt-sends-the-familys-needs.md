# Session report: v1-e08-t11-expand-prompt-sends-the-familys-needs

| | |
|---|---|
| Task | `v1-e08-t11-expand-prompt-sends-the-familys-needs` — The search.expand prompt names the argument family's needs, not the DA family's |
| Spec | [`plan_specs/v1/e08-research-workflows/t11-expand-prompt-sends-the-familys-needs.yaml`](../../plan_specs/v1/e08-research-workflows/t11-expand-prompt-sends-the-familys-needs.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t11-expand-prompt-sends-the-familys-needs` |
| Session status | COMPLETE |

## Summary

`search.expand` 1.1.0 is released and locked
([`prompts/search/expand@1.1.0.md`](../../prompts/search/expand@1.1.0.md)). It takes the argument's
family and that family's needs as two new variables, `family` and `family_needs`, and its fixed text
lists no family's needs. 1.0.0 listed the DA family's five needs for every argument. The expand stage
now sends 1.1.0 by default, so `debate-research search --expand-llm` for a counterplan asks for
solvency, net benefit and competition, and a kritik asks for link, impact, alternative and framework.
Neither is asked for uniqueness or an internal link any more. **`config/promoted.yaml` moves to
`search.expand: 1.1.0` in this task.** `high_volume` has no golden evaluation, so the
prompt-promotion check gates it by name only, and no operator step is needed. 1.0.0 stays registered,
and a stage built at 1.0.0 still sends 1.0.0's variables and is answered by its old fixtures. Model
expansion is still off by default and falls back to the templates when it fails.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `expand-prompt-sends-the-familys-needs` (Family needs prompt) | Done | Prompt 1.1.0 released and locked. Five fake-router fixtures hand-written. Tests committed and shown failing against the unchanged stage (`f3c8bab`). The stage, its version constant and the promoted pin changed together (`9aa6e2f`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: search.expand 1.1.0 is registered and locked, sends the argument's family and needs, and a counterplan's expansion asks for its family's needs, by tests on fake router fixtures shown failing first | PASS | **Registered and locked:** `uv run scripts/lock_prompts.py` → `locked search.expand@1.1.0`. `uv run scripts/lock_prompts.py --check` → exit 0. `test_prompt_lock.py` passes, within `packages/debate_core/tests/integrations/models` (below). **Red first:** at `f3c8bab` (tests, prompt and fixtures; stage unchanged), `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_query_expansion.py -k model -n 0 -q --tb=line` → `12 failed, 21 passed, 167 deselected`. The failures fall into three groups. 3 are `PromptRenderError: prompt search.expand@1.1.0 cannot be rendered: missing variable(s) family, family_needs`: a stage built at 1.1.0 did not send the family. 2 are `MissingFixtureError ... search.expand@1.0.0` for the counterplan and the kritik: the default stage sent 1.0.0, and the only fixtures are keyed on 1.1.0's family variables. 7 are version assertions, `'1.0.0' == '1.1.0'`. **Green:** at `9aa6e2f`, the same command → `33 passed, 167 deselected`. The tests that carry the criterion are as follows. `test_model_expansion_of_a_counterplan_or_kritik_asks_for_its_own_familys_needs[counterplan]` and `[kritik]` run on `FakeModelRouter`, whose fixture is keyed on exactly the counterplan's (or kritik's) family and needs, so the model's queries are added only when the stage sent them. They also check that the rendered system text says `in the family Test counterplans, whose parts are:` followed by the three counterplan needs, and names neither `Uniqueness` nor `Internal link`. `test_model_expansion_on_the_committed_taxonomy_sends_each_familys_own_needs` covers `process-cp`, `cap-k`, `util`, `theory` and `politics-da` on the committed taxonomy. `test_model_expansion_prompt_1_1_0_names_no_familys_needs_in_its_fixed_text` finds no need id or label of any committed family in 1.1.0's fixed text, and does find uniqueness, link, internal link, impact and answers in 1.0.0's, which shows the scan can find one. `test_model_expansion_sends_the_registered_prompt_on_the_high_volume_route` pins the whole variable map, `family` and `family_needs` included. |
| Node: Family needs prompt tests pass, `uv run pytest packages/debate_core/tests/application/test_query_expansion.py -k model` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/application/test_query_expansion.py -k model` → `33 passed in 2.52s`. |

Forbidden entries: no live model call. Every test uses `FakeModelRouter` over committed fixtures or
`ScriptedModelRouter`. Model expansion is not on by default:
`test_model_expansion_is_off_unless_the_request_asks_for_it` is unchanged and passes. No evidence text
is in the prompt or the answer. The new variables are the taxonomy's family label and its needs'
labels and descriptions. The fixtures' answers are invented queries and rationales, and the
`evidence`-key fixtures that the schema refuses now have 1.1.0 copies, which still fall back
(`test_model_expansion_of_a_malformed_output_falls_back_to_the_template_queries_with_a_warning[1.1.0]`).

### Checks run before the report

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit** (exit 124). It selected 369 test files, 11,100 tests on 11 workers, and the fast phase reached 96% with no failure or error mark. The slow phase never started. The load average was 16 while it ran, with other sessions on the Mac. |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_query_expansion.py packages/debate_core/tests/integrations/models -q` | `881 passed in 4.84s` |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests/test_search_command.py tests/smoke/test_search_smoke.py packages/debate_core/tests/application/test_budget.py -m "not live" -q` (the files that drive `--expand-llm`, slow tests included) | `264 passed in 17.31s` |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/scripts/test_stamp_build.py -m "not live" -q` (installed build bundles the prompts) | `71 passed in 3.15s` |
| `.venv/bin/ruff format --check .` | `2309 files already formatted` |
| `.venv/bin/ruff check .` | `All checks passed!` |
| `uv run --frozen pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `.venv/bin/lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run scripts/lock_prompts.py --check` | exit 0 |
| `uv run scripts/validate_specs.py` | `OK: 704 files, 41 epics, 641 tasks, 22 releases` (after setting the phase) |

**The affected set is left to the pull request's `ci`, because the run hit the 600-second bound**
(the ruling's second case; the branch touches no shared test ground). It reached 96% of the fast
phase with nothing red, and the slow tests it would have run next were not reached. The files closest
to the change, slow tests included, were run by name above and pass.

**The promotion check fails on a pin left behind.** With `config/promoted.yaml` set back to
`search.expand: 1.0.0` and the constant at 1.1.0, `test_promotion_manifest.py` → `1 failed, 35
passed`, `search.expand: the call site sends 1.1.0, config/promoted.yaml promotes 1.0.0; a promotion
changes both in one pull request`. Restored with `git checkout HEAD -- config/promoted.yaml`.

## Files changed

- **`prompts/search/expand@1.1.0.md`** (new, released): the family and its needs come in as variables,
  and the changelog carries both versions. `prompts/search/expand.md` (1.0.0) is unchanged.
- **`prompts/prompts.lock.json`**: one entry added by `scripts/lock_prompts.py`.
- **`packages/debate_core/src/debate_core/application/query_expansion.py`**:
  `EXPAND_PROMPT_VERSION` is `"1.1.0"`. The stage sends `family` (the family's label) and
  `family_needs` (one `- <label>: <description>` line per need, in the taxonomy's order) to any
  version but 1.0.0 (`_VERSIONS_WITHOUT_FAMILY`), so a stage built at 1.0.0 still renders. The module
  docstring says so.
- **`config/promoted.yaml`**: `search.expand: 1.0.0` → `1.1.0`, together with the constant, as
  `test_promotion_manifest.py` requires.
- **`tests/fixtures/model_outputs/search.expand/`** (4 new) and **`model.repair/`** (1 new): 1.1.0
  copies of the happy and malformed answers for the test DA, with the malformed answer's repair, and
  new answers for a test counterplan and a test kritik. Written by
  `FixtureDirectory.write` from variables and answers typed by hand. The 1.0.0 fixtures stay and
  are still served.
- **`packages/debate_core/tests/application/test_query_expansion.py`**: the happy and malformed
  fixture tests run at both versions. The variable-map test expects 1.1.0's variables. There is a new
  `FAMILIES_TAXONOMY` (one counterplan and one kritik family), and the new tests are listed under ac1.

## Deviations from the spec

- **`config/promoted.yaml` is outside the spec's `constraints.packages`** (`prompts/search`,
  `debate_core.application`, `packages/debate_core/tests`, `tests/fixtures`). I changed it because the
  PM's ruling for this session says to move the pin when no golden evaluation or other gate is needed,
  and `test_promotion_manifest.py` refuses the constant without the pin. The gate is documented in
  [`docs/runbooks/prompt-promotion.md`](../runbooks/prompt-promotion.md), item 3: `high_volume` has no
  golden evaluation and is "gated by name only". The spec could add `config/promoted.yaml` to its
  packages.
- **`prompts/prompts.lock.json`** is under `prompts/`, not `prompts/search`. The spec's "lock it with
  scripts/lock_prompts.py" writes it, so I read it as in scope.

## Decisions and assumptions

- **The needs go in the system turn,** as 1.0.0's list did, rendered as `- <label>: <description>`
  lines under `The argument here is in the family <label>, whose parts are:`. The user turn is 1.0.0's
  unchanged.
- **Pre-formatted text, not a list.** `family_needs` is one string, as `template_queries` already is,
  so the fixture key and the rendered text stay plain.
- **1.0.0 stays runnable, not only registered.** The stage sends each version the variables it takes,
  and the parametrized fixture tests keep 1.0.0's three fixtures in use, so an older call can still be
  replayed. No call site builds the stage at 1.0.0 today.
- **Behaviour is tested on a hand-written taxonomy**, as the rest of the file is, so the coach's edits
  to `config/argument_taxonomy.yaml` never move a fixture key. The committed taxonomy is tested for
  each family's labels, written by hand, and its descriptions come from the file.
- **`scripts/stamp_build.py` is unchanged.** It bundles every `prompts/**/*.md`, so an installed build
  carries `expand@1.1.0.md`. Its `REQUIRED_CLI_MEMBERS` names only the first file of each prompt, as it
  does for `card/select.md`, whose promoted 1.1.0 it does not name either.

## Operator follow-ups

None. The promotion needs no evaluation run (`high_volume` is gated by name only).

## Follow-up work

- The coach may want to read 1.1.0's wording before Monday's military AI research. Its parts are the
  taxonomy's needs and descriptions, which v1-e08-t08 drafted for the theory, counterplan and kritik
  families (the taxonomy's header calls their windows drafts for his review), so any change he makes
  there reaches the prompt with no prompt change.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-13

**Notes:**

Accepted. Plain `scripts/task pr`, no sync: the branch's base is dev's head (`c58082b`).

1. **Built as specified.** search.expand 1.1.0 is registered and locked, takes `family` and
   `family_needs`, and lists no family's needs in its fixed text. Red first (12 failures, all for the
   reasons the criterion names), then green. The counterplan and kritik tests run on `FakeModelRouter`
   fixtures keyed on their own family's needs, and the committed-taxonomy test covers five families.
   Model expansion stays off by default and still falls back to the templates. No live call, no
   evidence text.
2. **Deviation 1, `config/promoted.yaml`: accepted.** It is what the PM's up-front ruling asked for.
   Checked: `docs/runbooks/prompt-promotion.md` item 3 lists `high_volume` among the classes gated by name
   only, and `test_promotion_manifest.py` refuses the constant without the pin, so the two move in one
   PR. No operator step. The spec's packages are not amended; this review records the scope.
3. **Deviation 2, `prompts/prompts.lock.json`: accepted.** The spec says to lock with
   `scripts/lock_prompts.py`, which writes that file, so it is in scope.
4. **The affected set** reached 96% with nothing red before the 600-second bound (agreement 10's second
   case). The files that drive `--expand-llm`, slow tests included, passed by name. Left to CI.
5. **Follow-up for the coach, not a task:** 1.1.0 sends the taxonomy's need labels and descriptions, so
   any wording change he makes in `config/argument_taxonomy.yaml` (the theory, counterplan and kritik
   families are still drafts for his review) reaches the prompt with no prompt change.
