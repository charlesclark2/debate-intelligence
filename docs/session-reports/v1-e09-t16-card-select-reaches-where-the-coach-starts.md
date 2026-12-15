# Session report: v1-e09-t16-card-select-reaches-where-the-coach-starts

| | |
|---|---|
| Task | `v1-e09-t16-card-select-reaches-where-the-coach-starts` — A card.select version cuts where the coach starts and as long as the coach cuts, on Sonnet 5.5 |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t16-card-select-reaches-where-the-coach-starts.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t16-card-select-reaches-where-the-coach-starts.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t16-card-select-reaches-where-the-coach-starts` |
| Session status | PARTIAL: the code and ac1 are done; ac2 waits on the operator's recordings and on the PM's answers below. The Goal stays `InProgress`. <!-- COMPLETE / PARTIAL / BLOCKED --> |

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

**What is left for ac2:**

* the operator records nine runs (blocks under Operator follow-ups). That is dev and held-out for
  each candidate at each effort, plus one more dev recording of the 1.1.0 hybrid for the noise floor;
* the session replays the recordings and records the paired comparison in docs/data;
* the PM rules on Q1 to Q3 below.

**What the PM should look at first:**

* **Q2: dev has no way to run a card.select version other than prod's.** `CARD_SELECT_VERSION` is
  pinned together with `config/promoted.yaml`, which this task may not change. If a candidate wins
  under the rule, moving dev needs a small mechanism that does not exist yet.
* **Q1: the repair route and the harness checks are outside `constraints.packages`.** They live in
  `debate_core.integrations.models` and `scripts/run_card_span_eval.py`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-select-reaches-where-the-coach-star` (Select reaches the coach start) | Code done; recordings pending | Red first: 16 failed and 1 import error, then green. 11 mutants, all caught (one after a test was added). The node's own criterion passes. The comparison waits on the operator's recordings (ac2). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each candidate is registered and locked, with tests on fake fixtures shown failing first for the repair route and any contract change | PASS | **Registered and locked:** `uv run --frozen scripts/lock_prompts.py` → `locked card.select@1.3.0`. 1.2.0 was locked by v1-e09-t09. `test_each_select_candidate_is_released_and_locked_with_its_body[1.3.0/1.2.0]` passes. **Red first**, with 1.3.0's file moved aside and nothing implemented: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_repaired_prompt.py packages/debate_core/tests/application/test_card_select_candidates.py packages/debate_core/tests/integrations/models/test_prompt_routes.py tests/evals/card_spans/test_card_span_runner.py -q -n 4 --tb=line` → `16 failed, 115 passed, 1 error`. The breakdown is under [The red run](#the-red-run). **No contract change:** `CardSelection` and the other schemas are untouched (Decisions). **Green:** `… -m pytest packages/debate_core/tests/application/test_repaired_prompt.py packages/debate_core/tests/application/test_card_select_candidates.py packages/debate_core/tests/integrations/models tests/evals/card_spans -q -n 4` → `953 passed in 84.98s`. |
