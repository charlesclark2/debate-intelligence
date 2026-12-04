# Session report: v1-e08-t12-search-json-names-a-dates-precision

| | |
|---|---|
| Task | `v1-e08-t12-search-json-names-a-dates-precision` — `search --json` says whether a result's date is a day, a month or a year |
| Spec | [`plan_specs/v1/e08-research-workflows/t12-search-json-names-a-dates-precision.yaml`](../../plan_specs/v1/e08-research-workflows/t12-search-json-names-a-dates-precision.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t12-search-json-names-a-dates-precision` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

Each result in `search --json`, and so in every `--save` file, gains `date_precision` right after
`published_at`. Its value is `"day"`, `"month"` or `"year"`, or null when the result is undated. It
comes from `MergedCandidate.date_precision`. `published_at` is unchanged: a year-only Crossref date is
still `2021-01-01T00:00:00+00:00`, and `date_precision` now says `year` beside it. No key was removed,
renamed or moved.

The PM's scope addition (closing `v1-e08-t27`'s Follow-up 1) is in as well:

* `--within` passes `date_precision` through, because it is now in `RESULT_KEYS`.
* `--within`'s table shows a saved year-only date as `2021` and a month-only date as `2023-03`, as a
  search's table does.
* A file saved before this task has no `date_precision`. It shows its dates to the day as before, and
  the footer says nothing new.

**Tests came first.** Against the unchanged code, 13 failed, every one at an assertion. Eleven planted
breaks were each caught, the PM's four among them.

**For the PM first:**
* **No smoke check pinned a result's key set.** The spec says the smoke checks pin them whole, but an
  offline build's searches return no results, so none did. I added two smoke checks; one pins a
  result's key set whole through the build's own presenter (Deviation 1).
* **A dated result whose providers name no precision reads `day`.** That is OpenAlex and the feeds.
  `CandidateResult.date_precision` defines it so (Decision 1).
* **The `--within` scope is the PM's context, not the spec's text.** Deviation 2 proposes the amendment.
* **The affected set (122 files) is left to the pull request's `ci`.** Its bounded run stopped at 47%
  with no failure. The search neighbourhood (730 tests) and its slow tests pass.

## Definitions

**`date_precision` (search's JSON).** For each result:

* null when `published_at` is null;
* otherwise the merged candidate's precision, `year`, `month` or `day`;
* `day` when the candidate is dated but names no precision.

The dedupe stage gives the merged candidate the precision of the member whose date it took (v1-e07-t03).
No precision is ever raised: the presenter writes the value it is given, and only fills `day` where
the domain says None means a day.

**`--within`'s Date column.** For a saved result:

* `undated` when `published_at` is not a string starting `YYYY-MM-DD` (as before);
* the first 4 characters (`2021`) when `date_precision` is `"year"`;
* the first 7 (`2023-03`) when it is `"month"`;
* otherwise the first 10 (`2021-01-01`). That covers `"day"`, a missing key (a file saved before this
  task), null, and any value this build does not know.

It only ever shortens the saved string, so it cannot show a day the file does not hold.

## What it prints

`search --json`, one result (abridged; by hand from `CROSSREF_WORKS` in `test_search_command.py`):

```text
"published_at": "2021-01-01T00:00:00+00:00",
"date_precision": "year",
```

`search --within` on a file saved by this build, where a search would also have shown `2021`:

```text
│ 5    │ Mourning the passenger pigeon: an invented elegy │ Invented Journal │ 2021 │ scholarly │ UNKNOWN │ … │
```

The same file saved before this task shows `2021-01-01` in that cell, as `--within` always has.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `search-json-names-a-dates-precision` | Done | Tests first (`3dee88a`, red run below), then the key in `search_presenter`, `RESULT_KEYS`, `--within`'s date column, docstrings and the CLI README (`d55846b`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each result in `search --json` carries `date_precision` (day, month or year, or null when undated), and the smoke checks pin it, by tests shown failing first | PASS | **Red first:** `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests/test_search_presenter.py packages/debate_cli/tests/test_search_within.py packages/debate_cli/tests/test_search_command.py tests/smoke/test_search_smoke.py -k "precision or within or save or year or day" -n 0 -q --tb=line -p no:cacheprovider`, on the tests commit `3dee88a` against the unchanged code → `13 failed, 36 passed, 144 deselected`, each failure at an assertion ([Red run](#red-run)). **Green:** the same command → `49 passed, 144 deselected in 8.06s`. Year, month, day and null are pinned in `test_the_json_names_each_dates_precision_beside_the_period_start`, end to end in `test_a_crossref_year_only_date_reads_year_in_the_json_and_the_saved_file` (JSON and `--save`), and in the build by the smoke check `test_the_builds_search_json_names_each_dates_precision`, which also pins a result's key set whole. |
| Node: "Date precision in JSON tests pass" (`uv run pytest packages/debate_cli/tests tests/smoke -k search`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_cli/tests tests/smoke -k search -n auto -q -p no:cacheprovider` → `237 passed in 28.28s`. The same with `-m slow` selects no test. |

### Red run

The tests were committed (`3dee88a`) before any code. The pre-task code was the skeleton, because it
already refuses nothing:

* the key is absent;
* `--within` shows every date to the day and drops the key.

My first red run had 14 failures, and some were the wrong kind. Missing keys raised `KeyError`. My
table helper raised `IndexError`, because it found the table's title line, which also holds `"genetic
rescue"`. I fixed both before the commit:

* lookups now read `.get("date_precision", "<no key>")`;
* the helper reads only lines holding `│`.

The run above is after that fix: 13 failed, every one at an assertion.

Two new tests pass on the old code by design:

| Test | Why it passes on the old code | Shown failing by |
|---|---|---|
| `test_within_shows_a_saved_day_to_the_day_and_an_undated_result_as_undated` | A day and `undated` were already shown right, and must stay so. | — No planted break was aimed at it. It guards the 10-character case and `undated` against a change that shortens every date. |
| `test_within_a_file_saved_before_date_precision_shows_its_dates_to_the_day_and_says_nothing_new` | It pins the older-file behaviour, which must not change. | The "missing precision as a year" break. |

**One hand-written expectation was wrong, and I corrected it after the green run.**
`test_a_result_dated_to_the_day_reads_day_in_the_json_and_the_saved_file` expected the OpenAlex work
"Turnout in the 2026 midterm elections" at its own `publication_date`, `2026-09-30`. But dedupe merges
it with the Courier's item "Policy Center: turnout in the 2026 midterm elections". By the
`published_at` precedence (`federated_dedupe.py:320`), feeds come before OpenAlex, so the merged date is
the item's `pubDate`, `Thu, 01 Oct 2026 09:30:00 +0000`.

* I rewrote the expectation from the fixture and that rule, not from the output.
* The docstring of `OPENALEX_WORKS_DATED` gives the reason.
* The change is in `d55846b`, after the tests commit.
* The test's claim (`day` for every dated result) did not change.

### Planted breaks

Each break was applied to the committed code (`d55846b`) by a scratch script. It ran
`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest` over the four test files
(`-n auto -q --tb=line`), restored the file with `git checkout HEAD --`, and checked that the tree was
clean at the end. All were caught at assertions.

| Break | Result | Caught by (at) |
|---|---|---|
| **PM: the key left out** | 6 failed | the presenter's two tests; `--save`'s key set (`W5550100008`); the Crossref `year` and OpenAlex `day` CLI tests; the smoke check: `'<no key>'` against `'year'` |
| **PM: `day` for every date** | 3 failed | the presenter (`'day'` for the year and month works); the Crossref CLI test: `('…', 'day') == ('…', 'year')`; the smoke check |
| **PM: `--within` drops the key** (out of `RESULT_KEYS`) | 5 failed | four `--within` JSON tests (`'<no date_precision key>'`, and the saved results unchanged); the `--within` smoke check |
| **PM: a day invented for a year-only date**, `--within`'s table | 2 failed | `assert '2021-01-01' == '2021'`; the smoke check: `'2021-01' not in …` |
| **PM: a day invented for a year-only date**, search's JSON (`year` written as `day`) | 3 failed | the presenter, the Crossref CLI test and the smoke check |
| A month shown as its first day under `--within` | 1 failed | `assert '2023-03-01' == '2023-03'` |
| An undated result reads `day`, not null | 2 failed | the presenter and the smoke check: `(None, 'day')` against `(None, None)` |
| The key written last, not beside `published_at` | 1 failed | `test_date_precision_sits_right_after_published_at_in_each_result` |
| An older file reads a missing precision as a year | 1 failed | `('2021', '2023') == ('2021-01-01', '2023-03-01')` |
| `--within` ignores the saved precision | 3 failed | the year and month `--within` tests and the smoke check |
| A dated result naming no precision reads null, not `day` (the fallback rule) | 1 failed | the OpenAlex CLI test: `{None} == {'day'}` |

**The smoke checks failed before the code.** Both failed in the red run, on the build under test:

* the presenter probe: `'<no key>'` against `'year'`;
* `--within`: `2021-01-01` in the row.

### The checks before the report

| Check | Result |
|---|---|
| `.venv/bin/ruff format --check .` and `.venv/bin/ruff check .` | `2226 files already formatted`, `All checks passed!` |
| `.venv/bin/pyright` (the whole project, as CI runs it) | `0 errors, 0 warnings, 0 informations` |
| `.venv/bin/lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/check_thin_handlers.py` | `OK: 76 CLI command and API route handlers within 25 statements` |
| `uv run scripts/export_schemas.py --check` | `OK: 10 schemas in packages/debate_core/schemas are up to date`. The key is in the CLI's JSON, not the stored `Search` entity, so no schema changed. |
| `uv run scripts/check_command_blocks.py --base origin/dev` | `OK: no '#' comments in 752 shell code blocks in 269 Markdown files (1 session reports changed since origin/dev)` |
| `uv run scripts/affected_tests.py` | `122 of 803 test files (15.2%) chosen in 26.4 s from 9 changed files` |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python scripts/affected_tests.py --run --slow` | **Stopped at its 115-second limit at 47%, with no failure up to there** (load average 9 to 17 from other work on the Mac). Under agreement 10 it is left to the pull request's `ci`, which runs the same selection and its slow tests. |
| The always-run list and every chosen file that names search, daily, within or narrowing, with `-n auto`: `tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`, `test_daily_command.py`, the search command, presenter, narrowing-presenter and within files, `test_presenters_configuration_gaps_named_with_their_cure.py`, `debate_core`'s `test_search_index_store_check.py` and `test_search_within.py`, `tests/docs/test_restored_copy_search.py`, `tests/integration/test_e2e_research.py`, and `tests/smoke/test_daily_smoke.py`, `test_search_smoke.py`, `test_smoke_harness.py` | `730 passed, 1 warning in 49.42s`. The warning is the smoke harness's own deliberate socket probe (`pytest_socket … tried to use socket.getaddrinfo`). |
| The daily, search, within, integration, smoke and docs files with `-m slow` | `3 passed in 7.37s` |
| `uv run scripts/validate_specs.py`, after setting the phase | `OK: 695 files, 41 epics, 632 tasks, 22 releases` |

The ranking did not change, so no end-to-end order moved.

## Files changed

* **`packages/debate_cli/src/debate_cli/presenters/search_presenter.py`.**
  * Each result's JSON gains `date_precision` after `published_at` (`_date_precision`).
  * `RESULT_KEYS` names it, so `--within` passes it through.
  * The `## Dates` docstring says what it means.
* **`packages/debate_cli/src/debate_cli/presenters/search_within_presenter.py`.**
  * The Date column shows a saved date to its saved precision (`_date` replaces `_day`).
  * The docstring now says how a file saved before is shown.
* **`packages/debate_cli/README.md`.** One sentence in the search JSON paragraph, and one in
  "Searching within a saved search".
* **Tests.**
  * `packages/debate_cli/tests/test_search_presenter.py`: `test_the_json_keeps_the_period_start_and_names_no_precision_yet`
    pinned the key's absence "until the follow-up". It is replaced by two tests: year, month, day and
    null, and the key's place.
  * `packages/debate_cli/tests/test_search_command.py`:
    * two new tests, the Crossref year in the JSON and `--save`, and `day` for OpenAlex and feed
      results;
    * t27's two `--save` key-set pins gain `date_precision`.
  * `packages/debate_cli/tests/test_search_within.py`:
    * the hand-written saved file gains `date_precision`, with rank 5 dated to its year and rank 6 to
      its month;
    * the pre-t27 fixture drops it;
    * a new fixture stands for a file saved between t27 and this task;
    * six new tests.
  * `tests/smoke/test_search_smoke.py`: two checks, the build's presenter over the Crossref body (key
    set pinned whole) and `--within` on a saved year-only date.
