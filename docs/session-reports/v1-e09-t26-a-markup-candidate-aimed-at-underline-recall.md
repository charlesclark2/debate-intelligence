# Session report: v1-e09-t26-a-markup-candidate-aimed-at-underline-recall

| | |
|---|---|
| Task | `v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` — A card.markup candidate that underlines the right sentences, at about the coach's density |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t26-a-markup-candidate-aimed-at-underline-recall.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t26-a-markup-candidate-aimed-at-underline-recall.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**No arm passes on dev, so nothing went to held-out, and dev stays on card.markup 2.0.0 with Sonnet 4.6.** The figures are
with the PM, as ruled. They are in
[the comparison](../data/card-span-markup-right-sentences.md), and the PM's questions are [below](#questions-for-the-pm).

| On the 20 dev cards | 2.0.0 now | Sonnet 4.6 | Sonnet 5.5 | Sonnet 5.6 |
|---|---|---|---|---|
| Precision | 0.473 | 0.503 | 0.584 | 0.563 |
| Recall | 0.606 | 0.569 | **0.478** | **0.508** |
| F1 | 0.489 | **0.483** | **0.487** | **0.484** |
| Average share, refused cuts left out, beside the coach's 0.50 | 0.574 | 0.510 | 0.374 | 0.401 |

Bold misses its condition.

* **Every model got more precise and lost as much in recall.** Told to leave out what the card does not need, each also
  left out sentences the coach kept.
* **The recordings cost $4.47,** and the stopped run of 2.1.0 $0.74 more.
* **2.1.0 is not a tested version.** Its one recording was stopped and written off. 2.2.0 is 2.1.0 plus one line on the
  rationale's length, and with it no first answer in 180 ran over the limit.
* **The seven conditions were committed before the prompt existed** (`16e9ebd`, then `aa70752`), and never changed.
* **Nothing moves dev or prod.** The Goal is Succeeded: ac3 says the figures go to the PM when no arm passes on dev.

## The rulings of 2026-12-23

| Subject | Ruling | Where it is |
|---|---|---|
| Share | 0.35 to 0.55. The coach's 0.50 is a target and not a ceiling, and precision decides | Condition 4 |
| Conditions | The seven, in place of `v1-e09-t13`'s Q6, committed before any recording and not changed after | `markup_choice_rule.py` |
| Arms | One wording on Sonnet 4.6 and Sonnet 5.5 at medium. **The coach then added Sonnet 5.6 at medium** as a third dev arm, always sent explicitly, with its cut-off answers counted | Section 2 |
| Baseline | `v1-e09-t18`'s 2.0.0 samples 4 to 6, held-out included | Section 3 |
| Samples | Three an arm on dev, then three on held-out for the best | Section 5 |
| Which arm | The highest F1. When others are within 0.02, Sonnet 4.6 if it is one of them, else the cheapest | `markup_choice_rule.py` |
| No arm meets conditions 1 to 5 on dev | Stop, and bring the figures to the PM | |
| Budget | **The coach accepts going over $10 a day:** a block may set $20 for its own commands. The monthly $100 stays, and $3 is kept for the coach | The blocks |
| Days | Any day, for a recording that writes only to the Mac. All three dev arms may run today | |
| Re-underlined cards | They stay with `v1-e09-t39` | |
| Two files, and the spec | Accepted, and amended on this branch | The spec |
| **After the first recording stopped:** the version | 2.2.0, which is 2.1.0 plus one line on the rationale's length, for all three arms from sample 4. 2.1.0 stays released and unused | "What was built" |
| The caps | $1.25 a sample on Sonnet 4.6. 5.5 stays at $1.75 and 5.6 at $3.00 | The blocks |
| Over-long answers | Counted for each arm, with the repaired and the refused. More than three in an arm's sample 4 stops it before sample 5 | The blocks |
| What does not change | The seven conditions, the band, the baseline, and the 1,000-character limit in code | |

## The coach's answer

Asked in this session on 2026-12-23, beside the figures in the next section. The coach's words, unedited:

> 1. Honestly, there isn't a distinct standard for the amount of a card which should be underlined. At the minimum, it
>    should include the claim and warrant behind a given card's intended tagline. A good card is usually around 50% of
>    the selection.
> 2. Yes, longer selected cards tend to have less underlining because claims and warrants are being derived from
>    multiple paragraphs. Uniqueness cards also tend to have less underlined because they're trying to describe the
>    state of the status quo. Kritik cards tend to have more underlining.
> 3. The tool should probably aim for my answer. I notice some which are off right now: Answers has way too wide of a
>    range, but I'd argue it's probably closer to 50%. The others seem fine on their length targets, but we should
>    prioritize the right sentences in a card being underlined rather than a pure numerical amount.

Question 1 was how much of a card should be underlined. Question 2 was whether that differs by type or length.
Question 3 was which the tool should aim for if the answer differs from the golden cards: the answer, or the cards.

**What the coach was shown:** the share of each golden card's words the coach underlined, on all 30 cards.

