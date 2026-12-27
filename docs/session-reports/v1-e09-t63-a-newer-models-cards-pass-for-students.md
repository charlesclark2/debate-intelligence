# Session report: v1-e09-t63-a-newer-models-cards-pass-for-students

| | |
|---|---|
| Task | `v1-e09-t63-a-newer-models-cards-pass-for-students` — A newer model's cuts and underlining pass the promotion gate, for students and for the coach in prod |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t63-a-newer-models-cards-pass-for-students.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t63-a-newer-models-cards-pass-for-students.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t63-a-newer-models-cards-pass-for-students` |
| Session status | PARTIAL: the PM has ruled and the rule is committed; the dev replay comes next |

## Summary

This is the proposal only. No code was changed, nothing was recorded or replayed, and no model was called.

* **On figures already published, the lead state would miss the rule on dev.** Its cuts are clearly better than prod's (selection F1 0.746 against 0.657 on dev), but its LD cards
  are underlined too little. With prod's own held-out LD figures put beside its dev figures, LD underline recall comes to 0.521, where the gate's floor is 0.53.
* **I recommend committing the rule as written and reading the free replay against it.** If it misses, as I expect, the try ends on dev for $0 and the held-out look stays unused.
* **The gate does ask for two reports,** one for typed cuts and one for untyped. The best untyped version, `card.select` 1.2.0, only equals prod on the cards with saved
  answers (F1 0.558 against 0.558). I recommend leaving untyped cuts on prod's present state, which needs a small routing task first.
* **The gate has a fault to fix before any pin.** With `card.mark_again` pinned, a correct report of this candidate is refused.
* **Expected cost if dev passes:** $0.92 if untyped cuts stay as they are, or $4.93 if they move too. The caps add up to $1.60 and $8.90.

## The PM's rulings, 2026-12-26

1. **The pass rule is committed as written,** though known figures say it misses. No limit moves. Sample 4 stays the sample for the gate, and "halved" stays 5 to 2.
2. **Untyped cuts stay on prod's present state.** The candidate is the typed half alone. The task that keeps typed and untyped cuts apart is filed, Blocked until a candidate passes on dev.
3. **If dev misses, the try ends.** Held-out stays unused, and the next candidate gets that look under a rule of its own, committed first. No changed rule or label is proposed from these figures.
4. **Prod's noise is not recorded.**
5. **A tangential card stays a card for this try.** A new `card.select` version from `v1-e09-t70` goes through the gate later by itself.
6. **The gate's fault with `card.mark_again` goes to `v1-e09-t68`,** in its first part. `scripts/compare_evals.py` is left alone here.

## The rule, committed before the replay

* **The candidate:** typed cuts alone, as in the "Typed cuts" column of section 1.
* **The conditions, their limits and the two card groups** are the numbered table in section 3. All twelve must hold.
* **What a miss means:** one condition missed ends the try. Held-out is not recorded, nothing is pinned, and the same state is not tried there again.
* **Condition 4 is a forecast of the gate and not the gate.** Prod's own held-out figures stand in for the candidate's, which nobody has recorded.
* **The reader** is `tests/evals/card_spans/newer_model_rule.py`. It prints each condition, its limit, its figure and whether it holds, and refuses a report of any other state. It reads dev rows only.

**The reader on made-up figures.** A set that meets every limit exactly passes. Each set below changes one figure, and only the condition named fails:

| Condition | Made-up figure that fails it |
|---|---|
| 1, unsupported text | 1 card |
| 2, refusals | 1 card |
| 3, underline recall | 0.520 to 0.499 |
| 4, floors: 12 sets, each event and measure, on the average and in sample 4 | the floor less 0.001 |
| 5, all 27, F1 | 0.650 to 0.739 |
| 6, too short, F1 | 0.600 to 0.699 |
| 7, too short, under half | 3 cards |
| 8, too long, F1 | 0.700 to 0.679 |
| 9, too long, characters outside | 20,000 to 10,001 |
| 10, too long, inside | 0.850 to 0.799 |
| 11, right today, on average | -0.051 |
| 11, right today, in one sample | -0.101 |
| 12, unbroken cuts | 1 that is not |

