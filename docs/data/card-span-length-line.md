<!-- docs-index: The length line alone in card.select 1.9.0 on the dev cards: the rule's reading, each cut's paragraphs, and each type -->
# The length line alone in card.select

`v1-e09-t61`, recorded 2026-12-27. **1.9.0 misses on dev, so it is pinned nowhere and is not marked up, tried on real cuts or recorded on held-out.** Dev stays on `card.select` 1.4.0.

* **It misses conditions 1, 2, 3, 3b, 5, 6 and 6c.** It meets condition 4, on the cards that are right today, and 6b.
* **It helped two impact cards and nothing else much.** `pf-024` is now whole, and `ld-017` is far longer in two samples of three.
* **It made both faults worse elsewhere.** `ld-013`, `ld-021`, `pf-010` and `policy-014` are cut shorter, and `policy-003` much longer.
* **Cuts that are not impact cards do not run on past the coach's end more than before.** So 1.4.0's general rule about consequences did not make them long.

## How it was done

* **What was tried:** 1.9.0 is 1.4.0 with one line changed for the five guided types. The line says when a card is finished, in place of "usually runs to 250 to 750 words". Only an impact card is told to hold every consequence.
* **How it was measured:** Sonnet 5.5 at effort high, samples 7, 8 and 9 of the dev cards, on the cuts alone, against 1.4.0's samples 4, 5 and 6. Golden set version 3.
* **`ld-020`,** the kritik, was not asked: 1.9.0 sends it 1.4.0's own words, so its saved answers stand.
* **The rule** was fixed before the recording, in [`length_line_rule.py`](../../tests/evals/card_spans/length_line_rule.py), and no limit has moved. The reports are in [`tests/evals/baselines/card_cuts`](../../tests/evals/baselines/card_cuts).
* **It cost $1.57,** for 78 calls with no repair. No cut was refused.

## The rule's reading

| | Asks | Figure | Holds |
|---|---|---|---|
| 1 | Too short: recall up by 0.10 or more | 0.399 to 0.453: +0.054 | no |
| 2 | Too short without ld-017: recall does not fall | 0.444 to 0.429: -0.015 | no |
| 3, average | LD underline recall on all, by forecast, 0.53 or more | 0.546 | yes |
| 3, sample 7 | LD underline recall on all, by forecast, 0.53 or more | 0.527 | no |
| 3, average | Policy selection F1 on all, by forecast, 0.68 or more | 0.792 | yes |
| 3, sample 7 | Policy selection F1 on all, by forecast, 0.68 or more | 0.792 | yes |
| 3, average | LD selection F1 on all, by forecast, 0.70 or more | 0.720 | yes |
| 3, sample 7 | LD selection F1 on all, by forecast, 0.70 or more | 0.669 | no |
| 3, average | PF selection F1 on all, by forecast, 0.50 or more | 0.703 | yes |
| 3, sample 7 | PF selection F1 on all, by forecast, 0.50 or more | 0.717 | yes |
| 3b | LD dev cuts hold 0.80 or more of the coach's underlining | 0.738 to 0.758: +0.020 | no |
| 4, average | Right today: no F1 down by over 0.05 on average | lowest is ld-023 +0.000 | yes |
| 4, one sample | Right today: no F1 below 1.4.0's lowest by over 0.10 in any sample | lowest is ld-016 +0.000 | yes |
| 5 | The other 8: no recall below 1.4.0's lowest by over 0.10 in any sample | ld-013 -0.270 | no |
| 6 | Too long: at most 1,683 words a sample outside the coach's cards | 1,683 to 2,413 | no |
| 6b | Too short: precision 0.90 or more | 0.995 to 0.998: +0.004 | yes |
| 6c | All 27: precision 0.848 or more | 0.8596 to 0.8420 | no |
| 6c | All 27: F1 above 0.746 | 0.7456 to 0.7397 | no |

Condition 3 is a forecast and never the promotion gate.

## Each cut's start and end

By paragraph number, first to last. The other 12 cards asked about start and end where 1.4.0 did in all three samples.

