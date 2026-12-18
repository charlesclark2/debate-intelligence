# Session report: v1-e07-t26-semantic-scholar-back-on-https-and-enabled-in-prod

| | |
|---|---|
| Task | `v1-e07-t26-semantic-scholar-back-on-https-and-enabled-in-prod` — Semantic Scholar goes back to HTTPS once its keyed HTTPS endpoint works, and prod enables it |
| Spec | [`plan_specs/v1/e07-discovery-adapters/t26-semantic-scholar-back-on-https-and-enabled-in-prod.yaml`](../../plan_specs/v1/e07-discovery-adapters/t26-semantic-scholar-back-on-https-and-enabled-in-prod.yaml) |
| Epic / release | `v1-e07-discovery-adapters` / `v1.4` |
| Branch | `task/v1-e07-t26-semantic-scholar-back-on-https-and-enabled-in-prod` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**COMPLETE. The Goal is `Succeeded`.** `providers.semantic_scholar_insecure_http` is gone. The adapter
asks only `https://api.semanticscholar.org/graph/v1/paper/search`. No code path builds an `http://` URL
for Semantic Scholar, and a redirect to plain HTTP is refused like any other redirect, never followed.
Wherever the opt-in is still set, it is refused at load, to any value: an exported variable, the `.env`,
a profile or the per-user file. The refusal names the setting and where it came from, and gives the
cure: the line to delete, or the variable to unset. The prod profile now enables `semantic_scholar`,
last, as dev does. Without a key it is `not configured`, named with its cure and not counted as partial.
The guides drop every HTTP sentence.

