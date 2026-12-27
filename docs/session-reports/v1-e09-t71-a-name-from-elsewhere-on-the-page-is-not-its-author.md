# Session report: v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author

| | |
|---|---|
| Task | `v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author` — A name from a menu, a list or a credit elsewhere on the page is never the cite's verified author |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t71-a-name-from-elsewhere-on-the-page-is-not-its-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t71-a-name-from-elsewhere-on-the-page-is-not-its-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author` |
| Session status | COMPLETE. Parts 1 and 2 are built and the three model answers are recorded. Part 3 is `v1-e09-t80`. |

## Summary

**Parts 1 and 2 are built, and the counts are the ones the PM expected.** On the 165 stored dev articles, 110 had a verified author before, 103
have one after part 1, and 109 after part 2. The five wrong authors are gone, and each of the five pages is now cited to its own authors. No
author of the 43 cards changes before the model step. Exactly three requests change: `ld-006`, `policy-005` and `case-02`.

**The recording is done and no card's author got worse.** The operator ran it on 2026-12-27: three calls, $0.0089. Every score of the 30 golden cards
is the same as in the last report, author 0.956 and 0.856 overall, and every integrity count is 0. The second set stays at 0.931.

**Two faults the PM found at `cb8f10f` are fixed,** and no count, author or request changed by it. They are under "After the PM's review at
`cb8f10f`".

**Part 1 is committed first** (`a695286`). Both parts are ready, so they go in one pull request, as ruled. The first fix below belongs to part 1. Part 3 and ac4 are moved to a later task. The proposal the PM ruled on is this file at `8f3189d`.

This session made no model call and no live request.

## What was built

| Commit | What it does |
|---|---|
| `d5d49b0` | Moves the page tree, the person's-name checks and the title match to modules of their own. No change in behavior |
| `a695286` | **Part 1.** `author_place.py` is the one function that decides where a name stands. The byline, `rel="author"`, `itemprop`, the byline's date and the byline excerpts in `page_text` all use it |
| `d08f65a` | **Part 2.** `own_citation.py` reads the page's own "how to cite" line, when Crossref, the metadata and the byline name nobody |
| `8e4427c` and after | The recording command, the spec's corrections and the accuracy guide |

Metadata and JSON-LD authors are not touched, and `v1-e09-t59`'s author line keeps its 14 lines and still wins. `html_extractor.py`, its version
and the web's words are not changed.

