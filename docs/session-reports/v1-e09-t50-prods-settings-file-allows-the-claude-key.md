# Session report: v1-e09-t50-prods-settings-file-allows-the-claude-key

| | |
|---|---|
| Task | `v1-e09-t50-prods-settings-file-allows-the-claude-key` — Prod's own settings file may hold a Claude API key, and only the card prompts may use it |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t50-prods-settings-file-allows-the-claude-key.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t50-prods-settings-file-allows-the-claude-key.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t50-prods-settings-file-allows-the-claude-key` |
| Session status | COMPLETE |

## Summary

Prod's settings file, `~/.debate-research/prod.env`, may now hold `DEBATE_PROVIDERS__ANTHROPIC_API_KEY`, with the checks
`dev.env` has: refused unread when anyone else has a permission on it, and hidden wherever settings are shown. A new test holds
every prod call to Bedrock except `card.select`, `card.markup`, `card.mark_again` and their repairs, and names any other call
that leaves. Prod's routing file is unchanged, and all 74 calls it routes go to the same Bedrock models with a key set as
without one. The runbook gives the coach the steps for prod's workspace, limit and key, and says not to make the key until a
route is ready.

**Look at first:** the ruling needed on `card.select_again`, under Follow-up work. No key was created, read or printed, no live
call was made, and no route, pin, prompt or threshold changed. This is not a decision to move prod.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prods-settings-file-allows-the-claude-k` (Prod's Claude key allowed) | Done | Tests first, shown failing, then the code, then the texts and the runbook |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: prod.env's Claude key is read, hidden wherever settings are shown, and refused from a file others can read, by tests shown failing first | PASS | See "Shown failing first" below. Now green in `test_settings_user_credentials.py` (54 passed) and `test_doctor_claude.py` (11 passed) |
| ac2: a prod routing file that sends any call but the card prompts and their repairs off Bedrock fails a test that names the call, shown failing first | PASS | `test_prod_routes_hold.py`: 8 of its 10 new cases failed against a check that refused nothing, and all pass now. Routes planted in prod's own file fail it by name (below) |
| ac3: the runbook gives the coach the steps for prod's workspace, limit and key, and says when to do them | PASS | [Prod's key, only when a route is ready to use it](../runbooks/claude-api-provider.md#prods-key-only-when-a-route-is-ready-to-use-it). `check_command_blocks.py`, `check_links.py` and `docs_index.py --check-descriptions` pass |
| Node: Prod's Claude key allowed checks pass | PASS | The node's two test files, in the run of the changed files' tests: 537 passed in 11.70 s |

### Shown failing first

The changed tests ran against the unchanged code, with the routing check written to refuse nothing: **14 failed, 382 passed**.

| What failed | Why |
|---|---|
| Prod's file supplies the key; the list of names; the names a refusal gives; every secret setting is decided | `prod.env line 1: DEBATE_PROVIDERS__ANTHROPIC_API_KEY is not read from this file` |
| An installed prod build's `doctor --claude` | The same refusal, exit 1 |
| The missing-key hint in prod | It named no per-user file |
| Eight cases of the routing check | It named nothing |

**Four checks could not fail first, so each was broken on purpose instead:**

| Check | Break | Result |
|---|---|---|
| Prod's file refused when others may read it. The old code already did, since it reads the mode before any name | The mode check removed | 4 failed, prod's two among them: `DID NOT RAISE ConfigurationError` |
| Exactly six calls may leave Bedrock | `card.mark_again` and its repair dropped from the list | Failed, with `card.mark_again` first in the difference |
| The key is hidden | Secrets shown in `redacted_dict` | 2 failed, prod's among them |
| Prod's own routing file obeys the rule. It does today | A route for `landscape.classify_position` planted in it | Failed: `prod sends these off Bedrock, which ADR-0023 does not allow: landscape.classify_position, landscape.classify_position's repair, prompt_routes.landscape.classify_position` |
| The same | `high_volume` moved to the Claude API | Failed, naming both landscape prompts, `search.claim`, `search.expand`, `cite.choose`, each one's repair and `routes.high_volume` |
| The same | `card.select` and `card.markup` moved, which is allowed | Passed |