`tests/evals/card_spans/test_newer_model_rule.py` holds these sets: 40 passed in 0.83 s. It also feeds prod's own dev answers through the reader as if they were the candidate's. They give prod's published
figures on `all` to within 0.001.

## The proposal

This is the text the PM ruled on. Only section 3's table has changed since: its rows are numbered, and condition 4 says it is a forecast.

### What was known when the rule was written

* **Every dev figure of the lead state,** per card and in total, from `v1-e09-t39`'s samples 4, 5 and 6. Also `v1-e09-t58`'s statement that the second question changes only `ld-009` in
  sample 4: underline precision 0.420 to 0.528, recall 0.634 to 0.536.
* **Dev figures of every other state compared here,** from committed reports and saved dev answers.
* **Held-out figures printed in documents I was told to read:** prod's totals and events on version 3; 0.662 for the typed state on version 2's ten cards; ten-card totals of
  earlier states; and the label-change rows for `ld-007` and `pf-001` in `docs/data/golden-set-versions.md`.
* **Not opened:** any held-out card's text or answer, or prod's saved answers. Held-out pages were read by a script that printed only their sizes.

So the rule is not blind. Each limit below names its source, and none was moved to fit a figure.

### 1. The candidate

| Part | Typed cuts | Cuts with no type |
|---|---|---|
| `card.select` | 1.4.0, Sonnet 5.5, effort high | 1.2.0 on the same route, or prod's present state (question 2) |
| `card.markup` | 2.2.0, Sonnet 5.6, effort medium | As above |
| Whole-sentence step | On | On, or off with prod's present state |
| `card.mark_again` | 1.0.0, on `card.markup`'s route | As above |
| Repairs | `model.repair` 1.0.0, on the route of the call repaired | As above |
| Card types | The coach's type, given to `card.select` | None |

Both new routes use provider `anthropic_api` with 16,384 output tokens, as dev does. Sonnet 5.6 has never been asked the second question, because no saved answer needed it.

**Selection stays on Sonnet 5.5.** These are the 17 dev cards whose question did not change, scored today under version 3's labels:

| `card.select` 1.4.0 on | Samples | Selection F1 | Characters outside the coach's cards |
|---|---|---|---|
| Sonnet 5.5, high | 3 | 0.680, 0.746, 0.711 | 9,135, 9,412, 5,930 |
| Sonnet 5.6, high | 1 | 0.681 | 20,845 |
| Sonnet 5.6, medium | 1 | 0.669 | 20,680 |
| Prod, 1.1.0 on Sonnet 4.6 | 1 | 0.558 | 26,551 |

Sonnet 5.6 cuts `ld-017` correctly, which 5.5 never does, but gets nothing right on `ld-009` and `pf-033` and takes over twice the extra text. That is no gain, and choosing it would mean
paying for three new dev samples. The typed half is therefore exactly the state `v1-e09-t39` recorded plus the second question, and dev costs nothing.

### 2. The untyped half

**Confirmed in `scripts/compare_evals.py`.** Moving `card.markup`'s pin or either route marks both parts changed (`_gate`, `_typed_part`). Each part then needs its own report on split `all`,
each is compared with main's one untyped baseline, and either failing fails the check. Prod's routes are keyed by prompt and not by version, so today an untyped cut would move to the new
models even with its pin left at 1.1.0.

**If untyped cuts move, the version is `card.select` 1.2.0.** With no type, 1.4.0 sends the same words as 1.2.0. Dev already runs it, and it needs no `--no-card-types` report. 1.1.0
names several separate passages on about half its cards on the newer models.

* **Saved:** three samples of 1.2.0 on Sonnet 5.5 at high for the 17 unchanged dev cards. I checked that their request keys match today's.
* **To record on dev:** 10 selections a sample, then the underlining of all 27 cards. `card.markup` 2.2.0 has never underlined a 1.2.0 cut. About $3.09 for three samples.
* **To record on held-out:** all 13 cards, about $0.92.
* **What the saved answers already say:** F1 0.572, 0.473 and 0.630, a mean of 0.558, the same as prod's. On the four LD cards among them it averages 0.602, where prod has 0.776.

**A way with no untyped recording (my recommendation).** Untyped cuts keep prod's whole present state, and only typed cuts get the new one. The gate stays as strict: a state that changed needs
its own report, and one that did not is already main's baseline.

