# Session report: v1-e09-t94-a-place-or-a-subject-before-a-role-is-never-an-author

| | |
|---|---|
| Task | `v1-e09-t94-a-place-or-a-subject-before-a-role-is-never-an-author` — A byline that names only a place or a subject and a role credits nobody, and hides no real writer |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t94-a-place-or-a-subject-before-a-role-is-never-an-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t94-a-place-or-a-subject-before-a-role-is-never-an-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t94-a-place-or-a-subject-before-a-role-is-never-an-author` |
| Session status | PARTIAL |

## Summary

A byline that names only a place or a subject and a role now credits nobody, and a different writer in the metadata is kept and marked as not confirmed. The four older faults of v1-e09-t92's report are closed by one
rule in `retrieval/joined_by.py`, except for one part of ac3. Every fault of the spec was reproduced on made-up pages first. On the stored pages nothing changes: 253 dev sources and 43 cards have the same cites, field by field, and all requests to
`cite.choose` are the same. The golden cards stay at 0.880 and the second set at 0.931.

**The phase stays `InProgress`, because ac3 is not met in full.** ac3 and ac5 can't both hold without a recording: one name with an agency behind a comma still keeps the agency in two stored cites, because the fix changes a recorded request (`case-08`), and the brief stops there. It is the first item under Deviations.

## What a byline gives now

"Metadata" is a page whose metadata names a different person, Dana Pike.

| Line or mark | Credited | With that metadata |
|---|---|---|
| The eight bylines of part 1, such as "By Hong Kong Correspondent" | Nobody | Dana Pike, marked |
| "By Harbor Silt Correspondent", a place on no list | Harbor Silt, verified. **Still wrong** | Dana Pike, marked |
| "By Mara Quell Contributor" | Mara Quell, verified, as before | Dana Pike, marked. Before, Mara Quell, marked |
| "By Mara Quell, Port City Reporters" | Mara Quell | Mara Quell, marked |
| "By Mara Quell, Tobin Asher Staff Writers" | Both, as before | Both, marked |
| "Staff Writer Mara Quell", "Hong Kong Correspondent Mara Quell" | Mara Quell | In a line Mara Quell, in a mark Dana Pike. Both marked |
| "Mara Quell, Tobin Asher and Linh Le" | All three, in a mark too | Marked |
| "Mara Quell and Staff", "Mara J. Quell*Affiliation" | The person, without "Staff" or the star's word | Marked |
| "Editor Dean Quell", "Dean Mara Quell", "District Judge Mara Quell" | Nobody | Dana Pike, marked |
| "Judge Mara Quell", "Ambassador Mara Quell" | The whole, verified | Marked |

**The choice for point 6.** "By Editor Dean Quell" may be Dean Quell or an editor called Dean, so it credits nobody. "Dean Quell" in the metadata stays verified. "By Judge Mara Quell" is one person in either reading, so the whole is credited, as "Dr." and
"Senator" are. My first version credited nobody there, and that took the mark off a right author on `pf-004` and `01M7V45JV0MPZZ2F9HPN25ASRE`.

**The list.** `_A_BEAT` in `person_names.py` is one table in ten groups. A place counts only as the whole name, so "Ana Santa Cruz" stays a person. No phrase had to be left off: none is a name among the 898 harvested values on the 296 stored pages.

**What is still read wrong** (in the limits of `joined_by.py`, each tried on a made-up page)

* A place on no list is verified when the metadata names nobody. Before a role for more than one, "By Mara Quell, Harbor Silt Reporters", it is a second writer.
* **New in marks:** an outlet or a place behind a comma that is shaped like a name, "Mara Quell, Silt Tides", is a second writer. A line did this before. It follows from crediting every full name of a list.
* In a mark, a writer behind a role is not read: "Mara Quell, Staff Writer, and Tobin Asher". Nor is an unmarked name after a footnote's word.

## How many stored pages have the shape

Counted before the change, on 251 HTML pages. A line with the role right after two words is on none.

| Shape | Page | A person's name | Metadata |
|---|---|---|---|
| "By" line, a comma before the role | `01M7V467TNE55X2336N67A104A` | Yes | Different |
| The same | `policy-002` | Yes | Different |
| Mark, the role right after two words | `01MA6JFGQ6HPKCGZW6WRQPK07V` | Yes | Same |
| The same | `01MA7G8E4TVRXM5YH9MNSK4N09` | Yes | Different, a login |
| The same | `01MAR5H3EKP5PMS5XTXGT3C3RP` | No | Different |
| The same, but another article's | `01MASYHZ01E1MNFHE18XEF2SM8` | Yes | Nobody |

A comma shows that the two words are a name, so today's rule stays for the first two.

## Every value that changed

None, in value, source, verified mark or raw text. So point 4 of the brief takes no right name out of any stored field.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-place-is-never-an-author` | Done, except for that part of ac3 | The red tests are their own commit, `efe117c`; the build is `1cf13c7` to `59b4799` |

