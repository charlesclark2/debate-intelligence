# Card span evaluation

card.select 1.5.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-25, commit `c176ea43755d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 6 cards with evidence; 0 of 42239 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.895 | 0.903 | 0.869 | 0.592 | 0.486 | 0.532 | 0.667 | 0.552 | 0.128 | 0.333 |
| dev | 4 | 0 | 0 | 0.897 | 0.855 | 0.833 | 0.550 | 0.421 | 0.482 | 0.500 | 0.519 | 0.085 | 0.256 |
| held-out | 2 | 0 | 0 | 0.891 | 1.000 | 0.939 | 0.676 | 0.616 | 0.631 | 1.000 | 0.616 | 0.213 | 0.489 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.923 | 0.879 | 0.901 | 0.600 | 0.430 | 0.482 | 0.667 | 0.513 | 0.124 | 0.278 |
| dev | 4 | 0 | 0 | 0.920 | 0.845 | 0.881 | 0.567 | 0.375 | 0.435 | 0.500 | 0.476 | 0.087 | 0.195 |
| held-out | 2 | 0 | 0 | 0.932 | 1.000 | 0.965 | 0.676 | 0.604 | 0.630 | 1.000 | 0.604 | 0.214 | 0.479 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 6 | 0 | 0 | 0.895 | 0.903 | 0.869 | 0.592 | 0.486 | 0.532 | 0.667 | 0.552 | 0.128 | 0.333 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 5 | 0 | 0 | 0.875 | 0.884 | 0.843 | 0.592 | 0.511 | 0.504 | 0.800 | 0.590 | 0.131 | 0.350 |
| unknown | 1 | 0 | 0 | 0.998 | 1.000 | 0.999 | 0.592 | 0.359 | 0.667 | 0.000 | 0.359 | 0.113 | 0.252 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 4 | 0 | 0 | 0.897 | 0.855 | 0.833 | 0.550 | 0.421 | 0.482 | 0.500 | 0.519 | 0.085 | 0.256 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 3 | 0 | 0 | 0.864 | 0.806 | 0.778 | 0.537 | 0.441 | 0.420 | 0.667 | 0.573 | 0.075 | 0.257 |
| unknown | 1 | 0 | 0 | 0.998 | 1.000 | 0.999 | 0.592 | 0.359 | 0.667 | 0.000 | 0.359 | 0.113 | 0.252 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 2 | 0 | 0 | 0.891 | 1.000 | 0.939 | 0.676 | 0.616 | 0.631 | 1.000 | 0.616 | 0.213 | 0.489 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 2 | 0 | 0 | 0.891 | 1.000 | 0.939 | 0.676 | 0.616 | 0.631 | 1.000 | 0.616 | 0.213 | 0.489 |

## Cards

6 cards (6 cases), 15 calls, 3 repairs, tokens 226359 in and 16688 out, cost 0.7451180000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-101 | LD | journal | dev | 1.000 | 0.421 | 0.593 | 0.512 | 0.225 | 0.194 | direct | - | - |
| ld-102 | LD | journal | held-out | 0.997 | 1.000 | 0.998 | 0.677 | 0.575 | 0.636 | direct | - | - |
| ld-103 | LD | journal | held-out | 0.786 | 1.000 | 0.880 | 0.674 | 0.658 | 0.625 | direct | - | - |
| ld-104 | LD | journal | dev | 1.000 | 0.997 | 0.999 | 0.693 | 0.450 | 0.667 | direct | - | - |
| ld-105 | LD | journal | dev | 0.591 | 1.000 | 0.743 | 0.405 | 0.649 | 0.400 | partial | - | - |
| ld-106 | LD | unknown | dev | 0.998 | 1.000 | 0.999 | 0.592 | 0.359 | 0.667 | partial | - | - |
