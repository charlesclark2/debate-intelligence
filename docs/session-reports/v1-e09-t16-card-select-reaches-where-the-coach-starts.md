# Session report: v1-e09-t16-card-select-reaches-where-the-coach-starts

| | |
|---|---|
| Task | `v1-e09-t16-card-select-reaches-where-the-coach-starts` — A card.select version cuts where the coach starts and as long as the coach cuts, on Sonnet 5.5 |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t16-card-select-reaches-where-the-coach-starts.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t16-card-select-reaches-where-the-coach-starts.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t16-card-select-reaches-where-the-coach-starts` |
| Session status | COMPLETE: the code, ac1, the PM's rulings, all nine recordings, the paired comparison and the dev move the PM ruled on 2026-12-15 (provisional) are done. The Goal is `Succeeded`. <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The two candidates are built and locked. No model was called.

* **card.select 1.3.0** is 1.1.0 with these changes:
  * the coach's length and start point in concrete terms, from the dev split's coach cards;
  * a research need may carry debater shorthand;
  * "think the problem through before you answer";
  * no "call the tool" line. The Claude router's json_schema path has no tool.
* **card.select 1.2.0** is the second candidate, unchanged.

**A repair now goes on the route of the call it repairs.** In dev that sends card.select's repair to
Sonnet 5.5, while card.markup's repair stays on Sonnet 4.6.

**The harness checks effort as well as model.** Every candidate is recorded at medium and at high, and
a cassette's key names neither the model nor the effort. So the harness now:

* refuses answers given at another effort than the route's;
* holds a repair to the route of the call it repairs;
* names an effort other than medium in a report's name (`claude-sonnet-5-5@high`). Every committed
  report keeps its name.

**ac2, done.** The operator recorded the nine runs on 2026-12-15: dev and held-out for each candidate
at each effort, plus one more dev recording of the 1.1.0 hybrid for the noise floor. The session
replayed them and committed the four reports and the paired comparison
(`docs/data/card-span-select-candidates.md`). card.select 1.2.0 at effort high was the one candidate
that met the rule, and the PM ruled the move (A, 2026-12-15). Dev now cuts with card.select 1.2.0 on
Sonnet 5.5 at effort high: two lines, in `config/profiles/dev.toml` and dev's routing file. Prod, prod
routing and `config/promoted.yaml` are unchanged. The move is provisional; see
[The dev move](#the-dev-move-2026-12-15-appended-after-the-pms-review).

**The PM's rulings of 2026-12-14 are in** (all three A; details under
[The PM's rulings](#the-pms-rulings-of-2026-12-14)):

* **Q1, scope:** the spec's packages now include the repair route, the harness and the runbook. The
  ruling's condition holds: a new test sends and prices every prompt the repository ships, and its
  repair, through prod's real router stack. Each lands on the route it had before. Prod's routing file
  gives no prompt a route of its own, so no prod route moves and the follow needs no dev-only switch.
* **Q2, moving dev:** `models.card_select_version` is built, red first, and left unset. Dev still cuts
  with 1.1.0, prod refuses the setting, and `config/promoted.yaml` still pins 1.1.0.
* **Q3:** 1.2.0 stays exactly as released.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-select-reaches-where-the-coach-star` (Select reaches the coach start) | Done | Red first: 16 failed and 1 import error, then green. 11 mutants, all caught (one after a test was added). After the rulings: the prod-routes test (69 cases) and the version setting (red first, 5 of 5 mutants caught). The node's own criterion passes. The recordings, the comparison and the ruled dev move close ac2. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each candidate is registered and locked, with tests on fake fixtures shown failing first for the repair route and any contract change | PASS | **Registered and locked:** `uv run --frozen scripts/lock_prompts.py` → `locked card.select@1.3.0`. 1.2.0 was locked by v1-e09-t09. `test_each_select_candidate_is_released_and_locked_with_its_body[1.3.0/1.2.0]` passes. **Red first**, with 1.3.0's file moved aside and nothing implemented: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_repaired_prompt.py packages/debate_core/tests/application/test_card_select_candidates.py packages/debate_core/tests/integrations/models/test_prompt_routes.py tests/evals/card_spans/test_card_span_runner.py -q -n 4 --tb=line` → `16 failed, 115 passed, 1 error`. The breakdown is under [The red run](#the-red-run). **No contract change:** `CardSelection` and the other schemas are untouched (Decisions). **Green:** `… -m pytest packages/debate_core/tests/application/test_repaired_prompt.py packages/debate_core/tests/application/test_card_select_candidates.py packages/debate_core/tests/integrations/models tests/evals/card_spans -q -n 4` → `953 passed in 84.98s`. |
| ac2: the operator records dev and held-out per candidate and effort, the paired comparison against the 1.1.0 hybrid is in docs/data, and dev moves only on the ruled rule | PASS | **Recorded:** the operator's nine recordings on 2026-12-15, each `record exit=0`, held-out once per candidate and effort; every replay reproduces its recording ([Dev results](#dev-results-2026-12-15-appended-after-the-pms-review), [Held-out results](#held-out-results-and-the-rule-2026-12-15-appended-after-the-pms-review)). **Compared:** `scripts/compare_card_span_reports.py` against the committed 1.1.0 hybrid, by article, seed 20261215, in `docs/data/card-span-select-candidates.md`. **Moved on the rule:** only 1.2.0 at high met it (held-out selection F1 +0.089, +0.010 to +0.172), and the PM ruled the move; `test_dev_routing.py` and the setting test failed first (`3 failed, 12 passed`: effort medium, no version in dev's profile), then `84 passed` with `test_prod_routes_hold.py`; prod's files have no diff against `origin/dev` ([The dev move](#the-dev-move-2026-12-15-appended-after-the-pms-review)). |
| Node: `uv run pytest packages/debate_core/tests -k "select or selection"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests -k "select or selection"` → `226 passed in 77.17s`; after the rulings, `250 passed in 34.07s` |

### The red run

The 16 failures and the error, by what they test:

* **The repair route (core), 4 failed and 1 error.** The error is `test_repaired_prompt.py`, which could
  not import `repaired_prompt_id`. The 4 failures:
  * card.select's repair goes on card.select's route;
  * the recorded repair cassette names card.select's model;
  * a repair of a prompt with no route of its own takes `model.repair`'s route when the file gives one;
  * the budget prices card.select's repair at card.select's route.

  `test_a_repair_that_does_not_say_what_it_repairs_stays_on_the_class_route` passed, because the old
  code already does that.
* **card.select 1.3.0, 6 failed:** its lock, length, start point, shorthand, thinking and tool line,
  and the 1.1.0 rules it keeps. The 1.2.0 cases and the snap check passed: 1.2.0 was already locked,
  and the snap check compares constants.
* **The harness, 6 failed.** Three of these first failed on a bug in my test helper (it never created
  the `high` folder). After fixing the helper, `… test_card_span_runner.py -n 0 -k effort` gave
  `4 failed, 2 passed`, each failing for its own reason:
  * the low-effort report was not named `@low`;
  * a recording at high into a root of medium answers went on;
  * a replay at high over medium answers exited 0;
  * the `@high` report was not written.

  The other harness failures: `held_to` did not exist, and a hybrid recording stopped on card.select's
  repair answered by Sonnet 5.5. `test_a_hybrid_recording_stops_where_card_markup_s_repair_was_answered_by_the_select_model`
  passed, because the old harness refuses that answer too. It guards the rule after the change.

### Mutants

11 mutants, each applied alone. Its covering files ran at `-n 4`, and the file was restored with
`git checkout HEAD --` (the tree was clean after the run). No property-based test is involved, so
agreement 8's Hypothesis database does not arise.

| Mutant | Result |
|---|---|
| `repaired_prompt_id` ignores the repair | CAUGHT (6 failed) |
| `repaired_prompt_id` returns `id@version` | CAUGHT (6 failed) |
| `routed_prompt_id` ignores the repaired prompt | CAUGHT (5 failed) |
| `routed_prompt_id` sends a repair to a repaired prompt with no route of its own | CAUGHT (1 failed) |
| `PromptRouteRouter` sends by the call's own id | CAUGHT (3 failed) |
| The budget's pricer prices the call's own id | CAUGHT (1 failed) |
| `held_to` ignores the repaired prompt | CAUGHT (2 failed) |
| An effort never differs | CAUGHT (2 failed) |
| A report's name never says its effort | CAUGHT (2 failed) |
| The folder check reads no repaired prompt | CAUGHT (1 failed) |
| The runner records no repaired prompt | SURVIVED, then CAUGHT (2 failed) by the two replay tests in `fa7c007` |

The survivor had a plain cause: no invented cassette held a selection repair. The new tests re-record
one invented card with a selection the guard refuses and a repair that answers. One replays it as the
hybrid's own answer. The other refuses it when the class route's model answered.

### Checks before the report

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, before the rulings | Stopped at the 600-second limit at 93% of `12377 items`, with no failure and no error (`exit=124`). The set was `410 of 843 test files (48.6%)`, because the root conftest imports `fake_router`, which imports `structured_output.py`. |
| The same, after the rulings | **Left to CI: the run hits the 600-second limit.** The Q2 setting changes `settings.py`, which the root conftest imports, so the set is now `845 of 845 test files (100.0%)`, `25753 items`. The branch touches no shared test ground (no conftest, `uv.lock` or `ci.yml`). Four runs: **(1)** stopped at 600 s with one failure, unnamed because a stopped run prints no summary. **(2)** The same with `PYTEST_ADDOPTS="--maxfail=1 -rfE"`: the failure came at the same point and the run still went on to 600 s. **(3)** With `PYTEST_ADDOPTS="-v"`, it was named: `test_factory.py::test_no_setting_chooses_record_replay_or_live`, which pins `ModelSettings`' fields. That failure was mine. The new field is now listed, with why it never chooses a model mode (`0c9b44e`); rerun by name with its file → `25 passed`. **(4)** The same run then failed and errored 60 tests across unrelated suites at 67 to 69% and died with `exit=120` after 423 s: the machine's disk was full (152 MiB free of 460 GiB, other sessions' work; this session's scratch files were 9 MB). Rerun by name once space was back (8.9 GiB free) → `60 passed in 23.43s`. The part of the set past 69% did not run here; the pull request's CI runs it. |
| Every file the branch touches | `… -m pytest … test_repaired_prompt.py test_card_select_candidates.py test_card_select_version_setting.py test_settings_environments.py packages/debate_core/tests/integrations/models packages/debate_cli/tests/test_cut_command.py packages/debate_cli/tests/test_config_command.py tests/evals/card_spans` → `1160 passed in 14.46s` |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| `scripts/check_command_blocks.py --base origin/dev`, `scripts/check_links.py`, `scripts/docs_index.py --check-descriptions` | `OK: no '#' comments in 783 shell code blocks … (1 session reports changed since origin/dev)`; `OK: 4219 relative links and anchors in 759 Markdown files`; `All 78 indexed documents under docs/ have a description` |
| `uv run --frozen pyright` (the whole project, as CI), after the last format | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen ruff format --check .` and `ruff check .` | `2349 files already formatted`; `All checks passed!` |
| `uv run --frozen lint-imports`, `scripts/check_thin_handlers.py` | `Contracts: 22 kept, 0 broken.`; `OK: 79 CLI command and API route handlers within 25 statements` |

