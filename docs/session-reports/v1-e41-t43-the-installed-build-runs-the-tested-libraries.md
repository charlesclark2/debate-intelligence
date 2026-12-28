# Session report: v1-e41-t43-the-installed-build-runs-the-tested-libraries

| | |
|---|---|
| Task | `v1-e41-t43-the-installed-build-runs-the-tested-libraries` — The installed command line runs the library versions the repository tested |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t43-the-installed-build-runs-the-tested-libraries.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t43-the-installed-build-runs-the-tested-libraries.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t43-the-installed-build-runs-the-tested-libraries` |
| Session status | BLOCKED on the PM: step 1 is done, and it met the session prompt's stop condition. Nothing of step 2 is built |

## Summary

**Installing the lock's versions today would make the coach's cuts from PDFs worse.** The lock's pypdf
(6.21.2) prints some words of a PDF in two pieces, as if "economy" were "econ omy". Of the 8 saved PDFs,
3 have this in 14 to 23 paragraphs of every 100, and a fourth in 2 paragraphs. pypdf 7.4.2, which the
coach's Mac runs now, reads all 431 of those words whole and breaks none the lock reads whole.

**Web pages are not a reason to wait.** 73 of the 76 compared pages give the same text, and the other 3
differ by a heading or two lines. A parsed caselist file and a landscape report do not change.

The session prompt says to stop and ask the PM when the lock's versions would make the cuts worse, so the
session stopped before writing any code or test. The cut worker for the web is built from the lock, so its
PDF cuts have the same broken words today. The question and a recommendation are under
[Question for the PM](#question-for-the-pm).

## The comparison

### The two sets of versions

Both sets were installed on 2026-12-27 on uv's Python 3.12.13, from this branch's own wheels, in temporary
environments outside the checkout and the operator's tool directory. "Lock" is held to `uv export` of
`uv.lock` for `debate-cli`. "Newest" is what an install takes today. It equals the operator's installed build
in every package except `regex` (2026.12.30 against 2026.12.28).

| Package | Lock | Newest |
|---|---|---|
| trafilatura | 2.3.1 | 2.4.0 |
| pypdf | 6.21.2 | 7.4.2 |
| lxml | 6.1.3 | 6.2.1 |
| lxml-html-clean | 0.4.5 | 0.4.9 |
| courlan | 1.4.0 | 1.5.0 |
| charset-normalizer | 3.5.2 | 3.5.3 |
| htmldate | 1.11.0 | 1.11.0 |
| readability-lxml | 0.9 | 0.9 |
| python-docx | 1.2.0 | 1.2.0 |
| pydantic | 2.13.5 | 2.14.4 |
| markdown-it-py | 4.2.0 | 4.4.0 |
| pyyaml | 6.0.3 | 6.0.5 |
| httpx | 0.28.1 | 0.29.0 |
| python-dateutil | 2.9.0.post0 | 4.0.0 |

The lock's set holds 73 third-party packages and the newest 69.

### What was compared

90 saved pages under `~/.debate-intelligence`, read only, with nothing fetched. They are 62 golden snapshots
(47 of them cases in the repository, 15 on disk only), the 13 sources and 3 cite pages of the second cite set,
9 author pages, and 3 pages in `cite-check-pages`.

* **2 could not be compared:** `ld-102` and `ld-103` hold one pasted text and no page. A third copy of that
  text, a `.txt` file, is not counted among the 90.
* **4 are second copies of a page already in the list,** so 84 different pages were compared: 76 web pages
  and 8 PDFs. The duplicates differ under neither set.
* Each page went through the same extractor code twice, once per set. The session read the pages and their
  snapshot records. It opened no label, score or model answer.
* The Mac's own article store (`~/.debate-research`) was not read: the task names the evals' pages only.

### The result: 11 of 84 pages differ

| Page | Kind | Characters, lock to newest | What differs | Read better by |
|---|---|---|---|---|
| `ld-009` | PDF | 28,822 to 28,726 | Lock breaks 35 words, in 26 of 190 paragraphs, and puts 51 stray spaces before a mark | Newest, clearly |
| `pf-014` | PDF | 132,483 to 131,836 | Lock breaks 123 words, in 93 of 479 paragraphs, and 261 stray spaces | Newest, clearly |
| `second-set/case-11` | PDF | 216,901 to 215,656 | Lock breaks 271 words, in 185 of 791 paragraphs, and 57 stray spaces. In 9 more paragraphs it keeps a line-end hyphen inside a word | Newest, clearly |
| `pf-018` | PDF | 71,551 to 71,567 | Lock breaks 2 words. Newest puts 24 more spaces around footnote marks | Newest, slightly |
| `pf-025` | PDF | 101,919 to 101,851 | Lock has 54 stray spaces before a mark | Newest, slightly |
| `ld-007` | PDF | 68,023 to 67,996 | Lock has 18 stray spaces before a mark | Newest, slightly |
| `second-set/case-13` | PDF | 972,520 to 972,508 | Lock has 6 stray spaces before a mark | Newest, slightly |
| `ld-018` | PDF | 11,968 to 11,973 | A scan whose own text layer runs words together. Each set separates about 45 pairs the other does not | Can't tell |
| `second-set/case-08` | web | 4,930 to 4,755 | Newest leaves out two lines that only point to videos | Newest, slightly |
| `second-set/case-07` | web | 134,203 to 134,194 | Newest leaves out one heading of 8 characters | Can't tell |
| `author-page/f7230f73` | web | 2,190 to 2,212 | Newest adds one heading over a list of other stories | Lock, slightly |

* Seven of the 8 PDFs hold the same characters in the same order under both sets: only the spaces move. The
  eighth, `second-set/case-11`, also differs in those 9 hyphens. No PDF loses a word.
* **How a broken word was counted.** Both sets hold the same letters at that place, the joined form is a
  word, and at least one piece is not. The word list is the Mac's dictionary and the words of the saved web
  pages, so the count is close and not exact. The session also looked at samples from each PDF.
* No page's title, author, date or site hint differs.

### Which package causes what

Each package was moved alone, with the rest held to the lock.

| Moved alone | Pages that change |
|---|---|
| pypdf 7.4.2 | All 8 PDFs, to exactly the newest set's text. No web page |
| pypdf 6.21.4, the last version 6 | None, so the fix is in version 7 |
| trafilatura 2.4.0 (it needs charset-normalizer 3.5.3, and courlan went to 1.5.0) | The 3 web pages, to exactly the newest set's text |
| lxml 6.2.1 with lxml-html-clean 0.4.9 | None |

**The SOCKS warning** goes away with the lock's versions: `doctor` prints it under the newest set and not
under the lock's. It comes with trafilatura 2.4.0. Moving pypdf alone does not bring it back.

### What the weekly run keeps

The new versions change neither a parsed caselist file nor a landscape report, on the test files.

* The `.docx` parser uses `lxml` for the file's XML and `pydantic` for what is stored. It does not use
  python-docx, trafilatura or pypdf. All 123 `.docx` files under `tests/` and `packages/` (121 parsed, 2
  refused) give byte-identical results under both sets.
* The landscape report is this repository's own code over `pydantic`, `pyyaml` and `markdown-it-py`. Its tests
  hold hand-written reports, and they pass under both sets: with the parser's tests, 2,498 passed and 2
  expected failures each time.
* These are test files, most of them made up. No real caselist file was compared.

## Question for the PM

**The lock's pypdf reads PDFs worse than the one the coach has now. In what order should the two changes
land?**

1. **Move pypdf alone to 7.4.2 in the lock first, then this task (recommended).** A separate small task
   changes that one line of `uv.lock`, with its own check. This session builds step 2 meanwhile, because the
   installer does not depend on which versions the lock holds. This branch merges only after that change is on
   dev. The coach's PDF cuts then never get worse, and the web's get better at its next deploy.
2. **Go on now with the lock as it is.** The coach's PDF cuts have broken words from the next install until
   the lock moves.
3. **Hold this task until the lock has moved.** Safe, and slower than the first for no gain.

What the lock change can rely on: with pypdf 7.4.2 and everything else at the lock, the PDF, web page and
page-metadata extractor tests and the retrieval tests pass (1,148). `pypdf>=6.0` in `pyproject.toml` already
allows it. Its own check still has to cover the golden cards from PDFs (`ld-007`, `ld-009` and `pf-014` in the
repository).

**Should trafilatura move too?** Recommendation: no. It changes 3 of 76 pages, one for the better, one for
the worse and one that can't be told, and it brings the SOCKS warning back.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-installed-build-runs-the-tested-lib` | Not started | Stopped after the comparison, as the session prompt says |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: against an index with a newer release, the script installs the lock's version | NOT RUN | Not built: stopped at step 1 |
| ac2: the assets hold the constraints file, a bad or missing one is refused, an older build installs and says so, and the image's script fetches it | NOT RUN | Not built: stopped at step 1 |
| ac3: the report gives the pages that differ by id, which set read each better, and whether parsed files or the landscape could change | PASS | [The comparison](#the-comparison): 11 of 84 differ, 8 PDFs and 3 web pages; parsed files and landscape unchanged |
| ac4: an install on the operator's Mac and the next image report the lock's versions | NOT RUN | The operator's, after the merge |
| Node: `uv run pytest tests/scripts -k install_channel` | NOT RUN | Nothing under it changed |

## Checks run

| Check | Result |
|---|---|
| Extraction of the 90 pages under each set | 88 extracted, 2 pasted texts refused, the same under both |
| Parser and landscape tests under each set | 2,498 passed, 2 expected failures, twice |
| Extractor and retrieval tests with pypdf 7.4.2 on the lock | 1,148 passed |
| `uv run scripts/validate_specs.py` | Exit 0: 874 files, 43 epics, 807 tasks, 24 releases |
| `scripts/check_command_blocks.py --base origin/dev`, `scripts/check_links.py` | Exit 0, both |
| The affected set, ruff, pyright, `lint-imports` | Not run: this branch changes no code, only this report |

## Files changed

* `docs/session-reports/`: this report. Nothing else.

The comparison's scripts, environments and extracted text are in the session's temporary folder and are not
committed, because they hold article text.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

* **The task stops before its build.** The spec leaves the lock alone and expects any better reading to be a
  later change. The session prompt adds a stop when the lock would make the cuts worse, and it applied.

## Decisions and assumptions

* "Large enough" was read as: broken words printed inside a card's text, in 14 to 23 paragraphs of every 100 in 3
  of the 8 PDFs.
* The golden cards' stored text was not touched, and no golden snapshot was made again.

## Operator follow-ups

None yet. The install and version blocks come with the build. The rule stands for all of them: no merge, no
install and no new image on a Wednesday, and each block will refuse one in Chicago time.

## Follow-up work

* Move pypdf to 7.4.2 in `uv.lock`, in a task of its own with its own check of the golden cards from PDFs. The
  web's cut worker (`scripts/tub_cut_deploy.sh`) installs from the lock, so it needs a deploy afterwards.
* `packages/debate_cli/README.md` also shows a plain `uv tool install` of the two wheels. It takes the newest
  packages too, so step 2 should correct that passage.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
