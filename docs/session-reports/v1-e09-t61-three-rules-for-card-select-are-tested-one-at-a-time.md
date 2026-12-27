# Session report: v1-e09-t61-three-rules-for-card-select-are-tested-one-at-a-time

| | |
|---|---|
| Task | `v1-e09-t61-three-rules-for-card-select-are-tested-one-at-a-time` — Three rules for where a card starts and stops are each tested alone in card.select |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t61-three-rules-for-card-select-are-tested-one-at-a-time.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t61-three-rules-for-card-select-are-tested-one-at-a-time.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t61-three-rules-for-card-select-are-tested-one-at-a-time` |
| Session status | COMPLETE: closed as a recorded miss, by the PM's ruling of 2026-12-27 |

## Summary

**The length line misses on dev.** The coach recorded it on 2026-12-27, and the rule committed before that says no on conditions 1, 2, 3, 3b, 5, 6 and 6c. No limit moved. `card.select` 1.9.0 is pinned nowhere, the real cuts are not run, and the
coach marks nothing.

* **It helped impact cards only.** `pf-024` is whole and `ld-017` is far longer in two samples of three. The short cards' recall rose by 0.054 where 0.10 was asked.
* **It made both faults worse elsewhere.** `ld-013`, `ld-021`, `pf-010` and `policy-014` are shorter, and `policy-003` has 864 words outside the coach's card, from 253.
* **1.4.0's general rule is not what makes cards long.** The four other types do not end later than before. The new extra text is all before the start.
* **LD's floor is lost at the start of two cards.** If `ld-006` and `ld-021` were cut whole, 1.4.0 would meet every condition of this rule. The line reaches neither.

**The PM closed it as a miss the same day.** This task writes no more wording and records nothing else. The answers and uniqueness rules, and the two untried ideas, move to a new task that the PM files. It owns the coach's answers rule from now on.

[The result](#the-result-of-step-1) gives the conditions and the cards, and [the ruling](#the-pms-ruling-on-the-result) follows it. The full tables are in [`card-span-length-line.md`](../data/card-span-length-line.md).

## The result of step 1

Recorded 2026-12-27 on Sonnet 5.5 at effort high, samples 7, 8 and 9: 78 calls, no repair, no refusal, $1.57 of the $3.00 cap. The free replay gives the same table as the coach's paste.

### Conditions

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | Too short: recall up by 0.10 or more | 0.399 to 0.453: +0.054 | no |
| 2 | Too short without ld-017: recall does not fall | 0.444 to 0.429: -0.015 | no |
| 3, average | LD underline recall on all, by forecast, 0.53 or more | 0.546 | yes |
| 3, sample 7 | LD underline recall on all, by forecast, 0.53 or more | 0.527 | no |
| 3, average | Policy selection F1 on all, by forecast, 0.68 or more | 0.792 | yes |
| 3, sample 7 | Policy selection F1 on all, by forecast, 0.68 or more | 0.792 | yes |
| 3, average | LD selection F1 on all, by forecast, 0.70 or more | 0.720 | yes |
| 3, sample 7 | LD selection F1 on all, by forecast, 0.70 or more | 0.669 | no |
| 3, average | PF selection F1 on all, by forecast, 0.50 or more | 0.703 | yes |
| 3, sample 7 | PF selection F1 on all, by forecast, 0.50 or more | 0.717 | yes |
| 3b | LD dev cuts hold 0.80 or more of the coach's underlining | 0.738 to 0.758: +0.020 | no |
| 4, average | Right today: no F1 down by over 0.05 on average | lowest is ld-023 +0.000 | yes |
| 4, one sample | Right today: no F1 below 1.4.0's lowest by over 0.10 in any sample | lowest is ld-016 +0.000 | yes |
| 5 | The other 8: no recall below 1.4.0's lowest by over 0.10 in any sample | ld-013 -0.270 | no |
| 6 | Too long: at most 1,683 words a sample outside the coach's cards | 1,683 to 2,413 | no |
| 6b | Too short: precision 0.90 or more | 0.995 to 0.998: +0.004 | yes |
| 6c | All 27: precision 0.848 or more | 0.8596 to 0.8420 | no |
| 6c | All 27: F1 above 0.746 | 0.7456 to 0.7397 | no |

Where the reader prints "3, sample 7" twice, they are LD's underline recall and LD's F1. "6c" twice is precision and F1.

### The cuts, by paragraph number

| Card | Type | Coach: paragraphs | 1.4.0: samples 4, 5, 6 | 1.9.0: samples 7, 8, 9 | What changed |
|---|---|---|---|---|---|
| `pf-024` | impact | 1-35 | 1-17, 1-17, 3-17 | 1-36 in all | Better: whole, and 14 words over |
| `ld-017` | impact | 1-54 | 1-3 in all | 1-3, 1-54, 1-42 | Better in two samples, and unchanged in sample 7 |
| `ld-016` | link | 1-17 | 1-16 in all | 1-16, 1-17, 1-16 | Better in one sample |
| `ld-009` | answers | 72-83 | 82-83, 72-83, 72-83 | 72-83 in all | Whole each time. 1.4.0 already does this in two of three |
| `ld-013` | internal link | 5-8 | 5-7 in all | 5-6 in all | **Worse:** ends a paragraph sooner. Condition 5 |
| `ld-021` | link | 1-17 | 13-17, 2-4, 13-17 | 2-4 in all | **Worse:** 184 words of 1,052 |
| `pf-010` | answers | 6-13 | 9-10, 9-13, 10-13 | 9-10, 9-10, 10-10 | **Worse:** ends three paragraphs early every time |
| `policy-014` | impact | 10-14 | 10-11, 10-14, 10-11 | 10-11 in all | **Worse:** 1.4.0 found the end once in three |
| `policy-003` | answers | 41-47 | 43-51, 41-51, 41-47 | 34-51 in all | **Longer:** 864 words outside the coach's card, from 253 |
| `policy-015` | answers | 59-61 | 55-61, 55-61, 57-61 | 55-61 in all | Longer by 77 words on average |
| `ld-024` | uniqueness | 9-18 | 1-18, 10-18, 1-18 | 1-18 in all | Longer by 42 words on average |
| `pf-033` | impact | 3-8 | 3-6 in all | 3-6, 3-6, 2-6 | Longer by 74 words in one sample |
| `ld-006` | internal link | 1-13 | 4-13, 7-13, 8-13 | 7-13 in all | Still starts late |
| `pf-008` | link | 6-15 | 12-15, 12-17, 14-15 | 12-15, 12-15, 14-15 | Still starts late |

The other 12 cards asked about start and end where 1.4.0 did in every sample.

### Which cards fail which condition

| Condition | What fails it |
|---|---|
| 1 and 2, short cards' recall | `ld-017` (+0.54) and `pf-024` (+0.53) rise. `policy-014` (-0.24), `pf-010` (-0.22), `ld-021` (-0.11) and `ld-006` (-0.06) fall |
| 3, first sample, and 3b | `ld-017` stopped at paragraph 3 again in sample 7. `ld-013` and `ld-021` lost more |
| 5 | `ld-013` alone, in all three samples |
| 6 | `policy-003` gives 611 of the 730 added words. `policy-015` gives 77 and `ld-024` 42. Without `policy-003` it would still miss |
| 6c | Precision through `policy-003`, and F1 through the same cards as above |

### Where the four other types end

| Type | Cuts | 1.4.0: past the coach's end, at it, short of it | 1.9.0: past, at, short |
|---|---|---|---|
| link | 18 | 4, 7, 7 | 3, 7, 8 |
| internal link | 9 | 0, 6, 3 | 0, 6, 3 |
| answers | 27 | 5, 21, 1 | 6, 18, 3 |
| uniqueness | 12 | 3, 9, 0 | 3, 9, 0 |

* **They do not run long at the end,** so the general rule about consequences is not the next thing to change on this evidence. Only `ld-016` ended later than any 1.4.0 cut of it, once, and that was the coach's own end.
* **They end sooner on three cards.** On `ld-013` and `pf-010` the text lost is context and evidence, not consequences. So the coach's change does not explain it by itself.
* **My reading of why, which one arm cannot prove:** the new line also tells a card to end when the text turns "to another claim". On `ld-021`, `pf-010` and `policy-014` the cut ends just where the author takes up a next question, a next finding or a
  next harm in the same argument.
* **`policy-003` now starts seven paragraphs early,** at the author's account of the view they answer. The answers paragraph asks for that, and with no usual length named the cut takes all of it.

### What the answers saved say about other versions

This was worked out after the result was known. It is for choosing what to try, and passes nothing. "Whole" is a ceiling.

| State read by the committed rule | LD underline recall, floor 0.53: average, first sample | LD F1, floor 0.70: average, first sample | LD underlining held, 0.80 | Misses |
|---|---|---|---|---|
| 1.4.0 | 0.521, 0.499 | 0.707, 0.696 | 0.738 | 1, 3, 3b, 6c |
| 1.9.0, as recorded | 0.546, 0.527 | 0.720, 0.669 | 0.758 | 1, 2, 3, 3b, 5, 6, 6c |
| The line for impact cards alone, from the answers saved | 0.538, 0.499 | 0.745, 0.696 | 0.793 | 3 in the first sample, 3b |
| The same, if `ld-017` were whole every time | 0.548, 0.525 | 0.767, 0.756 | 0.822 | 3 in the first sample |
| 1.4.0, if `ld-006` and `ld-021` were whole | 0.553, 0.544 | 0.766, 0.740 | 0.811 | none |
| Impact line as recorded, and those two whole | 0.570, 0.544 | 0.803, 0.740 | 0.866 | none |

* **The line for impact cards alone** meets 1, 2, 4, 5, 6, 6b and 6c, and still misses LD's floor in the first sample. Even with `ld-017` whole every time it would miss there.
* **The larger loss for LD is before the start** of `ld-006` and `ld-021`. 1.4.0's link and internal-link paragraphs already ask for an early start, so the words are there and are not followed. New words may not be followed either.

### The PM's ruling on the result

2026-12-27, on commit `9771cb6`. The PM ran the committed reader on the three committed reports, got the same table, and saw that neither the rule nor any code changed after the recording. No limit moves.

| What I asked | What I recommended | Ruling |
|---|---|---|
| Is 1.9.0 closed as a miss? | Yes | **Yes.** It is pinned nowhere, no real cuts are run, and the coach marks nothing |
| Does `v1-e09-t78` come back to the PM? | Yes, and held | **Yes, and held.** The PM changes its spec |
| What is tried next? | A start rule for link and internal-link cards, then the line for impact cards alone | **Neither, now.** This task writes no more wording |

**Why not the start rule.** I had read `ld-006` and `ld-021` only as cut whole. The PM read them at part of the coach's card, in 1.4.0's saved samples and with this rule. **These figures were worked out after the result, so they guide a choice and pass nothing.** I got the same ones.

| The two cards, on 1.4.0's saved samples | LD underline recall, floor 0.53: average, first sample | LD underlining held, 0.80 | Misses |
|---|---|---|---|
| Both hold at least 70% of the coach's card in every sample | 0.526, 0.508 | 0.760 | 1, 3, 3b |
| Both hold at least 90% in every sample | 0.545, 0.536 | 0.791 | 3b |
| `ld-021` whole, `ld-006` as today | 0.543, 0.520 | 0.790 | 1, 3 in the first sample, 3b |
| Both whole in two samples, and as today in the first | 0.538, 0.499 | 0.793 | 3 in the first sample, 3b |

"At least" means that a sample already holding more keeps what it has. `ld-006` does in the first sample.

* **So a start rule passes only if both cards come out nearly whole every time,** from words like those already in 1.4.0, which are not followed.
* **Words aimed at two dev cards** would also say little about cards nobody has seen.

**Why not the line for impact cards alone:** on the saved answers it misses LD's floor in the first sample.

**What became of each of the three rules:**

| Rule | Recorded | Outcome |
|---|---|---|
| Length | Yes | Missed, and not adopted |
| Answers | No | Not adopted. It moves to the new task, which owns the coach's rule from now on |
| Uniqueness | No | Not adopted. It moves to the new task |

The new task also takes the start rule and the impact line. The PM files it and holds it until work on the newer model starts again. It starts from the proposed words, pass rules and costs in this report.

## The ruling, and what is built

### The rulings of 2026-12-27

| Who | Ruling |
|---|---|
| PM | The length line first and alone. A kritik does not get it, because the promotion gate would count kritik as guided, and no held-out kritik has a score |
| PM | Conditions on F1 and precision are added to the pass rule. Condition 7, on real cuts, is split and comes only after 1 to 6c pass |
| PM | The answers and uniqueness rules wait until `v1-e09-t78`'s candidate has its answer. 1.6.0's uniqueness paragraph is dropped. No trim, and no arm on Sonnet 4.6 |
| PM | 1.4.0's general rule about consequences stays as it is in this version |
| Coach | The line is approved, with one change: consequences belong only to impact cards |

### The words of 1.9.0

> A card is as long as the argument it holds. Some are a single paragraph, and some run section after section. Do not pad a short argument, and do not stop a long one because it is getting long. **The card is finished when it holds …** If the next
> paragraphs carry that same argument on, the card goes on, and a short aside does not end it when the argument comes back. If they turn to another claim, take up another objection, or go into detail the claim does not need, the card ends before them.
> Never cut more than the argument, and never stop partway through the warrant.

| Type | The sentence in bold goes on |
|---|---|
| Impact | the claim, the reasons and evidence the author gives for it, and every consequence the author draws from it. |
| Uniqueness, link, internal-link, answers | the claim, and the reasons and evidence the author gives for it. |
| Kritik, or no type | Not sent. They keep 1.4.0's line on 250 to 750 words |

The gate's own reader finds exactly the five types in it.

### What the coach's change means for the dev cards that stop early

Six dev cards that are not impact cards stop before the coach's end in some sample. I read what the coach's card holds after the tool's cut:

| Card | Type | Coach's words after the cut | What they are | Does the new sentence still ask for them? |
|---|---|---|---|---|
| `ld-013` | internal link | 54 | The outlook, and what success depends on | Not consequences. Neither sentence clearly asks for them |
| `ld-016` | link | 68 | **Consequences,** drawn as a closing lesson | No |
| `ld-020` | kritik | 275 | More of the same argument, and its conclusion | It gets no new line |
| `ld-021` | link | 864, in sample 5 | Mostly reasons and evidence. **The last 93 are consequences,** after an 18-word question | Yes, but for the end |
| `ld-023` | link | 128 | Replies by officials and a further figure | Not consequences. Neither sentence clearly asks for them |
| `pf-010` | answers | 174, in sample 4 | Evidence for the claim | Yes |

* **So the coach's text runs into consequences on two cards,** `ld-016` and `ld-021`. A cut that stops before them loses 68 and 93 words, or 111 with the question.
* **`ld-016` stays right even so:** its F1 is 0.958 today without them. `ld-021` would still hold about 90% of its card.
* **No limit was changed for this.** On `ld-013` and `ld-023` the new sentence may leave the cut where it is, so those two are less likely to improve.

### Where 1.4.0's general rule and the new line differ

Every card is still told by 1.4.0's general rule to run "through each reason, each piece of evidence and the consequence the author draws from them." For uniqueness, link, internal-link and answers cards, the new line now calls a card finished without the
consequences. The PM left the general rule alone in this version, so that only one line changes. **The recording shows that they do not end later than before:** [where they end](#where-the-four-other-types-end).

### The final pass rule

Three new samples, numbered 7, 8 and 9, are read against 1.4.0's saved samples 4, 5 and 6. All must hold. Each number is an average of three samples unless it says otherwise.

| # | Condition | 1.4.0 today |
|---|---|---|
| 1 | The 8 short cards: recall up by 0.10 or more | 0.399 |
| 2 | The same without `ld-017`: recall does not fall | 0.444 |
| 3 | Forecast over all 40 cards, on average and in **sample 7** alone: LD underline recall 0.53, and selection F1 0.68 for Policy, 0.70 for LD and 0.50 for PF | LD recall 0.521. LD F1 0.707, and 0.696 in its first sample |
| 3b | The LD dev cuts hold 0.80 of the coach's underlining | 0.738 |
| 4 | The 11 right cards: no F1 down by over 0.05 on average, and none over 0.10 below 1.4.0's lowest in any sample. `ld-009` and `ld-024` are read by their lowest sample alone | |
| 5 | The other 8 cards: no recall over 0.10 below 1.4.0's lowest in any sample | |
| 6 | The 7 long cards: at most 1,683 words a sample outside the coach's cards | 1,682.67 |
| 6b | The 8 short cards: precision 0.90 or more | 0.995 |
| 6c | All 27 cards: precision 0.848 or more, and F1 above 0.746 | 0.860 and 0.7456 |

* **It is a forecast and never the gate.** For the floors, prod's published held-out averages stand in for figures nobody has recorded. The other floors the gate reads are on underlining for Policy and PF, which cuts cannot show.
* **Condition 6 moved from 1,682 to 1,683, before any recording.** My first count was one word lower a sample than the runner's. With 1,682, 1.4.0 would have failed against itself by a fraction of a word.
* **In 6c, 0.848 is 1.4.0's lowest sample rounded up:** that sample is 0.8478. I kept the ruled number, so an arm at exactly that sample's figure would miss.
* **A forecast averages identical cuts.** A cut that matches a saved one takes the average of the matching samples. So sample 7 would read 0.499 for LD recall if 1.4.0 were read again, where that one sample alone had 0.502.

**What the rule does with two made-up arms:**

| Arm | Fails | Figures |
|---|---|---|
| 1.4.0 against itself | 1, 3 (LD recall on average and in sample 7, LD F1 in sample 7), 3b, and 6c's F1 | Every one is a gain it lacks |
| The coach's card and everything after it, on the seven short cards that can change | 6b and 6c's precision | Precision 0.831 on the short cards and 0.811 on all 27. Its recall there is 0.919 and its F1 0.833, so recall and F1 alone would pass it |

### `ld-020` is left out

1.9.0 sends a kritik word for word what 1.4.0 sends, and a test holds that. So its three saved answers stand as samples 7, 8 and 9, and it is not asked. The tool's saved-answer key includes the version number, so it would not find them by itself. A new option,
`--leave-out-card`, leaves the card out and says so in the report and its name, and the rule takes the saved ones. With 1.9.0 closed, nothing needs the kritik's cut on it.

## The proposal

This is the proposal as it was ruled on. Where it differs from [the ruling above](#the-ruling-and-what-is-built), the ruling stands. The table of [what each arm could reach](#lds-underlining-in-each-arms-cuts) was made again without `ld-020`.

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

| Arm | LD dev cards it can change | LD underlining held, now 0.738 | LD underline recall, floor 0.53: mean | In the first sample | Conditions 1 to 6c it would miss |
|---|---|---|---|---|---|
| 1.4.0, today | | 0.738 | 0.521 | 0.499 | 1, 3, 3b, 6c |
| Length line, `ld-017` whole and no other change | `ld-017` | 0.822 | 0.548 | 0.525 | 3, in the first sample |
| Length line, every card that stops early runs to the coach's end | `ld-013`, `ld-016`, `ld-017`, `ld-021`, `ld-023` | 0.874 | 0.568 | 0.538 | none |
| The same, but `ld-017` stays as it is | the other four | 0.790 | 0.542 | 0.512 | 1, 3, 3b |
| Answers rule | `ld-009` | 0.750 | 0.520 | 0.507 | 1, 3, 3b |
| Uniqueness start | `ld-024` | 0.738 | 0.521 | 0.498 | 1, 3, 3b |
| All three together | those above | 0.887 | 0.567 | 0.545 | none |

**`ld-020` is in none of these** (PM ruling, 2026-12-27): no arm here changes a kritik. The figures come from the committed rule, which is why some differ from the first table by a few thousandths.

* **The answers and uniqueness rules cannot bring LD to the floor.** `ld-009` is the only LD answers card, already whole in two samples of three, and the answers rule is not aimed at its late start. `ld-024` is already whole in all three. Both are worth
  testing for the coach's other fault, and neither should be recorded for LD's sake.
* **The length line can, but it needs more than `ld-017`** to be safe in every sample.
* **What it cannot reach** is the part lost before the start, on `ld-006`, `ld-009` and `ld-021`, and all that is lost on `ld-020`.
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
| `three-rules-for-card-select-are-tested` | Done | The length line is recorded and misses. By the PM's ruling the other two rules move to a new task |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before anything is built | PASS | [The proposal](#the-proposal) was committed at `bd30da7` and `2b47907`. The PM ruled on 2026-12-27, and the first prompt or code came after, in `4cb74ba` |
| ac2: each version differs from its base only in the text it tests | PASS for 1.9.0 | `pytest packages/debate_core/tests/application/test_card_select_length_line.py` → 7 passed. Seen failing first: 4 types failed on the first wording. The other two versions are not built, by the PM's ruling |
| ac3: each ruled arm recorded alone and read once | PASS | The length line, the only arm ruled to be recorded, was recorded by the coach on 2026-12-27 and read once: MISSES. The paired result is in [`card-span-length-line.md`](../data/card-span-length-line.md). Nothing is left to wait for, by the PM's ruling |
| ac4: the PM's ruling for each of the three recorded | PASS | [The ruling](#the-pms-ruling-on-the-result): length missed, and answers and uniqueness not recorded. None is adopted. The new task the PM files owns the coach's answers rule |
| Node: `uv run pytest tests/evals/card_spans -k "select or selection"` | PASS | 344 passed |

The Goal is Succeeded, closed as a recorded miss. It means that the question was answered, and not that a version passed.

## Files changed

* `prompts/card/select@1.9.0.md`, `prompts/prompts.lock.json`: the new version and its lock entry.
* `scripts/run_card_span_eval.py`: `--leave-out-card`, for `--cuts-only` alone.
* `tests/evals/card_spans/`: the pass rule, its reader and their tests, and the tests of the new option.
* `tests/evals/baselines/card_cuts/`: 1.4.0's saved cuts on golden set version 3, samples 4, 5 and 6, and 1.9.0's samples 7, 8 and 9, as counts.
* `packages/debate_core/tests/application/test_card_select_length_line.py`: the wording by type.
* `docs/data/card-span-length-line.md`: the paired result.
* `plan_specs/`: the ruling, in this task's own spec.
* `docs/session-reports/`: this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 45 cases: 33 for the rule, 7 for the wording by type, 5 for the option | 0 | about 3 |

**Why more than 25:** 19 of the 33 are one table that puts each ruled limit just past its edge, and 8 are one table of reports the rule must refuse. Each takes milliseconds.

**Planted breaks:** 18, and the tests caught 15 at first. The three they missed were a card that varies being read on average too, words outside averaged over cards, and `ld-017` left in condition 2. The tests now catch all 18.

**Checks:**

| Command | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, under `hard_stop.py 600` | PASS: 8,686 passed and 2 expected failures in 5 min 28 s, then 1 slow test in 21 s |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports` | PASS: 0 errors, 24 contracts kept |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py` | PASS |
| The new line against the 27 dev sources and the 44 real ones, any five words in a row | None shared |

**After the recording** only documents and saved counts changed, and no code, so the affected set was not run again. `tests/evals/card_spans` and the wording tests: 1,027 passed. `tests/docs`, `tests/specs` and the tests of the document scripts: 498 passed. The reader gives the coach's table from the committed reports.

**Left to the pull request's CI:** 6 files, 31 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`.