* **It needs code first,** in its own task before `v1-e42-t13`: routes, the `card.markup` pin, the second question and the whole-sentence setting would each be held for typed and untyped cuts
  apart, in the routing file, the manifest, the selector and the gate.
* **Students lose nothing.** `v1-e42-t11`'s worker refuses a job with no type.
* **The coach's untyped prod cuts keep today's faults.** Giving a type gets the new state.

**A miss on one half is a miss for the candidate.** This is fixed now, before anyone knows which half it might be. Nothing is pinned, the other half is not promoted alone, and neither is recorded
on held-out again. If both halves are recorded, both recordings finish before either score is read.

### 3. The pass rule on dev

Read once, on the mean of the three replays with the second question on, unless a row says otherwise. The baseline is prod's sample 1. **Sample 4, the lowest number, joins the held-out
answers in the report for the gate,** whatever the three show. It is also the weakest of the three.

Cards are grouped by prod's larger error in sample 1, text outside the coach's card or coach's text missed:

* **Too long today (9):** `ld-003`, `ld-009`, `ld-017`, `pf-011`, `pf-026`, `pf-027`, `pf-033`, `policy-003`, `policy-021`.
* **Too short today (18):** the other dev cards.

"Inside" is the share of the coach's underlined text that the cut contains.

| | Condition | Source of the limit | Known figure | Expected |
|---|---|---|---|---|
| 1 | No text that is not in the source, in any sample | Gate | 0 | holds |
| 2 | No card refused, in any sample | Gate; t56's ninth | 0 of 81 | holds |
| 3 | Underline recall no more than 0.02 below prod's | Gate's allowance, read on dev | 0.562 against 0.518, before the second question | holds |
| 4 | Each event, with prod's own held-out figures beside it, clears its floor on `all`: on the mean, and in sample 4 | Gate's floors; a forecast of the gate, since prod's figures stand in for the candidate's | LD recall 0.521 on the mean and 0.502 in sample 4, floor 0.53; LD F1 0.696 in sample 4, floor 0.70 | **misses** |
| 5 | All 27: selection F1 up by 0.09 or more | t56's first | +0.0890 | **misses by 0.001** |
| 6 | Too short: F1 up by 0.10 or more | t56's second | +0.102 | holds |
| 7 | Too short: cards with under half inside at least halved, from 5 to 2 at most | t56's sixth, 6 to 3 | 3: `ld-020`, `ld-021`, `pf-010` | **misses** |
| 8 | Too long: F1 down by no more than 0.02 | t56's third, the gate's allowance | +0.063 | holds |
| 9 | Too long: text outside at least halved | t56's fourth | 26,589 to 6,612 characters | holds |
| 10 | Too long: inside down by no more than 0.05 | t56's fifth | 0.850 to 0.886 | holds |
| 11 | Cards right today (F1 0.90 or more): none down by over 0.05 on average, or 0.10 in one sample | t56's seventh | `ld-017` 0.999 to 0.161; `pf-024`, `policy-019` and `ld-009` also fall too far | **misses** |
| 12 | Every cut is one unbroken run of whole paragraphs | t56's eighth; the code does this | holds | holds |

* **The LD floor is the one that decides.** It is the gate's own arithmetic. For sample 4 to clear it, the four held-out LD cards would need underline recall of 0.807, where prod has 0.711.
  Policy and PF clear their floors easily.
* **Two rows needed a choice from me.** t56 allowed 3 of 12 cards under half; as a proportion that would allow 4 of 18, and the candidate would hold. I kept "halved", the stricter
  reading. t56's own groups cannot be rebuilt for the new cards without opening prod's folder, so I grouped them from prod's committed counts.
* **The fault behind the miss is short LD cuts:** `ld-017`, `ld-020` and `ld-021`. That is work for `v1-e09-t61` (selection) and `v1-e09-t54` (underlining).

**The untyped half, if it moves,** must have no invented text, no refusal, F1 and underline recall no more than 0.02 below prod's, and the same event floors, on the mean and in its own
lowest-numbered sample. It is not asked to beat prod, since its purpose is to do no harm.

### 4. Prod's own noise

**Price:** the ten held-out cards with one answer cost about $0.84 a sample on Sonnet 4.6, so two samples, which give each card three answers, are about $1.68.

