# Session report: v1-e09-t105-a-person-a-pdf-mentions-is-not-its-author

| | |
|---|---|
| Task | `v1-e09-t105-a-person-a-pdf-mentions-is-not-its-author` — A person a PDF mentions is not its author |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t105-a-person-a-pdf-mentions-is-not-its-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t105-a-person-a-pdf-mentions-is-not-its-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t105-a-person-a-pdf-mentions-is-not-its-author` |
| Session status | COMPLETE |

## Summary

All three parts are built, and part 3 found a safe rule. A first-page line that starts with "by" and carries on the sentence above it is no
longer a byline. A title before the author's name in a PDF's closing credit is read as that author's post. And a name that the first pages
print under the title is now the author, where the page says who that person is and nothing says the name may be another's.

Of 274 stored dev sources, 12 PDFs change, one of them stored twice. I read each by hand: every one now has its right author, and none has a wrong
one. **None of the 43 eval cards changes, and neither does any of their `cite.choose` requests**, so there was no stop. No passage of a stored
PDF changes.

**Since the review of 1e29b52**, a heading inside a report no longer counts as the report's title. No stored source and no eval card differs from
1e29b52. Look first at the next section.

## The PM's rulings of 2027-01-01, from the review of 1e29b52

Parts 1 and 2 and the 12 stored sources are accepted as built. Part 3 had a fault: on pages 2 and 3, any large heading of three words or more
counted as the work's title, so the president who signs a report's second page became its author. `origin/dev` was merged first, at ba8687b.

| Ruling | What is built |
|---|---|
| The title over the name must be the work's own | On a page after the first, the file's stated title must match it, or the first earlier page that could be a cover must print the same title as its own. If every earlier page is only running text and the file states no title, it must be the largest type on all the pages read |
| A heading that says what a page is, is no title, on the first page too | A message, letter, welcome, statement, remarks or greeting of or from somebody; "From the Director"; a board, staff, team or leadership; "About ..." |
| Tests | The cover with the second page under five headings, the same page under the work's own title, and one heading on a first page. All six refusals failed on 1e29b52 |
| Three rules that no test needed | One row each: two pages that name different people, a second name below the author's with nothing said of it, and a byline under a line that ends its sentence. Taking out any of the three now fails its row |
| `EC61D9` merges as it is | Its four authors are right. The role's word inside a work's title goes to v1-e09-t103 |
| `pdf_extractor.py`, and "Governor Dana Pike" in a closing credit | Both stay as they are |

I tried all twelve of the PM's headings on made-up pages: as the second page, as the third, in type larger than the cover's, under a cover in
small type, and behind a cover that is a picture. None names anybody.

**Narrower than ruled, in three ways.** None costs a stored source its author:

* The rule also holds when "by" stands between the heading and the name. An introduction signed on page 3 is no more the work than a message is.
* An earlier page that shows no words may be a cover in a picture, so a heading after it names nobody.
* A list of contents doesn't count as a cover, because it prints the headings inside a work.

**Why each source is kept:** `T581RX` prints the same title on its first page. `BSHXMQ` has only an epigraph there, its file states no title, and
its title is the largest type. `JZ2PWD` has the same title on the archive's front page and in the file. The other sources of the table are named on
page 1.

**What it costs:** a title page names nobody when its title, as read, isn't the whole title that the cover or the file gives. So in `JJTYTK` and
`WJTER0` the title-page reader no longer finds the author, but another rule does, and their cites are the same.

**What it still lets through:** on a first page, a heading that no list names ("Who We Are Today") over a name and a post is taken for the title,
because nothing else on the page says otherwise. I met none.

## Why no rule found each author, and who it is now

The sources of v1-e09-t102's list, and `AHKR12`, whose author only the model had named. No names are given here, since none of a stored
article's words may be in the repository. Every author found is a guess from the page's looks, so it is unverified.

| Source | Why no rule found the author | Now |
|---|---|---|
| `34NWV8` | "by" stands alone on its line, and the name on the next | Its one author, with the service under the name |
| `GDE5EW` | The same, on a thesis | Its one author, with the thesis statement |
| `JZ2PWD` (stored twice) | The same, on page 3. The archive's front page prints the name surname first under a label | Its one author, with the thesis statement |
| `T581RX` | No "by", and the whole page is in one type size | Its one author, with college and degree |
| `JJTYTN` | No "by": a starred name under the title | Its one author, with the degree of the star's note |
| `PR8MN7` | No "by": a starred name under the title | Its one author, with the posts of the star's note |
| `BSHXMQ` | No "by", and the title page is page 2 | Its one author, with the department |
| `5ZJR30` | No "by": a name and a place under the title | Its one author, with the institute |
| `AHKR12` | The same | Its one author, with the institute |
| `0WQK0T` | No "by", one type size, four names with numbers and a legend | All four authors. Two have their places; the other two places aren't ones v1-e09-t102's reader knows, so these two show none |
| `EC61D9` | No "by", and the list runs over two lines | All four authors, each with the university. The first also has a sentence that is no post, ruled above |
| `8JQHYR` | A "By" line, but star marks stand between its names, and the scan misprints two of the three | **Nobody.** Naming one would lose the other two, and the two can't be spelled right from that line |

## The stored sources that change

The 11 PDFs in the table above that now have an author, and `3TRMG9`. Each one's `cite.choose` request changes too.

* **`3TRMG9`** is the source this task was filed for. The wrong person is gone. The true author comes from the closing credit, with the
  title before the name as the post, as of 2022. The source's title is the same as before.
* **`PR8MN7`, `BSHXMQ` and `AHKR12`** had the right author before, but only because the stand-in for the model named them.
* **Credentials:** each text now offered is that person's own post, place, degree or thesis statement. None is whom the paper was for or where
  it was given. The one exception is in `EC61D9`: a sentence naming the first author's earlier
  book, whose title has a role's word in it. The stand-in for the model chose it as the credential. What the real model would choose isn't
  known, because nothing was recorded.
* **Where another rule already names the author**, that rule's answer stays. In `TFF7SN` and `99Q62P` the new reader finds the same people on
  its own, and it never finds anybody else.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `mentioned-person-not-author` | PASS | The node's command on the final code → 383 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a "by" line that carries on a sentence | PASS | `test_a_line_that_carries_on_the_sentence_above_it_is_no_byline`, 2 made-up PDFs, both failing on the code before this task. The rule is `goes_on_with_by` in `carried_on_lines.py`, moved out of `author_notes.py`; both readers call it |
| ac2: true bylines stay | PASS | 274 dev sources and 43 cards compared before and after: 12 PDFs change, each read by hand and listed above, and none loses its right author. `test_a_lower_case_byline_under_a_title_with_a_verb_still_names_the_author` |
| ac3: the title in the closing credit | PASS | `test_the_title_before_the_author_in_a_pdfs_closing_credit_is_their_post_without_a_byline`: the author's own title is their post, and one before another person's name gives the author nothing. Both failed first |
| ac4: cards whose request changes | PASS | None of the 43. Nothing was recorded |
| ac5: the PDFs without an author | PASS | The table above: 12 of 13 have their right author, and `8JQHYR` has none, with the reason |
| Node: `uv run pytest packages/debate_core/tests -k "report_cover or author_notes or byline"` | PASS | 383 passed |

The 43 stored and golden PDFs were extracted again on the final code: the same hashes as in step 1, so no passage changes. 14 held-out snapshots were
left out of the dev comparison by their ids and not opened.

## The rule of part 3

A name is the author only when all of this holds on one of the first three pages, and no other rule names anybody:

* It stands directly under the work's title. Only "by", a rule or "A Thesis Presented" may be between them.
* The title is the work's own. After the first page, the file or an earlier page must give the same one; the PM's rulings above say how. A
  heading that says what a page is, such as "Message from the President", never counts.
* v1-e09-t102's reader ties a note, a place, a post or a thesis statement to every name on the list. One name left over, and nobody is named.
* Something shows a person and not a heading: "by", a post or a degree at an institution, an initial, the surname printed first elsewhere, or
  an e-mail address made of the name.
* Nothing near the name gives it another part: editor, translator, adviser, committee, funder, recipient, speaker, publisher, a review, a
  letter. Nor does the title say that it is about somebody, or run on into the name.
* No second name stands below it, and no two pages name different people.

**What it still gets wrong, none of it in a stored source:**

* A subtitle shaped like a name, with a star whose note is the author's, is taken for the author when the author's own name isn't there.
* The subject of a work, printed under its title with an initial and a post ("Dana L. Pike, Mayor of Port Tide"), is taken for its author.

## Files changed

* `debate_core/retrieval/`: three new files. `carried_on_lines.py` has the shared rule, `closing_credit.py` reads the credit at the end, and
  `title_page_authors.py` the name under the title.
* `report_cover.py` and `author_notes.py` call the shared rule. `printed_credentials.py` lets the title-page reader use its rows and its tests
  for a post or a degree; what it reads is unchanged.
* `debate_core/integrations/pdf_extractor.py` asks the two new readers, only when nothing else names an author. The extraction of the
  article's text is untouched.
* Tests: one new file, and one new test in `test_author_sources.py`. The tests of v1-e09-t101 and v1-e09-t102 are unchanged.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 63 (14 of them since the review) | 0 | about 3 |

More than 25, because most are one-line rows of five tables. Each refusal row names one way to credit the wrong person, which is the fault
this task must not make.

On the code from before this task, 16 of the first 45 failed, each at its assertion. The others guard what must stay or be refused, so they pass
there. To show that they work, I took out 31 rules one at a time. Five passed unnoticed: four got sharper pages, and the fifth was a
check that did nothing, so I removed it. Taking out any of the other 30 now fails a test.

Since the review, 10 of the new file's 61 cases fail on 1e29b52, each at its assertion. I took out 15 more rules one at a time, the PM's three
among them. Five passed unnoticed at first, and got sharper pages. All 15 now fail a test.

My own made-up pages also found two faults before the report, both fixed: a heading over a subtitle that opens like a post ("Secretary of
State Policy and Its Limits") was named as the author, and a co-author in smaller type was left out.

## Closing checks

| Check | Result |
|---|---|
| `ruff check`, `ruff format --check` | pass |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| thin handlers, schemas, links, command blocks, `validate_specs.py` | pass |
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | pass on the final code: 17,600 passed, then its slow tests, 120 passed |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` |

