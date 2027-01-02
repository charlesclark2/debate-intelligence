# Session report: v1-e04-t12-an-unreachable-robots-file-is-not-a-refusal

| | |
|---|---|
| Task | `v1-e04-t12-an-unreachable-robots-file-is-not-a-refusal` — A site whose robots.txt cannot be reached says try again later, not that its rules forbid the page |
| Spec | [`plan_specs/v1/e04-article-retrieval/t12-an-unreachable-robots-file-is-not-a-refusal.yaml`](../../plan_specs/v1/e04-article-retrieval/t12-an-unreachable-robots-file-is-not-a-refusal.yaml) |
| Epic / release | `v1-e04-article-retrieval` / `v1.3` |
| Branch | `task/v1-e04-t12-an-unreachable-robots-file-is-not-a-refusal` |
| Session status | COMPLETE for the command line. The web cut's message is `v1-e04-t13`'s (PM, 2027-01-01) |

## Summary

`cut`, `fetch` and the lists of `find` and `search --auto-cut` now say which of the three robots.txt cases kept
a page from being fetched. Only the first says that the site's rules forbid it. What is fetched, the access
status, the exit codes, the stored records and a find's counted stages are unchanged.

**The web cut is not changed. The PM gave its message to `v1-e04-t13` on 2027-01-01, and closed this task for the command line.** The reason never reaches the
job's record, and every way to put it there is one the brief rules out: a new stored field or a new failure
code. Question 1 below asks for the PM's decision.

**A find never asks an unreachable site again.** This was already so, and the spec doesn't mention it. The
article is recorded as ROBOTS_DISALLOWED, and every later search skips it. "Try again later" alone would be
wrong there, so the list says how to ask again. Question 2 asks whether that should change.

## Where a person is told

| Place | Did the reason reach it before? | Now |
|---|---|---|
| `cut` | Only as a code in brackets at the end, after the sentence that the rules do not allow it. | Its own sentence for each case. |
| `fetch` | The same, after "robots.txt keeps the platform from this URL". | Its own sentence for each case. |
| `find`, `search --auto-cut`, `daily --auto-cut` | The code was in the report file's and the JSON's `details`. The list on screen had only ROBOTS_DISALLOWED. | `details` has the sentence, and the list has a line for each such result. |
| The same commands, for a page an earlier run recorded | No. The article's record keeps the status alone. | A sentence that is true of all three cases, and how to ask again. |
| The web cut's page, for the student and for the coach | No. `WatchedArticles` passes on the status and the error's kind (`robots_disallowed`), the runner ends the job `ARTICLE_NOT_READABLE`, and the record holds that code alone. Both pages print `failure_message` of it. | Unchanged. |

The columns that show an access status in `search` and `daily` have the status and no sentence. They are unchanged.

## Every new or changed sentence, for the coach

HOST is the site's name, which the same messages already showed.

| Case | Where | Sentence |
|---|---|---|
| Forbidden | `cut` | Unchanged: "the site's robots rules do not allow this URL to be fetched. robots.txt keeps the platform from this URL: robots.txt on HOST refuses this URL (disallowed)" |
| Forbidden | `fetch` | Unchanged: "robots.txt keeps the platform from this URL: robots.txt on HOST refuses this URL (disallowed)" |
| Denied | `cut`, `fetch`, the lists | "The site refused to show its robots rules, so the page was not fetched. robots.txt on HOST could not be read (robots_access_denied)" |
| Unreachable | `cut`, `fetch`, the lists | "The site could not be reached to read its robots rules, so nothing was fetched. Try again later. robots.txt on HOST could not be read (robots_unreachable)" |
| Unreachable | `cut`'s hint | "No card was cut and nothing was written to FILE. The same command asks the site again." It was: "... Paywalls and robots rules are never worked around; cut from a source the platform may read." |
| Unreachable | The lists, after the sentence above | "Searches skip this page from now on. To ask the site again, give the page's link to `debate-research cut`" |
| Not known which | The lists, for a page recorded earlier | "The site's robots rules forbid this page, or they could not be read, so it was not fetched", then the "Searches skip this page" sentence. Both follow today's "an earlier retrieval recorded this source as ROBOTS_DISALLOWED, so it was not fetched again". |
| All | The lists on screen | A new line for each such result: "Result 3: " and the sentences above. |

`cut` and `fetch` still start each message with the status, `ROBOTS_DISALLOWED:`, because the status may not change.

## When a new try reads robots.txt again

No message names a time, because there is none to name.

* **On the Mac:** the fetcher remembers a failed read only while it runs, and every command makes its own. A new
  `cut` or `fetch` asks at once.
* **The cut worker:** each job builds its own fetcher and its own empty database (`open_pipeline` in
  `debate_workers/container.py`), also when Lambda reuses the process. A new cut asks at once, and no page is
  skipped because of an earlier job.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-unreachable-robots-file-is-not-a-ref` | Done for the command line | Its command passes. The web's message is `v1-e04-t13`'s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, as the PM narrowed it on 2027-01-01 | PASS | Met for `cut`, `fetch` and the lists: 5 of the 6 rows failed first (`test_cut_command.py`, `test_find_command.py`), and all pass now. The sixth is `cut` for a forbidden page, whose sentence is unchanged. The web cut's message is now `v1-e04-t13`'s. |
| ac2 | PASS | The same rows check, for each case, that only robots.txt was requested, that the status is ROBOTS_DISALLOWED and that `cut` and `fetch` exit 3. The recorded reason is not changed, and `test_http_fetcher.py`'s existing tests of it pass. |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k robots` | PASS | Run as two halves, because the whole command passed its 110-second limit on a busy machine: `packages/debate_core/tests` → 104 passed; `packages/debate_cli/tests` → 12 passed. |

