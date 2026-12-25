# Session report: v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in

| | |
|---|---|
| Task | `v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` — Kritik guidance is tested once five kritik golden cards are in |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t24-kritik-guidance-tested-once-five-kritik-cards-are-in.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t24-kritik-guidance-tested-once-five-kritik-cards-are-in.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` |
| Session status | PARTIAL: ruled and built (2026-12-24). Six cards imported, four labelled; two wait for the Lancaster text to be pasted again with its paragraphs. Then `v1-e09-t43`. Nothing is recorded <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The tools and card.select 1.5.0 are built. The coach imported all six cards and attested each, card 8 included. Four
are labelled (3, 6, 8, 9); cards 4 and 5 wait for a second paste. Nothing is recorded.** If at least 5 cards label, the
recording waits for `v1-e09-t43`. If fewer do, the task stops for the PM.

**The first Lancaster paste is not used.** It has the whole text (8,483 words, 26 page numbers), and both cards match it
exactly with no break. But it was stored as 9 paragraphs, the first of 5,786 words, with both cards inside it.
card.select cuts whole paragraphs, so its smallest cut there would be 5,786 words, and the score would mean nothing. The
ruling asks for a blank line between paragraphs, so the coach adds them and stores it again. The session does not add
them. From the line lengths the main text has at least 22 paragraph ends (an estimate).

**No kritik version reaches prod from this result alone** (the PM's ruling of 2026-12-24): the set is small, and the
coach's guidance was drafted from these cards.

## The PM's rulings (2026-12-24) and what was built

| Ruling | Built |
|---|---|
| Q1 A: the hand copy, kritik set only, as a written exception | [`golden_cards_kritik/README.md`](../../tests/fixtures/golden_cards_kritik/README.md) states it. `record` and the structure check take `USER_SUPPLIED` for that one link in that one folder. The main set's rule stands, and its README points to the exception |
| Q2 A: breaks of at most 12 characters a side, no letters but "Footnote" | `align_through_breaks` in `scripts/golden_snapshots.py`. The labeller prints every accepted break and `expected.json` lists it |
| Q3 A: one passage | A label runs through an accepted break |
| Q4 A: the sentence goes | card.select 1.5.0: 1.4.0's text plus the 156-word kritik paragraph. No type, and the other five types, render exactly as 1.4.0 |
| Q5 A: record after `v1-e09-t43` | The recording blocks, with a cost cap, are written after the sync |
| Q6: four paths | In the spec |

**The importer's initials are fixed.** A cutter's mark inside the cite's closing bracket is now removed and the bracket
kept. A new test fails if any committed cite in either set carries one.

### Every accepted break, by offset and length

From a rehearsal on the coach's real cards, in a scratch folder deleted afterwards. Nothing from it is committed; its
attestation was a stand-in, and the coach answers the real one. Offsets are into the saved article, lengths in compared
characters.

| Card | Card side | Article side | Where |
|---|---|---|---|
| 3 | 0 | 8 | 38066-38074, 38545-38553, 39899-39907, 43043-43051, 44270-44278, 45125-45133, 46037-46045, 46377-46385 |
| 3 | 0 | 10 | 40738-40749 |
| 3 | 0 | 1 | 39037-39038, 40707-40708 |
| 6 | 2 | 10 | 34566-34577, 35239-35250, 36078-36089, 36451-36462, 36982-36993, 37184-37195, 37993-38004, 38391-38402, 41945-41956, 42026-42037, 42607-42618, 42727-42738, 43244-43255, 43320-43331, 43741-43752, 45188-45199, 45347-45358, 46082-46093, 47017-47028, 47451-47462, 47551-47562, 48129-48140 |

Cards 3 and 6 label as one passage each. Card 8 labels as 2 passages and card 9 as 5, with no break: the gaps are
ellipses, three characters each, which the labeller has always left out. Cards 4 and 5 are known only once the text is pasted.

## Proposal (2026-12-24)

Every figure here is a count, a length or an offset, from read-only scripts kept outside the repository. No card or
article text is quoted.

### The Lancaster retry: refused by robots.txt

`card-04-05-manuscript.json` says `ROBOTS_DISALLOWED`, `robots.txt on eprints.lancs.ac.uk refuses this URL (disallowed)`.
Nothing was stored. On 2026-12-15 the reason for the record page was different, `robots_unreachable`: the file could not
be read. It can be read now, and it disallows the PDF. Another retry would not help, and the spec forbids one.

### How many cards we reach

| Cards in | Cards | Articles | Reaches 5 |
|---|---|---|---|
| 3, 6, 9 | 3 | 3 | no |
| 3, 6, 8, 9 | 4 | 4 | no |
| 3, 4, 5, 6, 9 | 5 | 4 | yes |
| 3, 4, 5, 6, 8, 9 | 6 | 5 | yes |

Card 8 alone cannot reach 5. The other cards of the file stay out for `v1-e09-t17`'s reasons: 1, 2, 10 and 12 were
refused at the fetch, 7 stored only its abstract, and 11 has no link.

### The breaks in cards 3 and 6

Lengths are in compared characters, the form the labeller matches in, which leaves out spaces.

| | Card 3 | Card 6 |
|---|---|---|
| Card length | 7,664 | 12,433 |
| Breaks | 11 | 22 |
| Extra characters in the article, per break | 8 (8 times), 10 (once), 1 (twice) | 10 (22 times) |
| Extra characters in the card, per break | 0 | 2 (22 times) |
| Longest break | 10 | 10 |
| All breaks together, article side | 76 (1.0%) | 220 (1.8%) |

* **31 of the 33 are footnote markers.** The page's text has the word "Footnote" before the number. Card 3 has the
  number alone, and card 6 has it in a publisher's own symbols, which are not digits.
* **The other 2,** both in card 3, are one hyphen the article has and the card does not.
* Everything else matches exactly, from each card's first character to its last. `v1-e09-t17` counted 10 places in
  card 3, by a coarser measure.

### Questions for the PM

**Q1. May cards 4 and 5 use text the coach copies by hand from the PDF and stores with `fetch --paste`?**

What a golden case needs from its snapshot, and whether a pasted copy gives it:

| Need | A pasted copy |
|---|---|
| A saved copy whose digests match `case.json` | Yes |
| The card's words in order, within the break limit | Known only once it is stored |
| The whole article, since the model chooses from all of it. An excerpt would inflate the selection score | Only if all of it is copied |
| Real paragraphs, since 1.4.0 cuts by whole paragraphs | Only if a blank line is put between paragraphs. Pasted lines with no blank line between them become one paragraph |
| `ACCESSIBLE` and `PUBLISHER_RETRIEVED`, which `record` and the structure check require | **No.** It is `USER_SUPPLIED`, with status `UNKNOWN` |
| A source robots.txt does not disallow (the golden README's rule) | **No** |

* **A (recommended). Yes, for the kritik set only, as a written exception.** robots.txt governs the platform's
  fetches, and a person opening a public PDF is not one. The 31-card set keeps its rule. Conditions: the coach copies
  it from the PDF in a browser, never by a script; all of it; adding only blank lines between paragraphs and removing
  nothing; and without comparing it with the cards. If either card then fails to label, the task stops with the count.
* **B.** No. The task stops at 3 or 4 cards, and the kritik paragraph waits for new kritik cards (`v1-e09-t39`). Those
  would be a fairer test, because the paragraph was not drafted from them.

If A, the report and docs/data must say:

* the two cases are `USER_SUPPLIED`: robots.txt disallows the PDF, and the coach copied it by hand, with the date;
* their digests identify the coach's copy, not the publisher's file, so nobody can check them by fetching again;
* the paragraph breaks are the coach's, and they affect what the model can select;
* the source is the accepted manuscript, not the published article;
* the coach made both the cards and the copy, so a match shows that the two agree, not that the publisher's text does;
* the two cards are one article, and the result is also given without them.

**Q2. What is the length limit for a break?**

| Limit, on each side | Card 3 | Card 6 |
|---|---|---|
| 8 | refused, 1 break over | refused, 22 over |
| 10 | accepted | accepted |
| **12 (recommended)** | accepted | accepted |

* **A (recommended).** At most 12, which also fits a three-digit footnote number, **and** a break may hold no letters
  except the word "Footnote". Length alone would accept a card that dropped "not".
* **B.** At most 12 by length alone, as the spec is worded.

Either way, every break is reported by offset and length. The tolerance is tried only on a card that today's exact
matching refuses. All 31 current cards label exactly, with the labels already committed, so none can change.

**Q3. What does the label do at an accepted break?**

* **A (recommended).** It runs straight through, so the cut is one passage and holds the article's own footnote marker.
  This is `v1-e09-t43`'s rule for a cut.
* **B.** It splits there. Card 6 would become 23 passages with 22 omission marks.

**Q4. The kritik paragraph has one sentence that contradicts the rule after it.** It says "Leave out only a stretch that is
off the argument". 1.4.0's rule for every type, approved later, asks for one continuous passage.

* **A (recommended).** Remove that sentence, with the coach's yes (C2), and change nothing else. In cards 8 and 9 every
  omission mark is an ellipsis the article itself prints, so the coach left nothing out there.
* **B.** Keep the paragraph as approved.

**Q5. When is it recorded?** `v1-e09-t43` does affect the measurement.

* The base is card.select 1.4.0 given `kritik`, which renders as 1.2.0 and may answer with several passages. In
  `v1-e09-t43`'s count, 4 of 30 saved 1.2.0 answers did. The new version asks for one passage, so the joining would
  change mostly the base.
* **A (recommended).** Build now, and record only after `v1-e09-t43` is merged and this branch is synced.
* **B.** Record before. The base is then scored on cuts dev will no longer make, and its joined cards stop replaying.

Both arms would use dev's configuration: card.select on Sonnet 5.5 at high, and card.markup 2.0.0 on Sonnet 4.6. Three
samples each, as in `v1-e09-t17`, cost about **$4.10** for 6 cards or **$3.50** for 5. That is an estimate from 90
recorded cuts, and card 6 is longer than any of them.

**Q6. May these paths be added to the spec?**

| Path | Why |
|---|---|
| `scripts/golden_snapshots.py` | The check that offsets reproduce the card must accept the same breaks. Q1 A's exception is here too |
| `tests/golden` | The labeller's tests are here, and the scrub and structure checks must cover the new folder |
| `prompts/prompts.lock.json` | Locks card.select 1.5.0 |
| `tests/evals/baselines/card_spans_kritik` | The kritik reports, kept out of the folder the promotion gate reads |

### Questions for the coach

* **C1 (yes or no).** Card 8 is the Cambridge article from *Perspectives on Politics*, whose cite ends in someone else's
  initials. **Did you cut or re-cut this card yourself, so that its selection and underlining are your own, and have
  you checked that it names no student?** Anything but yes leaves it out.
* **C2 (yes or no).** May the sentence "Leave out only a stretch that is off the argument" be removed from the kritik
  paragraph, because a card is now always one unbroken passage?
* **C3 (yes or no), only if Q1 is A.** Will you copy the whole Lancaster PDF by hand, with a blank line between
  paragraphs?

**The coach's answers (2026-12-24):**

* **C1: re-cut by the coach.** "I did re-cut it myself." The answer does not mention the check for names, so that half
  is still open. Card 8 is not imported until the coach confirms it, which the import command also asks.
* **C2: yes.** The sentence may be removed. Q4 is still the PM's to rule.
* **C3:** Q1 is A, so the paste block below asks for it.

### Two things found on the way

* **The importer would have published cutters' initials.** In all five of cards 3, 4, 5, 6 and 9 the mark sits inside
  the cite's closing bracket, where the import step does not look. Card 8's has a form that the `repair` command's
  check misses too. The build fixes this first, by a test shown failing, before any card is imported.
* **The coach's file has changed since 2026-12-15.** The words and the underlining of the six cards are the same.
  Highlighting was added to all six, and card 3 has a new tag. I would import from the current file.

### What the result can and cannot say

The paragraph was drafted from these cards, so the reading is in-sample. `v1-e09-t17`'s rule for a type passes when the
mean selection F1 is not worse by more than 0.05, so kritik could pass with no gain at all. The report will give the
difference itself beside the verdict.

### Order of work after the rulings

1. The importer's initials, then the labeller's breaks, each with tests shown failing first.
2. The coach's copy (Q1 A), then cards imported and labelled. **Stop with the count if it is under 5.**
3. The kritik set's split and types, and card.select 1.5.0, which renders the other five types as 1.4.0 does.
4. After `v1-e09-t43` merges: sync, then the operator's recordings, the replays and the verdict.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `kritik-guidance-tested-once-five-kritik-cards-are-in` | In progress | Tools and prompt built. Waits for the paste, the import and `v1-e09-t43` |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the labeller's breaks | PASS on the tests and on cards 3 and 6; closes when those cards are committed | `pytest tests/golden` → 383 passed. The 31 committed cards: the same labels as before, 0 refused |
| ac2: at least 5 kritik cards | NOT RUN | 6 imported, 4 labelled: `ld-101`, `ld-104`, `ld-105`, `ld-106`. `check --snapshots`: evidence reproduced 4 of 6. `ld-102` and `ld-103` need the second paste |
| ac3: the kritik paragraph recorded and judged | NOT RUN | Needs ac2 |

## Files changed

* `scripts/`: the breaks and the hand-copy exception (`golden_snapshots.py`), the labels through breaks
  (`label_golden_card.py`), the cutter's mark, the exception and the case numbers (`import_golden_card.py`).
* `prompts/`: `card/select@1.5.0.md` and its lock entry.
* `tests/fixtures/`: the kritik set's folder (README and an empty index), and a pointer in the main set's README.
* `tests/golden/` and `test_card_type_guidance.py`: below.
* The spec: the rulings and the four paths.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 25 (8 for the kritik set, 5 for the importer, 7 for card.select 1.5.0, 5 for the committed folders) | 0 | about 3 |

**Shown failing first.** The breaks, the hand copy and the importer: 10 failed, 67 passed, before the code was
written. The import test then failed for a wrong reason, so it was run again on the old importer and failed at its
assertion. card.select 1.5.0 as a copy of 1.4.0: 1 failed, the kritik test, because the paragraph is not there.

**Planted breaks: 13 run, 12 caught, 1 survived and was fixed.** The survivor let the structure check take a hand copy
of any other link in the kritik set. An assertion was added, and the same break now fails.

**A gap of my own, fixed.** The first version accepted a listed break in the **main** set as well, in both checks. The
ruling is for the kritik set only. A test was added, shown failing, and both checks now refuse it.

| Check | Result |
|---|---|
| `pytest tests/golden` | 383 passed before the import. With the cards in: 389 passed, 6 failed, all six because `ld-102` and `ld-103` have no saved page yet |
| `test_card_type_guidance.py`, the model tests, and two evidence files | 1071 passed |
| `ruff check scripts tests`, `pyright`, `lint-imports` | clean; 0 errors; 24 kept |
| `lock_prompts.py --check`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |
| The affected set | NOT RUN yet: it runs once, when the cards are in |

## Deviations from the spec

None beyond the paths the PM added.

## Decisions and assumptions

* **The kritik set's case IDs start at `ld-101`**, so both sets can share the operator's snapshot folder, which is
  keyed by case ID.
* **In the kritik set, any gap that is not an accepted break refuses the card.** The main set splits a card at text the
  cutter dropped without a mark; Q3 rules that out here.
* **Digits alone are allowed in a break**, as ruled. So a break could hide a changed number of up to 12 characters. The 33
  breaks measured are 31 footnote markers and 2 hyphens.
* **`case.json` records the PDF's link for cards 4 and 5**, not the cite's, because the PDF is what was copied.

## Operator follow-ups

The import is done (`imported 6, refused 0`). The paste is to be done again, from step 3, on the file already saved: the
main text needs its blank lines. Success is then a `"paragraph_count"` of roughly 30 or more.

### Paste the Lancaster text

1. Open this PDF in a browser, select all of it and copy:
   `https://eprints.lancs.ac.uk/id/eprint/143765/1/Algorithmic_Warfare_preprint.pdf`