**The reading, fixed before any recording.** Each new sample's ten cards replace sample 1's, and the 13-card means are compared with sample 1's:

| Result | What it means for the threshold |
|---|---|
| Both samples within 2 points on both measures | The threshold stands. Chance is not a likely reason for a later miss. |
| Either sample more than 2 points below | The threshold stands for this try, and a miss still ends it. The PM may file a rule for later tries, such as a baseline averaged over samples. |
| Either sample more than 2 points above | Sample 1 is a low draw, so passing is easier than it looks. The baseline still stands. |

**I recommend not recording it now.** No result changes this try, and prod's sample 3 has already shown a 2.5-point miss with three cards asked again.

**The held-out look is worth taking without it, once dev passes.** A pass stays a pass, and a miss ends the try either way. The risk is real: from the spread of the candidate's three
dev samples, a state truly equal to the baseline would fall more than 2 points by chance about 28% of the time on F1 and 25% on recall. This is a rough estimate from three samples. A state needs a real
margin to pass reliably.

### 5. The recording plan

| Order | Recording | Cards and samples | Expected | Dearest call, guard's worst case | Cap | Decides | If it fails |
|---|---|---|---|---|---|---|---|
| 1 | Typed dev, replayed with the second question on (session, offline) | 27 × 3 | $0 | none | none | The typed rule | Everything below is skipped |
| 2 | Untyped dev cuts, only if untyped cuts move | 10 asked and 17 reused, × 3 | $0.66 | $0.29 | $0.60 a sample | Untyped refusals and F1 | 3, 4 and 5 are skipped |
| 3 | Untyped dev underlining, only if untyped cuts move | 27 × 3 | $2.43 | $0.25 | $1.30 a sample | The rest of the untyped rule | 4 and 5 are skipped |
| 4 | Typed held-out, once | 13 × 1 | $0.92 | $0.47, `pf-014`'s repair | $1.60 | The gate | The try ends |
| 5 | Untyped held-out, once, only if untyped cuts move | 13 × 1 | $0.92 | $0.47 | $1.60 | The gate | The try ends |

* **Total expected:** $0.92 with untyped cuts left as they are, $4.93 with them moved. The caps add up to $1.60 and $8.90. Prod's noise would add $1.68. If step 1 misses, the total is $0.
* **Removed because they would change nothing:** new typed dev samples, Sonnet 5.6 for selection, and prod's noise.
* **How held-out was priced:** a line fitted to dev's cost against page size gives $0.83. I raised it by 11%, the amount the same method falls short of prod's known total.
* **A cap is a hard stop.** It covers the expected spend plus the dearest call, with room for a repair and a second question.

### 6. When `card.select` says the evidence does not answer the need

The model already labels each cut direct, partial or tangential. The typed candidate called 0 of its 81 dev cuts tangential. Prod called none
of its 81 either. In older samples 1.4.0 called 2 of 60 tangential, both `pf-022` before its question was reworded, and 1.2.0 called 1 of 100.

| The PM's ruling on `v1-e09-t70`'s part 2 | What changes here |
|---|---|
| Code drops a tangential card | Dev reads the same. Held-out is scored with the rule on, and one dropped card fails the gate, since prod refuses none. The rule must be built before held-out. |
| A new `card.select` version, in this candidate | The saved dev samples no longer count. Three typed dev samples are recorded again, about $4.13, and any untyped half too. |
| A new `card.select` version, after this candidate | Nothing changes. The new version goes through the gate by itself later. |
| A tangential card stays a card | Nothing changes. |

### 7. `pf-001`, the only held-out answers card

**If it is refused, the gate fails.** Refused cards on `all` would rise from 0 to 1, and the card would score 0. Once `v1-e09-t65` lands, the answers type would also count as unmeasured, because a
refused card is not scored. No label clears either. The recording is not repeated in the hope of an answer.

### 8. What could change the state after it passes

