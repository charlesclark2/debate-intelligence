# Session report: v1-e09-t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked

| | |
|---|---|
| Task | `v1-e09-t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked` — A page with no article text is refused before a model is asked, and an answer that does not support the need is no card |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t70-a-page-with-no-article-text-is-refused-before-a-model-is-asked` |
| Session status | PARTIAL: all three parts are built. The deploys and the coach's check are the operator's <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**All three parts are built as the PM ruled on 2026-12-26, in separate commits. No model call, live request, recording, deploy or prompt change was made.** The phase stays InProgress: the deploys and the coach's check on the real page are the operator's.

| Commit | Part | What it does |
|---|---|---|
| `165aa81` | 3 | An empty 200 or 202, and a page with a line or two, say so in plain words. No library log reaches the terminal |
| `9a6e8ed` | 1 | A page that shows its article as a PDF is refused before any model call, in `cut`, `find`, both automatic cuts and the worker |
| `edc1e0e` | 2 | A tangential answer makes no card |

* **Stored pages:** the real code refuses none of the 271 and changes the text of none ([the counts](../data/pages-that-show-a-pdf.md)).
* **The abstract note:** it shows for kept text of at most 2,500 characters. That notes 16 of the 17 stored abstract pages, misses 1, and wrongly notes no whole article.
* **Committed reports:** the 24 dev reports that could be replayed still reproduce exactly, 11 of them with a tangential card.
* **The rule is still untested on the coach's page,** which is not stored here. That is the operator's free check below, and no student cuts before it passes.
* **The runbook line is not written yet.** `v1-e42-t14` has not merged, so its step is not here to add to ([what is left for the sync](#operator-follow-ups)).

The proposal the PM ruled on follows, unchanged, from *Questions for the PM* to section 10. The build is reported after it.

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
| `a-page-with-no-article-text-is-refused` | Built | Its deploys and the coach's check are open |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal, with its counts, ruled on | PASS | Proposal `ffa0619`. Rulings of 2026-12-26, listed under Deviations |
| ac2: refused before any model call, everywhere, and an automatic cut goes on | PASS | `cut`: `test_cut_command.py`. `find` and `search --auto-cut`: `test_find_command.py`. `daily --auto-cut`: `test_daily_command.py`. Worker: `test_cut_job_worker.py`. Each asserts that no model was asked about the page |
| ac3: no stored page that holds its article is refused; short real articles still cut | PASS | [pages-that-show-a-pdf.md](../data/pages-that-show-a-pdf.md): 0 of 271. Made-up articles just over the minimum, and beside a PDF, in `test_page_pdf.py` |
| ac4: an answer that does not support the need is no card; partial and direct are as today | PASS | `test_card_service.py`, `test_batch_cut_service.py`, `test_cut_job_runner.py`, `test_cut_command.py` |
| ac5: the coach approved the sentences; the tub is deployed first, or an old one copes | NOT RUN | The sentences are approved (2026-12-26). The runbook step waits for `v1-e42-t14`, and the deploys are the operator's |
| ac6: an empty 202 or 200, and a page with a line or two | PASS | `test_a_response_with_no_article_in_it_says_so_in_plain_words_and_asks_no_model` and the tests on `access.py` |

## Each new behaviour, shown failing first

| Behaviour | How it failed |
|---|---|
| Part 3: the plain reasons, no traceback, no library log | 15 of the new cases failed on the code before it: the old words, the traceback, the log lines |
| The PDF rule and the abstract note, in `test_page_pdf.py` | 24 of 42 failed on a skeleton that did nothing. The rest hold what must not change |
| A stored page refused with no request, and its PDF's address | 2 failed: the old snapshot was the answer, and no address was given |
| `cut` prints the declared address | Failed: no `pdf_link` |
| `find`, both automatic cuts, and `cut` pass the page over | The shared rule was already written, so it was switched off: 5 failed, each by asking a model about the page |
| The worker and the web's code for a PDF | Failed as `ARTICLE_NOT_READABLE` |
| The note in `cut`, in a job's record and on the student's page | 4 failed: the note was missing or lost |
| A tangential answer makes no card (service, `cut`, batch, runner) | 7 failed before the rule: a card was made or underlining was asked for. The service's own test first failed on a wrong name in the test, so it was shown failing again with the rule switched off |
| An eval's row for a card not made, and old replays | Shown with the rule switched off (2 failed), then with the old-report check switched off (1 failed) |
| Pasted text is never judged | Passes before and after: pasted text never reaches the rule. The test keeps it so |

## Checks run

| Check | Result |
|---|---|
| Affected set, first run (`hard_stop.py 600 ... --run --slow`) | Stopped at 600 seconds with 81% of 28,444 tests done and 1 failure, whose name the stop hid |
| Affected set, second run, after the docstring was taken back (671 of 951 test files) | Stopped at 600 seconds, 96% through its fast tests. 7 failures, all caused by a plugin I had added to record failures: the two files pass by name without it (54 tests) |
| `packages/debate_api/tests/browser/test_cut_page_in_chromium.py`, by name | 3 passed |
| **Left to the pull request's CI, which must be green before the merge** | The last 4% of the affected set, its other slow tests, `tests/smoke` and `packages/debate_cli/tests/bucket_mode` |
| `ruff check`, `ruff format --check` | Clean |
| `pyright`, whole project | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept; 91 handlers within the limit |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions`, `export_schemas.py --check` | OK |
| Every test of the card and cite evals (`tests/evals/card_spans`, `tests/evals/cites`) | Pass. No recording was edited |
| 32 committed dev card reports, replayed offline from the Mac's saved answers | 24 reproduce. The other 8 were already records that cannot replay |
| The whole extraction of each of the 271 stored web pages, `html-4` against `html-3`, cite candidates included | Identical, so no cite changes through this task |

