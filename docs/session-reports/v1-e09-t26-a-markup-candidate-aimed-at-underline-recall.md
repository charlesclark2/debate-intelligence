# Session report: v1-e09-t26-a-markup-candidate-aimed-at-underline-recall

| | |
|---|---|
| Task | `v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` — A card.markup candidate aimed at underline recall on Sonnet 5.5 or 5.6, three held-out samples each |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t26-a-markup-candidate-aimed-at-underline-recall.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t26-a-markup-candidate-aimed-at-underline-recall.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is a proposal. No prompt, code, routing or golden card has changed, and no model was called.** It waits for the
PM's rulings on [the questions](#questions-for-the-pm).

* **The coach has answered** how much to underline: "usually around 50% of the selection", with the right sentences
  mattering more than the number. The answer is [below, word for word](#the-coachs-answer).
* **So the fault is which sentences, more than how many.** card.markup 2.0.0 underlines 0.55 of a cut, near the coach's
  50%. But 41% of the sentences it marks have no underlining by the coach, and it misses 29% of the ones the coach
  did underline.
* **Recommended:** one new wording, tried on Sonnet 4.6 and on Sonnet 5.5. Three samples each on dev, then three on
  held-out for the better one. About $4.50 to $7.40 over two days.
* **The baseline costs nothing:** `v1-e09-t18`'s committed samples 4 to 6 serve, held-out included.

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

## Proposal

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
| Wording only | card.markup 2.1.0 | Sonnet 4.6, dev's route | The cheapest, and dev's route would not move |
| Wording and model | card.markup 2.1.0 | Sonnet 5.5, effort medium | The best evidence of a model that picks better: on 1.3.0 its held-out underline precision was 0.602 against Sonnet 4.6's 0.435 on 1.1.0, resolved, on version 1 of the set |

**One wording, from 2.0.0, changing only the lines on what and how much to underline:**

* Find the tag's claim and its warrant first, and underline the sentences that carry them, wherever they are.
* Leave a sentence bare when it only gives background, repeats a point or introduces a source. In a long card, whole
  paragraphs may stay bare.
* Underline a phrase, not the sentence, when only part of it carries the argument.
* "Usually less than half" becomes the coach's "usually around half", less in a long card, and never a quota.

The highlight lines, the labels, the answer format and the sentence rule stay 2.0.0's.

**Left out, and why:**

* **Sonnet 5.6.** No markup has been recorded on it, and in `v1-e09-t36` it selected no better than 5.5. It is held as
  a dev-only third arm, if both arms fail and the PM rules so. This changes the amendment of 2026-12-21.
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
| 4 | The average share underlined is 0.35 to 0.50 | 0.55 | 0.50 is the coach's answer. 0.35 is what the coach underlined in the same cuts |
| 5 | At most 2 of 30 cards are over three quarters underlined | 5 | Stops a good average from hiding full cards |
| 6 | On held-out, neither precision nor F1 is below the baseline's | 0.508, 0.492 | As `v1-e09-t18`'s clause 4 |
| 7 | At most 3 of 90 cuts refused, and no unsupported text | 1, 0 | As `v1-e09-t18`'s clause 6 |

* **Condition 1 needs a rise of about 0.03 to 0.05.** Differences between samples of the same prompt imply an interval
  of at least ±0.03 at three samples an arm, and `v1-e09-t18`'s was ±0.046.
* **Passing puts a dev move to the PM.** It moves nothing.
* **Also reported, never judged:** highlighting, selection F1, stretches ending mid-sentence, scores by type and length,
  and the scores without `pf-010`.

**`v1-e09-t13`'s Q6, derived again the same way on version 2,** for the ruling the spec asks for: held-out underline
recall at least 0.543, selection F1 at least 0.652 (0.662 minus 0.01), refused at most 1 of 90, unsupported text 0. A
precision fall over 0.10 goes to the PM. **I recommend against using it.** It allows no recall to be traded for
better choices, does not look at density, and its selection F1 test is empty when both arms share their cuts.

### 5. Samples, cost, time and budget

| Step | Calls | Cost | Time |
|---|---|---|---|
| Dev, Sonnet 4.6: 20 cards, three samples | 60 | $1.80 | 7 minutes |
| Dev, Sonnet 5.5: the same | 60 | $1.80 to $3.70 | 15 to 30 minutes |
| Held-out, the better arm: 10 cards, three samples | 30 | $0.90 to $1.90 | 4 to 15 minutes |
| **Total** | **150, plus repairs** | **$4.50 to $7.40** | **about 25 to 55 minutes** |

* **Sonnet 4.6's figures are measured** on 2.0.0. **Sonnet 5.5's are estimates:** it has never answered in this
  format. The range runs from its 1.1.0 answers (2,015 output tokens) to its 1.3.0 answers (4,681).
* **Which arm goes to held-out,** from dev alone: it meets conditions 1 to 5 on the averages, without the intervals and
  with condition 5 read as at most 1 of 20 cards. If both do, the higher F1 goes, and Sonnet 4.6 when they are
  within 0.02. If neither does, nothing goes to held-out and the figures come to the PM.

**Dev's budget, read from the local usage log on 2026-12-23:**

| | Spent | Left |
|---|---|---|
| Today, of $10 | $5.14 | $4.86 |
| Month to date, of $74.19 accrued | $56.32 | $17.88, and about $3.23 more each day |

* The coach's own cutting took about $1.94 of today's spend, at about $0.14 a card.
* **Use two days:** dev on the first, held-out on the second. The dearest dev day leaves about $4.50, or about 30 cards.
* The command stops before a sample unless its cap and $3 for the coach's cutting are both left, today and in the month.
* **5.5 would cost more in use as well:** 14 to 29 seconds a card for markup against 6.5, at up to twice the price.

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
| `packages/debate_core/src/debate_core/application/card_selection.py` | One entry: 2.1.0 uses sentence rule 1. Without it the version is refused before any call | With the prompt |
| `packages/debate_core/tests/evidence/test_labelled_markup.py` | One existing test lists the labelled versions as 2.0.0 alone. In the spec's packages, but outside this task's test limit | With the prompt |
| `config/profiles/dev.toml`, and the setting's test | The version dev marks up with | Only on a ruling to move dev |
| `config/model_routing.dev.yaml`, `candidate_routing.claude-5-6.yaml` and their tests | A card.markup route | Only if the 5.5 arm wins and the PM moves dev |

* `v1-e42-t03` may change files in `debate_core.application`, and `v1-e41-t40` in `packages/debate_core/tests`. Both
  edits here are one line, and neither is cut job code.
* The 5.5 arm's routing file is a copy outside the checkout, as `v1-e09-t36` did. The committed 5.5 file sends
  card.select at effort medium, which is not dev's.
* The rule and its table go in a module of their own in `tests/evals/card_spans`, so no script changes.

**New tests, two:**

| Test | What it protects |
|---|---|
| Each condition fails alone on figures that break only it | A rule that passes a candidate it should not |
| 2.1.0 differs from 2.0.0 only in the underlining lines | A change to highlighting or the answer format slipping in |

### How the spec should change

* **Title:** "A card.markup candidate that underlines the right sentences, at about the coach's density".
* **Description:** from "aimed at underline recall" to "2.0.0 finds more of the coach's underlining, but 41% of the
  sentences it marks are ones the coach left bare. The candidates are new versions of 2.0.0, judged against it. The aim
  is to choose the right sentences, at about the share the coach named, and keep most of the recall."
* **Also:** the arms, baseline and rule as ruled; the Wednesday line replaced by the ruling of 2026-12-23; the last
  paragraph replaced by CLAUDE.md's rule for tests; the two files in section 7 added.

## Questions for the PM

1. **What share should the rule aim for?** The coach says about 50%, and to put the right sentences first. Your brief
   says about as much as the coach underlines, which is 0.35 in these cuts. **Recommend:** 0.35 to 0.50, with
   precision deciding.
2. **Do you accept the seven conditions,** in place of Q6 derived again? **Recommend:** yes, as written.
3. **Two arms, one wording, on Sonnet 4.6 and Sonnet 5.5 at medium?** **Recommend:** yes, with Sonnet 5.6 held back.
   That sets aside the coach's go of 2026-12-21 on 5.6 for now.
4. **Do `v1-e09-t18`'s samples 4 to 6 of 2.0.0 serve as the baseline,** held-out included? **Recommend:** yes.
5. **Three samples of each arm on dev, then three on held-out for the better one,** over two days, for $4.50 to $7.40
   with $3 a day kept for the coach? **Recommend:** yes.
6. **Leave the re-underlined cards to `v1-e09-t39`?** **Recommend:** yes, for underlining only.
7. **May I edit `card_selection.py` and `test_labelled_markup.py`,** one line each, while the other two tasks run?
   **Recommend:** yes. No 2.x version can run without the first.
8. **Will you amend the spec's title and description as above?** **Recommend:** yes, before the prompt is written.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-markup-candidate-aimed-at-underline-recall` | Not started | Waits for the PM's rulings |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: each new version is registered and locked, with tests shown failing first | NOT RUN | No prompt is written before the rulings |
| ac2: the coach's answer is recorded and the PM has ruled, before any recording | NOT RUN | The coach's answer is recorded above. The PM has not ruled |
| ac3: the arms are recorded, compared and read against the ruled thresholds | NOT RUN | The operator records after the rulings |
| Node: recall-aimed markup tests pass | NOT RUN | No code yet |

## Checks run

| Command | Result |
|---|---|
| `scripts/run_card_span_eval.py --as-recorded` on the three committed 2.0.0 samples | Each reproduces its report |
| `debate-research --json usage`, dev | The budget figures above |
| Scratch scripts over the saved answers, using the harness's own metrics | Their figures for 2.0.0 and 1.1.0 match the committed ones. The scripts are not committed |

No test was run, because nothing but this report has changed.

## Files changed

This report only.

## Deviations from the spec

* **The aim has changed** from recall to choosing the right sentences, by the operator's brief for this session and the
  coach's answer. The spec is not edited, and waits for question 8.

## Decisions and assumptions

* **Held-out was looked at.** Section 1's totals include the held-out cards. The wording will be written from the dev
  cards, which show the same pattern: 68% of dev's extra words are in sentences the coach left bare or uncut.
* **The shares by type and length count words,** and the scores and the shares beside them in the "worth" table count
  characters, as the harness does. The two agree to within 0.01 on the averages.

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
