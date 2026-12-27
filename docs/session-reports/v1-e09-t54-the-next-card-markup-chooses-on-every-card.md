# Session report: v1-e09-t54-the-next-card-markup-chooses-on-every-card

| | |
|---|---|
| Task | `v1-e09-t54-the-next-card-markup-chooses-on-every-card` — The next card.markup never underlines a whole cut, and finds more of the coach's underlining on longer cards |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t54-the-next-card-markup-chooses-on-every-card.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t54-the-next-card-markup-chooses-on-every-card.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t54-the-next-card-markup-chooses-on-every-card` |
| Session status | PARTIAL (built; the dev recordings wait for the PM's go) |

## Summary

The proposal is approved, the pass rule is final, and `card.markup` 2.3.0 is built. **Nothing is recorded.** Both dev recordings wait for the PM's go.

* **For the coach:** 11 of the 27 warrants missed on longer cards only give a further finding for a reason the coach underlined elsewhere. That is over the PM's mark of 7.
* **The main cause is which sentences the model picks.** It underlines setup, repeats and extra support that the card could do without. On the golden dev cards the model's own marks make 72% of the extra underlining.
* **The step that stretches phrases to whole sentences makes the other 28%,** and pushes 6 of the 9 heaviest golden cards over the line. 2.2.0 never tells the model that the step exists, and 2.3.0 does.
* **Longer cards are missed in the middle, not at the end.** Inside the cut the tool finds 56% of the coach's underlining on longer cards and 77% on shorter ones. 28 of the 67 sentences it keeps missing are setup or off the tag, and I would not chase those.
* **To record, on the PM's go:** one new wording, `card.markup` 2.3.0, on Sonnet 5.6 and on Sonnet 5.5. The two dev recordings should cost about $4.00, and their caps total $6.15.
* **It may well fail.** The last rewording (2.0.0 to 2.2.0, same model) took cards at least 20 points above the coach from 11 to 9 of 17. The rule asks for 9 to 7 of 27, with recall held.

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
* **No pin, route or setting moved,** in dev or prod.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-next-card-markup-chooses-on-every-c` | In progress | Built. The recordings and the reading are left |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal, then the PM's ruling | PASS | The PM approved it on 2026-12-26 with changes, which are in the sections above |
| ac2: a new version with tests shown failing first; the second question works with it | PASS | See the red runs below. `test_a_cut_2_3_0_underlines_whole_is_asked_about_again_in_its_own_words` passes, and the lock test passes with every earlier entry unchanged |
| ac3: the arms recorded and read once | NOT RUN | Needs the PM's go and the operator |
| Plan node: `uv run pytest tests/evals/card_spans -k markup` | PASS | 348 passed in 12 s |

**Red runs, before the code:**

| Test | Failed because |
|---|---|
| The sentence-rule table, the wording and the second question (3 tests) | 2.3.0 did not exist |
| 2.3.0 with the step off, in `CardSelector` | Again with the prompt in place and no check: nothing was raised |
| 2.3.0 with the step off, in `cut` | Again with the prompt in place and no check: `cut` went on to the model. With `CardSelector`'s check alone, the error was `INTERNAL_ERROR` and did not name the setting |
| The pass rule | Six planted changes, among them a limit moved by one, the listed sentences left on one side, and a whole cut not counted. Each failed one test |

**Checks:**

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, under `hard_stop.py 600` | PASS: 10,712 passed in 6 min 18 s, then 45 slow tests in 56 s |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | PASS: 0 errors, 24 contracts kept |
| `uv run scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py` | PASS |
| Today's saved answers through the rule's reader | Reproduces the figures; fails 1, 4 and 6, as today's pair must |
| `card.select`'s answers for the recordings, replayed for all three samples | 27 of 27 cards found in each, so only markup is paid for |
| Both recording blocks, run with a stand-in for `uv` | Three samples and the success line. Each stops when money is short, when a sample fails, and when a `DEBATE_` override is set |
| `t39-golden-3/dev-state` before and after the replays | Unchanged |
| A search of this report for the real cards' codes, authors and any five words in a row | PASS |

**Left to the pull request's CI:** 41 files, 512 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`.

## Files changed

* `prompts/card`, `prompts/prompts.lock.json`: 2.3.0 and its lock entry.
* `debate_core.application.card_selection`: 2.3.0's sentence rule, and the refusal with the step off.
* `packages/debate_cli`: the same refusal as a configuration error.
* `tests/evals/card_spans`: the list of further findings, and the pass rule with its tests.
* `packages/debate_core/tests`, `packages/debate_cli/tests`: the tests above.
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

## Operator follow-ups

**Wait for the PM's go on each block.** Neither has been run. Both ask the Claude API only, so no AWS sign-in is needed. Each shows the month's spend first, and stops if less than the arm's cap is left today or this month.

If a block stops, paste what it printed and don't run it again: answers already given are kept and not paid for twice, but a second run gets a fresh cap.

On 2026-12-26 at 19:40 dev had used $92.51 of $240 this month, with $13.19 left for the day. The limit was read from `debate-research usage`. It is $240 since 2026-12-25, and not $120.

### Recording 1: 2.3.0 on Sonnet 5.6 medium, dev

About $2.60 and 17 minutes. Cap $3.75, $1.25 a sample.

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
      R=(uv run --frozen scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.3.0 --whole-sentences --mark-again-version 1.0.0 --sample ${N} --routing-file ${F} --cassettes ${S}/cassettes --detail ${A}/detail)
      if "${R[@]}" --model-mode record --max-cost 1.25 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${S}/reports; then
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

It worked if the last line is `SUCCESS: all three samples of card.markup 2.3.0 on claude-sonnet-5-6 are recorded`.

### Recording 2: 2.3.0 on Sonnet 5.5 medium, dev

About $1.40 and 6 minutes. Cap $2.40, $0.80 a sample.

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
      R=(uv run --frozen scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.3.0 --whole-sentences --mark-again-version 1.0.0 --sample ${N} --routing-file ${F} --cassettes ${S}/cassettes --detail ${A}/detail)
      if "${R[@]}" --model-mode record --max-cost 0.80 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${S}/reports; then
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

It worked if the last line is `SUCCESS: all three samples of card.markup 2.3.0 on claude-sonnet-5-5 are recorded`.

## Follow-up work

* **The tag on `pf-010` says the opposite of the need.** This is a selection or tag fault, for v1-e09-t60.
* **Two of the 40 real cards have under 10% underlined** because their cuts are far too long. This is a selection fault, as the order says.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