## Acceptance criteria

"The four files" are `test_authors_a_page_prints.py`, `test_dates_a_page_prints.py`, `test_an_account_is_not_an_author.py` and `test_credited_authors.py` in `packages/debate_core/tests/application`, run with `scripts/hard_stop.py 115 python -m pytest`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The four files at `efe117c`, before any change in the code → 86 failed, 896 passed, each at an assertion. Now → 992 passed. Some rows were written after the code, for faults found while building, and were not run red. Each byline is tried in a line and in four kinds of mark, with no name in the metadata and with "Dana Pike" |
| ac2 | PASS | The same runs: a city, a place and a subject behind a comma, and two writers before one role |
| ac3 | **FAIL in one part** | The same runs: a role first, a list, "Staff" and a star are closed, in a line and in four kinds of mark. **Not closed:** an agency or an unknown outlet behind a single name, in a mark that gives one name whole. It is the first item under Deviations |
| ac4 | PASS | The same runs: "Santa Quell", "Sierra Quell", "Mara Kong", "Mara Dean", "Mara Judge" |
| ac5 | PASS | Cites and requests saved before the change and at `59b4799`: 0 of 253 dev sources and 0 of 43 cards changed, with no model and with the recorded answers. The 34 and 15 requests are the same |
| ac6 | PASS | `docs/data/cite-accuracy.md` has a section in counts and ids. The limits were run on made-up pages and do what the text says |
| Plan node: `pytest packages/debate_core/tests -k "cite or citation or author or byline"` | PASS | In three parts → 1,413 passed; 201 passed; 1,114 passed and 2 expected failures |

Other checks:

