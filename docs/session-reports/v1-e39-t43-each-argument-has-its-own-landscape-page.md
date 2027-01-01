# Session report: v1-e39-t43-each-argument-has-its-own-landscape-page

| | |
|---|---|
| Task | `v1-e39-t43-each-argument-has-its-own-landscape-page` — A landscape report opens as a short list, and each argument has its own page |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t43-each-argument-has-its-own-landscape-page.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t43-each-argument-has-its-own-landscape-page.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t43-each-argument-has-its-own-landscape-page` |
| Session status | PARTIAL: built and checked; ac4 waits for the coach to see the pictures |

## Summary

Each part of a landscape report now opens as a short list, with one row per argument and most teams first.
Each argument has a page of its own at `/landscape/<caselist>/report/<part>/<position id>`, and the same under
`/topics/<topic id>/` for an ended topic. `report.md`, its renderer, its contents list and its goldens are
unchanged: the site reads the report as it is written. Every block of the old part pages is accounted for in the
map below, and a test compares the old page's blocks with the new pages'. On hspolicy26's newest report, the
Affirmative page on a phone goes from 38,034 pixels tall to 6,490.

**Look at first:** the pictures, in `~/.debate-intelligence/t43-landscape-pages/index.html` (24 pictures, 12 pages
at two widths, every argument made up). ac4 is open until the coach has seen them, so the Goal stays
`InProgress`. Two questions are under [Follow-up work](#follow-up-work).

## The map: where each block of a part page goes

"Counted" is the closed "How this was counted" at the foot of the list, unless it says the argument's page.

| Block on today's part pages | In which reports | Where it goes |
|---|---|---|
| `## Affirmative positions`, `## Negative positions` headings | all | The list. The page's title already says it, so it is the section's label for a screen reader, with its anchor |
| `## Positions either side reads` heading | where either side reads one | The list, as a heading over its kinds |
| `### <Kind>` heading: Affs, Advantages, Disadvantages, Counterplans, Kritiks, Topicality, Theory and any other kind | all | The list: one heading for each kind |
| A kind's table: the position's name, teams and share | all | The list: the argument's row, its words and its bar |
| The same row whole: rounds, aff and neg rounds, share, first seen, new | all | The argument's page, under its own "How this was counted" |
| `#### <Kind>: impact cards`: heading, documents with no label, the bullets of counts | since `v1-e32-t20` | Counted |
| `**Name** (id)` marker line | since `v1-e32-t20` | The argument's page: its title |
| "no labelled impact card" on that line | where it has none | The argument's page, under "Most-read impacts": "No labelled impact card." |
| `What it argues: ...` | since `v1-e32-t69` | The argument's page, first; and its sentence on the list |
| The ranked impact table | since `v1-e32-t20` | The argument's page, "Most-read impacts", in rank order |
| The Framework row of that table | since `v1-e32-t75` | The argument's page, "Framework cards", without the rank column, and without the scenario column when it is empty |
| `What each impact runs through:` and its bullets | where there are any | The argument's page, under the impact table |
| `Link chain:` and its table, with the empty role rows that reports before `v1-e32-t75` print | since `v1-e32-t20` | The argument's page, "Link chain" |
| `No labelled card: uniqueness, link.` | since `v1-e32-t75` | The argument's page, one line under the chain |
| `## Advantages by affirmative`: heading, how it is counted, rounds with no advantage read, rounds with no assigned aff | where affs are assigned | Counted |
| Each aff or mechanism under it: assigned rounds, table, "And 2 more advantages" | the same | That aff's page, "Advantages by affirmative". A mechanism's page says "A mechanism of <aff>." |
| `## Kritikal affirmatives`, whole | Policy reports | The page of the argument it names. Its old anchor is on that argument's row. With no such row: counted |
| `## Counterplan texts, alternatives and roles of the ballot`: heading, introduction, and each kind's counts | where there are any | Counted |
| Each CP's texts, each K's alternatives and roles of the ballot, "And 1 more text" | the same | That argument's page, under "Counterplan texts", "Kritik alternatives" or "Roles of the ballot" |
| `## Counterplan planks`: heading, introduction and counts | the same | Counted |
| Each CP's planks, and how many more per advantage | the same | That argument's page, "Counterplan planks" |
| `## Overviews`: heading, introduction and counts | the same | Counted |
| Each row of the overviews' table | the same | That argument's page, "Overviews" |
| `## New this week`, `## Rising`, `## Falling` | with trends | The list, as written (the spec's own words) |
| `## Unclassified`, with its table | all | Counted |
| A section or a block this does not know | none found | A section stays on the list as written. A block under an argument's name goes to that argument's page |

No block lacked a home, so I did not stop.

**An argument in several sections** has one page, under the part that holds its row, with a heading for each
section that says something of it. An argument that has quoted texts but no row (the synthetic caselist has one,
no stored report on this Mac does) is listed under the heading it stands under, with no number of teams.

## How the arguments are found, and why this way

I read `report.md` as it is written. An argument is found by the position id in its table row, its marker line
or its heading. The renderer writes each in one shape, and teams' words stand only in table cells and list
items, where no marker is looked for. So nothing in the renderer, the contents list or `report.md`'s goldens
changes, and every stored report gets the new pages on the next deploy, with nothing published again.

A report is left as it was, whole, when any of this is unsure: no row names an argument; a row has no readable id
or number of teams; one id is in two rows; a bold line in an argument's place is not a marker; or an aff has no
table. Nothing is guessed and nothing is dropped.

**What an older report shows**

| Shape | Checked with | What it shows |
|---|---|---|
| Today's, every section | `every_section.md`, made up | A list for each part, and a page for each argument |
| `v1-e32-t29` until `v1-e32-t75` | the synthetic report of 2026-10-28 | The same. A role with no card is a row of the chain, as it was printed. No "What it argues" and no framework cards |
| `v1-e32-t20`, the oldest still stored | the synthetic report of 2026-10-25 | The same as the line above, with that report's own wording of what an impact runs through |
| A table with no number of teams, or an id twice | made-up reports | Its part pages as before, byte for byte |

I also ran the same comparison, counts only, on the eight real reports this Mac holds (six hspolicy26, 2026-10-20
to 2026-12-29; two hsld26, 2026-12-01 and 2026-12-22). All eight are cut into lists. Of 92 to 1,281 blocks in
each, 0 were missing and 0 were shown more or less often than before.

## Weight and height, before and after

Measured in Chromium through the pilot, on the newest report of each event this Mac holds. A weight is the page
with its script and stylesheet; the budget is 153,600 bytes. Heights are in CSS pixels, at a phone's 390x844 and a
Chromebook's 1366x768. A page shorter than the screen counts as the screen. Nothing was restored.

| Page | Bytes before | Bytes after | Phone before | Phone after | Chromebook before | Chromebook after |
|---|---|---|---|---|---|---|
| hspolicy26 2026-12-29, Affirmative | 78,258 | 45,085 | 38,034 | 6,490 | 22,857 | 3,658 |
| hspolicy26, Negative | 102,304 | 51,227 | 59,185 | 8,063 | 31,603 | 4,785 |
| hspolicy26, Neither side | 39,290 | 33,174 | 8,347 | 2,260 | 4,950 | 1,167 |
| hsld26 2026-12-22, Affirmative | 41,127 | 33,898 | 9,981 | 2,143 | 6,750 | 1,434 |
| hsld26, Negative | 41,858 | 36,811 | 9,696 | 2,431 | 6,670 | 1,694 |
| hsld26, Neither side | 34,860 | 35,402 | 5,189 | 3,645 | 3,057 | 2,060 |

| The new argument pages | Pages | Largest | Median | Tallest, phone | Median, phone | Tallest, Chromebook |
|---|---|---|---|---|---|---|
| hspolicy26, Affirmative | 44 | 29,489 | 28,018 | 2,700 | 1,036 | 1,215 |
| hspolicy26, Negative | 58 | 32,670 | 28,270 | 5,598 | 1,245 | 2,577 |
| hspolicy26, Neither side | 1 | 27,132 | 27,132 | 844 | 844 | 768 |
| hsld26, Affirmative | 19 | 28,873 | 27,468 | 1,974 | 844 | 1,028 |
| hsld26, Negative | 20 | 27,936 | 27,404 | 1,203 | 844 | 768 |
| hsld26, Neither side | 4 | 27,153 | 27,142 | 844 | 844 | 768 |

hsld26's Neither side grew by 542 bytes and is still shorter. An hsld26 report of 2026-12-29 was on this Mac when I
started and was gone when I measured. I did not touch it; an upload to prod deletes its local copy. So its pages
are not in the tables. The weekly run's `PAGES:` line weighs the lists and the argument pages from now on.

The stylesheet grew by 918 bytes, to 17,222 as written. Every measured page kind's frame is still inside the
28,672-byte allowance, by test.

## Words on the pages, for the coach

No word that was on a page has been reworded, except that a colon or a bracketed id is dropped where a line
became a heading or a title. New words, or old words in a new place:

| Words | Where |
|---|---|
| `5 of 6 teams` | A list's row |
| `Read by 5 of 6 teams.` | An argument's page |
| `3 teams, share of teams 33.3%`, and `Read by 3 teams, share of teams 33.3%.` | The same two places, when a team read the argument on the other side too. The report's count is then not its share, and "3 of 6" would be untrue |
| `How this was counted` | The foot of a list and of an argument's page |
| `Link chain`, `Most-read impacts`, `Framework cards` | Headings on an argument's page |
| `No labelled impact card.` | Under "Most-read impacts"; it was part of the name's line |
| `A mechanism of <aff>.` | A mechanism's page; it was part of its heading |
| `Teams that read it` | The link from an argument's page to the school view |
| `In the report` | The link from a position's page in the school view |

The list of a part's sections, "In this part", is no longer on a list. It stays on a report that is not cut.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `each-argument-has-its-own-landscape-pag` | Done | Its command passes; see ac-node below |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each part is a list, and each row opens a page with everything the old page held for it | PASS | `pytest packages/debate_core/tests/arguments/landscape/test_report_argument_pages.py` → 16 passed. Red before the code: 16 failed (13 on the missing `arguments`, 3 on the old page's text) |
| ac2: refused sessions, the audit record, a 404 | PASS | `test_auth_authorization_matrix.py`, `test_exposure.py`, `test_landscape_bundles.py`, `test_landscape_pages.py`, `test_landscape_pages_earlier_topics.py` → passed, with both new routes in each |
| ac3: no report page holds a school or a team code; the school view is unchanged | PASS | `test_no_page_of_the_report_names_a_school_or_a_team_code_of_its_view` → passed. In the goldens, each position page differs by the one link and no other school view page differs |
| ac4: weight and height, and the coach's approval of the pictures | NOT RUN | The measurements are above. The coach has not seen the pictures yet, and no session can close that |
| Node: `uv run pytest packages/debate_api/tests -k landscape` | PASS | 510 passed (13.7 s) |

