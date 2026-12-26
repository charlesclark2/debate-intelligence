# Session report: v1-e09-t46-longer-cards-hold-the-coachs-whole-argument

| | |
|---|---|
| Task | `v1-e09-t46-longer-cards-hold-the-coachs-whole-argument` — On longer cards, the cut holds more of the argument the coach underlined |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t46-longer-cards-hold-the-coachs-whole-argument.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t46-longer-cards-hold-the-coachs-whole-argument.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t46-longer-cards-hold-the-coachs-whole-argument` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling. No prompt, code or recording was made <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**I recommend recording one new step, a second look, on two models.** After the cut is chosen, a second question asks
whether the argument starts earlier or goes on past it. It may only lengthen the cut.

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

## What the PM is asked to rule on

| | Question | Recommendation |
|---|---|---|
| 1 | What to record | [The second look](#the-recommendation-a-second-look), one wording, on Sonnet 5.5 and on Sonnet 5.6, both at effort high. No new card.select wording now |
| 2 | The pass rule | [The seven conditions](#the-pass-rule), committed before the prompt is recorded |
| 3 | Files outside the spec's packages | Add `debate_core.evidence` (the answer's schema) and `scripts/run_card_span_eval.py` (an option to run the step) |
| 4 | The budget | $3 to $10 in all, with a cap on each sample. [The estimate](#cost-of-the-recordings) |
| 5 | How far past a digression the step may go | Past a short aside, not past a long turn to another subject. [Why](#charlies-answers-and-what-they-change) |

Charlie has answered [both questions](#charlies-answers-and-what-they-change). One follow-up is open, on row 5, and the prompt's wording depends on it.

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
the aside: if new support for the tag follows, the cut goes on through it, and if not, the cut stops before it. A closing line that only repeats the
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

Fixed before any recording and never changed after. Selection is scored on the cut alone, and refused cuts are counted apart. **On dev an arm must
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
* **A step that followed Charlie's answers exactly would pass conditions 1 to 4,** if row 5 is ruled as recommended.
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

**The second answer changed the design.** The step was to stop at the first turn to another claim. It now looks past one, as
[described above](#the-recommendation-a-second-look).

**What the answers mean for the dev cards they touch:**

| Card | By the answers | The coach's card |
|---|---|---|
| `ld-017` | Goes on through every consequence, across a short aside. The article has one more such section after the coach's end, so the cut would be about 2,440 words | Ends at 2,020 words |
| `ld-016` | Takes in one more paragraph, then stops. Only a closing line returns to the tag, and it adds nothing new | Goes on three paragraphs further |
| `ld-003` | Its end is already right: nothing after it supports the tag | Goes on three paragraphs further |
| `pf-033` (shorter) | **Depends on how far is too far.** Strong support returns after more than 20 paragraphs on other subjects | Stops before them, at 351 words |

**Read at its widest, the second answer would break the shorter cards.** `pf-033` would grow to about 2,970 words, nearly all of it outside the
coach's card. So I scored a perfect step under each reading. Every other card gets the coach's own start and end, except `ld-003` in the narrow reading, whose cut stands:

| A perfect step that | Longer: inside | Longer: precision | Longer: F1 | Shorter: precision | Shorter: F1 | Conditions 1 to 4 |
|---|---|---|---|---|---|---|
| Goes on past a short aside only, and stops once the tag is proved | 0.890 | 0.933 | 0.880 | 0.782 | 0.834 | Met |
| Goes on to the last support anywhere in the article | 1.000 | 0.893 | 0.938 | 0.643 | 0.721 | Fails 2 and 4 |

"Once the tag is proved" matters on `policy-006`. Its article goes straight on to more studies on the same point, and the coach stopped at the ones the tag
describes. The first answer is about consequences, so I have not stretched it to further reasons.

**Neither reading puts a number in the code.** How long an aside may be is the prompt's judgement, so no limit refuses or shortens a card.

**One follow-up for Charlie:** when more support for the tag comes only after a long stretch about something else, should one card run through all of
it? *I recommend no: go past a short aside, but stop at a long one and leave the later part for a second card. That is what you did on `pf-033`.*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `longer-cards-hold-the-coachs-whole-argu` | In progress | The diagnosis and the proposal are done. Building waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, then the PM's ruling | NOT RUN | The proposal is above: each longer card, the grouping's part, each fix's cost and the pass rule. The PM's ruling is open |
| ac2: what is ruled in is a new version or step, with tests failing first | NOT RUN | Nothing may be built before the ruling |
| ac3: the ruled arms are recorded and read once | NOT RUN | Needs the ruling, then the operator |
| Node: `uv run pytest tests/evals/card_spans -k "select or selection"` | NOT RUN for this task | It passes today, `218 passed in 5.97s`, but no test of this task exists yet |

**How the figures were checked**

| Check | Result |
|---|---|
| The replayed baseline cuts against the committed reports' dev rows | 59 of 60 equal in selection size and in underlining inside. The 60th, `pf-024` in sample 6, was refused at markup, so its row records no cut |
| The spec's figures | Reproduced: 36% and 4% outside, underline F1 0.37 and 0.61 |
| Model calls, network | None. Sockets were blocked in the replay |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

1. **"The fault is mostly card.select's" is only partly right.** If every cut held all of the coach's underlining and card.markup did as well
   as it does now, underline F1 would be about 0.48 on the longer cards and 0.63 on the shorter. That closes about 40% of the gap. Inside the cut,
   markup finds 66% of the coach's underlining on the longer cards and 82% on the shorter.
2. **The spec's packages lack two places the recommended step needs** ([question 3](#what-the-pm-is-asked-to-rule-on)). A move of dev would also touch the command line's `container.py`, and one
   of the web `debate_workers`. Neither is asked for now.

## Decisions and assumptions

* **Baseline samples 4 to 6 are `v1-e09-t17`'s three guided samples on the dev cards.** `v1-e09-t18` reused them, so they are not three more. A
  fourth, from `v1-e09-t17`'s discarded first day, agrees: 35% and 4% outside.
* **The kind of text missed is my reading,** one reader, not the coach's.
* **Held-out cards:** no text, label, cut or score was opened. One count of tokens averaged the usage figures of all 30 saved answers in a
  recording, held-out ones among them. I counted again on dev alone, and only those figures are used.
* **The analysis scripts are not committed,** because no code comes before the ruling.

## Operator follow-ups

None. The recording blocks are written after the ruling.

## Follow-up work

* **Three labels to ask Charlie about,** for `v1-e09-t39`, because they differ from the answers above. `ld-016` and `ld-003` run on into text the tag
  does not claim, and `ld-017` stops before one more consequence. No label changes here.
* **card.markup on longer cards,** for the PM: it is the larger part of what is left there once the cut is right.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
