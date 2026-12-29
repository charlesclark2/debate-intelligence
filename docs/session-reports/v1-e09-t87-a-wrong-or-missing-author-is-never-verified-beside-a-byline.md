# Session report: v1-e09-t87-a-wrong-or-missing-author-is-never-verified-beside-a-byline

| | |
|---|---|
| Task | `v1-e09-t87-a-wrong-or-missing-author-is-never-verified-beside-a-byline` — A cite never verifies one author when the page prints another, or a date that is no publication date |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t87-a-wrong-or-missing-author-is-never-verified-beside-a-byline.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t87-a-wrong-or-missing-author-is-never-verified-beside-a-byline.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t87-a-wrong-or-missing-author-is-never-verified-beside-a-byline` |
| Session status | COMPLETE |

## Summary

All four faults were reproduced on made-up pages first, and each is closed. On the 43 cards and the stored dev sources no
right verified value is lost and no field is newly verified and wrong. The two authors of part 4 are verified. Of the 43
requests to `cite.choose`, only those of `pf-024` and `pf-027` change.

The operator recorded those two answers on 2026-12-28 for $0.0068. The cite eval scores as before, 0.877 on the golden cards and 0.931 on the second
set, with every integrity count at 0.

**For the PM to look at first:** how a label is told from a section's name, and its limits, in the next section.

## How each rule decides

**1. "By" with no space** (`retrieval/joined_by.py`). A capital letter after "By" proves nothing by itself. The space is put in
only when all four of these hold. The line then passes through every condition of A, unchanged.

| Rule | What it stops |
|---|---|
| The next letter is a capital, and "By" is not in capitals with it | "Bylaws", "Byron", "Bypass", "ByteDance" |
| What follows reads as a person's full name, up to a comma, "and", a bar or a day | "ByHeart" |
| None of its words is a business's, or one the page also writes in small letters | "ByDesign Studio" |
| The page does not use the joined word as a word, in its site's name or its text | A pier called "ByMara" |

When the rest does read as a name but the line is in capitals ("BYMARA QUELL"), or one of the last two rules stops it, the line is
unclear. It credits nobody, and a different name in the metadata is not verified beside it. A name the line may give stays
verified. A line that names only a business is clearly no byline, and holds nothing back. `pf-024` also has its day right after
the names with nothing between, so names now end at a whole day.

**2. Two places** (`application/credited_authors.py`). Condition C is applied between the structured data, each tag and the byline,
before the author line is read. A line that verifies by itself settles them first. The order of the places makes no
difference. A name written twice, or in two spellings by `same_person`, is one person. So is a writer's own handle beside the
name, which one stored page needed to keep its right author. Lists of more than 100 authors are compared by spelling only: a physics
paper has thousands, and comparing each pair stalled the cite.

**3. The label before a day** (`retrieval/day_label.py`). A short line (12 words or fewer) right before the day is a label unless
something shows that it is none. So no list decides it, and "Permit lapses" and "Hatch count", which are on no list, hold the day back.

**How a label is told from a section's name.** Not by its words, which look alike. A section's name counts only when the page itself
shows that it is one: its article is typed or tagged with it, a menu links to it, the site is named so, or it is a folder in the
page's address or in the line's own link. Some thirty names that nearly every site uses ("News", "Opinion") need no such sign. A word
of labels ("due", "deadline") makes the line a label even if a menu links to it.

What stands right before the day on the 91 stored pages that print one, 97 places in all:

| Before the day | Places | On pages whose date rests on the printed day alone |
|---|---|---|
| A name, a byline or the author's role | 59 | 2 |
| The title or the page's description | 22 | 3 |
| A picture's credit | 4 | 3 |
| A section, a volume or the site's name, shown as one | 3 | 0 |
| A known label of publication | 1 | 1 |
| Nothing | 1 | 0 |
| Something else | 7 | 0 |
| A label like the spec's | 0 | 0 |

Of the seven others, five have "Published" on the day's own line, which settles it. The other two are held back:
`01MAT07847390EQ94WK181K7PN`, a section that nothing on the page shows as one, and `01M7V45NY819PNJTJ60Y8KAAQN`, the day once more run
together with the site's name. Both keep their verified date, because their typed data states it. So the two can be told apart
without losing a right date of the stored pages.

**4. Book reviews.** The headings and links are read by `AuthorPlaces`, which already finds the article's column and knows a menu by its
tag or its role. The typed Review is unchanged.

## Every value that changed

Compared by `CitationService` with no model, on 253 stored dev sources and the 43 cards. No publication, title, date or quals changed.

| Id | Kind of change | Checked by hand |
|---|---|---|
| `pf-024` (`01M8ATKK1SN2QFC9R7YW970R26`) | One wrong author, verified, gives way to the two of the page's byline, not verified | Right: the byline prints those two |
| `pf-027` (`01M8ATKYFZC1DQ6EMJPGCH8ZYK`) | One author, verified, becomes two, verified | Right: the tag names both |
| `01M8ATMZXPVK3P098W96ZMDFXK` | The same author, now verified | Right (part 4) |
| `01MADZ4P5ND2J2QHRPDNR31YNQ` | The same author, now verified | Right (part 4) |
| `01MA6JFGPM3HMDSCQ6Z0K8QXQS` | Two people written as one name become two names, still verified | Right. It is a dev source and no card. Its request would change too, and it has no recorded answer |

**The two cards after the recording,** each checked against its page:

| Id | Authors before | Authors now | Author score |
|---|---|---|---|
| `pf-024` | Two, from the model's answer, not verified | Two, from the byline, not verified | 0.667, as before: its gold names one and the page prints two |
| `pf-027` | Two, from the model's answer, not verified | Two, from the page's tag, verified | 1, as before |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-verified-author-is-the-pages-own` | Done | Its test command is under Checks |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `test_authors_a_page_prints.py`: "By with no space" in four shapes, nine words that only begin so, a different name in the metadata, and two unclear lines |
| ac2 | PASS | The same file: 13 pairs of lists, each in both orders, four pairs where neither holds the other, two marks beside the title, and a crowd |
| ac3 | PASS | `test_dates_a_page_prints.py`: 16 labels, each in three places, and six on the day's own line. 28 lines that are no label still verify |
| ac4 | PASS | A review link in a nav, a footer, an aside, a related box and a menu by its role holds back nobody. The case with the link in the column stays marked |
| ac5 | PASS | The table above. A free replay of the 43 cards before the recording: 41 had their recorded answer, and `pf-024` and `pf-027` lacked one |
| ac6 | PASS | The recording ended in `SUCCESS: 2 call(s), $0.0068`. Replayed by this session with no model, all 43 cards have an answer and the golden report is the recorded one, card for card. Integrity is 0 on both sets |
| Node: verified authors and dates checks pass | PASS | 3,049 passed and 2 expected failures, 28 s |

