# Session report: v1-e09-t41-cites-come-from-the-page-that-states-them

| | |
|---|---|
| Task | `v1-e09-t41-cites-come-from-the-page-that-states-them` — A cite comes from the page that states it: arXiv papers, report PDFs, and authors the model may not overwrite |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t41-cites-come-from-the-page-that-states-them.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t41-cites-come-from-the-page-that-states-them.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t41-cites-come-from-the-page-that-states-them` |
| Session status | COMPLETE |

## Summary

All five fixes are built as ruled on 2026-12-24. An arXiv link takes its cite from the paper's abstract page,
the model step can no longer undo right authors, and report PDFs, the author tag and reference dates are read
as the spec asks.

**On the second set the cite score rises from 0.667 to 0.862**, +0.195 with an interval of [+0.054, +0.366], and no
card's score falls. On the 30 golden cards it goes from 0.749 to 0.756, and no field falls. Every integrity count is 0.

The second set shows these faults fixed. It does not show the accuracy to expect: its 13 pages were picked because
their cites were wrong, and the fixes were written while looking at them.

The coach confirmed the gold and the operator recorded the model step on 2026-12-24, so every criterion passes and
the Goal is `Succeeded`.

The second set's sources are not in this repository. Cases are named here by number only. The key, the gold
and the first draft of this report are on the operator's Mac, outside every checkout.

## What the replay showed

Method: scratch scripts outside the repo, with the network blocked, read the local dev store without writing
to it. They ran today's harvester on the stored bytes of the 13 pages behind the coach's 14 cards of 2026-12-23.

| Cases | Kind of page | Cause confirmed |
|---|---|---|
| 05, 07 | arXiv HTML | The page states no author in any form the harvester reads. Case 07's date was an "Accessed" date from its reference list, found by htmldate. |
| 06 | repository record | The names were replaced with link text. The harvester's byline reader made that candidate, and the model picked it by number, which nothing checked. |
| 09 | arXiv abstract page | The page also gives a journal DOI, so Crossref supplied the journal version's authors, name and date. The model went back to the preprint's authors and date, and the journal's name stayed. |
| 13 | arXiv PDF | The file's `/Author` property names someone page 1 does not. |
| 11 | report PDF | No title or author property. Page 1 has the title in its largest type and a "By" line. Its month was missed because it is in capitals. |
| 10, 12 | news sites | The cXense tag names the right authors and JSON-LD does not. It was also right on a third stored page. |

## The rulings (PM, 2026-12-24)

| Question | Ruling |
|---|---|
| P1 | A field code reads from an arXiv abstract page is verified, when the platform retrieved both pages and the abstract page states the link's own arXiv id. |
| P2, C2 | The publication is `arXiv:<id>`, never the journal, with no DOI lookup. The date is the first submission's only. |
| P3 | Abstract pages are kept in a store beside the Crossref cache. No snapshot changes. |
| P4 | The model may drop a verified author without naming anyone new. The result is unverified. |
| P5 | The cXense tag outranks JSON-LD for authors, below Crossref. |
| P6 | "Last, First" names are turned round when a cite is printed. The stored value does not change. |
| P7 | A PDF's `/Author` is used only when page 1 states that surname. |
| P8 | `cite.choose` stays at 1.0.0. The scorer gains `--model-mode fill`. |
| P9 | arXiv cites for students' web cuts are a later task. |
| P10, C6 | The sources stay out of the repository. The gold stays on the Mac, and CI does not score the set. |
| C3 | More than ten authors print as the first plus "et al." |
| C4, C5 | Settled, in the private gold. |
| C1 | The arXiv values were settled from the three saved pages. The coach confirmed the rest on 2026-12-24. |

## What was built

| Fix | What it does | Where |
|---|---|---|
| 1. arXiv | Any arXiv or ar5iv link takes its authors, title, publication and first submission date from the abstract page, and looks up no DOI. The page is believed only when it states the link's own arXiv id. It is saved once and read again without a request. When it cannot be read, the card is still cut with today's cite and the `CITATION_UNVERIFIED` reason says why. | `retrieval/arxiv_abstract.py`, `application/ports/cite_pages.py`, `integrations/cite_pages.py`, `application/citation_service.py`, `application/card_service.py`, `debate_cli/container.py` |
| 2. The model step | The same people in another order leave the verified field as it was. A listed candidate holding link text or a signed name is refused. Correcting, adding and dropping an author still work, and the result is unverified. | `application/cite_choice.py`, `retrieval/author_names.py` |
| 3. The author tag | `cXenseParse:author` outranks JSON-LD, below Crossref, when it holds full names of people. | `retrieval/citation_harvest.py` |
| 4. Report PDFs | The first page's title and "By" line come above the file's properties. `/Author` counts only when page 1 states that surname. | `retrieval/report_cover.py`, `integrations/pdf_extractor.py` |
| 5. Reference dates | Reference lists are left out before a page's date is looked for, and "Accessed" dates are skipped on a PDF's first page. | `integrations/html_extractor.py`, `integrations/pdf_extractor.py` |
| Printing | "Last, First" is turned round (P6). More than ten authors print as the first plus "et al." (C3). | `application/citation_service.py` |
| The second set | `run_cite_eval.py --set arxiv-and-reports` reads everything from a folder outside every checkout and says what is missing. `--model-mode fill` records only answers not yet recorded. | `tests/evals/cites/second_set.py`, `tests/evals/cites/fill_router.py`, `scripts/run_cite_eval.py` |

`cut` asks for the abstract page with the fetcher it already uses, so the same robots, address and pacing
rules apply. Students' web cuts are unchanged (P9).

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal is ruled on, and the coach confirms the second set's gold | PASS | The rulings are above. The coach confirmed all 13 gold cites on 2026-12-24, after checking the six with a marked value (cases 03, 04, 06, 07, 09, 11). A run now reports 0 unconfirmed. |
| ac2: every form of an arXiv link takes its cite from the abstract page, and an unreadable one leaves the cut working with a warning, by tests shown failing first | PASS | `test_arxiv_cites.py`: 11 of 12 cases failed before the service was wired, each for a missing value or warning. The twelfth (a user's own text) passed and stays as a guard. `test_arxiv_links.py` covers the link forms and look-alike hosts. Two tests in `test_cut_command.py` cut through the real command: one page asked for once across two cuts, and one refused with HTTP 403. With the link rule switched off in a scratch copy, the seven real link forms and both `cut` tests fail; the eight other link cases expect no link or test the address, and pass. |
| ac3: the model cannot replace verified authors as described and can still correct one; the author tag, a PDF's first page and reference dates are read, by tests shown failing first | PASS | Run against the unchanged code: 22 failed and 247 passed. 19 failed for the reason they name. Three expected the wrong field list and were corrected. |
| ac4: the second set's score rises over today's; no golden field falls by more than 0.02; integrity 0; figures in `docs/data/cite-accuracy.md` | PASS | `run_cite_eval.py --compare`: second set 0.667 → 0.862, +0.195 [+0.054, +0.366]. Golden cards, against `cite.choose-1.0.0__all.json`: title +0.033, every other field 0. Integrity 0 in all four reports. The figures are in [`docs/data/cite-accuracy.md`](../data/cite-accuracy.md#cites-from-the-page-that-states-them-v1-e09-t41). The prompt's version did not change. |
| Node command: `uv run pytest packages/debate_core/tests tests/evals -k "cite or citation or harvest"` | PASS | 1,699 passed, 2 expected failures, in 19 s (run with four workers). |

### Deliberate breaks

15 rules were each broken in a scratch copy and the seven test files for this work run against them. 13 were
caught by the test that names the rule. Two survived:

* the article's own stored DOI could still be looked up for an arXiv link. The journal test now covers it,
  and fails when the rule is removed;
* accepting any `[vN]` line as the first version. The first such line on the page is always v1, so nothing changes.

## Other checks

| Check | Result |
|---|---|
| Affected set, `scripts/affected_tests.py --run --slow` (187 test files) | 5,859 passed and 4 failed in 463 s; the 12 slow tests passed. The four failures were the pinned lists of integrations in `test_doctor.py` and `test_installation.py`, which now name `cite_pages`. Both files then passed when run by name (77 passed with one other file). The whole set was not run again. |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` |
| ruff check, ruff format, pyright (whole project), lint-imports, `check_thin_handlers.py` | clean; 24 import contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |
| Sources' names in the branch: `git log -p origin/dev..HEAD` against the private list | no hits for any of its 77 terms, after the last commit; the same search over the private copy of the first draft finds them |

