# Session report: v1-e09-t54-the-next-card-markup-chooses-on-every-card

| | |
|---|---|
| Task | `v1-e09-t54-the-next-card-markup-chooses-on-every-card` — The next card.markup never underlines a whole cut, and finds more of the coach's underlining on longer cards |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t54-the-next-card-markup-chooses-on-every-card.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t54-the-next-card-markup-chooses-on-every-card.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t54-the-next-card-markup-chooses-on-every-card` |
| Session status | COMPLETE |

## Summary

**Neither arm passes.** `card.markup` 2.3.0 was recorded on Sonnet 5.6 and on Sonnet 5.5, and read once against the committed rule. Both fail conditions 2, 3 and 4. Dev stays on 2.2.0.

* **Heavy underlining nearly goes away.** Cards at least 20 points above the coach fall from 9 to 2 on Sonnet 5.6 and 1 on Sonnet 5.5.
* **Too much of the coach's underlining goes with it.** With the listed sentences left out, recall falls from 0.600 to 0.500 and 0.459, and the rule asks for 0.580. F1 falls from 0.485 to 0.469 and 0.465.
* **On longer cards it finds less, not more.** Recall inside their cuts falls from 0.632 to 0.530 and 0.475. Of the 70 coach's sentences there that today's version misses, Sonnet 5.6 finds none and Sonnet 5.5 finds 4.
* **I recommend no further wording round.** The reasons are under [What the next wording should learn](#what-the-next-wording-should-learn).
* **2.3.0 stays in the prompt library as a tested version that is not in use.** No pin names it. The held-out recording and the coach's ten cards are not run.
* **Both faults stay open:** heavy underlining, and longer cards.
* **Spend:** $3.46 for the markup of both arms, against caps of $6.15.

## The reading

`sentence_choice_rule.py --today` gave the committed figures first. Then each arm was read once, from the replays with `card.mark_again` on. This is what it printed:

**Sonnet 5.6**

```text
Sonnet 5.6: fails 2, 3, 4

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | Precision at least 0.497 | 0.528 | yes |
| 2 | Recall at least 0.580, F1 at least 0.485 | 0.500, 0.469 | no |
| 3 | Longer cards: recall inside the cut at least 0.632, precision at least 0.441 | 0.530, 0.496 | no |
| 4 | Shorter cards: precision at least 0.525, recall at least 0.718 | 0.563, 0.651 | no |
| 5 | Mean share at most 0.473 | 0.348 | yes |
| 6 | At most 7 cards 20 points above the coach, at most 3 of them longer | 2, 1 longer | yes |
| 7 | No cut with every word underlined, and no card lost | 0, 0 | yes |

Target, not a condition: recall inside longer cuts 0.682: not met
Ordinary figures: precision 0.529, recall 0.442, F1 0.452; longer, inside the cut 0.462, precision 0.497; shorter, precision 0.562, recall 0.591
20 points above the coach: ld-009, pf-010
```

**Sonnet 5.5**

```text
Sonnet 5.5: fails 2, 3, 4

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | Precision at least 0.497 | 0.577 | yes |
| 2 | Recall at least 0.580, F1 at least 0.485 | 0.459, 0.465 | no |
| 3 | Longer cards: recall inside the cut at least 0.632, precision at least 0.441 | 0.475, 0.553 | no |
| 4 | Shorter cards: precision at least 0.525, recall at least 0.718 | 0.604, 0.605 | no |
| 5 | Mean share at most 0.473 | 0.303 | yes |
| 6 | At most 7 cards 20 points above the coach, at most 3 of them longer | 1, 1 longer | yes |
| 7 | No cut with every word underlined, and no card lost | 0, 0 | yes |

Target, not a condition: recall inside longer cuts 0.682: not met
Ordinary figures: precision 0.581, recall 0.413, F1 0.451; longer, inside the cut 0.407, precision 0.555; shorter, precision 0.610, recall 0.571
20 points above the coach: pf-010
```

**The range over the three samples,** each sample read alone:

| | Today | Sonnet 5.6 | Sonnet 5.5 |
|---|---|---|---|
| **Listed sentences left out** | | | |
| Precision | 0.475 to 0.479 | 0.523 to 0.534 | 0.544 to 0.601 |
| Recall | 0.581 to 0.620 | 0.498 to 0.503 | 0.433 to 0.474 |
| F1 | 0.471 to 0.494 | 0.466 to 0.472 | 0.435 to 0.482 |
| Longer cards, recall inside the cut | 0.599 to 0.695 | 0.477 to 0.585 | 0.451 to 0.520 |
| Longer cards, precision | 0.453 to 0.469 | 0.477 to 0.516 | 0.513 to 0.582 |
| Shorter cards, precision | 0.489 to 0.499 | 0.554 to 0.572 | 0.578 to 0.622 |
| Shorter cards, recall | 0.754 to 0.796 | 0.644 to 0.658 | 0.576 to 0.629 |
| **Ordinary figures** | | | |
| Precision | 0.481 to 0.482 | 0.522 to 0.535 | 0.551 to 0.608 |
| Recall | 0.542 to 0.584 | 0.441 to 0.445 | 0.397 to 0.426 |
| F1 | 0.466 to 0.491 | 0.452 to 0.452 | 0.428 to 0.467 |
| Longer cards, recall inside the cut | 0.531 to 0.604 | 0.424 to 0.503 | 0.388 to 0.442 |
| Longer cards, precision | 0.456 to 0.471 | 0.477 to 0.518 | 0.516 to 0.584 |
| Shorter cards, precision | 0.494 to 0.507 | 0.554 to 0.571 | 0.588 to 0.634 |
| Shorter cards, recall | 0.733 to 0.772 | 0.587 to 0.596 | 0.557 to 0.581 |
| Mean share | 0.468 to 0.477 | 0.330 to 0.364 | 0.286 to 0.320 |
| Cards 20 points above the coach | 9 to 9 | 1 to 4 | 0 to 2 |

**The paired difference from today,** ordinary figures, card by card, with its 95% range (`scripts/compare_card_span_reports.py`):

| | Sonnet 5.6 | Sonnet 5.5 |
|---|---|---|
| Precision | +0.047 (+0.014 to +0.081) | +0.100 (+0.048 to +0.154) |
| Recall | -0.119 (-0.165 to -0.074) | -0.148 (-0.197 to -0.101) |
| F1 | -0.028 (-0.062 to +0.006) | -0.028 (-0.071 to +0.015) |

A miss does not prove that the wording is no better. It says this version did not meet this rule on these 27 cards.

## What changed

Counts from saved answers. **A sentence counts as marked when at least two of three samples mark it.** The cuts are the same in all three columns.

### Heavy underlining

| | Today | Sonnet 5.6 | Sonnet 5.5 |
|---|---|---|---|
| Mean share (the coach's is 0.342) | 0.473 | 0.348 | 0.303 |
| Mean share before the whole-sentence step | 0.383 | 0.348 | 0.288 |
| Touched sentences marked only as a phrase | 293 of 578 (51%) | 1 of 378 (0.3%) | 26 of 322 (8%) |
| Cards at 56% or more | 9 | 2 | 1 |
| Cards 20 points above the coach | 9 | 2: `ld-009`, `pf-010` | 1: `pf-010` |
| Highest single answer | 88%, `pf-010` sample 4 | 88%, `ld-009` sample 4 | 87%, `ld-009` sample 4 |

Today's nine are `ld-003`, `ld-009`, `pf-008`, `pf-010`, `pf-026`, `pf-027`, `pf-033`, `policy-003` and `policy-019`.

### Sentences dropped

Of the 192 sentences today's version marks, 97 on longer cards and 95 on shorter ones:

| | Sonnet 5.6, longer | Sonnet 5.6, shorter | Sonnet 5.5, longer | Sonnet 5.5, shorter |
|---|---|---|---|---|
| Bare in the coach's card: rightly dropped | 16 of 36 | 21 of 36 | 24 of 36 | 26 of 36 |
| The coach's, on the list: rightly dropped | 2 of 2 | 3 of 3 | 1 of 2 | 1 of 3 |
| The coach's, on the unsure list | 1 of 2 | 2 of 4 | 2 of 2 | 2 of 4 |
| The coach's, on neither: **wrongly dropped** | 16 of 57 | 10 of 52 | 21 of 57 | 15 of 52 |
| All dropped | 35 of 97 | 36 of 95 | 48 of 97 | 44 of 95 |

Sonnet 5.6 drops 51% of the bare sentences and 24% of the coach's on neither list. Sonnet 5.5 drops 69% and 33%.

### The wrongly dropped sentences, by kind

This is my own reading, one pass, not checked by anyone else. There are 42 different sentences, and both arms drop 20 of them.

| Kind | Sonnet 5.6 (longer, shorter) | Coach underlined only part | Sonnet 5.5 (longer, shorter) | Coach underlined only part |
|---|---|---|---|---|
| Claim | 2 (0, 2) | 2 | 1 (0, 1) | 1 |
| Warrant that gives a different reason | 4 (4, 0) | 4 | 12 (6, 6) | 11 |
| Warrant for a reason still marked elsewhere | 9 (6, 3) | 7 | 9 (7, 2) | 7 |
| Internal link | 3 (2, 1) | 1 | 4 (3, 1) | 2 |
| Impact | 0 | 0 | 0 | 0 |
| Setup or qualifier | 7 (3, 4) | 7 | 9 (4, 5) | 7 |
| Off the tag | 1 (1, 0) | 1 | 1 (1, 0) | 1 |
| All | 26 (16, 10) | 22 | 36 (21, 15) | 29 |

The 9 warrants whose reason is still marked elsewhere may be right to drop by the coach's rule. They were not on the committed list, so they count against the arm here and in the rule.

### Sentences gained

* **Sonnet 5.6 gains none,** right or wrong, on either group.
* **Sonnet 5.5 gains 6.** Five are the coach's: 4 on longer cards, one of them on the unsure list, and 1 on a shorter card. One, on a longer card, is wrong.
* Today's version misses 70 of the coach's sentences inside longer cuts and 24 inside shorter ones, listed and unsure ones included.

### Thin marks

| | Today | Sonnet 5.6 | Sonnet 5.5 |
|---|---|---|---|
| Cards with a mean share under 0.15 | 0 | 0 | 3: `ld-016`, `ld-023`, `policy-015` |
| Single answers under 0.15, of 81 | 1 | 2 | 7 |
| Cards with no sentence marked that states the claim | 1: `pf-010` | 2: `pf-010`, `policy-015` | 2: `pf-010`, `policy-015` |
| Cards with no warrant marked | 0 | 0 | 0 |

The coach's own share of `ld-023`'s cut is 0.10, so a thin mark is right there. The last two rows are my own reading. `pf-010` has the tag fault noted under Follow-up work.

### The coach's read-aloud stretches

Read-text completeness falls from 0.658 to 0.542 on Sonnet 5.6 and 0.491 on Sonnet 5.5. The coach reads 402 stretches aloud on these cards. This passes or fails nothing.

| | Sonnet 5.6 | Sonnet 5.5 |
|---|---|---|
| Stretches covered today and not by the arm | 61 of 265 | 81 of 265 |
| In a wrongly dropped sentence | 43 | 64 |
| In a sentence on the list | 10 | 5 |
| In a sentence on the unsure list | 8 | 12 |
| Stretches newly covered | 0 | 8 |

### Sonnet 5.5 on both wordings

The same cuts, in all 51 answers, on the 17 cards that have saved 2.2.0 answers. Both columns are after the whole-sentence step, on the ordinary figures.

| | 2.2.0 | 2.3.0 |
|---|---|---|
| Precision | 0.503 | 0.565 |
| Recall | 0.552 | 0.393 |
| F1 | 0.491 | 0.431 |
| Recall inside the cut | 0.661 | 0.478 |
| Mean share | 0.440 | 0.300 |
| Mean share before the step | 0.361 | 0.286 |
| Cards at 56% or more | 3 | 1 |
| Cards 20 points above the coach | 4 | 1 |

So the wording does it on the same model as well. It is not only the move from Sonnet 5.6 to 5.5.

## What the next wording should learn

2.3.0 changed all of these lines at once, so each is a likely cause and not a proven one. A sentence can fit more than one line. The counts are of wrongly dropped sentences, Sonnet 5.6 then Sonnet 5.5.

| Line | What it could explain | How many |
|---|---|---|
| "Leave unmarked the sentences that set up, introduce or qualify" | Setup and qualifiers | 7, 9 |
| "Underline one only when all of it is worth underlining" | Sentences the coach underlined only in part | 22 of 26, 29 of 36 |
| "Underline the clearer one" | A claim, or a reason, that another marked sentence gives | 11, 10 |
| "Underline the best one for each reason" | A warrant whose reason is still marked; if read too strictly, also a different reason or an internal link | 9, 9; then 7, 16 more |
| The loss of "around half" | Any kind, and best the reasons and links no line asks to drop | 7, 16 |

* **The coach marks setup too.** That line does what it says, and it costs 7 and 9 of the coach's sentences.
* **"All of it" is not singled out by the counts.** The coach underlined only part of 85% of the sentences Sonnet 5.6 wrongly drops, and also of 87% of those it keeps.
* **Telling the model about whole sentences probably did the most.** Today's model marks 0.383 of the cut and the step adds 0.090. Told of the step, Sonnet 5.6 spends about the same share, 0.348, on whole sentences, and so on a third fewer of them. Today marks 17 of its 26 wrongly dropped sentences only as a phrase, against 42 of the 83 it keeps.
* **"Best one for each reason" works in part.** All 5 listed sentences go on Sonnet 5.6. But on Sonnet 5.5, 12 dropped warrants gave a reason that nothing else marked gives.

**Recommendation: no further wording round.**

* **Two rewordings have now traded recall for precision** and left F1 level or lower: 2.0.0 to 2.2.0, and 2.2.0 to 2.3.0.
* **A milder 2.3.0 would probably miss too.** If scores move in a straight line between the two versions, Sonnet 5.6 gains the 0.020 of precision only after losing 0.039 of recall, and the rule allows 0.020. Sonnet 5.5 loses 0.028.
* **No wording has reached the missed sentences on longer cards.** Together the two arms found 4 of 70.

## The count of further findings

The coach's answer of 2026-12-26: "I would only underline the best one, unless they're all different warrants for the same claim." Some golden labels underline several findings for one reason, so I read all 274 sentences the coach underlined on the 27 dev cards, with the tag, and listed each that only gives a further study, number or example for a reason another underlined sentence gives better.

* **The list has 28 sentences on 13 cards,** in [`further_findings.json`](../../tests/evals/card_spans/further_findings.json), by case id and sentence number. It is one reading and not a label. No golden label or fixture changed.
* **18 more were unsure.** They are kept apart in the same file and count for nothing. Restatements are not findings, so none is listed.
* **It was committed before the comparison** (`3ade9e1`), and made from the coach's marks alone. It was not fully blind: I had read the missed sentences of the 14 longer cards for the proposal.

| Coach's sentences inside the cut | On the list | Share |
|---|---|---|
| Missed warrants, longer cards | **11 of 27** | 41% |
| Missed claims and impacts, longer cards | 1 of 12 | 8% |
| Marked by the tool today, longer cards | 8 of 184 | 4% |
| Marked by the tool today, shorter cards | 9 of 181 | 5% |

* The marked rows count each sentence once a sample. Of the 120 sentences marked in at least two of three samples, 5 are on the list.
* **So 11 of the 27 pass the PM's mark of 7, and the marked ones stay under a tenth.** The unsure list holds 4 more of the 27.
* **What it changes:** with the listed sentences left out, today's recall inside longer cuts is 0.632 and not 0.562. The gap to shorter cards falls from 0.20 to 0.16.

## Proposal

**The PM approved this on 2026-12-26 with changes.** They are written into the sections they touch: the wording (3), the pass rule (4), the real cards (5) and the tag check (6). The answers are under [Questions for the PM](#questions-for-the-pm).

### How to read the figures

* **Golden cards:** the 27 dev cards of golden set version 3, three saved samples each (4 to 6), replayed from `t39-golden-3/dev-state`. This is today's pair: `card.markup` 2.2.0 on Sonnet 5.6 at medium, with whole sentences and the second question on. Selection is dev's too.
* **Share** is the underlined part of the cut. **20 points above** means the tool's share is at least 0.20 over the coach's share of the same cut, averaged over three samples.
* **Real cards:** the coach's 40 cuts of 2026-12-26. Case 1 to 15 are the heavy ones, in the order the PM listed them.
* **The corrected copies are a reviewer's work, and the coach has not marked them.** They show what may be wrong. They are not a label or a score.
* **Kinds of sentence** are my own reading, one pass, not checked by anyone else.

### Today's baseline

| | Precision | Recall | Recall inside the cut | F1 | Share | Coach's share | At 56% or more | 20 points above |
|---|---|---|---|---|---|---|---|---|
| All 27 | 0.481 | 0.561 | 0.660 | 0.480 | 0.473 | 0.342 | 9 | 9 |
| Shorter 13 | 0.502 | 0.747 | 0.765 | 0.585 | 0.532 | 0.352 | 7 | 6 |
| Longer 14 | 0.462 | 0.388 | 0.562 | 0.382 | 0.418 | 0.334 | 2 | 3 |
| All 27, before the step | 0.540 | 0.505 | 0.596 | 0.484 | 0.383 | 0.342 | 1 | 3 |

* Longer means the coach's own cut has 412 words or more.
* The nine cards 20 points above are `pf-010`, `pf-033`, `policy-019`, `pf-026`, `ld-009`, `pf-008`, `ld-003`, `policy-003` and `pf-027`. The count is nine in each sample taken alone as well.
* No card averages over 75%. The highest single answer is 88% (`pf-010`, sample 4).

**Cuts with every word underlined, by version.** The counts out of 90 are the committed ones, dev and held-out together:

| Version and model | Whole cuts | Which |
|---|---|---|
| 2.0.0, Sonnet 4.6, dev's cuts on golden set version 2 | 1 of 90 | `pf-010`, sample 4 |
| 2.0.0, Sonnet 4.6, the cuts of `card.select` 1.1.1 (not in use) | 1 known | `pf-022` |
| 2.2.0, Sonnet 4.6 (not in use) | 1 known | `ld-009`, sample 4 |
| 2.2.0, Sonnet 5.6, on version 2 | 0 of 90 as answered, 1 after the step | `ld-009`, sample 4 |
| 2.2.0, Sonnet 5.6, on version 3 (today's pair) | 0 of 81 | `ld-009` sample 4 would be whole after the step. The check leaves the step off, at 67% |
| 2.0.0, Sonnet 4.6, prod's own cuts, sample 1 on version 3 | 2 dev cards | `ld-013`, `policy-015` |

### The real cards

**What the records show.** All 40 say `card.markup` 2.2.0 on Sonnet 5.6 at medium. **Whole sentences were on:** every underline in every file starts and ends on a sentence edge, and dev took 2.2.0 and the step in the same commit. The cards do not say whether the second question was in that build. It would have asked about none of them.

**Model or step?** The record can't show it for these cards. It keeps the underlining after the step, and no raw answer. Two things are certain. The step never touches a sentence the model left alone, so every choice of sentence is the model's. And at least 18% of the heavy cards' text was marked by the model itself, out of 64% underlined. The golden cards give the split instead (section 1).

**The 15 against the corrected copies.** Only words that both copies hold are compared: 3,310 of the 15 cards' 4,982 words.

| Case | Words | Share of the card | Words compared | Tool, on those | Corrected, on those | Whole sentences the corrected copy leaves bare |
|---|---|---|---|---|---|---|
| 1 | 541 | 70% | 294 | 78% | 45% | 1 setup, 1 support |
| 2 | 178 | 53% | 178 | 55% | 39% | 1 against the tag, 1 repeat |
| 3 | 80 | 83% | 80 | 84% | 31% | 1 support |
| 4 | 260 | 74% | 216 | 84% | 40% | 2 repeats |
| 5 | 241 | 63% | 145 | 80% | 39% | 1 setup |
| 6 | 358 | 62% | 355 | 64% | 34% | 3 repeats |
| 7 | 364 | 51% | 106 | 83% | 45% | 1 setup |
| 8 | 399 | 56% | 304 | 75% | 30% | 3 setup, 1 support |
| 9 | 259 | 69% | 259 | 69% | 41% | 1 setup, 3 support |
| 10 | 780 | 52% | 272 | 97% | 36% | 1 support, 1 repeat |
| 11 | 242 | 71% | 238 | 71% | 44% | 1 setup, 2 support |
| 12 | 482 | 67% | 251 | 64% | 60% | none |
| 13 | 73 | 68% | 42 | 40% | 21% | 1 support |
| 14 | 340 | 71% | 287 | 82% | 27% | 2 second examples, 1 repeat |
| 15 | 385 | 56% | 283 | 80% | 51% | none |

* Cases 12 and 15 became two cards, so a word counts as underlined if either copy underlines it. Case 13's corrected copy holds mostly other text, so its row is not reliable.
* 12 of the 15, and 12 of the other 25, are at least 20 points above the corrected copy on the shared words. So the fault is not only in the 15.
* On the 25, 5,609 of 29,090 words are held by both.

**What is underlined that the corrected copy leaves bare:**

| Kind | The 15 | The other 25 | Golden dev cards, against the coach |
|---|---|---|---|
| Setup | 8 | 10 | 8 |
| The opposing view | 0 | 0 | 0 |
| A second example of the same point | 2 | 7 | 15 |
| A repeat of the claim | 8 | 9 | 7 |
| Text off the tag | 0 | 0 | 9 |
| Text against the tag | 1 | 0 | 2 |
| Supports the tag, but the card does without it (a kind I added) | 10 | 9 | 31 |
| **Sentences** | **29** | **35** | **72** |

* The golden column counts sentences underlined in at least two of three samples that the coach left bare. The two against the tag are on `policy-003` and `policy-011`. The nine off the tag are on `ld-020`, `pf-008`, `ld-003`, `pf-010` and `ld-023`.
* On the 15, whole bare sentences make 58% of the extra words. The other 42% are trims inside sentences that both copies underline.

**Are short cuts the heavy ones? Yes, on both sets.**

| Words in the cut | Real cards | Mean share | Over half | Golden answers | Mean share | Coach's share |
|---|---|---|---|---|---|---|
| Under 250 | 7 | 0.57 | 5 | 22 | 0.53 | 0.39 |
| 250 to 399 | 10 | 0.55 | 7 | 20 | 0.57 | 0.39 |
| 400 to 599 | 10 | 0.45 | 2 | 25 | 0.40 | 0.27 |
| 600 or more | 13 | 0.31 | 1 | 14 | 0.37 | 0.33 |

A high share is not always wrong on a short cut. On golden cuts under 250 words the coach's own share runs from 7% to 56%. The worst band is 250 to 399 words, where the tool is 18 points above the coach.

### 1. The cause, in the order the counts support

1. **The model picks too many sentences.** On golden cards 72% of the extra underlining is there before the step. The prompt already says to leave setup and repeats bare, but its test looks at one sentence at a time: "would the card prove its tag less well without it?" In a short cut nearly every sentence passes alone. Nothing asks the model to compare two sentences that do the same job. That fits the kinds above: extra support, second examples and repeats are 53 of the 72 golden sentences.
2. **The step turns a light mark into a full one.** Half of the sentences the model touches (51%) are marked only as a phrase. The step takes the mean share from 0.383 to 0.473 and the cards 20 points above from 3 to 9. Of what it adds, 26% is the coach's. The prompt asks for phrases "when only part of a sentence carries the argument", and never says that code will underline the whole sentence.
3. **The guide of "around half" may add to it.** It is one figure for all lengths, and the coach's mean is 0.34. I have no count that shows this, so it comes last.

The opposing view is not a cause. Text off or against the tag is rare, and part of it is a tag fault: the tool's tag on `pf-010` says the opposite of what was asked for.

### 2. Longer cards

**Where the gap comes from.** Recall is 0.39 on longer cards and 0.75 on shorter ones, a gap of 0.36. About 0.16 of that is the cut, because the tool's cut holds 72% of the coach's underlining on longer cards and 97% on shorter ones. About 0.20 is `card.markup`.

**How much is the grouping?** The gap is not chance: random groups of the same size give at most 0.12. But it belongs to cards the *coach* cut long. Grouped by the length of the *tool's* cut, recall inside the cut is 0.67 and 0.65, a gap of 1 point. So the model does not do worse because its input is long, and it cannot see from the cut which cards these are.

**It does not tire.** Across the 14 longer cards, recall in the first, middle and last third of the cut is 0.53, 0.48 and 0.59. In cuts of 400 words or more it is 0.62, 0.48 and 0.66. The middle is the weak part.

**What is missed.** These are the coach's sentences inside the cut that at least two of three samples leave bare.

| Card | Words, coach's cut / tool's | Recall inside the cut | Missed | First / middle / last third | What they are |
|---|---|---|---|---|---|
| `ld-016` | 876 / 808 | 0.55 | 11 | 5 / 4 / 2 | 6 warrant, 4 setup, 1 claim |
| `pf-024` | 1,215 / 579 | 0.42 | 11 | 6 / 1 / 4 | 5 warrant, 3 setup, 1 claim, 1 impact, 1 the tag does not claim |
| `pf-004` | 626 / 663 | 0.53 | 9 | 4 / 2 / 3 | 5 setup, 2 warrant, 2 impact |
| `ld-024` | 581 / 664 | 0.47 | 8 | 3 / 4 / 1 | 4 warrant, 2 impact, 1 claim, 1 the tag does not claim |
| `policy-021` | 415 / 456 | 0.49 | 5 | 1 / 4 / 0 | 4 the tag does not claim, 1 warrant |
| `ld-006` | 622 / 381 | 0.59 | 4 | 3 / 1 / 0 | 3 warrant, 1 impact |
| `ld-021` | 1,053 / 303 | 0.54 | 4 | 0 / 2 / 2 | 1 claim, 1 warrant, 1 setup, 1 the tag does not claim |
| `ld-020` | 485 / 172 | 0.57 | 3 | 2 / 0 / 1 | 2 warrant, 1 claim |
| `pf-008` | 761 / 314 | 0.81 | 3 | 3 / 0 / 0 | 2 the tag does not claim, 1 setup |
| `ld-017` | 2,437 / 218 | 0.77 | 3 | 0 / 2 / 1 | 3 setup |
| `policy-014` | 412 / 220 | 0.52 | 2 | 1 / 0 / 1 | 1 setup, 1 impact |
| `ld-023` | 691 / 563 | 0.49 | 2 | 1 / 1 / 0 | 2 warrant |
| `pf-010` | 493 / 232 | 0.33 | 1 | 1 / 0 / 0 | 1 warrant |
| `policy-003` | 498 / 674 | 0.77 | 1 | 0 / 1 / 0 | 1 setup |
| **All** | | | **67** | **30 / 22 / 15** | **27 warrant, 19 setup, 9 the tag does not claim, 7 impact, 5 claim** |

* **The likely cause for the 39 claim, warrant and impact sentences:** many are further evidence for a point the model has already marked once.
* **The other 28 should not be chased.** Doing so would bring back the setup that the real cards suffer from.
* **The two sources disagree.** On long golden cards the coach underlines further evidence. The reviewer's corrected copies drop it. So the new wording has to separate *different* evidence, which stays, from the same point said again, which goes. Question 5 asks the coach.

### 3. The ways to fix it

**What each model does today, on the same cuts** (17 dev cards whose need has not changed, three samples each):

| Version, model, step | Precision | Recall | Share | At 56% or more | 20 points above |
|---|---|---|---|---|---|
| 2.0.0, Sonnet 4.6, no step | 0.441 | 0.629 | 0.558 | 7 | 11 |
| 2.2.0, Sonnet 4.6, no step | 0.469 | 0.591 | 0.500 | 5 | 9 |
| 2.2.0, Sonnet 4.6, step | 0.462 | 0.594 | 0.511 | 7 | 10 |
| 2.2.0, Sonnet 5.5 medium, no step | 0.555 | 0.494 | 0.361 | 0 | 2 |
| 2.2.0, Sonnet 5.5 medium, step | 0.503 | 0.552 | 0.440 | 3 | 4 |
| 2.2.0, Sonnet 5.6 medium, no step | 0.520 | 0.526 | 0.398 | 1 | 3 |
| 2.2.0, Sonnet 5.6 medium, step (dev) | 0.479 | 0.580 | 0.477 | 5 | 7 |

Sonnet 5.5 chooses more and finds a little less. The difference in each score is inside the noise: precision +0.024 (-0.006 to +0.054), recall -0.028 (-0.079 to +0.019).

**Cost today, from the usage log:** 2.2.0 on Sonnet 5.6 is $0.032 and 12.8 seconds a card. On Sonnet 5.5 it is $0.017 and 4.7 seconds, and on Sonnet 4.6 $0.024 and 5.5 seconds. Prod's 2.0.0 on Sonnet 4.6 is $0.030 and 6.8 seconds.

The added costs below are my estimates from token prices, not measurements.

| Way | Added on Sonnet 5.6 | Added on Sonnet 4.6 | For | Against |
|---|---|---|---|---|
| **New wording** | under $0.001, no time | under $0.001, no time | Reaches causes 1 and 2 | Wording alone has moved this only a little before |
| Two invented worked examples | about $0.003, under 1 s | about $0.004, under 1 s | Can show a choice between two sentences | Examples failed on shorter cards in `card.select` (v1-e09-t19). A second change at once hides which one worked |
| A long cut in parts | about $0.01, 0 to 6 s | about $0.01, 0 to 3 s | A closer read of the middle | Short texts are underlined more heavily, and no part sees the whole argument. The gap does not follow input length |
| **Sonnet 5.5 medium** | saves $0.015 and 8 s | not on this route today | 4 cards 20 points above against 7 | Recall may drop |
| Step off, or on only for long phrases | nothing | nothing | Replayed: 3 cards 20 points above | Recall falls to about 0.51, and to about 0.50 inside longer cuts |

Asking the second question at a lower share, such as 56%, is not offered. It would make the amount a limit.

**Ruled: one wording, two models.** `card.markup` 2.3.0 starts from 2.2.0 and changes only "How much to mark". It says, in the prompt's own style:

* Every sentence you name is underlined whole, so choose sentences. Name one only if all of it is worth underlining.
* When two sentences do the same job, underline the clearer one and leave the other bare.
* When several sentences give a finding, study, number or example for the same reason, underline the best one and leave the others bare.
* When they give different reasons for the claim, underline the best one for each reason.
* Leave bare the sentences that set up, introduce or qualify, even next to a marked one.
* Read the middle of a long cut as closely as its ends. The line adds that this is no reason to underline more.
* The "around half" line goes, with no other figure in its place.

The highlight lines, the labels and the answer format stay as they are. **2.3.0 is only true where the step is on,** so it may not be pinned anywhere the step is off.

### 4. The pass rule

**Final, 2026-12-26, before any recording.** It is read once, on the 27 dev cards averaged over three samples, after the second question and the step. An arm passes only if all seven hold. [`sentence_choice_rule.py`](../../tests/evals/card_spans/sentence_choice_rule.py) holds the numbers and reads the result.

| | Condition | Limit | Today | Today, ordinary figures |
|---|---|---|---|---|
| 1 | Precision | at least **0.497** | 0.477 | 0.481 |
| 2 | Recall | at least **0.580** | 0.600 | 0.561 |
| 2 | F1 | at least **0.485** | 0.485 | 0.480 |
| 3 | Longer 14: recall inside the cut | at least **0.632** | 0.632 | 0.562 |
| 3 | Longer 14: precision | at least **0.441** | 0.461 | 0.462 |
| 4 | Shorter 13: precision | at least **0.525** | 0.495 | 0.502 |
| 4 | Shorter 13: recall | at least **0.718** | 0.768 | 0.747 |
| 5 | Mean share | at most **0.473** | as ordinary | 0.473 |
| 6 | Cards 20 points above the coach | at most **7**, at most **3** of them longer | as ordinary | 9, 3 longer |
| 7 | Cuts with every word underlined, and cards lost | **0** and **0** | as ordinary | 0 and 0 |

* **Conditions 1 to 4 leave the 28 listed sentences out of both sides.** They count neither for nor against a version. Conditions 5 to 7 use the ordinary figures.
* **A figure is rounded to three decimals** and then held against its limit.
* **Target, not a condition:** recall inside longer cuts of 0.682, which is 0.050 more than today. If a version passes without it, the fault on longer cards stays open and the report says so.
* **Nothing limits a card.** The conditions score a version. No code refuses, shortens or strips a card because of its underlining.

**The made-up answers, on the final rule.** Each takes today's saved answers and changes which sentences are marked. A "wrong" sentence is one the coach left wholly bare. The random ones were drawn 1,000 times.

| Made-up answers | Passed | Fails |
|---|---|---|
| Today's pair | no | 1, 4, 6 |
| Every word underlined | no | all seven |
| Step off | no | 2, 3 |
| A tenth of the bare sentences added at random | 0 of 1,000 | 1, 4, 5 and 6 every time |
| A fifth added | 0 of 1,000 | 1, 3, 4, 5 and 6 every time |
| A tenth of the marked sentences dropped at random | 0 of 1,000 | 2 and 3 every time |
| A fifth dropped | 0 of 1,000 | 2, 3 and 4 every time |
| **Only the listed sentences dropped** | no | 1, 4, 6 |
| **The listed ones and a third of the wrong ones dropped** | 1,000 of 1,000 | |
| A third of the wrong ones dropped, nothing new found | 997 of 1,000 | 6 |
| A quarter of the wrong ones dropped, nothing new found | 921 of 1,000 | 4, 6 |
| A quarter dropped, a tenth of the missed ones found | 748 of 1,000 | mostly 6 |
| A third dropped, 15% found | 867 of 1,000 | 6 |
| A third dropped, a quarter found | 581 of 1,000 | mostly 6, then 5 |
| Half dropped, 15% found | 993 of 1,000 | 6 |

* **All the versions that must fail still fail.** Nothing was adjusted.
* **Dropping only the listed sentences earns nothing,** because they are left out of both sides. It takes the share to 0.463 and the cards 20 points above to 8.
* **The rule fits the coach's answer.** A version that marked exactly the coach's own sentences would fail 5 and 6 after the step, at a share of 0.498 with 8 cards. The same version without the listed ones passes, at 0.462 with 4.
* In the random rows a cut that came out whole kept today's answer, as the second question is there to do.

**What a miss would mean.** It does not prove that the wording is no better. By the PM's simulation on the ordinary figures, an unchanged version passes one arm about 1 to 2 times in 1,000, and a version as good as the target about nine times in ten. That covers chance between samples only, and not whether 27 cards stand for all cards.

* **If both arms pass,** take the one with fewer cards 20 points above, then the higher recall inside longer cuts, then the cheaper.
* **The Sonnet 5.5 arm changes the wording and the model at once.** A pass there is not credited to the wording alone. It is shown beside the saved 2.2.0 answers on Sonnet 5.5, for the 17 cards that have them.
* **If neither passes,** dev stays as it is. Another round needs a new ruling.
* The report also gives cards at 56% or more, sentences off or against the tag, repairs, and each score's 95% range. None of these passes or fails an arm. Neither does any highlight score.

**Held-out, for the best arm only, on a later ruling.** Thirteen cards are too few to hold two groups apart. So it must clear the promotion gate as it stands, and against dev's state on the same cuts: precision not lower, recall at most 0.03 lower, no more cards 20 points above, and no whole cut. Longer and shorter cards are reported apart.

### 5. Reading the real cards

* **Ten cards, chosen by the PM by a fixed rule.** The coach marks them only if an arm passes on dev. The list stays outside the repository.
* **The coach sees the cut and its tag with no underlining,** and marks each sentence as needed or not. The coach does not see the tool's marks or the corrected copy first.
* **Time:** about 45 to 60 minutes. This is my estimate at five minutes a card.
* **It stays on this Mac,** beside the cuts and outside the repository. The report gives counts only.
* **It is read beside the golden score.** It cannot pass or fail a version. If it disagrees with the golden result, the report says so and the PM decides.
* The winning arm marks up the same ten cuts once: about $0.36. I have not checked that an existing command can mark up a saved cut again. If none can, a small script outside the repository is part of the build.

### 6. The second question and the tag check

* **v1-e09-t58's second question stays as it is.** It sends the first request again with one paragraph added, so it works with any version. A new version needs one entry in the sentence-rule table in `card_selection.py`, and a test that a whole cut from 2.3.0 is asked again. Today's pair never needed it in 81 answers.
* **v1-e09-t60 no longer touches this.** The PM cut it down to a note beside the card, so no tag changes before `card.markup` reads it.

### 7. The students' measurement (v1-e09-t63)

**v1-e09-t63 does not wait.** It measures dev's state as it is. This version follows through the same gate.

* **Order:** this task's dev arms can be recorded at any time. Its held-out run comes after v1-e09-t63's, because v1-e09-t63 makes dev's held-out cuts and nobody may look at them first.
* **If 2.3.0 is adopted later, measured again:** the markup of all 27 dev and 13 held-out cards, on the same cuts, and the gate's report and pin. Selection is not recorded again.
* **Prod and students' web cuts** use Sonnet 4.6 on Bedrock. 2.2.0 with the step still leaves 10 of 17 cards 20 points above there, so better wording alone looks weak on that model. The likely gain comes with v1-e09-t63's move to the newer models. If they stay on Sonnet 4.6, they need the step turned on and their own three samples, about $2.00 for dev cards.

**Cards left with no underlining on Sonnet 4.6.** I would not add a third try or keep part of an answer.

* **The answers were not cut short.** The longest used 2,482 of 16,384 tokens. They were refused for breaking a rule.
* **How often:** in the usage log, 36 of 239 answers from 2.0.0 on Sonnet 4.6 were followed by a repair, against 2 of 60 for 2.2.0 on the same model and 1 of 166 for 2.2.0 on Sonnet 5.6.
* **Why:** I replayed seven repairs. Three had overlapping spans, two copied source words into the rationale, one highlighted words it had not underlined, and one named a word number that was not shown.
* **Cards lost:** one in 90 in v1-e09-t45's samples, and none in three samples of prod's state on version 3's dev cards. The later versions already cure most of it.
* I did not find the saved answers of the coach's real card that came out bare, so its cause is not confirmed.

### 8. Recordings and caps

| Recording | Answers | Expected | Cap | Time |
|---|---|---|---|---|
| 2.3.0 on Sonnet 5.6 medium, dev, three samples | 81 | $2.60 | $3.75 ($1.25 a sample) | 17 min |
| 2.3.0 on Sonnet 5.5 medium, dev, three samples | 81 | $1.39 | $2.40 ($0.80 a sample) | 6 min |
| Best arm, held-out, three samples | 39 | $1.25 | $2.25 ($0.75 a sample) | 8 min |
| Best arm, the coach's ten cuts, once | 10 | $0.36 | $0.60 | 2 min |
| **Total** | **211** | **$5.60** | **$9.00** | **33 min** |

* Selection is replayed from saved answers, so only markup is paid for.
* The last two rows are priced at Sonnet 5.6. Times are for one call after another.
* Each cap leaves room for one answer at the full token limit, about $0.18.

**Approved so far:** the two dev rows in principle, $6.15 of caps in all. Each still needs the PM's go. The other two rows wait for a ruling on the dev result.

### Questions for the PM

All seven were answered on 2026-12-26.

1. **Which arms?** Both: 2.3.0 on Sonnet 5.6 medium and on Sonnet 5.5 medium.
2. **The pass rule?** Approved with the changes now in section 4.
3. **"Around half" leaves the prompt?** Yes, with no other figure or share in its place.
4. **The caps?** The two dev recordings only, $3.75 and $2.40.
5. **The coach's ten cards?** Only if an arm passes on dev. The coach has answered the question about several findings.
6. **Does the held-out run wait for v1-e09-t63?** Yes, and v1-e09-t63 does not wait for this.
7. **No third try and no part-answers on Sonnet 4.6?** Agreed.

## What was built

* **[`card.markup` 2.3.0](../../prompts/card/markup@2.3.0.md),** released and locked. Only the underlining lines of "How much to mark" differ from 2.2.0. "Around half" is gone, with no figure in its place. No released version changed.
* **It is refused wherever the whole-sentence step is off.** An existing check could hold this, so nothing larger was needed. `CardSelector` refuses the pair before any call, and `cut`, the web worker and the evaluation all build their cards through it. `cut` also refuses it as a configuration error that names the setting, before anything is fetched.
* **The second question works with it.** A cut that 2.3.0 underlines whole is asked about again with 2.3.0's own request and the same note.
* **The rule's reader,** [`sentence_choice_rule.py`](../../tests/evals/card_spans/sentence_choice_rule.py). On today's saved answers it gives the figures in section 4.
* **No pin, route or setting moved,** in dev or prod. 2.3.0 is a tested version that is not in use.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-next-card-markup-chooses-on-every-c` | Done | Built, recorded and read once. Neither arm passes |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal, then the PM's ruling | PASS | The PM approved it on 2026-12-26 with changes, which are in the sections above |
| ac2: a new version with tests shown failing first; the second question works with it | PASS | See the red runs below. `test_a_cut_2_3_0_underlines_whole_is_asked_about_again_in_its_own_words` passes, and the lock test passes with every earlier entry unchanged |
| ac3: the arms recorded and read once, longer and shorter cards apart, with the whole cuts | PASS | Two arms, three samples each, recorded by the operator on 2026-12-27. [The reading](#the-reading) gives longer and shorter cards apart, and 0 cuts with every word underlined in either arm. Dev has not moved |
| Plan node: `uv run pytest tests/evals/card_spans -k markup` | PASS | 348 passed in 12 s |

**Red runs, before the code:**

| Test | Failed because |
|---|---|
| The sentence-rule table, the wording and the second question (3 tests) | 2.3.0 did not exist |
| 2.3.0 with the step off, in `CardSelector` | Again with the prompt in place and no check: nothing was raised |
| 2.3.0 with the step off, in `cut` | Again with the prompt in place and no check: `cut` went on to the model. With `CardSelector`'s check alone, the error was `INTERNAL_ERROR` and did not name the setting |
| The pass rule | Six planted changes, among them a limit moved by one, the listed sentences left on one side, and a whole cut not counted. Each failed one test |

**Checks,** after `origin/dev` was merged in:

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, under `hard_stop.py 600` | PASS: 12,676 passed and 2 expected failures in 6 min 39 s, then 55 slow tests in 54 s |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | PASS: 0 errors, 24 contracts kept |
| `uv run scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py` | PASS |
| Today's saved answers through the rule's reader, before the arms were read | Reproduces the figures; fails 1, 4 and 6, as today's pair must |
| The six committed reports, with `run_card_span_eval.py --as-recorded` | Each reproduces |
| The six reports searched for the dev cards' text, tags and sources, any five words in a row, links and Mac paths | PASS: only case ids and the source type are in them |
| `card.select`'s answers for the recordings, replayed for all three samples | 27 of 27 cards found in each, so only markup is paid for |
| Both recording blocks in their two-step form, run with a stand-in for `uv` | Three samples and the success line. Each stops when money is short, when a sample fails, and when a `DEBATE_` override is set |
| `t39-golden-3/dev-state` and `t54-markup-2.3.0` after the reading | No file changed |
| A search of this report for the real cards' codes, authors and any five words in a row | PASS |

**The merge** had conflicts in two files, only in the counts and the row list that v1-e09-t63 also changed: `docs/data/card-span-committed-reports.md` and `tests/evals/card_spans/test_card_span_runner.py`. Both tasks' reports are kept, and the counts are the sums: 56 of 81 reproduce.

**Left to the pull request's CI:** 41 files, 512 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`.

## Files changed

* `prompts/card`, `prompts/prompts.lock.json`: 2.3.0 and its lock entry.
* `debate_core.application.card_selection`: 2.3.0's sentence rule, and the refusal with the step off.
* `packages/debate_cli`: the same refusal as a configuration error.
* `tests/evals/card_spans`: the list of further findings, and the pass rule with its tests.
* `packages/debate_core/tests`, `packages/debate_cli/tests`: the tests above.
* `tests/evals/baselines/card_spans`: the six replayed reports, and their pins in `test_card_span_runner.py`.
* `docs/data`: [the comparison](../data/card-span-markup-one-for-each-reason.md), and the six rows and counts in the list of committed reports.
* `docs/session-reports/`: this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 22 cases: 18 for the pass rule, 4 for 2.3.0 | 0 | about 1.5 |

## Deviations from the spec

* **`packages/debate_cli` is not in the task's packages.** One check there changed, beside its twin from v1-e09-t45. Without it `cut` still refuses, but with an internal error.
* **v1-e09-t45's folder holds only held-out material.** The order names `t45-whole-sentences` as holding its answers. By its file names, everything in it is held-out, so I listed it and opened nothing. v1-e09-t45's dev figures were made from v1-e09-t26's Sonnet 5.6 answers, which I used instead.
* **"Supports the tag, but the card does without it" is a kind I added.** Ten of the 29 bare sentences on the heavy cards fit none of the six kinds in the order.

## Decisions and assumptions

* The 27 cards are split 13 and 14 by the number of words in the coach's cut, with the longer group starting at 412.
* Shared words are matched in runs of at least three. On all 44 files in the folder, underlining read from the page matches the card's own record word for word.
* The folder also holds the four later cuts. They are left out of every count of the 40. One of them has 66% underlined, as the spec says.
* The scripts and counts that hold card text are in this session's scratch folder on this Mac, and not in the repository.

## The recordings as they were run

**Don't run these again.** Both are done.

The blocks I first wrote stopped before any call. They asked for the second question in the recording step, and a recording with saved cuts then lets the model be asked that question only. The operator ran two steps for each sample: a recording without `--mark-again-version`, then a replay with it.

The blocks below are my first ones with that one change. I did not have the operator's own text. The folders the runs left hold both steps for all six samples.

| Arm | Sample 4 | Sample 5 | Sample 6 | Total | Cap |
|---|---|---|---|---|---|
| Sonnet 5.6 | $0.74 | $0.73 | $0.72 | $2.19 | $3.75 |
| Sonnet 5.5 | $0.41 | $0.44 | $0.41 | $1.27 | $2.40 |

These are the markup calls and the one repair, priced from the saved answers' tokens. The reports' own costs are higher, $1.29 to $1.30 and $0.98 to $1.01 a sample, because they also count the saved `card.select` answers, which were not paid for again.

### Recording 1: 2.3.0 on Sonnet 5.6 medium, dev

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t54-the-next-card-markup-chooses-on-every-card
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t54-the-next-card-markup-chooses-on-every-card
T=${HOME}/.debate-intelligence/t54-markup-2.3.0
D=${HOME}/.debate-intelligence/t39-golden-3/dev-state
A=${T}/sonnet-5-6
F=${A}/routing/routing.yaml
money_left() { DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["monthly_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=float(sys.argv[1]) else "short", f"{m:.2f}")' ${1}; }
DEBATE_ENV=dev uv run --frozen debate-research usage
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif ! grep -q '^status: released' ${W}/prompts/card/markup@2.3.0.md; then
  echo "STOP: this worktree has no released card.markup 2.3.0"
else
  B=$(money_left 3.75)
  if [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 3.75 USD left today or this month [${B}]"
  else
    mkdir -p ${A}/routing
    cp ${W}/config/model_pricing.yaml ${A}/routing/model_pricing.yaml
    cp ${W}/config/model_routing.dev.yaml ${F}
    DONE=0
    for N in 4 5 6; do
      S=${A}/sample-${N}
      C=${T}/cuts-sample-${N}
      if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-6|    effort: medium')" != 2 ]; then
        echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-6 at effort medium"; break
      fi
      B=$(money_left 1.25)
      if [ "${B%% *}" != ok ]; then
        echo "STOP before sample ${N}: dev has under 1.25 USD left today or this month [${B}]"; break
      fi
      echo "== sonnet-5-6 sample ${N}: ${B#* } USD left"
      mkdir -p ${C}/complex_reasoning
      cp -R ${D}/sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
      P=(); [ -d ${S}/cassettes/complex_reasoning ] && P=(--reuse ${S}/cassettes)
      R=(uv run --frozen scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.3.0 --whole-sentences --sample ${N} --routing-file ${F} --cassettes ${S}/cassettes --detail ${A}/detail)
      if "${R[@]}" --model-mode record --max-cost 1.25 "${P[@]}" --reuse ${C} && "${R[@]}" --mark-again-version 1.0.0 --reports ${S}/reports; then
        uv run --frozen python -m tests.evals.card_spans.markup_first_answers ${S}
        DONE=${N}
      else
        echo "STOP: sample ${N} failed; no later sample was run. Paste everything above"; break
      fi
    done
    [ ${DONE} = 6 ] && echo "SUCCESS: all three samples of card.markup 2.3.0 on claude-sonnet-5-6 are recorded"
  fi
fi
```

### Recording 2: 2.3.0 on Sonnet 5.5 medium, dev

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t54-the-next-card-markup-chooses-on-every-card
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t54-the-next-card-markup-chooses-on-every-card
T=${HOME}/.debate-intelligence/t54-markup-2.3.0
D=${HOME}/.debate-intelligence/t39-golden-3/dev-state
A=${T}/sonnet-5-5
F=${A}/routing/routing.yaml
money_left() { DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["monthly_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=float(sys.argv[1]) else "short", f"{m:.2f}")' ${1}; }
DEBATE_ENV=dev uv run --frozen debate-research usage
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif ! grep -q '^status: released' ${W}/prompts/card/markup@2.3.0.md; then
  echo "STOP: this worktree has no released card.markup 2.3.0"
else
  B=$(money_left 2.40)
  if [ "${B%% *}" != ok ]; then
    echo "STOP: dev has under 2.40 USD left today or this month [${B}]"
  else
    mkdir -p ${A}/routing
    cp ${W}/config/model_pricing.yaml ${A}/routing/model_pricing.yaml
    sed 's/model_id: claude-sonnet-5-6$/model_id: claude-sonnet-5-5/' ${W}/config/model_routing.dev.yaml > ${F}
    DONE=0
    for N in 4 5 6; do
      S=${A}/sample-${N}
      C=${T}/cuts-sample-${N}
      if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-5|    effort: medium')" != 2 ]; then
        echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-5 at effort medium"; break
      fi
      B=$(money_left 0.80)
      if [ "${B%% *}" != ok ]; then
        echo "STOP before sample ${N}: dev has under 0.80 USD left today or this month [${B}]"; break
      fi
      echo "== sonnet-5-5 sample ${N}: ${B#* } USD left"
      mkdir -p ${C}/complex_reasoning
      cp -R ${D}/sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
      P=(); [ -d ${S}/cassettes/complex_reasoning ] && P=(--reuse ${S}/cassettes)
      R=(uv run --frozen scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.3.0 --whole-sentences --sample ${N} --routing-file ${F} --cassettes ${S}/cassettes --detail ${A}/detail)
      if "${R[@]}" --model-mode record --max-cost 0.80 "${P[@]}" --reuse ${C} && "${R[@]}" --mark-again-version 1.0.0 --reports ${S}/reports; then
        uv run --frozen python -m tests.evals.card_spans.markup_first_answers ${S}
        DONE=${N}
      else
        echo "STOP: sample ${N} failed; no later sample was run. Paste everything above"; break
      fi
    done
    [ ${DONE} = 6 ] && echo "SUCCESS: all three samples of card.markup 2.3.0 on claude-sonnet-5-5 are recorded"
  fi
fi
```

## Operator follow-ups

Nothing is left to run. The held-out recording and the coach's ten cards are not run, because neither arm passed.

## Follow-up work

* **Both faults stay open:** heavy underlining, and the sentences missed on longer cards.
* **The tag on `pf-010` says the opposite of the need.** This is a selection or tag fault, for v1-e09-t60.
* **Two of the 40 real cards have under 10% underlined** because their cuts are far too long. This is a selection fault, as the order says.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, as a recorded miss. Read at `41b300d`. The Goal is Succeeded because both arms were recorded and read once.

* **Ruled:** `card.markup` 2.3.0 is adopted nowhere. Dev stays on 2.2.0 on Sonnet 5.6 with whole sentences, prod stays as it is, and there is no further wording round. The held-out
  recording and the coach's ten cards are not run. Both faults stay open.
* **Recomputed from the committed reports, with a program of the PM's own:** every ordinary figure, for today and both arms, longer and shorter cards apart, agrees to three
  decimals. So do conditions 5, 6 and 7: the mean shares, the cards 20 points above by id, no whole cut and no card lost. The cuts have the same counts in all three.
* **Conditions 1 to 4 leave out the listed sentences, which needs the cards' text.** The PM did not have it, so those figures are the reader's, whose code was read and whose tests
  pass. The miss does not rest on them. Nine shorter cards have no listed sentence, and there recall is 0.599 and 0.553. To reach 0.718 over all 13, the other four would need 0.986 on
  Sonnet 5.6, and more than 1 on Sonnet 5.5. They have 0.57 and 0.61 on the ordinary figures.
* **By event, on dev,** which the report does not give: LD's underline recall falls from 0.445 to 0.396 and 0.372, PF's from 0.588 to 0.438 and 0.441, and Policy's from 0.675 to 0.504
  and 0.433. So 2.3.0 would also have hurt the students' candidate where it is weakest.
* **The merge is right.** v1-e09-t63's three rows and its counts are kept, this task's six are added, and 56 of 81 is the sum. It also merges into today's dev with no conflict.
* **The six reports hold no card text:** every string in them is a case id, a model, a version, a hash, a source type or a setting. No link and no Mac path.
* **No pin, route or setting names 2.3.0.** The one check in `debate_cli`, outside the spec's packages, is accepted.
* **Tests in the PM's container:** all 1,018 under `tests/evals/card_spans`, and the 555 of the changed core and `cut` files, docs and specs.
* **Left to the pull request's CI:** `tests/smoke` and `bucket_mode`. They must be green before the merge.
