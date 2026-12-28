# Session report: v1-e42-t26-a-web-card-shows-the-gap-in-its-cite

| | |
|---|---|
| Task | `v1-e42-t26-a-web-card-shows-the-gap-in-its-cite` — A web card whose cite has a gap reaches the student, with the gap marked |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t26-a-web-card-shows-the-gap-in-its-cite.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t26-a-web-card-shows-the-gap-in-its-cite.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t26-a-web-card-shows-the-gap-in-its-cite` |
| Session status | PARTIAL (built; `ac8` waits for the coach to look at the made-up pages) |

## Summary

A web cut whose only fault is its author, title, publication or date now gives the card, with a mark such as `[ADD DATE]` where the
part belongs. The page, Copy card and the Word file share that one cite. The worker takes the unconfirmed value out before it stores
anything. The coach's list and page name the gaps, and a coach's own cuts now say who sees them (item 10, added to the spec as `ac9`).
The policy is version 1.31. Command line output and every student's page for a verified card are the same by a character.

**The Goal stays InProgress.** `ac8` is the coach's look at the made-up pages before the merge, which no session can close.

**Look first at:**

1. [How the record is stored](#how-the-record-is-stored). In the table a card with a gap still reads `FAILED`, `CITE_NOT_CONFIRMED`,
   beside the names of the gaps. It is how an older tub is kept from calling the card ready.
2. [Approved sentences that are not quite true](#approved-sentences-that-are-not-quite-true). Nothing was changed. The first needs the
   coach's word.
3. The coach's page is `~/.debate-intelligence/t26-cite-gap-coach-page/cards-with-a-gap.html`. Beside it are the Word files
   `1-no-date.docx` and `2-no-author.docx`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cites-gap-is-marked` | Done | Its command was run in three parts side by side, each under 115 s: core 1,124 passed, API 422, workers 169 |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `test_cut_page_words.py` holds the warning and the coach's line for one, two, three and four parts. `test_cut_page_with_a_gap_in_its_cite.py` holds the first line, the table's words and the list's. `test_cut_page.py` holds item 10's. The policy's sentences were copied from the spec |
