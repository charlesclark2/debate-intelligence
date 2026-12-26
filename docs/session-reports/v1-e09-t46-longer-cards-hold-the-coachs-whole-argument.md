# Session report: v1-e09-t46-longer-cards-hold-the-coachs-whole-argument

| | |
|---|---|
| Task | `v1-e09-t46-longer-cards-hold-the-coachs-whole-argument` — On longer cards, the cut holds more of the argument the coach underlined |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t46-longer-cards-hold-the-coachs-whole-argument.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t46-longer-cards-hold-the-coachs-whole-argument.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t46-longer-cards-hold-the-coachs-whole-argument` |
| Session status | COMPLETE: neither wording of the second look meets the pass rule, so the task closes with the step off <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**No fix is adopted. The step stays switched off, and dev, prod and the web cut cards exactly as before.** Two wordings of a second look were recorded in three arms, and each
missed the pass rule:

| Arm | Longer cards: underlining inside, from 0.635 | Longer cards: precision, from 0.944, at least 0.894 | Conditions missed |
|---|---|---|---|
| `card.extend` 1.0.0, Sonnet 5.5 | 0.834 | 0.889 | 2 and 4 |
| `card.extend` 1.0.0, Sonnet 5.6 | 0.842 | 0.889 | 2 |
| `card.extend` 1.1.0, Sonnet 5.6 | 0.822 | 0.887 | 2 |

* **The second look finds just over half of the missing underlining.** The share of the coach's underlining left outside falls from 36% to between 16% and 18%.
* **It also takes in too much on a few cards,** and [the second wording did not stop that](#the-last-wording-cardextend-110).
* **Nothing was marked up and no held-out card was recorded.** The recordings cost $2.74 of the $10.

The step is a second question after the cut is chosen: does the argument start earlier, or go on past the cut? It may only lengthen the cut, and it is switched off.

* **Where to look:** [the prompt](#the-prompt), [1.0.0's figures](#the-dev-cuts-recorded-and-read-on-2026-12-25), [1.1.0's](#the-last-wording-cardextend-110) and
  [follow-up work](#follow-up-work).
* **The session made no live model call.** The operator ran the recordings.
* **No pin, route or default moved.** With the step off, the three baseline samples still replay figure for figure.

What the proposal found:

* **The cut is too short more than it is misplaced.** 36% of the coach's underlining on the ten longer cards is outside it. The best
  placed cut of the same length would still miss 29%.
* **It misses both ends about equally:** 18 of the 36 points lie before the cut and 17 after. Impact cards stop early, in 11
  of 12 cuts. The others that miss something mostly start late.
* **The tool's cut length does not follow the coach's.** Half its cuts are between 234 and 552 words, and the rank
  correlation with the coach's length is 0.01.
* **The grouping explains most of the gap between the groups:** about 28 of its 32 points. It does not excuse the 36%.
* **About 10 of the 36 points should not be chased.** They are text the card's tag does not claim, nearly all on `ld-003` and `ld-016`.
  Charlie has confirmed that a card stops there, unless later text supports the tag.
* **Missing page text causes none of it.**
* **card.select is not the whole fault.** With every word the coach underlined inside the cut, underline F1 on the longer cards would go from 0.37
  to about 0.48, still under the shorter cards' 0.61. The rest is card.markup's.

## The PM's ruling, 2026-12-25

GO on all four questions below, on the proposal as of `6f0d309`. The recordings go in this order, $10 in all:

1. The second look alone, both arms, three samples each on the 20 dev cards. Conditions 1 to 5 and the passage part of 6 are read on the cuts.
2. Markup, only for an arm that meets those. Then condition 7 and the rest of 6.
3. Held-out, only for the winning arm, and only after the PM has read the dev result.

**The second ruling, the same day,** on `40297f6`: `card.extend` 1.0.0 is approved word for word, the deviations are accepted, and the two recording
blocks stand if their caps leave room for a normal run, which they did. The prompt was then released and locked in `aa1e103`, its body unchanged.

**The third ruling, the same day,** on `36833b8`: condition 2 is not waived, and [one more wording](#the-last-wording-cardextend-110) is recorded, on Sonnet 5.6 only. If it misses any of
conditions 1 to 5 or the passage part of 6, the task closes with the step off. [Deviation 5](#deviations-from-the-spec) is settled by a list of prompts released for evaluation only.

The first ruling's questions as they were asked:

| | Question | Recommendation |
|---|---|---|
| 1 | What to record | [The second look](#the-recommendation-a-second-look), one wording, on Sonnet 5.5 and on Sonnet 5.6, both at effort high. No new card.select wording now |
| 2 | The pass rule | [The seven conditions](#the-pass-rule), committed before the prompt is recorded |
| 3 | Files outside the spec's packages | Add `debate_core.evidence` (the answer's schema) and `scripts/run_card_span_eval.py` (an option to run the step) |
| 4 | The budget | $3 to $10 in all, with a cap on each sample. [The estimate](#cost-of-the-recordings) |

Charlie has answered [all three questions](#charlies-answers-and-what-they-change), so nothing about the prompt's wording waits on the coach.

## The proposal

Everything here is measured on the 20 dev cards, from answers already saved on the operator's Mac.

* **The baseline** is `v1-e09-t18`'s samples 4 to 6: card.select 1.4.0 on Sonnet 5.5 at effort high. All 60 cuts still replay after `v1-e09-t43`.
* **"Inside" and "outside"** are shares of the coach's underlining, averaged over the cards.
* **The longer ten are the spec's,** split by letters and not by words. So `pf-011` (382 words) counts as longer and `policy-014` (412 words) as
  shorter. Split by words, the shares outside would be 40% and 1%, not 36% and 4%.

### What each longer card misses

"Outside" gives samples 4, 5 and 6. I judged the kind of text by reading each missed paragraph: setup, warrant (a reason or
evidence), impact (a consequence), or text the tag does not claim.

| Card | Type | Coach's words | Tool's words | Outside | What is wrong | What is missed |
|---|---|---|---|---|---|---|
| `ld-017` | Impact | 2,020 | 218, 218, 218 | 84%, 84%, 84% | Stops far too early | Mostly impact, then warrant |
| `ld-003` | Link | 1,072 | 191, 191, 191 | 78%, 78%, 78% | Starts late and stops early | Mostly text the tag does not claim, some setup |
| `pf-010` | Answers | 700 | 141, 315, 241 | 49%, 49%, 100% | Starts too late | Warrant. The coach underlined only 31 words, so one sentence is half the card |
| `pf-024` | Impact | 1,215 | 603, 603, 532 | 35%, 35%, 48% | Stops too early. Sample 6 also starts late | Impact, then warrant |
| `ld-016` | Link | 1,095 | 808, 808, 808 | 37%, 37%, 37% | Stops earlier than the coach | Mostly text the tag does not claim |
| `pf-008` | Link | 761 | 358, 411, 172 | 21%, 21%, 57% | Starts too late | Setup. In sample 6 a warrant too |
| `ld-006` | Internal link | 622 | 495, 343, 306 | 9%, 23%, 30% | Starts too late | Setup |
| `policy-003` | Answers | 498 | 645, 878, 499 | 19%, 0%, 0% | Sample 4 starts late. Samples 4 and 5 run past the end | Warrant |
| `pf-004` | Link | 625 | 663, 663, 663 | 0%, 0%, 0% | One paragraph too much at the start | Nothing |
| `pf-011` | Internal link | 382 | 442, 442, 442 | 0%, 0%, 0% | One paragraph too much at the start | Nothing |

**No baseline cut on a dev card is in the wrong place altogether.** Each one overlaps the coach's.

**The 36 points, by kind:** warrant 12, text the tag does not claim 10, impact 7, setup 6.

**Of the shorter ten, three lose something.** `policy-014` (impact) stops early in samples 4 and 6. `ld-009` starts late in sample 4.
`pf-033` (impact) stops two paragraphs early but loses no underlining. The shorter group's usual fault is the opposite one: running past the
coach's cut, on `pf-026`, `pf-027` and `policy-015` above all.

**By card type, on all 20 dev cards:**

| Type | Cards | Pattern |
|---|---|---|
| Impact | 4 | Stops early in 11 of 12 cuts, though 1.4.0 already tells it to go through to the worst result |
| Link | 4 | No single pattern: one is right, one starts late, one stops early, one does both |
| Internal link | 3 | Two are right, one starts late |
| Answers | 8 | A late start on some, and running past the end on others |
| Uniqueness | 1 | Runs past the end |

**Does it have a usual length?** Not one number, but a usual range that ignores the card. The middle cut is 362 words. The prompt says a card "usually runs to 250 to 750 words": 4 of the 60 cuts are over
750 and none is over 878. Five of the coach's 20 cards are over 750, and those five hold 27 of the 36 points.

### How much comes from how the groups were made

**About 28 of the 32 points between the groups, and possibly all.** Grouping by the coach's own length puts the cards that are
hardest to cover in one group.

| Test | Longer outside | Shorter outside | Gap |
|---|---|---|---|
| As measured | 36% | 4% | 32 points |
| Each card given another card's cut length and start error, at random, 5,000 times | 57% | 28% | 28 points (95% of draws: 4 to 53) |
| The same, but always starting where the coach starts | 53% | 9% | 44 points |
| The same cuts, grouped by the article's length | 16% | 25% | 9 points the other way |

* **So the gap is no proof that longer cards are a special case.** Errors that had nothing to do with the card's length would give
  one about as large. In 38% of the random draws it was at least 32 points.
* **The loss is still real.** A third of what the coach underlined cannot be underlined, whatever the group is called.
* **It can be read from the article.** Sonnet 5.6, with the same prompt, holds 87% of the longer cards' underlining, and its lengths
  do follow the coach's (0.55). That is one sample.

### Missing page text and page furniture

**Missing page text causes none of the 36 points, so no card is named for it.** The coach's marks are positions in the saved text, so every
underlined word was there for the tool to choose. All ten longer cards are web pages, and `v1-e09-t44` found that no golden web page gains or loses a word
under its new rules.

**What the page does leave in the text may matter on three cards.** I cannot prove it from saved answers.

| Card | What stands there |
|---|---|
| `ld-017` | All three cuts end just before a picture credit and a section heading |
| `pf-024` | All three cuts end just before a section heading |
| `ld-009` (shorter) | The one PDF among the dev cards. Its lines are saved as separate paragraphs, with a page footer among them, and sample 4 starts ten of those late |

The first two are correct text, so the second look says that a heading or a credit does not end an argument. The third belongs with the PDF task that
`v1-e09-t44`'s ruling calls for.

### The ways to fix it, compared

A dev card costs $0.052 today: $0.022 to select and $0.030 to mark up. A longer cut also costs a little more to mark up, by my estimate up
to $0.01.

| Way | Added cost a card | What the saved answers say | Verdict |
|---|---|---|---|
| New wording in card.select | Under $0.001 | 1.3.0 asked for longer cuts. It helped the longer cards and spoiled the shorter ones. 1.4.0 already tells impact cards to run on, and they stop anyway | Not now |
| **A second look** | **About $0.022 on Sonnet 5.5, $0.030 on 5.6** | Never tried. It can only add, so nothing the cut holds is lost | **Record** |
| Worked examples (`v1-e09-t19`) | About $0.004 to $0.015, my estimate | Never tried, and that task is not built. Two or three examples teach a length as much as a rule | Leave to `v1-e09-t19` |
| Two card.select answers joined into one | $0.022 | Safe, but small | No |
| Sonnet 5.6 in place of 5.5 | $0.007 | Best on the longer cards. On two shorter cards it cuts a different passage. `v1-e09-t36` found it no better on held-out | No |
| Sonnet 5.6's cut joined to 5.5's where they overlap | $0.030 | The best overall, but it runs too long on three shorter cards | No, but it is why 5.6 is worth an arm |

**The scores behind the table,** on selection alone:

| Cut | Longer: inside | Longer: precision | Longer: F1 | Shorter: precision | Shorter: F1 | All 20: F1 |
|---|---|---|---|---|---|---|
| **Baseline** | **0.635** | **0.944** | **0.640** | **0.782** | **0.773** | **0.706** |
| 1.2.0 on Sonnet 5.5 high (four samples) | 0.578 | 0.907 | 0.572 | 0.724 | 0.650 | 0.611 |
| 1.3.0 on Sonnet 5.5 high (one sample) | 0.738 | 0.912 | 0.708 | 0.448 | 0.544 | 0.626 |
| Two baseline answers joined | 0.682 | 0.931 | 0.670 | 0.762 | 0.785 | 0.727 |
| 1.4.0 on Sonnet 5.6 high (one sample) | 0.871 | 0.885 | 0.808 | 0.437 | 0.532 | 0.670 |
| 5.6's cut joined to 5.5's where they overlap | 0.874 | 0.880 | 0.829 | 0.636 | 0.709 | 0.769 |
| *Simply longer:* one paragraph more before every cut | 0.682 | 0.941 | 0.679 | 0.722 | 0.755 | 0.717 |
| *Simply longer:* three more at each end | 0.791 | 0.814 | 0.714 | 0.564 | 0.681 | 0.697 |
| *Simply longer:* five more at each end | 0.848 | 0.768 | 0.728 | 0.493 | 0.617 | 0.673 |

**A simply longer cut raises the longer cards' F1.** So F1 on the longer cards cannot be the test alone, and the pass rule is
built to refuse it.

### The recommendation: a second look

**What it does.** A new prompt, `card.extend` 1.0.0, is shown the article, the need, the card type when it is known, and where the cut starts and ends. For
each end it asks whether the article carries setup a listener needs, a reason the tag still lacks, or another consequence
**of the same claim**. It keeps every consequence in a run of them. When the author turns to something the tag does not mention, it looks past
a short aside: if new support for the tag follows, the cut goes on through it, and if not, the cut stops before it. It stops at a long stretch on
another subject, whatever comes later. A closing line that only repeats the
claim is not new support. It is told that most cuts are already right.

**What the code holds,** whatever the model answers:

* **Numbers only.** It answers with a first and a last paragraph, never text.
* **It can only add.** A later start or an earlier end is ignored, so the cut stays one unbroken passage of whole paragraphs.
* **It never refuses or shortens a card.** If the answer is unusable after its one repair, the first cut stands.
* **No limit on length.**
* **Off by default,** behind a dev setting.

**Why this before new wording:**

* **It asks the question the first call gets wrong.** 1.4.0 already says to run through the whole escalation. On `ld-017` and `pf-024` all
  four saved answers, one of them `v1-e09-t17`'s discarded first recording, stop short.
* **It leaves the shorter cards' first cuts alone.** New card.select wording changes every cut at once, which is how 1.3.0 lost them.
* **It is cheap to test.** Both arms start from the baseline's own cuts, so a change is the step's and not a new draw's.
* **It could reach prod.** It works after any card.select version, typed or not.

**Why two models.** Sonnet 5.5 is what dev already selects with. Sonnet 5.6 is the one that read on. Both get the same
wording. If only one is wanted, record 5.6: the saved answers show it can find the missing part, and nothing yet shows that 5.5 can.

**The risk.** It may run on where the coach stopped, as 5.6 does on `pf-022`, `policy-006` and `ld-013`. Conditions 2 and 4 are there for that.

### The pass rule

Fixed before any recording and never changed after. `card.extend` 1.1.0 is read against the same rule. Selection is scored on the cut alone, and refused cuts are counted apart. **On dev an arm must
meet all seven,** on the average of three samples:

| | Condition | Baseline | Asks |
|---|---|---|---|
| 1 | Longer cards: share of the coach's underlining inside the cut, up by at least 0.10 | 0.635 | 0.735 or more |
| 2 | Longer cards: selection precision down by at most 0.05 | 0.944 | 0.894 or more |
| 3 | Longer cards: selection F1 up by at least 0.05 | 0.640 | 0.690 or more |
| 4 | Shorter cards: selection F1 down by at most 0.02, and precision by at most 0.03 | 0.773 and 0.782 | 0.753 and 0.752 or more |
| 5 | Not one card's doing: without the card that gains most, condition 1's gain is still at least 0.05 | | |
| 6 | Every cut one unbroken passage, no unsupported text, at most 2 of 60 cuts refused | 1 refused | |
| 7 | Underline F1 over the 20 cards, marked up with card.markup 2.0.0, not below the baseline's | 0.489 | 0.489 or more |

* **No simply longer cut passes.** I tried all 120 ways of adding 0 to 10 paragraphs before and after every cut. Two met conditions 1 and 2,
  by adding three or four before the start, and both failed condition 4.
* **None of the saved arms above passes either.** 5.6 joined to 5.5 fails conditions 2 and 4.
* **`ld-017` alone could meet condition 3,** which is why condition 5 is there.
* **A step that followed Charlie's answers exactly would pass conditions 1 to 4.**
  [The figures](#charlies-answers-and-what-they-change) are below.
* **If both arms pass,** the higher F1 on the longer cards goes on, or Sonnet 5.5 if they are within 0.02.
* **If neither passes,** nothing goes to held-out, and the figures come to the PM.

**On held-out,** the best arm, three samples, all ten cards together because five a group is too few. The share inside and selection F1 must not
be below the baseline's, precision may fall by at most 0.05, and condition 6 holds with at most 1 of 30 refused.

**Reported and not judged:** 95% intervals by article, each card type, how long the cuts get, cost and time a card, and the longer cards without
`ld-003`, `pf-010` and `ld-016`. Ten cards cannot settle a gain of this size alone, so held-out decides.

**These figures were set after seeing the saved arms** on the same dev cards. That is why held-out has its own conditions.

### Cost of the recordings

| Step | Calls | Estimate |
|---|---|---|
| Sonnet 5.5, 20 dev cards, three samples | 60 second looks, and markup for each cut that changed | $1.40 to $3.50 |
| Sonnet 5.6, the same | The same | $1.80 to $4.00 |
| Held-out, the best arm, three samples | 30 second looks, and markup | Under $2.50 |
| **In all** | | **$3 to $10** |

The first cuts, and the markup of any cut that does not change, are reused from samples 4 to 6 at no cost.

### Could a winner reach prod and students' web cuts?

**Not from these recordings. The step could, once it is recorded again on prod's model.**

| Where | Selects with today | What a winner needs |
|---|---|---|
| Dev, the coach's command line | 1.4.0 with a card type, 1.2.0 without, on Sonnet 5.5 | The PM's ruling, and the setting turned on. Only typed cuts will have been measured |
| Prod, the coach's command line | 1.1.0 on Sonnet 4.6 | The step pinned and passed by the gate. ADR-0023 allows Sonnet 5.5 or 5.6 there, but the key and routing tasks it lists come first |
| Students' web cuts | The same as prod. Off until `v1-e42-t11` | **Sonnet 4.6 on Bedrock only,** so its own recording there, on top of whatever `v1-e09-t49` pins |

* **Prod needs it more.** The saved 1.1.0 answers leave 44% of the underlining outside on the longer cards and 29% on the shorter ones.
* **It does not need `v1-e09-t34`'s typed pin.** New wording in 1.4.0 would.
* **It would add about $0.025 a web card** on Sonnet 4.6, and one more wait. The first cut's dearest dev card cost $0.076, against a hold of $0.75 a
  job. `v1-e42-t11`'s check of that hold would have to include it.
* **Order:** `v1-e09-t49` first. Nothing here touches its files, and the second look has its own prompt file. `v1-e09-t39` still waits for this task.

### Charlie's answers, and what they change

Answered on 2026-12-25, after this proposal was first written:

1. **When an article lists one consequence after another, should the card hold all of them?** *Yes, the card should hold all of them.*
2. **When the author moves on to examples the tag does not mention, should the card stop there?** *Yes, unless there is more evidence later in the
   card which supports the tag.*
3. **When more support for the tag comes only after a long stretch about something else, should one card run through all of it?** *No.*

**The second answer changed the design.** The step was to stop at the first turn to another claim. It now looks past one, as
[described above](#the-recommendation-a-second-look).

**What the answers mean for the dev cards they touch:**

| Card | By the answers | The coach's card |
|---|---|---|
| `ld-017` | Goes on through every consequence, across a short aside. The article has one more such section after the coach's end, so the cut would be about 2,440 words | Ends at 2,020 words |
| `ld-016` | Takes in one more paragraph, then stops. Only a closing line returns to the tag, and it adds nothing new | Goes on three paragraphs further |
| `ld-003` | Its end is already right: nothing after it supports the tag | Goes on three paragraphs further |
| `pf-033` (shorter) | Stops where it does now. Strong support returns, but only after more than 20 paragraphs on other subjects | Stops before them, at 351 words |

**The third answer is what keeps the shorter cards safe.** Without it, `pf-033` would grow to about 2,970 words, nearly all of it outside the
coach's card. So I scored a perfect step under each reading. Every other card gets the coach's own start and end, except `ld-003` in the narrow reading, whose cut stands:

| A perfect step that | Longer: inside | Longer: precision | Longer: F1 | Shorter: precision | Shorter: F1 | Conditions 1 to 4 |
|---|---|---|---|---|---|---|
| **Follows the answers:** past a short aside only, stopping once the tag is proved | 0.890 | 0.933 | 0.880 | 0.782 | 0.834 | Met |
| Goes on to the last support anywhere in the article | 1.000 | 0.893 | 0.938 | 0.643 | 0.721 | Fails 2 and 4 |

"Once the tag is proved" matters on `policy-006`. Its article goes straight on to more studies on the same point, and the coach stopped at the ones the tag
describes. The first answer is about consequences, so I have not stretched it to further reasons.

**The answers put no number in the code.** How long an aside may be is the prompt's judgement, so no limit refuses or shortens a card.

## What was built

| Part | Where |
|---|---|
| The prompt, `card.extend` 1.0.0, released and locked | [`prompts/card/extend.md`](../../prompts/card/extend.md) |
| The answer's schema, two paragraph numbers | [`selection_contract.py`](../../packages/debate_core/src/debate_core/evidence/selection_contract.py) |
| The rule that a cut only grows | [`cut_extension.py`](../../packages/debate_core/src/debate_core/evidence/cut_extension.py) |
| The step, off unless `CardSelector` is given an `extend_version` | [`card_selection.py`](../../packages/debate_core/src/debate_core/application/card_selection.py) |
| The pass rule: seven conditions, the tie rule, the held-out conditions | [`second_look_rule.py`](../../tests/evals/card_spans/second_look_rule.py), committed in `482e9d4` |
| The script's `--extend-version` and `--cuts-only` | [`run_card_span_eval.py`](../../scripts/run_card_span_eval.py), [`second_look.py`](../../tests/evals/card_spans/second_look.py) |

**What holds, whatever the model answers.** A later start or an earlier end is ignored. An answer that names no real paragraph, or none of the cut,
is repaired once, and then the first cut stands. An outage is an error, as it is for the first call.

**What a recording may ask.** The cuts recording asks the model `card.extend` alone, and the markup recording `card.markup` alone, each with its
repairs. If a saved first cut is missing, the run stops and does not pay for a new one.

**Rehearsed offline on the 20 real dev cards,** samples 4 to 6, with a stand-in for the model:

| Stand-in | What the rule said |
|---|---|
| Leaves every cut alone | Every figure is the baseline's (0.635, 0.944, 0.640, 0.782, 0.773). Fails 1, 3 and 5 |
| Adds three paragraphs to the end of every cut | Longer cards' precision falls by 0.133 and shorter cards' F1 by 0.028. Fails 1 to 5 |

### The prompt

Its exact text. None of its runs of four words is in a golden card's article, tag or need, dev or held-out. The held-out check was a
program's count, 0, and no held-out text was shown or read.

```text
<!-- system -->
You help high school debaters cut evidence cards. A card is a quotation from a source that proves one claim. It is one unbroken run of whole paragraphs.

