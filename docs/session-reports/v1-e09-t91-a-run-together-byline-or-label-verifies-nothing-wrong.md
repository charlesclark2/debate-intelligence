# Session report: v1-e09-t91-a-run-together-byline-or-label-verifies-nothing-wrong

| | |
|---|---|
| Task | `v1-e09-t91-a-run-together-byline-or-label-verifies-nothing-wrong` — A byline run together with the next words, or a label that looks like a name, never leaves a wrong value verified |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t91-a-run-together-byline-or-label-verifies-nothing-wrong.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t91-a-run-together-byline-or-label-verifies-nothing-wrong.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t91-a-run-together-byline-or-label-verifies-nothing-wrong` |
| Session status | COMPLETE |

## Summary

Both shapes were reproduced on made-up pages first, and each is closed. A byline that runs into known words is read as the line with the space. One that runs
into something unknown credits nobody and lets no different name verify. A line before a day is a name only when the page shows that it is its writer's.
No stored cite changes: 0 of 253 dev sources, 0 of the 43 cards, and no request to `cite.choose`. `pf-024`'s answer key names both authors, and its author scores 1.
The golden cards stand at 0.880, up from 0.877 by the key alone.

**For the PM to look at first:** three shapes outside this task's rulings that still leave a wrong value verified, under Follow-up work.

## How each rule decides

**1. The run-together byline** (`retrieval/joined_by.py`, beside the rule for "By"). A name ends inside a word only when what stands before the place reads as a person's
full name and what follows is one of: a whole day, a weekday, a label of a day, a role, a reading time, or the site's own name.

| Line | Read as |
|---|---|
| "By Mara QuellMay 3, 2026", "ByMara QuellMay 3, 2026", "By Mara Quell4 May 2026", "By Mara Quell2026-05-04" | Mara Quell, and the day |
| "By Mara QuellUpdated May 9, 2026" | Mara Quell, and no day of publication |
| "By Mara Quell and Tobin AsherPosted on May 4, 2026" | Both, and the day |
| "BY MARA QUELLMAY 3, 2026" | Mara Quell, and the day: a whole day, a weekday, "PUBLISHED" and "UPDATED" end no surname |
| "BY MARA QUELLSTAFF WRITER", "BYMARA QUELLMAY 3, 2026" | Unclear |
| "By Mara QuellHarbor", "By Mara Quell5/3/2026" | Unclear |
| "By Mara McQuell", "DeQuell", "LaPike", "McDean" | Whole |

**Which rule tells "McQuell" from "QuellHarbor":** the list of names' own beginnings (`_BEGINNINGS`: Mc, Mac, De, La, Van, O' and so on), not the capital. After one of them no name
ends, so "McQuell" is one name. "Quell" is no beginning, so in "QuellHarbor" a name may end there, and "Harbor" is unknown: the line is unclear. When a surname is itself
a beginning ("Dana De") and a day, its label or a role follows, the line is unclear too, because no surname ends in "Published".

**An unclear line** uses v1-e09-t87's reading: it credits nobody, no day on it is read, and the metadata's name stays verified only if the line may give it. The same holds for an element
marked as the author's.

**2. The line before a day** (`retrieval/day_label.py`). It is a name only when the metadata or a byline names the same person, when it links to that person's page in a folder of writers, when its element is
marked as an author's, or when a role stands right under it. An institution under it is no role. No list of labels grew.

**The 2 pages of v1-e09-t87's table.** Both show whose the name is, so part 2 was not stopped. On `01MAGYDG4Q5QRH9F89MK21R8J1` the name right before the day is the author its metadata names. On
`01MAGZE3N73CANB9FWBJ04GX28` a byline names the writers, and the day's own line says "Published". Both dates stay verified.

**What can still go wrong**

* "Town Hall" over a role ("City Manager") still verifies the day: a role under a line is the ruling's weakest sign. A word the page also writes in small letters stops it.
* "Town Hall" that links to `/events/town-hall` still verifies the day, by v1-e09-t87's rule that a section may be a folder of the line's own link.
* A name in capitals that runs into an unknown word ("BY MARA QUELLHARBOR"), or that goes on in small letters ("Mara Quellstaff"), is read as a longer name and verified. Nothing on the line shows the place.
* A right name with a capital inside it whose beginning is on no list ("Mary LouAnn Quell", "Mara WhiteHead") is credited only when the metadata names it.
* A name, then the day, then the role holds the day back, because the role is not right under the name.

The last two are what the conditions cost. No stored page has either, so I list them and did not loosen the rules.

## How many pages have either shape

Of 251 HTML pages, dev sources and cards together:

| Shape | Dev sources | Cards |
|---|---|---|
| A "By" line in the article's own column whose name runs into the next words | 0 | 0 |
| An element marked as the author's whose text runs on | `01M9YJN16YZRAGCK9QR8D1REXS`, `01MAGZ5G9TF3JHS80R6GEKWH84`, `01MA377M7QTJMQ5FMMVEF5YD1T`, `01MAGZ374TDB83AGP2Q0WMM2V5` | 0 |
| Such a line with neither a "By" nor a mark | `01MAGZ7WGC5H5G4W1402BC357V`, `01MATEP07EASWWC7CS0Q364GXS` | 0 |
| A line before the day that looked like a name and that nothing else explains | `01M7V467TNE55X2336N67A104A`, `01M7VXK24EC42NRD0GR4TQSPN1`, `01MA7GAFY5W3JGY5SGSBD7TMC0`, `01MADXQ4TE9G8QCRYRCCTQXP31`, `01MASYJ7GKQ2X1RCERZCQXSR01`, `01MASYK054QFP2VFZXCS1Z6JW7`, `01MATAETNTDCTDVG186K8F8EE1` | `pf-010`, `policy-002` |

The first four have their authors from a tag. Seven of the nine dates come from typed data. The other two (`01MA7GAFY5W3JGY5SGSBD7TMC0`, `01MADXQ4TE9G8QCRYRCCTQXP31`) stand under a picture's credit, which still counts as one.

## Every value that changed

None, so there was none to look at by hand. The comparison covers value, source, verified mark and raw text of every field, on 253 dev sources and 43 cards, with no model and with the recorded answers. The one change
in a score is `pf-024`'s author, 0.667 to 1, from its answer key.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-run-together-line-verifies-nothing-wrong` | Done | Step 0 is its own commit, `7d0d014`; the rules are `b8a9cba` to `5eb2d95` |

