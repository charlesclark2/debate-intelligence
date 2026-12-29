# Session report: v1-e09-t92-words-after-the-name-in-a-byline-are-never-part-of-it

| | |
|---|---|
| Task | `v1-e09-t92-words-after-the-name-in-a-byline-are-never-part-of-it` — A byline with a role, a day or the site's name after the name is read as its writer, and never as a longer name |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t92-words-after-the-name-in-a-byline-are-never-part-of-it.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t92-words-after-the-name-in-a-byline-are-never-part-of-it.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t92-words-after-the-name-in-a-byline-are-never-part-of-it` |
| Session status | COMPLETE |

## Summary

A byline's names now end where known words begin, after a space as without one, by one rule and one set of lists in `retrieval/joined_by.py`. Every fault of the spec's parts 1, 2 and 3 was reproduced on a
made-up page first and is closed, for the author and for the date, in a line and in an element marked as the author's. On the stored pages one cite changes, of 253 dev sources and 43 cards: an author
that was missing is now shown, not verified. Nothing is newly verified, no right verified value is lost, and no request to `cite.choose` changes. The golden cards stay at 0.880 and the second set at 0.931.

**For the PM to look at first:** the choices for a third word, and the shapes that are still read wrong, both below.

## How the rule decides

A name ends at a word when a person's full name stands before it and the word begins something known: a whole day, a weekday, a label of a day, a role, a reading time or the site's name.

| Line | Read as |
|---|---|
| "By Mara Quell Monday" | Mara Quell. Monday is on a list, and a full name stands before it |
| "By Mara Lee Quell" | Whole. Quell is on no list, and the three words read as a name |
| "By Mara Dean", "By Mara Judge" | Whole. No full name stands before the role |
| "By Mara Lee Dean" | Unclear, so nobody. Mara Lee may be a dean, or Mara Lee Dean the writer. Either name in the metadata stays verified, and no other does |
| "By Mara Lee Quell Staff Writer", "By Mara Quell Metro Reporter" | Unclear, so nobody. The two are shaped alike: the third word belongs to the name in one and to the role in the other |
| A site's name of one word after the name ("Mara Quell Tidewater") | Unclear on that site, since the word may be a surname. A site named after a person ends the name |
| "By Mara Quell and Tobin Asher Staff Writers", "By Mara Quell Staff Writer and Tobin Asher Contributor" | Both |
| "May 3, 2026 By Mara Quell", with a bar or without | Mara Quell, and the day |
| "By Mara Quell in Port City", "(Harbor Times)", "Harbor Institute" | Unclear, so nobody |

**An unclear line** uses v1-e09-t91's reading: it credits nobody, and the metadata's name stays verified only if the line may give it. A day on it is still read, unless two of its words may have run together.

**What is still read wrong**

* An unknown third word that looks like a surname is read as one, as before this task: "By Mara Quell Expires", "By MARA QUELL AP".
* **New:** two words that a role is about, and that look like a name, are credited: "By Harbor Silt Correspondent". It has the shape of "By Mara Quell Contributor". A short list (`_A_BEAT`: "Middle East", "White House" and so on) stops the common ones.
* **New:** "By Mara Quell, Port City Reporters" credits Port City as a second writer, because a role for more than one after a comma has the shape of "Mara Quell, Tobin Asher Staff Writers".

No stored page has any of these.

## How many pages have each shape

Counted before the change, on 251 HTML pages, dev sources and cards together. A "different name" is one in the page's metadata.