**Look first at** Decision 1, the refusal mechanism. It reuses the build's two existing refusals and adds
one map, `REMOVED_SETTINGS`. Then Deviations 1 and 2: the smoke check and the comparison script are
outside `constraints.packages`, and removing the setting forced both changes.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `semantic-scholar-back-on-https-and-enabl` (Back on HTTPS) | Done | Red `07f0601`, code and profiles `5e9ed2a`, guides `4cb1c04`. Node criterion: `30 passed`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: no setting or code path asks Semantic Scholar over HTTP, a credentials file still setting the opt-in is refused naming it, and both profiles enable semantic_scholar, by tests shown failing first | PASS | Red at the pre-task code: `30 failed, 484 passed`, every failure at an assertion. Green: `514 passed`. Seven planted breaks, each caught at assertions. Details below. |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "semantic_scholar and (https or insecure or profile)"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run --frozen pytest packages/debate_core/tests packages/debate_cli/tests -k "semantic_scholar and (https or insecure or profile)" -p no:cacheprovider -q` → `30 passed in 71.05s`. Most of the time was collection, under a load near 19. `--frozen` only keeps uv from touching the lock file. The 30 come from all seven changed test files: 9 in `test_semantic_scholar.py`, 9 in `test_settings_semantic_scholar_insecure_http_removed.py`, 5 in `test_search_command.py`, 3 in `test_doctor_providers.py`, 2 in `test_config_command.py`, and 1 each in `test_settings.py` and `test_settings_user_credentials.py`. |

### ac1: red, then green

**Red.** The new and changed tests were committed alone (`07f0601`) and run against the pre-task code:

```text
.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/discovery/test_semantic_scholar.py packages/debate_core/tests/application/test_settings_semantic_scholar_insecure_http_removed.py packages/debate_core/tests/application/test_settings_user_credentials.py packages/debate_core/tests/application/test_settings.py packages/debate_cli/tests/commands/test_doctor_providers.py packages/debate_cli/tests/test_search_command.py packages/debate_cli/tests/test_config_command.py -n 0 -q --tb=line -p no:cacheprovider
30 failed, 484 passed in 23.15s
```

Every failure was at an assertion. Grouped by reason:
* **The adapter (3).** The settings still had the field. The adapter still took `insecure_http`. The
  module still held a plain-HTTP URL: `assert not ['PAPER_SEARCH_URL_OVER_HTTP']`.
* **The refusal at load (7).**
  * 6 `DID NOT RAISE ConfigurationError`: the variable set to `true` and to `false`, a `.env`, a profile,
    and the per-user file with `true` and with `false`.
  * 1 refused with Pydantic's sentence where `no longer a setting` was expected. This is the removed
    name beside a typo, which the pre-task code refused for the typo's sake.
* **The per-user file (5).** The list of names: four, not five. Secret fields equal to the file's names,
  with no exception now. Three refusal messages that list every name the file holds.
* **Doctor (6).**
  * Prod's committed-profile rows had no Semantic Scholar row.
  * Exit `0` where `1` was expected, three times: the per-user file with `true` and with `false`, and
    the variable.
  * `asked_over_http` was still in the JSON, twice: the keyed case and the whole-JSON pin.
* **Search (7).**
  * Four prod committed-profile searches: no Semantic Scholar line in three footers, and Semantic
    Scholar not asked with a key (`assert [] == ['  semantic_scholar: ok, 1 result']`).
  * `asked_over_http` was still in the search JSON.
  * Exit `0` where `1` was expected, twice: the variable set to `true` and to `false`.
* **Config show (2).** Dev still listed `providers.semantic_scholar_insecure_http`, and prod's `enabled`
  lacked `semantic_scholar`.

Several new tests passed at red, as they should:
* the four redirect cases (`a_redirect_from_https_to_plain_http_is_refused…`). The pre-task client
  already followed no redirect, and these tests pin the spec's forbidden "the key sent over plain HTTP";
* the HTTPS request and redaction tests, because HTTPS was already the default;
* the two near-name tests, which pin that only the removed name gets the cure;
* every dev committed-profile case, which this change must leave as it was.

**The smoke check, red.** `tests/smoke/test_cli_smoke.py::test_the_build_refuses_semantic_scholar_s_removed_http_opt_in_in_the_per_user_file_with_the_cure`
was run once with the pre-task `packages/*/src` and `config/` checked out over the branch
(`git checkout 07f0601~1 -- …`), and then restored with `git checkout HEAD -- …`. The tree was clean
afterwards. Result: `1 failed`, at `assert refused.exit_code == 1` (doctor answered `ok`). Green:
`1 passed in 3.81s`.

**Green**, after `5e9ed2a`, the same seven files: `514 passed in 9.64s`.

**Planted breaks.** Each was applied to the committed file and run over the seven test files plus the
smoke check, with `PYTHONDONTWRITEBYTECODE=1` and a fresh `HYPOTHESIS_STORAGE_DIRECTORY`. Each was then
restored with `git checkout HEAD --`. The tree held only my uncommitted guide edits throughout.

| Planted break | Failed | Caught by, among others |
|---|---|---|
| an `http://` base URL restored (`PAPER_SEARCH_URL = "http://api…"`) | 43 | My HTTPS tests, each at an assertion (checked alone: 7 failed, every one an `AssertionError`): the module's URL, the request URL, the four redirect cases and the redaction test (`{'http'} == {'https'}`). Also the CLI's two HTTPS tests, and t04's recorded-request tests. Some of t04's tests failed as respx `AllMockedAssertionError`, which I do not count. |
| the opt-in accepted silently: the field restored | 11 | the refusal from a variable (both values), `.env`, profile and beside a typo; doctor and search exit `0`; `config show` on both profiles; the "no such field" test |
| the opt-in accepted silently in the per-user file too: the field and the file's name restored | 16 | the 11 above, and the per-user file's name list, its secret-fields test and its three messages |
| refused, but without the cure (`REMOVED_SETTINGS` emptied) | 13 | every exact message and hint, in core, doctor, search and the smoke check |
| the per-user file's removed-name check skipped (it falls to "not a credential; put it in a .env") | 5 | the per-user tests in core (2), doctor (2) and the smoke check |
| prod's profile without `semantic_scholar` | 6 | `config show`, doctor's prod rows, four prod search footers and the keyed prod search |
| `semantic_scholar` moved earlier in prod's order (second) | 2 | `config show`'s order, and the NHI footer's order on prod |

### Checks before the report

* **Dev** had not moved. `origin/dev` differs from the branch only in this spec's phase.
* **Affected set:** `uv run scripts/affected_tests.py` chose **797 of the repository's 797 test files**,
  the whole selection. `settings.py` changed, and the root `conftest.py` imports it. That is well over two
  minutes, so under agreement 10 it is left to the pull request's `ci`, and I did not hand it over.
* **Instead, within two minutes each**, with `-m "not slow and not live" -n 6` under `hard_stop.py 115`:
  * the discovery test directory and the 19 application test files that touch what changed (the
    `test_settings*.py` files, the `test_federated_*.py` files, the digest tests and
    `test_not_configured_is_not_partial.py`) → `1942 passed in 4.34s`;
  * `tests/architecture`, `tests/specs`, the CLI's always-run files (`test_app.py`,
    `test_help_rendering.py`, `test_container_factories.py`), `test_doctor.py`,
    `test_doctor_providers.py`, `test_search_command.py`, the four search-presenter test files,
    `test_presenters_configuration_gaps_named_with_their_cure.py`, `test_installation.py`,
    `test_config_command.py`, `test_daily_command.py`, `test_version.py`,
    `tests/smoke/test_cli_smoke.py` and `tests/smoke/test_search_smoke.py` → `752 passed in 46.66s`;
  * `packages/debate_cli/tests/commands` whole → `574 passed in 39.25s`.
  * None of the changed test files holds a slow test (`grep mark.slow` finds none), so there was no
    `-m slow` run.
* **A provider's order changed** (prod gains `semantic_scholar`, last), so I grepped `tests/integration`
  and `tests/e2e` for the committed profiles and for Semantic Scholar. Nothing there reads either.
* **Whole-repo checks:**
  * `uv run --frozen ruff format --check .` → `2202 files already formatted`
  * `uv run --frozen ruff check .` → `All checks passed!`
  * `uv run --frozen pyright` (the whole project, as CI runs it) → `0 errors, 0 warnings, 0 informations`
  * `uv run --frozen lint-imports` → `Contracts: 20 kept, 0 broken.`
  * `uv run scripts/check_thin_handlers.py` → `OK: 76 CLI command and API route handlers within 25 statements`
  * `uv run scripts/validate_specs.py` → `OK: 694 files, 41 epics, 631 tasks, 22 releases`
  * `uv run scripts/docs_index.py --check-descriptions` → `All 73 indexed documents under docs/ have a description`
  * `uv run scripts/check_links.py` → `OK: 4105 relative links and anchors in 698 Markdown files`
  * `uv run scripts/check_command_blocks.py --base origin/dev`, run again with this report, is below.

## Files changed

* `packages/debate_core/src/debate_core/application/settings.py`:
  * `ProviderSettings.semantic_scholar_insecure_http` is removed;
  * `USER_CREDENTIAL_VARIABLES` holds the four credentials again;
  * new: `REMOVED_SETTINGS`, with its docstring, and `_removed_setting_hint` and `_way_to_remove` beside
    v1-e41-t01's newer-build hint;
  * the per-user file refuses a removed name by name.
* `packages/debate_core/src/debate_core/integrations/discovery/semantic_scholar.py`:
  * removed `PAPER_SEARCH_URL_OVER_HTTP`, `paper_search_url()`, `redirect_to_https_failure()` and the
    adapter's `insecure_http`;
  * the adapter asks `PAPER_SEARCH_URL`;
  * the module and factory docstrings say HTTPS only.
* `packages/debate_core/src/debate_core/application/provider_credentials.py`: removed
  `providers_asked_over_http()`, `over_http_warning()`, `OverHttpNotice` and the report's
  `asked_over_http`.
* `packages/debate_core/src/debate_core/application/federated_search.py` and
  `federated_search_types.py`: removed `FederatedSearchService(asked_over_http=…)` and
  `SearchOutcome.asked_over_http`.
* `packages/debate_cli/src/debate_cli/container.py`: no longer passes it.
* `packages/debate_cli/src/debate_cli/presenters/search_presenter.py`:
  * the footer's warning line and the JSON's `asked_over_http` are removed;
  * `status_footer_lines` is back to its pre-t20 form.
* `packages/debate_cli/src/debate_cli/commands/doctor.py`: the `Warning` row is removed.
* `config/profiles/prod.toml`: `enabled` gains `semantic_scholar`, last, and its comment says why last.
  `config/profiles/dev.toml`: its comment drops the HTTP opt-in sentence and says prod enables it too.
* Tests:
  * `test_semantic_scholar.py`: the HTTP section is replaced by an HTTPS-only one, with 6 tests (9 cases).
  * new: `test_settings_semantic_scholar_insecure_http_removed.py`, with 6 tests (9 cases).
  * `test_settings_user_credentials.py`: four names.
  * `test_settings.py`: the committed-profile pin, renamed.
  * `test_doctor_providers.py`: 3 tests (4 cases) replace the opt-in tests, prod's row, and the JSON pin.
  * `test_search_command.py`: 2 tests (3 cases) replace the opt-in tests, and the committed-profile tests
    now cover prod.
  * `test_config_command.py`: prod's list, and no opt-in in `config show`.
* `tests/smoke/test_cli_smoke.py` (Deviation 1) and `scripts/compare_semantic_scholar_searches.py`
  (Deviation 2).
* `docs/guides/provider-credentials.md`:
  * the opt-in's table row is removed, and Semantic Scholar's row says both profiles enable it;
  * the file rules name the four credentials;
  * the HTTP section becomes "A removed Semantic Scholar setting is refused", with the message and the
    cure;
  * `prod.env` gets the key too;
  * the checking section drops the opt-in and the `Warning` row.
* `packages/debate_cli/README.md` (Deviation 3): the doctor and search sections.
* The spec's phase, now `Succeeded`, and this report.

## Deviations from the spec

1. **The smoke check is outside the task's packages.** `tests/smoke/test_cli_smoke.py` is not in
   `constraints.packages`. Its v1-e07-t20 check wrote the opt-in into a scratch home's per-user file and
   expected doctor to name it, and that cannot pass once the setting is removed. I replaced it with the
   refusal check that agreement 5 asks for:
   * the same file with the opt-in stops `doctor --providers` with the file, the line and the cure, and
     never prints the key;
   * with the line deleted, doctor reads the key and has no `asked_over_http`.

   It reaches no network. The PM accepted the same deviation for this file on 2026-11-12.
2. **`scripts/compare_semantic_scholar_searches.py` is outside the task's packages.** Its
   `key_from_per_user_file` stopped when `settings.providers.semantic_scholar_insecure_http` was on. The
   attribute no longer exists, so pyright fails and the line would raise. I removed the check and only
   the check. A file still setting the opt-in now stops the script earlier, at `load_settings`, with the
   cure. No test covers the script; `grep` finds none.
3. **The search guide is the CLI README's search section**, as v1-e07-t13 and v1-e07-t20 found: there is
   no search guide under `docs/guides/`. `packages/debate_cli/README.md` sits in the `debate_cli` package.

I found nothing else that sets or reads the opt-in: no test under `tests/smoke`, no other script, and
nothing in `.env.example`. `test_search_smoke.py` runs on dev's profile only and needed no change.

## Decisions and assumptions

1. **The refusal reuses the build's own refusals.** No new mechanism.
   * From a variable, the `.env` or a profile, the name was already refused by `extra="forbid"`, and
     `_configuration_error` already named the setting and its source label (`env:…`, `dotenv:<path>`,
     `profile:<path>`). It gave no cure.
   * I added `REMOVED_SETTINGS`, beside `RESERVED_SETTING_PATTERNS`: dotted name → why it went. A
     removed name gets `no longer a setting` in place of Pydantic's "Extra inputs are not permitted".
     The cure goes in the error's `hint`, the channel v1-e41-t01's newer-build hint uses. The CLI already
     prints it in the panel and in the JSON's `error.hint`.
   * The cure depends on where the value came from. From a variable: `Unset DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP
     in this shell, and delete the line that exports it if a startup file has one.` From the `.env`:
     `Delete the DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP line from <path>.` From a profile:
     `Delete the semantic_scholar_insecure_http line from the profile file <path>.`
   * The per-user file refuses any name outside its list before Pydantic sees it. Its message would have
     said "is not a credential … Put it in a .env or export it", which sends the line somewhere it is
     refused again. It now checks `REMOVED_SETTINGS` first: `~/.debate-research/dev.env line 2:
     DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP was removed: Semantic Scholar is asked over HTTPS
     only. Delete the line.` That is the shape the file's refusal of the caselist token already has.
   * No refusal quotes a value. The tests check that a key on the line before it is printed nowhere.
2. **Any value is refused, `false` included.** The setting no longer exists. Accepting `false` would mean
   keeping it as a setting, and the cure is the same.
3. **The path that named a provider as unencrypted is removed, not kept.** Nothing else used it. I
   grepped `debate_api`, `web/`, `clients/`, `scripts/` and the docs for `asked_over_http`,
   `OverHttpNotice`, `providers_asked_over_http` and `over_http_json`. This removed the doctor `Warning`
   row, the footer line, `SearchOutcome.asked_over_http`, the service parameter, and the JSON key
   `asked_over_http` in three places: search `data`, search `error.details`, and doctor's `providers`.
   Removing a JSON key is a shape change. No client reads it, and the tests now pin that it is absent.
4. **A redirect is refused by its host, as before t20.** `redirect_to_https_failure` existed only for
   HTTP mode. Now every redirect gets `redirect_failure`'s `HTTP 30x: redirected to <host>`, and one to
   `http://` is never followed, so the key is never sent over plain HTTP (the new test, four statuses).
5. **The pace is untouched.** `KEYED_PACE` stays `Pace(1, 1.1 s)` (v1-e07-t25). Its tests passed in the
   discovery directory run. The adapter's keyless mode (v1-e07-t20, Decision 3) is untouched too.
6. **The committed-profile pin stays**, renamed `…_removed_http_opt_in`. A profile that set the opt-in
   would now fail every load, and the pin names the file before any load does.
7. **`semantic_scholar` is last in prod's `enabled`**, as in dev's. Without a key it is not built, so a
   keyless search asks the five providers in their order, and the not-configured line comes last in the
   footer. Doctor's rows follow the providers' declared order, so Semantic Scholar's row is third on both
   profiles, as it already was on dev.

## Operator follow-ups

**Optional, after this merges and a dev build carrying it is installed.** No session can run it: it
needs the operator's key and the live provider. The PM records it.

It does two things, from your home folder so no `.env` takes part:
* **The refusal, without touching your own files.** It writes a one-line `dev.env` that sets the opt-in
  into a scratch home folder, private, and runs `doctor --providers` with `HOME` pointed there. It prints
  the refusal message, which quotes no value, then deletes the scratch folder.
* **One keyed search over HTTPS**, Semantic Scholar alone (`--providers semantic_scholar`). The key is
  read by the build from `~/.debate-research/dev.env`, as in v1-e07-t20's block. The block prints
  statuses and counts only, never a title or the key.

It stops before doing anything in these cases:
* today is a Wednesday;
* a `DEBATE_` variable is set in the shell (it prints the names only);
* a `debate-research` command is running;
* the installed build does not refuse the opt-in, so it does not carry this change.

Like any search, it writes the search and up to 20 discovery-only Articles to your local dev store. It
takes a few seconds and costs nothing.

Success looks like this:
* `a dev.env still setting the opt-in: ~/.debate-research/dev.env line 1:
  DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP was removed: Semantic Scholar is asked over HTTPS
  only. Delete the line.`;
* `status: COMPLETE`;
* `semantic_scholar: ok, 1 queries, 0 failed, N results`, with N above zero;
* `results:` above zero, and equal to `with an S2 id`;
* `calls not asked: 0 of 1`;
* `breaker: closed, errors 0, skipped 0`.

`refused:` followed by a message means your own `dev.env` still sets something the build refuses. The
message names the line to delete. Paste the output back either way.

```bash
cd ~
if [ "$(date +%u)" = "3" ]; then
  echo "STOP: today is a Wednesday. Paste the block again on another day."
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ variables are set in this shell. Unset each of these and paste the block again:"
  env | grep '^DEBATE_' | cut -d= -f1
elif pgrep -f "debate-research" > /dev/null; then
  echo "STOP: a debate-research command is running. Paste the block again once it has finished."
else
  TAG=$(debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"] or "untagged")')
  echo "installed build: ${TAG}"
  SCRATCH=$(mktemp -d)
  mkdir -m 700 "${SCRATCH}/.debate-research"
  (umask 077 && printf 'DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_INSECURE_HTTP=true\n' > "${SCRATCH}/.debate-research/dev.env")
  REFUSED=$(env HOME="${SCRATCH}" debate-research --json doctor --providers | python3 -I -c 'import json, sys; print((json.load(sys.stdin).get("error") or {}).get("message") or "not refused")')
  rm -rf "${SCRATCH}"
  echo "a dev.env still setting the opt-in: ${REFUSED}"
  if [ "${REFUSED}" = "not refused" ]; then
    echo "STOP: the installed build ${TAG} does not carry v1-e07-t26. Tell the PM."
  else
    OUT=$(mktemp)
    debate-research search "carbon capture subsidies" --providers semantic_scholar --format json > "${OUT}"
    python3 -I - "${OUT}" <<'EOF'
import json
import sys

document = json.load(open(sys.argv[1]))
error = document.get("error") or {}
body = document.get("data") or error.get("details") or {}
results = body.get("results") or []
if not body:
    print(f"refused: {error.get('code')}: {error.get('message')}")
print(f"status: {body.get('status')}")
for provider in body.get("providers") or []:
    print(f"{provider['provider']}: {provider['outcome']}, {provider['queries']} queries, {provider['failed']} failed, {provider['results']} results")
    for reason in provider["reasons"]:
        print(f"  reason: {reason}")
print(f"results: {len(results)}")
print(f"with an S2 id: {sum(1 for item in results if item['identifiers'].get('semantic_scholar_id'))}")
calls = body.get("provider_calls") or []
print(f"calls not asked: {sum(1 for call in calls if call['partial'])} of {len(calls)}")
for health in body.get("provider_health") or []:
    print(f"breaker: {health['state']}, errors {health['error_count']}, skipped {health['skipped_count']}")
EOF
    rm -f "${OUT}"
  fi
fi
```

## Follow-up work

1. **A prod per-user file with the opt-in line would now stop prod.** v1-e07-t20's block (a1) added the
   line to `~/.debate-research/dev.env` only, and the operator deleted it on 2026-12-02. Any other machine
   that copied it into `prod.env` gets the refusal and its cure on the first command. There is nothing to
   file.
2. **`.env.example`'s Semantic Scholar comment** (v1-e07-t20 follow-up 2) still says "API key, if the
   account has one". It is still true, it is outside this task's packages, and I left it.
3. **Daily presets.** None asks Semantic Scholar, so `daily` is unchanged on either profile. Adding it to
   a preset remains a ranking and preset decision.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. ac1 and the node pass, and the Goal is `Succeeded`.

* **Built as the spec and the PM's context asked.**
  * The opt-in is gone, and the adapter asks HTTPS only.
  * A redirect to plain HTTP is refused, never followed, so the key never goes over plain HTTP.
  * Prod enables `semantic_scholar`, last, as dev does. Without a key it is not configured and not
    counted as partial.
  * The guides drop every HTTP sentence.
* **Decision 1 is the right mechanism.** It reuses `extra="forbid"`'s refusal and v1-e41-t01's hint
  channel, with one `REMOVED_SETTINGS` map, so a future removed setting gets its cure the same way.
  * The cure fits where the value came from: a variable, the `.env`, a profile or the per-user file.
  * No refusal quotes a value.
  * Refusing `false` too (Decision 2) is right.
* **Decision 3 is accepted.** Removing the unencrypted-provider path, and the JSON key
  `asked_over_http`, is a shape change no client reads. The tests now pin it absent.
* **The evidence.**
  * Red: 30 failed, every one at an assertion.
  * The tests that passed red are named, with why.
  * Seven planted breaks were each caught, the PM's four among them.
  * The smoke check was shown red against the pre-task code, then restored clean.
* **Deviations 1 to 3 are accepted.** The smoke check and the comparison script changed only as far
  as removing the setting forced (agreement 5, as on 2026-11-12). The CLI README is inside
  `debate_cli`. The PM adds `tests/smoke` and `scripts` to the packages in the next batch.
* **The PM checked the diff.** Only the two deviation files sit outside the packages, and no key or
  key-shaped value appears.
* **Prod.** With the next promotion, prod lists Semantic Scholar. A prod user with no key sees it as
  not configured, with the cure. The operator's opt-in was only ever in `dev.env`, and it is deleted.
* **The operator's optional block** is accepted as written. An installed dev build with `DEBATE_ENV`
  unset runs as dev, so the scratch home's `dev.env` is the one read. The PM records its lines after
  a dev build carrying this is installed.
* **The checks.** The affected set is the whole selection through `settings.py`, so it goes to the
  pull request's `ci` (agreement 10). **Merge on a green `ci`.**
* **Follow-ups:** none filed. `.env.example`'s comment is still true.

`scripts/task pr`