* **`plan_specs/.../t12-search-json-names-a-dates-precision.yaml`**: the Goal `Succeeded`.

`debate_core` did not change. MergedCandidate already carried the precision (v1-e07-t03), and the rule
for reading a saved file is presentation.

## Deviations from the spec

1. **The spec's premise about the smoke checks did not hold.** It says "The smoke checks pin the JSON
   key sets whole, so they change with it." No smoke check pinned a search result's keys:
   * the offline build's searches reach no provider, so they return no results;
   * the only result-shaped data in `tests/smoke` was t27's hand-written `--within` file.

   To meet ac1 ("the smoke checks pin it"), I added `test_the_builds_search_json_names_each_dates_precision`:
   * the build's interpreter maps the Crossref works body with the build's own adapter;
   * it prints the results through the build's own `search_payload`;
   * it pins each result's year, month, day or null, and the key set whole.

   I also added a `--within` check. I suggest the description's sentence be amended to "No smoke check
   pins a result's keys yet; this task adds one."
2. **The `--within` scope is in the PM's context of 2026-12-03, not in the spec's text.** That context
   closes `v1-e08-t27`'s Follow-up 1:
   * the key in `RESULT_KEYS`;
   * `--within` showing a year or a month as a search does;
   * an older file unchanged.

   `origin/dev`'s copy of this spec has no amendment either. I built it as the context says, inside
   `debate_cli`, and left the spec to the PM. Proposed wording for the description: "`--within` passes
   `date_precision` through and shows a saved year-only or month-only date as a search does; a file
   saved before shows its dates as it did."

