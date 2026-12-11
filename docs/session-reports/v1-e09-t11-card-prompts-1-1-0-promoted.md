# Session report: v1-e09-t11-card-prompts-1-1-0-promoted

| | |
|---|---|
| Task | `v1-e09-t11-card-prompts-1-1-0-promoted` — card.select and card.markup 1.1.0 are the promoted versions, so the coach's auto-cuts use them |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t11-card-prompts-1-1-0-promoted.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t11-card-prompts-1-1-0-promoted.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t11-card-prompts-1-1-0-promoted` |
| Session status | COMPLETE |

## Summary

`card.select` and `card.markup` 1.1.0 are now promoted on `complex_reasoning`. `config/promoted.yaml`
pins both, and `CardSelector`'s `CARD_SELECT_VERSION` and `CARD_MARKUP_VERSION` moved with the pins.
So every `cut`, the Blake auto-cuts included, sends 1.1.0, and the selection snap applies.
`model.repair` stays at 1.0.0. The model, `max_tokens` and the prompt text are unchanged.

**The gate needed no recording.** Its match rule takes only a report of split `all`, so the
committed `__dev` and `__held-out` reports could not meet it alone. But v1-e09-t09 recorded both
splits into one cassettes root, so the session replayed `--split all` from that root, offline:
* no model call;
* the replay's 30 card rows, and its dev and held-out aggregates, equal the two committed reports';
* that report is committed and named under `golden_evaluation.report`.

`scripts/compare_evals.py gate` passes this branch against main.

**Read first: two things for the PM.**
1. **The promotion reached outside `constraints.packages`.** Dev's fake-router card fixtures are
   keyed on the prompt version, and the container builds a default `CardSelector`. So 198 cut,
   verify, export and DOCX tests lost their answers. The fix re-keys 4 fixture files under
   `tests/fixtures/model_outputs/` and changes 2 lines in `packages/debate_cli/tests/`. Neither path is
   in the spec's packages. See *Deviations*, and the relay block under *Questions for the PM*.
2. **Main has no promoted state yet** (`origin/main` is still `3f82761`). So on the dev → main pull
   request this promotion takes the first-promotion path: only the absolute rules gate it, as
   v1-e09-t04's fact 2 said. The spec's "against main's 1.0.0 baseline" does not exist on main. For
   the relative rules, the session also ran the gate against `origin/dev`, which holds the 1.0.0
   promoted state. It passes there too, on every rule.

**Where my edit sits next to v1-e09-t10's.** In `card_selection.py` I touched the two version
constants and their docstrings, and the `SELECTION_SNAP_FROM_VERSION` docstring (lines 58–71).
`mark_up` is untouched. v1-e09-t10 may still conflict in the card tests this task changed:
* `test_card_service.py`;
* `test_selection_contract.py`;
* a new fixture of its own written at 1.0.0.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `promote-1-1-0` | Done | Red tests (`10550bc`), the split-all report (`007dc68`), the promotion and its test ground (`c682e9b`), and the runbook and docstring (`e5a0e5e`). The criterion passes (below). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: `config/promoted.yaml` pins card.select and card.markup 1.1.0 on complex_reasoning; CardSelector's constants match; v1-e09-t04's manifest tests pass; a test shows a default CardSelector cuts with 1.1.0 and the selection snap applies | PASS | **Red** at `10550bc`, against the 1.0.0 pins and constants: `hard_stop.py 115 … pytest -n 0 packages/debate_core/tests/integrations/models/test_promotion_manifest.py packages/debate_core/tests/evidence/test_word_edges.py` → 2 failed, 65 passed. Each failed for its reason: the pins compared as 1.0.0 (pytest shows `assert {'card.select...air': '1.0.0'} == {'card.select...air': '1.0.0'}`, truncated), and the calls went out as `[('card.selec...up', '1.0.0')] == [('card.selec...up', '1.1.0')]`. **Green:** `test_card_select_and_card_markup_1_1_0_are_promoted_and_the_rest_of_the_card_class_is_unchanged` and `test_a_selector_built_with_no_versions_cuts_with_1_1_0_and_snaps_the_selection` pass. In the second, a passage answered as P1 8–21 is cut as 6–24, and the markup call is asked about 6–24. All of `test_promotion_manifest.py` passes, including `test_every_call_site_sends_the_version_the_manifest_promotes[card.select-1.1.0 / card.markup-1.1.0]`. |
| ac2: complex_reasoning's golden_evaluation names a committed 1.1.0 report, and `scripts/compare_evals.py gate` passes this branch against main locally, its table in the report | PASS | `golden_evaluation.report` is `tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json`, committed in `007dc68`. `git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main` then `uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD` → exit 0, "Prompt promotion: pass", "Candidate: … matched", and "main has no promoted state … this promotion sets the baseline". The table is under *The gate, run locally*. No recording was needed, so there is no operator block. |
| ac3: every committed card-span baseline still replays as recorded | PASS | `uv run scripts/run_card_span_eval.py --as-recorded <report> [--cassettes <round root>] --detail <scratch>` for all six committed reports. Each printed "this replay reproduces <report>" and exited 0: the Haiku 1.0.0 baseline (67 calls, 8 repairs), the Sonnet 1.0.0 baseline (70, 10), 1.1.0 `__dev` (46, 6), 1.1.0 `__held-out` (26, 6), 1.1.0 split `all` (72, 12) and 1.2.0 `__dev` (49, 9). `shasum -c` of every committed `.json`, taken before the replays → 6 OK. |
| Node `promote-1-1-0`: Promotion manifest and card-span tests pass | PASS | `hard_stop.py 115 uv run pytest packages/debate_core/tests/integrations/models tests/evals/card_spans` → 740 passed in 7.05 s. |

