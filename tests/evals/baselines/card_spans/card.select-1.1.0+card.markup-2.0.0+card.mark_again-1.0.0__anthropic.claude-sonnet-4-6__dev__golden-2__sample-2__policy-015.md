# Card span evaluation

card.select 1.1.0, card.markup 2.0.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). Split `dev`, mode `replay`, 2026-12-26, commit `b7a872bc4280`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 1 (kept 1), whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 1 cards with evidence; 0 of 752 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |
| dev | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |
| dev | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| think tank | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Policy | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| think tank | 1 | 0 | 0 | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | 1.000 | 0.606 | 0.734 | 0.280 |

## Cards

1 cards (1 cases), 3 calls, 0 repairs, tokens 14661 in and 1224 out, cost 0.062343 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| policy-015 | Policy | think tank | dev | 1.000 | 0.418 | 0.589 | 0.848 | 0.242 | 0.429 | direct | - | - |
