# Session report: v1-e09-t93-an-article-whose-words-run-together-is-read-with-its-spaces

| | |
|---|---|
| Task | `v1-e09-t93-an-article-whose-words-run-together-is-read-with-its-spaces` — An article whose words run together is read with its spaces, or is refused with a reason |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t93-an-article-whose-words-run-together-is-read-with-its-spaces.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t93-an-article-whose-words-run-together-is-read-with-its-spaces.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t93-an-article-whose-words-run-together-is-read-with-its-spaces` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**One stored article of 254 has the fault, and it now reads with its spaces.** It is the PDF `7575`. Its file holds no space at all, but the
places of its words show every one, so the rule for it is built. 14,047 spaces go in.

* **No other stored text changes.** The other 37 PDFs and all 214 web pages read the same to the letter, the 6 golden PDFs included.
* **The refusal is not built.** The spec says not to build it if the count finds no source that lacks its spaces, and it found none.
  [What I would build](#the-refusal-that-is-not-built) is below, for the day one turns up.
* **`7575` also reads better in two other ways, please look at them.** Six more of its footnotes are recognized and come out of the text, and one more
  power of ten is written with "^". Both follow from the spaces ([condition 6](#condition-6-footnotes-powers-and-broken-words)).
* **Saved cards don't move.** Nothing needs recording, and the layout version is now `pdf-layout-5`.

There are [two questions](#questions-for-the-pm). Neither holds up the merge.

## The free count

Every article stored on this Mac, counted once by its bytes: the dev and prod stores, the golden cards' articles and the second set's.

| Kind | Articles | With a passage of 200 characters and almost no spaces | Does the source have the spaces? |
|---|---|---|---|
| PDF | 38 | 1: `7575` | Yes, by position only |
| Web page or plain text | 216 | 0 | |

* **The article:** `7575` is how v1-e09-t53's report names it: the first four characters of its file's SHA-256, not the end of its id. It is snapshot
  `dev:01MAT9MV3F15BX6M9P7TFQMFY2`. It is in neither golden set.
* **"Almost no spaces"** is 10 or fewer in 200 characters, about a third of what English has. Addresses and dotted lines were taken out first.
* **How bad it was:** 143 such passages, the longest 1,326 characters. 3.2% of its text was spaces. The next lowest article of real length has about 11%.
* **Why it happened:** macOS wrote the file, and it sets the size of the type *after* it moves to each word. pypdf measures a gap against the size
  that was set before, so it saw gaps that were too small. On one page, swapping those two steps took pypdf from 62 spaces to 474, with the same letters.
* **Three other stored PDFs were written by the same macOS software** and read well: `6ca3`, `4280` and `e699`.

## The conditions

### Conditions 1 and 2: what counts as a space

A gap of **0.15 of the type size** or more, between two pieces of text on one line. Each piece's end is worked out from the widths in the
PDF's own font. No word list, guess or model is asked.

| Gap in `7575` | Parts of the type size |
|---|---|
| Widest inside a word, of 9,605 between two letters | 0.0415 |
| **What counts as a space** | **0.15** |
| After a comma in a formula | 0.2 |
| Narrowest between two words | 0.2479 |
| Widest between two words in a full line | 1.87 |

**No word was split wrongly, as far as I could find.** I looked for pairs that a dictionary has as one word, such as "a" and "vast", and read all six kinds it flagged: each is two words. The dictionary was only a check.

### Condition 3: what gains no space

| Left alone | How it is told |
|---|---|
| Letters set wide apart, a formula, a row of figures | The line has no word, or fewer words than other pieces. Signs and single letters aren't counted |
| A row of a table | A gap over 2 type sizes after the first word |
| Code | Its font gives every letter one width |
| A formula inside a sentence | No space beside a sign, between two single letters or figures, or after the point of ".5" |
| Chinese, Japanese, Thai, Lao, Burmese, Khmer | No space beside their letters |
| An address | It has no gap to read |

The ".5" rule came from the comparison: without it, `e699` would have gained two wrong spaces in a formula.

### Condition 4: the refusal that is not built

<a id="the-refusal-that-is-not-built"></a>No stored article would meet it, so there is no code, sentence or test for it. If one turns up, I recommend:

* **When:** more than half of the text is in pieces that hold 20 or more letters in a row. `7575` had 72.5% before. The next highest of the 254 has 2.2%,
  so half is far from both, and an article with one bad part is never refused whole.
* **Code:** `WORDS_RUN_TOGETHER`, decided when the article is read, before any model is asked.
* **Sentence for the coach:** "Most of this article's words run together with no spaces, so we can't cut a card from it."

### Condition 5: no other text changes

I read every article with the old code and the finished code and compared every field.

| Articles | Text | Anything else |
|---|---|---|
| 214 web pages | Same | Same |
| 2 plain texts (`01e2`, `fb76`) | Not read by an extractor, so nothing can change them | |
| 37 PDFs | Same | Only the version of the rules |
| `7575` | Changed | See condition 6 |

* **Golden cards:** the six from PDFs are `ld-007`, `ld-009`, `ld-018`, `pf-014`, `pf-018` and `pf-025`. All read the same. No snapshot was remade.
* **The stored copy of `7575` is not touched.** The next time someone uses the article, it is read again from its saved bytes into a new copy, as
  for every new version of the rules. That makes no request.
* **One dev card was cut from it.** It keeps its own copy, and it was UNVERIFIED before this task. The check for missing powers and formulas says the same about it as before.

### Condition 6: footnotes, powers and broken words

In the other 37 PDFs, every footnote, page number, raised number, broken word and joined letter is read as before. In `7575` three things differ:

| | Before | Now | Why |
|---|---|---|---|
| Lines taken out of the text | 108 | 122 | 14 more lines, all of six real footnotes (9, 13, 22, 23, 24 and 25). With no spaces the rule only said "may be a footnote" |
| Powers of ten written with "^" | 25 | 26 | One more is told from a note's number |
| Notes on a dash or hyphen at a line's end | 4 | 2 | Two dashes now have their space before them, so they are no longer a possible broken word. The other two notes are the same, and no hyphen was removed either time |

I read each: nothing came back into the text, and no body text was lost. The word list of v1-e09-t95 decides nothing about spaces.

## What is left unread

* **Seven lines on page 32 of `7575`** still run together. They stand among the proofs, and a formula leaves a hole wider than 2 type sizes in each, which looks like a table.
* **Six other spaces in `7575`:** two on its contents page, two around a "×" on page 12, and one each on pages 6 and 31.
* **A few of its page-32 and page-33 formulas** keep their gaps out of the text, as intended.
* **A PDF whose font states no widths, or gives every letter one width,** is not measured. It reads as pypdf reads it. Four stored PDFs are mostly so (`0363`, `33c7`, `4db8`, `8d9f`), and they have their spaces.
* **Web pages:** none has the fault, so nothing was built for them.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| words-keep-their-spaces | Done | The refusal is left out, as the spec says |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | [The free count](#the-free-count): 1 of 38 PDFs, 0 of 216 web pages; the PDF has its spaces by position |
| ac2 | PASS | `test_pdf_spaces.py`: 9 of its first 10 cases failed on the old code and all pass now. The tenth, code and Chinese, guards what must not change. For PDFs only: no page has the fault |
| ac3 | PASS, nothing to build | The criterion holds "if the count found one", and it found none |
| ac4 | PASS | `test_code_and_a_language_written_without_spaces_gain_none`, and the rows "an address", "a row of a table" and "a row of figures" |
| ac5 | PASS | [Condition 5](#condition-5-no-other-text-changes): only `7575` changes, and no snapshot was remade |
| Node: `-k "extract or pdf or html"` | PASS | 901 passed in 61 s, over the 63 files the filter reaches. The spec's own command was stopped at 115 s with nothing failed: it spends over a minute collecting 21,332 tests on a busy machine |

## Closing checks

| Check | Result |
|---|---|
| The affected set, once | 6011 passed in 409.86s (0:06:49); and its slow tests, 12 passed in 25 s. Exit 0 |
| The 17 PDF test files | 666 passed |
| `ruff format --check .`, `ruff check .` | Pass |
| `pyright`, whole project | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | Pass |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | Pass |
| Planted breaks | 20 of 20 caught. The first run caught 14 of 18, and I added a test or a row for each of the other four |
| Left to CI | `tests/smoke` and the CLI's `bucket_mode` tests |

Reading all 38 PDFs takes 13% longer: 69.7 s of processor time, against 61.7 s. `7575` takes 3.6 s, against 3.0 s.

## Files changed

* `integrations/pdf_spaces.py` (new): where a line lacks a space that its places show.
* `integrations/pdf_letter_widths.py` (new): how wide a piece of text is, by its font.
* `integrations/pdf_runs.py`: each run now says where it starts and ends.
* `integrations/pdf_extractor.py`: puts the spaces in, for the text and for the first page's title. The version is `pdf-layout-5`.
* `integrations/pdf_passage.py`: a card cut from run-together text is still compared with text that runs together.
* `tests/fixtures/extraction/build_pdf_fixtures.py`: can draw a PDF the way macOS does. The stored fixture PDFs are unchanged.
* `test_pdf_spaces.py` (new), and the version in `test_pdf_raised_numbers.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 12 cases, in 6 tests | 0 | 0.4 |

