# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-25, commit `c176ea43755d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 6 cards with evidence; 0 of 31155 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.942 | 0.747 | 0.803 | 0.565 | 0.483 | 0.597 | 0.333 | 0.637 | 0.151 | 0.362 |
| dev | 4 | 0 | 0 | 0.914 | 0.697 | 0.751 | 0.532 | 0.453 | 0.601 | 0.250 | 0.640 | 0.137 | 0.360 |
| held-out | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.632 | 0.542 | 0.588 | 0.500 | 0.631 | 0.178 | 0.368 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.938 | 0.659 | 0.774 | 0.551 | 0.378 | 0.473 | 0.333 | 0.620 | 0.149 | 0.283 |
| dev | 4 | 0 | 0 | 0.919 | 0.627 | 0.745 | 0.521 | 0.349 | 0.424 | 0.250 | 0.619 | 0.131 | 0.243 |
| held-out | 2 | 0 | 0 | 0.997 | 0.773 | 0.871 | 0.639 | 0.469 | 0.630 | 0.500 | 0.622 | 0.191 | 0.381 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 6 | 0 | 0 | 0.942 | 0.747 | 0.803 | 0.565 | 0.483 | 0.597 | 0.333 | 0.637 | 0.151 | 0.362 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 5 | 0 | 0 | 0.931 | 0.743 | 0.791 | 0.555 | 0.489 | 0.530 | 0.400 | 0.647 | 0.136 | 0.345 |
| unknown | 1 | 0 | 0 | 0.997 | 0.768 | 0.868 | 0.617 | 0.451 | 0.933 | 0.000 | 0.590 | 0.222 | 0.450 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 4 | 0 | 0 | 0.914 | 0.697 | 0.751 | 0.532 | 0.453 | 0.601 | 0.250 | 0.640 | 0.137 | 0.360 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 3 | 0 | 0 | 0.886 | 0.673 | 0.712 | 0.504 | 0.454 | 0.491 | 0.333 | 0.657 | 0.108 | 0.329 |
| unknown | 1 | 0 | 0 | 0.997 | 0.768 | 0.868 | 0.617 | 0.451 | 0.933 | 0.000 | 0.590 | 0.222 | 0.450 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.632 | 0.542 | 0.588 | 0.500 | 0.631 | 0.178 | 0.368 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.632 | 0.542 | 0.588 | 0.500 | 0.631 | 0.178 | 0.368 |

## Cards

6 cards (6 cases), 14 calls, 2 repairs, tokens 210452 in and 15801 out, cost 0.681968 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-101 | LD | journal | dev | 1.000 | 0.421 | 0.593 | 0.394 | 0.189 | 0.056 | partial | - | - |
| ld-102 | LD | journal | held-out | 0.995 | 0.693 | 0.817 | 0.571 | 0.287 | 0.364 | partial | - | - |
| ld-103 | LD | journal | held-out | 1.000 | 1.000 | 1.000 | 0.694 | 0.797 | 0.812 | direct | - | - |
| ld-104 | LD | journal | dev | 1.000 | 0.599 | 0.749 | 0.715 | 0.304 | 0.417 | direct | - | - |
| ld-105 | LD | journal | dev | 0.658 | 1.000 | 0.794 | 0.402 | 0.869 | 1.000 | partial | - | - |
| ld-106 | LD | unknown | dev | 0.997 | 0.768 | 0.868 | 0.617 | 0.451 | 0.933 | partial | - | - |