## Acceptance criteria

`$T` is `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest`. The two test files are `test_authors_a_page_prints.py` and `test_dates_a_page_prints.py` in `packages/debate_core/tests/application`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | Both files, before any change in the code → 101 failed, 347 passed, each at an assertion. Now → 462 passed |
| ac2 | PASS | The same runs. Four cases with a surname that is itself a beginning came later, and failed first against the code of `ba94184`. Its limit is a name in capitals before an unknown word, above |
| ac3 | PASS | The same runs: "Updated" run into a name is not read, and "Published" is |
| ac4 | PASS | The same runs: "Town Hall", "Oral Argument" and "Permit Lapses" are held, and a name in each of the ruling's ways verifies |
| ac5 | PASS | All 253 sources and 43 cards cited before and after, and compared → 0 changed, and the requests (34 and 15 with repairs) are the same |
| ac6 | PASS | `docs/data/cite-accuracy.md` has a section in counts and ids. Each limit written in the modules was run on a made-up page and does what the text says |
| ac7 | PASS | `7d0d014`, with no change in the code: `scripts/run_cite_eval.py --arm cite.choose-1.1.0-a-key-with-both-authors --split all --choose 1.1.0` → `pf-024`'s author 0.667 to 1, no other card differs |
| Plan node: `pytest packages/debate_core/tests packages/debate_cli/tests -k "cite or citation or author or date"` | PASS, but for `bucket_mode` | Run in three parts, at `a9c243d` → 1,827 passed; 1,311 passed and 2 expected failures that were there before; 101 passed. `packages/debate_cli/tests/bucket_mode` is left to CI |

Other checks:

