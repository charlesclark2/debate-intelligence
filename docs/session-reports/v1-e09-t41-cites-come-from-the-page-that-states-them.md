# Session report: v1-e09-t41-cites-come-from-the-page-that-states-them

| | |
|---|---|
| Task | `v1-e09-t41-cites-come-from-the-page-that-states-them` — A cite comes from the page that states it: arXiv papers, report PDFs, and authors the model may not overwrite |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t41-cites-come-from-the-page-that-states-them.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t41-cites-come-from-the-page-that-states-them.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t41-cites-come-from-the-page-that-states-them` |
| Session status | PARTIAL: built and tested; waits for the coach to confirm the gold and the operator to record the model step |

## Summary

All five fixes are built as ruled on 2026-12-24. An arXiv link takes its cite from the paper's abstract page,
the model step can no longer undo right authors, and report PDFs, the author tag and reference dates are read
as the spec asks.

On the 30 golden cards, with no model, no field falls and the cite score goes from 0.672 to 0.678. The second
set has no score to report until the coach confirms its gold.

**The Goal stays `InProgress`.** Two criteria need other people: the coach's confirmation (ac1) and three
recordings by the operator, about $0.11 in all (ac4).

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
| C1 | Open: the coach still has to confirm the marked values that are not from arXiv. No final score on this set until then. |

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
| ac1: the proposal is ruled on, and the coach confirms the second set's gold | NOT RUN | The rulings are above. The arXiv values are settled from the three saved pages. None of the 13 gold cites is confirmed yet, and six carry a value to check (cases 03, 04, 06, 07, 09, 11). |
| ac2: every form of an arXiv link takes its cite from the abstract page, and an unreadable one leaves the cut working with a warning, by tests shown failing first | PASS | `test_arxiv_cites.py`: 11 of 12 cases failed before the service was wired, each for a missing value or warning. The twelfth (a user's own text) passed and stays as a guard. `test_arxiv_links.py` covers the link forms and look-alike hosts. Two tests in `test_cut_command.py` cut through the real command: one page asked for once across two cuts, and one refused with HTTP 403. With the link rule switched off in a scratch copy, the seven real link forms and both `cut` tests fail; the eight other link cases expect no link or test the address, and pass. |
| ac3: the model cannot replace verified authors as described and can still correct one; the author tag, a PDF's first page and reference dates are read, by tests shown failing first | PASS | Run against the unchanged code: 22 failed and 247 passed. 19 failed for the reason they name. Three expected the wrong field list and were corrected. |
| ac4: the second set's score rises over today's; no golden field falls by more than 0.02; integrity 0; figures in `docs/data/cite-accuracy.md` | NOT RUN | Done without the model: no golden field falls (title +0.033, the rest 0) and integrity is 0 on both sets. Still needed: the operator's three recordings and the confirmed gold. |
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

Run them in this order, on any day, each from this task's worktree. Each calls Haiku 4.5 on dev and stops before any call if dev's settings are
overridden in the shell or the AWS session has expired. Success is a `record exit=0` line. If one stops part way,
run it again: it asks only for what is missing. The first two print a provisional score, which is not to be
quoted. Each should take a minute or two.

**1. The second set as cited before the fixes** (13 cards, capped at $0.25). It makes a second checkout at the
commit before any fix.

```zsh
git worktree add --detach ../v1-e09-t41-before-the-fixes 2427b7a
cd ../v1-e09-t41-before-the-fixes && uv sync --frozen --quiet --all-packages
if [ "$(git rev-parse --short=7 HEAD)" != 2427b7a ]; then echo "STOP: this is not the checkout from before the fixes"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ settings are set in this shell"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: run aws sso login --sso-session debate, then this again"; else uv run --frozen scripts/run_cite_eval.py --set arxiv-and-reports --arm today --choose 1.0.0 --model-mode fill --max-cost 0.25; echo "record exit=$?"; fi
```

**2. The second set after the fixes** (up to 13 cards, capped at $0.25).

```zsh
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ settings are set in this shell"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: run aws sso login --sso-session debate, then this again"; else uv run --frozen scripts/run_cite_eval.py --set arxiv-and-reports --arm after-the-fixes --choose 1.0.0 --model-mode fill --max-cost 0.25; echo "record exit=$?"; fi
```

**3. The golden cards** (one new answer, for ld-009; the other 29 replay; capped at $0.05).

```zsh
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ settings are set in this shell"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: run aws sso login --sso-session debate, then this again"; else uv run --frozen scripts/run_cite_eval.py --arm cite.choose-1.0.0-from-the-page-that-states-it --split all --choose 1.0.0 --model-mode fill --max-cost 0.05; echo "record exit=$?"; fi
```

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