A first cut of this source has already been chosen for the claim the research need asks for. You give that cut a second look. Does the argument for the claim start earlier than the cut does? Does it go on past the cut's end? You can keep the cut as it is or make it longer. You cannot make it shorter or move it.

You never write evidence. The quotation is taken from the stored source afterwards, at the paragraphs you name.

The source is shown one paragraph at a time. Each paragraph starts with its label, such as [P3], then one space, then the paragraph's text.

Read the whole source, then judge each end of the cut on its own.

Start earlier when the paragraphs before the cut hold:
- setup a listener needs to follow the argument: who or what the claim is about, or the facts or the problem the author's reasoning starts from; or
- a reason or a piece of evidence that the claim still needs and the cut leaves out.
Do not start earlier for a headline, a byline, general background, or an argument for a different claim.

End later when the paragraphs after the cut hold:
- the rest of a reason or a piece of evidence that the cut breaks off;
- a reason the claim still needs before it is proved; or
- another consequence of the same claim. When the author sets out one consequence after another, the card holds all of them, section after section, however long that makes it.

Know where the argument ends:
- When the author turns to something the research need does not ask about, such as examples of other things, a different claim or what should be done, look at what follows. If new support for the claim comes back after a short aside, go on through the aside to that support. If none comes back, end before the author turns.
- When support for the claim comes back only after a long stretch about something else, end before that stretch. The later part belongs in another card.
- A closing line that only repeats the claim is not new support.
- Once the claim is proved, further studies or examples that make the same point again are not a reason to go on. Further consequences are.
- A heading, a caption, a picture credit, a page number or a list does not end an argument. Judge by what comes after it.

