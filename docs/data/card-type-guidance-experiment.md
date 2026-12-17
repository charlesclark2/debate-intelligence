<!-- docs-index: card.select 1.4.0's cutting guidance by card type, paired against 1.2.0 at high over three samples each on the golden cards, with the go rule applied (v1-e09-t17) -->
# Card span evaluation: cutting guidance by card type (card.select 1.4.0 against 1.2.0)

Recorded by `v1-e09-t17-card-type-guidance-oracle-experiment` on 2026-12-17. The operator made six
recordings on the dev profile, three pairs. Every figure below comes from offline replays of them,
committed in `tests/evals/baselines/card_spans/` as `…__sample-1` to `…__sample-3`. Everything here is
scores, counts, card types and case IDs; there is no card or article text.

## What was recorded

Both arms run dev's configuration: card.select on Sonnet 5.5 (`anthropic_api`) at effort high, and
card.markup 1.1.0 on Sonnet 4.6 (Bedrock). They differ only in the card.select version:

* **Guidance:** card.select 1.4.0. That is 1.2.0's text, plus one block in the user turn naming the card's type, that type's
  coach-approved paragraph, and the coach's rule for every type (one continuous passage of whole
  paragraphs). The type is the coach's confirmed type from `tests/evals/card_spans/card_types.json`,
  never a guess.
* **Baseline:** card.select 1.2.0, exactly what dev cuts with.

