# Session report: v1-e09-t44-boxed-text-in-an-article-is-kept-or-named

| | |
|---|---|
| Task | `v1-e09-t44-boxed-text-in-an-article-is-kept-or-named` — Text inside an article is never dropped without a word: boxes, sidebars and epigraphs are kept or named |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t44-boxed-text-in-an-article-is-kept-or-named.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t44-boxed-text-in-an-article-is-kept-or-named.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t44-boxed-text-in-an-article-is-kept-or-named` |
| Session status | PARTIAL: built, and corrected after the PM's first reading, up to the files held for `v1-e09-t42`, which is not on dev yet |

## Summary

**The extractor, the check, the re-extraction, the job record and the coach's list are built. A cut does not run the check
yet.** That last step is in four files the PM told this task to leave until `v1-e09-t42` is on dev. It was not on
2026-12-25, so this session stops here.

* **The boxed story is back.** On the stored ar5iv page all nine boxes come back, in place, with no piece lacking.
* **On the 126 web cards in the dev store,** 10 gain what they lacked, 22 blocks in all. I read all 22: none is an ad, a
  related link or navigation. One more card lacks two list items; the check names them. Nothing is missing unnamed.
* **The golden cards do not change.** None of their 32 web pages gains or loses a word.
* **Older cards still verify.** All 147 stored cards get the verdict they had.
* **Still to do,** once `v1-e09-t42` is on dev: [the held part](#what-is-held-for-v1-e09-t42).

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
| The job record | `cut_jobs/record.py` and the DynamoDB store | Can keep the kinds and counts. A record without them still reads. The worker does not fill it yet |
| The coach's list | [`list_cards_missing_text.py`](../../scripts/list_cards_missing_text.py) | Runs the check over a store, reading only. Refuses to write inside a repository, and prints only counts |

A block judged unclear is never put in. The check names it, so a person decides. The same goes for a box at the end of one part
of a page, where a site usually sets its strip of other stories.

### What is held for `v1-e09-t42`

* `card_service.py` and `card_types.py`: run the check after the cut, and carry its answer in the result.
* `cut_presenter.py` and `test_cut_command.py`: the terminal's warning in plain words, and counts only in the JSON.
* Everything that needs those: the worker passing the counts to the job record, and wiring the check into the CLI's and the
  worker's containers. The CLI's `container.py` is not in the spec's packages, so that will be a small addition to the spec.
* The CLI's README, which `v1-e09-t42` also changes: the warning, and that a recent page may be extracted again.

## Measured on the built version

Offline, on copies or reading only. Counts only, taken again after the corrections of 2026-12-25.

| | Golden and kritik cards | Dev store |
|---|---|---|
| Web pages read | 32 | 158 |
| The old rules give the stored text again | 32 | 153, and all 158 with the libraries the installed CLI has |
| Pages that gain text | 0 | 25, with 606 blocks |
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
| `boxed-text-in-an-article-is-kept-or-nam` | Partly done | Everything but the [held part](#what-is-held-for-v1-e09-t42) |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cause, the counts, and the coach's list recorded | PASS | [The cause](#the-cause-on-the-page-where-it-was-seen), [the counts](#how-often-it-happens) and [Charlie's answers](#what-counts-as-the-article-charlies-answers) |
| ac2: each kind on the list is kept in its place, the rest stays out, under a new version | PASS | `test_html_extractor_set_off_text.py`: 8 kinds kept, 9 left out, 2 only named. The 8 failed first. Version `html-2` |
| ac3: a card that passes over missing text says so when it is cut | NOT RUN | The check and the record's place for it are tested. The cut does not run the check until `v1-e09-t42` is on dev |
| ac4: extraction miss no worse, old cards verify, the 126 cards, the coach has his list | NOT RUN | [All measured](#measured-on-the-built-version) and met, except the list: Charlie has the [command](#operator-follow-ups), not yet the file |
| Node command | PASS | `pytest packages/debate_core/tests/integrations packages/debate_core/tests/evidence -k "extract or paragraph"`: 661 passed, 1 expected failure that was there before |

The Goal stays `InProgress`.

## Tests added and removed

**75 added, none removed, about 7 seconds** in one process: 50 in the first build and 25 after the PM's first reading. About 3 of them are the job record's three new cases against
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
| `scripts/affected_tests.py --run --slow`, before the corrections | 583 files, 18,379 passed in 379 s; 6 slow files, 42 passed in 48 s |
| `pyright`, whole project | 0 errors |
| `ruff check` and `ruff format --check` | Clean |
| `lint-imports` | 24 kept, 0 broken |
| `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | All pass |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed. The
affected set runs again after the held part is built.

