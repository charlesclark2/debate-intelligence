# Card span evaluation

card.select 1.5.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-25, commit `c176ea43755d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 6 cards with evidence; 0 of 45967 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.866 | 0.904 | 0.849 | 0.531 | 0.489 | 0.486 | 0.667 | 0.570 | 0.127 | 0.373 |
| dev | 4 | 0 | 0 | 0.800 | 0.855 | 0.773 | 0.456 | 0.415 | 0.413 | 0.500 | 0.537 | 0.090 | 0.297 |
| held-out | 2 | 0 | 0 | 0.998 | 1.000 | 0.999 | 0.681 | 0.638 | 0.631 | 1.000 | 0.638 | 0.203 | 0.524 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.851 | 0.880 | 0.865 | 0.542 | 0.450 | 0.455 | 0.667 | 0.537 | 0.133 | 0.319 |
| dev | 4 | 0 | 0 | 0.811 | 0.846 | 0.828 | 0.490 | 0.392 | 0.400 | 0.500 | 0.498 | 0.102 | 0.237 |
| held-out | 2 | 0 | 0 | 0.998 | 1.000 | 0.999 | 0.683 | 0.632 | 0.630 | 1.000 | 0.632 | 0.202 | 0.518 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 6 | 0 | 0 | 0.866 | 0.904 | 0.849 | 0.531 | 0.489 | 0.486 | 0.667 | 0.570 | 0.127 | 0.373 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 5 | 0 | 0 | 0.918 | 0.884 | 0.867 | 0.591 | 0.550 | 0.529 | 0.800 | 0.647 | 0.132 | 0.397 |
| unknown | 1 | 0 | 0 | 0.611 | 1.000 | 0.758 | 0.229 | 0.188 | 0.267 | 0.000 | 0.188 | 0.102 | 0.252 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 4 | 0 | 0 | 0.800 | 0.855 | 0.773 | 0.456 | 0.415 | 0.413 | 0.500 | 0.537 | 0.090 | 0.297 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 3 | 0 | 0 | 0.864 | 0.807 | 0.779 | 0.531 | 0.490 | 0.462 | 0.667 | 0.653 | 0.086 | 0.312 |
| unknown | 1 | 0 | 0 | 0.611 | 1.000 | 0.758 | 0.229 | 0.188 | 0.267 | 0.000 | 0.188 | 0.102 | 0.252 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 2 | 0 | 0 | 0.998 | 1.000 | 0.999 | 0.681 | 0.638 | 0.631 | 1.000 | 0.638 | 0.203 | 0.524 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 2 | 0 | 0 | 0.998 | 1.000 | 0.999 | 0.681 | 0.638 | 0.631 | 1.000 | 0.638 | 0.203 | 0.524 |

## Cards

6 cards (6 cases), 15 calls, 3 repairs, tokens 233289 in and 17317 out, cost 0.774513 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-101 | LD | journal | dev | 1.000 | 0.421 | 0.593 | 0.545 | 0.277 | 0.194 | direct | - | - |
| ld-102 | LD | journal | held-out | 0.997 | 1.000 | 0.998 | 0.688 | 0.618 | 0.636 | direct | - | - |
| ld-103 | LD | journal | held-out | 1.000 | 1.000 | 1.000 | 0.674 | 0.658 | 0.625 | direct | - | - |
| ld-104 | LD | journal | dev | 1.000 | 1.000 | 1.000 | 0.644 | 0.545 | 0.792 | direct | - | - |
| ld-105 | LD | journal | dev | 0.591 | 1.000 | 0.743 | 0.405 | 0.649 | 0.400 | partial | - | - |
| ld-106 | LD | unknown | dev | 0.611 | 1.000 | 0.758 | 0.229 | 0.188 | 0.267 | partial | - | - |
