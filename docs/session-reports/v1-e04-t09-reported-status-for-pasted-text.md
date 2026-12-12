# Session report: v1-e04-t09-reported-status-for-pasted-text

| | |
|---|---|
| Task | `v1-e04-t09-reported-status-for-pasted-text` — fetch --paste can report the access status of the user's own copy |
| Spec | [`plan_specs/v1/e04-article-retrieval/t09-reported-status-for-pasted-text.yaml`](../../plan_specs/v1/e04-article-retrieval/t09-reported-status-for-pasted-text.yaml) |
| Epic / release | `v1-e04-article-retrieval` / `v1.3` |
| Branch | `task/v1-e04-t09-reported-status-for-pasted-text` |
| Session status | COMPLETE |

## Summary

`debate-research fetch --paste` takes `--reported-status`, so a coach can store his own subscriber's
copy with the access status he reports for it. The recommended list has two values, `PAYWALLED` and
`NOT_FOUND`; the PM rules on it at review (below, first). The value is stored on the USER_SUPPLIED
snapshot as reported and printed in the panel as `PAYWALLED, as you reported it; not checked`. In
`--json` it is `access_status`, the report's and the snapshot's, and `fetch_result.v1.json` now holds
a pasted copy to `UNKNOWN` or the list. Any other value, or the option without `--paste`, is a usage
error (exit 2). With no option a new copy is `UNKNOWN`. The attestation and the exit codes are
unchanged. The list lives in `debate_core` (`REPORTABLE_ACCESS_STATUSES` in
`application/article_fetch.py`), and the CLI's help, messages and choices are built from it.
**Look first** at the proposed list and at the three PM questions in the relay block under Decisions.
The most important is that a paste which creates an article also gives the *article* the reported
status, which `search --cut` then reads as "an earlier retrieval recorded this source as PAYWALLED".

## Proposed `--reported-status` values (for the PM's ruling)

A value is on the list when a person reading their own copy can see it for themselves. No value says
the platform retrieved the text.

| Value | What the user attests by reporting it |
|---|---|
| `PAYWALLED` | They read it through a subscription, a library login or a registration. |
| `NOT_FOUND` | The page at `--source-url` no longer resolves; their copy is from print, an archive or a file they saved. |

Left out, each with its reason:

| Value | Why it is not on the list |
|---|---|
| `ACCESSIBLE` | Its meaning is "full text was retrieved from the publisher": it would say the platform retrieved the text. |
| `UNKNOWN` | It is what no report is. Leave the option out instead. |
| `BLOCKED` | A bot challenge served to the fetcher. A person who reads past it was not blocked, so it describes the platform's fetcher, not the copy. |
| `ROBOTS_DISALLOWED` | The platform's own robots rule. A reader is not bound by it and cannot see it from the page. |
| `UNSUPPORTED_TYPE` | The platform's extractor limit (or an encrypted document it will not read). It says nothing about the user's access. |
| `ERROR` | A failed request by the platform. It is transient, and `fetch` again is the answer. |

