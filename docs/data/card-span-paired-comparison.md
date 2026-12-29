<!-- docs-index: The 1.1.0 hybrid against Sonnet 4.6 on the golden cards, paired card by card with bootstrap intervals, by card type, with extraction miss (v1-e09-t15) -->
# Card span evaluation: the paired comparison of the 1.1.0 hybrid and Sonnet 4.6

Recorded by `v1-e09-t15-card-eval-is-decision-grade-with-card-types` on 2026-12-14, from the committed
recorded reports in `tests/evals/baselines/card_spans/` and, read-only on the operator's Mac, the local
detail each replay wrote and the golden snapshot copies. No model was called. Everything below is
scores, counts, card types and case IDs; no card or article text.

* **Candidate:** the 1.1.0 hybrid, card.select on Sonnet 5.5 (effort medium) and card.markup on
  Sonnet 4.6 (`card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6`,
  `v1-e09-t12`).
* **Baseline, held-out:** Sonnet 4.6's held-out report
  (`card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out`), the comparison the
  spec names. It was cut before `card.markup`'s snap and merge (revision none), the hybrid after it
  (revision 1): selection is unaffected, but its underline figures are not like for like.
* **Baseline, all 30 cards:** Sonnet 4.6's split-all report
  (`card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6`), cut at the hybrid's snap and
  merge revision, so every figure is like for like, on three times the cards.

## How it is measured

`scripts/compare_card_span_reports.py` pairs the two arms on the cards both hold. Each card's
difference is the candidate's score less the baseline's on the same card, and the estimate is their
mean, which is the difference of the two macro headlines. The 95% interval is the percentile interval
of 10,000 bootstrap resamples of the articles (cards cut from one article move together), drawn from
the fixed seed 20261215, so the same reports always give the same interval. A difference is
*resolved* when its interval excludes 0. Each arm holds one sample per card here: the committed
reports are one recording each, and a replay is not a second sample.

Beside the existing character-level metrics, none of which changed: underline F1 (from the same
counts as underline precision and recall), token-level selection and underline F1 (a word counts as
marked when at least half its characters are), the underline ratio (the share of its own selection a
model underlines, over the coach's share on the same card), a breakdown by card type with the
model's own `argument_role` guess scored against the type, and extraction miss (how much of the
coach's card text, read from its `team-card.docx`, the snapshot does not hold at all).

**Selection F1 before markup** (v1-e09-t38) is one more row, below selection F1. A card whose card.markup answer
was refused scores 0 on every metric, its selection too. This row scores that card on the selection it was cut from.
A card whose card.select answer was refused, or did not support its need, still scores 0, and every other card scores
the same in both rows. The row is there only when every report compared has the figure. A report made before
2026-12-28 has none, and one line then names the reports without it. No rule and no gate reads it: which of the two a
card.select rule reads is the PM's to say in each task.

The card types (`tests/evals/card_spans/card_types.json`) are the coach's, confirmed on 2026-12-14:
26 of the session's proposals as they stood, and five changed (`ld-006` and `pf-035` to
internal-link, `pf-010` and `pf-022` to answers, `pf-014` to uniqueness). The coach kept `policy-015`
as answers, noting that its type depends on which safeguards the card is about. On the 30 cards there
are 3 uniqueness, 6 link, 5 internal-link, 7 impact and 9 answers cards, and no kritik card.

The two runs, from the worktree on the operator's Mac (about 15 seconds each):

```bash
uv run scripts/compare_card_span_reports.py --baseline tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json --candidate tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json --split held-out --detail ~/.debate-intelligence/golden-eval --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

```bash
uv run scripts/compare_card_span_reports.py --baseline tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json --candidate tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json --detail ~/.debate-intelligence/golden-eval --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

Without `--detail` and `--snapshots` the script reads the committed reports alone and gives the
character-level rows, the underline ratio and the by-type scores; CI can run that form.

## What it shows

* **Neither difference is resolved.** On the 10 held-out cards the hybrid's selection F1 is 0.569
  against 0.535, +0.034 with an interval of -0.028 to +0.116; on all 30, +0.022 (-0.054 to +0.099).
  The headline gain cannot be told apart from the cards the split happened to draw.