| Shape | Pages | Different name |
|---|---|---|
| A "By" line under the title, then a role, "Contributor", a weekday, a label, a reading time or the site's name after a space | 0 | 0 |
| Such a line that begins with its day | `pf-021`, `01M8ATJC75K2S6368ZA2DVGD7G`, `01MADYX42P1JK0H1SFYCKN7KHX`, `01MASYKGANETJPFHB0A334HVWK` | 1, the last. It gives a source after the day, so it is not quite the shape |
| Such a line with other words in brackets | `01MAWH3PKYM9BVYQ54G2RJCS76` | 0 |
| Such a line with something unknown | `01MA6JC42PCHSW7VKBTM7Q4E2C`, `01MAT9S0RV1WPX5Q06GMX0FCZC` | 2 |
| A mark beside the title, with a role | `01MA6JFGQ6HPKCGZW6WRQPK07V`, `01MA7G8E4TVRXM5YH9MNSK4N09` | 1, a login |
| A mark with a reading time | `case-03`, `policy-011`, `01M7VXM6EA1HNMJS41A2TE8S18`, `01MAGW5GBZV6VHJVVWKVTWSDKT` | 0 |
| A mark with other words in brackets | `01M9YJN16YZRAGCK9QR8D1REXS`, `01MAR5H3EKP5PMS5XTXGT3C3RP` | 0 |
| A mark with something unknown | `01MA378SE17Z54BJPFRGY02BBG`, `01MAGZ33MYHYWJCF7VQCB8CMAT`, `01MAGZ3WQNWYDY7J6GV1RP93C2`, `01MAGZ5G9TF3JHS80R6GEKWH84`, `01MATAN3E35C3ZWPKBA518HSCV`, `01MAWH3VS4XC5YKHGTESXTTZ9S` | 3, each a longer or other spelling |

## Every value that changed

| Id | Field | Before | After | By hand |
|---|---|---|---|---|
| `01MA7G8E4TVRXM5YH9MNSK4N09` | Author | Missing; the metadata holds only a login | One name, from the mark, not verified | Right, but one of the page's two writers. The second stands behind a comma and a role that runs into the name |

The comparison covers value, source, verified mark and raw text of every field, on 253 dev sources and 43 cards, with no model and with the recorded answers. The requests to `cite.choose` (34 and 15, with repairs) are the same.

An early version of the rule took the mark off two right authors (`01M9YJN16YZRAGCK9QR8D1REXS`, `01MAGZ5G9TF3JHS80R6GEKWH84`), whose marks run into an affiliation. A mark may now also be read up to its first unclear place, and both stay verified.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `words-after-a-name-are-not-part-of-it` | Done | The red tests are their own commit, `26e7d3c`; the build is `ac97f37` to `6add481` |

## Acceptance criteria

`$T` is `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest`. The two test files are `test_authors_a_page_prints.py` and `test_dates_a_page_prints.py` in `packages/debate_core/tests/application`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | Both files at `26e7d3c`, before any change in the code → 132 failed, 496 passed, each at an assertion. Now → 650 passed. Each shape has a page whose metadata names nobody and one that names "Dana Pike" |
| ac2 | PASS | The same runs: 15 kinds of following words, each in four kinds of mark |
| ac3 | PASS | The same runs: two writers before one role, with a role each, and with the role in brackets |
| ac4 | PASS | The same runs: "Mara Lee Quell", "Mara Dean" and "Mara Judge" are whole, and unknown words credit nobody and unverify "Dana Pike" |
| ac5 | PASS | `test_an_unclear_mark_away_from_the_title_takes_no_mark_off_an_author`. With `is Place.OWN` replaced by nothing in `may_be_marked` → that run has 1 failure. The code did this before, so the test passes on dev's code |
| ac6 | PASS | The counts and the comparison above |
| ac7 | PASS | `docs/data/cite-accuracy.md` has a section in counts and ids. The limits written in the modules were run on made-up pages and do what the text says |
| Plan node: `pytest packages/debate_core/tests packages/debate_cli/tests -k "cite or citation or author or date"` | PASS, but for `bucket_mode` | Run in three parts → 1,682 passed; 1,649 passed and 2 expected failures; 101 passed. `packages/debate_cli/tests/bucket_mode` is left to CI |

Other checks:

| Check | Result |
|---|---|
| Final replay of the golden cards, compared field by field with `cite.choose-1.1.0-a-key-with-both-authors__all.json` | Only the run's name and commit differ; 0.880, integrity 0 |
| Final replay of the second set | 0.931, integrity 0 |
| `scripts/affected_tests.py --run --slow`, once | At `00d627a`: 280 of 985 test files; 10,931 passed, and in the slow part 101 passed |
| ruff check and format, pyright on the whole project, lint-imports | Clean; 0 errors; 24 contracts kept |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `check_thin_handlers.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | All OK |
| 31 planted breaks, one at a time | 22 caught at first. Tests were written for 8 of the other 9, and the ninth is caught by `test_credited_authors.py`. All 31 are now caught |
| 2,214 made-up bylines, on the code before this task and now | A right author verified on 284 before and 1,247 now. No right verified author or day is lost, and none is newly verified and wrong |

Left to the pull request's CI: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed.

## Files changed

* `debate_core/retrieval/joined_by.py`: the rule. `person_names.py`: surnames that are roles, beats and desks. `stated_dates.py`: the time after a day, moved here from `printed_date.py`.
* `own_column.py`, `author_line.py`, `author_place.py`, `citation_harvest.py`, `day_label.py`, `printed_date.py` and `application/credited_authors.py`: they go by it.
* The three test files, `docs/data/cite-accuracy.md`, the task spec's phase, this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 188, as rows and 18 new functions | 1 | Under 1 (all 650 run in 3.6 s in one process) |

More than 25, because the brief names many shapes, each is one row, and marks are tried in four kinds of element. A row takes a few milliseconds.

## Deviations from the spec

* **"By Mara Dean" and "By Mara Judge" on a plain line are new, not "as today".** The spec says such a line stays whole as it is today. Before this task only a mark kept it whole; a plain line credited nobody. It is credited now. An office alone ("By District Judge", "By Associate Dean") still names nobody.
* **One existing test is turned around.** "By Mara Quell View Profile" let a different name in the metadata stay verified. By the ruling on unknown words it no longer does, and the row moved to the new table.
* **Two things of part 2 were not quite as the spec says.** In a mark, a label of a day and a reading time credited nobody before; they did not make a longer name.

## Decisions and assumptions

* **"By Mara Quell Staff Writer Updated May 9, 2026" gives no day of publication, and neither does "By Mara Quell, Staff Writer Updated May 9, 2026".** The second was verified before this task.
* **A line that begins with its day may say who posted the article.** So any other line that names people comes before it, and when the two differ nothing is verified. "Updated May 9, 2026 by Mara Quell", with no bar, is not read, as before.
* **A desk stays a desk.** "By Port Marsh Newsroom" does not unverify a name in the metadata, as before.

## Operator follow-ups

None.

## Follow-up work

All of these were there before this task, and none is a word after the name:

* **A role before the name:** a mark with "Staff Writer Mara Quell" is verified whole, and "By Staff Writer Mara Quell" credits nobody and leaves a different name verified.
* **A mark with writers behind a comma** credits the first alone: "Mara Quell, Tobin Asher and Linh Le".
* **"Mara Quell and Staff"** in a mark credits "Staff" as a second person.
* **A footnote's star that runs into the next word** in a mark ("Mara J. Quell*Affiliation") is verified whole when the metadata names nobody.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete. The rule and its lists were read against the spec, and tried on 49 more made-up bylines, on this branch and on the code before it.

- **Checked by the PM, joined with dev at a1958b3.** 22,190 tests passed: all of `debate_core`, the command line's commands, the cite evals, and the architecture, document and spec tests. Two failed, both of which fail on the PM's test machine without this change. The pull request's `ci` covers the rest and must be green before the merge.
- **Seven faults planted by the PM, all caught:** weekdays, roles or the site's name no longer known, unknown words taken as clear, brackets ignored, the list of beats ignored, and a role kept between two writers.
- **The choices for a third word are accepted.** "By Mara Lee Dean" and "By Mara Lee Quell Staff Writer" credit nobody, and the metadata's own name stays verified. So are the deviations, and the row turned around for "View Profile".
- **The two new wrong readings don't hold the merge, but go in a follow-up before students' cutting is turned on.** The first is wider than the report's example. A line with no person's name, only a place or a subject and a role, verifies the place: "By Hong Kong Correspondent", "By Sri Lanka Correspondent", "By San Francisco Reporter", "By Artificial Intelligence Reporter". When the metadata names the real writer, the line's words now take that name's place, unverified, where before the writer stayed verified. "By Mara Quell, Port City Reporters" verifies the city as a second writer. No stored page has either, and the rule reads many more right bylines than it did, so the merge comes first.
- **What the follow-up should do:** list the two-word places and subjects as whole phrases, as `_A_BEAT` does, for both shapes. Where the metadata names a different person from such a line, keep the metadata's name and mark it. The report's four older faults go with it.
