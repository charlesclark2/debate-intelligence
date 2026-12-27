# Session report: v1-e09-t61-three-rules-for-card-select-are-tested-one-at-a-time

| | |
|---|---|
| Task | `v1-e09-t61-three-rules-for-card-select-are-tested-one-at-a-time` — Three rules for where a card starts and stops are each tested alone in card.select |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t61-three-rules-for-card-select-are-tested-one-at-a-time.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t61-three-rules-for-card-select-are-tested-one-at-a-time.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t61-three-rules-for-card-select-are-tested-one-at-a-time` |
| Session status | IN PROGRESS: the proposal waits for the PM's ruling |

## Summary

**This is a proposal. No prompt, code, model call or recording has been made, and the PM rules before any is.**

* **Record the length line first, alone,** as a new version built on 1.4.0. The counts agree with the PM's first thought, for a
  stronger reason than `ld-017`. Dev cuts come out near one size whatever the argument's size: median 280, 381 and 314 words where the
  coach's cards have 159, 415 and 1,052. So one line may be behind both faults.
* **I would not reuse 1.8.0's line as it stands.** It says when to go on and not when to stop. Beside the examples it added words outside
  the coach's card and cut `policy-011` short. The proposed line keeps its first half and adds what makes a card finished.
* **No rule here reaches setup before the claim, except for uniqueness.** Setup is the largest kind of extra text in the untyped real
  cuts. And 24 of the 33 long real cuts have no type, so none of the three rules reaches them until they are cut with one.
* **`ld-017` alone may not clear LD's floor.** Cut whole, it lifts the forecast to 0.547 on the mean but only 0.529 in sample 4,
  where the floor is 0.53. One more of `ld-020`, `ld-021` and `ld-006` has to improve.
* **Only the length line can bring LD to its floor.** The answers and uniqueness rules can add almost nothing there, and `card.markup` now stays as it is.
* **Cost:** about $5.95 for everything below if each step is reached, with caps of $11.45. The first step is $1.75.

[The questions for the PM](#questions-for-the-pm) are at the end of the proposal, each with a recommendation.

## The proposal

### What was read

* The task spec on dev at `bd8e701`, with every amendment of 2026-12-27. `v1-e09-t63`'s report was read on dev as merged (`7a830d4`).
* Saved answers were replayed offline and scored on golden set version 3. The 1.4.0 replays equal the committed counts on 81 of 81
  selections. 1.7.0's and 1.8.0's equal their committed reports before rescoring.
* 17 dev cards have the same question in versions 2 and 3, so `v1-e09-t19`'s answers are rescored on those only.
* No held-out text, answer or score was opened in a saved folder. From golden set 3's folder, only `dev-state` was used.

### The PM's readings, checked

| Reading | Result |
|---|---|
| The recall figures for `ld-017`, `ld-020`, `ld-021`, `ld-006`, `ld-016` and `ld-013` | Right |
| 1.4.0 "stops early" on LD | Partly. `ld-017`, `ld-020`, `ld-013`, `ld-016` and `ld-023` stop early. `ld-006` starts late in all three samples, and `ld-021` starts late in two and stops early in one |
| It takes almost nothing extra on LD | Right, except `ld-003` (79 words) and `ld-024` (125 words in two samples) |
| `ld-017` alone lifts LD's mean to 0.547 | The arithmetic is right. The figure is not in `v1-e09-t63`'s report |
| 33 long real cuts, 9 on 1.4.0 and 24 on 1.2.0 | Right, from each file's own record |
| The record gives the type and the need | **It does not.** It holds the prompt version and the tag. Typed or untyped is known only because 1.4.0 runs only with a type |

### Count 1 and 2: the dev cards cut too short

Ten cards fall under 0.70 selection recall in some sample. Paragraph numbers are first to last. Words missing are the coach's words left out.

| Card | Type | Coach: paragraphs, words | 1.4.0's cut in samples 4, 5, 6 | Its words | Missing before the start | Missing after the end | Cut inside 250 to 750 and coach's outside |
|---|---|---|---|---|---|---|---|
| `ld-006` | internal link | 1-13, 622 | 4-13, 7-13, 8-13 | 495, 343, 306 | 127, 279, 316 | 0 | no |
| `ld-009` | answers | 72-83, 355 | 82-83, 72-83, 72-83 | 218, 358, 358 | 137, 0, 0 | 0 | no |
| `ld-017` | impact | 1-54, 2,437 | 1-3 in all | 218 | 0 | 2,219 | no, the cut is under 250 |
| `ld-020` | kritik | 10-15, 485 | 11-12, 10-12, 10-12 | 95, 210, 210 | 115, 0, 0 | 275 | no, the cut is under 250 |
| `ld-021` | link | 1-17, 1,052 | 13-17, 2-4, 13-17 | 362, 184, 362 | 690, 4, 690 | 0, 864, 0 | samples 4 and 6 |
| `pf-008` | link | 6-15, 761 | 12-15, 12-17, 14-15 | 358, 411, 172 | 403, 403, 589 | 0 | samples 4 and 5 |
| `pf-010` | answers | 6-13, 493 | 9-10, 9-13, 10-13 | 141, 315, 241 | 178, 178, 252 | 174, 0, 0 | no |
| `pf-024` | impact | 1-35, 1,215 | 1-17, 1-17, 3-17 | 603, 603, 532 | 0, 0, 71 | 612 | all three |
| `policy-003` | answers | 41-47, 498 | 43-51, 41-51, 41-47 | 645, 878, 499 | 233, 0, 0 | 0 | no |
| `policy-014` | impact | 10-14, 412 | 10-11, 10-14, 10-11 | 124, 412, 124 | 0 | 288, 0, 288 | no |

* **The simple reading of the line holds for 3 of the 10:** `ld-021`, `pf-008` and `pf-024`. `ld-017` is cut under the line's range, so the
  line does not work as a plain cap there.
* **The missing part is after the end** on `ld-017`, `pf-024`, `policy-014` and most of `ld-020`. It is before the start on `ld-006`,
  `ld-009`, `pf-008`, `policy-003` and most of `pf-010`. `ld-021` goes either way.

### Count 3: the dev cards cut too long

| Card | Type | Coach's words | 1.4.0's words | Extra before the start | Extra after the end |
|---|---|---|---|---|---|
| `ld-003` | link | 112 | 191 | 0 | 79 |
| `ld-024` | uniqueness | 581 | 706, 580, 706 | 125, 0, 125 | 0 |
| `pf-026` | answers | 101 | 552 | 0 | 451 |
| `pf-027` | uniqueness | 141 | 489 | 0 | 348 |
| `policy-003` | answers | 498 | 645, 878, 499 | 0 | 379, 379, 0 |
| `policy-015` | answers | 246 | 670, 670, 438 | 424, 424, 192 | 0 |
| `policy-019` | uniqueness | 159 | 280 | 121 | 0 |

On `pf-026`, `pf-027`, `policy-015` and `policy-019` the cut is inside 250 to 750 words and the coach's card is under 250. On golden cards,
short cuts cost more than long ones. Mean dev F1 is 0.746. It would be 0.841 with nothing extra, and 0.902 with nothing missing.

### Count 4: the 33 real cuts

Cases are numbered in the order the PM's prompt lists them. "Kept" is what the reviewer kept, which is not a label until the coach marks it.
I sorted the extra text by reading it, as one reader. All figures are words.

| Case | Version | Source | Cut | Kept | Setup before | More proof after | Another point or claim after | Dropped from the middle |
|---|---|---|---|---|---|---|---|---|
| 1 | 1.2.0, untyped | 23,933 | 877 | 593 | 24 | 102 | 0 | 154 |
| 2 | 1.4.0, typed | 3,225 | 1,021 | 165 | 0 | 856 | 0 | 0 |
| 3 | 1.2.0, untyped | 8,769 | 495 | 93 | 0 | 0 | 402 | 0 |
| 4 | 1.2.0, untyped | 13,843 | 541 | 295 | 0 | 246 | 0 | 0 |
| 5 | 1.2.0, untyped | 13,696 | 1,023 | 121 | 0 | 0 | 902 | 0 |
| 6 | 1.2.0, untyped | 4,805 | 2,257 | 351 | 1,906 | 0 | 0 | 0 |
| 7 | 1.2.0, untyped | 15,552 | 3,550 | 153 | 3,397 | 0 | 0 | 0 |
| 8 | 1.2.0, untyped | 4,010 | 175 | 83 | 0 | 0 | 92 | 0 |
| 9 | 1.2.0, untyped | 13,233 | 510 | 263 | 0 | 247 | 0 | 0 |
| 10 | 1.2.0, untyped | 4,221 | 603 | 149 | 17 | 0 | 437 | 0 |
| 11 | 1.2.0, untyped | 34,935 | 456 | 168 | 103 | 185 | 0 | 0 |
| 12 | 1.4.0, typed | 1,458 | 489 | 89 | 130 | 0 | 270 | 0 |
| 13 | 1.2.0, untyped | 8,882 | 610 | 204 | 270 | 134 | 0 | 0 |
| 14 | 1.2.0, untyped | 13,696 | 241 | 145 | 96 | 0 | 0 | 0 |
| 15 | 1.2.0, untyped | 13,696 | 574 | 201 | 373 | 0 | 0 | 0 |
| 16 | 1.4.0, typed | 3,684 | 561 | 134 | 207 | 220 | 0 | 0 |
| 17 | 1.4.0, typed | 2,166 | 364 | 106 | 0 | 258 | 0 | 0 |
| 18 | 1.2.0, untyped | 6,404 | 317 | 81 | 236 | 0 | 0 | 0 |
| 19 | 1.4.0, typed | 15,279 | 536 | 180 | 268 | 1 | 0 | 88 |
| 20 | 1.4.0, typed | 12,876 | 644 | 320 | 0 | 0 | 324 | 0 |
| 21 | 1.2.0, untyped | 12,876 | 399 | 304 | 0 | 0 | 95 | 0 |
| 22 | 1.2.0, untyped | 15,523 | 780 | 272 | 96 | 412 | 0 | 0 |
| 23 | 1.2.0, untyped | 10,717 | 276 | 132 | 31 | 0 | 113 | 0 |
| 24 | 1.2.0, untyped | 13,397 | 849 | 353 | 497 | 0 | 0 | 0 |
| 25 | 1.2.0, untyped | 1,460 | 477 | 249 (two claims) | 0 | 228 | 0 | 0 |
| 26 | 1.4.0, typed | 847 | 479 | 195 | 182 | 102 | 0 | 0 |
| 27 | 1.4.0, typed | 10,906 | 939 | 245 | 0 | 0 | 694 | 0 |
| 28 | 1.2.0, untyped | 5,726 | 384 | 282 (two claims) | 0 | 101 | 0 | 0 |
| 29 | 1.2.0, untyped | 1,296 | 996 | 306 (two claims) | 385 | 305 | 0 | 0 |
| 30 | 1.2.0, untyped | 8,098 | 3,429 | 227 (two claims) | 1,713 | 1,489 | 0 | 0 |
| 31 | 1.2.0, untyped | 16,223 | 9,179 | 155 | 8,550 | 0 | 474 | 0 |
| 32 | 1.4.0, typed | 9,805 | 1,770 | 268 | 541 | 0 | 961 | 0 |
| 33 | 1.2.0, untyped | 18,091 | 2,346 | 476 | 1,496 | 0 | 0 | 225 |

In case 33, 149 more words could not be placed, and 4 in case 1.

| Kind of extra text | Typed: words, cuts | Untyped: words, cuts | Which rule reaches it |
|---|---|---|---|
| Setup before the claim | 1,328 in 5 | 19,190 in 15 | Uniqueness start, on uniqueness cards only |
| More proof after it | 1,437 in 4 | 3,449 in 10 | Answers stop, on answers cards only. Length line, on any type |
| Another point or a second claim | 2,249 in 4 | 2,515 in 7 | Length line, on any type |

A cut counts for a kind at 20 words or more, so one cut can count twice.

* **The length line reaches 8 of the 9 typed cuts.** It could reach 17 of the 24 untyped ones, but only if they are cut again with a type.
* **The other two rules cannot be counted exactly,** because the records hold no type. At most, the answers rule reaches 4 typed and 10
  untyped cuts, and the uniqueness rule 5 and 15. The true numbers are lower.
* **Three cuts hold 13,853 of the 19,190 words of untyped setup** (cases 6, 7 and 31).
* **Four of the 33 held two claims** (cases 25, 28, 29 and 30). A fifth such cut was not long.
* **In three corrected copies the reviewer took text out of the middle** (cases 1, 19 and 33). What I read there is footnotes and page headers.
  A card never leaves out its middle, so a corrected copy should be compared by its start and its end only.

### Count 5: the source's length does not explain it, and the argument's length does

| | Golden dev, 27 cards | Real, 9 typed and long | Real, 24 untyped and long | Real, 11 not long |
|---|---|---|---|---|
| Median source, words | 1,247 | 3,684 | 13,055 | 12,552 typed (3), 8,863 untyped (8) |
| Median cut, words | 365 | 561 | 589 | 340 typed, 251 untyped |

* **The real sources are far longer,** as the PM thought. But the real cuts that are not long come from sources just as long.
* **Among golden cards, source length says almost nothing.** Its rank correlation is -0.15 with recall and 0.02 with precision.
* **The length of the coach's own card says a lot:** -0.67 with recall and 0.53 with precision. Part of that is built in, since a longer card
  has more to miss. This table is the plainer evidence:

| Coach's card | Cards | Coach's median | The tool's median | Cuts over 1.2 times the coach's | Cuts under 0.8 times |
|---|---|---|---|---|---|
| Under 250 words | 7 | 159 | 280 | 5 | 1 |
| 250 to 750 | 15 | 415 | 381 | 1 | 5 |
| Over 750 | 5 | 1,052 | 314 | 0 | 4 |

* **Type explains part of it.** Impact cards are cut short (recall 0.46, precision 1.00) and uniqueness cards long (1.00 and 0.66). Those are
  four cards each, and impact also has the two longest arguments, so type and length cannot be told apart here.
* **The real cuts fit the same picture.** 21 of the 33 kept cards are under 250 words, where golden cards are cut long too.

### Rule 1: when an answers card stops

**Version:** a new one on 1.4.0. Only answers cards change. The coach-approved sentence replaces "Run through every reason and piece of
evidence the author gives against the claim.":

> Run through every new reason the author gives against the claim, with the evidence that proves it, and stop once the claim is
> answered, even when the next paragraphs are more examples of the same proof.

**The general rule pulls the other way.** Every card is also told: "Run to where the author turns to another point, through each reason, each
piece of evidence and the consequence the author draws from them." I recommend that answers cards get this instead, in the same version, since both sentences
say when the same card stops:

> Run to where the claim is answered. Do not stop at the first sentence that states the claim.

The coach has not read that second sentence.

**What the saved answers say.** Both arms with the approved sentence also carried the general rule and the examples, so they cannot prove the conflict.

| Card | Coach | 1.4.0 | 1.7.0 | 1.8.0 | Reading |
|---|---|---|---|---|---|
| `policy-003` | 41-47 | 43-51, 41-51, 41-47 | 40-47, 43-51, 41-47 | 34-51, 41-51, 34-51 | Looks like the conflict: it runs on for more evidence in 2 of 3 samples, then 1, then 3 |
| `pf-026` | 1-2 | 1-10 in all | 8-10 in all | 8-10, 8-10, 1-10 | Not only the conflict: with the new sentence the cut left the coach's paragraphs for a later part |

**Cards it can change:** the nine answers cards. It can help the ends of `pf-026` and `policy-003`. The extra on `policy-015` and `policy-018` is before the
start, where it does not reach.

**Pass rule,** on nine cards and three samples:
1. Words after the coach's end on `pf-026` and `policy-003` fall by at least half, from 704 a sample to 352. The coach's rule would take off all of them. Half
   allows for two cards that vary.
2. `pf-026` still holds the coach's two paragraphs in every sample.
3. Conditions 4 and 5 of the length line's rule hold on the answers cards.

**Cost:** $0.65 for three samples. The other 18 cards are asked the same question as before, so their saved answers stand.

### Rule 2: the line on length

**Version:** a new one on 1.4.0. The line is sent whenever a type is given, kritik among them. A cut with no type keeps the old line. It replaces "A finished
card usually runs to 250 to 750 words. When the source's argument is shorter than 250 words, cut the argument and do not pad it.":

> A card is as long as the argument it holds. Some are a single paragraph, and some run section after section. Do not pad a short argument, and do not stop
> a long one because it is getting long. The card is finished when it holds the claim, the reasons and evidence the author gives for it, and every
> consequence the author draws from it. If the next paragraphs carry that same argument on, the card goes on, and a short aside does not end it when the
> argument comes back. If they turn to another claim, take up another objection, or go into detail the claim does not need, the card ends before them.

The line's last sentence stays: "Never cut more than the argument, and never stop partway through the warrant."

* **The first three sentences are 1.8.0's,** without its two word counts. A number may be what pulls every cut toward one size.
* **The rest puts the coach's rules on where a card ends into one place.** The coach has not read these words.
* **It says nothing about setup,** on purpose. Eight of the ten short cards start too late in some sample, and a line against setup would make them worse.

**What the saved answers say.** 1.8.0 differs from 1.7.0 only in this line, so the two show what 1.8.0's wording does beside the examples.

| Mean F1 | 1.4.0 | 1.7.0, examples | 1.8.0, examples and the line |
|---|---|---|---|
| `ld-017` | 0.161 | 0.290 | 0.999 |
| `pf-024` | 0.639 | 0.883 | 0.995 |
| `pf-010` | 0.635 | 0.392 | 0.524 |
| `policy-011` | 0.995 | 0.995 | 0.762 |
| `policy-003` | 0.742 | 0.810 | 0.607 |
| All 17 cards | 0.712 | 0.702 | 0.744 |
| Words outside the coach's card, a sample | 1,516 | 1,376 | 1,966 |

* **The line helped most on long arguments and added text elsewhere.** That is why the proposed words also say when to stop.
* **The wording is not the whole cause.** With the same 1.4.0 text, Sonnet 5.6 and Sonnet 4.6 both cut `ld-017` whole. Sonnet 5.5 is the model that stops.

**Cards it can change:** all 27. The likeliest are those that stop early (`ld-017`, `pf-024`, `policy-014`, `ld-020`) and those that run on (`ld-003`, `pf-026`,
`pf-027`, `policy-003`).
* **`ld-020`, the kritik:** the missing kritik paragraph is the likelier cause, since its cuts of 95 and 210 words are far under the old range. 1.4.0, 1.6.0, 1.7.0 and 1.8.0 all send a kritik no
  paragraph, no one-passage rule and the old line. Only 1.5.0 sends the first two. The proposed version sends the new line and nothing else, so it may help a little.
* **`ld-021`, the link card:** only this rule can reach it, and only the end, which is its fault in one sample of three. No rule here reaches its late start, which 1.4.0's link paragraph
  already warns against.

**Pass rule:** [below](#the-pass-rule-for-the-length-line). **Cost:** $1.75 on golden cards and $2.40 on real ones.

### Rule 3: where a uniqueness card starts

**The condition is met:** version 3 has four uniqueness cards on dev. **I recommend that 1.6.0's words are not recorded.**

* All four cards already hold the coach's whole card, so the rule can only take text off.
* `policy-019`, `policy-021` and `ld-024` start 41 to 125 words early, so it can reach those. `pf-027` starts in the right place and runs on, so it cannot help there.
* On `pf-027`, 1.6.0 has already moved the cut to paragraphs 15 to 20 in all three samples, for an F1 of 0. That question is unchanged on version 3, so 1.6.0 would fail any rule that protects
  a card's text.

The coach's rule stands and the words go back. "Far into the article" may be what sends the cut there. New words for the coach to read, in place of 1.6.0's two sentences on where to start:

> Start the card at the earliest paragraph that gives a claim or a warrant the card uses, with enough context before it for the card to read on its own. Leave out the paragraphs before that,
> even at the article's opening, when the card does not use them. Do not start at a heading, a caption or a byline.

**Version:** a new one on 1.4.0, with only those sentences changed. **Cards it can change:** the four. **Pass rule,** on three samples: words before the coach's start on the three cards that start early
fall by at least half, `pf-027` still starts at paragraph 1 in every sample, and conditions 4 and 5 below hold on the four. **Cost:** $0.24.

### The pass rule for the length line

It is read against 1.4.0's saved samples 4, 5 and 6, on golden set version 3, with three new samples. All conditions must hold.

| # | Condition | Where the limit comes from |
|---|---|---|
| 1 | **Too short.** On the 8 cards with mean recall under 0.70 (`ld-006`, `ld-017`, `ld-020`, `ld-021`, `pf-008`, `pf-010`, `pf-024`, `policy-014`), mean recall rises by 0.10 or more, from 0.399 | `v1-e09-t63`'s condition 6 asked the same gain, in F1. 1.4.0's own samples run from 0.347 to 0.480, so 0.499 is above its best |
| 2 | Without `ld-017`, the other seven do not fall on average | `ld-017` alone could give 0.114, so condition 1 can pass on one card |
| 3 | **LD's floor.** LD underline recall is forecast at 0.53 or more, on the mean and in the first new sample | The gate's floor, read as `v1-e09-t63` read it. The sample is named now |
| 3, second part | The LD cuts hold 0.80 or more of the coach's underlining, on the mean of the ten dev cards, from 0.738 | What the floor needs at the lowest rate in which today's underlining finds what a cut holds. [Worked out below](#lds-underlining-in-each-arms-cuts) |
| 4 | **Right today.** On the 11 cards with mean F1 of 0.90 or more, none falls by over 0.05 on average, or by over 0.10 in any one sample below 1.4.0's lowest | `v1-e09-t63`'s condition 11. The lowest sample is used because `ld-009` varies by 0.22 on 1.4.0 itself |
| 5 | **No other card is cut shorter.** On the 8 cards in neither group, recall in any one sample is no more than 0.10 below 1.4.0's lowest | The same limit |
| 6 | **Too long.** On the 7 long cards, words outside the coach's card do not rise above 1.4.0's mean of 1,682 a sample | The coach's second fault. The real cuts test the fall |
| 7 | **Real cuts.** Of the cuts marked by the coach, at least 5 more turn from long to right than from right to long, against 1.4.0 cut again beside it. None loses over a fifth of the coach's card | Five to none happens by chance 1 time in 32. A fifth is the PM's own measure of long |

* **Condition 3 is a forecast,** since cuts alone have no underlining. A cut identical to a saved one takes its saved score. Any other takes the share of the coach's underlining inside it, times
  the lower of prod's and 1.4.0's rate of finding it on that card. Held-out LD cards keep prod's published stand-in, as in `v1-e09-t63`.
* **The 11 right cards:** `ld-009`, `ld-016`, `ld-023`, `ld-024`, `pf-004`, `pf-011`, `pf-022`, `policy-006`, `policy-011`, `policy-018`, `policy-021`.

**What I knew when I wrote it.** Every figure in this report. These saved arms, on the 17 rescored cards, are the nearest thing to a trial. None is the proposed line, and I did not move a limit to fit them.

| Saved arm | Short cards' recall, 6 of the 8 | Without `ld-017` | Right cards that fall too far | Words outside, on 5 of the 7 long cards |
|---|---|---|---|---|
| 1.4.0 on Sonnet 5.5, the base | 0.427 | 0.495 | | 1,398 |
| 1.7.0 | 0.472 | 0.529 | none | 1,160 |
| 1.8.0 | 0.655 | 0.586 | `policy-011` | 1,783 |
| 1.4.0 on Sonnet 5.6, high | 0.831 | 0.797 | `ld-009`, `policy-006` | 2,087 |
| 1.3.0 on Sonnet 5.5 | 0.654 | 0.711 | `ld-009`, `pf-004` | 1,838 |

So 1.7.0 would miss condition 1, and the others conditions 4 and 6. **The line on its own could miss the same way 1.8.0 did,** and the rule is meant to show it.

### LD's underlining in each arm's cuts

`card.markup` stays 2.2.0 on Sonnet 5.6 at effort medium, with whole sentences and the second question, because `v1-e09-t54` closed as a miss (the PM, 2026-12-27). So LD can reach its floor only through the cuts.

* **Today:** on the ten LD dev cards the cuts hold 0.738 of the coach's underlining (0.719, 0.736 and 0.758 in samples 4, 5 and 6), and underline recall is 0.445. So the tool finds 0.604 of what a cut holds (0.582, 0.656 and 0.573).
* **What the floor needs:** LD at 0.53 over all its cards means 0.458 on the ten dev cards, with prod's figures for the four held-out ones. The cuts then have to hold 0.759 at today's average rate, or 0.80 at the lowest sample's.

No arm is recorded yet, so these are the most each could reach, and not predictions. "Whole" means that the cut holds all of the coach's underlining there.

| Arm | LD dev cards it can change | LD underlining held, now 0.738 | Forecast for LD, floor 0.53: mean | In samples 4, 5, 6 |
|---|---|---|---|---|
| 1.4.0, today | | 0.738 | 0.521 | 0.502, 0.548, 0.513 |
| Length line, `ld-017` whole and no other change | `ld-017` | 0.822 | 0.547 | 0.529, 0.574, 0.540 |
| Length line, every card that stops early runs to the coach's end | `ld-013`, `ld-016`, `ld-017`, `ld-020`, `ld-021` | 0.931 | 0.593 | 0.564, 0.635, 0.579 |
| The same, but `ld-017` stays as it is | the other four | 0.847 | 0.566 | 0.537, 0.609, 0.553 |
| Answers rule | `ld-009` | 0.750 | 0.524 | 0.511, 0.548, 0.513 |
| Uniqueness start | `ld-024` | 0.738 | 0.521 | 0.502, 0.548, 0.513 |
| All three together | those above | 0.943 | 0.595 | 0.572, 0.635, 0.579 |

* **The answers and uniqueness rules cannot bring LD to the floor.** `ld-009` is the only LD answers card, already whole in two samples of three, and the answers rule is not aimed at its late start. `ld-024` is already whole in all three. Both are worth
  testing for the coach's other fault, and neither should be recorded for LD's sake.
* **The length line can, but it needs more than `ld-017`** to be safe in every sample.
* **What it cannot reach** is the part lost before the start, on `ld-006`, `ld-009`, `ld-020` and `ld-021`. That is 0.069 of the 0.262 lost today.
* **What the saved arms held.** `v1-e09-t19`'s answers count on only four LD cards (`ld-006`, `ld-009`, `ld-016` and `ld-017`). There 1.4.0 holds 0.688, 1.7.0 holds 0.783 and 1.8.0 holds 0.977. 1.8.0 also had the examples, so this shows
  that Sonnet 5.5 can hold these arguments and not that the line does it alone.
* **If the length line misses condition 3,** no version from this task brings LD to its floor. `v1-e09-t78` then goes back to the PM, as its spec says.

### How the real cuts are read

* **Which:** 24 of the 44. All 12 typed ones (9 long, 3 not) and 12 untyped ones (9 long, 3 not). The untyped long ones are three for each kind of extra text. Left out are cuts with two claims and
  sources over 16,500 words.
* **Why some that are not long:** they show whether the new line makes a right cut worse.
* **1.4.0 cuts them again too,** once each, with the same type and need. The 9 were picked because they ran long, so a second try would look better by chance alone. Only the two new cuts are compared.
* **What the coach does first:** gives the type and the need of each, and marks each corrected card right, or says where it should start and end. This is done before any new cut is made. By word counts it is about
  4 minutes a card, or an hour and a half. That is my estimate, and nobody has timed it.
* **Reading:** a cut is long when it has over 1.2 times the words from the coach's start to the coach's end. The operator runs a small reader that prints counts only. The cards stay on the operator's Mac.
* **Cost:** about $1.20 a version, so $2.40, estimated from source length. The dearest usual call is about $0.08.

### `card.trim` 1.0.0 on dev's model

**I recommend not recording it.**
* **It fits the second fault only.** It can take paragraphs off either end and add none. A perfect trim would take dev F1 from 0.746 to 0.841, and LD's short cards would stay as they are.
* **It could shorten a right card.** Its words say to keep the cut when unsure, but nothing in code stops a wrong trim, and it was never measured. In `v1-e09-t56` Sonnet 4.6 chose the wrong half of one joined cut.
* **It cannot run on these cuts as built.** The code ties it to 1.1.0's joined cuts, and its prompt tells the model that the cut was made by joining passages. For 1.4.0's one-passage cuts it needs a new version and a code change.
* It is worth another look only if the length line passes conditions 1 to 6 and misses 7.

### Two claims in one cut

**They are better as two cards.** A card proves one claim and its tag states one. In the four long cases the two kept parts are 227 to 306 words together, in cuts of 384 to 3,429. **No code should split a cut,** since that
would pick between passages without the model. The length line tells a card to end before another claim, which leaves one card. Telling the student that a second claim is there, so that it can be asked for, is new behavior. **No task owns
it.** `v1-e09-t73` covers passages far apart and not this. I recommend a small task of its own, after this one.

### Prod's Sonnet 4.6

**None of the three is worth an arm there now.** Prod's cut already holds all of `ld-017`, and 1.4.0 on Sonnet 4.6 cuts it whole too, so the strongest lead has nothing to gain. 1.4.0 missed its rule there, with F1 up from 0.538 to 0.592 where 0.628
was needed (`v1-e09-t56`, version 2). An arm would have to close that gap through prod's own short cards (`ld-016`, `pf-010`, `pf-008` and `policy-014`, with recall of 0.13 to 0.22) without
making its long ones longer. Students' cuts are meant to leave that model anyway.

### How a passing version joins the next candidate (`v1-e09-t78`)

`v1-e09-t63`'s result is final for its own candidate. The next one is a new state with its own rule, and it needs this:

| Step | What is recorded | Expected | Cap |
|---|---|---|---|
| Dev cuts | Nothing. This task's three samples are used again, if the model, effort and provider are the same | $0 | |
| Dev underlining | `card.markup` 2.2.0, with whole sentences and the second question, on the 27 new cuts, three samples | $2.43 | $3.90 |
| Held-out, once, after dev passes and on the PM's go | The whole state on the 13 cards | $0.92 | $1.60 |

* **So the total is about $3.35, with caps of $5.50.** The recordings here go through `anthropic_api` on Sonnet 5.5 at effort high, dev's route today, so that they can be used again.
* **The rest of the state does not change:** `card.markup` 2.2.0 on Sonnet 5.6 at effort medium, with whole sentences and the second question. `v1-e09-t54` closed as a miss, so no newer underlining is planned for. The new cuts still
  have to be underlined, because a saved answer counts only where a cut is identical.
* **So `card.select` is the only part that can lift LD,** and [the length line is the only arm here that can do it](#lds-underlining-in-each-arms-cuts).
* **If `v1-e09-t70` answers its second question with a new `card.select` version,** that version should be built on the one that passes here, and dev's cuts are then recorded again ($1.75).
* `pf-001`, the only held-out answers card, is a reason to protect right answers cards here.

### The recordings, in order

Three samples an arm, cuts only. The operator records, and each step has its own go.

| Order | Recording | Calls | Expected | Cap | If it misses |
|---|---|---|---|---|---|
| 1 | Length line, golden dev cards | 27 × 3 | $1.75 | $1.00 a sample, $3.00 | Stop and report. Step 2 is not run |
| 2 | Length line and 1.4.0, real cuts | 24 × 2 | $2.40 | $1.75 a version, $3.50 | The line does not pass |
| 3 | Answers rule, answers cards | 9 × 3 | $0.65 | $0.60 a sample, $1.80 | The words go back to the coach, and the rule stands |
| 4 | Uniqueness start, uniqueness cards | 4 × 3 | $0.24 | $0.40 a sample, $1.20 | The same |
| 5 | The rules that passed, together | up to 13 × 3 | $0.90 | $0.65 a sample, $1.95 | The best single version goes forward |

**Total: about $5.95, with caps of $11.45.** A cap is one sample's expected cost plus the guard's dearest single call, which was $0.30 with a repair in `v1-e09-t19`. For the longer real sources I estimate $0.40. The dry run prices each step again before the operator starts it. Step 5 asks only the
answers and uniqueness cards, since the other types would be asked what step 1 already asked. It is read by the length line's rule.

### Questions for the PM

1. **Is the length line recorded first, alone?** I recommend yes.
2. **Which words: the proposed line, or 1.8.0's as it stands?** I recommend the proposed line, after the coach has read it. 1.8.0's has evidence behind it, but only for making cards longer.
3. **Does a kritik get the new line?** I recommend yes. It needs no kritik paragraph, and `ld-020` is the only dev card that can show it.
4. **Does the answers version also change the general rule for answers cards?** I recommend yes, as one rule in one version. Otherwise the prompt gives two different stops.
5. **Is 1.6.0's uniqueness paragraph dropped, and do the new words go to the coach?** I recommend yes to both.
6. **Is the pass rule accepted as written,** with the first new sample named for LD's floor and 0.80 of LD's underlining held by the cuts? I recommend yes. It is committed with its reader before step 1.
7. **Will the coach give the types and needs, and mark 24 cards,** in about an hour and a half? I recommend asking now, since step 2 cannot run without it. Step 1 can.
8. **Are corrected copies compared by their start and end only?** I recommend yes, because three of them drop footnotes from the middle.
9. **Who owns the untyped cuts?** They are 24 of the 33 long ones, and no rule here changes them. I recommend `v1-e09-t73`, which already compares a newer version for them.
10. **Is a task filed for a second claim in the same article?** I recommend yes, at low priority.
11. **Does the trim stay unrecorded, and prod's Sonnet 4.6 get no arm?** I recommend yes to both.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `three-rules-for-card-select-are-tested` | Not started | Waits for the PM's ruling on this proposal |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before anything is built | NOT RUN | The proposal is above. The PM has not ruled yet |
| ac2: each version differs from its base only in the text it tests | NOT RUN | No version is built before the ruling |
| ac3: each ruled arm recorded alone and read once | NOT RUN | Nothing is recorded before the ruling |
| ac4: the PM's ruling for each of the three recorded | NOT RUN | Waits for the ruling |
| Node: `uv run pytest tests/evals/card_spans -k "select or selection"` | NOT RUN | No code or test changed |

## Files changed

* `docs/session-reports/`: this report, and nothing else.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

No test, lint or type check was run, because only this report changed. `scripts/validate_specs.py`, `scripts/check_links.py` and `scripts/check_command_blocks.py` were run on it.

## Deviations from the spec

* **The needs and types of the real cuts could not be read from the files,** as the PM's prompt asked, because the records do not hold them. Question 7 asks for them.

## Decisions and assumptions

* **One reader sorted the extra text of the real cuts.** Another reader might move some words between "more proof" and "another point". The word counts before the start and after the end do not depend on that.
* **New version numbers are given at build,** as the next free ones, because `v1-e09-t70` may also add a `card.select` version.
* **The scripts behind these counts are not committed.** They read private files and are outside the repository.

## Operator follow-ups

None until the PM rules.

## Follow-up work

* A second claim in the same article: no task owns it (question 10).
* Untyped cuts on a newer version: `v1-e09-t73` (question 9).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
