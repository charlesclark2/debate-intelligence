# Session report: v1-e09-t44-boxed-text-in-an-article-is-kept-or-named

| | |
|---|---|
| Task | `v1-e09-t44-boxed-text-in-an-article-is-kept-or-named` — Text inside an article is never dropped without a word: boxes, sidebars and epigraphs are kept or named |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t44-boxed-text-in-an-article-is-kept-or-named.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t44-boxed-text-in-an-article-is-kept-or-named.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t44-boxed-text-in-an-article-is-kept-or-named` |
| Session status | PARTIAL: a proposal, answered by Charlie on 2026-12-25, waiting for the PM's ruling |

## Summary

**This is a proposal. No code is written, no request was made to a site or a model, and nothing stored was changed.**

* **The cause is confirmed on the stored ar5iv page.** The extractor dropped the boxed story and both epigraphs. The
  page's own bytes hold all three.
* **It is not one card.** Of the 126 cards on this Mac cut from web pages, 25 pass over something of the article's that
  their snapshot lacks. On 12 of them it is only picture captions. **On 11 it is article text**: section headings,
  list items, a quote, a post, the box. On 2 it is a pull quote that repeats the article.
* **The golden cards are clean.** Inside the coach's passages, the only text missing is ads, newsletter forms and links to
  other stories.
* **What I would build:** keep today's extractor and put back what it dropped, in its place, for the kinds the coach
  counts as the article. A separate check then compares each new card with the page itself and names what is still missing.
* **What is needed now:** the PM's [six rulings](#questions-for-the-pm). Charlie has [answered](#what-counts-as-the-article-charlies-answers)
  what counts as the article.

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
| Section headings | 6 | 383 |
| Pull quotes: 2 repeat the article, 1 says something new | 3 | 837 |
| Words of list items | 2 | 506 |
| A boxed story | 1 | 2,467 |
| Epigraphs | 1 | 193 |
| An embedded social media post | 1 | 310 |
| Sidebars, tables, web footnotes | 0 | 0 |

A card can be in more than one row.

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
| 9 | A **section heading** | Yes | 6 |
| 10 | A **social media post** shown in the article | Yes: two cards already have the text of one | 1, and those 2 |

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

With Charlie's answers the list would have 11 cards today. The ar5iv card lacks 2,660 characters; the others lack
from 35 to 310 each.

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
| `boxed-text-in-an-article-is-kept-or-nam` | Not started | Waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cause, the counts, and the coach's list recorded | PASS | [The cause](#the-cause-on-the-page-where-it-was-seen), [the counts](#how-often-it-happens) and [the coach's list](#what-counts-as-the-article-charlies-answers), answered 2026-12-25 |
| ac2: each kind on the list is kept in its place | NOT RUN | No code before the ruling |
| ac3: a card that passes over missing text says so | NOT RUN | No code before the ruling |
| ac4: extraction miss no worse, old cards verify, the coach has his list | NOT RUN | Needs the build |
| Node command | NOT RUN | No code changed |

The Goal stays `InProgress`.

## Files changed

This report only.

## Tests added and removed

None. No code changed, so no tests were run.

## Deviations from the spec

None in what was done. The spec's packages leave out the web's side of the check (question 4).

## Decisions and assumptions

* **The dev store was copied to a scratch folder** and read there. The stored pages were only read.
* **"The team's stored pages" are the ones on this Mac:** the coach's own cuts in dev.
* **No site but ar5iv is named here,** because the others show what the coach is researching.

## Operator follow-ups

None. The ar5iv page was already stored, so no fetch is needed.

## Follow-up work

* **Formulas are rewritten as code.** One card has `\(6\sigma\)` where the page shows 6σ. Formulas set on their own line are
  lost on 2 stored pages. For `v1-e09-t21`, or a task of its own.
* **PDF footnotes and unrecognized running lines** inside passages: question 6.
* **The installed CLI runs newer extraction libraries than the lock file:** trafilatura 2.4.0 against 2.3.1. The ar5iv page
  comes out the same under both. I did not compare the other pages.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