2. Save the copy and open it:

```sh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in
LC_ALL=en_US.UTF-8 pbpaste > ~/.debate-intelligence/t24-lancaster-manuscript.txt
open -e ~/.debate-intelligence/t24-lancaster-manuscript.txt
```

3. Add one blank line between paragraphs, and save. **Include** everything from the title to the last reference, with
   page numbers, headers and notes where they fall. **Leave out** nothing, and add nothing but blank lines: no notes, no
   spelling fixes, no blank line inside a paragraph, even where it crosses a page. Do not look at the cards while doing it.
4. Store it. `--i-have-lawful-access` is the coach's own statement that they may read this text and that it is this
   article's. It takes a few seconds and fetches nothing.

```sh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in
DEBATE_ENV=dev uv run --frozen debate-research fetch --paste ~/.debate-intelligence/t24-lancaster-manuscript.txt --source-url https://eprints.lancs.ac.uk/id/eprint/143765/1/Algorithmic_Warfare_preprint.pdf --title "Algorithmic Warfare and the Reinvention of Accuracy" --author "Lucy Suchman" --date 2020 --publication "Critical Studies on Security" --i-have-lawful-access --json > ~/.debate-intelligence/t17-kritik-fetches/card-04-05-hand-copy.json
grep -oE '"(status|access_status|provenance_mode|paragraph_count|code)": *[^,}]*' ~/.debate-intelligence/t17-kritik-fetches/card-04-05-hand-copy.json
```