* **`v1-e09-t54` and `v1-e09-t61`** make new versions of `card.markup` and `card.select`. Each goes through the gate by itself, and this report stays valid for the state it names.
* **`v1-e09-t68`** pins the second question for prod's present state. If it reaches main first, its report becomes the baseline, and dev must be read against that before held-out.
* **`v1-e09-t73`** adds a question about passages far apart. No typed dev cut has any, but some untyped ones do, so an untyped half would need its answer first.
* **`v1-e09-t65`** changes the gate, and `v1-e09-t51` the golden set. **No new golden set version may reach dev before the pin reaches main.**
* **`v1-e09-t21`, `t53`, `t75` and `t77`** change text extraction. The golden pages are saved copies, so scores hold, but live pages may differ from what was measured.
* **The report stays valid** while the golden set, split, prompt texts, models, efforts, output limits, whole-sentence setting and tidying rules are the ones it records. The
  proof is an `--as-recorded` replay on the day of the pin.

**The gate's fault with the second question.** I called `match_problems` in memory with the report this candidate would produce:

| State given to the gate | Result |
|---|---|
| Both prompts routed on their own, no second question | matches |
| The same, with `card.mark_again` pinned | **refused:** the gate expects an answer from Sonnet 4.6 too |
| The whole class on Sonnet 5.5, `card.markup` on its own route, `card.mark_again` pinned | matches |

`card.mark_again` always goes on `card.markup`'s route, and the routing policy forbids it one of its own. The gate does not know that and expects the class's model. The fix is for `_answered_by_problems` to
read the same rule (`ASKS_AGAIN`). `v1-e09-t68` would not notice, since everything it pins is on Sonnet 4.6.

### 9. Figures for `v1-e42-t11`

* **A typed card costs $0.051 on average** over 81 dev cards, none of which needed a repair: about $0.021 to select and $0.030 to underline. The dearest cost $0.083 (`policy-003`).
* **The dearest page is `pf-014`,** 132,519 characters. Below, each call's worst case is the guard's: all its input, and 16,384 tokens of output. "Spent before" uses the highest rates saved on dev.

| `pf-014`'s calls, if every step is repaired | Spent before | This call's worst case | Together, limit $0.75 |
|---|---|---|---|
| Select | $0.00 | $0.44 | $0.44 |
| Select, repaired | $0.11 | $0.47 | $0.58 |
| Underline | $0.23 | $0.22 | $0.45 |
| Underline, repaired | $0.28 | $0.25 | $0.52 |
| Second question | $0.33 | $0.25 | $0.57 |
| Second question, repaired | $0.38 | $0.27 | $0.64 |

* **So the dearest golden card fits,** and would cost about $0.43 with every step repaired. The underlining rows assume a cut of up to about 30,000 bytes.
* **It stops fitting in two cases.** If both selection answers ran to the full 16,384 tokens, the underlining call would need $0.756 and be refused. The longest saved selection answer is 1,045 tokens.
  And one job may cut three articles: a third as long as `pf-014` would need $0.77.
* **The longest page whose first call fits** is about 293,000 bytes on Sonnet 5.5, against 168,000 on Sonnet 4.6.
* **Not included:** the job's search calls. `v1-e42-t11` should add them.

### 10. The operator's blocks, in draft

**None of these is to be run yet.** Each waits for its own go, and they are pasted one at a time. The three on newer models need the Claude key in `~/.debate-research/dev.env`. The held-out blocks
write their output to a file, so no score is seen before the recording is complete.

