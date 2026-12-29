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
Over the 214 different web pages stored on this Mac, 2,930 marks come out of 48 pages and 20 headings get their own line on 2. No page loses a word of its article.
No stored snapshot, golden file or verdict changes, and no recorded request to `card.select` or `cite.choose` changes, so there is nothing to record.

**For the PM to look at first:** 745 marks on 27 pages stay in the text. Most are unclear, and three kinds of them need a ruling: [Questions for the PM](#questions-for-the-pm).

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
| Marks taken out | 0 | 2,930 on 48 pages: 2,420 numbers, 509 labels, 1 letter |
| Marks left | 3,581 places on 60 pages | 745 places on 27 pages |
| Headings put on their own line | 0 | 20 on 2 pages |
| Any other change of text | | One stray "•", on `d15702` |

**The one other change.** On `d15702` the text had a paragraph that was only "•", where trafilatura had dropped a list item and v1-e09-t44's step had put its words back. With the mark gone trafilatura keeps the item
itself. Every word is there, and the empty bullet is not.

**I read all 2,605 marks that came out of pages behind no held-out card, each with the words around it.** Reading them, and counting what was left, found two faults. Both are closed with a test:

* A mark in brackets inside other brackets left a hole: "Quell ([7], p. 16)" became "Quell (, p. 16)". It stays now.
* Six pages kept 415 marks that plainly lead to a note. On two, from Springer and Nature, `ref-CR17` was not read as a note's address. On the other four a paragraph that a note links back to was taken for a note.

**What stays, 745 places on 27 pages:**

| Why | Places | Pages | Places in cards | Cards |
|---|---|---|---|---|
| A raised number with no link, and nothing names it. 282 are on `a2ff67` | 452 | 13 | 22 | 5 |
| Its link leads to a note the page does not have, or to another page | 209 | 6 | 2 | 1 |
| Its whole note stands beside it in the sentence | 48 | 4 | 6 | 2 |
| It is a word of its sentence ("set out in [7]", "(ref. 7)", "(Quell, [7], p. 16)") | 32 | 5 | 2 | 1 |
| Other | 4 | 3 | 1 | 1 |

Years, figures, sections and page numbers that are links also stay, and are not counted here: one book's index has 700 such links.

**Bold lines left as unclear: 5 on 4 pages.** Two are a publisher's sentence about itself, one is a library's catalogue line, and two are on a page behind a held-out card. `a2ff67` also has 3 sub-headings that are
not bold, which stay as they are.

**The golden articles, beside the set.** 6 of the 42 change, by marks alone: `ld-101` 63, `ld-104` 78, `ld-105` 13, `ld-106` 8, `policy-015` 27, and 144 on one held-out page. No golden snapshot, label or version changes.

**Stored cards.** All 204 keep their verdict and its reasons: 90 verified and 114 unverified. The missing-text check says of all 169 web cards what it said before.

**The coach's list** is at `~/.debate-intelligence/cards-with-footnote-marks-and-run-in-headings.md`, beside the three earlier lists and readable by its owner only. **49 cards are worth cutting again** (346 marks in 46 cards,
and 4 headings in 4), and 44 of them lack nothing else.

**Time.** Extracting all 268 stored copies took 16.8 s of processor time before, and 20 to 25 s after, with other sessions busy on the Mac.

## The model's requests

* **`card.select` and `card.markup`:** the 27 dev golden cards were replayed with the model off, under dev's code and this branch's. All 54 requests find their recorded answers, and the committed report reproduces.
* **`cite.choose` 1.1.0:** the 20 dev golden cards and the 13 cards of the second set were replayed under both. Reports and details are identical.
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
| ac1: changes hold by tests shown failing first, under a new extractor version | PASS for this part | `test_footnote_marks_and_headings.py` at its first commit, `3e5b108`, before any code → 44 failed, 6 passed. Now → 58 passed. `HTML_RULES_VERSION` is `html-5` |
| ac2: the extraction-miss metric and extraction recall | NOT RUN | The PM's ruling 1 leaves it out of this part |
| ac3: v1-e09-t75's tests pass unedited | PASS | `test_formulas_and_raised_numbers.py` → all pass, and `git diff eca6785` shows no change in it |
| ac4: labels and numbers out and recorded, the author's numbers stay, no heading runs in | PASS | The same file: 20 marks that come out, 18 numbers that stay, headings, the record, the check. The PM's four made-up pages are among them |
| Node: `pytest packages/debate_core/tests -k extract` | PASS | That command, run on 4 workers → 425 passed. The node's other work is not built |

