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

## The PM's rulings of 2027-01-01, from the review of c1ee76f

Three shapes were wrong under a name, in a marked note and in a memo. Each was shown failing first on made-up pages: 22 of the 26 new test
rows failed on c1ee76f's code, and the other four hold something that must still be read.

| Ruling | What is built |
|---|---|
| Whom the paper is for, or where it was given, is not the author's place | An institution counts only when no "for", "at", "before" or "behalf" stands before its own first institution word, and a post only when none of these and no "of" stands before the role. I added "on" and "in" for an institution ("Notes on the Harbor Institute"), the same fault |
| "Of" before an institution | **Narrower than ruled.** Any "of" would lose one true stored credential, in `7GK855`, where the institute's own name has an "of" before its institution word. So an "of" counts only when "the" follows it |
| "Student of" somebody | Gives nothing. "Student of Marine Biology, Tide College" is still read |
| "Adviser to President Dana Pike, Tide College" | Stops after the name, as "Adviser to Dana Pike" does |
| Under several names, a line that names two institutions | Gives nobody anything. A part and its whole is one place |
| A line that says what the paper is | Refused: brief, thesis, dissertation, memorandum, lecture, remarks, statement and testimony; and commons, scholarship and grant after the institution's word. "Library" and "archive" alone are left alone |
| v1-e09-t105 comes before v1-e09-t103's recording | Nothing to build here. One recording then does for all of them |

**No stored source and no eval card differs from c1ee76f**, so there was none to read by hand. I ran the 262 sources and the 43 cards again on
the final code, and the passages' hashes are the same as in step 1. `origin/dev` was merged first.

What these rules cost, none of it in a stored source:

* "Master of Arts Candidate, Harbor University" and "Faculty of the Harbor Law School" are no longer read, because of the "of" before.
* Under two names, a center or a department beside a place that isn't a school or a university gives nobody anything ("Center for Tides,
  Harbor Foundation"): the two may be separate.

And what they still let through, under two names: a second place with no institution word of its own, after a comma ("Harbor Institute, Tide
Bank"), because it reads like a town. A note whose mark both names carry still gives both its two places, because the mark says so.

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
| `credentials-in-papers-and-pdfs` | PASS | The node's command on the final code → 837 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the four shapes | PASS | `test_what_a_pdf_prints_about_its_author_is_read`, 14 made-up PDFs. Against a reader that finds nothing, 17 of the file's first 29 cases failed, each at its assertion, the four shapes among them. Through the whole cite, 4 of the 6 new cases failed on the code before this task; the other two check a refusal and a v1-e09-t101 rule that already held |
| ac2: the marks' edge cases | PASS | `test_a_printed_credential_goes_to_the_name_it_stands_with_or_to_nobody`: two marks, a shared mark, a mark without a note, a note without a mark, a note with two marks, two notes with one mark, and a neighbor's lines. Since the review, also two institutions under two names |
| ac3: no passage of a stored PDF changes | PASS | The passages of all 43 stored and golden PDFs extracted again: same hashes. The passages of the 262 stored sources: same hashes |
| ac4: cards and sources compared | PASS | 43 cards: none changes. 262 sources: the 14 above change, each read by hand. The request of one more, `D7RFWT`, a web source, differs from the one saved in step 1, but the code from before this task gives the same new request today |
| ac5: cards whose request changes | PASS | None of the 43. Until v1-e09-t103's recording, each is scored from the recording it has, with the score it had |
| Node: `uv run pytest packages/debate_core/tests -k "author_notes or cite_regions or credential or pdf"` | PASS | The node's command on the final code → 837 passed |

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
| 70 (26 of them since the review) | 0 | about 3 |

More than 25, because most are one-line rows of three tables: who gets a printed text, and what is no credential. Giving somebody another
person's post is the fault this task must not make, and each row names one way to make it.

I took out 47 rules one at a time, 17 of them since the review. Every one now fails a test. Eight passed unnoticed at first, and one of those was a real fault: "Tobin Asher
Professor of Law" under "Mara Quell" gave Mara the post. It gives her nothing now, whether or not Tobin Asher is a known author.

## Closing checks

| Check | Result |
|---|---|
| `ruff check`, `ruff format --check` | pass |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| thin handlers, schemas, links, command blocks, `validate_specs.py` | pass |
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | pass: 17,467 passed, then its slow tests, 117 passed |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` |

The affected set ran to its end on the final code after the review's changes, with `origin/dev` merged. The two runs before the review were cut off
by their 600-second limit on a busy machine. The first of them found a fault of this task's, which is fixed: a PDF that prints nothing about
anybody gave an empty record where the reader's test expects none.

`test_no_page_stalls_the_reading[10,000 bios]`, which allows 5 seconds, failed in two earlier runs of the node's tests while the machine was busy.
Alone, it takes about 1.0 second with this task's code and with the code before it.

## Deviations from the spec

None from the spec. One ruling is built narrower, as it allows: an "of" before an institution counts only before "the" (`7GK855`).

## Decisions and assumptions

* **A mark that also stands in the article's text is nobody's**, because its note may be a footnote's. A paper that numbers both its
  institutions and its references from 1 gives no credential by its marks.
* **Under several names, only one institution is everybody's.** One post under two names goes to neither, and nor do two institutions.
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

The order is ruled: v1-e09-t105 comes before v1-e09-t103's recording.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. This is the second review. The three faults of the first are fixed.

- **Read:** the change since c1ee76f, and the report.
- **Made-up pages:** I ran my pages from the first review again, and 35 new lines under one name and under two. Whom a paper is for, or where it was given, is no longer the author's. Two institutions under two names go to nobody. "School of Law, Harbor University", "Department of Physics and Astronomy, Harbor University" and "Harbor Institute for War and Peace" are still read.
- **Tests:** joined with dev at 6d0af55c, 4,181 passed and 2 failed as expected: the PDF, cite, credential and author tests, `tests/docs` and `tests/specs`.
- **Planted faults:** 10. Nine were caught. The tenth, a check for "Institute and College" that a later check repeats, changed no test.
- **Accepted as they are:** the four places your report says the new rules get wrong, and three more that I saw: a subtitle that opens like a post or a place ("Secretary of State Policy and Its Limits", "Harbor University Conference on Tides"), and "Faculty of Law, Harbor University", which isn't read. All are rare, none is in a stored source, and the student is told to check.
- **Your three differences from my wording: yes to all.** The narrower "of" saves a true credential.
- **Not repeated:** the comparison over the 262 stored sources, whose data is on the coach's Mac.
- **Left to CI, which must be green before the merge:** `tests/smoke` and the `bucket_mode` tests.
- **Ruled in the first review:** v1-e09-t105 comes before v1-e09-t103's recording.
