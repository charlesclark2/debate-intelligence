<!-- docs-index: card.markup 2.0.0, which names sentences and words by number, paired against 1.1.0's character offsets over three samples on the golden cards, with the six fixed conditions (v1-e09-t18) -->
# Card span evaluation: markup by sentence and word number (card.markup 2.0.0 against 1.1.0)

**The new format passes all six conditions fixed before the recording.** Underline F1 rises from 0.381 to 0.490, a gain
of 0.110 (95% interval +0.075 to +0.146). The gain is in recall.

**Dev marked up every cut with 2.0.0 from the PM's ruling of 2026-12-23 until 2026-12-25,** when it moved to 2.2.0 on Sonnet 5.6
([the comparison](card-span-whole-sentences.md)). Prod stayed on 1.1.0
until 2026-12-25, when `config/promoted.yaml` pinned 2.0.0 after a measurement on prod's own cuts (`v1-e09-t55`).
Two things come with that ruling:

* **Only typed cuts were measured.** A cut whose type is not known gets 2.0.0 too, unmeasured.
* **Open finding: it underlines too much.** It marks 0.55 of a cut on average, and the coach marks 0.35. See
  [Open finding: density](#open-finding-density).

Recorded by `v1-e09-t18-spans-by-sentence-and-word-ids` on 2026-12-23, on version 2 of the golden set. Every figure
comes from offline replays of the operator's recordings, committed in `tests/evals/baselines/card_spans/` as
`…__golden-2__sample-4` to `…__golden-2__sample-6`. This page holds scores, counts and case IDs only.

## What was recorded

Both arms use card.select 1.4.0 on Sonnet 5.5 at effort high, and card.markup on Sonnet 4.6. Only the card.markup
version differs:

* **Baseline: 1.1.0,** what prod runs, and what dev ran until this ruling. The model answers with character offsets.
* **New format: 2.0.0** ([ADR-0022](../adr/0022-the-model-names-sentences-and-words-by-id.md)). Each sentence has a
  label, each word has its number, and the model answers with those.

There are three samples of 30 cards in each arm. **Both arms marked up the same passages on all 90 cuts.** The 27 cards
that version 2 did not change reuse `v1-e09-t17`'s baseline answers. `pf-003`, `pf-021` and `ld-019` were asked again.

| | Baseline | New format |
|---|---|---|
| Refused cuts, of 90 | 3 (`pf-001`, `pf-004`, `ld-009`) | 1 (`pf-024`) |
| Repairs | 19 | 11 |
| Cost of all 90 cuts, reused answers included | $5.26 | $5.22 |
| Cards with unsupported text | 0 | 0 |

The recording itself cost $3.20 and took 13 minutes.

## The six conditions

They were fixed on 2026-12-22 in `tests/evals/card_spans/markup_format_rule.py`, and have not changed since.

| Condition | Asks | Result | Holds |
|---|---|---|---|
| 1 | Underline F1 up, its interval above zero | +0.110 (+0.075 to +0.146) | yes |
| 2 | Underline F1 above the baseline's with each sentence finished in code | +0.063 (+0.035 to +0.093) | yes |
| 3 | Underline recall not resolved worse | +0.210 (+0.164 to +0.258) | yes |
| 4 | Held-out underline F1 difference not below zero | +0.097 (+0.048 to +0.150) | yes |
| 5 | At most 0.55 of stretches of 15 words or more end mid-sentence | 0.127 | yes |
| 6 | At most 3 cuts refused, and no unsupported text | 1 refused, 0 unsupported | yes |

## Scores

The intervals are 95%, from 10,000 resamples of the 30 articles.

| Metric | Baseline | New format | Difference | Resolved |
|---|---|---|---|---|
| Underline F1 | 0.381 | 0.490 | +0.110 (+0.075 to +0.146) | yes |
| Underline recall | 0.375 | 0.585 | +0.210 (+0.164 to +0.258) | yes |
| Underline precision | 0.467 | 0.484 | +0.018 (-0.029 to +0.066) | no |
| Selection F1 | 0.661 | 0.685 | +0.023 (-0.009 to +0.062) | no |

**The selection F1 difference is not an effect of the format.** The cuts are the same, and a refused card scores 0.

| Split | Metric | Baseline | New format | Difference |
|---|---|---|---|---|
| Dev, 20 cards | Underline F1 | 0.373 | 0.489 | +0.116 (+0.072 to +0.162) |
| Dev, 20 cards | Underline recall | 0.385 | 0.606 | +0.221 (+0.158 to +0.287) |
| Dev, 20 cards | Underline precision | 0.442 | 0.473 | +0.031 (-0.018 to +0.080) |
| Held-out, 10 cards | Underline F1 | 0.396 | 0.492 | +0.097 (+0.048 to +0.150) |
| Held-out, 10 cards | Underline recall | 0.355 | 0.543 | +0.188 (+0.137 to +0.236) |
| Held-out, 10 cards | Underline precision | 0.517 | 0.508 | -0.009 (-0.103 to +0.094) |

**Where the underlining ends:**

| Underlining | Stretches | End mid-sentence | Of 15 words or more | End mid-sentence |
|---|---|---|---|---|
| Coach | 460 | 0.609 | 136 | 0.265 |
| Baseline | 324 | 0.833 | 286 | 0.839 |
| New format | 367 | 0.158 | 331 | 0.127 |

The new format finishes its sentences more often than the coach does. The coach underlines many short
phrases.

## How far to trust the gain

These checks were made after the result was known. They are not part of the rule.

* **It is not the refusals.** On the 86 cuts neither arm refused, underline F1 goes from 0.394 to 0.492: +0.098 (+0.067
  to +0.130).
* **It is wide.** 28 of the 30 cards improve. `policy-003` falls by 0.122 and `ld-015` by 0.035.
* **Part of it comes from underlining more.** Underlining every word of those 86 cuts would score 0.448, above the
  baseline's 0.394. The new format beats that by only 0.044 (+0.012 to +0.074).
* **Not all of it does.** Precision does not fall as recall rises.

## Open finding: density

**This is not a pass.** No condition measured how much is underlined, and the new format underlines more than the coach.

| On the 86 cuts neither arm refused | Coach | Baseline | New format |
|---|---|---|---|
| Share of a cut underlined, on average | 0.35 | 0.37 | 0.55 |
| Cards with over half underlined, of 30 | | 7 | 17 |
| Cards with over three quarters underlined, of 30 | | 1 | 5 |

The five are `ld-013`, `ld-017`, `pf-003`, `pf-033` and `policy-002`. The prompt says "usually less than half".

`v1-e09-t26` takes this on, and its candidates start from 2.0.0. What is left to gain is choosing less, and better.

## Going back to 1.1.0

Dev is no longer on 2.0.0. [Going back to it](card-span-whole-sentences.md#going-back-to-200) comes first. Then set this line of
`config/profiles/dev.toml`:

```toml
card_markup_version = "1.1.0"
```

Deleting the line does not go back to 1.1.0: dev would mark up with the version `config/promoted.yaml` pins, which is 2.0.0
since `v1-e09-t55`. Prod goes back only by a promotion that pins 1.1.0.

## Limits

* **Only typed cuts were measured.** Dev selects with card.select 1.2.0 when a card's type is not known, and no 2.0.0
  markup of those cuts was recorded. They get 2.0.0 unmeasured, by the PM's ruling.
* **Highlighting changed too,** though the format was not built to change it. Mean highlight recall goes from 0.265 to
  0.432, highlight precision from 0.185 to 0.252, and read-text completeness from 0.379 to 0.598. These are reported
  only, and judge nothing.
* **It is one model.** 2.0.0 was asked only of Sonnet 4.6.

## Underlined share, card by card

The share of each card's selection that is underlined, the mean over its samples. Refused cuts are left out.

| Cases | Coach | Baseline | New format |
|---|---|---|---|
| ld-003 | 0.458 | 0.431 | 0.509 |
| ld-006 | 0.242 | 0.318 | 0.525 |
| ld-007 | 0.338 | 0.201 | 0.412 |
| ld-009 | 0.419 | 0.483 | 0.545 |
| ld-013 | 0.464 | 0.571 | 0.756 |
| ld-015 | 0.325 | 0.265 | 0.411 |
| ld-016 | 0.362 | 0.244 | 0.401 |
| ld-017 | 0.225 | 0.588 | 0.917 |
| ld-019 | 0.487 | 0.293 | 0.459 |
| pf-001 | 0.203 | 0.406 | 0.630 |
| pf-003 | 0.130 | 0.563 | 0.795 |
| pf-004 | 0.414 | 0.347 | 0.532 |
| pf-008 | 0.171 | 0.444 | 0.573 |
| pf-010 | 0.048 | 0.378 | 0.683 |
| pf-011 | 0.316 | 0.322 | 0.575 |
| pf-014 | 0.414 | 0.153 | 0.243 |
| pf-021 | 0.444 | 0.216 | 0.432 |
| pf-022 | 0.538 | 0.551 | 0.576 |
| pf-024 | 0.466 | 0.204 | 0.433 |
| pf-026 | 0.718 | 0.228 | 0.422 |
| pf-027 | 0.689 | 0.305 | 0.405 |
| pf-033 | 0.307 | 0.815 | 0.829 |
| pf-035 | 0.510 | 0.293 | 0.530 |
| policy-002, policy-016 | 0.136 | 0.508 | 0.842 |
| policy-003 | 0.286 | 0.276 | 0.434 |
| policy-005 | 0.530 | 0.400 | 0.357 |
| policy-006 | 0.452 | 0.521 | 0.703 |
| policy-011 | 0.458 | 0.287 | 0.616 |
| policy-014 | 0.261 | 0.290 | 0.493 |
| policy-015 | 0.571 | 0.232 | 0.551 |

## The command

On the Mac that holds the recordings, about 15 seconds:

```zsh
D=tests/evals/baselines/card_spans
A="card.select-1.4.0+card.markup"
Z="claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample"
B=(); for N in 4 5 6; do B+=(--baseline ${D}/${A}-1.1.0__${Z}-${N}.json --candidate ${D}/${A}-2.0.0__${Z}-${N}.json); done
uv run --frozen scripts/compare_card_span_reports.py --markup-formats --detail ${HOME}/.debate-intelligence/t18-spans-by-id/detail --snapshots ${HOME}/.debate-intelligence/golden-snapshots "${B[@]}"
```
