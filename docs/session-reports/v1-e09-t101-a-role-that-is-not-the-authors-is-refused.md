# Session report: v1-e09-t101-a-role-that-is-not-the-authors-is-refused

| | |
|---|---|
| Task | `v1-e09-t101-a-role-that-is-not-the-authors-is-refused` — A role that isn't the author's is refused |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t101-a-role-that-is-not-the-authors-is-refused.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t101-a-role-that-is-not-the-authors-is-refused.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t101-a-role-that-is-not-the-authors-is-refused` |
| Session status | COMPLETE |

## Summary

A credential is no longer read from a page label, from somebody the article quotes or mentions, from an institution the author only
thanks, or from a hidden job that the visible bio calls former. Such text no longer stops the author's own page from being read, and a
link that leads back to the article isn't fetched. The three tests asked for in step 5 are in, and found no fault in v1-e09-t52's rules.

Of 254 stored dev sources, 11 change. I read all 11 by hand: none loses a true role, and none gains another person's. No eval card changes,
so no `cite.choose` request does either. **Look first at `3TRMG9`:** its false role is gone, but the tool still names the wrong author
there (a later task; see the rulings below).

**After the PM's review at `ed19705`,** one false "former" and the lost roles it named are fixed ("What the PM's review changed"). The
stored sources and eval cards come out exactly as they did at the review.

## What the PM's review changed

The final tests on the code the PM reviewed: 16 failed. All pass now. Every example is made up.

| Fault | Now |
|---|---|
| A present job was called former when the bio calls another job in the hidden data former | "former" is written only when the job in the credential is the one the bio calls former, with and without a model |
| The same, for a title of two jobs: "Director and editor", beside "a former editor" there | Not called former, unless the bio calls both former |
| "..., whose research is funded by the Harbor Foundation, is a professor at Tide College" gave nothing | The post at Tide College stays, and the Harbor Foundation is never offered. The same between dashes or brackets |
| "is grateful to Tide College, where she is a professor" gave nothing | The sentence stays. Others thanked in it are left out |
| "Contact tracing researcher" and "contact editor at Harbor News" were labels | They are roles. "Contact the editor", "Contact our reporter" and a bare "Contact editor" stay labels. "Follow-up care nurse" had the same fault and is a role |

I found and fixed two more faults in the same rule, both in how a bio is read without a model:

* "thanks Dana Pike, who teaches at Port College and is a dean at Tide College" made the author the dean. Now it gives nothing.
* "is grateful to the referees and is helped by the Harbor Foundation" offered the foundation. Now it gives nothing.

**Still refused, because reading them needs a guess:**

* A person is thanked before the place, so "she" may be either: "grateful to Dana Pike at Tide College, where she is a professor".
* The last place can't be told from a list: "the Harbor Foundation and Harbor News, where she is an editor", or "the Institute for Land and
  Water, where she is a fellow".
* Another clause stands between the thanks and the post: "funded by the Harbor Foundation, where Dana Pike is a fellow, is a professor".
* The name stands where "she" would: "grateful to Tide College, where Quell is a professor".

**Still offered, as on dev:** "Mara Quell, funded by the Harbor Foundation, is a professor at Tide College" keeps the foundation's name in the
text about the author, because no "is" stands before "funded". It wasn't among the PM's shapes, and I left it.

## The PM's rulings of 2026-12-30

* **A hidden job that the page is unclear about keeps its credential.** The visible bio wins only when it is plainly the same author and the
  same job. `cut` still says to check a role that only the hidden data gives.
* **The PDF first-page reader that takes an author from a line starting with "by"** gets a small task of its own, after v1-e09-t102. A title
  before the author's name in the credit line at a PDF's end goes to that task too. Neither is changed here.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-role-that-is-not-the-authors` | PASS | 1,462 passed in 41 s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the four shapes are refused | PASS | The new tests on the code before this task: 33 failed, 150 passed. All of them pass now, with the 23 the review added. The other new cases are true roles that must stay, and step 5's tests |