**Tests added: 31 functions. Removed: none.** Three existing files changed: a PDF test whose page 1 now states
the author, since ruling P7 needs that, and the two pinned lists above. The new tests take about 4 seconds, most of it two real `cut` runs and one replayed eval.

## Deviations and things to know

* **Fix 2 also changes the harvester.** Case 06's link text reached the model as a candidate the harvester had
  made, so signs and link text are dropped there as well as refused in the model step.
* **Fix 4 is narrower than the spec.** Large type on page 1 is taken as the title only above a "By" line, or at
  18 points or more when the file states no title. The wider rule would have broken golden card ld-009.
* **An arXiv cite with no readable `[v1]` line has no date.** No other date on the page is used.
* **The abstract page's journal is never read,** so a paper later published still cites as arXiv.
* **pypdf prints its "fontTools is required" message twice as often** on some PDFs, because page 1 is read twice.
  It was already printed before this work.

## Files shared with other sessions

| Session | Files |
|---|---|
| `v1-e09-t43` | `application/card_service.py` (`cut_card`'s reasons and `failures_of`), `packages/debate_cli/README.md`, `packages/debate_cli/tests/test_cut_command.py` |
| `v1-e09-t44` | `integrations/html_extractor.py`, `integrations/pdf_extractor.py`, `packages/debate_cli/README.md` |
| `v1-e42-t09` | `packages/debate_cli/src/debate_cli/container.py` (the article fetcher is built once and shared) |

`config/profiles/dev.toml`, the prompts and `debate_workers` are unchanged.

## Left for later tasks

* **`v1-e09-t42` (credentials):** its field fits beside `author_credentials` in `CitationCandidates`. arXiv's
  abstract pages state no employer.
* **`v1-e42-t10`:** passing `cite_pages` to the cut worker's `CitationService` gives students' cuts fix 1.
* **A paper fetched as its abstract page first** is cut from that snapshot for a week, so the card quotes the abstract.
* **An author tag that joins names with commas** and names no separator is not split.

## The operator's recordings

Three recordings of `cite.choose` 1.0.0 on dev's Haiku 4.5, 2026-12-24. Each ended `record exit=0`, and the session
replayed each one offline to identical cards and scores.

| Recording | Arm | Code | New answers |
|---|---|---|---|
| The second set before the fixes | `today` | `2427b7a` | 13 |
| The second set after them | `after-the-fixes` | `c51156b` | 8 |
| The golden cards | `cite.choose-1.0.0-from-the-page-that-states-it` | `c51156b` | 1 (ld-009) |

They took 22 calls and 9 repairs, 83,017 tokens in and 6,403 out: about $0.12 at the prices in
`docs/data/cite-accuracy.md`, worked out from the recorded token counts.

## After the sync with `v1-e09-t43`

Rebased onto `origin/dev` at `c8fe3ab` on 2026-12-25 with `scripts/task sync`, after the PM's review below. That
brought in `v1-e09-t43`, `v1-e09-t26` and the 1.2.0 version change.

**One conflict,** in `application/card_service.py`, where `cut_card` builds its `CutResult`. Both sides are kept: this
branch's `reasons` with `page_warning`, and `v1-e09-t43`'s `characters_joined`. `failures_of` keeps its `page_warning`
parameter.

**Two files merged by themselves** and were checked. `test_cut_command.py` has `v1-e09-t43`'s evidence, its empty
`omitted_ranges` assertion and its joined-characters test, beside the two arXiv tests. The CLI README has both tasks'
paragraphs. Nothing `dev` had was lost from either.

| Check on the rebased branch | Result |
|---|---|
| The nine named test files and folders | 545 passed |
| Affected set, `scripts/affected_tests.py --run --slow` (219 test files) | 7,797 passed, 2 expected failures, in 266 s; the 12 slow tests passed. This is the full run that was missing after the four fixes above. |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` (16 files, 198 tests) |
| Integrations the container imports | 53, counted from `container.py` and equal to the pinned list name for name |
| ruff check and format, pyright (whole project), lint-imports, `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | clean |
| The recorded answers replayed offline | the same cards and scores: 0.862 on the second set and 0.756 on the golden cards |
| Sources' names: `git log -p origin/dev..HEAD` for the 77 private terms, after the last commit | no hits |

**Commit ids.** The rebase gave this branch's commits new ids. The figures and the committed reports keep the ids they
were run at: `2427b7a` is now `40b99a5`, `2c1a298` is `5ca7938`, and `c51156b` is `36d6e9e`. The code of this task in
them is the same.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-24

**Notes:** Accepted as complete. The code and tests were read on the branch, and no test was run for this review.

* **ac1 to ac4 pass, and the Goal is Succeeded.** The PM's and the coach's rulings are in the code as listed.
* **The sources are private.** A search of every commit after dev, messages included, found none of the second set's names, titles or addresses. The first draft's commit is not part of this branch and was never pushed.
* **arXiv:** the abstract page is believed only when it states the link's own id. When it can't be read, the card is still cut and the reason says why.
* **The model step:** the same people in another order or spelling leave verified authors as they were. A real correction is still taken, unverified. So is a wrong one that names other people: the mark is the safeguard there, as ruled.
* **No assertion was weakened.** Two pinned counts went from 52 to 53, and one PDF test's first page now states its author, which ruling P7 needs.
* **The golden figures match the committed reports:** 0.749 to 0.756, integrity 0. Only ld-009 and pf-014 changed, and no field of any card fell.
* **Not checked:** the second set's 0.667 to 0.862, because its reports are only on the coach's Mac (the averages in `cite-accuracy.md` do add up); the privacy search used the PM's own list of terms, not the session's 77; the deliberate breaks and the test results are the report's.
* **The whole affected set was not run again** after its 4 failures were fixed, so the pull request's `ci` must be green.
* **Merge order:** not before the promotion is done. `v1-e09-t43` goes first. The two conflict in one place, the `CutResult` built in `card_service.py`: keep this branch's `reasons` with `page_warning`, and `v1-e09-t43`'s `characters_joined`.
