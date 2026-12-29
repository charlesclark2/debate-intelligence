# Session report: v1-e09-t53-footnotes-come-out-of-pdf-passages

| | |
|---|---|
| Task | `v1-e09-t53-footnotes-come-out-of-pdf-passages` — Footnotes and running lines come out of a PDF's passages, and nothing the author wrote in the body is lost |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t53-footnotes-come-out-of-pdf-passages.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t53-footnotes-come-out-of-pdf-passages.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t53-footnotes-come-out-of-pdf-passages` |
| Session status | COMPLETE, with the review of 2026-12-29 answered <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The gap the PM's review of 2026-12-29 found is closed.** When a paper's numbered notes stand somewhere else, an author's own numbered list at a
page's foot stays, and the snapshot says that it may be a footnote. This costs nothing on the 38 stored PDFs: no line of any of them changes.
[How it works, and one rare shape still open](#the-gap-the-review-found).

**All five conditions held, so the task is built.** A PDF's footnotes, the captions at a page's foot and the running lines missed until now
come out of the text. Each is recorded by page, kind and length. The new layout version is `pdf-layout-3`.

* **On the 38 stored PDFs, no body text comes out.** I read every change by hand. 7,727 lines of footnotes, 20 of captions and 576 more
  running lines come out, and 2,892 note numbers go with them.
* **Cards:** 16 of the 35 dev cards cut from PDFs hold a footnote or a running line today. Cut again, 2 would.
* **Older cards are untouched.** All 204 stored cards keep their verdict.
* **No recording is needed.** All 49 recorded `cite.choose` requests stay the same.
* **Two things the PM has ruled on:** I [edited one version pin](#deviations-from-the-spec) in a `v1-e09-t77` test, and a search of mine
  [printed labels of two held-out cards](#deviations-from-the-spec). Neither needs any action.

## The gap the review found

A paper with endnotes raises 1, 2, 3 in its prose. When one of its pages ended with the author's own numbered list in smaller type, the list came out
as footnotes, with the raised numbers, and nothing said so. I drew the PM's pages and saw the same.

**The rule now.** No numbered line at a page's foot is a footnote, and no raised number comes out, when either sign holds:

| Sign | What it says | On the 38 PDFs |
|---|---|---|
| (b) | At least half of the pages that raise a number have no note with that number at their own foot | Holds for five: 315b, 531f, 6b10, 8c08 and caa6. Not one page of theirs has such a note |
| (a), narrowed | Fewer than two pages have notes that start with a number the page itself raises, **and** a list on a later page counts from 1 to the same number | Holds for none |

**Why both.** I measured each way:

| Rule | PDFs that lose their footnotes | The PM's page | The seven-mark paper |
|---|---|---|---|
| (a) alone, read loosely: any later lines that count from 1 to the first note's number | 17 of 38, with 5,950 lines | Kept | Kept |
| (a) alone, read strictly: a list that reaches the document's highest raised number | 3 of 38 (4034, 5b5c, bf48), with 47 lines, by a count made before the build | Kept | Kept |
| (b) alone | 0 | **Still lost** | Kept |
| (a) narrowed, with (b) | **0** | Kept | Kept |

* (a) alone takes real footnotes for something else, because other lines of a paper open with 1, 2, 3 too. A strict reading also misses endnotes that the PDF breaks up.
* (b) alone can't see a paper whose only noted page is the one with the list.
* The narrowing is what tells the two apart. Footnotes stand on page after page. An author's list starts at 1, so it matches a page only by chance.

**What stays as it was.** An author's `*` note still comes out of such a paper, and a numbered list under it stays. In caa6, whose numbered notes are at the
end, the roman-numbered footnotes still come out. A paper with footnotes and a numbered reference list keeps losing its footnotes.

**Line by line on the 38 PDFs:** 0 lines come out no longer, in 0 PDFs, so there was nothing to read. The text, the record and the numbers taken out are the same to
the byte. Body text taken out is still 0, and the cards that would still hold such text are still 2 of 35.

**The gap under the last note.** Text more than about three lines under a note, or under a caption, now stays. It costs no real note. The widest space inside a real
note on the 38 PDFs is about two lines, in 12 notes of 19ba, 47df and e699. A line after the gap still comes out when it opens with a number or symbol that the page
raises. Without that, two lines of 7aac would stay; I did not read them, because it is the PDF of a held-out case.

**A crash, found on the way.** The version reviewed at `51077bf` could not read a PDF that raises numbers only in small type on a page and also opens a line of its body with a
raised mark. No stored PDF does this. It is fixed, with a test that fails on that version.

**One shape is still open.** If a paper raises numbers on one page only, and never shows its notes, a list on that page that answers them still comes out. Neither sign can see it. See
[the question](#question-for-the-pm).

## The study

Read only, with no request. The dev store and the two golden folders hold **38 different PDFs, 2,047 pages**. A PDF is named here by the
first four characters of its SHA-256.

### What the rule is

It uses only what the page shows: place, type size, and marks. The code is
[`pdf_footnotes.py`](../../packages/debate_core/src/debate_core/retrieval/pdf_footnotes.py).

| What | It comes out when |
|---|---|
| A footnote | It is small, below the body's last line, and opens with a number or symbol that the prose on that page raises |
| A footnote as large as the body | The same, and its own opening number is raised too |
| A footnote whose mark a scan lost | It is small, at the foot, and carries on the document's own count over at least 3 pages |
| The rest of a note, overleaf | The note before stopped inside a sentence, and the lines are set where notes are set, touching the next note |
| A caption at the foot | It is small, below the body, and opens with its label and number, as in "Figure 3." |
| A running line with a changing number | It is the outermost line, and its number advances with the page on a third of the document's pages |
| The number in a sentence | It is raised, and its note came out on the same page |

* **No numbered line comes out** when the document's numbered notes stand elsewhere, and notes end at a clear gap: [the gap the review found](#the-gap-the-review-found).
* **Everything else stays.** Small text at a page's foot that shows only its size and place is recorded as "may be a footnote". That is
  117 runs, in 33 of the PDFs.
* **Endnotes stay**, and so do a table's own notes.
* **An author's note on page 1 comes out,** and the credentials step reads it from the stored PDF instead.

### The two kinds of error

| Error | Count |
|---|---|
| Body text taken out | **0**, in 38 PDFs |
| A footnote or running line left in | Some, in at least 8 PDFs. I did not count them line by line |

**How the 0 was reached.** I read each removed block's first and last lines and the line before it, every note that runs overleaf, every
note known only by the count, all 2,892 marks, and each new kind of running line. Six wrong removals turned up on the way, of four kinds, and each kind now has a rule
and a test: contents pages, a table's own notes, a note cut in half by a list inside it, and headings that count from page to page.
As a second check, old text minus what was removed equals the new text, letter for letter, on 37 PDFs. On the 38th, f087, the
lengths match, and the checker could not order lines that repeat.

**What is left in:**

* Notes whose number is on the page before (a407), and two in caa6 with roman numbers.
* One line of a publisher's footer in a9c8, and some notes in 7575, whose words run together, and two lines of d553.
* Some lines of 33c7, a scan whose letters were misread.
* Roman-numbered headers in the front matter of 7aac, and citations set in f887's side margin.

### Per PDF

Lines taken out. `0363`, `6ca4`, `a9c8`, `e2c8` and `fa3d` give the same text as before, to the character.

| PDF | Pages | Footnotes | New running lines | Numbers in sentences |
|---|---|---|---|---|
| 052d | 12 | 127 | 10 | 55 |
| 118c | 113 | 326 | 0 | 237 |
| 1395 | 41 | 140 | 0 | 47 |
| 19ba | 32 | 43 | 31 | 17 |
| 1deb | 32 | 572 | 32 | 205 |
| 315b | 33 | 0 | 30 | 0 |
| 33c7 | 49 | 327 | 69 | 93 |
| 4034 | 12 | 5 | 11 | 5 |
| 4280 | 37 | 429 | 36 | 102 |
| 47df | 36 | 116 | 0 | 58 |
| 4db8 | 5 | 7 | 4 | 1 |
| 531f | 6 | 0 | 5 | 0 |
| 5b5c | 27 | 36 | 0 | 6 |
| 6687 | 298 | 0, and 20 of captions | 0 | 0 |
| 6b10 | 46 | 0 | 44 | 0 |
| 6ca3 | 13 | 0 | 12 | 0 |
| 70e3 | 15 | 16 | 0 | 16 |
| 7575 | 43 | 66 | 0 | 15 |
| 7aac | 75 | 437 | 61 | 127 |
| 860d | 291 | 611 | 0 | 176 |
| 8c08 | 35 | 0 | 33 | 0 |
| 8d9f | 34 | 147 | 32 | 0 |
| a407 | 50 | 372 | 0 | 203 |
| b35e | 17 | 69 | 0 | 27 |
| bdaf | 50 | 846 | 49 | 263 |
| bf48 | 31 | 6 | 0 | 2 |
| caa6 | 35 | 56 | 0 | 18 |
| d553 | 197 | 1,592 | 0 | 756 |
| da20 | 47 | 336 | 0 | 113 |
| e699 | 46 | 5 | 0 | 3 |
| f087 | 29 | 689 | 0 | 154 |
| f887 | 101 | 0 | 87 | 0 |
| fe23 | 32 | 351 | 30 | 193 |

**Sentences (rule 6).** Paragraphs that stop inside a sentence go from 2,712 to 1,496. Of 960 sentences that run over a page's end, 904 are
now whole. The other 56 are almost all beside charts and side-margin citations, in 6687 and f887.

### How the conditions came out

| Condition | Result |
|---|---|
| (a) No body text comes out | **PASS.** 0 on 38 PDFs, read by hand |
| (b) Fewer cards hold such text | **PASS.** 16 of 35 dev cards today, 12 of them with a footnote. After: 2. `v1-e09-t44` had counted 7 of 21 |
| (c) Columns, tables and reference lists lose nothing | **PASS.** 531f, 8c08, a9c8, 052d and fe23 have columns; 6687, e2c8, 315b, 6b10 and 860d have tables, endnotes or reference lists. They lose footnotes, captions at a page's foot and running lines only |
| (d) Golden PDFs measured, nothing changed | **PASS.** See below |
| (e) No rule rests on one publisher's words | **PASS.** The only words in it are the labels of figures, such as "Table" and "Chart" |

**The two cards that would still hold some:** the card from caa6 holds two notes whose numbers are roman, and the card from a9c8 holds one line of a
publisher's footer. That PDF has two pages, too few to show that a line repeats. The card from f887 also holds side-margin citations, which no rule covers.

### The golden PDFs

Counts for the whole document, for the set's next version (`v1-e09-t39`). No golden file changed. The counts are the same on the final code.

| Case | Footnote lines | Numbers in sentences | Running lines |
|---|---|---|---|
| `ld-007` | 36 | 6 | 0 |
| `ld-009` | 5 | 5 | 11 |
| `pf-014` | 437 | 127 | 61 |
| Retired: `ld-018` | 7 | 1 | 4 |
| Retired: `pf-018` | 0 | 0 | 0 |
| Retired: `pf-025` | 0 | 0 | 33 |

### What is not built (rule 7)

| Fault | In the 38 PDFs | In the 35 cards |
|---|---|---|
| Lost spaces | 1 PDF, 7575, run together from end to end | 1 |
| Words broken by a hyphen | 17 PDFs. 824 breaks that the document cannot settle, of which at least 189 are plainly broken words | 5 |
| Joined letters, such as "ﬁ" as one character | 8 PDFs, 550 places | 6 |

**Words broken by a hyphen deserve a task of their own.** They are in the most PDFs, and a debater reads them aloud. Lost spaces already
have `v1-e09-t93`. Joined letters are a small fix that could go with the hyphens.

## What was built

* **The text.** Footnotes, captions and running lines come out before paragraphs are made, so a broken sentence is whole again.
* **The record.** A snapshot has a new field, `left_out`: page, kind and length of each thing taken out, and of each run that may be a footnote. An
  older snapshot has no such field and is stored exactly as before.
* **The credentials step** reads the first three pages' notes from the stored PDF. It adds only those that the snapshot's text lacks, so an older
  snapshot's note is not read twice.
* **The missing-text check** leaves out marks inside a note that the card does not hold. On the 38 PDFs it names 74 things, and 88 before. None is new.
* **A PDF fetched within 7 days** is extracted again from its stored bytes. That is 20 of the 38 stored PDF snapshots today.

**One gap was found late.** While testing each guard, I saw that a small table's own `*` note could be taken for an author's note. No stored PDF has
the case. It is fixed, with tests that failed first, and the text of all 38 PDFs is the same before and after the fix.

## Older cards and recordings

| Check | Result |
|---|---|
| Verdicts of stored cards, old code against new | 203 of 203 dev and 1 of 1 prod the same. No card fails on its text, its hash or its snapshot |
| Stored snapshots read and written back | 254 of 254 the same |
| `cite.choose` replay, model off and network refused, plain dev against this branch, both with `v1-e09-t21` | 49 of 49 requests the same: 24 golden dev, 15 second set, 10 held-out |

* **114 dev cards read `UNVERIFIED`, before and after.** The cause is their cites, which nobody has confirmed, and three are incomplete.
* **The held-out requests were compared by their hashes alone.** The output was deleted unopened.
* **One case would ask a different question on a fresh cut:** `case-11`, from 6b10, because a running footer is gone from the text around its
  name. Its saved snapshot and its recording do not change, so there is nothing to record.

## The coach's list

It is at `~/.debate-intelligence/cards-with-pdf-footnotes-and-running-lines.md`, beside `v1-e09-t77`'s, and only its owner can read it (mode 0600). It has
16 cards, those that hold the most first. The older lists are untouched. Cutting a card again takes the text out, but for the two named above. It was checked against the final code on 2026-12-29 and does
not change, because no stored PDF's text does.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `footnotes-come-out-of-pdf-passages` | Done | Study, then tests, then code |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, its errors, the golden cards, the coach's answers, ruled on | PASS | Ruled in advance on 2026-12-28, with rule 3 amended on 2026-12-29. [The study](#the-study) |
| ac2: notes and running lines come out, sentences are whole, unclear lines stay and are named, tests failing first | PASS | Red run against the code before this task: 19 failed, 96 passed, and 2 modules could not import `LeftOut`. The review's gap, against `51077bf`: 15 failed. Now `test_pdf_footnotes.py` → 52 passed |
| ac3: no body text out, and fewer cards than 7 | PASS | 0 on 38 PDFs. 2 cards, from 16 on today's count. [Figures by kind](#per-pdf) |
| ac4: recorded, readable by the credentials step, check silent, older cards verify, the coach has the list | PASS | Tests for each; 204 of 204 verdicts the same; [the list](#the-coachs-list) |
| Node: `uv run pytest packages/debate_core/tests -k pdf` | PASS | 319 passed in 43 s |

**Other checks**

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once on the final code, after merging dev with `v1-e09-t21` | **Stopped at its 600-second limit, about 79% through, with no failure.** The rest is left to CI |
| The changed test files, and the tests of `golden_gaps.py`, by name | 404 passed |
| `uv run pyright`, whole project | 0 errors |
| `ruff check`, `ruff format --check`, `lint-imports` | Clean; 24 contracts kept |
| `validate_specs.py`, `export_schemas.py --check`, `check_thin_handlers.py`, `check_links.py`, `docs_index.py --check-descriptions`, `check_command_blocks.py` | OK |

**Two time-limit tests failed once each, while the Mac was overloaded.** They are `test_no_page_stalls_the_reading[10,000 bios]` and
`test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite`, and each allows 5 seconds by the clock. Both pass when run again. Plain dev takes as long on the first (1.5 seconds of processor time on
each) and longer on the second.

**Left to CI, which must be green before the merge:** the rest of the affected set, `tests/smoke`, and the CLI's `bucket_mode` tests. The selection is 990
files, because the new field is in `debate_core.domain`, which the root `conftest.py` reaches.

**Planted breaks.** 28 breaks of the rules and of what carries them, and 16 of the review's rule. The first rounds let 11 and 4 through. I wrote tests for those guards, and took
out two clauses that did nothing. Now every break is caught.

## Files changed

* **`debate_core.retrieval`:** `pdf_footnotes.py` (new, the rule), `pdf_layout.py` (running lines, joining, the record), `extraction.py`, and
  `citation_harvest.py` (carries the notes to the credentials step).
* **`debate_core.integrations`:** `pdf_extractor.py`, `pdf_passage.py`, `pdf_raised_numbers.py`, and `pdf_lines.py` (new, moved out of the extractor).
* **`debate_core.application`:** `article_service.py` and `snapshot_service.py` (pass the record on), `author_sources.py` (reads the notes). All small.
* **`debate_core.domain`** and its schema: the `left_out` field.
* **`scripts/golden_gaps.py`:** one line. It lines a frozen snapshot up with its PDF, so it must use the older version's removals.
* **Tests and the spec:** below, and the PM's amendments of 2026-12-28 and 2026-12-29.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 54: 52 cases in `test_pdf_footnotes.py`, one in `test_author_sources.py`, one in `test_article.py`. One test in `test_article_service.py` checks more | 0 | About 1 |

More than 25, because they guard evidence text and what is taken out of it. Each names a page shape that lost text, or could.

## Deviations from the spec

1. **One `v1-e09-t77` test was edited.** Rule 4 says that its tests pass unedited. `test_only_an_older_version_of_the_layout_rules_is_outdated` pins the
   version's name, and the prompt asks for a new version. Only the pin changed: `pdf-layout-2` is now `pdf-layout-3`, and version 2 counts as outdated. The others pass as
   they were. The PM accepted this on 2026-12-29.
2. **I printed labels of held-out cards.** A search for the version's name in `tests/evals` printed committed offsets and labels of `ld-007` and `pf-014`, which are
   held-out, and of `ld-009`, which is not. The rules were committed before that (`9fd15ef`). The later changes, for tables and for the review's gap, came from made-up tests and change no stored PDF's text. I used nothing I
   saw, and have not searched that folder again. The PM ruled on 2026-12-29 that no action is needed and that the cases stay usable.
3. **Outside the spec's packages:** `debate_core.domain` and its JSON schema, because the record is kept on the snapshot.
4. **The coach's list came from a one-off script,** which is not in the repository. The list can't be made again with a command.

## Decisions and assumptions

* **When in doubt a line stays.** Each guard costs a few footnotes left in, and none costs a word of the article.
* **Dev is merged in, with `v1-e09-t21`,** which landed while this was being closed. The one conflict was in `extraction.py`'s opening docstring, and both sentences are kept.
* **Two enums are now called `NoteKind`,** one here in `pdf_footnotes.py` and `v1-e09-t21`'s in `extraction.py`. They are never used together. Renaming one is a small tidy-up for later.

## Operator follow-ups

None.

## Follow-up work

* Words broken by a hyphen, with joined letters: the PM is filing it.
* `v1-e09-t93` can start from 7575: it is the only stored PDF that has lost its spaces, and it is also where most of the footnotes left in are.
* `v1-e09-t39` has [the golden counts](#the-golden-pdfs) above.

## Question for the PM

**Should a page's numbered notes stay when they are the only ones in the document?** That would close the shape still open: a paper that raises numbers on one page only and
never shows its notes, such as one cut short.

* **Cost on the 38 PDFs:** one, 4db8, would keep its 7 footnote lines and one number. No dev card is cut from it.
* **Cost elsewhere:** any short paper whose footnotes are all on one page would keep them, named as "may be a footnote". The 38 can't say how common that is.
* **I recommend leaving it as it is.** It needs a paper that numbers one page only, hides its notes, and has a list on that very page. Short papers with one page of real footnotes are likely more common.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete. The gap found in the first review is closed.

* **The pages that lost their lists:** I drew them again on this commit. The author's list stays at size 8 and at size 10, in the seven-mark paper, in a right column, and when two pages each hold such a list. Each is recorded as "may be a footnote". Papers with footnotes on several pages still lose them, also with a numbered reference list at the end.
* **Tests:** joined with dev at 343e6be, 9,845 related tests passed. One failed, `test_a_stored_blob_is_read_only`, which fails in my container on plain dev too. I planted eight faults in the new rules and the tests caught all eight. The rest is left to the pull request's CI, which must be green before the merge.
* **Not repeated by me:** the line-by-line comparison on the 38 stored PDFs and the 49 `cite.choose` replays. I rely on the session's figures for both.

**Ruling on the question:** leave the rule as built. The open shape needs a paper that raises numbers on one page only, does not show its notes, and has a small numbered list answering those numbers at that same page's foot. None of the 38 stored PDFs is known to have it, while closing it would leave footnotes in every short paper whose notes are all on one page. But the loss is silent: `left_out` records it as a footnote in the snapshot, and nothing shows that to the person cutting. An author's words must not go missing unsaid, so a small follow-up should say so when numbered notes came out of only one page of a document and that page is in the card. It does not hold this merge.

**Also accepted:** the two `NoteKind` names, as a later tidy-up, and the two time-limit tests that failed once on a busy Mac and passed when run again.
