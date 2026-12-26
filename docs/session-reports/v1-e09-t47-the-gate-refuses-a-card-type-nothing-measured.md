# Session report: v1-e09-t47-the-gate-refuses-a-card-type-nothing-measured

| | |
|---|---|
| Task | `v1-e09-t47-the-gate-refuses-a-card-type-nothing-measured` — The promotion gate refuses a typed pin that guides a card type with no golden case |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t47-the-gate-refuses-a-card-type-nothing-measured.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t47-the-gate-refuses-a-card-type-nothing-measured.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t47-the-gate-refuses-a-card-type-nothing-measured` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The promotion gate now refuses the two reports it used to let through.** One is a typed `card.select` pin whose version guides a card type its own report never scored. The other is a named card report made with the whole-sentence step while prod runs without it, or the other way round. The `coach-approved` label clears neither.

**Today's promotion passes as before.** The gate's summary on this branch against `origin/main` is byte for byte what it was before the change. No pin, prompt, golden card, committed report, threshold or prod setting changed, and no model was called.

**One thing needs the PM's ruling:** [a repository with no card prompt files at all](#for-the-pm-to-rule-on) is reported as unchecked, not refused.

## What was built

| Part | What it does |
|---|---|
| `guided_types` | Reads which types a version guides from its own text. The script cannot render a template, so it reads the template's `if` tests a second time. A test ties it to `guided_card_types` on every committed version that reads a type, and on six made-up ones |
| The type refusal | Compares those types with the golden cases the typed pin's own report scored. A refused card, a card with no score and a card outside the split file do not count |
| `prod_whole_sentences` | Reads `config/profiles/prod.toml`, or the default when the file does not name the setting. A test ties it to `load_settings` for prod, with the committed file and with an empty one |
| The step refusal | Compares `run.whole_sentences` with that setting, for the untyped report and the typed one. No field means made without the step |

* **Both are checked on every pull request into `main`,** also when the diff touches no path the gate reads. Turning the setting on in `prod.toml` changes no such path, so the gate would otherwise have passed it.
* **A type the check cannot list is a refusal.** That covers a version that tests the type in a way the script does not read, one that guides types it does not name, and one with no file.
* **No card type is named in the check.**
* **`v1-e09-t62`'s note on long explanations is still a note.**

What it says on the committed files, with a typed pin laid over them in memory only:

| Typed pin | Report | Type refusal |
|---|---|---|
| 1.4.0 | A committed 1.4.0 report of all 30 cards | None |
| 1.5.0 | The same report | Refused: kritik |
| 1.5.0 | `v1-e09-t24`'s own kritik report | Refused: all six types, because none of its cards is in the golden set |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-gate-refuses-a-card-type-nothing-me` | Done | `uv run pytest tests/scripts -k compare_evals` → 267 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a typed pin that guides a type with no scored case in its report is refused, naming both; one whose every type has a case passes; a made-up version that guides kritik, with and without the label | PASS | `pytest tests/scripts/test_compare_evals_unmeasured_reports.py` → 49 passed. The made-up version is `card.select` 9.0.0. [Shown failing first](#shown-failing-first) |
| ac2: with no typed pin, and apart from ac4, verdict and summary unchanged; earlier gate tests not edited | PASS | The three earlier files are unedited and pass (218 tests). Every gate call in the two with no typed pin, 133 of them, was run through the old script and the new: verdict and summary identical each time |
| ac3: the runbook and ADR-0021 (7) state the rule and what clears it | PASS | Runbook, "What the check does" step 9, with pointers from the typed and label sections. ADR-0021 (7), point 7. `check_links.py` and `check_command_blocks.py` → OK |
| ac4: a report made with the step is refused while prod has it off, one made without it where the setting is on, and a match passes; with and without the label; no field reads as without | PASS | The same file: ten refusals (five cases, with and without the label) and four passes. Today's named report passes: [below](#the-gate-on-this-branch) |
| Node: Unmeasured card types checks pass | PASS | `uv run pytest tests/scripts -k compare_evals` → 267 passed |

### The gate on this branch

`uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD`, against `d769ba4`: **exit 0, "Prompt promotion: pass"**. `diff` with the summary taken before any code: no difference.

* **Named report:** `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2__explanations-shortened.json`, matched, against `main`'s 1.1.0 and 1.1.0 baseline.
* **Held-out:** selection F1 0.688 → 0.743, underlining recall 0.425 → 0.610. No refused card, no unsupported text, every floor met.

### Shown failing first

The tests were written first and run against a skeleton that refused nothing: **41 failed and 8 passed.** The eight are the cases that must go on passing. The tests were then committed alone (`5c96c89`), before the code (`361d5d0`).

**Twenty planted breaks, all caught.** Among them: a refused card counted, the untyped report read in place of the typed one, only one direction of the step refused, the label clearing a refusal, and an unrelated diff let through.

### Other checks

| Check | Result |
|---|---|
| The affected set, once, `--slow` | 113 test files, 3,663 passed in 208 s. The slow run selected no test |
| `ruff check`, `ruff format --check`, whole-project `pyright` | Clean, 0 errors |
| `lint-imports` | 24 contracts kept |
| `validate_specs.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions` | OK |

**Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed. They must be green on the pull request before the merge.

## Files changed

* **The gate:** `scripts/compare_evals.py`. It still imports PyYAML and the standard library only.
* **Tests:** `tests/scripts/test_compare_evals_unmeasured_reports.py`, new.
* **Documents:** `docs/runbooks/prompt-promotion.md`, ADR-0021 (7), this report and the task's phase.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 49 | 0 | 0.9 |

It is over 25 because each way a report can fail to measure prod is its own case, several with and without the label. They come from 16 test functions.

## Deviations from the spec

* **The no-prompt-files case below** passes with a line in the summary, where the rest of the check refuses what it cannot read.

### For the PM to rule on

**What should the gate do when the repository holds no file under `prompts/card` at all?** The earlier typed tests' invented repository is like that, and several of them expect a pass. A refusal there would mean editing them, which the task rules out. So the gate passes, and the summary's typed part says the types were not checked.

* **It cannot happen in a real promotion** without every card prompt being deleted. If the folder holds any file and the pinned version's is missing, the gate refuses.
* **A (recommended): `v1-e09-t65` closes it.** It edits this script next. It would add the version's text and scored cards to that test file's fixture and make this case a refusal. Reason: the exception exists only for a test fixture.
* **B: leave it.**

## Decisions and assumptions

* **"Scored" is read from the report's row:** not refused, and with a selection F1. A refused card's row holds zeros, so the score alone would not tell.
* **Other committed reports made the other way than prod underlines are no longer listed** as matching the promoted state, or suggested as one to name. Naming one would only be refused.
* **A type the version names and the tool does not know** would count as guided and be refused. No committed version has one.

## Operator follow-ups

None. Nothing is deployed, recorded or pinned for this task.

## Follow-up work

* **A task that lets prod have the whole-sentence step** has to name reports made with it in the same promotion as the setting. If it moves the settings' default instead of `prod.toml`, `WHOLE_SENTENCES_DEFAULT` in the gate moves too, and a test fails until it does.
* **A version that guides kritik** needs kritik cases in the golden set first, from other cards than `v1-e09-t24`'s six. `v1-e09-t51` gathers them, and `v1-e09-t39` may add them to the set.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Read at aa94bab, on dev at 451cc54. Accepted as complete.

* **The types a version guides.** I ran 24 made-up templates through the script's reading and through the card selector's own. The script never missed a type without refusing. A shape it does not read (`!=`, a filter, a loop, a set variable, the type on the right of `==`) is a refusal.
* **What counts as measured.** A refused card, a card without a score and a card outside the split file do not count, and the typed pin's own report is the one read.
* **The whole-sentence step.** The gate reads the head's `config/profiles/prod.toml`, not main's, and falls back to the settings' default, which a test ties to `load_settings`.
* **Every pull request into main.** With main's own state as the head, and with this branch as the head, the new script passes and its summary is identical to the old script's. So it blocks nothing that main holds today.
* **Unchanged.** `v1-e09-t62`'s note on long explanations is still only a note. No earlier gate test was edited. No prompt, pin, threshold, golden card or committed report changed.
* **Tests.** In my copy every gate and card span test passes. 85 deploy and install script tests fail there, and the same 85 fail on dev without this change. CI must be green before the merge; it also covers `tests/smoke` and `bucket_mode`.

**Ruling on the open question: A.** With no file under `prompts/card` at all, the gate passes with a line in the summary for now. `v1-e09-t65` makes that case a refusal and updates the fixture.
