# Session report: v1-e42-t27-a-cites-missing-parts-are-filled-in-before-a-card-is-saved

| | |
|---|---|
| Task | `v1-e42-t27-a-cites-missing-parts-are-filled-in-before-a-card-is-saved` — A cite's missing parts are filled in before a card can be saved |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t27-a-cites-missing-parts-are-filled-in-before-a-card-is-saved.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t27-a-cites-missing-parts-are-filled-in-before-a-card-is-saved.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t27-a-cites-missing-parts-are-filled-in-before-a-card-is-saved` |
| Session status | COMPLETE |

## Summary

A web card whose cite has a gap can't be copied or downloaded until the person who cut it has answered every gap. Its page has a field
for each missing part. The page, Copy card and the Word file then hold one and the same cite, which ends by saying what was added by
hand. The answers are kept on the cut's own record. The policy is version 1.32. A card with no gap keeps its page, copy and file by a
character. Only the tub changes: there is no new permission, no larger image and no worker change.

**The Goal is Succeeded.** The coach looked at the made-up pages and both Word files on 2026-12-28 and said that everything looks good
(`ac10`). That was not an answer on the words proposed [below](#words-for-the-coach-to-settle), which are still open.

**Look first at:**

1. The coach's page, `~/.debate-intelligence/t27-finish-the-cite-coach-page/finish-the-cite.html`, 13 pictures of the real pages with
   made-up cards. Beside it are the Word files `1-filled-in.docx` and `2-no-author-no-date.docx`.
2. [Deviations](#deviations-from-the-spec): the form needs the site's script, as every form here does.
3. [Words for the coach to settle](#words-for-the-coach-to-settle): cases for which no approved sentence exists, and what stands there now.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cites-missing-parts-are-filled-in` | Done | Its command was run in two parts side by side, each under 115 s: core 1,225 passed, API 454 passed |

## Acceptance criteria

The tests are in `test_cite_answers.py`, `test_docx_cite.py`, `test_cut_page_words.py`, `test_cut_job_service.py`, `test_cut_job_adapters.py`,
`test_cut_job_on_a_page_with_a_gap_in_its_cite.py` and `test_student_cuts.py` in debate_core, the store contract
`debate_core.testing.contracts.cut_job_store`, and `test_cut_page_with_a_gap_in_its_cite.py` and the browser's `test_cut_page_in_chromium.py` in
debate_api.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `test_cut_page_words.py` holds every approved sentence, for one part and several. The page test reads them on the pages, with each field's label and help. The policy's sentences were copied from the spec |
| ac2 | PASS | `test_a_cut_is_copied_and_downloaded_once_its_student_fills_in_every_gap_in_its_cite` (each part alone and all four, by typed address) and `test_a_cut_card_with_a_gap_is_given_to_nobody_until_every_gap_is_answered` (both roles, no audit record). Failed first |
| ac3 | PASS | The same page test compares the page, the copy and the file. `test_the_workers_own_file_of_a_cut_with_gaps_is_given_with_its_cite_finished` and `test_a_cut_cards_word_file_changes_in_its_cites_words_and_in_no_other_byte`: every byte but the cite's words is the worker's |
| ac4 | PASS | `test_a_cut_whose_article_gives_no_author_and_no_date_is_given_with_a_cite_that_says_so`. The type refuses "none" for a title or a publication |
| ac5 | PASS | `test_what_a_cut_cards_cite_may_not_say_is_refused_by_part_without_its_words` (20 cases, with February 30, a future date, both answers, too long, control characters) and `test_markup_typed_into_a_cuts_cite_is_plain_text_on_every_page_and_in_the_copy_and_the_file` |
| ac6 | PASS | `test_a_cut_page_says_the_same_whether_or_not_what_was_typed_is_what_the_site_found`. The page and service tests search every log line and audit record for the typed values |
| ac7 | PASS | `test_only_who_asked_for_a_cut_may_fill_in_its_cite` (another student, a coach on a student's cut), `test_a_joined_cuts_cite_is_finished_by_a_coach_and_by_no_student`, `test_deleting_a_cut_job_erases_what_was_typed_for_its_cite` |
| ac8 | PASS | The page test reads the coach's list and page before and after. The coach's own cuts are cases of the joined test and the service test |
| ac9 | PASS | [Documents](#lines-taken-out) below. All are in this branch |
| ac10 | PASS | The coach looked at the page and the two Word files named in the summary, before the merge, and told the session on 2026-12-28: "Everything including the word files looks good for this." |
| Node: `pytest packages/debate_core/tests packages/debate_api/tests -k cut` | PASS | 1,225 and 454 passed |

**Failing first.** Against a skeleton that refuses nothing and keeps nothing: 76 failed, 1,133 passed in 15.8 s. Then 19 rules were broken
one at a time, and the tests caught all 19: the order of the two refusals, a student filling in a joined card, a write that failed but
was reported as saved, a field for a part that is no gap, a record before the file, the store's conditions, answers for other gaps, a
future date, a line end in a title, the repr, the note for "none", an organization turned round, markup in the file and in the form, a
file with no mark, the coach's table, and a typed value in a log.

**Unchanged by a character.** 1,569 pages, lists, copies, files, status answers, coach's pages and cites of cards with no gap were written
before the task and again at the end. None differs.

## How it is built

- **The answer** is one type in `cite_answers.py`, checked there. **Limits: 100 authors and 1,000 characters for all their names together, 500
  for a title, 200 for a publication.** A year has four digits and is 1000 or later. A date may not be after today, UTC. Control characters
  are refused, and invisible marks that a paste brings, such as a soft hyphen, are left out.
- **One save answers every gap.** The record's new attribute, `cite_answers`, is set whole by one conditional update: the job is there, is
  done, is this person's, is still on their list, and has exactly those gaps. So two saves at once leave one of them whole, and a record
  that is gone is not written again.
- **The Word file is the worker's own, with the words of its cite's paragraph changed.** Rendering again needs the format profile, which the
  tub's image doesn't hold, and could only be shown to give the same card. Changing one paragraph can't change any other byte. A file that
  is not one card with those marks is refused before any audit record.
- **The embedded manifest is not touched.** It says UNVERIFIED, and the missing parts are empty with the source `missing`. What was typed is
  not in it, so it never calls an added part verified. A reader of the manifest alone can't tell that somebody filled a part in; the cite's
  text says so.
- **The address of the form** is `POST /cut/{job_id}/cite`. It asks for the same permission, session, token and origin as removing a cut.

## The deploy

The tub changes and the worker doesn't. Nothing is applied. The runbook says this too.

| Tub | A record with answers |
|---|---|
| With `v1-e42-t26`, not this task | Ignores them and doesn't fail. It shows the marks again, never as filled in, and says that the cite is not finished. **It would let the card be copied and downloaded with its marks** |
| From before `v1-e42-t26` | Says that no card was cut, as it does for any card with a gap |

So the runbook says never to roll the tub back alone while cutting is on. A cut taken off the list can't be changed, and the coach still sees
its answers for the rest of its 90 days.

## Lines taken out

| Where | The line |
|---|---|
| Guide, *Cutting a card* | "You still get the card … and the cite has a mark where the part goes", with the table of marks |
| Guide, *Cutting a card* | "Open the article from the card's page, find the part there, and type it in everywhere its mark is, in the copy or the Word file. The author's mark is in the short cite and in the full one." |
| Guide, *Cutting a card* | "The marks are in what you copy and in the Word file too, so do this before you use the card." |
| Guide, *A gap in a cite* | "the student gets the card with a mark in that place", and "you see the same marked cite as the student" |
| Guide, *A gap in a cite* | "**The site can't show whether the student filled it in,** because they do that in their own copy. Look at the card in their file before a round." |
| ADR-0021 (6) | "and tells the student to add the part from the article", and "The site can't show whether the student added them." |
| Policy, the E42 gate's item 7 | "Its cite then has a mark in place of that part, and its page tells the student to add the part from the article." |
| The cut's page and the coach's pages | `v1-e42-t26`'s warning to type the parts in, and "The student was told to add what is missing" |

The draft page `site/content/pages/students-and-ai.md` was read. Every sentence stays true, and nothing was changed.

## Words for the coach to settle

Every approved sentence was found to be true and stands as written. These cases have no approved sentence:

| Case | What stands there now |
|---|---|
| A value that is too long, has more than 100 authors, or holds a control character | The site's "Reload the page and try again." The fields themselves stop at the limit, so few will meet it. Proposed: "That is too long, or has a character this site can't use. Type it again." |
| The answers could not be saved | "The cite could not be saved right now. Try again in a minute." New, made like the site's other messages |
| Every answer is "the article gives none" | The first line leaves out "You added …". The list still says "Card ready, you added part of the cite", and the table "Added by you, not confirmed". Proposed for the list: "Card ready" |
| One part is missing | "find it there, and type it in", and no "If the article doesn't give …" when only a title or a publication is missing |
| A student's joined card | Its first line stays `v1-e42-t26`'s, because "yet" would tell them that it can be saved later |
| Typed parts and "none" on one cut, for the coach | One line for the parts typed in, and one for each "none": "Cite gap: the author. The student says that the article names no author." |

**Two rows of the policy don't name what is typed** (*Personal data* and *Retention*, "Web cuts" and "A student's web cut"). Item 7 covers it.
Only approved text was put in. Proposed for both: "the parts of the cite the student typed in" after "the card".

## Files changed

| Where | Why |
|---|---|
| `debate_core.application` | `cite_answers.py` (new); the finished cite in `citation_service.py`; the cut job's record, service, card and words; the store's port |
| `debate_core.evidence` | `docx_cite.py` (new): another cite in a card's Word file |
| `debate_core.integrations`, `testing` | The answers in DynamoDB and in the fake, under one contract |
| `debate_api` | `cite_form.py` and `cite_form.html` (new); the pages of a cut, its list and the coach's; the script and styles |
| `docs` | The two ADRs, the policy, the guide, the runbook |

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 138 cases: 115 in 32 new functions, and 23 that the access tests make by themselves for the new address | 17 cases in 5 functions of `v1-e42-t26`, whose rule was replaced: a card given with its marks, and the old warning's words | About 8 in one process, 3 of them in the browser |

It is more than 25 because the order names about 20 cases, several for each part and each role, and because the store's rules, what a
student may take away and what may not be logged are access control and evidence rules, which keep their thorough tests.

**The affected set, once:** the main part ran 437 files in 298 s, **14,792 passed and 1 failed**. The slow part ran 11 files in 72 s, 87 passed. The failure was real:
`test_exposure_every_route_has_a_path_here` wants every address of the site in its list, and `/cut/{job_id}/cite` was not there. It was added, and
that file then passed (8 passed). Nothing but that one line of a test, the runbook's quoted message and this report changed after the run,
so the set was not run a second time.

**Other checks:** ruff check and format, pyright on the whole project (0 errors), lint-imports (24 kept), `check_thin_handlers.py`,
`check_links.py`, `check_command_blocks.py` and `validate_specs.py` all pass. `test_cut_page_in_chromium.py`, `test_tub_look_in_chromium.py` and
`test_web_cut_dev_journey.py` pass, and the dev journey's present steps still work.

**Left to the pull request's CI,** which must be green before the merge: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in
either was changed.

## Deviations from the spec

- **The form needs the site's script.** The order asks for a form that works without one, with the same protection as the other forms here.
  Both can't hold. Every form of the tub is sent by `app.js`, which adds the session's token and the body's checksum that the site's front
  door asks for, and a form sent without them is refused. The page is a plain HTML form with real labels, and the fields keep what was typed
  after a refusal because the page is not loaded again.
- **An address was added,** `POST /cut/{job_id}/cite`. The order's limits say that no route changes. That was read as the AI model's routes,
  beside prompts and pins, because a form has to be sent somewhere.

## Decisions and assumptions

- **A coach's joined cut has the fields,** as the spec's (11) says, and a student's has none, even when it is posted to by hand.
- **"Today" is the UTC day.** From early evening in Wisconsin, tomorrow's date is accepted.
- **A short cite with no author begins with the publication's name,** as the command line's does: `Harbor Tides ND [no author given; …`.
- **Answers this build can't read, or that fit other gaps, count as none.** The card then waits, and a warning without the values is logged.
- **Saving writes no audit record.** The spec asks for none. One log line has the job's id.
- **One layout fault was found on the coach's pictures and fixed.** "Added by you, not confirmed" stood under the row's name instead of under
  the value. A browser check now fails without the fix.

## Operator follow-ups

None.

## Follow-up work

- **`v1-e42-t05`'s follow-up:** the dev journey needs steps for finishing a cite. Its present steps don't meet one.
- **An old fault, not touched:** the cite code reads a comma in a harvested organization's name, such as "Alcohol, Tobacco and Firearms", as
  a last name first. An organization that a person types and ticks as one is kept whole.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete.

**What I checked.** I read the code, the pages' words and the documents against the spec's thirteen parts.

- **The gate.** Copy and download pass one check: the joined card's rule, then the cite's. Both refuse before the card is opened, and neither refusal writes an audit record.
- **The save.** It is one conditional write of one attribute. It needs the owner, a finished card, exactly those gaps, and a cut still on the list.
- **The Word file.** Only the text of the cite's two runs changes, and it is escaped. A file of any other shape is refused before the audit record.
- **Item 7 of the policy** has the spec's sentences from (12), word for word.
- **Tests.** 4,628 related tests pass on the branch joined with dev at d1a148bb. I planted three faults (a download with a gap still open, a student filling in a joined card, a file that keeps its marks), and the tests caught each. The pull request's CI covers the rest and must be green before the merge.

**Rulings.**

1. **The form needs the site's script:** accepted. Every form here does, and the session's token matters more than a form without a script.
2. **The new address, `POST /cut/{job_id}/cite`:** accepted. "No route changes" meant the AI model's routes.
3. **The words that had no approval:** the coach approved all three on 2026-12-28. The third is built. The first two are a small follow-up after the merge: "Card ready" in the list when every answer is that the article gives none; "That is too long, or has a character this site can't use. Type it again." under a field; and "The cite could not be saved right now. Try again in a minute." when a save fails.
4. **The policy's Personal data and Retention rows** name what the student typed in the next policy version: "the parts of the cite the student typed in", after "the card". The coach approved it on 2026-12-28. Item 7 already covers it.

**For the deploy.** Never roll the tub back alone while cutting is on, as the runbook says.
