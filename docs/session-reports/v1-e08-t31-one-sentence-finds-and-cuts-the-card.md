# Session report: v1-e08-t31-one-sentence-finds-and-cuts-the-card

| | |
|---|---|
| Task | `v1-e08-t31-one-sentence-finds-and-cuts-the-card` — One sentence saying what the card should prove is searched and its best cards cut |
| Spec | [`plan_specs/v1/e08-research-workflows/t31-one-sentence-finds-and-cuts-the-card.yaml`](../../plan_specs/v1/e08-research-workflows/t31-one-sentence-finds-and-cuts-the-card.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t31-one-sentence-finds-and-cuts-the-card` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

`debate-research find "<sentence>" --topic <id>` is built: one sentence in, its best cards cut. It has
`--cards N` (default 3), `--max-cost`, `--output` and `--card-format`.

* **Read.** A new prompt, `search.claim` 1.0.0 on the `high_volume` route, is registered, locked and
  promoted. It turns the sentence into 2 to 4 queries and, where one fits, a taxonomy argument and need
  from the topic's event. Anything unusable falls open to the sentence alone, and a warning says why.
  That covers an invalid answer after one repair, an unreachable model, a call nobody recorded, and a
  budget refusal.
* **Print.** `Argument:`, `Need:` (or `none`) and `Queries:` print before the search.
* **Search and cut.** The search is `search`'s own, asking the reading's queries. The cut is `search
  --auto-cut`'s own. Every card is cut for the coach's sentence: no argument, and the sentence is the
  block heading.

**The phase stays InProgress.** ac3, the coach's first live find on the military AI topic, is the
operator's and is NOT RUN. The command is under Operator follow-ups. ac1 and ac2 pass.

**Look first at** `SearchRequest.queries` (`debate_core/application/federated_search_types.py`). It is
how the existing search asks the reading's queries without a fork, and it is left out of the JSON when
empty. The other thing to check is the `config/promoted.yaml` pin, a deviation below.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `one-sentence-finds-and-cuts-the-card`: Sentence to cut cards | Done (ac3 open) | Prompt, reader, `SearchRequest.queries`, the `find` command over `search`'s runner and `auto_cut`, tests red first, mutants, smoke checks, docs. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — find turns a sentence into queries and an optional argument and need through search.claim on fake router fixtures, failing open to the sentence alone, by tests shown failing first | PASS | **Red:** the reader replaced by a skeleton that never asks the model, and `SearchState.start` ignoring `queries`. `pytest packages/debate_core/tests/application/test_claim_reading.py -n 0` → **32 failed, 1 passed**. The one that passed is the backward-compatibility check: a request with no `queries` asks its query. **Green:** the same file → **33 passed**. It runs on `FakeModelRouter` over the committed fixture `tests/fixtures/model_outputs/search.claim/d6d19261….json` and on `ScriptedModelRouter`. CLI level: `test_find_command.py`'s reading tests (prints, queries asked, falls open) pass. |
| ac2 — find searches and cuts in rank order until N cards are VERIFIED or --max-cost stops it, each cut for the sentence, into one bundle, by tests on recorded fixtures through the real container; a smoke check runs it in replay | PASS | `pytest packages/debate_cli/tests/test_find_command.py` → **20 passed**. The run goes through the real container on the recorded OpenAlex, feed, HTTP and Crossref fixtures. It covers 3 VERIFIED; `--cards 1`; every `card.select` asked for the sentence alone; the block heading is the sentence; `--max-cost` live over the Bedrock stand-in (spent ≤ limit, the reading counted in `command_cost_usd`, `--max-cost 0` spends $0 and exits 9); and **the whole command recorded, then replayed** with no live router (same entries, 3 VERIFIED, $0). Smoke: `pytest tests/smoke/test_find_smoke.py` → **5 passed** against `.venv/bin/debate-research`. It replays the reading from a planted cassette, prints it, and searches with no provider asked; with no cassette it falls open. |
| ac3 — the coach's first live find on the military AI topic is recorded as counts and statuses (operator) | NOT RUN | A live model and network run on the coach's machine (working agreement 2). The command is under Operator follow-ups. |
| Node: `uv run pytest packages/debate_cli/tests -k find` (Sentence to cut cards tests pass) | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests -k find` → **42 passed** in 10.4 s |

**Mutants** (6, each planted on the committed code, the named test file run, then restored from
`HEAD`). Every one was caught by an assertion, not a crash:

| Mutant | Caught by |
|---|---|
| Cut for the inferred argument (`BatchNeed(argument=reading.argument, …)`) | 1 failed: `…each_for_the_sentence_into_one_bundle_headed_by_it` |
| Search the sentence, not the reading's queries | 2 failed |
| No topic check before the model call | 1 failed: `[unknown topic]` (the reading was asked) |
| Offer every argument whatever the topic's event | 4 failed |
| Budget refusal not caught as a budget refusal | 2 failed (`[over --max-cost]`, `[unpriced]`) |
| No minimum of two queries | 3 failed |

## Checks before the report

**The affected-set run hit its 600-second limit, so its end is left to the pull request's `ci`.**
`.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` chose 381 of
837 test files from 24 changed files. The set is wide because `container.py` now imports
`claim_reading`, and `batch_cut_service.py` and `federated_search_types.py` are widely imported. The
non-slow part was 11,585 tests on 11 workers. It reached **94% with no failure and no error** before
`hard_stop` stopped it (exit 124). The slow part never started. The machine's load average was 17 to 34
during the run, most of it other applications. The branch touches no shared test ground.

Run by name instead, each within the 115-second bound:

| Command | Result |
|---|---|
| `pytest packages/debate_core/tests/application/test_claim_reading.py` | 33 passed |
| `pytest packages/debate_cli/tests/test_find_command.py` | 20 passed |
| `pytest tests/smoke/test_find_smoke.py -n 0` | 5 passed |
| `pytest packages/debate_cli/tests -k find` (the node's criterion) | 42 passed |
| `pytest` over `test_search_command.py`, `test_daily_command.py`, `test_container_factories.py`, `test_help_rendering.py`, `test_presenters_configuration_gaps_named_with_their_cure.py`, `test_batch_report_command_cost_line.py`, `test_batch_report_refused_line.py`, `test_app.py` | 253 passed |
| `pytest test_promotion_manifest.py test_prompt_lock.py test_prompt_registry.py test_claim_reading.py` | 228 passed |
| `pytest tests/architecture` | 266 passed |
| `pytest packages/debate_cli/tests/bucket_mode/test_bucket_mode_lock.py -k "classif or registered or every"` | 1 passed |
| `pytest tests/integration/test_e2e_research.py -m slow` (the auto-cut end-to-end slow tests) | 3 passed |

The whole-repo checks all pass:

* `ruff format --check .` (2331 files formatted) and `ruff check .`.
* `pyright`, the whole project as CI runs it: 0 errors.
* `lint-imports`: 22 contracts kept.
* `scripts/check_thin_handlers.py`: 79 handlers within 25 statements.
* `scripts/check_command_blocks.py` and `scripts/check_links.py`: OK.
* `uv run scripts/validate_specs.py`: OK, 725 files, and no warning names this task.
* `uv run scripts/lock_prompts.py`: locked `search.claim@1.0.0`.

**Fixed after the first CI run on the pull request.** Part `test (5)` failed one test,
`test_a_find_replays_the_whole_command_from_what_record_mode_recorded`, with
`RECORDING_REFUSED_ERROR`. Record mode refuses to run when `CI=true`, and this Mac sets no `CI`
variable, so the test had passed here. The fix is one line of setup: the test clears `CI`, as the
landscape evaluate tests do. It records a stand-in's answers into its own temporary data directory,
never a committed cassette.

Evidence:
* Run by name with `CI=true` before the fix: 1 failed (`RECORDING_REFUSED_ERROR`), the same as CI.
* After the fix, with `CI=true`:
  * `test_find_command.py`, `test_find_smoke.py` and `test_claim_reading.py`: 58 passed.
  * `test_bucket_mode_lock.py`, `test_promotion_manifest.py` and `test_search_command.py`: 239 passed.
* The affected set was not repeated. It is the same 381 files that hit the 600-second limit above,
  so the pull request's CI runs it.

## Files changed

* **`prompts/search/claim.md`, `prompts/prompts.lock.json`, `config/promoted.yaml`:** the new prompt,
  locked by `scripts/lock_prompts.py` and pinned for `high_volume`.
* **`packages/debate_core/src/debate_core/application/`:**
  * `claim_reading.py` (new): the reader, its schema, the event filter and the fall-open.
  * `federated_search_types.py`: `SearchRequest.queries`, never with `expansion`.
  * `query_expansion.py`: the per-query check moved to `query_text_problems`, shared with the reading.
  * `batch_cut_service.py`: `BatchNeed.argument` may be None.
* **`packages/debate_cli/src/debate_cli/`:**
  * `commands/find.py` (new) and its registration.
  * `search_run.py` (new): `search`'s runner, moved out so that `find` can share it, since a command
    module imports no other command module. `search` delegates to it on its own `_run`.
  * `search_auto_cut.py`: `auto_cut` takes the need and the `claim`.
  * `container.py`: `claim_reader()` and `search_topics()`.
* **Tests:**
  * `packages/debate_core/tests/application/test_claim_reading.py` (new), with
    `tests/fixtures/model_outputs/search.claim/`.
  * `packages/debate_cli/tests/test_find_command.py` (new).
  * `packages/debate_cli/tests/ceiling_spending_bedrock.py`: the stand-in answers `search.claim`.
  * `packages/debate_core/tests/integrations/models/test_promotion_manifest.py`: the new pin tied to
    its constant.
  * `packages/debate_cli/tests/bucket_mode/test_bucket_mode_lock.py`: `find` never writes a bucket.
  * `tests/smoke/test_find_smoke.py` (new).
* **Docs:** `docs/guides/find-the-card.md` (new, for the coach) and `packages/debate_cli/README.md`.

## Deviations from the spec

1. **`config/promoted.yaml` is not in `constraints.packages`, and it changed.** It gained the pin
   `search.claim: 1.0.0`. `test_promotion_manifest.py` refuses a locked prompt that nothing pins, and
   ruling 2 asked for the prompt to be locked like the others. `prompts/prompts.lock.json` sits in
   `prompts/`, not the listed `prompts/search`, for the same reason. The spec could list both.
2. **The installed-build smoke check stops before the cut.** The recorded tier's network guard lets
   the build reach no provider, and no provider stand-in exists, so a find on the installed build
   cannot get results to cut. `tests/smoke/test_find_smoke.py` therefore replays the reading on the
   build, prints it, and runs the search with no provider asked. That exits 1, with the reading in its
   details. The whole command in replay, cuts included, is
   `test_find_command.py::test_a_find_replays_the_whole_command_from_what_record_mode_recorded`. It
   runs through the real container: record mode over the stand-in, then replay with no live router
   allowed. It runs on every pull request that reaches it.

## Decisions and assumptions

* **`--output` is optional.** The spec's synopsis has no `--output`. Without it, the bundle is named
  after the sentence's first six letter-and-digit words, in the working directory, or `find.docx` when
  there are none. Given, it is checked as `search --auto-cut`'s is.
* **`--topic` is required.** It is in the spec's synopsis. An unknown topic exits 2 before the model is
  asked, through the same `SearchTopics` check the search makes.
* **Arguments offered are the topic's event's.** On a preset topic, only arguments whose `formats`
  include the preset's event are offered (LD for the military AI topic). A topic with no preset, one
  only a feed file names, offers every argument. A model's argument must be offered, and its need must
  be in that argument's family, or the answer is repaired and then refused.
* **A budget refusal of the reading falls open, and the find goes on.** The first cut's call is then put
  to the guard in its turn and refused too, so the run ends with exit 9 and its report, having spent
  nothing. This keeps one stop-and-report path, `search --auto-cut`'s.
* **The reading is printed on stderr,** before `Searching …`, so stdout stays the table or one JSON
  object. `--json` carries it as `data.claim`, and the report as `claim`.
* **Concurrency is `search --auto-cut`'s default, 2.** The spec names no `--concurrency` for `find`.

## Operator follow-ups

ac3 is the coach's first live find on the military AI topic. Run it after this branch is merged and
the coach's install is updated, in any folder the coach keeps bundles in (the bundle, manifest and
report are written there). It makes one reading call and two calls per card cut, live, held to `$1`.
Expect about a minute.

```bash
DEBATE_MODEL_MODE=live debate-research --json find "Autonomous weapons lower the threshold for war" --topic ld-2027-jan-feb-military-ai --max-cost 1 > find-first-run.json
```

The coach may use a sentence of their own in place of the example. Then paste back only what this
prints: counts, statuses and ids, no titles and no text.

```bash
jq '(.data // .error.details) as $d | {exit_code: (.error.exit_code // 0), argument: $d.claim.argument, need: $d.claim.need, queries: ($d.claim.queries | length), fell_open: $d.claim.fell_open, verified: $d.auto_cut.verified, unverified: $d.auto_cut.unverified, stop_reason: $d.auto_cut.stop_reason, statuses: [$d.auto_cut.entries[]?.status], command_cost_usd: $d.auto_cut.command_cost_usd}' find-first-run.json
```

Success looks like `exit_code` 0, `fell_open` false, `verified` 3 and a `command_cost_usd` under 1.
Exit 8 or 9 is also a result to record, with its statuses.

## Follow-up work

* **Cutting by argument type (v1-e09-t17).** The reading's argument and need are kept in the report's
  `claim`, ready to be passed on to cutting when that task wires a type. Nothing passes them today.
* **A provider stand-in for the smoke tier (E01 or E41).** It would let the installed build's smoke
  checks run a search with results, and so a find's cut, offline.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-14

**Notes:**

* Validated against the worktree: clean tree at d819239, 24 files changed against dev, matching "Files
  changed". ac1 and ac2 PASS on the evidence given (red then green, six mutants caught by assertions,
  whole command recorded then replayed with no live router). ac3 is the coach's live find, so the Goal
  stays InProgress: close with `scripts/task pr --partial`.
