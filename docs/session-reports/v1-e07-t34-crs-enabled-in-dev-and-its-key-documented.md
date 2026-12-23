# Session report: v1-e07-t34-crs-enabled-in-dev-and-its-key-documented

| | |
|---|---|
| Task | `v1-e07-t34-crs-enabled-in-dev-and-its-key-documented` — CRS is enabled in dev after its live smoke, and the credentials guide says the api.data.gov key asks it |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t34-crs-enabled-in-dev-and-its-key-documented.yaml`](../../plan_specs/v1/e07-discovery-adapters/t34-crs-enabled-in-dev-and-its-key-documented.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t34-crs-enabled-in-dev-and-its-key-documented` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

`crs` is enabled in the dev profile, so a dev search on the military AI topic now asks the Congressional
Research Service's reports. Prod is unchanged. The existing test of the committed profiles pins both, and
was shown failing first.

The credentials guide and `.env.example` now say that the api.data.gov key asks CRS as well as GovInfo,
where the operator's key is, that `crs refresh` fills the catalog, and that `crs refresh --details
"<words>"` should be run before searching new words.

`ac1` is the operator's run of 2026-12-22, recorded in `v1-e07-t36`'s report; it was not run again. **For the
PM:** the CLI's README still says no profile enables `crs`. It is outside this task's packages, so it is
listed under Follow-up work and not changed.

## What a dev search now does

Only a search with `--topic ld-2027-jan-feb-military-ai` asks CRS. Any other dev search sends CRS nothing
and takes no longer.

| On that topic | What the search does | Counted as partial | Time CRS takes |
|---|---|---|---|
| No key | Goes on without CRS; the footer says `crs: not configured`, with the cure | No | None |
| Key, but no catalog on this machine | The same; the reason is "no CRS catalog on this machine yet; run `debate-research crs refresh` once" | No | None |
| Old catalog, updates read in time | Catches the catalog up, then answers from it | No | The API's own answer time |
| Old catalog, updates not back in 4 s | Answers from the catalog on disk; says why, its date and to run `crs refresh` | Yes, exit 6 | 4 s |
| The same, and matching reports not read ahead | Waits for their details, leaves out those not back, and prints the `--details` command | Yes, exit 6 | Up to 9 s |
| More than 1,000 updates behind | Answers with the updates it read; says to run `crs refresh` | Yes, exit 6 | Up to 4 s for the updates |

**How much time CRS can add: at most about 9 seconds, and usually less.** Providers are asked at the same time,
so CRS adds only what it takes beyond the slowest of the others. The 4 and 9 seconds are 40% and 90% of
`providers.timeout_seconds` (10 s, the limit on every provider's call), and the whole search still stops at
`providers.search_deadline_seconds` (15 s).

**Expect partial searches.** A catalog has no fixed age limit: every search asks for what changed since the
catalog's date, and Congress.gov is slow the first time it is asked for an address (17.69 s in the operator's
timings of 2026-12-22). So the first search on the topic after a refresh will often take the 4 seconds and exit 6.
It still has results.

These were measured offline, with the committed dev profile, an invented key and answers served in the
process, sleeping 20 s where "slow":

| Case | Result |
|---|---|
| No key, or no catalog | 0 requests to CRS; "not counted as partial" |
| Slow updates, quick details | 4.1 s, exit 6, 2 of 2 reports |
| Slow updates and details | 9.1 s, exit 6, 0 of 2 reports, both named as left out |
| The same with every dev provider enabled, the others failing at once | 9.1 s |
| More than four pages behind | exit 6, 2 of 2 reports |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `crs-enabled-in-dev-and-its-key-documente` | Done | Its criterion passes. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the operator's smoke passes and is recorded | PASS | The operator's run of 2026-12-22, from [`v1-e07-t36`'s report](v1-e07-t36-a-crs-search-returns-its-reports.md): `crs refresh --details "missile defense"` read 19 reports, 0 failed, in 22.5 s; the search then returned 8 results, each a congress.gov PDF address. The operator opened three of them, and each is a PDF. The key check (200) and the full refresh (58 pages, 14,329 reports) passed the same day. |
| ac2: `crs` is in dev's providers, pinned by a profile test shown failing first, and the guide and `.env.example` say what the key reaches | PASS | `test_the_committed_profiles_enable_the_smoke_passed_providers_semantic_scholar_last_and_no_credential`, failing first on dev: `At index 6 diff: 'google_news' != 'crs'`. With `crs` added to prod in a scratch clone, its prod case fails (`Left contains one more item: 'crs'`). Guide and `.env.example`: see Files changed. |
| Node: CRS enabled in dev tests pass | PASS | `pytest packages/debate_cli/tests -k "profile or providers"` → `140 passed in 25.93s` |

**Failing first**, both changed tests against the old profile: `2 failed, 2 passed`, the two dev cases
failing for the missing `crs` and the two prod cases passing.

**What was run before this report.** Every pytest run was bounded by `scripts/hard_stop.py 115`.

| Command | Result |
|---|---|
| pytest on the two changed files, `test_config_command.py` and `test_doctor_providers.py`, with `test_search_command.py`, `test_crs_command.py`, `test_settings.py`, `test_settings_environments.py` and `test_settings_user_credentials.py` | `390 passed in 13.60s` |
| pytest on `tests/smoke/test_search_smoke.py` and `tests/smoke/test_cli_smoke.py` | `39 passed in 19.39s` |
| The slow tests in the two changed files | There are none. |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | Clean: 2,528 files formatted; pyright 0 errors; 24 import contracts kept, 0 broken |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | All OK, exit 0 |

**Left to the pull request's CI**, which must be green before the merge: the affected set is 269 test files
(`scripts/affected_tests.py`, listed without `--run`), because a profile is read by much of the suite. 8 of
them ran whole here, so 261 are left:

* the rest of `tests/scripts`, `tests/smoke`, `tests/docs`, `tests/evals`, `tests/golden` and the smaller `tests/` folders;
* the rest of `packages/debate_cli/tests`, `bucket_mode` included (its profile and provider tests ran above);
* the `debate_core` and `debate_workers` files the set reaches;
* the slow tests, which are in two of those files: `tests/integration/test_e2e_caselist.py`, and
  `tests/scripts/test_affected_tests_planted_breaks.py`, which validate-dev runs.

No sync was needed: `origin/dev` had not moved when this was written.

## Files changed

* **`config/profiles`**: `dev.toml` enables `crs`, and its comment says when CRS is asked and what it needs.
  `prod.toml` changes in its comment only, which said it had the same providers as dev.
* **`docs/guides/provider-credentials.md`**: the key's row, a new section "CRS reports: the same key, and a
  catalog", and CRS's row in `doctor --providers`.
* **`.env.example`**: what the key asks, where the operator's is, and the two `crs refresh` commands.
* **`packages/debate_cli/tests`**: `test_config_command.py` (the pin) and `test_doctor_providers.py` (dev's
  new CRS row).
* The spec's phase, and this report.

## Deviations from the spec

* **A second test changed.** `doctor --providers` lists every enabled provider, so its test of the
  committed profiles gains CRS's row on dev. The profile pin itself is one test, as asked.
* **The affected set was not run here**, on the PM's instruction for this task. What ran and what is left to
  CI are above.

## Decisions and assumptions

* **`crs` goes just before `google_news`.** A smoke check pins Google News as dev's last provider, and the
  others keep their order.
* **No smoke check was added.** `test_search_smoke.py` already checks CRS's missing-catalog reason in the
  installed build, and an answer from CRS would need the network.

## Operator follow-ups

None to close this task. On a machine whose dev catalog is not filled, run `crs refresh` once, as the guide says.

## Follow-up work

* **Two places still say CRS is off (E07).** `packages/debate_cli/README.md` lines 569 and 649-650 ("No committed
  profile enables `crs` until its live smoke passes, so name it in `providers.enabled` to ask it"), and the
  `discovery_providers` docstring in `debate_cli/container.py`, line 2010. Neither file is in this task's
  packages. The README's is the one a user could act on.
* **The missing-catalog reason also tells you to get a key you already have (E07).** With the key set and no
  catalog, the footer reads "no CRS catalog on this machine yet; run `debate-research crs refresh` once; get a
  free key at api.data.gov/signup and run `debate-research crs refresh` once to ask CRS". The second half is
  the missing key's cure, added whatever the reason. It now shows on dev.
* **The first search after a refresh is often partial (E07).** `v1-e07-t36`'s PM review already plans a task for
  it: skip the update when the catalog was caught up within about the last hour. It matters more now that dev
  searches ask CRS.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Reviewed from the report. Both criteria pass, ac1 by the operator's run of 2026-12-22 recorded in `v1-e07-t36`'s report. The task closes complete.

* **CRS is on in dev only,** pinned by the committed-profiles test, shown failing first. Prod's change is a comment.
* **The cost to a search is accepted:** only the military AI topic asks CRS, it adds at most about 9 seconds, and a first search after a refresh is often partial. `v1-e07-t37` takes the last one.
* **The second changed test is accepted.** `doctor --providers` lists every enabled provider.
* **The full test set is left to CI,** which must be green before the merge.
* **The PM adds to `v1-e07-t37`:** the README lines and the container docstring that still say no profile enables `crs`, and the missing-catalog reason that tells a user with a key to get one.