## Deviations from the spec

* **One file outside the spec's packages:** `tests/fixtures/extraction/build_pdf_fixtures.py`, which draws every made-up PDF the tests use.

## Decisions and assumptions

* **The rule runs on every PDF,** not only on one that looks run together. A first version waited for a sign of the fault. The pages showed that it wasn't needed, and it would have missed an article with only one bad page.
* **The dictionary** was used on this Mac to check the result. Nothing in the code reads it.

## Questions for the PM

1. **Is it right to leave the refusal unbuilt?** I recommend yes. The spec says so, and no stored article would meet it. The share, code and sentence above are ready if one does.
2. **May the seven lines on page 32 stay run together?** I recommend yes. Reading them would mean putting spaces beside holes as wide as a table's, and they are proofs that nobody is likely to cut.

## Operator follow-ups

None.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, complete at c34bf5a. The PM read the whole change. A space goes in only where the font's own widths and
the places of the words show a gap, and no word list or model is asked. Joined with today's dev (80a6e91, no clash), 12,163
tests of the extractors, the retrieval, the evidence code, the worker, the evals, the documents and the specs pass. One more
fails, on a file's read-only mode, and it fails on dev too in the PM's container. ruff, the import contracts and the spec
validation are clean. The PM planted 15 faults, and the tests catch 14. The one they miss: letter spacing that a page saves
and restores around a drawing. The code handles it, but no test holds it. The counts over the stored articles, and the reading
of the six footnotes that now come out of `7575`, are the session's. The PM could not repeat them.

Rulings:
1. **The refusal stays unbuilt:** yes. The spec says so, and no stored article would meet it. The share, code and sentence
   in this report are the starting point if one turns up. The coach approves the sentence then.
2. **The seven lines on page 32 stay as they are:** yes. Putting spaces into a table is the worse fault.
3. **The six footnotes and the power of ten in `7575`:** right. Both follow from rules already accepted.
4. **The test helper outside the spec's packages:** fine.

Known limit, accepted: two single letters side by side, as in "Was I a warden", stay together in a PDF with this fault. Before
this task all of its words did.
