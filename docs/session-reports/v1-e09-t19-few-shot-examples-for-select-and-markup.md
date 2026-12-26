# Session report: v1-e09-t19-few-shot-examples-for-select-and-markup

| | |
|---|---|
| Task | `v1-e09-t19-few-shot-examples-for-select-and-markup` — Card prompts carry a few worked examples, chosen by similarity to the need |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t19-few-shot-examples-for-select-and-markup.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t19-few-shot-examples-for-select-and-markup.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t19-few-shot-examples-for-select-and-markup` |
| Session status | IN PROGRESS: stopped at the proposal, waiting for the PM's ruling and the coach's reading <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Nothing is built, recorded or pinned.** This report holds a proposal. Its figures come from saved dev answers and committed scores, with no model call.

* **I recommend three worked examples in every typed `card.select` prompt:** one for the card's type, and two that every card gets, both about where a card stops.
* **All seven examples are invented articles.** None comes from a dev card, so no card can be shown its own answer.
* **I recommend two arms on Sonnet 5.5.** The second also takes out the prompt's line that a card "usually runs to 250 to 750 words". Half of the coach's 20 dev cards fall outside that range.
* **The pass rule now asks for a gain at both ends:** longer cards must hold more, and shorter cards must run on less.
* **A dev pass would prove little by itself.** `card.select` 1.4.0 gained 0.117 of selection F1 on dev and lost 0.029 on held-out.
* **It costs about $0.002 more a card.** The recordings should cost $7 to $8, under caps of $26.85. They can't start before January, because dev's December allowance is used up.

Go to: [the examples](#the-examples), [how they are chosen](#how-the-examples-are-chosen), [the uniqueness paragraph](#the-uniqueness-paragraph), [the arms](#the-arms), [the pass rule](#the-pass-rule), [what a dev pass proves](#how-much-a-dev-pass-proves), [cost](#cost-and-caps), [Sonnet 4.6 and `v1-e09-t56`](#sonnet-46-and-v1-e09-t56), [questions](#questions-for-the-pm).

## The proposal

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
| [One claim of two](#one-claim-of-two) | Every typed card | Take only the claim the need asks for, not the whole article | 4 of 12 paragraphs |
| [Short and whole](#short-and-whole) | Every typed card | A card can be rightly short, and never crosses a long stretch to later support (`pf-027`'s fault under the second look) | 2 of 23 |
| [Link](#link) | Link | Start where the action is introduced, cross a short aside, stop before examples the tag does not mention | 7 of 13 |
| [Internal link](#internal-link) | Internal link | Hold both ends of the step, and leave out an opening on the same subject | 5 of 14 |
| [Impact](#impact) | Impact | Hold every consequence in a run, however long, and stop at what should be done | 13 of 20 |
| [Answers](#answers) | Answers | Don't reach back or run on for more support once the claim is proved (`policy-003`'s fault) | 4 of 20 |
| [Uniqueness](#uniqueness) | Uniqueness | The coach's rule: start at the first claim the card uses | 4 of 15 |

**No run of four words in them is in a dev card's article, need, tag or cite.** The same count against the held-out cards is not run, because it means a program reading their text ([question 8](#questions-for-the-pm)).

These words come first:

```text
Three worked examples follow. Their articles are invented. Each line says what one or more paragraphs do, not what they say. The examples show where a card starts, where it stops and why. Take nothing else from them: not a claim, not a paragraph number and not a length. The length of your card comes from your own source.
```

#### One claim of two

```text
Example: the article proves two claims, and the need asks for one
Research need: Night buses help shift workers keep their jobs
The article:
1: a headline
2: setup: the city began running buses all night last spring
3: setup: who rides them, such as cleaners, bakers and porters
4: argument: a survey of riders who used to lose shifts because they had no way home
5: argument: an employer whose night staff now stay longer
6 to 9: a second claim, that the same buses make the streets safer, with figures of its own
10 to 12: what the buses cost and how the city will pay
The card: paragraphs 2 to 5.
Why: The need asks only about jobs, and 5 finishes proving that claim. Paragraphs 6 to 9 praise the same buses, but they prove something else, so they belong in another card. The card does not take the whole article because the whole article is about buses.
```

#### Short and whole

```text
Example: the card is short, and more support comes much later
Research need: Street trees cool the homes beside them
The article:
1 to 6: a morning with the gardener who waters the trees
7: argument: homes on streets with trees stay cooler in summer, and by how much
8: argument: the reason, which is shade on the walls and water from the leaves
9 to 21: something else: birds, house prices and a quarrel over fallen leaves
22: a second study that also finds cooler bedrooms
23: a call to plant more trees
The card: paragraphs 7 to 8.
Why: Two paragraphs make the claim, measure it and give the reason. That is under a hundred words, and it is a whole card. A listener needs nothing from 1 to 6 to follow it. Paragraph 22 supports the claim too, but a long stretch about other things stands in the way, and a card never runs through one to reach more support.
```

#### Link

```text
Example: a link card starts where the action is introduced
Research need: Taxing empty shops brings small traders back to the high street
The article:
1: a headline and the writer's name
2: setup: the town now taxes any shop left empty for a year
3: setup: who pays the tax, and how much
4: argument: why owners used to keep shops empty, which was to wait for a higher rent
5: argument: the tax makes waiting dearer than letting the shop cheaply
6: a short aside about the mayor's first job
7: argument: rents fell within a year
8: argument: the small traders who then moved in
9 to 12: something else: taxes on second homes, parking spaces and unused land
13: a closing line that calls the shop tax a success
The card: paragraphs 2 to 8.
Why: The effect is in 7 and 8, but 2 to 5 are how the tax causes it, so the card starts at 2. It goes on through the aside, because new support follows straight after. It stops at 8. The other taxes are examples the need does not mention, and the closing line only says the claim again.
```

#### Internal link

```text
Example: an internal-link card holds both ends of its step
Research need: Fewer bees mean dearer fruit
The article:
1 to 3: a beekeeper's working day
4: something else: where the shops' honey comes from
5: argument: half the valley's hives have been lost
6: argument: blossom that no bee visits sets no fruit
7: argument: growers now hire hives or pollinate by hand, and pay for it
8: argument: the harvest shrinks all the same
9: argument: fruit in the shops costs a third more
10 to 14: the rules on pesticides that the writer wants changed
The card: paragraphs 5 to 9.
Why: The step runs from fewer bees to dearer fruit. It starts at 5, where the cause is introduced, and not at 9, which says the claim most plainly. It does not start at 1: those paragraphs are about bees, but the step does not use them. It stops at 9, where the consequence is reached.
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
20: the history of the harbour
The card: paragraphs 2 to 14.
Why: The author sets out one consequence after another of the same loss, so the card holds all of them, through to the worst. The caption, the heading and the short aside do not end the run. This card is over a thousand words, and that is right for it. It stops at 14, because at 15 the author turns to what should be done.
```

#### Answers

```text
Example: an answers card stops once the other side is answered
Research need: Ending homework does not lower exam marks
The article:
1 to 4: something else: children sleep better without homework
5 to 9: older and smaller studies that lean the same way as the claim
10: setup: the view the author answers, that marks fall when homework ends
11: argument: two hundred schools ended homework and their marks held steady
12: argument: the reason, which is that lessons were used better
13: argument: the same result for the oldest pupils, the critics' strongest case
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