| Check | Result |
|---|---|
| Final replay of the golden cards, compared field by field with step 0's report | Only the commit differs; 0.880, integrity 0 |
| Final replay of the second set | 0.931, integrity 0 |
| `$T tests/evals/cites` | 119 passed |
| `scripts/affected_tests.py --run --slow`, once, at `5eb2d95` | 315 of 982 test files: the main part finished, 12,178 passed and 2 expected failures. **The slow part was stopped by the 600-second limit** with 75 of its 87 tests passed and none failed; the machine was busy with other work |
| ruff check and format, pyright on the whole project, lint-imports | Clean; 0 errors; 24 contracts kept |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `check_thin_handlers.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | All OK |
| 24 planted breaks, one at a time, against the two files | 19 caught at first. Five more cases were written for the other 5, and all 24 are now caught at an assertion |

Left to the pull request's CI: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, and the 12 slow tests of the affected set that the stopped run did not finish. As agreement 10 says, it was not run again. No file in either was changed.

## Files changed

* `tests/evals/cites`, `tests/evals/baselines/cites`: `pf-024`'s key, the new report, and the last report's name in `record_changed_cites.py`.
* `debate_core/retrieval/joined_by.py`, `own_column.py`, `author_line.py`, `author_place.py`, `citation_harvest.py`, `printed_date.py`, and `application/credited_authors.py`: the run-together byline.
* `debate_core/retrieval/day_label.py`: the label that looks like a name.
* `debate_core/retrieval/writers_page.py` (new), `linked_names.py`, `author_notes.py`, `application/author_sources.py`: the test for a writer's own page moved to a module of its own, since `day_label.py` now asks it too and importing it from `linked_names.py` made a cycle.
* `docs/data/cite-accuracy.md`, the task spec, this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 135, as rows of the two existing tables and 8 new functions | 1 | About 1 (all 462 run in 3.2 s in one process) |

More than 25, because the brief names many shapes and each is one row. A row takes a few milliseconds. The removed row said that "Mara Quell" alone before a day verifies it; ruling 2 turns that around, and it now stands among the held ones.

## Deviations from the spec

* **The red tests have no commit of their own.** They were run red before any change in the code, but a lint error stopped that commit, and they went in with the code in `b8a9cba`.
* **Part 3 of the spec.** The branch began before the PM's amendment reached dev, so the session first wrote its own, as the brief asks. This branch now holds dev's text word for word, with ac7.

## Decisions and assumptions

* **The space comes with a bar: "By Mara Quell | Staff Writer".** The rules that read lines do not read "By Mara Quell Staff Writer", so a space alone would have fixed nothing. The cite still quotes the line as the page prints it.
* **An element marked as the author's follows the same rule** as a line. "Mara QuellStaff Writer" in one was verified whole before.

## Operator follow-ups

None.

## Follow-up work

Three shapes still leave a different metadata name verified, as they did before this task. The rulings cover only a missing space, so I left them for the PM:

* **The same bylines with a printed space:** "By Mara Quell Staff Writer", "... 5 min read", "... Published May 3, 2026", "... Updated May 9, 2026", "... Monday", and the site's name. These may well be more common than the run-together ones.
* "May 3, 2026 | By Mara Quell".
* "By Mara Quell (Staff Writer)".

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete.

* **What I checked:** I read the changed rules against the rulings, and ran the tests of `debate_core`, the command line, the evals, the specs and the docs on this branch joined with today's dev: 24,908 passed and 4 failed. Three of the four fail in my container on dev too. The fourth, a control-C test of `v1-e32-t72`'s copy command, failed once under load and then passed three times alone; this task doesn't touch it. I also ran 45 bylines on made-up pages, on dev and on this branch. The authors of 11 changed, and none of those is now verified and wrong.
* **Planted faults:** nine, and the tests caught eight. The ninth, an unclear mark that counts wherever it stands on the page, only takes a mark off a right author. The follow-up adds its test.
* **The red tests with no commit of their own:** accepted, because the report says so. The same shapes go wrong on dev in my own run.
* **What the rules cost:** accepted. "Mary LouAnn Quell" and a role under the day are left unconfirmed, which is the safe side.

**The three bylines it leaves open**

1. **They are not new.** All three act on dev as they do here.
2. **A different name stays confirmed only when two things meet:** the page's data names somebody else, and the byline has one of these shapes. In `v1-e09-t72`'s and `v1-e09-t87`'s reports the data named another person on two stored dev pages and on `pf-024`, of about 250 pages, and all three are shown unconfirmed today. Nobody has counted the pages with these shapes, so I can only estimate: fewer than one page in a few hundred.
3. **A second fault in the same shape, found in this review:** when an element is marked as the author's and the data names nobody, "By Mara Quell Staff Writer" is confirmed as "Mara Quell Staff Writer". "Contributor", a weekday and the site's name act the same. The person is right, but the name has other words on it. Dev does this too.
4. **Ruling:** a follow-up task closes these, first in line for a free slot. It counts the stored pages with each shape first. The first debaters and the dev deploy don't wait for it.

**Before the merge:** CI must be green. It runs the 12 slow tests that the time limit cut off, and `tests/smoke`.
