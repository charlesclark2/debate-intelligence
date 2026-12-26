<!-- docs-index: card.select 1.3.0 and 1.2.0 on Sonnet 5.5, at effort medium and high, paired against the 1.1.0 hybrid on the golden cards, with the noise floor and the dev move rule applied (v1-e09-t16); and why 1.1.1 on Sonnet 4.6 is not pinned (v1-e09-t49) -->
# Card span evaluation: card.select candidates against the 1.1.0 hybrid

Recorded by `v1-e09-t16-card-select-reaches-where-the-coach-starts` on 2026-12-15. The operator made
nine recordings on the dev profile. Every figure below comes from offline replays of them and from the
committed reports in `tests/evals/baselines/card_spans/`. Everything here is scores, counts, card
types and case IDs; there is no card or article text.

## What was recorded

Every run is the hybrid's configuration: card.select on Sonnet 5.5 (`anthropic_api`) and card.markup
1.1.0 on Sonnet 4.6 (Bedrock). Only the card.select version and its effort change.

* **The baseline** is the committed 1.1.0 hybrid
  (`card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6`, v1-e09-t12),
  effort medium.
* **card.select 1.3.0** is 1.1.0 rewritten for the coach's start point and length, from the dev cards'
  figures. It also reads debater shorthand in a need, asks the model to think before answering, and
  has no tool line.
* **card.select 1.2.0** is v1-e09-t09's wording, exactly as released.
* **Efforts and splits.** Each candidate was recorded at effort medium and high, dev (20 cards) and
  held-out (10 cards), and held-out only once.
* **The noise sample.** A second dev recording of the 1.1.0 hybrid itself.

| Report | Cards | Calls | Repairs | card.select repairs | Cost |
|---|---|---|---|---|---|
| hybrid 1.1.0 (committed baseline) | 30 | 65 | 5 | 0 | $1.5636 |
| 1.3.0, medium | 30 | 67 | 7 | 0 | $1.5750 |
| 1.3.0, high | 30 | 66 | 6 | 0 | $1.6176 |
| 1.2.0, medium | 30 | 64 | 4 | 1 | $1.4577 |
| 1.2.0, high | 30 | 65 | 5 | 0 | $1.7506 |
| 1.1.0 again (noise sample, dev only) | 20 | 46 | 6 | 0 | $0.8413 |

Read from the cassettes:

* **card.select calls:** every one was answered by `claude-sonnet-5-5` at its run's effort.
* **card.markup calls and their repairs:** every one was answered by `anthropic.claude-sonnet-4-6` on
  Bedrock.
* **The one card.select repair** (1.2.0 at medium, held-out) was answered by `claude-sonnet-5-5` at
  medium. That is card.select's own route, as v1-e09-t16 sends a repair.

None of the 30 cards was refused in any run, and no run quotes text its snapshot lacks
(`unsupported_text_rate` 0.000).

Each committed candidate report is the replay of its dev and held-out recordings. Each reproduces
under `--as-recorded`. The noise sample's report is not committed: its name would be the committed
hybrid's own dev name. It replays from its cassettes on the operator's Mac
(`~/.debate-intelligence/t16-select-candidates/noise-select-1.1.0-medium`).

## How it is measured

The method is v1-e09-t15's `scripts/compare_card_span_reports.py`:

* each card's difference is the candidate's score less the baseline's on the same card;
* the 95% interval is the percentile interval of 10,000 bootstrap resamples of the articles, seed
  20261215;
* a difference is *resolved* when its interval excludes 0.

Each arm is one recording. The interval resamples cards, not recordings, so it does not include the
spread between two recordings of one configuration; the noise floor below measures that.

## The rule, applied

The spec's rule: dev's select prompt moves only if held-out selection F1 improves with its interval
above zero, or improves with no card type worse by more than 0.05 when the interval spans zero and
the PM rules so.

| Candidate | Held-out selection F1 (hybrid 0.569) | Difference | 95% interval | Rule |
|---|---|---|---|---|
| 1.2.0, high | 0.658 | +0.089 | +0.010 to +0.172 | **met: improves, interval above zero** |
| 1.3.0, high | 0.625 | +0.056 | -0.058 to +0.145 | not met: the interval spans zero, and impact is worse by 0.104 |
| 1.3.0, medium | 0.571 | +0.002 | -0.118 to +0.097 | not met: the interval spans zero, and uniqueness is worse by 0.243 |
| 1.2.0, medium | 0.523 | -0.046 | -0.165 to +0.057 | not met: no improvement |

Only card.select 1.2.0 at effort high meets the rule. The setting `models.card_select_version` names a
version, and dev's card.select route was at effort medium. So moving dev to this candidate is two
lines: `card_select_version = "1.2.0"` in `config/profiles/dev.toml`, and `effort: high` on
card.select's prompt route in `config/model_routing.dev.yaml`. At medium, 1.2.0 is worse than the
hybrid.

