# Session report: v1-e43-t13-an-article-that-cant-be-read-takes-no-place-in-a-find

| | |
|---|---|
| Task | `v1-e43-t13-an-article-that-cant-be-read-takes-no-place-in-a-find` — An article that can't be read takes no place in a find |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t13-an-article-that-cant-be-read-takes-no-place-in-a-find.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t13-an-article-that-cant-be-read-takes-no-place-in-a-find.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t13-an-article-that-cant-be-read-takes-no-place-in-a-find` |
| Session status | PARTIAL: ac6 is the coach's, after the build is installed |

## Summary

`find` and `search --auto-cut` now count the articles that were read. One that can't be read takes no place, and
the walk goes on to the next ranked result until 20 were read (or `--max-results`), 40 were tried, 10 minutes
have passed, or `--max-cost` is reached. No source is asked for more: the extra results are ones the search had
already found and dropped. The search still stores and shows 20. `daily --auto-cut`, the web's cut and a plain
`search` do what they did. ac1 to ac5 pass. ac6 is the coach's, so the Goal stays `InProgress` and the task
closes as partial. There is no question for the PM.

**The affected set did not finish.** It was stopped at its 600-second limit on a busy Mac, so the pull request's
`ci` must be green before the merge. Its four failures are fixed; the details are under "Other checks".

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-unread-article-takes-no-place` | Done | Built in the PM's order: the fault, the walk, then the report. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: 12 of the first 20 unreadable, a find reads 20 in rank order; a short page that supports nothing takes no place, one that gives a card counts | PASS | `test_find_goes_past_unread_articles.py`, through the real command and container. On the code at `233eee3` it fails with `assert 8 == 20`: 40 results found, 20 tried, 8 read. Now 33 are tried: 20 read, 12 refused and 1 too short. `test_only_an_article_that_was_read_takes_a_place` has the short page with a card, the short page without, and one of exactly 2,500 characters. |
| ac2: stops at 40 tried, at 10 minutes on a test clock and at `--max-cost`, and says which | PASS | `test_a_walk_that_may_read_three_says_what_ended_it`, 7 cases on virtual time, and `test_an_article_waiting_its_turn_past_the_first_ones_does_not_start_after_ten_minutes`. They use a limit of 3 or 2 articles, so 6 or 4 tried; the find test's report gives `most_tried` 40 for 20. |
| ac3: two cuts at once, the same articles whatever order they end in | PASS | `test_with_two_cuts_at_once_the_same_articles_are_tried_whichever_ends_first`, both orders. It fails when running cuts are not counted as places. |
| ac4: report and table give the read, the not read and the limit; an older report opens; the stored search keeps 20 | PASS | The find test pins the line and the report's `articles`. `test_auto_cut_report_of_an_older_build_reads_as_one_with_no_warnings_and_no_article_counts`: a new report is the older one's, byte for byte, but for the added `articles`. `test_a_find_that_can_read_nothing_tries_all_40_once_and_its_search_keeps_20` reads the 20 back from SQLite. |
| ac5: `daily --auto-cut`, a web cut and a plain `search` as today | PASS | Web: `test_a_web_cut_never_goes_on_to_the_results_past_the_ones_its_search_keeps`. Daily: `test_a_digest_and_its_auto_cut_have_nothing_past_the_presets_max_results`, and `test_auto_cut_with_no_new_results_is_short_and_writes_no_bundle` now also checks the table and the report. Both: `test_a_walk_with_no_limits_tries_every_result_it_is_given_however_long_it_takes`. Search: `test_a_search_keeps_max_results_and_a_find_matches_the_next_ones_when_it_reaches_them`. Every other test of the three passes unchanged. |
| ac6: the coach runs the same sentence again; docs/data records the counts | NOT RUN | The coach's, after the build is installed. |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "batch or find or auto_cut"` | PASS | 358 passed in `debate_core` and 133 passed in `debate_cli`, 0 failed. Run as two commands at the same time, one per package, because the single command was stopped at the 115-second bound with no failure shown. |

Other checks:

| Check | Result |
|---|---|
| Affected set, once: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **NOT FINISHED**: stopped at 600 s (exit 124), near the end of the first pass and before the slow tests' pass was done. The Mac's load was between 33 and 141, with another worktree's tests running. 4 tests had failed, all in the pinned integration lists of `test_doctor.py` and `test_installation.py`; both files are fixed and pass by name (70 passed). `tests/integration/test_e2e_research.py`, slow tests included, was then run by name (3 passed). It was not run a second time; what it did not reach is left to `ci`. |
| `ruff format --check`, `ruff check` | clean |
| `pyright packages/debate_core packages/debate_cli` | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/validate_specs.py`, `scripts/check_command_blocks.py`, `scripts/export_schemas.py --check` | OK |
| Left to the pull request's `ci` | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`; no file in either was changed |