**Checks:** ruff check and format are clean, pyright has 0 errors, lint-imports keeps 24 contracts, and
`validate_specs.py`, `check_links.py`, `check_thin_handlers.py` and `check_command_blocks.py` pass.

**The affected set:** `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → 285 files, 8961 passed in 559.59 s. The 600-second limit then stopped the slow tests as they ended, with 12 of 12 done and no summary. The same four files' slow tests, run again alone: 12 passed, 1 skipped (LibreOffice is not installed here). Left to the pull request's CI: 64 files, 607 tests, in `tests/smoke/` and `packages/debate_cli/tests/bucket_mode/`.

**Planted breaks:** eight, all caught, in copies outside the worktree. Seven fail at an assertion. The eighth,
a recorded page with no sentence, fails as an `IndexError` on the line that reads the sentence. They are:
the fetcher's words, the classifier's words, the reason lost on the way to `cut`, each of the two sentences in the
lists, the line under the table, an unknown reason read as a refusal, and a page fetched while robots.txt is down.

## Files changed

* `debate_core/retrieval/robots_words.py` (new): the sentences, in one place.
* `debate_core`: `http_fetcher.py` and `access.py` say them. `article_service.py` and `article_fetch.py` carry the
  reason to `cut` in a field that is never in the JSON. `batch_cut_service.py` adds them to `details`.
* `debate_cli/presenters`: `cut`'s message and hint, and the line under the lists.
* `packages/debate_cli/README.md`: the three cases, and that later searches skip the page.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 8: three rows for `cut` and `fetch`, three for `find` then `search --auto-cut`, two for a reason that is missing or not known | 0 | About 3 |

## Deviations from the spec

* **The web cut's message is unchanged** (question 1).
* **No message says from when a new try reads the file.** The spec asks for it while a failed read is remembered.
  No new command and no new job ever meets a remembered read.

## Decisions and assumptions

* `fetch` keeps its own words for a forbidden page, and doesn't take `cut`'s.
* The report file's `details` changes in its words only. `reasons`, which programs read, does not.

## Questions for the PM

**1. May the web cut's record hold the reason?** I recommend yes, as a follow-up or an addition to this task:

* one optional attribute on the job's record, written only for a cut from a link that ended
  `ARTICLE_NOT_READABLE` because of robots.txt. A cut from a sentence tries several articles, so no one reason is
  the job's;
* the failure code stays. An older site reads the attributes it knows by name, so it would show today's sentence,
  and so would a new site for an older record;
* a new failure code would be worse: an older site shows "Something went wrong on our side" for one it doesn't know.

Draft sentences: "We could not reach this site to check its rules for tools like ours, so the article was not
read. Try again later, or try another article." and "This site would not show us its rules for tools like ours,
so the article was not read. Try another."

If the answer is no, `ac1` should stop naming the web cut. Today's web sentence doesn't say that the rules forbid
the page: "It may be behind a paywall, or its site may refuse us."

**2. Should a find ask an unreachable site again?** I recommend yes, as its own task: a later search should not skip
a page whose robots.txt was only unreachable, as it doesn't skip one that ended in ERROR. It changes what is
fetched, needs the reason on the article's record, and moves some articles out of the `known_closed` stage that
`v1-e43-t02` counts. So it is not in this task.

## Operator follow-ups

None.

## Follow-up work

The two questions above.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete for the command line. `cut`, `fetch` and the lists of `find`, `search --auto-cut` and `daily --auto-cut` now say which of the three cases it was, and only the first blames the site's rules. Read at cf0dc50 and joined with today's dev.

- **What doesn't change:** the page is still not fetched in any of the three, and the access status, the exit code, the JSON's fields and the stored records are as they were.
- **Run by the PM:** the retrieval, worker, `cut`, `find`, `fetch`, docs and spec tests (2,100 passed). Eight planted faults: five were caught, among them a page fetched while its robots.txt was down. Two, in `cut`'s hint, got past the tests, so a commit by the PM adds that check, which catches both. The last only gave other unread pages a line in the list too, which does no harm.
- **Question 1, the web cut: yes, but in `v1-e04-t13`.** That task already gives each reason on the site its own sentence, so the coach approves one set of words and the page changes once. The record may hold one optional field with the reason's code, for a cut from a link only. The failure code stays. A commit by the PM narrows ac1 to the command line, says so in the spec and sets the Goal to Succeeded. Until then the site's sentence says that the page may be behind a paywall or its site may refuse us, which claims nothing about the rules.
- **Question 2, later searches: yes, as a task of its own.** A page whose robots.txt was only unreachable should be asked for again, as a page that ended in ERROR is. It comes after the paid run of `v1-e43-t02`, whose figures it moves.
- **The words:** the coach approves the new sentences before the merge.
