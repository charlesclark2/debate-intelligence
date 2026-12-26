# Session report: v1-e09-t19-few-shot-examples-for-select-and-markup

| | |
|---|---|
| Task | `v1-e09-t19-few-shot-examples-for-select-and-markup` — Card prompts carry a few worked examples, chosen by similarity to the need |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t19-few-shot-examples-for-select-and-markup.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t19-few-shot-examples-for-select-and-markup.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t19-few-shot-examples-for-select-and-markup` |
| Session status | COMPLETE: closed as a recorded miss by the PM's ruling of 2026-12-26 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Closed as a recorded miss.** Neither arm passes the rule, so nothing is marked up and held-out is untouched. Dev stays on `card.select` 1.4.0, and 1.6.0 to 1.8.0 are [pinned nowhere](#the-pms-third-ruling-of-2026-12-26).

* **1.7.0 (the examples) fails four conditions:** 1, 4, 5 and 8. It gains too little on the longer cards and makes the shorter ones worse.
* **1.8.0 (the examples and the line on length) fails two:** 4 and 8. It meets every condition on the longer cards, but the shorter ones get worse and it cuts `policy-011` too short.
* **The new uniqueness paragraph alone made its one dev card worse.** On 1.6.0, `pf-027` missed the coach's card completely in all three samples.
* **The recording cost $2.97** of the $10.65 allowed. No answer was repaired or refused, and no sample reached its cap.

Go to: [the result](#the-result), [the PM's rulings](#the-pms-rulings-of-2026-12-26), [the held-out count](#the-held-out-count), [the second ruling](#the-pms-second-ruling-of-2026-12-26), [the examples](#the-examples), [how they are chosen](#how-the-examples-are-chosen), [the uniqueness paragraph](#the-uniqueness-paragraph), [the arms](#the-arms), [the pass rule](#the-pass-rule), [what a dev pass proves](#how-much-a-dev-pass-proves), [cost](#cost-and-caps), [Sonnet 4.6 and `v1-e09-t56`](#sonnet-46-and-v1-e09-t56).

## The result

Recorded by the operator on 2026-12-26 and replayed offline: all nine recordings replay to the same cuts and costs. The full tables, with intervals and every card, are in [`docs/data/card-span-worked-examples.md`](../data/card-span-worked-examples.md).

| | Condition | Asks | 1.7.0 | 1.8.0 |
|---|---|---|---|---|
| 1 | Longer: the coach's underlining inside the cut | +0.10 | **+0.064, no** | +0.190, yes |
| 1 | The same, `ld-016` at the ruled end | +0.10 | **+0.062, no** | +0.184, yes |
| 2 | Longer: precision | -0.05 at most | +0.005, yes | -0.037, yes |
| 3 | Longer: F1 | +0.05 | +0.053, yes | +0.108, yes |
| 3 | The same, `ld-016` at the ruled end | +0.05 | +0.051, yes | +0.100, yes |
| 4 | Shorter: precision | +0.08 | **-0.072, no** | **-0.024, no** |
| 4 | Shorter: F1 | Not below | **-0.079, no** | **-0.063, no** |
| 5 | Condition 1 without the card that gains most | +0.05 | **+0.041, no** | +0.117, yes |
| 5 | The same, `ld-016` at the ruled end | +0.05 | **+0.039, no** | +0.111, yes |
| 6 | Not one unbroken passage; refused | 0; 2 at most | 0; 0, yes | 0; 0, yes |
| 8 | Six cards right today | Each -0.10 at most | **`ld-013` fails** | **`policy-011` fails** |

Condition 7 needs markup, which neither arm reaches.

**Condition 8, card by card.** F1 is the average of three samples, and "worst" is the lowest one:

| Card | 1.4.0 | 1.7.0 (worst) | 1.8.0 (worst) |
|---|---|---|---|
| `ld-013` | 1.000 | **0.764 (0.764)** | 1.000 (1.000) |
| `ld-016`, ruled end | 1.000 | 0.986 (0.958) | 0.958 (0.958) |
| `pf-004` | 0.973 | 0.973 (0.973) | 0.973 (0.973) |
| `pf-011` | 0.926 | 0.926 (0.926) | 0.926 (0.926) |
| `policy-006` | 1.000 | 1.000 (1.000) | 1.000 (1.000) |
| `policy-011` | 0.995 | 0.995 (0.995) | **0.762 (0.762)** |

**Each group apart,** from 1.4.0 to each arm:

| Cards | F1, 1.7.0 | F1, 1.8.0 | Precision, 1.7.0 | Precision, 1.8.0 |
|---|---|---|---|---|
| Longer (10) | 0.640 to 0.694 | 0.640 to 0.748 | 0.944 to 0.949 | 0.944 to 0.907 |
| Shorter (10) | 0.773 to 0.693 | 0.773 to 0.710 | 0.782 to 0.710 | 0.782 to 0.758 |
| Answers (8) | 0.756 to 0.706 | 0.756 to 0.684 | 0.777 to 0.765 | 0.777 to 0.736 |
| Uniqueness (1) | 0.436 to 0.436 | 0.436 to 0.436 | 0.278 to 0.278 | 0.278 to 0.278 |
| All (20) | 0.706 to 0.693 | 0.706 to 0.729 | 0.863 to 0.830 | 0.863 to 0.832 |

* **Most of 1.8.0's gain is two impact cards.** `ld-017` gains 0.712 of F1 and `pf-024` gains 0.356. Without `ld-017`, the other nine longer cards gain 0.041 on average.
* **The shorter cards' loss is not one card.** `pf-026` loses most, but without it the other nine still lose 0.048 on 1.7.0 and 0.043 on 1.8.0.
* **Luck between samples does not explain it.** Three samples cut 11 of the 20 cards identically on 1.7.0 and 15 on 1.8.0, and both arms miss condition 4's precision by at least 0.10.

**The uniqueness card, `pf-027`.** The coach's card is paragraph 1:

| Version | Paragraph | Examples | Cut, all three samples | F1 |
|---|---|---|---|---|
| 1.4.0 | Old | No | 1 to 4 | 0.436 |
| 1.6.0 | New | No | **15 to 20** | **0.000** |
| 1.7.0 and 1.8.0 | New | Yes | 1 to 4 | 0.436 |

The new paragraph alone moved the start to the wrong place, and the examples moved it back. It is one card, so it says nothing about uniqueness cards in general.

## The PM's rulings of 2026-12-26

| | Ruling | What was done |
|---|---|---|
| 1a, 1b | Two examples replaced | In, word for word |
| 1c | Plain American words | In. One more word changed: "the small traders who then moved in" is "the small businesses that then moved in" |
| 1d | The answers paragraph stops once the claim is answered | [The new sentence](#the-answers-sentence), in 1.7.0 and 1.8.0 |
| 1e | "not a heading, a caption or a byline" goes back | In, as ["but not a heading, a caption or a byline"](#the-uniqueness-paragraph) |
| 2 | Chosen by card type, none for a missing type or kritik | Held by tests |
| 3, 4 | Both arms, and 1.8.0's line | [Recorded, neither passes](#the-result) |
| 5, 6 | The rule with three changes, and `ld-016` on both ends | [Committed](#the-pass-rule) |
| 7 | The coach's blind reading after held-out | Not reached |
| 8 | The held-out count, numbers only | [1 at first, now 0](#the-held-out-count) |
| 9 | Caps of $26.85, a separate go for each step | [Worked out again](#cost-and-caps) |
| 10 | Sonnet 4.6 waits | Nothing done |

### The PM's second ruling of 2026-12-26

| | Ruling | What was done |
|---|---|---|
| 1 | A program gives only the line, never the words. Two tries | [0 on the first try](#the-held-out-count) |
| 2 | The general rule stays as it is in these two arms | See below |
| 3 | "harbor", before the next count | Done first |
| 4 | The answers sentence and the uniqueness paragraph approved | Locked as they stood |
| 5 | "that then moved in" approved | Locked as it stood |
| Go | The first recording step, if the count is 0, the versions are locked and tested, and the rule is unchanged | All three held. [Recorded and read](#the-result) |

**The general rule pulls against the answers rule.** The prompt tells every card to run "through each reason, each piece of evidence and the consequence the author draws from them". The answers paragraph says to stop once the claim is answered. Both arms keep the general rule.

**Two of the eight answers cards end after the coach's last paragraph:**

| Card | Coach's card | 1.4.0 | 1.7.0 | 1.8.0 |
|---|---|---|---|---|
| `policy-003` | 41 to 47 | Past it in two samples | To 51 in one sample | To 51 in all three |
| `pf-026` | 1 to 3 | 1 to 10 | 8 to 10 in all three | 8 to 10 in two, 1 to 10 in one |

* **On `pf-026` the fault is worse than running on:** a cut of 8 to 10 holds none of the coach's card.
* **`policy-011` went the other way on 1.8.0.** It stops at 6, and the coach's card runs to 9.
* **I can't say the general rule caused these.** Both arms carry both sentences, so the recording can't tell them apart.

**The rule since `bf96ca0`.** No condition, threshold, card or figure has changed. `1de9a7b` changed the path where the file finds its three baseline cuts reports, and those reports moved without a byte changed.

### The PM's third ruling of 2026-12-26

| | Ruling | What was done |
|---|---|---|
| 1 | Closed as a recorded miss: no markup, no held-out, dev stays on 1.4.0 | The unused caps lapse |
| 2 | No more wording on these 20 cards. The length line alone is the first idea after `v1-e09-t39` | [Follow-up work](#follow-up-work) |
| 3 | The uniqueness paragraph stays unused until there are more uniqueness cards | [Follow-up work](#follow-up-work) |
| 4 | 1.6.0, 1.7.0 and 1.8.0 stay released and locked, pinned nowhere | Checked, below |
| 5 | Sync with dev, and set the task to Succeeded | Done |

**Nothing names the three versions as what to run:**

| Where | `card.select` version |
|---|---|
| `config/profiles/dev.toml` | 1.2.0, and 1.4.0 for a card with a type |
| `config/promoted.yaml` (prod) | 1.1.0, and no typed version |
| The defaults in `card_selection.py` | 1.1.0, and no typed version |
| Routing files, `infra`, workflows | None named |

* **The prompt registry has a "latest" lookup,** which would now give 1.8.0. No code asks it for `card.select`, and a model call that names "latest" is refused.
* **The evaluation script runs them only when asked,** with `--select-version`.

### The held-out count

Runs of four words shared between the 11 new texts (the seven examples, the opening words, the uniqueness and answers paragraphs, and 1.8.0's length line) and the golden cards:

| Count | Dev articles, needs, tags, cites | Held-out needs, tags, cites | Held-out articles |
|---|---|---|---|
| First, on 2026-12-26 | 0 | 0 | 1, in the impact example |
| **On the locked words** | **0** | **0** | **0** |

* **The program named one line of the impact example and nothing else.** Its last article line now reads "20: the harbor's history". The old wording is left out here, because it held the shared run.
* **I don't know which words were shared,** and no held-out text was printed.
* **The count works.** Every held-out card's own need was found in its own words, and 19 of 20 on dev.

## The proposal, as ruled

### Where 1.4.0 starts and stops today

The baseline is `card.select` 1.4.0 on Sonnet 5.5 at effort high, samples 4 to 6. I replayed its 60 dev cuts, and they give `v1-e09-t46`'s five figures exactly.

| Fault | Cuts of 60 | Dev cards |
|---|---|---|
| Runs at least 100 words outside the coach's card | 11 | `pf-026`, `pf-027`, `policy-015` in all three samples, `policy-003` in two |
| Leaves some of the coach's card out | 31 | `ld-017`, `ld-003`, `pf-024`, `pf-010` and others |

* **Dev shows the fault the coach saw on real cards.** `pf-026` takes the whole article, 552 words, for a 117-word card. `pf-027` cuts 489 words for a 141-word card. `policy-015` starts two to four paragraphs early.
* **The prompt's usual length fits half the cards.** Of the coach's 20 cards, 5 are under 250 words, 10 are between 250 and 750, and 5 are over 750. The coach's ten real cards ran from 60 to 363.

### The examples

Each shows paragraph numbers, a few words on what each paragraph does, the right start and end, and why. **All are invented, and none is a dev card.** The labels (setup, argument, short aside) follow `v1-e09-t56`'s, so both tasks teach the same terms.

| Example | Shown to | What it teaches | The card |
|---|---|---|---|
| [One claim of two](#one-claim-of-two) | Every typed card | Take only the claim the need asks for, not the whole article | 11 of 19 paragraphs |
| [Short and whole](#short-and-whole) | Every typed card | A card can be rightly short, and never crosses a long stretch to later support (`pf-027`'s fault under the second look) | 2 of 23 |
| [Link](#link) | Link | Start where the action is introduced, cross a short aside, stop before examples the tag does not mention | 7 of 13 |
| [Internal link](#internal-link) | Internal link | Prove the middle step, holding every step between the cause and the result | 5 of 14 |
| [Impact](#impact) | Impact | Hold every consequence in a run, however long, and stop at what should be done | 13 of 20 |
| [Answers](#answers) | Answers | Don't reach back or run on for more support once the claim is proved (`policy-003`'s fault) | 4 of 20 |
| [Uniqueness](#uniqueness) | Uniqueness | The coach's rule: start at the first claim the card uses | 4 of 15 |

**No run of four words in them is in a dev card's article, need, tag or cite.** Against held-out it is [0 too](#the-held-out-count).

These words come first:

```text
Three worked examples follow. Their articles are invented. Each line says what one or more paragraphs do, not what they say. The examples show where a card starts, where it stops and why. Take nothing else from them: not a claim, not a paragraph number and not a length. The length of your card comes from your own source.
```

#### One claim of two

```text
Example: the article proves two claims, and the need asks for the first
Research need: Night buses help shift workers keep their jobs
The article:
1: a headline
2: setup: the city began running buses all night last spring
3: setup: who rides them, such as cleaners, bakers and porters
4 to 5: argument: riders who used to lose shifts because they had no way home, and how many
6: argument: the reason, which is that early and late shifts start when nothing else runs
7 to 8: argument: employers whose night staff now stay longer
9: a short aside about the drivers' uniforms
10 to 12: argument: steady shifts led to raises and then to permanent jobs
13 to 16: a second claim, that the same buses make the streets safer, with figures of its own
17 to 19: what the buses cost and how the city will pay
The card: paragraphs 2 to 12.
Why: The need asks only about jobs, and the author is still proving that at 12, so the card runs that far. Paragraphs 13 to 16 praise the same buses, but they prove something else, so they belong in another card. Had the need asked what night buses do for the city, the safer streets would be one more consequence, and the card would hold them too.
```

#### Short and whole

```text
Example: the card is short, and more support comes much later
Research need: Street trees cool the homes beside them
The article:
1 to 6: a morning with the gardener who waters the trees
7: argument: homes on streets with trees stay cooler in summer, and by how much
8: argument: the reason, which is shade on the walls and water from the leaves
9 to 21: something else: birds, house prices and an argument over fallen leaves
22: a second study that also finds cooler bedrooms
23: a call to plant more trees
The card: paragraphs 7 to 8.
Why: Two paragraphs make the claim, measure it and give the reason. That is under a hundred words, and it is a whole card. A listener needs nothing from 1 to 6 to follow it. Paragraph 22 supports the claim too, but a long stretch about other things stands in the way, and a card never runs through one to reach more support.
```

#### Link

```text
Example: a link card starts where the action is introduced
Research need: Taxing empty stores brings small businesses back downtown
The article:
1: a headline and the writer's name
2: setup: the town now taxes any store left empty for a year
3: setup: who pays the tax, and how much
4: argument: why owners used to keep stores empty, which was to wait for a higher rent
5: argument: the tax makes waiting cost more than renting the store out cheaply
6: a short aside about the mayor's first job
7: argument: rents fell within a year
8: argument: the small businesses that then moved in
9 to 12: something else: taxes on second homes, parking spaces and unused land
13: a closing line that calls the store tax a success
The card: paragraphs 2 to 8.
Why: The effect is in 7 and 8, but 2 to 5 are how the tax causes it, so the card starts at 2. It goes on through the aside, because new support follows straight after. It stops at 8. The other taxes are examples the need does not mention, and the closing line only says the claim again.
```

#### Internal link

```text
Example: an internal-link card proves the middle step of an argument
Research need: Losing bees makes fruit more expensive
The article:
1 to 3: a beekeeper's working day
4: something else: where the honey in stores comes from
5: argument: half the bees in the valley have died
6: argument: without bees, apple blossoms do not turn into apples
7: argument: farmers now pay to rent bees or pollinate by hand
8: argument: the harvest is smaller all the same
9: argument: with fewer apples to sell, the price in stores went up by a third
10 to 14: the rules on pesticides that the writer wants changed
The card: paragraphs 5 to 9.
Why: An internal link connects a cause to a result that matters. Here the cause is losing bees and the result is higher fruit prices. Another card proves what kills the bees, and another proves why high prices hurt people. This card must show how the one leads to the other, so it holds every step between them. It starts at 5, where the cause is introduced, and not at 9, which only gives the result. Paragraphs 1 to 3 are about bees too, but no step depends on them. It stops at 9, where the result is reached.
```

#### Impact

```text
Example: an impact card holds every consequence in the run
Research need: Losing the ferry would empty the island
The article:
1: a headline
2: setup: the ferry may stop running after this winter
3 to 4: argument: the clinic loses its nurse and its medicines
5: a caption under a photograph
6: a heading
7 to 8: argument: the school cannot keep its teachers, and closes
9: a short aside about the ferry's age
10 to 12: argument: the catch cannot reach a market, and the boats are sold
13 to 14: argument: families leave, as they left two islands nearby that now stand empty
15: a heading
16 to 19: what the council should do instead
20: the harbor's history
The card: paragraphs 2 to 14.
Why: The author sets out one consequence after another of the same loss, so the card holds all of them, through to the worst. The caption, the heading and the short aside do not end the run. This card is over a thousand words, and that is right for it. It stops at 14, because at 15 the author turns to what should be done.
```

#### Answers

```text
Example: an answers card stops once the other side is answered
Research need: Ending homework does not lower exam grades
The article:
1 to 4: something else: children sleep better without homework
5 to 9: older and smaller studies that lean the same way as the claim
10: setup: the view the author answers, that grades fall when homework ends
11: argument: two hundred schools ended homework and their grades held steady
12: argument: the reason, which is that lessons were used better
13: argument: the same result for the oldest students, the critics' strongest case
14 to 17: more schools where the same thing happened
18 to 20: what schools should do with the time
The card: paragraphs 10 to 13.
Why: It starts where the author sets up the view being answered. Paragraphs 5 to 9 support the claim as well, but 11 to 13 prove it without them, so the card does not reach back. It stops at 13, where the critics' last reason is met. Paragraphs 14 to 17 repeat a point already proved.
```

#### Uniqueness

```text
Example: a uniqueness card starts at the first claim it uses
Research need: Visits to town libraries are rising and will keep rising
The article:
1 to 5: something else: how one library was built, and who designed it
6: setup: who counts the visits, and how
7: argument: visits have gone up every year since the opening hours changed
8: argument: this year's figure, the highest so far
9: argument: a forecast that next year will be higher again
10 to 15: what a larger grant would change
The card: paragraphs 6 to 9.
Why: The first claim the card uses is in 7, and 6 is there so that the figures make sense on their own. The card does not start at the article's opening, which is about a building. It stops at 9, before the author turns from where things are heading to what new money would change.
```

**Where they go:** in the user turn, after the card type's paragraph and the one-passage rule, and before the source. The card type's own example comes first, then the two shared ones. Paragraphs are written `7:` and not `[P7]`, so they can't be taken for the source's.

### How the examples are chosen

**By card type.** The type says what the card has to prove, and that decides where it starts and stops. It is given with the need and never guessed, as today.

* **Matching the need's words does not work here.** 18 of the 20 dev needs share no content word with any example's need. Two needs match on one word each ("back" and "small"), both with an example of the wrong type.
* **I would not match by meaning either.** It adds a model call to every cut and would match subjects, and no example shares a subject with a real need.
* **When nothing is similar,** which means no type is given or the type is kritik, no example is shown. The prompt is then word for word what 1.4.0 sends today. No recording here would have measured examples on those cards.
* **The examples live in the prompt file,** so the prompt's lock covers them. No example can change without a new version.

**How tests hold that no card sees itself:**

1. **No example shares a run of four words** with the need, tag or cite of any golden card, dev or held-out. This runs in CI. An example made from a dev card's need, or a held-out one's, is planted and found.
2. **Every example shown must be one of the seven the coach read.** A new one fails until someone adds it.
3. **Each type gets its own example and the two shared ones.** No type and kritik get none, and both arms then render exactly as 1.4.0.
4. **Each example's card is one run of the paragraphs it lists,** and every paragraph is listed once.

The articles are not in the repository, so the count against them ran on this Mac and is not in CI.

### The answers sentence

| 1.4.0 | 1.7.0 and 1.8.0 |
|---|---|
| Run through every reason and piece of evidence the author gives against the claim. | Run through every new reason the author gives against the claim, with the evidence that proves it, and stop once the claim is answered, even when the next paragraphs are more examples of the same proof. |

It is not in 1.6.0, which only shows what the uniqueness paragraph does.

### The uniqueness paragraph

```text
This is a uniqueness card. It proves where things stand and where they are heading without the plan or the other side's action: current facts, a trend that is underway, and what the status quo will bring. Uniqueness often predicts: whether a bill will pass or fail, which party will win an election, whether a trend will continue. A forecast of the status quo's own course belongs in the card as much as a description of the present. Start the card where the source makes the first claim, or gives the first warrant, that the card uses, with enough context before it for the card to read on its own. That place may be the article's opening or far into the article, but not a heading, a caption or a byline: do not start at the opening only because it is the opening. The card does not need a sentence that argues a claim, so do not skip ahead to a later paragraph only because it states the need's claim more plainly. Prefer the most recent facts and forecasts the source gives, with their dates. Stop where the source turns from the status quo and its course to what a new action would change, or to recommending one. When that part is short, the card is short: do not pad it. In argument_role, answer uniqueness.
```

**Only two sentences change.** They carry the coach's rule on where a uniqueness card starts:

| 1.4.0 | New |
|---|---|
| Start the card at the first coherent part of the article, usually its opening paragraphs: the first stretch of prose that makes sense on its own, not a heading, a caption or a byline. | Start the card where the source makes the first claim, or gives the first warrant, that the card uses, with enough context before it for the card to read on its own. |
| Give the listener enough context to follow what the article is saying, beyond the claims and warrants the card itself relies on. | That place may be the article's opening or far into the article, but not a heading, a caption or a byline: do not start at the opening only because it is the opening. |

* **It fits `v1-e09-t25`.** The cut still starts at the first word of the paragraph that holds that claim or its context.
* **I left its stopping sentences alone,** so the change is the coach's rule and nothing else. The examples do the teaching about where to stop.

**How its effect is told apart.** Only a uniqueness card is ever sent this paragraph, so on the 11 dev cards that are neither uniqueness nor answers, any change comes from the examples. The 8 answers cards also have a new sentence, so they are reported apart. On `pf-027`, the one dev uniqueness card, I would record three steps:

| Step on `pf-027` | Paragraph | Examples | What the change shows |
|---|---|---|---|
| 1.4.0 (saved) | Old | No | |
| 1.6.0 | New | No | The paragraph's effect |
| 1.7.0 | New | Yes | The examples' effect |

**The golden set can't show that this paragraph helps.** `pf-027` already starts in the right place in all three samples, so dev can only show harm, [and it did](#the-result). On held-out, the rule was written after `pf-014`, and `ld-019`'s label is a tool's cut of its whole article. Uniqueness cards are reported apart, with that said beside them.

### The arms

| Version | What it adds | Recorded on |
|---|---|---|
| 1.6.0 | 1.4.0 with the new uniqueness paragraph | `pf-027` only |
| **1.7.0, the first arm** | The examples, and the new answers sentence | The 20 dev cards |
| **1.8.0, the second arm** | One line on length replaced | The 20 dev cards |

All use Sonnet 5.5 at effort high, three samples each. They are built from 1.4.0's text, because the PM kept dev on it and not on 1.5.0.

**Why the second arm.** One shared example shows a whole card of under a hundred words, beside a line that says a card "usually runs to 250 to 750 words". `v1-e09-t46` also found that the tool's cut lengths don't follow the coach's (rank correlation 0.01). The line would become:

```text
- A card is as long as the argument it holds. Some are a single paragraph of about sixty words, and some run section after section past a thousand. Do not pad a short argument, and do not stop a long one because it is getting long. Never cut more than the argument, and never stop partway through the warrant.
```

* **It puts no number in code,** and nothing refuses or shortens a card.
* **The risk is over-long cuts.** 1.3.0's stronger wording on length spoiled the shorter cards, and condition 4 is there to catch that.
* **Only typed cards get the new line.** My first draft of 1.8.0 changed it for every card. The spec says a card with no type, or a kritik, reads what 1.4.0 says, so I fixed that before the lock. No typed card's words changed.

### The pass rule

**Committed in `bf96ca0`,** as [`worked_examples_rule.py`](../../tests/evals/card_spans/worked_examples_rule.py), before any recording. It never changes after one. The next commit only moved the baseline files it reads. It starts from `v1-e09-t46`'s rule. **On dev an arm must meet all eight,** on the average of three samples:

| | Condition | Today | Asks | Against `v1-e09-t46` |
|---|---|---|---|---|
| 1 | Longer cards: the coach's underlining inside the cut, up by at least 0.10 | 0.635 | 0.735 or more | Same |
| 2 | Longer cards: precision down by at most 0.05 | 0.944 | 0.894 or more | Same |
| 3 | Longer cards: selection F1 up by at least 0.05 | 0.640 | 0.690 or more | Same |
| 4 | **Shorter cards: precision up by at least 0.08, and F1 not below today's** | 0.782 and 0.773 | 0.862 and 0.773 or more | **Was: may fall by 0.03 and 0.02** |
| 5 | Without the longer card that gains most, condition 1's gain is still at least 0.05 | | | Same |
| 6 | Every cut one unbroken passage of whole paragraphs, no unsupported text, at most 2 of 60 refused | 0 refused | | No longer "holds the first cut": there is none |
| 7 | Underline F1, 20 cards, marked up as dev does now (2.2.0 on Sonnet 5.6 at medium, whole sentences), not below today's | 0.493 | 0.493 or more | **Was: 2.0.0, 0.489** |
| 8 | **Six cards cut right today each lose at most 0.10 of F1 on average, and at most 0.20 in any one sample:** `ld-013`, `policy-006`, `policy-011`, `pf-004`, `pf-011`, and `ld-016` at the ruled end | 1.000, 1.000, 0.995, 0.973, 0.926, 1.000 | | **New:** every cut is made afresh, so a right one can be lost |

**Why condition 4 changes.** Six of the coach's ten real cards ran past the argument, so "no worse" is not enough. Fixing `pf-026` perfectly gives 0.078, the most any one card can, so 0.08 needs more than one card.

* **Both ends must improve.** If only one does, that is not a pass, and the figures come to the PM.
* **`ld-016` is scored both ways.** Conditions 1, 3 and 5 must hold on the committed label, and again with the card ending at paragraph 16, where the coach ruled. Condition 8 reads it there only.
* **Conditions 1 to 5, 8 and the passage part of 6 are read on the cuts.** Only one arm is then marked up. If both hold, it is the one with the higher F1 over the 20 cards, or 1.7.0 if they are within 0.02.
* **Reported and not judged:** longer and shorter cards apart, uniqueness and answers apart, each type, words outside the coach's card, cut lengths, 95% intervals and cost.

**Held-out, once, for that arm:** three samples, ten cards together, against 1.4.0. Inside and F1 must not fall, precision may fall by at most 0.02 (it was 0.05), and at most 1 of 30 cuts is refused.

**I tried the dev rule on cuts we already have.** These are conditions 1 to 5 and 8, with 8 as first proposed:

| Cuts | Result |
|---|---|
| 1.2.0 and 1.3.0 on Sonnet 5.5 | Fail |
| 1.2.0 and 1.4.0 on Sonnet 5.6 | Fail 2, 4 and 8 |
| `v1-e09-t46`'s three second looks, by their report | Fail 2 and 4 |
| Today's cuts moved by up to 10 paragraphs at each end, 441 ways | None pass |
| Today's cuts held to a word limit, 238 ways | None pass |
| Today's four saved samples redrawn at random, 5,000 times | None pass |
| Only the shorter cards fixed, perfectly | Fails 1, 3 and 5 |
| Cuts that follow the coach's answers | Pass |

#### Where the `ld-016` label understates a right cut

The coach ruled on 2026-12-26 that this card ends at about 808 words. **1.4.0 already cuts exactly that, in all three samples.**

| `ld-016` cut | Inside | F1 | By the coach's ruling |
|---|---|---|---|
| 808 words, scored on the committed label | 0.632 | 0.837 | Right, so 1.000 and 1.000 |
| 1,096 words, scored on the committed label | 1.000 | 1.000 | Too long |

* **It hides 0.037 of inside and 0.016 of F1** on the longer cards' averages. The baseline would read 0.672 and 0.656.
* **It would reward a wrong cut.** An arm that ran on to 1,096 words would gain those points. That is why it is scored both ways.
* **It already matters.** On the committed label 1.3.0 meets condition 1, and on the ruled end it just misses it.

The label itself does not change here.

### How much a dev pass proves

**Enough to use held-out once, and no more.**

* **The last dev pass did not carry over.** 1.4.0 gained 0.117 of selection F1 on dev (0.044 to 0.199). On held-out it lost 0.029 (-0.217 to +0.107).
* **Six wordings have been written from these 20 cards' results:** `card.select` 1.1.0 to 1.4.0, and `card.extend` 1.0.0 and 1.1.0. `v1-e09-t56` has written two more.
* **The examples are fitted to them too.** The articles are invented, but they answer faults seen on `policy-003`, `pf-027` and `ld-016`.
* **Luck is not the worry.** None of 5,000 redraws of today's own cuts passes. The worry is a prompt that has learned these 20 cards.
* **Held-out is weak too.** It is ten cards, already used in 21 committed recordings. It can catch a large loss but can't confirm a small gain.

**So I recommend one more check before dev moves.** The coach reads about ten new real articles, each cut by 1.4.0 and by the winner, without being told which is which. No wording has been fitted to those. They should not be the ten the coach has already read, because these examples were written from what went wrong there. It costs about $0.50.

### Cost and caps

**Three examples add up to 1,500 input tokens, or $0.003 a card.** The proposal said 900 and $0.002. The replaced examples are longer, and I now use the token rate measured on the 20 dev prompts. A dev selection costs $0.022 today.

The guard admits a call only if what is spent, plus that call's worst case, fits the cap. The worst case is 16,384 output tokens plus the call's size. I priced every dev call again with the guard's own code and the final words:

| Step | Worst case, longest article: call, repair | One sample needs | Cap a sample | Samples | Caps | Expected |
|---|---|---|---|---|---|---|
| Dev cuts, two arms | $0.261, $0.299 (`pf-022`) | $1.55 | $1.60 | 6 | $9.60 | $3.00 |
| 1.6.0 on `pf-027` | $0.218, $0.251 | $0.28 | $0.35 | 3 | $1.05 | $0.10 |
| Dev markup, one arm, on 2.2.0 | Up to $0.20 | $2.08 | $2.50 | 3 | $7.50 | $1.80 to $2.40 |
| Held-out cuts | $0.475, $0.503 | $1.25 | $1.40 | 3 | $4.20 | $1.30 |
| Held-out markup, on 2.2.0 | Up to $0.20 | $1.11 | $1.50 | 3 | $4.50 | $0.90 to $1.20 |
| **In all** | | | | | **$26.85** | **$7 to $8** |

* **"One sample needs"** assumes every answer is repaired and is twice the usual length. If every answer ran to the limit, a dev sample would need $7.45, so a cap could still stop a run. Its answers are saved, and it comes back to the PM.
* **The held-out figures use file sizes only,** which came out above the guard's own count on all 20 dev cards. The two markup rows are for 2.2.0 on Sonnet 5.6: every answer repaired and as long as the longest of 60 dev answers (3,519 tokens). Their caps leave about 20% and 35% more, because an arm's cuts may be longer.
* **The guard does not count the prompt's own wording,** so the examples don't change its worst case.

**When it can run:** December is open, by the PM's ruling. Each command raises the daily limit to $30 and the month's to $120 for itself only, and no config changes. Dev had recorded $77.70 when I proposed this, so the first step's caps would bring it to at most $88.35, before anything `v1-e09-t56` spends. **The first step cost $2.97,** so the later steps' $16.20 in caps lapses.

**The $400 a month.** Model spending is limited to $100 a month in each environment, $200 in all, and these recordings come out of dev's share. I can't see the rest of the project's bill, so the operator should confirm it is under $200.

### Sonnet 4.6 and `v1-e09-t56`

**Prod's selection would need its own version and its own recording.** Nothing here can be pinned there.

| What differs on Sonnet 4.6 with 1.1.x | What the examples would need |
|---|---|
| No card type is sent | One fixed set: the two shared examples and the impact one, so a long card is shown too |
| No thinking step | An answer that labels the article's parts before giving the two paragraph numbers, as `v1-e09-t56`'s prompts do |
| 1.1.0 allows several passages, and says a card is "most often two to five paragraphs" | 1.1.1's one-passage rule, and that length line taken out |
| Another baseline: dev F1 0.538 | Its own pass rule, then the gate: held-out F1 of 0.668 |
| Dearer input | About $0.003 a card |

**How examples fit with `v1-e09-t56`'s two steps:**

| | On prod | On dev |
|---|---|---|
| The trim | **Examples would replace it.** It is asked only when 1.1.0 names several passages, and it is tied to 1.1.0 | It never runs: a typed cut is always one passage |
| The second look | **They would replace it, or it is recorded again.** It starts from 1.1.0's saved cuts, and examples change every cut | It has already failed three times after 1.4.0 |

* **Let `v1-e09-t56` go first on prod.** It starts from cuts that already pass the gate. Examples there would change all 30 cards and start again.
* **If it fails, a version for Sonnet 4.6 is the next thing to try,** with this task's dev result to judge it by.
* **The examples could also go inside its two prompts.** That is a new wording of each, so not now.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `few-shot-examples-for-select-and-markup` | Done | Its tests pass, and the arms are recorded and read. Neither passes |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, the coach's reading and the PM's ruling before anything is built | PASS | The coach read the words and the PM ruled on 2026-12-26. The PM approved the changed answers sentence the same day |
| ac2: the example store and its choice, by tests failing first, then the arms recorded and read once | PASS | Tests failed first ([below](#tests-seen-failing)). Both arms are recorded, read once against `bf96ca0`'s rule, and [compared in `docs/data`](../data/card-span-worked-examples.md). Neither passes, and dev does not move |
| ac3: the uniqueness paragraph with the coach's rule, approved in words, its cards reported apart | PASS | The words are approved and locked. `pf-027` is [reported apart](#the-result) |
| ac4 (new in the spec on dev): the answers rule in both arms, its cards apart, `ld-016` at its ruled end, and a loss over 0.20 in one sample refused | PASS | Tests failed first, and the answers cards are [reported apart](#the-result) |
| Node: `uv run pytest packages/debate_core/tests -k example` | PASS | 296 passed, 2 expected failures that were there before |

### Tests seen failing

| First | Result |
|---|---|
| The example tests against drafts that still held 1.4.0's text | 24 of 35 failed, each at its assertion. The other 11 check that something has not changed, or are controls |
| The rule's tests against a rule whose conditions all hold and whose checks refuse nothing | 34 of 42 failed |
| 1.8.0 with no type, and for kritik, against 1.4.0 | 2 failed until it was fixed |
| 15 breaks planted one at a time: 5 in how the rule reads reports, 2 in how `ld-016` ends, 4 in the measuring code, 4 in the prompt | All 15 caught |

**Rehearsed on the 20 real dev cards,** with stand-ins for the model and the network blocked:

| Stand-in | What the rule said |
|---|---|
| Today's cuts | Every figure is today's. Fails 1, 3, 4 and 5 |
| The coach's cuts, with `ld-016` at paragraph 16 | Passes everything read from cuts, and names 1.7.0 to be marked up |

**Other checks**

| Check | Result |
|---|---|
| Affected tests, once: `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 7,542 passed, 1 failed, in 264 s; slow tests 1 passed. The failure was mine: my baseline cuts reports were in the folder whose reports must replay as recorded. I moved them, and that file and my own now pass (408 tests). I did not run the whole set again. After the lock I ran the prompt, model and card-evaluation tests: 760 in the last run, all passing |
| `ruff check`, `ruff format --check`, `lint-imports` | Clean, again after the sync |
| `lock_prompts.py --check`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py` | OK |
| Affected tests again, after the sync: the same command | 7,647 passed, 2 expected failures, in 278 s; slow tests 1 passed |
| `pyright` after the sync | The one changed file it covers is clean. A whole run was stopped at 115 s while the tests were running, so CI runs it. The last whole run, before the lock, had no errors |
| `tests/smoke` and the CLI's `bucket_mode` tests | Left to CI |

**No card text in what this branch adds.** Before closing, a program compared every added line and every commit message with all 31 golden articles, needs and labels, and printed counts only:

| Shared runs | Held-out | Dev |
|---|---|---|
| Six words or more | 0 | 0 |
| Five words | 0 | 2, already in the 1.4.0 prompt |
| Four words, not in the repository before | 1, a line of code in the rule file | 1, a common phrase in this report |

* **One line was taken out of this report.** It quoted the impact example's old wording, which held the run the PM had reworded.
* **That old wording is still in this branch's earlier commits,** from `b48bbbd` on. The words were invented for the example, not copied. A squash merge leaves them off dev, but the pushed branch would show them.

**How the figures were checked**

| Check | Result |
|---|---|
| The 60 replayed baseline cuts against `v1-e09-t46`'s averages | All five equal: 0.635, 0.944, 0.640, 0.782, 0.773 |
| Shared runs of four words, the final words against all 20 dev cards | 0 |
| Model calls, network | None. Sockets were blocked in the replays |

## Files changed

* **Prompts, released and locked:** `prompts/card/select@1.6.0.md`, `select@1.7.0.md` and `select@1.8.0.md`, with their entries in `prompts/prompts.lock.json`.
* **The rule:** `tests/evals/card_spans/worked_examples_rule.py` (new).
* **The measuring:** `tests/evals/card_spans/select_cuts.py` (new), and `scripts/run_card_span_eval.py`: `--cuts-only` now works without a second look, `--only-card` cuts one card, and a draft `card.select` is refused.
* **The baseline's cuts:** three reports in `tests/evals/baselines/card_cuts` (new folder), replayed from saved answers.
* **The result:** nine cuts reports in the same folder, and `docs/data/card-span-worked-examples.md` (new).
* **Tests:** three new files, and one case taken out of `test_second_look_recording.py`.

Nothing in `card_selection.py` changed: it already sends the type.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 86 (35 for the examples, 42 for the rule, 9 for the measuring) | 1 | About 5 |

More than 25, mostly the edges of a rule that can't be corrected after a recording, one test for each edge. The one removed said `--cuts-only` needs a second look, which it no longer does.

## Deviations from the spec

1. **"Similarity to the need" is read as the card type,** as the PM ruled. The spec on dev now says so.
1. **The sync renamed this branch's commits.** The rule was `2b3b1cc` when the PM ruled and the operator recorded, and is `bf96ca0` now, with the same changes. The cuts reports name the commit they were made on: `9673d11` is now `f8887dc`, and `077b3dd` is now `5788c1c`.
2. **The second arm changes a line on length,** which the spec does not mention. The PM ruled yes.

## Decisions and assumptions

* **Held-out cards:** I opened no text and no answer. A program read them for the count and printed numbers. A CI test reads their needs, tags and cites, and names a card and never its words.
* **Condition 8 measures a loss from the card's average today,** in one sample as on average.
* **The arm to mark up is chosen on the committed labels.** An arm that runs `ld-016` past paragraph 16 fails condition 8 before that matters.
* **A cut refused after its repair scores 0 and counts as refused,** not as a broken passage.
* **`v1-e09-t56`'s report was read, at `cb93edd`, and nothing of it was changed.** Its addendum was still waiting for a ruling.
* **Longer and shorter cards** are `v1-e09-t46`'s two groups of ten.
* **The analysis scripts are not committed.** The pass rule is.

## Operator follow-ups

**Nothing to run.** The first step is done, and the later ones are closed with the task.

## Follow-up work

**First idea to test, after `v1-e09-t39` changes the labels: 1.8.0's length line without the examples.**

* **It was never tested alone.** 1.8.0 has the examples too, so its gain can't be credited to the line.
* **Most of that gain is two cards,** `ld-017` (+0.712 of F1) and `pf-024` (+0.356), both long impact cards. The other eight longer cards gain 0.002 on average.
* **No more wording is fitted to these 20 cards** before then.

**For any later test of where a card starts and stops:**

* **Judge longer and shorter cards apart, as this one did.** Shorter cards lost on both arms (F1 -0.079 and -0.063). Over all 20 cards, 1.8.0 looks like a small gain (+0.023) and hides that.
* **The coach's rule for answers cards still holds:** the card stops once the claim is proved. This wording didn't achieve it. [`policy-003` and `pf-026`](#the-pms-second-ruling-of-2026-12-26) ran past the proof on both arms. Whether the general rule, "run through each reason", causes it is untested.

**The uniqueness paragraph stays unused until there are more uniqueness cards,** which is for `v1-e09-t39`. It made `pf-027` worse on its own, but one dev card can't settle the coach's rule either way. The PM has told the coach.

**When this and `v1-e09-t56` have both merged,** `ld-016`'s ruled end is written twice, here and in its `second_look.py`. `v1-e09-t39` removes both when it changes the label.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:**

It holds as a recorded miss. Dev stays on `card.select` 1.4.0 for typed cards, and nothing was marked up or recorded on held-out.

* **The figures follow.** The committed rule, run again on the nine committed cuts reports, prints every table row in `docs/data/card-span-worked-examples.md`. The F1 averages, the two-card and one-card remarks and the $2.97 were also worked out apart from it. The three baseline reports hold the same cuts as `v1-e09-t45`'s. The replay from the saved answers was not repeated here: those answers are on the operator's Mac.
* **The rule did not change.** `bf96ca0` has the same changes as `2b3b1cc`, committed 01:03, before the recording. After it only the folder of the three baseline reports changed.
* **Nothing runs 1.6.0, 1.7.0 or 1.8.0.** No profile, promotion manifest, default or routing file names them. The prompt registry's lookup falls back to the newest released version when none is given, so it would now give 1.8.0, but every `card.select` call gives an exact version.
* **No card text was found.** The examples are invented, the reports hold counts and case ids only, and no name, address or account id was added.
* **The impact example's old wording stays in the earlier commits.** This repository merges with merge commits, so those commits do reach `dev`: the report's line about a squash merge does not apply. That is accepted. The words are invented, the shared run is four words, and joining the commits would lose the proof that the rule came first.
* **Tests:** merged with today's `dev`, 4,843 related tests pass. The pull request's CI must be green before the merge: it runs `tests/smoke`, the `bucket_mode` tests and the whole type check.
* **The next sync renames the commits again,** so the hashes in this report and review are the names before it.