* **Underline recall is down, nearly resolved.** -0.071 on held-out (-0.169 to +0.016) and -0.080 on
  all 30 (-0.177 to +0.007). Underline F1 moves less (-0.028 and -0.020), since the hybrid's underline
  precision holds.
* **Token-level F1 agrees with character-level** within 0.003 on every paired row: long words do not
  distort the character figures on this corpus (single types, with one to eight cards, differ more).
* **Both models underline more densely than the coach.** The coach underlines a median 0.414 of the
  selection (0.369 on held-out); Sonnet 4.6 0.509 and the hybrid 0.526, about 1.45 and 1.49 times the
  coach's share on the same card.
* **The model's own role guess names the coach's type on 11 of the 21 cards whose type it has a
  role for** (0.524), in both arms. It never guesses `internal_link`: Sonnet 4.6 calls the 5
  internal-link cards `impact` (3) or `link` (2), the hybrid `link` (5). For the 9 answers cards, which
  no role names, it guesses `link` (5) or `uniqueness` (4).
* **By type,** on all 30 cards, link cards select worst (selection F1 0.344 baseline, 0.398 hybrid;
  6 cards). Internal-link cards select best under Sonnet 4.6 (0.702; 5 cards) and lose most under the
  hybrid (0.615); answers cards gain most (0.540 to 0.620; 9 cards). With 3 to 9 cards a type, no
  difference between types is established.
* **Extraction miss is 0** on all 30 cards (0 of 118,560 coach characters). That is by
  construction: `label_golden_card.py` refuses any case whose card text its snapshot does not hold,
  and v1-e09-t01 retired those cases (13 of them, 5 measured in round 3 with 134 to 3,208 characters
  missing), whose team cards were never committed. The metric is in place for a re-derived snapshot
  (v1-e09-t21), but on today's 31 cases it can only show a regression, never an improvement.

## Held-out: the hybrid against Sonnet 4.6's held-out report

Baseline: `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out`. Candidate: `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6`.

10 cards both arms hold, from 10 articles. Samples per card: baseline 1, candidate 1. Only the baseline holds: none; only the candidate: none. Each interval is the 95% percentile interval of 10000 resamples of the articles, seed 20261215; a difference is resolved when its interval excludes 0.

| Metric | Cards | Baseline | Candidate | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|
| Selection F1 | 10 | 0.535 | 0.569 | +0.034 | -0.028 to +0.116 | no |
| Underline R | 10 | 0.421 | 0.350 | -0.071 | -0.169 to +0.016 | no |
| Underline F1 | 10 | 0.404 | 0.376 | -0.028 | -0.100 to +0.053 | no |
| Token selection F1 | 10 | 0.533 | 0.566 | +0.033 | -0.030 to +0.115 | no |
| Token underline F1 | 10 | 0.403 | 0.375 | -0.028 | -0.104 to +0.056 | no |

Underline ratio, the median over the cards: the share of its own selection each underlines, and the model's share over the coach's on the same card (1 is as dense as the coach).

| Who | Underlined share of the selection | Over the coach's |
|---|---|---|
| Coach | 0.369 | 1 |
| Baseline | 0.397 | 1.411 |
| Candidate | 0.529 | 1.337 |

By card type: 10 of 10 cards' types confirmed by the coach. Each cell is the mean over the type's cards.

| Baseline: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 2 | 2 | 0.640 | 0.636 | 0.638 | 0.381 | 0.262 | 0.307 | 0.629 | 0.312 | 1 of 2 |
| link | 2 | 2 | 0.502 | 0.311 | 0.300 | 0.465 | 0.442 | 0.400 | 0.292 | 0.392 | 2 of 2 |
| internal-link | 2 | 2 | 1.000 | 0.314 | 0.445 | 0.726 | 0.612 | 0.663 | 0.443 | 0.672 | 0 of 2 |
| impact | 3 | 3 | 0.748 | 0.756 | 0.647 | 0.308 | 0.307 | 0.299 | 0.655 | 0.292 | 1 of 3 |
| answers | 1 | 1 | 0.778 | 0.548 | 0.643 | 0.289 | 0.657 | 0.402 | 0.642 | 0.397 | 0 of 0 |

