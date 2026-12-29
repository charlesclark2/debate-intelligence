<!-- docs-index: Underlining a sentence only when two of three saved card.markup answers mark it, on the 16 dev cards with one cut, read against the PM's rule (v1-e09-t81) -->
# Card span evaluation: a vote of three underlining answers

**The vote does not pass, so asking the model several times is ruled out.** Underlining a sentence only when at least two
of three saved answers mark it leaves F1 where it was: 0.534, against 0.533 for the single answers.

Counted by `v1-e09-t81-whether-underlining-can-get-better-is-measured` on 2026-12-29, from saved answers. No model was
called. This page holds scores, counts and case ids only.

## What was counted

* **The answers:** samples 4 to 6 of dev's state on version 3 of the golden set. That is `card.markup` 2.2.0 on Sonnet 5.6
  at medium, with whole sentences and the second question. Each sample first replayed to its committed report.
* **The cards:** the 16 of 27 dev cards whose three samples hold the same cut. By event that is 5 of 10 LD, 6 of 9 PF and
  5 of 8 Policy. A vote between different cuts means nothing, so the other 11 are left out: `ld-006`, `ld-009`, `ld-020`,
  `ld-021`, `ld-024`, `pf-008`, `pf-010`, `pf-024`, `policy-003`, `policy-014` and `policy-015`.
* **The scores** are the committed reports': the characters of whole underlined sentences, against the coach's.
* **Longer cards** are the 14 whose own cut by the coach has 412 words or more, as in `v1-e09-t54`. Only 5 of them are
  among the 16, and 9 of the 11 left out are longer cards.

## The rule

The PM fixed it on 2026-12-28, before the count. All four had to hold, against the mean of the three single answers.

| | Asks | Vote less single answers | Holds |
|---|---|---|---|
| 1 | F1 at least 0.030 higher | +0.001 | no |
| 2 | Recall at most 0.020 lower | -0.003 | yes |
| 3 | F1 on the 5 LD cards not lower | -0.004 | no |
| 4 | F1 still higher without `policy-011` | -0.003 | no |

## The figures

"At least one" and "all three" are there only to show the trade. A row of fewer than 8 cards is no result.

| Cards | Underlined when marked by | Precision | Recall | F1 | Every word underlined |
|---|---|---|---|---|---|
| All (16) | Mean of the single answers | 0.495 | 0.650 | 0.533 | 0 of 48 answers |
| All (16) | At least two of three | 0.497 | 0.647 | 0.534 | 0 of 16 cuts |
| All (16) | At least one | 0.479 | 0.689 | 0.535 | 0 of 16 cuts |
| All (16) | All three | 0.510 | 0.614 | 0.528 | 0 of 16 cuts |
| Longer (5, too few to be a result) | Mean of the single answers | 0.465 | 0.427 | 0.408 | 0 of 15 answers |
| Longer (5, too few to be a result) | At least two of three | 0.459 | 0.424 | 0.403 | 0 of 5 cuts |
| Longer (5, too few to be a result) | At least one | 0.460 | 0.473 | 0.422 | 0 of 5 cuts |
| Longer (5, too few to be a result) | All three | 0.477 | 0.385 | 0.398 | 0 of 5 cuts |
| Shorter (11) | Mean of the single answers | 0.509 | 0.751 | 0.590 | 0 of 33 answers |
| Shorter (11) | At least two of three | 0.514 | 0.748 | 0.593 | 0 of 11 cuts |
| Shorter (11) | At least one | 0.488 | 0.788 | 0.587 | 0 of 11 cuts |
| Shorter (11) | All three | 0.525 | 0.718 | 0.588 | 0 of 11 cuts |
| LD (5, too few to be a result) | Mean of the single answers | 0.455 | 0.485 | 0.425 | 0 of 15 answers |
| LD (5, too few to be a result) | At least two of three | 0.444 | 0.487 | 0.420 | 0 of 5 cuts |
| LD (5, too few to be a result) | At least one | 0.435 | 0.498 | 0.415 | 0 of 5 cuts |
| LD (5, too few to be a result) | All three | 0.489 | 0.470 | 0.438 | 0 of 5 cuts |

**Why so little moves:** the three answers mostly agree. They mark 129 different sentences on these cards: 102 are marked
by all three, 11 by two and 16 by one. A vote can only change the last 27.

## Counted in sentences

The coach often underlines part of a sentence, so the same was counted in whole sentences, where one is the coach's when
any of it is underlined. It judges nothing, and it gives the same verdict.

| | Asks | Vote less single answers | Holds |
|---|---|---|---|
| 1 | F1 at least 0.030 higher | +0.000 | no |
| 2 | Recall at most 0.020 lower | -0.007 | yes |
| 3 | F1 on the 5 LD cards not lower | -0.003 | no |
| 4 | F1 still higher without `policy-006` | -0.003 | no |

| Cards | Underlined when marked by | Precision | Recall | F1 | Every word underlined |
|---|---|---|---|---|---|
| All (16) | Mean of the single answers | 0.682 | 0.626 | 0.605 | 0 of 48 answers |
| All (16) | At least two of three | 0.683 | 0.619 | 0.605 | 0 of 16 cuts |
| All (16) | At least one | 0.659 | 0.671 | 0.615 | 0 of 16 cuts |
| All (16) | All three | 0.706 | 0.586 | 0.593 | 0 of 16 cuts |
| Longer (5, too few to be a result) | Mean of the single answers | 0.803 | 0.411 | 0.511 | 0 of 15 answers |
| Longer (5, too few to be a result) | At least two of three | 0.796 | 0.406 | 0.508 | 0 of 5 cuts |
| Longer (5, too few to be a result) | At least one | 0.776 | 0.458 | 0.532 | 0 of 5 cuts |
| Longer (5, too few to be a result) | All three | 0.838 | 0.368 | 0.490 | 0 of 5 cuts |
| Shorter (11) | Mean of the single answers | 0.628 | 0.723 | 0.648 | 0 of 33 answers |
| Shorter (11) | At least two of three | 0.632 | 0.716 | 0.648 | 0 of 11 cuts |
| Shorter (11) | At least one | 0.606 | 0.769 | 0.653 | 0 of 11 cuts |
| Shorter (11) | All three | 0.646 | 0.685 | 0.639 | 0 of 11 cuts |
| LD (5, too few to be a result) | Mean of the single answers | 0.731 | 0.490 | 0.527 | 0 of 15 answers |
| LD (5, too few to be a result) | At least two of three | 0.715 | 0.490 | 0.524 | 0 of 5 cuts |
| LD (5, too few to be a result) | At least one | 0.685 | 0.509 | 0.520 | 0 of 5 cuts |
| LD (5, too few to be a result) | All three | 0.793 | 0.472 | 0.534 | 0 of 5 cuts |

## What three calls would cost

From the saved answers' token counts, three `card.markup` calls cost $0.0887 a card on average over the 16 cards, against
$0.0296 for one.

## Limits

* **It says little about longer cards or LD.** Each has 5 cards here.
* **16 dev cards,** and one version, model and effort.
* **The second question was never asked** on these cards, since no answer underlined every word of its cut.

## The command

Offline, a few seconds, on the Mac that holds the saved answers (`~/.debate-intelligence/t39-golden-3/dev-state`) and the
golden snapshots:

```zsh
.venv/bin/python -m tests.evals.card_spans.markup_vote
```

It stops with exit 2 if a sample does not replay to its committed report, and with exit 3 if fewer than 15 cards hold one
cut.