## Files changed

* **`packages/debate_core/src/debate_core/application/structured_output.py`**: `repaired_prompt_id`
  reads the prompt a `model.repair` call repairs from its `failed_prompt` variable.
* **`packages/debate_core/src/debate_core/integrations/models/`**:
  * `routing_policy.py`: `routed_prompt_id`, the prompt whose route a call takes;
  * `provider_dispatch.py`: `PromptRouteRouter` sends by it;
  * `usage_router.py`: the budget's pricer prices by it.

  In the spec's packages since the PM's Q1 ruling (Deviation 1).
* **`prompts/card/select@1.3.0.md`** and **`prompts/prompts.lock.json`**: the new version, locked.
* **`config/model_routing.dev.yaml`**: a comment that a card.select repair now goes on card.select's
  route (none of the hybrid's five recorded repairs was card.select's), and, by the PM's ruling of
  2026-12-15, `effort: high` on card.select's prompt route.
* **`scripts/run_card_span_eval.py`** (in the packages since the Q1 ruling, Deviation 1): `held_to`, the
  effort checks, and the effort in a report's name.
* **`tests/evals/card_spans/runner.py`**: a call's record names the prompt it repairs and its effort.
* **`packages/debate_core/src/debate_core/application/settings.py`** (Q2 ruling):
  `models.card_select_version`, a prompt version or unset, and prod's refusal of it.
* **`packages/debate_cli/src/debate_cli/container.py`** (Q2 ruling): where `cut` builds its
  `CardSelector`, the setting's version when it is set and `CARD_SELECT_VERSION` otherwise. A version
  no prompt file registers is refused before anything is fetched.
* **`config/profiles/dev.toml`**: the setting, with a comment. Committed unset (Q2), then set to
  `card_select_version = "1.2.0"` by the PM's ruling of 2026-12-15, provisionally.
* **The task spec**: the three rulings and the dev move ruling as a comment above
  `constraints.packages`, which now lists
  `debate_core.integrations.models`, `scripts/run_card_span_eval.py`, `debate_cli`'s container,
  `test_cut_command.py` and `docs/runbooks`.
* **Tests:**
  * `packages/debate_core/tests/application/test_repaired_prompt.py`,
    `test_card_select_candidates.py` and `test_card_select_version_setting.py` (new);
  * `packages/debate_core/tests/integrations/models/test_prompt_routes.py`, and
    `test_prod_routes_hold.py` (new);
  * `packages/debate_cli/tests/test_cut_command.py`;
  * `tests/evals/card_spans/test_card_span_runner.py` and `test_dev_routing.py`.
* **`docs/runbooks/claude-api-provider.md`** (in the packages since the Q1 ruling, Deviation 1): its
  sentence on where a repair goes was wrong after this change; a sentence that dev's route is at high
  since the move.