| Candidate: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 2 | 2 | 0.740 | 0.620 | 0.669 | 0.413 | 0.309 | 0.354 | 0.660 | 0.359 | 1 of 2 |
| link | 2 | 2 | 0.435 | 0.288 | 0.261 | 0.368 | 0.394 | 0.307 | 0.254 | 0.296 | 2 of 2 |
| internal-link | 2 | 2 | 1.000 | 0.313 | 0.434 | 0.796 | 0.403 | 0.526 | 0.432 | 0.541 | 0 of 2 |
| impact | 3 | 3 | 0.948 | 0.734 | 0.751 | 0.378 | 0.316 | 0.337 | 0.755 | 0.326 | 0 of 3 |
| answers | 1 | 1 | 0.998 | 0.548 | 0.708 | 0.425 | 0.340 | 0.378 | 0.705 | 0.377 | 0 of 0 |

The model's own argument_role guess against the card's type:

* baseline: the guess names the card's type on 4 of the 9 cards whose type the model has a role for (0.444); 1 answers or kritik cards, which no role names; 0 with no answer to guess from.
* candidate: the guess names the card's type on 3 of the 9 cards whose type the model has a role for (0.333); 1 answers or kritik cards, which no role names; 0 with no answer to guess from.

| Baseline: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 1 | 1 | 0 | 0 |
| link | 0 | 2 | 0 | 0 |
| internal-link | 0 | 1 | 0 | 1 |
| impact | 0 | 2 | 0 | 1 |
| answers | 0 | 1 | 0 | 0 |

| Candidate: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 1 | 1 | 0 | 0 |
| link | 0 | 2 | 0 | 0 |
| internal-link | 0 | 2 | 0 | 0 |
| impact | 0 | 3 | 0 | 0 |
| answers | 0 | 1 | 0 | 0 |

Extraction miss: 0 of the coach's 55797 scored characters on these cards are not in their snapshot at all (0.0000).

| Cases | Coach characters | Missing | Share |
|---|---|---|---|
| ld-007 | 2225 | 0 | 0.0000 |
| ld-011 | 2432 | 0 | 0.0000 |
| ld-015 | 1159 | 0 | 0.0000 |
| pf-001 | 2885 | 0 | 0.0000 |
| pf-003 | 7911 | 0 | 0.0000 |
| pf-014 | 3174 | 0 | 0.0000 |
| pf-021 | 23555 | 0 | 0.0000 |
| pf-035 | 3593 | 0 | 0.0000 |
| policy-002, policy-016 | 7972 | 0 | 0.0000 |
| policy-005 | 891 | 0 | 0.0000 |

## All 30 cards: the hybrid against Sonnet 4.6, like for like

Baseline: `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6`. Candidate: `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6`.

30 cards both arms hold, from 30 articles. Samples per card: baseline 1, candidate 1. Only the baseline holds: none; only the candidate: none. Each interval is the 95% percentile interval of 10000 resamples of the articles, seed 20261215; a difference is resolved when its interval excludes 0.

| Metric | Cards | Baseline | Candidate | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|
| Selection F1 | 30 | 0.521 | 0.543 | +0.022 | -0.054 to +0.099 | no |
| Underline R | 30 | 0.413 | 0.333 | -0.080 | -0.177 to +0.007 | no |
| Underline F1 | 30 | 0.361 | 0.341 | -0.020 | -0.071 to +0.030 | no |
| Token selection F1 | 30 | 0.519 | 0.543 | +0.023 | -0.052 to +0.101 | no |
| Token underline F1 | 30 | 0.358 | 0.343 | -0.015 | -0.067 to +0.035 | no |

Underline ratio, the median over the cards: the share of its own selection each underlines, and the model's share over the coach's on the same card (1 is as dense as the coach).

| Who | Underlined share of the selection | Over the coach's |
|---|---|---|
| Coach | 0.414 | 1 |
| Baseline | 0.509 | 1.446 |
| Candidate | 0.526 | 1.492 |

By card type: 30 of 30 cards' types confirmed by the coach. Each cell is the mean over the type's cards.

