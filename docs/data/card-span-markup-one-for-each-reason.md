<!-- docs-index: card.markup 2.3.0, which asks for whole sentences and the best one for each reason, against 2.2.0 over the 27 dev golden cards, where neither Sonnet 5.6 nor 5.5 passed (v1-e09-t54) -->
# Card span evaluation: markup that picks one sentence for each reason (card.markup 2.3.0 against 2.2.0)

**Neither model passes, so nothing went to held-out and dev stays on card.markup 2.2.0 with Sonnet 5.6.** 2.3.0 ends most of
the heavy underlining, but it loses too much of the coach's. More of what it underlines is right, more of what is right goes
missing, and F1 falls from 0.480 to 0.452 and 0.451.

**2.3.0 stays in the prompt library as a tested version that is not in use.** No pin names it.

Recorded by `v1-e09-t54-the-next-card-markup-chooses-on-every-card` on 2026-12-27, on version 3 of the golden set. The six
reports are in `tests/evals/baselines/card_spans/` with `card.markup-2.3.0` in their names. This page holds scores and counts only.

## What was recorded

* **The aim:** stop underlining most of a cut, and find more of the coach's underlining on longer cards.
* **2.3.0** tells the model that any sentence it touches is underlined whole. It asks for the best sentence for each reason,
  leaves setup bare, and drops 2.2.0's guide of about half.
* **Two arms,** Sonnet 5.6 and Sonnet 5.5, both at effort medium. Each marked up dev's own cuts of the 27 dev cards three
  times. Whole sentences and the second question were on. No card needed the second question.

| Arm | First answers | Repaired | Refused | Cost of the markup | Median seconds an answer |
|---|---|---|---|---|---|
| Sonnet 5.6 | 81 | 0 | 0 | $2.19 | 10.7 |
| Sonnet 5.5 | 81 | 1 | 0 | $1.27 | 3.7 |

## The conditions

Fixed in `tests/evals/card_spans/sentence_choice_rule.py` before any recording. An arm had to meet all seven. Conditions 1 to
4 leave out 28 sentences the coach underlined that only give a further finding for a reason already given
(`further_findings.json`).

| | Asks | 2.2.0 today | 2.3.0, Sonnet 5.6 | 2.3.0, Sonnet 5.5 |
|---|---|---|---|---|
| 1 | Precision at least 0.497 | 0.477 | 0.528 | 0.577 |
| 2 | Recall at least 0.580, F1 at least 0.485 | 0.600, 0.485 | **0.500, 0.469** | **0.459, 0.465** |
| 3 | Longer cards: recall inside the cut at least 0.632, precision at least 0.441 | 0.632, 0.461 | **0.530**, 0.496 | **0.475**, 0.553 |
| 4 | Shorter cards: precision at least 0.525, recall at least 0.718 | 0.495, 0.768 | 0.563, **0.651** | 0.604, **0.605** |
| 5 | Mean share at most 0.473 | 0.473 | 0.348 | 0.303 |
| 6 | At most 7 cards 20 points above the coach, at most 3 longer | 9, 3 longer | 2, 1 longer | 1, 1 longer |
| 7 | No cut wholly underlined, no card lost | 0, 0 | 0, 0 | 0, 0 |

Bold is a miss. On the ordinary figures, with nothing left out, the difference from today by card is:

| | Sonnet 5.6 | Sonnet 5.5 |
|---|---|---|
| Precision | +0.047 (+0.014 to +0.081) | +0.100 (+0.048 to +0.154) |
| Recall | -0.119 (-0.165 to -0.074) | -0.148 (-0.197 to -0.101) |
| F1 | -0.028 (-0.062 to +0.006) | -0.028 (-0.071 to +0.015) |

The intervals are 95%, by article.

## What changed

A sentence counts as marked when at least two of an arm's three samples mark it. 2.2.0 marks 192, of which 72 have no underlining by the coach.

| Of the 192 | Sonnet 5.6 drops | Sonnet 5.5 drops |
|---|---|---|
| Bare in the coach's card | 37 of 72 | 50 of 72 |
| The coach's, a listed further finding | 5 of 5 | 2 of 5 |
| The coach's, unsure whether it is one | 3 of 6 | 4 of 6 |
| The coach's, on neither list | 26 of 109 | 36 of 109 |

* **It chooses better than chance, and still drops too much.** Sonnet 5.6 drops half of the wrong sentences and a quarter of the right ones.
* **It finds almost nothing new.** Of the 94 coach's sentences inside the cut that 2.2.0 misses, Sonnet 5.6 adds none and Sonnet 5.5 adds 5. The fault on longer cards is untouched.
* **Most of the fall in share is the whole-sentence step having nothing left to add.** The step added 0.090 to today's share. 2.3.0 marks whole sentences itself, at 0.348 on Sonnet 5.6, against 0.383 for 2.2.0 before the step.
* **On Sonnet 5.5 the wording alone does the same.** On the same cuts of the 17 cards with saved 2.2.0 answers, precision goes from 0.503 to 0.565, recall from 0.552 to 0.393 and F1 from 0.491 to 0.431.

## What stays open

* **Both faults:** heavy underlining, on 9 of 27 dev cards, and the sentences missed on longer cards.
* **A milder wording would probably miss too.** If scores moved in a straight line from 2.2.0 to 2.3.0, no point between them would gain enough precision before it lost too much recall.

## Limits

* **A miss does not prove that the wording is no better.** It says this version did not meet this rule on these cards.
* **Dev cards only,** 27 of them. Held-out was not opened.
* **The lines were changed together,** so no line's own effect was measured. The Sonnet 5.5 arm also changes the model.
* **The list of further findings is one session's reading,** and not a label.

## The commands

The reader needs the replays' local detail, on the operator's Mac:

```zsh
D=${HOME}/.debate-intelligence/t54-markup-2.3.0
A="card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet"
uv run --frozen python -m tests.evals.card_spans.sentence_choice_rule --arm "Sonnet 5.6" ${D}/sonnet-5-6/detail/${A}-5-6__dev__*/detail.json --arm "Sonnet 5.5" ${D}/sonnet-5-5/detail/${A}-5-5__dev__*/detail.json
```

The paired differences come from the committed reports, with `scripts/compare_card_span_reports.py`.
