<!-- docs-index: card.select 1.5.0's kritik paragraph against 1.4.0 without it, three samples each on the six kritik golden cards, with and without the two hand-copied ones (v1-e09-t24) -->
# Card span evaluation: the kritik paragraph (card.select 1.5.0 against 1.4.0)

Recorded by `v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` on 2026-12-25. The operator made six
recordings on the dev profile, three of each version. Every figure comes from offline replays of them, committed in
`tests/evals/baselines/card_spans_kritik/`. Everything here is scores, counts and case IDs; there is no card or article
text.

## The result

**The kritik paragraph passes the rule, and shows no gain that can be relied on.**

| Cards | Selection F1 without it (1.4.0) | With it (1.5.0) | Difference | 95% interval |
|---|---|---|---|---|
| All six | 0.812 | 0.834 | +0.021 | −0.085 to +0.120 |
| **Without the two hand-copied cards** | 0.764 | 0.771 | +0.007 | −0.123 to +0.134 |

The rule for a type (`v1-e09-t17`, Q8 A) is that its mean selection F1 is not worse by more than 0.05. Both rows pass.
The rule asks only for no clear loss, so a paragraph that did nothing would pass too.

**No kritik version reaches prod from this result alone** (the PM's ruling of 2026-12-24), for three reasons:

* **It is in-sample.** The coach's paragraph was drafted from these same cards.
* **It is small:** six cards from five articles. Neither difference is resolved.
* **Most of the gain is on the two hand-copied cards,** which may score too well (below).

## What was recorded

Both arms run dev's configuration: card.select on Sonnet 5.5 at effort high, and card.markup 2.0.0 on Sonnet 4.6. Every
card is given to both as type kritik. They differ only in the card.select version:

* **1.5.0** is 1.4.0's text plus the coach's 156-word kritik paragraph. The sentence that let a card leave text out was
  removed before the test, with the coach's yes.
* **1.4.0** has no kritik paragraph, and renders a kritik card exactly as 1.2.0 does.

| Sample | 1.4.0: calls, repairs, cost | 1.5.0: calls, repairs, cost |
|---|---|---|
| 1 | 14, 2, $0.6820 | 15, 3, $0.7451 |
| 2 | 14, 2, $0.6700 | 16, 4, $0.8030 |
| 3 | 15, 3, $0.7104 | 15, 3, $0.7745 |

Together $4.3851, in 13 minutes. No card was refused, and no card quotes text its source does not hold. All 17 repairs
were card.markup's: 14 for a rationale over 1,000 characters, seven in each arm, and three for a fault in the marks, all in
1.5.0's.

## Card by card

Selection F1, each the mean of three samples. The samples are listed where they differ.

| Card | 1.4.0 | 1.5.0 | Difference | What changed |
|---|---|---|---|---|
| `ld-101` | 0.593 | 0.662 | +0.070 | One sample of three (0.802) reached more of the coach's cut |
| `ld-102`, hand-copied | 0.817 | 0.998 | +0.181 | The whole of the coach's cut, not 69% of it |
| `ld-103`, hand-copied | 1.000 | 0.920 | −0.080 | Two samples took more than the coach did |
| `ld-104` | 0.804 (0.749, 0.974, 0.687) | 0.999 | +0.196 | Nearly the coach's own cut every time |
| `ld-105` | 0.794 | 0.743 | −0.051 | Took more than the coach did. Both versions run past the coach's end |
| `ld-106` | 0.868 | 0.681 (0.999, 0.285, 0.758) | −0.187 | One cut was nearly exact, one mostly missed the coach's passage |

Three cards are better and three worse.

* **The paragraph makes cuts longer.** Over the six cards, the share of the coach's cut that is covered rises from 0.762
  to 0.877, and the share of the tool's cut that the coach also cut falls from 0.942 to 0.847.
* **It names one passage every time.** 1.4.0 named several passages in 4 of its 18 answers, `ld-104` in all three samples
  and `ld-105` once. `v1-e09-t43` joins those into one, so both arms are scored on unbroken cuts.
* **It is less steady on `ld-106`,** where 1.4.0 gave one cut three times.

## Underlining

| Cards | Underline F1, 1.4.0 | Underline F1, 1.5.0 | Difference | 95% interval |
|---|---|---|---|---|
| All six | 0.470 | 0.498 | +0.027 | −0.065 to +0.079 |
| Without the two hand-copied cards | 0.426 | 0.423 | −0.003 | −0.095 to +0.063 |

The prompt for underlining is the same in both arms, so this follows from the cuts.

## The two hand-copied cards

`ld-102` and `ld-103` come from one article whose site refuses automated fetches. The coach copied its text by hand, by a
written exception for this set only
([`tests/fixtures/golden_cards_kritik/README.md`](../../tests/fixtures/golden_cards_kritik/README.md)).

* **They may score too well.** The coach set that text's paragraph breaks and also cut both cards. `ld-103` is exactly two of
  those paragraphs, and `ld-102` is three, less 22 characters. The model cuts whole paragraphs.
* **On these two alone the difference is +0.051** (0.909 to 0.959). The comparison script calls that resolved, but
  both cards come from one article, so its interval has no width and says nothing.
* **The saved copy cannot be checked against the site.** Its digest shows only that it has not changed since it was pasted.

The split rule put these two cards on the held-out side by themselves, so `--split dev` is the result without them. "Held-out"
does not mean unseen here: the paragraph was drafted from all six.

## What would settle it

New kritik cards that the paragraph was not drafted from, on articles the tool fetched itself.

## To repeat it, offline

The recordings are on the operator's Mac, in `~/.debate-intelligence/t24-kritik-guidance/`. `--as-recorded` with a report's
path, its cassettes and the kritik set's three files replays one, and exits 0 when it reproduces:

```sh
K=tests/fixtures/golden_cards_kritik
.venv/bin/python scripts/run_card_span_eval.py --as-recorded "tests/evals/baselines/card_spans_kritik/card.select-1.5.0+card.markup-2.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1.json" --fixtures ${K} --split-file ${K}/split.json --card-types ${K}/card_types.json --cassettes ~/.debate-intelligence/t24-kritik-guidance/select-1.5.0-sample-1/cassettes
```

The comparison is `scripts/compare_card_span_reports.py` with the three 1.4.0 reports as `--baseline`, the three 1.5.0
reports as `--candidate`, and the same `--fixtures` and `--card-types`. Add `--split dev` for the result without the
hand-copied cards.