### The gate, run locally

**Against main** (the criterion). `origin/main` is `3f82761`, with no `config/promoted.yaml`, so the
first-promotion path applies. The gated rules:

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | - | 0.000 |  | <= 0 | pass |
| unsupported cards (run) | all | overall | - | 0 |  | = 0 | pass |
| unsupported cards | all | overall | - | 0 |  | = 0 | pass |
| unsupported cards | dev | overall | - | 0 |  | = 0 | pass |
| unsupported cards | held-out | overall | - | 0 |  | = 0 | pass |
| refused cards | all | overall | - | 0 |  | no baseline |  |
| selection_f1 | held-out | overall | - | 0.535 |  | no baseline |  |
| underline_recall | held-out | overall | - | 0.421 |  | no baseline |  |
| selection_f1 | all | Policy | - | 0.570 |  | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | - | 0.391 |  | floor 0.31 (macro) | pass |
| selection_f1 | all | LD | - | 0.580 |  | floor 0.29 (macro) | pass |
| underline_recall | all | LD | - | 0.320 |  | floor 0.18 (macro) | pass |
| selection_f1 | all | PF | - | 0.459 |  | floor 0.28 (macro) | pass |
| underline_recall | all | PF | - | 0.472 |  | floor 0.25 (macro) | pass |

The same run also listed:
* `deep_audit` and `high_volume`'s model moves, gated by name only, because main still routes the
  5.5 placeholders;
* "main has no `config/eval_thresholds.yaml`; the head's thresholds are introduced and used".

**Against dev's 1.0.0 promoted state** (for information, so that the relative rules run):
`uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/dev --head-ref HEAD`, with
`origin/dev` at `24a077e` → exit 0. The thresholds are dev's, and the baseline is the Sonnet 4.6
1.0.0 report:

| Metric | Split | Group | Baseline | Candidate | Change | Rule | Result |
|---|---|---|---|---|---|---|---|
| unsupported_text_rate | all | overall | 0.000 | 0.000 | +0.000 | <= 0 | pass |
| unsupported cards (run) | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | all | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | dev | overall | 0 | 0 | +0 | = 0 | pass |
| unsupported cards | held-out | overall | 0 | 0 | +0 | = 0 | pass |
| refused cards | all | overall | 0 | 0 | +0 | may not rise | pass |
| selection_f1 | held-out | overall | 0.321 | 0.535 | +0.214 | drop <= 0.020 (macro) | pass |
| underline_recall | held-out | overall | 0.286 | 0.421 | +0.135 | drop <= 0.020 (macro) | pass |
| selection_f1 | all | Policy | 0.371 | 0.570 | +0.199 | floor 0.32 (macro) | pass |
| underline_recall | all | Policy | 0.361 | 0.391 | +0.030 | floor 0.31 (macro) | pass |
| selection_f1 | all | LD | 0.348 | 0.580 | +0.232 | floor 0.29 (macro) | pass |
| underline_recall | all | LD | 0.232 | 0.320 | +0.088 | floor 0.18 (macro) | pass |
| selection_f1 | all | PF | 0.337 | 0.459 | +0.122 | floor 0.28 (macro) | pass |
| underline_recall | all | PF | 0.300 | 0.472 | +0.172 | floor 0.25 (macro) | pass |