The list is one constant, so a ruling that changes it changes `REPORTABLE_ACCESS_STATUSES`, the hand-written
`REPORTABLE` tuples in the two test files, the "PAYWALLED or NOT_FOUND" strings in the CLI tests, and
three prose places: the `fetch` docstring's help line, the module docstring and the README table. The
schema is regenerated from the constant (`uv run scripts/export_schemas.py`).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `reported-status` (Reported status for pasted text) | Done | Red against an ignoring skeleton (commit `57d0b77`), green in `2443a9d`, README in `1c90089`. The smoke check the PM asked for is in the same node (working agreement 5). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a reported status reaches the snapshot, the panel and `--json`, which validates against the schema | PASS | `test_paste_with_a_reported_status_stores_it_on_the_user_supplied_snapshot_and_reports_it_in_json[PAYWALLED/NOT_FOUND]` checks the stored snapshot, `data.access_status` and `data.snapshot.access_status`, and every `--json` run is validated against the committed `fetch_result.v1.json` by the file's `envelope()`. The panel test is `test_paste_with_a_reported_status_prints_it_in_the_panel_as_reported`. In core, `test_pasted_text_with_a_reported_status_is_stored_and_reported_with_it`, and `test_the_schema_takes_a_pasted_copy_only_with_a_status_its_user_may_report` shows the schema refusing ACCESSIBLE, BLOCKED, ROBOTS_DISALLOWED, UNSUPPORTED_TYPE and ERROR on a pasted copy, and a report whose status differs from its snapshot's. |
| ac1: a value outside the list is a usage error | PASS | `test_paste_with_a_status_outside_the_list_is_a_usage_error_naming_the_list_and_stores_nothing` covers the 6 left-out statuses plus `PUBLISHER_RETRIEVED`, `USER_SUPPLIED`, `paywall` and the empty string: exit 2, the message names the list, nothing stored, nothing fetched. The `--json` case returns the `USAGE_ERROR` envelope, and the option without `--paste` is also exit 2. `ArticleFetch.ingest_pasted` refuses an unlisted status itself (ValueError, nothing stored) for any caller but the CLI. |
| ac1: no option keeps UNKNOWN | PASS | `test_paste_without_a_reported_status_stores_and_prints_unknown` (stored UNKNOWN, panel `UNKNOWN, none reported`). The existing `test_paste_from_stdin_in_json_reports_user_supplied_in_the_schema` still pins `UNKNOWN` in `--json`. |
| ac1: tests shown failing first | PASS | Red run on commit `57d0b77` (the option and the constant exist and are ignored): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 0 -q -rA --tb=line … -k "reported or reportable or …"` → **31 failed, 15 passed**. Every failure is an assertion on behaviour: `('UNKNOWN','UNKNOWN') == ('PAYWALLED','PAYWALLED')`, `DID NOT RAISE ValueError`, the panel or help text missing, the schema accepting ACCESSIBLE, a reused snapshot id where a new copy was due. None was an import or collection error. Of the 15 passing, 12 are existing tests the `-k` swept in. The other 3 are new tests that pin behaviour which must not change, so they pass on the skeleton by design: attestation still refuses with a status (exit 1), the same status reuses the copy, and no status reuses it. |
| Node: Fetch command tests pass (`uv run pytest packages/debate_cli/tests/test_fetch_command.py -k paste`) | PASS | Bounded with `scripts/hard_stop.py 115` → `75 passed in 3.31s`. |
| Forbidden: pasted text reported or stored as PUBLISHER_RETRIEVED | Held | The provenance is still set only by `ingest_user_text` (USER_SUPPLIED). Each new CLI and core test asserts USER_SUPPLIED on the report and on the stored snapshot. `PUBLISHER_RETRIEVED` as a value is a usage error. |
| Forbidden: a value stored without attestation | Held | `test_paste_with_a_reported_status_but_no_attestation_stores_nothing_and_exits_one`: exit 1 `USER_TEXT_NOT_ATTESTED`, 0 snapshots. |
| Forbidden: network or AWS access in any test | Held | Every new test runs on the in-memory fakes or the smoke harness's guarded install. The smoke check asserts nothing is fetched (`fetched: false`), and the harness's network guard refuses any host. |

### Smoke check (working agreement 5)

`tests/smoke/test_fetch_smoke.py::test_pasted_text_carries_the_access_status_its_user_reports_and_any_other_is_a_usage_error`
runs the built CLI. `--reported-status ACCESSIBLE` exits 2 with `USAGE_ERROR` and stores nothing.
`--reported-status PAYWALLED` exits 0 with `access_status` PAYWALLED on the report and the snapshot,
provenance USER_SUPPLIED, not fetched, and the pasted words appear in no output. The help names the
option.

* Green: `hard_stop.py 115 … pytest -q tests/smoke/test_fetch_smoke.py -m "not live"` → `5 passed in 4.86s`.
* Red against the skeleton: `git checkout HEAD~1 -- packages/debate_cli/src packages/debate_core/src packages/debate_core/schemas`,
  then the same run → `1 failed, 4 passed`. The new check failed because `ACCESSIBLE` exited 0 and
  stored `UNKNOWN`. The tree was restored with `git checkout HEAD -- …`, and `git status` was clean.

### Mutation run (12 mutants, each against the three changed test files, `-x`)

Each mutant was applied to the committed tree and restored with `git checkout HEAD --` before the next.
No Hypothesis property is involved. **All 12 caught**, each by a failing assertion. One note on
"CLI takes any AccessStatus name": the CLI then hands `BLOCKED` to `ArticleFetch`, which raises, so
the run still stores nothing. The test fails because the exit is not 2, which is the CLI's own
contract.

| Mutant | First test to fail |
|---|---|
| Reuse ignores the reported status | `test_a_paste_stored_again_with_another_reported_status_is_a_new_copy_holding_it` |
| Reuse demands an equal status even with no report | `test_a_paste_stored_again_without_cite_options_keeps_the_newest_copys_fields` |
| A new copy is always UNKNOWN | `test_paste_with_a_reported_status_stores_it_on_the_user_supplied_snapshot_and_reports_it_in_json` |
| ArticleFetch accepts any status | `test_pasted_text_with_a_status_outside_the_list_is_refused_and_stores_nothing[UNKNOWN]` |
| ArticleFetch drops the status | `test_paste_with_a_reported_status_stores_it_on_the_user_supplied_snapshot_and_reports_it_in_json` |
| BLOCKED joins the list | `test_paste_with_a_status_outside_the_list_is_a_usage_error_naming_the_list_and_stores_nothing[…]` |
| CLI takes any AccessStatus name | `test_paste_with_a_status_outside_the_list_is_a_usage_error_naming_the_list_and_stores_nothing[…]` |
| CLI is case-sensitive | `test_paste_reported_status_is_taken_in_any_case` |
| CLI takes the option without `--paste` | `test_a_reported_status_without_paste_is_a_usage_error_and_fetches_nothing` |
| Panel shows the bare status | `test_paste_with_a_reported_status_prints_it_in_the_panel_as_reported` |
| Schema: a USER_SUPPLIED report may be ACCESSIBLE (committed JSON edited) | `test_the_schema_takes_a_pasted_copy_only_with_a_status_its_user_may_report` |
| Schema: the snapshot's status unconstrained (committed JSON edited) | the same test |

### Checks before the report

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 115-second limit (exit 124).** It chose 250 of 827 test files (30.2%) in 25.2 s from 11 changed files (the hub modules `article_service.py` and `article_fetch.py` reach far). Under working agreement 10 a set over about two minutes is not handed to the operator: the pull request's `ci` runs the same affected set. |
| Within the limit, the always-run list plus the test files of every changed module and their direct readers: `tests/architecture/ tests/specs/`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`, `test_cut_command.py`, `test_fetch_command.py`, `test_article_fetch.py`, `test_article_service.py`, `test_snapshot_canonical_url.py`, `test_card_service.py`, `domain/test_schemas.py`, `tests/cli/test_fetch_cli.py`, `tests/smoke/test_fetch_smoke.py`, `tests/smoke/test_cut_smoke.py`, with `-m "not live"` | `752 passed in 45.56s` |
| The same changed files with `-m "slow and not live"` | No slow tests in them (`no tests ran`) |
| `uv run ruff format --check packages/debate_cli packages/debate_core tests/smoke` / `uv run ruff check …` | `1242 files already formatted` / `All checks passed!` |
| `uv run pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 77 CLI command and API route handlers within 25 statements` |
| `uv run python scripts/check_command_blocks.py` / `docs_index.py --check-descriptions` / `check_links.py` | OK / all 75 documents described / `OK: 4166 relative links` |
| `uv run scripts/validate_specs.py` | `OK: 702 files, 41 epics, 639 tasks, 22 releases` |

