<!-- docs-index: card.select 1.2.0 and 1.4.0 on Claude Sonnet 5.6, paired against dev's Sonnet 5.5 on the golden cards, with dev's move rule applied (v1-e09-t36) -->
# Card span evaluation: card.select on Sonnet 5.6 against Sonnet 5.5

**Neither version meets the rule, so dev stays on Sonnet 5.5.** On the held-out cards Sonnet 5.6 selects no
better: selection F1 is 0.001 lower for card.select 1.2.0 (dev's version) and 0.014 lower for 1.4.0. It refused
no card and misquoted nothing.

Recorded by `v1-e09-t36-card-select-measured-on-sonnet-5-6` on 2026-12-22. Every figure comes from offline
replays of the operator's recordings and from the committed reports in `tests/evals/baselines/card_spans/`. There
is no card or article text here.

## The rule, applied

The rule is v1-e09-t16's, read for each version. Held-out selection F1 must improve with its interval above zero,
or improve with no card type worse by more than 0.05 and the PM ruling so. No more cards may be refused than the
baseline, and unsupported text must be 0.

| card.select | Selection F1, 5.5 → 5.6 | Difference | 95% interval | Refused, 5.5 → 5.6 | Unsupported text | Rule |
|---|---|---|---|---|---|---|
| 1.2.0 (dev's) | 0.570 → 0.569 | -0.001 | -0.086 to +0.080 | 0 → 0 | 0 | **not met: no improvement** |
| 1.4.0 | 0.563 → 0.549 | -0.014 | -0.075 to +0.045 | 1 in 30 → 0 in 10 | 0 | **not met: no improvement** |

1.4.0's baseline is three samples of the 10 cards, so 30 cuts. Leaving out the card one of them refused
(`pf-001`), the figures are 0.577 → 0.566.

## What was recorded

card.markup is 1.1.0 on Sonnet 4.6 in every arm. Only card.select's model and effort change.

* **1.2.0's baseline** is a new Sonnet 5.5 sample at high, because v1-e09-t17's three were cut before
  v1-e09-t25 moved cuts to their paragraphs' edges.
* **1.4.0's baseline** is v1-e09-t17's three committed samples. None of their cuts moved.
* **Sonnet 5.6** was recorded once per version and effort on dev (20 cards), and once per version on held-out
  (10 cards) at high. High was named from the dev split alone, before held-out was recorded.

## Held-out (10 cards, 10 articles)

| Metric | 1.2.0: 5.5 → 5.6 | Difference (95% interval) | 1.4.0: 5.5 → 5.6 | Difference (95% interval) |
|---|---|---|---|---|
| Selection F1 | 0.570 → 0.569 | -0.001 (-0.086 to +0.080) | 0.563 → 0.549 | -0.014 (-0.075 to +0.045) |
| Underline recall | 0.351 → 0.315 | -0.036 (-0.146 to +0.075) | 0.296 → 0.280 | -0.016 (-0.082 to +0.052) |
| Underline F1 | 0.382 → 0.332 | -0.049 (-0.156 to +0.060) | 0.331 → 0.318 | -0.013 (-0.071 to +0.041) |

**Selection F1 by card type:**

| Type | Cards | 1.2.0: 5.5 → 5.6 | Difference | 1.4.0: 5.5 → 5.6 | Difference |
|---|---|---|---|---|---|
| uniqueness | 2 | 0.461 → 0.542 | +0.081 | 0.495 → 0.386 | -0.109 |
| link | 2 | 0.391 → 0.360 | -0.031 | 0.378 → 0.378 | 0.000 |
| internal-link | 2 | 0.567 → 0.567 | 0.000 | 0.618 → 0.586 | -0.032 |
| impact | 3 | 0.754 → 0.737 | -0.017 | 0.736 → 0.798 | +0.062 |
| answers | 1 | 0.597 → 0.538 | -0.059 | 0.438 → 0.396 | -0.042 |

Each version also has a type worse by more than 0.05: answers for 1.2.0 and uniqueness for 1.4.0.

**Cards that moved by more than 0.1:** for 1.2.0, `policy-002` up, `ld-007` and `ld-015` down. For 1.4.0,
`policy-002` up, `pf-014` and `pf-003` down.

## Dev (20 cards)

| card.select | Effort | Selection F1 | Underline recall | Refused | Repairs | Cost |
|---|---|---|---|---|---|---|
| 1.2.0 on Sonnet 5.5 (baseline) | high | 0.573 | 0.383 | 1 | 6 | $0.93 |
| 1.2.0 on Sonnet 5.6 | medium | 0.584 | 0.338 | 2 | 5 | $1.22 |
| 1.2.0 on Sonnet 5.6 | high | 0.668 | 0.373 | 0 | 8 | $1.31 |
| 1.4.0 on Sonnet 5.5 (three samples) | high | 0.674 | 0.385 | 2 in 60 | 16 in three 30-card runs | $1.80 a 30-card run |
| 1.4.0 on Sonnet 5.6 | medium | 0.633 | 0.283 | 0 | 3 | $0.92 |
| 1.4.0 on Sonnet 5.6 | high | 0.670 | 0.362 | 0 | 4 | $1.10 |

At high against its baseline, 1.2.0 gains +0.095 (-0.004 to +0.198) and 1.4.0 loses 0.003 (-0.167 to +0.155).
1.2.0's gain did not carry to held-out. Part of it was the baseline's refused card: without that card it is +0.063.

Over all 30 cards, selection F1 changes by +0.063 (-0.011 to +0.139) for 1.2.0 and -0.007 (-0.116 to +0.099) for
1.4.0. Underline recall falls by 0.019 and 0.021. No difference resolves.

## Repairs, refusals and cut-off answers

* **card.select, on either model:** none of the 130 answers recorded for this task was repaired, refused, cut off
  at `max_tokens` or stopped by the schema. Sonnet 5.6's longest was 2,607 output tokens, against a limit of 16,384.
* **Every repair and refusal was card.markup's,** on Sonnet 4.6. One of those repairs was cut off at `max_tokens`
  (1.2.0 at medium, dev).

## Tokens and cost, all 30 cards at high

| Arm | card.select output tokens | card.select cost | Whole run |
|---|---|---|---|
| 1.2.0, Sonnet 5.5 | 22,225 | $0.92 | $1.74 |
| 1.2.0, Sonnet 5.6 | 43,655 | $1.15 | $2.08 |
| 1.4.0, Sonnet 5.5 (mean of three) | 18,567 | $0.91 | $1.80 |
| 1.4.0, Sonnet 5.6 | 42,314 | $1.15 | $1.84 |

The price per token is the same. Sonnet 5.6 at high writes about twice the output, so selection costs about a
quarter more. The rest of a run is card.markup, whose repairs make its cost vary.

**Highlighting** decides nothing here (the coach's priority of 2026-12-21). Held-out highlight recall is 0.249 →
0.272 for 1.2.0 and 0.230 → 0.223 for 1.4.0.

## What one sample per arm cannot show

* **The intervals leave out recording noise.** They resample cards, not recordings. The five recordings of 1.2.0 on
  Sonnet 5.5 at high score 0.550 to 0.658 on held-out, and 1.4.0's three score 0.517 to 0.617. Sonnet 5.6's
  single figures, 0.569 and 0.549, sit inside those ranges.
* **Ten cards cannot rule out a small gain.** The upper ends are +0.080 and +0.045. This says no improvement was
  shown, not that the models are equal.
* **High and medium were tried once each,** on dev only. Lower and higher levels were not tried.

## The commands

From a checkout, offline. The held-out comparison the rule reads, for 1.2.0:

```zsh
R=tests/evals/baselines/card_spans; H=+anthropic.claude-sonnet-4-6
uv run --frozen scripts/compare_card_span_reports.py --split held-out --baseline "${R}/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high${H}__held-out__sample-4.json" --candidate "${R}/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6@high${H}__held-out.json"
```

And for 1.4.0:

```zsh
R=tests/evals/baselines/card_spans; H=+anthropic.claude-sonnet-4-6; B="${R}/card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high${H}__sample-"
uv run --frozen scripts/compare_card_span_reports.py --split held-out --baseline "${B}1.json" --baseline "${B}2.json" --baseline "${B}3.json" --candidate "${R}/card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-6@high${H}__held-out.json"
```

`tests/evals/card_spans/test_card_select_on_sonnet_5_6.py` holds the rule's figures to the committed reports. All
eight new reports replay from this checkout with `--as-recorded`; their cassettes are on the operator's Mac under
`~/.debate-intelligence/t36-select-sonnet-5-6/`.