* **`docs/runbooks/prompt-promotion.md`**: it said the harness's default commands record and replay
  the hybrid. Since the move they run card.select 1.1.0 (the harness's default version) at high, so it
  now says which option measures dev as it cuts and how to replay the hybrid.
* **`tests/smoke/test_cut_smoke.py`** (outside the packages, Deviation 3): plants the committed
  card.select answer for the promoted version and for the version dev's profile names.
* **The four candidates' reports** (`.json` and `.md`) in `tests/evals/baselines/card_spans/`, listed
  in `COMMITTED_REPORTS_REPRODUCE`, and **`docs/data/card-span-select-candidates.md`**, the paired
  comparison.

Not changed: `config/promoted.yaml`, `config/model_routing.prod.yaml`, `config/profiles/prod.toml`,
card.markup and its prompts, `CardSelection` and every other schema, every report committed before this
task and every golden fixture.

## Deviations from the spec

1. **Code outside `constraints.packages`.** Three places:
   * **The repair route lives in `debate_core.integrations.models`.** The spec asks for
     `model.repair` to go to card.select's model. A call's route is chosen in `PromptRouteRouter`
     and priced in `RoutePricing`, both in that package, and the application layer cannot choose a
     router. The one application change is `repaired_prompt_id`.
   * **The harness is `scripts/run_card_span_eval.py`.** Without the change, recording or replaying a
     candidate whose card.select was repaired on Sonnet 5.5 stops as "another route's recording".
     Recording the same prompts at two effort levels needs the effort checks.
   * **One runbook sentence**, in `docs/runbooks/claude-api-provider.md`.

   **Ruled A by the PM on 2026-12-14.** The spec's packages are amended with the ruling as a comment.
   The Q2 ruling adds `debate_cli`'s container and its cut tests to them, where `cut` builds its
   selector.
2. **The repair route is general, not only card.select's.** Every repair goes on the route of the
   call it repairs when that prompt has a route of its own. Otherwise it takes `model.repair`'s own
   prompt route when the file gives one, and the class route when it does not. `prompts/README.md`
   already said a repair "runs on that call's route"; t12's prompt routes had made that false for
   card.select.
3. **`tests/smoke/test_cut_smoke.py`, outside `constraints.packages`, changed with the dev move.** The
   smoke runs `cut` on the build as `dev`, with this checkout's profiles, and plants the committed
   card.select 1.1.0 answer as its cassette. After the ruled move, dev's `cut` asks for card.select
   1.2.0 and found no cassette: 6 of its 10 tests failed (`MISSING_FIXTURE_ERROR`, `card.select@1.2.0`).
   validate-dev runs the same smoke against the installed pre-release after the merge, so it would fail
   there too. The fix plants the committed answer for each card.select version a dev build may ask
   for: the promoted 1.1.0 and the version dev's profile names. The two versions share their
   variables and their contract. The planted count follows (3 now, 2 when dev names no other
   version). **For the PM:** amend `constraints.packages` to include this file, or rule another fix.

## Decisions and assumptions

* **No contract change.** "Think the problem through before you answer" is prompt text only. The
  claude-api reference (read in this session) says Sonnet 5.5 runs adaptive thinking whenever the
  request omits `thinking`, which the Claude router does. So the model can think before it writes the
  JSON, with no reasoning field added to `CardSelection` and no router change. A reasoning field
  would also be free text that could quote the source.
* **1.3.0's base is 1.1.0, not 1.2.0.** 1.1.0 is promoted and is what the hybrid measures. 1.3.0
  keeps 1.1.0's rule on several passages ("only to leave out text … off the claim"), not 1.2.0's
  preference for one continuous passage. So the two candidates differ in more than wording.
* **The figures 1.3.0 states come from the dev split only.** They were read from the golden fixtures,
  the snapshot copies and the 1.1.0 hybrid's dev detail, as counts only:
  * the coach's dev cards run 254 to 746 words between the quartiles, median 397;
  * 19 of 20 start at the beginning of a paragraph;
  * they span a median of 7 of the source's numbered paragraphs, quartiles about 4 and 12. 1.1.0's
    "most often two to five paragraphs" understated that as well;
  * the 1.1.0 hybrid started later than the coach on 12 of 20 dev cards and at the same place on 7;
  * its median cut was 242 words.

  No held-out figure was used.
* **The shorthand examples are the spec's own** ("---turns case", numbering), not text from a golden
  card.
* **The second candidate is 1.2.0 exactly as released**, including its "call the tool once" line, so
  the re-test measures t09's wording on a new model. The PM kept it so (Q3 ruling).
* **A report's name says an effort other than medium**, as `<model>@<effort>`. Every committed report
  on a route with an effort was recorded at medium, so their names stand. The one invented-world test
  that pinned a low-effort name now expects `@low`.
* **The effort checks compare only an answer that names an effort.** Refused answers name no route,
  Bedrock's routes and the test fakes set none, and reports from before v1-e09-t12 record none.
* **The noise recording runs under the new repair route.** The committed hybrid's five repairs were
  all card.markup's (`model.repair` cassettes in `~/.debate-intelligence/hybrid-select-5-5-medium`,
  read as counts). Its card.select calls were all accepted first time. So the extra recording runs the
  same configuration unless card.select needs a repair this time, and the report will say how many
  did.

## Operator follow-ups

**None remain.** The operator ran all nine on 2026-12-15, each `record exit=0`. The blocks stay below as
the record of what was run.

Nine recordings, each with its own block. Run one, paste back its last lines, then the next. Every
recording:

* runs from the main checkout, so the Claude API key in its `.env` is read and never copied, with
  this worktree's harness;
* stops before any call on a Wednesday, in a shell with a `DEBATE_` override, or without the dev
  Bedrock profile's SSO session (card.markup is on Bedrock);
* is capped at $3 by `--max-cost`.

**What each run costs.** Expect about $0.8 to $1.6 and 8 to 20 minutes for dev, and half of that for
held-out. The 1.1.0 hybrid cost $0.78 on each split at medium; high effort and 1.3.0's longer cuts
cost more. Dev's settings refuse a call past $10 in a day, so run the five dev recordings on one day
and the four held-out recordings on another. Never run any of them on a Wednesday.

**What success looks like:** `record exit=0` after two lines, the counts line and the line giving the
cost and the split's selection F1, underline recall and read-text completeness. Paste those three
lines back. A run that stops prints one `stopped:` line and exits 2; paste that instead. A failed
held-out recording is not run again (the spec allows held-out once per candidate and effort): paste
it and wait.

### Setup, once (a few seconds)