**Untyped dev, only if question 2 is ruled that way.** Cuts first, about $0.66, cap $0.60 a sample:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t63-a-newer-models-cards-pass-for-students
T=${HOME}/.debate-intelligence/t63-newer-model
S=${HOME}/.debate-intelligence/t17-type-guidance-synced
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ -e ${T}/untyped-cuts ]; then echo "STOP: ${T}/untyped-cuts exists; nothing was run"; else DONE=0; for N in 1 2 3; do R=${T}/untyped-cuts/reused-${N}; mkdir -p ${R}/complex_reasoning && cp -R ${S}/baseline-sample-${N}/cassettes/complex_reasoning/card.select ${R}/complex_reasoning/ && uv run --frozen scripts/run_card_span_eval.py --model-mode record --max-cost 0.60 --split dev --sample ${N} --select-version 1.2.0 --cuts-only --routing-file config/model_routing.dev.yaml --reuse ${R} --cassettes ${T}/untyped-cuts/sample-${N}/cassettes --detail ${T}/detail && DONE=${N} || { echo "STOP: sample ${N} failed; no later sample was run"; break; }; done; if [ ${DONE} = 3 ]; then echo "SUCCESS: three samples of untyped dev cuts are recorded"; fi; fi
```

It worked if the last line is `SUCCESS: three samples of untyped dev cuts are recorded`.

**Untyped dev, underlining,** about $2.43, cap $1.30 a sample:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t63-a-newer-models-cards-pass-for-students
T=${HOME}/.debate-intelligence/t63-newer-model
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ -e ${T}/untyped-dev ]; then echo "STOP: ${T}/untyped-dev exists; nothing was run"; else DONE=0; for N in 1 2 3; do if uv run --frozen scripts/run_card_span_eval.py --model-mode record --max-cost 1.30 --split dev --sample ${N} --select-version 1.2.0 --markup-version 2.2.0 --mark-again-version 1.0.0 --whole-sentences --routing-file config/model_routing.dev.yaml --reuse ${T}/untyped-cuts/sample-${N}/cassettes --cassettes ${T}/untyped-dev/sample-${N}/cassettes --detail ${T}/detail; then DONE=${N}; else echo "STOP: sample ${N} failed; no later sample was run"; break; fi; done; if [ ${DONE} = 3 ]; then echo "SUCCESS: three samples of untyped dev cards are recorded"; fi; fi
```

It worked if the last line is `SUCCESS: three samples of untyped dev cards are recorded`.

**Typed held-out, once,** about $0.92, cap $1.60. Dev's answers are reused, so only the 13 held-out cards are asked:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t63-a-newer-models-cards-pass-for-students
T=${HOME}/.debate-intelligence/t63-newer-model
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ -e ${T}/typed-all ]; then echo "STOP: ${T}/typed-all exists; nothing was run"; else mkdir -p ${T}/typed-all && if uv run --frozen scripts/run_card_span_eval.py --model-mode record --max-cost 1.60 --split all --sample 4 --select-version 1.4.0 --markup-version 2.2.0 --mark-again-version 1.0.0 --whole-sentences --routing-file config/model_routing.dev.yaml --reuse ${HOME}/.debate-intelligence/t39-golden-3/dev-state/sample-4/cassettes --cassettes ${T}/typed-all/cassettes --detail ${T}/detail > ${T}/typed-all/output.txt 2>&1; then echo "SUCCESS: typed held-out is recorded"; else echo "STOP: the recording failed; do not run it again, and do not open its output"; fi; fi
```

It worked if the last line is `SUCCESS: typed held-out is recorded`.

**Untyped held-out, once, only if question 2 is ruled that way,** straight after the typed one and before any score is read. About $0.92, cap $1.60:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t63-a-newer-models-cards-pass-for-students
T=${HOME}/.debate-intelligence/t63-newer-model
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ -e ${T}/untyped-all ]; then echo "STOP: ${T}/untyped-all exists; nothing was run"; else mkdir -p ${T}/untyped-all && if uv run --frozen scripts/run_card_span_eval.py --model-mode record --max-cost 1.60 --split all --sample 1 --select-version 1.2.0 --markup-version 2.2.0 --mark-again-version 1.0.0 --whole-sentences --routing-file config/model_routing.dev.yaml --reuse ${T}/untyped-dev/sample-1/cassettes --cassettes ${T}/untyped-all/cassettes --detail ${T}/detail > ${T}/untyped-all/output.txt 2>&1; then echo "SUCCESS: untyped held-out is recorded"; else echo "STOP: the recording failed; do not run it again, and do not open its output"; fi; fi
```

It worked if the last line is `SUCCESS: untyped held-out is recorded`.

