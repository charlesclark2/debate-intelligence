<!-- docs-index: Worked examples in card.select on the 20 dev cards: two arms, the rule's reading, and each card -->
# Worked examples in card.select

`v1-e09-t19`, recorded 2026-12-26. **Neither arm passes, so neither is marked up or recorded on held-out.** Dev stays on `card.select` 1.4.0.

* **1.7.0 fails conditions 1, 4, 5 and 8.** It gains too little on the longer cards and makes the shorter ones worse.
* **1.8.0 fails conditions 4 and 8.** It meets every condition on the longer cards, but the shorter ones get worse and `policy-011` is cut too short.
* **1.8.0's gain is not proof that its length line works.** The line was never tested without the examples, and most of the gain is two cards, `ld-017` and `pf-024`.
* **The uniqueness paragraph is not settled either way.** There is one dev uniqueness card. The paragraph stays unused until there are more.

## How it was done

* **What was tried:** 1.7.0 shows a typed card three invented examples. 1.8.0 has those and a new line on length. In both, the uniqueness and answers paragraphs also changed.
* **How it was measured:** Sonnet 5.5 at effort high, three samples of the 20 dev cards for each arm, on the cuts alone. The baseline is 1.4.0's samples 4 to 6.
* **The rule** was fixed before the recording, in [`worked_examples_rule.py`](../../tests/evals/card_spans/worked_examples_rule.py). The reports it read are in [`tests/evals/baselines/card_cuts`](../../tests/evals/baselines/card_cuts).
* **It cost $2.97:** $0.10 for 1.6.0 on `pf-027`, $1.46 for 1.7.0 and $1.42 for 1.8.0.

"Inside" is the share of the coach's underlining that the cut holds. Intervals are 95%, over the cards.

## 1.7.0

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | Longer: underlining inside up by 0.10 or more | 0.635 to 0.700: +0.064 | no |
| 1, ruled end | Longer: underlining inside up by 0.10 or more | 0.672 to 0.735: +0.062 | no |
| 2 | Longer: precision down by at most 0.05 | 0.944 to 0.949: +0.005 | yes |
| 3 | Longer: F1 up by 0.05 or more | 0.640 to 0.694: +0.053 | yes |
| 3, ruled end | Longer: F1 up by 0.05 or more | 0.656 to 0.707: +0.051 | yes |
| 4 | Shorter: precision up by 0.08 or more, and F1 not below | precision 0.782 to 0.710: -0.072; F1 0.773 to 0.693: -0.079 | no |
| 5 | Without the card that gains most, inside up by 0.05 or more | +0.041 | no |
| 5, ruled end | Without the card that gains most, inside up by 0.05 or more | +0.039 | no |
| 6, passages | Every cut one unbroken passage of whole paragraphs, holding all the answer named | 0 that are not | yes |
| 6, refusals | At most 2 cuts refused | 0 refused | yes |
| 8 | Each card right today: F1 down by at most 0.10 on average and 0.20 in one sample | ld-013 1.000 to 0.764: -0.236, worst 0.764; ld-016 1.000 to 0.986: -0.014, worst 0.958; pf-004 0.973 to 0.973: +0.000, worst 0.973; pf-011 0.926 to 0.926: +0.000, worst 0.926; policy-006 1.000 to 1.000: +0.000, worst 1.000; policy-011 0.995 to 0.995: +0.000, worst 0.995 | no |

| Reported, not judged | Cards | Inside (95%) | Precision (95%) | F1 (95%) |
|---|---|---|---|---|
| All cards | 20 | 0.796 to 0.774: -0.023 (-0.144 to +0.057) | 0.863 to 0.830: -0.033 (-0.086 to +0.008) | 0.706 to 0.693: -0.013 (-0.076 to +0.043) |
| Longer | 10 | 0.635 to 0.700: +0.064 (+0.014 to +0.122) | 0.944 to 0.949: +0.005 (-0.012 to +0.029) | 0.640 to 0.694: +0.053 (-0.012 to +0.115) |
| Shorter | 10 | 0.957 to 0.848: -0.109 (-0.321 to +0.018) | 0.782 to 0.710: -0.072 (-0.161 to +0.007) | 0.773 to 0.693: -0.079 (-0.169 to -0.001) |
| answers | 8 | 0.894 to 0.776: -0.118 (-0.383 to +0.031) | 0.777 to 0.765: -0.011 (-0.085 to +0.056) | 0.756 to 0.706: -0.049 (-0.157 to +0.035) |
| impact | 4 | 0.614 to 0.674: +0.060 (-0.087 to +0.208) | 1.000 to 0.961: -0.039 (-0.110 to -0.001) | 0.578 to 0.614: +0.036 (-0.121 to +0.194) |
| internal-link | 3 | 0.931 to 0.970: +0.038 (+0.000 to +0.115) | 0.954 to 0.827: -0.127 (-0.382 to +0.000) | 0.893 to 0.858: -0.035 (-0.236 to +0.133) |
| link | 4 | 0.631 to 0.665: +0.034 (+0.000 to +0.090) | 0.977 to 0.966: -0.010 (-0.031 to +0.000) | 0.664 to 0.688: +0.024 (+0.000 to +0.061) |
| uniqueness | 1 | 1.000 to 1.000: +0.000 (+0.000 to +0.000) | 0.278 to 0.278: +0.000 (+0.000 to +0.000) | 0.436 to 0.436: +0.000 (+0.000 to +0.000) |