| ac2 | PASS | `test_a_cut_job_whose_card_lacks_only_parts_of_its_cite_gives_it_with_their_marks` (each part, all four) and the page's test of the same five. Shown failing first |
| ac3 | PASS | `test_a_cut_job_keeps_no_value_nobody_could_confirm_in_anything_it_writes` harvests seven invented pages: a whole one, an account's name, no author, a refused date, a guessed date, a guessed title and no publication. It searches the manifest, every part of the Word file, the record, the audit, the log and the page's card. The API test searches the page, the list, the copy, the status, and the coach's list and page. Shown failing first |
| ac4 | PASS | The runner's tests: a failed word beside a gap, a link not confirmed, a verified card after one with a gap, and seven stops after one with a gap |
| ac5 | PASS | The joined tests, for both roles on both routes. Old and new output compared by byte: [below](#what-stayed-the-same) |
| ac6 | PASS | `test_student_cuts.py`, the API tests, and the older record in the DynamoDB store and the fake by the same contract |
| ac7 | PASS | ADR-0006, ADR-0021, policy 1.31, the guide and the runbook are in this branch |
| ac8 | NOT RUN | The coach's, before the merge. The pages and files are made |
| ac9 | PASS | `test_the_cut_pages_tell_a_coach_that_nobody_else_is_shown_their_own_cuts`: both pages as a student and as a coach, for a job asked as either. Shown failing first |
| Node command | PASS | As above |

### Shown failing first

The tests were run against a skeleton: this branch with the new behavior taken out and the old templates. **55 failed** (45 in core, 10 in
the API) and 660 passed. Three failed on an error and not on a comparison: a gap that should be refused was not, and the two adapter
tests found no `cite_gaps` to read.

**20 mutants, all caught.** Two were caught only after I made a test sharper: an author's credentials left in when the author is a gap,
and a result that calls itself verified under a record that names a gap. That run also showed two expected sentences and one other string
in my tests that a line-wrapping script had cut words from. They were put right against the spec. The code always had the approved words.

### The last fix

Writing this report turned up a miss. When the model declined after a card with a gap, and that card then could not be saved, the job
ended as our own error and the decline was not tallied. It is now, by a test shown failing first.

### What stayed the same

The old code and the new were run on the same invented cards and every output compared by byte.

| Output | Files | Different |
|---|---|---|
| Command line: cites, Word files, bundles and JSON, with each set of unconfirmed parts; a verified card's web Word file | 192 | 0 |
| The site: form, page, copy, file, status and the coach's view, for a student and a coach | 192 | 36: only the coach's own form and cut pages, as item 10 asks |

### Other checks

| Check | Result |
|---|---|
| Browser: `test_cut_page_in_chromium`, `test_web_cut_dev_journey`, `test_tub_dev_journey`, `test_tub_look_in_chromium` | 3, 22, 4 and 17 passed. `scripts/tub_dev_journey.py` and `scripts/web_cut_dev_journey.py` needed no change |
| Script, runbook and audit schema tests that read the changed documents | 232 passed |
| Affected set, `hard_stop.py 600 … --run --slow` | Exit 0. 439 files: 14,612 passed in 343 s; slow part, 11 files: 84 passed in 76 s. It reaches this far because the root conftest imports a file that reaches the changed ones. One small fix came after it ([the last fix](#the-last-fix)), checked by the cut tests of the three packages: core 613, API 508 and workers 169 passed |
| `ruff check`, `ruff format --check`; `pyright`, whole project | clean; 0 errors |
| `lint-imports`; `check_thin_handlers.py` | 24 kept, 0 broken; OK, 94 handlers |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed |

## Every end the runner has

**After a card with a gap was made, each of these now gives that card and ends DONE.** The cost and the day's tallies are what the stop
gave before. The log names the stop.

| Stop | Without such a card |
|---|---|
| `CUTTING_OFF`, the switch turned off during the cut | As today |
| `LIMIT_REACHED`, the job's own limit | As today |
| `MODEL_LIMIT_REACHED`, the month's money at Anthropic | As today |
| `MODEL_DECLINED` | As today. After a gap card it still counts as a declined cut that day |
| `MODEL_NOT_SET_UP`, the key refused during the cut | As today |
| `MODEL_UNAVAILABLE`, no answer from Anthropic | As today |
| `TOOK_TOO_LONG`, the clock | As today |

**These do not change:**

| End | Why |
|---|---|
| `CUTTING_OFF` before the start, `MODEL_NOT_SET_UP` when the pipeline opens, `UNKNOWN_TOPIC`, `CARD_TYPE_NOT_OFFERED` | No card has been made |
| `NO_ARTICLE_FOUND`, `SEARCH_UNAVAILABLE`, `LINK_NOT_ALLOWED`, `ARTICLE_IN_PDF`, `ARTICLE_NOT_READABLE`, `ARTICLE_DOES_NOT_SUPPORT` | Given only when no article gave a card with a gap |
| `NO_VERIFIED_CARD` | A word failed its check, with or without a gap beside it |
| `CITE_NOT_CONFIRMED` | Now only a link that could not be confirmed, alone or with other parts |
| `MODEL_UNAVAILABLE` at Amazon | One article's failure and not a stop. A gap card from another article is given |
| `INTERNAL_ERROR` | Also after a card with a gap. What broke is not known, and the spec does not name it, so nothing is kept |
| Outside the runner: `NEVER_STARTED`, `WORKER_STOPPED`, `COULD_NOT_START`, `RESULT_MISSING`, a lost claim | The runner does not write them |

"The first card" is the first in rank order. A student's joined card with a gap gives its count back, as any joined card does
(`v1-e42-t22`), also when a decline stopped the cut. The decline is still tallied.

## What is stored

**The finished card's manifest,** for a gap: an empty field (`value` and `raw` are null, `source` is `missing`, `verified` is false). The
credentials are emptied with the author, and the date's precision is reset. The card says `UNVERIFIED`. The manifest format has no place
for reason codes, so it holds none; the spec's "with its reasons" is met by the unverified fields. `verify`, run on such a Word file,
answers UNVERIFIED for its cite and nothing else, and its body matches its manifest.

**The record** holds the names of the gaps. **The log** holds a stop's code and the job's id.

**Two things that can still say it.** The article's own link is shown, and many addresses hold a date or words of the title. The model's
tag could too. Neither is a value the site offers. The tests' searched values are not in the invented links.

### How the record is stored

| Who reads | A record with a gap | How it was checked |
|---|---|---|
| New tub | DONE, the card, the names of its gaps | Contract tests, on the DynamoDB store and the fake |
| Older tub | "No card was cut", in `v1-e42-t19`'s words. Copy and download answer 404. The coach's list and page say the same. The cut counts | A test, and once with the real code of `08b0eea` reading an item this code wrote |
| New tub, older record | As today | Contract and page tests |
| New tub, a gap it has no mark for | "No card was cut" | A test |

Stored as DONE, an older tub would have listed the card as "Card ready". The audit and the worker's log say `DONE`.

## Approved sentences that are not quite true

Nothing was changed.

| Sentence | What is not true |
|---|---|
| "Cite gap: … The student was told to add what is missing." | On a joined card the student is not told, because that warning is left out. **For the coach to decide.** The made-up page points to it |
| "… type it in where the mark is", for the author | `[ADD AUTHOR]` is in the cite twice, in the short cite and the full one. The guide says so |
| "If you can't find it, ask your coach." | A coach reads it on their own card |
| `v1-e42-t19`'s "part of the cite, such as who wrote the article or when it was published, could not be confirmed" | On a new record the part is now the link. The spec keeps these words |

**Messages that say to tell or ask the coach, which a coach can meet on their own cuts.** They stay as they are:

- "Your coach has turned off card cutting for now." (on the form, and as a cut's end)
- "The team has used its cuts for today. Ask your coach if you need a card cut." and the same for this month
- "Something went wrong on our side. Try again, and tell your coach if it repeats."
- "The AI declined this request. Try another article or sentence, or ask your coach."
- "Card cutting has used up this month's money. Tell your coach."
- "Card cutting is not set up right now. Tell your coach."
- `v1-e42-t19`'s "If you gave a link, you can also show it to your coach."

## Every other line that said only a verified card is given

| Where | What was done |
|---|---|
| ADR-0006, the decision; ADR-0021 (1) 9, (6) 3 and V2's table | Dated lines. The old text stays |
| Policy, the E42 gate's item 7 | The approved sentences, and from when they hold. Header, version note and approval table too |
| `tub/audit.py` and `docs/data/tub-audit-record.schema.json`, "DONE for a verified card" | Reworded |
| Docstrings in `runner.py`, `record.py`, `result.py`, `service.py`, `student_cuts.py`, `finished_card.py`, `cut_pages.py`, `coach_cut_pages.py` | Reworded |
| "No passage held up when it was checked against its article." | True, unchanged |
| *Cut a card*: "The card's words are then checked against the article." | True, unchanged |
| The team's website | Says nothing of it |
| The command line's help and `ExportService`'s bundle | About the command line, which has not changed |
| Earlier reports and specs | Records of their day |

## Files changed

| Where | Why |
|---|---|
| `debate_core.application` | `cite_gaps.py` (what can be a gap, its mark, taking its value out), `format_cite`, the export, and the cut job's runner, record, result, service and words |
| `debate_core.evidence`, `integrations`, `testing` | No banner or second marks on such a card; the record in DynamoDB; the shared contract |
| `debate_api` | The pages, for the student, the coach, and a coach's own cuts |
| `docs` | The two ADRs, the policy, the guide, the runbook, the audit schema |
| The task's spec | Item 10 and `ac9`, as a dated PM amendment |

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 20 functions, 57 cases, and new cases in the shared store contract | 2: the page that names only an account ended with no card, and the stop after an unconfirmed cite gave the stop. Both rules were replaced | About 4 (the 57 cases take 4.5 s in one process, the removed ones took 0.9 s) |

## Deviations from the spec

- **One file outside the spec's packages:** `docs/data/tub-audit-record.schema.json`, one description. It said that DONE means a verified
  card.
- **The spec was amended in this branch,** as the build message asked: item 10 and `ac9`.

## Decisions and assumptions

- **`INTERNAL_ERROR` after a card with a gap keeps today's end.** The spec names limits, the clock and the switch.
- **The coach's list and page also say "Card ready, cite not finished"** as the state. The approved words name only the student's list.
- **The mark for a title keeps the cite's quotation marks:** `"[ADD TITLE]"`.
- **An account whose role changed** reads the words of the role it is signed in with, also on cuts asked for before.

## Operator follow-ups

- Show the coach the made-up page and the two Word files before the merge (`ac8`), and ask about the first sentence in
  [the table above](#approved-sentences-that-are-not-quite-true).
- Deploy the tub before the worker, with cutting off, as [the runbook](../runbooks/cut-worker.md#a-new-image-later) says.

## Follow-up work

- Other words for the coach's line on a joined card, if the coach wants them.

**The coach's feedback on the made-up pages, 2026-12-28.** None of it is built here: this task allows no route change. It is not
recorded as the coach's approval for `ac8`, which is still open.

1. **A place for the coach's pages.** *Coach* already opens a page of its own with a link to *What debaters cut*. The made-up page had
   no picture of it. It holds one paragraph and that one link, so it needs a layout that more sections can join.
2. **What debaters cut starts with the debaters.** Each one with the cuts and the dollars of the past 30 days, then that debater's cuts,
   then the cut.
   - The table already keeps each account's cuts and dollars by day, and `tub cutting usage` reads them. The tub may read them too, so
     no new AWS permission is expected.
   - The tub can't list accounts. So a debater who never cut a card can be listed only with a new AWS permission. Without it the
     list has every debater who cut something.
   - A joined card gives its count back and keeps its dollars, and a running cut counts at $0.75. The page has to say so, or count
     jobs instead.
   - The opening of one debater's list has to be audited. The cuts stay 90 days while the totals are for 30.
   - It changes the pages `v1-e42-t24` adds its stop button to, so the two can't be built side by side.
3. **For later: fields for the missing parts of a cite,** which must be filled in before the card can be downloaded.
   - Copy card has to wait for them as well, or it is the way around.
   - It replaces words the coach approved for this task, and the sentence policy 1.31 adds. So it needs the coach's words and a new
     policy version.
   - The worker writes the Word file before the student sees the card, and the tub may only read it. The file has to be made again with
     what was typed.
   - What a student types is not confirmed. The card stays UNVERIFIED and the coach's page says who typed it. A field can check that a
     date is a date, and not that it is the right one.
   - The coach would then see whether each gap was filled in, which this task's guide says the site can't show.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete, at 4fc8abc. The task is set to Succeeded with this review, because the coach has looked at the made-up pages. The coach opens the two Word files just before the pull request, as its first step.

**What I checked, for a debater**

- No value that could not be confirmed is in the page, its table, the status, the copy, the Word file, the coach's pages, the record or the log.
- A student's joined card still can't be copied or downloaded, with a gap or not.
- A verified card's page, copy and file are unchanged, and so are the command line's files, by the session's comparison and the tests.
- I broke the code in nine ways, seven of them in these rules. The tests caught all nine.
- Joined with dev and v1-e09-t72: no conflict, so either may merge first. 19,227 related tests passed and one failed, a file-permission test that cannot pass where I ran it (as root). Ruff and pyright are clean.

**Rulings**

- The coach's feedback: the report's part on it changes no code. It rightly says that nothing of it is built here. The two ideas are now v1-e42-t27 and v1-e42-t28.
- Storing the record as `FAILED` beside the names of the gaps is right: an older tub never calls such a card ready.
- `INTERNAL_ERROR` after a card with a gap keeps today's end. Right.
- "The student was told to add what is missing" is not true of a student's joined card. It misleads no debater, so it does not hold the merge. v1-e42-t27 changes these words, so it takes this too, with the coach's approval.
- The other approved sentences the report lists stay as they are.