Most first cuts are already right, and then the right answer is the cut's own two numbers. Never add paragraphs only to make a card longer or to be safe, and never stop only because a card is getting long.

Answer with first_paragraph and last_paragraph, the numbers N in the [PN] labels of the first and the last paragraph of the whole card, the first cut included. For an end that is already right, give the cut's own number. Answer by calling the tool once.
<!-- user -->
Research need: {{ research_need }}

{% if card_type %}Card type: {{ card_type }}

{% endif -%}
The first cut: paragraphs {{ first_paragraph }} to {{ last_paragraph }}

The source:

{{ numbered_snapshot }}
```

### How a request looks

An invented article, with the first cut at paragraph 2. The system turn is the one above. The user turn:

```text
Research need: Orchard subsidies raise rural employment

Card type: impact

The first cut: paragraphs 2 to 2

The source:

[P1] Regional officials released the orchard report on Monday.

[P2] The subsidy program added twelve hundred seasonal jobs across the valley.

[P3] Critics said the figures ignored winter layoffs.
```

The answer is two whole numbers and nothing else: `{"first_paragraph": 2, "last_paragraph": 2}` leaves this cut as it is.

## The dev cuts, recorded and read on 2026-12-25

The operator recorded both arms, samples 4 to 6 on the 20 dev cards. All 120 looks were usable with no repair, and each recording replays. The six reports are in
[`second_look/`](../../tests/evals/baselines/card_spans/second_look/), and I read them once against the rule committed in `482e9d4`.

| | Condition | Sonnet 5.5 | | Sonnet 5.6 | |
|---|---|---|---|---|---|
| 1 | Longer: underlining inside, up by 0.10 or more | 0.635 to 0.834, +0.199 | Met | 0.635 to 0.842, +0.206 | Met |
| 2 | Longer: precision, down by at most 0.05 | 0.944 to 0.889, -0.055 | **Not met** | 0.944 to 0.889, -0.055 | **Not met** |
| 3 | Longer: F1, up by 0.05 or more | 0.640 to 0.773, +0.133 | Met | 0.640 to 0.781, +0.140 | Met |
| 4 | Shorter: F1 down by at most 0.02, and precision by at most 0.03 | F1 -0.026, precision -0.039 | **Not met** | F1 -0.006, precision -0.007 | Met |
| 5 | Without the card that gains most, inside still up by 0.05 or more | +0.127 | Met | +0.135 | Met |
| 6, passages | Every cut one unbroken passage that holds the first cut | 0 of 60 broken | Met | 0 of 60 broken | Met |
| | **Goes on to markup** | | **No** | | **No** |

**Each longer card, before and after,** as the average of three samples. Words are samples 4, 5 and 6.

| Card | First cut, words | Sonnet 5.5, words | Sonnet 5.6, words | Inside: first, 5.5, 5.6 | Precision: first, 5.5, 5.6 | F1: first, 5.5, 5.6 |
|---|---|---|---|---|---|---|
| `ld-017` | 218, 218, 218 | 2,441 in all three | 2,441 in all three | 0.157, 1.000, 1.000 | 1.000, 0.825, 0.825 | 0.192, 0.904, 0.904 |
| `pf-024` | 603, 603, 532 | 1,229, 1,229, 1,158 | 1,229, 1,229, 1,158 | 0.607, 0.955, 0.955 | 1.000, 0.989, 0.989 | 0.639, 0.984, 0.984 |
| `pf-010` | 141, 315, 241 | 319, 729, 729 | 616, 554, 616 | 0.339, 1.000, 1.000 | 1.000, 0.834, 0.924 | 0.493, 0.727, 0.854 |
| `ld-006` | 495, 343, 306 | 495, 495, 495 | 622, 495, 495 | 0.794, 0.909, 0.939 | 1.000, 1.000, 1.000 | 0.753, 0.885, 0.924 |
| `policy-003` | 645, 878, 499 | 645, 878, 952 | 1,363, 1,299, 1,299 | 0.936, 0.936, 1.000 | 0.671, 0.517, 0.386 | 0.742, 0.641, 0.557 |
| `ld-016` | 808, 808, 808 | 808, 808, 876 | Unchanged | 0.632, 0.649, 0.632 | 1.000, 1.000, 1.000 | 0.837, 0.851, 0.837 |
| `pf-008` | 358, 411, 172 | 411, 411, 172 | Unchanged | 0.672, 0.672, 0.672 | 0.959, 0.919, 0.959 | 0.536, 0.528, 0.536 |
| `ld-003`, `pf-004`, `pf-011` | | Unchanged | Unchanged | | | |

**Every shorter card that grew,** one in each arm:

| Arm | Card | Words before | Words after | Precision | F1 |
|---|---|---|---|---|---|
| Sonnet 5.5 | `pf-022` | 264, 168, 168 | 353, 348, 348 | 0.874 to 0.479 | 0.903 to 0.642 |
| Sonnet 5.6 | `policy-015` | 670, 670, 438 | 670, 670, 670 | 0.459 to 0.393 | 0.624 to 0.564 |

### Where the precision went

The longer cards' precision fell by 0.0548 on 5.6 and 0.0547 on 5.5. By card:

| Card | Sonnet 5.5 | Sonnet 5.6 | What the step added |
|---|---|---|---|
| `policy-003` | 0.0155 | 0.0285 | On 5.6, six to nine paragraphs before a start that was already right in two samples. They are more support for the same point |
| `ld-017` | 0.0175 | 0.0175 | One more consequence, past the coach's end. Charlie's first answer says the card should hold it, and the label ends before it |
| `pf-010` | 0.0166 | 0.0076 | One or two paragraphs past the coach's end |
| `pf-008`, `pf-024` | 0.0052 | 0.0011 | A paragraph or two |

* **`policy-003` is a real fault, and the prompt has a gap there.** It says that once the claim is proved, more on the same point is no reason to *go on*. It never
  says so about *starting earlier*.
* **`ld-017` is partly the label's doing.** That does not change the verdict: labels stay as they are, and the rule was fixed before the recording.
* **Leaving out either card's fall would put 5.6 inside the limit.** That is a look after the fact, not a pass.
* **The change is not settled by ten cards.** On 5.6 the 95% interval for precision is -0.120 to -0.003, and for F1 -0.002 to +0.303.

### What I recommended

**One more wording, `card.extend` 1.1.0, on Sonnet 5.6 only.** It would apply the "already proved" line to the start of the cut as well as the end, and change nothing else.

* **The same rule, baseline and three samples.** Expected cost $1.00, from this recording. Caps of $1.10 a sample, $3.30 in all.
* **Last try.** If it misses any condition, the task closes with the step off.
* **The risk** is fitting the wording to these 20 cards, since the fault was found on one of them. Held-out is there to catch that.
* **Not Sonnet 5.5:** it fails two conditions, and on `pf-022` it overran in all three samples.
* **Not a waiver of condition 2.** A miss of 0.005 is a miss under a rule fixed first.

## The last wording, card.extend 1.1.0

**One sentence differs from 1.0.0,** approved word for word. 1.0.0's file, body and lock entry are unchanged.

| | On when not to start earlier |
|---|---|
| 1.0.0 | Do not start earlier for a headline, a byline, general background, or an argument for a different claim. |
| 1.1.0 | Do not start earlier for a headline, a byline, general background, an argument for a different claim, or further studies or examples that make a point the cut already proves. |

* **A dev pass would have been weaker evidence than a first-try pass.** The sentence was drafted after seeing how 1.0.0 did on these same 20 cards, and it answers a fault found on one of them.
  It did not pass even so.
* **The same test:** the rule in `482e9d4`, the same baseline, samples 4 to 6, the 20 dev cards, cuts only.
* **Nothing from 1.0.0 was reused or overwritten.** The recording has its own folder, reused only the baseline's first cuts, and its reports have 1.1.0 in their names.
* **Golden words:** none of its runs of four words is in a golden card's article, tag or need, dev or held-out. The held-out check was a program's count, 0.

### Recorded and read on 2026-12-25

All 60 looks were usable with no repair, and each recording replays. I read the three reports once, against the same rule.

| | Condition | 1.0.0 on Sonnet 5.6 | 1.1.0 on Sonnet 5.6 | |
|---|---|---|---|---|
| 1 | Longer: underlining inside, up by 0.10 or more | +0.206 | 0.635 to 0.822, +0.187 | Met |
| 2 | Longer: precision, down by at most 0.05 | -0.055 | 0.944 to 0.887, -0.057 | **Not met** |
| 3 | Longer: F1, up by 0.05 or more | +0.140 | 0.640 to 0.761, +0.121 | Met |
| 4 | Shorter: F1 down by at most 0.02, and precision by at most 0.03 | F1 -0.006, precision -0.007 | F1 -0.018, precision -0.014 | Met |
| 5 | Without the card that gains most, inside still up by 0.05 or more | +0.135 | +0.114 | Met |
| 6, passages | Every cut one unbroken passage that holds the first cut | 0 of 60 broken | 0 of 60 broken | Met |
| | **Goes on to markup** | No | **No** | |

**Each longer card whose cut changed.** Words are samples 4, 5 and 6. The rest are averages of the three.

| Card | First cut, words | 1.1.0, words | Inside: first, 1.0.0, 1.1.0 | Precision: first, 1.0.0, 1.1.0 | F1: first, 1.0.0, 1.1.0 |
|---|---|---|---|---|---|
| `ld-017` | 218, 218, 218 | 2,441 in all three | 0.157, 1.000, 1.000 | 1.000, 0.825, 0.825 | 0.192, 0.904, 0.904 |
| `pf-024` | 603, 603, 532 | 1,229, 1,229, 1,158 | 0.607, 0.955, 0.955 | 1.000, 0.989, 0.989 | 0.639, 0.984, 0.984 |
| `pf-010` | 141, 315, 241 | 141, 616, 554 | 0.339, 1.000, 0.836 | 1.000, 0.924, 0.962 | 0.493, 0.854, 0.693 |
| `ld-006` | 495, 343, 306 | 570, 495, 495 | 0.794, 0.939, 0.909 | 1.000, 1.000, 0.954 | 0.753, 0.924, 0.866 |
| `policy-003` | 645, 878, 499 | 1,816, 1,299, 1,299 | 0.936, 1.000, 1.000 | 0.671, 0.386, 0.355 | 0.742, 0.557, 0.522 |
| `pf-008` | 358, 411, 172 | 358, 580, 172 | 0.672, 0.672, 0.672 | 0.959, 0.959, 0.971 | 0.536, 0.536, 0.593 |

`ld-003`, `ld-016`, `pf-004` and `pf-011` are unchanged in every sample.

**Every shorter card that grew:**

| Card | Words before | Words after | Precision | F1 |
|---|---|---|---|---|
| `pf-027` | 489, 489, 489 | 489, 489, 2,890 | 0.278 to 0.201 | 0.436 to 0.320 |
| `policy-015` | 670, 670, 438 | 670, 670, 670 | 0.459 to 0.393 | 0.624 to 0.564 |

**Why the new sentence did not work:**

* **It did not stop the fault it was written for.** On `policy-003` two samples gave the same answer as under 1.0.0, and the third started nine paragraphs earlier still. That card alone costs 0.032 of
  the 0.057.
* **`pf-027` shows a second fault,** in one sample of three. The step crossed a long stretch about something else to reach later support for the tag. Charlie's third answer and the prompt both say not to.
* **`ld-017` costs 0.018,** as before. The step takes in one more consequence, which Charlie's first answer says the card should hold, and the label ends before it.
* **The other differences between the wordings may be chance.** On `pf-027` 1.1.0 was given the same first cut three times and answered differently once. With three samples each, I cannot tell a draw like
  that from the wording's effect.
* **Ten cards leave it uncertain.** The 95% interval for the longer cards' precision is -0.128 to -0.006, and for F1 -0.013 to +0.286.

**So the task closes,** as the third ruling says. A step that asks a model where the argument ends finds much of the missing text, but wording alone has not made it stop in the right place.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `longer-cards-hold-the-coachs-whole-argu` | Done | Proposal, rulings, build, and three arms recorded and read. None passes, so the step stays off |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, then the PM's ruling | PASS | The proposal is above, and the PM ruled GO on 2026-12-25, before anything was built |
| ac2: a new version or step with tests failing first, no released version changed | PASS | Second look: 18 of 21 tests failed against a skeleton for lack of the step. Script: the first 17 of 20 all failed against bare options. Of the three added later, one failed first on a real bug, and planted breaks cover what the other two check. `prompts/` gains two files, `card.extend` 1.0.0 and 1.1.0, and their lock entries. No other prompt changes |
| ac3: the ruled arms are recorded and read once | PASS | Three arms recorded by the operator, each read once with `python -m tests.evals.card_spans.second_look_rule`, longer and shorter cards apart. None passes. The rule file is unchanged since `482e9d4`, before any recording. Dev has not moved |
| Node: `uv run pytest tests/evals/card_spans -k "select or selection"` | PASS | `218 passed in 6.79s` |

**How the figures were checked**

| Check | Result |
|---|---|
| The replayed baseline cuts against the committed reports' dev rows | 59 of 60 equal in selection size and in underlining inside. The 60th, `pf-024` in sample 6, was refused at markup, so its row records no cut |
| The spec's figures | Reproduced: 36% and 4% outside, underline F1 0.37 and 0.61 |
| Model calls, network | None. Sockets were blocked in the replay |

**Checks on the build**

| Check | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `8920 passed in 313.49s` over 273 of 912 test files, then the slow ones, `12 passed in 25.10s` |
| `--as-recorded` replays of samples 4, 5 and 6 with the step off | Each reproduces its committed report |
| After 1.0.0's lock: every test file that loads the prompts or their lock | `1 failed, 2529 passed in 54.58s`. The one was [deviation 5](#deviations-from-the-spec) |
| After 1.1.0's lock and the evaluation-only list: the same, with the manifest's, the rule's and the promotion check's files | `2820 passed in 50.48s`, that one among them |
| The affected set again, on this state | `11886 passed, 2 xfailed in 264.23s` over 368 of 912 test files, then the slow ones, `12 passed in 24.85s` |
| After 1.1.0's reports were added, with no code changed since that run: the tests that read the committed reports, in two parts | `117 passed in 2.67s` and `515 passed in 28.00s` |
| Merged with `origin/dev` at `9717555` in a scratch clone: the runner, the rules, the prompt lock and the manifest | No conflict, `434 passed in 20.08s` |
| Planted breaks | 46 of 46 caught: 9 in the step, 15 in the pass rule, 18 in the script, 4 in the evaluation-only list |
| `ruff check`, `ruff format --check`, `pyright` (whole project), `lint-imports` (24 contracts), `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | Clean |
| Left to the pull request's CI | `tests/smoke` and the command line's `bucket_mode` tests. No file in either changed |