## Deviations from the spec

* `debate_core/integrations/pdf_extractor.py` isn't under the spec's `constraints.packages`. The change there is the call to the new readers,
  which has no other place to go, and the PM's instructions name the file.

## Decisions and assumptions

* **A closing credit must say that the text is theirs:** "Text by", "Words by", "Story by" or "Written by". A bare "By" on the last page names
  nobody.
* **A title that already reads as part of a name stays in it** ("Dr. Mara Quell", "Colonel Mara Quell"), as in a byline today.
* **A name all in capitals is written as the first pages also print it**, when they do.
* **On a page in one type size**, where nothing shows which line is the title, a name without "by" needs a degree or a legend of the authors'
  places. A post isn't enough there.
* **When the closing credit and the title page name different people, nobody is named.**

## Operator follow-ups

None.

## Follow-up work

* **v1-e09-t103:** a role's word inside the title of a work is no post (`EC61D9`, ruled above). I met no other web-page shape.
* **Still without an author:** `XM57XW`, `RWBVTH`, `7Z7X09`, `BBW6SD`, `SRJR88`, `25NJWH` and `8JQHYR`. **Named only when the model does:**
  `4JQQ3J`, `HEKFQQ`, `FEVV0S` and `PKDYP9`. Except in `8JQHYR`, no printed credential is tied to all of their authors, so part 3's rule doesn't
  apply. I suggest no task for them.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete, at 1384b9b with one small fix by the PM on top, "A PDF whose cover is a picture keeps its title, dates and DOI". This is the second review; the first asked for one fix to part 3.

