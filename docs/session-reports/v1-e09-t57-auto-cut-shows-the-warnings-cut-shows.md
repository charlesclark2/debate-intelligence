# Session report: v1-e09-t57-auto-cut-shows-the-warnings-cut-shows

| | |
|---|---|
| Task | `v1-e09-t57-auto-cut-shows-the-warnings-cut-shows` — search, daily and find show, for each card they cut, the warnings that cut shows |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t57-auto-cut-shows-the-warnings-cut-shows.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t57-auto-cut-shows-the-warnings-cut-shows.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t57-auto-cut-shows-the-warnings-cut-shows` |
| Session status | COMPLETE |

## Summary

`search --auto-cut`, `daily --auto-cut` and `find` now show, for each card they cut, the warnings `cut` shows. The table says
`see below` for such a card, and under the table the card is named by its rank and title with each warning in `cut`'s words. The JSON and
the saved report carry the same keys as `cut --json`. A card with no warning adds nothing.

`cut` now also says when a card is over 750 words, whatever made it long.

No warning changes a status, an exit code, the ranking, the .docx or the manifest. The students' pages and the cut worker show what
they did: `debate_core` gained one yes-or-no fact that only the long-card warning reads, and it is never stored.

**For the PM to look at first:** [the change after the first review](#the-pms-second-rulings-2026-12-26). It needed a few lines in
`debate_core`, which the first version did not touch.

## The PM's rulings of 2026-12-26

| Ruling | Done |
|---|---|
| 1. Every word underlined is shown too (**a PM addition**: `v1-e09-t58` merged after this spec was written) | In the table, below it, in the JSON and in the saved report, like the other three. |
| 2. One function for all four commands | `card_notes.py` holds the words and the JSON keys. They were moved out of `cut_presenter.py`, not copied. |
| 3. Over 750 words warns, exactly 750 does not | Yes. [How the words are counted](#how-the-words-are-counted). With joined passages it is one warning with both numbers. |
| 4. Other notes `cut` shows | There is one, `Authors`. Not added: [Follow-up work](#follow-up-work). |

## The PM's second rulings, 2026-12-26

| Ruling | Done |
|---|---|
| 1. The long-card warning's new last sentence stands | No change. |
| 2. Passages that touch: the word count alone | Done. With any word between the passages both numbers stay. `characters_joined` in the JSON, and a warning that joining alone warrants, are as they were. |
| 3. The `Authors` note stays out | No change. |
| 4. `Not checked` under every PDF card stays | No change. |

**Why `debate_core` changed.** The command is given only how many characters lay between the passages, and the number cannot say whether
one of them is a word: a skipped "a" between two spaces is 3 characters, and so are a full stop and a paragraph break. The step that joins
the passages has the text, so it now also says whether any word lies between them (`passages_touch`, carried as `joined_passages_touch`). A
break, a space or a punctuation mark is not a word. The field is left out of everything that is saved. The one new case, in `cut`'s
long-card test, runs the whole command with two passages that touch. It failed first: the row said "2 characters lie between the passages".

## The PM's change from the code check of `c2b294d`, 2026-12-26

A title or an author's name can hold control characters from a web page. The `Check card` title and the names in the `Credentials` line now
have every character that cannot be printed turned into a space, and the spaces made one, by the function the `Left out` line already used
for a page's words (`on_one_line` in `card_notes.py`). `cut`'s own `Credentials` row gets this too. The JSON keeps the names as they are.
The test, a name and a title with a line break and a colour code, failed first on the title. With the title fixed and the names left raw, it
fails on the name.

## Sample output

Made up: the articles, the author and the numbers are invented. Card 1 has every warning and card 2 has none.

```text
SHORT: 0 of 2 cards VERIFIED for Port DA — Link
┏━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━┳━━━━━━━━━━━┓
┃ Rank ┃ URL                             ┃ Access     ┃ Card       ┃ Reasons             ┃ Cost    ┃ Check     ┃
┡━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━╇━━━━━━━━━━━┩
│ 1    │ https://news.example.org/harbor │ ACCESSIBLE │ UNVERIFIED │ EVIDENCE_UNVERIFIED │ $0.0000 │ see below │
│ 2    │ https://news.example.org/port   │ ACCESSIBLE │ UNVERIFIED │ EVIDENCE_UNVERIFIED │ $0.0000 │           │
└──────┴─────────────────────────────────┴────────────┴────────────┴─────────────────────┴─────────┴───────────┘
                                        Stopped: every result was tried.