Baseline: 60 cuts, median 362 words, longest 878; 77 words a cut outside the coach's card, 100 or more in 11; $0.0224 a card
1.7.0: 60 cuts, median 368 words, longest 1229; 75 words a cut outside the coach's card, 100 or more in 13; $0.0244 a card

## 1.8.0

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | Longer: underlining inside up by 0.10 or more | 0.635 to 0.825: +0.190 | yes |
| 1, ruled end | Longer: underlining inside up by 0.10 or more | 0.672 to 0.857: +0.184 | yes |
| 2 | Longer: precision down by at most 0.05 | 0.944 to 0.907: -0.037 | yes |
| 3 | Longer: F1 up by 0.05 or more | 0.640 to 0.748: +0.108 | yes |
| 3, ruled end | Longer: F1 up by 0.05 or more | 0.656 to 0.756: +0.100 | yes |
| 4 | Shorter: precision up by 0.08 or more, and F1 not below | precision 0.782 to 0.758: -0.024; F1 0.773 to 0.710: -0.063 | no |
| 5 | Without the card that gains most, inside up by 0.05 or more | +0.117 | yes |
| 5, ruled end | Without the card that gains most, inside up by 0.05 or more | +0.111 | yes |
| 6, passages | Every cut one unbroken passage of whole paragraphs, holding all the answer named | 0 that are not | yes |
| 6, refusals | At most 2 cuts refused | 0 refused | yes |
| 8 | Each card right today: F1 down by at most 0.10 on average and 0.20 in one sample | ld-013 1.000 to 1.000: +0.000, worst 1.000; ld-016 1.000 to 0.958: -0.042, worst 0.958; pf-004 0.973 to 0.973: +0.000, worst 0.973; pf-011 0.926 to 0.926: +0.000, worst 0.926; policy-006 1.000 to 1.000: +0.000, worst 1.000; policy-011 0.995 to 0.762: -0.233, worst 0.762 | no |

| Reported, not judged | Cards | Inside (95%) | Precision (95%) | F1 (95%) |
|---|---|---|---|---|
| All cards | 20 | 0.796 to 0.837: +0.041 (-0.083 to +0.168) | 0.863 to 0.832: -0.031 (-0.068 to +0.002) | 0.706 to 0.729: +0.023 (-0.058 to +0.119) |
| Longer | 10 | 0.635 to 0.825: +0.190 (+0.054 to +0.366) | 0.944 to 0.907: -0.037 (-0.096 to +0.007) | 0.640 to 0.748: +0.108 (-0.020 to +0.274) |
| Shorter | 10 | 0.957 to 0.849: -0.108 (-0.267 to +0.012) | 0.782 to 0.758: -0.024 (-0.074 to +0.023) | 0.773 to 0.710: -0.063 (-0.135 to +0.004) |
| answers | 8 | 0.894 to 0.828: -0.066 (-0.282 to +0.115) | 0.777 to 0.736: -0.041 (-0.114 to +0.027) | 0.756 to 0.684: -0.071 (-0.154 to +0.007) |
| impact | 4 | 0.614 to 0.884: +0.270 (-0.077 to +0.632) | 1.000 to 0.917: -0.083 (-0.160 to -0.005) | 0.578 to 0.784: +0.206 (-0.121 to +0.534) |
| internal-link | 3 | 0.931 to 0.970: +0.038 (+0.000 to +0.115) | 0.954 to 0.954: +0.000 (+0.000 to +0.000) | 0.893 to 0.937: +0.044 (+0.000 to +0.133) |
| link | 4 | 0.631 to 0.668: +0.037 (-0.012 to +0.090) | 0.977 to 0.987: +0.010 (+0.000 to +0.031) | 0.664 to 0.680: +0.016 (-0.048 to +0.074) |
| uniqueness | 1 | 1.000 to 1.000: +0.000 (+0.000 to +0.000) | 0.278 to 0.278: +0.000 (+0.000 to +0.000) | 0.436 to 0.436: +0.000 (+0.000 to +0.000) |

