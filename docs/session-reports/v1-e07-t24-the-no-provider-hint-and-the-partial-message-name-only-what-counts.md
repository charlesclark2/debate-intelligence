# Session report: v1-e07-t24-the-no-provider-hint-and-the-partial-message-name-only-what-counts

| | |
|---|---|
| Task | `v1-e07-t24-the-no-provider-hint-and-the-partial-message-name-only-what-counts` — The no-provider hint fits a provider enabled but unbuilt, and the partial message names only the providers that count |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t24-the-no-provider-hint-and-the-partial-message-name-only-what-counts.yaml`](../../plan_specs/v1/e07-discovery-adapters/t24-the-no-provider-hint-and-the-partial-message-name-only-what-counts.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t24-the-no-provider-hint-and-the-partial-message-name-only-what-counts` |
| Session status | COMPLETE |

## Summary

Two messages now agree with v1-e07-t23. (1) `NO_PROVIDER_ENABLED`'s hint adds only what the providers'
lines leave out. When every selected provider is enabled but unbuilt, as a keyless GovInfo or Semantic
Scholar is, and each line names its key's cure, there is no hint: the JSON's `hint` is null, and the key
stays. In the mixed case the `providers.enabled` clause names only the providers that are not enabled.
(2) `SEARCH_PARTIAL`'s message, in `search` and `daily`, counts and names only the providers
`partial_providers` counts. An uncounted GovInfo no longer appears beside the provider that made the
search partial, and it stays in the footer, `providers` and `reasons`. `debate_core` makes both
decisions: the outcome now records which selected providers are `not_enabled` and which are
`unbuilt`; `no_provider_advice()` picks the hint; and `counted_providers()` gives the "of M". The CLI
maps that choice to words. Exit codes and JSON keys are unchanged. **Look first at Decision 2**: a
provider off its topic is a third case the spec does not name, and I kept its hint as it was.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-no-provider-hint-and-the-partial-mes` (Messages that count) | Done | Commits: skeleton `bedde5b`, red tests `7fa25c2`, code `2c942dc`, docs `db6c2d9`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the hint fits each case of enabled-but-unbuilt and not-enabled providers, and the partial message of `search` and `daily` names only the counted providers, by tests shown failing first | PASS | **Red** at `7fa25c2`, against the skeleton `bedde5b`, which changes nothing: `.venv/bin/python -m pytest -n 0 <the two new files> packages/debate_cli/tests/test_search_command.py -k "no_provider or search_partial"` → **24 failed, 13 passed**. All 24 failed at assertions (junit XML: 24 `failure`, 0 `error`, none a KeyError or ImportError). The 13 that passed pin behaviour that stays as it was: every provider not enabled, one off its topic, none selected, a named provider counted, and the existing t23 tests the filter selects. **Green** at `2c942dc`: the same command → 37 passed. |
| Node: "Messages that count tests pass", `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "no_provider or search_partial"` | PASS | Run as `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests packages/debate_cli/tests -k "no_provider or search_partial"` → **56 passed** in 49 s. |

**Mutants** (9, scoped to the new rules, run over the two new test files and t23's two test files;
the tree was restored with `git checkout HEAD --` after each one, and `git status` was clean afterwards).
All 9 were **caught at assertions**:

| Mutant | Caught by |
|---|---|
| `counted_providers` ignores `uncounted` | 3 tests (core count, search message, daily message) |
| advice does not check for a provider off its topic | 2 (core, search hint) |
| the mixed case's branch removed | 6 |
| advice does not check for a cure | 2 |
| fan-out `not_enabled` ignores the topic | 3 |
| `Digest.unbuilt` returns nothing | 4 |
| partial message's "M" counts every provider | 2 |
| search's no-cure hint becomes none | 1 |
| daily's mixed hint uses the old words | 1 |

**Other runs**, each bounded by `scripts/hard_stop.py 115`:

* `packages/debate_core/tests/application/test_*.py` (top level), `-n auto -m "not slow and not live"` → 4122 passed, 73 s.
* `packages/debate_cli/tests/test_*{search,daily,presenter,exit,output}*.py`, `tests/architecture`, `tests/specs`, `tests/integration/test_e2e_failures.py`, `tests/smoke/test_search_smoke.py` → 725 passed, 29 s.
* `tests/smoke/test_daily_smoke.py`, `tests/integration`, `tests/cli` → 160 passed, 56 s.
* `-m "slow and not live"` over the search and daily end-to-end, smoke and command files → 8 passed.
* An earlier run of the neighbouring core and CLI files (t23's tests, `test_federated_search*.py`, `test_digest_service.py`, `test_not_configured_is_not_partial.py`, the search and daily commands and presenters) → 427 passed.
* `ruff format --check .` and `ruff check .` → clean. `pyright` (whole project, after the last format) → 0 errors. `lint-imports` → 20 kept, 0 broken. `check_thin_handlers.py` → OK. `check_command_blocks.py`, `docs_index.py --check-descriptions`, `check_links.py` → OK. `uv run scripts/validate_specs.py` → OK: 696 files, 41 epics, 633 tasks.
* **The affected set was not run here.** `scripts/affected_tests.py` reaches **284 test files**, including bucket mode, caselist and the smoke suite, because `federated_search.py` is a hub module. That is well past two minutes; t23's 260 files went the same way. Under agreement 10 it is left to the pull request's `ci`, and the runs above cover what this change reaches directly.

## Files changed

* `packages/debate_core/src/debate_core/application/federated_search.py`: `FanOutStage.not_enabled()` /
  `.unbuilt()`, the service passes both to the outcome; `counted_providers()`; `NoProviderHint`,
  `NoProviderAdvice`, `no_provider_advice()`; the module docstring.
* `federated_search_types.py`: `SearchOutcome.not_enabled` and `.unbuilt`, both defaulting to `()`.
  `digest_service.py`: `Digest.not_enabled` and `.unbuilt`, merged across its searches as `uncounted` is.
* `packages/debate_cli/src/debate_cli/presenters/search_presenter.py`: `partial_message()`, `no_provider_hint()`
  (a `match` over core's choice), `WHERE_ENABLED`, the module docstring. `daily_presenter.py`: the same
  message, and its own hint words.
* Tests: `packages/debate_core/tests/application/test_no_provider_hint_and_counted_providers.py` (16),
  `packages/debate_cli/tests/test_presenters_no_provider_hint_and_partial_message.py` (20), and one command-level
  test in `test_search_command.py`: a keyless Semantic Scholar alone gives no hint, and the JSON error
  keeps all five keys with `hint` null.
* Docs: `packages/debate_cli/README.md` (the `search` and `daily` exit tables, rows 1 and 6) and
  `docs/guides/provider-credentials.md` (the exit-1 sentence). No guide quoted either message word for
  word. The daily and search-index guides do not mention them.

## Deviations from the spec

None.

## Decisions and assumptions

1. **The hint, case by case** (`no_provider_advice`). Each selected provider is one of three kinds:
   not enabled, enabled but unbuilt, or off its topic. The kind comes from the outcome's new
   `not_enabled` and `unbuilt` fields, not from parsing reason text.

   | Selected providers | `search` hint | `daily` hint |
   |---|---|---|
   | every one unbuilt, each line with its cure (keyless GovInfo, Semantic Scholar) | none | none |
   | every one unbuilt, a line without a cure | `Name enabled providers with --providers.` | none |
   | some not enabled, the others unbuilt | `Name enabled providers with --providers, or enable gdelt in providers.enabled (config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED).` | `Enable gdelt in providers.enabled (…).` |
   | every one not enabled; one off its topic; none selected | as before | as before |

   In this build only GovInfo and Semantic Scholar can be unbuilt, and both have a cure. "Unbuilt
   without a cure" therefore happens only with a stand-in registry. It is tested anyway, because it is
   the spec's "drop the second clause" case. `daily` names no providers on its command line, so when
   that clause is dropped it has no hint left.
2. **A provider off its topic keeps the old hint.** For example, `--providers govinfo` with no `--topic`:
   it is neither a not-enabled nor an unbuilt provider, and the spec names only those two. So when one
   is among the selected providers, the hint stays exactly as it was. That holds beside an unbuilt
   provider too. Its line's cure is a `--topic`, and today's hint does not fit it well. That is
   follow-up 1, not something this task changes.
3. **When every provider is not enabled, the hint is unchanged** ("enable them"). It is the case the hint
   was written for, and it tells the reader where `providers.enabled` lives, which no line says. Only
   the mixed case names providers.
4. **"M" in "N of M" is the counted providers** (`counted_providers`), not every provider in the footer.
   So `openalex` ok, `rss` failing, and GovInfo and Semantic Scholar uncounted reads `1 of 2 providers did
   not answer in full: rss (error)`. A provider named with `--providers` is counted, as before.
5. **Daily's hint follows the same rule.** It is the same error code's hint, and the PM's follow-up named
   `NO_PROVIDER_ENABLED` without restricting it to `search`.
6. **No smoke check changed.** `tests/` is outside the task's packages, and no smoke test pins either
   hint or the partial message's text, only codes and exits, which have not changed. The CLI-level JSON
   test in `test_search_command.py` covers the null `hint`.

## Operator follow-ups

None. The affected set (284 files) runs in the pull request's `ci`.

## Follow-up work

1. **The hint for a provider off its topic** (E07). `search --providers govinfo` with no `--topic` exits
   `1`, and its hint still says to enable providers. The line already gives the reason (`asked only for a
   search on a topic that lists it, and this search names no topic`), but the cure would be `--topic`
   with one of the topics that list it. That is a wording ruling for the PM, so it is not built here.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-04

**Notes:**

Accepted. ac1 passes, and the Goal is `Succeeded`.

* **Both messages now agree with t23, and the decisions sit in core.**
  * `no_provider_advice()` picks the hint from the outcome's new `not_enabled` and `unbuilt` fields,
    not from reason text.
  * `counted_providers()` gives the "of M", built on the same `partial_providers` that report.json uses.
  * The presenters only map core's choice to words (a `match`), so no business logic is in `debate_cli`.
* **The PM checked the diff:** 12 files, all inside the task's packages; `docs/guides` and the CLI
  README are both covered. The new `SearchOutcome` and `Digest` fields are not serialized. The search,
  daily and batch-report JSON is built key by key, so no JSON key is added or changed, and no exit code
  moves.
* **The evidence.**
  * Red at `7fa25c2` against a skeleton that changes nothing: 24 failed at assertions, with 0 errors.
    The 13 that pass pin the behaviour that stays.
  * Green at `2c942dc`: 37 passed; the node's command: 56 passed.
  * 9 mutants, scoped to the new rules, all caught at assertions.
  * The neighbouring core, CLI, integration, smoke and slow runs are green; lint, format, pyright,
    import contracts, thin handlers and the docs checks are clean.
  * The 284-file affected set runs in the pull request's `ci` under agreement 10, as t23's did.
* **The decisions, ruled.**
  * Decision 1, the case table: accepted. In particular, "unbuilt without a cure" is tested through a
    stand-in registry, and it's right to keep that branch tested.
  * Decisions 3 to 6: accepted. The all-not-enabled hint stays, because it is the only place that says
    where `providers.enabled` lives. M is the counted providers. Daily follows the same rule. No smoke
    check pins the text.
* **Decision 2 and follow-up 1, the provider off its topic: ruled (b).** The hint stays unchanged
  here. The PM files a new E07 p3 task in the next batch: when a selected provider is off its topic,
  the hint names `--topic` and the topics that list that provider, in place of the `providers.enabled`
  clause. Exit codes and JSON keys are unchanged, as here.

scripts/task pr