- **The fix asked for is right.** A heading inside a report no longer names its author. The PM drew reports again with a cover, or a cover that is a picture, and a later page whose heading stands over a name and a post: messages, letters, a board, a team, "Who We Are Today" and "How We Count the Silt". None names anybody, in larger type than the cover's either. The work's own title there still names its author.
- **The three ways it is narrower than ruled are accepted.** Each can only cost an author, never name a wrong one.
- **The PM's fix.** A first page without words made the new check fail on a later page. The reader then dropped everything the file had given it: its title, dates and DOI. The row "after a cover that is a picture" passed all the same, because no author came back. One condition in `title_page_authors.py` and one test, which failed first. It only turns that failure into "no author", so no source that was read before reads differently.
- **Tests.** Joined with dev 0fc915b4 and the fix, 2,148 tests in and around what changed pass. The PM took out eleven rules one at a time, the three of the first review among them, and a test failed each time. The affected set is the session's own run, before the PM's fix. Pull request CI covers the rest and must be green before the merge.
- **Still possible:** on a first page, a heading outside the short list over a name and a post is taken for the title. No stored source has one. It stays as a known limit.
- **EC61D9 merges as it is.** Its four authors are right. A role's word inside a work's title goes to v1-e09-t103, before its recording.
- No deploy of its own: the next dev build and the cut worker's next image carry it.