**Do the tests catch a break?** 14 rules were broken one at a time. 12 were caught at once. Two were not: a short
page whose cut failed for another reason, and `daily` given the limits. Two existing tests now cover them, and
both breaks are caught.

## Files changed

* `debate_core.application`: the walk's limits and what takes a place (`batch_cut_service.py`); the results past
  the cap (`federated_ranking.py`, `federated_search_types.py`, `federated_search.py`); matching one of them to
  its Article (`federated_search_articles.py`); the saved text's length (`article_fetch.py`).
* `debate_cli`: the wiring (`container.py`, `search_auto_cut.py`), the line and the counts
  (`batch_report_presenter.py`), the help and the exit codes' words.
* `test_doctor.py` and `test_installation.py`: the two pinned lists of the integrations the container imports now
  name `page_pdf`, so they count 58, not 57.
* Guides and the CLI's README: what counts as read, the limits and the new line.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 17 (5 test functions in new places, 12 cases of the walk) | 0 | about 2 |

## Deviations from the spec

None.

## Decisions and assumptions

* **How the extra results reach the walk.** The rank stage already scored every result and then dropped those
  past `max_results`. It now hands them on in a field of their own, `SearchOutcome.further_ranked`.
  `ranked_candidates` is unchanged, and it is all that storing, showing, `daily` and the web read, so none of
  them can get an extra result by accident. Raising `max_results` instead would have asked the sources for more
  and stored more.
* **An extra result gets its Article when the walk reaches it.** The search does this for its 20, and it matters
  twice: a refusal recorded earlier is found, so the site is not asked again, and the cite gets the provider's
  DOI and title. Doing it for all of them at search time would have stored Articles nobody opened.
* **Three new stop reasons**: `READ_LIMIT_REACHED`, `TRIED_LIMIT_REACHED` and `TIME_LIMIT_REACHED`. Today's four
  could only have said "every result was tried", which is not true when more were found. A limit is named only
  when it kept a result from being tried, so a search with 20 results or fewer says what it said before.
* **"The first 20" follows `--max-results`**, as the other two limits do.
* **An article that was read takes a place even if its cut failed for another reason**, such as a model that did
  not answer. The spec's exception is only for a short page that does not support the need.
* **The one constant.** `SHORT_TEXT_CHARACTERS` stays in `integrations/page_pdf.py`. The application layer may
  not import it, so the CLI's composition root hands it to the walk.
* **The new line takes the place of the table's caption** for `find` and `search --auto-cut`. It ends with the
  same "Stopped: ..." words. `daily` keeps its caption.
* **OpenAlex gives a find at most 20 works in all**, because its queries go out as one request. The results past
  the 20th come from the other sources, so a find where only OpenAlex answers has none.

The first form of the red test was wrong: its made-up search had only 20 results, for the reason above. It was
rewritten with 40 and run again on the old code, and that is the run quoted under ac1.

## Operator follow-ups

After the merge and the install, the coach runs the same sentence again (ac6). The counts are in the report file:
`articles`, `stop_reason`, `verified` and `command_cost_usd`. Only those counts go in docs/data, never the
sentence, a title or a link.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, partial. The code and the report were read against the spec, and ac1 to ac5 are met: only an article that was read takes a place, the three limits hold, two cuts at once try the same articles, and the stored search, `daily`, a plain `search` and the web's cut get what they got. Joined with dev at 4dae05f and with v1-e09-t52, the PM ran the fast tests of the core's application layer, the workers, the command line without its bucket tests, and the evals: 12,730 passed, and the two that failed fail in the PM's container without this change too. The affected set did not finish on the Mac, so the pull request's CI must cover the rest of the suite, the slow tests, `tests/smoke` and the bucket tests, and be green before the merge.

The PM planted 15 faults, and the tests chosen for them caught 14. The one they missed is a gap in the tests, not in the code: nothing there fails if `search --auto-cut` reads 20 articles whatever `--max-results` says. v1-e43-t02's first part adds that test, because it counts the same entries.

The choices under "Decisions and assumptions" are accepted: the extra results in a field of their own, the Article matched only when the walk reaches it, and the three new stop reasons. That OpenAlex gives at most 20 works to a find stays as it is.

It merges with `--partial`. ac6 is left: the coach runs the same sentence again after the build is installed, and only the counts are recorded.
