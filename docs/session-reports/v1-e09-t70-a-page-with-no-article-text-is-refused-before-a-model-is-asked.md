# Session report: v1-e09-t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked

| | |
|---|---|
| Task | `v1-e09-t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked` — A page with no article text is refused before a model is asked, and an answer that does not support the need is no card |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked` |
| Session status | PARTIAL: the proposal is ready for the PM's ruling. Nothing is built <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is the proposal. No code, prompt, model call, live request or recording was made, and I stop here for the PM's ruling.**

* **The rule:** when a page shows or declares a PDF of its article, the site's own words about opening the PDF are taken out, and what is left must still reach today's 500 characters. If it does not, the page is refused before any model is called.
* **On the stored pages it refuses none** of 271 web pages, and changes the text of none.
* **Look at this first:** "give the PDF's link" is right for the coach and weak for a student. Of 34 stored cards cut from PDFs, 2 are VERIFIED, and the web gives a student only a VERIFIED card. The usual cause is the cite ([section 7](#7-following-the-pages-own-link-to-the-pdf)).
* **Part 2:** I recommend that code reads `need_alignment` and a tangential answer makes no card. It costs nothing to build, and would have removed none of the 162 newest saved dev answers. Nothing saved shows how often it would catch a bad page. A test of that costs about $0.57.
* **Order:** parts 3 and 1 first, able to merge alone, then part 2. Neither needs a recording.

## Questions for the PM

| # | Question | Recommendation |
|---|---|---|
| 1 | Is the rule in section 1 accepted? | Yes |
| 2 | A page with only an abstract, with or without a PDF (the coach decides) | Still a card, with a note that says it was cut from an abstract |
| 3 | An abstract under 500 characters beside a PDF | Refused, with the PDF reason. Today it is refused only when no help text pads it |
| 4 | Which words, A or B (the coach chooses) | B on the web, A in `cut` |
| 5 | May `cut` print the PDF's address when the page declares one? | Yes, in `cut` only |
| 6 | May the tool follow the link by itself? | Not in this task. File it as its own task, with the cite taken from the journal's page |
| 7 | Part 2: read `need_alignment`, or a new `card.select` version? | Read it. Tangential makes no card, and partial stays a card |
| 8 | Pay about $0.57 to learn how often "tangential" catches an article that does not support the need? | Yes, after part 2 is built. Its result decides whether a new version is worth filing |
| 9 | Catalogue pages with no article text and no PDF sign (5 stored) | Not here. A task of their own if the coach meets one |

## The cause, checked in the code

| The spec says | What I found |
|---|---|
| (1) The extractor keeps the site's help text, and drops an abstract beside it | True. The abstract is lost when it is plain text in a `div`, or in a box named like a sidebar. In a `<p>` of its own it is kept, with the help text around it |
| (2) The only check counts characters | True, for a page like this one: `access.py` also reads paywall and robot-check markers and a length the page declares, and this kind of page has none. My made-up page came to 540 characters and was ACCESSIBLE |
| (3) `card.select` cannot say that nothing fits, and no code reads `need_alignment` | The first half is true. **The second is out of date:** since v1-e09-t60, `card_service.py` reads it for the note beside a card. It still stops nothing, and the web shows no note |
| (4) The verifier compares a card with its snapshot | True |
| Part 3: an empty 202 prints a traceback | True, and an empty 200 does the same. The traceback is logged by the readability library, which is handed the empty body |

I have not seen the coach's page. It is not among the pages stored on this Mac, so the rule is untested on it. After the build, the coach can run `cut` on that link once.

## 1. The rule, and where it runs

1. **Does the page show or declare a PDF?** Either is enough:
   * it embeds one: an `iframe`, `embed` or `object` whose type is PDF or whose address is a PDF or a PDF viewer;
   * it declares one: a `citation_pdf_url` tag, a `<link>` of type PDF, or a PDF in its JSON-LD. An ordinary link to a PDF does not count.
2. **If so, the site's own words come out before extraction:** blocks where every sentence is about opening, downloading or printing a PDF, about the browser, or about links back to the page. This also stops the help text from pushing out the abstract.
3. **What is left is held to today's minimum of 500.** Under it, the page is refused with the PDF reason.

**What it rests on:** the page's own statement that its article is a PDF, together with how little is left. The minimum does not move. A page with no PDF, or with no such words, is judged exactly as today.

**Where:** the extractor finds the PDF and takes the words out, and `AccessClassifier` decides. `ArticleService` is the only caller of both, and `cut`, `find`, both automatic cuts and the worker all read articles through it. So one change covers them all. The status stays ERROR and the evidence gains one field. An automatic cut goes on, as it does today for a page it cannot read.

**What it does not catch:** help text in another language (a made-up French page still passes), and a page that shows a PDF without any of the signs above.

## 2. The stored pages

Read offline, with sockets blocked. No text is quoted. Held-out golden pages had only the rule run on them.

| Pages | Stored | PDFs | Web pages | Show or declare a PDF | Refused |
|---|---|---|---|---|---|
| Golden, dev | 27 | 1 | 26 | 0 | **0** |
| Golden, held-out | 14 | 2 | 12 | 0 | **0** |
| Golden folder, not in version 3 | 19 | 3 | 16 | 3 (`ld-101`, `ld-104`, `ld-105`) | **0** |
| Cite eval's second set | 13 | 2 | 11 | 3 (`case-04`, `case-06`, `case-09`) | **0** |
| Dev store | 244 | 38 | 206 | 35, of which 3 embed it | **0** |

* **There is no saved set called the extraction eval.** v1-e09-t44 and v1-e09-t75 measured extraction on the golden pages and the dev store, so I used both. Some dev store pages are copies of golden ones.
* **Two more golden entries, `ld-102` and `ld-103`, are pasted text.** The rule never applies to those.
* **No refusals also means no real catch.** Only made-up pages show that the rule refuses anything.
* **A longer minimum alone would do harm:** 1,000 characters would refuse 8 dev store pages, and 1,500 would refuse 16.

## 3. Short real articles

All are made up, and were run through today's extractor and a scratch version of the rule.

| Made-up page | Characters left | Result |
|---|---|---|
| Real article just over the minimum | 513 | Cut |
| The same, declaring a PDF and linking to a copy | 513 | Cut |
| The same, with a PDF embedded | 513 | Cut |
| Little text, ten headings, with and without a PDF | 1,423 | Cut |
| Article about opening PDF files, with an ordinary link to a PDF | 699 | Cut |
| Long article that embeds a PDF | 5,920 | Cut |
| Help text alone, inside or beside the PDF frame | 0 | Refused |
| Viewer frame alone | 0 | Refused |

These become the tests. One edge remains: a short article about PDF files that also declares a PDF of itself could be refused.

## 4. Abstracts

| Page | Today | Proposed |
|---|---|---|
| Only an abstract, 500 characters or more | Card | Card, with a note |
| Abstract and a PDF, help text beside it | The help text may be kept and the abstract lost | The abstract is kept and cut, with a note that the page has the whole article as a PDF |
| Abstract under 500 characters and a PDF | Refused, or passed because help text pads it | Refused, with the PDF reason |

**For the coach, I recommend keeping these as cards.** An abstract is the author's own words. The dev store has at least 10 pages that hold only an abstract or summary, 9 of them with a PDF. Six cards were cut from them, one VERIFIED. Refusing would lose such cards, and saying nothing hides that the full argument is in the PDF.

The note needs a way to recognize an abstract: a heading or tag that says so, on a page with little other text. I have not measured that. If it proves unreliable, the note is shown only when the page also has a PDF.

## 5. A page already stored as readable

* **Today it is trusted for up to seven days** (`refetch_after_hours`, 168). Even when newer extraction rules refuse the page, `article_service.py` falls back to the stored snapshot.
* **Proposed:** the extractor's version goes from `html-3` to `html-4`, so a stored page is read again from its own saved bytes, with no request. If the PDF rule refuses it, that is the answer. Any other refusal keeps today's fallback.
* **After that** the article is marked ERROR, so asking again makes one request, as for any page that failed.
* **Old snapshots and cards are not touched,** and still verify.
* **The web's worker keeps no pages between jobs,** so this matters only on the coach's Mac.

## 6. The words, and which deploy goes first

| Where | Version A | Version B |
|---|---|---|
| `cut` | "This page shows its article as a PDF, so there is no article text here to cut. Open the PDF and run `cut` again with the PDF's own link." | "The article on this page is inside a PDF. Give the PDF's link instead of this one." |
| Web | "This page shows its article as a PDF. Open the PDF, copy its link, and cut from that." | "The article on this page is inside a PDF. Try the PDF's own link, or pick another article." |

B is better on the web, because a PDF's link often ends without a card there (section 7). On the web the sentence is for a job that gave a link. A sentence search just goes on to its next result.

**An older tub breaks on a new reason, and more widely than one job.** It cannot read the record, and raises an error. The Cut a card page reads all of a student's recent jobs, so one such record takes down that student's whole page until the job expires, after seven days. v1-e42-t14 fixes this by reading an unknown code as INTERNAL_ERROR, whose sentence ("Something went wrong on our side") would still be wrong here.

**So the tub is deployed before the worker, in each environment,** whichever of the two tasks merges first. The runbook will say so. It also says today that a tub deploy waits for the PM's clearance, so that comes first.

## 7. Following the page's own link to the PDF

**I recommend no in this task, and a task of its own.**

| Point | If it were built |
|---|---|
| Links that count | `citation_pdf_url`, else the one embedded PDF. Never an ordinary link |
| Another host | Only the page's own site. Another host is refused with the PDF reason |
| Robots, refused hosts, public addresses | The same fetcher applies all of them again to the PDF |
| Size | Web 5 MB, `cut` 25 MB. Of 38 stored PDFs, 2 are over 5 MB and none is over 25 |
| Two PDFs | The declared one. With none declared and two embedded, refuse and do not guess |
| Time | One more request, up to 30 seconds a try, and its robots check. It counts toward the job's ten fetches |
| Money | A paper is longer than its page. The dearest golden page, a PDF, already comes to $0.64 of the $0.75 |
| The cite | The card should name the PDF it quotes, and take author, title and date from the journal's page |

**The cite is the reason for both halves of the answer.** Of 34 stored cards cut from PDFs, 32 are UNVERIFIED, against 82 of 169 cut from web pages. Author, title and date are each unconfirmed on 31 of the 34. These cards come from several builds, so today's share may differ. A journal's page usually states those fields in its tags, so following the link could give a better card than pasting it. But that needs a cite drawn from two documents, as v1-e09-t41 did for arXiv, with its own rules and tests.

**Until then,** `cut` can print the PDF's address when the page declares one, so the coach pastes it once.

## 8. Part 2: an answer that does not support the need

| | (a) Code reads `need_alignment` | (b) A new `card.select` version |
|---|---|---|
| Prompt | None changed | New version and answer shape |
| Cost to build | $0 | About $4.13 for three dev samples and $0.92 for held-out once (v1-e09-t63's figures) |
| Risk | Drops a good cut called tangential | Can change every cut, and must pass the gate |
| Saves | The underlining call, about $0.03 | The same |

**From the saved dev answers in the committed reports,** picked by the dev ids in `split.json`, with repeats removed:

| Answer | Count | Selection F1 of 0.5 or more |
|---|---|---|
| Direct | 375 | 245 |
| Partial | 245 | 143 |
| Tangential | 17 | 9 |

* **The 17 come from two cards, `pf-022` and `ld-003`.** Nine are good cuts, four are short but lie wholly inside the coach's cut, and four are the wrong passage.
* **Dev's present `card.select` state called four tangential.** All four score 0.977.
* **All 17 were for needs the coach has since reworded** in version 3. On version 3 the count is 0 of 81 for dev and 0 of 81 for prod (v1-e09-t60's count, which I did not repeat).

**So (a) loses nothing on today's set,** and where it did fire, the need was one the coach later changed. The weak side is the other one: every golden article supports its need, so nothing saved shows how often a bad page is called tangential. "Direct" is not proof either: v1-e09-t60 found it on 17 of 36 answers whose need claimed too much.

**The $0.57 test:** ask today's `card.select` for each of the 27 dev needs with another dev card's article, selection only, at about $0.021 each. It uses no held-out card. If most come back tangential, (a) is enough. If not, (b) is worth a task.

**How (a) ends:** right after `card.select`, before underlining, and nothing is saved.
* **`cut`** says: "The article does not support what you asked for. Reword the need, or try another article."
* **An automatic cut** records it and goes on.
* **The web** gets its own code and sentence, and the cut counts, because a model was called.

## 9. v1-e09-t63 and v1-e09-t60

* **v1-e09-t63 is closed as a miss,** so nothing waits for this ruling. A later candidate is scored with the rule on from the start, and its spec says so. Dev's figures would not move, since no answer there is tangential. On held-out, one dropped card would fail the gate.
* **v1-e09-t60's note stays for partial.** Its tangential sentence and JSON value could no longer appear, so they come out with their tests.

## 10. Order and cost

| Step | What | Recording | Merges alone |
|---|---|---|---|
| 1 | Part 3: an empty body or almost no text gives a plain reason, with no traceback | $0 | With step 2 |
| 2 | Part 1: the rule, stored pages, words, runbook order | $0 | Yes, `--partial` |
| 3 | Part 2 (a) | $0 | Yes |
| 4 | The wrong-article test, run by the operator | About $0.57, with a cap of $1 | Report only |
| 5 | Part 2 (b), only if step 4 calls for it | About $5.05 | Its own task |

Before each merge the branch syncs with dev. v1-e09-t21 changes the same extractor and must not run at the same time.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-page-with-no-article-text-is-refused` | Not started | Waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal, with its counts, ruled on | NOT RUN | The proposal is above. The ruling is the PM's |
| ac2 to ac6 | NOT RUN | No code before the ruling |
| Node: No article text checks pass | NOT RUN | No code before the ruling |

## Files changed

This report only.

## Tests added and removed

None. No test was run, because no code changed.

## Deviations from the spec

* **The spec's cause (3) is out of date** since v1-e09-t60 merged: code now reads `need_alignment`, for a note.
* **"The extraction evals" name no set in the repository.** Section 2 says what I used.

## Decisions and assumptions

* **What I opened:** I read the extracted text of 19 short dev store pages to say which hold an article. The script skipped any that matched a golden page outside the dev split. No held-out answer or score was looked at.
* **The scratch rule is not in the repository.** The build may differ in detail, and the counts in section 2 are run again on the real code for `docs/data`.
* **"Good cut" means a selection F1 of 0.5 or more** against the labels of the golden version each report was scored on.

## Operator follow-ups

None until the ruling.

## Follow-up work

* **Follow a journal page's declared PDF link, with the cite from the page** (section 7). It matters most before students cut from journals.
* **Catalogue pages:** 5 stored pages hold only a record of a document, with no article text and no PDF sign the rule can see. No card was cut from any.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