Two routing copies outside every checkout: dev's routing file as it is (card.select on Sonnet 5.5 at
medium) and the same at high, each with the pricing file beside it. It prints `medium:     effort:
medium` and `high:     effort: high`.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts && R=${HOME}/.debate-intelligence/t16-select-candidates && for E in medium high; do D=${R}/routing-${E}; mkdir -p ${D} && cp config/model_pricing.yaml ${D}/model_pricing.yaml && sed "s/^    effort: medium$/    effort: ${E}/" config/model_routing.dev.yaml > ${D}/routing.yaml && echo "${E}: $(grep '^    effort:' ${D}/routing.yaml)"; done
```

Checked offline from this worktree against a scratch copy: the high copy has one effort line, `effort:
high`. The recording command's shape, run in replay mode with `--select-version 1.3.0` against an
empty scratch root, stopped at `no cassettes for the complex_reasoning route …: record them first`
(exit 2) after loading the corpus, the split, 1.3.0 and the routing copy.

### Dev, 1: card.select 1.3.0 at medium

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.3.0-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --select-version 1.3.0 --routing-file ${R}/routing-medium/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### Dev, 2: card.select 1.3.0 at high

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.3.0-high; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --select-version 1.3.0 --routing-file ${R}/routing-high/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### Dev, 3: card.select 1.2.0 at medium

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.2.0-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --select-version 1.2.0 --routing-file ${R}/routing-medium/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### Dev, 4: card.select 1.2.0 at high

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.2.0-high; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --select-version 1.2.0 --routing-file ${R}/routing-high/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### Dev, 5: the 1.1.0 hybrid again, for the noise floor

The same prompts and routes as the committed hybrid, into a root of their own. Its paired comparison
with the committed hybrid's dev cards is the spread between two recordings of one configuration.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/noise-select-1.1.0-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --select-version 1.1.0 --routing-file ${R}/routing-medium/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### Held-out, once each, on another day than the dev recordings

Each goes into its candidate's own root, beside its dev cassettes, so that `--split all` replays from
one root. Run each only after that candidate's dev block printed `record exit=0`, and only once.

Held-out, 1: card.select 1.3.0 at medium.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.3.0-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --select-version 1.3.0 --routing-file ${R}/routing-medium/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Held-out, 2: card.select 1.3.0 at high.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.3.0-high; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --select-version 1.3.0 --routing-file ${R}/routing-high/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Held-out, 3: card.select 1.2.0 at medium.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.2.0-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --select-version 1.2.0 --routing-file ${R}/routing-medium/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

Held-out, 4: card.select 1.2.0 at high.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t16-card-select-reaches-where-the-coach-starts; R=${HOME}/.debate-intelligence/t16-select-candidates; D=${R}/select-1.2.0-high; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --select-version 1.2.0 --routing-file ${R}/routing-high/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### After the recordings: the session's own steps

These are not handed over. They are offline replays and reads of the local roots, seconds each, which
agreement 2 lets a session run.

1. For each root, replay each split against its recording, then commit the `--split all` replay. That
   gives four candidate reports, named `card.select-<version>+card.markup-1.1.0__claude-sonnet-5-5[@high]+anthropic.claude-sonnet-4-6`,
   and the noise sample's `__dev` report.
2. Run `scripts/compare_card_span_reports.py` with the committed 1.1.0 hybrid as the baseline:
   * each candidate on held-out, and on dev;
   * the noise sample on dev.

   Record the output in a new `docs/data/card-span-select-candidates.md`.
3. Apply the spec's rule to held-out selection F1 and its interval, with the by-type rows. If a
   candidate passes and the PM rules so, dev moves by one line in `config/profiles/dev.toml`:
   `card_select_version = "<version>"` under `[models]`. Its tests then run again.

## Follow-up work

* **`doctor --routing-file` and the first call still read class routes only** (from v1-e09-t12's
  follow-ups). Since this task, the hybrid's card.select repairs also go to Sonnet 5.5, which doctor
  does not show.
* **The provisional move's check.** The PM reverts both dev lines if the next dev recordings put
  card.select 1.2.0 at high below the hybrid's held-out selection F1 (see
  [The dev move](#the-dev-move-2026-12-15-appended-after-the-pms-review)). No task is assigned to
  record them yet.
* **The harness does not read dev's profile.** `scripts/run_card_span_eval.py` takes the card prompt
  versions from its options and defaults to the promoted ones, so a plain run now measures card.select
  1.1.0 at dev's high effort, a configuration nobody cuts with. `--select-version 1.2.0` measures dev as
  it cuts (the promotion runbook says so). Defaulting the harness to dev's version is a possible
  follow-up; it was not in this task's scope.

## The PM's rulings of 2026-12-14

All three were A. The questions and their options are in this report's history (commit `5fbf058`).

### Q1: scope, on condition that prod's routes do not move

The spec's packages now include `debate_core.integrations.models`, `scripts/run_card_span_eval.py`
and `docs/runbooks`, with the ruling as a comment above them.

The condition is shown by `packages/debate_core/tests/integrations/models/test_prod_routes_hold.py`.
It takes every prompt file in the repository (17) as a call, and the guard's own `model.repair` of
each, so 34 calls. "Before" is the rule up to this task: a call takes its own prompt id's route. "After"
is what actually happens to the call:

* the real router stack (`build_model_router` over the prod profile, live mode, a scripted Bedrock
  router) sends it;
* the budget's pricer (`RoutePricing` over the real pricing file) prices it.

A third test pins that prod's file gives no prompt a route of its own and that the cases include
card.select's repair.

* **Green:** `… -m pytest packages/debate_core/tests/integrations/models/test_prod_routes_hold.py -q -n 4`
  → `69 passed in 1.16s`.
* **It fails where the ruling says it must.** A planted `prompt_routes: card.select` in
  `config/model_routing.prod.yaml`, restored with `git checkout HEAD --` after the run, gave
  `9 failed, 60 passed`. The 9 are the guard test and card.select's repair in each of its four
  versions, on both the router and the pricer. card.select's own calls kept their route and passed.
* **"Before" is the code before this task, too.** With the four router files (`structured_output.py`,
  `routing_policy.py`, `provider_dispatch.py`, `usage_router.py`) checked out from `a4f2639`, the
  task's first commit, the same file gave `69 passed in 1.41s`. Then the files were restored from HEAD.

Prod's file has no prompt routes, so the follow cannot move a prod route, and it needs no dev-only
switch. If a later task gives prod a prompt route, this file fails and that task must answer the ruling.

### Q2: a dev-only card.select version, left unset

* **The setting.** `models.card_select_version` is a `MAJOR.MINOR.PATCH` prompt version or unset.
  `cut` selects with it when it is set, and with `CARD_SELECT_VERSION` (1.1.0, the version
  `config/promoted.yaml` pins) when it is not. Markup is unchanged either way.
* **Prod refuses it**, naming it both ways (`models.card_select_version`,
  `DEBATE_MODELS__CARD_SELECT_VERSION`) and `config/promoted.yaml`.
* **An unregistered version is refused.** A version no prompt file registers fails before anything
  is fetched or asked (`CONFIGURATION_ERROR`, exit 1, which is how this CLI reports a configuration
  error).
* **Every committed profile leaves it unset**, and `config/promoted.yaml` still pins card.select at
  1.1.0, equal to `CARD_SELECT_VERSION`.

**Red first:**

* `… -m pytest packages/debate_core/tests/application/test_card_select_version_setting.py -q -n 0`
  → `6 failed, 1 passed`. Each failure was the missing setting: an `AttributeError`, or "Extra inputs
  are not permitted". The pass is the promotion pin, which holds today by design.
* `… -m pytest packages/debate_cli/tests/test_cut_command.py -k card_select_version` →
  `2 failed, 1 passed`. The setting's version did not reach the select call, and the refusal was not
  the setting's own. The pass is "no setting selects with 1.1.0", which holds today by design.
* My refusal test first expected exit 2. The CLI reports a configuration error as exit 1
  (`CONFIGURATION_ERROR`), so the test now expects that.

**Green:** the two files → `64 passed in 4.32s`. With `test_settings_environments.py`,
`test_promotion_manifest.py` and `test_config_command.py` → `173 passed in 4.64s`.

**Mutants (5), each applied alone and restored from HEAD, all CAUGHT:**

| Mutant | Result |
|---|---|
| the container ignores the setting | 2 failed |
| the container skips the registry check | 1 failed |
| prod accepts the setting | 1 failed |
| prod's refusal is never called | 1 failed |
| the setting takes any string | 1 failed |

Two choices are mine; the PM may tighten either:

* **Only prod refuses the setting.** The test profile accepts it, so the cut tests can set it in the
  test environment. It is committed in no profile.
* **The container checks that the version is registered, not that it is released.** Every
  card.select file is released, so no test could exercise a draft.

### Q3: card.select 1.2.0 as released

No change: 1.2.0 is recorded exactly as released.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (ac1 and the three rulings; ac2's recordings are next, so no pull request yet)

**Reviewed by / date:** PM, 2026-12-15 (Chicago)

**Notes:**

* Checked against the worktree: clean tree, eight commits; every changed path is in the amended `constraints.packages` (the Q1 and Q2 rulings, carried as spec comments). No live model call, no change to prod routing, `config/promoted.yaml` or card.markup.
* ac1 PASS: 1.3.0 registered and locked, 1.2.0 unchanged (Q3); red first (16 failed, 1 error) for the repair route, the candidates and the harness; 11 mutants all caught. Q1's condition is shown by `test_prod_routes_hold.py` (69 cases, every shipped prompt and its repair on prod's real router stack). Q2's setting is built red first, left unset, refused by prod.
* Deviations 1 and 2 accepted (scope as ruled; the repair route general, which matches `prompts/README.md`).
* 1.3.0's figures come from the dev split only, as counts: accepted. No contract change: accepted.
* The affected set is left to CI: the set is 845 of 845 files since `settings.py` changed, and run 4 died on a full disk caused by other work on the Mac; the 60 tests it hit pass by name. CI runs the rest.
* The operator's nine recordings are accepted as written: the five dev blocks on one non-Wednesday day, the four held-out blocks on another, each held-out only once. The routing file's comment still says the key is read from the checkout's `.env`; since v1-e05-t25 the key lives in `~/.debate-research/dev.env`. If the first block stops on a missing key, that is the cause (no call is made), and the session fixes the reading before any other block.
* After the recordings the session replays, commits the reports and `docs/data/card-span-select-candidates.md`, applies the rule, and appends to this report for a later review. The PM then rules on any dev move. Plain `scripts/task pr` follows that review.
* Follow-ups for the next PM batch: the dev routing comment's key sentence; doctor showing a repair's route (joins v1-e09-t14).

## Dev results, 2026-12-15 (appended after the PM's review)

The operator ran the setup and the five dev recordings on 2026-12-15. Each printed `record exit=0`,
and none was refused. Everything below was done offline from this worktree: no model was called, and
nothing was committed under `tests/evals/baselines/` or `docs/data/`. Those wait for held-out, as
does the rule. Below are scores, counts and case IDs only.

### The recordings, replayed

Each root was replayed on dev against its recording, into a folder outside every checkout
(`~/.debate-intelligence/t16-select-candidates/dev-replays`). Each replay printed
`this replay reproduces the recording`. The cost is the recording's.

| Run | Calls | Repairs | card.select repairs | Cost |
|---|---|---|---|---|
| 1.3.0, medium | 45 | 5 | 0 | $0.9132 |
| 1.3.0, high | 45 | 5 | 0 | $0.9386 |
| 1.2.0, medium | 43 | 3 | 0 | $0.7971 |
| 1.2.0, high | 44 | 4 | 0 | $1.1075 |
| 1.1.0 again (noise sample), medium | 46 | 6 | 0 | $0.8413 |

**Repairs and routes, counted from each root's cassettes.**

* **card.select:** no card.select call needed a repair in any run, so this task's repair route did
  not come into play in the recordings.
* **The other repairs:** all 23 repaired card.markup, and each was answered by
  `anthropic.claude-sonnet-4-6` on Bedrock, the class route.
* **Every card.select call:** all 20 per run were answered by `claude-sonnet-5-5` on `anthropic_api`,
  at the run's effort (medium or high).
* **Every card.markup call:** answered by Sonnet 4.6 on Bedrock.

The noise sample therefore ran exactly the committed hybrid's configuration. The committed hybrid's
five repairs were card.markup's too.

### Paired against the committed 1.1.0 hybrid, dev cards (20 cards, 20 articles)

`scripts/compare_card_span_reports.py` was run with the committed split-all hybrid report as the
baseline, `--split dev`, both arms' local detail and the snapshot copies. The method is t15's: 10,000
resamples of the articles, seed 20261215, and a difference is resolved when its interval excludes 0.

| Run | Selection F1 | Difference | 95% interval | Resolved | Underline recall difference | Underline F1 difference |
|---|---|---|---|---|---|---|
| hybrid 1.1.0 (baseline) | 0.530 | | | | | |
| 1.1.0 again (noise sample) | 0.556 | +0.025 | -0.050 to +0.114 | no | +0.056 (-0.020 to +0.153) | +0.043 |
| 1.2.0, medium | 0.539 | +0.008 | -0.106 to +0.114 | no | -0.014 | -0.004 |
| 1.2.0, high | 0.609 | +0.079 | -0.044 to +0.219 | no | +0.041 | +0.042 |
| 1.3.0, medium | 0.611 | +0.081 | -0.005 to +0.166 | no | +0.014 | -0.006 |
| 1.3.0, high | 0.642 | +0.111 | +0.015 to +0.208 | yes | +0.017 | -0.002 |

Token-level selection F1 agrees with character-level within 0.004 on every row. No underline
difference is resolved.

**The noise floor.** Two recordings of one configuration differ by:

* +0.025 in selection F1, unresolved;
* +0.056 in underline recall and +0.043 in underline F1, both unresolved.

Card by card, 7 of the 20 cards moved by more than 0.1 in selection F1 between the two runs:

* up: `ld-006`, `pf-022`, `pf-026`;
* down: `ld-016`, `pf-010`, `policy-003`, `policy-015`.

The median card moved 0.024. So a single card's change of 0.1 is within one recording's noise. Only a
macro difference whose interval excludes 0 says more than that.

**Cards that moved by more than 0.1 in selection F1 against the hybrid:**

| Run | Up | Down | Within 0.1 |
|---|---|---|---|
| noise sample | 3 | 4 | 13 |
| 1.2.0, medium | 6 (`ld-006`, `ld-016`, `ld-017`, `pf-011`, `pf-024`, `pf-026`) | 5 (`pf-010`, `pf-033`, `policy-003`, `policy-014`, `policy-015`) | 9 |
| 1.2.0, high | 7 (`ld-006`, `ld-016`, `pf-011`, `pf-022`, `pf-024`, `pf-026`, `pf-033`) | 4 (`ld-003`, `policy-003`, `policy-014`, `policy-015`) | 9 |
| 1.3.0, medium | 8 (`ld-006`, `ld-016`, `pf-008`, `pf-010`, `pf-011`, `pf-024`, `pf-026`, `policy-011`) | 2 (`policy-003`, `policy-015`) | 10 |
| 1.3.0, high | 10 (`ld-006`, `ld-016`, `ld-017`, `pf-008`, `pf-011`, `pf-022`, `pf-024`, `pf-026`, `policy-006`, `policy-011`) | 2 (`ld-013`, `policy-015`) | 8 |

`policy-015` is down in every run, the noise sample included. The coach noted that its type depends
on which safeguards the card is about (t15).

**Length, what 1.3.0 was written to change.** These are means over the 20 dev cards, and each card's
cut length (characters) is over the coach's on the same card:

| Run | Selection precision | Selection recall | Median cut over the coach's | Cards cut at least as long as the coach |
|---|---|---|---|---|
| hybrid 1.1.0 (committed) | 0.804 | 0.443 | 0.57 | 5 |
| 1.1.0 again (noise sample) | 0.862 | 0.476 | 0.57 | 4 |
| 1.2.0, medium | 0.748 | 0.507 | 0.63 | 8 |
| 1.2.0, high | 0.844 | 0.571 | 0.67 | 7 |
| 1.3.0, medium | 0.768 | 0.603 | 0.87 | 10 |
| 1.3.0, high | 0.765 | 0.674 | 1.01 | 11 |

**By card type,** on 1.3.0 at high against the hybrid:

* selection F1 rises for link (4 cards, 0.467 to 0.571), impact (4, 0.416 to 0.534) and answers
  (8, 0.609 to 0.757), and slightly for internal-link (3, 0.735 to 0.785);
* the one uniqueness card is 0 in both arms;
* the model's underlined share of its own selection falls to 0.98 times the coach's, from the
  hybrid's 1.53.

All of these types have 1 to 8 cards, so no type difference is established.

**What dev can and cannot say.** 1.3.0's length and start-point figures were read off these same 20
dev cards, so its dev gain is partly fitted to them. Effort high helps both candidates. The spec's
rule is judged on held-out selection F1 alone, and no prompt was changed after these results.

### The comparison commands

From this worktree; each takes about 15 seconds. `B` is the committed hybrid, `R` the recordings'
folder. The two variables first:

```zsh
B=tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json; R=${HOME}/.debate-intelligence/t16-select-candidates
```

Then one comparison per run. This one is 1.3.0 at high; the others change the candidate's report name
and its detail folder:

```zsh
uv run --frozen scripts/compare_card_span_reports.py --baseline ${B} --candidate ${R}/dev-replays/card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev.json --split dev --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --detail ${R}/select-1.3.0-high/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