**The PM ruled the move on 2026-12-15, and both lines are set.** Dev cuts with card.select 1.2.0 on
Sonnet 5.5 at effort high. Prod, prod routing and `config/promoted.yaml` are unchanged: prod still
cuts with the 1.1.0 the promotion manifest pins, on Sonnet 4.6. **The move is provisional.** If the
next dev recordings put 1.2.0 high's selection F1 below the hybrid's held-out 0.568758 (the committed
report's figure), the PM reverts both lines.

What weighs against reading too much into the pass:

* **Four candidates were tested on held-out, and one cleared zero, by 0.010.** With four tries, the
  chance that at least one clears by luck is well above the 5% a single test carries.
* **The interval leaves out recording noise.** Two recordings of the hybrid differ by +0.025 on dev
  (below), and 7 of 20 dev cards moved by more than 0.1 between them.
* **Its other figures do not resolve.** Over all 30 cards, 1.2.0 at high is +0.082 (-0.005 to
  +0.179), and on dev +0.079 (-0.044 to +0.219).
* **By type on held-out,** it gains on uniqueness (+0.217, 2 cards), link (+0.147, 2) and
  internal-link (+0.133, 2), and holds impact (+0.003, 3). The one answers card (`pf-001`) is down
  0.111.
* **Cost.** It costs $1.75 per 30 cards against the hybrid's $1.56 (+12%), with the most output tokens
  of any run (59,017 against 43,395).

1.3.0 at high is the strongest candidate over all 30 cards: +0.093, interval +0.020 to +0.164,
resolved. But its dev cards are the ones its figures were read from, and the rule reads held-out
alone.

## Held-out (10 cards, 10 articles)

| Candidate | Selection F1 | Underline recall | Underline F1 | Token selection F1 |
|---|---|---|---|---|
| hybrid 1.1.0 | 0.569 | 0.350 | 0.376 | 0.566 |
| 1.3.0, medium | +0.002 (-0.118 to +0.097) | +0.005 (-0.114 to +0.130) | -0.015 | +0.005 |
| 1.3.0, high | +0.056 (-0.058 to +0.145) | +0.035 (-0.059 to +0.128) | +0.005 | +0.059 |
| 1.2.0, medium | -0.046 (-0.165 to +0.057) | -0.089 (-0.212 to +0.002) | -0.072 | -0.045 |
| 1.2.0, high | +0.089 (+0.010 to +0.172) | -0.001 (-0.095 to +0.081) | +0.026 | +0.091 (+0.011 to +0.174) |

**By card type,** held-out selection F1, the hybrid's then each candidate's difference. Each type has
1 to 3 cards: uniqueness `ld-011`, `pf-014`; link `ld-015`, `pf-021`; internal-link `pf-003`,
`pf-035`; impact `ld-007`, `policy-002` (with `policy-016`), `policy-005`; answers `pf-001`.

| Type | n | hybrid | 1.3.0 medium | 1.3.0 high | 1.2.0 medium | 1.2.0 high |
|---|---|---|---|---|---|---|
| uniqueness | 2 | 0.669 | -0.243 | +0.095 | -0.243 | +0.217 |
| link | 2 | 0.261 | +0.091 | +0.091 | +0.117 | +0.147 |
| internal-link | 2 | 0.434 | +0.133 | +0.233 | +0.085 | +0.133 |
| impact | 3 | 0.751 | +0.029 | -0.104 | -0.090 | +0.003 |
| answers | 1 | 0.708 | -0.032 | +0.034 | -0.111 | -0.111 |

**Cards that moved by more than 0.1** in selection F1 against the hybrid:

| Candidate | Up | Down | Within 0.1 |
|---|---|---|---|
| 1.3.0, medium | `pf-035` | `ld-011` | 8 |
| 1.3.0, high | `pf-003`, `pf-014`, `pf-021`, `pf-035`, `policy-002` | `policy-005` | 4 |
| 1.2.0, medium | `pf-021`, `pf-035` | `ld-007`, `ld-011`, `pf-001` | 5 |
| 1.2.0, high | `ld-011`, `ld-015`, `pf-014`, `pf-035` | `pf-001` | 5 |

**Length**, what 1.3.0 was written to change: selection precision and recall (means), and each cut's
length over the coach's on the same card.

| Run | Precision | Recall | Median cut over the coach's | Cut at least as long as the coach |
|---|---|---|---|---|
| hybrid 1.1.0 | 0.819 | 0.519 | 0.60 | 3 of 10 |
| 1.3.0, medium | 0.774 | 0.598 | 0.96 | 5 of 10 |
| 1.3.0, high | 0.801 | 0.666 | 0.97 | 5 of 10 |
| 1.2.0, medium | 0.810 | 0.509 | 0.62 | 4 of 10 |
| 1.2.0, high | 0.933 | 0.637 | 0.78 | 4 of 10 |

1.3.0 cuts as long as the coach on held-out, as on dev, and recall rises. Its precision falls, so the
gain in F1 is smaller than the gain in recall. 1.2.0 at high gains recall with its precision up too.

## All 30 cards

| Candidate | Selection F1 (hybrid 0.543) | 95% interval | Underline recall (hybrid 0.333) |
|---|---|---|---|
| 1.3.0, medium | +0.055 | -0.015 to +0.122 | +0.011 (-0.063 to +0.096) |
| 1.3.0, high | +0.093 | +0.020 to +0.164 | +0.023 (-0.039 to +0.094) |
| 1.2.0, medium | -0.010 | -0.095 to +0.070 | -0.039 (-0.128 to +0.054) |
| 1.2.0, high | +0.082 | -0.005 to +0.179 | +0.027 (-0.044 to +0.112) |

## Dev (20 cards) and the noise floor

| Run | Selection F1 (hybrid 0.530) | 95% interval | Underline recall |
|---|---|---|---|
| 1.1.0 again (noise sample) | +0.025 | -0.050 to +0.114 | +0.056 (-0.020 to +0.153) |
| 1.3.0, medium | +0.081 | -0.005 to +0.166 | +0.014 |
| 1.3.0, high | +0.111 | +0.015 to +0.208 | +0.017 |
| 1.2.0, medium | +0.008 | -0.106 to +0.114 | -0.014 |
| 1.2.0, high | +0.079 | -0.044 to +0.219 | +0.041 |

**The noise floor**, two recordings of the same configuration on the same 20 dev cards:

* selection F1 differs by +0.025, underline recall by +0.056 and underline F1 by +0.043, none
  resolved;
* card by card, 7 of the 20 moved by more than 0.1 in selection F1: up `ld-006`, `pf-022`, `pf-026`;
  down `ld-016`, `pf-010`, `policy-003`, `policy-015`;
* the median card moved by 0.024.

A recording's macro selection F1 can move a few hundredths, and a single card a tenth or more, with
nothing changed. That is the yardstick for every unresolved difference above, and the reason a
resolved one near zero is weak evidence.

1.3.0's dev gains are partly in-sample: its length and start-point figures were read off these 20
cards.

## card.select 1.1.1 on Sonnet 4.6: released, not pinned (v1-e09-t49)

`card.select` 1.1.1 is 1.1.0 with one rule added: cut the card as one continuous passage of whole paragraphs. It was measured
once, on 2026-12-25, with `card.markup` 2.0.0 on prod's route, on version 2 of the golden set. **It failed the promotion gate on two
rules, and the PM ruled that nothing is pinned:**

| Gate rule | Asks | Prod's 1.1.0 | 1.1.1 |
|---|---|---|---|
| Selection F1, held-out | at most 0.020 lower | 0.688 | 0.600 |
| LD selection F1, all 9 cards | 0.66 or more | 0.718 | 0.653 |

**Why.** 1.1.1 answers with one passage on 28 of the 30 cards, where 1.1.0 did on 18. But the one passage loses argument that
1.1.0's joined passages held. On `ld-017` it kept only the first of seven passages, and selection recall fell from 1.000 to 0.106. On
`pf-001` it dropped the passage that held the coach's text (0.591 to 0.000). `policy-005` fell for the opposite reason: it kept all
of the coach's cut and added a paragraph, so precision fell from 1.000 to 0.473.

One recording of each version was compared, so a single card's move may be chance, as the noise floor above shows. Both rules
score only the cut, so `card.markup` 2.0.0 does not affect them. Every figure is in
[the session report](../session-reports/v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0.md).

## The commands

From the worktree on the operator's Mac; each takes about 15 seconds. The baseline and the recordings'
folder first:

```zsh
B=tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json; R=${HOME}/.debate-intelligence/t16-select-candidates
```

Held-out, the rule's comparison, here for 1.2.0 at high. The others change the candidate's report and
its detail folder (`select-<version>-<effort>`); leaving out `--split` gives all 30 cards:

```zsh
uv run --frozen scripts/compare_card_span_reports.py --baseline ${B} --candidate tests/evals/baselines/card_spans/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6.json --split held-out --detail ${R}/select-1.2.0-high/detail --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

The noise sample, from its local replay. Its detail folder goes first, because the hybrid's folder
holds a dev detail of the same name:

```zsh
uv run --frozen scripts/compare_card_span_reports.py --baseline ${B} --candidate ${R}/dev-replays/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6__dev.json --split dev --detail ${R}/noise-select-1.1.0-medium/detail --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

Each committed candidate report reproduces from its cassettes, here 1.2.0 at high, from `54f73ad`; dev
refuses to replay them since ([card-span-committed-reports.md](card-span-committed-reports.md)):

```zsh
uv run --frozen scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6.json --cassettes ${R}/select-1.2.0-high/cassettes --detail ${R}/select-1.2.0-high/detail
```

Without `--detail` and `--snapshots` the comparison reads the committed reports alone (the
character-level rows and the by-type scores), which CI can run.