## Files changed

* `packages/debate_core/src/debate_core/application/article_fetch.py`: adds `REPORTABLE_ACCESS_STATUSES`
  (each value with what the user attests) and `reportable_statuses_phrase()`. `ingest_pasted` takes
  `reported_access_status` and refuses an unlisted one. The field descriptions now say a pasted copy's
  status is reported, and the schema holds a USER_SUPPLIED report to UNKNOWN or the list, the same on
  report and snapshot, and refuses ACCESSIBLE on one.
* `packages/debate_core/src/debate_core/application/article_service.py`: `reported_access_status`
  is now `AccessStatus | None` (None means no report, stored as UNKNOWN), and the reuse rule counts
  it as part of the copy. Docstrings updated.
* `packages/debate_core/schemas/fetch_result.v1.json`: regenerated with `scripts/export_schemas.py`.
  It was the only schema that changed.
* `packages/debate_cli/src/debate_cli/commands/fetch.py`: the `--reported-status` option,
  case-insensitive, with help built from the list. Adds its usage errors, the panel's reported
  wording, and updated module, help and exit-code text.
* `packages/debate_cli/README.md`: the option, the value table and the exit-2 row.
* Tests: `packages/debate_cli/tests/test_fetch_command.py` (22 new cases, counted from `--collect-only`),
  `packages/debate_core/tests/application/test_article_fetch.py` (10),
  `packages/debate_core/tests/application/test_article_service.py` (2),
  `tests/smoke/test_fetch_smoke.py` (1).

