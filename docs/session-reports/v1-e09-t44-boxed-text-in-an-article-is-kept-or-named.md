# Session report: v1-e09-t44-boxed-text-in-an-article-is-kept-or-named

| | |
|---|---|
| Task | `v1-e09-t44-boxed-text-in-an-article-is-kept-or-named` — Text inside an article is never dropped without a word: boxes, sidebars and epigraphs are kept or named |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t44-boxed-text-in-an-article-is-kept-or-named.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t44-boxed-text-in-an-article-is-kept-or-named.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t44-boxed-text-in-an-article-is-kept-or-named` |
| Session status | COMPLETE |

## Summary

**All of it is built.** A new cut keeps boxed and set-off text in its place, compares each card with its page, and says in plain words
when the card leaves something out. Charlie ran the [list of cards already cut](#operator-follow-ups) on 2026-12-25, which was the last
open point, so every criterion passes and the Goal is `Succeeded`.

* **The boxed story is back.** On the stored ar5iv page all nine boxes come back, in place, with no piece lacking.
* **On the 126 web cards in the dev store,** 10 gain what they lacked, 22 blocks in all. I read all 22: none is an ad, a
  related link or navigation. One more card lacks two list items; the check names them. Nothing is missing unnamed.
* **The golden cards do not change.** None of their 32 web pages gains or loses a word.
* **Older cards still verify.** All 147 stored cards get the verdict they had.
* **The last round** is under [After the sync with `v1-e09-t42`](#after-the-sync-with-v1-e09-t42).

The proposal the PM ruled on is [below](#the-proposal-the-specs-five-questions), as it was written, with two counts corrected.

## The PM's ruling, 2026-12-25

GO on all six questions. The spec carries them under "What was ruled". In short:

1. Keep trafilatura, put back what it dropped, add the separate check. An unclear block is named, never put in.
2. A recent page may be extracted again from its stored bytes: no request, a new snapshot, the old one untouched.
3. The check is a warning. It leaves the card's status alone and stays out of the Word file.
4. `debate_workers` is in; `debate_api` is out. The web's part here is the job record, with kinds and counts only.
5. ac4 also covers the 126 dev cards.
6. Footnotes and running lines in PDFs are a new task.

## What was built

| Part | Where | What it does |
|---|---|---|
| Putting text back | [`page_blocks.py`](../../packages/debate_core/src/debate_core/integrations/page_blocks.py), called by `html_extractor.py` | Lines the page up with what trafilatura kept, and puts back a dropped block that is the article's and stands among its paragraphs. The version is now `html-2` |
| The check | `PageTextPassageCheck` in the same file, behind a [port](../../packages/debate_core/src/debate_core/application/ports/passage_check.py) | Reads the stored page's bytes itself and names, by kind and length, what the passage goes past. Says "could not be checked" for a PDF, pasted text, or a page that does not match |
| Newer rules on a stored page | `article_service.py` | A recent page made with older rules is extracted again from its stored bytes. If the bytes are missing, or the new rules refuse the page, today's snapshot is the answer and the reason says so |
| The job record | `cut_jobs/record.py` and the DynamoDB store | Keeps the kinds and counts for a job that made a card. A record without them still reads |
| The warning | `card_service.py`, `cut_presenter.py` | Each cut runs the check once. The terminal has a `Left out` or a `Not checked` row; `--json` has `passage_check`, with counts only |
| The coach's list | [`list_cards_missing_text.py`](../../scripts/list_cards_missing_text.py) | Runs the check over a store, reading only. Refuses to write inside a repository, and prints only counts |

A block judged unclear is never put in. The check names it, so a person decides. The same goes for a box at the end of one part
of a page, where a site usually sets its strip of other stories.

## Measured on the built version

Offline, on copies or reading only. Counts only, taken again on the final build of 2026-12-25.

| | Golden and kritik cards | Dev store |
|---|---|---|
| Web pages read | 32 | 158 |
| The old rules give the stored text again | 32 | 153, and all 158 with the libraries the installed CLI has |
| Pages that gain text | 0 | 25, with 613 blocks |
| Paragraphs changed, moved or repeated | 0 | 0 |
| Web cards | 32 | 126 |
| Cards that gain text inside their range | 0 | 10, with 22 blocks |
| Cards still lacking text, all named | 0 | 1, with 2 list items (211 characters) |
| Cards the check could not compare | 0 | 0 |

* **Extraction miss is unchanged on every golden card,** because no golden page's text changes. Saved evaluation pages were not
  touched. The two other kritik cards were saved as plain text, so these rules do not apply to them.
* **Read by hand:** the 22 blocks put inside a card, and everything the check left unnamed inside one. The 22 are headings, the
  boxed story, epigraphs, post text and signatures, list leads and a pull quote. The unnamed text is captions, related links,
  sign-up lines, repeated quotes and a keyword line.
* **The blocks outside any card's range** were read later, and **the 5 dev pages** are explained:
  [after the PM's first reading](#after-the-pms-first-reading).
* **Older cards:** 69 verified and 78 unverified before, and the same 69 and 78 now.
* **Time to read a page and line it up:** about 0.02 seconds, and 0.14 on the slowest.

**It cannot see** text inside pictures or embedded frames, text a page hides until its reader clicks, or a formula's symbols.

## The cause on the page where it was seen

The page is in the dev store with its raw bytes, fetched 2026-12-23. Two cards were cut from it; one is affected.
Extracting the bytes again gives exactly the stored text, with the libraries that made it and with this branch's.

The affected card is 14,194 characters. Between its first and last words the page also has:

| On the page, not in the snapshot | Characters | Why it was dropped |
|---|---|---|
| A boxed story and its title | 2,467 | It is drawn inside an SVG picture, which trafilatura never reads |
| Two epigraphs | 193 | They are in `figure` elements, which trafilatura deletes |
| A figure's caption | 327 | trafilatura never reads captions, even with `figure` let through |

Letting `figure` through brought both epigraphs back. Letting `svg` through did not bring the story back, because nothing
reads text inside one. So no change of settings fixes this page.

**The same loss has four more causes on other pages:**

| Cause | What is lost | Cards |
|---|---|---|
| trafilatura finds too little and falls back to a path that reads only paragraphs, quotes and code. Our own fallback flag does not see it. It happened on 32 of 192 pages | Every section heading, and some lists | 7 |
| It deletes elements by words in their class name, such as "embed" or "share-" | Quotes, and captions some sites mark that way | 1, and captions on 3 |
| It deletes a paragraph that is mostly links | Whole ordinary sentences, on 4 stored papers | 0 so far |
| **Our own code** keeps a block only when no other block is inside it | The opening words of a list item that has a list inside it | 1 |

## How often it happens

**Method.** A scratch script, offline, read each stored page's visible text in order, lined it up word by word with the
stored snapshot, and listed what the page has between a card's first and last words that the snapshot lacks. At least 96%
of every snapshot's words lined up. I read by hand every piece found inside a card.

| | Cut from web pages | Something missing inside the card | Of the article's |
|---|---|---|---|
| Golden cards | 28 of 31 | 5 | **0** |
| Kritik golden cards | 6 of 6 | 0 | **0** |
| Cards in the Mac's dev store | 126 of 147 | 41 | **25** |

The other 16 dev cards had only ads, related links and similar around them, except one, where a formula is kept but
written as code ([follow-up](#follow-up-work)).

| What the 25 cards lack | Cards | Characters |
|---|---|---|
| Captions, with the notes under figures | 14 | about 10,400 |
| Section headings | 6, corrected to 4 | 383, corrected to 268 |
| Pull quotes: 2 repeat the article, 1 says something new | 3 | 837 |
| Words of list items | 2 | 506 |
| A boxed story | 1 | 2,467 |
| Epigraphs | 1 | 193 |
| Embedded social media posts | 1, corrected to 3 | 310, corrected to 398 |
| Sidebars, tables, web footnotes | 0 | 0 |

A card can be in more than one row.

**Corrected while building.** Two of the headings stand just above their card's first word, so those cards lack nothing. Two cards
have a post without the line that signs it. So 11 cards lack article text, as I said, but not quite the same 11. The caption rows and
the 25 were not counted again.

**Stored pages.** The dev store has 183 fetched pages, 158 of them web pages. By a rough automatic sort, up to 57 of the 158
have lost article text somewhere, captions, tables, notes and repeats not counted. Captions are lost on 31, tables on 11
and footnotes on 6. These are upper bounds: about 18 of 100 pieces I sampled were page furniture.

**Not counted:** pages whose text comes from a picture, an embedded frame or a script, because the stored bytes do not have
it. The Mac's prod store has one page and one card, not checked. Cards cut elsewhere are not on this Mac.

## What counts as the article: Charlie's answers

**Answered by Charlie, 2026-12-25: "All as recommended."** The rule stays: nothing between a card's first and last words may
be left out. These answers settle what counts as the article. "Yes" means it is kept in the card, in its place. "No" means it
is treated like an ad.

| | Does this count as part of the article? | Charlie's answer | Cards today |
|---|---|---|---|
| 1 | A **boxed story** | Yes | 1 |
| 2 | A **sidebar** that stands between the article's paragraphs | Yes | 0 |
| 3 | An **epigraph** | Yes | 1 |
| 4 | A **pull quote that says something new** | Yes | 1 |
| 5 | A **pull quote that repeats** a sentence of the article | No: the sentence would be in the card twice | 2 |
| 6 | A **table**, kept row by row | Yes | 0 |
| 7 | A **footnote** | No | 0 web cards, 7 PDF cards |
| 8 | A **caption**, of a photo or a chart | No: it belongs to a picture the card cannot show | 14 |
| 9 | A **section heading** | Yes | 4 |
| 10 | A **social media post** shown in the article | Yes: two cards already have the text of one, without its signature | 3 |

* **On 7:** in a PDF, footnotes are in the text today, sometimes in the middle of a sentence. The "no" means they should come
  out, which is a separate piece of work ([PDFs](#4-pdfs)).
* **Not asked:** headings, posts and lists were not in the PM's list; I added the first two because cards already cut lack them.
  List items and ordinary paragraphs are the article, and losing them is a bug.

## The proposal: the spec's five questions

### 1. What counts as the article

[Charlie's ten answers](#what-counts-as-the-article-charlies-answers). Always out: ads, newsletter forms, related links ("Read:", "Watch:"), navigation, bylines, tags,
share buttons. An article's keyword line is out too.

### 2. How it is kept in its place

trafilatura still decides where the article is, and its paragraphs stay as they are. A second pass then walks the page in
order and puts back a dropped block when all three hold:

* it is of a kind the coach counts;
* the article's own paragraphs stand before and after it, in the same part of the page;
* nothing marks it as an ad or navigation, looking only at the block itself. A class name on a wrapper around the
  whole article says nothing.

Our own list bug is fixed in the same change. The version becomes `html-2`, so every new snapshot says which rules made it.

**I tried a rough version on the stored pages.**

| | Result |
|---|---|
| Ads or related links put into any of the 126 cards | 0 |
| Pieces inside cards it still missed | 6, on 4 cards, the boxed story among them |
| Furniture among 100 sampled pieces it put back, anywhere on a page | about 18: author boxes, licence lines, contents links |

So the approach works inside the article and needs tightening at its edges. The build must find the box and must not let
in the furniture I saw.

**Rejected:** other trafilatura settings (tables, recall, balanced and links were tried, and none brought the headings back),
and keeping everything the page shows, which puts in more furniture than article.

**One more change is needed.** A page fetched recently is answered from its stored snapshot, whatever extractor made it. So a
page cut the day before the release would still lack its box. I propose extracting it again from its stored bytes, with no
request. That makes a new snapshot. The old one stays, and its cards still verify against it.

### 3. The check that does not trust the extractor

After a card is selected, the check reads the page's own bytes, lines them up with the snapshot, and looks between the card's
first and last words. It uses none of the extractor's decisions about what to drop.

* **`cut` says** how many characters are missing, of what kind, and where. In the terminal it shows the first few words; the
  JSON has only counts, as it holds no evidence text.
* **It names** every kind the coach counts, and any prose it cannot place. It stays silent about ads and kinds ruled out.
* **It is a warning.** The card's status does not change, as with `TEXT_LEFT_OUT`, and nothing is printed in the Word file.
* **When the page and snapshot do not line up well,** it says the card could not be checked. Pasted text has no page to check.
* **Two page shapes need care,** both seen: an article hidden until a script shows it, and an article on the page twice.
* **It cannot see** text in pictures, embedded frames, or what a script loads later.
* **Cost:** no model call and no request. My script took about 0.02 seconds a page.

### 4. PDFs

* **Nothing of the article was found missing** on the 21 dev and 3 golden cards cut from PDFs. The lines dropped inside
  them are running headers, footers and page numbers, which the extractor removes on purpose and records.
* **The problem is the opposite: extra text.** 7 of the 21 dev cards and 2 of the 3 golden ones have footnotes in the middle
  of the passage. On 4 of the 7 they break into a sentence. Some also have a running header or footer that was not recognized.
* **No box in the wrong place was found** in these cards. The one page laid out in boxes reads in the right order. The risk
  is real, because the text follows the order the file draws it in, but I have no example.
* **A limit:** this Mac has no second PDF reader, so words pypdf itself cannot read would not show.

I propose no PDF change here. Charlie ruled footnotes out (answer 7), so taking them out of PDFs should be its own task.

### 5. How often

[Above](#how-often-it-happens): 25 of 126 web cards, 13 of them for more than captions, and none of the golden ones.

## Cards already cut: the coach's list

A script, `scripts/list_cards_missing_text.py`, runs the same check over every stored card, offline and reading only.

* **Each line has** the card's tag, its source's link, the date it was cut, and the kinds and characters missing. The largest
  come first.
* **It is written outside the repository,** under `~/.debate-intelligence`, since it holds tags. The report gives only counts.
* **Nothing stored changes.** An old card keeps its text, its snapshot and its status. To fix one, the coach cuts it again.

The script is built. On the dev store it lists 11 of 147 cards. The ar5iv card lacks 2,657 characters; the others lack from 38 to
310 each. Another 21 cards could not be checked, because they were cut from PDFs. 115 lack nothing.

## Files shared with `v1-e09-t42`

That task is being built now, and these files already have changes in its worktree:

| File | What this task would change there |
|---|---|
| `application/card_service.py` | Runs the check after the selection |
| `application/card_types.py` | The result carries what the check found |
| `debate_cli/presenters/cut_presenter.py` | Prints it |
| `debate_cli/tests/test_cut_command.py` | Its tests |

* **Perhaps also** the CLI's `container.py` and README, which `v1-e09-t42`'s spec allows and which it has not changed yet.
* **Not shared:** `html_extractor.py`, `extraction.py` and `article_service.py`, where most of this task is.
* **One effect without a shared file:** `v1-e09-t42` finds authors' bios in the page and the snapshot, and this task changes
  the snapshot of newly cut pages. Its saved evaluation pages do not change.

**I recommend merging `v1-e09-t42` first.** This task then syncs before touching those four files.

## Questions for the PM

**All six were answered on 2026-12-25:** [the ruling](#the-pms-ruling-2026-12-25).

1. **Build it as proposed: keep trafilatura, put back what it dropped, and add the separate check?** I recommend yes.
2. **May a recent page be extracted again from its stored bytes when the extractor is newer?** I recommend yes. Otherwise the
   fix does not reach pages fetched just before it.
3. **Is the check a warning that leaves the card's status alone, and stays out of the Word file?** I recommend yes.
4. **May this task change `debate_workers` and `debate_api`?** The spec wants the web's card to name missing text, but its
   packages leave both out. The worker builds its own card service, and the page has no place for such a note. I recommend
   adding both. The other way is a small `v1-e42` task for the web.
5. **Add a measure to ac4?** Extraction miss is already 0 on every golden card by construction, so it can only show harm. I
   recommend also requiring that, on the 126 dev cards, nothing the coach counts is missing without being named, and that no ad
   is put in.
6. **Is removing footnotes from PDFs a new task,** now that Charlie has ruled them out? I recommend yes. Until it is done, a
   PDF card can still hold one.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `boxed-text-in-an-article-is-kept-or-nam` | Done | The node's command passes |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cause, the counts, and the coach's list recorded | PASS | [The cause](#the-cause-on-the-page-where-it-was-seen), [the counts](#how-often-it-happens) and [Charlie's answers](#what-counts-as-the-article-charlies-answers) |
| ac2: each kind on the list is kept in its place, the rest stays out, under a new version | PASS | `test_html_extractor_set_off_text.py`: each kind on the list is kept in its place, and what is not on it stays out. Shown failing first. Version `html-2` |
| ac3: a card that passes over missing text says so when it is cut | PASS | `test_cut_command.py`: the terminal row, the JSON counts, nothing in the .docx, and "could not be compared". `test_cut_job_runner.py` and `test_cut_job_worker.py`: a web cut's record. All [shown failing first](#the-part-that-waited) |
| ac4: extraction miss no worse, old cards verify, the 126 cards, the coach has his list | PASS | [All measured](#measured-on-the-built-version) and met on the final build. Charlie ran the list on 2026-12-25: 147 cards, 11 lack text, 21 could not be checked, 115 lack nothing, as I had measured |
| Node command | PASS | `pytest packages/debate_core/tests/integrations packages/debate_core/tests/evidence -k "extract or paragraph"`: 707 passed, 1 expected failure that was there before |

The Goal is `Succeeded`.

## Tests added and removed

**104 added, none removed, about 10 seconds** in one process: 50 in the first build, 25 after the PM's first reading, 27 after the sync and 2 for
the heading [put right last](#d-the-guard-reads-the-finished-text). About 3 of them are the job record's three new cases against
the DynamoDB stand-in.

| Shown failing first | Result |
|---|---|
| Set-off text, against the old extractor | 9 failed, 9 passed. The 9 kinds left out were left out already |
| The check, against one that finds nothing | 8 failed, 11 passed |
| Extracting again, and the version comparison | 4 failed |
| The job record's DynamoDB cases | 3 failed |
| The list script | Failed on its order |

**Then 23 planted breaks, all caught** (the later ones are [below](#after-the-pms-first-reading)). The first round missed three: a repeated quote with one word changed, a page that holds only
part of the passage, and a box at the end of a part of a page. I changed the tests to cover them. The breaks also show that the cases
which passed at first can fail.

## Checks

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow` | Run once, on `9afd3a2`: 585 files, 18,511 passed and **4 failed** in 520 s; then 6 slow files, 42 passed in 50 s. The 4 were in `test_doctor.py` and `test_installation.py`, which pin the integrations the CLI's container wires. The new one, `page_blocks`, was missing from both lists, and their count was 53, now 54. Both files now pass (70), and only they were rerun |
| After the last change to the guard: the two files of set-off text and `test_html_extractor.py` | 134 passed. The affected set was not run again, as the PM asked |
| `pyright`, whole project | 0 errors |
| `ruff check` and `ruff format --check` | Clean |
| `lint-imports` | 24 kept, 0 broken |
| `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | All pass |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed.

## Files changed

* **`debate_core`:** new `integrations/page_blocks.py`, `integrations/page_markup.py` (moved out of `html_extractor.py`),
  `retrieval/passage_check.py` and `application/ports/passage_check.py`. Changed: `html_extractor.py`, `pdf_extractor.py`,
  `extraction.py`, `article_service.py`, `ports/providers.py`, `cut_jobs/record.py`, `integrations/cut_jobs`, and the test fakes and
  contracts.
* **After the sync:** `card_service.py`, `card_types.py`, `cut_jobs/runner.py`, the CLI's `cut_presenter.py`, `container.py` and
  README, the worker's `container.py`, and `tests/fixtures/card/card_world.py`. The CLI's `test_doctor.py` and `test_installation.py`
  list the new integration.
* **`scripts`:** new `list_cards_missing_text.py`. `golden_snapshots.py` now shares its read-only opening of a store with it.
* **The spec and this report.**

## Deviations from the spec

* **The CLI's `container.py` joined the spec's packages,** by the PM's ruling, because the check is wired there.
* **`ports/providers.py` was changed here and in `v1-e09-t42`.** The sync kept both additions, with no conflict.
* **A cut never says "the stored copy is missing or damaged".** A snapshot with missing or damaged bytes is refused before any model
  call, an older rule with its own test, so there is no card to warn about. The list script does say it, for cards already cut.

## Decisions and assumptions

* **A table's row is one paragraph,** its cells joined by a space, so no character is added that the page does not have.
* **The check names even one missing word** inside a paragraph the snapshot kept.
* **"The team's stored pages" are the ones on this Mac:** the coach's own cuts in dev.
* **No site but ar5iv is named here,** because the others show what the coach is researching.

## Operator follow-ups

**The coach's list: done.** Charlie ran this on 2026-12-25: 147 cards, 11 lack text, 21 could not be checked, 115 lack nothing. It can be
run again at any time: it reads the store and changes nothing. Do not paste the list itself anywhere: it has the cards' tags.

```zsh
cd "$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t44-boxed-text-in-an-article-is-kept-or-named"
.venv/bin/python scripts/list_cards_missing_text.py --store ~/.debate-research/dev
```

The list is `~/.debate-intelligence/cards-missing-text.md`. **Cut those cards again only after this task is merged and
installed:** today's installed build would drop the same text.

## Follow-up work

* **`search --auto-cut` and `daily --auto-cut` do not show the warning.** They cut with the same check, but their tables have no place
  for it, nor for the two notes of `v1-e09-t42` and `v1-e09-t43`. The PM named only `cut`, so I left them. The CLI's README says so.
  I recommend a small task: a card cut there can lack text and nobody is told.
* **PDF footnotes and running lines** inside passages: a new task, by the PM's ruling 6.
* **`v1-e42-t04` shows the warning on the web's page.** The PM is adding that to its spec.
* **Formulas are rewritten as code.** One card has `\(6\sigma\)` where the page shows 6σ. Formulas set on their own line are
  lost on 2 stored pages. For `v1-e09-t21`, or a task of its own.
* **The installed CLI runs newer extraction libraries than the lock file:** trafilatura 2.4.0 against 2.3.1. All 158 pages were
  measured [under both](#measured-again-on-both-library-versions): one page fewer gains text under 2.4.0, and no card differs.

## After the PM's first reading

The PM read `4d91377` on 2026-12-25 and named seven points. All seven are done. The held files were not touched, and the version stays `html-2`.

| Point | Result |
|---|---|
| 1. Kept text doubled when the comparison gives up | Fixed. The list of 900 answers stays at 905 paragraphs |
| 2. A kept heading repeated | Fixed, with the last guard. It had happened once on a real dev page |
| 3. Pages that hang the reader | Fixed. Every shape in the table takes under 0.7 seconds |
| 4. Plain furniture put in | Fixed. All five kinds are named and not put in |
| 5. The put-back blocks nobody had read | All read: no advertisement, related link or navigation line |
| 6. The 5 dev pages | Explained: they were made with trafilatura 2.4.0. All 158 stored texts come back with it |
| 7. Measured again | Nothing worse, on the golden cards, the 158 pages and the 147 cards |

### 1. A stretch that was not compared

* The alignment now says which stretches it did not compare. `put_back` puts nothing into one, and a passage that touches one
  gets `PAGE_DOES_NOT_MATCH`.
* It gives up less often. Before it does, it matches what a costly stretch opens and closes with, which settles a list that was
  kept whole, however long.
* No golden or dev page has such a stretch. The most work any dev page needs is 0.2% of the limit.

### 2. A heading the page has twice

* The kept heading now goes to its own section when the first one stands in a box that is not in the text. The sidebar's story goes in.
* The guard is as the PM wrote it: a run with the same words as the kept paragraph just before or after its place is never put in.
* **The guard had a cost,** and the PM has since [ruled on it](#d-the-guard-reads-the-finished-text).

### 3. Long pages

| Shape | Before, stopped at 12 s | Now |
|---|---|---|
| A table with one cell a row, 5,000 rows | over 12 s | 0.2 s |
| A figure with 5,000 paragraphs and an image | 8 s (the PM's time) | 0.2 s |
| 60,000 dots, then a word | over 12 s | 0.1 s |
| A class name of `a_`, 30,000 times | over 12 s | under 0.1 s |
| "yes no yes maybe" 400 times, with hidden words | 6 s | 0.6 s |
| Found here: a class name of 16,000 characters around 5,000 paragraphs | over 12 s | 0.3 s |

* **All of one page's comparing shares one limit.** What is asked of an element is asked once.
* **I tried every pattern on long input:** 59 repeated pieces with 8 endings each, on all 22 patterns. Time grows in step with the
  length for each, as the code calls it.
* **I tried 30 shapes in all.** The slowest is an ordinary page of 1.2 million words: about 5 seconds, and that grows in step with its length.
* **The time limits are for `put_back` and the check.** trafilatura's own time on such pages is not bounded here.

### 4. Furniture with no name

* A box of up to 150 words is unclear when it asks its reader for something, states a licence, or is about the page's author. The
  author is known from the page's own data, a link marked as the author's, or how such lines are worded.
* **Tried on made-up lines that are not in the tests:** all 14 of furniture are held back. Of 10 ordinary sentences, among them "The bank
  asked her to open an account", 9 go in. The other mentions a newsletter, which an older rule already held to be unclear.
* **On the stored pages** 129 pieces went from the article's to unclear, 102 of them on dev pages. I read them: licence lines, publishers'
  notes, author lines, journal references and lists of links. On 3 pages it is an article's subheading, set in one box with its byline.
  Only two of the 129 had been put into a text (point 5), and the check names all of them, as before.

### 5. The put-back blocks, read

The new rules put back 606 blocks on the 25 dev pages. I read every one.

| Sort | Blocks |
|---|---|
| The article's | 605 |
| Other: the heading "Index", over an index the library keeps | 1 |
| Advertisement, related link, author box, licence or contact line, contents, caption | 0 |

* **Changed after reading:** 12 lines saying that a page was left blank, all in one report, are out now. That took 618 to 606.
* **Left in:** the "Index" heading, because the index under it is in the text already.
* **One page is a list of resources.** Its 10 put-back entries are its own content, with their descriptions kept around them, so I
  count them as the article's.
* **6 blocks of the first build are gone:** the four headings of point 2, one of them a true double, and two entries of
  the resource list that say "Learn more", which are now only named.

### 6. The 5 dev pages, and trafilatura 2.4.0

* All five snapshots name trafilatura 2.4.0 and lxml 6.2.1. This branch has 2.3.1 and 6.1.3.
* I built an environment outside the repository with the installed CLI's own versions. They were in uv's local cache, so nothing was
  downloaded. With them **the old rules give the stored text on all 158 pages**, those five included.

**The whole measure with 2.4.0, which is what cuts Charlie's cards:**

| | 2.3.1 | 2.4.0 |
|---|---|---|
| Dev pages that gain text | 25, with 606 blocks | 24, with 598 |
| Kept paragraphs changed, moved or repeated | 0 | 0 |
| Cards that gain text inside their range | 10, with 22 blocks | The same 22 |
| Advertisements, related links or navigation in a card | 0 | 0 |
| Cards still lacking text, all named | 1 | 1 |
| Golden pages that change | 0 | 0 |

The 8 blocks of difference are one list, which 2.4.0 keeps by itself.

### 7. Measured again

* **Golden and kritik cards:** none of the 32 web pages changes, so extraction miss is the same for every card.
* **The 147 stored cards:** 69 verified and 78 unverified, as before. The coach's list is the same 11 cards.
* **The ar5iv page:** all nine boxes are back, with nothing lacking.
* **Tests:** 25 cases added in the two files of set-off text, about 2.5 seconds. 23 of them failed on `4d91377`. The other two are for rules
  whose planted breaks nothing caught: a refused heading is named, and a box that opens like the next paragraph takes no word from it.
* **34 planted breaks** on the new code, 17 of them new. All are caught; one makes the
  tests run so long that they had to be stopped. The first round missed five, which the tests now cover.
* **Checks:** the changed files' tests pass, `ruff` is clean, `pyright` on the whole project has 0 errors, and `lint-imports` keeps 24 of 24.
  The affected set waits for the held part, as the PM asked.

## After the sync with `v1-e09-t42`

`v1-e09-t42` reached dev in `6b4df4e4`. `scripts/task sync` replayed this branch onto dev `41d299ea` with no conflict, and every commit
came through unchanged. In `ports/providers.py` both additions are whole. Nothing new on dev needed `is_outdated`.

### The four changes to the rules

Commit `bf60d06`, by itself. 13 of the new and changed cases failed before it.

#### a. No sentence is left out for its opening words

* A button's label or a pointer is now a short line, not a sentence. A sentence that opens like one is judged like any other text. A table's
  row is never read as a button.
* A box that opens with a sentence like "More from the same files shows how..." is named, not put in.
* **On the 158 stored pages the two rules had silenced 5 pieces that they no longer do.** I read them. One is an article's section heading,
  and it is in now. Four are lines of links to tools under a reference article. They are not the article's, and are only named.

#### b. A box the page holds twice goes in once

* The first copy goes in, and the second is neither put in nor named. A heading or a short line goes with its box, also when one copy has a
  line more. Equal rows stay, in one table or in two.
* **None of the 606 blocks was a second copy.**
* **A limit:** when a page has two copies in plain `div` boxes, trafilatura keeps both itself. Those are kept paragraphs, which this task
  may not change.

#### c. Reporting is told from furniture

* The PM's eight sentences go in. The 14 made-up lines, and the lines in the tests, are still held back.
* A licence is now tied to a licence's name or to "this article", a gift to "tax-deductible", and "terms apply" to a sentence of its own.
* An author's line is still known by its wording, "[Name] covers the river district", because many pages do not name their author in their
  data. What tells an agency from it is a count: an author's beat is never "forty strikes" or "a third of those patients".
* On the stored pages this changes one reference entry, on a golden page and on the dev copy of it. It was named and is now the article's.

#### d. The guard reads the finished text

**The PM's ruling, in place of my question:** yes, with one condition. A run with the same words as the kept paragraph beside its place may
go in when text from its own box really goes in between the two. Text from another box does not count, and a refused run is still named.

* It is built so. The sidebar's "Costs" stands above its story again, and the three table headers above their rows.
* "Its own box" is the nearest `aside`, `table`, `figure` or quotation around the run, or else the nearest element that is more than a
  heading or a paragraph. **An element that holds kept text is never a run's own box.** Two boxes inside one plain wrapper are two boxes.
* **Put right after the PM read `c10f58e`:** a heading whose copy stands in a box of its own came back as a double, with another box's story
  between the two. The library had kept the box's copy, so the piece left over was the section's own heading. Nothing sets that one off, so
  the whole article counted as its box. It is now refused, and named.
* **Left as it is:** when the text between the two headings is a quotation the library itself keeps, the first box's heading still goes in. The
  kept paragraph beside it is the quotation, not its double, so the ruling does not reach it.

### Measured again, on both library versions

| | 2.3.1, this branch | 2.4.0, the installed CLI |
|---|---|---|
| Dev pages that gain text | 25, with 613 blocks | 24, with 605 |
| Blocks new against the last run | 7 | The same 7 |
| Blocks gone against the last run | 0 | 0 |
| Kept paragraphs changed, moved or repeated | 0 | 0 |
| Blocks put in twice | 0 | 0 |
| Dev cards that gain text inside their range | 10, with the same 22 blocks | The same |
| Cards still lacking text, all named | 1 | 1 |
| Golden pages that change | 0 of 32 | 0 of 32 |

* **The same after the last change to the guard,** on both versions: 0 blocks went out, 0 came in, and no table header or sidebar heading was lost.
* **I read the 7 new blocks:** one section heading and six rows of one table. Three of the rows are the headers of point d. The other three
  had been left out because the text says the same words elsewhere. None is an advertisement, a related link or navigation.
* **The 147 stored cards** get the same verdicts, and the list is the same 11 cards, also after the last change. The store has 3 newer
  cards by then, 150 in all, and those 3 lack nothing.
* **Long pages:** every shape of the first reading takes under 0.7 seconds, and nine new shapes of copied boxes under 3.

### The part that waited

* **`cut` compares each card with its page once,** after it is saved, on the stored bytes and the card's own range. Status, reasons, cite and
  document stay as they are. If the check itself fails, the card says that it could not be compared.
* **The terminal** has one more row, beside "Credentials", and only when there is something to say:
  * `Left out`: how much, of what kind, the first few words, and not to read the card in a round until it has been checked. It says
    "may leave out" when all that is missing is text the check cannot place, and "leaves out" when it is sure.
  * `Not checked`: that the card could not be compared, and why. **Every card cut from a PDF or from pasted text has this row.**
* **`--json`** has `passage_check`, with kinds and counts only.
* **A web cut's record** keeps the counts when a card was made, and nothing when the job failed. `debate_api` did not change.
* **Kept as they were:** `v1-e09-t42`'s row, key and README paragraph, and `v1-e09-t43`'s. One test has a card with both warnings.
* **A test found a bug on the way:** the table read page text such as "[on loan]" as a style and dropped it. It is printed as it is now.

### `v1-e09-t42` on the new text

* Its tests and `tests/evals/cites` pass: 466 tests. No saved evaluation page or score changed.
* For a web page it reads the page's bytes and only the last three paragraphs of the snapshot. Those change on 2 of the 158 pages. On both,
  the authors and the notes it finds are the same with the old text and the new.

### Tests

* **29 cases added:** 21 for the rules, 6 for the part that waited, and 2 for the heading put right last. Of those 2, the extractor's
  failed first. The check's passed from the start, because the check already named that heading. No other task's test was removed or loosened.
* **Shown failing first:** 13 cases against the old rules, and 6 tests of the part that waited against code that accepted the check and did
  nothing. One of the 13 is an older case whose expected text the ruling in point d changed.
* **Not shown failing first:** one CLI case, for the "leaves out" wording, which I wrote after the code. Two cases for a table of a few words and
  two for a row that two tables share were added while I tried further shapes. Planted breaks make each of these fail, and also the cases that passed
  from the start.
* **34 new planted breaks, all caught in the end:** 22 in the rules and 12 in the part that waited. The first round missed four in the rules,
  which the tests now cover. A fifth break was itself planted wrong, and was caught once planted right.
* **The earlier 34 were tried again:** 31 are caught, and one still makes the tests run until they are stopped. One no longer has its code, because
  point d replaced it. The last showed that an old rule had become useless beside the new one for copies, so I removed that rule.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:**

* **Read:** `2cbf7ce`, after readings of `4d91377`, `a5e17f2` and `c10f58e`. The PM ran the build on made-up pages and merged it in a scratch copy with dev, the open PM batch and `v1-e09-t49`: no conflict.
* **The last fix works.** A heading whose copy stands in a box of its own no longer comes back beside its double, and the refused one is named. A sidebar's heading and a table's header still stand above their own text. The other fixes hold: no sentence is left out for its opening words, a box shown twice goes in once, and every long page tried took about a second or less.
* **The case left as it is, is accepted.** When a quotation or paragraph that the library itself keeps stands between the two headings, both headings stay. Both are on the page, in that order, with the article's own text between them. Nothing is lost.
* **The part that waited** is right. Each cut runs the check once, after the card is saved. Status, reasons, cite and Word file do not change. A PDF or pasted text says "Not checked". The JSON and a web cut's record hold kinds and counts only. The warnings of `v1-e09-t42` and `v1-e09-t43` are intact.
* **Tests:** 4,185 passed on that merge, the card, extractor, evaluation and spec tests among them. The PM did not rerun the measures on the stored pages, which are on the operator's Mac.
* **Privacy:** no source but ar5iv is named, and no card is quoted.
* **Known limits, accepted:** some ordinary sentences still hold back a small sidebar, for example one that opens "The Red Cross covers"; it is named. `search --auto-cut` and `daily --auto-cut` do not show the warning yet, which is `v1-e09-t57`.
