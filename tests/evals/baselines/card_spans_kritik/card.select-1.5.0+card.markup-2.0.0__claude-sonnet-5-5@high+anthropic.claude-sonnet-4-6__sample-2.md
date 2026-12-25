# Card span evaluation

card.select 1.5.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-25, commit `c176ea43755d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 6 cards with evidence; 0 of 43841 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.779 | 0.823 | 0.784 | 0.538 | 0.476 | 0.558 | 0.500 | 0.577 | 0.132 | 0.329 |
| dev | 4 | 0 | 0 | 0.723 | 0.735 | 0.707 | 0.482 | 0.396 | 0.522 | 0.500 | 0.546 | 0.106 | 0.268 |
| held-out | 2 | 0 | 0 | 0.891 | 1.000 | 0.939 | 0.650 | 0.638 | 0.631 | 0.500 | 0.638 | 0.183 | 0.449 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.829 | 0.820 | 0.824 | 0.541 | 0.408 | 0.518 | 0.500 | 0.515 | 0.136 | 0.275 |
| dev | 4 | 0 | 0 | 0.796 | 0.768 | 0.782 | 0.488 | 0.336 | 0.482 | 0.500 | 0.464 | 0.109 | 0.209 |
| held-out | 2 | 0 | 0 | 0.932 | 1.000 | 0.965 | 0.661 | 0.632 | 0.630 | 0.500 | 0.632 | 0.190 | 0.435 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 6 | 0 | 0 | 0.779 | 0.823 | 0.784 | 0.538 | 0.476 | 0.558 | 0.500 | 0.577 | 0.132 | 0.329 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 5 | 0 | 0 | 0.875 | 0.933 | 0.884 | 0.598 | 0.535 | 0.589 | 0.600 | 0.571 | 0.139 | 0.355 |
| unknown | 1 | 0 | 0 | 0.300 | 0.272 | 0.285 | 0.236 | 0.185 | 0.400 | 0.000 | 0.604 | 0.097 | 0.197 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 4 | 0 | 0 | 0.723 | 0.735 | 0.707 | 0.482 | 0.396 | 0.522 | 0.500 | 0.546 | 0.106 | 0.268 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 3 | 0 | 0 | 0.864 | 0.889 | 0.848 | 0.564 | 0.466 | 0.562 | 0.667 | 0.527 | 0.109 | 0.292 |
| unknown | 1 | 0 | 0 | 0.300 | 0.272 | 0.285 | 0.236 | 0.185 | 0.400 | 0.000 | 0.604 | 0.097 | 0.197 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 2 | 0 | 0 | 0.891 | 1.000 | 0.939 | 0.650 | 0.638 | 0.631 | 0.500 | 0.638 | 0.183 | 0.449 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 2 | 0 | 0 | 0.891 | 1.000 | 0.939 | 0.650 | 0.638 | 0.631 | 0.500 | 0.638 | 0.183 | 0.449 |

## Cards

6 cards (6 cases), 16 calls, 4 repairs, tokens 240577 in and 17682 out, cost 0.803017 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-101 | LD | journal | dev | 1.000 | 0.669 | 0.802 | 0.508 | 0.277 | 0.361 | direct | - | - |
| ld-102 | LD | journal | held-out | 0.997 | 1.000 | 0.998 | 0.726 | 0.618 | 0.636 | partial | - | - |
| ld-103 | LD | journal | held-out | 0.786 | 1.000 | 0.880 | 0.574 | 0.658 | 0.625 | direct | - | - |
| ld-104 | LD | journal | dev | 1.000 | 0.997 | 0.999 | 0.759 | 0.367 | 0.625 | direct | - | - |
| ld-105 | LD | journal | dev | 0.591 | 1.000 | 0.743 | 0.425 | 0.753 | 0.700 | partial | - | - |
| ld-106 | LD | unknown | dev | 0.300 | 0.272 | 0.285 | 0.236 | 0.185 | 0.400 | partial | - | - |