## Deviations from the spec

None. Two notes for the PM:

* The spec's packages list names `debate_core.application`, which covers `article_service.py`.
  The reuse rule there had to change. Otherwise, pasting text already stored would reuse the old
  UNKNOWN copy, and the reported status would never reach the snapshot, which ac1 requires.
* The spec's plan has no smoke node. The PM's message asked for one (working agreement 5), and it
  lives under `tests/smoke`, which is in the task's packages.

## Decisions and assumptions

* **The list's rule:** a status is reportable when a reader of their own copy can see it for
  themselves. This rule is what keeps ACCESSIBLE out. It also keeps out the four statuses that
  describe the platform's fetcher.
* **The status is part of the copy, as a stated cite is** (`v1-e06-t12`'s rule, applied the same way).
  A snapshot is immutable. So identical text with no `--reported-status`, or with the newest copy's own,
  reuses that copy *and its status*. Another status stores a new copy, which `cut --from-paste` then
  reads. As a result, re-pasting the same text without the option after a PAYWALLED copy reports
  PAYWALLED, not UNKNOWN. "No option keeps UNKNOWN" is read as: a copy stored with no report is
  UNKNOWN. That reading is question 2 below. There is also no way to go back from a reported status to
  UNKNOWN on identical text, since `UNKNOWN` is not a value. That is rare and fixable by the ruling.
* **Case:** `paywalled` is taken as `PAYWALLED`. The stored and printed value is always the enum's.
* **Panel wording:** for a pasted copy the "Access status" row reads `<STATUS>, as you reported it; not
  checked`, or `UNKNOWN, none reported`. A retrieval's row is unchanged. No `--json` key was added:
  smoke and other pins compare key sets whole, and `provenance_mode: USER_SUPPLIED` already tells a
  program the status is reported. The field descriptions in the schema say so.
* **Older builds:** the stored values are existing `AccessStatus` members, so every build reads a copy
  stored with one. Unlike stated cites, no build floor applies.
* **Where the status shows in cut and the card** (the PM asked):
  * **DOCX cite line: does not show it.** `format_cite` reads only the provenance and prints
    `…; accessed <date>; user-supplied text`.
  * **`cut --from-paste` panel: does not show it.** Its fetch line is
    `USER_SUPPLIED <url> (your stored copy answered; nothing was fetched)`.
  * **`cut --json` fetch progress line: shows it.** Its `access_status` field carries the reported
    value as stored (`cut_presenter.py`, `fetched()`).
  * **Card record: has no access status of its own.** `CardService` cuts a USER_SUPPLIED snapshot
    whatever status it carries, as before.
  * Nothing in cut was changed. Whether the cite line should carry the report is question 3.

### Questions for the PM

```text
PM questions from v1-e04-t09-reported-status-for-pasted-text (fetch --paste --reported-status)

1. A paste that CREATES an article also sets the article's access_status to the reported value.
   This rule is ArticleService's, from v1-e04-t05, and was unchanged here, but the CLI could not
   reach it before: it always passed UNKNOWN.
   Effects now reachable: `search` lists the article with the reported status, and `search --cut`
   (batch cut) skips it as KNOWN_INACCESSIBLE with the detail "an earlier retrieval recorded this
   source as PAYWALLED, so it was not fetched again". That wording is wrong for a report. Read from
   the code (federated_search_articles.py matches stored articles by canonical URL;
   batch_cut_service.py's KNOWN_INACCESSIBLE); not run end to end.
   Options:
   (a) Follow-up task: a report never sets the article's status. The article stays UNKNOWN until
       the platform measures one, and batch cut fetches it once and finds out.
   (b) Follow-up task: keep the rule, but batch cut words a reported status as reported
       ("your pasted copy reports this source as PAYWALLED").
   (c) Accept as is.
   Recommendation: (a). The article's status is "the latest known answer to can we legitimately
   read this?", and a measurement answers that, not a report. It costs one polite fetch per such
   source, and it also fixes the search listing.

2. Re-pasting identical text with no --reported-status reuses the newest copy and its reported
   status (as stated cite fields do since v1-e06-t12), so it does not revert to UNKNOWN. I read "no
   option keeps UNKNOWN" as "a copy stored with no report is UNKNOWN".
   Options: (a) keep it so (built); (b) no option always means UNKNOWN, so re-pasting without it
   stores a new UNKNOWN copy that cut --from-paste would then read.
   Recommendation: (a). It matches the stated-cite rule, and (b) silently downgrades a copy's status.

3. Should the DOCX cite line carry a reported status, e.g. "...; user-supplied text, reported
   paywalled"? Today it shows only "user-supplied text".
   Recommendation: no follow-up unless the coach asks. A debate cite names where the text came
   from, which "user-supplied text" already does, and a reported status is not checked.

And the ruling the task asks for: the --reported-status list. Recommended: PAYWALLED and NOT_FOUND
(table in the report, with the reason each other status is left out).
```

## Operator follow-ups

None. The affected set ran past the two-minute line, and under working agreement 10 it is left to the
pull request's `ci`, which runs the same affected set. That is not a hand-off.

## Follow-up work

* Depending on PM question 1: a report should not set an Article's access status, or batch cut
  should word a reported one as reported (E04 or E08's batch cut).
* Depending on PM question 3: the cite note for a reported status (E06). Recommended: none.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-12

**Notes:**

Accepted, Goal `Succeeded`, plain `scripts/task pr`. The branch is rebased on `origin/dev` at f63b520
(#1013), the worktree is clean, and it has 5 commits.

1. **The list is ruled: `PAYWALLED` and `NOT_FOUND`, as recommended.** The rule (a reader can see it for
   themselves on their own copy) is the right test. It keeps `ACCESSIBLE` and the four
   fetcher-describing statuses out. One constant in `debate_core` drives the help, the messages, the
   choices and the schema.
2. **Q1: (a), as a follow-up task.** A user's report never sets the Article's access status. The
   Article stays `UNKNOWN` until the platform measures one, which also fixes the search listing and
   batch cut's "an earlier retrieval recorded" wording. The PM files it in the next batch (E04, P3).
   Until then the effect is a skip with misleading wording, not a wrong card, so it does not block
   this merge.
3. **Q2: (a), as built.** Identical text with no option reuses the newest copy and its status, the
   same rule as stated cites. "No option keeps UNKNOWN" means a copy stored with no report is
   `UNKNOWN`.
4. **Q3: no.** The DOCX cite line stays "user-supplied text". No follow-up unless the coach asks.
5. **Built well.** It was red first (31 failed, all behaviour assertions), and `ingest_pasted` refuses an
   unlisted status for every caller. Attestation and the exit codes are unchanged, and
   `PUBLISHER_RETRIEVED` can never be reported. Changing the reuse rule in `article_service.py` was
   needed for ac1 and is within the packages. The smoke check is accepted (working agreement 5). The
   affected set is left to the PR's `ci` (working agreement 10).

