<!-- docs-index: card.markup 1.3.0 on Sonnet 5.5 paired against Sonnet 4.6 on 1.1.0 and the 1.1.0 hybrid on the golden cards, with the underline-share check's counts and the dev move rule applied (v1-e09-t13) -->
# Card span evaluation: card.markup 1.3.0 on Sonnet 5.5

Recorded by `v1-e09-t13-card-markup-for-sonnet-5-5` on 2026-12-15. The operator made two recordings on
the dev profile, dev once and held-out once. Every figure below comes from offline replays of them and
from the committed reports in `tests/evals/baselines/card_spans/`. Everything here is scores, counts and
case IDs; there is no card or article text.

## What was recorded

* **The candidate:** card.select 1.1.0 and card.markup 1.3.0, both on Sonnet 5.5 (`anthropic_api`,
  effort medium, max_tokens 16384). Its repairs went on the route of the call they repaired, so every
  call was Sonnet 5.5's. The committed report is
  `card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5`, and its `answered_by` is
  `["claude-sonnet-5-5"]`.
* **card.markup 1.3.0** is 1.1.0's text with numeric targets: underline about 35 to 50 percent of the
  card's words in phrase-length fragments, and highlight about 10 to 20 percent. It allows up to 300 spans.
  From 1.3.0, a card whose underline share falls outside 25-60% gets one corrective markup call, and the
  second answer is kept only when it is nearer the band.
* **The baselines** are both committed:
  * Sonnet 4.6 on 1.1.0, the report `config/promoted.yaml` names
    (`card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6`);
  * the 1.1.0 hybrid, card.select on Sonnet 5.5 and card.markup on Sonnet 4.6
    (`card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6`).

| Recording | Cards | Calls | Repairs | Cost |
|---|---|---|---|---|
| Dev | 20 | 51 (20 select, 28 markup of which 8 re-asked, 3 repairs) | 3 | $2.1226 |
| Held-out | 10 (11 cases) | 26 | 1 | $1.3457 |
| Split-all report (both) | 30 (31 cases) | 77 | 4 | $3.4683 |

Both replays reproduce their recordings. The held-out recording was first stopped by dev's $10 daily
limit after 12 calls, which produced no report. With the operator's agreement it was run again whole, with
the day's limit raised to $15 for that one command, and that run counts as the one held-out recording. 6
markup answers from the stopped attempt are left in the local cassette folder and no replay reads them.

## Held-out, paired by article

The paired bootstrap of `scripts/compare_card_span_reports.py`, by article, 10000 resamples, seed
20261215, held-out split. Selection F1, underline recall and underline F1 are the script's own table. The
other five metrics are the same functions run in a scratch script with the script's metric list
widened. Highlight and read-text completeness are over the 9 cards that have a highlight.

### Against Sonnet 4.6 on 1.1.0

| Metric | Cards | Sonnet 4.6 | Candidate | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|
| Selection F1 | 10 | 0.535 | 0.608 | +0.073 | +0.002 to +0.155 | yes |
| Underline recall | 10 | 0.424 | 0.329 | -0.096 | -0.214 to +0.015 | no |
| Underline precision | 10 | 0.435 | 0.602 | +0.167 | +0.043 to +0.295 | yes |
| Underline F1 | 10 | 0.405 | 0.390 | -0.015 | -0.125 to +0.090 | no |
| Underline recall within the selection | 10 | 0.600 | 0.485 | -0.114 | -0.313 to +0.074 | no |
| Highlight precision | 9 | 0.166 | 0.310 | +0.144 | +0.031 to +0.279 | yes |
| Highlight recall | 9 | 0.280 | 0.242 | -0.038 | -0.136 to +0.057 | no |
| Read-text completeness | 9 | 0.504 | 0.355 | -0.148 | -0.425 to +0.090 | no |

### Against the 1.1.0 hybrid