Three samples per arm, each a `--split all` recording of the 30 cards into its own cassette root, all on
the markup answer schema since v1-e09-t13. Each day's two recordings ran back to back, and the order
alternated (the PM's rulings Q13 A, Q14 A and Q16 A):

| Sample | Recorded (CST, the cassettes' first and last file) | Order | Guidance: calls, repairs, cost | Baseline: calls, repairs, cost |
|---|---|---|---|---|
| 1 | 2026-12-17, 00:27 to 00:42 | guidance first | 63, 3, $1.9794 | 67, 7, $1.5859 |
| 2 | 2026-12-17, 01:00 to 01:13 | baseline first | 67, 7, $1.6348 | 67, 7, $1.5831 |
| 3 | 2026-12-17, 11:34 to 11:48 | guidance first | 66, 6, $1.7910 | 68, 8, $1.7757 |

Together $10.3499. Every repair was card.markup's, on the schema since v1-e09-t13
(`cb8da636…4007`); none was card.select's. `unsupported_text_rate` is 0.000 in all six. Every
recording replayed offline and reproduced, and each committed report is pinned as reproducing.

**Refused cards** (each `MODEL_OUTPUT_INVALID` after a failed card.markup repair; a refusal scores 0):

* guidance: `pf-001` (sample 1, held-out), `pf-004` (sample 1, dev), `ld-009` (sample 3, dev);
* baseline: `ld-009` and `pf-026` (sample 2, both dev).

## How it is measured

`scripts/compare_card_span_reports.py`, three reports per arm (`tests/evals/card_spans/paired_comparison.py`):

* each card is scored as the mean of its three samples;
* the difference is taken card by card;
* the 95% interval comes from 10,000 resamples of the articles, seed 20261215;
* a difference is resolved when its interval excludes 0;
* the by-type rows use the coach's confirmed types.

**The go rule** (the PM's ruling Q1 B, 2026-12-15) is go when all three hold:

1. the mean selection F1 difference over the 30 cards is above 0;
2. no type's mean selection F1 is worse by more than 0.05;
3. underline F1 over the 30 cards is not resolved worse (its interval is not wholly below 0).

## The rule, applied: go

| Clause | Measured | Holds |
|---|---|---|
| Mean selection F1 difference over the 30 cards above 0 | +0.068 (−0.015 to +0.145) | yes |
| No type's mean selection F1 worse by more than 0.05 | uniqueness −0.026, the only type worse; link +0.090, internal-link +0.028, impact +0.165, answers +0.032 | yes |
| Underline F1 not resolved worse | +0.003 (−0.056 to +0.066) | yes |

**Go.** The selection gain is not resolved over the 30 cards. Q1 B was chosen so that a real gain of a
few hundredths, which 30 cards may not resolve, could still go. The rule decides whether to build the
wiring; the promotion gate still decides any promotion.

### What the rule does not read

* **Dev against held-out.** The guidance paragraphs were drafted from the dev cards' figures, so the
  10 held-out cards are the out-of-sample read. On them the gain does not appear:

  | Split | Metric | Cards | Baseline | Guidance | Difference | 95% interval | Resolved |
  |---|---|---|---|---|---|---|---|
  | dev | Selection F1 | 20 | 0.557 | 0.674 | +0.117 | +0.044 to +0.199 | yes |
  | dev | Underline R | 20 | 0.356 | 0.385 | +0.028 | -0.065 to +0.141 | no |
  | dev | Underline F1 | 20 | 0.356 | 0.373 | +0.017 | -0.053 to +0.101 | no |
  | held-out | Selection F1 | 10 | 0.592 | 0.563 | -0.029 | -0.217 to +0.107 | no |
  | held-out | Underline R | 10 | 0.317 | 0.296 | -0.021 | -0.126 to +0.059 | no |
  | held-out | Underline F1 | 10 | 0.355 | 0.331 | -0.024 | -0.136 to +0.064 | no |

* **One held-out card makes the held-out fall.** `pf-014`, a uniqueness card, falls −0.771. In two of
  its three guidance samples, card.select cut an 8,849-character stretch that shares no character with
  the coach's 3,174-character card (selection precision and recall both 0). The third shares 1,860
  characters (F1 0.656). Every baseline sample cut the coach's card (F1 1.0, 1.0, 0.970). Without it,
  the other nine held-out cards average +0.053, and eight of the ten are level or better. With refused
  samples left out of each card's mean (a check, not the rule), held-out is −0.007 and dev +0.122.
* **Uniqueness, by split.** Dev's one uniqueness card gains +0.436. Held-out's two are −0.257 together:
  `pf-014` −0.771 and `ld-011` +0.257. Three cards cannot say which way the uniqueness paragraph
  pulls.
* **Underline by type.** Answers' underline F1 falls 0.052 (0.430 to 0.378) and link's 0.014.
  Uniqueness rises 0.077, impact 0.050 and internal-link 0.014. The rule reads underline over the 30
  cards only.
* **The underline ratio moves to the coach's.** Over the coach's own share, the baseline underlines
  1.200 of the coach's density and the guidance arm 0.994.
* **The model's own role names the type it was given.** Given the type, card.select's `argument_role`
  matches it on 63 of 63 typed cards, against 29 of 63 for the baseline, which is not given one.

## Known limits (PM ruling Q17 A, 2026-12-17)

The PM ruled go, as Q1 B says, and recorded two readings as known limits of 1.4.0. Neither changes
the verdict; both are what a later revision starts from.

* **Held-out does not show the gain.** Held-out selection F1 is −0.029 (−0.217 to +0.107). One card
  makes it: `pf-014`, a uniqueness card, falls −0.771. The other nine held-out cards average +0.053.
* **Answers' underlining is a little worse.** Answers' underline F1 falls 0.052 (0.430 to 0.378). The
  rule reads underline over the 30 cards only, where it is +0.003.

### The coach's answer on `pf-014`

Asked where a uniqueness card's "first coherent part of the article" begins, the coach answered: it
begins where the first claim or warrant the card uses is made, not necessarily at the article's
opening. On `pf-014`, guidance samples 1 and 3 both cut characters 1,630 to 12,112 of the snapshot,
near the article's opening. The coach's card and every baseline cut start past character 124,000.
The answer rules that reading out.

1.4.0's uniqueness paragraph is not revised in v1-e09-t17. Revising it to the coach's answer is a
follow-up for v1-e09-t19 or v1-e09-t25, which the PM assigns in the next batch.

## All 30 cards

30 cards both arms hold, from 30 articles. Samples per card: baseline 3, candidate 3. Only the baseline holds: none; only the candidate: none. Each interval is the 95% percentile interval of 10000 resamples of the articles, seed 20261215; a difference is resolved when its interval excludes 0.

| Metric | Cards | Baseline | Candidate | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|
| Selection F1 | 30 | 0.568 | 0.637 | +0.068 | -0.015 to +0.145 | no |
| Underline R | 30 | 0.343 | 0.355 | +0.012 | -0.058 to +0.091 | no |
| Underline F1 | 30 | 0.356 | 0.359 | +0.003 | -0.056 to +0.066 | no |

Underline ratio, the median over the cards: the share of its own selection each underlines, and the model's share over the coach's on the same card (1 is as dense as the coach).

| Who | Underlined share of the selection | Over the coach's |
|---|---|---|
| Coach | 0.414 | 1 |
| Baseline | 0.449 | 1.200 |
| Candidate | 0.363 | 0.994 |

By card type: 30 of 30 cards' types confirmed by the coach. Each cell is the mean over the type's cards.

| Baseline (1.2.0): type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 3 | 3 | 0.549 | 0.473 | 0.501 | 0.341 | 0.270 | 0.300 | 6 of 9 |
| link | 6 | 6 | 0.850 | 0.382 | 0.424 | 0.466 | 0.294 | 0.301 | 15 of 18 |
| internal-link | 5 | 5 | 0.972 | 0.715 | 0.754 | 0.587 | 0.413 | 0.451 | 0 of 15 |
| impact | 7 | 7 | 0.891 | 0.384 | 0.481 | 0.430 | 0.214 | 0.263 | 8 of 21 |
| answers | 9 | 9 | 0.769 | 0.648 | 0.652 | 0.432 | 0.461 | 0.430 | 0 of 0 |

| Guidance (1.4.0): type | n | Confirmed | Selection P | Selection R | Selection F1 | Underline P | Underline R | Underline F1 | Role named |
|---|---|---|---|---|---|---|---|---|---|
| uniqueness | 3 | 3 | 0.509 | 0.608 | 0.475 | 0.415 | 0.385 | 0.377 | 9 of 9 |
| link | 6 | 6 | 0.826 | 0.513 | 0.515 | 0.419 | 0.277 | 0.287 | 18 of 18 |
| internal-link | 5 | 5 | 0.972 | 0.742 | 0.783 | 0.552 | 0.434 | 0.465 | 15 of 15 |
| impact | 7 | 7 | 0.966 | 0.578 | 0.646 | 0.454 | 0.302 | 0.313 | 21 of 21 |
| answers | 9 | 9 | 0.720 | 0.783 | 0.683 | 0.387 | 0.395 | 0.378 | 0 of 0 |

The model's own argument_role guess against the card's type:

* baseline: the guess names the card's type on 29 of the 63 cards whose type the model has a role for (0.460); 27 answers or kritik cards, which no role names; 0 with no answer to guess from.
* candidate: the guess names the card's type on 63 of the 63 cards whose type the model has a role for (1.000); 27 answers or kritik cards, which no role names; 0 with no answer to guess from.

| Baseline (1.2.0): type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 6 | 3 | 0 | 0 |
| link | 2 | 15 | 1 | 0 |
| internal-link | 0 | 15 | 0 | 0 |
| impact | 0 | 9 | 4 | 8 |
| answers | 11 | 15 | 1 | 0 |

| Guidance (1.4.0): type, by the role guessed | uniqueness | link | internal_link | impact |
|---|---|---|---|---|
| uniqueness | 9 | 0 | 0 | 0 |
| link | 0 | 18 | 0 | 0 |
| internal-link | 0 | 0 | 15 | 0 |
| impact | 0 | 0 | 0 | 21 |
| answers | 7 | 18 | 2 | 0 |

## Dev (20 cards) and held-out (10 cards)

The same comparison with `--split dev` and `--split held-out`:

| Split | Metric | Cards | Baseline | Guidance | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|---|
| dev | Selection F1 | 20 | 0.557 | 0.674 | +0.117 | +0.044 to +0.199 | yes |
| dev | Underline R | 20 | 0.356 | 0.385 | +0.028 | -0.065 to +0.141 | no |
| dev | Underline F1 | 20 | 0.356 | 0.373 | +0.017 | -0.053 to +0.101 | no |
| held-out | Selection F1 | 10 | 0.592 | 0.563 | -0.029 | -0.217 to +0.107 | no |
| held-out | Underline R | 10 | 0.317 | 0.296 | -0.021 | -0.126 to +0.059 | no |
| held-out | Underline F1 | 10 | 0.355 | 0.331 | -0.024 | -0.136 to +0.064 | no |

## The commands

Each recording, from the session report's day blocks (dev profile, `--max-cost 3`):

```zsh
uv run scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample 1 --cassettes ~/.debate-intelligence/t17-type-guidance-synced/guided-sample-1/cassettes --detail ~/.debate-intelligence/t17-type-guidance-synced/detail
```

Each committed report, replayed from its recording and checked against it (`this replay reproduces the
recording`), here for the baseline's third sample:

```zsh
uv run scripts/run_card_span_eval.py --split all --select-version 1.2.0 --sample 3 --cassettes ~/.debate-intelligence/t17-type-guidance-synced/baseline-sample-3/cassettes --detail ~/.debate-intelligence/t17-type-guidance-synced/detail
```

The comparison (add `--split dev` or `--split held-out` for the split rows):

```zsh
uv run scripts/compare_card_span_reports.py --baseline tests/evals/baselines/card_spans/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1.json --baseline tests/evals/baselines/card_spans/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2.json --baseline tests/evals/baselines/card_spans/card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3.json --candidate tests/evals/baselines/card_spans/card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1.json --candidate tests/evals/baselines/card_spans/card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2.json --candidate tests/evals/baselines/card_spans/card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3.json --detail ~/.debate-intelligence/t17-type-guidance-synced/detail
```
