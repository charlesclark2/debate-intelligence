# Session report: v1-e09-t21-extraction-keeps-the-whole-argument

| | |
|---|---|
| Task | `v1-e09-t21-extraction-keeps-the-whole-argument` — Extraction favours recall and marks headings, captions and quotes, measured by the extraction-miss metric |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t21-extraction-keeps-the-whole-argument.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t21-extraction-keeps-the-whole-argument.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t21-extraction-keeps-the-whole-argument` |
| Session status | PARTIAL: the first part, as the PM ruled on 2026-12-28. `ac2` and the rest of the task are not built |

## Summary

A footnote's mark now comes out of a web article when the page shows it leads to a note, and a bold heading stands on its own line. Both are in extractor version `html-5`.
A plain number that is a word of its sentence now stays, as the PM's review of 2026-12-29 asks: [The fault the review found](#the-fault-the-review-found).
Over the 214 different web pages stored on this Mac, 2,928 marks come out of 48 pages and 20 headings get their own line on 2. No page loses a word of its article.
No stored snapshot, golden file or verdict changes, and no recorded request to `card.select` or `cite.choose` changes, so there is nothing to record.

**For the PM to look at first:** the fix goes a little further than the rule's words, in three places: [The fault the review found](#the-fault-the-review-found). One new question is under [Questions for the PM](#questions-for-the-pm).

## The fault the review found

**The author's own number could come out of a sentence.** Where a page linked the 157 of "killed 157 people" to a note, or a class named it one, the number was taken for a mark. The rule is the PM's, in `_is_a_word_of_its_sentence`:

* A mark that is not raised, not in brackets and not a label is *plain*.
* A plain mark comes out only when it touches a word or its closing marks ("by law.157 The next"), or stands between two sentences ("by law. 3 The next").
* Everywhere else it stays, whether a link or a class names it.

**Three cases beyond the rule's examples, each with a test.** They are the same fault, so I closed them too:

| Case | Example | What it gave before |
|---|---|---|
| The author's number after a real mark | "In dry years³ 30 wards paid", with both linked | The 30 went out with the 3, as one group |
| A stop that ends no sentence | "until Sept. 11", "the U.S. 30" | The number went out |
| A sign straight after a number that opens its sentence | "It held. 30% of Quell" | "It held. % of Quell" |

**The stored pages, run again: 2 marks now stay that came out before**, and no other character of any page differs.

| Page | Marks out before | Marks out now | The mark that stays |
|---|---|---|---|
| `823d15` | 85 | 84 | After a comma, a closing quotation mark and a space |
| `e5c73a` | 37 | 36 | After a person's name and a space, before a dash |

Neither page is behind a held-out card, and I read both. **Both were really a note's mark**, so the rule costs 2 marks of 2,930. No stored card has either.

**The missing-text check** now names such a number when a card lacks it. A test says so.

## What was in the text before the change

Every web page stored on this Mac was extracted again from its bytes, with dev's code: 213 pages in the dev store, 1 in prod's and the 42 golden ones, which are 214 different pages. The stores hold
169 cards cut from them. Pages are named by the first characters of their digest. Pages behind held-out cards were counted by a script and not read.

**60 pages and 52 cards had a footnote's mark in the text**, 3,581 places in all:

| How the page writes the mark | Places | Pages | Places in cards | Cards |
|---|---|---|---|---|
| A raised number, a link to a note on the page | 777 | 17 | 164 | 22 |
| A plain number, a link to a note on the page | 689 | 9 | 57 | 8 |
| A label such as "Footnote 12", a link to a note on the page | 509 | 9 | 20 | 4 |
| In brackets, a link to a note on the page | 492 | 8 | 41 | 6 |
| A raised number, no link, named a note by its markup | 222 | 2 | 31 | 3 |
| A raised number, no link, and nothing names it | 493 | 12 | 25 | 6 |
| In brackets, a link to a note that is not on the page | 208 | 5 | 2 | 1 |
| A raised number, a link to a note that is not on the page | 140 | 5 | 3 | 2 |
| Its whole note stands beside it in the sentence | 48 | 4 | 6 | 2 |
| Other | 3 | 2 | 0 | 0 |

A place with two numbers, such as "[7, 9]", is one here and two marks below. A row counts what the page writes, by an outside script, and not what the new rule takes: some of the "not on the page" and "nothing
names it" rows come out all the same, because the markup names them.

**Headings:** 20 bold headings ran into the sentence after them, 17 of them on `a2ff67`. Two cards hold one of these. Two more cards hold a heading that an older version ran in, and dev's code already splits.

## Before and after

| | Before (`html-4`) | After (`html-5`) |
|---|---|---|
| Marks taken out | 0 | 2,928 on 48 pages: 2,418 numbers, 509 labels, 1 letter |
| Marks left | 3,581 places on 60 pages | 754 places on 28 pages |
| Headings put on their own line | 0 | 20 on 2 pages |
| Any other change of text | | One stray "•", on `d15702` |

**The one other change.** On `d15702` the text had a paragraph that was only "•", where trafilatura had dropped a list item and v1-e09-t44's step had put its words back. With the mark gone trafilatura keeps the item
itself. Every word is there, and the empty bullet is not.

**I read all 2,605 marks that came out of pages behind no held-out card at `d13e4f3`, each with the words around it.** 2,603 of them still come out. Reading them, and counting what was left, found two faults. Both are closed with a test:

* A mark in brackets inside other brackets left a hole: "Quell ([7], p. 16)" became "Quell (, p. 16)". It stays now.
* Six pages kept 415 marks that plainly lead to a note. On two, from Springer and Nature, `ref-CR17` was not read as a note's address. On the other four a paragraph that a note links back to was taken for a note.

**What stays, 754 places on 28 pages.** My first report said 745 on 27, which was wrong: it was counted before the fix for brackets inside brackets, and missed 7 places on `4753a8`. The other 2 are the marks above.

| Why | Places | Pages | Places in cards | Cards |
|---|---|---|---|---|
| A raised number with no link, and nothing names it. 282 are on `a2ff67` | 452 | 13 | 22 | 5 |
| Its link leads to a note the page does not have, or to another page | 209 | 6 | 2 | 1 |
| Its whole note stands beside it in the sentence | 48 | 4 | 6 | 2 |
| It is a word of its sentence, or may be ("set out in [7]", "(ref. 7)", "(Quell, [7], p. 16)") | 41 | 6 | 3 | 2 |
| Other | 4 | 3 | 1 | 1 |

Years, figures, sections and page numbers that are links also stay, and are not counted here: one book's index has 700 such links.

**Bold lines left as unclear: 5 on 4 pages.** Two are a publisher's sentence about itself, one is a library's catalogue line, and two are on a page behind a held-out card. `a2ff67` also has 3 sub-headings that are
not bold, which stay as they are.

**The golden articles, beside the set.** 6 of the 42 change, by marks alone: `ld-101` 63, `ld-104` 78, `ld-105` 13, `ld-106` 8, `policy-015` 27, and 144 on one held-out page. No golden snapshot, label or version changes.

**Stored cards.** All 204 keep their verdict and its reasons: 90 verified and 114 unverified. The missing-text check says of all 169 web cards what it said before.

**The coach's list** is at `~/.debate-intelligence/cards-with-footnote-marks-and-run-in-headings.md`, beside the three earlier lists and readable by its owner only. **49 cards are worth cutting again** (346 marks in 46 cards,
and 4 headings in 4), and 44 of them lack nothing else. That is as before the fix: the script's list came out the same to the byte.
I added the 2 cards with a note's whole text in a sentence under a heading of their own, by hand. The script does not find them: one was not on the list, and the other only among the cards that could not be checked.

**Time.** Extracting all 268 stored copies took 16.8 s of processor time before, and 20 to 29 s after, with other sessions busy on the Mac.

## The model's requests

* **`card.select` and `card.markup`:** the 27 dev golden cards were replayed with the model off, under dev's code and this branch's. All 54 requests find their recorded answers, and the committed report reproduces.
* **`cite.choose` 1.1.0:** the 20 dev golden cards and the 13 cards of the second set were replayed under both. Reports and details are identical.
* **After the review's fix** all three replays were run again, with the model off. Every request finds its recorded answer, and every report and detail is the same as before.
* **Nothing to record**, so there is no recording block.
* **A new cut does ask with the new text**, which is the point. `cite.choose` would see a changed page extract on 5 stored pages (`e409d8`, `309480`, `158a5e`, `a0ba2c`, `bd7313`), with a mark gone and nothing else.

## The two shapes not yet ruled on

| Shape | Does the missing-text check name it? | Stored pages |
|---|---|---|
| A `<div>` with an `<h3>` and then loose text | Yes, the text as a paragraph | 25, with 33 places. The 22 I read lose no article text: keywords, citation boxes, authors, cookie notices |
| A heading in `<span class="heading">` | Yes, as text that may not be the article's | 34 lose such a span. On the 9 where one stands before article text, it is an advert, a person's name or role, or a line about the site on the 8 I read, and never a heading of the article |

On my made-up page the `<h3>` was kept and only the loose text was lost, where the PM saw both go. No page I read loses article text this way, so nothing was built.

## How it works

* **`page_notes.py`** is the one place that says what a note's mark is. The rule that tells a power from a note moved there from `page_formulas.py` unchanged.
* **Places are carried through trafilatura** by a character the page does not have, one for each kind of mark. It is taken out again afterwards, and that is how each mark's place is recorded: `ExtractedContent.removed_notes`, by kind, paragraph and offset.
* **The space** after a mark stays. One before it goes when a full stop or comma follows ("by law [7]. The next" becomes "by law. The next"). One is added when the mark alone kept two sentences apart ("law.3The" becomes "law. The").
* **The missing-text check** accepts a text with the mark or without it, and still names a word lost beside one.
* **A stored page cut again is read anew**, because `html-5` makes older text outdated.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `extraction-keeps-the-whole-argument` | First part done | Tests are the first commit, code the ones after it. The rest of the node is for a later session |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: changes hold by tests shown failing first, under a new extractor version | PASS for this part | `test_footnote_marks_and_headings.py` at its first commit, `3e5b108`, before any code → 44 failed, 6 passed. Now → 78 passed. The review's cases at `f540056`, before the fix → 15 failed, 60 passed. `HTML_RULES_VERSION` is `html-5` |
| ac2: the extraction-miss metric and extraction recall | NOT RUN | The PM's ruling 1 leaves it out of this part |
| ac3: v1-e09-t75's tests pass unedited | PASS | `test_formulas_and_raised_numbers.py` → all pass, and `git diff eca6785` shows no change in it |
| ac4: labels and numbers out and recorded, the author's numbers stay, no heading runs in | PASS | The same file: 24 marks that come out, 31 numbers that stay, headings, the record, the check. The PM's four made-up pages are among them |
| Node: `pytest packages/debate_core/tests -k extract` | PASS | That command, run on 4 workers → 445 passed. The node's other work is not built |

| Check | Result |
|---|---|
| Affected set, `--run --slow`, after the fix | Stopped by the 600-second bound at about 52% of its fast tests, with no failure. At `d13e4f3` it had reached 82%, with none either. Over 600 files are reached, because the root `conftest.py` imports `retrieval/extraction.py` through other modules, and other sessions kept the Mac busy (load 22 to 37) |
| By name, after the fix: the retrieval and architecture tests, the list script's, and the 31 integration and application files that name the extractor or its page modules | 2,846 passed |
| The changed file's tests and v1-e09-t75's, after the fix | 189 passed |
| 12 parts of the review's rule broken on purpose, one at a time | 12 caught. 3 were missed at first, and a case was added for each |
| 20 rules broken on purpose, one at a time | 20 caught. 4 were missed at first, because a second rule gave the same answer; their cases were changed or added |
| ruff, ruff format, pyright on the whole project, lint-imports, thin handlers, links, command blocks, docs descriptions, `validate_specs.py` | All pass |

Left to the pull request's CI: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, and, by agreement 10, what the stopped run did not reach: about 48% of the fast tests, less those run by name, and every slow test. No test over the extractor or its page modules is marked slow. No file in either was changed.

## Files changed

* **`debate_core/integrations`:** new `page_notes.py`, `page_places.py` and `page_headings.py`. `html_extractor.py`, `page_formulas.py`, `page_blocks.py`, `marks.py`, `document_marks.py` and `raised_numbers.py` use them. `page_markup.py` holds the small tree helpers that were in two files.
* **`debate_core/retrieval`:** `RemovedNote` and `NoteKind` in `extraction.py`, and new `passage_in_newer_text.py`, which says what a new cut of a stored card would set right.
* **`scripts/list_cards_missing_text.py`** and its test: the list's new section and line.
* **The spec:** the PM's rulings of 2026-12-28 and 2026-12-29, and three packages.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 82: 78 in `test_footnote_marks_and_headings.py`, 20 of them for the review, and 4 in `test_passage_in_newer_text.py`. One card was added to the list script's test | 0 | About 1 |

More than 25, because this is evidence text: 55 are single lines of a table, each a mark that must go or a number that must stay.

## Deviations from the spec

* **The missing-text check's word matching was put right for pages with many marks.** Two words between two marks were too few to be lined up, and one stored card (`f8ec55`) was told it lacked words it has.
* **Three cases were written together with their fix**, after the first commit of failing tests: the Springer address, the paragraph a note links back to, and the letter in "2024a, b". Each was then shown to fail with its rule taken away.

## Decisions and assumptions

* **A numbered entry of a reference list counts as a note**, so "[12]" that links to one comes out. This is 492 places on 8 pages.
* **A mark that is a word of its sentence stays**: after "in", "see" or "ref.", at a sentence's start, or in brackets with other words.
* **After an abbreviation nothing is clear**, so a plain mark there stays. The list of abbreviations is short and stands in `page_notes.py`. The sentence rule of `card.markup` has a longer one, but a change to that rule would then change extracted text under the same extractor version.
* **A link to a note the page does not have is unclear.** v1-e09-t75's tests keep such a number, and they pass unedited.

## Questions for the PM

**Answered by the PM on 2026-12-29.** 1 to 3 are in the spec as dated notes.

| Question | Answer |
|---|---|
| 1. Raised numbers with no link: 452 places on 13 pages, in 5 cards | Yes, later, in the rest of this task. Only where they rise in order from 1, and the page ends in a numbered list that has a note for each |
| 2. Links to a note the page does not have: 209 places on 6 pages, in 1 card | Yes, later, in the rest of this task. Only a raised or bracketed mark whose address names a note. That task may change v1-e09-t75's cases for this shape, and lists each one it changes |
| 3. A note's whole text in the sentence: 48 places on 4 pages, in 2 cards | No, both stay. No text inside a card is left out, and here the page shows the reader that text. The cards with one stay named on the coach's list |
| 4. Is "[12]" that links to a reference list a footnote's mark? | Yes, as built |
| 5. May this merge with `--partial`? | Yes, once this fix is reviewed and CI is green |

**One new question.**

6. **Should the script name the cards with a note's whole text itself?** I added the 2 by hand, so writing the list again leaves them out. *Recommendation:* yes, in the rest of this task. It does not hold up this merge.

## Operator follow-ups

None.

## Follow-up work

* **Some text is there twice, and was before this task:** 5 places on 2 pages (`64de0d` 4, `c95e8a` 1). A `<div>` that opens with loose text and a line break gives its last sentence again. For the rest of this task, or one of its own.
* **The rest of v1-e09-t21:** fast, favor_precision, the 250-character fallback, navigation paragraphs and `ac2`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial. This is the first part of the task, and the fault the review found at d13e4f3 is fixed. The Goal stays `InProgress` for the rest.

- **The fix holds.** The PM ran the pages that failed before, and 23 new ones, through the extractor. A plain number that is a word of its sentence stays: "killed 157 people", "$30", "24/7", "Sept. 11", "Fig. 3", "157 died." Raised and bracketed marks still come out.
- **Checked by the PM, joined with dev at 9ce3efa.** 13,823 tests passed: the extractor, retrieval, document, spec and architecture tests, and the application, command line and script tests that name the extractor or snapshots. Two failed, and both fail on the PM's test machine without this change. The pull request's `ci` covers the rest and must be green before the merge.
- **Six faults planted by the PM in the new rule, all caught.**
- **The three points to check are accepted:** the cases beyond the PM's examples, the corrected count (754 places on 28 pages), and the two cards added to the coach's list by hand.
- **Known, and left:** when a link to a note holds only the end of a number, as in "1,200" with only the "200" linked, that part still comes out. It touches what is before it, as the PM's rule says. No stored page is known to have it.
- **The question: yes.** The script names the cards with a note's whole text itself, in the rest of this task. It does not hold up this merge.
- **Order:** this merges before `v1-e09-t53`. The two conflict only in the opening docstring of `extraction.py`, and `v1-e09-t53` settles it.
