# Session report: v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author

| | |
|---|---|
| Task | `v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author` — A name from a menu, a list or a credit elsewhere on the page is never the cite's verified author |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t71-a-name-from-elsewhere-on-the-page-is-not-its-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t71-a-name-from-elsewhere-on-the-page-is-not-its-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author` |
| Session status | PARTIAL. Parts 1 and 2 are built. Waiting for the operator's recording of three model answers. |

## Summary

**Parts 1 and 2 are built, and the counts are the ones the PM expected.** On the 165 stored dev articles, 110 had a verified author before, 103
have one after part 1, and 109 after part 2. The five wrong authors are gone, and each of the five pages is now cited to its own authors. No
author of the 43 cards changes before the model step. Exactly three requests change: `ld-006`, `policy-005` and `case-02`.

**What is left is the recording:** three calls, about $0.02, stopped at $0.10. The block is under "Operator follow-ups". Until it is run, the
final cites of those three cards cannot be stated, so ac5 is NOT RUN and the goal stays InProgress.

**Part 1 is committed first and is complete by itself** (`a695286`), so it can merge alone. Both parts are ready, so they go in one pull
request, as ruled. Part 3 and ac4 are moved to a later task. The proposal the PM ruled on is this file at `8f3189d`.

No model call and no live request was made.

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

**The 43 cards:** 0 authors changed before the model step. The other 40 replay to the same cite.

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
3. **The stored cards keep their wrong authors** until they are cut again.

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
| ac5 | NOT RUN | The five wrong authors are gone and no author changes before the model step. The three final cites need the recording |
| Node: names from elsewhere checks pass | PASS | `pytest packages/debate_core/tests -k "author or byline or cite"`: 1,641 passed and 1 failed, 102 s. The failure is a 5-second timing test on a busy machine; see Checks |

## Operator follow-ups

**Record three model answers** (about 1 minute, about $0.02, stopped at $0.10). Use a new terminal window on the Mac. It signs in, replays all 43
cards free, and makes no call if any card but these three needs an answer. It prints each case's id, the calls and the cost.

```zsh
if ! cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author; then
  echo "STOP: the worktree is not there; no call was made"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this window; open a new one"
elif ! aws sso login --sso-session debate; then
  echo "STOP: the AWS sign-in failed; no call was made"
else
  uv run --frozen python -m tests.evals.cites.record_changed_cites ld-006 policy-005 case-02 --max-cost 0.10 || [ $? -eq 3 ] || echo "STOP: the command broke off; send back everything it printed"
fi
```

**Success** is a last line that starts `SUCCESS: 3 call(s)`. The number can be up to 6, when the model's first answer to a card has to be
repaired. Anything else ends in a line that starts `STOP:`. Send back everything it printed, either way.

After it, this session checks the integrity counts, commits the new score report in `tests/evals/baselines/cites`, and closes ac5. If a card's
author got worse, it stops and tells the PM.

## Checks

* **The affected set, run once:** 8,543 passed, 353 s; the slow tests, 45 passed, 36 s. None failed. dev has moved since, and nothing was run on the
  two together.
* **Left to the pull request's CI:** 14 test files with 193 tests, `tests/smoke` and the CLI's `bucket_mode`. I changed no file in either.
* **The one failure in the plan node's command:** `test_no_page_stalls_the_reading[10,000 bios]` allows 5 seconds. The machine's load was above 30.
  Run alone three times each, it took 2.4 to 3.1 s with this branch's code, and 2.3 to 5.0 s with the code before it, which failed once. It passed in
  the affected set.
* **ruff, pyright over the whole project, lint-imports (24 contracts), `check_thin_handlers.py`, `validate_specs.py`, `check_links.py` and
  `check_command_blocks.py --base origin/dev`:** clean.
* **Mutants:** 23 single changes to the new rules, each caught by a test.
* **The recording block** was run as printed, with stand-ins for `aws` and for the model, on copies of the stored answers. A good run ends in
  SUCCESS. A failed model command, a failed sign-in, a `DEBATE_` variable and a command that breaks off each end in STOP. In a separate run of the
  recording command, a card that needs an answer and was not named stopped it with no call made. The stored answers were not changed. The stand-in
  costs $0, so the price was checked on the 80 stored answers: the dearest was $0.0054.
* **A fault found this way and fixed:** when the model's first answer is refused and asked for again, the stored answer has another shape, and the cost
  could not be read. Eight of the 80 stored answers are like that.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 65 cases: 34 on where a name stands, 24 on the "how to cite" line, 7 on the recording command | 0 | About 6 |

Six existing tests changed. Four put their byline on a page with no title, which now verifies nobody, so they have a title. One expects a name away
from the title to be unverified. One passes a new field.

## Files changed

* `packages/debate_core/src/debate_core/retrieval`: new `author_place.py`, `own_column.py`, `own_citation.py`, `page_tree.py`, `page_title.py` and
  `person_names.py`; changed `citation_harvest.py`, `author_line.py`, `author_notes.py` and `own_statement.py`.
* `packages/debate_core/tests`: two new test files, four changed.
* `tests/evals/cites`: `record_changed_cites.py` and its test.
* `docs/data/cite-accuracy.md`, this task's spec and this report.

## Deviations from the spec

* **Part 3 and ac4 are not built,** by the PM's ruling. The spec says so now, with the PM's four corrections.
* **The recording has a small command of its own,** `record_changed_cites.py`. The PM asked for the changed cases, the calls, the cost and one last
  line, and the existing command does not name the cases beforehand or stop before a call.

## Decisions and assumptions

* The goal stays InProgress until the recording is checked.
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

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