## Files changed

* **`debate_core`:** new `integrations/page_blocks.py`, `integrations/page_markup.py` (moved out of `html_extractor.py`),
  `retrieval/passage_check.py` and `application/ports/passage_check.py`. Changed: `html_extractor.py`, `pdf_extractor.py`,
  `extraction.py`, `article_service.py`, `ports/providers.py`, `cut_jobs/record.py`, `integrations/cut_jobs`, and the test fakes and
  contracts.
* **`scripts`:** new `list_cards_missing_text.py`. `golden_snapshots.py` now shares its read-only opening of a store with it.
* **The spec and this report.**

## Deviations from the spec

* **ac3 is not finished,** as the PM ordered: the files wait for `v1-e09-t42`.
* **`ports/providers.py` is changed here and in `v1-e09-t42`.** The proposal did not name it as shared. This task adds one method,
  `ContentExtractor.is_outdated`, so the sync may need a small merge there.

## Decisions and assumptions

* **A table's row is one paragraph,** its cells joined by a space, so no character is added that the page does not have.
* **The check names even one missing word** inside a paragraph the snapshot kept.
* **"The team's stored pages" are the ones on this Mac:** the coach's own cuts in dev.
* **No site but ar5iv is named here,** because the others show what the coach is researching.

## Operator follow-ups

**The coach's list.** It reads the store, changes nothing and takes under a minute. It prints three counts and the path of the
list, which should say 11 cards lack text. Do not paste the list itself anywhere: it has the cards' tags.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t44-boxed-text-in-an-article-is-kept-or-named
.venv/bin/python scripts/list_cards_missing_text.py --store ~/.debate-research/dev
```

The list is `~/.debate-intelligence/cards-missing-text.md`. **Cut those cards again only after this task is merged and
installed:** today's installed build would drop the same text.

## Follow-up work

* **PDF footnotes and running lines** inside passages: a new task, by the PM's ruling 6.
* **`v1-e42-t04` shows the warning on the web's page.** The PM is adding that to its spec.
* **Formulas are rewritten as code.** One card has `\(6\sigma\)` where the page shows 6σ. Formulas set on their own line are
  lost on 2 stored pages. For `v1-e09-t21`, or a task of its own.
* **The installed CLI runs newer extraction libraries than the lock file:** trafilatura 2.4.0 against 2.3.1. The ar5iv page
  comes out the same under both. I did not compare the other pages.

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
* **The guard has a cost.** In the PM's example the sidebar's own "Costs" stays out, and the check names it. On one dev page it also
  keeps out three table headers that happen to match the heading of the section after the table. Each is named, so nothing goes
  missing without a word, but a card cut across one gets a warning. See the [question](#a-question-for-the-pm).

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
* **I tried 30 shapes in all.** The slowest is an ordinary page of 1.2 million words: 4 seconds, and that grows in step with its length.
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

### A question for the PM

**May the guard look at what the text will read like, not at the kept paragraphs alone?** It would then refuse a run only when it would stand
right next to its double. The sidebar's "Costs" would come back above its story, and so would the three table headers, because other text
stands between them and the section's heading. A true double would still be refused. I recommend it, but kept to the rule as written.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