| Baseline: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 3 | 3 | 0.473 | 0.757 | 0.507 | 0.319 | 0.510 | 0.315 | 0.504 | 0.318 | 2 of 3 |
| link | 6 | 6 | 0.748 | 0.275 | 0.344 | 0.412 | 0.287 | 0.297 | 0.342 | 0.296 | 5 of 6 |
| internal-link | 5 | 5 | 0.972 | 0.632 | 0.702 | 0.551 | 0.581 | 0.556 | 0.700 | 0.552 | 0 of 5 |
| impact | 7 | 7 | 0.796 | 0.533 | 0.526 | 0.405 | 0.355 | 0.319 | 0.532 | 0.317 | 4 of 7 |
| answers | 9 | 9 | 0.616 | 0.572 | 0.540 | 0.333 | 0.415 | 0.344 | 0.533 | 0.337 | 0 of 0 |

| Candidate: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 3 | 3 | 0.493 | 0.414 | 0.446 | 0.276 | 0.206 | 0.236 | 0.440 | 0.239 | 2 of 3 |
| link | 6 | 6 | 0.780 | 0.313 | 0.398 | 0.408 | 0.293 | 0.301 | 0.398 | 0.305 | 6 of 6 |
| internal-link | 5 | 5 | 0.958 | 0.517 | 0.615 | 0.595 | 0.403 | 0.466 | 0.618 | 0.469 | 0 of 5 |
| impact | 7 | 7 | 0.905 | 0.509 | 0.559 | 0.443 | 0.343 | 0.336 | 0.565 | 0.335 | 3 of 7 |
| answers | 9 | 9 | 0.777 | 0.532 | 0.620 | 0.354 | 0.355 | 0.338 | 0.615 | 0.338 | 0 of 0 |

The model's own argument_role guess against the card's type:

* baseline: the guess names the card's type on 11 of the 21 cards whose type the model has a role for (0.524); 9 answers or kritik cards, which no role names; 0 with no answer to guess from.
* candidate: the guess names the card's type on 11 of the 21 cards whose type the model has a role for (0.524); 9 answers or kritik cards, which no role names; 0 with no answer to guess from.

| Baseline: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 2 | 1 | 0 | 0 |
| link | 0 | 5 | 0 | 1 |
| internal-link | 0 | 2 | 0 | 3 |
| impact | 0 | 3 | 0 | 4 |
| answers | 4 | 5 | 0 | 0 |

| Candidate: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 2 | 1 | 0 | 0 |
| link | 0 | 6 | 0 | 0 |
| internal-link | 0 | 5 | 0 | 0 |
| impact | 0 | 4 | 0 | 3 |
| answers | 4 | 5 | 0 | 0 |

Extraction miss: 0 of the coach's 118560 scored characters on these cards are not in their snapshot at all (0.0000).

| Cases | Coach characters | Missing | Share |
|---|---|---|---|
| ld-003 | 5638 | 0 | 0.0000 |
| ld-006 | 3486 | 0 | 0.0000 |
| ld-007 | 2225 | 0 | 0.0000 |
| ld-009 | 1876 | 0 | 0.0000 |
| ld-011 | 2432 | 0 | 0.0000 |
| ld-013 | 1382 | 0 | 0.0000 |
| ld-015 | 1159 | 0 | 0.0000 |
| ld-016 | 5411 | 0 | 0.0000 |
| ld-017 | 10736 | 0 | 0.0000 |
| pf-001 | 2885 | 0 | 0.0000 |
| pf-003 | 7911 | 0 | 0.0000 |
| pf-004 | 3462 | 0 | 0.0000 |
| pf-008 | 4044 | 0 | 0.0000 |
| pf-010 | 3726 | 0 | 0.0000 |
| pf-011 | 2171 | 0 | 0.0000 |
| pf-014 | 3174 | 0 | 0.0000 |
| pf-021 | 23555 | 0 | 0.0000 |
| pf-022 | 1019 | 0 | 0.0000 |
| pf-024 | 6814 | 0 | 0.0000 |
| pf-026 | 642 | 0 | 0.0000 |
| pf-027 | 766 | 0 | 0.0000 |
| pf-033 | 1826 | 0 | 0.0000 |
| pf-035 | 3593 | 0 | 0.0000 |
| policy-002, policy-016 | 7972 | 0 | 0.0000 |
| policy-003 | 2613 | 0 | 0.0000 |
| policy-005 | 891 | 0 | 0.0000 |
| policy-006 | 1948 | 0 | 0.0000 |
| policy-011 | 1573 | 0 | 0.0000 |
| policy-014 | 2093 | 0 | 0.0000 |
| policy-015 | 1537 | 0 | 0.0000 |