| Metric | Cards | Hybrid | Candidate | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|
| Selection F1 | 10 | 0.569 | 0.608 | +0.039 | +0.000 to +0.082 | no |
| Underline recall | 10 | 0.350 | 0.329 | -0.021 | -0.116 to +0.075 | no |
| Underline precision | 10 | 0.471 | 0.602 | +0.130 | +0.041 to +0.216 | yes |
| Underline F1 | 10 | 0.376 | 0.390 | +0.014 | -0.054 to +0.074 | no |
| Underline recall within the selection | 10 | 0.523 | 0.485 | -0.037 | -0.257 to +0.182 | no |
| Highlight precision | 9 | 0.213 | 0.310 | +0.097 | -0.019 to +0.205 | no |
| Highlight recall | 9 | 0.299 | 0.242 | -0.057 | -0.159 to +0.031 | no |
| Read-text completeness | 9 | 0.484 | 0.355 | -0.129 | -0.370 to +0.044 | no |

**Underline density, the median held-out card:** the coach underlines 0.369 of the selection. The
candidate underlines 0.318, 0.911 times the coach's share on the same card. Sonnet 4.6 underlines 0.403
(1.431 times) and the hybrid 0.529 (1.337 times).

None of the four arms refused a card on held-out, and each has an unsupported text rate of 0. Sonnet 5.5
alone on 1.1.0, for reference: selection F1 0.569, underline recall 0.162, underline precision 0.634.

## The underline-share check

Each card's first and kept share are from the local detail file; the measure is the share of the
selection's words underlined (half a word or more).

| Split | First answers below 25% / inside / above 60% | Re-asked | Second answer kept | Kept inside the band | Median share, first → kept |
|---|---|---|---|---|---|
| Dev (20) | 8 / 12 / 0 | 8 | 8 | 6 | 0.280 → 0.377 |
| Held-out (10) | 5 / 5 / 0 | 5 | 5 | 3 | 0.229 → 0.303 |

* Dev cases re-asked: ld-009, pf-004, pf-011, pf-024, pf-026, pf-027, policy-003, policy-014.
* Held-out cases re-asked: ld-007, pf-001, pf-014, pf-021, policy-002/policy-016 (one card).
* Every first answer outside the band was under it. 1.3.0's own targets still leave Sonnet 5.5
  under-underlining on a third to a half of the cards. The check corrects most of them, though 4 of the
  13 re-asked cards stay below 25%.

## The dev move rule (the PM's ruling Q6)

Read on the held-out macro means of the committed reports:

| Clause | Needed | Candidate | Holds |
|---|---|---|---|
| Underline recall at least Sonnet 4.6's | ≥ 0.424412 | 0.328706 | **no** |
| Selection F1 no more than 0.01 below the dev hybrid's | ≥ 0.558758 (the hybrid's 0.568758; the ruling quotes 0.568704, which gives ≥ 0.558704) | 0.607896 | yes |
| Refused cards no more than Sonnet 4.6's | ≤ 0 | 0 | yes |
| Unsupported text rate | 0 | 0 | yes |
| Underline precision down by more than 0.10 (the PM rules first) | | up by 0.167 | does not arise |

**Case M2: dev's markup stays on card.markup 1.1.0 on Sonnet 4.6, the hybrid.** Dev's routing file gains
no card.markup route, and `models.card_markup_version` stays unset.
`tests/evals/card_spans/test_dev_routing.py` reads the case from the committed reports.

## What it says

1.3.0 fixes what it was written for. On held-out, Sonnet 5.5 underlines a little below the coach's
density (0.91 of it) instead of far above it, as Sonnet 4.6 does. It is resolved as more precise than
both Sonnet 4.6 arms in underline (+0.13 to +0.17) and as more precise than Sonnet 4.6 in highlight. It
also doubles Sonnet 5.5's own underline recall on 1.1.0 (0.162 to 0.329). What it does not do is find as
many of the coach's underlined words as Sonnet 4.6: within the selection, 0.485 against 0.600. Read text
is less complete too (0.355 against 0.504). Neither difference is resolved on 10 cards. At the coach's
density, Sonnet 5.5 picks different words from the coach more often than Sonnet 4.6 does, and Sonnet 4.6
reaches its recall partly by underlining more. The recall bar is Sonnet 4.6's, so the move rule keeps dev
on the hybrid.