## Files changed

The files under [What was built](#what-was-built), their tests, `prompts/card/extend@1.1.0.md`, the evaluation-only list (`config/promoted.yaml`, `promotion_manifest.py`, its test and the promotion runbook), the evaluation's `runner.py`, `report.py` and `reused_answers.py`, the spec's package list and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 76: 21 for the step, 30 for the pass rule, 20 for the script, 5 for the evaluation-only list | 0 | About 6 |

Nothing was removed, because no behaviour was replaced.

## Deviations from the spec

The first two were raised with the proposal. The rest are from the build.

1. **"The fault is mostly card.select's" is only partly right.** If every cut held all of the coach's underlining and card.markup did as well
   as it does now, underline F1 would be about 0.48 on the longer cards and 0.63 on the shorter. That closes about 40% of the gap. Inside the cut,
   markup finds 66% of the coach's underlining on the longer cards and 82% on the shorter.
2. **The spec's packages lack two places the recommended step needs** ([question 3](#the-pms-ruling-2026-12-25)). A move of dev would also touch the command line's `container.py`, and one
   of the web `debate_workers`. Neither is asked for now. **Ruled:** both places are now in the spec's packages.
3. **There is no dev setting,** though the proposal said "behind a dev setting". `container.py` is not to be touched, so nothing would read one. The step is
   off because no caller passes `extend_version`. If dev moves, that is when it needs a setting.
4. **The prompt is committed as a draft, not released.** A released prompt can never be edited, and the PM may want to change a word.
   **Ruled:** accepted, with deviation 3. It was released after the PM's yes, with the body unchanged.
5. **Releasing the prompt failed one test. Ruled and fixed.** Every prompt in the lock had to be pinned in `config/promoted.yaml`, which lists what production sends, and production does
   not send `card.extend`. By the third ruling that file now has a list, `evaluation_only`, holding `card.extend` alone. No pin, route or default moved.
   * **The check** accepts a listed prompt by name, refuses one that is also pinned, and refuses a name the lock does not hold. Of the five new tests, all failed first.
   * **`scripts/compare_evals.py` and the `prompt-promotion` workflow need no change.** The workflow only runs that script, and the script reads the file key by key and passes over ones it does not
     know. I ran its gate on real commits:

     | `main`'s copy | The branch's copy | Result |
     |---|---|---|
     | No list, as `origin/main` is today | The list | Passes: "promoted state is unchanged" |
     | The list | The list, and another change to the file | Passes, the same |
     | The list | No list | Passes, the same |
     | The list | The list, and `card.select`'s pin moved | Refused, as it should be, for want of a report |
   * **So the gate does not enforce the list.** `test_promotion_manifest.py` does, in the pull request's CI.
6. **One test, on its first failing run, reached for the real recording router.** The test suite's network block stopped it. No call left the machine and
   nothing was logged. These tests now fail at once if that router is built.

## Decisions and assumptions

* **Baseline samples 4 to 6 are `v1-e09-t17`'s three guided samples on the dev cards.** `v1-e09-t18` reused them, so they are not three more. A
  fourth, from `v1-e09-t17`'s discarded first day, agrees: 35% and 4% outside.
* **The kind of text missed is my reading,** one reader, not the coach's.
* **Held-out cards:** no text, label, cut or score was opened. One count of tokens averaged the usage figures of all 30 saved answers in a
  recording, held-out ones among them. I counted again on dev alone, and only those figures are used. In the build, programs read held-out files twice: the
  three whole-sample replays, whose detail I deleted unopened, and the count of shared words under [the prompt](#the-prompt).
* **The proposal's analysis scripts are not committed.** The pass rule is, and it reproduces the baseline's figures.

## Operator follow-ups

**None. No recording is left to run.** What ran, every sample `exit=0`:

| Arm | Spent | Cap | Commands, as run |
|---|---|---|---|
| `card.extend` 1.0.0, Sonnet 5.5 | $0.73 | $2.70 | This report as of `c61f57a` |
| `card.extend` 1.0.0, Sonnet 5.6 | $1.00 | $3.30 | The same |
| `card.extend` 1.1.0, Sonnet 5.6 | $1.00 | $3.30 | This report as of `f27af91` |
| **In all** | **$2.74** | **$9.30** | |

Each cap was checked first against the budget guard's worst case, and no call was refused. Those checks are in the same two versions of this report.

## Follow-up work

* **Longer cards still lose a third of the coach's underlining.** The way left untried in [the comparison](#the-ways-to-fix-it-compared) is worked examples, `v1-e09-t19`. The faults above are ones an
  example could show and a rule did not fix: starting too far back on `policy-003`, and crossing a long stretch on `pf-027`.
* **The step's code, both prompt versions and the reports stay,** switched off. `card.extend` stays on the `evaluation_only` list, because a released prompt stays in the lock.
* **If `v1-e09-t39` changes `ld-017`'s label,** all three arms can be scored again from the saved answers at no cost. Without that card's fall both Sonnet 5.6 arms would be inside condition 2's limit, at -0.037 and -0.040. That is a
  look after the fact and not a pass, and a new try would need cards these wordings have not been fitted to.
* **Three labels to ask Charlie about,** for `v1-e09-t39`, because they differ from the answers above. `ld-016` and `ld-003` run on into text the tag
  does not claim, and `ld-017` stops before one more consequence. No label changes here. The PM will raise all three with Charlie.
* **card.markup on longer cards,** for the PM: it is the larger part of what is left there once the cut is right.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:**

**ACCEPTED (complete).** Read at `73248f3`. No arm meets the pass rule, so the task closes with the second look switched off, as the third ruling said. That is a finished task: the proposal, the rulings, the build and three arms read once.

What I checked:

* **The step is off for every caller.** Only the evaluation passes `extend_version`. The command line's and the worker's `CardSelector` do not, and no file of the command line, the workers or the API changed. With it off, no call is added or changed. The replays of the three baseline samples need the saved answers on the operator's Mac, so for those I rely on the session's own run.
* **The rule was not touched.** `second_look_rule.py` is as committed in `482e9d4`, before any recording.
* **The figures hold.** I ran the rule on the nine committed reports and worked out the averages again with separate code. Both agree with this report for all three arms, each card's table and the $2.74. The first cuts equal the baseline reports' on 59 of 60 cuts, and the 60th is the refused `pf-024`.
* **`card.extend` 1.1.0 differs from 1.0.0 by the one approved sentence,** besides its version and changelog. 1.0.0's file and lock entry have not changed since its release in `aa1e103`.
* **`evaluation_only` does what this report says.** No pin, route or default moved. The gate passes against `main` as it is today, without the list, and still refuses a moved `card.select` pin.
* **Nothing private is in the branch.** The reports hold counts, scores, case ids and kinds of source. I found no card text, source, author, address or home folder path. No run of five words is shared with a tag, need or cite in the public test files.
* **On today's dev (`58456ed`) it merges with no conflict.** 4,522 tests passed there: the evaluation, evidence, model, command line, worker, spec and gate tests. Lint, format, import rules, specs, links and the docs index are clean.

Rulings on what is left:

* **The step's code, both prompt versions and the reports stay,** off. `v1-e09-t56` may try the step on Sonnet 4.6. That needs its own rule, fixed first.
* **The near miss is not a pass.** Leaving out `ld-017` would put both Sonnet 5.6 arms inside condition 2, but that was seen afterwards. A changed label gives a new reading, not a new verdict.
* **I will raise the three labels (`ld-016`, `ld-003`, `ld-017`) with Charlie** for `v1-e09-t39`.
