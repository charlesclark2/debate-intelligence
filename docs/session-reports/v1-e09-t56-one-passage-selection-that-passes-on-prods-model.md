# Session report: v1-e09-t56-one-passage-selection-that-passes-on-prods-model

| | |
|---|---|
| Task | `v1-e09-t56-one-passage-selection-that-passes-on-prods-model` — A card is cut as one passage by a selection that passes the gate on prod's model |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t56-one-passage-selection-that-passes-on-prods-model.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t56-one-passage-selection-that-passes-on-prods-model.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t56-one-passage-selection-that-passes-on-prods-model` |
| Session status | IN PROGRESS: a proposal, waiting for the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Proposal only. No prompt, code or recording exists yet; the PM rules first.** Everything here comes from saved dev answers and
committed scores, at no cost and with no model call.

* **Record the trim, and only on joined cuts:** the ones where 1.1.0 named several passages (8 of 20 dev cards, 12 of all 30).
  Every other card stays exactly as prod cuts it today.
* **Two dev cards decide it.** Nearly all the text a trim should remove is on `pf-033` and `pf-027`. On `pf-027` the model's
  other saved answers chose the wrong half, so a pass is not the likely result.
* **A trim does nothing for a cut that is too short,** and 7 of the 20 dev cuts hold less than half of the coach's underlining.
  That needs its own answer and its own task.

[The PM's questions](#questions-for-the-pm) are at the end of the proposal.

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

### The cards that are cut too short

**A trim leaves them exactly as they are.** `ld-016` would still be 114 words where the coach cut 1,096.

* **13 of the 20 dev cuts miss some of the coach's text,** 10 of them one-passage cuts.
* **7 hold less than half of the coach's underlining:** `ld-003`, `ld-016`, `pf-008`, `pf-010`, `pf-022`, `policy-014`, `policy-015`.
* **On `pf-022` the cut is in the wrong place altogether,** so neither a trim nor a longer cut helps.
* **The coach has read three of the seven on `v1-e09-t55`'s page:** `ld-016` "not at all", because the cut is too short, and `pf-008` and `policy-015` "after light trimming".

**This needs its own answer, in its own task.** The natural one is a second look at the one-passage cuts. A perfect one would take
dev F1 from 0.538 to 0.765, or to 0.885 with a perfect trim. I would not add it here:

* It missed its rule in three arms on Sonnet 5.5 and 5.6, and has never been tried on Sonnet 4.6.
* It could spoil the held-out cards that are right today. `policy-005` is at 1.000 and can only fall.
* If both went to held-out together and failed, the trim would be lost with it.

**So the coach has one question to answer first.** With the trim alone, students get no more over-long cards but still get some that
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

None of its runs of four words is in a dev card's article or need. For held-out I would run the same count by program, as
`v1-e09-t46` did, and report only the number.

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
- elsewhere: a stretch about something else, such as another claim, other examples, background the argument does not use, or what should be done.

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

* **Only the 4 joined held-out cards can change.** Together they may lose 0.20 of F1. The other six repeat the baseline's answers.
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
| `scripts/compare_evals.py` | Today it refuses a report that records any third card prompt. If `card.trim` were pinned without a measured report, it would only name it and pass. It must require the step in the report exactly when it is pinned, at the same version and body, and count a change to it as a card change |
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

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| | | |

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

* **Held-out cards:** only committed scores and counts were used. The replay loaded the 20 dev cards alone, with the network blocked.
* **The analysis scripts are not committed.** The pass rule will be, if it is ruled in, and it must give the same figures for today's cuts.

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
