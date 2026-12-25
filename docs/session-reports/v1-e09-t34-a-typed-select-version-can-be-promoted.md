# Session report: v1-e09-t34-a-typed-select-version-can-be-promoted

| | |
|---|---|
| Task | `v1-e09-t34-a-typed-select-version-can-be-promoted` — A typed card.select version can be promoted to prod beside the untyped one |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t34-a-typed-select-version-can-be-promoted.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t34-a-typed-select-version-can-be-promoted.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t34-a-typed-select-version-can-be-promoted` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**A typed `card.select` version can now be pinned beside the untyped one, and nothing is pinned.** Prod cuts exactly as
before. All five criteria pass, and so does the affected set, run after the sync with `v1-e09-t43` and `v1-e09-t41`
([results](#after-the-sync-with-v1-e09-t43-and-v1-e09-t41)). The branch is now on dev at `073baa9`.

What the PM should know:

* **Dev changes in one way** (ruling 6). A kritik cut in dev now selects with 1.2.0, where it selected with 1.4.0. The
  model is sent the same text. Only the version recorded with the card differs.
* **`MANIFEST_FORMAT` stays 1** (ruling 1). No released build misreads the new keys in silence:
  [what each does](#what-a-released-build-does-with-the-new-keys).
* **The gate refuses a first typed pin today,** because main's baseline is on golden set version 1. The
  [runbook](../runbooks/prompt-promotion.md#promoting-a-typed-cardselect-version) gives the order.
* **For `v1-e42-t11`:** [`card.select` 1.1.1](#the-lead-option-for-v1-e42-t11-cardselect-111) is written up below.

## What was built

| Part | What it does now |
|---|---|
| The manifest | Reads `typed_prompts` and `golden_evaluation.typed_report`. It refuses a typed pin that is not released, reads no card type, is not beside an untyped pin of the same prompt, or has no report |
| `card_selection.py` | `CARD_SELECT_TYPED_VERSION`, `None` today and tied to the pin by a test. `guided_card_types` reads from a version's own text which types it guides. `offered_card_types` is what the page and the worker both ask |
| The CLI | Dev's setting when it is set, otherwise the constant. Prod still refuses the setting |
| The cut worker | Selects with the constant and offers the same types. It offers none today, as before |
| The gate | Judges each pin on its own report, under main's thresholds. The summary gives each its own verdict |
| The harness | `--no-card-types` cuts with no type at a version that reads one. The report says so and is named `__no-types` |

* **Kritik needs no change here later.** A test pins a made-up later version with a kritik paragraph, and a kritik cut
  then selects with it.
* **The gate also counts the golden set's cases by type** and says that no other type is measured. Today: answers 9,
  impact 8, link 6, internal link 5, uniqueness 3. Kritik has none.

### What a released build does with the new keys

| Reader | Today's manifest | A manifest with a typed pin |
|---|---|---|
| `v1.0.0` | Has no manifest reader | The same |
| `origin/main` and `v1.1.0-dev.597`, their own code run on both files | Read, `card.select` 1.1.0 | Refused, naming `typed_prompts` and `typed_report` |
| An older checkout's `compare_evals.py` | Read | Ignores the keys. It ignores `format` too, so a new number would not help. CI always runs the head's script |

### The lead option for `v1-e42-t11`: `card.select` 1.1.1

**1.1.1 is 1.1.0's text plus 1.4.0's one-passage rule,** "cut the card as one continuous passage of whole paragraphs".
Its number is below 1.4.0, so it is sent no type and today's harness measures it as it is.

| `card.select` | Model | Cards | Cut as several passages | Grew by over 3,000 characters |
|---|---|---|---|---|
| 1.1.0 | Sonnet 4.6, prod's | 30 | 16 | 8 |
| 1.1.0 | Sonnet 4.6 | 20 (dev split) | 9 | 5 |
| 1.2.0 | Sonnet 4.6 | the same 20 | 8 | 4 |
| 1.4.0 with types | Sonnet 5.5 and 5.6 | all 12 reports | 0 | 0 |

* **Why not 1.2.0:** on prod's model it cut almost as many cards in pieces. It also scored lower: selection F1 0.458
  against 0.515 on those 20 cards.
* **Why not a typed pin:** a web cut with no type chosen would stay on 1.1.0.
* **What is not known:** nobody has measured the rule on Sonnet 4.6.

**The recordings,** all on Sonnet 4.6 with prod's routing file, from a checkout that has `v1-e09-t43`. The costs are
estimates from the 1.1.0 report ($2.04 for 30 cards, $0.99 for the dev split). Joined cuts are longer, so they may cost
somewhat more.

| Recording | About |
|---|---|
| 1.1.0 on golden set version 2, main's new baseline | $2 |
| 1.1.1 on the dev split | $1 |
| 1.1.1 on held-out, once, only if no dev card has several passages | $1 |

**How it reaches each place:**

1. 1.1.1 is released on dev without being pinned, and the recordings are made. `v1-e09-t39` stays on hold until then,
   because it would make a golden set version 3.
2. A baseline-only promotion carries the version 2 baseline and the PM's floors to main. It needs `coach-approved`,
   because new files under `prompts/card/` travel with the floors.
3. One pull request into dev then changes the pin and `CARD_SELECT_VERSION`. **The dev worker** has 1.1.1 at its next
   deploy.
4. The next promotion takes it through the gate to main. **The prod worker** has it at its next deploy from main, and
   **the coach's prod CLI** at its next stable release. The CLI needs nothing else: `find`, `daily --auto-cut` and a
   `cut` with no type use the same pin.

**If 1.1.1 still cuts several passages or fails the gate,** `v1-e42-t11` goes back to the PM. A limit that refuses a card
is ruled out.

**Filed since, by the PM on 2026-12-25:** `v1-e09-t48` records and promotes the baseline. `v1-e09-t49` releases 1.1.1,
records it once with `card.markup` 2.0.0, and pins both if they pass and the PM and the coach agree. `v1-e42-t11` then
deploys the worker with it and records nothing.

### What `v1-e09-t35` decided for this

It merged on 2026-12-24 ([ADR-0023](../adr/0023-which-provider-runs-the-card-prompts-in-prod.md)).

* **The model a typed report is recorded on:** Sonnet 4.6 on Bedrock. Web cutting stays there, and so does the CLI until
  a candidate on another model passes the gate. Every 1.4.0 report ran on Sonnet 5.5 or 5.6, so a typed pin needs a new
  recording, about $2.
* **One set of pins today.** This task builds one, for the CLI and the web. Before the CLI's route leaves Bedrock, the web
  gets its own routing file and its own pins, and the gate checks both (`v1-e42-t12`).
* **`card.markup` 2.0.0 is measured with `card.select` 1.1.1.** The same recordings serve `v1-e42-t11`
  ([the order](../runbooks/prompt-promotion.md#the-next-card-promotions-in-order)).

## The ruled proposal

The PM ruled on 2026-12-24, before any code. The proposal is in this file at commit `5f821b2`, which is `f960fbe` since
the rebase. The rulings:

| # | Ruling | Where it is |
|---|---|---|
| 1 | Two optional keys, format 1, and a test on an older reader | `promotion_manifest.py`; the table above |
| 2 | A second constant; prod keeps refusing the setting | `card_selection.py`, the CLI's `container.py` |
| 3 | Four evidence rules; one golden set version on both sides | `compare_evals.py`; the runbook says what comes first |
| 4 | A verdict for each pin | The gate's summary |
| 5 | `cut --type` and `search --auto-cut`; types read from the prompt | `guided_card_types`, `offered_card_types` |
| 6 | Kritik uses the untyped pin | `CardSelector` |
| 7 | 1.1.1 is written here for `v1-e42-t11`; no task is filed | Above |
| 8 | `debate_workers` joins the packages | The spec, commit `e94a13f` |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-typed-select-version-can-be-promoted` | Done | Its command: 1,119 passed after the sync, 1,114 before it |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on before any code | PASS | Proposal `f960fbe`, the rulings of 2026-12-24, then the first code commit `8d46eb6` |
| ac2: the manifest, its check and the gate accept a typed pin with the ruled evidence and refuse one without; earlier gate tests unchanged | PASS | `pytest tests/scripts packages/debate_core/tests -k "promotion or gate or manifest or typed"` → 1,119 passed. Red first: [below](#shown-failing-first). `git diff` of the earlier gate tests is one docstring |
| ac3: a prod cut of a known type uses the typed pin and any other does not; prod is unchanged with the committed manifest | PASS | `test_a_prod_cut_of_a_known_type_selects_with_the_manifest_s_typed_pin_and_any_other_does_not`, in `DEBATE_ENV=prod`. The gate: [below](#the-gate-read-back) |
| ac4: the docstring in `tests/scripts/test_compare_evals.py` | PASS | It says the gate matches a hybrid since `v1-e09-t30`, and gives the two reasons this report still fails the match. The test's code is unchanged |
| ac5: ADR-0021 (7) and the runbook | PASS | (7) 3 and 4, and the runbook's [typed section](../runbooks/prompt-promotion.md#promoting-a-typed-cardselect-version). `check_links.py` and `check_command_blocks.py` → OK |

### The gate, read back

`uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD`, before the sync, twice, as main
moved during the session. The answer after the sync is [below](#after-the-sync-with-v1-e09-t43-and-v1-e09-t41).

* **Against `8803d27`,** before the v1.1.0 promotion: exit 0, "Card selection's promoted state is unchanged: nothing to
  compare", with the note that main's baseline is of version 1.
* **Against `f325570`,** after it: exit 0, "No prompt or model change".

**With no typed pin the summary is unchanged.** The earlier gate tests make 117 gate calls. I ran each through this
script and through the one before this task: verdict and summary were identical every time.

### Shown failing first

* **The manifest, the selector, the CLI and the worker:** 15 failed against a skeleton that refused nothing.
* **The gate:** 18 of 19 failed against the unchanged script. It answered a typed pin with "nothing to compare" and
  passed. The nineteenth is a report cut without types, which the old gate accepts too.
* **The harness option:** 1 failed, with the option accepted and doing nothing.
* **Fifteen planted breaks, all caught.** One survived at first: a typed report written over main's, under the same name,
  when the markup changes. The test now covers it.

### Other checks

`ruff check` and `ruff format --check` are clean. Whole-project `pyright` has 0 errors. `lint-imports` keeps 24 contracts.
`check_thin_handlers.py` and `validate_specs.py` pass. All of these ran again after the sync.

**Not run, left to CI:** `tests/smoke`, `bucket_mode`, and the few slow tests the affected run leaves out (the affected
set's own planted breaks, LibreOffice opening a document, and two that need the Lambda image). They must be green on the
pull request before the merge. I changed no file among them.

## Files changed

* **Code:** `card_selection.py`, `card_type_choice.py`, `structured_output.py`, `cut_jobs/runner.py` and
  `promotion_manifest.py` in `debate_core`; `container.py` in `debate_cli` and in `debate_workers`;
  `scripts/compare_evals.py`, `scripts/run_card_span_eval.py`, `tests/evals/card_spans/report.py`.
* **Tests:** `tests/scripts/test_compare_evals_typed_select.py` is new; seven test files changed.
* **Documents:** ADR-0021 (7), the prompt-promotion runbook, this report, and the spec's packages.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 33 | 2 | 2.0 |

It is over 25 because each refusal is its own case. The 19 gate cases take 0.03 s together. The two removed are the
kritik cases of the tests that expected the typed version. Five other kritik cases now expect the untyped one.

## Deviations from the spec

* `debate_workers` and its tests were added to the packages, by ruling 8.

## Decisions and assumptions

* **A cut follows the constant, not the YAML file,** as every call site does. The prod test sets the constant from its
  fixture manifest, and another test ties the two.
* **A type counts as guided when its text differs from the text sent with no type.** A version with an unmeasured kritik
  paragraph would therefore be used for kritik once it is pinned. The gate's count of cases by type is what shows that
  nothing measured it.
* **The passage counts** are `v1-e09-t43`'s, from its report.

## Operator follow-ups

1. After the PM's verdict, open the pull request with `scripts/task pr`, and merge it once CI is green, `tests/smoke` and
   `bucket_mode` included. Nothing is deployed, recorded or pinned for this task.

## Follow-up work

* **`v1-e42-t04`:** the tub's image has to hold `prompts/` before a typed version is pinned, because the page reads the
  types on offer from it. `scripts/tub_cut_deploy.sh` ships that folder for the worker; `scripts/tub_deploy.sh` does not.
  The PM added this to that task's spec on 2026-12-25.
* **The first typed pin's pull request** should also reword two texts in `settings.py`. They say that prod selects with
  one version "whatever the card's type". That is true until then.

## After the sync with `v1-e09-t43` and `v1-e09-t41`

Rebased with `scripts/task sync` on 2026-12-25, onto `7d41997`: `v1-e09-t43`, `v1-e09-t41`, `v1-e09-t35`, `v1-e39-t36`,
`v1-e09-t26` and policy 1.26.

**Three conflicts, and both sides were kept in each:**

| File | Kept |
|---|---|
| `test_cut_command.py` | Both imports, dev's first |
| `test_cut_job_worker.py` | Both tests, `v1-e09-t43`'s first |
| `prompt-promotion.md` | Both sections whole, dev's "The next card promotions, in order" first |

**The files that merged by themselves are right.** A selection picks its version, then joins its passages, then moves to
paragraph edges. `CARD_SELECT_TYPED_VERSION` is `None`, and the entries for `card.markup` 2.2.0 are there.
`config/promoted.yaml`, `config/model_routing.prod.yaml` and `config/eval_thresholds.yaml` are the same as on dev.

**A second, clean sync.** The PM batch of 2026-12-25 and the roadmap refresh after it (`073baa9`) reached dev after the
first sync. They hold documents and specs only, and no commit here changed when they were taken in. The affected set, the
type check and the lint ran before them, on the first sync's tree. After them I ran the gate, the document and spec checks, and the 12 test files that name those documents or specs: 543 passed.

**The gate,** against main at `f325570`: exit 0, "Card selection's promoted state is unchanged: nothing to compare", with
the note that main's baseline is of version 1 and the head's set is version 2.

| Tests | Result |
|---|---|
| The affected set, once, `--slow` | 11,991 passed, and 12 slow tests passed. About 5.5 minutes, not stopped |
| The node's command | 1,119 passed |
| `test_cut_command.py`, `test_search_command.py`, `test_cut_job_worker.py`, `test_cut_job_parity.py` | 291 passed |
| `tests/evals/card_spans` | 621 passed |

The node's command ran in two parts, `tests/scripts` (337) and `debate_core` (782). As one command it was stopped at 115
seconds with no failure, because the Mac was busy with another session's type check.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:** Accepted as complete. The code and tests were read on the branch, before and after the sync. No test was run for this review.

* **ac1 to ac5 pass, and the Goal is Succeeded.** The eight rulings of 2026-12-24 are in the code as listed.
* **Nothing is pinned, and prod cuts as before.** `CARD_SELECT_TYPED_VERSION` is `None`. No prompt, pin, route or threshold differs from dev's.
* **One change in dev:** a kritik cut now records `card.select` 1.2.0 where it recorded 1.4.0. The model is sent the same text.
* **The sync is right.** Each commit was compared with itself before the rebase, and only the lines around the changes differ. All three conflicts keep both sides. A selection picks its version, then joins its passages, then moves to paragraph edges.
* **No limit refuses a card.** The earlier fallback, a limit in the worker, is gone from this report.
* **No gate assertion was weakened.** The two removed kritik cases, and the five that now expect the untyped version, follow ruling 6.
* **What the gate does not do:** it counts the golden cards of each type, but it does not refuse a typed version that guides a type with no golden card. `v1-e09-t47` adds that, and no version that guides kritik is pinned before it.
* **A date to correct:** `v1-e09-t35` was ruled on 2026-12-24 and merged on 2026-12-25, not on the 24th.
* **Not checked:** the test results, the gate runs and the planted breaks are the report's. The pull request's `ci` must be green, `tests/smoke` and `bucket_mode` included.
* **Merge order:** before `v1-e09-t24`.
