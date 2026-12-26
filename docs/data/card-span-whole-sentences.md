<!-- docs-index: card.markup 2.2.0 on Sonnet 5.6 with its underlining grown to whole sentences in code, against 2.0.0 on Sonnet 4.6 over the 30 golden cards, with the seven fixed conditions and what they do not show (v1-e09-t45) -->
# Card span evaluation: underlining grown to whole sentences (card.markup 2.2.0 on Sonnet 5.6 against 2.0.0)

**All seven conditions hold, so dev underlines this way by the PM's ruling of 2026-12-25.** What is underlined is more often what the
coach underlined (precision 0.484 to 0.542), and a little more of the coach's underlining is missed (recall 0.585 to 0.551). Prod does
not move.

Recorded by `v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` on version 2 of the golden set. Every figure comes from offline
replays of the operator's recordings, committed in `tests/evals/baselines/card_spans/`. This page holds scores, counts and case IDs only.

## What the step does

An underline starts at the first word of its first sentence and ends at the last word of its last sentence, never past the edge of the
cut. The sentences are the ones card.markup was shown. Highlighting stays where the model put it, and no word of the article changes.

* **In code:** `LabelledPassages.grown_to_sentences`, after the model's answer is accepted. It makes no call.
* **In dev:** `models.card_markup_whole_sentences` in `config/profiles/dev.toml`, beside `card_markup_version`. Prod's settings refuse both.
* **In the evaluation:** `--whole-sentences`. A report made with it says so (`run.whole_sentences`) and has `__whole-sentences` in its name.

## The conditions

Fixed in `tests/evals/card_spans/markup_choice_rule.py` on 2026-12-23. The step's rule was committed before the first held-out answer, and
the conditions were read once. Three samples a card, on the same cuts. The intervals are 95%, paired by article.

| | Asks | 2.0.0 to the step | Holds |
|---|---|---|---|
| 1 | Underline precision up, its interval above zero | 0.484 to 0.542: +0.057 (+0.019 to +0.097) | Yes |
| 2 | Underline F1 not below | 0.490 to 0.497: +0.006 (-0.020 to +0.032) | Yes |
| 3 | Underline recall down by at most 0.05 | 0.585 to 0.551: -0.034 (-0.070 to +0.004) | Yes |
| 4 | Mean share underlined 0.35 to 0.55, where the coach says around 0.50 | 0.553 to 0.477 | Yes |
| 5 | At most 2 of 30 cards over three quarters underlined | 5 to 2 | Yes, at the limit |
| 6 | On the ten held-out cards, neither precision nor F1 below | Precision 0.508 to 0.587: +0.079 (+0.001 to +0.167). F1 0.492 to 0.505: +0.012 (-0.035 to +0.060) | Yes |
| 7 | At most 3 cuts refused, and no unsupported text | 0 and 0 | Yes |

| Cards | Underlining | Precision | Recall | F1 | Share underlined |
|---|---|---|---|---|---|
| Dev, 20 | 2.0.0 on Sonnet 4.6 | 0.473 | 0.606 | 0.489 | 0.574 |
| | 2.2.0 on Sonnet 5.6, as answered | 0.563 | 0.508 | 0.484 | 0.401 |
| | **2.2.0 on Sonnet 5.6, whole sentences** | **0.519** | **0.567** | **0.493** | **0.489** |
| Held-out, 10 | 2.0.0 on Sonnet 4.6 | 0.508 | 0.543 | 0.492 | 0.511 |
| | 2.2.0 on Sonnet 5.6, as answered | 0.620 | 0.461 | 0.492 | 0.365 |
| | **2.2.0 on Sonnet 5.6, whole sentences** | **0.587** | **0.519** | **0.505** | **0.454** |

The held-out rows as answered are for information. They were never a second candidate.

## Limits

* **The F1 gain is not shown.** It is 0.006 and its interval spans zero. Only the precision gain is clear of zero.
* **Ten held-out cards are few.** The idea was found on the dev cards, so held-out is the evidence, and its precision interval starts at +0.001.
* **Condition 5 holds at its limit.** Two cards are over three quarters underlined: `ld-009` (0.80) and `policy-002` (0.86).
* **Markup is slower.** It takes 12.5 seconds a card on average against 7.1, repairs included. The slowest answer took 21.9 seconds.
* **Only typed cuts were measured.** A cut whose type is not known is marked up the same way, unmeasured.
* **No kritik card is in the golden set.**

## Cards with every word underlined

The coach's rule is that this never happens. It is not one of the conditions, and `v1-e09-t54` takes it on for every card.markup version.

| Underlining | Of 90 cuts | Which |
|---|---|---|
| 2.0.0 on Sonnet 4.6 | 1 | `pf-010`, sample 4 |
| 2.2.0 on Sonnet 5.6, as answered | 0 | |
| 2.2.0 on Sonnet 5.6, whole sentences | 1 | `ld-009`, sample 4 (0.67 as answered) |

Both are dev cards. No held-out cut has every word underlined. The closest after the step is `policy-002`, sample 5, at 0.93.

## Cost and time

| A card | 2.0.0 on Sonnet 4.6 | 2.2.0 on Sonnet 5.6, whole sentences |
|---|---|---|
| Markup, repairs included | $0.0300 | $0.0308 |
| Cut and markup | $0.0581 | $0.0589 |
| Markup time, repairs included | 7.1 s | 12.5 s |
| Repairs in 90 cuts | 11 | 0 |

## Going back to 2.0.0

* **In `config/profiles/dev.toml`:** set `card_markup_version = "2.0.0"` and delete `card_markup_whole_sentences`.
* **In `config/model_routing.dev.yaml`:** delete `card.markup`'s route. It then goes to Sonnet 4.6 again.

`test_card_markup_version_setting.py` and `test_dev_routing.py` pin these and change with them. An installed dev build keeps what it was
built with until a newer one is installed.

## The command

Offline, from the committed reports, a few seconds:

```zsh
D=tests/evals/baselines/card_spans
uv run --frozen python -m tests.evals.card_spans.markup_choice_rule --arm "Whole sentences" ${D}/*__whole-sentences__sample-*.json
```