**Not run:** the committed reports that hold held-out cards were not replayed, because the spec keeps held-out answers closed. They take the same path as the dev ones.

## Files changed

* **The rule:** `integrations/page_pdf.py` (new), `html_extractor.py`, `retrieval/access.py`, `retrieval/extraction.py`, `application/article_service.py`.
* **Library logs:** `integrations/library_logs.py` (new).
* **The note:** `retrieval/passage_check.py`, `integrations/page_blocks.py`, the CLI's `card_notes.py`, the web's `cut_pages.py` and `cut_job.html`. No stylesheet changed.
* **The web's record:** `cut_jobs/record.py`, `runner.py`, `limits.py`, `page_words.py` and the DynamoDB store.
* **Part 2:** `card_service.py`, `card_types.py`, `card_notes.py`, and the card eval's `runner.py`, `report.py` and `run_card_span_eval.py`.
* **Documents:** `docs/data/pages-that-show-a-pdf.md` (new), `docs/data/card-span-committed-reports.md`, `docs/guides/daily-digests.md`, and the `fetch` result's schema.

## Tests added and removed

* **Added: 30 test functions, about 80 cases,** 41 of them in `test_page_pdf.py`. They take about 26 seconds in one process.
* **Removed: 2 cases,** v1-e09-t60's tangential sentence and its result. One test of a web message became a case of the new one that holds all the approved words.
* **Changed:** v1-e09-t60's one-line test uses a partial need, and two tests expect the new words for a page with almost no text.

## Deviations from the spec

**The PM's rulings of 2026-12-26, which the next spec batch writes in:**

* **The rule** is section 1's, with four conditions. Another reason for refusing a page wins over the PDF reason. The viewer whose address hides the PDF's is tested. Only a page with a PDF loses words. Pasted text is never judged.
* **Abstracts:** 500 characters or more is still a card, with the note (the coach). Under 500 beside a PDF is refused.
* **Words:** B on the web (the coach), A in `cut` (the PM). `cut` may print the address the page declares.
* **Following the link, catalogue pages and the $0.57 test** are not in this task.
* **Stored pages** are judged again under `html-4`, with no request.
* **Part 2 is way (a):** tangential makes no card, and partial and direct are unchanged.

**The spec's cause (3) is out of date** since v1-e09-t60: code already read `need_alignment`, for a note.

**Done differently from the proposal or the rulings:**

* **Help text is matched more narrowly than drafted.** A sentence about the browser alone counts as the site's help only beside one about the PDF. Otherwise an article about browsers could lose a sentence.
* **The note is said by `cut` alone among the commands,** as ruled. `find` and the automatic cuts do not show it.
* **The note travels inside the job record's existing `passage_check` entry,** and only when true. An older tub ignores it. No new stage or other value was added.
* **The runbook is not edited,** because `v1-e42-t14`'s step is not on dev yet.
* **The affected set was run twice, and neither run finished.** The first took in every test because of a changed docstring in the `domain` package, which I then took back. Its one failure has no name. The second run met no failure of this task's.

## Decisions and assumptions

