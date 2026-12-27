# Session report: v1-e09-t82-an-encyclopedia-entry-names-its-encyclopedia

| | |
|---|---|
| Task | `v1-e09-t82-an-encyclopedia-entry-names-its-encyclopedia` — An encyclopedia entry's cite names its encyclopedia, and a garbled title gives way to the page's heading |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t82-an-encyclopedia-entry-names-its-encyclopedia.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t82-an-encyclopedia-entry-names-its-encyclopedia.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t82-an-encyclopedia-entry-names-its-encyclopedia` |
| Session status | COMPLETE |

## Summary

**The three changes are built, and nothing had to stop.** None of the 43 cards changes in any field, and none of their requests to `cite.choose` changes, so
nothing needs recording. Replayed at no cost, the golden cards score 0.856 and the second set 0.931, as before, with integrity 0.

**9 of the 247 stored dev sources change, all of them rightly.** Each was checked by hand against its page, and none is verified and wrong. Eight name their
encyclopedia, verified, and seven of those eight move to the date of their revision. With the publication, all eight now have every required field
verified. The ninth names its encyclopedia unverified.

**One thing for the PM to check: the garbled title.** No page stored on this Mac has one, so rule 3 is shown only on made-up pages. If the page the
coach cut has `â€™` where the apostrophes belong, the rule as written does not mend it, because `â` is a letter. See [Limits](#limits-to-know).

This session made no model call and no live request, and changed no prompt, pin or route.

## What was built

| Rule | Where, in `debate_core` |
|---|---|
| The publication from the title, the header and the copyright line | `retrieval/own_publication.py` (new) |
| The date of a substantive revision | `retrieval/entry_revision.py` (new) |
| A garbled title gives way to the heading | `retrieval/citation_harvest.py` |
| The revision comes before every other date | `application/citation_service.py` |
| A revised entry offers `cite.choose` its revision alone, so a model cannot undo the coach's ruling | `application/cite_choice.py` |

## Every source that changes

Measured with the code before and after on all 247 stored dev sources, of which 166 have a card, and on the 43 cards. `v1-e09-t71` counted only
sources with a card.

| Article | Publication | Date | Title | Right? |
|---|---|---|---|---|
| `01MA3AJ1WFY0EHPB7X70TM011D` | None → verified | No change: never revised | No change | Yes |
| `01MAT07BXW82BQ5BTCTQ6FBTJS` (no card) | None → verified | 2003 → 2026, verified | No change | Yes |
| `01MAT9KXAS4YA39HW13FRJDWNR` | None → verified | 2007 → 2024, verified | No change | Yes |
| `01MAT9TZEF9C9VXMMY00DY1DSF` | None → verified | 2002 → 2025, verified | No change | Yes |
| `01MAT9WQJTS758YFAKVSG2BWC2` | None → verified | 2007 → 2018, verified | No change | Yes |
| `01MATAAZWR9PD6Y8MXEEG1WS9Q` | None → verified | 2004 → 2023, verified | No change | Yes |
| `01MATABXWGAG189P1KMNSJ4GQG` | None → verified | 2003 → 2023, verified | No change | Yes |
| `01MATADKFSQ1W3H08AQ1TAEDKX` | None → verified | 2006 → 2023, verified | No change | Yes |
| `01MAT9W15ZQKPGWNN46KYG7CGR` | None → unverified | No change | Loses the site's name at its end, by `v1-e09-t59`'s rule. Unverified, as before | Yes |

* **How each was checked:** the title, the header, the copyright line and the date line were read from the raw page. All seven revision dates also match
  a "modified" date in the page's own metadata, which the rule does not read.
* **The last one** writes "Title | Name" and not "Title (Name)", so the rule cannot verify it. Its header and its copyright line both name the encyclopedia.
* **No author, credential or address changes.** 137 sources had every required field verified, and 145 do now.
* **Requests:** 8 dev sources would send `cite.choose` a different request if cut again: the seven revised entries, for the date, and the last one, for a
  region. **Of the 43 cards, none.**
* **Stored cards keep their old cites** until they are cut again.

## The source value

**No new value was needed.** A verified publication and a revision date have the source `byline`, which already stood for the page's other visible statements:
the author line (`v1-e09-t59`) and the "how to cite" line (`v1-e09-t71`). Its description in `CitationFieldSource` now says so. `raw` says which places
named the publication.

| What reads the value | Effect |
|---|---|
| The rule that picks a field's source | `byline` ranks below Crossref, JSON-LD, meta tags and OpenGraph, so metadata still wins |
| The check that a field may be verified | It already allowed `byline` |
| `cite.choose`'s list of dates | A revised entry's date is listed as `(byline)` |
| Stored cards, the .docx manifest and the three JSON schemas | No change: they already hold the value |

**Older cards still load:** all 203 cards in the dev store load with this code and are the same when written and read again. An older build can also read a
card cut by this one, which a new value would have prevented.

## Limits to know

1. **A title garbled with letters stays garbled.** `â€™` holds the letter `â`, and ac4 says a difference in a letter changes nothing. `?` and `�` are mended.
2. **A header line that is no link verifies only a name that calls itself an encyclopedia.** Otherwise "Low Water (Science Desk)" under a header that says
   "Science Desk" would verify a section as the publication. A link to the site's front page verifies any name.
3. **These stay unverified though right:** a name only in a logo's alternative text, and one inside the header's menu.
4. **A name in the title alone can be wrong, unverified.** A person in brackets who is not the author would be shown as the publication, marked.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-entry-names-its-encyclopedia` | Done | The plan has this one node |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: two places verify the encyclopedia, one gives it unverified | PASS | `test_two_places_that_name_the_encyclopedia_verify_it` and `test_one_place_alone_names_the_encyclopedia_unverified`, 10 cases. All failed first |
| ac2: brackets in the entry's own title, and metadata that names a publication, read as before | PASS | `test_brackets_that_belong_to_the_entrys_title_name_no_publication`, `test_a_publication_the_metadata_states_comes_first` |
| ac3: a revised entry shows its revision, one never revised its first publication, and "updated" changes nothing | PASS | `test_a_revised_entry_is_dated_by_its_revision`, failing first, and `test_no_other_date_is_a_revision` |
| ac4: a garbled title gives the heading's; a letter or a digit changes nothing | PASS | `test_a_garbled_title_gives_way_to_the_heading`, 4 cases. The garbled one failed first. The three that must change nothing passed before too |
| ac5: every change listed by id and right, none verified and wrong, integrity 0 | PASS | [Every source that changes](#every-source-that-changes). Integrity is 0 on both sets |
| Node: `pytest packages/debate_core/tests -k "cite or citation or harvest"` | PASS | 1,651 passed, 2 expected failures, 72 s |

## Checks

* **The affected set did not finish in one run.** It was stopped at 600 seconds, about 99% through, with one failure shown and no name for it. Two other worktrees
  were testing, and the load was near 50. I ran every affected test again in smaller parts: **8,847 passed and none failed**, and the 55 slow ones passed.
* **So one failure is unexplained.** It did not come back. A test that is sensitive to load is likely, but I could not confirm that.
* **Left to the pull request's CI:** 14 test files with 193 tests, `tests/smoke` and the CLI's `bucket_mode`. I changed no file in either.
* **CI will run the whole selection,** because the last commit changes a description in `domain/enums.py`, which every test reaches. The affected set above was chosen
  without that commit. After it, the core package's `domain` tests (1,357) and the node's command passed.
* **ruff, pyright over the whole project, lint-imports (24 contracts), `check_thin_handlers.py`, `export_schemas.py --check`, `validate_specs.py`,
  `check_links.py` and `check_command_blocks.py`:** clean.
* **Failing first:** on the old code 29 of the first 47 cases failed, each at its own assertion. The other 18 guard what must not change. Four more shapes that
  would have verified a name wrongly were found by trying made-up pages. Each has a test that failed first.
* **Mutants:** 35 of 35 caught, and the unchanged code passes in the same harness. The first count was void, because the harness itself failed on every
  mutant. The second caught 29. I removed two needless checks and wrote tests for the other four.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 55 cases in 13 functions, in the new `test_an_entry_in_a_cite.py` | 0. No old test covered replaced behavior | 0.3 |

More than 25, because each place a name must not count from has its own made-up page. A wrong name that is verified is what the spec forbids.

## Files changed

* **`debate_core.retrieval`:** `own_publication.py` and `entry_revision.py` are new. `citation_harvest.py` uses them, and `author_place.py` gives the title's line.
* **`debate_core.application`:** `citation_service.py` and `cite_choice.py`, for the revision's date.
* **`debate_core.domain`:** one description in `enums.py`.
* **`packages/debate_core/tests`:** one new test file.
* **`docs/data/cite-accuracy.md`:** a section on what an entry says about itself.

## Deviations from the spec

None. Two readings of it for the PM to confirm:

* **"Either place alone gives the name."** I read a name from the header or copyright line alone only when it calls itself an encyclopedia. On the stored
  pages with no publication, such lines otherwise say "Home", or name a software company.
* **A single word in brackets, in the title alone, is not taken,** unless it ends in "pedia". It is as likely to be "(PDF)" or "(Opinion)".

## Decisions and assumptions

* **The revision comes before Crossref's date too,** since the text a card quotes is the revision's. No stored source has both.
* **The revision is shown as far as it is stated,** so "October 2023" stays a month.
* **When the metadata states a date, it has to be the first publication the line states.** So another work's line changes nothing.
* **The encyclopedias are not named here or in the code,** since they are what the coach reads.

## Operator follow-ups

None. There is nothing to record. The web's worker has this once it is deployed from a build that holds it.

## Follow-up work

* **The garbled title,** if the PM finds letters in it: whether to mend that known kind of garbling too (`v1-e09-t72`).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete. Read at `0781d99`, and tried joined with dev `e9f35470`. All five criteria pass.

* **The three rules do what the spec asks.** A name in the `<title>` counts as verified only when the page's own header or copyright line gives the same one. The revision's date is used only when it stands beside the first publication the metadata states. A garbled title gives way only when `og:title` is exactly the heading.
* **The report's three points are ruled on.**
  1. A title garbled with `â€™` stays as it is, and that is right: ac4 says a differing letter changes nothing. I tried it. The title stays garbled, and nothing is verified that should not be. The fault this part was filed for has other marks, `«` and `»` where the apostrophes belong. Those are no letters, and a made-up page of that shape now gets its heading. Mending letter garbling is not part of this task.
  2. A name only the header or the copyright line gives counts only when it calls itself an encyclopedia. Accepted. It is unverified either way.
  3. A single word in brackets in the title alone is not taken unless it ends in "pedia". Accepted.
* **Tests.** 9,485 passed on the joined code: core retrieval, domain and evidence, the application tests that touch cites, the cite evals, and the spec and document tests. One failed, `test_a_bundle_holds_the_manifests_and_a_compacted_database_and_nothing_else`, which fails the same way on dev in the PM's container and is not this branch's. 237 others hit setup errors while that machine was busy, and all of their files passed when run again (368 tests). I broke the code eight ways and each was caught.
* **The one unnamed failure does not block.** The worktree's pytest cache lists three slow tests in `tests/integration/test_e2e_research.py`. They passed three times out of three on the joined code, and on dev. The pull request's CI runs the whole selection and must be green.
* **I did not repeat the session's replay** of the 43 cards or its reading of the 247 stored sources, which are on the operator's Mac.
* **Nothing private** is in the diff or the commit messages.
* **After the merge:** the web cites this way only once its cut worker is deployed from a build that holds this.
