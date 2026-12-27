# Session report: v1-e09-t75-a-formula-or-raised-number-is-never-lost-or-changed-unsaid

| | |
|---|---|
| Task | `v1-e09-t75-a-formula-or-raised-number-is-never-lost-or-changed-unsaid` — A formula or a raised number on a web page is never lost or changed without a word |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t75-a-formula-or-raised-number-is-never-lost-or-changed-unsaid.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t75-a-formula-or-raised-number-is-never-lost-or-changed-unsaid.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t75-a-formula-or-raised-number-is-never-lost-or-changed-unsaid` |
| Session status | COMPLETE |

## Summary

**All of it is built.** A formula or a power on a web page now reads in its place, as `1.07^10`. One that a single line cannot say is
named by the check with the words before it, and so is one an older snapshot lost or changed. The warning shows in `cut` and on the
web's page, and the coach's list has every such card.

* **The coach's card:** its page draws formulas with MathJax on the server, a kind not on the PM's list. The formula is there only as a
  label for screen readers. The check now names it, and a new cut reads `1.07^10`.
* **Stored cards that warn:** 11 before, 13 after, of 168 cut from web pages in the dev store. Both new ones are real faults.
* **Golden cards:** none warns, before or after, and none changes.
* **No footnote is written as a power** on any stored page. I read all 46 numbers that are.
* **Look at first:** the [four questions](#questions-for-the-pm). One is that the third card the PM saw is a PDF, which this task does
  not reach.

## What the real pages hold

The dev store has 206 web pages and the golden set 42. Read only, with no request.

**The coach's card** is `01MATEP07REC5QZCJNA1S17B85`, on the snapshot ending `364GXS`. The page's formula is
`span.mjpage > span.mjx-chtml > span.mjx-math`, with the TeX in `aria-label` and the drawn characters hidden from screen readers.
The library dropped all of it, and the old check found nothing missing.

| Markup | Dev pages | Golden pages |
|---|---|---|
| KaTeX | 1 page, 239 formulas | 0 |
| MathML with its TeX | 5 pages, 63 formulas | 0 |
| **MathJax drawn by the site, TeX in a label** (new) | 1 page, 10 formulas | 0 |
| TeX typed into the page | 1 page, 10 formulas | 0 |
| Raised text (`sup`): notes, ordinals and powers | 50 pages | 6 pages |
| Raised numbers that are powers | 38 | 8, all on one page |
| MathJax 2 or 3 as a browser draws it, TeX in a script, a picture of a formula | 0 | 0 |

The last row is on no stored page, but the PM named those kinds, so each is built and tested.

**What is lost or changed,** over whole stored texts and not only the cards:

| | Pages | Formulas | Raised numbers |
|---|---|---|---|
| Dev, as stored | 9 | 58 | 42 |
| Dev, extracted again under the new rules | 5 | 33 | 4 |
| Golden, as stored | 1 | 0 | 8 |
| Golden, extracted again | 0 | 0 | 0 |

* **The 33 formulas** cannot be said on one line: sums, stacked fractions, expected values. Each is still on the page as its own TeX.
  See [question 1](#questions-for-the-pm).
* **The 4 raised numbers** are unclear: a lone letter such as `R²` or `W m⁻²`. They stay as they were, and are named.
* **After a closing bracket:** one on the stored pages, `(0.99)^1000`, and the page says it is a power. None was unclear.

**The PM's made-up pages** gave what the PM found, the same with both sets of libraries, except that MathJax 2 came out as `104` and was
not dropped. Two more tags cut a sentence when empty: `q`, and `code`. So did a link or span holding only a picture.

## Before and after

| | Dev | Golden |
|---|---|---|
| Web pages whose text changes under the new rules | 12 of 206 | 1 of 42 (`cy-003`) |
| Cards from web pages | 168 | 42 |
| Cards that warn, before | 11 | 0 |
| Cards that warn, after | 13 | 0 |
| Cards the check could not compare, before and after | 1 | 0 |

* **The two new warnings** are `…S17B85` (1 formula) and `…K12A16` on the page ending `VMDGGP` (15 raised numbers, such as `104`).
  Every other card's findings are the same.
* **Golden `cy-003`** has eight powers on its page, all outside its card. The card's passage is word for word the same under the new
  rules, so there was nothing to stop for. Its snapshot is not touched.
* **The changed text:** 82 places on the 13 pages. I read them: formulas, powers, and text that an empty tag had cut off. One page
  gains section headings that way.
* **Older cards:** the verifier gives all 203 cards in the dev store the verdict they had, 89 verified and 114 unverified.
* **Libraries:** the counts for the cards are the same with trafilatura 2.3.1 and lxml 6.1.3 (this repository's) and with 2.4.0 and
  6.2.1 (the coach's Mac). On 4 dev pages the two versions differ in other text, as they did before.
* **Time:** 20.8 seconds of processor time for all 248 pages, against 18.4. The slowest page takes 0.5 seconds.

## What was built

| Part | Where | What it does |
|---|---|---|
| A formula in plain characters | [`formula_text.py`](../../packages/debate_core/src/debate_core/integrations/formula_text.py) | Turns TeX or MathML into one line, or says that it cannot. It refuses anything that could be read two ways, such as `10^45` |
| Finding them | [`page_formulas.py`](../../packages/debate_core/src/debate_core/integrations/page_formulas.py) | Finds each formula once, whatever copies the page has, and tells a power from a note |
| The extractor | [`html_extractor.py`](../../packages/debate_core/src/debate_core/integrations/html_extractor.py) | Writes them into a copy of the page before the library reads it, and drops empty tags. The version is `html-3` |
| The check | [`page_blocks.py`](../../packages/debate_core/src/debate_core/integrations/page_blocks.py) | Reads the stored page itself, so an older snapshot is checked the same way. `10⁴`, `\(10^4\)` and `10^4` count as the same formula |
| The warnings | [`card_notes.py`](../../packages/debate_cli/src/debate_cli/presenters/card_notes.py), [`page_words.py`](../../packages/debate_core/src/debate_core/application/cut_jobs/page_words.py) | `cut` gives the words before the first one. The web's page gives counts, as it does for other text |
| The coach's list | [`list_cards_missing_text.py`](../../scripts/list_cards_missing_text.py) | Has a line for formulas and raised numbers |

**How a power is told from a note.** A link, a note's class or a note's address makes it a note. An unmarked number is a note when it goes
on the page's own count of notes. After a year, a price, a lone letter, or words in brackets it is unclear: unchanged, and named.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-formula-or-raised-number-is-never-los` | Done | 108 passed in 22 s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each markup reads in its place, `^`, new version | PASS | `test_formulas_and_raised_numbers.py`: ten markups in one sentence, a formula on its own line, and powers after a number, a bracket and a symbol. [Shown failing first](#shown-failing-first). Version `html-3` |
| ac2: one that cannot be written, or an older snapshot lost or changed, is named; `cut` and the web's page say so | PASS | The same file for the check, `test_cut_command.py` for `cut`, `test_cut_page_words.py` for the web. Shown failing first |
| ac3: notes, ordinals and lowered numbers unchanged; an empty tag loses and splits nothing | PASS | The same file. The empty tag was shown failing first; the rest passed before and still do |
| ac4: counts, the coach's markup, footnotes, older cards, the list | PASS | [What the real pages hold](#what-the-real-pages-hold) and [Before and after](#before-and-after). No footnote is written as a power. 203 of 203 verdicts unchanged. The list is at `~/.debate-intelligence/cards-missing-text-and-formulas.md` |
| Node: `uv run pytest packages/debate_core/tests -k "formula or set_off_text or page_blocks"` | PASS | 108 passed in 22 s |

### Shown failing first

I wrote the code before the tests, so I ran the tests against the old code: the five changed files were put back as they were at
`f3a2eed`, with the new kinds of missing text and the formula reader left in. **37 failed and 49 passed.** Each failed for the fault it
names: the formula gone, `104`, `1.058`, a sentence cut at the empty tag, nothing named, no words for the web. The ones that passed are
those that must not change: notes, ordinals, lowered numbers, a formula already there as code, and the formula reader's own.

**Deliberate breaks:** I made eight in the new code, and each fails at least one test. They are: ten not a power, a marked note read as
unmarked, the count of notes ignored, no price rule, any bracket a sum, a letter a power, the extractor not writing, and (in the run
above) the check not naming.

## Checks

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 13,060 passed in 383 s, then 45 slow tests passed in 49 s |
| The new test file, run again by name after that run, with one row added (a power after a symbol) | 58 passed |
| The tests for this work with trafilatura 2.4.0 and lxml 6.2.1 | 193 passed; the final new file, 58 passed |
| `ruff check` and `ruff format --check` | Pass |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 contracts kept |
| `scripts/check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |
| `uv run scripts/validate_specs.py` | OK: 839 files, 42 epics, 774 tasks |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I changed no file in either |

## Files changed

* **`debate_core/integrations`, `retrieval`:** the extractor, the check and the two new kinds of missing text.
* **`debate_core/application/cut_jobs/page_words.py`:** the web page's sentence.
* **`debate_cli`:** the `Left out` row and its paragraph in the README.
* **`scripts/list_cards_missing_text.py`:** the list's new line.
* **Tests:** one new file, and rows in five others.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 62: 58 in the new file, 3 for the web page's words, 1 for a long page. Rows were also added inside three older tests | 0 | about 2 |

More than 25, because the rows are the PM's own cases: ten markups, the powers and notes, and the empty tags. They are eight test
functions. Each names something no older test covers, and they guard evidence text.

## Deviations from the spec

1. **`page_words.py` is outside the stated packages.** It is in `debate_core.application`. The spec wants the warning on the web's page,
   and that file writes its words: a kind it did not know stopped the page with an error. `passage_check.py` in `debate_core.retrieval`
   holds the kinds, so it changed too. Nothing in `debate_api` did.
2. **Tests were shown failing against the old code, not written before the new.** See [above](#shown-failing-first).

## Decisions and assumptions

* **A formula one line cannot say keeps its TeX** when the page has it as TeX, as today. It is the page's own code, so it is neither a guess nor
  a word of ours. The check names it. With no TeX it is left out and named.
* **A space follows a power that a letter or digit touches.** `10⁴` with note 5 after it reads `10^4 5`, because `10^45` is another
  number.
* **A label in English words** ("ten to the fourth") is not turned into a formula. That would be a guess.

## Questions for the PM

1. **Should the check name a formula that the card has only as TeX code?** It does now. *Recommendation: yes.* A debater cannot read
   `\frac{…}` aloud. No stored card warns for this today.
2. **Should a squared or cubed unit after a word, such as `km²` read as `km2`, be left alone?** It is, and nothing is said. *Recommendation:
   yes.* It is common and does not change a sum, so naming it would teach people to skip the warning.
3. **Should a PDF's powers be a new task?** The third card the PM saw, `…CQX225`, has `10⁸` as `108`, and its source is a PDF. This task
   covers web pages only, and the check says a PDF "could not be checked". *Recommendation: yes*, a task for the PDF reader, which can see that a
   character is raised and small.
4. **Should the coach cut the two cards again?** They are the two with a `Left out or may be wrong` line in the list. *Recommendation:
   yes, both.* It costs about $0.07 a card. The other 11 cards were on the first list.

## Operator follow-ups

* **The two cards to cut again** are in `~/.debate-intelligence/cards-missing-text-and-formulas.md`, readable by its owner only. The
  list of 2026-12-25 beside it is not changed.
* **Merge with `v1-e41-t43`:** `uv.lock` is not touched here. The tests for this work pass with both sets of versions.

## Follow-up work

* A power in a PDF, as in question 3.
* Formulas drawn as pictures with no words, or by a script after the page loads with no TeX left in it, cannot be read. The check names
  one it can recognise.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