| Check | Result |
|---|---|
| Affected set, `--run --slow` | Stopped by the 600-second bound at about 82% of its fast tests, with no failure. 630 files are reached, because the root `conftest.py` imports `retrieval/extraction.py` through other modules, and other sessions kept the Mac busy (load 22) |
| The retrieval, architecture, t75 and list-script tests, by name | 1,469 passed |
| 20 rules broken on purpose, one at a time | 20 caught. 4 were missed at first, because a second rule gave the same answer; their cases were changed or added |
| ruff, ruff format, pyright on the whole project, lint-imports, thin handlers, links, command blocks, docs descriptions, `validate_specs.py` | All pass |

Left to the pull request's CI: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, and, by agreement 10, what the stopped run did not reach: about 18% of the fast tests and every slow test. No test over the extractor or its page modules is marked slow. No file in either was changed.

## Files changed

* **`debate_core/integrations`:** new `page_notes.py`, `page_places.py` and `page_headings.py`. `html_extractor.py`, `page_formulas.py`, `page_blocks.py`, `marks.py`, `document_marks.py` and `raised_numbers.py` use them. `page_markup.py` holds the small tree helpers that were in two files.
* **`debate_core/retrieval`:** `RemovedNote` and `NoteKind` in `extraction.py`, and new `passage_in_newer_text.py`, which says what a new cut of a stored card would set right.
* **`scripts/list_cards_missing_text.py`** and its test: the list's new section and line.
* **The spec:** the PM's rulings of 2026-12-28 and three packages.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 62: 58 in `test_footnote_marks_and_headings.py`, 4 in `test_passage_in_newer_text.py`. One card was added to the list script's test | 0 | About 1 |

More than 25, because this is evidence text: 38 are single lines of a table, each a mark that must go or a number that must stay.

## Deviations from the spec

* **The missing-text check's word matching was put right for pages with many marks.** Two words between two marks were too few to be lined up, and one stored card (`f8ec55`) was told it lacked words it has.
* **Three cases were written together with their fix**, after the first commit of failing tests: the Springer address, the paragraph a note links back to, and the letter in "2024a, b". Each was then shown to fail with its rule taken away.

## Decisions and assumptions

* **A numbered entry of a reference list counts as a note**, so "[12]" that links to one comes out. This is 492 places on 8 pages.
* **A mark that is a word of its sentence stays**: after "in", "see" or "ref.", at a sentence's start, or in brackets with other words.
* **A link to a note the page does not have is unclear.** v1-e09-t75's tests keep such a number, and they pass unedited.

## Questions for the PM

1. **Raised numbers with no link: 452 places on 13 pages, in 5 cards.** *Recommendation:* a later task takes them out where they rise in order from 1 on a page that also ends in a numbered list of notes. `a2ff67` alone has 282.
2. **Links to a note the page does not have: 209 places on 6 pages, in 1 card.** *Recommendation:* take one out when its address itself names a note (`notes.html#note-4`). That needs the PM's word, because it changes tests of v1-e09-t75.
3. **A note whose whole text stands in the sentence: 48 places on 4 pages, in 2 cards.** I left the number and the text, because without the number the note reads as the author's own words. *Recommendation:* take both out together, in a later task.
4. **Is "[12]" that links to a reference list a footnote's mark?** *Recommendation:* yes, as built. A reader sees the same noise.
5. **May this merge with `--partial` once CI is green?** *Recommendation:* yes.

## Operator follow-ups

None.

## Follow-up work

* **Some text is there twice, and was before this task:** 5 places on 2 pages (`64de0d` 4, `c95e8a` 1). A `<div>` that opens with loose text and a line break gives its last sentence again. For the rest of this task, or one of its own.
* **The rest of v1-e09-t21:** fast, favor_precision, the 250-character fallback, navigation paragraphs and `ac2`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
