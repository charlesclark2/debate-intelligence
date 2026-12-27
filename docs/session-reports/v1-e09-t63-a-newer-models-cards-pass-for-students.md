# Session report: v1-e09-t63-a-newer-models-cards-pass-for-students

| | |
|---|---|
| Task | `v1-e09-t63-a-newer-models-cards-pass-for-students` — A newer model's cuts and underlining pass the promotion gate, for students and for the coach in prod |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t63-a-newer-models-cards-pass-for-students.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t63-a-newer-models-cards-pass-for-students.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t63-a-newer-models-cards-pass-for-students` |
| Session status | COMPLETE: the candidate misses on dev, and the try ends |

## Summary

**The newer models' typed cuts miss the rule on dev, so the try ends there.** Held-out was not recorded, nothing is pinned, and no money was spent.

* **Eight of the twelve conditions hold and four miss:** the LD floors (4), the overall F1 gain, by 0.001 (5), short cuts still under half (7), and cards that are right today (11). The known figures said the same four would.
* **The cuts are better than prod's overall:** selection F1 rises from 0.657 to 0.746, and underline recall from 0.518 to 0.561.
* **The LD floor is the miss the gate itself would see.** With prod's held-out figures standing in, LD underline recall comes to 0.521 on the average and 0.502 in sample 4, where the gate's floor is 0.53.
* **LD recall is lost about equally in the cut and in the underlining.** Three cards lose most of it in the cut (`ld-017`, `ld-020`, `ld-021`), and the other seven in the underlining.
* **The gate still has its fault with `card.mark_again`.** It is on dev after `v1-e09-t65`, and three test cases are [ready for `v1-e09-t68`](#the-gates-fault-three-cases-for-v1-e09-t68) to copy.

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

## The result on dev

`v1-e09-t39`'s samples 4, 5 and 6 were replayed with `card.mark_again` 1.0.0 on, from the `dev-state` folders alone. Every call was answered from a saved answer. The rule was committed first (`11a29eb`), then the
three reports (`c7fd4c0`), and they were read once after that.

| | Condition | Figure | Holds |
|---|---|---|---|
| 1 | No unsupported text in any sample | 0 cards | yes |
| 2 | No card refused in any sample | 0 of 81 | yes |
| 3 | Underline recall down by at most 0.02 | 0.518 to 0.561: +0.043 | yes |
| 4 | Floors on `all`, a forecast, on the average | [below](#condition-4-the-forecast-of-the-gates-floors) | **no** |
| 4 | The same in sample 4 | below | **no** |
| 5 | All 27: F1 up by 0.09 or more | 0.6566 to 0.7456: +0.0890 | **no** |
| 6 | Too short: F1 up by 0.10 or more | 0.6804 to 0.7826: +0.1022 | yes |
| 7 | Too short: at most 2 cards with under half inside | 3: `ld-020`, `ld-021`, `pf-010` | **no** |
| 8 | Too long: F1 down by at most 0.02 | 0.609 to 0.672: +0.063 | yes |
| 9 | Too long: characters outside at least halved | 26,589 to 6,612 | yes |
| 10 | Too long: inside down by at most 0.05 | 0.850 to 0.886: +0.036 | yes |
| 11 | Right today: no card's F1 down by over 0.05 on average | `ld-009` -0.074, `ld-017` -0.838, `pf-011` +0.000, `pf-024` -0.269, `policy-019` -0.184 | **no** |
| 11 | Right today: none down by over 0.10 in any one sample | `ld-009` -0.222, `ld-017` -0.838, `pf-011` +0.000, `pf-024` -0.308, `policy-019` -0.184 | **no** |
| 12 | Every cut one unbroken run of whole paragraphs | 0 that are not | yes |

### Condition 4, the forecast of the gate's floors

Prod's own held-out figures stand in for the candidate's, so this is a forecast and not the gate.

| Event | Measure | Floor | On the average | Holds | In sample 4 | Holds |
|---|---|---|---|---|---|---|
| Policy | Selection F1 | 0.68 | 0.829 | yes | 0.788 | yes |
| Policy | Underline recall | 0.52 | 0.663 | yes | 0.657 | yes |
| LD | Selection F1 | 0.70 | 0.707 | yes | 0.696 | **no** |
| LD | Underline recall | 0.53 | 0.521 | **no** | 0.502 | **no** |
| PF | Selection F1 | 0.50 | 0.696 | yes | 0.693 | yes |
| PF | Underline recall | 0.48 | 0.612 | yes | 0.600 | yes |

**What the second question changed:** only `ld-009` in sample 4, where whole sentences were left off because they would have underlined the whole cut. Its underline recall went from 0.634 to 0.536 and its
precision from 0.420 to 0.528. The question was never asked, so Sonnet 5.6 has still not answered one.

### Where each LD card's recall is lost

Shares of the coach's underlined characters, the candidate's averaged over three samples. "In the cut" is text the cut left out. "In the underlining" is text the cut held and nobody underlined. With recall,
they add up to 1. This table decides nothing.

| Card | Prod: recall | In the cut | In the underlining | Candidate: recall | In the cut | In the underlining | Candidate loses most in |
|---|---|---|---|---|---|---|---|
| `ld-003` | 0.802 | 0.000 | 0.198 | 0.802 | 0.000 | 0.198 | The underlining |
| `ld-006` | 0.729 | 0.091 | 0.180 | 0.456 | 0.206 | 0.337 | The underlining |
| `ld-009` | 0.655 | 0.000 | 0.345 | 0.673 | 0.122 | 0.204 | The underlining |
| `ld-013` | 0.504 | 0.496 | 0.000 | 0.504 | 0.216 | 0.280 | The underlining |
| `ld-016` | 0.124 | 0.876 | 0.000 | 0.509 | 0.078 | 0.413 | The underlining |
| `ld-017` | 0.490 | 0.000 | 0.510 | 0.121 | 0.843 | 0.036 | The cut |
| `ld-020` | 0.493 | 0.224 | 0.283 | 0.189 | 0.633 | 0.178 | The cut |
| `ld-021` | 0.561 | 0.324 | 0.115 | 0.238 | 0.524 | 0.238 | The cut |
| `ld-023` | 0.490 | 0.000 | 0.510 | 0.490 | 0.000 | 0.510 | The underlining |
| `ld-024` | 0.563 | 0.127 | 0.310 | 0.471 | 0.000 | 0.529 | The underlining |
| Average | 0.541 | 0.214 | 0.245 | 0.445 | 0.262 | 0.293 | |

* **Recall falls by 0.096 against prod,** 0.049 of it in the cut and 0.047 in the underlining.
* **The cut** loses far more on `ld-017`, `ld-020` and `ld-021`, and gives much back on `ld-016` and `ld-013`.
* **On `ld-016` and `ld-013` the longer cut brings in text that is then not underlined,** so about half of what the cut gained does not reach recall on `ld-016`, and none of it does on `ld-013`.
* **`ld-006` and `ld-024`** lose more in the underlining than prod does.

### A card's cost, for `v1-e42-t11`

**These are dev's figures,** since nothing was recorded on held-out. A typed card costs $0.051 on average over 81 dev cards, and the dearest $0.083 (`policy-003`). No card needed a repair. By the guard's worst case, the
dearest golden page fits under $0.75 with every step repaired: its last call comes to $0.64. [Section 9](#9-figures-for-v1-e42-t11) has the working and the two cases that do not fit.

### The gate's fault, three cases for `v1-e09-t68`

`card.mark_again` always goes on `card.markup`'s route. `_answered_by_problems` expects the class's model for it, so it refuses a correct report when both card prompts have routes of their own. `v1-e09-t65` is merged and did not
touch this. I left `scripts/compare_evals.py` alone, and ran these cases in a scratch copy of dev at `3e28672`: **the second fails and the other two pass.** They go at the end of `tests/scripts/test_compare_evals.py`
and use its helpers:

```python
MARKUP_MODEL = "claude-model-markup"
MARK_AGAIN_DIGESTS = {**DIGESTS, ("card.mark_again", "1.0.0"): "4" * 64}


@pytest.mark.parametrize(
    ("class_model", "own_routes", "second_question"),
    [
        (MODEL, ("card.select", "card.markup"), False),
        (MODEL, ("card.select", "card.markup"), True),
        (SELECT_MODEL, ("card.markup",), True),
    ],
    ids=["no-second-question", "second-question-goes-where-markup-goes", "class-on-the-select-model"],
)
def test_the_second_question_is_answered_on_card_markup_s_route(
    class_model: str, own_routes: tuple[str, ...], second_question: bool
) -> None:
    """`card.mark_again` may have no route of its own, so the class's model never answers it."""
    routes = {"card.select": SELECT_ROUTE, "card.markup": SELECT_ROUTE | {"model_id": MARKUP_MODEL}}
    prod = {prompt_id: routes[prompt_id] for prompt_id in own_routes}
    pins = {**PINS, "card.mark_again": "1.0.0"} if second_question else PINS
    report = hybrid_report(prod, answered_by=[MARKUP_MODEL, SELECT_MODEL], model=class_model)
    if second_question:
        digest = MARK_AGAIN_DIGESTS["card.mark_again", "1.0.0"]
        report["prompts"].append({"prompt_id": "card.mark_again", "version": "1.0.0", "body_sha256": digest})

    assert (
        ce.match_problems(
            report,
            pins=pins,
            lock=MARK_AGAIN_DIGESTS,
            route={**ROUTE, "model_id": class_model},
            split_digest=SPLIT_DIGEST,
            golden_sets=ONE_SET,
            prompt_routes=prod,
        )
        == []
    )
```

The second fails with: `answered_by is ['claude-model-markup', 'claude-model-select']; the promoted routes send the report's calls to ['claude-model-markup', 'claude-model-select', 'invented.model-large']`.

## The proposal

This is the text the PM ruled on, as it stood before the replay (`1029068` has it whole). Changed since: section 3's table is numbered and calls condition 4 a forecast, sections 7 and 8 have their notes on open tasks
corrected, and the recording blocks and the questions are replaced by a line each.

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

**If it is refused, the gate fails.** Refused cards on `all` would rise from 0 to 1, and the card would score 0. Since `v1-e09-t65` merged, the answers type would also count as unmeasured, because a
refused card is not scored. No label clears either. The recording is not repeated in the hope of an answer.

### 8. What could change the state after it passes

* **`v1-e09-t54` and `v1-e09-t61`** make new versions of `card.markup` and `card.select`. Each goes through the gate by itself, and this report stays valid for the state it names.
* **`v1-e09-t68`** pins the second question for prod's present state. If it reaches main first, its report becomes the baseline, and dev must be read against that before held-out.
* **`v1-e09-t73`** adds a question about passages far apart. No typed dev cut has any, but some untyped ones do, so an untyped half would need its answer first.
* **`v1-e09-t65`** is merged, and refuses a report made without this checkout's rule for long explanations. This state's reports have it. **`v1-e09-t51`** changes the golden set. **No new golden set version may reach dev before the pin reaches main.**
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
read the same rule (`ASKS_AGAIN`). The PM gave it to the first part of `v1-e09-t68`, whose own pins would not show it, since they are all on Sonnet 4.6.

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

The recording blocks were not used, because the candidate missed on dev.

### Questions for the PM

The six questions were answered by [the PM's rulings](#the-pms-rulings-2026-12-26).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-newer-models-cards-pass-for-students` | Done, a recorded miss | Rule committed, dev replayed and read once. Held-out not recorded. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before anything is recorded | PASS | The proposal was committed in `1029068`, and the PM ruled on 2026-12-26. Nothing was recorded at any time. |
| ac2: dev read once against the committed rule, long and short cuts apart, known figures named | PASS | `python -m tests.evals.card_spans.newer_model_rule` on the three reports → "Passes on dev: no". Conditions 6 to 10 read the two groups apart. "What was known when the rule was written" lists the known figures. |
| ac3: held-out recorded once, if dev passes; if either misses, the report says so and nothing is pinned | PASS | Answered by the dev miss. Held-out was not recorded, and nothing is pinned. |
| ac4: a card's cost with repairs, and the dearest card's worst case | PASS | Dev's figures, by the PM's ruling: $0.051 a card, and $0.64 of $0.75 at the dearest page's last call. |
| Node: `uv run pytest tests/scripts -k "card_span or compare_evals"` | PASS | 270 passed in 40 s |

## Files changed

* `tests/evals/card_spans/newer_model_rule.py`, the rule's reader, and `test_newer_model_rule.py`.
* `tests/evals/baselines/card_spans/`: the three replayed reports, each a JSON and a Markdown file.
* `tests/evals/card_spans/test_card_span_runner.py` and `docs/data/card-span-committed-reports.md`: the three reports are listed as ones that reproduce, now 50 of 75.
* The task spec: its Goal phase only. And this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 8 test functions, 40 cases, in `test_newer_model_rule.py`; and 9 cases of three existing tests, one for each new committed report | 0 | About 2 to 4 |

**What the new tests catch:** a ruled limit that moves, a report of another state averaged in, a card in the wrong group, or a forecast that weighs dev and held-out differently from the gate.

| Check | Result |
|---|---|
| Affected set, `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 5,105 passed and 2 xfailed in 143 files, then 1 slow test passed; exit 0. Afterwards I added one check to `test_newer_model_rule.py` and ran that file again: 40 passed |
| `ruff check .`, `ruff format --check`, `pyright` (whole project), `lint-imports` | All pass; 0 type errors; 24 contracts kept |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | All pass |
| `--as-recorded` on each of the three reports | Each reproduces |
| Ten deliberate breaks in the reader, in a scratch copy | Nine were caught. The tenth read a right card's best sample as its worst; the check added afterwards catches it. The reader itself has not changed since `11a29eb` |

**Left to the pull request's CI:** 3 files with 9 tests, from `tests/smoke` and the CLI's `bucket_mode`. I changed no file in either.

## Deviations from the spec

* **The spec planned one report, but the gate asks for two.** The PM ruled that untyped cuts stay on prod's present state, so the candidate was the typed half alone.
* **ac3 and ac4 close without a held-out recording,** by the PM's ruling for a dev miss.
* **The spec's cost line is out of date.** It says about $0.06 a card and $5.30 for three samples of 30 cards. The lead state costs $0.051 a card, and dev is not paid for again.

## Decisions and assumptions

* **`v1-e09-t56`'s two groups were rebuilt** as "too long today" and "too short today", from prod's committed counts on all 27 dev cards.
* **The proposal's figures were worked out before the replay,** from `v1-e09-t39`'s reports and `v1-e09-t58`'s published numbers for `ld-009`. The replay gives the same figures.
* **Prod's held-out stand-ins are the published averages, to three decimal places.** That moves a forecast by under 0.001, and no verdict is that close.

## Operator follow-ups

None.

## Follow-up work

* **`v1-e09-t68`, first part:** the gate refuses a correct report when `card.mark_again` is pinned and both card prompts have routes of their own. The test cases are above.
* **The next candidate** gets the unused held-out look, under a rule of its own that is committed first (the PM's ruling 3).
* **The task that keeps typed and untyped cuts apart** is filed, Blocked until a candidate passes on dev.
* **`v1-e42-t14`:** `config/cut_worker.toml` says the worker refuses any provider but Bedrock. That has to change before the worker can run this state.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, complete, as a recorded miss. The candidate, typed cuts by the newer models, misses four of the twelve conditions on dev. The try ends here: held-out was not recorded, nothing is pinned, and no model was called.

* **The order holds.** The rule was committed alone (`11a29eb`), then the three replays (`c7fd4c0`), and the reading came after. The rule's reader has not changed since `11a29eb`.
* **The figures hold.** I ran the reader on the committed reports and got the report's table. I also worked out the totals, the event forecasts, the cards that are right today and the cost with a separate script, and they agree. The replays differ from v1-e09-t39's reports on `ld-009` in sample 4 only, as the report says.
* **Condition 4 is a forecast,** because prod's held-out figures stand in for the candidate's. It is not the gate's own result.
* **The next candidate** gets the held-out look under a rule of its own, committed first. Nothing here changes a limit or a label.
* **The gate's fault goes to v1-e09-t68.** I ran the report's three cases against dev at `6664998`: the second fails and the other two pass.
* **Checks:** merged with dev at `6664998` there is no conflict, 1,786 tests passed for the card evaluation, the gate, specs, docs and architecture, and lint, format, specs and links are clean. The diff holds counts, scores and case ids, with no card text, name or path.
* **Task status:** Succeeded means that the question was answered. It does not mean that a newer model may cut for students. A task that waits for a passing candidate still waits.
