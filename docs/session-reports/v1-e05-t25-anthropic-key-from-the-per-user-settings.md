# Session report: v1-e05-t25-anthropic-key-from-the-per-user-settings

| | |
|---|---|
| Task | `v1-e05-t25-anthropic-key-from-the-per-user-settings` — An installed build reads the Anthropic API key from the user's own settings, so it runs outside the checkout |
| Spec | [`plan_specs/v1/e05-model-router/t25-anthropic-key-from-the-per-user-settings.yaml`](../../plan_specs/v1/e05-model-router/t25-anthropic-key-from-the-per-user-settings.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t25-anthropic-key-from-the-per-user-settings` |
| Session status | COMPLETE (code and docs); Goal left `InProgress`, because ac2's operator run can only happen after merge |

## Summary

`~/.debate-research/dev.env` now supplies `DEBATE_PROVIDERS__ANTHROPIC_API_KEY`, so an installed dev
build run from the home folder, outside any checkout, reaches `anthropic_api`. This follows the PM's
ruling 1(b) of 2026-12-12, which reverses v1-e05-t23's refusal. `~/.debate-research/prod.env` still
refuses the key by name, saying prod's routes do not use `anthropic_api`. Precedence is unchanged: a
variable in the environment wins, then the checkout's (or working folder's) `.env`, then the per-user
file. A test pins each step. `doctor --claude` now names the source that supplied a set setting
(`env:…`, `dotenv:<path>` or `user-env:~/.debate-research/dev.env`) and prints no form of the key:
not whole, not masked, not in part. The runbook gives the mode-600 rule and a paste-safe block that
moves the key out of the main checkout's `.env`. ac2, the coach's `doctor --claude` from his home
folder, needs a dev pre-release that includes this branch, so it is NOT RUN and the Goal stays
`InProgress`. The PM should look first at the Deviation: `debate_core.integrations.claude_platform`
was edited, and the spec does not list it. The affected set is every test file, because the root `conftest.py`
imports `settings.py`. The 600-second bound stopped it twice on a loaded Mac, at 92% and then 97% of
the default part, so it is left to the pull request's `ci`. Run 1 found two failures that already
existed without this branch: a logging leak in a `debate_api` test. It is fixed, test-only.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `anthropic-key-from-the-per-user-settings` (Key from per-user settings) | Done | Tests committed red first (68ae7d4), then the implementation (ad23da5); the node's criterion passes |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: outside any checkout, an installed build with the key only in the per-user file reaches `anthropic_api`; the environment wins over the file; doctor names the source and masks the key; tests shown failing first | PASS | Red, at 68ae7d4, against a skeleton that exposed the new names with the old behaviour (key refused in every file, no `source` on a finding): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 0 -q --tb=line packages/debate_core/tests/application/test_settings_user_credentials.py packages/debate_core/tests/integrations/claude_platform/test_claude_settings.py packages/debate_core/tests/integrations/claude_platform/test_reachability.py packages/debate_cli/tests/commands/test_doctor_claude.py` → `21 failed, 65 passed`. Each failure was the missing behaviour: the dev file refusing the key (`ConfigurationError … is not read from this file. The Claude API key spends money…`), the prod reason not naming `anthropic_api`, the name lists, `KeyError: 'source'`, the dev hint not naming the file. Green, same files plus the rest of the settings, Claude adapter and doctor tests: `… pytest -q packages/debate_core/tests/application/test_settings*.py packages/debate_core/tests/integrations/claude_platform/ packages/debate_cli/tests/commands/test_doctor*.py packages/debate_cli/tests/commands/test_plain_doctor_reaches_no_network.py` → `491 passed in 39.02s`. The tests: `test_an_installed_build_outside_any_checkout_reaches_anthropic_api_with_the_per_user_key` (stamped dev build, `DEBATE_ENV` unset, `find_repository_root()` is `None`, `GET /v1/models` sent with the file's key over a mock transport) and `test_an_installed_build_s_anthropic_api_router_is_bound_to_the_per_user_key` (the factory the composition root uses binds the file's key); precedence `test_an_exported_claude_api_key_wins_over_dev_s_file`, `test_a_dotenv_claude_api_key_wins_over_dev_s_file`, `test_an_exported_claude_api_key_wins_over_the_dotenv`, plus the two CLI ones naming `env:` and `dotenv:<path>`; doctor `test_the_row_names_the_per_user_file_as_the_key_s_source_and_never_the_key`, with every CLI test asserting no four consecutive characters of any key appear in stdout or stderr. |
| ac2: the runbook says where to put the key, and the coach's `doctor --claude` from his home folder passes (operator) | NOT RUN (runbook part done) | The runbook's "The API key" section says `~/.debate-research/dev.env`, mode 600, and that the loader refuses the file unread when its group or others have any permission. A block moves the key from the main checkout's `.env` without printing it. The coach's run needs an installed dev build that includes this branch, which exists only after merge and the next dev pre-release: see Operator follow-ups. |
| Node criterion: Key from per-user settings tests pass (`uv run pytest packages/debate_cli/tests -k "doctor or anthropic or settings"`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_cli/tests -k "doctor or anthropic or settings" -q` → `139 passed in 13.00s` |

### Checks before the report

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped by the 600-second bound twice; left to the pull request's `ci`.** `settings.py` is imported by the root `conftest.py`, so the selection is every file: `831 of 831 test files (100.0%) chosen`, 25,459 tests in the default part. Other sessions on the Mac kept the load average at about 20 to 50. Run 1 reached 92% of the default part and showed two failures (see below). Run 2, after the fix, reached 97% with no failure. The slow part never started in either run. The changed test files hold no slow test (`-m slow` over them → `no tests ran`). |
| `uv run --frozen ruff format --check .` | `2319 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 78 CLI command and API route handlers within 25 statements` |
| `scripts/check_command_blocks.py`, `scripts/check_links.py`, `scripts/docs_index.py --check-descriptions` | OK (767 shell blocks, no `#` comments; 4188 links and anchors; 76 documents described) |
| `uv run scripts/validate_specs.py` | `OK: 716 files, 41 epics, 653 tasks, 22 releases` |

### The two failures run 1 found, which already existed without this branch

Run 1 failed `test_search_index_holder_app_log.py::test_at_a_replacement_the_directory_total_is_the_peak_both_files_before_the_old_one_goes`
and `::test_a_lease_that_only_reads_a_card_logs_no_search_time`. A verbose rerun in the script's own
file order failed the same two, on worker gw2. Running gw2's 20 files in order in one process
(`-n 0`) reproduced it (`2 failed, 694 passed`), and it failed the same way with this task's four
source files put back to the pre-task commit 4e6f4cb: it already existed without this branch. Pairing
the failing file with each earlier file narrowed it to one test, `packages/debate_api/tests/test_session_lifetimes.py::test_the_app_refuses_to_start_on_the_placeholder_keys`.
It calls `create_app_from_environment()`, which first runs `configure_app_logging()`. That adds a
root handler and sets the index holder's logger to INFO for the whole process, and the test never
undid it, so the holder's app-log tests later in the same worker also captured lines from their
fixtures. Fix (a0f8019): a `logging_as_it_was` fixture in that test file restores the root handlers
and level and the `INFO_LOGGERS` levels, as `test_app_logging.py`'s `bare_logging` does. After the
fix, the pair → `31 passed`, gw2's sequence → `696 passed`, and both failing tests pass by name.

### Planted breaks

Five mutants, one at a time, against the four changed test files (`-n 0`). Each file was restored
from HEAD afterwards and the tree was clean:

| Mutant | Caught by |
|---|---|
| Prod's file reads the key (exclusions ignore the environment) | 5 tests, among them `test_prod_s_file_refuses_the_claude_api_key_by_name_because_prod_routes_do_not_use_it` and the CLI's `test_an_installed_prod_build_refuses_the_key_in_its_per_user_file_unread` |
| Every environment's file lists the key as readable | 4 tests, among them `test_prod_s_file_names_its_own_credentials_when_refusing_another_name` |
| Per-user file above the `.env` in the layer order | 3 tests: `test_a_dotenv_wins_over_the_file`, `test_a_dotenv_claude_api_key_wins_over_dev_s_file`, the CLI's `dotenv:<path>` test |
| The finding carries no source | 6 tests, in the reachability and CLI files |
| The doctor row drops the source | `test_the_row_names_the_per_user_file_as_the_key_s_source_and_never_the_key` |

## Files changed

* `packages/debate_core/src/debate_core/application/settings.py`: `DEV_ONLY_USER_CREDENTIALS` holds
  the key with prod's refusal reason, and the key is no longer in `USER_CREDENTIAL_EXCLUSIONS`.
  `user_credential_variables(environment)` and `user_credential_exclusions(environment)` decide what
  each environment's file reads and refuses, and the per-user layer is told the environment. The
  module docstring and the `anthropic_api_key` description are updated.
* `packages/debate_core/src/debate_core/integrations/claude_platform/reachability.py`: a finding has
  `source`, the settings' own label, for a set setting. The missing-key hint names
  `~/.debate-research/dev.env (mode 600)` in dev only. `errors.py`: the missing-key refusal mentions
  dev's file.
* `packages/debate_cli/src/debate_cli/commands/doctor.py`: the row reads
  `providers.anthropic_api_key from <source>: <summary>`; the docstring is updated.
* Tests: `test_settings_user_credentials.py`, `test_claude_settings.py`, `test_reachability.py`,
  `test_doctor_claude.py`; and `packages/debate_api/tests/test_session_lifetimes.py` (the logging leak above).
* Docs: `docs/runbooks/claude-api-provider.md` (where the key goes, its mode, the move block, the
  rules, the doctor row's source, the home-folder check) and `docs/guides/provider-credentials.md`
  (the file's names rule).

## Deviations from the spec

* **`debate_core.integrations.claude_platform` was edited, and `constraints.packages` does not list
  it** (it lists `debate_core.integrations.models`). The `doctor --claude` finding, its hint and the
  missing-key refusal live in `claude_platform/reachability.py` and `errors.py`, so naming the key's
  source there keeps the logic in `debate_core`, as CLAUDE.md asks. The other way, the CLI adding the
  source in `doctor.py`, would still have left the hint saying ".env or the environment". The changes
  there are a `source` field (an additive JSON key under `claude_providers`, which no smoke check
  pins) and two message texts. Its tests are under `packages/debate_core/tests`, which is listed. The
  PM may want to add the package to the spec.

* **A test file outside the task's packages was changed:** `packages/debate_api/tests/test_session_lifetimes.py`,
  to fix the test-isolation failure above, which the brief's "fix every failure" covers. The change
  is test-only, with no source change in `debate_api`.

## Decisions and assumptions

* **"Masks the key" (ac1) is read as "prints no form of it"**, per the session brief: doctor prints
  the source label only. The CLI tests check that no four consecutive characters of any test key
  appear in stdout or stderr. That rules out a masked tail like `…7Qw2`, not only the whole key.
* **Where the dev-only rule lives:** a mapping from name to the reason other environments refuse it
  (`DEV_ONLY_USER_CREDENTIALS`), beside the existing tuple and exclusions. The existing completeness
  test now requires every secret provider setting to be in exactly one of the three, and, per
  environment, in exactly one of "read" or "refused".
* **Prod's reason is checked against the routing file:** `test_prod_s_routing_file_names_no_anthropic_api_route`
  parses `config/model_routing.prod.yaml` and requires every `provider:` to be `bedrock`. A later
  task that routes prod to `anthropic_api` fails there and has to revisit the refusal.
* **The hint is environment-aware:** in dev it names `~/.debate-research/dev.env (mode 600)`; in prod
  and test it keeps ".env or the environment", since neither reads the key from a per-user file.
* **Permissions:** nothing new was needed. The loader already refuses the file unread when its group
  or others have any permission (0o077, judged with `fstat` before any byte is read), with the
  `chmod 600` cure. `test_dev_s_file_holding_the_claude_api_key_is_refused_unread_when_others_may_read_it`
  pins that for a file holding the key, and the runbook says so.
* **A consequence the PM should know:** every dev command on the coach's Mac now finds the key from
  any folder, task worktrees included. Agent sessions never make real calls, and tests never read
  the real file: the root conftest points the per-user folder at a missing one, and
  `test_every_test_s_per_user_folder_is_one_that_does_not_exist` checks it. Still, a `debate-research`
  command run in a worktree with a route on `anthropic_api` could now spend. The tool's budget and
  the Console spend limit hold it, as before. The runbook's rules say this.
* Evidence sync, store sync, bucket mode and every route are untouched.

## Operator follow-ups

These come after this branch is merged into `dev` and a dev pre-release containing it is published.
Run them in order. Each is short, under a minute except the install, which takes about 2 minutes.

**1. Find the newest dev pre-release and check it contains this task** (about 10 seconds).
Where: your Mac, in this task's worktree, or any up-to-date worktree of the repository.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e05-t25-anthropic-key-from-the-per-user-settings
TAG="$(gh release list --repo charlesclark2/debate-intelligence --limit 1 --json tagName --jq '.[0].tagName')"
git fetch origin tag "$TAG" --no-tags
git show "${TAG}:packages/debate_core/src/debate_core/application/settings.py" | grep -c 'DEV_ONLY_USER_CREDENTIALS: Final' && echo "TAG=$TAG has v1-e05-t25" || echo "STOP: $TAG has no v1-e05-t25; wait for the dev pre-release after its merge"
```

Success: `1`, then `TAG=<tag> has v1-e05-t25`.

**2. Install it** (about 2 minutes). Where: the same shell, which has `TAG` set.

```zsh
if [ -z "$TAG" ]; then echo "STOP: TAG is not set; run the block above first"; else scripts/install_channel.sh "$TAG" 2>&1 | tail -5; fi
```

Success ends with `Installed debate-research <version> from <tag> at <path>.`

**3. Move the key into `~/.debate-research/dev.env`** (seconds). Where: a new terminal on your Mac.
This is the runbook's block. It prints a count and the file's mode, never the key. It stops if a
`DEBATE_` variable is set or if the file already sets the key.

```zsh
if env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this shell. Open a new terminal, or unset it, then paste this block again."
elif grep -qE '^(export[[:space:]]+)?DEBATE_PROVIDERS__ANTHROPIC_API_KEY=' ~/.debate-research/dev.env 2>/dev/null; then
  echo "STOP: ~/.debate-research/dev.env already sets DEBATE_PROVIDERS__ANTHROPIC_API_KEY; this block never adds a second line."
else
  mkdir -p ~/.debate-research
  test -e ~/.debate-research/dev.env || (umask 077 && touch ~/.debate-research/dev.env)
  chmod 600 ~/.debate-research/dev.env
  if [ -s ~/.debate-research/dev.env ] && [ -n "$(tail -c 1 ~/.debate-research/dev.env)" ]; then echo >> ~/.debate-research/dev.env; fi
  grep -E '^(export[[:space:]]+)?DEBATE_PROVIDERS__ANTHROPIC_API_KEY=' /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence/.env >> ~/.debate-research/dev.env
  echo "~/.debate-research/dev.env now holds $(grep -cE '^(export[[:space:]]+)?DEBATE_PROVIDERS__ANTHROPIC_API_KEY=' ~/.debate-research/dev.env) key line(s), mode $(stat -f %Sp ~/.debate-research/dev.env)"
fi
```

Success: `~/.debate-research/dev.env now holds 1 key line(s), mode -rw-------`.

**4. The doctor check from the home folder** (ac2; a few seconds, one unbilled `GET /v1/models`).
Where: the same terminal.

```zsh
cd ~ && debate-research doctor --claude
```

Success: the `Claude anthropic_api` row reads `providers.anthropic_api_key from
user-env:~/.debate-research/dev.env: the key is accepted (GET /v1/models)`. Paste that row back. It
holds no key. Once it passes, the PM can set the Goal to `Succeeded`.

## Follow-up work

* The PM may add `debate_core.integrations.claude_platform` to this spec's `constraints.packages`
  (see Deviations).
* The runbook's "Where things stand (2026-12-11)" table keeps its date and state; the coach can
  update the state once step 4 passes.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-14

**Notes:**

Accepted. Commit this verdict, `scripts/task sync` (dev moved by specs-only PM batches), then
`scripts/task pr --partial`: the Goal stays `InProgress` until ac2, the coach's `doctor --claude`
from his home folder on a dev pre-release that carries this, is recorded.

1. **Built as ruled.** The key is read from `~/.debate-research/dev.env` only; prod's file refuses it
   by name with the routing reason, and a test ties that reason to the prod routing file. Precedence
   (environment, then `.env`, then the per-user file) is pinned step by step. Doctor names the source
   and prints no form of the key, checked down to any four consecutive characters. Red first (21
   failures, each the missing behaviour), five mutants each caught. The loader's existing mode check
   covers the file, and the runbook says so.
2. **Deviation 1, `debate_core.integrations.claude_platform`: accepted.** The finding, its hint and the
   refusal live there, and keeping the logic in debate_core is right. The PM adds the package to the
   spec in the next batch.
3. **Deviation 2, `debate_api/tests/test_session_lifetimes.py`: accepted.** A pre-existing logging leak
   between tests in one worker, proven to fail without this branch, fixed test-only with the same
   restore fixture `test_app_logging.py` uses. Good diagnosis.
4. **The consequence noted** (any dev command from any folder now finds the key) is accepted: the
   budget guard and the Console spend limit cap it, tests never read the real file, and sessions make
   no real calls.
5. **The affected set** is every file through the root conftest; it stopped at the bound at 97% with no
   failure after the fix (agreement 10's second case). Left to CI.
6. **Operator follow-ups 1 to 4 are accepted as written**; the PM records ac2 from step 4's row.

## Operator records (recorded by the PM, 2026-12-15)

Added by the PM. Nothing above is changed, and this section is not a review.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac2: doctor run from the home folder reads the key from the per-user file | NOT RUN (operator) | PASS | 2026-12-14 (CT), on `v1.1.0-dev.532`: the key line was copied into `~/.debate-research/dev.env` (1 key line, mode `-rw-------`), and `cd ~ && debate-research doctor --claude` printed `Claude anthropic_api: providers.anthropic_api_key from user-env:~/.debate-research/dev.env: the key is accepted (GET /v1/models)`. `claude_platform_aws` reports no workspace id, as expected (v1-e05-t24) |

The Goal is `Succeeded`. The spec's packages gain `debate_core.integrations.claude_platform`, the deviation the PM accepted.