Baseline: 60 cuts, median 362 words, longest 878; 77 words a cut outside the coach's card, 100 or more in 11; $0.0224 a card
1.8.0: 60 cuts, median 365 words, longest 2441; 118 words a cut outside the coach's card, 100 or more in 15; $0.0236 a card

## The longer cards

| Card | Type | F1 on 1.4.0 | 1.7.0 | 1.8.0 | Words outside the coach's card, a cut: 1.4.0 | 1.7.0 | 1.8.0 |
|---|---|---|---|---|---|---|---|
| `ld-003` | link | 0.310 | 0.310 (+0.000) | 0.233 (-0.077) | 0 | 0 | 0 |
| `ld-006` | internal-link | 0.753 | 0.885 (+0.133) | 0.885 (+0.133) | 0 | 0 | 0 |
| `ld-016` | link | 0.837 | 0.851 (+0.014) | 0.878 (+0.041) | 0 | 0 | 0 |
| `ld-017` | impact | 0.192 | 0.336 (+0.145) | 0.904 (+0.712) | 0 | 1 | 421 |
| `pf-004` | link | 0.973 | 0.973 (+0.000) | 0.973 (+0.000) | 38 | 38 | 38 |
| `pf-008` | link | 0.536 | 0.618 (+0.081) | 0.636 (+0.099) | 18 | 35 | 0 |
| `pf-010` | answers | 0.493 | 0.344 (-0.149) | 0.447 (-0.047) | 0 | 0 | 0 |
| `pf-011` | internal-link | 0.926 | 0.926 (+0.000) | 0.926 (+0.000) | 60 | 60 | 60 |
| `pf-024` | impact | 0.639 | 0.883 (+0.244) | 0.995 (+0.356) | 0 | 9 | 14 |
| `policy-003` | answers | 0.742 | 0.810 (+0.068) | 0.607 (-0.135) | 254 | 152 | 703 |

## The shorter cards

| Card | Type | F1 on 1.4.0 | 1.7.0 | 1.8.0 | Words outside the coach's card, a cut: 1.4.0 | 1.7.0 | 1.8.0 |
|---|---|---|---|---|---|---|---|
| `ld-009` | answers | 0.922 | 0.994 (+0.072) | 0.995 (+0.074) | 2 | 5 | 3 |
| `ld-013` | internal-link | 1.000 | 0.764 (-0.236) | 1.000 (+0.000) | 0 | 137 | 0 |
| `pf-022` | answers | 0.903 | 0.977 (+0.074) | 0.977 (+0.074) | 32 | 0 | 0 |
| `pf-026` | answers | 0.366 | 0.000 (-0.366) | 0.122 (-0.244) | 435 | 237 | 303 |
| `pf-027` | uniqueness | 0.436 | 0.436 (+0.000) | 0.436 (+0.000) | 348 | 348 | 348 |
| `pf-033` | impact | 0.847 | 0.787 (-0.060) | 0.787 (-0.060) | 0 | 49 | 49 |
| `policy-006` | answers | 1.000 | 1.000 (+0.000) | 1.000 (+0.000) | 1 | 1 | 1 |
| `policy-011` | answers | 0.995 | 0.995 (+0.000) | 0.762 (-0.233) | 2 | 2 | 2 |
| `policy-014` | impact | 0.634 | 0.451 (-0.183) | 0.451 (-0.183) | 0 | 0 | 0 |
| `policy-015` | answers | 0.624 | 0.529 (-0.095) | 0.564 (-0.060) | 347 | 424 | 424 |

## The uniqueness paragraph alone

1.6.0 is 1.4.0 with only the new uniqueness paragraph. `pf-027` is the one dev uniqueness card.

| pf-027 on card.select | Precision | F1 | Words, each sample |
|---|---|---|---|
| 1.4.0 | 0.278 | 0.436 | 489, 489, 489 |
| 1.6.0 | 0.000 | 0.000 | 616, 616, 616 |
| 1.7.0 | 0.278 | 0.436 | 489, 489, 489 |
| 1.8.0 | 0.278 | 0.436 | 489, 489, 489 |

On 1.6.0 the cut missed the coach's card completely, in all three samples: it took paragraphs 15 to 20, and the coach's card is paragraph 1. With the examples added it went back to 1 to 4, as on 1.4.0.

## Answers cards that ran past the proof

These cuts end after the coach's last paragraph:

| Card | Coach's card | 1.4.0 | 1.7.0 | 1.8.0 |
|---|---|---|---|---|
| `policy-003` | 41 to 47 | Past it in two samples | To 51 in one sample | To 51 in all three |
| `pf-026` | 1 to 3 | 1 to 10 | 8 to 10 in all three | 8 to 10 in two, 1 to 10 in one |