* **Matching the need's words does not work here.** 18 of the 20 dev needs share no content word with any example's need. The other two share one word each ("back" and "small"), both with an example of the wrong type.
* **I would not match by meaning either.** It adds a model call to every cut and would match subjects, and no example shares a subject with a real need.
* **When nothing is similar,** which means no type is given or the type is kritik, no example is shown. The prompt is then word for word what 1.4.0 sends today. No recording here would have measured examples on those cards.
* **The examples live in the prompt file,** so the prompt's lock covers them. No example can change without a new version.

**How tests will show that no card sees itself.** Each is shown failing first:

1. **Every example in a rendered prompt must be listed as invented.** An example with no listing fails, and so does one listed as any golden card, dev or held-out. I would plant one of each.
2. **No example shares a run of four words** with the need, tag or cite of any golden card. This runs in CI. The articles are not in the repository, so the check against them runs on the operator's Mac and prints a count only.
3. **Each type gets its own example and the two shared ones.** No type and kritik get none, and render exactly as 1.4.0.
4. **A cut is one unbroken passage of whole paragraphs, and nothing checks its length.**

The first is stricter than the spec, which only bars a card's own example.

### The uniqueness paragraph

```text
This is a uniqueness card. It proves where things stand and where they are heading without the plan or the other side's action: current facts, a trend that is underway, and what the status quo will bring. Uniqueness often predicts: whether a bill will pass or fail, which party will win an election, whether a trend will continue. A forecast of the status quo's own course belongs in the card as much as a description of the present. Start the card where the source makes the first claim, or gives the first warrant, that the card uses, with enough context before it for the card to read on its own. That place may be the article's opening or far into the article: do not start at the opening only because it is the opening. The card does not need a sentence that argues a claim, so do not skip ahead to a later paragraph only because it states the need's claim more plainly. Prefer the most recent facts and forecasts the source gives, with their dates. Stop where the source turns from the status quo and its course to what a new action would change, or to recommending one. When that part is short, the card is short: do not pad it. In argument_role, answer uniqueness.
```

