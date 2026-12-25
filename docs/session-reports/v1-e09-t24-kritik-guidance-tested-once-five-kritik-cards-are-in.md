# Session report: v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in

| | |
|---|---|
| Task | `v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` — Kritik guidance is tested once five kritik golden cards are in |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t24-kritik-guidance-tested-once-five-kritik-cards-are-in.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t24-kritik-guidance-tested-once-five-kritik-cards-are-in.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` |
| Session status | IN PROGRESS: stopped at the proposal for the PM's rulings (2026-12-24). No code, card or recording yet <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stopped for the PM with a proposal; nothing is built.** Cards 3 and 6 can be labelled with a small tolerance. That
gives 3 cards, or 4 with card 8. **Only cards 4 and 5 can take the count to 5,** and robots.txt now refuses their PDF
outright, so the task turns on Q1.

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
* **C3:** not answered. It is needed only if Q1 is A.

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
| `kritik-guidance-tested-once-five-kritik-cards-are-in` | Proposal only | Waits for Q1 to Q6, C1's check for names, and C3 if Q1 is A |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the labeller's breaks | NOT RUN | Not built. The breaks are measured in the proposal |
| ac2: at least 5 kritik cards | NOT RUN | 3 without cards 4, 5 and 8 |
| ac3: the kritik paragraph recorded and judged | NOT RUN | Needs ac2 |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| | | |

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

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
