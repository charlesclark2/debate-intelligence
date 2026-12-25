# Card span evaluation

card.select 1.4.0, card.markup 2.0.0, model.repair 1.0.0 on `anthropic.claude-sonnet-4-6` (provider `bedrock`, route `complex_reasoning`, max_tokens 16384, effort the model's default, temperature the route's default). card.select on a route of its own: `claude-sonnet-5-5` (provider `anthropic_api`, max_tokens 16384, effort high). Split `all`, mode `replay`, 2026-12-25, commit `c176ea43755d`. Written by `scripts/run_card_span_eval.py` (v1-e09-t03); metrics, IDs and counts only.

unsupported_text_rate: 0 (0 of 6 cards with evidence; 0 of 36382 evidence characters)

Every value counts scored characters (no spaces, newlines or pilcrows). `n` counts distinct cards: a duplicate pair is one. A refusal scores 0. The headline is macro, the mean per card; micro pools the characters (and, for read-text completeness, the stretches, which is its ruled aggregate).

## Headline (macro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.942 | 0.805 | 0.841 | 0.539 | 0.522 | 0.676 | 0.333 | 0.636 | 0.171 | 0.421 |
| dev | 4 | 0 | 0 | 0.914 | 0.785 | 0.807 | 0.500 | 0.493 | 0.628 | 0.250 | 0.607 | 0.156 | 0.457 |
| held-out | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.617 | 0.580 | 0.770 | 0.500 | 0.693 | 0.201 | 0.350 |

## Pooled (micro)

| Split | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 6 | 0 | 0 | 0.947 | 0.778 | 0.854 | 0.555 | 0.452 | 0.554 | 0.333 | 0.621 | 0.169 | 0.347 |
| dev | 4 | 0 | 0 | 0.934 | 0.779 | 0.849 | 0.536 | 0.431 | 0.482 | 0.250 | 0.599 | 0.159 | 0.345 |
| held-out | 2 | 0 | 0 | 0.997 | 0.773 | 0.871 | 0.615 | 0.517 | 0.778 | 0.500 | 0.687 | 0.197 | 0.351 |

## By event and source type: all (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 6 | 0 | 0 | 0.942 | 0.805 | 0.841 | 0.539 | 0.522 | 0.676 | 0.333 | 0.636 | 0.171 | 0.421 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 5 | 0 | 0 | 0.931 | 0.813 | 0.836 | 0.562 | 0.566 | 0.677 | 0.400 | 0.684 | 0.156 | 0.415 |
| unknown | 1 | 0 | 0 | 0.997 | 0.768 | 0.868 | 0.421 | 0.301 | 0.667 | 0.000 | 0.394 | 0.243 | 0.450 |

## By event and source type: dev (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 4 | 0 | 0 | 0.914 | 0.785 | 0.807 | 0.500 | 0.493 | 0.628 | 0.250 | 0.607 | 0.156 | 0.457 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 3 | 0 | 0 | 0.886 | 0.790 | 0.787 | 0.526 | 0.557 | 0.616 | 0.333 | 0.678 | 0.127 | 0.459 |
| unknown | 1 | 0 | 0 | 0.997 | 0.768 | 0.868 | 0.421 | 0.301 | 0.667 | 0.000 | 0.394 | 0.243 | 0.450 |

## By event and source type: held-out (macro)

| Event | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LD | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.617 | 0.580 | 0.770 | 0.500 | 0.693 | 0.201 | 0.350 |

| Source type | n | Refused | Unsupported | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need direct | Underline R within selection | Highlight P | Highlight R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| journal | 2 | 0 | 0 | 0.998 | 0.847 | 0.909 | 0.617 | 0.580 | 0.770 | 0.500 | 0.693 | 0.201 | 0.350 |

## Cards

6 cards (6 cases), 14 calls, 2 repairs, tokens 209664 in and 15124 out, cost 0.6700090000000001 USD.

| Cases | Event | Source type | Split | Selection P | Selection R | Selection F1 | Underline P | Underline R | Read-text completeness | Need | Refused | Unsupported |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ld-101 | LD | journal | dev | 1.000 | 0.421 | 0.593 | 0.466 | 0.189 | 0.056 | partial | - | - |
| ld-102 | LD | journal | held-out | 0.995 | 0.693 | 0.817 | 0.540 | 0.363 | 0.727 | partial | - | - |
| ld-103 | LD | journal | held-out | 1.000 | 1.000 | 1.000 | 0.694 | 0.797 | 0.812 | direct | - | - |
| ld-104 | LD | journal | dev | 1.000 | 0.950 | 0.974 | 0.649 | 0.613 | 0.792 | direct | - | - |
| ld-105 | LD | journal | dev | 0.658 | 1.000 | 0.794 | 0.463 | 0.869 | 1.000 | partial | - | - |
| ld-106 | LD | unknown | dev | 0.997 | 0.768 | 0.868 | 0.421 | 0.301 | 0.667 | partial | - | - |