| Card type | Cards | Average | Lowest to highest | Typical length |
|---|---|---|---|---|
| Uniqueness | 3 | 52% | 42% to 67% | 429 words |
| Answers | 9 | 41% | 4% to 74% | 355 words |
| Link | 6 | 36% | 16% to 47% | 693 words |
| Impact | 7 | 32% | 14% to 51% | 446 words |
| Internal link | 5 | 32% | 13% to 48% | 622 words |
| **All** | **30** | **38%** | **4% to 74%** | |

By length: 50% on the ten shortest cards (117 to 355 words), 34% on the middle ten (364 to 623), 29% on the ten
longest (625 to 2,020).

**Where the answer and the golden cards disagree:**

* **Amount.** The coach says about 50%, and the golden cards average 38%. The scores are taken against the cards.
* **Uniqueness.** The coach says less, and the three golden cards have the most. Three cards settle nothing.
* **Answers.** The coach says nearer 50%. `pf-010`, at 4%, is one of the four weak cards `v1-e09-t39` holds.
* **Kritik.** The coach says more. The golden set has none.

## Proposal, as ruled

Sections 1, 3 and 6 are as proposed. Sections 2, 4, 5 and 7 carry the rulings.

### 1. Where 2.0.0 over-underlines

Measured offline on the 89 cuts it did not refuse, from `v1-e09-t18`'s saved answers. "Extra" is a word the tool
underlined and the coach did not. "Coach" is the coach's underlining inside the tool's own cut.

**It is mostly whole sentences the coach skipped.**

| Where the extra words are | Share of them | Dev only |
|---|---|---|
| Sentences in the coach's card that the coach left bare | 49% | 43% |
| Sentences the coach did not cut at all | 26% | 25% |
| Sentences the coach underlined in part | 25% | 32% |

* **It marks whole sentences almost always:** 726 of the 788 it marked. The coach underlined only part of 241 of the
  788, and the tool marked 209 of those whole.
* **The second row starts in card.select,** which cut passages the coach did not. Markup can only leave them bare.

| Card type | Cards | Tool | Coach | Precision | Recall | Extra words in sentences the coach left bare or uncut |
|---|---|---|---|---|---|---|
| Internal link | 5 | 0.63 | 0.48 | 0.59 | 0.70 | 75% |
| Impact | 7 | 0.61 | 0.38 | 0.52 | 0.47 | 77% |
| Answers | 9 | 0.56 | 0.29 | 0.42 | 0.66 | 81% |
| Link | 6 | 0.48 | 0.33 | 0.49 | 0.53 | 58% |
| Uniqueness | 3 | 0.36 | 0.26 | 0.48 | 0.57 | 92% |

| Length of the tool's cut | Cuts | Tool | Coach | Precision | Extra words in sentences the coach left bare or uncut |
|---|---|---|---|---|---|
| Under 300 words | 31 | 0.69 | 0.42 | 0.56 | 60% |
| 300 to 499 | 29 | 0.49 | 0.27 | 0.44 | 81% |
| 500 or more | 29 | 0.43 | 0.28 | 0.40 | 77% |

* **Short cuts are the only group well over the coach's 50%.** Longer cuts are under it, but less precise.
* **No few cards cause it.** The largest holds 7% of the extra words.

**What fixing each part would be worth,** scored on the same answers:

| Underlining | Precision | Recall | F1 | Share underlined |
|---|---|---|---|---|
| 2.0.0 as recorded | 0.484 | 0.585 | 0.490 | 0.55 |
| Every sentence the coach left bare or uncut, dropped | 0.766 | 0.585 | 0.629 | 0.34 |
| Partly underlined sentences trimmed to the coach's words | 0.571 | 0.585 | 0.531 | 0.48 |
| Sentences dropped at random, to the coach's 50% | 0.487 | 0.536 | 0.473 | 0.51 |
| Every word of the cut | 0.347 | 0.774 | 0.442 | 1.00 |

**Choosing sentences is worth over three times what trimming them is.** Underlining less at random makes F1 worse and
leaves precision where it was. The pass rule below is built on that.

### 2. The arms

| Arm | Prompt | Model | Why |
|---|---|---|---|
| Wording only | card.markup 2.2.0 | Sonnet 4.6, dev's route | The cheapest, and dev's route would not move |
| Wording and model | card.markup 2.2.0 | Sonnet 5.5, effort medium | The best evidence of a model that picks better: on 1.3.0 its held-out underline precision was 0.602 against Sonnet 4.6's 0.435 on 1.1.0, resolved, on version 1 of the set |
| Wording and the newest model | card.markup 2.2.0 | Sonnet 5.6, effort medium | The coach's decision. No markup was ever recorded on it, and in `v1-e09-t36` it selected no better than 5.5 |

**One wording, from 2.0.0, changing only the lines on what and how much to underline:**

* Find the tag's claim and its warrant first, and underline the sentences that carry them, wherever they are.
* Leave a sentence bare when it only gives background, repeats a point or introduces a source. In a long card, whole
  paragraphs may stay bare.
* Underline a phrase, not the sentence, when only part of it carries the argument.
* "Usually less than half" becomes the coach's "usually around half", less in a long card, and never a quota.

The highlight lines, the labels, the answer format and the sentence rule stay 2.0.0's.

**Left out, and why:**

