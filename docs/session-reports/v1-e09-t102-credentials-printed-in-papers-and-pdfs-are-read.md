# Session report: v1-e09-t102-credentials-printed-in-papers-and-pdfs-are-read

| | |
|---|---|
| Task | `v1-e09-t102-credentials-printed-in-papers-and-pdfs-are-read` — Credentials printed in papers and PDFs are read |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t102-credentials-printed-in-papers-and-pdfs-are-read.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t102-credentials-printed-in-papers-and-pdfs-are-read.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t102-credentials-printed-in-papers-and-pdfs-are-read` |
| Session status | COMPLETE |

## Summary

A PDF's first three pages are now read for what they print with an author's name: the note with the same mark, the lines under the name, the
heading of a thesis or a memo, and a post on the name's own line with no comma between. A note goes only to the name with its mark, and
where the page isn't clear, nobody gets it.

Of 262 stored dev sources, 14 change, all PDFs. I read all 14 by hand: nobody gains another person's credential. Ten have a credential to show
where there was none, one of them only when the model names the author. The other four lose text that was not the author's. None of the 43
eval cards changes, and neither does any of their `cite.choose` requests. No passage of a stored PDF changes.

**Look first at "The credential is read, but the author is not known".** In 12 more PDFs the credential is now read, but no rule finds the
author, so the cite does not show it yet. That is v1-e09-t105's work.

## The credential is read, but the author is not known

`34NWV8`, `T581RX`, `JJTYTN`, `GDE5EW`, `PR8MN7`, `BSHXMQ`, `0WQK0T`, `5ZJR30`, `EC61D9`, `JZ2PWD` (stored twice) and `8JQHYR`.

Text about a person is shown to the model only for an author a rule has found. Showing it for anybody else would suggest who the author is,
and this task must not change that. So for these PDFs:

* If the model names the author itself, the printed credential is accepted, but only where the region it cites shows the same words.
* Once v1-e09-t105 finds these authors, their credentials appear with no more work here.

## The stored sources that change

All PDFs. "Request" says whether the `cite.choose` request changes too.

| Source | What changed | Request |
|---|---|---|
| `1ZRQYX` | Gains the post and degrees of the star's note, as of 2017 | yes |
| `TFF7SN` | Two authors, one star and two: each gains their own chair, as of 2005 | yes |
| `99Q62P` | Gains the post of the star's note, as of 2003. The reference entry is gone | yes |
| `1FWJC9` | Gains the degrees of the star's note. The dated clerkship before them is left out | yes |
| `7GK855` | Two authors, marks i and ii: each gains their own institute | yes |
| `JJTYTK` | Gains the thesis statement: department, university, degree | yes |
| `5BZKE6` | Gains the school under the name. The star's note is an e-mail address and gives nothing | yes |
| `MZDQ5V` | Gains the department and university under the name | yes |
| `WJTER0` | Gains the university and department under the name. The e-mail address between them is skipped | yes |
| `AHKR12` | The institute under the name was already in the text shown, and was refused. It is now accepted | no |
| `5ZM47G` | Two authors lose the next people's places, which the PDF's text runs on into | yes |
| `PKDYP9` | One author loses the next person's chair, in the check of the answer | no |
| `9VZT68` | Loses a reference entry. The true post stays | yes |
| `VGAEZP` | Loses a reference entry. The true posts stay | yes |

The comparison answers for the model with a simple rule, which seldom writes an institution alone. So a credential itself is filled in for
three of the ten (`1ZRQYX`, `TFF7SN`, `99Q62P`). For the other seven I compared the text the cite may now rest on.

## The seven sources v1-e09-t101 listed

| Source | Now |
|---|---|
| `99Q62P` (PDF) | The reference entry is no longer a note. The post comes from the star's note |
| `ASGGZ8` (web) | As before: a reference entry is still a note, and there is no credential |
| `7GE8MZ` (web) | As before: a reference entry is the fourth author's note. The credentials come from the authors' linked pages |
| `06S8W9` (web) | As before: a reference entry is a note. The credential comes from the linked page |
| `9HPXBC` (web) | As before: a sentence of news is a second note. The credential comes from the true bio |
| `CA2E4Z` (web) | As before: a fragment is a note. The credential comes from the page's hidden data |
| `HY8X6Q` (web) | As before: a fragment is a note, and there is no credential |

In a PDF, a name, a comma and then a citation is now refused. The same text on a web page is v1-e09-t103's.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `credentials-in-papers-and-pdfs` | PASS | The node's command on the final code → 808 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the four shapes | PASS | `test_what_a_pdf_prints_about_its_author_is_read`, 10 made-up PDFs. Against a reader that finds nothing, 17 of the file's first 29 cases failed, each at its assertion, the four shapes among them. Through the whole cite, 4 of the 6 new cases failed on the code before this task; the other two check a refusal and a v1-e09-t101 rule that already held |
| ac2: the marks' edge cases | PASS | `test_a_printed_credential_goes_to_the_name_it_stands_with_or_to_nobody`: two marks, a shared mark, a mark without a note, a note without a mark, a note with two marks, two notes with one mark, and a neighbor's lines |
| ac3: no passage of a stored PDF changes | PASS | The passages of all 43 stored and golden PDFs extracted again: same hashes. The passages of the 262 stored sources: same hashes |
| ac4: cards and sources compared | PASS | 43 cards: none changes. 262 sources: the 14 above change, each read by hand. The request of one more, `D7RFWT`, a web source, differs from the one saved in step 1, but the code from before this task gives the same new request today |
| ac5: cards whose request changes | PASS | None of the 43. Until v1-e09-t103's recording, each is scored from the recording it has, with the score it had |
| Node: `uv run pytest packages/debate_core/tests -k "author_notes or cite_regions or credential or pdf"` | PASS | The node's command on the final code → 808 passed |

14 held-out snapshots were left out of the dev comparison by their ids and not opened. Held-out eval cards were compared by hash, and nothing
of them was printed.

## The four rules of v1-e09-t101 that had no test

All four hold on dev, so nothing was fixed. Each new test fails when its rule is taken out, and only that test does.

| Rule | Test |
|---|---|
| A job the page calls present again is never former | `test_what_the_hidden_data_keeps_beside_a_past_job_in_the_bio[a job they hold again]` |
| "was deputy editor" does not make "Editor" former | the same, `[a lower job there]` |
| A sentence of the hidden description that gives a former job is left out | the same, `[a sentence of the description]` |
| The comparison is made on the author's own linked page too | `test_a_job_that_the_authors_own_page_calls_former_is_not_read_from_its_hidden_data` |

## Files changed

* `debate_core/retrieval/printed_credentials.py` (new): reads the names on a PDF's pages and what stands with each.
* `debate_core/integrations/pdf_extractor.py`, `debate_core/retrieval/citation_harvest.py`: hand what it found to the cite. The extraction of
  the article's text is untouched.
* `debate_core/application/author_sources.py`: shows it as text about that author, and cuts what is the next person's.
* `debate_core/application/cite_choice.py`: checks an answer about an author only the model found against it.
* Tests: one new file, and new cases in `test_author_sources.py` and `test_credential_dates.py`. v1-e09-t101's tests are unchanged.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 44 | 0 | about 3 |

More than 25, because most are one-line rows of three tables: who gets a printed text, and what is no credential. Giving somebody another
person's post is the fault this task must not make, and each row names one way to make it.

I took out 30 rules one at a time. Every one now fails a test. Five passed unnoticed at first, and one of those was a real fault: "Tobin Asher
Professor of Law" under "Mara Quell" gave Mara the post. It gives her nothing now, whether or not Tobin Asher is a known author.

## Closing checks

| Check | Result |
|---|---|
| `ruff check`, `ruff format --check` | pass |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| thin handlers, schemas, links, command blocks, `validate_specs.py` | pass |
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | NOT FINISHED: stopped at its 600-second limit at 99%, with no failure. Its slow tests, which run last, were run by name: 108 passed, 1 skipped (needs LibreOffice) |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` |

