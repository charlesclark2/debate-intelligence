# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, card.mark_again 1.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `dev`, mode `replay`, 2026-12-26, commit `b7a872bc4280`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

Explanations shortened: 0 answers whose only fault was a too-long explanation, kept with no repair (rule revision 1).

Every word underlined: asked about again 1 (kept 1), whole sentences left off 0, delivered with every word underlined 0.

unsupported_text_rate: 0 (0 of 1 cards with evidence; 0 of 946 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |
| dev | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |
| dev | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PF | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| think tank | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PF | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| think tank | 1 | 0 | 0 | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | 0.000 | 1.000 | 0.118 | 0.196 |

## Cards

1 cards (1 cases), 3 calls, 0 repairs, tokens 10941 in and 2178 out, cost 0.056073000000000005 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pf-010 | PF | think tank | dev | 1.000 | 0.216 | 0.355 | 0.130 | 0.508 | 0.500 | partial | - | - |