* **2.0.0's own wording on 5.5, and effort high.** They would explain a result, not change the decision.
* **Card types.** card.markup is not told the type, so this would need code. The set has three uniqueness cards and no
  kritik card to test it on.
* **A code check that asks again outside a set share.** The coach puts the right sentences before the number.

### 3. The baseline

**Yes: the committed golden-2 samples 4 to 6 of 2.0.0 can serve, held-out included.** Nothing needs recording again.

* All three replayed figure for figure from this checkout on 2026-12-23.
* They hold all 30 cards three times on version 2, with dev's typed card.select (1.4.0, Sonnet 5.5, effort high).
* Candidate sample N reuses baseline sample N's cuts through `--reuse`, so both arms mark up the same passages and only
  markup is paid for.
* **Limits:** they were recorded on 2026-12-23, so a later change on a provider's side would count as the
  candidate's. They cover typed cuts only.

### 4. The pass rule

Fixed before any recording. Paired on all 30 cards, three samples each, with 95% intervals by article.

| | Condition | Baseline | Where the number comes from |
|---|---|---|---|
| 1 | Underline precision is up, its interval above zero | 0.484 | Underlining less at random leaves it unchanged, so only better choices raise it |
| 2 | Underline F1 is not below the baseline's | 0.490 | Every word of the cut scores 0.442, so this also beats that |
| 3 | Underline recall falls by at most 0.05 | 0.585 | What thinning at random to the coach's 50% costs. It keeps about three quarters of the gain over 1.1.0's 0.375 |
| 4 | The average share underlined is 0.35 to 0.55 | 0.553 | The PM's band around the coach's 50%, which is reported beside it. 0.35 is what the coach underlined in the same cuts |
| 5 | At most 2 of 30 cards are over three quarters underlined | 5 | Stops a good average from hiding full cards |
| 6 | On held-out, neither precision nor F1 is below the baseline's | 0.508, 0.492 | As `v1-e09-t18`'s clause 4 |
| 7 | At most 3 of 90 cuts refused, and no unsupported text | 1, 0 | As `v1-e09-t18`'s clause 6 |

* **Condition 1 needs a rise of about 0.03 to 0.05.** Differences between samples of the same prompt imply an interval
  of at least ±0.03 at three samples an arm, and `v1-e09-t18`'s was ±0.046.
* **Passing puts a dev move to the PM.** It moves nothing.
* **Also reported, never judged:** highlighting, selection F1, stretches ending mid-sentence, scores by type and length,
  and the scores without `pf-010`.

**`v1-e09-t13`'s Q6, derived again the same way on version 2, is not used,** by the PM's ruling. It would have been: held-out underline
recall at least 0.543, selection F1 at least 0.652 (0.662 minus 0.01), refused at most 1 of 90, unsupported text 0. A
precision fall over 0.10 goes to the PM. It allows no recall to be traded for
better choices, does not look at density, and its selection F1 test is empty when both arms share their cuts.

### 5. Samples, cost, time and budget

| Step | Calls | Cost | Time | Cap a sample | Day |
|---|---|---|---|---|---|
| Dev, Sonnet 4.6: 20 cards, three samples | 60 | $1.75 to $2.05 | 7 minutes | $1.25 | 2026-12-23 |
| Dev, Sonnet 5.5 | 60 | $1.80 to $3.70 | 15 to 30 minutes | $1.75 | 2026-12-23 |
| Dev, Sonnet 5.6 | 60 | $3.20 to $6.70 | 30 to 75 minutes | $3.00 | 2026-12-24 |
| **Dev, all three** | **180, plus repairs** | **$6.75 to $12.45** | **about 1 to 2 hours** | | |
| Held-out, the best arm: 10 cards, three samples | 30 | $0.90 to $3.40 | 4 to 40 minutes | Set with its block | After dev |
| **Total left** | **210, plus repairs** | **$7.65 to $15.85** | **about 1 to 2.5 hours** | | |

These were the estimates. Dev cost $1.53, $1.11 and $1.83, which is $4.47, and held-out was not recorded. The $0.74 spent
on 2.1.0 is not in the table.

* **Sonnet 4.6's cost is measured** on 2.1.0's 17 first answers, $0.029 each. The top of the range adds nine repairs.
* **Sonnet 5.5's are estimates:** it has never answered in this format. The range runs from its 1.1.0 answers (2,015
  output tokens) to its 1.3.0 answers (4,681).
* **Sonnet 5.6's are rougher:** 5.5's range times 2.2, how much more it wrote than 5.5 on card.select at high. Its first
  sample will show the real cost.
* **Which arm goes to held-out** is read from dev alone: conditions 1 to 5 on the averages, with no interval, and at most
  1 of 20 cards over three quarters underlined.

**Dev's budget, read at 02:15 on 2026-12-23, after the stopped run:** $11.97 is left of the day's $20, and $14.99 in the
month to date. With $3 kept for the coach's cutting, $8.97 is free today. Card cutting used $1.13 of it since 02:04, so
it can be lower by the morning.

* **Sonnet 4.6 and 5.5 fit today:** $5.75 at the top of their ranges. If every sample reached its cap they would need
  $9.00, and the last one would then wait.