Success: `"status": "ok"`, `"access_status": "UNKNOWN"`, `"provenance_mode": "USER_SUPPLIED"`, and a
`"paragraph_count"` close to the number of paragraphs in the PDF. A count of 1 or 2 means the blank lines were not saved.

### Import the six cards

It asks about each card by its ID: did the coach cut or re-cut it, and review it for names? Only `yes` imports it. In the
order it asks:

| ID | Card |
|---|---|
| `ld-a4b4f52cce` | Downey 2025 |
| `ld-45c3b526b8` | Suchman 2020, the longer card |
| `ld-2bfca28f6f` | Suchman 2020, the shorter card |
| `ld-a24bf8cc61` | Renic and Schwarz 2023 |
| `ld-11c4944ede` | Zimmer 2025 |
| `ld-dc1c0909a4` | Butler 2001 |

```sh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in
uv run --frozen python scripts/import_golden_card.py import --shortlist ~/.debate-intelligence/t24-kritik-shortlist --fixtures tests/fixtures/golden_cards_kritik --ids ld-a4b4f52cce ld-45c3b526b8 ld-2bfca28f6f ld-a24bf8cc61 ld-11c4944ede ld-dc1c0909a4
```

Success: `imported 6, refused 0`, with `cutter marks removed 1` on every line. The cards come from a copy of the coach's
file made on 2026-12-24, `~/.debate-intelligence/t24-kritik-source`, so later edits to the original change nothing.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