The affected set was run twice, both times on a machine busy with other sessions' work. The first run stopped at its limit at about 94% with one failure,
which was this task's: a PDF that prints nothing about anybody gave an empty record where the reader's test expects none. That is fixed.
The second run, on the final code, got to 99%. **The last 1% of its tests are unknown here, so the pull request's CI must be green before the merge.**

`test_no_page_stalls_the_reading[10,000 bios]`, which allows 5 seconds, failed in two earlier runs of the node's tests while the machine was busy.
Alone, it takes about 1.0 second with this task's code and with the code before it.

## Deviations from the spec

None.

## Decisions and assumptions

* **A mark that also stands in the article's text is nobody's**, because its note may be a footnote's. A paper that numbers both its
  institutions and its references from 1 gives no credential by its marks.
* **Under several names, only one institution is everybody's.** One post under two names goes to neither.
* **Degrees and a thesis statement count as credentials**, as the spec's shapes need. A degree is text the model may use; nothing prefers it
  to a post.
* **A post with its last year is refused**, like a former job: "Director, Harbor Institute, 1998-2004".

## What is still not read

* `HEKFQQ`: the institute stands far under the names, beside the publisher's line. It is left out on purpose.
* `S6Z6VW`: the star's note only thanks a funder.
* `8JQHYR`: two of the three names are misprinted in the scan, so their notes, which give the names right, go to nobody.
* `RWBVTH`: the scan prints the memo's sender as one word, so it isn't read as a name.
* **An institution under a name that opens with an unknown person's name** ("Dana Pike Harbor Institute" under "Mara Quell") is read as
  Mara's, because institutions are also named after people. I met none. A post in that place is refused, and so is either when the other
  person is a known author.
* **A chair named after somebody, under the author's name** ("Dana Pike Professor of Law"), is refused, because it reads just like the next
  person's line. In a marked note it is still read.

## Operator follow-ups

None.

## Follow-up work

* **v1-e09-t105:** the 12 PDFs above; `7Z7X09` and `25NJWH`, where neither an author nor a credential is found; `RWBVTH`, the memo; and
  `3TRMG9`, with the title before the name in the credit line at the PDF's end.
* **v1-e09-t103:** a name and a post on one line with no mark between, on web pages (`VEJ7KW`, `QYQXKD`, `80ADXY`), and the six web sources in
  the table of seven.

**Question for the PM:** should v1-e09-t105 come before v1-e09-t103's recording? I recommend it. It will change the requests of PDFs whose
author is found for the first time, and recording after it would make one recording do for both.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