* **Sonnet 5.6 waits for 2026-12-24.** The three arms together could cost $12.45, which is more than $8.97.
* **On 2026-12-24** the day has $20 again, and the month to date gains $3.23. Held-out can follow 5.6 that day if the room
  is there, and otherwise the day after.
* **Each sample starts only when its cap and $3 are both left,** today and in the month to date. So if the coach cuts more
  cards first, a block stops before a sample and does not overspend.

**Read again at 20:00 on 2026-12-24, after block 1:** $18.47 is left of the day's $20 and $16.69 in the month to date, so
$13.69 is free after the coach's $3. Sonnet 5.5 and 5.6 together cost up to $10.40, so both can run that evening. After block 2, at 20:07, $17.36 and $15.58.

### 6. The cards the coach re-underlined

**Recommended: do not score on them here.**

* **Only one is in the golden set,** `ld-019`, and it already counts. The other cards of the PM's audit are not in the
  repository, and I have not read them.
* **They lean towards the tool.** The coach started from the tool's underlining, so what was left alone may be
  agreement or only not changed.
* Each needs a saved page, a name review and a fixture, which is `v1-e09-t39`'s work. Added there, for underlining only,
  they would help the next comparison.

### 7. Files outside the spec's packages

| File | Change | When |
|---|---|---|
| `packages/debate_core/src/debate_core/application/card_selection.py` | An entry each: 2.1.0 and 2.2.0 use sentence rule 1. Without it the version is refused before any call | With the prompt |
| `packages/debate_core/tests/evidence/test_labelled_markup.py` | One existing test lists the labelled versions as 2.0.0 alone. In the spec's packages, but outside this task's test limit | With the prompt |
| `config/profiles/dev.toml`, and the setting's test | The version dev marks up with | Only on a ruling to move dev |
| `config/model_routing.dev.yaml`, `candidate_routing.claude-5-6.yaml` and their tests | A card.markup route | Only if the 5.5 or 5.6 arm wins and the PM moves dev |

* `v1-e42-t03` and `v1-e41-t40` had both merged before the sync, and neither edit here is cut job code.
* The 5.5 and 5.6 arms' routing files are copies outside the checkout, as `v1-e09-t36` did. The committed 5.5 file sends
  card.select at effort medium, which is not dev's, and the committed 5.6 file moves card.select.
* The rule and its table go in a module of their own in `tests/evals/card_spans`, so no script changes.

**New tests, two:**

| Test | What it protects |
|---|---|
| Each condition fails alone just past its edge | A rule that passes a candidate it should not |
| 2.2.0 differs from 2.0.0 only in the underlining lines and the one line on the rationale | A change to highlighting or the answer format slipping in |

## What was built

* **`prompts/card/markup@2.1.0.md`,** from 2.0.0. One line on underlining became five: start from the tag's claim and its
  warrant; leave a sentence bare unless the card would prove its tag less well without it; take a phrase when only part
  of a sentence is needed; let whole paragraphs of a long card stay bare; and about half as a guide, never a quota.
* **`tests/evals/card_spans/markup_choice_rule.py`,** the seven conditions and dev's choice of arm. It reads reports
  alone, and refuses an arm that marked up other cuts, lacks a sample or was scored on another golden set. On the
  committed reports it gives `v1-e09-t18`'s published figures.
* **`prompts/card/markup@2.2.0.md`,** the candidate: 2.1.0 plus one line on the rationale's length.
* **`tests/evals/card_spans/markup_first_answers.py`,** which counts a sample's over-long, cut-off, repaired and refused
  answers, and stops a block after sample 4 when more than three ran over.
* **Two entries in `card_selection.py`,** so 2.1.0 and 2.2.0 are shown with sentence rule 1.

**2.2.0 against 2.1.0, in full.** The model is sent only what follows the second `---`, where the one difference is the
added line. The rest is the version number and its changelog, which the model never sees.

```diff
--- a/prompts/card/markup@2.1.0.md
+++ b/prompts/card/markup@2.2.0.md
@@ -1,6 +1,6 @@
 ---
 prompt_id: card.markup
-version: 2.1.0
+version: 2.2.0
 status: released
 task_class: complex_reasoning
 output_schema: debate_core.evidence.labelled_markup_contract.LabelledMarkup
@@ -29,6 +29,12 @@ changelog:
       v1-e09-t26, from 2.0.0. Underlining starts from the tag's claim and its warrant, a sentence the
       card does not need is left bare, and about half is a guide, never a quota (the coach's answer of
       2026-12-23). The highlight lines, the labels and the answer are 2.0.0's. Sentence rule version 1.
+  - version: 2.2.0
+    date: 2026-12-23
+    summary: >-
+      v1-e09-t26, from 2.1.0, which is not a tested version: over half of its first answers ran past
+      the rationale's 1,000 characters, and its one recording was stopped partway and written off.
+      One line is added, asking for a short rationale. All else is 2.1.0's. Sentence rule version 1.
 ---
 <!-- system -->
 You help high school debaters mark up evidence cards. A card's evidence has already been chosen. In a round the debater does not read the whole card aloud: they read only its highlighted words, in order, and those few words must make the card's argument. You choose which words are highlighted (read aloud) and which are underlined (the argument the highlighted words sit in). You never write or copy the words themselves: you name them by their labels, and the marks are applied to the stored source afterwards.
@@ -57,6 +63,7 @@ How much to mark:
 - Never highlight a whole sentence when a few of its words carry it, and never highlight the whole card.
 
 Write the rationale in your own words. Never copy a phrase from the source into it: refer to the evidence only by its labels.
+Keep the rationale to two or three sentences, well under 1,000 characters in all.
 
 Answer by calling the tool once.
 <!-- user -->
```