The noise sample's report has the same name as the dev detail that the committed hybrid's own folder
keeps. So its detail folder goes first, or the script reads the hybrid's and stops ("is not of the run
… records (ld-003)"):

```zsh
uv run --frozen scripts/compare_card_span_reports.py --baseline ${B} --candidate ${R}/dev-replays/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6__dev.json --split dev --detail ${R}/noise-select-1.1.0-medium/detail --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

### The held-out blocks need no change

Each held-out block records into its candidate's own root, on the routing copy that root's dev
recording used: same model, same effort. The harness's checks, the folder free of other models and
efforts, therefore pass as they did for dev. None of the recordings needed a card.select repair, so
nothing in the repair route is untested by a dev replay that held-out would newly reach. The noise
sample has no held-out block.

The name clash above affects only the comparison's `--detail` order, not any recording. The PM's
note about where the Claude key is read did not arise: every dev block found it. The four held-out
blocks stand as written, for Thursday 17 December or later, each run once.

## Held-out results and the rule, 2026-12-15 (appended after the PM's review)

The operator ran the four held-out blocks on 2026-12-15, the same day as the dev blocks. Each printed
`record exit=0`, and none was refused. The day's dev spend was $7.24, under the $10 limit, and it was
not a Wednesday. The PM's plan had put held-out on another day, but only to keep each day under the
budget, which held anyway. Held-out was recorded once per candidate and effort, and no prompt changed
after the dev results.

**Replays and committed reports.**

* **Held-out replays.** Each root was replayed on held-out against its recording, into
  `~/.debate-intelligence/t16-select-candidates/heldout-replays`: `this replay reproduces the
  recording`, four of four.
* **Committed reports.** A `--split all` replay of each root wrote the four reports now committed in
  `tests/evals/baselines/card_spans/` (`card.select-<1.3.0|1.2.0>+card.markup-1.1.0__claude-sonnet-5-5[@high]+anthropic.claude-sonnet-4-6`).
  Each reproduces under `--as-recorded` from its cassettes, four of four, and none holds a URL, tag,
  rationale or text.
* **The committed-reports pin.** `COMMITTED_REPORTS_REPRODUCE` lists them.
  `test_every_committed_report_is_listed_with_whether_it_reproduces` failed first with the four
  unlisted, then passed: `-k committed_report` → `1 failed, 12 passed`, then `17 passed`.
* **The noise sample** is not committed. Its name would be the committed hybrid's own `__dev` name,
  which already confused the comparison script once.

**Repairs, held-out.** 1.3.0 had 2 at medium and 1 at high, all card.markup's, on Bedrock Sonnet 4.6.
1.2.0 at high had 1, card.markup's, on the same route. 1.2.0 at medium had 1 repair, and it was
card.select's: `claude-sonnet-5-5` on `anthropic_api` answered it, at medium. That is the first
card.select repair in any t16 recording, answered on card.select's own route as this task sends it,
and the replay accepted it.

**The paired comparison** is in `docs/data/card-span-select-candidates.md`: held-out, all 30 cards
and dev, by card type, the per-card moves by case ID, cut length, the noise floor, and the commands.

### The rule

Held-out selection F1 against the hybrid's 0.569 (10 cards, 10 articles):

| Candidate | Difference | 95% interval | Rule |
|---|---|---|---|
| 1.2.0, high | +0.089 | +0.010 to +0.172 | **met** (improves, interval above zero) |
| 1.3.0, high | +0.056 | -0.058 to +0.145 | not met (spans zero; impact -0.104 on 3 cards) |
| 1.3.0, medium | +0.002 | -0.118 to +0.097 | not met (spans zero; uniqueness -0.243 on 2 cards) |
| 1.2.0, medium | -0.046 | -0.165 to +0.057 | not met |

**card.select 1.2.0 at effort high meets the rule's first branch, and no other candidate meets
either branch.** Dev has not moved: the PM's Q2 ruling sets the version only after the PM rules.

Moving dev to this candidate takes two lines, not one:

* `card_select_version = "1.2.0"` in `config/profiles/dev.toml`;
* `effort: high` on card.select's prompt route in `config/model_routing.dev.yaml`, which is dev's
  routing, not prod's.

At dev's current medium effort, 1.2.0 is worse than the hybrid (-0.046 on held-out, -0.010 on all
30).

What weighs against the pass, all in the data page:

* **Four looks.** Four candidates were tested and one cleared zero, by 0.010.
* **Recording noise.** The interval resamples cards, not recordings. Two recordings of the hybrid
  differ by +0.025 on dev, and 7 of 20 cards moved by more than 0.1 between them.
* **Its other figures do not resolve.** Over all 30 cards 1.2.0 at high is +0.082 (-0.005 to +0.179);
  on dev, +0.079 (-0.044 to +0.219).
* **By type,** its one held-out answers card (`pf-001`) falls 0.111.
* **Cost.** It costs 12% more than the hybrid per 30 cards ($1.75 against $1.56).

1.3.0 at high is the strongest over all 30 cards (+0.093, +0.020 to +0.164, resolved), but the rule
reads held-out alone, and 1.3.0's figures were read from the dev cards.

**Acceptance.** ac2's recordings and comparison are done. Whether dev moves is the PM's ruling, so
ac2 stays NOT RUN and the Goal stays `InProgress` until it is ruled and, if so, made.

### Question for the PM

```text
v1-e09-t16, the dev move (session report, Held-out results and the rule)