* **A card not made counts as `refused` in an eval report,** with the reason `EVIDENCE_DOES_NOT_SUPPORT_NEED` and no score. The promotion gate allows no more refused cards than the baseline, so a candidate that says tangential more often than prod can fail on that. None of the newest saved dev answers is tangential.
* **An old report is recognised by its own rows,** so no committed report was edited and none needs a new field. `--cut-unsupported-needs` replays any other saved answers the old way.
* **A `--cuts-only` eval run still scores a tangential cut,** because it makes no cards.
* **One made-up eval card changed from tangential to partial,** so the tests that count its scores by hand still hold. The new rule has tests of its own.
* **What I opened for the proposal:** the text of 19 short dev store pages, to say which hold an article. No held-out answer or score was looked at.
* **"Good cut" in section 8 means a selection F1 of 0.5 or more** against the labels of the golden version each report was scored on.

## Operator follow-ups

1. **The coach's free check, once this is on dev.** Run `debate-research cut` from a dev checkout, on the journal page that caused this, with any need. **It must be refused with "This page shows its article as a PDF, so there is no article text here to cut", before any model call.** It costs nothing when it is refused. No student is given cutting until it has passed. If it is not refused, send the PM the exit code and the first line, without the page's link.
2. **Deploy the tub before the worker, in dev and then in prod.** The tub must hold `v1-e42-t14`. An older one cannot read this task's two new codes, and one job that ended with either would take down that student's Cut a card page for up to seven days.
3. **When this branch and `v1-e42-t14` are both on dev,** its step in `docs/runbooks/cut-worker.md` ("The tub goes before the worker") gains one sentence: "The same holds for `v1-e09-t70`'s two outcomes, `ARTICLE_IN_PDF` and `ARTICLE_DOES_NOT_SUPPORT`." Whichever branch syncs second adds it.

**What that sync will meet:** a trial merge with `v1-e42-t14` at `151900f` conflicts in two files, `cut_jobs/record.py` and `test_cut_job_record.py`, where both add codes side by side. Keep both sets. Dev and `v1-e09-t71` merge with no conflict.

## Follow-up work

* **Follow a journal page's declared PDF link, with the cite from the page** (section 7). The PM files it.
* **The $0.57 test** of how often tangential catches an article that does not support the need (section 8). No runner was built.
* **Catalogue pages:** 5 stored pages hold only a record of a document, with no article text and no PDF sign. No card was cut from any.
* **Help text in a language other than English** is not recognised, so such a page can still pass.

## After the merge

**2026-12-27, the coach's free check: passed.** On dev at `4981b127`, `debate-research cut` on the journal page that caused this task was refused with the sentence that the page shows its article as a PDF. The exit code was 3, and no model was called. This was the operator's first follow-up. The deploys are still open, so the phase stays InProgress.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted as a partial merge, read at `3fb5ab7f`. The phase stays InProgress with ac5 open: the coach's free check on the real page, and the deploys with the tub first.

* **Built as ruled.** The coach's two answers are in: an abstract of 500 characters or more is still a card, with the note, and the web has version B's words. Another reason for a refusal wins over the PDF reason, only a page with a PDF loses words, pasted text is never judged, and the 500-character minimum is unchanged. A tangential answer ends before underlining. Partial and direct are as before.
* **The deviations are fine.** Matching help more narrowly than drafted is the safer side. The note inside `passage_check` is safe for an older tub, which ignores it.
* **Joined with dev at `6d32eec8`, which holds `v1-e42-t14`.** The PM made that merge. The conflicts were the two the report names, `record.py` and `test_cut_job_record.py`, and all four outcomes stay. `docs/runbooks/cut-worker.md` now names this task's two outcomes in `v1-e42-t14`'s step, so the third operator follow-up is done.
* **Tests on the joined code, in the PM's container:** 8,882 of the core, worker, command and page tests passed, and 3,301 of the evals, specs, docs, architecture and tub tests. Two failed, `test_a_bundle_holds_the_manifests_and_a_compacted_database_and_nothing_else` and `test_a_run_that_cannot_write_its_digest_marks_nothing_seen`. Both fail the same way there on dev without this branch. Types, imports, links, specs and schemas pass. The browser tests, `tests/smoke` and `bucket_mode` were not run and are the pull request's CI.
* **Tried by the PM on ten more made-up pages,** with and without a declared PDF. Six shapes of the common journal page were refused both ways, and a long article beside its PDF was read. Three limits, none a reason to hold the merge:
  * A page that loads its PDF only by script, or only links to it, and declares none in its tags is still read as an article.
  * Help text padded with about 500 characters of other site text, such as sign-in and license lines, still passes.
  * So the coach's page may not be caught. **The free check decides that, and no student is given cutting before it passes.**
* **Not checked by the PM:** the counts over the 271 stored pages, which are on the coach's Mac, and the 24 replayed reports.