**Shown failing first.** On the source before this task, 60 of the 328 cases of the two files fail, each at its own assertion. The other new
cases are values that have to stay.

## Files changed

* `packages/debate_core/src/debate_core/retrieval`: new `joined_by.py` and `day_label.py`; changed `own_column.py`, `author_place.py`,
  `author_line.py`, `author_notes.py`, `person_names.py`, `printed_date.py` and `citation_harvest.py`.
* `packages/debate_core/src/debate_core/application`: `credited_authors.py` and `printed_dates.py`; the docstring of `citation_service.py`.
* `packages/debate_core/tests/application`: the tables of `test_authors_a_page_prints.py` and `test_dates_a_page_prints.py`.
* `tests/evals/cites`: `record_changed_cites.py` and its test.
* `tests/evals/baselines/cites/cite.choose-1.1.0-whom-a-page-names__all.json`: the golden cards' new score report.
* `docs/data/cite-accuracy.md`, this task's spec and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 119 cases: 61 on authors, 56 on dates, 2 on the recording command | 0 | About 2 |

More than 25, because each is one more line of a table: a label, a word or an order of two lists that the spec names, or a break that no
other case caught.

## Checks

* **The affected set:** 9,809 passed, 404 s; the slow tests, 84 passed, 84 s. None failed. It ran once, on `2c87b60`. Two mistakes in `day_label.py` were found and
  fixed after it: "First published" on its own line held the day back, and a day printed twice in a row under a label verified. After the fix
  I ran the 24 test files that reach the cite's rules and `tests/evals/cites`: 1,494 passed. The comparison of the stored pages came out the same.
* **Left to the pull request's CI:** 14 test files with 193 tests, `tests/smoke` and the CLI's `bucket_mode`. I changed no file in either. dev has
  moved by two tasks since this branch started, and nothing was run on the two together. They merge without a conflict.