| ac2: true roles in the same places stay | PASS | `test_a_role_set_by_the_name_is_still_one` (11 cases), and the "keep" cases of the thanks and hidden-job tests |
| ac3: the author's page is read, and no link back is fetched | PASS | `test_words_that_are_no_role_do_not_stop_the_authors_page_from_being_read` and the two link-back tests; those that refuse failed first |
| ac4: the eval cards and dev sources compared | PASS | 43 cards: none changes. 254 stored sources: 11 change, listed below, each read by hand. Compared again after the review: the same 11, and no difference from what was reviewed |
| ac5: cards whose request changes | PASS | None of the 43 |
| Node: `uv run pytest packages/debate_core/tests -k "author_notes or cite_regions or credential or author"` | PASS | 1,462 passed in 41 s |

## What changes in the stored sources

Ids are the last six characters of the article's id. "Request" means the text sent to `cite.choose`. A scripted answer stood in for the
model, so a credential here is what the rules let through, not what a model would write.

| Source | Before | Now | Request changes |
|---|---|---|---|
| `3YER68` | The heading of the next section was the author's role, with "(as of 2011)" | No credential and no year; `cut` names the author. The link on the author's name is now asked for (see Risks) | yes |
| `3TRMG9` | A person mentioned mid-sentence had a faculty post, taken for a byline | That post is no longer offered, so there is no credential and no year. The wrong person is still named as author | yes |
| `Z96FSM` | A label stood as one author's role | That author's own page is read and gives a true, present role | yes |
| `JM2H2H` | The same label under four of the authors | The label is gone from all four, and one more author's page is read. The limit of three pages a source leaves the other three without | yes |
| `FE970J` | A sentence the host says in an interview was a role | No credential; `cut` names the author | yes |
| `DY1DSF` | Two authors' thanks were offered as notes about them | Not offered as notes. One of the two paragraphs is still shown as the text's closing lines, and no institution in it is accepted for the author | yes |
| `HNYYG7` | "former", since v1-e09-t52, but the hidden present title was still shown to the model | The same credential, and the hidden title isn't shown | yes |
| `AD3XKN`, `548NF2`, `X9VZC2`, `3GYZKR` | The article's own address was asked for as another page | Nothing is asked for; the cite is the same | no |

* **v1-e09-t52's two sources** are `3YER68` and `3TRMG9`. Neither prints a role or a year any more.
* **Left out:** 14 stored snapshots that are held-out golden sources. They were never opened.
* **The eval cards:** all 43 replay from their recordings with the same text and the same scores, so they are scored as they are today
  until v1-e09-t103 records again. Held-out cards were compared by hash and not printed.

## Step 5: v1-e09-t52's three rules

| Rule taken out | Test that fails |
|---|---|
| A revised entry's year, for a credential the model wrote | `test_a_revised_entrys_role_is_as_of_the_revision_whoever_wrote_it[True]` |
| A revised entry's year, for one read from the page | the same test, `[False]` |
| A bio's printed year later than the day the page was read | `test_a_bio_is_as_of_the_date_it_prints_or_the_latest_year_it_names_after_the_article`, "a date printed for the bio, after the fetch" |

No fault was found. I also took out 18 of this task's own rules one at a time, and 19 more after the review. Each made at least one test fail.

## Files changed

* **`debate_core.retrieval`:** `author_notes.py` holds the refusals and the link-back rule. `credential_dates.py` decides when a hidden job is
  the one the bio calls former. `bio_sentences.py` is new: it holds the thanks rule and what stays beside thanks, which two readers of a bio share. `citation_harvest.py`
  gives the page's headings and own address, and leaves thanks out of a bio. `cite_regions.py` carries the headings, which the model never sees.