| ac2: the operator records dev and held-out per candidate and effort, the paired comparison against the 1.1.0 hybrid is in docs/data, and dev moves only on the ruled rule | NOT RUN | The recordings are live model calls, which only the operator makes. The nine blocks are under [Operator follow-ups](#operator-follow-ups). After them the session replays each root offline, commits the split-all reports, and runs `scripts/compare_card_span_reports.py` (t15's paired bootstrap, by article, seed 20261215) for each candidate against the 1.1.0 hybrid, into docs/data. Dev's move needs the PM's answer to Q2 as well as the rule. |
| Node: `uv run pytest packages/debate_core/tests -k "select or selection"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests -k "select or selection"` → `226 passed in 77.17s` |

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
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit; left to CI for that reason.** It ran 93% of `12377 items` on `11 workers` with no failure and no error, then `hard_stop: stopped the run at its 600-second limit` (`exit=124`). The set is `410 of 843 test files (48.6%) chosen in 34.6 s from 17 changed files`, because the root conftest imports `fake_router`, which imports `structured_output.py`. The branch touches no shared test ground (no conftest, no `debate_core.testing`). The machine's load average was 27 to 56 on 11 cores during the run, from other sessions' work. The pull request's CI runs the same set. |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| `scripts/check_command_blocks.py --base origin/dev`, `scripts/check_links.py`, `scripts/docs_index.py --check-descriptions` | `OK: no '#' comments in 783 shell code blocks … (1 session reports changed since origin/dev)`; `OK: 4218 relative links and anchors in 759 Markdown files`; `All 78 indexed documents under docs/ have a description` |
| `uv run --frozen pyright` (the whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen ruff format --check .` and `ruff check .` | `2347 files left unchanged`; `All checks passed!` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |

## Files changed

* **`packages/debate_core/src/debate_core/application/structured_output.py`**: `repaired_prompt_id`
  reads the prompt a `model.repair` call repairs from its `failed_prompt` variable.
* **`packages/debate_core/src/debate_core/integrations/models/`**:
  * `routing_policy.py`: `routed_prompt_id`, the prompt whose route a call takes;
  * `provider_dispatch.py`: `PromptRouteRouter` sends by it;
  * `usage_router.py`: the budget's pricer prices by it.

  Outside `constraints.packages` (Deviation 1).
* **`prompts/card/select@1.3.0.md`** and **`prompts/prompts.lock.json`**: the new version, locked.
* **`config/model_routing.dev.yaml`**: comment only. A card.select repair now goes on card.select's
  route. None of the hybrid's five recorded repairs was card.select's.
* **`scripts/run_card_span_eval.py`** (outside `constraints.packages`, Deviation 1): `held_to`, the
  effort checks, and the effort in a report's name.
* **`tests/evals/card_spans/runner.py`**: a call's record names the prompt it repairs and its effort.
* **Tests:**
  * `packages/debate_core/tests/application/test_repaired_prompt.py` and
    `test_card_select_candidates.py` (new);
  * `packages/debate_core/tests/integrations/models/test_prompt_routes.py`;
  * `tests/evals/card_spans/test_card_span_runner.py` and `test_dev_routing.py`.
* **`docs/runbooks/claude-api-provider.md`** (outside `constraints.packages`, Deviation 1): its
  sentence on where a repair goes was wrong after this change.

Not changed: `config/promoted.yaml`, `config/model_routing.prod.yaml`, card.markup and its prompts,
`CardSelection` and every other schema, every committed report and golden fixture.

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

   See Q1.
2. **The repair route is general, not only card.select's.** Every repair goes on the route of the
   call it repairs when that prompt has a route of its own. Otherwise it takes `model.repair`'s own
   prompt route when the file gives one, and the class route when it does not. `prompts/README.md`
   already said a repair "runs on that call's route"; t12's prompt routes had made that false for
   card.select.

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
  the re-test measures t09's wording on a new model. A 1.2.1 without that line is Q3.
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
3. Apply the spec's rule to held-out selection F1 and its interval, with the by-type rows. Dev moves
   only as the PM's answer to Q2 allows.

## Follow-up work

* **A per-environment card prompt version** (Q2), if the PM prefers it as its own task.
* **`doctor --routing-file` and the first call still read class routes only** (from v1-e09-t12's
  follow-ups). Since this task, the hybrid's card.select repairs also go to Sonnet 5.5, which doctor
  does not show.

## Questions for the PM

Paste-ready for the PM:

```text
v1-e09-t16 questions (session report, Questions for the PM)

Q1. Scope: the repair route and the harness checks are outside constraints.packages.
  The router (debate_core.integrations.models: provider_dispatch, routing_policy, usage_router) is
  where a call's route is chosen and priced; the application layer only reads which prompt a repair
  repairs. scripts/run_card_span_eval.py must hold a select repair to Sonnet 5.5, and the same
  prompts recorded at two efforts, or it refuses the candidates' recordings. One runbook sentence
  (docs/runbooks/claude-api-provider.md) was wrong after the change.
  A (recommended): amend constraints.packages to add debate_core.integrations.models,
     scripts/run_card_span_eval.py and docs/runbooks, with this ruling as a comment.
  B: move the change into its own upkeep task and record the candidates with repairs on Sonnet 4.6.
  Why A: the spec asks for the repair route; B records a configuration the spec does not want.

Q2. How does dev move its select prompt if a candidate wins under the rule?
  Today CardSelector's default (CARD_SELECT_VERSION, 1.1.0) is pinned together with
  config/promoted.yaml, which this task may not change, and every environment cuts with it.
  A (recommended): a dev-only setting naming the card.select version (in config/profiles/dev.toml),
     read when the cut command builds its CardSelector; prod and the promotion manifest unchanged.
     Built in this task, tests red first, only if the rule says move.
  B: this task records the decision only; a follow-up task builds the setting and moves dev.
  C: none; dev moves at the next promotion with prod.
  Why A: the spec's "dev's select prompt moves" has no other way to happen without touching
  promoted.yaml, and the change is small and testable.

Q3. The second candidate is card.select 1.2.0 exactly as released, including its
    "Answer by calling the tool once." line, which the json_schema path has no tool for.
  A (recommended): keep 1.2.0 unchanged, a clean re-test of t09's wording on 5.5.
  B: register 1.2.1 = 1.2.0 without that line, and record it instead.
  Why A: it is the spec's "1.2.0's wording", and the tool line is one of the differences 1.3.0 tests.
```

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
