# Session report: v1-e08-t27-search-within-a-saved-search

| | |
|---|---|
| Task | `v1-e08-t27-search-within-a-saved-search` — `search --within` narrows a saved search's results locally, with no provider call |
| Spec | [`plan_specs/v1/e08-research-workflows/t27-search-within-a-saved-search.yaml`](../../plan_specs/v1/e08-research-workflows/t27-search-within-a-saved-search.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t27-search-within-a-saved-search` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

`debate-research search --within <saved file> 'words'` narrows a search saved with `--save`, and asks
no provider. It keeps the saved results whose title holds every word typed, or one of whose subjects
does. They keep their saved rank. The output is a search's table and JSON.

* **`--save` gains each result's `subjects`.** These are t15's provider-neutral subjects, each with
  `name`, `scheme` and `id`. The key is left out when a result has none. No existing key changed, and
  no abstract is saved.
* **Refusals exit 2.** A missing file, a directory, a file that is not JSON, and a file that is not a
  saved search all exit 2 (`USAGE_ERROR`), naming the path and why. These are the codes the search
  command's other usage errors already use.
* **A file saved before this task** has no subjects. It is matched on titles only, and the output says
  so, with a note to run the search again.
* **Tests came first.** 60 new tests failed 56 at assertions against a skeleton that refuses nothing
  and keeps everything. 15 planted breaks were each caught, including the PM's five.

**For the PM first:**
* Two files outside `constraints.packages` changed: the CLI README's search section and one smoke
  check (Deviations 1 and 2).
* "One text holds every word" is the strict reading of the spec (Decision 1).
* The affected set is left to the pull request's `ci`. Two bounded runs passed the 60% and 69% they
  reached in 115 seconds.

## Definitions, fixed before the code

**"Holds every word".** A text holds a word when the word is one of the text's words. Words are
t15's `search_narrowing.words`:

* runs of letters and digits, so any other character splits one;
* compared after `casefold`, so case never matters.

A result is kept when **its title holds every word typed**, or when **one of its subjects holds every
word typed**. All the words must be in the same text. A title holding one word and a subject holding
the other does not keep the result (Decision 1).

**Apostrophes**, matched to t15's handling. An apostrophe splits a word, straight (`'`) or curly
(`’`) alike, because neither is a letter or digit:

* `mammoth's` is the words `mammoth` and `s`, and matches a title written `mammoth’s`;
* `nature's` finds the subject `nature's value`;
* `natures` does not find it.

t15's command quoting (`'\''`) is unaffected. `--within` prints no command.

**Whole words.** A typed word matches only a whole word:

* `vanish` does not match `vanished`, and `extinct` does not match `extinction`;
* `made-up` is the two words `made` and `up`, as `extinction` is a word of `de-extinction` in t15.

**Typed text with no letter or digit** (`' - !`) exits 2: "has no words to match".

## What it prints

```text
2 of 6 saved results for "animal" within "de-extinction"
┃ Rank ┃ Title                                 ┃ Publisher / venue ┃ Date       ┃ Type      ┃ Access  ┃ Why ┃
│ 1    │ Reviving lost species: an invented …  │ Invented Journal  │ 2024-03-01 │ scholarly │ UNKNOWN │ …   │
│ 4    │ Who speaks for the resurrected animal │ Invented Journal  │ undated    │ scholarly │ UNKNOWN │ …   │
Within /path/search-ld.json (file dated 2026-11-12): 2 of 6 results kept, in their saved rank.
No provider was asked. Matched on titles and subjects.
```

(Abridged from a run on the hand-written test file.)

* **The table** has a search's columns and its access wording: a measured status, else
  `UNKNOWN (open access)`, else `UNKNOWN`. It has one row per kept result, in saved rank.
* **The footer replaces the provider footer.** It names:
  * the file, as typed;
  * the file's date: its modification date on this machine's calendar, which is the day `--save`
    wrote it unless the file was changed since;
  * how many results were kept of how many;
  * that they are in their saved rank;
  * that no provider was asked, and what was matched.
* **No provider is named as asked.** In the JSON, `providers`, `provider_calls` and `provider_health`
  are empty lists, and `narrowing` is empty.
* **For a file without subjects** the second line is: "No provider was asked. Matched on titles only:
  no result in this file carries subjects. A search saved before searches kept subjects has none; run
  it again with --save to match on subjects too."
* **`--json`** gives a search's object, so other tools read it unchanged:
  * the keys `search_id`, `query`, `status`, `filters`, `expansion`, `results`, `narrowing`,
    `providers`, `provider_calls` and `provider_health`;
  * plus a `within` object: `file`, `file_date`, `words`, `kept`, `of`, `matched_on` (`["title",
    "subjects"]` or `["title"]`) and `note`;
  * the search's own keys come from the file;
  * each kept result is the saved result unchanged, limited to the keys a search writes
    (`RESULT_KEYS`), so an abstract a hand-edited file holds is never printed.
* **Nothing kept** exits 7 (`NO_RESULTS`), as a search that found nothing does. The message names the
  file and the words, and says "in its title" for a file without subjects.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `search-within-a-saved-search` | Done | Tests first (red run below), then `debate_core.application.search_within`, `--save`'s `subjects`, the `--within` option, its flow and presenter, the README paragraph and one smoke check. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: `--within` filters a saved file's results by title and subject words in saved rank with no provider call, refuses a missing or non-search file with exit 2, and reads an older file by titles with a note, by tests shown failing first | PASS | **Red first:** `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_search_within.py packages/debate_cli/tests/test_search_within.py packages/debate_cli/tests/test_search_command.py -k within -n 0 -q --tb=line -p no:cacheprovider`, against the skeleton → `56 failed, 4 passed`, every failure at an assertion ([Red run](#red-run)). **Green:** the same command → `60 passed`. The guard and the planted breaks are below. |
| Node: "Within a saved search tests pass" (`uv run pytest packages/debate_core/tests packages/debate_cli/tests -k within`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests packages/debate_cli/tests -k within -q -p no:cacheprovider` → `89 passed in 43.06s`. The 60 new tests and 29 older ones whose names contain "within". |

### Red run

The tests were committed (`589c862`) before any code. The skeleton:

* reads any JSON and refuses nothing;
* keeps every result and says every file keeps subjects;
* writes no `subjects` from `--save`;
* gives `--within` an option that prints the file whole.

The first red run turned up a bug in my own test helper: it read `ok` from the envelope, which has
`status`. Two lookups also failed by `StopIteration` rather than an assertion. I fixed both
(`84add98`) and ran it again. Result: `56 failed, 4 passed`, with no `KeyError`, `StopIteration`,
`TypeError` or import error.

The four that passed on the skeleton:

| Test | Why it passes on the skeleton | Shown failing by |
|---|---|---|
| `test_within_a_file_with_subjects_matches_on_them` | The skeleton says every file keeps subjects, which is this file's right answer. | Its partner, the older-file test, failed. |
| `test_a_result_without_subjects_has_none_for_within` | Its right answer is "nothing". | — |
| `test_the_within_guard_fails_a_command_that_builds_its_providers` | It tests the guard itself, on a plain search. | — |
| `test_save_for_search_within_keeps_no_abstract` | Its right answer is "nothing". | The "abstract saved" break. |

After the planted breaks I strengthened `test_within_splits_on_a_hyphen_and_matches_whole_words`
(`6e7971f`, below). The skeleton keeps everything, so that test fails on it either way.

### The guard

An autouse fixture in `packages/debate_cli/tests/test_search_within.py` wraps every `--within` test.
These raise, and are recorded, if called:

* `ServiceContainer.federated_search`, `ServiceContainer.discovery_providers` and
  `ServiceContainer._discovery_registry`;
* `ProviderRegistry.from_settings`;
* `httpx.AsyncClient.__init__` and `httpx.Client.__init__`.

Teardown fails the test if anything was recorded. A self-test runs a plain search under the guard and
sees `["ServiceContainer.federated_search"]` recorded.

Two other checks cover the same ground:

* the end-to-end test in `test_search_command.py` checks that the recorded transport received no new
  request;
* the smoke check runs under the recorded tier's network guard.

### Planted breaks

Each break was applied to the committed code by a scratch script. The script ran
`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest <the two within files>
packages/debate_cli/tests/test_search_command.py packages/debate_core/tests/application/test_search_narrowing.py
-k "within or narrow" -n 0 -q --tb=line -rfE`, then restored the file with `git checkout HEAD --`. It
checked that the tree was clean at the end. Every break was caught at an assertion.

| Break | Result | Caught by (at) |
|---|---|---|
| **PM: a provider asked** (`cli.services.federated_search(...)` in the flow) | 21 failed, 21 errors | Every `--within` CLI test errors at teardown: "search --within built a provider or an HTTP client", `['ServiceContainer.federated_search']`. The 21 also fail on their exit codes. |
| **PM: the rank re-sorted** (by title) | 9 failed | `[3, 5, 1] == [1, 3, 5]`, `[2, 1] == [1, 2]`, and the end-to-end `[7, 6, 8, 5] == [5, 6, 7, 8]` |
| **PM: "any word" for "every word"** | 7 failed | `[1, 3, 5] == [3]` (`invented mammoth`), `[1, 2, 6] == [1, 2]`, `[2, 3] == [2]` |
| **PM: an old file refused instead of noted** (exit 2 from the reader) | 2 failed | Both CLI older-file tests, on the exit code |
| **PM: an abstract saved** (`"abstract": candidate.snippet` in the result JSON) | 2 failed | The saved key set (`W5550100008`), and `assert not ['ABSTRACTSENTINEL', 'SNIPPETSENTINEL']` |
| The kept results renumbered 1, 2, 3 | 6 failed | `[1] == [5]`, end-to-end `[1, 2, 3, 4] == [5, 6, 7, 8]` |
| `subjects` written when empty | 1 failed | The saved key set |
| A title's words and a subject's combined | 1 failed | `[4] == []` (`resurrected welfare`) |
| Part of a word matches | 1 failed | `[2] == []` (`vanish`). **Missed at first:** the only whole-word case, `extinct`, was not part of any title or subject either. Strengthened in `6e7971f`. |
| The saved `providers` and `provider_calls` passed through | 2 failed | `([], [{...}], []) == ([], [], [], [])` |
| A saved result printed whole (no key list) | 1 failed | `'SENTINEL' not in ...` |
| A new search's options not refused | 7 failed | Each option case, on the exit code |
| A missing file read as "could not be read" | 1 failed | `<path>: no such file` not in the message |
| Subjects from a result's first record only | 2 failed | `['Animal welfare', 'cloning'] == [..., 'ethics']`, and t15's narrowing test for two providers |
| Every file read as keeping subjects | 3 failed | `True is False`, the note line, "in its title" |

The smoke check was written after the code. I showed it failing by making `--within` fall through to
a plain search: `NetworkAttempted: 20 outbound network call(s) refused` (`api.openalex.org`,
`api.crossref.org`, the feeds).

### The checks before the report

| Check | Result |
|---|---|
| `.venv/bin/ruff format --check .` and `.venv/bin/ruff check .` | clean |
| `.venv/bin/pyright` (the whole project, as CI runs it) | `0 errors, 0 warnings, 0 informations` |
| `.venv/bin/lint-imports` | `Contracts: 20 kept, 0 broken.` |
| `uv run scripts/check_thin_handlers.py` | `OK: 76 CLI command and API route handlers within 25 statements`. `search` is at 25: the `--within` branch is two statements, and its flow is in `debate_cli/search_within.py`. |
| `uv run scripts/export_schemas.py --check` | `OK: 10 schemas in packages/debate_core/schemas are up to date` |
| `uv run scripts/check_command_blocks.py` | `OK: no '#' comments in 752 shell code blocks in 266 Markdown files` |
| `uv run scripts/affected_tests.py` | `124 of 799 test files (15.5%) chosen in 23.8 s from 13 changed files` |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python scripts/affected_tests.py --run --slow` | **Stopped at its 115-second limit both times, with no failure up to there.** The first run reached about 60% of the selection with a load average of 32 to 40 from other work on the Mac. The second, at a load of about 14, reached 69%. So the set takes over two minutes here, and under agreement 10 it is left to the pull request's `ci`, which runs the same selection and its slow tests. |
| The always-run list and every file the affected set chose that names search, daily or narrowing: `tests/architecture tests/specs` `test_app.py` `test_help_rendering.py` `test_container_factories.py`, the daily, search, presenter, narrowing and within test files of both packages, `test_search_index_store_check.py`, `tests/docs/test_restored_copy_search.py`, `tests/integration/test_e2e_research.py`, and `tests/smoke/test_daily_smoke.py`, `test_search_smoke.py` and `test_smoke_harness.py`, with `-n auto` | `724 passed, 1 warning in 36.26s`. The warning is the smoke harness's own deliberate socket probe. |
| The same search, daily, narrowing, integration, smoke and docs files with `-m slow` | `3 passed in 6.26s` |
| `uv run scripts/validate_specs.py`, after setting the phase | `OK: 694 files, 41 epics, 631 tasks, 22 releases`, with the Goal `Succeeded`. Its warnings are about other tasks' specs; none names this task. |

`tests/integration` names neither keywords, narrowing nor `--save`. The ranking did not change, so no
end-to-end order moved.

## Files changed

* **`packages/debate_core/src/debate_core/application/search_within.py`** (new). The rule:
  * `read_saved_search` refuses a document that is not a saved search, saying why;
  * `within` keeps the results that hold every word, in saved rank;
  * `NotASavedSearch` and `NoWordsToMatch` are its errors.
* **`packages/debate_core/src/debate_core/application/search_narrowing.py`.** `result_subjects`
  (every record's subjects, a name once ignoring case) moved here from inside t15's tally, so the
  narrowing counts and `--save` read one function. t15's narrowing tests pass unchanged.
* **`packages/debate_cli/src/debate_cli/presenters/search_presenter.py`.**
  * Each result's JSON gains `subjects`, left out when it has none.
  * `RESULT_COLUMNS` and `RESULT_KEYS` are named so that `--within` shares them.
* **`packages/debate_cli/src/debate_cli/presenters/search_within_presenter.py`** (new). The table,
  the footer lines, the JSON and the exit-7 failure.
* **`packages/debate_cli/src/debate_cli/search_within.py`** (new). The flow:
  * the refusals, each a `typer.BadParameter` on `--within`;
  * the refusal of a new search's options;
  * the exit code.
* **`packages/debate_cli/src/debate_cli/commands/search.py`.**
  * The `--within SAVED_FILE` option and its two-statement branch.
  * The help text and the exit-code lines (2, and 7 with `--within`).
  * A `## --within` section in the module docstring.
* **Tests.**
  * `packages/debate_core/tests/application/test_search_within.py`: 27 cases.
  * `packages/debate_cli/tests/test_search_within.py`: 30 cases, with the guard.
  * `packages/debate_cli/tests/test_search_command.py`: 3 cases. They cover:
    * `--save`'s `subjects` and key set, pinned by hand from `works_keywords.body.json`;
    * no abstract saved;
    * save then `--within`, end to end.
  * `test_search_command.py` also adds `--within` to the flags `--help` must list.
* **`tests/smoke/test_search_smoke.py`.** One check: the build narrows a hand-written saved file and
  refuses a missing one (Deviation 2).
* **`packages/debate_cli/README.md`.** A "Searching within a saved search" paragraph in the search
  guide, and the exit table's rows 2 and 7 (Deviation 1).

## Deviations from the spec

1. **`packages/debate_cli/README.md` changed** (the CLI README's search section). The PM's context
   counts it as outside `constraints.packages`. The change it forced is the exit table. Rows 2 and 7
   would otherwise be incomplete: `--within` adds a usage error, and a "nothing kept" that is not
   "every provider answered". I also added one paragraph saying how a student uses `--within` and
   what it matches. That paragraph is the search guide's narrowing section continued, as t15's PM
   review asked of that guide.
2. **`tests/smoke/test_search_smoke.py` gained one check.** `tests/smoke` is not in
   `constraints.packages`. Working agreement 5 asks every task that changes a user-facing surface to
   add or update its smoke checks for validate-dev, and the two conflict. I followed the agreement
   and name it here, so the PM can amend the packages or ask for the check to come out. It takes
   about 2 seconds and needs no network.
3. **`search.schema.json` did not change.** It describes the stored `Search` entity, not the CLI's
   JSON. `scripts/export_schemas.py --check` reports every schema up to date.

## Decisions and assumptions

1. **One text must hold every word.** The spec says "whose title has every word typed, or that carry
   a subject with those words". I read that as: the title holds them all, or one subject holds them
   all.
   * So `resurrected welfare` does not keep a result whose title has `resurrected` and whose subject
     is `animal welfare`.
   * The looser rule (title and subjects together) is a one-line change, and a planted break shows
     the tests would see it.
2. **Whole words only, as t15 compares a subject with a query.** A student typing `clone` will not
   find `cloning`. Prefix matching would find more, but it is not t15's rule, so I left it out
   (Follow-up 3).
3. **How an older file is recognised.**
   * `subjects` is left out of a result with none, as the PM asked. So a file whose results carry no
     subjects at all is treated as an older file: "no result in this file carries subjects".
   * That is every file saved before this task. It is also a new file whose results came with none,
     such as a feeds-only search.
   * The note is worded to be true of both. It says no result carries subjects, and that a search
     saved before searches kept them has none.
   * Exact detection needs a new top-level key on every search's JSON. The PM did not ask for one,
     so I did not add it (Follow-up 2).
4. **The file's date is its modification date**, local. `--save` writes the file in one step when
   the search ends. The search's ULID would also give the search's time. I did not use it: the PM
   asked for "the file's date", and the modification date needs no decoding.
5. **The date column shows a saved date to the day.** A saved result does not keep how precisely its
   provider knew the date. A Crossref year-only date therefore shows as `2021-01-01` under
   `--within`, where the search showed `2021` (Follow-up 1). The module docstring says so.
6. **The JSON.**
   * The search's own keys come from the file.
   * The provider lists and `narrowing` are empty.
   * Each result is limited to `RESULT_KEYS`, the keys a search writes, so `--within` never prints a
     key a search does not. A hand-edited `abstract` or `snippet` is the tested case.
   * A key a newer build adds would be dropped until this list names it.
7. **Each subject's JSON is `{"name", "scheme", "id"}`.** That is t15's `narrowing` vocabulary, with
   `name` in place of `subject`.
8. **Only `--format` and `--json` go with `--within`.**
   * Every other option given on the command line exits 2, naming each: the window, `--max-results`
     (even at its default), `--providers`, the expansion options, `--save`, `--auto-cut` and its
     options, and `--max-cost`.
   * The check reads Click's parameter source by name (Typer vendors its own Click).
   * It refuses only options typed on the command line, so an environment default never trips it.
9. **A `--json` envelope is not accepted as a saved file.** It is refused as "it has no search_id",
   with "give the file search --save wrote". The PM's words name the `--save` file.
10. **Exit codes.**
    * Refusals are `typer.BadParameter` on `--within`. That gives exit 2 and `USAGE_ERROR`, as
      `--save`'s "is not a directory" and `--since` after `--until` do.
    * In JSON mode Click also prints its usage panel on stderr. Every `search` usage error does that
      today.
    * Nothing kept is exit 7, `NO_RESULTS`. Its panel prints no details, because the lines above it
      already name the file and the count.
11. **The file, not the stored search.** As t15's proposal reasoned, the student named the file, and
    no command lists stored searches.

## Operator follow-ups

None.

## Follow-up work

1. **A saved date's precision** (E08, small). `--save` could keep each result's `date_precision`,
   additively and left out when it is a full day. `--within` would then show `2021` as a search
   does. Today a year-only date shows as its first day.
2. **Exact detection of an older file** (E08, the PM's call). A top-level key on every search's JSON
   would let `--within` tell a file saved before subjects from one whose results have none.
   * The cost: one key in every search's JSON.
   * The gain: the note would show only when it is the cure.
3. **Prefix matching** (E08, after a coach tries it). Whether `clone` should find `cloning`. Whole
   words follow t15. A coach's first use of `--within` on the de-extinction search will show whether
   students type stems.
4. **`--within` with `--save`.** Saving a narrowed list, so it can be narrowed again, is refused
   today with the other new-search options.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. ac1 and the node pass, and the Goal is `Succeeded`.

* **The definitions came first, and they follow t15.**
  * Whole words are compared after casefold.
  * An apostrophe splits a word.
  * One text, the title or a single subject, must hold every word typed.
  * Decision 1's strict reading is the one the spec's wording supports, and it is right for a
    student narrowing. The looser rule is a one-line change if a coach asks for it.
* **No provider is asked, and that is proven, not asserted.** The autouse guard traps the
  container's search and discovery factories, the provider registry and both httpx clients, and it
  is self-tested on a plain search. The end-to-end test checks that the recorded transport saw no
  new request. The smoke check was shown failing with 20 refused calls.
* **The forbidden list holds.**
  * `subjects` is additive and left out when empty.
  * No existing key changed.
  * No abstract is saved or printed, and `RESULT_KEYS` keeps a hand-edited one out.
  * The PM checked the diff: the only "abstract" key in it is the report's own planted-break line.
* **The evidence.**
  * Red: 56 failed at assertions, after the session's own helper bug was found and fixed first.
  * The four that passed on the skeleton are explained.
  * 15 planted breaks were caught, the PM's five among them. The one missed at first (part of a word
    matching) was closed with a stronger test, not explained away.
* **Decisions 2 to 11 are accepted.** Refusing a new search's options with `--within`, and refusing a
  `--json` envelope as a saved file, keep the two flows from blurring.
* **The deviations are accepted.**
  * The CLI README lives inside `debate_cli`, as on 2026-12-03 for `v1-e07-t26`.
  * The smoke check follows agreement 5. The PM adds `tests/smoke` to the packages in the next batch.
  * No schema changed.
* **Follow-ups 1 to 4 go to the PM's V1.x list** (p3): a saved date's precision, telling an older
  file apart exactly, prefix matching after a coach tries it, and `--within` with `--save`.
* **The checks.**
  * The affected set (124 files) stopped at its bound twice, at 60% and 69%, with no failure, under
    the load of other sessions. It goes to the pull request's `ci`.
  * The 724 neighbourhood tests and the slow tier of the files it reaches pass.

  **Merge on a green `ci`.**

`scripts/task pr`