Every break was undone, and `config/` has no difference from `dev`.

### With prod's file as it is, no call goes anywhere new

* A one-off run sent each of the 74 calls the repository can make (every prompt version and its repair) through the real router
  stack over prod's file, without a key and then with an invented one in `prod.env`. The routes were identical. The only
  provider was `bedrock`, and the only models Haiku 4.5 and Sonnet 4.6.
* `test_prod_s_own_file_sends_no_call_off_bedrock_but_the_card_prompts` runs prod's file with a key set.
  `test_prod_s_routing_file_names_no_anthropic_api_route` still says that nothing leaves today.

## Files changed

**Code**

* `debate_core/application/settings.py`: the key joins `USER_CREDENTIAL_VARIABLES`. `DEV_ONLY_USER_CREDENTIALS`,
  `user_credential_variables` and `user_credential_exclusions` are deleted, since both files now hold the same names.
* `debate_core/integrations/claude_platform/reachability.py` and `errors.py`: where to put a missing key.

**Every text corrected that said prod has no use for the key, or that only dev's file holds it**

| Where | What it said |
|---|---|
| `settings.py`, the refusal message | "a prod run has no use for the Claude API key" (deleted) |
| `settings.py`, the module's text and the notes on the credential names | Only dev's file holds it; prod's refuses it |
| `settings.py`, the setting's description | "prod's per-user file refuses it"; its spend limit matches dev's budget |
| `reachability.py`, the hint and its note | No environment but dev reads the key from its file |
| `errors.py`, the missing-key message and the note on the variable | Only dev's file, or only `.env` and the environment |
| `docs/runbooks/claude-api-provider.md` | The rule, the state table, the order of sources, the doctor's table, the paragraph on prod's prompt routes |
| `docs/runbooks/prompt-promotion.md` | "`prod.env` refuses the key" |
| `docs/guides/provider-credentials.md` | "`prod.env` refuses that key by name, because prod's routes never call the Claude API" |
| `packages/debate_cli/README.md` | The list of names left the key out |
| `test_claude_settings.py` | The module's text, and "none of prod's routes would use it" |
| `test_settings_user_credentials.py`, `test_doctor_claude.py`, `test_reachability.py` | The names, notes and section heading of the tests replaced |

**Left as they are:** ADR-0023's Context says prod's file refuses the key, as part of what was true on 2026-12-24. Finished specs
and session reports are records too.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6 functions (10 cases) in `test_prod_routes_hold.py`; 4 prod cases of tests that covered dev only | 3 functions that held the old refusal; 5 more rewritten or renamed in place | About 1 |

## Checks run

| Command | Result |
|---|---|
| `ruff format --check .`, `ruff check .` | Clean |
| `pyright`, the whole project | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept; OK |
| `scripts/validate_specs.py` | OK |
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit,** near 80% of the not-slow pass: 20,586 tests in 638 files, on a Mac at a load of 25 to 29. The slow pass did not start. Two tests had failed, and both pass by name (below) |
| `pytest` over `integrations/claude_platform`, `integrations/models` and the settings tests, after that stop | 389 passed |
| `pytest` over every `test_doctor*.py`, `test_config_command.py` and the per-user credentials file's CLI tests | 91 and 74 passed |
| `pytest tests/specs`, `pytest tests/architecture` | 82 passed; 211 and 78 passed |
| `pytest test_installation.py`, `test_container_factories.py` in `debate_cli/tests` | **Did not finish** in 110 and 75 seconds at a load of 30 to 50; no failure by then. Left to `ci` |

**The two tests that failed under load** are not near this change, and each has a time limit:
`test_author_sources.py::test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite` (5 seconds; it took 0.65 alone)
and `test_doctor.py::test_doctor_fails_exactly_when_the_database_differs_or_an_integration_does_not_import` (Hypothesis). They
passed by name, and then with the rest of their two files (60 passed). The log does not hold why they failed, so load is the likely cause and not a proved one.