**Only two sentences change.** They carry the coach's rule on where a uniqueness card starts:

| 1.4.0 | New |
|---|---|
| Start the card at the first coherent part of the article, usually its opening paragraphs: the first stretch of prose that makes sense on its own, not a heading, a caption or a byline. | Start the card where the source makes the first claim, or gives the first warrant, that the card uses, with enough context before it for the card to read on its own. |
| Give the listener enough context to follow what the article is saying, beyond the claims and warrants the card itself relies on. | That place may be the article's opening or far into the article: do not start at the opening only because it is the opening. |

* **It fits `v1-e09-t25`.** The cut still starts at the first word of the paragraph that holds that claim or its context.
* **I left its stopping sentences alone,** so the change is the coach's rule and nothing else. The examples do the teaching about where to stop.

**How its effect is told apart.** Only a uniqueness card is ever sent this paragraph, so on the other 19 dev cards any change comes from the examples. On `pf-027`, the one dev uniqueness card, I would record three steps:

| Step on `pf-027` | Paragraph | Examples | What the change shows |
|---|---|---|---|
| 1.4.0 (saved) | Old | No | |
| 1.6.0 | New | No | The paragraph's effect |
| 1.7.0 | New | Yes | The examples' effect |

**The golden set can't show that this paragraph helps.** `pf-027` already starts in the right place in all three samples, so dev can only show harm. On held-out, the rule was written after `pf-014`, and `ld-019`'s label is a tool's cut of its whole article. Uniqueness cards are reported apart, with that said beside them.

### The arms

| Version | What it adds | Recorded on |
|---|---|---|
| 1.6.0 | 1.4.0 with the new uniqueness paragraph | `pf-027` only |
| **1.7.0, the first arm** | The examples | The 20 dev cards |
| **1.8.0, the second arm** | One line on length replaced | The 20 dev cards |

All use Sonnet 5.5 at effort high, three samples each. They are built from 1.4.0's text, because the PM kept dev on it and not on 1.5.0.

**Why the second arm.** One shared example shows a whole card of under a hundred words, beside a line that says a card "usually runs to 250 to 750 words". `v1-e09-t46` also found that the tool's cut lengths don't follow the coach's (rank correlation 0.01). The line would become:

```text
- A card is as long as the argument it holds. Some are a single paragraph of about sixty words, and some run section after section past a thousand. Do not pad a short argument, and do not stop a long one because it is getting long. Never cut more than the argument, and never stop partway through the warrant.
```