**The block, tried with a stand-in for the model.** The runner, budget guard, usage log and reader were the real ones, in a scratch folder. Only the provider's network call was replaced, by 1.4.0's saved dev answers.

| Case | Result |
|---|---|
| All goes well | 78 calls in three samples, the table, one verdict, SUCCESS |
| The provider fails at call 40 | STOP at sample 8. Pasted again, it reuses all 39 paid answers and finishes, then SUCCESS |
| Each call bills four times as much | The guard refuses the next call at $0.81 of $1.00, then STOP |
| Under $3.00 left, a Wednesday, a `DEBATE_` override, or an uncommitted change | STOP with its reason, and no call |

## Deviations from the spec

* **The needs and types of the real cuts were not in the files,** as the PM's first order asked. The PM has since put them on the coach's Mac: 45 needs, and a type on 13. They are not opened yet, since the real cuts come after step 1.
* **Condition 6 reads 1,683 and not 1,682.** [Why](#the-final-pass-rule).

## Decisions and assumptions

* **One reader sorted the extra text of the real cuts,** and the coach's text after the short cuts. Another reader might sort a few passages differently.
* **A refused cut scores 0 everywhere,** as in the gate. The rule adds no condition of its own for refusals, and the reader prints how many there were.
* **1.9.0 is the next free number.** If `v1-e09-t70` needs a `card.select` version, it takes the one after.
* **This branch is behind dev** by `v1-e09-t54`'s merge, which added `card.markup` 2.3.0. It touches the same lock file in another place. Nothing in this recording reads it.

## Operator follow-ups

**None now.** The block for step 1 was run on 2026-12-27 and ended with SUCCESS. It is in this report at commit `519de58`. The saved answers are on the coach's Mac, in `~/.debate-intelligence/t61-length-line`.

## Follow-up work

* A second claim in the same article: `v1-e09-t83`, filed by the PM.
* Untyped cuts on a newer version: `v1-e09-t73`.
* The answers and uniqueness rules, the start rule and the line for impact cards alone: a new task, which the PM files and holds. The words, pass rules and costs of the first two are [as proposed](#rule-1-when-an-answers-card-stops). The other two have only [the figures above](#what-the-answers-saved-say-about-other-versions).
* `v1-e09-t78`: held. The PM changes its spec.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at `dffee04`: closed as a recorded miss. This does not mean that a version passed.

* **The reading holds.** I ran the committed reader on the three committed reports and got the same table: conditions 1, 2, 3, 3b, 5, 6 and 6c miss. Neither the rule nor any code changed after the recording. `card.select` 1.9.0 is pinned nowhere, and no real cuts are run.
* **The closing commit** changes only this report and this task's spec. The ruling on each of the three rules is recorded as given, and the four figures are marked as worked out after the result. The two figures for cards cut to exactly 70% are the session's own; I did not work them out again. They change nothing.
* **Joined with today's dev** (`8de4a6b7`), it merges without a conflict, and 1,455 card-span, spec and document tests pass.
* **Left to the pull request's CI:** `tests/smoke` and the CLI's `bucket_mode` tests. They must be green before the merge.
* **Left to the PM:** the new task that owns the coach's answers rule, and holding `v1-e09-t78`. Both go in the next PM batch, which merges after this.