## Decisions and assumptions

1. **A dated result with no precision reads `day`.**
   * `CandidateResult.date_precision` defines None with a date as "known to the day, as for every
     provider before Crossref".
   * `federated_search_articles.py:68` stores such a date as a day on the Article already.
   * So OpenAlex, RSS and Google News results read `day`.
   * Writing null there would make a dated result look undated. It would also break the spec's
     "null when undated".
2. **The key is always written, null included,** unlike `subjects`, which is left out when empty.
   ac1 asks for null when undated, and a reader then never has to tell "no key" from "undated".
   * This is how `--within` tells a file saved before this task: it has no key.
   * Its table falls back to the day, as before.
3. **The key goes right after `published_at`.** No other key moved, so a reader that indexes keys by
   name sees no change. A test pins the place.
4. **`--within` shortens the saved string and parses no date.** The older-file path stays
   byte-for-byte the same as before (`published_at[:10]`). A hand-edited odd date shows as it did.
5. **A saved precision this build does not know reads as none.** That covers null, a non-string, or a
   word like `decade`: it shows the saved date to the day, as for an older file. The other choice was
   `undated`. That would hide a date the file holds, and `--within` refuses nothing else it tolerates.
6. **The footer says nothing about a file saved before this task,** as the PM asked. Its dates show as
   they did, so there is nothing new to explain. Running the search again with `--save` gives the
   precision.