**Shown, not gated, from the same run.** Of the 51 rows, 34 rose and 17 fell. All the F1 and
read-text completeness rows rose. Of the 17 that fell, 16 are precision rows and one is a recall row:

| Row (metric, split, group) | 1.0.0 | 1.1.0 | Change |
|---|---|---|---|
| underline_precision, held-out, Policy | 0.654 | 0.305 | -0.349 |
| selection_precision, held-out, Policy | 1.000 | 0.743 | -0.257 |
| underline_precision, all, Policy | 0.615 | 0.457 | -0.158 |
| selection_precision, all, Policy | 0.929 | 0.777 | -0.152 |
| selection_precision, dev, Policy | 0.901 | 0.791 | -0.110 |
| underline_precision, held-out, overall | 0.531 | 0.436 | -0.096 |
| underline_precision, dev, Policy | 0.599 | 0.517 | -0.082 |
| selection_precision, dev, PF | 0.648 | 0.566 | -0.081 |
| selection_precision, all, PF | 0.743 | 0.675 | -0.068 |
| underline_precision, held-out, PF | 0.659 | 0.597 | -0.062 |
| selection_precision, held-out, overall | 0.779 | 0.731 | -0.048 |
| selection_precision, held-out, PF | 0.914 | 0.870 | -0.043 |
| selection_precision, all, overall | 0.766 | 0.730 | -0.037 |
| selection_precision, dev, overall | 0.760 | 0.729 | -0.031 |
| underline_precision, all, overall | 0.431 | 0.401 | -0.030 |
| underline_precision, all, PF | 0.407 | 0.391 | -0.016 |
| underline_recall, dev, Policy | 0.412 | 0.404 | -0.008 |

This is v1-e09-t09's finding: a much wider cut, with markup less exact inside it. Policy loses the
most precision.

### The other checks

