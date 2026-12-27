# Session report: v1-e09-t39-more-golden-cards-are-repaired-and-added

| | |
|---|---|
| Task | `v1-e09-t39-more-golden-cards-are-repaired-and-added` — Four more weak golden cards are repaired, and the coach's own cuts are added |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t39-more-golden-cards-are-repaired-and-added.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t39-more-golden-cards-are-repaired-and-added.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t39-more-golden-cards-are-repaired-and-added` |
| Session status | COMPLETE |

## Summary

**Version 3 of the golden set is listed: 41 cases, 27 on dev and 14 on held-out.** Eight cards are repaired and ten are
added, each on the coach's word. Dev has four uniqueness cards, up from one, and held-out has four, up from two. The
split was committed before any score on the new cards. This session called no model.

**An eleventh card, `ld-025`, was imported and then taken out,** because its label left out article text between its two parts. The PM found it in review, and I had missed it.
[What happened, and what follows from it](#ld-025-is-taken-out).

**Version 3's baselines are recorded and committed:** dev's state on the dev split and prod's on both, three samples each, for $3.51. Every replay reproduces,
no card was refused, and no text was unsupported. [The results](#version-3s-results), [the floors](#the-floors-for-version-3) and
[the gate check](#the-gate-check) are below. No promoted report, floor, pin or prompt changed.

**A promotion that carries version 3 and changes no card prompt or pin passes the gate, once `main` holds dev's pins.** It fails against `main` as it is today, which
is why this branch waits.

**One finding for the PM: chance alone can fail the gate.** Prod's third sample fails against its first, with the same prompts and model.

**This branch merges only when the PM says,** after `v1-e09-t58`'s six answers on version 2 are recorded and the next promotion to `main` has merged.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `more-golden-cards-are-repaired-and-added` | Done | Version 3 is listed, its saved answers are scored again, and its baselines are recorded |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach's rulings and the list of cards, before any fixture changes | PASS | The four repairs and the cards to add were recorded in a commit of their own ("Record the coach's rulings of 2026-12-26 on the golden cards, by case id"), before any fixture changed. `ld-013`'s tag, the 14 questioned cards and the second round were each recorded before their own change. Every added card has the coach's own yes that the coach cut or re-cut it |
| ac2: the repairs and cards are in the next version, and the tests pass | PASS | `import_golden_card.py check --snapshots` → snapshots verified 41 of 41, evidence reproduced 41 of 41, clean. `label_golden_card.py --render-expected --check` → 41 compared, differ 0. The split and type of each new card are in `split.json` and `card_types.json`; all ten grade selection and underlining. Tests: the last row and the affected set |
| ac3: the rescored figures and the recordings needed are in `docs/data` | PASS | [`docs/data/golden-set-versions.md`](../data/golden-set-versions.md#version-3), with the recordings now made and [what is still needed](../data/golden-set-versions.md#what-version-3-still-needs) |
| ac4: the key for pasted website lines refuses, by tests shown failing first, and the coach approved the lines | PASS | `test_a_website_line_is_not_removed` holds both refusals, and failed first against a version that refused nothing. `test_the_named_website_lines_come_out_and_the_marks_on_what_stays_do_not_move` compares the underlining and highlighting. The coach's yes to each card's exact lines was recorded in the commit "Record the coach's second-round answers", before the one that imported them |
| Node: `uv run pytest tests/golden tests/evals/card_spans -k "golden or split"` | PASS | `657 passed in 17.97s` |

## Files changed

| Files | Why |
|---|---|
| `tests/evals/card_spans/golden_sets/version-2/` | Version 2, frozen before any card changed. Its digest and split digest are the listed ones |
| `tests/evals/card_spans/corpus.py`, `golden_set.py` | A frozen case can say that its selection is a tool's cut |
| `scripts/import_golden_card.py` | `repair` takes `extend` and `website_lines` |
| Eight cases in `tests/fixtures/golden_cards/`, ten new ones, and `INDEX.md` | The approved repairs and cards |
| `split.json`, `card_types.json`, `golden_sets/versions.json` in `tests/evals/card_spans/` | Version 3 |
| `tests/evals/card_spans/label_effect.py` | Takes the two versions to compare; it read version 1's reports alone |
| `second_look.py`, `worked_examples_rule.py` in `tests/evals/card_spans/` | `ld-016`'s old ruled end is retired |
| Six reports in `tests/evals/baselines/card_spans/` | Version 3's baselines: dev's state, samples 4 to 6, and prod's, samples 1 to 3 |
| `docs/data/golden-set-versions.md` | Version 3's changes, the labels' effect, the baselines, the floors, the costs and the labels with more than one part |
| `docs/data/card-span-committed-reports.md`, `tests/evals/card_spans/test_card_span_runner.py` | The six reports are listed, and each reproduces |
| `tests/fixtures/golden_cards/README.md` | Version 3 is current, what changed, and the two new repair keys |
| `tests/golden/test_repair_golden_card.py`, `tests/evals/card_spans/test_golden_versions.py` | Their tests |
| `tests/evals/card_spans/test_second_look_rule.py`, `tests/golden/test_docx_goldens.py` | Two tests that read a card the repairs changed |
| `test_split.py`, `test_golden_versions_in_reports.py`, `test_select_cuts_recording.py`, `tests/scripts/test_compare_evals_golden_versions.py` | Follow version 3 |

The approved text is in `~/Documents/debate/golden-cards-version-3/`, outside the repository.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 20 cases: 6 for `extend`, 10 for `website_lines`, 3 for the frozen version 2, 1 for what version 3 changed | 0 | about 1 |

**Red run, before the code:** 7 failed, 53 passed. Six failed because `extend` was not a known key, and one
because the frozen `ld-019` did not say that it is a tool's cut. After the code: 60 passed.

**Two existing tests failed on the repaired cards and were mended, with their assertions unchanged.** The one
on `v1-e09-t46`'s rule now reads the frozen version 2, which the rule was fixed on. The one that shifts an
underline by a character used `ld-003`, whose first underline now starts at the card's first word; it uses
`ld-006`.

**Nine planted breaks, nine caught,** each at an assertion: an omission mark written, no check that the
words are next to the card, words before the card allowed, the word count not checked, stale labels
accepted, `append` and `extend` together, the added words underlined, the tool cut dropped from the frozen
file, and one frozen byte changed.

**`website_lines`:** against a version that took the lines out and refused nothing, 9 failed and 41 passed, each of
the nine because the repair went through. After the refusals: 50 passed. Eight planted breaks, eight caught.

**Version 3:** the three tests that waited for it pass. Four planted breaks, four caught: a new held-out card moved to dev, an old
card moved, an old card given another type, and the label-effect tool reading reports of every version. Three tests that pinned
version 2 as current now name version 3, one of them the promotion check's: prod's baseline and floors are still version 2's.

**The six reports** needed no new test. They are six more rows of the table that three existing tests read, and the test that lists every committed report failed until
they were in it.

**Taking `ld-025` out** added no test. The tests that hold the split, the count of cases and what version 3 changed now say 14 held-out cases, 41 and ten.

**The closing checks, 2026-12-26, after `ld-025` was taken out, on dev as it was at `3a7260a`:**

| Check | Result |
|---|---|
| The affected set, `affected_tests.py --run --slow` | 193 test files, 6,907 passed and 2 expected failures in 244 s; 13 slow tests passed |
| Left to the pull request's CI | 6 files, 29 tests: `tests/smoke` and the CLI's `bucket_mode` |
| `tests/golden` and `tests/evals/card_spans`, whole | 1,362 passed: 459, 323 and 580 |
| `import_golden_card.py check --snapshots` | verified 41 of 41, reproduced 41 of 41, clean |
| `label_golden_card.py --render-expected --check` | 41 compared, differ 0 |
| Every report that should replay, from its saved answers | 41 of 41 reproduce |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports` | clean; 0 errors; 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py` | OK |

## Deviations from the spec

1. **`ld-016` ends at 876 words, not about 808.** The spec's end, before the paragraphs on other minerals,
   is at 876 words. The 808-word end is one paragraph earlier. The coach was shown both and chose 876. The
   pass rules of `v1-e09-t19` and `v1-e09-t56` hold the 808-word end; the spec already retires them.
2. **`import_golden_card.py repair` cannot make `ld-017`'s longer end.** Its `append` puts an omission mark
   before the added text, and this card runs on unbroken. **Ruled 2026-12-26:** add the key. The PM added
   `scripts` and `tests/scripts` to this task's packages for it. The spec on dev does not say so yet, and
   I left it for the PM's batch. The key's tests are in `tests/golden`, beside the rest of `repair`'s.
3. **Fourteen cards already in the set come from files named like another program's disclosures:** `ld-003`,
   `ld-016`, `ld-017`, `pf-001`, `pf-008`, `pf-010`, `pf-011`, `pf-014`, `pf-021`, `pf-024`, `pf-026`,
   `pf-027`, `pf-033` and `pf-035`. Each `case.json` records a cut or re-cut by the coach, and the README
   refuses another program's cards. The coach was told this and asked to object to any that was not the
   coach's cut. **Answered 2026-12-26:** the coach re-cut all 14, and added that they could be checked again.
   All 14 stay. No check beyond the coach's word was made.
4. **The frozen format gained one optional key, `selection_origin`.** Version 1's format has nowhere to say
   that a selection is a tool's cut. Without it, a replay of a version 2 report would lose the line that
   gives held-out selection F1 without `ld-019`. Version 1's files have not changed.
5. **`ld-016`'s old ruled end is retired in two tables.** The spec retires whatever still reads it. `NEW_ENDS` and `RULED_ENDS` counted new
   cuts reports against paragraph 16, which is not where version 3's label ends. Both are empty now. The version 2
   reports hold their own counts, so their rules read as before.
6. **One test under `tests/scripts` changed that is not about a repair key.** It said that the committed baseline is the current version's.
   It now says that the baseline and floors are version 2's while version 3 is current.
7. **`v1-e09-t46`'s three arms were not scored again.** The spec allows it at no cost, but that task is closed and the spec says that the figures could not
   be a pass.
8. **`extend` adds words only after a card.** The amended spec also allows words directly before it. No repair needs that, so the key refuses it, and a test says so.

## Decisions and assumptions

### The coach's rulings, 2026-12-26

| Case | Ruling |
|---|---|
| `ld-003` | Repair approved: 112 words, new tag, 4 underlined stretches |
| `ld-013` | Repair approved: 234 words, 5 underlined stretches, new tag. The coach would have kept the old tag if helium-3 were a rare earth element; it is an isotope of helium, and the coach then approved the new one |
| `pf-010` | Repair approved: 493 words, 3 underlined stretches, same tag |
| `pf-022` | Repair approved: 168 words, new tag, 4 underlined stretches. It stays an answers card |
| `ld-017` | The longer end, 2,437 words. Nothing in the added section is underlined |
| `ld-016` | Ends at 876 words |
| `pf-026` | The shorter end, 101 words where the label has 117 |
| `policy-015` | No change |
| `pf-001` | The shorter end. It is held-out, so the text is only in the approved file |
| `ld-009`, `policy-003`, `policy-006`, `policy-011` | Not asked: they do not run on into more examples |

### The PM's rulings, 2026-12-26

1. Build in the order proposed, with the split as proposed.
2. Caps of $1.60 a sample for dev's state and $2.00 for prod's. Each must also cover the dearest single call
   on top of the expected spend, and may go up to $2.50 and $3.00 for that. The PM sees the guard's own
   pricing before the coach gets a command.
3. No more samples of prod's 27 unchanged cards. `docs/data` will say that they have one sample and the 16
   have three, so that nobody averages them together.
4. `ld-016` ends at 876 words. The PM amends the spec.
5. The key for an unbroken extension, with a test shown failing first.
6. Version 3 waits for the coach's answer on each of the 14 cards, and leaves out any the coach did not cut
   or re-cut. If dev then has fewer than four uniqueness cards, the PM is told first, and no card moves
   between splits.

**On the short count and the website lines, later the same day:**

7. One short round and no more: five or six uniqueness candidates, and two or three kritik cards or answers to
   kritiks. Every card the coach confirms and whose page saves comes in, by the split rule. If no uniqueness card
   does, version 3 goes on with three on dev. Only the coach labels a card kritik.
8. A key that takes exact website lines out of a card, on written terms, used on `ld-1dc56bb5bd` and
   `ld-4b1b2f9cb5` only after the coach approves the lines.
9. One fetch of each page, with one retry for a server error. The split is committed before any score exists.
   Then version 3 is listed and the guard prices the recordings on dev's current code. Nothing is recorded.

The PM's rulings on `b138d68`, 2026-12-26:

10. Version 3's 42 cases, the split and `website_lines`' extra refusal are accepted.
11. Dev's state is recorded on the dev split alone, and prod's on both. The caps stand. Nothing scores dev's state on version 3's held-out
    cards before `v1-e09-t63`, not from saved answers either.
12. The six recordings are committed in this task. It names no promoted report and changes no floor. It proposes version 3's floors, and says whether a
    promotion that carries version 3 and changes no prompt or pin passes the gate.
13. This branch merges only after `v1-e09-t58`'s six answers on version 2 are recorded.
14. The importer's rule for marks goes to another task. Every cite in the golden cards is checked first, and a mark found in a public card
    stops the session.

The PM's rulings on the stop, 2026-12-26:

15. The 12 cites come out in a pull request of their own to dev, with the importer's rule widened there. This branch takes the fix in when it syncs, and
    checks then that version 3 lists the same digests.
16. The coach runs both recording blocks now.
17. The scores named below are deleted, and the commits that held three of them are rewritten.
18. This branch merges only after `v1-e09-t58`'s six answers are recorded and the next promotion from dev to main has merged. `main` pins card.markup
    1.1.0 and dev pins 2.0.0, and the gate cannot compare that change once version 3 is on dev.

The PM's rulings on `10792b5`, 2026-12-26:

19. The floors are approved as proposed: Policy 0.68 / 0.52, LD 0.66 / 0.56, PF 0.50 / 0.48 (selection F1 / underline recall). `v1-e09-t67` writes them.
20. The gate's 2-point rule stays, and sample 1 stays the baseline. A miss still blocks a pin, and `v1-e09-t63` cannot excuse one afterwards. Its proposal prices measuring the
    noise first, by recording prod's state again on the ten held-out cards with one answer. The PM rules on that before any newer model's held-out card is recorded.
21. Deviation 8 is accepted: the extension key adds words only after a card.
22. `v1-e09-t67`'s spec is corrected by the PM: its floors need no `coach-approved` label, unless a new file under `prompts/card` travels in the same promotion.

The PM's ruling on `b3e2407`, 2026-12-26:

23. `ld-025` leaves version 3 before it is ever merged. The coach chose this on 2026-12-26. Nothing replaces it, no other case moves between splits, and its number is not used
    again. The six reports are made again from the saved answers. LD's floors become 0.70 / 0.53 if my figures agree with the PM's, and they do. This replaces LD's floors in
    ruling 19 and the count in ruling 10. The labels with more than one part are listed and not changed.

**This session saw three `pf-001` rows: dev's state, scored on version 3's label.** I made them for the labels' effect, before ruling 11. `v1-e09-t63` is
run by a different session. What was done about them, and about the other scores of dev's state on version 3's held-out cards:

* **The rows are gone from the branch.** `ls-remote`, GitHub's pull requests and GitHub's own lookup of the three commits all showed that the branch had never been
  pushed. Then I took the rows, and nothing else, out of each commit that held them. The tree at the tip is the same before and after (`b005957321f5`), and none of
  the branch's 17 commits holds a row. `7621761` is now `5d1d53a`, `b138d68` is `d77645b` and `5c32847` is `070aa50`. The sync onto dev has since given every commit here a new id.
* **My price rehearsals had scored all 15 held-out cards,** in four scratch folders. They are deleted, and nobody opened them. The scratch file with `pf-001`'s rows
  is deleted too.
* **From now on a price rehearsal never scores a held-out card.** Dev's price was taken again on the dev split alone.

### The sync, and the cutters' marks

* **`v1-e09-t66` took the marks out on dev,** from 13 cards: the 12 below, and `ld-003`, whose cite ended in one my check did not find.
* **The sync had the six conflicts the PM named and no other:** `expected.docx` and `team-card.docx` of `ld-003`, `pf-010` and `pf-026`. For those three cards all three
  files are this branch's own. The PM's script then took the mark out of each, `ok True` three times, and the three documents were rendered again.
* **No cite holds a mark now.** The importer's rule, as dev widened it, finds none in the 48 cites of both sets, the 11 new cards among them. Two of the new cards end
  in `Redacted`.
* **Version 3's two digests have not changed,** computed again from the files after the sync.
* **A second, smaller sync** took in the PM's batch 2026-12-26j. It changes specs only, this task's among them.

### The cite check that stopped the session

A script read all 48 cites in the two golden sets, in both files that hold each one, and printed shapes and ids only. The words themselves are in no file and no message of mine.

* **A mark after a comma: none.** The two found at import are already `Redacted`.
* **Another shape: 10 cards, all public then.** Their cites end in a word or letters after the closing bracket or the link: `ld-006`, `ld-009`, `pf-004`,
  `pf-008`, `pf-010`, `pf-011`, `pf-026`, `pf-027`, `pf-035` and `policy-015`. In `ld-009`, `pf-004`, `pf-011`, `pf-026` and `pf-027` the word is in the computer's
  list of names, though `ld-009`'s is an ordinary word too. `pf-008`'s stands behind `//`, the team's own form for a mark, and is longer than the importer's rule looks for.
* **Two more to look at:** `pf-021` has two lower-case letters inside its closing bracket, and `pf-024` has a symbol there.
* **All 12 are cutters' marks.** I had only shapes and word lists; the PM read the 12 cites on 2026-12-26.
* **No score depends on a cite,** so correcting one changes neither version 3's digest nor a recording.

### What is built

* **Version 2 is frozen.** Rendering version 1 again with the same code gives its committed file byte for
  byte, so the two have one format.
* **`extend`** adds the words that directly follow a card on its page, with no omission mark and no
  underlining, and refuses any that do not. On a scratch copy of the corpus it takes `ld-017` from 2,020
  words to the approved 2,437, with the same underlining.
* **All eight repairs are in:** `ld-003`, `ld-013`, `ld-016`, `ld-017`, `pf-001`, `pf-010`, `pf-022` and
  `pf-026`. Each has its approved word count, and every approved underline is there and no other. The other
  23 cards are unchanged. `import_golden_card.py check --snapshots`: 31 of 31 verified, 31 of 31 reproduced,
  `clean`. `label_golden_card.py --render-expected --check`: 31 compared, differ 0.

* **`website_lines`** takes out lines given exactly, one by one. It refuses a line that is not in the card once, a
  line that stands on the saved page, and a card that is not one unbroken passage of the page afterwards. I added
  one refusal the PM did not name: a line at the card's start or end, because article words could go with it and
  still leave a passage that matches. On scratch copies, both cards apply and match their pages.

### The coach's second round

The page is outside the repository. It has 11 questions: the exact lines for the two cards, six uniqueness cards
(`ld-044a486c9e`, `pf-487d16d2d9`, `ld-2b5e951cea`, `ld-cd4fe9f98e`, `ld-6cd555bf04`, `ld-82055f7cdb`), and three
from the kritik files (`ld-1bb06f5444`, `ld-db17368b84`, `policy-27ecacedbe`). I found no plain kritik card with a
page that looks public outside the file and articles `v1-e09-t24` used.

**The coach's answers, 2026-12-26:**

| Card | Answer |
|---|---|
| `ld-1dc56bb5bd`, `ld-4b1b2f9cb5` | The exact website lines may come out |
| `pf-487d16d2d9`, `ld-82055f7cdb` | Yes: the coach's cut, uniqueness, may be public |
| `ld-044a486c9e` | No: not the coach's cut |
| `ld-2b5e951cea`, `ld-cd4fe9f98e`, `ld-6cd555bf04` | No |
| `ld-1bb06f5444`, `ld-db17368b84` | Yes: "a Kritik affirmative solvency card" |
| `policy-27ecacedbe` | Yes: a "perm solvency card against a Settler Colonialism Kritik" |

I read the last three as `kritik`, `kritik` and `answers`, by the set's own definitions, and the coach confirmed all
three types the same day.

**The five pages, fetched once by the operator on 2026-12-26:**

| Card | Page | Usable |
|---|---|---|
| `ld-82055f7cdb` | saved | yes |
| `ld-1bb06f5444`, `ld-db17368b84` | saved | yes |
| `policy-27ecacedbe` | saved | no: two words stand in the other order on the page, so the card is not the page's words |
| `pf-487d16d2d9` | not fetched: the site's robots rules refuse it | no |

### The final split of the new cards, settled before any score

The rule is the one stated under "New cards", applied to the 11 cards whose page is saved and matches.

| Kind | Held-out | Dev |
|---|---|---|
| uniqueness, 5 | `policy-5bb3265b0f`, `policy-a1480d4dea` | `policy-7fb8fbd7bf`, `policy-2ddb7f8a6c`, `ld-82055f7cdb` |
| kritik, 2 | `ld-db17368b84` | `ld-1bb06f5444` |
| link and impact, 3 | `ld-1dc56bb5bd` | `ld-1d4a434ac3`, `ld-4b1b2f9cb5` |
| answers, 1 | none | `policy-2bcb13d1cf` |

With `pf-027`, dev has the four uniqueness cards the PM asked for. The set becomes 42 cases, 27 on dev and 15 on
held-out. If the coach leaves a card out at the name review, the rule is applied again to the rest.

**Rehearsed on a scratch copy:** 11 imported, 11 pages recorded, both website-line repairs applied, and all 42
cases labelled, rendered and verified against their saved pages.

**Imported by the coach's own name review, 2026-12-26:** all 11 confirmed at the terminal, 0 refused.

| Candidate | Case | Type | Split |
|---|---|---|---|
| `ld-1bb06f5444` | `ld-020` | kritik | dev |
| `ld-1d4a434ac3` | `ld-021` | link | dev |
| `ld-1dc56bb5bd` | `ld-022` | impact | held-out |
| `ld-4b1b2f9cb5` | `ld-023` | link | dev |
| `ld-82055f7cdb` | `ld-024` | uniqueness | dev |
| `ld-db17368b84` | `ld-025`, taken out later the same day | kritik | held-out |
| `policy-2bcb13d1cf` | `policy-018` | answers | dev |
| `policy-2ddb7f8a6c` | `policy-019` | uniqueness | dev |
| `policy-5bb3265b0f` | `policy-020` | uniqueness | held-out |
| `policy-7fb8fbd7bf` | `policy-021` | uniqueness | dev |
| `policy-a1480d4dea` | `policy-022` | uniqueness | held-out |

**A cutter's mark the importer does not know.** `policy-2ddb7f8a6c` and `policy-a1480d4dea` end their cites with a
comma and the coach's team mark, a form the importer's rule misses. The import names the mark in a one-line
denylist outside the repository, which turns it into `Redacted`. The importer itself is unchanged.

### The pages, fetched by the operator on 2026-12-26

| Card | Kind | Page | Usable |
|---|---|---|---|
| `policy-5bb3265b0f`, `policy-a1480d4dea`, `policy-7fb8fbd7bf`, `policy-2ddb7f8a6c` | uniqueness | saved | yes |
| `ld-1d4a434ac3` | link | saved | yes |
| `policy-2bcb13d1cf` | answers | saved | yes |
| `ld-1dc56bb5bd` | impact | saved | not yet: the card holds a "read more" link from the website |
| `ld-4b1b2f9cb5` | link | saved | not yet: the card holds two sign-up lines from the website |
| `ld-0e49455ef4` | answers | the server answered 500, twice | no |
| `ld-597ce17ea6` | link | 33 characters extracted, twice | no |
| `ld-90da7f5266` | answers | blocked, 403 | no |
| `pf-5bf7ae539d` | uniqueness | paywalled | no |
| `policy-373aac0bc8` | answers | paywalled | no |

Beyond those website lines, the two "not yet" cards are the page's words, unbroken. `repair` cannot take words
out of the middle of a card.

**The split rule, applied to what is left, before any score:**

| Cards | Held-out | Dev |
|---|---|---|
| uniqueness, 4 | `policy-5bb3265b0f`, `policy-a1480d4dea` | `policy-7fb8fbd7bf`, `policy-2ddb7f8a6c` |
| link and impact, 1 | none | `ld-1d4a434ac3` |
| link and impact, 3, if the website lines may come out | `ld-1dc56bb5bd` | `ld-1d4a434ac3`, `ld-4b1b2f9cb5` |
| answers, 1 | none | `policy-2bcb13d1cf` |

With `pf-027`, dev has three uniqueness cards and held-out has four.

The coach's ruling on the two open types, 2026-12-26: `ld-0e49455ef4` and `ld-90da7f5266` are a kritik aff's
answers to the negative's kritiks, so they are answers cards. Neither page could be saved, so neither joins, and
version 3 had no kritik card until the second round.

### New cards

The coach was shown 20 and approved 13. Each yes says that the coach cut the card, that the type is right
and that its text may be public. Names are still reviewed at import.

The split below is the one first proposed. The one after the fetch is above.

| Card | Type | First proposed split |
|---|---|---|
| `policy-5bb3265b0f` | uniqueness | held-out |
| `policy-a1480d4dea` | uniqueness | held-out |
| `policy-7fb8fbd7bf` | uniqueness | dev |
| `policy-2ddb7f8a6c` | uniqueness | dev |
| `pf-5bf7ae539d` | uniqueness | dev |
| `ld-90da7f5266` | answers, by the coach's later ruling | held-out |
| `ld-0e49455ef4` | answers, by the coach's later ruling | dev |
| `ld-1dc56bb5bd` | impact | held-out |
| `ld-1d4a434ac3` | link | dev |
| `ld-4b1b2f9cb5` | link | dev |
| `ld-597ce17ea6` | link | dev |
| `policy-2bcb13d1cf` | answers | held-out |
| `policy-373aac0bc8` | answers | dev |

**Refused, 7:** `ld-d0e54b3179`, `ld-853351839d` and `ld-7203183a2b` were cut by the tool. `ld-adc903546c`,
`ld-f8f5b44cf4`, `ld-962d49ed5c` and `ld-207fcb7dc8` were refused with no reason given. My search left out
the tool's cuts that it could recognize, and it missed those three, so the coach's own yes is the only
evidence that a card is the coach's.

**The split rule**, fixed before any score. Within each kind, sort by `sha256("v1-e09-t39/split/3:" + id)`.
The first two uniqueness cards are held-out, as the PM set. In each other kind the first
`floor(n / 3 + 0.5)` are held-out. Link and impact count as one kind. No card already in the set moves. That
gives 8 dev and 5 held-out, and dev then has 4 uniqueness cards. If the coach calls the two open cards
answers, the rule is applied to all four answers cards together. A card whose page cannot be saved drops
out and the rule is applied to the rest, still before any score. `pf-5bf7ae539d` and `ld-90da7f5266` are
the likeliest to drop out, judging by the site.

### `ld-025` is taken out

* **What was wrong.** Its label has two parts, 534 and 792 characters long, with 14,916 characters of the article between them. The coach's rule of 2026-12-23 is that no text
  inside a card is ever left out, and `v1-e09-t43` makes every cut one unbroken passage. So no cut that follows the rule could score well on it.
* **The reason is the rule, not the score.** For the record, prod's three answers had selection F1 0.147, 0.147 and 0.140 on it, with underline recall 1.0.
* **How I missed it.** I called its page usable because the card's words are all on it, and did not ask whether they stand there unbroken. The importer did not ask either: the card
  shows no omission mark, so `case.json` said `omission_cut` false, and the labels were made in two parts with no warning.
* **What was done.** `import_golden_card.py retire` removed the case and keeps its number out of use. Its split and type entries are gone, and version 3 has new digests. Versions 1
  and 2 are unchanged. The six reports were made again from the same saved answers, into a new detail folder, with no model call. No cassette or detail folder was deleted.
* **What changed in the reports.** In dev's three, only the set and split they name and the commit they were made at. In prod's three, `ld-025`'s row is gone and every other card's row is the same as before.
* **The PM's arithmetic and mine agree:** in sample 1, LD is 0.760 / 0.589 over both splits, and held-out is 0.728 / 0.668 overall.
* **Version 3 now has one kritik card, `ld-020`, on dev,** and none on held-out.
* **The other labels with more than one part** are 15 cases, which are 14 cards. They are listed with each gap in [`docs/data`](../data/golden-set-versions.md#labels-with-more-than-one-part). No
  gap holds the article's own running text: they are ellipses, headings, footnotes, page headers, an illustration's credit and one paragraph break. I classed the held-out ones by script,
  from where a block stands on the page, its type size and its HTML, and read none of their text.

### Version 3's results

The operator recorded both blocks on 2026-12-26. Each figure is the mean per card. The full tables are in
[`docs/data`](../data/golden-set-versions.md#version-3s-baselines). I read them from the committed reports, and opened no held-out card's text or answer.

**Prod's state,** card.select 1.1.0 and card.markup 2.0.0 on Sonnet 4.6. The 27 cards that were not asked again hold one saved answer in all three samples, so they stand
apart from the 13 that were. The two groups are different cards, so one is not compared with the other.

| Split | Event | 27 cards, one answer: cards | Selection F1 | Underline recall | 13 cards, three answers: cards | Selection F1 | Underline recall |
|---|---|---|---|---|---|---|---|
| Dev | overall | 17 | 0.558 | 0.479 | 10 | 0.824 / 0.824 / 0.831 | 0.585 / 0.590 / 0.592 |
| Dev | Policy | 5 | 0.550 | 0.493 | 3 | 0.905 / 0.905 / 0.905 | 0.617 / 0.583 / 0.683 |
| Dev | LD | 4 | 0.776 | 0.500 | 6 | 0.800 / 0.800 / 0.811 | 0.569 / 0.595 / 0.548 |
| Dev | PF | 8 | 0.454 | 0.459 | 1 | 0.727 / 0.727 / 0.727 | 0.584 / 0.584 / 0.584 |
| Held-out | overall | 10 | 0.753 | 0.631 | 3 | 0.644 / 0.644 / 0.644 | 0.791 / 0.741 / 0.685 |
| Held-out | Policy | 2 | 0.958 | 0.382 | 2 | 0.698 / 0.698 / 0.698 | 0.895 / 0.821 / 0.806 |
| Held-out | LD | 3 | 0.730 | 0.753 | 1 | 0.537 / 0.537 / 0.537 | 0.583 / 0.583 / 0.441 |
| Held-out | PF | 5 | 0.684 | 0.657 | none | | |

Over all its cards, sample 1 has selection F1 0.657 and underline recall 0.518 on dev, and 0.728 and 0.668 on held-out.

**Dev's state,** card.select 1.4.0 on Sonnet 5.5 at high and card.markup 2.2.0 on Sonnet 5.6 at medium with whole sentences, on the dev split alone:

| Event | Cards | Selection F1, samples 4 / 5 / 6 | Underline recall, samples 4 / 5 / 6 |
|---|---|---|---|
| overall | 27 | 0.720 / 0.767 / 0.750 | 0.545 / 0.584 / 0.556 |
| Policy | 8 | 0.768 / 0.867 / 0.854 | 0.666 / 0.695 / 0.665 |
| LD | 10 | 0.702 / 0.722 / 0.729 | 0.429 / 0.482 / 0.434 |
| PF | 9 | 0.697 / 0.729 / 0.680 | 0.568 / 0.600 / 0.594 |

**What they cost:** $1.41 for dev's and $2.10 for prod's, $3.51 in all, against $1.52 and $2.20 to $2.70 expected. No sample came near its cap. `ld-025`'s $0.36 is in prod's.

### Why held-out has one more case than cards

The PM asked on 2026-12-26 which held-out case the tables leave out. **None is missing.** `policy-002` and `policy-016` are one card under two case ids: the same saved page and the
same research need. The harness asks once and scores the pair as one row, on held-out, under Policy. It did the same on version 2, which has 31 cases and 30 cards.

* **All three of prod's reports hold every case of version 3,** 41 cases in 40 rows, with none refused. Held-out is 13 rows and 14 cases. With `ld-025`, when the PM asked, it was 14 rows and 15 cases.
* **The pair is among the ten held-out cards with one saved answer.** Neither case was asked again, because neither changed.
* **The floors and the gate's held-out means count the pair once,** as version 2's do. The gate's check that a new baseline scores every case saw both ids and passed.

### The floors for version 3

**Approved by the PM on 2026-12-26** (rulings 19 and 23). Nothing is changed here, and `v1-e09-t67` puts the floors in. The method is version 2's: prod's baseline for each event over both splits, less 5
points, rounded down. The baseline is sample 1, which `v1-e09-t67`'s spec fixed.

| Event | Selection F1: sample 1 → floor | Underline recall: sample 1 → floor |
|---|---|---|
| Policy | 0.731 → **0.68** | 0.573 → **0.52** |
| LD | 0.760 → **0.70** | 0.589 → **0.53** |
| PF | 0.555 → **0.50** | 0.539 → **0.48** |

Prod's other two samples clear them too. The closest is Policy's underline recall in sample 2, 0.552 against 0.52.

### The gate check

I ran the gate's own code offline on this branch's committed files. Cases 3 and 4 change `config/promoted.yaml` and the floors in memory only, naming sample 1 and the floors above.

| The promotion | Result |
|---|---|
| 1. Version 3, no card prompt or pin changed, with `main` holding dev's pins | **Passes.** It compares nothing, and says that no card change can be promoted until the baseline moves |
| 2. Version 3, against `main` as it is today | **Fails.** `main` pins card.markup 1.1.0, so the pin is a card change, and the named report is on version 2 |
| 3. `v1-e09-t67`'s baseline and floors in the same promotion as version 3 | **Passes** as a baseline-only one |
| 4. The same, after version 3 is on `main` | **Passes** as a baseline-only one |

Cases 3 and 4 passed with no label. **The baseline's promotion needs no `coach-approved` label, unless a new file under `prompts/card`, such as `v1-e09-t58`'s, travels in the same promotion.**
I ran case 3 again with such a file: it fails without the label and passes with it. All of this was run again after `ld-025` was taken out, with LD's new floors.

**Chance alone can fail the gate.** It lets held-out selection F1 and underline recall fall at most 2 points. I compared prod's three samples with each other under the proposed floors.
With sample 1 as the baseline, sample 3 fails: held-out underline recall is 0.643 against 0.668, 2.4 points lower. The other five pairings pass. Only 3 of the 13 held-out cards were
asked again, so two full runs probably differ by more. This matters most to `v1-e09-t63`, which has one held-out look.

### How the recordings were priced, before they were made

**How it was priced.** I ran the real recording command offline, on the branch as it is on dev today, with a stand-in for the model. It
copied the saved answers as the real run will, and the guard's own `RoutePricing` priced each call that was left. Prod's are for
14 cards: `ld-003`, `ld-013`, `pf-022` and the eleven added then, `ld-025` among them. Dev's, on the dev split, are for the ten of those on dev.

| Per sample | Dev's state, dev split | Prod's state, both splits |
|---|---|---|
| Expected spend, from the saved answers' token counts | $0.51 | $0.74, or $0.90 with two repairs |
| Dearest call when the cut is about the coach's: the selection on the longest page | $0.26 | $0.46 |
| Dearest call of all: the repair of an underlining over that whole page | $0.32 | $0.58 |
| Expected spend and the dearest call of all | $0.83 | $1.48 |
| **Approved cap** | **$1.60** | **$2.00** |
| Every first call at its ceiling, no repair (20 calls, 28 calls) | $3.58 | $7.73 |
| The same with every underlining repaired | $5.47 | $11.73 |

**Both caps hold,** so neither needs the higher limit. The guard asks one call at a time and refuses any call whose ceiling could pass the
cap, so the cap is the most a sample can spend: $4.80 and $6.00 for all three. The last two rows cannot be spent.

If a cap or an error stops a sample, the same block goes on from the answers already saved. Dev's samples are numbered 4 to 6, because each reuses the
version 2 sample of that number. Prod's are 1 to 3, and the 27 cards not asked again hold the same saved answer in all three.

## Operator follow-ups

Both recordings are made. Nothing else is left for the operator in this task. The blocks that made them are in this file at the commit "Record the rulings on the stop and the rewrite of two unpushed commits".

**This branch merges only when the PM says** (rulings 13 and 18).

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **`main`'s baseline and floors move to version 3 in `v1-e09-t67`,** before the next card change is promoted. The PM has approved the floors.
* **A card with text left out and no mark can still be imported and labelled without a warning.** `ld-025` came in that way, and `policy-018`'s two headings are the same case in small. A check that
  prints each label's gaps at import would have caught it. It is for a task of its own.
* **The gate's 2-point rule is narrower than the noise** between two runs of the same prompts. The rule stays (ruling 20), and `v1-e09-t63`'s proposal prices measuring the noise first.

## After the last sync

Done on 2026-12-26, after the PM's review, on dev at `21792cd`, with `v1-e09-t58` on dev and the promotion on `main` at `f4318db`. No model call was made. **Where this section
differs from the text above, this section is current.**

**The conflicts.** The rebase stopped twice, once in each of the two files the PM expected, and both sides are kept in each. The other 26 of the branch's 28 commits are unchanged.

* **`test_card_span_runner.py`:** `v1-e09-t58`'s list of six reports and this task's two lists of three. In the repair schemas, the line with the empty value names both
  `EVERY_WORD_ASKED_AGAIN` and `DEVS_STATE_ON_GOLDEN_3`.
* **`card-span-committed-reports.md`:** `v1-e09-t58`'s six rows and this task's six, with every count in the text corrected.

**The counts, taken from the report files.** They are the PM's, with no difference.

| Count | Reports |
|---|---|
| All committed reports | 72: 47 reproduce and 25 are records |
| By version of the golden set | 6 on version 3, 35 on version 2, 31 on version 1 |
| Made since long explanations are shortened | 13: prod's promoted one, `v1-e09-t58`'s six and this task's six |
| The 47 that reproduce, by card.select | 36 on 1.4.0, 11 on another version |

**The replays:** 47 of 47 reproduce from the saved answers with `--as-recorded`. `v1-e09-t58`'s six are among them, on version 2's frozen files. The golden set is at version 3, with
the same digests as before the sync.

**The gate: version 3 with no card prompt or pin changed passes against `main` as it now is.** It failed before this promotion, because `main` still pinned card.markup 1.1.0. I ran CI's own
command, which reads everything dev and this branch would add to `main`, and the gate's code on this branch's files alone. Both pass. The gate compares nothing, and says that no card
change can be promoted until a baseline-only promotion moves `main`'s baseline to version 3. That is `v1-e09-t67`'s.

`v1-e09-t58`'s new file under `prompts/card` is on dev and not yet on `main`. If `v1-e09-t67`'s floors travel in the same promotion as that file, the promotion needs the `coach-approved` label.

| Check | Result |
|---|---|
| The affected set, `affected_tests.py --run --slow`, once | 198 test files, 7,026 passed and 2 expected failures in 240 s; 13 slow tests passed |
| Left to the pull request's CI | 6 files, 29 tests: `tests/smoke` and the CLI's `bucket_mode` |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports` | clean; 0 errors; 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions` | OK |

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, complete. Read at `0903876`, after a first reading at `b3e2407` that found `ld-025`.

* **`ld-025` is out, for the coach's rule and not its score.** Its files, split entry, type entry and report rows are gone, and its number is retired. No other case moved, and versions 1 and 2 are unchanged.
* **The six reports hold version 3 whole.** Prod's three have all 41 cases in 40 rows, 14 held-out cases among them, with none refused. Dev's three have the 27 dev cases and no held-out one, in this version and in every earlier commit of the branch. Every remaining card's row is the same as before `ld-025` left.
* **I worked out the figures again from the reports.** Sample 1 is 0.760 / 0.589 for LD, and 0.728 / 0.668 for held-out overall. The floors follow: Policy 0.68 / 0.52, LD 0.70 / 0.53, PF 0.50 / 0.48. All three samples clear them.
* **The 15 labels with more than one part** match the gap sizes in the card files. The table's reading of what each gap is stands as the session gives it, and the PM accepts the table. No held-out text was read for this review.
* **Accepted deviation:** the extension key adds words only after a card.
* **Kept as it is:** sample 1 and the 2-point rule. Prod's own sample 3 misses that rule by chance, so `v1-e09-t63` prices measuring the noise first.
* **Checked by the reviewer:** 1,629 tests of the golden set, the card span evaluation and the gate pass, and so does `validate_specs.py`. The snapshots and the replays from saved answers are on the operator's Mac, so those results are the session's.

**It merges after the promotion to `main` and after `v1-e09-t58`,** with one more sync and one more run of the affected tests. For the PM to file: the importer prints every gap in a label at import, before any more golden cards are imported; and `v1-e09-t67`'s spec says 41 cases.