| Check | Result |
|---|---|
| Final replay of the golden cards, compared field by field with `cite.choose-1.1.0-a-key-with-both-authors__all.json` | Only the run's name and commit differ; 0.880, integrity 0 |
| Final replay of the second set | 0.931, integrity 0 |
| `scripts/affected_tests.py --run --slow` | At `59b4799`: 280 of 986 test files; 11,048 passed, and in the slow part 101 passed. Two earlier runs don't count: I stopped one after finding a fault of mine, and the other hit its 600 seconds on a busy machine, with two timing tests failed. Those two take the same time on the old code and pass now |
| ruff check and format, pyright on the whole project, lint-imports | Clean; 0 errors; 24 contracts kept |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `check_thin_handlers.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | All OK |
| 29 planted breaks, one at a time | 27 caught at first. Two tests were written for the others, and all 29 are now caught |
| 2,214 made-up bylines, on the code before this task and now | A right author verified on 1,247 before and 1,324 now. No right verified author or day is lost. One mark is newly read as an incomplete list: three writers and a number give two, where they gave one |
| Marks of up to 24,000 characters | A mark that lists 2,000 names stalled the cite for over 5 seconds in my first build. A length limit closes it, and the existing stall test now covers it, shown failing without the limit |

Left to the pull request's CI: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed.

## Files changed

* `debate_core/retrieval/person_names.py`: the list of places and subjects, and titles that are roles. `joined_by.py`: the role before a name, the star, and the limits.
* `author_line.py`, `author_place.py`, `citation_harvest.py`, `own_column.py`, `printed_date.py` and `application/credited_authors.py`: they go by it. `credited_authors.py` holds the ruling on metadata.
* The four test files, `test_author_sources.py`, `docs/data/cite-accuracy.md`, this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 83, as rows and 15 new functions | 1 | Not measured apart. All 992 of the four files take 6 s with four workers |

More than 25, because the spec names many shapes and each is one row. 

## Deviations from the spec

* **An agency behind one name stays in the name in some marks.** Where an element gives one name whole (a link, `rel="author"`, `itemprop`), "Mara Quell, Associated Press" is verified whole, as before. The spec wants the outlet off. I built that, and it was right on both
  stored pages, `case-08` and `01MAGW79456DCVYNRHHV43KC2Z`, but it changed `case-08`'s request to `cite.choose`. So I took it out. In a line, in a byline's own text and in a list of two or more, the outlet does come off.
* **Existing tests turned around by the rulings.** Four in `test_authors_a_page_prints.py` expected the line's name to replace the metadata's beside two words and a role. One in `test_an_account_is_not_an_author.py` expected only the first name of a mark's list. The
  removed row expected "By Mara Quell and Staff" to leave another name verified.

## Decisions and assumptions

* **Only a role right after two words keeps the metadata's name.** After a comma, a bar or a bracket the words are a name, and the line's name wins, as today.
* **A listed place on a line with no role is nobody too:** "By Hong Kong" was credited before. It comes from there being one list.
* **A mark that says only "Staff" stays as it was,** since an earlier task's test pins it. "Staff" is dropped beside a person.
* **An unclear mark inside a link now also marks a different name in the metadata.** Before, it did so only when the link held few other words.

## Operator follow-ups

None.

## Follow-up work

* **For the PM to decide:** whether to take the agency off in the marks above. It needs one new recording, for `case-08`. Until then that card's quals, which are only the agency's name, come out empty.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial. The task stays `InProgress` for ac3, which a second part closes.

* **What I tried:** 40 made-up bylines and 35 outlets behind a name, in a line and in three kinds of mark, on dev and on this branch. Listed places and subjects now credit nobody, a role before a name comes off, "Staff" and a footnote's word come off, and people with a place in their name are still credited.
* **Tests:** joined with dev at 343e6be, 11,883 related tests passed. One failed, `test_a_stored_blob_is_read_only`, which fails in my container on plain dev too. I planted eight faults and the tests caught all eight. The rest is left to the pull request's CI, which must be green before the merge.
* **Not repeated by me:** the comparison of the 253 dev sources and the 43 cards. I rely on the session's figures.

**Ruling on the agency:** yes, it comes off in a mark too, with one new recording for `case-08`. It does not hold this merge: the writer is right, and only the agency's name is stuck to it, as it is on dev today.

**A side effect to close with it.** An outlet shaped like a name is a second verified writer: "Mara Quell, Boston Globe", "Miami Herald", "Chicago Tribune". A line did this before. In a mark classed as a byline it is new here: dev credits Mara Quell alone, rightly, and so it does when the metadata names only her. Syndicated stories print this shape, though none of the stored pages changes. It is worse than the agency, since the cite confirms a newspaper as a person, so the second part fixes both.

**A small one:** with another person in the metadata, "By" and a `rel="author"` link that says "Harbor Silt Correspondent" still verifies Harbor Silt, as on dev. The limits in `joined_by.py` say the metadata's name is kept.

**The second part is on prod before the first student's grant** (`v1-e42-t06`). The dev deploy and the dev journey don't wait for it. The choice for point 6, the one list of places and the tests turned around by the rulings are accepted as built.

## Resumed 2026-12-29: an outlet after a writer's name

**Session status:** COMPLETE. The operator recorded `case-08` after the PM's go: one call, $0.0029. The session called no model.

An outlet or an agency behind a writer's name is no longer part of the name or a second writer, in a line and in a mark. All three rulings of 2026-12-29 are built, and ruling 2's marking stays in, since it takes the confirmed mark off no stored author. Two stored cites change, both only by losing the agency.
Of the requests to `cite.choose`, only `case-08`'s changes.

**The phase is `Succeeded`.** After the recording, both sets were replayed with no model: the golden cards are at 0.880 and the second set at 0.931, with integrity 0 on both. `case-08`'s author is verified. That closes ac3.

### What a page gives now

| Line or mark | No name in the metadata | "Mara Quell" there | "Dana Pike" there |
|---|---|---|---|
| "Mara Quell, Boston Globe", and the 12 other outlets of ruling 2, with Associated Press, The Boston Globe and New York Post | Mara Quell, verified | The same | In a line Mara Quell, in a mark Dana Pike. Both marked |
| The same after a bar, a slash or a dash, or with a link of its own | Mara Quell, verified | The same | The same |
| "Mara Quell, Silt Tides", an outlet on no list | Both, verified. **Still wrong** | Both, marked | As the first row, with both names in a line |
| "Mara Quell, Tobin Asher" | Both, verified | Both, marked | The same |
| "Mara Quell and Tobin Asher", or a mark of Tobin Asher's own | Both, verified | Both, verified | Not changed |
| "By" and a link that says "Harbor Silt Correspondent" | Harbor Silt, verified. **Still wrong** | Mara Quell, marked | Dana Pike, marked |

The third and fourth rows have the same shape, so ruling 2 also marks a real second writer whom only a comma adds. That is its price, and no stored page pays it.

### Every value that changed

| Id | Kind of change |
|---|---|
| `01MAGW79456DCVYNRHHV43KC2Z` | authors: the agency came off. Verified before and now, and right |
| `case-08` | authors: the same. Its quals come from the newly recorded answer, are not verified, and score as before |

### Acceptance criteria

"The four files" are the same as in the first part.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, ac2, ac4 | PASS | The four files → 1,033 passed |
| ac3 | PASS | The agency comes off in a line and in four kinds of mark, in the same run. The recording ended in `SUCCESS: 1 call(s), $0.0029, 1 changed case(s): case-08`, with its author score at 1.000. The replays are in the table below |
| ac5 | PASS, with the change the PM allows | 1 of 253 dev sources and 1 of 43 cards changed, both listed above. All 34 requests of the golden cards are the same, and 14 of the second set's 15 |
| ac6 | PASS | `docs/data/cite-accuracy.md` has the second part in counts and ids |
| Plan node: `pytest packages/debate_core/tests -k "cite or citation or author or byline"` | PASS | In two parts → 1,462 passed; 1,335 passed and 2 expected failures |

**Shown failing first.** On the code before this part, 31 of the 569 cases of `test_authors_a_page_prints.py` fail, each at an assertion. 23 of them were committed before the build (`58d1d6d`). The other 8 are for faults found while building.

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once, at `3bbddc3` | 284 of 990 test files: 11,262 passed, and in the slow part 101 passed. None failed |
| Golden cards replayed after the recording, compared field by field with `cite.choose-1.1.0-a-key-with-both-authors__all.json` | 0.880 on 30 cards, integrity 0. Only the run's name and commit differ |
| Second set replayed after the recording, compared with the first part's replay | 0.931 on 13 cards, integrity 0. First author right on 13, quals on 11. Every score, source and mark is the same |
| ruff check and format, pyright on the whole project, lint-imports, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions`, `validate_specs.py` | Clean; 0 errors; 24 contracts kept |
| 18 planted breaks, one at a time | 14 caught at first. Tests were added for the other four, and all 18 are now caught |
| 2,214 made-up bylines, before this part and now | The same 1,324 right verified authors. No right author or day is lost, and none is newly wrong |
| The new outlets against the 898 names and other values read from the 296 stored pages | None matches, so nothing was left off the list |
| Marks of up to 24,000 characters | At most 0.3 seconds |
| The recording command, given only `pf-024` | It stopped with no call, and named `case-08` as the one card that needs an answer |

