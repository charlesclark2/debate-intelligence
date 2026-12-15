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

The card types are the session's proposals (`tests/evals/card_spans/card_types.json`), **not yet
confirmed by the coach**: every by-type figure below is provisional until they are.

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
* **The model's own role guess names the proposed type on 14 of the 22 cards whose type it has a
  role for**, in both arms. It never guesses `internal_link` (0 of 3 internal-link cards); its usual
  guess for the 8 answers cards, which no role names, is `link` (6) or `uniqueness` (2).
* **By type,** on all 30 cards, uniqueness cards select worst (selection F1 0.187 baseline, 0.255
  hybrid; 4 cards) and answers cards best (0.704 and 0.737; 8 cards). With 3 to 8 cards a type, no
  difference between types is established, and the types await the coach.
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

By card type: 0 of 10 cards' types confirmed by the coach; the rest are proposals. Each cell is the mean over the type's cards.

| Baseline: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 1 | 0 | 0.339 | 0.370 | 0.354 | 0.100 | 0.109 | 0.104 | 0.343 | 0.116 | 1 of 1 |
| link | 3 | 0 | 0.668 | 0.375 | 0.423 | 0.556 | 0.486 | 0.481 | 0.414 | 0.481 | 2 of 3 |
| internal-link | 1 | 0 | 1.000 | 0.124 | 0.221 | 0.714 | 0.651 | 0.681 | 0.227 | 0.684 | 0 of 1 |
| impact | 3 | 0 | 0.748 | 0.756 | 0.647 | 0.308 | 0.307 | 0.299 | 0.655 | 0.292 | 1 of 3 |
| answers | 2 | 0 | 0.860 | 0.725 | 0.782 | 0.475 | 0.536 | 0.456 | 0.778 | 0.453 | 0 of 0 |

| Candidate: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 1 | 0 | 0.575 | 0.370 | 0.450 | 0.251 | 0.194 | 0.218 | 0.438 | 0.228 | 1 of 1 |
| link | 3 | 0 | 0.623 | 0.369 | 0.406 | 0.507 | 0.432 | 0.410 | 0.399 | 0.415 | 3 of 3 |
| internal-link | 1 | 0 | 1.000 | 0.094 | 0.172 | 0.809 | 0.299 | 0.436 | 0.174 | 0.430 | 0 of 1 |
| impact | 3 | 0 | 0.948 | 0.734 | 0.751 | 0.378 | 0.316 | 0.337 | 0.755 | 0.326 | 0 of 3 |
| answers | 2 | 0 | 0.952 | 0.710 | 0.798 | 0.500 | 0.382 | 0.433 | 0.793 | 0.433 | 0 of 0 |

The model's own argument_role guess against the card's type:

* baseline: the guess names the card's type on 4 of the 8 cards whose type the model has a role for (0.500); 2 answers or kritik cards, which no role names; 0 with no answer to guess from.
* candidate: the guess names the card's type on 4 of the 8 cards whose type the model has a role for (0.500); 2 answers or kritik cards, which no role names; 0 with no answer to guess from.

| Baseline: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 1 | 0 | 0 | 0 |
| link | 0 | 2 | 0 | 1 |
| internal-link | 0 | 1 | 0 | 0 |
| impact | 0 | 2 | 0 | 1 |
| answers | 0 | 2 | 0 | 0 |

| Candidate: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 1 | 0 | 0 | 0 |
| link | 0 | 3 | 0 | 0 |
| internal-link | 0 | 1 | 0 | 0 |
| impact | 0 | 3 | 0 | 0 |
| answers | 0 | 2 | 0 | 0 |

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

By card type: 0 of 30 cards' types confirmed by the coach; the rest are proposals. Each cell is the mean over the type's cards.

| Baseline: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 4 | 0 | 0.236 | 0.365 | 0.187 | 0.075 | 0.279 | 0.109 | 0.188 | 0.111 | 4 of 4 |
| link | 7 | 0 | 0.784 | 0.307 | 0.391 | 0.459 | 0.328 | 0.347 | 0.387 | 0.349 | 5 of 7 |
| internal-link | 3 | 0 | 0.954 | 0.708 | 0.716 | 0.556 | 0.648 | 0.588 | 0.718 | 0.575 | 0 of 3 |
| impact | 8 | 0 | 0.821 | 0.533 | 0.547 | 0.398 | 0.358 | 0.324 | 0.551 | 0.324 | 5 of 8 |
| answers | 8 | 0 | 0.753 | 0.745 | 0.704 | 0.457 | 0.519 | 0.450 | 0.694 | 0.443 | 0 of 0 |

| Candidate: type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Token selection F1 | Token underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 4 | 0 | 0.394 | 0.192 | 0.255 | 0.072 | 0.088 | 0.069 | 0.248 | 0.071 | 4 of 4 |
| link | 7 | 0 | 0.811 | 0.344 | 0.441 | 0.462 | 0.324 | 0.346 | 0.440 | 0.355 | 7 of 7 |
| internal-link | 3 | 0 | 0.931 | 0.568 | 0.620 | 0.585 | 0.414 | 0.460 | 0.623 | 0.458 | 0 of 3 |
| impact | 8 | 0 | 0.917 | 0.489 | 0.554 | 0.442 | 0.333 | 0.335 | 0.561 | 0.333 | 3 of 8 |
| answers | 8 | 0 | 0.863 | 0.658 | 0.737 | 0.465 | 0.433 | 0.435 | 0.733 | 0.434 | 0 of 0 |

The model's own argument_role guess against the card's type:

* baseline: the guess names the card's type on 14 of the 22 cards whose type the model has a role for (0.636); 8 answers or kritik cards, which no role names; 0 with no answer to guess from.
* candidate: the guess names the card's type on 14 of the 22 cards whose type the model has a role for (0.636); 8 answers or kritik cards, which no role names; 0 with no answer to guess from.

| Baseline: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 4 | 0 | 0 | 0 |
| link | 0 | 5 | 0 | 2 |
| internal-link | 0 | 2 | 0 | 1 |
| impact | 0 | 3 | 0 | 5 |
| answers | 2 | 6 | 0 | 0 |

| Candidate: type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 4 | 0 | 0 | 0 |
| link | 0 | 7 | 0 | 0 |
| internal-link | 0 | 3 | 0 | 0 |
| impact | 0 | 5 | 0 | 3 |
| answers | 2 | 6 | 0 | 0 |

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