**The other checks**

| Check | Result |
|---|---|
| The affected set, `affected_tests.py --run --slow` under the 600-second stop | **Stopped at its limit, about 82% through, with one failure.** The selection was 342 files, and the Mac's load was near 48. Not run again |
| That failure: `test_doctor.py::test_doctor_fails_exactly_when_the_database_differs_or_an_integration_does_not_import` | Passed alone, and passed with its whole file (40 passed). It is a Hypothesis test of a function this branch does not touch, with Hypothesis's default 200 ms deadline. I think the load made it miss the deadline, but the stopped run kept no failure text, so that is not proven. **Look for this test in the pull request's CI** |
| Every changed test file, by name, on the final code | 1,393 (`debate_api`), 230 (core, CLI with the changed `bucket_mode` file, and docs), 23 (Chromium, `-m slow`) and 12 (`tests/smoke/test_landscape_smoke.py`), all passed |
| `ruff check`, `ruff format --check`, whole-project `pyright` | Clean; 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept, 0 broken; 119 handlers within 25 statements |
| `validate_specs.py`, links, command blocks, docs index | OK |

**Left to the pull request's CI, which must be green before the merge:** the part of the affected set after the stop,
`tests/smoke` and `bucket_mode` except the two files above.

**Planted breaks.** 14, run in a scratch copy, each caught by its own assertion. Two survived at first: a table that was
skipped and lost, and a block printed on both a list and an argument's page. The comparison now counts how often
each block is shown, and the unsafe-table case has a second, readable table beside it. For ac3, a school's name and
a team code planted in the argument page's template were each caught too.