Left to the pull request's CI: `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either was changed.

### Files changed

* `retrieval/person_names.py`: the outlets, in the list `names_a_body` reads. A word that is a surname too, such as Post, Star, Sun or Ledger, is not an ending word; those outlets are listed whole.
* `retrieval/author_line.py`, `author_place.py`, `citation_harvest.py`, `joined_by.py` and `application/credited_authors.py`: the rules, and the limits in their docstrings.
* `test_authors_a_page_prints.py`, the spec's dated note, `docs/data/cite-accuracy.md`, this report.

### Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 42 cases, in 10 new functions | 1, whose behavior ruling 2 replaces | Not measured apart. The four files take 8 to 12 s with four workers |

More than 25, because ruling 2 names 13 outlets and each is one row.

### Deviations from the spec

None.

### What is still read wrong

The PM accepted these as limits on 2026-12-29.

* An outlet on no list, with no name in the metadata (the table's third row).
* "By Mara Quell and Boston Globe" in a line credits nobody, so a different name in the metadata stays verified. It works like "and Associated Press" does today: an existing test wants a line with a person and a body left alone. A mark credits Mara Quell.
* An outlet before the name: in a mark "Boston Globe, Mara Quell" credits the outlet or the whole text, verified, when the metadata names nobody. In a line it credits nobody. Before this part it was two verified authors.

### Operator follow-ups

None left. The operator ran the recording on 2026-12-29 with this block:

```zsh
if ! cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t94-a-place-or-a-subject-before-a-role-is-never-an-author; then
  echo "STOP: the worktree is not there; no call was made"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this window; open a new one"
elif ! aws sso login --sso-session debate; then
  echo "STOP: the AWS sign-in failed; no call was made"
else
  uv run --frozen python -m tests.evals.cites.record_changed_cites case-08 --max-cost 0.10 || [ $? -eq 3 ] || echo "STOP: the command broke off; send back everything it printed"
fi
```

It ended in `SUCCESS: 1 call(s), $0.0029, 1 changed case(s): case-08`.

**The recorded answer is not committed.** The second set's answers, pages, reports and detail stay in its folder outside the repository. The recording also rewrote the golden cards' committed report. Only its commit and its mode differed ("fill" for "replay"), and no score, so the file was restored.

### Follow-up work

* **An outlet inside a name in the metadata gets its own small P3 task** (the PM's answer of 2026-12-29). The rulings are about lines and marks. A page whose author tag says "Mara Quell, Boston Globe" or "Mara Quell and Boston Globe" is still cited with that whole text, verified. The second was two verified authors
  before this part. No stored page has either.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete. This is the second part; it closes ac3 and with it the task.

* **What I tried:** the same 40 made-up bylines and 35 outlets as in the first review, in a line and in marks. Every listed outlet and agency now comes off the name, and none of them is a second writer. With another person in the metadata, a link that says "Harbor Silt Correspondent" no longer replaces that person.
* **The recording:** I read the block before it ran and Charlie's output after. One call, $0.0029, for `case-08` alone. Both sets hold, 0.880 and 0.931 with integrity 0, and `case-08`'s author is right and verified. The recorded answer is not in the repository, and the golden report is restored.
* **Tests:** at e1539ae, on dev at 8a9f39a, 11,977 related tests passed and two failed. `test_a_stored_blob_is_read_only` fails in my container on plain dev too. `test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite` passed its 5 seconds while my runs overlapped; alone it takes 2.0 seconds, against 1.9 on dev. I planted eight faults and the tests caught all eight. Only documents and the phase changed after that commit. The rest is left to the pull request's CI, which must be green before the merge.
* **Not repeated by me:** the comparison of the 253 dev sources and the 43 cards.

**Rulings.** An outlet inside a name in the metadata gets a small P3 task, and is no gate. The cases under "What is still read wrong" are accepted as limits. The price of ruling 2 is accepted too: when the metadata names only the first of two real writers and a comma alone adds the second, both are shown and marked as not confirmed.