* **It puts no number in code,** and nothing refuses or shortens a card.
* **The risk is over-long cuts.** 1.3.0's stronger wording on length spoiled the shorter cards, and condition 4 is there to catch that.
* **If only one arm is wanted, record 1.7.0.** It tests the examples alone.

### The pass rule

Committed before any recording and never changed after. It starts from `v1-e09-t46`'s rule. **On dev an arm must meet all eight,** on the average of three samples:

| | Condition | Today | Asks | Against `v1-e09-t46` |
|---|---|---|---|---|
| 1 | Longer cards: the coach's underlining inside the cut, up by at least 0.10 | 0.635 | 0.735 or more | Same |
| 2 | Longer cards: precision down by at most 0.05 | 0.944 | 0.894 or more | Same |
| 3 | Longer cards: selection F1 up by at least 0.05 | 0.640 | 0.690 or more | Same |
| 4 | **Shorter cards: precision up by at least 0.08, and F1 not below today's** | 0.782 and 0.773 | 0.862 and 0.773 or more | **Was: may fall by 0.03 and 0.02** |
| 5 | Without the longer card that gains most, condition 1's gain is still at least 0.05 | | | Same |
| 6 | Every cut one unbroken passage of whole paragraphs, no unsupported text, at most 2 of 60 refused | 1 refused | | No longer "holds the first cut": there is none |
| 7 | Underline F1, 20 cards, with `card.markup` 2.0.0, not below today's | 0.489 | 0.489 or more | Same |
| 8 | **The three cards cut right today each lose at most 0.10 of F1:** `ld-013`, `policy-006`, `policy-011` | 1.000, 1.000, 0.995 | | **New:** every cut is made afresh, so a right one can be lost |

**Why condition 4 changes.** Six of the coach's ten real cards ran past the argument, so "no worse" is not enough. Fixing `pf-026` perfectly gives 0.078, the most any one card can, so 0.08 needs more than one card.

* **Both ends must improve.** If only one does, that is not a pass, and the figures come to the PM.
* **`ld-016` is scored both ways.** Conditions 1, 3 and 5 must hold on the committed label, and again with the card ending where the coach ruled.
* **Conditions 1 to 5, 8 and the passage part of 6 are read on the cuts.** Only one arm is then marked up. If both hold, it is the one with the higher F1 over the 20 cards, or 1.7.0 if they are within 0.02.
* **Reported and not judged:** longer and shorter cards apart, uniqueness apart, each type, words outside the coach's card, cut lengths, 95% intervals and cost.

**Held-out, once, for that arm:** three samples, ten cards together, against 1.4.0. Inside and F1 must not fall, precision may fall by at most 0.02 (it was 0.05), and at most 1 of 30 cuts is refused.

**I tried the dev rule on cuts we already have.** These are conditions 1 to 5 and 8:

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

**Three examples add about 900 input tokens, or $0.002 a card.** A dev selection costs $0.022 today. If the examples make cuts longer, marking them up costs up to $0.01 more, by `v1-e09-t46`'s estimate.

The guard admits a call only if what is spent, plus that call's worst case, fits the cap. The worst case is 16,384 output tokens plus the call's size. I priced every dev call with the guard's own code:

| Step | Worst case, longest article: call, repair | One sample needs | Cap a sample | Samples | Caps | Expected |
|---|---|---|---|---|---|---|
| Dev cuts, two arms | $0.261, $0.298 (`pf-022`) | $1.51 | $1.60 | 6 | $9.60 | $2.90 |
| 1.6.0 on `pf-027` | $0.218, $0.256 | $0.29 | $0.35 | 3 | $1.05 | $0.08 |
| Dev markup, one arm | Worked out again from the real cuts | About $2.20 | $2.50 | 3 | $7.50 | $1.80 to $2.40 |
| Held-out cuts | $0.475, $0.503 | $1.25 | $1.40 | 3 | $4.20 | $1.30 |
| Held-out markup | Worked out again from the real cuts | About $1.30 | $1.50 | 3 | $4.50 | $0.90 to $1.20 |
| **In all** | | | | | **$26.85** | **$7 to $8** |