## Operator follow-ups

None.

## Follow-up work

1. **`daily --json` has the same gap** (E08, small). Each item in `daily_presenter._item_json` carries
   `published_at` as the period's first instant and a `date` string from `display_date` (`2021`), but no
   `date_precision`. Adding it there is the same one-line rule. It was outside this task's surface
   (`search --json`).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. ac1 and the node pass, and the Goal is `Succeeded`.

* **The key is built as the spec asks.**
  * `date_precision` is `day`, `month` or `year`, or null when undated.
  * It sits right after `published_at`.
  * No key is removed, renamed or moved.
  * No day is invented: `published_at` is unchanged, and `--within` only ever shortens the saved string.
* **The PM's scope addition is in,** closing `v1-e08-t27`'s Follow-up 1.
  * `--within` passes the key through and shows `2021` and `2023-03` as a search does.
  * A file saved before this task shows its dates exactly as it did, and the footer says nothing new.
* **Decision 1 is right.** A dated result whose provider names no precision reads `day`, as
  `CandidateResult` defines it and as the Article store already treats it. Null would make a dated
  result look undated. Decisions 2 to 6 are accepted.
* **The evidence.**
  * Red: 13 failed at assertions. The first run's `KeyError` and `IndexError` were caught and fixed
    before the tests commit.
  * The two tests that pass on the old code are explained.
  * 11 planted breaks were each caught, the PM's four among them.
  * The OpenAlex expectation was rewritten from the fixture and the dedupe precedence rule, not from
    the output. That is the right way to correct a hand-written expectation.
* **Deviation 1 is a real find, and it is accepted.** No smoke check pinned a result's keys, because
  the offline build's searches return none. The new build-side presenter check now pins the key set
  whole.
* **Deviation 2 is accepted.** The PM amends the spec's description in the next batch, with the
  session's proposed wording and the smoke-check sentence.
* **The PM checked the diff.** All four commits sit inside `debate_cli`, `tests/smoke`, the spec and
  this report.
* **Follow-up 1** (`daily --json` has the same gap) goes to the PM's V1.x list (p3).
* **The checks.** The affected set (122 files) stopped at 47% with no failure, under load. It goes to
  the pull request's `ci`. The 730 neighbourhood tests and the slow tier pass. **Merge on a green
  `ci`.**

`scripts/task pr`