Check card 1, “Harbor towns pay for the port”:
  Long cut: This card is 1071 words long. A card usually runs to 750 words at most, so a shorter cut may do. 3200 characters lie between the passages the model chose, and the card quotes them: a card may leave nothing out between its first and last words. For a shorter card, run cut on this article with a narrower --need, or shorten this one from its start or its end.
  Underlining: Every word of this card is underlined, so nothing on it says what to read. Choose what you will read, and take the underline off the rest, before you use the card in a round.
  Credentials: none were found for Dana Whitfield: no page read for this cite states one. Look them up before you read the card.
  Left out: This card leaves out part of the article between its first and last words. The page has 1 piece of text there that the card lacks, 212 characters (a table: 212). The first starts “Harbor towns paid 4.2 million in 2025, and…”. Do not read this card in a round until you have checked it against the article.
Providers: COMPLETE
2 UNVERIFIED card(s) are in the bundle's own section, "UNVERIFIED — not finished cards", and count toward nothing.
Report: port.report.json
Model cost: $0.0000
```

When no card has a warning, the `Check` column is not there either, and the output is what it was before.

In the JSON and the saved report, card 1's entry ends with these keys after `cost_usd`. Card 2's entry ends at `cost_usd`, as before.

```json
"card_words": 1071,
"characters_joined": 3200,
"every_word_underlined": true,
"authors_without_credentials": ["Dana Whitfield"],
"passage_check": {"missing": [{"kind": "TABLE", "pieces": 1, "characters": 212}], "uncheckable": null}
```

## How the words are counted

The count is of the card's whole body, underlined or not, without its tag and cite. A word is what stands between spaces, line ends or em
dashes ("—" or "--") and holds at least one letter or digit. So "policy—which" is two words, "well-known" is one, "$5.3" is one, and a
dash or an ellipsis standing alone is none. Another program's count of the same card can differ by a few words where the text has dashes.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `auto-cut-shows-the-warnings-cut-shows` | Done | First the move on its own (`4d96058`), then the warnings (`7d24a6c`). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each command shows each warning under the card's rank and title; none adds nothing | PASS | One run of each command with every warning on its cards: `test_auto_cut_shows_every_warning_cut_shows_and_changes_nothing_else`, `test_daily_auto_cut_shows_every_warning_cut_shows_and_saves_it_in_the_report`, `test_find_shows_every_warning_cut_shows_and_saves_it_as_auto_cut_does`. An UNVERIFIED card and a card with none: `test_batch_report_says_which_unverified_card_to_check_and_nothing_of_a_card_with_no_warning`. All four failed first. |
| ac2: the JSON and the saved report carry `cut --json`'s fields, with no article text | PASS | The same tests compare the entries with keys written by hand, and look for the missing words in the saved report: they are not there. `test_auto_cut_json_output_carries_the_search_and_the_report` already holds the JSON equal to the saved report. |
| ac3: exit codes, statuses, the .docx and the manifest are the same; the README says so | PASS | The search test runs the same search with and without warnings and compares all four; ids and times are left out of the manifest's comparison because each run makes new ones. README and both guides updated. |
| ac4: `cut` warns once over 750 words, and says nothing at 750 unless joining alone warrants it | PASS | `test_batch_report_and_cut_warn_once_of_a_card_over_750_words_or_a_long_join` (750 and 751 words, joined and not), `test_batch_report_and_cut_count_a_card_s_words_as_they_are_read`, and `test_a_cut_says_it_is_long_by_what_joining_its_passages_kept_or_by_its_words` through the command. The new cases failed first. |
| Node: `uv run pytest packages/debate_cli/tests -k "auto_cut or batch_report or daily"` | PASS | 125 passed in 18 s, run under `hard_stop.py 115` with `-q -n auto` |

**Red run.** On the code as moved and nothing else, 8 cases failed because the warning, the column or the key was missing. The cases that
pin what `cut` already did, and the older report's test, passed then and pass now, as they should.

**A report from an older build still reads.** `auto_cut_report_before_the_card_warnings.json` is a report the build at `21792cd` wrote.
This build's report of the same run is identical to it apart from ids and paths, because its card has no warning. No command in this repo
opens a saved report, so the test shows that the format is unchanged, not that a reader copes.

**`cut`'s own output.** I ran the old and new code over 180 mixes of notes at 750 words. The JSON was byte for byte the same, and so was
every table row but the `Long cut` row's words. That was a one-off script, not a test.

**Mutants.** Nine, all caught: 750 itself warning, the joined number dropped, dashes counted as words, an em dash joining two words, the
`Authors` note shown or saved as a warning, UNVERIFIED cards left out, no keys in the report, and the column always there.

## Checks run

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 129 of 947 test files: 4,088 passed in 230 s; the slow tests of the same files, 12 passed in 22 s. No other worktree's tests were running |
| `ruff check .` and `ruff format --check .` | clean |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 24 contracts kept, 0 broken |
| `scripts/check_thin_handlers.py` | OK, 91 handlers |
| `scripts/validate_specs.py` | OK |
| `scripts/check_links.py`, `scripts/check_command_blocks.py`, `scripts/docs_index.py --check-descriptions` | OK |

**After the second rulings,** the changed files' tests, as the PM asked, and those of the code that uses them:

| Check | Result |
|---|---|
| `test_batch_report*.py` and the `search`, `daily`, `find` and `cut` command tests | 361 passed |
| The 22 `debate_core` test files that use the card selector, the cut's result or the joining | 874 passed |
| The students' cut page and job routes, the cut worker, the card-span harness and the cut runbook | 513 passed |
| `ruff check packages`, `pyright` (whole project), `lint-imports` | clean, 0 errors, 24 contracts kept |

The affected set was not run again, by the PM's ruling. The run above came before the `debate_core` change, which takes
the selection from 129 test files to 489, because the root `conftest.py` reaches `selection_contract.py`. What is not listed here is left to
CI, which runs all 489.

**After the control-character change:** the `test_batch_report*.py` files and the `search`, `daily`, `find` and `cut` command tests, 362
passed; `ruff` clean; `pyright` on the whole project, 0 errors.

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, 11 files and 158 tests. No file in either
changed. `v1-e09-t39` merged into `dev` after this branch was cut; the branch is not synced with it.

## Files changed

* **`packages/debate_cli/src`**: `card_notes.py` is new and holds what is said beside a card; `cut_presenter.py` uses it;
  `batch_report_presenter.py` adds the column, the lines and the keys for all three commands.
* **`packages/debate_core/src`**: whether joined passages touch, found in `evidence/paragraph_edges.py` and carried through
  `selection_contract.py`, `card_selection.py`, `card_service.py` and `card_types.py`.
* **`packages/debate_cli/tests`**: the tests above, their helper `cards_with_warnings.py`, and the older build's report as a fixture.
* **Docs**: the package README, `docs/guides/daily-digests.md` (a section, "Cards to check before a round") and
  `docs/guides/find-the-card.md`, which links to it.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 8 (14 cases with the two below) | 0. `cut`'s joined-passages test was rewritten to cover the words too, 2 cases to 4 | about 3, in one process |

## Deviations from the spec

* **Every word underlined** is a fourth warning, by the PM's ruling 1.
* **Two files in `debate_core.evidence` changed** (`paragraph_edges.py`, `selection_contract.py`), a package the spec does not list. The PM's
  second ruling 2 cannot be met exactly without them.

## Decisions and assumptions

* **The long-card row's last sentence changed for a joined card too.** It said "cut again with a narrower --need". `find` and `daily` have
  no such option, and `search`'s `--need` means something else, so it now says "run cut on this article with a narrower --need". That is
  right in all four commands.
* **Both numbers are given whenever a card is over 750 words and its passages were joined with any word between them,** not only past
  3,000 characters. That is ruling 3, with the PM's second ruling 2.
* **The warnings come right under the table,** before the provider lines, so that `see below` points at them.
* **The first few words of a missing text are shown on the screen,** as `cut` does. They are never in the JSON, the report or the .docx.

## Operator follow-ups

None.

## Follow-up work

* **`cut` has one more note these commands lack: `Authors`** (`v1-e09-t59`, `credentials_limit` in the JSON). It says how many authors a
  cite has when credentials were looked for only for the first three. `cut` treats it as information, not a warning. Adding it would mean
  no longer leaving it out in `card_notes.py`.
* **Every card cut from a PDF says `Not checked`,** because a PDF cannot be compared with its page. That is `cut`'s rule. A search that
  finds mostly PDFs will now say it under the table for each one.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, complete. Read at `c2b294d`, then again at `cfd3e25` after two small changes the PM asked for.

* **One function gives the words and the keys to all four commands.** `cut`'s own output changes in the long-card row, in `card_words`, and in how a name with control characters is shown.
* **A warning changes nothing else.** Status, exit code, ranking, the .docx and the manifest are the same with and without warnings. No article text reaches the JSON or the saved report.
* **The word count is right at its edge:** 750 words says nothing and 751 warns. Brackets, line breaks and colour codes in a title or a name can't break the table or the lines below it.
* **The two passages that touch:** `debate_core` now says whether a word lies between joined passages. The guard has already refused passages that overlap, so the check of neighbours is enough. The field is never saved, it is in no model request, and only the long-card warning reads it. So the students' pages and the cut worker show what they did. The two `debate_core.evidence` files outside the spec's list are accepted.
* **Batch 2026-12-26k's addition to this spec,** the warning that every word is underlined, is built and tested.
* **Tests:** the reviewer planted seven breaks at `c2b294d`, all caught. The whole affected set ran at `cfd3e25` merged with dev: 14,310 passed, and 42 of the slow tests. What failed is in files this branch does not change, and fails the same way on dev in the reviewer's container (install, deploy and browser tests). The pull request's CI must be green on them, and on `tests/smoke` and `bucket_mode`.

**The PM's rulings stand:** the new last sentence of the long-card warning, and the `Authors` note left out of these commands.