| Card | Type | Coach: paragraphs | 1.4.0: samples 4, 5, 6 | 1.9.0: samples 7, 8, 9 | What changed |
|---|---|---|---|---|---|
| `pf-024` | impact | 1-35 | 1-17, 1-17, 3-17 | 1-36 in all | Better: whole, and 14 words over |
| `ld-017` | impact | 1-54 | 1-3 in all | 1-3, 1-54, 1-42 | Better in two samples, and unchanged in sample 7 |
| `ld-016` | link | 1-17 | 1-16 in all | 1-16, 1-17, 1-16 | Better in one sample |
| `ld-009` | answers | 72-83 | 82-83, 72-83, 72-83 | 72-83 in all | Whole each time. 1.4.0 already does this in two of three |
| `ld-013` | internal link | 5-8 | 5-7 in all | 5-6 in all | **Worse:** ends a paragraph sooner. Condition 5 |
| `ld-021` | link | 1-17 | 13-17, 2-4, 13-17 | 2-4 in all | **Worse:** 184 words of 1,052 |
| `pf-010` | answers | 6-13 | 9-10, 9-13, 10-13 | 9-10, 9-10, 10-10 | **Worse:** ends three paragraphs early every time |
| `policy-014` | impact | 10-14 | 10-11, 10-14, 10-11 | 10-11 in all | **Worse:** 1.4.0 found the end once in three |
| `policy-003` | answers | 41-47 | 43-51, 41-51, 41-47 | 34-51 in all | **Longer:** 864 words outside the coach's card, from 253 |
| `policy-015` | answers | 59-61 | 55-61, 55-61, 57-61 | 55-61 in all | Longer by 77 words on average |
| `ld-024` | uniqueness | 9-18 | 1-18, 10-18, 1-18 | 1-18 in all | Longer by 42 words on average |
| `pf-033` | impact | 3-8 | 3-6 in all | 3-6, 3-6, 2-6 | Longer by 74 words in one sample |
| `ld-006` | internal link | 1-13 | 4-13, 7-13, 8-13 | 7-13 in all | Still starts late |
| `pf-008` | link | 6-15 | 12-15, 12-17, 14-15 | 12-15, 12-15, 14-15 | Still starts late |

* **1.9.0 is steadier, but not more right.** 21 of the 26 cards got the same cut in all three samples, against 16 on 1.4.0.
* **Most cuts are still about one size:** the median is 365 words, from 388. Only `ld-017`, `pf-024` and `policy-003` went over 900.

## Where the four other types end

1.4.0's general rule still asks them for "the consequence", and the new line does not. The PM asked where they end:

| Type | Cuts | 1.4.0: past the coach's end, at it, short of it | 1.9.0: past, at, short |
|---|---|---|---|
| link | 18 | 4, 7, 7 | 3, 7, 8 |
| internal link | 9 | 0, 6, 3 | 0, 6, 3 |
| answers | 27 | 5, 21, 1 | 6, 18, 3 |
| uniqueness | 12 | 3, 9, 0 | 3, 9, 0 |

* **No.** Apart from `ld-016` once, which reached the coach's own end, none ended later than 1.4.0's latest cut of the same card. The extra words on `policy-003`, `policy-015` and `ld-024` all stand **before** the coach's start.
* **Three end sooner:** `ld-013`, `ld-021` and `pf-010`. None of the text lost there is a consequence, except the last 93 words of `ld-021`.

## By card type

Averages of three samples. Intervals are 95%, over the cards, and are wide because each type has few cards.

