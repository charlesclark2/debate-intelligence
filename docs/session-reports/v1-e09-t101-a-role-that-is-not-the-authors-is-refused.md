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
there (Question for the PM).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-role-that-is-not-the-authors` | PASS | 1,439 passed in 49 s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the four shapes are refused | PASS | The new tests on the code before this task: 33 failed, 150 passed. Now all 183 pass. The other new cases are true roles that must stay, and step 5's tests |
| ac2: true roles in the same places stay | PASS | `test_a_role_set_by_the_name_is_still_one` (8 cases), and the "keep" cases of the thanks and hidden-job tests |
| ac3: the author's page is read, and no link back is fetched | PASS | `test_words_that_are_no_role_do_not_stop_the_authors_page_from_being_read` and the two link-back tests; those that refuse failed first |
| ac4: the eval cards and dev sources compared | PASS | 43 cards: none changes. 254 stored sources: 11 change, listed below, each read by hand |
| ac5: cards whose request changes | PASS | None of the 43 |
| Node: `uv run pytest packages/debate_core/tests -k "author_notes or cite_regions or credential or author"` | PASS | 1,439 passed in 49 s |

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

No fault was found. I also took out 18 of this task's own rules, one at a time. Each made at least one test fail at an assertion.

## Files changed

* **`debate_core.retrieval`:** `author_notes.py` holds the refusals and the link-back rule. `credential_dates.py` decides when a hidden job is
  the one the bio calls former. `bio_sentences.py` is new: it holds the thanks rule, which two readers of a bio share. `citation_harvest.py`
  gives the page's headings and own address, and leaves thanks out of a bio. `cite_regions.py` carries the headings, which the model never sees.
* **`debate_core.application`:** `author_sources.py`, `cite_choice.py` and `credential_years.py` apply those rules.
* **Tests:** `test_author_notes.py`, `test_credential_dates.py` and `test_author_sources.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 47 | 0 | about 2 |

It is over 25 because four shapes, their true counterparts and the three tests of step 5 were each asked for. They are rows of a few tables.

## Closing checks

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow` | The 294 chosen files: 11,954 passed. The slow tests after them were stopped by the 600-second limit, none failed; the machine was under heavy load from other worktrees |
| `ruff check .`, `ruff format --check .` | pass |
| `pyright` | 0 errors over the whole project. It was run in parts, because one run passed the time limit under that load |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 contracts kept; 103 handlers pass |
| `scripts/export_schemas.py --check`, `scripts/validate_specs.py` | pass |
| `scripts/check_links.py`, `scripts/check_command_blocks.py` | pass |

**Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either changed. The rest of the 108 slow tests is
left to the pull request's `slow-tests` job, which must be green before the merge.

## Deviations from the spec

* **Step 5 isn't in the spec.** It was built from the PM's instructions.

## Decisions and assumptions

* **A label is told by its place or its words:** a heading that ranks with the one the names stand under, or words that point at somebody
  from outside. No site is named in a rule.
* **A hidden job is former only for the same author and the same job:** held at the same place, and called present nowhere on the page. A surname
  that two authors share names neither of them alone. This replaces v1-e09-t52's rule for a credential read from the hidden data without a
  model, which dropped it when the page was unclear. It is kept now.
* **Thanks are refused in a marked bio too,** so a cite made without a model can't print them.
* **The rest of a sentence stays** when it says what the author is: "is grateful to ... and is a fellow at ..." keeps the post.

## Risks

* **`3YER68` now asks for a page that lists the author's works,** because the author's name links to it. It is one request, and such a page
  rarely states a role.
* **The rules read English sentences.** An unusual wording may still get through or be left out.

## Operator follow-ups

None.

## Question for the PM

**Should a task stop the PDF byline reader from naming a mentioned person as the author?** In `3TRMG9` a sentence broken across two lines
leaves a line that begins with "by" and a name. The credential rules now see that it isn't a byline, but the separate reader that takes
an author from a PDF's first page doesn't. The cite names the wrong person, now without a credential. I recommend a small task that
gives that reader the same rule. I left it alone because it changes who the author is, not what their role is.

## Follow-up work

Shapes I met that aren't among the four, by source id. None was touched.

* **Nearest to v1-e09-t102:** a title before the author's name in the credit line at a PDF's end (`3TRMG9`). It isn't one of that task's
  four shapes, so the PM may want to add it.
* **v1-e09-t103's:** I met none in the sources that changed.
* **Not a role, still read as a note:** entries of a reference list (`7GE8MZ`, `06S8W9`, `99Q62P`, `ASGGZ8`), a sentence of news about the
  author (`9HPXBC`), and fragments (`CA2E4Z`, `HY8X6Q`). None became a credential in the comparison.
* **Still open from v1-e09-t42:** "reports the bank's chief economist agreed", where nobody is named.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