* **The plan node's command:** `pytest packages/debate_core/tests packages/debate_cli/tests -k "cite or citation or author or date"`: 3,049 passed and 2 expected
  failures, 28 s.
* **ruff, pyright over the whole project, lint-imports (24 contracts), `validate_specs.py`, `check_links.py`, `check_command_blocks.py` and
  `check_thin_handlers.py`:** clean.
* **Broken on purpose:** 21 single changes to the new rules. Each is caught: 17 at once, three after a case was added for each, and the
  bound on a crowd of authors by the 5-second test of `test_author_sources.py`.
* **The recording block** was run as printed with stand-ins for `aws` and `uv`: a good run, a stop, a crash, a failed sign-in and a `DEBATE_`
  variable each end in the one line they should. The recording command itself, given only `pf-024`, stopped with no call because `pf-027`
  was not named.

## Deviations from the spec

* **A label on the day's own line leaves the day unread, not shown and marked.** `v1-e09-t72` already does this for "Updated May 4, 2026",
  and its tests hold it for any sentence with a day in it. Nothing verifies either way.
* **`record_changed_cites.py` holds a card to its last score, not to 1.** `pf-024`'s author scored 0.667 with the model's answer in the last committed
  report, since its gold names one author and the page prints two. `pf-027` scored 1. The old check would have ended a good recording in STOP.

## Decisions and assumptions

* **A page whose own line names fewer people than its metadata keeps all of them, unverified.** That is `v1-e09-t59`'s ruling. It is stricter than
  condition C, so it stays.
* **A held day that differs from a verified date still takes the mark off that date,** as any printed day that disagrees does today. No stored
  page has this.
* **"Reprinted from ..." holds back even a day with "Published" on its own line,** because that is the first print's day.

**What can still go wrong**

* A label of two capitalized words that is on no list, and whose words the page writes nowhere else, reads as a person's name ("Permit Lapses"). The
  day under it would verify.
* A section that nothing on the page shows as one holds a right day back. The cite then shows it marked.
* A firm whose name is shaped like a person's, and is on no list, can still be verified as an author. The module says so.
* A line in capitals that begins with BY and then reads as a name ("BYPASS ROAD") may take the mark off a right author.

## Operator follow-ups

None left. The recording ran on 2026-12-28 with this block:

```zsh
if ! cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t87-a-wrong-or-missing-author-is-never-verified-beside-a-byline; then
  echo "STOP: the worktree is not there; no call was made"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this window; open a new one"
elif ! aws sso login --sso-session debate; then
  echo "STOP: the AWS sign-in failed; no call was made"
else
  uv run --frozen python -m tests.evals.cites.record_changed_cites pf-024 pf-027 --max-cost 0.10 || [ $? -eq 3 ] || echo "STOP: the command broke off; send back everything it printed"
fi
```

It ended in `SUCCESS: 2 call(s), $0.0068, 2 changed case(s): pf-024, pf-027`.

## Follow-up work

* **`pf-024`'s gold names one author, and its page prints two.** The cite now gives both, so its author can't score above 0.667. Whether the gold takes
  the second is the coach's to say.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete.

**What I checked.**

- **The rules.** I read all four against the rulings, and tried them on made-up pages of my own. A joined "By" is read, and a different name in the metadata loses its mark. Of two lists, the longer wins only when it holds everyone the other names, in either order. A label that is on no list holds the day back.
- **Tests.** 7,758 related tests pass on the branch joined with today's dev. One fails, a network test that my machine can't run, on dev too. I planted seven faults and the tests caught each. The pull request's CI covers the rest and must be green before the merge.
- **The recording.** Two calls for $0.0068, on the two cards the spec allows. I have no record that the block came to the PM before it was run. It was within the spec, so nothing has to be redone.

**What is left, for a follow-up.** None of it holds the merge, because each is as it was before this task or better.

1. **A name with the next words run on to it.** When the page has no space between the last name and what follows it ("ByMara QuellMay 3, 2026", or "QuellStaff Writer"), the line is not read, and a different name in the metadata stays verified. It is the same fault as part 1, at the other end of the name. It needs a page whose metadata also names the wrong person.
2. **A label of two capitalized words that no list holds** ("Town Hall", "Oral Argument") still reads as a name, so its day verifies. The report says so. It needs a page that states its date nowhere else, and the author on it then loses the mark.

**The second author in `pf-024`'s gold** is the coach's to answer. I recommend adding it, because a cite credits everyone the byline prints.