**Left to the pull request's `ci`, which must be green before the merge:** the rest of the affected set, its slow tests,
`tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either of those two was changed.

The runbook's block that stores the key was run in zsh on a terminal stand-in, in a scratch home folder with invented keys: a new
file, an existing one with mode 644 and no final newline, a key already there, dev's key, an empty line, a wrong key, a key with a
space, and a `DEBATE_` variable set. It wrote the one line with mode 600 or stopped with its reason, and never showed a key.

## Deviations from the spec

* **Files outside `constraints.packages`.** `reachability.py` and `errors.py` are in `debate_core.integrations`, and
  `docs/guides/provider-credentials.md`, `packages/debate_cli/README.md` and `packages/debate_cli/tests` are not listed. Each
  held a text or a test that this change made false, and the PM's message asks for all of them. The spec's `tests/cli` holds
  nothing on this subject.
* **The limit is $70.** The spec gives $100 or $70 by whether `v1-e42-t09` has landed. The code has 70.0 today, and the runbook
  has the coach read it again on the day.

## Decisions and assumptions

* **A class's route may not leave Bedrock, `complex_reasoning`'s included,** though the card prompts are in that class. It would
  also take any prompt written later. A card prompt leaves by a route of its own.
* **"Off Bedrock" means any other provider,** Claude Platform on AWS included.
* **A prompt the manifest lists as `evaluation_only` is not a prod call.** Without that, a Claude route for `card.select` would
  fail the test today because of `card.select_again`, which prod's settings refuse to run. A route that names such a prompt
  itself still fails.
* **The stable build is installed before the key is made.** `v1.1.0` refuses a `prod.env` that holds the key, and every prod
  command would then stop. The runbook's first check is on the installed build for that reason.
* **Raising the organization's Console limit is a step too.** It comes from ADR-0023's amendment, point 5: otherwise prod's
  workspace would share what is already given to dev and the web.

## Operator follow-ups

None now. The coach makes no key until a route is ready.

## Follow-up work

* **A ruling on `card.select_again`, before it is ever promoted beside a Claude route.** It asks `card.select`'s question again
  and takes `card.select`'s route, so it would leave Bedrock with it. The rulings name `card.mark_again` and not this one. When
  its name leaves `evaluation_only`, the new test fails and names it. It is not needed for `v1-e42-t13` unless the state that
  passes includes it.
* **`docs/runbooks/prompt-promotion.md` still says web cutting never follows the command line to another provider,** in its
  table and in step 3. ADR-0023's amendment of 2026-12-26 changed that. It is not about the key, so it was left; `v1-e42-t13`
  or `v1-e42-t14` could correct it.
* **`v1-e42-t13` changes `test_prod_s_routing_file_names_no_anthropic_api_route`,** which states today's fact. Its docstring
  says so.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete. All of the code, the runbook and the changed tests were read against the spec and ADR-0023.

- **The key's handling is the same as dev's.** `prod.env` is still judged by its mode before a byte is read, the caselist token is still refused, and the key is hidden in every printed form. Nothing is routed to Anthropic in prod by this task.
- **Checked by the PM, joined with dev at e88baaa.** 1,321 tests passed: the settings, routing, reachability, doctor, installation and container tests, with all of the architecture, document and spec tests. A wider run was still going when this was written. The pull request's `ci` covers the rest of what the session's own run missed, and must be green before the merge.
- **Faults planted by the PM.** The new or changed tests failed for each of these: the key not allowed in the file, the mode check removed, a route off Bedrock in prod's file for landscape classification, for query expansion and for every repair, and `card.mark_again` left off the list.
- **Ruling on `card.select_again`:** it stays on Bedrock. It is not a prod call today. It takes `card.select`'s route, so promoting it beside a Claude route for `card.select` would move it too, and the new test then fails and names it. That promotion needs a PM ruling first. Don't add it to `MAY_LEAVE_BEDROCK` to make the test pass.
- **The deviations are accepted,** the corrected texts outside the spec's packages among them.
- **No key is to be made yet.** The runbook's two conditions come first: a prod route that is ready, and the stable build that reads this file installed. `v1.1.0` refuses a `prod.env` that holds the key.
- **Left for later:** `prompt-promotion.md` still says that web cutting never follows the command line to another provider. `v1-e42-t13` and `v1-e42-t14` own that sentence.