**Prod's noise, only if the PM wants it.** About $1.68 on Bedrock, cap $1.90 a sample:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t63-a-newer-models-cards-pass-for-students
T=${HOME}/.debate-intelligence/t63-newer-model/prod-noise
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ -e ${T} ]; then echo "STOP: ${T} exists; nothing was run"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session; run aws sso login --sso-session debate, then this again"; else DONE=0; for N in 2 3; do if uv run --frozen scripts/run_card_span_eval.py --model-mode record --max-cost 1.90 --split held-out --sample ${N} --select-version 1.1.0 --markup-version 2.0.0 --routing-file config/model_routing.prod.yaml --only-card ld-007 --only-card ld-015 --only-card ld-019 --only-card pf-001 --only-card pf-003 --only-card pf-014 --only-card pf-021 --only-card pf-035 --only-card policy-002 --only-card policy-005 --cassettes ${T}/sample-${N}/cassettes --detail ${T}/detail; then DONE=${N}; else echo "STOP: sample ${N} failed; no later sample was run"; break; fi; done; if [ ${DONE} = 3 ]; then echo "SUCCESS: two more samples of prod on ten held-out cards are recorded"; fi; fi
```

It worked if the last line is `SUCCESS: two more samples of prod on ten held-out cards are recorded`.

### Questions for the PM

1. **Is the pass rule in section 3 committed as written, though known figures say the lead state misses it?** I recommend yes. The LD floor is the gate's own, so softer conditions elsewhere would
   not change the outcome. On your word I run the free replay and read it once.
2. **Do untyped cuts move to the newer models, or stay on prod's present state?** I recommend they stay, with a routing task filed before `v1-e42-t13`. 1.2.0 shows no gain over prod, and its miss
   would also sink the typed half. If no such task is wanted, the untyped half is 1.2.0 as priced.
3. **If dev misses, what comes next?** I recommend that the held-out look stays unused, and that `v1-e09-t61` and `v1-e09-t54` take up the short LD cuts and thin LD underlining. The next
   candidate then gets the look.
4. **Is prod's noise recorded first?** I recommend no. It costs $1.68 and no result changes this try.
5. **Part 2 of `v1-e09-t70`?** I recommend that a tangential card stays a card for this try, and that any new `card.select` version follows through the gate. The typed candidate called none of its 81
   dev cuts tangential, so dropping them gains nothing measurable and could fail the gate on one card.
6. **Who fixes the gate's check of the second question?** I recommend `v1-e09-t65`, which already changes `scripts/compare_evals.py`, with a test of the case in section 8. It must land before
   `v1-e42-t13`. Putting the whole class on Sonnet 5.5 would also pass, but it would shape prod's routes to suit a check.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-newer-models-cards-pass-for-students` | Proposal written | Waits for the PM's ruling. Nothing else is started. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before anything is recorded | NOT RUN | The proposal is above. The ruling is open. |
| ac2: dev read once against the committed rule | NOT RUN | No replay before the ruling. The figures known beforehand are listed. |
| ac3: held-out recorded once, if dev passes | NOT RUN | Needs dev to pass and the PM's go. |
| ac4: a card's cost with repairs, and the dearest card's worst case | NOT RUN | Dev's figures are in section 9. The final ones need the held-out recording, or the PM's ruling that dev's are enough. |
| Node: `uv run pytest tests/scripts -k "card_span or compare_evals"` | NOT RUN | No code was changed. |

## Files changed

* This report. The start commit also set the Goal to `InProgress`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

No test was run, because no code changed. `scripts/validate_specs.py`, `scripts/check_command_blocks.py --base origin/dev` and `scripts/check_links.py`
pass, and `zsh -n` accepts the five draft blocks. The blocks have not been run, even with stand-ins; that comes before any go.

## Deviations from the spec

* **The spec plans one report, but the gate asks for two.** Section 2 gives the two ways to meet that. The spec needs the PM's choice.
* **The spec's cost line is out of date.** It says about $0.06 a card and $5.30 for three samples of 30 cards. The lead state costs $0.051 a card, and dev is not paid for again.

## Decisions and assumptions

* **`v1-e09-t56`'s two groups were rebuilt** as "too long today" and "too short today", from prod's committed counts on all 27 dev cards.
* **The three-sample LD figures include the second question's effect on `ld-009`,** worked out from `v1-e09-t58`'s published numbers and not from a replay.

## Operator follow-ups

None now. The drafts in section 10 each wait for the PM's go.

## Follow-up work

* **`v1-e09-t65`:** the gate refuses a correct report when `card.mark_again` is pinned and `card.markup` has its own route (question 6).
* **A new task before `v1-e42-t13`,** if question 2 is ruled as recommended: typed and untyped cuts hold their routes and settings apart.
* **`v1-e42-t14`:** `config/cut_worker.toml` says the worker refuses any provider but Bedrock. That has to change before the worker can run this state.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