| Type | Cards | Recall (95%) | Precision (95%) | F1 (95%) |
|---|---|---|---|---|
| All | 27 | 0.784 to 0.801: +0.017 (-0.043 to +0.087) | 0.860 to 0.842: -0.018 (-0.043 to 0.000) | 0.746 to 0.740: -0.006 (-0.057 to +0.054) |
| impact | 4 | 0.455 to 0.663: +0.208 (-0.118 to +0.534) | 1.000 to 0.979: -0.021 (-0.055 to -0.001) | 0.570 to 0.736: +0.166 (-0.106 to +0.437) |
| link | 6 | 0.737 to 0.723: -0.014 (-0.057 to +0.013) | 0.915 to 0.922: +0.007 (0.000 to +0.020) | 0.759 to 0.738: -0.020 (-0.071 to +0.008) |
| internal link | 3 | 0.790 to 0.680: -0.111 (-0.270 to 0.000) | 0.954 to 0.954: 0.000 | 0.847 to 0.764: -0.083 (-0.207 to 0.000) |
| answers | 9 | 0.912 to 0.917: +0.005 (-0.061 to +0.062) | 0.800 to 0.760: -0.041 (-0.107 to 0.000) | 0.799 to 0.752: -0.047 (-0.114 to +0.010) |
| uniqueness | 4 | 1.000 to 1.000: 0.000 | 0.662 to 0.647: -0.016 (-0.048 to 0.000) | 0.765 to 0.757: -0.009 (-0.026 to 0.000) |

## What each card shows

| Card, not judged | Recall: 1.4.0 | 1.9.0 | Precision: 1.4.0 | 1.9.0 | Words cut: 1.4.0 | 1.9.0, each sample |
|---|---|---|---|---|---|---|
| `ld-003` | 1.00 | 1.00 | 0.59 | 0.59 | 191 | 191/191/191 |
| `ld-006` | 0.61 | 0.55 | 1.00 | 1.00 | 381 | 343/343/343 |
| `ld-009` | 0.88 | 1.00 | 0.99 | 0.99 | 311 | 358/358/358 |
| `ld-013` | 0.76 | 0.49 | 1.00 | 1.00 | 180 | 117/117/117 |
| `ld-016` | 0.92 | 0.95 | 1.00 | 1.00 | 808 | 808/876/808 |
| `ld-017` | 0.09 | 0.63 | 1.00 | 1.00 | 218 | 218/2441/1932 |
| `ld-020` | 0.35 | 0.35 | 1.00 | 1.00 | 172 | 95/210/210 |
| `ld-021` | 0.28 | 0.17 | 1.00 | 1.00 | 303 | 184/184/184 |
| `ld-023` | 0.84 | 0.84 | 1.00 | 1.00 | 563 | 563/563/563 |
| `ld-024` | 1.00 | 1.00 | 0.87 | 0.81 | 664 | 706/706/706 |
| `pf-004` | 1.00 | 1.00 | 0.95 | 0.95 | 663 | 663/663/663 |
| `pf-008` | 0.39 | 0.39 | 0.96 | 1.00 | 314 | 358/358/172 |
| `pf-010` | 0.48 | 0.25 | 1.00 | 1.00 | 232 | 141/141/67 |
| `pf-011` | 1.00 | 1.00 | 0.86 | 0.86 | 442 | 442/442/442 |
| `pf-022` | 1.00 | 1.00 | 1.00 | 1.00 | 168 | 168/168/168 |
| `pf-024` | 0.47 | 1.00 | 1.00 | 0.99 | 579 | 1229/1229/1229 |
| `pf-026` | 1.00 | 1.00 | 0.20 | 0.20 | 552 | 552/552/552 |
| `pf-027` | 1.00 | 1.00 | 0.28 | 0.28 | 489 | 489/489/489 |
| `pf-033` | 0.73 | 0.73 | 1.00 | 0.93 | 265 | 265/265/339 |
| `policy-003` | 0.86 | 1.00 | 0.67 | 0.37 | 674 | 1363/1363/1363 |
| `policy-006` | 1.00 | 1.00 | 1.00 | 1.00 | 365 | 365/365/365 |
| `policy-011` | 1.00 | 1.00 | 0.99 | 0.99 | 281 | 281/281/281 |
| `policy-014` | 0.53 | 0.29 | 1.00 | 1.00 | 220 | 124/124/124 |
| `policy-015` | 1.00 | 1.00 | 0.46 | 0.39 | 593 | 670/670/670 |
| `policy-018` | 1.00 | 1.00 | 0.89 | 0.89 | 424 | 424/424/424 |
| `policy-019` | 1.00 | 1.00 | 0.60 | 0.60 | 280 | 280/280/280 |
| `policy-021` | 1.00 | 1.00 | 0.90 | 0.90 | 456 | 456/456/456 |
