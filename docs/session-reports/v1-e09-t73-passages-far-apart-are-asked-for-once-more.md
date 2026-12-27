# Session report: v1-e09-t73-passages-far-apart-are-asked-for-once-more

| | |
|---|---|
| Task | `v1-e09-t73-passages-far-apart-are-asked-for-once-more` — When the chosen passages lie far apart, card.select is asked once more for one passage |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t73-passages-far-apart-are-asked-for-once-more.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t73-passages-far-apart-are-asked-for-once-more.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t73-passages-far-apart-are-asked-for-once-more` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling. Nothing is built <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is a proposal. No code, prompt file or model call was made.** The PM's ten questions, each with a recommendation, are
[in one table](#questions-for-the-pm).

* **Ask the question, at 5,000 characters between two neighbouring passages.** On dev that asks about one card of 27, `pf-033`,
  and no LD card. At 3,000 it would ask about five, and three of those are long because the coach's cards are long.
* **It cannot fix `pf-027`,** and neither can the trim. Prod's cut of that card now holds none of the coach's card.
* **The golden set can show no harm, and a gain on one card.** The coach's own long cuts have to show the rest.
* **For cuts with no type on dev, measure a newer card.select first.** 1.4.0 has never been recorded without a type.
* **On the web, the budget guard would refuse the question for the very longest cards,** the known one among them. Point 9 has a way
  round that.

## The proposal

Counts come from saved dev answers, read offline. No held-out answer or text was opened. "Prod" means card.select 1.1.0 on
Sonnet 4.6, golden set version 3, 27 dev cards (10 LD), three samples. "F1" is selection F1.

### 1. How far is far

**Recommendation: more than 5,000 characters between two neighbouring passages.** Measure the largest single gap, not the sum of
the gaps that `cut` warns on.

| Largest single gap over | Prod: cards asked about, the same in all three samples | LD | 1.2.0 on dev's route: cards asked about | LD |
|---|---|---|---|---|
| 3,000 | 5 of 27: `ld-017`, `ld-021`, `pf-024`, `pf-027`, `pf-033` | 2 | `pf-024`, in 3 of 5 recordings | 0 |
| **5,000** | **1 of 27: `pf-033`** | **0** | none | 0 |
| 8,000 | 1 of 27: `pf-033` | 0 | none | 0 |

1.2.0's answers are 5 recordings of 20 dev cards on version 1 of the golden set, on Sonnet 5.5 at effort high. None are saved on version 3.

The five cards in prod, sample 1. The last column is what Sonnet 4.6 chose when 1.1.1 told it that a card is one passage. Those
answers were scored on version 2, so they are a guide and not a comparison.

| Card | Largest gap | Sum of gaps | Words, ours / coach's | F1 today | One passage, by 1.1.1 |
|---|---|---|---|---|---|
| `ld-017` | 3,407 | 9,532 | 2,441 / 2,437 | 0.999 | 0.192 |
| `ld-021` | 3,359 | 3,359 | 822 / 1,053 | 0.883 | not in version 2 |
| `pf-024` | 4,179 | 5,195 | 1,015 / 1,215 | 0.908 | 0.424 |
| `pf-027` | 3,802 | 5,019 | 1,403 / 141 | 0.000 | 0.000 |
| `pf-033` | 15,211 | 15,211 | 2,969 / 351 | 0.218 | 0.758 |

* **At 3,000 the step would probably do more harm than good.** `ld-017`, `ld-021` and `pf-024` are right today, and asking could only make them shorter.
* **The sum cannot tell a right card from a wrong one.** `ld-017` sums to 9,532, and one of the coach's bad cards to 8,679.
* **5,000 sits above every right card's largest gap** (4,179 in prod, 4,356 on 1.2.0). It should catch the coach's five long
  cuts, but the spec gives only sums for them. If one named four or more passages, no single gap need pass 5,000.
* **v1-e09-t63's candidate** (1.4.0 with a type): none of its 81 dev answers names several passages, so none would be asked about.
  v1-e09-t78's candidate needs the same count once it is named.

### 2. The words of the question

**Recommendation: a new prompt, `card.select_again` 1.0.0, that does not name the first passages.** It sends the first request
again unchanged, then this note:

> A previous answer to this request named passages that lie far apart in the source. A card is one unbroken run of the source, so
> that card would also hold everything between them. Answer the request again with exactly one passage: the one run of whole
> paragraphs that best supports the research need, with the reasons and the context the instructions ask for. When the source makes
> the argument in two places far apart, choose the place that makes the need's claim most directly and fully, and leave the other
> out. When the argument truly runs on through the text between them, name that whole run as the one passage.

Naming the passages would invite the model to return one of them as it stands, and they are often fragments. On `ld-017`, `ld-021`
and `pf-024`, the best single passage scores 0.35 or less. card.mark_again also leaves the first answer out.

The step goes in the shared selector, after the first accepted answer and before the passages are joined. The cut is still marked
up once. A first answer marked `tangential` is not asked about, because v1-e09-t70 already makes no card of it.

### 3. When the second answer is better

The second answer replaces the first, tag included, only when all five hold:

1. The answer passes the checks every card.select answer passes, after at most one repair.
2. It names exactly one passage.
3. That passage shares at least one paragraph with a passage the first answer named.
4. It does not hold the whole of a gap that caused the question.
5. Its `need_alignment` is no lower than the first answer's.

**In every other case the first cut is kept byte for byte, with its warning.** That covers a refused answer, no money, no time and a
provider error. No rule reads a length.

Rule 3 is there because, when the two answers point to different places, code cannot say which is right. **The rule cannot tell the
right half from the wrong half.** The one-passage answers in point 1's table for `ld-017` and `pf-024` would pass rules 2 to 4, so
the distance is what protects those cards.

### 4. The question or the trim

**Recommendation: record the question, and leave card.trim 1.0.0 off and unrecorded.**

| | The question | The trim |
|---|---|---|
| Prod's dev cards it acts on | 1 of 27 | 13 or 14 of 27, right ones included |
| Can keep the wrong half | yes | yes, by cutting from the front |
| Sees | the whole article | the cut only |
| Its committed pass rule | point 6 | written for version 2: 8 joined cards, and an old `pf-027` |
| If money or time runs out | first cut kept | **the cut is lost today,** because the code catches only a refused answer |

**What differs from 1.1.1:** that version told the model "one passage" on every card, and it shortened right ones. Here only far-apart
answers are asked about, and the first cut stands unless the rule holds. **What does not differ:** the same model still chooses
between the halves, and it can choose wrongly again.

**`pf-027` is out of reach for both.** Since v1-e09-t62, prod keeps the model's first answer for it, paragraphs 16 to 28, and the
coach's 141 words lie outside them. The trim cannot add text, and rule 3 refuses an answer from elsewhere.

### 5. What the golden set can show

* **It can show no harm:** 26 of 27 dev cards must come out identical.
* **It can show one gain:** on `pf-033`. If F1 there reaches 0.76 to 0.85, dev's mean rises by about 0.02.
* **It cannot show how often the second answer is the right half.** One card is not a rate.

Two things would show more:

* **The coach's five long cuts,** kept outside the repository. The coach reads the first and second cut of each without being told
  which is which. The report gives counts only.
* **The other four cards over 3,000,** asked for information and not marked up. They show what a lower distance would cost.

### 6. The pass rule for dev

Three samples, each against prod's saved sample of the same number. **All must hold, or it is a miss and nothing is turned on.**

| Condition | Limit |
|---|---|
| Cards asked about | `pf-033` and no other |
| The other 26 cards | cut and underlining identical to the saved sample |
| Every cut | one unbroken run of whole paragraphs, no unsupported text, none refused |
| `pf-033`, second answer kept | in at least 2 of 3 samples |
| `pf-033`, F1 | mean at least 0.50, and no sample below its first cut |
| `pf-033`, the coach's underlined words inside the cut | at least 0.80 in each sample where the second is kept |
| All 27 cards, mean F1 | not below 0.657 |
| All 27 cards, mean underline recall | at most 0.005 below 0.519 |
| **LD, 10 cards** | **F1 and underline recall equal to the saved sample's exactly.** An LD card asked about is a miss |
| The coach's reading of the five | second better on at least 3, worse on at most 1 |

LD's figures to match, samples 1 to 3: F1 0.791, 0.791 and 0.797; underline recall 0.541, 0.557 and 0.529. **LD can show only that
nothing changed.**

Known when this was written: today's 0.218 on `pf-033`, the 0.758 that 1.1.1 reached, and 0.847 for the first of its two passages
alone. The limit of 0.50 is over twice today's figure and below both of the others.

### 7. The recordings

The operator runs each one, on the PM's go. Every first answer and every unchanged card's underlining is reused from
`~/.debate-intelligence/t39-golden-3/prod-state/sample-{1,2,3}/cassettes`.

| Recording | New calls | Expected cost | Cap |
|---|---|---|---|
| Dev trial, three samples | 3 questions, up to 3 card.markup, and any repairs | about $0.20 | $1.00 a sample |
| The other four cards, for information | 12 questions, and any repairs | about $0.30 | $0.85 a sample |
| The coach's five cuts, outside the repository | 5 questions, up to 5 card.markup | worked out from the articles' lengths before the command | set then |
| All 40 cards, three samples, prod's route | only held-out cards whose passages lie far apart, and their card.markup | about $0.06 a card asked | $3.00 a sample |

* The caps for the first two are the budget guard's worst case, rounded up. For `pf-033` that is $0.93: question $0.11, its repair
  $0.14, card.markup $0.33, its repair $0.36.
* **How many of the 13 held-out cards would be asked about is not known, because I did not look.** $3.00 covers about three at the worst case.
  A recording that reaches its cap stops and goes on later with `--reuse`.
* The full recording happens only after dev passes, and held-out is opened once. If v1-e09-t68 has pinned card.mark_again by then,
  it is made with that on.

### 8. Prod

**How it is pinned.** `card.select_again: 1.0.0` goes in `config/promoted.yaml`, beside card.select and in the prompts the named report
measures, and comes off `evaluation_only`. The call site gets a constant, `CARD_SELECT_AGAIN_VERSION`, which is `None` until then.
The existing manifest test ties the two.

**How the gate sees it.** The gate already refuses a pinned card prompt that the named report did not record. It would not see a
changed distance or a changed rule, because those are code. So:

* Each report's `run` records whether the step was on, a revision number for the distance and the rule together, and how many cards were
  asked about and kept.
* The revision is held in the code and again in `scripts/compare_evals.py`, and a test ties them, as for the long-explanation rule.
* The gate refuses a named report whose state or revision differs from what the head pins, whatever the diff touches. No label clears it.

**How the cut worker gets it.** Only from the constant. The dev setting `models.card_select_again_version` is refused in prod
and joins the draft prompts the worker refuses. The question and its repair go on card.select's route, as card.mark_again goes on
card.markup's.

**When.** Decide on prod after the dev trial and v1-e09-t78's result. If a typed state like 1.4.0 is promoted, students' cuts
would rarely or never be asked about, and the step would serve only the coach's cuts with no type.

### 9. Money and time in the web worker

**Usual cost:** about $0.02 for a question, and $0.03 for `pf-033`. It is so low because it returns only paragraph numbers and a tag.

**The rule for money.** The question's output is limited to 2,048 tokens. While it is asked, the job sets aside what the first cut still needs:
card.markup, and its repair where the first cut could have afforded one. If the question does not fit beside that, it is not asked.
**So the job never passes $0.75, and the question never costs the student the first card.**

The first card.select call, plus the question's ceiling, plus what is set aside:

| Article / card, characters | As the guard counts today | With the question's input counted from the first call |
|---|---|---|
| 7,000 / 3,000, a usual article | $0.43 | $0.41 |
| 21,400 / 18,000, `pf-033` | $0.57 to $0.60 | $0.51 |
| 40,000 / 40,000 | **$0.76, not asked** | $0.66 |
| 65,000 / 61,000 | **$0.97, not asked** | **$0.81, not asked** |
| 75,000 / 72,000, about 11,900 words | **$0.91, not asked** | $0.72 |

Rows past `pf-033` are estimates from a line fitted to the dev cards. In the last row the first cut could not afford card.markup's
repair anyway, so none is set aside.

* **Today's guard would refuse the question for the longest web cards,** from about 38,000 characters when the card is most of the article. They keep
  their warning. The dev site's card of about 11,900 words is one of them.
* **The way round it:** the guard counts one token for every byte, about four times too many. The question resends a request whose real token
  count came back with the first answer, so its input can be counted from that. Raising the $0.75 instead would set aside
  most of a student's $1.50 day for each cut.

**Time.** The question is not started after minute 8 and is cut off at minute 10. That leaves four minutes for card.markup and its
repair, which take about 7 and 5 seconds at the median. A question cut off keeps the first cut, but its cost is unknown, so the job
counts as its full $0.75.

### 10. Cuts with no type, on dev

**Recommendation: yes, a newer card.select instead of the question, once it is measured.** The choice today is 1.4.0 with no type, which
tells the model one passage for every card.

* **For it:** with a type, 1.4.0 named one passage in all 81 dev answers. On the 17 cards whose need is the same in both sets, its F1 was 0.68 to 0.75,
  and 1.2.0's was 0.55 to 0.63. The two were scored on different versions of the golden set.
* **Against it:** 1.2.0 cut `pf-024` at 0.91 or more in 3 of 5 recordings (0.42 and 0.60 in the others). 1.4.0 gives 0.60 to 0.66. `ld-017` is no reason either way, since both cut it to
  218 words.
* **Not known:** how 1.4.0 does with no type. No such answer is saved.

**To measure it:** 27 dev cards in three samples with `--no-card-types`, cuts only, about $2.00 to $2.50. 1.2.0's saved cuts are
scored again on version 3's labels for the cards whose need did not change, at no cost. If v1-e09-t61 finds a better version first,
measure that one instead. This belongs in a task of its own, because it changes a dev setting and needs none of this step's code.

If the question is built, it works on 1.2.0 with no extra code. So dev's untyped cuts are covered until the move.

## Questions for the PM

| | Question | Recommendation |
|---|---|---|
| 1 | What distance, and measured how? | More than 5,000 characters, in the largest single gap |
| 2 | Are the note's words right, with the first passages not named? | Yes, as in point 2 |
| 3 | Are the five rules for a better answer right? | Yes. Rule 3 gives up on cards like `pf-027`, where the first answer is in the wrong place |
| 4 | Record the question, the trim, or neither? | The question. Leave the trim off |
| 5 | Will the coach read five pairs of their own long cuts? | Yes. Without that, the case rests on one golden card |
| 6 | Is the dev pass rule right, the coach's reading included? | Yes, committed as code before anything is recorded |
| 7 | Are the recordings and caps right? | Yes: dev trial $1.00 a sample, the other four cards $0.85 a sample. Caps for the coach's five and for held-out are confirmed before each command |
| 8 | Is prod decided now? | No. After the dev trial and v1-e09-t78's result. The gate work is built only then |
| 9 | May the guard count this one question's input from the first call's real token count? | Yes, with the prod part and its own tests. Without it the longest web cards are never asked about. The $0.75 stays |
| 10 | Do dev's untyped cuts move to a newer version? | Yes, in a task of its own, after about $2.00 to $2.50 of recording |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `passages-far-apart-are-asked-for-once-m` | Not started | Waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | NOT RUN | The proposal is above, with its counts. It is not ruled on yet |
| ac2 | NOT RUN | Nothing is built before the ruling |
| ac3 | NOT RUN | Nothing is built before the ruling |
| ac4 | NOT RUN | Nothing is recorded before the ruling |
| ac5 | NOT RUN | Only if the step is ruled in for prod |
| Node: far apart passages checks pass | NOT RUN | No test was written or changed |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

No test was run, because no code changed.

## Deviations from the spec

None in the work. Two facts in the spec need care:

* **LD.** The spec says no LD card carries over 3,000 characters more than the coach's. That is right, but `ld-017` and `ld-021` do have
  gaps over 3,000, so a distance of 3,000 would ask about both.
* **`pf-027`.** The spec counts it as a card the step might help. Prod's cut of it now holds none of the coach's card, so it cannot.

## Decisions and assumptions

* The saved answers were replayed through today's selector on this branch, and gaps were measured between the passages as the model named them.
* v1-e09-t70 reached dev while this was being written. It does not change the counts: the five first answers all say `direct`.

## Operator follow-ups

None until the ruling. No recording command is given here on purpose.

## Follow-up work

* **card.trim loses the cut when money or time runs out,** because its code catches only a refused answer. It is off everywhere, so nothing is
  affected today. It must be fixed before anyone turns it on.
* **card.trim's committed pass rule is out of date.** It names version 2's joined cards and figures.
* **v1-e09-t78's candidate** needs the count in point 1 when it is named.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