card.select 1.2.0 at effort high meets the spec's rule on held-out: selection F1 0.658 against the
hybrid's 0.569, +0.089, interval +0.010 to +0.172 (10 cards). No other candidate meets it: 1.3.0 high
+0.056 spans zero and loses 0.104 on impact; 1.3.0 medium +0.002; 1.2.0 medium -0.046.
Caveats: one of four candidates cleared zero, by 0.010; two recordings of the hybrid itself differ by
+0.025 on dev, which the interval does not include; 1.2.0 high over all 30 cards is +0.082
(-0.005 to +0.179), unresolved; it costs 12% more per card.
Moving dev to it is two lines: card_select_version = "1.2.0" in config/profiles/dev.toml, and
effort: high on card.select's prompt route in config/model_routing.dev.yaml (dev routing only).

  A (recommended): move dev to card.select 1.2.0 at effort high, both lines in this task, with the
     dev-routing test (test_dev_routing.py) red first for the effort; prod and promoted.yaml unchanged.
  B: hold dev on 1.1.0 at medium; a follow-up task records 1.2.0 high and 1.3.0 high again (dev and a
     second held-out sample) before any move.
  C: move the version only (1.2.0 at medium): not supported, it is worse than the hybrid.
  Why A: the rule was set before the recordings so the move would not be argued after them, and it is
  met; dev is the pre-release channel, the move is two lines to undo, and the next recordings measure
  it on dev's own traffic. B is the cautious reading of the caveats above.
