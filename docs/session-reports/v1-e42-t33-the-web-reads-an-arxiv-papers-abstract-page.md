# Session report: v1-e42-t33-the-web-reads-an-arxiv-papers-abstract-page

| | |
|---|---|
| Task | `v1-e42-t33-the-web-reads-an-arxiv-papers-abstract-page` — The web reads an arXiv paper's abstract page, as the command line does |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t33-the-web-reads-an-arxiv-papers-abstract-page.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t33-the-web-reads-an-arxiv-papers-abstract-page.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t33-the-web-reads-an-arxiv-papers-abstract-page` |
| Session status | PARTIAL (built; `ac4` is the operator's, after the deploy) |

## Summary

A web cut of an arXiv PDF now takes its authors, title, date and publication from the paper's abstract page, as `cut` does. On one made-up
paper the two cites are equal in every field, and the web card is verified with no gap. When the page can't be read, the card is the
one the web gave before. Nothing changes for any other source.

The fix is small: the worker gives its `CitationService` the command line's own `FileCitePages`, behind a watcher that applies the job's limits.
**No permission, memory, time limit, image recipe, cap, prompt or setting changes.** The worker's code does, so it needs a deploy.

**The Goal stays InProgress.** `ac4` is the operator's check in dev.

**Look first at** [how the page is counted](#how-the-page-is-counted). One job can now make up to 12 fetches, 10 of them articles.
That follows from your condition 3, and it is [the one question](#question-for-the-pm).

## How the page is counted

**Before this task.** `WatchedArticles` added one for each article it started to fetch, readable or not, and refused the next once it had 10
(`MAX_ARTICLES_FETCHED`) or once 3 had been cut. A redirect, robots.txt and the Crossref lookup were not counted, and still are not.

**Now.** One count for the job, `JobFetches`, holds its articles and its cite pages.

| Asked for | Allowed while |
|---|---|
| An abstract page | Articles and pages together are under 10, **and** minute 8 has not passed |
| An article | As before: articles alone are under 10, fewer than 3 were cut, minute 8 has not passed and cutting is on |

So the page gives way to the articles, and the articles never give way to the page. The most is 12 fetches: two papers read early, each with its page and each card failing,
and then articles up to the tenth. A third page is refused by then.

**Time.** The page is given up after 15 seconds, the limit `v1-e09-t42` already has for pages read for a cite (`LINKED_PAGES_SECONDS`).
Without it, a page that hangs could use minutes of the job.

**What is left of "never takes an article's place".** By count, never. By time, a page can take up to 15 seconds. If its card then fails, an article that
would have started just before minute 8 can miss it. Closing that would need a later deadline, which is a cap raised.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-web-reads-arxiv-abstract-pages` | Done | Its command, run as two parts side by side under 115 s each: core 1,330 passed, workers 185 passed. One worker test was added after that and passes |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the web's cite takes title, authors and date as the command line does | PASS | `test_a_cut_job_cites_an_arxiv_pdf_as_the_cut_command_cites_it` runs both. Shown failing first |
| ac2: the page counts, follows the fetcher's rules, and goes with the job | PASS | Count: `test_a_cut_jobs_cite_page_counts_with_its_articles_and_takes_the_place_of_none`. Time: `test_a_cut_job_asks_for_a_cite_page_once_before_minute_eight_and_waits_fifteen_seconds`. Rules and folder: `test_cut_job_arxiv_page.py` and `test_cut_job_requests.py` |
| ac3: refused, missing or slow, the job ends with today's card | PASS | `test_cut_job_arxiv_page.py`, seven ways. Shown failing first, but for the robots.txt case ([below](#shown-failing-first)) |
| ac4: one arXiv paper cut in dev has a verified cite | NOT RUN | The operator's, [after the deploy](#operator-follow-ups) |
| Node command | PASS | As above |

## The PM's conditions

| Condition | Evidence |
|---|---|
| 1. No second copy | `citation_service.py`, `arxiv_abstract.py` and `integrations/cite_pages.py` are unchanged. The worker builds `FileCitePages` |
| 2. The job's own fetcher | The same `HttpArticleFetcher` object. Through the real connection pool, an arXiv job asks for robots.txt, the PDF and the abstract page, each at the checked address. A page is not asked for when robots.txt refuses it or its host leads inside a network. One over 5 MB is dropped. The 1-second pacing is the fetcher's own; no test here measures it for this page |
| 3. Counted, and never in an article's place | [Above](#how-the-page-is-counted) |
| 4. One try, no new sentence | A 503 is asked for once. The manifest and Word file hold no reason: compared with the old code's, they are the same. robots.txt keeps its own retries, inside the 15 seconds |
| 5. In the job's folder | `cite-pages/` in the job's temporary folder, beside its articles, Crossref answers and database. The job keeps its documents nowhere else on the worker. A test sees the file there during the job and an empty parent after it. No count of fetches is kept in the record today, so none is added. The record, the audit and the log hold no title, name or page address |
| 6. Once, and nothing more elsewhere | A news page, a journal PDF with a DOI, and a page linking its author's own page each make exactly the requests they did. The last is a page the command line may follow, when its model step for cites is on. The worker has no such step |
| 7. Equal to the command line | Every field of the cite but `accessed_at`, which is when each run fetched the PDF |
| 8. Permissions, memory, time, image | None changes, and no Terraform is touched. The function keeps its 2,048 MB and 900 s. The page is at most 5 MB, less than a PDF's own reading holds. That is reasoning, not a measurement. The image is built by the same recipe with the new code |

The finished card keeps the abstract page's address in the `raw` of its cite's fields, as a command line card does. That is the card, not the job's record.

### Shown failing first

| Run | Result |
|---|---|
| The worker with no page reader | The command-line comparison, the request check, the folder check and 5 of the 6 unreadable pages failed. **The robots.txt case passed**, because a page never asked for looks the same as one robots.txt refuses. In these runs the gaps already matched, so they are what the web gave before |
| A page reader with no limits | The busy page was asked for again. The count's "none left" and all three time cases failed |
| The slow page, with no limit on the wait | Failed: the job waited 20 seconds and used the page |

**Nine rules were then broken one at a time, and each was caught**: pages left out of the count, no count, a page displacing an article, no minute 8, a longer wait,
a second try, another folder, no watcher, and the author's own page read too. The first needed a case I had missed, now added.

### Old code and new, compared

Ten jobs were run on the code before this branch and on the new code. Compared: ending, cost, gaps, card, Word file text, model calls and requests, without each run's own ids and times.

| Job | Different |
|---|---|
| A sentence, a news page, a journal PDF, a think tank's page, a government PDF, a press release | Nothing |
| An arXiv PDF whose page is missing, busy or another paper's | One more request |
| An arXiv PDF whose page is read | The cite, now with no gap, and one more request |

## Other checks

| Check | Result |
|---|---|
| Affected set, `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | Exit 0. 122 of 987 test files: 3,717 passed in 228 s. The slow part found no test left to run in its 2 files (pytest exit 5, which the script counts as passed) |
| `ruff check`, `ruff format --check`, `pyright` (whole project) | Clean; 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 kept, 0 broken; OK |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |
| Runbook tests (`test_tub_cut_runbook.py`, `test_cutting_access_runbook.py`) | 92 passed |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed |

## Files changed

- `debate_core/application/cut_jobs/limits.py`, `runner.py`: the job's one count, and `WatchedCitePages`.
- `debate_workers/container.py`: the page reader, given to the cite's service.
- `docs/adr/0021`, `docs/runbooks/cut-worker.md`, `packages/debate_workers/README.md`: a few lines on what is read, sent and removed.
- Tests: `test_cut_job_limits.py`, `test_cut_job_runner.py`, `test_cut_job_parity.py`, `test_cut_job_requests.py`, and new `test_cut_job_arxiv_page.py` with its made-up
  paper in `arxiv_paper.py`. One other test's stand-in takes the new argument.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6 functions, 16 cases, and 2 more cases of the request check | None | About 7, in one process |

## Deviations from the spec

None.

## Decisions and assumptions

- **15 seconds** is my choice within "slow". It reuses a limit you ruled on 2026-12-25 for the same kind of page.
- **The policy is unchanged.** Its "a publisher receives a request for its page" holds for the abstract page. ADR-0021's tables of what is sent and kept now name it.
- **A link to ar5iv** also reads its page on arxiv.org, as on the command line.

## Question for the PM

**May a job make up to 12 fetches when pages are among them?** Ten articles stay the most.

1. **Yes, as built (recommended).** It is the only way a page can be counted and still never cost an article. Passing 10 takes two arXiv papers whose cards both fail, and then more articles.
2. **Ten in all.** After a page is read, the tenth article may be refused. That breaks "never in an article's place", and is a one-line change.

## Operator follow-ups

After the merge, not on a Wednesday:

1. Deploy the worker to dev by [the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys). No Terraform is planned or applied.
2. Do [the trial cut in dev](../runbooks/cut-worker.md#a-trial-cut-in-dev), about $0.10. In its step 2, paste the link of the PDF of any arXiv paper you choose.
3. **Success:** the card's page shows the paper's authors, title and first submission date, with no `[ADD` in the cite and no cite warning. Compare them with the paper's abstract page.
4. Tell the PM whether it passed. Don't write down the paper, its link or your sentence.

If the cite has a gap, the page was not read. The log does not say why, so cut one other paper before reporting it.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial. `ac1` to `ac3` pass, and `ac4` is the operator's check in dev after the deploy. The Goal stays `InProgress` until then.

- **The code was read against the eight conditions.** The worker uses the command line's own page reader and the job's own fetcher, asks once, and falls back to today's card whenever the page can't be read.
- **Checked by the PM, joined with dev at 9ce3efa.** 1,743 tests passed: all of `debate_workers`, the cut job and cite tests of `debate_core`, and the document, spec and architecture tests. The pull request's `ci` covers the rest and must be green before the merge.
- **Six faults planted by the PM, all caught:** pages left out of the count, a page taking an article's place, a second try, no 15-second limit, no minute 8, and a page kept outside the job's folder.
- **The question: yes, 12 fetches as built.** Articles still stop at 10, and a page is never asked for once articles and pages together reach 10. An abstract page costs no model call.
- **Minute 8 stays as it is.** A slow page can delay the next article by at most 15 seconds. That matters only when the page was slow, its card failed, and the next article was due in those same seconds. A later deadline would take time from every cut to save that one.
- **The deploy:** no Terraform, permission or setting changes. The worker needs a deploy, by the runbook's order.