* Rulings checked in the diff: `search.claim` 1.0.0 is on `high_volume`, locked and pinned; the cut need
  is the coach's sentence (mutant 1); the reading prints before the search; `search` and `auto_cut` are
  shared, not forked (`search_run.py`); feeds, settings, credentials and store sync are untouched. The
  prompt asks for queries and ids only, never evidence text.
* Deviation 1 (`config/promoted.yaml` and `prompts/prompts.lock.json` outside `constraints.packages`):
  accepted, both are required by the lock and promotion checks. The PM adds them to the spec's packages
  in the next batch.
* Deviation 2 (installed-build smoke stops before the cut): accepted. The whole command in replay is
  covered by `test_find_command.py`; a provider stand-in for the smoke tier is a follow-up (E41 P3).
* Decisions accepted as built: optional `--output` named from the sentence, required `--topic`,
  arguments limited to the topic's event, a budget refusal of the reading falls open and then stops on
  the first cut with exit 9, the reading on stderr and in `--json` as `data.claim`, concurrency 2.
* Affected set: hit the 600-second limit at 94% with no failure, under heavy machine load, and the
  branch touches no shared test ground. Accepted, the rest goes to the pull request's `ci`.
* `NEVER_WRITE_A_BUCKET` gains `find` in `test_bucket_mode_lock.py`, which v1-e40-t51 is also working
  in. Whichever merges second keeps both changes.