* **`debate_core.application`:** `author_sources.py`, `cite_choice.py` and `credential_years.py` apply those rules.
* **Tests:** `test_author_notes.py`, `test_credential_dates.py` and `test_author_sources.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 70 (47, and 23 after the review) | 0 | about 3 |

It is over 25 because four shapes, their true counterparts and the three tests of step 5 were each asked for, and the review added three faults. They are rows of a few tables.

## Closing checks

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow` | The 294 chosen files: 11,977 passed in 429 s. All 108 slow tests passed in 125 s |
| `ruff check .`, `ruff format --check .` | pass |
| `pyright` | 0 errors in the changed files and all of `debate_core.retrieval` and `debate_core.application`; the whole project passed before the review. A run over all of `packages/debate_core/tests` after it was stopped by the 115-second limit, so that is left to CI |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 contracts kept; 103 handlers pass |
| `scripts/export_schemas.py --check`, `scripts/validate_specs.py` | pass |
| `scripts/check_links.py`, `scripts/check_command_blocks.py` | pass |

**Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either changed. The whole-project `pyright` run is CI's too.

## Deviations from the spec

* **Step 5 isn't in the spec.** It was built from the PM's instructions.

## Decisions and assumptions

* **A label is told by its place or its words:** a heading that ranks with the one the names stand under, or words that point at somebody
  from outside. No site is named in a rule.
* **A hidden job is former only for the same author and the same job:** held at the same place, and called present nowhere on the page. A surname
  that two authors share names neither of them alone. This replaces v1-e09-t52's rule for a credential read from the hidden data without a
  model, which dropped it when the page was unclear. It is kept now, as the PM ruled. A title of two jobs is former only when both are.
* **Thanks are refused in a marked bio too,** so a cite made without a model can't print them.
* **The rest of a sentence stays** when it says what the author is: "is grateful to ... and is a fellow at ..." keeps the post,
  and so do the two shapes of the review.
* **A bare "Contact editor" under a name is a label.** It may be a job, but nothing tells, and refusing costs less than a false role.

## Risks

* **`3YER68` now asks for a page that lists the author's works,** because the author's name links to it. It is one request, and such a page
  rarely states a role.
* **The rules read English sentences.** An unusual wording may still get through or be left out.

## Operator follow-ups

None.

## Question for the PM

None. The one asked at first, about `3TRMG9`, is ruled on above.

## Follow-up work

Shapes I met that aren't among the four, by source id. None was touched.

* **Nearest to v1-e09-t102:** a title before the author's name in the credit line at a PDF's end (`3TRMG9`). The PM gave it to the
  task on the PDF first-page reader.
* **v1-e09-t103's:** I met none in the sources that changed.
* **Not a role, still read as a note:** entries of a reference list (`7GE8MZ`, `06S8W9`, `99Q62P`, `ASGGZ8`), a sentence of news about the
  author (`9HPXBC`), and fragments (`CA2E4Z`, `HY8X6Q`). None became a credential in the comparison.
* **Still open from v1-e09-t42:** "reports the bank's chief economist agreed", where nobody is named.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, complete, on the second review. The first, at ed19705, found one false statement and two lost roles on made-up pages. All three are fixed at 0248063.

- **Read:** the fix line by line, and the report. The other changes were read at the first review.
- **Tried:** 17 made-up sentences with thanks, 8 lines with "contact", 7 pages with a hidden job, and the shapes of the first review again. A current job stays current, a post beside thanks stays, and nobody else's post is given to the author. Where a sentence leaves it open, the role is refused, which is right.
- **Tests:** joined with dev after v1-e42-t31, 6,876 passed and none failed: the readers, evidence, cites and authors in `debate_core`, `tests/evals`, `tests/docs` and `tests/specs`. Lint, links and specs are clean.
- **Planted faults:** 23 over the two reviews, 18 caught. The five that weren't are gaps in the tests: a job called present again, "deputy editor" beside "Editor", a former job inside the hidden description, the same comparison on a linked page, and two hidden jobs with one title. The first four get a test in v1-e09-t102. The fifth is too rare to need one.
- **Rulings of the first review stand:** an unclear hidden job keeps its credential, and the PDF first-page byline reader is a task of its own.
- **Not repeated by the PM:** the comparison over the stored sources and the 43 eval cards. It rests on the session's count.
- **Left to CI, which must be green before the merge:** the rest of the suite, `tests/smoke`, `bucket_mode` and the types over all the tests.