```

### Checks after the held-out results

* **Tests for what changed:** `… -m pytest tests/evals/card_spans` → `256 passed in 6.25s`.
* **The docs checks:** `scripts/check_command_blocks.py --base origin/dev` → `OK: no '#' comments in
  790 shell code blocks in 298 Markdown files`; `scripts/check_links.py` → `OK: 4220 relative links
  and anchors in 764 Markdown files`; `scripts/docs_index.py --check-descriptions` →
  `All 79 indexed documents under docs/ have a description`.
* **The affected set: left to CI, because the run hits the 600-second limit.**
  `PYTEST_ADDOPTS="-v" .venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`
  selected `845 of 845 test files`, `25759 items`. At a load average of about 2.5 it reached 96% in
  600 s (`exit=124`): 24,958 passed, 2 xfailed, no error and 4 failed. The slow tier did not start.
  The 4 failures are the `-v`, not the branch:
  * `tests/scripts/test_ci_slow_tests_the_affected_set_reaches.py`, two tests;
  * `tests/scripts/test_validate_dev_workflow.py`, two tests.

  Each runs `pytest --collect-only` in a subprocess and reads its output, and `PYTEST_ADDOPTS`
  reaches that subprocess. Rerun by name without it → `4 passed in 9.85s`; two of them with
  `PYTEST_ADDOPTS="-v"` → `2 failed`. The pull request's CI runs the rest.

## The dev move, 2026-12-15 (appended after the PM's review)

The PM ruled A on 2026-12-15: dev moves to card.select 1.2.0 at effort high in this task,
provisionally. The ruling is a comment in the spec above `constraints.packages`.

### What changed

* `config/profiles/dev.toml`: `card_select_version = "1.2.0"`, with a comment giving the rule, the
  figures and the revert condition.
* `config/model_routing.dev.yaml`: `effort: high` on card.select's prompt route (was `medium`), with a
  comment. Model, provider, `max_tokens` and timeout are unchanged, and so is every class route.
* Docs: `docs/data/card-span-select-candidates.md` records the ruled, provisional move. Two runbook
  passages were corrected (Files changed).

### Red first, then green

The tests were changed before the configuration:

* `tests/evals/card_spans/test_dev_routing.py`:
  * **new:** the committed held-out reports meet the rule for 1.2.0 at high. It runs
    `compare_card_span_reports.compare_reports` on the committed hybrid and candidate reports and
    asserts 10 cards, a difference of +0.089 and an interval low above zero;
  * **new:** dev's profile names the card.select version the moved candidate's report was recorded
    with (1.2.0), and that report's card.markup is 1.1.0;
  * **changed:** dev's card.select route is the one the moved candidate was measured on, at
    `Effort.HIGH`, compared with that report's `prompt_routes`;
  * **changed:** card.markup and model.repair stay on the class route, as in both the hybrid's report
    and the candidate's.
* `packages/debate_core/tests/application/test_card_select_version_setting.py`: dev's committed
  profile names 1.2.0; prod's and test's leave the setting unset.

**Red,** on the unchanged configuration:
`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals/card_spans/test_dev_routing.py packages/debate_core/tests/application/test_card_select_version_setting.py -q -n 0 --tb=line`
→ `3 failed, 12 passed`, each failure for its reason:

* `test_dev_routing_sends_card_selection_on_the_route_the_moved_candidate_was_measured_on`: at
  index 4, `Effort.MEDIUM` against `Effort.HIGH`;
* `test_dev_cuts_with_the_card_select_version_the_moved_candidate_was_measured_with`:
  `KeyError: 'card_select_version'`, absent from dev's profile;
* `test_dev_s_committed_profile_cuts_with_card_select_1_2_0`: `assert None == '1.2.0'`.

The rule test passed on the red run too. It reads committed reports, not configuration.

**Green,** after the two lines, with prod's route test:
`… -m pytest tests/evals/card_spans/test_dev_routing.py packages/debate_core/tests/application/test_card_select_version_setting.py packages/debate_core/tests/integrations/models/test_prod_routes_hold.py -q -n 0`
→ `84 passed in 0.91s`.

### Prod, prod routing and the promotion manifest are unchanged

* `test_prod_and_test_profiles_leave_the_card_select_version_unset[prod]`, and
  `test_prod_refuses_a_card_select_version_and_names_it_both_ways`;
* `test_the_promotion_manifest_still_pins_card_select_at_1_1_0_with_the_cut_s_default`: promoted.yaml
  pins card.select 1.1.0, equal to `CARD_SELECT_VERSION`, which prod cuts with;
* `test_prod_routing_has_no_prompt_route`, and `test_prod_routes_hold.py`: every shipped prompt and
  its repair, 34 calls, resolve on prod's real router stack to the route they had before;
* `git diff origin/dev -- config/model_routing.prod.yaml config/promoted.yaml config/profiles/prod.toml prompts/card/markup*`
  → no lines.

Every other test file that reads dev's routing file or profile:
`… -m pytest tests/evals/card_spans packages/debate_cli/tests/test_cut_command.py packages/debate_cli/tests/test_version.py packages/debate_core/tests/application/test_settings.py packages/debate_core/tests/application/test_settings_environments.py packages/debate_core/tests/application/test_settings_model_profile.py packages/debate_core/tests/integrations/models/test_factory.py packages/debate_core/tests/integrations/models/test_routing_policy.py packages/debate_core/tests/integrations/models/test_usage.py packages/debate_core/tests/integrations/models/test_prompt_routes.py tests/cli/test_launchd_install.py tests/scripts/test_run_card_span_eval_claude_routes.py tests/scripts/test_stamp_build.py -q`
→ `861 passed in 38.34s`. The committed reports still reproduce, because `--as-recorded` takes its
routes from the report, not from dev's routing file.

### The results the move rests on, with every caveat

Held-out selection F1 against the 1.1.0 hybrid's 0.568758 (10 cards, 10 articles, paired by article,
seed 20261215):

| Candidate | Held-out selection F1 | Difference | 95% interval | Rule |
|---|---|---|---|---|
| 1.2.0, high | 0.658 | +0.089 | +0.010 to +0.172 | met |
| 1.3.0, high | 0.625 | +0.056 | -0.058 to +0.145 | not met; impact -0.104 (3 cards) |
| 1.3.0, medium | 0.571 | +0.002 | -0.118 to +0.097 | not met; uniqueness -0.243 (2 cards) |
| 1.2.0, medium | 0.523 | -0.046 | -0.165 to +0.057 | not met |

On dev (20 cards, against the hybrid's 0.530): 1.2.0 high +0.079 (-0.044 to +0.219); 1.3.0 high
+0.111 (+0.015 to +0.208); 1.3.0 medium +0.081 (-0.005 to +0.166); 1.2.0 medium +0.008. A second
recording of the hybrid itself: +0.025 (-0.050 to +0.114).

The caveats the PM asked to be recorded:

* **Only one candidate cleared zero.** Four candidates were tested on held-out, and one cleared zero,
  by 0.010.
* **The hybrid's run-to-run spread on dev is +0.025.** Two recordings of the same prompt on the same
  route differ by that much, and 7 of 20 dev cards (`ld-006`, `pf-022`, `pf-026` up; `ld-016`,
  `pf-010`, `policy-003`, `policy-015` down) moved by more than 0.1. The interval resamples cards, not
  recordings, so it does not include that spread.
* **The all-30-cards interval does not resolve.** Over all 30 cards 1.2.0 at high is +0.082, interval
  -0.005 to +0.179.
* **1.3.0 at high loses on impact.** It is the strongest candidate over all 30 cards (+0.093, +0.020 to
  +0.164), but on held-out it spans zero and its impact cards fall by 0.104.
* **1.2.0 at high costs 12% more.** $1.75 per 30 cards against the hybrid's $1.56, with the most
  output tokens of any run.

By type on held-out, 1.2.0 at high gains on uniqueness (+0.217, 2 cards), link (+0.147, 2) and
internal-link (+0.133, 2) and holds impact (+0.003, 3). Its one answers card (`pf-001`) falls 0.111.

### The move is provisional

If the next dev recordings put 1.2.0 high's selection F1 below the hybrid's, the PM reverts both
lines.

**The threshold, flagged for the PM.** The ruling gives the hybrid's figure as 0.568704. The committed
hybrid report's held-out macro selection F1 is 0.5687578793424348 (0.568758), and the paired
comparison's baseline mean is the same. The two differ by 0.000054. This report and the comments use
the committed figure; the spec's comment gives both. A one-line amendment to the ruling would settle
which one applies. The difference cannot change a decision unless a recording lands between the two.

### Checks after the move

* **Static checks:** `uv run ruff format --check .` → `2354 files already formatted`;
  `uv run ruff check .` → `All checks passed!`; `uv run pyright` (whole project) → `0 errors`;
  `uv run lint-imports` → `22 kept, 0 broken`; `scripts/check_thin_handlers.py` → OK;
  `uv run scripts/validate_specs.py` → OK. Docs: `check_links.py` → `OK: 4224 relative links and
  anchors`; `check_command_blocks.py --base origin/dev` → `OK: no '#' comments in 790 shell code
  blocks`; `docs_index.py --check-descriptions` → all 79 described.
* **The affected set, first run:** `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`
  → `845 of 845 test files`, `25761 items`. It stopped at the 600-second limit at 97% (`exit=124`,
  02:11 to 02:21), with 6 failures pytest did not get to name.
* **The affected set, second run, to name them.** The same command with a scratch plugin (outside the
  repository, through `PYTHONPATH` and `PYTEST_ADDOPTS="-p failure_log"`). The plugin appended each
  failure's id to a file as it was reported. It stopped at 97% again (02:24 to 02:34) and named 8:
  * **6 were the dev move's.** In `tests/smoke/test_cut_smoke.py`, `cut` on the build as `dev` asked
    for card.select 1.2.0, and the smoke had planted only the 1.1.0 answer
    (`MISSING_FIXTURE_ERROR … card.select@1.2.0`). Fixed in the smoke (Deviation 3). Rerun by name:
    `… -m pytest tests/smoke/test_cut_smoke.py -n 0` → `10 passed`. The whole smoke suite with the
    CLI tests that read dev's routing and profile (`test_doctor_routing_file`, `test_doctor_claude`,
    `test_doctor_providers`, `test_config_command`, `test_app`) → `330 passed in 189.60s`.
  * **2 were the plugin's.** `test_affected_tests.py::test_run_runs_the_selection_and_exits_with_pytests_status`
    and `test_ci_slow_tests_the_affected_set_reaches.py::test_a_planted_break_only_a_slow_test_sees_passes_the_parts_and_fails_the_slow_job`
    run pytest in a subprocess, which `PYTEST_ADDOPTS` reaches. Rerun by name without the plugin, they
    passed with the smoke tests (`6 failed, 6 passed`, the 6 failures all the smoke's, before its fix).
  * The 3 failures in `.pytest_cache`'s `lastfailed` (`tests/integration/test_e2e_research.py`) were
    written by another pytest process during the run, not by the main tier, which leaves `slow` tests
    out. Rerun by name with `-m slow` → `3 passed`.
* **The part neither run reached.** The test files in the last 3.5% of the main tier's collection
  order, run by name: the 22 outside `tests/smoke` → `1324 passed in 22.39s`; `tests/smoke` above.
* **Left to CI: the slow tier.** It starts after the main tier, which takes more than 600 seconds
  alone, because `settings.py` reaches the root conftest and the whole selection is affected. The pull
  request's CI runs it.

## PM review (final)

**Verdict:** ACCEPTED

**Reviewed by / date:** PM, 2026-12-15. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* **Deviation 3: accepted.** `tests/smoke/test_cut_smoke.py` is added to `constraints.packages`, with
  this ruling as a comment. Planting the answer for each card.select version a dev build may ask for
  is the right fix, since validate-dev runs the same smoke.
* **Threshold: the committed figure applies.** The revert condition is dev selection F1 for card.select
  1.2.0 at high below 0.568758. The spec's comment gives only that figure.
* `uv run scripts/validate_specs.py` → `OK: 727 files, 41 epics, 664 tasks, 22 releases`, after both
  spec changes (commit `3db5b00`).