**The wording comes from the dev cards only.** Seven dev cards were read beside the coach's and the tool's marks, with
held-out cards left out by the script. The new lines share no run of five words with any dev article or tag. Held-out was
not checked for this, because that would open it.

### The recording blocks, rehearsed

Run exactly as printed below, with a scratch home folder, every socket blocked, and stand-ins for `aws` and the models:

| Case | What it did |
|---|---|
| Each arm, everything in place | `exit=0` on samples 4, 5 and 6. Every replay reproduced its recording |
| What was asked | 60 markups an arm with 2.2.0, on the right model and effort. All cuts came from the baseline |
| Three over-long answers in every sample (Sonnet 4.6) | Counted, and all three samples ran |
| Four over-long answers in sample 4 (Sonnet 5.5) | `STOP` before sample 5. Run again, it stops again and asks nothing |
| An answer cut off at max_tokens (Sonnet 5.6) | Saved, sent for repair and counted |
| A sample missing one answer, then run again | Asked only for that one |
| Another `DEBATE_` setting, or the daily budget at another value | `STOP`, naming it |
| No AWS session | `STOP`, with the sign-in command |
| Too little budget (rehearsed with 2.1.0's blocks, the same check) | `STOP before sample 4` |
| The counter on real saved answers | 2.1.0's stopped sample: 9 of 17 over, and it stops. 2.0.0's sample 6: 1 of 30 over, 4 repaired, 1 refused, as its report says |

**Not tested, because it needs a live call:** the AWS session, the Claude API key, and how well any model answers the
new wording. The rehearsal's scores are invented.

### The first recording, stopped on 2026-12-23

The operator ran block 1 (Sonnet 4.6 on dev). Sample 4 stopped at `exit=2` on its 1.00 USD cap, and samples 5 and 6 did
not start. It spent 0.735 USD: 0.497 on 17 first answers and 0.238 on 8 repairs. No answer was cut off at `max_tokens`.

* **Cause: the rationale was too long.** Its limit is 1,000 characters. In 9 of the 17 first answers it ran from 1,009 to
  1,380, and that was the only fault the first check found. Seven were repaired, and the cap stopped the repair of
  `policy-006`. `pf-024` was refused: its repaired answer named a word its sentence does not have, and an answer is
  repaired only once.
* **2.0.0 was already near the limit:** its longest rationales in samples 4, 5 and 6 are 908, 964 and 1,034 characters,
  and 1 of its 90 first answers was over. Neither version tells the model the limit. That 2.1.0's longer instructions
  make the model explain itself at more length is inferred, not tested.
* **Partial scores were seen before any fix.** On the 15 cards that finished and were not refused, against 2.0.0's sample 4
  on the same cards: precision 0.434 to 0.456, recall 0.587 to 0.616, average share 0.586 to 0.560. This is part of one
  sample, so it decides nothing.

**By the PM's ruling of the same day** this run is written off and counts toward nothing, and 2.2.0 replaces 2.1.0. The
seven conditions have not changed. 2.2.0's answers are saved in a folder of their own, so none of 2.1.0's can be reused.

### Dev, Sonnet 4.6, recorded on 2026-12-24

Three samples of 20 cards with 2.2.0, each `exit=0`, for $1.53. The reports are dated 2026-12-25, because they use UTC.

| | Condition on dev | 2.0.0 to 2.2.0 | Holds |
|---|---|---|---|
| 1 | Underline precision is up | 0.473 to 0.503: +0.030 (-0.007 to +0.072) | Yes |
| 2 | Underline F1 is not below | 0.489 to 0.483: -0.006 (-0.028 to +0.018) | **No** |
| 3 | Underline recall falls by at most 0.05 | 0.606 to 0.569: -0.037 (-0.089 to +0.018) | Yes |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.510 | Yes |
| 5 | At most 1 of 20 cards over three quarters underlined | 1 | Yes |

* **This arm does not go to held-out.** The F1 fall is small and its interval spans zero, but the condition asks for no
  fall and was fixed before the recording.
* **The rationale's line worked.** No first answer ran over the limit in 60, and the longest was 699 characters.

### Dev, Sonnet 5.5 at medium, recorded on 2026-12-24

Three samples of 20 cards with 2.2.0, each `exit=0`, for $1.11, in under 8 minutes.

| | Condition on dev | 2.0.0 to 2.2.0 | Holds |
|---|---|---|---|
| 1 | Underline precision is up | 0.473 to 0.584: +0.111 (+0.070 to +0.154) | Yes |
| 2 | Underline F1 is not below | 0.489 to 0.487: -0.002 (-0.031 to +0.026) | **No** |
| 3 | Underline recall falls by at most 0.05 | 0.606 to 0.478: -0.127 (-0.168 to -0.087) | **No** |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.374 | Yes |
| 5 | At most 1 of 20 cards over three quarters underlined | 0 | Yes |

* **This arm does not go to held-out.** The gain in precision is clear and so is the loss in recall: more of what it
  underlines is the coach's, and it leaves out more of what the coach underlined.

### Dev, Sonnet 5.6 at medium, recorded on 2026-12-24

Three samples of 20 cards with 2.2.0, each `exit=0`, for $1.83.

| | Condition on dev | 2.0.0 to 2.2.0 | Holds |
|---|---|---|---|
| 1 | Underline precision is up | 0.473 to 0.563: +0.091 (+0.057 to +0.122) | Yes |
| 2 | Underline F1 is not below | 0.489 to 0.484: -0.005 (-0.033 to +0.022) | **No** |
| 3 | Underline recall falls by at most 0.05 | 0.606 to 0.508: -0.097 (-0.139 to -0.056) | **No** |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.401 | Yes |
| 5 | At most 1 of 20 cards over three quarters underlined | 0 | Yes |

**The ruled choice over all three arms:** `To held-out: none. No arm meets conditions 1 to 5`.

### Each arm's first answers

| Arm | First answers | Over the rationale limit | Cut off at max_tokens | Repaired | Refused |
|---|---|---|---|---|---|
| Sonnet 4.6 | 60 | 0 | 0 | 2 | 0 |
| Sonnet 5.5 at medium | 60 | 0 | 0 | 5 | 0 |
| Sonnet 5.6 at medium | 60 | 0 | 0 | 0 | 0 |

### Questions for the PM

1. **Does dev stay on 2.0.0 with Sonnet 4.6?** Recommended: yes. No arm passed, and the conditions were fixed first.
2. **What should follow?** On Sonnet 5.6, stretching each underlined phrase to its whole sentence in code would meet all five
   dev conditions: precision 0.519, recall 0.567, F1 0.493, share 0.489. It was found afterwards, on the same 20 cards, and
   its F1 gain is 0.004, so it is a lead and not a result.
   * **A. A small new task tests it,** with its rule fixed first. The dev answers are saved, and three held-out samples cost
     about $1. Recommended, because it comes closest to the coach's answer: about half the card, in better-chosen sentences.
   * **B. Work on the cut instead.** A fifth of the coach's underlining is outside the tool's cut, and long cards score 0.36
     in F1 against 0.61 for shorter ones.
   * **C. Neither now.**

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-markup-candidate-aimed-at-underline-recall` | Done, tests pass | Recorded on dev on three models. No arm passed |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: each new version is registered and locked, with tests shown failing first | PASS | Red, then green: 10 of the rule's 12 cases failed with every condition made to hold; the version test failed with 2.1.0 unregistered; the lock check named it unlocked; the wording test failed with a highlight line changed. For 2.2.0 the version tests and the lock check failed before it was listed and locked, and the wording test failed with one highlight number changed. No earlier version changes |
| ac2: before any recording, the coach's answer is recorded and the PM has ruled | PASS | Both are above, and in the spec |
| ac3: the arms are recorded, compared and read against the ruled conditions; when none meets them on dev, the figures go to the PM | PASS | Nine dev reports, three an arm, each replayed offline and reproduced. No arm meets conditions 1 to 5, so held-out was not recorded, and the figures are above and in the comparison page |
| Node: `pytest tests/evals/card_spans -k markup` | PASS | 227 passed in 7 s |

## Checks run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | Run again with 2.2.0: exit 0. 200 test files, 7,078 passed in 357 s; then 4 slow files, 12 passed in 21 s |
| After the recordings, with the nine reports added: `pytest tests/evals/card_spans` with the promotion manifest's tests, and the tests of the spec and document checks | 668 passed and 524 passed |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py` | All pass. 24 contracts kept |
| `lock_prompts.py --check`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| `run_card_span_eval.py --as-recorded` on the three committed 2.0.0 samples | Each reproduces its report |

**Left to CI:** 13 test files, 183 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. `ci` must be green before the merge.

**Tests added: 2, in 13 cases. Removed: 0. Seconds added: 0.2.**

## Files changed

* **`prompts/card`, `prompts.lock.json`:** 2.1.0 and 2.2.0, and their lock entries.
* **`packages/debate_core`:** two entries in `card_selection.py`, and `test_labelled_markup.py`.
* **`tests/evals/card_spans`:** the rule, its test file and the first-answer counter.
* **`tests/evals/baselines/card_spans`:** the nine dev reports. `test_card_span_runner.py` lists them.
* **`plan_specs`:** this task's spec, amended with the rulings. **`docs`:** this report,
  `card-span-markup-right-sentences.md` (new) and `card-span-committed-reports.md`.

## Deviations from the spec

* **`test_labelled_markup.py` changed by three lines, where the ruling said one.** Two list the labelled versions, and one
  used 2.1.0 as its example of an unknown version, which is now 2.99.0.
* **One file more than the PM was told of:** `markup_first_answers.py`, in the spec's packages, for the ruled counts and
  the stop after sample 4. It has no test of its own. The rehearsal ran it on both sides of the limit.

## Decisions and assumptions

* **Held-out was looked at.** Section 1's totals include the held-out cards. The wording will be written from the dev
  cards, which show the same pattern: 68% of dev's extra words are in sentences the coach left bare or uncut.
* **The shares by type and length count words,** and the scores and the shares beside them in the "worth" table count
  characters, as the harness does. The two agree to within 0.01 on the averages.

## Operator follow-ups

**All three are done, on 2026-12-24, and nothing is left to run.** Everything goes under
`~/.debate-intelligence/t26-markup-2.2.0/`, and nothing in the repository changes. All three blocks check for an AWS
session, and blocks 2 and 3 also need the Claude API key.

**Success, for each:** `sample 4 exit=0`, `sample 5 exit=0` and `sample 6 exit=0`, with no `STOP`. Paste back everything
it prints.

* **`STOP`** says why, and no further call is made.
* **`STOP: more than 3 first answers ran over the limit`:** the shorter rationale did not work on that model. Paste it, and
  do not run the block again.
* **`exit=1`:** a card quoted text its source does not hold. Paste it, and stop.
* **`exit=2`:** it stopped before scoring, and the line above says why. Paste it.
* **If it is interrupted, or stops for budget,** run the same block again. Saved answers are reused, not paid for twice.
* **`failed validation and was repaired`** is a warning, not a failure.

### 1. Dev, Sonnet 4.6

**Done on 2026-12-24.** About $1.75 to $2.05 and 7 minutes. Each sample is capped at $1.25 and needs $4.25 left.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
T=${HOME}/.debate-intelligence/t26-markup-2.2.0
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${W}/config/model_routing.dev.yaml
if env | grep '^DEBATE_' | grep -qvx 'DEBATE_MODELS__BUDGET_USD_DAILY=20'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vx 'DEBATE_MODELS__BUDGET_USD_DAILY=20' | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  for N in 4 5 6; do
    C=${T}/cuts-sample-${N}/cassettes
    S=${T}/sonnet-4-6-dev-sample-${N}
    O=${S}/cassettes
    B=$(DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=20 uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.25 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 4.25 USD left today or in the month to date [${B}]"; break
    fi
    echo "sonnet-4-6 sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.2.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    DEBATE_MODELS__BUDGET_USD_DAILY=20 "${R[@]}" --model-mode record --max-cost 1.25 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${S}/reports
    X=$?
    M=(); [ ${N} = 4 ] && M=(--most-over 3)
    uv run --frozen --project ${W} python -m tests.evals.card_spans.markup_first_answers ${S} "${M[@]}"
    Y=$?
    echo "sonnet-4-6 sample ${N} exit=${X}"
    [ ${X} = 0 ] && [ ${Y} = 0 ] || break
  done
fi
```

### 2. Dev, Sonnet 5.5 at medium

**Done on 2026-12-24.** About $1.80 to $3.70 and 15 to 30 minutes. Each sample is capped at $1.75 and needs $4.75 left.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
T=${HOME}/.debate-intelligence/t26-markup-2.2.0
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${T}/routing-sonnet-5-5/routing.yaml
if env | grep '^DEBATE_' | grep -qvx 'DEBATE_MODELS__BUDGET_USD_DAILY=20'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vx 'DEBATE_MODELS__BUDGET_USD_DAILY=20' | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${F:h}
  cp ${W}/config/model_pricing.yaml ${F:h}/model_pricing.yaml
  cp ${W}/config/model_routing.dev.yaml ${F}
  printf '  card.markup:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-5\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${F}
  for N in 4 5 6; do
    C=${T}/cuts-sample-${N}/cassettes
    S=${T}/sonnet-5-5-dev-sample-${N}
    O=${S}/cassettes
    if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-5|    effort: medium')" != 2 ]; then
      echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-5 at effort medium"; break
    fi
    B=$(DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=20 uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.75 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 4.75 USD left today or in the month to date [${B}]"; break
    fi
    echo "sonnet-5-5 sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.2.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    DEBATE_MODELS__BUDGET_USD_DAILY=20 "${R[@]}" --model-mode record --max-cost 1.75 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${S}/reports
    X=$?
    M=(); [ ${N} = 4 ] && M=(--most-over 3)
    uv run --frozen --project ${W} python -m tests.evals.card_spans.markup_first_answers ${S} "${M[@]}"
    Y=$?
    echo "sonnet-5-5 sample ${N} exit=${X}"
    [ ${X} = 0 ] && [ ${Y} = 0 ] || break
  done
fi
```

### 3. Dev, Sonnet 5.6 at medium

**Done on 2026-12-24.** About $1.10 to $2.50 and 8 to 20 minutes, estimated again from what Sonnet 5.5 used. Each sample is capped at $3.00 and needs $6.00 left.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall
T=${HOME}/.debate-intelligence/t26-markup-2.2.0
Q=${HOME}/.debate-intelligence/t18-spans-by-id
F=${T}/routing-sonnet-5-6/routing.yaml
if env | grep '^DEBATE_' | grep -qvx 'DEBATE_MODELS__BUDGET_USD_DAILY=20'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep '^DEBATE_' | grep -vx 'DEBATE_MODELS__BUDGET_USD_DAILY=20' | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  mkdir -p ${F:h}
  cp ${W}/config/model_pricing.yaml ${F:h}/model_pricing.yaml
  cp ${W}/config/model_routing.dev.yaml ${F}
  printf '  card.markup:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-6\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${F}
  for N in 4 5 6; do
    C=${T}/cuts-sample-${N}/cassettes
    S=${T}/sonnet-5-6-dev-sample-${N}
    O=${S}/cassettes
    if [ "$(grep -A5 '^  card.markup:' ${F} | grep -cxE '    model_id: claude-sonnet-5-6|    effort: medium')" != 2 ]; then
      echo "STOP before sample ${N}: ${F} does not send card.markup to claude-sonnet-5-6 at effort medium"; break
    fi
    B=$(DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=20 uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=6.00 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${N}: dev has under 6.00 USD left today or in the month to date [${B}]"; break
    fi
    echo "sonnet-5-6 sample ${N}: dev budget left ${B#* } USD"
    mkdir -p ${C}/complex_reasoning
    cp -R ${Q}/labels-sample-${N}/cassettes/complex_reasoning/card.select ${C}/complex_reasoning/
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split dev --select-version 1.4.0 --markup-version 2.2.0 --sample ${N} --routing-file ${F} --cassettes ${O} --detail ${T}/detail)
    DEBATE_MODELS__BUDGET_USD_DAILY=20 "${R[@]}" --model-mode record --max-cost 3.00 "${P[@]}" --reuse ${C} && "${R[@]}" --reports ${S}/reports
    X=$?
    M=(); [ ${N} = 4 ] && M=(--most-over 3)
    uv run --frozen --project ${W} python -m tests.evals.card_spans.markup_first_answers ${S} "${M[@]}"
    Y=$?
    echo "sonnet-5-6 sample ${N} exit=${X}"
    [ ${X} = 0 ] && [ ${Y} = 0 ] || break
  done
fi
```

### 4. For the session: which arm goes to held-out

Offline, a few seconds. It prints each arm's conditions and names the arm, or none.

```zsh
T=${HOME}/.debate-intelligence/t26-markup-2.2.0
.venv/bin/python -m tests.evals.card_spans.markup_choice_rule --split dev --arm "Sonnet 4.6" ${T}/sonnet-4-6-dev-sample-*/reports/*.json --arm "Sonnet 5.5" ${T}/sonnet-5-5-dev-sample-*/reports/*.json --arm "Sonnet 5.6" ${T}/sonnet-5-6-dev-sample-*/reports/*.json
```

The held-out block is written once an arm is named.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **The rationale's 1,000-character limit in code** (`v1-e09`). No earlier card.markup version tells the model about it, and
  an answer that runs over pays for a repair, which then is not there for a fault in the marks. The limit could be raised,
  or an over-long rationale could be cut or dropped, because nothing scores it. card.select's contract shares the constant.
  Not changed here, by the PM's ruling.
* **The cut on longer cards** (`v1-e09`, card.select). On the ten longer dev cards, 36% of the coach's underlining is
  outside the tool's cut, where no markup can reach it. On the ten shorter ones it is 4%. F1 on the longer cards is 0.36
  to 0.37 on every arm, 2.0.0 included, against 0.61 on the shorter ones.
  * The split by length was measured after the fact, on the dev cards only.
  * "Longer" is the longer half of the 20 dev cards, ranked by the characters in the coach's own cut. Those cuts run from
    382 to 2,020 words, and the shorter half's from 117 to 412.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-24

**Notes:** Accepted as complete. The report, the code and the tests were read on the branch, and the main figures were recalculated from the committed reports.

* **Q1, yes:** dev stays on card.markup 2.0.0 with Sonnet 4.6. No arm meets conditions 1 to 5 on dev.
* **Q2, A:** the next PM batch files a small P2 task that tests stretching each phrase Sonnet 5.6 underlines to its whole sentence. Its rule is fixed before any held-out run. The lead was found on these same dev cards, so dev figures cannot confirm it.
* **B is a separate lead, not dropped:** the PM files the cut on longer cards as its own task.
* **Q3, yes:** the Goal is Succeeded. ac3 sends the figures to the PM when no arm passes on dev.
* **Checked:** precision, recall, F1, share, cards over three quarters, and repaired and refused counts match the committed reports for 2.0.0 and all three arms, and so does the split by length. The rule was committed before the prompt and has not changed since. No config file changed, `config/promoted.yaml` included. Nothing private was found in the diff.
* **Corrected before this review:** 2.0.0's dev share (0.574, not 0.567) and its sentence figures had counted a refused cut as zero (`7220c63`, `f78a176`). No condition or conclusion changed.
* **Not checked:** the intervals, the $4.47, the over-limit and cut-off counts, the answer times, the sentence-level figures other than the share outside the cut, and the stretching lead's figures. They need the saved answers or the harness. No test was run for this review.
* **Before the merge:** the sync waits until dev stops moving after the promotion. The pull request must not merge until the promotion is done, and its `ci` must be green.
