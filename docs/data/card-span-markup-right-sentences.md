<!-- docs-index: card.markup 2.2.0, which asks for the claim and its warrant first, against 2.0.0 on Sonnet 4.6, 5.5 and 5.6 over the 20 dev golden cards, where no model passed (v1-e09-t26) -->
# Card span evaluation: markup that chooses the right sentences (card.markup 2.2.0 against 2.0.0)

**No model passes, so nothing went to held-out and dev stays on card.markup 2.0.0 with Sonnet 4.6.** On all three
models, more of what is underlined is the coach's, and more of the coach's underlining is left out. The two cancel: F1 is
0.483 to 0.487, against 0.489.

**What came after:** `v1-e09-t45` grew the Sonnet 5.6 arm's underlining to whole sentences in code. That passed on all 30 cards, and dev
moved to it on 2026-12-25 ([the comparison](card-span-whole-sentences.md)).

Recorded by `v1-e09-t26-a-markup-candidate-aimed-at-underline-recall` on 2026-12-24, on version 2 of the golden set. Every
figure comes from offline replays of the operator's recordings, committed in `tests/evals/baselines/card_spans/` with
`card.markup-2.2.0` in their names. This page holds scores and counts only.

## What was recorded

* **The aim:** underline the right sentences, at about the share the coach calls usual, "around 50% of the selection".
  2.0.0 underlines 0.57 of a dev cut, and 38% of the sentences it marks have no underlining by the coach.
* **2.2.0** starts from the tag's claim and its warrant, leaves a sentence bare when the card does not need it, takes a
  phrase when only part of a sentence is needed, and gives about half as a guide. Highlighting is 2.0.0's, word for word.
* **Three arms,** all with 2.2.0: Sonnet 4.6, Sonnet 5.5 at effort medium and Sonnet 5.6 at effort medium. Each marked up
  the baseline's own cuts of the 20 dev cards, three times.
* **2.1.0 is not a tested version.** It is 2.2.0 without a line on the rationale's length. Its one recording stopped after
  17 cards because over half of its rationales ran past 1,000 characters, and was written off.

| Arm | First answers | Over the rationale limit | Cut off at max_tokens | Repaired | Refused | Cost | Median seconds an answer |
|---|---|---|---|---|---|---|---|
| Sonnet 4.6 | 60 | 0 | 0 | 2 | 0 | $1.53 | 5.5 |
| Sonnet 5.5 | 60 | 0 | 0 | 5 | 0 | $1.11 | 4.8 |
| Sonnet 5.6 | 60 | 0 | 0 | 0 | 0 | $1.83 | 12.2 |

## The conditions

Fixed on 2026-12-23 in `tests/evals/card_spans/markup_choice_rule.py`, before any recording. On dev, an arm had to meet
the first five on its averages. The intervals are 95%, by article.

| | Asks | 2.0.0 | Sonnet 4.6 | Sonnet 5.5 | Sonnet 5.6 |
|---|---|---|---|---|---|
| 1 | Precision up | 0.473 | 0.503 | 0.584 | 0.563 |
| | | | +0.030 (-0.007 to +0.072) | +0.111 (+0.070 to +0.154) | +0.091 (+0.057 to +0.122) |
| 2 | F1 not below | 0.489 | **0.483** | **0.487** | **0.484** |
| | | | -0.006 (-0.028 to +0.018) | -0.002 (-0.031 to +0.026) | -0.005 (-0.033 to +0.022) |
| 3 | Recall down by at most 0.05 | 0.606 | 0.569 | **0.478** | **0.508** |
| | | | -0.037 (-0.089 to +0.018) | -0.127 (-0.168 to -0.087) | -0.097 (-0.139 to -0.056) |
| 4 | Share 0.35 to 0.55, refused cuts left out. The coach says around 0.50 | 0.574 | 0.510 | 0.374 | 0.401 |
| 5 | At most 1 of 20 cards over three quarters underlined | 3 | 1 | 0 | 0 |

Bold is a miss.

## Where the underlining is lost

These were measured after the result was known, on the dev cards only. They judge nothing.