* Dev moved (v1-e05-t25) with no file in common with this branch. Close: commit this verdict,
  `scripts/task sync`, then `scripts/task pr --partial`.
* Follow-ups the PM files: the spec's packages (deviation 1); a provider stand-in for the smoke tier;
  passing the reading's argument and need to cutting stays with v1-e09-t17.

## Operator records (recorded by the PM, 2026-12-15)

Added by the PM. Nothing above is changed, and this section is not a review.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac3: the coach's first live find on the military AI topic, as counts and statuses | NOT RUN (operator) | PASS | 2026-12-14 (CT), on `v1.1.0-dev.532`, `find "Autonomous weapons lower the threshold for war" --topic ld-2027-jan-feb-military-ai --max-cost 1`: `exit_code` 0; reading `threshold-for-war` / `link`, 4 queries, `fell_open` false; search PARTIAL with 20 results (Crossref and Semantic Scholar answered HTTP 429); 3 VERIFIED, 0 unverified, `stop_reason` COMPLETE; `command_cost_usd` 0.2215. One markup answer failed structured validation and was repaired |

The Goal is `Succeeded`. The spec's packages gain `prompts/prompts.lock.json` and `config/promoted.yaml` (deviation 1). The 429s and the repair line are filed as v1-e08-t32; the smoke-tier provider stand-in as v1-e41-t31.