**One more way in was closed.** A line that starts "By ..." in comments or a footer could also become a candidate (`v1-e09-t42`'s reader). It now
has to stand in the article's own column. No stored page changes by it.

## After the PM's review at `cb8f10f`

**1. One related article directly under the title gave a verified wrong author.** The rule looked at the lines between the title and the name, and not
at the name's own line. Now a name whose own line also links to another article is that article's, and is dropped. On the PM's page the author is
the page's own byline, verified, and with no byline of its own the page has no author.

Three shapes beside it had the same fault, and are fixed too:

* The writer's name first and the link after it, on one line.
* A linked heading of two words over the name. It was taken for a link that holds only the author's name.
* An entry with a long summary. The name is now kept unverified, as the rule says for a name away from the title.

A link after the name that states an office, such as "Director of the Harbor Law Program", is where the author works, and the name still counts.

**2. A publication or a body could pass as a person in a "how to cite" line.** `own_citation.py` now refuses the line when a name holds one of about 100
more words, such as weekly, daily, gazette, herald, tribune, aid, relief, legal or rights. `person_names.py` is not changed. A few of the words are
also surnames, such as Post, so a page that names such a person only in that line gets no author.

**Counted again with the built code, with the model off:**

| | Expected | Found |
|---|---|---|
| Stored dev articles with a verified author, after part 1 | 103 of 165 | 103 |
| The same, after part 2 | 109 of 165 | 109 |
| Articles whose author changed since `cb8f10f` | 0 | 0 |
| Requests to `cite.choose` that changed, of the 43 cards | 0 | 0 |
| Cards with a saved answer | 43 | 43 |

## The counts, from the built code

| 165 stored dev articles | Before | After part 1 | After part 2 |
|---|---|---|---|
| With a verified author | 110 | 103 | 109 |
| With no author before the model step | 42 | 48 | 42 |

**Part 1, every article whose author changes** (the same eight as in the proposal):

| Article | Change | Right? |
|---|---|---|
| `01MATA0F1SCXX4PN14WVVH0PMN` | Wrong verified author removed | Yes |
| `01MATA196RCAMEFNYYSSSWZCWN` | Wrong verified author removed | Yes |
| `01MATA23KH39ZW3QQHJHQSHWCF` | Wrong verified author removed | Yes |
| `01MATA3338QC02FWY7WV5WQCQY` | Wrong verified author removed | Yes |
| `01MATAHWGYKYQ6VHEV844T2BPZ` | Wrong verified author removed | Yes |
| `01MA7H2VMHB9EPAQNVMQC5ZYCP` | Seven authors become the one right one, verified | Yes |
| `01MAGZ8QKBXFQKRVKZBXQYQXKD` | One of two right authors, verified, becomes none | Loss accepted by the PM |
| `01MA7RM9E47D2BY1N58CWCX85S` | Right author, no longer verified | Loss accepted by the PM |

**Part 2, every article whose author changes, after part 1:**

| Article | Change | Right? |
|---|---|---|
| The five pages in the first five rows above | No author becomes the authors the page states, verified | Yes, all five |
| `01MADXS88JMD77JNF8SHPN6QJD` | No author becomes the one the page states, verified | Yes |

**The six pages:** they are five, since the sixth card is a second cut of `01MATA3338QC02FWY7WV5WQCQY`. Their stored copies were read again with the
built code. A wrong name was in all five requests to `cite.choose` before, and is in none now, as candidate or as excerpt. None is an author.

**The 43 cards:** 0 authors changed before the model step, and exactly three requests changed. After the recording:

| Card | Author score | Verified | Final cite against the one before |
|---|---|---|---|
| `ld-006` | 1.000 | No, as before | The credential has the same words in another order. Its score is the same |
| `policy-005` | 1.000 | Yes, as before | The same |
| `case-02` | 1.000 | Yes, as before | The same |
| The other 40 | As before | As before | The same |

**Dates:** no stored page took its date from another article's entry, so no date changes.

### A page whose title is not found

**Seven dev articles and three golden cards, of 204 web pages. No right author is lost beyond the two accepted.**

| Page | Its author |
|---|---|
| `01MA7RM9E47D2BY1N58CWCX85S` | Right, from a labelled sidebar, no longer verified. One of the two accepted losses |
| `01MADZ59DDYQFC8PBE8RK8WQYN` | From the page's JSON-LD. No change |
| `01MADZ602P37T6YWJJ8ZJNT27A`, `01MAT9HSXPC22YRJBBF4XQ2J4F`, `01MAT9W15ZQKPGWNN46KYG7CGR`, `01MAT9ZAJEXVNSRSZNGDAEQ08H`, `01MATEQBMJ6PE39W8881CBS5W3` | The page has no byline, `rel="author"` link or `itemprop` author. No change |
| `ld-102`, `ld-103`, `pf-033` | The same. No change |

## Limits to know

1. **A menu right under the title can still be in one excerpt.** `cite.choose` is also shown the page's first lines under its title, as they stand.
   A menu there is never a candidate, never a byline excerpt and never verified. None of the menu's wrong names is in the
   five stored pages' requests.
   Leaving it out for all pages would change two more golden requests, `pf-033` and `pf-035`, so I did not.
2. **A "how to cite" line written "Surname, First" is refused,** since the ruling allows a full name or "Surname, I.". No stored page loses by it:
   the ones that write it that way have their authors from the metadata.
3. **Another article's entry right under the title still gives a wrong verified author in two shapes:** the writer's name on a line of its own above the
   link, and a link of fewer than four words that is no heading. I tried closing the first. It takes the right author from `01MA7H2VMHB9EPAQNVMQC5ZYCP`
   and changes the request of `case-04`, so I left it. The second looks the same as a link to the page's section beside its byline, and closing it
   changes the request of `pf-021`. No stored page has a wrong author by either.
4. **The stored cards keep their wrong authors** until they are cut again.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-name-from-elsewhere-on-the-page-is-no` | Done | Its test command is the last row of the acceptance criteria |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1 | PASS | The proposal at `8f3189d`, ruled on by the PM on 2026-12-27 |
| ac2 | PASS | `test_where_an_authors_name_stands.py`. On the old harvester 22 of its 27 cases failed, each at its own assertion. The other five are names that have to stay |
| ac3 | PASS | `test_own_citation.py`, and one test through the citation service |
| ac4 | MOVED | To a later task, by the PM's ruling of 2026-12-27 |
| ac5 | PASS | The recording ended in `SUCCESS: 3 call(s), $0.0089`. Replayed again by this session with no model: all 43 cards have an answer, no author changed, and integrity is 0. The five wrong authors are gone |
| Node: names from elsewhere checks pass | PASS | `pytest packages/debate_core/tests -k "author or byline or cite"`: 1,641 passed and 1 failed, 102 s. The failure is a 5-second timing test on a busy machine; see Checks |

## Operator follow-ups

None. The recording ran on 2026-12-27, with `python -m tests.evals.cites.record_changed_cites ld-006 policy-005 case-02 --max-cost 0.10`, and ended in:

`SUCCESS: 3 call(s), $0.0089, 3 changed case(s): case-02, ld-006, policy-005`

## Checks

* **The affected set, run again after the PM's review:** 10,546 passed and 2 expected failures, 352 s; the slow tests, 45 passed, 47 s. None failed.
  While it ran, only the wrapping of one docstring changed. Before the review it was 8,543 and 45 passed. dev has moved since this branch started,
  and nothing was run on the two together.
* **Left to the pull request's CI:** 16 test files with 198 tests, `tests/smoke` and the CLI's `bucket_mode`. I changed no file in either.
* **The one failure in the plan node's command:** `test_no_page_stalls_the_reading[10,000 bios]` allows 5 seconds. The machine's load was above 30.
  Run alone three times each, it took 2.4 to 3.1 s with this branch's code, and 2.3 to 5.0 s with the code before it, which failed once. It passed in
  the affected set.
* **ruff, pyright over the whole project, lint-imports (24 contracts), `check_thin_handlers.py`, `validate_specs.py`, `check_links.py` and
  `check_command_blocks.py --base origin/dev`:** clean.
* **Mutants:** 23 single changes to the new rules, each caught by a test. After the PM's review, 32: 31 are caught. The other takes "aid" out of
  the word list, and "Legal Aid" is still refused by "legal".
* **Red first, after the PM's review:** on `cb8f10f`'s code, 9 of the 11 new rows failed, each at its own assertion. The other two are names that have
  to stay.
* **The recording block** was run as printed, with stand-ins for `aws` and for the model, on copies of the stored answers. A good run ends in
  SUCCESS. A failed model command, a failed sign-in, a `DEBATE_` variable and a command that breaks off each end in STOP. In a separate run of the
  recording command, a card that needs an answer and was not named stopped it with no call made. The stored answers were not changed. The stand-in
  costs $0, so the price was checked on the 80 stored answers: the dearest was $0.0054.
* **A fault found this way and fixed:** when the model's first answer is refused and asked for again, the stored answer has another shape, and the cost
  could not be read. Eight of the 80 stored answers are like that.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 76 cases: 41 on where a name stands, 28 on the "how to cite" line, 7 on the recording command | 0 | About 7 |

Six existing tests changed. Four put their byline on a page with no title, which now verifies nobody, so they have a title. One expects a name away
from the title to be unverified. One passes a new field.

## Files changed

* `packages/debate_core/src/debate_core/retrieval`: new `author_place.py`, `own_column.py`, `own_citation.py`, `page_tree.py`, `page_title.py` and
  `person_names.py`; changed `citation_harvest.py`, `author_line.py`, `author_notes.py` and `own_statement.py`.
* `packages/debate_core/tests`: two new test files, four changed.
* `tests/evals/cites`: `record_changed_cites.py` and its test.
* `tests/evals/baselines/cites/cite.choose-1.1.0-where-a-name-stands__all.json`: the golden cards' new score report.
* `docs/data/cite-accuracy.md`, this task's spec and this report.

## Deviations from the spec

* **Part 3 and ac4 are not built,** by the PM's ruling. The spec says so now, with the PM's four corrections.
* **The recording has a small command of its own,** `record_changed_cites.py`. The PM asked for the changed cases, the calls, the cost and one last
  line, and the existing command does not name the cases beforehand or stop before a call.

## Decisions and assumptions

* The goal is Succeeded. ac4 is the one criterion not met here, and by the PM's ruling it is not a condition of this task.
* The recorded answers stay on the operator's machine, as before.
* `v1-e09-t70` is running beside this one. dev has moved since this branch started and still merges without a conflict. Whichever finishes second
  syncs first.

## Follow-up work

* **Already filed by the PM on dev:** part 3 is `v1-e09-t80`, and the web's words for an unconfirmed author are `v1-e42-t19`.
* **A date with no day gets today's day.** When a page states only a month, the date reader fills in the day the page is read. Three stored
  articles change their date from one day to the next: `01MATAN3C5PNV99JZEJ2JTK4R1`, `01M9VT6DWXBDRZKXYC9N454NKT` and
  `01MAR5H3BDZX9FT9ZMA98TYMM4`. It was so before this task, and is not changed here.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at `1704def`.

* **Parts 1 and 2 match the rulings of 2026-12-27.** One function decides where a name stands, and the byline, `rel="author"`, `itemprop`, the byline's date and the byline excerpts all use it. The "how to cite" line is read last, and one doubt refuses it. Metadata, JSON-LD and `v1-e09-t59`'s author line are untouched.
* **The two faults found in review are fixed.** I ran my own made-up pages on the code before and after. A related article on one line under the title no longer beats the page's own byline, and a publication or a body in a "how to cite" line is refused.
* **The counts are taken from this report,** because the stored articles are on the operator's machine: 110 verified authors before, 103 after part 1 and 109 after part 2, with the five wrong authors now right. Two right authors lose their mark, `01MA7RM9E47D2BY1N58CWCX85S` and `01MAGZ8QKBXFQKRVKZBXQYQXKD`, both accepted in the rulings, and `01MADXS88JMD77JNF8SHPN6QJD` gains one.
* **Joined with dev at `4981b127`,** which holds `v1-e09-t70`: no conflict, and 2,403 related tests pass.
* **The two shapes left open do not block this.** No stored page has a wrong author by either, and closing either changes a recorded request. They go to `v1-e09-t72`, which records `cite.choose` again if it needs to. So does the date that takes today's day when a page states only a month.
* **Left to CI:** `tests/smoke` and the CLI's `bucket_mode`. They must be green before the merge.