## Files changed

* `packages/debate_core/src/debate_core/arguments/landscape/`: `report_arguments.py` (new) finds each argument's
  blocks and renders nothing; `page_sections.py` (new) holds the token helpers that were in `pages.py`; `pages.py`
  renders the lists and the argument pages.
* `packages/debate_core/src/debate_core/domain/landscape_pages.py`, `docs/data/tub-audit-record.schema.json`: the
  page kind `report-argument`. `SchoolViewPageSizes` is now `LandscapePageSizes`.
* `packages/debate_core/src/debate_core/application/`: the page-size check weighs the lists and the argument pages
  in the weekly run and in the copy to prod.
* `packages/debate_api/`: two routes, one handler, one template, the list's styles. The position page gains one link.
* `packages/debate_cli/`: the `PAGES:` line says "landscape pages"; the copy's output can name an argument's id.
* `docs/`: the evidence-search runbook, the weekly report's runbook and the taxonomy guide.
* Tests and goldens. The goldens of the small bundle were written by hand first and passed unedited; those of the
  larger bundle were then written by the test and read.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 10 functions, 65 cases: 16 cases in the new core file, 46 in `debate_api` (28 of them the access matrix's rows for the two routes), 3 in Chromium. 3 more functions were renamed and now cover the new pages | 1 function, 6 cases: `test_a_part_lists_its_own_sections_and_no_other_parts` | About 8: 0.3 in core, about 2 in `debate_api` (from the average of its files), 5.6 in Chromium (marked slow) |

## Deviations from the spec

* **Three places outside `constraints.packages`.** `docs/data/tub-audit-record.schema.json` lists the page kinds, and a test
  holds it to the code. `packages/debate_cli` names the measured pages, and "school-view pages" had become untrue.
  `tests/smoke` and `tests/docs` state the number and the name of those pages.

## Decisions and assumptions

* **One address for each argument**, under the part that holds its row. The same id under another part is a 404.
* **"X of Y teams" only when it is the report's own share.** Y is the front page's count of teams on that side.
  It is true of every row of the eight real reports. Otherwise the row gives the report's two numbers.
* **The bar is an inline SVG with no style of its own**, hidden from a screen reader, beside the words that say
  the same. It needs no script and no change to the security headers.
* **An old link to a counted section opens it.** That is the browser's own behavior, checked in Chromium. A browser
  without it lands on the right list, with the section closed.
* **On a phone, a wide table inside "How this was counted"** is reached and scrolled by keyboard in Chromium.
  I did not check Safari or Firefox.
* **Nothing blocks `v1-e32-t76`.** A mark in a cell, or a new line under an argument's name, goes to that argument's page as it
  is written.

## Operator follow-ups

**One merge conflict with `dev`** (at `fb36187`), two import lines in
`packages/debate_cli/tests/bucket_mode/test_landscape_copy_command.py`. Keep both sides, with this branch's name:

```python
from debate_core.domain.landscape_pages import LandscapePageSizes
from debate_core.integrations import cancelled_downloads
```

I tried this on a scratch copy of the merged tree: that file, the landscape command's tests and the two landscape page
files pass (354). I did not rebase the branch, so `scripts/task sync` will stop at this conflict.

The pages change with the next deploy of the pilot. No report needs publishing again.

## Follow-up work

Questions for the PM:

1. **Will the coach approve the pictures and the words above?** This closes ac4. I recommend showing the coach
   `index.html` and the table of words together. The two links' words are the only ones with no source in the
   report or in the approved layout.
2. **Should every argument have its "What it argues" line?** `report.md` prints it only for an argument with an
   impact block, an aff's advantages, or quoted texts. A topicality or theory argument has a description in the
   taxonomy but no line, so its row and page say nothing of what it argues: 27 of 103 arguments in hspolicy26's
   newest report. I recommend a small E32 task in which the renderer prints the line for every position. These pages would need
   a small change to read it, and the name check would read the new lines too.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, partial. Merge it only once the coach has approved the pictures and the new words (ac4). No fault found.

**What I checked**

- I read the split, both pages, the routes and the templates. Every block goes to one argument, to the list or to "How this was counted". A report that can't be read safely is shown as it was. Names and sentences are escaped in the code this task adds.
- Joined with dev at ba46694c: 4,501 tests passed, with the landscape and Chromium files among them (23 of those, run apart). One smoke test failed on my machine only, because it runs an installed build there and mine is an older one: 11 pages instead of 18. It has to pass in the pull request's CI.
- `test_doctor.py` passed whole, so the one failure of the session's affected run looks like load, as the report says. Look for it in CI all the same.
- I planted 13 faults and the tests caught 11. Two survived: dropping a block of a kind's section that is no table, and dropping a row of Overviews that names no listed argument. The code keeps both today, and no stored report has either. The follow-up task below adds a test for each. The merge doesn't wait for it.

**Your questions**

1. **The pictures and the words.** They are with the coach. Both link labels are right as they are.
2. **"What it argues" for every argument: yes.** A small E32 task, after v1-e32-t76's build because both change the renderer. `report.md` prints the line for every position that has a description in the taxonomy, these pages read it, and the name check reads the new lines too. An older report keeps its gaps.

**The conflict with dev.** Your fix is right. Don't run `scripts/task sync`: the block that opens the pull request merges dev in and settles those two lines.

**What changes at the merge:** nothing on a live page. Dev's site shows the lists with its next tub deploy after this merge, and prod with the promotion. Nothing is published again. It is not in the deploy of 2027-01-01, which is pinned to an earlier commit.

The Goal stays `InProgress` until the coach's approval is recorded.