| Check | Result |
|---|---|
| The card-reaching tests changed or reached by hand (`packages/debate_core/tests/evidence`; `application/test_card_service*.py`, `test_export_service.py`, `test_batch_cut_service.py`, `test_export_docx.py`, `test_verify_docx.py`; `integrations/models`; the CLI's cut, daily, search and verify tests; `tests/smoke/test_cut_smoke.py`, `test_daily_smoke.py`, `test_search_smoke.py`, `test_cli_smoke.py`; `tests/integration`; `tests/evals/card_spans`), `-m 'not slow'` | 3185 passed in 50.5 s |
| Their slow tests, `-m slow` | 12 passed |
| The always-run list (`tests/architecture`, `tests/specs`, the CLI's `test_app.py`, `test_help_rendering.py` and `test_container_factories.py`) | 380 passed |
| `uv run scripts/affected_tests.py --run --slow` under `hard_stop.py 115` | 309 of 813 files chosen. Stopped at its limit at 37 %, with 3670 passed, 2 xfailed and no failure. It is over the two minutes, so it is left to the pull request's `ci`, which runs the same set (working agreement 10). |
| `uv run --frozen pyright` (the whole project, as CI) | 0 errors |
| `ruff format --check .`, `ruff check .` | clean |
| `lint-imports`; `check_thin_handlers.py` | 20 contracts kept; 76 handlers within 25 statements |
| `check_command_blocks.py`, `check_links.py`, `docs_index.py --check-descriptions` | OK |
| `uv run scripts/validate_specs.py` | OK: 700 files, 41 epics, 637 tasks, 22 releases |

## Files changed

* **The promotion:** `config/promoted.yaml` (the two pins and the golden report) and
  `debate_core/application/card_selection.py` (the two constants and three docstrings).
* **The candidate's report:**
  `tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.{json,md}`,
  the split-all replay. Every string value in it is an ID, enum, digest, version or date. The check
  listed each key path's values (`case_ids`, `event`, `need_alignment`, `source_type`, `split`,
  `format`, the prompt ids, versions and digests, the route, and `run`).
* **New tests:** `test_promotion_manifest.py` (the promoted pins, the unchanged repair pin, model and
  `max_tokens`, and the named report) and `test_word_edges.py` (a default selector cuts with 1.1.0 and
  snaps).
* **The test ground follows what `cut` runs:**
  * `tests/fixtures/model_outputs/card.{select,markup}/`: the four fixtures, re-keyed at 1.1.0 through
    `FixtureDirectory`. Each is a rename plus its one `prompt_version` line. The answers are
    unchanged, and the snap leaves their selections where they were, so the markup fixtures' keys
    matched without edits;
  * the card tests that pin a version string by hand now say 1.1.0: `test_card_service.py`,
    `test_export_service.py`, `test_prompt_registry.py`, and `test_cut_command.py`'s refusal message;
  * the two key-prefix lookups of the news-article fixture moved from `8ad9c020*` to `8b97ab1d*`
    (`test_card_service_e2e.py`, `test_cut_command.py`);
  * `test_selection_contract.py`'s round trip cuts each router at the version its committed answers
    are for. The fake fixture is at 1.1.0; the committed cassettes stay at 1.0.0, because they are a
    recording and are not rewritten by hand;
  * `test_export_service.py`'s three `TODAYS_RENDER_SHA256` values were measured again. The bytes
    were rendered twice, from a `git archive` of `007dc68` (1.0.0, which reproduced the old digests)
    and from this branch. Unzipped, the only differences are the embedded manifest's four
    `prompt_version` values and the datastore item id, which `docx_manifest_part.py` derives from
    the manifest's digest. `document.xml` and every other part are byte-identical;
  * `test_promotion_manifest.py`'s golden-report test accepts a report that records `model.repair`
    at its pin, as the gate's match rule does. The 1.0.0 report did not record it;
  * `tests/evals/card_spans/`: the invented world records at `PINNED_VERSIONS` (the constants) by
    default. The tests that model the 1.0.0 baselines build it at `BASELINE_VERSIONS` and name 1.0.0.
    `COMMITTED_BASELINES` adds the 1.1.0 split-all report. The hand-worked counts are unchanged: the
    LD card's answer is on word edges, so the snap moves nothing.
* **Docs:** `docs/runbooks/prompt-promotion.md` explains that a candidate recorded split by split into
  one root needs only a split-all replay, with the command. `scripts/run_card_span_eval.py`'s docstring
  names the 1.1.0 report's `--as-recorded` command.

## Deviations from the spec

1. **Two paths outside `constraints.packages`.**
   * `tests/fixtures/model_outputs/` (4 renamed fixture files);
   * `packages/debate_cli/tests/test_cut_command.py` (2 lines).

   **Why.** The spec requires the constants to move. With only the constants changed, 198 tests
   failed or errored:
   * 31 failed and 10 errored in `debate_core`'s card and export tests;
   * 43 failed and 114 errored in the CLI's cut and verify tests and the DOCX tests.

   (`tests/smoke/test_cut_smoke.py` was first run later, with both fixture versions present: 3 failed
   and 3 errored, because its helper planted 4 cassettes instead of 2. That is why the fixtures were
   replaced rather than duplicated.)

   Every one was `MissingFixtureError` for `card.select@1.1.0`, or an assertion that pins "1.0.0".
   `cut` builds its selector in the container, so no test world can keep 1.0.0 short of a new seam in
   production code. Re-keying the fixtures is the smallest change. With that done,
   `tests/smoke/test_cut_smoke.py` passes unchanged.

   **Ruling needed.** `constraints.packages` should gain `tests/fixtures/model_outputs` and
   `packages/debate_cli/tests`. The relay block below asks for it.
2. **The report came from a replay, which the spec's two cases did not name.** The spec said: use
   committed reports alone, or hand over a recording. Committed reports alone fail the match rule
   (`run.split is 'dev': the gate needs a report of split all`). A replay of `all` from t09's root
   makes no call and reproduces both committed per-split reports card for card. So neither a
   recording nor an operator block was needed. ac2 passes as written.

## Decisions and assumptions

* **The replay is a session's step.** Like t09's `--as-recorded` checks, it reads the operator's
  local snapshots and cassettes offline and prints counts only. Its local detail went to the
  session's scratch folder, not `~/.debate-intelligence/golden-eval/`, so the coach's review folders
  were not rewritten.
* **The fixtures were replaced, not duplicated.** Keeping the 1.0.0 copies beside the 1.1.0 ones
  doubled what `test_cut_smoke.py` plants (4 cassettes against 2), and no test needs the 1.0.0 fake
  answers any longer.
* **Expected values stay literal** (working agreement 6). Hand-written expectations say "1.1.0". Only
  the invented eval world derives its default from the constants, so the next promotion does not
  rename every stem.

## Questions for the PM

Paste-ready for the PM:

```text
v1-e09-t11 (card prompts 1.1.0 promoted) is complete; every criterion passed. One ruling, two FYIs.

RULING: constraints.packages
Fact: the fake-router card fixtures are keyed on the prompt version, and the container builds a default
CardSelector. Moving CARD_SELECT_VERSION/CARD_MARKUP_VERSION to 1.1.0 (as the spec requires) left 198
cut/verify/export/DOCX tests with no answer (MissingFixtureError card.select@1.1.0) or pinning "1.0.0".
The branch re-keys the 4 fixture files under tests/fixtures/model_outputs/ (same answers; a rename plus one
prompt_version line each) and changes 2 lines in packages/debate_cli/tests/test_cut_command.py. Neither path
is in the spec's packages.

Options:
  A (recommended) Amend constraints.packages to add tests/fixtures/model_outputs and packages/debate_cli/tests.
    Every criterion passes as written; CI's affected set runs the moved tests.
  B Refuse the two paths. The promotion then cannot pass CI: no test world can keep 1.0.0 while the
    container builds the default selector, short of a new seam in production code (a larger change).
Why A: the edits are mechanical, the minimum the spec's own constant move forces, and documented
per file in the report (the export digests were re-measured and diffed: only the embedded manifest's
prompt_version values and its digest-derived item id changed).

FYI 1: main has no promoted state (origin/main 3f82761 has no config/promoted.yaml). On the dev -> main
pull request, 1.1.0 takes the first-promotion path: absolute rules only, no held-out 2-point or refusal
comparison. Locally the gate also passes against origin/dev's 1.0.0 state on every rule (held-out macro
selection F1 0.321 -> 0.535, underline recall 0.286 -> 0.421, 0 refused). If the 2-point rule must run in
CI before 1.1.0 reaches main, that needs a promotion of dev's 1.0.0 state first.

FYI 2: no recording. The gate needs a split-all report; t09's 1.1.0 root holds both splits' answers, so a
split-all replay (no model call) made it, reproducing the committed __dev and __held-out reports card for
card. The runbook now says so.

Reply: "A" or "B" (and, optionally, whether FYI 1 needs a task).
```

## Operator follow-ups

None. No recording, no AWS call and no setting change was needed.

## Follow-up work

* **A promotion before the 2-point rule can bite** (FYI 1 above). While main has no
  `config/promoted.yaml`, every card promotion into main is gated by the absolute rules only. That is
  E09's, if the PM wants the relative comparison in CI for this promotion.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-10

**Notes:**

Accepted, phase `Succeeded`, plain `scripts/task pr`, once the spec's packages amendment is committed
(see below). I read the branch against `origin/dev` (23 files, clean worktree) as well as the report.

1. **The promotion is exactly what was asked.** Both pins and both constants are at 1.1.0, model.repair
   stays 1.0.0, and the model and max_tokens are unchanged. 1.2.0 is not touched, and no prompt text or
   threshold changed.
2. **The packages ruling: A.** Re-keying the four fake-router fixtures and changing the two lines in
   `test_cut_command.py` are the minimum the constant move forces. The only digest change is the
   embedded manifest's prompt_version and its id. The PM amends `constraints.packages` to add
   `tests/fixtures/model_outputs` and `packages/debate_cli/tests`, and the session commits that
   amendment to the spec.
3. **No recording, which is the best outcome.** The split-all replay from t09's own root reproduces the
   committed per-split reports card for card. The runbook now records the method.
4. **FYI 1 needs no task.** main has no `promoted.yaml`, so the next dev → main promotion takes the
   first-promotion path by design (v1-e09-t04, ruling 4). The local gate against dev's 1.0.0 state
   passes every rule, the 2-point held-out rule included (F1 0.321 to 0.535), and that is the
   comparison that matters. It is recorded here instead of being re-run in CI.
5. **v1-e09-t10 follows this task.** It rebases onto this one and repoints `golden_evaluation` at its
   replayed 1.1.0 report (PM ruling to t10, 2026-12-10).

