# Session report: v1-e09-t56-one-passage-selection-that-passes-on-prods-model

| | |
|---|---|
| Task | `v1-e09-t56-one-passage-selection-that-passes-on-prods-model` — A card is cut as one passage by a selection that passes the gate on prod's model |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t56-one-passage-selection-that-passes-on-prods-model.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t56-one-passage-selection-that-passes-on-prods-model.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t56-one-passage-selection-that-passes-on-prods-model` |
| Session status | COMPLETE: closed as a recorded miss by the PM's ruling of 2026-12-26 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The outcome is a recorded miss: no selection cuts a card as one passage and passes on prod's model.** Nothing is pinned, held-out is unopened, and
[everything built here is off by default](#what-is-off-by-default). On 2026-12-26 the coach chose to let students' web cuts use a newer model outside Amazon once one passes the gate, and `v1-e09-t63` takes the goal over.

**`card.select` 1.4.0 with card types missed its rule on dev.** It was recorded on 2026-12-26,
three samples on prod's own Sonnet 4.6, for $2.32. It improves 6 of the 12 short cuts, but 3 of the 8 joined cuts now land in the wrong part of the article, or are cut far too short, in at least one sample.
[The result](#the-third-arms-result-on-dev) has every figure.

**The second look missed its rule on dev and stops there, by the PM's ruling.** It was recorded on 2026-12-26, three samples on Sonnet 4.6, for
$0.85. It mends `ld-016`, but it makes `pf-011`, which is right today, far too long. [The result](#the-second-looks-result-on-dev) has every figure. All other
figures here come from saved answers and committed scores.

* **The gate fix is done.** A prompt pinned for card selection that no named report measures is now refused. Before, it was listed and passed.
* **Both steps are built and switched off,** with their pass rules committed and their words released, locked and listed as `evaluation_only`:
  the trim, `card.trim` 1.0.0, for cuts that run too long, and the second look, `card.extend` 2.0.0, for cuts that are too short.
  The coach wants both fixed before students cut on the web.
* **The trim is not recorded,** and may miss too. Most of what it can gain is on two cards, and Sonnet 4.6 has chosen the wrong half of one of them both
  times ([the main risk](#the-main-risk)).
* **Every dev score here that includes `ld-016` uses its committed label,** 1,096 words. The coach now ends that card at about 808, so a right cut of it
  scores lower than it should until `v1-e09-t39` changes the label. No score is adjusted.

## The proposal

### What prod's cuts look like on dev

The 20 dev cuts were replayed from `v1-e09-t48`'s and `v1-e09-t49`'s saved answers. Their counts equal the committed reports' on
every card, at both versions. **"Inside"** is the share of the coach's underlining that the cut holds.

| 1.1.0 named | Dev cards | Selection F1 | Precision | Inside | The fault |
|---|---|---|---|---|---|
| Several passages, then joined | 8 | 0.587 | 0.621 | 0.869 | Too long |
| One passage | 12 | 0.506 | 0.808 | 0.482 | Too short |
| All | 20 | 0.538 | 0.733 | 0.637 | |

An older recording of 1.1.0 on the same model gives the same cut on 17 of the 20 cards, so this pattern is not one lucky draw.

### The three ways compared

| | 1. 1.1.1 and the second look | 2. Worked examples | 3. Trim of the joined cuts |
|---|---|---|---|
| Starts from, on dev | F1 0.557, LD 0.615 | No result: `v1-e09-t19` has not started | F1 0.538, LD 0.713 |
| If its step were perfect, on dev | F1 0.823, LD 0.989 | Unknown | F1 0.658, LD 0.728 |
| Held-out F1 before the step (0.668 needed) | 0.600 | Unknown: it changes every cut | 0.688 |
| What held-out needs | A gain of 0.068, about half of the 0.145 a perfect look could add | A pass from a new start | To lose no more than 0.020 |
| Cards it can spoil | All | All | The 12 joined ones |
| Tried before | Missed its rule in three arms, on stronger models | Never | Never |
| Cost of a dev card, underlining included | About $0.066 | $0.004 to $0.015 more than today, `v1-e09-t46`'s guess | About $0.067 |

A dev card costs $0.061 today with `card.markup` 2.0.0. **I recommend the third.** It is the only one that starts from cuts that
already pass the gate, and it leaves 18 of the 30 cards untouched.

Two cheaper ideas are ruled out by scores already known:

* **Joining 1.1.0's one-passage cuts to 1.1.1's** raises dev F1 to 0.602. On held-out it fails: `policy-005` alone would take F1 from 0.688 to about 0.652.
* **A rule in code** that drops the passages after a gap of 5,000 characters would score 0.614 on dev. It shortens cards by a
  limit, which is forbidden.

### What a trim can gain

| Joined card | Words now | After a perfect trim | The coach's card | Inside | F1 now | F1 after |
|---|---|---|---|---|---|---|
| `pf-033` | 2,969 | 351 | 351 | 1.000 | 0.218 | 1.000 |
| `pf-027` | 2,061 | 141 | 141 | 1.000 | 0.123 | 1.000 |
| `pf-026` | 552 | 117 | 117 | 1.000 | 0.366 | 1.000 |
| `ld-017` | 2,441 | 2,024 | 2,024 | 1.000 | 0.904 | 0.999 |
| `pf-008` | 196 | 143 | 763 | 0.391 | 0.300 | 0.316 |
| `pf-024` | 1,015 | 1,015 | 1,215 | 0.651 | 0.908 | 0.908 |
| `ld-006` | 495 | 495 | 622 | 0.909 | 0.885 | 0.885 |
| `ld-009` | 358 | 358 | 358 | 1.000 | 0.995 | 0.995 |

* **The joined cuts already hold 87% of the coach's underlining** and 85% of the coach's text. A trim can only keep that or lose it.
* **`pf-033` and `pf-027` hold 83% of the text outside the coach's cards.** Both cross a long stretch about something else, and the
  coach's card is the part before it.
* **Do not count on `pf-026`.** Every other saved cut I compared, on three models, runs to the same end as prod's.
* **`ld-017` should probably stay whole.** What follows the coach's end is one more consequence, which Charlie says a card should hold.
* **No front trim helps on dev.** A perfect trim takes text off the back of these eight only. The prompt still allows both ends, as ruled.
* **The one-passage cards are left out because they have little to give.** A perfect trim of all 12 adds 0.014 to dev F1.

**What the saved answers say about the odds.** I used each other saved cut as a stand-in trimmer: what it shares with prod's joined cut.

| Stand-in | F1 | LD | Outside text removed | Inside | The rule below |
|---|---|---|---|---|---|
| 1.4.0 on Sonnet 5.5, three samples | 0.574 to 0.586 | 0.676 to 0.713 | 76% to 77% | 0.823 to 0.869 | Two of three meet it |
| 1.2.0 on Sonnet 4.6 | 0.537 | 0.725 | 35% | 0.739 | Not met |
| 1.1.1 on Sonnet 4.6 | 0.486 | 0.594 | 84% | 0.469 | Not met |

Sonnet 4.6's own judgement is the weak point. On `pf-027`, 1.1.1 and 1.2.0 both chose the later half, which holds none of the
coach's card. On `ld-017`, 1.1.1 kept 218 words of 2,024. None of them was asked this question, so only a recording can settle it.

#### The main risk

**The trim's result rests on `pf-033` and `pf-027`.** Trimmed perfectly, they give about 0.083 of the 0.120 of dev F1 a trim can gain.

* **Sonnet 4.6 chose the wrong half of `pf-027` in both of its saved answers.**
* **Choosing it in two of the three samples fails condition 4,** the coach's underlining inside the joined cuts. That average falls from 0.869 to at
  most 0.786, and the rule asks for 0.819. One sample of three leaves 0.827 at best, which passes only if the other seven cards lose almost nothing.
* **The rule does not change for this.** If the trim misses on dev, I stop and report, and write no second wording without a ruling.

### The cards that are cut too short

**A trim leaves them exactly as they are.** `ld-016` would still be 114 words where the coach cut 1,096.

* **13 of the 20 dev cuts miss some of the coach's text,** 10 of them one-passage cuts.
* **7 hold less than half of the coach's underlining:** `ld-003`, `ld-016`, `pf-008`, `pf-010`, `pf-022`, `policy-014`, `policy-015`.
* **On `pf-022` the cut is in the wrong place altogether,** so neither a trim nor a longer cut helps.
* **The coach has read three of the seven on `v1-e09-t55`'s page:** `ld-016` "not at all", because the cut is too short, and `pf-008` and `policy-015` "after light trimming".

**This needs its own answer, in its own task.** The natural one is a second look at the one-passage cuts. A perfect one would take
dev F1 from 0.538 to 0.765, or to 0.885 with a perfect trim, by the committed labels. I would not add it here:

* It missed its rule in three arms on Sonnet 5.5 and 5.6, and has never been tried on Sonnet 4.6.
* It could spoil the held-out cards that are right today. `policy-005` is at 1.000 and can only fall.
* If both went to held-out together and failed, the trim would be lost with it.

**So the coach has one question to answer first.** With the trim alone, students get fewer over-long cards but still some that
are too short. If the coach says that is not good enough, this arm does not unblock `v1-e42-t11` even if it passes.

### How the trim would work

* **Asked only when `card.select` 1.1.0 named several passages.** One more question a card, on prod's route.
* **It sees the need and the joined cut, not the whole article.** It can only shorten, so the rest is no use to it. A 132,519-character
  article then costs no more to trim than a short one.
* **It is not told which passages were named first.** That could lead it to keep one of them, which is how 1.1.1 lost `ld-017`.
* **It answers in numbers and labels, never free text.** It labels the cut's parts, then gives a first and last paragraph. The
  labels let it work through the cut, because prod's route has no thinking step. A written reason would cost repairs: it caused
  three of 1.1.0's four on the dev cards, by quoting the article or running too long.
* **Code keeps the result one unbroken run of whole paragraphs inside the first cut.** A number outside the cut counts as the cut's
  own end. An answer that misses the cut or runs backwards is repaired once, and then the cut stays whole.
* **No length is checked anywhere.**
* **The tag is not rewritten.** `card.select` wrote it for the whole cut. No score reads it, so the coach's page should show it.

### The prompt, `card.trim` 1.0.0

Released and locked with the PM's change of 2026-12-25 to the "elsewhere" line. It read "a stretch about something else", so a card whose need asks
for a solution could have had its own argument labelled "elsewhere".

**None of its runs of four words is in a golden card's article, need, tag or cite, dev or held-out.** The held-out check was a program's count, 0. It
printed no text and no card's name. Six of the prompt's own words, planted as a control, were found.

```text
<!-- system -->
You help high school debaters cut evidence cards. A card is a quotation from a source that proves one claim. It is one unbroken run of whole paragraphs.

A cut has already been made for the claim the research need asks for. It was made by joining separate passages of one article, so it also holds everything that lay between them, and it may run past the argument. You decide where in the cut the argument starts and where it ends. Paragraphs may come off the front and off the back. Nothing may be taken out of the middle, and nothing may be added.

You never write evidence. The quotation is taken from the stored source afterwards, at the paragraphs you name.

The cut is shown one paragraph at a time. Each paragraph starts with its label, such as [P3], then one space, then the paragraph's text.

First read the whole cut and divide it into parts, in order, from its first paragraph to its last. For each part give its first and last paragraph and what it does:
- argument: it makes the claim, gives a reason or evidence for it, or sets out a consequence of it.
- setup: it gives what a listener needs to follow the argument, such as who or what the claim is about or the problem the reasoning starts from.
- aside: a short turn away from the claim, after which the author comes back to it.
- elsewhere: a stretch about something the need does not ask about, such as another claim, other examples, background the argument does not use, or what should be done.

Then say where the card starts and ends:
- Start at the first paragraph of the argument, or of the setup it needs.
- End at the last paragraph that adds a reason, evidence or a consequence. When the author sets out one consequence after another, the card holds all of them, however long that makes it.
- Go through an aside when new support for the claim follows it.
- Never run through a long stretch about something else. When one divides the cut, keep the argument on one side of it: the side that proves the claim most directly and fully in the need's own terms. The other side belongs in another card.
- When the author turns to examples or topics the need does not ask about and no new support follows, end before the turn.
- A heading, a caption, a picture credit or a page number does not end an argument. Judge by what comes after it.

Many cuts are already right. Then answer with the cut's own first and last paragraph. Never take a paragraph off because the cut is long: a long argument makes a long card. When you cannot tell whether a paragraph at either end belongs, keep it.

Answer with parts, then first_paragraph and last_paragraph, the numbers N in the [PN] labels of the first and the last paragraph of the card. Answer by calling the tool once.
<!-- user -->
Research need: {{ research_need }}

The cut: paragraphs {{ first_paragraph }} to {{ last_paragraph }}

{{ numbered_passages }}
```

The answer, for an invented cut of paragraphs 4 to 12:

```text
{"parts": [{"first_paragraph": 4, "last_paragraph": 6, "does": "argument"},
           {"first_paragraph": 7, "last_paragraph": 12, "does": "elsewhere"}],
 "first_paragraph": 4, "last_paragraph": 6}
```

### The pass rule

Committed before any recording and never changed after.

**On dev,** the average of three samples of the trim, all starting from the same saved cuts:

| | Condition | Today | Asks |
|---|---|---|---|
| 1 | Selection F1, 20 cards, up by at least 0.03 | 0.538 | 0.568 or more |
| 2 | Selection F1, the 6 LD cards, down by at most 0.02 | 0.713 | 0.693 or more |
| 3 | Text outside the coach's card in the 8 joined cuts, at least halved | 28,748 characters | 14,374 or fewer |
| 4 | Inside, the 8 joined cards, down by at most 0.05 | 0.869 | 0.819 or more |
| 5 | Every cut one unbroken run of whole paragraphs inside the first cut, no unsupported text, no refusal | | All |
| 6 | Underline recall, 20 cards, with `card.markup` 2.0.0, down by at most 0.02 | 0.478 | 0.458 or more |

* **Conditions 1 to 5 are read on the cuts alone.** Underlining is paid for only if they hold.
* **No blunt trim passes.** I tried 121 ways of taking 0 to 10 paragraphs off each end, and 100 word limits from either end. None met 1 to 4.
* **One card cannot carry it.** `pf-033` fixed alone fails condition 3.
* **The figures were set after seeing the stand-ins above,** on these same 20 cards. Held-out is the real test.
* **Reported, not judged:** how many cards had several passages (12, unchanged), cut lengths, each joined card, any card with every word
  underlined, cost.

**On held-out,** once, one sample: the gate's own comparison, against `v1-e09-t55`'s report even if `main` still names the older
one. It asks for selection F1 of 0.668 and underline recall of 0.559, and every event floor.

* **Only the 4 joined held-out cards can change.** 0.20 of F1 between them is the most they may lose and still pass. It is not the most they can
  lose. The other six repeat the baseline's answers.
* **If dev fails, nothing goes to held-out** and the figures come to the PM. There is no second wording without a new ruling.

### Cost, and the caps

The worst case is the budget guard's own pricing, run on every trim call with its repair.

| Step | Calls | Expected | Worst case | Cap |
|---|---|---|---|---|
| Trims, dev, three samples | 24 | $0.36 | $1.07 a sample, every call and repair at its limit | $1.10 a sample |
| Underlining, dev, three samples, only if the cuts pass | Up to 24 | $1.20 | About $1.20 a sample if every call is repaired | $1.50 a sample |
| Held-out, one sample | Up to 8 | $0.26 | About $1.00 if every call is repaired | $1.50 |
| **In all** | | **About $1.80** | | **$9.30** |

* **The trims' figure needs an output limit of 2,048 tokens on this one step.** Prod's route allows 16,384, which alone holds $0.25 a call. An answer
  is about 400 tokens by my estimate.
* **The two underlining figures use `v1-e09-t55`'s worst cases.** I would work both out again from the real cuts before writing each command.
* **Everything already answered is reused:** all 36 `card.select` answers, and `v1-e09-t55`'s underlining of every cut that does not change.

### What the gate, the pins and the worker need

| Where | What changes |
|---|---|
| `scripts/compare_evals.py` | **Done in this task.** A step pinned for card selection must be in every report the manifest names, at the same version and body, and a change to it is a card change. Before, it was only named and passed |
| `config/promoted.yaml` | On `evaluation_only` while it is recorded. If it wins: pinned under `complex_reasoning`, listed in `golden_evaluation.prompts`, and the new report named |
| `CardSelector` | A constant that ties the trim to `card.select` 1.1.0, the version it was measured with. Prod's command line and the worker then get it with no wiring, and dev's 1.2.0 and 1.4.0 do not |
| The evaluation | An option for the step, and the step's version in the report. Older 1.1.0 reports still replay without it |
| The cut worker | No new route or provider. `v1-e42-t11` refuses to start unless both pins are present |

**What it adds to a student's $0.75 cut:**

* **About $0.015 on a joined card, $0.021 at most on dev, and nothing on the others.** A job may cut three articles, so at most about $0.06.
* **The dearest dev card would be about $0.19** (`pf-033`, $0.167 today), before any saving from underlining a shorter cut.
* **It is unlikely to refuse a cut that runs today.** With the 2,048 limit the guard holds about $0.11 at most for a trim, and at least $0.25 for
  the underlining call after it, so the trim is never the tightest call. What it spends does count against that call.

### Questions for the PM

1. **Which way to record?** I recommend the trim alone, asked only on joined cuts.
2. **The cards cut too short?** I recommend a task of their own after this one, and nothing for them in this arm.
3. **Will the coach accept the trim alone for students,** knowing some cards stay too short? I recommend asking before anything is
   recorded, with `ld-016` and `policy-014` as the examples. If the answer is no, the second look is added on dev first, with its own rule.
4. **The prompt's words?** I recommend approving them as they stand.
5. **The design:** the cut alone is shown, labels in place of a written reason, and a 2,048-token output limit? I recommend all three.
6. **The pass rule?** I recommend the six conditions as written, and held-out against `v1-e09-t55`'s report.
7. **The caps?** I recommend $9.30 in all, each step behind its own go.
8. **When to build?** I recommend after `v1-e09-t55` merges, since the recording and the baseline both need its report. `v1-e09-t45` can merge before or after.

## Rulings

| Date | Who | Ruling |
|---|---|---|
| 2026-12-25 | PM | Record the trim, asked only on joined cuts. The design, the pass rule and the caps are approved, with a separate go for each recording step. Build and record after `v1-e09-t55` is on dev |
| 2026-12-25 | PM | An answer that cannot be used, or is cut off at the token limit, leaves the cut whole, and the report counts how often |
| 2026-12-25 | PM | Added to the trim's report, deciding nothing: the dev gain with and without `pf-033` and `pf-027` |
| 2026-12-25 | PM | The prompt's words are not approved yet. `card.trim` is not released or locked before they are |
| 2026-12-25 | PM | The gate fix belongs to this task, comes first, and is its own commit |
| 2026-12-25 | Coach | Students' web cutting waits until cards that run too long and cards cut too short are both fixed |
| 2026-12-25 | PM | An addendum for the short cuts, and a stop for a ruling before building it. This replaces the proposal's questions 2 and 3 |
| 2026-12-25 | PM | `card.trim` 1.0.0's words are approved with one change, to the "elsewhere" line. It may be released and locked. This replaces "not approved yet" above |
| 2026-12-25 | PM | The prompt is checked against held-out cards by program, which reports a count only |
| 2026-12-25 | PM | If the trim misses on dev, stop and report. No second wording without a ruling, and no change to the rule for the risk on `pf-027` |
| 2026-12-26 | PM | The second look is approved, asked only where 1.1.0 named one passage |
| 2026-12-26 | PM | `card.extend` 2.0.0's words are approved with one line changed, "elsewhere". The held-out word check runs on the final words before the lock |
| 2026-12-26 | PM | The nine conditions are approved with two changes. Condition 6 also allows `ld-013` and `pf-011` at most 0.10 of F1 in any one sample. When the model's numbers take in a part it labelled "repeats" or "elsewhere", code stops at the last argument or setup part, never inside the first cut, and the report counts it |
| 2026-12-26 | PM | Held-out is not used unless both steps pass on dev. The pair is judged together and neither half is promoted alone. The coach reads the dev cards first |
| 2026-12-26 | PM | The caps are approved, $18.50 in all, with a separate go for each step. The underlining and held-out worst cases are worked out again from the real cuts |
| 2026-12-26 | PM | The second look is recorded first. If it misses, stop and report: no other wording without a ruling, and no trim recording until the PM says so |
| 2026-12-26 | Coach | `ld-016` ends before the paragraphs on other minerals, at about 808 words |
| 2026-12-26 | PM | The rule is scored by the committed label, 1,096 words. `ld-016` is also reported against the 808-word end, for information only |
| 2026-12-26 | PM | Whenever the numbers and the labels disagree, code ends the card at the last part labelled argument or setup on that side, never inside the first cut. The report counts it by kind. This replaces the narrower ruling on "repeats" and "elsewhere" above |
| 2026-12-26 | PM | The caps become $2.05 for each dev sample and $3.45 for the coach's own cuts, $18.70 in all |
| 2026-12-26 | PM | The go for the second look's three dev samples, in one block. If conditions 1 to 6 and 8 hold, also for the coach's own 20 cuts, once. Then stop: no markup, trim or held-out recording without a new go |
| 2026-12-26 | PM | The second look stops on Sonnet 4.6, as read. No new wording, and no Sonnet 5.6 for this step. Its code stays, switched off |
| 2026-12-26 | PM | The trim waits, since a new selection would change the cuts it starts from |
| 2026-12-26 | PM | Ranges written backwards: the fault is recorded and counted in the 36 looks. It is fixed, with a failing test first, only if the step is used again |
| 2026-12-26 | PM | Next is `card.select` 1.4.0 with card types on prod's Sonnet 4.6 route: 20 dev cards, cuts only, three samples. The pass rule comes first, then a stop for the go |
| 2026-12-26 | PM | `card.select` 1.4.0's pass rule is approved as committed in `cd4ddfd`. All nine conditions must hold. LD, PF and Policy are reported, not judged. The rule does not change once the recording starts |
| 2026-12-26 | PM | Its cap is $2.00 a sample, below the guard's worst case of $12.39 |
| 2026-12-26 | PM | The go for its three dev samples, once, before `v1-e09-t19` settles the answers paragraph. The 8 answers cards and the 12 others are also reported apart, for information. Then stop: no held-out, pin, web page or prompt change without a new ruling, whether it passes or misses |
| 2026-12-26 | PM | `card.select` 1.4.0's miss stands as read. No held-out recording and no pin |
| 2026-12-26 | PM | `v1-e09-t19` closed as a recorded miss, so it has no wording to test. No more wording is tested on these 20 cards until `v1-e09-t39` changes the labels. The coach decides what students' cuts do next |
| 2026-12-26 | PM | No prompt change for the 1,000-character limit. A separate task, filed since as `v1-e09-t62`, will have code shorten the explanation and keep the cut. It is not built here, and this report gives what it needs from the saved answers |
| 2026-12-26 | PM | The trim keeps waiting |
| 2026-12-26 | PM | This session closes as a PARTIAL, and the task stays `InProgress` |
| 2026-12-26 | Coach | Students' web cuts may use a newer model outside Amazon, once such a model passes the gate. The coach approved the data-use policy's version 1.27 the same day |
| 2026-12-26 | PM | This task closes as a recorded miss, reviewed and accepted. This replaces the two rulings above that it closes as a PARTIAL and that the trim keeps waiting. Nothing more is recorded here, the trim is not built further, no pin moves, and `v1-e09-t63` takes the goal over |
| 2026-12-26 | PM | One run of `card.select`'s cuts alone is kept, `v1-e09-t19`'s. This task's own is removed, and no rule or committed report changes |
| 2026-12-26 | PM | Each recording command carries a daily limit of $30 and a monthly limit of $120 for that command only. No config changes |

## Addendum: the cuts that are too short

**I recommend the second look, `card.extend`, on the 12 dev cuts of one passage, with new words.** It could gain more than the trim: a perfect
one takes dev F1 from 0.538 to about 0.757, against 0.658 for a perfect trim. A pass is far from certain, because Sonnet 4.6 has never been
asked this question. The PM ruled it in on 2026-12-26, and it is built and switched off.

**The best possible is 0.757, not the 0.765 first given here.** The coach has since said that `ld-016` ends before the paragraphs on other minerals, at 808
words. The committed label stays at 1,096 words until `v1-e09-t39` changes it, so a right answer on that card scores 0.837 and not 1.000. The tables below
still use the committed label.

### What it could gain, and what it could spoil

| Card | Words today | Coach's words | Inside | F1 today | F1 if lengthened perfectly |
|---|---|---|---|---|---|
| `ld-003` | 191 | 1,072 | 0.219 | 0.310 | 1.000 |
| **`ld-013`** | 234 | 234 | 1.000 | **1.000** | **right today** |
| `ld-016` | 114 | 1,096 | 0.085 | 0.181 | 1.000 |
| `pf-004` | 378 | 625 | 0.714 | 0.748 | 1.000 |
| `pf-010` | 126 | 700 | 0.000 | 0.151 | 0.951 |
| **`pf-011`** | 442 | 382 | 1.000 | **0.926** | **right today** |
| `pf-022` | 76 | 173 | 0.000 | 0.000 | wrong place |
| `policy-003` | 577 | 499 | 0.650 | 0.390 | 0.732 |
| `policy-006` | 200 | 365 | 0.711 | 0.714 | 1.000 |
| `policy-011` | 144 | 281 | 0.535 | 0.695 | 0.995 |
| `policy-014` | 91 | 412 | 0.470 | 0.362 | 1.000 |
| `policy-015` | 111 | 246 | 0.399 | 0.589 | 1.000 |

*Inside* is the share of the coach's underlining that the cut holds.

* **Two cuts are right today and can only lose:** `ld-013` and `pf-011` already hold the coach's whole card.
* **`pf-022` is not fixed by this.** Its cut is 15 paragraphs past the coach's card. Reaching back would cross a long stretch about something
  else, so the right answer there is to leave it.
* **More of the gain is before the cut than after it.** Moving only the starts perfectly gives dev F1 0.707. Moving only the ends gives 0.635.

**The two cards the coach was asked about:**

| Card | Today | At the coach's own ends | What I would expect of a good answer |
|---|---|---|---|
| `ld-016` | 114 words, inside 0.085 | 1,096 words, inside 1.000 | About 808 words, inside 0.632, F1 0.837. The coach's last four paragraphs go on to things the tag does not mention. The coach has now confirmed that the card ends before them |
| `policy-014` | 91 words, inside 0.470 | 412 words, inside 1.000 | 124 to 412 words. `v1-e09-t46`'s look on Sonnet 5.6 left it at 124 in two samples of three (inside 0.536, F1 0.451) |

**So perfect is out of reach.** On `ld-003` too, much of the coach's card is about something other than the tag, and none of `v1-e09-t46`'s looks
lengthened it. As a guide, these are other models' saved answers, used only to lengthen these same 12 cuts:

| Lengthened by | F1, the 12 | Precision | Inside | Dev F1, all 20 |
|---|---|---|---|---|
| Today | 0.506 | 0.808 | 0.482 | 0.538 |
| Sonnet 4.6's own 1.1.1 answers | 0.612 | 0.822 | 0.593 | 0.602 |
| Sonnet 4.6's own 1.2.0 answers | 0.569 | 0.787 | 0.577 | 0.577 |
| `v1-e09-t46`'s looks on Sonnet 5.6, three samples | 0.746 | 0.804 | 0.878 | 0.682 |
| Perfect by the committed labels, `pf-022` left alone | 0.884 | 0.861 | 0.917 | 0.765 |

**The risk is in the middle rows.** Sonnet 4.6 has found much less of this text than the newer models.

### Why `card.extend` 1.1.0 is not used as it is

It failed on two faults, and its instructions already forbade both:

* **It started too far back** on `policy-003`, for more support of a point already proved. 1.1.0 added a sentence against that, and it did not help.
* **It crossed a long stretch about something else** on `pf-027`, in one sample of three. That card is joined, so this step would not see it, but
  another card could go the same way.

So another sentence is not the answer. It also replies with two bare numbers, and prod's route has no thinking step, so nothing makes the model
judge the text it passes. The new words change three things:

1. **It works outwards from the cut and names each part it passes,** as the trim does. "Repeats a point the cut already proves" is a label of its own.
2. **It stops at the first part that repeats or is about something else,** and says so. It cannot pick up support from beyond it.
3. **It leaves out what it is unsure of.** The trim keeps what it is unsure of. Both then leave a doubtful cut as it is.

The rest follows the trim's design: numbers and labels with no free text, and a 2,048-token output limit. An answer that cannot be used or is cut
off leaves the cut as it was, and is counted. Code only ever lengthens the cut and checks no length. It is shown the whole article, because the
argument can start anywhere in it.

### The prompt, `card.extend` 2.0.0

Released and locked with the PM's "elsewhere" line of 2026-12-26. The rest is word for word as proposed. It is a new major version, because the answer
has a new shape. 1.0.0 and 1.1.0 stay as released.

**The held-out word check, run on these final words before the lock: 0.** The prompt shares no run of four or more words with any held-out card's article, need,
tag or cite, and none with a dev card's. The program printed counts only, and it found the prompt words I planted to test it.

```text
<!-- system -->
You help high school debaters cut evidence cards. A card is a quotation from a source that proves one claim. It is one unbroken run of whole paragraphs.

A first cut of this source has already been chosen for the claim the research need asks for. It may hold only a piece of the argument. You look at what stands just before it and just after it, and decide whether the card should start earlier or end later. You can keep the cut as it is or make it longer. You cannot make it shorter or move it.

You never write evidence. The quotation is taken from the stored source afterwards, at the paragraphs you name.

The source is shown one paragraph at a time. Each paragraph starts with its label, such as [P3], then one space, then the paragraph's text.

First read the whole source. Then work outwards from the cut, first back from its start and then on from its end. Divide the paragraphs you pass into parts, the nearest to the cut first. For each part give its first and last paragraph and what it does:
- argument: it gives a reason or evidence the claim still needs, finishes one the cut breaks off, lays out the reasoning that the cut only concludes, or sets out another consequence of the claim.
- setup: it gives what a listener needs to follow the argument, such as who or what the claim is about or the problem the reasoning starts from.
- aside: a short turn away from the claim, or a short repeat, with argument or setup right after it as you move outwards.
- repeats: it makes again a point the cut already proves, with another study, example or source, or it only says the claim again.
- elsewhere: a stretch about something the need does not ask about, such as another claim, other examples, background the argument does not use, a headline, a byline, or what should be done.

On each side, stop at the first part that is repeats or elsewhere. Give that part, and nothing beyond it, even when more support for the claim comes later. That support belongs in another card. When the source has nothing on a side of the cut, give no parts for that side.

Then say where the card starts and ends:
- Start at the earliest paragraph you called argument or setup before the cut. When there is none, start where the cut starts.
- End at the last paragraph you called argument or setup after the cut. When there is none, end where the cut ends.
- When the author sets out one consequence after another, the card holds all of them, section after section, however long that makes it. Another consequence is argument, not repeats.
- A heading, a caption, a picture credit, a page number or a list does not end an argument. Judge by what comes after it.

Some first cuts are already right. Then answer with the cut's own first and last paragraph. Never add paragraphs only to make a card longer or to be safe, and never stop only because a card is getting long. When you cannot tell whether a part adds to the cut or repeats it, leave it out.

Answer with before, then after, then first_paragraph and last_paragraph, the numbers N in the [PN] labels of the first and the last paragraph of the whole card, the first cut included. Answer by calling the tool once.
<!-- user -->
Research need: {{ research_need }}

The first cut: paragraphs {{ first_paragraph }} to {{ last_paragraph }}

The source:

{{ numbered_snapshot }}
```

The answer, for an invented cut of paragraphs 9 to 10:

```text
{"before": [{"first_paragraph": 6, "last_paragraph": 8, "does": "argument"},
            {"first_paragraph": 2, "last_paragraph": 5, "does": "elsewhere"}],
 "after": [{"first_paragraph": 11, "last_paragraph": 14, "does": "repeats"}],
 "first_paragraph": 6, "last_paragraph": 10}
```

**What the code does with the answer:**

* **The card ends where the labels put it,** at the last part labelled argument or setup on each side, before any "repeats" or "elsewhere", and never inside the
  first cut. That is where the prompt tells the model to put its two numbers.
* **Where a number says something else, the labels still decide.** The report counts each such end by kind: the number took in a "repeats" or "elsewhere" part, ended
  on an "aside", ended on a paragraph with no label, or stopped short of a part labelled argument or setup.
* **The fourth kind makes a card longer than the model's number,** never shorter. The PM's ruling covers any disagreement, so the labels win there too. Its count is
  given apart, so its effect can be seen.
* **It is asked only where `card.select` 1.1.0 named one passage,** and refuses to run beside another version.

### Its pass rule

Committed before any recording (`tests/evals/card_spans/short_cut_rule.py`) and never changed after. **On dev,** the average of three samples, all
from the same saved cuts:

| | Condition | Today | Asks |
|---|---|---|---|
| 1 | Selection F1, the 12 cuts, up by at least 0.10 | 0.506 | 0.606 or more |
| 2 | Inside, the 12 cuts, up by at least 0.15 | 0.482 | 0.632 or more |
| 3 | Precision, the 12 cuts, down by at most 0.05 | 0.808 | 0.758 or more |
| 4 | Without the card that gains most, F1 still up by at least 0.05 | | 0.05 or more |
| 5 | Cuts of the 12 that hold less than half of the coach's underlining | 6 | 3 or fewer |
| 6 | **A cut that is right today:** `ld-013` and `pf-011` each lose at most 0.05 of F1 on average, **and at most 0.10 in any one sample.** No other cut of the 12 loses more than 0.10 | | All |
| 7 | **The coach's own cuts, one sample:** F1 falls by at most 0.03 on average, and by more than 0.10 on at most 2 of the 20 | | Both |
| 8 | Every cut one unbroken run of whole paragraphs that holds the first cut, no unsupported text, no refusal | | All |
| 9 | Underline recall, 20 cards, with `card.markup` 2.0.0, not below today's | 0.478 | 0.478 or more |

* **Condition 7 is there because two cards are too few to judge harm by.** The step is also given each of the 20 dev cards cut exactly where
  the coach cut it. Every one of those is right by definition, so the right answer is to leave it. One paragraph too many before every card would fail.
* **The 0.05 in condition 6 comes from held-out,** where the cards may lose at most 0.20 of F1 between them and still pass. Two of its cuts of one passage score 0.92 and 1.000 today, so
  they could use half of that.
* **Blunt lengthening does not pass.** I tried conditions 1 to 6 on 441 ways of adding 0 to 20 paragraphs at each end, and 168 word limits. None met them.
* **They ask more than Sonnet 4.6 has shown.** Its 1.1.1 and 1.2.0 answers fail. The Sonnet 5.6 looks pass conditions 1 to 6.
* **The figures were set after seeing those stand-ins,** on these same cards. Held-out is the real test.
* **Reported, not judged:** `ld-016`, `policy-014` and `policy-003` by name, `ld-016` against the coach's 808-word end, how often an answer could not be
  used, how often the labels and not the model's number set an end, by kind, and cost.

### The second look's result on dev

**It misses.** Conditions 1, 3, 4 and both parts of 6 about the cuts that are right today do not hold. Three samples were recorded on 2026-12-26 on Sonnet 4.6, each
replay reproduces its recording, and the committed rule was read once:

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | The 12 cuts: F1 up by 0.10 or more | 0.506 to 0.574: +0.068 | no |
| 2 | The 12 cuts: underlining inside up by 0.15 or more | 0.482 to 0.652: +0.170 | yes |
| 3 | The 12 cuts: precision down by at most 0.05 | 0.808 to 0.672: -0.136 | no |
| 4 | Without the card that gains most, F1 up by 0.05 or more | +0.016 | no |
| 5 | At most 3 cuts with under half of the coach's underlining | 3 | yes |
| 6, right today | ld-013 and pf-011: F1 down by at most 0.05 each | -0.278 at worst | no |
| 6, one sample | The same two: F1 down by at most 0.10 in any one sample | -0.357 at worst | no |
| 6, the others | Every other cut: F1 down by at most 0.10 | -0.081 at worst | yes |
| 8, passages | Every cut one unbroken run of whole paragraphs that holds the first cut | 0 that are not | yes |

Conditions 7 and 9 were not read, nor was the part of 8 that needs marked-up cards. No look was unusable and none was repaired.

| Card, not judged | Words | Inside | F1 | F1 in each sample |
|---|---|---|---|---|
| **`ld-016`** | 114 to 858/688/808 | 0.085 to 0.611: +0.526 | 0.181 to 0.819: +0.639 | 0.866/0.754/0.837 |
| **`policy-003`** | 577 to 645/645/645 | 0.650 to 0.809: +0.159 | 0.390 to 0.494: +0.104 | 0.494/0.494/0.494 |
| **`policy-014`** | 91 to 124/326/124 | 0.470 to 0.586: +0.116 | 0.362 to 0.597: +0.236 | 0.451/0.890/0.451 |
| `ld-003` | 191 to 191/191/191 | 0.219 to 0.219: +0.000 | 0.310 to 0.310: +0.000 | 0.310/0.310/0.310 |
| `ld-013` | 234 to 234/234/234 | 1.000 to 1.000: +0.000 | 1.000 to 1.000: +0.000 | 1.000/1.000/1.000 |
| `pf-004` | 378 to 470/378/378 | 0.714 to 0.714: +0.000 | 0.748 to 0.727: -0.021 | 0.685/0.748/0.748 |
| `pf-010` | 126 to 239/126/239 | 0.000 to 0.000: +0.000 | 0.151 to 0.139: -0.012 | 0.133/0.151/0.133 |
| `pf-011` | 442 to 975/975/573 | 1.000 to 1.000: +0.000 | 0.926 to 0.648: -0.278 | 0.569/0.569/0.806 |
| `pf-022` | 76 to 495/503/209 | 0.000 to 0.000: +0.000 | 0.000 to 0.000: +0.000 | 0.000/0.000/0.000 |
| `policy-006` | 200 to 729/729/607 | 0.711 to 0.969: +0.258 | 0.714 to 0.633: -0.081 | 0.651/0.651/0.598 |
| `policy-011` | 144 to 252/252/252 | 0.535 to 0.914: +0.379 | 0.695 to 0.953: +0.258 | 0.953/0.953/0.953 |
| `policy-015` | 111 to 670/670/670 | 0.399 to 1.000: +0.601 | 0.589 to 0.564: -0.025 | 0.564/0.564/0.564 |

* **What it mended:** `ld-016` goes from 114 words to 688 to 858. Against the coach's new end, at 808 words, its F1 goes from 0.242 to 0.953, for information only.
  `policy-011` goes from 0.695 to 0.953 in every sample.
* **What it spoiled:** `pf-011` already held the coach's whole card at 442 words, and became 975, 975 and 573. `ld-013`, the other right cut, was left alone in all three.
* **What it did not fix:** `ld-003` was left at 191 words of 1,072 every time, and `policy-014` at 124 of 412 in two samples of three.
* **Why precision fell:** the model called the unwanted text part of the argument. Of the text it added from outside the coach's cards, about 62% was labelled
  "argument" and 38% "setup". Of the 144 parts it labelled, 3 were "repeats". The stop worked wherever it was used, so the fault is in the labels, not in where the card ended.
* **The labels set an end over the model's number once,** on `pf-011` in sample 3, and it was counted as "no label".

**That one count comes from a flaw in my code.** In sample 3 the model wrote two ranges on `pf-011` backwards, 11 to 8 and 6 to 5, counting outwards from the cut. The code read
them as naming no paragraph and kept the cut's own start, which made the result look better than the model's answer. Read as the model meant them, that card's F1 in sample 3
is 0.552 and not 0.806, and the rule misses on the same conditions: F1 up by 0.061, precision down by 0.144. **The fault is not fixed,** by the PM's ruling. Whoever uses the step again fixes it first, with a failing test.

**How often it happens: 2 of the 36 looks, both on `pf-011`,** in samples 2 and 3. They hold three such ranges, all before the cut: two labelled "setup" (11 to 7 and 11 to 8)
and one "argument" (6 to 5). No look gave its card's own two numbers backwards. Only sample 3's changed the cut.

### How the two steps go to held-out

**I agree with one recording of both together, once each has passed on dev.** Each held-out card gets at most one of the two steps, so one run shows
what each did without spending held-out twice. I would fix three things first:

1. **If only one step passes on dev, held-out is not used.** It waits, since the coach needs both.
2. **The gate judges the two together, once.** The report also splits the change by step, for information. If the pair fails, neither half is
   promoted on the strength of that split, because that would be choosing on held-out.
3. **The coach reads the dev cards from both steps before held-out is recorded,** `ld-016` and `policy-014` among them. If the coach says short cards
   are still not fixed, held-out has not been spent.

This replaces the trim's own held-out recording and its $1.50 cap.

### Its cost, and the caps

| Step | Calls | Expected | Worst case | Cap |
|---|---|---|---|---|
| Second look, dev, three samples | 36 | $0.67 | $2.02 a sample, every call and repair at its limit | $2.05 a sample |
| The coach's own cuts, one sample, only if conditions 1 to 6 hold | 19 | $0.38 | $3.40 | $3.45 |
| Underlining, dev, three samples, only if conditions 1 to 7 hold | Up to 36 | $1.20 | About $1.20 a sample if every call is repaired | $1.50 a sample |
| Held-out, both steps, one sample | Up to 20 | $0.70 | About $4.60, by my estimate | $4.60 |
| **In all** | | **About $2.95** | | **$18.70** |

* **The first two worst cases are the budget guard's own pricing,** with the 2,048-token limit. I ran the finished commands offline on the saved cuts, with a
  stand-in for the model. They assume that every answer fails, that every repair lists ten of the longest error messages, and that each call costs its limit.
* **The PM raised both caps to cover this,** from $2.00 and $3.40. With the errors a bad answer really gives, the figures are $1.96 and $3.31.
* **The other two are estimates.** I work them out again from the real cuts and article sizes before writing each command.
* **Each step stops the ones after it if it fails.** `ld-013` is not asked twice, because the coach's cut and prod's are the same there.

**What it adds for a student:**

* **About $0.019 on a cut of one passage, and $0.040 at most on dev.** A cut never pays for both steps. With both in place the average dev card
  goes from $0.061 to about $0.08.
* **A very long article costs more.** At 132,519 characters, the length of one golden article, the look costs about $0.09.
* **The $0.75 covers a whole job, of up to three articles.** On an article that long, the guard holds $0.43 for the look and $0.45 for its repair, with about
  $0.10 spent before it, so it fits. Three articles of 60,000 characters still fit too.
* **Without the 2,048 limit it might not.** The first call would hold $0.64 on top of the $0.10 already spent.

### Questions on the addendum

All seven were answered on 2026-12-26 ([the rulings](#rulings)).

1. **The second look, asked only where 1.1.0 named one passage?** I recommend yes.
2. **New words, `card.extend` 2.0.0, in place of 1.1.0?** I recommend yes, with the "elsewhere" line changed as shown under the prompt.
3. **The pass rule?** I recommend the nine conditions as written, with condition 7, the coach's own cuts, as the main guard against harm.
4. **Held-out: one recording of both steps, on the three terms above?** I recommend yes, with the coach reading the dev cards first.
5. **The caps?** I recommend $18.50 in all, a separate go for each step, and the held-out figure in place of the trim's $1.50.
6. **Which is recorded first on dev, the trim or the look?** I recommend the look. It is the likelier to fail and has the most to gain, and without it the
   trim cannot reach students.
7. **For the coach: is `ld-016` fixed if it ends where the author leaves the tag's subject,** at about 808 words, and not at the coach's own 1,096? I recommend
   asking now. If the answer is no, this step cannot fix that card while it follows the coach's rule.

## The third arm: `card.select` 1.4.0 on prod's model

**The question:** does 1.4.0, told each card's type, mend the long cuts and the short ones in one step on Sonnet 4.6? It is recorded on the 20 dev cards, cuts only,
three samples. Production sends 1.1.0, which takes no type.

**No recording of this pairing exists.** I checked 1,724 saved `card.select` answers and every committed report. Every 1.4.0 answer is Sonnet 5.5's or 5.6's. Committed
reports that name both 1.4.0 and Sonnet 4.6 used Sonnet 4.6 for the underlining only.

### Its pass rule

It is `tests/evals/card_spans/typed_selection_rule.py`, committed in `cd4ddfd` before any recording. The last sync made that commit `a601a0b`, and the rule file is the same. Each figure is the average of three samples against 1.1.0's saved cuts on
the same model. **All nine must hold:**

| | Asks | Today | So it needs | Where the limit comes from |
|---|---|---|---|---|
| 1 | All 20 cards: F1 up by 0.09 or more | 0.538 | 0.628 | One prompt does both steps' work. The trim's rule asked 0.03 over the 20, and the look's 0.10 over 12 of them, which is 0.06 over the 20 |
| 2 | The 12 cut as one passage today: F1 up by 0.10 or more | 0.506 | 0.606 | The look's condition 1 |
| 3 | The 8 joined today: F1 down by at most 0.02 | 0.587 | 0.567 | The gate's own allowance. Their fault is extra text, which condition 4 reads, and their gain counts in condition 1 |
| 4 | Those 8: text outside the coach's cards at least halved | 28,748 characters | 14,374 | The trim's rule |
| 5 | Those 8: the coach's underlining inside down by at most 0.05 | 0.869 | 0.819 | The trim's rule |
| 6 | At most 3 of the 12 hold under half of the coach's underlining | 6 | 3 | The look's condition 5 |
| 7 | `ld-013` and `pf-011`: F1 down by at most 0.05 each on average, and 0.10 in any one sample | 1.000 and 0.926 | 0.950 and 0.876 on average | The look's condition 6, with the PM's one-sample limit |
| 8 | Every cut is one unbroken run of whole paragraphs that holds every passage the answer named | | None broken | The PM's list |
| 9 | No card refused in any sample | | None | The gate lets no refusal rise. A refused card is kept, and scores 0 |

* **Reported, and deciding nothing:** LD, PF and Policy apart (LD is 0.713 today), how many answers named several passages, `ld-016` at 1,096 words and at the coach's 808,
  each card in each sample, repairs and cost.
* **Unsupported text is only partly read here.** A cut is paragraph numbers, and code slices its text from the stored article, so a cut cannot hold text the source lacks.
  The verifier's own check needs an underlined card, which the held-out run makes.
* **What I had seen when I chose the limits:** 1.1.0's cuts, and the committed scores of 1.4.0 on Sonnet 5.5 and 5.6. No 1.4.0 answer on Sonnet 4.6 exists to have seen.

### The odds

**A miss is likelier than a pass.** Other saved cuts, read by the same limits:

| Cuts | All 20 | The 12 | The 8 joined | Inside, the 8 | LD | Misses |
|---|---|---|---|---|---|---|
| 1.4.0 on Sonnet 5.5 at high effort, three samples | +0.168 | +0.281 | -0.001 | -0.105 | -0.044 | Condition 5 only |
| 1.2.0 on Sonnet 4.6, one sample, first golden set: what 1.4.0 sends with no type | -0.027 | +0.008 | -0.081 | | | At least 1, 2 and 3 |
| 1.1.1 on Sonnet 4.6, one sample | +0.019 | +0.109 | -0.115 | | -0.098 | At least 1 and 3 |

* **So 1.4.0's own words work on a stronger model,** and on Sonnet 4.6 the closest wordings did not. Whether the paragraph for each type makes the difference is what this
  recording would show.
* **`ld-017` alone makes the stronger model miss condition 5.** Its cut keeps 16% of the coach's underlining in every sample, where 1.1.0's keeps all of it. That one card costs
  0.105 of the average, the whole fall. Condition 5 therefore asks, in effect, that `ld-017` is not cut to its first part.
* **That limit stays.** It is the trim's own, and a card cut to 16% is the short-card fault the coach has refused.

### Its cost, and the cap

| | One sample | Three samples |
|---|---|---|
| Expected | About $0.50, from 1.1.0's saved answers on the same cards | About $1.50 |
| The guard's worst case | $12.39: every answer and every repair runs to 16,384 tokens | $37.16 |
| **The cap, as approved** | **$2.00** | **$6.00** |

* **The worst case is this high because `card.select` has no 2,048-token limit,** as the two second steps have. The longest saved 1.1.0 dev answer is 614 tokens. The figure is the
  guard's own pricing, from the finished command run offline on the real cards with a stand-in for the model.
* **A $2.00 cap does not cover that worst case.** It is a hard stop: a sample can never spend more. The guard sets aside up to $0.43 before each call, so a
  sample stops once about $1.57 is spent, three times what I expect. A stopped sample is not read, and its saved answers can be reused.
* **Covering the worst case would take a cap of $12.40 a sample.** Three such samples are above the $30 daily limit the command carries.
* **Limiting the answer's length instead would measure a call production does not make,** so I do not propose it.
* **A student's cut costs about the same as today.** 1.4.0 is one call, like 1.1.0, and adds one paragraph to the prompt.

### What a pass would still need before students get it

1. **Held-out, once, against the gate.** Marked up with `card.markup` 2.0.0, about $2 for the 30 cards. The first typed pin is compared with prod's untyped report, whose held-out F1
   is 0.688, so it needs 0.668. No newer golden set may reach dev before the pin reaches `main` (`v1-e09-t39`). The coach reads the dev cards first.
2. **The pin.** `typed_prompts`, `golden_evaluation.typed_report` and the code's typed version move in one pull request, and the worker deploys before the page.
3. **A card type chosen on the web page.** `v1-e42-t04` makes the type optional and it may never be guessed. No type is offered until a typed version is pinned.
4. **An answer for a cut with no type.** It would keep the untyped pin, 1.1.0, with both faults. So would kritik, which 1.4.0 does not guide. The page must therefore require
   one of the five types and offer no kritik, or an untyped selection must pass as well. I recommend requiring the type, with `v1-e42-t11`'s worker refusing a cut without one. 1.2.0, which 1.4.0 becomes
   with no type, scored below 1.1.0 on Sonnet 4.6.
5. **`v1-e09-t47` need not come first.** It is for guiding kritik, and 1.4.0 guides only uniqueness, link, internal link, impact and answers. All five have golden cards in both
   splits, though thinly: uniqueness has one on dev. `v1-e09-t47` must come first for any version that guides kritik.
6. **A ruling on the answers paragraph.** 1.4.0 asks an answers card for every reason and piece of evidence. The coach ruled on 2026-12-26 that such a card stops once its claim is proved, and
   `v1-e09-t19` plans to change that paragraph. 8 of the 20 dev cards are answers cards. So a pass here would be for words already due to change.

### The command

**It was run once, on 2026-12-26, by the PM's go, and is not to be run again.** One block, three samples one after another, about 8 minutes in all at the second look's pace. It stops at the first failure and never records a sample that exists.
I ran it with stand-ins for `aws` and the recording: it stops at a failed sample, refuses an existing one, and prints its success line only after all three.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t56-one-passage-selection-that-passes-on-prods-model
T=${HOME}/.debate-intelligence/t56-typed-selection
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif [ -e ${T}/dev-sample-1 ] || [ -e ${T}/dev-sample-2 ] || [ -e ${T}/dev-sample-3 ]; then echo "STOP: a sample is already recorded, in part or whole, in ${T}; nothing was run"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else DONE=0; for N in 1 2 3; do echo "== sample ${N} of 3"; if env DEBATE_MODELS__BUDGET_USD_DAILY=30 DEBATE_MODELS__BUDGET_USD_MONTHLY=120 uv run --frozen scripts/run_card_span_eval.py --model-mode record --max-cost 2 --split dev --sample ${N} --select-version 1.4.0 --cuts-only --routing-file config/model_routing.prod.yaml --cassettes ${T}/dev-sample-${N}/cassettes --detail ${T}/detail; then DONE=${N}; else echo "STOP: sample ${N} failed; no later sample was run. Paste everything above"; break; fi; done; if [ ${DONE} = 3 ]; then echo "SUCCESS: all three samples of card.select 1.4.0 are recorded"; fi; fi
```

**It worked if the last line is** `SUCCESS: all three samples of card.select 1.4.0 are recorded`. The rule is then read once.

### The third arm's result on dev

**It misses.** Conditions 1, 3, 5, 6 and the one-sample part of 7 do not hold. Three samples were recorded on 2026-12-26 on Sonnet 4.6 on Bedrock, each replay
gives the recording's figures exactly, and the committed rule was read once, unchanged since `cd4ddfd`:

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | All 20: F1 up by 0.09 or more | 0.538 to 0.592: +0.053 | no |
| 2 | The 12 cut as one passage today: F1 up by 0.10 or more | 0.506 to 0.621: +0.115 | yes |
| 3 | The 8 joined today: F1 down by at most 0.02 | 0.587 to 0.548: -0.039 | no |
| 4 | The 8 joined today: text outside the coach's cards at least halved | 28,748 to 10,296 characters | yes |
| 5 | The 8 joined today: underlining inside down by at most 0.05 | 0.869 to 0.697: -0.172 | no |
| 6 | At most 3 of the 12 with under half of the coach's underlining | 4 | no |
| 7, average | ld-013 and pf-011: F1 down by at most 0.05 each | -0.034 at worst | yes |
| 7, one sample | The same two: F1 down by at most 0.10 in any one sample | -0.102 at worst | no |
| 8 | Every cut one unbroken run of whole paragraphs that holds what the answer named | 0 that are not | yes |
| 9 | No card refused | 0 refused | yes |

* **Condition 7's one-sample part misses by 0.002.** `pf-011` lost 0.102 in sample 1, where the cut began two paragraphs earlier, and nothing in the other two. It is a miss, and the verdict does not depend on it.
* **Condition 5 fails on `pf-026` alone.** That card goes from holding all of the coach's underlining to none, which is 0.125 of the average.
* **Condition 6's four cards are `ld-003`, `ld-016`, `pf-010` and `pf-022`.** `ld-003` and `pf-010` are cut exactly as 1.1.0 cuts them, and `pf-022` is still in the wrong place.

| Event, not judged | Cards | F1 |
|---|---|---|
| LD | 6 | 0.713 to 0.714: +0.001 |
| PF | 9 | 0.416 to 0.440: +0.024 |
| Policy | 5 | 0.550 to 0.719: +0.169 |

| Card, not judged | Today | F1 | F1 in each sample | Inside | Passages named |
|---|---|---|---|---|---|
| `ld-003` | one passage | 0.310 to 0.310: +0.000 | 0.310/0.310/0.310 | 0.219 to 0.219: +0.000 | 1/1/1 |
| `ld-006` | joined | 0.885 to 0.827: -0.058 | 0.827/0.827/0.827 | 0.909 to 0.909: +0.000 | 1/1/1 |
| `ld-009` | joined | 0.995 to 0.660: -0.335 | 0.990/0.990/0.000 | 1.000 to 0.667: -0.333 | 1/1/1 |
| `ld-013` | one passage | 1.000 to 1.000: +0.000 | 1.000/1.000/1.000 | 1.000 to 1.000: +0.000 | 1/1/1 |
| `ld-016` | one passage | 0.181 to 0.527: +0.346 | 0.391/0.526/0.663 | 0.085 to 0.373: +0.288 | 1/1/3 |
| `ld-017` | joined | 0.904 to 0.957: +0.053 | 0.919/0.976/0.976 | 1.000 to 0.945: -0.055 | 4/5/5 |
| `pf-004` | one passage | 0.748 to 0.973: +0.225 | 0.973/0.973/0.973 | 0.714 to 1.000: +0.286 | 1/1/1 |
| `pf-008` | joined | 0.300 to 0.564: +0.265 | 0.581/0.556/0.556 | 0.391 to 0.792: +0.401 | 1/1/1 |
| `pf-010` | one passage | 0.151 to 0.151: +0.000 | 0.151/0.151/0.151 | 0.000 to 0.000: +0.000 | 1/1/1 |
| `pf-011` | one passage | 0.926 to 0.892: -0.034 | 0.824/0.926/0.926 | 1.000 to 1.000: +0.000 | 1/1/1 |
| `pf-022` | one passage | 0.000 to 0.000: +0.000 | 0.000/0.000/0.000 | 0.000 to 0.000: +0.000 | 1/1/1 |
| `pf-024` | joined | 0.908 to 0.303: -0.605 | 0.303/0.303/0.303 | 0.651 to 0.265: -0.386 | 1/1/1 |
| `pf-026` | joined | 0.366 to 0.000: -0.366 | 0.000/0.000/0.000 | 1.000 to 0.000: -1.000 | 1/1/1 |
| `pf-027` | joined | 0.123 to 0.228: +0.104 | 0.123/0.436/0.123 | 1.000 to 1.000: +0.000 | 2/1/2 |
| `pf-033` | joined | 0.218 to 0.847: +0.629 | 0.847/0.847/0.847 | 1.000 to 1.000: +0.000 | 1/1/1 |
| `policy-003` | one passage | 0.390 to 0.390: +0.000 | 0.390/0.390/0.390 | 0.650 to 0.650: +0.000 | 1/1/1 |
| `policy-006` | one passage | 0.714 to 0.904: +0.191 | 1.000/1.000/0.714 | 0.711 to 0.904: +0.193 | 1/1/1 |
| `policy-011` | one passage | 0.695 to 0.953: +0.258 | 0.953/0.953/0.953 | 0.535 to 0.914: +0.379 | 1/1/1 |
| `policy-014` | one passage | 0.362 to 0.705: +0.343 | 0.663/0.663/0.789 | 0.470 to 0.690: +0.221 | 1/1/1 |
| `policy-015` | one passage | 0.589 to 0.640: +0.051 | 0.589/0.743/0.589 | 0.399 to 0.599: +0.200 | 1/1/1 |

`ld-016` has an F1 of 0.527 at its committed label and 0.661 at the coach's 808-word end, from 0.181 and 0.242 today. 6 of the 60 answers named several passages.

**Five cards got worse on average, five did not change and ten got better.** The five, with paragraph numbers:

| Card | F1 | What happened |
|---|---|---|
| `pf-024` | 0.908 to 0.303 | Cut to paragraphs 13 to 17 in every sample, where the coach's card is 1 to 35 |
| `pf-026` | 0.366 to 0.000 | Starts at paragraph 7 in every sample. The coach's card is 1 to 3 |
| `ld-009` | 0.995 to 0.660 | Right in two samples. In sample 3 it is paragraphs 133 to 134, where the coach's card is 72 to 83 |
| `ld-006` | 0.885 to 0.827 | One paragraph longer at the end, in every sample |
| `pf-011` | 0.926 to 0.892 | Two paragraphs longer at the front, in sample 1 only |

**The answers cards apart, for information.** The answers cards got slightly worse, and the others gained:

| Cards | F1 | F1 in each sample | Inside | Text outside the coach's cards |
|---|---|---|---|---|
| The 8 answers cards | 0.488 to 0.462: -0.026 | 0.509/0.528/0.350 | 0.537 to 0.467 | 4,952 to 5,185 characters |
| The 12 others | 0.572 to 0.678: +0.106 | 0.647/0.695/0.691 | 0.703 to 0.766 | 26,854 to 9,655 characters |

The answers paragraph asks for every reason, yet two of the three big losses are answers cards cut in the wrong place, and not cut too long.
So a new rule on where an answers card stops would not by itself mend them.

**It cost $2.3170,** $0.8185, $0.6966 and $0.8019, each under its $2.00 cap. I had expected about $1.50. The difference is repairs: 27 of the 60 first answers were refused and asked for again,
where 1.1.0 had 4 of 20. The repairs cost $0.84 of the total.

* **24 of the 27 were refused only for a rationale over 1,000 characters.** The other 3, all on `ld-009`, copied the article's words into the rationale.
* **A repair chooses again, and does not just shorten the rationale.** The cut moved in 18 of the 27. `pf-024` got worse for it every time (0.53 to 0.30) and `policy-015` better twice (0.00 to 0.59).
* **The repairs did not cause the miss.** Without the 24 for length, the score is lower, as the next section shows.

### If a long explanation had not cost the cut

This is for `v1-e09-t62`, which will have code shorten a long explanation and keep the cut. It is worked out from the saved answers, with no new recording, and changes no verdict.

* **16 of the 24 length-only repairs moved the cut.** 10 of the 16 scored higher after the repair, 5 lower, and 1 the same. The other 8 gave the same cut again.
* **The 24 explanations ran from 1,012 to 1,332 characters.** Their repairs cost $0.72 of the $2.32.
* **5 of the 24 have a second fault that the length hid.** The explanation also copies the article's words, which is refused on its own, whether the whole text is checked or its first 1,000 characters: `pf-008` and `pf-024` in sample 1, and `pf-022`,
  `pf-024` and `policy-015` in sample 3. Shortening alone would keep 19 cuts, not 24.

| | As recorded | All 24 first answers kept | The 19 that shortening alone would keep |
|---|---|---|---|
| All 20 cards, F1 (today 0.538) | 0.592 | 0.570 | 0.572 |
| In each sample | 0.592/0.629/0.555 | 0.551/0.624/0.534 | 0.541/0.624/0.552 |
| The 12 one-passage cards, F1 | 0.621 | 0.579 | 0.595 |
| The 8 joined cards, F1 | 0.548 | 0.556 | 0.538 |
| Those 8: text outside the coach's cards, characters | 10,296 | 15,709 | 15,621 |
| Those 8: the coach's underlining inside | 0.697 | 0.704 | 0.704 |
| Cuts of the 12 with under half of the underlining | 4 | 5 | 5 |
| Conditions that hold | 2, 4, 7 on average, 8, 9 | 8, 9 | 8, 9 |

**So keeping the first cut would have saved money and not raised the score.** On these answers F1 is about 0.02 lower. That comes from a few cards: `policy-015` was first cut in the wrong place twice
and the repair put it right, while `pf-024` was cut better before the repair every time. It is too few cards to say that a repair helps in general.

### Questions on the third arm

All three were answered on 2026-12-26 as recommended ([the rulings](#rulings)).

1. **Is the pass rule approved as committed?** I recommend yes, with LD reported and not judged.
2. **Is a cap of $2.00 a sample approved, below the guard's worst case of $12.39?** I recommend yes.
3. **Is it recorded now, or after `v1-e09-t19` settles the answers paragraph?** I recommend now. It costs about $1.50 and shows whether Sonnet 4.6 can follow a card type at all, and
   that change does not touch the 12 dev cards of other types.

## What is off by default

**No profile, routing file, default or pin uses the trim, `card.extend` or `card.select` 1.4.0 differently from dev at `ddb69bf`.** Against dev, this branch changes no file under `config/` but
`promoted.yaml`, where `card.trim` joins `card.extend` on the list of prompts no production call may send. Both containers build their cutter without either step.

| What it shows | Test |
|---|---|
| A cutter not told to look again does not | `test_a_cutter_not_told_to_takes_no_second_look_and_answers_as_before`, in `test_second_look.py` |
| A cutter not told to trim does not | `test_a_cut_of_one_passage_and_a_cutter_not_told_to_ask_nothing_more`, in `test_cut_trim.py` |
| Neither prompt is pinned | `test_the_committed_list_is_the_two_steps_an_evaluation_records`, in `test_promotion_manifest.py` |
| Production selects with 1.1.0 | `test_the_promotion_manifest_still_pins_card_select_at_1_1_0_with_the_cut_s_default`, in `test_card_select_version_setting.py` |
| No typed version is on in prod or test, and prod refuses one | `test_prod_and_test_profiles_leave_the_card_select_typed_version_unset` and `test_prod_refuses_a_card_select_typed_version_and_names_it_both_ways`, in `test_card_select_typed_version_setting.py` |

* **The wiring is covered too.** I switched each step on in the command line's container, in the cut worker's container and in the cutter's own defaults, six changes in all.
  Tests failed for every one, among them `test_a_web_cut_leaves_nothing_out_between_its_passages` and `test_a_cut_jobs_document_holds_the_card_its_manifest_names` for the worker.
* **Dev's own profile already uses 1.4.0, on Sonnet 5.5, for a cut whose type is known.** That is `v1-e09-t17`'s setting. This branch does not touch it.

**No card text was added.** A program compared every line this branch adds, and every commit message, with the articles and case files of all 31 golden cases. No run of eight words is shared with any of them, held-out or dev.
At five words, held-out still has none. Dev has two, and both are runs of digits in invented counts. The program found a run planted to test it. The new reports hold ids, counts and scores of dev cards only.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `one-passage-selection-that-passes-on-pr` | Done, as a recorded miss | The gate fix is built. The trim and the second look are built, off, with their words locked and their rules committed. The second look and `card.select` 1.4.0 were each recorded on dev against a rule committed first, and both missed. The trim was not recorded, by the PM's ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and a ruling before anything is built | PASS | [The proposal](#the-proposal), [the addendum](#addendum-the-cuts-that-are-too-short) and [the rulings](#rulings). Each step was built after its ruling |
| ac2: a new step, tests shown failing first; no released version changed; no cut refused or shortened for its length; one unbroken passage | PASS | `test_cut_trim.py`: 11 of 24 cases failed against a skeleton that trimmed nothing. `test_labelled_second_look.py`: 14 of 28 failed against one with no stop, no limit and no check of what it is asked about, and 5 of 31 against the narrower label rule the PM then widened. All pass now. `prompts.lock.json` gains `card.trim` 1.0.0 and `card.extend` 2.0.0 and changes no entry. No pin moves |
| ac3: the ruled arms recorded on Sonnet 4.6 and read once against a rule committed first, with both misses recorded as read | PASS | [The second look](#the-second-looks-result-on-dev) misses conditions 1, 3, 4 and 6. [`card.select` 1.4.0](#the-third-arms-result-on-dev) misses 1, 3, 5, 6 and the one-sample part of 7. Each worst case was worked out before its cap. The trim is not recorded, by the PM's ruling |
| ac5: the gate refuses a pinned card prompt its class's named report did not measure, and today's manifest gets the same verdict | PASS | The `test_compare_evals*` files, with the cases for this shown failing first. The gate's verdict against `origin/main` is unchanged, a pass |
| ac6: the second look off, with its result and its backwards ranges counted; the joined and the short cards apart for 1.4.0; why held-out was not opened | PASS | [The second look's result](#the-second-looks-result-on-dev) has 2 of 36 looks with a backwards range, unfixed. [1.4.0's result](#the-third-arms-result-on-dev) reads the 12 short and the 8 joined cards apart. **For `v1-e42-t11`: neither fault is mended.** Held-out was not opened, because it is used only after a pass on dev |
| ac4: the PM's and the coach's decision, dated, and the pins moved together if a selection passed | PASS | [The rulings](#rulings). On 2026-12-26 the coach chose to let students' web cuts use a newer model outside Amazon once one passes the gate, and approved the data-use policy's version 1.27. The PM closed this task as a recorded miss the same day. No selection passed, so no pin moves, and `v1-e09-t63` takes the goal over |
| Node: `uv run pytest tests/evals/card_spans -k "select or selection"` | PASS | The whole folder was run, 818 passed, and again in the closing affected set |

**Checks run on 2026-12-25:**

| Check | Result |
|---|---|
| The three `test_compare_evals*` files | 216 passed |
| `debate_core`'s card, selection and model tests | 1,469 passed |
| `ruff check`, `ruff format --check`, `lint-imports`, `check_thin_handlers.py` | Pass |
| `pyright`, whole project | 0 errors |
| `validate_specs.py` | OK: 809 files, 744 tasks |
| `compare_evals.py gate` against `origin/main`, after the gate fix | Pass: card selection's promoted state is unchanged |

**After the prompt's release, the same day's ruling:**

| Check | Result |
|---|---|
| `tests/evals/card_spans`, `debate_core`'s model tests, `test_cut_trim.py` and two of the `test_compare_evals*` files | 1,860 passed in 22 s |
| The manifest's test, with the prompt locked and not yet listed | Failed as it should, then passed once listed |
| `lock_prompts.py --check`, `ruff`, `lint-imports`, `pyright` on the whole project | Pass |

**After the second look was built, 2026-12-26, on dev at `9dc5c3f`:**

| Check | Result |
|---|---|
| `tests/evals/card_spans`, the three `test_compare_evals*` files, and `debate_core`'s card, selection, cut and model tests | 2,502 passed in 45 s, on a busy machine |
| `ruff check`, `ruff format --check`, `lint-imports` (24 contracts), `check_thin_handlers.py`, `lock_prompts.py --check` | Pass |
| `pyright`, whole project | 0 errors |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | Pass; 813 files, 748 tasks |
| `compare_evals.py gate` against `origin/main` | Pass |
| Both recording commands, offline on the real saved cuts with a stand-in for the model | Exit 0, and each replay reads back what was recorded |

**After the rule for the third arm, 2026-12-26:**

| Check | Result |
|---|---|
| The new recording test, before the code | Failed as it should: `--cuts-only` was refused with no second step |
| `tests/evals/card_spans` and the three `test_compare_evals*` files | 1,034 passed in 61 s |
| `ruff check`, `ruff format --check`, `lint-imports`, `check_thin_handlers.py`, `lock_prompts.py --check`, `check_links.py`, `check_command_blocks.py` | Pass |
| `pyright`, whole project | 0 errors |
| `validate_specs.py` | OK: 813 files, 748 tasks |
| `compare_evals.py gate` against `origin/main` | Pass |
| The new command, offline on the real dev cards with a stand-in for the model | Exit 0 for all three samples, and each replay reads back what was recorded |

**The closing checks, 2026-12-26.** The tests ran on dev at `81c202c`. The later sync to `c9234c2` brought specs only, so after it I ran the spec tests, 1.4.0's rule tests and the checks below again:

| Check | Result |
|---|---|
| The affected set, once, with `--slow`: 390 of 931 test files | 12,593 passed and 2 failed as expected, in 7 min 31 s; the slow tests, 12 passed in 25 s |
| `ruff check`, `ruff format --check`, `lint-imports` (24 contracts), `check_thin_handlers.py`, `lock_prompts.py --check` | Pass |
| `pyright`, whole project | 0 errors |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | Pass |
| `compare_evals.py gate` against `origin/main` | Pass |

**After joining the two runs, 2026-12-26, on dev at `ddb69bf`:**

| Check | Result |
|---|---|
| The affected set, once, with `--slow`: 392 of 933 test files | 12,710 passed and 2 failed as expected, in 4 min 10 s; the slow tests, 12 passed in 23 s |
| `pyright`, whole project | 0 errors |
| `ruff check`, `ruff format --check`, `lint-imports` (24 contracts), `check_thin_handlers.py`, `lock_prompts.py --check`, `check_links.py`, `check_command_blocks.py` | Pass |
| `validate_specs.py` | OK: 818 files, 753 tasks |
| `compare_evals.py gate` against `origin/main` | Pass |
| `typed_selection_rule.py` on the three committed reports | The same table as before the sync |

**Left to the pull request's CI:** `tests/smoke` and the command line's `bucket_mode` tests. This task changed no file in either.

**Planted breaks:** 11 in the gate, 12 in the trim and 8 in its evaluation, 31 in all. The tests caught 29 at first. The two they missed (a typed pin's
report beside a new step, and a broken cut left uncounted) each have a test now, and both are caught. The second look, its evaluation and its rule had 19 more.
The tests caught 18 of them at first. The miss was a coach's passage that runs past `ld-016`'s new end, and it has a test now.
The widened label rule and its counts had 9 more, all caught. The cuts-only run of a selection and its rule had 10 more, all caught.
Joining that run with `v1-e09-t19`'s had 5 more, all caught.

## Files changed

* **The gate:** `scripts/compare_evals.py`, its two test files, and `docs/runbooks/prompt-promotion.md`.
* **The trim, switched off:** `evidence/cut_trim.py` (new), `evidence/selection_contract.py`, `evidence/selection_guard.py` (one comment),
  `application/card_selection.py`, `application/card_service.py`, `application/card_types.py`, and `prompts/card/trim.md`
  with its entries in `prompts/prompts.lock.json` and on `evaluation_only` in `config/promoted.yaml`.
* **The second look, switched off:** `evidence/cut_extension.py`, and the same `selection_contract.py` and `card_selection.py`, with `prompts/card/extend@2.0.0.md`
  and its lock entry.
* **Its evaluation:** `scripts/run_card_span_eval.py` (`--from-coachs-cuts`), `second_look.py`, `second_look_rule.py` (one name), `short_cut_rule.py` (new) and
  `cuts_reports.py` (new, the report reading both rules share, moved out of `trim_rule.py`) in `tests/evals/card_spans`.
* **The third arm:** `typed_selection_rule.py` (new) in `tests/evals/card_spans`, with the three samples' reports in `baselines/card_spans/typed_selection`. Its cuts are now made by `v1-e09-t19`'s `select_cuts.py`.
* **The trim's evaluation:** `scripts/run_card_span_eval.py` (`--trim-version`), and `runner.py`, `report.py`, `second_look.py` and `trim_rule.py` (new)
  in `tests/evals/card_spans`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 68 (8 for the gate, 11 for the trim, 13 for its evaluation and rule, 12 for the second look, 17 for its evaluation and rule, 7 for the third arm: 6 for its rule and 1 in `test_select_cuts_recording.py`) | 0, and 1 case: `--cuts-only` with no second step is no longer refused | About 8 |

More than 25, because the gate decides what production may send, the two steps decide what evidence text a card quotes, and a pass rule cannot be
corrected after a recording.

## Deviations from the spec

None left open. The PM's batch `2026-12-26f` added the third arm to the spec and ended the caps of the first two steps. The acceptance criteria are read as that batch words them.

**The third arm's three reports can no longer be written again in their own format.** `v1-e09-t19` made `--cuts-only` work with no second step at the same time, in its own report format, and
the PM kept that one alone. The saved answers still replay in it: I replayed all three samples, and every count of every cut and every cost is the same as in the committed reports. Such a replay needs a new
`--detail` folder, because against the recording's own it is refused as another report. The new format does not say how many passages an answer named. `typed_selection_rule.py` still reads the three committed
reports and prints the same table.

**How the two were joined.** "A selection alone" now means neither `--extend-version` nor `--trim-version`. A trim or a look with `--cuts-only` keeps this task's path, and `--only-card` is refused with
either. Git merged two lines without a conflict that would have been wrong: a trim's cuts would have gone to `v1-e09-t19`'s run, and that run would have been given an option it does not take. Both are
fixed, and a test fails for each. Two checks moved to `test_select_cuts_recording.py`: that each card's type is sent, and that an answer of two passages is counted as one run.

**Synced five times on 2026-12-26.** The third and fourth, to `81c202c` and `c9234c2`, had no conflict. The fifth, to `ddb69bf`, brought `v1-e09-t19` and is the one described above. The first sync, to `42d6e46`, was the one the PM asked for. Dev then gained the PM's update of this spec and `v1-e09-t45`, which changes
the script the recordings run, so I synced again to `9dc5c3f`. Three files conflicted, each because both tasks added an option in the same place, and both options are kept.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

* **Held-out cards:** only committed scores and counts were used. The replay loaded the 20 dev cards alone, with the network blocked.
* **The analysis scripts are not committed.** The trim's pass rule is, and it gives the proposal's figures for today's cuts: F1 0.538, LD 0.713,
  28,748 characters outside and 0.869 inside.
* **"Up by at least 0.03" is read from the unrounded score,** so the trim needs 0.5683, not 0.5680.
* **An answer cut off at the token limit gets the one repair any unusable answer gets.** The cut stays whole when that fails too. The two are counted
  together.
* **Beside a typed `card.select` pin, both named reports must record a pinned step.** Production has no typed pin today. If `v1-e09-t45` brings one,
  its cuts are not trimmed, so the gate would refuse the pair until someone rules on it. I chose the refusal over letting an unmeasured step pass.
* **The two steps cannot run together.** A cutter given both is refused, because nothing has measured the two together.
* **The answers about the coach's own cuts reuse sample 1's folder,** so `ld-013`, where the two cuts are the same, is not paid for twice.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None. The three dev samples of `card.select` 1.4.0 were recorded on 2026-12-26 for $2.3170, and the answers are in `~/.debate-intelligence/t56-typed-selection`. The three dev samples of the second look were recorded on 2026-12-26 for $0.8452 ($0.2788, $0.2834 and $0.2829), under a cap of $2.05 each. The answers are in
`~/.debate-intelligence/t56-second-look`. The coach's own 20 cuts are not recorded, because the conditions before them did not hold.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **A long explanation costs a second call and often moves the cut.** `v1-e09-t62` has code shorten it.
  [What it needs](#if-a-long-explanation-had-not-cost-the-cut) is above: 19 of the 24 are faulty in length alone.
* **The second look misreads a range written backwards, and this is not fixed.** 2 of its 36 looks have one, both on `pf-011`, with three such ranges: two labelled "setup" and one "argument".
  It is fixed, with a failing test first, only if the step is used again.
* **`v1-e09-t63` takes the goal over,** with a newer model. The trim's dev samples were not recorded, and nothing here waits for them.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Reviewed at `4220ac8`. Accepted as complete and closed as a recorded miss, by the PM's ruling of 2026-12-26. That replaces this report's PARTIAL and its InProgress status, and the session corrects both before the pull request.

* **Nothing changes for any cut.** Neither container passes a trim or an extend version to its cutter, and neither container is in the diff. Under `config/` only the `evaluation_only` list moves. `card.trim` 1.0.0 and `card.extend` 2.0.0 are locked, listed there and pinned nowhere.
* **The verdicts follow from the committed reports.** I ran both rules again. The second look misses conditions 1, 3, 4 and 6. `card.select` 1.4.0 on Sonnet 4.6 misses 1, 3, 5, 6 and the one-sample part of 7, with F1 0.538 to 0.592 where 0.628 was needed.
* **1.4.0's rule was fixed first.** It was committed at 01:26 and the go is recorded at 01:34. `typed_selection_rule.py` is the same file in `cd4ddfd` and today.
* **Not checked by me:** the split of the 27 repairs into 24 and 3, the 16 that moved the cut, the 19, and the table of first answers kept. They come from saved answers on the operator's Mac. The committed reports do confirm 27 repairs, $2.3170 and a repair on each of the five cards named as copying the article.
* **The gate fix is sound.** A pinned step of the card class that a named report did not measure is refused, and today's manifest still passes against `main`.
* **No card text** is in the diff or the commit messages.
* **Criterion 4 is answered.** On 2026-12-26 the coach chose to let students' web cuts use a newer model outside Amazon once one passes the gate, and approved the data-use policy's version 1.27 the same day. `v1-e09-t63` takes the goal over. Neither fault is mended on prod's model.
* **Before the pull request:** `v1-e09-t19` is on dev and also made `--cuts-only` work with no second step, in its own report format. The two are joined in the sync, and the PM reads that change before the pull request opens.