* **"One sample needs"** assumes every answer is repaired and is twice the usual length. If every answer ran to the limit, a dev sample would need $7.41, so a cap could still stop a run. Its answers are saved, and it comes back to the PM.
* **The held-out figures use file sizes only,** which came out above the guard's own count on all 20 dev cards. The two markup rows are scaled from `v1-e09-t55`, with every answer repaired and as long as its longest.
* **The guard does not count the prompt's own wording,** so the examples don't change its worst case.

**When it can run:**

* **Not in December.** Dev has recorded $77.70 of model spend this month. Its allowance to date is $75.48, so the guard refuses calls today, and only $12.30 is left for the month.
* **January's allowance grows by $2.90 a day,** so one arm's $4.80 fits from January 2 if nothing else runs.
* **`v1-e09-t56` draws on the same $90 a month.** Its caps come to about $26. Both tasks together are about $53.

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

## Questions for the PM

1. **Three examples a card, all invented?** I recommend yes.
2. **Chosen by card type, with none shown when the type is missing or is kritik?** I recommend yes. The spec says "by similarity to the need", so it needs a line saying the type is what is compared.
3. **One arm or two?** I recommend both, 1.7.0 and 1.8.0.
4. **1.8.0's line on length, word for word?** I recommend approving it as written.
5. **The pass rule?** I recommend the eight conditions as written, with a gain needed at both ends.
6. **`ld-016` scored both ways, with both having to hold?** I recommend yes.
7. **The coach's blind reading of about ten new articles before dev moves?** I recommend yes, after held-out.
8. **May a program count shared words against the held-out articles, printing a number only?** I recommend yes, before the prompt is locked, as `v1-e09-t46` and `v1-e09-t56` did.
9. **Caps of $26.85, with a separate go for each step, and nothing before January 2?** I recommend yes.
10. **Sonnet 4.6?** I recommend waiting for `v1-e09-t56`'s result.

**The coach reads,** before anything is built: [the opening words and all seven examples](#the-examples), and [the uniqueness paragraph](#the-uniqueness-paragraph).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `few-shot-examples-for-select-and-markup` | Not started | Waits for the PM's ruling and the coach's reading |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, the coach's reading and the PM's ruling before anything is built | NOT RUN | The proposal is above. The coach has not read the examples and the PM has not ruled |
| ac2: the example store and its choice, by tests failing first, then the arms recorded and read once | NOT RUN | Nothing may be built before the ruling |
| ac3: the uniqueness paragraph with the coach's rule, approved in words, its cards reported apart | NOT RUN | The words are [proposed](#the-uniqueness-paragraph) |
| Node: `uv run pytest packages/debate_core/tests -k example` | NOT RUN | No code or test is written |

**How the figures were checked**

| Check | Result |
|---|---|
| The 60 replayed baseline cuts against `v1-e09-t46`'s averages | All five equal: 0.635, 0.944, 0.640, 0.782, 0.773 |
| Shared runs of four words, the drafts against all 20 dev cards | 0. One found in a first draft ("by the end of") was reworded |
| Model calls, network | None. Sockets were blocked in the replays |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

1. **"Similarity to the need" is read as the card type,** for [the reasons above](#how-the-examples-are-chosen). For the PM to rule (question 2).
2. **The second arm changes a line on length,** which the spec does not mention. For the PM to rule (questions 3 and 4).

## Decisions and assumptions

* **Held-out cards:** I opened no text and no answer. I used committed scores and the sizes of the article files.
* **`v1-e09-t56`'s report was read, at `cb93edd`, and nothing of it was changed.** Its addendum was still waiting for a ruling.
* **Longer and shorter cards** are `v1-e09-t46`'s two groups of ten.
* **The analysis scripts are not committed.** The pass rule would be, before any recording.

## Operator follow-ups

None. No recording command is given, because nothing may be recorded before the ruling.

## Follow-up work

* **More uniqueness cards,** for `v1-e09-t39`. One on dev and two on held-out can't show whether the coach's rule helps.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
