# Session report: v1-e09-t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid

| | |
|---|---|
| Task | `v1-e09-t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid` — A power or a formula in a PDF is never lost or changed without a word |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid` |
| Session status | PARTIAL: built and tested. One part of ac3 needs the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**All four conditions held, so it is built.** A power in a PDF now reads `10^8`. A raised number the page does not settle, and a stacked
fraction, stay as they are and are named. This works for a card cut before this task too.

* **On the 38 stored PDFs** the new reader writes 52 powers and no note's number. Apart from those, no character changes.
* **Every older card keeps its verdict:** 203 of 203 in the dev store, and the one in the prod store.
* **Three stored cards are now named.** One of them, `CQX225`, says `108` for 10⁸ and reads right when cut again.
* **Golden cards:** none would change, and nothing in one would be named.
* **Open, for the PM:** the web's page says how many raised numbers and formulas there are, but not the words before them. ac3 asks for
  the words, and `v1-e09-t44` rules them out. See [the question](#question-for-the-pm). The phase stays `InProgress` for this alone.

## The study

Read only, with no request. The dev article store and the two golden folders hold **38 different PDFs**. The prod store has none. PDFs are
named here by the first four characters of their SHA-256.

I opened no held-out card, label or score. The PDFs behind `ld-007` and `pf-014` were read as pages, like the other 36.

### 1. The cause on pypdf 7.4.2

It still holds. Made-up PDFs, one per way of raising the "8" of 10⁸:

| How the page raises it | What our reader gives | Named |
|---|---|---|
| The pen moves up, smaller type | `108` | no |
| The font's own rise, smaller type | `108` | no |
| Either, with no smaller type | `108` | no |
| The pen moves up and a little to the right | `10 8` | no |
| A stacked fraction, 25 over 48 | `25 48` | no |
| An ordinal's `th`, a lowered number | `4th`, `CO2`, as they should be | |

* The spec's `10 8` came from the wider gap in its example, not from moving the pen. On exact widths pypdf 6.21.2 gives `108` too.
* **pypdf drops the font's rise altogether**, and it hides a move that comes with no change of type size. The new reader has to look for
  both itself.
* No stored PDF uses the font's own rise. It is built and tested on made-up PDFs only.

### 2. Raised numbers on the stored PDFs

I read every one that is not after a word or punctuation, and every one the rule writes or names.

| What it stands after | Written with `^` | Named | Left alone |
|---|---|---|---|
| 10 | 49 | 10 | 0 |
| Another number | 0 | 12 | 16 |
| A year, a day, a label, a price | 0 | 17 | 0 |
| Brackets around a sum | 3 | 8 | 1 |
| Other brackets | 0 | 14 | 24 |
| A symbol | 0 | 0 | 0 |
| One letter or a sign | 0 | 18 | 3 |
| A word or punctuation | 0 | 0 | 3,566 |
| **All** | **52** | **79** | **3,610** |

* **The 52 written are all powers.** 49 are powers of ten and three are squares of a sum. They are in 7575 (25), 6687 (21), bf48 (3),
  1395 (2) and e699 (1).
* **The 79 named** are 46 notes, 32 powers and one part of a stacked fraction.
* **The 44 left alone that are not after a word** are notes, or parts of tables and citations.
* Ordinals' endings, stars and daggers are not numbers, and are left alone: 415 of them.

### 3. The rule

A raised number is one whose line sits 0.12 to 0.85 of the type size above the text before it, in smaller type, or in the same type if it
touches that text and is at least 0.3 up.

* **Written with `^`** only when all of this holds:
  * It touches 10, a decimal, brackets around a sum, or a symbol.
  * It has a sign, as in `10^-6`, or it is a whole number from 2 up that cannot be one of the document's notes.
  * It can be a note when the notes do not count up in order, when a line on its page or the next opens with its number, or when it falls
    in the count of notes around it.
* **Left alone** when it goes on the document's count of notes, or stands after a word or punctuation. This is `v1-e09-t75`'s own rule.
* **Left as it is, and named,** in every other case after a number, a bracket, a symbol, a letter or a sign.

**Its two kinds of error, on all 38 PDFs:**

| Error | Count |
|---|---|
| A note written as a power | **0 of 52** |
| A power not written, but named | 32 of 84 |
| A power neither written nor named | 0 found |

The 32 are powers the page does not settle: seven `R²` in 1395 and two in e699; eleven in e699 whose font gives a raised 2 as `%`; four in caa6,
which numbers its notes out of order; five in 7575, where a note has the same number nearby; two sums in 1395; and one 10⁰ in 6687.

**One guard costs two of them.** A note's text can open the page after its number, so the rule looks there too. Without that, two more
10⁴ in 7575 would be written. I kept the guard, because a note written as a power must be 0.

### 4. Stacked formulas

There are **10, in 2 of the 38 PDFs**: seven in e699 and three in 7575.

* **By place alone they cannot be told apart.** Text over text beside other text matches about 14,600 places, most of them tables.
* **By their bar they can.** The rule asks for a drawn bar no more than an em wider than what is over and under it, both centred on it, and
  text beside it at its height. It is wrong **0 times** on the 38 PDFs. The nearest wrong one, an underlined list item, has a bar 5.7 ems too wide.
* **One of the ten has no bar:** a sum with its limits. The rule cannot see it.

So a stacked formula with a bar is named, and never written. One with no bar is not found.

### 5. The cards already cut

35 of the 203 cards in the dev store are cut from PDFs. The list is made with the finished check: see [the coach's list](#the-coachs-list).

### How the four conditions came out

| Condition | Result |
|---|---|
| (a) No note's number is written as a power | **Holds.** 0 of 52, read by hand |
| (b) Nothing but raised numbers changes | **Holds.** Reading a page this way gives the same text, byte for byte, on 38 of 38. [The finished reader](#the-finished-reader-on-the-stored-pdfs) was compared again |
| (c) What the page does not settle is left and named | **Holds.** 79 named, none guessed |
| (d) No choice the coach has not made | **Holds.** The sentences of `v1-e09-t75` are enough |

## The finished reader on the stored PDFs

The study used a trial of the rule. These figures are from the finished code.

| Check | Result |
|---|---|
| Whole texts, old rules against new | 38 of 38 the same but for 52 `^` and three spaces |
| Powers written, against the study's hand-read list | The same 52 |
| Raised numbers named | 78 of the study's 79. The other one is the top of a stacked fraction, and is now named as a formula |
| Stacked formulas named | 10 names, all right, for 8 of the 10 formulas |
| Headings, tables and underlined text named as a formula | 0 |

* **Two stacked formulas are not found,** both in 7575: the sum with its limits, which has no bar, and one short fraction whose bar
  is too wide for its letters as the finished rule reckons them.
* **The three spaces** follow a power that touches a letter or a `$`, as in `10^32 to`. This is `v1-e09-t75`'s own rule.
* **Reading a PDF takes about twice as long,** because each page is read a second time. The largest, 298 pages, went from 7.8 to 13.8
  seconds with four PDFs being read at once. A usual one goes from 0.2–1.4 to 0.5–2.5 seconds.

## The coach's list

It is at `~/.debate-intelligence/cards-missing-text-formulas-and-pdf-powers.md`. Only its owner can read it (mode 0600). The two older
lists beside it are untouched. It covers 203 cards: 16 lack text or may show it wrongly, 33 could not be checked, and 154 lack nothing.

**Three cards from PDFs are on it now, by the end of their ids:**

| Card | What is wrong | What to do |
|---|---|---|
| `CQX225` | `108` for 10⁸ | Cut it again. It then reads `10^8`, and `10^-6` and `10^-8` |
| `EHHFZN` | Eight raised numbers. One is a power, 10⁵⁴, which reads `1054`. The others are notes | **A new cut does not fix it.** Correct the `1054` by hand |
| `AJGAXQ` | Two `R²` and two stacked fractions | Correct it by hand. They cannot be written |

### Golden cards from PDFs

`ld-007`, `ld-009`, `ld-018`, `pf-014`, `pf-018` and `pf-025`. Their PDFs hold no number the new rule writes or names, so each one's
text would stay the same and nothing would be named. No golden snapshot or case was changed.

## Question for the PM

**Should the web's page also give the words before the number?** ac3 and your instruction ask for them "in `cut` and on the web's
page". `cut` gives them. The web gives the kind and the count, in `v1-e09-t75`'s own sentence.

* **Why I stopped there.** The page reads the cut job's record. `v1-e09-t44`'s accepted criterion says that record keeps "kinds and counts
  and never the words". Giving the words means keeping up to 60 characters of the article in it.
* **I recommend leaving it as it is,** and changing ac3 to say "with the words before them in `cut`, and by kind and count on the web's
  page". `v1-e09-t75` was accepted in that form. If you agree, this task can be set to `Succeeded` with no more code.
* **If you want the words there,** it is a small task of its own: change `v1-e09-t44`'s rule, keep the first opening in the record, and use
  the words `cut` already says, "The first comes after “…”".

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-power-or-formula-in-a-pdf-is-never-ch` | Done | `-k pdf` passes: 264 tests. The open part of ac3 is above |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with counts, the rule, its two kinds of error and what stays unclear, is ruled on | PASS | [The study](#the-study). You ruled in advance: build if four conditions hold. [They do](#how-the-four-conditions-came-out) |
| ac2: a power is written, and a note, an ordinal and a lowered number are not, for both ways of raising, under a new version | PASS | `test_pdf_raised_numbers.py`, 72 tests, each kind both by a move and by the font's rise. Shown failing first. The version is `pdf-layout-2` |
| ac3: an unclear number and a formula are named with the words before them in `cut`, also for an older snapshot | PASS | The same file for the check, on text written as the older reader left it. `test_cut_command.py` for `cut`. Shown failing first |
| ac3: the same on the web's page | **FAIL in one part** | Named by kind and count, in `test_cut_page_words.py` and the job record's contract. **The words before them are not given:** [the question](#question-for-the-pm) |
| ac4: no note became a power, every older card verifies, the coach has the list | PASS | 0 of 52, read by hand. 203 of 203 dev verdicts and 1 of 1 prod unchanged. [The list](#the-coachs-list) |
| Node: `pytest packages/debate_core/tests -k pdf` | PASS | 264 passed |

### Shown failing first

The tests are in a commit of their own, `a71a18e`, before the code. **43 failed** on the old code: the powers, the names, the stacked
fraction, the version, the words of `cut` and the web, the job's record and the coach's list. The rows for a note, an ordinal and a
lowered number passed before and after, as they should: they guard against writing too much.

I then switched off or changed 25 parts of the code, one at a time. Eleven were not noticed at first, so each got a row of its own. Now all
25 are caught.

### Checks

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow` | 422 test files: **14,392 passed, 2 failed**. The slow tests were stopped by the 600-second limit. All of it is settled [below](#what-the-affected-set-found) |
| `ruff check`, `ruff format --check` | Clean |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | Pass |

#### What the affected set found

It ran once, on `70487c3`. The Mac was busy with other sessions.

* **One failure was mine.** `test_card_mapping.py` allows arithmetic on a card's offsets in one module only. It read the length of a drawn
  bar, `bar.stop - bar.start`, as such arithmetic. I renamed the bar's ends in `e1d028e`, and left the check alone.
* **The other was the busy machine.** `test_author_sources.py` gives one test 5 seconds. It passes when run without that load.
* **After the rename** I ran both of those files, the PDF tests, `ruff`, `pyright` and `lint-imports` again: all pass. I did not run the whole
  affected set a second time.
* **The slow tests** were run again by themselves on `e1d028e`, with CI's own `scripts/ci_slow_tests.py`: 84 passed.

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, 595 tests in 62 files. I changed no file in either.

## Files changed

* **`debate_core/integrations`, new for PDFs:** `pdf_runs.py` finds each piece of text with its place, size and rise, and the drawn bars.
  `pdf_raised_numbers.py` holds the rule. `pdf_stacked_formulas.py` finds a fraction by its bar. `pdf_passage.py` checks a card against
  its stored PDF.
* **`debate_core/integrations`, moved out of the web page's modules** so that both use one set: `raised_numbers.py`, `marks.py` and
  `document_marks.py`. The move is a commit of its own, `d1968d3`.
* **`pdf_extractor.py`:** writes the powers, under `pdf-layout-2`.
* **`page_blocks.py`, `page_formulas.py`, `cut_jobs/__init__.py`, `retrieval/passage_check.py`:** a card from a PDF can have named
  numbers and still say that the rest was not compared.
* **`card_notes.py`, `page_words.py`:** say both, in sentences the coach has already approved. The CLI's README describes it.
* **`scripts/list_cards_missing_text.py`:** lists a card from a PDF by its number.
* **Tests:** the new file, rows in three others, the job store's contract, and the small writer of made-up PDFs.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 76: 72 in the new file, 2 for the job's record, 1 for `cut`, 1 for the web's words. The coach's list has a seventh card in an older test | 0 | about 3 |

More than 25, because this is evidence text: each rule that keeps a note from being written as a power has a row of its own, most of them for
both ways of raising a number.

## Deviations from the spec

1. **The web's page does not give the words before the number.** See [the question](#question-for-the-pm).
2. **The study was not sent for a ruling first.** You gave the ruling in advance.
3. **Two places are outside the stated packages:** `debate_core.testing.contracts`, one row for the job's record, and
   `tests/fixtures/extraction`, whose writer had to raise a number. The PDFs it already made are the same, byte for byte.

## Decisions and assumptions

* **A number drawn away from its line is never written,** only left alone or named. So is one with a gap before it, `10 8`.
* **Only 10, a decimal, a sum in brackets or a symbol can take a power.** After any other whole number it is named, as in `v1-e09-t75`.
* **A stored snapshot never changes.** The next cut from an older PDF makes a new snapshot from the stored file.
* **If reading a page in pieces ever changed its text, the old way is used** for that page. That happened on none of the 38.
* **No stored PDF uses the font's own rise,** so that part rests on made-up PDFs alone.

## Operator follow-ups

None before the merge. After it, once the coach has the new build: cut `CQX225` again, and correct `EHHFZN` and `AJGAXQ` by hand.

## Follow-up work

* **`v1-e09-t53`** (footnotes, page headers, lost spaces) can use `pdf_runs.py`, which gives each piece's size and place. Nothing of it was
  touched here.
* **A formula with no bar** in a PDF, such as a sum with its limits, is still not found. There is one in the 38 PDFs, so I suggest no
  task yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete.

* **What I checked:** I read the whole change and ran 16,095 tests on this branch joined with today's dev. All passed but one, which fails in my container on dev too. I planted faults in the code, and the tests caught each one.
* **PDFs from outside the project:** I read 106 public sample PDFs with dev's reader and with this one. None newly failed. One changed, and only by its `^` signs; I read a dozen of them, and all are powers. No other character differs.
* **Reading time:** a cut from a PDF now reads the file for its text and again for the check of its numbers, and each reading takes about twice what one took. So the reading in one cut is about four times what it was, not two. That fits the cut worker: a job may start an article up to minute 8 and call a model up to minute 14, of 15. The largest stored PDF would add well under a minute. A usual one adds a few seconds.
* **A stored PDF renews itself.** The new version number makes the next cut read the stored file again. So a PDF stored with split words (`v1-e41-t45`) no longer keeps them for up to seven days after the worker's deploy.

**Ruling on the question:** the web's page keeps the kind and the count, without the words. A cut job's record holds no word of an article, and `v1-e09-t75` was accepted in that form. ac3 is changed to say so in the commit that holds this review, and the Goal is set to `Succeeded` there. ac3's second row above therefore passes.

**Left to the pull request's CI:** `tests/smoke` and `bucket_mode`. It must be green before the merge.