| Average over the 20 cards | 2.0.0 | Sonnet 4.6 | Sonnet 5.5 | Sonnet 5.6 |
|---|---|---|---|---|
| Of the sentences it marks, how many the coach marked | 0.624 | 0.651 | 0.701 | 0.680 |
| Of the coach's sentences in the cut, how many it marks | 0.726 | 0.660 | 0.595 | 0.636 |
| Coach's underlining lost outside the cut | 0.202 | 0.204 | 0.204 | 0.204 |
| Lost in sentences it leaves bare | 0.168 | 0.225 | 0.260 | 0.229 |
| Lost inside sentences it marks | 0.020 | 0.003 | 0.057 | 0.058 |

Refused cuts are left out of these sentence figures, but still score 0 in precision, recall and F1.

* **The wording makes a model choose fewer sentences, and only a little better ones.** Told to leave out what the card
  does not need, each model also leaves out sentences the coach kept.
* **Sonnet 5.5 and 5.6 do choose better.** Underlining less at random would leave precision at 0.473.
* **A fifth of the coach's underlining is outside the cut,** where no markup can reach it. That is card.select's to fix.
* **Long cards are the weak spot for every arm.** F1 is 0.61 on the ten shorter cards and 0.36 on the ten longer ones,
  with 2.0.0 as well.

**One lead, not a result.** Sonnet 5.6 often underlines a phrase where the coach underlined more of the sentence. If code
stretched each phrase to its whole sentence, 5.6 would meet all five dev conditions:

| Sonnet 5.6 | Precision | Recall | F1 | Share | Cards over three quarters |
|---|---|---|---|---|---|
| As answered | 0.563 | 0.508 | 0.484 | 0.401 | 0 |
| Each phrase stretched to its sentence | 0.519 | 0.567 | 0.493 | 0.489 | 1 |

It was found by trying two ways of stretching on each arm of the same 20 cards, and its F1 is above 2.0.0's by only 0.004.
Sonnet 5.5 stretched the same way still loses too much recall (0.536). Only a new test, with its rule fixed first, could
show whether it holds.

## Also reported

| Average over the 20 cards | 2.0.0 | Sonnet 4.6 | Sonnet 5.5 | Sonnet 5.6 |
|---|---|---|---|---|
| Highlight precision | 0.300 | 0.321 | 0.402 | 0.439 |
| Highlight recall | 0.497 | 0.488 | 0.302 | 0.341 |
| Read-text completeness | 0.674 | 0.639 | 0.556 | 0.630 |
| F1 without `pf-010` | 0.512 | 0.506 | 0.513 | 0.510 |

F1 by card type:

| Type | Cards | 2.0.0 | Sonnet 4.6 | Sonnet 5.5 | Sonnet 5.6 |
|---|---|---|---|---|---|
| Answers | 8 | 0.515 | 0.519 | 0.501 | 0.520 |
| Impact | 4 | 0.418 | 0.433 | 0.453 | 0.390 |
| Link | 4 | 0.420 | 0.395 | 0.413 | 0.410 |
| Internal link | 3 | 0.590 | 0.560 | 0.538 | 0.575 |
| Uniqueness | 1 | 0.546 | 0.516 | 0.660 | 0.595 |

## Limits

* **Dev cards only,** 20 of them, all cut with their type known. Held-out was not opened for this comparison.
* **One wording.** 2.0.0's own wording was not recorded on Sonnet 5.5 or 5.6, so what the model changes and what the
  wording changes on them cannot be told apart.
* **No kritik card is in the golden set.** The coach says those should have more underlining.

## The command

Offline, from the committed reports, a few seconds:

```zsh
D=tests/evals/baselines/card_spans
A="card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+"
uv run --frozen python -m tests.evals.card_spans.markup_choice_rule --split dev --arm "Sonnet 4.6" ${D}/${A}anthropic.claude-sonnet-4-6__dev__*.json --arm "Sonnet 5.5" ${D}/${A}claude-sonnet-5-5__dev__*.json --arm "Sonnet 5.6" ${D}/${A}claude-sonnet-5-6__dev__golden-2__sample-*.json
```
